/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.blockentity;

import java.util.Arrays;
import java.util.List;

import com.rog.unit_operations.block.GeneratorEnergyStorage;
import com.rog.unit_operations.block.MachinePalette;
import com.rog.unit_operations.block.ManualRunControl;
import com.rog.unit_operations.block.ManualRunnable;
import com.rog.unit_operations.block.PoolGeometry;
import com.rog.unit_operations.block.SolarPvPlantBalance;
import com.rog.unit_operations.block.SolarPvPlantBalance.Status;
import com.rog.unit_operations.block.SolarPvPlantConsoleBlock;
import com.rog.unit_operations.bootstrap.ModSolarPvPlant;
import com.rog.unit_operations.multiblock.MachineSpec;
import com.rog.unit_operations.multiblock.MultiblockController;
import com.rog.unit_operations.multiblock.SolarPvPlantSpec;

import com.simibubi.create.api.equipment.goggles.IHaveGoggleInformation;
import com.simibubi.create.foundation.utility.CreateLang;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.CropBlock;
import net.minecraft.world.level.block.NetherWartBlock;
import net.minecraft.world.level.block.StemBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.neoforged.neoforge.energy.IEnergyStorage;
import net.neoforged.neoforge.items.IItemHandler;

/**
 * <b>太阳能光伏电站 BE（{@code solar_pv_plant}）</b> —— 设计方案见
 * {@code 预览/新一系-太阳能光伏电站-20261229/_work/solar_pv_plant/design.md}
 * 与 {@code 预览/太阳能光伏电站GUI-20261229/设计.md}。
 *
 * <h2>🔴 一句话口径</h2>
 * 9×5×7 四角柱水平平顶光伏棚：无燃料、无应力、无气 / 液 / 物品消耗，只靠太阳发电。
 * 正午峰值 65,536 FE/t；FE 缓冲 262,144（只出不进，maxExtract = 65,536）；
 * 成型后棚下开放区 212 格作物 ×2 生长；屋顶任一光伏板格上方有非空气方块 ⇒ 遮挡 P=0。
 *
 * <h2>🔴 数值与状态机全部在纯类 {@link SolarPvPlantBalance}</h2>
 * <pre>
 *   t = dayTime % 24000；0 ≤ t &lt; 12000：P(t) = round(65,536 × sin²(π t / 12000))，否则 0
 *   5 状态优先级：未成型 → 遮挡 → 夜间 → 缓冲满 → 运行中
 * </pre>
 *
 * <h2>🔴 能力只从标准端口出</h2>
 * <ul>
 *   <li>{@code machine_fe_port}（FE，唯一端口）：{@link #energyStorage()} 交出的
 *       {@link GeneratorEnergyStorage} 由既有 {@code ModBlockCapabilities.energyOfMachineFePort}
 *       包 cappedView 后对外；</li>
 *   <li>无应力口（{@link #usesStress()} = false、{@link #stressApplied()} = 0）、无气体 / 流体 / 物品口。</li>
 * </ul>
 */
public class SolarPvPlantBlockEntity extends BlockEntity
        implements MultiblockController, ContainerData, IHaveGoggleInformation, ManualRunnable {

    // ── 面板数据槽（SolarPvPlantMenu / SolarPvPlantScreen 共用）──────────────
    /** 状态序数（{@link Status} 0..4：UNFORMED / OCCLUDED / NIGHT / FE_FULL / RUNNING）。 */
    public static final int DATA_STATUS = 0;
    /** 当前太阳发电量 P(t) FE/t（缓冲满仍照显公式值；未成型 / 遮挡 / 夜间为 0）。 */
    public static final int DATA_POWER = 1;
    /** FE 缓冲（内置电池）存量 FE（0..262,144）。 */
    public static final int DATA_ENERGY = 2;
    /** FE 缓冲容量 FE（固定 262,144）。 */
    public static final int DATA_ENERGY_CAP = 3;
    /** 世界时间取模 24,000（0..23,999；客户端由它算 24h 制时间）。 */
    public static final int DATA_DAY_TIME = 4;
    /** 0/1：是否正午峰值（P(t) == 65,536）。 */
    public static final int DATA_PEAK = 5;
    /** 结构：0 = 待校验 / 1 = 成型 / 2 = 未成型。 */
    public static final int DATA_STRUCTURE = 6;
    /** 未成型时对不上的格数。 */
    public static final int DATA_MISMATCH = 7;
    /** 手动运行开关（2026-12-30）：1 = 已开始 / 可推进；0 = 已停止 / 默认待机（再按恢复）。 */
    public static final int DATA_MANUAL_RUN = 8;
    /** 数据槽总数。 */
    public static final int DATA_COUNT = 9;

    /** 客户端数据槽镜像（ContainerData.set 只写这里；loadAdditional 同步刷新）。 */
    private final int[] syncedMirror = new int[DATA_COUNT];

    private static final String KEY_ENERGY = "Energy";
    private static final String KEY_STATUS = "Status";
    private static final String KEY_FORMED = "Formed";
    private static final String KEY_VALIDATED = "Validated";
    private static final String KEY_MISMATCH = "Mismatch";
    /** 手动运行开关（2026-12-30；默认待机，见 {@link ManualRunControl}）。 */
    private static final String KEY_MANUAL_RUN = ManualRunControl.NBT_KEY;

    private static final int WATCHDOG_TICKS = MultiblockController.WATCHDOG_TICKS;
    /** 面板 / 状态节流同步间隔（刻）。 */
    private static final int SYNC_INTERVAL_TICKS = 20;
    /** 遮挡检测刷新间隔（刻；设计建议每秒刷新）。 */
    private static final int OCCLUSION_INTERVAL_TICKS = 20;

    // ── 能量缓冲 ────────────────────────────────────────────────────────────
    /** FE 缓冲（只出不进；maxExtract = 65,536 FE/t）。 */
    private final GeneratorEnergyStorage energy =
            new GeneratorEnergyStorage(SolarPvPlantBalance.ENERGY_CAPACITY,
                    SolarPvPlantBalance.MAX_EXTRACT);

    // ── 结构状态 ────────────────────────────────────────────────────────────
    private boolean structureFormed;
    private boolean structureValidated;
    private boolean validateQueued = true;
    private int structureWatchdog;
    private int[] mismatch = new int[0];

    // ── 运行状态（缓存，供 ContainerData / 同步）──────────────────────────────
    private Status status = Status.UNFORMED;
    /** 手动运行开关（2026-12-30；默认 {@link ManualRunControl#DEFAULT_ENABLED} = false 待机）。 */
    private boolean manualRunEnabled = ManualRunControl.DEFAULT_ENABLED;
    private int cachedPower;
    private boolean cachedOccluded;
    private int occlusionCooldown;

    // ── 同步状态 ────────────────────────────────────────────────────────────
    private boolean syncPending;
    private long lastSyncTick = Long.MIN_VALUE;
    private int syncCooldown;

    private static final IItemHandler EMPTY_ITEM_HANDLER = new IItemHandler() {
        @Override
        public int getSlots() {
            return 0;
        }

        @Override
        public ItemStack getStackInSlot(int slot) {
            return ItemStack.EMPTY;
        }

        @Override
        public ItemStack insertItem(int slot, ItemStack stack, boolean simulate) {
            return stack;
        }

        @Override
        public ItemStack extractItem(int slot, int amount, boolean simulate) {
            return ItemStack.EMPTY;
        }

        @Override
        public int getSlotLimit(int slot) {
            return 0;
        }

        @Override
        public boolean isItemValid(int slot, ItemStack stack) {
            return false;
        }
    };

    public SolarPvPlantBlockEntity(BlockPos pos, BlockState state) {
        this(ModSolarPvPlant.SOLAR_PV_PLANT_BE.get(), pos, state);
    }

    public SolarPvPlantBlockEntity(BlockEntityType<?> type, BlockPos pos, BlockState state) {
        super(type, pos, state);
        // 外部 FE 端口每刻抽走 FE 后立即置脏并同步。
        this.energy.setOnChanged(() -> {
            setChanged();
            syncNow();
        });
    }

    // ── 面板用访问器 ──────────────────────────────────────────────────────────

    /** @return FE 缓冲本体（FE 口 provider 转交的同一个实例）。 */
    public GeneratorEnergyStorage generatorEnergy() {
        return this.energy;
    }

    /** @return 当前运行状态（服务端实时；客户端为同步 NBT 的镜像）。 */
    public Status status() {
        return this.status;
    }

    /** @return 当前太阳发电量显示值（FE/t）。 */
    public int cachedPower() {
        return this.cachedPower;
    }

    /** @return 是否被遮挡（最近一次每秒检测结果）。 */
    public boolean occluded() {
        return this.cachedOccluded;
    }

    // ── MultiblockController ──────────────────────────────────────────────────

    @Override
    public MachineSpec spec() {
        return SolarPvPlantSpec.SPEC;
    }

    @Override
    public boolean isStructureFormed() {
        return this.structureFormed;
    }

    @Override
    public boolean structureValidated() {
        return this.structureValidated;
    }

    @Override
    public int structureMismatchCount() {
        return this.mismatch.length;
    }

    @Override
    public void scheduleStructureValidation() {
        this.validateQueued = true;
    }

    @Override
    public BlockPos controllerPos() {
        return this.worldPosition;
    }

    @Override
    public Direction controllerFacing() {
        BlockState state = getBlockState();
        if (state.hasProperty(SolarPvPlantConsoleBlock.FACING)) {
            Direction d = state.getValue(SolarPvPlantConsoleBlock.FACING);
            return d.getAxis().isHorizontal() ? d : Direction.NORTH;
        }
        return Direction.NORTH;
    }

    @Override
    public IEnergyStorage energyStorage() {
        // 通用 MultiblockController 入口：既有 ModBlockCapabilities.energyOfMachineFePort
        // 从朝外的 machine_fe_port 交出的就是这同一个 GeneratorEnergyStorage（包 cappedView）。
        return this.energy;
    }

    @Override
    public IItemHandler inputItems() {
        return EMPTY_ITEM_HANDLER;
    }

    @Override
    public IItemHandler outputItems() {
        return EMPTY_ITEM_HANDLER;
    }

    @Override
    public float kineticSpeed() {
        return 0.0F;
    }

    @Override
    public float stressApplied() {
        return 0.0F;
    }

    @Override
    public boolean usesStress() {
        return false;
    }

    /** 控制器世界朝向下标（0=north / 1=east / 2=south / 3=west）。 */
    private int machineFacingIndex() {
        BlockState state = getBlockState();
        if (state.hasProperty(SolarPvPlantConsoleBlock.FACING)) {
            Direction d = state.getValue(SolarPvPlantConsoleBlock.FACING);
            if (d.getAxis().isHorizontal()) {
                return PoolGeometry.facingIndexFrom2D(d.get2DDataValue());
            }
        }
        return MachineSpec.NORTH;
    }

    // ── 结构核对（照 FuelCellPlantBlockEntity 口径）────────────────────────────

    /**
     * 真做一次整机结构核对。
     *
     * @return 判定结果；{@code null} = 客户端 / 没有世界 / 本次因未加载不下结论
     */
    public MachineSpec.Result runStructureValidation() {
        if (this.level == null || this.level.isClientSide) {
            return null;
        }
        MachineSpec spec = spec();
        BlockState state = getBlockState();
        if (state.hasProperty(SolarPvPlantConsoleBlock.FACING)
                && !state.getValue(SolarPvPlantConsoleBlock.FACING).getAxis().isHorizontal()) {
            // 朝向非水平（例如 /setblock 造的 weirder 态）：等下一 tick 再核，不误判未成型。
            this.validateQueued = true;
            return null;
        }
        int machineFacing = machineFacingIndex();
        int count = spec.cellCount();
        String[] ids = new String[count];
        int[] facings = new int[count];
        Arrays.fill(facings, MachineSpec.NO_FACING);
        for (int cell = 0; cell < count; cell++) {
            int[] o = spec.worldOffset(cell, machineFacing);
            BlockPos p = this.worldPosition.offset(o[0], o[1], o[2]);
            if (!this.level.isLoaded(p)) {
                // 跨区块未加载：成型态一并作废，区块重新加载后立刻重新核对。
                this.validateQueued = true;
                boolean changed = false;
                if (this.structureValidated) {
                    this.structureValidated = false;
                    changed = true;
                }
                if (this.structureFormed) {
                    this.structureFormed = false;
                    changed = true;
                }
                if (changed) {
                    setChanged();
                    syncNow();
                }
                return null;
            }
            BlockState there = this.level.getBlockState(p);
            ids[cell] = BuiltInRegistries.BLOCK.getKey(there.getBlock()).toString();
            if (there.hasProperty(BlockStateProperties.HORIZONTAL_FACING)) {
                facings[cell] = PoolGeometry.facingIndexFrom2D(
                        there.getValue(BlockStateProperties.HORIZONTAL_FACING).get2DDataValue());
            } else if (there.hasProperty(BlockStateProperties.FACING_HOPPER)) {
                Direction d = there.getValue(BlockStateProperties.FACING_HOPPER);
                if (d.getAxis().isHorizontal()) {
                    facings[cell] = PoolGeometry.facingIndexFrom2D(d.get2DDataValue());
                }
            }
        }
        MachineSpec.Result result = spec.validate(ids, facings, machineFacing);
        int[] newMismatch = result.mismatchCells();
        boolean changed = !Arrays.equals(this.mismatch, newMismatch);
        this.mismatch = newMismatch;
        this.structureValidated = true;
        boolean wasFormed = this.structureFormed;
        applyFormed(result.formed());
        applyPalette(result.formed());
        if (this.structureFormed != wasFormed) {
            // 成型态翻转：立刻重测遮挡（不沿用旧缓存）；拆解时清零缓存读数。
            this.occlusionCooldown = 0;
            if (!this.structureFormed) {
                this.cachedOccluded = false;
                this.cachedPower = 0;
            }
        }
        if (changed) {
            setChanged();
            syncNow();
        }
        return result;
    }

    private void applyFormed(boolean value) {
        if (this.structureFormed == value) {
            return;
        }
        this.structureFormed = value;
        setChanged();
        syncNow();
    }

    /** 成型只变色：CLEAN；拆解恢复 NEUTRAL（与蓝图 palette 一致）。 */
    private void applyPalette(boolean formed) {
        if (this.level == null || this.level.isClientSide) {
            return;
        }
        MachineSpec spec = spec();
        int machineFacing = machineFacingIndex();
        MachinePalette.Palette palette = formed
                ? MachinePalette.Palette.CLEAN
                : MachinePalette.Palette.NEUTRAL;
        for (int cell = 0; cell < spec.cellCount(); cell++) {
            int[] o = spec.worldOffset(cell, machineFacing);
            BlockPos p = this.worldPosition.offset(o[0], o[1], o[2]);
            if (!this.level.isLoaded(p)) {
                continue;
            }
            BlockState there = this.level.getBlockState(p);
            if (there.hasProperty(MachinePalette.PALETTE)) {
                if (there.getValue(MachinePalette.PALETTE) != palette) {
                    this.level.setBlock(p, there.setValue(MachinePalette.PALETTE, palette),
                            Block.UPDATE_CLIENTS);
                }
            }
        }
    }

    // ── 遮挡判定 ──────────────────────────────────────────────────────────────

    /**
     * 遮挡：对每个 y=4 光伏板格，从 y+1 向上检查至建筑高度，遇非空气方块即遮挡。
     *
     * @return 任一光伏板格上方存在非空气方块 → true
     */
    private boolean computeOccluded() {
        if (this.level == null) {
            return false;
        }
        MachineSpec spec = spec();
        int machineFacing = machineFacingIndex();
        int count = spec.cellCount();
        int maxY = this.level.getMaxBuildHeight();
        BlockPos.MutableBlockPos mpos = new BlockPos.MutableBlockPos();
        for (int cell = 0; cell < count; cell++) {
            if (spec.cellY(cell) != SolarPvPlantSpec.PANEL_LAYER_Y || spec.isAir(cell)) {
                continue;
            }
            int[] o = spec.worldOffset(cell, machineFacing);
            int x = this.worldPosition.getX() + o[0];
            int z = this.worldPosition.getZ() + o[2];
            int y0 = this.worldPosition.getY() + o[1];
            for (int y = y0 + 1; y < maxY; y++) {
                mpos.set(x, y, z);
                if (!this.level.getBlockState(mpos).isAir()) {
                    return true;
                }
            }
        }
        return false;
    }

    // ── 棚下作物加速 ──────────────────────────────────────────────────────────

    /**
     * 成型时每 tick 对棚下开放区（布局为 AIR 的 212 格）每株未成熟作物以
     * 3 / 4096 概率追加一次 {@code randomTick}（生长 ×2）。
     * 只处理 {@link CropBlock} / {@link StemBlock} / {@link NetherWartBlock}；成熟 / 非作物跳过。
     */
    private void tickCropAcceleration() {
        if (!(this.level instanceof ServerLevel serverLevel)) {
            return;
        }
        MachineSpec spec = spec();
        int machineFacing = machineFacingIndex();
        int count = spec.cellCount();
        RandomSource random = serverLevel.getRandom();
        for (int cell = 0; cell < count; cell++) {
            if (!spec.isAir(cell) || spec.cellY(cell) > SolarPvPlantSpec.CANOPY_TOP_Y) {
                continue;
            }
            int[] o = spec.worldOffset(cell, machineFacing);
            BlockPos p = this.worldPosition.offset(o[0], o[1], o[2]);
            if (!serverLevel.isLoaded(p)) {
                continue;
            }
            BlockState cropState = serverLevel.getBlockState(p);
            Block block = cropState.getBlock();
            boolean immature;
            if (block instanceof CropBlock crop) {
                immature = !crop.isMaxAge(cropState);
            } else if (block instanceof StemBlock) {
                immature = cropState.getValue(StemBlock.AGE) < StemBlock.MAX_AGE;
            } else if (block instanceof NetherWartBlock) {
                immature = cropState.getValue(NetherWartBlock.AGE) < NetherWartBlock.MAX_AGE;
            } else {
                continue;
            }
            if (!immature) {
                continue;
            }
            int roll = random.nextInt(SolarPvPlantBalance.CROP_GROWTH_EXTRA_DENOM);
            if (SolarPvPlantBalance.cropExtraRoll(roll)) {
                cropState.randomTick(serverLevel, p, random);
            }
        }
    }

    // ── 服务端 tick ───────────────────────────────────────────────────────────

    /** @return 手动运行开关是否已打开（true = 已开始 / 可推进；false = 已停止 / 待机）。 */
    @Override
    public boolean isManualRunEnabled() {
        return this.manualRunEnabled;
    }

    /**
     * 设置手动运行开关（服务端校验入口：客户端调用返回 false）。
     * <p>停止只冻结发电与棚下作物加速（不灌 FE，显示功率 0；电池缓冲保留），再按开始按原有
     * 日夜 / 遮挡 / 缓冲条件恢复发电。
     *
     * @return 是否被接受（客户端调用返回 false；值未变化也返回 true）
     */
    @Override
    public boolean setManualRunEnabled(boolean enabled) {
        if (this.level != null && this.level.isClientSide) {
            return false;
        }
        if (this.manualRunEnabled == enabled) {
            return true;
        }
        this.manualRunEnabled = enabled;
        if (!enabled) {
            this.cachedPower = 0;
        }
        setChanged();
        syncNow();
        return true;
    }

    public void serverTick() {
        if (this.level == null || this.level.isClientSide) {
            return;
        }
        // (1) 结构核对：排队的立刻做；否则 20 刻 watchdog 兜底
        if (this.validateQueued) {
            this.validateQueued = false;
            runStructureValidation();
        } else if (++this.structureWatchdog >= WATCHDOG_TICKS) {
            this.structureWatchdog = 0;
            this.validateQueued = true;
        }
        // (2) 未成型 / 未校验通过 ⇒ UNFORMED，P=0，不注入，不加速作物
        if (!this.structureValidated || !this.structureFormed) {
            this.cachedPower = 0;
            this.cachedOccluded = false;
            setStatus(Status.UNFORMED);
            tickSync();
            flushDirtySync();
            return;
        }
        if (!this.manualRunEnabled) {
            // 手动停止 / 默认待机（2026-12-30）：不发电（显示功率 0）、不加速棚下作物；
            // 电池缓冲与遮挡缓存保留，再按开始按原有日夜 / 遮挡 / 缓冲条件恢复。
            this.cachedPower = 0;
            tickSync();
            flushDirtySync();
            return;
        }
        // (3) 遮挡检测（缓存，每秒刷新；成型翻转时立刻重测）
        if (--this.occlusionCooldown <= 0) {
            this.occlusionCooldown = OCCLUSION_INTERVAL_TICKS;
            this.cachedOccluded = computeOccluded();
        }
        // (4) 状态判定 + 逐刻发电
        long dayTime = this.level.getDayTime();
        int fe = this.energy.stored();
        Status next = SolarPvPlantBalance.status(true, this.cachedOccluded, dayTime, fe);
        int power = SolarPvPlantBalance.displayPower(next, dayTime);
        if (next == Status.RUNNING) {
            int p = SolarPvPlantBalance.solarPower(dayTime);
            if (p > 0 && this.energy.produce(Math.min(p,
                    SolarPvPlantBalance.ENERGY_CAPACITY - fe)) > 0) {
                setChanged();
            }
        }
        this.cachedPower = power;
        setStatus(next);
        // (5) 棚下作物加速（成型即生效，与遮挡 / 缓冲 / 日夜无关；作物自身按光照决定长不长）
        tickCropAcceleration();
        // 节流同步：每 20 刻推一次（电量 / 状态变化要喂给打开着面板的客户端）
        tickSync();
        flushDirtySync();
    }

    // ── 拆机 ──────────────────────────────────────────────────────────────────

    /** 拆控制器：发电缓冲清零、状态复位。 */
    public void dropContents() {
        if (this.level == null || this.level.isClientSide) {
            return;
        }
        this.energy.setStored(0);
        this.cachedPower = 0;
        this.cachedOccluded = false;
        this.occlusionCooldown = 0;
        this.status = Status.UNFORMED;
        this.structureFormed = false;
        setChanged();
    }

    // ── 客户端同步 ────────────────────────────────────────────────────────────

    /**
     * 立即推客户端（同游戏刻内去重，广播时读到的是本刻终值）。
     */
    private void syncNow() {
        if (this.level == null || this.level.isClientSide) {
            return;
        }
        long now = this.level.getGameTime();
        if (now == this.lastSyncTick) {
            this.syncPending = true;
            return;
        }
        this.lastSyncTick = now;
        this.syncPending = false;
        setChanged();
        this.level.sendBlockUpdated(this.worldPosition, getBlockState(), getBlockState(),
                Block.UPDATE_ALL);
    }

    /** 同刻末补发：同刻去重吞掉的末次写入在 serverTick 返回前补发终值。 */
    private void flushDirtySync() {
        if (!this.syncPending || this.level == null || this.level.isClientSide) {
            return;
        }
        this.syncPending = false;
        this.lastSyncTick = this.level.getGameTime();
        setChanged();
        this.level.sendBlockUpdated(this.worldPosition, getBlockState(), getBlockState(),
                Block.UPDATE_ALL);
    }

    /** 每 20 刻兜底同步一次（电量 / 状态变化必须持续喂给客户端 ContainerData 镜像）。 */
    private void tickSync() {
        if (++this.syncCooldown >= SYNC_INTERVAL_TICKS) {
            this.syncCooldown = 0;
            syncNow();
        }
    }

    @Override
    public CompoundTag getUpdateTag(HolderLookup.Provider registries) {
        CompoundTag tag = new CompoundTag();
        saveAdditional(tag, registries);
        return tag;
    }

    @Override
    public Packet<ClientGamePacketListener> getUpdatePacket() {
        return ClientboundBlockEntityDataPacket.create(this);
    }

    private void setStatus(Status newStatus) {
        Status value = newStatus == null ? Status.UNFORMED : newStatus;
        if (this.status == value) {
            return;
        }
        this.status = value;
        setChanged();
        syncNow();
    }

    // ── 护目镜 / 状态文案 ─────────────────────────────────────────────────────

    /** 结构 + 运行状态文案（潜行空手右键聊天栏用）。 */
    public Component statusComponent() {
        if (!this.structureValidated) {
            return Component.translatable(
                    "tooltip.unit_operations.solar_pv_plant.status_component.pending");
        }
        if (!this.structureFormed) {
            return Component.translatable(
                    "tooltip.unit_operations.solar_pv_plant.status_component.unformed",
                    this.mismatch.length);
        }
        return Component.translatable(
                "tooltip.unit_operations.solar_pv_plant.status_component.formed",
                clockText(), this.cachedPower,
                this.energy.stored(), SolarPvPlantBalance.ENERGY_CAPACITY,
                statusLabel());
    }

    private String clockText() {
        return SolarPvPlantBalance.clockText(this.level != null ? this.level.getDayTime() : 0L);
    }

    @Override
    public boolean addToGoggleTooltip(List<Component> tooltip, boolean isPlayerSneaking) {
        CreateLang.builder()
                .add(Component.translatable("tooltip.unit_operations.solar_pv_plant.title"))
                .forGoggles(tooltip);
        CreateLang.builder()
                .add(Component.translatable("tooltip.unit_operations.solar_pv_plant.time",
                        clockText()))
                .forGoggles(tooltip, 1);
        CreateLang.builder()
                .add(Component.translatable("tooltip.unit_operations.solar_pv_plant.power",
                        this.cachedPower, SolarPvPlantBalance.PEAK))
                .forGoggles(tooltip, 1);
        CreateLang.builder()
                .add(Component.translatable("tooltip.unit_operations.solar_pv_plant.energy",
                        this.energy.stored(), SolarPvPlantBalance.ENERGY_CAPACITY))
                .forGoggles(tooltip, 1);
        CreateLang.builder()
                .add(Component.translatable("tooltip.unit_operations.solar_pv_plant.status",
                        statusLabel()))
                .forGoggles(tooltip, 1);
        return true;
    }

    private Component statusLabel() {
        if (!this.structureValidated) {
            return Component.translatable(
                    "tooltip.unit_operations.solar_pv_plant.status.pending");
        }
        if (!this.structureFormed) {
            return Component.translatable(Status.UNFORMED.translationKey());
        }
        Status s = this.status == null ? Status.UNFORMED : this.status;
        return Component.translatable(s.translationKey());
    }

    // ── 存档 ──────────────────────────────────────────────────────────────────

    @Override
    protected void saveAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.saveAdditional(tag, registries);
        tag.putInt(KEY_ENERGY, this.energy.stored());
        tag.putString(KEY_STATUS, this.status.name());
        tag.putBoolean(KEY_FORMED, this.structureFormed);
        tag.putBoolean(KEY_VALIDATED, this.structureValidated);
        tag.putIntArray(KEY_MISMATCH, this.mismatch);
        tag.putBoolean(KEY_MANUAL_RUN, this.manualRunEnabled);
    }

    @Override
    protected void loadAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.loadAdditional(tag, registries);
        this.energy.setStored(tag.getInt(KEY_ENERGY));
        if (tag.contains(KEY_STATUS)) {
            try {
                this.status = Status.valueOf(tag.getString(KEY_STATUS));
            } catch (IllegalArgumentException e) {
                this.status = Status.UNFORMED;
            }
        }
        this.structureFormed = tag.getBoolean(KEY_FORMED);
        this.structureValidated = tag.getBoolean(KEY_VALIDATED);
        this.mismatch = tag.getIntArray(KEY_MISMATCH);
        this.manualRunEnabled = tag.contains(KEY_MANUAL_RUN)
                ? tag.getBoolean(KEY_MANUAL_RUN) : ManualRunControl.DEFAULT_ENABLED;
        // 读档 / 客户端同步后：结构重核 + 遮挡立刻重测
        this.validateQueued = true;
        this.occlusionCooldown = 0;
        // 同步 ContainerData 镜像（客户端 get(index) 只读这个数组）
        for (int i = 0; i < DATA_COUNT; i++) {
            this.syncedMirror[i] = computeValue(i);
        }
    }

    // ── ContainerData（SolarPvPlantMenu 的数据槽）──────────────────────────────

    @Override
    public int getCount() {
        return DATA_COUNT;
    }

    @Override
    public int get(int index) {
        if (index < 0 || index >= DATA_COUNT) {
            return 0;
        }
        if (this.level != null && this.level.isClientSide) {
            return this.syncedMirror[index];
        }
        return computeValue(index);
    }

    private int computeValue(int index) {
        long dayTime = this.level != null ? this.level.getDayTime() : 0L;
        return switch (index) {
            case DATA_STATUS -> this.status.ordinal();
            case DATA_POWER -> this.cachedPower;
            case DATA_ENERGY -> this.energy.stored();
            case DATA_ENERGY_CAP -> SolarPvPlantBalance.ENERGY_CAPACITY;
            case DATA_DAY_TIME -> SolarPvPlantBalance.dayTimeMod(dayTime);
            case DATA_PEAK -> SolarPvPlantBalance.isPeak(dayTime) ? 1 : 0;
            case DATA_STRUCTURE -> !this.structureValidated ? 0
                    : (this.structureFormed ? 1 : 2);
            case DATA_MISMATCH -> this.mismatch.length;
            case DATA_MANUAL_RUN -> this.manualRunEnabled ? 1 : 0;
            default -> 0;
        };
    }

    @Override
    public void set(int index, int value) {
        if (index >= 0 && index < DATA_COUNT) {
            this.syncedMirror[index] = value;
        }
    }
}

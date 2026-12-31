/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.blockentity;

import java.util.Arrays;
import java.util.List;

import com.rog.unit_operations.block.FuelCellPlantBalance;
import com.rog.unit_operations.block.FuelCellPlantBalance.Status;
import com.rog.unit_operations.block.FuelCellPlantConsoleBlock;
import com.rog.unit_operations.block.GeneratorEnergyStorage;
import com.rog.unit_operations.block.MachineFluidPortRefresh;
import com.rog.unit_operations.block.MachinePalette;
import com.rog.unit_operations.block.ManualRunControl;
import com.rog.unit_operations.block.ManualRunnable;
import com.rog.unit_operations.block.PoolGeometry;
import com.rog.unit_operations.bootstrap.ModFuelCellPlant;
import com.rog.unit_operations.fluid.ModFluids;
import com.rog.unit_operations.gas.network.GasPortRefresh;
import com.rog.unit_operations.multiblock.FuelCellPlantSpec;
import com.rog.unit_operations.multiblock.MachineRole;
import com.rog.unit_operations.multiblock.MachineSpec;
import com.rog.unit_operations.multiblock.MultiblockController;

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
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.material.Fluid;
import net.minecraft.world.level.material.Fluids;
import net.neoforged.neoforge.energy.IEnergyStorage;
import net.neoforged.neoforge.fluids.FluidStack;
import net.neoforged.neoforge.fluids.capability.IFluidHandler;
import net.neoforged.neoforge.fluids.capability.templates.FluidTank;
import net.neoforged.neoforge.items.IItemHandler;

/**
 * <b>氢氧燃料电池发电机组 BE（{@code fuel_cell_plant}）</b> —— 设计方案见
 * {@code 预览/新一系-氢氧燃料电池-20261229/_work/fuel_cell_plant/design.md}
 * 与 {@code 预览/氢氧燃料电池GUI-20261229/设计.md}。
 *
 * <h2>🔴 一句话口径</h2>
 * 7×3×4 暖瓷满铺底座 + 开放设备：吃 H₂ + O₂（2:1 化学计量）产 FE + 副产水。
 * 满功率 16,384 FE/t（2× 火电 8,192）；H₂ 罐 32,000 mB / O₂ 罐 16,000 mB /
 * 副产水罐 32,000 mB / FE 缓冲 128,000（只出不进，maxExtract = 16,384）；应力 128 SU。
 *
 * <h2>🔴 数值与状态机全部在纯类 {@link FuelCellPlantBalance}</h2>
 * <pre>
 *   每刻单元数 u = min(1,024, FE 余量//16, H₂//2, O₂, 水罐余量//2)
 *   u ≥ 1 时原子扣 2u H₂ + u O₂，产 2u 水 + 16u FE
 *   8 状态优先级：未成型 → 缺氢 → 缺氧 → 水满 → FE 满 → 应力不足 → 运行中 → 满功率
 * </pre>
 * 停堆一律 u = 0（不扣气、不产水、不发电、不占应力）。
 *
 * <h2>🔴 能力只从标准端口出</h2>
 * <ul>
 *   <li>{@code machine_gas_port}（双 GAS 口）：按 {@code found.portCell()} 区分 ——
 *       GAS_H2（格 1）只收纯 {@code unit_operations:hydrogen}、GAS_O2（格 5）只收纯
 *       {@code unit_operations:oxygen}；两罐都只进不出；</li>
 *   <li>{@code machine_fluid_port}（FLUID_OUT）：只出 {@code minecraft:water}；只出不进；</li>
 *   <li>{@code machine_fe_port}（FE）：{@link #energyStorage()} 交出的 {@link GeneratorEnergyStorage}
 *       由既有 {@code ModBlockCapabilities.energyOfMachineFePort} 包 cappedView 后对外；</li>
 *   <li>{@code machine_stress_port}（STRESS）：{@link #usesStress()} = true、
 *       {@link #stressApplied()} = 运行中 / 满功率时 128 SU（停堆不占应力）。</li>
 * </ul>
 */
public class FuelCellPlantBlockEntity extends BlockEntity
        implements MultiblockController, ContainerData, IHaveGoggleInformation, ManualRunnable {

    // ── 面板数据槽（FuelCellPlantMenu / FuelCellPlantScreen 共用）────────────
    /** 状态序数（{@link Status} 0..7）。 */
    public static final int DATA_STATUS = 0;
    /** 结构：0 = 待校验 / 1 = 成型 / 2 = 未成型。 */
    public static final int DATA_STRUCTURE = 1;
    /** 未成型时对不上的格数。 */
    public static final int DATA_MISMATCH = 2;
    /** FE 缓冲存量 FE。 */
    public static final int DATA_FE = 3;
    /** 当前功率 FE/t（0..16,384）。 */
    public static final int DATA_POWER = 4;
    /** 电堆单元 u（0..1,024；停堆态 0）。 */
    public static final int DATA_UNITS = 5;
    /** H₂ 罐存量 mB。 */
    public static final int DATA_H2 = 6;
    /** O₂ 罐存量 mB。 */
    public static final int DATA_O2 = 7;
    /** 副产水罐存量 mB。 */
    public static final int DATA_WATER = 8;
    /** 应力 RPM（0..256）。 */
    public static final int DATA_STRESS_RPM = 9;
    /** 应力 SU（0..128）。 */
    public static final int DATA_STRESS_SU = 10;
    /** 保留（客户端以 0 处理）。 */
    /** 手动运行开关（2026-12-30，复用原保留槽 11）：1 = 已开始 / 可推进；0 = 已停止 / 默认待机。 */
    public static final int DATA_MANUAL_RUN = 11;
    /** 数据槽总数。 */
    public static final int DATA_COUNT = 12;

    /** 客户端数据槽镜像（ContainerData.set 只写这里；loadAdditional 同步刷新）。 */
    private final int[] syncedMirror = new int[DATA_COUNT];

    private static final String KEY_H2 = "H2";
    private static final String KEY_O2 = "O2";
    private static final String KEY_WATER = "Water";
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

    // ── 能量 / 气体 / 水缓冲 ─────────────────────────────────────────────────
    /** FE 缓冲（只出不进；maxExtract = 16,384 FE/t）。 */
    private final GeneratorEnergyStorage energy =
            new GeneratorEnergyStorage(FuelCellPlantBalance.FE_CAPACITY,
                    FuelCellPlantBalance.MAX_EXTRACT);

    /** 本刻内部扣气 / 产水的写罐保护（避免每刻触发 onContentsChanged → syncNow 洪泛）。 */
    private boolean mutatingInternally;

    /** H₂ 罐（32,000 mB；只收纯 {@code unit_operations:hydrogen}）。 */
    private final FluidTank h2Tank = new FluidTank(FuelCellPlantBalance.H2_CAPACITY,
            stack -> isPureGas(stack, FuelCellPlantBalance.HYDROGEN_GAS_ID)) {
        @Override
        protected void onContentsChanged() {
            if (!mutatingInternally) {
                contentsChanged();
            }
        }
    };

    /** O₂ 罐（16,000 mB；只收纯 {@code unit_operations:oxygen}）。 */
    private final FluidTank o2Tank = new FluidTank(FuelCellPlantBalance.O2_CAPACITY,
            stack -> isPureGas(stack, FuelCellPlantBalance.OXYGEN_GAS_ID)) {
        @Override
        protected void onContentsChanged() {
            if (!mutatingInternally) {
                contentsChanged();
            }
        }
    };

    /** 副产水罐（32,000 mB；只出 {@code minecraft:water}）。 */
    private final FluidTank waterTank = new FluidTank(FuelCellPlantBalance.WATER_CAPACITY,
            stack -> stack != null && !stack.isEmpty() && stack.getFluid() == Fluids.WATER) {
        @Override
        protected void onContentsChanged() {
            if (!mutatingInternally) {
                contentsChanged();
            }
        }
    };

    /** GAS_H2 口（只进不出）。 */
    private final IFluidHandler h2Port = new InputPort(h2Tank);
    /** GAS_O2 口（只进不出）。 */
    private final IFluidHandler o2Port = new InputPort(o2Tank);
    /** FLUID_OUT 口（只出不进）。 */
    private final IFluidHandler waterOutPort = new OutputPort(waterTank);

    // ── 结构状态 ──────────────────────────────────────────────────────────

    private boolean structureFormed;
    private boolean structureValidated;
    private boolean validateQueued = true;
    private int structureWatchdog;
    private int[] mismatch = new int[0];

    // ── 运行状态（缓存，供 ContainerData / 同步）────────────────────────────

    private Status status = Status.UNFORMED;
    /** 手动运行开关（2026-12-30；默认 {@link ManualRunControl#DEFAULT_ENABLED} = false 待机）。 */
    private boolean manualRunEnabled = ManualRunControl.DEFAULT_ENABLED;
    private int cachedUnits;
    private int cachedRpm;
    private int cachedSu;
    /** 上刻是否在占应力（运行中 / 满功率）；翻转时刷新端口 Create 应力网络。 */
    private boolean stressActive;

    // ── 同步状态 ──────────────────────────────────────────────────────────

    private boolean syncPending;
    private long lastSyncTick = Long.MIN_VALUE;
    private int syncCooldown;

    /** 0 槽空物品视图（本机没有 ITEM 口，但接口要求非 null）。 */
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

    public FuelCellPlantBlockEntity(BlockPos pos, BlockState state) {
        this(ModFuelCellPlant.FUEL_CELL_PLANT_BE.get(), pos, state);
    }

    public FuelCellPlantBlockEntity(BlockEntityType<?> type, BlockPos pos, BlockState state) {
        super(type, pos, state);
        // 外部 FE 端口每刻抽走 FE 后立即置脏并同步。
        this.energy.setOnChanged(() -> {
            setChanged();
            syncNow();
        });
    }

    // ── 面板用访问器 ──────────────────────────────────────────────────────

    /** @return H₂ 罐本体。 */
    public FluidTank h2Tank() {
        return this.h2Tank;
    }

    /** @return O₂ 罐本体。 */
    public FluidTank o2Tank() {
        return this.o2Tank;
    }

    /** @return 副产水罐本体。 */
    public FluidTank waterTank() {
        return this.waterTank;
    }

    /** @return FE 缓冲本体（FE 口 provider 转交的同一个实例）。 */
    public GeneratorEnergyStorage generatorEnergy() {
        return this.energy;
    }

    /** @return 当前运行状态（服务端实时；客户端为同步 NBT 的镜像）。 */
    public Status status() {
        return this.status;
    }

    /**
     * 气体是否纯目标气：
     * <ul>
     *   <li>流体注册表 id 必须等于 {@code gasId}；</li>
     *   <li>带成分组件时只允许单组分且就是 {@code gasId}（纯气通常无组件，直接通过）。</li>
     * </ul>
     */
    public static boolean isPureGas(FluidStack stack, String gasId) {
        if (stack == null || stack.isEmpty() || gasId == null) {
            return false;
        }
        Fluid fluid = stack.getFluid();
        if (fluid == null
                || !gasId.equals(BuiltInRegistries.FLUID.getKey(fluid).toString())) {
            return false;
        }
        ModFluids.GasComposition comp = ModFluids.compositionOf(stack);
        if (comp.isEmpty()) {
            return true;
        }
        return comp.gases().size() == 1
                && gasId.equals(comp.gases().iterator().next().toString());
    }

    // ── MultiblockController ──────────────────────────────────────────────

    @Override
    public MachineSpec spec() {
        return FuelCellPlantSpec.SPEC;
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
        if (state.hasProperty(FuelCellPlantConsoleBlock.FACING)) {
            Direction d = state.getValue(FuelCellPlantConsoleBlock.FACING);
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

    /** 控制器世界朝向下标（0=north / 1=east / 2=south / 3=west）。 */
    private int machineFacingIndex() {
        BlockState state = getBlockState();
        if (state.hasProperty(FuelCellPlantConsoleBlock.FACING)) {
            Direction d = state.getValue(FuelCellPlantConsoleBlock.FACING);
            if (d.getAxis().isHorizontal()) {
                return PoolGeometry.facingIndexFrom2D(d.get2DDataValue());
            }
        }
        return MachineSpec.NORTH;
    }

    // ── 应力：只读应力端口网络 ──────────────────────────────────────────────

    /**
     * @return 应力端口当前转速（RPM，有符号；端口缺失 / 未成型 ⇒ 0）
     *         —— 与 GasMachineBlockEntity 同一读取口径。
     */
    @Override
    public float kineticSpeed() {
        MachineSpec spec = spec();
        int cell = spec.findCellByRole(MachineRole.STRESS);
        if (cell < 0 || this.level == null) {
            return 0.0F;
        }
        int[] offset = spec.worldOffset(cell, machineFacingIndex());
        BlockPos portPos = this.worldPosition.offset(offset[0], offset[1], offset[2]);
        if (this.level.getBlockEntity(portPos) instanceof MachineStressPortBlockEntity port) {
            return port.getSpeed();
        }
        return 0.0F;
    }

    /** 应力端口是否过载（过载即应力不足，照 GasMachineBlockEntity 口径）。 */
    private boolean stressOverStressed() {
        if (this.level == null) {
            return false;
        }
        MachineSpec spec = spec();
        int cell = spec.findCellByRole(MachineRole.STRESS);
        if (cell < 0) {
            return false;
        }
        int[] o = spec.worldOffset(cell, machineFacingIndex());
        BlockPos p = this.worldPosition.offset(o[0], o[1], o[2]);
        return this.level.getBlockEntity(p) instanceof MachineStressPortBlockEntity port
                && port.isOverStressed();
    }

    /** 通知应力端口刷新占用（Create 网络只在端口上记应力）。 */
    private void refreshStress() {
        if (this.level == null || this.level.isClientSide) {
            return;
        }
        MachineSpec spec = spec();
        int cell = spec.findCellByRole(MachineRole.STRESS);
        if (cell < 0) {
            return;
        }
        int[] o = spec.worldOffset(cell, machineFacingIndex());
        BlockPos p = this.worldPosition.offset(o[0], o[1], o[2]);
        if (this.level.getBlockEntity(p) instanceof MachineStressPortBlockEntity port) {
            port.refreshStress();
        }
    }

    /**
     * 停堆不占应力：只有成型且状态为运行中 / 满功率时占用 128 SU。
     */
    @Override
    public float stressApplied() {
        if (!this.structureFormed) {
            return 0.0F;
        }
        if (this.status == Status.RUNNING || this.status == Status.FULL) {
            return FuelCellPlantBalance.STRESS_SU;
        }
        return 0.0F;
    }

    @Override
    public boolean usesStress() {
        return true;
    }

    /** 读端口转速并夹到 0..256 RPM（GUI 口径）。 */
    private int readStressRpm() {
        float raw = Math.abs(kineticSpeed());
        int rpm = Math.round(raw);
        return Math.max(0, Math.min(FuelCellPlantBalance.MAX_RPM, rpm));
    }

    /** 有效 SU：过载按 0，否则 min(128, RPM // 2)。 */
    private int readStressSu(int rpm) {
        if (stressOverStressed()) {
            return 0;
        }
        return FuelCellPlantBalance.suFromRpm(rpm);
    }

    /** 运行态翻转时刷新端口应力占用。 */
    private void updateStressRefresh() {
        boolean active = this.structureFormed
                && this.manualRunEnabled
                && (this.status == Status.RUNNING || this.status == Status.FULL);
        if (active != this.stressActive) {
            this.stressActive = active;
            refreshStress();
        }
    }

    // ── 气体 / 流体端口视图 ────────────────────────────────────────────────

    /**
     * 双 GAS 口按端口格号区分：{@link FuelCellPlantSpec#GAS_H2_CELL} ⇒ H₂ 罐口，
     * {@link FuelCellPlantSpec#GAS_O2_CELL} ⇒ O₂ 罐口；其它格 ⇒ {@code null}。
     */
    public IFluidHandler getGasPortCapability(int portCell) {
        if (portCell == FuelCellPlantSpec.GAS_H2_CELL) {
            return this.h2Port;
        }
        if (portCell == FuelCellPlantSpec.GAS_O2_CELL) {
            return this.o2Port;
        }
        return null;
    }

    /**
     * @param role 端口角色
     * @return 仅 {@link MachineRole#FLUID_OUT} 返回副产水出口（只出不进）；其它 ⇒ null
     */
    public IFluidHandler getFluidPortCapability(MachineRole role) {
        return role == MachineRole.FLUID_OUT ? this.waterOutPort : null;
    }

    /** 只进气口视图：fill → 罐，drain 恒空（只进不出）。 */
    private static final class InputPort implements IFluidHandler {
        private final FluidTank tank;

        InputPort(FluidTank tank) {
            this.tank = tank;
        }

        @Override
        public int getTanks() {
            return 1;
        }

        @Override
        public FluidStack getFluidInTank(int tank) {
            return this.tank.getFluid();
        }

        @Override
        public int getTankCapacity(int tank) {
            return this.tank.getCapacity();
        }

        @Override
        public boolean isFluidValid(int tank, FluidStack stack) {
            return this.tank.isFluidValid(stack);
        }

        @Override
        public int fill(FluidStack resource, FluidAction action) {
            return this.tank.fill(resource, action);
        }

        @Override
        public FluidStack drain(FluidStack resource, FluidAction action) {
            return FluidStack.EMPTY;
        }

        @Override
        public FluidStack drain(int maxDrain, FluidAction action) {
            return FluidStack.EMPTY;
        }
    }

    /** 只出液口视图：drain → 罐，fill 恒 0（只出不进）。 */
    private static final class OutputPort implements IFluidHandler {
        private final FluidTank tank;

        OutputPort(FluidTank tank) {
            this.tank = tank;
        }

        @Override
        public int getTanks() {
            return 1;
        }

        @Override
        public FluidStack getFluidInTank(int tank) {
            return this.tank.getFluid();
        }

        @Override
        public int getTankCapacity(int tank) {
            return this.tank.getCapacity();
        }

        @Override
        public boolean isFluidValid(int tank, FluidStack stack) {
            return false;
        }

        @Override
        public int fill(FluidStack resource, FluidAction action) {
            return 0;
        }

        @Override
        public FluidStack drain(FluidStack resource, FluidAction action) {
            if (resource == null || resource.isEmpty()) {
                return FluidStack.EMPTY;
            }
            FluidStack cur = this.tank.getFluid();
            if (cur.isEmpty() || cur.getFluid() != resource.getFluid()) {
                return FluidStack.EMPTY;
            }
            return this.tank.drain(resource.getAmount(), action);
        }

        @Override
        public FluidStack drain(int maxDrain, FluidAction action) {
            return maxDrain <= 0 ? FluidStack.EMPTY : this.tank.drain(maxDrain, action);
        }
    }

    // ── 结构核对（照 ThermalPowerBlockEntity 口径）──────────────────────────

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
        if (state.hasProperty(FuelCellPlantConsoleBlock.FACING)
                && !state.getValue(FuelCellPlantConsoleBlock.FACING).getAxis().isHorizontal()) {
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
            // 成型态翻转：刷新双 GAS 口相邻气管连接 + 流体口相邻流体管连接 + 端口应力占用。
            GasPortRefresh.refreshAroundMachine(this.level, this);
            MachineFluidPortRefresh.refreshAroundMachine(this.level, this);
            refreshStress();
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

    // ── 服务端 tick ───────────────────────────────────────────────────────

    /** @return 手动运行开关是否已打开（true = 已开始 / 可推进；false = 已停止 / 待机）。 */
    @Override
    public boolean isManualRunEnabled() {
        return this.manualRunEnabled;
    }

    /**
     * 设置手动运行开关（服务端校验入口：客户端调用返回 false）。
     * <p>停止只冻结发电（不扣氢氧、不产水、不灌 FE，释放应力占用；罐 / 电量缓冲保留），
     * 再按开始按原有条件恢复发电。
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
            this.cachedUnits = 0;
            updateStressRefresh();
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
        // (2) 读应力（RPM / SU）
        int rpm = readStressRpm();
        int su = readStressSu(rpm);
        this.cachedRpm = rpm;
        this.cachedSu = su;
        // (3) 未成型 / 未校验通过 ⇒ UNFORMED，停堆
        if (!this.structureValidated || !this.structureFormed) {
            setStatus(Status.UNFORMED);
            this.cachedUnits = 0;
            updateStressRefresh();
            tickSync();
            flushDirtySync();
            return;
        }
        if (!this.manualRunEnabled) {
            // 手动停止 / 默认待机（2026-12-30）：不扣氢氧 / 不产水 / 不发电 / 不占应力；
            // 罐与 FE 缓冲原样保留，再按开始按原有条件恢复（cachedUnits=0 即本刻输出功率 0）。
            this.cachedUnits = 0;
            updateStressRefresh();
            tickSync();
            flushDirtySync();
            return;
        }
        // (4) 状态判定 + 逐刻原子配平
        int h2 = this.h2Tank.getFluidAmount();
        int o2 = this.o2Tank.getFluidAmount();
        int water = this.waterTank.getFluidAmount();
        int fe = this.energy.stored();
        Status next = FuelCellPlantBalance.status(true, h2, o2, water, fe, su);
        int u = FuelCellPlantBalance.effectiveUnits(next, fe, h2, o2, water);
        if (u >= 1) {
            int newH2 = h2 - u * FuelCellPlantBalance.H2_PER_UNIT;
            int newO2 = o2 - u * FuelCellPlantBalance.O2_PER_UNIT;
            int newWater = water + u * FuelCellPlantBalance.WATER_PER_UNIT;
            this.mutatingInternally = true;
            try {
                setTankAmount(this.h2Tank, newH2);
                setTankAmount(this.o2Tank, newO2);
                this.waterTank.setFluid(newWater <= 0 ? FluidStack.EMPTY
                        : new FluidStack(Fluids.WATER, newWater));
            } finally {
                this.mutatingInternally = false;
            }
            this.energy.produce(u * FuelCellPlantBalance.FE_PER_UNIT);
            setChanged();
        }
        this.cachedUnits = u;
        setStatus(next);
        updateStressRefresh();
        // 节流同步：每 20 刻推一次（电量 / 罐存变化要喂给打开着面板的客户端）
        tickSync();
        flushDirtySync();
    }

    /** 内部改罐存量（保留原流体栈数据组件；不触发 onContentsChanged 洪泛）。 */
    private static void setTankAmount(FluidTank tank, int amount) {
        FluidStack cur = tank.getFluid();
        if (cur.isEmpty() || amount <= 0) {
            tank.setFluid(FluidStack.EMPTY);
            return;
        }
        tank.setFluid(cur.copyWithAmount(amount));
    }

    // ── 拆机 ──────────────────────────────────────────────────────────────

    /** 拆控制器：气体 / 水罐作废、发电缓冲清零、状态复位。 */
    public void dropContents() {
        if (this.level == null || this.level.isClientSide) {
            return;
        }
        this.h2Tank.setFluid(FluidStack.EMPTY);
        this.o2Tank.setFluid(FluidStack.EMPTY);
        this.waterTank.setFluid(FluidStack.EMPTY);
        this.energy.setStored(0);
        this.cachedUnits = 0;
        this.cachedRpm = 0;
        this.cachedSu = 0;
        this.status = Status.UNFORMED;
        this.structureFormed = false;
        this.stressActive = false;
        setChanged();
    }

    // ── 客户端同步 ────────────────────────────────────────────────────────

    private void contentsChanged() {
        setChanged();
        syncNow();
    }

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

    /** 每 20 刻兜底同步一次（电量 / 罐存变化必须持续喂给客户端 ContainerData 镜像）。 */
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

    // ── 护目镜 / 状态文案 ─────────────────────────────────────────────────

    /** 结构 + 运行状态文案（潜行空手右键聊天栏用）。 */
    public Component statusComponent() {
        if (!this.structureValidated) {
            return Component.translatable(
                    "tooltip.unit_operations.fuel_cell_plant.status_component.pending");
        }
        if (!this.structureFormed) {
            return Component.translatable(
                    "tooltip.unit_operations.fuel_cell_plant.status_component.unformed",
                    this.mismatch.length);
        }
        return Component.translatable(
                "tooltip.unit_operations.fuel_cell_plant.status_component.formed",
                Component.translatable(statusLabelKey()),
                this.energy.stored(), FuelCellPlantBalance.FE_CAPACITY,
                this.h2Tank.getFluidAmount(), FuelCellPlantBalance.H2_CAPACITY,
                this.o2Tank.getFluidAmount(), FuelCellPlantBalance.O2_CAPACITY,
                this.waterTank.getFluidAmount(), FuelCellPlantBalance.WATER_CAPACITY);
    }

    @Override
    public boolean addToGoggleTooltip(List<Component> tooltip, boolean isPlayerSneaking) {
        CreateLang.builder()
                .add(Component.translatable("tooltip.unit_operations.fuel_cell_plant.title"))
                .forGoggles(tooltip);
        CreateLang.builder()
                .add(Component.translatable("tooltip.unit_operations.fuel_cell_plant.energy",
                        this.energy.stored(), FuelCellPlantBalance.FE_CAPACITY))
                .forGoggles(tooltip, 1);
        CreateLang.builder()
                .add(Component.translatable("tooltip.unit_operations.fuel_cell_plant.power",
                        this.cachedUnits * FuelCellPlantBalance.FE_PER_UNIT,
                        FuelCellPlantBalance.MAX_POWER))
                .forGoggles(tooltip, 1);
        CreateLang.builder()
                .add(Component.translatable("tooltip.unit_operations.fuel_cell_plant.h2",
                        this.h2Tank.getFluidAmount(), FuelCellPlantBalance.H2_CAPACITY))
                .forGoggles(tooltip, 1);
        CreateLang.builder()
                .add(Component.translatable("tooltip.unit_operations.fuel_cell_plant.o2",
                        this.o2Tank.getFluidAmount(), FuelCellPlantBalance.O2_CAPACITY))
                .forGoggles(tooltip, 1);
        CreateLang.builder()
                .add(Component.translatable("tooltip.unit_operations.fuel_cell_plant.water",
                        this.waterTank.getFluidAmount(), FuelCellPlantBalance.WATER_CAPACITY))
                .forGoggles(tooltip, 1);
        CreateLang.builder()
                .add(Component.translatable("tooltip.unit_operations.fuel_cell_plant.stress",
                        this.cachedRpm, this.cachedSu, FuelCellPlantBalance.STRESS_SU))
                .forGoggles(tooltip, 1);
        CreateLang.builder()
                .add(Component.translatable("tooltip.unit_operations.fuel_cell_plant.status",
                        statusLabel()))
                .forGoggles(tooltip, 1);
        return true;
    }

    private Component statusLabel() {
        if (!this.structureValidated) {
            return Component.translatable(
                    "tooltip.unit_operations.fuel_cell_plant.status.pending");
        }
        if (!this.structureFormed) {
            return Component.translatable(Status.UNFORMED.translationKey());
        }
        return Component.translatable(statusLabelKey());
    }

    private String statusLabelKey() {
        Status s = this.status == null ? Status.UNFORMED : this.status;
        return s.translationKey();
    }

    // ── 存档 ──────────────────────────────────────────────────────────────

    @Override
    protected void saveAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.saveAdditional(tag, registries);
        tag.put(KEY_H2, this.h2Tank.writeToNBT(registries, new CompoundTag()));
        tag.put(KEY_O2, this.o2Tank.writeToNBT(registries, new CompoundTag()));
        tag.put(KEY_WATER, this.waterTank.writeToNBT(registries, new CompoundTag()));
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
        if (tag.contains(KEY_H2)) {
            this.h2Tank.readFromNBT(registries, tag.getCompound(KEY_H2));
        }
        if (tag.contains(KEY_O2)) {
            this.o2Tank.readFromNBT(registries, tag.getCompound(KEY_O2));
        }
        if (tag.contains(KEY_WATER)) {
            this.waterTank.readFromNBT(registries, tag.getCompound(KEY_WATER));
        }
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
        // 读档 / 客户端同步后：结构重核
        this.validateQueued = true;
        // 同步 ContainerData 镜像（客户端 get(index) 只读这个数组）
        for (int i = 0; i < DATA_COUNT; i++) {
            this.syncedMirror[i] = computeValue(i);
        }
    }

    // ── ContainerData（FuelCellPlantMenu 的数据槽）─────────────────────────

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
        return switch (index) {
            case DATA_STATUS -> this.status.ordinal();
            case DATA_STRUCTURE -> !this.structureValidated ? 0
                    : (this.structureFormed ? 1 : 2);
            case DATA_MISMATCH -> this.mismatch.length;
            case DATA_FE -> this.energy.stored();
            case DATA_POWER -> this.cachedUnits * FuelCellPlantBalance.FE_PER_UNIT;
            case DATA_UNITS -> this.cachedUnits;
            case DATA_H2 -> this.h2Tank.getFluidAmount();
            case DATA_O2 -> this.o2Tank.getFluidAmount();
            case DATA_WATER -> this.waterTank.getFluidAmount();
            case DATA_STRESS_RPM -> this.cachedRpm;
            case DATA_STRESS_SU -> this.cachedSu;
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

/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.blockentity;

import com.rog.unit_operations.research.ResearchRecipes;
import com.rog.unit_operations.research.ResearchSavedData;
import com.rog.unit_operations.research.ResearchState;

import com.rog.unit_operations.block.MachinePalette;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;

import com.rog.unit_operations.block.BeltBatch;
import com.rog.unit_operations.block.ManualRunControl;
import com.rog.unit_operations.block.ManualRunnable;
import com.rog.unit_operations.block.PoolGeometry;
import com.rog.unit_operations.block.SortingBalance;
import com.rog.unit_operations.bootstrap.ModLowGrade;
import com.rog.unit_operations.multiblock.MachineRole;
import com.rog.unit_operations.multiblock.MachineSpec;
import com.rog.unit_operations.multiblock.MachineSpecs;
import com.rog.unit_operations.multiblock.MultiblockController;
import com.rog.unit_operations.recipe.ModRecipes;
import com.rog.unit_operations.recipe.SortingRecipe;
import com.simibubi.create.api.equipment.goggles.IHaveGoggleInformation;
import com.simibubi.create.content.kinetics.base.KineticBlockEntity;
import com.simibubi.create.content.kinetics.belt.BeltBlock;
import com.simibubi.create.content.kinetics.belt.BeltBlockEntity;
import com.simibubi.create.content.kinetics.belt.behaviour.TransportedItemStackHandlerBehaviour;
import com.simibubi.create.content.kinetics.belt.behaviour.TransportedItemStackHandlerBehaviour.TransportedResult;
import com.simibubi.create.content.kinetics.belt.transport.TransportedItemStack;
import com.simibubi.create.content.logistics.depot.DepotBlock;
import com.simibubi.create.foundation.blockEntity.SmartBlockEntity;

import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.RecipeHolder;
import net.minecraft.world.item.crafting.RecipeManager;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.neoforged.neoforge.energy.IEnergyStorage;
import net.neoforged.neoforge.items.IItemHandler;
import net.neoforged.neoforge.items.ItemStackHandler;

import java.util.Arrays;

/**
 * <b>分选机（{@code sorting_table}）的方块实体</b> —— 应力驱动的单级摇床。
 *
 * <h2>🔴 工作协议（与 19 站传送带路径同形）</h2>
 * <ol>
 *   <li><b>扫描</b>：每 tick 自己扫正下方 1 / 2 格的 {@link BeltBlockEntity} 或
 *       {@link DepotBlock}，拿到它的 {@link TransportedItemStackHandlerBehaviour}，
 *       对<b>本段</b>物品逐个回调（{@link #tickBelt()} / {@link #tickDepot()}）；</li>
 *   <li><b>匹配</b>：用 {@link ModRecipes#SORTING} 查 {@link SortingRecipe}；
 *       没有配方 ⇒ 解锁放行（不是它的料，不拦）；</li>
 *   <li><b>缺动力</b> ⇒ 锁住等待（接上轴就继续，与 Create 机器同感）；</li>
 *   <li><b>推进</b>：逐刻给物品的 {@code processingTime} +1，进度镜像进
 *       {@link #progress} 并发给客户端（护目镜 / BER）；</li>
 *   <li><b>完成</b>：按 {@link SortingRecipe#roll} 掷出料表（尾矿必出 + 稀有矿独立掷骰），
 *       把产物<b>放回带 / 台</b>，输入件被替换 / 移除。</li>
 * </ol>
 * <p>🔴 一次只处理 1 件：整叠用 {@link BeltBatch} 拆，余数留在带上继续。
 * 产物里没有 {@code stone_grit} ⇒ 不会被本机再次吃进去形成死循环。
 *
 * <h2>🔴 端口缓冲（2026-12-29 BUG-2 修复）</h2>
 * 主路径仍是带 / 台：物品经过正下方传送带 / 置物台时直接加工、产物放回带 / 台。
 * 新布局的 {@code item_input_port} / {@code item_output_port} 另暴露一组真实端口缓冲：
 * 输入槽 1 格（只插、按分选配方过滤）+ 输出槽 4 格（只抽）；{@link #tickBuffer()}
 * 每 tick 用同一套 {@code SortingRecipe} 分选输入槽并把产物写入输出槽。
 * 本机不吃 FE（{@code energyStorage()} 返回 {@code null} ⇒ FE 口不接能力）。
 * <p>面板（{@code SortingTableMenu}）仍只显示状态 / 进度，不开物品槽。
 *
 * <h2>🔴 为什么进度要 sendData()</h2>
 * 护目镜与 BER 读的是<b>客户端那一份 BE</b>，{@code ContainerData} 只发给开着界面的人
 * （本机没有界面）。所以进度变化走 Create 的 {@code SyncedBlockEntity} 通道，
 * 每 {@link SortingBalance#SYNC_INTERVAL} 刻节流广播一次；开始 / 结束各强制一次。
 */
public class SortingTableBlockEntity extends KineticBlockEntity
        implements IHaveGoggleInformation, MultiblockController, ContainerData, ManualRunnable {

    // ── 面板数据槽（SortingTableMenu / Screen 共用）─────────────────────────
    public static final int DATA_PROGRESS = 0;
    public static final int DATA_REQUIRED = 1;
    public static final int DATA_SORTING = 2;
    public static final int DATA_POWERED = 3;
    public static final int DATA_STRUCTURE = 4;
    public static final int DATA_MISMATCH = 5;
    /** 转速 × 10（0.1 RPM 精度）。 */
    public static final int DATA_SPEED = 6;
    /** 手动运行开关（2026-12-30）：1 = 已开始 / 可推进；0 = 已停止 / 默认待机（再按恢复）。 */
    public static final int DATA_MANUAL_RUN = 7;
    /** 面板数据槽总数。 */
    public static final int DATA_COUNT = 8;

    /** 客户端数据槽镜像（ContainerData.set 只写这里）。 */
    private final int[] syncedMirror = new int[DATA_COUNT];

    // ── 存档 / 同步键 ──────────────────────────────────────────────────────
    private static final String KEY_SORTING = "Sorting";
    private static final String KEY_PROGRESS = "Progress";
    private static final String KEY_REQUIRED = "Required";
    private static final String KEY_FORMED = "Formed";
    private static final String KEY_VALIDATED = "Validated";
    private static final String KEY_MISMATCH = "Mismatch";

    /** 端口缓冲 NBT 键。 */
    private static final String KEY_INPUT = "Input";
    private static final String KEY_OUTPUT = "Output";
    private static final String KEY_BUFFER_PROGRESS = "BufferProgress";
    /** 手动运行开关（2026-12-30；默认待机，见 {@link ManualRunControl}）。 */
    private static final String KEY_MANUAL_RUN = ManualRunControl.NBT_KEY;

    /**
     * 物品口输入槽（1 格，只插）：通用 {@code item_input_port} 转发的就是它。
     * <p>🔴 2026-12-29（BUG-2）：原先 {@code inputItems()/outputItems()} 返回 0 格空视图，
     * 端口成型后能接上但漏斗「贴上就是不进」。现在给分选机真实的端口缓冲：
     * 输入口只插（过滤：有分选配方才收）、输出口只抽；每 tick 由 {@link #tickBuffer()}
     * 按同一套 {@link SortingRecipe} 分选并把产物放进输出槽。
     * <p>传送带 / 置物台路径保持不变（物品经过机器正下方照常被加工）。
     */
    private final ItemStackHandler input = new ItemStackHandler(1) {
        @Override
        protected void onContentsChanged(int slot) {
            setChanged();
        }

        @Override
        public boolean isItemValid(int slot, ItemStack stack) {
            return stack != null && !stack.isEmpty() && findRecipe(stack) != null;
        }
    };

    /** 物品口输出槽（4 格，只出不进；产物由 BE 内部写入）。 */
    private static final int OUTPUT_SLOTS = 4;

    private final ItemStackHandler output = new ItemStackHandler(OUTPUT_SLOTS) {
        @Override
        protected void onContentsChanged(int slot) {
            setChanged();
        }

        @Override
        public boolean isItemValid(int slot, ItemStack stack) {
            return false;   // 只出不进：外部不能往产物格里塞东西
        }
    };

    /** 通用物品输入口的视图：只插入、不可抽取。 */
    private final IItemHandler inputPortView = new PortView(this.input, true);

    /** 通用物品输出口的视图：只抽取、不可插入。 */
    private final IItemHandler outputPortView = new PortView(this.output, false);

    /** 输入槽当前那一件的分选进度（刻）。 */
    private int bufferProgress;

    private boolean structureFormed;
    private boolean structureValidated;
    private boolean validateQueued = true;
    /** 结构兜底重验倒计时（爆炸 / 活塞 / 其它模组改方块收不到事件时用）。 */
    private int structureWatchdog;
    private int[] mismatch = new int[0];

    /** 本 tick 是否至少有一件命中了分选配方（用于判断进度该不该保留）。 */
    private boolean matched;
    /** 正在分选（已通电且进度在推进）—— 护目镜 / 粒子 / 渲染器用。 */
    private boolean sorting;
    /** 进度镜像（刻）。 */
    private int progress;
    /** 手动运行开关（2026-12-30；默认 {@link ManualRunControl#DEFAULT_ENABLED} = false 待机）。 */
    private boolean manualRunEnabled = ManualRunControl.DEFAULT_ENABLED;
    /** 本次配方的总刻数。 */
    private int required;
    /** 同步节流计数。 */
    private int syncTicks;

    // 配方查询按「输入物品 + 研究进度 + 配方表版本」缓存（含 miss），不每 tick / 每件全表匹配。
    private boolean recipeLookupCached;
    private RecipeManager recipeLookupManager;
    private Object recipeLookupVersion;
    private ResearchState recipeLookupResearch;
    private Set<String> recipeLookupDone = Set.of();
    private ItemStack recipeLookupInput = ItemStack.EMPTY;
    private SortingRecipe recipeLookupResult;

    public SortingTableBlockEntity(BlockPos pos, BlockState state) {
        this(ModLowGrade.BE.get(), pos, state);
    }

    public SortingTableBlockEntity(BlockEntityType<?> type, BlockPos pos, BlockState state) {
        super(type, pos, state);
    }

    // ── MultiblockController（2026-11-26 全机实装）──────────────────────────

    @Override
    public MachineSpec spec() {
        return MachineSpecs.byId("sorting_table");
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
        return state.hasProperty(BlockStateProperties.HORIZONTAL_FACING)
                ? state.getValue(BlockStateProperties.HORIZONTAL_FACING) : Direction.NORTH;
    }

    /**
     * <b>分选机不吃 FE</b>（纯应力机器）⇒ 返回 {@code null}。
     * <p>🔴 2026-12-29（BUG-2）：以前返回 0 容量空罐，{@code machine_fe_port} 成型后
     * 交出一个「贴得上但永远 0 容量」的误导性视图。按 GAP-3 口径「不吃这种动力的端口
     * 不接能力」：FE 口 provider 拿到 {@code null} ⇒ 对外没有 FE 能力。
     */
    @Override
    public IEnergyStorage energyStorage() {
        return null;
    }

    @Override
    public IItemHandler inputItems() {
        return this.inputPortView;
    }

    @Override
    public IItemHandler outputItems() {
        return this.outputPortView;
    }

    /**
     * 应力端口 BE（新布局里的 {@code machine_stress_port}）。
     * <p>控制器背面轴口朝的是 {@code v5k_deck_graphite} 结构格（接不到轴），
     * 唯一进 Create 网络的格子是端口；转速 / 过载态从端口读。
     */
    public MachineStressPortBlockEntity stressPort() {
        if (this.level == null) {
            return null;
        }
        MachineSpec spec = spec();
        int cell = spec.findCellByRole(MachineRole.STRESS);
        if (cell < 0) {
            return null;
        }
        int[] o = spec.worldOffset(cell, machineFacingIndex());
        BlockPos portPos = this.worldPosition.offset(o[0], o[1], o[2]);
        return this.level.getBlockEntity(portPos) instanceof MachineStressPortBlockEntity port
                ? port : null;
    }

    /**
     * 本机实际吃到的转速（RPM，有符号）：有应力端口 ⇒ 端口的 {@code getSpeed()}；
     * 否则（单块旧摆法 / 未放端口）回落到自己（背面轴口）。
     */
    @Override
    public float kineticSpeed() {
        MachineStressPortBlockEntity port = stressPort();
        return port != null ? port.getSpeed() : getSpeed();
    }

    /** 本机实际吃到的过载态：有应力端口 ⇒ 端口的 {@code isOverStressed()}。 */
    public boolean kineticOverStressed() {
        MachineStressPortBlockEntity port = stressPort();
        return port != null ? port.isOverStressed() : isOverStressed();
    }

    @Override
    public float stressApplied() {
        return this.structureFormed ? SortingBalance.STRESS_SU : 0.0F;
    }

    /** @return 整机水平朝向（0..3，走 {@link PoolGeometry}，不另抄映射） */
    private int machineFacingIndex() {
        BlockState state = getBlockState();
        return state.hasProperty(BlockStateProperties.HORIZONTAL_FACING)
                ? PoolGeometry.facingIndexFrom2D(
                        state.getValue(BlockStateProperties.HORIZONTAL_FACING).get2DDataValue())
                : MachineSpec.NORTH;
    }

    /**
     * <b>真做一次分选机布局核对</b>（4 朝向通用）。
     *
     * @return 判定结果；{@code null} = 客户端 / 没有世界 / 本次因未加载不下结论
     */
    public MachineSpec.Result runStructureValidation() {
        if (this.level == null || this.level.isClientSide) {
            return null;
        }
        MachineSpec spec = spec();
        int machineFacing = machineFacingIndex();
        int count = spec.cellCount();
        String[] ids = new String[count];
        int[] facings = new int[count];
        Arrays.fill(facings, MachineSpec.NO_FACING);
        for (int cell = 0; cell < count; cell++) {
            int[] o = spec.worldOffset(cell, machineFacing);
            BlockPos p = this.worldPosition.offset(o[0], o[1], o[2]);
            if (!this.level.isLoaded(p)) {
                this.validateQueued = true;
                if (this.structureValidated) {
                    this.structureValidated = false;
                    setChanged();
                    sendData();
                }
                return null;
            }
            BlockState there = this.level.getBlockState(p);
            ids[cell] = BuiltInRegistries.BLOCK.getKey(there.getBlock()).toString();
            if (there.hasProperty(BlockStateProperties.HORIZONTAL_FACING)) {
                facings[cell] = PoolGeometry.facingIndexFrom2D(
                        there.getValue(BlockStateProperties.HORIZONTAL_FACING).get2DDataValue());
            }
        }
        MachineSpec.Result result = spec.validate(ids, facings, machineFacing);
        int[] newMismatch = result.mismatchCells();
        boolean changed = !Arrays.equals(this.mismatch, newMismatch);
        this.mismatch = newMismatch;
        this.structureValidated = true;
        applyFormed(result.formed());
        applyPalette(result.formed());
        if (changed) {
            setChanged();
            sendData();
        }
        return result;
    }

    private void applyFormed(boolean value) {
        if (this.structureFormed == value) {
            return;
        }
        this.structureFormed = value;
        setChanged();
        sendData();
        // 2026-12-30：stressApplied() 随 structureFormed 变（未成型 0 / 成型 SU），
        // 成型态翻转时主动刷新应力端口网络，否则 SU 会卡 0 或残留。
        MachineStressPortBlockEntity port = stressPort();
        if (port != null) {
            port.refreshStress();
        }
    }

    /** 成型只变色：通用件刷 STEEL / 拆解恢复 NEUTRAL。 */
    private void applyPalette(boolean formed) {
        if (this.level == null || this.level.isClientSide) {
            return;
        }
        MachineSpec spec = spec();
        int machineFacing = machineFacingIndex();
        MachinePalette.Palette palette = formed
                ? MachinePalette.Palette.STEEL : MachinePalette.Palette.NEUTRAL;
        for (int cell = 0; cell < spec.cellCount(); cell++) {
            int[] o = spec.worldOffset(cell, machineFacing);
            BlockPos p = this.worldPosition.offset(o[0], o[1], o[2]);
            if (!this.level.isLoaded(p)) {
                continue;
            }
            BlockState there = this.level.getBlockState(p);
            // 分选机中控台与通用件共用同一个 palette 属性（中控台是控制器格）。
            if (there.hasProperty(MachinePalette.PALETTE)) {
                if (there.getValue(MachinePalette.PALETTE) != palette) {
                    this.level.setBlock(p, there.setValue(MachinePalette.PALETTE, palette),
                            Block.UPDATE_CLIENTS);
                }
                continue;
            }
        }
    }

    // ── 读数（护目镜 / 渲染器 / 自测）──────────────────────────────────────

    /** @return 是否正在分选（通电且进度推进） */
    public boolean isSorting() {
        return this.sorting;
    }

    /** @return 进度镜像（刻） */
    public int getProgress() {
        return this.progress;
    }

    /** @return 本次配方总刻数（空闲为 0） */
    public int getRequired() {
        return this.required;
    }

    /** @return 进度 0..1（空闲为 0） */
    public float getProgressFraction() {
        return this.required <= 0 ? 0.0F : Math.min(1.0F, this.progress / (float) this.required);
    }

    /**
     * @return 本 tick 是否有动力。统一应力口径：需求 {@link SortingBalance#STRESS_SU} SU 应力 →
     *          要求未过载且确实在转（{@code |speed| >= StationBalance.MIN_SPIN_RPM}，1 RPM 的事实门槛），
     *          不再有 32 RPM 门槛。
     */
    public boolean isPowered() {
        return !kineticOverStressed()
                && SortingBalance.stressSatisfied(SortingBalance.STRESS_SU, kineticSpeed());
    }

    // ── tick ──────────────────────────────────────────────────────────────

    /** @return 手动运行开关是否已打开（true = 已开始 / 可推进；false = 已停止 / 待机）。 */
    @Override
    public boolean isManualRunEnabled() {
        return this.manualRunEnabled;
    }

    /**
     * 设置手动运行开关（服务端校验入口：客户端调用返回 false）。
     * <p>停止只冻结推进：带 / 台物品的 processingTime 与端口缓冲 bufferProgress 原样保留；
     * 再按开始从原进度续跑。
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
            setSorting(false);
        }
        setChanged();
        sendData();
        return true;
    }

    @Override
    public void tick() {
        super.tick();
        if (this.level == null || this.level.isClientSide) {
            return;
        }
        if (this.validateQueued) {
            this.validateQueued = false;
            runStructureValidation();
        } else if (++this.structureWatchdog >= MultiblockController.WATCHDOG_TICKS) {
            // 兜底：爆炸 / 活塞 / 其它模组直接改方块不一定发得到放拆事件。
            this.structureWatchdog = 0;
            this.validateQueued = true;
        }
        if (!this.manualRunEnabled) {
            // 手动停止 / 默认待机（2026-12-30）：跳过带 / 台 / 端口缓冲三路推进（不调 clearProgress，
            // 保留进度镜像与 bufferProgress / 带台物品 processingTime），再按开始从原进度续跑。
            setSorting(false);
            syncIfDue();
            return;
        }
        boolean active = false;
        active |= tickBelt();
        active |= tickDepot();
        active |= tickBuffer();
        // 带 / 台 / 端口缓冲都没有可加工件 ⇒ 进度归零、发一次同步。
        if (!active) {
            clearProgress();
        }
    }

    /**
     * <b>端口输入槽的分选</b>：与传送带 / 置物台同一套配方与动力判据。
     *
     * <p>每 tick 对输入槽那一叠的 1 件推进 {@code bufferProgress}；完成后掷出料表，
     * 把产物合并进输出槽（4 格）。输出槽装不下 ⇒ 冻结在满进度、不吞料，
     * 等下游抽走后再结算。缺结构 / 缺配方 / 缺动力 ⇒ 冻结保留进度。
     *
     * @return 本 tick 输入槽是否有可加工件（用于保留进度镜像）
     */
    private boolean tickBuffer() {
        if (this.level == null) {
            return false;
        }
        ItemStack stack = this.input.getStackInSlot(0);
        if (stack.isEmpty()) {
            this.bufferProgress = 0;
            return false;
        }
        if (!isStructureFormed()) {
            if (this.bufferProgress > 0) {
                this.required = Math.max(1, this.bufferProgress);
                this.progress = this.bufferProgress;
                setSorting(false);
                syncIfDue();
                return true;
            }
            return false;
        }
        SortingRecipe recipe = findRecipe(stack);
        if (recipe == null) {
            if (this.bufferProgress > 0) {
                this.required = Math.max(1, this.bufferProgress);
                this.progress = this.bufferProgress;
                setSorting(false);
                syncIfDue();
                return true;
            }
            return false;
        }
        this.matched = true;
        int need = recipe.processingTime();
        this.required = need;
        if (!isPowered()) {
            setSorting(false);
            this.progress = Math.min(this.bufferProgress, need);
            syncIfDue();
            return true;
        }
        if (this.bufferProgress < need) {
            this.bufferProgress++;
            this.progress = this.bufferProgress;
            setSorting(true);
            syncIfDue();
            return true;
        }
        List<ItemStack> results = recipe.roll(this.level.getRandom());
        if (!canFitOutputs(results)) {
            setSorting(false);
            this.progress = need;
            syncIfDue();
            return true;
        }
        this.input.extractItem(0, 1, false);
        for (ItemStack result : results) {
            insertOutput(result);
        }
        this.bufferProgress = 0;
        resetProgress();
        syncIfDue();
        return true;
    }

    /** 4 格产物槽是否装得下这次掷出的全部产物（不改动真实槽）。 */
    private boolean canFitOutputs(List<ItemStack> results) {
        ItemStack[] sim = new ItemStack[this.output.getSlots()];
        for (int i = 0; i < sim.length; i++) {
            sim[i] = this.output.getStackInSlot(i).copy();
        }
        for (ItemStack result : results) {
            if (result.isEmpty()) {
                continue;
            }
            int remaining = result.getCount();
            for (int i = 0; i < sim.length && remaining > 0; i++) {
                if (sim[i].isEmpty()) {
                    int moved = Math.min(remaining, result.getMaxStackSize());
                    sim[i] = result.copyWithCount(moved);
                    remaining -= moved;
                } else if (ItemStack.isSameItemSameComponents(sim[i], result)) {
                    int room = Math.min(sim[i].getMaxStackSize(), 64) - sim[i].getCount();
                    if (room > 0) {
                        int moved = Math.min(remaining, room);
                        sim[i] = sim[i].copyWithCount(sim[i].getCount() + moved);
                        remaining -= moved;
                    }
                }
            }
            if (remaining > 0) {
                return false;
            }
        }
        return true;
    }

    /** 把产物合并进 4 格产物槽（绕过只出不进的 {@code isItemValid}，只由 BE 内部调用）。 */
    private void insertOutput(ItemStack result) {
        if (result.isEmpty()) {
            return;
        }
        int remaining = result.getCount();
        for (int i = 0; i < this.output.getSlots() && remaining > 0; i++) {
            ItemStack current = this.output.getStackInSlot(i);
            if (current.isEmpty()) {
                int moved = Math.min(remaining, result.getMaxStackSize());
                this.output.setStackInSlot(i, result.copyWithCount(moved));
                remaining -= moved;
            } else if (ItemStack.isSameItemSameComponents(current, result)) {
                int room = Math.min(current.getMaxStackSize(), 64) - current.getCount();
                if (room > 0) {
                    int moved = Math.min(remaining, room);
                    this.output.setStackInSlot(i, current.copyWithCount(current.getCount() + moved));
                    remaining -= moved;
                }
            }
        }
    }

    /**
     * <b>控制器被拆时把输入 / 输出端口缓冲吐到世界里</b>（由方块 {@code onRemove} 调）。
     * <p>不吐的话，拆掉中控台，端口缓冲里的料与产物静默消失。
     */
    public void dropContents() {
        if (this.level == null || this.level.isClientSide) {
            return;
        }
        dropHandler(this.input);
        dropHandler(this.output);
        this.bufferProgress = 0;
        setChanged();
    }

    private void dropHandler(ItemStackHandler handler) {
        for (int i = 0; i < handler.getSlots(); i++) {
            ItemStack stack = handler.getStackInSlot(i);
            if (stack.isEmpty()) {
                continue;
            }
            Block.popResource(this.level, this.worldPosition, stack.copy());
            handler.setStackInSlot(i, ItemStack.EMPTY);
        }
    }

    /** @return 本 tick 是否真的在推进某一件（用于接续进度镜像） */
    private boolean tickBelt() {
        BeltBlockEntity belt = beltBelow(1);
        if (belt == null) {
            belt = beltBelow(2);
        }
        if (belt == null) {
            return false;
        }
        TransportedItemStackHandlerBehaviour handler =
                belt.getBehaviour(TransportedItemStackHandlerBehaviour.TYPE);
        if (handler == null) {
            return false;
        }
        this.matched = false;
        handler.handleProcessingOnAllItems(this::processBeltItem);
        return this.matched;
    }

    /** 正下方 {@code dy} 格是不是传送带；是则返回它的 BE。 */
    private BeltBlockEntity beltBelow(int dy) {
        BlockPos pos = this.worldPosition.below(dy);
        if (this.level != null
                && this.level.getBlockState(pos).getBlock() instanceof BeltBlock
                && this.level.getBlockEntity(pos) instanceof BeltBlockEntity belt) {
            return belt;
        }
        return null;
    }

    /** 正下方 1 / 2 格的置物台坐标（必须先判方块类型，见 ProcessStation 的同一注释）。 */
    private BlockPos depotBelow() {
        BlockPos p = this.worldPosition.below();
        if (this.level != null && this.level.getBlockState(p).getBlock() instanceof DepotBlock) {
            return p;
        }
        BlockPos p2 = this.worldPosition.below(2);
        if (this.level != null && this.level.getBlockState(p2).getBlock() instanceof DepotBlock) {
            return p2;
        }
        return null;
    }

    /** @return 本 tick 置物台上是否回调到了至少一件 */
    private boolean tickDepot() {
        BlockPos below = depotBelow();
        if (below == null || this.level == null) {
            return false;
        }
        if (!(this.level.getBlockEntity(below) instanceof SmartBlockEntity smart)) {
            return false;
        }
        TransportedItemStackHandlerBehaviour handler =
                smart.getBehaviour(TransportedItemStackHandlerBehaviour.TYPE);
        if (handler == null) {
            return false;
        }
        this.matched = false;
        handler.handleProcessingOnAllItems(this::processDepotItem);
        return this.matched;
    }

    // ── 单件处理 ──────────────────────────────────────────────────────────

    /**
     * <b>传送带上单件物品的一次处理</b>。
     *
     * @param item Create 传进来的那一叠（可原地改 {@code processingTime}）
     * @return 交给带子行为表的处理结果
     */
    private TransportedResult processBeltItem(TransportedItemStack item) {
        if (item.stack.isEmpty()) {
            item.locked = false;
            return TransportedResult.doNothing();
        }
        if (!isStructureFormed()) {
            if (item.processingTime > 0) {
                // 🔴 停机保留进度：已开工物品遇结构未成型 ⇒ 锁住冻结（不清零、不放行）。
                return freezeBeltItem(item, item.processingTime);
            }
            // 未成型：未开工物品不加工、不锁料，直接放行。
            item.locked = false;
            item.processingTime = 0;
            return TransportedResult.doNothing();
        }
        SortingRecipe recipe = findRecipe(item.stack);
        if (recipe == null) {
            if (item.processingTime > 0) {
                // 🔴 停机保留进度：已开工但配方暂不可用 ⇒ 锁住冻结。
                return freezeBeltItem(item, item.processingTime);
            }
            item.locked = false;
            item.processingTime = 0;
            return TransportedResult.doNothing();
        }
        this.matched = true;
        int need = recipe.processingTime();
        this.required = need;
        // 有配方但没动力：锁住等（同 Create 压床）。
        if (!isPowered()) {
            item.locked = true;
            setSorting(false);
            this.progress = Math.min(item.processingTime, need);
            syncIfDue();
            return TransportedResult.doNothing();
        }
        if (item.processingTime < need) {
            item.processingTime++;
            item.locked = true;
            // 钉在本段中心，避免带子把物品推出加工位。
            item.beltPosition = (float) Math.floor(item.beltPosition) + 0.5F;
            this.progress = item.processingTime;
            setSorting(true);
            syncIfDue();
            return TransportedResult.doNothing();
        }
        // 完成：掷出料表（尾矿必出 + 稀有矿独立掷骰）。
        List<ItemStack> results = recipe.roll(this.level.getRandom());
        List<TransportedItemStack> outs = new ArrayList<>(results.size());
        for (ItemStack result : results) {
            TransportedItemStack out = item.copy();
            out.stack = result;
            out.processingTime = 0;
            outs.add(out);
        }
        resetProgress();

        int count = item.stack.getCount();
        if (BeltBatch.needsSplit(count)) {
            TransportedItemStack held = item.copy();
            held.stack = item.stack.copyWithCount(BeltBatch.remainderCount(count));
            held.processingTime = 0;
            held.locked = true;   // 余数下一 tick 继续被本段 HOLD
            return TransportedResult.convertToAndLeaveHeld(outs, held);
        }
        item.locked = false;
        if (outs.isEmpty()) {
            return TransportedResult.removeItem();
        }
        return TransportedResult.convertTo(outs);
    }

    /**
     * <b>置物台上单件物品的一次处理</b>（{@code DepotBehaviour} 不替我们加
     * {@code processingTime}，所以这里自己加）。
     *
     * @param item 台面上的那一叠
     * @return 交给置物台行为表的处理结果
     */
    private TransportedResult processDepotItem(TransportedItemStack item) {
        if (item.stack.isEmpty()) {
            return TransportedResult.doNothing();
        }
        if (!isStructureFormed()) {
            if (item.processingTime > 0) {
                return freezeDepotItem(item);   // 停机保留进度
            }
            item.processingTime = 0;
            return TransportedResult.doNothing();
        }
        SortingRecipe recipe = findRecipe(item.stack);
        if (recipe == null) {
            if (item.processingTime > 0) {
                return freezeDepotItem(item);   // 停机保留进度
            }
            item.processingTime = 0;
            return TransportedResult.doNothing();
        }
        this.matched = true;
        int need = recipe.processingTime();
        this.required = need;
        if (!isPowered()) {
            setSorting(false);
            this.progress = Math.min(item.processingTime, need);
            syncIfDue();
            return TransportedResult.doNothing();
        }
        if (item.processingTime < need) {
            item.processingTime++;
            this.progress = item.processingTime;
            setSorting(true);
            syncIfDue();
            return TransportedResult.doNothing();
        }
        List<ItemStack> results = recipe.roll(this.level.getRandom());
        List<TransportedItemStack> outs = new ArrayList<>(results.size());
        for (ItemStack result : results) {
            TransportedItemStack out = item.copy();
            out.stack = result;
            out.processingTime = 0;
            outs.add(out);
        }
        resetProgress();

        int count = item.stack.getCount();
        if (BeltBatch.needsSplit(count)) {
            TransportedItemStack held = item.copy();
            held.stack = item.stack.copyWithCount(BeltBatch.remainderCount(count));
            held.processingTime = 0;
            return TransportedResult.convertToAndLeaveHeld(outs, held);
        }
        if (outs.isEmpty()) {
            return TransportedResult.removeItem();
        }
        return TransportedResult.convertTo(outs);
    }

    /**
     * <b>传送带已开工物品的停机冻结</b>：锁住、钉位、保留 {@code processingTime} 与进度镜像
     * （缺动力 / 缺配方 / 结构未成型的共同落点；条件恢复后从原进度续跑）。
     */
    private TransportedResult freezeBeltItem(TransportedItemStack item, int need) {
        item.locked = true;
        item.beltPosition = (float) Math.floor(item.beltPosition) + 0.5F;
        this.required = Math.max(1, need);
        this.progress = Math.min(item.processingTime, this.required);
        setSorting(false);
        syncIfDue();
        return TransportedResult.doNothing();
    }

    /** <b>置物台物品的停机冻结</b>：保留 {@code processingTime} 并刷新进度镜像。 */
    private TransportedResult freezeDepotItem(TransportedItemStack item) {
        this.required = Math.max(1, item.processingTime);
        this.progress = Math.min(item.processingTime, this.required);
        setSorting(false);
        syncIfDue();
        return TransportedResult.doNothing();
    }

    /** 查分选配方；没有返回 {@code null}。 */
    private SortingRecipe findRecipe(ItemStack stack) {
        if (stack.isEmpty() || this.level == null) {
            return null;
        }
        RecipeManager manager = this.level.getRecipeManager();
        Object version = manager.getRecipes();
        ResearchState researchState = this.level instanceof ServerLevel server
                ? ResearchSavedData.get(server).state() : null;
        if (this.recipeLookupCached
                && this.recipeLookupManager == manager
                && this.recipeLookupVersion == version
                && this.recipeLookupResearch == researchState
                && (researchState == null || this.recipeLookupDone.equals(researchState.done()))
                && ItemStack.matches(this.recipeLookupInput, stack)) {
            return this.recipeLookupResult;
        }
        // 🔴 科研门禁（ResearchGate）：未解锁的配方视作不存在。
        SortingRecipe result = ResearchRecipes.find(this.level, ModRecipes.SORTING.get(), new SortingRecipe.Input(stack))
                .map(RecipeHolder::value)
                .orElse(null);
        this.recipeLookupCached = true;
        this.recipeLookupManager = manager;
        this.recipeLookupVersion = version;
        this.recipeLookupResearch = researchState;
        this.recipeLookupDone = researchState == null ? Set.of() : Set.copyOf(researchState.done());
        this.recipeLookupInput = stack.copy();
        this.recipeLookupResult = result;
        return result;
    }

    // ── 进度镜像 / 同步 ────────────────────────────────────────────────────

    /** 设置「正在分选」标志；变化时立即广播一次。 */
    private void setSorting(boolean value) {
        if (this.sorting != value) {
            this.sorting = value;
            sendData();
        }
    }

    /** 清掉进度镜像（空闲）。 */
    private void clearProgress() {
        if (this.sorting || this.progress != 0 || this.required != 0) {
            this.sorting = false;
            this.progress = 0;
            this.required = 0;
            sendData();
        }
    }

    /** 完成一次后归零，但保持「在跑」直到下一次回调重新置位。 */
    private void resetProgress() {
        this.progress = 0;
        this.required = 0;
    }

    /** 每 {@link SortingBalance#SYNC_INTERVAL} 刻广播一次进度。 */
    private void syncIfDue() {
        if (++this.syncTicks >= SortingBalance.SYNC_INTERVAL) {
            this.syncTicks = 0;
            sendData();
        }
    }

    // ── 护目镜 ────────────────────────────────────────────────────────────

    @Override
    public boolean addToGoggleTooltip(List<Component> tooltip, boolean isPlayerSneaking) {
        tooltip.add(Component.translatable("block.unit_operations.sorting_table"));
        // 词条第 1 个参数 = 需求应力（SU），第 2 个参数 = 实际占用（SU）：两者同为 SortingBalance.STRESS_SU。
        tooltip.add(Component.translatable("tooltip.unit_operations.sorting.power",
                        (int) SortingBalance.STRESS_SU, (int) SortingBalance.STRESS_SU)
                .withStyle(ChatFormatting.GOLD));
        tooltip.add(Component.translatable("tooltip.unit_operations.sorting.speed",
                        String.format(java.util.Locale.ROOT, "%.1f", Math.abs(kineticSpeed())))
                .withStyle(ChatFormatting.GRAY));
        tooltip.add(Component.translatable(this.sorting
                        ? "tooltip.unit_operations.station.running"
                        : "tooltip.unit_operations.station.idle")
                .withStyle(this.sorting ? ChatFormatting.GREEN : ChatFormatting.DARK_GRAY));
        if (this.required > 0) {
            tooltip.add(Component.translatable("tooltip.unit_operations.sorting.progress",
                            this.progress, this.required)
                    .withStyle(ChatFormatting.AQUA));
        }
        tooltip.add(Component.translatable("tooltip.unit_operations.sorting.yield",
                        String.format(java.util.Locale.ROOT, "%.2f",
                                SortingBalance.TOTAL_ORE_CHANCE * 100.0D))
                .withStyle(ChatFormatting.LIGHT_PURPLE));
        return true;
    }

    // ── 存档 / 同步 ────────────────────────────────────────────────────────

    @Override
    protected void read(CompoundTag tag, HolderLookup.Provider registries, boolean clientPacket) {
        super.read(tag, registries, clientPacket);
        this.sorting = tag.getBoolean(KEY_SORTING);
        this.progress = tag.getInt(KEY_PROGRESS);
        this.required = tag.getInt(KEY_REQUIRED);
        this.structureFormed = tag.getBoolean(KEY_FORMED);
        this.structureValidated = tag.getBoolean(KEY_VALIDATED);
        this.mismatch = tag.getIntArray(KEY_MISMATCH);
        this.input.deserializeNBT(registries, tag.getCompound(KEY_INPUT));
        this.output.deserializeNBT(registries, tag.getCompound(KEY_OUTPUT));
        this.bufferProgress = tag.getInt(KEY_BUFFER_PROGRESS);
        this.manualRunEnabled = tag.contains(KEY_MANUAL_RUN)
                ? tag.getBoolean(KEY_MANUAL_RUN) : ManualRunControl.DEFAULT_ENABLED;
        if (!clientPacket) {
            // 载入后重新核对一次，避免用旧缓存跑料。
            this.validateQueued = true;
            // 服务端只把这三个当「上一 tick 的镜像」；真实进度在物品的 processingTime 上，
            // 读档后由 tick 重新算。先归零，避免读档瞬间护目镜显示上一次的旧进度。
            this.sorting = false;
            this.progress = 0;
            this.required = 0;
        }
    }

    @Override
    protected void write(CompoundTag tag, HolderLookup.Provider registries, boolean clientPacket) {
        super.write(tag, registries, clientPacket);
        tag.putBoolean(KEY_SORTING, this.sorting);
        tag.putInt(KEY_PROGRESS, this.progress);
        tag.putInt(KEY_REQUIRED, this.required);
        tag.putBoolean(KEY_FORMED, this.structureFormed);
        tag.putBoolean(KEY_VALIDATED, this.structureValidated);
        tag.putIntArray(KEY_MISMATCH, this.mismatch);
        tag.put(KEY_INPUT, this.input.serializeNBT(registries));
        tag.put(KEY_OUTPUT, this.output.serializeNBT(registries));
        tag.putInt(KEY_BUFFER_PROGRESS, this.bufferProgress);
        tag.putBoolean(KEY_MANUAL_RUN, this.manualRunEnabled);
    }

    /**
     * 应力占用 = {@link SortingBalance#STRESS_SU}。
     * <p>分选机是纯应力机器（没有 FE 端口），所以恒返回正数。
     */
    @Override
    public float calculateStressApplied() {
        return SortingBalance.STRESS_SU;
    }

    /** 通用端口视图：只插（输入口）/ 只抽（输出口）。语义同工站 / 气体机的 ItemPortView。 */
    private static final class PortView implements IItemHandler {

        private final ItemStackHandler handler;
        private final boolean insertAllowed;

        PortView(ItemStackHandler handler, boolean insertAllowed) {
            this.handler = handler;
            this.insertAllowed = insertAllowed;
        }

        @Override
        public int getSlots() {
            return this.handler.getSlots();
        }

        @Override
        public ItemStack getStackInSlot(int slot) {
            return this.handler.getStackInSlot(slot);
        }

        @Override
        public ItemStack insertItem(int slot, ItemStack stack, boolean simulate) {
            if (!this.insertAllowed) {
                return stack;
            }
            return this.handler.insertItem(slot, stack, simulate);
        }

        @Override
        public ItemStack extractItem(int slot, int amount, boolean simulate) {
            if (this.insertAllowed) {
                return ItemStack.EMPTY;
            }
            return this.handler.extractItem(slot, amount, simulate);
        }

        @Override
        public int getSlotLimit(int slot) {
            return this.handler.getSlotLimit(slot);
        }

        @Override
        public boolean isItemValid(int slot, ItemStack stack) {
            return this.insertAllowed && this.handler.isItemValid(slot, stack);
        }
    }

    // ── ContainerData（SortingTableMenu 的数据槽）────────────────────────────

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
        return switch (index) {
            case DATA_PROGRESS -> this.progress;
            case DATA_REQUIRED -> this.required;
            case DATA_SORTING -> this.sorting ? 1 : 0;
            case DATA_POWERED -> isPowered() ? 1 : 0;
            case DATA_STRUCTURE -> !this.structureValidated ? 0
                    : (this.structureFormed ? 1 : 2);
            case DATA_MISMATCH -> this.mismatch.length;
            case DATA_SPEED -> Math.round(Math.abs(kineticSpeed()) * 10.0F);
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

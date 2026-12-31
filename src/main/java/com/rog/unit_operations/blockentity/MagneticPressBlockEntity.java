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
import com.rog.unit_operations.block.MachineEnergyStorage;
import com.rog.unit_operations.block.ManualRunControl;
import com.rog.unit_operations.block.ManualRunnable;
import com.rog.unit_operations.block.MagneticPressBalance;
import com.rog.unit_operations.block.MagneticPressBlock;
import com.rog.unit_operations.block.PoolGeometry;
import com.rog.unit_operations.bootstrap.ModMagneticPress;
import com.rog.unit_operations.multiblock.ItemPortSemantics;
import com.rog.unit_operations.multiblock.MachineRole;
import com.rog.unit_operations.multiblock.MachineSpec;
import com.rog.unit_operations.multiblock.MachineSpecs;
import com.rog.unit_operations.multiblock.MachineValidationGate;
import com.rog.unit_operations.multiblock.MagneticPressProcess;
import com.rog.unit_operations.recipe.MagneticPressRecipe;
import com.rog.unit_operations.recipe.ModRecipes;
import com.rog.unit_operations.multiblock.MultiblockController;
import com.simibubi.create.api.equipment.goggles.IHaveGoggleInformation;

import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.RecipeHolder;
import net.minecraft.world.item.crafting.RecipeManager;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.neoforged.neoforge.energy.IEnergyStorage;
import net.neoforged.neoforge.items.IItemHandler;
import net.neoforged.neoforge.items.ItemStackHandler;

import java.util.Arrays;
import java.util.List;
import java.util.Set;

/**
 * <b>磁压机多方块控制器 BE</b> —— 结构状态机 + 内部输入/输出槽 + FE 罐 + 加工。
 *
 * <h2>🔴 它取代了什么（旧单方块形态已删除）</h2>
 * 旧版继承 Create {@code MechanicalPressBlockEntity}，在传送带 / 置物台上压物品，
 * 应力与压头动画都由 Create 负责。新版是<b>自成一体的多方块机器</b>：
 * <ul>
 *   <li><b>结构</b>：按 {@link MachineSpecs#MAGNETIC_PRESS} 核 45 格；</li>
 *   <li><b>料</b>：内部槽 0 = 输入、槽 1 = 输出；外部只能从端口进 / 出；</li>
 *   <li><b>电</b>：{@link MachineEnergyStorage}；FE 只从 {@code machine_fe_port} 进；</li>
 *   <li><b>动力</b>：不自己接轴；读 {@code machine_stress_port} 的转速；</li>
 *   <li><b>加工</b>：按输入槽物品查 {@code RecipeManager} 的 {@code unit_operations:magnetic_press}
 *       配方（{@link MagneticPressRecipe}）；进度 / 完成读配方字段（数据驱动）。</li>
 * </ul>
 *
 * <h2>🔴 未成型 ⇒ 不加工、不吃电、不吃应力</h2>
 * {@link #serverTick()} 在 {@code !structureFormed} 时直接 return（并把进度归零）。
 * 应力本身由端口 BE 的 {@code calculateStressApplied()} 记在端口网络上，
 * 但控制器不读转速、不推进 —— 等于机器停转。
 *
 * <h2>🔴 未加载区块 ⇒ 本次不下结论</h2>
 * 45 格里只要有一格在未加载区块，{@link #runStructureValidation()} 就<b>不写</b>
 * {@code formed/missing}，而是保留上一次态并下 tick 重试（见
 * {@link MachineValidationGate}）。否则玩家走远一个区块就会看到机器「无故散架」。
 *
 * <h2>🔴 结构事件的覆盖范围（如实记）</h2>
 * <ul>
 *   <li>端口 / 控制器放拆 ⇒ 立即排一次核对；</li>
 *   <li>控制器紧邻格变化 ⇒ {@code neighborChanged} 排一次；</li>
 *   <li>🔸 复用 Create / 原版结构件<b>没有</b>我们的钩子 ⇒ 由
 *       {@code MachineStructureEvents} 的全局 {@code BlockEvent.BreakEvent} /
 *       {@code EntityPlaceEvent} 在 5×5×5 小范围里找控制器，立即排核对；</li>
 *   <li>爆炸 / 活塞 / 其它模组直接改方块<b>不发</b>上述事件 ⇒ 仍由
 *       {@link #WATCHDOG_TICKS}（100 tick = 5 秒）的低频兜底发现。只读 45 格，
 *       <b>不是每 tick 扫描</b>；等更完整的事件系统落地后可撤掉这条兜底。</li>
 * </ul>
 *
 * <h2>🔴 同步给客户端</h2>
 * 护目镜在客户端读 BE。结构态 / 进度 / 电量必须经 {@link #getUpdateTag} +
 * {@link #getUpdatePacket} + {@code sendBlockUpdated} 送到客户端；否则护目镜
 * 永远显示「正在核对」。
 */
public class MagneticPressBlockEntity extends BlockEntity
        implements MultiblockController, IHaveGoggleInformation, ContainerData, ManualRunnable {

    // ── 面板数据槽（MagneticPressMenu / Screen 共用）────────────────────────
    public static final int DATA_PROGRESS = 0;
    public static final int DATA_PROCESSING_TIME = 1;
    public static final int DATA_ENERGY = 2;
    public static final int DATA_STRUCTURE = 3;
    public static final int DATA_MISMATCH = 4;
    /** 转速 × 10（0.1 RPM 精度；客户端除 10 显示）。 */
    public static final int DATA_SPEED = 5;
    /** 面板状态码：0 核对中 / 1 未成型 / 2 待机无配方 / 3 应力不足或过载 / 4 缺电 / 5 原料不足或不匹配 / 6 输出满 / 7 压制中。 */
    public static final int DATA_STATUS = 6;
    /** 手动运行开关（2026-12-30）：1 = 已开始 / 可推进；0 = 已停止 / 默认待机（再按恢复）。 */
    public static final int DATA_MANUAL_RUN = 7;
    /** 面板数据槽总数。 */
    public static final int DATA_COUNT = 8;

    /** 客户端数据槽镜像（ContainerData.set 只写这里）。 */
    private final int[] syncedMirror = new int[DATA_COUNT];

    // ── 存档键 ────────────────────────────────────────────────────────────
    private static final String KEY_ENERGY = "Energy";
    private static final String KEY_ITEMS = "Items";
    private static final String KEY_PROGRESS = "Progress";
    private static final String KEY_FORMED = "Formed";
    private static final String KEY_VALIDATED = "Validated";
    private static final String KEY_MISMATCH = "Mismatch";
    /** 当前（或最近一条）配方的单周期刻数 —— 仅给护目镜百分比显示，随方块更新同步给客户端。 */
    private static final String KEY_PROCESSING_TIME = "ProcessingTime";
    /** 当前进度所属的配方 id（换配方才清进度；空串 = 无配方 / 无输入）。 */
    private static final String KEY_ACTIVE_RECIPE = "ActiveRecipe";
    /** 手动运行开关（2026-12-30；默认待机，见 {@link ManualRunControl}）。 */
    private static final String KEY_MANUAL_RUN = ManualRunControl.NBT_KEY;

    /**
     * 低频兜底重验间隔（tick）—— 与所有控制器共用
     * {@link MultiblockController#WATCHDOG_TICKS}（20 tick = 1 秒）。
     * <p>玩家放 / 拆方块已由 {@code MachineStructureEvents} 立即通知；这条只兜
     * 爆炸 / 活塞 / 其它模组改方块这些不发方块事件的路径。
     */
    private static final int WATCHDOG_TICKS = MultiblockController.WATCHDOG_TICKS;

    /** 客户端同步节流（tick）：进度 / 电量变化不需要每 tick 发包。 */
    private static final int SYNC_INTERVAL_TICKS = 20;

    /** FE 蓄电罐（只进不出；内部走 consume）。 */
    private final MachineEnergyStorage energy =
            new MachineEnergyStorage(MagneticPressBalance.ENERGY_CAPACITY,
                    MagneticPressBalance.MAX_RECEIVE);

    /**
     * 内部槽：0 = 输入、1 = 输出。
     * <p>🔴 不在底层 handler 里按槽拒插：内部加工要能往槽 1 塞产物，而
     * {@code ItemStackHandler#insertItem} 会走 {@code isItemValid}。外部「只进 / 只出」
     * 由 {@link SlotView} 包一层实现（真值表在 {@link ItemPortSemantics}）。
     */
    private final ItemStackHandler items = new ItemStackHandler(2) {
        @Override
        protected void onContentsChanged(int slot) {
            setChanged();
        }
    };

    /** 输入口视图（只插入、不可抽取）。 */
    private final IItemHandler inputView = new SlotView(MachineRole.ITEM_IN);
    /** 输出口视图（只抽取、不可插入）。 */
    private final IItemHandler outputView = new SlotView(MachineRole.ITEM_OUT);

    // ── 结构状态 ──────────────────────────────────────────────────────────
    private boolean structureFormed;
    private boolean structureValidated;
    private boolean validateQueued = true;
    private int[] mismatch = new int[0];

    // ── 加工状态 ──────────────────────────────────────────────────────────
    private int progress;
    private String activeRecipeId = "";
    private int recipeProcessingTime = 1;
    /** 手动运行开关（2026-12-30；默认 {@link ManualRunControl#DEFAULT_ENABLED} = false 待机）。 */
    private boolean manualRunEnabled = ManualRunControl.DEFAULT_ENABLED;

    // 配方查询按「输入签名 + 研究进度 + 配方表版本」缓存（含 miss），不每 tick 全表匹配。
    private boolean recipeLookupCached;
    private RecipeManager recipeLookupManager;
    private Object recipeLookupVersion;
    private ResearchState recipeLookupResearch;
    private Set<String> recipeLookupDone = Set.of();
    private ItemStack recipeLookupInput = ItemStack.EMPTY;
    private RecipeHolder<MagneticPressRecipe> recipeLookupHolder;
    private int watchdog;
    private int syncCooldown;
    private boolean clientDirty;

    public MagneticPressBlockEntity(BlockPos pos, BlockState state) {
        this(ModMagneticPress.BE.get(), pos, state);
    }

    public MagneticPressBlockEntity(BlockEntityType<?> type, BlockPos pos, BlockState state) {
        super(type, pos, state);
    }

    // ── MultiblockController ──────────────────────────────────────────────

    @Override
    public MachineSpec spec() {
        return MachineSpecs.MAGNETIC_PRESS;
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
    public net.minecraft.core.Direction controllerFacing() {
        BlockState state = getBlockState();
        return state.hasProperty(MagneticPressBlock.FACING)
                ? state.getValue(MagneticPressBlock.FACING)
                : net.minecraft.core.Direction.NORTH;
    }

    @Override
    public IEnergyStorage energyStorage() {
        return this.energy;
    }

    @Override
    public IItemHandler inputItems() {
        return this.inputView;
    }

    @Override
    public IItemHandler outputItems() {
        return this.outputView;
    }

    /**
     * 面板菜单用：内部物品库存本体（槽 0 输入 / 槽 1 输出）。
     * <p>不暴露为能力（外部仍只走 {@link #inputItems()} / {@link #outputItems()} 单向口）。
     */
    public ItemStackHandler itemsHandler() {
        return this.items;
    }

    @Override
    public float kineticSpeed() {
        MachineStressPortBlockEntity port = stressPort();
        return port != null ? port.getSpeed() : 0.0F;
    }

    /** 应力端口当前是否过载（Create 网络容量不够付 {@link #stressApplied()} 的 8 SU）。 */
    private boolean kineticOverStressed() {
        MachineStressPortBlockEntity port = stressPort();
        return port != null && port.isOverStressed();
    }

    /**
     * 本机应力门（2026-12-31 统一口径：需求 = {@link MagneticPressBalance#STRESS_SU} SU，不再读配方 {@code min_rpm}）：
     * 应力端口接入、网络不过载，且确实在转（{@link MagneticPressProcess#stressReady} → |转速| ≥ 1 RPM）。
     * 过载时端口 {@code getSpeed()} 不一定归零，故过载必须单独判。
     */
    private boolean stressPowerReady() {
        return !kineticOverStressed()
                && MagneticPressProcess.stressReady(kineticSpeed(), MagneticPressBalance.STRESS_SU);
    }

    /** 应力端口 BE（按布局 STRESS 格反查）；端口缺失 / 方块未加载 ⇒ {@code null}。 */
    private MachineStressPortBlockEntity stressPort() {
        MachineSpec spec = spec();
        int cell = spec.findCellByRole(MachineRole.STRESS);
        if (cell < 0 || this.level == null) {
            return null;
        }
        int[] offset = spec.worldOffset(cell, machineFacingIndex());
        BlockPos portPos = this.worldPosition.offset(offset[0], offset[1], offset[2]);
        return this.level.getBlockEntity(portPos)
                instanceof MachineStressPortBlockEntity port ? port : null;
    }

    /**
     * 本机占用的应力（SU）。
     * <p>🔴 <b>未成型 ⇒ 0</b>：用户口径「未成型不加工、不吃电/应力」。应力端口 BE 会
     * 反查控制器并把这个值交给 Create 网络；若这里恒返回 8，结构没搭完的端口也会
     * 白吃网络应力，等于「机器散着也扣动力」。
     */
    @Override
    public float stressApplied() {
        return this.structureFormed ? MagneticPressBalance.STRESS_SU : 0.0F;
    }

    // ── 结构核对 ──────────────────────────────────────────────────────────

    /** 控制器当前整机朝向（0..3，走 PoolGeometry，不另抄映射）。 */
    private int machineFacingIndex() {
        BlockState state = getBlockState();
        if (state.hasProperty(MagneticPressBlock.FACING)) {
            return PoolGeometry.facingIndexFrom2D(
                    state.getValue(MagneticPressBlock.FACING).get2DDataValue());
        }
        return MachineSpec.NORTH;
    }

    /**
     * <b>真做一次 45 格核对</b>。
     *
     * @return 判定结果；{@code null} = 客户端 / 没有世界 / 本次因未加载<b>不下结论</b>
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
            int[] offset = spec.worldOffset(cell, machineFacing);
            BlockPos p = this.worldPosition.offset(offset[0], offset[1], offset[2]);
            if (!this.level.isLoaded(p)) {
                // 🔴 未加载 ⇒ 本次不下结论：暂停加工，但保留上一次 formed，下 tick 重试。
                //    走纯类闸门拿状态，保证「未加载」与「未成型」在类型上就分开。
                if (MachineValidationGate.decide(false, false)
                        != MachineValidationGate.Status.PENDING_UNLOADED) {
                    throw new IllegalStateException("结构闸门把未加载误判成结论");
                }
                this.validateQueued = true;
                if (this.structureValidated) {
                    this.structureValidated = false;
                    markDirtySync();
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
        boolean mismatchChanged = !Arrays.equals(this.mismatch, newMismatch);
        this.mismatch = newMismatch;
        // 全部格已加载 ⇒ 这一次可以下结论；状态机只认闸门给的两种结论。
        MachineValidationGate.Status status =
                MachineValidationGate.decide(true, result.formed());
        this.structureValidated = MachineValidationGate.isConclusive(status);
        applyFormed(status == MachineValidationGate.Status.FORMED);
        if (mismatchChanged) {
            // 未成型时每补对一格都要让客户端护目镜看到新的缺格数。
            markDirtySync();
        }
        return result;
    }

    /** 把成型态写下去（先判等：没变就不发包），并在切换时刷 palette。 */
    private void applyFormed(boolean value) {
        if (this.structureFormed == value) {
            return;
        }
        this.structureFormed = value;
        // 🔴 停机保留进度：未成型只停机冻结（progress / activeRecipeId 原样保留），
        //    结构补回后从原进度续跑。
        markDirtySync();
        if (this.level != null && !this.level.isClientSide) {
            applyPalette(value);
            // 2026-12-30：stressApplied() 随 structureFormed 变（未成型 0 / 成型 SU），
            // 成型态翻转时主动刷新应力端口网络，否则 SU 会卡 0 或残留。
            MachineStressPortBlockEntity port = stressPort();
            if (port != null) {
                port.refreshStress();
            }
        }
    }

    /**
     * 成型只变色：磁压机中控台与通用件刷 CLEAN / 拆解恢复 NEUTRAL。
     * <p>2026-11-26：中控台改为完整方块后，控制器格也带 palette 属性。
     */
    private void applyPalette(boolean formed) {
        if (this.level == null || this.level.isClientSide) {
            return;
        }
        MachineSpec spec = spec();
        int machineFacing = machineFacingIndex();
        MachinePalette.Palette palette = formed
                ? MachinePalette.Palette.CLEAN : MachinePalette.Palette.NEUTRAL;
        for (int cell = 0; cell < spec.cellCount(); cell++) {
            int[] o = spec.worldOffset(cell, machineFacing);
            BlockPos p = this.worldPosition.offset(o[0], o[1], o[2]);
            if (!this.level.isLoaded(p)) {
                continue;
            }
            BlockState there = this.level.getBlockState(p);
            if (!there.hasProperty(MachinePalette.PALETTE)
                    || there.getValue(MachinePalette.PALETTE) == palette) {
                continue;
            }
            this.level.setBlock(p, there.setValue(MachinePalette.PALETTE, palette),
                    Block.UPDATE_CLIENTS);
        }
    }

    // ── 服务端 tick：结构守卫 + 加工 ──────────────────────────────────────

    /** @return 手动运行开关是否已打开（true = 已开始 / 可推进；false = 已停止 / 待机）。 */
    @Override
    public boolean isManualRunEnabled() {
        return this.manualRunEnabled;
    }

    /**
     * 设置手动运行开关（服务端校验入口：客户端调用返回 false）。
     * <p>停止只冻结推进（不查配方、不因换配方清进度、不扣电 / 料），再按开始从原进度续跑。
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
        setChanged();
        syncNow();
        return true;
    }

    /** 服务端每 tick 一次（由 {@link MagneticPressBlock#getTicker} 挂）。 */
    public void serverTick() {
        if (this.level == null || this.level.isClientSide) {
            return;
        }
        if (this.validateQueued) {
            this.validateQueued = false;
            runStructureValidation();
        }
        // 低频兜底：复用结构件没有事件钩子，远处拆一格只能靠这条 5 秒重验发现。
        if (++this.watchdog >= WATCHDOG_TICKS) {
            this.watchdog = 0;
            runStructureValidation();
        }
        if (!this.structureFormed) {
            // 🔴 停机保留进度：未成型 ⇒ 冻结（不清 progress），结构补回后续跑。
            return;
        }
        if (!this.manualRunEnabled) {
            // 手动停止 / 默认待机（2026-12-30）：冻结进度 —— 不查配方、不换配方清进度、不扣电 / 料；
            // 已扣输入 / 进度 / 输出原样保留，再按开始从原进度续跑。
            if (++this.syncCooldown >= SYNC_INTERVAL_TICKS) {
                this.syncCooldown = 0;
                if (this.clientDirty) {
                    syncNow();
                }
            }
            return;
        }

        // 🔴 2026-12-26：按输入槽物品查配方表，周期 / 产物读配方字段；动力需求 2026-12-31 起统一按应力（STRESS_SU）。
        RecipeHolder<MagneticPressRecipe> holder = findRecipeHolder();
        MagneticPressRecipe recipe = holder == null ? null : holder.value();
        if (recipe != null) {
            this.recipeProcessingTime = recipe.processingTime();
        }
        String rid = holder == null ? "" : holder.id().toString();
        if (!rid.equals(this.activeRecipeId)) {
            // 换配方 / 无输入：只有这里才把进度清零从头开始。
            this.activeRecipeId = rid;
            if (this.progress != 0) {
                this.progress = 0;
                this.clientDirty = true;
                setChanged();
            }
        }
        int processingTime = recipe == null ? 1 : recipe.processingTime();
        boolean ready = recipe != null && canProcess(recipe);
        if (MagneticPressProcess.completesThisTick(this.progress, ready, processingTime)) {
            craftOne(recipe);
            this.progress = 0;
        } else {
            int next = MagneticPressProcess.nextProgress(this.progress, ready, processingTime);
            if (next != this.progress) {
                this.progress = next;
                this.clientDirty = true;
                setChanged();
            }
        }

        if (++this.syncCooldown >= SYNC_INTERVAL_TICKS) {
            this.syncCooldown = 0;
            if (this.clientDirty) {
                syncNow();
            }
        }
    }

    /**
     * 按输入槽那一叠查 {@code unit_operations:magnetic_press} 配方（与工位 / 分选同一套查表）。
     *
     * @return 命中的配方；输入为空 / 无配方时 {@code null}
     */
    private RecipeHolder<MagneticPressRecipe> findRecipeHolder() {
        if (this.level == null) {
            return null;
        }
        ItemStack input = this.items.getStackInSlot(0);
        if (input.isEmpty()) {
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
                && ItemStack.matches(this.recipeLookupInput, input)) {
            return this.recipeLookupHolder;
        }
        // 🔴 科研门禁（ResearchGate）：未解锁的配方视作不存在。
        RecipeHolder<MagneticPressRecipe> holder = ResearchRecipes.find(this.level, ModRecipes.MAGNETIC_PRESS.get(),
                new MagneticPressRecipe.Input(input)).orElse(null);
        this.recipeLookupCached = true;
        this.recipeLookupManager = manager;
        this.recipeLookupVersion = version;
        this.recipeLookupResearch = researchState;
        this.recipeLookupDone = researchState == null ? Set.of() : Set.copyOf(researchState.done());
        this.recipeLookupInput = input.copy();
        this.recipeLookupHolder = holder;
        return holder;
    }

    /**
     * @param recipe 本 tick 命中的配方
     * @return 本 tick 能否推进：应力需求（{@link MagneticPressBalance#STRESS_SU} SU：未过载且 |转速| ≥ 1 RPM）
     *         + 电 + 料对（按配方输入 / 数量）+ 出料空间。配方 {@code min_rpm} 不再参与判定。
     *         任何一条不满足 ⇒ false（<b>停机冻结</b>：不推进、不扣料、不扣电、不清进度）。
     */
    private boolean canProcess(MagneticPressRecipe recipe) {
        if (!stressPowerReady()) {
            return false;
        }
        if (!MagneticPressBalance.hasPower(this.energy.stored())) {
            return false;
        }
        ItemStack input = this.items.getStackInSlot(0);
        if (input.isEmpty() || input.getCount() < recipe.inputCount()
                || !recipe.matches(new MagneticPressRecipe.Input(input), this.level)) {
            return false;
        }
        ItemStack result = recipe.resultStack();
        ItemStack output = this.items.getStackInSlot(1);
        if (output.isEmpty()) {
            return true;
        }
        if (!ItemStack.isSameItemSameComponents(output, result)) {
            return false;
        }
        return output.getCount() + result.getCount() <= output.getMaxStackSize();
    }

    /** 结算一次压制：按配方扣输入、产产物、扣 FE；任何一步失败都不扣料。 */
    private void craftOne(MagneticPressRecipe recipe) {
        ItemStack input = this.items.extractItem(0, recipe.inputCount(), false);
        if (input.isEmpty()) {
            return;
        }
        ItemStack output = recipe.resultStack();
        ItemStack remainder = this.items.insertItem(1, output, false);
        if (!remainder.isEmpty()) {
            // 出料空间在 canProcess 里已查过；这里只是保险，失败就把输入还回去。
            this.items.insertItem(0, input, false);
            return;
        }
        this.energy.consume(MagneticPressBalance.FE_PER_PRESS);
        this.progress = 0;
        markDirtySync();
    }

    // ── 内容物安全掉出 ────────────────────────────────────────────────────

    /** 拆控制器时把输入 / 输出槽吐到世界里（用户口径：内容物安全掉出）。 */
    public void dropContents() {
        if (this.level == null || this.level.isClientSide) {
            return;
        }
        for (int slot = 0; slot < this.items.getSlots(); slot++) {
            ItemStack stack = this.items.getStackInSlot(slot);
            if (!stack.isEmpty()) {
                Block.popResource(this.level, this.worldPosition, stack);
                this.items.setStackInSlot(slot, ItemStack.EMPTY);
            }
        }
        setChanged();
    }

    // ── 物品口视图（只进 / 只出）──────────────────────────────────────────

    /**
     * <b>单向物品视图</b>：只看见控制器的一个槽，并按角色门控插入 / 抽取。
     * <p>🔴 槽下标与允许方向都从 {@link ItemPortSemantics} 问，不在这里写
     * {@code if (input)} —— 否则输入 / 输出口各写一遍，迟早有一边反了。
     */
    private final class SlotView implements IItemHandler {

        private final MachineRole role;

        SlotView(MachineRole role) {
            this.role = role;
        }

        private int controllerSlot() {
            return ItemPortSemantics.controllerSlot(this.role);
        }

        @Override
        public int getSlots() {
            return 1;   // 外部只看见这一扇门对应的那一个槽
        }

        @Override
        public ItemStack getStackInSlot(int slot) {
            return slot == 0 ? items.getStackInSlot(controllerSlot()) : ItemStack.EMPTY;
        }

        @Override
        public ItemStack insertItem(int slot, ItemStack stack, boolean simulate) {
            if (slot != 0 || !ItemPortSemantics.allowsInsert(this.role)) {
                return stack;
            }
            return items.insertItem(controllerSlot(), stack, simulate);
        }

        @Override
        public ItemStack extractItem(int slot, int amount, boolean simulate) {
            if (slot != 0 || !ItemPortSemantics.allowsExtract(this.role)) {
                return ItemStack.EMPTY;
            }
            return items.extractItem(controllerSlot(), amount, simulate);
        }

        @Override
        public int getSlotLimit(int slot) {
            return slot == 0 ? items.getSlotLimit(controllerSlot()) : 0;
        }

        @Override
        public boolean isItemValid(int slot, ItemStack stack) {
            return slot == 0 && ItemPortSemantics.allowsInsert(this.role)
                    && items.isItemValid(controllerSlot(), stack);
        }
    }

    // ── 客户端同步 ────────────────────────────────────────────────────────

    /** 标脏：下个同步窗口把结构 / 进度 / 电量推给客户端。 */
    private void markDirtySync() {
        this.clientDirty = true;
        setChanged();
    }

    /** 立刻发包（结构变化时走这条，不等节流）。 */
    private void syncNow() {
        if (this.level == null || this.level.isClientSide) {
            return;
        }
        this.clientDirty = false;
        setChanged();
        this.level.sendBlockUpdated(this.worldPosition, getBlockState(), getBlockState(),
                Block.UPDATE_ALL);
    }

    @Override
    public CompoundTag getUpdateTag(HolderLookup.Provider registries) {
        CompoundTag tag = new CompoundTag();
        tag.putBoolean(KEY_FORMED, this.structureFormed);
        tag.putBoolean(KEY_VALIDATED, this.structureValidated);
        tag.putInt(KEY_MISMATCH, this.mismatch.length);
        tag.putInt(KEY_PROGRESS, this.progress);
        tag.putInt(KEY_PROCESSING_TIME, this.recipeProcessingTime);
        tag.put(KEY_ENERGY, this.energy.serializeNBT(registries));
        tag.putBoolean(KEY_MANUAL_RUN, this.manualRunEnabled);
        return tag;
    }

    @Override
    public Packet<ClientGamePacketListener> getUpdatePacket() {
        return ClientboundBlockEntityDataPacket.create(this);
    }

    // ── 护目镜 / 状态文案 ─────────────────────────────────────────────────

    /**
     * <b>结构状态文案</b>（护目镜 / 空手右键共用）。
     * <p>🔴 键都走 lang，不把中文写死在 Java 里（工程口径：lang 键统一）。
     */
    public Component statusComponent() {
        if (!this.structureValidated) {
            return Component.translatable("tooltip.unit_operations.magnetic_press.pending");
        }
        if (this.structureFormed) {
            return Component.translatable("tooltip.unit_operations.magnetic_press.formed");
        }
        return Component.translatable("tooltip.unit_operations.magnetic_press.missing",
                this.mismatch.length);
    }

    @Override
    public boolean addToGoggleTooltip(List<Component> tooltip, boolean isPlayerSneaking) {
        tooltip.add(Component.translatable("block.unit_operations.magnetic_press"));
        tooltip.add(statusComponent());
        if (this.structureFormed) {
            tooltip.add(Component.translatable("tooltip.unit_operations.magnetic_press.energy",
                    this.energy.stored(), MagneticPressBalance.ENERGY_CAPACITY));
            tooltip.add(Component.translatable("tooltip.unit_operations.magnetic_press.speed",
                    String.format(java.util.Locale.ROOT, "%.1f", kineticSpeed())));
            tooltip.add(Component.translatable("tooltip.unit_operations.magnetic_press.progress",
                    MagneticPressProcess.percent(this.progress, this.recipeProcessingTime)));
        }
        return true;
    }

    // ── 存档 ──────────────────────────────────────────────────────────────

    @Override
    protected void saveAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.saveAdditional(tag, registries);
        tag.put(KEY_ENERGY, this.energy.serializeNBT(registries));
        tag.put(KEY_ITEMS, this.items.serializeNBT(registries));
        tag.putInt(KEY_PROGRESS, this.progress);
        tag.putString(KEY_ACTIVE_RECIPE, this.activeRecipeId == null ? "" : this.activeRecipeId);
        tag.putInt(KEY_PROCESSING_TIME, this.recipeProcessingTime);
        tag.putBoolean(KEY_FORMED, this.structureFormed);
        tag.putBoolean(KEY_VALIDATED, this.structureValidated);
        tag.putIntArray(KEY_MISMATCH, this.mismatch);
        tag.putBoolean(KEY_MANUAL_RUN, this.manualRunEnabled);
    }

    @Override
    protected void loadAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.loadAdditional(tag, registries);
        if (tag.contains(KEY_ENERGY)) {
            this.energy.deserializeNBT(registries, tag.get(KEY_ENERGY));
        }
        if (tag.contains(KEY_ITEMS)) {
            this.items.deserializeNBT(registries, tag.getCompound(KEY_ITEMS));
        }
        this.progress = tag.getInt(KEY_PROGRESS);
        this.manualRunEnabled = tag.contains(KEY_MANUAL_RUN)
                ? tag.getBoolean(KEY_MANUAL_RUN) : ManualRunControl.DEFAULT_ENABLED;
        this.activeRecipeId = tag.contains(KEY_ACTIVE_RECIPE) ? tag.getString(KEY_ACTIVE_RECIPE) : "";
        if (tag.contains(KEY_PROCESSING_TIME)) {
            this.recipeProcessingTime = Math.max(1, tag.getInt(KEY_PROCESSING_TIME));
        }
        this.structureFormed = tag.getBoolean(KEY_FORMED);
        this.structureValidated = tag.getBoolean(KEY_VALIDATED);
        this.mismatch = tag.getIntArray(KEY_MISMATCH);
        // 载入后必须重验：结构可能已被别的玩家 / 爆炸改过；载入时的存档态不可信。
        this.validateQueued = true;
    }

    // ── ContainerData（MagneticPressMenu 的数据槽）───────────────────────────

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
            case DATA_PROCESSING_TIME -> Math.max(1, this.recipeProcessingTime);
            case DATA_ENERGY -> this.energy.stored();
            case DATA_STRUCTURE -> !this.structureValidated ? 0
                    : (this.structureFormed ? 1 : 2);
            case DATA_MISMATCH -> this.mismatch.length;
            case DATA_SPEED -> Math.round(Math.abs(kineticSpeed()) * 10.0F);
            case DATA_STATUS -> panelStatusCode();
            case DATA_MANUAL_RUN -> this.manualRunEnabled ? 1 : 0;
            default -> 0;
        };
    }

    /** 面板状态码：与 {@link #serverTick()} 的推进判据同一顺序（不改账、只读）。 */
    private int panelStatusCode() {
        if (!this.structureValidated) {
            return 0;
        }
        if (!this.structureFormed) {
            return 1;
        }
        if (this.level == null) {
            return 2;
        }
        RecipeHolder<MagneticPressRecipe> holder = findRecipeHolder();
        MagneticPressRecipe recipe = holder == null ? null : holder.value();
        if (recipe == null) {
            return 2;
        }
        if (!stressPowerReady()) {
            return 3;
        }
        if (!MagneticPressBalance.hasPower(this.energy.stored())) {
            return 4;
        }
        ItemStack input = this.items.getStackInSlot(0);
        if (input.isEmpty() || input.getCount() < recipe.inputCount()
                || !recipe.matches(new MagneticPressRecipe.Input(input), this.level)) {
            return 5;
        }
        ItemStack result = recipe.resultStack();
        ItemStack output = this.items.getStackInSlot(1);
        if (!output.isEmpty() && (!ItemStack.isSameItemSameComponents(output, result)
                || output.getCount() + result.getCount() > output.getMaxStackSize())) {
            return 6;
        }
        return 7;
    }

    @Override
    public void set(int index, int value) {
        if (index >= 0 && index < DATA_COUNT) {
            this.syncedMirror[index] = value;
        }
    }
}

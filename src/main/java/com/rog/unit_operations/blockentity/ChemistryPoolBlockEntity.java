/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.blockentity;

import com.rog.unit_operations.research.ResearchRecipes;

import com.rog.unit_operations.block.MachineFluidPortRefresh;
import com.rog.unit_operations.block.MachinePalette;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.ChemistryPoolBalance;
import com.rog.unit_operations.block.ChemistryPoolBlock;
import com.rog.unit_operations.block.GasMachineBalance;
import com.rog.unit_operations.block.GasSource;
import com.rog.unit_operations.block.MachineEnergyStorage;
import com.rog.unit_operations.block.ManualRunControl;
import com.rog.unit_operations.block.ManualRunnable;
import com.rog.unit_operations.block.PoolGeometry;
import com.rog.unit_operations.bootstrap.ModPoolBlockEntities;
import com.rog.unit_operations.bootstrap.ModPoolBlocks;
import com.rog.unit_operations.fluid.ModFluids;
import com.rog.unit_operations.menu.MachinePanelFluid;
import com.rog.unit_operations.gas.network.GasPortRefresh;
import com.rog.unit_operations.multiblock.MachineRole;
import com.rog.unit_operations.multiblock.MachineSpec;
import com.rog.unit_operations.multiblock.MachineSpecs;
import com.rog.unit_operations.multiblock.MultiblockController;
import com.rog.unit_operations.recipe.ChemistryPoolRecipe;
import com.rog.unit_operations.recipe.ModRecipes;

import com.simibubi.create.api.equipment.goggles.IHaveGoggleInformation;
import com.simibubi.create.content.processing.burner.BlazeBurnerBlock;
import com.simibubi.create.content.processing.recipe.HeatCondition;
import com.simibubi.create.foundation.utility.CreateLang;

import net.createmod.catnip.lang.LangBuilder;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraft.world.item.crafting.RecipeHolder;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.material.Fluid;
import net.minecraft.resources.ResourceLocation;
import net.neoforged.neoforge.energy.IEnergyStorage;
import net.neoforged.neoforge.fluids.FluidStack;
import net.neoforged.neoforge.fluids.capability.IFluidHandler;
import net.neoforged.neoforge.fluids.capability.templates.FluidTank;
import net.neoforged.neoforge.items.IItemHandler;
import net.neoforged.neoforge.items.ItemStackHandler;

/**
 * <b>化学池新 BE（{@code unit_operations:chemistry_pool} 配方体系）</b> ——
 * 独立多方块控制器，<b>零 Create 工作盆壳</b>。
 *
 * <h2>🔴 用户口径（2026-12-26 定案）</h2>
 * <ul>
 *   <li>不继承工作盆 BE、不跑 Create 搅拌配方；只查 {@link ModRecipes#CHEMISTRY_POOL}；</li>
 *   <li>原料从端口进缓冲（物品 18 格 / 液体 2×4000 / 气体 2×4000）→
 *       <b>凑齐一整份</b> → <b>同 tick 原子扣除全部输入</b> → 按 {@code processing_time}
 *       逐刻推进（热 / 应力 / FE 不满足则<b>冻结进度、不扣电、不退料</b>）→
 *       完成时掷骰并交付到输出缓冲（9 格 / 液体 2×4000 / 气体 2×4000）；</li>
 *   <li>不是任何配方原料的端口输入一律拒收（无配方加载时全拒收）；</li>
 *   <li>拆控制器掉物品，液体气体作废，已消耗输入不退；拆结构件暂停并保留进度与缓冲。</li>
 * </ul>
 *
 * <h2>🔴 能力视图（同一本账，不 new 第二份罐）</h2>
 * <ul>
 *   <li>{@link #inputItems()} / {@link #outputItems()} —— 物品单向端口视图；</li>
 *   <li>{@link #getFluidPortCapability()} —— 液体端口（fill 只进液体输入罐、drain 只出液体输出罐，
 *       拒气体、拒非原料）；</li>
 *   <li>{@link #getGasPortCapability()} —— 气体端口（fill 只进气体输入罐、drain 只出气体输出罐，
 *       拒液体；收已知气体物种 / 带成分的 {@code mixed_gas}，且必须是某条配方 gas_inputs 认的原料）；</li>
 *   <li>{@link #getItemCapability()} / {@link #getFluidCapability(Direction)} /
 *       {@link #getGasCapability(Direction)} —— 控制器方块直连兼容口（顶面 null）。</li>
 * </ul>
 */
public class ChemistryPoolBlockEntity extends BlockEntity
        implements MultiblockController, IHaveGoggleInformation, GasSource, ContainerData,
        ManualRunnable {

    // ── 面板数据槽（ChemistryPoolMenu / Screen 共用）────────────────────────
    public static final int DATA_PROGRESS = 0;
    public static final int DATA_PROCESSING_TIME = 1;
    public static final int DATA_ENERGY = 2;
    public static final int DATA_STATUS = 3;
    public static final int DATA_STRUCTURE = 4;
    public static final int DATA_MISMATCH = 5;
    /**
     * 4 组罐 × 2 罐 × 2 槽（量、流体编码），顺序：
     * 输入液 [0..3]、输入气 [4..7]、输出液 [8..11]、输出气 [12..15]。
     */
    public static final int DATA_TANK_BASE = 6;
    /** 手动运行开关（2026-12-30）：1 = 已开始 / 可推进；0 = 已停止 / 默认待机（再按恢复）。 */
    public static final int DATA_MANUAL_RUN = 22;
    /** 面板数据槽总数（6 + 16 罐槽 + 1 手动运行开关槽）。 */
    public static final int DATA_COUNT = 23;

    /** 客户端数据槽镜像（ContainerData.set 只写这里）。 */
    private final int[] syncedMirror = new int[DATA_COUNT];

    private static final String KEY_INPUT_ITEMS = "InputItems";
    private static final String KEY_OUTPUT_ITEMS = "OutputItems";
    private static final String KEY_PENDING_OUTPUTS = "PendingOutputs";
    private static final String KEY_INPUT_LIQUID = "InputLiquid";
    private static final String KEY_INPUT_GAS = "InputGas";
    private static final String KEY_OUTPUT_LIQUID = "OutputLiquid";
    private static final String KEY_OUTPUT_GAS = "OutputGas";
    private static final String KEY_ENERGY = "Energy";
    private static final String KEY_PROGRESS = "Progress";
    private static final String KEY_ACTIVE_RECIPE = "ActiveRecipe";
    private static final String KEY_PROCESSING_TIME = "ProcessingTime";
    private static final String KEY_FORMED = "Formed";
    private static final String KEY_VALIDATED = "Validated";
    private static final String KEY_MISMATCH = "Mismatch";
    private static final String KEY_STATUS = "Status";
    /** 手动运行开关（2026-12-30；默认待机，见 {@link ManualRunControl}）。 */
    private static final String KEY_MANUAL_RUN = ManualRunControl.NBT_KEY;

    private static final int WATCHDOG_TICKS = MultiblockController.WATCHDOG_TICKS;
    private static final int SYNC_INTERVAL_TICKS = 20;
    /** 空闲扫描兜底间隔（刻）：即使没收到内容变化，也周期性再扫一次配方。 */
    private static final int RECIPE_SCAN_COOLDOWN_TICKS = 10;

    // ── 缓冲 ──────────────────────────────────────────────────────────────

    private final ItemStackHandler inputHandler =
            new ItemStackHandler(ChemistryPoolBalance.INPUT_ITEM_SLOTS) {
                @Override
                protected void onContentsChanged(int slot) {
                    inputDirty = true;
                    contentsChanged();
                }
            };

    private final ItemStackHandler outputHandler =
            new ItemStackHandler(ChemistryPoolBalance.OUTPUT_ITEM_SLOTS) {
                @Override
                protected void onContentsChanged(int slot) {
                    contentsChanged();
                }
            };

    private final FluidTank[] inputLiquid = new FluidTank[ChemistryPoolBalance.INPUT_LIQUID_TANKS];
    private final FluidTank[] inputGas = new FluidTank[ChemistryPoolBalance.INPUT_GAS_TANKS];
    private final FluidTank[] outputLiquid = new FluidTank[ChemistryPoolBalance.OUTPUT_LIQUID_TANKS];
    private final FluidTank[] outputGas = new FluidTank[ChemistryPoolBalance.OUTPUT_GAS_TANKS];

    private final MachineEnergyStorage energy =
            new MachineEnergyStorage(ChemistryPoolBalance.ENERGY_CAPACITY,
                    ChemistryPoolBalance.MAX_RECEIVE);

    private final IItemHandler inputPortView;
    private final IItemHandler outputPortView;
    private final IItemHandler itemCapability;
    private final IFluidHandler fluidPort;
    private final IFluidHandler gasPort;
    /** 液体端口按角色窄化（2026-12-29 GAP-2）：FLUID_IN 只看进液罐 / FLUID_OUT 只看产液罐。 */
    private final IFluidHandler fluidPortIn;
    private final IFluidHandler fluidPortOut;

    // ── 结构状态 ──────────────────────────────────────────────────────────

    private boolean structureFormed;
    private boolean structureValidated;
    private boolean validateQueued = true;
    private int structureWatchdog;
    private int[] mismatch = new int[0];

    // ── 加工状态 ──────────────────────────────────────────────────────────

    private int progress;
    /** 手动运行开关（2026-12-30；默认 {@link ManualRunControl#DEFAULT_ENABLED} = false 待机）。 */
    private boolean manualRunEnabled = ManualRunControl.DEFAULT_ENABLED;
    private String activeRecipeId = "";
    private int processingTime = ChemistryPoolBalance.DEFAULT_PROCESSING_TIME;
    private ChemistryPoolRecipe activeRecipe;
    private ChemistryPoolBalance.Status status = ChemistryPoolBalance.Status.IDLE;

    /** 交付堵住时暂存的已掷骰物品产出；null = 本轮还没掷骰。 */
    private List<ItemStack> pendingOutputs;
    private List<FluidStack> pendingFluidOutputs;
    private List<FluidStack> pendingGasOutputs;

    private boolean inputDirty = true;
    private boolean clientDirty;
    private long lastSyncTick = Long.MIN_VALUE;
    private int syncCooldown;
    private int scanCooldown;

    // ── 配方缓存 / 原料过滤缓存 ───────────────────────────────────────────

    private List<RecipeHolder<ChemistryPoolRecipe>> recipeCache = List.of();
    /** {@code RecipeManager.getRecipes()} 视图对象（同一次加载恒同一实例；/reload 换新）。 */
    private Object recipeVersion;
    /** activeRecipeId → ResourceLocation 的解析缓存（只有 id 变了才 tryParse）。 */
    private String activeRecipeKeySource;
    private ResourceLocation activeRecipeKey;
    private List<Ingredient> filterItemIngredients = List.of();
    private Set<Fluid> filterLiquidInputs = Set.of();
    /** 气体原料过滤口径（纯物种 / 指定成分混合气 / 含该物种的混合气）—— 与气体机器共用纯函数。 */
    private List<GasMachineBalance.GasAmount> filterGasInputs = List.of();
    private final Set<String> warnedInvalidRecipes = new HashSet<>();

    public ChemistryPoolBlockEntity(BlockPos pos, BlockState state) {
        this(ModPoolBlockEntities.CHEMICAL_POOL.get(), pos, state);
    }

    public ChemistryPoolBlockEntity(BlockEntityType<?> type, BlockPos pos, BlockState state) {
        super(type, pos, state);
        for (int i = 0; i < inputLiquid.length; i++) {
            inputLiquid[i] = newTank(ChemistryPoolBalance.INPUT_TANK_CAPACITY);
        }
        for (int i = 0; i < inputGas.length; i++) {
            inputGas[i] = newTank(ChemistryPoolBalance.INPUT_TANK_CAPACITY);
        }
        for (int i = 0; i < outputLiquid.length; i++) {
            outputLiquid[i] = newTank(ChemistryPoolBalance.OUTPUT_TANK_CAPACITY);
        }
        for (int i = 0; i < outputGas.length; i++) {
            outputGas[i] = newTank(ChemistryPoolBalance.OUTPUT_TANK_CAPACITY);
        }
        this.inputPortView = new ItemPortView(this.inputHandler, true);
        this.outputPortView = new ItemPortView(this.outputHandler, false);
        this.itemCapability = new CombinedItemHandler(this.inputPortView, this.outputPortView);
        this.fluidPort = new PortHandler(this.inputLiquid, this.outputLiquid, true);
        this.gasPort = new PortHandler(this.inputGas, this.outputGas, false);
        this.fluidPortIn = new PortHandler(this.inputLiquid, new FluidTank[0], true);
        this.fluidPortOut = new PortHandler(new FluidTank[0], this.outputLiquid, true);
    }

    private FluidTank newTank(int capacity) {
        return new FluidTank(capacity) {
            @Override
            protected void onContentsChanged() {
                contentsChanged();
            }
        };
    }

    // ── MultiblockController ──────────────────────────────────────────────

    private String machineId() {
        String path = BuiltInRegistries.BLOCK.getKey(getBlockState().getBlock()).getPath();
        return ModPoolBlocks.machineIdForBlockPath(path);
    }

    @Override
    public MachineSpec spec() {
        MachineSpec spec = MachineSpecs.byId(machineId());
        if (spec == null) {
            throw new IllegalStateException("化学池没有 MachineSpec: " + machineId());
        }
        return spec;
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
        if (state.hasProperty(ChemistryPoolBlock.FACING)) {
            Direction d = state.getValue(ChemistryPoolBlock.FACING);
            return d.getAxis().isHorizontal() ? d : Direction.NORTH;
        }
        return Direction.NORTH;
    }

    @Override
    public IEnergyStorage energyStorage() {
        return this.energy;
    }

    @Override
    public IItemHandler inputItems() {
        return this.inputPortView;
    }

    @Override
    public IItemHandler outputItems() {
        return this.outputPortView;
    }

    /** 面板菜单用：输入物品库存本体（写回走 handler 自己的 onContentsChanged）。 */
    public ItemStackHandler inputHandler() {
        return this.inputHandler;
    }

    /** 面板菜单用：输出物品库存本体。 */
    public ItemStackHandler outputHandler() {
        return this.outputHandler;
    }

    @Override
    public float kineticSpeed() {
        MachineStressPortBlockEntity port = stressPort();
        return port != null ? port.getSpeed() : 0.0F;
    }

    /** 应力端口 BE（按布局 STRESS 格反查）；未放端口 / 区块未加载 ⇒ {@code null}。 */
    private MachineStressPortBlockEntity stressPort() {
        MachineSpec spec = spec();
        int cell = spec.findCellByRole(MachineRole.STRESS);
        if (cell < 0 || this.level == null) {
            return null;
        }
        int[] offset = spec.worldOffset(cell, machineFacingIndex());
        BlockPos portPos = this.worldPosition.offset(offset[0], offset[1], offset[2]);
        return this.level.getBlockEntity(portPos) instanceof MachineStressPortBlockEntity port ? port : null;
    }

    /**
     * 应力端口当前是否过载（Create 网络容量不够付 {@link #stressApplied()} 的 SU）。
     * <p>与 {@code GasMachineBlockEntity#stressOverStressed} 同口径：过载时端口的 {@code getSpeed()}
     * 不一定归零（还有理论转速），必须单独看一眼端口 BE 的 {@code isOverStressed()}；过载即视为应力不足。
     * 无端口 / 端口缺失时返回 {@code false}（此时 {@link #kineticSpeed()} 为 0，需求 &gt; 0 仍会判不足）。
     */
    private boolean kineticOverStressed() {
        MachineStressPortBlockEntity port = stressPort();
        return port != null && port.isOverStressed();
    }

    /**
     * 仅「成型 且 有在跑的配方」占应力；占用量 = 当前配方 {@code stress}（SU），也是界面显示的“需求应力”。
     * 暂停（欠热 / 应力不足 / 缺电 / 输出满 / 结构未成型）时未成型返回 0、其余暂停仍占着
     * （输入已扣、机器仍占着流程）。
     */
    @Override
    public float stressApplied() {
        if (!isStructureFormed() || this.activeRecipeId == null || this.activeRecipeId.isEmpty()) {
            return 0.0F;
        }
        ChemistryPoolRecipe recipe = this.activeRecipe;
        if (recipe == null && this.level != null) {
            recipe = resolveActiveRecipe();
            this.activeRecipe = recipe;
        }
        return recipe == null ? 0.0F : recipe.stress();
    }

    /** 整机水平朝向（0..3）。 */
    private int machineFacingIndex() {
        BlockState state = getBlockState();
        if (state.hasProperty(ChemistryPoolBlock.FACING)) {
            Direction d = state.getValue(ChemistryPoolBlock.FACING);
            if (d.getAxis().isHorizontal()) {
                return PoolGeometry.facingIndexFrom2D(d.get2DDataValue());
            }
        }
        return MachineSpec.NORTH;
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

    // ── 结构核对（照旧池 BE 的口径搬来）────────────────────────────────────

    /**
     * 真做一次 75 格核对。
     *
     * @return 判定结果；{@code null} = 客户端 / 没有世界 / 本次因未加载不下结论
     */
    public MachineSpec.Result runStructureValidation() {
        if (this.level == null || this.level.isClientSide) {
            return null;
        }
        MachineSpec spec = spec();
        BlockState state = getBlockState();
        if (state.hasProperty(ChemistryPoolBlock.FACING)
                && !state.getValue(ChemistryPoolBlock.FACING).getAxis().isHorizontal()) {
            // 朝向非水平（例如 /setblock 造的 down 态）：等下一 tick 再核，不误判未成型。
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
                this.validateQueued = true;
                if (this.structureValidated) {
                    this.structureValidated = false;
                    setChanged();
                    clientDirty = true;
                    syncNow();
                }
                return null;
            }
            BlockState there = this.level.getBlockState(p);
            ids[cell] = BuiltInRegistries.BLOCK.getKey(there.getBlock()).toString();
            if (there.hasProperty(ChemistryPoolBlock.FACING)) {
                Direction d = there.getValue(ChemistryPoolBlock.FACING);
                if (d.getAxis().isHorizontal()) {
                    facings[cell] = PoolGeometry.facingIndexFrom2D(d.get2DDataValue());
                }
            } else if (there.hasProperty(net.minecraft.world.level.block.state.properties
                    .BlockStateProperties.HORIZONTAL_FACING)) {
                facings[cell] = PoolGeometry.facingIndexFrom2D(
                        there.getValue(net.minecraft.world.level.block.state.properties
                                .BlockStateProperties.HORIZONTAL_FACING).get2DDataValue());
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
            clientDirty = true;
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
        clientDirty = true;
        syncNow();
        refreshStress();
        // 成型 / 拆解翻转：让贴着本机标准气体口（含拓展接口级联）的气管重算连接臂。
        GasPortRefresh.refreshAroundMachine(this.level, this);
        // 成型 / 拆解翻转：让贴着本机标准流体口（含拓展接口级联）的 Create 流体管重算连接。
        MachineFluidPortRefresh.refreshAroundMachine(this.level, this);
    }

    /** 成型只变色：化学池 STEEL；拆解恢复 NEUTRAL。 */
    private void applyPalette(boolean formed) {
        if (this.level == null || this.level.isClientSide) {
            return;
        }
        MachineSpec spec = spec();
        int machineFacing = machineFacingIndex();
        MachinePalette.Palette palette = formed
                ? ("chemistry_pool".equals(machineId())
                        ? MachinePalette.Palette.STEEL
                        : MachinePalette.Palette.CLEAN)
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
                continue;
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
     * <p>停止只冻结推进与空闲启动（保留当前批次进度 / 已扣输入 / 输出），再按开始从原进度续跑。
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
            setStatus(ChemistryPoolBalance.Status.IDLE);
        }
        this.inputDirty = true;
        this.clientDirty = true;
        setChanged();
        syncNow();
        return true;
    }

    public void serverTick() {
        if (this.level == null || this.level.isClientSide) {
            return;
        }
        if (this.validateQueued) {
            this.validateQueued = false;
            runStructureValidation();
        } else if (++this.structureWatchdog >= WATCHDOG_TICKS) {
            this.structureWatchdog = 0;
            this.validateQueued = true;
        }
        currentRecipes();   // 对照配方表版本（/reload 后即时重建缓存）
        if (!isStructureFormed()) {
            setStatus(ChemistryPoolBalance.Status.UNFORMED);
            return;
        }
        if (!this.manualRunEnabled) {
            // 手动停止 / 默认待机（2026-12-30）：冻结当前批次进度与空闲启动（保留已扣输入 / 进度 / 输出）。
            setStatus(ChemistryPoolBalance.Status.IDLE);
        } else if (this.activeRecipeId != null && !this.activeRecipeId.isEmpty()) {
            tickActiveRecipe();
        } else {
            tryStartRecipe();
        }
        if (++this.syncCooldown >= SYNC_INTERVAL_TICKS) {
            this.syncCooldown = 0;
            if (this.clientDirty) {
                syncNow();
            }
        }
    }

    private void tickActiveRecipe() {
        ChemistryPoolRecipe recipe = resolveActiveRecipe();
        if (recipe == null) {
            this.activeRecipe = null;
            setStatus(ChemistryPoolBalance.Status.MISSING_RECIPE);
            return;
        }
        this.activeRecipe = recipe;
        if (this.processingTime != recipe.processingTime()) {
            this.processingTime = recipe.processingTime();
            this.clientDirty = true;
        }
        if (!heatSatisfied(recipe)) {
            setStatus(ChemistryPoolBalance.Status.PAUSED_HEAT);
            return;
        }
        if (!stressSatisfied(recipe)) {
            setStatus(ChemistryPoolBalance.Status.PAUSED_RPM);
            return;
        }
        if (recipe.fePerTick() > 0 && this.energy.stored() < recipe.fePerTick()) {
            setStatus(ChemistryPoolBalance.Status.PAUSED_FE);
            return;
        }
        if (this.progress >= this.processingTime) {
            // 上一刻已跑满但交付失败：只重试交付，不扣 FE。
            if (tryDeliver(recipe)) {
                return;
            }
            setStatus(ChemistryPoolBalance.Status.WAITING_OUTPUT);
            return;
        }
        if (recipe.fePerTick() > 0) {
            this.energy.consume(recipe.fePerTick());
            this.clientDirty = true;
        }
        this.progress = ChemistryPoolBalance.nextProgress(this.progress, true, this.processingTime);
        this.clientDirty = true;
        setChanged();
        if (this.progress >= this.processingTime) {
            if (tryDeliver(recipe)) {
                return;
            }
            setStatus(ChemistryPoolBalance.Status.WAITING_OUTPUT);
            return;
        }
        setStatus(ChemistryPoolBalance.Status.RUNNING);
    }

    private ChemistryPoolRecipe resolveActiveRecipe() {
        if (this.activeRecipeId == null || this.activeRecipeId.isEmpty() || this.level == null) {
            return null;
        }
        // O(1) 按 id 反查（不每 tick 遍历全表、不每条 holder.id().toString() 分配字符串）。
        ResourceLocation key = activeRecipeKey();
        if (key == null) {
            return null;
        }
        RecipeHolder<?> holder = this.level.getRecipeManager().byKey(key).orElse(null);
        if (holder == null || !(holder.value() instanceof ChemistryPoolRecipe)) {
            return null;
        }
        @SuppressWarnings("unchecked")
        RecipeHolder<ChemistryPoolRecipe> typed =
                (RecipeHolder<ChemistryPoolRecipe>) (RecipeHolder<?>) holder;
        return runtimeValid(typed) ? typed.value() : null;
    }

    /** {@link #activeRecipeId} 的 ResourceLocation 缓存（只在字符串变化时解析一次）。 */
    private ResourceLocation activeRecipeKey() {
        if (this.activeRecipeKeySource == null
                ? this.activeRecipeId != null
                : !this.activeRecipeKeySource.equals(this.activeRecipeId)) {
            this.activeRecipeKeySource = this.activeRecipeId;
            this.activeRecipeKey = this.activeRecipeId == null
                    ? null : ResourceLocation.tryParse(this.activeRecipeId);
        }
        return this.activeRecipeKey;
    }

    private boolean heatSatisfied(ChemistryPoolRecipe recipe) {
        if (recipe.heat() == HeatCondition.NONE) {
            return true;
        }
        if (this.level == null) {
            return false;
        }
        MachineSpec spec = spec();
        int facing = machineFacingIndex();
        for (int cell = 0; cell < spec.cellCount(); cell++) {
            if (!"create:blaze_burner".equals(spec.expectedId(cell))) {
                continue;
            }
            int[] o = spec.worldOffset(cell, facing);
            BlockPos p = this.worldPosition.offset(o[0], o[1], o[2]);
            if (!this.level.isLoaded(p)) {
                return false;
            }
            BlazeBurnerBlock.HeatLevel heatLevel =
                    BlazeBurnerBlock.getHeatLevelOf(this.level.getBlockState(p));
            if (recipe.heat().testBlazeBurner(heatLevel)) {
                return true;
            }
        }
        return false;
    }

    /**
     * <b>应力需求是否满足</b>（2026-12-31 统一口径：需求是「配方 stress SU」，不是转速 RPM）：
     * <ul>
     *   <li>{@code recipe.stress() <= 0}：该配方无需应力 → 恒 {@code true}（不要轴、也不看过载）；</li>
     *   <li>{@code recipe.stress() > 0}：要求应力端口未过载，且
     *       {@link GasMachineBalance#stressSatisfied}(需求 SU, 转速) 成立——保留“确实在转”的最低事实门槛
     *       {@code |speed| >= GasMachineBalance.MIN_SPIN_RPM}（1 RPM），不再读 {@code min_rpm} 或任何 32 RPM 门槛。</li>
     * </ul>
     */
    private boolean stressSatisfied(ChemistryPoolRecipe recipe) {
        float stress = recipe.stress();
        if (stress <= 0.0F) {
            return true;
        }
        if (kineticOverStressed()) {
            return false;
        }
        return GasMachineBalance.stressSatisfied((int) Math.ceil(stress), kineticSpeed());
    }

    // ── 空闲扫描 / 启动（凑齐一次性消耗）──────────────────────────────────

    private boolean inputBufferEmpty() {
        for (int i = 0; i < inputHandler.getSlots(); i++) {
            if (!inputHandler.getStackInSlot(i).isEmpty()) {
                return false;
            }
        }
        for (FluidTank tank : inputLiquid) {
            if (!tank.isEmpty()) {
                return false;
            }
        }
        for (FluidTank tank : inputGas) {
            if (!tank.isEmpty()) {
                return false;
            }
        }
        return true;
    }

    private ChemistryPoolRecipe.Input snapshotInput() {
        List<ItemStack> items = new ArrayList<>(inputHandler.getSlots());
        for (int i = 0; i < inputHandler.getSlots(); i++) {
            items.add(inputHandler.getStackInSlot(i));
        }
        List<FluidStack> liquids = new ArrayList<>(inputLiquid.length);
        for (FluidTank tank : inputLiquid) {
            liquids.add(tank.getFluid());
        }
        List<FluidStack> gases = new ArrayList<>(inputGas.length);
        for (FluidTank tank : inputGas) {
            gases.add(tank.getFluid());
        }
        return new ChemistryPoolRecipe.Input(items, liquids, gases);
    }

    private void tryStartRecipe() {
        if (inputBufferEmpty()) {
            setStatus(ChemistryPoolBalance.Status.IDLE);
            return;
        }
        if (!this.inputDirty && this.scanCooldown > 0) {
            this.scanCooldown--;
            return;
        }
        this.scanCooldown = RECIPE_SCAN_COOLDOWN_TICKS;
        this.inputDirty = false;
        ChemistryPoolRecipe.Input input = snapshotInput();
        List<RecipeHolder<ChemistryPoolRecipe>> candidates = this.level.getRecipeManager()
                .getRecipesFor(ModRecipes.CHEMISTRY_POOL.get(), input, this.level);
        candidates.removeIf(holder -> !runtimeValid(holder));
        // 🔴 科研门禁（ResearchGate）：未解锁的配方不参与匹配（视作没有这条配方）。
        candidates.removeIf(holder -> !ResearchRecipes.isUnlocked(this.level, holder.id()));
        if (candidates.isEmpty()) {
            setStatus(ChemistryPoolBalance.Status.IDLE);
            return;
        }
        candidates.sort((a, b) -> ChemistryPoolBalance.compareCandidates(
                a.value().priority(), a.value().inputEntryCount(), a.id().toString(),
                b.value().priority(), b.value().inputEntryCount(), b.id().toString()));
        boolean blockedByOutput = false;
        ChemistryPoolBalance.Status blockedByPower = null;
        for (RecipeHolder<ChemistryPoolRecipe> holder : candidates) {
            ChemistryPoolRecipe recipe = holder.value();
            if (!canFitOutputsForRecipe(recipe)) {
                blockedByOutput = true;
                continue;
            }
            // 🔴 2026-12-30 电源 / 热 / 应力门前置：activateRecipe 会原子扣掉全部输入，
            //    条件不满足时先扣料会让玩家看到「料进去了却没产出」（缺电 / 缺热 / 缺应力）。
            //    与 tickActiveRecipe 的停顿判据同一套；运行中掉条件仍走 PAUSED_* 冻结。
            if (!heatSatisfied(recipe)) {
                if (blockedByPower == null) {
                    blockedByPower = ChemistryPoolBalance.Status.PAUSED_HEAT;
                }
                continue;
            }
            if (!stressSatisfied(recipe)) {
                if (blockedByPower == null) {
                    blockedByPower = ChemistryPoolBalance.Status.PAUSED_RPM;
                }
                continue;
            }
            if (recipe.fePerTick() > 0 && this.energy.stored() < recipe.fePerTick()) {
                if (blockedByPower == null) {
                    blockedByPower = ChemistryPoolBalance.Status.PAUSED_FE;
                }
                continue;
            }
            if (activateRecipe(holder)) {
                return;
            }
        }
        setStatus(blockedByOutput
                ? ChemistryPoolBalance.Status.WAITING_OUTPUT
                : (blockedByPower != null ? blockedByPower : ChemistryPoolBalance.Status.IDLE));
    }

    /**
     * <b>启动（原子操作）</b>：再校验一次匹配 → 同 tick 同方法内一次性扣掉全部输入 →
     * 记 activeRecipeId / progress=0 → 刷新应力。
     */
    private boolean activateRecipe(RecipeHolder<ChemistryPoolRecipe> holder) {
        ChemistryPoolRecipe recipe = holder.value();
        if (!recipe.matches(snapshotInput(), this.level)) {
            return false;
        }
        if (!consumeAll(recipe)) {
            return false;
        }
        this.activeRecipeId = holder.id().toString();
        this.activeRecipe = recipe;
        this.progress = 0;
        this.processingTime = recipe.processingTime();
        this.pendingOutputs = null;
        this.pendingFluidOutputs = null;
        this.pendingGasOutputs = null;
        this.inputDirty = true;
        setChanged();
        setStatus(ChemistryPoolBalance.Status.RUNNING);
        refreshStress();
        return true;
    }

    /**
     * <b>原子扣除全部输入</b>：先在只读计划里算出每格物品 / 每只罐要扣多少，全部成立后
     * 才一次性落账（单线程服务器，无部分扣除）。
     */
    private boolean consumeAll(ChemistryPoolRecipe recipe) {
        int slots = inputHandler.getSlots();
        int[] before = new int[slots];
        for (int i = 0; i < slots; i++) {
            ItemStack stack = inputHandler.getStackInSlot(i);
            before[i] = stack.isEmpty() ? 0 : stack.getCount();
        }
        List<boolean[]> rows = new ArrayList<>();
        for (ChemistryPoolRecipe.ItemInput need : recipe.itemInputs()) {
            boolean[] row = new boolean[slots];
            for (int i = 0; i < slots; i++) {
                ItemStack stack = inputHandler.getStackInSlot(i);
                row[i] = !stack.isEmpty() && need.ingredient().test(stack);
            }
            for (int k = 0; k < need.count(); k++) {
                rows.add(row);
            }
        }
        int[] after = ChemistryPoolBalance.greedyConsume(before, rows.toArray(new boolean[0][]));
        if (after == null) {
            return false;
        }
        int[] itemTake = new int[slots];
        for (int i = 0; i < slots; i++) {
            itemTake[i] = before[i] - after[i];
        }
        int[] liquidTake = planTankTake(inputLiquid, recipe.fluidInputs());
        if (liquidTake == null) {
            return false;
        }
        // 气体：纯气按物种直接扣；mixed_gas 按成分千分比扣减（剩余成分最大余数法归一）
        GasMachineBalance.GasTankState[] gasAfter = null;
        if (!recipe.gasInputs().isEmpty()) {
            gasAfter = GasMachineBalance.planGasConsume(
                    gasStates(inputGas), recipe.gasNeeds());
            if (gasAfter == null) {
                return false;
            }
        }
        for (int i = 0; i < slots; i++) {
            if (itemTake[i] > 0) {
                inputHandler.extractItem(i, itemTake[i], false);
            }
        }
        for (int i = 0; i < liquidTake.length; i++) {
            if (liquidTake[i] > 0) {
                inputLiquid[i].drain(liquidTake[i], IFluidHandler.FluidAction.EXECUTE);
            }
        }
        if (gasAfter != null) {
            for (int i = 0; i < inputGas.length; i++) {
                setTankState(inputGas[i], gasAfter[i]);
            }
        }
        return true;
    }

    // ── 气罐快照 ↔ FluidTank（成分组件随栈走；与 GasMachineBlockEntity 同口径）──

    private static GasMachineBalance.GasTankState[] gasStates(FluidTank[] tanks) {
        GasMachineBalance.GasTankState[] out =
                new GasMachineBalance.GasTankState[tanks.length];
        for (int i = 0; i < tanks.length; i++) {
            FluidStack stack = tanks[i].getFluid();
            if (stack.isEmpty()) {
                out[i] = GasMachineBalance.GasTankState.EMPTY;
                continue;
            }
            String id = BuiltInRegistries.FLUID.getKey(stack.getFluid()).toString();
            out[i] = new GasMachineBalance.GasTankState(
                    id, stack.getAmount(), ChemistryPoolRecipe.compositionMap(stack));
        }
        return out;
    }

    private static void setTankState(FluidTank tank, GasMachineBalance.GasTankState state) {
        if (state == null || state.isEmpty()) {
            tank.setFluid(FluidStack.EMPTY);
            return;
        }
        ResourceLocation loc = ResourceLocation.tryParse(state.gasId());
        Fluid fluid = loc == null ? null
                : BuiltInRegistries.FLUID.getOptional(loc).orElse(null);
        if (fluid == null) {
            tank.setFluid(FluidStack.EMPTY);
            return;
        }
        FluidStack stack = new FluidStack(fluid, state.amount());
        if (!state.comp().isEmpty()) {
            ModFluids.withComposition(stack, ChemistryPoolRecipe.compositionOf(state.comp()));
        }
        tank.setFluid(stack);
    }

    private static int[] planTankTake(FluidTank[] tanks,
                                      List<ChemistryPoolRecipe.FluidAmount> demands) {
        int[] take = new int[tanks.length];
        if (demands.isEmpty()) {
            return take;
        }
        Map<Fluid, Integer> total = new LinkedHashMap<>();
        for (ChemistryPoolRecipe.FluidAmount need : demands) {
            total.merge(need.fluid(), need.amount(), Integer::sum);
        }
        for (Map.Entry<Fluid, Integer> e : total.entrySet()) {
            FluidStack probe = new FluidStack(e.getKey(), 1);
            int remaining = e.getValue();
            for (int i = 0; i < tanks.length && remaining > 0; i++) {
                FluidStack content = tanks[i].getFluid();
                if (content.isEmpty()
                        || !FluidStack.isSameFluidSameComponents(content, probe)) {
                    continue;
                }
                int taken = Math.min(remaining, content.getAmount());
                take[i] += taken;
                remaining -= taken;
            }
            if (remaining > 0) {
                return null;
            }
        }
        return take;
    }

    // ── 交付（掷骰 / 干跑 / 真放）──────────────────────────────────────────

    private boolean tryDeliver(ChemistryPoolRecipe recipe) {
        if (this.pendingOutputs == null) {
            this.pendingOutputs = recipe.rollItemOutputs(this.level.random);
        }
        if (this.pendingFluidOutputs == null) {
            this.pendingFluidOutputs = recipe.fluidOutputStacks();
        }
        if (this.pendingGasOutputs == null) {
            this.pendingGasOutputs = recipe.gasOutputStacks();
        }
        if (!itemsFit(this.pendingOutputs)) {
            return false;
        }
        if (!fluidsFit(outputLiquid, this.pendingFluidOutputs)) {
            return false;
        }
        if (!fluidsFit(outputGas, this.pendingGasOutputs)) {
            return false;
        }
        // 真放（干跑已保证放得下）
        if (!placeItems(this.pendingOutputs)) {
            return false;
        }
        for (FluidStack stack : this.pendingFluidOutputs) {
            fillOutputTanks(outputLiquid, stack);
        }
        for (FluidStack stack : this.pendingGasOutputs) {
            fillOutputTanks(outputGas, stack);
        }
        this.pendingOutputs = null;
        this.pendingFluidOutputs = null;
        this.pendingGasOutputs = null;
        this.activeRecipeId = "";
        this.activeRecipe = null;
        this.progress = 0;
        this.inputDirty = true;
        setChanged();
        setStatus(ChemistryPoolBalance.Status.IDLE);
        refreshStress();
        return true;
    }

    /**
     * 启动前干跑：按最坏情况全量产出（含概率条目 full count）检查输出空间，
     * 保证运行中不会中途堵死。
     */
    private boolean canFitOutputsForRecipe(ChemistryPoolRecipe recipe) {
        if (!itemsFit(recipe.potentialItemOutputs())) {
            return false;
        }
        if (!fluidsFit(outputLiquid, recipe.fluidOutputStacks())) {
            return false;
        }
        return fluidsFit(outputGas, recipe.gasOutputStacks());
    }

    /**
     * 输出槽能否放下这批物品（干跑）—— 与 {@link #placeItems} 共用同一套精确模拟，
     * 不再走 {@code itemKey = item + "|" + components.hashCode()}（32 位 hashCode 可能
     * 碰撞导致干跑误判、真放半写入后下 tick 重试重复产出）。
     */
    private boolean itemsFit(List<ItemStack> adds) {
        return simulatePlaceItems(adds, null);
    }

    /**
     * 把产出写进输出槽：先整批模拟，全部放得下才一次性落账（放不下时一槽都不写）。
     */
    private boolean placeItems(List<ItemStack> outputs) {
        return simulatePlaceItems(outputs, this.outputHandler);
    }

    /**
     * 物品放置的干跑 / 落账共用实现（与 GasMachine 同法：{@link ItemStack#isSameItemSameComponents}
     * 精确比对 + 逐槽 {@code min(ITEM_SLOT_LIMIT, maxStackSize)} 模拟）。
     *
     * @param adds   待放入的产出栈
     * @param target 非 {@code null} ⇒ 干跑通过后把最终结果写回该 handler；{@code null} ⇒ 只判定
     * @return 全部放得下才 true；false 时绝不对 {@code target} 写入
     */
    private boolean simulatePlaceItems(List<ItemStack> adds, ItemStackHandler target) {
        int n = outputHandler.getSlots();
        ItemStack[] templates = new ItemStack[n];
        int[] before = new int[n];
        int[] counts = new int[n];
        for (int i = 0; i < n; i++) {
            ItemStack stack = outputHandler.getStackInSlot(i);
            if (stack.isEmpty()) {
                templates[i] = null;
                before[i] = 0;
                counts[i] = 0;
            } else {
                templates[i] = stack.copy();
                before[i] = stack.getCount();
                counts[i] = stack.getCount();
            }
        }
        for (ItemStack add : adds) {
            if (add == null || add.isEmpty()) {
                continue;
            }
            int remaining = add.getCount();
            // ① 先叠到已有同物品同组件的槽（单格上限 = ITEM_SLOT_LIMIT 与实际最大堆叠取小）
            for (int i = 0; i < n && remaining > 0; i++) {
                if (templates[i] == null
                        || !ItemStack.isSameItemSameComponents(templates[i], add)) {
                    continue;
                }
                int limit = Math.min(ChemistryPoolBalance.ITEM_SLOT_LIMIT,
                        Math.min(templates[i].getMaxStackSize(), add.getMaxStackSize()));
                int free = Math.max(0, limit - counts[i]);
                int put = Math.min(free, remaining);
                if (put > 0) {
                    counts[i] += put;
                    remaining -= put;
                }
            }
            // ② 再占空槽
            for (int i = 0; i < n && remaining > 0; i++) {
                if (templates[i] != null) {
                    continue;
                }
                int limit = Math.min(ChemistryPoolBalance.ITEM_SLOT_LIMIT,
                        add.getMaxStackSize());
                int put = Math.min(limit, remaining);
                if (put > 0) {
                    templates[i] = add.copyWithCount(1);
                    counts[i] = put;
                    remaining -= put;
                }
            }
            if (remaining > 0) {
                return false;
            }
        }
        if (target == null) {
            return true;
        }
        for (int i = 0; i < n; i++) {
            if (counts[i] == before[i]) {
                continue;
            }
            target.setStackInSlot(i, counts[i] <= 0 || templates[i] == null
                    ? ItemStack.EMPTY : templates[i].copyWithCount(counts[i]));
        }
        return true;
    }

    private boolean fluidsFit(FluidTank[] tanks, List<FluidStack> outputs) {
        String[] keys = new String[tanks.length];
        int[] amounts = new int[tanks.length];
        for (int i = 0; i < tanks.length; i++) {
            FluidStack stack = tanks[i].getFluid();
            keys[i] = stack.isEmpty() ? null : fluidKey(stack);
            amounts[i] = stack.isEmpty() ? 0 : stack.getAmount();
        }
        String[] ak = new String[outputs.size()];
        int[] ac = new int[outputs.size()];
        for (int i = 0; i < outputs.size(); i++) {
            ak[i] = fluidKey(outputs.get(i));
            ac[i] = outputs.get(i).getAmount();
        }
        return ChemistryPoolBalance.canFitFluids(keys, amounts,
                ChemistryPoolBalance.OUTPUT_TANK_CAPACITY, ak, ac);
    }

    private static String fluidKey(FluidStack stack) {
        return BuiltInRegistries.FLUID.getKey(stack.getFluid()).toString()
                + "|" + stack.getComponents().hashCode();
    }

    private void fillOutputTanks(FluidTank[] tanks, FluidStack stack) {
        int remaining = stack.getAmount();
        for (FluidTank tank : tanks) {
            if (remaining <= 0) {
                break;
            }
            FluidStack content = tank.getFluid();
            if (!content.isEmpty()
                    && FluidStack.isSameFluidSameComponents(content, stack)) {
                int filled = tank.fill(stack.copyWithAmount(remaining),
                        IFluidHandler.FluidAction.EXECUTE);
                remaining -= filled;
            }
        }
        for (FluidTank tank : tanks) {
            if (remaining <= 0) {
                break;
            }
            if (tank.isEmpty()) {
                int filled = tank.fill(stack.copyWithAmount(remaining),
                        IFluidHandler.FluidAction.EXECUTE);
                remaining -= filled;
            }
        }
    }

    // ── 配方缓存与原料过滤 ─────────────────────────────────────────────────

    private List<RecipeHolder<ChemistryPoolRecipe>> currentRecipes() {
        if (this.level == null) {
            return List.of();
        }
        var manager = this.level.getRecipeManager();
        Object version = manager.getRecipes();   // 同一次加载恒同一视图对象；/reload 换新
        if (this.recipeVersion != version) {
            this.recipeVersion = version;
            rebuildFilterCache(manager.getAllRecipesFor(ModRecipes.CHEMISTRY_POOL.get()));
        }
        return this.recipeCache;
    }

    private void rebuildFilterCache(List<RecipeHolder<ChemistryPoolRecipe>> list) {
        this.recipeCache = list;
        List<Ingredient> ingredients = new ArrayList<>();
        Set<Fluid> liquids = new HashSet<>();
        List<GasMachineBalance.GasAmount> gases = new ArrayList<>();
        for (RecipeHolder<ChemistryPoolRecipe> holder : list) {
            if (!runtimeValid(holder)) {
                continue;
            }
            ChemistryPoolRecipe recipe = holder.value();
            for (ChemistryPoolRecipe.ItemInput input : recipe.itemInputs()) {
                ingredients.add(input.ingredient());
            }
            for (ChemistryPoolRecipe.FluidAmount amount : recipe.fluidInputs()) {
                liquids.add(amount.fluid());
            }
            for (ChemistryPoolRecipe.GasAmount gas : recipe.gasInputs()) {
                gases.add(gas.toBalance());
            }
        }
        this.filterItemIngredients = List.copyOf(ingredients);
        this.filterLiquidInputs = Set.copyOf(liquids);
        this.filterGasInputs = List.copyOf(gases);
    }

    private boolean runtimeValid(RecipeHolder<ChemistryPoolRecipe> holder) {
        ChemistryPoolRecipe recipe = holder.value();
        boolean ok = true;
        for (ChemistryPoolRecipe.FluidAmount amount : recipe.fluidInputs()) {
            if (!ChemistryPoolRecipe.isRecipeLiquid(amount.fluid())) {
                ok = false;
            }
        }
        for (ChemistryPoolRecipe.FluidAmount amount : recipe.fluidOutputs()) {
            if (!ChemistryPoolRecipe.isRecipeLiquid(amount.fluid())) {
                ok = false;
            }
        }
        for (ChemistryPoolRecipe.GasAmount gas : recipe.gasInputs()) {
            if (!ChemistryPoolRecipe.isValidGasEntry(gas, false)) {
                ok = false;
            }
        }
        for (ChemistryPoolRecipe.GasAmount gas : recipe.gasOutputs()) {
            if (!ChemistryPoolRecipe.isValidGasEntry(gas, true)) {
                ok = false;
            }
        }
        if (!ok && this.warnedInvalidRecipes.add(holder.id().toString())) {
            UnitOperations.LOGGER.warn(
                    "化学池配方 {} 的气液归属与运行期规则不符，已跳过", holder.id());
        }
        return ok;
    }

    private void ensureRecipeCache() {
        currentRecipes();
    }

    // ── 原料拒收 ──────────────────────────────────────────────────────────

    /** 物品是不是某条已加载 chemistry_pool 配方需要的原料（无配方 ⇒ 全拒收）。 */
    public boolean acceptsItem(ItemStack stack) {
        if (stack == null || stack.isEmpty()) {
            return false;
        }
        ensureRecipeCache();
        for (Ingredient ingredient : this.filterItemIngredients) {
            if (ingredient.test(stack)) {
                return true;
            }
        }
        return false;
    }

    /** 液体：不是气体，且是某条配方 fluid_inputs 需要的原料。 */
    public boolean acceptsLiquid(FluidStack stack) {
        if (stack == null || stack.isEmpty()) {
            return false;
        }
        if (ModFluids.isOneOfOurGases(stack)) {
            return false;
        }
        ensureRecipeCache();
        return this.filterLiquidInputs.contains(stack.getFluid());
    }

    /**
     * 气体：必须是我们已知的气体（纯物种或 mixed_gas），且某条配方 gas_inputs 认它：
     * 纯气按物种；混合气按成分（指定成分的混合气需求 / 含该物种的混合气需求）——
     * 与气体机器同一套 {@link GasMachineBalance#acceptsGasInput} 口径。
     */
    public boolean acceptsGas(FluidStack stack) {
        if (stack == null || stack.isEmpty()) {
            return false;
        }
        if (!ModFluids.isOneOfOurGases(stack)) {
            return false;
        }
        String id = BuiltInRegistries.FLUID.getKey(stack.getFluid()).toString();
        ensureRecipeCache();
        return GasMachineBalance.acceptsGasInput(this.filterGasInputs, id,
                ChemistryPoolRecipe.compositionMap(stack));
    }

    // ── 能力视图 ──────────────────────────────────────────────────────────

    /** 控制器方块直连物品能力：输入 18 格（只插过滤）+ 输出 9 格（只抽）。 */
    public IItemHandler getItemCapability() {
        return this.itemCapability;
    }

    /** 液体端口能力视图：fill 只进液体输入罐、drain 只出液体输出罐。 */
    public IFluidHandler getFluidPortCapability() {
        return this.fluidPort;
    }

    /**
     * <b>液体端口能力视图（按角色窄化，2026-12-29 GAP-2）</b>：
     * <ul>
     *   <li>{@link MachineRole#FLUID_IN} → 只暴露液体输入罐（只灌、过滤 {@link #acceptsLiquid}，
     *       {@code drain} 恒空 —— 输入口抽不到产物罐）；</li>
     *   <li>{@link MachineRole#FLUID_OUT} → 只暴露液体输出罐（只抽，{@code fill} 恒 0）；</li>
     *   <li>其它角色 → 组合口（既有行为）。</li>
     * </ul>
     * 同一本账：复用 {@link PortHandler} 直接持罐数组引用，不复制、不另存。
     */
    public IFluidHandler getFluidPortCapability(MachineRole role) {
        if (role == MachineRole.FLUID_IN) {
            return this.fluidPortIn;
        }
        if (role == MachineRole.FLUID_OUT) {
            return this.fluidPortOut;
        }
        return this.fluidPort;
    }

    /** 气体端口能力视图：fill 只进气体输入罐、drain 只出气体输出罐。 */
    public IFluidHandler getGasPortCapability() {
        return this.gasPort;
    }

    /** 按面流体能力：顶面 null（旧口径），其余面交液体端口视图。 */
    public IFluidHandler getFluidCapability(Direction side) {
        if (side == Direction.UP) {
            return null;
        }
        return getFluidPortCapability();
    }

    /** 按面气体能力：顶面 null（旧口径），其余面交气体端口视图。 */
    public IFluidHandler getGasCapability(Direction side) {
        if (side == Direction.UP) {
            return null;
        }
        return getGasPortCapability();
    }

    /** 物品单向视图：输入只插（过滤）/ 输出只抽。 */
    private final class ItemPortView implements IItemHandler {
        private final IItemHandler handler;
        private final boolean insertAllowed;

        ItemPortView(IItemHandler handler, boolean insertAllowed) {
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
            if (!this.insertAllowed || slot < 0 || slot >= getSlots() || !acceptsItem(stack)) {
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
            return this.insertAllowed && slot >= 0 && slot < getSlots() && acceptsItem(stack);
        }
    }

    /** 控制器直连物品能力：输入 18 格 + 输出 9 格，按段转发。 */
    private static final class CombinedItemHandler implements IItemHandler {
        private final IItemHandler first;
        private final IItemHandler second;

        CombinedItemHandler(IItemHandler first, IItemHandler second) {
            this.first = first;
            this.second = second;
        }

        @Override
        public int getSlots() {
            return this.first.getSlots() + this.second.getSlots();
        }

        @Override
        public ItemStack getStackInSlot(int slot) {
            int n = this.first.getSlots();
            return slot < n ? this.first.getStackInSlot(slot)
                    : this.second.getStackInSlot(slot - n);
        }

        @Override
        public ItemStack insertItem(int slot, ItemStack stack, boolean simulate) {
            int n = this.first.getSlots();
            return slot < n ? this.first.insertItem(slot, stack, simulate)
                    : this.second.insertItem(slot - n, stack, simulate);
        }

        @Override
        public ItemStack extractItem(int slot, int amount, boolean simulate) {
            int n = this.first.getSlots();
            return slot < n ? this.first.extractItem(slot, amount, simulate)
                    : this.second.extractItem(slot - n, amount, simulate);
        }

        @Override
        public int getSlotLimit(int slot) {
            int n = this.first.getSlots();
            return slot < n ? this.first.getSlotLimit(slot)
                    : this.second.getSlotLimit(slot - n);
        }

        @Override
        public boolean isItemValid(int slot, ItemStack stack) {
            int n = this.first.getSlots();
            return slot < n ? this.first.isItemValid(slot, stack)
                    : this.second.isItemValid(slot - n, stack);
        }
    }

    /**
     * <b>流体 / 气体端口视图</b>：<b>fill 只进输入罐、drain 只出输出罐</b>；
     * 输入罐只收本类原料（液体口拒气体、气体口拒液体，且必须是配方需要的那种）。
     * 同一本账：直接持罐数组引用，不复制、不另存。
     */
    private final class PortHandler implements IFluidHandler {
        private final FluidTank[] in;
        private final FluidTank[] out;
        private final boolean liquid;

        PortHandler(FluidTank[] in, FluidTank[] out, boolean liquid) {
            this.in = in;
            this.out = out;
            this.liquid = liquid;
        }

        @Override
        public int getTanks() {
            return this.in.length + this.out.length;
        }

        @Override
        public FluidStack getFluidInTank(int tank) {
            if (tank < this.in.length) {
                return this.in[tank].getFluid();
            }
            int j = tank - this.in.length;
            return j < this.out.length ? this.out[j].getFluid() : FluidStack.EMPTY;
        }

        @Override
        public int getTankCapacity(int tank) {
            if (tank < this.in.length) {
                return this.in[tank].getCapacity();
            }
            int j = tank - this.in.length;
            return j < this.out.length ? this.out[j].getCapacity() : 0;
        }

        @Override
        public boolean isFluidValid(int tank, FluidStack stack) {
            if (tank < this.in.length) {
                return this.liquid ? acceptsLiquid(stack) : acceptsGas(stack);
            }
            return false;   // 输出罐不接受外部注入
        }

        @Override
        public int fill(FluidStack resource, FluidAction action) {
            if (resource == null || resource.isEmpty()) {
                return 0;
            }
            if (this.liquid ? !acceptsLiquid(resource) : !acceptsGas(resource)) {
                return 0;
            }
            int remaining = resource.getAmount();
            int filled = 0;
            for (FluidTank tank : this.in) {
                if (remaining <= 0) {
                    break;
                }
                int got = tank.fill(resource.copyWithAmount(remaining), action);
                filled += got;
                remaining -= got;
            }
            return filled;
        }

        @Override
        public FluidStack drain(FluidStack resource, FluidAction action) {
            if (resource == null || resource.isEmpty()) {
                return FluidStack.EMPTY;
            }
            return drainOutputs(resource.getAmount(), resource, action);
        }

        @Override
        public FluidStack drain(int maxDrain, FluidAction action) {
            if (maxDrain <= 0) {
                return FluidStack.EMPTY;
            }
            return drainOutputs(maxDrain, null, action);
        }

        /** 只从输出罐抽，绝不碰输入罐。 */
        private FluidStack drainOutputs(int maxDrain, FluidStack only, FluidAction action) {
            int remaining = maxDrain;
            FluidStack result = FluidStack.EMPTY;
            for (FluidTank tank : this.out) {
                if (remaining <= 0) {
                    break;
                }
                FluidStack content = tank.getFluid();
                if (content.isEmpty()) {
                    continue;
                }
                if (only != null
                        && !FluidStack.isSameFluidSameComponents(content, only)) {
                    continue;
                }
                if (!result.isEmpty()
                        && !FluidStack.isSameFluidSameComponents(content, result)) {
                    continue;
                }
                FluidStack drained = tank.drain(remaining, action);
                if (drained.isEmpty()) {
                    continue;
                }
                if (result.isEmpty()) {
                    result = drained.copy();
                } else {
                    result.grow(drained.getAmount());
                }
                remaining -= drained.getAmount();
            }
            return result;
        }
    }

    // ── GasSource（兼容旧场景：气体输出罐可被收集室抽走）──────────────────

    @Override
    public FluidStack peekGas() {
        for (FluidTank tank : outputGas) {
            FluidStack gas = tank.getFluid();
            if (!gas.isEmpty()) {
                return gas.copy();
            }
        }
        return FluidStack.EMPTY;
    }

    @Override
    public FluidStack drainGas(int maxAmount) {
        if (maxAmount <= 0) {
            return FluidStack.EMPTY;
        }
        for (FluidTank tank : outputGas) {
            if (!tank.isEmpty()) {
                FluidStack drained = tank.drain(maxAmount, IFluidHandler.FluidAction.EXECUTE);
                if (!drained.isEmpty()) {
                    return drained;
                }
            }
        }
        return FluidStack.EMPTY;
    }

    // ── 拆机掉出 ──────────────────────────────────────────────────────────

    /**
     * 拆控制器：18 输入格 + 9 输出格 + pendingOutputs 物品掉出；液体 / 气体罐作废；
     * 已原子消耗的当前配方输入不退；清空状态。
     */
    public void dropContents() {
        if (this.level == null || this.level.isClientSide) {
            return;
        }
        dropHandler(this.inputHandler);
        dropHandler(this.outputHandler);
        if (this.pendingOutputs != null) {
            for (ItemStack stack : this.pendingOutputs) {
                if (!stack.isEmpty()) {
                    Block.popResource(this.level, this.worldPosition, stack.copy());
                }
            }
        }
        for (FluidTank tank : inputLiquid) {
            tank.setFluid(FluidStack.EMPTY);
        }
        for (FluidTank tank : inputGas) {
            tank.setFluid(FluidStack.EMPTY);
        }
        for (FluidTank tank : outputLiquid) {
            tank.setFluid(FluidStack.EMPTY);
        }
        for (FluidTank tank : outputGas) {
            tank.setFluid(FluidStack.EMPTY);
        }
        this.pendingOutputs = null;
        this.pendingFluidOutputs = null;
        this.pendingGasOutputs = null;
        this.activeRecipeId = "";
        this.activeRecipe = null;
        this.progress = 0;
        this.energy.setStored(0);
        this.structureFormed = false;
        setChanged();
        refreshStress();
    }

    private void dropHandler(ItemStackHandler handler) {
        for (int i = 0; i < handler.getSlots(); i++) {
            ItemStack stack = handler.getStackInSlot(i);
            if (!stack.isEmpty()) {
                Block.popResource(this.level, this.worldPosition, stack.copy());
                handler.setStackInSlot(i, ItemStack.EMPTY);
            }
        }
    }

    // ── 客户端同步 ────────────────────────────────────────────────────────

    private void markContentsChanged() {
        this.clientDirty = true;
        setChanged();
        syncNow();
    }

    private void contentsChanged() {
        // 任何缓冲内容变化（外部端口灌入 / 内部扣除 / 产出）都触发下一次空闲扫描。
        this.inputDirty = true;
        markContentsChanged();
    }

    /** 立即推客户端（同游戏刻内去重，广播时读到的是本刻终值）。 */
    private void syncNow() {
        if (this.level == null || this.level.isClientSide) {
            return;
        }
        long now = this.level.getGameTime();
        if (now == this.lastSyncTick) {
            this.clientDirty = true;
            return;
        }
        this.lastSyncTick = now;
        this.clientDirty = false;
        setChanged();
        this.level.sendBlockUpdated(this.worldPosition, getBlockState(), getBlockState(),
                Block.UPDATE_ALL);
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

    private void setStatus(ChemistryPoolBalance.Status newStatus) {
        ChemistryPoolBalance.Status value = newStatus == null
                ? ChemistryPoolBalance.Status.IDLE : newStatus;
        if (this.status == value) {
            return;
        }
        this.status = value;
        this.clientDirty = true;
        setChanged();
        syncNow();
    }

    // ── 护目镜 / 状态文案 ─────────────────────────────────────────────────

    /** 纯状态文案（缺电 / 应力不足 / 欠热 / 输出满 / 未成型等）。 */
    public Component statusText() {
        return Component.translatable("tooltip.unit_operations.chemistry_pool.status."
                + this.status.name().toLowerCase(Locale.ROOT));
    }

    /** 结构 + 运行状态文案（护目镜 / 空手右键共用）。 */
    public Component statusComponent() {
        if (!this.structureValidated) {
            return Component.translatable(
                    "tooltip.unit_operations.chemistry_pool.status.pending");
        }
        if (!this.structureFormed) {
            return Component.translatable(
                    "tooltip.unit_operations.chemistry_pool.status.missing",
                    this.mismatch.length);
        }
        return statusText();
    }

    private void addTankLine(List<Component> tooltip, String labelKey, FluidTank[] tanks,
                             int capacity) {
        int amount = 0;
        FluidStack shown = FluidStack.EMPTY;
        for (FluidTank tank : tanks) {
            FluidStack fluid = tank.getFluid();
            if (!fluid.isEmpty()) {
                amount += fluid.getAmount();
                if (shown.isEmpty()) {
                    shown = fluid;
                }
            }
        }
        LangBuilder line = CreateLang.text(" ")
                .add(Component.translatable(labelKey))
                .text(": ");
        if (!shown.isEmpty()) {
            line.add(CreateLang.fluidName(shown)).text(" ");
        }
        line.add(CreateLang.number(amount))
                .text(" / ")
                .add(CreateLang.number(capacity))
                .add(CreateLang.translate("generic.unit.millibuckets"))
                .forGoggles(tooltip, 1);
    }

    private void addItemLines(List<Component> tooltip, String labelKey, IItemHandler handler) {
        if (handler == null) {
            return;
        }
        for (int i = 0; i < handler.getSlots(); i++) {
            ItemStack stack = handler.getStackInSlot(i);
            if (stack.isEmpty()) {
                continue;
            }
            CreateLang.text(" ")
                    .add(Component.translatable(labelKey))
                    .text(": ")
                    .add(CreateLang.itemName(stack))
                    .text(" ×" + stack.getCount())
                    .forGoggles(tooltip, 1);
        }
    }

    @Override
    public boolean addToGoggleTooltip(List<Component> tooltip, boolean isPlayerSneaking) {
        CreateLang.builder()
                .add(Component.translatable("tooltip.unit_operations.chemistry_pool.title"))
                .forGoggles(tooltip);
        addTankLine(tooltip, "tooltip.unit_operations.chemistry_pool.fluid",
                inputLiquid,
                ChemistryPoolBalance.INPUT_LIQUID_TANKS * ChemistryPoolBalance.INPUT_TANK_CAPACITY);
        addTankLine(tooltip, "tooltip.unit_operations.chemistry_pool.gas_fluid",
                inputGas,
                ChemistryPoolBalance.INPUT_GAS_TANKS * ChemistryPoolBalance.INPUT_TANK_CAPACITY);
        addTankLine(tooltip, "tooltip.unit_operations.chemistry_pool.output_fluid",
                outputLiquid,
                ChemistryPoolBalance.OUTPUT_LIQUID_TANKS * ChemistryPoolBalance.OUTPUT_TANK_CAPACITY);
        addTankLine(tooltip, "tooltip.unit_operations.chemistry_pool.output_gas",
                outputGas,
                ChemistryPoolBalance.OUTPUT_GAS_TANKS * ChemistryPoolBalance.OUTPUT_TANK_CAPACITY);
        addItemLines(tooltip, "tooltip.unit_operations.chemistry_pool.input", inputPortView);
        addItemLines(tooltip, "tooltip.unit_operations.chemistry_pool.output", outputPortView);
        if (this.activeRecipeId != null && !this.activeRecipeId.isEmpty()
                && this.processingTime > 0) {
            CreateLang.text(" ")
                    .add(Component.translatable("tooltip.unit_operations.chemistry_pool.progress",
                            this.progress, this.processingTime))
                    .forGoggles(tooltip, 1);
        }
        CreateLang.text(" ")
                .add(Component.translatable("tooltip.unit_operations.chemistry_pool.status",
                        statusComponent()))
                .forGoggles(tooltip, 1);
        return true;
    }

    // ── 存档 ──────────────────────────────────────────────────────────────

    @Override
    protected void saveAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.saveAdditional(tag, registries);
        tag.put(KEY_INPUT_ITEMS, this.inputHandler.serializeNBT(registries));
        tag.put(KEY_OUTPUT_ITEMS, this.outputHandler.serializeNBT(registries));
        if (this.pendingOutputs != null) {
            ListTag pending = new ListTag();
            for (ItemStack stack : this.pendingOutputs) {
                if (!stack.isEmpty()) {
                    pending.add(stack.saveOptional(registries));
                }
            }
            tag.put(KEY_PENDING_OUTPUTS, pending);
        }
        writeTanks(tag, KEY_INPUT_LIQUID, this.inputLiquid, registries);
        writeTanks(tag, KEY_INPUT_GAS, this.inputGas, registries);
        writeTanks(tag, KEY_OUTPUT_LIQUID, this.outputLiquid, registries);
        writeTanks(tag, KEY_OUTPUT_GAS, this.outputGas, registries);
        tag.put(KEY_ENERGY, this.energy.serializeNBT(registries));
        tag.putInt(KEY_PROGRESS, this.progress);
        tag.putString(KEY_ACTIVE_RECIPE, this.activeRecipeId == null ? "" : this.activeRecipeId);
        tag.putInt(KEY_PROCESSING_TIME, this.processingTime);
        tag.putBoolean(KEY_FORMED, this.structureFormed);
        tag.putBoolean(KEY_VALIDATED, this.structureValidated);
        tag.putIntArray(KEY_MISMATCH, this.mismatch);
        tag.putString(KEY_STATUS, this.status.name());
        tag.putBoolean(KEY_MANUAL_RUN, this.manualRunEnabled);
    }

    @Override
    protected void loadAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.loadAdditional(tag, registries);
        if (tag.contains(KEY_INPUT_ITEMS)) {
            this.inputHandler.deserializeNBT(registries, tag.getCompound(KEY_INPUT_ITEMS));
        }
        if (tag.contains(KEY_OUTPUT_ITEMS)) {
            this.outputHandler.deserializeNBT(registries, tag.getCompound(KEY_OUTPUT_ITEMS));
        }
        if (tag.contains(KEY_PENDING_OUTPUTS)) {
            List<ItemStack> pending = new ArrayList<>();
            ListTag list = tag.getList(KEY_PENDING_OUTPUTS, Tag.TAG_COMPOUND);
            for (int i = 0; i < list.size(); i++) {
                ItemStack stack = ItemStack.parseOptional(registries, list.getCompound(i));
                if (!stack.isEmpty()) {
                    pending.add(stack);
                }
            }
            this.pendingOutputs = pending;
        } else {
            this.pendingOutputs = null;
        }
        this.pendingFluidOutputs = null;
        this.pendingGasOutputs = null;
        readTanks(tag, KEY_INPUT_LIQUID, this.inputLiquid, registries);
        readTanks(tag, KEY_INPUT_GAS, this.inputGas, registries);
        readTanks(tag, KEY_OUTPUT_LIQUID, this.outputLiquid, registries);
        readTanks(tag, KEY_OUTPUT_GAS, this.outputGas, registries);
        if (tag.contains(KEY_ENERGY)) {
            this.energy.deserializeNBT(registries, tag.get(KEY_ENERGY));
        }
        this.progress = Math.max(0, tag.getInt(KEY_PROGRESS));
        if (tag.contains(KEY_ACTIVE_RECIPE)) {
            this.activeRecipeId = tag.getString(KEY_ACTIVE_RECIPE);
        } else {
            this.activeRecipeId = "";
        }
        if (tag.contains(KEY_PROCESSING_TIME)) {
            this.processingTime = Math.max(1, tag.getInt(KEY_PROCESSING_TIME));
        } else {
            this.processingTime = ChemistryPoolBalance.DEFAULT_PROCESSING_TIME;
        }
        this.structureFormed = tag.getBoolean(KEY_FORMED);
        this.structureValidated = tag.getBoolean(KEY_VALIDATED);
        this.mismatch = tag.getIntArray(KEY_MISMATCH);
        if (tag.contains(KEY_STATUS)) {
            try {
                this.status = ChemistryPoolBalance.Status.valueOf(tag.getString(KEY_STATUS));
            } catch (IllegalArgumentException e) {
                this.status = ChemistryPoolBalance.Status.IDLE;
            }
        }
        this.manualRunEnabled = tag.contains(KEY_MANUAL_RUN)
                ? tag.getBoolean(KEY_MANUAL_RUN) : ManualRunControl.DEFAULT_ENABLED;
        this.activeRecipe = null;
        this.validateQueued = true;
        this.inputDirty = true;
        this.clientDirty = true;
        this.recipeCache = List.of();
        this.recipeVersion = null;
    }

    private static void writeTanks(CompoundTag tag, String key, FluidTank[] tanks,
                                   HolderLookup.Provider registries) {
        ListTag list = new ListTag();
        for (FluidTank tank : tanks) {
            CompoundTag tankTag = new CompoundTag();
            tank.writeToNBT(registries, tankTag);
            list.add(tankTag);
        }
        tag.put(key, list);
    }

    private static void readTanks(CompoundTag tag, String key, FluidTank[] tanks,
                                  HolderLookup.Provider registries) {
        if (!tag.contains(key)) {
            return;
        }
        ListTag list = tag.getList(key, Tag.TAG_COMPOUND);
        for (int i = 0; i < tanks.length; i++) {
            if (i < list.size()) {
                tanks[i].readFromNBT(registries, list.getCompound(i));
            } else {
                tanks[i].setFluid(FluidStack.EMPTY);
            }
        }
    }

    // ── ContainerData（ChemistryPoolMenu 的数据槽）───────────────────────────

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
            case DATA_PROCESSING_TIME -> Math.max(1, this.processingTime);
            case DATA_ENERGY -> this.energy.stored();
            case DATA_STATUS -> this.status.ordinal();
            case DATA_STRUCTURE -> !this.structureValidated ? 0
                    : (this.structureFormed ? 1 : 2);
            case DATA_MISMATCH -> this.mismatch.length;
            case DATA_MANUAL_RUN -> this.manualRunEnabled ? 1 : 0;
            default -> tankField(index);
        };
    }

    /** 4 组罐 × 2 罐的「量 / 流体编码」读数。 */
    private int tankField(int index) {
        int k = index - DATA_TANK_BASE;
        if (k < 0) {
            return 0;
        }
        if (k >= 16) {
            return 0;
        }
        FluidTank[] group = switch (k / 4) {
            case 0 -> this.inputLiquid;
            case 1 -> this.inputGas;
            case 2 -> this.outputLiquid;
            default -> this.outputGas;
        };
        int within = k % 4;
        int tank = within / 2;
        int field = within % 2;
        if (tank >= group.length) {
            return 0;
        }
        return field == 0 ? group[tank].getFluidAmount()
                : MachinePanelFluid.encode(group[tank].getFluid());
    }

    @Override
    public void set(int index, int value) {
        if (index >= 0 && index < DATA_COUNT) {
            this.syncedMirror[index] = value;
        }
    }
}

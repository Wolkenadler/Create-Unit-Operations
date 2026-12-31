/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.blockentity;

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
import com.rog.unit_operations.block.CryoFractionation;
import com.rog.unit_operations.block.EndgameMachineControl;
import com.rog.unit_operations.block.GasMachineBalance;
import com.rog.unit_operations.block.GasMachineBalance.GasAmount;
import com.rog.unit_operations.block.GasMachineBalance.GasTankState;
import com.rog.unit_operations.block.GasMachineBalance.Status;
import com.rog.unit_operations.block.GasMachineConsoleBlock;
import com.rog.unit_operations.block.MachiningBalance;
import com.rog.unit_operations.block.ManualRunControl;
import com.rog.unit_operations.block.ManualRunnable;
import com.rog.unit_operations.block.GasSource;
import com.rog.unit_operations.block.MachineEnergyStorage;
import com.rog.unit_operations.block.MachineFluidPortRefresh;
import com.rog.unit_operations.block.MachinePalette;
import com.rog.unit_operations.block.PoolGeometry;
import com.rog.unit_operations.block.SeparationTargets;
import com.rog.unit_operations.bootstrap.ModDataComponents;
import com.rog.unit_operations.bootstrap.ModGasMachines;
import com.rog.unit_operations.fluid.ModFluids;
import com.rog.unit_operations.gas.thermo.GasSpeciesRegistry;
import com.rog.unit_operations.menu.MachinePanelFluid;
import com.rog.unit_operations.gas.network.GasPortRefresh;
import com.rog.unit_operations.multiblock.MachineRole;
import com.rog.unit_operations.multiblock.MachineSpec;
import com.rog.unit_operations.multiblock.MachineSpecs;
import com.rog.unit_operations.multiblock.MultiblockController;
import com.rog.unit_operations.recipe.MachineRecipe;
import com.rog.unit_operations.recipe.ModRecipes;
import com.rog.unit_operations.research.ResearchGate;
import com.rog.unit_operations.research.ResearchSavedData;
import com.rog.unit_operations.research.ResearchTree;

import com.simibubi.create.api.equipment.goggles.IHaveGoggleInformation;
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
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.player.Player;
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
import net.minecraft.world.level.material.Fluid;
import net.neoforged.neoforge.energy.IEnergyStorage;
import net.neoforged.neoforge.fluids.FluidStack;
import net.neoforged.neoforge.fluids.SimpleFluidContent;
import net.neoforged.neoforge.fluids.capability.IFluidHandler;
import net.neoforged.neoforge.fluids.capability.templates.FluidTank;
import net.neoforged.neoforge.items.IItemHandler;
import net.neoforged.neoforge.items.ItemStackHandler;

/**
 * <b>气体机器 BE（{@code unit_operations:machine_recipe} 配方体系）</b> ——
 * 深冷空分塔 / 合成氨塔共用，独立多方块控制器（{@link MultiblockController}）。
 *
 * <h2>🔴 用户/设计口径（方案 §5.6）</h2>
 * <ul>
 *   <li><b>进料即耗</b>：端口只收「本机某条配方认得的原料」（{@link #acceptsGas} /
 *       {@link #acceptsItem}），用不上的拒收、不吞料；缓冲里凑齐一条配方后
 *       <b>同 tick 原子扣掉全部输入</b>，再按 {@code ticks} 逐刻推进；</li>
 *   <li><b>条件</b>：成型 · 热（非 {@code —} 时 FE 供电充足，机内电加热）·
 *       应力（{@code stress} &gt; 0 时应力口转速非 0；SU 占用由
 *       {@link #stressApplied()} 报给 {@code machine_stress_port} 的 Create 网络）·
 *       FE（每条总 {@code fe} 按刻分摊）。任一不满足 ⇒ <b>冻结进度、不扣 FE、不退料</b>；</li>
 *   <li><b>产物</b>：完成那 tick 一次性落盘到输出物品槽 / 出气罐，经输出端口可抽走；
 *       输出放不下 ⇒ {@code WAITING_OUTPUT}（进度停在满格，输出抽走即交付）；</li>
 *   <li><b>气体口</b>：{@code machine_gas_port} 双向组合口 —— fill → 进气罐（2×4000 mB，
 *       可同时存 ≥2 种气体）、drain → 出气罐（2×4000 mB，2026-12-26 第二批扩到 2 罐：
 *       煤气化 CO + H₂ / 水煤气变换 CO₂ + H₂ 两种气体各占一罐）；</li>
 *   <li><b>液体口</b>：{@code machine_fluid_port}（蒸汽重整炉 FLUID_IN）—— fill →
 *       液体输入罐（1×4000 mB，只收本机配方需要的水，拒气体 / 拒非原料），drain 恒空；</li>
 *   <li><b>气瓶成分匹配</b>：物品输入条目带 {@code bottle_fluid} 时，除 item id 外还要求
 *       该气瓶数据组件 {@code fluid_content} 里的气体 id 一致且为满瓶（存量 =
 *       {@link GasMachineBalance#BOTTLE_FLUID_CAPACITY} = 1000 mB；1 mB 残瓶不算原料，
 *       混配器用）；</li>
 *   <li><b>混合气进气</b>：进气罐是 {@code mixed_gas} 时按成分表千分比扣减所需物种
 *       （纯类 {@link GasMachineBalance#planGasConsume}），纯气直接按物种匹配。</li>
 * </ul>
 *
 * <h2>🔴 能力视图（同一本账，不 new 第二份罐）</h2>
 * <ul>
 *   <li>{@link #inputItems()} / {@link #outputItems()} —— 物品单向端口视图；</li>
 *   <li>{@link #getGasPortCapability()} —— 气体端口视图（fill 只进进气罐、drain 只出出气罐）；</li>
 *   <li>{@link #getFluidPortCapability()} —— 液体端口视图（fill 只进液体输入罐、drain 恒空）；</li>
 *   <li>控制器方块本身<b>不</b>注册能力（外部只能从标准端口进，工程统一口径）。</li>
 * </ul>
 */
public class GasMachineBlockEntity extends BlockEntity
        implements MultiblockController, IHaveGoggleInformation, GasSource, ContainerData,
        ManualRunnable {

    // ── 面板数据槽（GasMachineMenu / GasMachineScreen 共用）────────────────
    public static final int DATA_PROGRESS = 0;
    public static final int DATA_PROCESSING_TIME = 1;
    public static final int DATA_ENERGY = 2;
    public static final int DATA_STATUS = 3;
    public static final int DATA_STRUCTURE = 4;
    public static final int DATA_MISMATCH = 5;
    /** 进气罐 0/1：各占 2 槽（量、流体编码）。 */
    public static final int DATA_IN_GAS_BASE = 6;
    /** 出气罐 0/1：各占 2 槽（量、流体编码）。 */
    public static final int DATA_OUT_GAS_BASE = 10;
    /** 液体输入罐 0：量、流体编码（旧槽偏移不变）。 */
    public static final int DATA_IN_FLUID_AMOUNT = 14;
    public static final int DATA_IN_FLUID_ID = 15;
    /** 深冷空分塔选气档位（0..7：N₂ / O₂ / Ar / CO₂ / Cl₂ / H₂ / CO / SiH₄）。 */
    public static final int DATA_SEP_TARGET = 16;
    /** 应力端口转速（有符号 RPM 取整；机床面板显示转速 / 应力状态）。 */
    public static final int DATA_RPM = 17;
    /** 刀头剩余加工次数（maxDamage - damage；无刀头 0；机床专用）。 */
    public static final int DATA_TOOL_USES = 18;
    /** 液体输入罐 1：量、流体编码（终局奇观双液；2026-12-28 追加）。 */
    public static final int DATA_IN_FLUID_1_AMOUNT = 19;
    public static final int DATA_IN_FLUID_1_ID = 20;
    /** 液体输出罐 0/1：各占 2 槽（量、流体编码；终局奇观 FLUID_OUT）。 */
    public static final int DATA_OUT_FLUID_BASE = 21;
    /** 深冷空分塔放掉位掩码（18 位：0..0x3FFFF；位 k ↔ ALL_GAS_IDS[k]）。 */
    public static final int DATA_SEP_DISCARD = 25;
    /** pickInputTank(目标) 选中的进气罐 0/1；无 mixed_gas ⇒ -1。 */
    public static final int DATA_SEP_TANK = 26;
    /** 4 只气体罐（0=进气1, 1=进气2, 2=出气1, 3=出气2）× 18 对槽。 */
    public static final int DATA_COMP_BASE = 27;
    /** 每罐 18 个「(speciesIndex << 10) | permille」槽（0 = 空）。 */
    public static final int COMP_STRIDE = 18;
    /** 手动运行开关（2026-12-30）：1 = 已开始 / 可推进；0 = 已停止 / 默认待机（再按恢复）。 */
    public static final int DATA_MANUAL_RUN = DATA_COMP_BASE + 4 * COMP_STRIDE;
    /** 面板数据槽总数（100 = 27 + 4×18 成分槽 + 1 手动运行开关槽 99）。 */
    public static final int DATA_COUNT = DATA_MANUAL_RUN + 1;

    /** 客户端数据槽镜像（ContainerData.set 只写这里）。 */
    private final int[] syncedMirror = new int[DATA_COUNT];

    private static final String KEY_INPUT_ITEMS = "InputItems";
    private static final String KEY_OUTPUT_ITEMS = "OutputItems";
    private static final String KEY_INPUT_GAS = "InputGas";
    private static final String KEY_OUTPUT_GAS = "OutputGas";
    private static final String KEY_INPUT_FLUID = "InputFluid";
    private static final String KEY_OUTPUT_FLUID = "OutputFluid";
    private static final String KEY_ENERGY = "Energy";
    private static final String KEY_PROGRESS = "Progress";
    private static final String KEY_ACTIVE_RECIPE = "ActiveRecipe";
    private static final String KEY_PROCESSING_TIME = "ProcessingTime";
    private static final String KEY_FORMED = "Formed";
    private static final String KEY_VALIDATED = "Validated";
    private static final String KEY_MISMATCH = "Mismatch";
    private static final String KEY_STATUS = "Status";
    private static final String KEY_SEP_TARGET = "SepTarget";
    private static final String KEY_SEP_DISCARD = "SepDiscard";
    private static final String KEY_CRYO_ACTIVE = "CryoActive";
    private static final String KEY_CRYO_PLAN = "CryoPlan";
    private static final String KEY_CARRIED_GAS = "CarriedGas";
    private static final String KEY_TOOL = "Tool";
    private static final String KEY_WATER_BATCH = "WaterBatch";
    private static final String KEY_MANUAL_RUN = ManualRunControl.NBT_KEY;
    private static final String KEY_SELECTED_GROUP = "SelectedGroup";

    private static final int WATCHDOG_TICKS = MultiblockController.WATCHDOG_TICKS;
    private static final int SYNC_INTERVAL_TICKS = 20;
    /** 空闲扫描兜底间隔（刻）：即使没收到内容变化，也周期性再扫一次配方。 */
    private static final int RECIPE_SCAN_COOLDOWN_TICKS = 10;

    // ── 缓冲 ──────────────────────────────────────────────────────────────

    private final ItemStackHandler inputHandler =
            new ItemStackHandler(GasMachineBalance.INPUT_ITEM_SLOTS) {
                @Override
                protected void onContentsChanged(int slot) {
                    inputDirty = true;
                    contentsChanged();
                }
            };

    private final ItemStackHandler outputHandler =
            new ItemStackHandler(GasMachineBalance.OUTPUT_ITEM_SLOTS) {
                @Override
                protected void onContentsChanged(int slot) {
                    contentsChanged();
                }
            };

    /**
     * 刀头槽（仅车床 / 卧式铣床）：1 格，只收本机刀头（车床 = 车刀 / 铣床 = 铣刀）。
     * 刀头耐久走物品原版 {@code damage}（{@code TOOL_DURABILITY = 1000}）：
     * 用冷却液每批 −1（1000 次），用水每批 −20（50 次）。
     */
    private final ItemStackHandler toolHandler = new ItemStackHandler(1) {
        @Override
        protected void onContentsChanged(int slot) {
            contentsChanged();
        }

        @Override
        public boolean isItemValid(int slot, ItemStack stack) {
            return acceptsTool(stack);
        }
    };

    private final FluidTank[] inputGas = new FluidTank[GasMachineBalance.INPUT_GAS_TANKS];
    private final FluidTank[] outputGas = new FluidTank[GasMachineBalance.OUTPUT_GAS_TANKS];
    /** 液体输入罐（FLUID_IN 口：2 × 4000 mB，按流体种类自动分罐）。 */
    private final FluidTank[] inputFluid = new FluidTank[GasMachineBalance.INPUT_FLUID_TANKS];
    /** 液体输出罐（FLUID_OUT 口：2 × 4000 mB；无 FLUID_OUT 口的机器不暴露）。 */
    private final FluidTank[] outputFluid = new FluidTank[GasMachineBalance.OUTPUT_FLUID_TANKS];

    private final MachineEnergyStorage energy =
            new MachineEnergyStorage(GasMachineBalance.ENERGY_CAPACITY,
                    GasMachineBalance.MAX_RECEIVE);

    private final IItemHandler inputPortView;
    private final IItemHandler outputPortView;
    private final IFluidHandler gasPort;
    private final IFluidHandler fluidPort;

    // ── 结构状态 ──────────────────────────────────────────────────────────

    private boolean structureFormed;
    private boolean structureValidated;
    private boolean validateQueued = true;
    private int structureWatchdog;
    private int[] mismatch = new int[0];

    // ── 加工状态 ──────────────────────────────────────────────────────────

    private int progress;
    /**
     * 手动运行开关（2026-12-30 统一语义，22 台 machine_recipe 机器共用；默认
     * {@link ManualRunControl#DEFAULT_ENABLED} = false 待机）：false = 停止 / 待机
     * （冻结进度与空闲启动，保留已扣输入 / 进度 / 输出）；true = 已开始（按原有条件推进）。
     * <p>旧字段 {@code manualPaused}（仅 6 台终局奇观）已并入本开关：终局面板的「运行 / 暂停」
     * 图标键是它的别名（{@link #setManualPaused(boolean)}）。
     */
    private boolean manualRunEnabled = ManualRunControl.DEFAULT_ENABLED;
    /** 终局奇观面板选中的配方组（-1 = 自动匹配全部；仅 6 台终局奇观）。 */
    private int selectedGroup = -1;
    private String activeRecipeId = "";
    /** activeRecipeId → ResourceLocation 解析缓存（只有 id 变了才 tryParse，不再每 tick 分配）。 */
    private String activeRecipeKeySource;
    private ResourceLocation activeRecipeKey;
    private int processingTime = 100;
    private MachineRecipe activeRecipe;
    private Status status = Status.IDLE;
    /** 深冷空分塔选气档位（0..7，默认 0 = 氮；其余机器恒 0）。 */
    private int sepTarget = 0;
    /** 深冷空分塔放掉位掩码（18 位；位 k ↔ ALL_GAS_IDS[k]）。 */
    private int sepDiscard = 0;
    /** 深冷空分塔动态批次：是否在跑 + 启动时快照的 Plan。 */
    private boolean cryoActive;
    private CryoFractionation.Plan cryoPlan;
    /** 本次批次的携带混合气栈（放气继承瓶成分 / 灌装继承进气罐成分；随批清空）。 */
    private FluidStack carriedGas = FluidStack.EMPTY;
    /** 本批是否用过水（决定交付时刀头磨损 20 vs 1；随批清空；机床专用）。 */
    private boolean batchUsedWater;
    /** 静默扣液开关：机床逐刻扣冷却液时不广播方块更新（交给 serverTick 定期同步兜底）。 */
    private boolean suppressTankSync;

    private boolean inputDirty = true;
    private boolean clientDirty;
    private long lastSyncTick = Long.MIN_VALUE;
    private int syncCooldown;
    private int scanCooldown;

    // ── 配方缓存 / 原料过滤缓存 ───────────────────────────────────────────

    private List<RecipeHolder<MachineRecipe>> recipeCache = List.of();
    /** 本机（machineId 匹配且 runtimeValid）的配方子集 —— 匹配扫描只看这一份。 */
    private List<RecipeHolder<MachineRecipe>> machineRecipes = List.of();
    /**
     * 配方表版本标记：{@code RecipeManager.getRecipes()} 返回的集合视图（Guava ImmutableMap.values()
     * 在同一次加载里是同一个缓存对象，/reload 重建 byName 后换新对象）⇒ 每 tick 只做一次身份比较，
     * 不再每 tick 调 {@code getAllRecipesFor}（1.21.1 每次 List.copyOf 复制全表）。
     */
    private Object recipeVersion;
    private List<MachineRecipe.ItemSpec> filterItemSpecs = List.of();
    private List<GasAmount> filterGasNeeds = List.of();
    private List<GasMachineBalance.FluidNeed> filterFluidNeeds = List.of();
    private final Set<String> warnedInvalidRecipes = new HashSet<>();

    public GasMachineBlockEntity(BlockPos pos, BlockState state) {
        this(ModGasMachines.BE.get(), pos, state);
    }

    public GasMachineBlockEntity(BlockEntityType<?> type, BlockPos pos, BlockState state) {
        super(type, pos, state);
        for (int i = 0; i < inputGas.length; i++) {
            inputGas[i] = newTank(GasMachineBalance.GAS_TANK_CAPACITY);
        }
        int outCap = GasMachineBalance.outputCapacityFor(machineId());
        for (int i = 0; i < outputGas.length; i++) {
            outputGas[i] = newTank(outCap);
        }
        for (int i = 0; i < inputFluid.length; i++) {
            inputFluid[i] = newTank(GasMachineBalance.FLUID_TANK_CAPACITY);
        }
        for (int i = 0; i < outputFluid.length; i++) {
            outputFluid[i] = newTank(GasMachineBalance.FLUID_OUT_TANK_CAPACITY);
        }
        this.inputPortView = new ItemPortView(this.inputHandler, true);
        this.outputPortView = new ItemPortView(this.outputHandler, false);
        this.gasPort = new GasPortHandler();
        this.fluidPort = new FluidPortHandler();
    }

    private FluidTank newTank(int capacity) {
        return new FluidTank(capacity) {
            @Override
            protected void onContentsChanged() {
                if (suppressTankSync) {
                    // 机床逐刻扣冷却液：只标脏，广播交给 serverTick 的 SYNC_INTERVAL 节流。
                    inputDirty = true;
                    clientDirty = true;
                    setChanged();
                    return;
                }
                contentsChanged();
            }
        };
    }

    // ── MultiblockController ──────────────────────────────────────────────

    /** 本机机器 id：从控制器方块路径映射（{@code machine_console_<id>} → {@code <id>}）。 */
    public String machineId() {
        String path = BuiltInRegistries.BLOCK.getKey(getBlockState().getBlock()).getPath();
        return GasMachineBalance.machineIdForBlockPath(path);
    }

    // ── 手动运行开关（全部 22 台共用；服务端校验入口）──────────────────────────

    /** @return 本机是否受终局奇观面板按钮控制（仅 6 台终局奇观）。 */
    public boolean supportsEndgameControl() {
        return EndgameMachineControl.isControllable(machineId());
    }

    /** @return 手动运行开关是否已打开（true = 已开始 / 可推进；false = 已停止 / 待机）。 */
    @Override
    public boolean isManualRunEnabled() {
        return this.manualRunEnabled;
    }

    /**
     * 设置手动运行开关（服务端校验入口：客户端调用返回 false）。
     * <p>停止只冻结推进与空闲启动（保留当前批次进度与已扣输入 / 输出），恢复后从原进度继续。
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
            setStatus(Status.IDLE);
        }
        this.inputDirty = true;
        this.clientDirty = true;
        setChanged();
        syncNow();
        return true;
    }

    /** @return 终局面板视角的「手动暂停」（= 可控机器且手动运行开关关闭）。 */
    public boolean isManualPaused() {
        return EndgameMachineControl.isControllable(machineId()) && !this.manualRunEnabled;
    }

    /** @return 当前选中的配方组（-1 = 自动匹配全部；非可控机器恒 -1）。 */
    public int getSelectedGroup() {
        if (!EndgameMachineControl.isControllable(machineId())) {
            return -1;
        }
        int n = EndgameMachineControl.groupCount(machineId());
        return this.selectedGroup >= 0 && this.selectedGroup < n ? this.selectedGroup : -1;
    }

    /**
     * 终局面板「运行 / 暂停」按钮的兼容入口：内部映射到统一的
     * {@link #setManualRunEnabled(boolean)} —— {@code paused=false}（BTN_RUN）⇒ 开始 / 恢复；
     * {@code paused=true}（BTN_PAUSE）⇒ 停止。
     *
     * @return 是否被接受（非可控机器 / 客户端调用返回 false）
     */
    public boolean setManualPaused(boolean paused) {
        if (this.level != null && this.level.isClientSide) {
            return false;
        }
        if (!EndgameMachineControl.isControllable(machineId())) {
            return false;
        }
        return setManualRunEnabled(!paused);
    }

    /**
     * 选中第 {@code index} 个配方组（{@code index < 0} = 自动）。
     * <p>只影响下一批启动的配方筛选；正在跑的批次不打断。
     *
     * @return 是否被接受（越界 / 非可控机器 / 客户端返回 false）
     */
    public boolean selectRecipeGroup(int index) {
        if (this.level != null && this.level.isClientSide) {
            return false;
        }
        if (!EndgameMachineControl.isControllable(machineId())) {
            return false;
        }
        int next = index < 0 ? -1 : index;
        if (next >= EndgameMachineControl.groupCount(machineId())) {
            return false;
        }
        if (this.selectedGroup == next) {
            return true;
        }
        this.selectedGroup = next;
        this.inputDirty = true;
        this.clientDirty = true;
        setChanged();
        syncNow();
        return true;
    }

    /**
     * 切换「自动匹配全部配方」/「只跑当前选中档」。
     * <p>自动中（selectedGroup &lt; 0）点一下锁定到第 0 档；锁定态点一下回到自动。
     *
     * @return 是否被接受
     */
    public boolean toggleAutoSelection() {
        if (this.level != null && this.level.isClientSide) {
            return false;
        }
        if (!EndgameMachineControl.isControllable(machineId())
                || EndgameMachineControl.groupCount(machineId()) <= 0) {
            return false;
        }
        return selectRecipeGroup(this.selectedGroup < 0 ? 0 : -1);
    }

    /**
     * 上一档 / 下一档（循环）。自动态点「下一档」从第 0 档开始、「上一档」从最后一档开始。
     *
     * @param delta -1 上一档 / +1 下一档
     * @return 是否被接受
     */
    public boolean cycleRecipeGroup(int delta) {
        if (this.level != null && this.level.isClientSide) {
            return false;
        }
        int n = EndgameMachineControl.groupCount(machineId());
        if (n <= 0 || delta == 0) {
            return false;
        }
        int cur = getSelectedGroup();
        int next;
        if (cur < 0) {
            next = delta > 0 ? 0 : n - 1;
        } else {
            next = Math.floorMod(cur + delta, n);
        }
        return selectRecipeGroup(next);
    }

    /**
     * 复位（终局奇观）：中止当前批次（清进度 / 当前配方 / 携带栈）。
     * <p>已消耗的输入不退回（与「缺料冻结」不同，这是显式中止）；已产出物品留在输出槽。
     * <p>🔴 2026-12-30 起<b>不改手动运行开关</b>：停止态复位后仍停在待机（复位不会替玩家按「开始」）；
     * 需要继续请按统一「开始」或终局 PLAY（BTN_RUN）。
     *
     * @return 是否被接受
     */
    public boolean resetEndgameBatch() {
        if (this.level != null && this.level.isClientSide) {
            return false;
        }
        if (!EndgameMachineControl.isControllable(machineId())) {
            return false;
        }
        this.progress = 0;
        this.activeRecipeId = "";
        this.activeRecipe = null;
        this.carriedGas = FluidStack.EMPTY;
        this.cryoActive = false;
        this.cryoPlan = null;
        this.batchUsedWater = false;
        this.inputDirty = true;
        this.clientDirty = true;
        setStatus(Status.IDLE);
        setChanged();
        refreshStress();
        syncNow();
        return true;
    }

    /**
     * 把输出槽里的物品搬进玩家背包（终局奇观「取出成品」按钮）。
     *
     * @return 是否至少搬动了一件（没有成品 / 背包满 / 客户端调用返回 false）
     */
    public boolean extractOutputsToPlayer(Player player) {
        if (this.level != null && this.level.isClientSide) {
            return false;
        }
        if (player == null || !EndgameMachineControl.isControllable(machineId())) {
            return false;
        }
        boolean moved = false;
        for (int i = 0; i < this.outputHandler.getSlots(); i++) {
            ItemStack stack = this.outputHandler.getStackInSlot(i);
            if (stack.isEmpty()) {
                continue;
            }
            ItemStack copy = stack.copy();
            if (player.getInventory().add(copy)) {
                this.outputHandler.setStackInSlot(i, ItemStack.EMPTY);
                moved = true;
            } else if (copy.getCount() != stack.getCount()) {
                this.outputHandler.setStackInSlot(i, copy);
                moved = true;
            }
        }
        if (moved) {
            this.inputDirty = true;
            this.clientDirty = true;
            setChanged();
            syncNow();
        }
        return moved;
    }

    /** @return 深冷空分塔当前选气档位（0..7；非分离塔恒 0） */
    public int getSepTarget() {
        return this.sepTarget;
    }

    /** @return 深冷空分塔放掉位掩码（18 位） */
    public int getSepDiscard() {
        return this.sepDiscard & SeparationTargets.DISCARD_MAX;
    }

    /**
     * 设置深冷空分塔选气档位（面板 18 行 [分出] 0..7 走这里）。
     * <p>越界夹到 0..7；同时清掉目标行的放掉位（分出 ∩ 放掉 = ∅）；
     * 正在跑的批次不受影响（下一批才用新配置）。
     */
    public void setSepTarget(int target) {
        if (!SeparationTargets.isSeparator(machineId())) {
            return;
        }
        int clamped = SeparationTargets.clamp(target);
        int nextDiscard = (this.sepDiscard & ~(1 << clamped)) & SeparationTargets.DISCARD_MAX;
        if (this.sepTarget == clamped && this.sepDiscard == nextDiscard) {
            return;
        }
        this.sepTarget = clamped;
        this.sepDiscard = nextDiscard;
        markSepChanged();
    }

    /** 翻转第 k 行（行序 0..17）的放掉位；目标行 / 越界忽略。 */
    public void toggleSepDiscard(int k) {
        if (!SeparationTargets.isSeparator(machineId())) {
            return;
        }
        if (k < 0 || k >= SeparationTargets.ALL_SPECIES_COUNT || k == this.sepTarget) {
            return;
        }
        this.sepDiscard = (this.sepDiscard ^ (1 << k)) & SeparationTargets.DISCARD_MAX;
        markSepChanged();
    }

    private void markSepChanged() {
        if (this.level != null && this.level.isClientSide) {
            return;
        }
        this.inputDirty = true;
        this.clientDirty = true;
        setChanged();
        syncNow();
    }

    @Override
    public MachineSpec spec() {
        MachineSpec spec = MachineSpecs.byId(machineId());
        if (spec == null) {
            throw new IllegalStateException("气体机器没有 MachineSpec: " + machineId());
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
        if (state.hasProperty(GasMachineConsoleBlock.FACING)) {
            Direction d = state.getValue(GasMachineConsoleBlock.FACING);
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

    /** 面板菜单用：输入物品库存本体（只读/写走 handler 自己的 onContentsChanged）。 */
    public ItemStackHandler inputHandler() {
        return this.inputHandler;
    }

    /** 面板菜单用：输出物品库存本体。 */
    public ItemStackHandler outputHandler() {
        return this.outputHandler;
    }

    /** 面板菜单用：刀头槽本体（仅机床；其它机器恒空）。 */
    public ItemStackHandler toolHandler() {
        return this.toolHandler;
    }

    /** @return 是不是车床 / 卧式铣床（带冷却液 + 刀头双前置的机加工机器）。 */
    public boolean isMachining() {
        return MachiningBalance.isMachining(machineId());
    }

    /** @return 本机刀头物品 id（非机床 ⇒ 空串）。 */
    public String toolItemId() {
        return MachiningBalance.toolItemIdFor(machineId());
    }

    /** @return {@code stack} 是不是本机刀头（车床 = 车刀 / 铣床 = 铣刀）。 */
    public boolean acceptsTool(ItemStack stack) {
        if (stack == null || stack.isEmpty()) {
            return false;
        }
        String id = toolItemId();
        return !id.isEmpty()
                && id.equals(BuiltInRegistries.ITEM.getKey(stack.getItem()).toString());
    }

    /** @return 刀头槽里放着本机合法刀头。 */
    public boolean hasToolHead() {
        return acceptsTool(this.toolHandler.getStackInSlot(0));
    }

    /** @return 刀头剩余加工次数（无刀头 / 非机床 ⇒ 0）。 */
    public int toolUsesRemaining() {
        ItemStack stack = this.toolHandler.getStackInSlot(0);
        if (!acceptsTool(stack)) {
            return 0;
        }
        return MachiningBalance.usesRemaining(stack.getMaxDamage(), stack.getDamageValue());
    }

    /** @return 第一只非空进液罐里的流体（全空 ⇒ EMPTY；2 进液罐口径下逐罐找）。 */
    private FluidStack firstInputFluid() {
        for (FluidTank tank : this.inputFluid) {
            FluidStack fluid = tank.getFluid();
            if (!fluid.isEmpty()) {
                return fluid;
            }
        }
        return FluidStack.EMPTY;
    }

    /** @return 冷却液罐里当前是不是水（低配替代）。 */
    private boolean coolantTankIsWater() {
        FluidStack fluid = firstInputFluid();
        if (fluid.isEmpty()) {
            return false;
        }
        return MachiningBalance.isWater(
                BuiltInRegistries.FLUID.getKey(fluid.getFluid()).toString());
    }

    /** @return 配方标称的整批冷却液量（mB；没有 coolant 条目 ⇒ 0）。 */
    private int machiningCoolantNominal(MachineRecipe recipe) {
        for (GasMachineBalance.FluidNeed need : recipe.fluidNeeds()) {
            if (MachiningBalance.COOLANT_FLUID_ID.equals(need.fluidId())) {
                return need.amount();
            }
        }
        return 0;
    }

    /**
     * 机床本 tick 需从液体输入罐扣的实际液量（mB）；{@code -1} = 条件不满足（缺液 / 流体不对）。
     * <p>冷却液按配方标称量 N、周期 T 用 {@link MachiningBalance#coolantTickDelta} 算份额；
     * 罐内是水时 ×{@link MachiningBalance#WATER_MULT}。
     *
     * @param recipe   正在跑的配方
     * @param progress 即将推进的进度（0..T-1）
     * @return 实际扣量；不满足 ⇒ -1
     */
    private int coolantTickDrainFor(MachineRecipe recipe, int progress) {
        int nominal = machiningCoolantNominal(recipe);
        if (nominal <= 0) {
            return 0;
        }
        if (this.inputFluid.length == 0) {
            return -1;
        }
        FluidStack fluid = firstInputFluid();
        if (fluid.isEmpty()) {
            return -1;
        }
        String id = BuiltInRegistries.FLUID.getKey(fluid.getFluid()).toString();
        if (!MachiningBalance.acceptsCoolantFluid(id)) {
            return -1;
        }
        boolean water = MachiningBalance.isWater(id);
        int delta = MachiningBalance.coolantTickDelta(progress, this.processingTime, nominal);
        int actual = MachiningBalance.actualFluidDrain(delta, water);
        return fluid.getAmount() >= actual ? actual : -1;
    }

    /** 从液体输入罐扣 {@code amount} mB（静默：不广播方块更新，逐刻扣液用）。 */
    private void drainCoolantQuiet(int amount) {
        if (amount <= 0) {
            return;
        }
        this.suppressTankSync = true;
        try {
            int remaining = amount;
            for (FluidTank tank : this.inputFluid) {
                if (remaining <= 0) {
                    break;
                }
                int got = tank.drain(remaining, IFluidHandler.FluidAction.EXECUTE).getAmount();
                remaining -= got;
            }
        } finally {
            this.suppressTankSync = false;
        }
        setChanged();
    }

    /**
     * 交付成功后磨损刀头：本批用过水 −{@link MachiningBalance#WEAR_WATER}（20），
     * 否则 −{@link MachiningBalance#WEAR_COOLANT}（1）；耐久耗尽 ⇒ 刀头报废（槽置空 + 碎裂声）。
     */
    private void applyToolWear() {
        ItemStack stack = this.toolHandler.getStackInSlot(0);
        if (!acceptsTool(stack)) {
            return;
        }
        int wear = MachiningBalance.wearFor(this.batchUsedWater);
        int max = stack.getMaxDamage();
        if (max > 0 && stack.getDamageValue() + wear >= max) {
            this.toolHandler.setStackInSlot(0, ItemStack.EMPTY);
            if (this.level != null) {
                this.level.playSound(null, this.worldPosition,
                        net.minecraft.sounds.SoundEvents.ITEM_BREAK,
                        net.minecraft.sounds.SoundSource.BLOCKS, 0.8F, 1.0F);
            }
            return;
        }
        stack.setDamageValue(stack.getDamageValue() + wear);
        this.toolHandler.setStackInSlot(0, stack);
    }

    /**
     * 机床匹配用的输入快照：忽略液体需求（冷却液 / 水由 BE 逐刻动态检查，见
     * {@link #coolantTickDrainFor}）。其它机器原样返回。
     */
    private MachineRecipe.Input matchInputFor(MachineRecipe recipe, MachineRecipe.Input input) {
        if (!isMachining() || recipe.fluidInputs().isEmpty()) {
            return input;
        }
        return new MachineRecipe.Input(input.items(), List.of(), input.gases());
    }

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

    /**
     * 应力端口当前是否过载（Create 网络容量不够付 {@link #stressApplied()} 的 SU）。
     * <p>照 {@code ProcessStationBlockEntity#kineticOverStressed} 的口径：过载时
     * {@code getSpeed()} 不一定归零（还有理论转速），必须单独看一眼端口 BE 的
     * {@code isOverStressed()}；过载即视为「应力供不足」冻结进度。
     */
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

    /**
     * 仅「成型 且 有在跑的配方」占应力；暂停（欠热 / 欠应力 / 缺电 / 输出满 / 结构未成型）
     * 时未成型返回 0、其余暂停仍占着（输入已扣、机器仍占着流程）—— 与化学池同口径。
     */
    @Override
    public float stressApplied() {
        if (!isStructureFormed()) {
            return 0.0F;
        }
        if (this.cryoActive) {
            return SeparationTargets.RECIPE_STRESS;
        }
        if (this.activeRecipeId == null || this.activeRecipeId.isEmpty()) {
            return 0.0F;
        }
        MachineRecipe recipe = this.activeRecipe;
        if (recipe == null && this.level != null) {
            recipe = resolveActiveRecipe();
            this.activeRecipe = recipe;
        }
        return recipe == null ? 0.0F : recipe.stress();
    }

    /** 整机水平朝向（0..3）。 */
    private int machineFacingIndex() {
        BlockState state = getBlockState();
        if (state.hasProperty(GasMachineConsoleBlock.FACING)) {
            Direction d = state.getValue(GasMachineConsoleBlock.FACING);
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

    // ── 结构核对（照化学池 BE 的口径搬来）──────────────────────────────────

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
        if (state.hasProperty(GasMachineConsoleBlock.FACING)
                && !state.getValue(GasMachineConsoleBlock.FACING).getAxis().isHorizontal()) {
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

    /** 成型只变色：气体机器 CLEAN；拆解恢复 NEUTRAL（与蓝图 palette 一致）。 */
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
            setStatus(Status.UNFORMED);
            return;
        }
        if (!this.manualRunEnabled) {
            // 手动停止 / 默认待机（22 台统一）：冻结当前批次进度与空闲启动（保留已扣输入 / 进度 / 输出）。
            setStatus(Status.IDLE);
        } else if (this.activeRecipeId != null && !this.activeRecipeId.isEmpty()) {
            tickActiveRecipe();
        } else if (this.cryoActive) {
            tickActiveCryo();
        } else if (SeparationTargets.isSeparator(machineId())) {
            tryStartCryo();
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
        MachineRecipe recipe = resolveActiveRecipe();
        if (recipe == null) {
            // 数据包删/改掉了当前配方：清掉活动状态并释放应力占用，避免永久卡在 MISSING_RECIPE。
            this.activeRecipe = null;
            this.activeRecipeId = "";
            this.progress = 0;
            this.carriedGas = FluidStack.EMPTY;
            this.inputDirty = true;
            setChanged();
            setStatus(Status.MISSING_RECIPE);
            refreshStress();
            return;
        }
        this.activeRecipe = recipe;
        if (this.processingTime != recipe.ticks()) {
            this.processingTime = recipe.ticks();
            this.clientDirty = true;
        }
        if (this.progress >= this.processingTime) {
            // 已跑满：只重试交付（交付本身不扣 FE / 不看热·应力·电量），
            // 必须排在三个闸门之前 —— 否则输出满 + 电量恰为 0 时会误报 PAUSED_FE/HEAT，
            // 且之后条件不满足就一直不交付。
            // 机床：交付那刻要磨刀头 ⇒ 缺刀头不交付（冻结在满进度，放回刀头再交）。
            if (isMachining() && !hasToolHead()) {
                setStatus(Status.PAUSED_TOOL);
                return;
            }
            if (tryDeliver(recipe)) {
                return;
            }
            setStatus(Status.WAITING_OUTPUT);
            return;
        }
        int perTick = GasMachineBalance.fePerTick(recipe.fe(), recipe.ticks());
        if (!GasMachineBalance.heatSatisfied(recipe.heat(), perTick, this.energy.stored())) {
            setStatus(Status.PAUSED_HEAT);
            return;
        }
        if (!GasMachineBalance.stressSatisfied(recipe.stress(), kineticSpeed())
                || (recipe.stress() > 0 && stressOverStressed())) {
            setStatus(Status.PAUSED_STRESS);
            return;
        }
        if (perTick > 0 && this.energy.stored() < perTick) {
            setStatus(Status.PAUSED_FE);
            return;
        }
        // 🔴 机床双门（2026-12-28）：缺刀头 / 缺冷却液（或水）⇒ 停机冻结（不扣 FE、不扣液、不清进度）。
        int coolantDrain = 0;
        boolean coolantWater = false;
        if (isMachining()) {
            if (!hasToolHead()) {
                setStatus(Status.PAUSED_TOOL);
                return;
            }
            coolantDrain = coolantTickDrainFor(recipe, this.progress);
            if (coolantDrain < 0) {
                setStatus(Status.PAUSED_COOLANT);
                return;
            }
            coolantWater = coolantTankIsWater();
        }
        if (perTick > 0) {
            this.energy.consume(perTick);
            this.clientDirty = true;
        }
        if (isMachining()) {
            if (coolantDrain > 0) {
                drainCoolantQuiet(coolantDrain);
            }
            if (coolantWater) {
                this.batchUsedWater = true;
            }
            this.clientDirty = true;
        }
        this.progress = GasMachineBalance.nextProgress(this.progress, true, this.processingTime);
        this.clientDirty = true;
        setChanged();
        if (this.progress >= this.processingTime) {
            if (tryDeliver(recipe)) {
                return;
            }
            setStatus(Status.WAITING_OUTPUT);
            return;
        }
        setStatus(Status.RUNNING);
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

    private MachineRecipe resolveActiveRecipe() {
        if (this.activeRecipeId == null || this.activeRecipeId.isEmpty() || this.level == null) {
            return null;
        }
        // O(1) 按 id 反查（不每 tick 扫全表、不每条 holder.id().toString() 分配字符串）。
        ResourceLocation key = activeRecipeKey();
        if (key == null) {
            return null;
        }
        RecipeHolder<?> holder = this.level.getRecipeManager().byKey(key).orElse(null);
        if (holder == null || !(holder.value() instanceof MachineRecipe)) {
            return null;
        }
        @SuppressWarnings("unchecked")
        RecipeHolder<MachineRecipe> typed = (RecipeHolder<MachineRecipe>) (RecipeHolder<?>) holder;
        return runtimeValid(typed) ? typed.value() : null;
    }

    // ── 空闲扫描 / 启动（凑齐一次性消耗）──────────────────────────────────

    private MachineRecipe.Input snapshotInput() {
        List<ItemStack> items = new ArrayList<>(inputHandler.getSlots());
        for (int i = 0; i < inputHandler.getSlots(); i++) {
            items.add(inputHandler.getStackInSlot(i));
        }
        List<FluidStack> gases = new ArrayList<>(inputGas.length);
        for (FluidTank tank : inputGas) {
            gases.add(tank.getFluid());
        }
        List<FluidStack> liquids = new ArrayList<>(inputFluid.length);
        for (FluidTank tank : inputFluid) {
            liquids.add(tank.getFluid());
        }
        return new MachineRecipe.Input(items, liquids, gases);
    }

    // ── 深冷空分塔动态批次（tryStartCryo / tickActiveCryo / tryDeliverCryo）────────

    /** 深冷空分塔空闲扫描：整罐 mixed_gas + 当前目标/放掉 → Plan → 扣整罐并快照。 */
    private void tryStartCryo() {
        String target = SeparationTargets.targetGasId(SeparationTargets.clamp(this.sepTarget));
        int outCap = GasMachineBalance.outputCapacityFor(machineId());
        CryoFractionation.Plan plan = CryoFractionation.plan(
                gasStates(this.inputGas), target, this.sepDiscard,
                gasStates(this.outputGas), outCap);
        if (!plan.ok()) {
            if (plan.reject() == CryoFractionation.Reject.OUTPUT_FULL) {
                setStatus(Status.WAITING_OUTPUT);
            } else {
                setStatus(Status.IDLE);
            }
            return;
        }
        setTankState(this.inputGas[plan.inputTank()], GasTankState.EMPTY);
        this.cryoActive = true;
        this.cryoPlan = plan;
        this.activeRecipeId = "";
        this.activeRecipe = null;
        this.progress = 0;
        this.processingTime = SeparationTargets.RECIPE_TICKS;
        this.batchUsedWater = false;
        this.inputDirty = true;
        this.clientDirty = true;
        setChanged();
        setStatus(Status.RUNNING);
        refreshStress();
    }

    /** 动态批次推进：200 刻 · 4000 FE · 64 SU · 不加热；交付照启动时的 Plan 快照。 */
    private void tickActiveCryo() {
        CryoFractionation.Plan plan = this.cryoPlan;
        if (plan == null || !plan.ok()) {
            this.cryoActive = false;
            this.cryoPlan = null;
            this.progress = 0;
            setStatus(Status.IDLE);
            refreshStress();
            return;
        }
        if (this.processingTime != SeparationTargets.RECIPE_TICKS) {
            this.processingTime = SeparationTargets.RECIPE_TICKS;
            this.clientDirty = true;
        }
        if (this.progress >= this.processingTime) {
            if (tryDeliverCryo(plan)) {
                return;
            }
            setStatus(Status.WAITING_OUTPUT);
            return;
        }
        int perTick = GasMachineBalance.fePerTick(
                SeparationTargets.RECIPE_FE, SeparationTargets.RECIPE_TICKS);
        if (!GasMachineBalance.stressSatisfied(
                SeparationTargets.RECIPE_STRESS, kineticSpeed())
                || (SeparationTargets.RECIPE_STRESS > 0 && stressOverStressed())) {
            setStatus(Status.PAUSED_STRESS);
            return;
        }
        if (perTick > 0 && this.energy.stored() < perTick) {
            setStatus(Status.PAUSED_FE);
            return;
        }
        if (perTick > 0) {
            this.energy.consume(perTick);
            this.clientDirty = true;
        }
        this.progress = GasMachineBalance.nextProgress(
                this.progress, true, this.processingTime);
        this.clientDirty = true;
        setChanged();
        if (this.progress >= this.processingTime) {
            if (tryDeliverCryo(plan)) {
                return;
            }
            setStatus(Status.WAITING_OUTPUT);
            return;
        }
        setStatus(Status.RUNNING);
    }

    /** 交付快照 Plan 的产出（纯气 + 余气 mixed_gas；放空不进 outputs）。 */
    private boolean tryDeliverCryo(CryoFractionation.Plan plan) {
        GasTankState[] gasAfter = GasMachineBalance.planGasOutputs(
                gasStates(this.outputGas),
                GasMachineBalance.outputCapacityFor(machineId()),
                plan.outputs());
        if (gasAfter == null) {
            return false;
        }
        for (int i = 0; i < this.outputGas.length; i++) {
            setTankState(this.outputGas[i], gasAfter[i]);
        }
        this.cryoActive = false;
        this.cryoPlan = null;
        this.progress = 0;
        this.inputDirty = true;
        this.clientDirty = true;
        setChanged();
        setStatus(Status.IDLE);
        refreshStress();
        return true;
    }

    private void tryStartRecipe() {
        if (!this.inputDirty && this.scanCooldown > 0) {
            this.scanCooldown--;
            return;
        }
        this.scanCooldown = RECIPE_SCAN_COOLDOWN_TICKS;
        this.inputDirty = false;
        MachineRecipe.Input input = snapshotInput();
        // 科研门禁的已完成集合 / 研究树每次扫描只取一次（不在每条配方上 new Factory）。
        ServerLevel serverLevel = this.level instanceof ServerLevel sl ? sl : null;
        Set<String> doneNodes = serverLevel == null ? null
                : ResearchSavedData.get(serverLevel).state().done();
        ResearchTree gateTree = serverLevel == null ? null : ResearchTree.bundled();
        List<RecipeHolder<MachineRecipe>> candidates = new ArrayList<>();
        for (RecipeHolder<MachineRecipe> holder : machineRecipes()) {
            // 🔴 科研门禁（ResearchGate）：未解锁的配方不参与匹配（视作没有这条配方）。
            if (serverLevel != null
                    && !ResearchGate.isUnlocked(gateTree, doneNodes, holder.id().toString())) {
                continue;
            }
            candidates.add(holder);
        }
        if (candidates.isEmpty()) {
            setStatus(Status.IDLE);
            return;
        }
        int selected = getSelectedGroup();
        if (selected >= 0) {
            candidates.removeIf(h -> !EndgameMachineControl.allowsRecipe(
                    machineId(), selected, h.id().toString()));
            if (candidates.isEmpty()) {
                setStatus(Status.IDLE);
                return;
            }
        }
        // 🔴 条目多 = 更专门优先（与 ChemistryPoolBalance.compareCandidates 同口径）：
        //    例 CVD 炉的 mixed_gas(2 条目) 必须先于纯 silane(1 条目) 被尝试，
        //    否则纯气配方会把混合气当原料抢走。平手按配方 id 字典序。
        candidates.sort((a, b) -> {
            int c = Integer.compare(b.value().inputEntryCount(), a.value().inputEntryCount());
            return c != 0 ? c : a.id().compareTo(b.id());
        });
        boolean blockedByOutput = false;
        boolean blockedByTool = false;
        boolean blockedByCoolant = false;
        for (RecipeHolder<MachineRecipe> holder : candidates) {
            MachineRecipe cand = holder.value();
            if (!cand.matches(matchInputFor(cand, input), this.level)) {
                continue;
            }
            // 需要携带栈的配方（灌装 / 放气 mixed_gas 无 comp）：先从当前原料取候选携带栈。
            FluidStack carrier = captureCarriedGas(holder.value());
            if (carrier == null) {
                continue;
            }
            if (!canFitOutputsForRecipe(holder.value(), carrier)) {
                blockedByOutput = true;
                continue;
            }
            // 🔴 机床启动前双门：缺刀头 / 缺冷却液（或水）⇒ 不激活（不吞物品），只报状态。
            if (isMachining()) {
                if (!hasToolHead()) {
                    blockedByTool = true;
                    continue;
                }
                if (coolantTickDrainFor(cand, 0) < 0) {
                    blockedByCoolant = true;
                    continue;
                }
            }
            if (activateRecipe(holder)) {
                return;
            }
        }
        if (blockedByOutput) {
            setStatus(Status.WAITING_OUTPUT);
        } else if (blockedByTool) {
            setStatus(Status.PAUSED_TOOL);
        } else if (blockedByCoolant) {
            setStatus(Status.PAUSED_COOLANT);
        } else {
            setStatus(Status.IDLE);
        }
    }

    /**
     * <b>启动（原子操作）</b>：再校验一次匹配 → 同 tick 同方法内一次性扣掉全部输入 →
     * 记 activeRecipeId / progress=0 → 刷新应力。
     */
    private boolean activateRecipe(RecipeHolder<MachineRecipe> holder) {
        MachineRecipe recipe = holder.value();
        if (!recipe.matches(matchInputFor(recipe, snapshotInput()), this.level)) {
            return false;
        }
        if (!consumeAll(recipe)) {
            return false;
        }
        this.activeRecipeId = holder.id().toString();
        this.activeRecipe = recipe;
        this.progress = 0;
        this.processingTime = recipe.ticks();
        this.batchUsedWater = false;
        this.inputDirty = true;
        setChanged();
        setStatus(Status.RUNNING);
        refreshStress();
        return true;
    }

    /**
     * <b>原子扣除全部输入</b>：先算好物品每格扣多少 + 气体每罐扣完后的状态，
     * 全部成立才一次性落账（单线程服务器，无部分扣除）。
     */
    private boolean consumeAll(MachineRecipe recipe) {
        int slots = inputHandler.getSlots();
        int[] before = new int[slots];
        for (int i = 0; i < slots; i++) {
            ItemStack stack = inputHandler.getStackInSlot(i);
            before[i] = stack.isEmpty() ? 0 : stack.getCount();
        }
        List<boolean[]> rows = new ArrayList<>();
        for (MachineRecipe.ItemSpec need : recipe.itemInputs()) {
            boolean[] row = new boolean[slots];
            for (int i = 0; i < slots; i++) {
                row[i] = MachineRecipe.stackMatches(need, inputHandler.getStackInSlot(i));
            }
            for (int k = 0; k < need.count(); k++) {
                rows.add(row);
            }
        }
        int[] after = ChemistryPoolBalance.greedyConsume(before, rows.toArray(new boolean[0][]));
        if (after == null) {
            return false;
        }
        // 携带栈必须在扣料前从当前物品槽 / 进气罐捕获
        FluidStack carrier = captureCarriedGas(recipe);
        if (carrier == null) {
            return false;
        }
        GasTankState[] gasBefore = gasStates(inputGas);
        GasTankState[] gasAfter = GasMachineBalance.planGasConsume(gasBefore, recipe.gasNeeds());
        if (gasAfter == null) {
            return false;
        }
        GasMachineBalance.FluidTankState[] fluidBefore = fluidStates(inputFluid);
        // 🔴 机床：冷却液不入原子扣（在 tickActiveRecipe 里按进度逐刻扣冷却液或水）；
        //    其它机器（蒸汽重整炉等）照旧启动即扣。
        GasMachineBalance.FluidTankState[] fluidAfter = isMachining()
                ? fluidBefore
                : GasMachineBalance.planFluidConsume(fluidBefore, recipe.fluidNeeds());
        if (fluidAfter == null) {
            return false;
        }
        for (int i = 0; i < slots; i++) {
            int take = before[i] - after[i];
            if (take > 0) {
                inputHandler.extractItem(i, take, false);
            }
        }
        for (int i = 0; i < inputGas.length; i++) {
            setTankState(inputGas[i], gasAfter[i]);
        }
        for (int i = 0; i < inputFluid.length; i++) {
            setFluidTankState(inputFluid[i], fluidAfter[i]);
        }
        this.carriedGas = carrier;
        return true;
    }

    /**
     * <b>捕获本次批次的携带混合气栈</b>。
     * <ul>
     *   <li>配方不需要携带栈 ⇒ {@link FluidStack#EMPTY}；</li>
     *   <li>放气：从匹配 {@code bottle_fluid=mixed_gas} 的输入满瓶读 {@code FLUID_CONTENT}；</li>
     *   <li>灌装：从进气罐里匹配 {@code mixed_gas（无 comp）} 需求的那只罐取栈；</li>
     *   <li>需要携带栈但取不到有效 {@code mixed_gas} ⇒ {@code null}（拒绝启动该批）。</li>
     * </ul>
     */
    private FluidStack captureCarriedGas(MachineRecipe recipe) {
        if (!recipe.itemOutNeedsCarrier() && !recipe.gasOutputNeedsCarrier()) {
            return FluidStack.EMPTY;
        }
        // ① 放气：输入满瓶 bottle_fluid = mixed_gas
        for (MachineRecipe.ItemSpec spec : recipe.itemInputs()) {
            if (!spec.hasBottleFluid()
                    || !GasMachineBalance.MIXED_GAS_ID.equals(spec.bottleFluid())) {
                continue;
            }
            for (int i = 0; i < inputHandler.getSlots(); i++) {
                ItemStack stack = inputHandler.getStackInSlot(i);
                if (!MachineRecipe.stackMatches(spec, stack)) {
                    continue;
                }
                FluidStack content = fluidContentOf(stack);
                if (isValidMixedCarrier(content)) {
                    return content.copy();
                }
            }
        }
        // ② 灌装：进气罐 mixed_gas（无 comp 需求）取匹配罐的 FluidStack
        for (MachineRecipe.GasSpec need : recipe.gasInputs()) {
            if (!GasMachineBalance.MIXED_GAS_ID.equals(need.gasId()) || need.hasComp()) {
                continue;
            }
            for (FluidTank tank : inputGas) {
                FluidStack fluid = tank.getFluid();
                if (isValidMixedCarrier(fluid) && fluid.getAmount() >= need.amount()) {
                    return fluid.copy();
                }
            }
            for (FluidTank tank : inputGas) {
                FluidStack fluid = tank.getFluid();
                if (isValidMixedCarrier(fluid)) {
                    return fluid.copy();
                }
            }
        }
        return null;
    }

    /** 物品栈 {@code FLUID_CONTENT} → FluidStack（缺失 / 空 ⇒ EMPTY）。 */
    private static FluidStack fluidContentOf(ItemStack stack) {
        if (stack == null || stack.isEmpty()) {
            return FluidStack.EMPTY;
        }
        SimpleFluidContent content = stack.get(ModDataComponents.FLUID_CONTENT.get());
        if (content == null || content.isEmpty()) {
            return FluidStack.EMPTY;
        }
        FluidStack stored = content.copy();
        return stored == null ? FluidStack.EMPTY : stored;
    }

    /** 有效的混合气携带栈：{@code mixed_gas} + 非空 + 成分表非空。 */
    private static boolean isValidMixedCarrier(FluidStack stack) {
        if (!MachineRecipe.isMixedCarrier(stack)) {
            return false;
        }
        return !ModFluids.compositionOf(stack).isEmpty();
    }

    // ── 液体输入罐快照 ↔ FluidTank ────────────────────────────────────────

    private static GasMachineBalance.FluidTankState[] fluidStates(FluidTank[] tanks) {
        GasMachineBalance.FluidTankState[] out =
                new GasMachineBalance.FluidTankState[tanks.length];
        for (int i = 0; i < tanks.length; i++) {
            FluidStack stack = tanks[i].getFluid();
            if (stack.isEmpty()) {
                out[i] = GasMachineBalance.FluidTankState.EMPTY;
                continue;
            }
            out[i] = new GasMachineBalance.FluidTankState(
                    BuiltInRegistries.FLUID.getKey(stack.getFluid()).toString(),
                    stack.getAmount());
        }
        return out;
    }

    private static void setFluidTankState(FluidTank tank,
                                          GasMachineBalance.FluidTankState state) {
        if (state == null || state.isEmpty()) {
            tank.setFluid(FluidStack.EMPTY);
            return;
        }
        ResourceLocation loc = ResourceLocation.tryParse(state.fluidId());
        Fluid fluid = loc == null ? null
                : BuiltInRegistries.FLUID.getOptional(loc).orElse(null);
        if (fluid == null) {
            tank.setFluid(FluidStack.EMPTY);
            return;
        }
        tank.setFluid(new FluidStack(fluid, state.amount()));
    }

    // ── 交付（干跑 / 真放）────────────────────────────────────────────────

    /** 配方液体产出 → 纯类口径（{@link GasMachineBalance#planFluidOutputs} 用）。 */
    private static List<GasMachineBalance.FluidNeed> fluidOutputNeeds(MachineRecipe recipe) {
        List<GasMachineBalance.FluidNeed> out =
                new ArrayList<>(recipe.fluidOutputs().size());
        for (MachineRecipe.FluidAmount a : recipe.fluidOutputs()) {
            out.add(new GasMachineBalance.FluidNeed(a.fluidId(), a.amount()));
        }
        return out;
    }

    private boolean tryDeliver(MachineRecipe recipe) {
        List<ItemStack> itemOutputs = recipe.itemOutputStacks(this.carriedGas);
        if (itemOutputs.size() != recipe.itemOutputs().size()) {
            return false;   // 有物品产出 id 解析不到（或 mixed 携带栈无效）
        }
        if (!itemsFit(itemOutputs)) {
            return false;
        }
        List<GasMachineBalance.GasAmount> gasOutputs = recipe.gasResults(this.carriedGas);
        if (gasOutputs == null) {
            return false;
        }
        GasTankState[] gasAfter = GasMachineBalance.planGasOutputs(
                gasStates(outputGas), GasMachineBalance.outputCapacityFor(machineId()),
                gasOutputs);
        if (gasAfter == null) {
            return false;
        }
        GasMachineBalance.FluidTankState[] fluidAfter = GasMachineBalance.planFluidOutputs(
                fluidStates(outputFluid), GasMachineBalance.FLUID_OUT_TANK_CAPACITY,
                fluidOutputNeeds(recipe));
        if (fluidAfter == null) {
            return false;
        }
        if (!placeItems(itemOutputs)) {
            return false;
        }
        for (int i = 0; i < outputGas.length; i++) {
            setTankState(outputGas[i], gasAfter[i]);
        }
        for (int i = 0; i < outputFluid.length; i++) {
            setFluidTankState(outputFluid[i], fluidAfter[i]);
        }
        if (isMachining()) {
            // 交付成功那刻才磨刀头：冷却液 −1（1000 次）/ 水 −20（50 次），耗尽即报废。
            applyToolWear();
            this.batchUsedWater = false;
        }
        this.activeRecipeId = "";
        this.activeRecipe = null;
        this.progress = 0;
        this.carriedGas = FluidStack.EMPTY;
        this.inputDirty = true;
        setChanged();
        setStatus(Status.IDLE);
        refreshStress();
        return true;
    }

    /** 启动前干跑：检查输出物品槽 / 出气罐 / 出液罐放不放得下这条配方的全部产出（带携带栈）。 */
    private boolean canFitOutputsForRecipe(MachineRecipe recipe, FluidStack carrier) {
        List<ItemStack> itemOutputs = recipe.itemOutputStacks(carrier);
        if (itemOutputs.size() != recipe.itemOutputs().size()) {
            return false;
        }
        if (!itemsFit(itemOutputs)) {
            return false;
        }
        List<GasMachineBalance.GasAmount> gasOutputs = recipe.gasResults(carrier);
        if (gasOutputs == null) {
            return false;
        }
        if (GasMachineBalance.planGasOutputs(gasStates(outputGas),
                GasMachineBalance.outputCapacityFor(machineId()), gasOutputs) == null) {
            return false;
        }
        return GasMachineBalance.planFluidOutputs(fluidStates(outputFluid),
                GasMachineBalance.FLUID_OUT_TANK_CAPACITY, fluidOutputNeeds(recipe)) != null;
    }

    /**
     * 输出槽能否放下这批物品（干跑）。
     * <p>🔴 旧实现把物品编码成 {@code itemId + "|" + components.hashCode()} 字符串再交给
     * 纯类 {@code canFitItems}：32 位 hashCode 碰撞（或同名不同组件）会让干跑误判能放，
     * 真放时 {@link ItemStack#isSameItemSameComponents} 不认 → 半写入后返回 false，
     * 产出既留在槽里又会被下一 tick 重试。现改为与 {@link #placeItems} 共用同一套
     * {@link #simulatePlaceItems} 精确比对。
     */
    private boolean itemsFit(List<ItemStack> adds) {
        return simulatePlaceItems(adds, null);
    }

    /**
     * 把产出写进输出槽：先整批干跑，同一套结果再落账（原子：放不下时一槽都不写）。
     */
    private boolean placeItems(List<ItemStack> outputs) {
        return simulatePlaceItems(outputs, this.outputHandler);
    }

    /**
     * 物品放置的干跑 / 落账共用实现（{@link ItemStack#isSameItemSameComponents} 精确匹配）。
     *
     * @param adds   待放入的产出栈
     * @param target 非 {@code null} ⇒ 干跑通过后把结果写回该 handler；{@code null} ⇒ 只判定
     * @return 全部放得下才返回 true；false 时绝不对 {@code target} 写入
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
            // ① 先叠到已有同物品同组件的槽（单格上限 = ITEM_SLOT_LIMIT 与最大堆叠取小）
            for (int i = 0; i < n && remaining > 0; i++) {
                if (templates[i] == null
                        || !ItemStack.isSameItemSameComponents(templates[i], add)) {
                    continue;
                }
                int limit = Math.min(GasMachineBalance.ITEM_SLOT_LIMIT,
                        Math.min(templates[i].getMaxStackSize(), add.getMaxStackSize()));
                int free = Math.max(0, limit - counts[i]);
                int put = Math.min(free, remaining);
                if (put > 0) {
                    counts[i] += put;
                    remaining -= put;
                }
            }
            // ② 再找空槽
            for (int i = 0; i < n && remaining > 0; i++) {
                if (templates[i] != null) {
                    continue;
                }
                int limit = Math.min(GasMachineBalance.ITEM_SLOT_LIMIT,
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

    // ── 气罐快照 ↔ FluidTank（成分组件随栈走）─────────────────────────────

    private static GasTankState[] gasStates(FluidTank[] tanks) {
        GasTankState[] out = new GasTankState[tanks.length];
        for (int i = 0; i < tanks.length; i++) {
            FluidStack stack = tanks[i].getFluid();
            if (stack.isEmpty()) {
                out[i] = GasTankState.EMPTY;
                continue;
            }
            String id = BuiltInRegistries.FLUID.getKey(stack.getFluid()).toString();
            out[i] = new GasTankState(id, stack.getAmount(), compositionMap(stack));
        }
        return out;
    }

    private static void setTankState(FluidTank tank, GasTankState state) {
        if (state == null || state.isEmpty()) {
            tank.setFluid(FluidStack.EMPTY);
            return;
        }
        ResourceLocation loc = ResourceLocation.tryParse(state.gasId());
        Fluid fluid = loc == null ? null : BuiltInRegistries.FLUID.getOptional(loc).orElse(null);
        if (fluid == null) {
            tank.setFluid(FluidStack.EMPTY);
            return;
        }
        FluidStack stack = new FluidStack(fluid, state.amount());
        if (!state.comp().isEmpty()) {
            ModFluids.withComposition(stack, compositionOf(state.comp()));
        }
        tank.setFluid(stack);
    }

    /** FluidStack 的成分表 → 纯类字符串 map（纯气 / 无组件 ⇒ 空 map）。 */
    private static Map<String, Integer> compositionMap(FluidStack stack) {
        ModFluids.GasComposition comp = ModFluids.compositionOf(stack);
        if (comp.isEmpty()) {
            return Map.of();
        }
        LinkedHashMap<String, Integer> raw = new LinkedHashMap<>();
        for (Map.Entry<ResourceLocation, Integer> e : comp.permille().entrySet()) {
            raw.put(e.getKey().toString(), e.getValue());
        }
        // 稳定顺序：18 行行序优先（决定余气最大余数法并列 / 结果框显示顺序）。
        LinkedHashMap<String, Integer> out = new LinkedHashMap<>();
        for (String gas : SeparationTargets.ALL_GAS_IDS) {
            Integer v = raw.get(gas);
            if (v != null && v > 0) {
                out.put(gas, v);
            }
        }
        for (Map.Entry<String, Integer> e : raw.entrySet()) {
            if (!out.containsKey(e.getKey()) && e.getValue() != null && e.getValue() > 0) {
                out.put(e.getKey(), e.getValue());
            }
        }
        return out;
    }

    /** 纯类字符串 map → {@code GasComposition}（ResourceLocation 键）。 */
    private static ModFluids.GasComposition compositionOf(Map<String, Integer> comp) {
        LinkedHashMap<ResourceLocation, Integer> out = new LinkedHashMap<>();
        for (Map.Entry<String, Integer> e : comp.entrySet()) {
            ResourceLocation loc = ResourceLocation.tryParse(e.getKey());
            if (loc != null) {
                out.put(loc, e.getValue());
            }
        }
        return out.isEmpty() ? ModFluids.GasComposition.EMPTY
                : new ModFluids.GasComposition(out);
    }

    // ── 配方缓存与原料过滤 ─────────────────────────────────────────────────

    private List<RecipeHolder<MachineRecipe>> currentRecipes() {
        if (this.level == null) {
            return List.of();
        }
        RecipeManager manager = this.level.getRecipeManager();
        Object version = manager.getRecipes();   // 同一次加载恒同一视图对象；/reload 换新
        if (this.recipeVersion != version) {
            this.recipeVersion = version;
            rebuildFilterCache(manager.getAllRecipesFor(ModRecipes.MACHINE_RECIPE.get()));
        }
        return this.recipeCache;
    }

    /** 本机可用配方（machineId 匹配 + runtimeValid）—— 匹配扫描的候选池。 */
    private List<RecipeHolder<MachineRecipe>> machineRecipes() {
        currentRecipes();
        return this.machineRecipes;
    }

    private void rebuildFilterCache(List<RecipeHolder<MachineRecipe>> list) {
        this.recipeCache = list;
        List<MachineRecipe.ItemSpec> items = new ArrayList<>();
        List<GasAmount> gases = new ArrayList<>();
        List<GasMachineBalance.FluidNeed> fluids = new ArrayList<>();
        List<RecipeHolder<MachineRecipe>> own = new ArrayList<>();
        for (RecipeHolder<MachineRecipe> holder : list) {
            if (!runtimeValid(holder)) {
                continue;
            }
            own.add(holder);
            MachineRecipe recipe = holder.value();
            items.addAll(recipe.itemInputs());
            gases.addAll(recipe.gasNeeds());
            fluids.addAll(recipe.fluidNeeds());
        }
        this.machineRecipes = List.copyOf(own);
        this.filterItemSpecs = List.copyOf(items);
        this.filterGasNeeds = List.copyOf(gases);
        this.filterFluidNeeds = List.copyOf(fluids);
    }

    private boolean runtimeValid(RecipeHolder<MachineRecipe> holder) {
        MachineRecipe recipe = holder.value();
        if (!machineId().equals(recipe.machine())) {
            // 别的机器的配方：本机根本不认，静默跳过（首刻每台 BE 都会巡检全表，不刷 WARN）。
            return false;
        }
        if (!recipe.fluidOutputs().isEmpty()) {
            // 液体产出要求本机布局有 FLUID_OUT 口（终局奇观：虚空蒸馏塔 / 熔铸炉）。
            MachineSpec spec = MachineSpecs.byId(machineId());
            if (spec == null || spec.uniqueRoleCell(MachineRole.FLUID_OUT) < 0) {
                warnInvalidRecipeOnce(holder, "含液体产出但本机布局没有 FLUID_OUT 口");
                return false;
            }
        }
        if (!recipe.fluidInputs().isEmpty()) {
            // 液体输入配方要求本机布局有 FLUID_IN 口（蒸汽重整炉 / 车床 / 卧式铣床）。
            MachineSpec spec = MachineSpecs.byId(machineId());
            if (spec == null || spec.uniqueRoleCell(MachineRole.FLUID_IN) < 0) {
                warnInvalidRecipeOnce(holder, "含液体输入但本机布局没有 FLUID_IN 口");
                return false;
            }
        }
        if (isMachining()) {
            // 🔴 机床的液体输入只能是冷却液：水由 BE 动态替代（×8 耗量），不写进配方。
            for (MachineRecipe.FluidAmount amount : recipe.fluidInputs()) {
                if (!MachiningBalance.COOLANT_FLUID_ID.equals(amount.fluidId())) {
                    warnInvalidRecipeOnce(holder, "机床液体输入只能是冷却液（水由运行时替代）");
                    return false;
                }
            }
        }
        return true;
    }

    /** 本机配方但数据非法：同一配方每条 BE 只 warn 一次。 */
    private void warnInvalidRecipeOnce(RecipeHolder<MachineRecipe> holder, String reason) {
        if (this.warnedInvalidRecipes.add(holder.id().toString())) {
            UnitOperations.LOGGER.warn(
                    "气体机器配方 {} 属于本机 {} 但{}，已跳过",
                    holder.id(), machineId(), reason);
        }
    }

    private void ensureRecipeCache() {
        currentRecipes();
    }

    // ── 原料拒收 ──────────────────────────────────────────────────────────

    /** 物品是不是本机某条配方需要的原料（无配方需要 ⇒ 拒收）。 */
    public boolean acceptsItem(ItemStack stack) {
        if (stack == null || stack.isEmpty()) {
            return false;
        }
        ensureRecipeCache();
        for (MachineRecipe.ItemSpec spec : this.filterItemSpecs) {
            if (MachineRecipe.stackMatches(spec, stack)) {
                return true;
            }
        }
        return false;
    }

    /**
     * 气体能不能进进气罐：必须是我们已知的气体，且本机某条配方的气体需求认它
     * （纯物种 / 指定成分的混合气 / 含该物种成分的混合气，见
     * {@link GasMachineBalance#acceptsGasInput}）。
     */
    public boolean acceptsGas(FluidStack stack) {
        if (stack == null || stack.isEmpty()) {
            return false;
        }
        if (!ModFluids.isOneOfOurGases(stack)) {
            return false;
        }
        String id = BuiltInRegistries.FLUID.getKey(stack.getFluid()).toString();
        if (SeparationTargets.isSeparator(machineId())) {
            // 深冷空分塔只收 mixed_gas（任意 comp）；纯气不收。
            return GasMachineBalance.MIXED_GAS_ID.equals(id);
        }
        ensureRecipeCache();
        return GasMachineBalance.acceptsGasInput(this.filterGasNeeds, id,
                compositionMap(stack));
    }

    /**
     * 液体能不能进液体输入罐（蒸汽重整炉 FLUID_IN）：必须不是气体（本工程气体物种
     * 不走流体管），且本机某条配方认它（目前只有 {@code minecraft:water}）。
     * <p>🔴 车床 / 卧式铣床（机床）：接受 {@code unit_operations:coolant}（正式冷却液）
     * 与 {@code minecraft:water}（低配替代，×8 耗量、×20 刀头磨损）。
     */
    public boolean acceptsFluid(FluidStack stack) {
        if (stack == null || stack.isEmpty()) {
            return false;
        }
        if (ModFluids.isOneOfOurGases(stack)) {
            return false;   // 气体走气体口，不许从流体口灌
        }
        String id = BuiltInRegistries.FLUID.getKey(stack.getFluid()).toString();
        if (isMachining()) {
            return MachiningBalance.acceptsCoolantFluid(id);
        }
        ensureRecipeCache();
        return GasMachineBalance.acceptsFluidInput(this.filterFluidNeeds, id);
    }

    // ── 能力视图 ──────────────────────────────────────────────────────────

    /** 气体端口能力视图：fill 只进进气罐、drain 只出出气罐（同一本账）。 */
    public IFluidHandler getGasPortCapability() {
        return this.gasPort;
    }

    /**
     * 液体端口能力视图（{@code machine_fluid_port}）：组合视图 ——
     * fill 只进液体输入罐（只收配方需要的流体），drain 只从液体输出罐抽。
     */
    public IFluidHandler getFluidPortCapability() {
        return this.fluidPort;
    }

    /**
     * 液体端口能力视图（按端口角色窄化）：
     * {@link MachineRole#FLUID_IN} 只暴露进液罐（只能灌入、drain 恒空）；
     * {@link MachineRole#FLUID_OUT} 只暴露出液罐（只能抽走、fill 恒 0）；
     * 本机布局没有 FLUID_OUT 口时出液罐不对外暴露（0 罐）。
     */
    public IFluidHandler getFluidPortCapability(MachineRole role) {
        if (role == MachineRole.FLUID_IN) {
            return new FluidSideHandler(true);
        }
        if (role == MachineRole.FLUID_OUT) {
            return new FluidSideHandler(false);
        }
        return this.fluidPort;
    }

    /** @return 本机布局是否有 FLUID_IN 口 */
    public boolean hasFluidInPort() {
        MachineSpec spec = MachineSpecs.byId(machineId());
        return spec != null && spec.uniqueRoleCell(MachineRole.FLUID_IN) >= 0;
    }

    /** @return 本机布局是否有 FLUID_OUT 口（无口不暴露出液罐） */
    public boolean hasFluidOutPort() {
        MachineSpec spec = MachineSpecs.byId(machineId());
        return spec != null && spec.uniqueRoleCell(MachineRole.FLUID_OUT) >= 0;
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
            return slot >= 0 && slot < getSlots() ? this.handler.getStackInSlot(slot)
                    : ItemStack.EMPTY;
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
            if (this.insertAllowed || slot < 0 || slot >= getSlots()) {
                return ItemStack.EMPTY;
            }
            return this.handler.extractItem(slot, amount, simulate);
        }

        @Override
        public int getSlotLimit(int slot) {
            return slot >= 0 && slot < getSlots() ? this.handler.getSlotLimit(slot) : 0;
        }

        @Override
        public boolean isItemValid(int slot, ItemStack stack) {
            return this.insertAllowed && slot >= 0 && slot < getSlots() && acceptsItem(stack);
        }
    }

    /**
     * <b>气体端口视图</b>：<b>fill 只进进气罐、drain 只出出气罐</b>；
     * 进气罐只收本机配方需要的原料气体（{@link #acceptsGas}）。
     * 同一本账：直接持罐数组引用，不复制、不另存。
     */
    private final class GasPortHandler implements IFluidHandler {

        @Override
        public int getTanks() {
            return inputGas.length + outputGas.length;
        }

        @Override
        public FluidStack getFluidInTank(int tank) {
            if (tank < inputGas.length) {
                return inputGas[tank].getFluid();
            }
            int j = tank - inputGas.length;
            return j < outputGas.length ? outputGas[j].getFluid() : FluidStack.EMPTY;
        }

        @Override
        public int getTankCapacity(int tank) {
            if (tank < inputGas.length) {
                return inputGas[tank].getCapacity();
            }
            int j = tank - inputGas.length;
            return j < outputGas.length ? outputGas[j].getCapacity() : 0;
        }

        @Override
        public boolean isFluidValid(int tank, FluidStack stack) {
            if (tank < inputGas.length) {
                return acceptsGas(stack);
            }
            return false;   // 出气罐不接受外部注入
        }

        @Override
        public int fill(FluidStack resource, FluidAction action) {
            if (resource == null || resource.isEmpty() || !acceptsGas(resource)) {
                return 0;
            }
            int remaining = resource.getAmount();
            int filled = 0;
            for (FluidTank tank : inputGas) {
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

        /** 只从出气罐抽，绝不碰进气罐。 */
        private FluidStack drainOutputs(int maxDrain, FluidStack only, FluidAction action) {
            int remaining = maxDrain;
            FluidStack result = FluidStack.EMPTY;
            for (FluidTank tank : outputGas) {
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

    /**
     * <b>液体端口视图</b>（{@code machine_fluid_port}）：同一本账把
     * {@code inputFluid}（2 进液罐）+ {@code outputFluid}（2 出液罐）都列出来；
     * <b>fill 只进进液罐</b>（{@link #acceptsFluid} 过滤，拒气体 / 拒非原料），
     * <b>drain 只从出液罐抽</b>（绝不碰进液罐）。同一本账：直接持罐数组引用。
     */
    private final class FluidPortHandler implements IFluidHandler {

        @Override
        public int getTanks() {
            return inputFluid.length + (hasFluidOutPort() ? outputFluid.length : 0);
        }

        @Override
        public FluidStack getFluidInTank(int tank) {
            if (tank >= 0 && tank < inputFluid.length) {
                return inputFluid[tank].getFluid();
            }
            int j = tank - inputFluid.length;
            return hasFluidOutPort() && j >= 0 && j < outputFluid.length
                    ? outputFluid[j].getFluid() : FluidStack.EMPTY;
        }

        @Override
        public int getTankCapacity(int tank) {
            if (tank >= 0 && tank < inputFluid.length) {
                return inputFluid[tank].getCapacity();
            }
            int j = tank - inputFluid.length;
            return hasFluidOutPort() && j >= 0 && j < outputFluid.length
                    ? outputFluid[j].getCapacity() : 0;
        }

        @Override
        public boolean isFluidValid(int tank, FluidStack stack) {
            if (tank >= 0 && tank < inputFluid.length) {
                return acceptsFluid(stack);
            }
            return false;   // 出液罐不接受外部注入
        }

        @Override
        public int fill(FluidStack resource, FluidAction action) {
            if (resource == null || resource.isEmpty() || !acceptsFluid(resource)) {
                return 0;
            }
            int remaining = resource.getAmount();
            int filled = 0;
            for (FluidTank tank : inputFluid) {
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

        /** 只从出液罐抽，绝不碰进液罐；同 id 跨罐合并。 */
        private FluidStack drainOutputs(int maxDrain, FluidStack only, FluidAction action) {
            if (!hasFluidOutPort()) {
                return FluidStack.EMPTY;
            }
            int remaining = maxDrain;
            FluidStack result = FluidStack.EMPTY;
            for (FluidTank tank : outputFluid) {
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

    /**
     * <b>按角色窄化的液体端口视图</b>：FLUID_IN 只看进液罐（只能灌），
     * FLUID_OUT 只看出液罐（只能抽；无 FLUID_OUT 口的机器 0 罐）。
     */
    private final class FluidSideHandler implements IFluidHandler {
        private final boolean inputSide;

        FluidSideHandler(boolean inputSide) {
            this.inputSide = inputSide;
        }

        private FluidTank[] tanks() {
            if (this.inputSide) {
                return inputFluid;
            }
            return hasFluidOutPort() ? outputFluid : new FluidTank[0];
        }

        @Override
        public int getTanks() {
            return tanks().length;
        }

        @Override
        public FluidStack getFluidInTank(int tank) {
            FluidTank[] t = tanks();
            return tank >= 0 && tank < t.length ? t[tank].getFluid() : FluidStack.EMPTY;
        }

        @Override
        public int getTankCapacity(int tank) {
            FluidTank[] t = tanks();
            return tank >= 0 && tank < t.length ? t[tank].getCapacity() : 0;
        }

        @Override
        public boolean isFluidValid(int tank, FluidStack stack) {
            return this.inputSide && tank >= 0 && tank < inputFluid.length
                    && acceptsFluid(stack);
        }

        @Override
        public int fill(FluidStack resource, FluidAction action) {
            if (!this.inputSide || resource == null || resource.isEmpty()
                    || !acceptsFluid(resource)) {
                return 0;
            }
            int remaining = resource.getAmount();
            int filled = 0;
            for (FluidTank tank : inputFluid) {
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
            if (this.inputSide || resource == null || resource.isEmpty()) {
                return FluidStack.EMPTY;
            }
            return drainOutputs(resource.getAmount(), resource, action);
        }

        @Override
        public FluidStack drain(int maxDrain, FluidAction action) {
            if (this.inputSide || maxDrain <= 0) {
                return FluidStack.EMPTY;
            }
            return drainOutputs(maxDrain, null, action);
        }

        private FluidStack drainOutputs(int maxDrain, FluidStack only, FluidAction action) {
            if (!hasFluidOutPort()) {
                return FluidStack.EMPTY;
            }
            int remaining = maxDrain;
            FluidStack result = FluidStack.EMPTY;
            for (FluidTank tank : outputFluid) {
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

    // ── GasSource（兼容旧场景：出气罐可被收集室抽走）──────────────────────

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
     * <b>潜行扳手点中控台：排空进气罐</b>（气作废，与拆机口径一致 —— 只丢进气罐、
     * 不动出气罐 / 液体输入罐 / 已原子消耗的当前配方）。
     * <p>进气罐没有排口，灌错的气原本只能占着罐位直到配方匹配；此入口给玩家手动清掉。
     *
     * @return 是否确实排掉了至少一罐
     */
    public boolean drainInputGas() {
        if (this.level == null || this.level.isClientSide) {
            return false;
        }
        boolean drained = false;
        for (FluidTank tank : inputGas) {
            if (!tank.isEmpty()) {
                tank.setFluid(FluidStack.EMPTY);
                drained = true;
            }
        }
        if (drained) {
            this.inputDirty = true;
            setChanged();
            syncNow();
        }
        return drained;
    }

    /**
     * 拆控制器：输入 / 输出物品格掉出；气体罐作废；已原子消耗的当前配方输入不退；清空状态。
     */
    public void dropContents() {
        if (this.level == null || this.level.isClientSide) {
            return;
        }
        dropHandler(this.inputHandler);
        dropHandler(this.outputHandler);
        dropHandler(this.toolHandler);
        for (FluidTank tank : inputGas) {
            tank.setFluid(FluidStack.EMPTY);
        }
        for (FluidTank tank : outputGas) {
            tank.setFluid(FluidStack.EMPTY);
        }
        for (FluidTank tank : inputFluid) {
            tank.setFluid(FluidStack.EMPTY);
        }
        for (FluidTank tank : outputFluid) {
            tank.setFluid(FluidStack.EMPTY);
        }
        this.activeRecipeId = "";
        this.activeRecipe = null;
        this.cryoActive = false;
        this.cryoPlan = null;
        this.progress = 0;
        this.carriedGas = FluidStack.EMPTY;
        this.batchUsedWater = false;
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

    private void contentsChanged() {
        // 任何缓冲内容变化（外部端口灌入 / 内部扣除 / 产出）都触发下一次空闲扫描。
        this.inputDirty = true;
        this.clientDirty = true;
        setChanged();
        syncNow();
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

    private void setStatus(Status newStatus) {
        Status value = newStatus == null ? Status.IDLE : newStatus;
        if (this.status == value) {
            return;
        }
        this.status = value;
        this.clientDirty = true;
        setChanged();
        syncNow();
    }

    // ── 护目镜 / 状态文案 ─────────────────────────────────────────────────

    /** 纯状态文案（缺电 / 欠热 / 应力不足 / 输出满 / 未成型等）。 */
    public Component statusText() {
        return Component.translatable("tooltip.unit_operations.gas_machine.status."
                + this.status.name().toLowerCase(Locale.ROOT));
    }

    /** 结构 + 运行状态文案（护目镜 / 空手右键共用）。 */
    public Component statusComponent() {
        if (!this.structureValidated) {
            return Component.translatable(
                    "tooltip.unit_operations.gas_machine.status.pending");
        }
        if (!this.structureFormed) {
            return Component.translatable(
                    "tooltip.unit_operations.gas_machine.status.missing",
                    this.mismatch.length);
        }
        return statusText();
    }

    /**
     * 罐组护目镜读数：<b>每只有内容物的罐各自一行</b>（气名 + 存量 / 单罐容量），
     * 不漏第二种气（旧写法两罐求和却只显示第 0 罐气名）；全空 ⇒ 一行 {@code 0 / 单罐容量}。
     *
     * @param capacity 单只罐容量（mB）
     */
    private void addTankLine(List<Component> tooltip, String labelKey, FluidTank[] tanks,
                             int capacity) {
        boolean any = false;
        for (int i = 0; i < tanks.length; i++) {
            FluidStack fluid = tanks[i].getFluid();
            if (fluid.isEmpty()) {
                continue;
            }
            any = true;
            CreateLang.text(" ")
                    .add(Component.translatable(labelKey))
                    .text(" " + (i + 1) + ": ")
                    .add(CreateLang.fluidName(fluid))
                    .text(" ")
                    .add(CreateLang.number(fluid.getAmount()))
                    .text(" / ")
                    .add(CreateLang.number(capacity))
                    .add(CreateLang.translate("generic.unit.millibuckets"))
                    .forGoggles(tooltip, 1);
            ModFluids.addCompositionLines(tooltip, fluid);
        }
        if (!any) {
            LangBuilder line = CreateLang.text(" ")
                    .add(Component.translatable(labelKey))
                    .text(": ");
            line.add(CreateLang.number(0))
                    .text(" / ")
                    .add(CreateLang.number(capacity))
                    .add(CreateLang.translate("generic.unit.millibuckets"))
                    .forGoggles(tooltip, 1);
        }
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
                .add(Component.translatable("tooltip.unit_operations.gas_machine.title"))
                .forGoggles(tooltip);
        if (spec().uniqueRoleCell(MachineRole.FLUID_IN) >= 0) {
            addTankLine(tooltip, isMachining()
                    ? "tooltip.unit_operations.gas_machine.input_coolant"
                    : "tooltip.unit_operations.gas_machine.input_fluid",
                    inputFluid,
                    GasMachineBalance.FLUID_TANK_CAPACITY);
        }
        if (spec().uniqueRoleCell(MachineRole.FLUID_OUT) >= 0) {
            addTankLine(tooltip, "tooltip.unit_operations.gas_machine.output_fluid",
                    outputFluid,
                    GasMachineBalance.FLUID_OUT_TANK_CAPACITY);
        }
        addTankLine(tooltip, "tooltip.unit_operations.gas_machine.input_gas",
                inputGas,
                GasMachineBalance.GAS_TANK_CAPACITY);
        addTankLine(tooltip, "tooltip.unit_operations.gas_machine.output_gas",
                outputGas,
                GasMachineBalance.outputCapacityFor(machineId()));
        addItemLines(tooltip, "tooltip.unit_operations.gas_machine.input", inputPortView);
        addItemLines(tooltip, "tooltip.unit_operations.gas_machine.output", outputPortView);
        if (isMachining()) {
            ItemStack tool = this.toolHandler.getStackInSlot(0);
            if (acceptsTool(tool)) {
                CreateLang.text(" ")
                        .add(Component.translatable("tooltip.unit_operations.gas_machine.tool",
                                tool.getHoverName().getString(), toolUsesRemaining()))
                        .forGoggles(tooltip, 1);
            } else {
                CreateLang.text(" ")
                        .add(Component.translatable("tooltip.unit_operations.gas_machine.tool_missing"))
                        .forGoggles(tooltip, 1);
            }
        }
        if (this.activeRecipeId != null && !this.activeRecipeId.isEmpty()
                && this.processingTime > 0) {
            CreateLang.text(" ")
                    .add(Component.translatable("tooltip.unit_operations.gas_machine.progress",
                            this.progress, this.processingTime))
                    .forGoggles(tooltip, 1);
        }
        CreateLang.text(" ")
                .add(Component.translatable("tooltip.unit_operations.gas_machine.status",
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
        tag.put(KEY_TOOL, this.toolHandler.serializeNBT(registries));
        tag.putBoolean(KEY_WATER_BATCH, this.batchUsedWater);
        tag.putBoolean(KEY_MANUAL_RUN, this.manualRunEnabled);
        tag.putInt(KEY_SELECTED_GROUP, this.selectedGroup);
        writeTanks(tag, KEY_INPUT_GAS, this.inputGas, registries);
        writeTanks(tag, KEY_OUTPUT_GAS, this.outputGas, registries);
        writeTanks(tag, KEY_INPUT_FLUID, this.inputFluid, registries);
        writeTanks(tag, KEY_OUTPUT_FLUID, this.outputFluid, registries);
        tag.put(KEY_ENERGY, this.energy.serializeNBT(registries));
        tag.putInt(KEY_PROGRESS, this.progress);
        tag.putString(KEY_ACTIVE_RECIPE, this.activeRecipeId == null ? "" : this.activeRecipeId);
        tag.putInt(KEY_PROCESSING_TIME, this.processingTime);
        tag.putBoolean(KEY_FORMED, this.structureFormed);
        tag.putBoolean(KEY_VALIDATED, this.structureValidated);
        tag.putIntArray(KEY_MISMATCH, this.mismatch);
        tag.putString(KEY_STATUS, this.status.name());
        tag.putInt(KEY_SEP_TARGET, this.sepTarget);
        tag.putInt(KEY_SEP_DISCARD, this.sepDiscard & SeparationTargets.DISCARD_MAX);
        tag.putBoolean(KEY_CRYO_ACTIVE, this.cryoActive);
        if (this.cryoActive && this.cryoPlan != null && this.cryoPlan.ok()) {
            CompoundTag cp = new CompoundTag();
            cp.putInt("InputTank", this.cryoPlan.inputTank());
            cp.putInt("BatchAmount", this.cryoPlan.batchAmount());
            cp.putString("Target", this.cryoPlan.target());
            cp.putInt("TargetAmount", this.cryoPlan.targetAmount());
            cp.putInt("RemainderAmount", this.cryoPlan.remainderAmount());
            CompoundTag rc = new CompoundTag();
            for (Map.Entry<String, Integer> e : this.cryoPlan.remainderComp().entrySet()) {
                rc.putInt(e.getKey(), e.getValue());
            }
            cp.put("RemainderComp", rc);
            CompoundTag vt = new CompoundTag();
            for (Map.Entry<String, Integer> e : this.cryoPlan.vents().entrySet()) {
                vt.putInt(e.getKey(), e.getValue());
            }
            cp.put("Vents", vt);
            cp.putInt("VentTotal", this.cryoPlan.ventTotal());
            tag.put(KEY_CRYO_PLAN, cp);
        }
        tag.put(KEY_CARRIED_GAS, this.carriedGas.saveOptional(registries));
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
        if (tag.contains(KEY_TOOL)) {
            this.toolHandler.deserializeNBT(registries, tag.getCompound(KEY_TOOL));
        } else {
            this.toolHandler.deserializeNBT(registries, new CompoundTag());
        }
        this.batchUsedWater = tag.getBoolean(KEY_WATER_BATCH);
        this.manualRunEnabled = tag.contains(KEY_MANUAL_RUN)
                ? tag.getBoolean(KEY_MANUAL_RUN)
                : ManualRunControl.DEFAULT_ENABLED;
        this.selectedGroup = tag.getInt(KEY_SELECTED_GROUP);
        if (!EndgameMachineControl.isValidSelect(machineId(), this.selectedGroup)) {
            this.selectedGroup = -1;
        }
        readTanks(tag, KEY_INPUT_GAS, this.inputGas, registries);
        readTanks(tag, KEY_OUTPUT_GAS, this.outputGas, registries);
        readTanks(tag, KEY_INPUT_FLUID, this.inputFluid, registries);
        readTanks(tag, KEY_OUTPUT_FLUID, this.outputFluid, registries);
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
            this.processingTime = 100;
        }
        this.structureFormed = tag.getBoolean(KEY_FORMED);
        this.structureValidated = tag.getBoolean(KEY_VALIDATED);
        this.mismatch = tag.getIntArray(KEY_MISMATCH);
        if (tag.contains(KEY_STATUS)) {
            try {
                this.status = Status.valueOf(tag.getString(KEY_STATUS));
            } catch (IllegalArgumentException e) {
                this.status = Status.IDLE;
            }
        }
        this.sepTarget = SeparationTargets.clamp(tag.getInt(KEY_SEP_TARGET));
        this.sepDiscard = tag.getInt(KEY_SEP_DISCARD) & SeparationTargets.DISCARD_MAX;
        this.sepDiscard &= ~(1 << this.sepTarget);
        this.cryoActive = false;
        this.cryoPlan = null;
        if (tag.getBoolean(KEY_CRYO_ACTIVE) && tag.contains(KEY_CRYO_PLAN)) {
            CompoundTag cp = tag.getCompound(KEY_CRYO_PLAN);
            String cTarget = cp.getString("Target");
            int cTargetAmount = cp.getInt("TargetAmount");
            int cRemainder = cp.getInt("RemainderAmount");
            Map<String, Integer> cComp = readOrderedComp(cp.getCompound("RemainderComp"));
            Map<String, Integer> cVents = readOrderedComp(cp.getCompound("Vents"));
            List<GasAmount> cOut = new ArrayList<>(2);
            if (cTargetAmount > 0) {
                cOut.add(new GasAmount(cTarget, cTargetAmount, Map.of()));
            }
            if (cRemainder > 0) {
                cOut.add(new GasAmount(GasMachineBalance.MIXED_GAS_ID, cRemainder, cComp));
            }
            this.cryoPlan = new CryoFractionation.Plan(
                    CryoFractionation.Reject.NONE,
                    cp.getInt("InputTank"), cp.getInt("BatchAmount"), cTarget,
                    cTargetAmount, cRemainder, cComp, cVents,
                    cp.getInt("VentTotal"), cOut);
            this.cryoActive = this.cryoPlan.ok();
        }
        this.carriedGas = tag.contains(KEY_CARRIED_GAS)
                ? FluidStack.parseOptional(registries, tag.getCompound(KEY_CARRIED_GAS))
                : FluidStack.EMPTY;
        this.activeRecipe = null;
        this.validateQueued = true;
        this.inputDirty = true;
        this.clientDirty = true;
        this.recipeCache = List.of();
        this.machineRecipes = List.of();
        this.recipeVersion = null;
    }

    private static Map<String, Integer> readOrderedComp(CompoundTag tag) {
        if (tag == null || tag.isEmpty()) {
            return Map.of();
        }
        LinkedHashMap<String, Integer> out = new LinkedHashMap<>();
        for (String gas : SeparationTargets.ALL_GAS_IDS) {
            int v = tag.getInt(gas);
            if (v > 0) {
                out.put(gas, v);
            }
        }
        for (String key : tag.getAllKeys()) {
            if (!out.containsKey(key)) {
                int v = tag.getInt(key);
                if (v > 0) {
                    out.put(key, v);
                }
            }
        }
        return out;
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

    // ── ContainerData（GasMachineMenu 的数据槽）─────────────────────────────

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
            case DATA_IN_FLUID_AMOUNT -> this.inputFluid.length > 0
                    ? this.inputFluid[0].getFluidAmount() : 0;
            case DATA_IN_FLUID_ID -> this.inputFluid.length > 0
                    ? MachinePanelFluid.encode(this.inputFluid[0].getFluid()) : 0;
            case DATA_SEP_TARGET -> this.sepTarget;
            case DATA_SEP_DISCARD -> this.sepDiscard & SeparationTargets.DISCARD_MAX;
            case DATA_SEP_TANK -> cryoInputTank();
            case DATA_RPM -> Math.round(kineticSpeed());
            case DATA_TOOL_USES -> toolUsesRemaining();
            case DATA_MANUAL_RUN -> this.manualRunEnabled ? 1 : 0;
            default -> tankField(index);
        };
    }

    /** 2 槽一罐（量、流体编码）的罐组读数。 */
    private int tankField(int index) {
        if (index >= DATA_IN_GAS_BASE && index < DATA_IN_GAS_BASE + 4) {
            int k = index - DATA_IN_GAS_BASE;
            return tankValue(this.inputGas, k / 2, k % 2);
        }
        if (index >= DATA_OUT_GAS_BASE && index < DATA_OUT_GAS_BASE + 4) {
            int k = index - DATA_OUT_GAS_BASE;
            return tankValue(this.outputGas, k / 2, k % 2);
        }
        if (index == DATA_IN_FLUID_1_AMOUNT) {
            return tankValue(this.inputFluid, 1, 0);
        }
        if (index == DATA_IN_FLUID_1_ID) {
            return tankValue(this.inputFluid, 1, 1);
        }
        if (index >= DATA_OUT_FLUID_BASE && index < DATA_OUT_FLUID_BASE + 4) {
            int k = index - DATA_OUT_FLUID_BASE;
            return tankValue(this.outputFluid, k / 2, k % 2);
        }
        if (index >= DATA_COMP_BASE && index < DATA_COMP_BASE + 4 * COMP_STRIDE) {
            return compField(index);
        }
        return 0;
    }

    /** @return 当前目标选中的进气罐下标；无 mixed_gas ⇒ -1 */
    private int cryoInputTank() {
        if (!SeparationTargets.isSeparator(machineId())) {
            return -1;
        }
        return CryoFractionation.pickInputTank(gasStates(this.inputGas),
                SeparationTargets.targetGasId(SeparationTargets.clamp(this.sepTarget)));
    }

    /**
     * 4 只气体罐 × 18 对成分槽：(speciesIndex 注册序 << 10) | permille；
     * 每罐按 permille 降序（并列按注册序）写非零条目，其余 0。
     */
    private int compField(int index) {
        int rel = index - DATA_COMP_BASE;
        int tankIndex = rel / COMP_STRIDE;
        int k = rel % COMP_STRIDE;
        FluidTank tank = null;
        if (tankIndex < 2) {
            if (tankIndex < this.inputGas.length) {
                tank = this.inputGas[tankIndex];
            }
        } else if (tankIndex - 2 < this.outputGas.length) {
            tank = this.outputGas[tankIndex - 2];
        }
        if (tank == null) {
            return 0;
        }
        ModFluids.GasComposition comp = ModFluids.compositionOf(tank.getFluid());
        if (comp.isEmpty()) {
            return 0;
        }
        List<Map.Entry<ResourceLocation, Integer>> rows = new ArrayList<>();
        for (Map.Entry<ResourceLocation, Integer> e : comp.permille().entrySet()) {
            if (e.getValue() != null && e.getValue() > 0) {
                rows.add(e);
            }
        }
        rows.sort((a, b) -> {
            int c = Integer.compare(b.getValue(), a.getValue());
            if (c != 0) {
                return c;
            }
            return Integer.compare(GasSpeciesRegistry.indexOf(a.getKey().toString()),
                    GasSpeciesRegistry.indexOf(b.getKey().toString()));
        });
        if (k < 0 || k >= rows.size()) {
            return 0;
        }
        Map.Entry<ResourceLocation, Integer> pick = rows.get(k);
        int species = GasSpeciesRegistry.indexOf(pick.getKey().toString());
        if (species < 0) {
            return 0;
        }
        return (species << 10) | Math.min(1000, pick.getValue());
    }

    private static int tankValue(FluidTank[] tanks, int tank, int field) {
        if (tank < 0 || tank >= tanks.length) {
            return 0;
        }
        return field == 0 ? tanks[tank].getFluidAmount()
                : MachinePanelFluid.encode(tanks[tank].getFluid());
    }

    @Override
    public void set(int index, int value) {
        if (index >= 0 && index < DATA_COUNT) {
            this.syncedMirror[index] = value;
        }
    }
}

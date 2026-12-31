/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.rog.unit_operations.research.ResearchRecipes;
import com.rog.unit_operations.research.ResearchSavedData;
import com.rog.unit_operations.research.ResearchState;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

import com.rog.unit_operations.bootstrap.ModFabItems;
import com.rog.unit_operations.bootstrap.ModLithoItems;
import com.rog.unit_operations.bootstrap.ModProcessStations;
import com.rog.unit_operations.blockentity.MachineStressPortBlockEntity;
import com.rog.unit_operations.gas.network.GasPortRefresh;
import com.rog.unit_operations.multiblock.MachineRole;
import com.rog.unit_operations.multiblock.MachineSpec;
import com.rog.unit_operations.multiblock.MachineSpecs;
import com.rog.unit_operations.multiblock.MultiblockController;
import com.rog.unit_operations.recipe.ModRecipes;
import com.rog.unit_operations.recipe.ProcessStationRecipe;
import com.simibubi.create.api.equipment.goggles.IHaveGoggleInformation;
import com.simibubi.create.content.kinetics.base.KineticBlockEntity;
import com.simibubi.create.content.kinetics.belt.BeltBlock;
import com.simibubi.create.content.kinetics.belt.BeltBlockEntity;
import com.simibubi.create.content.kinetics.belt.behaviour.TransportedItemStackHandlerBehaviour;
import com.simibubi.create.content.kinetics.belt.behaviour.TransportedItemStackHandlerBehaviour.TransportedResult;
import com.simibubi.create.content.kinetics.belt.transport.TransportedItemStack;
import com.simibubi.create.content.logistics.depot.DepotBlock;
import com.simibubi.create.foundation.blockEntity.SmartBlockEntity;
import com.simibubi.create.foundation.blockEntity.behaviour.BlockEntityBehaviour;

import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.ItemTags;
import net.minecraft.world.Containers;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraft.world.item.crafting.RecipeHolder;
import net.minecraft.world.item.crafting.RecipeManager;
import net.minecraft.world.level.material.Fluid;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.neoforged.neoforge.energy.IEnergyStorage;
import net.neoforged.neoforge.fluids.FluidStack;
import net.neoforged.neoforge.fluids.capability.IFluidHandler;
import net.neoforged.neoforge.fluids.capability.templates.FluidTank;
import net.neoforged.neoforge.items.IItemHandler;
import net.neoforged.neoforge.items.ItemStackHandler;
import net.neoforged.neoforge.items.wrapper.CombinedInvWrapper;

/**
 * <b>通用单方块工位的方块实体</b> —— 19 个工位共用。
 *
 * <h2>🔴 状态机（配方驱动，取消旧的硬编码 mapTier）</h2>
 * <ol>
 *   <li><b>手动路径</b>：在输入格里找一条「第一个 ingredient 匹配」的叠作为
 *       {@code subject}，其余格作为其余 ingredients，拼成
 *       {@link ProcessStationRecipe.Input} 查配方；</li>
 *   <li><b>传送带路径</b>：把带上经过的那一叠当 {@code subject}，工位输入格作为其余
 *       ingredients（见 {@link #findBeltRecipe}）—— 与手动路径同一份 matches；</li>
 *   <li><b>供电</b>：单动力站只看轴或只看 FE；两台竖炉是 HYBRID，
 *       {@link StationKind#acceptsKinetic()} 与 {@link StationKind#acceptsEnergy()}
 *       两路都满足才推进（缺一即停）；</li>
 *   <li><b>完成</b>：扣掉<b>除 subject 以外</b>的 ingredients（手动路径连 subject 一起扣）、
 *       排流体、EBEAM 扣芯片耐久，按 {@code chance} 掷骰后放主产物 / 失败产物。</li>
 * </ol>
 *
 * <h2>🔴 为什么进度要 sendData() 而不能只靠 ContainerData</h2>
 * {@code ContainerData} 只发给<b>开着界面的人</b>；BER（{@code StationShaftRenderer}）
 * 读的是<b>客户端那一份 BE</b>，它收不到菜单数据槽。⇒ 进度变化时本类必须自己
 * 走 {@link #sendData()}（Create 的 SyncedBlockEntity 通道）节流广播，
 * 否则动画会永远停在 0。{@code Running} 也是同一条通道。
 *
 * <h2>🔴 EBEAM 档位 —— 「芯片解锁到下一档」</h2>
 * <ul>
 *   <li>可写最高档 = {@link #maxWritableTier()}：空槽 → 10μm；芯片本档 + 1（夹到 1μm）；</li>
 *   <li>解锁表：空 → 10；10μm → 10/6；6μm → 10/6/3；3μm / 1μm → 全部；</li>
 *   <li>{@code selectedTier = -1}（默认）= 取 {@link #maxWritableTier()}；</li>
 *   <li>GUI 可设 0..3；若选的比可写档高，{@link #effectiveSelectedTier()} 夹到可写档。</li>
 * </ul>
 * <p>🔴 <b>为什么是「+1」而不是「芯片本档」</b>：设计稿原表要求「6μm 芯片产
 * 6μm 掩模版」，但 6μm 芯片又必须先用 6μm 掩模版曝光 —— 按本档夹会让玩家
 * 永远卡在 10μm，6/3/1μm 结构上不可达。+1 解锁才让 Bootstrap 闭环成立
 * （见 {@link LithographyProcess#writableTierCap(int)}）。
 */
public class ProcessStationBlockEntity extends KineticBlockEntity
        implements IHaveGoggleInformation, ContainerData,
        com.rog.unit_operations.multiblock.MultiblockController, ManualRunnable {

    // ── 存档键 ────────────────────────────────────────────────────────────
    private static final String KEY_INPUT = "Input";
    private static final String KEY_OUTPUT = "Output";
    private static final String KEY_TANK = "Tank";
    private static final String KEY_ENERGY = "Energy";
    private static final String KEY_PROGRESS = "Progress";
    private static final String KEY_POWERED = "Powered";
    private static final String KEY_RUNNING = "Running";
    /** 手动运行开关（2026-12-30；默认待机，见 {@link ManualRunControl}）。 */
    private static final String KEY_MANUAL_RUN = ManualRunControl.NBT_KEY;
    private static final String KEY_CHIP = "Chip";
    /** 输出满时锁定的首次结算产物（避免每 tick 重掷成功/失败）。null = 未掷骰。 */
    private static final String KEY_PENDING_RESULTS = "PendingResults";
    private static final String KEY_SELECTED_TIER = "SelectedTier";
    /** 结构成型态（19 个工位都走 MachineSpec 结构检测；结构门见 {@link StructureGate}）。 */
    private static final String KEY_STRUCTURE_FORMED = "StructureFormed";
    /** 载入后是否已得到一次「结论性」结构判定。 */
    private static final String KEY_STRUCTURE_VALIDATED = "StructureValidated";
    /** 未成型时对不上的格子号（同步给客户端护目镜）。 */
    private static final String KEY_STRUCTURE_MISMATCH = "StructureMismatch";
    // ── 两台竖炉（2026-11-22 物理化重做）──────────────────────────────────
    /** 区域炉：熔区环位置 0..1。 */
    private static final String KEY_RING_POS = "RingPos";
    /** 区域炉：环方向 +1 / -1。 */
    private static final String KEY_RING_DIR = "RingDir";
    /** 区域炉：已完成道次。 */
    private static final String KEY_PASSES = "Passes";
    /** 区域炉：纯度 0..1。 */
    private static final String KEY_PURITY = "Purity";
    /** 区域炉：是否已到位、等玩家切端。 */
    private static final String KEY_ZONE_READY = "ZoneReady";
    /** 直拉炉：剩余熔体格数。 */
    private static final String KEY_MELT_UNITS = "MeltUnits";
    /** 直拉炉：晶体长度 0..100。 */
    private static final String KEY_CRYSTAL_LENGTH = "CrystalLength";
    /** 直拉炉：品质 0..1。 */
    private static final String KEY_CRYSTAL_QUALITY = "CrystalQuality";
    /** 直拉炉：籽晶是否已在机内。 */
    private static final String KEY_SEED_LOADED = "SeedLoaded";
    /** 直拉炉：晶棒是否已可收获。 */
    private static final String KEY_BOULE_READY = "BouleReady";
    /** 直拉炉：拉伸长度的亚整数余量。 */
    private static final String KEY_PULL_CARRY = "PullCarry";
    /** 维护等级（0..5；越用越高，需要清渣 / 换坩埚）。 */
    private static final String KEY_MAINTENANCE = "Maintenance";
    /** 两台竖炉：本 tick 轴门是否满足（护目镜 / GUI 双门读数；随客户端同步）。 */
    private static final String KEY_FURNACE_KINETIC_OK = "FurnaceKineticOk";
    /** 两台竖炉：本 tick FE 门是否满足。 */
    private static final String KEY_FURNACE_ENERGY_OK = "FurnaceEnergyOk";

    /** 护目镜 / 菜单数据的推送间隔（刻）：0.5 秒。 */
    private static final int SYNC_INTERVAL = 10;

    /** 进度 push 的节流间隔（刻）：0.25 秒 —— BER 动画要跟手，比护目镜更密。 */
    private static final int PROGRESS_SYNC_INTERVAL = 5;

    // ── 数据槽（ProcessStationMenu 读；顺序是协议的一部分）────────────────
    /** 已跑刻数。 */
    public static final int DATA_PROGRESS = 0;
    /** 本配方总刻数。 */
    public static final int DATA_REQUIRED = 1;
    /** 蓄电 FE。 */
    public static final int DATA_ENERGY = 2;
    /** 罐内 mB。 */
    public static final int DATA_TANK = 3;
    /** 玩家选中的档位（-1 = 自动取芯片最高档）。 */
    public static final int DATA_SELECTED_TIER = 4;
    /** 当前可写最高档（{@link #maxWritableTier()}；空槽 = 0）—— GUI 的 unlocked 用它。 */
    public static final int DATA_CHIP_TIER = 5;
    /** 位标志：bit0 = running，bit1 = powered。 */
    public static final int DATA_FLAGS = 6;
    /** 控制台指针 0..100（两台竖炉；其它站恒 0）。 */
    public static final int DATA_CONTROL = 7;
    /** 质量 0..1000（BE 存 0..1，数据槽放大 1000）。 */
    public static final int DATA_QUALITY = 8;
    /** 维护等级 0..5。 */
    public static final int DATA_MAINTENANCE = 9;
    /** 0 = 自动，1 = 手动。 */
    public static final int DATA_MODE = 10;
    /** 绿区下沿（由 BE 算好；屏幕不另抄公式）。 */
    public static final int DATA_BAND_MIN = 11;
    /** 绿区上沿。 */
    public static final int DATA_BAND_MAX = 12;
    /** 结构状态：0 = 待核对，1 = 已成型，2 = 未成型（非结构站恒 1）。 */
    public static final int DATA_STRUCTURE = 13;
    /** 未成型时对不上的格子数（非结构站恒 0）。 */
    public static final int DATA_STRUCTURE_MISMATCH = 14;
    /** 手动运行开关：1 = 已开始 / 可推进；0 = 已停止 / 默认待机（2026-12-30）。 */
    public static final int DATA_MANUAL_RUN = 15;
    /** 数据槽总数。 */
    public static final int DATA_COUNT = 16;

    /** {@link #DATA_STRUCTURE}：载入后还没得到结论。 */
    public static final int STRUCTURE_PENDING = 0;
    /** {@link #DATA_STRUCTURE}：已成型（非结构站也报这一个）。 */
    public static final int STRUCTURE_FORMED = 1;
    /** {@link #DATA_STRUCTURE}：未成型 / 缺件。 */
    public static final int STRUCTURE_MISSING = 2;

    /** {@link #DATA_FLAGS} 的 bit0。 */
    public static final int FLAG_RUNNING = 1;
    /** {@link #DATA_FLAGS} 的 bit1。 */
    public static final int FLAG_POWERED = 2;

    /** 输入格（6 格）。 */
    private final ItemStackHandler input = new ItemStackHandler(StationBalance.INPUT_SLOTS) {
        @Override
        protected void onContentsChanged(int slot) {
            setChanged();
        }
    };

    /** 输出格（2 格，只出不进）。 */
    private final ItemStackHandler output = new ItemStackHandler(StationBalance.OUTPUT_SLOTS) {
        @Override
        protected void onContentsChanged(int slot) {
            setChanged();
        }

        @Override
        public boolean isItemValid(int slot, ItemStack stack) {
            return false;   // 只出不进：漏斗 / 机械臂不能往产物格里塞东西
        }
    };

    /**
     * <b>芯片插槽</b>（只有电子束直写工位用）。
     * <p>插槽里的芯片档位决定可用制程；每产出一块掩模版扣
     * {@link LithographyBalance#CHIP_DURABILITY_PER_RETICLE} 点耐久。
     */
    private final ItemStackHandler chip = new ItemStackHandler(1) {
        @Override
        protected void onContentsChanged(int slot) {
            setChanged();
        }

        @Override
        public boolean isItemValid(int slot, ItemStack stack) {
            return ModLithoItems.isChip(stack);
        }
    };

    /** 输入流体罐（显影液 / 氯气 / 氧气 / 水；不用流的站恒空）。 */
    private final FluidTank tank = new FluidTank(StationBalance.TANK_CAPACITY) {
        @Override
        protected void onContentsChanged() {
            setChanged();
        }
    };

    // ── 标准端口视图（2026-12-29 GAP-1）────────────────────────────────────
    //   工位只消耗配方原料（不产出流体 / 气体）⇒ FLUID_IN 与 GAS 口都只能是
    //   「只进不出 + 只收本站配方需要的流体」的视图；裸 tank 不再直接对外。

    /** 流体 / 气体端口视图（只进不出，按本站配方过滤；同一本账 = {@link #tank}）。 */
    private final IFluidHandler fluidInPort = new FluidInputPortView();

    /** 本站配方需要的流体过滤缓存版本（RecipeManager.getRecipes() 视图对象；/reload 换新）。 */
    private Object fluidFilterVersion;

    /** 本站某条配方作为 fluid 原料需要的流体集合（液体 / 气体共用唯一 tank）。 */
    private Set<Fluid> acceptedStationFluids = Set.of();

    /** 蓄电罐（FE 站用）。 */
    private final MachineEnergyStorage energy =
            new MachineEnergyStorage(StationBalance.ENERGY_CAPACITY, StationBalance.MAX_RECEIVE);

    /** 物品能力（输入 + 输出；<b>不含</b>芯片槽）—— 非 EBEAM 站的自动化只能看到这些。 */
    private final CombinedInvWrapper ioItems = new CombinedInvWrapper(input, output);

    /** 物品能力（输入 + 输出 + 芯片槽；输出格自己拒收、芯片槽只收芯片）。 */
    private final CombinedInvWrapper items = new CombinedInvWrapper(input, output, chip);

    /** 通用物品输入口的视图：只插入、不可抽取（全部输入格）。 */
    private final IItemHandler inputPortView = new PortView(input, true);

    /** 通用物品输出口的视图：只抽取、不可插入（全部输出格）。 */
    private final IItemHandler outputPortView = new PortView(output, false);

    /** 已跑刻数。 */
    private int progress;

    /** 当前配方的总刻数（进度分母）。 */
    private int requiredTicks;

    /** 手动路径命中的配方 + subject 所在的输入格（运行期缓存，不入档）。 */
    private ManualMatch manualMatch;

    /**
     * 输出满时锁定的首次结算产物清单（null = 尚未掷骰）。
     * <p>与化学池 {@code pendingOutputs} 同口径：进度跑满后只掷一次骰并缓存，
     * 输出腾出空间再结算；输入此时尚未扣除，拆机只掉输入、不额外掉 pending。
     */
    private List<ItemStack> pendingResults;

    /** 配方重查倒计时（查不中时每秒查一次，不每 tick 扫配方表）。 */
    private int recipeRecheck;

    /**
     * 传送带 / 置物台路径的配方缓存（瞬态，不入档）。
     * <p>🔴 2026-12-28：此前 {@link #processBeltItem} / {@link #processDepotItem} 每 tick
     * 对带上每件物品调 {@code ResearchRecipes.find} ⇒ 遍历全部 process_station 配方并排序。
     * 这里用「输入签名」做失效键：输入物品（含组件与数量）/ subject / 流体 / 芯片档位 /
     * 研究进度 / {@link RecipeManager} 实例（/reload 换代）任一变化才重新查表；
     * 命中与「查不中」都缓存，无动力 HOLD 住的物品不会每 tick 重扫。
     */
    private BeltRecipeCache beltRecipeCache;

    /** 传送带 / 置物台配方缓存的失效键（全字段参与等值；recipe 可为 null = 无配方）。 */
    private static final class BeltRecipeCache {
        final RecipeManager recipeManager;
        final ResearchState researchState;
        final Set<String> doneSnapshot;
        final StationKind kind;
        final int chipTier;
        final int selectedTier;
        final Fluid fluid;
        /** 纳管后的流体量键（空 ⇒ 0；否则 min(amount, fluidMbOf(kind) 或 1)）——
         *  罐里液量每 tick 小幅变化不再让缓存失效。 */
        final int fluidKeyAmount;
        final ItemStack[] inputs;
        final ItemStack subject;
        final ProcessStationRecipe recipe;

        BeltRecipeCache(RecipeManager recipeManager, ResearchState researchState,
                        Set<String> doneSnapshot, StationKind kind, int chipTier,
                        int selectedTier, Fluid fluid, int fluidKeyAmount,
                        ItemStack[] inputs, ItemStack subject, ProcessStationRecipe recipe) {
            this.recipeManager = recipeManager;
            this.researchState = researchState;
            this.doneSnapshot = doneSnapshot;
            this.kind = kind;
            this.chipTier = chipTier;
            this.selectedTier = selectedTier;
            this.fluid = fluid;
            this.fluidKeyAmount = fluidKeyAmount;
            this.inputs = inputs;
            this.subject = subject;
            this.recipe = recipe;
        }
    }

    /**
     * 手动路径的 {@code Input} 快照缓存：输入格 / subjectSlot / 流体 / 档位不变时
     * 直接复用上次构造的 {@link ProcessStationRecipe.Input}（不再每 tick 建列表）。
     */
    private ManualInputCache manualInputCache;

    private static final class ManualInputCache {
        final StationKind kind;
        final int subjectSlot;
        final int chipTier;
        final int selectedTier;
        final Fluid fluid;
        final int fluidKeyAmount;
        final ItemStack[] slots;
        final ProcessStationRecipe.Input input;

        ManualInputCache(StationKind kind, int subjectSlot, int chipTier, int selectedTier,
                         Fluid fluid, int fluidKeyAmount, ItemStack[] slots,
                         ProcessStationRecipe.Input input) {
            this.kind = kind;
            this.subjectSlot = subjectSlot;
            this.chipTier = chipTier;
            this.selectedTier = selectedTier;
            this.fluid = fluid;
            this.fluidKeyAmount = fluidKeyAmount;
            this.slots = slots;
            this.input = input;
        }
    }

    /**
     * 手动路径查配方缓存（含 miss）：输入格 / 流体 / 档位 / 研究进度 / 配方表版本不变时
     * 复用上次结果，不再每 20 tick 对每个非空输入槽扫全部 process_station 配方。
     */
    private ManualRecipeCache manualRecipeCache;

    private static final class ManualRecipeCache {
        final RecipeManager recipeManager;
        final ResearchState researchState;
        final Set<String> doneSnapshot;
        final StationKind kind;
        final int chipTier;
        final int selectedTier;
        final Fluid fluid;
        final int fluidKeyAmount;
        final ItemStack[] slots;
        final ManualMatch match;

        ManualRecipeCache(RecipeManager recipeManager, ResearchState researchState,
                          Set<String> doneSnapshot, StationKind kind, int chipTier,
                          int selectedTier, Fluid fluid, int fluidKeyAmount,
                          ItemStack[] slots, ManualMatch match) {
            this.recipeManager = recipeManager;
            this.researchState = researchState;
            this.doneSnapshot = doneSnapshot;
            this.kind = kind;
            this.chipTier = chipTier;
            this.selectedTier = selectedTier;
            this.fluid = fluid;
            this.fluidKeyAmount = fluidKeyAmount;
            this.slots = slots;
            this.match = match;
        }
    }

    /** 这一 tick 是否有动力（护目镜读数 / 方块灯用）。 */
    private boolean powered;

    /** 加工动画状态（BER 读；传送带/手动两条路共用）。 */
    private boolean running;

    /** 手动运行开关（2026-12-30；默认 {@link ManualRunControl#DEFAULT_ENABLED} = false 待机）。 */
    private boolean manualRunEnabled = ManualRunControl.DEFAULT_ENABLED;

    /** 传送带/置物台正在 HOLD 一件物品（瞬态，不入档）。 */
    private boolean beltActive;

    /** 传送带路径这一 tick 正占着动画镜像（用于把「传送带」与「置物台」两条路分开清）。 */
    private boolean beltPathActive;

    /** {@link #tickDepot()} 本 tick 是否真的回调到了 {@link #processDepotItem}。 */
    private boolean depotCallbackRan;

    /**
     * 传送带路径的进度镜像（瞬态，不入档）。
     * <p>🔴 传送带的推进在 {@link #processBeltItem} 里，<b>不</b>经过手动路径的
     * {@link #progress} ⇒ GUI 数据槽与 BER 会一直读到 0。完成 / PASS 时清零。
     */
    private int beltProgress;

    /** 传送带路径的进度分母（{@link StationBalance#ticksOf}；PASS 时清零）。 */
    private int beltRequired;

    /** 玩家选中的 EBEAM 档位（-1 = 取芯片最高档）。 */
    private int selectedTier = -1;

    /** 护目镜推送节流倒计时。 */
    private int syncCooldown;

    /** 进度推送节流倒计时。 */
    private int progressSyncCooldown;

    /** 上一次进度推送时的值（避免每 5 刻无变化也发包）。 */
    private int lastSentProgress = -1;

    /** 客户端数据槽镜像（ContainerData.set 只写这里）。 */
    private final int[] syncedMirror = new int[DATA_COUNT];

    // ── 结构检测（两台竖炉；其它 17 站不用）────────────────────────────────
    //   🔴 事件驱动：只在 validateQueued 为真时跑一次 45/54 次 getBlockState，
    //      绝不每 tick 扫（照 LithographyControllerBlockEntity 的纪律）。
    //   控制器仍是 ProcessStationBlock + 本 BE（共享类型），不新起 BE、不加 FORMED 属性。

    /** 结构是否成型（缓存；进 NBT / 客户端同步）。 */
    private boolean structureFormed;

    /** 载入后是否已得到一次「结论性」判定；{@code false} ⇒ 暂停加工。 */
    private boolean structureValidated;

    /** 有没有排着一次待核对的验证（合并同一 tick 里的多次通知）。 */
    private boolean validateQueued = true;

    /** 结构兜底重验倒计时（爆炸 / 活塞 / 其它模组改方块收不到事件时用）。 */
    private int structureWatchdog;

    /** 未成型时对不上的格子号（护目镜读的是客户端那份 BE）。 */
    private int[] structureMismatch = new int[0];

    // ── 两台竖炉的物理状态（只有两台竖炉用）───────────────────────────────
    //   施工图 §4.1：旧控制台字段（controlValue / controlDrift / manualMode /
    //   furnaceInBand）已删除；这里只保留「环 / 棒 / 熔体 / 维护」。

    /** 区域炉：熔区环位置 0..1。 */
    private float ringPos;

    /** 区域炉：环方向 +1 / -1。 */
    private int ringDir = 1;

    /** 区域炉：已完成道次 0..{@link StationBalance#ZONE_PASSES}。 */
    private int passes;

    /** 区域炉：纯度 0..1。 */
    private double purity;

    /** 区域炉：是否已走满道次、停在底部等切端。 */
    private boolean zoneReady;

    /** 直拉炉：剩余熔体格数。 */
    private int meltUnits;

    /** 直拉炉：晶体长度 0..{@link StationBalance#CRYSTAL_TARGET_LENGTH}。 */
    private int crystalLength;

    /** 直拉炉：品质 0..1。 */
    private double crystalQuality;

    /** 直拉炉：籽晶是否已在机内（生长开始后消耗）。 */
    private boolean seedLoaded;

    /** 直拉炉：晶棒是否已可收获。 */
    private boolean bouleReady;

    /** 直拉炉：拉伸长度的亚整数余量（不入存档也能自洽，但写进去更稳）。 */
    private double pullCarry;

    /** 维护等级 0..5（区域炉每道次 +1 / 直拉炉每收获一根 +1）。 */
    private int maintenance;

    /** 本 tick 两台炉的运动件是否真的在动（BER 动画 / 粒子用；不入档）。 */
    private boolean furnaceMoving;

    /** 本 tick 应力门：该站吃应力（{@link StationBalance#STRESS_SU}）→ 未过载且 |转速| ≥ {@link StationBalance#MIN_SPIN_RPM}（1 RPM 的转动事实门槛）。 */
    private boolean furnaceKineticOk;

    /** 本 tick FE 门：蓄电够付 {@link StationBalance#FURNACE_FE_PER_TICK}。 */
    private boolean furnaceEnergyOk;

    /** {@link #tickBelt()} 本 tick 是否真的回调到了 {@link #processBeltItem}。 */
    private boolean beltCallbackRan;

    /** 手动路径的命中结果。 */
    private record ManualMatch(ProcessStationRecipe recipe, int subjectSlot) {
    }

    public ProcessStationBlockEntity(BlockPos pos, BlockState state) {
        this(ModProcessStations.BE.get(), pos, state);
    }

    public ProcessStationBlockEntity(BlockEntityType<?> type, BlockPos pos, BlockState state) {
        super(type, pos, state);
    }

    // ── 传送带 / 置物台上的处理（序列合成的玩法形态）────────────────────

    /**
     * <b>传送带扫描（2026-11-22 重做）</b> —— 不再使用 Create 的
     * {@code BeltProcessingBehaviour}。
     *
     * <h2>🔴 为什么不能再挂 Create 的行为</h2>
     * Create 6.0.10 的 {@code BeltInventory.getBeltProcessingAtSegment} 只问
     * <b>带子正上方 2 格</b>的行为（Create 自己的压床 ponder 就是 belt y=1 /
     * press y=3）。本模组的工位按「贴上方 1 格」建模，行为挂在 1 格处
     * ⇒ Create 永远不会来问，传送带整条静默 PASS。
     *
     * <p>改为本 BE 自己扫<b>正下方 1 格 / 2 格</b>的 {@link BeltBlockEntity}，
     * 用它的 {@link TransportedItemStackHandlerBehaviour#handleProcessingOnAllItems}
     * 处理<b>本段</b>上的物品（该方法只回调 {@code beltPosition} 在本段 ±0.5 内的物品，
     * 不会误伤同一条带子的其它段）。用户 2026-11-22 的口径是
     * 「隔一格或贴在上面，由功能决定」⇒ 两种高度都支持。
     *
     * <h2>🔴 锁定协议</h2>
     * Create 的 HOLD 靠 {@code item.locked = true}；它的带子 tick 在「locked 且
     * 正上方 2 格没有 BeltProcessingBehaviour」时会解锁。本工位每 tick 重新锁上，
     * 所以物品最多只会在第一次锁定前挪一拍；加工完成 / 不能加工时显式解锁放行。
     */
    private void tickBelt() {
        if (this.level == null || this.level.isClientSide) {
            return;
        }
        StationKind kind = stationKind();
        // 两台竖炉是「整机 + 机身交互」的特殊机器，不走传送带/置物台。
        if (kind == null || isFurnaceKind(kind)) {
            clearBeltProgress();
            return;
        }
        BeltBlockEntity belt = beltBelow(1);
        if (belt == null) {
            belt = beltBelow(2);
        }
        if (belt == null) {
            clearBeltProgress();
            return;
        }
        TransportedItemStackHandlerBehaviour handler =
                belt.getBehaviour(TransportedItemStackHandlerBehaviour.TYPE);
        if (handler == null) {
            clearBeltProgress();
            return;
        }
        this.beltCallbackRan = false;
        handler.handleProcessingOnAllItems(this::processBeltItem);
        // 本段上没有物品 / 物品被拿走 ⇒ 本 tick 没有回调 ⇒ 归零动画。
        if (!this.beltCallbackRan) {
            clearBeltProgress();
        }
    }

    /** 正下方 {@code dy} 格是不是传送带；是则返回它的 BE（不是返回 {@code null}）。 */
    private BeltBlockEntity beltBelow(int dy) {
        BlockPos pos = this.worldPosition.below(dy);
        if (this.level != null
                && this.level.getBlockState(pos).getBlock() instanceof BeltBlock
                && this.level.getBlockEntity(pos) instanceof BeltBlockEntity belt) {
            return belt;
        }
        return null;
    }

    /**
     * <b>带上单件物品的一次处理</b>（{@link #tickBelt()} 的回调）。
     *
     * <p>与 {@link #processDepotItem} 同口径：配方 / 流体 / 动力 / 进度共用
     * {@link #findBeltRecipe} / {@link #beltResources} / {@link #beltPowered} /
     * {@link BeltBatch} / {@code beltProgress}，只是「谁把物品递过来」不同。
     *
     * <ul>
     *   <li>没有配方 / 缺流体 ⇒ 解锁放行（物品继续走）；</li>
     *   <li>有配方但缺动力 ⇒ <b>锁住等待</b>（接上轴 / 电就继续，与 Create 压床同感）；</li>
     *   <li>进度未满 ⇒ 锁在本段中心，{@code processingTime++}；</li>
     *   <li>完成且 {@code count > 1} ⇒ 留余数接着跑；否则换产物 / 移除。</li>
     * </ul>
     */
    private TransportedResult processBeltItem(TransportedItemStack item) {
        this.beltCallbackRan = true;
        StationKind kind = stationKind();
        if (kind == null || item.stack.isEmpty()) {
            item.locked = false;
            clearBeltProgress();
            return TransportedResult.doNothing();
        }
        if (!StructureGate.canProcess(requiresStructure(), this.structureFormed, this.structureValidated)) {
            if (item.processingTime > 0) {
                // 🔴 停机保留进度：已开工的物品遇结构未成型 ⇒ 锁住冻结（不清零、不放行），
                //    结构补回后从原进度续跑。
                return freezeBeltItem(item, StationBalance.ticksOf(kind));
            }
            item.locked = false;
            item.processingTime = 0;
            clearBeltProgress();
            return TransportedResult.doNothing();
        }
        ProcessStationRecipe recipe = findBeltRecipe(kind, item.stack);
        if (recipe == null || !beltResources(recipe)) {
            if (item.processingTime > 0) {
                // 🔴 停机保留进度：已开工但缺配方 / 缺流体 ⇒ 锁住冻结，条件恢复后续跑。
                return freezeBeltItem(item, StationBalance.ticksOf(kind));
            }
            item.locked = false;
            item.processingTime = 0;
            clearBeltProgress();
            return TransportedResult.doNothing();
        }

        int need = StationBalance.ticksOf(kind);
        this.beltRequired = need;
        // 🔴 有配方但没动力：锁住等，别让物品白走过去（与 Create 压床同感）。
        if (!beltPowered(kind)) {
            item.locked = true;
            this.beltPathActive = true;
            this.beltActive = true;
            syncProgressIfDue();
            return TransportedResult.doNothing();
        }

        if (item.processingTime < need) {
            item.processingTime++;
            item.locked = true;
            // 钉在本段中心（Create 的 HOLD 同口径）；避免带子把物品推出加工位。
            item.beltPosition = (float) Math.floor(item.beltPosition) + 0.5F;
            this.beltPathActive = true;
            this.beltActive = true;
            this.beltProgress = item.processingTime + 1;
            syncProgressIfDue();
            // FE 站每 tick 付款；应力站不烧电。
            if (StationBalance.chargeEnergy(kind, false, true)) {
                this.energy.consume(StationBalance.FE_PER_TICK);
            }
            return TransportedResult.doNothing();
        }

        // 完成：一次配方只加工 1 件；整叠余数留在带上，下一 tick 继续。
        int count = item.stack.getCount();
        boolean batch = BeltBatch.needsSplit(count);
        ItemStack subject = batch
                ? item.stack.copyWithCount(BeltBatch.processedCount(count))
                : item.stack;

        ProcessStationRecipe.Input in = beltInput(kind, subject);
        List<ItemStack> results = completionResults(kind, recipe, in);
        consumeBeltResources(recipe);

        List<TransportedItemStack> outs = new ArrayList<>(results.size());
        for (ItemStack result : results) {
            TransportedItemStack out = item.copy();
            out.stack = result;
            out.processingTime = 0;
            outs.add(out);
        }

        item.locked = false;
        if (batch) {
            TransportedItemStack held = item.copy();
            held.stack = item.stack.copyWithCount(BeltBatch.remainderCount(count));
            held.processingTime = 0;
            held.locked = true;   // 余数下一 tick 继续被本段 HOLD
            this.beltPathActive = true;
            this.beltActive = true;
            this.beltProgress = 0;
            syncProgressIfDue();
            return TransportedResult.convertToAndLeaveHeld(outs, held);
        }

        clearBeltProgress();
        if (results.isEmpty()) {
            // 失败且没有 fail_result：这一件被吃掉，什么都不留。
            return TransportedResult.removeItem();
        }
        return TransportedResult.convertTo(outs);
    }

    /**
     * <b>传送带路径的配方查询</b>：把带上那一叠当 subject，工位输入格当其余 ingredients。
     *
     * @param kind    工位种类
     * @param subject 传送带 / 置物台上的那一叠
     * @return 命中的配方；没有返回 {@code null}
     */
    private ProcessStationRecipe findBeltRecipe(StationKind kind, ItemStack subject) {
        if (subject.isEmpty() || this.level == null) {
            return null;
        }
        // 🔴 结构门：未成型 / 尚未得出结论 ⇒ 当作「没有配方」⇒ 传送带 PASS、置物台 doNothing。
        //    不扣料、不扣电；允许预装料与先接电（设计稿 §5.2）。
        if (!StructureGate.canProcess(requiresStructure(), this.structureFormed, this.structureValidated)) {
            return null;
        }
        // 🔴 科研门禁（ResearchGate）：未解锁的配方视作不存在（BE 退回待机，不扣料不扣电）。
        return findBeltRecipeCached(kind, subject);
    }

    /**
     * 带输入签名缓存的配方查询（每 tick 只在键不变时直接复用上次结果）。
     * <p>失效条件（任一变化才重新走 {@link ResearchRecipes#find}）：
     * 工位种类、输入格 6 格的物品/组件/数量、subject、流体种类与量、芯片档位与生效档位、
     * 研究存档对象与已完成节点集合、{@code RecipeManager} 实例（{@code /reload} 重建）。
     * 键不变时包含「上次查不中」也复用（无动力 HOLD 的物品不再每 tick 扫全表）。
     */
    private ProcessStationRecipe findBeltRecipeCached(StationKind kind, ItemStack subject) {
        RecipeManager manager = this.level.getRecipeManager();
        ResearchState researchState = this.level instanceof ServerLevel server
                ? ResearchSavedData.get(server).state() : null;
        int chipTier = chipTier();
        int selectedTier = effectiveSelectedTier();
        FluidStack tankFluid = this.tank.getFluid();
        int fluidKey = fluidKeyAmount(kind, tankFluid);
        BeltRecipeCache cache = this.beltRecipeCache;
        if (cache != null
                && cache.recipeManager == manager
                && cache.researchState == researchState
                && (researchState == null || cache.doneSnapshot.equals(researchState.done()))
                && cache.kind == kind
                && cache.chipTier == chipTier
                && cache.selectedTier == selectedTier
                && cache.fluid == tankFluid.getFluid()
                && cache.fluidKeyAmount == fluidKey
                && ItemStack.matches(cache.subject, subject)
                && sameCachedInputs(cache.inputs)) {
            return cache.recipe;
        }
        ProcessStationRecipe.Input in = beltInput(kind, subject);
        ProcessStationRecipe recipe = ResearchRecipes.find(this.level,
                        ModRecipes.PROCESS_STATION.get(), in)
                .map(RecipeHolder::value)
                .orElse(null);
        int slots = this.input.getSlots();
        ItemStack[] inputCopies = new ItemStack[slots];
        for (int i = 0; i < slots; i++) {
            inputCopies[i] = this.input.getStackInSlot(i).copy();
        }
        Set<String> doneSnapshot = researchState == null
                ? Set.of() : Set.copyOf(researchState.done());
        this.beltRecipeCache = new BeltRecipeCache(manager, researchState, doneSnapshot, kind,
                chipTier, selectedTier, tankFluid.getFluid(), fluidKey,
                inputCopies, subject.copy(), recipe);
        return recipe;
    }

    /**
     * 配方匹配只关心流体「是否为空 + 种类 + 量 ≥ 本站一次消耗量」
     * （见 {@code ProcessStationRecipe#matches}）⇒ 缓存键把量纳管到阈值，罐里
     * 液量在阈值以上小幅变化不会让缓存每 tick 失效。
     */
    private static int fluidKeyAmount(StationKind kind, FluidStack fluid) {
        if (fluid == null || fluid.isEmpty()) {
            return 0;
        }
        int need = StationBalance.fluidMbOf(kind);
        return need <= 0 ? 1 : Math.min(fluid.getAmount(), need);
    }

    /** 输入格快照（拷贝）—— 供配方缓存键比对。 */
    private ItemStack[] snapshotInputSlots() {
        int slots = this.input.getSlots();
        ItemStack[] copies = new ItemStack[slots];
        for (int i = 0; i < slots; i++) {
            copies[i] = this.input.getStackInSlot(i).copy();
        }
        return copies;
    }

    /** 当前输入格是否与缓存快照逐格一致（物品 + 组件 + 数量）。 */
    private boolean sameCachedInputs(ItemStack[] cached) {
        int slots = this.input.getSlots();
        if (cached.length != slots) {
            return false;
        }
        for (int i = 0; i < slots; i++) {
            if (!ItemStack.matches(cached[i], this.input.getStackInSlot(i))) {
                return false;
            }
        }
        return true;
    }

    /** 传送带路径的输入：subject 在带上，items = 工位输入格全部。 */
    private ProcessStationRecipe.Input beltInput(StationKind kind, ItemStack subject) {
        return new ProcessStationRecipe.Input(kind, inputStacks(), this.tank.getFluid(),
                chipTier(), subject, effectiveSelectedTier());
    }

    /** 工位现在有没有这次处理要的耗材（流体）。ingredients 由 matches 保证。 */
    private boolean beltResources(ProcessStationRecipe recipe) {
        if (recipe.fluid().isEmpty()) {
            return true;
        }
        int need = StationBalance.fluidMbOf(recipe.station());
        return need > 0
                && !this.tank.isEmpty()
                && this.tank.getFluid().getFluid() == recipe.fluid().get()
                && this.tank.getFluidAmount() >= need;
    }

    /**
     * 扣掉传送带这次处理的耗材。
     *
     * <p>🔴 subject（带上那一叠）由 Create 的传送带替换逻辑处理，<b>不在这里扣</b>；
     * 这里只扣第一个 ingredient 之后的其余配料 + 流体 + 芯片耐久。
     */
    private void consumeBeltResources(ProcessStationRecipe recipe) {
        List<Ingredient> rest = recipe.ingredients().subList(1, recipe.ingredients().size());
        consumeIngredients(rest);
        drainFluid(recipe);
        if (recipe.station() == StationKind.EBEAM) {
            damageChip();
        }
    }

    /**
     * 工位当前是否有动力（应力站看应力需求是否满足，FE 站看蓄电，HYBRID 两路都要）。
     * <p>应力口径：吃应力的站统一需求「{@link StationBalance#STRESS_SU} SU」——要求应力口接入、
     * 网络不过载且确实在转（{@code |speed| >= MIN_SPIN_RPM}，1 RPM 的事实门槛）；不再有 32 RPM 门槛。
     * 纯 FE 站（{@code !acceptsKinetic()}）不受应力门约束（不要轴）。
     * <p>两台竖炉实际上在 {@link #tickBelt()} / {@link #tickDepot()} 就早退了；
     * 这里仍按双门写，避免以后放开特殊机器时静默退回单门。
     */
    private boolean beltPowered(StationKind kind) {
        boolean kinetic = kineticPowerReady(kind);
        if (kind.isHybrid()) {
            return kinetic && StationBalance.furnaceEnergyReady(this.energy.stored());
        }
        if (kind.acceptsKinetic()) {
            return kinetic;
        }
        return StationBalance.energyReady(this.energy.stored());
    }

    /**
     * 本台在当前工位种类下的应力门（统一口径，所有应力站共用一处）：
     * <ul>
     *   <li>{@code kind} 不吃应力（纯 FE 站）→ {@code false}（不参与动力：纯 FE 站由 {@code energyOk}
     *       单独决定，不要轴，<b>不能</b>把 0 SU 工位变成需要应力，也不能让它绕过缺电判定）；</li>
     *   <li>吃应力（KINETIC / HYBRID）→ 未过载 且 {@link StationBalance#stressSatisfied}({@link StationBalance#STRESS_SU}, 转速)
     *       → 需求是 {@code STRESS_SU} 应力；只要 |转速| ≥ {@link StationBalance#MIN_SPIN_RPM} 即可开动。</li>
     * </ul>
     */
    private boolean kineticPowerReady(StationKind kind) {
        if (kind == null || !kind.acceptsKinetic()) {
            return false;
        }
        return !kineticOverStressed()
                && StationBalance.stressSatisfied(StationBalance.STRESS_SU, kineticSpeed());
    }

    /** 传送带路径停止（PASS / 完成 / 空叠）⇒ 清掉进度镜像，BER / GUI 归零。 */
    private void clearBeltProgress() {
        this.beltPathActive = false;
        if (this.beltActive || this.beltProgress != 0 || this.beltRequired != 0) {
            this.beltActive = false;
            this.beltProgress = 0;
            this.beltRequired = 0;
            syncProgressIfDue();
        }
    }

    /**
     * <b>传送带已开工物品的停机冻结</b>：锁住、钉在本段中心、保留 {@code processingTime} 与进度镜像
     * （缺动力 / 缺配方 / 缺流体 / 结构未成型的共同落点；条件恢复后从原进度续跑）。
     */
    private TransportedResult freezeBeltItem(TransportedItemStack item, int need) {
        item.locked = true;
        item.beltPosition = (float) Math.floor(item.beltPosition) + 0.5F;
        this.beltRequired = need;
        this.beltPathActive = true;
        this.beltActive = true;
        this.beltProgress = Math.min(item.processingTime, need) + 1;
        syncProgressIfDue();
        return TransportedResult.doNothing();
    }

    /**
     * <b>置物台物品的停机冻结</b>：置物台没有锁，物品本来就在台上；只保留 {@code processingTime}
     * 并刷新进度镜像（缺动力 / 缺配方 / 缺流体 / 结构未成型的共同落点）。
     */
    private TransportedResult freezeDepotItem(TransportedItemStack item, int need) {
        this.beltRequired = need;
        this.beltActive = true;
        this.beltProgress = Math.min(item.processingTime, need) + 1;
        syncProgressIfDue();
        return TransportedResult.doNothing();
    }

    // ── 置物台路径（DepotBehaviour 暴露的 TransportedItemStackHandlerBehaviour）──

    /**
     * <b>置物台（Create depot）兼容</b> —— 每 tick 让下方置物台上的物品走同一套配方。
     *
     * <h2>🔴 两条路的区别只在「谁把物品递给我们」</h2>
     * <ul>
     *   <li><b>传送带</b>：本工位每 tick 自己扫正下方 1 / 2 格的 {@link BeltBlockEntity}，
     *       用它的 {@link TransportedItemStackHandlerBehaviour#handleProcessingOnAllItems}
     *       处理本段（见 {@link #tickBelt()} / {@link #processBeltItem}）；
     *       锁与进度镜像由本工位维护。</li>
     *   <li><b>置物台</b>：下方 {@link DepotBlock} 的 BE 是一个
     *       {@link SmartBlockEntity}，它把自己的
     *       {@link TransportedItemStackHandlerBehaviour} 挂进行为表。
     *       本工位通过 {@code getBehaviour(...)} 拿到它，再调
     *       {@link TransportedItemStackHandlerBehaviour#handleProcessingOnAllItems}
     *       逐个处理台面上的物品。</li>
     * </ul>
     * ⇒ 两条路<b>共用</b>同一套 {@link #findBeltRecipe} / {@link #beltInput} /
     * {@link #consumeBeltResources} / {@link #beltPowered} / {@link BeltBatch} /
     * {@code beltProgress}，配方、动画、进度口径不会漂移。
     *
     * <p>🔴 必须先判方块类型是 {@link DepotBlock}：Create 的 {@link BeltBlockEntity}
     * 自己就挂着同类型的 {@code TransportedItemStackHandlerBehaviour}，只按
     * 「下面有没有这个行为」去找，会把传送带当成置物台、和 {@link #tickBelt()}
     * 抢同一件物品。
     *
     * <p>🔴 {@code DepotBehaviour.tick(TransportedItemStack)} <b>不</b>递增
     * {@code processingTime}，所以进度必须由 {@link #processDepotItem} 自己加。
     */
    private void tickDepot() {
        if (this.level == null || this.level.isClientSide) {
            return;
        }
        StationKind kind = stationKind();
        // 两台竖炉是「整机 + 机身交互」的特殊机器，不走置物台（与 tickBelt 同一口径）。
        if (kind == null || isFurnaceKind(kind)) {
            clearDepotProgress();
            return;
        }
        BlockPos belowPos = depotBelow();
        if (belowPos == null) {
            // 下方不是置物台：如果之前有台面进度，清掉（传送带正在用镜像时不动）。
            clearDepotProgress();
            return;
        }
        if (!(this.level.getBlockEntity(belowPos) instanceof SmartBlockEntity smart)) {
            clearDepotProgress();
            return;
        }
        TransportedItemStackHandlerBehaviour handler =
                smart.getBehaviour(TransportedItemStackHandlerBehaviour.TYPE);
        if (handler == null) {
            clearDepotProgress();
            return;
        }

        this.depotCallbackRan = false;
        handler.handleProcessingOnAllItems(this::processDepotItem);
        // 台面空了 / 物品被拿走 ⇒ 本 tick 没有回调 ⇒ 归零动画（不碰传送带占着的镜像）。
        if (!this.depotCallbackRan) {
            clearDepotProgress();
        }
    }

    /**
     * 正下方 1 格 / 2 格的置物台。用户 2026-11-22 的口径：
     * 「与传送带置物台隔一格进行加工或是贴在上面，由功能决定」。
     *
     * @return 置物台的坐标；两格都不是置物台时返回 {@code null}
     */
    private BlockPos depotBelow() {
        BlockPos p = this.worldPosition.below();
        if (this.level.getBlockState(p).getBlock() instanceof DepotBlock) {
            return p;
        }
        BlockPos p2 = this.worldPosition.below(2);
        if (this.level.getBlockState(p2).getBlock() instanceof DepotBlock) {
            return p2;
        }
        return null;
    }

    /** 置物台路径停止：只在传送带没有同时占着动画镜像时才清。 */
    private void clearDepotProgress() {
        if (!this.beltPathActive) {
            clearBeltProgress();
        }
    }

    /**
     * <b>置物台上单件物品的一次处理</b>（{@link #tickDepot} 的回调）。
     *
     * <p>返回值直接交给 {@code TransportedItemStackHandlerBehaviour}：
     * <ul>
     *   <li>不能加工 / 缺动力 ⇒ {@link TransportedResult#doNothing()}（留在台上、不扣料、进度归零）；</li>
     *   <li>进度未满 ⇒ 自己 {@code processingTime++}，更新共享进度镜像，{@code doNothing()}；</li>
     *   <li>完成且 {@code count > 1} ⇒ {@code convertToAndLeaveHeld} 留余数接着跑；</li>
     *   <li>完成且 {@code count == 1} ⇒ {@code convertTo}（有产物）/ {@code removeItem}（失败无产出）。</li>
     * </ul>
     * 扣料 / 流体 / 芯片耐久走 {@link #consumeBeltResources}，与传送带逐字同口径。
     *
     * @param item 置物台上的那一叠（Create 传进来的对象，可原地改 {@code processingTime}）
     * @return 置物台行为表认识的处理结果
     */
    private TransportedResult processDepotItem(TransportedItemStack item) {
        this.depotCallbackRan = true;
        StationKind kind = stationKind();
        if (kind == null || item.stack.isEmpty()) {
            clearDepotProgress();
            return TransportedResult.doNothing();
        }
        // 🔴 防御性结构门（findBeltRecipe 也会拦一次）：未成型 ⇒ 未开工的留在台上（进度 0），
        //    已开工的冻结保留进度（停机保留进度口径）。
        if (!StructureGate.canProcess(requiresStructure(), this.structureFormed, this.structureValidated)) {
            if (item.processingTime > 0) {
                return freezeDepotItem(item, StationBalance.ticksOf(kind));
            }
            item.processingTime = 0;
            clearDepotProgress();
            return TransportedResult.doNothing();
        }
        ProcessStationRecipe recipe = findBeltRecipe(kind, item.stack);
        if (recipe == null || !beltResources(recipe)) {
            if (item.processingTime > 0) {
                // 🔴 停机保留进度：缺配方 / 缺流体 ⇒ 冻结，补回后续跑。
                return freezeDepotItem(item, StationBalance.ticksOf(kind));
            }
            item.processingTime = 0;
            clearDepotProgress();
            return TransportedResult.doNothing();
        }

        int need = StationBalance.ticksOf(kind);
        this.beltRequired = need;
        if (!beltPowered(kind)) {
            // 🔴 缺动力 ⇒ 冻结（不清 processingTime），与传送带 L557 起同口径。
            return freezeDepotItem(item, need);
        }
        if (item.processingTime < need) {
            // 🔴 DepotBehaviour 不替我们加 processingTime ⇒ 回调里自己加。
            item.processingTime++;
            this.beltActive = true;
            this.beltProgress = item.processingTime + 1;
            syncProgressIfDue();
            // FE 站每 tick 付款；应力站不烧电（与 processBeltItem 同一行）。
            if (StationBalance.chargeEnergy(kind, false, true)) {
                this.energy.consume(StationBalance.FE_PER_TICK);
            }
            return TransportedResult.doNothing();
        }

        // 完成：一次配方只加工 1 件；整叠的余数留在台上，下一 tick 继续。
        int count = item.stack.getCount();
        boolean batch = BeltBatch.needsSplit(count);
        ItemStack subject = batch
                ? item.stack.copyWithCount(BeltBatch.processedCount(count))
                : item.stack;

        // 先算产物（两台竖炉按 quality；其它站仍按配方 chance），再扣料 / 排液 / 扣芯片耐久。
        ProcessStationRecipe.Input in = beltInput(kind, subject);
        List<ItemStack> results = completionResults(kind, recipe, in);
        consumeBeltResources(recipe);

        List<TransportedItemStack> outs = new ArrayList<>(results.size());
        for (ItemStack result : results) {
            TransportedItemStack out = item.copy();
            out.stack = result;
            out.processingTime = 0;
            outs.add(out);
        }

        if (batch) {
            TransportedItemStack held = item.copy();
            held.stack = item.stack.copyWithCount(BeltBatch.remainderCount(count));
            held.processingTime = 0;
            // 保持共享进度镜像：余数下一 tick 继续被本工位处理。
            this.beltActive = true;
            this.beltProgress = 0;
            syncProgressIfDue();
            return TransportedResult.convertToAndLeaveHeld(outs, held);
        }

        clearDepotProgress();
        if (results.isEmpty()) {
            // 失败且没有 fail_result：这一件被吃掉，什么都不留。
            return TransportedResult.removeItem();
        }
        return TransportedResult.convertTo(outs);
    }

    // ── 每 tick ───────────────────────────────────────────────────────────

    @Override
    public void tick() {
        super.tick();

        if (this.level == null || this.level.isClientSide) {
            return;
        }

        // 结构检测：只在排队时跑一次（放置 / 拆件 / 邻居变化 / 载入 / 扳手），不每 tick 扫。
        // 🔴 2026-11-26：全部 19 站统一走 MachineSpec 结构校验。
        if (this.validateQueued) {
            this.validateQueued = false;
            if (requiresStructure()) {
                runMachineSpecValidation();
            }
        } else if (requiresStructure()
                && ++this.structureWatchdog >= MultiblockController.WATCHDOG_TICKS) {
            // 兜底：爆炸 / 活塞 / 其它模组直接改方块不一定发得到放拆事件。
            this.structureWatchdog = 0;
            this.validateQueued = true;
        }

        if (!this.manualRunEnabled) {
            // 手动停止 / 默认待机（2026-12-30）：跳过配方 / 传送带 / 置物台全部推进 ——
            // 保留 progress / manualMatch / pendingResults / 竖炉物理状态 / 带台物品 processingTime；
            // 只把动画与动力读数置停。再次按「开始」会从原进度续跑。
            this.furnaceMoving = false;
            this.beltActive = false;
            this.powered = false;
            setRunning(false);
            syncIfDue();
            return;
        }

        tickServer();
        // 置物台兼容：下方是 Create depot 时，让台面上的物品走同一套配方。
        tickDepot();
        // 传送带兼容：正下方 1/2 格是带子时，处理本段物品（不再依赖 Create 的 above(2)）。
        tickBelt();
        // 加工动画状态：两台竖炉看「本 tick 环 / 杆是否真的在动」；
        // 其余 17 站看传送带 / 置物台 HOLD 或手动加工是否在推进。
        if (isFurnaceKind(stationKind())) {
            setRunning(this.furnaceMoving);
        } else {
            setRunning(this.beltActive || (this.powered && this.progress > 0));
        }
    }

    // ── 手动运行开关（2026-12-30；服务端校验入口）──────────────────────────────

    /** @return 手动运行开关是否已打开（true = 已开始 / 可推进；false = 已停止 / 待机）。 */
    @Override
    public boolean isManualRunEnabled() {
        return this.manualRunEnabled;
    }

    /**
     * 设置手动运行开关（服务端校验入口：客户端调用返回 false）。
     * <p>停止只冻结推进（进度 / 缓存 / 物理状态原样保留），不扣料不扣电；再按开始从原进度续跑。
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
            this.furnaceMoving = false;
            this.beltActive = false;
            this.powered = false;
            setRunning(false);
        }
        setChanged();
        sendData();
        return true;
    }

    /** 服务端推进（配方 / 动力 / 进度 / 结算）。 */
    private void tickServer() {
        StationKind kind = stationKind();
        if (kind == null) {
            return;
        }

        // ⓪ 两台竖炉：整机走物理状态机，不进入通用配方路径，也不走传送带 / 置物台。
        if (isFurnaceKind(kind)) {
            tickFurnace(kind);
            return;
        }

        // ① 结构门：未成型 / 尚未得出结论 ⇒ 不推进、不扣料、不扣 FE；
        //    🔴 停机保留进度：progress / manualMatch 原样保留，结构补回后从原进度续跑。
        //    允许预装料与接电（insertOne / 能量能力都不经过这里）。
        if (!StructureGate.canProcess(requiresStructure(), this.structureFormed, this.structureValidated)) {
            this.powered = false;
            syncProgressIfDue();
            syncIfDue();
            return;
        }

        // ② 手动配方缓存：命中后一直用；查不中才每秒重查。
        if (this.manualMatch == null) {
            if (this.recipeRecheck-- > 0) {
                this.powered = false;
                syncIfDue();
                return;
            }
            this.manualMatch = findManualMatch(kind);
            this.recipeRecheck = StationBalance.RECIPE_RECHECK_TICKS;
        }
        if (this.manualMatch == null) {
            this.progress = 0;
            this.pendingResults = null;
            this.powered = false;
            syncProgressIfDue();
            syncIfDue();
            return;
        }

        // ③ 输入还在吗？（缺料 / 缺液 ⇒ 冻结保留进度，条件恢复后续跑；
        //    只有命中「另一条配方」才清零从头开始）
        ProcessStationRecipe.Input current =
                manualInput(kind, this.manualMatch.subjectSlot());
        if (!this.manualMatch.recipe().matches(current, this.level)) {
            // 输入已不满足当前配方 ⇒ 之前锁定的掷骰结果作废（重新凑齐后再掷）。
            this.pendingResults = null;
            boolean switched = false;
            if (this.recipeRecheck-- <= 0) {
                this.recipeRecheck = StationBalance.RECIPE_RECHECK_TICKS;
                ManualMatch next = findManualMatch(kind);
                if (next != null) {
                    if (next.recipe() != this.manualMatch.recipe()) {
                        this.progress = 0;   // 换配方：从头开始
                    }
                    this.manualMatch = next;
                    this.recipeRecheck = 0;
                    switched = true;
                }
            }
            if (!switched) {
                this.powered = false;
                syncProgressIfDue();
                syncIfDue();
                return;
            }
        }

        this.requiredTicks = StationBalance.ticksOf(kind);

        // ④ 动力：每站只有一种（见 StationKind.PowerKind）。应力站统一按需求应力口径判（stressSatisfied）。
        boolean kineticOk = kineticPowerReady(kind);
        boolean energyOk = kind.acceptsEnergy()
                && StationBalance.energyReady(this.energy.stored());
        this.powered = kineticOk || energyOk;
        if (!this.powered) {
            syncIfDue();
            return;
        }

        // ⑤ 已经跑满：只尝试结算，不再推进 / 不再扣电。
        if (this.progress >= this.requiredTicks) {
            if (finish(kind, this.manualMatch)) {
                this.progress = 0;
                this.manualMatch = null;
                this.recipeRecheck = 0;   // 下一 tick 立刻按新输入查配方
                setChanged();
                syncProgressIfDue();
            }
            syncIfDue();
            return;
        }

        // ⑥ 推进 + 付款在同一分支里（不存在只扣不推进）。
        this.progress++;
        if (StationBalance.chargeEnergy(kind, kineticOk, energyOk)) {
            this.energy.consume(StationBalance.FE_PER_TICK);
        }

        setChanged();
        syncProgressIfDue();
        syncIfDue();
    }

    // ── 控制台（两台竖炉；其它 17 站恒默认）────────────────────────────────

    // ── 两台竖炉：物理状态机（2026-11-22 物理化重做）──────────────────────

    /** @return 这一站是不是两台竖炉之一（只有它们有物理状态机 / 维护）。 */
    public static boolean isFurnaceKind(StationKind kind) {
        return kind == StationKind.ZONE_REFINER || kind == StationKind.CRYSTAL_PULLER;
    }

    /**
     * <b>两台竖炉每 tick 的物理推进</b>（{@link #tickServer()} 开头分派）。
     *
     * <p>施工图 §4.1：只在「结构成型 + 有转速 + 有料」时推进；状态变化立刻
     * {@link #sendData()}，环 / 棒进度走 {@link #syncProgressIfDue()}（5 刻节流）。
     */
    private void tickFurnace(StationKind kind) {
        this.furnaceMoving = false;
        if (!StructureGate.canProcess(requiresStructure(), this.structureFormed, this.structureValidated)) {
            this.powered = false;
            this.furnaceKineticOk = false;
            this.furnaceEnergyOk = false;
            syncProgressIfDue();
            syncIfDue();
            return;
        }
        // 🔴 2026-11-22 双门：轴（运动）+ FE（加热）都满足才推进；缺一即停。
        // 2026-12-31 统一为应力口径：需求 8 SU（StationBalance.STRESS_SU），过载或 |转速| < 1 RPM 才停。
        boolean kineticOk = kineticPowerReady(kind);
        boolean energyOk = StationBalance.furnaceEnergyReady(this.energy.stored());
        this.furnaceKineticOk = kineticOk;
        this.furnaceEnergyOk = energyOk;
        this.powered = kineticOk && energyOk;
        if (kind == StationKind.ZONE_REFINER) {
            tickZone(kineticOk, energyOk);
        } else {
            tickPull(kineticOk, energyOk);
        }
        syncProgressIfDue();
        syncIfDue();
    }

    /**
     * <b>区域炉：熔区环沿横躺石英管 x=1..4 往返走</b>。
     * <p>环速 = {@code (|rpm| / 32) / 120}；到远端反向、回到控制器端
     * {@code passes++} 并结算纯度 / 维护。走满 {@link StationBalance#ZONE_PASSES}
     * 道次后停在控制器端等玩家用斧切端头。
     */
    private void tickZone(boolean kineticOk, boolean energyOk) {
        if (this.zoneReady) {
            this.ringPos = 0.0F;
            this.ringDir = 1;
            return;
        }
        // 缺轴 / 缺电 / 缺料（输入格没有硅锭）⇒ 环不动，进度冻结。
        if (!kineticOk || !energyOk
                || !inputContains(ModLithoItems.SILICON_INGOT.get())) {
            return;
        }
        boolean inBand = FurnaceControl.inRpmBand(kineticSpeed());
        this.ringPos += this.ringDir * FurnaceControl.ringStep(kineticSpeed());
        if (this.ringDir > 0 && this.ringPos >= 1.0F) {
            this.ringPos = 1.0F;
            this.ringDir = -1;
        } else if (this.ringDir < 0 && this.ringPos <= 0.0F) {
            this.ringPos = 0.0F;
            this.ringDir = 1;
            this.purity = FurnaceControl.clamp01(
                    this.purity + FurnaceControl.zoneGain(inBand, this.maintenance));
            this.passes++;
            this.maintenance = FurnaceControl.maintenanceAfter(this.maintenance);
            if (this.passes >= StationBalance.ZONE_PASSES) {
                this.zoneReady = true;
                playFurnaceReadyFeedback();
            }
            setChanged();
            sendData();
        }
        // 🔴 HYBRID 自己扣电：通用 chargeEnergy 对 HYBRID 恒 false，避免重复扣。
        this.energy.consume(StationBalance.FURNACE_FE_PER_TICK);
        this.furnaceMoving = true;
        setChanged();
    }

    /**
     * <b>直拉炉：绞盘把籽晶杆往上提</b>。
     * <p>长度每刻 {@code 0.25 * (|rpm| / 32)}；每 25 长度耗 1 格熔体；
     * 熔体耗尽或长度到顶 ⇒ {@code bouleReady}，等玩家在提拉腔收获。
     */
    private void tickPull(boolean kineticOk, boolean energyOk) {
        if (this.bouleReady) {
            return;
        }
        if (!kineticOk || !energyOk) {
            return;   // 缺轴 / 缺电：晶体停住
        }
        // 🔴 先确认「籽晶 + 熔料」都在，再真正消耗 —— 只放籽晶不应被提前吞掉。
        if (!this.seedLoaded && !inputContains(ModFabItems.SEED_CRYSTAL.get())) {
            return;   // 缺籽晶
        }
        if (this.meltUnits <= 0
                && !inputContains(ModFabItems.PURIFIED_SILICON_INGOT.get())) {
            return;   // 缺熔料
        }
        if (!this.seedLoaded) {
            extractOne(ModFabItems.SEED_CRYSTAL.get());
            this.seedLoaded = true;
            setChanged();
            sendData();
        }
        if (this.meltUnits <= 0) {
            extractOne(ModFabItems.PURIFIED_SILICON_INGOT.get());
            this.meltUnits += StationBalance.CRYSTAL_MELT_PER_INGOT;
            setChanged();
            sendData();
        }
        if (this.crystalLength >= StationBalance.CRYSTAL_TARGET_LENGTH) {
            this.bouleReady = true;
            setChanged();
            sendData();
            playFurnaceReadyFeedback();
            return;
        }

        boolean inBand = FurnaceControl.inRpmBand(kineticSpeed());
        this.pullCarry += FurnaceControl.pullRate(kineticSpeed());
        int add = (int) Math.floor(this.pullCarry);
        this.pullCarry -= add;
        int before = this.crystalLength;
        this.crystalLength = Math.min(StationBalance.CRYSTAL_TARGET_LENGTH,
                this.crystalLength + add);
        int consumed = this.crystalLength / StationBalance.CRYSTAL_LENGTH_PER_MELT
                - before / StationBalance.CRYSTAL_LENGTH_PER_MELT;
        if (consumed > 0) {
            this.meltUnits = Math.max(0, this.meltUnits - consumed);
        }
        this.crystalQuality = FurnaceControl.clamp01(this.crystalQuality
                + FurnaceControl.crystalGain(inBand, this.maintenance));
        // 🔴 HYBRID 自己扣电（与 tickZone 同一行口径）。
        this.energy.consume(StationBalance.FURNACE_FE_PER_TICK);
        this.furnaceMoving = true;
        setChanged();
        if (this.crystalLength >= StationBalance.CRYSTAL_TARGET_LENGTH
                || this.meltUnits <= 0) {
            this.bouleReady = true;
            setChanged();
            sendData();
            playFurnaceReadyFeedback();
        }
    }

    // ── 两台竖炉的机身交互（控制器 / 结构件共用）──────────────────────────

    /**
     * <b>斧切端头</b>（区域炉）：{@code zoneReady} 时消耗输入格里的棒，
     * 按纯度产出高纯硅 / 返还冶金硅；成功才扣斧耐久。
     *
     * @return 是否真的切了（未就绪 / 缺棒 / 产物放不下 ⇒ false）
     */
    public boolean cutZoneRod(Player player, InteractionHand hand, ItemStack tool) {
        if (this.level == null || this.level.isClientSide
                || stationKind() != StationKind.ZONE_REFINER || !this.zoneReady) {
            return false;
        }
        if (!inputContains(ModLithoItems.SILICON_INGOT.get())) {
            return false;
        }
        List<ItemStack> results = new ArrayList<>(2);
        if (FurnaceControl.zoneSuccess(this.purity)) {
            results.add(new ItemStack(ModFabItems.PURIFIED_SILICON_INGOT.get()));
            if (FurnaceControl.zoneBonus(this.purity)) {
                results.add(new ItemStack(ModFabItems.PURIFIED_SILICON_INGOT.get()));
            }
        } else {
            results.add(new ItemStack(ModLithoItems.SILICON_INGOT.get()));
        }
        if (!canInsertAll(results)) {
            return false;
        }
        extractOne(ModLithoItems.SILICON_INGOT.get());
        for (ItemStack result : results) {
            insertOutput(result);
        }
        resetZone();
        setChanged();
        sendData();
        damageTool(player, hand, tool);
        playCutFeedback();
        return true;
    }

    /** <b>铲清渣</b>（区域炉）：维护等级归 0，扣铲耐久。 */
    public boolean cleanFurnace(Player player, InteractionHand hand, ItemStack tool) {
        if (this.level == null || this.level.isClientSide
                || stationKind() != StationKind.ZONE_REFINER) {
            return false;
        }
        this.maintenance = 0;
        setChanged();
        sendData();
        damageTool(player, hand, tool);
        playCleanFeedback();
        return true;
    }

    /** <b>换新坩埚</b>（直拉炉）：维护等级归 0，消耗 1 个坩埚物品。 */
    public boolean replaceCrucible(Player player, InteractionHand hand, ItemStack stack) {
        if (this.level == null || this.level.isClientSide
                || stationKind() != StationKind.CRYSTAL_PULLER) {
            return false;
        }
        if (this.maintenance <= 0) {
            return true;   // 已经是新坩埚：吞掉手势，不消耗
        }
        this.maintenance = 0;
        if (player != null && !player.getAbilities().instabuild && !stack.isEmpty()) {
            stack.shrink(1);
        }
        setChanged();
        sendData();
        playMeltFeedback();
        return true;
    }

    /** <b>补熔体</b>（直拉炉，生长中）：{@code meltUnits += 4}，消耗 1 个高纯硅。 */
    public boolean addMeltFromHand(Player player, InteractionHand hand, ItemStack stack) {
        if (this.level == null || this.level.isClientSide
                || stationKind() != StationKind.CRYSTAL_PULLER || !isCrystalGrowing()) {
            return false;
        }
        this.meltUnits += StationBalance.CRYSTAL_MELT_PER_INGOT;
        if (player != null && !player.getAbilities().instabuild && !stack.isEmpty()) {
            stack.shrink(1);
        }
        setChanged();
        sendData();
        playMeltFeedback();
        return true;
    }

    /** @return 直拉炉是否正在生长（籽晶已装、尚未待收获）。 */
    public boolean isCrystalGrowing() {
        return this.seedLoaded && !this.bouleReady;
    }

    /**
     * <b>收获晶棒</b>（直拉炉）：成功出单晶锭（按品质掷额外产出），失败返还高纯硅；
     * 无论成败都返还籽晶。维护 +1。产物先放输出格。
     *
     * @return 是否真的收获了（未就绪 / 输出放不下 ⇒ false）
     */
    public boolean harvestCrystal(Player player) {
        if (this.level == null || this.level.isClientSide
                || stationKind() != StationKind.CRYSTAL_PULLER || !this.bouleReady) {
            return false;
        }
        boolean success = FurnaceControl.crystalSuccess(this.crystalQuality)
                && this.crystalLength >= StationBalance.CRYSTAL_MIN_LENGTH;
        List<ItemStack> results = new ArrayList<>(3);
        if (success) {
            results.add(new ItemStack(ModFabItems.MONOCRYSTAL_SILICON_INGOT.get()));
            double bonus = FurnaceControl.bonusChance(this.crystalQuality);
            if (bonus > 0.0D && this.level.random.nextDouble() < bonus) {
                results.add(new ItemStack(ModFabItems.MONOCRYSTAL_SILICON_INGOT.get()));
            }
        } else {
            results.add(new ItemStack(ModFabItems.PURIFIED_SILICON_INGOT.get()));
        }
        results.add(new ItemStack(ModFabItems.SEED_CRYSTAL.get()));
        if (!canInsertAll(results)) {
            return false;
        }
        for (ItemStack result : results) {
            insertOutput(result);
        }
        resetCrystal();
        this.maintenance = FurnaceControl.maintenanceAfter(this.maintenance);
        setChanged();
        sendData();
        playHarvestFeedback();
        return true;
    }

    /** 收获并把输出格直接搬给玩家（提拉腔空手 / 潜行空手控制器）。 */
    public boolean harvestCrystalToPlayer(Player player) {
        if (!harvestCrystal(player)) {
            return false;
        }
        if (player != null) {
            extractOutputsTo(player);
        }
        return true;
    }

    /** 扣 1 点工具耐久（创造模式由原版自动跳过）。 */
    private static void damageTool(Player player, InteractionHand hand, ItemStack tool) {
        if (player != null && tool != null && !tool.isEmpty() && hand != null) {
            tool.hurtAndBreak(1, player, LivingEntity.getSlotForHand(hand));
        }
    }

    private void resetZone() {
        this.ringPos = 0.0F;
        this.ringDir = 1;
        this.passes = 0;
        this.purity = 0.0D;
        this.zoneReady = false;
    }

    private void resetCrystal() {
        this.crystalLength = 0;
        this.crystalQuality = 0.0D;
        this.seedLoaded = false;
        this.bouleReady = false;
        this.pullCarry = 0.0D;
    }

    /** 输入格里有没有这种物品（逐格查，不改库存）。 */
    private boolean inputContains(Item item) {
        for (int i = 0; i < this.input.getSlots(); i++) {
            if (this.input.getStackInSlot(i).is(item)) {
                return true;
            }
        }
        return false;
    }

    /** 从输入格抽 1 件这种物品；没有返回 false。 */
    private boolean extractOne(Item item) {
        for (int i = 0; i < this.input.getSlots(); i++) {
            if (this.input.getStackInSlot(i).is(item)) {
                this.input.extractItem(i, 1, false);
                return true;
            }
        }
        return false;
    }

    // ── 两台竖炉：反馈（声音 / 粒子；服务端广播）──────────────────────────

    /** 控制器 → authored {@code (x,y,z)} 格的世界中心（含整机朝向旋转）。 */
    private double[] cellCenter(int x, int y, int z) {
        MachineSpec spec = spec();
        BlockState state = getBlockState();
        if (spec == null || !state.hasProperty(ProcessStationBlock.FACING)) {
            return new double[] {this.worldPosition.getX() + 0.5D,
                    this.worldPosition.getY() + 0.5D, this.worldPosition.getZ() + 0.5D};
        }
        int machineFacing = PoolGeometry.facingIndexFrom2D(
                state.getValue(ProcessStationBlock.FACING).get2DDataValue());
        int cell;
        try {
            cell = spec.cellIndex(x, y, z);
        } catch (IllegalArgumentException ex) {
            return new double[] {this.worldPosition.getX() + 0.5D,
                    this.worldPosition.getY() + 0.5D, this.worldPosition.getZ() + 0.5D};
        }
        int[] o = spec.worldOffset(cell, machineFacing);
        return new double[] {this.worldPosition.getX() + o[0] + 0.5D,
                this.worldPosition.getY() + o[1],
                this.worldPosition.getZ() + o[2] + 0.5D};
    }

    private void playCutFeedback() {
        if (this.level == null || this.level.isClientSide) {
            return;
        }
        this.level.playSound(null, this.worldPosition, SoundEvents.ANVIL_PLACE,
                SoundSource.BLOCKS, 0.7F, 1.05F);
        if (this.level instanceof ServerLevel server) {
            // 区域炉是横躺隧道：切端火焰从控制器端的管口 (1,1,1) 冒出。
            double[] c = cellCenter(1, 1, 1);
            server.sendParticles(ParticleTypes.SMOKE, c[0], c[1] + 0.45D, c[2],
                    12, 0.25D, 0.35D, 0.25D, 0.01D);
            server.sendParticles(ParticleTypes.FLAME, c[0], c[1] + 0.35D, c[2],
                    6, 0.20D, 0.20D, 0.20D, 0.02D);
        }
    }

    private void playCleanFeedback() {
        if (this.level == null || this.level.isClientSide) {
            return;
        }
        this.level.playSound(null, this.worldPosition, SoundEvents.SAND_BREAK,
                SoundSource.BLOCKS, 0.8F, 1.0F);
        if (this.level instanceof ServerLevel server) {
            // 清渣火花落在管道中段正面那一段加热线圈 (2,1,0)。
            double[] c = cellCenter(2, 1, 0);
            server.sendParticles(ParticleTypes.SMOKE, c[0], c[1] + 0.6D, c[2],
                    10, 0.30D, 0.40D, 0.30D, 0.02D);
        }
    }

    private void playMeltFeedback() {
        if (this.level == null || this.level.isClientSide) {
            return;
        }
        this.level.playSound(null, this.worldPosition, SoundEvents.METAL_PLACE,
                SoundSource.BLOCKS, 0.8F, 1.1F);
        if (this.level instanceof ServerLevel server) {
            double[] c = cellCenter(1, 1, 1);
            server.sendParticles(ParticleTypes.FLAME, c[0], c[1] + 0.65D, c[2],
                    8, 0.20D, 0.15D, 0.20D, 0.015D);
            server.sendParticles(ParticleTypes.SMOKE, c[0], c[1] + 0.9D, c[2],
                    4, 0.20D, 0.20D, 0.20D, 0.01D);
        }
    }

    private void playHarvestFeedback() {
        if (this.level == null || this.level.isClientSide) {
            return;
        }
        this.level.playSound(null, this.worldPosition, SoundEvents.EXPERIENCE_ORB_PICKUP,
                SoundSource.BLOCKS, 0.45F, 1.30F);
        if (this.level instanceof ServerLevel server) {
            double[] c = cellCenter(1, 5, 1);
            server.sendParticles(ParticleTypes.END_ROD, c[0], c[1] + 0.6D, c[2],
                    14, 0.25D, 0.80D, 0.25D, 0.03D);
            server.sendParticles(ParticleTypes.ELECTRIC_SPARK, c[0], c[1] + 0.4D, c[2],
                    6, 0.20D, 0.40D, 0.20D, 0.04D);
        }
    }

    private void playFurnaceReadyFeedback() {
        if (this.level == null || this.level.isClientSide) {
            return;
        }
        boolean zone = stationKind() == StationKind.ZONE_REFINER;
        this.level.playSound(null, this.worldPosition, SoundEvents.EXPERIENCE_ORB_PICKUP,
                SoundSource.BLOCKS, 0.30F, zone ? 1.10F : 1.35F);
        if (zone && this.level instanceof ServerLevel server) {
            // 3 道次完成：环回到控制器端 (1,1,1)；完成粒子沿横管两端 / 中段冒，
            // 不再从旧的竖直中央柱发。
            double[] end = cellCenter(1, 1, 1);
            server.sendParticles(ParticleTypes.FLAME, end[0], end[1] + 0.55D, end[2],
                    8, 0.25D, 0.20D, 0.25D, 0.02D);
            double[] mid = cellCenter(3, 1, 1);
            server.sendParticles(ParticleTypes.END_ROD, mid[0], mid[1] + 0.55D, mid[2],
                    6, 0.30D, 0.15D, 0.30D, 0.01D);
        }
    }

    // ── 两台竖炉：公开 getter（BER / GUI / 护目镜读；施工图 §4.2）──────────

    /** @return 区域炉熔区环位置 0..1 */
    public float getRingPos() {
        return this.ringPos;
    }

    /** @return 区域炉已完成的道次 */
    public int getPasses() {
        return this.passes;
    }

    /** @return 区域炉纯度 0..1 */
    public double getPurity() {
        return this.purity;
    }

    /** @return 区域炉是否已走满道次、等切端 */
    public boolean isZoneReady() {
        return this.zoneReady;
    }

    /** @return 直拉炉晶体长度 0..100 */
    public int getCrystalLength() {
        return this.crystalLength;
    }

    /** @return 直拉炉剩余熔体格数 */
    public int getMeltUnits() {
        return this.meltUnits;
    }

    /** @return 直拉炉品质 0..1 */
    public double getCrystalQuality() {
        return this.crystalQuality;
    }

    /** @return 直拉炉晶棒是否已可收获 */
    public boolean isBouleReady() {
        return this.bouleReady;
    }

    /** @return 直拉炉籽晶是否已在机内 */
    public boolean hasSeedLoaded() {
        return this.seedLoaded;
    }

    /** @return 维护等级 0..5 */
    public int getMaintenance() {
        return this.maintenance;
    }

    /** @return 本 tick 轴门是否满足（两台竖炉；其它站恒 false） */
    public boolean isFurnaceKineticOk() {
        return this.furnaceKineticOk;
    }

    /** @return 本 tick FE 门是否满足（两台竖炉；其它站恒 false） */
    public boolean isFurnaceEnergyOk() {
        return this.furnaceEnergyOk;
    }

    /**
     * 结构状态码（{@link #DATA_STRUCTURE}）：非结构站恒「已成型」，
     * 结构站分待核对 / 已成型 / 未成型。
     */
    private int structureState() {
        if (!requiresStructure()) {
            return STRUCTURE_FORMED;
        }
        if (!this.structureValidated) {
            return STRUCTURE_PENDING;
        }
        return this.structureFormed ? STRUCTURE_FORMED : STRUCTURE_MISSING;
    }

    /**
     * <b>完成瞬间的产物清单</b>（其它 17 站）。
     *
     * <p>两台竖炉已改走各自的物理状态机（{@code cutZoneRod} / {@code harvestCrystal}），
     * 不再经过通用配方路径，所以这里只按 {@code recipe.succeeds(random)} 决定
     * 主产物 / 失败产物 —— 与 2026-11-22 之前对非竖炉的行为逐字一致。
     */
    private List<ItemStack> completionResults(StationKind kind, ProcessStationRecipe recipe,
                                              ProcessStationRecipe.Input in) {
        boolean success = recipe.succeeds(this.level.random);
        return success ? recipe.resultStacks(in) : recipe.failureStacks();
    }

    // ── 结构检测（两台竖炉；其它 17 站恒放行）──────────────────────────────
    //   设计稿 §4.2：只在事件上验，绝不每 tick 扫。
    //   触发点：ProcessStationBlock.onPlace / neighborChanged、StructurePartBlock 的
    //   放/拆通知、载入（read）、扳手右键（立即核对并报缺）。

    /**
     * @return 本格是不是「结构检测式多方块」。
     * <p>🔴 2026-11-26 全机实装后：19 个工位每个都有 {@link MachineSpec}，全部走
     * MachineSpec 结构校验。
     */
    public boolean requiresStructure() {
        StationKind kind = stationKind();
        return kind != null
                && (kind.requiresStructure() || MachineSpecs.byId(kind.blockId()) != null);
    }

    /** 排一次结构核对（同一 tick 里的多次通知只算一次）。 */
    public void scheduleStructureValidation() {
        if (requiresStructure()) {
            this.validateQueued = true;
        }
    }

    // ── MultiblockController（2026-11-26 全机实装）──────────────────────────

    /**
     * 本工位的机器布局（{@link MachineSpecs#ALL} 里的同一实例，端口反查用 {@code ==} 比对）。
     * 缺布局 ⇒ 方块 id 与布局表漂移，直接抛。
     */
    @Override
    public MachineSpec spec() {
        StationKind kind = stationKind();
        MachineSpec spec = kind == null ? null : MachineSpecs.byId(kind.blockId());
        if (spec == null) {
            throw new IllegalStateException("工位没有 MachineSpec: "
                    + (kind == null ? "null" : kind.blockId()));
        }
        return spec;
    }

    @Override
    public BlockPos controllerPos() {
        return this.worldPosition;
    }

    @Override
    public Direction controllerFacing() {
        BlockState state = getBlockState();
        return state.hasProperty(ProcessStationBlock.FACING)
                ? state.getValue(ProcessStationBlock.FACING) : Direction.NORTH;
    }

    /**
     * <b>控制器蓄电罐</b>（FE 端口 provider 转交）。2026-12-29 GAP-3：只吃应力的站
     * （{@link StationKind.PowerKind#KINETIC}；不含 HYBRID）不吃 FE ⇒ 返回 {@code null}，
     * 让 {@code machine_fe_port} 不接能力，而不是交出一个永远不被消耗的 FE 罐。
     */
    @Override
    public IEnergyStorage energyStorage() {
        StationKind kind = stationKind();
        return kind != null && kind.acceptsEnergy() ? this.energy : null;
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
     * 未成型 ⇒ 0：散着摆的机器不吃网络应力（与 pilot 同一口径）。
     * <p>🔴 HYBRID 的应力账记在 {@code machine_stress_port} 上：控制器
     * {@link #calculateStressApplied()} 仍是 0（避免双份），但端口问这里时要给
     * {@link StationBalance#STRESS_SU} —— 否则新布局切过去后竖炉会白吃 0 SU。
     */
    @Override
    public float stressApplied() {
        if (!isStructureFormed()) {
            return 0.0F;
        }
        StationKind kind = stationKind();
        if (kind != null && kind.isHybrid()) {
            return StationBalance.STRESS_SU;
        }
        return calculateStressApplied();
    }

    /**
     * <b>17 个单方块工位的 {@link MachineSpec} 核对</b>（两台竖炉仍走旧分支）。
     *
     * <p>与 {@link #runStructureValidation()} 同一纪律：任一格未加载 ⇒ 不下结论、
     * 下个 tick 重试；成型 / 缺格变化才发包。成型切换时顺带把通用件刷成该机的
     * palette（拆解恢复 NEUTRAL）。
     *
     * @return 判定结果；{@code null} = 客户端 / 没有世界 / 本次因未加载不下结论
     */
    private MachineSpec.Result runMachineSpecValidation() {
        if (this.level == null || this.level.isClientSide) {
            return null;
        }
        MachineSpec spec = spec();
        BlockState state = getBlockState();
        if (!state.hasProperty(ProcessStationBlock.FACING)) {
            return null;
        }
        int machineFacing = PoolGeometry.facingIndexFrom2D(
                state.getValue(ProcessStationBlock.FACING).get2DDataValue());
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
        boolean mismatchChanged = !Arrays.equals(this.structureMismatch, newMismatch);
        this.structureMismatch = newMismatch;
        this.structureValidated = true;
        applyFormed(result.formed());
        // 载入存档时 formed 可能已经是 true（applyFormed 不会触发变色），这里补一次；
        // 已经是目标 palette 的格子会被跳过，不重复写。
        applyPalette(result.formed());
        if (mismatchChanged) {
            setChanged();
            sendData();
        }
        return result;
    }

    /** 把成型态写下去（先判等：没变就不发包），并在切换时刷 palette。 */
    private void applyFormed(boolean value) {
        boolean changed = this.structureFormed != value;
        if (changed) {
            this.structureFormed = value;
            setChanged();
            sendData();
        }
        if (changed && this.level != null && !this.level.isClientSide) {
            applyPalette(value);
            // 成型 / 拆解翻转：让贴着本机标准气体口（含拓展接口级联）的气管重算连接臂。
            GasPortRefresh.refreshAroundMachine(this.level, this);
            // 成型 / 拆解翻转：让贴着本机标准流体口（含拓展接口级联）的 Create 流体管重算连接。
            MachineFluidPortRefresh.refreshAroundMachine(this.level, this);
            // 2026-12-30：stressApplied() 随 structureFormed 变（未成型 0 / 成型 SU），
            // 成型态翻转时主动刷新应力端口网络，否则 SU 会卡 0 或残留。
            MachineStressPortBlockEntity port = stressPort();
            if (port != null) {
                port.refreshStress();
            }
        }
    }

    /**
     * <b>成型只变色</b>：把本机 {@link MachineSpec} 里的通用件格刷成该机 palette，
     * 拆解恢复 NEUTRAL。只改中控台（{@link MachineConsoleBlock}）的 palette。
     * <p>🔴 2026-11-26：两台竖炉也走 MachineSpec（新布局用通用件），所以不再跳过。
     * <p>用 {@link Block#UPDATE_CLIENTS}（只发客户端）避免刷色时触发邻居更新 / 结构递归。
     */
    private void applyPalette(boolean formed) {
        StationKind kind = stationKind();
        if (kind == null) {
            return;
        }
        MachineSpec spec = MachineSpecs.byId(kind.blockId());
        if (spec == null || this.level == null) {
            return;
        }
        MachinePalette.Palette palette = formed
                ? paletteFor(kind) : MachinePalette.Palette.NEUTRAL;
        int machineFacing = machineFacing();
        for (int cell = 0; cell < spec.cellCount(); cell++) {
            int[] o = spec.worldOffset(cell, machineFacing);
            BlockPos p = this.worldPosition.offset(o[0], o[1], o[2]);
            if (!this.level.isLoaded(p)) {
                continue;
            }
            BlockState there = this.level.getBlockState(p);
            if (there.getBlock() instanceof MachineConsoleBlock
                    && there.hasProperty(MachineConsoleBlock.PALETTE)) {
                if (there.getValue(MachineConsoleBlock.PALETTE) != palette) {
                    this.level.setBlock(p, there.setValue(MachineConsoleBlock.PALETTE, palette),
                            Block.UPDATE_CLIENTS);
                }
                continue;
            }
        }
    }

    /** 每台机器的成型材质：重工业炉用钢，洁净/电子工位用洁净白。 */
    private static MachinePalette.Palette paletteFor(StationKind kind) {
        return switch (kind) {
            case ZONE_REFINER, CRYSTAL_PULLER, ARC_FURNACE ->
                    MachinePalette.Palette.STEEL;
            default -> MachinePalette.Palette.CLEAN;
        };
    }

    /** @return 结构是否成型（非结构站恒 {@code true}） */
    public boolean isStructureFormed() {
        return !requiresStructure() || this.structureFormed;
    }

    /** @return 载入后是否已得到一次结论性判定（非结构站恒 {@code true}） */
    public boolean structureValidated() {
        return !requiresStructure() || this.structureValidated;
    }

    /** @return 未成型时对不上的格子号（副本） */
    public int[] structureMismatch() {
        return this.structureMismatch.clone();
    }

    /** @return 对不上的格子数 */
    public int structureMismatchCount() {
        return this.structureMismatch.length;
    }

    /** 整机水平朝向（控制器 {@code FACING} 的下标，0..3）。 */
    private int machineFacing() {
        BlockState s = getBlockState();
        if (s.hasProperty(ProcessStationBlock.FACING)) {
            return PoolGeometry.facingIndexFrom2D(
                    s.getValue(ProcessStationBlock.FACING).get2DDataValue());
        }
        return MachineSpec.NORTH;
    }

    /**
     * <b>扳手右键控制器</b>（只在服务端调）。
     * <ul>
     *   <li><b>已成型</b> ⇒ 拆解：退回未成型，结构件与控制器都保留；</li>
     *   <li><b>未成型</b> ⇒ 立即核对并报缺（相对控制器的 {@code (dx,dy,dz)} + 期望件）。</li>
     * </ul>
     * 不转向（换朝向 = 拆了重放控制器）。
     */
    public void onWrenched(Player player) {
        StationKind kind = stationKind();
        if (kind == null) {
            return;
        }
        // 🔴 2026-11-26：19 站（含两台竖炉）统一走 MachineSpec 报缺 / 拆解。
        onWrenchedMachineSpec(player, kind);
    }

    /**
     * 17 个单方块工位的扳手：未成型报缺 / 已成型拆解（两台竖炉走上面的旧分支）。
     * <p>报缺只列前 8 格：相对控制器偏移 + 期望方块 id，足够玩家定位。
     */
    private void onWrenchedMachineSpec(Player player, StationKind kind) {
        MachineSpec spec = MachineSpecs.byId(kind.blockId());
        if (spec == null) {
            return;
        }
        String name = kind.blockId();
        if (this.structureFormed) {
            applyFormed(false);
            player.displayClientMessage(Component.literal(
                            name + "已拆解：退回未成型，机身保留")
                    .withStyle(ChatFormatting.GOLD), false);
            return;
        }
        MachineSpec.Result r = runMachineSpecValidation();
        if (r == null) {
            player.displayClientMessage(Component.literal(
                            name + "：附近区块未加载，暂时读不全")
                    .withStyle(ChatFormatting.GRAY), false);
            return;
        }
        if (r.formed()) {
            player.displayClientMessage(Component.literal(name + "已成型：结构齐了")
                    .withStyle(ChatFormatting.GREEN), false);
            return;
        }
        int[] bad = r.mismatchCells();
        int facing = machineFacing();
        StringBuilder sb = new StringBuilder();
        sb.append(name).append("未成型：还有 ").append(bad.length).append(" 格不对");
        int shown = Math.min(bad.length, 8);
        for (int i = 0; i < shown; i++) {
            int cell = bad[i];
            int[] o = spec.worldOffset(cell, facing);
            sb.append('\n').append("  相对(控制器) ")
                    .append(o[0]).append(',').append(o[1]).append(',').append(o[2])
                    .append(" 需要 ").append(displayId(spec.expectedId(cell)));
        }
        if (bad.length > shown) {
            sb.append('\n').append("  …还有 ").append(bad.length - shown).append(" 格");
        }
        player.displayClientMessage(Component.literal(sb.toString())
                .withStyle(ChatFormatting.RED), false);
    }

    /** 完整 id → 短名（报缺文案用；空气给“空气”）。 */
    private static String displayId(String fullId) {
        if (fullId == null) {
            return "";
        }
        if (MachineSpec.AIR_ID.equals(fullId)) {
            return "空气";
        }
        int i = fullId.indexOf(':');
        return i < 0 ? fullId : fullId.substring(i + 1);
    }


    /**
     * <b>控制器被拆时把输入 / 输出格吐到世界里</b>（由 {@link ProcessStationBlock#onRemove} 调）。
     * <p>不吐的话，拆掉机器，槽里的东西静默消失（不掉落、不退还）。
     */
    public void dropContents() {
        if (this.level == null || this.level.isClientSide) {
            return;
        }
        for (int i = 0; i < this.input.getSlots(); i++) {
            dropSlot(this.input, i);
        }
        for (int i = 0; i < this.output.getSlots(); i++) {
            dropSlot(this.output, i);
        }
        // 芯片插槽（电子束直写）：拆机时同样吐出，避免静默吞掉芯片。
        dropSlot(this.chip, 0);
        // 输出满时锁定的 pending 产物尚未消耗输入 ⇒ 只清空缓存，不掉出（避免与输入重复）。
        this.pendingResults = null;
        // 直拉炉机内已装籽晶：拆机时吐回，避免静默吞掉玩家的籽晶。
        if (this.seedLoaded) {
            Containers.dropItemStack(this.level,
                    this.worldPosition.getX() + 0.5D,
                    this.worldPosition.getY() + 0.5D,
                    this.worldPosition.getZ() + 0.5D,
                    new ItemStack(ModFabItems.SEED_CRYSTAL.get()));
            this.seedLoaded = false;
        }
        setChanged();
    }

    private void dropSlot(ItemStackHandler handler, int slot) {
        ItemStack stack = handler.getStackInSlot(slot);
        if (stack.isEmpty()) {
            return;
        }
        Containers.dropItemStack(this.level,
                this.worldPosition.getX() + 0.5D,
                this.worldPosition.getY() + 0.5D,
                this.worldPosition.getZ() + 0.5D,
                stack.copy());
        handler.setStackInSlot(slot, ItemStack.EMPTY);
    }

    // ── 查配方 / 收料 / 结算 ──────────────────────────────────────────────

    /** @return 本方块对应的工位种类（方块被换掉时返回 null）。 */
    public StationKind stationKind() {
        return getBlockState().getBlock() instanceof ProcessStationBlock station
                ? station.kind(getBlockState())
                : null;
    }

    /**
     * FE 端子所在的面（侧别见 {@link StationKind#side()}）；应力站返回 {@code null}。
     *
     * @return 能接 FE 的那一面；没有 FE 端子时为 {@code null}
     */
    public Direction feFace() {
        return getBlockState().getBlock() instanceof ProcessStationBlock station
                ? station.feFace(getBlockState())
                : null;
    }

    /** 输入格的全部栈（拷贝成列表）。 */
    private List<ItemStack> inputStacks() {
        List<ItemStack> stacks = new ArrayList<>(this.input.getSlots());
        for (int i = 0; i < this.input.getSlots(); i++) {
            stacks.add(this.input.getStackInSlot(i));
        }
        return stacks;
    }

    /**
     * 手动路径的输入：{@code subjectSlot} 那一格是 subject，其余格是 items。
     *
     * @param kind        工位
     * @param subjectSlot subject 所在的输入格
     */
    private ProcessStationRecipe.Input manualInput(StationKind kind, int subjectSlot) {
        FluidStack fluid = this.tank.getFluid();
        int fluidKey = fluidKeyAmount(kind, fluid);
        int chipTierNow = chipTier();
        int selectedNow = effectiveSelectedTier();
        int slotCount = this.input.getSlots();
        ManualInputCache cache = this.manualInputCache;
        if (cache != null
                && cache.kind == kind
                && cache.subjectSlot == subjectSlot
                && cache.chipTier == chipTierNow
                && cache.selectedTier == selectedNow
                && cache.fluid == fluid.getFluid()
                && cache.fluidKeyAmount == fluidKey
                && cache.slots.length == slotCount
                && sameCachedInputs(cache.slots)) {
            return cache.input;
        }
        // 一次遍历直接拼出 others（不再先建全槽列表再拷贝 / 删格）。
        List<ItemStack> others = new ArrayList<>(slotCount);
        ItemStack subject = ItemStack.EMPTY;
        for (int i = 0; i < slotCount; i++) {
            ItemStack inSlot = this.input.getStackInSlot(i);
            if (i == subjectSlot) {
                if (inSlot.isEmpty()) {
                    continue;
                }
                subject = inSlot;
                // 🔴 同格重复配料：只拿走 1 件当 subject，余数留在原下标参与匹配。
                //    整槽删掉会让「2 个石英在 1 格」满足不了「石英 ×2」的配方。
                if (inSlot.getCount() > 1) {
                    others.add(inSlot.copyWithCount(inSlot.getCount() - 1));
                }
            } else {
                others.add(inSlot);
            }
        }
        ProcessStationRecipe.Input input = new ProcessStationRecipe.Input(kind, others,
                fluid, chipTierNow, subject, selectedNow);
        this.manualInputCache = new ManualInputCache(kind, subjectSlot, chipTierNow, selectedNow,
                fluid.getFluid(), fluidKey, snapshotInputSlots(), input);
        return input;
    }

    /**
     * <b>手动路径查配方</b>：逐格试「这一格当 subject」，第一个命中的就是答案。
     *
     * <p>这样同一份配方既能走传送带（subject = 带上物品），也能走手动（subject = 输入格）。
     */
    private ManualMatch findManualMatch(StationKind kind) {
        if (this.level == null) {
            return null;
        }
        RecipeManager manager = this.level.getRecipeManager();
        ResearchState researchState = this.level instanceof ServerLevel server
                ? ResearchSavedData.get(server).state() : null;
        int chipTierNow = chipTier();
        int selectedNow = effectiveSelectedTier();
        FluidStack tankFluid = this.tank.getFluid();
        int fluidKey = fluidKeyAmount(kind, tankFluid);
        int slotCount = this.input.getSlots();
        ManualRecipeCache cache = this.manualRecipeCache;
        if (cache != null
                && cache.recipeManager == manager
                && cache.researchState == researchState
                && (researchState == null || cache.doneSnapshot.equals(researchState.done()))
                && cache.kind == kind
                && cache.chipTier == chipTierNow
                && cache.selectedTier == selectedNow
                && cache.fluid == tankFluid.getFluid()
                && cache.fluidKeyAmount == fluidKey
                && cache.slots.length == slotCount
                && sameCachedInputs(cache.slots)) {
            return cache.match;
        }
        List<ItemStack> slots = inputStacks();
        ManualMatch found = null;
        for (int slot = 0; slot < slots.size(); slot++) {
            if (slots.get(slot).isEmpty()) {
                continue;
            }
            ProcessStationRecipe.Input in = manualInput(kind, slot);
            // 🔴 科研门禁（ResearchGate）：未解锁的配方视作不存在。
            var holder = ResearchRecipes.find(this.level, ModRecipes.PROCESS_STATION.get(), in);
            if (holder.isPresent()) {
                found = new ManualMatch(holder.get().value(), slot);
                break;
            }
        }
        this.manualRecipeCache = new ManualRecipeCache(manager, researchState,
                researchState == null ? Set.of() : Set.copyOf(researchState.done()),
                kind, chipTierNow, selectedNow, tankFluid.getFluid(), fluidKey,
                snapshotInputSlots(), found);
        return found;
    }

    /**
     * 插槽里的芯片<b>实际档位</b>（空槽 = 0）—— 用于显示 / 工具提示，
     * <b>不</b>是直写站的可写上限（那一个见 {@link #maxWritableTier()}，芯片 +1）。
     *
     * @return 0..3
     */
    public int chipTier() {
        int raw = chipTierRaw();
        return raw < 0 ? 0 : raw;
    }

    /**
     * 插槽里的芯片档位<b>原值</b>。
     *
     * @return 0..3；空槽 / 非芯片 = -1
     */
    public int chipTierRaw() {
        ItemStack c = this.chip.getStackInSlot(0);
        if (c.isEmpty()) {
            return -1;
        }
        return ModLithoItems.tierOfChip(c);
    }

    /**
     * <b>当前芯片能写到的最高档</b> —— 芯片实际档位 <b>+1</b>（夹到 1μm）。
     *
     * <p>🔴 <b>为什么不是芯片本档</b>：设计稿原表「6μm 芯片产 6μm 掩模版」与
     * 「6μm 芯片必须先用 6μm 掩模版曝光」互相矛盾 —— 只夹到本档会让玩家永远
     * 卡在 10μm，6/3/1μm 不可达。因此规则改为「芯片解锁到<b>下一档</b>」：
     * <ul>
     *   <li>空槽（{@link #chipTierRaw()} &lt; 0）⇒ 0（只能写 10μm，保住首块手搓掩模）；</li>
     *   <li>10μm 芯片 ⇒ 1（可写 10/6）；</li>
     *   <li>6μm 芯片 ⇒ 2（可写 10/6/3）；</li>
     *   <li>3μm / 1μm 芯片 ⇒ 3（可写全部档）。</li>
     * </ul>
     *
     * @return 可写最高档 0..3
     * @see LithographyProcess#writableTierCap(int)
     */
    public int maxWritableTier() {
        return LithographyProcess.writableTierCap(chipTierRaw());
    }

    /**
     * <b>实际生效</b>的 EBEAM 档位。
     *
     * <ul>
     *   <li>{@code selectedTier < 0}（默认）⇒ 取 {@link #maxWritableTier()}；</li>
     *   <li>{@code selectedTier > maxWritableTier()} ⇒ 夹到可写档。</li>
     * </ul>
     *
     * <p>注意 cap 用的是 {@link #maxWritableTier()}（芯片 +1），
     * <b>不是</b> {@link #chipTier()}（芯片本档）—— 否则 6/3/1μm 永远不可达。
     *
     * @return 0..3
     */
    public int effectiveSelectedTier() {
        int cap = maxWritableTier();
        if (this.selectedTier < 0) {
            return cap;
        }
        return Math.min(this.selectedTier, cap);
    }

    /** @return 玩家选中的档位原值（-1 = 自动取 {@link #maxWritableTier()}） */
    public int getSelectedTier() {
        return this.selectedTier;
    }

    /**
     * GUI 按钮调用：设置 EBEAM 目标档位。
     *
     * @param tier -1..3（越界自动夹）
     */
    public void setSelectedTier(int tier) {
        this.selectedTier = Math.max(-1, Math.min(LithographyProcess.TIER_COUNT - 1, tier));
        setChanged();
        sendData();   // 同一格的其他观看者 / BER 立刻看到新档位
    }

    /** @return 芯片槽里那一叠（客户端读用于画耐久条） */
    public ItemStack getChipStack() {
        return this.chip.getStackInSlot(0);
    }

    /** @return 输入流体罐（菜单 / 屏幕读数） */
    public FluidTank getTank() {
        return this.tank;
    }

    /** @return 蓄电罐（菜单 / 屏幕读数） */
    public MachineEnergyStorage getEnergy() {
        return this.energy;
    }

    /**
     * 结算一次手动循环。
     *
     * @return 是否真的结算了（输出放不下时返回 false，进度停在满格）
     */
    private boolean finish(StationKind kind, ManualMatch match) {
        ProcessStationRecipe recipe = match.recipe();
        ProcessStationRecipe.Input in = manualInput(kind, match.subjectSlot());

        // ① 决定产物：其它 17 站按配方 chance；两台竖炉不进入本方法。
        //    输出满时只掷一次骰并锁定（pendingResults），避免每 tick 重掷导致成功/失败抖动。
        if (this.pendingResults == null) {
            List<ItemStack> rolled = completionResults(kind, recipe, in);
            List<ItemStack> cached = new ArrayList<>(rolled.size());
            for (ItemStack stack : rolled) {
                cached.add(stack.copy());
            }
            this.pendingResults = cached;
            setChanged();
        }
        List<ItemStack> results = this.pendingResults;

        // ② 干跑：所有产物都放得下才真结算（放不下就停在满进度，不吞料）。
        if (!canInsertAll(results)) {
            return false;
        }

        // ③ 扣全部 ingredients（含 subject）、排流体、扣芯片耐久。
        consumeIngredients(recipe.ingredients());
        drainFluid(recipe);
        if (kind == StationKind.EBEAM) {
            damageChip();
        }

        // ④ 塞产物（failureStacks 可能为空：失败且无 fail_result ⇒ 什么都没有）。
        for (ItemStack result : results) {
            insertOutput(result);
        }
        this.pendingResults = null;
        return true;
    }

    /** 排掉这次配方要求的流体。 */
    private void drainFluid(ProcessStationRecipe recipe) {
        if (recipe.fluid().isEmpty()) {
            return;
        }
        int mb = StationBalance.fluidMbOf(recipe.station());
        if (mb > 0) {
            this.tank.drain(mb, IFluidHandler.FluidAction.EXECUTE);
        }
    }

    /**
     * 输出格是否放得下清单里的<b>全部</b>产物。
     *
     * <p>🔴 复制<b>真实输出格</b>成纯列表后逐条 {@link StationOutputMerge#canFit}，
     * 并且每次都把已模拟放入的产物 {@link StationOutputMerge#merge} 进副本
     * （否则两条产物各自「放得下」、合起来放不下时会静默丢第二条）。
     * <b>不用</b> {@code new ItemStackHandler(...)} 干跑：那个默认
     * {@code isItemValid=true}，与只出不进的真实输出格口径不一致。
     */
    private boolean canInsertAll(List<ItemStack> results) {
        List<ItemStack> sim = outputStacks();
        for (ItemStack result : results) {
            if (!StationOutputMerge.canFit(sim, result)) {
                return false;
            }
            StationOutputMerge.merge(sim, result);
        }
        return true;
    }

    /** 输出格快照（拷贝成可变列表；只读，不碰真实库存）。 */
    private List<ItemStack> outputStacks() {
        List<ItemStack> stacks = new ArrayList<>(this.output.getSlots());
        for (int i = 0; i < this.output.getSlots(); i++) {
            stacks.add(this.output.getStackInSlot(i).copy());
        }
        return stacks;
    }

    /**
     * 往输出格塞一份产物（调用前必须已通过 {@link #canInsertAll}）。
     *
     * <p>🔴 走 {@link StationOutputMerge#merge} + {@code setStackInSlot}，
     * <b>不走</b> {@code insertItem}：输出格的 {@code isItemValid} 恒为
     * {@code false}（挡自动化），而 {@code insertItem} 第一步就查它 ⇒
     * 机器自己也会被拒，产物静默消失。
     */
    private boolean insertOutput(ItemStack stack) {
        List<ItemStack> slots = outputStacks();
        if (!StationOutputMerge.merge(slots, stack)) {
            return false;
        }
        for (int i = 0; i < this.output.getSlots(); i++) {
            this.output.setStackInSlot(i, slots.get(i));
        }
        return true;
    }

    /**
     * 按配方条件贪心消耗输入（每种 1 件）。
     *
     * <p>🔴 <b>按数量</b>而不是按槽位：同一个槽里的 2 个石英可以连续满足
     * 「石英 + 石英」两条同种 ingredient（配合 {@code hasAllIngredients} 的
     * 数量口径）。
     */
    private void consumeIngredients(List<Ingredient> needs) {
        int[] remaining = new int[this.input.getSlots()];
        for (int i = 0; i < this.input.getSlots(); i++) {
            ItemStack stack = this.input.getStackInSlot(i);
            remaining[i] = stack.isEmpty() ? 0 : stack.getCount();
        }
        for (Ingredient need : needs) {
            for (int i = 0; i < this.input.getSlots(); i++) {
                if (remaining[i] <= 0) {
                    continue;
                }
                ItemStack stack = this.input.getStackInSlot(i);
                if (!stack.isEmpty() && need.test(stack)) {
                    this.input.extractItem(i, 1, false);
                    remaining[i]--;
                    break;
                }
            }
        }
    }

    // ── 手动交互（方块类 / 菜单调用）──────────────────────────────────────

    /**
     * 往输入格塞 1 件（右键）。
     *
     * @param stack 手里那一叠（调用方负责在成功后 shrink 1）
     * @return 是否塞进去了
     */
    public boolean insertOne(ItemStack stack) {
        if (stack.isEmpty()) {
            return false;
        }
        ItemStack one = stack.copyWithCount(1);
        for (int i = 0; i < this.input.getSlots(); i++) {
            if (this.input.insertItem(i, one, true).isEmpty()) {
                this.input.insertItem(i, one, false);
                return true;
            }
        }
        return false;
    }

    /**
     * 往<b>芯片插槽</b>塞一枚芯片（直写工位右键）。
     *
     * @param stack 手里那一叠（调用方负责在成功后 shrink 1）
     * @return 是否塞进去了
     */
    public boolean insertChip(ItemStack stack) {
        if (!ModLithoItems.isChip(stack)) {
            return false;
        }
        ItemStack one = stack.copyWithCount(1);
        if (this.chip.insertItem(0, one, true).isEmpty()) {
            this.chip.insertItem(0, one, false);
            setChanged();
            return true;
        }
        return false;
    }

    /**
     * 把芯片插槽里的芯片还给玩家（潜行空手右键）。
     *
     * @param player 玩家
     * @return 是否搬动了
     */
    public boolean extractChipTo(Player player) {
        ItemStack c = this.chip.getStackInSlot(0);
        if (c.isEmpty()) {
            return false;
        }
        if (!player.getInventory().add(c.copy())) {
            return false;
        }
        this.chip.setStackInSlot(0, ItemStack.EMPTY);
        setChanged();
        return true;
    }

    /**
     * 扣 {@link LithographyBalance#CHIP_DURABILITY_PER_RETICLE} 点芯片耐久（每产出一块掩模版）。
     * <p>耐久用尽 ⇒ 芯片报废、槽位清空（与机床磨穿刀具同口径）。
     */
    private void damageChip() {
        ItemStack c = this.chip.getStackInSlot(0);
        if (c.isEmpty()) {
            return;
        }
        if (c.isDamageableItem()) {
            int next = c.getDamageValue() + LithographyBalance.CHIP_DURABILITY_PER_RETICLE;
            if (next >= c.getMaxDamage()) {
                this.chip.setStackInSlot(0, ItemStack.EMPTY);
            } else {
                c.setDamageValue(next);
                this.chip.setStackInSlot(0, c);
            }
        } else {
            // 数据包塞进来的无耐久「芯片」：用一次就报废，避免无限白嫖。
            this.chip.setStackInSlot(0, ItemStack.EMPTY);
        }
        setChanged();
    }

    /**
     * 把输出格搬到玩家背包（<b>GUI 的「取出全部产物」按钮</b>走这里；
     * 潜行空手已改为取芯片，见 {@code ProcessStationBlock}）。
     *
     * @param player 玩家
     * @return 是否搬动了至少一件
     */
    public boolean extractOutputsTo(Player player) {
        boolean moved = false;
        for (int i = 0; i < this.output.getSlots(); i++) {
            ItemStack stack = this.output.getStackInSlot(i);
            if (stack.isEmpty()) {
                continue;
            }
            if (player.getInventory().add(stack.copy())) {
                this.output.setStackInSlot(i, ItemStack.EMPTY);
                moved = true;
            }
        }
        if (moved) {
            setChanged();
        }
        return moved;
    }

    // ── 能力 getter（ModBlockCapabilities / 菜单调用）──────────────────────

    public IItemHandler getItemHandler(Direction side) {
        return exposedItems();
    }

    /**
     * <b>自动化可见的物品能力</b>。
     *
     * <p>🔴 芯片槽只对 EBEAM 暴露：普通工位的漏斗 / 机械臂如果能看到那个槽，
     * 就能往里面塞任意物品 / 把芯片抽走，绕过 GUI 的 {@code mayPlace}。
     * 菜单仍用 {@link #inputHandler()} / {@link #outputHandler()} /
     * {@link #chipHandler()} 直接访问三组槽。
     *
     * @return EBEAM → 输入 + 输出 + 芯片；其它站 → 输入 + 输出
     */
    public IItemHandler exposedItems() {
        return stationKind() == StationKind.EBEAM ? this.items : this.ioItems;
    }

    /**
     * <b>流体能力</b>（兼容旧调用）：等价于 {@link #getFluidPortCapability(MachineRole)}
     * 的 {@link MachineRole#FLUID_IN} 视图 —— 只进不出、只收本站配方需要的流体。
     */
    public IFluidHandler getFluidHandler(Direction side) {
        return getFluidPortCapability(MachineRole.FLUID_IN);
    }

    /**
     * <b>标准流体 / 气体端口视图（按角色窄化，2026-12-29 GAP-1）</b>。
     *
     * <ul>
     *   <li>{@link MachineRole#FLUID_IN} → {@link #fluidInPort}：只收本站配方
     *       {@code fluid} 字段声明过的原料（液体 / 气体共用唯一 {@link #tank}），
     *       {@code drain} 恒空（输入口只进不出）；</li>
     *   <li>{@link MachineRole#FLUID_OUT} → {@code null}：工位没有任何流体/气体产出，
     *       不接能力（同 GAP-3「不吃这种动力的端口不接能力」口径）。</li>
     * </ul>
     *
     * @param role 端口角色（来自布局表反查）
     * @return 对应视图；本工位没有该角色的罐 ⇒ {@code null}
     */
    public IFluidHandler getFluidPortCapability(MachineRole role) {
        if (role == MachineRole.FLUID_IN) {
            return this.fluidInPort;
        }
        return null;
    }

    /**
     * <b>标准气体端口视图（machine_gas_port 的 GAS 格用）</b>：与液体口共用同一只
     * {@link #tank} 和同一张配方流体过滤表（本站气体原料 = 配方 {@code fluid} 字段），
     * 只进不出（{@code drain} 恒空；工位不产气）。
     */
    public IFluidHandler getGasPortCapability() {
        return getFluidPortCapability(MachineRole.FLUID_IN);
    }

    /**
     * <b>该流体 / 气体是不是本站某条配方需要的原料</b>（{@code fluid} 字段命中；
     * 没有配方需要 ⇒ 拒收）。按 {@code RecipeManager} 的配方表视图缓存，{@code /reload} 后重建。
     */
    public boolean acceptsFluid(FluidStack stack) {
        if (stack == null || stack.isEmpty()) {
            return false;
        }
        ensureStationFluidFilter();
        return this.acceptedStationFluids.contains(stack.getFluid());
    }

    /** 刷新「本站配方需要的流体」过滤集（液体 / 气体共用唯一 tank）。 */
    private void ensureStationFluidFilter() {
        if (this.level == null) {
            return;
        }
        RecipeManager manager = this.level.getRecipeManager();
        Object version = manager.getRecipes();
        if (version == this.fluidFilterVersion) {
            return;
        }
        this.fluidFilterVersion = version;
        StationKind kind = stationKind();
        if (kind == null) {
            this.acceptedStationFluids = Set.of();
            return;
        }
        Set<Fluid> accepted = new HashSet<>();
        for (RecipeHolder<ProcessStationRecipe> holder
                : manager.getAllRecipesFor(ModRecipes.PROCESS_STATION.get())) {
            ProcessStationRecipe recipe = holder.value();
            if (recipe.station() == kind) {
                recipe.fluid().ifPresent(accepted::add);
            }
        }
        this.acceptedStationFluids = Set.copyOf(accepted);
    }

    /**
     * <b>工位流体 / 气体输入口视图</b>（只进不出、按配方过滤）：同一本账 = {@link #tank}，
     * 不复制、不另存。
     */
    private final class FluidInputPortView implements IFluidHandler {

        @Override
        public int getTanks() {
            return 1;
        }

        @Override
        public FluidStack getFluidInTank(int tank) {
            return tank == 0 ? ProcessStationBlockEntity.this.tank.getFluid() : FluidStack.EMPTY;
        }

        @Override
        public int getTankCapacity(int tank) {
            return tank == 0 ? ProcessStationBlockEntity.this.tank.getCapacity() : 0;
        }

        @Override
        public boolean isFluidValid(int tank, FluidStack stack) {
            return tank == 0 && acceptsFluid(stack);
        }

        @Override
        public int fill(FluidStack resource, FluidAction action) {
            if (resource == null || resource.isEmpty() || !acceptsFluid(resource)) {
                return 0;
            }
            return ProcessStationBlockEntity.this.tank.fill(resource, action);
        }

        @Override
        public FluidStack drain(FluidStack resource, FluidAction action) {
            return FluidStack.EMPTY;   // 输入口只进不出
        }

        @Override
        public FluidStack drain(int maxDrain, FluidAction action) {
            return FluidStack.EMPTY;   // 输入口只进不出
        }
    }

    public IEnergyStorage getEnergyStorage() {
        return this.energy;
    }

    /**
     * 输入格句柄 —— <b>只给菜单 {@code Slot} 用</b>（{@code IItemHandler} 没有
     * {@code setStackInSlot}，槽位却需要）。自动化请走 {@link #getItemHandler}。
     */
    public ItemStackHandler inputHandler() {
        return this.input;
    }

    /** 输出格句柄（只给菜单 Slot 用，理由同 {@link #inputHandler}）。 */
    public ItemStackHandler outputHandler() {
        return this.output;
    }

    /** 芯片槽句柄（只给菜单 Slot 用，理由同 {@link #inputHandler}）。 */
    public ItemStackHandler chipHandler() {
        return this.chip;
    }

    /**
     * <b>通用端口视图</b>：把一组槽按一个方向暴露给外部（输入只插 / 输出只抽）。
     * <p>与 pilot 的单槽 {@code SlotView} 同一个语义，只是这里覆盖整组输入 / 输出格。
     */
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
            return this.insertAllowed ? this.handler.insertItem(slot, stack, simulate) : stack;
        }

        @Override
        public ItemStack extractItem(int slot, int amount, boolean simulate) {
            return this.insertAllowed ? ItemStack.EMPTY
                    : this.handler.extractItem(slot, amount, simulate);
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

    // ── 应力 / 读数 ───────────────────────────────────────────────────────

    /** @return 本格是不是 HYBRID（两台竖炉；控制器上没有动力口，转速在基座端口）。 */
    private boolean isHybridStation() {
        StationKind kind = stationKind();
        return kind != null && kind.isHybrid();
    }

    /**
     * <b>本台的应力源</b> —— 新布局里的 {@code machine_stress_port} 的 BE。
     *
     * <p>🔴 2026-11-26：两台竖炉切到 MachineSpec 后，应力格由布局表的
     * {@link MachineRole#STRESS} 角色反查；世界坐标用
     * {@link MachineSpec#worldOffset(int, int)} 按整机朝向旋转。
     * 控制器本身不联网（{@code hasShaftTowards} 恒 false），转速 / 过载态从端口读。
     *
     * <p>🔴 2026-12-29（BUG-1）：所有吃应力的站（KINETIC 与 HYBRID）都走这个端口。
     * v5 布局里 KINETIC 工位控制器的轴面正对的是 {@code v5k_deck_*} 结构格（接不到轴），
     * 唯一进 Create 网络的格子就是 {@code machine_stress_port}；若只让 HYBRID 读端口，
     * KINETIC 工位会收得进 SU 但永远 0 转速。纯 FE 站（{@code !acceptsKinetic()}）
     * 没有应力需求，仍返回 {@code null}。
     *
     * @return 端口 BE；不吃应力 / 未放端口 / 区块未加载 ⇒ {@code null}
     */
    public MachineStressPortBlockEntity stressPort() {
        StationKind kind = stationKind();
        if (kind == null || !kind.acceptsKinetic() || this.level == null) {
            return null;
        }
        MachineSpec spec = spec();
        int cell = spec.findCellByRole(MachineRole.STRESS);
        if (cell < 0) {
            return null;
        }
        int[] o = spec.worldOffset(cell, machineFacing());
        BlockPos portPos = this.worldPosition.offset(o[0], o[1], o[2]);
        return this.level.getBlockEntity(portPos) instanceof MachineStressPortBlockEntity port
                ? port : null;
    }

    /**
     * <b>本台实际吃到的转速</b>（RPM，有符号）。
     * <p>有应力端口（KINETIC 工位 / HYBRID 竖炉）⇒ 端口的 {@code getSpeed()}；
     * HYBRID 端口缺失 ⇒ 0（视为无动力）。不吃应力 / 无端口的站回落到自己
     * （{@code KineticBlockEntity}）的转速（保持单块旧行为）。
     */
    public float kineticSpeed() {
        MachineStressPortBlockEntity port = stressPort();
        if (port != null) {
            return port.getSpeed();
        }
        if (isHybridStation()) {
            return 0.0F;
        }
        return getSpeed();
    }

    /**
     * <b>本台实际吃到的过载态</b>。
     * <p>有应力端口 ⇒ 端口的 {@code isOverStressed()}（端口缺失视为不过载，
     * 但 {@link #kineticSpeed()} 会给 0 ⇒ 动力判据仍为 false）；其余站 ⇒ 自己。
     */
    public boolean kineticOverStressed() {
        MachineStressPortBlockEntity port = stressPort();
        if (port != null) {
            return port.isOverStressed();
        }
        if (isHybridStation()) {
            return false;
        }
        return isOverStressed();
    }

    /**
     * <b>相位渲染用的动力学 BE</b>：有应力端口返回端口（转速在它身上），
     * 其余站返回自己。籽晶杆自转 / 渲染器取 {@code getAngleForBe} 时用它，
     * 而不是控制器（控制器 {@code getSpeed()} 恒 0）。
     */
    public KineticBlockEntity kineticSource() {
        MachineStressPortBlockEntity port = stressPort();
        if (port != null) {
            return port;
        }
        return this;
    }

    @Override
    public float calculateStressApplied() {
        // 单动力应力站占一份（数值的唯一真值点：端口 BE 的 calculateStressApplied
        // 反查控制器取这里的结果）；两台竖炉的应力记在基座 machine_stress_port 的网络上
        // （由那个 BE 返回 STRESS_SU），控制器 HYBRID 返回 0，避免双份。
        // v5 布局里 KINETIC 工位控制器的轴面正对结构格（v5k_deck_*）而不接轴，
        // 控制器自身不在 Create 网络里，所以这里返回 STRESS_SU 只被应力端口计一次。
        StationKind kind = stationKind();
        if (kind == null) {
            return 0.0F;
        }
        if (kind.isHybrid()) {
            return 0.0F;
        }
        return kind.acceptsKinetic() ? StationBalance.STRESS_SU : 0.0F;
    }

    /**
     * 2026-12-29 GAP-3：本台是否吃 Create 应力 —— 决定 {@code machine_stress_port}
     * 是否接轴 / 记 SU。纯 FE 站（{@link StationKind.PowerKind#ENERGY}）返回 {@code false}
     * ⇒ 应力口不接轴、0 SU（不再空转）。
     */
    @Override
    public boolean usesStress() {
        StationKind kind = stationKind();
        return kind != null && kind.acceptsKinetic();
    }

    @Override
    public boolean addToGoggleTooltip(List<Component> tooltip, boolean isPlayerSneaking) {
        StationKind kind = stationKind();
        if (kind == null) {
            return false;
        }
        tooltip.add(Component.translatable(kind.langKey()));
        // 动力端口提示（与物品 tooltip / GUI 标题同一组语言键）。
        if (kind.isHybrid()) {
            tooltip.add(Component.translatable("tooltip.unit_operations.station.power.hybrid")
                    .withStyle(ChatFormatting.LIGHT_PURPLE));
            // 两路都在底盘基座：端口提示走 kind.portLangKey()（区域炉 / 直拉炉各用 per-kind 短键；
            // 不再有控制器上的 FE 面行）。
            tooltip.add(Component.translatable(kind.portLangKey())
                    .withStyle(ChatFormatting.GOLD));
        } else {
            boolean kinetic = kind.acceptsKinetic();
            tooltip.add(Component.translatable(kinetic
                            ? "tooltip.unit_operations.station.power.kinetic"
                            : "tooltip.unit_operations.station.power.energy")
                    .withStyle(kinetic ? ChatFormatting.GOLD : ChatFormatting.AQUA));
            tooltip.add(Component.translatable(kind.portLangKey())
                    .withStyle(ChatFormatting.GRAY));
        }
        // 两台竖炉：物理读数两行（施工图 §4.6）；其它 17 站仍是进度 / 运行两行。
        if (isFurnaceKind(kind)) {
            addFurnaceGoggleLines(tooltip, kind);
        } else {
            tooltip.add(Component.translatable("tooltip.unit_operations.station.progress",
                    this.progress, StationBalance.ticksOf(kind)));
            tooltip.add(Component.translatable(this.powered
                    ? "tooltip.unit_operations.station.running"
                    : "tooltip.unit_operations.station.idle"));
        }
        // 🔴 结构状态行：只加在两台竖炉上（其它 17 站一个字不变）。
        if (kind.requiresStructure()) {
            String status;
            ChatFormatting style;
            if (!this.structureValidated) {
                status = "待核对（区块未加载）";
                style = ChatFormatting.GRAY;
            } else if (this.structureFormed) {
                status = "已成型";
                style = ChatFormatting.GREEN;
            } else {
                status = "未成型（缺 " + this.structureMismatch.length + " 格）";
                style = ChatFormatting.RED;
            }
            tooltip.add(Component.literal("结构: ")
                    .withStyle(ChatFormatting.GRAY)
                    .append(Component.literal(status).withStyle(style)));
            if (this.structureValidated && !this.structureFormed
                    && this.structureMismatch.length > 0) {
                MachineSpec spec = spec();
                int cell = this.structureMismatch[0];
                int[] o = spec.worldOffset(cell, machineFacing());
                tooltip.add(Component.literal("第一处: 相对控制器 ("
                                + o[0] + "," + o[1] + "," + o[2] + ") 需要 "
                                + displayId(spec.expectedId(cell)))
                        .withStyle(ChatFormatting.DARK_RED));
            }
        }
        if (kind.acceptsEnergy()) {
            tooltip.add(Component.translatable("tooltip.unit_operations.station.energy",
                    this.energy.stored(), StationBalance.ENERGY_CAPACITY));
        }
        int mb = StationBalance.fluidMbOf(kind);
        if (mb > 0) {
            tooltip.add(Component.translatable("tooltip.unit_operations.station.tank",
                    this.tank.getFluidAmount(), this.tank.getCapacity()));
        }
        if (kind == StationKind.EBEAM) {
            ItemStack c = this.chip.getStackInSlot(0);
            if (c.isEmpty()) {
                tooltip.add(Component.translatable("tooltip.unit_operations.station.chip.none"));
            } else {
                tooltip.add(Component.translatable("tooltip.unit_operations.station.chip",
                        c.getHoverName(), c.getMaxDamage() - c.getDamageValue()));
            }
            tooltip.add(Component.translatable("tooltip.unit_operations.station.chip.tier",
                    LithographyProcess.micronLabel(effectiveSelectedTier())));
        }
        return true;
    }

    /**
     * <b>两台竖炉的护目镜读数</b>（施工图 §4.6；与 GUI 同一组 getter）。
     *
     * <ul>
     *   <li>区域炉：{@code 熔区 62% · 道次 2/3 · 纯度 71% · 32–64 RPM · 维护 1}</li>
     *   <li>直拉炉：{@code 晶长 64/100 · 熔体 2 · 品质 58% · 32–64 RPM · 维护 1}</li>
     * </ul>
     */
    private void addFurnaceGoggleLines(List<Component> tooltip, StationKind kind) {
        int bandMin = StationBalance.RPM_BAND_MIN;
        int bandMax = StationBalance.RPM_BAND_MAX;
        String line = kind == StationKind.ZONE_REFINER
                ? String.format("熔区 %d%% · 道次 %d/%d · 纯度 %d%% · %d–%d RPM · 维护 %d",
                        Math.round(this.ringPos * 100.0F), this.passes,
                        StationBalance.ZONE_PASSES, Math.round(this.purity * 100.0D),
                        bandMin, bandMax, this.maintenance)
                : String.format("晶长 %d/%d · 熔体 %d · 品质 %d%% · %d–%d RPM · 维护 %d",
                        this.crystalLength, StationBalance.CRYSTAL_TARGET_LENGTH,
                        this.meltUnits, Math.round(this.crystalQuality * 100.0D),
                        bandMin, bandMax, this.maintenance);
        tooltip.add(Component.literal(line)
                .withStyle(kind == StationKind.ZONE_REFINER
                        ? ChatFormatting.GOLD : ChatFormatting.AQUA));
        String status = furnaceStatus(kind);
        ChatFormatting style = this.structureValidated && this.structureFormed
                && (this.powered || this.zoneReady || this.bouleReady)
                ? ChatFormatting.GREEN : ChatFormatting.RED;
        tooltip.add(Component.literal("状态: " + status).withStyle(style));
    }

    /**
     * 明确原因（未成型 / 缺应力 / 缺电 / 缺料 / 待切端 / 待收获 / 加热中 / 生长中）。
     *
     * <p>双门按「应力门 → FE 门」分别报，玩家一眼能看出该接应力口还是该供电。2026-12-31 统一为应力口径：
     * 应力门不再提 32 RPM，需求是 {@code StationBalance.STRESS_SU} SU（需接入应力口、不过载且确实在转）。
     */
    private String furnaceStatus(StationKind kind) {
        if (!this.structureValidated) {
            return "待核对（区块未加载）";
        }
        if (!this.structureFormed) {
            return "未成型（缺 " + this.structureMismatch.length + " 格）";
        }
        // 已完成、等待机身手势的状态优先：断电 / 断轴不应把「待切端 / 待收获」藏掉。
        if (kind == StationKind.ZONE_REFINER && this.zoneReady) {
            return "待切端";
        }
        if (kind == StationKind.CRYSTAL_PULLER && this.bouleReady) {
            return "待收获";
        }
        if (!this.furnaceKineticOk && !this.furnaceEnergyOk) {
            return "缺应力 + 缺电（需 " + (int) StationBalance.STRESS_SU + " SU 且 FE 加热）";
        }
        if (!this.furnaceKineticOk) {
            return "缺应力（需 " + (int) StationBalance.STRESS_SU + " SU；未接入或过载）";
        }
        if (!this.furnaceEnergyOk) {
            return "缺电（需 " + StationBalance.FURNACE_FE_PER_TICK + " FE/t）";
        }
        if (kind == StationKind.ZONE_REFINER) {
            if (!inputContains(ModLithoItems.SILICON_INGOT.get())) {
                return "缺料（硅锭）";
            }
            return "加热中";
        }
        if (!this.seedLoaded && !inputContains(ModFabItems.SEED_CRYSTAL.get())) {
            return "缺籽晶";
        }
        if (this.meltUnits <= 0
                && !inputContains(ModFabItems.PURIFIED_SILICON_INGOT.get())) {
            return "缺熔料";
        }
        return "生长中";
    }

    /** @return 这一 tick 是否在加工（BER 动画用） */
    public boolean isRunning() {
        return this.running;
    }

    /**
     * @return 进度读数（BER / GUI）
     * <ul>
     *   <li>两台竖炉：区域炉 {@code ringPos*1000}、直拉炉 {@code crystalLength}
     *       —— 让 {@link #syncProgressIfDue()} 能感知环 / 棒在动；</li>
     *   <li>传送带 HOLD 时读带上的镜像；其余读手动路径的已跑刻数。</li>
     * </ul>
     */
    public int getProgress() {
        StationKind kind = stationKind();
        if (kind == StationKind.ZONE_REFINER) {
            return Math.round(this.ringPos * 1000.0F);
        }
        if (kind == StationKind.CRYSTAL_PULLER) {
            return this.crystalLength;
        }
        return this.beltActive ? this.beltProgress : this.progress;
    }

    /** @return 进度分母（两台竖炉：区域炉 1000、直拉炉 100；其余为配方刻数） */
    public int getProgressMax() {
        StationKind kind = stationKind();
        if (kind == StationKind.ZONE_REFINER) {
            return 1000;
        }
        if (kind == StationKind.CRYSTAL_PULLER) {
            return StationBalance.CRYSTAL_TARGET_LENGTH;
        }
        if (this.beltActive && this.beltRequired > 0) {
            return this.beltRequired;
        }
        if (this.requiredTicks > 0) {
            return this.requiredTicks;
        }
        return kind == null ? 0 : StationBalance.ticksOf(kind);
    }

    /** @return 进度占比 0..1（BER 直接用，不必自己除） */
    public float getProgressFraction() {
        int max = getProgressMax();
        int done = getProgress();
        if (max <= 0 || done <= 0) {
            return 0.0F;
        }
        return Math.min(1.0F, (float) done / max);
    }

    /** 加工状态变化时立刻推给客户端（动画起停不能等节流）。 */
    private void setRunning(boolean value) {
        if (this.running == value) {
            return;
        }
        this.running = value;
        sendData();
    }

    /** 节流推送（最多每 {@link #SYNC_INTERVAL} 刻一包）。 */
    private void syncIfDue() {
        if (this.syncCooldown > 0) {
            this.syncCooldown--;
            return;
        }
        this.syncCooldown = SYNC_INTERVAL;
        sendData();
    }

    /**
     * 进度变化时<b>节流</b>推送（最多每 {@link #PROGRESS_SYNC_INTERVAL} 刻一包）。
     *
     * <p>🔴 不能只靠 {@code ContainerData}：它只发给开着界面的人，BER 读不到。
     */
    private void syncProgressIfDue() {
        int current = getProgress();
        if (current == this.lastSentProgress) {
            return;
        }
        if (this.progressSyncCooldown > 0) {
            this.progressSyncCooldown--;
            return;
        }
        this.progressSyncCooldown = PROGRESS_SYNC_INTERVAL;
        this.lastSentProgress = current;
        sendData();
    }

    // ── ContainerData（ProcessStationMenu 的数据槽）────────────────────────

    @Override
    public int getCount() {
        return DATA_COUNT;
    }

    @Override
    public int get(int index) {
        // 客户端只读镜像：真实字段由服务端维护；set 只在客户端同步包到达时被调。
        if (this.level != null && this.level.isClientSide) {
            return index >= 0 && index < DATA_COUNT ? this.syncedMirror[index] : 0;
        }
        StationKind kind = stationKind();
        boolean furnace = isFurnaceKind(kind);
        return switch (index) {
            case DATA_PROGRESS -> furnace
                    ? (kind == StationKind.ZONE_REFINER ? this.passes : this.meltUnits)
                    : getProgress();
            case DATA_REQUIRED -> furnace
                    ? (kind == StationKind.ZONE_REFINER
                            ? StationBalance.ZONE_PASSES
                            : StationBalance.CRYSTAL_TARGET_LENGTH)
                    : getProgressMax();
            case DATA_ENERGY -> this.energy.stored();
            case DATA_TANK -> this.tank.getFluidAmount();
            case DATA_SELECTED_TIER -> this.selectedTier;
            case DATA_CHIP_TIER -> maxWritableTier();
            case DATA_FLAGS -> (this.running ? FLAG_RUNNING : 0)
                    | (this.powered ? FLAG_POWERED : 0);
            case DATA_CONTROL -> !furnace ? 0
                    : (kind == StationKind.ZONE_REFINER
                            ? Math.round(this.ringPos * 100.0F)
                            : this.crystalLength);
            case DATA_QUALITY -> !furnace ? 0
                    : (int) Math.round((kind == StationKind.ZONE_REFINER
                            ? this.purity : this.crystalQuality) * 1000.0D);
            case DATA_MAINTENANCE -> this.maintenance;
            case DATA_MODE -> furnace ? furnaceModeBits(kind) : 0;
            case DATA_BAND_MIN -> StationBalance.RPM_BAND_MIN;
            case DATA_BAND_MAX -> StationBalance.RPM_BAND_MAX;
            case DATA_STRUCTURE -> structureState();
            case DATA_STRUCTURE_MISMATCH -> this.structureMismatch.length;
            case DATA_MANUAL_RUN -> this.manualRunEnabled ? 1 : 0;
            default -> 0;
        };
    }

    /** {@link #DATA_MODE} 的位：bit0 待切端 / 待收获，bit1 籽晶已装，bit2 已成型。 */
    private int furnaceModeBits(StationKind kind) {
        int bits = 0;
        boolean ready = kind == StationKind.ZONE_REFINER ? this.zoneReady : this.bouleReady;
        if (ready) {
            bits |= 1;
        }
        if (kind == StationKind.CRYSTAL_PULLER && this.seedLoaded) {
            bits |= 2;
        }
        if (this.structureFormed) {
            bits |= 4;
        }
        // 双门状态（bit3 轴 / bit4 FE），GUI 用来区分「缺轴 / 缺电」。
        if (this.furnaceKineticOk) {
            bits |= 8;
        }
        if (this.furnaceEnergyOk) {
            bits |= 16;
        }
        return bits;
    }

    @Override
    public void set(int index, int value) {
        if (index >= 0 && index < DATA_COUNT) {
            this.syncedMirror[index] = value;
        }
    }

    // ── 存档 ──────────────────────────────────────────────────────────────

    @Override
    protected void read(CompoundTag tag, HolderLookup.Provider registries, boolean clientPacket) {
        super.read(tag, registries, clientPacket);
        this.input.deserializeNBT(registries, tag.getCompound(KEY_INPUT));
        this.output.deserializeNBT(registries, tag.getCompound(KEY_OUTPUT));
        this.chip.deserializeNBT(registries, tag.getCompound(KEY_CHIP));
        if (tag.contains(KEY_PENDING_RESULTS)) {
            List<ItemStack> pending = new ArrayList<>();
            ListTag list = tag.getList(KEY_PENDING_RESULTS, Tag.TAG_COMPOUND);
            for (int i = 0; i < list.size(); i++) {
                ItemStack stack = ItemStack.parseOptional(registries, list.getCompound(i));
                if (!stack.isEmpty()) {
                    pending.add(stack);
                }
            }
            this.pendingResults = pending;
        } else {
            this.pendingResults = null;
        }
        this.tank.readFromNBT(registries, tag.getCompound(KEY_TANK));
        // 🔴 第一次读档时没有 Energy 键；不判空会 NPE（症状：放下就崩）。
        if (tag.contains(KEY_ENERGY)) {
            this.energy.deserializeNBT(registries, tag.get(KEY_ENERGY));
        }
        this.progress = tag.getInt(KEY_PROGRESS);
        this.powered = tag.getBoolean(KEY_POWERED);
        this.running = tag.getBoolean(KEY_RUNNING);
        this.manualRunEnabled = tag.contains(KEY_MANUAL_RUN)
                ? tag.getBoolean(KEY_MANUAL_RUN) : ManualRunControl.DEFAULT_ENABLED;
        this.selectedTier = tag.contains(KEY_SELECTED_TIER) ? tag.getInt(KEY_SELECTED_TIER) : -1;
        // 两台竖炉的物理状态（老存档没有这些键 ⇒ 全部从 0 / false 起）。
        this.ringPos = tag.contains(KEY_RING_POS) ? tag.getFloat(KEY_RING_POS) : 0.0F;
        this.ringDir = tag.contains(KEY_RING_DIR) ? tag.getInt(KEY_RING_DIR) : 1;
        if (this.ringDir != -1) {
            this.ringDir = 1;
        }
        this.passes = tag.getInt(KEY_PASSES);
        this.purity = FurnaceControl.clamp01(tag.getDouble(KEY_PURITY));
        this.zoneReady = tag.getBoolean(KEY_ZONE_READY);
        this.meltUnits = Math.max(0, tag.getInt(KEY_MELT_UNITS));
        this.crystalLength = Math.max(0, Math.min(StationBalance.CRYSTAL_TARGET_LENGTH,
                tag.getInt(KEY_CRYSTAL_LENGTH)));
        this.crystalQuality = FurnaceControl.clamp01(tag.getDouble(KEY_CRYSTAL_QUALITY));
        this.seedLoaded = tag.getBoolean(KEY_SEED_LOADED);
        this.bouleReady = tag.getBoolean(KEY_BOULE_READY);
        this.pullCarry = tag.getDouble(KEY_PULL_CARRY);
        this.maintenance = FurnaceControl.clampMaintenance(tag.getInt(KEY_MAINTENANCE));
        this.furnaceKineticOk = tag.getBoolean(KEY_FURNACE_KINETIC_OK);
        this.furnaceEnergyOk = tag.getBoolean(KEY_FURNACE_ENERGY_OK);
        // 结构检测状态：服务端读档后重新排队核对（不信任存档里的旧结论）；
        // 客户端从同步包读回 formed / mismatch，护目镜才看得到。
        this.structureFormed = tag.getBoolean(KEY_STRUCTURE_FORMED);
        this.structureValidated = tag.getBoolean(KEY_STRUCTURE_VALIDATED);
        int[] loadedMismatch = tag.getIntArray(KEY_STRUCTURE_MISMATCH);
        this.structureMismatch = loadedMismatch == null ? new int[0] : loadedMismatch;
        if (!clientPacket) {
            this.validateQueued = true;
            this.structureValidated = false;
        }
        // 运行期缓存不入档：读档后由 tick 重新查表。
        this.manualMatch = null;
        this.beltRecipeCache = null;
        this.manualInputCache = null;
        this.manualRecipeCache = null;
        this.recipeRecheck = 0;
        this.requiredTicks = 0;
        this.lastSentProgress = -1;   // 读档 / 收包后强制下一拍广播一次进度
    }

    @Override
    protected void write(CompoundTag tag, HolderLookup.Provider registries, boolean clientPacket) {
        super.write(tag, registries, clientPacket);
        tag.put(KEY_INPUT, this.input.serializeNBT(registries));
        tag.put(KEY_OUTPUT, this.output.serializeNBT(registries));
        tag.put(KEY_CHIP, this.chip.serializeNBT(registries));
        if (this.pendingResults != null) {
            ListTag pending = new ListTag();
            for (ItemStack stack : this.pendingResults) {
                if (!stack.isEmpty()) {
                    pending.add(stack.saveOptional(registries));
                }
            }
            tag.put(KEY_PENDING_RESULTS, pending);
        }
        tag.put(KEY_TANK, this.tank.writeToNBT(registries, new CompoundTag()));
        tag.put(KEY_ENERGY, this.energy.serializeNBT(registries));
        tag.putInt(KEY_PROGRESS, this.progress);
        tag.putBoolean(KEY_POWERED, this.powered);
        tag.putBoolean(KEY_RUNNING, this.running);
        tag.putBoolean(KEY_MANUAL_RUN, this.manualRunEnabled);
        tag.putInt(KEY_SELECTED_TIER, this.selectedTier);
        // 两台竖炉的物理状态（clientPacket 也写 ⇒ 护目镜 / BER 读得到客户端那一份）。
        tag.putFloat(KEY_RING_POS, this.ringPos);
        tag.putInt(KEY_RING_DIR, this.ringDir);
        tag.putInt(KEY_PASSES, this.passes);
        tag.putDouble(KEY_PURITY, this.purity);
        tag.putBoolean(KEY_ZONE_READY, this.zoneReady);
        tag.putInt(KEY_MELT_UNITS, this.meltUnits);
        tag.putInt(KEY_CRYSTAL_LENGTH, this.crystalLength);
        tag.putDouble(KEY_CRYSTAL_QUALITY, this.crystalQuality);
        tag.putBoolean(KEY_SEED_LOADED, this.seedLoaded);
        tag.putBoolean(KEY_BOULE_READY, this.bouleReady);
        tag.putDouble(KEY_PULL_CARRY, this.pullCarry);
        tag.putInt(KEY_MAINTENANCE, this.maintenance);
        tag.putBoolean(KEY_FURNACE_KINETIC_OK, this.furnaceKineticOk);
        tag.putBoolean(KEY_FURNACE_ENERGY_OK, this.furnaceEnergyOk);
        // 结构检测状态（clientPacket 也写 ⇒ sendData() 能把状态送进客户端 BE 的护目镜）。
        tag.putBoolean(KEY_STRUCTURE_FORMED, this.structureFormed);
        tag.putBoolean(KEY_STRUCTURE_VALIDATED, this.structureValidated);
        tag.putIntArray(KEY_STRUCTURE_MISMATCH, this.structureMismatch);
    }
}

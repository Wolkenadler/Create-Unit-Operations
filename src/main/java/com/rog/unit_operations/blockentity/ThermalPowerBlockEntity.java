/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.blockentity;

import java.util.Arrays;
import java.util.List;

import com.mrh0.createaddition.recipe.liquid_burning.LiquidBurningRecipe;
import com.rog.unit_operations.block.GeneratorEnergyStorage;
import com.rog.unit_operations.block.MachineFluidPortRefresh;
import com.rog.unit_operations.block.MachinePalette;
import com.rog.unit_operations.block.ManualRunControl;
import com.rog.unit_operations.block.ManualRunnable;
import com.rog.unit_operations.block.PoolGeometry;
import com.rog.unit_operations.block.ThermalPowerBalance;
import com.rog.unit_operations.block.ThermalPowerBalance.Status;
import com.rog.unit_operations.block.ThermalPowerConsoleBlock;
import com.rog.unit_operations.bootstrap.ModThermalPower;
import com.rog.unit_operations.multiblock.MachineRole;
import com.rog.unit_operations.multiblock.MachineSpec;
import com.rog.unit_operations.multiblock.ThermalPowerSpec;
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
import net.minecraft.world.item.crafting.RecipeHolder;
import net.minecraft.world.item.crafting.RecipeType;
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
import net.neoforged.neoforge.fluids.crafting.SizedFluidIngredient;
import net.neoforged.neoforge.fluids.capability.templates.FluidTank;
import net.neoforged.neoforge.items.IItemHandler;
import net.neoforged.neoforge.items.ItemStackHandler;

/**
 * <b>火力发电机组 BE（{@code thermal_power_unit}）</b> —— 设计方案见
 * {@code 预览/火力发电-20261229/设计.md}（2026-12-29 定稿）。
 *
 * <h2>🔴 一句话口径</h2>
 * 单台多方块（锅炉 + 汽轮机 + 发电机一体，不吃应力）：2026-12-29 用户裁定取消
 * 「燃烧室拓建」，并炉倍率固定 {@code S = POWER_MULTIPLIER = 128}（等价旧 N = 8）。
 * 燃料（物品槽优先，其次液体燃料罐）每次取一份起烧：烧 {@code b} 刻、总电量 {@code E}、
 * 并炉后燃烧时长 {@code d} 刻，每刻把 {@code E/d}（余数摊到最后 {@code E % d} 刻各 +1）
 * 灌进 128,000 FE 发电缓冲；外部只能从朝外的标准蓝色 FE 端口 {@code machine_fe_port} 抽走
 * （provider 就是 {@code ModBlockCapabilities.energyOfMachineFePort}：
 * 交出的正是本机的 {@link GeneratorEnergyStorage}，上限 8192 FE/t）。
 *
 * <h2>🔴 数值函数全部在纯类 {@link ThermalPowerBalance}</h2>
 * 本类不写任何一个公式常数：b/E/S/d/P/水耗都由纯类给出（离线自测与 BE 同口径）。
 * 取料那一刻缓存 b / d / E（d、E 锁定到本轮烧完），逐刻只做除法
 * 分摊 —— 不每刻查配方 / 不每刻算 pow。
 *
 * <h2>🔴 状态机（冻结语义）</h2>
 * <ul>
 *   <li>{@code UNFORMED} / {@code NO_FUEL} / {@code NO_WATER} / {@code OUTPUT_FULL}
 *       全部<b>冻结</b>燃烧进度：不推进 {@code burnTickIndex}、不清零
 *       {@code burnRemaining}、不退料。结构临时破损 / 缓冲满都只是停火等待；</li>
 *   <li>{@code NO_WATER} 在起烧前判定（水不足 ⇒ 不扣水、不扣燃料）；</li>
 *   <li>起烧后水已在起烧时一次扣清（{@code ceil(b/8)} mB），运行中不再耗水。</li>
 * </ul>
 *
 * <h2>🔴 为什么余数摊到「最后 rem 刻」而不是全塞最后一刻</h2>
 * {@link ThermalPowerBalance#burnDuration} 保证 {@code E ≤ MAX_POWER × d}。
 * 若把 {@code E % d} 全塞最后一刻，当 {@code floor(E/d) == MAX_POWER} 时理论上不会有
 * 余数，但当 {@code floor(E/d) == MAX_POWER - 1} 且余数接近 d 时最后一刻仍 ≤ 8192；
 * 真正会超限的是「基数已等于 8192 却还有余数」——那在 {@code E ≤ 8192d} 下不存在，
 * 所以「最后 rem 刻各 +1」严格保证每刻 {@code ≤ ceil(E/d) ≤ MAX_POWER}，且
 * {@code Σ = E} 不丢 1 FE。分摊方式与纯类 {@code feForTick} 的「余数进最后一刻」同源，
 * 只是把余数均匀摊开以避免瞬时尖峰（每刻恰好过 ≤ 8192 的闸）。
 *
 * <h2>🔴 能力只从标准端口出</h2>
 * <ul>
 *   <li>{@code item_input_port}（ITEM_IN）→ {@link #inputItems()}（只插燃料，不可抽）；</li>
 *   <li>{@code machine_fluid_port}（FLUID_IN）→ {@link #getFluidPortCapability(MachineRole)}
 *       （一个口分流：水 → 水罐、有 {@code createaddition:liquid_burning} 配方的流体 →
 *       液体燃料罐；只进不出；其它拒绝）；</li>
 *   <li>{@code machine_fe_port}（FE）→ {@link #energyStorage()} / {@link #generatorEnergy()}
 *       （只出不进；能力由既有 {@code ModBlockCapabilities.energyOfMachineFePort} 登记，
 *       只从朝外面交出本机的 {@link GeneratorEnergyStorage}）。</li>
 *   <li>控制器方块本身不登记任何能力（工程统一纪律）。</li>
 * </ul>
 */
public class ThermalPowerBlockEntity extends BlockEntity
        implements MultiblockController, ContainerData, IHaveGoggleInformation, ManualRunnable {

    // ── 面板数据槽（ThermalPowerMenu / ThermalPowerScreen 共用）──────────────
    /** 运行状态（{@link Status} 的序数）。 */
    public static final int DATA_STATUS = 0;
    /** 结构：0 = 待校验 / 1 = 成型 / 2 = 未成型。 */
    public static final int DATA_STRUCTURE = 1;
    /** 未成型时对不上的格数。 */
    public static final int DATA_MISMATCH = 2;
    /** 发电缓冲存量 FE。 */
    public static final int DATA_ENERGY = 3;
    /** 发电缓冲容量 FE（恒 128,000）。 */
    public static final int DATA_ENERGY_CAP = 4;
    /** 当前每刻输出功率 FE/t（未燃烧 0）。 */
    public static final int DATA_POWER = 5;
    /** 本轮剩余燃烧刻数。 */
    public static final int DATA_BURN_REMAIN = 6;
    /** 本轮总燃烧刻数 d（未燃烧保留上轮 0）。 */
    public static final int DATA_BURN_DURATION = 7;
    /** 本轮总电量 E（FE）。 */
    public static final int DATA_BURN_TOTAL_FE = 8;
    /** 蓄水罐存量 mB。 */
    public static final int DATA_WATER = 9;
    /** 液体燃料罐存量 mB。 */
    public static final int DATA_FUEL_FLUID_AMOUNT = 10;
    /** 液体燃料罐流体注册表 id（0 = 空；非空见 {@code BuiltInRegistries.FLUID.byId}）。 */
    public static final int DATA_FUEL_FLUID_ID = 11;
    /** 手动运行开关（2026-12-30）：1 = 已开始 / 可推进；0 = 已停止 / 默认待机（再按恢复）。 */
    public static final int DATA_MANUAL_RUN = 12;
    /** 数据槽总数。 */
    public static final int DATA_COUNT = 13;

    /** 客户端数据槽镜像（ContainerData.set 只写这里；loadAdditional 同步刷新）。 */
    private final int[] syncedMirror = new int[DATA_COUNT];

    private static final String KEY_FUEL_ITEM = "FuelItem";
    private static final String KEY_WATER = "Water";
    private static final String KEY_LIQUID_FUEL = "LiquidFuel";
    private static final String KEY_ENERGY = "Energy";
    private static final String KEY_BURNING = "Burning";
    // 2026-12-29 审查 P3-3：BurnTotalTicks 是死字段（写了没人读）—— 已删；
    // 旧存档里的 BurnTotalTicks 键在 loadAdditional 里被静默忽略。
    private static final String KEY_BURN_DURATION = "BurnDuration";
    private static final String KEY_BURN_REMAINING = "BurnRemaining";
    private static final String KEY_BURN_TOTAL_FE = "BurnTotalFe";
    private static final String KEY_BURN_TICK_INDEX = "BurnTickIndex";
    private static final String KEY_STATUS = "Status";
    private static final String KEY_FORMED = "Formed";
    private static final String KEY_VALIDATED = "Validated";
    private static final String KEY_MISMATCH = "Mismatch";
    /** 手动运行开关（2026-12-30；默认待机，见 {@link ManualRunControl}）。 */
    private static final String KEY_MANUAL_RUN = ManualRunControl.NBT_KEY;

    private static final int WATCHDOG_TICKS = MultiblockController.WATCHDOG_TICKS;
    /** 面板 / 状态节流同步间隔（刻）。 */
    private static final int SYNC_INTERVAL_TICKS = 20;

    // ── 能量 / 物品 / 流体缓冲 ──────────────────────────────────────────────

    /** 发电缓冲（全工程唯一只出不进的储能；见 {@link GeneratorEnergyStorage}）。 */
    private final GeneratorEnergyStorage energy =
            new GeneratorEnergyStorage(ThermalPowerBalance.ENERGY_CAPACITY,
                    ThermalPowerBalance.MAX_EXTRACT);

    /** 物品燃料槽（1 格；只收可燃物，可取出）。 */
    private final ItemStackHandler fuelHandler = new ItemStackHandler(1) {
        @Override
        protected void onContentsChanged(int slot) {
            contentsChanged();
        }

        @Override
        public boolean isItemValid(int slot, ItemStack stack) {
            return isFuelItem(stack);
        }
    };

    /** 蓄水罐（4000 mB，只认 {@code minecraft:water}）。 */
    private final FluidTank waterTank = new FluidTank(ThermalPowerBalance.WATER_CAPACITY,
            stack -> stack != null && !stack.isEmpty() && stack.getFluid() == Fluids.WATER) {
        @Override
        protected void onContentsChanged() {
            contentsChanged();
        }
    };

    /**
     * 液体燃料罐（4000 mB，只收能命中 {@code createaddition:liquid_burning} 配方
     * 流体成分的流体 —— 类型匹配、忽略量；起烧才按配方要求的量扣）。
     */
    private final FluidTank liquidFuelTank =
            new FluidTank(ThermalPowerBalance.FUEL_FLUID_CAPACITY,
                    stack -> isLiquidFuelFluid(stack)) {
                @Override
                protected void onContentsChanged() {
                    contentsChanged();
                }
            };

    private final IItemHandler inputPortView;
    private final IFluidHandler fluidPort;

    // ── 结构状态 ──────────────────────────────────────────────────────────

    private boolean structureFormed;
    private boolean structureValidated;
    private boolean validateQueued = true;
    private int structureWatchdog;
    private int[] mismatch = new int[0];

    // ── 燃烧状态 ──────────────────────────────────────────────────────────

    /** 本轮是否在燃烧（冻结期间保持 true，不丢本轮进度）。 */
    private boolean burning;
    /** 本轮燃烧刻数 d（起烧时按固定 S = POWER_MULTIPLIER 锁定）。 */
    private int burnDuration;
    /** 本轮剩余刻数（= d - burnTickIndex）。 */
    private int burnRemaining;
    /** 本轮总电量 E（FE，起烧时锁定）。 */
    private int burnTotalFe;
    /** 本轮下一该发电的刻下标（0 基）。 */
    private int burnTickIndex;

    private Status status = Status.IDLE;
    /** 手动运行开关（2026-12-30；默认 {@link ManualRunControl#DEFAULT_ENABLED} = false 待机）。 */
    private boolean manualRunEnabled = ManualRunControl.DEFAULT_ENABLED;

    // ── 同步状态 ──────────────────────────────────────────────────────────

    /**
     * 同刻去重标记：{@link #syncNow()} 在本刻已发过包时把后到的写入记在这里，
     * 由 {@link #flushDirtySync()} 在 serverTick 末补发终值（2026-12-29 审查 P3-1
     * 把原来的 {@code clientDirty} 从「只写不读的死字段」改成真正被消费的待刷标记）。
     */
    private boolean syncPending;
    private long lastSyncTick = Long.MIN_VALUE;
    private int syncCooldown;

    /** 0 槽空物品视图（本机没有 ITEM_OUT 口，但接口要求非 null）。 */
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

    public ThermalPowerBlockEntity(BlockPos pos, BlockState state) {
        this(ModThermalPower.THERMAL_POWER_BE.get(), pos, state);
    }

    public ThermalPowerBlockEntity(BlockEntityType<?> type, BlockPos pos, BlockState state) {
        super(type, pos, state);
        this.inputPortView = new FuelPortView();
        this.fluidPort = new ThermalFluidPort();
        // 2026-12-29 审查 P3-2：外部 FE 端口每刻抽走 FE 后立即置脏并同步，
        // 不再等 20 刻节流窗口（GeneratorEnergyStorage 接口 / 实例不变）。
        this.energy.setOnChanged(() -> {
            setChanged();
            syncNow();
        });
    }

    // ── 面板用访问器 ──────────────────────────────────────────────────────

    /** @return 燃料槽本体（1 格，菜单 / 护目镜用）。 */
    public ItemStackHandler fuelHandler() {
        return this.fuelHandler;
    }

    /** @return 蓄水罐本体（只读给面板 / 统计用；外部只能经流体口灌水）。 */
    public FluidTank waterTank() {
        return this.waterTank;
    }

    /** @return 液体燃料罐本体。 */
    public FluidTank liquidFuelTank() {
        return this.liquidFuelTank;
    }

    /** @return 发电缓冲本体（蓝色 FE 端口 machine_fe_port 的 provider 转交的同一个实例）。 */
    public GeneratorEnergyStorage generatorEnergy() {
        return this.energy;
    }

    /** @return 当前运行状态（服务端实时；客户端为同步 NBT 的镜像）。 */
    public Status status() {
        return this.status;
    }

    /** @return 物品是否可燃（{@code getBurnTime(null) > 0}，NeoForge 燃料 data map 口径）。 */
    public static boolean isFuelItem(ItemStack stack) {
        if (stack == null || stack.isEmpty()) {
            return false;
        }
        return ThermalPowerBalance.clampBurnTicks(stack.getBurnTime(null)) > 0;
    }

    // ── MultiblockController ──────────────────────────────────────────────

    @Override
    public MachineSpec spec() {
        return ThermalPowerSpec.SPEC;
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
        if (state.hasProperty(ThermalPowerConsoleBlock.FACING)) {
            Direction d = state.getValue(ThermalPowerConsoleBlock.FACING);
            return d.getAxis().isHorizontal() ? d : Direction.NORTH;
        }
        return Direction.NORTH;
    }

    @Override
    public IEnergyStorage energyStorage() {
        // 通用 MultiblockController 入口：既有 ModBlockCapabilities.energyOfMachineFePort
        // 从朝外的 machine_fe_port 交出的就是这同一个 GeneratorEnergyStorage。
        return this.energy;
    }

    @Override
    public IItemHandler inputItems() {
        return this.inputPortView;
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

    /** 汽轮机自转：本机不吃 Create 应力（应力口恒不接轴 / 不记 SU）。 */
    @Override
    public boolean usesStress() {
        return false;
    }

    /** 控制器世界朝向下标（0=north / 1=east / 2=south / 3=west）。 */
    private int machineFacingIndex() {
        BlockState state = getBlockState();
        if (state.hasProperty(ThermalPowerConsoleBlock.FACING)) {
            Direction d = state.getValue(ThermalPowerConsoleBlock.FACING);
            if (d.getAxis().isHorizontal()) {
                return PoolGeometry.facingIndexFrom2D(d.get2DDataValue());
            }
        }
        return 0;
    }

    // ── 物品 / 流体端口视图 ────────────────────────────────────────────────

    /** 物品输入口视图：只插（燃料过滤由 fuelHandler.isItemValid 兜底）、不可抽。 */
    private final class FuelPortView implements IItemHandler {
        @Override
        public int getSlots() {
            return 1;
        }

        @Override
        public ItemStack getStackInSlot(int slot) {
            return slot == 0 ? fuelHandler.getStackInSlot(0) : ItemStack.EMPTY;
        }

        @Override
        public ItemStack insertItem(int slot, ItemStack stack, boolean simulate) {
            if (slot != 0 || !isFuelItem(stack)) {
                return stack;
            }
            return fuelHandler.insertItem(0, stack, simulate);
        }

        @Override
        public ItemStack extractItem(int slot, int amount, boolean simulate) {
            // 输入口只进不出（工程统一口径）：燃料只能被本机烧掉。
            return ItemStack.EMPTY;
        }

        @Override
        public int getSlotLimit(int slot) {
            return slot == 0 ? fuelHandler.getSlotLimit(0) : 0;
        }

        @Override
        public boolean isItemValid(int slot, ItemStack stack) {
            return slot == 0 && isFuelItem(stack);
        }
    }

    /**
     * 单一流体输入口视图（{@code machine_fluid_port}，FLUID_IN 角色）：
     * <ul>
     *   <li>tank 0 = 水罐（4000 mB，只收 {@code minecraft:water}）；</li>
     *   <li>tank 1 = 液体燃料罐（4000 mB，只收有 {@code createaddition:liquid_burning} 配方的流体）。</li>
     * </ul>
     * {@code fill} 按流体种类分流到对应罐；{@code drain} 恒空 —— 输入口只进不出
     * （水 / 燃料只由本机内部燃烧消耗，外部管道不能把灌进来的料抽回去）。
     */
    private final class ThermalFluidPort implements IFluidHandler {
        @Override
        public int getTanks() {
            return 2;
        }

        @Override
        public FluidStack getFluidInTank(int tank) {
            if (tank == 0) {
                return waterTank.getFluid();
            }
            if (tank == 1) {
                return liquidFuelTank.getFluid();
            }
            return FluidStack.EMPTY;
        }

        @Override
        public int getTankCapacity(int tank) {
            if (tank == 0) {
                return waterTank.getCapacity();
            }
            if (tank == 1) {
                return liquidFuelTank.getCapacity();
            }
            return 0;
        }

        @Override
        public boolean isFluidValid(int tank, FluidStack stack) {
            if (stack == null || stack.isEmpty()) {
                return false;
            }
            if (tank == 0) {
                return stack.getFluid() == Fluids.WATER;
            }
            if (tank == 1) {
                return isLiquidFuelFluid(stack);
            }
            return false;
        }

        @Override
        public int fill(FluidStack resource, FluidAction action) {
            if (resource == null || resource.isEmpty()) {
                return 0;
            }
            if (resource.getFluid() == Fluids.WATER) {
                return waterTank.fill(resource, action);
            }
            if (isLiquidFuelFluid(resource)) {
                return liquidFuelTank.fill(resource, action);
            }
            return 0;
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

    /**
     * @param role 端口在布局里的角色
     * @return 仅 {@link MachineRole#FLUID_IN} 返回本机的分流流体口；其它角色（无 FLUID_OUT）⇒ null
     */
    public IFluidHandler getFluidPortCapability(MachineRole role) {
        return role == MachineRole.FLUID_IN ? this.fluidPort : null;
    }

    // ── 液体燃料配方查询（createaddition:liquid_burning）────────────────────

    private static RecipeType<LiquidBurningRecipe> liquidBurningType() {
        return LiquidBurningRecipe.TYPE_INFO.getType();
    }

    /**
     * 找一条匹配给定流体栈的液体燃烧配方。
     *
     * @param stack           流体栈
     * @param sizeSensitive   true = 要求栈量 ≥ 配方要求量（起烧用）；
     *                        false = 只比流体类型（灌入口过滤用，忽略量）
     * @return 第一条命中的配方；世界 / 配方表不可用 / 不命中 ⇒ null
     */
    /** 液体燃烧配方列表的版本缓存（{@code RecipeManager.getRecipes()} 视图对象；/reload 换新）。 */
    private Object liquidRecipeVersion;
    private List<RecipeHolder<LiquidBurningRecipe>> liquidRecipeCache = List.of();

    private LiquidBurningRecipe findLiquidBurningRecipe(FluidStack stack, boolean sizeSensitive) {
        if (this.level == null || stack == null || stack.isEmpty()) {
            return null;
        }
        RecipeType<LiquidBurningRecipe> type = liquidBurningType();
        if (type == null) {
            return null;
        }
        var manager = this.level.getRecipeManager();
        Object version = manager.getRecipes();
        if (this.liquidRecipeVersion != version) {
            this.liquidRecipeVersion = version;
            this.liquidRecipeCache = List.copyOf(manager.getAllRecipesFor(type));
        }
        List<RecipeHolder<LiquidBurningRecipe>> recipes = this.liquidRecipeCache;
        for (RecipeHolder<LiquidBurningRecipe> holder : recipes) {
            LiquidBurningRecipe recipe = holder == null ? null : holder.value();
            if (recipe == null) {
                continue;
            }
            // 2026-12-29 审查 P2-4：Create Addition 的 getFluidInput() 直接取
            // fluidIngredients.get(0) —— 畸形 / 空流体配方会抛 IndexOutOfBounds
            // 把整台机（连同 /reload 后的第一次过滤）拖垮。先判空表、再兜 RuntimeException
            // 跳过坏配方，不让一条坏数据拖死整机。
            SizedFluidIngredient input;
            try {
                if (recipe.getFluidIngredients().isEmpty()) {
                    continue;
                }
                input = recipe.getFluidInput();
            } catch (RuntimeException e) {
                continue;
            }
            if (input == null || input.ingredient() == null) {
                continue;
            }
            boolean hit = sizeSensitive
                    ? input.test(stack)
                    : input.ingredient().test(stack);
            if (hit) {
                return recipe;
            }
        }
        return null;
    }

    /** @return 该流体是否属于任一 {@code createaddition:liquid_burning} 配方的输入（忽略量）。 */
    private boolean isLiquidFuelFluid(FluidStack stack) {
        return findLiquidBurningRecipe(stack, false) != null;
    }

    // ── 结构核对（照 GasMachineBlockEntity 口径）────────────────────────────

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
        if (state.hasProperty(ThermalPowerConsoleBlock.FACING)
                && !state.getValue(ThermalPowerConsoleBlock.FACING).getAxis().isHorizontal()) {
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
                // 2026-12-29 审查 P2-5：跨区块未加载时不能只清 structureValidated ——
                // serverTick 只看 structureFormed 就会继续烧料发电。成型态一并作废；
                // validateQueued=true 保证区块重新加载后立刻重新核对并恢复成型态。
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
        applyFormed(result.formed());
        applyPalette(result.formed());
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
        // 成型 / 拆解翻转：让贴着本机标准流体口（含拓展接口级联）的流体管重算连接与能力缓存。
        MachineFluidPortRefresh.refreshAroundMachine(this.level, this);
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
     * <p>停止只冻结燃烧推进（{@code burning / burnTickIndex / burnRemaining} 保留，不取新燃料、
     * 不扣水、不灌 FE，FE 缓冲保留），再按开始从本轮剩余刻数续烧。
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
        // (2) 未成型 / 未校验通过 ⇒ UNFORMED，冻结燃烧进度（不清燃料 / 不丢本轮）。
        // 🔴 2026-12-29 审查 P2-5：要求 structureValidated && structureFormed ——
        // 跨区块未加载时两者都会被作废（见 runStructureValidation），这里就不可能继续烧料。
        if (!this.structureValidated || !this.structureFormed) {
            setStatus(Status.UNFORMED);
            tickSync();
            flushDirtySync();
            return;
        }
        if (!this.manualRunEnabled) {
            // 手动停止 / 默认待机（2026-12-30）：冻结燃烧进度（burning / burnTickIndex 保留、
            // 不取新燃料、不灌 FE）；FE 缓冲保留，再按开始从本轮剩余刻数续烧。
            setStatus(Status.IDLE);
            tickSync();
            flushDirtySync();
            return;
        }
        // (3) 本轮未在烧 ⇒ 尝试取料起烧（物品槽优先，其次液体燃料罐）
        if (!this.burning) {
            tryStartFuel();
        }
        // (4) 正在烧 ⇒ 本刻把那部分 E/d 灌进缓冲；缓冲装不下就冻结（不推进、不丢料）
        if (this.burning) {
            int d = this.burnDuration;
            if (d <= 0 || this.burnTickIndex >= d) {
                // 异常存档（d 丢失 / 索引越界）：结束本轮，避免死循环
                this.burning = false;
                setStatus(Status.IDLE);
            } else {
                int fe = feForCurrentTick();
                if (this.energy.stored() + fe > ThermalPowerBalance.ENERGY_CAPACITY) {
                    setStatus(Status.OUTPUT_FULL);
                } else {
                    if (fe > 0) {
                        this.energy.produce(fe);
                    }
                    this.burnTickIndex++;
                    this.burnRemaining = Math.max(0, d - this.burnTickIndex);
                    setChanged();
                    if (this.burnRemaining <= 0) {
                        this.burning = false;
                        setStatus(Status.IDLE);
                    } else {
                        setStatus(Status.RUNNING);
                    }
                }
            }
        }
        // 节流同步：每 20 刻推一次（进度 / 电量变化要喂给打开着面板的客户端）
        tickSync();
        // 本刻被同刻去重吞掉的末次写入（如起烧 / 外部抽电）在此刻结束前补发
        flushDirtySync();
    }

    /**
     * 起烧尝试：物品槽优先（{@code getBurnTime(null) > 0}）；否则液体燃料罐（有
     * {@code createaddition:liquid_burning} 配方且量 ≥ 配方要求量，当前 1000 mB）。
     * 水不足 ⇒ NO_WATER（不扣水不扣料）；起烧时原子扣水 + 扣料并锁定 d/E。
     */
    private void tryStartFuel() {
        ItemStack fuel = this.fuelHandler.getStackInSlot(0);
        int b = 0;
        boolean fromItem = false;
        int needMb = 0;
        if (!fuel.isEmpty()) {
            int raw = ThermalPowerBalance.clampBurnTicks(fuel.getBurnTime(null));
            if (raw > 0) {
                b = raw;
                fromItem = true;
            }
        }
        if (b <= 0) {
            FluidStack lf = this.liquidFuelTank.getFluid();
            if (!lf.isEmpty()) {
                LiquidBurningRecipe recipe = findLiquidBurningRecipe(lf, true);
                if (recipe != null) {
                    // 2026-12-29 审查 P2-4：同一处防畸形配方（空 fluidIngredients /
                    // getFluidInput 抛异常）—— 跳过起烧（NO_FUEL），不崩 tick。
                    try {
                        if (!recipe.getFluidIngredients().isEmpty()) {
                            needMb = recipe.getFluidInput().amount();
                        }
                    } catch (RuntimeException e) {
                        needMb = 0;
                    }
                    if (needMb > 0 && this.liquidFuelTank.getFluidAmount() >= needMb) {
                        b = ThermalPowerBalance.fluidBurnTicks(recipe.getBurnTime(), needMb);
                    }
                }
            }
        }
        if (b <= 0) {
            setStatus(Status.NO_FUEL);
            return;
        }
        int cost = ThermalPowerBalance.waterCost(b);
        if (this.waterTank.getFluidAmount() < cost) {
            // 缺水：冻结——不扣水、不扣料（料还在槽 / 罐里，来水即可起烧）
            setStatus(Status.NO_WATER);
            return;
        }
        int d = ThermalPowerBalance.burnDuration(b);
        if (d <= 0) {
            setStatus(Status.NO_FUEL);
            return;
        }
        int total = ThermalPowerBalance.totalFe(b);
        if (total <= 0) {
            setStatus(Status.NO_FUEL);
            return;
        }
        // 原子扣料：先扣水；再按来源扣物品 1 个（按原版熔炉处理剩余物）或扣液体 needMb
        if (cost > 0) {
            this.waterTank.drain(cost, IFluidHandler.FluidAction.EXECUTE);
        }
        if (fromItem) {
            consumeFuelItem();
        } else {
            this.liquidFuelTank.drain(needMb, IFluidHandler.FluidAction.EXECUTE);
        }
        this.burning = true;
        this.burnDuration = d;
        this.burnRemaining = d;
        this.burnTotalFe = total;
        this.burnTickIndex = 0;
        setChanged();
        // 2026-12-29 审查 P3-1：起烧时 drain / consume 已触发过 contentsChanged→syncNow
        // （同刻去重会吞掉这里的状态写入），末尾补一次 syncNow 把 syncPending 置真；
        // 真正的末次广播由 serverTick 末尾的 flushDirtySync() 在同刻刷出。
        syncNow();
    }

    /**
     * 消耗物品槽 1 个燃料：有剩余物（容器类，如岩浆桶 → 空桶）时<b>一律弹出到机器外</b>。
     * <p>🔴 2026-12-29 审查 P2-3：本机没有 ITEM_OUT 口（{@link FuelPortView#extractItem}
     * 恒 EMPTY），若按原版熔炉把空桶留在燃料槽里，它会占住唯一物品输入口 ——
     * 空桶既不可燃（{@code isItemValid=false}）又抽不走，外面再插燃料只会被拒绝。
     * 所以剩余物绝不写回槽（哪怕槽被烧空），而是 {@code Block.popResource} 喷到机器外；
     * 槽里没烧完的堆叠照常 shrink(1) 留给下一轮。
     */
    private void consumeFuelItem() {
        ItemStack fuel = this.fuelHandler.getStackInSlot(0);
        if (fuel.isEmpty()) {
            return;
        }
        ItemStack remainder = fuel.hasCraftingRemainingItem()
                ? fuel.getCraftingRemainingItem()
                : ItemStack.EMPTY;
        fuel.shrink(1);
        if (!remainder.isEmpty() && this.level != null) {
            // copy 一份再喷，避免与槽 / 事件回调共享同一可变栈实例
            Block.popResource(this.level, this.worldPosition, remainder.copy());
        }
    }

    /**
     * 本轮当前刻（{@code burnTickIndex}）应发多少 FE：
     * {@code base = E / d}，余数 {@code rem = E % d} 摊到最后 rem 刻（各 +1）。
     * 保证每刻 {@code ≤ ceil(E/d) ≤ MAX_POWER} 且 Σ 严格等于 E（见类 javadoc）。
     */
    private int feForCurrentTick() {
        int d = this.burnDuration;
        if (d <= 0) {
            return 0;
        }
        int base = this.burnTotalFe / d;
        int rem = this.burnTotalFe % d;
        if (rem == 0) {
            return base;
        }
        // rem ∈ [1, d-1] ⇒ d - rem ∈ [1, d-1]；下标 ≥ d-rem 的最后 rem 刻各 +1
        return base + (this.burnTickIndex >= d - rem ? 1 : 0);
    }

    /** @return 当前每刻输出功率 FE/t（未燃烧 0；冻结 OUTPUT_FULL 时仍显示本刻应发）。 */
    public int currentPowerFe() {
        return this.burning && this.burnDuration > 0 ? feForCurrentTick() : 0;
    }

    // ── 拆机 ──────────────────────────────────────────────────────────────

    /** 拆控制器：燃料槽掉出、水 / 液燃罐作废、发电缓冲清零、状态复位。 */
    public void dropContents() {
        if (this.level == null || this.level.isClientSide) {
            return;
        }
        ItemStack fuel = this.fuelHandler.getStackInSlot(0);
        if (!fuel.isEmpty()) {
            Block.popResource(this.level, this.worldPosition, fuel.copy());
            this.fuelHandler.setStackInSlot(0, ItemStack.EMPTY);
        }
        this.waterTank.setFluid(FluidStack.EMPTY);
        this.liquidFuelTank.setFluid(FluidStack.EMPTY);
        this.energy.setStored(0);
        this.burning = false;
        this.burnDuration = 0;
        this.burnRemaining = 0;
        this.burnTotalFe = 0;
        this.burnTickIndex = 0;
        this.status = Status.IDLE;
        this.structureFormed = false;
        setChanged();
    }

    // ── 客户端同步 ────────────────────────────────────────────────────────

    private void contentsChanged() {
        setChanged();
        syncNow();
    }

    /**
     * 立即推客户端（同游戏刻内去重，广播时读到的是本刻终值）。
     * <p>同刻第二次调用不重复发包，只把 {@code syncPending} 置真；由
     * {@link #flushDirtySync()} 在本刻末（serverTick 返回前）补发最后一次写入后的终值。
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

    /**
     * 同刻末补发（2026-12-29 审查 P3-1）：{@link #syncNow()} 的同刻去重会吞掉
     * 「drain 触发的早发之后」的起烧 / 抽电状态写入；serverTick 结束前若
     * {@code syncPending} 仍为真，就直接发一次广播把本刻终值推出去。
     */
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

    /** 每 20 刻兜底同步一次（燃烧进度 / 电量变化必须持续喂给客户端 ContainerData 镜像）。 */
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
        Status value = newStatus == null ? Status.IDLE : newStatus;
        if (this.status == value) {
            return;
        }
        this.status = value;
        setChanged();
        syncNow();
    }

    // ── 护目镜 / 状态文案 ─────────────────────────────────────────────────

    /**
     * 结构 + 运行状态文案（潜行空手右键聊天栏用）。
     * <p>2026-12-29 审查 P2-1：全部改走 {@code Component.translatable} +
     * {@code tooltip.unit_operations.thermal_power.*} lang 键（中英各一份）。
     */
    public Component statusComponent() {
        if (!this.structureValidated) {
            return Component.translatable(
                    "tooltip.unit_operations.thermal_power.status_component.pending");
        }
        if (!this.structureFormed) {
            return Component.translatable(
                    "tooltip.unit_operations.thermal_power.status_component.unformed",
                    this.mismatch.length);
        }
        return Component.translatable(
                "tooltip.unit_operations.thermal_power.status_component.formed",
                Component.translatable(this.status.translationKey()),
                this.energy.stored(), ThermalPowerBalance.ENERGY_CAPACITY,
                this.waterTank.getFluidAmount());
    }

    @Override
    public boolean addToGoggleTooltip(List<Component> tooltip, boolean isPlayerSneaking) {
        CreateLang.builder()
                .add(Component.translatable("tooltip.unit_operations.thermal_power.title"))
                .forGoggles(tooltip);
        CreateLang.builder()
                .add(Component.translatable("tooltip.unit_operations.thermal_power.energy",
                        this.energy.stored(), ThermalPowerBalance.ENERGY_CAPACITY))
                .forGoggles(tooltip, 1);
        CreateLang.builder()
                .add(Component.translatable("tooltip.unit_operations.thermal_power.power",
                        currentPowerFe(), ThermalPowerBalance.MAX_POWER))
                .forGoggles(tooltip, 1);
        CreateLang.builder()
                .add(Component.translatable("tooltip.unit_operations.thermal_power.water",
                        this.waterTank.getFluidAmount(), ThermalPowerBalance.WATER_CAPACITY))
                .forGoggles(tooltip, 1);
        CreateLang.builder()
                .add(Component.translatable("tooltip.unit_operations.thermal_power.liquid_fuel",
                        this.liquidFuelTank.getFluidAmount(),
                        ThermalPowerBalance.FUEL_FLUID_CAPACITY))
                .forGoggles(tooltip, 1);
        CreateLang.builder()
                .add(Component.translatable("tooltip.unit_operations.thermal_power.status",
                        statusLabel()))
                .forGoggles(tooltip, 1);
        return true;
    }

    private Component statusLabel() {
        if (!this.structureValidated) {
            return Component.translatable(
                    "tooltip.unit_operations.thermal_power.status.pending");
        }
        if (!this.structureFormed) {
            return Component.translatable(Status.UNFORMED.translationKey());
        }
        return Component.translatable(this.status.translationKey());
    }

    // ── 存档 ──────────────────────────────────────────────────────────────

    @Override
    protected void saveAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.saveAdditional(tag, registries);
        tag.put(KEY_FUEL_ITEM, this.fuelHandler.serializeNBT(registries));
        tag.put(KEY_WATER, this.waterTank.writeToNBT(registries, new CompoundTag()));
        tag.put(KEY_LIQUID_FUEL, this.liquidFuelTank.writeToNBT(registries, new CompoundTag()));
        tag.putInt(KEY_ENERGY, this.energy.stored());
        tag.putBoolean(KEY_BURNING, this.burning);
        tag.putInt(KEY_BURN_DURATION, this.burnDuration);
        tag.putInt(KEY_BURN_REMAINING, this.burnRemaining);
        tag.putInt(KEY_BURN_TOTAL_FE, this.burnTotalFe);
        tag.putInt(KEY_BURN_TICK_INDEX, this.burnTickIndex);
        tag.putString(KEY_STATUS, this.status.name());
        tag.putBoolean(KEY_FORMED, this.structureFormed);
        tag.putBoolean(KEY_VALIDATED, this.structureValidated);
        tag.putIntArray(KEY_MISMATCH, this.mismatch);
        tag.putBoolean(KEY_MANUAL_RUN, this.manualRunEnabled);
    }

    @Override
    protected void loadAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.loadAdditional(tag, registries);
        if (tag.contains(KEY_FUEL_ITEM)) {
            this.fuelHandler.deserializeNBT(registries, tag.getCompound(KEY_FUEL_ITEM));
        }
        if (tag.contains(KEY_WATER)) {
            this.waterTank.readFromNBT(registries, tag.getCompound(KEY_WATER));
        }
        if (tag.contains(KEY_LIQUID_FUEL)) {
            this.liquidFuelTank.readFromNBT(registries, tag.getCompound(KEY_LIQUID_FUEL));
        }
        this.energy.setStored(tag.getInt(KEY_ENERGY));
        this.burning = tag.getBoolean(KEY_BURNING);
        this.burnDuration = Math.max(0, tag.getInt(KEY_BURN_DURATION));
        this.burnRemaining = Math.max(0, tag.getInt(KEY_BURN_REMAINING));
        this.burnTotalFe = Math.max(0, tag.getInt(KEY_BURN_TOTAL_FE));
        this.burnTickIndex = Math.max(0, tag.getInt(KEY_BURN_TICK_INDEX));
        if (tag.contains(KEY_STATUS)) {
            try {
                this.status = Status.valueOf(tag.getString(KEY_STATUS));
            } catch (IllegalArgumentException e) {
                this.status = Status.IDLE;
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

    // ── ContainerData（ThermalPowerMenu 的数据槽）─────────────────────────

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
            case DATA_ENERGY -> this.energy.stored();
            case DATA_ENERGY_CAP -> ThermalPowerBalance.ENERGY_CAPACITY;
            case DATA_POWER -> currentPowerFe();
            case DATA_BURN_REMAIN -> Math.max(0, this.burnRemaining);
            case DATA_BURN_DURATION -> Math.max(0, this.burnDuration);
            case DATA_BURN_TOTAL_FE -> Math.max(0, this.burnTotalFe);
            case DATA_WATER -> this.waterTank.getFluidAmount();
            case DATA_FUEL_FLUID_AMOUNT -> this.liquidFuelTank.getFluidAmount();
            case DATA_FUEL_FLUID_ID -> encodeFluidId(this.liquidFuelTank.getFluid());
            case DATA_MANUAL_RUN -> this.manualRunEnabled ? 1 : 0;
            default -> 0;
        };
    }

    /** 流体注册表 id（0 = 空；非空 = {@code BuiltInRegistries.FLUID.getId(fluid)}，客户端 byId 还原）。 */
    private static int encodeFluidId(FluidStack stack) {
        if (stack == null || stack.isEmpty()) {
            return 0;
        }
        Fluid fluid = stack.getFluid();
        if (fluid == null) {
            return 0;
        }
        return BuiltInRegistries.FLUID.getId(fluid);
    }

    @Override
    public void set(int index, int value) {
        if (index >= 0 && index < DATA_COUNT) {
            this.syncedMirror[index] = value;
        }
    }
}

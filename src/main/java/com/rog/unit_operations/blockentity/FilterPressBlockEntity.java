/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.blockentity;

import com.rog.unit_operations.research.ResearchSavedData;
import com.rog.unit_operations.research.ResearchState;
import com.rog.unit_operations.block.FilterPressBalance;
import com.rog.unit_operations.block.FilterPressBottomBlock;
import com.rog.unit_operations.block.FilterPressPorts;
import com.rog.unit_operations.block.FilterPressTopBlock;
import com.rog.unit_operations.bootstrap.ModFilterPress;
import com.rog.unit_operations.bootstrap.ModRareEarthItems;
import com.rog.unit_operations.recipe.FilterPressRecipe;
import com.rog.unit_operations.recipe.ModRecipes;
import com.simibubi.create.content.kinetics.base.KineticBlockEntity;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.RecipeHolder;
import net.minecraft.world.item.crafting.RecipeManager;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.neoforge.fluids.FluidStack;
import net.neoforged.neoforge.fluids.FluidType;
import net.neoforged.neoforge.fluids.FluidUtil;
import net.neoforged.neoforge.fluids.capability.IFluidHandler;
import net.neoforged.neoforge.fluids.capability.templates.FluidTank;
import net.neoforged.neoforge.items.IItemHandler;
import net.neoforged.neoforge.items.ItemStackHandler;

import java.util.Set;

/**
 * <b>压滤机底块的方块实体</b> —— Create {@link KineticBlockEntity}（应力驱动，无 GUI）。
 *
 * <h2>🔴 一台机器 = 一个 BE + 一条配方 + 四个物理口</h2>
 * <ul>
 *   <li><b>BE</b>：底块（控制器）唯一持有；顶块是结构件，没有 BE。</li>
 *   <li><b>配方</b>：{@code unit_operations:filter_press}（数据驱动，见
 *       {@link FilterPressRecipe}）。输入流体 + 可选滤布 → 输出流体 + 滤饼。</li>
 *   <li><b>物理口</b>：左浆料进、右滤液出、顶 / 前滤布进、前 / 底滤饼出、背应力轴。
 *       面的真值表在纯类 {@link FilterPressPorts}；本类只做转发与能力包装。</li>
 * </ul>
 *
 * <h2>🔴 加工前置（缺一即停，但都不「偷料」）</h2>
 * <ol>
 *   <li><b>结构</b>：正上方必须是同朝向的 {@link FilterPressTopBlock}；</li>
 *   <li><b>动力</b>：未过载，且 {@code |转速| >= recipe.min_rpm}；</li>
 *   <li><b>料</b>：浆料罐有足够同种流体，滤布槽有配方要求的物品；</li>
 *   <li><b>出料空间</b>：滤液罐能装下整份滤液，滤饼槽能放整份滤饼。</li>
 * </ol>
 * 任何一条不满足 ⇒ {@code progress} 归零、不扣料。只有「本 tick 真的推进了」才在
 * 结算时一次性扣浆料 / 滤布并产出 —— 与 {@code ProcessStationBlockEntity} 的口径一致。
 *
 * <h2>🔴 为什么没有 GUI</h2>
 * 用户 / 预览页定的是「压滤机无 GUI，只有端口」。玩家与自动化的入口是
 * {@code IItemHandler} / {@code IFluidHandler}；手动兜底只有「右键塞滤布」一条
 * （见 {@link FilterPressBottomBlock#useItemOn}）。读数留给 Create 的护目镜 / 网络。
 *
 * <h2>⚠️ 数值</h2>
 * 罐容量 / 应力 SU 在 {@link FilterPressBalance}（占位，TODO）；处理刻数与最低转速
 * 在配方 JSON 里（也标 TODO）。本类不写任何魔数。
 */
@Deprecated
public class FilterPressBlockEntity extends KineticBlockEntity {

    // ── 存档键 ────────────────────────────────────────────────────────────
    private static final String KEY_CLOTH = "Cloth";
    private static final String KEY_CAKE = "Cake";
    private static final String KEY_INPUT_TANK = "InputTank";
    private static final String KEY_OUTPUT_TANK = "OutputTank";
    private static final String KEY_PROGRESS = "Progress";
    /** 当前进度所属的配方 id（换配方才清进度；空串 = 无配方）。 */
    private static final String KEY_ACTIVE_RECIPE = "ActiveRecipe";
    private static final String KEY_REQUIRED = "Required";
    private static final String KEY_RUNNING = "Running";

    /** 滤布输入槽（只收 {@link ModFilterPress#FILTER_CLOTH_ITEM}）。 */
    private final ItemStackHandler cloth = new ItemStackHandler(FilterPressBalance.CLOTH_SLOTS) {
        @Override
        protected void onContentsChanged(int slot) {
            setChanged();
        }

        @Override
        public boolean isItemValid(int slot, ItemStack stack) {
            return stack.is(ModRareEarthItems.FILTER_CLOTH_ITEM.get());
        }
    };

    /** 滤饼输出槽（只出不进）。 */
    private final ItemStackHandler cake = new ItemStackHandler(FilterPressBalance.CAKE_SLOTS) {
        @Override
        protected void onContentsChanged(int slot) {
            setChanged();
        }

        @Override
        public boolean isItemValid(int slot, ItemStack stack) {
            return false;   // 只出不进：漏斗 / 机械臂不能往产物槽里塞东西
        }
    };

    /** 浆料进料罐（左面 fill）。 */
    private final FluidTank inputTank = new FluidTank(FilterPressBalance.INPUT_TANK_CAPACITY) {
        @Override
        protected void onContentsChanged() {
            setChanged();
        }
    };

    /** 滤液产品罐（右面 drain）。 */
    private final FluidTank outputTank = new FluidTank(FilterPressBalance.OUTPUT_TANK_CAPACITY) {
        @Override
        protected void onContentsChanged() {
            setChanged();
        }
    };

    // 面 → 能力的三个物品视图 / 两个流体视图。它们无状态，只按构造时给的角色门控。
    private final IItemHandler clothView = new ItemView(true, false);
    private final IItemHandler cakeView = new ItemView(false, true);
    private final IItemHandler bothView = new ItemView(true, true);
    private final IFluidHandler inputFluidView = new FluidView(this.inputTank, true, false);
    private final IFluidHandler outputFluidView = new FluidView(this.outputTank, false, true);

    /** 已跑刻数。 */
    private int progress;

    /** 当前进度所属的配方 id（换配方才清进度）。 */
    private String activeRecipeId = "";

    /** 当前配方总刻数（进度分母）。 */
    private int requiredTicks;

    /** 本 tick 是否在加工（BER / 客户端读）。 */
    private boolean running;

    /** 客户端进度同步节流倒计时。 */
    private int syncCooldown;

    // 配方查询按「浆料种类/量 + 滤布 + 研究进度 + 配方表版本」缓存（含 miss），不每 tick 查表。
    private boolean recipeLookupCached;
    private RecipeManager recipeLookupManager;
    private Object recipeLookupVersion;
    private ResearchState recipeLookupResearch;
    private Set<String> recipeLookupDone = Set.of();
    private net.minecraft.world.level.material.Fluid recipeLookupFluid;
    private int recipeLookupFluidAmount;
    private ItemStack recipeLookupCloth = ItemStack.EMPTY;
    private RecipeHolder<FilterPressRecipe> recipeLookupHolder;

    public FilterPressBlockEntity(BlockPos pos, BlockState state) {
        this(ModFilterPress.BE.get(), pos, state);
    }

    public FilterPressBlockEntity(BlockEntityType<?> type, BlockPos pos, BlockState state) {
        super(type, pos, state);
    }

    // ── 每 tick ───────────────────────────────────────────────────────────

    @Override
    public void tick() {
        super.tick();
        if (this.level == null || this.level.isClientSide) {
            return;
        }
        tickPress();
    }

    /**
     * <b>服务端推进</b>：结构 → 配方 → 动力 → 料 / 出料空间 → 进度 / 结算。
     *
     * <p>所有「不满足」分支都<b>只</b>把进度归零并停下，不消耗任何输入。
     */
    private void tickPress() {
        // ①-a 顶块朝向收敛：任何来源的底块旋转都在这里对齐顶块 FACING。
        //     这是三道兜底中的最后一道（另两道：底块 updateAfterWrenched / neighborChanged）。
        ensureTopAligned();

        // ① 结构：正上方同朝向的顶块。缺了 ⇒ 停机冻结（保留进度 / 内容物），顶块补回后续跑。
        if (!structureComplete()) {
            setRunning(false);
            return;
        }

        // ② 配方：按当前浆料 + 滤布查表。
        RecipeHolder<FilterPressRecipe> holder = findRecipeHolder();
        FilterPressRecipe recipe = holder == null ? null : holder.value();
        if (recipe == null) {
            if (this.progress > 0 && activeRecipeStillApplies()) {
                // 🔴 停机保留进度：浆料量不足（配方 / 滤布没变）⇒ 冻结，补料后续跑。
                setRunning(false);
                syncIfDue();
                return;
            }
            // 换配方 / 输入种类变了 / 无输入：清进度从头开始。
            this.activeRecipeId = "";
            resetProgress();
            setRunning(false);
            return;
        }
        String rid = holder.id().toString();
        if (!rid.equals(this.activeRecipeId)) {
            this.activeRecipeId = rid;   // 换配方：清进度从头开始
            resetProgress();
        }
        this.requiredTicks = Math.max(1, recipe.processingTime());

        // ③ 动力：Create 应力网络。未过载且转速达到配方下限才转。
        if (isOverStressed() || Math.abs(getSpeed()) < recipe.minRpm()) {
            // 动力丢了 ⇒ 暂停（保留进度），不偷料。玩家接回轴后继续。
            setRunning(false);
            syncIfDue();
            return;
        }

        // ④ 料 / 出料空间：不满足 ⇒ 停机冻结（不推进、不扣料、不清进度）。
        if (!canProcess(recipe)) {
            setRunning(false);
            syncIfDue();
            return;
        }

        // ⑤ 已跑满 ⇒ 结算；否则推进一格。
        if (this.progress >= this.requiredTicks) {
            finish(recipe);
            this.progress = 0;
            setChanged();
            setRunning(false);
            forceSync();
            return;
        }
        this.progress++;
        setChanged();
        setRunning(true);
        syncIfDue();
    }

    /** 结构判定：正上方是顶块且朝向一致。 */
    public boolean structureComplete() {
        if (this.level == null) {
            return false;
        }
        BlockState state = getBlockState();
        if (!(state.getBlock() instanceof FilterPressBottomBlock)
                || !state.hasProperty(FilterPressBottomBlock.FACING)) {
            return false;
        }
        BlockState above = this.level.getBlockState(this.worldPosition.above());
        boolean topPresent = above.getBlock() instanceof FilterPressTopBlock;
        boolean facingMatches = topPresent
                && above.hasProperty(FilterPressTopBlock.FACING)
                && above.getValue(FilterPressTopBlock.FACING)
                        == state.getValue(FilterPressBottomBlock.FACING);
        return FilterPressPorts.structureComplete(topPresent, facingMatches);
    }

    /**
     * <b>每 tick 把顶块 FACING 收敛到底块</b>（服务端）。
     *
     * <p>🔴 为什么需要这一道：底块可能被扳手 / 数据包 / 其它模组改朝向，
     * 而顶块是独立方块。若只靠事件同步，漏一次事件就会「结构错位 ⇒ 停机」。
     * 这里每 tick 一次 {@code getBlockState} 的代价极小，换来的是任何来源的
     * 旋转都会在一个 tick 内收敛。同步逻辑本身只有一份：
     * {@link FilterPressBottomBlock#syncTopFacing}。
     */
    private void ensureTopAligned() {
        if (this.level == null) {
            return;
        }
        BlockState state = getBlockState();
        if (state.getBlock() instanceof FilterPressBottomBlock) {
            FilterPressBottomBlock.syncTopFacing(this.level, this.worldPosition, state);
        }
    }

    /** 查当前输入命中的配方（没有 ⇒ {@code null}）。 */
    private RecipeHolder<FilterPressRecipe> findRecipeHolder() {
        if (this.level == null) {
            return null;
        }
        FluidStack tankFluid = this.inputTank.getFluid();
        ItemStack clothStack = this.cloth.getStackInSlot(0);
        RecipeManager manager = this.level.getRecipeManager();
        Object version = manager.getRecipes();
        ResearchState researchState = this.level instanceof ServerLevel server
                ? ResearchSavedData.get(server).state() : null;
        if (this.recipeLookupCached
                && this.recipeLookupManager == manager
                && this.recipeLookupVersion == version
                && this.recipeLookupResearch == researchState
                && (researchState == null || this.recipeLookupDone.equals(researchState.done()))
                && this.recipeLookupFluid == tankFluid.getFluid()
                && this.recipeLookupFluidAmount == tankFluid.getAmount()
                && ItemStack.matches(this.recipeLookupCloth, clothStack)) {
            return this.recipeLookupHolder;
        }
        // 流体栈只读匹配（matches 只看种类与量），不再每 tick fluid.copy()。
        FilterPressRecipe.Input input = new FilterPressRecipe.Input(tankFluid, clothStack);
        RecipeHolder<FilterPressRecipe> holder = manager
                .getRecipeFor(ModRecipes.FILTER_PRESS.get(), input, this.level)
                .orElse(null);
        this.recipeLookupCached = true;
        this.recipeLookupManager = manager;
        this.recipeLookupVersion = version;
        this.recipeLookupResearch = researchState;
        this.recipeLookupDone = researchState == null ? Set.of() : Set.copyOf(researchState.done());
        this.recipeLookupFluid = tankFluid.getFluid();
        this.recipeLookupFluidAmount = tankFluid.getAmount();
        this.recipeLookupCloth = clothStack.copy();
        this.recipeLookupHolder = holder;
        return holder;
    }

    /**
     * 当前「挂着的配方」（{@link #activeRecipeId}）是否仍然适用于罐里的浆料种类 + 滤布
     * （只是量不够）。用于区分「缺料冻结」与「换配方清零」。
     */
    private boolean activeRecipeStillApplies() {
        if (this.level == null || this.activeRecipeId == null || this.activeRecipeId.isEmpty()) {
            return false;
        }
        ResourceLocation key = ResourceLocation.tryParse(this.activeRecipeId);
        if (key == null) {
            return false;
        }
        RecipeHolder<?> holder = this.level.getRecipeManager().byKey(key).orElse(null);
        if (holder == null || !(holder.value() instanceof FilterPressRecipe recipe)) {
            return false;
        }
        FluidStack in = this.inputTank.getFluid();
        if (in.isEmpty() || in.getFluid() != recipe.inputFluid().getFluid()) {
            return false;
        }
        return recipe.cloth().isEmpty()
                || this.cloth.getStackInSlot(0).is(recipe.cloth().get());
    }

    /**
     * <b>料与出料空间是否允许一次完整循环</b>：浆料够、滤布在、滤液罐装得下、
     * 滤饼槽放得下。只有这四条 <b>同时</b>成立才允许推进 / 结算。
     */
    private boolean canProcess(FilterPressRecipe recipe) {
        FluidStack need = recipe.inputFluid();
        if (need.isEmpty() || this.inputTank.getFluidAmount() < need.getAmount()
                || this.inputTank.getFluid().getFluid() != need.getFluid()) {
            return false;
        }
        if (recipe.cloth().isPresent()
                && !this.cloth.getStackInSlot(0).is(recipe.cloth().get())) {
            return false;
        }
        FluidStack out = recipe.outputFluid();
        if (!out.isEmpty()) {
            int simulated = this.outputTank.fill(out.copy(),
                    IFluidHandler.FluidAction.SIMULATE);
            if (simulated != out.getAmount()) {
                return false;
            }
        }
        ItemStack cakeOut = new ItemStack(recipe.result(), recipe.resultCount());
        return this.cake.insertItem(0, cakeOut, true).isEmpty();
    }

    /** 结算一次：扣浆料 / 滤布，产滤液 / 滤饼。调用前必须已过 {@link #canProcess}。 */
    private void finish(FilterPressRecipe recipe) {
        this.inputTank.drain(recipe.inputFluid().getAmount(), IFluidHandler.FluidAction.EXECUTE);
        if (recipe.cloth().isPresent()) {
            this.cloth.extractItem(0, 1, false);
        }
        if (!recipe.outputFluid().isEmpty()) {
            this.outputTank.fill(recipe.outputFluid().copy(), IFluidHandler.FluidAction.EXECUTE);
        }
        ItemStack cakeOut = new ItemStack(recipe.result(), recipe.resultCount());
        ItemStack rest = this.cake.insertItem(0, cakeOut, false);
        if (!rest.isEmpty() && this.level != null) {
            // 理论上前置条件已保证放得下；这里只兜底，防止吞产物。
            net.minecraft.world.level.block.Block.popResource(this.level, this.worldPosition,
                    rest);
        }
        this.setChanged();
        forceSync();
    }

    /** 归零进度（不碰输入 / 输出）。 */
    private void resetProgress() {
        if (this.progress != 0 || this.requiredTicks != 0) {
            this.progress = 0;
            this.requiredTicks = 0;
            setChanged();
            syncIfDue();
        }
    }

    // ── 外部接口（方块 / 能力 / BER 调用）──────────────────────────────────

    /** @return 进度 0..1（BER 压头下压用；无配方时 0） */
    public float getProgressFraction() {
        if (this.requiredTicks <= 0) {
            return 0.0F;
        }
        return Mth.clamp(this.progress / (float) this.requiredTicks, 0.0F, 1.0F);
    }

    /** @return 本 tick 是否在加工（客户端那份也同步得到） */
    public boolean isRunning() {
        return this.running;
    }

    /**
     * 顶块被拆时由 {@link FilterPressTopBlock#onRemove} 调用：立刻停（🔴 停机保留进度，不清
     * {@code progress}；顶块补回后从原进度续跑）。
     * <p>下一 tick 的 {@link #structureComplete()} 也会得到同样的结论；这里提前一拍。
     */
    public void onTopRemoved() {
        setRunning(false);
        setChanged();
        forceSync();
    }

    /**
     * 手动塞一件滤布（右键兜底路径）。
     *
     * @param stack 手里的滤布（只取 1 件尝试）
     * @return 是否塞进去了
     */
    public boolean insertCloth(ItemStack stack) {
        if (stack.isEmpty() || !stack.is(ModRareEarthItems.FILTER_CLOTH_ITEM.get())) {
            return false;
        }
        ItemStack rest = this.cloth.insertItem(0, stack.copyWithCount(1), false);
        return rest.isEmpty();
    }

    /**
     * 把内容物吐到世界（拆机时调用）。
     *
     * <p>物品（滤布 / 滤饼）逐个掉落；两个罐里的流体按<b>整桶</b>回收：
     * 每 1000 mB 换成流体自己的桶物品（{@link FluidUtil#getFilledBucket}，依赖
     * {@code propsXxx().bucket(...)} 已接好）；没有桶的流体不动它（留在罐里随方块消失）。
     * <p>⚠️ <b>不足 1000 mB 的零头仍会丢失</b>（原版没有无损倒出零头的办法）。
     * TODO(3a-2)：可考虑在拆机前提示玩家先抽空，或把零头折算成更小的容器。
     */
    public void dropContents() {
        if (this.level == null) {
            return;
        }
        for (int i = 0; i < this.cloth.getSlots(); i++) {
            ItemStack stack = this.cloth.getStackInSlot(i);
            if (!stack.isEmpty()) {
                net.minecraft.world.level.block.Block.popResource(this.level, this.worldPosition, stack);
                this.cloth.setStackInSlot(i, ItemStack.EMPTY);
            }
        }
        for (int i = 0; i < this.cake.getSlots(); i++) {
            ItemStack stack = this.cake.getStackInSlot(i);
            if (!stack.isEmpty()) {
                net.minecraft.world.level.block.Block.popResource(this.level, this.worldPosition, stack);
                this.cake.setStackInSlot(i, ItemStack.EMPTY);
            }
        }
        dropTankAsBuckets(this.inputTank);
        dropTankAsBuckets(this.outputTank);
    }

    /**
     * <b>把罐里的流体按整桶回收成桶物品</b>。
     *
     * <p>只有「流体有自己的桶」时才掉；{@link FluidUtil#getFilledBucket} 对无桶流体
     * 返回空栈，此时把刚抽出的那一份<b>填回去并停止</b>（不白丢）。
     */
    private void dropTankAsBuckets(FluidTank tank) {
        if (this.level == null) {
            return;
        }
        while (tank.getFluidAmount() >= FluidType.BUCKET_VOLUME) {
            FluidStack one = tank.drain(FluidType.BUCKET_VOLUME, IFluidHandler.FluidAction.EXECUTE);
            if (one.getAmount() < FluidType.BUCKET_VOLUME) {
                tank.fill(one, IFluidHandler.FluidAction.EXECUTE);
                break;
            }
            ItemStack bucket = FluidUtil.getFilledBucket(one);
            if (bucket.isEmpty()) {
                // 这种流体没有桶：还原，随方块一起消失（注释已说明）。
                tank.fill(one, IFluidHandler.FluidAction.EXECUTE);
                break;
            }
            net.minecraft.world.level.block.Block.popResource(this.level, this.worldPosition, bucket);
        }
    }

    // ── 能力：按面分派 ────────────────────────────────────────────────────

    /**
     * 被问那一面的相对面（世界方向 → 相对机器正面的面）。
     * <p>真值表在 {@link FilterPressPorts#relativeSide}；这里只把 MC 的
     * {@link Direction} 翻译成「2D 值 + 竖直标记」。
     */
    private FilterPressPorts.Side relative(Direction side) {
        BlockState state = getBlockState();
        Direction facing = state.hasProperty(FilterPressBottomBlock.FACING)
                ? state.getValue(FilterPressBottomBlock.FACING)
                : Direction.NORTH;
        int vertical = side == Direction.UP
                ? FilterPressPorts.VERTICAL_UP
                : side == Direction.DOWN
                        ? FilterPressPorts.VERTICAL_DOWN
                        : FilterPressPorts.VERTICAL_MIDDLE;
        int side2d = vertical == FilterPressPorts.VERTICAL_MIDDLE ? side.get2DDataValue() : 0;
        return FilterPressPorts.relativeSide(facing.get2DDataValue(), side2d, vertical);
    }

    /**
     * 面 → 物品能力。顶 / 前送滤布、前 / 底取滤饼，其余面 {@code null}。
     *
     * @param side 被问的那一面（可为 {@code null}）
     * @return 该面的物品能力；未开放的面返回 {@code null}（漏斗 / 机械臂看不到）
     */
    public IItemHandler itemHandlerFor(Direction side) {
        if (side == null) {
            return null;
        }
        return switch (FilterPressPorts.itemRole(relative(side))) {
            case NONE -> null;
            case CLOTH_IN -> this.clothView;
            case CAKE_OUT -> this.cakeView;
            case CLOTH_IN_CAKE_OUT -> this.bothView;
        };
    }

    /**
     * 面 → 流体能力。左 = 浆料进（只 fill）、右 = 滤液出（只 drain），其余面 {@code null}。
     *
     * @param side 被问的那一面（可为 {@code null}）
     * @return 该面的流体能力；未开放的面返回 {@code null}（管道不连）
     */
    public IFluidHandler fluidHandlerFor(Direction side) {
        if (side == null) {
            return null;
        }
        return switch (FilterPressPorts.fluidRole(relative(side))) {
            case NONE -> null;
            case SLURRY_IN -> this.inputFluidView;
            case FILTRATE_OUT -> this.outputFluidView;
        };
    }

    // ── 应力 ──────────────────────────────────────────────────────────────

    /**
     * 压滤机占用的应力（SU）。数值在 {@link FilterPressBalance#STRESS_SU}（占位，TODO）。
     *
     * <p>本机是<b>应力驱动</b>的机械（液压泵 / 压头），不接 FE ⇒ 不实现能量能力。
     */
    @Override
    public float calculateStressApplied() {
        return FilterPressBalance.STRESS_SU;
    }

    // ── 客户端同步（BER / 状态灯用）────────────────────────────────────────

    /** 按节流间隔把进度 / running 推给客户端。 */
    private void syncIfDue() {
        if (--this.syncCooldown > 0) {
            return;
        }
        this.syncCooldown = FilterPressBalance.PROGRESS_SYNC_TICKS;
        sendData();
    }

    /** 立即推一次（状态切换 / 结算时用）。 */
    private void forceSync() {
        this.syncCooldown = FilterPressBalance.PROGRESS_SYNC_TICKS;
        sendData();
    }

    /** running 变化时立刻推一次（客户端压头动画要马上停 / 开始）。 */
    private void setRunning(boolean running) {
        if (this.running != running) {
            this.running = running;
            setChanged();
            forceSync();
        }
    }

    // ── 存档 ──────────────────────────────────────────────────────────────

    @Override
    protected void read(CompoundTag tag, HolderLookup.Provider registries, boolean clientPacket) {
        super.read(tag, registries, clientPacket);
        this.cloth.deserializeNBT(registries, tag.getCompound(KEY_CLOTH));
        this.cake.deserializeNBT(registries, tag.getCompound(KEY_CAKE));
        this.inputTank.readFromNBT(registries, tag.getCompound(KEY_INPUT_TANK));
        this.outputTank.readFromNBT(registries, tag.getCompound(KEY_OUTPUT_TANK));
        this.progress = tag.getInt(KEY_PROGRESS);
        this.activeRecipeId = tag.contains(KEY_ACTIVE_RECIPE) ? tag.getString(KEY_ACTIVE_RECIPE) : "";
        this.requiredTicks = tag.getInt(KEY_REQUIRED);
        this.running = tag.getBoolean(KEY_RUNNING);
    }

    @Override
    protected void write(CompoundTag tag, HolderLookup.Provider registries, boolean clientPacket) {
        super.write(tag, registries, clientPacket);
        tag.put(KEY_CLOTH, this.cloth.serializeNBT(registries));
        tag.put(KEY_CAKE, this.cake.serializeNBT(registries));
        tag.put(KEY_INPUT_TANK, this.inputTank.writeToNBT(registries, new CompoundTag()));
        tag.put(KEY_OUTPUT_TANK, this.outputTank.writeToNBT(registries, new CompoundTag()));
        tag.putInt(KEY_PROGRESS, this.progress);
        tag.putString(KEY_ACTIVE_RECIPE, this.activeRecipeId == null ? "" : this.activeRecipeId);
        tag.putInt(KEY_REQUIRED, this.requiredTicks);
        tag.putBoolean(KEY_RUNNING, this.running);
    }

    // ── 能力包装 ──────────────────────────────────────────────────────────

    /**
     * <b>按面过滤的物品视图</b>：两个物理槽（0 = 滤布、1 = 滤饼），但只把
     * 该面允许的槽「看见 / 可插入 / 可抽取」暴露出去。
     *
     * <p>🔴 为什么要包一层而不是直接用 {@link ItemStackHandler}：
     * 顶面只该送滤布、底面只该取滤饼。直接把两个槽交给所有面，漏斗会在顶面
     * 把滤饼抽走、在底面把滤布塞进去 —— 「面特定 insert/extract」就名存实亡。
     */
    private final class ItemView implements IItemHandler {

        private final boolean clothAllowed;
        private final boolean cakeAllowed;

        ItemView(boolean clothAllowed, boolean cakeAllowed) {
            this.clothAllowed = clothAllowed;
            this.cakeAllowed = cakeAllowed;
        }

        /** 该下标是否对本视图可见。 */
        private boolean visible(int slot) {
            return slot == 0 ? this.clothAllowed : slot == 1 && this.cakeAllowed;
        }

        @Override
        public int getSlots() {
            return 2;
        }

        @Override
        public ItemStack getStackInSlot(int slot) {
            if (!visible(slot)) {
                return ItemStack.EMPTY;
            }
            return slot == 0 ? cloth.getStackInSlot(0) : cake.getStackInSlot(0);
        }

        @Override
        public ItemStack insertItem(int slot, ItemStack stack, boolean simulate) {
            if (slot != 0 || !this.clothAllowed || !stack.is(ModRareEarthItems.FILTER_CLOTH_ITEM.get())) {
                return stack;
            }
            return cloth.insertItem(0, stack, simulate);
        }

        @Override
        public ItemStack extractItem(int slot, int amount, boolean simulate) {
            if (slot != 1 || !this.cakeAllowed) {
                return ItemStack.EMPTY;
            }
            return cake.extractItem(0, amount, simulate);
        }

        @Override
        public int getSlotLimit(int slot) {
            return FilterPressBalance.SLOT_LIMIT;
        }

        @Override
        public boolean isItemValid(int slot, ItemStack stack) {
            return slot == 0 && this.clothAllowed
                    && stack.is(ModRareEarthItems.FILTER_CLOTH_ITEM.get());
        }
    }

    /**
     * <b>单向流体视图</b>：包一个 {@link FluidTank}，只开 fill 或只开 drain。
     * <p>左面 = 进料罐（只 fill）、右面 = 产品罐（只 drain）。其余方向由
     * {@link #fluidHandlerFor} 返回 {@code null}，连能力都不给。
     */
    private static final class FluidView implements IFluidHandler {

        private final FluidTank tank;
        private final boolean canFill;
        private final boolean canDrain;

        FluidView(FluidTank tank, boolean canFill, boolean canDrain) {
            this.tank = tank;
            this.canFill = canFill;
            this.canDrain = canDrain;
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
            return this.canFill
                    && (this.tank.getFluid().isEmpty()
                            || this.tank.getFluid().getFluid() == stack.getFluid());
        }

        @Override
        public int fill(FluidStack resource, FluidAction action) {
            return this.canFill ? this.tank.fill(resource, action) : 0;
        }

        @Override
        public FluidStack drain(FluidStack resource, FluidAction action) {
            return this.canDrain ? this.tank.drain(resource, action) : FluidStack.EMPTY;
        }

        @Override
        public FluidStack drain(int maxDrain, FluidAction action) {
            return this.canDrain ? this.tank.drain(maxDrain, action) : FluidStack.EMPTY;
        }
    }
}

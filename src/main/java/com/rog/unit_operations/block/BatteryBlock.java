/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import java.util.List;

import javax.annotation.Nullable;

import com.mojang.serialization.MapCodec;
import com.rog.unit_operations.blockentity.BatteryBlockEntity;
import com.rog.unit_operations.blockentity.BatteryStructureManager;
import com.rog.unit_operations.bootstrap.ModBattery;
import com.rog.unit_operations.bootstrap.ModDataComponents;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.level.material.PushReaction;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;

/**
 * <b>储能电池方块基类（9 档 T0–T8，蓄能罐外观 + 多盒细化模型）</b> —— 设计定稿
 * {@code 预览/储能电池-20261229/设计.md} §5；2026-12-29 合并改版。
 *
 * <h2>🔴 合并逻辑（与 Create 流体储罐同型：方形截面 1×1 / 2×2 / 3×3 × 竖向任意高度）</h2>
 * <ul>
 *   <li>只有<b>同档</b>（同一个 block id）面相邻才可能合并；连通块必须是完整正方形截面
 *       （边长 1/2/3）× 竖向连续任意层柱体（形状判定在 {@link BatteryStructure}，世界重算在
 *       {@code BatteryStructureManager}）。满足 ⇒ 整个连通块合并为一个整体、共享能量池
 *       （容量 / 充放速率 = 单块 × 块数）；不满足 ⇒ 整个连通块不合并、每块独立 1×1×1。</li>
 *   <li>六个布尔 {@link #CN}/{@link #CS}/{@link #CE}/{@link #CW}/{@link #CU}/{@link #CD}
 *       保留（64 态不变）：只有属于同一合法合并柱体的同档邻格才为 true（连纹 / 贴图掩码与
 *       模型贴齐都服从合并口径）；非法连通块 / 异档邻格六位全 false，各自保留完整边框。</li>
 *   <li>不排 tick：{@link #getStateForPlacement} 只读预览、{@link #updateShape} 只读计算目标
 *       六位；能量合并 / 重排在放置（{@code setPlacedBy} / {@code onLoad}）与破坏
 *       （{@link #onRemove}）事件里由结构管理器统一处理。</li>
 * </ul>
 *
 * <h2>🔴 9 档全部可充（无 depleted 态）</h2>
 * 2026-12-29 终稿：干电池改为普通物品（不再有方块 / {@code depleted}），电池方块 9 档
 * T0–T8 全部可充、满充满放 1:1 无损耗；没有 {@code depleted} 属性与子类。
 *
 * <h2>🔴 拆下带电（数据组件）与拆放守恒</h2>
 * <ul>
 *   <li>{@link #getDrops}：默认战利品表掉自身；有 BE 时调
 *       {@code BatteryStructureManager.takeDropShare} 从结构池取出 {@code floor(S/N)} 写
 *       {@code unit_operations:battery_charge}（0 不写 ⇒ 空电可堆叠）；爆炸走同一路径。</li>
 *   <li>{@link #onRemove}：移除前把剩余存量按新形状比例分回剩余单元（拆分 / 溶解 / 非法化
 *       总能量守恒）；{@link #getCloneItemStack} 创造中键只复制份额不扣池。</li>
 *   <li>{@link #setPlacedBy}：放置时读组件 → {@code BE.setStored(clamp(0, capacity))}，
 *       立刻 {@code recomputeAt} 并入邻近合法柱体池（容量 ×块数，溢出 clamp）。</li>
 *   <li>不要求正确工具（{@code requiresCorrectToolForDrops} 不设）；活塞推不动
 *       （{@code PushReaction.BLOCK}）；漏斗不搬；碰撞 / 选择框仍整格。</li>
 * </ul>
 *
 * <h2>🔴 读数</h2>
 * 比较器输出整池 {@code floor(15 × stored / capacity)}；右键空手动作栏读数（见 BE
 * {@code sendReadout}）；护目镜 / 物品 tooltip 由 BE / BlockItem 负责；无 GUI、无 tick；
 * 静态外观是普通全方块（满立方 16×16×16）：单块与合并结构顶面一律平齐、无任何凸起、无 BER。
 */
public class BatteryBlock extends Block implements EntityBlock {

    /** 北邻（-Z）同档。语义与 V4ConnectedBlock 同名属性一致。 */
    public static final BooleanProperty CN = BooleanProperty.create("cn");
    /** 南邻（+Z）同档。 */
    public static final BooleanProperty CS = BooleanProperty.create("cs");
    /** 东邻（+X）同档。 */
    public static final BooleanProperty CE = BooleanProperty.create("ce");
    /** 西邻（-X）同档。 */
    public static final BooleanProperty CW = BooleanProperty.create("cw");
    /** 上邻（+Y）同档。 */
    public static final BooleanProperty CU = BooleanProperty.create("cu");
    /** 下邻（-Y）同档。 */
    public static final BooleanProperty CD = BooleanProperty.create("cd");

    private final BatteryTier tier;

    /**
     * @param tier       档位（数值 + 贴图配色分支）
     * @param properties 方块属性（由 {@link ModBattery} 统一给：活塞推不动 / 不需正确工具）
     */
    public BatteryBlock(BatteryTier tier, BlockBehaviour.Properties properties) {
        super(properties);
        this.tier = tier;
        // 默认态 = 六向全 false（孤立块外观；放置时由 getStateForPlacement 覆盖）
        registerDefaultState(defaultBlockState()
                .setValue(CN, false)
                .setValue(CS, false)
                .setValue(CE, false)
                .setValue(CW, false)
                .setValue(CU, false)
                .setValue(CD, false));
    }

    /** @return 本方块所属档位。 */
    public BatteryTier tier() {
        return tier;
    }

    @Override
    protected MapCodec<? extends BatteryBlock> codec() {
        return simpleCodec(props -> new BatteryBlock(tier, props));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(CN, CS, CE, CW, CU, CD);
    }

    /**
     * 方向 → 布尔属性（唯一映射入口）。
     *
     * @param direction 世界方向
     * @return {@code cn/cs/ce/cw/cu/cd}
     */
    public static BooleanProperty property(Direction direction) {
        return switch (direction) {
            case NORTH -> CN;
            case SOUTH -> CS;
            case EAST -> CE;
            case WEST -> CW;
            case UP -> CU;
            case DOWN -> CD;
        };
    }

    /**
     * 放置预览：把本格虚拟当作本档方块，只有「放置后所在连通块是合法柱体（方形截面
     * 1×1 / 2×2 / 3×3 × 竖向任意高度，同档）」时该方向同档邻格才连纹；非法形状
     * （1×2 长条 / L 形…）六位全 false（各自保留完整边框）。
     */
    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        Level level = context.getLevel();
        BlockPos pos = context.getClickedPos();
        return BatteryStructureManager.previewPlacementState(level, pos, this, defaultBlockState());
    }

    /**
     * 邻居变化时只读算出本格六个连纹位：同一合法合并柱体内的同档邻格才连；
     * 不排 tick、不写世界（能量重排由 setPlacedBy / onLoad / onRemove 事件重算）。
     */
    @Override
    protected BlockState updateShape(BlockState state, Direction direction, BlockState neighborState,
                                     LevelAccessor level, BlockPos pos, BlockPos neighborPos) {
        return BatteryStructureManager.shapeStateFor(level, pos, this, state);
    }

    /** 结构旋转：六位按旋转后的方向重新落位（保留 depleted 等其它属性）。 */
    @Override
    protected BlockState rotate(BlockState state, Rotation rotation) {
        BlockState out = state;
        for (Direction d : Direction.values()) {
            out = out.setValue(property(rotation.rotate(d)), state.getValue(property(d)));
        }
        return out;
    }

    /** 结构镜像：六位按镜像后的方向重新落位（保留 depleted 等其它属性）。 */
    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        BlockState out = state;
        for (Direction d : Direction.values()) {
            out = out.setValue(property(mirror.mirror(d)), state.getValue(property(d)));
        }
        return out;
    }

    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new BatteryBlockEntity(pos, state);
    }

    // ── 读数 / 交互 ─────────────────────────────────────────────────────────

    /** 比较器输出：floor(15 × stored / capacity)（设计 §5.2）。 */
    @Override
    protected boolean hasAnalogOutputSignal(BlockState state) {
        return true;
    }

    @Override
    protected int getAnalogOutputSignal(BlockState state, Level level, BlockPos pos) {
        if (!(level.getBlockEntity(pos) instanceof BatteryBlockEntity battery) || battery.capacity() <= 0) {
            return 0;
        }
        int out = (int) ((15L * battery.stored()) / battery.capacity());
        return Math.max(0, Math.min(15, out));
    }

    /** 空手右键：动作栏读数（普通一行电量；潜行加一行最大充放 / 满充满放无损耗，由 BE 组装文案）。 */
    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos,
                                               Player player, BlockHitResult hitResult) {
        if (!(level.getBlockEntity(pos) instanceof BatteryBlockEntity battery)) {
            return InteractionResult.PASS;
        }
        if (!level.isClientSide) {
            battery.sendReadout(player, player.isShiftKeyDown());
        }
        return InteractionResult.sidedSuccess(level.isClientSide);
    }

    // ── 拆下带电（数据组件）────────────────────────────────────────────────

    /**
     * 破坏掉落：先走战利品表（掉自身），再由 {@link BatteryStructureManager#takeDropShare}
     * 读取/记录本块应得份额 {@code floor(S / N)}（不在掉落阶段扣池：玩家生存原版是先
     * onRemove 后 getDrops，爆炸先 getDrops 后移除；扣池统一在 {@link #onRemove} 里做一次），
     * &gt; 0 才写 {@code unit_operations:battery_charge}（0 不写 ⇒ 空电可堆叠）；剩余
     * {@code S'} 由 {@link #onRemove} 按新形状比例分回剩余块（总能量守恒）。
     */
    @Override
    protected List<ItemStack> getDrops(BlockState state, LootParams.Builder params) {
        List<ItemStack> drops = super.getDrops(state, params);
        BlockEntity be = params.getOptionalParameter(LootContextParams.BLOCK_ENTITY);
        if (be instanceof BatteryBlockEntity battery) {
            long share = BatteryStructureManager.takeDropShare(battery);
            if (share > 0) {
                for (ItemStack stack : drops) {
                    if (stack.is(asItem())) {
                        stack.set(ModDataComponents.BATTERY_CHARGE.get(), share);
                    }
                }
            }
        }
        return drops;
    }

    /**
     * 创造中键：复制当前电量（stored &gt; 0 才写组件）。
     * <p>🔴 覆写 NeoForge 的敏感版重载（{@code IBlockExtension#getCloneItemStack(BlockState,
     * HitResult, LevelReader, BlockPos, Player)}，原版两参版已标 {@code @Deprecated}）；
     * 默认实现会转回旧版 ⇒ 只覆写旧版在部分客户端流程里拿不到组件。
     */
    @Override
    public ItemStack getCloneItemStack(BlockState state, HitResult target, LevelReader level,
                                       BlockPos pos, Player player) {
        ItemStack stack = new ItemStack(this);
        if (level.getBlockEntity(pos) instanceof BatteryBlockEntity battery) {
            long share = BatteryStructureManager.shareForClone(battery);
            if (share > 0) {
                stack.set(ModDataComponents.BATTERY_CHARGE.get(), share);
            }
        }
        return stack;
    }

    /**
     * 放置：读物品组件 → {@code BE.setStored(clamp(0, capacity))}（缺组件 = 0）灌进新块
     * 自己的 storage，再立刻按当前连通块重算结构（合并进附近合法柱体 / 溶解旧的非法化
     * 结构；溢出 clamp）。
     */
    @Override
    public void setPlacedBy(Level level, BlockPos pos, BlockState state, @Nullable LivingEntity placer,
                            ItemStack stack) {
        super.setPlacedBy(level, pos, state, placer, stack);
        if (level.getBlockEntity(pos) instanceof BatteryBlockEntity battery) {
            Long charge = stack.get(ModDataComponents.BATTERY_CHARGE.get());
            battery.setStored(charge == null ? 0 : charge);
            if (!level.isClientSide) {
                BatteryStructureManager.recomputeAt(level, pos);
            }
        }
    }

    /**
     * 方块移除（玩家 / 爆炸 / 命令 / 创造）：在 {@code super.onRemove} 移走 BE 之前，
     * 把旧结构剩余存量按新形状重排（{@link BatteryStructureManager#onRemoved}）。
     * 仅当旧方块真的被换成别的方块时触发；仅改六位 blockstate 的视觉刷新（同 block）
     * 不会进来。
     */
    @Override
    protected void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState,
                            boolean movedByPiston) {
        if (!state.is(newState.getBlock()) && !level.isClientSide && level.getBlockEntity(pos) instanceof BatteryBlockEntity battery) {
            BatteryStructureManager.onRemoved(level, pos, this, battery);
        }
        super.onRemove(state, level, pos, newState, movedByPiston);
    }

    /**
     * 方块属性的统一入口（由 {@link ModBattery} 调）：
     * 实心整块、活塞推不动、<b>不设</b> {@code requiresCorrectToolForDrops}
     * （任何方式破坏都掉带电梯，设计 §5.2）。
     *
     * @param tier 档位（当前只用于未来按档位调硬度 / 音效；7 档统一）
     * @return 方块属性
     */
    public static BlockBehaviour.Properties properties(BatteryTier tier) {
        // 普通全方块满立方（无凸起 / 无动态渲染 / 无 ticker / 无 BER）
        return BlockBehaviour.Properties.of()
                .mapColor(net.minecraft.world.level.material.MapColor.METAL)
                .strength(3.0F, 4.0F)
                .sound(net.minecraft.world.level.block.SoundType.METAL)
                .pushReaction(PushReaction.BLOCK);
    }
}

/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.rog.unit_operations.blockentity.GasTankBlockEntity;

import com.simibubi.create.content.equipment.wrench.IWrenchable;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.level.block.state.properties.EnumProperty;

import net.neoforged.neoforge.common.util.DeferredSoundType;

/**
 * <b>储气罐（{@code unit_operations:gas_tank}）</b> —— Create 官方中文「流体储罐」的气体版。
 *
 * <h2>🔴 2026-10-06（P6）：不再继承 Create 的 {@code FluidTankBlock}</h2>
 * 用户口径（{@code 思路-自建气体管网.md} §〇 裁定 3/5）：
 * 「<b>完全隔离，只借鉴行为模式</b> —— 连接吸附 / 六向状态机 / 压力观感 / 扳手手势<b>照学</b>，
 * 实现自己写」。整条气体线四件（管道 ✅ / 阀门 ✅ / 分气池 ✅ / <b>储气罐 ← 本件</b>）都不再
 * 继承 Create 的流体类。
 * <p>⇒ 本类现在是<b>原版 {@link Block} + {@link EntityBlock} + {@link IWrenchable}</b>；
 * 父类白送的那几样全部自己写了一遍：
 * <table border="1">
 *   <caption>Create 白送 → 本波的自建落点</caption>
 *   <tr><th>白送的东西</th><th>现在的落点</th></tr>
 *   <tr><td>状态属性 {@code top} / {@code bottom} / {@code shape}（6 值）</td>
 *       <td>{@link #TOP} / {@link #BOTTOM} / {@link #SHAPE} —— <b>属性名与 6 个值名逐个沿用</b>，
 *           {@code blockstates/gas_tank.json} 的 <b>24 个变体键一字不改</b>，老存档按名读回</td></tr>
 *   <tr><td>放下即合并 / 挖掉即裂开 / 外形自适应</td>
 *       <td>{@link #onPlace} / {@link #onRemove} / {@link #updateShape} <b>只标脏</b>，
 *           真正的重算在 {@code GasTankBlockEntity#serverTick} 的<b>下一拍</b>
 *           （算法住纯类 {@link GasTankMerge}，一次 O(w²h ≤ 27) 扫描，绝不每 tick 算）</td></tr>
 *   <tr><td>扳手切窗（{@code toggleWindows}）</td>
 *       <td>{@link #onWrenched} —— 转发给控制器的 BE（语义同 Create）</td></tr>
 *   <tr><td>比较器输出</td>
 *       <td>{@link #getAnalogOutputSignal} —— 走纯函数 {@link GasTankMerge#redstoneLevel}</td></tr>
 *   <tr><td>罐体音效（SILENCED_METAL）</td>
 *       <td>{@link #getSoundType} —— 复刻 Create 的低音量金属音（{@code 0.1} 音量 / {@code 1.5} 音高）</td></tr>
 *   <tr><td>护目镜读数</td><td>BE 侧 {@code GasTankBlockEntity#addToGoggleTooltip}（罐内容 + 混合气成分明细）</td></tr>
 *   <tr><td>蒸汽锅炉</td><td>🔴 <b>整条不存在</b>（旧实现也只是「屏蔽掉」，见 {@code ModGasTank} 能力口径）</td></tr>
 * </table>
 *
 * <h2>🔴 外形的硬约束（用户与 Create 双方锁死，本轮不放宽）</h2>
 * 底面必须是<b>正方形</b>（1×1 / 2×2 / 3×3），只能沿 <b>Y</b> 长高
 * ⇒ 用户要的「单格 / 2×2×2 / 3×3×3」都成立；「1×3 横排」「L 形」不成立。
 * <p>🔴 工程里还挂着用户<b>未拍板</b>的「T3 立式是否落盘 / 横排不能连体」两件事
 * ⇒ <b>本轮不许改外观、不许改变体数</b>（{@code blockstates/gas_tank.json} 一字不动）。
 *
 * <h2>⚠️ 不画液面</h2>
 * 本 BE 类型<b>不挂</b> {@code FluidTankRenderer}（用户拍板「玩家用护目镜看即可」）——
 * 与旧实现同一条口径，没有回归面。
 *
 * @see GasTankMerge 合并 / 容量 / shape / 比较器四条口径的唯一真相源（纯类）
 * @see GasTankBlockEntity 控制器指针 / 容量账 / 重建 / 护目镜
 * @see com.rog.unit_operations.bootstrap.ModGasTank 注册表（方块 / BE 类型 / 方块物品 / 能力重登）
 */
public class GasTankBlock extends Block implements EntityBlock, IWrenchable {

    /**
     * <b>{@code shape} 属性的 6 个值</b> —— 名与序与 Create {@code FluidTankBlock$Shape}
     * <b>逐字相同</b>（{@code blockstates/gas_tank.json} 的变体键用的就是这些串）。
     * <p>🔴 枚举序必须与 {@link GasTankMerge} 的 {@code SHAPE_*} 常量一一对应：BE 用下标
     * （来自纯类）选枚举值，错位会把变体指向错误的模型（静默错位）。
     */
    public enum Shape implements StringRepresentable {

        /** 无窗。 */
        PLAIN("plain"),
        /** 一整圈窗。 */
        WINDOW("window"),
        /** 2×2 开窗：西北角。 */
        WINDOW_NW("window_nw"),
        /** 2×2 开窗：西南角。 */
        WINDOW_SW("window_sw"),
        /** 2×2 开窗：东北角。 */
        WINDOW_NE("window_ne"),
        /** 2×2 开窗：东南角。 */
        WINDOW_SE("window_se");

        private final String id;

        Shape(String id) {
            this.id = id;
        }

        @Override
        public String getSerializedName() {
            return id;
        }

        /**
         * 下标 → 值（下标来自纯类 {@link GasTankMerge#shapeIndex}）。
         *
         * @param index 0..5
         * @return 对应形状
         */
        public static Shape byIndex(int index) {
            return values()[index];
        }
    }

    /**
     * <b>顶盖</b> —— 名沿用旧父类（{@code top}）；`该格 Y == 控制器 Y + height − 1`。
     * <p>🔴 名字不许改：它是 blockstate 变体键与存档里那一格状态的键。
     */
    public static final BooleanProperty TOP = BooleanProperty.create("top");

    /**
     * <b>底盖</b> —— 名沿用旧父类（{@code bottom}）；`该格 Y == 控制器 Y`。
     */
    public static final BooleanProperty BOTTOM = BooleanProperty.create("bottom");

    /**
     * <b>窗形</b> —— 名沿用旧父类（{@code shape}），6 个值名见 {@link Shape}。
     */
    public static final EnumProperty<Shape> SHAPE = EnumProperty.create("shape", Shape.class);

    /**
     * <b>罐体音效</b> —— 复刻 Create {@code AllSoundEvents.SILENCED_METAL}
     * （金属五音、音量 {@code 0.1f}、音高 {@code 1.5f}）。
     * <p>旧实现靠父类 {@code getSoundType} 白送；脱离后自己给（不改会变成
     * {@code machineProperties} 里的全音量金属音 —— 是<b>听感回归</b>，不是外观）。
     */
    private static final SoundType SILENCED_METAL = new DeferredSoundType(0.1F, 1.5F,
            () -> SoundEvents.METAL_BREAK, () -> SoundEvents.METAL_STEP,
            () -> SoundEvents.METAL_PLACE, () -> SoundEvents.METAL_HIT,
            () -> SoundEvents.METAL_FALL);

    /**
     * @param properties 方块属性（复用 {@code ModGasBlocks.machineProperties()}
     *                   —— 与气体族其余机件同口径：金属色、石级硬度、需镐、金属声、
     *                   {@code noOcclusion()}、活塞推不动、非红石导体）
     */
    public GasTankBlock(Properties properties) {
        super(properties);
        // 🔴 默认态：TOP=true / BOTTOM=true / SHAPE=WINDOW —— 三个值与旧父类逐字同。
        //    🔴 2026-10-06 更正（用户原话「储罐的默认放置是要带窗的，而不是全封死的」）：
        //    本段旧句自认"放下后第一次重建会把它改成本格真实的值（单格 ⇒ plain）"
        //    —— 那是 window 初值为 false 时的旧行为，**与本波用户口径冲突**。
        //    本波把 BE 的 window 初值改成 true（见 GasTankBlockEntity#window）
        //    ⇒ 单格重建后是 SHAPE_WINDOW，默认态与重建结果**不再自相矛盾**。
        //    沿革（旧句逐字留此，可核对）：「🔴 默认态与旧父类逐字同：TOP=true /
        //    BOTTOM=true / SHAPE=WINDOW。放下后第一次重建会把它改成本格真实的值
        //    （单格 ⇒ plain）。」
        //    🔴 2026-12-28 用户拍板「选A改为无窗方案」：默认态 SHAPE 改回 PLAIN，
        //    与 BE 的 window 初值 false 自洽（新放置无窗；带窗模型/贴图保留，
        //    玩家仍可用扳手开窗）。
        registerDefaultState(defaultBlockState()
                .setValue(TOP, true)
                .setValue(BOTTOM, true)
                .setValue(SHAPE, Shape.PLAIN));
    }

    /**
     * <b>状态定义：三个属性一次登记齐</b>（名与旧父类逐字同）。
     * <p>🔴 不调 super：原版 {@link Block} 是空实现；重复 {@code add} 会抛异常。
     */
    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(TOP, BOTTOM, SHAPE);
    }

    /**
     * <b>本状态是不是储气罐</b> —— 旧父类 {@code FluidTankBlock.isTank} 的逐字等价
     * （那边是 {@code instanceof FluidTankBlock}）。
     *
     * @param state 待判的方块状态
     * @return 是本方的罐 ⇒ {@code true}
     */
    public static boolean isTank(BlockState state) {
        return state.getBlock() instanceof GasTankBlock;
    }

    // ── 方块实体 ───────────────────────────────────────────────────────────

    /** 🔴 造<b>我们自己的</b> BE —— 漏了它就是「长得像储罐的普通方块」。 */
    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new GasTankBlockEntity(pos, state);
    }

    /**
     * <b>挂服务端 ticker</b>（下一拍重建 + 节流同步给客户端）。
     * <p>客户端返回 {@code null}（不白跑）；写法照 {@code GasValveBlock#getTicker}。
     */
    @Override
    public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level level, BlockState state,
                                                                  BlockEntityType<T> type) {
        if (level.isClientSide) {
            return null;
        }
        return (lvl, pos, st, be) -> {
            if (be instanceof GasTankBlockEntity tank) {
                tank.serverTick();
            }
        };
    }

    // ── 合并 / 裂开：只标脏，下一拍由 BE 重算 ─────────────────────────────

    /**
     * <b>放下</b>：叫醒本格与六邻的罐，让包含新格子的棱柱<b>下一拍</b>重算。
     *
     * <p>🔴 本格自己的 BE 刚建出来、{@code updateConnectivity} 初值就是 {@code true}
     * ⇒ 「新格必重算」不依赖本方法；本方法补的是<b>邻居</b>（它们可能是同一条棱柱的
     * 成员/控制器）。
     *
     * <p>🔸 与旧父类的两处早退同款：方块没换（同块替换）⇒ 直接返回；活塞推来的 ⇒ 返回。
     */
    @Override
    protected void onPlace(BlockState state, Level level, BlockPos pos, BlockState oldState,
                           boolean movedByPiston) {
        if (oldState.getBlock() == state.getBlock() || movedByPiston) {
            return;
        }
        wakeNeighbours(level, pos);
    }

    /**
     * <b>被拆 / 被替换</b>：叫醒六邻 —— 少了一格的那条棱柱要重算（该裂开的裂开、
     * 该缩容的缩容）。<b>气留在控制器那一格，其余格不 carry</b>（见 BE 的重建口径）。
     */
    @Override
    public void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState,
                         boolean movedByPiston) {
        if (!level.isClientSide
                && (state.getBlock() != newState.getBlock() || !newState.hasBlockEntity())) {
            // 🔴 必须叫醒**旧棱柱里的每一格**，不能只叫醒六邻：斜角那一格（例如 2×2×2
            //    顶层被挖掉一角后剩下的对角残格）与拆点不是面相邻，只叫六邻会把它的
            //    控制器指针与 bottom/top/shape 留在旧值上（静默错模型 + 指到已失效的控制器）。
            if (level.getBlockEntity(pos) instanceof GasTankBlockEntity removed) {
                wakeFormerPrism(level, removed);
            }
            wakeNeighbours(level, pos);
        }
        super.onRemove(state, level, pos, newState, movedByPiston);
    }

    /**
     * 把「被拆那一格原本所属的那条棱柱」里的每一格标脏。
     *
     * <p>🔴 从 BE <b>自己的字段</b>反推旧棱柱（{@code controller} 指针 / 控制器的
     * {@code width}·{@code height}），<b>不</b>读世界状态 —— {@code onRemove} 里那一格的
     * 方块态可能已经被换成新的了（拆掉的正是它自己）。
     *
     * @param level 世界
     * @param be    被拆那一格（此刻仍在）的 BE
     */
    private static void wakeFormerPrism(Level level, GasTankBlockEntity be) {
        GasTankBlockEntity controller = be.getControllerBE();
        if (controller == null) {
            wake(level, be.getBlockPos());
            return;
        }
        BlockPos origin = controller.getBlockPos();
        int width = controller.getWidth();
        int height = controller.getHeight();
        for (int dy = 0; dy < height; dy++) {
            for (int dx = 0; dx < width; dx++) {
                for (int dz = 0; dz < width; dz++) {
                    wake(level, origin.offset(dx, dy, dz));
                }
            }
        }
    }

    /**
     * <b>邻居变了</b>：只要<b>新邻居是罐</b>（刚放下的那种）就标脏自己。
     *
     * <p>🔴 <b>刻意只认「新邻居是罐」</b>：邻居<b>被拆</b>的那条路由 {@link #onRemove}
     * 覆盖（被拆方块自己叫醒六邻），所以这里不需要管「变成空气」的邻居；反过来，
     * 若对任何邻居变化都标脏，罐子旁边一段红石线抖一下就会拖着整条棱柱重建
     * （性能口径见设计文档 §5.2）。
     */
    @Override
    protected void neighborChanged(BlockState state, Level level, BlockPos pos,
                                   Block neighborBlock, BlockPos neighborPos, boolean movedByPiston) {
        if (!level.isClientSide && level.getBlockState(neighborPos).getBlock() instanceof GasTankBlock) {
            wake(level, pos);
        }
        super.neighborChanged(state, level, pos, neighborBlock, neighborPos, movedByPiston);
    }

    /**
     * <b>下方变了</b>：旧父类的同款早退（下面不再是罐 ⇒ 标脏，处理「底盖被抽掉」）。
     *
     * @param state       本方块状态
     * @param direction   哪一面变了
     * @param neighbour   那一面的新状态
     * @param level       世界视图
     * @param pos         本格
     * @param neighborPos 邻格
     * @return 本状态（本类不改状态）
     */
    @Override
    public BlockState updateShape(BlockState state, Direction direction, BlockState neighbour,
                                  LevelAccessor level, BlockPos pos, BlockPos neighborPos) {
        if (direction == Direction.DOWN && neighbour.getBlock() != state.getBlock()) {
            wake(level, pos);
        }
        return state;
    }

    /** 叫醒六邻（若是罐）。 */
    private static void wakeNeighbours(Level level, BlockPos pos) {
        for (Direction d : Direction.values()) {
            wake(level, pos.relative(d));
        }
    }

    /** 把一格（若是我们的罐 BE）标成「下一拍重建」。 */
    private static void wake(LevelAccessor level, BlockPos pos) {
        if (level.getBlockEntity(pos) instanceof GasTankBlockEntity tank) {
            tank.markConnectivityDirty();
        }
    }

    // ── 扳手切窗（旧父类 onWrenched → BE toggleWindows）────────────────────

    /**
     * <b>扳手右键 ⇒ 切窗</b>（转发给控制器那一格的 BE，语义同 Create）。
     *
     * @param state   被点的方块状态
     * @param context 使用上下文
     * @return 恒 {@code SUCCESS}（与 Create 同：拧一下总有个动作）
     */
    @Override
    public InteractionResult onWrenched(BlockState state, UseOnContext context) {
        if (context.getLevel().getBlockEntity(context.getClickedPos())
                instanceof GasTankBlockEntity tank) {
            tank.toggleWindows();
        }
        return InteractionResult.SUCCESS;
    }

    // ── 比较器 ─────────────────────────────────────────────────────────────

    /** 本罐<b>有</b>比较器读数（读控制器那一格的充盈比）。 */
    @Override
    public boolean hasAnalogOutputSignal(BlockState state) {
        return true;
    }

    /**
     * <b>比较器输出</b> —— 控制器那格的充盈比 → 0..15 红石等级。
     * <p>公式住纯类 {@link GasTankMerge#redstoneLevel}（离线可断言）。
     *
     * @param state 本方块状态
     * @param level 世界
     * @param pos   本格位置
     * @return 0..15（空 = 0、有一滴 = 1、满 = 15）
     */
    @Override
    public int getAnalogOutputSignal(BlockState state, Level level, BlockPos pos) {
        if (!(level.getBlockEntity(pos) instanceof GasTankBlockEntity tank)) {
            return 0;
        }
        GasTankBlockEntity controller = tank.getControllerBE();
        if (controller == null) {
            return 0;
        }
        return GasTankMerge.redstoneLevel(
                controller.getTankInventory().getFluidAmount(),
                controller.getTankInventory().getCapacity());
    }

    // ── 音效（复刻 Create SILENCED_METAL）──────────────────────────────────

    /** @return 罐体音效（低音量金属音，见 {@link #SILENCED_METAL}）。 */
    @Override
    public SoundType getSoundType(BlockState state, LevelReader level, BlockPos pos, Entity entity) {
        return SILENCED_METAL;
    }
}

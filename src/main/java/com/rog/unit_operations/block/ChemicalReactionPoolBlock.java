/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;


import com.simibubi.create.content.equipment.wrench.IWrenchable;
import com.simibubi.create.content.processing.basin.BasinBlock;
import com.simibubi.create.content.processing.basin.BasinBlockEntity;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * <b>已退役：原化学反应池方块（Create 工作盆子类）</b> —— 现仅作静态朝向工具 +
 * 电解池兼容引用（{@code ElectrolysisCellBlock} 仍调 {@link #facingIndex} /
 * {@link #rotateHorizontal} / {@link #clockwiseSteps}）。
 *
 * <p>🔴 2026-12-26 化学池新配方体系：{@code chemistry_pool} / {@code chemistry_pool_terminal}
 * 两个方块 id 已改挂 {@code ChemistryPoolBlock}（不再继承工作盆）；本类<b>不再被
 * ModPoolBlocks 注册</b>，也不再覆盖 {@code getBlockEntityType()}（化学池 BE 类型已换成
 * {@code ChemistryPoolBlockEntity}）。保留文件只为电解池的静态引用与既有自测源码锚点。
 *
 * <h2>（沿革）为什么曾经是「继承工作盆」</h2>
 * <b>化学反应池</b> —— Create 工作盆（{@link BasinBlock}）的子类。
 *
 * <h2>🔴 为什么是「继承工作盆」而不是「复刻一个盆」</h2>
 * 用户要的是「一个能收料、能接管道、能被上方操作者搅拌的池子」——
 * 那正是工作盆已经实现并调好的那一整套（开口形状、掉落物入盆、
 * 输入/输出双份库存、双份流体罐、护目镜读数、扳手旋转、比较器输出）。
 * 复刻一份 = 把上面每一条都重写一遍，且每条都可能悄悄漂移。
 *
 * <h2>🔴 我们必须自己接的那一根线：方块实体类型</h2>
 * {@link BasinBlock#getBlockEntityType()} 返回的是 <b>Create 自己的</b>
 * {@code AllBlockEntityTypes.BASIN} —— 不覆盖它，放下去的池子会去要一个 Create 工作盆 BE，
 * 于是 {@code getBlockEntity(level,pos)} 拿到的是 {@link BasinBlockEntity}，
 * 我们子类的容量/电极/FE 全都读不到，症状是「方块能放、东西能塞、但我们的逻辑一行都不跑」。
 * ⇒ 每个池子方块<b>必须覆盖这一条</b>，指回自己那份 {@code ModPoolBlockEntities}。
 * <p>🔸 本类另外三处覆盖是「水平 4 向」那一批：{@link #getStateForPlacement} /
 * {@link #rotate} / {@link #mirror}（特征面朝玩家 + 结构旋转）——
 * 它们不碰 BE，改的是纯方块状态。
 *
 * <p>⚠️ {@link BasinBlock#getBlockEntityClass()} <b>不覆盖</b>：泛型是不变的，
 * {@code Class<ChemicalReactionPoolBlockEntity>} 并不是
 * {@code Class<BasinBlockEntity>} 的子类型，窄化覆盖编译不过。
 * 父类返回的 {@code BasinBlockEntity.class} 已经够用（我们的 BE 就是一个 BasinBlockEntity）。
 */
public class ChemicalReactionPoolBlock extends BasinBlock {

    public ChemicalReactionPoolBlock(BlockBehaviour.Properties properties) {
        super(properties);
    }

    /**
     * <b>放下化学池 ⇒ 登记一次「请显示这台机器的虚影」请求</b>（第四代 2026-12-25）。
     *
     * <p>本类已退役、不在 {@code ModPoolBlocks} 注册；第四代池子入口 = {@code ChemistryPoolBlock}
     * （方块注册名 {@code chemistry_pool_terminal}，是 spec 的 {@code CONTROLLER} 格；旧
     * {@code chemistry_pool} 方块已整体删除），不再另放 {@code machine_console_chemistry_pool} 结构格。
     * 与其它中控台方块同一写法；真正可靠的触发仍是
     * {@code MachineGhostClient} 每 10 tick 的客户端兜底扫描。
     */
    @Override
    public void onPlace(BlockState state, Level level, BlockPos pos, BlockState oldState,
                        boolean movedByPiston) {
        super.onPlace(state, level, pos, oldState, movedByPiston);
        MachineGhostRequests.request(level, pos);
    }

    // ── 水平 4 向：放下时「特征面」朝玩家，结构旋转/镜像跟着转 ────────────────

    /**
     * <b>放下时特征面朝玩家</b> —— {@code FACING = 玩家朝向的反向}
     * （口径照抄原版熔炉 / 本工程 {@link MachineToolBlock}）。
     * <p>本池子的「特征面」是<b>加料口 + 搅拌轴</b>那一组，在模型里位于
     * <b>北</b>侧（{@code z 0..6}）⇒ blockstate 的 {@code y} 取 {@link PoolGeometry#yAngle}。
     * <p>⚠️ <b>【2026-10-03 更正，留沿革】</b>原文曾写：
     * 「{@code FACING} 是 Create {@link BasinBlock} 的 {@code BlockStateProperties.FACING}（六向），
     * 这里只写水平四向；剩下的 {@code facing=down}（以及 up）由 blockstate 的 {@code ""} 兜底接住 ——
     * 删掉兜底键 = 放下即 missing model。」—— 这一段<b>两条都不成立</b>，逐条更正：
     * <ol>
     *   <li>{@link BasinBlock#FACING} 实为 {@code BlockStateProperties.FACING_HOPPER}
     *       （{@code javap} 可验），<b>只有 5 个值</b> down/north/east/south/west，<b>没有 up</b>。</li>
     *   <li>{@code ""} 不但接不住，<b>正是「刚放下瞬间紫黑格」的病根</b>：兜底键与 5 个显式
     *       {@code facing=} 同表会报 {@code Overlapping definition}，整张变体表判定失败
     *       ⇒ 那一瞬间掉 missing model（2026-10-03 池子实机报「放下的一瞬间是紫黑格，之后就正常了」）。
     *       现写法 = 5 个显式朝向、<b>不含 {@code ""}</b>，已在 {@code blockstates/*.json} 落地。</li>
     * </ol>
     * <p>🔴 <b>不要给池子的 blockstate 加 {@code ""} 兜底键</b> —— 它与 5 个显式 {@code facing=}
     * 同表会报 {@code Overlapping definition}。兜底键<b>只能单独用</b>
     * （如 {@code bedrock_alloy_block.json} / {@code coolant.json}）。
     * 判据：{@code python 工具/check_blockstates.py}（{@code ""} 与显式键同表 ⇒ 红）。
     */
    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        return defaultBlockState().setValue(BasinBlock.FACING,
                context.getHorizontalDirection().getOpposite());
    }

    // ── 朝向：状态 ↔ 下标（两个池子共用一套，见下） ──────────────────────────

    /**
     * <b>方块状态 → 水平朝向下标</b>（0=north / 1=east / 2=south / 3=west）。
     * <p>⚠️ {@code facing=down}（旧存档 / {@code /setblock} 造的盆、或 Create 语义里
     * 「没接水龙头」那个态）不可能是水平四向之一，按 north 处理
     * —— 与 {@code ElectrolysisCellBlock#facingIndex} 同一取向。
     * <p>🔴 <b>本方法必须是全函数：任何 BlockState 都不许抛异常。</b>
     * 【2026-10-03 实测崩溃，留沿革】电解池渲染器读到 {@code Block{minecraft:air}} 时
     * {@code getValue(FACING)} 抛 {@code IllegalArgumentException} ⇒ <b>客户端崩</b>
     * （{@code crash-2026-10-03_15.39.20-client.txt}）。
     * 根因不是渲染器「读错地方」—— <b>方块实体比方块活得久是常态</b>
     * （挖掉那一帧 / 存档里 BE 与方块不一致）⇒ 渲染器必须容忍「脚下已经不是自己」。
     * ⇒ 无 {@code FACING} 属性的状态一律走 north，与上面 {@code facing=down} 同一条出口。
     * <p>🔴 两个池子的<b>唯一</b>一份口径；{@code ElectrolysisCellBlock#facingIndex} 只是转发。
     *
     * <p>🔴 <b>下标决策已抽到纯函数 {@link PoolGeometry#facingIndexFrom2D}(int)</b>
     * （0=south / 1=west / 2=north / 3=east → 池内下标；-1 ⇒ north）。
     * 本方法吃 {@code BlockState}、落在自测射程之外，而纯函数在射程内
     * ⇒ 删掉「无方向 ⇒ north」那条兜底，自测第 20 组会直接变红。
     * <p>⚠️ 但 {@code hasProperty} 这一次<b>存在性检查</b>无法搬进纯类（它是 MC 类型上的一次调用）
     * ⇒ 只删这一行、保留纯函数，自测<b>不会</b>红（只是把崩溃点从「返回错值」挪回「getValue 抛异常」）。
     *
     * @param state 方块状态（<b>允许</b>是不带 {@code FACING} 的方块，如 {@code minecraft:air}）
     * @return 水平朝向下标
     */
    public static int facingIndex(BlockState state) {
        // 🔴 存在性守卫不许删：这是渲染线程上的活路径，抛出去 = 直接崩客户端（不是记一条日志）。
        //    无 FACING（AIR）⇒ 传 -1；「-1 ⇒ north」这条决策在纯函数里，由自测第 20 组兜住。
        return PoolGeometry.facingIndexFrom2D(
                state.hasProperty(BasinBlock.FACING)
                        ? state.getValue(BasinBlock.FACING).get2DDataValue()
                        : -1);
    }

    /** {@link #facingIndex} 的逆：水平朝向下标 → {@code Direction}（写回状态用）。 */
    public static Direction facingDirection(int facing) {
        return switch (facing) {
            case PoolGeometry.EAST -> Direction.EAST;
            case PoolGeometry.SOUTH -> Direction.SOUTH;
            case PoolGeometry.WEST -> Direction.WEST;
            default -> Direction.NORTH;
        };
    }

    /**
     * <b>顺时针转 {@code steps} 个 90°</b> —— 结构旋转与扳手转向<b>共用</b>的同一张映射。
     * <p>每步走 {@link PoolGeometry#rotatedFacing}（纯类、可离线断言）；
     * 结构旋转只是「连乘 {1,2,3} 步」，扳手只是「走 1 步」⇒ 两条路不可能漂移。
     *
     * @param state 当前状态
     * @param steps 顺时针步数（0..3）
     * @return 转过之后的状态
     */
    public static BlockState rotateHorizontal(BlockState state, int steps) {
        int facing = facingIndex(state);
        for (int i = 0; i < steps; i++) {
            facing = PoolGeometry.rotatedFacing(facing);
        }
        return state.setValue(BasinBlock.FACING, facingDirection(facing));
    }

    /** {@link Rotation} → 顺时针 90° 的步数（NONE/CW90/CW180/CCW90 = 0/1/2/3）。 */
    public static int clockwiseSteps(Rotation rot) {
        return switch (rot) {
            case NONE -> 0;
            case CLOCKWISE_90 -> 1;
            case CLOCKWISE_180 -> 2;
            case COUNTERCLOCKWISE_90 -> 3;
        };
    }

    /**
     * <b>结构旋转</b> —— 走与扳手同一张 {@link #rotateHorizontal} 映射
     * （{@code CCW90} 在这里是「顺时针 3 步」，复合恆等，等价）。
     * 不重写会继承 {@code Block#rotate} 的「原样返回」⇒ 结构一转池子全都朝北。
     */
    @Override
    protected BlockState rotate(BlockState state, Rotation rot) {
        return rotateHorizontal(state, clockwiseSteps(rot));
    }

    /** <b>结构镜像</b> —— 先取镜像对应的旋转，再走本类的 {@link #rotate}。 */
    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        return rotate(state, mirror.getRotation(state.getValue(BasinBlock.FACING)));
    }

    // ── 扳手转向（用户口径：Create 扳手右击 ⇒ 换朝向）───────────────────────

    /**
     * <b>扳手转出来的状态</b> —— <b>顺时针走一步</b>（{@link PoolGeometry#rotatedFacing}）。
     * <p>🔴 为什么必须重写：{@code IWrenchable} 的默认实现只认
     * {@code BlockStateProperties.HORIZONTAL_FACING}，而本池子的朝向属性是
     * Create {@code BasinBlock.FACING} = {@code FACING_HOPPER}（5 值）
     * ⇒ 默认实现对它<b>完全没有分支</b>，不重写根本拧不动
     * （与机床那两台正好相反：那两台是<b>主动</b>禁掉，见 {@code MachineToolBlock}）。
     * <p>🔴 <b>{@code down} 不进循环</b>：它是 {@code FACING_HOPPER} 的默认值、
     * Create 语义里的「没接水龙头」态，不是玩家能选的方向；
     * 而 {@link #facingIndex} 已把 {@code down} 归到 north
     * ⇒ 拧一个 {@code down} 态的池子，得到 {@code east}（north 的下一步），
     * 从此永远落在四个水平朝向里、再也不会回到 {@code down}。
     *
     * @param state 当前状态
     * @param face  被点击的面（本池子不看它，拧一圈与点击面无关）
     * @return 顺时针 90° 后的状态
     */
    @Override
    public BlockState getRotatedBlockState(BlockState state, Direction face) {
        return rotateHorizontal(state, 1);
    }

    /**
     * <b>扳手右击 ⇒ 转 90°</b>。
     * <p>🔴 必须重写 {@code onWrenched}：Create {@link BasinBlock} <b>自己覆盖了</b>它
     * （只调 {@code BasinBlockEntity#onWrenched} 去改「水龙头输出朝向」，<b>从不</b>调用
     * {@link #getRotatedBlockState}）⇒ 只重写 {@code getRotatedBlockState} 是拧不动的。
     * <p>副作用与 {@code IWrenchable} 默认实现等价：改状态 + 放旋转音，
     * 但<b>不</b>走 {@code KineticBlockEntity.switchToBlockState}（池子不是动能方块）。
     * <p>⚠️ <b>取舍</b>：这条把 Create「扳手选水龙头输出方向」那条路<b>让位</b>给了「转朝向」。
     * 水龙头本身仍然能用（{@code BasinBlockEntity#updateSpoutput} 每次 lazyTick 照跑，
     * 有可输出邻居时仍会把朝向自动指过去，见 {@code ChemicalReactionPoolBlockEntity#lazyTick}）。
     *
     * @param state   当前状态
     * @param context 使用上下文
     * @return {@code SUCCESS}（消费这次右键）/ 转不动时 {@code PASS}
     */
    @Override
    public InteractionResult onWrenched(BlockState state, UseOnContext context) {
        Level level = context.getLevel();
        BlockPos pos = context.getClickedPos();
        BlockState rotated = getRotatedBlockState(state, context.getClickedFace());
        if (rotated == state || !rotated.canSurvive(level, pos)) {
            return InteractionResult.PASS;
        }
        if (!level.isClientSide) {
            level.setBlockAndUpdate(pos, rotated);
            IWrenchable.playRotateSound(level, pos);
        }
        return InteractionResult.SUCCESS;
    }

    // ── 池顶架：碰撞 / 选中形状（唯一真相源 = PoolGeometry#rackBoxesPx）──────
    //
    //   🔴 需求（用户原话）：「化学反应池上面的小东西也优化一下碰撞吧」。
    //      用户看到的是：池顶那座架子<b>人可以直接穿过去</b>。
    //   🔴 这里<b>两个方法都覆盖</b>，与电解池那一侧的口径不同，理由如下：
    //      · getCollisionShape —— 让「看得见的架子挡住人」。这是用户的诉求本体
    //        （穿过去 = 物理没挡），不并它，用户的问题一点没解决。
    //      · getShape（选中框 / 射线）—— 让选中轮廓与碰撞一致、点架子命中的就是这个池子。
    //        若只并碰撞不并它，会出现「撞得到但点不到、轮廓只画盆身」的错位。
    //      · ⚠️ 电解池（ElectrolysisCellBlock）只并了 getShape、<b>故意不并</b> getCollisionShape
    //        （见其 javadoc：电极是要瞄着右键插东西的凸出件，不是要挡路的墙）。
    //        两台池子的取向因此不同 —— 这不是漂移，是两处<b>需求不同</b>：
    //        电解池要的是「瞄得中」，化学池要的是「撞得住」。
    //   ⚠️ BasinBlock#getShape 返回静态 BASIN_BLOCK_SHAPE（盆形，最高 y=16，
    //      不含 y>16），super 调用不会与顶架盒重叠 ⇒ Shapes.or 纯增量。

    /** 朝向 → 预并好的顶架 {@link VoxelShape}（懒加载；盒子组不随状态变）。 */
    private static final VoxelShape[] RACK_SHAPES = new VoxelShape[PoolGeometry.FACING_COUNT];

    /**
     * <b>选中框</b> —— 盆身（{@code super.getShape}）并上池顶架。
     * <p>🔴 顶架盒来自 {@link PoolGeometry#rackBoxesPx}（纯类，随朝向转），本类只搬运。
     */
    @Override
    public VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return Shapes.or(super.getShape(state, level, pos, context), rackShape(facingIndex(state)));
    }

    /**
     * <b>碰撞形状</b> —— 盆身（{@code super.getCollisionShape}）并上池顶架。
     * <p>🔴 这一条就是「人不再能穿过池顶架子」的那一行：
     * 顶架 y 16..20px 落在方块格之上（同栅栏），并入后玩家/生物在此处被挡住。
     * <p>⚠️ 对 {@code ItemEntity}，Create 的 {@code super.getCollisionShape} 会返回
     * 更低的 {@code BASIN_COLLISION_SHAPE}（好让掉落物落进盆底）；本方法在其上并顶架
     * ⇒ 掉在<b>看得见的顶架</b>正上方的物品会停在架子上而非穿进池子，与外观一致。
     */
    @Override
    public VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos,
                                        CollisionContext context) {
        return Shapes.or(super.getCollisionShape(state, level, pos, context), rackShape(facingIndex(state)));
    }

    /** 某一朝向的顶架 {@link VoxelShape}（{@code Block.box} 的入参正是像素 0..16）。 */
    private static VoxelShape rackShape(int facing) {
        VoxelShape cached = RACK_SHAPES[facing];
        if (cached == null) {
            cached = Shapes.empty();
            for (double[] b : PoolGeometry.rackBoxesPx(facing)) {
                cached = Shapes.or(cached, Block.box(b[0], b[1], b[2], b[3], b[4], b[5]));
            }
            RACK_SHAPES[facing] = cached;
        }
        return cached;
    }
}

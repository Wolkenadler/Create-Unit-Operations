/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import com.mojang.serialization.MapCodec;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BooleanProperty;

/**
 * <b>第四代「B · 1970s 搪瓷」通用件的动态连纹方块（2026-12-25）</b> ——
 * 26 个有连纹面的 v4 方块用它注册（其余 13 个是普通 {@link Block}）。
 *
 * <h2>🔴 为什么是「6 个布尔属性 × 64 个 blockstate 变体」，而不是 BakedModel / 自定义 loader</h2>
 * <ul>
 *   <li><b>纯数据、零运行时渲染代码</b>：连纹 = 相邻同件共边去描边 / 压边，本质上是
 *       「这一面的四条边哪几条接着同件」。把 6 个方向邻接状态放进 blockstate，
 *       模型文件自己挑 16 张掩码贴图（{@code v4c_<short>_<face>_m00..m15}）——
 *       原版模型加载器直接吃，不用注册 BakedModel、不用 mixin Create 的
 *       connected-texture、也不依赖任何客户端事件的逐帧刷新。</li>
 *   <li><b>和 Create 机壳同一套外观语义</b>：相邻的<b>同一个方块 id</b>（同件同饰面）
 *       会互相连接 —— 不限同一台机器：两台机器贴在一起的同种基座 / 柜体 / 壳体也会合并
 *       （就像 Create 机壳一样），因为判定只看 {@code neighborState.is(this)}。</li>
 *   <li><b>代价是状态数</b>：6 个布尔 = 2⁶ = 64 个方块态；每个态一份 blockstate 变体
 *       + 一份 JSON 模型（{@code models/block/<id>_c00..c63.json}），由
 *       {@code 工具/gen_v4_conn_assets.py} 生成。贴图只按「面 × mask」共享：
 *       每块 138 面（26 件合计）× 16 mask = 2208 张，不按 64 态 × 6 面重复。</li>
 * </ul>
 *
 * <h2>🔴 状态位与模型掩码的对应（必须与生成器 / blockstate 键一致）</h2>
 * <pre>
 * 属性      状态位   含义（邻居是不是同一个方块）
 * cn        bit1     北 (-Z)
 * cs        bit2     南 (+Z)
 * ce        bit4     东 (+X)
 * cw        bit8     西 (-X)
 * cu        bit16    上 (+Y)
 * cd        bit32    下 (-Y)
 * </pre>
 * blockstate 变体键按属性名字母序拼成（{@code cd,ce,cn,cs,cu,cw}），
 * 如 {@code "cd=false,ce=false,cn=true,cs=false,cu=false,cw=false"}
 * → {@code unit_operations:block/<id>_c01}。
 * 模型每个面的 4 位掩码（bit1=上边 row0、bit2=下边 row15、bit4=左边 col0、
 * bit8=右边 col15）由 {@code gen_v4_conn_assets.py} 按预览的 {@code FACE_DIRS}
 * （世界方向 = 模型面，v4 方块无朝向旋转）折算 —— 例如北面左边是东邻 → {@code ce}。
 *
 * <h2>🔴 状态与邻居更新协议（原版栅栏 / 墙同款）</h2>
 * <ol>
 *   <li><b>放置</b>：{@link #getStateForPlacement} 查 6 个邻格，邻居 {@code is(this)}
 *       → 对应属性置 true；6 个属性全部显式写入（默认态全 false）。</li>
 *   <li><b>邻居变化</b>：{@link #updateShape} 在方块更新包/放置/破坏的
 *       {@code updateNeighbourShapes} 流程里被原版调用（6 参签名，
 *       {@code direction} = 变化邻居所在方向，{@code neighborState} = 那格新状态），
 *       返回把该方向属性设成 {@code neighborState.is(this)} 的状态 ——
 *       原版随后把结果写回本格（触发模型重选），<b>本类不排 tick、不写世界</b>。</li>
 *   <li><b>旋转 / 镜像</b>（结构方块 / 蓝图）：{@link #rotate} / {@link #mirror}
 *       按方向置换六个布尔属性，保证连纹语义不丢。</li>
 *   <li>所有属性都走原版 {@link BooleanProperty}，{@link #codec} 用
 *       {@code simpleCodec}（与 {@code FurnacePowerPortBlock} 等一致），无 BlockEntity、
 *       无 ticker、无网络包。</li>
 * </ol>
 *
 * <h2>⚠️ 它不做什么</h2>
 * 不保存「我是谁」的额外数据：连接只看方块 id，同 id 一定连、异 id 一定不连；
 * 同一件不同饰面（{@code v4_plinth} vs {@code v4_plinth_brick}）是不同方块 id，
 * 不会互相合并（与预览 {@code info[j] == (pid, fin)} 的判定等价）。
 */
public class V4ConnectedBlock extends Block {

    /** 北邻（-Z）是同件。 */
    public static final BooleanProperty CN = BooleanProperty.create("cn");
    /** 南邻（+Z）是同件。 */
    public static final BooleanProperty CS = BooleanProperty.create("cs");
    /** 东邻（+X）是同件。 */
    public static final BooleanProperty CE = BooleanProperty.create("ce");
    /** 西邻（-X）是同件。 */
    public static final BooleanProperty CW = BooleanProperty.create("cw");
    /** 上邻（+Y）是同件。 */
    public static final BooleanProperty CU = BooleanProperty.create("cu");
    /** 下邻（-Y）是同件。 */
    public static final BooleanProperty CD = BooleanProperty.create("cd");

    /**
     * 方块属性（{@code ModV4Blocks.properties()}：金属 / 需镐 / 石级硬度 /
     * 活塞推不动 / 实心不 noOcclusion）。
     *
     * @param properties 方块属性
     */
    public V4ConnectedBlock(Properties properties) {
        super(properties);
        // 默认态 = 六个方向全 false（孤立块外观；放置时由 getStateForPlacement 覆盖）
        registerDefaultState(defaultBlockState()
                .setValue(CN, false)
                .setValue(CS, false)
                .setValue(CE, false)
                .setValue(CW, false)
                .setValue(CU, false)
                .setValue(CD, false));
    }

    /**
     * 方向 → 布尔属性（唯一映射入口；{@link #getStateForPlacement} /
     * {@link #updateShape} / {@link #rotate} / {@link #mirror} 都走它）。
     *
     * @param direction 世界方向
     * @return 对应的 {@code cn/cs/ce/cw/cu/cd} 属性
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

    @Override
    protected MapCodec<? extends V4ConnectedBlock> codec() {
        return simpleCodec(V4ConnectedBlock::new);
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(CN, CS, CE, CW, CU, CD);
    }

    /**
     * 放置时查 6 个邻格：邻格是同一个方块（同 id、同饰面）→ 该方向置 true。
     * 六项都显式写一遍，避免依赖默认态（默认态本来就是全 false，写出来更直白）。
     */
    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        BlockState state = defaultBlockState();
        // 放置位置的 6 个邻格状态：同件即连接（跨机器相邻也合并，与 Create 机壳一致）
        Level level = context.getLevel();
        BlockPos pos = context.getClickedPos();
        for (Direction d : Direction.values()) {
            boolean connected = level.getBlockState(pos.relative(d)).is(this);
            state = state.setValue(property(d), connected);
        }
        return state;
    }

    /**
     * 邻居变化时重算「那个方向还连不连」。
     *
     * <p>原版在邻居被放置 / 破坏 / 改变时通过 {@code updateNeighbourShapes} 回调本方法：
     * {@code direction} 是变化邻居相对本格的方向，{@code neighborState} 是那格的新状态。
     * 只返回新状态，原版负责写回与重选模型（本方法不排 tick、不写世界）。
     */
    @Override
    protected BlockState updateShape(BlockState state, Direction direction, BlockState neighborState,
                                     LevelAccessor level, BlockPos pos, BlockPos neighborPos) {
        return state.setValue(property(direction), neighborState.is(this));
    }

    /**
     * 结构旋转：把六个方向位按旋转后的方向重新落位
     * （例如原北邻连着 → 顺时针 90° 后应是东邻连着）。
     */
    @Override
    protected BlockState rotate(BlockState state, Rotation rotation) {
        BlockState out = defaultBlockState();
        for (Direction d : Direction.values()) {
            out = out.setValue(property(rotation.rotate(d)), state.getValue(property(d)));
        }
        return out;
    }

    /**
     * 结构镜像：把六个方向位按镜像后的方向重新落位
     * （例如左右镜像后，原西邻连着 → 应是东邻连着）。
     */
    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        BlockState out = defaultBlockState();
        for (Direction d : Direction.values()) {
            out = out.setValue(property(mirror.mirror(d)), state.getValue(property(d)));
        }
        return out;
    }
}

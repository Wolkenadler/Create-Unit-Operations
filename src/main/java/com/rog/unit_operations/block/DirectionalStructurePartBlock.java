/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import net.minecraft.core.Direction;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.DirectionProperty;

/**
 * <b>有正面的「静态结构件」方块</b> —— 本轮 12 件里<b>只有 3 件</b>：
 * {@code control_panel}（主机柜）、{@code viewport}（观察窗）、{@code fe_port}（电气接口块）。
 *
 * <h2>🔴 为什么是这 3 件（读模型读出来的，不是照抄上一轮报告）</h2>
 * 判据 = 模型的 element 盒组在绕 Y 转 90° 后<b>与自身不全等</b>：
 * <ul>
 *   <li>{@code control_panel}：正面 {@code z<0} 凸出仪表盘（element {@code [1.5,4,-1]..[14.5,13,1]}
 *       等）⇒ 正面朝 <b>-Z</b>；</li>
 *   <li>{@code viewport}：正面 {@code z<0} 有一道手把薄片（element {@code [2,0,-0.6]..[6,1.6,0.2]}）
 *       ⇒ 正面朝 <b>-Z</b>；</li>
 *   <li>{@code fe_port}：正面 {@code z<0} 有一块<b>偏置</b>的烧橙警示牌
 *       （element {@code [3,1,-0.8]..[8,3,0.6]}，x 3..8 不对称）⇒ 正面朝 <b>-Z</b>。</li>
 * </ul>
 * ⚠️ 上一轮报告只说「只有 {@code control_panel} 与 {@code viewport} 两件方向性」，
 * <b>{@code fe_port} 被漏了</b> —— 它的那一块警示牌让模型不再四向全等（见上）。
 * 其余 9 件（{@code casing / plinth / frame_post / frame_beam / wafer_stage /
 * lens_barrel / reticle_stage / source_chamber / vent_panel}）四向全等，
 * <b>不加</b>任何属性（用基类 {@link StructurePartBlock}）。
 *
 * <h2>朝向口径（逐字照抄 {@link ChemicalReactionPoolBlock}）</h2>
 * <ul>
 *   <li><b>放下时特征面（authored -Z）朝玩家</b> ⇒
 *       {@code FACING = context.getHorizontalDirection().getOpposite()}；</li>
 *   <li>blockstate {@code y} 角度 = {@code facing*90}
 *       （north=0 / east=90 / south=180 / west=270，由资产脚本落地）；</li>
 *   <li>状态 → 下标走 {@link PoolGeometry#facingIndexFrom2D}（<b>不</b>另抄一份映射）。</li>
 * </ul>
 *
 * @see StructurePartBlock 基类（形状搬运 + 对称件）
 * @see StructureShapes 形状的唯一权威
 */
public class DirectionalStructurePartBlock extends StructurePartBlock {

    /**
     * <b>水平朝向</b> —— 原版全局单例（与机床 / 池子同一取向）。
     * <p>🔴 只在<b>本子类</b>登记：{@link Block#createBlockStateDefinition} 在
     * {@code super()} 里被调，用布尔字段判断会读不到 —— 见基类 javadoc。
     */
    public static final DirectionProperty FACING = BlockStateProperties.HORIZONTAL_FACING;

    /**
     * @param properties 方块属性（与对称件同一份 {@code ModStructureBlocks#partProperties()}）
     * @param shapeId    {@link StructureShapes} 里的注册 id
     */
    public DirectionalStructurePartBlock(Properties properties, String shapeId) {
        super(properties, shapeId);
        registerDefaultState(defaultBlockState().setValue(FACING, Direction.NORTH));
    }

    /** 把 {@code FACING} 登记进方块状态（不写 ⇒ {@code setValue} 放下时直接抛）。 */
    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING);
    }

    /**
     * <b>放下时特征面朝玩家</b> —— {@code FACING = 玩家水平朝向的反向}
     * （口径逐字照抄 {@link ChemicalReactionPoolBlock#getStateForPlacement}）。
     */
    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        return defaultBlockState().setValue(FACING, context.getHorizontalDirection().getOpposite());
    }

    /** 形状随朝向转：状态 → 池内下标（复用 {@link PoolGeometry#facingIndexFrom2D}，不另抄映射）。 */
    @Override
    protected int facingOf(BlockState state) {
        return PoolGeometry.facingIndexFrom2D(state.getValue(FACING).get2DDataValue());
    }

    /**
     * <b>结构旋转</b>（{@code /place}、结构方块、扳手）。
     * <p>不重写的话继承到的是 {@code Block#rotate} 的默认实现（原样返回），
     * 结构整体旋转时这一件的朝向就<b>不跟着走</b>。
     */
    @Override
    protected BlockState rotate(BlockState state, Rotation rot) {
        return state.setValue(FACING, rot.rotate(state.getValue(FACING)));
    }

    /**
     * <b>结构镜像</b> —— 先取镜像对应的旋转、再调本类的 {@link #rotate}
     * （不是直接改 {@code FACING} —— 那样在 {@code Mirror.FRONT_BACK} 下会错）。
     */
    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        return rotate(state, mirror.getRotation(state.getValue(FACING)));
    }
}

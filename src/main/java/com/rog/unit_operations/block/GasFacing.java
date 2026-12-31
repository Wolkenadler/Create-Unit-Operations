/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import net.minecraft.core.Direction;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.shapes.BooleanOp;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * <b>「四向水平朝向」的唯一真相</b> —— 三个单变体气体件（{@code gas_port} /
 * {@code gas_chamber} / {@code gas_drain}）共用的朝向序 + 形状旋转。
 *
 * <h2>🔴 为什么单开这一份（不各自抄一遍）</h2>
 * 用户 2026-10-04 裁定：「我想让这些方块都不止有一个方向，你这个限制太死了」
 * ⇒ 那三件各加一个 {@code FACING}。三件各抄一份「朝向 → 下标 → 旋转角」就是
 * 给「漂移」留三个位置（工程忌两本账）⇒ 收在这里一处。
 *
 * <h2>🔴 方向序 = <b>显式 {@link Direction.Plane#HORIZONTAL} 序</b>（工程铁律）</h2>
 * {@code Plane.HORIZONTAL} 的枚举序是 <b>{@code NORTH, EAST, SOUTH, WEST}</b>
 * ⇒ 下标记为 {@code 0/1/2/3}、blockstate 的 {@code y} 角为 {@code 下标 × 90}
 * （north=0 / east=90 / south=180 / west=270）。
 *
 * <p>🔴 <b>为什么不拿 {@code Direction#get2DDataValue()} 当序号</b>：
 * 它给的是 {@code SOUTH=0 / WEST=1 / NORTH=2 / EAST=3} —— 与「顺时针一圈」的视觉序
 * 差 180°，直接拿它当变体下标/角度会让<b>整台镜像</b>（旧工程踩过，见
 * {@code mc-unit-operations.md} 的「仍有效」清单）。本类<b>一次都不用它</b>，
 * 下标只从 {@link Direction.Plane#HORIZONTAL} 现数出来。
 * <p>🔸 与 {@link PoolGeometry#facingIndexFrom2D} <b>结果相同</b>（那一条是把 2D 值
 * 显式映射回本口径的既有做法）；本类只是换一条<b>不经过 2D 值</b>的路，避免「下标由
 * 一个语义不同的整数推导」这种容易被读错的形式。自测第 20 组仍守着那条映射。
 *
 * <h2>它与形状表的口径</h2>
 * {@link GasShapes} / {@link StructureShapes} 的 {@code index} 常量同样是
 * {@code NORTH=0 / EAST=1 / SOUTH=2 / WEST=3}，且 {@code boxesPx(index, facing)} 的
 * {@code facing} 正是本类的 {@link #indexOf} —— <b>三处同一口径</b>。
 */
public final class GasFacing {

    private GasFacing() {
    }

    /** 水平朝向的个数。 */
    public static final int COUNT = 4;

    /** 北（下标 0，blockstate {@code y=0}）。 */
    public static final int NORTH = 0;
    /** 东（下标 1，blockstate {@code y=90}）。 */
    public static final int EAST = 1;
    /** 南（下标 2，blockstate {@code y=180}）。 */
    public static final int SOUTH = 2;
    /** 西（下标 3，blockstate {@code y=270}）。 */
    public static final int WEST = 3;

    /**
     * <b>{@link Direction.Plane#HORIZONTAL} 的枚举序</b>（{@code N, E, S, W}）——
     * 本类唯一的顺序来源，别的映射都从这里数出来。
     */
    public static final Direction[] ORDER = horizontalOrder();

    /** 把枚举序抄成数组（顺手把「恰好 4 个」钉死：不是 4 个就是本工程的口径变了）。 */
    private static Direction[] horizontalOrder() {
        Direction[] out = new Direction[COUNT];
        int i = 0;
        for (Direction dir : Direction.Plane.HORIZONTAL) {
            if (i >= COUNT) {
                throw new IllegalStateException(
                        "Direction.Plane.HORIZONTAL 多于 " + COUNT + " 个方向");
            }
            out[i++] = dir;
        }
        if (i != COUNT) {
            throw new IllegalStateException(
                    "Direction.Plane.HORIZONTAL 不是 " + COUNT + " 个方向（实际 " + i + "）");
        }
        return out;
    }

    /**
     * <b>方向 → 下标</b>（{@link #ORDER} 里的位置：{@code N=0 / E=1 / S=2 / W=3}）。
     *
     * <p>🔴 竖直方向（{@code UP} / {@code DOWN}）与 {@code null} <b>不抛</b>，
     * 回落 {@link #NORTH} —— 与 {@code PoolGeometry.facingIndexFrom2D} 的
     * 「无方向 ⇒ north」同一条出口（方块被挖掉那一帧状态可能是 air）。
     *
     * @param dir 任意方向（可为 {@code null}）
     * @return 0..3
     */
    public static int indexOf(Direction dir) {
        for (int i = 0; i < ORDER.length; i++) {
            if (ORDER[i] == dir) {
                return i;
            }
        }
        return NORTH;
    }

    /**
     * <b>下标 → 方向</b>（越界按 4 取模，绝不抛）。
     *
     * @param index 下标（任意整数）
     * @return 该下标对应的水平方向
     */
    public static Direction byIndex(int index) {
        return ORDER[Math.floorMod(index, COUNT)];
    }

    /**
     * <b>方块态 → 下标</b>（读 {@code FACING}；没有该属性 ⇒ north）。
     *
     * @param state   方块态（可为 {@code null}）
     * @param facing  那件的 {@code FACING} 属性（不一定在这个状态上）
     * @return 0..3
     */
    public static int indexOf(BlockState state, net.minecraft.world.level.block.state.properties.DirectionProperty facing) {
        if (state == null || facing == null || !state.hasProperty(facing)) {
            return NORTH;
        }
        return indexOf(state.getValue(facing));
    }

    /**
     * <b>放下时的朝向 —— 「特征面朝玩家」</b>，本工程四向水平件<b>唯一</b>的放置口径。
     *
     * <p>🔴 口径逐字照 Create 自己的水平方向件（{@code HorizontalDirectionalBlock} 那一族）：
     * {@code FACING = context.getHorizontalDirection().getOpposite()}。
     * {@code getHorizontalDirection()} 是<b>玩家眼睛看向</b>的水平方向；取反向 ⇒
     * <b>方块的 authored 特征面（{@code facing=north}，即 blockstate 的 {@code y=0}）
     * 正对玩家</b>（玩家放下时看到的是正面而不是背）。
     *
     * <p>🔴 <b>为什么收在这一处</b>：{@code gas_port} / {@code gas_pump} /
     * {@code gas_separator}（经 {@link GasMachineBlock}）三件此前各抄了一遍这行字面量 ——
     * 三份就是给「某一件悄悄漂移成 {@code getHorizontalDirection()} 本身」留位置
     * （症状：那一件的正面朝<b>背</b>、四向整体差 180°）。凡多朝向件都从本方法取朝向。
     *
     * @param context 放置上下文（非 {@code null}；调用点在 {@code getStateForPlacement}）
     * @return 水平朝向（{@link Direction.Plane#HORIZONTAL} 之一，永不为竖直）
     */
    public static Direction facingForPlacement(BlockPlaceContext context) {
        return context.getHorizontalDirection().getOpposite();
    }

    /**
     * <b>下标 → blockstate 的 {@code y} 角</b>（度）：{@code 下标 × 90}
     * （{@code north=0 / east=90 / south=180 / west=270}）。
     *
     * <p>🔴 这与 MC 的 {@code y} 旋转同向（顺时针俯视），也与
     * {@code GasShapes.rotateXZ} / {@code PoolGeometry.rotateXZ} 的
     * {@code EAST -> (-dz, dx)} 逐条一致 —— 资产脚本按这个数写 blockstate。
     *
     * @param index 下标（任意整数，按 4 取模）
     * @return 0 / 90 / 180 / 270
     */
    public static int yAngle(int index) {
        return Math.floorMod(index, COUNT) * 90;
    }

    /**
     * <b>把整格形状绕竖直轴转 {@code quarterTurns} 个 90°</b> —— 给「形状不来自
     * {@code GasShapes} / {@code StructureShapes}」的件用（{@code gas_drain} 的形状
     * 是 Create 父类给的，取不到它的像素盒表）。
     *
     * <p>逐 AABB 转（绕方块中心 {@code (0.5, 0.5)}），转法是
     * {@code (x, z) -> (1 - z, x)}，与 blockstate 的 {@code y=90} 同向
     * （与 {@link PoolGeometry#rotateXZ} 的 {@code EAST -> (-dz, dx)} 一致）。
     * 转 90° 的整数倍 ⇒ 轴对齐盒仍是轴对齐盒。
     *
     * @param shape        原形状（{@code null} ⇒ 返回 {@link Shapes#empty()}）
     * @param quarterTurns 转几个 90°（任意整数，按 4 取模）
     * @return 转好的形状
     */
    public static VoxelShape rotateY(VoxelShape shape, int quarterTurns) {
        int turns = Math.floorMod(quarterTurns, COUNT);
        if (shape == null) {
            return Shapes.empty();
        }
        if (turns == 0) {
            return shape;
        }
        VoxelShape out = Shapes.empty();
        for (AABB box : shape.toAabbs()) {
            double x0 = box.minX;
            double x1 = box.maxX;
            double z0 = box.minZ;
            double z1 = box.maxZ;
            for (int i = 0; i < turns; i++) {
                double nx0 = 1.0 - z1;
                double nx1 = 1.0 - z0;
                double nz0 = x0;
                double nz1 = x1;
                x0 = nx0;
                x1 = nx1;
                z0 = nz0;
                z1 = nz1;
            }
            // 转出来的下沿可能略小于 0 / 上沿略大于 1（浮点）⇒ 夹回本格再并。
            out = Shapes.joinUnoptimized(out,
                    net.minecraft.world.level.block.Block.box(
                            clamp(x0) * 16.0, box.minY * 16.0, clamp(z0) * 16.0,
                            clamp(x1) * 16.0, box.maxY * 16.0, clamp(z1) * 16.0),
                    BooleanOp.OR);
        }
        return out;
    }

    /** 夹到 [0,1]（旋转的浮点误差不许把形状推出本格）。 */
    private static double clamp(double v) {
        return v < 0.0 ? 0.0 : (v > 1.0 ? 1.0 : v);
    }
}

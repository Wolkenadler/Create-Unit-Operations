/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import net.minecraft.core.Direction;

/**
 * <b>工位的「动力端口在哪一面」—— 单一真值点</b>。
 *
 * <h2>🔴 为什么单独一个纯类</h2>
 * 同一个问题以前散落在三处各写一遍：
 * <ul>
 *   <li>{@link ProcessStationBlock#hasShaftTowards} —— Create 问「这一面能不能接轴」；</li>
 *   <li>{@link ProcessStationBlock#feFace} —— 模型 / 护目镜 / 粒子问「FE 端子在哪儿」；</li>
 *   <li>{@code ModBlockCapabilities#energyOfMachineFePort} —— 标准 FE 端口 provider 经控制器蓄电罐交 FE
 *       （2026-12-27 起控制器本体不再挂能力，旧 {@code energyOfStation} 已删除）。</li>
 * </ul>
 * 三处各写一次 {@code FACING.getCounterClockWise()}，改一处忘两处就会出现
 * 「模型端子在这面、能力却在那面」的静默错位。本类把这条规则收成一个
 * <b>纯函数</b>（只依赖 {@link StationKind} 与朝向），三处都来问它。
 *
 * <h2>🔴 端口侧别按站变式（2026-11-22 用户裁定）</h2>
 * 用户原话：「可以是方块背面或左右一个方向，不要贯穿，多来点变式，而且要考虑到
 * 玩家要组装流水线。」⇒ 每站只有<b>一面</b>动力口，侧别由
 * {@link StationKind#side()} 决定（{@link StationKind.PortSide}）：
 * <ul>
 *   <li>{@code LEFT} = 机器左侧：{@code facing.getCounterClockWise()}；</li>
 *   <li>{@code RIGHT} = 机器右侧：{@code facing.getClockWise()}；</li>
 *   <li>{@code BACK} = 机器背面：{@code facing.getOpposite()}。</li>
 * </ul>
 * {@link StationKind.PowerKind#KINETIC} 站这一面是 <b>4×4 轴头 + 齿轮箱壳体</b>；
 * {@link StationKind.PowerKind#ENERGY} 站这一面是<b>齐平 FE 端子</b>。
 * 每站<b>只有一种动力</b>，所以同一站上「轴面」与「FE 面」最多只有一个非 {@code null}。
 *
 * <p>2026-11-22 用户裁定：两台竖炉是 {@link StationKind.PowerKind#HYBRID}，
 * <b>控制器上不再有动力口</b>（{@link StationKind#side()} 为 {@code null}）——
 * 应力与 FE 两路都做进基座结构格：
 * 应力 = 区域炉 {@code (4,0,0)} / 直拉炉 {@code (2,0,0)} 的
 * {@code furnace_stress_port} 正面铜色轴孔；FE = 两炉 {@code (0,0,0)} 的
 * {@code furnace_power_port} 正面蓝色端子板。两格都 authored {@code north}。
 * ⇒ {@link #shaftFace} 对 HYBRID 返回 {@code null}，{@link #feFace} 恒 {@code null}。
 *
 * <p>本类只有 {@link Direction} 这一个 MC 类型（它本身是纯枚举），不含世界 / 方块实体访问。
 */
public final class StationPorts {

    private StationPorts() {
    }

    /**
     * 局部侧别 → <b>模型局部方向</b>（模型正面 = north）。
     *
     * @param side 侧别
     * @return LEFT = WEST、RIGHT = EAST、BACK = SOUTH；{@code side == null} ⇒ {@code null}
     */
    public static Direction localSide(StationKind.PortSide side) {
        if (side == null) {
            return null;
        }
        return switch (side) {
            case LEFT -> Direction.WEST;
            case RIGHT -> Direction.EAST;
            case BACK -> Direction.SOUTH;
        };
    }

    /**
     * 把「相对正面的局部侧别」按机器朝向旋到世界方向。
     *
     * @param side   侧别
     * @param facing 机器正面（{@code ProcessStationBlock.FACING}）
     * @return LEFT = 逆时针 90°、RIGHT = 顺时针 90°、BACK = 正后方；null 入参 ⇒ {@code null}
     */
    public static Direction worldFace(StationKind.PortSide side, Direction facing) {
        if (side == null || facing == null) {
            return null;
        }
        return switch (side) {
            case LEFT -> facing.getCounterClockWise();
            case RIGHT -> facing.getClockWise();
            case BACK -> facing.getOpposite();
        };
    }

    /**
     * 应力轴所在的面。
     *
     * @param kind   工位种类
     * @param facing 机器正面朝向（{@code ProcessStationBlock.FACING}）
     * @return 应力站 = 该站 {@link StationKind#side()} 对应的那一面；FE 站 / HYBRID（两路在基座）/ 空入参 = {@code null}
     */
    public static Direction shaftFace(StationKind kind, Direction facing) {
        if (kind == null || facing == null || !kind.acceptsKinetic()) {
            return null;
        }
        return worldFace(kind.side(), facing);
    }

    /**
     * <b>FE 端子所在的面</b>。
     *
     * <p>HYBRID 站读 {@link StationKind#feSide()}（恒 {@code null}，FE 走基座
     * {@code furnace_power_port}）；单动力 FE 站仍读 {@link StationKind#side()}。
     * 应力站没有任何 FE 面。
     *
     * @param kind   工位种类
     * @param facing 机器正面朝向（{@code ProcessStationBlock.FACING}）
     * @return FE 面；不接受 FE / 空入参 = {@code null}
     */
    public static Direction feFace(StationKind kind, Direction facing) {
        if (kind == null || facing == null || !kind.acceptsEnergy()) {
            return null;
        }
        return worldFace(feSideOf(kind), facing);
    }

    /**
     * <b>FE 端子相对正面的侧别</b> —— 统一读取点。
     *
     * <p>HYBRID ⇒ {@link StationKind#feSide()}；单动力 FE 站 ⇒ {@link StationKind#side()}。
     * 应力站理论上也有 side，但它不接受 FE，{@link #feFace} 会先返回 {@code null}。
     *
     * @param kind 工位种类
     * @return FE 侧别；空入参返回 {@code null}
     */
    public static StationKind.PortSide feSideOf(StationKind kind) {
        if (kind == null) {
            return null;
        }
        return kind.isHybrid() ? kind.feSide() : kind.side();
    }

    /**
     * 这一面能不能接传动轴（Create 的 {@code hasShaftTowards} 判据）。
     *
     * <p>只有应力站<b>那一面</b>为 {@code true}；其余 5 面（含上下与对面）一律 {@code false}。
     * 注意 {@code side == null} 也必须返回 {@code false} —— 不能因为
     * 「非应力站的轴面也是 {@code null}」就判成相等。
     *
     * <p>HYBRID（两台竖炉）也返回 {@code false}：{@link StationKind#side()} 为
     * {@code null} ⇒ 控制器四面都不接轴，Create 轴接基座的
     * {@code furnace_stress_port}。FE 面由 {@link #acceptsFeOn} 单独判。
     *
     * @param kind   工位种类
     * @param facing 机器正面朝向
     * @param side   被问的那一面
     * @return 只有 {@link #shaftFace} 那一面为 {@code true}
     */
    public static boolean acceptsShaftOn(StationKind kind, Direction facing, Direction side) {
        Direction shaft = shaftFace(kind, facing);
        return shaft != null && shaft == side;
    }

    /**
     * 这一面能不能暴露 FE（{@code ModBlockCapabilities} 的面门控）。
     *
     * <p>只有 FE 面<b>那一面</b>为 {@code true}；其余 5 面一律 {@code false}。
     * 应力站没有任何一面暴露 FE（{@link #feFace} 为 {@code null} ⇒ 这里恒 {@code false}）。
     * HYBRID 没有任何一面为 {@code true}（FE 由 {@code furnace_power_port} 的
     * provider 转交控制器蓄电罐，控制器本身不暴露 FE）。
     *
     * @param kind   工位种类
     * @param facing 机器正面朝向
     * @param side   被问的那一面
     * @return 只有 {@link #feFace} 那一面为 {@code true}
     */
    public static boolean acceptsFeOn(StationKind kind, Direction facing, Direction side) {
        Direction fe = feFace(kind, facing);
        return fe != null && fe == side;
    }
}

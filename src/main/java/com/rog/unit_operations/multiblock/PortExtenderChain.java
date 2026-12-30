/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.multiblock;

/**
 * <b>拓展接口（{@code port_extender}）的宿主链解析 —— 纯口径</b>（零 MC import ⇒ 离线可断言）。
 *
 * <h2>🔴 它解析什么</h2>
 * 拓展接口贴在标准端口的<b>朝外面外侧</b>：它的 {@code FACING} 指向正面（朝外主面），
 * 背面 = {@code FACING.getOpposite()}，宿主就在背面那一格。沿背面一直走：
 * <ul>
 *   <li>背面是<b>同朝向</b>的 {@code port_extender} ⇒ 级联，继续沿它的背面走；</li>
 *   <li>背面是<b>同朝向</b>的合法标准端口 ⇒ 链尾命中，返回那个宿主；</li>
 *   <li>其它一切（空气 / 非端口 / 朝向不符 / 链超长）⇒ 返回 {@code null}。</li>
 * </ul>
 *
 * <h2>🔴 合法宿主只有五件：五类标准端口</h2>
 * {@code item_input_port} / {@code item_output_port} / {@code machine_fe_port} /
 * {@code machine_fluid_port} / {@code machine_gas_port} —— 它们的能力都已由
 * {@code ModBlockCapabilities} 按 {@code FACING} 面门控，且正好覆盖拓展接口转发的四类能力
 * （物品 / 流体 / 气体 / FE）。
 * <p>🔴 <b>刻意不认</b>：
 * <ul>
 *   <li>{@code machine_stress_port} / {@code furnace_stress_port}：旋转动力学轴口，
 *       不是四类能力面，绝不能把拓展接口当应力延长段；</li>
 *   <li>旧竖炉 {@code furnace_power_port}：第四代已由 {@code machine_fe_port} 取代，
 *       且它只认正上方控制器，不参与 {@code MachinePortPlacement} 反查链路；</li>
 *   <li>旧池专用口（{@code chem_pool_*} / {@code electro_pool_*}）：已不进任何 v4 spec，
 *       不再有流体 / 气体能力。</li>
 * </ul>
 * 这份白名单的唯一真值点就是 {@link #cellForBlockPath(String)}（按注册路径判定）。
 *
 * <h2>🔴 为什么级联时每一跳都要求同朝向</h2>
 * 拓展接口承诺「以 {@code FACING} 那一面朝外」，宿主端口的能力也只在 {@code FACING}
 * 面暴露。若链中间某一跳朝向不同，它自己的正面就不在这条直线上 —— 视为链断（返回
 * {@code null}），不「跳过」中间方块，免得从看不见的缝里接线。
 *
 * <h2>🔴 防环 / 防超长</h2>
 * 一维直线步进（每次只沿同一水平方向走一格）在有限世界里天然不可能绕回原点；
 * 但世界适配器（或测试里的假世界）理论上可以返回任何东西。因此固定最多检查
 * {@link #MAX_CHAIN} 格背面邻居：够用（正常级联 1~3 节）且绝不会卡死。
 *
 * <h2>为什么零 MC import</h2>
 * 自测（{@code UnitOperationsSelfTest}）跑在不启动 FML 的 JVM 里，只能验纯类。
 * 世界访问被抽象成 {@link World}（两问：这一格是什么类型、朝向下标多少），
 * MC 侧的适配器（{@code ModBlockCapabilities} 的私有适配器）只负责填这两个答案。
 */
public final class PortExtenderChain {

    private PortExtenderChain() {
    }

    /** 链最多检查的背面邻居格数（含级联拓展接口与最终宿主）。 */
    public static final int MAX_CHAIN = 32;

    /** 水平朝向数（与工程口径一致：0=north / 1=east / 2=south / 3=west）。 */
    public static final int FACING_COUNT = 4;

    /** 朝向下标：北。 */
    public static final int NORTH = 0;
    /** 朝向下标：东。 */
    public static final int EAST = 1;
    /** 朝向下标：南。 */
    public static final int SOUTH = 2;
    /** 朝向下标：西。 */
    public static final int WEST = 3;

    /**
     * 一格在链解析里的「身份」。
     * <p>{@link #OTHER} = 链断（空气 / 非端口 / 不认的端口）。
     */
    public enum Cell {
        /** 不是链上可认的方块（空气、机器结构件、应力口、旧端口……）。 */
        OTHER,
        /** 拓展接口本身（可级联）。 */
        EXTENDER,
        /** 物品输入口（合法宿主）。 */
        ITEM_IN,
        /** 物品输出口（合法宿主）。 */
        ITEM_OUT,
        /** FE 电力口（合法宿主）。 */
        FE,
        /** 标准流体口（合法宿主）。 */
        FLUID,
        /** 标准气体口（合法宿主）。 */
        GAS
    }

    /**
     * 世界访问抽象 —— MC 侧适配器只需回答这两个问题。
     * <p>坐标是绝对世界坐标；朝向下标见 {@link #NORTH}..{@link #WEST}，
     * 无朝向（{@link #OTHER} 格）返回 -1。
     */
    public interface World {

        /** 这一格的 {@link Cell} 身份（永远是枚举，不返回 null 更稳，但实现返回 null 也按 OTHER 处理）。 */
        Cell cellAt(int x, int y, int z);

        /** 这一格的水平朝向下标（0..3），没有则 -1。 */
        int facingAt(int x, int y, int z);
    }

    /**
     * 命中的宿主：世界坐标 + 宿主种类 + 宿主朝向（恒等于拓展接口朝向）。
     *
     * @param x      宿主 X
     * @param y      宿主 Y
     * @param z      宿主 Z
     * @param kind   宿主种类（永远是 {@link #isHost(Cell)} 为真的值）
     * @param facing 宿主朝向下标（0..3）
     */
    public record Host(int x, int y, int z, Cell kind, int facing) {
    }

    /**
     * <b>完整方块路径 → 链格类型</b>（白名单唯一真值点）。
     *
     * <p>只认五类标准端口 + 拓展接口本身；其余一律 {@link Cell#OTHER}：
     * 应力口（{@code machine_stress_port} / {@code furnace_stress_port}）、
     * 旧竖炉 FE 口（{@code furnace_power_port}）、旧池专用口，全部不在白名单里。
     *
     * @param path 方块注册路径（不含命名空间），可为 {@code null}
     * @return 链格类型；不认 ⇒ {@link Cell#OTHER}
     */
    public static Cell cellForBlockPath(String path) {
        if (path == null) {
            return Cell.OTHER;
        }
        return switch (path) {
            case "port_extender" -> Cell.EXTENDER;
            case "item_input_port" -> Cell.ITEM_IN;
            case "item_output_port" -> Cell.ITEM_OUT;
            case "machine_fe_port" -> Cell.FE;
            case "machine_fluid_port" -> Cell.FLUID;
            case "machine_gas_port" -> Cell.GAS;
            // 🔴 刻意不列：machine_stress_port / furnace_stress_port /
            //    furnace_power_port / chem_pool_* / electro_pool_* ⇒ OTHER（链断）。
            default -> Cell.OTHER;
        };
    }

    /**
     * @param cell 链格类型
     * @return 是不是五类合法宿主之一（拓展接口 / OTHER 都不算宿主）
     */
    public static boolean isHost(Cell cell) {
        return cell == Cell.ITEM_IN || cell == Cell.ITEM_OUT || cell == Cell.FE
                || cell == Cell.FLUID || cell == Cell.GAS;
    }

    /**
     * @param facing 朝向下标（0..3）
     * @return 相反方向的下标（顺时针 180°）
     */
    public static int opposite(int facing) {
        return (facing + 2) & 3;
    }

    /**
     * @param facing 朝向下标（0..3）
     * @return 该朝向在 X 轴的步进（-1 / 0 / +1）
     */
    public static int deltaX(int facing) {
        return switch (facing) {
            case EAST -> 1;
            case WEST -> -1;
            default -> 0;
        };
    }

    /**
     * @param facing 朝向下标（0..3）
     * @return 该朝向在 Z 轴的步进（-1 / 0 / +1）
     */
    public static int deltaZ(int facing) {
        return switch (facing) {
            case NORTH -> -1;
            case SOUTH -> 1;
            default -> 0;
        };
    }

    /**
     * <b>从拓展接口出发，沿背面解析宿主链</b>。
     *
     * <p>从 {@code (x,y,z)}（拓展接口自己所在格）开始，第一步就走
     * {@code facing} 的反方向（背面），之后每步同向。每跳都要求：
     * 格类型 ∈ {拓展接口，五类合法宿主}，且该格朝向 == {@code facing}；
     * 碰到拓展接口继续，碰到宿主返回它，碰到其它 / 朝向不符立刻 {@code null}。
     * 超过 {@link #MAX_CHAIN} 格仍未命中 ⇒ {@code null}。
     *
     * @param world  世界访问抽象
     * @param x      拓展接口 X
     * @param y      拓展接口 Y
     * @param z      拓展接口 Z
     * @param facing 拓展接口朝向下标（0..3；非水平 / 越界 ⇒ {@code null}）
     * @return 命中的宿主；未命中 ⇒ {@code null}
     */
    public static Host resolve(World world, int x, int y, int z, int facing) {
        if (world == null || facing < 0 || facing >= FACING_COUNT) {
            return null;
        }
        int back = opposite(facing);
        int dx = deltaX(back);
        int dz = deltaZ(back);
        int cx = x;
        int cy = y;
        int cz = z;
        for (int step = 0; step < MAX_CHAIN; step++) {
            cx += dx;
            cz += dz;
            Cell cell = world.cellAt(cx, cy, cz);
            if (cell == null || cell == Cell.OTHER) {
                // 🔴 链断：空气 / 非端口 / 不认的端口 —— 不跳过、不继续找。
                return null;
            }
            int f = world.facingAt(cx, cy, cz);
            if (f != facing) {
                // 🔴 每一跳都必须与拓展接口同朝向（含级联中间件）。
                return null;
            }
            if (cell == Cell.EXTENDER) {
                continue;
            }
            return new Host(cx, cy, cz, cell, f);
        }
        // 🔴 超过链长上限（超长链 / 假世界成环）⇒ 失效，绝不无限走。
        return null;
    }
}

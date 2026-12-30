/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>直拉单晶炉 {@code crystal_puller} 3(X) × 3(Z) × 6(Y) = 54 格数据表</b>
 * （{@code 思路-两种竖炉多方块.md §2.3} 的逐格字面量副本）。
 *
 * <h2>🔴 逐格写字面量，不用循环生成</h2>
 * 理由同 {@link ZoneRefinerLayout}：自测会用独立写死的同一张表逐格比对。
 *
 * <h2>形态（authored，正面 = -Z）</h2>
 * <pre>
 *  Y0 基座：  F G T / G G G / G G G      （7 格石墨基座 + (0,0,0) 的 FE 底座端口 F
 *                                        + (2,0,0) 的应力底座端口 T）
 *  Y1 坩埚：  C w s / R K R / s V s
 *  Y2 颈部：  s w s / R · R / s V s
 *  Y3 提拉下：s w s / S U S / s V s      （S = 封闭钢壳板，只留正面云母窗）
 *  Y4 提拉上：s w s / S U S / s V s      （S = 封闭钢壳板，只留正面云母窗）
 *  Y5 顶盖：  s w s / t W t / s t s      （W = 绞盘顶盖 winch_cap）
 * </pre>
 * 控制器的 authored 位置恒为 {@code (0,1,0)}（正面左下角、基座层之上）。
 *
 * <p>🔸 2026-11-22 端口定案（用户：「两个多方块的炉子结构的应力接口太突兀，
 * 我想让他们和 fe 接口一样，在底盘」）：FE 仍在 {@code (0,0,0)}，应力端口
 * {@code furnace_stress_port} 改为基座正面右端角 {@code (2,0,0)}，
 * 与 FE 一样 authored {@code north}。它是<b>必需结构格</b>：缺了或放反都不成型，
 * 蓝图也包含它。
 *
 * <p>↔ 直拉炉独立套件（2026-11-22）：{@code graphite_base / steel_post /
 * steel_beam / mica_window / crystal_heater / steel_shell} + 保留件
 * {@code crucible / pull_chamber / winch_cap}。与区域熔炼炉的砖/铸铁/铜套件
 * <b>零共用</b>（{@code StructureShapes.IDS[24..29]}，由 KITS-ART 注册，
 * 本表只写 id）。
 * <p>2026-11-22 用户反馈「直拉炉像脚手架」⇒ Y3/Y4 两侧的敞开钢桁架换成整格
 * {@code steel_shell} 钢壳板，只留正面 5 层 {@code mica_window} 观察窗、
 * 顶部绞盘与底部石墨坩埚；整台读作封闭提拉炉。
 * <p>自由格三选一：{@code steel_shell / graphite_base / air}（默认 {@code steel_shell}）。
 * <p>🔸 2026-11-22 用户「上方的两个架梁要旋转一下，旋转 90 度」：Y5 顶部三根
 * {@code steel_beam} 的桁架面从沿 X 转成<b>沿 Z</b>（盒的 x/z 互换、y 不变）。
 * 三根共用同一个方块 ⇒ 背面中格那根也一起转，不为它单独做朝向。
 *
 * @see VerticalFurnaceLayout 引擎
 * @see ZoneRefinerLayout 区域熔炼炉
 */
public final class CrystalPullerLayout {

    private CrystalPullerLayout() {
    }

    /** 宽（X）。 */
    public static final int SIZE_X = 3;
    /** 高（Y）。 */
    public static final int SIZE_Y = 6;
    /** 深（Z）。 */
    public static final int SIZE_Z = 3;
    /** 总格数 = 54。 */
    public static final int CELL_COUNT = SIZE_X * SIZE_Y * SIZE_Z;

    /** 控制器 authored x（正面左下角）。 */
    public static final int CONTROLLER_X = 0;
    /** 控制器 authored y（基座层之上）。 */
    public static final int CONTROLLER_Y = 1;
    /** 控制器 authored z（正面那一排）。 */
    public static final int CONTROLLER_Z = 0;

    /** 控制器短 id。 */
    public static final String CONTROLLER_ID = "crystal_puller";

    /** 整台数据（唯一真值）。 */
    public static final VerticalFurnaceLayout.Spec SPEC = new VerticalFurnaceLayout.Spec(
            "crystal_puller", SIZE_X, SIZE_Y, SIZE_Z,
            CONTROLLER_ID, CONTROLLER_X, CONTROLLER_Y, CONTROLLER_Z,
            cells());

    /**
     * 54 格逐格期望（字面量；顺序 = {@code (y*3 + z)*3 + x}）。
     */
    private static VerticalFurnaceLayout.Cell[] cells() {
        int north = VerticalFurnaceLayout.NORTH;
        return new VerticalFurnaceLayout.Cell[] {
                // ── Y=0 基座层（7 格石墨基座 + FE 端口 + 应力端口）─────────────
                VerticalFurnaceLayout.block("furnace_power_port", north), // (0,0,0) F
                VerticalFurnaceLayout.block("graphite_base"),             // (1,0,0) G
                VerticalFurnaceLayout.block("furnace_stress_port", north), // (2,0,0) T
                VerticalFurnaceLayout.block("graphite_base"),             // (0,0,1) G
                VerticalFurnaceLayout.block("graphite_base"),             // (1,0,1) G
                VerticalFurnaceLayout.block("graphite_base"),             // (2,0,1) G
                VerticalFurnaceLayout.block("graphite_base"),             // (0,0,2) G
                VerticalFurnaceLayout.block("graphite_base"),             // (1,0,2) G
                VerticalFurnaceLayout.block("graphite_base"),             // (2,0,2) G

                // ── Y=1 控制器 + 坩埚/加热环 ───────────────────────────────
                VerticalFurnaceLayout.block("crystal_puller", north),     // (0,1,0) C
                VerticalFurnaceLayout.block("mica_window", north),        // (1,1,0) w
                VerticalFurnaceLayout.block("steel_post"),                // (2,1,0) s
                VerticalFurnaceLayout.block("crystal_heater"),            // (0,1,1) R
                VerticalFurnaceLayout.block("crucible"),                  // (1,1,1) K
                VerticalFurnaceLayout.block("crystal_heater"),            // (2,1,1) R
                VerticalFurnaceLayout.block("steel_post"),                // (0,1,2) s
                VerticalFurnaceLayout.free("steel_shell", "graphite_base", "air"), // (1,1,2) V
                VerticalFurnaceLayout.block("steel_post"),                // (2,1,2) s

                // ── Y=2 颈部（籽晶生长区）──────────────────────────────────
                VerticalFurnaceLayout.block("steel_post"),                // (0,2,0) s
                VerticalFurnaceLayout.block("mica_window", north),        // (1,2,0) w
                VerticalFurnaceLayout.block("steel_post"),                // (2,2,0) s
                VerticalFurnaceLayout.block("crystal_heater"),            // (0,2,1) R
                VerticalFurnaceLayout.air(),                              // (1,2,1) ·
                VerticalFurnaceLayout.block("crystal_heater"),            // (2,2,1) R
                VerticalFurnaceLayout.block("steel_post"),                // (0,2,2) s
                VerticalFurnaceLayout.free("steel_shell", "graphite_base", "air"), // (1,2,2) V
                VerticalFurnaceLayout.block("steel_post"),                // (2,2,2) s

                // ── Y=3 提拉腔（下）────────────────────────────────────────
                VerticalFurnaceLayout.block("steel_post"),                // (0,3,0) s
                VerticalFurnaceLayout.block("mica_window", north),        // (1,3,0) w
                VerticalFurnaceLayout.block("steel_post"),                // (2,3,0) s
                VerticalFurnaceLayout.block("steel_shell"),               // (0,3,1) S 封闭钢壳
                VerticalFurnaceLayout.block("pull_chamber"),              // (1,3,1) U
                VerticalFurnaceLayout.block("steel_shell"),               // (2,3,1) S 封闭钢壳
                VerticalFurnaceLayout.block("steel_post"),                // (0,3,2) s
                VerticalFurnaceLayout.free("steel_shell", "graphite_base", "air"), // (1,3,2) V
                VerticalFurnaceLayout.block("steel_post"),                // (2,3,2) s

                // ── Y=4 提拉腔（上）────────────────────────────────────────
                VerticalFurnaceLayout.block("steel_post"),                // (0,4,0) s
                VerticalFurnaceLayout.block("mica_window", north),        // (1,4,0) w
                VerticalFurnaceLayout.block("steel_post"),                // (2,4,0) s
                VerticalFurnaceLayout.block("steel_shell"),               // (0,4,1) S 封闭钢壳
                VerticalFurnaceLayout.block("pull_chamber"),              // (1,4,1) U
                VerticalFurnaceLayout.block("steel_shell"),               // (2,4,1) S 封闭钢壳
                VerticalFurnaceLayout.block("steel_post"),                // (0,4,2) s
                VerticalFurnaceLayout.free("steel_shell", "graphite_base", "air"), // (1,4,2) V
                VerticalFurnaceLayout.block("steel_post"),                // (2,4,2) s

                // ── Y=5 顶盖层 ─────────────────────────────────────────────
                VerticalFurnaceLayout.block("steel_post"),                // (0,5,0) s
                VerticalFurnaceLayout.block("mica_window", north),        // (1,5,0) w
                VerticalFurnaceLayout.block("steel_post"),                // (2,5,0) s
                VerticalFurnaceLayout.block("steel_beam"),                // (0,5,1) t
                VerticalFurnaceLayout.block("winch_cap"),                 // (1,5,1) W
                VerticalFurnaceLayout.block("steel_beam"),                // (2,5,1) t
                VerticalFurnaceLayout.block("steel_post"),                // (0,5,2) s
                VerticalFurnaceLayout.block("steel_beam"),                // (1,5,2) t
                VerticalFurnaceLayout.block("steel_post"),                // (2,5,2) s
        };
    }
}

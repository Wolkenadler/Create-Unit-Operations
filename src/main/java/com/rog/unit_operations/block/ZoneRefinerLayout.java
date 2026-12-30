/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>区域熔炼炉 {@code zone_refiner} 5(X) × 3(Z) × 3(Y) = 45 格数据表</b>
 * —— 横躺的隧道式熔区炉（2026-11-22 用户定案：两台炉子外观必须不一样）。
 *
 * <h2>🔴 逐格写字面量，不用循环生成</h2>
 * 自测第 100/101 组会用<b>独立写死的同一张表</b>逐格比对；循环生成会让「表错了」
 * 和「生成器错了」互相掩护。顺序 = {@link VerticalFurnaceLayout#cellIndex}：
 * 先按 y 层、再按 z 排、最后按 x 列。
 *
 * <h2>形态（authored，正面 = -Z；熔区环沿 X 轴走）</h2>
 * <pre>
 *  Y0 基座（5×3：13 格 firebrick_base + FE 底座端口 F + 应力底座端口 T）：
 *      z0  F P P P T      F = furnace_power_port（控制器 (0,1,0) 正下方）
 *                         T = furnace_stress_port（正面一排远端角 (4,0,0)）
 *      z1  P P P P P
 *      z2  P P P P P
 *  Y1 管道层：
 *      z0  C H H H v      C=控制器 (0,1,0)，H=heating_coil ×3，v=heat_window (4,1,0)
 *      z1  p · · · ·      p=iron_post (0,1,1)；x1..4 = 石英管/熔区通道（必需空气）
 *      z2  p H H H c      p=iron_post (0,1,2)；H ×3；c=firebrick_wall (4,1,2)
 *  Y2 顶架（完整方块铸铁柱梁框）：
 *      z0  p b b b b      p=iron_post (0,2,0)；b=iron_beam ×4
 *      z1  p b b b b      p=iron_post (0,2,1)；b ×4
 *      z2  p b b b b      p=iron_post (0,2,2)；b ×4
 * </pre>
 * 控制器 authored 位置恒为 {@code (0,1,0)}（正面左下角、基座层之上）。
 * 熔区环沿 {@code (x=1..4, y=1, z=1)} 的横管走；{@code ringPos 0..1} 映射到
 * x=1..4（0 = 靠控制器那一端）。
 *
 * <p>🔸 2026-11-22 用户定案「铸铁管梁和立柱要是完整方块的」：{@code iron_post}
 * 与 {@code iron_beam} 都是<b>完整 16×16×16 方块</b>（1 盒 / 4096 px³）。
 * 12 根横梁沿 X 连成三排整格铸铁框，与 5 根整格立柱一起，把整台读成
 * 「砖基座 + 砖壁 + 完整方块铸铁柱梁框 + 顶部烟囱 + 控制器」的一个整体。
 *
 * <p>🔸 2026-11-22 用户定案：<b>排气烟囱改成外挂件</b>，不再占结构格 ——
 * 顶架远端 {@code (4,2,1)} 由 {@code exhaust_stack} 改回 {@code iron_beam}，
 * 45 格仍是 41 方块 + 4 必需空气。烟囱（{@code ChimneyBlock}）放在<b>屋顶顶部</b>
 * 另放 1 个（预览画在 {@code (4,3,1)}，底座法兰坐在末端顶梁上、筒身垂直向上），
 * 不参与成型判定；蓝图不含它。
 *
 * <p>🔸 2026-11-22 端口定案（用户：「两个多方块的炉子结构的应力接口太突兀，
 * 我想让他们和 fe 接口一样，在底盘」）：FE 仍在 {@code (0,0,0)}，应力端口
 * {@code furnace_stress_port} 改为基座正面一排的远端角 {@code (4,0,0)}，
 * 与 FE 一样 authored {@code north}（蓝色 FE 板 / 铜色轴孔都朝整机正面）。
 * 它是<b>必需结构格</b>：缺了或放反都不成型，蓝图也包含它。
 *
 * <p>↔ 重工业耐火炉件（2026-11-22）：{@code firebrick_base / firebrick_wall / iron_post /
 * iron_beam / heat_window} + 炉体件 {@code heating_coil}
 * （由 ART 注册，本表只写 id）。本布局没有自由格、没有忽略格。
 *
 * @see VerticalFurnaceLayout 引擎
 * @see CrystalPullerLayout 直拉单晶炉（竖塔 3×3×6，保持不动）
 */
public final class ZoneRefinerLayout {

    private ZoneRefinerLayout() {
    }

    /** 宽（X，隧道方向）。 */
    public static final int SIZE_X = 5;
    /** 高（Y）。 */
    public static final int SIZE_Y = 3;
    /** 深（Z）。 */
    public static final int SIZE_Z = 3;
    /** 总格数 = 45。 */
    public static final int CELL_COUNT = SIZE_X * SIZE_Y * SIZE_Z;

    /** 控制器 authored x（正面左下角）。 */
    public static final int CONTROLLER_X = 0;
    /** 控制器 authored y（基座层之上）。 */
    public static final int CONTROLLER_Y = 1;
    /** 控制器 authored z（正面那一排）。 */
    public static final int CONTROLLER_Z = 0;

    /** 控制器短 id。 */
    public static final String CONTROLLER_ID = "zone_refiner";

    /** 整台数据（唯一真值）。 */
    public static final VerticalFurnaceLayout.Spec SPEC = new VerticalFurnaceLayout.Spec(
            "zone_refiner", SIZE_X, SIZE_Y, SIZE_Z,
            CONTROLLER_ID, CONTROLLER_X, CONTROLLER_Y, CONTROLLER_Z,
            cells());

    /**
     * 45 格逐格期望（字面量；顺序 = {@code (y*3 + z)*5 + x}）。
     */
    private static VerticalFurnaceLayout.Cell[] cells() {
        int north = VerticalFurnaceLayout.NORTH;
        return new VerticalFurnaceLayout.Cell[] {
                // ── Y=0 基座层（5×3 = 13 格耐火砖 + FE 端口 + 应力端口）─────────
                VerticalFurnaceLayout.block("furnace_power_port", north), // (0,0,0) F
                VerticalFurnaceLayout.block("firebrick_base"),            // (1,0,0) P
                VerticalFurnaceLayout.block("firebrick_base"),            // (2,0,0) P
                VerticalFurnaceLayout.block("firebrick_base"),            // (3,0,0) P
                VerticalFurnaceLayout.block("furnace_stress_port", north), // (4,0,0) T
                VerticalFurnaceLayout.block("firebrick_base"),            // (0,0,1) P
                VerticalFurnaceLayout.block("firebrick_base"),            // (1,0,1) P
                VerticalFurnaceLayout.block("firebrick_base"),            // (2,0,1) P
                VerticalFurnaceLayout.block("firebrick_base"),            // (3,0,1) P
                VerticalFurnaceLayout.block("firebrick_base"),            // (4,0,1) P
                VerticalFurnaceLayout.block("firebrick_base"),            // (0,0,2) P
                VerticalFurnaceLayout.block("firebrick_base"),            // (1,0,2) P
                VerticalFurnaceLayout.block("firebrick_base"),            // (2,0,2) P
                VerticalFurnaceLayout.block("firebrick_base"),            // (3,0,2) P
                VerticalFurnaceLayout.block("firebrick_base"),            // (4,0,2) P

                // ── Y=1 管道层（正面 z0）────────────────────────────────────
                VerticalFurnaceLayout.block("zone_refiner", north),       // (0,1,0) C
                VerticalFurnaceLayout.block("heating_coil"),              // (1,1,0) H
                VerticalFurnaceLayout.block("heating_coil"),              // (2,1,0) H
                VerticalFurnaceLayout.block("heating_coil"),              // (3,1,0) H
                VerticalFurnaceLayout.block("heat_window", north),        // (4,1,0) v
                // ── Y=1 管道层（中间 z1：x1..4 = 必需空气）──────────────────
                VerticalFurnaceLayout.block("iron_post"),                 // (0,1,1) p
                VerticalFurnaceLayout.air(),                              // (1,1,1) ·
                VerticalFurnaceLayout.air(),                              // (2,1,1) ·
                VerticalFurnaceLayout.air(),                              // (3,1,1) ·
                VerticalFurnaceLayout.air(),                              // (4,1,1) ·
                // ── Y=1 管道层（背面 z2）────────────────────────────────────
                VerticalFurnaceLayout.block("iron_post"),                 // (0,1,2) p
                VerticalFurnaceLayout.block("heating_coil"),              // (1,1,2) H
                VerticalFurnaceLayout.block("heating_coil"),              // (2,1,2) H
                VerticalFurnaceLayout.block("heating_coil"),              // (3,1,2) H
                VerticalFurnaceLayout.block("firebrick_wall"),            // (4,1,2) c

                // ── Y=2 顶架（正面 z0）──────────────────────────────────────
                VerticalFurnaceLayout.block("iron_post"),                 // (0,2,0) p
                VerticalFurnaceLayout.block("iron_beam"),                 // (1,2,0) b
                VerticalFurnaceLayout.block("iron_beam"),                 // (2,2,0) b
                VerticalFurnaceLayout.block("iron_beam"),                 // (3,2,0) b
                VerticalFurnaceLayout.block("iron_beam"),                 // (4,2,0) b
                // ── Y=2 顶架（中间 z1：烟囱已改为外挂，这里回到完整铸铁梁）────────
                VerticalFurnaceLayout.block("iron_post"),                 // (0,2,1) p
                VerticalFurnaceLayout.block("iron_beam"),                 // (1,2,1) b
                VerticalFurnaceLayout.block("iron_beam"),                 // (2,2,1) b
                VerticalFurnaceLayout.block("iron_beam"),                 // (3,2,1) b
                VerticalFurnaceLayout.block("iron_beam"),                 // (4,2,1) b
                // ── Y=2 顶架（背面 z2）──────────────────────────────────────
                VerticalFurnaceLayout.block("iron_post"),                 // (0,2,2) p
                VerticalFurnaceLayout.block("iron_beam"),                 // (1,2,2) b
                VerticalFurnaceLayout.block("iron_beam"),                 // (2,2,2) b
                VerticalFurnaceLayout.block("iron_beam"),                 // (3,2,2) b
                VerticalFurnaceLayout.block("iron_beam"),                 // (4,2,2) b
        };
    }
}

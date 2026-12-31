/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.multiblock;

/**
 * <b>发酵浸取罐 {@code fermenter} 布局（5×5×4 · 2026-12-31）</b> —— 纯类，零 MC import。
 *
 * <p>🔴 本文件由 fermenter-dev 手写真值表（逐格字面量，风格与 {@code 工具/gen_v5_machine_specs.py}
 * 生成的 {@link MetallurgyMachineSpecs} 一致），成型判定（{@link MachineSpec#validate}）、
 * 端口反查（{@code MachinePortPlacement}）、蓝图（{@code schematics/发酵浸取罐蓝图.nbt}）
 * 吃同一份表。蓝图生成器 {@code 工具/gen_blueprint_fermenter.py} 直接解析本文件的
 * {@code cells[i] = cell("id", facing, MachineRole.X);} 字面量，不另抄布局。
 *
 * <h2>布局口径（authored：x 西→东 / y 下→上 / z 北→南；正面朝南 = 2）</h2>
 * <ul>
 *   <li><b>fermenter</b>（发酵浸取罐）5×5×4：总 100 格，<b>非空气 70 / 空气 30</b>
 *       （y=0 25 / y=1 13 / y=2 19 / y=3 13 非空气）；</li>
 *   <li>控制器 = {@code machine_console_fermenter} @ (2,0,4) 朝南；</li>
 *   <li>FE @ (4,0,0) 朝东 · FLUID_IN @ (4,0,3) 朝东；</li>
 *   <li>ITEM_IN @ (1,0,4) 朝南（中控台左侧）· ITEM_OUT @ (3,0,4) 朝南（中控台右侧）。</li>
 *   <li><b>无 STRESS 角色 / 无应力端口、不消耗应力</b>：西侧 (0,0,2) 只是 {@code v5k_deck} 地台。</li>
 * </ul>
 *
 * <p>🔸 2026-12-31 用户改版：y=1 只保留 3×3 罐体与四角立柱（其余 12 格空气，不再有管道 / 阀门 / 仪表）；
 * y=2 四角改为钢灰柜体 {@code v4_cabinet_steel}（其余桁架不动）；移除应力接口（(0,0,2) 改回地台）。
 *
 * <h2>结构语义（专属中控台 {@code machine_console_fermenter} + 专属发酵罐槽体
 * {@code fermenter_vat} + y=2 四角钢灰柜体 {@code v4_cabinet_steel}，其余复用既有 {@code v5k_*} 通用方块）</h2>
 * <pre>
 *   y=3（顶冠）：北排 5 格折板顶 + 南排 5 格折板顶（两片外斜檐口，中间留出 3×3 发酵仓的
 *                 "通气口"）；西侧桁架梁上落料斗、东侧桁架梁上立式储罐、正中桁架桥上坐电机。
 *   y=2（罐口桁架框）：5×5 一圈中四角 (0,2,0)/(4,2,0)/(0,2,4)/(4,2,4) 为 v4_cabinet_steel 钢灰柜体
 *                 （无朝向，facing -1）；其余为 15 格 v5k_truss：北/南排中间 3 格沿 X 连梁、
 *                 东/西列中间 3 格沿 Z 连梁、正中 x=2 一列 3 格桁架梁是电机桥（(2,2,1)..(2,2,3)）；
 *                 左右两条 1×3 开口能看到罐内发酵液面。
 *   y=1（罐体与立柱）：中央 3×3 专属 fermenter_vat 开口发酵/浸取槽（无朝向、6 布尔连纹；液面 y=8）；
 *                 四角 (0,1,0)/(4,1,0)/(0,1,4)/(4,1,4) 为 v5k_column 立柱（朝北）；
 *                 其余 12 格全部为空气（不再有管道 / 阀门 / 仪表）。
 *   y=0（基座）：5×5 v5k_deck 钢地台（西侧 (0,0,2) 只是地台，无应力口）+ FE / FLUID_IN /
 *                 ITEM_IN / ITEM_OUT 四个端口 + 中控台；前沿一排 IN / K / OUT 朝南。
 * </pre>
 * <p>布局按"发酵/浸取"语义组织：敞口专属罐体（可见液面）+ 四角立柱 + 顶部钢灰柜体 / 桁架井口 /
 * 搅拌电机与进料斗/储罐；<b>机器不消耗应力</b>（无 STRESS 角色 / 端口）；比浸出槽（8×3×3 长槽）
 * 更竖向集中，适合发酵浸取工段。
 */
public final class FermenterSpec {

    private FermenterSpec() {
    }

    /** 机器 id。 */
    public static final String FERMENTER_ID = "fermenter";

    /** 发酵浸取罐唯一布局（{@link MachineSpecs} 静态块注册）。 */
    public static final MachineSpec SPEC = build_fermenter();

    private static MachineSpec build_fermenter() {
        MachineCell[] cells = new MachineCell[100];

        // ── y=0：5×5 钢地台（无应力口）+ 4 个端口 + 中控台 ───────────────────
        cells[0] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (0,0,0)
        cells[1] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (1,0,0)
        cells[2] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (2,0,0)
        cells[3] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (3,0,0)
        cells[4] = cell("unit_operations:machine_fe_port", 1, MachineRole.FE); // FE:E (4,0,0)
        cells[5] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (0,0,1)
        cells[6] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (1,0,1)
        cells[7] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (2,0,1)
        cells[8] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (3,0,1)
        cells[9] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (4,0,1)
        cells[10] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (0,0,2) 原应力口位：已改回地台（不消耗应力）
        cells[11] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (1,0,2)
        cells[12] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (2,0,2)
        cells[13] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (3,0,2)
        cells[14] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (4,0,2)
        cells[15] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (0,0,3)
        cells[16] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (1,0,3)
        cells[17] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (2,0,3)
        cells[18] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (3,0,3)
        cells[19] = cell("unit_operations:machine_fluid_port", 1, MachineRole.FLUID_IN); // FLUID_IN:E (4,0,3)
        cells[20] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (0,0,4)
        cells[21] = cell("unit_operations:item_input_port", 2, MachineRole.ITEM_IN); // IN:S (1,0,4)
        cells[22] = cell("unit_operations:machine_console_fermenter", 2, MachineRole.CONTROLLER); // K:S (2,0,4)
        cells[23] = cell("unit_operations:item_output_port", 2, MachineRole.ITEM_OUT); // OUT:S (3,0,4)
        cells[24] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (4,0,4)

        // ── y=1：3×3 专属 fermenter_vat 开口发酵浸取槽体 + 四角立柱（其余 12 格空气）──────
        cells[25] = cell("unit_operations:v5k_column", 0, MachineRole.SHELL); // kj (0,1,0)
        cells[26] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,1,0)
        cells[27] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,1,0) 原北侧进料管位：已删，改空气
        cells[28] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,1,0)
        cells[29] = cell("unit_operations:v5k_column", 0, MachineRole.SHELL); // kj (4,1,0)
        cells[30] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,1,1) 原西侧管汇位：已删，改空气
        cells[31] = cell("unit_operations:fermenter_vat", -1, MachineRole.SHELL); // fv (1,1,1) 发酵槽体
        cells[32] = cell("unit_operations:fermenter_vat", -1, MachineRole.SHELL); // fv (2,1,1) 发酵槽体
        cells[33] = cell("unit_operations:fermenter_vat", -1, MachineRole.SHELL); // fv (3,1,1) 发酵槽体
        cells[34] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,1,1) 原东侧管汇位：已删，改空气
        cells[35] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,1,2) 原西侧阀位：已删，改空气
        cells[36] = cell("unit_operations:fermenter_vat", -1, MachineRole.SHELL); // fv (1,1,2) 发酵槽体
        cells[37] = cell("unit_operations:fermenter_vat", -1, MachineRole.SHELL); // fv (2,1,2) 发酵槽体
        cells[38] = cell("unit_operations:fermenter_vat", -1, MachineRole.SHELL); // fv (3,1,2) 发酵槽体
        cells[39] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,1,2) 原侧表盘位：已删，改空气
        cells[40] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,1,3) 原西侧管汇位：已删，改空气
        cells[41] = cell("unit_operations:fermenter_vat", -1, MachineRole.SHELL); // fv (1,1,3) 发酵槽体
        cells[42] = cell("unit_operations:fermenter_vat", -1, MachineRole.SHELL); // fv (2,1,3) 发酵槽体
        cells[43] = cell("unit_operations:fermenter_vat", -1, MachineRole.SHELL); // fv (3,1,3) 发酵槽体
        cells[44] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,1,3) 原进液阀位：已删，改空气
        cells[45] = cell("unit_operations:v5k_column", 0, MachineRole.SHELL); // kj (0,1,4)
        cells[46] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,1,4)
        cells[47] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,1,4) 原主表盘位：已删，改空气
        cells[48] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,1,4)
        cells[49] = cell("unit_operations:v5k_column", 0, MachineRole.SHELL); // kj (4,1,4)

        // ── y=2：罐口桁架框（四角钢灰柜体 + 其余 v5k_truss）+ 正中电机桥 ──────
        cells[50] = cell("unit_operations:v4_cabinet_steel", -1, MachineRole.SHELL); // cab (0,2,0) 钢灰柜体（无朝向）
        cells[51] = cell("unit_operations:v5k_truss", 0, MachineRole.SHELL); // jl (1,2,0)
        cells[52] = cell("unit_operations:v5k_truss", 0, MachineRole.SHELL); // jl (2,2,0)
        cells[53] = cell("unit_operations:v5k_truss", 0, MachineRole.SHELL); // jl (3,2,0)
        cells[54] = cell("unit_operations:v4_cabinet_steel", -1, MachineRole.SHELL); // cab (4,2,0) 钢灰柜体（无朝向）
        cells[55] = cell("unit_operations:v5k_truss", 1, MachineRole.SHELL); // jl:E (0,2,1) 西侧连梁
        cells[56] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,2,1) 罐口（可见液面）
        cells[57] = cell("unit_operations:v5k_truss", 1, MachineRole.SHELL); // jl:E (2,2,1) 电机桥
        cells[58] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,2,1) 罐口（可见液面）
        cells[59] = cell("unit_operations:v5k_truss", 1, MachineRole.SHELL); // jl:E (4,2,1) 东侧连梁
        cells[60] = cell("unit_operations:v5k_truss", 1, MachineRole.SHELL); // jl:E (0,2,2) 西侧连梁
        cells[61] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,2,2) 罐口（可见液面）
        cells[62] = cell("unit_operations:v5k_truss", 1, MachineRole.SHELL); // jl:E (2,2,2) 电机桥
        cells[63] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,2,2) 罐口（可见液面）
        cells[64] = cell("unit_operations:v5k_truss", 1, MachineRole.SHELL); // jl:E (4,2,2) 东侧连梁
        cells[65] = cell("unit_operations:v5k_truss", 1, MachineRole.SHELL); // jl:E (0,2,3) 西侧连梁
        cells[66] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,2,3) 罐口（可见液面）
        cells[67] = cell("unit_operations:v5k_truss", 1, MachineRole.SHELL); // jl:E (2,2,3) 电机桥
        cells[68] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,2,3) 罐口（可见液面）
        cells[69] = cell("unit_operations:v5k_truss", 1, MachineRole.SHELL); // jl:E (4,2,3) 东侧连梁
        cells[70] = cell("unit_operations:v4_cabinet_steel", -1, MachineRole.SHELL); // cab (0,2,4) 钢灰柜体（无朝向）
        cells[71] = cell("unit_operations:v5k_truss", 0, MachineRole.SHELL); // jl (1,2,4)
        cells[72] = cell("unit_operations:v5k_truss", 0, MachineRole.SHELL); // jl (2,2,4)
        cells[73] = cell("unit_operations:v5k_truss", 0, MachineRole.SHELL); // jl (3,2,4)
        cells[74] = cell("unit_operations:v4_cabinet_steel", -1, MachineRole.SHELL); // cab (4,2,4) 钢灰柜体（无朝向）

        // ── y=3：南北两片折板檐口 + 电机 / 料斗 / 立式储罐 ──────────────────
        cells[75] = cell("unit_operations:v5k_foldroof_steel", 0, MachineRole.SHELL); // dg:steel:N (0,3,0)
        cells[76] = cell("unit_operations:v5k_foldroof_steel", 0, MachineRole.SHELL); // dg:steel:N (1,3,0)
        cells[77] = cell("unit_operations:v5k_foldroof_steel", 0, MachineRole.SHELL); // dg:steel:N (2,3,0)
        cells[78] = cell("unit_operations:v5k_foldroof_steel", 0, MachineRole.SHELL); // dg:steel:N (3,3,0)
        cells[79] = cell("unit_operations:v5k_foldroof_steel", 0, MachineRole.SHELL); // dg:steel:N (4,3,0)
        cells[80] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,3,1)
        cells[81] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,3,1)
        cells[82] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,3,1)
        cells[83] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,3,1)
        cells[84] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,3,1)
        cells[85] = cell("unit_operations:v5k_hopper", 2, MachineRole.SHELL); // ld:S (0,3,2) 进料斗
        cells[86] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,3,2)
        cells[87] = cell("unit_operations:v5k_motor", 2, MachineRole.SHELL); // dy:S (2,3,2) 搅拌电机
        cells[88] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,3,2)
        cells[89] = cell("unit_operations:v5k_tank", 2, MachineRole.SHELL); // lq:S (4,3,2) 立式储罐
        cells[90] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,3,3)
        cells[91] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,3,3)
        cells[92] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,3,3)
        cells[93] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,3,3)
        cells[94] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,3,3)
        cells[95] = cell("unit_operations:v5k_foldroof_steel", 2, MachineRole.SHELL); // dg:steel:S (0,3,4)
        cells[96] = cell("unit_operations:v5k_foldroof_steel", 2, MachineRole.SHELL); // dg:steel:S (1,3,4)
        cells[97] = cell("unit_operations:v5k_foldroof_steel", 2, MachineRole.SHELL); // dg:steel:S (2,3,4)
        cells[98] = cell("unit_operations:v5k_foldroof_steel", 2, MachineRole.SHELL); // dg:steel:S (3,3,4)
        cells[99] = cell("unit_operations:v5k_foldroof_steel", 2, MachineRole.SHELL); // dg:steel:S (4,3,4)

        return new MachineSpec("fermenter", 5, 4, 5, 2, 0, 4, 2, cells);
    }

    /** 一格：单一完整 id + authored 朝向 + 角色（不忽略）。 */
    private static MachineCell cell(String fullId, int facing, MachineRole role) {
        return new MachineCell(new String[] {fullId}, facing, role, false);
    }
}

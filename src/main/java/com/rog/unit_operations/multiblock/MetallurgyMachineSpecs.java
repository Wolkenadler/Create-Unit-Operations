/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.multiblock;

import java.util.List;

/**
 * <b>冶金缺失机器四台 + 压滤一台布局（新一系 v5：焙烧回转窑 / 真空电弧炉 / 真空烧结炉
 * / 选矿浸出槽 / 板框压滤机）</b> —— 纯类，零 MC import。
 *
 * <p>🔴 本文件由 {@code 工具/gen_v5_machine_specs.py} 从
 * {@code 预览/新一系-冶金-20261228/_work/<mid>/machine.json}（5 台）与
 * {@code 预览/新一系-压滤-20261228/_work/<mid>/machine.json}（filter_press 1 台）
 * （{@code _shared/kit.py} + 各机 {@code parts.py}）逐格生成，<b>不要手改</b>。成型判定
 * （{@link MachineSpec#validate}）、端口反查（{@code MachinePortPlacement}）、
 * 蓝图（{@code schematics/*蓝图.nbt}）吃同一份表。
 * <p>🔸 2026-12-31 金属链优化（方案 §3.3）：<b>熔铸炉 {@code melting_furnace} 整机删除</b> ——
 * 本文件的 {@code MELTING_FURNACE_ID} / {@code build_melting_furnace()} / {@code ALL} 项已手工移除
 * （{@code ALL} 6 → 5；{@code MachineSpecs.ALL} 49 → 48）。其余 5 台布局不变；
 * 旧生成器若重跑会带回熔铸炉，届时需同步删掉对应条目。
 *
 * <h2>布局口径（authored：x 西→东 / y 下→上 / z 北→南；正面朝南 = 2）</h2>
 * <ul>
 *   <li><b>roasting_kiln</b>（焙烧回转窑）8×4×3：非空气 38 / 空气 58；
 *       控制器 = {@code machine_console_roasting_kiln} @ (4,0,2) 朝南；
 *       FE @ (7,0,0) 朝东 · STRESS @ (4,0,0) 朝北 · FLUID_IN @ (0,0,0) 朝西 · IN @ (0,0,2) 朝南 · OUT @ (7,0,2) 朝南。</li>
 *   <li><b>vacuum_arc_furnace</b>（真空电弧炉）5×5×4：非空气 48 / 空气 52；
 *       控制器 = {@code machine_console_vacuum_arc_furnace} @ (2,0,3) 朝南；
 *       FE @ (4,0,1) 朝东 · STRESS @ (2,0,0) 朝北 · GAS @ (0,0,1) 朝西 · IN @ (0,0,3) 朝南 · OUT @ (4,0,3) 朝南。</li>
 *   <li><b>sintering_furnace</b>（真空烧结炉）7×3×4：非空气 46 / 空气 38；
 *       控制器 = {@code machine_console_sintering_furnace} @ (3,0,3) 朝南；
 *       FE @ (6,0,0) 朝东 · STRESS @ (0,0,1) 朝西 · GAS @ (2,0,0) 朝北 · IN @ (0,0,3) 朝南 · OUT @ (6,0,3) 朝南。</li>
 *   <li><b>leaching_vat</b>（选矿浸出槽）8×3×3：非空气 35 / 空气 37；
 *       控制器 = {@code machine_console_leaching_vat} @ (3,0,2) 朝南；
 *       FE @ (5,0,0) 朝北 · STRESS @ (0,0,0) 朝西 · FLUID_IN @ (7,0,1) 朝东 · IN @ (0,0,2) 朝南 · OUT @ (6,0,2) 朝南。</li>
 *   <li><b>filter_press</b>（板框压滤机）3×2×3：非空气 14 / 空气 4；
 *       控制器 = {@code machine_console_filter_press} @ (1,0,2) 朝南；
 *       FE @ (2,0,1) 朝东 · STRESS @ (0,1,0) 朝西 · FLUID_IN @ (0,0,1) 朝西 · FLUID_OUT @ (1,0,0) 朝北 · IN @ (0,0,2) 朝西 · OUT @ (2,0,2) 朝东。</li>
 * </ul>
 * <p>非空气格除标准端口 + 中控台外全部是 {@code v5k_*} 通用机件与 {@code v5s_*} 专属件；
 * 物品进 / 中控台 / 物品出同排落在 y=0 前沿朝南。
 */
public final class MetallurgyMachineSpecs {

    private MetallurgyMachineSpecs() {
    }

    /** 焙烧回转窑机器 id。 */
    public static final String ROASTING_KILN_ID = "roasting_kiln";
    /** 真空电弧炉机器 id。 */
    public static final String VACUUM_ARC_FURNACE_ID = "vacuum_arc_furnace";
    /** 真空烧结炉机器 id。 */
    public static final String SINTERING_FURNACE_ID = "sintering_furnace";
    /** 选矿浸出槽机器 id。 */
    public static final String LEACHING_VAT_ID = "leaching_vat";
    /** 板框压滤机机器 id。 */
    public static final String FILTER_PRESS_ID = "filter_press";

    /** 五台冶金 / 压滤机器（顺序：焙烧回转窑 → 真空电弧炉 → 真空烧结炉 → 选矿浸出槽 → 板框压滤机；
     * MachineSpecs 静态块逐个注册）。 */
    public static final List<MachineSpec> ALL = List.of(
            build_roasting_kiln(),
            build_vacuum_arc_furnace(),
            build_sintering_furnace(),
            build_leaching_vat(),
            build_filter_press());

    private static MachineSpec build_roasting_kiln() {
        MachineCell[] cells = new MachineCell[96];
        cells[0] = cell("unit_operations:machine_fluid_port", 3, MachineRole.FLUID_IN); // FLUID_IN:W (0,0,0)
        cells[1] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (1,0,0)
        cells[2] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (2,0,0)
        cells[3] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (3,0,0)
        cells[4] = cell("unit_operations:machine_stress_port", 0, MachineRole.STRESS); // STRESS:N (4,0,0)
        cells[5] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (5,0,0)
        cells[6] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (6,0,0)
        cells[7] = cell("unit_operations:machine_fe_port", 1, MachineRole.FE); // FE:E (7,0,0)
        cells[8] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (0,0,1)
        cells[9] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (1,0,1)
        cells[10] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (2,0,1)
        cells[11] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (3,0,1)
        cells[12] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (4,0,1)
        cells[13] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (5,0,1)
        cells[14] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (6,0,1)
        cells[15] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (7,0,1)
        cells[16] = cell("unit_operations:item_input_port", 2, MachineRole.ITEM_IN); // IN:S (0,0,2)
        cells[17] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (1,0,2)
        cells[18] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (2,0,2)
        cells[19] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (3,0,2)
        cells[20] = cell("unit_operations:machine_console_roasting_kiln", 2, MachineRole.CONTROLLER); // K:S (4,0,2)
        cells[21] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (5,0,2)
        cells[22] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz (6,0,2)
        cells[23] = cell("unit_operations:item_output_port", 2, MachineRole.ITEM_OUT); // OUT:S (7,0,2)
        cells[24] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,1,0)
        cells[25] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,1,0)
        cells[26] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,1,0)
        cells[27] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,1,0)
        cells[28] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,1,0)
        cells[29] = cell("minecraft:air", -1, MachineRole.AIR); // . (5,1,0)
        cells[30] = cell("minecraft:air", -1, MachineRole.AIR); // . (6,1,0)
        cells[31] = cell("minecraft:air", -1, MachineRole.AIR); // . (7,1,0)
        cells[32] = cell("unit_operations:v5k_deck_graphite", 0, MachineRole.SHELL); // dz:graphite (0,1,1)
        cells[33] = cell("unit_operations:v5k_column", 0, MachineRole.SHELL); // kj:steel (1,1,1)
        cells[34] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,1,1)
        cells[35] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,1,1)
        cells[36] = cell("unit_operations:v5k_motor", 2, MachineRole.SHELL); // dy:S (4,1,1)
        cells[37] = cell("minecraft:air", -1, MachineRole.AIR); // . (5,1,1)
        cells[38] = cell("unit_operations:v5k_column", 0, MachineRole.SHELL); // kj:steel (6,1,1)
        cells[39] = cell("unit_operations:v5k_deck_graphite", 0, MachineRole.SHELL); // dz:graphite (7,1,1)
        cells[40] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,1,2)
        cells[41] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,1,2)
        cells[42] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,1,2)
        cells[43] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,1,2)
        cells[44] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,1,2)
        cells[45] = cell("minecraft:air", -1, MachineRole.AIR); // . (5,1,2)
        cells[46] = cell("minecraft:air", -1, MachineRole.AIR); // . (6,1,2)
        cells[47] = cell("minecraft:air", -1, MachineRole.AIR); // . (7,1,2)
        cells[48] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,2,0)
        cells[49] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,2,0)
        cells[50] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,2,0)
        cells[51] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,2,0)
        cells[52] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,2,0)
        cells[53] = cell("minecraft:air", -1, MachineRole.AIR); // . (5,2,0)
        cells[54] = cell("minecraft:air", -1, MachineRole.AIR); // . (6,2,0)
        cells[55] = cell("minecraft:air", -1, MachineRole.AIR); // . (7,2,0)
        cells[56] = cell("unit_operations:v5s_feed_hood", 0, MachineRole.SHELL); // kf (0,2,1)
        cells[57] = cell("unit_operations:v5s_riding_ring", 0, MachineRole.SHELL); // kr (1,2,1)
        cells[58] = cell("unit_operations:v5s_kiln_shell", 0, MachineRole.SHELL); // kb (2,2,1)
        cells[59] = cell("unit_operations:v5s_kiln_shell", 0, MachineRole.SHELL); // kb (3,2,1)
        cells[60] = cell("unit_operations:v5s_kiln_shell", 0, MachineRole.SHELL); // kb (4,2,1)
        cells[61] = cell("unit_operations:v5s_kiln_shell", 0, MachineRole.SHELL); // kb (5,2,1)
        cells[62] = cell("unit_operations:v5s_riding_ring", 0, MachineRole.SHELL); // kr (6,2,1)
        cells[63] = cell("unit_operations:v5s_burner_hood", 0, MachineRole.SHELL); // kh (7,2,1)
        cells[64] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,2,2)
        cells[65] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,2,2)
        cells[66] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,2,2)
        cells[67] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,2,2)
        cells[68] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,2,2)
        cells[69] = cell("minecraft:air", -1, MachineRole.AIR); // . (5,2,2)
        cells[70] = cell("minecraft:air", -1, MachineRole.AIR); // . (6,2,2)
        cells[71] = cell("minecraft:air", -1, MachineRole.AIR); // . (7,2,2)
        cells[72] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,3,0)
        cells[73] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,3,0)
        cells[74] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,3,0)
        cells[75] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,3,0)
        cells[76] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,3,0)
        cells[77] = cell("minecraft:air", -1, MachineRole.AIR); // . (5,3,0)
        cells[78] = cell("minecraft:air", -1, MachineRole.AIR); // . (6,3,0)
        cells[79] = cell("minecraft:air", -1, MachineRole.AIR); // . (7,3,0)
        cells[80] = cell("unit_operations:v5k_hopper", 0, MachineRole.SHELL); // ld (0,3,1)
        cells[81] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,3,1)
        cells[82] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,3,1)
        cells[83] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,3,1)
        cells[84] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,3,1)
        cells[85] = cell("minecraft:air", -1, MachineRole.AIR); // . (5,3,1)
        cells[86] = cell("minecraft:air", -1, MachineRole.AIR); // . (6,3,1)
        cells[87] = cell("minecraft:air", -1, MachineRole.AIR); // . (7,3,1)
        cells[88] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,3,2)
        cells[89] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,3,2)
        cells[90] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,3,2)
        cells[91] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,3,2)
        cells[92] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,3,2)
        cells[93] = cell("minecraft:air", -1, MachineRole.AIR); // . (5,3,2)
        cells[94] = cell("minecraft:air", -1, MachineRole.AIR); // . (6,3,2)
        cells[95] = cell("minecraft:air", -1, MachineRole.AIR); // . (7,3,2)
        return new MachineSpec("roasting_kiln", 8, 4, 3, 4, 0, 2, 2, cells);
    }

    private static MachineSpec build_vacuum_arc_furnace() {
        MachineCell[] cells = new MachineCell[100];
        cells[0] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (0,0,0)
        cells[1] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (1,0,0)
        cells[2] = cell("unit_operations:machine_stress_port", 0, MachineRole.STRESS); // STRESS:N (2,0,0)
        cells[3] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (3,0,0)
        cells[4] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (4,0,0)
        cells[5] = cell("unit_operations:machine_gas_port", 3, MachineRole.GAS); // GAS:W (0,0,1)
        cells[6] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (1,0,1)
        cells[7] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (2,0,1)
        cells[8] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (3,0,1)
        cells[9] = cell("unit_operations:machine_fe_port", 1, MachineRole.FE); // FE:E (4,0,1)
        cells[10] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (0,0,2)
        cells[11] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (1,0,2)
        cells[12] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (2,0,2)
        cells[13] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (3,0,2)
        cells[14] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (4,0,2)
        cells[15] = cell("unit_operations:item_input_port", 2, MachineRole.ITEM_IN); // IN:S (0,0,3)
        cells[16] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (1,0,3)
        cells[17] = cell("unit_operations:machine_console_vacuum_arc_furnace", 2, MachineRole.CONTROLLER); // K:S (2,0,3)
        cells[18] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (3,0,3)
        cells[19] = cell("unit_operations:item_output_port", 2, MachineRole.ITEM_OUT); // OUT:S (4,0,3)
        cells[20] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,1,0)
        cells[21] = cell("unit_operations:v5s_cu_crucible", 0, MachineRole.SHELL); // cc (1,1,0)
        cells[22] = cell("unit_operations:v5s_cu_crucible", 0, MachineRole.SHELL); // cc (2,1,0)
        cells[23] = cell("unit_operations:v5s_cu_crucible", 0, MachineRole.SHELL); // cc (3,1,0)
        cells[24] = cell("unit_operations:v5k_pump", 2, MachineRole.SHELL); // bp:S (4,1,0)
        cells[25] = cell("unit_operations:v5k_tank", 0, MachineRole.SHELL); // lq (0,1,1)
        cells[26] = cell("unit_operations:v5s_cu_crucible", 0, MachineRole.SHELL); // cc (1,1,1)
        cells[27] = cell("unit_operations:v5s_cu_crucible", 0, MachineRole.SHELL); // cc (2,1,1)
        cells[28] = cell("unit_operations:v5s_cu_crucible", 0, MachineRole.SHELL); // cc (3,1,1)
        cells[29] = cell("unit_operations:v5k_busbar", 2, MachineRole.SHELL); // mp:S (4,1,1)
        cells[30] = cell("unit_operations:v5k_tank", 0, MachineRole.SHELL); // yb:adj-tank (0,1,2) 原 v5k_gauge → 同墙相邻 v5k_tank（2026-12-31 去仪表装饰）
        cells[31] = cell("unit_operations:v5s_cu_crucible", 0, MachineRole.SHELL); // cc (1,1,2)
        cells[32] = cell("unit_operations:v5s_cu_crucible", 0, MachineRole.SHELL); // cc (2,1,2)
        cells[33] = cell("unit_operations:v5s_cu_crucible", 0, MachineRole.SHELL); // cc (3,1,2)
        cells[34] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,1,2)
        cells[35] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,1,3)
        cells[36] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,1,3)
        cells[37] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,1,3)
        cells[38] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,1,3)
        cells[39] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,1,3)
        cells[40] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,2,0)
        cells[41] = cell("unit_operations:v5s_vac_shell", 0, MachineRole.SHELL); // vc (1,2,0)
        cells[42] = cell("unit_operations:v5s_vac_shell", 0, MachineRole.SHELL); // vc (2,2,0)
        cells[43] = cell("unit_operations:v5s_vac_shell", 0, MachineRole.SHELL); // vc (3,2,0)
        cells[44] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,2,0)
        cells[45] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,2,1)
        cells[46] = cell("unit_operations:v5s_vac_shell", 0, MachineRole.SHELL); // vc (1,2,1)
        cells[47] = cell("unit_operations:v5s_vac_shell", 0, MachineRole.SHELL); // vc (2,2,1)
        cells[48] = cell("unit_operations:v5s_vac_shell", 0, MachineRole.SHELL); // vc (3,2,1)
        cells[49] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,2,1)
        cells[50] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,2,2)
        cells[51] = cell("unit_operations:v5s_vac_shell", 0, MachineRole.SHELL); // vc (1,2,2)
        cells[52] = cell("unit_operations:v5s_arc_viewport", 0, MachineRole.SHELL); // vw (2,2,2)
        cells[53] = cell("unit_operations:v5s_vac_shell", 0, MachineRole.SHELL); // vc (3,2,2)
        cells[54] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,2,2)
        cells[55] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,2,3)
        cells[56] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,2,3)
        cells[57] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,2,3)
        cells[58] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,2,3)
        cells[59] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,2,3)
        cells[60] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,3,0)
        cells[61] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,3,0)
        cells[62] = cell("unit_operations:v5s_vac_shell", 0, MachineRole.SHELL); // vc (2,3,0)
        cells[63] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,3,0)
        cells[64] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,3,0)
        cells[65] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,3,1)
        cells[66] = cell("unit_operations:v5s_vac_shell", 0, MachineRole.SHELL); // vc (1,3,1)
        cells[67] = cell("unit_operations:v5s_vac_shell", 0, MachineRole.SHELL); // vc (2,3,1)
        cells[68] = cell("unit_operations:v5s_vac_shell", 0, MachineRole.SHELL); // vc (3,3,1)
        cells[69] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,3,1)
        cells[70] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,3,2)
        cells[71] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,3,2)
        cells[72] = cell("unit_operations:v5s_vac_shell", 0, MachineRole.SHELL); // vc (2,3,2)
        cells[73] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,3,2)
        cells[74] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,3,2)
        cells[75] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,3,3)
        cells[76] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,3,3)
        cells[77] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,3,3)
        cells[78] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,3,3)
        cells[79] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,3,3)
        cells[80] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,4,0)
        cells[81] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,4,0)
        cells[82] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,4,0)
        cells[83] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,4,0)
        cells[84] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,4,0)
        cells[85] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,4,1)
        cells[86] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,4,1)
        cells[87] = cell("unit_operations:v5s_electrode_head", 0, MachineRole.SHELL); // eh (2,4,1)
        cells[88] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,4,1)
        cells[89] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,4,1)
        cells[90] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,4,2)
        cells[91] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,4,2)
        cells[92] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,4,2)
        cells[93] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,4,2)
        cells[94] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,4,2)
        cells[95] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,4,3)
        cells[96] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,4,3)
        cells[97] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,4,3)
        cells[98] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,4,3)
        cells[99] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,4,3)
        return new MachineSpec("vacuum_arc_furnace", 5, 5, 4, 2, 0, 3, 2, cells);
    }

    private static MachineSpec build_sintering_furnace() {
        MachineCell[] cells = new MachineCell[84];
        cells[0] = cell("unit_operations:v5k_deck_brick", 0, MachineRole.SHELL); // dz:brick (0,0,0)
        cells[1] = cell("unit_operations:v5k_deck_brick", 0, MachineRole.SHELL); // dz:brick (1,0,0)
        cells[2] = cell("unit_operations:machine_gas_port", 0, MachineRole.GAS); // GAS:N (2,0,0)
        cells[3] = cell("unit_operations:v5k_deck_brick", 0, MachineRole.SHELL); // dz:brick (3,0,0)
        cells[4] = cell("unit_operations:v5k_deck_brick", 0, MachineRole.SHELL); // dz:brick (4,0,0)
        cells[5] = cell("unit_operations:v5k_deck_brick", 0, MachineRole.SHELL); // dz:brick (5,0,0)
        cells[6] = cell("unit_operations:machine_fe_port", 1, MachineRole.FE); // FE:E (6,0,0)
        cells[7] = cell("unit_operations:machine_stress_port", 3, MachineRole.STRESS); // STRESS:W (0,0,1)
        cells[8] = cell("unit_operations:v5k_deck_brick", 0, MachineRole.SHELL); // dz:brick (1,0,1)
        cells[9] = cell("unit_operations:v5k_deck_brick", 0, MachineRole.SHELL); // dz:brick (2,0,1)
        cells[10] = cell("unit_operations:v5k_deck_brick", 0, MachineRole.SHELL); // dz:brick (3,0,1)
        cells[11] = cell("unit_operations:v5k_deck_brick", 0, MachineRole.SHELL); // dz:brick (4,0,1)
        cells[12] = cell("unit_operations:v5k_deck_brick", 0, MachineRole.SHELL); // dz:brick (5,0,1)
        cells[13] = cell("unit_operations:v5k_deck_brick", 0, MachineRole.SHELL); // dz:brick (6,0,1)
        cells[14] = cell("unit_operations:v5k_deck_brick", 0, MachineRole.SHELL); // dz:brick (0,0,2)
        cells[15] = cell("unit_operations:v5k_deck_brick", 0, MachineRole.SHELL); // dz:brick (1,0,2)
        cells[16] = cell("unit_operations:v5k_deck_brick", 0, MachineRole.SHELL); // dz:brick (2,0,2)
        cells[17] = cell("unit_operations:v5k_deck_brick", 0, MachineRole.SHELL); // dz:brick (3,0,2)
        cells[18] = cell("unit_operations:v5k_deck_brick", 0, MachineRole.SHELL); // dz:brick (4,0,2)
        cells[19] = cell("unit_operations:v5k_deck_brick", 0, MachineRole.SHELL); // dz:brick (5,0,2)
        cells[20] = cell("unit_operations:v5k_deck_brick", 0, MachineRole.SHELL); // dz:brick (6,0,2)
        cells[21] = cell("unit_operations:item_input_port", 2, MachineRole.ITEM_IN); // IN:S (0,0,3)
        cells[22] = cell("unit_operations:v5k_deck_brick", 0, MachineRole.SHELL); // dz:brick (1,0,3)
        cells[23] = cell("unit_operations:v5k_deck_brick", 0, MachineRole.SHELL); // dz:brick (2,0,3)
        cells[24] = cell("unit_operations:machine_console_sintering_furnace", 2, MachineRole.CONTROLLER); // K:S (3,0,3)
        cells[25] = cell("unit_operations:v5k_deck_brick", 0, MachineRole.SHELL); // dz:brick (4,0,3)
        cells[26] = cell("unit_operations:v5k_deck_brick", 0, MachineRole.SHELL); // dz:brick (5,0,3)
        cells[27] = cell("unit_operations:item_output_port", 2, MachineRole.ITEM_OUT); // OUT:S (6,0,3)
        cells[28] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,1,0)
        cells[29] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,1,0)
        // 2026-12-31 task-163：原 v5k_valve 朝东=轴向 z，南端接 v5s_sf_shell(2,1,1)、北端越界悬空 → 换成同材质壳 v5s_sf_shell
        // （同层相邻墙已有 sf_shell；燃气口上方成壳罩，非空气格数不变）。
        cells[30] = cell("unit_operations:v5s_sf_shell", 0, MachineRole.SHELL); // sh (2,1,0) 原 zf:E 悬空 → 壳
        cells[31] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,1,0)
        cells[32] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,1,0)
        cells[33] = cell("minecraft:air", -1, MachineRole.AIR); // . (5,1,0)
        cells[34] = cell("minecraft:air", -1, MachineRole.AIR); // . (6,1,0)
        cells[35] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,1,1)
        cells[36] = cell("unit_operations:v5s_sf_shell", 0, MachineRole.SHELL); // sh (1,1,1)
        cells[37] = cell("unit_operations:v5s_sf_shell", 0, MachineRole.SHELL); // sh (2,1,1)
        cells[38] = cell("unit_operations:v5s_sf_shell", 0, MachineRole.SHELL); // sh (3,1,1)
        cells[39] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,1,1)
        cells[40] = cell("minecraft:air", -1, MachineRole.AIR); // . (5,1,1)
        cells[41] = cell("minecraft:air", -1, MachineRole.AIR); // . (6,1,1)
        cells[42] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,1,2)
        cells[43] = cell("unit_operations:v5s_sf_shell", 0, MachineRole.SHELL); // sh (1,1,2)
        cells[44] = cell("unit_operations:v5s_sf_door", 2, MachineRole.SHELL); // dr:S (2,1,2)
        cells[45] = cell("unit_operations:v5s_sf_shell", 0, MachineRole.SHELL); // sh (3,1,2)
        // 2026-12-31 task-163：原 v5k_pipe 朝南=轴向 x，东端接 v5k_pump(5,1,2)、西端顶进 v5s_sf_shell(3,1,2) → 换成同材质壳 v5s_sf_shell
        // （与炉壁相连成壳，消除插壳）。
        cells[46] = cell("unit_operations:v5s_sf_shell", 0, MachineRole.SHELL); // sh (4,1,2) 原 rg:S 插 v5s_sf_shell → 壳
        cells[47] = cell("unit_operations:v5k_pump", 2, MachineRole.SHELL); // bp:S (5,1,2)
        cells[48] = cell("unit_operations:v5k_tank", 0, MachineRole.SHELL); // lq (6,1,2)
        cells[49] = cell("unit_operations:v5s_sf_tray", 0, MachineRole.SHELL); // tr (0,1,3)
        cells[50] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,1,3)
        cells[51] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,1,3)
        cells[52] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,1,3)
        cells[53] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,1,3)
        cells[54] = cell("unit_operations:v5s_sf_shell", 0, MachineRole.SHELL); // yb:sf-shell (5,1,3) 原 v5k_gauge → 同层最常见壳 v5s_sf_shell（2026-12-31 去仪表装饰）
        cells[55] = cell("minecraft:air", -1, MachineRole.AIR); // . (6,1,3)
        cells[56] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,2,0)
        cells[57] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,2,0)
        cells[58] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,2,0)
        cells[59] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,2,0)
        cells[60] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,2,0)
        cells[61] = cell("minecraft:air", -1, MachineRole.AIR); // . (5,2,0)
        cells[62] = cell("minecraft:air", -1, MachineRole.AIR); // . (6,2,0)
        cells[63] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,2,1)
        cells[64] = cell("unit_operations:v5s_sf_shell", 0, MachineRole.SHELL); // sh (1,2,1)
        cells[65] = cell("unit_operations:v5s_sf_shell", 0, MachineRole.SHELL); // sh (2,2,1)
        cells[66] = cell("unit_operations:v5s_sf_shell", 0, MachineRole.SHELL); // sh (3,2,1)
        cells[67] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,2,1)
        cells[68] = cell("minecraft:air", -1, MachineRole.AIR); // . (5,2,1)
        cells[69] = cell("minecraft:air", -1, MachineRole.AIR); // . (6,2,1)
        cells[70] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,2,2)
        cells[71] = cell("unit_operations:v5s_sf_shell", 0, MachineRole.SHELL); // sh (1,2,2)
        cells[72] = cell("unit_operations:v5s_sf_chamber", 0, MachineRole.SHELL); // ch (2,2,2)
        cells[73] = cell("unit_operations:v5s_sf_shell", 0, MachineRole.SHELL); // sh (3,2,2)
        cells[74] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,2,2)
        cells[75] = cell("minecraft:air", -1, MachineRole.AIR); // . (5,2,2)
        cells[76] = cell("minecraft:air", -1, MachineRole.AIR); // . (6,2,2)
        cells[77] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,2,3)
        cells[78] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,2,3)
        cells[79] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,2,3)
        cells[80] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,2,3)
        cells[81] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,2,3)
        cells[82] = cell("minecraft:air", -1, MachineRole.AIR); // . (5,2,3)
        cells[83] = cell("minecraft:air", -1, MachineRole.AIR); // . (6,2,3)
        return new MachineSpec("sintering_furnace", 7, 3, 4, 3, 0, 3, 2, cells);
    }

    private static MachineSpec build_leaching_vat() {
        MachineCell[] cells = new MachineCell[72];
        cells[0] = cell("unit_operations:machine_stress_port", 3, MachineRole.STRESS); // STRESS:W (0,0,0)
        cells[1] = cell("unit_operations:v5k_deck_olive", 0, MachineRole.SHELL); // dz:olive (1,0,0)
        cells[2] = cell("unit_operations:v5k_deck_olive", 0, MachineRole.SHELL); // dz:olive (2,0,0)
        cells[3] = cell("unit_operations:v5k_deck_olive", 0, MachineRole.SHELL); // dz:olive (3,0,0)
        cells[4] = cell("unit_operations:v5k_deck_olive", 0, MachineRole.SHELL); // dz:olive (4,0,0)
        cells[5] = cell("unit_operations:machine_fe_port", 0, MachineRole.FE); // FE:N (5,0,0)
        cells[6] = cell("unit_operations:v5k_deck_olive", 0, MachineRole.SHELL); // dz:olive (6,0,0)
        cells[7] = cell("unit_operations:v5k_deck_olive", 0, MachineRole.SHELL); // dz:olive (7,0,0)
        cells[8] = cell("unit_operations:v5k_deck_olive", 0, MachineRole.SHELL); // dz:olive (0,0,1)
        cells[9] = cell("unit_operations:v5k_deck_olive", 0, MachineRole.SHELL); // dz:olive (1,0,1)
        cells[10] = cell("unit_operations:v5k_deck_olive", 0, MachineRole.SHELL); // dz:olive (2,0,1)
        cells[11] = cell("unit_operations:v5k_deck_olive", 0, MachineRole.SHELL); // dz:olive (3,0,1)
        cells[12] = cell("unit_operations:v5k_deck_olive", 0, MachineRole.SHELL); // dz:olive (4,0,1)
        cells[13] = cell("unit_operations:v5k_deck_olive", 0, MachineRole.SHELL); // dz:olive (5,0,1)
        cells[14] = cell("unit_operations:v5k_deck_olive", 0, MachineRole.SHELL); // dz:olive (6,0,1)
        cells[15] = cell("unit_operations:machine_fluid_port", 1, MachineRole.FLUID_IN); // FLUID_IN:E (7,0,1)
        cells[16] = cell("unit_operations:item_input_port", 2, MachineRole.ITEM_IN); // IN:S (0,0,2)
        cells[17] = cell("unit_operations:v5k_deck_olive", 0, MachineRole.SHELL); // dz:olive (1,0,2)
        cells[18] = cell("unit_operations:v5k_deck_olive", 0, MachineRole.SHELL); // dz:olive (2,0,2)
        cells[19] = cell("unit_operations:machine_console_leaching_vat", 2, MachineRole.CONTROLLER); // K:S (3,0,2)
        cells[20] = cell("unit_operations:v5k_deck_olive", 0, MachineRole.SHELL); // dz:olive (4,0,2)
        cells[21] = cell("unit_operations:v5k_deck_olive", 0, MachineRole.SHELL); // dz:olive (5,0,2)
        cells[22] = cell("unit_operations:item_output_port", 2, MachineRole.ITEM_OUT); // OUT:S (6,0,2)
        cells[23] = cell("unit_operations:v5k_deck_olive", 0, MachineRole.SHELL); // dz:olive (7,0,2)
        cells[24] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,1,0)
        cells[25] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,1,0)
        cells[26] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,1,0)
        cells[27] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,1,0)
        cells[28] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,1,0)
        cells[29] = cell("minecraft:air", -1, MachineRole.AIR); // . (5,1,0)
        cells[30] = cell("minecraft:air", -1, MachineRole.AIR); // . (6,1,0)
        cells[31] = cell("minecraft:air", -1, MachineRole.AIR); // . (7,1,0)
        cells[32] = cell("unit_operations:v5s_lv_feeder", 0, MachineRole.SHELL); // rf (0,1,1)
        cells[33] = cell("unit_operations:v5k_vat", 0, MachineRole.SHELL); // rk (1,1,1)
        cells[34] = cell("unit_operations:v5k_vat", 0, MachineRole.SHELL); // rk (2,1,1)
        cells[35] = cell("unit_operations:v5s_lv_agit", 0, MachineRole.SHELL); // st (3,1,1)
        cells[36] = cell("unit_operations:v5k_vat", 0, MachineRole.SHELL); // rk (4,1,1)
        cells[37] = cell("unit_operations:v5s_lv_weir", 0, MachineRole.SHELL); // ov (5,1,1)
        cells[38] = cell("unit_operations:v5k_roller", 2, MachineRole.SHELL); // gl:S (6,1,1)
        // 2026-12-31 task-163：原 v5k_valve 朝东=轴向 z，南端接 v5k_deck_olive(7,1,2)、北端越界悬空 → 换成同材质壳 v5k_deck_olive
        // （与南邻同材质、同层最近 SHELL；非空气格数不变）。
        cells[39] = cell("unit_operations:v5k_deck_olive", 0, MachineRole.SHELL); // dz:olive (7,1,1) 原 zf:E 悬空 → 壳
        cells[40] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,1,2)
        cells[41] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,1,2)
        cells[42] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,1,2)
        cells[43] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,1,2)
        cells[44] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,1,2)
        cells[45] = cell("minecraft:air", -1, MachineRole.AIR); // . (5,1,2)
        cells[46] = cell("minecraft:air", -1, MachineRole.AIR); // . (6,1,2)
        cells[47] = cell("unit_operations:v5k_deck_olive", 0, MachineRole.SHELL); // dz:olive (7,1,2)
        cells[48] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,2,0)
        cells[49] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,2,0)
        cells[50] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,2,0)
        cells[51] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,2,0)
        cells[52] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,2,0)
        cells[53] = cell("minecraft:air", -1, MachineRole.AIR); // . (5,2,0)
        cells[54] = cell("minecraft:air", -1, MachineRole.AIR); // . (6,2,0)
        cells[55] = cell("minecraft:air", -1, MachineRole.AIR); // . (7,2,0)
        cells[56] = cell("unit_operations:v5k_hopper", 0, MachineRole.SHELL); // ld (0,2,1)
        cells[57] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,2,1)
        cells[58] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,2,1)
        cells[59] = cell("unit_operations:v5k_motor", 2, MachineRole.SHELL); // dy:S (3,2,1)
        cells[60] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,2,1)
        cells[61] = cell("minecraft:air", -1, MachineRole.AIR); // . (5,2,1)
        cells[62] = cell("minecraft:air", -1, MachineRole.AIR); // . (6,2,1)
        cells[63] = cell("minecraft:air", -1, MachineRole.AIR); // . (7,2,1)
        cells[64] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,2,2)
        cells[65] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,2,2)
        cells[66] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,2,2)
        cells[67] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,2,2)
        cells[68] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,2,2)
        cells[69] = cell("minecraft:air", -1, MachineRole.AIR); // . (5,2,2)
        cells[70] = cell("minecraft:air", -1, MachineRole.AIR); // . (6,2,2)
        cells[71] = cell("minecraft:air", -1, MachineRole.AIR); // . (7,2,2)
        return new MachineSpec("leaching_vat", 8, 3, 3, 3, 0, 2, 2, cells);
    }

    private static MachineSpec build_filter_press() {
        MachineCell[] cells = new MachineCell[18];
        cells[0] = cell("unit_operations:v5k_deck_porcelain", 0, MachineRole.SHELL); // dz:porcelain (0,0,0)
        cells[1] = cell("unit_operations:machine_fluid_port", 0, MachineRole.FLUID_OUT); // FLUID_OUT:N (1,0,0)
        cells[2] = cell("unit_operations:v5k_deck_porcelain", 0, MachineRole.SHELL); // dz:porcelain (2,0,0)
        cells[3] = cell("unit_operations:machine_fluid_port", 3, MachineRole.FLUID_IN); // FLUID_IN:W (0,0,1)
        cells[4] = cell("unit_operations:v5k_deck_porcelain", 0, MachineRole.SHELL); // dz:porcelain (1,0,1)
        cells[5] = cell("unit_operations:machine_fe_port", 1, MachineRole.FE); // FE:E (2,0,1)
        cells[6] = cell("unit_operations:item_input_port", 3, MachineRole.ITEM_IN); // IN:W (0,0,2)
        cells[7] = cell("unit_operations:machine_console_filter_press", 2, MachineRole.CONTROLLER); // K:S (1,0,2)
        cells[8] = cell("unit_operations:item_output_port", 1, MachineRole.ITEM_OUT); // OUT:E (2,0,2)
        cells[9] = cell("unit_operations:machine_stress_port", 3, MachineRole.STRESS); // STRESS:W (0,1,0)
        cells[10] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,1,0)
        cells[11] = cell("unit_operations:v5k_motor", 2, MachineRole.SHELL); // dy:S (2,1,0)
        cells[12] = cell("unit_operations:v5s_fp_head", 3, MachineRole.SHELL); // fh:W (0,1,1)
        cells[13] = cell("unit_operations:v5s_fp_pack", 3, MachineRole.SHELL); // pk:W (1,1,1)
        cells[14] = cell("unit_operations:v5s_fp_ram", 3, MachineRole.SHELL); // rm:W (2,1,1)
        cells[15] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,1,2)
        cells[16] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,1,2)
        cells[17] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,1,2)
        return new MachineSpec("filter_press", 3, 2, 3, 1, 0, 2, 2, cells);
    }

    /** 一格：单一完整 id + authored 朝向 + 角色（不忽略）。 */
    private static MachineCell cell(String fullId, int facing, MachineRole role) {
        return new MachineCell(new String[] {fullId}, facing, role, false);
    }
}

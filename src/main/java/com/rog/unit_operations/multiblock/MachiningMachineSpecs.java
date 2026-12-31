/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.multiblock;

import java.util.List;

/**
 * <b>机床 / 车床重置布局（新一系 v5：车床 lathe / 卧式铣床 machine_tool）</b> —— 纯类，零 MC import。
 *
 * <p>旧 3×2×2 放置铺满的 machine_tool / lathe 已退役（方块 id machine_tool / lathe /
 * machine_tool_part / lathe_part 一并删除）；本类给同一机器 id 的新 v5 布局：
 * 标准端口 + 中控台 machine_console_<mid> + v5k_* 通用件 + v5s_* 专属件。
 *
 * <p>🔴 本文件由 {@code 工具/gen_v5_machine_specs.py} 从
 * {@code 预览/新一系-机床车床-20261228/_work/<mid>/machine.json}（{@code _shared/kit.py}
 * + 各机 {@code parts.py}）逐格生成，<b>不要手改</b>。成型判定
 * （{@link MachineSpec#validate}）、端口反查（{@code MachinePortPlacement}）、
 * 蓝图（{@code schematics/*蓝图.nbt}）吃同一份表。
 *
 * <h2>布局口径（authored：x 西→东 / y 下→上 / z 北→南；正面朝南 = 2）</h2>
 * <ul>
 *   <li><b>lathe</b>（车床）7×3×3：非空气 45 / 空气 18；
 *       控制器 = {@code machine_console_lathe} @ (3,0,2) 朝南；
 *       FE @ (0,0,0) 朝西 · STRESS @ (6,0,0) 朝东 · FLUID_IN @ (3,0,0) 朝北 · IN @ (0,0,2) 朝南 · OUT @ (6,0,2) 朝南。</li>
 *   <li><b>machine_tool</b>（卧式铣床）5×4×4：非空气 34 / 空气 46；
 *       控制器 = {@code machine_console_machine_tool} @ (2,0,3) 朝南；
 *       FE @ (0,0,0) 朝西 · STRESS @ (4,0,0) 朝东 · FLUID_IN @ (2,0,0) 朝北 · IN @ (0,0,3) 朝南 · OUT @ (4,0,3) 朝南。</li>
 * </ul>
 * <p>非空气格除标准端口 + 中控台外全部是 {@code v5k_*} 通用机件与 {@code v5s_*} 专属件；
 * 物品进 / 中控台 / 物品出同排落在 y=0 前沿朝南。
 */
public final class MachiningMachineSpecs {

    private MachiningMachineSpecs() {
    }

    /** 车床机器 id。 */
    public static final String LATHE_ID = "lathe";
    /** 卧式铣床机器 id。 */
    public static final String MACHINE_TOOL_ID = "machine_tool";

    /** 两台机床 / 车床（顺序：车床 lathe → 卧式铣床 machine_tool；
     * MachineSpecs 静态块逐个注册）。 */
    public static final List<MachineSpec> ALL = List.of(
            build_lathe(),
            build_machine_tool());

    private static MachineSpec build_lathe() {
        MachineCell[] cells = new MachineCell[63];
        cells[0] = cell("unit_operations:machine_fe_port", 3, MachineRole.FE); // FE:W (0,0,0)
        cells[1] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (1,0,0)
        cells[2] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (2,0,0)
        cells[3] = cell("unit_operations:machine_fluid_port", 0, MachineRole.FLUID_IN); // FLUID_IN:N (3,0,0)
        cells[4] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (4,0,0)
        cells[5] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (5,0,0)
        cells[6] = cell("unit_operations:machine_stress_port", 1, MachineRole.STRESS); // STRESS:E (6,0,0)
        cells[7] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (0,0,1)
        cells[8] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (1,0,1)
        cells[9] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (2,0,1)
        cells[10] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (3,0,1)
        cells[11] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (4,0,1)
        cells[12] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (5,0,1)
        cells[13] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (6,0,1)
        cells[14] = cell("unit_operations:item_input_port", 2, MachineRole.ITEM_IN); // IN:S (0,0,2)
        cells[15] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (1,0,2)
        cells[16] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (2,0,2)
        cells[17] = cell("unit_operations:machine_console_lathe", 2, MachineRole.CONTROLLER); // K:S (3,0,2)
        cells[18] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (4,0,2)
        cells[19] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (5,0,2)
        cells[20] = cell("unit_operations:item_output_port", 2, MachineRole.ITEM_OUT); // OUT:S (6,0,2)
        cells[21] = cell("unit_operations:v5k_motor", 2, MachineRole.SHELL); // dy:S (0,1,0)
        cells[22] = cell("unit_operations:v5k_deck_graphite", 0, MachineRole.SHELL); // dz:graphite (1,1,0)
        cells[23] = cell("unit_operations:v5k_deck_graphite", 0, MachineRole.SHELL); // dz:graphite (2,1,0)
        cells[24] = cell("unit_operations:v5k_deck_graphite", 0, MachineRole.SHELL); // dz:graphite (3,1,0)
        cells[25] = cell("unit_operations:v5k_deck_graphite", 0, MachineRole.SHELL); // dz:graphite (4,1,0)
        cells[26] = cell("unit_operations:v5k_deck_graphite", 0, MachineRole.SHELL); // dz:graphite (5,1,0)
        cells[27] = cell("unit_operations:v5k_deck_graphite", 0, MachineRole.SHELL); // dz:graphite (6,1,0)
        cells[28] = cell("unit_operations:v5s_lathe_bed", 0, MachineRole.SHELL); // lb (0,1,1)
        cells[29] = cell("unit_operations:v5s_lathe_bed", 0, MachineRole.SHELL); // lb (1,1,1)
        cells[30] = cell("unit_operations:v5s_lathe_bed", 0, MachineRole.SHELL); // lb (2,1,1)
        cells[31] = cell("unit_operations:v5s_lathe_bed", 0, MachineRole.SHELL); // lb (3,1,1)
        cells[32] = cell("unit_operations:v5s_lathe_bed", 0, MachineRole.SHELL); // lb (4,1,1)
        cells[33] = cell("unit_operations:v5s_lathe_bed", 0, MachineRole.SHELL); // lb (5,1,1)
        cells[34] = cell("unit_operations:v5s_lathe_bed", 0, MachineRole.SHELL); // lb (6,1,1)
        cells[35] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,1,2)
        cells[36] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,1,2)
        cells[37] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,1,2)
        cells[38] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,1,2)
        cells[39] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,1,2)
        cells[40] = cell("minecraft:air", -1, MachineRole.AIR); // . (5,1,2)
        cells[41] = cell("minecraft:air", -1, MachineRole.AIR); // . (6,1,2)
        cells[42] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,2,0)
        cells[43] = cell("unit_operations:v5k_foldroof_graphite", 2, MachineRole.SHELL); // dg:graphite:S (1,2,0)
        cells[44] = cell("unit_operations:v5k_foldroof_graphite", 2, MachineRole.SHELL); // dg:graphite:S (2,2,0)
        cells[45] = cell("unit_operations:v5k_foldroof_graphite", 2, MachineRole.SHELL); // dg:graphite:S (3,2,0)
        cells[46] = cell("unit_operations:v5k_foldroof_graphite", 2, MachineRole.SHELL); // dg:graphite:S (4,2,0)
        cells[47] = cell("unit_operations:v5k_foldroof_graphite", 2, MachineRole.SHELL); // dg:graphite:S (5,2,0)
        cells[48] = cell("unit_operations:v5k_foldroof_graphite", 2, MachineRole.SHELL); // dg:graphite:S (6,2,0)
        cells[49] = cell("unit_operations:v5s_lathe_headstock", 0, MachineRole.SHELL); // lh (0,2,1)
        cells[50] = cell("unit_operations:v5s_lathe_chuck", 0, MachineRole.SHELL); // lc (1,2,1)
        cells[51] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,2,1)
        cells[52] = cell("unit_operations:v5s_lathe_carriage", 0, MachineRole.SHELL); // ls (3,2,1)
        cells[53] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,2,1)
        cells[54] = cell("unit_operations:v5s_lathe_tailstock", 0, MachineRole.SHELL); // lt (5,2,1)
        cells[55] = cell("minecraft:air", -1, MachineRole.AIR); // . (6,2,1)
        cells[56] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,2,2)
        cells[57] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,2,2)
        cells[58] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,2,2)
        cells[59] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,2,2)
        cells[60] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,2,2)
        cells[61] = cell("minecraft:air", -1, MachineRole.AIR); // . (5,2,2)
        cells[62] = cell("minecraft:air", -1, MachineRole.AIR); // . (6,2,2)
        return new MachineSpec("lathe", 7, 3, 3, 3, 0, 2, 2, cells);
    }

    private static MachineSpec build_machine_tool() {
        MachineCell[] cells = new MachineCell[80];
        cells[0] = cell("unit_operations:machine_fe_port", 3, MachineRole.FE); // FE:W (0,0,0)
        cells[1] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (1,0,0)
        cells[2] = cell("unit_operations:machine_fluid_port", 0, MachineRole.FLUID_IN); // FLUID_IN:N (2,0,0)
        cells[3] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (3,0,0)
        cells[4] = cell("unit_operations:machine_stress_port", 1, MachineRole.STRESS); // STRESS:E (4,0,0)
        cells[5] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (0,0,1)
        cells[6] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (1,0,1)
        cells[7] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (2,0,1)
        cells[8] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (3,0,1)
        cells[9] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (4,0,1)
        cells[10] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (0,0,2)
        cells[11] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (1,0,2)
        cells[12] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (2,0,2)
        cells[13] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (3,0,2)
        cells[14] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (4,0,2)
        cells[15] = cell("unit_operations:item_input_port", 2, MachineRole.ITEM_IN); // IN:S (0,0,3)
        cells[16] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (1,0,3)
        cells[17] = cell("unit_operations:machine_console_machine_tool", 2, MachineRole.CONTROLLER); // K:S (2,0,3)
        cells[18] = cell("unit_operations:v5k_deck", 0, MachineRole.SHELL); // dz:steel (3,0,3)
        cells[19] = cell("unit_operations:item_output_port", 2, MachineRole.ITEM_OUT); // OUT:S (4,0,3)
        cells[20] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,1,0)
        cells[21] = cell("unit_operations:v5k_motor", 2, MachineRole.SHELL); // dy:S (1,1,0)
        cells[22] = cell("unit_operations:v5s_mill_column", 0, MachineRole.SHELL); // mb (2,1,0)
        cells[23] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,1,0)
        cells[24] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,1,0)
        cells[25] = cell("unit_operations:v5s_mill_feedbox", 0, MachineRole.SHELL); // mf (0,1,1)
        cells[26] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,1,1)
        cells[27] = cell("unit_operations:v5s_mill_knee", 0, MachineRole.SHELL); // mk (2,1,1)
        cells[28] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,1,1)
        cells[29] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,1,1)
        cells[30] = cell("unit_operations:v5s_mill_table", 0, MachineRole.SHELL); // mt (0,1,2)
        cells[31] = cell("unit_operations:v5s_mill_table", 0, MachineRole.SHELL); // mt (1,1,2)
        cells[32] = cell("unit_operations:v5s_mill_table", 0, MachineRole.SHELL); // mt (2,1,2)
        cells[33] = cell("unit_operations:v5s_mill_table", 0, MachineRole.SHELL); // mt (3,1,2)
        cells[34] = cell("unit_operations:v5s_mill_table", 0, MachineRole.SHELL); // mt (4,1,2)
        cells[35] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,1,3)
        cells[36] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,1,3)
        cells[37] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,1,3)
        cells[38] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,1,3)
        cells[39] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,1,3)
        cells[40] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,2,0)
        cells[41] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,2,0)
        cells[42] = cell("unit_operations:v5s_mill_column", 0, MachineRole.SHELL); // mb (2,2,0)
        cells[43] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,2,0)
        cells[44] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,2,0)
        cells[45] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,2,1)
        cells[46] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,2,1)
        cells[47] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,2,1)
        cells[48] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,2,1)
        cells[49] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,2,1)
        cells[50] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,2,2)
        cells[51] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,2,2)
        cells[52] = cell("unit_operations:v5s_mill_spindle", 0, MachineRole.SHELL); // ms (2,2,2)
        cells[53] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,2,2)
        cells[54] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,2,2)
        cells[55] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,2,3)
        cells[56] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,2,3)
        cells[57] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,2,3)
        cells[58] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,2,3)
        cells[59] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,2,3)
        cells[60] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,3,0)
        cells[61] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,3,0)
        cells[62] = cell("unit_operations:v5s_mill_column", 0, MachineRole.SHELL); // mb (2,3,0)
        cells[63] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,3,0)
        cells[64] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,3,0)
        cells[65] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,3,1)
        cells[66] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,3,1)
        cells[67] = cell("unit_operations:v5s_mill_overarm", 0, MachineRole.SHELL); // ma (2,3,1)
        cells[68] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,3,1)
        cells[69] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,3,1)
        cells[70] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,3,2)
        cells[71] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,3,2)
        cells[72] = cell("unit_operations:v5s_mill_overarm", 0, MachineRole.SHELL); // ma (2,3,2)
        cells[73] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,3,2)
        cells[74] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,3,2)
        cells[75] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,3,3)
        cells[76] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,3,3)
        cells[77] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,3,3)
        cells[78] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,3,3)
        cells[79] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,3,3)
        return new MachineSpec("machine_tool", 5, 4, 4, 2, 0, 3, 2, cells);
    }

    /** 一格：单一完整 id + authored 朝向 + 角色（不忽略）。 */
    private static MachineCell cell(String fullId, int facing, MachineRole role) {
        return new MachineCell(new String[] {fullId}, facing, role, false);
    }
}

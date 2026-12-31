/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.multiblock;

/**
 * <b>氢氧燃料电池发电机组 fuel_cell_plant 布局（7×3×4 · 暖瓷满铺底座 + 开放设备）</b>
 * —— 纯类，零 MC import。
 *
 * <p>🔴 本文件由 {@code 工具/gen_fuel_cell_plant_spec.py} 从
 * {@code 预览/新一系-氢氧燃料电池-20261229/_work/fuel_cell_plant/machine.json}
 * （{@code _shared/kit.py} + {@code parts.py}）逐格生成，<b>不要手改</b>。成型判定
 * （{@link MachineSpec#validate}）、端口反查（{@code MachinePortPlacement}）、
 * 蓝图吃同一份表。
 *
 * <h2>布局口径（authored：x 西→东 / y 下→上 / z 北→南；正面朝南 = 2）</h2>
 * <ul>
 *   <li><b>fuel_cell_plant</b>（氢氧燃料电池发电机组）7×3×4：非空气 46 / 空气 38；
 *       控制器 = {@code machine_console_fuel_cell_plant} @ (3,0,3) 朝南；
 *       GAS_H2 @ (1,0,0) 朝北 · GAS_O2 @ (5,0,0) 朝北（两格都是 {@code machine_gas_port}，按格号区分）·
 *       FLUID_OUT @ (0,0,3) 朝南 · FE @ (6,0,3) 朝南 · STRESS @ (0,0,1) 朝西。</li>
 * </ul>
 * <p>y=0 满铺 28 格暖瓷底座（22 格 {@code v5k_deck_porcelain} + 6 接口 / 中控）、y=1 12 格、y=2 6 格；
 * 不封顶、dg 0 格。满功率 16,384 FE/t（2× 火电 8,192）；FE 缓冲 128,000；H₂ 32,000 / O₂ 16,000 / 水 32,000 mB；
 * 应力 128 SU（256 RPM 满速）。
 */
public final class FuelCellPlantSpec {

    private FuelCellPlantSpec() {
    }

    /** 机器 id。 */
    public static final String FUEL_CELL_PLANT_ID = "fuel_cell_plant";

    /** GAS_H2 端口格（(1,0,0)）的格号；另一格 GAS_O2 = GAS_CELLS 中的另一格。 */
    public static final int GAS_H2_CELL = 1;
    /** GAS_O2 端口格（(5,0,0)）的格号。 */
    public static final int GAS_O2_CELL = 5;

    /** 氢氧燃料电池发电机组唯一布局（MachineSpecs 静态块登记）。 */
    public static final MachineSpec SPEC = build_fuel_cell_plant();

    private static MachineSpec build_fuel_cell_plant() {
        MachineCell[] cells = new MachineCell[84];
        cells[0] = cell("unit_operations:v5k_deck_porcelain", 0, MachineRole.SHELL); // dz:porcelain (0,0,0)
        cells[1] = cell("unit_operations:machine_gas_port", 0, MachineRole.GAS); // GAS:N (1,0,0)
        cells[2] = cell("unit_operations:v5k_deck_porcelain", 0, MachineRole.SHELL); // dz:porcelain (2,0,0)
        cells[3] = cell("unit_operations:v5k_deck_porcelain", 0, MachineRole.SHELL); // dz:porcelain (3,0,0)
        cells[4] = cell("unit_operations:v5k_deck_porcelain", 0, MachineRole.SHELL); // dz:porcelain (4,0,0)
        cells[5] = cell("unit_operations:machine_gas_port", 0, MachineRole.GAS); // GAS:N (5,0,0)
        cells[6] = cell("unit_operations:v5k_deck_porcelain", 0, MachineRole.SHELL); // dz:porcelain (6,0,0)
        cells[7] = cell("unit_operations:machine_stress_port", 3, MachineRole.STRESS); // STRESS:W (0,0,1)
        cells[8] = cell("unit_operations:v5k_deck_porcelain", 0, MachineRole.SHELL); // dz:porcelain (1,0,1)
        cells[9] = cell("unit_operations:v5k_deck_porcelain", 0, MachineRole.SHELL); // dz:porcelain (2,0,1)
        cells[10] = cell("unit_operations:v5k_deck_porcelain", 0, MachineRole.SHELL); // dz:porcelain (3,0,1)
        cells[11] = cell("unit_operations:v5k_deck_porcelain", 0, MachineRole.SHELL); // dz:porcelain (4,0,1)
        cells[12] = cell("unit_operations:v5k_deck_porcelain", 0, MachineRole.SHELL); // dz:porcelain (5,0,1)
        cells[13] = cell("unit_operations:v5k_deck_porcelain", 0, MachineRole.SHELL); // dz:porcelain (6,0,1)
        cells[14] = cell("unit_operations:v5k_deck_porcelain", 0, MachineRole.SHELL); // dz:porcelain (0,0,2)
        cells[15] = cell("unit_operations:v5k_deck_porcelain", 0, MachineRole.SHELL); // dz:porcelain (1,0,2)
        cells[16] = cell("unit_operations:v5k_deck_porcelain", 0, MachineRole.SHELL); // dz:porcelain (2,0,2)
        cells[17] = cell("unit_operations:v5k_deck_porcelain", 0, MachineRole.SHELL); // dz:porcelain (3,0,2)
        cells[18] = cell("unit_operations:v5k_deck_porcelain", 0, MachineRole.SHELL); // dz:porcelain (4,0,2)
        cells[19] = cell("unit_operations:v5k_deck_porcelain", 0, MachineRole.SHELL); // dz:porcelain (5,0,2)
        cells[20] = cell("unit_operations:v5k_deck_porcelain", 0, MachineRole.SHELL); // dz:porcelain (6,0,2)
        cells[21] = cell("unit_operations:machine_fluid_port", 2, MachineRole.FLUID_OUT); // FLUID_OUT:S (0,0,3)
        cells[22] = cell("unit_operations:v5k_deck_porcelain", 0, MachineRole.SHELL); // dz:porcelain (1,0,3)
        cells[23] = cell("unit_operations:v5k_deck_porcelain", 0, MachineRole.SHELL); // dz:porcelain (2,0,3)
        cells[24] = cell("unit_operations:machine_console_fuel_cell_plant", 2, MachineRole.CONTROLLER); // K:S (3,0,3)
        cells[25] = cell("unit_operations:v5k_deck_porcelain", 0, MachineRole.SHELL); // dz:porcelain (4,0,3)
        cells[26] = cell("unit_operations:v5k_deck_porcelain", 0, MachineRole.SHELL); // dz:porcelain (5,0,3)
        cells[27] = cell("unit_operations:machine_fe_port", 2, MachineRole.FE); // FE:S (6,0,3)
        cells[28] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,1,0)
        cells[29] = cell("unit_operations:v5s_fcp_compressor", 0, MachineRole.SHELL); // cp:N (1,1,0)
        cells[30] = cell("unit_operations:v5s_fcp_h2_tank", 0, MachineRole.SHELL); // h2:N (2,1,0)
        cells[31] = cell("unit_operations:v5s_fcp_humidifier", 0, MachineRole.SHELL); // fh:N (3,1,0)
        cells[32] = cell("unit_operations:v5s_fcp_o2_tank", 0, MachineRole.SHELL); // o2:N (4,1,0)
        cells[33] = cell("unit_operations:v5k_motor", 0, MachineRole.SHELL); // dy (5,1,0)
        cells[34] = cell("minecraft:air", -1, MachineRole.AIR); // . (6,1,0)
        cells[35] = cell("unit_operations:v5k_pump", 0, MachineRole.SHELL); // bp (0,1,1)
        cells[36] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,1,1)
        cells[37] = cell("unit_operations:v5s_fcp_separator", 0, MachineRole.SHELL); // fw:N (2,1,1)
        cells[38] = cell("unit_operations:v5s_fcp_stack", 0, MachineRole.SHELL); // fs:N (3,1,1)
        cells[39] = cell("unit_operations:v5k_busbar", 0, MachineRole.SHELL); // mp (4,1,1)
        cells[40] = cell("unit_operations:v5s_fcp_inverter", 0, MachineRole.SHELL); // fi:N (5,1,1)
        cells[41] = cell("minecraft:air", -1, MachineRole.AIR); // . (6,1,1)
        cells[42] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,1,2)
        cells[43] = cell("unit_operations:v5s_fcp_radiator", 0, MachineRole.SHELL); // rd:N (1,1,2)
        cells[44] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,1,2)
        cells[45] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,1,2)
        cells[46] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,1,2)
        cells[47] = cell("minecraft:air", -1, MachineRole.AIR); // . (5,1,2)
        cells[48] = cell("unit_operations:v5s_fcp_dc_box", 0, MachineRole.SHELL); // dc:N (6,1,2)
        cells[49] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,1,3)
        cells[50] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,1,3)
        cells[51] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,1,3)
        cells[52] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,1,3)
        cells[53] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,1,3)
        cells[54] = cell("minecraft:air", -1, MachineRole.AIR); // . (5,1,3)
        cells[55] = cell("minecraft:air", -1, MachineRole.AIR); // . (6,1,3)
        cells[56] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,2,0)
        cells[57] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,2,0)
        cells[58] = cell("unit_operations:v5s_fcp_tank_cap", 0, MachineRole.SHELL); // tc:N (2,2,0)
        cells[59] = cell("unit_operations:v5s_fcp_water_tank", 2, MachineRole.SHELL); // wt:S (3,2,0)
        cells[60] = cell("unit_operations:v5s_fcp_regulator", 0, MachineRole.SHELL); // pr:N (4,2,0)
        cells[61] = cell("minecraft:air", -1, MachineRole.AIR); // . (5,2,0)
        cells[62] = cell("minecraft:air", -1, MachineRole.AIR); // . (6,2,0)
        cells[63] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,2,1)
        cells[64] = cell("minecraft:air", -1, MachineRole.AIR); // . (1,2,1)
        cells[65] = cell("unit_operations:v5s_fcp_exhaust", 0, MachineRole.SHELL); // ex:N (2,2,1)
        cells[66] = cell("unit_operations:v5s_fcp_stack_top", 0, MachineRole.SHELL); // fu:N (3,2,1)
        cells[67] = cell("minecraft:air", -1, MachineRole.AIR); // . (4,2,1)
        cells[68] = cell("minecraft:air", -1, MachineRole.AIR); // . (5,2,1)
        cells[69] = cell("minecraft:air", -1, MachineRole.AIR); // . (6,2,1)
        cells[70] = cell("minecraft:air", -1, MachineRole.AIR); // . (0,2,2)
        cells[71] = cell("unit_operations:v5s_fcp_cooling_fan", 0, MachineRole.SHELL); // cf:N (1,2,2)
        cells[72] = cell("minecraft:air", -1, MachineRole.AIR); // . (2,2,2)
        cells[73] = cell("minecraft:air", -1, MachineRole.AIR); // . (3,2,2)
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
        return new MachineSpec("fuel_cell_plant", 7, 3, 4, 3, 0, 3, 2, cells);
    }

    /** 一格：单一完整 id + authored 朝向 + 角色（不忽略）。 */
    private static MachineCell cell(String fullId, int facing, MachineRole role) {
        return new MachineCell(new String[] {fullId}, facing, role, false);
    }

}

/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.multiblock;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * <b>多方块机器布局注册表</b> —— 纯类，零 MC import；本类只有
 * {@link #MAGNETIC_PRESS}（磁压机试点布局），其余 22 台在 {@link MachineSpecsLibrary}。
 *
 * <h2>🔴 为什么布局表要写成「字面量表」而不是 Java 循环生成</h2>
 * 逐格写字面量的目的不是啰嗦，是让<b>任何一格改错都能被 diff 看见</b>。
 * 用循环拼出来的布局（例如「外围一圈 FRAME」）改一个判断就会悄悄改掉几十格，
 * 而成型判定、端口反查、蓝图都吃同一份表 ⇒ 一处错全错。
 * 这里的 140 格（7×5×4）就是磁压机 pilot 的唯一真值，改布局只能改这里。
 *
 * <h2>🔴 磁压机布局（新一系 v5：宽 7 × 深 4 × 高 5 = X×Z×Y）</h2>
 * <pre>
 *   z=0 北 / z=3 南；x=0 西 / x=6 东；y=0 底 / y=4 顶；正面（中控面板）朝南。
 *   地台 dz（v5k_deck / v5k_deck_graphite）+ 石墨色立柱 kj:graphite + 折板顶冠梁 dg:graphite；
 *   FE:W (0,0,0) 西后角 / STRESS:E (6,0,1) 东侧 / IN:S·K:S·OUT:S 前沿 z=3 一排（y=0）。
 *   两侧取向线圈 mg（v5s_mag_coil）对置成形模座 db（v5s_die_bed），中央压机头 ph（v5s_press_ram）
 *   吊在冠梁下；无 CORE 角色（压机头 / 模座 / 线圈由专属件承担）。
 * </pre>
 * 端口全部在表面；控制器在 authored {@code (3,0,3)}（南面中部）。逐格真值由
 * {@code 工具/gen_v5_machine_specs.py} 生成在本类 {@code buildMagneticPress()}。
 *
 * <p>⚠️ 中控面板放在南面且整台的「正面」朝南 —— 所以
 * {@code authoredMachineFacing = SOUTH}，玩家把控制器朝南放时 authored 表就是
 * 眼前布局（详见 {@link MachineSpec} 的类 javadoc）。
 */
public final class MachineSpecs {

    private MachineSpecs() {
    }

    // ── 磁压机布局用到的方块 id（短名写字面量，fullId 统一拼命名空间）──────
    // 由 工具/gen_v5_machine_specs.py 从 预览/新一系-20261227/_work/magnetic_press/machine.json
    // + parts.py + _shared/kit.py 生成，勿手改。
    /** machine_fe_port（{@code machine_fe_port}）。 */
    public static final String MACHINE_FE_PORT_ID = "machine_fe_port";
    /** 地台（{@code v5k_deck}）。 */
    public static final String V5K_DECK_ID = "v5k_deck";
    /** machine_stress_port（{@code machine_stress_port}）。 */
    public static final String MACHINE_STRESS_PORT_ID = "machine_stress_port";
    /** item_input_port（{@code item_input_port}）。 */
    public static final String ITEM_INPUT_PORT_ID = "item_input_port";
    /** machine_console_magnetic_press（{@code machine_console_magnetic_press}）。 */
    public static final String MACHINE_CONSOLE_MAGNETIC_PRESS_ID = "machine_console_magnetic_press";
    /** item_output_port（{@code item_output_port}）。 */
    public static final String ITEM_OUTPUT_PORT_ID = "item_output_port";
    /** 母排段（{@code v5k_busbar}）。 */
    public static final String V5K_BUSBAR_ID = "v5k_busbar";
    /** 框架立柱（graphite）（{@code v5k_column_graphite}）。 */
    public static final String V5K_COLUMN_GRAPHITE_ID = "v5k_column_graphite";
    /** 泵站（{@code v5k_pump}）。 */
    public static final String V5K_PUMP_ID = "v5k_pump";
    /** 取向线圈（{@code v5s_mag_coil}）。 */
    public static final String V5S_MAG_COIL_ID = "v5s_mag_coil";
    /** 成形模座（{@code v5s_die_bed}）。 */
    public static final String V5S_DIE_BED_ID = "v5s_die_bed";
    /** 落料斗（{@code v5k_hopper}）。 */
    public static final String V5K_HOPPER_ID = "v5k_hopper";
    /** 压机头（{@code v5s_press_ram}）。 */
    public static final String V5S_PRESS_RAM_ID = "v5s_press_ram";
    /** 折板顶（graphite）（{@code v5k_foldroof_graphite}）。 */
    public static final String V5K_FOLDROOF_GRAPHITE_ID = "v5k_foldroof_graphite";

    /**
 * 全部机器布局（按注册顺序；2026-12-31 task-159 删除晶体管计算机 / 小型机旧固定布局后共 <b>47 台</b>）：
 * 磁压机 + 22 台生成布局 + 8 台气体机器 + <b>5 台冶金 / 压滤机器（熔铸炉已删除）</b> + 2 台机床 / 车床 +
 * 5 台终局奇观 + 火力 / 氢氧燃料电池 / 光伏 3 台 + 发酵浸取罐 1 台。
 * （v6 网络模式的计算终端 / 机柜 / 数据接线柱不是多方块 SPEC，不在本表。）
     */
    public static final List<MachineSpec> ALL = new ArrayList<>();

    /** id → 布局（端口反查 / 控制器按 id 取 spec）。 */
    private static final Map<String, MachineSpec> BY_ID = new LinkedHashMap<>();

    /** 磁压机规格：新一系 v5 布局 7×4×5，控制器在 authored {@code (3,0,3)}（南面中部）。 */
    public static final MachineSpec MAGNETIC_PRESS = buildMagneticPress();

    static {
        // 新一系 v5：磁压机布局由 工具/gen_v5_machine_specs.py 生成在本类 buildMagneticPress()
        // （v5k_* 新通用件 + v5s_* 专属件），pilot 仍手写在本类，其余 22 台走生成库。
        register(MAGNETIC_PRESS);
        // 🔴 2026-11-26：22 台生成布局；磁压机保留上面的 pilot，不重复生成；合起来是 23 台。
        for (MachineSpec spec : MachineSpecsLibrary.ALL) {
            register(spec);
        }
        // 🔸 2026-12-31 task-159：晶体管计算机 / 1980 年代小型机的旧固定多方块模式整链已删除
        //    （旧布局类 TransistorComputerLayout / MinicomputerLayout 一并移除）。
        //    v6 网络模式（终端 + 机柜 + 数据接线柱/数据线）不设 MachineSpec。
        // 🔴 2026-12-26：气体机器 6 台（第一批 2 + 第二批 4）；2026-12-27 追加第七台大气收集机、
        //    第八台灌装台（第 4 期）。布局字面量在纯类 GasMachineSpecs（由 工具/gen_v5_machine_specs.py 从
        //    预览/新一系-气体-20261227/_work/*/machine.json 生成）；合起来共 32 台。
        for (MachineSpec spec : GasMachineSpecs.ALL) {
            register(spec);
        }
        // 🔴 2026-12-28：冶金缺失机器 4 台（焙烧回转窑 / 真空电弧炉 / 真空烧结炉 / 选矿浸出槽）
        //    + 板框压滤机 1 台（filter_press，压滤套件）＝ 5 台。
        //    🔸 2026-12-31 金属链优化：熔铸炉（melting_furnace）整机删除（配方全部改 Create，
        //      见 预览/金属链与钢档优化-20261231/方案.md §3.3），不再从 MetallurgyMachineSpecs.ALL 注册。
        //    布局字面量在纯类 MetallurgyMachineSpecs（由 工具/gen_v5_machine_specs.py 从
        //    预览/新一系-冶金-20261228 与 预览/新一系-压滤-20261228 的 _work/*/machine.json 生成）；共用 machine_recipe 体系。
        for (MachineSpec spec : MetallurgyMachineSpecs.ALL) {
            register(spec);
        }
        // 🔴 2026-12-28：机床 / 车床重置 2 台（车床 7×3×3 / 卧式铣床 5×4×4）。
        //    旧 3×2×2 放置铺满的 machine_tool / lathe 已整体退役；新布局字面量在纯类
        //    MachiningMachineSpecs（由 工具/gen_v5_machine_specs.py 从
        //    预览/新一系-机床车床-20261228/_work/*/machine.json 生成）；共用 machine_recipe。
        for (MachineSpec spec : MachiningMachineSpecs.ALL) {
            register(spec);
        }
        // 🔴 2026-12-28：终局奇观 6 台（超固态物质聚合场 / 分子重组仪 / 虚空蒸馏塔 /
        //    基岩合金熔铸炉 / 空间压缩工厂 / 基岩合金锻造台）。布局字面量在纯类
        //    EndgameMachineSpecs（由 工具/gen_endgame_machine_specs.py 从
        //    预览/终局奇观-20261228/_work/*/machine.json 生成）；共用 machine_recipe。
        for (MachineSpec spec : EndgameMachineSpecs.ALL) {
            register(spec);
        }
        // 🔴 2026-12-29：火力发电机组（thermal_power_unit）—— 布局字面量在纯类
        //    ThermalPowerSpec（SPEC）；MachinePortPlacement 的 RoleIndex 从这里自动收录
        //    本机端口（CONTROLLER / ITEM_IN / FLUID_IN / FE）。
        register(ThermalPowerSpec.SPEC);
        // 🔴 2026-12-29：氢氧燃料电池发电机组（fuel_cell_plant）—— 布局字面量在纯类
        //    FuelCellPlantSpec（SPEC）；双 GAS 口（GAS_H2 / GAS_O2 都是 machine_gas_port）
        //    由能力 provider 按 found.portCell() 区分。
        register(FuelCellPlantSpec.SPEC);
        // 🔴 2026-12-29：太阳能光伏电站（solar_pv_plant）—— 布局字面量在纯类
        //    SolarPvPlantSpec（SPEC）；整机仅 2 个接口（CONTROLLER (0,0,6) / FE (8,0,6)）。
        register(SolarPvPlantSpec.SPEC);
        // 🔴 2026-12-31：发酵浸取罐（fermenter）—— 布局字面量在纯类 FermenterSpec（SPEC）；
        //    5×5×4（78 非空气 / 22 空气），控制器 machine_console_fermenter @ (2,0,4) 朝南；
        //    仅复用 v5k_* 通用件，零新增结构件；配方走 machine_recipe（machine = fermenter）。
        register(FermenterSpec.SPEC);
    }

    private static void register(MachineSpec spec) {
        ALL.add(spec);
        BY_ID.put(spec.id(), spec);
    }

    /**
     * @param id 机器短 id（{@code "magnetic_press"}）
     * @return 布局；不认识 ⇒ {@code null}（调用方按「不是多方块机器」处理）
     */
    public static MachineSpec byId(String id) {
        return id == null ? null : BY_ID.get(id);
    }

    // ── 布局构造 ──────────────────────────────────────────────────────────

    private static MachineSpec buildMagneticPress() {
        List<MachineCell> cells = new ArrayList<>(140);

        // 新一系 v5 布局：x 西→东 / y 下→上 / z 北→南；由 工具/gen_v5_machine_specs.py 生成，勿手改。

        // ── y=0 层 ──────────────────────────────────────────────────────
        cells.add(block(MACHINE_FE_PORT_ID, MachineRole.FE, MachineSpec.WEST));  // (0,0,0) FE:W
        cells.add(block(V5K_DECK_ID, MachineRole.SHELL, MachineSpec.NORTH));     // (1,0,0) dz
        cells.add(block(V5K_DECK_ID, MachineRole.SHELL, MachineSpec.NORTH));     // (2,0,0) dz
        cells.add(block(V5K_DECK_ID, MachineRole.SHELL, MachineSpec.NORTH));     // (3,0,0) dz
        cells.add(block(V5K_DECK_ID, MachineRole.SHELL, MachineSpec.NORTH));     // (4,0,0) dz
        cells.add(block(V5K_DECK_ID, MachineRole.SHELL, MachineSpec.NORTH));     // (5,0,0) dz
        cells.add(block(V5K_DECK_ID, MachineRole.SHELL, MachineSpec.NORTH));     // (6,0,0) dz
        cells.add(block(V5K_DECK_ID, MachineRole.SHELL, MachineSpec.NORTH));     // (0,0,1) dz
        cells.add(block(V5K_DECK_ID, MachineRole.SHELL, MachineSpec.NORTH));     // (1,0,1) dz
        cells.add(block(V5K_DECK_ID, MachineRole.SHELL, MachineSpec.NORTH));     // (2,0,1) dz
        cells.add(block(V5K_DECK_ID, MachineRole.SHELL, MachineSpec.NORTH));     // (3,0,1) dz
        cells.add(block(V5K_DECK_ID, MachineRole.SHELL, MachineSpec.NORTH));     // (4,0,1) dz
        cells.add(block(V5K_DECK_ID, MachineRole.SHELL, MachineSpec.NORTH));     // (5,0,1) dz
        cells.add(block(MACHINE_STRESS_PORT_ID, MachineRole.STRESS, MachineSpec.EAST)); // (6,0,1) STRESS:E
        cells.add(block(V5K_DECK_ID, MachineRole.SHELL, MachineSpec.NORTH));     // (0,0,2) dz
        cells.add(block(V5K_DECK_ID, MachineRole.SHELL, MachineSpec.NORTH));     // (1,0,2) dz
        cells.add(block(V5K_DECK_ID, MachineRole.SHELL, MachineSpec.NORTH));     // (2,0,2) dz
        cells.add(block(V5K_DECK_ID, MachineRole.SHELL, MachineSpec.NORTH));     // (3,0,2) dz
        cells.add(block(V5K_DECK_ID, MachineRole.SHELL, MachineSpec.NORTH));     // (4,0,2) dz
        cells.add(block(V5K_DECK_ID, MachineRole.SHELL, MachineSpec.NORTH));     // (5,0,2) dz
        cells.add(block(V5K_DECK_ID, MachineRole.SHELL, MachineSpec.NORTH));     // (6,0,2) dz
        cells.add(block(V5K_DECK_ID, MachineRole.SHELL, MachineSpec.NORTH));     // (0,0,3) dz
        cells.add(block(ITEM_INPUT_PORT_ID, MachineRole.ITEM_IN, MachineSpec.SOUTH)); // (1,0,3) IN:S
        cells.add(block(V5K_DECK_ID, MachineRole.SHELL, MachineSpec.NORTH));     // (2,0,3) dz
        cells.add(block(MACHINE_CONSOLE_MAGNETIC_PRESS_ID, MachineRole.CONTROLLER, MachineSpec.SOUTH)); // (3,0,3) K:S
        cells.add(block(V5K_DECK_ID, MachineRole.SHELL, MachineSpec.NORTH));     // (4,0,3) dz
        cells.add(block(ITEM_OUTPUT_PORT_ID, MachineRole.ITEM_OUT, MachineSpec.SOUTH)); // (5,0,3) OUT:S
        cells.add(block(V5K_DECK_ID, MachineRole.SHELL, MachineSpec.NORTH));     // (6,0,3) dz

        // ── y=1 层 ──────────────────────────────────────────────────────
        cells.add(air());                                                        // (0,1,0) .
        cells.add(block(V5K_BUSBAR_ID, MachineRole.SHELL, MachineSpec.SOUTH));   // (1,1,0) mp:S
        cells.add(block(V5K_BUSBAR_ID, MachineRole.SHELL, MachineSpec.SOUTH));   // (2,1,0) mp:S
        cells.add(air());                                                        // (3,1,0) .
        cells.add(air());                                                        // (4,1,0) .
        cells.add(air());                                                        // (5,1,0) .
        cells.add(air());                                                        // (6,1,0) .
        cells.add(block(V5K_DECK_ID, MachineRole.SHELL, MachineSpec.NORTH));     // (0,1,1) dz:steel
        cells.add(air());                                                        // (1,1,1) .
        cells.add(air());                                                        // (2,1,1) .
        cells.add(block(V5K_COLUMN_GRAPHITE_ID, MachineRole.SHELL, MachineSpec.NORTH)); // (3,1,1) kj:graphite
        cells.add(air());                                                        // (4,1,1) .
        cells.add(block(V5K_PUMP_ID, MachineRole.SHELL, MachineSpec.SOUTH));     // (5,1,1) bp:S
        cells.add(air());                                                        // (6,1,1) .
        cells.add(air());                                                        // (0,1,2) .
        cells.add(block(V5K_COLUMN_GRAPHITE_ID, MachineRole.SHELL, MachineSpec.NORTH)); // (1,1,2) kj:graphite
        cells.add(block(V5S_MAG_COIL_ID, MachineRole.SHELL, MachineSpec.EAST));  // (2,1,2) mg:E
        cells.add(block(V5S_DIE_BED_ID, MachineRole.SHELL, MachineSpec.SOUTH));  // (3,1,2) db:S
        cells.add(block(V5S_MAG_COIL_ID, MachineRole.SHELL, MachineSpec.WEST));  // (4,1,2) mg:W
        cells.add(block(V5K_COLUMN_GRAPHITE_ID, MachineRole.SHELL, MachineSpec.NORTH)); // (5,1,2) kj:graphite
        cells.add(air());                                                        // (6,1,2) .
        cells.add(air());                                                        // (0,1,3) .
        cells.add(air());                                                        // (1,1,3) .
        cells.add(air());                                                        // (2,1,3) .
        cells.add(air());                                                        // (3,1,3) .
        cells.add(air());                                                        // (4,1,3) .
        cells.add(air());                                                        // (5,1,3) .
        cells.add(air());                                                        // (6,1,3) .

        // ── y=2 层 ──────────────────────────────────────────────────────
        cells.add(air());                                                        // (0,2,0) .
        cells.add(air());                                                        // (1,2,0) .
        cells.add(air());                                                        // (2,2,0) .
        cells.add(air());                                                        // (3,2,0) .
        cells.add(air());                                                        // (4,2,0) .
        cells.add(air());                                                        // (5,2,0) .
        cells.add(air());                                                        // (6,2,0) .
        cells.add(air());                                                        // (0,2,1) .
        cells.add(air());                                                        // (1,2,1) .
        cells.add(air());                                                        // (2,2,1) .
        cells.add(block(V5K_HOPPER_ID, MachineRole.SHELL, MachineSpec.NORTH));   // (3,2,1) ld
        cells.add(air());                                                        // (4,2,1) .
        cells.add(air());                                                        // (5,2,1) .
        cells.add(air());                                                        // (6,2,1) .
        cells.add(air());                                                        // (0,2,2) .
        cells.add(block(V5K_COLUMN_GRAPHITE_ID, MachineRole.SHELL, MachineSpec.NORTH)); // (1,2,2) kj:graphite
        cells.add(air());                                                        // (2,2,2) .
        cells.add(air());                                                        // (3,2,2) .
        cells.add(air());                                                        // (4,2,2) .
        cells.add(block(V5K_COLUMN_GRAPHITE_ID, MachineRole.SHELL, MachineSpec.NORTH)); // (5,2,2) kj:graphite
        cells.add(air());                                                        // (6,2,2) .
        cells.add(air());                                                        // (0,2,3) .
        cells.add(air());                                                        // (1,2,3) .
        cells.add(air());                                                        // (2,2,3) .
        cells.add(air());                                                        // (3,2,3) .
        cells.add(air());                                                        // (4,2,3) .
        cells.add(air());                                                        // (5,2,3) .
        cells.add(air());                                                        // (6,2,3) .

        // ── y=3 层 ──────────────────────────────────────────────────────
        cells.add(air());                                                        // (0,3,0) .
        cells.add(air());                                                        // (1,3,0) .
        cells.add(air());                                                        // (2,3,0) .
        cells.add(air());                                                        // (3,3,0) .
        cells.add(air());                                                        // (4,3,0) .
        cells.add(air());                                                        // (5,3,0) .
        cells.add(air());                                                        // (6,3,0) .
        cells.add(air());                                                        // (0,3,1) .
        cells.add(air());                                                        // (1,3,1) .
        cells.add(air());                                                        // (2,3,1) .
        cells.add(air());                                                        // (3,3,1) .
        cells.add(air());                                                        // (4,3,1) .
        cells.add(air());                                                        // (5,3,1) .
        cells.add(air());                                                        // (6,3,1) .
        cells.add(air());                                                        // (0,3,2) .
        cells.add(block(V5K_COLUMN_GRAPHITE_ID, MachineRole.SHELL, MachineSpec.NORTH)); // (1,3,2) kj:graphite
        cells.add(air());                                                        // (2,3,2) .
        cells.add(block(V5S_PRESS_RAM_ID, MachineRole.SHELL, MachineSpec.SOUTH)); // (3,3,2) ph:S
        cells.add(air());                                                        // (4,3,2) .
        cells.add(block(V5K_COLUMN_GRAPHITE_ID, MachineRole.SHELL, MachineSpec.NORTH)); // (5,3,2) kj:graphite
        cells.add(air());                                                        // (6,3,2) .
        cells.add(air());                                                        // (0,3,3) .
        cells.add(air());                                                        // (1,3,3) .
        cells.add(air());                                                        // (2,3,3) .
        cells.add(air());                                                        // (3,3,3) .
        cells.add(air());                                                        // (4,3,3) .
        cells.add(air());                                                        // (5,3,3) .
        cells.add(air());                                                        // (6,3,3) .

        // ── y=4 层 ──────────────────────────────────────────────────────
        cells.add(air());                                                        // (0,4,0) .
        cells.add(air());                                                        // (1,4,0) .
        cells.add(air());                                                        // (2,4,0) .
        cells.add(air());                                                        // (3,4,0) .
        cells.add(air());                                                        // (4,4,0) .
        cells.add(air());                                                        // (5,4,0) .
        cells.add(air());                                                        // (6,4,0) .
        cells.add(air());                                                        // (0,4,1) .
        cells.add(air());                                                        // (1,4,1) .
        cells.add(air());                                                        // (2,4,1) .
        cells.add(air());                                                        // (3,4,1) .
        cells.add(air());                                                        // (4,4,1) .
        cells.add(air());                                                        // (5,4,1) .
        cells.add(air());                                                        // (6,4,1) .
        cells.add(air());                                                        // (0,4,2) .
        cells.add(block(V5K_FOLDROOF_GRAPHITE_ID, MachineRole.SHELL, MachineSpec.NORTH)); // (1,4,2) dg:graphite:N
        cells.add(block(V5K_FOLDROOF_GRAPHITE_ID, MachineRole.SHELL, MachineSpec.NORTH)); // (2,4,2) dg:graphite:N
        cells.add(block(V5K_FOLDROOF_GRAPHITE_ID, MachineRole.SHELL, MachineSpec.NORTH)); // (3,4,2) dg:graphite:N
        cells.add(block(V5K_FOLDROOF_GRAPHITE_ID, MachineRole.SHELL, MachineSpec.NORTH)); // (4,4,2) dg:graphite:N
        cells.add(block(V5K_FOLDROOF_GRAPHITE_ID, MachineRole.SHELL, MachineSpec.NORTH)); // (5,4,2) dg:graphite:N
        cells.add(air());                                                        // (6,4,2) .
        cells.add(air());                                                        // (0,4,3) .
        cells.add(air());                                                        // (1,4,3) .
        cells.add(air());                                                        // (2,4,3) .
        cells.add(air());                                                        // (3,4,3) .
        cells.add(air());                                                        // (4,4,3) .
        cells.add(air());                                                        // (5,4,3) .
        cells.add(air());                                                        // (6,4,3) .

        return new MachineSpec("magnetic_press", 7, 5, 4, 3, 0, 3, MachineSpec.SOUTH,
                cells.toArray(new MachineCell[0]));
    }

    // ── 构造小工具 ────────────────────────────────────────────────────────

    /** 必需方块格（单一 id、不约束朝向）。 */
    private static MachineCell block(String shortId, MachineRole role) {
        return new MachineCell(new String[] {MachineSpec.fullId(shortId)},
                MachineSpec.NO_FACING, role, false);
    }

    /** 必需方块格（单一 id + authored 朝向）。 */
    private static MachineCell block(String shortId, MachineRole role, int authoredFacing) {
        return new MachineCell(new String[] {MachineSpec.fullId(shortId)},
                authoredFacing, role, false);
    }

    /** 必需空气格（只比 id、不比朝向）。 */
    private static MachineCell air() {
        return new MachineCell(new String[] {MachineSpec.AIR_ID},
                MachineSpec.NO_FACING, MachineRole.AIR, false);
    }
}

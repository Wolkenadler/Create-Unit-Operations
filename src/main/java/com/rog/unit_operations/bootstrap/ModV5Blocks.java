/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.V5Block;
import com.rog.unit_operations.block.V5ConnectedBlock;
import com.rog.unit_operations.block.V5FacingBlock;
import com.rog.unit_operations.block.V5FacingConnectedBlock;
import com.rog.unit_operations.block.V5FoldRoofBlock;
import com.rog.unit_operations.block.V5SpecialShapeBlock;

import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.material.PushReaction;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Set;

/**
 * <b>新一系 v5 方块家族（v5k_* 35 + v5s_* 256 = 291 件）的注册器</b> —— 方块 id 即
 * {@link #IDS}（顺序 = 创造栏 {@code ALL_ITEMS} 顺序，逐字照
 * {@code 工具/gen_v5_blocks_assets.py} 的 {@code IDS}）：
 * <ul>
 *   <li><b>通用机件 v5k_* 35 块</b>（设计真值 {@code 预览/新一系-20261227/_shared/kit.py}）：
 *       19 件里 4 件可换饰面（deck / column / truss / foldroof）× 5 饰面
 *       （porcelain / olive / steel / graphite / brick；基色 base_fin 的 id 为
 *       {@code v5k_<pid>}，其余 4 饰面为 {@code v5k_<pid>_<fin>}）+ 15 件固定件
 *       {@code v5k_<pid>}。</li>
 *   <li><b>专属特殊件 v5s_* 256 块</b>（设计真值 {@code 预览/新一系-20261227/_work/<mid>/parts.py}
 *       23 台 + {@code 预览/新一系-气体-20261227/_work/<mid>/parts.py} 8 台 +
 *       {@code 预览/新一系-冶金-20261228/_work/<mid>/parts.py} 5 台 +
 *       {@code 预览/新一系-机床车床-20261228/_work/<mid>/parts.py} 2 台（车床 / 卧式铣床）+
 *       {@code 预览/终局奇观-20261228/_work/<mid>/parts.py} 6 台终局奇观 92 件 +
 *       {@code 预览/新一系-压滤-20261228/_work/<mid>/parts.py} 1 台板框压滤机 3 件 +
 *       {@code 预览/新一系-火力发电-20261229/_work/<mid>/parts.py} 1 台火力发电 12 件 +
 *       {@code 预览/新一系-氢氧燃料电池-20261229/_work/<mid>/parts.py} 1 台氢氧燃料电池 15 件 +
 *       {@code 预览/新一系-太阳能光伏电站-20261229/_work/<mid>/parts.py} 1 台太阳能光伏电站 3 件）：
 *       id 规则：pid 已以 v5s_ 开头直接用，否则加 v5s_ 前缀（256 个 id 全部唯一）。</li>
 * </ul>
 *
 * <h2>291 件的形态（与生成器分类统计逐项一致；2026-12-28 起全部 291 件均 facing="4"）</h2>
 * <ul>
 *   <li><b>单态 0 件</b>（{@link V5Block}）：{@code facing="none"} 且无 conn（已无此类）；</li>
 *   <li><b>有朝向无连纹 158 件</b>（{@link V5FacingBlock}，facing 4 向）：4 变体 / 件；</li>
 *   <li><b>无朝向连纹 0 件</b>（{@link V5ConnectedBlock}，6 布尔 × 64 态；已无此类）；</li>
 *   <li><b>有朝向连纹 113 件</b>（{@link V5FacingConnectedBlock}，facing 4 × 64 态）：256 变体；</li>
 *   <li><b>折板顶 5 件</b>（{@code v5k_foldroof*}，{@link #FOLDROOF_IDS}）走
 *       {@link V5FoldRoofBlock}，多一个 {@code shape} 转角形状属性：4 × 64 × 5 = 1280 变体；</li>
 *   <li><b>邻接拼形 15 件</b>（{@link #SPECIAL_SHAPE_IDS}，终局 12 + 火力烟囱/基座 3）走 {@link V5SpecialShapeBlock.Facing}
 *       （{@code facing="4"}）：conn 6 布尔推导 shape/rot，另加 facing：4 × 64 = 256 态 / 件。</li>
 * </ul>
 *
 * <h2>🔴 方块属性（与 v4 同口径，含 noOcclusion）</h2>
 * <ul>
 *   <li>金属材质 / 需镐 / 石级硬度（3.5F, 6.0F）/ 金属声 / 活塞推不动；</li>
 *   <li>{@code noOcclusion()}：模型是子盒子造型件（画不满 16³），不加会让邻居朝本件的面
 *       被错误剔除；</li>
 *   <li>碰撞 / 选择框与视觉模型盒子一致：{@link V5Block} 等按 id 从
 *       {@link com.rog.unit_operations.block.V5Shapes} 取设计盒表，构造时预构建
 *       {@link net.minecraft.world.phys.shapes.VoxelShape} 缓存（facing 旋转 /
 *       折板顶 shape 转角）；</li>
 *   <li>不加 {@code noLootTable()}：挖掉必须掉回自身（掉落表由
 *       {@code 工具/gen_v5_blocks_assets.py} 生成）。</li>
 * </ul>
 *
 * <h2>🔴 IDS 写法与工具解析</h2>
 * <p>与 v4 家族同口径：{@link #IDS} 字符串数组 + {@code for (String id : IDS)} 注册，
 * {@code 工具/check_lang_keys.py} 会把循环变量解析回数组字面量，从而看见全部 291 个 id
 * 并要求两份 lang 的 {@code block.unit_operations.<id>} 键齐全（本批同时补
 * {@code item.unit_operations.<id>}）。改 id 或增删件时，{@link #IDS} 与
 * {@code 工具/gen_v5_blocks_assets.py} 的 {@code IDS} 必须同步（顺序也一致）。
 */
public final class ModV5Blocks {

    private ModV5Blocks() {
    }

    /** 方块注册器。 */
    public static final DeferredRegister.Blocks BLOCKS =
            DeferredRegister.createBlocks(UnitOperations.MODID);

    /** 方块物品注册器。 */
    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    /**
     * 291 个 v5 造型件方块 id（先 kit 35，再 special 256；顺序 = 创造栏 {@code ALL_ITEMS} 顺序）。
     * <p>🔴 与 {@code 工具/gen_v5_blocks_assets.py} 的 {@code IDS} 一一对应。
     */
    /** 291 个 v5 方块 id（顺序 = 生成器 IDS = 创造栏顺序）。 */
    public static final String[] IDS = {
            "v5k_deck",
            "v5k_deck_porcelain",
            "v5k_deck_olive",
            "v5k_deck_graphite",
            "v5k_deck_brick",
            "v5k_column",
            "v5k_column_porcelain",
            "v5k_column_olive",
            "v5k_column_graphite",
            "v5k_column_brick",
            "v5k_truss",
            "v5k_truss_porcelain",
            "v5k_truss_olive",
            "v5k_truss_graphite",
            "v5k_truss_brick",
            "v5k_foldroof",
            "v5k_foldroof_olive",
            "v5k_foldroof_steel",
            "v5k_foldroof_graphite",
            "v5k_foldroof_brick",
            "v5k_vat",
            "v5k_tank",
            "v5k_hopper",
            "v5k_pipe",
            "v5k_valve",
            "v5k_gauge",
            "v5k_pump",
            "v5k_motor",
            "v5k_rail",
            "v5k_carriage",
            "v5k_roller",
            "v5k_chuck",
            "v5k_coil",
            "v5k_electrode",
            "v5k_busbar",
            "v5s_hearth",
            "v5s_ebridge",
            "v5s_xfmr",
            "v5s_chem_weir",
            "v5s_chem_agiv",
            "v5s_chem_hood",
            "v5s_clean_sg",
            "v5s_clean_jp",
            "v5s_clean_lj",
            "v5s_pull_chamber",
            "v5s_seed_head",
            "v5s_crucible_hearth",
            "v5s_dev_weir",
            "v5s_dev_elbow",
            "v5s_dev_spray",
            "v5s_attach_head",
            "v5s_heat_stage",
            "v5s_epoxy_gun",
            "v5s_ep_cell",
            "v5s_ep_hood",
            "v5s_ep_rect",
            "v5s_etch_vessel",
            "v5s_etch_viewport",
            "v5s_etch_slitvalve",
            "v5s_etch_shower",
            "v5s_ox_door",
            "v5s_ox_retort",
            "v5s_ox_flue",
            "v5s_spec_stage",
            "v5s_spec_objective",
            "v5s_spec_boom",
            "v5s_mag_coil",
            "v5s_press_ram",
            "v5s_die_bed",
            "v5s_eb_flange",
            "v5s_eb_column",
            "v5s_eb_gun",
            "v5s_eb_stage",
            "v5s_pkg_crown",
            "v5s_pkg_ram",
            "v5s_pkg_mold",
            "v5s_pkg_pot",
            "v5s_lamhead",
            "v5s_maskstage",
            "v5s_filmcutter",
            "v5s_platen_pad",
            "v5s_carrier_head",
            "v5s_slurry_arm",
            "v5s_swing_arm",
            "v5s_riffle_deck",
            "v5s_scan_gate",
            "v5s_ecc_drive",
            "v5s_diverter",
            "v5s_sp_bowl",
            "v5s_sp_arm",
            "v5s_sp_pivot",
            "v5s_vac_chamber",
            "v5s_sight_port",
            "v5s_magnetron",
            "v5s_asher_drum",
            "v5s_pier_bearing",
            "v5s_probe_card",
            "v5s_test_head",
            "v5s_wafer_stage",
            "v5s_sawhead",
            "v5s_vchuck",
            "v5s_trough",
            "v5s_wire_bonder_stage",
            "v5s_wire_bonder_head",
            "v5s_wire_bonder_spool",
            "v5s_zone_tube",
            "v5s_zone_ring",
            "v5s_zone_door",
            "v5s_conv_exchanger",
            "v5s_cat_bed",
            "v5s_conv_dome",
            "v5s_circ_compressor",
            "v5s_ac_intake",
            "v5s_ac_filter",
            "v5s_ac_fan",
            "v5s_bt_fill_head",
            "v5s_bt_bottle_nest",
            "v5s_bt_gas_manifold",
            "v5s_cbd",
            "v5s_cbe",
            "v5s_fex",
            "v5s_dcl",
            "v5s_qtube",
            "v5s_injector_cap",
            "v5s_load_door",
            "v5s_exhaust_hood",
            "v5s_cyl_rack",
            "v5s_mix_manifold",
            "v5s_mix_buffer",
            "v5s_oz_xfmr",
            "v5s_oz_tube",
            "v5s_oz_cool",
            "v5s_rf_tube_bay",
            "v5s_rf_hearth_bay",
            "v5s_rf_header",
            "v5s_rf_flue",
            "v5s_lv_feeder",
            "v5s_lv_agit",
            "v5s_lv_weir",
            "v5s_crucible",
            "v5s_launder",
            "v5s_mold_tray",
            "v5s_power_cab",
            "v5s_kiln_shell",
            "v5s_riding_ring",
            "v5s_feed_hood",
            "v5s_burner_hood",
            "v5s_sf_shell",
            "v5s_sf_door",
            "v5s_sf_chamber",
            "v5s_sf_tray",
            "v5s_vac_shell",
            "v5s_cu_crucible",
            "v5s_arc_viewport",
            "v5s_electrode_head",
            "v5s_lathe_bed",
            "v5s_lathe_headstock",
            "v5s_lathe_chuck",
            "v5s_lathe_carriage",
            "v5s_lathe_tailstock",
            "v5s_mill_column",
            "v5s_mill_table",
            "v5s_mill_spindle",
            "v5s_mill_knee",
            "v5s_mill_overarm",
            "v5s_mill_feedbox",
            "v5s_as_chamber",
            "v5s_as_hotface",
            "v5s_as_anvil",
            "v5s_as_ram",
            "v5s_as_crown",
            "v5s_as_coil",
            "v5s_as_emitter",
            "v5s_as_capbank",
            "v5s_as_actuator",
            "v5s_as_feed_lock",
            "v5s_as_quench_tray",
            "v5s_as_plinth",
            "v5s_as_foot",
            "v5s_as_fieldring",
            "v5s_bfg_hearth",
            "v5s_bfg_mouth",
            "v5s_bfg_hood",
            "v5s_bfg_chimney",
            "v5s_bfg_bellows",
            "v5s_bfg_plinth",
            "v5s_bfg_anvil",
            "v5s_bfg_frame",
            "v5s_bfg_beam",
            "v5s_bfg_hammer",
            "v5s_bfg_stock",
            "v5s_bfg_rack",
            "v5s_bfg_quench",
            "v5s_bfg_armor",
            "v5s_bfg_dais",
            "v5s_bfg_foot",
            "v5s_bf_heater",
            "v5s_bf_melt_hearth",
            "v5s_bf_tap_hole",
            "v5s_bf_flue_stack",
            "v5s_bf_flue_crown",
            "v5s_bf_infusion_chamber",
            "v5s_bf_infusion_hatch",
            "v5s_bf_vacuum_lock",
            "v5s_bf_launder",
            "v5s_bf_pour_spout",
            "v5s_bf_mold_tray",
            "v5s_bf_pour_mold",
            "v5s_bf_runout_table",
            "v5s_bf_distillate_tank",
            "v5s_bf_plinth",
            "v5s_bf_foot",
            "v5s_mr_resonance_chamber",
            "v5s_mr_service_hatch",
            "v5s_mr_cradle",
            "v5s_mr_field_ring",
            "v5s_mr_field_coil",
            "v5s_mr_field_crown",
            "v5s_mr_laser_head",
            "v5s_mr_focuser",
            "v5s_mr_gas_manifold",
            "v5s_mr_capacitor",
            "v5s_mr_sample_lock",
            "v5s_mr_heat_sink",
            "v5s_mr_field_tuner",
            "v5s_mr_plinth",
            "v5s_mr_foot",
            "v5s_sc_compression_chamber",
            "v5s_sc_hatch",
            "v5s_sc_sink",
            "v5s_sc_fold_ring",
            "v5s_sc_fold_corner",
            "v5s_sc_pylon",
            "v5s_sc_cap",
            "v5s_sc_ram",
            "v5s_sc_crown",
            "v5s_sc_field_bank",
            "v5s_sc_conduit",
            "v5s_sc_cargo_dock",
            "v5s_sc_injector",
            "v5s_sc_plinth",
            "v5s_sc_foot",
            "v5s_vd_plinth",
            "v5s_vd_foot",
            "v5s_vd_base_skirt",
            "v5s_vd_reboiler",
            "v5s_vd_tray_column",
            "v5s_vd_manway_section",
            "v5s_vd_feed_preheater",
            "v5s_vd_condenser",
            "v5s_vd_reflux",
            "v5s_vd_reflux_drum",
            "v5s_vd_top_hood",
            "v5s_vd_vent",
            "v5s_vd_ladder",
            "v5s_vd_platform",
            "v5s_vd_feed_riser",
            "v5s_vd_feed_elbow",
            "v5s_fp_head",
            "v5s_fp_pack",
            "v5s_fp_ram",
            "v5s_tpu_brick_plinth",
            "v5s_tpu_brick_cornice",
            "v5s_tpu_boiler_shell",
            "v5s_tpu_firebox_door",
            "v5s_tpu_turbine_hall",
            "v5s_tpu_generator",
            "v5s_tpu_chimney",
            "v5s_tpu_chimney_cap",
            "v5s_tpu_switchgear",
            "v5s_tpu_pipe",
            "v5s_tpu_roof",
            "v5s_tpu_roof_plain",
            "v5s_fcp_stack",
            "v5s_fcp_stack_top",
            "v5s_fcp_humidifier",
            "v5s_fcp_separator",
            "v5s_fcp_inverter",
            "v5s_fcp_h2_tank",
            "v5s_fcp_o2_tank",
            "v5s_fcp_cooling_fan",
            "v5s_fcp_tank_cap",
            "v5s_fcp_radiator",
            "v5s_fcp_regulator",
            "v5s_fcp_exhaust",
            "v5s_fcp_water_tank",
            "v5s_fcp_dc_box",
            "v5s_fcp_compressor",
            "v5s_spv_panel",
            "v5s_spv_panel_end",
            "v5s_spv_trestle"
    };

    /** 130 个可连纹方块（有朝向连纹 113 + 折板顶 5 + 终局拼形 12；全部均带 facing）。 */
    public static final Set<String> CONNECTED_IDS = Set.of(
            "v5k_deck",
            "v5k_deck_porcelain",
            "v5k_deck_olive",
            "v5k_deck_graphite",
            "v5k_deck_brick",
            "v5k_truss",
            "v5k_truss_porcelain",
            "v5k_truss_olive",
            "v5k_truss_graphite",
            "v5k_truss_brick",
            "v5k_foldroof",
            "v5k_foldroof_olive",
            "v5k_foldroof_steel",
            "v5k_foldroof_graphite",
            "v5k_foldroof_brick",
            "v5k_vat",
            "v5k_pipe",
            "v5k_valve",
            "v5k_rail",
            "v5k_roller",
            "v5k_coil",
            "v5k_busbar",
            "v5s_hearth",
            "v5s_ebridge",
            "v5s_chem_weir",
            "v5s_chem_agiv",
            "v5s_clean_sg",
            "v5s_clean_jp",
            "v5s_clean_lj",
            "v5s_pull_chamber",
            "v5s_seed_head",
            "v5s_dev_spray",
            "v5s_ep_cell",
            "v5s_ep_rect",
            "v5s_etch_vessel",
            "v5s_etch_slitvalve",
            "v5s_spec_boom",
            "v5s_mag_coil",
            "v5s_pkg_crown",
            "v5s_platen_pad",
            "v5s_carrier_head",
            "v5s_slurry_arm",
            "v5s_swing_arm",
            "v5s_riffle_deck",
            "v5s_sp_bowl",
            "v5s_sp_arm",
            "v5s_sp_pivot",
            "v5s_vac_chamber",
            "v5s_asher_drum",
            "v5s_wire_bonder_stage",
            "v5s_zone_tube",
            "v5s_cbe",
            "v5s_fex",
            "v5s_dcl",
            "v5s_qtube",
            "v5s_bt_fill_head",
            "v5s_bt_bottle_nest",
            "v5s_bt_gas_manifold",
            "v5s_lv_feeder",
            "v5s_lv_agit",
            "v5s_lv_weir",
            "v5s_mold_tray",
            "v5s_kiln_shell",
            "v5s_sf_shell",
            "v5s_vac_shell",
            "v5s_cu_crucible",
            "v5s_lathe_bed",
            "v5s_mill_column",
            "v5s_mill_table",
            "v5s_mill_overarm",
            "v5s_as_chamber",
            "v5s_as_anvil",
            "v5s_as_ram",
            "v5s_as_crown",
            "v5s_as_coil",
            "v5s_as_emitter",
            "v5s_as_capbank",
            "v5s_as_actuator",
            "v5s_as_feed_lock",
            "v5s_as_quench_tray",
            "v5s_as_plinth",
            "v5s_as_foot",
            "v5s_as_fieldring",
            "v5s_bfg_hearth",
            "v5s_bfg_hood",
            "v5s_bfg_chimney",
            "v5s_bfg_bellows",
            "v5s_bfg_plinth",
            "v5s_bfg_frame",
            "v5s_bfg_beam",
            "v5s_bfg_stock",
            "v5s_bfg_rack",
            "v5s_bfg_quench",
            "v5s_bfg_dais",
            "v5s_bfg_foot",
            "v5s_bf_heater",
            "v5s_bf_melt_hearth",
            "v5s_bf_flue_stack",
            "v5s_bf_infusion_chamber",
            "v5s_bf_infusion_hatch",
            "v5s_bf_mold_tray",
            "v5s_bf_pour_mold",
            "v5s_bf_runout_table",
            "v5s_bf_distillate_tank",
            "v5s_bf_plinth",
            "v5s_bf_foot",
            "v5s_mr_resonance_chamber",
            "v5s_mr_cradle",
            "v5s_mr_field_ring",
            "v5s_mr_plinth",
            "v5s_mr_foot",
            "v5s_sc_compression_chamber",
            "v5s_sc_fold_ring",
            "v5s_sc_field_bank",
            "v5s_sc_conduit",
            "v5s_sc_cargo_dock",
            "v5s_sc_plinth",
            "v5s_sc_foot",
            "v5s_vd_plinth",
            "v5s_vd_foot",
            "v5s_vd_base_skirt",
            "v5s_vd_reboiler",
            "v5s_vd_tray_column",
            "v5s_vd_manway_section",
            "v5s_vd_condenser",
            "v5s_vd_reflux",
            "v5s_vd_top_hood",
            "v5s_vd_ladder",
            "v5s_vd_feed_riser",
            "v5s_fp_pack",
            "v5s_tpu_brick_plinth",
            "v5s_tpu_chimney");

    /**
     * 291 个有朝向的方块（2026-12-28 起 v5 全部件 facing="4"：有向单态 155 + 有向连纹 113
     * + 折板顶 5 + 拼形 15）→ V5FacingBlock / V5FacingConnectedBlock / V5FoldRoofBlock /
     * V5SpecialShapeBlock.Facing。等价于 {@link #IDS} 全集（{@code Set.of(IDS)}，不会再漂移）。
     */
    public static final Set<String> FACING_IDS = Set.of(IDS);

    /**
     * 5 个折板顶 id（v5k_foldroof × 5 饰面）→ {@link V5FoldRoofBlock}
     * （在 facing + 6 连纹之上多一个 {@code shape} 转角形状属性；1280 变体 / 件）。
     */
    public static final Set<String> FOLDROOF_IDS = Set.of(
            "v5k_foldroof",
            "v5k_foldroof_olive",
            "v5k_foldroof_steel",
            "v5k_foldroof_graphite",
            "v5k_foldroof_brick");

    /**
     * 15 个「邻接自动拼形」件（parts.py 带 shape_boxes：终局奇观 12 件基座 + 火力发电 3 件烟囱 chm/chc + 基座 bpl）
     * → 全部走 {@link V5SpecialShapeBlock.Facing}（facing="4"，256 态 / 件）。形状 / 旋转由
     * 6 个 conn 布尔推导（无新属性）。
     */
    public static final Set<String> SPECIAL_SHAPE_IDS = Set.of(
            "v5s_as_plinth",
            "v5s_as_foot",
            "v5s_bfg_dais",
            "v5s_bfg_foot",
            "v5s_bf_plinth",
            "v5s_bf_foot",
            "v5s_mr_plinth",
            "v5s_mr_foot",
            "v5s_sc_plinth",
            "v5s_sc_foot",
            "v5s_vd_plinth",
            "v5s_vd_foot",
            "v5s_tpu_chimney",
            "v5s_tpu_chimney_cap",
            "v5s_tpu_brick_plinth");

    /** 全部 291 个方块（顺序 = {@link #IDS}）。 */
    public static final List<DeferredBlock<?>> ALL_BLOCKS = new ArrayList<>();

    /** 全部 291 个方块物品（顺序 = {@link #IDS}）。 */
    public static final List<DeferredItem<?>> ALL_ITEMS = new ArrayList<>();

    static {
        for (String id : IDS) {
            DeferredBlock<Block> block = BLOCKS.register(id, () -> createBlock(id));
            ALL_BLOCKS.add(block);
            ALL_ITEMS.add(ITEMS.registerSimpleBlockItem(id, block));
        }
    }

    /**
     * 按 id 造方块实例：终局拼形件（conn 推导 shape）→ {@link V5SpecialShapeBlock}[.Facing]；折板顶（朝向 + 连纹 + shape）→ {@link V5FoldRoofBlock}；
     * 其余连纹 + 朝向 → {@link V5FacingConnectedBlock}；连纹 →
     * {@link V5ConnectedBlock}；朝向 → {@link V5FacingBlock}；其余 → {@link V5Block}。
     * <p>每个实例都把自己的 {@code id} 传进构造器，由构造器从
     * {@link com.rog.unit_operations.block.V5Shapes} 查模型盒表并预构建形状缓存
     * （碰撞 / 选择框与视觉模型一致）。
     *
     * @param id 方块 id（来自 {@link #IDS}）
     * @return 新方块实例（deferred supplier 每次注册调用一次）
     */
    private static Block createBlock(String id) {
        boolean connected = CONNECTED_IDS.contains(id);
        boolean facing = FACING_IDS.contains(id);
        if (SPECIAL_SHAPE_IDS.contains(id)) {
            return facing
                    ? new V5SpecialShapeBlock.Facing(properties(), id)
                    : new V5SpecialShapeBlock(properties(), id);
        }
        if (FOLDROOF_IDS.contains(id)) {
            return new V5FoldRoofBlock(properties(), id);
        }
        if (connected && facing) {
            return new V5FacingConnectedBlock(properties(), id);
        }
        if (connected) {
            return new V5ConnectedBlock(properties(), id);
        }
        if (facing) {
            return new V5FacingBlock(properties(), id);
        }
        return new V5Block(properties(), id);
    }

    /**
     * v5 造型件方块属性。
     * <p>与 v4 同口径：金属 / 需镐 / 石级硬度（3.5F, 6.0F）/ 金属声 / 活塞推不动；
     * 因模型是轴对齐子盒子造型件，加 {@code noOcclusion()}。
     */
    private static BlockBehaviour.Properties properties() {
        return BlockBehaviour.Properties.of()
                .mapColor(MapColor.METAL)
                .strength(3.5F, 6.0F)
                .requiresCorrectToolForDrops()
                .sound(SoundType.METAL)
                .pushReaction(PushReaction.BLOCK)
                .noOcclusion();
    }

    /** @return 不可变的方块列表（自测 / 创造页用） */
    public static List<DeferredBlock<?>> blocks() {
        return Collections.unmodifiableList(ALL_BLOCKS);
    }

    /** @return 不可变的物品列表（创造页用） */
    public static List<DeferredItem<?>> items() {
        return Collections.unmodifiableList(ALL_ITEMS);
    }

    /**
     * 按 id 取方块物品句柄（创造页图标 / 自测用）。
     *
     * @param id {@link #IDS} 之一
     * @return 对应的方块物品注册句柄
     * @throws IllegalArgumentException id 不在 {@link #IDS} 里
     */
    public static DeferredItem<?> item(String id) {
        for (int i = 0; i < IDS.length; i++) {
            if (IDS[i].equals(id)) {
                return ALL_ITEMS.get(i);
            }
        }
        throw new IllegalArgumentException("未知的 v5 造型件方块 id: " + id);
    }

    /**
     * 挂到 mod 总线上（由 {@link UnitOperations} 构造调用一次）。
     *
     * @param bus mod 事件总线
     */
    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
        ITEMS.register(bus);
    }
}

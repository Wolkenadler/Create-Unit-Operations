# -*- coding: utf-8 -*-
"""44 台中控台主体色真值（2026-12-30；2026-12-31 移除 bedrock_forge 后 46 → 45，金属链优化移除 melting_furnace 后 45 → 44）。

来源：各机器预览 预览/*/_work/<mid>/out/<mid>_main.png 的主色采样（排除背景），
并对 machine.json palette 描述里明确写「主色/主饰面」与采样不一致的机器按描述主材覆盖。
BODY_COLORS[mid] = (主色 #rrggbb, 来源说明)
"""

BODY_COLORS = {
    'arc_furnace': ('#7a4630', '砖红耐火炉壁（machine.json 主饰面 brick；预览采样次主 #6c4129）'),
    'zone_refiner': ('#928b77', '暖瓷搪瓷（machine.json 主色 porcelain 实心机壳；采样 #928b77）'),
    'crystal_puller': ('#a3a89b', '预览 crystal_puller_main.png 主色采样（排除背景）'),
    'wafer_saw': ('#687380', '预览 wafer_saw_main.png 主色采样（排除背景）'),
    'polisher': ('#4f5862', '预览 polisher_main.png 主色采样（排除背景）'),
    'clean_station': ('#64675f', '预览 clean_station_main.png 主色采样（排除背景）'),
    'furnace_station': ('#a49c84', '暖瓷搪瓷（machine.json 主饰面 porcelain 炉体四壁）'),
    'spin_coater': ('#928b77', '预览 spin_coater_main.png 主色采样（排除背景）'),
    'develop_station': ('#5a5d53', '预览 develop_station_main.png 主色采样（排除背景）'),
    'etch_station': ('#4f5862', '预览 etch_station_main.png 主色采样（排除背景）'),
    'strip_station': ('#98917c', '预览 strip_station_main.png 主色采样（排除背景）'),
    'inspect_station': ('#928b77', '预览 inspect_station_main.png 主色采样（排除背景）'),
    'mask_writer': ('#b5ac92', '暖瓷搪瓷（machine.json 主色 porcelain 实心机壳；采样 #beb59b）'),
    'sputter_station': ('#64675f', '预览 sputter_station_main.png 主色采样（排除背景）'),
    'pellicle_station': ('#928b77', '预览 pellicle_station_main.png 主色采样（排除背景）'),
    'die_attacher': ('#928b77', '预览 die_attacher_main.png 主色采样（排除背景）'),
    'wire_bonder': ('#798695', '预览 wire_bonder_main.png 主色采样（排除背景）'),
    'package_station': ('#687380', '预览 package_station_main.png 主色采样（排除背景）'),
    'tester': ('#928b77', '预览 tester_main.png 主色采样（排除背景）'),
    'sorting_table': ('#7a7f74', '预览 sorting_table_main.png 主色采样（排除背景）'),
    'magnetic_press': ('#4f5862', '预览 magnetic_press_main.png 主色采样（排除背景）'),
    'cryo_air_tower': ('#a49c84', '预览 cryo_air_tower_main.png 主色采样（排除背景）'),
    'ammonia_synthesis_tower': ('#a49c84', '暖瓷搪瓷（machine.json 主色 porcelain 塔壳地台；采样 #a49c84）'),
    'steam_reformer': ('#5a5d53', '橄榄灰（machine.json 主色 olive 实心壳墙；采样 #5a5d53）'),
    'ozone_generator': ('#928b77', '预览 ozone_generator_main.png 主色采样（排除背景）'),
    'cvd_furnace': ('#687380', '预览 cvd_furnace_main.png 主色采样（排除背景）'),
    'gas_mixer': ('#64675f', '预览 gas_mixer_main.png 主色采样（排除背景）'),
    'atmosphere_collector': ('#64675f', '预览 atmosphere_collector_main.png 主色采样（排除背景）'),
    'bottling_station': ('#6c4129', '预览 bottling_station_main.png 主色采样（排除背景）'),
    'filter_press': ('#7b8076', '预览 filter_press_main.png 主色采样（排除背景）'),
    'roasting_kiln': ('#64675f', '预览 roasting_kiln_main.png 主色采样（排除背景）'),
    'vacuum_arc_furnace': ('#5e6159', '预览 vacuum_arc_furnace_main.png 主色采样（排除背景）'),
    'sintering_furnace': ('#6c4129', '预览 sintering_furnace_main.png 主色采样（排除背景）'),
    'leaching_vat': ('#5a5d53', '预览 leaching_vat_main.png 主色采样（排除背景）'),
    'lathe': ('#64675f', '钢灰（machine.json 主色 steel 床身/地台；采样钢灰 #64675f）'),
    'machine_tool': ('#687380', '预览 machine_tool_main.png 主色采样（排除背景）'),
    'aggregation_field': ('#3c6152', '低饱和工业机床绿（machine.json 主壳自定 7 档 #22352f..#b6d4c6）'),
    'molecular_reassembler': ('#928b77', '预览 molecular_reassembler_main.png 主色采样（排除背景）'),
    'void_distillation_tower': ('#31465c', '工业藏青/深钢蓝灰（machine.json 主壳自定 7 档 #1e2a38..#a8bccb）'),
    'bedrock_foundry': ('#633a26', '耐火砖红（machine.json 主壳 brick FB #3f221c..#b8705c）'),
    'spatial_compressor': ('#4a545e', '冷轧钢灰（machine.json 主色 CS 7 档 #2e353c..#a9b3bb）'),
    'thermal_power_unit': ('#7c4335', '原版红砖墙（machine.json 主色红砖占 70% 外露面；采样 #60352a/#7c4335）'),
    'fuel_cell_plant': ('#9f947b', '预览 fuel_cell_plant_main.png 主色采样（排除背景）'),
    'solar_pv_plant': ('#2a5873', '深蓝光伏玻璃（machine.json 主色 v5 gblue；预览采样主色 #2a5873）'),
# ── 两池终端（不在 44 台 machine_console_* 目录内；2026-12-30 池终端 R2 clean-only 并入）──
    'chemistry_pool_terminal': ('#8fa58c', '鼠尾草绿搪瓷（预览/池终端贴图重置-R2-20261230/designs.py BODY_HEX；clean 派生壳色 #c4cec1）'),
    'electrolysis_pool_terminal': ('#7d92a8', '钢蓝搪瓷（预览/池终端贴图重置-R2-20261230/designs.py BODY_HEX；clean 派生壳色 #bcc6cd）'),
}

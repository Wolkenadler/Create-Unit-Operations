# 收尾整合 3 状态（2026-12-30）

> 合并两路并行改动（计算机数据接线柱/数据线重做 + 配方绕路 9 条改回标准框架），合并自测断言、文案最小同步、全量构建自证、更新汇报 HTML。
> 未部署到 mods/、未 commit；jar 留在 `build/libs/unit_operations-1.0.0.jar`。

## 1. 构建 / 自测

- `bash 工具/构建并自证.sh`：**BUILD SUCCESSFUL**（:compileJava / :processResources / :jar 三条真执行）+ 自测 **16212 条断言，0 处失败**。日志 `build_selftest_20261230_final3.log`。
- 盘面：模型 7373（block 6581 + item 792）/ blockstate 504 / 配方 886 / 研究树 63 节点 · 376 门禁 · 185 边 / lang block.* 504 + item.* 335 ×2 份。

## 2. 自测修改（UnitOperationsSelfTest.java）

- 全局：模型总数 7371→7373（9 处），blockstate 503→504（9 处）。
- 第 97 组：`fab_saw_ingot` → create:cutting（processing_time 160、results 硅片 count 8 + 籽晶）；`fab_fused_silica` → minecraft:blasting（cookingtime 200、quartz_block → fused_silica）。
- 第 106 组：`rock_salt_solution` → create:mixing 无热（neoforge:single 水 1000、sodium_chloride_solution 1000、100 刻）。
- 第 108 组：`ore_solder_alloy` → create:mixing + heat_requirement heated（100 刻）。
- 第 114 组：`ndfeb_powder` → create:milling（200 刻）；文案改「magnetic_press_ndfeb 改为 create:compacting」。
- 第 123 组：`magnetic_press_ndfeb.json` 改断言 create:compacting；JSON 数值驱动用例改为固定 16 RPM / 60 刻（MagneticPressProcess 工具仍钉）。
- 第 137 组：countCreateMixing 23→28。
- 第 138 组：owned 白名单加 8 条（DETOUR 8 条）→ tp 323 / console 44 / chip 9 不变；**chemPoolCnt 6→5**（rock_salt_solution 迁出后掉出化学池计数）。
- 第 143 组：chemPoolFiles 79→75。
- 第 155 组：冶金 machine_recipe 53→51（10/9/6/14/12）。
- 第 156 组：`chem_pool_coolant` → create:mixing + heated（neoforge:single 水 1000 / 磷酸 250、methanol、coolant 1000）。
- 第 159 组：蓝图断言改 `unit_operations:data_connector` / 仅 facing / 无 createaddition:connector / 无 mode / 无 variant；新增 data_connector 注册（DataConnectorBlock + ModComputerBlocks + TerminalNetworkState.DATA_CONNECTOR_ID/isConnectorId）、资产（blockstate/模型/物品模型/6 贴图/data loot/craft_data_connector 配方）、lang 3 键、3 个真 bug 锚点（nodes.putAll(discover…)、stillConnector、HEIGHT_PX/LEGACY_CA_HEIGHT_PX）。

## 3. 文案最小同步

- `工具/gen_machining_lang.py`：manual.machine_tool.l7 中英 —— 冷却液改「Create 加热搅拌 chem_pool_coolant 产出」。
- `工具/gen_metallurgy_lang.py`：EN_NODE / ZH_JEI / EN_JEI 的 melting_furnace（10→9 条、去焊锡改 Create 加热搅拌）、sintering_furnace（4→14 条、去氢破碎、钕铁硼粉改 Create 磨石）；EN_EXTRA_NODE chemical_engineering 改 75 条口径。
- `工具/research_tree_data.py`：chemical_engineering / magnetic_press / sorting_table / wafer_saw / furnace_station / melting_furnace / sintering_furnace 节点 desc 同步新框架。
- 直接同步 `lang/zh_cn.json` / `en_us.json`：4 个节点 `research_node.*.desc`（与 research_tree.json 逐字一致）+ 4 个 `jei.unit_operations.info.{magnetic_press,wafer_saw,furnace_station,sorting_table}.1`。
- 重跑 gen_research_tree.py / gen_research_ui_assets.py / gen_metallurgy_lang.py / gen_machining_lang.py 幂等（第 2 次 0 变更；research_tree.json md5 6cfd8dbd…）。

## 4. 检查结果（全通过）

check_blockstates（504）、check_model_faces（7373）、check_model_uv --quiet（7373）、check_model_solid --all（无穿模/共面）、check_lang_keys（504 方块 + 335 物品 ×2）、check_energy_sink --selftest（11/11）与主检查（389 文件）、audit.py（886 配方；未知/越界/comp/重复/语言/格式/物料冲突 全 0；未入树自有类型 10）、conflict_audit（工作盆真子集安全 53 / 真冲突 0）、reachability（blocked 0 / stalled {} / 63-63 / unreachable 0）、check_src_jar_sync（21210 文件 0 分叉）、check_blueprint_installer（6+2 全过）、check_deck_symmetry、check_special_foundation_symmetry、check_machine_conn_symmetry、check_v5_conn_facing、check_gas_pipe_uv / zfight、check_gas_smart_pipe_filter（7/7）、check_smart_pipe_filter（9/9）、check_fab_recipes（8/8）、check_design84_recipes（0 问题）、check_gas_pump_arrow --inject-all（56/56）、check_dark_cavity + --selftest（19/19）、check_gas_pump_faces（6/6）/motion/reverse（7/7）、gen_blueprint_computer.py 幂等（md5 c4c6e27f…）、gen_computer_connector_assets.py 幂等。

## 5. 汇报 HTML

- `预览/本轮改动汇报-20261230/gen_report.py` 追加第 26、27 节，并更新头部统计（16,212 断言 / 886 配方 / 376 门禁 / 7,373 模型 · 504 blockstate）；重生成两次 md5 一致（15f5df65…）。

## 6. 剩余待定项

1. `magnetic_press` 当前 0 条配方（机器 / 中控台 / 研究节点 / 蓝图保留，待补新功能或后续正式退役）。
2. 预览脚本（gen_machine_gui_preview / gen_fab_route_preview / gen_re_preview / gen_rock_preview / gen_natural_preview）非数据包真值，未同步新文案。
3. 冶金节点英文译文为最小同步（保持非空，未逐字对齐中文新口径）。
4. 旧 `MagneticPressRecipe` / `MagneticPressProcess` Java 类型仍保留（自测第 123 组仍钉纯工具行为）。

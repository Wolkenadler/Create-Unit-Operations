# 气体管网重置 v2 · 实装口径（已拍板，所有实现子 agent 必须遵守）

> 2026-12-27 用户「可以」批准按 v2 方案实装。方案 §13 未决问题按以下口径执行；与方案正文冲突时以本文件为准。

1. **分离塔配方**：8 条（空气 4：`gas_cryo_extract_{nitrogen,oxygen,argon,carbon_dioxide}` + 氯碱 2 + 电解水 2：`gas_cryo_extract_chlorine` / `_hydrogen` / `_oxygen_water` / `_hydrogen_water`）；数值照方案 §6.2。原 `gas_air_liquefy.json` 删除；`atmosphere_collector` 的 `gas_air_collect.json` 不动。
2. **电解源余气**：写「另一组分纯气」（氯碱：Cl₂ 2000 + H₂ 2000；电解水：O₂ 1332 + H₂ 2668），不用 mixed_gas 1000‰。
3. **灌装台研究节点**：进研究树。节点 id `bottling_station`，分支 `gas`，rank 1（P1），前置 `['basic_computing']`，样件物品 `unit_operations:gas_bottle`，机器 `bottling_station`，门禁含 `craft_machine_console_bottling_station` + 38 条灌装台配方。门禁总数 **194 = 专有 159 + 中控台 28 + 芯片 7**；节点 **36**（起点 1 + 研究 35）。成本按 rank 1（4 卡 / 4000 FE / 45 s），总成本按新节点重算（`gen_research_tree.py` 元组同步）。
4. **收集室 / 泵压力**：照 Create，**无泵不流动**；删 `GasChamberBlockEntity` 的 `GasPressureSource`（不再「有气就推」）。
5. **输运件撤 `GAS_HANDLER`**：管 / 阀 / 泵 / 智能气体管不交 `GasHandlers.GAS_HANDLER`（只有端点交：罐、收集室、机器 GAS 口、灌装台等）。
6. **开放管口**：只放散（`GasFlowSource.OpenEnd`）+ 不吸大气 + 无泵不自漏；保留旧判据（封口臂 / 真末端 / 装置不漏）。
7. **智能管过滤口径**：纯气按流体 id **精确匹配**（不匹配含该成分的 mixed_gas）；`mixed_gas` 放行任意 comp；无过滤放行一切。不做「含成分放行」开关、不做止回阀。
8. **异流同管**：清流（不混合、不损耗），可加粒子/提示（可选）。
9. **泵流量**：照 Create 口径 `max(1, pressure / 2) mB/t`（32 RPM ≈ 16 mB/t）；新增纯类 `GasPumpPressure` 承载公式。
10. **灌装台进气**：沿用 `planGasConsume`（允许混合气抽纯灌纯瓶）。
11. **显示名**：`cryo_air_tower` 中文名保留「深冷空分塔」（描述/门禁文案改为通用分离用途，含氯/氢）；英文保留 Cryo Air Separation Tower 或改「Separation Tower」统一由实现 agent 取一致文案即可。
12. **灌装台**：机器 id `bottling_station`，中控台 `machine_console_bottling_station`，蓝图 `灌装台蓝图.nbt`；外形/布局/端口/贴图严格照 `预览/新一系-气体-20261227/_work/bottling_station/` 设计（5×4×3，砖红，6 端口含 FE/STRESS：K:S(2,0,2) · IN:S(0,0,2) · OUT:S(4,0,2) · FE:W(0,0,0) · GAS:N(2,0,0) · STRESS:E(4,0,0)）。
13. **`gas_chamber` 右键灌瓶分支**：删除（手持气瓶只搬运，灌装台接管）。
14. **mineable/pickaxe**：本轮把气体线保留件（gas_pipe / gas_valve / gas_pump / gas_tank / gas_chamber）+ `gas_smart_pipe` + `bottling_station` + 新专属件（若需要）补进标签；v4 / v5 等其它大面不动。
15. **`gas_mixer` 美术**：模型/贴图不改，只改说明文案（JEI / 手册 / 研究节点描述）。
16. **`GasPumpPressure`**：新增纯类（Create 泵压公式），可离线自测。
17. **🔴 储气罐重置（用户追加）**：`gas_tank` 从「保留不动」改为**重置** —— 合并逻辑保留（照 Create ConnectivityHandler：方形底 1..3 宽、高 ≤32、每格 4000 mB、同成分才合并），方块外观/模型/贴图换新一系风格（旧 `gas_tank_t1.png` 弃用）；新视觉由储气罐设计子 agent 输出到 `预览/气体管网重置-20261227/储气罐-重置/`，实装期接入并同步 blockstate / 自测模型计数。
18. **退役 4 件**：`gas_port`、`gas_drain`、`gas_separator`（含滑块 UI / `GasSeparatorScreen` 等；数学部分如仍需保留则移入纯类 `GasMixture`）、`gas_bottle_block` —— 从 jar 彻底删除并清理引用/配方/lang/自测/检查脚本；`gas_port` 作材料的 3 处替换：`craft_machine_console_gas_mixer`（key A → `unit_operations:gas_valve`）、`craft_machine_gas_port`（key G → `unit_operations:gas_pipe`）、`craft_gas_port` 随件删除。
19. **混配器 5 条**：改 `inputs.gases`（N₂ 1000+H₂ 3000 / CO₂ 1000+H₂ 3000 / SiH₄ 1000+NH₃ 3000 / SiH₄ 1000+O₂ 1000 / CO 1000+H₂ 2000），输出不变。
20. **`MachineRecipe` 扩展**：照方案 §7（`ItemOut` 加 `fluid/amount/comp`；`ItemSpec` 加 `bottle_empty`；`outputs.gases` 的 mixed_gas 无 comp 仅当输入有 `bottle_fluid=mixed_gas` 满瓶；BE `carriedGas`）；灌装台 38 条配方。
21. **隔离铁律**：不继承/不修改 Create 类；不登记 `Capabilities.FluidHandler.BLOCK`；气体网络只查 `GasHandlers.GAS_HANDLER`；Create 的 `FluidPropagator`/`FluidTransportBehaviour` 等一概不碰。
22. **本轮范围外**：v4/v5 其它方块镐标签大面、`SmartPipeFilterFluids`（Create 智能流体管给 4 种液体用，保留）、其它系统不改。

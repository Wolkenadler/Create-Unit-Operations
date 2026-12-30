# 配方审计改动落地状态（2026-12-30 · 第二棒）

> 范围：按审计报告实施配方/显示名/说明改造；**未改 `UnitOperationsSelfTest.java`、未跑 gradle/构建/部署、未 commit**。
> 所有生成器已幂等复跑（0 写入）。

## 1. 改动总表

### 1.1 四组「同料同产只换机器」去重

| 产物 | 保留（唯一产出） | 删除 | 生成器/真值源 |
|---|---|---|---|
| 钨锭 `tungsten_ingot` | `metal_tungsten_ingot_vacuum`（vacuum_arc_furnace，160 刻 · 19200 FE · 64 SU · 高温，`tungsten_powder×2`） | `metal_tungsten_ingot`（melting_furnace） | `工具/gen_metallurgy_recipes.py`（melting 循环删 2 项；断言 39→37）；删 JSON |
| 钼锭 `molybdenum_ingot` | `sinter_molybdenum`（sintering_furnace，160 刻 · 19200 FE · 48 SU · 高温，`molybdenum_powder×2`） | `metal_molybdenum_ingot`（melting_furnace） | 同上 |
| 镍基高温合金 `nickel_superalloy_ingot` | `metal_superalloy_ingot`（vacuum_arc_furnace，160 刻 · 19200 FE · 64 SU · 高温，2 镍+铬+铁+钨 → ×2） | `alloy_nickel_superalloy`（create:mixing heated） | 无现行生成器（旧真值 `工具/phase30a_design.json` 仅归档）；直接删 JSON |
| 石墨电极 `graphite_electrode` | `sinter_graphite_electrode`（sintering_furnace，160 刻 · 19200 FE · 48 SU · 高温，`graphite_powder×2 + refractory_clay`） | `rock_graphite_electrode`（create:compacting heated） | 无现行生成器；直接删 JSON |

**删除石墨电极压实路线时解开的 P0 自锁（必要连带，均改吃 `graphite_powder` = 石墨片岩粉碎零研究可得）**
删除 `rock_graphite_electrode` 后，`graphite_electrode` 只由真空烧结炉产出，但下列零研究 / 建炉必需件原本吃 `graphite_electrode`，形成「要建烧结炉先要石墨电极、要石墨电极先要烧结炉」死锁（reachability 曾 293 条 blocked / 402 不可达）；已同步改为 `graphite_powder`（产物/效果不变，仅解环）：
- `craft_v4_crucible`（坩埚内衬，供电弧炉/熔铸炉/蒸汽重整/区域熔炼中控台）
- `craft_machine_console_arc_furnace`（X 特征料；`工具/console_craft_defs.py` → `工具/gen_console_recipes.py`）
- `craft_electrolysis_pool_terminal`（M 特征料）
- `craft_v5k_electrode`、`craft_v5s_ep_cell`、`craft_v5s_sf_chamber`（`工具/gen_v5_recipes.py`）
> 其余仍吃 `graphite_electrode` 的 40+ 条终局/后期结构件与中控台（steam_reformer / cvd / thermal / fuel_cell / v5s_as_* / v5s_bfg_* 等）不动，由烧结炉产出后正常供应。
> 研究树：`melting_furnace` 节点自动少 2 条解锁（`metal_tungsten_ingot` / `metal_molybdenum_ingot`）；`工具/gen_research_tree.py` 期望计数 378/325 → 376/323，`工具/research_tree_data.py` 节点 desc 与 `工具/gen_metallurgy_lang.py` 的 melting_furnace 节点/JEI 文案同步为「10 条机器配方」并说明钼/钨归属。

### 1.2 机械动力粉碎粗矿死物品
- `data/c/tags/item/raw_materials/{tin,lead,nickel}.json` 改为 `{"replace": false, "values": []}`（与上一轮 `c:ores/{tin,lead,nickel}` 让位同法）→ Create 条件配方 `create:crushing/raw_{tin,lead,nickel}`（`not tag_empty`）不激活，不再产 `create:crushed_raw_*`。
- 我方仍用这三个标签的 6 条配方改为显式吃自有粗矿：
  - `ore_cassiterite_{smelt,wash}` → `unit_operations:crushed_cassiterite`
  - `ore_galena_{smelt,wash}` → `unit_operations:crushed_galena`
  - `ore_nickel_{smelt,wash}` → `unit_operations:crushed_nickel`
  （这 6 条无现行生成器，直接改 JSON；`设计源 design_data.py` 里也无这 6 条，check_design84 不受影响。）

### 1.3 铜种板 / 精炼铜 / 高纯铜锌锭
- `craft_copper_cathode`：由 `create:pressing: create:copper_sheet → copper_cathode` 改为
  `create:compacting`（常温）：`create:copper_sheet ×1 + unit_operations:sulfuric_acid 100 mB`（酸洗前处理）→ `copper_cathode ×1`。
  无生成器（设计源只读），直接改 JSON，并在 `工具/check_design84_recipes.py` 的 `APPROVED_OVERRIDES["craft_copper_cathode"]` 登记新期望值。5 条电解 `cathode` 条件消费不变（`#unit_operations:cathode` 未动）。
- `electrolytic_copper`：zh `精炼铜` / en `Refined Copper`（原 电解铜 / Electrolytic Copper）；JEI 电解池信息 + 手册电解池页 l3/l4 + ponder text_6 + 熔铸炉/研究节点 desc 同步说明「精炼铜是电解精炼产物，2 精炼铜 → 1 高纯铜锭」。`工具/gen_minicomputer_assets.py` 与 `gen_metallurgy_lang.py`、`research_tree_data.py` 中的旧称同步替换（lang 生成器会覆盖真值，故已改源）。
- 标签移出：`data/c/tags/item/ingots/copper.json` 现仅 `minecraft:copper_ingot`；`ingots/zinc.json` 现仅 `create:zinc_ingot`（`high_purity_copper_ingot` / `high_purity_zinc_ingot` 不再被 Create 当普通锭）。grep 我方配方/研究树/自测无配方依赖这两个标签，不受影响。
- `high_purity_iron_ingot` 未动。

### 1.4 稀土支线（不改配方结构）
- `loaded_extractant_phosphor`：zh `荧光粉专用负载萃取剂` / en `Phosphor-loaded Extractant`。
- `manual.minerals.l5`、`jei.unit_operations.info.chemistry_pool.2`（中/英）写明：主支线 `loaded_extractant`（NaOH 负载）酸解出铈/钕/镧稀土氧化物；荧光粉支线 `loaded_extractant_phosphor`（磷酸负载）酸解出稀土荧光粉。
- `loaded_extractant` / `loaded_extractant_phosphor` 配方与 `cathode` 等均未改。

### 1.5 显示名消歧（只改 lang，不改 id/存档）
**A. v5k 通用件 35 个（全部加「饰件 / Trim」）**
`v5k_busbar` 母排饰件、`v5k_carriage` 滑座饰件、`v5k_chuck` 转盘卡盘饰件、`v5k_coil` 感应加热套饰件、`v5k_column`(-`_brick/_graphite/_olive/_porcelain`) 钢灰/砖砌/石墨/军绿/暖瓷框架立柱饰件、`v5k_deck`(-4 饰面) 钢灰/砖砌/石墨/军绿/暖瓷地台饰件、`v5k_electrode` 电极饰件、`v5k_foldroof`(-4 饰面) 暖瓷/砖砌/石墨/军绿/钢灰折板顶饰件、`v5k_gauge` 仪表盘饰件、`v5k_hopper` 落料斗饰件（en `Hopper Trim`，不再撞原版 Hopper）、`v5k_motor` 电机饰件、`v5k_pipe` 管道饰件（原 管段）、`v5k_pump` 泵站饰件、`v5k_rail` 导轨饰件（原 导轨段）、`v5k_roller` 滚轮饰件（原 滚轮段）、`v5k_tank` 立式储罐饰件、`v5k_truss`(-4 饰面) 钢灰/砖砌/石墨/军绿/暖瓷桁架梁饰件、`v5k_valve` 阀门饰件、`v5k_vat` 浸槽饰件。
> 英文统一后缀 `Trim`（例：`Hopper Trim` / `Inline Valve Trim` / `Warm Porcelain Platform Deck Trim`）。

**B. 11 组重名 28 id 消歧（中/英同步）**

| 旧中文 | id | 新中文 / 新英文 |
|---|---|---|
| 阶梯厚台座 | `v5s_as_plinth` | 聚合场阶梯台座 / Aggregation Field Stepped Plinth |
| 阶梯厚台座 | `v5s_bfg_dais` | 基岩锻炉阶梯座 / Bedrock Forge Stepped Dais |
| 阶梯厚台座 | `v5s_mr_plinth` | 分子重组仪阶梯台座 / Molecular Reassembler Stepped Plinth |
| 阶梯厚台座 | `v5s_sc_plinth` | 空间压缩厂阶梯台座 / Spatial Compressor Stepped Plinth |
| 阶梯厚台座 | `v5s_vd_plinth` | 虚空蒸馏塔阶梯台座 / Void Distillation Tower Stepped Plinth |
| 切角墩座 | `v5s_as_foot` | 聚合场切角墩座 / Aggregation Field Chamfered Foot Pier |
| 切角墩座 | `v5s_bfg_foot` | 基岩锻炉切角墩座 / Bedrock Forge Chamfered Pier Foot |
| 切角墩座 | `v5s_mr_foot` | 分子重组仪切角墩座 / Molecular Reassembler Chamfered Foot Pedestal |
| 切角墩座 | `v5s_vd_foot` | 虚空蒸馏塔切角墩座 / Void Distillation Tower Chamfered Foot Pier |
| 立柱 | `machine_column` | 旧机床立柱 / Legacy Machine Column |
| 立柱 | `v4_post` | v4 支撑立柱 / v4 Support Post |
| 立柱 | `v5s_mill_column` | 铣床立柱 / Mill Column |
| 石墨电极 | `v4_electrode` | 石墨电极座 / Graphite Electrode Holder |
| 床身 | `machine_bed` | 旧机床床身 / Legacy Machine Bed |
| 床身 | `v5s_lathe_bed` | 车床床身 / Lathe Bed |
| 主轴箱 | `spindle_headstock` | 旧机床主轴箱 / Legacy Headstock |
| 主轴箱 | `v5s_lathe_headstock` | 车床主轴箱 / Lathe Headstock |
| 探针卡 | `v4_head_probe` | v4 探针卡 / v4 Probe Card |
| 探针卡 | `v5s_probe_card` | v5s 探针卡 / v5s Probe Card |
| 烟囱 | `v5s_bfg_chimney` | 基岩锻炉烟囱 / Bedrock Forge Chimney |
| 烟囱 | `v5s_tpu_chimney` | 火电烟囱 / Thermal Power Chimney |
| 烟囱帽 | `v5s_bf_flue_crown` | 熔铸炉烟囱帽 / Foundry Flue Crown |
| 烟囱帽 | `v5s_tpu_chimney_cap` | 火电烟囱帽 / Thermal Power Chimney Cap |
| 熔池炉膛 | `v5s_bf_melt_hearth` | 熔铸炉熔池炉膛 / Foundry Melt Hearth |
| 熔池炉膛 | `v5s_hearth` | 电弧炉炉膛 / Arc Furnace Hearth |
| 掩模载台 | `v5s_eb_stage` | 直写站掩模载台 / Mask Writer Stage |
| 掩模载台 | `v5s_maskstage` | 贴膜站掩模载台 / Pellicle Station Mask Stage |

**C. 与 Create 同名**
- `v4_conveyor`：传送带 → 传送带饰件（en Decorative Belt Segment）。

**生成器同步说明**：`工具/gen_v5_blocks_assets.py` 新增 `LANG_NAME_OVERRIDE`（56 条：v5k 35 + v5s 21），`build_lang_entries` 走 override，`validate_all`/`update_lang` 仍一致（重跑 0 写入）。其余 v4 名称（v4_conveyor / v4_electrode / v4_post / machine_column / machine_bed / spindle_headstock / v4_head_probe）无生成器校验值（`gen_v4_blocks_assets.py` 只校验键存在），直接改 lang 即可；设计源 `预览/新一系-*` 保持只读未改。

### 1.6 两套输电系统分工说明
- `tooltip.unit_operations.power_connector.rated`（中/英）追加：工法高压/特高压连接器用于大功率发电输出 16,384 / 65,536 FE/t；小功率 / 前期可用创想附加电线。占位符 4 个未变，功能未改。

### 1.7 青铜工具：保留未动。

## 2. 生成器幂等复跑（全部 0 写入）
- `python 工具/gen_metallurgy_recipes.py` → 37 machine_recipe + 6 console crafts; written 0
- `python 工具/gen_console_recipes.py` → 46 条；本次写入 0
- `python 工具/gen_v5_recipes.py` → 本次写入 0；未变化 291
- `python 工具/gen_research_tree.py` → 门禁 376 = 专有 323 + 中控台 44 + 芯片 9（通过）
- `python 工具/gen_metallurgy_lang.py` → zh +0 en +0
- `python 工具/gen_minicomputer_assets.py` → 0 文件变更
- `python 工具/gen_v5_blocks_assets.py` → written 0 files / lang inserted zh=0 en=0

## 3. 校验结果（改后）
- `python 工具/audit_recipes_20261227/audit.py`：配方总数 885（原 889，删 4）｜未知物品/流体/气体/标签/机器/工位 0｜数值越界 0｜comp 异常 0｜重复组 0｜语言缺失 0｜格式错 0｜物料冲突组 0｜门禁指向不存在配方 0｜代表增益环 []
- `python 工具/audit_recipes_20261227/conflict_audit.py`：合成池冲突 0｜单/首原料加工冲突 0｜工作盆真子集 52（良性）/同条目数真冲突 0｜machine_recipe 被遮蔽 0｜chemistry_pool 被遮蔽 0｜序列装配起始料重叠 0
- `python 工具/audit_recipes_20261227/reachability.py`：63/63 done｜stalled {}｜blocked recipes 0｜unreachable products 0｜missing machine recipes 0
- `python 工具/check_lang_keys.py`：[通过]，zh_cn.json 2776 键 / en_us.json 2776 键（键数未变）
- `python 工具/check_design84_recipes.py`：问题数 0（新增 APPROVED_OVERRIDES：craft_v4_crucible、craft_electrolysis_pool_terminal、craft_copper_cathode 更新）

## 4. 需并入 `UnitOperationsSelfTest.java` 的断言清单
> 行号为改动前文件行号（未改自测）。以下为按现状**必红**或建议补强的项。

### 4.1 必改（删配方 / 改配方 / 改标签）
1. **第 106 组（约 10336–10347）**：`rock_graphite_electrode.json` 已删 → 改为断言 `sinter_graphite_electrode.json` 为 `unit_operations:machine_recipe`（`machine: sintering_furnace`，`heat: 高温`，`graphite_powder ×2 + refractory_clay` → `graphite_electrode`，ticks 160 / fe 19200 / stress 48）；或删除该块。
2. **第 108 组（约 11134–11140）** `washInputs[0..2]`：由 `"\"tag\":\"c:raw_materials/{tin,lead,nickel}\""` 改为 `"\"item\":\"unit_operations:crushed_{cassiterite,galena,nickel}\""`（`ore_cassiterite_wash` / `ore_galena_wash` / `ore_nickel_wash`）。
3. **第 108 组（约 11184–11202）** 5 条 `smelt`：`smeltTags[0..2]`（tin/lead/nickel）不再写 tag；建议数组改为整段期望串：`"\"item\":\"unit_operations:crushed_cassiterite\""` / `crushed_galena` / `crushed_nickel` / `"\"tag\":\"c:raw_materials/manganese\""` / `"\"tag\":\"c:raw_materials/cobalt\""`，断言直接 `smelt.contains(inputs[i])`（锰/钴仍 tag）。
4. **第 108 组（约 11333–11345）** `rawKinds/rawItems` 循环：`tin/lead/nickel` 标签已改 `values: []`；应改为断言 `values:[]` 且不含 `crushed_*`（对齐 11254–11260 的 `c:ores/*` 让位断言）；`manganese/cobalt/sulfur/titanium` 仍含对应 `crushed_*`。
5. **第 110 组 钨（约 11864–11878）**：`metal_tungsten_ingot.json` 已删 → 改读 `metal_tungsten_ingot_vacuum.json`：`machine: vacuum_arc_furnace`、`heat: 高温`、`ticks: 160`、`fe: 19200`、`stress: 64`、`tungsten_powder ×2` → `tungsten_ingot`。
6. **第 110 组 钼（约 11947–11961）**：`metal_molybdenum_ingot.json` 已删 → 改读 `sinter_molybdenum.json`：`machine: sintering_furnace`、`heat: 高温`、`ticks: 160`、`fe: 19200`、`stress: 48`、`molybdenum_powder ×2` → `molybdenum_ingot`。
7. **第 110 组 镍基高温合金（约 11980–11997）**：`alloy_nickel_superalloy.json` 已删 → 改读 `metal_superalloy_ingot.json`：`type: unit_operations:machine_recipe`、`machine: vacuum_arc_furnace`、`heat: 高温`、`ticks: 160`、`fe: 19200`、`stress: 64`；输入 `nickel_ingot`（count 2）、`chromium_ingot`、`minecraft:iron_ingot`、`tungsten_ingot` → `nickel_superalloy_ingot ×2`。
8. **第 111 组（约 12256–12268）**：`c:ingots/zinc` 不再含 `high_purity_zinc_ingot`，`c:ingots/copper` 不再含 `high_purity_copper_ingot` → 断言改为含 `create:zinc_ingot` / `minecraft:copper_ingot` 且 `!contains("high_purity_*")`。
9. **第 155 组（约 38228–38234）**：machine_recipe 统计 55→53；melting_furnace 12→10（roasting 10 / vacuum_arc 6 / sintering 15 / leaching_vat 12 不变）。
10. **研究门禁总数 378→376、专有类型 325→323**：
    - 第 114 组 14083/14088（`fpTree.gatedRecipeCount()`）
    - 第 138 组 29616（gatedRecipeCount）、29634（`ids.size()`）、29746/29747（标题 + `tp == 325`→323）、29817/29820（锁定 378→376）
    - 第 151 组 36580/36584
    - 第 155 组 37575；38489/38490；**38495 `recipeCounts = {10, 13, 5, 7, 10}` → `{10, 11, 5, 7, 10}`**（melting_furnace 13→11，含中控台）
    - 第 155 组 38963
    - 第 157 组 39334/39335
    - 第 160 组 40256/40258（总成本 708 卡 / 1,047,000 FE / 6,770 s 不变）
    - 第 161 组 41398/41400
    - 第 170 组 44899/44901
11. **新增/更新配方断言（建议）**
    - `craft_copper_cathode`：`type: create:compacting`、`create:copper_sheet ×1` + `sulfuric_acid 100 mB`（`neoforge:single`）→ `copper_cathode`。
    - `craft_v4_crucible`：`graphite_powder` 取代 `graphite_electrode`。
    - `craft_machine_console_arc_furnace`：`X = graphite_powder`（pattern `XSX/HPH/CYC` 与 `P = create:electron_tube` 不变）。
    - `craft_electrolysis_pool_terminal`：`M = graphite_powder`（pattern/`P` 不变）。
    - `craft_v5k_electrode`（`G = graphite_powder`）、`craft_v5s_ep_cell`、`craft_v5s_sf_chamber` 改 `graphite_powder`。
    - `ore_{cassiterite,galena,nickel}_{smelt,wash}` 改吃显式 `crushed_*` item。
    - `c:raw_materials/{tin,lead,nickel}` 为空、`c:ingots/{copper,zinc}` 仅原版/Create 锭。
    - `item.unit_operations.electrolytic_copper` zh=`精炼铜`/en=`Refined Copper`；`loaded_extractant_phosphor` zh=`荧光粉专用负载萃取剂`/en=`Phosphor-loaded Extractant`；`power_connector.rated` 含分工说明；`v4_conveyor` zh=`传送带饰件`；v5k 35 件含「饰件」/`Trim`；11 组重名表见 §1.5。
    > 自测原先没有按中文显示名值做断言的项（已 grep 旧名仅注释/标题），lang 值改动不会直接红，但如上述新增断言宜钉住。

### 4.2 其他备注
- 无现行生成器、本次直接改 JSON 的条目（重跑对应生成器前注意）：
  - `craft_copper_cathode.json`、`craft_v4_crucible.json`、`craft_electrolysis_pool_terminal.json`、`ore_{cassiterite,galena,nickel}_{smelt,wash}.json`；
  - 删除的 `alloy_nickel_superalloy.json`、`rock_graphite_electrode.json`（`gen_design84_recipes.py` 对已存在文件跳过，不会恢复）；`工具/gen_natural_preview.py` / `gen_rock_preview.py` / 归档 `工具/phase30a_design.json` 仍列旧 id（仅预览/归档，不参与构建与校验）。
- `工具/check_design84_recipes.py` 的 `APPROVED_OVERRIDES` 已登记 `craft_copper_cathode`（新值）、`craft_v4_crucible`、`craft_electrolysis_pool_terminal`（后两者为本次新增）。
- lang 真值同步：`gen_v5_blocks_assets.py`（`LANG_NAME_OVERRIDE`）、`gen_metallurgy_lang.py`、`gen_minicomputer_assets.py`、`research_tree_data.py` 均已同步；`manual.electrolysis_pool.l3/l4`、`manual.minerals.l5`、`jei.unit_operations.info.{electrolysis_pool,chemistry_pool}.{1,2}`、`ponder.electrolysis_pool.text_6`、`tooltip.unit_operations.power_connector.rated` 等为直接改 lang（无全量重写型生成器覆盖）。
- 未改 `UnitOperationsSelfTest.java`、未跑 gradle / 构建脚本、未部署、未 commit。

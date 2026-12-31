# 配方合理性整改 · 第 1 批变更记录（气体迁移 + 塑形成型）

日期：2026-12-27
范围：只改 `src/main/resources/data/unit_operations/recipe/*.json`、生成器脚本（`工具/gen_fab_recipes.py`、`工具/gen_research_tree.py`、`工具/research_tree_data.py`）与生成的 `research_tree.json`。
约束：**未改任何 `.java`、未跑 gradle、未 commit**。

基线（整改前）：配方总数 **594**，研究树节点 **36**，门禁 **194** = 专有类型 159 + P1+ 中控台 28 + 芯片应用 7；`chemical_engineering` 解锁 4 条。
整改后：配方总数 **592**，研究树节点 **36**，门禁 **206** = 专有类型 171 + P1+ 中控台 28 + 芯片应用 7；`chemical_engineering` 解锁 **16** 条。

---

## A 类：气体不许进 Create 工作盆（14 条 `create:mixing`）

### A1 删除（与已有 `chemistry_pool` 版逐字重复的旧 Create 搅拌版）

| 文件 | 改前 | 处理 |
|---|---|---|
| `chem_sulfur_dioxide.json` | `create:mixing` + heated（硫粉 + 氧 1000 → SO₂ 1000） | 删除，改由既有 `chem_pool_sulfur_dioxide.json` 承担 |
| `chem_sulfuric_acid.json` | `create:mixing`（SO₃ 1000 + 水 1000 → 硫酸 1000） | 删除，改由既有 `chem_pool_sulfuric_acid.json` 承担 |

### A2 原地迁移为 `unit_operations:chemistry_pool`（12 条，文件名 / id 不变）

统一写法：`fe_per_tick: 0`、`min_rpm: 0.0`、`stress: 0.0`，不写 `priority`；`gas_inputs/gas_outputs` 键名 `"fluid"`；纯气不写 `comp`；缺失的列表省略。输入输出量、件数、概率与旧 JSON 完全一致；旧有 `processing_time` 沿用，没有的补 `100`。

| 文件（id） | 改前类型 → 改后类型 | 关键字段（输入 → 输出 / 时间 / 热） |
|---|---|---|
| `chem_sulfur_trioxide` | `create:mixing` → `chemistry_pool` | gas_in SO₂ 1000 + O₂ 500 → gas_out SO₃ 1000；time 100；heated |
| `metal_molybdenum_oxide` | `create:mixing` → `chemistry_pool` | item_in molybdenum_concentrate ×1；gas_in O₂ 1000 → item_out molybdenum_oxide ×1(1.0)；gas_out SO₂ 1000；time 100；heated |
| `purify_zinc_oxide` | `create:mixing` → `chemistry_pool` | item_in `create:crushed_raw_zinc` ×1；gas_in O₂ 1000 → item_out zinc_oxide ×1(1.0)；gas_out SO₂ 1000；time 100；heated |
| `metal_molybdenum_powder` | `create:mixing` → `chemistry_pool` | item_in molybdenum_oxide ×1；gas_in H₂ 1000 → item_out molybdenum_powder ×1(1.0)；fluid_out water 1000；time 100；heated |
| `metal_tungsten_powder` | `create:mixing` → `chemistry_pool` | item_in tungsten_oxide ×1；gas_in H₂ 1000 → item_out tungsten_powder ×1(1.0)；fluid_out water 1000；time 100；heated |
| `pcl3_synthesis` | `create:mixing` → `chemistry_pool` | item_in phosphate_rock ×1 + coal ×1；gas_in Cl₂ 500 → item_out phosphorus_trichloride ×1(1.0)；time 160；heated |
| `precious_concentrate` | `create:mixing` → `chemistry_pool` | item_in anode_slime ×1；fluid_in sulfuric_acid 500；gas_in Cl₂ 500 → item_out precious_metal_concentrate ×1(1.0)；time 120；heated |
| `precious_reduce` | `create:mixing` → `chemistry_pool` | item_in precious_metal_concentrate ×1；gas_in H₂ 1000 → item_out platinum ×1(1.0) + palladium ×1(0.5) + rhodium ×1(0.15) + iridium ×1(0.08)；time 160；heated |
| `fab_chem_chromium_oxide` | `create:mixing` → `chemistry_pool` | item_in chromium_ingot ×1；gas_in O₂ 500 → item_out chromium_oxide ×1(1.0)；time 100；heated |
| `fab_chem_formaldehyde` | `create:mixing` → `chemistry_pool` | item_in methanol ×1；gas_in O₂ 500 → item_out formaldehyde ×1(1.0)；time 100；heated |
| `fab_chem_naphthoquinone` | `create:mixing` → `chemistry_pool` | item_in naphthalene ×1 + chromium_oxide ×1；gas_in O₂ 500 → item_out naphthoquinone ×1(1.0)；time 100；heated |
| `fab_chem_phenol` | `create:mixing` → `chemistry_pool` | item_in benzene ×1；fluid_in sodium_hydroxide_solution 500；gas_in Cl₂ 500 → item_out phenol ×1(1.0)；time 100；**无 heat** |

### A3 生成器同步（`工具/gen_fab_recipes.py`）

- 新增 `chemistry_pool(...)` 构造器（字段顺序 / 缺省同 A2，自动写 `processing_time/fe_per_tick/min_rpm/stress`，`heated=True` 时写 `heat_requirement`）。
- `build_chemistry(files)` 中 `fab_chem_phenol` / `fab_chem_formaldehyde` / `fab_chem_naphthoquinone` / `fab_chem_chromium_oxide` 4 条改为输出 `chemistry_pool` JSON，内容与 A2 第 9–12 条一致。
- **并发/漂移处理（重要）**：首次运行生成器时发现工作区另有 6 个 fab 配方与生成器旧定义不一致（`fab_craft_dicing_tape`、`fab_craft_lead_frame`、`fab_craft_die_attach`、`fab_craft_molding_compound`、`fab_crystal_pull`、`fab_zone_purify`），其中 `fab_craft_dicing_tape` / `fab_craft_lead_frame` 属 B4 明确保留的塑形机械化。已按运行前工作区状态（与 `dump_fab.md` / 整改前基线审计一致）把这 6 个文件还原，并把生成器同步到这 6 条的现状（新增 `compacting()` helper；`die_attach`/`molding_compound` 改回 `create:mixing` 且材料/数量按工作区；`zone_purify`/`crystal_pull` 补 `fail_result`），避免下次重跑再次覆盖并发改动。
- 验证：还原并同步后重跑 `python 工具/gen_fab_recipes.py`，与运行前快照对比 **0 个文件变化**；再跑一次仍 0 变化（`配方 JSON + .gen_fab_recipes_manifest.json` md5 完全一致，幂等）。
- 相对首次整改前的快照，本批只有 4 个 `fab_chem_*` 配方内容发生变化，其余 fab 配方零变化。

### A4 研究树

- 重跑 `python 工具/gen_research_tree.py`：脚本 0 报错，`research_tree.json` 已更新。
  - 节点数：**36**（起点 1 + 研究 35，未变）
  - 门禁配方：**206** = 专有类型 **171** + P1+ 中控台 **28** + 芯片应用 **7**
  - `chemical_engineering` 解锁 **16** 条：原 4 条 `chem_pool_*` + 迁移 12 条（`chem_sulfur_trioxide`、`metal_molybdenum_oxide`、`purify_zinc_oxide`、`metal_molybdenum_powder`、`metal_tungsten_powder`、`pcl3_synthesis`、`precious_concentrate`、`precious_reduce`、`fab_chem_chromium_oxide`、`fab_chem_formaldehyde`、`fab_chem_naphthoquinone`、`fab_chem_phenol`）
- `工具/gen_research_tree.py`：统计哨兵由 `(194, 159, 28, 7)` 更新为 `(206, 171, 28, 7)`（`uo` = 专有类型，含 12 条新 chemistry_pool）。
- `工具/research_tree_data.py`：`chemical_engineering` 的 `desc` 改为「化学池现含 16 条：原 4 条 + 迁移 12 条（硫氧化、钼/锌焙烧与氢还原、PCl3、贵金属精炼、芯片化工 4 条）；旧 Create 搅拌保留 chem_boric_acid / chem_hydrofluoric_acid / chem_phosphoric_acid / filter_cake_recover 4 条（chem_sulfur_dioxide 与 chem_sulfuric_acid 已删除、并入化学池），不受科研门禁」；`gate` 文案同步补「硫氧化、钼 / 锌 / 贵金属 / 芯片化工前驱体」。
- 重跑 `gen_research_tree.py` 确认幂等（`research_tree.json` md5 不变）。

---

## B 类：塑形（`create:compacting`）整改

### B1 `refined_smelt_*` 7 条

| 文件 | 改前 → 改后 | 关键字段 |
|---|---|---|
| `refined_smelt_fluorite` | `create:compacting` + heated → `create:milling` | refined_fluorite ×1 → fluorite_dust ×4；time 200；删 heat |
| `refined_smelt_borax` | `create:compacting` + heated → `create:milling` | refined_borax ×1 → borax_dust ×4；time 200；删 heat |
| `refined_smelt_apatite` | `create:compacting` + heated → `create:milling` | refined_apatite ×1 → phosphate_rock ×4；time 200；删 heat |
| `refined_smelt_pyrite` | `create:compacting` → `create:mixing` | refined_pyrite ×1 → sulfur_dust ×2；time 120；保留 heated |
| `refined_smelt_ilmenite` | `create:compacting` → `create:mixing` | refined_ilmenite ×1 → titanium_dioxide ×2；time 120；保留 heated |
| `refined_smelt_molybdenite` | `create:compacting` → `create:mixing` | refined_molybdenite ×1 → molybdenum_concentrate ×2；time 120；保留 heated |
| `refined_smelt_wolframite` | `create:compacting` → `create:mixing` | refined_wolframite ×1 → tungsten_concentrate ×2；time 120；保留 heated |

### B2 金属锭 5 条

全部：`create:compacting` → `create:mixing` + `"heat_requirement": "heated"` + `"processing_time": 120`；ingredients（同一物品两条 = 2 件）与 results 不变。

| 文件 | 输入 → 输出 |
|---|---|
| `metal_molybdenum_ingot` | molybdenum_powder ×2 → molybdenum_ingot ×1 |
| `metal_tungsten_ingot` | tungsten_powder ×2 → tungsten_ingot ×1 |
| `metal_titanium_ingot` | titanium_sponge ×2 → titanium_ingot ×1 |
| `purify_copper_ingot` | electrolytic_copper ×2 → high_purity_copper_ingot ×1 |
| `purify_iron_ingot` | sponge_iron ×2 → high_purity_iron_ingot ×1 |

### B3 废料处理 2 条

| 文件 | 改前 → 改后 | 关键字段 |
|---|---|---|
| `tailings_to_gravel` | `create:compacting` + heated → `create:milling` | tailings ×1 → minecraft:gravel ×1；time 100；删 heat |
| `leach_residue_disposal` | `create:compacting`（残渣 + 水 250）→ `create:splashing` | 只留 leach_residue ×1 → minecraft:gravel ×1；time 80；去掉水（splashing 无流体字段） |

### B4 未改动

B4 名单内所有配方均未改动：`craft_v4_*` / `craft_v5k_*` / `craft_v5s_*`、`craft_litho_plinth`、`craft_copper_anode`、`rock_graphite_electrode`、`ind_acid_resistant_brick` / `ind_cast_stone` / `ind_lead_glass`、`fab_craft_dicing_tape`、`fab_craft_lead_frame`、`re_filter_press_basin`、`ndfeb_press_green`、`fab_press_chromium_target` / `fab_press_chromium_oxide_target`、`craft_copper_cathode`，以及所有非 create 类型配方（除 A 类列出的迁移/删除项）。

---

## 自检结果（只读脚本 / 临时检查，不写源码）

1. `PYTHONIOENCODING=utf-8 python 工具/audit_recipes_20261227/audit.py`
   - 配方总数 **592**，类型 **19**，链 **11**；研究树节点 **36**，门禁 **206**
   - 未知物品 **0**、未知流体 **0**、未知气体 **0**、未知标签 **0**、未知机器 **0**、未知工位 **0**
   - 数值越界 **0**、comp 异常 **0**、语言缺失 **0**、未入树自有类型配方 **0**、门禁指向不存在配方 **0**、未解析 **0**
   - 重复组 **13**（与整改前基线相同，未新增）；增益边 51 / 代表增益环 0（与基线相同）
   - 类型数量变化：`create:mixing` 77→72、`create:compacting` 74→60、`create:milling` 4→8、`create:splashing` 20→21、`unit_operations:chemistry_pool` 16→28
2. 气体字符串扫描：所有 `create:mixing` / `create:compacting` 配方（**132** 条）全部字符串值中匹配 18 种气体物种 + `mixed_gas`，命中 **0**。
3. `python 工具/check_fab_recipes.py`：8 项检查全部 PASS（配方总数 592）。
4. 剩余 `create:compacting` 共 **60** 条，全部落在 B4 保留名单，均为结构件 / 固化成形件：
   - `craft_v4_*` 16 条、`craft_v5k_*` 20 条、`craft_v5s_*` 15 条（均为结构件饰面，heated）
   - `craft_copper_anode`（铜锭 ×4 + 铅锭 → 铜阳极，heated）、`craft_litho_plinth`（铁板 + 铸造石 + 安山合金 → 光刻基座 ×4，heated）
   - `fab_craft_dicing_tape`（纸 + 粘液球 → 划片胶带，无 heat）、`fab_craft_lead_frame`（铜锭 ×4 + 金粒 ×4 → 引线框架，无 heat）
   - `ind_acid_resistant_brick`、`ind_cast_stone`、`ind_lead_glass`（工业结构件，heated）
   - `rock_graphite_electrode`（石墨粉 ×2 + 耐火黏土 → 石墨电极，heated）
   - `re_filter_press_basin`（稀土浆料 1000 + 滤布 → 滤液 800 + 滤饼，无 heat；11-23 拍板的压滤设计）
5. `git status --short -- src/main/java`：仍显示工作区开始前既有的 Java 改动/删除，本次整改**未写入任何 `.java`**；未运行 gradle；未 commit。

---

## 受影响的自测 / 检查引用清单（只读记录，未修改这些文件）

### `src/main/java/com/rog/unit_operations/dev/UnitOperationsSelfTest.java`

> 以下为静态文本断言核对结论（未运行 Java 自测）。“预计红”指断言文本与整改后 JSON 不再匹配。

| 配方 id / 主题 | 行号 | 断言摘要 | 整改后影响 |
|---|---|---|---|
| `chem_sulfur_dioxide` | 12635–12636、12640–12644 | 第 109 组：读文件，断言 `type=create:mixing` + heated、硫粉 + 氧 1000 → SO₂ 1000 | 文件已删，预计红 |
| `chem_sulfur_dioxide` | 30024 | 第 137 组：旧文件仍为 `create:mixing`（未覆盖） | 文件已删，预计红 |
| `chem_sulfur_trioxide` | 12648–12655 | 第 109 组：断言 `type=create:mixing` + SO₂ 1000 + 氧 500 → SO₃ 1000 | 类型已改 chemistry_pool，type 断言预计红（其余字段仍在） |
| `chem_sulfur_trioxide` | 25842–25843（循环断言 25857–25865） | 第 120 组：双流体仍为 `create:mixing`（2 个 `fluid`） | type 断言预计红（2 个 `fluid` 键仍在） |
| `chem_sulfuric_acid` | 12658–12665 | 第 109 组：断言 `create:mixing`、无 heat、SO₃ + 水 → 硫酸 | 文件已删，预计红 |
| `chem_sulfuric_acid` | 25844–25845（循环断言 25857–25865） | 第 120 组：双流体仍为 `create:mixing` | 文件已删，预计红 |
| `chem_sulfuric_acid` | 30026 | 第 137 组：旧文件仍为 `create:mixing` | 文件已删，预计红 |
| `chem_sulfuric_acid` | 30250–30251 | 第 138 组：`ResearchGate.isGated == false` / `isUnlocked == true`（未门禁） | 该 id 仍不在门禁表，预计仍绿（仅语义过时） |
| `metal_molybdenum_oxide` | 12928–12931 | 第 110 组：`create:mixing` + heated | type 预计红 |
| `metal_molybdenum_oxide` | 12933–12937、12938–12941 | 钼精矿 + 氧 1000；产 MoO₃ + SO₂ | 字段仍在，预计绿 |
| `purify_zinc_oxide` | 13226–13229 | 第 111 组：`create:mixing` + heated | type 预计红 |
| `purify_zinc_oxide` | 13231–13235、13236–13240 | 粗锌 + 氧 1000；产氧化锌 + SO₂ 1000 | 字段仍在，预计绿 |
| `metal_molybdenum_powder` | 12944–12947 | 第 110 组：`create:mixing` + heated | type 预计红 |
| `metal_molybdenum_powder` | 12949–12953、12954–12958 | MoO₃ + 氢 1000；产钼粉 + 水 | 字段仍在，预计绿 |
| `metal_tungsten_powder` | 12868–12871 | 第 110 组：`create:mixing` + heated | type 预计红 |
| `metal_tungsten_powder` | 12873–12877、12878–12882 | WO₃ + 氢 1000；产钨粉 + 水 | 字段仍在，预计绿 |
| `pcl3_synthesis` | 25531–25541 | 第 119 组：`create:mixing` + heated、磷矿 + 煤 + 氯气 500、time 160 | type 预计红（其余字段仍在） |
| `pcl3_synthesis` | 25681–25690 | 第 119 组：不含 `unit_operations:` 自定义类型 / 类型只在 mixing 或 mechanical_crafting | 现为 chemistry_pool，两条预计红 |
| `precious_concentrate` | 25383、25391–25394 | 第 118 组：`create:mixing` + heated | type 预计红 |
| `precious_concentrate` | 25395–25397、25398–25402、25403–25406 | 吃 anode_slime；硫酸 500 + 氯气 500；产精矿 time 120 | 字段仍在，预计绿 |
| `precious_concentrate` | 25848–25849（循环断言 25857–25865） | 第 120 组：双流体仍为 `create:mixing` | type 预计红 |
| `precious_reduce` | 25384、25409–25412 | 第 118 组：`create:mixing` + heated | type 预计红 |
| `precious_reduce` | 25413–25417 | 精矿 + 氢气 1000 | 字段仍在，预计绿 |
| `precious_reduce` | 25418–25423 | 铂必出 + 钯/铑/铱概率，断言 `"id":"...","chance":0.5/0.15/0.08` 紧邻 | 新 JSON 在 id 与 chance 间有 `"count":1`，预计红（铂/钯/铑/铱均显式写 chance） |
| `precious_reduce` | 25424–25428 | 恰好 4 个产出、`chance` 计数 == 3、time 160 | 新 JSON 4 条 item_outputs 全带 chance（计数 4），预计红（time 160 仍匹配） |
| `fab_chem_phenol` | 25846–25847（循环断言 25857–25865） | 第 120 组：双流体仍为 `create:mixing`（氯气 + NaOH） | type 预计红（2 个 `fluid` 键仍在） |
| `fab_chem_chromium_oxide` / `fab_chem_formaldehyde` / `fab_chem_naphthoquinone` | — | 自测无按名引用 | 无影响 |
| `refined_smelt_*`（注释/文档） | 591、14142、14155–14156、14176 | 注释描述“非金属 7 条 create:compacting + heated / 鼓风加热压实” | 仅注释过时 |
| `refined_smelt_*`（第 113 组） | 14317（拼 id）、14360–14363 | 非金属 7 条断言 `type=create:compacting` + heated | 3 条改 milling 删 heat、4 条改 mixing 保留 heat → 7 条均预计红（类型不匹配；3 条 heat 也不匹配） |
| `refined_smelt_*`（第 113 组） | 14364–14369、14373 | 输入 refined_* / 输出粉或矿 ×4 或 ×2；12 条齐全 | 内容仍匹配，预计绿 |
| `refined_smelt_*`（第 117 组） | 25230–25258 | 金属 5 条（cassiterite/galena/nickel/manganese/cobalt）mixing + heated + 2 锭 + 1 渣 | 未改动，预计绿 |
| `metal_molybdenum_ingot` | 12960–12963 | 第 110 组：`create:compacting` + heated | type 预计红 |
| `metal_molybdenum_ingot` | 12965–12968、12969–12971 | 钼粉 ×2；产钼锭 | 内容仍匹配，预计绿 |
| `metal_tungsten_ingot` | 12884–12887 | 第 110 组：`create:compacting` + heated | type 预计红 |
| `metal_tungsten_ingot` | 12889–12892、12893–12895 | 钨粉 ×2；产钨锭 | 内容仍匹配，预计绿 |
| `metal_titanium_ingot` | 12913–12916 | 第 110 组：`create:compacting` + heated | type 预计红 |
| `metal_titanium_ingot` | 12918–12921、12922–12924 | 海绵钛 ×2；产钛锭 | 内容仍匹配，预计绿 |
| `purify_copper_ingot` | 13210–13213 | 第 111 组：`create:compacting` + heated | type 预计红 |
| `purify_copper_ingot` | 13215–13218、13219–13222 | 电解铜 ×2；产高纯铜锭 | 内容仍匹配，预计绿 |
| `purify_iron_ingot` | 13173–13176 | 第 111 组：`create:compacting` + heated | type 预计红 |
| `purify_iron_ingot` | 13178–13181、13182–13185 | 海绵铁 ×2；产高纯铁锭 | 内容仍匹配，预计绿 |
| `tailings_to_gravel` | 24715–24722 | 第 115 组：`create:compacting` + heated + tailings → 砂砾 | 改 milling 且删 heat，type/heat 断言预计红 |
| `leach_residue_disposal` | 25262–25269 | 第 117 组：`create:compacting`、time 80、leach_residue + 水 → 砾石 | 改 splashing 且去掉水，type/fluid 断言预计红（time 80 / item / gravel 仍匹配） |
| 第 137 组计数 | 30020–30021 | 「旧 create:mixing 配方一条没少（仍 77 条）」`countCreateMixing == 77` | 现 72 条，预计红 |
| 第 137 组化学池合法性 | 30030–30031 | 所有 `chemistry_pool` 配方气液列表归属正确（`chemistryPoolRecipesValid`） | 新 12 条气/液列表归属正确，预计绿 |
| 第 138 组门禁总数 | 30113（注释）、30116 | 「门禁配方 194 条」`tree.gatedRecipeCount() == 194` | 现 206，预计红 |
| 第 138 组解锁 id 集合 | 30133–30136 | 解锁 id 数量 `ids.size() == 194`、文件全部存在、命名空间正确 | 现 206，数量断言预计红（存在性仍绿） |
| 第 138 组门禁分类 | 30199–30201 | 「门禁分类 = 专有类型 159 + P1+ 中控台 28 + 芯片应用 7（未入树 machine_recipe / 化学池 / 工位均 0）」`tp == 159` | 专有类型现 171，`tp == 159` 预计红（其余 28/7/0 仍成立） |
| 第 138 组 P0 / 归属示例 | 30202–30227 | P0 终端不在门禁；化学池硫酸归属 chemical_engineering 等 | 预计绿 |
| 第 138 组起点全锁 | 30253–30256 | 「起点时门禁配方全锁（锁定 194 条）」`lockedRecipes(done0).size() == 194` | 现 206，预计红 |
| 第 138 组化学工程放行 | 30258–30261 | 「化学工程完成后只放行自己的 4 条（锁定 190 条）」检查 `chem_pool_sulfuric_acid` 放行、`fab_zone_purify` 未放行、锁定数 == 190 | 现化学工程解锁 16 条；206 − 16 = 190，锁定数仍等于 190，预计仍绿（描述“4 条”过时） |
| 第 138 组注释 | 30042–30043 | 注释「35 节点 / 148 门禁 / 专有类型 114 + 中控台 27 + 芯片应用 7」 | 仅注释过时 |
| 第 138 组成本合计 | 30229 | 268 卡 · 308,000 FE · 2,625 s | 未改动成本，预计绿 |

### `工具/check_*.py`

- 对上述 22 个配方 id 及「门禁分类 / 专有类型 / 146 条」的 grep：**0 命中**（`工具/check_*.py` 无相关断言）。
- `工具/check_fab_recipes.py` 已运行：**8/8 PASS**（592 条配方）。

### 删除 id 的全仓只读 grep（`chem_sulfur_dioxide` / `chem_sulfuric_acid`）

- **会因文件不存在而失效的断言**：`UnitOperationsSelfTest.java`（12635–12665、25844–25845、30024–30027、30250–30251，见上表；本次未改）。
- **预览/设计/历史产物（按口径不改）**：
  - 预览生成器与设计数据：`工具/gen_ore_mult_preview.py`、`工具/gen_natural_preview.py`、`工具/phase30a_design.json`、`预览/合成线路-20261226/gen_graph.py`、`预览/气体线-20261226/design_data.py`
  - 预览页面 / 方案文档：`预览/流体普查/index.html`、`预览/化学池配方-20261226/方案.md`、`预览/倍矿/index.html`、`预览/机器/chemistry_pool/index.html`、`预览/自然层/index.html`、`预览/气体线-20261226/方案.md`、`预览/气体线-20261226/index.html`、`预览/合成线路-20261226/index*.html` 等
  - 历史审计转储：`工具/audit_recipes_20261227/{findings.json,craft_findings.json,dump_chem.md,balance_table.json}`
- **本次更新后的提示文本**：`工具/research_tree_data.py` 与 `research_tree.json` 的 `chemical_engineering` 说明中提及这两个 id 已删除（属说明文字，不是引用要求）。
- 其余脚本 / JSON 无要求这两个配方文件存在的逻辑。

### 「146 条」计数引用（只读记录，未改 Java）

- `src/main/java/com/rog/unit_operations/research/ResearchGate.java:18` 注释仍写「受门禁 = … 146 条：113 条专有类型 + 26 条 P1+ 中控台 / 终端 + 7 条芯片应用」。
- 审计 findings 已将其记为 P2 文档过时项（`工具/audit_recipes_20261227/findings.json:725–726`、`craft_findings.json:101–102`、`预览/配方合理性审计-20261227/index.html:560–562`）。
- 本次整改后真实数值：研究树 36 节点 / 206 门禁（171 专有类型 + 28 中控台 + 7 芯片应用）；`ResearchGate.java` 按要求未改动。
- `UnitOperationsSelfTest.java:677` 另有历史注释「34 节点 / 146 门禁」（仅注释）。

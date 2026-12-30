# 配方绕路审计 9 条迁回标准框架 — 状态记录（2026-12-30）

对应报告：`预览/配方绕路审计-20261230/报告.md`。
**未改 `UnitOperationsSelfTest.java`，未跑 gradle / `构建并自证.sh`，未部署、未 commit**（按任务约束，留待统一合并构建）。

## 1. 9 条改动（recipe id 全部不变）

| # | recipe id | 改前 | 改后 | 字段/数值 | 真值来源 |
|---|---|---|---|---|---|
| 1 | `magnetic_press_ndfeb` | `unit_operations:magnetic_press`（磁压机，FE 500，60 刻，min_rpm 16） | `create:compacting` | 钕铁硼粉×1 → 生坯×1，`processing_time: 60`；移除 FE / 应力 / input_count / min_rpm / result 包装 | 手写 JSON 直接改（无生成器） |
| 2 | `ndfeb_powder` | `unit_operations:machine_recipe` · `sintering_furnace`（150 刻 · 6000 FE · 48 SU · heat=—） | `create:milling` | 合金锭×1 → 粉×1，`processing_time: 200`（同 `mill_special_steel_binder`） | `工具/gen_metallurgy_recipes.py`（新增 `CREATE_RECIPES`） |
| 3 | `fab_saw_ingot` | `unit_operations:process_station` · `saw`（应力） | `create:cutting` | 单晶硅锭 → 硅片×8 + 籽晶×1，`processing_time: 160` | `工具/gen_fab_recipes.py` |
| 4 | `ore_solder_alloy` | `unit_operations:machine_recipe` · `melting_furnace`（100 刻 · 4800 FE · 48 SU · 高温） | `create:mixing` + `heat_requirement: "heated"` | 锡锭 + 铅锭 → 焊锡锭×2，`processing_time: 100` | 手写 JSON 直接改（无生成器） |
| 5 | `fab_fused_silica` | `unit_operations:process_station` · `furnace`（FE 64/t，200 刻） | `minecraft:blasting` | 石英块 → 熔融石英×1，`cookingtime: 200`，`experience: 0.1`，`category: misc` | `工具/gen_fab_recipes.py`（新增 `blasting()` 辅助） |
| 6 | `rock_salt_solution` | `unit_operations:chemistry_pool`（无热/0 FE/无气） | `create:mixing`（无热） | 盐×1 + 水（`neoforge:single`）1000 mB → 氯化钠溶液 1000 mB，`processing_time: 100` | 手写 JSON 直接改（无生成器） |
| 7 | `fab_chem_photoresist` | `unit_operations:chemistry_pool`（无热） | `create:mixing`（无热） | 酚醛树脂 + 萘醌 + 乙醇 → 光刻胶×2，`processing_time: 100` | `工具/gen_fab_recipes.py` |
| 8 | `fab_chem_e_beam_resist` | `unit_operations:chemistry_pool`（无热） | `create:mixing`（无热） | 酚醛树脂 + 萘醌 + 甲苯 → 电子束胶×2，`processing_time: 100` | `工具/gen_fab_recipes.py` |
| 9 | `chem_pool_coolant` | `unit_operations:chemistry_pool`（heated，fe=0） | `create:mixing` + `heat_requirement: "heated"` | 甲醇×1 + 水 1000 mB + 磷酸 250 mB → 冷却液 1000 mB，`processing_time: 100` | `工具/gen_machining_recipes.py` |

## 2. 工具 / 生成器改动

- `工具/gen_metallurgy_recipes.py`：`ndfeb_powder` 从 `RECIPES` 移到 `CREATE_RECIPES`（create:milling）；断言 37 → 36 条 machine_recipe；runner 输出含 create 条数。
- `工具/gen_fab_recipes.py`：`fab_saw_ingot`（cutting）、`fab_fused_silica`（blasting）、`fab_chem_photoresist` / `fab_chem_e_beam_resist`（mixing）；新增 `blasting()`；`write_json` / `save_manifest` 改为同内容不重写（幂等 0 写入）。
- `工具/gen_machining_recipes.py`：`COOLANT_RECIPE["chem_pool_coolant"]` 改为 create:mixing heated（neoforge:single 双流体输入 + 流体结果 amount）。
- `工具/research_tree_data.py`：新增 `DETOUR_CREATE_TO_NODE`（8 条有门禁配方；`rock_salt_solution` 仍在 `P0_DEFAULT_RECIPES` 零门禁）与 `DETOUR_CREATE_TYPES`（compacting/milling/cutting/mixing/blasting）。
- `工具/gen_research_tree.py`：新增 DETOUR 映射校验 + `assign(rid, nid, "endgame_create")`，保持门禁归属不变（376 = 专有类型 323 + 中控台 44 + 芯片应用 9）；重生 `research_tree.json` 内容幂等。
- `gen_design84_recipes.py` / `check_design84_recipes.py`：9 条均不在 design84 的 84 条清单内，无需登记白名单；`check_design84_recipes.py` 复跑通过（0 问题）。
- 生成器重跑幂等：`gen_metallurgy_recipes.py` 第二次 `written 0`；`gen_machining_recipes.py` 第二次 `written 0`；`gen_fab_recipes.py` 第二次 `写入 0`；`gen_research_tree.py` 重跑同 sha1。

## 3. 验证结果（2026-12-30）

- `python 工具/audit_recipes_20261227/audit.py`：配方总数 886（含并行批次另增 1 条），未知物品/流体/气体/标签/机器/工位均 0，数值越界 0，重复组 0，语言缺失 0，格式错 0，物料冲突组 0，门禁指向不存在配方 0；自有类型未入树 11 → 10（rock_salt_solution 因改 create:mixing 不再计入自有类型）。
- `python 工具/audit_recipes_20261227/conflict_audit.py`：合成池冲突 0 / 单首原料 0 / 工作盆同条目数真冲突 0 / machine_recipe 遮蔽 0 / chemistry_pool 遮蔽 0 / 序列装配起始料重叠 0。工作盆真子集安全项 52 → 53：`rock_salt_solution`（盐+水，2 条）是 `cell_sodium_ion`（7 条）的真子集——Create 按条目数降序优先更专门配方，仅当电芯全套原料齐备时才命中电芯，单独盐+水仍命中盐水，安全。
- `python 工具/audit_recipes_20261227/reachability.py`：blocked recipes 0，unreachable products 0，stalled 0，research 63/63，missing machine recipes 0；`machines with zero recipes` 新增 `magnetic_press`（原 1 条已迁出）。
- `python 工具/check_lang_keys.py`：通过（注册面全有 zh/en 显示名键）。
- `python 工具/check_fab_recipes.py`：8 项全过。

### 受影响机器当前剩余配方数

| 机器 / 工位 | 改前 | 改后 |
|---|---:|---:|
| `magnetic_press`（磁压机） | 1 | **0**（机器注册 / 中控台 / 研究节点 / 蓝图保留，未删） |
| `wafer_saw`（切片 / 划片机） | 5 | 4（`fab_dice_*` 4 条） |
| `furnace_station`（高温炉） | 6 | 5（氧化 1 + 钝化 4） |
| `chemistry_pool`（化学反应池） | 79 | 75 |
| `sintering_furnace`（真空烧结炉） | 15 | 14 |
| `melting_furnace`（熔铸炉） | 10 | 9 |

## 4. UnitOperationsSelfTest 需同步条目（本次未改，待合并时处理）

1. **第 97 组**（约 L6550 `fab_saw_ingot`）：断言 `"station":"saw"` / `"result":...silicon_wafer` / `"result_count":8` / `"byproduct":...seed_crystal` → 需改查 `create:cutting`、`results` 数组含 `silicon_wafer` count 8 + `seed_crystal`，`processing_time:160`。
2. **第 97 组**（约 L6920 `fab_fused_silica`）：断言 `"station":"furnace"` / `"result":...fused_silica` → 需改查 `minecraft:blasting`、`ingredient.item=minecraft:quartz_block`、`result.id=unit_operations:fused_silica`、`cookingtime:200`。
3. **第 106 组**（约 L10310 `rock_salt_solution`）：断言 `type=unit_operations:chemistry_pool` + `fluid_inputs/fluid_outputs` 字段 → 需改查 `create:mixing`，盐 item + `neoforge:single` 水 1000，`results[].id=sodium_chloride_solution`、`amount:1000`（文案「L14 迁 chemistry_pool」需同步）。
4. **第 108 组**（约 L11324 `ore_solder_alloy`）：断言 `machine_recipe` / `machine:melting_furnace` / `heat:高温` → 需改查 `create:mixing` + `heat_requirement:heated`，锡锭 + 铅锭，`solder_ingot` count 2。
5. **第 114 组**（约 L14402 `ndfeb_powder`）：断言 `machine_recipe` / `machine:sintering_furnace` → 需改查 `create:milling`，`ndfeb_alloy` → `ndfeb_powder`，`processing_time:200`。
6. **第 114 组**（约 L14409 文案「Create 压机 ndfeb_press_green 已删除（只留磁压机 magnetic_press_ndfeb 一条路线）」）：断言本身（文件存在/不存在）仍通过，但表述已过时（现为 create:compacting 工作盆压实）。
7. **第 123 组**（约 L25843-25860 `magnetic_press_ndfeb.json`）：断言 `type=unit_operations:magnetic_press`、`min_rpm`/`input_count`/`count` 字段，并用 `jsonInt(mpText, "min_rpm")` 喂 `MagneticPressProcess.kineticReady` —— 改了 JSON 后必挂（缺字段）。需改为 `create:compacting` 字段断言，或删除/改写「JSON 数值驱动磁压机」用例（`MagneticPressRecipe` Java 类型仍在，只是当前 0 条配方）。
8. **第 137 组**（约 L29461）：`countCreateMixing(recipeDir) == 23` → 迁入 5 条 create:mixing 后应为 **28**。
9. **第 138 组**（约 L29645-29675 门禁分类）：`else if (owned)` 白名单需加入 8 条有门禁的新 Create/原版配方（`magnetic_press_ndfeb`、`ndfeb_powder`、`fab_saw_ingot`、`ore_solder_alloy`、`fab_fused_silica`、`fab_chem_photoresist`、`fab_chem_e_beam_resist`、`chem_pool_coolant`）→ `tp++`；计数仍为 `323 / 44 / 9`、`machineCnt 2 / chemPoolCnt 6 / gasStationCnt 1` 不变（`rock_salt_solution` 为 P0 无主且非 unit_operations 类型，自然不进分类分支；`p0Unowned` 列表可保留）。`ids.size() == 376` 不变（research_tree.json 门禁 id 未变）。
10. **第 143 组**（约 L33091）：`chemPoolFiles == 79` → 4 条迁出后应为 **75**。
11. **第 155 组**（约 L38185）：冶金 5 机 `machine_recipe` 计数 `53 = 10/10/6/15/12` → 迁出 2 条后应为 **51 = 10/9/6/14/12**（roasting 10 / melting 9 / vacuum_arc 6 / sintering 14 / leaching 12）。
12. **第 156 组**（约 L38808-38828 `chem_pool_coolant`）：断言 `type=unit_operations:chemistry_pool` 及 `item_inputs/fluid_inputs/fluid_outputs` 字段 → 需改查 `create:mixing` + `heat_requirement:heated`、`neoforge:single` 水 1000 / 磷酸 250、`results[].id=coolant` `amount:1000`、`item:methanol`；研究归属断言 `ownerOf("unit_operations:chem_pool_coolant") == "chemical_engineering"` 仍通过（已由 `DETOUR_CREATE_TO_NODE` 保门禁）。
13. **第 160 组**（约 L40498）：P0 放行列表含 `rock_salt_solution`，改为 create:mixing 后仍无主/零门禁 → 通过，无需改。
14. 其他运行时影响：`unit_operations:magnetic_press` 配方类型 / JEI 分类 / 中控台 / 蓝图 / 研究节点均保留但当前无配方；`magnetic_press` 节点仍解锁 `magnetic_press_ndfeb`（create:compacting）。

## 5. 文案漂移（本次未改 lang / 用户可见文案）

- `assets/unit_operations/lang/zh_cn.json` / `en_us.json`（由 `gen_machining_lang.py` / `gen_metallurgy_lang.py` 维护）：
  - `manual.machine_tool.l7` / 英文对应：`chem_pool_coolant` 仍写「冷却液来自化学池（水 1000 + 磷酸 250 + 甲醇 1，加热 100 刻）」→ 现为 Create 搅拌（加热）。
  - `manual.lathe.l6` / 英文对应：写「冷却液 chem_pool_coolant 在化学工程解锁」（仍成立，不涉机台描述）。
  - 化学工程节点描述（`research_tree_data.py` → `research_tree.json` 的 desc 与 lang 键）：仍写「化学池现含 43 条…+ 机床冷却液 1 条 + 本批 L14 迁 3 条（molten_salt / rock_salt_solution / rock_alumina）」→ 当前化学池 75 条，且 coolant / rock_salt_solution / photoresist / e_beam_resist 已迁 Create；「此前的 43 条」属历史叙述。
  - `jei.unit_operations.info.magnetic_press.1`：写「按刻推进，每次压制耗 500 FE，转速需 ≥ 最低 RPM」→ 现该配方走 create:compacting（机器仍在、无配方）。
  - `jei.unit_operations.info.wafer_saw.1`：写「单晶硅锭 → 硅片×8」（机器仍在、剩划片 4 条，切片已走 Create 动力锯）。
  - `jei.unit_operations.info.furnace_station.1`：写「石英块 → 熔融石英」（现走原版高炉烧炼）。
  - `jei.unit_operations.info.sorting_table.1`：写「焊锡锭已由熔铸炉产出」→ 现走 Create 加热搅拌。
  - `gen_metallurgy_lang.py` 熔铸炉 / 真空烧结炉手册条目：仍列「焊锡 锡+铅→×2」「10 条机器配方」「钕铁硼合金 → 钕铁硼粉（氢破碎）」。
- `工具/research_tree_data.py` 节点 `desc`（写入 `research_tree.json`，同样是用户可见文案）：`magnetic_press`（钕铁硼粉 → 生坯 压制）、`melting_furnace`（10 条 + 焊锡）、`sintering_furnace`（4 条含 ndfeb_powder 氢破碎）、`wafer_saw`（单晶硅锭 → 硅片×8）、`furnace_station`（石英块 → 熔融石英）、`chemical_engineering`（化学池 43 条 + 冷却液/岩盐）。
- 预览 / 示意图脚本（非数据包真值，未动）：`gen_machine_gui_preview.py`（磁压机、划片机卡片）、`gen_fab_route_preview.py`、`gen_re_preview.py`、`gen_rock_preview.py`、`gen_natural_preview.py`。

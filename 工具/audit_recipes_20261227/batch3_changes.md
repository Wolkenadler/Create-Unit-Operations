# 第 3 批整改变更记录（2026-12-28）

主题：解科研入口死锁（C-01）+ 删除 CVD 氮化硅钝化死路（F-01）+ 晶圆刻蚀药水改氢氟酸（F-02）+ HF 清洗改吃抛光片（F-03）+ 语言同步。

## 1. 改动文件清单

### C-01 科研入口死锁

| 文件 | 改动 |
|---|---|
| `src/main/java/com/rog/unit_operations/multiblock/TransistorComputerLayout.java` | `CABINET_ID` `"v4_cabinet"` → `"v4_cabinet_brick"`；同文件 javadoc / 注释里「奶油柜体 / v4_cabinet」统一改为「砖色耐酸砖柜体 / v4_cabinet_brick」（ROWS 字面量未动，符号计数 V=348 不变）。 |
| `工具/gen_blueprint_transistor.py` | `SYMBOLS["V"]` `"v4_cabinet"` → `"v4_cabinet_brick"`；文件头说明改 `v4_cabinet_brick`。`V4_CONN_IDS` 原本已含 `v4_cabinet_brick`（26 件之一），无需增删。 |
| `src/main/resources/assets/unit_operations/schematics/晶体管计算机蓝图.nbt` | **重新生成**：`transistor_computer 32x5x15 blocks=1288 palette=81 v4_conn=434`，脚本读回校验 + verify_v4_conn 通过。 |
| `预览/新一系-20261227/_work/chemistry_pool/machine.json` | `layout` 全部 `dz:cream` → `dz:brick`、`dg:cream:S` → `dg:brick:S`（地台 33 格 + 折板顶 7 格；其余 token / 空白不动）；`signature` / `palette` / `notes` 奶油 → 砖饰面（耐酸砖）口径，并补一条「饰面换砖修订（2026-12-28）」。 |
| `预览/新一系-20261227/_work/chemistry_pool/design.md` | 顶部补「饰面换砖修订（2026-12-28）」小节（可选同步）。 |
| `src/main/java/com/rog/unit_operations/multiblock/MachineSpecsLibrary.java` | **重新生成**（`python 工具/gen_v5_machine_specs.py`）。仅 `build_chemistry_pool()` 变更：33 格 `v5k_deck_brick` + 7 格 `v5k_foldroof_brick`（无 `v5k_deck_cream` / `v5k_foldroof`）；其余 21 台不变。生成器输出：22+8+1 台、读回解析 OK、幂等 OK。 |
| `MachineSpecsLibrary.java` / `GasMachineSpecs.java` / `MachineSpecs.java` | 运行前后 md5 对比：**只有 `MachineSpecsLibrary.java` 变化**；`GasMachineSpecs.java` 与 `MachineSpecs.java` 字节零变化（注意：三份文件相对 git HEAD 的 diff 为工作区既有改动，非本批产生）。 |
| `src/main/resources/assets/unit_operations/schematics/化学反应池蓝图.nbt` | **重新生成**：`chemistry_pool 7x4x4 blocks=57 palette=35`。全部 40 个 `schematics/*.nbt` 与 `MachineSpecsLibrary/GasMachineSpecs/MachineSpecs` 运行前后 md5 对比，**只有 `化学反应池蓝图.nbt`（与 `MachineSpecsLibrary.java`）变化**，其它蓝图零变化。`gen_blueprint_machines.py` 校验 OK：24 张蓝图共 1250 方块。 |
| `src/main/resources/data/unit_operations/recipe/craft_v4_cabinet_brick.json` / `craft_v5k_deck_brick.json` / `craft_v5k_foldroof_brick.json` | 核对存在且**无氧**：耐酸砖（耐火黏土 + 石英 + 燧石，粉碎高岭土得来）+ 铸石（玄武岩）+ 铁板；无氧气 / 硫酸 / 硼酸 / 石膏前驱。 |

### 研究树前置（`工具/research_tree_data.py`，重跑 `python 工具/gen_research_tree.py`）

| 节点 | 旧前置 | 新前置 |
|---|---|---|
| `chemical_engineering` | `['basic_computing']` | `['basic_computing', 'electrolysis']` |
| `clean_station` | `['chemical_engineering']` | `['chemical_engineering', 'electrolysis']` |
| `cryo_air_tower` | `['electrolysis', 'chemical_engineering']` | `['electrolysis', 'chemical_engineering', 'atmosphere_collector']` |
| `steam_reformer` | `['arc_smelting']` | `['arc_smelting', 'electrolysis', 'chemical_engineering']` |
| `ozone_generator` | `['electrolysis']` | `['electrolysis', 'chemical_engineering']` |
| `ammonia_synthesis_tower` | `['arc_smelting', 'electrolysis', 'steam_reformer']` | `['arc_smelting', 'electrolysis', 'steam_reformer', 'cryo_air_tower']` |
| `atmosphere_collector` | `['basic_computing']` | `['basic_computing', 'electrolysis']` |

- 查环通过：最长深度仍 10（11 列）；前置边 57 → **65**。
- 节点深度变化：`chemical_engineering` 1→2、`clean_station` 2→3、`atmosphere_collector` 1→2；gas 分支各节点深度按链后移（`gas` 泳道同列最多节点数 4→3）。
- `工具/gen_research_tree.py`：期望统计改为 `(205, 170, 28, 7)`；注释里 machine_recipe 62→61（CVD 4→3）。

### F-01 删除 CVD 氮化硅钝化死路

| 文件 | 改动 |
|---|---|
| `src/main/resources/data/unit_operations/recipe/gas_cvd_sin_passivation.json` | **删除**。 |
| `工具/research_tree_data.py` | `cvd_furnace` 节点：`sub`「多晶硅与钝化」→「多晶硅与 SiO₂ 薄膜」；`desc` 改为剩余配方口径（SiHCl3/SiH4 多晶硅 2 条 + SiH4/氧气 SiO2 薄膜 1 条 + 化学池循环回收 3 条；四档钝化走高温炉炉管 `fab_passivate_*`）；`gate` 原文不含 SiN，未改。 |
| `src/main/resources/data/unit_operations/research_tree.json` | **重新生成**：`cvd_furnace` 解锁 8 → **7** 条（中控台 + gas_chem_hcl/sih4/sihcl3 + gas_cvd_siemens_polysilicon / silane_polysilicon / sio2_film）。 |

全仓 `gas_cvd_sin_passivation` 残留引用（仅记录，未改）：
- `src/main/java/com/rog/unit_operations/dev/UnitOperationsSelfTest.java` L33008-33022（第 142 组断言，预计红）。
- `工具/audit_recipes_20261227/` 历史台账：`audit_data.json`（本次 audit 重跑已不含该配方）、`balance_table.json` L33、`dump_chem.md` L156、`findings.json` L113/L217、`findings_seed.json` L32、`batch2a_changes.md` L22/L111。
- `预览/气体管网重置-20261227/方案-v1-自建内核.md` L601；`预览/气体线-20261226/design_data.py` L625、`方案.md` L491；`预览/科技树与计算机-20261226/方案.md` L604（预览/设计档案，未改）。
- 产物 `research_tree.json` 中已无该配方（重新生成后）。

### F-02 晶圆刻蚀药水 氯气 → 氢氟酸

- `fab_etch_10um.json`、`fab_etch_6um.json`、`fab_etch_3um.json`、`fab_etch_1um.json`：仅 `"fluid": "unit_operations:chlorine"` → `"unit_operations:hydrofluoric_acid"`；`station=etch`、ingredients、result、tier_op/layer_op 不变。
- `fab_mask_etch.json` **未动**（仍 `unit_operations:chlorine`）。
- `hydrofluoric_acid` 已注册（`ModFluids` L429-440）；`ProcessStationRecipe` 的 `fluid` 走 `BuiltInRegistries.FLUID` 任意注册流体，`StationBalance.fluidMbOf(ETCH)==250`，`use_hf_clean` 现成参照；未改 Java。
- `research_tree_data.py` `etch_station`：desc 改「四档晶圆刻蚀（10 / 6 / 3 / 1μm，吃氢氟酸湿法刻蚀）与掩模刻蚀（显影后掩模，吃氯气）…」；gate 改「硅片（切片机）+ 氢氟酸（氟石 + 硫酸）」。

### F-03 HF 清洗改吃抛光片

- `use_hf_clean.json`：ingredients 的 `unit_operations:silicon_wafer` → `unit_operations:polished_wafer`；其余不变。
- `research_tree_data.py` `clean_station` desc：「另有氢氟酸清洗工艺（抛光硅片 + 氢氟酸 → 洁净硅片）」。

### 语言同步

- `src/main/resources/assets/unit_operations/lang/zh_cn.json`：同步 `clean_station.desc`、`etch_station.desc`、`cvd_furnace.sub`、`cvd_furnace.desc` 共 4 键（与 `research_tree.json` 逐字一致）。
- `src/main/resources/assets/unit_operations/lang/en_us.json`：同步 `clean_station.desc`（polished wafer + hydrofluoric acid）、`etch_station.desc`（hydrofluoric acid wet etching）、`cvd_furnace.sub/desc`（SiO₂ films、四档钝化走炉管）；保持非空。

### 其它

- `工具/gen_research_tree.py` 期望统计更新；`工具/audit_recipes_20261227/audit_data.json` 由 `audit.py` 只读审计重跑刷新（不含已删配方）。
- 本文件 `工具/audit_recipes_20261227/batch3_changes.md` 新建。

## 2. 新数字汇总

- 研究树：节点 **36**（起点 1 + 研究 35）；最长深度 **10**（11 列）；前置边 **57 → 65**。
- 门禁配方：**206 → 205** = 专有类型 **170**（原 171，−1 条 `gas_cvd_sin_passivation`）+ P1+ 中控台 **28** + 芯片应用 **7**。
- 成本合计不变：**268 卡 · 308,000 FE · 2,625 s**。
- `cvd_furnace` 解锁 **8 → 7**（其中 3 条 machine_recipe + 3 条 gas_chem_* + 1 中控台）。
- 各节点解锁数不变：chemical_engineering 16、clean_station 4、etch_station 7、cryo_air_tower 9、steam_reformer 9、ozone_generator 3、ammonia_synthesis_tower 6、atmosphere_collector 2。
- `chem_pool_*` 与 `gas_chem_*` 归属不变（`chemical_engineering` 仍 16 条）。
- `gen_blueprint_transistor.py`：blocks=1288 palette=81 v4_conn=434。
- `gen_v5_machine_specs.py`：22+8+1 台 OK；`chemistry_pool` 7×4×4 / cells=112 / non-air=57。
- 蓝图重新生成：`化学反应池蓝图.nbt`（57 方块 / palette 35）、`晶体管计算机蓝图.nbt`（1288 方块 / palette 81）；其余 38 个 .nbt 零变化。

## 3. 自检结果

- `python 工具/gen_research_tree.py`：0 报错（查环 / 缺前置 / 重复归属 / 归属统计全过），输出见上。
- `PYTHONIOENCODING=utf-8 python 工具/audit_recipes_20261227/audit.py`：
  - 配方总数 589、类型 19、链 11；
  - 未知物品/流体/气体/标签/机器/工位 **0**；数值越界 **0**；comp 异常 **0**；语言缺失 **0**；未入树自有类型 **0**；门禁指向不存在 **0**（重复组 14、无产出仅消耗 12 均为既有提示项）。
- 临时 python 核对：
  1. `zh_cn` 36 节点 title/sub/desc 与 `research_tree.json` 全等：mismatch=0 / missing=0；`en_us` 36×3 全非空。
  2. `MachineSpecsLibrary.java` 的 `build_chemistry_pool()` 不含 `v5k_deck_cream`、不含 `v5k_foldroof"`；`v5k_deck_brick`×33、`v5k_foldroof_brick`×7。
  3. `TransistorComputerLayout.CABINET_ID == "v4_cabinet_brick"`；`gen_blueprint_transistor.py` `SYMBOLS['V'] == "v4_cabinet_brick"`；`craft_v4_cabinet_brick.json` 存在。
  4. 4 条 `fab_etch_*` 均为 `unit_operations:hydrofluoric_acid` / `station=etch`；`fab_mask_etch` 仍 chlorine；`use_hf_clean` 主料为 `polished_wafer`、流体 HF、产物 `clean_wafer`。
  5. `gas_cvd_sin_passivation.json` 不存在。
  6. `v4_cabinet_brick` / `v5k_deck_brick` / `v5k_foldroof_brick` 合成链无 oxygen / sulfuric_acid / boric_acid 依赖。

## 4. `UnitOperationsSelfTest.java` 预计会红的引用行（只记录，不改 Java）

### 第 138 组（研究树 / ResearchState / ResearchMachine）

| 行号 | 断言摘要 | 原因 / 现状 |
|---|---|---|
| L30195 | 前置引用全部存在（边 57 条） | 实际 **65** 条。 |
| L30209 | 门禁配方 206 条 | 实际 **205**。 |
| L30227 | 解锁配方 id 全部存在、不重复（`ids.size() == 206`） | 实际 **205**。 |
| L30292-30294 | 门禁分类 = 专有类型 171 + 中控台 28 + 芯片应用 7 | 专有类型实际 **170**。 |
| L30350-30353 | 起点时门禁配方全锁（`lockedRecipes == 206`） | 实际 **205**。 |
| L30355-30360 | 化学工程完成后只放行自己的 16 条（锁定 190 条） | 化学工程仍 16 条；锁定实际 `205−16 = 189`。 |
| L30395-30397 | 起点可研究 5 个：chemical_engineering / electrolysis / arc_smelting / atmosphere_collector / bottling_station | 新前置后实际 ready = `[electrolysis, arc_smelting, bottling_station]`。 |
| L30402-30404 | 起点直接入队 `chemical_engineering` 成功 + 重复入队拒绝 | 新前置缺 `electrolysis` → 返回 `MISSING_PREREQ`。 |
| L30407-30410 | nodeState：chemical_engineering `doing` / electrolysis `ready` / zone_refiner `locked` | chemical_engineering 未入队且缺前置 → `locked`。 |
| L30412-30413 | 非队首可移出、队首不可移出（`removeQueued("electrolysis")` 为 true） | 实际队列里只有 `electrolysis`（队首）→ remove 返回 false。 |
| L30430-30431 | `m.enqueue("chemical_engineering") == OK && cards == 24` | 缺前置 → `MISSING_PREREQ`（后续 m 场景连锁红）。 |
| L30433-30435 | 扣 4 卡（24→20）/ 队首 RUNNING / 进度 0 | 队列空，未开始。 |
| L30437-30438 | 15 s 进度 0.5 / FE 11,600 | 同上，进度 0。 |
| L30440-30442 | 完成化学工程 / 废卡 4 / FE 9,600 | 同上。 |
| L30443-30445 | 完成后新可研究：electrolysis / arc_smelting / clean_station / atmosphere_collector / bottling_station | 化学工程未完成；实际 ready 仍为 `[electrolysis, arc_smelting, bottling_station]`（且 clean_station/atmosphere_collector 需 electrolysis）。 |
| L30446-30448 | 事件日志含「开始研究：化学工程」「完成：化学工程」 | 未入队 → 无事件。 |
| L30453-30456 | 连排化学/电解/电弧三连 OK | 首条 chemical_engineering 即 `MISSING_PREREQ`（`&&` 短路后续未入队）。 |
| L30458-30459 | 三连完成后卡 12 / 已完成 3 | 实际卡 24 / 已完成 0。 |
| L30460-30462 | 排入 zone_refiner + magnetic_press OK | 缺 electrolysis/arc_smelting → `MISSING_PREREQ`。 |
| L30464-30469 | zone_refiner 完成（卡 4）/ 压机缺卡 | 连锁失败。 |
| L30472-30473 | 补 8 卡后压机恢复（RUNNING / 卡 4） | 连锁失败。 |
| L30475-30477 | 压机完成 → 已完成 5 个 / 废卡 28 | 连锁失败。 |
| L30510-30511 | 断电跑完三连后 FE 余 400 / 已完成 3 | chemical_engineering 未入队，只完成 2 个，实际 FE 4,400 / 已完成 2。 |
| L30514-30518 | 清洗站 FE 耗尽缺电（进度 ≈6.67%） | 清洗站入队失败（缺 chemical_engineering）→ 无队首任务 / FE 4,400。 |
| L30521-30522 | 外部供电恢复并完成清洗站 | 连锁失败。 |
| L30528-30530 | 废卡 4 → 回收 1 张纸 | mr 的 chemical_engineering 未入队 → spent 0。 |
| L30531-30532 | 卡槽上限 64（现有 20 + 100 → 实际投入 44） | 现有 24，`addCards(100)` 实际返回 40。 |
| L30549-30552 | 快照往返保留队列/进度 0.4 | ms 的 chemical_engineering 未入队 → 队列空。 |
| L30556-30558 | 从读回进度续跑 18 s 完成化学工程 | 连锁失败。 |
| L31038-31040 | 引擎 tick 用含磁带时长（化学工程 15 s 进度 0.90，17.1 s 完成） | hmRun 的 chemical_engineering 入队 `MISSING_PREREQ` → 进度 0。 |

注：第 138 组内 `mo` 过热场景（L30483-30501）、全树自动通关（L30573-30612，模拟 elapsed≈1759 s 仍在 1710–2050 区间）、`longestChain`（L30196-30200，长链仍走 arc_smelting→zone_refiner→crystal_puller 平票先取）、`lockedHint`（L30361-30364）、快照坏存档（L30559-30566）预计**仍绿**。`m.enqueue` 失败后第 138 组各 check 为链式依赖，实际红数可能随实现细节略有出入。

### 第 140 组（晶体管计算机 / 研究界面几何）

| 行号 | 断言摘要 | 原因 / 现状 |
|---|---|---|
| L31214-31221 | 世界 1752×930（compact 1548×818） | `gas` 泳道同列最多节点 4→3，行数少 1：正常世界高 930→**876**，compact 818→**770**（宽不变 1752 / 1548）。 |
| L31230-31239 | 7 泳道行数 1/3/4/2/2/1/1 | gas 泳道行数 4→**3**（1/3/3/2/2/1/1）。 |
| L31268-31274 | 化工与电解首节点在 chem 泳道（`chemSlot.col() == 1`） | `chemical_engineering` 深度 1→**2**。 |

注：
- `TransistorComputerLayout` 相关：L30758 注释、`L30939` 的 `coverOk` 只校验符号 `V/G/X`（未校验方块 id），`L30814/30817` 符号计数 `V=348` 不变 → **预计仍绿**；全仓 selftest 无 `CABINET_ID` 引用。蓝图为纯落盘/大小/gzip 断言（L31346-31349），**预计仍绿**。
- 中控台合成 `H=v4_cabinet` 断言（L32206/32213/33093-33111/35176/36912）与本次改动无关（中控台配方未动），仍绿。

### 第 141 / 142 / 143 / 149 / 151 / 152 组

| 行号 | 断言摘要 | 原因 / 现状 |
|---|---|---|
| L33008-33022 | 第 142 组：`gas_cvd_sin_passivation` 字段断言 | 文件已删，`compactRecipe` 返回 null。 |
| L33576-33579 | 第 143 组：O₂ 去胶 / Cl₂ 刻蚀并行（`fab_etch_10um` 含 `"fluid":"unit_operations:chlorine"`） | 已改 `hydrofluoric_acid`。`L33584-33585` 的 `StationBalance.fluidMbOf(ETCH)==250` 仍绿。 |
| L36192-36195 | 第 151 组：门禁 206 | 实际 **205**（其余 `gas_cryo_extract_*` 归属断言仍绿）。 |
| L37004-37017 | 第 152 组：bottling_station（… 门禁 206） | 实际 **205**（`node.prereq().contains("basic_computing")` 仍真，配方 39 条不变）。 |

### 第 109 / 92 / 97 组等

| 行号 | 断言摘要 | 原因 / 现状 |
|---|---|---|
| L12702-12706 | 第 109 组：`use_hf_clean` 硅片 + HF → clean_wafer | 主料已改 `polished_wafer`（L12698-12701 类型/工位仍绿）。 |
| L7227-7240（其中 L7236） | 4 档 `fab_etch_*`「流体 == unit_operations:chlorine」逐档 check | 4 条均改 `hydrofluoric_acid`，预计红 4 条；L7226 注释仍写氯气。 |
| L8056 附近 | 同一循环的 tier_op/layer_op COPY 断言 | 字段未变，仍绿。 |
| L33834-33839（第 144 组） | zh_cn 36 节点 × 3 键逐字一致 / en 非空 | 已同步，预计仍绿。 |
| L35289-35303（第 149 组） | atmosphere_collector 前置含 basic_computing | 仍含（追加 electrolysis），仍绿。 |
| L30606 | 全树自动通关 35 节点（elapsed 1,710–2,050 s） | Python 模拟 elapsed≈**1759 s**，预计仍绿（真实 Java 需实跑确认）。 |

### 仅注释 / 说明性文字（不改不影响编译，但已过时）

- `UnitOperationsSelfTest.java` L676（「36 节点 / 206 门禁」）、L682（「奶油填充」）、L30134-30135（「206 门禁 / 专有类型 171」）、L30205（「206 = 171…」）、L30234-30236（「17 条 machine_recipe … 17→24」）、L30645（「y=3 奶油顶盖」）、L30757/L30827/L30900/L30939（奶油/v4_cabinet 描述）、L32202/33088（「奶油柜体」中控台合成说明，事实未变）。
- `工具/audit_recipes_20261227/gen_report.py` L349/L416 仍写「科研入口死锁仍未修」「中控台用 v4_cabinet」——报告脚本未重跑，如重出报告需再更新。
- `预览/晶体管-巨构与UI-20261227/gen_preview.py` 仍以 v4_cabinet 描述顶盖（预览设计档案，未改）。

## 5. 遗留疑点

1. `gas_mix_sin_precursor`（气体混配器 5 条之一，输出 SiH₄ 250 / NH₃ 750）唯一消费方原是已删的 `gas_cvd_sin_passivation`，现无下游配方；本批未动（不在 F-01 范围）。`gas_cvd_*` 的 3 条 machine_recipe + `gas_mix_sin_precursor` 的 JEI/研究归属（`gas_mixer` 仍归 5 条）保持原样。
2. `MinicomputerLayout.java` 仍用 `v4_cabinet`（奶油）——本批只按方案改晶体管计算机主机与化学池饰面；如小型机也要脱离吃氧件需另行处理。
3. 自测只能静态 grep 推演，未跑 gradle；第 138 组 `mo` / 全树通关 / 第 140 组蓝图相关预计仍绿但需实跑确认；`ResearchUiLayout.fitZoom`（L31116）宽度主导（worldW 1752 不变），预计仍绿。
4. 预览/设计档案（`预览/气体线-20261226`、`预览/气体管网重置-20261227`、`预览/科技树与计算机-20261226`、`预览/晶体管-巨构与UI-20261227`）仍保留旧配方/旧描述文本，未同步。

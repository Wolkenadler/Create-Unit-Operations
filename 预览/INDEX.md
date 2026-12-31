# 预览/ 设计资料索引

> 人工导航（非生成物）。建立：2026-12-30，依据只读盘点；本次只新建本文件，未改任何现有预览文件。
> 用法：先在本页定位 1–3 个首读文件，再按需打开；不要整目录灌入上下文，不要整读单文件 HTML。

## 0. 读法与红线

- **既有设计稿只读**：`预览/` 是设计稿与设计语言库，不覆盖、不删除、不移动既有文件。新预览只放 `预览/`，等用户确认后再实装。
- **先源后图**：`_shared/{kit.py,render.py,*.md}` 与 `_work/<mid>/{design.md,machine.json,parts.py,_info.md}` 是源真值；`out/`、`summary.json`、`index.html`、`_plan.md`、`_texpool/`、`_views/`、`_tex/`、`preview*.png`、`__pycache__/` 是生成物/缓存/大参考，不要当源，不要整读。
- **单机阅读顺序**：`design.md` → `machine.json`（层图/端口）→ `parts.py`（专属件盒表与六面贴图）→ `out/<mid>_main.png`（参考图）。
- **不要只信文件名/生成页标题**：`_plan.md` 有旧标题，部分 `BRIEF.md` 是模板复制（见 §5）；以 `_work` 实际内容与 `index.html` 的 `<title>` 交叉核对。
- **不盲跑生成器**：先读脚本头与写盘范围；生成器会写盘，有的清理同前缀旧文件。不自动开浏览器，不构建/部署。
- **Git 保护（2026-12-30 起）**：主仓只跟踪白名单（设计语言/设计真值/关键主图 + 本 INDEX；规则见根 `.gitignore`）；完整 `预览/` 另存本地归档仓 `预览归档-20261230.git`（tag `preview-20261230`，不随主仓推送），**需与主仓一起备份**。不要无脑 `git add -f 预览/` 把全部生成物塞进主仓。

## 1. 真值登记（v5）

以下 11 套是 v5 的当前真值源（`新一系-*` 10 套 + `终局奇观-20261228`）。精简源 = 各套 `_shared/*.py`、`_shared/*.md` + `_work/*/{machine.json,parts.py,design.md,_info.md,DESIGN_BRIEF.md}`；共 241 文件 / 4.25 MiB。`out/`、`summary.json`、`index.html`、`_plan.md`、`preview.png`、`__pycache__/` 是生成物/缓存；**out 里的 `*_main.png` 关键参考图另行保留**。日期为源文件最后改动日（本地时间）。

| 套件 | `_work` | 机器 ids | 状态 | 消费工具 | 源最后改动 |
|---|---|---|---|---|---|
| `预览/新一系-20261227/` | `预览/新一系-20261227/_work/` | `arc_furnace`, `chemistry_pool`, `clean_station`, `crystal_puller`, `develop_station`, `die_attacher`, `electrolysis_pool`, `etch_station`, `furnace_station`, `inspect_station`, `magnetic_press`, `mask_writer`, `package_station`, `pellicle_station`, `polisher`, `sorting_table`, `spin_coater`, `sputter_station`, `strip_station`, `tester`, `wafer_saw`, `wire_bonder`, `zone_refiner` | 已实装（23 台） | `工具/v5_textures.py`、`工具/gen_v5_shapes.py`、`工具/gen_v5_machine_specs.py`、`工具/gen_v5_blocks_assets.py` | 2026-12-30 |
| `预览/新一系-气体-20261227/` | `预览/新一系-气体-20261227/_work/` | `ammonia_synthesis_tower`, `atmosphere_collector`, `bottling_station`, `cryo_air_tower`, `cvd_furnace`, `gas_mixer`, `ozone_generator`, `steam_reformer` | 已实装（8 台） | `工具/v5_textures.py`、`工具/gen_v5_shapes.py`、`工具/gen_v5_machine_specs.py`、`工具/gen_v5_blocks_assets.py` | 2026-12-29 |
| `预览/新一系-冶金-20261228/` | `预览/新一系-冶金-20261228/_work/` | `leaching_vat`, `melting_furnace`, `roasting_kiln`, `sintering_furnace`, `vacuum_arc_furnace` | 已实装（5 台） | `工具/v5_textures.py`、`工具/gen_v5_shapes.py`、`工具/gen_v5_machine_specs.py`、`工具/gen_v5_blocks_assets.py` | 2026-12-28 |
| `预览/新一系-机床车床-20261228/` | `预览/新一系-机床车床-20261228/_work/` | `lathe`, `machine_tool` | 已实装（2 台） | `工具/v5_textures.py`、`工具/gen_v5_shapes.py`、`工具/gen_v5_machine_specs.py`、`工具/gen_v5_blocks_assets.py` | 2026-12-28 |
| `预览/新一系-压滤-20261228/` | `预览/新一系-压滤-20261228/_work/` | `filter_press` | 已实装（1 台） | `工具/v5_textures.py`、`工具/gen_v5_shapes.py`、`工具/gen_v5_machine_specs.py`、`工具/gen_v5_blocks_assets.py` | 2026-12-29 |
| `预览/终局奇观-20261228/` | `预览/终局奇观-20261228/_work/` | `aggregation_field`, `bedrock_forge`, `bedrock_foundry`, `molecular_reassembler`, `spatial_compressor`, `void_distillation_tower` | 已实装（6 台，92 专属件） | `工具/v5_textures.py`、`工具/gen_v5_shapes.py`、`工具/gen_v5_blocks_assets.py`、`工具/gen_endgame_machine_specs.py` | 2026-12-30 |
| `预览/新一系-火力发电-20261229/` | `预览/新一系-火力发电-20261229/_work/` | `thermal_power_unit` | 已实装（1 台） | `工具/v5_textures.py`、`工具/gen_v5_shapes.py`、`工具/gen_v5_blocks_assets.py`、`工具/gen_thermal_power_spec.py` | 2026-12-30 |
| `预览/新一系-氢氧燃料电池-20261229/` | `预览/新一系-氢氧燃料电池-20261229/_work/` | `fuel_cell_plant` | 已实装（设计 A，1 台） | `工具/v5_textures.py`、`工具/gen_v5_shapes.py`、`工具/gen_v5_blocks_assets.py`、`工具/gen_fuel_cell_plant_spec.py` | 2026-12-29 |
| `预览/新一系-太阳能光伏电站-20261229/` | `预览/新一系-太阳能光伏电站-20261229/_work/` | `solar_pv_plant` | 已实装（1 台） | `工具/v5_textures.py`、`工具/gen_v5_shapes.py`、`工具/gen_v5_blocks_assets.py`、`工具/gen_solar_pv_plant_spec.py` | 2026-12-29 |
| `预览/新一系-电芯装配线-20261229/` | `预览/新一系-电芯装配线-20261229/_work/` | `battery_cell_line` | **仅设计，未实装** | 无；`工具/v5_textures.py` 的 `EXCLUDE_WORK` 排除 | 2026-12-29 |
| `预览/新一系-氢氧燃料电池-设计B-20261229/` | `预览/新一系-氢氧燃料电池-设计B-20261229/_work/` | `fuel_cell_plant`（同 id 备选） | **未选备选** | 无；`工具/` 与 `src/` 均未引用 | 2026-12-29 |

说明：
- `已实装` = 已在 `工具/` 生成链中读取并实装进 `src/`；`仅设计/备选` 的设计真值仍完整保留，不可删。
- 50 张关键参考主图 = 各套 `_work/<mid>/out/<mid>_main.png`（11 套共 50 张，9,243,451 B / 8.82 MiB）。其余 `out/`（背视、侧视、零件图、summary）可按需重生成，不必整批入库或整读。
- 4 个公因子工具常一起出现：`工具/v5_textures.py`（贴图/部件装载层，读 `新一系-20261227/_shared` 与各套 `parts.py`）、`工具/gen_v5_shapes.py`（→ `V5Shapes.java`）、`工具/gen_v5_machine_specs.py`（→ 机器布局 Java）、`工具/gen_v5_blocks_assets.py`（方块资产）。

## 2. 特殊消费源（工具直接读、不只在 v5 表内）

| 预览源 | 消费工具 | 说明 |
|---|---|---|
| `预览/终局奇观GUI-20261228/_work/<mid>/panel.json` | `工具/gen_endgame_gui_art.py` | 6 台终局 GUI 数据；`<mid>` 同终局 6 台。源目录 `预览/终局奇观GUI-20261228/_work/` 另有 `design.md`、`gen.py`；`_shared/{BRIEF.md,ANIM.md,ANIM_R2.md}` 是规范。 |
| `预览/电力连接器-20261229/_work/power_connectors/parts.py` | `工具/gen_power_connector_assets.py` | hv/uhv 连接器盒表 + 六面 16×16 字符画真值；配套 `预览/电力连接器-20261229/design.md`、`预览/电力连接器-20261229/DESIGN_BRIEF.md`。 |
| `预览/木质研究桌-20261228/_work/texgen.py` | `工具/gen_research_desk_assets.py` | 6 张 bench_* 像素面的设计源；生成器逐字搬入（运行时不读 `预览/`）。 |
| `预览/合成线路-20261226/design_data.py` | `工具/gen_design84_recipes.py`、`工具/check_design84_recipes.py` | 84 条“必做”配方设计源；后续拍板变更（退役、替换、override）登记在 `工具/check_design84_recipes.py`，改配方先读两脚本。 |
| `预览/光刻机结构件/mc/src/main/resources/assets/unit_operations/models/block/` | `工具/gen_part_shapes.py` | 12 件光刻结构件模型源（`casing` 等；另 2 件取 `src`）。`工具/gen_lithography.py` 是旧光刻结构件生成器。 |
| `预览/气体泵/mc/src/main/resources/assets/unit_operations/models/block/pump_r.json`、`预览/气体泵/mc/src/main/resources/assets/unit_operations/textures/block/pump_r.png` | `工具/gen_gas_pump_assets.py` | 旧泵基线模型/贴图输入；2026-12-30 起叠加程序化细化（定案:`预览/气体泵细化-20261230/设计.md`）。 |
| `预览/第四代-材质库-B-20261224/_tex/` | `工具/gen_v4_parts.py`、`工具/gen_v4_console_preview.py` | v4 B 材质库中间真值；由 `工具/gen_v4_materials.py` 生成，先有库才能生成 v4 通用件/中控台预览。 |
| `预览/机床换色/A/textures/`、`预览/基岩合金v2/V4_starforged_white/` | `工具/gen_machine_item_warm.py`；`工具/gen_logo.py`、`工具/gen_logo2.py`、`工具/gen_registration_assets.py` | 旧链参考源/图标输入，非当前 v5 主线；重建历史资产时才需要。 |

> 其他旧生成器也读取各自的历史预览（如 `预览/矿石-资产/`、`预览/机床换色/A/textures/` 等）。重建前用 `工具/` 里的路径常量核对，不在此表穷举。

## 3. 设计语言入口

- **v5 机器总规范（最新）**：`预览/新一系-20261227/_shared/BRIEF.md`、`预览/新一系-20261227/_shared/REVISION.md`、`预览/新一系-20261227/_shared/ROUND3.md`。要点：16×16 每面独立手绘、合并连纹/跨块无缝、原版铁块式底纹、1970s 工业 + Create 的厚实克制、接口不相邻、专属件少而精。
- **同轮副本**：`预览/新一系-气体-20261227/_shared/REVISION.md`、`预览/新一系-气体-20261227/_shared/ROUND3.md`。`BRIEF.md` / `ROUND3.md` 只存在于部分套件（`新一系-20261227`、`新一系-气体-20261227`、`新一系-冶金-20261228`、`新一系-压滤-20261228`、`终局奇观-20261228`）；其余套件的 `_shared/` 只有 `kit.py`、`render.py`、`merge_preview.py`，具体设计读各 `_work/<mid>/design.md`。
- **终局奇观多轮口径**：`预览/终局奇观-20261228/_shared/ROUND3.md`、`预览/终局奇观-20261228/_shared/ROUND4.md`、`预览/终局奇观-20261228/_shared/ROUND5.md`、`预览/终局奇观-20261228/_shared/ROUND6.md`、`预览/终局奇观-20261228/_shared/ROUND7.md`、`预览/终局奇观-20261228/_shared/ROUND8.md`、`预览/终局奇观-20261228/_shared/ROUND9.md`、`预览/终局奇观-20261228/_shared/ROUND10.md`，以及 `预览/终局奇观-20261228/_shared/BRIEF.md`。
- **终局 GUI 动画规范**：`预览/终局奇观GUI-20261228/_shared/ANIM.md`、`预览/终局奇观GUI-20261228/_shared/ANIM_R2.md`、`预览/终局奇观GUI-20261228/_shared/BRIEF.md`。
- **v4 / 风格板**：`预览/第四代-材质风格板-20261224/index.html`、`预览/第四代-材质库-B-20261224/_board.png`、`预览/第四代-材质库-B-20261224/_tex/`。v4 层图真值在 `工具/gen_v4_machines_preview.py`，色板真值在 `工具/v4_textures_v5.py`；`第四代-*` 的预览是工具产物。
- **前一轮（已被新一系否掉，仅作历史）**：`预览/第四代-重做-20261227/_shared/BRIEF.md`。
- **工具侧设计真值**：46 台中控台的老细节做旧与主体色逻辑在 `工具/console_designs/`（m01–m15、group_a–e 等），不在 `预览/`；`预览/终端贴图-20261230/` 只是生成预览。
- **旧记忆（背景，不是最新口径）**：`memory/mc-unit-operations-art.md`（1980s 前的 10-03 美术口径）、`memory/mc-unit-operations-design-language.md`（至 11-25 的早期设计语言）；12-24 之后、尤其 12-27 新一系的 ROUND 口径以本目录为准。

## 4. 主题路由（首读）

- **工艺机 / 光刻机**：`预览/新一系-20261227/_work/`（23 台，重点 `mask_writer`、`etch_station`、`develop_station`、`clean_station`、`sputter_station`、`tester`、`wafer_saw`、`die_attacher`、`wire_bonder`、`package_station`）；单机首读 `_work/<mid>/design.md`。光刻 GUI：`预览/光刻机GUI-20261230/index.html`、`预览/光刻机GUI-20261230/gen_preview.py`。旧光刻概念：`预览/第四代-光刻机-20261226/_plan.md`、`预览/光刻机结构件/`。上游/器件：`预览/直拉炉-外观/`、`预览/丝锥重画/`、`预览/芯片链/`、`预览/芯片链-写实重制/`、`预览/精密电子/`。
- **气体线**：真值 `预览/新一系-气体-20261227/_work/`（8 台）。机制方案：`预览/气体管网重置-20261227/方案.md`、`预览/气体管网重置-20261227/_impl_decisions.md`、`预览/气体管网重置-20261227/储气罐-重置/design.md`。美术：`预览/气体泵细化-20261230/设计.md`、`预览/气体线美术重画-20261228/design.md`。界面/数值：`预览/智能气体管道选气GUI-20261229/设计.md`、`预览/深冷空分塔分气能力-20261229/设计.md`、`预览/混合气配色-20261229/设计.md`。历史：`预览/气体线-新版-20261226/`、`预览/气体线-新版四台-20261226/`、`预览/气体线-20261226/`。
- **研究 / 计算机**：`预览/研究界面-20261230/说明.md`（12-30 定稿；同目录 `app.js`、`tree-data.js`、`style.css`、`node-icons.js` 为可交互原型源；`截图-审查后-T0-整屏.png` 等为证据图）。`预览/木质研究桌-20261228/_work/texgen.py`（木质研究桌设计源）。`预览/计算设备新架构-20261228/index.html`、`预览/科技树与计算机-20261226/方案.md`、`预览/晶体管计算机-实装-20261226/方案.md`、`预览/晶体管-巨构与UI-20261227/index.html`、`预览/小型机-20261227/index.html`、`预览/数据线场景v2-20261228/index.html`。
- **终局 / 奇观**：真值 `预览/终局奇观-20261228/_work/`（6 台）；总览 `预览/终局奇观-20261228/index.html`。材料/实施：`预览/终局材料与奇观-20261228/impl_data.md`、`预览/终局材料与奇观-20261228/IMPLEMENT.md`。GUI：`预览/终局奇观GUI-20261228/_work/`（`panel.json` 为源），`预览/终局奇观GUI-20261230-按钮图标/index.html`、`预览/终局奇观GUI-20261230-按钮图标/interactive.html`。基岩合金：`预览/基岩合金工艺审计-20261230/工艺依据表.md`、`预览/基岩合金配方线路-20261230/index.html`、`预览/基岩合金加码-20261230/index.html`。
- **GUI / 中控台 / 试玩**：中控台生成预览 `预览/终端贴图-20261230/index.html`（源在 `工具/console_designs/`）；`预览/机器UI总览/index.html`、`预览/机器GUI定制-20261226/index.html`、`预览/第四代-统一中控台-20261224/index.html`。专题 GUI：`预览/光刻机GUI-20261230/index.html`、`预览/研究界面-20261230/index.html`、`预览/火力发电GUI-20261229/index.html`、`预览/氢氧燃料电池GUI-20261229/index.html`、`预览/深冷空分塔GUI-20261229/index.html`、`预览/太阳能光伏电站GUI-20261229/index.html`、`预览/智能气体管道选气GUI-20261229/index.html`、`预览/电芯装配线GUI-20261229/index.html`（自标未实装）。试玩源：`预览/其他GUI交互模拟-20261230/index.html`、`预览/其他GUI交互模拟-20261230/interactive.html`、`预览/其他GUI交互模拟-20261230/app.js`、`预览/其他GUI交互模拟-20261230/gen_interactive.py`；`预览/终局奇观GUI-20261230-按钮图标/gen_interactive.py`、`预览/终局奇观GUI-20261230-按钮图标/interactive.html`；hub：`预览/交互试玩-20261230/index.html`（同目录 `终局奇观6台.html`、`其他机器GUI.html` 与两处 `interactive.html` 字节一致，可重生成）。手册：`预览/工法手册/`、`预览/手册/`、`预览/工法手册-主页/`、`预览/手册配图/`。
- **前期 / 平衡 / 审计**：`预览/前期生存与正反馈-20261228/index.html`、`预览/前期线路与后续-20261228/index.html`、`预览/L3-有机化工-20261228/index.html`、`预览/倍矿/index.html`。配方：`预览/合成线路-20261226/方案.md`、`预览/化学池配方-20261226/方案.md`。审计：`预览/本轮改动汇报-20261230/index.html`、`预览/配方审计汇报-20261230/index.html`、`预览/配方绕路审计-20261230/报告.md`、`预览/配方与物品丰富度审计-20261230/报告.md`、`预览/近似重复物品与配方审计-20261230/报告.md`、`预览/配方合理性审计-20261227/index.html`、`预览/基岩合金工艺审计-20261230/工艺依据表.md`、`预览/沉睡资产审查-20261230/报告.md`、`预览/内存句柄审计-20261229/报告.md`、`预览/动态死循环审计-20261229/报告.md`、`预览/多方块端口自测-20261229/报告.md`。

## 5. 生成链与坑

### 5.1 生成链（只登记关系；不要据此直接批量跑）

- **v5 机器/方块**：`预览/新一系-20261227/_shared/kit.py` + 各套 `_work/*/parts.py` → `工具/v5_textures.py` → `工具/gen_v5_shapes.py`（`V5Shapes.java`）/ 各专用 spec 工具；`工具/gen_v5_machine_specs.py` → MachineSpecs Java；`工具/gen_v5_blocks_assets.py` → blockstate/model/texture/lang/loot。
- **专用布局 spec**：终局 → `工具/gen_endgame_machine_specs.py`；火电 → `工具/gen_thermal_power_spec.py`；氢氧 → `工具/gen_fuel_cell_plant_spec.py`；光伏 → `工具/gen_solar_pv_plant_spec.py`。它们都读对应 `_work/<mid>/machine.json` + `parts.py`。
- **渲染/预览**：套件内 `_shared/render.py` 读真值生成 `_work/<mid>/out/`（`<mid>_main.png`、`_back.png`、`summary.json`）；`_shared/merge_preview.py` 汇总 `index.html`、`_plan.md`。这些是输出，不是真值；`render.py` 亦承担接口/悬空/连通性校验。
- **v4**：层图与色板真值在 `工具/gen_v4_machines_preview.py`、`工具/v4_textures_v5.py`；`工具/gen_v4_materials.py` 生成 `预览/第四代-材质库-B-20261224/_tex/`，再被 `工具/gen_v4_parts.py`、`工具/gen_v4_console_preview.py` 消费。`预览/第四代-*` 的 HTML/PNG 多为可重生成的视图。
- **其他**：GUI 面板 → `工具/gen_endgame_gui_art.py`；连接器 → `工具/gen_power_connector_assets.py`；木质研究桌 → `工具/gen_research_desk_assets.py`；84 配方 → `工具/gen_design84_recipes.py`；光刻结构件 → `工具/gen_part_shapes.py`；气体泵 → `工具/gen_gas_pump_assets.py`；中控台终端 → `工具/console_designs/` 经 `工具/gen_console_terminal_assets.py`。

### 5.2 已知坑（务必先看）

- **`_plan.md` 旧标题**：`预览/新一系-20261227/_plan.md` 首行仍为“第四代机器重做 · 总层图与设计说明（2026-12-27）”，并把预览指向 `预览/第四代-重做-20261227/`；`预览/新一系-20261227/_shared/merge_preview.py` 的头部/汇总标题也残留“第四代”。该套 `index.html` 标题是正确的“新一系”；以 `_work`/`index.html` 为准。`预览/新一系-气体-20261227/_shared/merge_preview.py` 同样有旧标题残留。不要据 `_plan.md` 标题判断资料版本。
- **BRIEF 模板错位**：`预览/新一系-气体-20261227/_shared/BRIEF.md` 头部仍写工作目录 `预览/新一系-20261227/`；`预览/终局奇观-20261228/_shared/BRIEF.md` 标题仍是“新一系 · 冶金缺失机器 · 共 5 台”且路径指向 `预览/新一系-冶金-20261228/`。这是复制模板，不代表收录归属；归属看 `_work/<mid>/` 与 `index.html`。
- **kit 多副本、5 种内容**：共 13 份 `_shared/kit.py`，内容分 5 组：① `预览/新一系-20261227/_shared/kit.py`；② `预览/新一系-火力发电-20261229/_shared/kit.py` + `预览/终局奇观-20261228/_shared/kit.py`；③ `预览/新一系-气体-20261227/_shared/kit.py`、`预览/新一系-冶金-20261228/_shared/kit.py`、`预览/新一系-机床车床-20261228/_shared/kit.py`、`预览/新一系-压滤-20261228/_shared/kit.py`、`预览/新一系-电芯装配线-20261229/_shared/kit.py`、`预览/新一系-氢氧燃料电池-20261229/_shared/kit.py`、`预览/新一系-太阳能光伏电站-20261229/_shared/kit.py` + `预览/电力连接器-20261229/_shared/kit.py`；④ `预览/新一系-氢氧燃料电池-设计B-20261229/_shared/kit.py`；⑤ `预览/第四代-重做-20261227/_shared/kit.py`。改 kit 前先比对各组，别假定完全相同。
- **电芯装配线仅设计**：`预览/新一系-电芯装配线-20261229/_work/battery_cell_line/` 的 `machine.json`/`parts.py`/`design.md` 是未实装真值；`工具/v5_textures.py` 的 `EXCLUDE_WORK` 排除了 `battery_cell_line`。不要把它当成已生成 src 资产，也不要删。
- **氢氧设计B未选**：`预览/新一系-氢氧燃料电池-设计B-20261229/_work/fuel_cell_plant/` 未被 `工具/` 或 `src/` 引用；实装与消费的是 `预览/新一系-氢氧燃料电池-20261229/_work/fuel_cell_plant/`（设计 A）。B 只作备选/设计语言参考。
- **第四代-重做是被否的上一轮**：`预览/第四代-重做-20261227/` 有自己的 `_work` 真值与 `_shared/merge_preview.py`，但当前 `工具/v5_*` 不消费它；新一系 BRIEF 明确要求“不要参考第四代重做”。不要把它当 v5 的替代真值。
- **不要整读生成物**：`预览/第四代-机器-20261224/_texpool/`（8,507 文件）与 `预览/第四代-端口-20261225/_texpool/`（2,022 文件）是贴图池；`预览/23台视觉审计-20261126/index.html` 9.03 MB；各套 `_plan.md`、`index.html`、`out/`、`preview.png`、`__pycache__/` 都含大量生成/内嵌数据，不作为源阅读或入库主体。
- **终端贴图不是源**：`预览/终端贴图-20261230/index.html` 由 `工具/console_designs/` 生成；要改 46 台中控台终端，读工具目录，不要改该预览页。
- **研究界面/试玩是已成稿的源**：`预览/研究界面-20261230/` 的 `app.js`、`tree-data.js`、`style.css`、`说明.md` 与 `预览/其他GUI交互模拟-20261230/` 的 `app.js`、`gen_interactive.py`、`template.html`、`assets/` 是当前源，不是纯生成壳；不要把 `interactive.html`（生成结果）当唯一源。
- **配方 84 条有 override**：`预览/合成线路-20261226/design_data.py` 是只读设计源，但后续拍板变更在 `工具/check_design84_recipes.py` 中登记，不要只改/只读 design_data。
- **改任何生成器前**：确认写盘范围、幂等性与清理前缀；是否需先重跑贴图生成器。此索引不授权运行。

## 6. 当前与历史速查（2026-12-30）

- **最新定稿/实装相关**：`预览/研究界面-20261230/`、`预览/光刻机GUI-20261230/`、`预览/特殊基座-ROUND16-当前效果/`、`预览/交互试玩-20261230/`、`预览/其他GUI交互模拟-20261230/`、`预览/终端贴图-20261230/`、`预览/气体泵细化-20261230/`、`预览/金属类物品贴图-20261230/`、`预览/金属锭贴图统一-20261230/`。
- **独立试作（非设计真值）**：`预览/贴图试作-20261230/` 为 2026-12-30 的物品贴图能力检验（石墨电极/阳极泥 16×16 PNG + 8× 放大 + 联系表），未参考现有美术资产，仅作试作，不写入游戏资源、不作既定风格。
- **历史/返工备份**：`预览/特殊基座-ROUND13-当前效果/`、`预览/特殊基座-ROUND14-当前效果/`、`预览/特殊基座-ROUND15-当前效果/`、`预览/_特殊基座返工-20261230/`、`预览/_贴图审查-20261122/`、`预览/_贴图清洗-20261122/`、`预览/第四代-机器-20261224/`、`预览/第四代-贴图重画试验-20261226/`、`预览/第四代-贴图重画试验2-低噪-20261226/`、`预览/第四代-贴图重画试验3-规律-20261226/`、`预览/第四代-贴图重画试验4-原版贴合-20261226/`、`预览/第四代-贴图重画试验5-多块-20261226/`、`预览/第四代-重做-20261227/`、`预览/视觉修正-20261126/`、`预览/视觉第二版-设计提案-20261127/`、`预览/视觉第三版-全新-20261224/`、`预览/气体线-新版-20261226/`、`预览/气体线-新版四台-20261226/`、`预览/机床换色/`、`预览/机床换色A-线条/`、`预览/物品换暖/`、`预览/机器/`。
- **维护约定**：新增真值/套件时，在 §1 增行；新增设计规范时在 §3 加链接；改旧稿前先确认是否只是生成物。本文件只做导航，不替代交接。

---
*本索引中的每个具体路径均来自对 `预览/` 的只读扫描；机器 ids、ROUND 文件名、日期与消费工具均已对照实际文件。*

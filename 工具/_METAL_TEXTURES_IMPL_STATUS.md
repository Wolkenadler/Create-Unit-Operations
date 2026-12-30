# 金属类物品贴图立体化实装状态（2026-12-30）

## 结论

- **本轮共实装/升级 110 张贴图**：
  - `预览/金属类物品贴图-20261230/proposed/` 全部 **91 件**候选（原 76 件：37 核心拟改 + 39 外部粉类；后追加 15 件：3 硅锭 + 引线框架/靶材 3 件 + 机床刀具零件 8 件 + 阳极泥 1 件）逐件写入 `src/main/resources/assets/unit_operations/textures/item/<id>.png`，与 proposed **逐像素 RGBA 一致**（3 件硅锭且 PNG 字节一致）。
  - 追加要求：**19 件既有原版风金属锭**统一升级为最新 `make_vanilla_box_ingot(..., "6")` 原版 `iron_ingot` 斜放长方体透视（沿用各自原 6 阶配色，不换颜色；`high_purity_copper_ingot` 原亮档 `(240,184,120)` 收敛为 `(238,184,120)`），同时更新了 `预览/金属锭贴图统一-20261230/` 的预览与对照（共 26 件：4 件改造型 + 19 件升级 + 3 件硅锭）。
- **不改**：`bedrock_alloy_ingot`（用户确认不改）；已成熟 5 件（`ndfeb_alloy` / `ndfeb_magnet` / `sponge_iron` / `titanium_sponge` / `bedrock_gold_composite`）；电池电极材料 6 件（`lco_cathode` / `lfp_cathode` / `ncm_precursor` / `ncm_cathode` / `sodium_cathode` / `sulfur_carbon_cathode`）；其它非金属/边界物品（`data_cable` / `nd_laser_rod` 等）。
- 未运行 gradle / `构建并自证.sh`；未改 `UnitOperationsSelfTest.java`；未部署、未 commit。

## 已实装清单（110 张）

### A. 金属类预览 91 件（= proposed 全部）

1. **板/片/箔/覆铜层压板（3）**：`aluminum_foil`、`lithium_foil`、`copper_clad_laminate`（Create 金属板式斜置带厚度板片；覆铜板沿用原 4 色）
2. **电极类（4）**：`copper_anode`、`copper_cathode`、`spent_anode`、`graphite_electrode`（新电极角色网格）
3. **阳极泥（1，追加）**：`anode_slime`（原版红石粉 88px 轮廓模板湿泥堆，variant 1）
4. **导线类（3）**：`bond_wire`、`hv_wire`（CreateAddition copper_wire 线股）、`uhv_wire`（electrum_wire 线股 + 琥珀金环/紫铜压箍）
5. **金属粒（6）**：`tin_nugget`、`lead_nugget`、`silver_nugget`、`nickel_nugget`、`manganese_nugget`、`cobalt_nugget`（vanilla/Create 单体金属粒模板）
6. **粉类专组（52）**：全部改为原版红石粉 88px 轮廓模板重新着色（6 阶原色板，堆内同色孤立 0，无散粒）
   - 核心 13：`molybdenum_powder`、`tungsten_powder`、`ndfeb_powder`、`rare_earth_phosphor`、`bauxite_dust`、`graphite_powder`、`tungsten_concentrate`、`molybdenum_concentrate`、`hydrogen_storage_alloy`、`hard_phase_blend`、`special_steel_binder`、`precious_metal_concentrate`、`re_grain_refiner`
   - 外部 39：`fluorite_dust`、`sulfur_dust`、`titanium_dioxide`、`quartz_dust`、`talc_powder`、`borax_dust`、`alumina`、`refined_fluorite`、`refined_pyrite`、`refined_borax`、`refined_apatite`、`chromium_oxide`、`manganese_dioxide`、`lead_oxide`、`molybdenum_oxide`、`tungsten_oxide`、`zinc_oxide`、`lithium_carbonate`、`sodium_carbonate`、`lithium_hydroxide`、`iron_phosphate`、`rare_earth_hydroxide`、`rare_earth_sulfate`、`cerium_oxide`、`neodymium_oxide`、`lanthanum_oxide`、`naphthoquinone`、`molding_compound`、`roasted_spodumene`、`roasted_bastnasite`、`stone_grit`、`tailings`、`iron_slag`、`leach_residue`、`smelt_slag_cassiterite`、`smelt_slag_galena`、`smelt_slag_cobalt`、`smelt_slag_nickel`、`smelt_slag_manganese`
7. **坯/块/配料/零件（7）**：`electrolytic_copper`（精炼铜，原版铁锭 6 阶铜色）、`ndfeb_green_compact`、`tungsten_carbide`、`special_steel_billet`、`composite_sintered_billet`、`composite_green_compact`、`special_steel_part`、`composite_feed`
   - 注：`electrolytic_copper` 与 `ndfeb_green_compact` 按 proposed 走 `make_vanilla_ingot` 斜置 3D 长条；加码包 5 件按 proposed 走 `make_vanilla_ingot` + 2px 点缀色（与 proposed 一致，未改画法）。
8. **硅锭（3，追加且已按 proposed 最新 PNG）**：`silicon_ingot`、`purified_silicon_ingot`、`monocrystal_silicon_ingot`（`make_vanilla_box_ingot(..., "6")`，沿用原 3 色补阶 6 阶；silicon 与 purified 保留轻微冷亮区分）
9. **引线框架 / 靶材（3，追加）**：`lead_frame`（斜放矩形金属框 3D）、`chromium_target`、`chromium_oxide_target`（斜放圆盘靶片 3D）
10. **机床刀具/零件（8，追加）**：`drill_bit`、`milling_cutter`、`turning_tool`、`tap`、`bending_die`、`grinding_wheel`、`spindle_blank`、`ball_screw`（各自形状 3D 透视网格，沿用原色板，亮档 ≤238）

### B. 19 件金属锭升级（最新原版铁锭斜放长方体透视，`style="6"`）

`tin_ingot`、`lead_ingot`、`silver_ingot`、`solder_ingot`、`nickel_ingot`、`manganese_ingot`、`cobalt_ingot`、`tungsten_ingot`、`titanium_ingot`、`molybdenum_ingot`、`nickel_superalloy_ingot`、`high_purity_iron_ingot`、`high_purity_copper_ingot`（亮档 240→238）、`high_purity_zinc_ingot`、`platinum_ingot`、`palladium_ingot`、`rhodium_ingot`、`iridium_ingot`、`neodymium_metal`

（此前已实装的 4 件 `chromium_ingot` / `bronze_ingot` / `aluminum_ingot` / `special_steel_ingot` 保持原实现，本次未动。）

## 生成器改动（真值）

- **`工具/gen_fab_items.py`**
  - 新增共用模板：`make_sheet`（斜置金属板，`PLATE_ROLES`）、`make_electrode`（电极 4 种）、`make_nugget`、`make_wire` / `make_wire_rows` + `despeckle`（WIRE_RANKS / COPPER_WIRE_RANKS / ELECTRUM_WIRE_RANKS）、`make_redstone_powder`（内嵌原版红石粉 88px 轮廓 `REDSTONE_ROWS` + `REDSTONE_RANK_MAPS`）、`make_grid_image` + 网格数据（`LEAD_FRAME_*` / `TARGET_*` / 8 件机床工具 `MACHINE_TOOL_GRIDS`）。
  - `items()`：新增 `bond_wire`、`lead_frame`、8 件机床工具写口；`chromium_target` / `chromium_oxide_target` 改网格；`quartz_dust` / `naphthoquinone` / `chromium_oxide` / `molding_compound` / `precious_metal_concentrate` / `leach_residue` / 5 件 `smelt_slag_*` 改红石粉模板；`purified_silicon_ingot` / `monocrystal_silicon_ingot` 及 `platinum` / `palladium` / `rhodium` / `iridium_ingot` 改 `make_vanilla_box_ingot(..., "6")`；新增硅锭/粉体色板常量。
  - `write_model()` 对既有 `minecraft:item/generated` 模型的 id（`bond_wire` / `lead_frame` / 8 工具）保持原模型字节不变；`save` / 写模型 / manifest 均 `_write_if_changed`。
- **`工具/gen_litho_process_assets.py`**：`make_silicon_ingot()` 改为 `gen_fab_items.make_vanilla_box_ingot(F.SILICON_INGOT_PALETTE, "6")`（延迟导入避免循环 import）；`write_model` / `save` 改 `_write_if_changed`。
- **`工具/gen_battery_materials_assets.py`**：`aluminum_foil` / `lithium_foil` → `F.make_sheet`；`hydrogen_storage_alloy` 及 7 件粉/氧化物/盐类（`manganese_dioxide` / `lead_oxide` / `sodium_carbonate` / `roasted_spodumene` / `lithium_carbonate` / `iron_phosphate` / `lithium_hydroxide`）→ `F.make_redstone_powder`（`POWDER_REDSTONE_SPECS`）。原有幂等写入保留。
- **`工具/gen_electrolysis_assets.py`**：`copper_anode` / `copper_cathode` / `spent_anode` / `graphite_electrode` → `F.make_electrode`；`electrolytic_copper` → `F.make_vanilla_ingot(ELECTROLYTIC_COPPER_PALETTE)`；`anode_slime` → `F.make_redstone_powder(湿泥 6 阶, 1)`；`_save` / 对照图 / manifest 改 `_write_if_changed`。
- **`工具/gen_organic_items.py`**：`copper_clad_laminate` → `F.make_sheet(原 4 色)`；纹理 / 模型 / manifest 改 `_write_if_changed`。
- **`工具/gen_ore_samples.py`**：6 粒 → `make_nugget`；`tungsten_concentrate` / `molybdenum_concentrate` / `borax_dust` / `fluorite_dust` / `sulfur_dust` / `titanium_dioxide` / 4 件 `refined_*` 粉 → `make_redstone_powder`；7 件矿石锭 `make_ingot_item` 及对照图回退 → `make_vanilla_box_ingot(..., "6")`；`save_png` / 复制到 src / 证据图 / report / manifest 改内容比对幂等写。
- **`工具/gen_re_chain_items.py`**：`roasted_bastnasite` / `rare_earth_hydroxide` / `rare_earth_sulfate` / `cerium_oxide` / `neodymium_oxide` / `lanthanum_oxide` / `rare_earth_phosphor` / `ndfeb_powder` → `make_redstone_powder`；`ndfeb_green_compact` → `make_vanilla_ingot`（按 proposed）；`neodymium_metal` → `make_vanilla_box_ingot(nd_palette, "6")`；模型 / 纹理 / manifest 改 `_write_if_changed`。
- **`工具/gen_endgame_items_fluids.py`**：`hard_phase_blend` / `re_grain_refiner` / `special_steel_binder` → `make_redstone_powder`；`tungsten_carbide` 与加码包 `special_steel_billet` / `composite_sintered_billet` / `composite_green_compact` / `special_steel_part` / `composite_feed` → `make_vanilla_ingot`（加码 5 件 + 2px 点缀色，与 proposed 一致）；移除这 6 件 + `special_steel_binder` 的内嵌 base64（仅 `silicon_carbide` / `sic_whisker` 保留）；新增 `validate_image`；`write_png_if_changed` 改为内存比对（不再产生临时文件）。
- **`工具/gen_power_connector_assets.py`**：导线图标改用 `F.make_wire_rows` + `WIRE_ICON_SPECS`（copper_wire / electrum_wire 线股网格、原色板 + uhv overlay），不再读取预览 `gen_index.py` 的旧导线行；既有 `write_if_changed` 保留。
- **`工具/gen_rock_assets.py`**：`graphite_powder` / `bauxite_dust` / `alumina` → `make_redstone_powder`；PNG/JSON/证据图写口改 `_write_if_changed`。
- **`工具/gen_industrial_rock_assets.py`**：`talc_powder` → `make_redstone_powder`；`GLASS` 改有序 tuple（消除 set 迭代跨进程随机导致证据图不幂等）；写口改 `_write_if_changed`。
- **`工具/gen_low_grade.py`**：`stone_grit` / `tailings` → `make_redstone_powder`；写口改 `_write_if_changed` 并打印实际写入数。
- **`工具/gen_purified_materials.py`**：`iron_slag` / `zinc_oxide` → `make_redstone_powder`；3 件高纯锭 → `make_vanilla_box_ingot(..., "6")`，`high_purity_copper_ingot` 亮档 `(240,184,120)→(238,184,120)`；纹理/模型/证据图/report/manifest 改 `_write_if_changed`。
- **`工具/gen_advanced_materials.py`**：`tungsten_oxide` / `molybdenum_oxide` / `tungsten_powder` / `molybdenum_powder` → `make_redstone_powder`；`tungsten_ingot` / `titanium_ingot` / `molybdenum_ingot` / `nickel_superalloy_ingot` → `make_vanilla_box_ingot(..., "6")`；写口改 `_write_if_changed`。
- **`工具/gen_tap.py`**：`build()` 改为复用 `F.MACHINE_TOOL_GRIDS["tap"]` 3D 网格；纹理/对照图改 `_write_if_changed`。

## 一致性与幂等验证

- **src 变化面**：会话开始快照 vs 实装后：`src/main/resources` 仅 **110 张 `textures/item/*.png`** 内容变化；新增 0 / 删除 0；模型/JSON/lang/其它资源 0 变化。
- **proposed 一致性**：91/91 与 `proposed/` **RGBA 逐像素一致**；3 件硅锭 PNG 字节也一致。19 件升级锭与 `预览/金属锭贴图统一-20261230/proposed` 一致。
- **幂等**：15 个生成器（`gen_fab_items`、`gen_litho_process_assets`、`gen_battery_materials_assets`、`gen_electrolysis_assets`、`gen_organic_items`、`gen_ore_samples`、`gen_re_chain_items`、`gen_endgame_items_fluids`、`gen_power_connector_assets`、`gen_rock_assets`、`gen_industrial_rock_assets`、`gen_low_grade`、`gen_purified_materials`、`gen_advanced_materials`、`gen_tap`）全量连跑后：第二次对 `src/main/resources` + `工具` + `预览` 共 42839 个文件做 mtime_ns + md5 快照对比，**变化 0、新增 0、删除 0**（所有写口内容相同即跳过；`gen_low_grade` 输出 `written: 0 files`）。
- **约束**：110 张新图全部满足 16×16 RGBA 透明底、四角透明、3–7 色、逐通道 ≤238、同色 8 邻孤立 0、全透明 8 邻孤立 0；与 src 其它物品贴图像素 md5 无碰撞（新图参与检查均唯一）。`high_purity_copper_ingot` 240→238。
- 说明：`gen_rock_assets.py` / `gen_ore_samples.py` / `gen_purified_materials.py` / `gen_industrial_rock_assets.py` / `gen_battery_materials_assets.py` / `gen_electrolysis_assets.py` / `gen_tap.py` 的**生成器自有预览/证据图**（`预览/矿石-资产`、`预览/岩石-资产`、`预览/电解贴图`、`预览/储能电池-20261229/materials_preview.png`、`预览/丝锥重画`）随生成器真值同步更新，属生成器输出，非其它域修改；其余预览/资产未动。

## 被跳过 / 保持不动项及原因

| id | 原因 |
|---|---|
| `bedrock_alloy_ingot` | 用户明确确认「基岩合金不改」 |
| `ndfeb_alloy` / `ndfeb_magnet` / `sponge_iron` / `titanium_sponge` / `bedrock_gold_composite` | 已成熟 5 件，proposed 未包含，保持不动 |
| `lco_cathode` / `lfp_cathode` / `ncm_precursor` / `ncm_cathode` / `sodium_cathode` / `sulfur_carbon_cathode` | 电池电极材料 6 件，非粉类，保留原图 |
| `data_cable` / `nd_laser_rod` 等非金属/边界件 | 未纳入本轮 91 件 proposed，保持原图 |
| 机床方块结构件及非工具物品 | 不在 proposed，保持原图 |

## 预览更新

- `预览/金属类物品贴图-20261230/`：`build_preview.py` 增加实装判定（候选与 src 同件同图 ⇒ 已实装），重跑生成：
  - `metrics.json`：`implemented_count=91`、`implemented_items`（91 项）、`not_implemented_proposal_items=[]`，`inventory` / `changed_items` / `powder_all` 每条带 `implemented`；`md5_checks` 全通过、无新碰撞。
  - `index.html`：卡片/表格/粉类表全部标「已实装」，页头/统计/图题改为已实装口径（仅已成熟 5 件 + 基岩合金列「未实装（保留原图）」）。
- `预览/金属锭贴图统一-20261230/`：`build_preview.py` 增加 `UPGRADED_METALS`（19 件，style 6 原 6 阶配色）并更新硅锭为已实装 6 阶方案；重跑生成：
  - `metrics.json`：`implemented_count=26`、`implemented_metals`（26 = 4 改造型 + 19 升级 + 3 硅锭）、`previously_implemented_metals`（4）、`upgraded_metals`（19）、`implemented_silicon`（3）、`kept_metals=["bedrock_alloy_ingot"]`；`src_checks` 26/26 `src_matches_proposed_pixels=true`。
  - `index.html` 与拼图 01–08 重出：19 件标「已升级新立体化」、3 件硅锭标「已实装」、基岩合金保持「不改」。

## 自测（`UnitOperationsSelfTest.java`，未修改）待改条目

已 grep 全文核对与本轮贴图相关的断言：

- **🔴 第 171 组 导线图标（待改）**：断言 `opHv >= 60 && opUhv >= 60`。新方案 `hv_wire` 不透明 64 px 通过；**`uhv_wire` 不透明 51 px < 60 → 会红**。需自测把 `opUhv` 下限调到 ≤51（或按新线股网格重定阈值）；其余同组断言（16×16、角点透明、通道 ≤238、两枚不同、模型 `minecraft:item/generated`）均通过。
- **第 114 组 稀土链 14 图标**（含改动的 `roasted_bastnasite` / `rare_earth_hydroxide` / `rare_earth_sulfate` / `cerium_oxide` / `neodymium_oxide` / `lanthanum_oxide` / `rare_earth_phosphor` / `ndfeb_powder` / `ndfeb_green_compact` / `neodymium_metal`）：近白 0 / iso 0 全部通过。
- **第 160 组 `bronze_ingot`**：16×16 / 3–7 色 / ≤238 / 同色 8 邻孤立 0 —— 新图 4 色 max 226 iso 0，通过。
- **第 170 组 电池材料 31 张贴图**：16×16 通过；31 张像素哈希两两不同通过（改动的 10 件仍唯一）。
- **第 161 组**：4 件手绘 + 加码包 9 件仅存在性/模型/lang 检查，全部通过。
- 19 件升级锭、3 件硅锭、引线框架/靶材/机床工具/阳极泥：未发现依赖旧色数/哈希/文件字节的断言（仅配方/存在性引用）；无需改。确认 `high_purity_copper_ingot` 无贴图旧色断言。

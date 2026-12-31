# 金属锭立体化实装状态（2026-12-30）

## 结论

- 已实装 4 件金属锭（按原版 `iron_ingot` 长方体透视重做，仅造型/像素布局变化，配色沿用原锭）：
  `chromium_ingot`、`bronze_ingot`、`aluminum_ingot`、`special_steel_ingot`。
- 不改：`bedrock_alloy_ingot`（src 保留原画法）、19 件既有原版风金属锭。
- 未纳入：3 件非金属硅锭（`silicon_ingot` / `purified_silicon_ingot` / `monocrystal_silicon_ingot`），src 保持原样。
- 未运行 gradle / 构建自证；未部署、未 commit。

## 实装改动

| id | 生成器 / 入口 | 造型实现 | 色板（暗→亮） |
|---|---|---|---|
| `chromium_ingot` | `工具/gen_fab_items.py` | `make_vanilla_box_ingot(INGOT_PALETTES["chromium_ingot"], "6")` | 6 阶：原 3 色 + 同色相插值补阶，最高档收敛 `(232,236,238) ≤238` |
| `bronze_ingot` | `工具/gen_early_game_assets.py` | `F.make_vanilla_box_ingot(BRONZE_INGOT_PALETTE, "4")` | 4 阶：青铜 `d/b/h/y` = `(106,62,26)/(179,110,48)/(207,140,66)/(226,176,108)` |
| `aluminum_ingot` | `工具/gen_battery_materials_assets.py` | `F.make_vanilla_box_ingot(ALUMINUM_INGOT_PALETTE, "5")` | 5 阶：原 `o/d/b/h/s` = `(52,60,68)/(92,103,112)/(134,146,156)/(176,188,196)/(212,220,226)` |
| `special_steel_ingot` | `工具/gen_endgame_items_fluids.py` | `F.make_vanilla_box_ingot(SPECIAL_STEEL_INGOT_PALETTE, "6")`（已移除内嵌 base64） | 6 阶：原钢蓝 `(18,26,38)/(31,44,62)/(45,63,86)/(64,90,116)/(139,178,205)/(188,220,236)` |

- 公共实现：`工具/gen_fab_items.py::make_vanilla_box_ingot` + 原版面表 `VANILLA_BOX_ROLE_ROWS`（逐像素解剖 vanilla 1.21.1 `iron_ingot.png`：135 个不透明像素、T/E/F/O 四类面表、顶面/长正面/左端面/1px 暗边）。
- 产物路径（均 16×16 RGBA 透明底）：
  - `src/main/resources/assets/unit_operations/textures/item/{chromium_ingot,bronze_ingot,aluminum_ingot,special_steel_ingot}.png`
  - 预览候选：`预览/金属锭贴图统一-20261230/proposed/<id>.png`
- 与 proposed 候选一致性：4/4 **RGBA 像素逐点一致**；`chromium/aluminum/special_steel` 连 PNG 字节也一致；`bronze_ingot` 因 `gen_early_game_assets.py` 沿用自带纯 stdlib PNG 编码器，压缩字节不同但像素一致。

## 幂等验证

- 四个生成器修改后重跑：
  - `gen_fab_items.py`：`written: 0 files (内容相同则跳过)`（新增幂等写 helper）；
  - `gen_early_game_assets.py`：`本次写入 0 文件`（新增幂等写 helper）；
  - `gen_battery_materials_assets.py`：`written: 0 files, unchanged 101; preview unchanged`；
  - `gen_endgame_items_fluids.py`：资源/清单 mtime 与内容均 0 变化（全走 write_if_changed）。
- 重跑期间对 `src/main/resources` 做 md5+快照：仅上述 4 张目标贴图有内容变化；`bedrock_alloy_ingot`、3 件硅锭、其余资源 0 变化。

## 约束校验（4 件最终 src 贴图）

| id | 尺寸/模式 | 色数 | 最大通道 | 孤立(同色8邻) | 孤立(8邻全透明) | 不透明 px | 轮廓模板 |
|---|---|---|---|---|---|---|---|
| `chromium_ingot` | 16×16 RGBA | 6 | 238 | 0 | 0 | 135 | vanilla_iron_box 匹配 |
| `bronze_ingot` | 16×16 RGBA | 4 | 226 | 0 | 0 | 135 | vanilla_iron_box 匹配 |
| `aluminum_ingot` | 16×16 RGBA | 5 | 226 | 0 | 0 | 135 | vanilla_iron_box 匹配 |
| `special_steel_ingot` | 16×16 RGBA | 6 | 236 | 0 | 0 | 135 | vanilla_iron_box 匹配 |

- 透明底、alpha 仅 0/255、四角透明、与现有物品贴图无 md5 碰撞。
- 3 件可选硅锭候选（未纳入，仅存档）也满足通用约束，但未写 src。

## 自测断言核查（未修改 `UnitOperationsSelfTest.java`）

- 第 160 组 `bronze_ingot`：`r160Tex` = 16×16 · 3–7 色 · ≤238 · 孤立 0（8 邻同色）→ 新图 4 色 / max 226 / iso 0，**满足**。
- 第 170 组 `aluminum_ingot`：16×16 + 31 张物品贴图像素哈希两两不同 → 新图唯一，**满足**（生成器内置重复检查已通过）。
- 第 161 组 `special_steel_ingot`：仅查贴图/模型/lang 存在性 → 满足。
- `chromium_ingot`：无贴图规格断言（仅存在性/配方引用）。
- 未发现依赖旧锭画法的断言，**无需改 selftest**。
- 既有提示（非本轮引入）：`high_purity_copper_ingot` 亮档 `(240,184,120)` 单通道 240 > 238，按「已是原版风不动」未改。

## 预览

- 入口：`预览/金属锭贴图统一-20261230/index.html`（单文件离线、内嵌 data URI、0 外链）
- 原版解剖图：`预览/金属锭贴图统一-20261230/00_vanilla_iron_ingot_anatomy_16x.png`
- 对照图：`01`（已实装 4 件 ×16）、`02`（×8）、`03`（全部 24 件 ×8）、`04`（当前 src 现状总览）、
  `05/06`（硅锭候选，未纳入）、`07`（原版三锭参照）、`08`（基岩合金锭不改存档）。
- 指标：`预览/金属锭贴图统一-20261230/metrics.json`。

# gas_pump 细化设计实装状态（2026-12-30）

设计真值：`预览/气体泵细化-20261230/`（已在 `设计.md` 标注「已实装」）。

## 1. 已落盘资产（与 `预览/气体泵细化-20261230/new/` **逐字节一致**）

- `src/main/resources/assets/unit_operations/models/block/`：
  `gas_pump.json`（123 elements）、`gas_pump_body.json`（109）、`gas_pump_body_lit.json`、
  `gas_pump_body_vert.json`、`gas_pump_body_vert_lit.json`、
  `gas_pump_body_rev.json`、`gas_pump_body_rev_lit.json`、
  `gas_pump_body_rev_vert.json`、`gas_pump_body_rev_vert_lit.json`、
  `gas_pump_drive.json`（7，原样）、`gas_pump_wheel.json`（7，原样）、`gas_pump_wheel_vert.json`（7，原样）。
- `models/item/gas_pump.json`、`blockstates/gas_pump.json`（32 变体，同表）；
  `data/unit_operations/loot_table/blocks/gas_pump.json` 不变。
- `textures/block/gas_pump.png`：新增 4 枚瓦片 SIGHT(80,0)/NAMEPLATE(96,0)/VENT(112,0)/BORE(96,112)，
  原位重绘 GAUGE(0,48) + PORT_IN(0,112)/PORT_OUT(16,112)/PUMP_CIN(32,112)/PUMP_COUT(48,112)；
  `gas_pump_power_off/on.png` 逐字节不变；旧纯黑格 (64,0)/(0,32) 保留且仍由 dark_tiles.json 点名豁免。
  图集变化 2045 px，全部落在 9 个重绘/新增格内。

## 2. 生成器 / 工具改动

- `工具/gen_gas_pump_assets.py`：真值生成器改为**程序化盒表**（`build_new_full_elements`，与
  `gen_preview.py` 逐件同值）+ 现行框架端口 `port_socket`（暖瓷 10x10 法兰 + 黄铜(进)/紫铜(出)压环
  + 8x8 管口 + 深暖炭内腔 #1a1816）；`with_rev_marks_new` 端口对调改为「瓦片格内相对位置映射」，
  断言 48 → **56 面**；图集在现有 src 上原位重绘 9 枚瓦片（幂等）。`--write` 重跑两次与 `new/` 全部逐字节一致。
- `工具/pump_lib.py`：`TILES_NEW` 增 SIGHT/NAMEPLATE/VENT/BORE；重写 PORT_IN/PORT_OUT/PUMP_CIN/PUMP_COUT
  画笔为暖瓷+黄铜/紫铜压环+暗口 #1a1816，新增 SIGHT/NAMEPLATE/VENT/BORE/GAUGE 画笔；新增
  CREAM_DEEP/DARK_IN/DARK_IN_HI 常量。
- `工具/check_gas_pump_arrow.py`：
  - C 色码由青冷/橙暖改为新框架口径（`tile_metal`：暖金属像素 mean g/r，黄铜≈0.82 / 紫铜≈0.51）；
    B3/K2b 按物理流向判黄铜/紫铜；B/D 面位/瓦片/中性镜像保留。
  - `_uv_tile` 由「整格相等」改为「完整落在某瓦片格内」；`_swap_port_tiles`/injK2 改格内相对映射（K3 口径）。
  - 新增 **M 段 port_contract 6 项**（M1 端口元素 in./out. 各 9 件命名；M2 几何 == gas_pipe 法兰 10x10 /
    管口 8x8 / 端面 x=0&16；M3 端面真开口；M4 新框架材质无纯黑无冷色 #1a1816 且每瓦片 ≤8 色；
    M5 机身不采样旧纯黑格且 BORE 面 ≥8；M6 反转态黄铜/紫铜对调）+ injM1..injM6 注入自证。
  - `python 工具/check_gas_pump_arrow.py --inject-all`：**56 passed, 0 failed**。
- `工具/check_dark_cavity.py`：
  - `PORTS["gas_pump_body.json"]` 增第 4 项配置 `{"bore_tile": (96,112), "dark_in": (26,24,22)}`；
    B 条款改为新端口契约（不采样旧纯黑格、BORE 含 #1a1816 无纯黑、BORE 采样面 ≥8）；A 开口 / C 图集纯黑两段不变。
  - selftest 增 ⑭原样绿 / ⑮采样旧纯黑格红 / ⑯BORE 涂纯黑红 / ⑰BORE 无 #1a1816 红 / ⑱无 BORE 面红。
  - ⚠️ 附带兼容：工作树里 `gas_pipe_C.png` 已被删除（gas_pipe 换皮为 `gas_pipe_pipes*.png`，非本轮）
    导致旧 `gas_pipe_core` PORTS/selftest⑤⑥ 缺图集；仅在该图集不存在时跳过旧注入，其余条款照常判。
  - `python 工具/check_dark_cavity.py`：**[PASS]**；`--selftest`：**19/19 PASS**。
- 其余检查脚本无需改：`check_gas_pump_faces.py --inject-all` 12/12、`check_gas_pump_motion.py --selftest`
  全绿 + 注入 8/8、`check_gas_pump_reverse.py --inject-all` 14/14；`check_model_uv.py`、`check_model_solid.py --all`
  （6547 模型）、`check_model_faces.py`（7371 模型）全过；`check_gas_pump_uv.py` 已弃用 exit 0。
  `check_collision_table_policy.py` 仍过（2026-12-30 起改为钉住碰撞盒同步表，见下）。
- 碰撞盒说明（🔸 2026-12-30 更新：用户要求细化碰撞箱 ⇒ 已同步当前全量模型）：全量模型程序化算出
  target=20 的 **20 盒** / 参照体积 **2556** / 盒并集 **2620** / 过填 **1.025**（旧 10 盒旧表：
  并集 3004 / 1.175；沿革 2684 → 2556 → 2572）。`GasPumpShapes.java`（`BOXES` / `MAX_BOXES=20`）、
  `gen_gas_pump_assets.py`（`TARGET_BOXES=20`）、group28 `GAS_PUMP_BOXES` / `GAS_PUMP_REF_VOLUME=2556` /
  `GAS_PUMP_SHAPE_VOLUME=2620` 与 `check_collision_table_policy.py` 已一起同步；旧说明「按设计未改」
  作废。

## 3. `UnitOperationsSelfTest.java` 待改清单（本轮未改，统一合并时处理）

> 仅以下 3 组与气泵模型/贴图细化直接相关；group28（碰撞/blockstate/手轮净空）、group34（暗腔格点名表）、
> group115（模型 UV/元素 0..16）经核对仍会绿（group28 的 Java 盒表未动）。

### A. group85_flowSignReversed（约 L20810–20859）
1. `isRevDirectionArt`（约 L21298）仍只认 11 件（1 牌 + 8 环 + 2 箭头件）。新端口契约下反转态还会
   按格内相对位置对调 `in.wall0..3` / `out.wall0..3` 的**端面**（各 1 面，共 8 面）⇒ 这 8 件文本也会变。
   建议：谓词加 `name.startsWith("in.wall") || name.startsWith("out.wall")`，计数断言
   `nDirArt == 11` → `19`，并更新注释（1 牌 + 8 环 + 8 管壁端面 + 2 箭头件 = 19；56 面）。
   `modelWithoutDirectionArt(fwd).equals(...rev)` 随谓词修正即绿。
2. L20849–20854：竖形态 `flow.sign` 期望盒子仍是旧坐标 `(2.25,3,2.3)..(3.25,13,3.35)`；
   新横牌盒 `(3.4,12.7,2.5)..(12.6,13.55,3.4)` Rz90 后为 `(2.45,3.4,2.5)..(3.3,13.6,3.4)`。
   更新 `firstFrom/firstTo` 期望与注释（L20858 注入仍会过）。
3. 其余（32 变体、flow.sign 瓦片 uv (8,14,10,16)/(10,14,12,16)、两枚牌 PNG 楔子剖面、BE 锚点）不变。

### B. group88_pumpCleanArt（约 L20992–21026，辅助 `flangeSkinOk` L21078、`ringOuter` L21115）
1. L20997–21018：`inEnd/inSide/outEnd/outSide` 写死的**整格 uv**（`[0,14,2,16]` 等）已不成立：
   新法兰环端面/侧面为 1px=1texel 的**子矩形**采样（进气端面落 PORT_IN 格、其余 5 面落 PUMP_CIN 格；
   出气端面 PORT_OUT 格、其余 PUMP_COUT 格，格原点不变）。建议把 `flangeSkinOk` 改为
   「每面 uv 矩形完整落在期望 16px 瓦片格内」，注入仍用错格（侧面↔端面）保持鉴别力。
2. L21020–21026：出气法兰外径已由 12×12（y/z 2..14）统一为 **10×10（3..13，与 gas_pipe rim 同口径）**。
   改 `sameBox(ringOuter(body,"out"), 3,3,13,13)`，注入改成拿 2..14 去过出气。进气 10×10 不变。
3. ① power 贴图、③ 流向牌瓦片、④ 端面瓦片左右镜像（原点 0,112 / 16,112）仍会绿；新 PORT_IN/PORT_OUT
   左右镜像恒等（已验证）。

### C. group93_ringArrowDirection（约 L22872–22924，辅助 `g93PumpNeutralOk` L23721）
1. `g93PumpNeutralOk` 旧实现用 `uv[0]*8` 当瓦片原点 + `g93PlateColour` 冷/暖判色，在子矩形 uv 与
   新瓦片下失真。建议改为：由 uv 矩形判定所在瓦片格（PORT_IN (0,112) / PORT_OUT (16,112)），
   在**瓦片原点**做 `tileMirrorOk`；金属色码取暖金属像素（r≥100 且 r−b≥40），mean g/r ≥0.65=黄铜、
   否则紫铜；正转西=黄铜/东=紫铜，反转西=紫铜/东=黄铜。同步更新断言文案（冷色→黄铜 / 暖色→紫铜）。
   注入 F（`withAsymmetricColumn(pump,0,112,0xFF00FF00)`）与注入 G（`g93WashPlates` 涂平 0,112/16,112）
   仍有效。
2. L22908–22913 注入 E 的字符串锚点 `"from": [\n        2.0,\n        1.6,\n        2.0\n      ]`
   已不存在（新 housing `from` z=2.8）⇒ 替换为空操作导致断言假红。把锚点改为 `2.8` → `2.85`。
3. `g93RevPortSwapOk` / `g93RevCoverSwapOk` 目前只比较 `ring0`，仍会绿；若将来扩到全部环，注意
   ring2/ring3 在东西两面 u 轴相反，子矩形数值不等但同属对侧瓦片格（应按「落在对侧瓦片格」判，不要逐值相等）。
4. group93 其它项（gas_separator 已删、几何逐件不变、箭头换面、牌/色码注入）不受影响。

# 储气罐 `gas_tank` · 新一系 V5 外观重置设计说明（最终版：A · 老气体线暖钢灰 + 无窗（plain）默认外观）

> 交付目录：`预览/气体管网重置-20261227/储气罐-重置/`
> 沿革：
> ① 初版「四面各一套花活 + 观气窗 + 每格气体口 + 四套配色」→ 用户「太乱，重新做」；
> ② 收成单色钢灰大面 → 用户「机械动力的那种储罐，换成铁蓝色，然后再修改一下」；
> ③ 按 Create `fluid_tank` 剪影做成铁蓝 4/8/4 格模板 → 用户「你这个蓝色太蓝了」→ 大幅降饱和成铁灰蓝；
> ④ 用户「**外观贴图本身太丑了**」→ 颜色（低饱和铁灰蓝）与造型方向保留，**按 Create 原版流体罐的像素画法逐张重画贴图**。模型盒 / UV / 文件名 / blockstate 全部不变。
> ⑤ 用户「**储罐也换一下色，新的不好看**」→ 出 3 套配色候选 A / B / C 给用户挑；
> ⑥ 用户拍板「**选 A 改为无窗方案**」→ **最终版 = A · 老气体线暖钢灰 + 无窗（plain）默认外观**：`textures/` 已覆盖为 A 色（10 张，含 4 张 `_win` 备用）；24 个模型 / blockstate 不变；默认无窗（接入时 Java 两处小改，见 §4）。候选 B / C 仅留作对照（`preview_colors.html` / `preview_B/C.png`）。
> 范围：**只换外观（方块模型贴图）**。合并 / 容量 / 同成分才合并 / 护目镜 / 比较器 / 音效 / 物品模型 / blockstate 键全部照旧；无 BER、不画液面。

---

## 配色定稿（2026-12-28 · 用户拍板：选 A + 无窗默认）

**定稿**：`textures/` 10 张 PNG 已覆盖为 **A · 老气体线暖钢灰** 6 档（e `#38352f` / d `#4a453e` / m `#a8a296` / k `#beb8a8` / l `#d8d2c2` / h `#e6e1d3`）；**默认外观 = 无窗（plain / 关窗）**。只换 6 档色值，造型 / 模型 / 贴图构图 / 明暗关系 / 文件名全部不动。4 张 `_win` 贴图（`single/top/middle/bottom_win.png`）与 window* 模型保留（将来开关窗仍可用），只是默认不显示。候选 B / C 仍留在 `gen_tank_textures.py` 的 `PALETTES` 里，只在 `preview_B/C.png` 与 `preview_colors.html` 中对照演示。

| 候选 | 定位 | e（深） | d（暗） | m（主） | k（中亮） | l（亮） | h（高光） | 亮部峰值 | 预览 |
|---|---|---|---|---|---|---|---|---|---|
| **A ✅ 定稿** | 老气体线暖钢灰（旧 `gas_pipe_C` / `gas_parts` 同色板：暗 `#38352f` / 阴 `#4a453e` / 主 `#a8a296` / 亮 `#d8d2c2` / 高光 `#e6e1d3` + 中间亮档） | `#38352f` | `#4a453e` | `#a8a296` | `#beb8a8` | `#d8d2c2` | `#e6e1d3` | 230 | `preview_A.png` |
| B（对照） | 中性冷钢灰（Create 流体罐那种银灰、无蓝调） | `#3f4346` | `#555a5e` | `#7b8084` | `#8c9194` | `#9da2a5` | `#bfc3c5` | 197 | `preview_B.png` |
| C（对照） | 深石墨灰（更深更沉） | `#23282d` | `#323940` | `#49525a` | `#58616a` | `#666f77` | `#8a949c` | 156 | `preview_C.png` |
| （旧） | 第五版铁灰蓝（已弃用） | `#2c333a` | `#3b454e` | `#55626d` | `#65737e` | `#76848f` | `#96a3ac` | 172 | — |

- 最终预览（无窗默认为主）：`preview.png`（890×2190：6 格无窗主图 = 1×1×1 / 1×1×3 竖叠 / 2×2×2 / 2×2×2 俯视 / 2×2×2 北西视角 / 3×3×2 + 3 小图带窗对比 + 色阶条 + 贴图拼板）与 `preview.html`（自包含，默认无窗立方体为主、带窗作对比）。
- 候选对照：`preview_colors.html`（已注明「已定稿 A + 无窗」）；`preview_A.png` / `preview_B.png` / `preview_C.png`（保留）。
- 自检：贴图 10 张每面 5–6 色、孤立像素 0、亮部峰值 230（`middle_side` 216；≤238）；A 色板 PNG 实测只含 6 档 `#38352f/#4a453e/#a8a296/#beb8a8/#d8d2c2/#e6e1d3`。

---

## 0. 参考临摹分析（Create 原版 `fluid_tank.png` / `fluid_tank_top.png`，只作画法参考，未拷贝/改色贴用）

拆包 `libs/create-1.21.1-6.0.10.jar` + `%TEMP%\create_tank_ref\x8_*.png` 放大看 + 亮度分级逐行读：

**侧面 `fluid_tank.png`（16×16 单格一面）**：
```
row 0      3 4 5 5 6 6 7 7 7 7 6 6 5 5 4 3   顶压边箍 · 上缘（中心亮，两侧暗）
row 1..2   1 2 4 5 5 6 6 6 6 6 6 5 5 4 2 1   顶压边箍 · 带面（横向圆柱渐变）
row 3      0 0 1 1 1 1 1 1 1 1 1 1 1 1 0 0   深凹槽线（1px，两端最深）
row 4      1 3 4 6 7 7 7 6 7 7 7 7 6 4 3 1   桶身板面 · 上倒角高光行
row 5..11  0 2 3 3 4 4 5 4 5 5 4 4 3 3 2 0   桶身板面 · 横向圆柱渐变（2px 台阶，中心微交替=竖板面）
row 12     0 0 1 1 1 1 1 1 1 1 1 1 1 1 0 0   深凹槽线
row 13..14 3 4 5 5 5 5 6 7 6 6 5 5 5 5 4 3   底压边箍 · 上缘/带面（渐变）
row 15     0 0 1 1 1 1 1 1 1 1 1 1 1 1 0 0   底缘暗线
```
要点：**没有 2×2 斑块噪点**；每块面是「干净大面 + 平滑横向渐变（中间亮、两侧暗的圆柱感）+ 1px 结构线（凹槽/上缘亮边/底缘暗线）+ 上倒角高光行」。Create 的 4/8/4 竖向分段（顶箍 4 行 / 桶身 8 行 / 底箍 4 行）与我们的 `single` 模型盒完全同构。

**顶盖 `fluid_tank_top.png`**：外圈倒角沿（北/西亮、南/东暗）+ 内嵌方框线 + 四角铆点 + 中央盘细线 X 撑筋（不是粗斜条纹）+ 盘面斜向柔和明暗。

**上一版「丑」的对应改法**：去掉满屏 2×2 铁块斑块与粗竖条 → 换 2px 台阶对称圆柱渐变；去掉粗斜纹 X → 2px 细阶梯 X 筋 + 中心 2×2 凸点；铆钉由 2×2 亮方块 → 立体铆钉 `[h h; h d]`（左上高光 + 左列亮 + 右下 1px 暗影落在凹槽线上）；窗由深黑凹槽 → 1px 亮框 + 四角 L 形立体铆钉 + 6×6 磨砂玻璃；新增 1px 外圈深描边、上倒角高光行、下缘阴影行、凹槽线层次。

---

## 1. 造型 / 配色 / 结构（与第四版相同，未改）

**一句话**：Create `fluid_tank` 式立式储罐——上下两圈 4px 厚压边箍 + 中间桶身板面 + 带 X 撑筋的平盖，做成我们的 1×1×1 格模板（16×16 满格，横并/竖叠无缝），铁灰蓝单色系；四面统一贴图，无表盘/铭牌/检修门/百叶/气体口。

### 最终色阶：A · 老气体线暖钢灰（6 档单色系，亮部峰值 `#e6e1d3` = 230 ≤ 238）

| 符 | 色值 | 用途 |
|---|---|---|
| `e` | `#38352f` | 深：外圈 1px 描边 / 凹槽两端 / 滑橇槽底 / 最深阴影 |
| `d` | `#4a453e` | 暗 / 阴（旧气体线「阴」）：凹槽线 / 底缘暗线 / 铆钉右下 1px 暗影 / 边框暗沿 |
| `m` | `#a8a296` | **主**（旧气体线「主」）：桶身大面（渐变中段）/ 中央盘底 |
| `k` | `#beb8a8` | 中亮：圆柱渐变中段 / 窗玻璃底 / 顶板面中心 |
| `l` | `#d8d2c2` | 亮（旧气体线「亮」）：圆柱渐变中心 / 亮框 / X 撑筋 / 倒角高光 |
| `h` | `#e6e1d3` | 高光（旧气体线「高光」）：上缘亮边 / 立体铆钉 / 斜向反光 / 中心凸点 |

（与旧 `gas_pipe_C.png` / `gas_parts.png` 实测主色 `#a8a292`、亮 `#d8d2c2`、高光 `#e6e1d3`、阴 `#4a453e`、暗 `#38352f` 同色板；`k` 为补的中间亮档，做圆柱渐变的 4 级过渡。）

### 竖直节奏（Create 式 4 / 8 / 4；`row = 16 − y`）

| 盒 | y 区间 | 侧面贴图行 | 有哪段 | 侧面画面 |
|---|---|---|---|---|
| **lid 顶盖箍** | 12..16 | row 0..3 | `top=true`（top / single） | row0 上缘亮边 BEVEL；row1..2 带面渐变 PROFILE + 两枚 2×2 立体铆钉（cols 2..3 / 12..13）；row3 凹槽线 GROOVE |
| **body 桶身板面** | ylo..yhi | 中间行 | 所有段（single 8 / bottom·top 12 / middle 16） | 列渐变 `e d | m m | k k | l l | l l | k k | m m | d e`（对称 2px 台阶「圆柱」明暗）+ 中央竖板面交替（col7/col8 每 2 行 l↔k 翻转，4 行周期）；贴箍处：上倒角高光行 BEVEL（single/top 的 row4）、下缘阴影行 SHADOW（single/bottom 的 row11） |
| **base 底座箍** | 0..4 | row 12..15 | `bottom=true`（bottom / single） | row12 凹槽线；row13..14 带面渐变 + 两枚 2×2 立体铆钉；row15 底缘暗线 |

- `ylo = 4 if bottom else 0`；`yhi = 12 if top else 16`：`single` 3 盒 / `bottom` 2 盒 / `middle` 1 盒 / `top` 2 盒；六个 `shape` 同盒表，只有开窗面的贴图不同（`_win`）。
- **2×2 立体铆钉** = `[h h; h d]`：左上/右上/左下三格 `h` 高光 + 右下 1 格 `d` 暗影（暗影像素正好落在下一行的凹槽线 `d` 上，4 邻连通不孤立）；每道压边箍 2 枚（左右对称）。
- **窗**（`window*` 开窗面，固定 cols 4..11 × row 4..11 = 8×8，与 Create 的 `block_single_window` 同位置）：1px 亮框 `l` + 四角 L 形 2×2 立体铆钉 `h` + 6×6 磨砂玻璃（`k` 底 + 2px 斜向高光带 `h`，左下→右上）。不透明、不做玻璃透光、不画液面，不是黑洞。
- **顶面** `gas_tank_v5_top.png`（lid 的 up 面，`top=true`）：外圈 1px 倒角沿（北/西 `h`、南/东 `d`）+ 板面横向渐变（cols 1..14：`d m m k k k k k k k k m m d`）+ 1px 内嵌方框 `d`（RECT 3..12）+ 四角 2×2 立体铆钉（3 格 `h` + 框角 `d`）+ 中央 8×8 盘 `m` 底 + **2px X 撑筋 `l`**（阶梯带：主对角 i−j∈{0,1}、副对角 i+j∈{6,7}）+ 中心 2×2 凸点 `h`。**无每格气体口**；2×2 顶 = 4 块平盖拼成 32×32 平盖。
- **底面** `gas_tank_v5_bottom.png`（base 的 down 面，`bottom=true`）：同顶盖的倒角沿 + 渐变板面 + 内嵌方框 + 四角立体铆钉；中央 8×8 盘 `m` 底 + 一道横向滑橇槽（row7 `e` 槽底 / row8 `d` 槽壁，cols 5..10）。

---

## 2. 合并时外观怎么读（横并 1..3 宽 / 竖叠 ≤32 高）

**推荐实现：保持「单格模型 + 统一贴图」，只替换 24 个同名模型与 10 张贴图；blockstate 一字不改、Java 不改。**（状态只有 `top / bottom / shape`，无水平连接属性。）

1. **所有盒 x/z 0..16 满格**（无内缩、无竖缝）：横并时相邻格贴面齐平、同一张贴图同相位 → 桶壁列渐变每格重复，col15+col0 两个 `e` 合成 2px 深缝，读成一列列圆桶板（stave）；压边箍带 16×16 满格 → 横并连成**整圈厚钢箍**。
2. **竖叠**：`body` 上下顶满 → 接缝空档 0；板面行 `face(r)` 以 4 行周期按全局行号对齐（col7/col8 的 l↔k 翻转在 v=16≡0 mod 4 处自然衔接）→ 板面跨格连纹；**整罐只在最底（base 4px）与最顶（lid 4px）各一道压边箍**，中段连续桶身。
3. **顶盖**：只有 `top=true` 的格画 `up` 面；2×2 顶 = 4 块 X 撑筋平盖拼成 32×32 干净平盖（无每格气体口；3×3 顶 = 9 块）。`bottom=true` 的格画 `down` 面；middle/top 不画 down 面、middle/bottom 不画 up 面。
4. **开窗（shape）**：1×1 `window` 四侧各一扇 8×8 窗；2×2 四角格 `window_nw/ne/sw/se` 只在两条外边开窗；3×3 是 `|dx−dz|==1` 的四个边中格 `window`（四面同模型；朝邻格两面被邻格桶壁挡住），中心与四角 `plain`。窗固定 row 4..11 → 竖叠后按 16px 节距排成一列。
5. **同成分才合并**：不同气体相邻时各自闭合（底部罐有底箍、顶部罐有盖箍）。

### 单格 6 面 × 连接处理一览

| 面 | 单格（独立） | 上/下连接（竖叠） | 左/右连接（横并） |
|---|---|---|---|
| 北/南/东/西（`_side`，四面同一张） | 上箍 4 + 桶身 8（row4 倒角高光、row5..10 渐变、row11 阴影）+ 下箍 4 | 板面同相位连纹；middle 上下无箍，压边只在整罐最底/最顶 | 满格贴面齐平：2px 深缝每格一道，圆柱渐变每格重复成整圈桶板；箍带跨格连成整圈 |
| 北/南/东/西（`_win`，window* 的开窗面） | 同上 + 8×8 亮框磨砂玻璃窗（cols 4..11, row 4..11） | 窗每 16px 一扇成列；板面照旧连纹 | 窗不跨格（每格 1 扇保持 4px 框边）；2×2 角格只在两条外边开窗 |
| 顶 up（仅 `top=true`） | `lid` (0,12,0)-(16,16,16) 的 up 面 → `gas_tank_v5_top.png` | bottom/middle 无 up 面；top 封顶 | 16×16 满格 → 横并连成整张平盖 |
| 底 down（仅 `bottom=true`） | `base` (0,0,0)-(16,4,16) 的 down 面 → `gas_tank_v5_bottom.png` | top/middle 无 down 面；bottom 落地 | 16×16 满格 → 横并连成整圈底箍 / 整张底板；底面也可接气体管 |

---

## 3. 贴图清单（10 张 16×16，逐像素手绘，`textures/`）

生成脚本 `gen_tank_textures.py`（纯字符网格逐像素写，不读旧图、不拉伸；幂等；自动清理本生成器名下多出的 `gas_tank_v5_*.png`；审计：色数 3–6、孤立像素 0、亮部 ≤238）。

| 文件名 | 对应面 / 状态 | 构图（row 自上而下） | 色数 / 亮部峰值 |
|---|---|---|---|
| `gas_tank_v5_single_side.png` | `top=true & bottom=true` 四面统一桶壁（plain） | 顶箍 row0..3 + 桶身 row4（倒角高光）5..10（渐变）11（阴影）+ 底箍 row12..15 | 6 / 230 |
| `gas_tank_v5_top_side.png` | `top=true & bottom=false` 四面统一桶壁 | 顶箍 row0..3 + 桶身 row4（倒角高光）5..15（渐变） | 6 / 230 |
| `gas_tank_v5_middle_side.png` | `top=false & bottom=false` 四面统一桶壁 | 桶身 row0..15（渐变 + 竖板面交替，上下连纹） | 5 / 216 |
| `gas_tank_v5_bottom_side.png` | `top=false & bottom=true` 四面统一桶壁 | 桶身 row0..10（渐变）11（阴影）+ 底箍 row12..15 | 6 / 230 |
| `gas_tank_v5_single_win.png` | single 的开窗面 | 同 single_side + 8×8 亮框磨砂玻璃窗（cols 4..11, row 4..11） | 6 / 230 |
| `gas_tank_v5_top_win.png` | top 的开窗面 | 同 top_side + 8×8 窗 | 6 / 230 |
| `gas_tank_v5_middle_win.png` | middle 的开窗面 | 桶身 + 8×8 窗（前后各留 4 行板面） | 6 / 230 |
| `gas_tank_v5_bottom_win.png` | bottom 的开窗面 | 同 bottom_side + 8×8 窗 | 6 / 230 |
| `gas_tank_v5_top.png` | lid 的 up 面（`top=true`） | 倒角沿 + 渐变板面 + 内嵌方框 + 四角立体铆钉 + 中央 8×8 盘 2px X 撑筋 + 中心凸点 | 5 / 172 |
| `gas_tank_v5_bottom.png` | base 的 down 面（`bottom=true`） | 倒角沿 + 渐变板面 + 内嵌方框 + 四角立体铆钉 + 中央 8×8 盘 + 一道横向滑橇槽 | 5 / 172 |

- 每面色数 5–6（`middle_side` / `top` / `bottom` 5，其余 6；审计上限 6 内），孤立像素 0，亮部 ≤230（`middle_side` 216）。

---

## 4. 模型 / blockstate 文件清单与推荐接入

| 本目录 | 对应 `src/main/resources/assets/unit_operations/` | 接入动作 |
|---|---|---|
| `blockstates/gas_tank.json` | `blockstates/gas_tank.json` | **与现状逐字节一致**，不必改 |
| `models/block/gas_tank_{single,bottom,middle,top}.json` + `…_window.json` + `…_window_{nw,sw,ne,se}.json`（24 个） | `models/block/` 同名 24 个 | **同名覆盖替换**（每模型 1–3 个 16×16 满格整盒；共 48 element / 216 面） |
| `textures/gas_tank_v5_*.png`（10 张） | `textures/block/` 新增 10 张 | 拷入 |
| — | `textures/block/gas_tank_t1.png`（128×128 旧图集） | 新模型不再引用 → 可删除（弃用） |
| — | `models/item/gas_tank.json`（`parent: gas_tank_single_window`） | 不改：自动继承新 single_window 模型 |
| — | `BlockEntity` / `Block`（Java） | **无窗默认两处小改**：`GasTankBlockEntity` 的 `window` 初值 `true → false`；`GasTankBlock` 默认态 `SHAPE` 由 `WINDOW → PLAIN`（构造函数 `registerDefaultState`，如适用）；其余逻辑（合并/容量/护目镜/比较器/音效/物品模型）不动 |
| — | lang / loot_table / 配方 | 不改 |

- 生成脚本：`gen_tank_textures.py`（贴图；`HEX` = 定稿 A 色板）→ `gen_models.py`（模型 + blockstate，带自检；本版未改盒/UV）→ `gen_preview.py`（`preview.png` + `preview.html` 默认无窗为主；另出 `preview_A/B/C.png` 与 `preview_colors.html` 对照）。三者幂等，只写本目录。

---

## 5. 自检结果（本目录产物实测）

- 贴图 10 张：色数 5–6、孤立像素 0、亮部峰值 ≤230（≤238）；整张面只含定稿 A 色板 6 档（`#38352f/#4a453e/#a8a296/#beb8a8/#d8d2c2/#e6e1d3`）。
- `gen_models.py` 自检：24 模型 / 48 element / 216 面；盒相交 0、同向共面 0、UV∈[0,16]、贴图齐全、每盒 1–6 面、包围盒 (0,0,0)-(16,16,16)、盖板期望一致。
- `工具/check_variant_continuity.py models/block` → **PASS**（x/z 满格 [0,16]；bottom|middle、middle|top 接缝空档 0.0000 px；caps 符合）。
- `工具/check_model_solid.py models/block/gas_tank_*.json` → **PASS**（24 模型：无真穿模、无同向共面、面数合法）。
- `工具/check_model_faces.py --root <临时 staging>` → **PASS**（24 模型 / 48 element）。
- `preview.png`（PIL 真三维 z-buffer）：无窗为主（1×1×1、1×1×3 竖叠、2×2×2、2×2×2 俯视、2×2×2 北西视角、3×3×2）+ 带窗小图对比 + 色阶条 + 10 张贴图拼板；`preview.html` 自包含（默认无窗为主，带窗作对比）。

---

## 6. 风险 / 待定项（实装期注意）

1. `src/main/java/com/rog/unit_operations/dev/UnitOperationsSelfTest.java` 约 6022 行断言 `textures/block/gas_tank_t1.png 在`（及第 89 组 DARK 瓦片）→ 删旧图集前需同步改成断言 10 张 `gas_tank_v5_*.png`（本次未改 Java）。
2. `工具/gen_gas_tank_block.py` / `gen_gas_tank_vertical.py` / `gen_gas_tank_v2.py` / `gen_gas_particles.py` / `gas_clean_c.py` / `pool_lib.py`(PARTICLE_FOR) / `dark_tiles.json` 仍指向旧 `gas_tank_t1` 口径，替换后不要再跑旧生成器。
3. 3×3 边中格 `WINDOW` 四面同模型，朝邻格两面窗与邻格桶壁贴面被遮住（与旧口径一致）；要「只外圈开窗」需改 Java，本轮未做。
4. 窗为不透明磨砂玻璃（不做透光、不画液面）；顶面为每格一块 X 撑筋平盖（2×2 顶 4 块、3×3 顶 9 块，无气体口画法）。要透明窗或整罐一枚总口需改 Java/render_type，本轮未做。
5. 每面 5–6 色（审计上限 6 内）；`middle_side` / `top` / `bottom` 5 色。要更少可把 `k` 合并进 `l` 或 `m`（圆柱渐变变 3 级台阶，层次略减）。
6. **无窗默认的接入两处 Java 小改**：`GasTankBlockEntity` 的 `window` 字段初值 `true → false`（新放置即 plain）；`GasTankBlock` 构造函数默认态 `SHAPE` 由 `WINDOW → PLAIN`（与重建结果自洽）。window* 模型与 `_win` 贴图保留，玩家仍可用扳手开窗；老存档按 NBT `Window` 读回不受影响。

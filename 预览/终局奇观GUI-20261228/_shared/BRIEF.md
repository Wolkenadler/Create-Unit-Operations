# 终局奇观六机 · 定制化 GUI 设计稿预览 · 共享任务书（2026-12-28）

> 工程根目录：`C:\Users\ROG\Desktop\机械动力：工法`
> 工作目录：`预览/终局奇观GUI-20261228/` · 你的专属目录：`预览/终局奇观GUI-20261228/_work/<mid>/`
> **纯设计预览**：不动 `src/`、`工具/`、`预览/终局奇观-20261228/`、`_shared/`、别的机器目录、git；不构建、不 commit、不自动开浏览器、不跑合并脚本。

## 0. 这一轮是什么

6 台「终局奇观」机器本体设计稿已定稿到 ROUND6/7（`预览/终局奇观-20261228/index.html` + `_work/<mid>/design.md` + `machine.json`）。本轮为 6 台各出一张**游戏内机器面板 GUI 设计稿**，最终由主 agent 汇总成单文件预览 `预览/终局奇观GUI-20261228/index.html`。

6 台（编号 / id / 中文 / 英文）：
| no | mid | 中文 | 英文 | 建议面板饰面 fin | 建议 uw |
|---|---|---|---|---|---|
| W1 | `aggregation_field` | 超固态物质聚合场 | Super-Solid Aggregation Field | olive（机床绿灰绿） | 200~208 |
| W2 | `molecular_reassembler` | 分子重组仪 | Molecular Reassembler | cream（搪瓷米白） | 200~208 |
| W3 | `void_distillation_tower` | 虚空蒸馏塔 | Void Distillation Tower | steel（工业藏青/钢灰） | 200~208 |
| W4 | `bedrock_foundry` | 基岩合金熔铸炉 | Bedrock Alloy Foundry | brick（耐火砖红） | 200~208 |
| W5 | `spatial_compressor` | 空间压缩工厂 | Spatial Compressor | steel（冷轧钢灰） | 200~208 |
| W6 | `bedrock_forge` | 基岩合金锻造台 | Bedrock Alloy Forge | graphite（铸铁黑） | 200~208 |

（饰面可共用；六台都是 FE + 应力混合动力 `power="hybrid"`。）

## 1. 视觉与布局口径（沿用既有「机器GUI定制-20261226 · 1970s 搪瓷仪表盘」）

必读参考：
- `工具/gen_machine_gui_preview.py` —— 23 台机器定制 GUI 的唯一真值生成器（**可直接 import 复用**：`sys.path.insert(0, ROOT/工具); import gen_machine_gui_preview as G`——它的 `Kit / plate / window / glass / draw_slot / slot_grid / group_label / tank_v / slim_bar / draw_power_badge / build_inventory / build_canvas / build_jei / FIN / PAL / SCR / HOT / LASER / CYAN / BRASS / COPPER / POWER` 等均为可复用原语；**不要用/不要改它内置的 23 台 DATA/DESIGN/panel_*，也不要跑它的 main()**，你的生成器 import 它只为拿原语和色板）。
- `预览/机器GUI定制-20261226/index.html` —— 成品观感参考（单文件、0 外链、canvas 逻辑像素显示列表 + `image-rendering: pixelated`）。
- `工具/v4_textures_v5.py` —— 色板唯一来源（PAL / C_SCR / C_HOT / C_LASER / C_CYAN / C_BRASS_*）。
- `预览/机床车床UI与冷却液-20261228/plan.md` —— 较新机器的 UI 口径参考。

必须遵守：
1. **独立双框**：机器 UI 面板 + 玩家物品栏面板，中间留 10px 缝；机器 UI 宽按内容试算、**封顶 208** 逻辑像素；高度 `PANEL_H = 134`；玩家物品栏固定 **176×96**、**原版外观**（#C6C6C6 面板 + 18×18 槽 + #404040 标签，`G.build_inventory()`）、只读、不参与动画。画布标准用 `G.build_canvas(ui_kit, uw)`：画布 `w = 184 + uw`、`h = 240`，包含四周 PAD=8、JEI 左 24 / 右 132 占位、ui 区 `(38, 8, uw, 134)`、物品栏居中在下方 y=152。
2. **纯像素显示列表**：只用 `G.Kit` 的 ops：`["r",x,y,w,h,color]` 矩形、`["t",x,y,text,color,size,flags,align]` 文本、`["p",color,[pts]]` 多边形、`["a",cx,cy,r,a0,a1,color,thick]` 像素弧；**无渐变、无模糊阴影、无噪点、无 canvas 矢量抗锯齿**；圆/弧/斜线/三角用 `G.disc / ring / px_line / px_arc / px_poly / arrow_right / arrow_down` 等像素原语；纯色块 + 2–3px 斜面/倒角 + 1px 暗边。文本字号小（5~9px 级别），中文标签 + 少量英文/数字仪表字符（参考 `G` 的写法）。
3. **色板**：主色取 `v4_textures_v5.PAL`（finish 的 e/d/m/k/l/h/H）、金属 brass/copper、`SCR` 玻璃、`HOT` 热色、`LASER`/`CYAN` 指示色；可按本机工业主题加 1 个点缀指示色（如电光青 `#3fe0e6`、星辉紫 `#bd9cee`、虚空品红 `#ee4fa8`、熔金橙 `#eeb63c`、青绿 `#2fd6c0`、熔火橙 `#ee8a2a`），只作仪表指针/读数高亮，别做大面积彩色面板。
4. **动力徽标**：混合动力（FE 冷蓝 `#4a86c8` + 应力铜）→ 用 `G.draw_power_badge` 的 hybrid 配色（`POWER["hybrid"]` 或按参考口径 紫 `#8a6fc8` 徽标 + 左侧 2px 动力强调条）。
5. **不要照搬 23 台的某个面板**：六台各有自己的配方、流体/气体、工艺读数与「签名仪表窗」；布局可参考 23 台的区划尺寸（标题铭牌 5,4→uw-10×17；动力徽标右上；槽位井左上；签名仪表窗右上；读数条；状态行+停机 chips；底部按钮），但内容必须是为本机定制的。

## 2. 每台面板应包含（按本机实际配方/端口取舍，数值以设计稿为准）

共同要素：
- 标题铭牌：`W1~W6` 编号 + 中文名 + 英文副标（参考 `draw_header`）。
- 动力徽标：FE + 应力 混合。
- 只读槽位井（`G.draw_slot / slot_grid`，18×18 槽，输入 / 输出分组，按配方给示例物品图标占位——参考用 `(kind, label)` 画字母/符号小图标，不需要真实贴图）；输入槽数按配方（≤4 物品进 + 气体/流体罐）。
- 流体/气体罐（`G.tank_v` 或自绘竖罐/读数）：按本机配方所需流体/气体；显示示例 mB 数值与液色（PAL 液体色）。
- 读数条（`G.slim_bar`）：FE（当前 / 最大，含 FE/t）、应力 SU、进度（刻/总刻或 %）；有高温/加热要求的加「高温 / 加热」指示（用 `HOT` 色）。
- 状态行 + 停机 chips：一个当前示例停机原因高亮，其余暗牌；停机原因用实际口径：缺电 / 缺应力 / 缺热 / 缺料 / 缺液 / 缺气 / 输出满 / 结构未成型 / 缺配方等。
- 底部按钮/档位（静态示意 + LED，如配方翻页 / 模式 / 自动；不需要真交互）。
- 端口指示（该机 roles 对应的小图标/状态点：`IN / OUT / K / FE / STRESS / GAS / FLUID_IN / FLUID_OUT`）。
- **签名仪表窗**（每台一个独特的大表/流程示意，参考 `window / glass` 玻璃窗 + 像素字符/刻度/弧）：
  - W1 聚合场：超高压压力表（MPa 弧表 + 指针）+ 四角超导线圈负载 / 场强或氩气压力；
  - W2 重组仪：星辉谐振频谱/能级窗（波长/共振峰、场环励磁、透镜聚焦读数）；
  - W3 蒸馏塔：多段分馏塔流程窗（顶 150°C / 釜 260°C、侧线 180°C / 釜 240°C 的塔段温度与冷/热馏分液位）；
  - W4 熔铸炉：炉温 / 熔池液位 / 浇铸与模铸进度（热橙熔液带）；
  - W5 压缩工厂：空间场压缩率 / 折叠度表 + 压缩冲头行程 + 龙息注入读数（青绿场色）；
  - W6 锻造台：锻造力/炉温/淬火温度表 + 配方（装备）选择列或图标行。
- 六台的机器本体工业主色可微带进仪表窗玻璃/表框的强调色（例如用对应点缀色做仪表指针/读数），但面板饰面仍按上表 `fin`。

## 3. 配方与数值（排版/示例读数用；细节读下面文件核对）

必读数据源：
- `memory/mc-unit-operations-bedrock-alloy-design.md`（配方链、数值定案、6 台角色）
- `预览/终局奇观-20261228/_work/<mid>/design.md` + `machine.json`（本机签名、端口坐标/朝向、roles）
- `预览/终局材料与奇观-20261228/index.html`（原专题，含物品/流体/配方说明；可 grep 对应 mid / 中文名）
- `预览/终局奇观-20261228/_shared/ROUND5.md`、`ROUND6.md`（配色/端口/底座背景）

要点速览：
- **W1 aggregation_field**（roles: ITEM_IN, ITEM_OUT, FLUID_IN, GAS, FE, STRESS, CONTROLLER）：硬质相复合粉×2 + 钴锭×1 + 液态下界合金 1000 mB + 氩气 1000 mB → 人工基岩×2；600 刻 (30 s) / 240,000 FE (400 FE/t) / 128 SU / 高温。
- **W2 molecular_reassembler**（roles: ITEM_IN, ITEM_OUT, GAS, FE, STRESS, CONTROLLER；GAS 口单路双气：H₂/Ar 配气歧管）：掺钕激光玻璃棒×1 + 钨锭×2 + 氢 2000 mB + 氩 1000 mB → 人工下界之星×1；600 刻 / 480,000 FE (800 FE/t) / 128 SU / 高温。另有 点石成金（深板岩→金锭）与 铱兜底 配方——请在 design.md / 专题预览里核对后再放进面板（至少标出多配方可切换）。
- **W3 void_distillation_tower**（roles: ITEM_IN, ITEM_OUT, FLUID_IN, FLUID_OUT, FE, STRESS, CONTROLLER）：高温段 人工下界之星×1 → 虚空星馏分 2000 mB + 虚空釜残 250 mB（300 刻 / 48,000 FE / 48 SU / 高温，塔顶 150°C / 塔釜 260°C 抽象）；加热段 仿生龙息 2000 mB → 虚空息馏分 1000 mB + 虚空釜残 1000 mB（100 刻 / 16,000 FE / 32 SU / 加热，侧线 180°C / 釜 240°C 抽象）；应急路线：原版下界之星→星馏分 500+釜残 50；原版龙息瓶→息馏分 250+玻璃瓶+釜残 100。FLUID_OUT 双出液/进液。
- **W4 bedrock_foundry**（roles: ITEM_IN, ITEM_OUT, FLUID_IN, FLUID_OUT, FE, STRESS, CONTROLLER）：基岩合金锭 人工基岩×2 + 虚空星馏分 500 mB + 虚空息馏分 500 mB → 基岩合金锭×2（400 刻 / 160,000 FE / 400 FE/t / 96 SU / 高温）；液态下界合金 远古残骸/碎片 1→1000 mB、下界合金锭 1→5000 mB（240 刻 / 36,000 FE / 64 SU / 高温）。
- **W5 spatial_compressor**（roles: ITEM_IN, ITEM_OUT, FLUID_IN, FE, STRESS, CONTROLLER）：基岩合金块 基岩合金锭×9 + 龙息 100 mB → 基岩合金块×1（100 刻 / 36,000 FE）；金/铁块 9↔1 物流演示（读 design.md 确认槽位/模式）。
- **W6 bedrock_forge**（roles: ITEM_IN, ITEM_OUT, FE, STRESS, CONTROLLER）：9 条装备配方（4 甲 + 5 工具），护甲带能力原料（碳化钨 / 铱 / 碳-碳 / 人工基岩 各 1）——具体配方表读 `memory/mc-unit-operations-bedrock-alloy-design.md` / 专题预览 / design.md。

## 4. 交付（都在 `_work/<mid>/`）

| 文件 | 内容 |
|---|---|
| `gen.py` | 本机 GUI 确定性生成器（从工程根/任意目录都能跑；输出 `panel.json`；import 参考模块用绝对/相对路径定位 `工具/`）；内含自检（uw ≤208、h=240、ui/inv 区域不越界、ops 类型合法、0 外链、槽/罐/条数量与配方一致） |
| `panel.json` | `{"id","no","zh","en","uw","fin","power","canvas":{"w","h","ops":[...]},"info":[{"label","text"}...],"legend":[...],"notes":[...]}`；`info` 供汇总页展示（区划/要素说明 6~10 条） |
| `design.md` | 中文设计说明：定位、整体区划（坐标区）、每区内容、槽位/流体/气体/读数/停机原因清单、签名仪表窗、色板来源、与参考口径一致性、自检结果 |
| `out/` | 可选：自检光栅化 PNG（如需，可用 PIL 按 ops 1× 光栅化仅用于自查，不交付也行） |

自检（`gen.py` 内）：`uw` 为试算值（推荐 200~208）；canvas 240 高；`ui` 区不越界；`inv` 176×96；0 外链；所有 ops 为 `r/t/p/a`；文字不出界（可用 `G.tw/fit` 估宽）；槽位/罐位/读数不重叠。跑 `python 预览/终局奇观GUI-20261228/_work/<mid>/gen.py` 输出 `OK ...` 并写出 `panel.json`。

## 5. 禁止

- 不改 `_shared/`、`工具/`、`src/`、`预览/终局奇观-20261228/`、其它 `_work/<mid>/`、git；不 commit；不合并；不开浏览器。
- 不要修改 `工具/gen_machine_gui_preview.py` 或 `工具/v4_textures_v5.py`（只 import 读取）。
- 不要用 canvas 矢量渐变/阴影/模糊/外部字体 URL/图片外链；不要嵌任何原版贴图（物品图标用参考的字母/符号小图标画法）。
- 不要做「每台同一张面板只改名字」；6 台签名仪表窗与内容必须各自贴合配方与端口。

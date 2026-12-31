# 化学反应池 B2 + 结构方块摆放优化（两档密度）· 阶段一预览

> 状态：**阶段一 · 方案 / 待拍板（仅预览，未实装）**。共享任务 `task-39`。
> 用户拍板原话：「化学反应池走b2吧，然后结构方块再优化一下摆放，多放一点，增加一点饱满度，不要太多」。
> 范围：只写 `预览/化学反应池-B2优化-20261230/`；**未改** `src/`、`工具/`、`预览/新一系-20261227/_work/chemistry_pool/machine.json`、蓝图、配方或任何旧预览；未运行会写盘的生成器；未构建 / 自测 / 部署 / 启动游戏 / commit；未触碰 `refined-ore-textures` 等他人文件。
> 阶段二（等 lead 选档并 send go）：按选定档位把 B2 + 新增格落到真值并构建自证，见第 6 节。

---

## 0. 结论摘要

- **基准 = B2**：7×4×4、112 格；`19 v5k_deck`（钢灰地台，y=0 非端口格）+ `14 v5k_deck_olive`（背墙 y=1/z=0、y=2/z=0 各 7）+ `7 v5k_foldroof_olive`（折板顶 y=3/z=0）；8 格池列功能件（lq/rk/wr/ag/wr/rk + ld + fh）与 9 个功能格（控制器/端口/热源）全部不动。非空气 **57**、模型盒 **109**、几何分量 1；蓝图模拟 **57 blocks / palette 34 状态**（旧 brick 真值实测为 57/35，模拟口径已校准）。
- **两档新增密度**（全部是原 AIR 格 → SHELL，全部只用现有 v5k kit，**零新方块 / 零新贴图 / 零新配方**；`validate` 两档均 **0 errs**）：
  - **轻量档 · +5 格**：前左/前右钢柱 `kj:steel` ×2 ＋ 后廊西/东端橄榄柱 `kj:olive` ×2（东柱在 `fh` 集气罩正下方作支撑墩）＋ 池列西头朝南仪表 `yb:S` ×1。非空气 57→**62**；模型盒 109→**142**；palette 34→**37**（模拟）；blocks 57→**62**。
  - **适中档 · +8 格（推荐）**：轻量 5 格 ＋ 背墙中段 3 格橄榄压顶 `dz:olive`（`(2,2,1)(3,2,1)(4,2,1)`，贴在背墙上排南面、池列后方上空）。非空气 57→**65**；模型盒 109→**145**；palette 34→**41**（模拟）；blocks 57→**65**。
- **推荐：适中档 +8**。相对基准 57 格仅 +14%，仍通透；柱、仪表、压顶三种元素分别补前沿/后廊、化工仪表感、背墙中段厚度，不挡池列、hopper(1,2,2)、fh(6,2,1)、热源 HEAT(6,0,2) 或任何端口/操作面。若想更克制可选轻量 +5。
- **旧存档（用户世界 `新的世界 (9)`，chemistry_pool (-13,-60,-15) 已 brick 成型）**：`acceptedIds` 只能解决 40 个换色格，新增的 5/8 格仍缺，旧机不会自动成型；且旧砖外观本来就要换成 B2。**推荐 A：不做旧 brick 兼容，按新蓝图重建**（最小改动、零风险）；若想保住旧机进度，可选 B（40 格加旧 brick acceptedIds，再手动把 5/8 新增格补到旧机上恢复运行，外观仍是旧砖）；不推荐 C（新增格接受 air 的语义侵入方案）。详见第 7 节。

预览入口：[index.html](index.html)（单文件离线）｜总览：[contact_sheet.png](contact_sheet.png)｜层图：[renders/layer_maps.png](renders/layer_maps.png)｜现成件样张：[added_parts_sheet.png](added_parts_sheet.png)

---

## 1. 现状与基准（B2）

### 1.1 真值快照（阶段一未动真值）

| 真值文件 | 阶段一状态 | md5 |
|---|---|---|
| `预览/新一系-20261227/_work/chemistry_pool/machine.json` | 仍是旧 brick 版（`dz:brick`×33、`dg:brick:S`×7） | `C90AE15E93626EB0ADFF6B8ABEC6CEE6` |
| `src/main/java/com/rog/unit_operations/multiblock/MachineSpecsLibrary.java` | `build_chemistry_pool()` 仍是 brick（工作区另有他人改动；阶段二只应改 chemistry_pool 段） | `2823C863800D48B642EBB0C9F7E2CB41` |
| `src/main/resources/assets/unit_operations/schematics/化学反应池蓝图.nbt` | 旧 brick 版：57 blocks / palette 35；760 B | `7C1E0EAC5F76E039956AB8433F7A942F` |
| `src/main/java/com/rog/unit_operations/dev/UnitOperationsSelfTest.java` | 最高组 199；178–187 已占，**188–198 空**（阶段二建议 188，执行前再 grep） | `900B9A6CD49D89CDC1ADAA19A999F43D` |

> 本预览所有渲染/统计都以「B2 作为 base」构建（= 旧 brick 真值替换 40 格 + 新增格），未写回真值。

### 1.2 B2 基准映射（40 格）

| 分区 | 格数 | 旧 brick | B2 目标（token → block id，facing） |
|---|---:|---|---|
| y=0 地台（非端口） | 19 | `v5k_deck_brick` | `dz:steel` → `v5k_deck`，facing 0（N） |
| y=1,z=0 背墙下排 | 7 | `v5k_deck_brick` | `dz:olive` → `v5k_deck_olive`，facing 0（N） |
| y=2,z=0 背墙上排 | 7 | `v5k_deck_brick` | `dz:olive` → `v5k_deck_olive`，facing 0（N） |
| y=3,z=0 折板顶 | 7 | `v5k_foldroof_brick` | `dg:olive:S` → `v5k_foldroof_olive`，facing 2（S） |

不动：池列 `lq(1,1,2)`、`rk(2,1,2)`、`wr(3,1,2)`、`ag(4,1,2)`、`wr(5,1,2)`、`rk(6,1,2)`、`ld(1,2,2)`、`fh(6,2,1)`；9 功能格 `CONTROLLER(3,0,3)S chemistry_pool_terminal`、`ITEM_IN(1,0,3)S`、`ITEM_OUT(5,0,3)S`、`FE(2,0,0)N`、`STRESS(0,0,0)W`、`FLUID_OUT(4,0,0)N`、`FLUID_IN(0,0,2)W`、`GAS(6,0,0)N`、`HEAT(6,0,2)U create:blaze_burner`。

B2 基准渲染：`renders/base_{front,back,top,iso}.png`（validate 0 errs；57 实格 / 109 盒 / 几何分量 1）。

### 1.3 结构摆放问题（为什么加格、加在哪）

B2 基准里 y=1、y=2 的空格集中在四处：前沿 `z=3`（IN/K/OUT 上方全空）、后廊 `z=1`（背墙与池列之间一条走廊，除 `fh(6,2,1)` 全空）、背墙上排前侧、以及上方 `y=3,z>=1`。整体读起来：2 格高背墙 + 折板顶是一条“长棚”，前沿只有地台边缘，四角缺收口、缺仪表感——所以“饱满度”不用靠加高或大屋顶，只要：
1. 前沿两角立柱（收前沿、框住 IN/K/OUT 之间的操作面但又留出中间净空）；
2. 后廊两端立柱（收背墙两端，东端正好顶在酸雾罩 `fh` 下面，变成罩体的支撑墩）；
3. 池列西头放一座朝南的仪表（既有 `v5k_gauge`，表盘朝操作面）；
4. （适中档）背墙上排中段前方 3 格橄榄压顶，把背墙加厚成“胸墙 / 检修台肩”，顶部露出既有槽钢格纹。

---

## 2. 设计原则与硬约束（两档均满足）

- **只用现有 v5k kit 件**：`v5k_deck`、`v5k_deck_olive`、`v5k_foldroof_olive`、`v5k_column`、`v5k_column_olive`、`v5k_gauge`。均已实装（blockstate / item 模型 / 配方 / 6 面基础贴图齐全，已核对）；**0 新方块 / 0 新贴图 / 0 新配方**。
- **新格全部是原 AIR 格 → 角色 SHELL**：`y=1` 的 5 格（两档共用）与 `y=2` 的 3 格（仅适中档）。不删改任何现有格；不改变 7×4×4（112 格）尺寸；不改变控制器 `(3,0,3)` 朝南与全部 9 角色坐标/朝向；池列 8 格功能件不动。
- **不挡端口/操作/热源/功能件**：
  - 全部端口在 `y=0` 底座外圈朝外，新增格均在 `y>=1`，不占用端口格；
  - 前沿只放 `x=0` 与 `x=6` 两个角柱，`x=1/3/5`（IN / K / OUT）上方保持空气，操作面与中控台前方净空；
  - 后廊柱在 `(0,1,1)` 与 `(6,1,1)`，其中 `(6,1,1)` 正在 `fh(6,2,1)` 正下方，不挡罩口；`(3,2,1)` 压顶在 y=32..48，池件顶面在 y=32（同高以上），不压池列；压顶与 `hopper(1,2,2)`、`fh(6,2,1)` 均隔 ≥1 格；
  - `HEAT(6,0,2)` 上方仍是热槽 `rk(6,1,2)`，不动。
- **通透、不臃肿**：+5 / +8 格；不高过原最高点（y=3 折板顶仍为全机最高点；新柱最高到 y=2 层底即 y=32，低于折板顶 y=48..57；压顶 y=32..48 与背墙上排同高）。
- **验证**：`render.py` 的 `validate`（含端口朝外/角色计数/间距≥2/ITEM 净空/落地/连通/几何层接触）对 base/light/moderate 均 **0 errs、warns 0、几何分量 1**（无悬空）。

---

## 3. 两档密度候选

### 3.1 精确新增格清单（轻量档 +5，两档共用；适中档再加 3 格）

| # | 坐标 (x,y,z) | token | block id | facing | 角色 | 名称 | 摆放理由 |
|---|---|---|---|---|---:|---|---|---|
| 1 | (0,1,3) | `kj:steel` | `unit_operations:v5k_column` | 0 = north | SHELL | 前左角钢柱 | 前沿左角 deck 格正上方，与右前柱成对围出前沿门框；距 IN(1,0,3)/K(3,0,3) 均 2 格以上 |
| 2 | (6,1,3) | `kj:steel` | `unit_operations:v5k_column` | 0 = north | SHELL | 前右角钢柱 | 前沿右角，与左柱对称；不压 OUT(5,0,3) / HEAT(6,0,2) |
| 3 | (0,1,1) | `kj:olive` | `unit_operations:v5k_column_olive` | 0 = north | SHELL | 后廊西端柱 | 背墙西端前侧走廊端格，补西侧落地收头，与背墙同饰面 |
| 4 | (6,1,1) | `kj:olive` | `unit_operations:v5k_column_olive` | 0 = north | SHELL | 后廊东端柱（集气罩支撑墩） | 正在 `fh(6,2,1)` 正下方，为罩体补落地支撑墩并收东端 |
| 5 | (0,1,2) | `yb:S` | `unit_operations:v5k_gauge` | 2 = south | SHELL | 池列西头仪表立盘 | 紧邻 `lq(1,1,2)` 西侧空位，表盘朝南面向操作者，补化工仪表感 |
| 6 | (2,2,1) | `dz:olive` | `unit_operations:v5k_deck_olive` | 0 = north | SHELL | 背墙中段压顶·西（适中档） | 贴背墙上排 `(2,2,0)` 南面挑出 1 格，在 `wr(3,1,2)` 后方上空 |
| 7 | (3,2,1) | `dz:olive` | `unit_operations:v5k_deck_olive` | 0 = north | SHELL | 背墙中段压顶·中（适中档） | 正在 `ag(4,1,2)` 后方上空（y=32..48，池件顶 y=32 之上），与左右连成 3 格横带 |
| 8 | (4,2,1) | `dz:olive` | `unit_operations:v5k_deck_olive` | 0 = north | SHELL | 背墙中段压顶·东（适中档） | 与 `hopper(1,2,2)`、`fh(6,2,1)` 各隔 ≥1 格；收住中段胸墙 |

> token 语义与生成器一致：`kj:steel` / `kj:olive` → 对应立柱，facing 0；`yb:S` → `v5k_gauge` facing 2（南）；`dz:olive` → `v5k_deck_olive` facing 0。全部角色 SHELL、非端口。

### 3.2 统计对比

| 项 | 旧 brick 真值（实装） | B2 基准（预览） | 轻量档 +5 | 适中档 +8（推荐） |
|---|---:|---:|---:|---:|
| 尺寸 / 格数 | 7×4×4 / 112 | 7×4×4 / 112 | 7×4×4 / 112 | 7×4×4 / 112 |
| 非空气格 | 57 | 57 | **62**（+5） | **65**（+8） |
| 模型盒 | 109 | 109 | **142**（+4×7 柱盒 + yb 5 盒） | **145**（再 +3 个 dz 各 1 盒） |
| 几何分量 / 悬空 | 1 / 0 | 1 / 0 | 1 / 0 | 1 / 0 |
| 蓝图 blocks（模拟） | 57（实测） | 57 | **62** | **65** |
| 蓝图 palette 状态（模拟） | 35（实测） | 34 | **37** | **41** |
| validate errs | —（真值） | **0** | **0** | **0** |

新增后各方块计数（模拟）：

- 轻量档：`v5k_deck` 19、`v5k_deck_olive` 14、`v5k_foldroof_olive` 7、`v5k_column` 2、`v5k_column_olive` 2、`v5k_gauge` 1；功能格 9 + 池列 8 不变；合计 62。
- 适中档：`v5k_deck` 19、`v5k_deck_olive` **17**、`v5k_foldroof_olive` 7、`v5k_column` 2、`v5k_column_olive` 2、`v5k_gauge` 1；合计 65。
- palette 状态增加原因：`v5k_column`×2（同朝向 N，1 个状态）、`v5k_column_olive`×2（1 个）、`v5k_gauge` facing=south（1 个）；适中档再加 `v5k_deck_olive` 压顶在背墙上排前侧形成新的连纹连接组合（north 承接背墙、东西互为邻格），并改变部分背墙上排格子的南向连接位（+4 个新状态）。
- 模拟方法：只读调用 `gen_v5_machine_specs.resolve_token` + `gen_blueprint_machines._expected_props`（与阶段二生成器同一函数），不写任何文件；当前 brick 真值模拟得 57 blocks / 35 状态，与蓝图实测一致，校准通过。

### 3.3 渲染对比（16 张，640×640）

视图定义：`front` = 前右 3/4（az 45° el 26°）；`back` = 后左 3/4（az 135° el 22°）；`top` = 俯视（az 38° el 55°）；`iso` = 左后 3/4（az −45° el 28°，可看到背墙与后廊柱）。

| 档位 | front | back | top | iso |
|---|---|---|---|---|
| B2 基准 | `renders/base_front.png` | `renders/base_back.png` | `renders/base_top.png` | `renders/base_iso.png` |
| 轻量 +5 | `renders/light_front.png` | `renders/light_back.png` | `renders/light_top.png` | `renders/light_iso.png` |
| 适中 +8 | `renders/moderate_front.png` | `renders/moderate_back.png` | `renders/moderate_top.png` | `renders/moderate_iso.png` |

辅助图：
- `contact_sheet.png`：三档总览（front 大图 + back/top/iso 小图 + 计数）。
- `renders/layer_maps.png`：y=0..3 层图对照，琥珀 = 轻量新增 5 格、亮绿 = 适中再加 3 格。
- `added_parts_sheet.png`：用到的 6 个现成 v5k 件贴图样张（取自 src 实装贴图，证明 0 新贴图）。
- `renders/_explore_additions_sheet.png` 等探索稿：比选过程（含前沿四柱、屋顶前延、桁架门架等其它探索，未入选），仅辅助。

### 3.4 为什么这样摆 / 为什么推荐适中档

- **四角柱（前钢、后橄榄）**：前沿两柱落在 deck 角格 `(0,0,3)/(6,0,3)` 上，后廊两柱落在 `(0,0,1)/(6,0,1)` 上；前后两对柱把原本只有背墙+底座的机壳在四个角上“落地收口”。前柱用钢灰 `kj:steel` 与地台/池列钢件同色，后柱用 `kj:olive` 与背墙同色，颜色有层次；东后柱 `(6,1,1)` 顶面正好承托 `fh` 酸雾罩底面（几何层接触验证通过），补足罩体原来的悬挑观感。
- **仪表 `yb:S`**：`(0,1,2)` 是池列西头唯一的空位（lq 在西端），仪表立盘表盘朝南（操作面方向），既有 v5k 件，给左侧“供料/储罐”端补一个仪表锚点。
- **背墙中段压顶 3 格 `dz:olive`**：背墙上排 y=2/z=0 已有 7 格橄榄壳块，在 `(2..4,2,1)` 向前增加 1 格深度，等于给背墙加一道 3 格宽的“胸墙 / 台肩”——从正面看是中段橄榄量感增加、顶部露出既有槽钢十字格纹；从俯视看后廊被中段压顶分成左右两段，前后层次更丰富；既不碰 `hopper`（x=1）也不碰 `fh`（x=6），且不进入池列所在 z=2。
- **为什么推荐 +8 而不是 +5**：用户要“多放一点，增加一点饱满度，不要太多”。+5 只补了四个角和一个小仪表，剪影变化克制；+8 再加 3 格压顶后，背墙中段与前沿/后廊同时有内容，视觉饱满度明显提升，而新增格仍只有 8 格（+14% 非空气格），没有加高、没有新增屋顶、没有挡住任何功能面。若 lead/用户更偏好极简，轻量 +5 也完整可用。

---

## 4. 渲染与自检（本次实际执行）

- 渲染：只读复用 `预览/新一系-20261227/_shared/render.py`（在内存里给无后缀专属件 token 补 `:N`、中控台改用 src 真实 `chemistry_pool_terminal_clean_*` 贴图；未改源文件），对 base / light / moderate 各渲 front/back/top/iso 4 视角，共 16 张 640×640 PNG（均在本目录 `renders/`）。
- 校验结果（`_tools/render_stats.json`）：
  - base：errs=[]，warns=[]，非空气 57，盒 109，几何分量 1，pid 计数 19 deck + 7 foldroof + 8 池列（lq1/rk2/wr2/ag1/ld1/fh1）。
  - light：errs=[]，非空气 62，盒 142，几何分量 1，pid 新增 column 2、column_olive 2、gauge 1。
  - moderate：errs=[]，非空气 65，盒 145，几何分量 1，pid 新增 column 2、column_olive 2、gauge 1，deck 类 19+17（其中 3 格压顶并入 deck 计数）。
- 贴图/资产：无新方块/贴图/模型/配方；`added_parts_sheet.png` 的 6 个方块贴图均直接复制自 src 实装文件（`textures/src_*_{north,up}.png`）。
- 蓝图模拟（`_tools/sim_blueprint.py` → `_tools/sim_blueprint.json`）：base 57 blocks/34、light 62/37、moderate 65/41；当前 brick 真值 57/35 与实测一致（校准）。
- 未执行：写真值、运行生成器、构建、自测、部署、启动游戏；均待阶段二/授权。

---

## 5. 精确 `machine.json` 改动（阶段二用）

### 5.1 相对当前 brick 真值

1. B2 基准替换（40 格）：
   - `y=0` 非端口 19 格：`dz:brick` → `dz:steel`；
   - `y=1,z=0` 7 格与 `y=2,z=0` 7 格：`dz:brick` → `dz:olive`；
   - `y=3,z=0` 7 格：`dg:brick:S` → `dg:olive:S`。
2. 轻量档新增（5 格，两档共用）：
   - `y=1,z=1,x=0`：`.` → `kj:olive`
   - `y=1,z=1,x=6`：`.` → `kj:olive`
   - `y=1,z=2,x=0`：`.` → `yb:S`
   - `y=1,z=3,x=0`：`.` → `kj:steel`
   - `y=1,z=3,x=6`：`.` → `kj:steel`
3. 适中档再加（3 格）：
   - `y=2,z=1,x=2`：`.` → `dz:olive`
   - `y=2,z=1,x=3`：`.` → `dz:olive`
   - `y=2,z=1,x=4`：`.` → `dz:olive`
4. 同步更新 `signature` / `palette` / `notes` 文案（brick→钢/军绿搪瓷；补新增结构说明）；`pitch`、`roles`、`zh`、`en` 不变。

### 5.2 适中档最终 `layout`（轻量档把 `y=2,z=1` 行改回 `. . . . . . fh`）

```
y=0
STRESS:W dz:steel FE:N dz:steel FLUID_OUT:N dz:steel GAS:N
dz:steel dz:steel dz:steel dz:steel dz:steel dz:steel dz:steel
FLUID_IN:W dz:steel dz:steel dz:steel dz:steel dz:steel HEAT:U
dz:steel IN:S dz:steel K:S dz:steel OUT:S dz:steel
y=1
dz:olive dz:olive dz:olive dz:olive dz:olive dz:olive dz:olive
kj:olive . . . . . kj:olive
yb:S lq rk wr ag wr rk
kj:steel . . . . . kj:steel
y=2
dz:olive dz:olive dz:olive dz:olive dz:olive dz:olive dz:olive
. . dz:olive dz:olive dz:olive . fh
. ld . . . . .
. . . . . . .
y=3
dg:olive:S dg:olive:S dg:olive:S dg:olive:S dg:olive:S dg:olive:S dg:olive:S
. . . . . . .
. . . . . . .
. . . . . . .
```

轻量档最终 `layout`：`y=1,z=1` 行同 `kj:olive . . . . . kj:olive`，`y=1,z=2` 行同 `yb:S lq rk wr ag wr rk`，`y=1,z=3` 行同 `kj:steel . . . . . kj:steel`；`y=2,z=1` 行为 `. . . . . . fh`（无压顶）。

---

## 6. 阶段二影响与落地面（等 lead go）

| 步骤 | 动作 | 预期变化 / 验证 |
|---|---|---|
| 1 | 备份并记录 md5（machine.json / MachineSpecsLibrary.java / 化学反应池蓝图.nbt / UnitOperationsSelfTest.java）；`git status` 留底 | 当前 md5 见 §1.1；工作区存在他人既有改动，勿 reset/checkout/clean |
| 2 | 编辑 `预览/新一系-20261227/_work/chemistry_pool/machine.json`（B2 + 选定新增格 + signature/palette/notes） | 只改该文件；不改 `parts.py` / kit / 其它机器 |
| 3 | `python 工具/gen_v5_machine_specs.py` | 只应 `MachineSpecsLibrary.java` 的 `build_chemistry_pool()` 变化：40 格换 id + 5/8 格 AIR→SHELL；`size=7,4,4`、controller `(3,0,3)`、facing 2、roles 不变；其它机器段零变化；生成器读回+幂等自检通过 |
| 4 | `python 工具/gen_blueprint_machines.py` | 只应 `化学反应池蓝图.nbt` 变化：旧 57 blocks/35 状态 → 预计 light 62/37、moderate 65/41（以实际输出为准）；记录前后 md5；verify_nbt 通过 |
| 5 | 在 `UnitOperationsSelfTest.java` 新增一组（**建议第 188 组**；当前最高 199、188–198 空，执行前再 grep 最新；不碰 178–187 等他人组） | 断言：spec 尺寸/格数/角色 9 坐标朝向；非空气 62 或 65；各 block id 精确计数（v5k_deck 19、v5k_deck_olive 14/17、v5k_foldroof_olive 7、v5k_column 2、v5k_column_olive 2、v5k_gauge 1）；新增格期望 id/朝向（gauge facing=SOUTH）；蓝图 blocks/palette/代表格；四向旋转成型；若实现旧存档兼容则测 acceptedIds。**注意：现有 brick 计数断言属于灌装台（19+5）/烧结炉（22），不要改它们**；未发现 chemistry_pool 绑定 brick 的现有断言 |
| 6 | 只读检查 | `python 工具/check_blockstates.py`、`check_model_uv.py`、`check_model_faces.py`、`check_model_solid.py --all`、`gen_v5_machine_specs.py --verify-only`、`gen_blueprint_machines.py --verify-only`（记录结果；本次无新方块/模型，应不受影响） |
| 7 | 构建自证 | `bash 工具/构建并自证.sh` → 日志 `build_selftest_20261230_chem_pool_b2plus.log`；先核对当前最新基线（lead 给的是 16,783 断言/0 失败；执行前以最新日志/他人任务后的基线为准）；记录断言数、0 失败、jar md5；**不部署/不启动游戏/不 commit/reset/clean** |

> 若 lead 选择旧存档兼容方案 B/C（见第 7 节），需在上述步骤 3 前先扩展 `gen_v5_machine_specs.py`（多 id / 可选格输出）并同步 `gen_blueprint_machines.py` 解析/校验与自测；这会扩大改动面，需单独确认。

---

## 7. 旧存档兼容建议（用户现有 brick 成型池）

**已知**：用户世界 `新的世界 (9)` 的 chemistry_pool 位于 `(-13,-60,-15)`，按旧 brick 真值（57 格：33 `v5k_deck_brick` + 7 `v5k_foldroof_brick` + 8 池列 + 9 功能格）已成型。

### 7.1 实装后若完全不兼容

- 新 spec 期望 62（轻量）或 65（适中）个 SHELL 格，且 40 个基础格要求新 id；旧池在 40 个旧砖格 + 5/8 个缺失新增格上失配（共 45 / 48 个失配格）→ 结构校验失败、停止运行/失效。
- `BlueprintInstaller` 在客户端启动时同名覆盖 `schematics/化学反应池蓝图.nbt`，新蓝图会替换旧蓝图文件。

### 7.2 三个选项

| 选项 | 做法 | 改动量 | 结果 / 风险 |
|---|---|---|---|
| **A（推荐）** | 不做旧 brick 兼容；更新后用新蓝图重建（或原地保留控制器/功能格，把 40 个旧砖块换成 B2 方块并补上 5/8 个新结构格） | **0 生成器代码改动**（只按正常流程生成 spec/蓝图） | 干净、与 B2 新外观一致、蓝图/虚影/自测口径一致。代价：重建前旧池停机；若拆掉控制器 BE 可能掉出内部流体/物品/进度（未在游戏验证，建议保留控制器/功能格原地换壳 + 先备份世界） |
| B（部分兼容，可选） | 扩展 `gen_v5_machine_specs.py`：40 个换色格输出 `new MachineCell(new String[]{新id, 旧brick id}, facing, role, false)`；`MachineCell` 支持 1–3 个 acceptedIds，`gen_blueprint_machines.py` 解析器已支持该构造写法（蓝图仍写 `ids[0]`=新 id）。旧池的地台/背墙/折板顶旧 brick 会被接受 | 需改 spec 生成器 + 补自测（蓝图/ghost/verify 回归） | **仍不能自动成型**：还缺 5/8 个新增格；需把新增柱/仪表/压顶补放到旧池上才重新成型；此时外观仍是旧 brick，只是新增件是新色；之后仍需手动换 40 格才得到 B2 外观。优点是能保住旧机位置/可能保住 BE 内容并渐进换壳。旧砖朝向（deck/wall N、foldroof S）与新 spec facing 一致，朝向校验不冲突 |
| C（不推荐） | 在 B 基础上再让 5/8 个新增格接受 `minecraft:air`（`acceptedIds=[新id,"minecraft:air"]`）且 authoredFacing 设 `NO_FACING` 或 acceptedFacingMask=ALL_FACINGS（否则空气 actualFacing=-1 过不了朝向检查） | 改生成器模板 + 多 id/无朝向/空气备选测试 | 旧池更新后无需操作即可继续成型（40 格旧砖备选 + 5/8 格匹配空气）；但 5/8 格变成“可选装饰格”，缺块也能成型；`MachineGhostPlan` 会把空气当已满足、虚影不提示新增格；语义与工具假设被削弱。`ignored=true` 不可替代：`gen_blueprint_machines.build_nbt` 会跳过 ignored 格，新蓝图会丢新增块 |

### 7.3 建议

- **推荐 A**：用户拍板 B2 本就是为了换掉旧砖外观并增加饱满度；旧砖必须被替换，单独 acceptedIds 并不能让旧池自动变成新外观，反而要改生成器、加兼容测试。用新蓝图重建最直接、风险最小。实装/部署/进游戏由 lead 与用户安排（本次不做）；建议更新前备份世界；若想保住内部物料，优先保持控制器/功能格不动、只换外壳与补新增格。
- **若用户强烈要求旧池先保持可运行**：再选 B（最小生成器改动：仅 40 格多 id），并告知需手动补 5/8 个新增格；不建议 C。
- 以上失配数/行为来自只读代码（`MachineSpec.validate`、`acceptsFacing`、`MachineGhostPlan`、`BlueprintInstaller` 注释与实现），未进游戏验证。

---

## 8. 未验证 / 限制

- 阶段一全部为预览：未改真值、未运行任何写盘生成器、未构建/自测/部署/游戏；所有候选未实装。
- 蓝图片段数/方块数（base 57/34、light 62/37、moderate 65/41）为按现有生成器同口径的只读模拟，实际以阶段二生成器输出为准；模拟已用当前 brick 真值 57/35 校准一致。
- 旧存档影响基于只读代码分析，未实机验证旧池更新后的表现与 BE 物品/流体保留情况。
- `render.py` 既有现象（未改源文件，不阻塞）：现有 `v5s_chem_agiv` 被更严 `validate_special` 报 north/south、east/west 雷同；当前 machine.json 中无后缀专属件 token 需内存补 `:N` 再校验/渲染；中控台渲染已在内存改用 src 真实 clean 贴图。本次新增格均为已实装 kit 件，不受专属件审计影响。
- 阶段二前需重新核对并发改动：`MachineSpecsLibrary.java`、`UnitOperationsSelfTest.java`、`machine.json`、蓝图可能已有他人任务改动；重生成时确认只有 chemistry_pool 目标段/目标文件变化，不触碰他人内容。
- 视觉判断来自 640×640 渲染图；实机光照、连纹、碰撞/选中盒、操作体感未验证。

---

## 9. 本目录产出

| 文件 | 内容 |
|---|---|
| `index.html` | 单文件离线中文预览（阶段一 · 方案 / 待拍板）：B2 基准 vs 两档新增；多视角图/层图/样张；新增格表；machine.json 精确改动；spec/蓝图/selftest 影响；旧存档三选项；待拍板点 |
| `contact_sheet.png` | 三档总览（front 大图 + back/top/iso + 计数） |
| `added_parts_sheet.png` | 用到的 6 个 v5k 现成件贴图样张（0 新贴图） |
| `renders/layer_maps.png` | y=0..3 层图对照（高亮新增格） |
| `renders/base_{front,back,top,iso}.png` | B2 基准 4 视角 |
| `renders/light_{front,back,top,iso}.png` | 轻量档 +5 4 视角 |
| `renders/moderate_{front,back,top,iso}.png` | 适中档 +8 4 视角 |
| `renders/_explore_additions_sheet.png`、`exp_*.png` | 探索比选稿（辅助，不进入推荐结论） |
| `textures/src_*.png` | 6 个现成 v5k 件的 north/up 贴图（复制自 src） |
| `design.md` | 本文档 |
| `report.json` | 结构化：基准/两档新增/统计/渲染/精确改动/阶段二影响/旧存档建议/待拍板/未验证 |
| `_tools/*.py` + `render_stats.json` + `sim_blueprint.json` | 可复现脚本与中间结果（只写本目录；只读引用 `新一系/_shared` 与 `工具` 模块，-B 运行无 pycache） |

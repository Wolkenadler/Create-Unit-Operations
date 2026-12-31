# 化学反应池 `chemistry_pool` 重做 / 基础结构方块优化 · 设计调查与方案

> 状态：**方案 / 待拍板**（仅预览，未实装）。
> 范围：只写 `预览/化学反应池-重做-20261230/`；未改 `src/`、`工具/`、既有预览、蓝图、配方；未启动/激活 GUI；未运行任何会写 `src` 的生成器；未构建/自测/部署/进游戏；未 commit。
> 日期：2026-12-30 ｜ 共享任务 `task-27` ｜ Timeline 参考 `tree-48437cdfdd27e5e4` / 任务 `chem-pool-redesign`。

---

## 0. 结论摘要

- **现状**：`chemistry_pool` 是 v5 新一系多方块，**7×4×4**（112 格，非空气 57 格，模型盒 109，几何分量 1），控制器 `chemistry_pool_terminal` 在 `(3,0,3)` 朝南；**基础结构 40 格全是砖类**——`v5k_deck_brick` ×33（19 格地台 + 14 格 7×2 背墙）+ `v5k_foldroof_brick` ×7（折板顶），占非空气格 **40/57 = 70.2%**。其余 8 格是池列功能件（储罐/落料斗/浸槽×2/堰×2/搅拌槽/集气罩），9 格是端口/控制器/热源。
- **砖类的来历**：2026-12-28 第 3 批整改为解 C-01 科研入口死锁，把机壳由 `porcelain`（暖瓷）改成 `brick`。暖瓷饰面配方需要 `borosilicate_glass + boric_acid + gypsum`，而硼酸/石膏都只能由 `chemistry_pool` 自身产出——拿暖瓷修化学池会自锁。**所以砖不是专门设计的耐酸砖件，而是给通用钢地台/折板顶套 brick 色板的应急方案**：地台仍是十字沟槽 + 四个定位格 + 槽钢截面 + 黄铜吊耳；折板顶仍带黄铜铆点。大面砖红也容易和砖砌电弧炉、火力发电站等撞材质，且与鼠尾草绿终端 `#8fa58c` 不同色系。
- **两个方向都做了 3D 预览**（复用 `预览/新一系-20261227/_shared/render.py` 只读，按当前 brick 真值重绘基线）：
  - **方向 A 整机重做**：A1「鼠尾草搪瓷反应釜 + 洗涤塔 + 钢走道管桥」；A2「敞篷重钢酸洗线（钢柱列 + 贯通箱梁/酸雾主管 + 烟囱）」。二者**都保持 7×4×4 与 9 个端口/控制器坐标、朝向不变**，只换 shell 方块 id；分别新增 6 / 3 个专属件，非空气格 50 / 52。
  - **方向 B 保留布局/端口，只换基础结构方块**：B1 全钢灰（零新方块）；**B2 钢地台 + 现有 olive 搪瓷背墙/折板顶（推荐，零新方块/贴图/配方）**；B3 钢地台 + 新增 `sage` 鼠尾草搪瓷饰面（可选升级，需新增 4 个 v5k 变体与 4 条配方）。
- **推荐：优先 B2**（`19 → v5k_deck`，`14 → v5k_deck_olive`，`7 → v5k_foldroof_olive`）。零新方块、零新配方、配方无科研锁、不改坐标/端口/玩法/研究树，落地链与 2026-12-28 换砖修订完全同构；观感上砖红大面全部消失，变成钢灰槽钢地台 + 灰绿搪瓷背墙/折板顶，与鼠尾草绿终端同色系、与石墨冷灰电解池拉开。若想更贴近终端饱和度的鼠尾草绿选 B3；若想彻底改成化工厂工段剪影再上 A1（重钢语言选 A2）。

预览入口：[index.html](index.html)（单文件离线）｜总览图：[contact_sheet.png](contact_sheet.png)｜贴图样张：[textures_sheet.png](textures_sheet.png)

---

## 1. 现状调查（只读证据）

### 1.1 MachineSpec 与布局

来源：`src/main/java/com/rog/unit_operations/multiblock/MachineSpecsLibrary.java` 的 `build_chemistry_pool()`（L262–377）：

```java
return new MachineSpec("chemistry_pool", 7, 4, 4, 3, 0, 3, 2, cells);
// id=chemistry_pool, sizeX=7,sizeY=4,sizeZ=4, controller=(3,0,3), authoredMachineFacing=2(南)
```

- 总格 112；非空气 57；模型盒 109；盒子几何连通分量 1；全部角色两两曼哈顿距离 ≥2。
- 布局真值：`预览/新一系-20261227/_work/chemistry_pool/machine.json` + `parts.py`（专属件 `chem_weir`/`chem_agiv`/`chem_hood`）。
- 蓝图实测（只读 gzip+NBT 解码 `src/main/resources/assets/unit_operations/schematics/化学反应池蓝图.nbt`）：`size [7,4,4]`，**57 blocks / palette 35 状态**。

层图（x=0..6 西→东；z=0 北/背 → 3 南/前；y=0 底 → 3 顶）：

```
y=0  STRESS:W  dz:brick  FE:N  dz:brick  FLUID_OUT:N  dz:brick  GAS:N
     dz:brick  dz:brick  dz:brick  dz:brick  dz:brick  dz:brick  dz:brick
     FLUID_IN:W dz:brick dz:brick  dz:brick  dz:brick  dz:brick  HEAT:U
     dz:brick  IN:S      dz:brick  K:S       dz:brick  OUT:S     dz:brick
y=1  dz:brick ×7（背墙下排）
     . . . . . . .
     . lq rk wr ag wr rk
     . . . . . . .
y=2  dz:brick ×7（背墙上排）
     . . . . . . fh
     . ld . . . . .
     . . . . . . .
y=3  dg:brick:S ×7（折板顶）
     ……其余为空
```

### 1.2 9 个功能角色（端口/控制器/热源）——全部候选沿用

| 角色 | 坐标 (x,y,z) | 朝向 | 方块 | 说明 |
|---|---|---|---|---|
| CONTROLLER | (3,0,3) | S | `unit_operations:chemistry_pool_terminal` | 前沿居中；authored 机朝向 = S(2) |
| ITEM_IN | (1,0,3) | S | `unit_operations:item_input_port` | 前沿左 |
| ITEM_OUT | (5,0,3) | S | `unit_operations:item_output_port` | 前沿右 |
| FE | (2,0,0) | N | `unit_operations:machine_fe_port` | 北边底座外圈 |
| STRESS | (0,0,0) | W | `unit_operations:machine_stress_port` | 西北角底座外圈 |
| FLUID_OUT | (4,0,0) | N | `unit_operations:machine_fluid_port` | 北边底座外圈 |
| FLUID_IN | (0,0,2) | W | `unit_operations:machine_fluid_port` | 西边底座外圈 |
| GAS | (6,0,0) | N | `unit_operations:machine_gas_port` | 东北角底座外圈 |
| HEAT | (6,0,2) | U | `create:blaze_burner` | 热槽 `rk(6,1,2)` 正下方 |

### 1.3 当前方块清单（蓝图 57 格实测）

| 数量 | 方块 id | 分类 |
|---:|---|---|
| 33 | `unit_operations:v5k_deck_brick` | **砖类基础结构**（地台 19 + 背墙 14） |
| 7 | `unit_operations:v5k_foldroof_brick` | **砖类基础结构**（折板顶） |
| 2 | `unit_operations:v5k_vat` | 浸槽 `rk` (2,1,2)/(6,1,2) |
| 2 | `unit_operations:v5s_chem_weir` | 阶梯溢流堰 `wr` (3,1,2)/(5,1,2) |
| 2 | `unit_operations:machine_fluid_port` | FLUID_IN / FLUID_OUT |
| 1 | `unit_operations:item_input_port` | ITEM_IN |
| 1 | `unit_operations:item_output_port` | ITEM_OUT |
| 1 | `unit_operations:machine_fe_port` | FE |
| 1 | `unit_operations:machine_stress_port` | STRESS |
| 1 | `unit_operations:machine_gas_port` | GAS |
| 1 | `create:blaze_burner` | HEAT |
| 1 | `unit_operations:chemistry_pool_terminal` | CONTROLLER |
| 1 | `unit_operations:v5k_tank` | 立式储罐 `lq` (1,1,2) |
| 1 | `unit_operations:v5k_hopper` | 落料斗 `ld` (1,2,2) |
| 1 | `unit_operations:v5s_chem_agiv` | 搅拌反应槽 `ag` (4,1,2) |
| 1 | `unit_operations:v5s_chem_hood` | 酸雾集气罩 `fh` (6,2,1) |

**砖类拆分（40 格）**：地台 `y=0` 非端口 19 格（28 − 9 个功能格）＋ 背墙 `y=1,z=0` 7 格 ＋ 背墙 `y=2,z=0` 7 格 ＋ 折板顶 `y=3,z=0` 7 格。剩下的 8 格池列功能件与 9 格功能口不属于基础结构。

### 1.4 砖类资产来源与生成链

| 项 | `v5k_deck_brick` | `v5k_foldroof_brick` |
|---|---|---|
| 中文名（lang） | 砖砌地台饰件 / Brick Platform Deck Trim | 砖砌折板顶饰件 / Brick Folded Roof Cap Trim |
| 几何真值 | `预览/新一系-20261227/_shared/kit.py` → `PART["deck"]`：整格立方 `(0,0,0,16,16,16)` | 同上 → `PART["foldroof"]`：4 段阶梯折板（沿 Z 逐级抬高 3/5/7/9px），另有 4 个转角形状 |
| 贴图真值 | `kit._t_dz(fin)`：`_dz_plate()` 2×2 菱形簇底纹 + 顶面十字沟槽 + 四定位格 + 四侧槽钢截面 + **黄铜吊装耳 `B2(..., "B")`**；`fin="brick"` 仅替换色板（`#633a26…#d09069`） | `kit._t_dg(fin)`：D4 底纹 + 四段折板纹 + **黄铜铆点 `B2(..., "B")`**；`fin="brick"` 仅替换色板 |
| 实装资源 | 16×16 贴图 PNG **81** 张（连通 mask 变体）、block 模型 **65** 个、blockstate 1、物品模型 1、配方 1、lang 4 键 | 贴图 **105** 张、block 模型 **81** 个（含 5 形状）、blockstate 1、物品模型 1、配方 1、lang 4 键 |
| 生成链 | 真值 `kit.py` → `工具/gen_v5_shapes.py` 生成 `V5Shapes.java` → `工具/gen_v5_blocks_assets.py`（贴图经 `工具/v5_textures.py` 装载 kit / parts，写 blockstates / models / textures / lang / loot）→ `工具/gen_v5_recipes.py` 写配方 → `工具/gen_v5_machine_specs.py` 写 `MachineSpecsLibrary.java` 等 → `工具/gen_blueprint_machines.py` 写 `化学反应池蓝图.nbt` | 同左 |
| 配方 | `craft_v5k_deck_brick.json`：`create:compacting` heated，铁板×2 + 铜板 + 耐酸砖×2 + 铸石 → 4，无科研锁 | `craft_v5k_foldroof_brick.json`：heated，铁板 + 铜板 + 耐酸砖×2 + 铸石 → 4，无科研锁 |
| 其它引用 | 灌装台 `v5k_deck_brick`×19 + `v5k_foldroof_brick`×5、真空烧结炉 `v5k_deck_brick`×22，以及 `GasMachineSpecs` / `MetallurgyMachineSpecs` / `EndgameMachineSpecs` 等 | 同左 ⇒ **旧方块不能删** |

**砖类不是“耐酸砖专用件”的证据**：`kit.raw_faces("deck","brick")` 与 src `v5k_deck_brick_up.png`（mask 0）逐像素一致；出图可见地台仍是金属槽钢排版，只是色板变成砖红，黄铜吊耳与黄铜铆点仍在。另经只读核对：`kit.face("deck","brick","up",15)`（连纹态）与 src 孤立单块贴图（mask 0）不同属于 mask 语义，非缺陷。

### 1.5 为什么现在是砖类（2026-12-28 第 3 批整改）

证据：`工具/audit_recipes_20261227/batch3_changes.md`、`预览/新一系-20261227/_work/chemistry_pool/design.md`「饰面换砖修订」。

- 暖瓷（porcelain）饰面配方（`craft_v5k_deck_porcelain.json`、`craft_v5k_foldroof.json`）：`borosilicate_glass + boric_acid + gypsum`。
- 只读核对 `src/main/resources/data/unit_operations/recipe/`：
  - 产 `boric_acid` 的配方只有 `chem_pool_boric_acid.json`（`unit_operations:chemistry_pool`）。
  - 产 `gypsum` 的配方：`chem_hydrofluoric_acid.json`、`chem_phosphoric_acid.json`、`chem_co2_calcite.json`、`chem_pool_filter_cake_recover.json`，全部是 `unit_operations:chemistry_pool`。
- 所以 2026-12-28 把 `dz:porcelain → dz:brick`、`dg:porcelain:S → dg:brick:S`，结构/接口/剪影不变，解 C-01。**如果今天直接换回暖瓷，会重现科研入口死锁**（除非另改配方）。

安全替代（现有、无化学池依赖、无科研锁）：

- `v5k_deck`（钢灰地台饰件）：`create:zinc_ingot + cast_stone + iron_sheet×2 + copper_sheet`。
- `v5k_deck_olive`（军绿地台饰件）：`cast_stone + green_dye + basalt_fiber + iron_sheet×2 + copper_sheet`；`basalt_fiber` = 粉碎 `cast_stone`（`ind_crush_cast_stone_fiber.json`），`cast_stone` = 4 玄武岩加热压实（`ind_cast_stone.json`）。
- `v5k_foldroof_steel`（钢灰折板顶饰件）/ `v5k_foldroof_olive`（军绿折板顶饰件）：同 additives，核为铁板 + 铜板。

### 1.6 美术口径与终端

- 项目底线（`memory/mc-unit-operations-design-language.md` + `unit-operations-art` 技能）：**Create + 1970s 搪瓷**；机器结构件 3–7 色/面、1px 暗边 + 一条结构线、无孤立噪点、不撒无意义铆钉；地基只做矩形、无悬空、接口放底座外圈、成对距离 ≥2；不套通用大盒子、同类机器主色拉开。
- **与电解池区分**：电解池 = 石墨蓝灰主色 + 冷蓝电解液 + 石墨电极 + 整流柜柱 + 顶置 GC 集气室（5 宽小池，`v5k_deck_graphite`/`v5k_foldroof_graphite`）。化学池应走暖/搪瓷 + 酸黄绿液 + 长条池列，不用石墨冷灰作主色。
- 终端：`预览/池终端贴图重置-R2-20261230/designs.py`——`chemistry_pool_terminal` clean 主体色 **#8fa58c 鼠尾草绿搪瓷**，反应液青绿 `#45b8a4/#2a7f74`，黄铜框/搅拌轴、琥珀加料珠/表针、炭黑腔；五面 clean 贴图 3–7 色、孤立 0、max channel ≤238。
- 本预览沿用：3–7 色/面、无孤立像素、无亮白线；A1/A2 新件贴图全部通过 `render.py` 的 `validate_special` 审计；B3 的 `sage` 色板围绕 `#8fa58c`。

### 1.7 既有预览 / 设计稿（定位结果，不整目录灌入）

| 路径 | 用途 / 现状 |
|---|---|
| `预览/新一系-20261227/_work/chemistry_pool/design.md` | v5 设计说明（2026-12-27 三轮修订 + 2026-12-28「饰面换砖修订」；正文仍保留大量 porcelain 旧描述） |
| `预览/新一系-20261227/_work/chemistry_pool/machine.json` | **当前真值：brick 版**（`dz:brick` ×33、`dg:brick:S` ×7、端口/池列不变） |
| `预览/新一系-20261227/_work/chemistry_pool/out/chemistry_pool_main.png` / `_back.png` / `summary.json` | **旧稿**：渲染于 2026-12-28 换砖前（porcelain）；`summary.json` 记录 7×4×4 / 57 / 109 |
| `预览/新一系-20261227/index.html`（池族卡片 L751–880） | 文字/图片仍为 porcelain 旧稿；仅记录，未改 |
| `预览/池子/`、`预览/池子3d/` | 更早的池体设计稿（64×64 图集、旧 `chemistry_pool` 方块 / `工具/bbmodel/chemistry/chemistry_pool.bbmodel`；旧池方块 2026-12-26 已删除，不进 v5 spec），仅作沿革证据 |
| `预览/池终端贴图重置-R2-20261230/` | 两池终端 R2 clean 贴图；化学池终端主体 #8fa58c 鼠尾草绿搪瓷 |
| `预览/新一系-20261227/_shared/render.py`、`kit.py` | 本次**只读**复用校验/渲染；未改源文件 |
| `预览/化学池配方-20261226/方案.md` | 配方线设计存档（与本次外观无关） |

> 说明：为了公平对比，本目录用 `render.py` 按当前 `machine.json`（brick）重渲了 `renders/current_front.png` / `current_back.png`；中控台格换用了 src 真实 `console_term/chemistry_pool_terminal_clean_*` 贴图（`render.py` 默认用的是旧 `v4_console_*`）。

---

## 2. 方向 B：保留当前布局/端口，只优化/替换基础结构方块

**共同前提**：7×4×4、9 角色/端口坐标与朝向、五格池列（lq/rk/wr/ag/wr/rk）+ 料斗 + 集气罩、`57` 非空气格与 `109` 模型盒**全部不变**；只动 40 格基础结构（地台 19 + 背墙 14 + 折板顶 7）。

### 2.1 候选对比

| 候选 | 地台 19 | 背墙 14 | 折板顶 7 | 新方块 | 配方锁 | 观感 |
|---|---|---|---|---|---|---|
| 当前 | `v5k_deck_brick` | `v5k_deck_brick` | `v5k_foldroof_brick` | — | 无 | 大面砖红 40/57；像砖砌机房/木柜；与终端异色 |
| **B1 全钢灰** | `v5k_deck` | `v5k_deck` | `v5k_foldroof_steel` | 0 | 无 | 干净中性钢灰；搪瓷/化学感弱、略单调 |
| **B2 钢 + olive 搪瓷（推荐）** | `v5k_deck` | `v5k_deck_olive` | `v5k_foldroof_olive` | 0 | 无 | 钢灰槽钢地台 + 灰绿搪瓷大背墙/折板顶；呼应终端鼠尾草绿 |
| **B3 钢 + sage 新饰面（可选）** | `v5k_deck` | `v5k_deck_sage`（新增） | `v5k_foldroof_sage`（新增） | 4（若整套加入 kit：deck/column/truss/foldroof） | 需新配方，待审计 | 更绿更亮的 1970s 鼠尾草搪瓷；最贴终端 #8fa58c |

渲染图（front = 前右 3/4 az=45° el=26°；back = 后左 3/4 az=135° el=22°）：

- 当前：`renders/current_front.png`、`renders/current_back.png`
- B1：`renders/b1_steel_front.png`、`renders/b1_steel_back.png`
- B2：`renders/b2_olive_mix_front.png`、`renders/b2_olive_mix_back.png`
- B3：`renders/b3_sage_preview_front.png`、`renders/b3_sage_preview_back.png`

> B3 为**预览色板**：本次只在内存中给 `kit.PAL` 注入 `sage`（e `#3d4e44` / d `#4a5d52` / m `#6f8577` / k `#7b9284` / l `#879f90` / h `#97af9f` / H `#a7c0af`）并生成 deck/foldroof 贴图渲染；未落位到 kit.py / v4_textures_v5.py / 生成器。style 层审计通过（57 格、109 盒、几何分量 1）。

### 2.2 旧 → 新映射与格数

| 分区 | 格数 | 当前 | B1 | B2（推荐） | B3（可选，新饰面） |
|---|---:|---|---|---|---|
| y=0 地台（非端口） | 19 | `v5k_deck_brick` | `v5k_deck` | `v5k_deck` | `v5k_deck` |
| y=1,z=0 背墙下排 | 7 | `v5k_deck_brick` | `v5k_deck` | `v5k_deck_olive` | `v5k_deck_sage` |
| y=2,z=0 背墙上排 | 7 | `v5k_deck_brick` | `v5k_deck` | `v5k_deck_olive` | `v5k_deck_sage` |
| y=3,z=0 折板顶 | 7 | `v5k_foldroof_brick` | `v5k_foldroof_steel` | `v5k_foldroof_olive` | `v5k_foldroof_sage` |
| **合计** | **40** | 40 砖 | 33 钢 + 7 钢顶 | 19 钢 + 14 olive + 7 olive 顶 | 19 钢 + 14 sage + 7 sage 顶 |

配套：8 格池列功能件 + 9 格功能口/中控台/热源**不动**；`v5k_deck` 与 `v5k_deck_olive` 均按 `dz` token 默认 facing=0，`v5k_foldroof_olive` 保持 facing=S(2)（与当前 `dg:brick:S` 一致）。

### 2.3 贴图 / 模型样张

- 贴图样张总表：`textures_sheet.png`（16×16 原图等比放大）；`textures/` 下逐张 `*.png`：
  - 当前砖：`cur_deck_brick_{up,north}.png`、`cur_foldroof_brick_{up,north}.png`（由 `kit.face(...,mask=15)` 生成，与 src 单块 mask=0 贴图同一色板）。
  - B1/B2：`deck_steel_*`、`deck_olive_*`、`foldroof_steel_*`、`foldroof_olive_*`（现有 src 实装饰面）。
  - B3：`deck_sage_*`、`foldroof_sage_*`（预览合成）。
- 模型：B 组全部复用现有模型/blockstate 文件（无新模型）；`v5k_deck[_olive]` 为 16³ 整块立方；`v5k_foldroof[_olive]` 为 4 段折板（直段）+ 4 转角形状。
- 配方：B1/B2 所需 4 个方块（`v5k_deck`、`v5k_deck_olive`、`v5k_foldroof_steel`、`v5k_foldroof_olive`）均已有 `craft_*.json` 且无科研锁（已只读核对）；无需新配方。

### 2.4 对现有蓝图 / 存档 / 成型的影响（B 组共通）

1. **必须重生成蓝图**：`化学反应池蓝图.nbt` 的 block id 会变（仍 57 blocks；palette 状态数由生成器给出，当前实测 35 是换材前值）。
2. **蓝图自动更新**：`BlueprintInstaller` 在客户端启动时**同名覆盖**实例 `schematics/` 下的 `.nbt`（非 `Files.exists` 守卫）⇒ 新 jar 启动后旧蓝图文件会被新版替换。
3. **旧存档里已建好的 brick 池**：若新 `MachineSpec` 只接受新 id，下次结构校验会失配/停机。两种处理（待拍板）：
   - a) 不保留：拆掉旧砖块重建（最简单，零生成器改动）；
   - b) 保留兼容：`MachineCell` 已支持 1–3 个 `acceptedIds`；扩展 `gen_v5_machine_specs.py`，让受影响的 40 格输出 `new MachineCell(new String[]{新id, 旧brick id}, ...)`，默认期望/蓝图仍写 `acceptedIds[0]`=新 id。`gen_blueprint_machines.py` 的解析已能读多 id 写法（`new MachineCell(new String[]{...}, ...)`），蓝图校验比 `ids[0]`；但需复跑蓝图/自测确认。纯换皮（B1/B2 不换几何）是唯一能让旧机器“看起来换了脸仍成型”的路径。
4. **方块保留**：`v5k_deck_brick` / `v5k_foldroof_brick` 仍被灌装台（19+5）、真空烧结炉（22）及气体/冶金/终局机引用，**不能删方块/删资源/删配方**；本方案只是在 `chemistry_pool` 的 spec/蓝图里不再使用。
5. **配方/研究树**：B1/B2 不动任何配方、研究树、配方统计（75 条 chemistry_pool 配方等全部不变）。

### 2.5 B2 最少改动落地方案（确认后执行）

1. `预览/新一系-20261227/_work/chemistry_pool/machine.json`：按 §2.2 改 `layout` 40 个 token；`signature`/`palette`/`notes` 改搪瓷/钢口径；`design.md` 补修订（顺带把过时的 porcelain 段落标注）。`parts.py` 不动。
2. 运行 `python 工具/gen_v5_machine_specs.py` → 重生成 `MachineSpecsLibrary.java`（只 `build_chemistry_pool()` 变化：19× `v5k_deck` facing 0、14× `v5k_deck_olive` facing 0、7× `v5k_foldroof_olive` facing 2；其它机器零变化；生成器自带读回 + 幂等自检）。
3. 运行 `python 工具/gen_blueprint_machines.py` → 重生成 `化学反应池蓝图.nbt`（只此一张变化；57 blocks；verify_nbt 校验通过）。
4. 自测：本次检索 `UnitOperationsSelfTest.java` **未发现绑定 chemistry_pool 的砖块 id/计数断言**（`v5k_deck_brick` 的计数断言属于灌装台第 152 组、真空烧结炉第 155 组等，不要误改）。仍必须经用户授权后运行 `bash 工具/构建并自证.sh` 并确认 0 失败；若 `check_blockstates.py` / `check_blueprint_installer.py` / `新一系 index` 生成脚本有 chemistry_pool 硬编码，再同步。
5. （可选）存档兼容：按 §2.4-3b 扩展 `gen_v5_machine_specs.py` 输出多 id；复跑规格/蓝图/自测。
6. （可选）旧预览同步：重出 `预览/新一系-20261227/_work/chemistry_pool/out/*.png` 与 `index.html` 池族卡片（目前仍是 porcelain 旧稿）。
7. 构建/部署/实机验收：均待用户确认后另行执行（本次未做）。

### 2.6 B3 附加改动（若选“精确鼠尾草搪瓷”）

- 在 `预览/新一系-20261227/_shared/kit.py` 的 `FINISHES` 与色板（`PAL` 真值在 `工具/v4_textures_v5.py`，kit 复用 `V5.PAL`）加入 `sage`；kit 4 个可换饰面件会自动各多一套：`v5k_deck_sage`、`v5k_column_sage`、`v5k_truss_sage`、`v5k_foldroof_sage`（v5k 35 → 39）。
- 同步：`工具/gen_v5_blocks_assets.py`（`FINS_ZH/EN` 名称 + 数量断言）、`工具/gen_v5_recipes.py`（`FIN_ADD["sage"]`、`FIN_PARTS` 列表 + 新配方，必须过配方 de-dup 审计且不依赖化学池产物）、`工具/gen_v5_shapes.py`（ID 数量断言/枚举随 FINISHES）、`v5_textures.py` / `check_*` / `UnitOperationsSelfTest` 里 v5k 数量/名称断言。
- 然后同 B2 重生成 spec/蓝图并构建自测。
- 本次只验证了 sage 的 deck/foldroof 贴图（`kit.face(..., "sage", ...)` 由 `ramp_tm("sage")` 自动生成）与渲染审计；column/truss 未出图。

---

## 3. 方向 A：整机重做一版

两套候选都**保持 7×4×4 与全部 9 个端口/控制器坐标、朝向不变**（因此不用改端口/能力/BE 逻辑/蓝图尺寸；但 shell 方块 id 大改 → 必须重生成 spec/蓝图，新增专属件/配方/资源；旧存档兼容问题同 B）。两套均经 `render.py` 校验：0 errors、模型盒全连通地面（几何分量 1）、角色各 1 个且不相邻。

### 3.1 A1 · 搪瓷反应釜 + 酸雾洗涤塔 + 钢走道管桥（1970s 搪瓷化工厂）

- **风格**：去 2 格砖背墙 + 砖折板顶；西后角立 2 格高**鼠尾草搪瓷反应釜**（八角收边筒身、钢裙座、正面/侧面青绿液位视窗、平顶法兰盖+短颈）；东后角立 3 格高**钢制酸雾洗涤塔**（底法兰 + 筒身 + 鼠尾草识别带 + 侧液位计 + 塔冠排放筒）；塔身南向接口接原 `fh` 集气罩北颈；2 格高**钢走道管桥**（x=2..5）横跨釜/塔，带栏杆 + 鼠尾草搪瓷工艺管；走道由钢柱列支撑，下方一截管段 + 阀门；左前角加仪表盘 `yb`。
- **材料/分层**：钢灰槽钢地台 `dz:steel`×19；钢柱 `kj:steel`×2、管段 `rg`×1、阀门 `zf`×1、仪表 `yb`×1；五格池列 `lq/rk/wr/ag/wr/rk` + 料斗 `ld` + 集气罩 `fh` 保留（钢色 + 酸黄绿液）；新件主色：鼠尾草搪瓷（与终端同族）+ 钢灰 + 青绿反应液 + 少量黄铜点（无黄铜大面、无热橙堆砌）。
- **新专属件（6 个 v5s id）**：
  - `chem_rx_b`（rx_b，5 盒，1 格）：反应釜下段（核心 `(2,0,2)–(14,16,14)` + 四向收边条共 5 盒）(1,1,0)
  - `chem_rx_t`（rx_t，7 盒，1 格）：反应釜上段（筒身 y0..10 + 肩台 + 顶盖+短颈）(1,2,0)
  - `chem_scr_b`（scr_b，2 盒，1 格）：洗涤塔基座 + 筒身 (6,1,0)
  - `chem_scr_m`（scr_m，2 盒，1 格）：洗涤塔中段 + 南向接口（接 fh 北颈）(6,2,0)
  - `chem_scr_t`（scr_t，3 盒，1 格）：塔冠（收肩 + 短排放筒）(6,3,0)
  - `chem_walk`（walk，4 盒，4 格）：钢走道管桥（格栅板 + 栏杆 + 搪瓷工艺管）(2..5,2,0)
- **规格变化**：非空气 57 → **50**；模型盒 109 → **135**；尺寸/角色/端口坐标全不变。新增 6 个方块 id + 6 条配方 + 贴图/模型/blockstate/lang/loot；需重生成 `V5Shapes.java`、v5 资源、配方、`MachineSpecsLibrary.java`、蓝图、自测计数。
- **优点**：剪影彻底改变（釜+塔+走道，一眼是湿法化工工段）；与终端鼠尾草绿/青绿液同色，与电解池石墨冷灰/电极/GC 彻底区分；端口/尺寸/玩法不变。
- **缺点/风险**：新增 6 件/6 配方 + 资源，落地与自测量最大；旧存档砖池不兼容（除非双 id）；非空气格减少 7 格；新件贴图为预览稿，落位需按 BlockGen/生成链重出并实机校色。
- **渲染**：`renders/a1_enamel_reactor_front.png`、`_back.png`、`_top.png`（top = az 38° el 55°）。
- **校验**：`validate` OK（0 errs）；`validate_special` 对新增 6 件全部通过（无雷同面、3–7 色、无孤立像素、盒连通无悬空、均贴格边）。

A1 层图（preview；`*`=新专属件）：

```
y=0  STRESS:W dz:steel FE:N dz:steel FLUID_OUT:N dz:steel GAS:N
     dz:steel ×7
     FLUID_IN:W dz:steel ×5 HEAT:U
     dz:steel IN:S dz:steel K:S dz:steel OUT:S dz:steel
y=1  . rx_b* kj:steel rg zf kj:steel scr_b*
     . . . . . . .
     . lq rk wr ag wr rk
     yb . . . . . .
y=2  . rx_t* walk* walk* walk* walk* scr_m*
     . . . . . . fh
     . ld . . . . .
     . . . . . . .
y=3  . . . . . . scr_t*
     . . . . . . .
     . . . . . . .
     . . . . . . .
```

### 3.2 A2 · 敞篷重钢酸洗线（钢柱列 + 贯通箱梁/酸雾主管 + 烟囱）

- **风格**：无背墙无屋顶的敞开龙门剪影。后沿钢柱列（4 柱）+ 柱间电机/阀门/泵站；y=2 贯通 6 格**重钢箱梁走道 + 酸雾主管**（南面：深钢箱梁 + 暖白搪瓷主管 + 琥珀安全压边；北面：钢箱梁 + 鼠尾草搪瓷主管）；东北角 2 格高**方烟囱**（钢筒 + 琥珀环带 + 鼠尾草识别带 + 排放唇口；西向接主管、南向接 `fh` 集气罩）；池列/料斗/仪表保留。
- **材料/分层**：钢灰槽钢地台 `dz:steel`×19；钢柱 `kj:steel`×4 + 电机 `dy` + 阀门 `zf` + 泵 `bp` + 仪表 `yb`；池列 `lq/rk/wr/ag/wr/rk` + `ld` + `fh`；新件主色：深钢灰 + 暖白搪瓷管 + 琥珀安全边 + 少量鼠尾草识别带。
- **新专属件（3 个 v5s id）**：
  - `chem_spine`（spine，4 盒，6 格）：工字箱梁 (0,0,2–16,5,14) + 主管 (0,6,6–16,11,12) + 2 吊架 (x=3..5 / 11..13, y5..6, z7..11)，y=2,z=0,x=0..5
  - `chem_stk_m`（stk_m，4 盒，1 格）：底法兰 + 筒身 + 西向接主管 + 南向接 `fh` 的接口，y=2,z=0,x=6
  - `chem_stk_t`（stk_t，3 盒，1 格）：筒身 + 环箍 + 排放唇口（顶面暗色排气口），y=3,z=0,x=6
- **规格变化**：非空气 57 → **52**；模型盒 109 → **157**；尺寸/角色/端口坐标全不变。新增 3 个方块 id + 3 条配方 + 贴图/模型/blockstate/lang/loot；生成链改动同 A1（量最少的 A 方向）。
- **优点**：重工业钢板语言直接，与搪瓷/砖砌机器区分强；A 方向中新增件最少（3 件）；钢件全部复用现有 kit；无新饰面/配方锁。
- **缺点/风险**：钢灰为主、1970s 搪瓷色彩弱于 A1（靠暖白主管+琥珀边点睛）；仍要新增 3 件/3 配方/资源/规格/蓝图/自测；箱梁跨 6 格略挑出；预览稿需实机校色。
- **渲染**：`renders/a2_steel_pickling_front.png`、`_back.png`、`_top.png`。
- **校验**：`validate` OK（0 errs）；新增 3 件 `validate_special` 全部通过。

A2 层图：

```
y=0  STRESS:W dz:steel FE:N dz:steel FLUID_OUT:N dz:steel GAS:N
     dz:steel ×7
     FLUID_IN:W dz:steel ×5 HEAT:U
     dz:steel IN:S dz:steel K:S dz:steel OUT:S dz:steel
y=1  kj:steel dy kj:steel zf kj:steel bp kj:steel
     . . . . . . .
     . lq rk wr ag wr rk
     yb . . . . . .
y=2  spine* spine* spine* spine* spine* spine* stk_m*
     . . . . . . fh
     . ld . . . . .
     . . . . . . .
y=3  . . . . . . stk_t*
     . . . . . . .
     . . . . . . .
     . . . . . . .
```

### 3.3 A 组落位共同项（若拍板）

1. 将 `_tools/designs.py` 中专属件几何/贴图按项目规程（`unit-operations-art` / `unit-operations-blockbench`）落位到 `预览/新一系-20261227/_work/chemistry_pool/parts.py`，并更新 `machine.json` 层图与说明。
2. `工具/gen_v5_recipes.py` 为 6（A1）或 3（A2）个新件补配方（3×3 mechanical_crafting / compacting heated；须过配方 de-dup 与平衡审计；不得依赖化学池产物）。
3. 依次重生成：`工具/gen_v5_shapes.py`（V5Shapes.java）→ `工具/gen_v5_blocks_assets.py`（blockstates/models/textures/lang/loot + 清理旧 v5s 残留逻辑注意新增 id 前缀）→ `工具/gen_v5_recipes.py` → `工具/gen_v5_machine_specs.py` → `工具/gen_blueprint_machines.py`。
4. 更新 `v5_textures.py` / `UnitOperationsSelfTest.java` 中 v5s 数量/专属件清单/规格/蓝图断言（如果存在）；重生成后跑 `bash 工具/构建并自证.sh`。
5. 旧存档兼容（可选 `acceptedIds` 双 id）与蓝图覆盖说明同 §2.4。
6. 以上均待用户拍板 + 另行授权执行；本次未执行。

---

## 4. 对比与推荐

| 维度 | B1 全钢 | **B2 钢+olive（推荐）** | B3 钢+sage 新饰面 | A1 搪瓷反应釜线 | A2 重钢酸洗线 |
|---|---|---|---|---|---|
| 改动面 | 40 格换 2 个现有 id | 40 格换 3 个现有 id | + 新增 1 饰面/4 方块/4 配方 | + 新增 6 专属件/6 配方 | + 新增 3 专属件/3 配方 |
| 尺寸 / 9 端口 | 不变 | 不变 | 不变 | 不变 | 不变 |
| 非空气格 / 盒 | 57 / 109 | 57 / 109 | 57 / 109 | 50 / 135 | 52 / 157 |
| 蓝图 | 重生成 | 重生成 | 重生成 | 重生成 | 重生成 |
| 配方/科研锁 | 无新配方 | 无新配方 | 新配方待审计 | 新配方待审计 | 新配方待审计 |
| 剪影 | 不变（大钢盒） | 不变（绿灰搪瓷背墙+折板顶） | 不变（同 B2，更绿） | **全新**（釜+塔+走道） | **全新**（柱列+箱梁主管+烟囱） |
| 落地工作量 | 最小 | 最小 | 中 | 大 | 中 |
| 1970s 搪瓷/化学辨识 | 弱 | 中—强（同终端色系） | 强 | 最强 | 中（重工业钢板） |
| 与电解池区分 | 中 | 强（搪瓷 vs 石墨冷灰） | 强 | 最强 | 强 |

**推荐理由（选 B2）**：

1. 用户指出的是“基础方块是砖类”；系统里已有 `v5k_deck` / `v5k_deck_olive` / `v5k_foldroof_olive` 现成饰面，B2 只改 3 组映射，**零新方块、零新贴图、零新配方**，回滚最容易。
2. 不动坐标/端口/尺寸/玩法/研究树，不改 BE/GUI/配方统计，风险最低；落地链与 2026-12-28 换砖修订完全同构。
3. olive 配方来自铸石 + 绿染料 + 玄武岩纤维，**不依赖化学池产物、无科研锁**，避开 porcelain 自锁。
4. 观感上 70.2% 的砖红大面 → 钢灰槽钢地台 + 灰绿搪瓷背墙/折板顶，与 #8fa58c 鼠尾草绿终端同色系，与石墨冷灰电解池拉开；签名剪影（长条五格池列 + 背墙 + 折板顶）保留。
5. 若想要更浓的 1970s 搪瓷或精确终端色 → B3；若嫌剪影没变、要一眼是化工厂 → A1（重钢语言 → A2）。

**最少改动落地面（B2）**：`machine.json` → `gen_v5_machine_specs.py` → `gen_blueprint_machines.py` → 构建自测（经授权）；是否加 `acceptedIds` 兼容旧存档、是否同步刷新 `新一系` 旧预览由用户拍板。

---

## 5. 待拍板点

1. **方向**：B（保布局/端口，只换基础结构）还是 A（整机重做）？推荐先 B2。
2. **若 B**：B2（推荐）/ B1 全钢 / B3 新增 sage 饰面（最贴终端色，但多 4 方块/4 配方与生成链改动）。
3. **旧存档兼容**：是否为 40 个基础格在 `MachineSpec` 中保留旧 `v5k_deck_brick` / `v5k_foldroof_brick` 作为 accepted 备选（要小改 `gen_v5_machine_specs.py` 输出多 id）；否则旧 brick 池子需拆改重建。
4. **若 A**：A1（搪瓷反应釜+洗涤塔，新增 6 件）还是 A2（重钢酸洗线，新增 3 件）？是否接受非空气格 57→50/52 与新增方块 id/配方？
5. **是否允许新增方块 id / 新饰面**：B3/A 组会新增 v5k 变体或 v5s 专属件；需先过配方 de-dup 审计并更新 v5 数量断言/自测。
6. **落地后**：是否同步刷新 `预览/新一系-20261227` 的 chemistry_pool 旧稿（目前仍是 porcelain）；是否授权构建、部署、静音重启实机验收？

---

## 6. 自检记录（本次实际执行）

- 只读解码 `化学反应池蓝图.nbt`：size [7,4,4]、57 blocks、palette 35；`v5k_deck_brick` 33 + `v5k_foldroof_brick` 7 + 其余 15 条（共 57）。与 `MachineSpecsLibrary.java` 一致。
- 读取配方核对：砖/钢/olive 配方无化学池依赖；porcelain 需 boric_acid + gypsum（均 chemistry_pool 产出）；boric_acid 仅 `chem_pool_boric_acid` 产出；gypsum 4 条产线全为 chemistry_pool。
- 渲染校验（`_tools/render_final.py` → `_tools/render_stats.json`）：
  - current / b1_steel / b2_olive_mix / b3_sage_preview：`validate` 0 errs；57 实格、109 盒、几何分量 1。
  - a1_enamel_reactor：`validate` 0 errs；50 实格、135 盒、几何分量 1；新增 6 件 `validate_special` 0 errs。
  - a2_steel_pickling：`validate` 0 errs；52 实格、157 盒、几何分量 1；新增 3 件 `validate_special` 0 errs。
- 贴图：新增专属件与 sage deck/foldroof 贴图均为 16×16、3–7 色、0 孤立像素、max channel ≤238（`validate_special` / `audit_grid` 审计通过）；`kit.face("deck","brick","up",0)` 与 src `v5k_deck_brick_up.png` 逐像素一致（确认色板/底纹口径）。
- 预览产物：`index.html` 单文件离线（图片 base64 内嵌，无 http(s)/外链字体/外链脚本）；`contact_sheet.png`（1504×1450）、`textures_sheet.png`（1180×1390）、`renders/*.png`、`textures/*.png` 均由本目录脚本生成。
- 未执行：任何会写 `src/` 的生成器、构建、自测、部署、启动游戏/GUI、commit。

---

## 7. 未验证 / 已知限制

- 所有候选未实装、未进游戏、未跑 gradle/自测；实机外观、亮度、连纹、碰撞/选中盒、中控台交互、成型/停机表现均未验证。
- B 组的蓝图 palette 状态数、生成器读回结果未运行，待落地时以生成器输出为准（当前 57/35 为换材前实测）；A 组同理。
- B3 的 sage 色板与 A1/A2 专属件贴图为**本目录合成预览**（16×16、符合渲染审计），最终落位需按资产生成链重出并实机校色；B3 的 column/truss 套件未出图；A 组新件配方/造价/配方冲突尚未设计审计。
- **render.py 既有问题（不阻塞预览，未改源文件）**：
  1. `tok_kind` 要求 `facing="4"` 的专属件 token 必须带朝向后缀（如 `wr:N`），而当前 `machine.json` 用了不带后缀的 `wr/ag/fh`；本次只在内存里给这些 token 补 `:N`（生成器语义就是缺省 face=0 北）后再校验/渲染。
  2. `validate_special`（2026-12-29 23:58 更严版）对现有 `v5s_chem_agiv` 报「面 north 与 south 雷同；面 east 与 west 雷同」。这是既有问题，与本次新件无关；本次新增件均无此问题。
  3. `render.py` 渲染中控台默认用旧 `v4_console_*` 通用贴图；本次已在其内存里改为 src 真实 `console_term/chemistry_pool_terminal_clean_*`。
- 既有 `预览/新一系-20261227/_work/chemistry_pool/out/*.png` 与 `index.html` 仍是 porcelain 旧稿；按“不改既有预览”边界，本次未改，只在新目录重渲当前 brick 基线。
- 现有 `kit.py` 中 B 组的 olive 名称为“军绿”而非“鼠尾草绿”，与终端 #8fa58c 仅同族不完全同色；观感判断来自本预览 640×640 渲染图，不代表实机最终观感。

---

## 8. 本目录产出清单

| 文件 | 内容 |
|---|---|
| `index.html` | 单文件离线中文预览（方案 / 待拍板）；嵌图；含现状、A/B 对比、映射、影响、推荐、落地面、拍板点、未验证 |
| `contact_sheet.png` | 当前 vs 6 候选总览（3×2 卡片） |
| `textures_sheet.png` | 当前砖类、B1/B2/B3 饰面、A1/A2 专属件贴图样张（16×16 放大） |
| `renders/current_{front,back}.png` | 当前（brick 真值，真实终端 clean 贴图） |
| `renders/b1_steel_{front,back}.png` | B1 全钢 |
| `renders/b2_olive_mix_{front,back}.png` | B2 钢地台 + olive 背墙/顶（推荐） |
| `renders/b3_sage_preview_{front,back}.png` | B3 钢地台 + 新饰面 sage（预览） |
| `renders/a1_enamel_reactor_{front,back,top}.png` | A1 搪瓷反应釜 + 洗涤塔 + 钢走道 |
| `renders/a2_steel_pickling_{front,back,top}.png` | A2 敞篷重钢酸洗线 |
| `renders/_explore_b_sheet.png` / `_explore_b2_sheet.png` / `renders/exp*.png` / `probe_*.png` | 探索过程中的比选稿（辅助，不进入推荐结论） |
| `textures/*.png` | 各样张 16×16 单张 |
| `design.md` | 本文档（调查证据、规范、候选、推荐、落地面、待拍板、未验证） |
| `report.json` | 结构化候选/清单/映射/推荐/待拍板/未验证 |
| `_tools/*.py` + `_tools/render_stats.json` | 本预览可复现脚本与渲染统计（只写本目录；只读引用 `新一系/_shared` 与 `工具` 模块） |

# 工具/blockbench —— Blockbench 独立模型：校验、导出暂存与落位

> 先读技能 `.dsh/skills/unit-operations-blockbench/SKILL.md`（规则与分工）。旧 `工具/bbmodel/` 现状见 `../bbmodel/README.md`。
> 本目录的脚本**只读**：不写源文件、不改 `src/`、没有 `--fix`、不启动游戏/不构建。

## 本机环境（2026-12-30 只读核对，未启动 GUI）
- `E:\Blockbench\Blockbench.exe`：FileVersion **5.2.1**；`resources/app.asar` 的 package 也是 `Blockbench 5.2.1`。
- 5.2.1 内置 **Java Block/Item** 模型格式，导出动作名为 **Export Block/Item Model**（源码里是 `action.export_blockmodel`，导出的是 MC Java 方块/物品模型 JSON）；贴图相关动作有 **Create Texture / Import Texture / Save Textures**；绘制模式叫 **Paint**，工具含画笔/填充/取色/橡皮等。
- 5.2.1 的 Java Block/Item Version 档位：Latest、`1.21.11 - 26.2`、`1.21.6 - 1.21.10`、`1.9 - 1.21.5`。本项目 MC **1.21.1** ⇒ 在新建项目/项目设置对应入口选 **`1.9 - 1.21.5`**，不要用 Latest。
- 当前用户插件目录 `%APPDATA%\Blockbench\plugins` 为空；本流程只用内置 Java Block/Item 格式与内置绘制/导出，不依赖也没有安装任何插件。**不要**为此任务装插件或改 `E:\Blockbench`、AppData。
- 需要实际操作 Blockbench 窗口/菜单时，遵循 DSH `computer-use` 技能规范；只改文档/JSON/PNG 时直接做即可。
- 与现役模型对得上：2026-12-30 结构扫描工程 `src/main/resources/assets/unit_operations/models/` 共 **7,511 个 JSON**（6,654 个含 `elements`、7,438 个含 `parent`；0 error / 0 warning），正是 MC 的 `elements/from/to/faces/textures` 口径（如 `gas_pipe/` 的父模型链、`casing.json` 的 `credit: Made with Blockbench` + 直出子模型）；Blockbench 的 Java Block/Item 导出可直接接这条通道。NeoForge `loader`/复合模型是额外的包装层，不是导出直出物。

## 目录与三层（所有路径相对工程根）
| 层 | 位置 | 所有者 / 规则 |
|---|---|---|
| 设计源（真值，入 Git） | `工具/bbmodel/source/<id>/<id>.bbmodel` + 同目录（或 `textures/` 下）最终贴图 `uob_*.png` | 手工建模者；`source/` 首次建模时创建。旧 `工具/bbmodel/<chemistry|...>/` 不放进新源。 |
| 中间导出（派生） | `工具/blockbench/out/<id>/<id>.json` + 平铺 PNG（如 `out/uob_x/uob_x_atlas.png`） | 从源重新导出；**用户确认设计后才导出**。可随源入库供审查，也可重导，但不得当生效源或手改。 |
| 生效资源（游戏读） | `src/main/resources/assets/unit_operations/models/block/<model>.json`、`textures/block/<tex>.png`、`blockstates/<block_id>.json`、`models/item/<item_id>.json`（物品贴图 `textures/item/<tex>.png`） | 从已确认的导出一字不差复制；blockstate/item 等胶水 JSON 可手写但要在交接说明。生成器托管路径**禁止**覆盖。 |

`预览/<主题>-YYYYMMDD/`（离线 `index.html` + 贴图样张等）是**重要设计资产**，不是临时垃圾：保留旧稿，不覆盖、不删。`预览/` 为主仓白名单 + 完整本地归档仓双轨保护（见 `预览/INDEX.md` 与 `memory/DSH_HANDOFF.md`）；不自动打开浏览器/预览页，只把路径交给用户。

## 命名与所有权
- **新独立资产统一 `uob_` 前缀**：`uob_<subject>` 或分件 `uob_<subject>_<part>`，只含小写字母/数字/下划线。
  - 方块 id = blockstate 文件名 = 物品模型文件名 = 主模型名：`uob_<subject>`。
  - 一个方块多个状态/部件时：blockstate/item 仍用 `<base>=uob_<subject>`；各模型文件用 `uob_<subject>_<part>`（仍是 `uob_` 开头）。
  - 贴图：`uob_<subject>[_<part>][_atlas].png`，同一模型的图集建议用一张 PNG。
  - 纯物品：`models/item/uob_<subject>.json` + `textures/item/uob_<subject>.png`，不需要 blockstate。
- **生成器资产继续走 `unit-operations-art`**（改真值源/生成器再重跑；不手改生效文件）：`v5s_*`、`v5k_*`、`machine_console*`、`console_term*`、GUI 资源、光刻机/气体/机床等所有被 `gen_*.py` 写入或清理的文件，以及 `工具/.gen_*manifest.json` 列出的路径。Blockbench 导出不得覆盖它们；若现有生成器资产要换视觉，应改对应生成器/真值源（并重跑贴图生成器），而不是在 `工具/bbmodel/source/` 另起双真值。
- 旧 `工具/bbmodel/` 各子目录是旧生成产物/历史快照（详见 `../bbmodel/README.md`）：只读，不移动、不改写。`lithography/` 的旧 bbmodel 名字仍与现行 12 个部件模型同名，但生效件是 `gen_lithography.py` 产物，**禁止**拿旧 bbmodel 覆盖。

## 流程（先预览、后确认、再导出落地）
### 0. 侦察
```powershell
python 工具/blockbench/check_bbmodel.py --check-target uob_example
```
返回 `FAIL`（如未用 `uob_` 前缀、命中生成器 manifest 保护区）就换名或回到生成链；不要硬做。

### 1. 设计源 + 贴图
- 在 Blockbench 新建 **Java Block/Item** 项目，版本档选 `1.9 - 1.21.5`；保存到 `工具/bbmodel/source/<id>/<id>.bbmodel`。
- 贴图可新建（**Create Texture**）或导入已有 PNG（**Import Texture**）。在贴图属性里设 **Folder=`block`**（物品用 `item`）、**Namespace=`unit_operations`**；这样 5.2.1 的 Java 导出才会写 `unit_operations:block/<贴图名>`（导出器按 `namespace + ":" + folder + "/" + 去扩展名 name` 生成引用）。Folder 为空 / Namespace 默认 `minecraft` 是常见导出错，本校验器会拦。
- 贴图必须在源目录留**外置 PNG**（与 `.bbmodel` 同级或 `textures/` 下），不能只靠 `.bbmodel` 内嵌。`.bbmodel` 内嵌 PNG 合法，但校验器对 `source/` 新源会要求外置 PNG 存在。
- 保存源后执行：
```powershell
python 工具/blockbench/check_bbmodel.py 工具/bbmodel/source/uob_example/uob_example.bbmodel
```

### 2. 贴图绘制与风格
- **Blockbench 内**：切到 **Paint** 模式，用画笔/填充/取色/橡皮等直接画；UV 面板在源里按工程 `resolution` 显示（导出时 Blockbench 自动乘 `16 / resolution` 换算到 MC 的 0..16）。建议把 `resolution` 设成与贴图实际尺寸一致（如 16、32、64），便于像素级绘制；旧 `machines/` 那批用 resolution=16 但贴图更大的做法是历史口径，不要无脑照抄。
- **外部编辑 PNG**：改源目录里的 PNG 后在当前版本对应的重新载入/导入入口核对 UV，再保存 `.bbmodel`；不要把导出副本当编辑对象。
- **尺寸/图集**：v5 基础面 16×16；复杂方块可用 16/32/64 px（图集可更大）的 2 的幂尺寸，优先一张图集。Blockbench 的 UV 是 0..resolution；最终 Java JSON 的 `faces.*.uv` 恒 **0..16**，与贴图像素尺寸无关。
- **透明通道**：实体机器面用不透明（alpha=255）。只有确有镂空/半透明设计时才用 alpha，并在模型/方块侧配好 NeoForge `render_type`（如 `minecraft:cutout` / `minecraft:translucent`；现有件用过 `minecraft:translucent`、`minecraft:solid`）。Blockbench 导出默认不会帮你加 `render_type`，需在胶水步骤显式补并验证渲染层。
- **风格**（细则以 `unit-operations-art` 为准）：底线 Create + 1970s 搪瓷——烧橙/焦橙（低饱和偏棕），**不是**荧光亮橙；邻接 v5/既有家族时跟邻居同族；v5 用有序周期纹（4/8/16）与跨块无缝连纹，常见 4–6 档色阶、每面 ≤7 色、亮部逐通道 ≤238、无 1px 孤立噪点、无无故白线/高光、无掉漆锈点。`console_term` 的 m01–m15 做旧是有意保留的**例外**，不要复制到新件。
- **贴图试作例外**：用户明确“只要图片/贴图试作”时，只交 PNG 样张，不强行做 HTML、`.bbmodel` 或落位。

### 3. 先出 HTML 预览，停下等确认
- 2026-12-30 用户规则：复杂成果（带方块贴图、线路图、模型等）**先做离线可看的 HTML 预览**，放进 `预览/<主题>-YYYYMMDD/`（如 `index.html` + 多视角渲染/截图 + 贴图样张 + 模型/贴图源路径 + 待确认点），页面标明“**方案/待拍板**”还是“已定稿”；不得把预览说成已实机。
- 把预览路径和待拍板点交给用户，**停下等用户明确确认**（或要求修改）。确认前：不改 `src/`、不构建/部署、不导出落位；预览和旧稿保留不覆盖。
- 只做贴图试作时只交 PNG；不要自动打开浏览器/预览页。

### 4. 用户确认后才导出
- Blockbench 导出动作：**Export Block/Item Model**（5.2.1 的英文动作名；从当前版本对应导出入口执行）。文件名/模型名用 `<id>.json`，放到 `工具/blockbench/out/<id>/<id>.json`；把最终 PNG 另存/复制为 `工具/blockbench/out/<id>/<贴图名>.png`（平铺，与 JSON 同级；`textures/` 子目录也可被校验器识别，但推荐平铺）。
- 运行只读校验（可对目录递归）：
```powershell
python 工具/blockbench/check_bbmodel.py 工具/blockbench/out/uob_example
```
- 导出器已知行为（5.2.1 源码口径）：跳过禁用/无贴图的面及导不出的元素；`uv` 自动按 `16 / resolution` 换算；贴图引用来自 Namespace/Folder/Name；元素 `from/to` 可超出 [-16,32] 而仍被写出（Blockbench 会弹 `model_clipping` 提示；游戏反序列化会拒绝整个模型），所以必须靠校验器和拆件拦住。多格整台拼合 `.bbmodel` 只作参考，**不能**当单方块导出。

### 5. 落位到 src（用户确认后）
以方块 `uob_example`、图集 `uob_example_atlas.png` 为例：
```
src/main/resources/assets/unit_operations/models/block/uob_example.json        <- out/uob_example/uob_example.json
src/main/resources/assets/unit_operations/textures/block/uob_example_atlas.png <- out/uob_example/uob_example_atlas.png
src/main/resources/assets/unit_operations/blockstates/uob_example.json        <- 手写胶水（按 Java 方块属性）
src/main/resources/assets/unit_operations/models/item/uob_example.json        <- 手写胶水（方块物品可 parent 方块模型）
```
最少胶水示例（按实际情况改；物品 id/文件名须与注册 id 一致）：
```json
{"variants": {"": {"model": "unit_operations:block/uob_example"}}}
```
```json
{"parent": "unit_operations:block/uob_example"}
```
纯物品的生成型模型示例：
```json
{"parent": "item/generated", "textures": {"layer0": "unit_operations:item/uob_example"}}
```
- blockstate 的 variants 必须覆盖 Java 方块实际可能状态；**`""` 通配键不能与显式键混用**（会 `Overlapping definition`，`check_blockstates.py` 会拦）。facing 等多状态按项目惯例写 `y` 旋转/multipart，并在 Java 侧保持属性一致。
- 若成品含动态件（转轴、流体、发光切换、动画），Blockbench 的静态 JSON 只承担静止几何；另实现 BlockEntity/BlockEntityRenderer（BER）或 NeoForge `loader` 复合模型等。`loader: neoforge:composite` 之类模型**不是** Blockbench `Export Block/Item Model` 直出，需手写/由生成器写；子模型仍可由 Blockbench 导出。
- 多格大型设备的拆件口径：一个格位/一个 blockstate 部件对应一个（或一组）`uob_<subject>_<part>` 模型，几何用该格局部坐标（通常不超过一格 16³），由 blockstate variant/multipart 或方块实体摆到各方块格；可对照现有 v5 部件 spec/机器布局的拆件方式，但不要为此重构旧链。整台拼合的 bbmodel（超 16³ 坐标、或元素未挂 outliner）只用于拼装示意，导不出可用单方块。
- 落位属于改 `src/`：只在用户确认后做；不要顺手重构、改无关文件或覆盖生成器资产。

### 6. 落位后的检查与交接
- 工程门禁（按 `unit-operations-art` 确认范围/是否过期后再跑）：`python 工具/check_model_uv.py`、`python 工具/check_model_faces.py`、`python 工具/check_model_solid.py --all`、`python 工具/check_blockstates.py`、`python 工具/check_lang_keys.py`；需要时再加 `check_src_jar_sync.py` 等。校验器只读且只覆盖模型 JSON/bbmodel 结构，不替代这些门禁、构建/自测或实机验证。
- 注册/落地清单（Blockbench 不产生、必须另行确认）：Java 方块/物品注册且 id 与资源名一致、方块属性与 blockstate 一致、物品模型（方块物品可用模型 parent）、中英 lang 键、战利品表、配方、创造栏、碰撞/选择框与视觉一致、贴图/模型被正确引用、动态件 BE/BER、透明件的 `render_type`。未实装/未实机就如实写“未实装/未验证”，不要写“已可用”。
- 交接时说明：源/导出/生效路径、哪些 JSON 是手写胶水、哪些文件仍是生成器管理、跑了哪些检查（及结果）。

## 校验器：`check_bbmodel.py`

Python 3 标准库（无需 Pillow/numpy），只读，默认工程根按脚本位置推断（`--root` 可改）。

```powershell
python 工具/blockbench/check_bbmodel.py --help
python 工具/blockbench/check_bbmodel.py --check-target uob_example
python 工具/blockbench/check_bbmodel.py 工具/bbmodel/source/uob_example/uob_example.bbmodel
python 工具/blockbench/check_bbmodel.py 工具/blockbench/out/uob_example
python 工具/blockbench/check_bbmodel.py --strict-bb 工具/bbmodel/gas_tank_v2/gas_tank_t4.bbmodel
python 工具/blockbench/check_bbmodel.py --structure-only 工具/bbmodel/chemistry/chemistry_pool.bbmodel
python 工具/blockbench/check_bbmodel.py --structure-only --quiet src/main/resources/assets/unit_operations/models
```

退出码：`0` = 无 error（可有 warning）；`1` = 有 error；`2` = 用法/路径错误。

### 对 `.bbmodel` 检查什么
- JSON 可解析、`meta.model_format == java_block`、`resolution` 为正数；format_version 高于本机 5.2.1 的 `5.0` 给 warning。
- 每个导出元素：`from/to` 三个有限数字、`from <= to`；坐标在 [-16,32] 外（`--strict-bb` 或新 `source/` 源为 error，旧历史目录默认 warning）；单轴旋转仅 `x/y/z` 且角度 `-45/-22.5/0/22.5/45`；面键合法、启用面 UV 为 4 个数字且落在 `[0,resolution]`、贴图索引有效；零可用面（空 faces/全禁用/无贴图）在 `--strict-bb` 或新源为 error，旧目录默认 warning。
- `outliner` 缺失是 error；只导出 `outliner` 里的元素——不在 outliner 的元素（新源/`--strict-bb` 为 error，旧目录 warning）会静默丢失。
- 贴图数组：内嵌 `data:image/png;base64` 必须解出合法 PNG；未内嵌时按 `path/name` 找外部 PNG。
- 新源额外（默认模式）：必须在 `工具/bbmodel/source/<id>/<id>.bbmodel`；id 必须 `uob_[a-z0-9_]+`；贴图名必须 `uob_*.png`、Namespace=`unit_operations`、Folder=`block|item`；源目录必须有对应外置 PNG；命中生成器保留前缀/manifest 即 error。
- 旧 `工具/bbmodel/<历史目录>/` 只给 `W_LEGACY_BB_DIR` 等 warning；若同名生效资产存在再提示（防拿旧 bbmodel 覆盖现行生成资产）。不属于项目路径的外部文件只做结构检查。

### 对导出/生效 `.json` 检查什么
- JSON 可解析、顶层对象；所有权（默认模式）：文件名 stem 必须 `uob_...`，否则 error（旧资产审计用 `--structure-only` 跳过所有权检查）；命中保留前缀或 `.gen_*manifest.json` 列出的目标路径报 error。
- `textures` 变量：值须为带命名空间的字符串（`unit_operations:block/<name>`；缺命名空间会按 `minecraft:` 解析，直接 error）；`#变量` 链须可解析；`unit_operations` 贴图须存在于 `src/.../textures/<path>.png` 或 out 的同级 `<name>.png`（或 `textures/` 子目录）；PNG 头须有效。外部命名空间（minecraft/create 等）跳过存在性检查。
- 父模型链：按工程 `src/.../models` 读取 `unit_operations:` 父模型并合并 `textures`；外部父模型（如 `block/block`）不读；父模型缺失/成环给 warning。`block/block` 视为不提供贴图变量；其它读不到的外部父模型下，缺失的 `#变量` 只给 warning，否则 error。
- `elements`（若有）：`from/to` 三个数字、`from <= to`、范围 [-16,32]、元素旋转单轴+允许角度；`faces` 必为 6 个方向键的非空子集（0 面 error，>6 或非法键 error）；每面 `uv`（Blockbench 会写）4 个数字且在 [0,16]；`rotation` ∈ {0,90,180,270}；`cullface` 合法；`tintindex` 为整数；`texture` 为字符串并解析到有效贴图。
- 只有 `textures`（如 `particle` 模型）或 `loader`/纯 `parent` 的模型跳过 elements 检查并给 note；`loader` 模型会注明“非 Blockbench 直出通道”。
- 默认模式下引用既有非 `uob_` 贴图给 warning（只读复用；不要改它），引用 manifest 里的生成器贴图再给 warning；新导出 PNG 名字非 `uob_` 开头为 error。

### 不能/不会做什么
- 不渲染、不检查贴图好不好看/是否糊边/是否接缝/UV 重叠；不检查 Java 注册、blockstate 逻辑、碰撞/选择框、lang、配方、loot、BER；不构建/自测/部署/启动游戏；不自动修复、不写任何文件。最终仍以 `unit-operations-art` 的工程检查、`unit-operations-build` 的构建自测、用户确认与实机验证为准。

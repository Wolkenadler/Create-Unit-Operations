# 第 2 批 B 组变更记录 · 非金属三矿倍矿链 10× 修复（O-01）

日期：2026-12-28
范围：非金属三矿（萤石 fluorite / 硼砂 borax / 磷灰石 apatite）补独立粗矿中间物，链改为
「矿方块 → 粉碎 2.5 粗矿 → 精制 1:1 → 研磨 ×4 成品粉 = 10.0× / 矿方块」，无 1→4 增殖环。
约束：**未改 `UnitOperationsSelfTest.java`、未跑 gradle、未 commit、未动 `logs/`、未跑其它 `gen_*.py`**。

---

## 1. 改动文件清单

### Java（仅两处）

| 文件 | 改动 |
|---|---|
| `src/main/java/com/rog/unit_operations/bootstrap/ModOres.java` | `PRODUCT_IDS` 追加 `crushed_fluorite` / `crushed_borax` / `crushed_apatite`（29 → 32 件）；类 javadoc、`ITEMS` 注释、`PRODUCT_IDS` 注释、`PRODUCT_ITEMS` 注释的 29 全部改为 32。`ORE_IDS` 与其它注册未动。 |
| `src/main/java/com/rog/unit_operations/block/SortingBalance.java` | `FIRST_STAGE_PRODUCTS` 中 `fluorite_dust` / `borax_dust` / `phosphate_rock` 改为 `crushed_fluorite` / `crushed_borax` / `crushed_apatite`；重写「没有 crushed_ 形态，不要硬造」注释为新口径（12 矿全部 `crushed_*` 粗矿中间物，精制 1:1 不增殖、无环）；更新类 javadoc 与 `firstStageProduct()` 返回说明。`firstStageProduct()` 逻辑本身不变（按表返回），无其它映射表引用旧值。 |

`src/main/java` 内除 `UnitOperationsSelfTest.java` 外，`FIRST_STAGE_PRODUCTS` / `firstStageProduct` 只在 `SortingBalance.java` 自身出现，无其它硬编码旧 dust 的调用点。

### 配方（`src/main/resources/data/unit_operations/recipe/`，9 个文件）

| 文件 | 改前 | 改后 |
|---|---|---|
| `ore_fluorite_crush.json` | 两处 `unit_operations:fluorite_dust`（count 2 + chance 0.5） | 两处 `unit_operations:crushed_fluorite`（count 2 + chance 0.5）；`minecraft:calcite` 25% 保留；time 230 |
| `ore_borax_crush.json` | 两处 `unit_operations:borax_dust` | 两处 `unit_operations:crushed_borax`（count 2 + chance 0.5）；time 230 |
| `ore_apatite_crush.json` | 两处 `unit_operations:phosphate_rock` | 两处 `unit_operations:crushed_apatite`（count 2 + chance 0.5）；`fluorite_dust` 15% 副产保留；time 230 |
| `refine_fluorite.json` | ingredients[0] = `unit_operations:fluorite` | `unit_operations:crushed_fluorite`；水 500、方解石、输出 `refined_fluorite` 不变 |
| `refine_borax.json` | ingredients[0] = `unit_operations:borax` | `unit_operations:crushed_borax` |
| `refine_apatite.json` | ingredients[0] = `unit_operations:apatite` | `unit_operations:crushed_apatite` |
| `low_grade_fluorite_wash.json` | results `unit_operations:fluorite_dust` | `unit_operations:crushed_fluorite`（count 1 不变） |
| `low_grade_borax_wash.json` | results `unit_operations:borax_dust` | `unit_operations:crushed_borax` |
| `low_grade_apatite_wash.json` | results `unit_operations:phosphate_rock` | `unit_operations:crushed_apatite` |

**未动**：`refined_smelt_fluorite.json` / `refined_smelt_borax.json` / `refined_smelt_apatite.json`（保持 `create:milling`，refined_* ×1 → 成品粉/磷矿石 ×4，time 200）。

### 资产 / 语言（新增 9 个文件 + 改 2 个）

| 文件 | 内容 |
|---|---|
| `src/main/resources/assets/unit_operations/models/item/crushed_fluorite.json` | 照 `crushed_cassiterite.json`：`parent: minecraft:item/generated`，`layer0: unit_operations:item/crushed_fluorite` |
| `.../models/item/crushed_borax.json` | 同上，layer0 = `unit_operations:item/crushed_borax` |
| `.../models/item/crushed_apatite.json` | 同上，layer0 = `unit_operations:item/crushed_apatite` |
| `.../textures/item/crushed_fluorite.png` | 新 16×16 RGBA，紫/青晶粒 5 色板，66 不透明像素 |
| `.../textures/item/crushed_borax.png` | 新 16×16 RGBA，白/浅蓝灰 5 色板，54 不透明像素 |
| `.../textures/item/crushed_apatite.png` | 新 16×16 RGBA，绿/青 5 色板，56 不透明像素 |
| `.../lang/zh_cn.json` | +3 键：`crushed_fluorite` = 萤石粗矿、`crushed_borax` = 硼砂粗矿、`crushed_apatite` = 磷灰石粗矿 |
| `.../lang/en_us.json` | +3 键：Crushed Fluorite / Crushed Borax / Crushed Apatite |

### 生成脚本（新增）

| 文件 | 说明 |
|---|---|
| `工具/audit_recipes_20261227/gen_crushed_items.py` | 纯标准库（struct + zlib）写 16×16 RGBA PNG；**只写**上述 3 张新贴图，不触碰任何既有贴图。像素布局对齐既有 `crushed_*.png`（两三块碎矿、5 色明暗阶梯、硬边透明底）；色板参考 `fluorite_dust.png` / `refined_fluorite.png`（紫/青）、`borax_dust.png` / `refined_borax.png`（白/浅蓝灰）、`phosphate_rock.png` / `refined_apatite.png`（绿/青）。 |

---

## 2. 新物品三件

| 物品 id | 中文名 | 英文名 | 模型 / 贴图 | 定位 |
|---|---|---|---|---|
| `unit_operations:crushed_fluorite` | 萤石粗矿 | Crushed Fluorite | 有 / 有 | 萤石粉碎与 low-grade 洗涤产物、精制输入 |
| `unit_operations:crushed_borax` | 硼砂粗矿 | Crushed Borax | 有 / 有 | 硼砂粉碎与 low-grade 洗涤产物、精制输入 |
| `unit_operations:crushed_apatite` | 磷灰石粗矿 | Crushed Apatite | 有 / 有 | 磷灰石粉碎与 low-grade 洗涤产物、精制输入 |

注册：`ModOres.PRODUCT_IDS` 追加在各自现有产物旁（`crushed_fluorite` 在 `fluorite_dust` 前、`crushed_borax` 在 `borax_dust` 前、`crushed_apatite` 在 `phosphate_rock` 前），由既有 `PRODUCT_ITEMS` 循环注册，随 `ModOres.register(bus)` 挂载；既有 29 个 id 顺序/拼写未动。

---

## 3. 收率核算与无环验证

- **主线**：矿方块 ×1 → `create:crushing` = 2（必出）+ 0.5 概率 ×1 = **2.5 粗矿** → `create:mixing`（heated，水 500 + 方解石，1:1）= **1 refined** → `create:milling` = **4 成品粉**
  ⇒ 2.5 × 1 × 4 = **10.0 成品粉 / 矿方块**（萤石 → `fluorite_dust`、硼砂 → `borax_dust`、磷灰石 → `phosphate_rock`）
- **低品位线**：1 `low_grade_*` + 水洗涤 = **1 粗矿** → 精制 1:1 → 研磨 ×4 = **4 成品粉 / low-grade**（再往前 1 grass 变种成本仍 ~100 石屑，未动）。
- **无环**：粗矿（`crushed_*`）与成品粉（`*_dust` / `phosphate_rock`）是不同物品；粗矿唯一产出者是 `ore_*_crush`（吃矿方块标签）与 `low_grade_*_wash`（吃 low-grade），唯一消费者是 `refine_*`；`refine_*` 是多输入（粗矿 + 水 + 方解石）配方不构成单输入乘数边，`refined_smelt_*` 只吃 `refined_*` 出 ×4 成品粉，成品粉不再回粗矿。`audit.py` 报告「代表增益环 []」。
- `ore_apatite_crush` 的 15% `fluorite_dust` 与 `ore_fluorite_crush` 的 25% `minecraft:calcite` 为既有概率副产，保留未动。

---

## 4. 自检结果（只读）

1. 全部配方 JSON 解析：**591 / 591** 成功、0 解析错误。
   > ⚠ 运行时工作区配方数为 **591**（整改前批次记录为 592）：工作区正被其它会话/子 agent 并发整改（`recipe/` 下存在并发删除/新增，如 `gas_air_liquefy.json` / `ndfeb_press_green.json` 为 `D`、大量 `craft_v5*` / `gas_*` 为 `??`），非本组改动所致；本组只改了上表 9 个既有文件，未删除/新增配方。
2. 新物品资产：
   - `models/item/crushed_{fluorite,borax,apatite}.json` 均存在；
   - `textures/item/crushed_{fluorite,borax,apatite}.png` 均存在，PNG 签名合法，IHDR = 16×16、bit depth 8、color type 6（RGBA），解压后行字节数 16×(1+64)=1040 正确；alpha ∈ {0,255}，颜色数 5 / 不透明像素 66、54、56（非全透明、非全同色）。
3. `PYTHONIOENCODING=utf-8 python 工具/audit_recipes_20261227/audit.py`：
   - 配方总数 591，类型 19，链 11；研究树节点 36，门禁 206
   - 未知物品 **0**、未知流体 0、未知气体 0、未知标签 0、未知机器 0、未知工位 0
   - 数值越界 **0**、comp 异常 **0**、语言缺失 **0**、未入研究树自有类型配方 **0**、门禁指向不存在配方 **0**、未解析 **0**
   - 重复组 13；代表增益环 **[]**；单步增益边 49（含 `u:apatite → u:crushed_apatite 2.0` / `u:borax → u:crushed_borax 2.0` 这类 2 件保底边，因 0.5 概率额外项不进确定性边，属预期；无环）。
4. 模型 JSON 磁盘总数：**4207**（原 4204 + 本组新增 3）。
5. 语言键：zh / en 各新增 3 键均能被 JSON 解析并取到预期文案。
6. 三矿全部产出者/消费者核对（全 recipe grep）：
   - `crushed_fluorite`：产 `ore_fluorite_crush`、`low_grade_fluorite_wash`；耗 `refine_fluorite`
   - `crushed_borax`：产 `ore_borax_crush`、`low_grade_borax_wash`；耗 `refine_borax`
   - `crushed_apatite`：产 `ore_apatite_crush`、`low_grade_apatite_wash`；耗 `refine_apatite`
   - 其它仍产出 `fluorite_dust` / `borax_dust` / `phosphate_rock` 的配方均为**成品粉副产**，不依赖 `ore_*_crush` / `low_grade_*_wash`，**无需改动**：
     - `filter_cake_recover.json`（`phosphate_rock` 25%）、`chem_pool_filter_cake_recover.json`（`phosphate_rock` 25%）
     - `re_bastnasite_acid.json`（`fluorite_dust` 25%）、`re_monazite_caustic.json`（`phosphate_rock` 25%）
   - 消费成品粉的下游配方（`alloy_borosilicate_glass`、`chem_boric_acid`、`chem_hydrofluoric_acid`、`chem_phosphoric_acid`、`chem_pool_boric_acid`、`ndfeb_alloy`、`pcl3_synthesis`、`ore_fluorite_glass` 等）输入仍是成品粉，不受影响。

---

## 5. 受影响的自测引用清单（只读记录，未修改 `UnitOperationsSelfTest.java`）

> 静态文本核对结论，未运行 Java 自测。“预计红/绿”指断言与整改后工作区文本/文件是否匹配。

### `src/main/java/com/rog/unit_operations/dev/UnitOperationsSelfTest.java`

| 主题 | 行号 | 断言摘要 | 整改后影响 |
|---|---|---|---|
| 注释：O1 第二阶段 29 件 | 567、7030、11985、11989、11992–11993 | 注释描述 29 件产物 / 29 模型 / 29 lang | 仅注释过时 |
| 第 108 组 PRODUCT_IDS 声明 | 12011–12022、12037–12040 | 旧 29 个产品 id 均在 `PRODUCT_IDS`（含 `fluorite_dust`/`borax_dust`/`phosphate_rock`） | 仍存在 → 预计绿 |
| 第 108 组 PRODUCT_IDS 计数 | 12041–12048 | `"PRODUCT_IDS 恰好 29 个 id" quoted == 29` | 现 32 个 → 预计红 |
| 第 108 组模型/lang 计数 | 12055–12097 | 循环旧 29 个产品：模型在、item/generated + 图标、zh/en 键；计数 == 29 | 旧 29 件均保留、模型/lang 都在 → 预计绿（未覆盖新增 3 件） |
| 第 108 组 12 粉碎主产物 | 12115–12118、12150–12157 | `crushMain` 对 fluorite 期望 `unit_operations:fluorite_dust`（occ 2 / count 2）、borax 期望 `borax_dust`、apatite 期望 `phosphate_rock` | 现为 `crushed_fluorite`/`crushed_borax`/`crushed_apatite` → 3 条预计红 |
| 第 108 组粉碎副产 | 12128–12138、12158–12163 | fluorite 副产 `minecraft:calcite` 0.25；borax 副产 `unit_operations:borax_dust` 0.5；apatite 副产 `unit_operations:fluorite_dust` 0.15 | fluorite / apatite 仍匹配 → 绿；**borax 副产已改 `crushed_borax` → 1 条红** |
| 第 108 组非金属 50% 额外 | 12170–12174 | i==2/5 断言文件含 `"id":"<crushMain[i]>"` 且含 `"chance":0.5`（`crushMain[2]=fluorite_dust`、`[5]=phosphate_rock`） | 旧成品粉 id 已不在 crush 配方中 → 2 条预计红 |
| 第 108 组萤石链 | 12477–12485 | `ore_fluorite_crush.json` 含 `"id":"unit_operations:fluorite_dust"` | 现只含 `crushed_fluorite` + calcite → 预计红 |
| 第 108 组标签 | 12402–12413 | `c:dusts/fluorite` 含 `fluorite_dust`、`c:gems/borax` 含 `borax_dust` | 标签/成品物品未动 → 绿 |
| 第 111 / 112 组模型总数 | 13158–13159、13622–13623 | `countJsonRecursive(models) == 4204` | 现磁盘 4207 → 预计红 |
| 第 111 组注释/清单 | 310–313、12030–12031 等无关；第 110 组 `ModAdvancedMaterials.PRODUCT_IDS == 10` | 不涉及 ModOres | 绿 |
| 第 113 组 `refineFrom` | 14194–14209 | `refineFrom[2]="unit_operations:fluorite"`、`[4]="unit_operations:borax"`、`[5]="unit_operations:apatite"`；注释 14195–14196 仍说「改成对应原矿」 | 现输入为 `crushed_*` → 对应 3 条 `refine_* 输入 ...`（14349–14355）预计红；注释过时 |
| 第 113 组模型总数 | 14319–14326 | 注释 492/508/525 等；`模型 JSON 总数 == 4204`；blockstate == 309 | 模型现 4207 → 预计红（blockstate 未动 → 绿） |
| 第 113 组配方输出 id | 14406–14418 | `compactOut` 含 `fluorite_dust`/`borax_dust`/`phosphate_rock`，均在 `ModOres` 中 | 仍保留在 `PRODUCT_IDS` → 绿 |
| 第 113 组 refined_smelt | 14381–14400 | 非金属 3 条 milling 无 heat time 200；输出成品粉 ×4 | 未改动 → 绿 |
| 第 114 组悬空 id | 15297–15304 | `ModOres` 含 `phosphate_rock`、`fluorite_dust` | 仍在 → 绿 |
| 第 115 组 FIRST_STAGE_PRODUCTS 长度 | 24630–24631 | `FIRST_STAGE_PRODUCTS.length == ORES.length`（12） | 仍 12 → 绿 |
| 第 115 组金属 crushed_* | 24653–24656 | cassiterite/pyrite/molybdenite → crushed_* | 未变 → 绿 |
| 第 115 组非金属第一段产物 | 24657–24660 | 断言 `firstStageProduct("fluorite")=="fluorite_dust"`、`"borax"=="borax_dust"`、`"apatite"=="phosphate_rock"`（标题「不硬造 crushed_」） | 现返回 `crushed_fluorite`/`crushed_borax`/`crushed_apatite` → 预计红；标题口径过时 |
| 第 115 组 low-grade 洗涤 | 24731–24743 | 每条 `low_grade_<矿>_wash.json` 输出 `SortingBalance.firstStageProduct(ore)`（动态）+ 不含 `refined_` | JSON 已同步为 `crushed_*`、与纯类一致 → 绿 |
| 第 115 组 low-grade 资产/lang | 24769–24770、24894–24895 | low_grade_* 物品/贴图/lang 清单 | 未动 → 绿 |
| 第 117 组非金属粉碎 | 25238–25252 | 非金属 3 条 `ore_*_crush`：time 230 + 含 `"chance":0.5` | 结构未变 → 绿 |
| 第 118 / 119 / 121 / 139 组模型总数 | 25406–25407、25691–25692、26139–26140、31704–31705 | `模型 JSON 总数 == 4204` | 现 4207 → 各预计红 |
| 第 117/118/121 配方副产/消费 | 15004、15014、15225、25579、26068、30067、30104、12683、12695、12706 | `re_*`、`alloy_*`、`pcl3_synthesis`、`filter_cake_recover`、`chem_boric_acid`、`chem_hydrofluoric_acid`、`chem_phosphoric_acid` 等成品粉输入/副产 | 这些配方未改 → 均绿 |
| 模型总数（其它组） | 7096–7097 | 主计数 `modelCount == 4204` | 现 4207 → 预计红 |

**`crushed_fluorite` / `crushed_borax` / `crushed_apatite`**：自测中目前**无**按新 id 的断言（新增物品，待验证 agent 补）；旧断言集中在上述行。

### 自测 / 工具外的只读引用（按口径不改）

- 预览生成器/文档仍写旧口径（未动）：`工具/gen_natural_preview.py:263–265`、`工具/gen_ore_mult_preview.py:939/1169/1325/1382/1467`、`预览/` 下既有页面。
- `ModCreativeTabs.java:226` 与 `ModPurifiedMaterials.java:40` 注释仍写「29 件产物」（非本组允许改动的 Java，仅注释过时）。
- `工具/check_*.py` 对上述配方 id / 新物品无硬编码断言（grep 无相关命中）。

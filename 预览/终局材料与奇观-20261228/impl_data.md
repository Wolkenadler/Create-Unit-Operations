# 终局材料与奇观 · 实装精确数据（impl_data）

> 提取日期：2026-12-28（只读提取；未修改 src/、工具/、memory/）。
> 数据源与优先级：
> 1. `预览/终局材料与奇观-20261228/index.html`（修订第 2 版，Q1~Q20 全默认 A）及同源 `gen_preview.py`：物品/流体 id、配方、节点、中控台配方、资产口径。
> 2. `预览/终局奇观-20261228/_work/<mid>/{machine.json,parts.py,design.md,out/summary.json}`（ROUND10/11 最终稿）：6 台机器的**最终尺寸、端口、布局、专属件**。此稿晚于 index.html 的 §六旧尺寸，机器几何以本稿为准。
> 3. 盘上 `src/`、`工具/research_tree_data.py`、`工具/gen_research_tree.py`、`src/main/resources/data/unit_operations/research_tree.json`（2026-12-28 当前现状）：存在性与研究树增量以盘上实测为准。
>
> 记号：下表 `uo:` = `unit_operations:`，`mc:` = `minecraft:`；实装 JSON 必须写完整命名空间。

---

## 0. 速查结论

- **新物品 6 件**（均非工具/装备，盘上均不存在）：`tungsten_carbide`、`re_grain_refiner`、`hard_phase_blend`、`artificial_bedrock`、`nd_laser_rod`、`artificial_nether_star`。
  - 熔融石英**复用既有** `uo:fused_silica`，不新建；memory 设计稿写的「熔融石英（新物品）」已过时。
- **新流体 5 只**（均不存在，全部普通流体、带桶、可放置）：`liquid_netherite`、`bionic_dragon_breath`、`void_star_distillate`、`void_breath_distillate`、`void_residue`。
- **新增配方 40 条**：30 条 `machine_recipe` + 3 条 `chemistry_pool` + 1 条 `process_station` + 6 条中控台 `create:mechanical_crafting`。
- **删除配方 2 条**：`fab_chem_bedrock_alloy`、`fab_craft_bedrock_alloy_block`。
- **配方文件总数**：当前 673 → 目标 **711**（673 + 40 − 2）。
- **研究树**：当前 44 节点 / 43 可研 / 286 门禁 / 125 边 → 目标 **50 节点 / 49 可研 / 326 门禁 / 149 边**；
  `ResearchUiLayout.NODE_COUNT` 43→49；`gen_research_tree.py` 断言元组 `(286,244,34,8)` → **`(326,277,40,9)`**。
- **6 台奇观最终稿尺寸**（ROUND10/11）：9×9×9 / 9×9×7 / 7×7×13 / 13×5×6 / 11×9×7 / 9×7×6；**专属件 92 件**（不是设计稿旧说的 21 件）。
- **矛盾点**：见 §7（重点：`nd_laser_rod` vs `laser_glass_rod`、`sinter_hard_phase_blend` vs `sinter_hard_phase`；分子重组仪最终稿无 `FLUID_IN` 口但点石成金/铱兜底要 2 种液体；蒸馏塔/熔铸炉单液口 vs 双罐需求；机器尺寸/端口/英文名新旧并存；研究树基线 297/336/691 为旧读时数）。

---

## 1. 新物品（6 件）

| id | 中文名 | 英文名 | 类型 | 用途 / 获取 | 现状 / 美术 |
|---|---|---|---|---|---|
| `tungsten_carbide` | 碳化钨 | Tungsten Carbide | 物品 | 硬质相晶粒；`sinter_tungsten_carbide`（真空烧结炉）：钨粉×2 + 石墨粉×2 → 碳化钨×2 | 盘上缺失；`预览/材料/tungsten_carbide_16.png` 有旧 16px 稿（7 色 / max 192），可返工拷入 |
| `re_grain_refiner` | 稀土晶粒细化剂 | Rare-Earth Grain Refiner | 物品 | La/Ce 复合氧化物；`make_re_grain_refiner`（化学池）：氧化镧×1 + 氧化铈×1 → ×8 | 盘上缺失；需新画 16×16（浅灰紫/奶白粉堆或试剂瓶；≤7 色 / ≤238） |
| `hard_phase_blend` | 硬质相复合粉 | Hard-Phase Blend | 物品 | 凝相预制粉；`sinter_hard_phase_blend`（真空烧结炉）产物；聚合场原料 | 盘上缺失；需新画 16×16（灰白+黑编织粉混合堆） |
| `artificial_bedrock` | 人工基岩 | Artificial Bedrock | 物品 | 凝相骨架；`aggregate_artificial_bedrock`（超固态物质聚合场）产物 | 盘上缺失；`预览/材料/artificial_bedrock_16.png` 有旧 16px 稿（5 色 / max 148），可返工拷入 |
| `nd_laser_rod` | 掺钕激光玻璃棒 | Nd-Doped Laser Glass Rod | 物品 | 激光增益介质；`pull_nd_laser_rod`（直拉单晶炉）：氧化钕×1 + 熔融石英×2 → ×1 | 盘上缺失；需新画 16×16（冷青/蓝紫棒 + 钕紫芯 + 高光）。**内存设计稿另写 `laser_glass_rod`，两处冲突，见 §7** |
| `artificial_nether_star` | 人工下界之星 | Artificial Nether Star | 物品 | 工业合成的虚空星核；`synthesize_artificial_star`（分子重组仪）产物 | 盘上缺失；需新画 16×16（黄白星核 + 冷青环 + 暗底） |

> 6 件均非工具/装备。基岩合金 9 件装备（`bedrock_alloy_sword / pickaxe / axe / shovel / hoe / helmet / chestplate / leggings / boots`）、`bedrock_alloy_ingot`、`bedrock_alloy_block` 盘上**已存在**（lang 有键、ModItems/ModBlocks 有注册），只是这 9 件装备盘上 0 配方。

---

## 2. 依赖物品 / 流体 / 气体现状核对（盘上实测）

### 2.1 已存在（直接引用，勿新建）

| id | 中文 / 名称 | 盘上证据 / 说明 |
|---|---|---|
| `uo:fused_silica` | 熔融石英 | 物品已存在（ModFabItems / FabProcess.FUSED_SILICA，lang `item.unit_operations.fused_silica`）；既有配方 `fab_fused_silica`（高温炉：石英块 → 熔融石英）。**终局复用，不新建** |
| `uo:carbon_carbon` | 碳-碳复合材料 | 物品已存在；既有配方 `fab_chem_carbon_carbon`（化学池，固化预浸料×2 → 碳-碳×1，240 刻 / 48 FE/t / superheated）。目前消费者 0，本次接入 `sinter_hard_phase_blend` 与护腿 |
| `uo:tungsten_ingot` | 钨锭 | 物品已存在（ModAdvancedMaterials） |
| `uo:tungsten_powder` | 钨粉 | 物品已存在（ModAdvancedMaterials） |
| `uo:graphite_powder` | 石墨粉 | 物品已存在（ModRocks / 电弧炉煤×4） |
| `uo:iridium_ingot` | 铱锭 | 物品已存在（ModPreciousMetals）；现有 `precious_reduce` 2% 概率副产保留 |
| `uo:neodymium_oxide` | 氧化钕 | 物品已存在（ModRareEarthItems）；P507 下游 `re_extract_strip` 概率 0.3 |
| `uo:lanthanum_oxide` | 氧化镧 | 物品已存在（ModRareEarthItems）；`re_extract_strip` 概率 0.2 |
| `uo:cerium_oxide` | 氧化铈 | 物品已存在（ModRareEarthItems）；`re_extract_strip` 概率 0.5 |
| `uo:rare_earth_phosphor` | 稀土荧光粉 | 物品已存在（ModRareEarthItems）；`re_extract_strip_phosphor` 概率 1.0 |
| `uo:cobalt_ingot` | 钴锭 | 物品已存在（ModOres） |
| `uo:precious_metal_concentrate` | 贵金属精矿 | 物品已存在（ModPreciousMetals） |
| `uo:fluorite_dust` | 萤石粉 | 物品已存在（ModOres） |
| `uo:sulfur_dust` | 硫粉 | 物品已存在（ModOres） |
| `uo:hydrogen` | 氢气 | 气体/流体已存在（ModFluids） |
| `uo:argon` | 氩气 | 气体/流体已存在（ModFluids） |
| `uo:steam` | 水蒸气 | 气体/流体已存在（ModFluids）；既有配方均按 `gases` / `gas_inputs` 使用 |
| `uo:bedrock_alloy_ingot` | 基岩合金锭 | 物品已存在（ModItems） |
| `uo:bedrock_alloy_block` | 基岩合金块 | 方块/物品已存在（ModBlocks） |
| `uo:quantum_control_core` / `uo:self_check_shield_module` / `uo:bedrock_gold_composite` | 量子控制核心 / 自检与能量护盾控制模块 / 基岩-金复合体 | 均已存在；本次只改门禁归属 |
| `uo:control_pcb`、`uo:quartz_resonator`、`uo:v4_screen`、`uo:v4_cabinet`、`uo:v4_cabinet_steel`、`uo:v4_cabinet_brick`、`uo:nickel_superalloy_ingot` | 中控台配方原料 | 均已存在（ModFabItems / ModV4Blocks / ModAdvancedMaterials） |
| `create:copper_sheet`、`create:precision_mechanism` | Create 物品 | 外部 Create，既有中控台配方在用的 id |

### 2.2 缺失（本次新建）

| 类别 | id |
|---|---|
| 物品 | `tungsten_carbide`、`re_grain_refiner`、`hard_phase_blend`、`artificial_bedrock`、`nd_laser_rod`、`artificial_nether_star` |
| 流体 | `liquid_netherite`、`bionic_dragon_breath`、`void_star_distillate`、`void_breath_distillate`、`void_residue` |
| 方块 / 物品 | 6 个中控台 `machine_console_{aggregation_field,molecular_reassembler,void_distillation_tower,bedrock_foundry,spatial_compressor,bedrock_forge}` |
| 方块 | 6 台奇观的 92 个专属件（见 §6，pid 列表） |

> `uo:rare_earth_concentrate` / `uo:rare_earth_slurry` 已退役，盘上不存在，终局链**禁止引用**。

---

## 3. 新流体（5 只）

| id | 中文名 | 英文名 | 用途 / 来源 | 桶 | 旧预览对应 |
|---|---|---|---|---|---|
| `liquid_netherite` | 液态下界合金 | Liquid Netherite | 基岩合金熔铸炉熔 远古残骸/碎片/下界合金锭产出；聚合场熔渗原料 | 需要 `liquid_netherite_bucket` | `预览/材料/liquid_netherite_still/flow_16.png`（8 色 / max 232，flow 为占位，需重画） |
| `bionic_dragon_breath` | 仿生龙息 | Bionic Dragon's Breath | 化学池配制（荧光粉+萤石粉+硫粉+蒸汽）→ 蒸馏塔进料；釜残回炼也产出 | 需要 `bionic_dragon_breath_bucket` | 无旧稿；新画（蓝+粉双色雾液，更淡、带颗粒；≤7 色 / ≤238 / 真 flow） |
| `void_star_distillate` | 虚空星馏分 | Void Star Distillate | 虚空蒸馏塔高温段：人工星/原版星 → 塔顶轻馏分；基岩合金熔铸炉原料 | 需要 `void_star_distillate_bucket` | 旧稿 `liquid_nether_star_still/flow_16.png`（旧名「液态下界之星」；9 色 / max 255，flow 占位，需重画并改名） |
| `void_breath_distillate` | 虚空息馏分 | Void Breath Distillate | 虚空蒸馏塔加热段：仿生龙息/原版龙息瓶 → 侧线中馏分；熔铸炉、空间压缩工厂原料 | 需要 `void_breath_distillate_bucket` | 旧稿 `dragon_breath_concentrate_still/flow_16.png`（旧名「龙息浓缩液」；8 色 / max 238，flow 占位，需重画并改名） |
| `void_residue` | 虚空釜残 | Void Still Residue | 虚空蒸馏塔塔底重馏分；化学池回流可 25% 回收为仿生龙息 | 需要 `void_residue_bucket` | 无旧稿；新画（暗紫灰/焦褐重质残液；≤7 色 / ≤238 / 真 flow） |

> 规格口径（HTML §九）：每只流体 1 套 still + flow 16×16（≤7 色 / 亮部逐通道 ≤238 / 无孤立 / 真 flow / 可平铺）+ `.mcmeta` + blockstate + 流体方块模型 + 桶物品贴图/模型 + lang（`fluid_type.unit_operations.<id>` / `block.unit_operations.<id>` / `item.unit_operations.<id>_bucket`）。
> `预览/材料` 里旧 3 只流体就是：`liquid_netherite`、`liquid_nether_star`（→ `void_star_distillate`）、`dragon_breath_concentrate`（→ `void_breath_distillate`）。

---

## 4. 全部配方

### 4.1 配方 JSON 约定（盘上现有 schema）

- **`unit_operations:machine_recipe`**（30 条）：
  `{"type":"unit_operations:machine_recipe","machine":"<mid>","inputs":{"items":[{"item":"...","count":n}],"fluids":[{"fluid":"...","amount":n}],"gases":[{"gas":"...","amount":n}]},"outputs":{"items":[{"id":"...","count":n}],"fluids":[{"fluid":"...","amount":n}],"gases":[...]},"ticks":n,"fe":总FE,"stress":SU,"heat":"—|加热|高温"}`
  - `fe` 字段是**总 FE**（= FE/t × ticks，现有配方皆如此）；`heat` 非 `—` 时校验要求 `fe > 0`。
  - `inputs.gases` / `outputs.gases` 的键是 `"gas"`；`inputs.fluids` / `outputs.fluids` 的键是 `"fluid"`。
- **`unit_operations:chemistry_pool`**（3 条）：
  `{"type":"unit_operations:chemistry_pool","item_inputs":[{"ingredient":{"item":"..."},"count":n}],"fluid_inputs":[{"fluid":"...","amount":n}],"gas_inputs":[{"fluid":"...","amount":n}],"item_outputs":[{"id":"...","count":n,"chance":1.0}],"fluid_outputs":[{"fluid":"...","amount":n}],"gas_outputs":[...],"processing_time":ticks,"fe_per_tick":n,"min_rpm":0.0,"stress":0.0,"heat_requirement":"heated|superheated|none"}`
  - 注意：`chemistry_pool` 的 `gas_inputs` 用 `"fluid"` 键（如现有 `precious_reduce`），不是 `"gas"`。
  - `加工时间` = `processing_time`；`fe_per_tick` 是每刻 FE；`heat_requirement` 对应 Create：`加热`→`"heated"`、`高温`→`"superheated"`、`—`→不写/`none`。
- **`unit_operations:process_station`**（1 条）：
  `{"type":"unit_operations:process_station","station":"crystal","ingredients":[{"item":"..."},...],"result":"...","result_count":n}`
  - JSON **不写 ticks/FE/stress**；`station=crystal` 固定取 `StationBalance.CRYSTAL_PULLER_TICKS=400`、`FE_PER_TICK=64`（总 25,600 FE）、`STRESS_SU=8.0`、无热。
  - `ingredients` 第一条匹配工位 subject；同种原料要写多条（如熔融石英×2 写两条 `{"item":"uo:fused_silica"}`）；无 count 字段。

### 4.2 machine_recipe（30 条）

| 组 | 配方 id | 机器 | 输入物品 | 输入流体 / 气体（mB） | 输出物品 | 输出流体（mB） | ticks | 总 FE | FE/t | 应力 SU | 热 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | `sinter_tungsten_carbide` | `sintering_furnace` | `uo:tungsten_powder`×2、`uo:graphite_powder`×2 | — | `uo:tungsten_carbide`×2 | — | 200 | 24,000 | 120 | 48 | 高温 |
| A | `metal_iridium_reduce` | `vacuum_arc_furnace` | `uo:precious_metal_concentrate`×2 | 气体 `uo:hydrogen` 2000 | `uo:iridium_ingot`×1 | — | 200 | 24,000 | 120 | 64 | 高温 |
| A | `sinter_hard_phase_blend` | `sintering_furnace` | `uo:tungsten_carbide`×2、`uo:carbon_carbon`×2、`uo:iridium_ingot`×1、`uo:re_grain_refiner`×1 | — | `uo:hard_phase_blend`×2 | — | 200 | 24,000 | 120 | 48 | 高温 |
| B | `synthesize_artificial_star` | `molecular_reassembler` | `uo:nd_laser_rod`×1、`uo:tungsten_ingot`×2 | 气体 `uo:hydrogen` 2000、`uo:argon` 1000 | `uo:artificial_nether_star`×1 | — | 600 | 480,000 | 800 | 128 | 高温 |
| C | `distill_void_star` | `void_distillation_tower` | `uo:artificial_nether_star`×1 | — | — | `uo:void_star_distillate` 2000、`uo:void_residue` 250 | 300 | 48,000 | 160 | 48 | 高温 |
| C | `distill_bionic_breath` | `void_distillation_tower` | — | 液体 `uo:bionic_dragon_breath` 2000 | — | `uo:void_breath_distillate` 1000、`uo:void_residue` 1000 | 100 | 16,000 | 160 | 32 | 加热 |
| C | `distill_vanilla_star_emergency` | `void_distillation_tower` | `mc:nether_star`×1 | — | — | `uo:void_star_distillate` 500、`uo:void_residue` 50 | 300 | 48,000 | 160 | 48 | 高温 |
| C | `distill_vanilla_breath_emergency` | `void_distillation_tower` | `mc:dragon_breath`×1 | — | `mc:glass_bottle`×1 | `uo:void_breath_distillate` 250、`uo:void_residue` 100 | 100 | 16,000 | 160 | 32 | 加热 |
| D | `melt_liquid_netherite_debris` | `bedrock_foundry` | `mc:ancient_debris`×1 | — | — | `uo:liquid_netherite` 1000 | 240 | 36,000 | 150 | 64 | 高温 |
| D | `melt_liquid_netherite_scrap` | `bedrock_foundry` | `mc:netherite_scrap`×1 | — | — | `uo:liquid_netherite` 1000 | 240 | 36,000 | 150 | 64 | 高温 |
| D | `melt_liquid_netherite_ingot` | `bedrock_foundry` | `mc:netherite_ingot`×1 | — | — | `uo:liquid_netherite` 5000 | 240 | 36,000 | 150 | 64 | 高温 |
| E | `aggregate_artificial_bedrock` | `aggregation_field` | `uo:hard_phase_blend`×2、`uo:cobalt_ingot`×1 | 液体 `uo:liquid_netherite` 1000；气体 `uo:argon` 1000 | `uo:artificial_bedrock`×2 | — | 600 | 240,000 | 400 | 128 | 高温 |
| F | `cast_bedrock_alloy` | `bedrock_foundry` | `uo:artificial_bedrock`×2 | 液体 `uo:void_star_distillate` 500、`uo:void_breath_distillate` 500 | `uo:bedrock_alloy_ingot`×2 | — | 400 | 160,000 | 400 | 96 | 高温 |
| G | `spatial_compress_bedrock_alloy_block` | `spatial_compressor` | `uo:bedrock_alloy_ingot`×9 | 液体 `uo:void_breath_distillate` 100 | `uo:bedrock_alloy_block`×1 | — | 100 | 36,000 | 360 | 48 | — |
| G | `spatial_decompress_bedrock_alloy_block` | `spatial_compressor` | `uo:bedrock_alloy_block`×1 | — | `uo:bedrock_alloy_ingot`×9 | — | 60 | 12,000 | 200 | 32 | — |
| G | `spatial_compress_gold_block` | `spatial_compressor` | `mc:gold_ingot`×9 | 液体 `uo:void_breath_distillate` 25 | `mc:gold_block`×1 | — | 60 | 12,000 | 200 | 32 | — |
| G | `spatial_decompress_gold_block` | `spatial_compressor` | `mc:gold_block`×1 | — | `mc:gold_ingot`×9 | — | 40 | 6,000 | 150 | 16 | — |
| G | `spatial_compress_iron_block` | `spatial_compressor` | `mc:iron_ingot`×9 | 液体 `uo:void_breath_distillate` 25 | `mc:iron_block`×1 | — | 60 | 12,000 | 200 | 32 | — |
| G | `spatial_decompress_iron_block` | `spatial_compressor` | `mc:iron_block`×1 | — | `mc:iron_ingot`×9 | — | 40 | 6,000 | 150 | 16 | — |
| H | `forge_bedrock_sword` | `bedrock_forge` | `uo:bedrock_alloy_ingot`×2 | — | `uo:bedrock_alloy_sword`×1 | — | 160 | 48,000 | 300 | 64 | 高温 |
| H | `forge_bedrock_pickaxe` | `bedrock_forge` | `uo:bedrock_alloy_ingot`×3 | — | `uo:bedrock_alloy_pickaxe`×1 | — | 160 | 48,000 | 300 | 64 | 高温 |
| H | `forge_bedrock_axe` | `bedrock_forge` | `uo:bedrock_alloy_ingot`×3 | — | `uo:bedrock_alloy_axe`×1 | — | 160 | 48,000 | 300 | 64 | 高温 |
| H | `forge_bedrock_shovel` | `bedrock_forge` | `uo:bedrock_alloy_ingot`×1 | — | `uo:bedrock_alloy_shovel`×1 | — | 100 | 24,000 | 240 | 48 | 高温 |
| H | `forge_bedrock_hoe` | `bedrock_forge` | `uo:bedrock_alloy_ingot`×2 | — | `uo:bedrock_alloy_hoe`×1 | — | 120 | 36,000 | 300 | 64 | 高温 |
| H | `forge_bedrock_helmet` | `bedrock_forge` | `uo:bedrock_alloy_ingot`×5、`uo:tungsten_carbide`×1 | — | `uo:bedrock_alloy_helmet`×1 | — | 160 | 64,000 | 400 | 64 | 高温 |
| H | `forge_bedrock_chestplate` | `bedrock_forge` | `uo:bedrock_alloy_ingot`×8、`uo:iridium_ingot`×1 | — | `uo:bedrock_alloy_chestplate`×1 | — | 240 | 96,000 | 400 | 96 | 高温 |
| H | `forge_bedrock_leggings` | `bedrock_forge` | `uo:bedrock_alloy_ingot`×7、`uo:carbon_carbon`×1 | — | `uo:bedrock_alloy_leggings`×1 | — | 240 | 84,000 | 350 | 96 | 高温 |
| H | `forge_bedrock_boots` | `bedrock_forge` | `uo:bedrock_alloy_ingot`×4、`uo:artificial_bedrock`×1 | — | `uo:bedrock_alloy_boots`×1 | — | 120 | 48,000 | 400 | 64 | 高温 |
| I | `reassemble_gold` | `molecular_reassembler` | `mc:deepslate`×32 | 液体 `uo:void_star_distillate` 100、`uo:void_breath_distillate` 100 | `mc:gold_ingot`×1 | — | 240 | 120,000 | 500 | 96 | 高温 |
| I | `reassemble_iridium` | `molecular_reassembler` | `mc:deepslate`×64 | 液体 `uo:void_star_distillate` 1000、`uo:void_breath_distillate` 1000 | `uo:iridium_ingot`×1 | — | 800 | 800,000 | 1000 | 128 | 高温 |

> 关键约束：`sinter_hard_phase_blend` 正好 4 种物品进料（机器 4 个物品进槽上限）；所有配方 FE/t ≤ 1000（最高 `reassemble_iridium` 1000，贴 `MAX_RECEIVE=1024`）；锻造台纯物品机（无流体/气体口）。
> 双液体需求：`cast_bedrock_alloy` 要星馏分 500 + 息馏分 500；`reassemble_gold/iridium` 要星馏分 + 息馏分；`distill_*` 要同时出馏分 + 釜残（双出液）——与最终稿端口/罐容的冲突见 §7。

### 4.3 chemistry_pool（3 条）

| 配方 id | 输入物品 | 输入流体 | 输入气体 | 输出物品 | 输出流体（mB） | `processing_time` | `fe_per_tick` | 总 FE | `stress` | `heat_requirement` |
|---|---|---|---|---|---|---|---|---|---|---|
| `make_re_grain_refiner` | `uo:lanthanum_oxide`×1、`uo:cerium_oxide`×1 | — | — | `uo:re_grain_refiner`×8 | — | 100 | 0 | 0 | 0 | `heated`（加热） |
| `make_bionic_dragon_breath` | `uo:rare_earth_phosphor`×1、`uo:fluorite_dust`×2、`uo:sulfur_dust`×1 | — | `uo:steam` 1000 | — | `uo:bionic_dragon_breath` 4000 | 200 | 40 | 8,000 | 0 | `heated`（加热） |
| `reflux_void_residue` | — | `uo:void_residue` 1000 | `uo:steam` 1000 | — | `uo:bionic_dragon_breath` 500 | 100 | 20 | 2,000 | 0 | `heated`（加热） |

> `item_outputs` 的 `chance` 均写 `1.0`；`min_rpm` 写 `0.0`；`stress` 写 `0.0`。`make_bionic_dragon_breath` / `reflux_void_residue` 在 `research_tree_data.py` 走 `ENDGAME_CHEM_TO_NODE → void_distillation`；`make_re_grain_refiner` 按化学池默认归 `chemical_engineering`。

### 4.4 process_station（1 条）

| 配方 id | station | ingredients（顺序） | 产出 | ticks | FE/t | 总 FE | SU | 热 |
|---|---|---|---|---|---|---|---|---|
| `pull_nd_laser_rod` | `crystal`（直拉单晶炉 / `crystal_puller`） | `uo:neodymium_oxide`×1（subject）、`uo:fused_silica`×2（写两条） | `uo:nd_laser_rod`×1 | 400（StationBalance 固定） | 64 | 25,600 | 8 | — |

> 建议 JSON：`{"type":"unit_operations:process_station","station":"crystal","ingredients":[{"item":"unit_operations:neodymium_oxide"},{"item":"unit_operations:fused_silica"},{"item":"unit_operations:fused_silica"}],"result":"unit_operations:nd_laser_rod","result_count":1}`。subject 取第一条（氧化钕），实装可确认工位 subject 槽位口径。

### 4.5 删除 / 改归属 / 新增门禁

| 操作 | 配方 id | 当前盘上状态 | 目标 |
|---|---|---|---|
| **删除文件** | `fab_chem_bedrock_alloy` | 存在，`chemistry_pool`，当前门禁 `chemical_engineering` | 删除 JSON；由 `cast_bedrock_alloy` 取代 |
| **删除文件** | `fab_craft_bedrock_alloy_block` | 存在，`minecraft:crafting_shaped`（3×3 基岩合金锭），当前无门禁 | 删除 JSON；由空间压缩工厂 9→1 取代（Q8=A） |
| **改门禁归属** | `fab_craft_quantum_control_core` | `CHIP_APPS` 现为 `tier_1um`；`minecraft:crafting_shaped` 工作台 3×3 | 保留配方，`CHIP_APPS` → `bedrock_forge` |
| **改门禁归属** | `fab_craft_self_check_shield_module` | `CHIP_APPS` 现为 `tier_1um`；`minecraft:crafting_shaped` 工作台 3×3 | 保留配方，`CHIP_APPS` → `bedrock_forge` |
| **新增门禁** | `bedrock_gold_composite` | 存在，`create:mechanical_crafting`，当前无门禁 | 保留配方，加入 `CHIP_APPS` → `bedrock_forge` |

### 4.6 中控台合成配方（6 条，`create:mechanical_crafting`）

统一格式：`accept_mirrored=false`、`category="misc"`、`show_notification=false`、`pattern=["SCS","PHP","MAM"]`。
键位：`S=uo:v4_screen`、`C=create:copper_sheet`、`P=uo:control_pcb`、`H=<柜体>`、`M=<下表 M>`、`A=<下表 A>`（M/A 顺序按 gen_preview `console_items` 顺序推断，实装可核对）。

| 配方 id | 结果 | H（柜体） | M（×2） | A（×2） |
|---|---|---|---|---|
| `craft_machine_console_aggregation_field` | `uo:machine_console_aggregation_field` | `uo:v4_cabinet_steel` | `uo:hard_phase_blend` | `uo:tungsten_carbide` |
| `craft_machine_console_molecular_reassembler` | `uo:machine_console_molecular_reassembler` | `uo:v4_cabinet` | `uo:nd_laser_rod` | `uo:quartz_resonator` |
| `craft_machine_console_void_distillation_tower` | `uo:machine_console_void_distillation_tower` | `uo:v4_cabinet` | `uo:rare_earth_phosphor` | `uo:quartz_resonator` |
| `craft_machine_console_bedrock_foundry` | `uo:machine_console_bedrock_foundry` | `uo:v4_cabinet_brick` | `uo:artificial_bedrock` | `uo:tungsten_carbide` |
| `craft_machine_console_spatial_compressor` | `uo:machine_console_spatial_compressor` | `uo:v4_cabinet_steel` | `uo:bedrock_alloy_ingot` | `create:precision_mechanism` |
| `craft_machine_console_bedrock_forge` | `uo:machine_console_bedrock_forge` | `uo:v4_cabinet_brick` | `uo:bedrock_alloy_ingot` | `uo:nickel_superalloy_ingot` |

---

## 5. 研究树

### 5.1 6 个新节点（全部 P4 · rank 6 · branch = `metal`）

| 节点 id | 中文标题 | 英文名（设计稿） | 副题 | 前置（全可达） | 样件（节点前可得） | 成本 | 绑定门禁配方 id 列表（`unit_operations:`） | 门槛 / 钥匙 |
|---|---|---|---|---|---|---|---|---|
| `super_solid_aggregation` | 超固态物质聚合场 | Super-Solid Aggregation Field | 人工基岩 · 凝相骨架聚合 | `tier_1um`、`zone_refiner`、`melting_furnace`、`sintering_furnace`、`vacuum_arc_furnace`、`organic_chemicals` | `uo:hard_phase_blend` | 16 卡 / 24,000 FE / 150 s | `craft_machine_console_aggregation_field`、`aggregate_artificial_bedrock`（2 条） | 硬质相复合粉（碳化钨 + 碳-碳 + 铱 + 稀土晶粒细化剂 预烧）+ 钴锭 + 液态下界合金 + 氩气 |
| `molecular_reassembly` | 分子重组仪 | Molecular Reassembler | 人工下界之星 · 点石成金 · 铱兜底 | `tier_1um`、`crystal_puller`、`zone_refiner`、`melting_furnace`、`chemical_engineering`、`organic_chemicals` | `uo:neodymium_oxide` | 16 卡 / 24,000 FE / 150 s | `craft_machine_console_molecular_reassembler`、`synthesize_artificial_star`、`reassemble_gold`、`reassemble_iridium`（4 条） | 掺钕激光玻璃棒（直拉单晶炉：氧化钕 + 熔融石英）+ 钨锭 + 氢 / 氩 |
| `void_distillation` | 虚空蒸馏塔 | Void Distillation Tower | 虚空相分馏 · 星馏分 / 息馏分 / 釜残 | `tier_1um`、`molecular_reassembly`、`chemical_engineering`、`organic_chemicals` | `uo:rare_earth_phosphor` | 16 卡 / 24,000 FE / 150 s | `craft_machine_console_void_distillation_tower`、`distill_void_star`、`distill_bionic_breath`、`distill_vanilla_star_emergency`、`distill_vanilla_breath_emergency`、`make_bionic_dragon_breath`、`reflux_void_residue`（7 条） | 人工下界之星（分子重组仪）+ 仿生龙息（稀土荧光粉 + 萤石粉 + 硫粉 + 蒸汽，化学池） |
| `bedrock_foundry` | 基岩合金熔铸炉 | Bedrock Alloy Foundry | 液态下界合金 · 基岩合金浸渍熔铸 | `super_solid_aggregation`、`void_distillation`、`melting_furnace`、`vacuum_arc_furnace` | `uo:artificial_bedrock` | 16 卡 / 24,000 FE / 150 s | `craft_machine_console_bedrock_foundry`、`cast_bedrock_alloy`、`melt_liquid_netherite_debris`、`melt_liquid_netherite_scrap`、`melt_liquid_netherite_ingot`（5 条） | 人工基岩（超固态聚合场）+ 虚空星馏分 + 虚空息馏分（虚空蒸馏塔） |
| `spatial_compressor` | 空间压缩工厂 | Spatial Compression Factory | 9 → 1 空间压块 · 物流奇观 | `bedrock_foundry`、`void_distillation` | `uo:bedrock_alloy_ingot` | 16 卡 / 24,000 FE / 150 s | `craft_machine_console_spatial_compressor`、`spatial_compress_bedrock_alloy_block`、`spatial_decompress_bedrock_alloy_block`、`spatial_compress_gold_block`、`spatial_decompress_gold_block`、`spatial_compress_iron_block`、`spatial_decompress_iron_block`（7 条） | 基岩合金锭（熔铸炉）+ 虚空息馏分（虚空蒸馏塔） |
| `bedrock_forge` | 基岩合金锻造台 | Bedrock Alloy Forge | 终局装备 · 9 件锻造 | `bedrock_foundry`、`spatial_compressor` | `uo:bedrock_alloy_ingot` | 16 卡 / 24,000 FE / 150 s | `craft_machine_console_bedrock_forge`、`forge_bedrock_sword`、`forge_bedrock_pickaxe`、`forge_bedrock_axe`、`forge_bedrock_shovel`、`forge_bedrock_hoe`、`forge_bedrock_helmet`、`forge_bedrock_chestplate`、`forge_bedrock_leggings`、`forge_bedrock_boots`、`fab_craft_quantum_control_core`、`fab_craft_self_check_shield_module`、`bedrock_gold_composite`（13 条） | 基岩合金锭（熔铸炉）+ 基岩合金块（空间压缩工厂）+ 1μm 芯片 / 控制电路板（tier_1um） |

> 新节点 `desc` 文案见 `index.html`/`gen_preview.py` `NEW_NODES`；其中仍写旧尺寸（5×5×5 / 5×6×5 / 7×4×4 / 5×4×4），实装语言键时需改成 §6 最终尺寸或确认保留。`gui.unit_operations.research_node.<id>.{title,sub,desc}` 需补 zh/en。

### 5.2 既有节点门禁变化（相对当前盘上）

| 节点 | 变化 | 涉及配方 |
|---|---|---|
| `tier_1um` | −2 | 移出 `fab_craft_quantum_control_core`、`fab_craft_self_check_shield_module` |
| `chemical_engineering` | 净 0（+1 / −1） | + `make_re_grain_refiner`；− `fab_chem_bedrock_alloy`（删除） |
| `crystal_puller` | +1 | `pull_nd_laser_rod`（`STATION_TO_NODE['crystal']` 自动归） |
| `sintering_furnace` | +2 | `sinter_tungsten_carbide`、`sinter_hard_phase_blend` |
| `vacuum_arc_furnace` | +1 | `metal_iridium_reduce` |
| `super_solid_aggregation` | 新 +2 | 见 §5.1 |
| `molecular_reassembly` | 新 +4 | 见 §5.1 |
| `void_distillation` | 新 +7 | 见 §5.1（含 2 条化学池经 `ENDGAME_CHEM_TO_NODE`） |
| `bedrock_foundry` | 新 +5 | 见 §5.1 |
| `spatial_compressor` | 新 +7 | 见 §5.1 |
| `bedrock_forge` | 新 +13 | 9 锻造 + 1 中控台 + 3 CHIP_APPS（2 条迁入 + `bedrock_gold_composite` 新增门禁） |

### 5.3 `research_tree_data.py` / `gen_research_tree.py` 必改项

1. `MACHINE_STAGE` 增加 6 项（值均 `P4`）：`aggregation_field`、`molecular_reassembler`、`void_distillation_tower`、`bedrock_foundry`、`spatial_compressor`、`bedrock_forge`。
2. `MACHINE_CONSOLE_RID` 增加 6 项（`craft_machine_console_<mid>`）。
3. `CHIP_APPS`：
   - `fab_craft_quantum_control_core`: `'tier_1um'` → `'bedrock_forge'`
   - `fab_craft_self_check_shield_module`: `'tier_1um'` → `'bedrock_forge'`
   - 新增 `bedrock_gold_composite`: `'bedrock_forge'`
4. 新增 `ENDGAME_CHEM_TO_NODE = {'make_bionic_dragon_breath': 'void_distillation', 'reflux_void_residue': 'void_distillation'}`，并在 `gen_research_tree.py` 仿 `ORGANIC_CHEM_TO_NODE` 加存在性 + 类型 `chemistry_pool` + 节点存在校验与 assign 循环（`kind` 归 `chemistry_pool`）。
5. `NODE_DEFS` 末尾追加 §5.1 的 6 个节点（`branch='metal'`、`rank=6`、`machine=mid`、样件按表；成本由 `RANK_COST[6]` 自动 16/24000/150）。
6. `STATION_TO_NODE['crystal'] = 'crystal_puller'` 已存在，`pull_nd_laser_rod` 自动归属，无需改。
7. `gen_research_tree.py` 末尾统计断言：`if (gated, uo, console_n, chip_n) != (286, 244, 34, 8):` → **`(326, 277, 40, 9)`**。
8. 重新生成 `research_tree.json`；同步 `ResearchUiLayout.NODE_COUNT` 43→49，以及 `UnitOperationsSelfTest` 硬编码（见下表）。

### 5.4 研究树目标统计（当前盘上 + 本次增删推算）

| 指标 | 当前盘上 | 本次变化 | 目标值 | 说明 |
|---|---|---|---|---|
| 节点数 `nodeCount` | 44 | +6 | **50** | 追加 6 个新节点 |
| 可研节点 `researchCount` | 43 | +6 | **49** | 不含起点 `basic_computing`；`ResearchUiLayout.NODE_COUNT` 43→**49** |
| 门禁配方 `gatedRecipeCount` | 286 | +40 | **326** | 见下拆解 |
| 专有类型 `uo` | 244 | +33 | **277** | +34 新 UO 配方 −1 删除 `fab_chem_bedrock_alloy` |
| 中控台 `console` | 34 | +6 | **40** | 6 张新中控台合成 |
| 芯片应用 `chip_app` | 8 | +1 | **9** | `bedrock_gold_composite` 新增门禁（2 条只迁移不改总数） |
| 前置边 | 125 | +24 | **149** | 新节点前置数：6+6+4+4+2+2=24 |
| 配方文件总数 | 673 | +38 | **711** | +34 UO +6 中控台 −2 删除 |
| 卡片合计 | 344 | +96 | **440** | 6×16 |
| FE 合计 | 400,000 | +144,000 | **544,000** | 6×24,000 |
| 时间合计 | 3,345 s | +900 | **4,245 s** | 6×150 |
| 机器节点数（machine+console） | 34 | +6 | **40** | 6 台新机器 |
| 最长深度 / 最大列 `max(depth)` / `max_col` | 14 / 14 | — | **19 / 19** | 链：super/molecular d15 → void d16 → foundry d17 → spatial d18 → forge d19；总列数 20，需查 UI 布局/自测 |
| 蓝图数 | 43 | +6 | **49** | `BlueprintInstaller.BLUEPRINTS` |
| `KNOWN_MACHINES` / 中控台台数 | 15 / 15 | +6 | **21 / 21** | `GasMachineBalance.KNOWN_MACHINES`、`ModGasMachines` |
| 手册页数 | 22 | +6（待实装） | 28（待确认） | 设计稿要求 6 页手册，未给旧页数断言 |

> **推导口径**：当前盘上是 44 节点 / 286 门禁 / 673 配方 / 125 边（`research_tree.json` 实测）。HTML/设计稿写「44 节点 / 297 门禁 / 691 配方 → 50 节点 / 336 门禁 / 691+?」是旧读时基线（页脚自述「653 配方、296 门禁」），与当前盘上不一致；按「当前现状 + 本次增删」应以 **326 门禁 / 711 配方** 为准。若后续其他改动再动配方，以重跑 `gen_research_tree.py` 输出确认。
> 自测硬编码需同步（grep 当前）：`nodeCount()==44` / `researchCount()==43` / `gatedRecipeCount()==286` / 分类 `244+34+8` / 机器节点 `34` / 锁定 `286` / 边 `125` / 合计 `344 卡 · 400,000 FE · 3,345 s` / `NODE_COUNT==43` / 布局 `maxCol()==14` 与 `nodeCount()==44` / `laneSlots.size()==44`；以及 `KNOWN_MACHINES.size()==15`、蓝图/模型/blockstate 计数。

---

## 6. 6 台奇观最终稿（ROUND10/11：machine.json / parts.py / design.md）

> 下方数据全部来自 `预览/终局奇观-20261228/_work/<mid>/` 最终稿；每台目录还含 `animation.json`（动画特效描述）与 `out/{summary.json,<mid>_main.png,<mid>_back.png}`。
> 布局坐标系：x=0 西→东，z=0 北/背→南/正，y=0 底；层图每行 `sx` 个 token，每层 `sz` 行。

### 6.0 总表

| 机器 id | 中文名 | 英文名（machine.json） | 尺寸 x×y×z | 非空气格 | 中控台 K 坐标/朝向 | 蓝图（默认随包） | 中控台方块 id | 中控台合成配方 id | 专属件数 |
|---|---|---|---|---|---|---|---|---|---|
| `aggregation_field` | 超固态物质聚合场 | Aggregation Field | 9×9×9 | 227 | (4,0,8) S | `超固态物质聚合场蓝图.nbt` | `machine_console_aggregation_field` | `craft_machine_console_aggregation_field` | 14 |
| `molecular_reassembler` | 分子重组仪 | Molecular Reassembler | 9×9×7 | 116 | (4,0,8) S | `分子重组仪蓝图.nbt` | `machine_console_molecular_reassembler` | `craft_machine_console_molecular_reassembler` | 15 |
| `void_distillation_tower` | 虚空蒸馏塔 | Void Distillation Tower | 7×7×13 | 211 | (3,0,6) S | `虚空蒸馏塔蓝图.nbt` | `machine_console_void_distillation_tower` | `craft_machine_console_void_distillation_tower` | 16 |
| `bedrock_foundry` | 基岩合金熔铸炉 | Bedrock Foundry | 13×5×6 | 102 | (6,0,4) S | `基岩合金熔铸炉蓝图.nbt` | `machine_console_bedrock_foundry` | `craft_machine_console_bedrock_foundry` | 16 |
| `spatial_compressor` | 空间压缩工厂 | Spatial Compressor | 11×9×7 | 176 | (5,0,8) S | `空间压缩工厂蓝图.nbt` | `machine_console_spatial_compressor` | `craft_machine_console_spatial_compressor` | 15 |
| `bedrock_forge` | 基岩合金锻造台 | Bedrock Forge | 9×7×6 | 93 | (4,0,6) S | `基岩合金锻造台蓝图.nbt` | `machine_console_bedrock_forge` | `craft_machine_console_bedrock_forge` | 16 |

> 中控台方块 id 约定沿用 `GasMachineBalance` / `ModMachineConsoles`：`machine_console_<mid>`；模型复用 `machine_console_{neutral,clean,steel}`，blockstate 12 变体（4 facing × 3 palette），item model parent `block/machine_console_neutral`。6 个新中控台均加入 `Data/block/machine_console_<mid>.json`、loot、pickaxe tag、lang。

### 6.1 `aggregation_field`（超固态物质聚合场，9×9×9，227 格）

**roles（7）与端口（design.md 端口表）**

| 角色 | 坐标 (x,y,z) | 朝向 |
|---|---|---|
| CONTROLLER (`K`) | (4,0,8) | S |
| ITEM_IN (`IN`) | (0,0,8) | S |
| ITEM_OUT (`OUT`) | (8,0,8) | S |
| FLUID_IN | (8,0,2) | E |
| GAS | (4,0,0) | N |
| FE | (0,0,0) | W |
| STRESS | (8,0,0) | E |

**y=0 布局**（z=0→8）

```
z=0 FE:W ft ft . GAS:N . ft ft STRESS:E
z=1 ft ft ft ft ft ft ft ft ft
z=2 . ft ft ft ft ft ft ft FLUID_IN:E
z=3 . . ap ap ap ap ap . .
z=4 ap ap ap ap ap ap ap ap ap
z=5 . . ap ap ap ap ap . .
z=6 dz:olive ft ft ft ft ft ft ft dz:olive
z=7 dz:olive ft ft ft ft ft ft ft dz:olive
z=8 IN:S ft ft ft K:S ft ft ft OUT:S
```

- 用到的 kit token：`FE:W`、`GAS:N`、`STRESS:E`、`FLUID_IN:E`、`IN:S`、`K:S`、`OUT:S`、`dz:olive`×4、`lq`×2、`rg:E`、`yb:E`、`zf:E`、`mp:E`×2（无饰面后缀者用 kit 默认饰面）。
- 饰面：机床绿 `toolgreen`（自定 7 档），`dz:olive` 4 格；`border_pal="toolgreen"`。
- 专属件 14 件：

| token | pid | 中文名 | 英文名 | facing / border_pal | 拼形 shape_boxes |
|---|---|---|---|---|---|
| `ac` | `v5s_as_chamber` | 超固相聚合腔 | Super-Solid Aggregation Chamber | none / toolgreen | — |
| `af` | `v5s_as_hotface` | 高温承压检修面板 | Hot-Face Service Panel | none / toolgreen | — |
| `an` | `v5s_as_anvil` | 超高压砧座 | Ultra-High-Pressure Anvil | none / toolgreen | — |
| `ar` | `v5s_as_ram` | 上压头 | Upper Ram Die | none / toolgreen | — |
| `ay` | `v5s_as_crown` | 承压冠梁 | Press Crown Yoke | none / toolgreen | — |
| `co` | `v5s_as_coil` | 超导约束线圈塔段 | Superconducting Confinement Coil | none / toolgreen | — |
| `em` | `v5s_as_emitter` | 场发射罩 | Field Emitter Cap | none / toolgreen | — |
| `cb` | `v5s_as_capbank` | 脉冲电容组 | Pulse Capacitor Bank | none / toolgreen | — |
| `pc` | `v5s_as_actuator` | 高压作动筒 | High-Pressure Actuator | none / toolgreen | — |
| `fl` | `v5s_as_feed_lock` | 进料闭锁 | Feed Airlock | none / toolgreen | — |
| `qt` | `v5s_as_quench_tray` | 淬冷出料槽 | Quench Outfeed Tray | none / toolgreen | — |
| `ap` | `v5s_as_plinth` | 阶梯厚台座 | Stepped Plinth | none / toolgreen | 是 |
| `ft` | `v5s_as_foot` | 切角墩座 | Chamfered Foot Pier | none / toolgreen | 是 |
| `fb` | `v5s_as_fieldring` | 场约束环梁 | Field Confinement Ring Beam | 4 / toolgreen | — |

### 6.2 `molecular_reassembler`（分子重组仪，9×9×7，116 格）

**roles（6）与端口**

| 角色 | 坐标 (x,y,z) | 朝向 |
|---|---|---|
| CONTROLLER (`K`) | (4,0,8) | S |
| ITEM_IN (`IN`) | (0,0,8) | S |
| ITEM_OUT (`OUT`) | (8,0,8) | S |
| FE | (0,0,3) | W |
| STRESS | (8,0,3) | E |
| GAS | (4,0,0) | N |

> ⚠️ 最终稿 roles **没有 FLUID_IN**；但 `reassemble_gold` / `reassemble_iridium` 需要星馏分+息馏分两种液体（见 §7）。

**y=0 布局**

```
z=0 mfo dz:porcelain . mfo GAS:N mfo . dz:porcelain mfo
z=1 . mfo . mpl dz:porcelain mpl . mfo .
z=2 . dz:porcelain mfo mpl dz:porcelain mpl mfo dz:porcelain .
z=3 FE:W dz:porcelain dz:porcelain mpl mpl mpl dz:porcelain dz:porcelain STRESS:E
z=4 . . mpl mpl mpl mpl mpl . .
z=5 . . mpl mpl mpl mpl mpl . .
z=6 . . mfo mpl dz:porcelain mpl mfo . .
z=7 dz:porcelain mfo dz:porcelain dz:porcelain dz:porcelain dz:porcelain dz:porcelain mfo dz:porcelain
z=8 IN:S dz:porcelain dz:porcelain dz:porcelain K:S dz:porcelain dz:porcelain dz:porcelain OUT:S
```

- 用到的 kit token：`FE:W`、`GAS:N`、`STRESS:E`、`IN:S`、`K:S`、`OUT:S`、`dz:porcelain`×24、`lq`×2、`mp:S`×2、`rg:S`、`dy:S`、`yb:S`。
- 饰面/色板：搪瓷米白（cream/porcelain）+ 铸铁灰；`border_pal="cream"`（`v4_textures_v5.PAL["cream"]` 存在，`PAL["porcelain"]` 为别名）；点缀星金（`mrc` 赤道环）+ 星辉紫（`mfr/mfc/mct`）+ 少量冷青/洋红。
- 专属件 15 件：

| token | pid | 中文名 | 英文名 | facing / border_pal | 拼形 shape_boxes |
|---|---|---|---|---|---|
| `mrc` | `mr_resonance_chamber` | 谐振腔壳 | Resonance Chamber Shell | none / cream | — |
| `mrh` | `mr_service_hatch` | 谐振腔检修盖板 | Resonance Service Hatch | none / cream | — |
| `mcr` | `mr_cradle` | 星核谐振基座 | Star-Core Resonator Cradle | none / cream | — |
| `mfr` | `mr_field_ring` | 场环 | Field Ring | none / cream | — |
| `mfc` | `mr_field_coil` | 场环励磁柱 | Field Coil Pylon | none / cream | — |
| `mct` | `mr_field_crown` | 场柱晶冠 | Field Crystal Crown | none / cream | — |
| `mlh` | `mr_laser_head` | 激光发射头 | Laser Emitter Head | none / cream | — |
| `mrl` | `mr_focuser` | 聚焦聚能头 | Beam Focuser | none / cream | — |
| `mgm` | `mr_gas_manifold` | 配气歧管 | Gas Manifold | none / cream | — |
| `mcp` | `mr_capacitor` | 储能电容柜 | Pulse Capacitor Bank | none / cream | — |
| `msl` | `mr_sample_lock` | 样品气闸舱 | Sample Airlock Pod | none / cream | — |
| `mhs` | `mr_heat_sink` | 热沉塔 | Heat Sink Stack | none / cream | — |
| `mft` | `mr_field_tuner` | 励磁调谐器 | Field Tuner Drive | none / cream | — |
| `mpl` | `mr_plinth` | 阶梯厚台座 | Stepped Plinth | none / cream | 是 |
| `mfo` | `mr_foot` | 切角墩座 | Chamfered Foot Pedestal | none / cream | 是 |

### 6.3 `void_distillation_tower`（虚空蒸馏塔，7×7×13，211 格）

**roles（7）与端口**

| 角色 | 坐标 (x,y,z) | 朝向 |
|---|---|---|
| CONTROLLER (`K`) | (3,0,6) | S |
| ITEM_IN (`IN`) | (0,0,6) | S |
| ITEM_OUT (`OUT`) | (6,0,6) | S |
| FLUID_IN | (0,0,3) | W |
| FLUID_OUT | (6,0,4) | E |
| FE | (6,0,1) | E |
| STRESS | (3,0,0) | N |

**y=0 布局**

```
z=0 . . pd STRESS:N pd . .
z=1 . ft:S pd pd pd ft:W FE:E
z=2 pd pd pd pd pd pd pd
z=3 FLUID_IN:W . pd pd pd . pd
z=4 pd pd pd pd pd pd FLUID_OUT:E
z=5 dz:steel ft:E pd pd pd ft:N dz:steel
z=6 IN:S ft:E dz:steel K:S dz:steel ft:N OUT:S
```

- 用到的 kit token：`FE:E`、`FLUID_IN:W`、`FLUID_OUT:E`、`IN:S`、`K:S`、`OUT:S`、`STRESS:N`、`bp:S`、`dz:steel`×4、`mp:N`。
- 饰面/色板：工业藏青/深钢蓝灰 + 骨白（`porcelain`）；`border_pal="porcelain"`；点缀热橙（`rb` 夹套带/fire mouth）+ 冷青（`cd` 冷凝器领圈）+ 塔顶 `vt` 2×2 品红气芯。
- 专属件 16 件（`pd/ft` 带 `shape_boxes`）：

| token | pid | 中文名 | 英文名 | facing / border_pal | 拼形 shape_boxes |
|---|---|---|---|---|---|
| `pd` | `vd_plinth` | 阶梯厚台座 | Stepped Plinth | none / porcelain | 是 |
| `ft` | `vd_foot` | 切角墩座 | Chamfered Foot Pier | 4 / porcelain | 是 |
| `bs` | `vd_base_skirt` | 塔基裙座 | Tower Base Skirt | none / porcelain | — |
| `rb` | `vd_reboiler` | 再沸器 | Reboiler | none / porcelain | — |
| `tc` | `vd_tray_column` | 塔板柱 | Tray Column Section | none / porcelain | — |
| `mn` | `vd_manway_section` | 人孔盖板段 | Manway Section | none / porcelain | — |
| `fs` | `vd_feed_preheater` | 进料预热段 | Feed Preheater | none / porcelain | — |
| `cd` | `vd_condenser` | 塔顶冷凝器 | Overhead Condenser | none / porcelain | — |
| `rf` | `vd_reflux` | 回流分配器 | Reflux Distributor | none / porcelain | — |
| `rd` | `vd_reflux_drum` | 回流罐 | Reflux Drum | none / porcelain | — |
| `vh` | `vd_top_hood` | 塔顶帽 | Top Hood | none / porcelain | — |
| `vt` | `vd_vent` | 放空呼吸帽 | Vent Stack | none / porcelain | — |
| `lc` | `vd_ladder` | 笼式爬梯 | Caged Access Ladder | none / porcelain | — |
| `pl` | `vd_platform` | 检修平台 | Maintenance Platform | 4 / porcelain | — |
| `rp` | `vd_feed_riser` | 进料立管 | Feed Riser | none / porcelain | — |
| `re` | `vd_feed_elbow` | 进料弯头 | Feed Elbow | none / porcelain | — |


### 6.4 `bedrock_foundry`（基岩合金熔铸炉，13×5×6，102 格）

**roles（7）与端口**

| 角色 | 坐标 (x,y,z) | 朝向 |
|---|---|---|
| ITEM_IN | (0,0,4) | S |
| CONTROLLER | (6,0,4) | S |
| ITEM_OUT | (12,0,3) | E |
| FE | (0,0,2) | W |
| STRESS | (12,0,1) | E |
| FLUID_IN | (3,0,0) | N |
| FLUID_OUT | (0,0,0) | N |

**y=0 布局**（x 0..12，z 0..4）

```
z=0 FLUID_OUT:N ft pl FLUID_IN:N pl pl pl ft . . . . .
z=1 pl pl pl pl pl . . . . . . . STRESS:E
z=2 FE:W pl pl pl pl ft pl pl pl ft . ft ft
z=3 ft dz:brick ft . . . ft pl pl ft . dz:brick OUT:E
z=4 IN:S dz:brick . . . . K:S . . . . dz:brick dz:brick
```

- 用到的 kit token：`FE:W`、`FLUID_IN:N`、`FLUID_OUT:N`、`IN:S`、`K:S`、`OUT:E`、`STRESS:E`、`bp:S`、`dz:brick`×5、`kj:brick`×1、`ld`、`rg:S`、`yb:S`、`zf:S`。
- 饰面/色板：耐火砖红（`brick`）+ 铸铁灰（`dark`）；`border_pal` 为 `brick` / `dark`；点缀熔融金橙 + 基岩合金紫钢。
- 专属件 16 件（`pl/ft` 带 `shape_boxes`；`ft` border_pal dark）：

| token | pid | 中文名 | 英文名 | facing / border_pal | 拼形 shape_boxes |
|---|---|---|---|---|---|
| `he` | `bf_heater` | 感应加热底座 | Induction Heater Bed | none / brick | — |
| `mh` | `bf_melt_hearth` | 熔池炉膛 | Melt Hearth | none / brick | — |
| `th` | `bf_tap_hole` | 炉门 / 扒渣口 | Furnace Tap Door | none / brick | — |
| `fs` | `bf_flue_stack` | 烟囱筒 | Flue Stack | none / brick | — |
| `fc` | `bf_flue_crown` | 烟囱帽 | Flue Crown | none / brick | — |
| `ic` | `bf_infusion_chamber` | 浸渍腔体 | Infusion Chamber | none / brick | — |
| `ih` | `bf_infusion_hatch` | 浸渍腔检修盖板 | Infusion Access Hatch | none / brick | — |
| `vl` | `bf_vacuum_lock` | 真空进料锁 | Vacuum Charge Lock | none / brick | — |
| `ln` | `bf_launder` | 熔液流槽 | Molten Launder | none / brick | — |
| `ps` | `bf_pour_spout` | 浇注口 | Pouring Spout | none / brick | — |
| `mt` | `bf_mold_tray` | 基岩合金锭模盘 | Bedrock Alloy Mold Tray | none / dark | — |
| `pm` | `bf_pour_mold` | 浇注热模 | Pouring Mold | none / dark | — |
| `rt` | `bf_runout_table` | 出锭冷床 | Runout Cooling Table | none / dark | — |
| `dt` | `bf_distillate_tank` | 双馏分储罐 | Distillate Feed Tanks | none / brick | — |
| `pl` | `bf_plinth` | 耐火砖拼形台座 | Firebrick Modular Base | none / brick | 是 |
| `ft` | `bf_foot` | 铸铁拼形墩座 | Cast-Iron Modular Foot | none / dark | 是 |

### 6.5 `spatial_compressor`（空间压缩工厂，11×9×7，176 格）

**roles（6）与端口**

| 角色 | 坐标 (x,y,z) | 朝向 |
|---|---|---|
| CONTROLLER | (5,0,8) | S |
| ITEM_IN | (1,0,8) | S |
| ITEM_OUT | (9,0,8) | S |
| FLUID_IN | (0,0,3) | W |
| FE | (10,0,3) | E |
| STRESS | (5,0,0) | N |

**y=0 布局**（x 0..10，z 0..8）

```
z=0 sc_foot . . . . STRESS:N . . . . sc_foot
z=1 sc_foot . . sc_plinth sc_plinth sc_foot sc_plinth sc_plinth . . sc_foot
z=2 sc_foot . sc_plinth sc_plinth sc_plinth sc_plinth sc_plinth sc_plinth sc_plinth . sc_foot
z=3 FLUID_IN:W sc_plinth sc_plinth sc_plinth sc_plinth sc_plinth sc_plinth sc_plinth sc_plinth sc_foot FE:E
z=4 . . sc_plinth sc_plinth sc_plinth sc_plinth sc_plinth sc_plinth sc_plinth . .
z=5 . . sc_plinth sc_plinth sc_plinth sc_plinth sc_plinth sc_plinth sc_plinth . .
z=6 . . sc_plinth sc_plinth sc_plinth sc_plinth sc_plinth sc_plinth sc_plinth . .
z=7 dz:steel sc_plinth sc_foot sc_plinth sc_plinth sc_plinth sc_plinth sc_plinth sc_foot sc_plinth dz:steel
z=8 sc_foot IN:S sc_plinth sc_plinth sc_plinth K:S sc_plinth sc_plinth sc_plinth OUT:S sc_foot
```

- 用到的 kit token：`FE:E`、`FLUID_IN:W`、`IN:S`、`K:S`、`OUT:S`、`STRESS:N`、`dy:W`、`dz:steel`×2、`kj:porcelain`×4、`lq`、`mp:S`、`rg:S`、`zf:S`。
- 饰面/色板：冷轧钢灰 + `kj:porcelain` 4 格；`border_pal="coldsteel"`；点缀冷青折叠环。
- 专属件 15 件（`sc_plinth/sc_foot` 带 `shape_boxes`）：

| token | pid | 中文名 | 英文名 | facing / border_pal | 拼形 shape_boxes |
|---|---|---|---|---|---|
| `sc_wall` | `v5s_sc_compression_chamber` | 压缩腔壳 | Compression Chamber Hull | none / coldsteel | — |
| `sc_hatch` | `v5s_sc_hatch` | 压紧检修门 | Clamped Access Hatch | none / coldsteel | — |
| `sc_sink` | `v5s_sc_sink` | 场能回流散热门 | Field Return Radiator Door | none / coldsteel | — |
| `sc_ring` | `v5s_sc_fold_ring` | 折叠场环段 | Fold Field Ring Segment | 4 / coldsteel | — |
| `sc_corner` | `v5s_sc_fold_corner` | 折叠场环转角 | Fold Field Ring Corner | 4 / coldsteel | — |
| `sc_pylon` | `v5s_sc_pylon` | 场环立柱 | Fold Ring Pylon | none / coldsteel | — |
| `sc_cap` | `v5s_sc_cap` | 压缩腔顶盖 | Chamber Cap | 4 / coldsteel | — |
| `sc_ram` | `v5s_sc_ram` | 压缩冲头 | Compression Ram | none / coldsteel | — |
| `sc_crown` | `v5s_sc_crown` | 场聚焦冠 | Field Focus Crown | none / coldsteel | — |
| `sc_field` | `v5s_sc_field_bank` | 场能电容柜 | Field Capacitor Bank | none / coldsteel | — |
| `sc_duct` | `v5s_sc_conduit` | 场能导管 | Field Conduit | 4 / coldsteel | — |
| `sc_dock` | `v5s_sc_cargo_dock` | 货物装料台 | Cargo Loading Dock | 4 / coldsteel | — |
| `sc_inject` | `v5s_sc_injector` | 龙息注入器 | Dragon Breath Injector | 4 / coldsteel | — |
| `sc_plinth` | `v5s_sc_plinth` | 阶梯厚台座 | Stepped Plinth | none / coldsteel | 是 |
| `sc_foot` | `v5s_sc_foot` | 基座墩座 | Chamfered Pier Foot | none / coldsteel | 是 |

### 6.6 `bedrock_forge`（基岩合金锻造台，9×7×6，93 格）

**roles（5）与端口**

| 角色 | 坐标 (x,y,z) | 朝向 |
|---|---|---|
| CONTROLLER (`K`) | (4,0,6) | S |
| ITEM_IN (`IN`) | (0,0,6) | S |
| ITEM_OUT (`OUT`) | (8,0,6) | S |
| FE | (0,0,3) | W |
| STRESS | (8,0,3) | E |

**y=0 布局**（x 0..8，z 0..6）

```
z=0 ft ft ft . . . ft ft .
z=1 ft ft ft . . . ft ft .
z=2 . . ft pd pd pd pd pd ft
z=3 FE:W pd pd pd pd pd pd pd STRESS:E
z=4 ft pd pd pd pd pd pd ft .
z=5 ft ft pd pd pd pd pd ft ft
z=6 IN:S dz:steel dz:steel dz:steel K:S dz:steel dz:steel dz:steel OUT:S
```

- 用到的 kit token：`FE:W`、`STRESS:E`、`IN:S`、`K:S`、`OUT:S`、`dz:steel`×6。
- 饰面/色板：铸铁黑 / 深炭褐（`belt`）+ 巨风箱橄榄灰（`olive`）；`border_pal` 为 `belt` / `olive`；点缀熔火橙 + 淬火水蓝 + 电光靛蓝（小面积）。
- 专属件 16 件（`pd/ft` 带 `shape_boxes`）：

| token | pid | 中文名 | 英文名 | facing / border_pal | 拼形 shape_boxes |
|---|---|---|---|---|---|
| `fh` | `bfg_hearth` | 锻炉炉体 | Forge Hearth Block | none / belt | — |
| `mo` | `bfg_mouth` | 炉火口 | Forge Fire Mouth | none / belt | — |
| `hd` | `bfg_hood` | 排烟罩 | Smoke Hood | none / belt | — |
| `cm` | `bfg_chimney` | 烟囱 | Forge Chimney | none / belt | — |
| `bl` | `bfg_bellows` | 巨风箱 | Giant Bellows | none / olive | — |
| `pl` | `bfg_plinth` | 基岩砧座 | Bedrock Anvil Plinth | none / belt | — |
| `an` | `bfg_anvil` | 重砧 | Great Anvil | none / belt | — |
| `fr` | `bfg_frame` | 锤架立柱 | Hammer Frame Column | none / belt | — |
| `bm` | `bfg_beam` | 吊锤横梁 | Hammer Gantry Beam | none / belt | — |
| `hm` | `bfg_hammer` | 落锤 | Drop Hammer | none / belt | — |
| `st` | `bfg_stock` | 料架 | Stock Rack | none / belt | — |
| `tr` | `bfg_rack` | 工装架 | Tool Rack | none / belt | — |
| `qu` | `bfg_quench` | 淬火槽 | Quench Tank | none / belt | — |
| `ar` | `bfg_armor` | 护甲陈列台 | Armor Display Stand | none / belt | — |
| `pd` | `bfg_dais` | 阶梯厚台座 | Stepped Cast-Iron Dais | none / belt | 是 |
| `ft` | `bfg_foot` | 切角墩座 | Chamfered Pier Foot | none / belt | 是 |

### 6.7 专属件 pid 唯一性与前缀检查（实装必读）

- 92 个 pid **全局唯一**（无重名）；且与现有 `ModV5Blocks` 的 131 个 `v5s_*` 无碰撞（raw pid、`v5s_`+pid、去前缀后比较均无交集）。
- 92 个 token 与 `_shared/kit.py` 的 19 个通用 token 及保留字（`K IN OUT FE STRESS GAS FLUID_IN FLUID_OUT HEAT GC .`）**均不冲突**（机器内 token 唯一；不同机器 token 可复用）。
- ⚠️ **pid 前缀不统一**：29 个已有 `v5s_` 前缀（aggregation_field 14 个 `v5s_as_*`；spatial_compressor 15 个 `v5s_sc_*`）；63 个无前缀（`bfg_*` 16、`bf_*` 16、`mr_*` 15、`vd_*` 16）。
  - 现有 `工具/gen_v5_blocks_assets.py` 规则是 `bid = "v5s_" + pid`（并支持重名时 `v5s_<mid>_<pid>`）；若直接复用会把已带前缀的 pid 变成 `v5s_v5s_as_chamber`。
  - 建议实装统一：`block_id = pid if pid.startswith("v5s_") else "v5s_" + pid`（或先把 29 个 pid 去前缀）；若并入 v5 家族，`EXPECTED_SPECIAL` 131→223、`EXPECTED_TOTAL` 166→258（需确认是否同一注册器）。
- 带 `shape_boxes` 的 12 件（邻接自动拼形）：`v5s_as_plinth`/`v5s_as_foot`、`bfg_dais`/`bfg_foot`、`bf_plinth`/`bf_foot`、`mr_plinth`/`mr_foot`、`v5s_sc_plinth`/`v5s_sc_foot`、`vd_plinth`/`vd_foot`；每件需 `interior/edge/corner/strip/end/single` 6 形状与 `tex(shape)`（实装方块模型/方块状态需确认如何承载形状变体）。
- `vd_foot` 在 parts.py 中 `facing="4"`（设计说明基座件 facing=none 为通用口径；实装按 parts.py 原值）。

### 6.8 资产 / 实装清单（本次新建）

| 类别 | 对象 | 新建文件/注册 |
|---|---|---|
| 物品（6） | `tungsten_carbide`、`re_grain_refiner`、`hard_phase_blend`、`artificial_bedrock`、`nd_laser_rod`、`artificial_nether_star` | ModItems/新注册类 6 项；6 张 16×16 贴图（2 张从 `预览/材料` 返工 + 4 张新画）；6 item model；zh/en lang；创造栏追加 |
| 流体（5） | `liquid_netherite`、`bionic_dragon_breath`、`void_star_distillate`、`void_breath_distillate`、`void_residue` | ModFluids 5 只（FLUID_TYPES/FLUIDS/FLUID_BLOCKS/CLIENT_TYPES/props）；5 桶 item；每只 still/flow 16×16 + `.mcmeta` + blockstate + block model + 桶贴图/模型；zh/en lang（fluid_type/block/item bucket） |
| 专属件（92） | 见 §6.1~6.6 | 92 个 `v5s_*` 方块（注册 IDS/CONNECTED/FACING、blockstate、方块模型、6 面贴图、item model、loot、craft、lang）；生成器需扩展（旧设计「21 件」作废） |
| 中控台（6） | `machine_console_<6 mid>` | 6 方块 + 6 BlockItem；blockstate 12 变体（复用 neutral/clean/steel 模型）；item model；loot；pickaxe tag；lang；6 条 craft 配方 |
| 蓝图（6） | 见 §6.0 蓝图列 | 6 张 `*蓝图.nbt` 进 `assets/unit_operations/schematics/`；`BlueprintInstaller.BLUEPRINTS` 追加 6 行（43→49）；生成器解析 `WonderMachineSpecs.java` |
| 机器规格 / 注册 | 6 台奇观 | `WonderMachineSpecs.java`（6 台，布局来自 §6；尺寸/roles/ports/y=0 见上）；`GasMachineBalance.KNOWN_MACHINES` 15→21、常量 + `machineIdForBlockPath`/反查 + 进/出液罐配置；`ModGasMachines` 追加 6 中控台（BE 列表 15→21）；`ModBlockCapabilities` 区分 FLUID_IN/OUT；`GasMachineBlockEntity` 补 `fluidOutputs` 出液罐/出液口、1~2 进液罐/1~2 出液罐（当前 `INPUT_FLUID_TANKS=1`、`fluidOutputs` 被 `runtimeValid` 拒） |
| 配方数据 | 40 新 + 2 删 | `recipe/` 下 34 条 UO 配方（30 `machine_recipe` + 3 `chemistry_pool` + 1 `process_station`）+ 6 条中控台 craft；删除 `fab_chem_bedrock_alloy.json`、`fab_craft_bedrock_alloy_block.json` |
| 研究树 | 6 节点 / 6 门禁迁移 | `research_tree_data.py` + `gen_research_tree.py`（见 §5.3）→ 重新生成 `research_tree.json`；`ResearchUiLayout.NODE_COUNT` 43→49；`UnitOperationsSelfTest` 硬编码同步 |
| 手册 / JEI / 语言 | 6 台 | `ManualScreen.MACHINE_KEYS`、`ManualLayout.MACHINE_CONTENT_KEYS` 加 6 页；`gui.unit_operations.manual.machine.<mid>`；6 条 JEI 信息页；6 节点 zh/en 文案；6 中控台/流体/物品 lang |
| 其他 | 可达性/审计 | `reachability.py` 解析 `WonderMachineSpecs.java`；`audit` / `check_energy_sink.py` / `check_lang_keys.py` / 自测硬数更新 |

---

## 7. 矛盾点 / 待确认（实装前必须核对）

1. **`nd_laser_rod` vs `laser_glass_rod`**：
   - `index.html` 配方表/资产表、`gen_preview.py`（`NEW_ITEMS`、`RECIPES`、`NEW_ZH`）全部用 **`nd_laser_rod`**；配方 `pull_nd_laser_rod`。
   - `memory/mc-unit-operations-bedrock-alloy-design.md` 第 42 行写 `laser_glass_rod`（旧稿残余）。
   - 建议采用 **`nd_laser_rod`**（与修订第 2 版 HTML + 生成器一致），待实装确认。
2. **`sinter_hard_phase_blend` vs `sinter_hard_phase`**：
   - HTML / `gen_preview.py` 用 **`sinter_hard_phase_blend`**；memory 设计稿第 33 行写 `sinter_hard_phase`（旧名）。
   - 采用 `sinter_hard_phase_blend`。
3. **`fused_silica` 是否新物品**：memory 设计稿写「熔融石英（新物品）」，但盘上 `uo:fused_silica` 已存在（ModFabItems，既有 `fab_fused_silica`）；HTML 的 6 件新物品也不含它。→ **复用 `uo:fused_silica`，不新建**。
4. **机器尺寸 / 端口 / 专属件数新旧并存**：
   - HTML §六及 `gen_preview.py` 的 `MACHINES` 仍是旧稿：`aggregation_field` 5×5×5、`molecular_reassembler` 5×5×5、`void_distillation_tower` 5×6×5、`bedrock_foundry` 7×4×4、`spatial_compressor` 7×4×4、`bedrock_forge` 5×4×4；端口坐标多为 `(0,0,4)` 等旧坐标；专属件只列 21 件旧件名。
   - `预览/终局奇观-20261228/_work/*` ROUND10/11 最终稿：9×9×9、9×9×7、7×7×13、13×5×6、11×9×7、9×7×6；92 件专属件；端口/布局见 §6。
   - 以最终稿为准；HTML 与 memory 里的尺寸/「21 件 v5s 专属件 ≈570 文件」需视为过时。英文名也有差异：最终稿 machine.json 用 `Aggregation Field / Bedrock Foundry / Spatial Compressor / Bedrock Forge`，HTML/gen_preview 用 `Super-Solid Aggregation Field / Bedrock Alloy Foundry / Spatial Compression Factory / Bedrock Alloy Forge`，文案需统一。
5. **分子重组仪缺 `FLUID_IN` 口**：
   - 最终稿 `machine.json` roles = `[ITEM_IN, ITEM_OUT, GAS, FE, STRESS, CONTROLLER]`，design.md 端口表也只有 GAS，无 `FLUID_IN`。
   - HTML / gen_preview 明确写「FLUID_IN 口 2 只进液罐供点石成金 / 铱（星馏分 + 息馏分）」；`reassemble_gold` / `reassemble_iridium` 输入两种液体。
   - **待确认**：需在最终稿布局补 FLUID_IN 口（并定坐标/朝向），或确认该机由 GAS/其他端口接受液体（不建议）。
6. **单液口 vs 双罐/双出液**：
   - `void_distillation_tower` 最终稿只有一个 `FLUID_OUT` (6,0,4)E，但 `distill_void_star`/`distill_bionic_breath` 同时产出「馏分 + 釜残」两种液体（HTML 写 FLUID_OUT 2 只出液罐各 4000 mB）。
   - `bedrock_foundry` 最终稿只有一个 `FLUID_IN` (3,0,0)N、一个 `FLUID_OUT` (0,0,0)N；`cast_bedrock_alloy` 要星馏分 500 + 息馏分 500（HTML 写 FLUID_IN 2 只进液罐、FLUID_OUT 2 只出液罐）；最终布局有 `dt` 双馏分储罐 4 格。
   - **待确认**：单端口是否在 BE 内部分接 2 只罐（若 BE 按配方/机种分配 2 只罐可能可行），或需增补端口/改端口表；否则 `FLUID_OUT` 双出液与 `FLUID_IN` 双进液无法按坐标实现。
7. **研究树基线数字**：
   - HTML/设计稿写「44 节点 / 297 门禁 → 50 节点 / 336 门禁 / 691 配方 / 149 边」；页脚自述读时是「653 配方、296 门禁」；当前盘上实际是 **673 配方 / 286 门禁 / 44 节点 / 125 边**。
   - 按当前盘上 + 本次增删推得 **50 节点 / 326 门禁 / 711 配方 / 149 边**；`(gated, uo, console, chip)` = `(326, 277, 40, 9)`（当前 `(286, 244, 34, 8)` + 新 34 UO + 6 中控台 − 1 删 `fab_chem_bedrock_alloy` + 1 `bedrock_gold_composite`；其中 2 条 CHIP_APPS 只迁移不改总数）。实装时以重跑 `gen_research_tree.py` 输出为准。
   - 另：新节点最长深度从 14 推到 19（链 super/molecular→void→foundry→spatial→forge）；HTML 未提，UI 布局/自测 `maxCol`、`laneSlots` 等需实测确认。
8. **节点/机器 `desc` 文案仍写旧尺寸**：`index.html` / `gen_preview.py` `NEW_NODES.desc` 仍写 5×5×5 / 5×6×5 / 7×4×4 / 5×4×4；实装 `research_node.*.desc` 时应改为 §6 最终尺寸或明确沿用旧文案。
9. **`stateDefinition` / BE 风险（HTML §十）**：当前 `GasMachineBlockEntity` 拒 `fluidOutputs`、`INPUT_FLUID_TANKS=1`、物品 4 进/4 出；6 台奇观需要输出流体（熔铸炉、虚空蒸馏塔、聚合场/分子重组仪液体进料）+ 2 进液罐/2 出液罐，且 `ModBlockCapabilities` 要区分 FLUID_IN/FLUID_OUT。属实装关键风险（非数据矛盾）。
10. **`preview 材料` 旧美术**：3 只旧流体（liquid_netherite / liquid_nether_star / dragon_breath_concentrate）8~9 色、亮部 255、flow 占位，必须按新名重画；2 件旧物品稿（tungsten_carbide / artificial_bedrock）可用但要按 v5 口径复核。
11. **`vd_foot` facing**：parts.py 为 `facing="4"`，ROUND10 通用说明基座件 `facing=none`；以及 `molecular_reassembler` 的 `border_pal="cream"`（kit 的 FINISHES 为 porcelain/olive/steel/graphite/brick，但 `v4_textures_v5.PAL` 仍有 `cream` 别名）；实装按 parts.py 原值并确认渲染/资源生成器支持。
12. **配方 id 的 `minecraft:dragon_breath` / `minecraft:nether_star` / `minecraft:glass_bottle`**：按原版 id 书写；`distill_vanilla_breath_emergency` 同时产出物品玻璃瓶与两种流体，`machine_recipe` 的 `outputs` 支持 items+fluids 混合（schema 上可行，BE 需支持）。
13. **`sinter_hard_phase_blend` 4 种物品输入**：机器只有 4 个物品进槽（当前 GasMachine BlockEntity 4 进/4 出）；占满 4 槽，不能加第 5 种；实装需保持 item_inputs 数为 4（现有 `metal_superalloy_ingot` 有 4 种输入，先例已存在）。
14. **`process_station` 无 count 字段**：`pull_nd_laser_rod` 的熔融石英×2 必须写两条相同 ingredient；`result_count` 默认 1；subject 首条为氧化钕（若直拉工位要求其他 subject 需调整顺序）。

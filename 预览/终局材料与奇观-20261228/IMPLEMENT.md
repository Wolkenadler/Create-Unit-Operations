# 终局材料与奇观 · 实装总纲（2026-12-28 · 拍板基线 Q1~Q20，不做加码 A~E）

> 数据真值：`预览/终局材料与奇观-20261228/impl_data.md`（640 行，逐项精确表）。
> 机器最终稿真值：`预览/终局奇观-20261228/_work/<mid>/{machine.json,parts.py,design.md}`（ROUND10/11 后状态；molecular_reassembler 已补 FLUID_IN:E (8,0,5) + dz:porcelain (8,0,4)）。
> 工程根：`C:\Users\ROG\Desktop\机械动力：工法`。基线 HEAD `72f4f135`（src 干净；只有 `工具/gen_machine_gui_preview.py` 有未提交改动，勿动）。
> 规则：不改 `memory/`、预览设计稿（除注明）、git 不 commit（主 agent 最后处理）；生成器必须幂等；改完跑各自的校验脚本；如改共享 lang（zh_cn.json/en_us.json）务必「重新读 → 只追加缺失键 → 立即写回」，避免并发覆盖（写前读、写后 json.load 自检，发现丢键重试合并）。

## 全局定案（解决 impl_data §7 的矛盾）

1. **新物品 id（6）**：`tungsten_carbide`（碳化钨）、`re_grain_refiner`（稀土晶粒细化剂）、`hard_phase_blend`（硬质相复合粉）、`artificial_bedrock`（人工基岩）、`nd_laser_rod`（掺钕激光玻璃棒）、`artificial_nether_star`（人工下界之星）。`fused_silica` 复用既有物品。
2. **新流体 id（5，均带桶）**：`liquid_netherite`（液态下界合金）、`bionic_dragon_breath`（仿生龙息）、`void_star_distillate`（虚空星馏分）、`void_breath_distillate`（虚空息馏分）、`void_residue`（虚空釜残）。
3. **配方 id**：全部照 `impl_data.md` §4（`sinter_hard_phase_blend` 采用 HTML 名；30 条 `machine_recipe` + 3 条化学池 + 1 条 process_station crystal + 6 条中控台 craft；删 `fab_chem_bedrock_alloy.json`、`fab_craft_bedrock_alloy_block.json`）。总配方 673 → 711。
4. **6 台奇观机器**：id `aggregation_field` / `molecular_reassembler` / `void_distillation_tower` / `bedrock_foundry` / `spatial_compressor` / `bedrock_forge`；中控台 `machine_console_<mid>`；布局/端口/专属件全部以最终稿 `预览/终局奇观-20261228/_work/<mid>/{machine.json,parts.py}` 为准（尺寸、端口坐标、92 个 v5s 专属件、kit 件、dz 等）。
   - 英文名用 machine.json 的 `en` 字段；中文名同 `zh`。
   - 分子重组仪最终稿新增 `FLUID_IN` 口 `(8,0,5)` 朝 E（已写入预览 machine.json；layout y=0 亦补 `dz:porcelain` 于 (8,0,4)）。
   - 液口语义：所有 `FLUID_IN`/`FLUID_OUT` 端口各只有一个方块格，但 BE 内部支持**2 只进液罐 + 2 只出液罐**（各 4000 mB；单口同时接这组罐，按流体种类自动分罐）。气体沿用现有 2 进/2 出罐（4000 mB）。
5. **92 个 v5s 专属件**（6 台），`v5s_` id 规则：pid 已以 `v5s_` 开头的直接作为 `v5s_<...>`（不要双前缀），否则加前缀 `v5s_`；全局唯一且与现有 131 件无碰撞。总 v5s 131 → 223；总 v5 166 → 258。12 个基座件带 `shape_boxes`（6 canonical 形状 + 自动旋转）按预览 `_shared/render.py` 的 `SHAPE_MASKS / SP_ROT_FACE / tex_sp` 语义实装成新方块类与 blockstate/models（由 conn 六布尔推导形状+旋转）。
6. **中控台**：沿用 `GasMachineConsoleBlock` + `machine_console_<mid>` 注册（`ModGasMachines`），资产沿用 `gen_metallurgy_console_assets.py` 的写法（复用 neutral/clean/steel 模型）。中控台合成配方照 `impl_data.md` §4.6。
7. **研究树**：+6 节点（全部 P4 r6 metal，前置 tier_1um），CHIP_APPS 3 条改归 `bedrock_forge`；`gen_research_tree.py` 断言改 `(326, 277, 40, 9)`；`ResearchUiLayout.NODE_COUNT` 43→49；目标 50 节点 / 49 可研 / 326 门禁 / 711 配方 / 149 边；生成后以脚本实际输出为准并更新所有硬编码。
8. **蓝图**：6 张 `中文名蓝图.nbt`（超固态物质聚合场蓝图 / 分子重组仪蓝图 / 虚空蒸馏塔蓝图 / 基岩合金熔铸炉蓝图 / 空间压缩工厂蓝图 / 基岩合金锻造台蓝图），`BlueprintInstaller.BLUEPRINTS` 43→49；`reachability.py parse_machine_shells` 加入 `EndgameMachineSpecs.java`。
9. **手册**：新增 1 页《终局材料与奇观》（第 23 页，总 22→23 页）概览 6 台机器 + 材料链（不逐台拆 6 页，控制改动面；文案 zh/en 键齐全）。JEI：6 中控台信息页 + 催化器；新物品/流体按既有 JEI 分类自动出现。
10. **GUI**：先保证功能正确（`GasMachineScreen/Menu` 扩多液罐显示），再由 GUI 子 agent 做 6 台定制面板（静态美术可取自 `预览/终局奇观GUI-20261228/_work/<mid>/panel.json` 的 canvas ops + 运行/停机/动画思路，运行时动态区用真实 BE 数据覆写）。

## 子任务分工（文件所有权，避免互相踩）

### WP-A 材料链 P1（新物品/流体/现有机器配方）
- 新增 `bootstrap/ModEndgameItems.java`（或扩展既有注册器，注意 `UnitOperations.java` 注册顺序）；桶物品；`fluid/ModFluids.java` 加 5 只流体 + 方块；`Item` properties/creative tab。
- 资产生成脚本（新建如 `工具/gen_endgame_items_fluids.py`，幂等，写 item 贴图/模型、流体 still/flow 贴图、fluid block 模型/blockstate/loot、桶模型、lang zh/en）。
- 配方：`make_re_grain_refiner`、`bionic_dragon_breath`、`void_residue_recycle`（chemistry_pool）；`pull_nd_laser_rod`（process_station crystal）；`sinter_tungsten_carbide`、`sinter_hard_phase_blend`（sintering_furnace）；`metal_iridium_reduce`（vacuum_arc_furnace）。删除两条旧 fab 配方并同步 `工具/gen_fab_recipes.py`。
- 不改：GasMachine*/ModV5Blocks/v5 生成器/research_tree/Manual/JEI/SelfTest。
- 自检：`python 工具/check_fab_recipes.py` 等可用（若依赖其他未落地项可暂缺）。

### WP-B 92 件 v5s 资产 + 自动拼形方块
- 扩展 `工具/v5_textures.py`（SPECIAL_BASES 加入 `预览/终局奇观-20261228/_work`；`sp_raw_faces/sp_face` 支持 shape/rot，按 `_shared/render.py` 同口径）、`gen_v5_blocks_assets.py`、`gen_v5_shapes.py`、`gen_v5_recipes.py`（为 92 件各生成 `craft_v5s_*` 配方：按机器主题材料，幂等；量级合理，单件 1~4 个常见材料，整机不夸张）。
- `ModV5Blocks.java`：IDS 166→258、CONNECTED_IDS/FACING_IDS/新 shape 件 id 列表、`createBlock` 分派；新增方块类（如 `V5SpecialShapeBlock`，继承 V5ConnectedBlock/V5FacingConnectedBlock；conn 属性由同 id 邻格更新；shape/rot 由 conn 布尔推导；碰撞/选择框按 shape/rot 取 V5Shapes 旋转盒）；`V5Shapes.java` 由 `gen_v5_shapes.py` 生成（含 12 件 shape_boxes 6 形状盒表与旋转）。
- 生成 92 件贴图/模型/blockstate（shape 件按 conn mask 状态映射到旋转后的模型与旋转/镜像贴图，语义与预览 render 一致：等价总旋转 = shape_rot + facing；模型/贴图命名规则与生成器保持一致）、loot、lang；保证 `check_blockstates / check_model_solid --all / check_model_faces / check_model_uv / check_variant_continuity / check_lang_keys`（后者需全量完成后再过）。
- 不改：GasMachine*/ModItems/ModFluids/研究树/手册/JEI/SelfTest/其它生成器。

### WP-C 6 台机器核心（注册/规格/BE/配方/蓝图/中控台资产）
- `GasMachineBalance`：6 个机器 id / console 常量、KNOWN_MACHINES、映射；`ModGasMachines`：6 中控台 block+item+BE 数组+ALL；`EndgameMachineSpecs.java`（新，6 台 MachineSpec，数据读预览 machine.json；可手写或加生成器）+ `MachineSpecs` 注册（数量 40→46）。
- `GasMachineBlockEntity` + `GasMachineBalance` + `ModBlockCapabilities` + `GasMachineMenu/Screen`（数据槽）：
  - `INPUT_FLUID_TANKS` 1→2；新增 `FluidTank[] outputFluid`（2 罐，4000 mB）与 `planFluidOutputs/placeFluid`（参考 planGasOutputs）；`runtimeValid` 放行有 FLUID_OUT 口的机器；`tryDeliver`/`canFitOutputsForRecipe`/`FluidPortHandler`（fill 只进输入、drain 只出输出）；存档/读档；`DATA_*` 偏移与 `GasMachineMenu`/`GasMachineScreen`（显示 2 进 + 2 出液体罐、gas 不变）；`acceptsFluid` 只看输入需求；容量/同步/客户端镜像同步。注意既有 `leaching_vat` 双液配方也随之可用。
- 6 台机器配方 JSON（30 条 machine_recipe，照 `impl_data.md §4.2`；`heat` 写法按现有 schema：高温用既有取值如 `"high"`/`"heated"` 请按盘上现有例子核对）；6 条中控台 craft（§4.6）；6 中控台资产（blockstate/models/lang/loot/pickaxe tag，写一个生成器如 `gen_endgame_console_assets.py`）。
- 蓝图：扩展 `gen_blueprint_gas.py`（或新建 `gen_blueprint_endgame.py`）读 EndgameMachineSpecs 生成 6 张 `schematics/<中文名>蓝图.nbt`；`BlueprintInstaller.BLUEPRINTS` +6；`audit_recipes_20261227/reachability.py parse_machine_shells` 加 `EndgameMachineSpecs.java`。
- 不改：ModV5Blocks/v5 生成器（WP-B）、ModItems/ModFluids（WP-A）、research_tree/Manual/JEI/SelfTest（WP-E）。

### WP-D GUI 定制（待 WP-C 完成数据槽后）
- 6 台定制面板 Screen（按 machineId 选择）；静态美术可用生成器把 `panel.json` canvas ops 转 Java 数据（类似 `gen_machine_gui_art.py`/`StationGuiArt.java`），运行时叠真实槽位/液罐/气体/能量/应力/进度/状态；`ClientSetup` 注册；保持原版物品栏。

### WP-E 研究树/手册/JEI/创造页/自测/审计（待 A/B/C 完成）
- `research_tree_data.py` + `gen_research_tree.py`（6 新节点、CHIP_APPS 迁移、门禁/统计断言新值、`ResearchUiLayout.NODE_COUNT`）；`research_tree.json`。
- `ManualLayout.java`/`ManualScreen.java` 新增 1 页 + lang；
- `UnitOperationsJeiPlugin`：6 中控台信息与催化剂；新物品/流体 tooltip/info 如需要；
- 创造页确认新物品/流体/方块/中控台都进对应页；
- `UnitOperationsSelfTest.java` 全部硬编码统计更新（配方数 711、模型/blockstate 数按生成器实际、蓝图 49、MachineSpecs 46、v5s 223/总 258、研究树 50/49/326/711/149、化学池/机器 recipe 计数、手册 23 页等）；F7 组旧配方断言改新配方；新增一组「终局材料与奇观」断言；
- 全套检查：`check_lang_keys`、`check_blockstates`、`check_model_solid --all`、`check_model_faces`、`check_model_uv`、`check_variant_continuity`、`check_blueprint_installer`、`check_fab_recipes`、`check_design84_recipes`、`audit.py`、`reachability.py`、`gen_research_tree.py`；
- 主 agent 最终 `bash 工具/构建并自证.sh` 到 0 失败 + `check_src_jar_sync.py` + 部署。

## 生成顺序（最终集成）
`gen_endgame_items_fluids.py` → `gen_v5_blocks_assets.py` → `gen_v5_shapes.py` → `gen_v5_recipes.py` → `gen_endgame_console_assets.py` → `EndgameMachineSpecs` 生成 → `gen_blueprint_endgame.py` → `gen_research_tree.py` → audit/reachability → 构建自证。

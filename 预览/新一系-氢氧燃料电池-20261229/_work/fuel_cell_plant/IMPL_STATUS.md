# fuel_cell_plant 实装状态（IMPL_STATUS）

> 更新：2026-12-29 · 由实装会话写下（上下文耗尽，交下一棒续做）。

## 总体状态

- **实装尚未开始（0 行改动）**：仅完成只读勘察（确认真值来源与 thermal 模板的全部挂接点），**没有对 `src/`、`工具/` 或任何其它目录做任何修改**；工作树干净（相对接手时无新增/半截编辑）。
- **构建未跑**：本轮未运行 `构建并自证.sh`，不存在编译错误需要回滚（因为还没有代码改动）。
- **真值来源（只读，勿改）**：
  - `预览/新一系-氢氧燃料电池-20261229/_work/fuel_cell_plant/{machine.json, design.md, parts.py, out/summary.json}`
  - `预览/氢氧燃料电池GUI-20261229/{设计.md, gen_preview.py}`（GUI 预览包已完成，31 个文件，`gen_preview.py` 幂等）

## 已确认的挂接点（只读勘察结论）

### 1) v5 专属件（15 件 `v5s_fcp_*`）
- 注册骨架：`src/main/java/com/rog/unit_operations/bootstrap/ModV5Blocks.java`
  - `IDS` 数组（现 261 条：v5k_* 35 + v5s_* 226）按 id 循环注册 `V5FacingBlock`（无 conn → facing 4 向）；`v5s_fcp_*` 15 件均为 facing="4"（`parts.py` 无 conn、无 shape_boxes）→ 走 `V5FacingBlock` 分支。
  - `CONNECTED_IDS` / `SPECIAL_SHAPE_IDS` / `FOLDROOF_IDS`：fcp 均不在其中。
- 形状/盒表：`src/main/java/com/rog/unit_operations/block/V5Shapes.java`
  - `IDS`（273 条，含 v5k + 全部 v5s）与 `BOXES`（authored 盒表）必须同步追加 15 件；`UnitOperationsSelfTest` 现有硬编码断言 `V5Shapes.size() == 273` / `IDS.length == 273` 需随增量改（→ 288）。
- 贴图/资产生成入口：`工具/v5_textures.py`
  - `SPECIAL_BASES` 末尾按顺序追加 `预览/新一系-氢氧燃料电池-20261229/_work`（在火力发电 `新一系-火力发电-20261229/_work` 之后、电芯装配线之前/之后均可，保持稳定顺序）→ `load_all_specials()` 自动收入 15 件 fcp。
  - `工具/gen_v5_blocks_assets.py`（blockstate 四态/模型/物品模型/16×16 贴图/loot + `face_uv_rect` north/south u 反写 + `SPECIAL_BASES` 同口径）与 `工具/gen_v5_shapes.py`（写 `V5Shapes.java`）重跑即可生成；`工具/v5_textures.py` 的 `EXCLUDE_WORK` 无需改（本目录需收录）。
  - 另：`工具/gen_v5_recipes.py` 有 `tpu_*` 配方块（约 428-466 行）可照抄结构给 15 件 fcp 加合成配方；`工具/gen_v5_machine_specs.py` 管 `MachineSpecs*.java` 列表（如需）。
- 模型/blockstate 总数：当前模型 7342 / blockstate 483（旧自测硬编码；重跑 `gen_v5_blocks_assets.py` 后按新值同步自测）。

### 2) 中控台 + BE + Menu/Screen（参照 thermal）
- 模板：`bootstrap/ModThermalPower.java`（DeferredRegister BLOCKS/ITEMS/BE_TYPES/MENUS；方块 id 字面量以过 `check_lang_keys.py`；`openThermalPower()` 打开菜单）。
- 中控台：`block/ThermalPowerConsoleBlock.java`（Block + EntityBlock + FACING + MachinePalette.PALETTE；`useWithoutItem` 潜行报状态 / 普通开面板；`onPlace`/`neighborChanged`/`onRemove`/`getTicker`）。
- BE：`blockentity/ThermalPowerBlockEntity.java`（1168 行；MultiblockController + ContainerData + IHaveGoggleInformation；`GeneratorEnergyStorage`；`serverTick`；结构核对/虚影/状态）。
- GUI：`menu/ThermalPowerMenu.java`、`client/ThermalPowerScreen.java`（继承 `MachinePanelScreen` `client/gui/MachinePanelScreen.java`；资产 `MachinePanelLayout`）；register Screen 在 `client/ClientSetup.java:410`。
- Spec：`multiblock/ThermalPowerSpec.java`（布局字面量、端口、`SPEC`）；登记在 `multiblock/MachineSpecs.java:131`（`register(ThermalPowerSpec.SPEC)`）。
- 能力：`bootstrap/ModBlockCapabilities.java:432` `if (found.controller() instanceof ThermalPowerBlockEntity thermalPower)` 分支（FE 口走既有 `energyOfMachineFePort` → `cappedView(controller.energyStorage())`；STRESS/GAS/FLUID 分支照此补 `FuelCellPlantBlockEntity`）。
- 总线/创造页挂接：`UnitOperations.java:200` `ModThermalPower.register(modBus)`；`bootstrap/ModCreativeTabs.java:341` 遍历 `ModThermalPower.ALL_ITEMS`。
- 中控台资产：`工具/gen_thermal_power_assets.py`（blockstate 4 facing × 3 palette=12 变体、复用 `machine_console_{neutral,clean,steel}` 模型 + 物品模型/loot/lang/pickaxe）可改造成 `gen_fuel_cell_plant_assets.py`；中控台 lang 生成见 `工具/gen_thermal_power_lang.py`；配方 `工具/gen_thermal_power_recipes.py`；spec 生成 `工具/gen_thermal_power_spec.py`。

### 3) 研究树 / 配方 / 蓝图 / 自测
- 研究：`工具/research_tree_data.py`（`NODE_DEFS` / `MACHINE_STAGE` / `MACHINE_CONSOLE_RID` / `MACHINE_SPEC`）；重跑 `工具/gen_research_tree.py`、`工具/gen_research_ui_assets.py`、`工具/audit_recipes_20261227/audit.py`、`工具/reachability.py`。
- 蓝图：`工具/gen_blueprint_gas.py`（+ 纳入 spec 生成）→ 写入 `client/BlueprintInstaller.java`（`BLUEPRINTS`）→ `工具/check_blueprint_installer.py`。
- 自测：`src/main/java/com/rog/unit_operations/dev/UnitOperationsSelfTest.java`（45,322 行；现有分组至约第 171 组，含 `V5Shapes.size() == 273`、模型 7342 / blockstate 483 等硬编码，新组「第 172 组：氢氧燃料电池发电机组」需追加在末尾）。
- 全量自证：`bash 工具/构建并自证.sh 2>&1 | tee build_selftest_20261229_fuelcell.log | tail -60`；检查脚本：`check_blockstates.py / check_model_faces.py / check_model_uv.py / check_model_solid.py --all / check_lang_keys.py / check_energy_sink.py --selftest / audit.py / reachability.py / check_src_jar_sync.py / check_blueprint_installer.py`。

## 剩余未做项（下一会话按序执行）

1. [ ] 在 `v5_textures.py` 的 `SPECIAL_BASES` 追加燃料电池预览 `_work`；重跑 `gen_v5_blocks_assets.py`、`gen_v5_shapes.py`（更新 `V5Shapes.java`），并把 15 个 `v5s_fcp_*` id 追加进 `ModV5Blocks.IDS`（同步 261→276 的注释/自测计数）。
2. [ ] 新建 `bootstrap/ModFuelCellPlant.java`（15 件 v5s_fcp_* 若走 ModV5Blocks 则本类只需 console + BE + Menu；若独立注册则 15 件方块+物品 + `machine_console_fuel_cell_plant` + BE 类型 + Menu；参考 `ModThermalPower` / `ModBattery`），挂 `UnitOperations.java` 与 `ModCreativeTabs.java`。
3. [ ] `工具/gen_fuel_cell_plant_assets.py`（幂等）：读 `预览/新一系-氢氧燃料电池-20261229/_work/fuel_cell_plant/parts.py` 盒表+贴图生成 15 件资产（若已由 gen_v5_blocks_assets 生成则不重复写），并生成中控台资产 + lang（`gen_thermal_power_lang.py` 同结构）。
4. [ ] `multiblock/FuelCellPlantSpec.java`（按 `machine.json` 7×3×4 布局：y0 28 格 dz:porcelain + K (3,0,3) S + 5 端口；y1 12 格；y2 6 格；非空气 46；端口 CONTROLLER (3,0,3) S · GAS_H2 (1,0,0) N · GAS_O2 (5,0,0) N · FLUID_OUT (0,0,3) S · FE (6,0,3) S · STRESS (0,0,1) W），登记 `MachineSpecs.ALL`。
5. [ ] `block/FuelCellPlantConsoleBlock.java`、`blockentity/FuelCellPlantBlockEntity.java`（MultiblockController + ContainerData 12 槽按 GUI 设计.md §五 + `IHaveGoggleInformation`；`GeneratorEnergyStorage(128000, 16384)` 只出不进；H₂ 32,000 / O₂ 16,000 / 水 32,000；u = min(1024, FE余量//16, H2//2, O2, 水余量//2)，每单元 2 H₂ + 1 O₂ → 2 水 + 16 FE；8 态优先级 未成型→缺氢→缺氧→水满→FE满→应力不足→运行中→满功率；STRESS 128 SU（256 RPM 满速）；潜行/护目镜报状态）。
6. [ ] `ModBlockCapabilities`：增 `FuelCellPlantBlockEntity` 分支（双 GAS 按 `found.portCell()` 分 H₂/O₂ 只收 hydrogen/oxygen；FLUID_OUT 只出 water；FE 走既有 `energyOfMachineFePort`；STRESS 128 SU）。**不要改连接器相关文件（ModPowerConnectors 等 14 个）与 `cappedView` / FE_PORT_CAP。**
7. [ ] `menu/FuelCellPlantMenu.java` + `client/FuelCellPlantScreen.java`（按 `预览/氢氧燃料电池GUI-20261229/设计.md` 与 `gen_preview.py` 的坐标/色板/文案：196×190 面板 + 物品栏 176×96；FE 缓冲 128,000 / 功率行 16,384 / 电堆 u / H2·O2·水三罐 / 应力 / 两行提示；`ClientSetup` 注册 Screen）。
8. [ ] 配方 `craft_machine_console_fuel_cell_plant`（参考 `gen_thermal_power_recipes.py`）+ 15 件 fcp 部件配方（参考 `gen_v5_recipes.py` 的 tpu 段）。
9. [ ] 研究节点 `fuel_cell_power`（P3 r5 · gas · 12 卡 / 16,000 FE / 120 s · 前置 thermal_power / steam_reformer / cryo_air_tower / electrolysis · 样件 `unit_operations:graphite_electrode`）写入 `research_tree_data.py`，重跑研究树/UI 资产/audit/reachability，0 阻塞。
10. [ ] 蓝图「氢氧燃料电池发电机组蓝图.nbt」（`gen_blueprint_gas.py` + `BlueprintInstaller.BLUEPRINTS` + `check_blueprint_installer.py`）。
11. [ ] `UnitOperationsSelfTest.java` 追加「第 172 组：氢氧燃料电池发电机组」（数值/配平纯函数 u 与 8 态、注册与构造冒烟、资产存在与贴图通道、能力分支源码钉、研究/配方/蓝图/lang、V5Shapes 273→288 + 模型/blockstate 总数同步）。
12. [ ] 跑 `bash 工具/构建并自证.sh` 到 BUILD SUCCESSFUL + 自测 0 失败，再跑 8 个检查脚本全过；不部署、不 commit（jar 留 `build/libs/`）。

## 未做项 / 备注

- 本轮未改动任何 `src/` 或 `工具/` 文件；上述全部为待办。
- 连接器/FE 口上限（HV/UHV、FE_PORT_CAP=65,536、cappedView、ModPowerConnectors 等）为另一会话成果，**不要动**。
- GUI 预览包 `预览/氢氧燃料电池GUI-20261229/` 已完成（gen_preview.py 幂等，31 文件）。

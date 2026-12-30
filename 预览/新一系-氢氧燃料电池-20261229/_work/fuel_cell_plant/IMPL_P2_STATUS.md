# fuel_cell_plant 实装第 2 阶段状态（IMPL_P2_STATUS）

> 更新：2026-12-29 · 第 2 阶段（机器本体 / 中控台 / BE / Menu / Screen / 能力分支 / 中控台资产）已完成。
> 第 3 阶段（中控台配方、15 件部件配方、研究树节点、蓝图、自测第 172 组、最终检查）**未做**。

## 已完成（第 2 阶段）

- `src/main/java/com/rog/unit_operations/block/FuelCellPlantBalance.java`（新增纯类）：
  罐容 / 单元常数、8 态 `Status`（ordinal 0..7）、`suFromRpm`、`unitsPerTick`、`status`、`effectiveUnits`、
  `Status.translationKey()`（`gui.unit_operations.fuel_cell_plant.state.*`）。
- `src/main/java/com/rog/unit_operations/multiblock/FuelCellPlantSpec.java`（新增，由
  `工具/gen_fuel_cell_plant_spec.py` 生成；7×3×4 / 84 格 / 非空气 46 / 空气 38 / K (3,0,3) S；
  `GAS_H2_CELL=1`、`GAS_O2_CELL=5`）；已登记进 `MachineSpecs.ALL`（现 49 台）。
- `工具/gen_fuel_cell_plant_spec.py`（新增，幂等；`--verify-only` 可用）。
- `bootstrap/ModFuelCellPlant.java`（新增）：`machine_console_fuel_cell_plant` + 物品 + BE 类型
  `fuel_cell_plant` + 菜单 `fuel_cell_plant` + `openFuelCellPlant`；已挂 `UnitOperations`、
  `ModCreativeTabs`、`ClientSetup`（`FuelCellPlantScreen::new`）。
- `block/FuelCellPlantConsoleBlock.java`（新增，照 ThermalPowerConsoleBlock）。
- `blockentity/FuelCellPlantBlockEntity.java`（新增）：
  - H₂ 32,000 / O₂ 16,000 / 水 32,000 mB；FE 缓冲 `new GeneratorEnergyStorage(128000, 16384)`；
  - 每刻读应力端口（`kineticSpeed` + `isOverStressed`；256 RPM = 128 SU）；`u` 配平；停堆 u=0；
  - 8 态优先级；`ContainerData` 12 槽（状态/结构/失配/FE/功率/u/H₂/O₂/水/RPM/SU/保留）；
  - 双 GAS 按端口格号：`getGasPortCapability(int portCell)`（H₂/O₂ 只进不出、只收纯气）；
    `getFluidPortCapability(MachineRole)`（仅 FLUID_OUT，只出 water）；
  - `IHaveGoggleInformation`、潜行右键 `statusComponent()`、存档读写、`setChanged`/同步、
    `dropContents()`；成型翻转时 `GasPortRefresh.refreshAroundMachine` + `refreshStress`。
- `bootstrap/ModBlockCapabilities.java`：gas / fluid 分支各加 `FuelCellPlantBlockEntity`
  （FE 走既有 `energyOfMachineFePort`，ThermalPower 分支未动）。
- **多 GAS 口反查最小调整**：`multiblock/MachinePorts.java` 增 `controllerFromCell(spec, cell, facing)`；
  `multiblock/MachinePortPlacement.java` 的 `RoleIndex` 改为逐格建绑定（预留角色可多格），
  `autoFacing` 改用 `found.portCell()`。`MachineSpec` 本身原本就只对 ITEM/FE/STRESS 强制唯一，
  GAS 多格已允许，未改。
- `menu/FuelCellPlantMenu.java`（新增，只读无机器槽，getter：`getFeBuffer/getPowerFePerTick/
  getUnitsPerTick/getH2Amount/getO2Amount/getWaterAmount/getStressRpm/getStressSu` 等）。
- `client/FuelCellPlantScreen.java`（新增，按 `预览/氢氧燃料电池GUI-20261229/gen_preview.py` 色板/坐标/文案，
  含千分位格式化与 8 态状态文案）。
- `工具/gen_fuel_cell_plant_assets.py`（新增，幂等）：中控台 blockstate 12 变体（复用
  `machine_console_{neutral,clean,steel}`）+ 物品模型 + loot + lang（block/item/`gui.unit_operations.fuel_cell_plant.*`/
  `tooltip.unit_operations.fuel_cell_plant.*`，中英各 46 键）+ pickaxe（中控台 + 15 件 `v5s_fcp_*`）。
- `UnitOperationsSelfTest.java` 同步硬编码：模型 7372→7373、blockstate 498→499（含条件表达式）、
  `MachineSpecs.ALL.size()` 48→49、第 127 组计数与文案、第 123 组 GAS 唯一性断言加 `fuel_cell_plant` 双 GAS 例外。

## 已验证

- `bash 工具/构建并自证.sh`：BUILD SUCCESSFUL + 自测 16,061 条断言 / 0 处失败。
- 检查脚本全过：`check_blockstates.py`(499) / `check_model_faces.py`(7373) / `check_model_uv.py`(7373) /
  `check_model_solid.py --all`(6549) / `check_lang_keys.py`(499 block + 339 item，lang 各 2726 键) /
  `check_energy_sink.py --selftest`（及不带参数真实检查）/ `check_src_jar_sync.py`（21136 文件一致）。
- 生成器幂等：`gen_fuel_cell_plant_assets.py` 第二次 0 写入；`gen_fuel_cell_plant_spec.py --verify-only` 通过。

## 第 3 阶段待办（未做）

1. 中控台配方 `craft_machine_console_fuel_cell_plant` + 15 件 `v5s_fcp_*` 部件配方（参考 `gen_thermal_power_recipes.py`、`gen_v5_recipes.py` 的 tpu 段）。
2. 研究节点 `fuel_cell_power`（`research_tree_data.py` + 重跑 gen_research_tree / gen_research_ui_assets / audit / reachability）+ 相应 lang（研究节点标题/说明、JEI、manual；`gen_thermal_power_lang.py` 同结构，可新建 `gen_fuel_cell_plant_lang.py` 或并入资产脚本）。
3. 蓝图「氢氧燃料电池发电机组蓝图.nbt」（`gen_blueprint_gas.py` + `BlueprintInstaller.BLUEPRINTS` + `check_blueprint_installer.py`）。
4. 自测新组「第 172 组：氢氧燃料电池发电机组」（纯类数值 / 8 态 / 双 GAS 反查 / 注册与构造冒烟 / 资产与 lang / 能力源码钉）。
5. 最终全量检查（含 audit.py / reachability.py / check_blueprint_installer.py）。

## 备注 / 口径取舍

- GUI lang 前缀用 `gui.unit_operations.fuel_cell_plant.*` 与 `tooltip.unit_operations.fuel_cell_plant.*`；
  状态短名 `...state.*`，详细文案 `...status.*`（按 gen_preview.py 的带数值后缀写法）。
- 应力不足判定：端口过载按 SU=0；否则 `su = min(128, RPM // 2)`；`stressApplied()` 仅在成型且
  RUNNING/FULL 时返回 128（停堆不占应力）。
- 每刻内部扣气 / 产水用 `mutatingInternally` 保护，避免 `FluidTank.onContentsChanged` 每刻 syncNow；
  20 刻兜底同步 + 状态变化即时同步 + FE 外部抽取即时同步。

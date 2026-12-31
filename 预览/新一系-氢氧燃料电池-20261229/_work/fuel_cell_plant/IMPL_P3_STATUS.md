# fuel_cell_plant 实装第 3 阶段状态（IMPL_P3_STATUS）

> 更新：2026-12-29 · 第 3 阶段（中控台配方 / 研究节点 / 蓝图 / JEI+手册 / 自测第 172 组 / 全量检查）**已完成**。
> 第 1、2 阶段内容未改动（连接器与 FE 上限文件未碰）。

## 本阶段新增 / 改动

### 1. 中控台配方
- 新增 `工具/gen_fuel_cell_plant_recipes.py`（幂等；只写 `craft_machine_console_fuel_cell_plant.json`，并校验 15 条 `craft_v5s_fcp_*` 存在）：
  `create:mechanical_crafting`，`SCS / PHP / MAM`：
  S=`v4_screen` · C=`create:copper_sheet` · H=`v4_cabinet_steel` · P=`control_pcb` ·
  M=`graphite_electrode`×2 · A=`create:iron_sheet`×1 → 1× `machine_console_fuel_cell_plant`。
- 产物：`src/main/resources/data/unit_operations/recipe/craft_machine_console_fuel_cell_plant.json`。
- 15 条 `craft_v5s_fcp_*` 部件配方已存在（`gen_v5_recipes.py` 维护，未改）。

### 2. 研究节点 `fuel_cell_power`
- `工具/research_tree_data.py`：
  - `MACHINE_STAGE['fuel_cell_plant']='P3'`、`MACHINE_SPEC['fuel_cell_plant']=(46, 38, 0)`、
    `MACHINE_CONSOLE_RID['fuel_cell_plant']='craft_machine_console_fuel_cell_plant'`；
  - `NODE_DEFS` 末尾追加 `('fuel_cell_power', '氢氧燃料电池发电机组', 'H₂ + O₂ → 水 + 电 · 16,384 FE/t', 'gas', 5,
    ['thermal_power','steam_reformer','cryo_air_tower','electrolysis'], 'unit_operations:graphite_electrode',
    'fuel_cell_plant', <详细说明>, <门槛/钥匙>)`（rank 5 ⇒ 12 卡 / 16,000 FE / 120 s）。
- `工具/gen_research_tree.py`：归属统计断言 371/320/42/9 → 372/320/43/9；重跑生成 `research_tree.json`。
- 实盘：**62 节点（起点 1 + 研究 61）/ 门禁 372（专有类型 320 + 中控台 43 + 芯片应用 9）/ 前置边 180 /
  成本合计 594 卡 · 772,000 FE · 5,715 s**；研究节点 `fuel_cell_power` 解锁中控台合成 `craft_machine_console_fuel_cell_plant`。
- `ResearchUiLayout.NODE_COUNT` 60 → **61**（仍 < 64 位掩码上限）。
- 重跑 `gen_research_ui_assets.py`（幂等 0 写入）、`audit.py`（0 未知 / 0 数值越界 / 0 语言缺失）、
  `reachability.py`（done 62/62 · blocked 0 · unreachable 0）。

### 3. 蓝图
- `工具/gen_blueprint_gas.py`：加入 `FUEL_JAVA`（`FuelCellPlantSpec.java`）与
  `"fuel_cell_plant": "氢氧燃料电池发电机组蓝图.nbt"`；生成 `src/main/resources/assets/unit_operations/schematics/氢氧燃料电池发电机组蓝图.nbt`
  （7×3×4 · 46 blocks · palette 34，读回校验通过）。
- `BlueprintInstaller.BLUEPRINTS` 追加 `"氢氧燃料电池发电机组蓝图.nbt"`（火力发电之后）；`check_blueprint_installer.py` 通过。

### 4. JEI / 手册 / lang
- `UnitOperationsJeiPlugin`：`addInfo(registration, ModFuelCellPlant.CONSOLE_ITEM.get(), "fuel_cell_plant", 1)`（+ import）。
- `ManualLayout`：新增 `FUEL_CELL_PLANT` 8 模块页表、登记进 `MACHINE_CONTENT_KEYS`（第 25 页）、中文兜底 9 条；
  同步研究系统/研究桌兜底文案数字（61 可研 / 62 节点 / 372 门禁）。
- `ManualScreen.MACHINE_KEYS` 追加 `gui.unit_operations.manual.machine.fuel_cell_plant`。
- 新增 `工具/gen_fuel_cell_plant_lang.py`（幂等）：写 `research_node.fuel_cell_power.{title,sub,desc}`、
  `jei.unit_operations.info.fuel_cell_plant.1`、`gui.unit_operations.manual.machine.fuel_cell_plant`、
  `manual.fuel_cell_plant.l1..l8`（中英各 13 键），并同步 `manual.research_system.l1/l21` 与
  `manual.research_desk.l3` 的节点 / 门禁数字（61→62 / 60→61 / 371→372 / 42→43 / 51→52）。
- lang 共 2739 键 × 2（`check_lang_keys.py` 通过：方块 499 + 物品 339）。

### 5. 自测第 172 组 + 旧计数同步
- `UnitOperationsSelfTest.java` 追加 `group172_fuelCellPlant()` 并挂进主 runner：
  `FuelCellPlantBalance` 常量 / `suFromRpm` / `unitsPerTick` / 8 态序数与优先级 / `effectiveUnits`；
  `FuelCellPlantSpec` 7×3×4 · 84 格 · 46/38 · 控制器 (3,0,3) S · 双 GAS 格 1/5 · FLUID_OUT/FE/STRESS 端口 ·
  四向成型 4/4 · 单角色端口往返；
  双 GAS `MachinePorts.controllerFromCell` 四向往返 + `uniqueRoleCell(GAS)==-1`；
  构造冒烟（console block facing+palette、BE 12 数据槽、三罐容量、双 GAS 视图互异只认 1/5、液口仅 FLUID_OUT、Menu 常量、holder 非空）；
  15 件 `v5s_fcp_*` 资产/配方/lang/`ModV5Blocks.IDS` + 15×6=90 张贴图 16×16 通道 ≤238、中控台 blockstate（12 变体）等；
  能力/源码钉（`energyOfMachineFePort`、`getGasPortCapability(portFound.portCell())`、`getFluidPortCapability`、
  `GasPortRefresh.refreshAroundMachine`、`GeneratorEnergyStorage(FE_CAPACITY … MAX_EXTRACT)`）；
  中控台配方 / 15 条部件配方 / 研究节点 / lang / 手册第 25 页 / JEI / 蓝图与清单 / 生成器幂等钉。
- 旧硬编码计数同步：模型 7373 / blockstate 499 / MachineSpecs 49 不变；蓝图 51→52；研究树 62/61/372/180 与成本合计
  594/772,000/5,715；机器节点 42→43；NODE_COUNT 61；同步掩码 61；手册页 24→25（各页相对偏移同步）；
  JEI 信息 id 54→55；第 157 组跳过集加 `fuel_cell_power`；第 170 组可达性锚点 62/62、P3 8→9。

## 验证结果
- `bash 工具/构建并自证.sh`：BUILD SUCCESSFUL + 自测 **16,114 条 / 0 失败**；jar `build/libs/unit_operations-1.0.0.jar`。
- `check_blockstates.py` 499 通过；`check_model_faces.py` 7373 通过；`check_model_uv.py` 7373 通过；
  `check_model_solid.py --all` 6549 通过；`check_lang_keys.py` 通过；`check_energy_sink.py --selftest` 11/11 与主检查通过；
  `audit.py` 通过；`reachability.py` 62/62 · 0 blocked · 0 unreachable；`check_src_jar_sync.py` 21138 文件一致；
  `check_blueprint_installer.py` 全部通过；生成器二次运行均 0 写入。

## 取舍 / 说明
- 未部署到 `mods/`、未 commit。
- 自测第 172 组的 Menu 冒烟：离线自测里 `DeferredHolder` 未绑定，直接 `new FuelCellPlantMenu(...)` 会触发注册表访问，
  因此构造层只做实参无关的常量/注册 holder 校验 + 源码/类引用钉，真实构造留给实机（与第 167 组火电口径一致）。
- 中控台配方柜体取 `v4_cabinet_steel`（对应本机钢灰主调；设计未指定材料）。
- 蓝图生成重跑时同目录其它既有 `.nbt` 会被重新写出（生成器原行为；不影响判据与 jar 校验）。

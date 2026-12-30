# solar_pv_plant 实装第 3 阶段状态（IMPL_P3_STATUS）

> 更新：2026-12-29 · 第 3 阶段（中控台配方 / 研究节点 / 蓝图 / JEI+手册 / 自测第 173 组 / 全量检查）**已完成**。
> 第 1、2 阶段内容未改动（连接器与 FE 上限文件未碰）；不部署到 `mods/`、未 commit。

## 本阶段新增 / 改动

### 1. 中控台配方
- 新增 `工具/gen_solar_pv_plant_recipes.py`（幂等；只写 `craft_machine_console_solar_pv_plant.json`，并校验 3 条 `craft_v5s_spv_*` 存在）：
  `create:mechanical_crafting`，`SCS / PHP / MAM`：
  S=`v4_screen` · C=`create:copper_sheet` · H=`v4_cabinet_steel` · P=`control_pcb` ·
  M=`silicon_wafer`×2 · A=`create:iron_sheet`×1 → 1× `machine_console_solar_pv_plant`。
- 产物：`src/main/resources/data/unit_operations/recipe/craft_machine_console_solar_pv_plant.json`。
- 3 条 `craft_v5s_spv_panel / spv_panel_end / spv_trestle` 部件配方已存在（`gen_v5_recipes.py` 维护，未改）。

### 2. 研究节点 `solar_power`
- `工具/research_tree_data.py`：
  - `MACHINE_STAGE['solar_pv_plant']='P3'`、`MACHINE_SPEC['solar_pv_plant']=(103, 212, 0)`、
    `MACHINE_CONSOLE_RID['solar_pv_plant']='craft_machine_console_solar_pv_plant'`；
  - `NODE_DEFS` 末尾追加 `('solar_power', '太阳能光伏电站', '光伏棚 · 峰值 65,536 FE/t · 棚下作物 ×2', 'metal', 6,
    ['fuel_cell_power','crystal_puller','tier_10um','polisher'], 'unit_operations:silicon_wafer',
    'solar_pv_plant', <详细说明>, <门槛/钥匙>)`（rank 6 ⇒ 16 卡 / 24,000 FE / 150 s）。
- `工具/gen_research_tree.py`：归属统计断言 372/320/43/9 → 373/320/44/9；重跑生成 `research_tree.json`。
- 实盘：**63 节点（起点 1 + 研究 62）/ 门禁 373（专有类型 320 + 中控台 44 + 芯片应用 9）/ 前置边 184 /
  成本合计 610 卡 · 796,000 FE · 5,865 s**；阶段分布 P0 4 · P1 19 · P2 17 · P3 10 · P4 13；
  最长深度 19（20 列）；研究节点 `solar_power` 解锁中控台合成 `craft_machine_console_solar_pv_plant`。
- `ResearchUiLayout.NODE_COUNT` 61 → **62**（仍 < 64 位掩码上限）。
- 重跑 `gen_research_ui_assets.py`（幂等 0 写入）、`audit.py`（0 未知 / 0 数值越界 / 0 语言缺失）、
  `reachability.py`（done 63/63 · blocked 0 · unreachable 0）。

### 3. 蓝图
- `工具/gen_blueprint_gas.py`：加入 `SOLAR_JAVA`（`SolarPvPlantSpec.java`）与
  `"solar_pv_plant": "太阳能光伏电站蓝图.nbt"`；生成 `src/main/resources/assets/unit_operations/schematics/太阳能光伏电站蓝图.nbt`
  （9×5×7 · 103 blocks · palette 12，读回校验通过）。
- `BlueprintInstaller.BLUEPRINTS` 追加 `"太阳能光伏电站蓝图.nbt"`（氢氧燃料电池之后）；`check_blueprint_installer.py` 通过。

### 4. JEI / 手册 / lang
- `UnitOperationsJeiPlugin`：`addInfo(registration, ModSolarPvPlant.CONSOLE_ITEM.get(), "solar_pv_plant", 1)`（+ import）。
- `ManualLayout`：新增 `SOLAR_PV_PLANT` 8 模块页表、登记进 `MACHINE_CONTENT_KEYS`（第 26 页）、中文兜底 9 条；
  同步研究系统/研究桌兜底文案数字（62 可研 / 63 节点 / 373 门禁 / 44 中控台 / 53 合成）。
- `ManualScreen.MACHINE_KEYS` 追加 `gui.unit_operations.manual.machine.solar_pv_plant`。
- 新增 `工具/gen_solar_pv_plant_lang.py`（幂等）：写 `research_node.solar_power.{title,sub,desc}`、
  `jei.unit_operations.info.solar_pv_plant.1`、`gui.unit_operations.manual.machine.solar_pv_plant`、
  `manual.solar_pv_plant.l1..l8`（中英各 13 键），并同步 `manual.research_system.l1/l21` 与
  `manual.research_desk.l3` 的节点 / 门禁数字（62→63 / 61→62 / 372→373 / 43→44 / 52→53）。
- lang 共 2779 键 × 2（`check_lang_keys.py` 通过：方块 503 + 物品 339）。

### 5. 自测第 173 组 + 旧计数同步
- `UnitOperationsSelfTest.java` 追加 `group173_solarPvPlant()` 并挂进主 runner：
  `SolarPvPlantBalance` 常量 / `solarPower` 关键点（0/32768/49152/61146/65536/32768/0/0，含取模与负时间）/
  24h `clockText` / `dayTimeMod` / 5 态序数与优先级 / `displayPower` / `isPeak` / `cropExtraRoll`；
  `SolarPvPlantSpec` 9×5×7 · 315 格 · 103/212 · 控制器 (0,0,6)=54 朝南 · FE (8,0,6)=62 朝东 · 仅 2 接口 ·
  层数 y0 4 / y1 4 / y2 4 / y3 28 / y4 63 · 棚下空气 59/59/59/35 · 部件计数 · 四向成型 4/4 · FE 端口往返；
  构造冒烟（console block facing+palette、BE 8 数据槽、缓冲 262,144 只出不进、无槽位无应力、Menu 常量）；
  能力 / FE 口复用源码钉（`energyOfMachineFePort` / `cappedView` / `FE_PORT_CAP=65,536` / `energyStorage()`；
  无应力 / solarPower / status / computeOccluded / 作物 3/4096 randomTick）；
  3 件 `v5s_spv_*` 资产/配方/lang/`ModV5Blocks.IDS` + 3×6=18 张贴图 16×16 通道 ≤238、中控台 blockstate（12 变体）；
  中控台配方 / 3 条部件配方 / 研究节点 `solar_power` / lang / 手册第 26 页 / JEI / 蓝图与清单 / 生成器幂等钉。
- 旧硬编码计数同步：模型 7380 / blockstate 503 / MachineSpecs 50 不变；蓝图 52→53；研究树 63/62/373/184 与成本合计
  610/796,000/5,865；机器节点 43→44；NODE_COUNT 62；同步掩码 62；手册页 25→26（各页相对偏移同步）；
  JEI 信息 id 55→56；第 157 组跳过集加 `solar_power`；第 170 组可达性锚点 63/63、P3 9→10；
  第 41 组页序偏移 -11..-1 随新增末页同步。

## 验证结果
- `bash 工具/构建并自证.sh`：BUILD SUCCESSFUL + 自测 **16,182 条 / 0 失败**；jar `build/libs/unit_operations-1.0.0.jar`。
- `check_blockstates.py` 503 通过；`check_model_faces.py` 7380 通过；`check_model_uv.py` 7380 通过；
  `check_model_solid.py --all` 6552 通过；`check_lang_keys.py` 通过（2779 键 × 2）；
  `check_energy_sink.py --selftest` 11/11 与主检查通过（388 文件）；
  `audit.py` 通过；`reachability.py` 63/63 · 0 blocked · 0 unreachable；
  `check_src_jar_sync.py` 21176 文件一致；`check_blueprint_installer.py` 全部通过；生成器二次运行均 0 写入。

## 取舍 / 说明
- 中控台配方特征料取 `silicon_wafer`（与研究样件一致；设计未指定材料），柜体取 `v4_cabinet_steel`（对应钢灰承托环主调）。
- 自测构造冒烟与第 172 组同口径：离线不绑 `DeferredHolder`，只验实参无关的常量/注册 holder 校验 + BE 真实构造。
- 蓝图生成重跑时同目录其它既有 `.nbt` 会被重新写出（生成器原行为；不影响判据与 jar 校验）。
- 连接器 / FE 上限文件与其它预览目录未改动。

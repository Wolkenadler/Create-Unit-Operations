# 电芯装配线 `battery_cell_line` · 设计说明

## 一、一句话定位

电池 9 档阶梯（T0–T8）中 **T2–T8 七种电芯**的唯一生产机器：7×3×4 暖瓷卧式流水线（正面朝南），把正极材料 / 负极材料 / 集流体 / 隔膜 / 电解液 / 固态电解质做成 7 种电芯（钠离子 / 钴酸锂 18650 / 刀片 LFP / 4680 / 固态 / 锂硫 / 超容）——**涂布烘道 → 辊压 → 卷绕 → 注液 → 化成柜**。
电池方块本身仍是单块、随放随用、不依赖本机；T0 铅酸蓄电池 / T1 镍氢电池不经本机。

## 二、签名剪影

- **7×3×4 卧式长条**（x0..6 / y0..2 / z0..3）：y=0 分区基座（暖瓷 / 钢灰地台 + 母线 / 电机 / 导轨 / 立柱）；y=1..2 机身沿东西向一字排开 5 个工艺段，正面 z=3 朝南。
- **自西向东的工艺流**：
  - **x0..1 涂布烘道罩 `oh`**（2 格宽 × 2 层高 × 2 深，4 格）：正面 z=3 两格为暗烘道口 + 蓝青加热丝 + 铜热风条；顶部 y=2 z=1 两格为排气集气罩与排气短筒（`oh` 共 6 格）；顶部前沿以折板顶 `dg:porcelain` 2×2 收檐。
  - **x2 辊压机 `cl`**：z2..3 双辊机身（正面两根圆辊水平明暗 + 铜轴心端头），z1 为其驱动电机 `dy`；顶面 (2,2,1) 顶梁 + 铜调节手轮，前沿 (2,2,3) 压力表 `yb`。
  - **x3 卷绕头 `wn`**：z2..3 两层、正面铜色卷盘（同心卷绕层 + 蓝青极片舌带 + 中心轴头）；顶部 y=2 z1..2 两格接主轴罩 / 卷盘，前沿 (3,2,3) 桁架梁 `jl:porcelain`（透过桁架可见铜色卷盘）。
  - **x4 注液头 `fh` + 单只 8,000 mB 通用电解液罐 `lq` + 计量泵 `bp` + 注液阀 `zf`**：z2..3 两层注液头（正面蓝青滴嘴）；上方 y=2 z1 为 1 只立式储液罐 `lq`（8,000 mB，不区分钠 / 锂，对应 BE 的单罐）、z2 为计量泵 `bp`、z3 前沿为注液阀 `zf`；北侧服务脊 (4,2,0) 为进液管段 `rg`。
  - **x5..6 化成柜**：`dz:porcelain` / `dz:steel` 分色柜体 + 前脸蓝玻璃仪表盘 `yb` (5,1,3) + 前角框架立柱 `kj:porcelain` (6,1,3)；柜顶 = 排气柱 `kj` (5,2,1) + 仪表 `yb` (5,2,2) + `dz:porcelain` / `dz:steel` 顶板 + 前沿折板檐 `dg:porcelain` (5..6,2,3)。
- **屋面**：北侧 z=0 服务脊 `rg · rg · zf · rg · rg · mp · mp`（烘道排风管 → 风阀 → 排风 / 进液管 → 化成充电母线）；折板顶 `dg:porcelain` 仅 6 格（烘道顶 2×2 + 化成柜前檐 2 格）。
- **正面 z=3 的 y=1**：`oh · oh · cl · wn · fh · yb · kj`（烘道口 ×2 / 辊压机 / 卷绕盘 / 注液滴嘴 / 蓝玻璃仪表 / 框架立柱）—— 5 个工位正面一字排开。
- **正面 z=3 的 y=2**：`dg · dg · yb · jl · zf · dg · dg`（折板檐 / 压力表 / 桁架 / 注液阀 / 折板檐）。

## 三、主色饰面

- **主色：暖瓷白 `porcelain`**：烘道罩 `oh`、卷绕背板、化成柜体与柜顶板 `dz:porcelain`、部分基座 / 裙板与折板顶 `dg:porcelain`。
- **辅色：钢灰 `steel`**：设备基座与屋面检修板 `dz:steel`、辊压机、注液歧管、仪表 `yb`、桁架 `jl`、框架立柱 `kj`、管段 `rg`、风阀 / 注液阀 `zf`、计量泵 `bp`、母排段 `mp`、电机 `dy`、导轨段 `hl`、单只储液罐 `lq`。
- **点缀：铜色 `copper`**（烘道热风管 / 辊压机铜轴心 / 卷绕盘 / 注液弯头 / 化成充电母线）+ **蓝青识别带 `teal`**（`#3fa7a3` / `#2b7c79`：烘道加热丝、注液滴嘴、极片舌带）+ 蓝玻璃仪表窗 `yb`。
- 4 件专属件每件每面 16×16 独立手绘、每面 ≤7 色、不连纹；通用件自带连纹（`dz` / `kj` / `jl` / `dg` 可按工位选 `:porcelain` 暖瓷或 `:steel` 钢灰饰面，并入机体分色）。

## 四、逐层说明

> x 0..6 西→东；z 0..3 北（后）→ 南（前 / 正面 z=3）；y 0..2 下→上。全部 84 格非空气、0 空气。

**y=0 分区基座层（暖瓷 / 钢灰地台 + 母线 / 电机 / 导轨 / 立柱 + 6 端口 / 中控）**

```
z=0  FE:W   dz:porcelain  dz:steel  kj:porcelain  FLUID_IN:N  kj:porcelain  STRESS:E
z=1  mp  dz:steel  dy  dz:steel  dz:steel  mp  dy
z=2  hl  dz:porcelain  dz:steel  kj:porcelain  dz:steel  dz:porcelain  hl
z=3  IN:S  dz:porcelain  dz:steel  K:S  dz:steel  dz:porcelain  OUT:S
```

- 前 / 后裙板按工位交替 暖瓷 `dz:porcelain` 与钢灰 `dz:steel`（南侧 x1/x5 暖瓷、x2/x4 钢灰；北侧 x1 暖瓷、x2 钢灰、x3/x5 框架立柱 `kj:porcelain`）；西端 (0,0,1) 母线入口 `mp` + (0,0,2) 导轨段 `hl`，东端 (6,0,1) 驱动电机 `dy` + (6,0,2) 导轨段 `hl`；机底 z=1 贯通 `mp · dz:steel · dy（辊压驱动）· dz:steel · dz:steel · mp · dy（东端驱动）`；z=2 前侧基础 `hl · 暖瓷 / 钢灰 / kj:porcelain / 钢灰 / 暖瓷 · hl`。
- 6 个功能口全嵌在外圈并朝外：北 / 后侧 `FE (0,0,0)` 朝西（`machine_fe_port` 纯受电）、`FLUID_IN (4,0,0)` 朝北（通用电解液，1 个 8,000 mB 液罐，不区分钠 / 锂）、`STRESS (6,0,0)` 朝东；南 / 前侧 `ITEM_IN (0,0,3)`、`CONTROLLER (3,0,3)`、`ITEM_OUT (6,0,3)` 均朝南。
- 6 个接口两两不相邻（最小曼哈顿距离 2：FLUID_IN 与 STRESS）。

**y=1 工艺层**

```
z=0  kj:porcelain  dz:porcelain  dz:steel  dy  dz:steel  dz:porcelain  kj:porcelain
z=1  dz:porcelain  dz:steel  dy  dz:steel  dz:steel  dz:porcelain  dz:steel
z=2  oh:S  oh:S  cl:S  wn:S  fh:S  dz:porcelain  dz:porcelain
z=3  oh:S  oh:S  cl:S  wn:S  fh:S  yb:S  kj:porcelain
```

- 前脸 z=3：x0..1 `oh` ×2（2×2 烘道口面，与 z2 共 4 格）；x2 `cl` ×2（z2..3）；x3 `wn` ×2（z2..3）；x4 `fh` ×2（z2..3）；x5 前沿 `yb`；x6 前角 `kj:porcelain`。
- 背墙 z=0：`kj:porcelain · dz:porcelain · dz:steel · dy（卷绕驱动电机）· dz:steel · dz:porcelain · kj:porcelain`（两端框架柱 + 瓷 / 钢分色墙板）。
- 内排 z=1：烘道后段 `dz:porcelain` / `dz:steel`、辊压驱动 `dy`、卷绕 / 注液后箱与化成后舱 `dz:steel` / `dz:porcelain`。

**y=2 屋面与顶部设备层**

```
z=0  rg  rg  zf  rg  rg  mp  mp
z=1  oh:S  oh:S  cl:S  wn:S  lq:S  kj:porcelain  dz:porcelain
z=2  dg:S  dg:S  dz:steel  wn:S  bp  yb:S  dz:steel
z=3  dg:S  dg:S  yb:S  jl:porcelain:S  zf  dg:S  dg:S
```

- 北侧 z=0 服务脊：`rg ×2`（烘道排风管）→ `zf` 风阀 → `rg ×2`（排风 / 进液管）→ `mp ×2`（化成充电母线）。
- x0..1 烘道顶：`oh` 排气罩 ×2（z1）+ `dg:porcelain` 折板顶 2×2（z2..3）；x2 辊压机顶：`cl` 顶梁手轮 (2,2,1) + `dz:steel` 顶板 (2,2,2) + 前沿压力表 `yb` (2,2,3)；x3 卷绕顶：`wn` ×2（z1..2）+ 前沿桁架 `jl:porcelain` (3,2,3)；x4 注液：单只立式储液罐 `lq` (4,2,1)（8,000 mB 通用电解液）+ 计量泵 `bp` (4,2,2) + 前沿注液阀 `zf` (4,2,3)；x5..6 化成柜顶：`kj:porcelain` 排气柱 (5,2,1) + `yb` 表 (5,2,2) + `dz:porcelain` / `dz:steel` 顶板 + 前沿折板檐 `dg:porcelain` 2 格 (5..6,2,3)。

**用件统计**：`dz:steel`×16、`dz:porcelain`×12、`kj:porcelain`×7、`dg:porcelain`×6、`bcl_oven_hood`×6、`dy`×4、`mp`×4、`rg`×4、`bcl_winder`×4、`bcl_calender`×3、`yb`×3、`bcl_fill_head`×2、`hl`×2、`zf`×2、`jl:porcelain`×1、`lq`×1、`bp`×1，另中控台 ×1、端口 ×5 = 84 格；模型盒子 318、接触边 496、几何分量 1（悬空 0）。

## 五、端口表（坐标 (x,y,z) · facing）

| 角色 | 坐标 | facing | 方块 | 说明 |
|---|---|---|---|---|
| `CONTROLLER` | `(3,0,3)` | S 朝南 | `machine_console_battery_cell_line` | 正面居中基座 · 电芯装配线中控台（专用 GUI：6 入槽 / 1 出槽 / 1 个 8,000 mB 电解液罐 / 进度 / FE / 应力 / 状态灯） |
| `ITEM_IN` | `(0,0,3)` | S 朝南 | `item_input_port` | 正面西端基座 · 投料（正极 / 负极 / 铝箔 / 铜板 / 玄武岩纤维 / 固态电解质；只收本机配方认得的原料） |
| `ITEM_OUT` | `(6,0,3)` | S 朝南 | `item_output_port` | 正面东端基座 · 出电芯（7 条配方均 ×2 / 次） |
| `FLUID_IN` | `(4,0,0)` | N 朝北 | `machine_fluid_port` | 北侧基座 · 通用电解液进（不区分钠 / 锂），1 个液罐 8,000 mB，只进不出；固态电芯配方免注液 |
| `FE` | `(0,0,0)` | W 朝西 | `machine_fe_port` | 西侧基座 · 纯受电（`maxExtract=0`；缓冲 32,000 FE，最大受电 1,024 FE/t） |
| `STRESS` | `(6,0,0)` | E 朝东 | `machine_stress_port` | 东端基座 · 应力输入（辊压 / 卷绕动力；配方占用 32 / 40 / 48 / 64 SU） |

无 GAS、无 FLUID_OUT；6 个接口两两不相邻（最小曼哈顿距离 2：FLUID_IN (4,0,0) 与 STRESS (6,0,0)）。

## 六、专属件（4 件，全部 `facing="4"` / 规范朝向 `:N` 正面朝南）

| token | pid | 方块 id | 中文 / 英文 | 盒数 | 说明 |
|---|---|---|---|---|---|
| `oh` | `bcl_oven_hood` | `v5s_bcl_oven_hood` | 涂布烘道罩 / Coating Oven Hood | 3 | 暖瓷长罩体 + 顶部排气集气罩与排气短筒；正面暗烘道口 + 蓝青加热丝 + 铜热风条，背面排气格栅，东西侧铜热风管 / 蓝青液位条，顶面钢排气格栅 + 铜边条，底面两条蓝青加热管 |
| `cl` | `bcl_calender` | `v5s_bcl_calender` | 辊压机 / Calender Roll Stand | 4 | 底座 + 上下两根沿 X 贯通钢辊 + 顶梁；南北面水平圆柱明暗 + 铜轴心端头，东西端面圆形辊端（钢辊环 + 铜轴心 + 键槽），顶面中央铜调节手轮，底面安装螺栓 |
| `wn` | `bcl_winder` | `v5s_bcl_winder` | 卷绕头 / Winder Head | 3 | 暖瓷背板 + 钢主轴臂 + 正面铜色卷盘；背面铜电缆接口，正面同心卷绕层（铜 / 暗铜交替）+ 蓝青极片舌带 + 中心轴头 |
| `fh` | `bcl_fill_head` | `v5s_bcl_fill_head` | 注液头 / Electrolyte Fill Head | 4 | 顶歧管 + 颈管 + 收口喷嘴 + 滴嘴；暖瓷 + 钢灰框 + 蓝青电解液管 / 滴嘴，顶面钢盖进液口 + 螺栓，东侧铜进液弯头，底面蓝青滴孔 |

## 七、槽位、运行逻辑与配方（7 条）

- **BE**：`BatteryCellLineBlockEntity`（`MultiblockController` + `ContainerData` + `IHaveGoggleInformation`，读现有 `MachineRecipe`）——**6 物品入槽 + 1 个 8,000 mB 通用电解液罐（不区分钠 / 锂）+ 1 出槽**；蓄电 32,000 FE（最大受电 1,024 FE/t，只进不出，`maxExtract=0`）；配方应力 32 / 40 / 48 / 64 SU。独立 BE 原因：现有 `GasMachineBlockEntity` 固定 4 物品入槽，而 LCO / LFP / 三元 / 固态配方有 5 种物品。
- **进料即耗**：凑齐一条配方后同 tick 原子扣掉全部物品与电解液（1,000 mB），按 ticks 逐刻推进，每刻扣 `ceil(fe / ticks)` 并占用配方应力（32 / 40 / 48 / 64 SU）。输出放不下则「输出满」冻结在满进度，抽走即交付。
- **状态**：空转 / 运行中 / 未成型 / 缺料 / 缺液 / 转速不足 / 缺电 / 输出满 / 配方缺失；暂停态一律冻结进度、不扣 FE、不退料。未成型不加工、不吃电与应力。
- **GUI / 护目镜**：中控台专用面板（6 入槽 / 1 出槽 / 蓄电条 / 进度条 / 1 个 8,000 mB 电解液罐条 / 转速 RPM / 每刻 FE / 状态灯）；护目镜显示蓄电、液罐、进度、转速与状态；潜行空手右键报结构 + 状态。
- **配方**（全部 `unit_operations:machine_recipe`，`machine = battery_cell_line`，热一律常温；6 条需通用电解液 1,000 mB，`cell_solid_state` 免注液）：

| 配方 id | 档位 | 输入（≤6 物品槽 + 电解液） | 产出 | 刻 | 总 FE（含化成） | 应力 | 解锁节点 |
|---|---|---|---|---|---|---|---|
| `cell_sodium_ion` | T2 钠离子电芯 | 钠电正极材料×2 + 硬碳负极材料×2 + 铝箔×2 + 玄武岩纤维×1 + 电解液 1000 mB | 钠离子电芯×2 | 240 | 16,000 | 32 SU | sodium_ion_storage (P2 r4) |
| `cell_lco_18650` | T3 钴酸锂电芯 | 钴酸锂×2 + 石墨粉×2 + 铝箔×1 + 铜板（Create）×1 + 玄武岩纤维×1 + 电解液 1000 mB | 钴酸锂电芯×2 | 260 | 20,000 | 40 SU | lco_storage (P3 r5) |
| `cell_lfp_blade` | T4 刀片电芯 | 磷酸铁锂正极材料×2 + 石墨粉×2 + 铝箔×1 + 铜板（Create）×1 + 玄武岩纤维×1 + 电解液 1000 mB | 刀片电芯×2 | 300 | 24,000 | 48 SU | lfp_blade_storage (P3 r4) |
| `cell_ncm_4680` | T5 大圆柱电芯 | 高镍三元正极材料×2 + 硅碳负极材料×2 + 铝箔×1 + 铜板（Create）×1 + 玄武岩纤维×1 + 电解液 1000 mB | 大圆柱电芯×2 | 300 | 32,000 | 48 SU | ncm_4680_storage (P3 r5) |
| `cell_solid_state` | T6 固态电芯 | 高镍三元正极材料×2 + 硅碳负极材料×2 + 磷酸钛铝锂固态电解质×2 + 铝箔×1 + 铜板（Create）×1（免注液） | 固态电芯×2 | 300 | 32,000 | 48 SU | solid_state_storage (P4 r6) |
| `cell_li_s` | T7 锂硫电芯 | 硫碳复合正极×2 + 锂箔×2 + 铝箔×1 + 碳-碳复合材料×1 + 电解液 1000 mB | 锂硫电芯×2 | 320 | 40,000 | 64 SU | li_s_storage (P4 r6) |
| `cell_supercap` | T8 超级电容电芯 | 活性炭×2 + 铝箔×2 + 玄武岩纤维×1 + 电解液 1000 mB | 超级电容电芯×2 | 200 | 16,000 | 32 SU | supercapacitor_storage (P4 r6) |

- **新物品**：`lco_cathode`（钴酸锂）、`sulfur_carbon_cathode`（硫碳复合正极）、`lithium_foil`（锂箔）由电池侧新增（贴图实装时以真实为准）。
- **下游**：各电芯 → 4 电芯 + 铝锭×2 + 铜板（Create）×1 + control_pcb → 对应 T2–T8 电池方块（机械合成；T8 超容为 4 电芯 + 特种钢锭×2 + 铜板×2）。

## 八、研究树位置

- 节点 `sodium_ion_storage`（钠离子电池 · chem 分支 · **P2 r4** · 10 卡 / 12,000 FE / 90 s · 样件 sodium_ion_battery · 门禁 6 条）。
- 前置：`lead_acid_storage`、`sintering_furnace`、`steam_reformer`、`organic_chemicals`。
- 解锁：**电芯装配线中控台 + 4 件 `v5s_bcl_*` 专属件 + `cell_sodium_ion`**（另含 chem_sodium_carbonate / sinter_sodium_cathode / sinter_hard_carbon / chem_dmc / chem_sodium_electrolyte / craft_sodium_ion_battery）。
- 其余 6 条电芯配方分别归下游电池档位节点：`lco_storage`（P3 r5，前置 lfp_blade_storage / organic_chemicals）→ `cell_lco_18650`；`lfp_blade_storage`（P3 r4）→ `cell_lfp_blade`；`ncm_4680_storage`（P3 r5）→ `cell_ncm_4680`；`solid_state_storage`（P4 r6）→ `cell_solid_state`；`li_s_storage`（P4 r6，前置 solid_state_storage / organic_chemicals）→ `cell_li_s`；`supercapacitor_storage`（P4 r6）→ `cell_supercap`。均以 `sodium_ion_storage` 为直接或传递前置。
- `MACHINE_STAGE['battery_cell_line'] = 'P2'`；蓝图「电芯装配线蓝图.nbt」；手册第 24 页《储能电池》含本机一栏；JEI 机器配方页复用现有 `machine_recipe` 类目 + 新催化剂。
- 研究树总量：61 节点（60 可研）/ 372 门禁 / 174 前置边；9 个电池节点合计 106 卡 / 146,000 FE / 1,005 s；`ResearchUiLayout.NODE_COUNT = 60`（数据对齐 `预览/储能电池-20261229` §7）。

## 九、为什么这么设计

1. **一条看得见的流水线**：自西向东 5 段（烘道 → 辊压 → 卷绕 → 注液 → 化成）与 7 条配方工序一一对应，玩家投料后顺着正面一排就能读出工艺流；7 格长 × 3 格高贴地卧式，正面 3 个入口（ITEM_IN / K / ITEM_OUT）+ 背面 2 个动力口 + 1 个液口（FE / FLUID_IN / STRESS）分区清晰。
2. **独立 BE 是为「5 种物品 + 通用电解液」**：现有 `GasMachineBlockEntity` 4 入槽不够用；6 入槽 + 1 个 8,000 mB 通用电解液罐（不区分钠 / 锂）+ 1 出槽一次覆盖 7 条配方，固态电芯配方免注液。
3. **纯受电 + 应力双输入**：FE 只进不出（`machine_fe_port`，`maxExtract=0`）与火力发电机组等电源互不依赖；应力口在 (6,0,0) 朝东，提供 32 / 40 / 48 / 64 SU 的辊压 / 卷绕动力，转速不足即暂停冻结。
4. **暖瓷 / 钢灰机体同族**：外露面由 v5k 暖瓷 / 钢灰通用件按功能分区（`dz:porcelain` / `dz:steel` / `kj:porcelain` / `dg:porcelain` / `jl:porcelain` / `yb` / `rg` / `zf` / `bp` / `mp` / `dy` / `hl` / `lq`），4 件专属件只在工艺段上做识别（铜 + 蓝青），与火力发电 / 压滤 / 化学池等新一系机器同一套视觉语言。
5. **不绑死电池本体**：电池方块（T0–T8 九档）全部单块、随放随用（放下即暴露 FE 能力），本机只负责 T2–T8 七种电芯生产，T0 / T1 不经本机。

## 十、实装落点与验证清单（§12 精简 · 本机相关部分）

> 当前状态：**尚未实装**。拍板后再按下列清单落地。

**待实装文件（建议）**

- `multiblock/BatteryCellLineSpec.java`（`MachineSpec` 登记进 `MachineSpecs.ALL`）
- `block/BatteryCellLineConsoleBlock.java`（`machine_console_battery_cell_line`）
- `blockentity/BatteryCellLineBlockEntity.java`（`MultiblockController` + `ContainerData` + `IHaveGoggleInformation`；6 物品入槽 + 1 个 8,000 mB 通用电解液罐 + 1 出槽；读现有 `MachineRecipe`；`MachineEnergyStorage` 纯受电 `maxExtract=0`）
- `menu/BatteryCellLineMenu.java` + `client/BatteryCellLineScreen.java`
- 注册：`ModV5Blocks` 追加 4 个 `v5s_bcl_*`；`ModBlockCapabilities` FLUID_IN 分支；`ModCreativeTabs`；`ClientSetup`（Screen）

**资源与数据**

- 4 件专属件方块状态 / 模型 / 贴图（`parts.py` 盒表与 `V5Shapes` 4 条一致；贴图手绘，每面 ≤7 色）
- 7 条 `machine_recipe`（machine = `battery_cell_line`）：`cell_sodium_ion` / `cell_lco_18650` / `cell_lfp_blade` / `cell_ncm_4680` / `cell_solid_state` / `cell_li_s` / `cell_supercap` —— 6 条需通用电解液 1,000 mB，`cell_solid_state` 免注液
- 新物品 `lco_cathode` / `sulfur_carbon_cathode` / `lithium_foil` 由电池侧新增（`ModBatteryMaterials`；贴图实装时以真实为准）
- lang zh/en、掉落表、JEI 机器配方页（复用 `machine_recipe` 类目 + 新催化剂）、手册第 24 页《储能电池》含本机一栏
- 蓝图「电芯装配线蓝图.nbt」（`gen_blueprint_gas.py` 蓝图安装表 +1）

**研究门禁收口（`工具/research_tree_data.py`）**

- `NODE_DEFS` 追加 9 个电池档位节点（T0–T8；含 `lco_storage` P3 r5 · 12 卡 / 16,000 FE / 120 s · 前置 lfp_blade_storage / organic_chemicals · 门禁 3；`li_s_storage` P4 r6 · 16 卡 / 24,000 FE / 150 s · 前置 solid_state_storage / organic_chemicals · 门禁 4）
- `MACHINE_STAGE['battery_cell_line'] = 'P2'`；`unlock.machine = battery_cell_line`、`unlock.console = craft_machine_console_battery_cell_line`
- `BATTERY_RECIPE_TO_NODE`：`cell_sodium_ion` → `sodium_ion_storage`；`cell_lco_18650` → `lco_storage`；`cell_lfp_blade` → `lfp_blade_storage`；`cell_ncm_4680` → `ncm_4680_storage`；`cell_solid_state` → `solid_state_storage`；`cell_li_s` → `li_s_storage`；`cell_supercap` → `supercapacitor_storage`
- `ResearchUiLayout.NODE_COUNT` → 60（树 61 节点 / 60 可研 / 372 门禁 / 174 前置边）；重跑 `gen_research_tree.py` / `reachability.py`（拓扑校验、0 阻塞）

**验证清单（实装后跑）**

- 静态校验：`check_model_solid` / `check_model_faces` / `check_blockstates` / `check_lang_keys` / `check_blueprint_installer`；`check_energy_sink.py --selftest`（含 h–k 注入）与全绿（`machine_fe_port` 纯受电 `maxExtract=0` 属受控豁免）
- 研究：`audit.py` / `reachability.py`（61 节点 / 60 可研、0 阻塞）
- 构造冒烟：BatteryCellLineSpec + ConsoleBlock + BE + Menu / Screen；4 个 `v5s_bcl_*` 注册
- 实机手测：7×3×4 成型检测（缺格 / 多格 / 错向）；6 端口朝向与端口反查；6 入槽 + 1 个 8,000 mB 电解液罐 + 1 出槽 GUI；7 条配方投料 / 缺料 / 缺液 / 缺电 / 转速不足 / 输出满 / 停机冻结（`cell_solid_state` 免注液）；FE 只进不出；应力 32 / 40 / 48 / 64 SU；无 GAS、无 FLUID_OUT；蓝图放置；JEI 机器配方页；手册第 24 页
- 依赖核对：与火力发电机组互不依赖（纯受电）；电池方块充放不依赖本机；T2–T8 电池合成需要电芯（来自本机）；T0 / T1 不经本机

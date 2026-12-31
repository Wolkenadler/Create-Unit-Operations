# DESIGN_BRIEF —— 氢氧燃料电池发电机组 fuel_cell_plant 重制（从 0 重新设计）

> 本文件是主会话交给子 agent 的完整交接。**先读完再动手**。
> 工程根：`C:/Users/ROG/Desktop/机械动力：工法`（下称 ROOT）。
> 工作目录：`预览/新一系-氢氧燃料电池-重制-20261229/`（下称 DIR）。**只写 DIR**，不改 src / 其它预览 / 工具。
> 不跑 gradle、不部署、不 commit。

## 0. 背景（用户要求）

- 上一场做过两套 7×4×4 氢氧燃料电池设计（`预览/新一系-氢氧燃料电池-20261229/` 暖瓷紧凑版、`-设计B-20261229/` 现代风），用户已**弃用**（"这个都弃用吧"）。
- 用户最新指示：
  1. **重新从 0 做**（新布局、新专属件、新贴图，旧 `fcp_cell / fcp_recovery / fcp_control` 与更早 5 件全部弃用，不复用盒表/贴图/文字）。
  2. **贴图仔细做，不要简单复制拉伸**（每面 16×16 独立手绘光栅画；不要让同一专属件大面积同面重复平铺）。
  3. **必要时用通用件或新增方块**（v5 通用件 19 件可自由用；专属件按需新增）。
  4. 仍遵守历次红线：不臃肿、空间不占满（留空气缝/开放感）、**地台 dz 只能铺在 y=0**、**不滥用折板顶 dg**（本设计干脆 0 个 dg）、先出设计 HTML 预览给用户看、不改 src。

## 1. 机器事实（冻结，不得改）

- id `fuel_cell_plant` · 中文 氢氧燃料电池发电机组 · 英文 Hydrogen-Oxygen Fuel Cell Power Plant
- 比火力发电机组（thermal_power_unit，13×9×6，最高 8,192 FE/t）高一级的清洁电站；研究节点 `fuel_cell_power`（P3 r5 · gas · 12 卡 / 16,000 FE / 120 s · 前置 thermal_power / steam_reformer / cryo_air_tower / electrolysis）。
- 运行数值（与旧预览一致）：
  - 原子单元：2 mB H₂ + 1 mB O₂ → 2 mB 水 + 16 FE（8 FE / mB H₂；电解水 12.8 FE/mB H₂ → 往返 62.5%，非永动机）
  - 满功率：u=1,024 单元/t → H₂ 2,048 mB/t + O₂ 1,024 mB/t → 水 2,048 mB/t + **16,384 FE/t**（2× 火电）
  - FE 缓冲 **128,000 FE**（只出不进，maxReceive=0、maxExtract=16,384）；应力 **128 SU**
  - 罐容：H₂ 32,000 / O₂ 16,000 / 水 32,000 mB
  - 8 状态：未成型 / 缺氢 / 缺氧 / 水满 / FE 满 / 应力不足 / 运行中 / 满功率
  - 满功率 ≈ 409.6 台电解池满速；FE 满缓冲 7.8 刻、H₂ 满罐 15.6 刻
- 6 个端口（坐标 (x,y,z) · facing，**固定**）：
  - `CONTROLLER` (3,0,3) S · `machine_console_fuel_cell_plant` · 中控台 K:S
  - `GAS_H2` (1,0,0) N · `machine_gas_port` · 只收 unit_operations:hydrogen
  - `GAS_O2` (5,0,0) N · `machine_gas_port` · 只收 unit_operations:oxygen（双 GAS 口按端口格号区分）
  - `FLUID_OUT` (0,0,3) S · `machine_fluid_port` · 只出 minecraft:water
  - `FE` (6,0,3) S · `machine_fe_port` · 纯输出
  - `STRESS` (0,0,1) W · `machine_stress_port` · 128 SU
- 尺寸 **7×4×4**（x0..6 / y0..3 / z0..3，正面朝南 z=3；包围盒 112 格）。

## 2. 已完成的专属件（parts.py，已通过 `RD.validate_special` 0 错）

文件：`DIR/_work/fuel_cell_plant/parts.py`（**已写好，不要再重写贴图**；如确有 bug 才小修，且必须保持 validate_special 0 错）。
5 件全新专属件（全部 facing="4"，布局用 `:S`，贴图按绝对面投影）：

| pid | token | 中文 / 英文 | 盒数 | 造型要点 |
|---|---|---|---|---|
| `fcp_stack` | `fs` | 燃料电池堆·下 / Fuel Cell Stack (Lower) | 4 | 底端板 (0,0,0)-(16,2,16) + 叠片芯下段 (1,2,1)-(15,16,15) + 东侧铜母排耳 (15,9,5)-(16,12,11)（对齐 mp 母排 y 9..12）+ 西侧冷却水接口短管 (0,5,6)-(1,11,10)（对齐分离器东接口） |
| `fcp_stack_top` | `fu` | 燃料电池堆·上 / Fuel Cell Stack (Upper) | 7 | 叠片芯上段 (1,0,1)-(15,12,15) + 上端板 (0,12,0)-(16,14,16) + 顶部正极汇流座 (5,14,5)-(11,16,11) + 四角拉杆螺帽 |
| `fcp_humidifier` | `fh` | 增湿配气器 / Gas Humidifier & Regulator | 4 | 配气基座 (0,0,0)-(16,4,16) + 西 H₂ 增湿筒 (2,4,3)-(7,16,13) + 东 O₂ 增湿筒 (9,4,3)-(14,16,13) + 平衡桥 (7,11,6)-(9,14,10)；正面双压力表（O₂ 蓝在左 col2..6 / H₂ 青在右 col9..13），背面进气百叶，东/西侧进气法兰，顶面双筒帽 |
| `fcp_separator` | `fw` | 气水分离器 / Water Separator | 5 | 裙座 (5,0,5)-(11,2,11) + 筒体 (2,2,2)-(14,12,14) + 封头 (4,12,4)-(12,15,12) + 放空短管 (7,15,7)-(9,16,9) + 东接口短管 (14,5,6)-(16,11,10)；正面蓝青水位观察窗（可见液面），背面散热肋 + 铜排水塞，西侧铜手轮阀 |
| `fcp_inverter` | `fi` | 逆变控制柜 / Inverter Cabinet | 3 | 柜体 (0,0,0)-(16,14,15) + 正面凸出门板 (2,2,15)-(14,12,16) + 顶部风罩 (3,14,3)-(13,16,16)?? → 以 parts.py 为准 (3,14,3)-(13,16,13)；暖瓷柜体 + 蓝青屏/状态灯/百叶/把手，背面双铜电缆格兰头，东侧铜母排接线板，西侧铰链 |

叠片外观：正面（南）铜集流板（亮 C / 暗 c）与石墨双极板（G / g）交替 13 层 + 两根钢拉杆（cols 1-2 / 13-14 的 S/x），下段底端板、上段顶板 + 铜极柱 + 四角螺帽。

## 3. 布局（主会话已定稿的草案，需要你落到 machine.json 并校验/微调）

`machine.json` 的 `layout` 字段（每层 `y=N`，每行是 z=0..3（北→南），每行 7 个 token（x=0..6 西→东））：

```
y=0
dz:porcelain GAS_H2:N dz:steel dz:porcelain dz:steel GAS_O2:N dz:porcelain
STRESS:W . dz:steel dz:porcelain . dz:porcelain .
. . . dz:porcelain . . .
FLUID_OUT:S dz:steel dz:porcelain K:S dz:porcelain dz:steel FE:S
y=1
kj:porcelain lq rg fh:S rg lq kj:porcelain
bp . fw:S fs:S mp fi:S .
. . . . . . .
. . . . . . .
y=2
kj:porcelain lq . yb:S . lq kj:porcelain
. . . fu:S . . .
. . . . . . .
. . . . . . .
y=3
kj:porcelain jl:steel jl:steel jl:steel jl:steel jl:steel kj:porcelain
. . . . . . .
. . . . . . .
. . . . . . .
```

设计意图（供 micro-adjust 时参考，不要破坏）：
- **从 0 的新构思**：7×4×4 开放式"门式钢架 + 中央单堆塔"电站——后墙一条门式桁架（两角 `kj:porcelain` 立柱 1..3 层 + 顶层 `jl:steel` 桁架梁）罩住气体处理带；正中央立一座 **2 格高燃料电池堆塔**（下 `fs` 上 `fu`，在 (3,1,1)/(3,2,1)）；背后 (3,1,0) 是增湿配气器 `fh`（双筒压力表，顶 (3,2,0) `yb:S` 仪表盘）；西侧 (2,1,1) 气水分离器 `fw`（其东接口短管接电堆西侧短管）；东侧 (4,1,1) `mp` 母排（三根铜排连接电堆东侧铜排耳 → 逆变柜）；(5,1,1) 逆变控制柜 `fi`；西端 (0,1,1) `bp` 泵站压在 STRESS 口上；后墙两角 (1,1..2,0)/(5,1..2,0) 各一列 `lq` 立式储罐（H₂ 西 / O₂ 东，压在 GAS 口上），中间 `rg` 管段 + `fh` 增湿器；**y=0 滑撬底板只铺 13 格 dz**（前/后边轨 + 中脊 (3,0,1)(3,0,2) + 设备下方支承）；**y=2 除水箱二层/仪表/堆上段/角柱外全空**；**y=3 只有后墙门式桁架 7 格**；**无 dg、无成片屋面、无实心墙**。
- 非空气预计 **45 格 / 112 = 40.2%**（y0=20、y1=12、y2=6、y3=7）；空气 67。目标区间：非空气 42–52、占比 ≤50%；dz 只 y=0；dg = 0 格；y≥2 层内同件（base+finish）占比 ≤45%；无 2×2 同款平铺（ff 等专属件也尽量检查）。
- 若 `RD.validate` 报错（例如几何未连通、支撑/朝向/端口规则），在**保持上述设计意图、端口坐标不变、尺寸不变**的前提下微调（例如给某格加/换 dz 支承、调整 facing 后缀、换 jl 饰面）；不要改端口坐标、不要改动 parts.py 盒表尺寸到与布局冲突。

## 4. 需要你交付的产物（都在 DIR 内）

1. `_work/fuel_cell_plant/machine.json`：字段 id / zh / en / size [7,4,4] / pitch / roles（["CONTROLLER","GAS","GAS","FLUID_OUT","FE","STRESS"]）/ signature / palette / notes / layout。文字要按**新设计**写（门式桁架 + 单堆塔 + 增湿配气器 + 气水分离器 + 逆变柜 + 5 件专属件 `v5s_fcp_stack / v5s_fcp_stack_top / v5s_fcp_humidifier / v5s_fcp_separator / v5s_fcp_inverter`（pid fcp_stack / fcp_stack_top / fcp_humidifier / fcp_separator / fcp_inverter）+ 通用件 lq/rg/bp/yb/mp/kj/jl/dz；旧 `fcp_cell/fcp_recovery/fcp_control` 全部弃用）。**不要残留"紧凑版/52 格/3 件/fs fw fx"等旧文案**。
2. `_work/fuel_cell_plant/design.md`：重写版设计说明（定位、签名剪影、主色饰面、逐层说明、端口表、5 件专属件、运行规格与配平、与火电对比、研究节点、实装落点与验证清单）。
3. 渲染产物（由 `gen_index.py` 生成）：
   - `_work/fuel_cell_plant/out/fuel_cell_plant_{main,back,front,east,west,north,top,nw}.png` 8 视角（`RD.render_cells`，az/el 参考旧预览）
   - `_work/fuel_cell_plant/out/parts/<pid>_3d.png`（单件 3D）与 `<pid>_faces.png`（六面 16×16 NEAREST 放大 6×，标 北/东/南/西/上/下）
   - `_work/fuel_cell_plant/out/summary.json`
4. `gen_index.py`：**幂等**生成器（重复运行输出一致），生成：
   - `index.html`：单文件离线（内嵌 base64 图片、0 外链）设计预览页，包含：页首标题/徽章 + 设计预览·尚未实装横幅；总览统计卡（7×4×4 / 非空气 / 模型盒子 / 5 件专属件 / 6 端口 / 16,384 FE/t / 62.5%）；3D 多角度渲染（main+back 大图 + 其余 6 张）；层图（每层表格 + 说明 + 建造材料表）；端口表；5 件专属件卡片（3D + 六面贴图 + 盒表 + 描述）；通用件图鉴（`merge_preview.kit_gallery()` 或旧 gen_index 的方式）；运行规格/状态机/配平表；与火电对比；研究节点；实装清单；取舍与问答。风格沿用旧预览（暗色卡片风，可直接复用旧 `gen_index.py` 的 CSS/EXTRA_CSS/辅助函数思路，但**文案必须全部按新设计重写**）。
   - `_plan.md`：与旧预览同风格的层图/端口/配平/研究/验证清单（含 19 件通用件表可复用 `_shared/kit.py`）。
   - 同步重写 `_work/fuel_cell_plant/design.md` 与 `out/summary.json`。
   - 不写 `预览/特色发电线路-20261229/`（不要碰旧规划页）。
5. 自检断言（写在 gen_index.py 的 main() 里）：端口坐标/朝向/数量；尺寸 7×4×4；非空气在 42–52 且 ≤50%；y≥1 无 dz；dg 数量 = 0；几何分量 1、悬空 0；专属件集合 = 上述 5 件；数值断言（16384 / 2048 / 1024 / 2048 / 128000 / 128 / 62.5% / 409.6 电解池 等）；HTML 基本合法性（无未闭合标签/无外链）；`RD.validate_special` 0 错。

## 5. 可复用参考（只读）

- 旧套件 `预览/新一系-氢氧燃料电池-20261229/gen_index.py`（2278 行）：有 `img_data / img_tag / faces_sheet / render_special / layer_table / build_material_table / svg_flow / validate_html` 等可直接抄改的辅助函数与 CSS；**但其中大量写死的"紧凑版/52/3 件/fcp_cell..."文案不可直接沿用**，凡与新设计不符的内容都要重写或删除；旧 `_shared/` 已复制到 DIR（`DIR/_shared/{kit.py, render.py, merge_preview.py}`，`render.py` 已扩展支持双 GAS 口 `GAS_H2/GAS_O2` 与 `FLUID_OUT`；`merge_preview.py` 有 `CSS`、`kit_gallery()`）。
- 旧 `machine.json` 字段格式参考（不要抄内容）。
- 渲染/校验 API：`RD.load_special('fuel_cell_plant')`（读 DIR 的 parts.py）、`RD.validate_special(SP)`、`RD.validate(machine, SP)`、`RD.render_cells(cells, SP, SIZE, az=, el=, W=, margin=)`、`RD.sp_raw_faces(p)`、`RD.parse_grid(layout)`。
- Python 运行环境：`python` 可用（Pillow 已装）。用 UTF-8 读写文件；写文件用 `newline="\n"`；stdout 可 `reconfigure(encoding="utf-8")`。
- 注意 Windows/Git Bash 下中文路径：在 Python 里用绝对路径字符串（`r"C:/Users/ROG/Desktop/机械动力：工法/..."`）最稳；不要把中文路径直接拼进 bash 命令行做 cp/rm，改为 Python `shutil`。

## 6. 验收（完成后你自检并汇报）

- `python DIR/gen_index.py` 跑通且**第二次运行输出字节一致**（幂等）。
- `RD.validate(machine, SP)` 0 错；统计与断言一致。
- 你自己用 Read 工具看几张渲染图（`out/fuel_cell_plant_main.png`、`_back.png`、`_front.png`、`_top.png`），确认：电堆塔 2 格高位于中央、门式桁架在后墙顶、增湿器双表在堆后、分离器在堆西、母排+逆变柜在堆东、无明显穿模/缺件/悬空。
- 汇报：最终 layout、统计（非空气/盒子/边/几何分量/各层格数/用件清单）、生成文件列表、任何偏离 DESIGN_BRIEF 的地方及原因。

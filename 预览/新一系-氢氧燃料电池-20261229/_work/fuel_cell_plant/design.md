# 氢氧燃料电池发电机组 `fuel_cell_plant` · 设计说明（从 0 重制 · 统一暖瓷满铺底座 + 开放设备 7×3×4）

> 设计预览 · 尚未实装。数值为冻结设计值（与旧预览一致）。2026-12-29 从 0 重制 + 第 4 版返工：7×3×4「统一暖瓷满铺平面底座 + 开放设备」——**每件专属件只用 1 格、绝不同款重复或竖叠**；共 15 件专属件（核心 5 件 + 缓冲 / 冷却 4 件 + 本次新增 6 件：板式散热器 / 调压器 / 排气放空筒 / 副产水储罐 / 直流汇流箱 / 氢气循环压缩机），通用件仅 dz / bp / mp / dy。

## 一、一句话定位

比火力发电机组（`thermal_power_unit`，13×9×6，最高 8,192 FE/t）更高一级的清洁电站：7×3×4 统一暖瓷满铺平面底座 + 开放设备机组（正面朝南 z=3），
吃 **H₂ + O₂（2:1 化学计量）** 产 **FE + 水**（PEMFC 质子交换膜燃料电池），
**满功率 16,384 FE/t（2× 火电 8,192）**、FE 缓冲 128,000 FE、副产水 1:1 回收（可回送电解池闭环）。

## 二、签名剪影

- **7×3×4 「统一暖瓷满铺底座 + 开放设备」**（x0..6 / y0..2 / z0..3，正面 z=3 朝南；非空气 46 / 84 = 54.8%，空气 38 / 45.2%，dg 0 格）：
  - **满铺平面底座（y=0，28 格全实格、统一 `dz:porcelain`）**：底层 7×4 一整块暖瓷平面铺满——22 格同饰面 `dz:porcelain` 连纹成一整块平面 + 6 个接口 / 中控（K · GAS_H2 · GAS_O2 · FLUID_OUT · FE · STRESS），不留任何空气洞；dz 只铺在 y=0。
  - **后墙气源侧（z=0）**：y=1 `. cp:N h2:N fh:N o2:N dy .`——H₂ 循环压缩机 `cp`（(1,1,0)）· H₂ 缓冲罐 `h2`（压在 GAS_H2 上方，氢青识别带 + 正面压力表）· 增湿配气器 `fh`（双筒双表）· O₂ 缓冲罐 `o2`（压在 GAS_O2 上方，氧蓝识别带 + 压力表盘 + 东侧阀座）· 压缩机电机 `dy`（(5,1,0)，出轴朝西接 o2 东阀座）。y=2：`(2,2,0) tc:N` 储罐顶帽（落在 h2 顶出气短管上）· `(3,2,0) wt:S` 副产水储罐（落在 fh 顶，转 180° 水位窗朝北）· `(4,2,0) pr:N` 调压器（落在 o2 顶出气短管上，双膜头调压腔 + 正面压力表）。
  - **中排工艺线（z=1）**：y=1 `bp · 空气 · fw:N · fs:N · mp · fi:N · 空气`——`bp` 泵站压在 STRESS 口上 · `fw` 气水分离器（东短管接电堆西侧短管，正面蓝青水位窗）· 中央 `fs` 电堆下段 · `mp` 铜母排（接电堆东侧铜母排耳 → 逆变柜）· `fi` 逆变柜（正对 FE 口）。y=2：`(2,2,1) ex:N` 排气放空筒（落在 fw 顶部放空短管上，百叶筒身 + 防雨帽）· `(3,2,1) fu:N` 电堆上段（与 fs 组成 2 格高中央堆塔）。
  - **前排（z=2）**：y=1 `(1,1,2) rd:N` 板式散热器（正面水平翅片 + 西侧铜手轮）· `(6,1,2) dc:N` 直流汇流箱（正面断路器 / 铜汇流排 / 指示灯）；y=2 `(1,2,2) cf:N` 空冷散热风扇（落在 rd 顶部出风筒上，正面圆形风扇护罩）。
  - **不封顶、dg 0 格**：y=1 共 12 格、y=2 共 6 格——全部为功能设备；15 件专属件各只用 1 格、通用件仅 dz 22 + bp 1 + mp 1 + dy 1，无任何同款重复堆叠。
- **自西向东的能源流**：STRESS 应力 / bp 泵 → H₂ / O₂ 缓冲罐（h2 / o2）→ 增湿配气 fh（顶副产水罐 wt）→ 中央 fs+fu 堆塔 → fw 气水分离（顶排气放空筒 ex）→ 东侧 mp 铜母排 → fi 逆变柜 → 直流汇流箱 dc → FE 出电；副产水经 fw → 南侧 FLUID_OUT 出；板式散热器 rd + 空冷风扇 cf 为电堆散热，氢气循环压缩机 cp + 电机 dy 驱动气源增压。
- **正面 z=3**：y=0 水口 · dz · dz · 中控台 K · dz · dz · FE 口；y=1 泵 / 板式散热器 / 分离器 / 电堆下段 / 母排 / 逆变柜 / 直流汇流箱；y=2 空冷风扇 / 排气放空筒 / 电堆上段 / 调压器。
- **背面 z=0**：y=0 dz · GAS_H2 · dz · dz · dz · GAS_O2 · dz；y=1 `cp:N h2:N fh:N o2:N dy`；y=2 `tc:N · wt:S · pr:N`。

## 三、主色饰面

- **主色：暖瓷白 `porcelain`**：y=0 满铺底座 `dz:porcelain`（22 格，同饰面连纹成一整块平面）、`fi` 逆变控制柜暖瓷柜体。
- **辅色：钢灰 `steel`**：燃料电池堆 `fs` / `fu` 钢端板与叠片芯、增湿配气器 `fh`、气水分离器 `fw`、H₂ 缓冲罐 `h2`、O₂ 缓冲罐 `o2`、空冷散热风扇 `cf`、储罐顶帽 `tc`、板式散热器 `rd`、调压器 `pr`、排气放空筒 `ex`、副产水储罐 `wt`、直流汇流箱 `dc`、氢气循环压缩机 `cp`、泵站 `bp`、电机 `dy`、母排 `mp`。
- **点缀：紫铜**（电堆铜集流板 / 东侧母排耳、`mp` 三根铜排、`fi` 铜母排接线板与电缆格兰头、`fw` 排水塞与西侧手轮阀、`h2` / `o2` 安全阀接管与手轮、`cf` 轮毂与电缆格兰头、`rd` 集管与放水阀、`pr` 出口弯管与手轮、`ex` 取样口、`wt` 排水阀与出水法兰、`dc` 汇流排与电缆格兰头、`cp` 蜗壳轮毂、`tc` 放空旁路、`fu` 顶部铜极座）+ **蓝青玻璃 `gblue`**（`fw` 水位观察窗、`wt` 蓝青水位观察窗、`fi` 显示屏与状态灯、`fs` 西侧观察窗、`fh` 双筒观察口）+ **氢青**（H₂ 罐 / 筒识别带）/ **氧蓝**（O₂ 罐 / 筒识别带）识别色。
- 15 件专属件每件每面 16×16 独立手绘、每面 3–7 色、无孤立像素、六面互不雷同（maxch ≤238，全部过 `audit_grid` 与 `RD.validate_special`）；通用件自带连纹与饰面。

## 四、逐层说明

> x 0..6 西→东；z 0..3 北（后）→ 南（前 / 正面 z=3）；y 0..2 下→上。非空气 46 / 84 = 54.8%（空气 38）；地台 dz 只在 y=0（22 格，统一 `dz:porcelain`）；dg 0 格。

**y=0 满铺平面底座层（28 格 = 22 格统一 `dz:porcelain` 地台 + 6 接口 / 中控，整层实格、不留空气洞）**

```
z=0  dz:porcelain  GAS_H2:N  dz:porcelain  dz:porcelain  dz:porcelain  GAS_O2:N  dz:porcelain
z=1  STRESS:W  dz:porcelain  dz:porcelain  dz:porcelain  dz:porcelain  dz:porcelain  dz:porcelain
z=2  dz:porcelain  dz:porcelain  dz:porcelain  dz:porcelain  dz:porcelain  dz:porcelain  dz:porcelain
z=3  FLUID_OUT:S  dz:porcelain  dz:porcelain  K:S  dz:porcelain  dz:porcelain  FE:S
```

- 全层统一暖瓷 `dz:porcelain`：地台纹理横向连纹，拼成一整块平面底座；前边轨 z=3：水出口 `FLUID_OUT:S (0,0,3)` · 中控台 `K:S (3,0,3)` · FE 出电口 `FE:S (6,0,3)`；后边轨 z=0：双气口 `GAS_H2:N (1,0,0)` / `GAS_O2:N (5,0,0)`。
- 6 个接口全部外圈 y=0 朝外，两两曼哈顿距离最小 2（GAS_H2×STRESS、FLUID_OUT×STRESS），其余 ≥3。

**y=1 开放设备层（12 格；z=3 全空）**

```
z=0  .  cp:N  h2:N  fh:N  o2:N  dy  .
z=1  bp  .  fw:N  fs:N  mp  fi:N  .
z=2  .  rd:N  .  .  .  .  dc:N
z=3  .  .  .  .  .  .  .
```

- 后墙 z=0：`cp:N (1,1,0)` 氢气循环压缩机 · `h2:N (2,1,0)` H₂ 缓冲罐（压在 GAS_H2 上方）· `fh:N (3,1,0)` 增湿配气器 · `o2:N (4,1,0)` O₂ 缓冲罐（压在 GAS_O2 上方）· `dy (5,1,0)` 压缩机电机（出轴朝西接 o2 东侧阀座）。
- 中排 z=1：`bp (0,1,1)` 泵站压在 STRESS 口上 · (1,1,1) 空气缝 · `fw:N (2,1,1)` 气水分离器（东接口短管接 `fs` 西侧短管，正面蓝青水位窗）· `fs:N (3,1,1)` 燃料电池堆·下 · `mp (4,1,1)` 母排（三根铜排：西接电堆东侧铜母排耳、东接逆变柜）· `fi:N (5,1,1)` 逆变控制柜（正对 FE 口）。
- 前排 z=2：`rd:N (1,1,2)` 板式散热器（正面水平翅片，西侧紫铜放水手轮）· `dc:N (6,1,2)` 直流汇流箱（正面断路器拨杆 / 铜汇流排 / 指示灯，位于 FE 口斜后方）。

**y=2 顶部设备层（6 格；其余 22 格全空）**

```
z=0  .  .  tc:N  wt:S  pr:N  .  .
z=1  .  .  ex:N  fu:N  .  .  .
z=2  .  cf:N  .  .  .  .  .
z=3  .  .  .  .  .  .  .
```

- 后墙：(2,2,0) `tc:N` 储罐顶帽（落在 h2 顶出气短管上）· (3,2,0) `wt:S` 副产水储罐（落在 fh 顶，转 180° 水位窗朝北，蓝青观察窗）· (4,2,0) `pr:N` 调压器（落在 o2 顶出气短管上，双膜头调压腔 + 正面压力表）。
- 中排：(2,2,1) `ex:N` 排气放空筒（落在 fw 顶部放空短管上）· (3,2,1) `fu:N` 电堆上段（压在 fs 上组成 2 格高中央堆塔）。
- 前排：(1,2,2) `cf:N` 空冷散热风扇（落在 rd 顶部出风筒上，正面圆形风扇护罩）；其余全空——开放设备、不封顶、dg 0 格。

**用件统计**：`dz:porcelain`×22、`bp`×1、`mp`×1、`dy`×1、`fs:N`×1（fcp_stack）、`fu:N`×1（fcp_stack_top）、`fh:N`×1（fcp_humidifier）、`fw:N`×1（fcp_separator）、`fi:N`×1（fcp_inverter）、`h2:N`×1（fcp_h2_tank）、`o2:N`×1（fcp_o2_tank）、`cf:N`×1（fcp_cooling_fan）、`tc:N`×1（fcp_tank_cap）、`rd:N`×1（fcp_radiator）、`pr:N`×1（fcp_regulator）、`ex:N`×1（fcp_exhaust）、`wt:S`×1（fcp_water_tank）、`dc:N`×1（fcp_dc_box）、`cp:N`×1（fcp_compressor），另中控台 ×1、端口 ×5 = 46 格；模型盒子 126、接触边 180、几何分量 1（悬空 0）。

## 五、端口表（坐标 (x,y,z) · facing）

| 端口 | 角色 | 坐标 | facing | 方块 | 说明 |
|---|---|---|---|---|---|
| `CONTROLLER` | `CONTROLLER` | `(3,0,3)` | S 朝南 | `machine_console_fuel_cell_plant` | 正面居中基座 · 专用 GUI：H₂/O₂/水三罐 + FE 缓冲 + 功率/效率 + 应力 RPM + 状态灯 |
| `GAS_H2` | `GAS` | `(1,0,0)` | N 朝北 | `machine_gas_port` | 后墙西侧基座（H₂ 缓冲罐正下方）· 氢气进（只收 `unit_operations:hydrogen`；H₂ 罐 32,000 mB，只进不出） |
| `GAS_O2` | `GAS` | `(5,0,0)` | N 朝北 | `machine_gas_port` | 后墙东侧基座（O₂ 缓冲罐正下方）· 氧气进（只收 `unit_operations:oxygen`；O₂ 罐 16,000 mB，只进不出） |
| `FLUID_OUT` | `FLUID_OUT` | `(0,0,3)` | S 朝南 | `machine_fluid_port` | 正面西端基座 · 副产水出（只出 `minecraft:water`；水罐 32,000 mB；满则停堆） |
| `FE` | `FE` | `(6,0,3)` | S 朝南 | `machine_fe_port` | 正面东端基座（fi 逆变柜 / dc 直流汇流箱前下方）· 纯输出（`maxReceive=0`；`maxExtract=16,384 FE/t`；缓冲 128,000 FE） |
| `STRESS` | `STRESS` | `(0,0,1)` | W 朝西 | `machine_stress_port` | 西侧基座（bp 泵站正下方）· 应力输入 128 SU（循环泵 / 压缩机 / 冷却水泵；转速 0 → 停堆） |

6 个接口两两不相邻（最小曼哈顿距离 2：GAS_H2×STRESS、FLUID_OUT×STRESS）。双 GAS 口均为既有 `machine_gas_port`：`MachineSpec` 只对已实现端口 (ITEM/FE/STRESS) 强制唯一，GAS 可多格；新 BE 按 `found.portCell()` 区分 H₂ / O₂ 罐。

## 六、15 件专属件（核心 5 + 缓冲 / 冷却 4 + 本次新增 6；每件只用 1 格）

| token | pid | 方块 id | 中文 / 英文 | 盒数 | 造型要点 |
|---|---|---|---|---|---|
| `fs` | `fcp_stack` | `v5s_fcp_stack` | 燃料电池堆·下 / Fuel Cell Stack (Lower) | 4 | 钢底端板（满宽）+ 石墨 / 紫铜叠片芯下段（四周内收 1px，正面铜集流板 / 石墨双极板交替 13 层 + 两根钢拉杆）+ 东侧铜母排耳（对齐 mp）+ 西侧冷却水接口短管（对齐 fw 东短管）；北面双气路入口法兰，西面蓝青观察窗，底面十字垫 + 铜排水塞 |
| `fu` | `fcp_stack_top` | `v5s_fcp_stack_top` | 燃料电池堆·上 / Fuel Cell Stack (Upper) | 7 | 叠片芯上段 + 钢上端板（满宽）+ 顶部铜正极汇流座 + 四角拉杆螺帽；北面泄压口，东面铜极柱 + 铜夹具，顶面铜汇流座 + 排气孔 |
| `fh` | `fcp_humidifier` | `v5s_fcp_humidifier` | 增湿配气器 / Gas Humidifier & Regulator | 4 | 钢配气基座 + 西 H₂ 增湿筒 / 东 O₂ 增湿筒 + 顶部平衡桥；正面双压力表（左 O₂ 蓝 / 右 H₂ 青），背面双筒进气百叶，东 / 西侧进气法兰，顶面双筒帽 |
| `fw` | `fcp_separator` | `v5s_fcp_separator` | 气水分离器 / Water Separator | 5 | 裙座 + 圆柱筒体 + 上封头 + 顶部放空短管 + 东侧接口短管；正面蓝青水位观察窗，背面散热肋 + 紫铜排水塞，西侧紫铜手轮阀，顶面封头同心环 |
| `fi` | `fcp_inverter` | `v5s_fcp_inverter` | 逆变控制柜 / Inverter Cabinet | 3 | 暖瓷柜体 + 正面凸出门板（蓝青显示屏带波形 / 状态灯 / 百叶 / 把手）+ 顶部风罩格栅；背面竖向散热槽 + 双铜电缆格兰头，东侧铜母排接线板，西侧门铰链 + 琥珀警示牌 |
| `h2` | `fcp_h2_tank` | `v5s_fcp_h2_tank` | H₂ 缓冲罐 / H₂ Buffer Tank | 5 | 满宽钢裙座 + 立式圆筒（氢青识别带 + 竖高光）+ 肩部封头 + 顶部出气短管（贴 y=16）+ 正面压力表盒；背面补气法兰，东侧紫铜安全阀接管，西侧紫铜放空手轮，顶面同心肩环 + 氢青顶口 |
| `o2` | `fcp_o2_tank` | `v5s_fcp_o2_tank` | O₂ 缓冲罐 / O₂ Buffer Tank | 7 | 满宽钢座板 + 两级台阶方筒（氧蓝识别带）+ 封头 + 顶部出气短管（贴 y=16）+ 东侧氧蓝阀座 + 正面压力表盘盒；背面补气法兰，西侧人孔盖 + 琥珀警示牌，顶面氧蓝顶口 |
| `cf` | `fcp_cooling_fan` | `v5s_fcp_cooling_fan` | 空冷散热风扇 / Air Cooling Fan | 4 | 满宽钢底座 + 机壳 + 正面圆形风扇护罩框（同心护圈 + 4 叶片 + 紫铜轮毂）+ 顶部出风筒；背面电机罩 + 紫铜电缆格兰头，东侧竖鳍 + 接管法兰，西侧横鳍 + 紫铜弯管，顶面格栅 |
| `tc` | `fcp_tank_cap` | `v5s_fcp_tank_cap` | 储罐顶帽 / Tank Vent Cap | 4 | 满宽底法兰 + 阀颈（正面百叶）+ 防雨帽檐（琥珀警示条）+ 放空短管；背面圆形泄压阀，西侧紫铜放空旁路，顶面中央放空口，底面密封环 |
| `rd` | `fcp_radiator` | `v5s_fcp_radiator` | 板式散热器 / Plate Fin Radiator | 5 | 满宽钢底座 + 水平翅片芯体（正面密集翅片 + 竖向拉杆）+ 东 / 西两侧水室 + 顶部出风筒（贴 y=16，可托空冷风扇）；背面竖翅 + 紫铜集管，东侧接管法兰，西侧紫铜放水手轮，顶面出风筒方口 |
| `pr` | `fcp_regulator` | `v5s_fcp_regulator` | 调压器 / Gas Pressure Regulator | 6 | 满宽底法兰 + 下阀体 + 东 / 西双膜头调压腔 + 顶部阀杆座（贴 y=16）+ 正面压力表盘；背面出口法兰，东侧紫铜出口弯管，西侧紫铜手轮，顶面双膜头圆顶 |
| `ex` | `fcp_exhaust` | `v5s_fcp_exhaust` | 排气放空筒 / Exhaust Vent Stack | 4 | 满宽底法兰 + 细高筒身（正面百叶 + 筒箍）+ 防雨裙（正面琥珀警示条）+ 防雨帽（贴 y=16）；背面圆形泄压挡板，西侧紫铜取样口，顶面中央放空口 |
| `wt` | `fcp_water_tank` | `v5s_fcp_water_tank` | 副产水储罐 / Product Water Tank | 5 | 满宽钢底座 + 方罐体 + 顶部人孔（贴 y=16）+ 正面蓝青水位观察窗（可见液面与液位刻度，贴 z=16）+ 东侧出水口法兰；背面爬梯 + 紫铜排水阀 + 琥珀警示牌，西侧人孔盖 + 液位标尺 |
| `dc` | `fcp_dc_box` | `v5s_fcp_dc_box` | 直流汇流箱 / DC Combiner Box | 4 | 满宽钢底座 + 钢灰柜体 + 正面凸出门板（4 路断路器拨杆 + 紫铜汇流排 + 指示灯 / 标签 / 把手）+ 顶部走线罩（贴 y=16）；背面散热槽 + 三只紫铜电缆格兰头 + 琥珀警示牌，东侧散热鳍 + 紫铜馈线管，西侧门铰链 + 接地铜排 |
| `cp` | `fcp_compressor` | `v5s_fcp_compressor` | 氢气循环压缩机 / H₂ Recirculation Compressor | 5 | 满宽钢底座 + 西侧电机筒（冷却鳍 + 接线盒）+ 东侧蜗壳压头（圆形端盖 + 紫铜轮毂）+ 顶部出气口（贴 y=16）+ 东侧出气嘴；背面风扇罩 + 加强肋，西侧电机尾罩格栅，顶面压头顶 + 电机顶鳍 |

**朝向约定**：十五件均按「南面 = 正面」建模（`parts.py` 的 raw south = 正面，east = +X）。布局以 `:N`（facing 0，不旋转）摆放时正面朝世界南面（z=3）：`fw` 东短管接 `fs` 西短管、`fs` 东母排耳接 `mp` 铜排、`fi` 东接线板朝东、`h2` / `o2` 正面压力表朝南、`rd` / `dc` / `pr` 正面朝南；副产水储罐 `wt:S` 转 180°（落在 fh 顶、水位窗朝北，背面可见）。

## 七、运行规格与配平

- **BE**：`FuelCellPlantBlockEntity`（`MultiblockController` + `ContainerData` + `IHaveGoggleInformation`）；H₂ 罐 32,000 mB、O₂ 罐 16,000 mB、水罐 32,000 mB、FE 缓冲 128,000 FE（只出不进，`maxExtract=16,384`）；应力 128 SU。
- **电堆单元**：1 单元 = 2 mB H₂ + 1 mB O₂ → 2 mB 水 + 16 FE。每刻 `u = min(1,024, FE 余量//16, H₂//2, O₂, 水余量//2)`；u≥1 时原子扣气 / 产水 / 发电；u=0 停堆。
- **满功率**：u=1,024 → H₂ 2,048 mB/t + O₂ 1,024 mB/t → 水 2,048 mB/t + 16,384 FE/t（每 20 刻 40,960 H₂ + 20,480 O₂ → 327,680 FE + 40,960 水）。
- **状态**：未成型 / 缺氢 / 缺氧 / 水满 / FE 满 / 应力不足 / 运行中 / 满功率；停堆不扣气、不产水、不发电、不占应力。

| 来源 | 配方 / 机器 | 投入 | 产出 | 氢成本 | 结论 |
|---|---|---|---|---|---|
| 电解水 | `electrolysis_water` · 电解池（已实装） | 水 500 mB + 6,400 FE（100 刻 × 64 FE/t） | H₂ 500 + O₂ 250 | 12.8 FE / mB H₂ | 闭环：500 H₂ + 250 O₂ → 4,000 FE + 500 水；往返 62.5%，净 −2,400 FE/批，水闭环 |
| 氯碱 | `chlor_alkali` · 电解池（已实装） | NaCl 液 1000 mB + 6,400 FE | Cl₂ 500 + H₂ 500 + NaOH 1000 | 副产 ≈ 0 | 副产氢消纳：500 H₂ → 4,000 FE（另需 250 O₂） |
| 蒸汽重整 | `gas_reform_coal_gasify` + `boil_steam` · 蒸汽重整炉（已实装） | 1 煤 + 水 1000 mB + 6,840 FE | CO 1000 + H₂ 1000 | 6.84 FE/mB + 1 煤 | 1000 H₂ → 8,000 FE < 烧煤 64,000 FE：宜进化工，不作主力发电 |
| 大气收集 + 空分 | `gas_air_collect` · 大气收集机 / 深冷空分塔（已实装） | 空气 4000 mB + 2,400 FE · 160 刻 · 32 SU | O₂（空分档） | 空分能耗待核 | 仅在无电解氢时补 O₂ |

**净能量回报**：8 FE / mB H₂ ÷ 12.8 FE / mB H₂ = **62.5%**（电解闭环净 −2,400 FE/批）。满功率 16,384 FE/t 需 H₂ 2,048 mB/t ≈ 409.6 台电解池满速（每台 5 mB/t）或 409.6 台氯碱池副产；单台 256 RPM 气泵管网约 128 mB/t → 需 ≥16 路并联气泵 / 高压储罐阵列（待实测）。占地功率密度 16,384 ÷ 46 = 356.17 FE/t/非空气格（火电 21.45 → 16.6×；包围盒口径 195.05 vs 11.67 → 16.7×）；非空气 46 / 84 = 54.8%，空气 38。

## 八、与火力发电机组对比

| 对比项 | 火力发电机组 `thermal_power_unit`（已实装） | 氢氧燃料电池发电机组 `fuel_cell_plant`（设计预览 · 从 0 重制） |
|---|---|---|
| 研究 | thermal_power · P2 r3 · metal · 8 卡 / 8,000 FE / 75 s | fuel_cell_power · P3 r5 · gas · 12 卡 / 16,000 FE / 120 s（建议） |
| 尺寸 / 非空气 | 13×9×6 / 382 格 | 7×3×4 / 46 格（包围盒 84；非空气 54.8% / 空气 38；y=0 满铺 28 格统一 dz:porcelain、dz 只铺 y=0 22 格、dg 0 格） |
| 满功率 | 8,192 FE/t（封顶） | 16,384 FE/t（2×） |
| FE 缓冲 | 128,000 FE（满功率 15.6 刻） | 128,000 FE（满功率 7.8 刻） |
| 输入 | 物品燃料 + 液体燃料 + 水（起烧扣 ceil(b/8) mB） | H₂ 2,048 mB/t + O₂ 1,024 mB/t（满功率）；无需进水 |
| 副产 | 无（烟囱排烟） | 副产水 2,048 mB/t（可回电解闭环） |
| 其他条件 | 无应力 / 无气体口 | STRESS 128 SU + 双 GAS 口 + FLUID_OUT |
| 效率口径 | E = round(64,000 × (b/1600)^1.2)，S=128，d = max(1, round(b/128)) | 8 FE / mB H₂（电解 12.8 → 62.5%） |
| 占地功率密度 | 21.45 FE/t/非空气格（包围盒 11.67） | 356.17 FE/t/非空气格（包围盒 195.05） |
| 定位 | 前期到中期主力：吃料便宜、搭好就烧 | P3 清洁高效 / 储能调峰（往返 62.5%）/ 副产氢消纳 |

## 九、研究节点（建议）

- 节点：`fuel_cell_power`（氢氧燃料电池 · gas 分支 · **P3 r5** · 12 卡 / 16,000 FE / 120 s · 样件 `unit_operations:graphite_electrode`）
- 前置：`thermal_power`（P2 r3）、`steam_reformer`（P1 r2）、`cryo_air_tower`（P1 r2）、`electrolysis`（P0 r1）
- 解锁：氢氧燃料电池发电机组中控台（`machine_console_fuel_cell_plant`）+ 15 件 `v5s_fcp_*` 专属件 + `fuel_cell_plant` 机器登记 + 蓝图 / 手册条目
- `MACHINE_STAGE['fuel_cell_plant'] = 'P3'`；`MACHINE_SPEC['fuel_cell_plant'] = (46, 38, 0)`；树总量 61 → 62（+1）。

## 十、实装落点与验证清单（拍板后）

- 新增：`multiblock/FuelCellPlantSpec.java`、`block/FuelCellPlantConsoleBlock.java`、`blockentity/FuelCellPlantBlockEntity.java`（H₂ 32,000 / O₂ 16,000 / 水 32,000 mB、FE 128,000；双 GAS 按端口格号分罐；FE 只出不进）、`menu/FuelCellPlantMenu.java`、`client/FuelCellPlantScreen.java`
- 注册：`ModV5Blocks` 追加 15 个 `v5s_fcp_*`（stack / stack_top / humidifier / separator / inverter / h2_tank / o2_tank / cooling_fan / tank_cap / radiator / regulator / exhaust / water_tank / dc_box / compressor）；`ModBlockCapabilities` 气体口 / 流体口 / FE 口各加 `FuelCellPlantBlockEntity` 分支；`ModCreativeTabs`；`ClientSetup`
- 资源：15 件专属件方块状态 / 模型 / 贴图（`parts.py` → 生成器）、中控台配方 `craft_machine_console_fuel_cell_plant`（建议）、lang、掉落表、JEI、手册、蓝图「氢氧燃料电池发电机组蓝图.nbt」
- 研究：`工具/research_tree_data.py` 追加 `fuel_cell_power`；`MACHINE_STAGE` / `MACHINE_CONSOLE_RID` / `MACHINE_SPEC`；`ResearchUiLayout.NODE_COUNT` 61 → 62；重跑 `gen_research_tree.py` / `reachability.py`
- 静态校验：`check_model_solid` / `check_model_faces` / `check_blockstates` / `check_lang_keys` / `check_blueprint_installer`；`check_energy_sink.py --selftest`
- 研究：`audit.py` / `reachability.py`（62 节点、0 阻塞）
- 构造冒烟：FuelCellPlantSpec + ConsoleBlock + BE + Menu / Screen；15 个 `v5s_fcp_*` 注册
- 实机手测：7×3×4 成型；6 端口朝向与反查（双 GAS 口区分）；H₂/O₂ 只收对应纯气；u = min(...) 逐刻配平；缺氢 / 缺氧 / 水满 / FE 满 / 应力不足停堆与恢复；FE 只出不进；水回电解闭环；蓝图放置；JEI；手册
- 性能：满功率 2,048 mB/t H₂ 的气管吞吐（≈410 台电解池 / ≥16 路并联气泵 / 储气罐直连）实测；16,384 FE/t 输出需 4 面 CA 大连接器（4×5,000 = 20,000）

## 十一、返工与微调说明（第 4 版）

1. **去掉所有同款重复 / 竖叠**：第 3 版里的空冷风扇 6 格（三座 2 格高风扇塔）、储罐顶帽 4 格、压缩机电机 2 格、逆变柜 2 格全部取消——现在**每件专属件 pid 在布局中最多只用 1 格**，通用件除满铺 `dz` 外每种最多 1 格（`bp` 1 / `mp` 1 / `dy` 1）。
2. **新增 6 件各不相同的专属件**（原 5 件核心件贴图盒表未动；h2 / o2 / cf / tc 各保留 1 格并改造用途）：
   - `v5s_fcp_radiator` 板式散热器（`rd`）：满宽底座 + 水平翅片芯体 + 东西水室 + 顶部出风筒（(1,1,2)，上叠 1 格 `cf`）；
   - `v5s_fcp_regulator` 调压器（`pr`）：双膜头调压腔 + 顶阀杆 + 正面压力表（(4,2,0)，落在 O₂ 罐顶）；
   - `v5s_fcp_exhaust` 排气放空筒（`ex`）：百叶筒身 + 防雨裙 + 防雨帽（(2,2,1)，落在 fw 顶部放空短管上）；
   - `v5s_fcp_water_tank` 副产水储罐（`wt`）：方罐 + 蓝青水位观察窗 + 人孔 + 东出水口（(3,2,0)，落在 fh 顶，转 180° 水位窗朝北）；
   - `v5s_fcp_dc_box` 直流汇流箱（`dc`）：断路器拨杆 / 铜汇流排 / 指示灯门板 + 顶走线罩（(6,1,2)）；
   - `v5s_fcp_compressor` 氢气循环压缩机（`cp`）：电机筒 + 蜗壳压头 + 顶出气口（(1,1,0)）。
   每件每面 16×16 独立手绘、每面 3–7 色、无孤立像素、六面互不雷同、maxch ≤238，过 `RD.validate_special`。
3. **内容靠「不同」撑起**：y=1 12 格（后墙 5 + 中排 5 + 前排 2）、y=2 6 格（6 件各不相同、各落在一座设备顶上：tc / wt / pr / ex / fu / cf）；非空气 46 / 84 = 54.8%（52–62% 目标区间）；无任何同款相邻或竖叠（断言：每专属件 pid 计数 ≤1、每非 dz 通用件 pid 计数 ≤1）。
4. 保持 7×3×4、y=0 28 格统一暖瓷满铺、端口与数值全部不变。

# 灌装台 `bottling_station` / Bottling Station · 设计说明

> 交付目录：`预览/新一系-气体-20261227/_work/bottling_station/`
> 文件：`_info.md`（功能档案）· `machine.json`（层图）· `parts.py`（专属件 3 件）· `design.md`（本文件）· `out/summary.json` + `out/bottling_station_main.png` + `out/bottling_station_back.png`（`render.py` 生成）

## 1. 一句话定位

**1970s 砖红搪瓷灌装泵站**：背面砖色灌装柜 + 砖色折板顶做背景墙，前置 5 格灌装线（左进料滚轮 → 中央卡座与正上方灌装压头 → 右出料滚轮），右端是「增压泵 + 配气联箱」叠成的泵站柱；气体从背面底座 `GAS` 口进、经泵与联箱从东侧横跨的管段送进压头侧面进气口——**空瓶左进 → 压头灌装 → 满瓶右出；满瓶也可倒放，气体经 `GAS` 口回管网**。

- 机器 id：`bottling_station`；中文「灌装台」；英文「Bottling Station」；
- 中控台：`machine_console_bottling_station`；蓝图：`灌装台蓝图.nbt`；
- 配方类型：`unit_operations:machine_recipe`（与其它 7 台气体机器同一套框架，非单方块专用 BE）；
- 驱动：**应力驱动的小型灌装泵站**（`STRESS` 驱动增压泵 / 灌装压头下压与夹紧、滚轮台；`FE` 供中控台、电磁阀与联箱调压 / 指示电路；不加热）。

## 2. 签名剪影 / 主色占比

- **签名剪影**：5 宽 × 3 深 × 4 高，整机高 4 格（顶到折板顶最高处 3.56 格）。
  - 背面一堵 5×2 **砖色灌装柜**（`dz:brick` ×10），顶上 5 格**砖色单坡折板顶**（`dg:brick:S` ×5，南低北高）；
  - 正面 z=1 一列五格灌装线：`gl:N` 进料滚轮 → `bn:S` 灌装卡座 → `gl:N` 出料滚轮 → `bp:S` 增压泵；
  - 卡座正上方悬停 `bf:S` 灌装头；压头东侧经 `rg:N` 管段横跨出料滚轮上方，接右端叠在泵上的 `bm:S` 配气联箱；
  - 右高左低（右端泵站柱 + 屋顶、中央压头、左端滚轮与空台面），不对称但稳重；无窗、无霓虹、无警戒斜纹。
- **主色**：砖红搪瓷 `brick`（`dz:brick` 19 格 + `dg:brick` 5 格 = **24/37 非空气格 ≈ 64.9%**）。
  - 按渲染外露面面积统计（同 `render.py` 取面方式）：**砖色 13 072 px²，占总外露面 51.6%；剔除 6 个标准端口 + 中控台方块（固定外部件，4 864 px²，19.2%）后，占整机自建外露面 63.9%**；
  - 其余：专属件 3 件 14.4%（钢灰机身）、`gl` 滚轮 2 格 7.6%（石墨蓝灰 `dark`）、`bp` 泵站 3.9% + `rg` 管段 3.2%（钢灰）。
- **点缀**：黄铜仅出现在专属件真正接触气体 / 夹紧运动的部位：**3 件 18 面合计 48 px / 4 608 px = 1.04%**（远低于 ~10% 上限）；无铜 `C/c`、无热橙 `1-4`、无激光色；仪表只保留联箱正面 1 只 5×5 低饱和压力表（铁灰 `m/h`，非发光）。
- 所有贴图颜色只取自 `kit.PAL`（`steel` 梯度 + `ACC` 黄铜 `B`）与 kit 自带饰面（`brick` / `steel` / `dark`）。

## 3. 逐层说明（5 宽 × 3 深 × 4 高，60 格，非空气 37 格）

```
y=0  FE:W  dz:brick GAS:N    dz:brick STRESS:E
     dz:brick dz:brick dz:brick dz:brick dz:brick
     IN:S  dz:brick K:S     dz:brick OUT:S

y=1  dz:brick dz:brick dz:brick dz:brick dz:brick      ← z=0 砖柜下层
     .        gl:N     bn:S      gl:N     bp:S           ← z=1 灌装线（空 / 滚轮 / 卡座 / 滚轮 / 泵）
     .        .        .         .        .

y=2  dz:brick dz:brick dz:brick dz:brick dz:brick      ← z=0 砖柜上层
     .        .        bf:S      rg:N     bm:S           ← z=1 工作层（压头 / 管段 / 联箱，全在 y=2）
     .        .        .         .        .

y=3  dg:brick:S ×5（z=0 排，南低北高单坡折板顶）
     .        .        .         .        .
     .        .        .         .        .
```

- **y=0 地台**：15 格底座中 6 格为接口（全部嵌在底座外圈边格、朝外），其余 9 格 `dz:brick`（砖色地台，顶/侧连纹合并成整片机座）。
- **y=1 z=0 灌装柜下层**：5 格 `dz:brick`，与 y=2 z=0 的 5 格合成 5×2 砖柜背景墙（相邻横竖连纹；顶面露出在上层背后，被折板顶盖住）。
- **y=1 z=1 灌装线**（五格一线，坐在砖地台上）：
  - `(1,1,1)` `gl:N` 进料滚轮（4 根横置滚轴沿 X 输送，`dark` 石墨色）；`(3,1,1)` `gl:N` 出料滚轮（同型，恰 2 个）；
  - `(2,1,1)` `bn:S` 灌装卡座（专属件：底板 + 下杯座 + 卡口环 + 瓶口颈座 + 贯穿东西的夹紧横梁）；
  - `(4,1,1)` `bp:S` 增压泵（kit 泵站：撬座 + 电机筒 + 蜗壳 + 顶出管口，坐落在砖地台上、紧贴砖柜侧壁）。
- **y=2 z=0 灌装柜上层**：5 格 `dz:brick`。
- **y=2 z=1 工作层**：
  - `(2,2,1)` `bf:S` 灌装头（专属件：钟口压头 + 头体 + 压肩 + 阀杆座 + 侧面进气接头），悬在 `bn` 正上方；`bn` 的瓶口颈座顶面（y=16）与 `bf` 钟口底面（y=0）在格面贴合，几何层相连；
  - `(3,2,1)` `rg:N` 管段（kit 轴向管段，沿 X 横跨出料滚轮上方，两端法兰分别接 `bf` 侧面进气接头与 `bm` 侧面出气接头）；
  - `(4,2,1)` `bm:S` 配气联箱（专属件：底法兰坐在 `bp` 顶出管上、背面安全泄放口顶在砖柜壁上、侧面出气接头朝西接管段、正面低压压力表 + 黄铜调压手轮）。
- **y=3 z=0 屋面**：5 格 `dg:brick:S` 单坡折板顶（直段，南低北高，从左到右同向无转角；屋顶只盖砖柜，灌装线露天，主要工作件在主视角不被檐口遮挡）。
- **气路读法**：背面底座 `GAS:N(2,0,0)` →（柜内气路）→ 右端增压泵 `bp`（顶出管）→ 配气联箱 `bm` 调压稳压 → 侧面出气接头朝西 → 管段 `rg`（出料滚轮上方横跨）→ 灌装头 `bf` 侧面黄铜活接进气接头 → 钟口对卡座上的气瓶灌装 / 抽放。
- **物品线读法**：左 `IN:S(0,0,2)` 空瓶进 → 左滚轮 `gl(1,1,1)` → 中央卡座 `bn(2,1,1)` 夹紧、压头 `bf(2,2,1)` 灌装 → 右滚轮 `gl(3,1,1)` → 右 `OUT:S(4,0,2)` 满瓶出；放气时方向反过来（满瓶进 / 空瓶出）。

## 4. 端口表（6 个接口，每角色恰 1 个；与 `_info.md` 一致）

| 角色 | token | 坐标 (x,y,z) | 朝向 | 说明 / 净空 |
|---|---|---|---|---|
| CONTROLLER | `K:S` | (2, 0, 2) | 南（正面） | 正面 y=0 前沿居中；朝外一格 (2,0,3) 在占地外空气 |
| ITEM_IN | `IN:S` | (0, 0, 2) | 南（正面） | 正面左端；外侧 (0,0,3)、再外 (0,0,4)、外侧格正上方 (0,1,3) 均为占地外空气 |
| ITEM_OUT | `OUT:S` | (4, 0, 2) | 南（正面） | 正面右端；外侧 (4,0,3)、再外 (4,0,4)、正上方 (4,1,3) 均为占地外空气 |
| FE | `FE:W` | (0, 0, 0) | 西 | y=0 底座外圈边格朝外；外侧 (-1,0,0) 占地外空气 |
| GAS | `GAS:N` | (2, 0, 0) | 北（背面） | y=0 底座外圈边格、背面正中朝外；外侧 (2,0,-1) 占地外空气 |
| STRESS | `STRESS:E` | (4, 0, 0) | 东 | y=0 底座外圈边格朝外；外侧 (5,0,0) 占地外空气 |

**两两曼哈顿距离**（全部 ≥ 2，最小 2）：

| | IN (0,0,2) | K (2,0,2) | OUT (4,0,2) | FE (0,0,0) | GAS (2,0,0) | STRESS (4,0,0) |
|---|---|---|---|---|---|---|
| IN | — | **2** | 4 | **2** | 4 | 6 |
| K | 2 | — | **2** | 4 | **2** | 4 |
| OUT | 4 | 2 | — | 6 | 4 | **2** |
| FE | 2 | 4 | 6 | — | **2** | 4 |
| GAS | 4 | 2 | 4 | 2 | — | **2** |
| STRESS | 6 | 4 | 2 | 4 | 2 | — |

（`render.py` 硬校验通过：无相邻接口；`IN`/`OUT` 三格净空、`FE/STRESS/GAS` 外侧一格、`K` 净空均通过。）

## 5. 通用件 / 专属件表

### 5.1 通用件（kit 19 件里只用 5 种；同种最多 2 个）

| token | 名称 | 数量 | 格位 | 作用 |
|---|---|---|---|---|
| `dz:brick` | 地台（砖饰面） | 19 | y=0 ×9、y=1 z=0 ×5、y=2 z=0 ×5 | 砖色地台 + 背面 5×2 砖色灌装柜（连纹合并） |
| `dg:brick:S` | 折板顶（砖饰面，朝南） | 5 | (0..4,3,0) | 砖色单坡折板顶（南低北高） |
| `gl:N` | 滚轮段（石墨） | 2 | (1,1,1)、(3,1,1) | 进料 / 出料滚轮台（沿 X 输送） |
| `bp:S` | 泵站（钢） | 1 | (4,1,1) | 右端增压泵（撬座 + 电机 + 蜗壳 + 顶出管口） |
| `rg:N` | 管段（钢） | 1 | (3,2,1) | 联箱 → 压头 的横跨供气短管（两端法兰） |

### 5.2 专属件（`parts.py` · 3 件，每件 5 盒，最短边均 ≥ 2px）

| pid | token | 名称 / 英文 | 盒数 | 盒子 (x0,y0,z0)-(x1,y1,z1) | 放置 |
|---|---|---|---|---|---|
| `bt_fill_head` | `bf` | 灌装头 / Bottle Filling Head | 5 | (2,0,2)-(14,5,14) 钟口 · (4,5,4)-(12,11,12) 头体 · (3,11,3)-(13,14,13) 压肩 · (5,14,5)-(11,16,11) 阀杆座 · (0,6,5)-(5,10,11) 侧面进气接头 | `bf:S` (2,2,1) |
| `bt_bottle_nest` | `bn` | 灌装卡座 / Bottle Nest | 5 | (0,0,0)-(16,3,16) 底板 · (2,3,2)-(14,8,14) 下杯座 · (4,8,4)-(12,13,12) 卡口环 · (6,13,6)-(10,16,10) 瓶口颈座 · (0,5,5)-(16,10,11) 夹紧横梁 | `bn:S` (2,1,1) |
| `bt_gas_manifold` | `bm` | 配气联箱 / Gas Regulating Manifold | 5 | (0,0,2)-(16,4,14) 底法兰 · (2,4,2)-(14,13,14) 阀体 · (5,13,5)-(11,16,11) 顶调压膜盖 · (13,5,6)-(16,9,10) 东出气接头 · (5,5,11)-(11,9,16) 后安全泄放口 | `bm:S` (4,2,1) |

- 几何关系（`render.py` 几何层校验：1 个连通分量、0 悬空）：
  - `bn` 底板坐砖地台；`bn` 瓶口颈座顶 y=16 与 `bf` 钟口底 y=0 在格面贴合；
  - `bp` 坐砖地台，顶出管 y=12..16 接 `bm` 底法兰底 y=0；`bm` 后泄放口（放置 `:S` 后朝北）顶在砖柜 y=2 格壁面；
  - `bm` 东出气接头（放置 `:S` 后朝西，world x 64..67）接 `rg` 东法兰（x 63..64）；`rg` 西法兰（x 48..49）接 `bf` 侧面进气接头（放置 `:S` 后朝东，world x 43..48）。
- 命名唯一性：`bf` / `bn` / `bm` 与 `bt_*` 前缀已在全部 `_work/*/parts.py` 与 kit 19 件 / 保留 token 中 grep 确认不冲突（`gas_mixer` 已有 `gr/cyl_rack` 气瓶架与 `gm/mix_manifold`，本机不重复造气瓶架 / 混配阀组）。

## 6. 贴图逐面自查（18 面，全部逐像素手绘）

口径：raw 每面 **3–5 色**（铁底纹 `k/l/m` 2×2 小簇 + 最多 2 个强调字符）；亮部逐通道最大值 **214**（≤ 238）；raw 与连纹 mask 变体（0/4/8/12）全部 **0 孤立像素**；六面互不雷同（含旋转 / 镜像）；主外露面 `north/south/east/west/up` 声明 `conn="x"` 连纹（钢质框边），`down` 为安装面不连纹。黄铜 `B` 仅用于气路 / 夹紧件（整机专属件黄铜 48 px = 1.04%）。

| 件 | 面 | 色数 / 黄铜 px | 语义（手绘内容） |
|---|---|---|---|
| bf 灌装头 | north 正面主面 | 5 / 4 | 阀杆座 → 压肩（双螺栓垫）→ 头体铁底纹（锁紧板 + 2×2 黄铜锁紧螺母）→ 钟口；左侧进气接头侧露 |
| bf | south 背面·检修面 | 4 / 0 | 头体横向加强筋 + 钟口/压肩 + 进气接头背露（无黄铜） |
| bf | east 侧面·非进气侧 | 5 / 0 | 竖向导轨槽（h/m/d 三列）+ 钟口两枚 `d` 压紧螺栓 |
| bf | west 侧面·进气侧 | 5 / 4 | 侧面进气接头：上下唇 + 喉口 + 两侧各 2px 黄铜活接环；头体加强肋、钟口螺栓垫 |
| bf | up 顶面 | 5 / 4 | 钟口顶环 + 压肩方板（四角 `m` 垫）+ 阀杆座 + 2×2 黄铜阀杆头 + 接头侧露 |
| bf | down 底面·安装面 | 5 / 0 | 钟口底环 + 内凹喉口深腔 `d` + 接头底（无连纹，整幅 16×16） |
| bn 灌装卡座 | north 正面主面 | 5 / 8 | 底板沿 + 下杯座（抱箍带 + 2×2 黄铜箍扣）+ 卡口环（横槽 + 2×2 黄铜锁栓）+ 瓶口颈座 + 横梁肩 |
| bn | south 背面 | 5 / 0 | 下杯座两条排气槽 `d` + 卡口环竖向导槽 + 盖板铆钉 + 颈座背面 |
| bn | east 侧面 | 5 / 4 | 卡口环横带 + 夹紧横梁东端面（铁底 + 2×2 黄铜夹紧螺栓）+ 杯座铆钉 |
| bn | west 侧面 | 5 / 0 | 卡口环双竖肋 + 杯座百叶槽 + 横梁西端面铰销（`m` 销体 + `d` 端帽） |
| bn | up 顶面 | 5 / 4 | 杯座凸沿 + 横梁顶垫 + 卡口环 + 瓶口颈座顶（2×2 黄铜瓶口衬套） |
| bn | down 底面·安装面 | 5 / 0 | 两条滑橇槽钢 `d` + 四角脚垫 + 中央排污口 |
| bm 配气联箱 | north 正面主面 | 5 / 4 | 顶膜盖 + 阀体铁底（左 5×5 低饱和压力表：`m` 表圈 + `h` 表盘 + `m` 指针；右 4×4 `m` 手轮座 + 2×2 黄铜调压手轮） |
| bm | south 背面 | 5 / 4 | 两条竖向加强筋 + 安全泄放口（`h` 上唇、两侧 `m` 口缘 + 2×2 黄铜阀座环 + `m` 喉口）+ 法兰螺栓垫 |
| bm | east 侧面·出气侧 | 5 / 4 | 侧面出气接头：上下唇 + 两侧各 2px 黄铜活接环 + 喉口；阀体侧面明暗 + 法兰 |
| bm | west 侧面·非接头侧 | 5 / 4 | 铭牌框（无字）+ 2×2 黄铜放空考克 + 法兰 |
| bm | up 顶面 | 5 / 4 | 底法兰外沿 + 阀体顶板四角 `m` 螺栓垫 + 顶调压膜盖 + 2×2 黄铜调节螺杆 |
| bm | down 底面·安装面 | 5 / 0 | 底法兰面 + 进气口环（m/h/d 同心）+ 四角 `d` 螺栓垫 + 后泄放口底 |

自检结论：18 面全部 3–5 色、无孤立像素、无 ≥239 亮部、无缩放/镜像/旋转/跨件复用；每件正面主面各有独立主题（压头锁紧螺母 / 卡座抱箍与瓶口 / 联箱压力表与手轮），背面均为检修 / 泄放语义，顶面为俯视同心结构，底面为安装 / 接口面；连纹面带钢质框边（与 kit 钢件一致）。

## 7. 与现有 7 台气体机器差异

| 机器 | 主色 | 尺寸 | 签名件 / 剪影 |
|---|---|---|---|
| cryo_air_tower | 暖瓷搪瓷 | 6×5×4 | 冷箱 + 精馏塔节 + 翅片换热排（高塔） |
| ammonia_synthesis_tower | 暖瓷搪瓷 | 5×4×4 | 粗短合成塔 + 循环压缩机 |
| steam_reformer | 橄榄灰 | 6×4×4 | 箱式炉膛 + 转化管段 + 烟囱 |
| ozone_generator | 暖瓷搪瓷 | 5×4×4 | 放电管组 + 高压变压器 + 翅片冷却 |
| cvd_furnace | 石墨蓝灰 | 5×4×4 | 卧式石英炉管 + 加热套 |
| gas_mixer | 橄榄灰 | 5×3×3 | 气瓶台架 + 混配阀组 + 缓冲罐 |
| atmosphere_collector | 钢灰 | 5×4×4 | 百叶进气塔 + 滤芯塔 + 离心风机 |
| **bottling_station（本机）** | **砖红搪瓷 brick（7 台都没用过）** | **5×3×4** | **无高塔 / 无炉膛 / 无气瓶架**：砖色背景墙 + 单坡折板顶 + 五格灌装线（滚轮 → 卡座 → 滚轮）+ 悬停压头 + 右端泵 / 联箱柱 + 横跨管段；高宽比最扁（3 深）且左右不对称 |

- 不撞件：`gas_mixer` 的「成排气瓶架」（`gr/cyl_rack`）本机不重复造；本机用 kit `gl` 滚轮台 + 专属卡座 / 压头表达「瓶子在线灌装」，与 `gas_mixer` 的静置气瓶混配明显不同。
- 与 `atmosphere_collector`（同为 5 宽、钢灰 + 折板顶）的区别：主色砖红 vs 钢灰、深度 3 vs 4、剪影为开放灌装线 + 右端泵柱 vs 左前双塔 + 整片机壳、专属件完全不同（无百叶 / 滤芯 / 风机）。
- 与 `ozone_generator`（同为 5 宽带折板顶）的区别：釉色暖瓷 vs 砖红、深度 4 vs 3、臭氧机前面是三条放电管 + 变压器；本机是滚轮线 + 压头 + 泵站柱，且屋面只盖后墙一排（露天工作线）。

## 8. 配方 / 代码扩展建议（只给方案，未改任何 Java / JSON 数据）

> 现状（读 `recipe/MachineRecipe.java` / `block/GasMachineBalance.java` / `blockentity/GasMachineBlockEntity.java` / `fluid/GasBottleFluidHandler.java`）：
> - `inputs.items[].bottle_fluid` 只能匹配**指定纯气**的满瓶（`bottleFluidMatches` 只比流体 id + 存量 == 1000，不看成分）；不写 `bottle_fluid` 则任意 `gas_bottle`（含满瓶 / 空瓶）都算原料；**没有「空瓶」与「任意满瓶（含混合气任意成分）」写法**。
> - `outputs.items` 的 `ItemOut` 只有 `id + count`，`itemOutputStacks()` 生成的 `ItemStack` 不带数据组件 → **写不进满瓶的气体组件**。
> - `inputs.gases` 的纯气必须写具体物种 id、`mixed_gas` 不带 `comp` = 任意成分（已支持）；`outputs.gases` 的 `mixed_gas` 必须带固定 `comp` → **没有「任意气 / 成分继承」写法**。
> - BE 出口侧 `itemOutputStacks()` 在 `canFitOutputsForRecipe`（启动前干跑）和 `tryDeliver`（完工交付）两处调用，`itemsFit/placeItems` 用 `ItemStack.isSameItemSameComponents` 与 `item + components.hashCode()` 判同 → **带组件物品本身可入输出槽，只要栈上已带好组件**。
> - `GasBottleFluidHandler` 继承 `FluidHandlerItemStack(CAPACITY=1000)`，`GasBottleFluidHandler.of(stack)` 直接读写该栈的 `unit_operations:fluid_content`（`SimpleFluidContent` 包着 FluidStack，混合气成分组件随 FluidStack 走）→ **灌瓶 / 倒瓶直接 `fill` / `drain` 就能原样保留气种 + 成分**。

### 8.1 推荐的最小扩展（目标：**2 条通配配方**覆盖 18 纯气 + 混合气任意成分）

设计要点：**「气体组件从实际消耗 / 倒出的气体栈继承」，配方本身不写具体气种和成分**。

1. `MachineRecipe.ItemSpec`（输入物品）加可选布尔 `bottle_empty`（缺省 `false`），并让 `bottle_fluid` 支持通配：
   - `"bottle_empty": true`：只匹配**空瓶**（`fluid_content` 缺省 / 空 / 存量 0）；
   - `"bottle_fluid": "*"`：匹配**任意满瓶**（任意纯气 18 种或 `mixed_gas` 任意成分，存量 == 1000）；
   - `"bottle_fluid": "mixed_gas:*"`（可选糖）：只匹配任意成分的 `mixed_gas` 满瓶；
   - 现有「具体流体 id」写法不变；`bottle_empty` 与 `bottle_fluid` 互斥；`bottle_fluid` 归一化时 `*` / `mixed_gas:*` 不加命名空间前缀；
   - 对应纯函数 `GasMachineBalance.bottleFluidMatches(...)` 增加通配分支 + 新 `bottleEmptyMatches(actualFluid, actualAmount)`；`stackMatches` 统一调用。
2. `MachineRecipe.ItemOut`（输出物品）加可选布尔 `bottle_from_gas`（缺省 `false`，等价写法也可用字符串 `"gas": "inherit"`）：
   - 只允许配 `id = unit_operations:gas_bottle`；校验时要求该配方**恰好有 1 条气体输入**（灌瓶用）；
   - 语义：交付时用「本次实际消耗的气体栈（流体 id + 1000 mB + 成分组件）」塞进这只 `gas_bottle`。
3. `MachineRecipe.GasSpec`：
   - 输入 `gas` 支持通配 `"*"`（记为 `ANY_GAS`，仅 `bottling_station` 的灌瓶配方放行）：匹配**任意单个输入气罐**存量 ≥ `amount` 的气体（纯气或任意成分 `mixed_gas`），扣减 `amount` 且保留原气罐成分；
   - 输出加可选布尔 `gas_from_bottle`（缺省 `false`）：只与 `gas: "*"` 搭配（放气用）；语义：输出气体 = 本次从输入满瓶里实际倒出的 `FluidStack`（流体 id + 1000 mB + 成分组件）；`validateGases` 对 `gas_from_bottle` 跳过「mixed_gas 必须带 comp」的静态检查；
   - `"*"` 与 `gas_from_bottle` 不写时，加载期校验行为与现在完全一致。
4. `GasMachineBalance`：
   - `KNOWN_MACHINES` 追加 `BOTTLING_STATION = "bottling_station"`，新增 `CONSOLE_BOTTLING_STATION = "machine_console_bottling_station"` 并在 `machineIdForBlockPath` 加分支（`validate()` 里「七台气体机器之一」的提示顺手改「八台」）；
   - `planGasConsume` 加 `ANY_GAS` 分支（从单个罐扣 `amount`，返回消耗描述 `GasAmount(id, amount, comp)` 供 `bottle_from_gas` 用）；
   - `planGasOutputs` 接受动态 `GasAmount`（`gas_from_bottle` 的 `GasAmount` 由倒出的 FluidStack 经现有 `toTankState` 同口径转换；成分不同的混合气按现有 `planGasOutputs` 已有规则合并 / 拒绝）。
5. `GasMachineBlockEntity`（灌瓶 / 放气的实际落账）：
   - **激活时**（`activateRecipe` 在 `consumeAll` 成功后）拍下「本次消耗 / 倒出的气体栈」并生成 `pendingItemOutputs`（`List<ItemStack>`）与 `pendingGasOutputs`（`List<GasAmount>`）：
     - 灌瓶：取被扣减输入气罐扣前 `FluidStack`（复制，`setAmount(1000)`）→ `ItemStack bottle = new ItemStack(ModItems.GAS_BOTTLE.get());` → `GasBottleFluidHandler.of(bottle).fill(gas.copy(), EXECUTE)`（`FluidHandlerItemStack` 就地写 `fluid_content` 组件，成分组件原样保留）→ 入 `pendingItemOutputs`；
     - 放气：取输入槽满瓶 `bottleStack.copyWithCount(1)` → `GasBottleFluidHandler.of(copy).drain(1000, EXECUTE)` 得到 `FluidStack`（气种 + 成分）→ 转 `GasAmount` 入 `pendingGasOutputs`；空瓶由静态 `ItemOut {id: gas_bottle, count: 1}` 产出。
   - **启动前干跑** `canFitOutputsForRecipe`：用当前输入槽 / 输入气罐按同一规则**预测** `pending...`（此时配方已匹配通过，输入气罐存量 ≥1000 / 输入槽必有满瓶）再做 `itemsFit` + `planGasOutputs`；空瓶不受影响。
   - **交付** `tryDeliver`：物品产出改用 `pendingItemOutputs`（不再调 `recipe.itemOutputStacks()` 拿空瓶）；气体产出改 `planGasOutputs(..., pendingGasOutputs)`；交付后清空 `pending...`；配方取消 / 断应力 / 破坏方块时一并清空。
   - 持久化：`pending...` 可只在运行期内存保留（同 `activeRecipe` 生命周期），读档后按 `activeRecipeId` 重新进入 `activate` 流程即可；若要求读档续产，需在 NBT 存「消耗气体描述 + 剩余刻数」。
   - 附带：`runtimeValid` / `getResultItemForStructure` 等凡是用 `recipe.itemOutputStacks()` 做「可解析产出」检查的地方，带 `bottle_from_gas` / `gas_from_bottle` 的条目按动态产出处理，不因「空瓶静态栈」误判。

### 8.2 配方 JSON 字段草案

**灌瓶（推荐：1 条通配，覆盖 18 纯气 + 混合气任意成分，成分原样继承）**
```json
{
  "type": "unit_operations:machine_recipe",
  "machine": "bottling_station",
  "inputs": {
    "items": [ { "item": "unit_operations:gas_bottle", "count": 1, "bottle_empty": true } ],
    "gases": [ { "gas": "*", "amount": 1000 } ]
  },
  "outputs": {
    "items": [ { "id": "unit_operations:gas_bottle", "count": 1, "bottle_from_gas": true } ]
  },
  "ticks": 40,
  "fe": 400,
  "stress": 16,
  "heat": "—"
}
```

**放气（推荐：1 条通配，满瓶任意纯气 / 混合气 → 空瓶 + 原气回 GAS 口）**
```json
{
  "type": "unit_operations:machine_recipe",
  "machine": "bottling_station",
  "inputs": {
    "items": [ { "item": "unit_operations:gas_bottle", "count": 1, "bottle_fluid": "*" } ]
  },
  "outputs": {
    "items": [ { "id": "unit_operations:gas_bottle", "count": 1 } ],
    "gases": [ { "gas": "*", "amount": 1000, "gas_from_bottle": true } ]
  },
  "ticks": 20,
  "fe": 200,
  "stress": 8,
  "heat": "—"
}
```

**备选（若不想加气体通配 `"*"`，退而求其次的显式写法）：灌瓶 19 条（18 纯气 + 1 条 `mixed_gas` 不带 comp）+ 放气 19 条（18 条 `bottle_fluid` 具体纯气 + 1 条 `mixed_gas:*`）= 38 条**（仍需要 `bottle_empty`、`bottle_from_gas`、`bottle_fluid: "*" / "mixed_gas:*"`、`gas_from_bottle`）。纯气示例：
```json
{
  "type": "unit_operations:machine_recipe",
  "machine": "bottling_station",
  "inputs": {
    "items": [ { "item": "unit_operations:gas_bottle", "count": 1, "bottle_empty": true } ],
    "gases": [ { "gas": "unit_operations:nitrogen", "amount": 1000 } ]
  },
  "outputs": {
    "items": [ { "id": "unit_operations:gas_bottle", "count": 1, "bottle_from_gas": true } ]
  },
  "ticks": 40, "fe": 400, "stress": 16, "heat": "—"
}
```
混合气灌瓶示例（`mixed_gas` 不带 `comp` = 任意成分，BE 把消耗掉的混合气成分原样写进瓶）：
```json
{
  "type": "unit_operations:machine_recipe",
  "machine": "bottling_station",
  "inputs": {
    "items": [ { "item": "unit_operations:gas_bottle", "count": 1, "bottle_empty": true } ],
    "gases": [ { "gas": "unit_operations:mixed_gas", "amount": 1000 } ]
  },
  "outputs": {
    "items": [ { "id": "unit_operations:gas_bottle", "count": 1, "bottle_from_gas": true } ]
  },
  "ticks": 40, "fe": 400, "stress": 16, "heat": "—"
}
```

**字段汇总（新增，全部可选缺省保持旧行为）**

| 位置 | 字段 | 取值 | 语义 |
|---|---|---|---|
| `inputs.items[]` | `bottle_empty` | `true`（缺省 `false`） | 只认空 `gas_bottle`；与 `bottle_fluid` 互斥 |
| `inputs.items[]` | `bottle_fluid` | 具体流体 id（现有）/ `"*"`（任意满瓶）/ `"mixed_gas:*"`（任意成分混合气满瓶） | 满瓶要求（存量 == 1000） |
| `inputs.gases[]` | `gas` | 已知物种 id / `mixed_gas`（现有）/ `"*"`（任意单一气体，仅瓶装类机器） | `"*"` 需配 `amount` |
| `outputs.items[]` | `bottle_from_gas` | `true`（缺省 `false`） | 输出满瓶：把本次消耗的气体栈（含成分）经 `GasBottleFluidHandler.fill` 写入 |
| `outputs.gases[]` | `gas_from_bottle` | `true`（缺省 `false`，配 `"gas": "*"`） | 输出气体：取本次从输入满瓶 `drain` 出的气体栈（含成分） |

**代码落点清单（最小改动）**
- `recipe/MachineRecipe.java`：`ItemSpec`（`bottle_empty` + 通配归一）、`ItemOut`（`bottle_from_gas`）、`GasSpec`（`ANY_GAS` + `gas_from_bottle`）、`validate()/validateGases()` 放行规则、`encode/decode` 两处对称加字段（`STREAM_CODEC` 协议变了记得双侧同步）、`itemOutputStacks()` 保留静态路径（新增带上下文的重载或交给 BE）。
- `block/GasMachineBalance.java`：`KNOWN_MACHINES` / 中控台 id / `machineIdForBlockPath`、`bottleFluidMatches` 通配 + `bottleEmptyMatches`、`planGasConsume` 的 `ANY_GAS` 分支。
- `blockentity/GasMachineBlockEntity.java`：激活时生成 `pendingItemOutputs` / `pendingGasOutputs`、干跑预测、`tryDeliver` 改用 pending、取消清理。
- 注册侧：`GasMachineSpecs.ALL` 追加 `bottling_station`（角色 `ITEM_IN/ITEM_OUT/FE/STRESS/GAS/CONTROLLER`、结构 = 本层图 5×3×4、中控台 `machine_console_bottling_station`）、方块 / 方块实体 / 中控台方块 / 物品 / 掉落表 / 语言键 / blockstate & 贴图按现有 7 台同流程；蓝图 `灌装台蓝图.nbt`；`data/unit_operations/recipe/bt_fill.json`、`bt_drain.json`。

### 8.3 中控台合成建议（`craft_machine_console_bottling_station.json`）

沿用现有 7 台的 `create:mechanical_crafting` 3×3 写法（`SCS / PHP / MAM`），并**避开已退役的 `unit_operations:gas_port`**：以 `gas_bottle` 作特征料、砖块呼应砖色机体。
```json
{
  "type": "create:mechanical_crafting",
  "accept_mirrored": false,
  "category": "misc",
  "key": {
    "A": { "item": "create:iron_sheet" },
    "C": { "item": "create:copper_sheet" },
    "H": { "item": "unit_operations:v4_cabinet" },
    "M": { "item": "unit_operations:gas_bottle" },
    "P": { "item": "unit_operations:control_pcb" },
    "S": { "item": "unit_operations:v4_screen" }
  },
  "pattern": [ "SCS", "PHP", "MAM" ],
  "result": { "count": 1, "id": "unit_operations:machine_console_bottling_station" },
  "show_notification": false
}
```
（若要更贴砖色主题，可把 `A` 换成 `minecraft:bricks`；`M` 用气瓶作为特征料最贴题。）

### 8.4 是否进研究树：**建议进**

- 气体管网与便携气瓶之间的转换是玩家把气体「拿到手里」的唯一机器化入口，`gas_mixer` 的 `gas_mix_*` 配方又吃满瓶（`bottle_fluid`），缺了灌装台的气瓶来源链路不闭合 → 建议加入 `research_tree.json` 的 `branch = "gas"`：
  ```json
  {"id": "bottling_station", "title": "灌装台", "sub": "瓶装气体 · 灌装 / 放气",
   "desc": "灌装台把管网 / 储罐里的任意纯气或混合气（成分原样保留）灌进便携气瓶，或把满瓶倒回气体网络（灌瓶 / 放气 2 条机器配方）。",
   "stage": "P1", "branch": "gas", "rank": 1, "root": false,
   "prereq": ["basic_computing"],
   "cost": {"cards": 4, "fe": 4000, "seconds": 45, "item": "unit_operations:gas_bottle"},
   "unlock": {"machine": "bottling_station",
              "console": "unit_operations:craft_machine_console_bottling_station",
              "recipes": ["unit_operations:craft_machine_console_bottling_station",
                          "unit_operations:bt_fill", "unit_operations:bt_drain"]},
   "gate": "气瓶 + 铁板 / 砖块；管网取气（气体管线）",
   "pos": {"col": 1, "row": 8}}
  ```
- 备选：若想让灌装台紧跟混配器，可改 `rank 2`、`prereq: ["gas_mixer"]`、`cost.cards 6 / fe 6000 / seconds 60`、`pos col 1 row 8`（与 `gas_mixer` col 2 row 8 相邻）。
- JEI 提示：`MachineRecipe.getIngredients()` 目前只列物品 id，建议对 `bottle_empty` / `bottle_fluid` 在 JEI 里显示「空瓶 / 任意满瓶 / 指定气体满瓶」提示；动态产出（`bottle_from_gas` / `gas_from_bottle`）用占位「满瓶（成分随输入）」。

## 9. 修订记录（本机迭代 3 轮）

1. **第 1 轮（初稿）**：5×3×4 砖色地台 + 5×2 砖色背景墙 + `dg:brick:S` 折板顶 + 中央 `gl / bn / gl` 灌装线与压头；增压泵 `bp` 与配气联箱 `bm` 放在背景墙正中列（`(2,1,0)` / `(2,2,0)`）——渲染后发现主 / 背两个视角（az=45 / az=135 都是前面方向）里泵与联箱被卡座 + 压头完全挡住，气路读不出来。
2. **第 2 轮（重排气路柱）**：砖柜正中两格改回纯砖；增压泵 `bp:S` 移到灌装线右端 `(4,1,1)`，配气联箱 `bm:S` 叠在泵上 `(4,2,1)`，压头进气接头改到侧面（`bf` 局部西面，放置 `:S` 后朝东）并经 `rg:N` 管段 `(3,2,1)` 从出料滚轮上方横跨接联箱侧面出气接头；主视角能完整看到「泵站 + 联箱（压力表 / 黄铜手轮）+ 管段 → 压头」。
3. **第 3 轮（造型 + 贴图细化）**：
   - `bn` 拆出「瓶口颈座」+ 把东西夹爪合并成贯穿的「夹紧横梁」（仍是 5 盒，最短边 ≥2px），卡口环降为 y=8..13，压头钟口与卡口环之间露出一圈颈座，读成压在瓶口上的压头；
   - 三件专属件 18 面大面统一加 `kit.iron()` 2×2 小簇底纹（`_ir` 拷底纹），只压亮边 / 暗边 / 1–2 条结构线；确保每面 raw ≤5 色、0 孤立像素、亮部 ≤214；
   - 专设 `_ir` 后重跑 `render.py --check` / `render.py`：首行 `OK bottling_station「灌装台」 5×4×3  非空气 37/60  造型件 31 格  盒子 84  接触边 157  几何分量 1（悬空 0）`，无 error / warn；`out/summary.json` 为最后一次通过结果。

## 10. 最终校验结果（`out/summary.json`）

- `ok: true`，`errors: []`，`warns: []`
- 尺寸 `[5, 4, 3]`（`render.py` 打印顺序 宽×高×深 = 5×4×3；层图 5 宽 × 3 深 × 4 高）
- 总格 60，非空气 37，连通分量 1，盒子 84，接触边 157，几何分量 1（悬空 0），落地格 37
- 通用件计数：`deck(dz)` 19、`foldroof(dg)` 5、`roller(gl)` 2、`pump(bp)` 1、`pipe(rg)` 1
- 专属件：`bt_fill_head(bf)` ×1、`bt_bottle_nest(bn)` ×1、`bt_gas_manifold(bm)` ×1
- 角色：`CONTROLLER [(2,0,2)]`、`ITEM_IN [(0,0,2)]`、`ITEM_OUT [(4,0,2)]`、`FE [(0,0,0)]`、`GAS [(2,0,0)]`、`STRESS [(4,0,0)]`

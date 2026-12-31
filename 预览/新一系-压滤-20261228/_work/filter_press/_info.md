# 本机档案 · `filter_press`「板框压滤机」 / Plate-and-Frame Filter Press

> 本档案只含功能需求与必需角色（不含任何旧设计，避免被旧框架带偏）。新设计完全自由（尺寸/布局/端口都可重定），
> 但 **尺寸硬约束 3×2×3**、`roles` 必需角色必须与下表一致（render.py 精确校验）。

## 功能
稀土湿法线的**浸出液压滤**工序（正式多方块替代方案；此前用 Create 机械压机 + 工作盆跑 `create:compacting` 的过渡做法已退役）：

- **1 条机器配方**（`unit_operations:machine_recipe`，`machine: filter_press`）：
  - 输入：`unit_operations:rare_earth_leachate` 1000 mB（液体）+ `unit_operations:filter_cloth`×1（物品）
  - 输出：`unit_operations:rare_earth_filtrate` 800 mB（液体）+ `unit_operations:filter_cake`×1（物品）
  - 160 刻 · 4800 FE · 32 SU · 不加热（常温）
- 工艺语义：酸浸/碱溶后的稀土矿浆经**滤布**过滤 —— 滤液（稀土滤液）去下游化学池净化 / 沉析 / P507 萃取；滤饼回化学池回收石膏。
- 真实设备原型：**板框压滤机**（plate-and-frame filter press）—— 机架（固定头板 / 尾板）+ 一排并排压紧的**滤板·滤框**（板框组）+ 一端的**压紧机构**（液压缸或丝杠 + 驱动电机）+ 底部滴液盘 / 滤液集液槽 + 滤饼卸料。

## 必需角色（machine.json 的 `roles`，恰 1 个/角色）
- `CONTROLLER`（token `K:<朝向>`）
- `ITEM_IN`（token `IN:<朝向>`，滤布投入）
- `ITEM_OUT`（token `OUT:<朝向>`，滤饼出料）
- `FLUID_IN`（token `FLUID_IN:<朝向>`，矿浆进料）
- `FLUID_OUT`（token `FLUID_OUT:<朝向>`，滤液出液）
- `FE`（token `FE:<朝向>`）
- `STRESS`（token `STRESS:<朝向>`）

> roles 数组写法（示例）：`"roles": ["ITEM_IN", "ITEM_OUT", "FLUID_IN", "FLUID_OUT", "FE", "STRESS", "CONTROLLER"]`（严格用这张表，不要多 GAS / HEAT）。
> **共 7 个接口**（K + 6 端口）。

## 🔴 尺寸与接口布局硬约束（3×2×3）
- 外框 **sx=3（宽 W-E）× sy=2（高）× sz=3（深 N-S）**：layout 恰好 **2 层（y=0 / y=1）**、每层 **3 行 × 3 列**。
- 所有接口（K + 6 端口）必须在**机器表面朝外**（facing 方向上的格面在占地边界上），且 **外面一格是空气**；
  并且**任意两个接口之间曼哈顿距离 ≥ 2**（6 邻不许相邻，这是用户口径，render.py 强制）。
- 物品口 `ITEM_IN` / `ITEM_OUT` 额外净空：朝外一格、再外一格、外侧格正上方都必须是空气且在占地之外。
- 中控台 `K` 建议 **正面（z=2）y=0 前沿居中** `(1,0,2)` 朝南。
- 在上述 K 位置下，一个已验算可行（两两曼哈顿 ≥2）的 7 个候选接口槽（选 6 个 + K）是：
  - y=0：`(0,0,1)` 朝西 · `(1,0,0)` 朝北 · `(2,0,1)` 朝东
  - y=1：`(0,1,0)` 角（朝北/西）· `(2,1,0)` 角（朝北/东）· `(2,1,2)` 角（朝南/东）· `(0,1,2)` 角（朝南/西）
  - 也可换成别的组合 —— 以 `render.py` 校验通过为准（例如 y=1 后沿中 `(1,1,0)` 也可，只要不与已选槽冲突；`(1,1,2)` 在 K 正上方、距 K=1，不能做接口）。
- 允许用空气格（`.`）雕塑剪影，但整体外框必须正好 3×2×3（每层 3×3 网格，所有非空格的 x/y/z 范围就是 0..2/0..1/0..2，不能缩小也不能超框）。

## 设计提示（供参考，可自由发挥）
- **签名剪影**：读成「**板框压滤机**」—— 一排竖直并排的**滤板 / 滤框**（沿 X 或 Z 方向并排的薄板组，板间透出压紧缝）+ 一端的**固定头板**与另一端的**活动压紧板 + 压紧丝杠/液压缸 + 驱动电机** + 底部**滴液盘 / 集液槽**；可加料斗/加料口（把滤布送入板框间）。
- 可用通用件（少而准，每台最多 1–2 个且读得出功能）：`dz` 地台（机座）、`dy` 电机（压紧驱动）、`yb` 仪表盘（压力表）、`rg` 管段（进料/滤液管）、`zf` 阀门（滤液阀/进液阀）、`kj` 框架立柱、`jl` 桁架梁（机架）、`ld` 落料斗（卸料/加料）、`dz` 三色饰面等。
- 专属件 2–4 件（配 `parts.py` 的 `SPECIAL`）：建议如 **压紧板/活动压板（带丝杠或液压活塞）**、**滤板组/板框叠片**（连纹，多格并排连成整摞滤板）、**固定头板 / 进料口座**、**集液槽 / 滴液盘或卸料槽**。
- **主色**：从 `porcelain` 搪瓷米白 / `steel` 钢灰 / `graphite` 石墨蓝灰 / `olive` 橄榄灰 / `brick` 砖砌 中选一个占整机外露 60% 以上；辅色只用钢灰/石墨。
  不要做成砖色大池（`chemistry_pool`）、石墨池+电极（`electrolysis_pool`）、长排开口浸槽（`leaching_vat`）、磁压机（`magnetic_press`）那种；
  黄铜/铜/热橙只放在真正运动/有液体的部件上且合计 ≤ 专属件像素 ~10%；不要黄铜饰条/包边/螺栓帽。
- 贴图好好画：每件 × 6 面独立手绘（正面/背面/侧面/顶/底各按功能语义），原版 16×16 大色块 + 简单明暗，每面 3–5 色，无孤立像素，亮部逐通道 ≤238，无纯黑；主外露面按需 `conn` 连纹。
- **贴图/盒子/朝向口径沿用本轮新一系**：`SPECIAL` 里全部 `facing="4"`（258 块 v5 现在全部四向朝，由 audit_v5_facing_symmetry 校验）。
- 同族差异：与已有 23 + 8 + 5 + 2 + 6 台机器剪影不撞脸；这台是**紧凑 3×2×3 压滤机**（低矮方正 + 水平叠板 + 丝杠/液压头），配色与造型要一眼能认出是「压滤机」。

## 交付（都在 `_work/filter_press/`）
| 文件 | 内容 |
|---|---|
| `machine.json` | id=`filter_press` / zh=板框压滤机 / en / pitch / roles（见上）/ signature / palette / notes / layout（层图，2 层 3×3） |
| `parts.py` | 本机专属特殊件 `SPECIAL = [ {...} ]`（2–4 件；`facing="4"`） |
| `design.md` | 中文：一句话定位、签名剪影、主色饰面、逐层说明、端口表（角色→坐标/朝向）、通用件与专属件、为什么这么设计、与同族差异 |
| `out/summary.json` + `out/filter_press_main.png` + `out/filter_press_back.png` | 由 `_shared/render.py` 生成，不要手改 |

## 流程
1. 读本档案、`_shared/BRIEF.md`（§1 口径 + §4 parts.py 写法 + §6 校验）、`_shared/kit.py`（PARTS + 贴图函数写法）、以及参考写法：`预览/新一系-冶金-20261228/_work/leaching_vat/parts.py` 与 `machine.json`（只学写法，不要照抄设计）。
2. 写 `machine.json` + `parts.py`。
3. 工程根目录运行：
   ```
   python 预览/新一系-压滤-20261228/_shared/render.py filter_press --check
   python 预览/新一系-压滤-20261228/_shared/render.py filter_press
   ```
   逐条修到校验 OK。
4. 用 Read 工具直接看 `out/filter_press_main.png` / `_back.png` 自检；**至少迭代 2–3 轮**（剪影、贴图每面是否精心不等同、≤5 色、连纹、盒子≥2px、是否像压滤机、是否撞脸）。
5. 写 `design.md`，确认 `out/summary.json` 是最后一次通过的结果。
6. 改 `_shared/merge_preview.py` 使其适配本套件（`MIDS = ["filter_press"]`、`FAMILY`、标题等），跑 `python 预览/新一系-压滤-20261228/_shared/merge_preview.py` 生成 `预览/新一系-压滤-20261228/index.html` 与 `_plan.md`（如 merge_preview.py 依赖多台机器字段，做最小适配即可）。

# 本机档案 · `bottling_station`「灌装台」 / Bottling Station

> 本档案只含功能需求与必需角色（不含任何旧设计 / 旧外观）。新设计完全自由（尺寸/布局/端口可重定），
> 但 `roles` 必需角色必须与下表一致（render.py 精确校验）。

## 功能
气体机器第 8 台：**把气体灌进便携气瓶 / 把气瓶里的气体放出来**（「玩家把气体拿到手里」的机器化）。
同一个方块（中控台 `machine_console_bottling_station`）按机器配方 `unit_operations:machine_recipe` 自动匹配两种工作：

1. **灌瓶（Fill）**：物品进放**空便携气瓶**（`unit_operations:gas_bottle` 空瓶）×1；气体口（GAS）从管网/进气罐取气
   （任意纯气 18 种之一，或 `mixed_gas` 任意成分）；物品出放**满瓶**（同一种 `gas_bottle` 物品，带对应气种 /
   成分的数据组件，1000 mB）。混合气成分必须**原样保留**（不是固定配比）。
2. **放气（Drain）**：物品进放**满瓶**（任意纯气或混合气）→ 物品出放回空瓶 + 气体经 GAS 口回出到气罐 / 管网。

便携气瓶物品 `gas_bottle` 保留（1000 mB，气种 / 成分存在物品数据组件 `unit_operations:fluid_content` 的
`FluidStack` 上，含混合气的成分组件；读写统一走 `GasBottleFluidHandler.of(ItemStack)`）。
旧方块气瓶 `gas_bottle_block` / 分气池 `gas_drain` / 旧变径 `gas_port` / 旋转填料床 `gas_separator` 已退役，不再作为本机蓝图。

驱动口径：**应力驱动的小型灌装泵站**——
- `STRESS`：驱动增压泵、灌装压头/夹紧卡座的丝杠下压与滚轮台；
- `FE`：供中控台、电磁阀与联箱上的调压 / 指示电路（机内电控，无加热）；
- `GAS`：气体总口（灌瓶时进气、放气时出气，同一口双向语义由配方方向决定）；
- `ITEM_IN` / `ITEM_OUT`：空瓶进 / 满瓶出（放气时满瓶进 / 空瓶出）；
- `CONTROLLER`：统一中控台 `K`。

## 必需角色（machine.json 的 `roles`，恰 1 个/角色）
- CONTROLLER（token `K:<朝向>`）
- ITEM_IN（token `IN:<朝向>`）
- ITEM_OUT（token `OUT:<朝向>`）
- GAS（token `GAS:<朝向>`）
- STRESS（token `STRESS:<朝向>`）
- FE（token `FE:<朝向>`）

> roles 数组写法：`"roles": ["ITEM_IN", "ITEM_OUT", "FE", "STRESS", "GAS", "CONTROLLER"]`。

## 注意
- 本档案刻意不含旧版布局 / 旧外观：只按功能需求 + 新一系通用机件（`_shared/kit.py` 19 件）+ 尽量少的自造专属特殊件从 0 设计。
- 必读 `_shared/BRIEF.md`、`_shared/REVISION.md`、`_shared/ROUND3.md`（收敛口径：原版方块感 + 机械动力式稳重机壳、低饱和、去霓虹、厚实盒子 ≥2px、通用件少而准）。
- 用户口径（2026-12-27）：「**最好使用目前有的部件，必要时新增**」——地台 / 立柱 / 管 / 阀 / 泵 / 电机 / 仪表 / 储罐直接用现成通用件；
  专属件只做真正说得出的签名部件（建议 1–3 件）：**灌装头（压头）**、**灌装卡座（瓶座）**、**配气联箱（调压阀块）**。
- 与现有 7 台气体机器拉开差异（已知主色 / 签件）：
  - `cryo_air_tower` 深冷空分塔：暖瓷冷箱 + 粗短塔节 + 翅片换热排；
  - `ammonia_synthesis_tower` 合成氨塔：暖瓷高压筒 + 循环压缩机；
  - `steam_reformer` 蒸汽重整炉：橄榄炉膛 + 转化管段；
  - `ozone_generator` 臭氧发生器：暖瓷放电管 + 高压变压器；
  - `cvd_furnace` 气相沉积炉：石墨石英管 + 加热套；
  - `gas_mixer` 气体混配器：橄榄气瓶台架 + 混配阀组 + 缓冲罐；
  - `atmosphere_collector` 大气收集机：钢灰机壳 + 百叶进气塔 + 离心风机。
  - **brick（砖红搪瓷）还没人用**：本机以砖红搪瓷为主色（地台 + 灌装柜 + 折板顶），钢灰做机械件，石墨（gl 滚轮）做输送段；
    造型像「灌装台 / 充瓶压头」：空瓶从左侧滚轮进 → 中央卡座上被压头灌装 → 右侧滚轮出；背面是泵 + 配气联箱的气路，接背面底座 GAS 口。
- 不要参考 `预览/气体线-新版-20261226/`、`预览/气体线-新版四台-20261226/`、`预览/第四代-重做-20261227/` 或任何旧设计 / 旧层图；
  `gas_mixer` 已有气瓶架（`cyl_rack` / `gr`）与混配阀组，本机**不重复造气瓶架**，改用「滚轮台 + 卡座 + 压头」的灌装线造型避免撞件。

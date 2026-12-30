# 本机档案 · `steam_reformer`「蒸汽重整炉」 / Steam Reformer

> 本档案只含功能需求与必需角色（不含任何旧设计 / 旧 v4g 外观，避免被旧框架带偏）。新设计完全自由（尺寸/布局/端口都可重定），
> 但 `roles` 必需角色必须与下表一致（render.py 精确校验）。

## 功能
蒸汽重整 + 煤气化（4 条配方）：
- 水 1000（液体进）→ 水蒸气 1000（60 刻 · 2040 FE · 加热）
- 煤 ×1 + 水蒸气 1000 → CO 500 + H₂ 500（120 刻 · 4800 FE · 32 SU · 高温）
- 煤 ×1 + 氧气 500 → CO 1000（80 刻 · 3200 FE · 32 SU · 高温）
- CO 1000 + 水蒸气 1000 → CO₂ 1000 + H₂ 1000（80 刻 · 3200 FE · 加热）
有液体输入口（水），气体口双向（进蒸汽/氧气/CO、出合成气/CO₂/H₂），物品进为煤。

## 必需角色（machine.json 的 `roles`，恰 1 个/角色）
- CONTROLLER（token `K:<朝向>`）
- FE（token `FE:<朝向>`）
- STRESS（token `STRESS:<朝向>`）
- GAS（token `GAS:<朝向>`）
- FLUID_IN（token `FLUID_IN:<朝向>`）
- ITEM_IN（token `IN:<朝向>`）
- ITEM_OUT（token `OUT:<朝向>`）

> roles 数组写法（示例）：`"roles": ["ITEM_IN", "ITEM_OUT", "FLUID_IN", "FE", "STRESS", "GAS", "CONTROLLER"]`（严格用这张表，不要多 FLUID_OUT/HEAT）。

## 注意
- 本档案刻意不含旧版布局/旧外观/旧 v4g 造型件：请只按功能需求 + 新一系通用机件（`_shared/kit.py` 25 件）+ 自造专属特殊件从 0 设计。
- 必读 `_shared/BRIEF.md`（语法/校验/通用件速查）、`_shared/REVISION.md`、`_shared/ROUND3.md`（最新收敛口径：原版方块感 + 机械动力式稳重机壳、低饱和、去霓虹、厚实盒子 ≥2px、通用件少而准）。
- 不要参考 `预览/气体线-新版-20261226/`、`预览/气体线-新版四台-20261226/`、`预览/第四代-重做-20261227/` 或任何旧设计/旧层图。
- 与同族 `cvd_furnace`（同属「炉/腔族」）剪影/主色/签名件要明显不同。

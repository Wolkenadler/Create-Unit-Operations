# 本机档案 · `ammonia_synthesis_tower`「合成氨塔」 / Ammonia Synthesis Tower

> 本档案只含功能需求与必需角色（不含任何旧设计 / 旧 v4g 外观，避免被旧框架带偏）。新设计完全自由（尺寸/布局/端口都可重定），
> 但 `roles` 必需角色必须与下表一致（render.py 精确校验）。

## 功能
哈伯法合成氨：氮气 500 mB + 氢气 1500 mB → 氨 1000 mB（200 刻 · 20000 FE · 96 SU · 加热=机内电加热，FE 供电即满足）。
气体口（GAS）双向：进气（N₂/H₂）与出气（NH₃）都经同一类气体口；高压合成塔体 + 催化床 + 循环压缩机 + 换热余热回收的工业气质。

## 必需角色（machine.json 的 `roles`，恰 1 个/角色）
- CONTROLLER（token `K:<朝向>`）
- FE（token `FE:<朝向>`）
- STRESS（token `STRESS:<朝向>`）
- GAS（token `GAS:<朝向>`）
- ITEM_IN（token `IN:<朝向>`）
- ITEM_OUT（token `OUT:<朝向>`）

> roles 数组写法（示例）：`"roles": ["ITEM_IN", "ITEM_OUT", "FE", "STRESS", "GAS", "CONTROLLER"]`。

## 注意
- 本档案刻意不含旧版布局/旧外观/旧 v4g 造型件：请只按功能需求 + 新一系通用机件（`_shared/kit.py` 25 件）+ 自造专属特殊件从 0 设计。
- 必读 `_shared/BRIEF.md`（语法/校验/通用件速查）、`_shared/REVISION.md`、`_shared/ROUND3.md`（最新收敛口径：原版方块感 + 机械动力式稳重机壳、低饱和、去霓虹、厚实盒子 ≥2px、通用件少而准）。
- 不要参考 `预览/气体线-新版-20261226/`、`预览/气体线-新版四台-20261226/`、`预览/第四代-重做-20261227/` 或任何旧设计/旧层图。
- 与同族 `cryo_air_tower`（同属「塔族」）剪影/主色/签名件要明显不同。

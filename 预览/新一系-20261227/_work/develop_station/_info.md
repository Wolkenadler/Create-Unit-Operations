# 本机档案 · `develop_station`「显影站」 / Develop Station

> 本档案只含功能需求与必需角色（不含任何旧设计，避免被旧框架带偏）。新设计完全自由（尺寸/布局/端口都可重定），
> 但 `roles` 必需角色必须与下表一致（render.py 精确校验）。

## 功能
碱性显影液溶掉曝光区的胶；应力 + 进液（FLUID_IN），湿台。

## 必需角色（machine.json 的 `roles`，恰 1 个/角色）
- CONTROLLER（token `K:<朝向>`）
- FE（token `FE:<朝向>`）
- STRESS（token `STRESS:<朝向>`）
- ITEM_OUT（token `OUT:<朝向>`）
- ITEM_IN（token `IN:<朝向>`）
- FLUID_IN（token `FLUID_IN:<朝向>`）

> roles 数组写法（示例）：`"roles": ["ITEM_IN", "ITEM_OUT", "FE", "STRESS", "CONTROLLER"]`（再加本机额外的 FLUID_IN / FLUID_OUT / GAS / HEAT / GAS_CHAMBER）。

## 注意
- 本档案**刻意不含旧版布局/旧外观**：请只按功能需求 + 新通用机件从 0 设计，不要参考 `预览/第四代-重做-20261227/` 或更早的任何机器设计。


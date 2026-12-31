# 本机档案 · `leaching_vat`「选矿浸出槽」 / Beneficiation & Leaching Vat

> 本档案只含功能需求与必需角色（不含任何旧设计，避免被旧框架带偏）。新设计完全自由（尺寸/布局/端口都可重定），
> 但 `roles` 必需角色必须与下表一致（render.py 精确校验）。

## 功能
选矿精制 / 浸出洗涤（12 条 `refine_*` 配方，现在全部用 Create 加热搅拌硬凑：碎矿 + 水 500 mB + 方解石 → 精矿）：
- `crushed_pyrite` → `refined_pyrite`；`crushed_ilmenite` → `refined_ilmenite`；`crushed_molybdenite` → `refined_molybdenite`；`crushed_wolframite` → `refined_wolframite`
- 另 8 种：cassiterite / cobalt / fluorite / galena / manganese / nickel / apatite / borax 同一套（碎矿 + 水 500 + 方解石 → 精矿）

工艺流程：碎矿与方解石/药剂经料斗加入串联的浸出槽，水从液体口注入，机械搅拌（或浸槽+搅拌电机）把矿浆在槽间逆流洗涤/浸出，
精矿从出料端送出；配套加药斗、浸出槽排、搅拌驱动、给液管与阀门、尾矿/浓密斗。

## 必需角色（machine.json 的 `roles`，恰 1 个/角色）
- CONTROLLER（token `K:<朝向>`）
- FE（token `FE:<朝向>`）
- STRESS（token `STRESS:<朝向>`）
- FLUID_IN（token `FLUID_IN:<朝向>`）
- ITEM_IN（token `IN:<朝向>`）
- ITEM_OUT（token `OUT:<朝向>`）

> roles 数组写法（示例）：`"roles": ["ITEM_IN", "ITEM_OUT", "FLUID_IN", "FE", "STRESS", "CONTROLLER"]`（严格用这张表，不要多 GAS / FLUID_OUT / HEAT）。

## 设计提示（供参考，可自由发挥）
- 签名剪影：**一排串联的浸出槽 + 搅拌驱动 + 加药/加料斗 + 给液管阀**：可直接用 kit 的 `rk` 浸槽（相邻并排连纹成长槽，液面 y=8）作主体，
  槽上跨搅拌电机/搅拌轴（`dy` 或自造搅拌头）、一端 `ld` 料斗加碎矿/方解石、`rg`/`zf` 管阀给水、出料端 `gl` 滚轮段或出料台/浓密斗；
  可选自造专属件：搅拌槽盖/搅拌轴、溢流堰/浓密器、精矿过滤槽、给料螺旋。
- 主色建议钢灰 + 搪瓷米白/橄榄（**不要**做成砖色大池 + 圆罐 + 冷凝管阵列，那是 `chemistry_pool` 化学反应池：砖红砖台 + 立式储罐 + 料斗 + 多段处理槽 + 外壳冷凝管；也**不要**做成深色石墨电解池 `electrolysis_pool`）。湿法选矿槽组要读成「矿浆槽排 + 搅拌」而不是化学反应池。
- 可用通用件：`rk` 浸槽、`dz` 地台、`ld` 落料斗、`dy` 电机、`rg`/`zf` 管、阀、`gl` 滚轮段、`kj` 立柱、`dg` 折板顶（可选）；通用件少而准，避免堆砌。
- 专属件 2–4 件：如搅拌槽体/搅拌轴底座、加药斗/给料器、溢流堰/浓密斗、过滤/出料段。

## 同族差异（必须拉开）
- `chemistry_pool` 化学反应池：砖色大池 + 圆罐 + 料斗 + 多段处理槽 + 冷凝管，带 FLUID_IN/FLUID_OUT/GAS/HEAT（液化反应，砖红主色）。
- `electrolysis_pool` 电解池：深色石墨池 + 石墨电极 + 低矮紧凑（石墨主色）。
- 本机是 **选矿/浸出槽组**（通常多格并排槽体 + 搅拌浆 + 矿浆液面），主色 steel/porcelain/olive，与两池明显不同；与同批 4 台炉子（长筒/坩埚/真空罐/箱式炉）也要拉开。

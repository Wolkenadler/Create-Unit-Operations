# 第 4 批整改变更记录（2026-12-28）

主题：尾巴收尾 —— 删除无下游的 `gas_mix_sin_precursor`（沿用第 3 批 F-01 收尾）+ 小型机外壳换砖色（与主机一致）+ 给两个死端物品补下游（镧系抛光 / 荧光石）+ 两处过时 gate / desc 文案 + 语言同步 + 已知近似注记。

## 1. 改动文件清单

### 1.1 删除无下游的 `gas_mix_sin_precursor`

| 文件 | 改动 |
|---|---|
| `src/main/resources/data/unit_operations/recipe/gas_mix_sin_precursor.json` | **删除**（第 3 批删 `gas_cvd_sin_passivation` 后唯一消费方消失；输出 SiH₄ 250 / NH₃ 750 的混配气已无人消费）。 |
| `工具/research_tree_data.py` | `gas_mixer` 节点 `desc`：`H2/CO 合成气、CO2/H2 甲醇气、SiO2 / SiN 前驱气、氨合成进料 5 条机器配方` → `H2/CO 合成气、CO2/H2 甲醇气、SiO₂ 前驱气、氨合成进料 4 条机器配方`。`gate` 无数字未改。 |
| `工具/gen_research_tree.py` | 注释里 machine_recipe 统计 `61 条 = … 混配 5 …` → `60 条 = … 混配 4 …`。期望统计 `(205, 170, 28, 7)` 最终不变（删 1 条 `machine_recipe` −1 专有，补 1 条 `process_station` +1 专有，见 1.3）。 |
| `src/main/resources/data/unit_operations/research_tree.json` | **重新生成**：`gas_mixer` 解锁 **6 → 5** 条（中控台 + 4 条 `gas_mix_*`）。 |

中间态实测：删配方后先跑 `gen_research_tree.py` 触发断言 `gated=204 uo=169 console=28 chip=7`（205→204、170→169），补上 `rock_polish_wafer_lanthana` 后恢复 `(205, 170, 28, 7)`。

### 1.2 小型机外壳换砖色（与晶体管主机一致）

| 文件 | 改动 |
|---|---|
| `src/main/java/com/rog/unit_operations/multiblock/MinicomputerLayout.java` | `CABINET_ID` `"v4_cabinet"` → `"v4_cabinet_brick"`；字段 javadoc「奶油柜体」→「砖色耐酸砖柜体」；类头符号表 `V` 说明「奶油柜体（复用 v4_cabinet）」→「砖色耐酸砖柜体（复用 v4_cabinet_brick）」。ROWS 字面量未动（V=5 格不变）。 |
| `工具/gen_blueprint_minicomputer.py` | `SYMBOLS["V"]` `("v4_cabinet", -1, "SHELL")` → `("v4_cabinet_brick", -1, "SHELL")`；文件头 `🔴 v4_cabinet（V4ConnectedBlock…）` → `v4_cabinet_brick`。`V4_CONN_IDS` 已含 `v4_cabinet_brick`（26 件之一），核对无需增删。 |
| `src/main/resources/assets/unit_operations/schematics/小型机蓝图.nbt` | **重新生成**：`minicomputer 5x4x5 blocks=52 palette=16 v4_conn=5 -> 小型机蓝图.nbt`（564 B；palette 含 `unit_operations:v4_cabinet_brick`，不含 `unit_operations:v4_cabinet`）。脚本读回校验 + `verify_v4_conn` 通过。 |

### 1.3 给两个死端物品补下游（新增 2 条配方）

| 文件 | 改动 |
|---|---|
| `src/main/resources/data/unit_operations/recipe/rock_polish_wafer_lanthana.json` | **新建**：`unit_operations:process_station` / `station=polish` / `silicon_wafer + lanthanum_oxide` / `fluid=minecraft:water` → `polished_wafer`（照 `rock_polish_wafer_ceria.json` 字段格式；氧化镧玻璃抛光）。自动归 `polisher` 节点（`STATION_TO_NODE['polish']`）→ `polisher` 解锁 **5 → 6**。 |
| `src/main/resources/data/unit_operations/recipe/phosphor_glowstone.json` | **新建**：`minecraft:crafting_shaped`，pattern `[" G ","GPG"," G "]`，key `G=minecraft:glass` / `P=unit_operations:rare_earth_phosphor`，结果 `minecraft:glowstone ×2`（不受科研门禁；pattern 3 行等宽、key 与 pattern 非空字符双向覆盖）。 |
| `工具/research_tree_data.py` | `polisher` 节点 `desc`：`另有氧化铝 / 氧化铈浆料两条替代路线。氧化铝来自…` → `另有氧化铝 / 氧化铈 / 氧化镧浆料三条替代路线（氧化镧来自稀土反萃）。氧化铝来自…`。`gate` 无数字未改。 |

### 1.4 两处过时 gate / desc 文案（C-07 / C-08 尾巴）

| 节点 | 字段 | 旧 | 新 |
|---|---|---|---|
| `die_attacher` | `desc` | 「…中控台走奶油柜体，基座用钢灰基座（高纯锌），特征料 = 精密构件。」 | 「…中控台走奶油柜体，特征料 = 精密构件，中心料 = 热台（v4_hotplate）。」 |
| `die_attacher` | `gate` | 「奶油搪瓷 + 钢灰基座（高纯锌）」 | 「奶油搪瓷 + 热台（v4_hotplate）」 |
| `wire_bonder` | `gate` | 「奶油搪瓷 + 钢灰基座（高纯锌）」 | 「奶油搪瓷 + 键合线（bond_wire）」 |

（`wire_bonder` 的 `desc` 未含钢灰基座，未改。）

### 1.5 语言同步

- `src/main/resources/assets/unit_operations/lang/zh_cn.json`：同步 `gas_mixer.desc`、`polisher.desc`、`die_attacher.desc` 共 3 键，与 `research_tree.json` 逐字一致。
- `src/main/resources/assets/unit_operations/lang/en_us.json`：同步对应 3 个 `desc`（4 machine recipes / SiO₂ precursor gas；three alternative routes … lanthanum oxide slurry (lanthanum from rare-earth back-extraction)；center item = hotplate (v4_hotplate)），保持非空。
- 其余节点（`wire_bonder` 等）title/sub/desc 未变，无需同步。

### 1.6 其它

- `工具/audit_recipes_20261227/audit_data.json` 由只读审计 `audit.py` 重跑刷新（已不含 `gas_mix_sin_precursor`，含 2 条新配方）。
- 本文件 `工具/audit_recipes_20261227/batch4_changes.md` 新建。
- 未改 `UnitOperationsSelfTest.java`，未跑 gradle，未 commit，未动 `logs/`。

## 2. 最终数字

- 配方总数：**590**（589 − `gas_mix_sin_precursor` + `rock_polish_wafer_lanthana` + `phosphor_glowstone`）；类型 19、链 11。
  - `unit_operations:machine_recipe`：**61 → 60**（混配 5 → 4）。
  - `unit_operations:process_station`：**71 → 72**。
  - `minecraft:crafting_shaped`：**32 → 33**。
- 研究树：节点 **36**（起点 1 + 研究 35）· 分支 7 · 最长深度 **10**（11 列）· 前置边 **65**。
- 门禁配方：**205** = 专有类型 **170** + P1+ 中控台 **28** + 芯片应用 **7**（中间态 204 / 169 仅出现在删除后、补配方前）。
- 成本合计不变：**268 卡 · 308,000 FE · 2,625 s**；`research_tree.json` 39,956 B。
- 解锁数：`gas_mixer` **6 → 5**（中控台 + `gas_mix_ammonia_feed` / `co2_h2` / `sio2_precursor` / `syngas_h2_co`）；`polisher` **5 → 6**（中控台 + `fab_polish_substrate` / `fab_polish_wafer` / `rock_polish_wafer_alumina` / `ceria` / `lanthana`）。其它节点解锁数不变。
- 小型机蓝图：`minicomputer 5x4x5 blocks=52 palette=16 v4_conn=5`（564 B；V 柜体 5 格 = `v4_cabinet_brick`）。

## 3. 自检结果

- `python 工具/gen_research_tree.py`：**0 报错**（节点 36 / 门禁 205 = 170 + 28 + 7 / 归属唯一、配方均存在 / 成本 268 卡 · 308,000 FE · 2,625 s）。
- `python 工具/gen_blueprint_minicomputer.py`：**通过**（`blocks=52 palette=16 v4_conn=5`；读回校验 + `verify_v4_conn` OK）。
- `PYTHONIOENCODING=utf-8 python 工具/audit_recipes_20261227/audit.py`（只读，重写 `audit_data.json`）：
  - 配方总数 **590** | 类型 19 | 链 11；
  - 未知物品 / 流体 / 气体 / 标签 / 机器 / 工位 均 **0**；数值越界 **0**；comp 异常 **0**；语言缺失 **0**；未入研究树自有类型 **0**；门禁指向不存在配方 **0**（重复组 14、无产出仅消耗 12 为既有提示项）；
  - 有产出无消耗（orphan）**246**（其中方块 236 / 物品 10）；`lanthanum_oxide`、`rare_earth_phosphor` 已不在 orphan 列表（消费方分别为 `rock_polish_wafer_lanthana.json`、`phosphor_glowstone.json`）。
- 临时 python 核对：
  1. `zh_cn` 36 节点的 title/sub/desc 与 `research_tree.json` 全等（mismatch/missing = 0）；`en_us` 36×3 键无缺失、无空串。
  2. `gas_mix_sin_precursor.json` 不存在；`research_tree.json` 无该配方引用。
  3. `MinicomputerLayout.CABINET_ID == "v4_cabinet_brick"`；`gen_blueprint_minicomputer.py` 的 `SYMBOLS["V"] == "v4_cabinet_brick"`；`V4_CONN_IDS` 含 `v4_cabinet_brick`；蓝图 palette 含 `unit_operations:v4_cabinet_brick`、不含 `unit_operations:v4_cabinet`。
  4. `rock_polish_wafer_lanthana.json` 与 `phosphor_glowstone.json` 存在、JSON 合法；`phosphor_glowstone` pattern 3 行 × 3 列等宽，非空字符 {G, P} 与 key 双向一致。
  5. `gas_mixer` 解锁 5 条、`polisher` 解锁 6 条、前置边 65 条。
  6. `audit_data.json`：`unit_operations:machine_recipe` 60、`unit_operations:process_station` 72、总 590；`lanthanum_oxide` / `rare_earth_phosphor` 均非 orphan。
  7. `ModV4Blocks.IDS` 含 `v4_cabinet_brick`（第 127 组白名单不受影响）。

## 4. 保留的已知近似（未改数据）

| 项 | 现状 | 建议方向 |
|---|---|---|
| **O-02 海绵钛**（`metal_titanium_sponge.json`） | 仍是 `create:mixing` heated：`titanium_dioxide ×1 + minecraft:coal ×1 → titanium_sponge ×1`（碳直接还原 TiO₂ 的简化）；下游 `metal_titanium_ingot` 2 海绵钛 → 1 钛锭（compacting heated，未走真空熔炼）。数据本轮未改。 | 条件允许时拆两步克劳尔法：TiO₂ + 煤 + Cl₂（2000 mB）→ 中间钛氯化物（TiCl₄）+ CO/CO₂，再 + Mg/Na → 海绵钛 + 氯化物（Mg 循环）；不做新物种时至少在手册 / JEI 注明「碳热还原简化」。 |
| **P507 合成用乙醇代 2-乙基己醇**（`p507_synthesis.json`） | 仍是 `phosphorus_trichloride + ethanol ×2 + benzene → p507_extractant`（加热混合 120 刻）；乙醇（C2）代替工业 2-乙基己醇（C8），苯作为反应物消耗。数据本轮未改。 | 新增 2-乙基己醇物品/流体替换 `ethanol`；`benzene` 改为不消耗溶剂或删除；顺带处理 `pcl3_synthesis` 氯气 500→1500 与 `p507_regen` 50% 回收率（同属 O-06）。 |
| **NdFeB 用硼砂当硼源**（`ndfeb_alloy.json`） | 配比已改 2 Nd + 14 Fe + 1 `borax_dust`（`create:mixing` heated 120 刻；Nd:Fe 已按 Nd₂Fe₁₄B 比例），硼源仍是十水硼砂（未还原 / 未除 Na·O·结晶水）。数据本轮未改。 | 改用硼铁（FeB）或电解硼作硼源并注明除渣；`ndfeb_sinter` 注明「真空 / 惰性气氛烧结近似」（同属 O-04）。 |

## 5. `UnitOperationsSelfTest.java` 预计会红的引用行（只记录，不改 Java）

### 5.1 `gas_mix_sin_precursor` 删除

| 行号 | 断言摘要 | 原因 / 现状 |
|---|---|---|
| L33115-33125 | 第 142 组：`compactRecipe(rd, "gas_mix_sin_precursor")` 的字段断言 | 文件已删，`compactRecipe` 返回 null → `mixSin != null` 为 false → **红**。其余 4 条 `gas_mix_*` 断言（L33068-33114）不受影响，仍绿。 |
| L36092-36152 | 第 151 组：`mixIds` 数组含 `"gas_mix_sin_precursor"`（L36093），逐条核对 `inputs.gases` / `outputs` / 数值；check 文案写「混配器 5 条 gas_mix_*」 | `i=2` 读不到文件 → `root == null` → `row = false` → `mixOk = false` → **红**。其余 4 条行数据仍匹配。 |
| L36236-36243 | 第 151 组：遍历 `mixIds` 断 `ownerOf("unit_operations:" + id)` 非空且属 `gas_mixer`；check 文案写「gas_mixer 仍归 5 条」 | `ownerOf("unit_operations:gas_mix_sin_precursor") == null` → `mixerOwned = false` → **红**（实际归属 4 条配方 + 中控台；解锁表共 5 条）。 |

仅注释 / 文案（不改不影响编译，已过时）：
- L745（「混配器 5 条改管网进气」）、L35873、L35883、L36091、L36151（check 标题「混配器 5 条 gas_mix_*」）仍写 5 条。

仍绿的相关断言：
- L36279-36290 第 151 组 `gas_mixer` 研究节点 zh 文案与 `research_tree.json` 逐字一致 + 含「管网进气」：已同步 desc（4 条机器配方 / SiO₂ 前驱气），**仍绿**。
- L37238-37251 第 153 组 `gas_mixer`「中心料 = 气体阀门」/ 不再写气体接口：未改该字段，**仍绿**。
- L36254-36263 JEI 信息页「管网进气 / 不再吃气瓶」：未改 JEI 文案，**仍绿**。

### 5.2 门禁 / 专有类型计数（205 → 204 → 205 中间态）

| 行号 | 断言摘要 | 原因 / 现状 |
|---|---|---|
| L30213 | 第 138 组：门禁配方 205 条 | 最终 **205**，仍绿（中间态 204 只在生成器断言出现，未进 Java 测试）。 |
| L30231 | 第 138 组：`ids.size() == 205` | 最终 205，仍绿。 |
| L30296-30297 | 第 138 组：专有类型 170 + 中控台 28 + 芯片应用 7 | 最终 170 / 28 / 7，仍绿。 |
| L30354-30357 | 第 138 组：起点锁定 205 条 | 最终 205，仍绿。 |
| L36242 | 第 151 组：`gatedRecipeCount() == 205` | 最终 205，仍绿（同 check 因 `mixIds` 仍红，见 5.1）。 |
| L37064 | 第 152 组：`gatedRecipeCount() == 205` | 最终 205，仍绿。 |

说明：`gen_research_tree.py` 的断言 `(gated, uo, console_n, chip_n) != (205, 170, 28, 7)` 未改动；删除 `gas_mix_sin_precursor` 后单独运行会打印 `gated=204 uo=169 console=28 chip=7` 并退出 1，补上 `rock_polish_wafer_lanthana` 后恢复 205/170 通过。

### 5.3 `polisher` / `die_attacher` / `wire_bonder` 文案与解锁

| 行号 | 断言摘要 | 原因 / 现状 |
|---|---|---|
| — | `polisher` 解锁数 / desc | selftest 无 polisher 解锁计数或 desc 断言（仅 L30453/30470 前置就绪列表中出现 `polisher` 节点名，未变）；`rock_polish_wafer_*` 仅 L11395-11406（alumina）与 L15103-15111（ceria）两条单配方内容断言，未变 → **预计全绿**。 |
| — | `die_attacher` / `wire_bonder` desc / gate | selftest 无二者 `research_node.*.desc` 或 gate 文案断言（L6758-6759 / L6964-6965 / L7118 / L8226 仅映射 / 前置表；L34242 注释 `// v4_cabinet` 属小型机）；`die_attacher` / `wire_bonder` 节点解锁数未变 → **预计全绿**。 |
| L33834-33839 | 第 144 组：zh_cn 36 节点 × 3 键逐字一致 / en 非空 | 已同步 3 个 desc，**预计仍绿**。 |

### 5.4 小型机外壳 v4_cabinet → v4_cabinet_brick

| 行号 | 断言摘要 | 原因 / 现状 |
|---|---|---|
| L27291-27600 区间（第 127 组） | 33 台 spec 非空气 cell 方块 id 在白名单（`ModV4Blocks.IDS` + `ModV5Blocks.IDS` + 锚点 + 本机控制器）内 | `ModV4Blocks.IDS` 含 `v4_cabinet_brick`（第 81-82 / 135-136 行列表）→ **仍绿**。 |
| L34168-34267（第 146 组） | 布局符号 / 角色分布 / 关键格 / expectedId（仅控制器与三端口）/ authoredFacing（V 格要求 NO_FACING）/ 四向成型 | 只校验符号与朝向，未校验 V 的具体方块 id（L34242 仅注释 `// v4_cabinet`）；符号 V=5 格未变 → **预计仍绿**。 |
| L34383-34386 | 第 146 组：`小型机蓝图.nbt` 已落盘（gzip · >100 字节） | 新蓝图 564 B、gzip 头合法 → **仍绿**。 |
| L34506-34507 | BlueprintInstaller 收录 `"小型机蓝图.nbt"` | 文件名未变 → **仍绿**。 |

注：全仓 selftest 无 `CABINET_ID` 引用；`v4_cabinet` 其余断言（L28711-28718 第 135 组模型连纹、L30801 / L30982 晶体管主机、L32251 / L32258 / L33137-33155 / L35220 / L36960 中控台合成材料）均与小型机无关，**仍绿**。

### 5.5 `lanthanum_oxide` / `rare_earth_phosphor` 死端与稀土链

| 行号 | 断言摘要 | 原因 / 现状 |
|---|---|---|
| L15252-15258 | 第 114 组：`RareEarthChain.isTerminal("lanthanum_oxide")` / `isTerminal("rare_earth_phosphor")` 等 | `RareEarthChain.TERMINALS` 是 Java 硬编码集合（`RareEarthChain.java` L73-78），本轮未改 Java → 二者仍为 true，**仍绿**。注意：配方数据层面二者已有下游，`RareEarthChain` 图未同步（见遗留疑点）。 |
| L14827-14911 / L15072 / L15363 / L25625-26017 | 稀土反萃产出 / 物品注册 / lang / 配方字段断言 | 本轮未改稀土配方与注册表 → **仍绿**。 |

selftest 无「lanthanum_oxide / rare_earth_phosphor 在配方图中无消费方」类断言；`rock_polish_wafer_*` 无计数断言；`gas_mix_` 配方计数断言仅 5.1 所列 3 处；无配方文件总数断言（L7072 的 589 是物品模型数注释，与本批无关）。

## 6. 遗留疑点

1. **`RareEarthChain.java` 语义未同步**：`TERMINALS` 仍列 `lanthanum_oxide` / `rare_earth_phosphor`、`DOWNSTREAM` 无对应边；数据上已接 `polish` 工位与荧光石合成。现 selftest 断言 `isTerminal` 为 true，故不红；若后续把稀土链图扩展到跨链下游，需同步该纯类图（本轮按要求不改 Java）。
2. **`gas_mix_sin_precursor` 历史台账残留**（仅记录，未改）：`工具/audit_recipes_20261227/balance_table.json` L29、`dump_chem.md` L181、`findings.json` L117、`batch3_changes.md` L178；`UnitOperationsSelfTest.java` L33115-33116 / L36093（见第 5 节）。`audit_data.json` 与 `research_tree.json` 重新生成后已无该配方。
3. **既有过期 JEI 文案（非本批引入）**：`zh_cn.json` / `en_us.json` 的 `jei.unit_operations.info.cvd_furnace.1` 仍写「SiH₄ / NH₃ 生成 SiO₂ / SiN 钝化膜，共 4 条配方」（第 3 批 F-01 删了 `gas_cvd_sin_passivation` 后应为 3 条、SiN 钝化已移走）；不在本批改动范围，未动。
4. **自测仅静态 grep 推演，未跑 gradle**：第 5 节的「预计红」3 处与「预计绿」均需实跑确认；中间态 204/169 未在任何 Java 断言中出现，最终 205/170 与第 3 批更新后的自测一致。

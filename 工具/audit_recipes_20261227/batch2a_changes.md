# 配方合理性整改 · 第 2 批 A 组变更记录（化学计量 / 数值修正）

日期：2026-12-28
范围：只改 `src/main/resources/data/unit_operations/recipe/` 下 27 个配方 JSON（修改），并删除 1 个配方 JSON（共 28 条）。
约束：**未改任何 `.java`、未改 lang、未跑 gradle、未 commit**。工作区有并发会话，逐文件先读后改。

---

## 一、逐条变更（改前 → 改后）

| # | 文件 | 改前 | 改后 | 理由 |
|---|---|---|---|---|
| 1 | `gas_cvd_silane_polysilicon.json` | outputs.gases hydrogen 1000 | hydrogen **2000** | SiH₄ → Si + 2H₂，1 mol 硅烷产 2 mol 氢。 |
| 2 | `gas_reform_coal_gasify.json` | outputs.gases CO 500 + H₂ 500 | CO **1000** + H₂ **1000** | C + H₂O → CO + H₂，与同机另两条 1000 mB = 1 mol 口径一致。 |
| 3 | `gas_chem_claus.json` | gas_inputs H₂S 500 / SO₂ 250；item_outputs sulfur_dust ×1；无 fluid_outputs；fe_per_tick 27 | gas_inputs H₂S **2000** / SO₂ **1000**；sulfur_dust **×3**；新增 fluid_outputs water **2000**；fe_per_tick **30**（60 刻共 1800 FE）；processing_time 60 / heated 不变 | 2H₂S + SO₂ → 3S + 2H₂O，消除「无限刷硫」环（详见第二节核算）。 |
| 4 | `chlor_alkali.json` | electrolyte_amount 250；byproduct_amount 250；阳极 Cl₂ 500、阴极 H₂ 500 | electrolyte_amount **1000**；byproduct_amount **1000**；两极气 500 不变 | 2NaCl + 2H₂O → Cl₂ + H₂ + 2NaOH：1 mol 盐水 → Cl₂ 500 + H₂ 500 + NaOH 1000。 |
| 5 | `electrolysis_water.json` | electrolyte_amount 250；O₂ 250 / H₂ 500 | electrolyte_amount **500**；两极气不变 | 0.5 mol 水 → H₂ 500 + O₂ 250。 |
| 6 | `electrolytic_neodymium.json` | heat_requirement heated；electrolyte_amount 250；deposit Nd ×3；spent_anode / anode_slime 均 iron_slag ×1 | heat_requirement **superheated**；electrolyte_amount **25**；deposit Nd **×2**；spent_anode / anode_slime 均 **leach_residue** ×1 | 1 Nd₂O₃ 只含 2 Nd；Nd₂O₃ 无铁，不能再出 iron_slag（顺带堵住 2×iron_slag→6 铁粒漏洞）；电解液按补损计；熔盐 ~1050°C 需过热。 |
| 7a | `chem_pool_boric_acid.json` | borax_dust ×2；sulfuric_acid 500；boric_acid ×2 | borax_dust **×1**；sulfuric_acid **1000**；boric_acid **×4** | Na₂B₄O₇ + H₂SO₄ + 5H₂O → 4H₃BO₃ + Na₂SO₄。 |
| 7b | `chem_boric_acid.json`（create:mixing 旧版） | borax_dust ×2 + sulfuric_acid 500 → boric_acid ×2 | borax_dust **×1** + sulfuric_acid **1000** → boric_acid **×4** | 与池版输入输出保持一致。 |
| 8 | `gas_chem_nh3_oxidation.json` | 无 fluid_outputs | 新增 `fluid_outputs: [{fluid: minecraft:water, amount: 600}]` | 4NH₃ + 5O₂ → 4NO + 6H₂O，补上副产水（其余字段不变）。 |
| 9 | `gas_cvd_sin_passivation.json` | outputs.gases hydrogen 500 | hydrogen **1000**；末尾追加 ammonia **417** | 0.25 mol SiH₄ → 1.0 mol H₂；过量 NH₃ 未反应排出 750 − 333 ≈ 417。inputs / ticks / fe / stress / heat 不变。 |
| 10 | `gas_chem_nitric_oxidize.json` | gas_outputs nitric_oxide 200；无 fluid_outputs | nitric_oxide **500**；新增 fluid_outputs water **250** | 3Si + 4HNO₃ → 3SiO₂ + 4NO + 2H₂O。 |
| 11 | `gas_chem_mond_iron.json` | item_inputs sponge_iron ×2；gas_outputs mixed_gas 1000（CO 800 / CO₂ 200） | sponge_iron **×1**；gas_outputs 改为 carbon_monoxide **1000** | CO 闭路循环，Fe 1→1；high_purity_iron_ingot ×1 不变。 |
| 12 | `electrolytic_copper.json` | electrolyte_amount 250 | electrolyte_amount **25** | 电解液不随电解消耗，只补带出 / 蒸发损耗。 |
| 13 | `craft_copper_anode.json` | 4×copper_ingot + 1×lead_ingot（compacting + heated） | 5×**minecraft:copper_ingot**（去掉 lead_ingot） | 阳极板是粗铜，不含 1/5 铅（4 copper + 1 lead 的写法有误）。 |
| 14 | `precious_reduce.json` | chance：Pt 1.0 / Pd 0.5 / Rh 0.15 / Ir 0.08 | Pt **0.5** / Pd 0.5 / Rh **0.05** / Ir **0.02** | 期望 1.07 锭/批（原 1.73），其余字段不变。 |
| 15 | `gas_strip_ozone_10um.json` | 无 chance / fail_result | chance **0.98**，fail_result `unit_operations:defective_wafer` | 与 `fab_strip_10um.json` 同档良品率对齐（10um↔0.98）。 |
| 15 | `gas_strip_ozone_6um.json` | 无 chance / fail_result | chance **0.96**，fail_result `unit_operations:defective_wafer` | 与 `fab_strip_6um.json` 同档对齐（6um↔0.96）。 |
| 15 | `gas_strip_ozone_3um.json` | 无 chance / fail_result | chance **0.94**，fail_result `unit_operations:defective_wafer` | 与 `fab_strip_3um.json` 同档对齐（3um↔0.94）。 |
| 15 | `gas_strip_ozone_1um.json` | 无 chance / fail_result | chance **0.92**，fail_result `unit_operations:defective_wafer` | 与 `fab_strip_1um.json` 同档对齐（1um↔0.92）。 |
| 16 | `fab_arc_silicon.json` | ingredients = [quartz, quartz, coal] | **[quartz, coal, coal]** | SiO₂ + 2C → Si + 2CO（1 石英 + 2 煤 → 1 冶金硅）。 |
| 17 | `metal_molybdenum_powder.json` | gas_in H₂ 1000；fluid_out water 1000 | H₂ **3000**；water **3000** | MoO₃ + 3H₂ → Mo + 3H₂O。 |
| 18 | `metal_tungsten_powder.json` | gas_in H₂ 1000；fluid_out water 1000 | H₂ **3000**；water **3000** | WO₃ + 3H₂ → W + 3H₂O。 |
| 19 | `metal_molybdenum_oxide.json` | gas_in O₂ 1000；gas_out SO₂ 1000 | O₂ **3500**；SO₂ **2000** | MoS₂ + 3.5O₂ → MoO₃ + 2SO₂。 |
| 20 | `pcl3_synthesis.json` | gas_in chlorine 500 | chlorine **1500** | P₄ + 6Cl₂ → 4PCl₃：1 mol PCl₃ 需 1.5 mol Cl₂（兼顾原料按 1 件计口径）。 |
| 21 | `p507_regen.json` | 2×spent_extractant + NaOH 250 → p507_extractant ×1 | **1×spent_extractant** + NaOH 250 → p507_extractant ×1 | 萃取剂近定量回收（NaOH 250 与输出 1 不变）。 |
| 22 | `re_extract_strip.json` | Ce 无 chance(=1.0)；Nd 0.6；La 0.5；spent_extractant | Ce chance **0.5**；Nd **0.3**；La **0.2**；spent_extractant 不变 | 期望 1.0 个氧化物 / 1 硫酸盐；保持三个 id 与顺序。 |
| 23 | `ndfeb_alloy.json` | Nd×1 + Fe×1 + borax×1 → ndfeb_alloy ×1；time 120；heated | **Nd×2 + Fe×14 + borax×1 → ndfeb_alloy ×1**；time 120 / heated 不变 | Nd₂Fe₁₄B 每 1 mol 化合物含 2 mol Nd + 14 mol Fe + 1 mol B；输入按「1 件 = 1 mol」正好对 1 mol 产物，故输出保持 **×1**（第 23 条按协调者更正落盘）。 |
| 24 | `ndfeb_press_green.json` | create:pressing：ndfeb_powder → ndfeb_green_compact | **删除** | 与磁压机 `magnetic_press_ndfeb.json` 同产物、绕过磁压机；删后只留磁压机路线。 |

合计：**修改 27 个 JSON + 删除 1 个 JSON**。

---

## 二、Claus 硫闭环核算（1000 mB = 1 mol）

相关配方（现状）：

- `gas_chem_h2s.json`：item_in sulfur_dust ×1 + gas_in H₂ 1000 → gas_out H₂S 1000。即 **S + H₂ → H₂S**。
- `chem_pool_sulfur_dioxide.json`：item_in sulfur_dust ×1 + gas_in O₂ 1000 → gas_out SO₂ 1000。即 **S + O₂ → SO₂**。
- `gas_chem_claus.json`（本次改后）：gas_in H₂S **2000**（2 mol）+ SO₂ **1000**（1 mol）→ item_out sulfur_dust **×3** + fluid_out H₂O **2000**（2 mol）。即 **2H₂S + SO₂ → 3S + 2H₂O**。

把前两条按配比接到 Claus：

- 2 mol H₂S 需要 2×(`gas_chem_h2s`)：消耗 **2 个 S** + 2 mol H₂（外部）；
- 1 mol SO₂ 需要 1×(`chem_pool_sulfur_dioxide`)：消耗 **1 个 S** + 1 mol O₂（外部）；
- 合计进料 **3 个 S**；Claus 产出 **3 个 S（sulfur_dust ×3）**。

逐元素核算：

- **S**：进 3 mol（2 S→H₂S + 1 S→SO₂）→ 出 3 mol S，**守恒 ✓**（原「1 S 进 → 3 S 出」的无限刷硫环消失）。
- **H**：进 2 mol H₂ = 4 mol H（外部）→ 出 2 mol H₂O = 4 mol H，**守恒 ✓**。
- **O**：进 1 mol O₂ = 2 mol O（外部，SO₂ 中的 2 O 也来自这 1 mol O₂）→ 出 2 mol H₂O = 2 mol O，**守恒 ✓**。

结论：改后 Claus 段 **S 3 进 3 出**，本身无净增殖；净反应等价于 **2H₂ + O₂ → 2H₂O**（硫只是 1:1 循环载体），需要外部持续供给 H₂（2000 mB/批）与 O₂（1000 mB/批）。任务给的数**守恒且无破绽**，无需再改。

---

## 三、`UnitOperationsSelfTest.java` 引用清单（只记录，不改 Java）

文件：`src/main/java/com/rog/unit_operations/dev/UnitOperationsSelfTest.java`（37201 行）。以下为引用本次改动配方的行号与断言摘要；标 ⚠️ 的断言按旧数值写死，**改 JSON 后会变红**（需后续在 Java 自测批次同步，本次按约束未动）。

### chlor_alkali / electrolysis_water
- L9392-9395：读得到 `electrolysis_water.json` / `chlor_alkali.json`（文件存在，仍过）。
- L9558-9576：身份断言（type / 进料 / 阳极气 / 阴极气 / 副产）仍过；
  - ⚠️ L9568 `byproduct_amount == 250`（现 1000）；
  - ⚠️ L9570 `electrolyte_amount == 250`（现 1000）；
  - ⚠️ L9580 `electrolysis_water electrolyte_amount == 250`（现 500）。
  - 阳极/阴极气量 500/250/500 断言不变，仍过。
- L11423：仅断言氯碱仍吃 `sodium_chloride_solution`（仍过）。
- L17478-17494：第 62 组仅断言两极气 id 与 500/500、250/500（均未改，仍过）。
- L19925-19937：第 76 组仅断言 `#unit_operations:anode/cathode` 标签形状（未改，仍过）。
- L21315-21322：第 84 组断言电解水无 `byproduct`、氯碱有 `sodium_hydroxide_solution`（未改，仍过）。

### electrolytic_copper
- L2617：物品模型表含 `electrolytic_copper`（无关）。
- L3238-3251：文件存在 + type/阳极/阴极/电解液/主产物/残极/阳极泥/`products` 结构（未改，仍过）。
- L3267 / L3358：`deposit count == 3`（未改，仍过）。
- ⚠️ L3355：`electrolyte_amount == 250`（现 25）。
- L3349：铜电解 JSON 路径。
- L13236：`purify_copper_ingot` 吃 `electrolytic_copper ×2`（他配方，无关）。
- L19965-19970：第 76 组仅断言阳极仍为 `{item: copper_anode}`（未改，仍过）。
- L25703-25705：第 119 组断言铜电解不写 `heat_requirement`（未改，仍过）。

### electrolytic_neodymium
- ⚠️ L3373-3378：断言 `heat_requirement == heated`（现 `superheated`）且 `electrolyte_amount == 250`（现 25）。
- ⚠️ L3381-3384：断言 `deposit count == 3`（现 2）、spent_anode/anode_slime count 1（count 仍 1，但 id 变了未在这条断言）。
- ⚠️ L15100-15110：第 114 组断言 `spent_anode`/`anode_slime` 均为 `unit_operations:iron_slag`（现 `leach_residue`）且 `deposit count == 3`（现 2）。
- ⚠️ L25697-25700：第 119 组断言 `heat_requirement == heated`（现 `superheated`）。

### chem_pool_boric_acid / chem_boric_acid
- ⚠️ L30063-30074：第 137 组断言 `chem_pool_boric_acid` 含 `count:2`（现 borax ×1 / boric_acid ×4）、`amount:500`（现 1000）。
- L30110-30111：第 137 组断言 `chem_boric_acid` 仍是 `create:mixing`（仍过）。
- ⚠️ L12702-12709：第 109 组断言 `chem_boric_acid` 硼砂 ×2（现 ×1）、硫酸、`count:2`（现 4）。
- L30228、L31294、L32178、L32908、L34256、L35106、L35961、L36675：仅把 `chem_pool_boric_acid.json` 当 `recipeDir` 锚点（文件仍在，均过）。

### 气体线 machine_recipe（group 142）
- ⚠️ L32921-32930：`gas_reform_coal_gasify` 断言输出 CO 500 + H₂ 500（现 1000/1000）。
- ⚠️ L32982-32991：`gas_cvd_silane_polysilicon` 断言输出 H₂ 1000（现 2000）。
- ⚠️ L33007-33016：`gas_cvd_sin_passivation` 断言 outputs.gases 仅 `hydrogen 500`（现 1000 + ammonia 417）。

### 气体化学 chemistry_pool（group 143，r143Pool 精确子串断言，helper 在 L33587）
- ⚠️ L33448-33456：`gas_chem_claus` 断言 H₂S 500 / SO₂ 250、sulfur ×1、fe_per_tick 27，并 mustNot `fluid_outputs`（现 2000/1000、×3、30、有 water 2000）。
- ⚠️ L33469-33479：`gas_chem_mond_iron` 断言 sponge_iron ×2、gas_outputs mixed_gas 1000 {CO 800, CO₂ 200}（现 ×1、CO 1000）。
- L33493-33500：`gas_chem_nh3_oxidation` 断言输入/输出数值与 time/fe/heat 仍匹配；mustNot 仅 `item_inputs`/`item_outputs`，新增 `fluid_outputs` 不在禁用表内（仍过，但未覆盖水 600）。
- ⚠️ L33522-33529：`gas_chem_nitric_oxidize` 断言 nitric_oxide 200 且 mustNot `fluid_outputs`（现 500 + water 250）。
- L30307：研究树只断言 `gas_chem_mond_iron` 归属 `steam_reformer`（未改，仍过）。
- L30234 附近：`gas_strip_ozone_*` 入树说明（仅注释/门禁，仍过）。

### gas_strip_ozone_10um / 6um / 3um / 1um
- ⚠️ L33551-33564：调用 `r143Station(...)`，helper 在 L33612-33624 对整份 JSON 做**逐字相等**比较（期望无 `chance`/`fail_result`）；新增两个字段后必红。
- L33621：`不写 amount/count` 子断言仍过（`chance` 不是 `count`）。
- L33566-33570：`fab_strip_10um` / `fab_etch_10um` 存在性（未改，仍过）。

### fab_arc_silicon
- ⚠️ L7588-7600：第 49 组断言 `fab_arc_silicon` 含 `quartz ×2`（现 quartz ×1 + coal ×2），L7594 必红；station/result/无 fluid 断言仍过。

### metal_molybdenum_powder / metal_tungsten_powder / metal_molybdenum_oxide
- ⚠️ L12878-12891：`metal_tungsten_powder` 断言 gas_in H₂ 1000、fluid_out water 1000（现 3000/3000）。
- ⚠️ L12941-12956：`metal_molybdenum_oxide` 断言 O₂ 1000、SO₂ 1000（现 3500/2000）。
- ⚠️ L12958-12972：`metal_molybdenum_powder` 断言 H₂ 1000、water 1000（现 3000/3000）。

### pcl3_synthesis
- ⚠️ L25574-25583：第 119 组断言 chlorine `amount:500`（现 1500）；type/原料/id/time 断言仍过。

### p507_regen
- ⚠️ L25637-25645：第 119 组断言 `spent_extractant` 出现 2 次（现 1 次）。
- ⚠️ L26021-26028：第 121 组断言 `spent_extractant` ×2（现 ×1）、NaOH 250 与输出 1 不变。

### re_extract_strip
- ⚠️ L15074-15088：第 114 组断言 Nd `chance:0.6`、La `chance:0.5`（现 0.3/0.2），且 Ce 无 chance 断言已过期（现 0.5）。
- ⚠️ L25616-25627：第 119 组断言 Nd 0.6 / La 0.5。
- L26014-26018：第 121 组仅断言 4 产出且不产荧光粉（仍过）。
- L25533 注释描述「Ce + 60% Nd + 50% La」已过期（仅注释）。

### ndfeb_alloy / ndfeb_press_green
- L15218-15224：第 114 组断言 NdFeB 合金为 create:mixing + heated + 三种原料 + 产物 id（不查件数，仍过）。
- ⚠️ L15233-15238：`ndfeb_press_green` 断言文件存在、type=pressing、产出 green_compact（已删除，必红）。
- L26530-26531：第 123 组 `magnetic_press_ndfeb.json` 存在（保留，仍过）。
- L14838 / L14922：物品 id 列表含 `ndfeb_alloy` 等（无关）。

### precious_reduce
- ⚠️ L25416、L25443-25465：第 118 组断言 Pt 1.0 / Pd 0.5 / Rh 0.15 / Ir 0.08（现 0.5 / 0.5 / 0.05 / 0.02）；type/加热/H₂ 1000/4 产出/时间 160 断言仍过。

### craft_copper_anode
- 自测未见 `craft_copper_anode` 的直接断言（grep `craft_copper_anode` 无命中）；`copper_anode` 命中仅 L2614（物品模型表）与 L3244 / L19966（`electrolytic_copper` 阳极引用，均与本次 `craft_copper_anode` 改动无关）。

---

## 四、自检结果（只读）

- 全量配方 JSON 解析：591 个文件，**0 解析错误**。
- `PYTHONIOENCODING=utf-8 python 工具/audit_recipes_20261227/audit.py`：
  - 未知物品 **0** / 未知流体 **0** / 未知气体 **0** / 未知标签 **0** / 未知机器 **0** / 未知工位 **0**
  - 数值越界 **0** / comp 异常 **0** / 门禁指向不存在配方 **0** / 未入研究树的自有类型配方 **0**
  - 注：首次运行曾短暂出现未知物品 12（`crushed_apatite` / `crushed_borax` / `crushed_fluorite`，与本次改动无关，系并发会话当时尚未落盘对应物品模型），数分钟后复跑已为 **0**。
- 本次 24 条改动逐字段脚本复核：全部与任务指定数值一致（`ndfeb_alloy` 初次写入多写 1 条 Fe，已修正并复验为 Nd×2 + Fe×14 + borax×1 → ndfeb_alloy ×1）。
- 未改 Java / lang / 生成器；未跑 gradle；未 commit。

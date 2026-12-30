### fab_arc_graphite
```json
{"type": "unit_operations:process_station", "station": "arc", "ingredients": [{"item": "minecraft:coal"}, {"item": "minecraft:coal"}, {"item": "minecraft:coal"}, {"item": "minecraft:coal"}], "result": "unit_operations:graphite_powder"}
```

### fab_arc_silicon
```json
{"type": "unit_operations:process_station", "station": "arc", "ingredients": [{"item": "minecraft:quartz"}, {"item": "minecraft:quartz"}, {"item": "minecraft:coal"}], "result": "unit_operations:silicon_ingot"}
```

### fab_chem_bedrock_alloy
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "minecraft:ancient_debris"}, {"item": "minecraft:netherite_ingot"}, {"item": "minecraft:diamond"}, {"item": "minecraft:obsidian"}], "results": [{"id": "unit_operations:bedrock_alloy_ingot"}]}
```

### fab_chem_benzene
```json
{"type": "create:mixing", "ingredients": [{"item": "unit_operations:coal_tar"}], "results": [{"id": "unit_operations:benzene"}, {"id": "unit_operations:naphthalene"}, {"id": "unit_operations:toluene"}]}
```

### fab_chem_chromium
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:chromite_chunk"}, {"item": "minecraft:coal"}], "results": [{"id": "unit_operations:chromium_ingot"}]}
```

### fab_chem_chromium_oxide
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:chromium_ingot"}, {"type": "neoforge:single", "amount": 500, "fluid": "unit_operations:oxygen"}], "results": [{"id": "unit_operations:chromium_oxide"}]}
```

### fab_chem_coal_tar
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "minecraft:coal"}], "results": [{"id": "unit_operations:coal_tar"}]}
```

### fab_chem_e_beam_resist
```json
{"type": "create:mixing", "ingredients": [{"item": "unit_operations:novolak_resin"}, {"item": "unit_operations:naphthoquinone"}, {"item": "unit_operations:toluene"}], "results": [{"id": "unit_operations:e_beam_resist", "count": 2}]}
```

### fab_chem_ethanol
```json
{"type": "create:mixing", "ingredients": [{"item": "minecraft:sugar"}, {"type": "neoforge:single", "amount": 1000, "fluid": "minecraft:water"}], "results": [{"id": "unit_operations:ethanol"}]}
```

### fab_chem_formaldehyde
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:methanol"}, {"type": "neoforge:single", "amount": 500, "fluid": "unit_operations:oxygen"}], "results": [{"id": "unit_operations:formaldehyde"}]}
```

### fab_chem_methanol
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "minecraft:coal"}, {"type": "neoforge:single", "amount": 1000, "fluid": "minecraft:water"}], "results": [{"id": "unit_operations:methanol"}]}
```

### fab_chem_naphthoquinone
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:naphthalene"}, {"item": "unit_operations:chromium_oxide"}, {"type": "neoforge:single", "amount": 500, "fluid": "unit_operations:oxygen"}], "results": [{"id": "unit_operations:naphthoquinone"}]}
```

### fab_chem_novolak
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:phenol"}, {"item": "unit_operations:formaldehyde"}], "results": [{"id": "unit_operations:novolak_resin"}]}
```

### fab_chem_phenol
```json
{"type": "create:mixing", "ingredients": [{"item": "unit_operations:benzene"}, {"type": "neoforge:single", "amount": 500, "fluid": "unit_operations:chlorine"}, {"type": "neoforge:single", "amount": 500, "fluid": "unit_operations:sodium_hydroxide_solution"}], "results": [{"id": "unit_operations:phenol"}]}
```

### fab_chem_photoresist
```json
{"type": "create:mixing", "ingredients": [{"item": "unit_operations:novolak_resin"}, {"item": "unit_operations:naphthoquinone"}, {"item": "unit_operations:ethanol"}], "results": [{"id": "unit_operations:photoresist", "count": 2}]}
```

### fab_clean_substrate
```json
{"type": "unit_operations:process_station", "station": "clean", "ingredients": [{"item": "unit_operations:fused_silica_substrate"}], "fluid": "minecraft:water", "result": "unit_operations:cleaned_substrate"}
```

### fab_clean_wafer
```json
{"type": "unit_operations:process_station", "station": "clean", "ingredients": [{"item": "unit_operations:polished_wafer"}], "fluid": "minecraft:water", "result": "unit_operations:clean_wafer"}
```

### fab_craft_bedrock_alloy_block
```json
{"type": "minecraft:crafting_shaped", "pattern": ["III", "III", "III"], "key": {"I": {"item": "unit_operations:bedrock_alloy_ingot"}}, "result": {"id": "unit_operations:bedrock_alloy_block", "count": 1}}
```

### fab_craft_control_pcb
```json
{"type": "minecraft:crafting_shaped", "pattern": ["CQC", "GRG", "CQC"], "key": {"C": {"item": "minecraft:copper_ingot"}, "Q": {"item": "minecraft:quartz"}, "G": {"item": "minecraft:gold_nugget"}, "R": {"item": "minecraft:redstone"}}, "result": {"id": "unit_operations:control_pcb", "count": 1}}
```

### fab_craft_dicing_tape
```json
{"type": "create:compacting", "ingredients": [{"item": "minecraft:paper"}, {"item": "minecraft:slime_ball"}], "results": [{"id": "unit_operations:dicing_tape", "count": 1}]}
```

### fab_craft_die_attach
```json
{"type": "create:mixing", "ingredients": [{"item": "unit_operations:novolak_resin"}, {"item": "minecraft:gold_nugget"}, {"item": "unit_operations:ethanol"}], "results": [{"id": "unit_operations:die_attach", "count": 2}]}
```

### fab_craft_hand_coated_blank
```json
{"type": "minecraft:crafting_shapeless", "ingredients": [{"item": "unit_operations:hand_polished_substrate"}, {"item": "unit_operations:chromium_ingot"}, {"item": "unit_operations:e_beam_resist"}], "result": {"id": "unit_operations:hand_coated_blank", "count": 1}}
```

### fab_craft_hand_polished_substrate
```json
{"type": "minecraft:crafting_shapeless", "ingredients": [{"item": "unit_operations:high_purity_quartz"}, {"item": "minecraft:diamond"}, {"item": "unit_operations:quartz_dust"}], "result": {"id": "unit_operations:hand_polished_substrate", "count": 1}}
```

### fab_craft_high_purity_quartz
```json
{"type": "minecraft:crafting_shaped", "pattern": ["QQQ", "QDQ", "QQQ"], "key": {"Q": {"item": "minecraft:quartz_block"}, "D": {"item": "minecraft:diamond"}}, "result": {"id": "unit_operations:high_purity_quartz", "count": 1}}
```

### fab_craft_lead_frame
```json
{"type": "create:compacting", "ingredients": [{"item": "minecraft:copper_ingot"}, {"item": "minecraft:copper_ingot"}, {"item": "minecraft:copper_ingot"}, {"item": "minecraft:copper_ingot"}, {"item": "minecraft:gold_nugget"}, {"item": "minecraft:gold_nugget"}, {"item": "minecraft:gold_nugget"}, {"item": "minecraft:gold_nugget"}], "results": [{"id": "unit_operations:lead_frame", "count": 1}]}
```

### fab_craft_machine_control_module_10um
```json
{"type": "minecraft:crafting_shaped", "pattern": [" G ", "GPG", " C "], "key": {"G": {"item": "minecraft:gold_nugget"}, "P": {"item": "unit_operations:control_pcb"}, "C": {"item": "unit_operations:chip_10um"}}, "result": {"id": "unit_operations:machine_control_module_10um", "count": 1}}
```

### fab_craft_machine_control_module_1um
```json
{"type": "minecraft:crafting_shaped", "pattern": [" G ", "GPG", " C "], "key": {"G": {"item": "minecraft:gold_nugget"}, "P": {"item": "unit_operations:control_pcb"}, "C": {"item": "unit_operations:chip_1um"}}, "result": {"id": "unit_operations:machine_control_module_1um", "count": 1}}
```

### fab_craft_machine_control_module_3um
```json
{"type": "minecraft:crafting_shaped", "pattern": [" G ", "GPG", " C "], "key": {"G": {"item": "minecraft:gold_nugget"}, "P": {"item": "unit_operations:control_pcb"}, "C": {"item": "unit_operations:chip_3um"}}, "result": {"id": "unit_operations:machine_control_module_3um", "count": 1}}
```

### fab_craft_machine_control_module_6um
```json
{"type": "minecraft:crafting_shaped", "pattern": [" G ", "GPG", " C "], "key": {"G": {"item": "minecraft:gold_nugget"}, "P": {"item": "unit_operations:control_pcb"}, "C": {"item": "unit_operations:chip_6um"}}, "result": {"id": "unit_operations:machine_control_module_6um", "count": 1}}
```

### fab_craft_molding_compound
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:novolak_resin"}, {"item": "unit_operations:quartz_dust"}, {"item": "minecraft:coal"}, {"item": "minecraft:clay_ball"}], "results": [{"id": "unit_operations:molding_compound", "count": 2}]}
```

### fab_craft_pellicle
```json
{"type": "minecraft:crafting_shapeless", "ingredients": [{"item": "minecraft:glass_pane"}, {"item": "minecraft:slime_ball"}, {"item": "minecraft:iron_nugget"}], "result": {"id": "unit_operations:pellicle", "count": 1}}
```

### fab_craft_quantum_control_core
```json
{"type": "minecraft:crafting_shaped", "pattern": ["DKD", "BCB", "GRG"], "key": {"D": {"item": "minecraft:diamond"}, "K": {"item": "unit_operations:chip_1um"}, "B": {"item": "unit_operations:bedrock_alloy_block"}, "C": {"item": "unit_operations:machine_control_module_1um"}, "G": {"item": "minecraft:gold_block"}, "R": {"item": "minecraft:redstone_block"}}, "result": {"id": "unit_operations:quantum_control_core", "count": 1}}
```

### fab_craft_quest_command_core
```json
{"type": "minecraft:crafting_shaped", "pattern": [" E ", "GCG", " K "], "key": {"E": {"item": "minecraft:emerald_block"}, "G": {"item": "minecraft:gold_block"}, "C": {"item": "unit_operations:control_pcb"}, "K": {"item": "unit_operations:chip_3um"}}, "result": {"id": "unit_operations:quest_command_core", "count": 1}}
```

### fab_craft_reticle_10um
```json
{"type": "minecraft:crafting_shaped", "pattern": [" D ", "GBG", " R "], "key": {"D": {"item": "minecraft:diamond"}, "G": {"item": "minecraft:gold_block"}, "B": {"item": "unit_operations:hand_coated_blank"}, "R": {"item": "minecraft:redstone"}}, "result": {"id": "unit_operations:reticle_10um", "count": 1}}
```

### fab_craft_seed_crystal
```json
{"type": "minecraft:crafting_shapeless", "ingredients": [{"item": "unit_operations:purified_silicon_ingot"}, {"item": "minecraft:diamond"}], "result": {"id": "unit_operations:seed_crystal", "count": 1}}
```

### fab_craft_self_check_shield_module
```json
{"type": "minecraft:crafting_shaped", "pattern": [" D ", "BCB", " K "], "key": {"D": {"item": "minecraft:diamond"}, "B": {"item": "unit_operations:bedrock_alloy_block"}, "C": {"item": "unit_operations:control_pcb"}, "K": {"item": "unit_operations:chip_1um"}}, "result": {"id": "unit_operations:self_check_shield_module", "count": 1}}
```

### fab_crush_chromite
```json
{"type": "create:crushing", "ingredients": [{"item": "minecraft:deepslate"}], "processing_time": 250, "results": [{"id": "unit_operations:chromite_chunk", "chance": 0.25}]}
```

### fab_crush_chromite_blackstone
```json
{"type": "create:crushing", "ingredients": [{"item": "minecraft:blackstone"}], "processing_time": 250, "results": [{"id": "unit_operations:chromite_chunk", "chance": 0.25}]}
```

### fab_crystal_pull
```json
{"type": "unit_operations:process_station", "station": "crystal", "ingredients": [{"item": "unit_operations:purified_silicon_ingot"}, {"item": "unit_operations:seed_crystal"}], "result": "unit_operations:monocrystal_silicon_ingot", "byproduct": "unit_operations:seed_crystal", "fail_result": "unit_operations:purified_silicon_ingot"}
```

### fab_cut_bond_wire
```json
{"type": "create:cutting", "ingredients": [{"item": "minecraft:gold_ingot"}], "processing_time": 200, "results": [{"id": "unit_operations:bond_wire", "count": 8}]}
```

### fab_develop_10um
```json
{"type": "unit_operations:process_station", "station": "develop", "ingredients": [{"item": "unit_operations:exposed_wafer_10um"}], "fluid": "unit_operations:sodium_hydroxide_solution", "result": "unit_operations:developed_wafer_10um", "tier_op": "COPY", "layer_op": "COPY"}
```

### fab_develop_1um
```json
{"type": "unit_operations:process_station", "station": "develop", "ingredients": [{"item": "unit_operations:exposed_wafer_1um"}], "fluid": "unit_operations:sodium_hydroxide_solution", "result": "unit_operations:developed_wafer_1um", "tier_op": "COPY", "layer_op": "COPY"}
```

### fab_develop_3um
```json
{"type": "unit_operations:process_station", "station": "develop", "ingredients": [{"item": "unit_operations:exposed_wafer_3um"}], "fluid": "unit_operations:sodium_hydroxide_solution", "result": "unit_operations:developed_wafer_3um", "tier_op": "COPY", "layer_op": "COPY"}
```

### fab_develop_6um
```json
{"type": "unit_operations:process_station", "station": "develop", "ingredients": [{"item": "unit_operations:exposed_wafer_6um"}], "fluid": "unit_operations:sodium_hydroxide_solution", "result": "unit_operations:developed_wafer_6um", "tier_op": "COPY", "layer_op": "COPY"}
```

### fab_dice_10um
```json
{"type": "unit_operations:process_station", "station": "saw", "ingredients": [{"item": "unit_operations:passivated_wafer"}, {"item": "unit_operations:dicing_tape"}], "result": "unit_operations:diced_die", "result_count": 4, "tier": 0, "tier_op": "COPY"}
```

### fab_dice_1um
```json
{"type": "unit_operations:process_station", "station": "saw", "ingredients": [{"item": "unit_operations:passivated_wafer"}, {"item": "unit_operations:dicing_tape"}], "result": "unit_operations:diced_die", "result_count": 12, "tier": 3, "tier_op": "COPY"}
```

### fab_dice_3um
```json
{"type": "unit_operations:process_station", "station": "saw", "ingredients": [{"item": "unit_operations:passivated_wafer"}, {"item": "unit_operations:dicing_tape"}], "result": "unit_operations:diced_die", "result_count": 8, "tier": 2, "tier_op": "COPY"}
```

### fab_dice_6um
```json
{"type": "unit_operations:process_station", "station": "saw", "ingredients": [{"item": "unit_operations:passivated_wafer"}, {"item": "unit_operations:dicing_tape"}], "result": "unit_operations:diced_die", "result_count": 6, "tier": 1, "tier_op": "COPY"}
```

### fab_die_attach
```json
{"type": "unit_operations:process_station", "station": "die_attach", "ingredients": [{"item": "unit_operations:diced_die"}, {"item": "unit_operations:die_attach"}, {"item": "unit_operations:lead_frame"}], "result": "unit_operations:die_attached", "tier_op": "COPY"}
```

### fab_ebeam_10um
```json
{"type": "unit_operations:process_station", "station": "ebeam", "ingredients": [{"item": "unit_operations:mask_blank"}], "result": "unit_operations:written_mask", "chip_tier": 0, "tier_op": "CHIP_TIER"}
```

### fab_ebeam_1um
```json
{"type": "unit_operations:process_station", "station": "ebeam", "ingredients": [{"item": "unit_operations:mask_blank"}], "result": "unit_operations:written_mask", "chip_tier": 3, "tier_op": "CHIP_TIER"}
```

### fab_ebeam_3um
```json
{"type": "unit_operations:process_station", "station": "ebeam", "ingredients": [{"item": "unit_operations:mask_blank"}], "result": "unit_operations:written_mask", "chip_tier": 2, "tier_op": "CHIP_TIER"}
```

### fab_ebeam_6um
```json
{"type": "unit_operations:process_station", "station": "ebeam", "ingredients": [{"item": "unit_operations:mask_blank"}], "result": "unit_operations:written_mask", "chip_tier": 1, "tier_op": "CHIP_TIER"}
```

### fab_etch_10um
```json
{"type": "unit_operations:process_station", "station": "etch", "ingredients": [{"item": "unit_operations:developed_wafer_10um"}], "fluid": "unit_operations:chlorine", "result": "unit_operations:etched_wafer_10um", "tier_op": "COPY", "layer_op": "COPY"}
```

### fab_etch_1um
```json
{"type": "unit_operations:process_station", "station": "etch", "ingredients": [{"item": "unit_operations:developed_wafer_1um"}], "fluid": "unit_operations:chlorine", "result": "unit_operations:etched_wafer_1um", "tier_op": "COPY", "layer_op": "COPY"}
```

### fab_etch_3um
```json
{"type": "unit_operations:process_station", "station": "etch", "ingredients": [{"item": "unit_operations:developed_wafer_3um"}], "fluid": "unit_operations:chlorine", "result": "unit_operations:etched_wafer_3um", "tier_op": "COPY", "layer_op": "COPY"}
```

### fab_etch_6um
```json
{"type": "unit_operations:process_station", "station": "etch", "ingredients": [{"item": "unit_operations:developed_wafer_6um"}], "fluid": "unit_operations:chlorine", "result": "unit_operations:etched_wafer_6um", "tier_op": "COPY", "layer_op": "COPY"}
```

### fab_fused_silica
```json
{"type": "unit_operations:process_station", "station": "furnace", "ingredients": [{"item": "minecraft:quartz_block"}], "result": "unit_operations:fused_silica"}
```

### fab_mask_develop
```json
{"type": "unit_operations:process_station", "station": "develop", "ingredients": [{"item": "unit_operations:written_mask"}], "fluid": "unit_operations:sodium_hydroxide_solution", "result": "unit_operations:developed_mask", "tier_op": "COPY"}
```

### fab_mask_etch
```json
{"type": "unit_operations:process_station", "station": "etch", "ingredients": [{"item": "unit_operations:developed_mask"}], "fluid": "unit_operations:chlorine", "result": "unit_operations:etched_mask", "tier_op": "COPY"}
```

### fab_mask_inspect_10um
```json
{"type": "unit_operations:process_station", "station": "inspect", "ingredients": [{"item": "unit_operations:stripped_mask"}], "result": "unit_operations:inspected_mask", "chance": 0.98, "fail_result": "unit_operations:defective_mask", "tier": 0, "tier_op": "COPY"}
```

### fab_mask_inspect_1um
```json
{"type": "unit_operations:process_station", "station": "inspect", "ingredients": [{"item": "unit_operations:stripped_mask"}], "result": "unit_operations:inspected_mask", "chance": 0.92, "fail_result": "unit_operations:defective_mask", "tier": 3, "tier_op": "COPY"}
```

### fab_mask_inspect_3um
```json
{"type": "unit_operations:process_station", "station": "inspect", "ingredients": [{"item": "unit_operations:stripped_mask"}], "result": "unit_operations:inspected_mask", "chance": 0.94, "fail_result": "unit_operations:defective_mask", "tier": 2, "tier_op": "COPY"}
```

### fab_mask_inspect_6um
```json
{"type": "unit_operations:process_station", "station": "inspect", "ingredients": [{"item": "unit_operations:stripped_mask"}], "result": "unit_operations:inspected_mask", "chance": 0.96, "fail_result": "unit_operations:defective_mask", "tier": 1, "tier_op": "COPY"}
```

### fab_mask_pellicle_10um
```json
{"type": "unit_operations:process_station", "station": "pellicle", "ingredients": [{"item": "unit_operations:inspected_mask"}, {"item": "unit_operations:pellicle"}], "result": "unit_operations:reticle_10um", "tier": 0, "tier_op": "NONE"}
```

### fab_mask_pellicle_1um
```json
{"type": "unit_operations:process_station", "station": "pellicle", "ingredients": [{"item": "unit_operations:inspected_mask"}, {"item": "unit_operations:pellicle"}], "result": "unit_operations:reticle_1um", "tier": 3, "tier_op": "NONE"}
```

### fab_mask_pellicle_3um
```json
{"type": "unit_operations:process_station", "station": "pellicle", "ingredients": [{"item": "unit_operations:inspected_mask"}, {"item": "unit_operations:pellicle"}], "result": "unit_operations:reticle_3um", "tier": 2, "tier_op": "NONE"}
```

### fab_mask_pellicle_6um
```json
{"type": "unit_operations:process_station", "station": "pellicle", "ingredients": [{"item": "unit_operations:inspected_mask"}, {"item": "unit_operations:pellicle"}], "result": "unit_operations:reticle_6um", "tier": 1, "tier_op": "NONE"}
```

### fab_mask_strip
```json
{"type": "unit_operations:process_station", "station": "strip", "ingredients": [{"item": "unit_operations:etched_mask"}], "fluid": "unit_operations:oxygen", "result": "unit_operations:stripped_mask", "tier_op": "COPY"}
```

### fab_mill_quartz_dust
```json
{"type": "create:milling", "ingredients": [{"item": "minecraft:quartz"}], "processing_time": 200, "results": [{"id": "unit_operations:quartz_dust"}]}
```

### fab_mold
```json
{"type": "unit_operations:process_station", "station": "mold", "ingredients": [{"item": "unit_operations:bonded_die"}, {"item": "unit_operations:molding_compound"}], "result": "unit_operations:molded_chip", "tier_op": "COPY"}
```

### fab_oxidize_wafer
```json
{"type": "unit_operations:process_station", "station": "furnace", "ingredients": [{"item": "unit_operations:clean_wafer"}], "fluid": "unit_operations:oxygen", "result": "unit_operations:oxidized_wafer"}
```

### fab_passivate_10um
```json
{"type": "unit_operations:process_station", "station": "furnace", "ingredients": [{"item": "unit_operations:patterned_wafer_10um"}], "fluid": "unit_operations:oxygen", "result": "unit_operations:passivated_wafer", "layer": 1, "tier_op": "COPY", "layer_op": "NONE"}
```

### fab_passivate_1um
```json
{"type": "unit_operations:process_station", "station": "furnace", "ingredients": [{"item": "unit_operations:patterned_wafer_1um"}], "fluid": "unit_operations:oxygen", "result": "unit_operations:passivated_wafer", "layer": 4, "tier_op": "COPY", "layer_op": "NONE"}
```

### fab_passivate_3um
```json
{"type": "unit_operations:process_station", "station": "furnace", "ingredients": [{"item": "unit_operations:patterned_wafer_3um"}], "fluid": "unit_operations:oxygen", "result": "unit_operations:passivated_wafer", "layer": 3, "tier_op": "COPY", "layer_op": "NONE"}
```

### fab_passivate_6um
```json
{"type": "unit_operations:process_station", "station": "furnace", "ingredients": [{"item": "unit_operations:patterned_wafer_6um"}], "fluid": "unit_operations:oxygen", "result": "unit_operations:passivated_wafer", "layer": 2, "tier_op": "COPY", "layer_op": "NONE"}
```

### fab_polish_substrate
```json
{"type": "unit_operations:process_station", "station": "polish", "ingredients": [{"item": "unit_operations:fused_silica"}, {"item": "unit_operations:quartz_dust"}], "fluid": "minecraft:water", "result": "unit_operations:fused_silica_substrate"}
```

### fab_polish_wafer
```json
{"type": "unit_operations:process_station", "station": "polish", "ingredients": [{"item": "unit_operations:silicon_wafer"}, {"item": "unit_operations:quartz_dust"}], "fluid": "minecraft:water", "result": "unit_operations:polished_wafer"}
```

### fab_press_chromium_oxide_target
```json
{"type": "create:pressing", "ingredients": [{"item": "unit_operations:chromium_oxide"}], "results": [{"id": "unit_operations:chromium_oxide_target"}]}
```

### fab_press_chromium_target
```json
{"type": "create:pressing", "ingredients": [{"item": "unit_operations:chromium_ingot"}], "results": [{"id": "unit_operations:chromium_target"}]}
```

### fab_recycle_chip
```json
{"type": "create:milling", "ingredients": [{"item": "unit_operations:defective_chip"}], "processing_time": 200, "results": [{"id": "minecraft:gold_nugget"}]}
```

### fab_recycle_mask
```json
{"type": "create:milling", "ingredients": [{"item": "unit_operations:defective_mask"}], "processing_time": 200, "results": [{"id": "unit_operations:quartz_dust", "count": 2}]}
```

### fab_recycle_wafer
```json
{"type": "create:milling", "ingredients": [{"item": "unit_operations:defective_wafer"}], "processing_time": 200, "results": [{"id": "unit_operations:quartz_dust", "count": 2}]}
```

### fab_saw_ingot
```json
{"type": "unit_operations:process_station", "station": "saw", "ingredients": [{"item": "unit_operations:monocrystal_silicon_ingot"}], "result": "unit_operations:silicon_wafer", "result_count": 8, "byproduct": "unit_operations:seed_crystal"}
```

### fab_spin_coat_1um_layer1
```json
{"type": "unit_operations:process_station", "station": "spin", "ingredients": [{"item": "unit_operations:patterned_wafer_1um"}, {"item": "unit_operations:photoresist"}], "result": "unit_operations:coated_wafer", "layer": 1, "tier_op": "COPY", "layer_op": "NEXT"}
```

### fab_spin_coat_1um_layer2
```json
{"type": "unit_operations:process_station", "station": "spin", "ingredients": [{"item": "unit_operations:patterned_wafer_1um"}, {"item": "unit_operations:photoresist"}], "result": "unit_operations:coated_wafer", "layer": 2, "tier_op": "COPY", "layer_op": "NEXT"}
```

### fab_spin_coat_1um_layer3
```json
{"type": "unit_operations:process_station", "station": "spin", "ingredients": [{"item": "unit_operations:patterned_wafer_1um"}, {"item": "unit_operations:photoresist"}], "result": "unit_operations:coated_wafer", "layer": 3, "tier_op": "COPY", "layer_op": "NEXT"}
```

### fab_spin_coat_3um_layer1
```json
{"type": "unit_operations:process_station", "station": "spin", "ingredients": [{"item": "unit_operations:patterned_wafer_3um"}, {"item": "unit_operations:photoresist"}], "result": "unit_operations:coated_wafer", "layer": 1, "tier_op": "COPY", "layer_op": "NEXT"}
```

### fab_spin_coat_3um_layer2
```json
{"type": "unit_operations:process_station", "station": "spin", "ingredients": [{"item": "unit_operations:patterned_wafer_3um"}, {"item": "unit_operations:photoresist"}], "result": "unit_operations:coated_wafer", "layer": 2, "tier_op": "COPY", "layer_op": "NEXT"}
```

### fab_spin_coat_6um_layer1
```json
{"type": "unit_operations:process_station", "station": "spin", "ingredients": [{"item": "unit_operations:patterned_wafer_6um"}, {"item": "unit_operations:photoresist"}], "result": "unit_operations:coated_wafer", "layer": 1, "tier_op": "COPY", "layer_op": "NEXT"}
```

### fab_spin_coat_first
```json
{"type": "unit_operations:process_station", "station": "spin", "ingredients": [{"item": "unit_operations:oxidized_wafer"}, {"item": "unit_operations:photoresist"}], "result": "unit_operations:coated_wafer", "tier_op": "NONE", "layer_op": "NEXT"}
```

### fab_spin_mask_blank
```json
{"type": "unit_operations:process_station", "station": "spin", "ingredients": [{"item": "unit_operations:ar_coated_substrate"}, {"item": "unit_operations:e_beam_resist"}], "result": "unit_operations:mask_blank"}
```

### fab_sputter_ar
```json
{"type": "unit_operations:process_station", "station": "sputter", "ingredients": [{"item": "unit_operations:chromed_substrate"}, {"item": "unit_operations:chromium_oxide_target"}], "result": "unit_operations:ar_coated_substrate"}
```

### fab_sputter_chromium
```json
{"type": "unit_operations:process_station", "station": "sputter", "ingredients": [{"item": "unit_operations:cleaned_substrate"}, {"item": "unit_operations:chromium_target"}], "result": "unit_operations:chromed_substrate"}
```

### fab_strip_10um
```json
{"type": "unit_operations:process_station", "station": "strip", "ingredients": [{"item": "unit_operations:etched_wafer_10um"}], "fluid": "unit_operations:oxygen", "result": "unit_operations:patterned_wafer_10um", "chance": 0.98, "fail_result": "unit_operations:defective_wafer", "tier_op": "COPY", "layer_op": "COPY"}
```

### fab_strip_1um
```json
{"type": "unit_operations:process_station", "station": "strip", "ingredients": [{"item": "unit_operations:etched_wafer_1um"}], "fluid": "unit_operations:oxygen", "result": "unit_operations:patterned_wafer_1um", "chance": 0.92, "fail_result": "unit_operations:defective_wafer", "tier_op": "COPY", "layer_op": "COPY"}
```

### fab_strip_3um
```json
{"type": "unit_operations:process_station", "station": "strip", "ingredients": [{"item": "unit_operations:etched_wafer_3um"}], "fluid": "unit_operations:oxygen", "result": "unit_operations:patterned_wafer_3um", "chance": 0.94, "fail_result": "unit_operations:defective_wafer", "tier_op": "COPY", "layer_op": "COPY"}
```

### fab_strip_6um
```json
{"type": "unit_operations:process_station", "station": "strip", "ingredients": [{"item": "unit_operations:etched_wafer_6um"}], "fluid": "unit_operations:oxygen", "result": "unit_operations:patterned_wafer_6um", "chance": 0.96, "fail_result": "unit_operations:defective_wafer", "tier_op": "COPY", "layer_op": "COPY"}
```

### fab_test_10um
```json
{"type": "unit_operations:process_station", "station": "test", "ingredients": [{"item": "unit_operations:molded_chip"}], "result": "unit_operations:chip_10um", "chance": 0.98, "fail_result": "unit_operations:defective_chip", "tier": 0}
```

### fab_test_1um
```json
{"type": "unit_operations:process_station", "station": "test", "ingredients": [{"item": "unit_operations:molded_chip"}], "result": "unit_operations:chip_1um", "chance": 0.85, "fail_result": "unit_operations:defective_chip", "tier": 3}
```

### fab_test_3um
```json
{"type": "unit_operations:process_station", "station": "test", "ingredients": [{"item": "unit_operations:molded_chip"}], "result": "unit_operations:chip_3um", "chance": 0.9, "fail_result": "unit_operations:defective_chip", "tier": 2}
```

### fab_test_6um
```json
{"type": "unit_operations:process_station", "station": "test", "ingredients": [{"item": "unit_operations:molded_chip"}], "result": "unit_operations:chip_6um", "chance": 0.95, "fail_result": "unit_operations:defective_chip", "tier": 1}
```

### fab_wire_bond
```json
{"type": "unit_operations:process_station", "station": "wire_bond", "ingredients": [{"item": "unit_operations:die_attached"}, {"item": "unit_operations:bond_wire"}], "result": "unit_operations:bonded_die", "tier_op": "COPY"}
```

### fab_zone_purify
```json
{"type": "unit_operations:process_station", "station": "zone", "ingredients": [{"item": "unit_operations:silicon_ingot"}], "result": "unit_operations:purified_silicon_ingot", "fail_result": "unit_operations:silicon_ingot"}
```

### gas_ar_clean_substrate
```json
{"type": "unit_operations:process_station", "station": "etch", "ingredients": [{"item": "unit_operations:fused_silica_substrate"}], "fluid": "unit_operations:argon", "result": "unit_operations:cleaned_substrate", "tier_op": "COPY", "layer_op": "COPY"}
```

### gas_strip_ozone_10um
```json
{"type": "unit_operations:process_station", "station": "strip", "ingredients": [{"item": "unit_operations:etched_wafer_10um"}], "fluid": "unit_operations:ozone", "result": "unit_operations:patterned_wafer_10um", "tier_op": "COPY", "layer_op": "COPY"}
```

### gas_strip_ozone_1um
```json
{"type": "unit_operations:process_station", "station": "strip", "ingredients": [{"item": "unit_operations:etched_wafer_1um"}], "fluid": "unit_operations:ozone", "result": "unit_operations:patterned_wafer_1um", "tier_op": "COPY", "layer_op": "COPY"}
```

### gas_strip_ozone_3um
```json
{"type": "unit_operations:process_station", "station": "strip", "ingredients": [{"item": "unit_operations:etched_wafer_3um"}], "fluid": "unit_operations:ozone", "result": "unit_operations:patterned_wafer_3um", "tier_op": "COPY", "layer_op": "COPY"}
```

### gas_strip_ozone_6um
```json
{"type": "unit_operations:process_station", "station": "strip", "ingredients": [{"item": "unit_operations:etched_wafer_6um"}], "fluid": "unit_operations:ozone", "result": "unit_operations:patterned_wafer_6um", "tier_op": "COPY", "layer_op": "COPY"}
```

### lithography_exposure_10um
```json
{"type": "unit_operations:lithography_exposure", "reticle": {"item": "unit_operations:reticle_10um"}, "wafer": {"item": "unit_operations:coated_wafer"}, "result": "unit_operations:exposed_wafer_10um"}
```

### lithography_exposure_1um
```json
{"type": "unit_operations:lithography_exposure", "reticle": {"item": "unit_operations:reticle_1um"}, "wafer": {"item": "unit_operations:coated_wafer"}, "result": "unit_operations:exposed_wafer_1um"}
```

### lithography_exposure_3um
```json
{"type": "unit_operations:lithography_exposure", "reticle": {"item": "unit_operations:reticle_3um"}, "wafer": {"item": "unit_operations:coated_wafer"}, "result": "unit_operations:exposed_wafer_3um"}
```

### lithography_exposure_6um
```json
{"type": "unit_operations:lithography_exposure", "reticle": {"item": "unit_operations:reticle_6um"}, "wafer": {"item": "unit_operations:coated_wafer"}, "result": "unit_operations:exposed_wafer_6um"}
```

### rock_polish_wafer_alumina
```json
{"type": "unit_operations:process_station", "station": "polish", "ingredients": [{"item": "unit_operations:silicon_wafer"}, {"item": "unit_operations:alumina"}], "fluid": "minecraft:water", "result": "unit_operations:polished_wafer"}
```

### rock_polish_wafer_ceria
```json
{"type": "unit_operations:process_station", "station": "polish", "ingredients": [{"item": "unit_operations:silicon_wafer"}, {"item": "unit_operations:cerium_oxide"}], "fluid": "minecraft:water", "result": "unit_operations:polished_wafer"}
```

### use_hf_clean
```json
{"type": "unit_operations:process_station", "station": "clean", "ingredients": [{"item": "unit_operations:silicon_wafer"}], "fluid": "unit_operations:hydrofluoric_acid", "result": "unit_operations:clean_wafer"}
```


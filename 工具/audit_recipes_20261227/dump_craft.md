### bedrock_gold_composite
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "unit_operations:bedrock_alloy_ingot"}, "B": {"item": "minecraft:gold_block"}, "C": {"item": "unit_operations:ndfeb_magnet"}, "D": {"item": "unit_operations:platinum_ingot"}, "E": {"item": "unit_operations:palladium_ingot"}, "F": {"item": "unit_operations:nickel_superalloy_ingot"}, "G": {"item": "unit_operations:rhodium_ingot"}, "H": {"item": "unit_operations:iridium_ingot"}}, "pattern": [" A B ", "G C H", "  D  ", "  E  ", "  F  "], "result": {"count": 1, "id": "unit_operations:bedrock_gold_composite"}, "show_notification": false}
```

### blank_punch_card
```json
{"type": "minecraft:crafting_shapeless", "ingredients": [{"item": "minecraft:paper"}, {"item": "minecraft:redstone"}, {"item": "minecraft:copper_ingot"}], "result": {"count": 4, "id": "unit_operations:blank_punch_card"}}
```

### craft_chemistry_pool_terminal
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "unit_operations:v4_tank"}, "C": {"item": "create:copper_sheet"}, "H": {"item": "unit_operations:v4_cabinet_brick"}, "M": {"item": "unit_operations:borosilicate_glass"}, "P": {"item": "unit_operations:control_pcb"}, "S": {"item": "unit_operations:v4_screen"}}, "pattern": ["SCS", "PHP", "MAM"], "result": {"count": 1, "id": "unit_operations:chemistry_pool_terminal"}, "show_notification": false}
```

### craft_copper_anode
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "minecraft:copper_ingot"}, {"item": "minecraft:copper_ingot"}, {"item": "minecraft:copper_ingot"}, {"item": "minecraft:copper_ingot"}, {"item": "unit_operations:lead_ingot"}], "results": [{"id": "unit_operations:copper_anode", "count": 1}]}
```

### craft_copper_cathode
```json
{"type": "create:pressing", "ingredients": [{"item": "minecraft:copper_ingot"}], "results": [{"id": "unit_operations:copper_cathode"}]}
```

### craft_electrolysis_pool_terminal
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "unit_operations:v4_tank"}, "C": {"item": "create:copper_sheet"}, "H": {"item": "unit_operations:v4_cabinet_brick"}, "M": {"item": "unit_operations:graphite_electrode"}, "P": {"item": "unit_operations:control_pcb"}, "S": {"item": "unit_operations:v4_screen"}}, "pattern": ["SCS", "PHP", "MAM"], "result": {"count": 1, "id": "unit_operations:electrolysis_pool_terminal"}, "show_notification": false}
```

### craft_filter_press_head
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "C": {"item": "create:copper_sheet"}, "I": {"item": "create:iron_sheet"}, "P": {"item": "create:mechanical_pump"}}, "pattern": ["IAI", "CPC", "IAI"], "result": {"count": 1, "id": "unit_operations:filter_press_head"}, "show_notification": false}
```

### craft_gas_bottle
```json
{"type": "minecraft:crafting_shaped", "pattern": ["S", "G", "C"], "key": {"S": {"item": "create:iron_sheet"}, "G": {"item": "minecraft:glass"}, "C": {"item": "minecraft:copper_ingot"}}, "result": {"id": "unit_operations:gas_bottle", "count": 2}}
```

### craft_gas_bottle_block
```json
{"type": "minecraft:crafting_shaped", "pattern": ["S", "C", "S"], "key": {"S": {"item": "create:iron_sheet"}, "C": {"item": "minecraft:copper_ingot"}}, "result": {"id": "unit_operations:gas_bottle_block", "count": 2}}
```

### craft_gas_chamber
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"C": {"item": "create:copper_sheet"}, "G": {"item": "minecraft:glass"}, "P": {"item": "unit_operations:gas_pipe"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SSS", "CGC", "SPS"], "result": {"count": 1, "id": "unit_operations:gas_chamber"}, "show_notification": false}
```

### craft_gas_drain
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"C": {"item": "create:copper_sheet"}, "P": {"item": "create:fluid_pipe"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SSS", "CPC", "SSS"], "result": {"count": 2, "id": "unit_operations:gas_drain"}, "show_notification": false}
```

### craft_gas_pipe
```json
{"type": "minecraft:crafting_shaped", "pattern": ["ICI"], "key": {"I": {"item": "create:iron_sheet"}, "C": {"item": "create:copper_sheet"}}, "result": {"id": "unit_operations:gas_pipe", "count": 8}}
```

### craft_gas_port
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"C": {"item": "create:copper_sheet"}, "P": {"item": "create:fluid_pipe"}, "S": {"item": "create:iron_sheet"}}, "pattern": [" S ", "CPC", " S "], "result": {"count": 2, "id": "unit_operations:gas_port"}, "show_notification": false}
```

### craft_gas_pump
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"C": {"item": "create:copper_sheet"}, "K": {"item": "create:shaft"}, "P": {"item": "create:mechanical_pump"}, "S": {"item": "create:iron_sheet"}}, "pattern": [" S ", "CPC", " K "], "result": {"count": 1, "id": "unit_operations:gas_pump"}, "show_notification": false}
```

### craft_gas_separator
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"C": {"item": "create:brass_sheet"}, "G": {"item": "unit_operations:borosilicate_glass"}, "K": {"item": "create:cogwheel"}, "R": {"item": "createaddition:copper_rod"}}, "pattern": ["CGC", "GKG", "CRC"], "result": {"count": 1, "id": "unit_operations:gas_separator"}, "show_notification": false}
```

### craft_gas_smart_pipe
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"B": {"item": "create:brass_sheet"}, "C": {"item": "create:copper_sheet"}, "M": {"item": "create:precision_mechanism"}, "P": {"item": "unit_operations:gas_pipe"}}, "pattern": [" B ", "CMC", " P "], "result": {"count": 1, "id": "unit_operations:gas_smart_pipe"}, "show_notification": false}
```

### craft_gas_tank
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"C": {"item": "create:copper_sheet"}, "G": {"item": "minecraft:glass"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SSS", "CGC", "SSS"], "result": {"count": 2, "id": "unit_operations:gas_tank"}, "show_notification": false}
```

### craft_gas_valve
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"C": {"item": "create:copper_sheet"}, "G": {"item": "unit_operations:gas_pipe"}, "R": {"item": "minecraft:redstone"}}, "pattern": [" G ", "CRC", " G "], "result": {"count": 1, "id": "unit_operations:gas_valve"}, "show_notification": false}
```

### craft_item_input_port
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"C": {"item": "create:copper_sheet"}, "F": {"item": "create:andesite_funnel"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SSS", "CFC", "SSS"], "result": {"count": 2, "id": "unit_operations:item_input_port"}, "show_notification": false}
```

### craft_item_output_port
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"C": {"item": "create:copper_sheet"}, "Q": {"item": "create:brass_funnel"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SSS", "CQC", "SSS"], "result": {"count": 2, "id": "unit_operations:item_output_port"}, "show_notification": false}
```

### craft_litho_casing
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"S": {"item": "create:iron_sheet"}, "A": {"item": "create:andesite_alloy"}}, "pattern": ["SSS", "SAS", "SSS"], "result": {"count": 4, "id": "unit_operations:casing"}, "show_notification": false}
```

### craft_litho_control_panel
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"S": {"item": "unit_operations:v4_screen"}, "C": {"item": "create:copper_sheet"}, "P": {"item": "unit_operations:control_pcb"}, "H": {"item": "unit_operations:v4_cabinet"}, "M": {"item": "create:precision_mechanism"}, "A": {"item": "create:polished_rose_quartz"}}, "pattern": ["SCS", "PHP", "MAM"], "result": {"count": 1, "id": "unit_operations:control_panel"}, "show_notification": false}
```

### craft_litho_fe_port
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"C": {"item": "create:copper_sheet"}, "R": {"item": "minecraft:redstone"}, "S": {"item": "create:iron_sheet"}}, "pattern": [" C ", "CRC", " S "], "result": {"count": 2, "id": "unit_operations:fe_port"}, "show_notification": false}
```

### craft_litho_frame_beam
```json
{"type": "minecraft:crafting_shaped", "pattern": ["SAS"], "key": {"S": {"item": "create:iron_sheet"}, "A": {"item": "create:andesite_alloy"}}, "result": {"id": "unit_operations:frame_beam", "count": 4}}
```

### craft_litho_frame_post
```json
{"type": "minecraft:crafting_shaped", "pattern": ["S", "A"], "key": {"S": {"item": "create:iron_sheet"}, "A": {"item": "create:andesite_alloy"}}, "result": {"id": "unit_operations:frame_post", "count": 4}}
```

### craft_litho_lens_barrel
```json
{"type": "minecraft:crafting_shaped", "pattern": ["GGG", "CEC"], "key": {"G": {"item": "minecraft:glass"}, "C": {"item": "create:copper_sheet"}, "E": {"item": "create:electron_tube"}}, "result": {"id": "unit_operations:lens_barrel", "count": 1}}
```

### craft_litho_plinth
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "unit_operations:cast_stone"}, {"item": "unit_operations:cast_stone"}, {"item": "create:andesite_alloy"}], "results": [{"id": "unit_operations:plinth", "count": 4}]}
```

### craft_litho_reticle_stage
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"S": {"item": "create:iron_sheet"}, "E": {"item": "create:electron_tube"}, "C": {"item": "create:copper_sheet"}}, "pattern": ["SES", " C "], "result": {"count": 2, "id": "unit_operations:reticle_stage"}, "show_notification": false}
```

### craft_litho_source_chamber
```json
{"type": "minecraft:crafting_shaped", "pattern": ["GCG", "CER"], "key": {"G": {"item": "minecraft:glass"}, "C": {"item": "create:copper_sheet"}, "E": {"item": "create:electron_tube"}, "R": {"item": "minecraft:redstone"}}, "result": {"id": "unit_operations:source_chamber", "count": 1}}
```

### craft_litho_vent_panel
```json
{"type": "minecraft:crafting_shaped", "pattern": ["SA"], "key": {"S": {"item": "create:iron_sheet"}, "A": {"item": "create:andesite_alloy"}}, "result": {"id": "unit_operations:vent_panel", "count": 4}}
```

### craft_litho_viewport
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"S": {"item": "create:iron_sheet"}, "G": {"item": "minecraft:glass"}}, "pattern": ["SS", "GG"], "result": {"count": 2, "id": "unit_operations:viewport"}, "show_notification": false}
```

### craft_litho_wafer_stage
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"S": {"item": "create:iron_sheet"}, "K": {"item": "create:shaft"}, "C": {"item": "create:copper_sheet"}}, "pattern": ["SKS", " C "], "result": {"count": 2, "id": "unit_operations:wafer_stage"}, "show_notification": false}
```

### craft_machine_console_ammonia_synthesis_tower
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "unit_operations:high_purity_iron_ingot"}, "C": {"item": "create:copper_sheet"}, "H": {"item": "unit_operations:v4_cabinet"}, "M": {"item": "unit_operations:nickel_superalloy_ingot"}, "P": {"item": "unit_operations:control_pcb"}, "S": {"item": "unit_operations:v4_screen"}}, "pattern": ["SCS", "PHP", "MAM"], "result": {"count": 1, "id": "unit_operations:machine_console_ammonia_synthesis_tower"}, "show_notification": false}
```

### craft_machine_console_arc_furnace
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "unit_operations:v4_crucible"}, "C": {"item": "create:copper_sheet"}, "H": {"item": "unit_operations:v4_cabinet_brick"}, "M": {"item": "unit_operations:graphite_electrode"}, "P": {"item": "unit_operations:control_pcb"}, "S": {"item": "unit_operations:v4_screen"}}, "pattern": ["SCS", "PHP", "MAM"], "result": {"count": 1, "id": "unit_operations:machine_console_arc_furnace"}, "show_notification": false}
```

### craft_machine_console_atmosphere_collector
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:iron_sheet"}, "C": {"item": "create:copper_sheet"}, "H": {"item": "unit_operations:v4_cabinet"}, "M": {"item": "create:propeller"}, "P": {"item": "unit_operations:control_pcb"}, "S": {"item": "unit_operations:v4_screen"}}, "pattern": ["SCS", "PHP", "MAM"], "result": {"count": 1, "id": "unit_operations:machine_console_atmosphere_collector"}, "show_notification": false}
```

### craft_machine_console_clean_station
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:precision_mechanism"}, "C": {"item": "create:copper_sheet"}, "H": {"item": "unit_operations:v4_cabinet"}, "M": {"item": "unit_operations:boric_acid"}, "P": {"item": "unit_operations:control_pcb"}, "S": {"item": "unit_operations:v4_screen"}}, "pattern": ["SCS", "PHP", "MAM"], "result": {"count": 1, "id": "unit_operations:machine_console_clean_station"}, "show_notification": false}
```

### craft_machine_console_cryo_air_tower
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "unit_operations:borosilicate_glass"}, "C": {"item": "create:copper_sheet"}, "H": {"item": "unit_operations:v4_cabinet"}, "M": {"item": "unit_operations:alumina"}, "P": {"item": "unit_operations:control_pcb"}, "S": {"item": "unit_operations:v4_screen"}}, "pattern": ["SCS", "PHP", "MAM"], "result": {"count": 1, "id": "unit_operations:machine_console_cryo_air_tower"}, "show_notification": false}
```

### craft_machine_console_crystal_puller
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "unit_operations:purified_silicon_ingot"}, "C": {"item": "create:copper_sheet"}, "H": {"item": "unit_operations:v4_cabinet"}, "M": {"item": "unit_operations:nickel_superalloy_ingot"}, "P": {"item": "unit_operations:control_pcb"}, "S": {"item": "unit_operations:v4_screen"}}, "pattern": ["SCS", "PHP", "MAM"], "result": {"count": 1, "id": "unit_operations:machine_console_crystal_puller"}, "show_notification": false}
```

### craft_machine_console_cvd_furnace
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "unit_operations:purified_silicon_ingot"}, "C": {"item": "create:copper_sheet"}, "H": {"item": "unit_operations:v4_cabinet"}, "M": {"item": "unit_operations:graphite_electrode"}, "P": {"item": "unit_operations:control_pcb"}, "S": {"item": "unit_operations:v4_screen"}}, "pattern": ["SCS", "PHP", "MAM"], "result": {"count": 1, "id": "unit_operations:machine_console_cvd_furnace"}, "show_notification": false}
```

### craft_machine_console_develop_station
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:precision_mechanism"}, "C": {"item": "create:copper_sheet"}, "H": {"item": "unit_operations:v4_cabinet"}, "M": {"item": "unit_operations:borosilicate_glass"}, "P": {"item": "unit_operations:control_pcb"}, "S": {"item": "unit_operations:v4_screen"}}, "pattern": ["SCS", "PHP", "MAM"], "result": {"count": 1, "id": "unit_operations:machine_console_develop_station"}, "show_notification": false}
```

### craft_machine_console_die_attacher
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "unit_operations:v4_hotplate"}, "C": {"item": "create:copper_sheet"}, "H": {"item": "unit_operations:v4_cabinet"}, "M": {"item": "create:precision_mechanism"}, "P": {"item": "unit_operations:control_pcb"}, "S": {"item": "unit_operations:v4_screen"}}, "pattern": ["SCS", "PHP", "MAM"], "result": {"count": 1, "id": "unit_operations:machine_console_die_attacher"}, "show_notification": false}
```

### craft_machine_console_etch_station
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "unit_operations:silicon_wafer"}, "C": {"item": "create:copper_sheet"}, "H": {"item": "unit_operations:v4_cabinet"}, "M": {"item": "unit_operations:high_purity_copper_ingot"}, "P": {"item": "unit_operations:control_pcb"}, "S": {"item": "unit_operations:v4_screen"}}, "pattern": ["SCS", "PHP", "MAM"], "result": {"count": 1, "id": "unit_operations:machine_console_etch_station"}, "show_notification": false}
```

### craft_machine_console_furnace_station
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "unit_operations:clean_wafer"}, "C": {"item": "create:copper_sheet"}, "H": {"item": "unit_operations:v4_cabinet"}, "M": {"item": "unit_operations:nickel_superalloy_ingot"}, "P": {"item": "unit_operations:control_pcb"}, "S": {"item": "unit_operations:v4_screen"}}, "pattern": ["SCS", "PHP", "MAM"], "result": {"count": 1, "id": "unit_operations:machine_console_furnace_station"}, "show_notification": false}
```

### craft_machine_console_gas_mixer
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "unit_operations:gas_port"}, "C": {"item": "create:copper_sheet"}, "H": {"item": "unit_operations:v4_cabinet"}, "M": {"item": "unit_operations:gas_bottle"}, "P": {"item": "unit_operations:control_pcb"}, "S": {"item": "unit_operations:v4_screen"}}, "pattern": ["SCS", "PHP", "MAM"], "result": {"count": 1, "id": "unit_operations:machine_console_gas_mixer"}, "show_notification": false}
```

### craft_machine_console_inspect_station
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:precision_mechanism"}, "C": {"item": "create:copper_sheet"}, "H": {"item": "unit_operations:v4_cabinet"}, "M": {"item": "create:polished_rose_quartz"}, "P": {"item": "unit_operations:control_pcb"}, "S": {"item": "unit_operations:v4_screen"}}, "pattern": ["SCS", "PHP", "MAM"], "result": {"count": 1, "id": "unit_operations:machine_console_inspect_station"}, "show_notification": false}
```

### craft_machine_console_magnetic_press
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "unit_operations:ndfeb_alloy"}, "C": {"item": "create:copper_sheet"}, "H": {"item": "unit_operations:v4_cabinet_steel"}, "M": {"item": "unit_operations:neodymium_metal"}, "P": {"item": "unit_operations:control_pcb"}, "S": {"item": "unit_operations:v4_screen"}}, "pattern": ["SCS", "PHP", "MAM"], "result": {"count": 1, "id": "unit_operations:machine_console_magnetic_press"}, "show_notification": false}
```

### craft_machine_console_mask_writer
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "unit_operations:reticle_10um"}, "C": {"item": "create:copper_sheet"}, "H": {"item": "unit_operations:v4_cabinet"}, "M": {"item": "unit_operations:tungsten_ingot"}, "P": {"item": "unit_operations:control_pcb"}, "S": {"item": "unit_operations:v4_screen"}}, "pattern": ["SCS", "PHP", "MAM"], "result": {"count": 1, "id": "unit_operations:machine_console_mask_writer"}, "show_notification": false}
```

### craft_machine_console_ozone_generator
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "unit_operations:v4_tank"}, "C": {"item": "create:copper_sheet"}, "H": {"item": "unit_operations:v4_cabinet"}, "M": {"item": "unit_operations:borosilicate_glass"}, "P": {"item": "unit_operations:control_pcb"}, "S": {"item": "unit_operations:v4_screen"}}, "pattern": ["SCS", "PHP", "MAM"], "result": {"count": 1, "id": "unit_operations:machine_console_ozone_generator"}, "show_notification": false}
```

### craft_machine_console_package_station
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "unit_operations:v4_press_head"}, "C": {"item": "create:copper_sheet"}, "H": {"item": "unit_operations:v4_cabinet"}, "M": {"item": "unit_operations:molding_compound"}, "P": {"item": "unit_operations:control_pcb"}, "S": {"item": "unit_operations:v4_screen"}}, "pattern": ["SCS", "PHP", "MAM"], "result": {"count": 1, "id": "unit_operations:machine_console_package_station"}, "show_notification": false}
```

### craft_machine_console_pellicle_station
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:precision_mechanism"}, "C": {"item": "create:copper_sheet"}, "H": {"item": "unit_operations:v4_cabinet"}, "M": {"item": "unit_operations:pellicle"}, "P": {"item": "unit_operations:control_pcb"}, "S": {"item": "unit_operations:v4_screen"}}, "pattern": ["SCS", "PHP", "MAM"], "result": {"count": 1, "id": "unit_operations:machine_console_pellicle_station"}, "show_notification": false}
```

### craft_machine_console_polisher
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:precision_mechanism"}, "C": {"item": "create:copper_sheet"}, "H": {"item": "unit_operations:v4_cabinet"}, "M": {"item": "unit_operations:alumina"}, "P": {"item": "unit_operations:control_pcb"}, "S": {"item": "unit_operations:v4_screen"}}, "pattern": ["SCS", "PHP", "MAM"], "result": {"count": 1, "id": "unit_operations:machine_console_polisher"}, "show_notification": false}
```

### craft_machine_console_sorting_table
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "unit_operations:solder_ingot"}, "C": {"item": "create:copper_sheet"}, "H": {"item": "unit_operations:v4_cabinet"}, "M": {"item": "unit_operations:high_purity_copper_ingot"}, "P": {"item": "unit_operations:control_pcb"}, "S": {"item": "unit_operations:v4_screen"}}, "pattern": ["SCS", "PHP", "MAM"], "result": {"count": 1, "id": "unit_operations:machine_console_sorting_table"}, "show_notification": false}
```

### craft_machine_console_spin_coater
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "unit_operations:v4_platter"}, "C": {"item": "create:copper_sheet"}, "H": {"item": "unit_operations:v4_cabinet"}, "M": {"item": "create:precision_mechanism"}, "P": {"item": "unit_operations:control_pcb"}, "S": {"item": "unit_operations:v4_screen"}}, "pattern": ["SCS", "PHP", "MAM"], "result": {"count": 1, "id": "unit_operations:machine_console_spin_coater"}, "show_notification": false}
```

### craft_machine_console_sputter_station
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "unit_operations:cleaned_substrate"}, "C": {"item": "create:copper_sheet"}, "H": {"item": "unit_operations:v4_cabinet"}, "M": {"item": "unit_operations:titanium_ingot"}, "P": {"item": "unit_operations:control_pcb"}, "S": {"item": "unit_operations:v4_screen"}}, "pattern": ["SCS", "PHP", "MAM"], "result": {"count": 1, "id": "unit_operations:machine_console_sputter_station"}, "show_notification": false}
```

### craft_machine_console_steam_reformer
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "unit_operations:v4_crucible"}, "C": {"item": "create:copper_sheet"}, "H": {"item": "unit_operations:v4_cabinet"}, "M": {"item": "unit_operations:graphite_electrode"}, "P": {"item": "unit_operations:control_pcb"}, "S": {"item": "unit_operations:v4_screen"}}, "pattern": ["SCS", "PHP", "MAM"], "result": {"count": 1, "id": "unit_operations:machine_console_steam_reformer"}, "show_notification": false}
```

### craft_machine_console_strip_station
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "unit_operations:polished_wafer"}, "C": {"item": "create:copper_sheet"}, "H": {"item": "unit_operations:v4_cabinet"}, "M": {"item": "unit_operations:high_purity_copper_ingot"}, "P": {"item": "unit_operations:control_pcb"}, "S": {"item": "unit_operations:v4_screen"}}, "pattern": ["SCS", "PHP", "MAM"], "result": {"count": 1, "id": "unit_operations:machine_console_strip_station"}, "show_notification": false}
```

### craft_machine_console_tester
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:precision_mechanism"}, "C": {"item": "create:copper_sheet"}, "H": {"item": "unit_operations:v4_cabinet"}, "M": {"item": "createaddition:gold_wire"}, "P": {"item": "unit_operations:control_pcb"}, "S": {"item": "unit_operations:v4_screen"}}, "pattern": ["SCS", "PHP", "MAM"], "result": {"count": 1, "id": "unit_operations:machine_console_tester"}, "show_notification": false}
```

### craft_machine_console_wafer_saw
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:precision_mechanism"}, "C": {"item": "create:copper_sheet"}, "H": {"item": "unit_operations:v4_cabinet"}, "M": {"item": "unit_operations:high_purity_iron_ingot"}, "P": {"item": "unit_operations:control_pcb"}, "S": {"item": "unit_operations:v4_screen"}}, "pattern": ["SCS", "PHP", "MAM"], "result": {"count": 1, "id": "unit_operations:machine_console_wafer_saw"}, "show_notification": false}
```

### craft_machine_console_wire_bonder
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "unit_operations:v4_hotplate"}, "C": {"item": "create:copper_sheet"}, "H": {"item": "unit_operations:v4_cabinet"}, "M": {"item": "unit_operations:bond_wire"}, "P": {"item": "unit_operations:control_pcb"}, "S": {"item": "unit_operations:v4_screen"}}, "pattern": ["SCS", "PHP", "MAM"], "result": {"count": 1, "id": "unit_operations:machine_console_wire_bonder"}, "show_notification": false}
```

### craft_machine_console_zone_refiner
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "unit_operations:v4_crucible"}, "C": {"item": "create:copper_sheet"}, "H": {"item": "unit_operations:v4_cabinet"}, "M": {"item": "unit_operations:high_purity_copper_ingot"}, "P": {"item": "unit_operations:control_pcb"}, "S": {"item": "unit_operations:v4_screen"}}, "pattern": ["SCS", "PHP", "MAM"], "result": {"count": 1, "id": "unit_operations:machine_console_zone_refiner"}, "show_notification": false}
```

### craft_machine_fe_port
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "C": {"item": "create:copper_sheet"}, "R": {"item": "minecraft:redstone"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["CCC", "ARA", "SSS"], "result": {"count": 2, "id": "unit_operations:machine_fe_port"}, "show_notification": false}
```

### craft_machine_fluid_port
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"C": {"item": "create:copper_sheet"}, "P": {"item": "create:fluid_pipe"}, "S": {"item": "create:iron_sheet"}}, "pattern": [" C ", "SPS", " C "], "result": {"count": 2, "id": "unit_operations:machine_fluid_port"}, "show_notification": false}
```

### craft_machine_gas_port
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"C": {"item": "create:copper_sheet"}, "G": {"item": "unit_operations:gas_port"}, "S": {"item": "create:iron_sheet"}}, "pattern": [" C ", "SGS", " C "], "result": {"count": 2, "id": "unit_operations:machine_gas_port"}, "show_notification": false}
```

### craft_machine_stress_port
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "C": {"item": "create:copper_sheet"}, "K": {"item": "create:shaft"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SCS", "AKA", "SCS"], "result": {"count": 2, "id": "unit_operations:machine_stress_port"}, "show_notification": false}
```

### craft_manual
```json
{"type": "minecraft:crafting_shapeless", "ingredients": [{"item": "minecraft:book"}, {"item": "create:iron_sheet"}], "result": {"id": "unit_operations:manual", "count": 1}}
```

### craft_minicomputer_card_reader
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"S": {"item": "create:iron_sheet"}, "R": {"item": "minecraft:redstone"}, "P": {"item": "unit_operations:control_pcb"}, "X": {"item": "unit_operations:chip_10um"}}, "pattern": ["SRS", "PXP", "SRS"], "result": {"count": 4, "id": "unit_operations:minicomputer_card_reader"}, "show_notification": false}
```

### craft_minicomputer_fan
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"S": {"item": "create:iron_sheet"}, "P": {"item": "create:propeller"}, "A": {"item": "create:andesite_alloy"}, "X": {"item": "unit_operations:chip_10um"}}, "pattern": ["SPS", "AXA", "SPS"], "result": {"count": 4, "id": "unit_operations:minicomputer_fan"}, "show_notification": false}
```

### craft_minicomputer_memory
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"S": {"item": "create:iron_sheet"}, "X": {"item": "unit_operations:chip_10um"}, "P": {"item": "unit_operations:control_pcb"}, "R": {"item": "minecraft:redstone"}, "C": {"item": "create:copper_sheet"}}, "pattern": ["SXS", "PRP", "SCS"], "result": {"count": 4, "id": "unit_operations:minicomputer_memory"}, "show_notification": false}
```

### craft_minicomputer_processor
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"S": {"item": "create:iron_sheet"}, "E": {"item": "create:electron_tube"}, "P": {"item": "unit_operations:control_pcb"}, "X": {"item": "unit_operations:chip_10um"}}, "pattern": ["SES", "PXP", "SES"], "result": {"count": 4, "id": "unit_operations:minicomputer_processor"}, "show_notification": false}
```

### craft_minicomputer_psu
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"S": {"item": "create:iron_sheet"}, "C": {"item": "create:copper_sheet"}, "W": {"item": "createaddition:copper_wire"}, "X": {"item": "unit_operations:chip_10um"}}, "pattern": ["SCS", "WXW", "SCS"], "result": {"count": 4, "id": "unit_operations:minicomputer_psu"}, "show_notification": false}
```

### craft_minicomputer_tape_drive
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"S": {"item": "create:iron_sheet"}, "B": {"item": "create:brass_sheet"}, "C": {"item": "create:copper_sheet"}, "X": {"item": "unit_operations:chip_10um"}}, "pattern": ["SBS", "CXC", "SBS"], "result": {"count": 4, "id": "unit_operations:minicomputer_tape_drive"}, "show_notification": false}
```

### craft_minicomputer_terminal
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"S": {"item": "unit_operations:v4_screen"}, "C": {"item": "create:copper_sheet"}, "P": {"item": "unit_operations:control_pcb"}, "H": {"item": "unit_operations:v4_cabinet_brick"}, "M": {"item": "create:electron_tube"}, "X": {"item": "unit_operations:chip_10um"}}, "pattern": ["SCS", "PHP", "MXM"], "result": {"count": 1, "id": "unit_operations:minicomputer_terminal"}, "show_notification": false}
```

### craft_port_extender
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "C": {"item": "create:copper_sheet"}, "S": {"item": "create:iron_sheet"}}, "pattern": [" S ", "ACA", " S "], "result": {"count": 2, "id": "unit_operations:port_extender"}, "show_notification": false}
```

### craft_transistor_card_reader
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"S": {"item": "create:iron_sheet"}, "R": {"item": "minecraft:redstone"}, "P": {"item": "unit_operations:control_pcb"}, "C": {"item": "create:copper_sheet"}}, "pattern": ["SRS", "PCP", "SRS"], "result": {"count": 4, "id": "unit_operations:transistor_card_reader"}, "show_notification": false}
```

### craft_transistor_computer_terminal
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"S": {"item": "unit_operations:v4_screen"}, "C": {"item": "create:copper_sheet"}, "P": {"item": "unit_operations:control_pcb"}, "H": {"item": "unit_operations:v4_cabinet_brick"}, "M": {"item": "create:electron_tube"}, "A": {"item": "create:precision_mechanism"}}, "pattern": ["SCS", "PHP", "MAM"], "result": {"count": 1, "id": "unit_operations:transistor_computer_terminal"}, "show_notification": false}
```

### craft_transistor_cooling_fan
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"S": {"item": "create:iron_sheet"}, "P": {"item": "create:propeller"}, "A": {"item": "create:andesite_alloy"}, "C": {"item": "create:copper_sheet"}}, "pattern": ["SPS", "ACA", "SPS"], "result": {"count": 4, "id": "unit_operations:transistor_cooling_fan"}, "show_notification": false}
```

### craft_transistor_cpu_cabinet
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"S": {"item": "create:iron_sheet"}, "E": {"item": "create:electron_tube"}, "P": {"item": "unit_operations:control_pcb"}, "C": {"item": "create:copper_sheet"}}, "pattern": ["SES", "PCP", "SES"], "result": {"count": 4, "id": "unit_operations:transistor_cpu_cabinet"}, "show_notification": false}
```

### craft_transistor_psu_cabinet
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"S": {"item": "create:iron_sheet"}, "C": {"item": "create:copper_sheet"}, "W": {"item": "createaddition:copper_wire"}}, "pattern": ["SCS", "CWC", "SCS"], "result": {"count": 4, "id": "unit_operations:transistor_psu_cabinet"}, "show_notification": false}
```

### craft_transistor_storage_cabinet
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"S": {"item": "create:iron_sheet"}, "C": {"item": "create:copper_sheet"}, "P": {"item": "unit_operations:control_pcb"}, "R": {"item": "minecraft:redstone"}}, "pattern": ["SCS", "PRP", "SCS"], "result": {"count": 4, "id": "unit_operations:transistor_storage_cabinet"}, "show_notification": false}
```

### craft_transistor_tape_drive
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"S": {"item": "create:iron_sheet"}, "B": {"item": "create:brass_sheet"}, "E": {"item": "create:electron_tube"}, "C": {"item": "create:copper_sheet"}}, "pattern": ["SBS", "ECE", "SBS"], "result": {"count": 4, "id": "unit_operations:transistor_tape_drive"}, "show_notification": false}
```

### craft_v4_beam
```json
{"type": "minecraft:crafting_shaped", "pattern": ["SAS"], "key": {"S": {"item": "create:iron_sheet"}, "A": {"item": "create:andesite_alloy"}}, "result": {"id": "unit_operations:v4_beam", "count": 4}}
```

### craft_v4_busbar
```json
{"type": "minecraft:crafting_shaped", "pattern": ["CWC"], "key": {"C": {"item": "create:copper_sheet"}, "W": {"item": "createaddition:copper_wire"}}, "result": {"id": "unit_operations:v4_busbar", "count": 4}}
```

### craft_v4_cabinet
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "create:copper_sheet"}, {"item": "unit_operations:borosilicate_glass"}, {"item": "unit_operations:boric_acid"}, {"item": "unit_operations:gypsum"}], "results": [{"id": "unit_operations:v4_cabinet", "count": 4}]}
```

### craft_v4_cabinet_brick
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:acid_resistant_brick"}, {"item": "unit_operations:acid_resistant_brick"}, {"item": "unit_operations:acid_resistant_brick"}, {"item": "unit_operations:cast_stone"}, {"item": "create:iron_sheet"}, {"item": "minecraft:glass"}], "results": [{"id": "unit_operations:v4_cabinet_brick", "count": 4}]}
```

### craft_v4_cabinet_steel
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "unit_operations:high_purity_zinc_ingot"}, {"item": "minecraft:glass"}], "results": [{"id": "unit_operations:v4_cabinet_steel", "count": 4}]}
```

### craft_v4_conveyor
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"B": {"item": "create:belt_connector"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SBS"], "result": {"count": 2, "id": "unit_operations:v4_conveyor"}, "show_notification": false}
```

### craft_v4_crucible
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "minecraft:brick"}, {"item": "minecraft:brick"}, {"item": "minecraft:brick"}, {"item": "minecraft:brick"}, {"item": "minecraft:cauldron"}, {"item": "unit_operations:graphite_electrode"}, {"item": "unit_operations:refractory_clay"}, {"item": "unit_operations:refractory_clay"}], "results": [{"id": "unit_operations:v4_crucible", "count": 2}]}
```

### craft_v4_electrode
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"G": {"item": "unit_operations:graphite_electrode"}, "I": {"item": "create:iron_sheet"}}, "pattern": ["G", "I", "G"], "result": {"count": 2, "id": "unit_operations:v4_electrode"}, "show_notification": false}
```

### craft_v4_grille
```json
{"type": "minecraft:crafting_shaped", "pattern": ["IAI"], "key": {"I": {"item": "create:iron_sheet"}, "A": {"item": "create:andesite_alloy"}}, "result": {"id": "unit_operations:v4_grille", "count": 4}}
```

### craft_v4_head_blade
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"C": {"item": "unit_operations:cobalt_ingot"}, "D": {"item": "minecraft:diamond"}, "S": {"item": "create:iron_sheet"}}, "pattern": [" D ", "DSD", " C "], "result": {"count": 1, "id": "unit_operations:v4_head_blade"}, "show_notification": false}
```

### craft_v4_head_bond
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "G": {"item": "minecraft:gold_ingot"}, "S": {"item": "create:iron_sheet"}, "W": {"item": "createaddition:copper_wire"}}, "pattern": ["SAS", "GWG"], "result": {"count": 2, "id": "unit_operations:v4_head_bond"}, "show_notification": false}
```

### craft_v4_head_carrier
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "C": {"item": "create:copper_sheet"}, "R": {"item": "createaddition:copper_rod"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SAS", "CRC"], "result": {"count": 1, "id": "unit_operations:v4_head_carrier"}, "show_notification": false}
```

### craft_v4_head_ebeam
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"C": {"item": "create:copper_sheet"}, "E": {"item": "create:electron_tube"}, "M": {"item": "unit_operations:molybdenum_ingot"}, "T": {"item": "unit_operations:tungsten_ingot"}, "W": {"item": "createaddition:copper_wire"}}, "pattern": ["T W T", "W M W", "C E C"], "result": {"count": 1, "id": "unit_operations:v4_head_ebeam"}, "show_notification": false}
```

### craft_v4_head_probe
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"G": {"item": "minecraft:glass"}, "I": {"item": "create:iron_sheet"}, "P": {"item": "unit_operations:control_pcb"}, "S": {"item": "unit_operations:silver_ingot"}, "W": {"item": "createaddition:gold_wire"}}, "pattern": [" W ", "SGP", " I "], "result": {"count": 1, "id": "unit_operations:v4_head_probe"}, "show_notification": false}
```

### craft_v4_head_scan
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"C": {"item": "create:copper_sheet"}, "E": {"item": "create:electron_tube"}, "G": {"item": "create:polished_rose_quartz"}, "R": {"item": "createaddition:copper_wire"}, "S": {"item": "unit_operations:solder_ingot"}}, "pattern": [" G ", "SER", " C "], "result": {"count": 1, "id": "unit_operations:v4_head_scan"}, "show_notification": false}
```

### craft_v4_head_scope
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "C": {"item": "create:copper_sheet"}, "E": {"item": "create:electron_tube"}, "G": {"item": "minecraft:glass"}}, "pattern": [" G ", "ECE", " A "], "result": {"count": 1, "id": "unit_operations:v4_head_scope"}, "show_notification": false}
```

### craft_v4_head_target
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"C": {"item": "create:copper_sheet"}, "S": {"item": "create:iron_sheet"}, "T": {"item": "unit_operations:chromium_target"}}, "pattern": ["SSS", "CTC", "SSS"], "result": {"count": 1, "id": "unit_operations:v4_head_target"}, "show_notification": false}
```

### craft_v4_hotplate
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "I": {"item": "create:iron_sheet"}, "S": {"item": "create:copper_sheet"}, "W": {"item": "createaddition:copper_wire"}}, "pattern": ["WSW", "IAI"], "result": {"count": 2, "id": "unit_operations:v4_hotplate"}, "show_notification": false}
```

### craft_v4_platter
```json
{"type": "minecraft:crafting_shaped", "pattern": ["ISI"], "key": {"I": {"item": "create:iron_sheet"}, "S": {"item": "create:shaft"}}, "result": {"id": "unit_operations:v4_platter", "count": 2}}
```

### craft_v4_plinth
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "unit_operations:borosilicate_glass"}, {"item": "unit_operations:boric_acid"}, {"item": "unit_operations:gypsum"}], "results": [{"id": "unit_operations:v4_plinth", "count": 4}]}
```

### craft_v4_plinth_brick
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:acid_resistant_brick"}, {"item": "unit_operations:acid_resistant_brick"}, {"item": "unit_operations:cast_stone"}, {"item": "unit_operations:cast_stone"}, {"item": "create:iron_sheet"}], "results": [{"id": "unit_operations:v4_plinth_brick", "count": 4}]}
```

### craft_v4_plinth_graphite
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:graphite_powder"}, {"item": "unit_operations:refractory_clay"}, {"item": "unit_operations:refractory_clay"}, {"item": "unit_operations:cast_stone"}, {"item": "unit_operations:cast_stone"}, {"item": "create:iron_sheet"}], "results": [{"id": "unit_operations:v4_plinth_graphite", "count": 4}]}
```

### craft_v4_plinth_olive
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "unit_operations:cast_stone"}, {"item": "unit_operations:cast_stone"}, {"item": "minecraft:green_dye"}], "results": [{"id": "unit_operations:v4_plinth_olive", "count": 4}]}
```

### craft_v4_plinth_steel
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "unit_operations:high_purity_zinc_ingot"}, {"item": "unit_operations:cast_stone"}], "results": [{"id": "unit_operations:v4_plinth_steel", "count": 4}]}
```

### craft_v4_post
```json
{"type": "minecraft:crafting_shaped", "pattern": ["S", "A"], "key": {"S": {"item": "create:iron_sheet"}, "A": {"item": "create:andesite_alloy"}}, "result": {"id": "unit_operations:v4_post", "count": 4}}
```

### craft_v4_press_head
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "create:andesite_alloy"}, {"item": "create:andesite_alloy"}, {"item": "create:copper_sheet"}], "results": [{"id": "unit_operations:v4_press_head", "count": 2}]}
```

### craft_v4_roof_brick
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:acid_resistant_brick"}, {"item": "unit_operations:acid_resistant_brick"}, {"item": "unit_operations:cast_stone"}, {"item": "create:iron_sheet"}], "results": [{"id": "unit_operations:v4_roof_brick", "count": 4}]}
```

### craft_v4_roof_graphite
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:graphite_powder"}, {"item": "unit_operations:refractory_clay"}, {"item": "unit_operations:cast_stone"}, {"item": "create:iron_sheet"}], "results": [{"id": "unit_operations:v4_roof_graphite", "count": 4}]}
```

### craft_v4_roof_olive
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "unit_operations:cast_stone"}, {"item": "unit_operations:basalt_fiber"}, {"item": "minecraft:green_dye"}], "results": [{"id": "unit_operations:v4_roof_olive", "count": 4}]}
```

### craft_v4_screen
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"C": {"item": "create:copper_sheet"}, "E": {"item": "create:electron_tube"}, "G": {"item": "minecraft:glass"}, "S": {"item": "unit_operations:solder_ingot"}}, "pattern": ["GCG", "ESE"], "result": {"count": 2, "id": "unit_operations:v4_screen"}, "show_notification": false}
```

### craft_v4_shell
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "unit_operations:cast_stone"}, {"item": "unit_operations:cast_stone"}, {"item": "unit_operations:manganese_ingot"}, {"item": "minecraft:green_dye"}, {"type": "neoforge:single", "amount": 500, "fluid": "unit_operations:phosphoric_acid"}], "results": [{"id": "unit_operations:v4_shell", "count": 4}]}
```

### craft_v4_shell_brick
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:acid_resistant_brick"}, {"item": "unit_operations:acid_resistant_brick"}, {"item": "unit_operations:acid_resistant_brick"}, {"item": "unit_operations:acid_resistant_brick"}, {"item": "unit_operations:cast_stone"}, {"item": "unit_operations:cast_stone"}, {"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}], "results": [{"id": "unit_operations:v4_shell_brick", "count": 4}]}
```

### craft_v4_shell_graphite
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:graphite_powder"}, {"item": "unit_operations:refractory_clay"}, {"item": "unit_operations:refractory_clay"}, {"item": "unit_operations:cast_stone"}, {"item": "unit_operations:cast_stone"}, {"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}], "results": [{"id": "unit_operations:v4_shell_graphite", "count": 4}]}
```

### craft_v4_stage
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:shaft"}, "C": {"item": "create:copper_sheet"}, "S": {"item": "create:iron_sheet"}, "W": {"item": "createaddition:copper_wire"}}, "pattern": ["CWC", "SAS"], "result": {"count": 2, "id": "unit_operations:v4_stage"}, "show_notification": false}
```

### craft_v4_tank
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"C": {"item": "create:copper_sheet"}, "G": {"item": "minecraft:glass"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["CGC", "SSS"], "result": {"count": 4, "id": "unit_operations:v4_tank"}, "show_notification": false}
```

### craft_v4_vent
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "P": {"item": "create:propeller"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SP", "AA"], "result": {"count": 4, "id": "unit_operations:v4_vent"}, "show_notification": false}
```

### craft_v4_win_amber
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"D": {"item": "minecraft:orange_dye"}, "G": {"item": "unit_operations:borosilicate_glass"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SSS", "GDG"], "result": {"count": 4, "id": "unit_operations:v4_win_amber"}, "show_notification": false}
```

### craft_v4_win_blue
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"G": {"item": "unit_operations:lead_glass"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SSS", "GGG"], "result": {"count": 4, "id": "unit_operations:v4_win_blue"}, "show_notification": false}
```

### craft_v4_win_quartz
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"G": {"item": "unit_operations:borosilicate_glass"}, "Q": {"item": "minecraft:quartz"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SSS", "QGQ"], "result": {"count": 4, "id": "unit_operations:v4_win_quartz"}, "show_notification": false}
```

### craft_v5k_busbar
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "C": {"item": "create:copper_sheet"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["CCC", " A ", "SSS"], "result": {"count": 2, "id": "unit_operations:v5k_busbar"}, "show_notification": false}
```

### craft_v5k_carriage
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["S S", "SSS", " A "], "result": {"count": 2, "id": "unit_operations:v5k_carriage"}, "show_notification": false}
```

### craft_v5k_chuck
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SAS", "SAS", "SSS"], "result": {"count": 2, "id": "unit_operations:v5k_chuck"}, "show_notification": false}
```

### craft_v5k_coil
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"S": {"item": "create:iron_sheet"}, "W": {"item": "createaddition:copper_wire"}}, "pattern": ["WWW", "SSS", "WWW"], "result": {"count": 2, "id": "unit_operations:v5k_coil"}, "show_notification": false}
```

### craft_v5k_column
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "create:andesite_alloy"}, {"item": "unit_operations:high_purity_zinc_ingot"}, {"item": "unit_operations:cast_stone"}], "results": [{"id": "unit_operations:v5k_column", "count": 4}]}
```

### craft_v5k_column_brick
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "create:andesite_alloy"}, {"item": "unit_operations:acid_resistant_brick"}, {"item": "unit_operations:acid_resistant_brick"}, {"item": "unit_operations:cast_stone"}], "results": [{"id": "unit_operations:v5k_column_brick", "count": 4}]}
```

### craft_v5k_column_cream
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "create:andesite_alloy"}, {"item": "unit_operations:borosilicate_glass"}, {"item": "unit_operations:boric_acid"}, {"item": "unit_operations:gypsum"}], "results": [{"id": "unit_operations:v5k_column_cream", "count": 4}]}
```

### craft_v5k_column_graphite
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "create:andesite_alloy"}, {"item": "unit_operations:graphite_powder"}, {"item": "unit_operations:refractory_clay"}, {"item": "unit_operations:cast_stone"}], "results": [{"id": "unit_operations:v5k_column_graphite", "count": 4}]}
```

### craft_v5k_column_olive
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "create:andesite_alloy"}, {"item": "unit_operations:cast_stone"}, {"item": "minecraft:green_dye"}, {"item": "unit_operations:basalt_fiber"}], "results": [{"id": "unit_operations:v5k_column_olive", "count": 4}]}
```

### craft_v5k_deck
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "unit_operations:high_purity_zinc_ingot"}, {"item": "unit_operations:cast_stone"}], "results": [{"id": "unit_operations:v5k_deck", "count": 4}]}
```

### craft_v5k_deck_brick
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "unit_operations:acid_resistant_brick"}, {"item": "unit_operations:acid_resistant_brick"}, {"item": "unit_operations:cast_stone"}], "results": [{"id": "unit_operations:v5k_deck_brick", "count": 4}]}
```

### craft_v5k_deck_cream
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "unit_operations:borosilicate_glass"}, {"item": "unit_operations:boric_acid"}, {"item": "unit_operations:gypsum"}], "results": [{"id": "unit_operations:v5k_deck_cream", "count": 4}]}
```

### craft_v5k_deck_graphite
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "unit_operations:graphite_powder"}, {"item": "unit_operations:refractory_clay"}, {"item": "unit_operations:cast_stone"}], "results": [{"id": "unit_operations:v5k_deck_graphite", "count": 4}]}
```

### craft_v5k_deck_olive
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "unit_operations:cast_stone"}, {"item": "minecraft:green_dye"}, {"item": "unit_operations:basalt_fiber"}], "results": [{"id": "unit_operations:v5k_deck_olive", "count": 4}]}
```

### craft_v5k_electrode
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"C": {"item": "create:copper_sheet"}, "G": {"item": "unit_operations:graphite_electrode"}, "I": {"item": "create:iron_sheet"}}, "pattern": [" C ", "GIG", " C "], "result": {"count": 2, "id": "unit_operations:v5k_electrode"}, "show_notification": false}
```

### craft_v5k_foldroof
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "unit_operations:borosilicate_glass"}, {"item": "unit_operations:boric_acid"}, {"item": "unit_operations:gypsum"}], "results": [{"id": "unit_operations:v5k_foldroof", "count": 4}]}
```

### craft_v5k_foldroof_brick
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "unit_operations:acid_resistant_brick"}, {"item": "unit_operations:acid_resistant_brick"}, {"item": "unit_operations:cast_stone"}], "results": [{"id": "unit_operations:v5k_foldroof_brick", "count": 4}]}
```

### craft_v5k_foldroof_graphite
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "unit_operations:graphite_powder"}, {"item": "unit_operations:refractory_clay"}, {"item": "unit_operations:cast_stone"}], "results": [{"id": "unit_operations:v5k_foldroof_graphite", "count": 4}]}
```

### craft_v5k_foldroof_olive
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "unit_operations:cast_stone"}, {"item": "minecraft:green_dye"}, {"item": "unit_operations:basalt_fiber"}], "results": [{"id": "unit_operations:v5k_foldroof_olive", "count": 4}]}
```

### craft_v5k_foldroof_steel
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "unit_operations:high_purity_zinc_ingot"}, {"item": "unit_operations:cast_stone"}], "results": [{"id": "unit_operations:v5k_foldroof_steel", "count": 4}]}
```

### craft_v5k_gauge
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "C": {"item": "create:copper_sheet"}, "G": {"item": "minecraft:glass"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SGS", "SCS", " A "], "result": {"count": 2, "id": "unit_operations:v5k_gauge"}, "show_notification": false}
```

### craft_v5k_hopper
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SSS", "S S", " A "], "result": {"count": 2, "id": "unit_operations:v5k_hopper"}, "show_notification": false}
```

### craft_v5k_motor
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "C": {"item": "create:copper_sheet"}, "S": {"item": "create:iron_sheet"}, "W": {"item": "createaddition:copper_wire"}}, "pattern": ["WWW", "SAS", "SCS"], "result": {"count": 2, "id": "unit_operations:v5k_motor"}, "show_notification": false}
```

### craft_v5k_pipe
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "S": {"item": "create:iron_sheet"}}, "pattern": [" S ", "SAS", " S "], "result": {"count": 4, "id": "unit_operations:v5k_pipe"}, "show_notification": false}
```

### craft_v5k_pump
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "C": {"item": "create:copper_sheet"}, "S": {"item": "create:iron_sheet"}}, "pattern": [" S ", "SAS", "SCS"], "result": {"count": 2, "id": "unit_operations:v5k_pump"}, "show_notification": false}
```

### craft_v5k_rail
```json
{"type": "minecraft:crafting_shaped", "pattern": ["SSS", "A A"], "key": {"A": {"item": "create:andesite_alloy"}, "S": {"item": "create:iron_sheet"}}, "result": {"id": "unit_operations:v5k_rail", "count": 4}}
```

### craft_v5k_roller
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"K": {"item": "create:shaft"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SKS", "SKS"], "result": {"count": 2, "id": "unit_operations:v5k_roller"}, "show_notification": false}
```

### craft_v5k_tank
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"G": {"item": "minecraft:glass"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SGS", "SSS"], "result": {"count": 4, "id": "unit_operations:v5k_tank"}, "show_notification": false}
```

### craft_v5k_truss
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "create:andesite_alloy"}, {"item": "unit_operations:high_purity_zinc_ingot"}, {"item": "unit_operations:cast_stone"}], "results": [{"id": "unit_operations:v5k_truss", "count": 4}]}
```

### craft_v5k_truss_brick
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "create:andesite_alloy"}, {"item": "unit_operations:acid_resistant_brick"}, {"item": "unit_operations:acid_resistant_brick"}, {"item": "unit_operations:cast_stone"}], "results": [{"id": "unit_operations:v5k_truss_brick", "count": 4}]}
```

### craft_v5k_truss_cream
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "create:andesite_alloy"}, {"item": "unit_operations:borosilicate_glass"}, {"item": "unit_operations:boric_acid"}, {"item": "unit_operations:gypsum"}], "results": [{"id": "unit_operations:v5k_truss_cream", "count": 4}]}
```

### craft_v5k_truss_graphite
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "create:andesite_alloy"}, {"item": "unit_operations:graphite_powder"}, {"item": "unit_operations:refractory_clay"}, {"item": "unit_operations:cast_stone"}], "results": [{"id": "unit_operations:v5k_truss_graphite", "count": 4}]}
```

### craft_v5k_truss_olive
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "create:andesite_alloy"}, {"item": "unit_operations:cast_stone"}, {"item": "minecraft:green_dye"}, {"item": "unit_operations:basalt_fiber"}], "results": [{"id": "unit_operations:v5k_truss_olive", "count": 4}]}
```

### craft_v5k_valve
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "K": {"item": "create:shaft"}, "S": {"item": "create:iron_sheet"}}, "pattern": [" K ", "SAS", " S "], "result": {"count": 2, "id": "unit_operations:v5k_valve"}, "show_notification": false}
```

### craft_v5k_vat
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"G": {"item": "minecraft:glass"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["S S", "SGS", "SSS"], "result": {"count": 4, "id": "unit_operations:v5k_vat"}, "show_notification": false}
```

### craft_v5s_ac_fan
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "K": {"item": "create:shaft"}, "S": {"item": "create:iron_sheet"}, "U": {"item": "create:propeller"}}, "pattern": ["SUS", "SKS", "SAS"], "result": {"count": 2, "id": "unit_operations:v5s_ac_fan"}, "show_notification": false}
```

### craft_v5s_ac_filter
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "L": {"item": "unit_operations:borosilicate_glass"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SLS", "SLS", "SAS"], "result": {"count": 2, "id": "unit_operations:v5s_ac_filter"}, "show_notification": false}
```

### craft_v5s_ac_intake
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SSS", "S S", "SAS"], "result": {"count": 2, "id": "unit_operations:v5s_ac_intake"}, "show_notification": false}
```

### craft_v5s_asher_drum
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "unit_operations:borosilicate_glass"}, {"item": "unit_operations:borosilicate_glass"}, {"item": "unit_operations:cast_stone"}, {"item": "create:andesite_alloy"}], "results": [{"id": "unit_operations:v5s_asher_drum", "count": 2}]}
```

### craft_v5s_attach_head
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"B": {"item": "create:brass_sheet"}, "C": {"item": "create:copper_sheet"}, "S": {"item": "create:iron_sheet"}}, "pattern": [" S ", "SCS", " B "], "result": {"count": 2, "id": "unit_operations:v5s_attach_head"}, "show_notification": false}
```

### craft_v5s_carrier_head
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SAS", "SSS", "SAS"], "result": {"count": 2, "id": "unit_operations:v5s_carrier_head"}, "show_notification": false}
```

### craft_v5s_cat_bed
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "create:copper_sheet"}, {"item": "create:copper_sheet"}, {"item": "unit_operations:refractory_clay"}, {"item": "unit_operations:refractory_clay"}], "results": [{"id": "unit_operations:v5s_cat_bed", "count": 2}]}
```

### craft_v5s_cbd
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"L": {"item": "unit_operations:borosilicate_glass"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["LLL", "SLS", "SLS"], "result": {"count": 2, "id": "unit_operations:v5s_cbd"}, "show_notification": false}
```

### craft_v5s_cbe
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"L": {"item": "unit_operations:borosilicate_glass"}}, "pattern": ["LLL", "L  ", "L  "], "result": {"count": 2, "id": "unit_operations:v5s_cbe"}, "show_notification": false}
```

### craft_v5s_chem_agiv
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "G": {"item": "minecraft:glass"}, "K": {"item": "create:shaft"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SAS", "SKS", "SGS"], "result": {"count": 2, "id": "unit_operations:v5s_chem_agiv"}, "show_notification": false}
```

### craft_v5s_chem_hood
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SSS", "S S", " A "], "result": {"count": 2, "id": "unit_operations:v5s_chem_hood"}, "show_notification": false}
```

### craft_v5s_chem_weir
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"G": {"item": "minecraft:glass"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["S S", "SGS", "SSS"], "result": {"count": 2, "id": "unit_operations:v5s_chem_weir"}, "show_notification": false}
```

### craft_v5s_circ_compressor
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "C": {"item": "create:copper_sheet"}, "S": {"item": "create:iron_sheet"}, "X": {"item": "unit_operations:graphite_electrode"}}, "pattern": ["SCS", "SXS", "SAS"], "result": {"count": 2, "id": "unit_operations:v5s_circ_compressor"}, "show_notification": false}
```

### craft_v5s_clean_jp
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SSS", " A ", "S S"], "result": {"count": 2, "id": "unit_operations:v5s_clean_jp"}, "show_notification": false}
```

### craft_v5s_clean_lj
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SAS", "S S", "SSS"], "result": {"count": 2, "id": "unit_operations:v5s_clean_lj"}, "show_notification": false}
```

### craft_v5s_clean_sg
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "E": {"item": "create:electron_tube"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["E E", "SSS", "SAS"], "result": {"count": 2, "id": "unit_operations:v5s_clean_sg"}, "show_notification": false}
```

### craft_v5s_conv_dome
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SSS", "SAS", " S "], "result": {"count": 2, "id": "unit_operations:v5s_conv_dome"}, "show_notification": false}
```

### craft_v5s_conv_exchanger
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "unit_operations:borosilicate_glass"}, {"item": "unit_operations:borosilicate_glass"}, {"item": "create:copper_sheet"}, {"item": "unit_operations:cast_stone"}], "results": [{"id": "unit_operations:v5s_conv_exchanger", "count": 2}]}
```

### craft_v5s_crucible_hearth
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:graphite_powder"}, {"item": "unit_operations:graphite_powder"}, {"item": "unit_operations:refractory_clay"}, {"item": "unit_operations:refractory_clay"}, {"item": "unit_operations:graphite_electrode"}, {"item": "unit_operations:cast_stone"}], "results": [{"id": "unit_operations:v5s_crucible_hearth", "count": 2}]}
```

### craft_v5s_cyl_rack
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"S": {"item": "create:iron_sheet"}, "Y": {"item": "unit_operations:gas_bottle"}}, "pattern": ["SSS", "Y Y", "SSS"], "result": {"count": 2, "id": "unit_operations:v5s_cyl_rack"}, "show_notification": false}
```

### craft_v5s_dcl
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "unit_operations:cast_stone"}, {"item": "create:andesite_alloy"}], "results": [{"id": "unit_operations:v5s_dcl", "count": 2}]}
```

### craft_v5s_dev_elbow
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "S": {"item": "create:iron_sheet"}}, "pattern": [" A ", "SAS", "S S"], "result": {"count": 2, "id": "unit_operations:v5s_dev_elbow"}, "show_notification": false}
```

### craft_v5s_dev_spray
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["A A", "SSS", "S S"], "result": {"count": 2, "id": "unit_operations:v5s_dev_spray"}, "show_notification": false}
```

### craft_v5s_dev_weir
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SAS", "S S", "SSS"], "result": {"count": 2, "id": "unit_operations:v5s_dev_weir"}, "show_notification": false}
```

### craft_v5s_die_bed
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "unit_operations:cast_stone"}, {"item": "unit_operations:cast_stone"}, {"item": "create:copper_sheet"}, {"item": "unit_operations:refractory_clay"}], "results": [{"id": "unit_operations:v5s_die_bed", "count": 2}]}
```

### craft_v5s_diverter
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"K": {"item": "create:shaft"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SSS", "SKS", "S S"], "result": {"count": 2, "id": "unit_operations:v5s_diverter"}, "show_notification": false}
```

### craft_v5s_eb_column
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"C": {"item": "create:copper_sheet"}, "S": {"item": "create:iron_sheet"}, "W": {"item": "createaddition:copper_wire"}}, "pattern": ["SSS", "WCW", "SSS"], "result": {"count": 2, "id": "unit_operations:v5s_eb_column"}, "show_notification": false}
```

### craft_v5s_eb_flange
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "C": {"item": "create:copper_sheet"}, "S": {"item": "create:iron_sheet"}}, "pattern": [" S ", "SCS", "SAS"], "result": {"count": 2, "id": "unit_operations:v5s_eb_flange"}, "show_notification": false}
```

### craft_v5s_eb_gun
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "E": {"item": "create:electron_tube"}, "Q": {"item": "minecraft:quartz"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SES", "SQS", "SAS"], "result": {"count": 2, "id": "unit_operations:v5s_eb_gun"}, "show_notification": false}
```

### craft_v5s_eb_stage
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"C": {"item": "create:copper_sheet"}, "S": {"item": "create:iron_sheet"}, "m": {"item": "unit_operations:mask_blank"}}, "pattern": ["SSS", "SmS", "SCS"], "result": {"count": 2, "id": "unit_operations:v5s_eb_stage"}, "show_notification": false}
```

### craft_v5s_ebridge
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "C": {"item": "create:copper_sheet"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["CCC", "SSS", "SAS"], "result": {"count": 2, "id": "unit_operations:v5s_ebridge"}, "show_notification": false}
```

### craft_v5s_ecc_drive
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"K": {"item": "create:shaft"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SSS", "SKS", "SSS"], "result": {"count": 2, "id": "unit_operations:v5s_ecc_drive"}, "show_notification": false}
```

### craft_v5s_ep_cell
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "unit_operations:cast_stone"}, {"item": "unit_operations:cast_stone"}, {"item": "unit_operations:graphite_electrode"}, {"item": "unit_operations:refractory_clay"}], "results": [{"id": "unit_operations:v5s_ep_cell", "count": 2}]}
```

### craft_v5s_ep_hood
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:graphite_powder"}, {"item": "unit_operations:graphite_powder"}, {"item": "unit_operations:refractory_clay"}, {"item": "unit_operations:refractory_clay"}, {"item": "unit_operations:cast_stone"}], "results": [{"id": "unit_operations:v5s_ep_hood", "count": 2}]}
```

### craft_v5s_ep_rect
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"C": {"item": "create:copper_sheet"}, "E": {"item": "create:electron_tube"}, "G": {"item": "minecraft:glass"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SGS", "SES", "SCS"], "result": {"count": 2, "id": "unit_operations:v5s_ep_rect"}, "show_notification": false}
```

### craft_v5s_epoxy_gun
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "B": {"item": "create:brass_sheet"}, "G": {"item": "minecraft:glass"}, "S": {"item": "create:iron_sheet"}}, "pattern": [" A ", "SGS", " B "], "result": {"count": 2, "id": "unit_operations:v5s_epoxy_gun"}, "show_notification": false}
```

### craft_v5s_etch_shower
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "S": {"item": "create:iron_sheet"}}, "pattern": [" S ", "SAS", "SSS"], "result": {"count": 2, "id": "unit_operations:v5s_etch_shower"}, "show_notification": false}
```

### craft_v5s_etch_slitvalve
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["S S", "SSS", "SAS"], "result": {"count": 2, "id": "unit_operations:v5s_etch_slitvalve"}, "show_notification": false}
```

### craft_v5s_etch_vessel
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:graphite_powder"}, {"item": "unit_operations:graphite_powder"}, {"item": "unit_operations:refractory_clay"}, {"item": "unit_operations:refractory_clay"}, {"item": "unit_operations:graphite_electrode"}, {"item": "create:iron_sheet"}], "results": [{"id": "unit_operations:v5s_etch_vessel", "count": 2}]}
```

### craft_v5s_etch_viewport
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"L": {"item": "unit_operations:borosilicate_glass"}, "Q": {"item": "minecraft:quartz"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SQS", "SLS", "SSS"], "result": {"count": 2, "id": "unit_operations:v5s_etch_viewport"}, "show_notification": false}
```

### craft_v5s_exhaust_hood
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SSS", "S S", "SAS"], "result": {"count": 2, "id": "unit_operations:v5s_exhaust_hood"}, "show_notification": false}
```

### craft_v5s_fex
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"C": {"item": "create:copper_sheet"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["CSC", "CSC", "CSC"], "result": {"count": 2, "id": "unit_operations:v5s_fex"}, "show_notification": false}
```

### craft_v5s_filmcutter
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SAS", "S S", "SSS"], "result": {"count": 2, "id": "unit_operations:v5s_filmcutter"}, "show_notification": false}
```

### craft_v5s_hearth
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:acid_resistant_brick"}, {"item": "unit_operations:acid_resistant_brick"}, {"item": "unit_operations:refractory_clay"}, {"item": "unit_operations:refractory_clay"}, {"item": "unit_operations:cast_stone"}, {"item": "create:iron_sheet"}], "results": [{"id": "unit_operations:v5s_hearth", "count": 2}]}
```

### craft_v5s_heat_stage
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "C": {"item": "create:copper_sheet"}, "S": {"item": "create:iron_sheet"}, "W": {"item": "createaddition:copper_wire"}}, "pattern": ["WWW", "SCS", "SAS"], "result": {"count": 2, "id": "unit_operations:v5s_heat_stage"}, "show_notification": false}
```

### craft_v5s_injector_cap
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"B": {"item": "create:brass_sheet"}, "J": {"item": "unit_operations:gas_pipe"}, "S": {"item": "create:iron_sheet"}}, "pattern": [" B ", "SJS", " S "], "result": {"count": 2, "id": "unit_operations:v5s_injector_cap"}, "show_notification": false}
```

### craft_v5s_lamhead
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "S": {"item": "create:iron_sheet"}, "X": {"item": "unit_operations:graphite_electrode"}, "f": {"item": "unit_operations:pellicle"}}, "pattern": ["SSS", "fXf", " A "], "result": {"count": 2, "id": "unit_operations:v5s_lamhead"}, "show_notification": false}
```

### craft_v5s_load_door
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SAS", "SSS", "S S"], "result": {"count": 2, "id": "unit_operations:v5s_load_door"}, "show_notification": false}
```

### craft_v5s_mag_coil
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "S": {"item": "create:iron_sheet"}, "W": {"item": "createaddition:copper_wire"}, "X": {"item": "unit_operations:graphite_electrode"}}, "pattern": ["WWW", "XAX", "SSS"], "result": {"count": 2, "id": "unit_operations:v5s_mag_coil"}, "show_notification": false}
```

### craft_v5s_magnetron
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "C": {"item": "create:copper_sheet"}, "S": {"item": "create:iron_sheet"}, "t": {"item": "unit_operations:chromium_target"}}, "pattern": ["SCS", "StS", "SAS"], "result": {"count": 2, "id": "unit_operations:v5s_magnetron"}, "show_notification": false}
```

### craft_v5s_maskstage
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "S": {"item": "create:iron_sheet"}, "m": {"item": "unit_operations:mask_blank"}}, "pattern": ["SSS", "SmS", "SAS"], "result": {"count": 2, "id": "unit_operations:v5s_maskstage"}, "show_notification": false}
```

### craft_v5s_mix_buffer
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "C": {"item": "create:copper_sheet"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SCS", "SAS", "SCS"], "result": {"count": 2, "id": "unit_operations:v5s_mix_buffer"}, "show_notification": false}
```

### craft_v5s_mix_manifold
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"B": {"item": "create:brass_sheet"}, "S": {"item": "create:iron_sheet"}, "V": {"item": "unit_operations:gas_valve"}}, "pattern": [" B ", "SVS", "SSS"], "result": {"count": 2, "id": "unit_operations:v5s_mix_manifold"}, "show_notification": false}
```

### craft_v5s_ox_door
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "G": {"item": "minecraft:glass"}, "S": {"item": "create:iron_sheet"}, "X": {"item": "unit_operations:graphite_electrode"}}, "pattern": ["SGS", "XXX", "SAS"], "result": {"count": 2, "id": "unit_operations:v5s_ox_door"}, "show_notification": false}
```

### craft_v5s_ox_flue
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SAS", "S S", "SSS"], "result": {"count": 2, "id": "unit_operations:v5s_ox_flue"}, "show_notification": false}
```

### craft_v5s_ox_retort
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"L": {"item": "unit_operations:borosilicate_glass"}, "Q": {"item": "minecraft:quartz"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SSS", "QLQ", "SSS"], "result": {"count": 2, "id": "unit_operations:v5s_ox_retort"}, "show_notification": false}
```

### craft_v5s_oz_cool
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"C": {"item": "create:copper_sheet"}, "S": {"item": "create:iron_sheet"}, "U": {"item": "create:propeller"}}, "pattern": ["SUS", "SSS", "CSC"], "result": {"count": 2, "id": "unit_operations:v5s_oz_cool"}, "show_notification": false}
```

### craft_v5s_oz_tube
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"C": {"item": "create:copper_sheet"}, "Q": {"item": "minecraft:quartz"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SQS", "CQC", "SQS"], "result": {"count": 2, "id": "unit_operations:v5s_oz_tube"}, "show_notification": false}
```

### craft_v5s_oz_xfmr
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "C": {"item": "create:copper_sheet"}, "S": {"item": "create:iron_sheet"}, "W": {"item": "createaddition:copper_wire"}, "X": {"item": "unit_operations:graphite_electrode"}}, "pattern": ["W W", "XCX", "SAS"], "result": {"count": 2, "id": "unit_operations:v5s_oz_xfmr"}, "show_notification": false}
```

### craft_v5s_pier_bearing
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "unit_operations:cast_stone"}, {"item": "unit_operations:cast_stone"}], "results": [{"id": "unit_operations:v5s_pier_bearing", "count": 2}]}
```

### craft_v5s_pkg_crown
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:borosilicate_glass"}, {"item": "unit_operations:borosilicate_glass"}, {"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "unit_operations:cast_stone"}], "results": [{"id": "unit_operations:v5s_pkg_crown", "count": 2}]}
```

### craft_v5s_pkg_mold
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "S": {"item": "create:iron_sheet"}, "T": {"item": "unit_operations:cast_stone"}, "W": {"item": "createaddition:copper_wire"}}, "pattern": ["SAS", "WWW", "STS"], "result": {"count": 2, "id": "unit_operations:v5s_pkg_mold"}, "show_notification": false}
```

### craft_v5s_pkg_pot
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"B": {"item": "create:brass_sheet"}, "C": {"item": "create:copper_sheet"}, "S": {"item": "create:iron_sheet"}}, "pattern": [" B ", "SCS", "SSS"], "result": {"count": 2, "id": "unit_operations:v5s_pkg_pot"}, "show_notification": false}
```

### craft_v5s_pkg_ram
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"S": {"item": "create:iron_sheet"}}, "pattern": ["SSS", "S S", "SSS"], "result": {"count": 2, "id": "unit_operations:v5s_pkg_ram"}, "show_notification": false}
```

### craft_v5s_platen_pad
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"B": {"item": "create:brass_sheet"}, "S": {"item": "create:iron_sheet"}, "X": {"item": "unit_operations:graphite_electrode"}}, "pattern": ["SXS", "SBS", "SSS"], "result": {"count": 2, "id": "unit_operations:v5s_platen_pad"}, "show_notification": false}
```

### craft_v5s_press_ram
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "create:andesite_alloy"}, {"item": "create:andesite_alloy"}, {"item": "create:copper_sheet"}], "results": [{"id": "unit_operations:v5s_press_ram", "count": 2}]}
```

### craft_v5s_probe_card
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"C": {"item": "create:copper_sheet"}, "S": {"item": "create:iron_sheet"}, "X": {"item": "unit_operations:graphite_electrode"}, "c": {"item": "unit_operations:control_pcb"}}, "pattern": ["CXC", "cXc", "SSS"], "result": {"count": 2, "id": "unit_operations:v5s_probe_card"}, "show_notification": false}
```

### craft_v5s_pull_chamber
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "unit_operations:graphite_powder"}, {"item": "unit_operations:refractory_clay"}, {"item": "unit_operations:cast_stone"}], "results": [{"id": "unit_operations:v5s_pull_chamber", "count": 2}]}
```

### craft_v5s_qtube
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"Q": {"item": "minecraft:quartz"}, "S": {"item": "create:iron_sheet"}}, "pattern": [" S ", "SQS", " S "], "result": {"count": 2, "id": "unit_operations:v5s_qtube"}, "show_notification": false}
```

### craft_v5s_rf_flue
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "S": {"item": "create:iron_sheet"}}, "pattern": [" S ", "SAS", "SSS"], "result": {"count": 2, "id": "unit_operations:v5s_rf_flue"}, "show_notification": false}
```

### craft_v5s_rf_header
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "J": {"item": "unit_operations:gas_pipe"}, "S": {"item": "create:iron_sheet"}}, "pattern": [" S ", "SJS", "SAS"], "result": {"count": 2, "id": "unit_operations:v5s_rf_header"}, "show_notification": false}
```

### craft_v5s_rf_hearth_bay
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"Q": {"item": "minecraft:quartz"}, "R": {"item": "unit_operations:refractory_clay"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SQS", "SRS", "SSS"], "result": {"count": 2, "id": "unit_operations:v5s_rf_hearth_bay"}, "show_notification": false}
```

### craft_v5s_rf_tube_bay
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"Q": {"item": "minecraft:quartz"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SSS", "SQS", "SQS"], "result": {"count": 2, "id": "unit_operations:v5s_rf_tube_bay"}, "show_notification": false}
```

### craft_v5s_riffle_deck
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SSS", "SAS", "SSS"], "result": {"count": 2, "id": "unit_operations:v5s_riffle_deck"}, "show_notification": false}
```

### craft_v5s_sawhead
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"K": {"item": "create:shaft"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SSS", "SKS", " S "], "result": {"count": 2, "id": "unit_operations:v5s_sawhead"}, "show_notification": false}
```

### craft_v5s_scan_gate
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"E": {"item": "create:electron_tube"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SES", "SSS", "S S"], "result": {"count": 2, "id": "unit_operations:v5s_scan_gate"}, "show_notification": false}
```

### craft_v5s_seed_head
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"K": {"item": "create:shaft"}, "S": {"item": "create:iron_sheet"}, "W": {"item": "createaddition:copper_wire"}}, "pattern": ["SWS", "SKS", "SSS"], "result": {"count": 2, "id": "unit_operations:v5s_seed_head"}, "show_notification": false}
```

### craft_v5s_sight_port
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "L": {"item": "unit_operations:borosilicate_glass"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SSS", "SLS", "SAS"], "result": {"count": 2, "id": "unit_operations:v5s_sight_port"}, "show_notification": false}
```

### craft_v5s_slurry_arm
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SSS", " A ", " S "], "result": {"count": 2, "id": "unit_operations:v5s_slurry_arm"}, "show_notification": false}
```

### craft_v5s_sp_arm
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SAS", "S S", " S "], "result": {"count": 2, "id": "unit_operations:v5s_sp_arm"}, "show_notification": false}
```

### craft_v5s_sp_bowl
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"K": {"item": "create:shaft"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["S S", "SSS", "SKS"], "result": {"count": 2, "id": "unit_operations:v5s_sp_bowl"}, "show_notification": false}
```

### craft_v5s_sp_pivot
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"K": {"item": "create:shaft"}, "S": {"item": "create:iron_sheet"}}, "pattern": [" S ", "SKS", "SSS"], "result": {"count": 2, "id": "unit_operations:v5s_sp_pivot"}, "show_notification": false}
```

### craft_v5s_spec_boom
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"D": {"item": "unit_operations:graphite_powder"}, "S": {"item": "create:iron_sheet"}, "X": {"item": "unit_operations:graphite_electrode"}}, "pattern": ["SSS", "DXD", "SSS"], "result": {"count": 2, "id": "unit_operations:v5s_spec_boom"}, "show_notification": false}
```

### craft_v5s_spec_objective
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"E": {"item": "create:electron_tube"}, "G": {"item": "minecraft:glass"}, "S": {"item": "create:iron_sheet"}, "X": {"item": "unit_operations:graphite_electrode"}}, "pattern": [" S ", "SES", "XGX"], "result": {"count": 2, "id": "unit_operations:v5s_spec_objective"}, "show_notification": false}
```

### craft_v5s_spec_stage
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"B": {"item": "create:brass_sheet"}, "S": {"item": "create:iron_sheet"}, "Z": {"item": "unit_operations:clean_wafer"}}, "pattern": ["S S", "SZS", "SBS"], "result": {"count": 2, "id": "unit_operations:v5s_spec_stage"}, "show_notification": false}
```

### craft_v5s_swing_arm
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "K": {"item": "create:shaft"}, "S": {"item": "create:iron_sheet"}}, "pattern": [" A ", "SKS", "S S"], "result": {"count": 2, "id": "unit_operations:v5s_swing_arm"}, "show_notification": false}
```

### craft_v5s_test_head
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "E": {"item": "create:electron_tube"}, "S": {"item": "create:iron_sheet"}, "X": {"item": "unit_operations:graphite_electrode"}, "c": {"item": "unit_operations:control_pcb"}}, "pattern": ["SSS", "XcE", "SAS"], "result": {"count": 1, "id": "unit_operations:v5s_test_head"}, "show_notification": false}
```

### craft_v5s_trough
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["S S", "S S", "SAS"], "result": {"count": 2, "id": "unit_operations:v5s_trough"}, "show_notification": false}
```

### craft_v5s_vac_chamber
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "create:iron_sheet"}, {"item": "unit_operations:cast_stone"}, {"item": "minecraft:glass"}], "results": [{"id": "unit_operations:v5s_vac_chamber", "count": 2}]}
```

### craft_v5s_vchuck
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "Q": {"item": "minecraft:quartz"}, "S": {"item": "create:iron_sheet"}}, "pattern": [" S ", "SQS", "SAS"], "result": {"count": 2, "id": "unit_operations:v5s_vchuck"}, "show_notification": false}
```

### craft_v5s_wafer_stage
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "K": {"item": "create:shaft"}, "S": {"item": "create:iron_sheet"}, "Z": {"item": "unit_operations:clean_wafer"}, "c": {"item": "unit_operations:control_pcb"}}, "pattern": ["SZS", "SKS", "cAS"], "result": {"count": 2, "id": "unit_operations:v5s_wafer_stage"}, "show_notification": false}
```

### craft_v5s_wire_bonder_head
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"B": {"item": "create:brass_sheet"}, "S": {"item": "create:iron_sheet"}, "X": {"item": "unit_operations:graphite_electrode"}, "c": {"item": "unit_operations:control_pcb"}}, "pattern": ["SXS", "cXS", " B "], "result": {"count": 1, "id": "unit_operations:v5s_wire_bonder_head"}, "show_notification": false}
```

### craft_v5s_wire_bonder_spool
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"N": {"item": "minecraft:gold_ingot"}, "S": {"item": "create:iron_sheet"}}, "pattern": [" S ", "SNS", " S "], "result": {"count": 2, "id": "unit_operations:v5s_wire_bonder_spool"}, "show_notification": false}
```

### craft_v5s_wire_bonder_stage
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "C": {"item": "create:copper_sheet"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SSS", "SCS", "SAS"], "result": {"count": 2, "id": "unit_operations:v5s_wire_bonder_stage"}, "show_notification": false}
```

### craft_v5s_xfmr
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "S": {"item": "create:iron_sheet"}, "W": {"item": "createaddition:copper_wire"}, "X": {"item": "unit_operations:graphite_electrode"}}, "pattern": ["WXW", "SSS", "SAS"], "result": {"count": 2, "id": "unit_operations:v5s_xfmr"}, "show_notification": false}
```

### craft_v5s_zone_door
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "Q": {"item": "minecraft:quartz"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SSS", "SQS", "SAS"], "result": {"count": 2, "id": "unit_operations:v5s_zone_door"}, "show_notification": false}
```

### craft_v5s_zone_ring
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "create:andesite_alloy"}, "G": {"item": "minecraft:glass"}, "S": {"item": "create:iron_sheet"}, "W": {"item": "createaddition:copper_wire"}}, "pattern": ["WWW", "SGS", " A "], "result": {"count": 2, "id": "unit_operations:v5s_zone_ring"}, "show_notification": false}
```

### craft_v5s_zone_tube
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"L": {"item": "unit_operations:borosilicate_glass"}, "Q": {"item": "minecraft:quartz"}, "S": {"item": "create:iron_sheet"}}, "pattern": ["SSS", "QLQ", "SSS"], "result": {"count": 2, "id": "unit_operations:v5s_zone_tube"}, "show_notification": false}
```

### fab_craft_bedrock_alloy_block
```json
{"type": "minecraft:crafting_shaped", "pattern": ["III", "III", "III"], "key": {"I": {"item": "unit_operations:bedrock_alloy_ingot"}}, "result": {"id": "unit_operations:bedrock_alloy_block", "count": 1}}
```

### fab_craft_control_pcb
```json
{"type": "minecraft:crafting_shaped", "pattern": ["CQC", "GRG", "CQC"], "key": {"C": {"item": "minecraft:copper_ingot"}, "Q": {"item": "minecraft:quartz"}, "G": {"item": "minecraft:gold_nugget"}, "R": {"item": "minecraft:redstone"}}, "result": {"id": "unit_operations:control_pcb", "count": 1}}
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

### filter_cloth
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"S": {"item": "minecraft:string"}, "W": {"tag": "minecraft:wool"}}, "pattern": ["SSS", " W ", "SS "], "result": {"count": 2, "id": "unit_operations:filter_cloth"}, "show_notification": false}
```

### ind_borosilicate_glass_block
```json
{"type": "minecraft:crafting_shaped", "pattern": ["GG", "GG"], "key": {"G": {"item": "unit_operations:borosilicate_glass"}}, "result": {"id": "unit_operations:borosilicate_glass_block", "count": 1}}
```

### ind_talc_block
```json
{"type": "minecraft:crafting_shaped", "pattern": ["TT", "TT"], "key": {"T": {"item": "unit_operations:talc_powder"}}, "result": {"id": "unit_operations:talc", "count": 1}}
```

### ore_cobalt_to_ingot
```json
{"type": "minecraft:crafting_shaped", "pattern": ["###", "###", "###"], "key": {"#": {"tag": "c:nuggets/cobalt"}}, "result": {"id": "unit_operations:cobalt_ingot", "count": 1}}
```

### ore_lead_to_ingot
```json
{"type": "minecraft:crafting_shaped", "pattern": ["###", "###", "###"], "key": {"#": {"tag": "c:nuggets/lead"}}, "result": {"id": "unit_operations:lead_ingot", "count": 1}}
```

### ore_manganese_to_ingot
```json
{"type": "minecraft:crafting_shaped", "pattern": ["###", "###", "###"], "key": {"#": {"tag": "c:nuggets/manganese"}}, "result": {"id": "unit_operations:manganese_ingot", "count": 1}}
```

### ore_nickel_to_ingot
```json
{"type": "minecraft:crafting_shaped", "pattern": ["###", "###", "###"], "key": {"#": {"tag": "c:nuggets/nickel"}}, "result": {"id": "unit_operations:nickel_ingot", "count": 1}}
```

### ore_silver_to_ingot
```json
{"type": "minecraft:crafting_shaped", "pattern": ["###", "###", "###"], "key": {"#": {"tag": "c:nuggets/silver"}}, "result": {"id": "unit_operations:silver_ingot", "count": 1}}
```

### ore_tin_to_ingot
```json
{"type": "minecraft:crafting_shaped", "pattern": ["###", "###", "###"], "key": {"#": {"tag": "c:nuggets/tin"}}, "result": {"id": "unit_operations:tin_ingot", "count": 1}}
```

### recycle_spent_punch_card
```json
{"type": "minecraft:crafting_shapeless", "ingredients": [{"item": "unit_operations:spent_punch_card"}, {"item": "unit_operations:spent_punch_card"}, {"item": "unit_operations:spent_punch_card"}, {"item": "unit_operations:spent_punch_card"}], "result": {"count": 1, "id": "minecraft:paper"}}
```


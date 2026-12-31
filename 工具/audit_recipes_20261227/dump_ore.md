### alloy_borosilicate_glass
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:borax_dust"}, {"item": "minecraft:quartz"}, {"item": "minecraft:quartz"}, {"item": "minecraft:calcite"}], "results": [{"id": "unit_operations:borosilicate_glass", "count": 2}]}
```

### alloy_nickel_superalloy
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:nickel_ingot"}, {"item": "unit_operations:nickel_ingot"}, {"item": "unit_operations:chromium_ingot"}, {"item": "minecraft:iron_ingot"}, {"item": "unit_operations:tungsten_ingot"}], "results": [{"id": "unit_operations:nickel_superalloy_ingot", "count": 2}]}
```

### bedrock_gold_composite
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"A": {"item": "unit_operations:bedrock_alloy_ingot"}, "B": {"item": "minecraft:gold_block"}, "C": {"item": "unit_operations:ndfeb_magnet"}, "D": {"item": "unit_operations:platinum_ingot"}, "E": {"item": "unit_operations:palladium_ingot"}, "F": {"item": "unit_operations:nickel_superalloy_ingot"}, "G": {"item": "unit_operations:rhodium_ingot"}, "H": {"item": "unit_operations:iridium_ingot"}}, "pattern": [" A B ", "G C H", "  D  ", "  E  ", "  F  "], "result": {"count": 1, "id": "unit_operations:bedrock_gold_composite"}, "show_notification": false}
```

### crush_stone_grit
```json
{"type": "create:crushing", "ingredients": [{"item": "minecraft:stone"}], "processing_time": 150, "results": [{"id": "unit_operations:stone_grit"}]}
```

### filter_cake_recover
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:filter_cake"}, {"type": "neoforge:single", "amount": 250, "fluid": "minecraft:water"}], "results": [{"id": "unit_operations:gypsum"}, {"id": "unit_operations:phosphate_rock", "chance": 0.25}], "processing_time": 100}
```

### filter_cloth
```json
{"type": "create:mechanical_crafting", "accept_mirrored": false, "category": "misc", "key": {"S": {"item": "minecraft:string"}, "W": {"tag": "minecraft:wool"}}, "pattern": ["SSS", " W ", "SS "], "result": {"count": 2, "id": "unit_operations:filter_cloth"}, "show_notification": false}
```

### ind_acid_resistant_brick
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:refractory_clay"}, {"item": "unit_operations:refractory_clay"}, {"item": "minecraft:quartz"}, {"item": "minecraft:flint"}], "results": [{"id": "unit_operations:acid_resistant_brick", "count": 2}]}
```

### ind_borosilicate_glass_block
```json
{"type": "minecraft:crafting_shaped", "pattern": ["GG", "GG"], "key": {"G": {"item": "unit_operations:borosilicate_glass"}}, "result": {"id": "unit_operations:borosilicate_glass_block", "count": 1}}
```

### ind_cast_stone
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "minecraft:basalt"}, {"item": "minecraft:basalt"}, {"item": "minecraft:basalt"}, {"item": "minecraft:basalt"}], "results": [{"id": "unit_operations:cast_stone", "count": 2}]}
```

### ind_crush_carbonatite_talc
```json
{"type": "create:crushing", "ingredients": [{"item": "unit_operations:carbonatite"}], "processing_time": 240, "results": [{"id": "unit_operations:talc_powder", "count": 2}, {"id": "unit_operations:talc_powder", "chance": 0.25}]}
```

### ind_crush_cast_stone_fiber
```json
{"type": "create:crushing", "ingredients": [{"item": "unit_operations:cast_stone"}], "processing_time": 230, "results": [{"id": "unit_operations:basalt_fiber", "count": 2}, {"id": "unit_operations:basalt_fiber", "chance": 0.25}]}
```

### ind_lead_glass
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:lead_ingot"}, {"item": "minecraft:glass"}, {"item": "minecraft:glass"}], "results": [{"id": "unit_operations:lead_glass", "count": 2}]}
```

### ind_talc_block
```json
{"type": "minecraft:crafting_shaped", "pattern": ["TT", "TT"], "key": {"T": {"item": "unit_operations:talc_powder"}}, "result": {"id": "unit_operations:talc", "count": 1}}
```

### leach_residue_disposal
```json
{"type": "create:compacting", "ingredients": [{"item": "unit_operations:leach_residue"}, {"type": "neoforge:single", "amount": 250, "fluid": "minecraft:water"}], "results": [{"id": "minecraft:gravel"}], "processing_time": 80}
```

### low_grade_apatite_wash
```json
{"type": "create:splashing", "ingredients": [{"item": "unit_operations:low_grade_apatite"}], "processing_time": 200, "results": [{"id": "unit_operations:phosphate_rock"}]}
```

### low_grade_borax_wash
```json
{"type": "create:splashing", "ingredients": [{"item": "unit_operations:low_grade_borax"}], "processing_time": 200, "results": [{"id": "unit_operations:borax_dust"}]}
```

### low_grade_cassiterite_wash
```json
{"type": "create:splashing", "ingredients": [{"item": "unit_operations:low_grade_cassiterite"}], "processing_time": 200, "results": [{"id": "unit_operations:crushed_cassiterite"}]}
```

### low_grade_cobalt_wash
```json
{"type": "create:splashing", "ingredients": [{"item": "unit_operations:low_grade_cobalt"}], "processing_time": 200, "results": [{"id": "unit_operations:crushed_cobalt"}]}
```

### low_grade_fluorite_wash
```json
{"type": "create:splashing", "ingredients": [{"item": "unit_operations:low_grade_fluorite"}], "processing_time": 200, "results": [{"id": "unit_operations:fluorite_dust"}]}
```

### low_grade_galena_wash
```json
{"type": "create:splashing", "ingredients": [{"item": "unit_operations:low_grade_galena"}], "processing_time": 200, "results": [{"id": "unit_operations:crushed_galena"}]}
```

### low_grade_ilmenite_wash
```json
{"type": "create:splashing", "ingredients": [{"item": "unit_operations:low_grade_ilmenite"}], "processing_time": 200, "results": [{"id": "unit_operations:crushed_ilmenite"}]}
```

### low_grade_manganese_wash
```json
{"type": "create:splashing", "ingredients": [{"item": "unit_operations:low_grade_manganese"}], "processing_time": 200, "results": [{"id": "unit_operations:crushed_manganese"}]}
```

### low_grade_molybdenite_wash
```json
{"type": "create:splashing", "ingredients": [{"item": "unit_operations:low_grade_molybdenite"}], "processing_time": 200, "results": [{"id": "unit_operations:crushed_molybdenite"}]}
```

### low_grade_nickel_wash
```json
{"type": "create:splashing", "ingredients": [{"item": "unit_operations:low_grade_nickel"}], "processing_time": 200, "results": [{"id": "unit_operations:crushed_nickel"}]}
```

### low_grade_pyrite_wash
```json
{"type": "create:splashing", "ingredients": [{"item": "unit_operations:low_grade_pyrite"}], "processing_time": 200, "results": [{"id": "unit_operations:crushed_pyrite"}]}
```

### low_grade_wolframite_wash
```json
{"type": "create:splashing", "ingredients": [{"item": "unit_operations:low_grade_wolframite"}], "processing_time": 200, "results": [{"id": "unit_operations:crushed_wolframite"}]}
```

### metal_molybdenum_ingot
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:molybdenum_powder"}, {"item": "unit_operations:molybdenum_powder"}], "results": [{"id": "unit_operations:molybdenum_ingot"}]}
```

### metal_molybdenum_oxide
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:molybdenum_concentrate"}, {"type": "neoforge:single", "amount": 1000, "fluid": "unit_operations:oxygen"}], "results": [{"id": "unit_operations:molybdenum_oxide"}, {"id": "unit_operations:sulfur_dioxide", "amount": 1000}]}
```

### metal_molybdenum_powder
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:molybdenum_oxide"}, {"type": "neoforge:single", "amount": 1000, "fluid": "unit_operations:hydrogen"}], "results": [{"id": "unit_operations:molybdenum_powder"}, {"id": "minecraft:water", "amount": 1000}]}
```

### metal_titanium_ingot
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:titanium_sponge"}, {"item": "unit_operations:titanium_sponge"}], "results": [{"id": "unit_operations:titanium_ingot"}]}
```

### metal_titanium_sponge
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:titanium_dioxide"}, {"item": "minecraft:coal"}], "results": [{"id": "unit_operations:titanium_sponge"}]}
```

### metal_tungsten_ingot
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:tungsten_powder"}, {"item": "unit_operations:tungsten_powder"}], "results": [{"id": "unit_operations:tungsten_ingot"}]}
```

### metal_tungsten_oxide
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:tungsten_concentrate"}, {"type": "neoforge:single", "amount": 500, "fluid": "unit_operations:sodium_hydroxide_solution"}], "results": [{"id": "unit_operations:tungsten_oxide"}]}
```

### metal_tungsten_powder
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:tungsten_oxide"}, {"type": "neoforge:single", "amount": 1000, "fluid": "unit_operations:hydrogen"}], "results": [{"id": "unit_operations:tungsten_powder"}, {"id": "minecraft:water", "amount": 1000}]}
```

### molten_salt
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:salt"}, {"item": "unit_operations:salt"}], "results": [{"id": "unit_operations:molten_salt", "amount": 1000}], "processing_time": 120}
```

### ore_apatite_crush
```json
{"type": "create:crushing", "ingredients": [{"tag": "c:ores/phosphorus"}], "processing_time": 230, "results": [{"id": "unit_operations:phosphate_rock", "count": 2}, {"id": "unit_operations:fluorite_dust", "chance": 0.15}, {"id": "unit_operations:phosphate_rock", "chance": 0.5}]}
```

### ore_borax_crush
```json
{"type": "create:crushing", "ingredients": [{"tag": "c:ores/boron"}], "processing_time": 230, "results": [{"id": "unit_operations:borax_dust", "count": 2}, {"id": "unit_operations:borax_dust", "chance": 0.5}]}
```

### ore_cassiterite_crush
```json
{"type": "create:crushing", "ingredients": [{"tag": "c:ores/tin"}], "processing_time": 240, "results": [{"id": "unit_operations:crushed_cassiterite"}, {"id": "unit_operations:crushed_cassiterite", "chance": 1.0}]}
```

### ore_cassiterite_smelt
```json
{"type": "minecraft:blasting", "category": "misc", "cookingtime": 100, "experience": 0.1, "ingredient": {"tag": "c:raw_materials/tin"}, "result": {"id": "unit_operations:tin_ingot", "count": 1}}
```

### ore_cassiterite_wash
```json
{"type": "create:splashing", "ingredients": [{"tag": "c:raw_materials/tin"}], "processing_time": 200, "results": [{"id": "unit_operations:tin_nugget", "count": 9}, {"id": "minecraft:quartz", "chance": 0.75}]}
```

### ore_cobalt_crush
```json
{"type": "create:crushing", "ingredients": [{"tag": "c:ores/cobalt"}], "processing_time": 240, "results": [{"id": "unit_operations:crushed_cobalt"}, {"id": "unit_operations:crushed_cobalt", "chance": 1.0}]}
```

### ore_cobalt_smelt
```json
{"type": "minecraft:blasting", "category": "misc", "cookingtime": 130, "experience": 0.1, "ingredient": {"tag": "c:raw_materials/cobalt"}, "result": {"id": "unit_operations:cobalt_ingot", "count": 1}}
```

### ore_cobalt_to_ingot
```json
{"type": "minecraft:crafting_shaped", "pattern": ["###", "###", "###"], "key": {"#": {"tag": "c:nuggets/cobalt"}}, "result": {"id": "unit_operations:cobalt_ingot", "count": 1}}
```

### ore_cobalt_wash
```json
{"type": "create:splashing", "ingredients": [{"tag": "c:raw_materials/cobalt"}], "processing_time": 200, "results": [{"id": "unit_operations:cobalt_nugget", "count": 9}]}
```

### ore_fluorite_crush
```json
{"type": "create:crushing", "ingredients": [{"tag": "c:ores/fluorite"}], "processing_time": 230, "results": [{"id": "unit_operations:fluorite_dust", "count": 2}, {"id": "minecraft:calcite", "chance": 0.25}, {"id": "unit_operations:fluorite_dust", "chance": 0.5}]}
```

### ore_fluorite_glass
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"tag": "c:dusts/fluorite"}, {"item": "minecraft:quartz"}, {"item": "minecraft:calcite"}], "results": [{"id": "minecraft:glass", "count": 1}]}
```

### ore_galena_crush
```json
{"type": "create:crushing", "ingredients": [{"tag": "c:ores/lead"}], "processing_time": 240, "results": [{"id": "unit_operations:crushed_galena"}, {"id": "unit_operations:crushed_galena", "chance": 1.0}]}
```

### ore_galena_smelt
```json
{"type": "minecraft:blasting", "category": "misc", "cookingtime": 110, "experience": 0.1, "ingredient": {"tag": "c:raw_materials/lead"}, "result": {"id": "unit_operations:lead_ingot", "count": 1}}
```

### ore_galena_wash
```json
{"type": "create:splashing", "ingredients": [{"tag": "c:raw_materials/lead"}], "processing_time": 200, "results": [{"id": "unit_operations:lead_nugget", "count": 9}, {"id": "unit_operations:silver_nugget", "chance": 0.15}]}
```

### ore_ilmenite_crush
```json
{"type": "create:crushing", "ingredients": [{"tag": "c:ores/titanium"}], "processing_time": 240, "results": [{"id": "unit_operations:crushed_ilmenite"}, {"id": "unit_operations:crushed_ilmenite", "chance": 1.0}]}
```

### ore_ilmenite_roast
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"tag": "c:raw_materials/titanium"}, {"item": "minecraft:coal"}], "results": [{"id": "unit_operations:titanium_dioxide"}, {"id": "minecraft:iron_nugget", "chance": 0.5}]}
```

### ore_lead_to_ingot
```json
{"type": "minecraft:crafting_shaped", "pattern": ["###", "###", "###"], "key": {"#": {"tag": "c:nuggets/lead"}}, "result": {"id": "unit_operations:lead_ingot", "count": 1}}
```

### ore_manganese_crush
```json
{"type": "create:crushing", "ingredients": [{"tag": "c:ores/manganese"}], "processing_time": 240, "results": [{"id": "unit_operations:crushed_manganese"}, {"id": "unit_operations:crushed_manganese", "chance": 1.0}]}
```

### ore_manganese_smelt
```json
{"type": "minecraft:blasting", "category": "misc", "cookingtime": 120, "experience": 0.1, "ingredient": {"tag": "c:raw_materials/manganese"}, "result": {"id": "unit_operations:manganese_ingot", "count": 1}}
```

### ore_manganese_to_ingot
```json
{"type": "minecraft:crafting_shaped", "pattern": ["###", "###", "###"], "key": {"#": {"tag": "c:nuggets/manganese"}}, "result": {"id": "unit_operations:manganese_ingot", "count": 1}}
```

### ore_manganese_wash
```json
{"type": "create:splashing", "ingredients": [{"tag": "c:raw_materials/manganese"}], "processing_time": 200, "results": [{"id": "unit_operations:manganese_nugget", "count": 9}]}
```

### ore_molybdenite_crush
```json
{"type": "create:crushing", "ingredients": [{"tag": "c:ores/molybdenum"}], "processing_time": 240, "results": [{"id": "unit_operations:crushed_molybdenite"}, {"id": "unit_operations:crushed_molybdenite", "chance": 1.0}]}
```

### ore_molybdenite_wash
```json
{"type": "create:splashing", "ingredients": [{"item": "unit_operations:crushed_molybdenite"}], "processing_time": 200, "results": [{"id": "unit_operations:molybdenum_concentrate"}]}
```

### ore_nickel_crush
```json
{"type": "create:crushing", "ingredients": [{"tag": "c:ores/nickel"}], "processing_time": 240, "results": [{"id": "unit_operations:crushed_nickel"}, {"id": "unit_operations:crushed_nickel", "chance": 1.0}]}
```

### ore_nickel_smelt
```json
{"type": "minecraft:blasting", "category": "misc", "cookingtime": 120, "experience": 0.1, "ingredient": {"tag": "c:raw_materials/nickel"}, "result": {"id": "unit_operations:nickel_ingot", "count": 1}}
```

### ore_nickel_to_ingot
```json
{"type": "minecraft:crafting_shaped", "pattern": ["###", "###", "###"], "key": {"#": {"tag": "c:nuggets/nickel"}}, "result": {"id": "unit_operations:nickel_ingot", "count": 1}}
```

### ore_nickel_wash
```json
{"type": "create:splashing", "ingredients": [{"tag": "c:raw_materials/nickel"}], "processing_time": 200, "results": [{"id": "unit_operations:nickel_nugget", "count": 9}]}
```

### ore_pyrite_crush
```json
{"type": "create:crushing", "ingredients": [{"tag": "c:ores/sulfur"}], "processing_time": 240, "results": [{"id": "unit_operations:crushed_pyrite"}, {"id": "unit_operations:crushed_pyrite", "chance": 1.0}]}
```

### ore_pyrite_roast
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"tag": "c:raw_materials/sulfur"}, {"item": "minecraft:coal"}], "results": [{"id": "unit_operations:sulfur_dust"}, {"id": "minecraft:iron_nugget", "chance": 0.5}]}
```

### ore_silver_to_ingot
```json
{"type": "minecraft:crafting_shaped", "pattern": ["###", "###", "###"], "key": {"#": {"tag": "c:nuggets/silver"}}, "result": {"id": "unit_operations:silver_ingot", "count": 1}}
```

### ore_solder_alloy
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"tag": "c:ingots/tin"}, {"tag": "c:ingots/lead"}], "results": [{"id": "unit_operations:solder_ingot", "count": 2}]}
```

### ore_tin_to_ingot
```json
{"type": "minecraft:crafting_shaped", "pattern": ["###", "###", "###"], "key": {"#": {"tag": "c:nuggets/tin"}}, "result": {"id": "unit_operations:tin_ingot", "count": 1}}
```

### ore_wolframite_crush
```json
{"type": "create:crushing", "ingredients": [{"tag": "c:ores/tungsten"}], "processing_time": 240, "results": [{"id": "unit_operations:crushed_wolframite"}, {"id": "unit_operations:crushed_wolframite", "chance": 1.0}]}
```

### ore_wolframite_wash
```json
{"type": "create:splashing", "ingredients": [{"item": "unit_operations:crushed_wolframite"}], "processing_time": 200, "results": [{"id": "unit_operations:tungsten_concentrate"}, {"id": "minecraft:quartz", "chance": 0.25}]}
```

### p507_regen
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:spent_extractant"}, {"item": "unit_operations:spent_extractant"}, {"type": "neoforge:single", "amount": 250, "fluid": "unit_operations:sodium_hydroxide_solution"}], "results": [{"id": "unit_operations:p507_extractant"}], "processing_time": 100}
```

### p507_synthesis
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:phosphorus_trichloride"}, {"item": "unit_operations:ethanol"}, {"item": "unit_operations:ethanol"}, {"item": "unit_operations:benzene"}], "results": [{"id": "unit_operations:p507_extractant"}], "processing_time": 120}
```

### pcl3_synthesis
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:phosphate_rock"}, {"item": "minecraft:coal"}, {"type": "neoforge:single", "amount": 500, "fluid": "unit_operations:chlorine"}], "results": [{"id": "unit_operations:phosphorus_trichloride"}], "processing_time": 160}
```

### precious_concentrate
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:anode_slime"}, {"type": "neoforge:single", "amount": 500, "fluid": "unit_operations:sulfuric_acid"}, {"type": "neoforge:single", "amount": 500, "fluid": "unit_operations:chlorine"}], "results": [{"id": "unit_operations:precious_metal_concentrate"}], "processing_time": 120}
```

### precious_reduce
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:precious_metal_concentrate"}, {"type": "neoforge:single", "amount": 1000, "fluid": "unit_operations:hydrogen"}], "results": [{"id": "unit_operations:platinum_ingot"}, {"id": "unit_operations:palladium_ingot", "chance": 0.5}, {"id": "unit_operations:rhodium_ingot", "chance": 0.15}, {"id": "unit_operations:iridium_ingot", "chance": 0.08}], "processing_time": 160}
```

### proc_iron_slag_recover
```json
{"type": "create:splashing", "ingredients": [{"item": "unit_operations:iron_slag"}], "processing_time": 200, "results": [{"id": "minecraft:iron_nugget", "count": 3}]}
```

### proc_spent_anode_smelt
```json
{"type": "minecraft:blasting", "category": "misc", "ingredient": {"item": "unit_operations:spent_anode"}, "result": {"id": "minecraft:copper_ingot", "count": 1}, "experience": 0.1, "cookingtime": 100}
```

### purify_copper_ingot
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:electrolytic_copper"}, {"item": "unit_operations:electrolytic_copper"}], "results": [{"id": "unit_operations:high_purity_copper_ingot"}]}
```

### purify_copper_leach
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "create:crushed_raw_copper"}, {"type": "neoforge:single", "amount": 500, "fluid": "unit_operations:sulfuric_acid"}, {"type": "neoforge:single", "amount": 500, "fluid": "minecraft:water"}], "results": [{"id": "unit_operations:copper_sulfate_solution", "amount": 1000}]}
```

### purify_iron_ingot
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:sponge_iron"}, {"item": "unit_operations:sponge_iron"}], "results": [{"id": "unit_operations:high_purity_iron_ingot"}]}
```

### purify_iron_sponge
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "create:crushed_raw_iron"}, {"item": "create:crushed_raw_iron"}, {"item": "minecraft:coal"}, {"item": "minecraft:calcite"}], "results": [{"id": "unit_operations:sponge_iron", "count": 2}, {"id": "unit_operations:iron_slag", "chance": 0.5}]}
```

### purify_zinc_ingot
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:zinc_oxide"}, {"item": "minecraft:coal"}], "results": [{"id": "unit_operations:high_purity_zinc_ingot"}]}
```

### purify_zinc_oxide
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "create:crushed_raw_zinc"}, {"type": "neoforge:single", "amount": 1000, "fluid": "unit_operations:oxygen"}], "results": [{"id": "unit_operations:zinc_oxide"}, {"id": "unit_operations:sulfur_dioxide", "amount": 1000}]}
```

### re_bastnasite_acid
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:crushed_bastnasite"}, {"type": "neoforge:single", "amount": 500, "fluid": "unit_operations:sulfuric_acid"}], "results": [{"id": "unit_operations:rare_earth_concentrate"}, {"id": "unit_operations:fluorite_dust", "chance": 0.25}], "processing_time": 100}
```

### re_crush_bastnasite
```json
{"type": "create:crushing", "ingredients": [{"item": "unit_operations:bastnasite"}], "processing_time": 220, "results": [{"id": "unit_operations:crushed_bastnasite"}, {"id": "unit_operations:crushed_bastnasite", "chance": 0.75}]}
```

### re_crush_monazite
```json
{"type": "create:crushing", "ingredients": [{"item": "unit_operations:monazite"}], "processing_time": 220, "results": [{"id": "unit_operations:crushed_monazite"}, {"id": "unit_operations:crushed_monazite", "chance": 0.75}]}
```

### re_extract_load
```json
{"type": "create:mixing", "ingredients": [{"item": "unit_operations:rare_earth_sulfate"}, {"item": "unit_operations:p507_extractant"}, {"type": "neoforge:single", "amount": 250, "fluid": "unit_operations:sodium_hydroxide_solution"}], "results": [{"id": "unit_operations:loaded_extractant"}], "processing_time": 120}
```

### re_extract_load_phosphor
```json
{"type": "create:mixing", "ingredients": [{"item": "unit_operations:rare_earth_sulfate"}, {"item": "unit_operations:p507_extractant"}, {"type": "neoforge:single", "amount": 250, "fluid": "unit_operations:sodium_hydroxide_solution"}], "results": [{"id": "unit_operations:loaded_extractant_phosphor"}], "processing_time": 120}
```

### re_extract_strip
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:loaded_extractant"}, {"type": "neoforge:single", "amount": 500, "fluid": "unit_operations:sulfuric_acid"}], "results": [{"id": "unit_operations:cerium_oxide"}, {"id": "unit_operations:neodymium_oxide", "chance": 0.6}, {"id": "unit_operations:lanthanum_oxide", "chance": 0.5}, {"id": "unit_operations:spent_extractant"}], "processing_time": 120}
```

### re_extract_strip_phosphor
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:loaded_extractant_phosphor"}, {"type": "neoforge:single", "amount": 500, "fluid": "unit_operations:sulfuric_acid"}], "results": [{"id": "unit_operations:rare_earth_phosphor"}, {"id": "unit_operations:spent_extractant"}], "processing_time": 120}
```

### re_filter_press_basin
```json
{"type": "create:compacting", "ingredients": [{"type": "neoforge:single", "amount": 1000, "fluid": "unit_operations:rare_earth_slurry"}, {"item": "unit_operations:filter_cloth"}], "results": [{"id": "unit_operations:rare_earth_filtrate", "amount": 800}, {"id": "unit_operations:filter_cake"}], "processing_time": 160}
```

### re_leach_concentrate
```json
{"type": "create:mixing", "ingredients": [{"item": "unit_operations:rare_earth_concentrate"}, {"type": "neoforge:single", "amount": 1000, "fluid": "minecraft:water"}], "results": [{"id": "unit_operations:rare_earth_slurry", "amount": 1000}], "processing_time": 100}
```

### re_monazite_caustic
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:crushed_monazite"}, {"type": "neoforge:single", "amount": 500, "fluid": "unit_operations:sodium_hydroxide_solution"}], "results": [{"id": "unit_operations:rare_earth_concentrate"}, {"id": "unit_operations:phosphate_rock", "chance": 0.25}], "processing_time": 100}
```

### re_purify_filtrate
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"type": "neoforge:single", "amount": 800, "fluid": "unit_operations:rare_earth_filtrate"}, {"type": "neoforge:single", "amount": 500, "fluid": "unit_operations:sodium_hydroxide_solution"}], "results": [{"id": "unit_operations:iron_slag"}, {"id": "unit_operations:rare_earth_purified", "amount": 800}], "processing_time": 100}
```

### re_sulfate_purified
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"type": "neoforge:single", "amount": 800, "fluid": "unit_operations:rare_earth_purified"}, {"type": "neoforge:single", "amount": 500, "fluid": "unit_operations:sulfuric_acid"}], "results": [{"id": "unit_operations:rare_earth_sulfate"}], "processing_time": 100}
```

### refine_apatite
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:apatite"}, {"fluid": "minecraft:water", "amount": 500}, {"item": "minecraft:calcite"}], "results": [{"id": "unit_operations:refined_apatite"}]}
```

### refine_borax
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:borax"}, {"fluid": "minecraft:water", "amount": 500}, {"item": "minecraft:calcite"}], "results": [{"id": "unit_operations:refined_borax"}]}
```

### refine_cassiterite
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:crushed_cassiterite"}, {"fluid": "minecraft:water", "amount": 500}, {"item": "minecraft:calcite"}], "results": [{"id": "unit_operations:refined_cassiterite"}]}
```

### refine_cobalt
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:crushed_cobalt"}, {"fluid": "minecraft:water", "amount": 500}, {"item": "minecraft:calcite"}], "results": [{"id": "unit_operations:refined_cobalt"}]}
```

### refine_fluorite
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:fluorite"}, {"fluid": "minecraft:water", "amount": 500}, {"item": "minecraft:calcite"}], "results": [{"id": "unit_operations:refined_fluorite"}]}
```

### refine_galena
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:crushed_galena"}, {"fluid": "minecraft:water", "amount": 500}, {"item": "minecraft:calcite"}], "results": [{"id": "unit_operations:refined_galena"}]}
```

### refine_ilmenite
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:crushed_ilmenite"}, {"fluid": "minecraft:water", "amount": 500}, {"item": "minecraft:calcite"}], "results": [{"id": "unit_operations:refined_ilmenite"}]}
```

### refine_manganese
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:crushed_manganese"}, {"fluid": "minecraft:water", "amount": 500}, {"item": "minecraft:calcite"}], "results": [{"id": "unit_operations:refined_manganese"}]}
```

### refine_molybdenite
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:crushed_molybdenite"}, {"fluid": "minecraft:water", "amount": 500}, {"item": "minecraft:calcite"}], "results": [{"id": "unit_operations:refined_molybdenite"}]}
```

### refine_nickel
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:crushed_nickel"}, {"fluid": "minecraft:water", "amount": 500}, {"item": "minecraft:calcite"}], "results": [{"id": "unit_operations:refined_nickel"}]}
```

### refine_pyrite
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:crushed_pyrite"}, {"fluid": "minecraft:water", "amount": 500}, {"item": "minecraft:calcite"}], "results": [{"id": "unit_operations:refined_pyrite"}]}
```

### refine_wolframite
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:crushed_wolframite"}, {"fluid": "minecraft:water", "amount": 500}, {"item": "minecraft:calcite"}], "results": [{"id": "unit_operations:refined_wolframite"}]}
```

### refined_smelt_apatite
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:refined_apatite"}], "results": [{"id": "unit_operations:phosphate_rock", "count": 4}]}
```

### refined_smelt_borax
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:refined_borax"}], "results": [{"id": "unit_operations:borax_dust", "count": 4}]}
```

### refined_smelt_cassiterite
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:refined_cassiterite"}, {"item": "minecraft:coal"}], "results": [{"id": "unit_operations:tin_ingot", "count": 2}, {"id": "unit_operations:smelt_slag_cassiterite"}], "processing_time": 120}
```

### refined_smelt_cobalt
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:refined_cobalt"}, {"item": "minecraft:coal"}], "results": [{"id": "unit_operations:cobalt_ingot", "count": 2}, {"id": "unit_operations:smelt_slag_cobalt"}], "processing_time": 120}
```

### refined_smelt_fluorite
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:refined_fluorite"}], "results": [{"id": "unit_operations:fluorite_dust", "count": 4}]}
```

### refined_smelt_galena
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:refined_galena"}, {"item": "minecraft:coal"}], "results": [{"id": "unit_operations:lead_ingot", "count": 2}, {"id": "unit_operations:smelt_slag_galena"}], "processing_time": 120}
```

### refined_smelt_ilmenite
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:refined_ilmenite"}], "results": [{"id": "unit_operations:titanium_dioxide", "count": 2}]}
```

### refined_smelt_manganese
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:refined_manganese"}, {"item": "minecraft:coal"}], "results": [{"id": "unit_operations:manganese_ingot", "count": 2}, {"id": "unit_operations:smelt_slag_manganese"}], "processing_time": 120}
```

### refined_smelt_molybdenite
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:refined_molybdenite"}], "results": [{"id": "unit_operations:molybdenum_concentrate", "count": 2}]}
```

### refined_smelt_nickel
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:refined_nickel"}, {"item": "minecraft:coal"}], "results": [{"id": "unit_operations:nickel_ingot", "count": 2}, {"id": "unit_operations:smelt_slag_nickel"}], "processing_time": 120}
```

### refined_smelt_pyrite
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:refined_pyrite"}], "results": [{"id": "unit_operations:sulfur_dust", "count": 2}]}
```

### refined_smelt_wolframite
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:refined_wolframite"}], "results": [{"id": "unit_operations:tungsten_concentrate", "count": 2}]}
```

### rock_alumina
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:bauxite_dust"}, {"type": "neoforge:single", "amount": 500, "fluid": "unit_operations:sodium_hydroxide_solution"}], "results": [{"id": "unit_operations:alumina"}]}
```

### rock_crush_bauxite
```json
{"type": "create:crushing", "ingredients": [{"item": "unit_operations:bauxite"}], "processing_time": 250, "results": [{"id": "unit_operations:bauxite_dust", "count": 2}, {"id": "minecraft:iron_nugget", "chance": 0.1}]}
```

### rock_crush_graphite_schist
```json
{"type": "create:crushing", "ingredients": [{"item": "unit_operations:graphite_schist"}], "processing_time": 240, "results": [{"id": "unit_operations:graphite_powder", "count": 2}, {"id": "minecraft:coal", "chance": 0.25}]}
```

### rock_crush_halite
```json
{"type": "create:crushing", "ingredients": [{"item": "unit_operations:halite"}], "processing_time": 210, "results": [{"id": "unit_operations:salt", "count": 3}, {"id": "unit_operations:salt", "chance": 0.25}]}
```

### rock_crush_kaolin
```json
{"type": "create:crushing", "ingredients": [{"item": "unit_operations:kaolin"}], "processing_time": 200, "results": [{"id": "unit_operations:refractory_clay", "count": 2}, {"id": "minecraft:clay_ball", "chance": 0.25}]}
```

### rock_crush_quartzite
```json
{"type": "create:crushing", "ingredients": [{"item": "unit_operations:quartzite"}], "processing_time": 220, "results": [{"id": "minecraft:quartz", "count": 2}, {"id": "unit_operations:quartz_dust", "chance": 0.5}]}
```

### rock_graphite_electrode
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:graphite_powder"}, {"item": "unit_operations:graphite_powder"}, {"item": "unit_operations:refractory_clay"}], "results": [{"id": "unit_operations:graphite_electrode", "count": 1}]}
```

### rock_salt_solution
```json
{"type": "create:mixing", "ingredients": [{"item": "unit_operations:salt"}, {"type": "neoforge:single", "amount": 1000, "fluid": "minecraft:water"}], "results": [{"id": "unit_operations:sodium_chloride_solution", "amount": 1000}]}
```

### slag_recover_a_cassiterite
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:smelt_slag_cassiterite"}, {"type": "neoforge:single", "amount": 500, "fluid": "unit_operations:sulfuric_acid"}, {"item": "minecraft:coal"}], "results": [{"id": "unit_operations:tin_ingot"}, {"id": "unit_operations:leach_residue"}], "processing_time": 160}
```

### slag_recover_a_cobalt
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:smelt_slag_cobalt"}, {"type": "neoforge:single", "amount": 500, "fluid": "unit_operations:sulfuric_acid"}, {"item": "minecraft:coal"}], "results": [{"id": "unit_operations:cobalt_ingot"}, {"id": "unit_operations:leach_residue"}], "processing_time": 160}
```

### slag_recover_a_galena
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:smelt_slag_galena"}, {"type": "neoforge:single", "amount": 500, "fluid": "unit_operations:sulfuric_acid"}, {"item": "minecraft:coal"}], "results": [{"id": "unit_operations:lead_ingot"}, {"id": "unit_operations:leach_residue"}], "processing_time": 160}
```

### slag_recover_a_manganese
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:smelt_slag_manganese"}, {"type": "neoforge:single", "amount": 500, "fluid": "unit_operations:sulfuric_acid"}, {"item": "minecraft:coal"}], "results": [{"id": "unit_operations:manganese_ingot"}, {"id": "unit_operations:leach_residue"}], "processing_time": 160}
```

### slag_recover_a_nickel
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:smelt_slag_nickel"}, {"type": "neoforge:single", "amount": 500, "fluid": "unit_operations:sulfuric_acid"}, {"item": "minecraft:coal"}], "results": [{"id": "unit_operations:nickel_ingot"}, {"id": "unit_operations:leach_residue"}], "processing_time": 160}
```

### sort_stone_grit
```json
{"type": "unit_operations:sorting", "input": {"item": "unit_operations:stone_grit"}, "processing_time": 60, "results": [{"id": "unit_operations:tailings", "count": 1, "chance": 1.0}, {"id": "unit_operations:low_grade_cassiterite", "count": 1, "chance": 0.0010101}, {"id": "unit_operations:low_grade_galena", "count": 1, "chance": 0.0010101}, {"id": "unit_operations:low_grade_fluorite", "count": 1, "chance": 0.0010101}, {"id": "unit_operations:low_grade_pyrite", "count": 1, "chance": 0.0010101}, {"id": "unit_operations:low_grade_borax", "count": 1, "chance": 0.0010101}, {"id": "unit_operations:low_grade_apatite", "count": 1, "chance": 0.0010101}, {"id": "unit_operations:low_grade_nickel", "count": 1, "chance": 0.0010101}, {"id": "unit_operations:low_grade_wolframite", "count": 1, "chance": 0.000303}, {"id": "unit_operations:low_grade_ilmenite", "count": 1, "chance": 0.0010101}, {"id": "unit_operations:low_grade_manganese", "count": 1, "chance": 0.0010101}, {"id": "unit_operations:low_grade_cobalt", "count": 1, "chance": 0.000303}, {"id": "unit_operations:low_grade_molybdenite", "count": 1, "chance": 0.000303}]}
```

### tailings_to_gravel
```json
{"type": "create:compacting", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:tailings"}], "results": [{"id": "minecraft:gravel"}]}
```


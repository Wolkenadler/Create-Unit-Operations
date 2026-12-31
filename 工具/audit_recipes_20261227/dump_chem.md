### chem_boric_acid
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:borax_dust"}, {"item": "unit_operations:borax_dust"}, {"type": "neoforge:single", "amount": 500, "fluid": "unit_operations:sulfuric_acid"}], "results": [{"id": "unit_operations:boric_acid", "count": 2}]}
```

### chem_hydrofluoric_acid
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:fluorite_dust"}, {"item": "unit_operations:fluorite_dust"}, {"type": "neoforge:single", "amount": 500, "fluid": "unit_operations:sulfuric_acid"}], "results": [{"id": "unit_operations:hydrofluoric_acid", "amount": 1000}, {"id": "unit_operations:gypsum"}]}
```

### chem_phosphoric_acid
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:phosphate_rock"}, {"item": "unit_operations:phosphate_rock"}, {"type": "neoforge:single", "amount": 500, "fluid": "unit_operations:sulfuric_acid"}], "results": [{"id": "unit_operations:phosphoric_acid", "amount": 1000}, {"id": "unit_operations:gypsum"}]}
```

### chem_pool_boric_acid
```json
{"type": "unit_operations:chemistry_pool", "item_inputs": [{"ingredient": {"item": "unit_operations:borax_dust"}, "count": 2}], "fluid_inputs": [{"fluid": "unit_operations:sulfuric_acid", "amount": 500}], "item_outputs": [{"id": "unit_operations:boric_acid", "count": 2, "chance": 1.0}], "processing_time": 100, "fe_per_tick": 0, "min_rpm": 0.0, "stress": 0.0, "heat_requirement": "heated"}
```

### chem_pool_filter_cake_recover
```json
{"type": "unit_operations:chemistry_pool", "item_inputs": [{"ingredient": {"item": "unit_operations:filter_cake"}, "count": 1}], "fluid_inputs": [{"fluid": "minecraft:water", "amount": 250}], "item_outputs": [{"id": "unit_operations:gypsum", "count": 1, "chance": 1.0}, {"id": "unit_operations:phosphate_rock", "count": 1, "chance": 0.25}], "processing_time": 100, "heat_requirement": "heated"}
```

### chem_pool_sulfur_dioxide
```json
{"type": "unit_operations:chemistry_pool", "item_inputs": [{"ingredient": {"item": "unit_operations:sulfur_dust"}, "count": 1}], "gas_inputs": [{"fluid": "unit_operations:oxygen", "amount": 1000}], "gas_outputs": [{"fluid": "unit_operations:sulfur_dioxide", "amount": 1000}], "processing_time": 100, "heat_requirement": "heated"}
```

### chem_pool_sulfuric_acid
```json
{"type": "unit_operations:chemistry_pool", "gas_inputs": [{"fluid": "unit_operations:sulfur_trioxide", "amount": 1000}], "fluid_inputs": [{"fluid": "minecraft:water", "amount": 1000}], "fluid_outputs": [{"fluid": "unit_operations:sulfuric_acid", "amount": 1000}], "processing_time": 100}
```

### chem_sulfur_dioxide
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:sulfur_dust"}, {"type": "neoforge:single", "amount": 1000, "fluid": "unit_operations:oxygen"}], "results": [{"id": "unit_operations:sulfur_dioxide", "amount": 1000}]}
```

### chem_sulfur_trioxide
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"type": "neoforge:single", "amount": 1000, "fluid": "unit_operations:sulfur_dioxide"}, {"type": "neoforge:single", "amount": 500, "fluid": "unit_operations:oxygen"}], "results": [{"id": "unit_operations:sulfur_trioxide", "amount": 1000}]}
```

### chem_sulfuric_acid
```json
{"type": "create:mixing", "ingredients": [{"type": "neoforge:single", "amount": 1000, "fluid": "unit_operations:sulfur_trioxide"}, {"type": "neoforge:single", "amount": 1000, "fluid": "minecraft:water"}], "results": [{"id": "unit_operations:sulfuric_acid", "amount": 1000}]}
```

### chlor_alkali
```json
{"type": "unit_operations:electrolysis_gas", "electrodes": {"anode": {"tag": "unit_operations:anode"}, "cathode": {"tag": "unit_operations:cathode"}}, "electrolyte": {"fluid": "unit_operations:sodium_chloride_solution"}, "electrolyte_amount": 250, "anode_gas": "unit_operations:chlorine", "anode_gas_amount": 500, "cathode_gas": "unit_operations:hydrogen", "cathode_gas_amount": 500, "byproduct": "unit_operations:sodium_hydroxide_solution", "byproduct_amount": 250, "processing_time": 100, "fe_per_tick": 64}
```

### electrolysis_water
```json
{"type": "unit_operations:electrolysis_gas", "electrodes": {"anode": {"tag": "unit_operations:anode"}, "cathode": {"tag": "unit_operations:cathode"}}, "electrolyte": {"fluid": "minecraft:water"}, "electrolyte_amount": 250, "anode_gas": "unit_operations:oxygen", "anode_gas_amount": 250, "cathode_gas": "unit_operations:hydrogen", "cathode_gas_amount": 500, "processing_time": 100, "fe_per_tick": 64}
```

### electrolytic_copper
```json
{"type": "unit_operations:electrolysis_refining", "anode": {"item": "unit_operations:copper_anode"}, "anode_count": 1, "cathode": {"tag": "unit_operations:cathode"}, "electrolyte": {"fluid": "unit_operations:copper_sulfate_solution"}, "electrolyte_amount": 250, "products": {"deposit": {"id": "unit_operations:electrolytic_copper", "count": 3}, "spent_anode": {"id": "unit_operations:spent_anode", "count": 1}, "anode_slime": {"id": "unit_operations:anode_slime", "count": 1}}, "processing_time": 100, "fe_per_tick": 64}
```

### electrolytic_neodymium
```json
{"type": "unit_operations:electrolysis_refining", "heat_requirement": "heated", "anode": {"item": "unit_operations:neodymium_oxide"}, "anode_count": 1, "cathode": {"tag": "unit_operations:cathode"}, "electrolyte": {"fluid": "unit_operations:molten_salt"}, "electrolyte_amount": 250, "products": {"deposit": {"id": "unit_operations:neodymium_metal", "count": 3}, "spent_anode": {"id": "unit_operations:iron_slag", "count": 1}, "anode_slime": {"id": "unit_operations:iron_slag", "count": 1}}, "processing_time": 100, "fe_per_tick": 64}
```

### filter_cake_recover
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:filter_cake"}, {"type": "neoforge:single", "amount": 250, "fluid": "minecraft:water"}], "results": [{"id": "unit_operations:gypsum"}, {"id": "unit_operations:phosphate_rock", "chance": 0.25}], "processing_time": 100}
```

### gas_air_collect
```json
{"type": "unit_operations:machine_recipe", "machine": "atmosphere_collector", "inputs": {}, "outputs": {"gases": [{"gas": "unit_operations:mixed_gas", "amount": 4000, "comp": {"nitrogen": 780, "oxygen": 210, "argon": 9, "carbon_dioxide": 1}}]}, "ticks": 160, "fe": 2400, "stress": 32, "heat": "—"}
```

### gas_air_liquefy
```json
{"type": "unit_operations:machine_recipe", "machine": "cryo_air_tower", "inputs": {}, "outputs": {"gases": [{"gas": "unit_operations:mixed_gas", "amount": 4000, "comp": {"nitrogen": 780, "oxygen": 210, "argon": 9, "carbon_dioxide": 1}}]}, "ticks": 200, "fe": 4000, "stress": 64, "heat": "—"}
```

### gas_chem_claus
```json
{"type": "unit_operations:chemistry_pool", "gas_inputs": [{"fluid": "unit_operations:hydrogen_sulfide", "amount": 500}, {"fluid": "unit_operations:sulfur_dioxide", "amount": 250}], "item_outputs": [{"id": "unit_operations:sulfur_dust", "count": 1, "chance": 1.0}], "processing_time": 60, "fe_per_tick": 27, "min_rpm": 0.0, "stress": 0.0, "heat_requirement": "heated"}
```

### gas_chem_co2_methanol
```json
{"type": "unit_operations:chemistry_pool", "gas_inputs": [{"fluid": "unit_operations:mixed_gas", "amount": 4000, "comp": {"carbon_dioxide": 250, "hydrogen": 750}}], "item_outputs": [{"id": "unit_operations:methanol", "count": 1, "chance": 1.0}], "fluid_outputs": [{"fluid": "minecraft:water", "amount": 1000}], "processing_time": 120, "fe_per_tick": 80, "min_rpm": 0.0, "stress": 32.0, "heat_requirement": "superheated"}
```

### gas_chem_h2s
```json
{"type": "unit_operations:chemistry_pool", "item_inputs": [{"ingredient": {"item": "unit_operations:sulfur_dust"}, "count": 1}], "gas_inputs": [{"fluid": "unit_operations:hydrogen", "amount": 1000}], "gas_outputs": [{"fluid": "unit_operations:hydrogen_sulfide", "amount": 1000}], "processing_time": 60, "fe_per_tick": 40, "min_rpm": 0.0, "stress": 0.0, "heat_requirement": "heated"}
```

### gas_chem_hcl
```json
{"type": "unit_operations:chemistry_pool", "gas_inputs": [{"fluid": "unit_operations:mixed_gas", "amount": 1000, "comp": {"hydrogen": 500, "chlorine": 500}}], "gas_outputs": [{"fluid": "unit_operations:hydrogen_chloride", "amount": 1000}], "processing_time": 40, "fe_per_tick": 20, "min_rpm": 0.0, "stress": 0.0, "heat_requirement": "heated"}
```

### gas_chem_mond_iron
```json
{"type": "unit_operations:chemistry_pool", "item_inputs": [{"ingredient": {"item": "unit_operations:sponge_iron"}, "count": 2}], "gas_inputs": [{"fluid": "unit_operations:carbon_monoxide", "amount": 1000}], "item_outputs": [{"id": "unit_operations:high_purity_iron_ingot", "count": 1, "chance": 1.0}], "gas_outputs": [{"fluid": "unit_operations:mixed_gas", "amount": 1000, "comp": {"carbon_monoxide": 800, "carbon_dioxide": 200}}], "processing_time": 100, "fe_per_tick": 48, "min_rpm": 0.0, "stress": 0.0, "heat_requirement": "heated"}
```

### gas_chem_nh3_oxidation
```json
{"type": "unit_operations:chemistry_pool", "gas_inputs": [{"fluid": "unit_operations:ammonia", "amount": 400}, {"fluid": "unit_operations:oxygen", "amount": 500}], "gas_outputs": [{"fluid": "unit_operations:nitric_oxide", "amount": 400}], "processing_time": 60, "fe_per_tick": 100, "min_rpm": 0.0, "stress": 0.0, "heat_requirement": "superheated"}
```

### gas_chem_nitric_acid
```json
{"type": "unit_operations:chemistry_pool", "fluid_inputs": [{"fluid": "minecraft:water", "amount": 500}], "gas_inputs": [{"fluid": "unit_operations:nitrogen_dioxide", "amount": 1500}], "fluid_outputs": [{"fluid": "unit_operations:nitric_acid", "amount": 1000}], "gas_outputs": [{"fluid": "unit_operations:nitric_oxide", "amount": 500}], "processing_time": 80, "fe_per_tick": 40, "min_rpm": 0.0, "stress": 0.0}
```

### gas_chem_nitric_oxidize
```json
{"type": "unit_operations:chemistry_pool", "item_inputs": [{"ingredient": {"item": "unit_operations:clean_wafer"}, "count": 1}], "fluid_inputs": [{"fluid": "unit_operations:nitric_acid", "amount": 500}], "item_outputs": [{"id": "unit_operations:oxidized_wafer", "count": 1, "chance": 1.0}], "gas_outputs": [{"fluid": "unit_operations:nitric_oxide", "amount": 200}], "processing_time": 60, "fe_per_tick": 40, "min_rpm": 0.0, "stress": 0.0, "heat_requirement": "heated"}
```

### gas_chem_no_oxidation
```json
{"type": "unit_operations:chemistry_pool", "gas_inputs": [{"fluid": "unit_operations:nitric_oxide", "amount": 400}, {"fluid": "unit_operations:oxygen", "amount": 200}], "gas_outputs": [{"fluid": "unit_operations:nitrogen_dioxide", "amount": 400}], "processing_time": 40, "fe_per_tick": 30, "min_rpm": 0.0, "stress": 0.0}
```

### gas_chem_ozone_so2
```json
{"type": "unit_operations:chemistry_pool", "gas_inputs": [{"fluid": "unit_operations:sulfur_dioxide", "amount": 1000}, {"fluid": "unit_operations:ozone", "amount": 1000}], "gas_outputs": [{"fluid": "unit_operations:sulfur_trioxide", "amount": 1000}, {"fluid": "unit_operations:oxygen", "amount": 1000}], "processing_time": 40, "fe_per_tick": 30, "min_rpm": 0.0, "stress": 0.0, "heat_requirement": "heated"}
```

### gas_chem_sih4
```json
{"type": "unit_operations:chemistry_pool", "gas_inputs": [{"fluid": "unit_operations:trichlorosilane", "amount": 1000}, {"fluid": "unit_operations:hydrogen", "amount": 3000}], "gas_outputs": [{"fluid": "unit_operations:silane", "amount": 1000}, {"fluid": "unit_operations:hydrogen_chloride", "amount": 3000}], "processing_time": 80, "fe_per_tick": 60, "min_rpm": 0.0, "stress": 0.0, "heat_requirement": "heated"}
```

### gas_chem_sihcl3
```json
{"type": "unit_operations:chemistry_pool", "item_inputs": [{"ingredient": {"item": "unit_operations:silicon_ingot"}, "count": 1}], "gas_inputs": [{"fluid": "unit_operations:hydrogen_chloride", "amount": 3000}], "gas_outputs": [{"fluid": "unit_operations:trichlorosilane", "amount": 1000}, {"fluid": "unit_operations:hydrogen", "amount": 1000}], "processing_time": 100, "fe_per_tick": 60, "min_rpm": 0.0, "stress": 0.0, "heat_requirement": "heated"}
```

### gas_cvd_siemens_polysilicon
```json
{"type": "unit_operations:machine_recipe", "machine": "cvd_furnace", "inputs": {"gases": [{"gas": "unit_operations:trichlorosilane", "amount": 1000}, {"gas": "unit_operations:hydrogen", "amount": 1000}]}, "outputs": {"items": [{"id": "unit_operations:purified_silicon_ingot", "count": 1}], "gases": [{"gas": "unit_operations:hydrogen_chloride", "amount": 3000}]}, "ticks": 400, "fe": 60000, "stress": 32, "heat": "高温"}
```

### gas_cvd_silane_polysilicon
```json
{"type": "unit_operations:machine_recipe", "machine": "cvd_furnace", "inputs": {"gases": [{"gas": "unit_operations:silane", "amount": 1000}]}, "outputs": {"items": [{"id": "unit_operations:purified_silicon_ingot", "count": 1}], "gases": [{"gas": "unit_operations:hydrogen", "amount": 1000}]}, "ticks": 300, "fe": 36000, "stress": 32, "heat": "加热"}
```

### gas_cvd_sin_passivation
```json
{"type": "unit_operations:machine_recipe", "machine": "cvd_furnace", "inputs": {"items": [{"tag": "unit_operations:patterned_wafers", "count": 1}], "gases": [{"gas": "unit_operations:mixed_gas", "amount": 1000, "comp": {"silane": 250, "ammonia": 750}}]}, "outputs": {"items": [{"id": "unit_operations:passivated_wafer", "count": 1}], "gases": [{"gas": "unit_operations:hydrogen", "amount": 500}]}, "ticks": 120, "fe": 14400, "stress": 32, "heat": "加热"}
```

### gas_cvd_sio2_film
```json
{"type": "unit_operations:machine_recipe", "machine": "cvd_furnace", "inputs": {"items": [{"item": "unit_operations:clean_wafer", "count": 1}], "gases": [{"gas": "unit_operations:mixed_gas", "amount": 1000, "comp": {"silane": 500, "oxygen": 500}}]}, "outputs": {"items": [{"id": "unit_operations:oxidized_wafer", "count": 1}], "gases": [{"gas": "unit_operations:hydrogen", "amount": 1000}]}, "ticks": 100, "fe": 12000, "stress": 32, "heat": "加热"}
```

### gas_gen_ozone
```json
{"type": "unit_operations:machine_recipe", "machine": "ozone_generator", "inputs": {"gases": [{"gas": "unit_operations:oxygen", "amount": 1500}]}, "outputs": {"gases": [{"gas": "unit_operations:ozone", "amount": 1000}]}, "ticks": 60, "fe": 12000, "stress": 32, "heat": "—"}
```

### gas_mix_ammonia_feed
```json
{"type": "unit_operations:machine_recipe", "machine": "gas_mixer", "inputs": {"items": [{"item": "unit_operations:gas_bottle", "count": 1, "bottle_fluid": "unit_operations:nitrogen"}, {"item": "unit_operations:gas_bottle", "count": 3, "bottle_fluid": "unit_operations:hydrogen"}]}, "outputs": {"gases": [{"gas": "unit_operations:mixed_gas", "amount": 4000, "comp": {"nitrogen": 250, "hydrogen": 750}}]}, "ticks": 20, "fe": 400, "stress": 0, "heat": "—"}
```

### gas_mix_co2_h2
```json
{"type": "unit_operations:machine_recipe", "machine": "gas_mixer", "inputs": {"items": [{"item": "unit_operations:gas_bottle", "count": 1, "bottle_fluid": "unit_operations:carbon_dioxide"}, {"item": "unit_operations:gas_bottle", "count": 3, "bottle_fluid": "unit_operations:hydrogen"}]}, "outputs": {"gases": [{"gas": "unit_operations:mixed_gas", "amount": 4000, "comp": {"carbon_dioxide": 250, "hydrogen": 750}}]}, "ticks": 20, "fe": 400, "stress": 0, "heat": "—"}
```

### gas_mix_sin_precursor
```json
{"type": "unit_operations:machine_recipe", "machine": "gas_mixer", "inputs": {"items": [{"item": "unit_operations:gas_bottle", "count": 1, "bottle_fluid": "unit_operations:silane"}, {"item": "unit_operations:gas_bottle", "count": 3, "bottle_fluid": "unit_operations:ammonia"}]}, "outputs": {"gases": [{"gas": "unit_operations:mixed_gas", "amount": 4000, "comp": {"silane": 250, "ammonia": 750}}]}, "ticks": 20, "fe": 400, "stress": 0, "heat": "—"}
```

### gas_mix_sio2_precursor
```json
{"type": "unit_operations:machine_recipe", "machine": "gas_mixer", "inputs": {"items": [{"item": "unit_operations:gas_bottle", "count": 1, "bottle_fluid": "unit_operations:silane"}, {"item": "unit_operations:gas_bottle", "count": 1, "bottle_fluid": "unit_operations:oxygen"}]}, "outputs": {"gases": [{"gas": "unit_operations:mixed_gas", "amount": 2000, "comp": {"silane": 500, "oxygen": 500}}]}, "ticks": 20, "fe": 400, "stress": 0, "heat": "—"}
```

### gas_mix_syngas_h2_co
```json
{"type": "unit_operations:machine_recipe", "machine": "gas_mixer", "inputs": {"items": [{"item": "unit_operations:gas_bottle", "count": 1, "bottle_fluid": "unit_operations:carbon_monoxide"}, {"item": "unit_operations:gas_bottle", "count": 2, "bottle_fluid": "unit_operations:hydrogen"}]}, "outputs": {"gases": [{"gas": "unit_operations:mixed_gas", "amount": 3000, "comp": {"carbon_monoxide": 333, "hydrogen": 667}}]}, "ticks": 20, "fe": 400, "stress": 0, "heat": "—"}
```

### gas_reform_boil_steam
```json
{"type": "unit_operations:machine_recipe", "machine": "steam_reformer", "inputs": {"fluids": [{"fluid": "minecraft:water", "amount": 1000}]}, "outputs": {"gases": [{"gas": "unit_operations:steam", "amount": 1000}]}, "ticks": 60, "fe": 2040, "stress": 0, "heat": "加热"}
```

### gas_reform_coal_gasify
```json
{"type": "unit_operations:machine_recipe", "machine": "steam_reformer", "inputs": {"items": [{"tag": "minecraft:coals", "count": 1}], "gases": [{"gas": "unit_operations:steam", "amount": 1000}]}, "outputs": {"gases": [{"gas": "unit_operations:carbon_monoxide", "amount": 500}, {"gas": "unit_operations:hydrogen", "amount": 500}]}, "ticks": 120, "fe": 4800, "stress": 32, "heat": "高温"}
```

### gas_reform_partial_ox
```json
{"type": "unit_operations:machine_recipe", "machine": "steam_reformer", "inputs": {"items": [{"tag": "minecraft:coals", "count": 1}], "gases": [{"gas": "unit_operations:oxygen", "amount": 500}]}, "outputs": {"gases": [{"gas": "unit_operations:carbon_monoxide", "amount": 1000}]}, "ticks": 80, "fe": 3200, "stress": 32, "heat": "高温"}
```

### gas_reform_wgs_shift
```json
{"type": "unit_operations:machine_recipe", "machine": "steam_reformer", "inputs": {"gases": [{"gas": "unit_operations:carbon_monoxide", "amount": 1000}, {"gas": "unit_operations:steam", "amount": 1000}]}, "outputs": {"gases": [{"gas": "unit_operations:carbon_dioxide", "amount": 1000}, {"gas": "unit_operations:hydrogen", "amount": 1000}]}, "ticks": 80, "fe": 3200, "stress": 0, "heat": "加热"}
```

### gas_syn_ammonia
```json
{"type": "unit_operations:machine_recipe", "machine": "ammonia_synthesis_tower", "inputs": {"gases": [{"gas": "unit_operations:nitrogen", "amount": 500}, {"gas": "unit_operations:hydrogen", "amount": 1500}]}, "outputs": {"gases": [{"gas": "unit_operations:ammonia", "amount": 1000}]}, "ticks": 200, "fe": 20000, "stress": 96, "heat": "加热"}
```

### magnetic_press_ndfeb
```json
{"type": "unit_operations:magnetic_press", "input": {"item": "unit_operations:ndfeb_powder"}, "input_count": 1, "result": {"id": "unit_operations:ndfeb_green_compact", "count": 1}, "processing_time": 60, "min_rpm": 16.0}
```

### molten_salt
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:salt"}, {"item": "unit_operations:salt"}], "results": [{"id": "unit_operations:molten_salt", "amount": 1000}], "processing_time": 120}
```

### ndfeb_alloy
```json
{"type": "create:mixing", "heat_requirement": "heated", "ingredients": [{"item": "unit_operations:neodymium_metal"}, {"item": "minecraft:iron_ingot"}, {"item": "unit_operations:borax_dust"}], "results": [{"id": "unit_operations:ndfeb_alloy"}], "processing_time": 120}
```

### ndfeb_powder
```json
{"type": "create:crushing", "ingredients": [{"item": "unit_operations:ndfeb_alloy"}], "processing_time": 150, "results": [{"id": "unit_operations:ndfeb_powder"}]}
```

### ndfeb_press_green
```json
{"type": "create:pressing", "ingredients": [{"item": "unit_operations:ndfeb_powder"}], "results": [{"id": "unit_operations:ndfeb_green_compact"}]}
```

### ndfeb_sinter
```json
{"type": "minecraft:blasting", "category": "misc", "ingredient": {"item": "unit_operations:ndfeb_green_compact"}, "result": {"id": "unit_operations:ndfeb_magnet"}, "experience": 0.1, "cookingtime": 100}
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

### rock_salt_solution
```json
{"type": "create:mixing", "ingredients": [{"item": "unit_operations:salt"}, {"type": "neoforge:single", "amount": 1000, "fluid": "minecraft:water"}], "results": [{"id": "unit_operations:sodium_chloride_solution", "amount": 1000}]}
```


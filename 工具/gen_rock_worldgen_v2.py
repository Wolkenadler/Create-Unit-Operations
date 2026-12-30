# -*- coding: utf-8 -*-
"""R1 五岩的「地质分带 + 丰度」世界生成（2026-11-26 第二版）。

改动：
  1. 去掉 4 个 `has_*` 标签里的 `#unit_operations:province_background`
     （石墨片岩仍用 `#minecraft:is_overworld` 深层，符合变质岩）；
  2. 主生成 count 4 → 8 → 2（2026-12-28 密度下调），高度带按岩性调整；
  3. 加地表露头小矿脉（heightmap: WORLD_SURFACE_WG）：
       石英岩（山脊/坡面）、高岭土（黏土斑）、岩盐（盐滩）、铝土（红土斑）；
       石墨片岩不做地表（深部变质岩，符合地质）。
  4. 新增 4 组 surface 的 configured / placed / biome_modifier / replaceable tag。

跑法：python 工具/gen_rock_worldgen_v2.py
"""
import json
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RES = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations")
CONF = os.path.join(RES, "worldgen", "configured_feature")
PLACED = os.path.join(RES, "worldgen", "placed_feature")
BIOME = os.path.join(RES, "neoforge", "biome_modifier")
TAGS = os.path.join(RES, "tags", "block")
BIOME_TAGS = os.path.join(RES, "tags", "worldgen", "biome")

# 主生成：size 不变；count 4→8；Y 按岩性。
ROCKS = {
    "quartzite": dict(
        size=64, count=2, ymin=-16, ymax=64,
        biomes=["#minecraft:is_mountain", "#minecraft:is_hill",
                "#unit_operations:province_background"]),
    "kaolin": dict(
        size=64, count=2, ymin=48, ymax=96,
        biomes=["#minecraft:is_jungle", "#minecraft:is_forest",
                "minecraft:swamp", "minecraft:mangrove_swamp",
                "#minecraft:is_mountain", "#minecraft:is_hill",
                "#unit_operations:province_background"]),
    "graphite_schist": dict(
        size=64, count=2, ymin=-64, ymax=-16,
        biomes=["#minecraft:is_overworld",
                "#unit_operations:province_background"]),
    "halite": dict(
        size=64, count=2, ymin=40, ymax=72,
        biomes=["#minecraft:is_badlands", "minecraft:desert",
                "#unit_operations:province_background"]),
    "bauxite": dict(
        size=64, count=2, ymin=60, ymax=96,
        biomes=["#minecraft:is_jungle",
                "#unit_operations:province_background"]),
}

# 2026-11-26 撤回地表 ore：会替换草方块。保留旧定义只用于清理文件。
SURFACE = {}
SURFACE_OLD = {
    "quartzite": dict(size=6, count=3, tag="quartzite_surface_replaceables",
                      values=["#minecraft:base_stone_overworld", "#minecraft:dirt",
                              "minecraft:gravel", "minecraft:snow_block"]),
    "kaolin": dict(size=8, count=3, tag="kaolin_surface_replaceables",
                   values=["#minecraft:dirt", "#minecraft:base_stone_overworld"]),
    "halite": dict(size=10, count=2, tag="halite_surface_replaceables",
                   values=["minecraft:sandstone", "minecraft:red_sandstone",
                           "#minecraft:terracotta", "minecraft:calcite"]),
    "bauxite": dict(size=8, count=3, tag="bauxite_surface_replaceables",
                    values=["#minecraft:dirt", "#minecraft:base_stone_overworld"]),
}


def write(path, doc):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
        f.write("\n")


def main():
    for rock, cfg in ROCKS.items():
        # 主生成：只改 placed 的 count / Y；configured 的 targets 保持原样。
        placed_path = os.path.join(PLACED, rock + ".json")
        doc = json.load(open(placed_path, encoding="utf-8"))
        conf_path = os.path.join(CONF, rock + ".json")
        cdoc = json.load(open(conf_path, encoding="utf-8"))
        cdoc["config"]["size"] = cfg["size"]
        write(conf_path, cdoc)
        for step in doc["placement"]:
            if step["type"] == "minecraft:count":
                step["count"] = cfg["count"]
            elif step["type"] == "minecraft:height_range":
                step["height"]["min_inclusive"]["absolute"] = cfg["ymin"]
                step["height"]["max_inclusive"]["absolute"] = cfg["ymax"]
        write(placed_path, doc)
        # 群系标签：去掉 province_background，只留省域。
        write(os.path.join(BIOME_TAGS, "has_" + rock + ".json"),
              {"replace": False, "values": cfg["biomes"]})
        # 石墨片岩用 #minecraft:is_overworld（深层），文件名仍是 has_graphite_schist
        # 但 biome_modifier 直接引用 #minecraft:is_overworld —— 保持现状不动。

    for rock, cfg in SURFACE.items():
        # configured：小矿脉，替换地表土/石。
        write(os.path.join(CONF, rock + "_surface.json"), {
            "type": "minecraft:ore",
            "config": {
                "discard_chance_on_air_exposure": 0.0,
                "size": cfg["size"],
                "targets": [{
                    "state": {"Name": "unit_operations:" + rock},
                    "target": {"predicate_type": "minecraft:tag_match",
                               "tag": "unit_operations:" + cfg["tag"]},
                }],
            },
        })
        # placed：count + 地表高度。
        write(os.path.join(PLACED, rock + "_surface.json"), {
            "feature": "unit_operations:" + rock + "_surface",
            "placement": [
                {"type": "minecraft:count", "count": cfg["count"]},
                {"type": "minecraft:in_square"},
                {"type": "minecraft:heightmap", "heightmap": "WORLD_SURFACE_WG"},
            ],
        })
        # biome modifier：与主生成同一个 has_* 标签。
        write(os.path.join(BIOME, rock + "_surface.json"), {
            "type": "neoforge:add_features",
            "biomes": "#unit_operations:has_" + rock,
            "features": "unit_operations:" + rock + "_surface",
            "step": "local_modifications",
        })
        # 地表替换标签。
        write(os.path.join(TAGS, cfg["tag"] + ".json"),
              {"replace": False, "values": cfg["values"]})

    # 2026-11-26 撤回地表露头（ore 会替换草方块）；删掉旧文件。
    for rock, cfg in SURFACE_OLD.items():
        for path in (
                os.path.join(CONF, rock + "_surface.json"),
                os.path.join(PLACED, rock + "_surface.json"),
                os.path.join(BIOME, rock + "_surface.json"),
                os.path.join(TAGS, cfg["tag"] + ".json")):
            if os.path.exists(path):
                os.remove(path)
    print("R1 世界生成已更新：主生成 size 64 × count 2 + 全主世界兜底；地表矿脉已撤掉")


if __name__ == "__main__":
    main()

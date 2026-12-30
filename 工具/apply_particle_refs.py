#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""apply_particle_refs.py -- 把已生成的气体模型 `particle` 指到干净 16x16 贴图。

`pool_lib.build_mc_model` 已对**以后**生成的模型应用 `PARTICLE_FOR`；
本脚本负责**当前**留在 src 里的模型（它们是在这次改动之前生成/手装的）。
只改 `textures.particle`，不改几何/uv。
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import pool_lib as PL  # noqa: E402

MODELS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations",
                      "models")


def main():
    changed = 0
    for sub in ("block", "item"):
        d = os.path.join(MODELS, sub)
        if not os.path.isdir(d):
            continue
        for name in os.listdir(d):
            if not (name.startswith("gas_") and name.endswith(".json")):
                continue
            p = os.path.join(d, name)
            with open(p, encoding="utf-8") as fh:
                data = json.load(fh)
            tex = data.get("textures")
            if not isinstance(tex, dict):
                continue
            old = tex.get("particle")
            new = PL.PARTICLE_FOR.get(old)
            if new and new != old:
                tex["particle"] = new
                with open(p, "w", encoding="utf-8", newline="\n") as fh:
                    json.dump(data, fh, ensure_ascii=False, indent=2)
                    fh.write("\n")
                changed += 1
    print("particle refs updated:", changed)


if __name__ == "__main__":
    main()

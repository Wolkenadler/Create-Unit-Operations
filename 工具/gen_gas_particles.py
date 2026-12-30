#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gen_gas_particles.py -- 生成气体族的**干净 16x16 破坏粒子贴图**。

为什么需要：MC 的方块破坏粒子会从模型的 `particle` 贴图里随机取 16x16 碎片。
气体族原来把 `particle` 指向 128x128 图集（`gas_pipe_C` / `gas_parts` /
`gas_pump` / `gas_tank_t1`）⇒ 粒子是整张图集的随机碎片，看起来"脏"。
这里生成 16x16 的专用贴图 `gas_particle.png`，`pool_lib.PARTICLE_FOR` 负责把模型指过来。
（2026-12-30 沉睡资产清理：`gas_pipe_particle.png` 已删除，不再写出。）
"""
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations",
                      "textures", "block")


def tile(base, edge, name):
    im = Image.new("RGBA", (16, 16), base + (255,))
    for i in range(16):
        im.putpixel((i, 0), edge + (255,))
        im.putpixel((i, 15), edge + (255,))
        im.putpixel((0, i), edge + (255,))
        im.putpixel((15, i), edge + (255,))
    # 顶亮一像素：与全族「光从上面来」的语法一致
    for i in range(2, 14):
        im.putpixel((i, 1), tuple(min(255, c + 18) for c in base) + (255,))
    p = os.path.join(ASSETS, name)
    im.save(p)
    print("wrote", os.path.relpath(p, ROOT))


def main():
    # 气体件：中性钢
    # （2026-12-30：gas_pipe_particle.png 已随沉睡资产清理删除，不再写出）
    tile((122, 122, 120), (80, 80, 78), "gas_particle.png")


if __name__ == "__main__":
    main()

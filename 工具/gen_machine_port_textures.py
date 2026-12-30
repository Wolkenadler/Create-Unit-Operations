#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Unit Operations -- 机械动力：工法
生成通用多方块物品端口的两张 16x16 贴图。

设计语言（用户 2026-11-22/23 定案）：
  · 2~3 色 + 1px 暗边 + 一条结构线；
  · 近白 0（L>0.85 且彩度<0.08 一律不出现）；
  · 不要随机噪点、不要孤立像素、不要共用高光。

输出路径写死到工程资源目录；纯确定性绘制（无 random / 无时间戳）⇒
连续跑两次 md5 一致。
"""

from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "src/main/resources/assets/unit_operations/textures/block"

# 两套同族三色：base / dark edge / accent structural line。
PALETTES = {
    # 输入口：冷青灰（与 FE 蓝、应力铜都区分开）。
    "item_input_port": {
        "base": (62, 95, 88, 255),      # #3E5F58
        "dark": (30, 43, 40, 255),      # #1E2B28
        "accent": (143, 195, 184, 255), # #8FC3B8（低饱和，非近白）
    },
    # 输出口：暖琥珀（与输入口一眼区分）。
    "item_output_port": {
        "base": (106, 81, 46, 255),     # #6A512E
        "dark": (45, 34, 19, 255),      # #2D2213
        "accent": (176, 138, 74, 255),  # #B08A4A
    },
}


def paint(name: str, colors: dict) -> Image.Image:
    im = Image.new("RGBA", (16, 16), colors["base"])
    px = im.load()

    # 1px 暗边（整圈）。不做第二圈 —— 第二圈会读成「双层框」，违反极简。
    for i in range(16):
        px[i, 0] = colors["dark"]
        px[i, 15] = colors["dark"]
        px[0, i] = colors["dark"]
        px[15, i] = colors["dark"]

    # 一条结构线：横向 1px，两端各留 3px，不碰边框（避免读成「填满的框」）。
    for x in range(3, 13):
        px[x, 8] = colors["accent"]

    # 中央 4x2 的小方形 = 端口「口」：同族色阶、成簇、不是孤立噪点。
    for x in range(6, 10):
        for y in range(4, 6):
            px[x, y] = colors["dark"]
    for x in range(6, 10):
        px[x, 3] = colors["accent"]

    # 下方一条短结构线（与中线同族，但更短）—— 只加一条，不撒点。
    for x in range(5, 11):
        px[x, 12] = colors["accent"]

    return im


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, colors in PALETTES.items():
        path = OUT / f"{name}.png"
        paint(name, colors).save(path, "PNG", optimize=False)
        print(f"wrote {path}")


if __name__ == "__main__":
    main()

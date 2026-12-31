#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
研究终端全屏 UI（ResearchTerminalScreen）—— 「平滑面板 + 大字号」贴图生成器（PIL，幂等）
=====================================================================================

为什么是预烘焙贴图
-------------------------------------------------------------------------------------
MC 的 GuiGraphics 只有 1:1 位图 blit（最近邻、不可缩放），逐行 fill 拼圆角会出锯齿、
纯色平涂显像素块。本脚本把「圆角覆盖 alpha」「1px 圆角描边」「柔光/软阴影」按**逻辑
像素 1:1** 烘焙成白色 RGBA 遮罩图；Java 侧用 `g.setColor(...)` 染色后 1:1 blit（四角
贴图不缩放），中间用 fillGradient 铺垂直渐变 ⇒ 任意尺寸的平滑圆角面板/卡片/胶囊/进度条
都是抗锯齿的。

输出目录：src/main/resources/assets/unit_operations/textures/gui/
  · corner_fill_r{R}_{tl,tr,bl,br}.png   R×R 四分之一圆角填充遮罩（白 RGB，AA alpha）
  · corner_ring_r{R}_{tl,tr,bl,br}.png   R×R 四分之一 1px 圆角描边遮罩
        R ∈ RADII = [2, 3, 4, 6, 8, 10, 12]（进度条 r2 / 小点 r3 / chip r4-6 / 卡片 r8 /
        面板 r10-12；Java 侧 pickRadius 取 ≤ min(w,h)/2 的最大可用半径）
  · glow_corner_{tl,tr,bl,br}.png       28×28 柔光/软阴影圆角（半径 12、外扩 16、高斯 σ=5）
  · glow_edge_top/bottom/left/right.png  1×28 / 28×1 柔光边缘渐隐条（blit 拉伸到任意边长）

幂等：同一套参数重复运行字节一致（写前比对；脚本末尾自检两次生成结果一致）。
自检：尺寸 / 通道 / 四角 alpha / 镜像对称 / 柔光衰减都在本脚本里断言，失败即非零退出。

用法：python 工具/gen_research_ui_assets.py
"""
from __future__ import annotations

import io
import sys
from pathlib import Path

from PIL import Image, ImageFilter, ImageOps

sys.stdout.reconfigure(encoding="utf-8")

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT_DIR = ROOT / "src/main/resources/assets/unit_operations/textures/gui"

RADII = [2, 3, 4, 6, 8, 10, 12]
CORNERS = ["tl", "tr", "bl", "br"]
SS = 16  # 每逻辑像素超采样 16×16 = 256 子样本

GLOW_RAD = 12          # 柔光圆角半径（逻辑像素）
GLOW_PAD = 16          # 柔光外扩（逻辑像素；≈3.2σ，边缘 alpha≈0）
GLOW_SIGMA = 5.0
GLOW_SIZE = GLOW_RAD + GLOW_PAD  # 28


# ── 圆角遮罩 ────────────────────────────────────────────────────────────────

def _corner_tile(radius: int, ring: bool) -> Image.Image:
    """左上角 (tl) 的 R×R 遮罩：圆角矩形占 (right, down) 象限、外角在 (0,0)。"""
    r = radius
    half = SS // 2
    cov = [[0] * r for _ in range(r)]
    for py in range(r):
        for px in range(r):
            outer = 0
            inner = 0
            for sy in range(SS):
                y = py + (sy + 0.5) / SS
                for sx in range(SS):
                    x = px + (sx + 0.5) / SS
                    dx = x - r
                    dy = y - r
                    d2 = dx * dx + dy * dy
                    if d2 <= r * r:
                        outer += 1
                    if ring and x >= 1.0 and y >= 1.0:
                        ri = r - 1
                        if d2 <= ri * ri:
                            inner += 1
            v = outer - inner
            if v < 0:
                v = 0
            if v > SS * SS:
                v = SS * SS
            cov[py][px] = int(round(255.0 * v / (SS * SS)))
    img = Image.new("RGBA", (r, r), (255, 255, 255, 0))
    px = img.load()
    for y in range(r):
        for x in range(r):
            px[x, y] = (255, 255, 255, cov[y][x])
    return img


def build_corners() -> dict[str, Image.Image]:
    out: dict[str, Image.Image] = {}
    for r in RADII:
        tl_fill = _corner_tile(r, ring=False)
        tl_ring = _corner_tile(r, ring=True)
        for kind, tl in (("fill", tl_fill), ("ring", tl_ring)):
            out[f"corner_{kind}_r{r}_tl.png"] = tl
            out[f"corner_{kind}_r{r}_tr.png"] = ImageOps.mirror(tl)
            out[f"corner_{kind}_r{r}_bl.png"] = ImageOps.flip(tl)
            out[f"corner_{kind}_r{r}_br.png"] = ImageOps.flip(ImageOps.mirror(tl))
    return out


# ── 柔光 / 软阴影 ───────────────────────────────────────────────────────────

def build_glow() -> dict[str, Image.Image]:
    S = GLOW_SIZE
    big_n = 200
    mask = Image.new("L", (big_n, big_n), 0)
    # 圆角矩形：左上角在 (GLOW_PAD, GLOW_PAD)、圆角 GLOW_RAD，向右/下延伸出画布。
    # 画布内只保留 tl 这一只圆角（其余三角的圆心在画布之外）。
    from PIL import ImageDraw
    ImageDraw.Draw(mask).rounded_rectangle(
        [GLOW_PAD, GLOW_PAD, big_n + 120, big_n + 120], radius=GLOW_RAD, fill=255)
    blurred = mask.filter(ImageFilter.GaussianBlur(GLOW_SIGMA)).crop((0, 0, S, S))

    tl = Image.new("RGBA", (S, S), (255, 255, 255, 0))
    tl.putalpha(blurred)
    tr = ImageOps.mirror(tl)
    bl = ImageOps.flip(tl)
    br = ImageOps.flip(ImageOps.mirror(tl))

    out: dict[str, Image.Image] = {
        "glow_corner_tl.png": tl,
        "glow_corner_tr.png": tr,
        "glow_corner_bl.png": bl,
        "glow_corner_br.png": br,
    }
    a = blurred.load()

    def strip(profile: list[int], vertical: bool) -> Image.Image:
        w, h = (1, len(profile)) if vertical else (len(profile), 1)
        im = Image.new("RGBA", (w, h), (255, 255, 255, 0))
        p = im.load()
        for i, v in enumerate(profile):
            p[0 if vertical else i, i if vertical else 0] = (255, 255, 255, v)
        return im

    top_profile = [a[S - 1, y] for y in range(S)]       # y: 0=最外(渐隐) → S-1=框内(不透明)
    left_profile = [a[x, S - 1] for x in range(S)]      # x: 0=最外(渐隐) → S-1=框内(不透明)
    out["glow_edge_top.png"] = strip(top_profile, True)
    out["glow_edge_bottom.png"] = strip(list(reversed(top_profile)), True)
    out["glow_edge_left.png"] = strip(left_profile, False)
    out["glow_edge_right.png"] = strip(list(reversed(left_profile)), False)
    return out


# ── 写盘（幂等：字节一致则跳过）──────────────────────────────────────────────

def to_png_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def write_all(assets: dict[str, Image.Image]) -> dict[str, bytes]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    encoded: dict[str, bytes] = {}
    written = 0
    for name in sorted(assets):
        data = to_png_bytes(assets[name])
        encoded[name] = data
        path = OUT_DIR / name
        if path.is_file() and path.read_bytes() == data:
            continue
        path.write_bytes(data)
        written += 1
    return {"written": written, "encoded": encoded}


# ── 自检 ────────────────────────────────────────────────────────────────────

def selftest(corners: dict[str, Image.Image], glow: dict[str, Image.Image]) -> None:
    def alpha(img: Image.Image, x: int, y: int) -> int:
        return img.getpixel((x, y))[3]

    # 每只角的「外角像素」（弧外、应透明）与「内角像素」（框内、应不透明）
    outer_px = {"tl": lambda r: (0, 0), "tr": lambda r: (r - 1, 0),
                "bl": lambda r: (0, r - 1), "br": lambda r: (r - 1, r - 1)}
    inner_px = {"tl": lambda r: (r - 1, r - 1), "tr": lambda r: (0, r - 1),
                "bl": lambda r: (r - 1, 0), "br": lambda r: (0, 0)}

    def pixels(im: Image.Image) -> list[tuple[int, int, int, int]]:
        return [im.getpixel((x, y)) for y in range(im.height) for x in range(im.width)]

    # 1) 圆角填充：尺寸 / 白 RGB / 外角透明 / 内角不透明
    for r in RADII:
        for c in CORNERS:
            im = corners[f"corner_fill_r{r}_{c}.png"]
            assert im.size == (r, r), (r, c, im.size)
            assert im.mode == "RGBA"
            px = pixels(im)
            assert max(p[3] for p in px) == 255, f"fill r{r} {c} 应存在不透明像素"
            assert all(p[0] == 255 and p[1] == 255 and p[2] == 255 for p in px), f"fill r{r} {c} 非白 RGB"
            ix, iy = inner_px[c](r)
            assert alpha(im, ix, iy) == 255, f"fill r{r} {c} 内角应不透明"
            if r >= 6:
                ox, oy = outer_px[c](r)
                assert alpha(im, ox, oy) <= 96, f"fill r{r} {c} 外角应近乎透明（{alpha(im, ox, oy)}）"
            if r >= 4:
                assert any(0 < p[3] < 255 for p in px), f"fill r{r} {c} 弧边应有半透明 AA 像素"
                # 圆角与直边接壤处应不透明：形状是 1/4 实心角
                ex, ey = {"tl": (r - 1, r // 2), "tr": (r // 2, r - 1),
                          "bl": (r - 1, r // 2), "br": (r // 2, 0)}[c]
                assert alpha(im, ex, ey) == 255, f"fill r{r} {c} 接壤处应不透明"
    # 2) 圆角描边：外角/内角透明、弧上不透明、存在 AA
    for r in RADII:
        for c in CORNERS:
            im = corners[f"corner_ring_r{r}_{c}.png"]
            assert im.size == (r, r)
            px = pixels(im)
            assert all(p[0] == 255 and p[1] == 255 and p[2] == 255 for p in px), f"ring r{r} {c} 非白 RGB"
            if r >= 6:
                ix, iy = inner_px[c](r)
                ox, oy = outer_px[c](r)
                assert alpha(im, ix, iy) <= 8, f"ring r{r} {c} 内角应透明"
                assert alpha(im, ox, oy) <= 96, f"ring r{r} {c} 外角应近乎透明"
            assert max(p[3] for p in px) >= 200, f"ring r{r} {c} 弧线应不透明"
            if r >= 4:
                assert any(0 < p[3] < 255 for p in px), f"ring r{r} {c} 弧线应有 AA"
    # 3) 镜像对称（tr = mirror(tl) / bl = flip(tl) / br = flip(mirror(tl))）
    for r in RADII:
        tl = corners[f"corner_fill_r{r}_tl.png"]
        assert corners[f"corner_fill_r{r}_tr.png"].tobytes() == ImageOps.mirror(tl).tobytes()
        assert corners[f"corner_fill_r{r}_bl.png"].tobytes() == ImageOps.flip(tl).tobytes()
        assert corners[f"corner_fill_r{r}_br.png"].tobytes() == ImageOps.flip(ImageOps.mirror(tl)).tobytes()
    # 4) 柔光：尺寸 / 外角接近 0 / 内角不透明 / 边缘渐隐单调
    S = GLOW_SIZE
    for c in CORNERS:
        im = glow[f"glow_corner_{c}.png"]
        assert im.size == (S, S), im.size
        ox, oy = {"tl": (0, 0), "tr": (S - 1, 0), "bl": (0, S - 1), "br": (S - 1, S - 1)}[c]
        ix, iy = {"tl": (S - 1, S - 1), "tr": (0, S - 1), "bl": (S - 1, 0), "br": (0, 0)}[c]
        assert alpha(im, ox, oy) <= 8, f"glow {c} 外角 alpha={alpha(im, ox, oy)}"
        assert alpha(im, ix, iy) >= 230, f"glow {c} 内角 alpha={alpha(im, ix, iy)}"
        # 外沿中点（离框 PAD 远）应接近 0
        mx, my = {"tl": (0, S - 1), "tr": (S - 1, S - 1), "bl": (0, 0), "br": (S - 1, 0)}[c]
        assert alpha(im, mx, my) <= 12, f"glow {c} 外沿应为 0（{alpha(im, mx, my)}）"
    top = glow["glow_edge_top.png"]
    assert top.size == (1, S)
    prof = [top.getpixel((0, y))[3] for y in range(S)]
    assert prof[0] <= 8 and prof[-1] >= 235, prof
    assert all(prof[i] <= prof[i + 1] + 1 for i in range(S - 1)), f"柔光边缘应单调渐隐：{prof}"
    left = glow["glow_edge_left.png"]
    assert left.size == (S, 1)
    left_prof = [left.getpixel((x, 0))[3] for x in range(S)]
    assert all(abs(a - b) <= 2 for a, b in zip(left_prof, prof)), f"左右/上下边缘剖面应对称：{left_prof} vs {prof}"
    assert glow["glow_edge_bottom.png"].tobytes() == ImageOps.flip(top).tobytes()
    assert glow["glow_edge_right.png"].tobytes() == ImageOps.mirror(left).tobytes()
    # 5) 连通性：TL 柔光贴图与 TL 角块对称
    assert glow["glow_corner_tr.png"].tobytes() == ImageOps.mirror(glow["glow_corner_tl.png"]).tobytes()


# ── 主流程 ──────────────────────────────────────────────────────────────────

def generate() -> dict[str, Image.Image]:
    assets: dict[str, Image.Image] = {}
    assets.update(build_corners())
    assets.update(build_glow())
    return assets


def main() -> int:
    assets = generate()
    corners = {k: v for k, v in assets.items() if k.startswith("corner_")}
    glow = {k: v for k, v in assets.items() if k.startswith("glow_")}
    selftest(corners, glow)

    first = write_all(assets)
    # 幂等自检：同参数再生成一次，字节必须完全一致（且第二次写入 0 个文件）
    second = write_all(generate())
    assert first["encoded"] == second["encoded"], "生成器非幂等：两次编码字节不一致"
    assert second["written"] == 0, f"第二次写入 {second['written']} 个文件（应为 0）"
    # 落盘后回读校验
    for name, data in first["encoded"].items():
        disk = (OUT_DIR / name).read_bytes()
        assert disk == data, f"落盘字节不一致：{name}"
        im = Image.open(io.BytesIO(disk))
        im.load()
        exp = assets[name]
        assert im.size == exp.size and im.mode == exp.mode, (name, im.size, exp.size)

    fill_n = len([k for k in assets if k.startswith("corner_fill_")])
    ring_n = len([k for k in assets if k.startswith("corner_ring_")])
    glow_n = len(glow)
    total = len(assets)
    print(f"研究 UI 资产生成 ✓  {OUT_DIR.relative_to(ROOT)}")
    print(f"  corner_fill × {fill_n}（半径 {RADII}，四角）")
    print(f"  corner_ring × {ring_n}（1px 圆角描边，四角）")
    print(f"  glow × {glow_n}（圆角 {GLOW_RAD} / 外扩 {GLOW_PAD} / σ={GLOW_SIGMA}，4 角 + 4 边）")
    print(f"  本次写入 {first['written']} 个文件 / 共 {total} 个；幂等自检通过（二次生成写入 0）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

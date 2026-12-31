# -*- coding: utf-8 -*-
"""「放置锚点挪到 part=2」前后对照图（用户只看图）

## 这张图要说什么

铣床的 12 格机身**一个像素都没动** —— 变的只有「放下去的那一块是哪一格」：

    改前：master（放下去的那一块）= 最后一排 · 中间 · 底层
    改后：master（放下去的那一块）= 最前一排 · 中间 · 底层（用户嘴里的 part=2）

左边那格用**冷蓝**画成实心块、右边那格用**暖橙**画成实心块 ——
实心 = "这一格就是你手里那一块机器本体"。两边的机身完全相同（同一份几何、
同一台相机、同一比例），所以差别一眼看得出来。

## 口径

* 机身几何来自 `工具/bbmodel/machines/machine_tool/_整台拼合.bbmodel`
  （由 `gen_machines_bbmodel.py` 按**新的** MILL_OFFSETS + 新的"格子号→模型"绑定生成，
  坐标在 master 那一格的规范坐标系里）。
* 两格里画的就是**同一份**机身：改前/改后只是**哪一格被涂色**不同。
  依据：网格整体平移一格不会改变机器本身（见 MachineLayout 类 javadoc「放置锚点」）。

输出：`预览/机械动力学/锚点对照.png`
"""

import io
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import machine_render as R          # noqa: E402
import gen_machines_3d as G         # noqa: E402  （只借它的 load/tris/bbox 三个小工具）

OUTDIR = os.path.join(ROOT, "预览", "机械动力学")
ASSEMBLED = os.path.join(HERE, "bbmodel", "machines", "machine_tool", "_整台拼合.bbmodel")

CAM = dict(az=210.0, el=44.0)

# 上层（y=1 那一层）整体抬起来 —— 不抬的话锚点那两格被上层盖住，看不出差别。
LIFT = 20.0
W = 900

CELL = 16.0
# 规范坐标系下两格的立方体（像素）—— 0 号（新锚点）与 4 号（旧锚点所在格的**位置**）
CELLS = {
    "new": (0.0, 0.0, 0.0),      # 新：master 自己（最前排·中间·底层）
    "old": (0.0, 0.0, 16.0),     # 旧：机器最后排·中间·底层（= 新表里的 cell 4）
}
COLOR = {"old": (74, 132, 214), "new": (232, 138, 42)}


def solid_cube_texture(rgb):
    """纯色贴图。

    🔴 两个坑，都踩过：① 渲染器按通道 3 做 alpha 测试 ⇒ 必须 4 通道；
    ② 它和 `to_tex` 一样按 **0..255** 取色（`to_tex` 用的是 `np.asarray(..., float32)`）
    ⇒ 这里写 0..1 的话色块会是**近黑**（第一版就是）。
    """
    a = np.zeros((2, 2, 4), dtype=np.float32)
    a[:, :, 0] = rgb[0]
    a[:, :, 1] = rgb[1]
    a[:, :, 2] = rgb[2]
    a[:, :, 3] = 255.0
    return a


def cube_tris(origin, tex_index, grow=0.2):
    """一个实心立方体的 12 个三角（六个面都朝外画）。"""
    ox, oy, oz = origin
    frm = [ox - grow, oy - grow, oz - grow]
    to = [ox + CELL + grow, oy + CELL + grow, oz + CELL + grow]
    faces = {f: {"uv": [0, 0, 1, 1], "texture": tex_index}
             for f in ("north", "south", "east", "west", "up", "down")}
    return R.model_tris([{"frm": frm, "to": to, "faces": faces}])


def font(size):
    for name in ("msyh.ttc", "msyhl.ttc"):
        p = os.path.join("C:\\Windows\\Fonts", name)
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def main():
    os.makedirs(OUTDIR, exist_ok=True)
    texs, sizes, groups = G.load_bbmodel_cells(ASSEMBLED)
    body = []
    for g in groups:
        tris = G.tris_of(groups[g], sizes)
        # 这一组是不是上层（y >= 16）？是 ⇒ 抬起来，露出底层那两格
        ymin = min(p[1] for tr in tris for p in tr["p"])
        if ymin >= CELL - 0.01:
            tris = G.shift_tris(tris, (0.0, LIFT, 0.0))
        body += tris
    fit = G.bbox(body, 1.5)

    panels = []
    for key in ("old", "new"):
        tris = list(body)
        tis = list(texs) + [solid_cube_texture(COLOR[key])]
        tris += cube_tris(CELLS[key], len(texs))
        im = R.render(tis, tris, W=W, az=CAM["az"], el=CAM["el"], fit=fit,
                      margin=0.90, bg=(26, 24, 22))
        panels.append((key, im))

    # ---- 拼图 + 文字 ----
    pad, head, foot = 24, 74, 116
    pw, ph = panels[0][1].size
    canvas = Image.new("RGB", (pad * 3 + pw * 2, head + ph + foot), (26, 24, 22))
    d = ImageDraw.Draw(canvas)
    f_title = font(30)
    f_sub = font(21)
    f_note = font(20)

    canvas.paste(panels[0][1], (pad, head))
    canvas.paste(panels[1][1], (pad * 2 + pw, head))

    d.text((pad, 22), "铣床放置锚点：改前 ｜ 改后", font=f_title, fill=(233, 228, 218))
    lab = {
        "old": ("改前", "放下的一块 = 最后一排·中间·底层", (150, 186, 232)),
        "new": ("改后", "放下的一块 = 最前一排·中间·底层（part=2）", (244, 178, 110)),
    }
    for i, (key, _) in enumerate(panels):
        x = pad + i * (pw + pad)
        d.text((x + 8, head + 8), lab[key][0], font=f_title, fill=lab[key][2])
        d.text((x + 8, head + 44), lab[key][1], font=f_sub, fill=lab[key][2])

    y = head + ph + 16
    d.text((pad, y),
           "机身 12 格一个像素都没动 —— 变的只有「你放下去的那一块是哪一格」。",
           font=f_note, fill=(233, 228, 218))
    d.text((pad, y + 30),
           "实心色块 = 那一块机器本体（= master，也是整台机器唯一能接传动轴的一格）。",
           font=f_note, fill=(196, 188, 175))
    d.text((pad, y + 60),
           "所以传动轴的位置也跟着从「背面」挪到「正面那一格」；11 个从方块依旧一个轴都接不上。",
           font=f_note, fill=(196, 188, 175))

    out = os.path.join(OUTDIR, "锚点对照.png")
    canvas.save(out)
    print("写好:", out, canvas.size)


if __name__ == "__main__":
    main()

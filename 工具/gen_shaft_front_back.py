# -*- coding: utf-8 -*-
"""「正面是操作面 · 背面是传动轴接口」两视角图（用户只看图）

## 这张图要说什么

2026-10-04 用户裁定：**锚点（放下的那一格）在最前排·中间·底层**（那是操作面），
**传动轴接口在最后一排·中间·底层**（那是机身背面）。

⇒ 承插口那一族（`shaft_seat/stub/flange/end`）画在**背面那一格**上，
与 `MachineLayout.SHAFT_CELL[MILL] = 4` 说的**同一个格子**。

左：**从正面看** —— 那是操作面（面板那一侧），轴上没有接口。
右：**从背面看** —— 承插口就在这儿；灰色的那根是**示意**"Create 的传动轴从这里接进来"
（它不是模型的一部分，只是为了说明"接口朝哪"）。

输出：`预览/机械动力学/正面操作面_背面接口.png`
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
import gen_machines_3d as G         # noqa: E402

OUTDIR = os.path.join(ROOT, "预览", "机械动力学")
BB = os.path.join(HERE, "bbmodel", "machines", "machine_tool")
ASSEMBLED = os.path.join(BB, "_整台拼合.bbmodel")
SHAFT = os.path.join(BB, "_传动轴_BER旋转件.bbmodel")
OUT = os.path.join(OUTDIR, "正面操作面_背面接口_锚点归位.png")

CELL = 16.0
SHAFT_OFF = (0.0, 0.0, 0.0)        # 那一族就写在 master 那一格上（SHAFT_MODEL_CELL = MASTER）
W = 900


def font(size):
    for name in ("msyh.ttc", "msyhl.ttc"):
        p = os.path.join("C:\\Windows\\Fonts", name)
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def tint(texs, rgb):
    out = []
    for a in texs:
        b = a.copy()
        b[:, :, 0] = np.clip(b[:, :, 0] * 0.35 + rgb[0], 0, 255)
        b[:, :, 1] = np.clip(b[:, :, 1] * 0.35 + rgb[1], 0, 255)
        b[:, :, 2] = np.clip(b[:, :, 2] * 0.35 + rgb[2], 0, 255)
        out.append(b)
    return out


def solid(rgb):
    a = np.zeros((2, 2, 4), dtype=np.float32)
    a[:, :, 0], a[:, :, 1], a[:, :, 2], a[:, :, 3] = rgb[0], rgb[1], rgb[2], 255.0
    return a


def box_tris(frm, to, tex_index):
    faces = {f: {"uv": [0, 0, 1, 1], "texture": tex_index}
             for f in ("north", "south", "east", "west", "up", "down")}
    return R.model_tris([{"frm": list(frm), "to": list(to), "faces": faces}])


def main():
    os.makedirs(OUTDIR, exist_ok=True)
    body_tex, body_tris = G.load_bbmodel(ASSEMBLED)
    shaft_tex, shaft_tris = G.load_bbmodel(SHAFT)
    shaft_tris = G.retag(G.shift_tris(shaft_tris, SHAFT_OFF), len(body_tex))
    shaft_tex = tint(shaft_tex, (60, 110, 150))          # 那一族染蓝，看得见

    # 示意用的"外部传动轴"：8x8 截面，从机身背面（z=32）外面接进承插口
    ext = box_tris((4.0, 4.0, 36.0), (12.0, 12.0, 52.0), len(body_tex) + len(shaft_tex))
    ext_tex = solid((196, 128, 64))

    base = body_tris + shaft_tris
    texs = list(body_tex) + list(shaft_tex)

    # 取景：把"接上轴"的最坏范围也算进去，两幅共用
    frame = G.bbox(base + ext, 2.0)

    panels = []
    for key, az in (("front", 212.0), ("back", 32.0)):
        tris = list(base) + (ext if key == "back" else [])
        t = texs + [ext_tex] if key == "back" else texs
        panels.append((key, R.render(t, tris, W=W, az=az, el=26.0, fit=frame,
                                     margin=0.90, bg=(26, 24, 22))))

    pad, head, foot = 24, 92, 118
    pw, ph = panels[0][1].size
    canvas = Image.new("RGB", (pad * 3 + pw * 2, head + ph + foot), (26, 24, 22))
    d = ImageDraw.Draw(canvas)
    f_title, f_sub, f_note = font(30), font(21), font(20)

    canvas.paste(panels[0][1], (pad, head))
    canvas.paste(panels[1][1], (pad * 2 + pw, head))
    d.text((pad, 22), "铣床：正面是操作面 · 背面才是传动轴接口", font=f_title, fill=(233, 228, 218))

    lab = {
        "front": ("从正面看（操作面）", "放下去的那一块就在这儿；这一面【不】接轴", (150, 200, 240)),
        "back": ("从背面看（传动轴接口）",
                 "承插口在这一格；橙色是示意「Create 的传动轴从这里接进来」", (244, 178, 110)),
    }
    for i, (key, _) in enumerate(panels):
        x = pad + i * (pw + pad)
        d.text((x + 8, head + 8), lab[key][0], font=f_title, fill=lab[key][2])
        d.text((x + 8, head + 50), lab[key][1], font=f_sub, fill=lab[key][2])

    y = head + ph + 18
    d.text((pad, y), "蓝色 = 会转的那一族（写在 master 那一格上；承插口在机身背面那一侧）。",
           font=f_note, fill=(150, 200, 240))
    d.text((pad, y + 30),
           "正面（操作面）朝着放它的人；传动轴接在它背后的那一面（机身最后一排·中间·底层）。",
           font=f_note, fill=(233, 228, 218))
    d.text((pad, y + 60),
           "放下的那一格 == master == 轴族模型写的那一格 == Create 真能接轴的那一格（四者同格）。",
           font=f_note, fill=(150, 220, 160))

    canvas.save(OUT)
    print("写好:", OUT, canvas.size)


if __name__ == "__main__":
    main()

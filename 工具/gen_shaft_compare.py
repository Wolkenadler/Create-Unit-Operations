# -*- coding: utf-8 -*-
"""「传动轴族画在哪一格」前后对照图（用户只看图）+ 复查图

## 这张图要说什么

2026-10-04 锚点挪到最前一排（part=2）之后，**机身没动**，但会转的那一族
（`models/block/machine_tool_shaft.json`：刀杆 + 主轴 + 承插口）**画错了地方** ——
它是由挂在 **master 的方块实体**上的 BER 画的，而 BER 的局部原点恒是 master 那一格；
模型的几何却是围绕**旧 master 那一格**写的。

    改前（不修）：轴族画在【新的 master 那一格】⇒ 刀杆吊在机器前面一格之外、承插口埋进机身
    改后        ：轴族画在【它自己那一格】（= 旧 master，新表 4 号）⇒ 与机身严丝合缝

🔴 **轴的几何一个字节都没改** —— 改的是"把它画在哪一格的坐标系里"。

## 口径
* 机身：`工具/bbmodel/machines/machine_tool/_整台拼合.bbmodel`
* 轴族：`工具/bbmodel/machines/machine_tool/_传动轴_BER旋转件.bbmodel`
* 两幅**同一相机、同一比例**，只有轴族的位移不同（`z -= 16` vs `z += 0`）。

输出：`预览/机械动力学/传动轴_锚点前后.png`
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

CAM = dict(az=203.0, el=26.0)
W = 900
CELL = 16.0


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
    body_tex, body_tris = G.load_bbmodel(ASSEMBLED)
    shaft_tex, shaft_tris = G.load_bbmodel(SHAFT)
    # 把会转的那一族染一个色 —— 不染的话它和机身的灰几乎一样，看不出"它跑到哪去了"
    tinted = []
    for a in shaft_tex:
        b = a.copy()
        b[:, :, 0] = np.clip(b[:, :, 0] * 0.35 + 60, 0, 255)
        b[:, :, 1] = np.clip(b[:, :, 1] * 0.55 + 110, 0, 255)
        b[:, :, 2] = np.clip(b[:, :, 2] * 0.55 + 150, 0, 255)
        tinted.append(b)
    shaft_tris = G.retag(shaft_tris, len(body_tex))     # 贴图下标整体挪一个偏移
    texs = list(body_tex) + tinted

    # 两幅共用同一个取景框：把两种摆位都算进去
    frame = G.bbox(body_tris + G.shift_tris(shaft_tris, (0, 0, -CELL))
                   + G.shift_tris(shaft_tris, (0, 0, 0)), 2.0)

    shots = [
        ("before", (0.0, 0.0, -CELL)),   # 不修：照旧画在 master 那一格（= 少挪了 16 px）
        ("after", (0.0, 0.0, 0.0)),      # 修好：画在它自己那一格（新表 4 号）
    ]
    panels = []
    for key, shift in shots:
        tris = list(body_tris) + G.shift_tris(shaft_tris, shift)
        panels.append((key, R.render(texs, tris, W=W, az=CAM["az"], el=CAM["el"],
                                     fit=frame, margin=0.92, bg=(26, 24, 22))))

    pad, head, foot = 24, 84, 120
    pw, ph = panels[0][1].size
    canvas = Image.new("RGB", (pad * 3 + pw * 2, head + ph + foot), (26, 24, 22))
    d = ImageDraw.Draw(canvas)
    f_title, f_sub, f_note = font(30), font(21), font(20)

    canvas.paste(panels[0][1], (pad, head))
    canvas.paste(panels[1][1], (pad * 2 + pw, head))
    d.text((pad, 22), "铣床 · 会转的那一族（刀杆/主轴/承插口）画在哪一格", font=f_title, fill=(233, 228, 218))

    lab = {
        "before": ("改前（不修）", "轴族画在 master 那一格 —— 刀杆吊在机身外、承插口埋进机身",
                   (238, 120, 110)),
        "after": ("改后", "轴族画在它自己那一格（旧 master）—— 与机身严丝合缝",
                  (140, 220, 150)),
    }
    for i, (key, _) in enumerate(panels):
        x = pad + i * (pw + pad)
        d.text((x + 8, head + 8), lab[key][0], font=f_title, fill=lab[key][2])
        d.text((x + 8, head + 48), lab[key][1], font=f_sub, fill=lab[key][2])

    y = head + ph + 14
    d.text((pad, y), "蓝色 = 会转的那一族（刀杆+主轴+承插口；它中间那段本来就没建模，所以看着是两截）。",
           font=f_note, fill=(150, 200, 240))
    d.text((pad, y + 30), "轴的几何一个字节都没改：改的是「把它画在哪一格的坐标系里」。",
           font=f_note, fill=(233, 228, 218))
    d.text((pad, y + 60),
           "那一格不写死 —— 渲染器向 MachineLayout.worldOffset(kind, facing, shaftModelCell) 现算，",
           font=f_note, fill=(196, 188, 175))
    d.text((pad, y + 90),
           "与放方块、碰撞盒、找回 master 用的是同一张偏移表（所以不会再多出一处要同步的副本）。",
           font=f_note, fill=(196, 188, 175))

    out = os.path.join(OUTDIR, "传动轴_锚点前后.png")
    canvas.save(out)
    print("写好:", out, canvas.size)


if __name__ == "__main__":
    main()

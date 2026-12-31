# -*- coding: utf-8 -*-
"""
工具/pool_render.py —— 真·3D 渲染（正交投影 + z-buffer，不是画家算法近似）

为什么不用画家算法：本模型是**凹**的（池子有内腔），按面心排序会错序。
z-buffer 逐像素比深度，内腔壁 / 池底 / 外壁互相遮挡关系一定正确。

输出：从斜上方看进去，能看见池壁内侧与池底 —— 这是「真池子」的判据。
"""

import math
import numpy as np
from PIL import Image

SHADE = {"up": 1.00, "down": 0.42, "north": 0.78, "south": 0.66,
         "west": 0.70, "east": 0.86}

# 面 -> (TL, TR, BR, BL) 的取值规则，UV 的 (u1,v1) 落在 TL。
def _corners(frm, to, face):
    x0, y0, z0 = frm
    x1, y1, z1 = to
    if face == "north":   # 法线 -z，u->+x，v->-y
        return [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)]
    if face == "south":   # 法线 +z，u->-x，v->-y
        return [(x1, y1, z1), (x0, y1, z1), (x0, y0, z1), (x1, y0, z1)]
    if face == "west":    # 法线 -x，u->+z，v->-y
        return [(x0, y1, z0), (x0, y1, z1), (x0, y0, z1), (x0, y0, z0)]
    if face == "east":    # 法线 +x，u->-z，v->-y
        return [(x1, y1, z1), (x1, y1, z0), (x1, y0, z0), (x1, y0, z1)]
    if face == "up":      # 法线 +y，u->+x，v->+z
        return [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)]
    # down，法线 -y，u->+x，v->-z
    return [(x0, y0, z1), (x1, y0, z1), (x1, y0, z0), (x0, y0, z0)]


def _uv_corners(rect, rot=0):
    u1, v1, u2, v2 = rect
    base = [(u1, v1), (u2, v1), (u2, v2), (u1, v2)]
    k = int(rot) // 90 % 4
    if k:
        base = base[-k:] + base[:-k]
    return base


def _split(spec, tex_default):
    """本工程写法 (tile:str, rect, rot)；也兼容 ref bbmodel 的 (uv, texture, rot) 与 dict。"""
    if isinstance(spec, dict):
        return spec["uv"], spec.get("texture", tex_default), spec.get("rotation", 0)
    a, b, c = spec
    if isinstance(a, str):
        return b, tex_default, c
    return a, b, c


def model_tris(elements, tex_default=0):
    """elements: [{frm,to,faces|visible:{face:...}}] -> 三角列表。"""
    tris = []
    for e in elements:
        vis = e.get("visible") or e["faces"]
        for face, spec in vis.items():
            rect, tex, rot = _split(spec, tex_default)
            p = _corners(e["frm"], e["to"], face)
            uv = _uv_corners(rect, rot)
            sh = SHADE[face]
            for (a, b, c) in ((0, 1, 2), (0, 2, 3)):
                tris.append({"p": [p[a], p[b], p[c]],
                             "uv": [uv[a], uv[b], uv[c]],
                             "shade": sh, "tex": tex})
    return tris


def _basis(az_deg, el_deg):
    az = math.radians(az_deg)
    el = math.radians(el_deg)
    d = np.array([math.cos(el) * math.cos(az), math.sin(el),
                  math.cos(el) * math.sin(az)], dtype=np.float64)
    upw = np.array([0.0, 1.0, 0.0])
    if abs(np.dot(d, upw)) > 0.999:
        upw = np.array([0.0, 0.0, 1.0])
    right = np.cross(upw, d)
    right /= np.linalg.norm(right)
    up = np.cross(d, right)
    return d, right, up


def render(textures, tris, W=512, ss=2, az=210.0, el=32.0, bg=(24, 22, 20),
           center=(8.0, 8.5, 8.0), fit=(0.0, 0.0, 0.0, 17.0, 20.0, 17.0),
           margin=0.86, alpha=False):
    """textures: list of (H,W,3) float array。返回 PIL.Image。

    <h3>alpha 开关（2026-10-06 新增，**默认关**）</h3>
    · {@code alpha=False}（默认）→ 输出 **RGB**，一条像素都不变 ——
      这是<b>共用渲染器</b>（池子 / 气体管道 / 分离器 / 储罐… 一大票预览都吃它），
      默认路径必须与历史产物**逐字节相同**（本波已跑生成器实测，见交付报告）。
    · {@code alpha=True} → 输出 **RGBA**：alpha <b>直接来自 z-buffer</b>
      ——「画过的像素 = 不透明，没画过的 = 全透明」，逐像素精确，
      不是抠色 / 不是按底色阈值猜（那两种都会把机器内部近底色的深色件误伤）。
      软边借既有的 {@code ss} 超采样得到（ss=2 ⇒ 边界 1 源像素≈半格覆盖）。

    🔴 <b>半透明边的颜色为什么不直接降采样 RGB</b>：直接降采样会让边界像素的
    RGB 变成「模型色 ⊕ 背景色 (24,22,20) 的均值」，再叠到手册的米色纸面上，
    那半格背景色就成了一枚**暗晕**。本函数改成「先乘 alpha 再降采样、最后除回去」
    （premultiply / unpremultiply）—— 等价于**只对画过的像素求加权平均**
    ⇒ 半透明边上的 RGB 仍是模型自己的颜色，纸面上没有暗边。
    """
    d, right, up = _basis(az, el)
    C = np.array(center, dtype=np.float64)
    fx0, fy0, fz0, fx1, fy1, fz1 = fit
    corners = np.array([[x, y, z] for x in (fx0, fx1) for y in (fy0, fy1)
                        for z in (fz0, fz1)]) - C
    sx = corners @ right
    sy = corners @ up
    spanx = max(sx.max() - sx.min(), 1e-6)
    spany = max(sy.max() - sy.min(), 1e-6)
    S = (W * margin) / max(spanx, spany)
    cx = W * 0.5 - (sx.max() + sx.min()) * 0.5 * S
    cy = W * 0.5 + (sy.max() + sy.min()) * 0.5 * S

    RW = W * ss
    img = np.zeros((RW, RW, 3), dtype=np.float32)
    img[:, :] = np.array(bg, dtype=np.float32)
    zbuf = np.full((RW, RW), -1e18, dtype=np.float64)
    has_alpha = any(t.shape[2] > 3 for t in textures)
    # 🔴 alpha=True 时另开一张与 zbuf 同尺寸的「覆盖图」：凡 ok 落下的像素 = 1。
    #    它必须与 zbuf **在同一处、同一掩码**更新 —— 若只按 m（三角形内）写，
    #    被遮挡的像素也会被算成"画过"，轮廓上就会多出一圈不该有的不透明像素。
    #    alpha=False 时它是 None，整条分支都不进（保证默认路径逐字节不变）。
    cov = np.zeros((RW, RW), dtype=np.float32) if alpha else None

    for t in tris:
        P = np.array(t["p"], dtype=np.float64) - C
        px = (P @ right) * S + cx
        py = cy - (P @ up) * S
        pz = P @ d
        qx = px * ss
        qy = py * ss
        x0 = int(max(0, math.floor(qx.min())))
        x1 = int(min(RW - 1, math.ceil(qx.max())))
        y0 = int(max(0, math.floor(qy.min())))
        y1 = int(min(RW - 1, math.ceil(qy.max())))
        if x1 < x0 or y1 < y0:
            continue
        den = (qx[1] - qx[0]) * (qy[2] - qy[0]) - (qx[2] - qx[0]) * (qy[1] - qy[0])
        if abs(den) < 1e-9:
            continue
        xs = np.arange(x0, x1 + 1, dtype=np.float64) + 0.5
        ys = np.arange(y0, y1 + 1, dtype=np.float64) + 0.5
        gx, gy = np.meshgrid(xs, ys)
        w0 = ((qx[1] - gx) * (qy[2] - gy) - (qx[2] - gx) * (qy[1] - gy)) / den
        w1 = ((qx[2] - gx) * (qy[0] - gy) - (qx[0] - gx) * (qy[2] - gy)) / den
        w2 = 1.0 - w0 - w1
        m = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        if not m.any():
            continue
        z = w0 * pz[0] + w1 * pz[1] + w2 * pz[2]
        sub = zbuf[y0:y1 + 1, x0:x1 + 1]
        upd = m & (z > sub + 1e-9)
        if not upd.any():
            continue
        uv = t["uv"]
        uu = w0 * uv[0][0] + w1 * uv[1][0] + w2 * uv[2][0]
        vv = w0 * uv[0][1] + w1 * uv[1][1] + w2 * uv[2][1]
        tex = textures[t["tex"]]
        TH, TW = tex.shape[0], tex.shape[1]
        ti = np.clip(np.floor(uu).astype(np.int32), 0, TW - 1)
        tj = np.clip(np.floor(vv).astype(np.int32), 0, TH - 1)
        col = tex[tj, ti].copy()
        if has_alpha:
            ok = upd & (col[:, :, 3] >= 0.5)
        else:
            ok = upd
        if not ok.any():
            continue
        col[:, :, :3] = col[:, :, :3] * t["shade"]
        target = img[y0:y1 + 1, x0:x1 + 1]
        target[ok] = col[ok][:, :3]
        sub[ok] = z[ok]
        if cov is not None:
            # 与 sub[ok] 同一掩码 ⇒ 覆盖图与 z-buffer 永远同步。
            cov[y0:y1 + 1, x0:x1 + 1][ok] = 1.0

    if not alpha:
        out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")
        if ss > 1:
            out = out.resize((W, W), Image.LANCZOS)
        return out
    return _rgba_from_coverage(img, cov, W, ss)


def _down_ss(a, W, ss):
    """整数倍 box 降采样：(W*ss, W*ss[, C]) → (W, W[, C])。

    用 reshape+mean 而不是 PIL.resize：ss 是整数倍 ⇒ 这是**逐像素精确**的
    面积平均（每个输出像素正好覆盖 ss×ss 个输入像素），且 float 图不丢精度
    （PIL 的 "F" 模式 resize 支持面窄，L 模式又会把 8bit 量化误差放大）。
    """
    if a.ndim == 2:
        return a.reshape(W, ss, W, ss).mean(axis=(1, 3))
    return a.reshape(W, ss, W, ss, a.shape[2]).mean(axis=(1, 3))


def _rgba_from_coverage(img, cov, W, ss):
    """「颜色图 + 覆盖图」⇒ 带真软边的 RGBA。见 {@link render} 的 alpha 说明。"""
    pm = img * cov[:, :, None]                  # premultiply
    a_low = _down_ss(cov, W, ss)
    pm_low = _down_ss(pm, W, ss)
    rgb = pm_low / np.maximum(a_low, 1e-6)[:, :, None]     # unpremultiply
    rgba = np.empty((W, W, 4), dtype=np.uint8)
    rgba[:, :, :3] = np.clip(rgb + 0.5, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = np.clip(a_low * 255.0 + 0.5, 0, 255).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def to_tex(im):
    a = np.asarray(im.convert("RGBA"), dtype=np.float32)
    return a

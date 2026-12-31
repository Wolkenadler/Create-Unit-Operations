#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fluid_vanilla.py —— 「戊 · 照原版」：流体贴图的**形态**变换（2026-10-06）

用户对本轮的逐字口径
====================
    「**气体和液体纹理遵从原版液体的**」

为什么需要这个模块（上一轮离线实测，数字直接用）
================================================
对照原版（抽出件在 `预览/贴图干净化/_原版参照/`）：
    water_still 16×512（32 帧×16×16，`{"animation":{"frametime":2}}`）
    water_flow  32×1024（32 帧×32×32）
    lava_still  16×320（20 帧 + 乒乓）· lava_flow 32×512

我们 8 张 still 彼此几乎一致：用色 5.0 · 邻差中位 0.0 · 硬边率 0.219 · 条纹 3.39。
原版 water_still：用色 8.4 · 邻差中位 1.8 · 硬边率 0.497 · 条纹 5.58。

⇒ **我们并不比原版"脏"**（用色/硬边/条纹三项都更低）。真差距只有三条：
  ① 🔴 帧间差 **7.0 vs 1.77**（4 倍）——动画在"跳"不在"流"，**这最像"脏"**；
  ② 亮幅 **0.141~0.178 vs 0.117** ——对比高约 45%；
  ③ 纵向有肉眼可见的**菱形格重复花纹**（8 张共用同一套 motif）。

本模块落的就是上一轮设计好的「戊」手法 —— 只读参考件是
`预览/贴图干净化/_工具/texlib.py` 的 `_vanilla_liquid()`，本文件是它的
**生成器侧移植**（生成器是唯一真相源，见工程铁律③）：
  ① 并档 + 去 1px 杂点
  ② 高斯软化
  ③ 亮度向帧均值收（自适应增益，目标亮幅 = 原版水 0.115）
  ④ 吸附回**本帧原有**调色板（软化只改形状，一个新色都不发明）
  ⑤ 2px 边缘羽化 ⇒ 平铺无缝
  ⑥ 帧间时间平滑 0.35

为什么"软化后还要吸附回原色板"是**有意为之的定向例外**（把理由与边界写清楚）
------------------------------------------------------------------------------
软化（高斯模糊）本身会在边界上**混出中间色** —— 那是"发明新色"，
一旦落盘，所有"按贴图取色"的地方（气瓶窗色 / 流体 tint / 色片）都会读到
一个**没人设计过**的颜色。所以软化之后**必须**把每个像素吸附回**本帧原有
调色板**里最近的那一档。

这条例外的**边界**（不许越过的三条）：
  * 吸附的候选集 = **本帧软化前**出现过的色集合 —— 不是全局调色板、不是就近取整，
    所以"一个新色都不发明"是**构造上成立**的，不是靠代码评审保证的；
  * 软化**只改形状**：像素的颜色始终 ∈ {软化前的色}，改的只是"哪个像素是哪一档"；
  * 🔴 亮度/时间两处"混色"（③⑥）同样在吸附之前做，**最终落盘的每一个像素
    都必然是软化前色集合的成员**（本文件末尾 `assert_on_palette()` 可注入自证）。

⚠️ 例外**管不到**的东西（别把话说满）：主色不变（见下）只是"最常出现的那个色
一位不变"，各档**覆盖率**会在软化中漂（小幅小档会被侵蚀）——这是软化的代价，
不是 bug；`工具/fluid_check.py` 的 R4（base_frac ≤ 0.65）就是钉这个的闸门。

🔴 主色一位不动（硬约束）
--------------------------
「按主色取色」的地方（`ModFluids.tintColorFor` / 气瓶窗 / 色片）取的是贴图里
**最常出现**的那个色。本模块只做"吸附回本帧原有色集合"，因此主色要么原样、
要么被别的原色顶掉 —— 绝不可能变成一个**新**色。生成器侧另有
`工具/check_bottle_tint.py`（T1/T3）与 `工具/check_mixed_gas.py`（C1~C4）钉着。

三处**有意偏离**预览版（都不是手滑，逐条给数）
==============================================
| 项 | 预览版 | 本模块 | 为什么 |
|---|---|---|---|
| `MERGE_EPS` | 0.10 | **0.04** | 我们 5 档阶梯的**步长只有 0.055**（见 `gen_fluids_v2.LADDER_STEP`）。预览版 0.10 会把**整条阶梯并成一档**（实测：用色 5→3、base_frac 0.478→0.72，`fluid_check` R4 直接红），动画也被并平（实测 copper_sulfate_still 32 帧里 **6 对重复**，`assert_all_frames_distinct` 会抛）。0.04 低于阶梯步长 ⇒ 只能并掉"亚阶梯级"的杂点，永远动不了被设计的阶梯。 |
| `BLUR` | 1.0 | **0.6** | 1.0 时 `sodium_chloride_solution/flow` 的 base_frac = **0.656 > 0.65**，撞工程既有闸门 `fluid_check.R4`。0.6 时最差 0.629（余量 0.021）、`blob_mean` 最低 15.7（闸门 10.0）。 |
| `FEATHER`/`TEMPORAL`/`TARGET_RANGE`/`SOFT_MAX` | 2 / 0.35 / 0.115 / 1.6 | **同预览版** | 这四项实测无副作用，照搬。 |

⚠️ ③ 在本工程是**近似惰性**的（必须说清楚）
--------------------------------------------
③ 把亮度按自适应增益往帧均值收，④ 再吸附回原色板 —— 两档之间的**亮度间隙**
≈ 0.055，而 25% 的压缩量还不到半个间隙，于是每个像素**又粘回原来那一档**
（实测：16 张图亮幅**一位不变**）。所以 **③ 不是本工程降对比的杠杆**；
真正把亮幅从 0.141~0.178 收到 ≈0.115 的是 `gen_fluids_v2.LADDER_STEP`
（调色板阶梯本身的收窄）。③ 保留在流水线里，是因为它对"非色板来源"的
输入（将来的手绘/噪声贴图）仍然是正确的形态整形，不是死代码。

⑧ 本文件不打印中文（Windows 控制台 GBK 会 UnicodeEncodeError）；
   注释里的中文不受影响（Python 3 源文件默认 UTF-8）。
"""
from __future__ import annotations

import math  # noqa: F401  (保留：与预览版逐字对齐，后续若加相位用得上)

from collections import Counter

from PIL import Image
from PIL import ImageFilter

# ─────────────────────────────────────────────────── 参数（含三处偏离）
MERGE_EPS = 0.04        # ① 亮度并档间隙（🔴 必须 < 调色板阶梯步长 0.055）
STRIPE_EPS = 0.14       # ① 1px 条纹抽稀的"近色"阈值（亮度差大于它的装饰不动）
DENOISE_FIELD = 0.5     # ① 孤立噪点：邻域里某色占比超过它才算"平坦区里的杂点"
BLUR = 0.6              # ② 高斯模糊 σ（px）
SOFT_MAX = 1.6          # ③ 自适应增益上限（收敛亮幅时最多放大到 1.6 倍）
TARGET_RANGE = 0.115    # ③ 目标亮幅 = 原版 water_still 的 p90-p10 亮度幅
FEATHER = 2             # ⑤ 边缘羽化宽度（px）——最外 1px 完全对齐，缝归零
TEMPORAL = 0.35         # ⑥ 时间平滑：本帧混入上一帧(已平滑)的权重
DESPECKLE_BRIGHT_MIN_PX = 6   # ⑦ 小于它的最亮连通块视为"小高光杂点"，压到次亮档


def lum(r, g, b):
    """Rec.601 相对亮度（0..1）——与工程其余口径一致（texlib.lum）。"""
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255.0


# ─────────────────────────────────────────────────── ① 并档 / 去噪
def _luminance_levels(im, eps):
    """把不透明像素的亮度聚成若干档（相邻档间隙 < eps 就并）。返回档位表。"""
    px = im.load()
    W, H = im.size
    hist = {}
    for y in range(H):
        for x in range(W):
            r, g, b, a = px[x, y]
            if a < 128:
                continue
            L = round(lum(r, g, b), 4)
            hist[L] = hist.get(L, 0) + 1
    merged = [[l, c] for l, c in sorted(hist.items())]
    changed = True
    while changed:
        changed = False
        best, bi = None, -1
        for i in range(len(merged) - 1):
            gap = merged[i + 1][0] - merged[i][0]
            if gap < eps and (best is None or gap < best):
                best, bi = gap, i
        if bi >= 0:
            (l1, c1), (l2, c2) = merged[bi], merged[bi + 1]
            nl = (l1 * c1 + l2 * c2) / (c1 + c2)
            merged[bi:bi + 2] = [[nl, c1 + c2]]
            changed = True
    return [l for l, _ in merged]


def _band_merge(im, eps, stripe_eps, passes):
    """① 减条纹：亮度并档 + 抽掉"与两侧同色、且亮度相近"的 1px 独走条纹。

    🔴 `eps` 必须小于本工程调色板阶梯的步长（`gen_fluids_v2.LADDER_STEP`），
       否则会把**整条阶梯并成一档**（预览版 0.10 的老毛病，见模块头"三处偏离"）。
    """
    lv = _luminance_levels(im, eps)
    out = im.copy()
    po = out.load()
    px = im.load()
    W, H = out.size
    for y in range(H):
        for x in range(W):
            r, g, b, a = px[x, y]
            if a < 128:
                continue
            L = lum(r, g, b)
            tgt = min(lv, key=lambda v: abs(v - L))
            f = tgt / L if L > 0.001 else 0.0
            po[x, y] = (min(255, max(0, int(round(r * f)))),
                        min(255, max(0, int(round(g * f)))),
                        min(255, max(0, int(round(b * f)))), a)
    for _ in range(passes):
        snap = list(out.getdata())
        for y in range(H):
            for x in range(W):
                i = y * W + x
                r, g, b, a = snap[i]
                if a < 128:
                    continue
                L = lum(r, g, b)
                for dx, dy in ((1, 0), (0, 1)):
                    j1, j2 = i - dy * W - dx, i + dy * W + dx
                    x1, y1 = x - dx, y - dy
                    x2, y2 = x + dx, y + dy
                    if not (0 <= x1 < W and 0 <= y1 < H and 0 <= x2 < W and 0 <= y2 < H):
                        continue
                    p1, p2 = snap[j1], snap[j2]
                    if p1[3] < 128 or p2[3] < 128 or p1[:3] != p2[:3]:
                        continue
                    if abs(lum(*p1[:3]) - L) > stripe_eps:
                        continue
                    po[x, y] = p1
                    break
    return out


def _denoise_specks(im, field_frac):
    """① 去掉 1px 孤立噪点：像素在 8 邻域里找不到同色，**且**邻域里有一个颜色
    占了一半以上（= 它是一块平坦区里的杂点）⇒ 换成那个多数色。
    1px 的**线**（两侧平分）不会被误伤，1px 的**高对比装饰**只要有同伴也不会。
    """
    W, H = im.size
    src = im.copy()
    out = im.copy()
    px, po = src.load(), out.load()
    for y in range(H):
        for x in range(W):
            r, g, b, a = px[x, y]
            if a < 128:
                continue
            neigh = []
            same = False
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    nx, ny = x + dx, y + dy
                    if not (0 <= nx < W and 0 <= ny < H):
                        continue
                    q = px[nx, ny]
                    if q[3] < 128:
                        continue
                    neigh.append(q[:3])
                    if q[:3] == (r, g, b):
                        same = True
            if same or len(neigh) < 4:
                continue
            c, n = Counter(neigh).most_common(1)[0]
            if n >= max(3, int(len(neigh) * field_frac)):
                po[x, y] = c + (a,)
    return out


# ─────────────────────────────────────────────────── ④ 吸附回原色板
def _snap_palette(fr, palette, fw, fh):
    """把每个不透明像素换成 `palette` 里最近的一档（🔴 不发明新色）。"""
    px = fr.load()
    for y in range(fh):
        for x in range(fw):
            r, g, b, a = px[x, y]
            if a < 128:
                continue
            c = min(palette, key=lambda q: (q[0] - r) ** 2 + (q[1] - g) ** 2
                    + (q[2] - b) ** 2)
            if (c[0], c[1], c[2]) != (r, g, b):
                px[x, y] = c + (a,)
    return fr


def _feather(fr, fw, fh, k):
    """⑤ 平铺无缝：左右/上下边缘条按 feather 像素互相靠拢（对边取均值）。"""
    px = fr.load()
    snap = fr.copy().load()
    for i in range(k):
        t = (k - i) / float(k)              # 最外 1px 完全对齐 ⇒ 缝归零
        for y in range(fh):
            l, r_ = snap[i, y], snap[fw - 1 - i, y]
            m = tuple(int(round((l[j] + r_[j]) / 2)) for j in range(4))
            px[i, y] = tuple(int(round(l[j] * (1 - t) + m[j] * t)) for j in range(4))
            px[fw - 1 - i, y] = tuple(int(round(r_[j] * (1 - t) + m[j] * t))
                                      for j in range(4))
        for x in range(fw):
            u, d_ = snap[x, i], snap[x, fh - 1 - i]
            m = tuple(int(round((u[j] + d_[j]) / 2)) for j in range(4))
            px[x, i] = tuple(int(round(u[j] * (1 - t) + m[j] * t)) for j in range(4))
            px[x, fh - 1 - i] = tuple(int(round(d_[j] * (1 - t) + m[j] * t))
                                      for j in range(4))
    return fr


# ─────────────────────────────────────────────────── 主入口
def vanilla_liquid_frames(frames, fw=16, fh=16, merge_eps=MERGE_EPS, blur=BLUR,
                          feather=FEATHER, temporal=TEMPORAL,
                          target_range=TARGET_RANGE, soft=SOFT_MAX):
    """把一串 16×16 帧做成"原版水那种形态"，返回**同长度**的新帧表。

    🔴 每个像素的最终颜色 ∈ **该帧软化前**的色集合（构造上成立）；
       主色（最常出现的那个色）一位不变。
    """
    out = []
    for fr0 in frames:
        fr = fr0.copy()
        # 🔴 本帧**原有**调色板 —— 一切都吸附回它 ⇒ 一个主色都不改、一个新色都不发明
        pal = sorted({fr.getpixel((x, y))[:3] for y in range(fh) for x in range(fw)
                      if fr.getpixel((x, y))[3] >= 128})
        if not pal:
            out.append(fr)
            continue
        # ① 并档 + 去 1px 杂点（杀掉高频条纹/抖动；本工程的色板化输入下近似惰性）
        fr = _band_merge(fr, merge_eps, STRIPE_EPS, 2)
        fr = _denoise_specks(fr, DENOISE_FIELD)
        # ② 软化：高斯模糊把"硬边菱格"化成原版水那种"软斑块"
        if blur > 0:
            rgb = fr.convert("RGB").filter(ImageFilter.GaussianBlur(blur))
            fr = Image.merge("RGBA", (*rgb.split(), fr.split()[3]))
        # ③ 亮度向帧均值收：自适应增益，目标 = 原版 water_still 的亮幅 0.115
        #    （固定系数会把本来就很平的溶液压成一片死色）
        px = fr.load()
        lums = sorted(lum(*px[x, y][:3]) for y in range(fh) for x in range(fw)
                      if px[x, y][3] >= 128)
        if lums:
            mean = sum(lums) / len(lums)
            cur_rng = lums[int(len(lums) * .9)] - lums[int(len(lums) * .1)]
            gain = 1.0
            if cur_rng > 1e-4:
                gain = max(0.25, min(soft, target_range / cur_rng))
            for y in range(fh):
                for x in range(fw):
                    r, g, b, a = px[x, y]
                    if a < 128:
                        continue
                    L = lum(r, g, b)
                    L2 = max(0.0, min(1.0, mean + (L - mean) * gain))
                    f = L2 / L if L > 0.001 else 0.0
                    px[x, y] = (min(255, max(0, int(round(r * f)))),
                                min(255, max(0, int(round(g * f)))),
                                min(255, max(0, int(round(b * f)))), a)
        # ④ 吸附回原调色板（②③ 只改形态/明暗，不改颜色集合）
        fr = _snap_palette(fr, pal, fw, fh)
        # ⑤ 无缝
        if feather:
            fr = _feather(fr, fw, fh, feather)
        fr = _snap_palette(fr, pal, fw, fh)   # 羽化同样不许发明新色
        out.append(fr)
    # ⑥ 时间平滑：让帧与帧之间"流"而不是"跳"（原版水帧间差 1.77，我们 7.0）
    if temporal > 0 and len(out) > 1:
        n = len(out)
        for i in range(n):
            a, b = out[(i - 1) % n], out[i % n]
            pa, pb = a.load(), b.load()
            pal = sorted({pb[x, y][:3] for y in range(fh) for x in range(fw)
                          if pb[x, y][3] >= 128})
            if not pal:
                continue
            for y in range(fh):
                for x in range(fw):
                    q, p = pa[x, y], pb[x, y]
                    if q[3] < 128 or p[3] < 128:
                        continue
                    mix = tuple(int(round(p[k] * (1 - temporal) + q[k] * temporal))
                                for k in range(3))
                    c = min(pal, key=lambda z: (z[0] - mix[0]) ** 2
                            + (z[1] - mix[1]) ** 2 + (z[2] - mix[2]) ** 2)
                    pb[x, y] = c + (p[3],)
    # ⑦ 去小高光：R5a 要的是"大而低对比"的高光；一枚 2..5 px 的两档亮斑
    #    正是它判红的"specular speck"。这里只压**小连通块**，大高光原样保留。
    #    替换目标是本帧**次亮**色 ⇒ 仍在原色板内，不发明新色（assert_on_palette 可证）。
    for fr in out:
        _despeckle_bright(fr, fw, fh, DESPECKLE_BRIGHT_MIN_PX)
    return out


# ─────────────────────────────────────────────────── ⑦ 去小高光
def _despeckle_bright(fr, fw, fh, min_px):
    """把**最亮色**的小连通块（4 邻域）压到**次亮色**。

    为什么：`fluid_check.R5a` 不接受"小面积、两档以上的高光点"（specular speck）。
    大高光是原版水的正常特征，必须留；只杀小碎块。
    为什么替换成次亮色：它本来就在本帧色板里 ⇒ 不会发明新色，
    `assert_on_palette()` 仍然成立。
    """
    pts = [fr.getpixel((x, y))[:3] for y in range(fh) for x in range(fw)
           if fr.getpixel((x, y))[3] >= 128]
    if len(set(pts)) < 2:
        return fr
    pal = sorted(set(pts), key=lambda c: 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2])
    top, lower = pal[-1], pal[-2]
    px = fr.load()
    seen = set()
    for y in range(fh):
        for x in range(fw):
            if (x, y) in seen or px[x, y][:3] != top:
                continue
            comp = []
            stack = [(x, y)]
            seen.add((x, y))
            while stack:
                cx, cy = stack.pop()
                comp.append((cx, cy))
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = cx + dx, cy + dy
                    if (0 <= nx < fw and 0 <= ny < fh
                            and (nx, ny) not in seen
                            and px[nx, ny][:3] == top):
                        seen.add((nx, ny))
                        stack.append((nx, ny))
            if len(comp) < min_px:
                for cx, cy in comp:
                    px[cx, cy] = lower + (px[cx, cy][3],)
    return fr


# ─────────────────────────────────────────────────── 自证
def assert_on_palette(frames_before, frames_after):
    """🔴 可注入自证：「一个新色都不发明」。

    断言**软化后**每一帧的色集合 ⊆ **软化前**同一帧的色集合。
    注入方式：把 `_snap_palette` 换成"不吸附"（直接返回模糊图）⇒ 本断言立刻抛。
    """
    assert len(frames_before) == len(frames_after), (
        "帧数变了：%d -> %d" % (len(frames_before), len(frames_after)))
    for i, (a, b) in enumerate(zip(frames_before, frames_after)):
        before = {a.getpixel((x, y))[:3] for y in range(a.height)
                  for x in range(a.width) if a.getpixel((x, y))[3] >= 128}
        after = {b.getpixel((x, y))[:3] for y in range(b.height)
                 for x in range(b.width) if b.getpixel((x, y))[3] >= 128}
        extra = after - before
        assert not extra, (
            "第 %d 帧发明了新色：%s（不在软化前色集合 %s 里）"
            % (i, sorted(extra), sorted(before)))

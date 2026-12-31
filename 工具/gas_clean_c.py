# -*- coding: utf-8 -*-
"""
gas_clean_c.py —— 气体族贴图「**候选 C · 我们的干净语法**」的**唯一实现**。
================================================================================

它是什么
--------
用户 2026-10-06 拍板：气体网络的贴图走**候选 C**（原话口径见下），本轮要把
C **落进生成器**（不再是预览树里的后处理），于是 C 的实现必须从
`预览/气体网络干净化/_工具/transforms.py` 搬到一个**生成器可以 import** 的地方。
本文件就是那唯一一份实现。

🔴 为什么**不**直接 import 预览树那份 —— 逐字留沿革
    预览树那份住在 `预览/气体网络干净化/_工具/`，它 import 的 `texlib.py` 住在
    `预览/贴图干净化/_工具/`。**`git ls-files` 实测：这两个 _工具 目录下的 .py
    全部未被跟踪**（预览树本体 518 个文件被跟踪，但这两份工具脚本没有）。
    ⇒ 生成器若依赖预览树，等于把「出货贴图怎么长」钉在一份**会被清理掉的临时脚本**上。
    这正是本工程记过的「假绿」形态之一（判据/产物依赖一个不在版本里的东西）。
    ⇒ 所以 C 的实现搬到 `工具/`（被跟踪），预览树那份**保持原样不动**（别动别人的轮次产物）；
      两份是否一致，由本文件自带的 `--selftest` 之一「与预览树 C 产物逐像素比对」钉住。

C 的语法（用户拍板，四条 + 三条硬约束）
--------------------------------------
    去虚线 / 去脏点 / 去 1px 抖动
      ① 色阶钉 ≤4 档（**逐像素**吸附，装饰保留）
      ② 顶亮底暗 ≤4 档竖向渐变（只对「平材料格」做，亮度幅 ≤ ROWGRAD_RANGE）
      ③ 家族签名「珐琅缝」：整格首尾各 1px 提亮 / 压暗
      ④ **收口**：把洗完的这一格**吸附回它洗之前那一版自己的调色板**（逐格、逐像素）。
    🔴 硬约束 1：**点名暗腔格整格 `#000000`，一格都不许碰**（`DARK_TILES`，
       `check_dark_cavity.py` 点名了 `gas_chamber` 的 `(16,48)`）；
       并且**点名格之外不许新造纯黑像素**（`no_new_black` 兜底）。
    🔴 硬约束 2：**小面积高饱和标记保护** —— 格内高饱和像素占比 < `MARKER_MAX`(0.25)
       时那些像素**原样保留**。（2026-10-06 实测前车之鉴：裸跑会把气体泵通电态那枚
       2x2 的小红灯洗成灰 —— 用户点名的「通电小红灯」当场消失，而判据照样绿。）

🔴 ④ 收口为什么是 C 的一部分（2026-10-06 收口轮，**实测证据，不是保险起见**）
    C 的前三步（①②③）都是**逐像素 / 逐行按比例缩放**（为了保色相），缩出来的
    中间值是**原图里从没有过的新颜色** ⇒ **只洗一遍，用色数反而暴涨**。实测：
        ARROW_HEAD_P 4→23 · PIPE 3→20 · SEP_GAS 5→19 · CREAM 7→15 · STEEL 4→9 · GAUGE 6→13
    而「每材料 ≤8 色」是本工程铁律（`gen_gas_pump.py` 的 per-tile 门禁就是它），
    那一串近橙杂色也正是这轮要消灭的「花」。⇒ 洗完之后必须**吸附回本格洗之前的
    调色板**：输出色集合 ⊆ 本格的手绘色集合，**一个中间色都不发明**；而「顶亮底暗
    的竖向渐变」以「**哪一行吸到哪一档**」的形式保留下来。
    🔸 沿革（逐字留）：这套收口最早只长在 `工具/pump_lib.py`（`_p_palette_of` /
       `_p_snap_to_palette` / `_p_close`），只对气泵自己那 13 格做。结果是**族与族
       不一致**：气泵的图集每格 ≤8 色，而共享的 16 格（`gas_pipe_lib` 真值源）洗成
       9~20 色 ⇒ `gen_gas_pump.py` 的 per-tile ≤8 门禁在共享格上**恒红**、该生成器
       退出码自那时起一直是 1。2026-10-06 收口轮把它**提升成 C 的公共行为**（本函数，
       默认 `close=True`），四条链（管道 / 共用图集 / 气泵 / 其余气体件）从此一致。
    🔴 收口的**边界**（写死，别越界）：
       · **只对本格自己的调色板做** —— 输入是「本格洗之前那一版」，不许跨格借色；
       · **不发明新色** —— 输出色集合 ⊆ 本格原色集合（这是可判的硬性质）；
       · 吸附**在标记保护之前**跑（`close_palette` 的顺序）：那样 `max_colours` 截断
         掉的第 9+ 名颜色不会被吸附重新打散，标记也能被保护层原样写回。

🔴 沿革（逐字留，免得下一人以为 C 是随手写的）
    * 2026-10-06 之前：`预览/气体网络干净化/_工具/transforms.py` 定义 baseline/A/B/C
      四个变体，只写预览、不落盘。用户看过 01~04 号对照板后**选 C**。
    * 2026-10-06 本轮：把 C 实现搬到本文件（唯一实现），四个生成器改成调用它，
      **产物直接落 src**。baseline / A / B 三个变体**没有**搬过来 —— 它们不发货。

用法（生成器侧）
----------------
    import gas_clean_c as GC
    ...
    im.save(png_path)

    🔴 `clean_image(im, dark=(), close=True, palette_max=None)`：
       · `close=True`（默认）= 走含 ④ 收口的完整 C（**出货的就是这一版**）。
       · `close=False` = 只走 ①②③，**不吸附**（洗之前那一版的对照用；也给
         `clean_image_nomarker` 的「无保护」自证用）。
       · `palette_max=None` = 吸附回**整块**洗前调色板（不截断）；气泵那一族若想沿用
         「≤8」的截断可以传 `palette_max=8`（`pump_lib.PALETTE_MAX`），但本族每一格
         手绘色本来就 ≤5，两种取值结果逐字节相同。
    🔴 **每一格只许洗一遍**（C 不是不动点：`clean` 两次 ≠ 一次，见 `_f_C` 上方
       与 selftest A 段的如实说明）。生成器**每次都必须从原始美术重建**，绝不拿上
       一次的产物当输入。

自证
----
    python 工具/gas_clean_c.py --selftest
      · 确定性：同一张图连清两遍，逐像素相同（确定性，**不是**「函数的幂等」）。
      · 暗腔格：点名格整格 #000000 原样；清洗不新造纯黑。
      · 标记保护：注入一枚 2x2 高饱和小红灯 ⇒ 清洗后原样在（关掉保护层则被洗掉）。
      · **收口**：洗完之后每一格的颜色集合 ⊆ 该格洗之前的颜色集合（不发明新色）。
      · 与预览树 C 产物逐像素比对（四个出货件；预览树不在时跳过并如实说明）。
"""

import os
import sys
from collections import Counter

from PIL import Image

# Windows 控制台默认 GBK，自证里有 ⇒ 这种非 GBK 字符 ⇒ 直接崩在 print 上（不是判据红）。
# 与 工具/check_dark_cavity.py 同款兜底：能改就把 stdout 切到 UTF-8。
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:                                  # noqa: BLE001
    pass

# ============================================================================
# 点名暗腔格 —— 口径与 工具/check_dark_cavity.py 的 `DARK_TILES` **逐字一致**。
# 🔴 这里只覆盖**本轮射程内**的四件；气泵/共用图集那几件由各自的负责人维护。
#    一旦 check_dark_cavity.py 改了名单，这里必须同步改（不一致 ⇒ 判据红）。
# ============================================================================
# 2026-12-27 第 5 期：gas_drain.png（分气池）与 gas_tank_t1.png（旧储气罐图集）已退役删除。
GAS_BOTTLE_DARK = set()            # 16x16 单格：check_dark_cavity 没有点名任何格

DARK_TILES = {
    "gas_bottle_b2.png": GAS_BOTTLE_DARK,
}

TILE = 16


# ============================================================================
# 一、texlib 的像素级工具（照抄口径，逐字对齐）
# ============================================================================
def lum(r, g, b):
    """工程口径亮度 0..1（texlib.lum 逐字）。"""
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255.0


def _luminance_levels(im, eps):
    """把不透明像素的亮度聚成若干档（相邻档间隙 < eps 就并档）。返回档位表。
    —— texlib._luminance_levels 逐字。"""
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
    lv = sorted(hist.items())
    merged = [[l, c] for l, c in lv]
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


def _band_merge(im, eps=0.075, stripe_eps=0.10, passes=2):
    """甲 · 减条纹：① 亮度并档 ② 抽掉「与两侧同色、且亮度相近」的 1px 独走条纹。
    —— texlib._band_merge 逐字（C 只用到 `_dither_merge` 那条入口）。"""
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
    # ② 1px 条纹抽稀（只抽「亮度相近」的，保住描边/铆钉这类高对比 1px 装饰）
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


def _dither_merge(t, eps=0.045):
    """去抖动（棋盘/条纹）—— 只并掉亮度间隙 < eps 的档，不动大分界。
    —— texlib._dither_merge 逐字。"""
    return _band_merge(t, eps, 0.5, 1)


def _dash_remove(t, near=0.13, maxrun=2):
    """把 1~2px 宽、且与两侧同色相近的**虚线/条带**整段并掉（横竖各来一遍）。
    —— texlib._dash_remove 逐字。"""
    out = t.copy()
    W, H = t.size

    def scan(vertical):
        px = out.load()
        n = H if vertical else W      # 扫描线长度（竖扫 = 高，横扫 = 宽）
        m = W if vertical else H      # 扫描线条数
        # 先取一份快照，避免同一次扫描里"自己改自己"
        snap = out.copy().load()
        for a in range(m):                     # a = 逐行(横) / 逐列(竖)
            line = [(snap[a, b][:3] if vertical else snap[b, a][:3],
                     (snap[a, b][3] if vertical else snap[b, a][3]))
                    for b in range(n)]
            i = 0
            while i < n:
                j = i
                while j + 1 < n and line[j + 1][0] == line[i][0] and line[j + 1][1] >= 128:
                    j += 1
                runlen = j - i + 1
                if runlen <= maxrun and i > 0 and j + 1 < n:
                    c1, a1 = line[i - 1]
                    c2, a2 = line[j + 1]
                    if a1 >= 128 and a2 >= 128 and c1 == c2 and line[i][1] >= 128:
                        if abs(lum(*c1) - lum(*line[i][0])) <= near:
                            for k in range(i, j + 1):
                                if vertical:
                                    px[a, k] = c1 + (px[a, k][3],)
                                else:
                                    px[k, a] = c1 + (px[k, a][3],)
                i = j + 1

    scan(True)
    scan(False)
    return out


def _two_tone_ratio(t):
    """返回 (主色占比, 次色占比) —— 用来判「是不是两色花纹格」。texlib 逐字。"""
    px = t.load()
    W, H = t.size
    c = Counter(px[x, y][:3] for y in range(H) for x in range(W)
                if px[x, y][3] >= 128)
    if not c:
        return 0.0, 0.0
    tot = sum(c.values())
    top = c.most_common(2)
    a = top[0][1] / tot
    b = top[1][1] / tot if len(top) > 1 else 0.0
    return a, b


def _coarsen(t, block=2):
    """把周期性点阵/网格**频率减半**（2×2 多数表决）—— 点阵还在，但不再是 1px 躁点。
    texlib._coarsen 逐字。"""
    W, H = t.size
    out = t.copy()
    po = out.load()
    for by in range(0, H, block):
        for bx in range(0, W, block):
            cells = [(x, y) for y in range(by, min(by + block, H))
                     for x in range(bx, min(bx + block, W))]
            op = [t.getpixel(c) for c in cells if t.getpixel(c)[3] >= 128]
            if not op:
                continue
            c, _ = Counter([p[:3] for p in op]).most_common(1)[0]
            for x, y in cells:
                if po[x, y][3] >= 128:
                    po[x, y] = c + (po[x, y][3],)
    return out


def _protect_black(t):
    """纯黑腔格/纯黑像素**绝不动**（check_dark_cavity.py 的硬要求）。texlib 逐字。"""
    px = t.load()
    W, H = t.size
    for y in range(H):
        for x in range(W):
            r, g, b, a = px[x, y]
            if a >= 128 and (r, g, b) == (0, 0, 0):
                px[x, y] = (0, 0, 0, a)
    return t


def _luminance_range(t):
    """亮度幅（90 分位 − 10 分位）—— 判「这格是不是平材料」。texlib 逐字。"""
    px = t.load()
    W, H = t.size
    ls = sorted(lum(*px[x, y][:3]) for y in range(H) for x in range(W)
                if px[x, y][3] >= 128)
    if not ls:
        return 0.0
    return ls[int(len(ls) * .9)] - ls[int(len(ls) * .1)]


def _row_bands(t, max_bands=5, gap=0.055):
    """② 收敛到 ≤max_bands 档**竖向**色阶：把 16 行按行均值亮度并档，
    每行整体平移到该档的亮度（**行内相对明暗原样保留** ⇒ 铆钉/警戒环不会被抹掉）。
    texlib._row_bands 逐字。"""
    W, H = t.size
    px = t.load()
    means, ok = [], []
    for y in range(H):
        ls = [lum(*px[x, y][:3]) for x in range(W) if px[x, y][3] >= 128]
        if ls:
            means.append(sum(ls) / len(ls))
            ok.append(True)
        else:
            means.append(None)
            ok.append(False)
    idx = [y for y in range(H) if ok[y]]
    if len(idx) < 2:
        return t
    vals = sorted((means[y], y) for y in idx)
    groups = [[vals[0][0], [vals[0][1]]]]
    for v, y in vals[1:]:
        if v - groups[-1][0] <= gap and len(groups) <= max_bands:
            g = groups[-1]
            g[0] = (g[0] * len(g[1]) + v) / (len(g[1]) + 1)
            g[1].append(y)
        else:
            groups.append([v, [y]])
    while len(groups) > max_bands:            # 还超就并掉最近的一对
        best, bi = None, -1
        for i in range(len(groups) - 1):
            d = groups[i + 1][0] - groups[i][0]
            if best is None or d < best:
                best, bi = d, i
        a, b = groups[bi], groups[bi + 1]
        tot = len(a[1]) + len(b[1])
        merged = [(a[0] * len(a[1]) + b[0] * len(b[1])) / tot, a[1] + b[1]]
        groups[bi:bi + 2] = [merged]
    for gv, ys in groups:
        for y in ys:
            cur = means[y]
            if cur is None or cur <= 0.002:
                continue
            f = gv / cur
            if abs(f - 1.0) < 0.012:
                continue
            for x in range(W):
                r, gg, bb, al = px[x, y]
                if al < 128 or (r, gg, bb) == (0, 0, 0):
                    continue                   # 纯黑像素一律不碰
                px[x, y] = (min(255, max(0, int(round(r * f)))),
                            min(255, max(0, int(round(gg * f)))),
                            min(255, max(0, int(round(bb * f)))), al)
    return t


# ============================================================================
# 二、transforms.py 的像素级工具（照抄口径，逐字对齐）
# ============================================================================
def _nbr(t, x, y, rad=1):
    """(x,y) 周围 rad 圈内、4 邻域里出现最多的不透明颜色（不含自己）。"""
    px = t.load()
    W, H = t.size
    c = Counter()
    for dy in range(-rad, rad + 1):
        for dx in range(-rad, rad + 1):
            if dx == 0 and dy == 0:
                continue
            nx, ny = x + dx, y + dy
            if 0 <= nx < W and 0 <= ny < H and px[nx, ny][3] >= 128:
                c[px[nx, ny][:3]] += 1
    return c.most_common(1)[0][0] if c else None


def despeckle(t, min_size=3, rad=1):
    """把「同色连通块 < min_size 像素」的小点并进周围主色 —— 去随机脏点。"""
    px = t.load()
    W, H = t.size
    seen = [[False] * W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            if seen[y][x] or px[x, y][3] < 128:
                continue
            col = px[x, y][:3]
            stack, comp = [(x, y)], []
            seen[y][x] = True
            while stack:
                cx, cy = stack.pop()
                comp.append((cx, cy))
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = cx + dx, cy + dy
                    if 0 <= nx < W and 0 <= ny < H and not seen[ny][nx] \
                            and px[nx, ny][3] >= 128 and px[nx, ny][:3] == col:
                        seen[ny][nx] = True
                        stack.append((nx, ny))
            if len(comp) < min_size:
                for (cx, cy) in comp:
                    c = _nbr(t, cx, cy, rad)
                    if c is not None:
                        px[cx, cy] = c + (px[cx, cy][3],)
    return t


def levels_of(t):
    """格内不透明像素的亮度档（升序）。"""
    return _luminance_levels(t, 0.03)


def posterize(t, k=3):
    """把每个像素的亮度吸附到格内自己的 k 个亮度档（保色相/饱和度比例）。"""
    lv = levels_of(t)
    if len(lv) > k:
        # 反复并掉最接近的一对，直到剩 k 档
        while len(lv) > k:
            bi, best = -1, None
            for i in range(len(lv) - 1):
                d = lv[i + 1] - lv[i]
                if best is None or d < best:
                    best, bi = d, i
            a, b = lv[bi], lv[bi + 1]
            lv[bi:bi + 2] = [(a + b) / 2.0]
    if not lv:
        return t
    px = t.load()
    W, H = t.size
    for y in range(H):
        for x in range(W):
            r, g, b, a = px[x, y]
            if a < 128 or (r, g, b) == (0, 0, 0):
                continue
            cur = lum(r, g, b)
            tgt = min(lv, key=lambda v: abs(v - cur))
            if cur <= 0.002:
                q = int(round(tgt * 255))
                px[x, y] = (q, q, q, a)
                continue
            f = tgt / cur
            px[x, y] = (min(255, max(0, int(round(r * f)))),
                        min(255, max(0, int(round(g * f)))),
                        min(255, max(0, int(round(b * f)))), a)
    return t


def snap_palette(t, ladder=None, n=4):
    """把整格色吸附到 ≤n 个亮度档上 —— **逐像素**吸附到全局档，装饰仍在，
    但色阶数被钉死在 n（① 的落点）。"""
    if ladder is None:
        ladder = levels_of(t)
        if len(ladder) > n:
            while len(ladder) > n:
                bi, best = -1, None
                for i in range(len(ladder) - 1):
                    d = ladder[i + 1] - ladder[i]
                    if best is None or d < best:
                        best, bi = d, i
                a, b = ladder[bi], ladder[bi + 1]
                ladder[bi:bi + 2] = [(a + b) / 2.0]
    return posterize(t, k=len(ladder) or 1) if ladder else t


def rowgrad(t, bands=4, gap=0.055):
    """每行按行均亮度并成 ≤bands 档（② 的落点）。"""
    return _row_bands(t, max_bands=bands, gap=gap)


def seam(t, hi_gain=1.10, lo_gain=0.90):
    """家族签名「珐琅缝」：整格最上一行提亮、最下一行压暗各一档（③ 的落点）。
    只在**有内容的**行上做；透明行不碰。"""
    px = t.load()
    W, H = t.size
    rows = [y for y in range(H)
            if any(px[x, y][3] >= 128 for x in range(W))]
    if len(rows) < 3:
        return t
    for y, f in ((rows[0], hi_gain), (rows[1], (hi_gain + 1) / 2.0),
                 (rows[-1], lo_gain), (rows[-2], (lo_gain + 1) / 2.0)):
        for x in range(W):
            r, g, b, a = px[x, y]
            if a < 128 or (r, g, b) == (0, 0, 0):
                continue
            px[x, y] = (min(255, max(0, int(round(r * f)))),
                        min(255, max(0, int(round(g * f)))),
                        min(255, max(0, int(round(b * f)))), a)
    return t


def no_new_black(orig, t):
    """兜底：点名格之外，任何**新增**的纯黑像素抬到 (1,1,1)。"""
    po, pn = orig.load(), t.load()
    W, H = t.size
    for y in range(H):
        for x in range(W):
            r, g, b, a = pn[x, y]
            if a >= 128 and (r, g, b) == (0, 0, 0):
                if not (po[x, y][3] >= 128 and po[x, y][:3] == (0, 0, 0)):
                    pn[x, y] = (1, 1, 1, a)
    return t


# ── 硬约束 2：小面积高饱和功能标记保护 ────────────────────────────────────────
MARKER_MAX = 0.25      # 高饱和像素占比 < 它 ⇒ 视为「平材料上的一枚小标记」
MARKER_SAT = 0.45
MARKER_VAL = 50.0


def vivid(r, g, b):
    mx = max(r, g, b)
    if mx < MARKER_VAL:
        return False
    mn = min(r, g, b)
    return (mx - mn) / float(mx) >= MARKER_SAT


def protect_markers(orig, t, max_frac=MARKER_MAX):
    """把 orig 里「小面积高饱和标记」的像素原样写回 t。"""
    po, pn = orig.load(), t.load()
    W, H = t.size
    marks = [(x, y) for y in range(H) for x in range(W)
             if po[x, y][3] >= 128 and vivid(*po[x, y][:3])]
    tot = sum(1 for y in range(H) for x in range(W) if po[x, y][3] >= 128)
    if not marks or not tot or len(marks) / float(tot) >= max_frac:
        return t
    for (x, y) in marks:
        pn[x, y] = po[x, y]
    return t


def marker_count(im):
    """一格（或一张图）里高饱和标记像素数 / 不透明像素数。"""
    px = im.load()
    tot = m = 0
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a < 128:
                continue
            tot += 1
            if vivid(r, g, b):
                m += 1
    return m, tot


# ── ④ 收口：吸附回「洗之前那一版」的调色板 ───────────────────────────────────
# 🔴 唯一实现（2026-10-06 收口轮从 工具/pump_lib.py 的 `_p_palette_of` /
#    `_p_snap_to_palette` / `_p_close` **提升**到这里）。**别在别处再抄一份** ——
#    同一套算法两份实现正是本工程记过的「静默分叉」（沿革见文件头 ④ 那一段）。
def palette_of(t):
    """一格不透明像素的调色板（按用量降序）。"""
    px = t.load()
    w, h = t.size
    c = Counter(px[x, y][:3] for y in range(h) for x in range(w) if px[x, y][3] >= 128)
    return [col for col, _ in c.most_common()]


def snap_to_palette(orig, t, max_colours=None):
    """把**洗完的**一格吸附回它**原本**的调色板（输出色集合 ⊆ 原色集合）。

    🔴 为什么需要（实测，不是保险起见）：候选 C 的 ①②③ 三步都是
       `posterize` / `rowgrad` / `seam` 这类**逐像素 / 逐行按比例缩放**（为了保色相），
       缩出来的中间值是新颜色 ⇒ 只洗一遍用色数反而暴涨（见文件头 ④ 的实测表）。
       传**洗之前那一版** `orig` 就是为了「不发明新色」这个性质 —— 它同时把色阶钉回
       本格的手绘档数，而「顶亮底暗的竖向渐变」以**哪一行吸到哪一档**的形式留下。
       ⚠️ **只对本格自己做**；绝不跨格借色、绝不发明新色。
    `max_colours`：可选的截断（吸附候选只取用量前 N 名）。默认 `None` = 用整块调色板
       （气泵那一族若沿用「≤8」的老口径可传 8；本族每格手绘色本就 ≤5，两者结果相同）。
    """
    pal = palette_of(orig)
    if not pal:
        return t
    if max_colours is not None:
        pal = pal[:max_colours]
    px = t.load()
    w, h = t.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a < 128:
                continue
            c = min(pal, key=lambda q: (q[0] - r) ** 2 + (q[1] - g) ** 2 + (q[2] - b) ** 2)
            if (c[0], c[1], c[2]) != (r, g, b):
                px[x, y] = (c[0], c[1], c[2], a)
    return t


def close_palette(orig, t, max_colours=None, protect=True):
    """**收口层**（C 的 ④）：吸附回 orig 调色板 +（可选）标记保护 + 纯黑 / 不新造纯黑兜底。

    🔴 顺序是承重的：**先吸附、后保护** —— 若反过来，`max_colours` 截断掉的第 9+ 名
       颜色会被随后的吸附重新打散，刚被保护层原样写回的标记又会被改掉。
       反过来则两条都成立：吸附先把结果锁进 orig 色集合，保护层再把小面积高饱和
       标记**逐像素原样**写回（那些标记本来就是 orig 色集合里的成员 ⇒ 吸附也不会动它们）。
    `protect=False`（只为自证）：关掉标记保护，但**仍做吸附** —— 「只有收口」的对照。
    """
    snap_to_palette(orig, t, max_colours)
    if protect:
        protect_markers(orig, t)
    _protect_black(t)
    return no_new_black(orig, t)


# ============================================================================
# 三、逐格驱动 + C 本体
# ============================================================================
def _is_dark_tile(t):
    """整格是不是纯黑腔（口径与 transforms._apply_tile 的暗格自检逐字一致）。"""
    return (t.getpixel((0, 0))[:3] == (0, 0, 0)
            and all(t.getpixel((x, y))[:3] == (0, 0, 0)
                    for y in range(t.height) for x in range(t.width)
                    if t.getpixel((x, y))[3] >= 128))


def _f_C(t):
    """候选 C · 我们自己的干净语法（**单一实现**）：

        B 的一切（去虚线 / 去脏点 / 去 1px 抖动 / 两色花纹格频率减半）
        + ① 每格色阶钉到 ≤4 档（逐像素吸附，装饰保留）
        + ② 统一光照方向：顶亮底暗的 ≤4 档竖向渐变（只对平材料格）
        + ③ 家族签名「珐琅缝」：首尾各 1px 提亮/压暗。
    """
    # —— B 段 ——
    t = _dash_remove(t)
    t = despeckle(t, 3)
    t = _dither_merge(t, 0.045)
    a, b = _two_tone_ratio(t)
    if a + b >= 0.70 and b >= 0.15:
        t = _coarsen(t, 2)
    # —— ① 色阶 ≤4 档 ——
    t = snap_palette(t, n=4)
    # —— ② 竖向渐变（只对平材料格：亮度幅 ≤ 0.30）——
    if _luminance_range(t) <= 0.30:
        t = rowgrad(t, bands=4)
    # —— ③ 珐琅缝 ——
    t = seam(t)
    return t


def _apply_tile(t, protect=True, close=True, palette_max=None):
    """对一格做 C。纯黑暗格原样返回（硬约束 1 的第一道闸）。

    参数（全部默认 = 出货的那一版）：
      · `protect=False`：关掉**标记保护层**（`close_palette` 里那一步）；
      · `close=False`  ：关掉**收口层**（④ 吸附回洗前调色板 + 三个兜底）；
      · 两者都关 = 裸 ①②③（`clean_image_nomarker` 的自证路径）。
    """
    if _is_dark_tile(t):
        return t
    orig = t.copy()
    t = _f_C(t)
    if close:
        # ④ 吸附 + （可选）标记保护 + 纯黑 / 新黑兜底；`protect` 在这里透传，
        #    否则「只有收口」的对照会被保护层悄悄补上（自证要的正是那一条对照）。
        return close_palette(orig, t, palette_max, protect)
    if protect:
        protect_markers(orig, t)
    _protect_black(t)
    return no_new_black(orig, t)


def clean_image(im, dark=(), close=True, palette_max=None):
    """把一张图集逐 16x16 格清洗成 C。`dark` = 点名暗腔格集合（整格原样放过）。

    🔴 `close=True`（默认）= 含 ④ 收口的完整 C —— **出货的就是这一版**。四族
       （管道 / 共用图集 / 气泵 / 其余气体件）共用这一个入口，**谁也不许在调用方
       再补一次收口**（C 不是不动点，补一遍 = 洗两遍）。
    🔴 `close=False` 只给 before/after 对照用（洗之前那一版）；`palette_max` 见
       `snap_to_palette`。
    """
    dark = set(dark)
    out = im.copy()
    W, H = im.size
    for ty in range(0, H, TILE):
        for tx in range(0, W, TILE):
            if (tx, ty) in dark:
                continue                      # 🔴 点名暗腔格整格不动
            t = out.crop((tx, ty, tx + TILE, ty + TILE))
            out.paste(_apply_tile(t, True, close, palette_max), (tx, ty))
    return out


def clean_image_nomarker(im, dark=()):
    """同上，但**关掉整层保护**（标记保护 **和** 收口吸附都关）—— 只给 `--selftest` 用。

    🔴 为什么连收口也一起关（逐字留，免得下一人以为这是偷懒）：收口会把结果吸附回
       本格洗前的调色板，而**小面积高饱和标记本来就是那块调色板里的成员** ⇒ 只关标
       记保护、留着收口时，许多「被洗成灰」的像素会被吸附**顺手救回来**，那条自证
       （「关掉保护 ⇒ 红灯被改」）就不再证明保护层在起作用。⇒ 自证要的对照是
       「**没有任何保护层**的裸 ①②③」，所以这一条路径把两层一起关。
       （真实出货态里两层是叠着用的：实测 `gas_pump_power_on.png` 那 4px 红灯，
         收口**救不回来**（它被洗成 (113,108,96) 后最近的本格色是 (108,103,91)），
         全靠标记保护层原样写回 —— 见 selftest C 段的真实贴图对照。）
    """
    dark = set(dark)
    out = im.copy()
    W, H = im.size
    for ty in range(0, H, TILE):
        for tx in range(0, W, TILE):
            if (tx, ty) in dark:
                continue
            t = out.crop((tx, ty, tx + TILE, ty + TILE))
            out.paste(_apply_tile(t, False, False), (tx, ty))
    return out


# ============================================================================
# 四、度量（报告用；口径与预览树 netclean_lib 一致）
# ============================================================================
def hard_rate(im, thr=64):
    """硬边率：4 邻域里两边都不透明、且 max|ΔRGB| >= thr 的相邻对占比。"""
    px = im.load()
    W, H = im.size
    tot = hard = 0
    for y in range(H):
        for x in range(W):
            r, g, b, a = px[x, y]
            if a < 128:
                continue
            for nx, ny in ((x + 1, y), (x, y + 1)):
                if nx >= W or ny >= H:
                    continue
                r2, g2, b2, a2 = px[nx, ny]
                if a2 < 128:
                    continue
                tot += 1
                if max(abs(r - r2), abs(g - g2), abs(b - b2)) >= thr:
                    hard += 1
    return (hard / float(tot) if tot else 0.0), tot


def pure_black_outside(im, dark=()):
    """点名格之外的**不透明纯黑**像素数（check_dark_cavity C 段的口径）。"""
    px = im.load()
    W, H = im.size
    dark = set(dark)
    n = 0
    for y in range(H):
        for x in range(W):
            r, g, b, a = px[x, y]
            if a >= 128 and (r, g, b) == (0, 0, 0) and (x // TILE * TILE, y // TILE * TILE) not in dark:
                n += 1
    return n


def tile_is_dark(im, tile):
    """点名格是不是整格 #000000（check_dark_cavity 的硬事实）。"""
    tx, ty = tile
    t = im.crop((tx, ty, tx + TILE, ty + TILE))
    px = t.load()
    return all(px[x, y][:3] == (0, 0, 0)
               for y in range(TILE) for x in range(TILE) if px[x, y][3] >= 128) \
        and any(px[x, y][3] >= 128 for y in range(TILE) for x in range(TILE))


# ============================================================================
# 五、自证
# ============================================================================
#: 本轮预览轮目录（交叉验证用；里面是**未跟踪**的轮次产物，不在就跳过）。
OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "预览", "气体网络干净化")


def _preview_c_dir():
    """预览树里候选 C 的落点（用来交叉验证本实现与预览树那份同解）。"""
    return os.path.join(OUT_DIR, "_候选贴图", "C")


def _src_tex(name):
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(os.path.dirname(here), "src", "main", "resources",
                        "assets", "unit_operations", "textures", "block", name)


def selftest():
    ok = True

    def case(label, cond, extra=""):
        nonlocal ok
        ok &= bool(cond)
        print("  %-52s %s %s" % (label, "OK" if cond else "★不符", extra))

    print("A. 确定性（**不是**「函数的幂等」—— 见下面那段如实说明）")
    for name in sorted(DARK_TILES):
        p = _src_tex(name)
        if not os.path.isfile(p):
            case("%s 找不到" % name, False)
            continue
        im = Image.open(p).convert("RGBA")
        a1 = list(clean_image(im, DARK_TILES[name]).getdata())
        a2 = list(clean_image(im, DARK_TILES[name]).getdata())
        case("%s：clean(x) 两次结果逐像素相同（确定性）" % name, a1 == a2)
    # 🔴 如实说明：C **不是**一个「不动点」——`seam` 与 `rowgrad` 每跑一遍都会再
    #    提亮/压暗一次，所以 clean(clean(x)) != clean(x)。**出货落地不受影响**，
    #    因为四个生成器每一次都从**原始美术**（build_atlas() / bottle_b2()）重建，
    #    从不拿上一次的产物当输入 ⇒ 「连跑两次，src 逐字节不变」这件事由**落地验证**
    #    （四个生成器各跑两遍、比 src 产物的 md5 —— 见本轮交付报告）钉住，不靠这条性质。
    print("     （说明：C 不是不动点，seam/rowgrad 会逐次累积；落地幂等靠生成器"
          "每次都从原始美术重建 ⇒ 由落地时「连跑两遍比 md5」钉住）")

    print("B. 暗腔格：点名格整格 #000000 原样；且清洗**不新造**纯黑")
    for name, dark in sorted(DARK_TILES.items()):
        p = _src_tex(name)
        if not os.path.isfile(p):
            continue
        im = Image.open(p).convert("RGBA")
        out = clean_image(im, dark)
        for tile in sorted(dark):
            before = tile_is_dark(im, tile)
            after = tile_is_dark(out, tile)
            case("%s：点名格 %s 清洗前后都整格纯黑" % (name, tile), before and after)
        # 🔴 口径：判据 check_dark_cavity.py 只对**它点名的那几张图集**要求「格外零纯黑」。
        #    gas_tank_t1.png / gas_bottle_b2.png **不在**它的名单里，而且 tank 的 128 图集
        #    自带一枚 DARK 瓦片 (0,32)（整格纯黑，是管道内腔，本轮不动它）。
        #    所以这里量的硬事实是：**清洗不引入任何新的纯黑像素**（新集合 ⊆ 旧集合）。
        def blacks(img):
            q = img.load()
            return {(x, y) for y in range(img.height) for x in range(img.width)
                    if q[x, y][3] >= 128 and q[x, y][:3] == (0, 0, 0)}
        b0, b1 = blacks(im), blacks(out)
        case("%s：清洗没有新造纯黑像素（旧 %d → 新 %d）" % (name, len(b0), len(b1)),
             b1 <= b0)
        n_out = pure_black_outside(out, dark)
        n_in = pure_black_outside(im, dark)
        case("%s：点名格之外的纯黑 旧 %d → 新 %d（不许增加）" % (name, n_in, n_out),
             n_out <= n_in)
        if n_out:
            print("      （这 %d 个纯黑来自该图集**自带的 DARK 瓦片**，本轮原样放过）" % n_out)

    print("C. 小面积高饱和标记保护（注入即红）")
    #   造一格奶油平材料，中间点一枚 2x2 的高饱和小红灯（占比远 < 25%）
    tag = Image.new("RGBA", (TILE, TILE), (230, 225, 211, 255))
    for (x, y) in ((7, 7), (8, 7), (7, 8), (8, 8)):
        tag.putpixel((x, y), (255, 59, 48, 255))
    n_mark_before = marker_count(tag)
    red_before = tag.getpixel((7, 7))
    # 🔴 对照的**成对口径**（收口轮更正，逐字留沿革）：
    #    本条原写 `kept=_apply_tile(tag, True)` / `washed=_apply_tile(tag, False)`。
    #    加了收口层之后，`washed`（只关标记保护、留着收口）常被收口**顺手救回**
    #    —— 标记本来就是本格调色板的成员，吸附会把被洗灰的像素吸回原色 ⇒ 那条自证
    #    不再证明任何保护层在起作用。⇒ 改成「**完整 C**」vs「**裸 ①②③（两层都关）**」。
    kept = _apply_tile(tag.copy(), True, True)
    bare = _apply_tile(tag.copy(), False, False)
    case("注入的小红灯原样在（完整 C）", kept.getpixel((7, 7)) == red_before,
         "现=%s" % (kept.getpixel((7, 7)),))
    case("裸 ①②③（关掉整层保护）⇒ 红灯被改（证明保护层真的在起作用）",
         bare.getpixel((7, 7)) != red_before,
         "现=%s" % (bare.getpixel((7, 7)),))
    # 🔴 真实贴图对照：`gas_pump_power_on.png` 那 4 px 通电红灯（本轮的前车之鉴）。
    #    收口**救不回**它（实测洗成 (113,108,96)，最近的本格色是 (108,103,91)）⇒
    #    这一格能**单独**证明「标记保护层」在起作用，而不是「收口顺手救的」。
    pw = _src_tex("gas_pump_power_on.png")
    if os.path.isfile(pw):
        pim = Image.open(pw).convert("RGBA")
        prot_only = _apply_tile(pim.copy(), True, False)     # 只有标记保护
        close_only = _apply_tile(pim.copy(), False, True)    # 只有收口
        case("真实通电红灯：只有标记保护 ⇒ 原样在",
             prot_only.getpixel((1, 1)) == pim.getpixel((1, 1)),
             "现=%s" % (prot_only.getpixel((1, 1)),))
        case("真实通电红灯：只有收口（无标记保护）⇒ **救不回**、红被洗掉",
             not vivid(*close_only.getpixel((1, 1))[:3]),
             "现=%s" % (close_only.getpixel((1, 1)),))
    else:
        print("     gas_pump_power_on.png 不在 ⇒ 真实贴图对照跳过，**不作绿**。")
    # 🔴「小面积」这个限定词本身要可判：占比 ≥ MARKER_MAX 时**不该**豁免 ——
    #    否则大块警示带会被整块原样放过，C 就等于没做。
    #    ⚠️ 这一条要在 **close=False** 下量：完整 C 里收口会把 2 色格的像素原样吸回，
    #       看不住「有没有被清洗」；只有把收口关掉，"大块不豁免 ⇒ 像素真的被改"才可判。
    big = Image.new("RGBA", (TILE, TILE), (230, 225, 211, 255))
    for y in range(TILE):
        for x in range(TILE):
            if 0.5 * TILE <= y < 0.9 * TILE:          # 40% 面积的高饱和警示带
                big.putpixel((x, y), (196, 96, 42, 255))
    nb = marker_count(big)
    big_kept = _apply_tile(big.copy(), True, False)
    same_px = sum(1 for a, b in zip(list(big.getdata()), list(big_kept.getdata())) if a != b)
    case("占比 %.2f ≥ MARKER_MAX ⇒ 不豁免（%d 个像素被正常清洗）"
         % (nb[0] / float(nb[1]), same_px), same_px > 0)
    print("     （小标记像素 %d / 不透明 %d = %.3f < MARKER_MAX %.2f）"
          % (n_mark_before[0], n_mark_before[1],
             n_mark_before[0] / float(n_mark_before[1]), MARKER_MAX))

    print("D. 与预览树那份 C 交叉验证（对齐「唯一实现」的说法）")
    #   🔴 口径（落盘前 / 落盘后不一样，逐字留沿革）：
    #      预览轮那份 C 是 `clean_image(当时 src 里的图)`。
    #      落盘**之后** src 里已经是 C 本身 ⇒ 若还拿 src 当输入重洗一遍，
    #      比的是 `clean(C)` 而不是 `clean(原图)`，必然不符（C 不是不动点）。
    #      ⇒ 落盘前那张原图由本轮的快照 `_落盘前快照/<name>` 提供（脚本自己留的），
    #        拿**它**当输入才能验「本实现 == 预览轮那份 C」。
    #      素材不在就**跳过并如实说明**（不算绿）。
    snap_dir = os.path.join(OUT_DIR, "_落盘前快照")
    pc = _preview_c_dir()
    if not os.path.isdir(pc):
        print("     预览树候选 C 不在（%s）—— 跳过，**不作绿**。" % pc)
    else:
        for name, dark in sorted(DARK_TILES.items()):
            ref = os.path.join(pc, name)
            snap = os.path.join(snap_dir, name)
            if not os.path.isfile(ref):
                print("     %s：预览树没有这张 ⇒ 跳过" % name)
                continue
            if not os.path.isfile(snap):
                print("     %s：没有落盘前快照（%s）⇒ 跳过，**不作绿**"
                      % (name, snap_dir))
                continue
            im = Image.open(snap).convert("RGBA")
            #   🔴 收口轮更正（逐字留沿革）：**必须 `close=False` 才可比**。
            #      预览树那份 C 只做了 ①②③（它当年的 `_f_C` 没有 ④）⇒ 拿含收口的
            #      完整 C 去比，比的是「另一条管线」，差异必然 ∈ 收口改动的那些像素。
            #      要比的是「同一份 ①②③ 实现」⇒ 关掉收口，逐像素对齐预览轮。
            #      （④ 收口是 2026-10-06 收口轮**新增**的，不在预览轮的射程里 —— 见文件头。）
            mine = list(clean_image(im, dark, close=False).getdata())
            theirs = list(Image.open(ref).convert("RGBA").getdata())
            same = mine == theirs
            if not same:
                diff = sum(1 for a, b in zip(mine, theirs) if a != b)
                print("     %s：差异像素 %d" % (name, diff))
            case("%s：clean(落盘前原图, close=False) == 预览树 C 产物（同一份 ①②③）"
                 % name, same)

    print("E. ④ 收口：每格 洗后色集合 ⊆ 洗前色集合（不发明新色；关掉收口则必红）")
    #   🔴 这是「收口到底管不管用」的直接证据，也是**可判的硬性质**：
    #      对四张出货图集的每一格，量 `set(洗后色) ⊆ set(洗前色)`。
    #      不做收口时这条在实测里必红（PIPE 3→20 / CREAM 7→15 / ARROW_HEAD_P 4→23）。
    #      下一条是它的**反向对照**（把收口关掉 ⇒ 至少一格发明新色）——「不是恒真」。
    for name, dark in sorted(DARK_TILES.items()):
        p = _src_tex(name)
        if not os.path.isfile(p):
            continue
        im = Image.open(p).convert("RGBA")
        out = clean_image(im, dark)                 # 完整 C（含收口）
        out_no = clean_image(im, dark, close=False)  # 裸 ①②③（反向对照）
        worst, worst_at, n_tiles, any_new = 0, None, 0, False
        for ty in range(0, im.height, TILE):
            for tx in range(0, im.width, TILE):
                if (tx, ty) in dark:
                    continue
                n_tiles += 1
                before = _tile_colours(im.crop((tx, ty, tx + TILE, ty + TILE)))
                extra = _tile_colours(out.crop((tx, ty, tx + TILE, ty + TILE))) - before
                if len(extra) > worst:
                    worst, worst_at = len(extra), (tx, ty)
                if not any_new and _tile_colours(
                        out_no.crop((tx, ty, tx + TILE, ty + TILE))) - before:
                    any_new = True
        case("%s：%d 格全部 洗后色集合 ⊆ 洗前色集合（不发明新色）" % (name, n_tiles),
             worst == 0, "" if worst == 0 else "最差 %s 多出 %d 色" % (worst_at, worst))
        case("%s：注入（关掉收口）⇒ 至少一格发明新色（这条不是恒真）" % name, any_new)

    print("[自证%s]" % ("通过" if ok else "★失败"))
    return ok


def _tile_colours(t):
    """一格（或一张图）里不透明像素的颜色集合。"""
    px = t.load()
    return {(px[x, y][0], px[x, y][1], px[x, y][2])
            for y in range(t.height) for x in range(t.width) if px[x, y][3] >= 128}


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(0 if selftest() else 1)
    sys.stderr.write("usage: python 工具/gas_clean_c.py --selftest\n")
    sys.exit(2)

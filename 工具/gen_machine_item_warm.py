#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_machine_item_warm.py —— 旧机床结构件【物品图标】的暖调候选（只出预览；历史生成器）
================================================================================

背景（一手核实，2026-10-03）
----------------------------
`textures/item/` 下 8 张机床结构件图标还是旧冷灰绿（灰件 ramp
`#191920 / #60635F / #828784 / #8F9691 / #4A4A4A …`），而它们对应的
机床方块贴图在 src 里已经是暖调 A 版（md5 与 `预览/机床换色/A/textures/` 逐字节相同）
→ 在创造栏 / JEI 里与 `machine_tool` / `lathe` 的 3D 方块图标摆在一起明显偏冷。

这组图标（= 搬运脚本 `工具/迁移机床美术资产.py` 的资产，`coolant_unit` 除外：
它不在 `MACHINE_ITEM_IDS` 里，是后加件）。

🔴 2026-12-31 旧机床孤品清理：machine_bed 床身 / machine_column 立柱 / work_table 工作台 /
spindle_headstock 主轴箱 已注销并删除，ITEMS 同步移除这 4 项。现仅保留历史记录：
machine_base_assembly 基础总成 / machine_head_assembly 主轴总成 / machine_enclosure 防护罩 /
coolant_unit 冷却润滑单元（后 3 项已于 2026-12-30 注销，见 DELETED_20261230；当前唯一可落盘条目
是 machine_base_assembly）。下方其余「8 张 / 8 件」文案是清理前的历史预览说明，未随本次清理改写。

做法（为什么不是 `gen_recolor.py` 那条路）
------------------------------------------
`预览/机床换色/gen_recolor.py` 的映射是给连续明暗的方块贴图写的，它有一个
「饱和像素 → 锚点色」的 accent 分支：`accent_color()` 只按 `L>0.52 / L<0.30`
三档取值 → 同族的多个橙色会被压成同一个色（实测：`coolant_unit` 的
`#C06A3C`+`#8A4A28` 双双变 `#C4602A`；`machine_head_assembly` 的
`#CEA05A/#F7CB6C/#FFEB8C` 三档琥珀全变 `#F0C252`）——那会改掉图标的分区。

物品图标是平涂离散色板（每张只有 5~10 个色），所以这里改用
保亮度的色相重映射：

    目标色 = 在 A 版暖 ramp 上，取与源像素亮度相同的那一点

* 灰 / 灰绿 / 冷蓝（非暖色）→ 走 BODY ramp（暖炭→暖钢→奶油，8 个锚点全来自
  `工具/gen_pools.py` 的声明常量）
* 暖色（`R>B` 且 `max-min>30`）→ 走 ACCENT ramp（烧橙 `#96481E`→`#C4602A`→
  芥末 `#C29B3C`→`#F0C252`→奶油 `#F2EEE3`；`#F0C252` = A 管线自己对亮橙的提亮式
  `base*1.18+12`，见 `gen_recolor.py:accent_color`）

亮度不变 → 映射对亮度严格单调 → 单射 → 同色等价类（= 轮廓与分区）逐像素不变。
没有发明新色：所有目标都落在「`gen_pools.py` 声明锚点」或「这些锚点之间的插值」上，
而方块 A 版贴图本身就是这么做的（例：`lathe_top.png` 主色 `#746F61` 不是声明锚点，是插值）。

两个候选
--------
* 候选A「全暖」：所有像素按上面一条规则映射。冷蓝（窗/冷却液）也一并暖化。
* 候选B「暖件 + 功能冷色保留 + 对比 +8%」：暖色件同上但亮度先过一道
  `+8%` 对比（绕中点 0.5 拉开）；`B>R` 的功能冷色原样保留（防护罩的玻璃窗、
  冷却单元的冷却液视窗 —— 它们是"材质指示色"，不是机床件本体）。
  8 张里只有 `machine_enclosure` 与 `coolant_unit` 含这类像素，其余 6 张 B = A + 对比。

判据（每条都做注入自证，`--selftest`）
--------------------------------------
* C1 尺寸/透明掩码不变：候选与源同尺寸；alpha 掩码逐字节相同（哈希）。
* C2 分区不变（最要紧）：对不透明像素，`src[i]==src[j]  <=>  cand[i]==cand[j]`
  —— 等价于「色板映射是单射」。这是「换色，不是重画」的可量形式。
* C3 暖化可量：不透明像素 `mean(R−B) > 0`（相对源至少 +8）。
* C4 冷灰锚点归零：两条一起报 ——
  ① 旧口径 `#656965±4` 命中（ 这条对 8 张图改前就恒为 0 → 是假绿，只作留痕）；
  ② 新口径：`G 主导灰`（`max-min<=30 且 G>R 且 G>B`）像素 = 0，且 `#60635F±4` 命中 = 0。
* C5 孤立像素率 ≤ 0.0664（工程既有「方块类」口径；8 张源图实测 0.0000~0.0556，
  本来就在线内 → 该口径对它们适用，不需要另立）—— 且候选不得比源更差。
* C6 不发明新色：候选里每个色，到参考集
  `预览/机床换色/A/textures/*.png 的全部不透明色 ∪ gen_pools 声明锚点`
  的最近 RGB 距离必须 ≤ `--max-anchor-dist`（默认 8）。

用法
----
    python 工具/gen_machine_item_warm.py                 # 生成预览到 预览/物品换暖/
    python 工具/gen_machine_item_warm.py --selftest      # 只跑注入自证（不写预览）
    python 工具/gen_machine_item_warm.py --root <dir>    # 审另一棵树（薄封装口径）
    python 工具/gen_machine_item_warm.py --land          #  落盘覆盖 src（默认关闭）
    python 工具/gen_machine_item_warm.py --land --only coolant_unit

退出码：0 正常；1 判据不过；2 参数/环境错误（绝不"无参数就静默 exit 0"）。
"""

import argparse
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
from collections import Counter, OrderedDict

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NS = "unit_operations"
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", NS)
ITEM_TEX = os.path.join(ASSETS, "textures", "item")
A_TEX = os.path.join(ROOT, "预览", "机床换色", "A", "textures")
GEN_POOLS = os.path.join(HERE, "gen_pools.py")
DEF_OUT = os.path.join(ROOT, "预览", "物品换暖")

ITEMS = [
    # 2026-12-31 旧机床孤品清理：已删 machine_bed / machine_column / work_table / spindle_headstock
    ("machine_base_assembly", "基础总成", "machine_tool_bottom.png"),
    ("machine_head_assembly", "主轴总成", "machine_tool_cast_light_z.png"),
    ("machine_enclosure", "防护罩", "lathe_side.png"),
    ("coolant_unit", "冷却润滑单元", "machine_tool_coolant.png"),
]

ISO_MAX = 0.0664          # 工程既有「方块类」孤立像素率口径
SAT = 30                  # 判「点缀/暖色」的 chroma 阈值（同 gen_recolor.ACC_SAT）
WARM_DELTA_MIN = 8.0      # C3：候选 mean(R-B) 至少要比起源高这么多


# ─────────────────────────────────────────────────────────── 色板（全部来自声明常量）
def load_palette():
    txt = open(GEN_POOLS, encoding="utf-8").read()
    pal = {}
    for m in re.finditer(r'^\s*([A-Z0-9_]+)\s*=\s*"(#[0-9A-Fa-f]{6})"', txt, re.M):
        pal[m.group(1)] = m.group(2)
    for m in re.finditer(
            r'^\s*([A-Z0-9_]+(?:\s*,\s*[A-Z0-9_]+)+)\s*=\s*\(([^)]*)\)', txt, re.M):
        names = [n.strip() for n in m.group(1).split(",")]
        vals = re.findall(r'"(#[0-9A-Fa-f]{6})"', m.group(2))
        for n, v in zip(names, vals):
            pal[n] = v
    for m in re.finditer(
            r'^\s*([A-Z0-9_]+(?:\s*,\s*[A-Z0-9_]+)+)\s*=\s*((?:"#[0-9A-Fa-f]{6}"\s*,?\s*)+)',
            txt, re.M):
        names = [n.strip() for n in m.group(1).split(",")]
        vals = re.findall(r'"(#[0-9A-Fa-f]{6})"', m.group(2))
        for n, v in zip(names, vals):
            pal.setdefault(n, v)
    for n, v in (("METAL_HI", "#D8D2C2"), ("METAL", "#A8A292"), ("METAL_LO", "#7C7768")):
        pal.setdefault(n, v)
    return pal


P = load_palette()


def H(s):
    s = s.lstrip("#")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


def lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def clip255(v):
    return 0 if v < 0 else (255 if v > 255 else int(round(v)))


# A 管线自己的「亮橙提亮」式（gen_recolor.accent_color 里 L>0.52 那一支）
_m = H(P["MUSTARD"])
MUSTARD_HI = tuple(min(255, int(v * 1.18 + 12)) for v in _m)

# BODY：暖炭 → 暖钢 → 奶油（= 预览/机床换色/A 的 ramp 前 8 项，gen_recolor.VERSIONS["A"]["ramp"]）
BODY_RAMP = [H(P[k]) for k in ("CHAR_DEEP", "CHAR", "CHAR_HI", "METAL_LO",
                               "METAL", "CREAM_LO", "CREAM", "CREAM_HI")]
# ACCENT：烧橙暗 → 烧橙 → 芥末/黄铜 → 芥末提亮 → 奶油高光
#  这一族用"吸附到最近锚点"而不是插值：A 家族的橙色锚只有 4~5 个，
#    插值会掉进家族空洞（实测插值出来的 #F0CD75 离最近 A 色 35 → 那是"新色"）。
#    5 个锚的亮度 = 75.6 / 94.5 / 156.7 / 201.2 / 238.2（间距 19~62，足以把本 8 张图里
#    出现的每一个暖色档位分开 —— 实测 0 合并）。
ACCENT_RAMP = [H(P["ORANGE_LO"]), H(P["ORANGE"]), H(P["MUSTARD"]),
               MUSTARD_HI, H(P["CREAM_HI"])]
# A 家族自身的分辨率（A/textures 里相邻色的最大最近邻距离，实测 3；排除 2 个离群点后）
FAMILY_RESOLUTION = 3


def ramp_by_lum(target, ramp):
    """在 ramp 上取亮度 == target 的那一点（亮度沿线段是线性的 → 可精确反解）。"""
    ls = [lum(c) for c in ramp]
    if target <= ls[0]:
        return ramp[0]
    if target >= ls[-1]:
        return ramp[-1]
    for i in range(len(ramp) - 1):
        if ls[i] <= target <= ls[i + 1]:
            span = ls[i + 1] - ls[i]
            f = 0.0 if span == 0 else (target - ls[i]) / span
            return tuple(clip255(ramp[i][k] + (ramp[i + 1][k] - ramp[i][k]) * f)
                         for k in range(3))
    return ramp[-1]


def is_warm_accent(c):
    return (max(c) - min(c)) > SAT and c[0] > c[2]


COOL_MIN = 12     # B 必须比 R 高这么多才算「功能冷色」（排除 #191920 这种 B-R=7 的近黑）

# ── 候选 C 用：本 mod **自己的**冷却液流体（`textures/block/coolant_still.png`）的色板
COOLANT_TEX = os.path.join(ASSETS, "textures", "block", "coolant_still.png")
CREATE_GLASS_RB = -27.8     # Create 玻璃/视窗族实测 mean(R−B)
MOD_COOLANT_RB = -85.2      # 本 mod 冷却液流体实测 mean(R−B)


def is_cool_func(c):
    """功能冷色：明显偏蓝（玻璃窗 / 冷却液），不是"B 恰好高 1 档"。

     阈值 12 的依据（实测本 8 张图里全部 20 个源色）：
      真正当"冷色"用的只有 `#2B3A4A (B-R=31)`、`#6E7C86 (24)`、`#9AA8B0 (22)`；
      而近黑描边 `#191920` 只有 `B-R=7`、灰绿 `#8F9691`/`#828784` 只有 `2` ——
      它们不是功能冷色，必须一起暖化。阈值取 12 正好把两组分开（22 vs 7）。
    """
    return (c[2] - c[0]) >= COOL_MIN


def contrast(t, gain):
    """绕中点 0.5 的对比增益；t 为 0..255。"""
    v = 127.5 + (t - 127.5) * gain
    return 0.0 if v < 0 else (255.0 if v > 255 else v)


def snap_by_lum(target, ramp):
    """在 ramp 里取亮度最接近的那一个锚点（不插值）。"""
    return min(ramp, key=lambda a: abs(lum(a) - target))


def map_color(c, keep_cool=False, gain=1.0):
    """源色 → 暖色（保亮度色相重映射）。返回 (目标色, 是否保留原色)。

    * 灰/灰绿/冷蓝（BODY）→ 沿 BODY ramp 按亮度插值（A 灰云分辨率 3，插值误差 ≤1）
    * 暖色（ACCENT）   → 吸附到最近的 ACCENT 锚点（A 橙锚稀疏，插值=新色）
    """
    if keep_cool and is_cool_func(c):
        return c, True
    t = contrast(lum(c), gain)
    if is_warm_accent(c):
        return snap_by_lum(t, ACCENT_RAMP), False
    return ramp_by_lum(t, BODY_RAMP), False


def coolant_ramp():
    """本 mod 冷却液流体的色板，按亮度排序（= 候选 C 窗色的锚点族）。"""
    from PIL import Image
    im = Image.open(COOLANT_TEX).convert("RGBA")
    cols = sorted({c[:3] for c in im.getdata() if c[3] > 0}, key=lum)
    return cols


def build_candidate_c(name, src_px, candB_px, ramp):
    """候选 C = 候选 B，**只把 `coolant_unit` 那 40 px 视窗**换成本 mod 冷却液的青绿。

    其余 7 件逐像素原样拷贝 ⇒ 与候选 B **逐字节相同**（汇报里用 md5 证）。
    """
    if name != "coolant_unit":
        return list(candB_px), False
    out = list(candB_px)
    hit = 0
    for i, c in enumerate(src_px):
        if c[3] > 0 and is_cool_func(c[:3]):
            t = ramp_by_lum(lum(c[:3]), ramp)
            out[i] = (t[0], t[1], t[2], c[3])
            hit += 1
    return out, True


def palette_of(px):
    return OrderedDict((c, None) for c in px if c[3] > 0)


def build_table(src_px, keep_cool=False, gain=1.0):
    table = {}
    for c in palette_of(src_px):
        table[c[:3]] = map_color(c[:3], keep_cool, gain)
    return table


def apply_table(px, table):
    """返回 (候选像素, 暖化掩码)。掩码 True = 该 px 被改过（未保留）。"""
    out, mask = [], []
    for c in px:
        if c[3] == 0:
            out.append((0, 0, 0, 0))
            mask.append(False)
            continue
        t, kept = table[c[:3]]
        out.append((t[0], t[1], t[2], c[3]))
        mask.append(not kept)
    return out, mask


# ───────────────────────────────────────────────────────────────────── 判据
def alpha_md5(px):
    return hashlib.md5(bytes(1 if c[3] > 0 else 0 for c in px)).hexdigest()


def partition_signature(px):
    """把不透明像素按 RGB 分成等价类；返回 (每个像素的类号 tuple, 类数)。"""
    idx, lab = {}, []
    for c in px:
        if c[3] == 0:
            lab.append(-1)
            continue
        k = c[:3]
        if k not in idx:
            idx[k] = len(idx)
        lab.append(idx[k])
    return tuple(lab), len(idx)


def iso_rate(px, W, H):
    n = t = 0
    for y in range(H):
        for x in range(W):
            c = px[y * W + x]
            if c[3] == 0:
                continue
            t += 1
            same = False
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < W and 0 <= ny < H:
                        q = px[ny * W + nx]
                        if q[3] > 0 and q[:3] == c[:3]:
                            same = True
            if not same:
                n += 1
    return (n / t if t else 0.0), n, t


def g_dom_grey_px(px):
    """G 主导灰（= "G 高一档的冷灰绿"）：低彩度且 G 严格高于 R 与 B。"""
    n = 0
    for c in px:
        if c[3] == 0:
            continue
        mx, mn = max(c[:3]), min(c[:3])
        if mx - mn <= 30 and c[1] > c[0] and c[1] > c[2]:
            n += 1
    return n


def anchor_hits(px, color, tol=4):
    return sum(1 for c in px if c[3] > 0 and all(
        abs(c[i] - color[i]) <= tol for i in range(3)))


def mean_rb(px):
    op = [c for c in px if c[3] > 0]
    return (sum(c[0] - c[2] for c in op) / len(op)) if op else 0.0


def load_reference_colors(root=A_TEX):
    """参考集：预览/机床换色/A/textures 的不透明色 ∪ gen_pools 声明锚点。"""
    ref = set(H(v) for v in P.values() if re.match(r"^#[0-9A-Fa-f]{6}$", v))
    if os.path.isdir(root):
        from PIL import Image
        for fn in sorted(os.listdir(root)):
            if fn.lower().endswith(".png"):
                im = Image.open(os.path.join(root, fn)).convert("RGBA")
                for c in im.getdata():
                    if c[3] > 0:
                        ref.add(c[:3])
    return sorted(ref)


def max_anchor_dist(colors, ref):
    worst, worst_c = 0.0, None
    for c in colors:
        d = min(max(abs(c[0] - r[0]), abs(c[1] - r[1]), abs(c[2] - r[2])) for r in ref)
        if d > worst:
            worst, worst_c = d, c
    return worst, worst_c


# ───────────────────────────────────────────────────────────────────── 主流程
BASELINE_DIR = os.path.join(DEF_OUT, "_baseline")


def ensure_baseline():
    """🔴 把 **git HEAD 里的原始 8 张**抽到 `预览/物品换暖/_baseline/`（只读 `git show`，不 checkout）。

    为什么必须这么做（本轮真实踩到）：
    `src` 那 8 张**已经被落成候选 B 了** ⇒ 再把它当「旧」基线跑，会得到
    「旧 = 已落盘的 B」、候选 = 对 B 再映射一遍的垃圾 —— **整棵预览树静默失效**。
    所以基线一律从 `git HEAD` 取，并且**逐张校验**（`src` 与基线不同就大声报出来）。
    """
    os.makedirs(BASELINE_DIR, exist_ok=True)
    md5s = {}
    for name, _cn, _b in ITEMS:
        rel = "src/main/resources/assets/unit_operations/textures/item/%s.png" % name
        dst = os.path.join(BASELINE_DIR, name + ".png")
        try:
            raw = subprocess.check_output(["git", "show", "HEAD:" + rel], cwd=ROOT,
                                          stderr=subprocess.DEVNULL)
        except Exception:                                     # noqa: BLE001
            print("[错误] 取不到 git HEAD 里的基线：%s" % rel)
            print("       本轮预览**必须**有真实基线；不拿 src 顶替（src 可能已落盘）。")
            raise SystemExit(2)
        with open(dst, "wb") as fh:
            fh.write(raw)
        md5s[name] = hashlib.md5(raw).hexdigest()
    return md5s


def baseline_status(md5s):
    """对比 src 现值与基线。返回 (是否已落盘, 变了哪些)。"""
    changed = []
    for name, _cn, _b in ITEMS:
        p = os.path.join(ITEM_TEX, name + ".png")
        h = hashlib.md5(open(p, "rb").read()).hexdigest() if os.path.isfile(p) else "(缺)"
        if h != md5s[name]:
            changed.append(name)
    return bool(changed), changed


def load_src(name, root=None):
    from PIL import Image
    d = os.path.join(root, "textures", "item") if root else BASELINE_DIR
    p = os.path.join(d, name + ".png")
    if not os.path.isfile(p):
        raise SystemExit("[错误] 基线缺失：%s（先跑 ensure_baseline）" % p)
    im = Image.open(p).convert("RGBA")
    return im.size, list(im.getdata())


def save(px, size, path):
    from PIL import Image
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.new("RGBA", size, (0, 0, 0, 0)).save(path)
    im = Image.open(path)
    im.putdata(px)
    im.save(path)


def zoom(px, size, f):
    from PIL import Image
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    im.putdata(px)
    return im.resize((size[0] * f, size[1] * f), Image.NEAREST)


def window_metrics(src_px, px):
    """窗外加判据 C7 的量：源图里那些「功能冷色」像素在候选里变成什么色、还冷不冷。

    🔴 C7 = 窗像素 `mean(R−B) <= -20`（**必须明显冷**）。
    与 Create 玻璃带(−27.8) / 本 mod 冷却液(−85.2) 的距离**只报数、不作门禁** ——
    因为"该像 Create 的玻璃"还是"该像我们的冷却液"是**设计选择**，不是对错。
    """
    win_src = {c[:3] for c in src_px if c[3] > 0 and is_cool_func(c[:3])}
    idx = [i for i, c in enumerate(src_px) if c[3] > 0 and c[:3] in win_src]
    if not idx:
        return None
    cols = [px[i][:3] for i in idx]
    n = len(cols)
    rb = sum(c[0] - c[2] for c in cols) / n
    return {
        "win_px": n, "win_R-B": round(rb, 1),
        "win_d_glass": round(abs(rb - CREATE_GLASS_RB), 1),
        "win_d_coolant": round(abs(rb - MOD_COOLANT_RB), 1),
        "win_colours": "/".join(sorted({"#%02X%02X%02X" % c for c in cols})),
        "C7_cold": rb <= -20,
    }


def mean_rb_masked(px, mask):
    op = [c for c, m in zip(px, mask) if c[3] > 0 and m]
    return (sum(c[0] - c[2] for c in op) / len(op)) if op else None


def check_one(name, src_px, size, cand_px, cand_name, ref, args):
    """返回 (metrics dict, 判据结果 dict)。"""
    W, Hh = size
    lab_s, n_s = partition_signature(src_px)
    lab_c, n_c = partition_signature(cand_px)
    iso_s, _, _ = iso_rate(src_px, W, Hh)
    iso_c, _, _ = iso_rate(cand_px, W, Hh)
    warm_d = mean_rb(cand_px) - mean_rb(src_px)
    dist, worst = max_anchor_dist([c[:3] for c in cand_px if c[3] > 0], ref)
    res = {
        "C1_size": (W, Hh) == size,                    # 由构造保证，仍显式记
        "C1_alpha_mask": alpha_md5(src_px) == alpha_md5(cand_px),
        "C2_partition": lab_s == lab_c,
        "C3_warm": mean_rb(cand_px) > 0 and warm_d >= WARM_DELTA_MIN,
        "C4_greygreen_zero": (g_dom_grey_px(cand_px) == 0
                              and anchor_hits(cand_px, (0x60, 0x63, 0x5F)) == 0),
        "C5_isolate": iso_c <= ISO_MAX and iso_c <= iso_s + 1e-9,
        "C6_no_new_colour": dist <= args.max_anchor_dist,
    }
    m = {
        "cand": cand_name, "size": "%dx%d" % size,
        "opaque": sum(1 for c in src_px if c[3] > 0),
        "colors_src": n_s, "colors_cand": n_c,
        "R-B_src": round(mean_rb(src_px), 2), "R-B_cand": round(mean_rb(cand_px), 2),
        "dR-B": round(warm_d, 2),
        "greygreen_src": g_dom_grey_px(src_px), "greygreen_cand": g_dom_grey_px(cand_px),
        "old656965_src": anchor_hits(src_px, (0x65, 0x69, 0x65)),
        "old656965_cand": anchor_hits(cand_px, (0x65, 0x69, 0x65)),
        "c60635F_src": anchor_hits(src_px, (0x60, 0x63, 0x5F)),
        "c60635F_cand": anchor_hits(cand_px, (0x60, 0x63, 0x5F)),
        "iso_src": round(iso_s, 4), "iso_cand": round(iso_c, 4),
        "max_anchor_dist": round(dist, 1),
        "worst_colour": "#%02X%02X%02X" % worst if worst else "-",
    }
    return m, res


def make_sheet(rows, out_png, tile=128, pad=12, label_w=250, title=""):
    """横向并排：旧 / 候选A / 候选B / 对应机床方块贴图。

    自解释要求（记忆 `preview-images-location`：用户只看图、看不到终端）：
    每列顶部有标题，每个格子里还写了该图实测的 mean(R−B) —— 冷暖差一眼可量。
    """
    from PIL import Image, ImageDraw, ImageFont
    FONT = "C:/Windows/Fonts/msyh.ttc"
    try:
        f_title = ImageFont.truetype(FONT, 30)
        f_head = ImageFont.truetype(FONT, 22)
        f_row = ImageFont.truetype(FONT, 24)
        f_sub = ImageFont.truetype(FONT, 15)
        f_num = ImageFont.truetype(FONT, 18)
    except OSError:                                          # pragma: no cover
        f_title = f_head = f_row = f_sub = f_num = ImageFont.load_default()

    # 每列 = [标题, 副标题]；标题长度都 ≤ 6 个汉字 → 不会串列
    cols = [["旧 · src", "冷灰绿 · R−B<0"],
            ["候选 A", "全暖"],
            ["候选 B", "暖件 + 保冷"],
            ["机床方块贴图", "A 版暖调"]]
    head_h, row_h = 132 + (38 if title else 0), tile + 40
    W = label_w + len(cols) * (tile + pad) + pad
    Hh = head_h + len(rows) * row_h + pad
    im = Image.new("RGB", (W, Hh), (26, 24, 22))
    dr = ImageDraw.Draw(im)

    if title:
        dr.text((18, 14), title, font=f_title, fill=(245, 238, 220))
    for i, (t, s) in enumerate(cols):
        x = label_w + pad + i * (tile + pad)
        dr.text((x, 50 + (38 if title else 0)), t, font=f_head, fill=(238, 232, 216))
        dr.text((x, 80 + (38 if title else 0)), s, font=f_sub, fill=(152, 148, 136))
    for i in range(1, len(cols)):
        x = label_w + pad + i * (tile + pad) - pad // 2
        dr.line([(x, head_h - 10), (x, Hh - pad)], fill=(70, 64, 56), width=1)

    def paste(img16, x, y, box, note=""):
        w, h = img16.size
        k = max(1, min(box // w, box // h))
        img16 = img16.resize((w * k, h * k), Image.NEAREST)
        ox = x + (box - img16.size[0]) // 2
        oy = y + (box - img16.size[1]) // 2
        dr.rectangle([x, y, x + box, y + box], fill=(44, 41, 37))
        im.paste(img16, (ox, oy), img16)
        if note:
            dr.text((x + 4, y + box + 6), note, font=f_num, fill=(214, 206, 190))

    for r, row in enumerate(rows):
        name, cn, src_img, candA, candB, blk_img, sub, rb = row
        y = head_h + r * row_h
        dr.text((16, y + 26), cn, font=f_row, fill=(240, 235, 220))
        dr.text((16, y + 58), name, font=f_sub, fill=(152, 148, 136))
        dr.text((16, y + 80), sub, font=f_sub, fill=(152, 148, 136))
        for i, img in enumerate((src_img, candA, candB, blk_img)):
            note = ("R−B %+0.1f" % rb[i]) if (i < 3 and rb[i] is not None) else ""
            paste(img, label_w + pad + i * (tile + pad), y + 8, tile, note)

    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    im.save(out_png)
    return out_png


def _slot(dr, x, y, size, bevel):
    """画一个原版口径的凹陷槽位：底 #8B8B8B，左/上 #373737，右/下 #FFFFFF。"""
    dr.rectangle([x, y, x + size - 1, y + size - 1], fill=(139, 139, 139))
    for i in range(bevel):
        dr.line([(x + i, y + i), (x + size - 1 - i, y + i)], fill=(55, 55, 55))
        dr.line([(x + i, y + i), (x + i, y + size - 1 - i)], fill=(55, 55, 55))
        dr.line([(x + size - 1 - i, y + i), (x + size - 1 - i, y + size - 1 - i)],
                fill=(255, 255, 255))
        dr.line([(x + i, y + size - 1 - i), (x + size - 1 - i, y + size - 1 - i)],
                fill=(255, 255, 255))


def make_inventory_sheet(rows, out_png, col_w=100, label_w=180):
    """ 物品栏实尺模拟图：1:1 十六像素图标放进模拟的原版槽位里。

    为什么必须有一行 1:1（协调者转述用户）：「放大了能判色相，判不了认不认得出」。
    所以本图 section 1 的图标逐像素 1:1，不放大；section 2 再给一遍 ×4
    （不取 ×8 —— ×8 会把"实尺下的观感"彻底带偏）。
    """
    from PIL import Image, ImageDraw, ImageFont
    FONT = "C:/Windows/Fonts/msyh.ttc"
    try:
        f_title = ImageFont.truetype(FONT, 30)
        f_col = ImageFont.truetype(FONT, 15)
        f_row = ImageFont.truetype(FONT, 19)
        f_sec = ImageFont.truetype(FONT, 22)
        f_sub = ImageFont.truetype(FONT, 14)
    except OSError:                                          # pragma: no cover
        f_title = f_col = f_row = f_sec = f_sub = ImageFont.load_default()

    SMALL, LARGE = 18, 4           # 实尺槽 18x18（里面 16x16）；放大倍率 x4
    big = SMALL * LARGE            # 72
    lh_small, lh_big = 30, big + 18
    head_h = 118
    sec1_h = 34 + 3 * lh_small
    sec2_h = 34 + 3 * lh_big
    W = label_w + 8 * col_w + 24
    Hh = head_h + sec1_h + 26 + sec2_h + 24
    im = Image.new("RGB", (W, Hh), (24, 22, 20))
    dr = ImageDraw.Draw(im)

    dr.text((20, 16), "机床结构件物品图标 · 物品栏实尺模拟", font=f_title, fill=(245, 238, 220))
    dr.text((20, 54), "第 1 段 = 真实 16×16（1:1，就是你物品栏里看到的大小）"
                      "　·　第 2 段 = ×4（只放大 4 倍，便于判色相）",
            font=f_sub, fill=(160, 154, 140))
    dr.text((20, 76), "槽位为模拟原版物品栏格子（#8B8B8B 底 + 凹陷边），非真实 GUI 贴图",
            font=f_sub, fill=(120, 116, 106))

    # 列名（两段共用，写在最上面）
    y_names = head_h - 26
    for i, row in enumerate(rows):
        cx = label_w + i * col_w + col_w // 2
        tw = dr.textlength(row[1], font=f_col)
        dr.text((cx - tw / 2, y_names), row[1], font=f_col, fill=(238, 232, 216))

    LABELS = ["旧（现在的 src）", "候选 A（全暖）", "候选 B（暖件+保冷）"]
    y = head_h
    dr.text((20, y), "第 1 段 · 实尺 1:1（16×16，物品栏原大小）", font=f_sec,
            fill=(240, 200, 130))
    y += 34
    for r in range(3):
        dr.text((20, y + 1), LABELS[r], font=f_row, fill=(230, 224, 210))
        for i, row in enumerate(rows):
            img = row[2 + r]                      # 2=旧 3=A 4=B
            cx = label_w + i * col_w + col_w // 2 - SMALL // 2
            dr.rectangle([cx - 6, y - 8, cx + SMALL + 5, y + SMALL + 5], fill=(198, 198, 198))
            _slot(dr, cx, y, SMALL, 1)
            im.paste(img, (cx + 1, y + 1), img)   # 1:1，不缩放
        y += lh_small

    y += 22
    dr.text((20, y), "第 2 段 · ×4 放大（判色相用；列序同上）", font=f_sec, fill=(240, 200, 130))
    y += 34
    for r in range(3):
        dr.text((20, y + big // 2 - 12), LABELS[r], font=f_row, fill=(230, 224, 210))
        for i, row in enumerate(rows):
            img = row[2 + r].resize((big - 2 * LARGE, big - 2 * LARGE), Image.NEAREST)
            cx = label_w + i * col_w + col_w // 2 - big // 2
            dr.rectangle([cx - 8, y - 8, cx + big + 7, y + big + 7], fill=(198, 198, 198))
            _slot(dr, cx, y, big, LARGE)
            im.paste(img, (cx + LARGE, y + LARGE), img)
        y += lh_big

    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    im.save(out_png)
    return out_png


CREATE_REF = os.path.join(ROOT, "预览", "物品换暖", "_create_ref")
#  Create 自己的方块贴图（从 libs/create-1.21.1-6.0.10.jar 解出，非推测）
CREATE_BAND = [
    ("industrial_iron_block", "工业铁块", "结构金属"),
    ("basin", "工作盆", "结构金属"),
    ("cogwheel_axis", "齿轮轴", "结构金属"),
    ("weathered_iron_block", "风化铁块", "暖机壳"),
    ("andesite_casing", "安山机壳", "暖机壳"),
    ("cogwheel", "大齿轮", "暖机壳"),
    ("brass_casing", "黄铜机壳", "暖机壳"),
    ("copper_casing", "铜机壳", "铜/流体"),
    ("fluid_tank", "流体罐", "铜/流体"),
    ("fluid_tank_window", "流体罐视窗", "玻璃/视窗"),
    ("framed_glass", "框格玻璃", "玻璃/视窗"),
]
MACHINE_BAND = [("machine_tool_side", "机床·侧面"), ("machine_tool_top", "机床·顶面"),
                ("machine_tool_bottom", "机床·底面"), ("machine_tool_box", "机床·机箱"),
                ("machine_tool_cast_light_y", "铸件·亮"), ("machine_tool_cast_dark_y", "铸件·暗"),
                ("machine_tool_coolant", "冷却液板"), ("lathe_side", "车床·侧面")]
SEVENTIES = [("奶油搪瓷·高光", "CREAM_HI"), ("奶油搪瓷·本体", "CREAM"),
             ("奶油搪瓷·中", "CREAM_MID"), ("奶油搪瓷·暗", "CREAM_LO"),
             ("奶油搪瓷·深", "CREAM_DEEP"), ("暖炭·亮", "CHAR_HI"), ("暖炭·本体", "CHAR"),
             ("暖炭·最深", "CHAR_DEEP"), ("烧橙(低饱和)", "ORANGE"), ("烧橙·暗档", "ORANGE_LO"),
             ("芥末黄", "MUSTARD"), ("橄榄绿", "OLIVE"), ("安全红(1px)", "SAFETY_RED")]


def _fp(px):
    n = len(px)
    return (sum(c[0] - c[2] for c in px) / n,
            sum(max(c[:3]) - min(c[:3]) for c in px) / n,
            sum(0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2] for c in px) / n)


def _tex_fp(path):
    from PIL import Image
    im = Image.open(path).convert("RGBA")
    return _fp([c[:3] for c in im.getdata() if c[3] > 0])


def make_axis_sheet(rows, out_png):
    """ 判据轴图：Create + 1970s + 挨着谁（不用"冷暖"当判据）。

    段1 参照（Create 原版 jar 解出的贴图 / §六 声明的 1970s 色板 / 已落盘的机床方块）
    段2 「同一条轴」的读数（mean R−B 标尺，把参照带与被测三方标在一根轴上）
    段3 被测 8 件 × 旧/A/B（×4）
    段4 结论
    """
    from PIL import Image, ImageDraw, ImageFont
    FONT = "C:/Windows/Fonts/msyh.ttc"
    try:
        f_t = ImageFont.truetype(FONT, 30)
        f_h = ImageFont.truetype(FONT, 21)
        f_s = ImageFont.truetype(FONT, 15)
        f_r = ImageFont.truetype(FONT, 19)
        f_n = ImageFont.truetype(FONT, 13)
    except OSError:                                          # pragma: no cover
        f_t = f_h = f_s = f_r = f_n = ImageFont.load_default()

    TILE, PAD, LW = 76, 10, 230
    W = LW + 14 * (TILE + PAD) + PAD
    HT = 1600                                   # 先开够高，最后按实际用高裁掉
    im = Image.new("RGB", (W, HT), (24, 22, 20))
    dr = ImageDraw.Draw(im)
    y = 0

    def band_tiles(items, y0, title, sub, root=CREATE_REF):
        dr.text((20, y0), title, font=f_h, fill=(240, 200, 130))
        dr.text((20, y0 + 26), sub, font=f_s, fill=(150, 146, 134))
        yy = y0 + 52
        for i, (fn, cn, rb) in enumerate(items):
            p = os.path.join(root, fn + ".png")
            if not os.path.isfile(p):
                continue
            img = Image.open(p).convert("RGBA")
            w, h = img.size
            k = max(1, TILE // max(w, h))
            img = img.resize((w * k, h * k), Image.NEAREST)
            x = LW + i * (TILE + PAD)
            dr.rectangle([x - 5, yy - 5, x + TILE + 4, yy + TILE + 4], fill=(198, 198, 198))
            im.paste(img, (x + (TILE - img.size[0]) // 2, yy + (TILE - img.size[1]) // 2), img)
            tw = dr.textlength(cn, font=f_n)
            dr.text((x + TILE // 2 - tw / 2, yy + TILE + 10), cn, font=f_n, fill=(232, 226, 212))
            rb_s = ("R−B %+.1f" % rb)
            tw = dr.textlength(rb_s, font=f_n)
            dr.text((x + TILE // 2 - tw / 2, yy + TILE + 26), rb_s, font=f_n, fill=(170, 164, 150))
        return yy + TILE + 48

    # ── 段1-A：Create 原版
    cb = []
    for fn, cn, fam in CREATE_BAND:
        p = os.path.join(CREATE_REF, fn + ".png")
        if os.path.isfile(p):
            cb.append((fn, cn, _tex_fp(p)[0]))
    y = 108
    dr.text((20, 16), "机床结构件物品图标 · 判据轴：机械动力 + 1970s + 「挨着谁」", font=f_t,
            fill=(245, 238, 220))
    dr.text((20, 54), "判据不是「暖不暖」。是 ①像不像 Create 自己的机器语言 ②像不像 1970s ③挨不挨着它合成出来的机床方块（已落盘）。",
            font=f_s, fill=(168, 162, 148))
    dr.text((20, 76), "下面每格都标了它实测的 mean(R−B) —— 这是同一根轴的刻度，不是「好看度」。",
            font=f_s, fill=(168, 162, 148))
    y = band_tiles([(fn.replace(".png", ""), cn, rb) for fn, cn, rb in cb], y,
                   "① 参照 · 机械动力原版（从 create-1.21.1-6.0.10.jar 解出的它自己的方块贴图）",
                   "Create 的机器语言四段都有：中性铁灰(−0.4) ｜ 暖棕机壳(+50) ｜ 铜橙(+89) ｜ 冷蓝液位计玻璃(−28)"
                   "　（顺序即这四族：3 结构金属 → 4 暖机壳 → 2 铜流体 → 2 玻璃）")

    # ── 段1-B：1970s 声明色板
    dr.text((20, y), "② 参照 · 1970s 工业（`思路-重写总纲.md §六` 声明的色板，逐格）", font=f_h,
            fill=(240, 200, 130))
    dr.text((20, y + 26), " 1970s 的橙 = 搪瓷烧橙（低饱和偏棕）；#E75B12 荧光亮橙正是被 §六 判「土」的那一支",
            font=f_s, fill=(150, 146, 134))
    yy = y + 52
    for i, (cn, key) in enumerate(SEVENTIES):
        c = H(P[key])
        x = LW + i * (TILE + PAD)
        dr.rectangle([x - 5, yy - 5, x + TILE + 4, yy + TILE + 4], fill=(198, 198, 198))
        dr.rectangle([x + 8, yy + 8, x + TILE - 8, yy + TILE - 8], fill=c)
        tw = dr.textlength(cn, font=f_n)
        dr.text((x + TILE // 2 - tw / 2, yy + TILE + 10), cn, font=f_n, fill=(232, 226, 212))
        tw = dr.textlength("#%02X%02X%02X" % c, font=f_n)
        dr.text((x + TILE // 2 - tw / 2, yy + TILE + 26), "#%02X%02X%02X" % c, font=f_n,
                fill=(170, 164, 150))
    x = LW + len(SEVENTIES) * (TILE + PAD)
    dr.rectangle([x - 5, yy - 5, x + TILE + 4, yy + TILE + 4], fill=(198, 198, 198))
    dr.rectangle([x + 8, yy + 8, x + TILE - 8, yy + TILE - 8], fill=(0xE7, 0x5B, 0x12))
    dr.line([(x + 6, yy + TILE - 6), (x + TILE - 6, yy + 6)], fill=(255, 255, 255), width=3)
    dr.line([(x + 6, yy + 6), (x + TILE - 6, yy + TILE - 6)], fill=(255, 255, 255), width=3)
    tw = dr.textlength("#E75B12 荧光亮橙", font=f_n)
    dr.text((x + TILE // 2 - tw / 2, yy + TILE + 18), "#E75B12 荧光亮橙", font=f_n,
            fill=(240, 120, 120))
    y = yy + TILE + 48

    # ── 段1-C：已落盘机床方块
    mb = []
    for f, cn in MACHINE_BAND:
        p = os.path.join(A_TEX, f + ".png")
        if os.path.isfile(p):
            mb.append((f, cn, _tex_fp(p)[0]))
    y = band_tiles(mb, y,
                   "③ 参照 · 本工程机床方块贴图（src 里已落盘的真状态 = 池子那一代暖调）",
                   "这批方块是这 8 件图标在游戏里「合成出来的东西」 → 「挨着谁」的判据对象就是它们",
                   root=A_TEX)

    # ── 段2：同一根轴
    dr.text((20, y), "④ 同一条轴：把上面所有参照与被测三方标在 mean(R−B) 上", font=f_h,
            fill=(240, 200, 130))
    yy = y + 40
    X0, X1 = LW, W - 30
    LO, HI = -95.0, 115.0

    def ax(v):
        return X0 + (v - LO) / (HI - LO) * (X1 - X0)

    dr.line([(X0, yy + 46), (X1, yy + 46)], fill=(120, 114, 102), width=2)
    for t in (-80, -40, 0, 40, 80):
        dr.line([(ax(t), yy + 40), (ax(t), yy + 52)], fill=(120, 114, 102), width=1)
        dr.text((ax(t) - 14, yy + 58), "%+d" % t, font=f_n, fill=(150, 146, 134))
    marks = [("结构金属 −0.4", -0.4, (150, 148, 142)), ("机床方块 +16.3", 16.3, (240, 200, 130)),
             ("1970s 本体 +17.4", 17.4, (240, 200, 130)), ("暖机壳 +50.1", 50.1, (150, 148, 142)),
             ("铜/流体 +89.4", 89.4, (150, 148, 142)), ("玻璃/视窗 −27.8", -27.8, (120, 190, 230)),
             ("本 mod 冷却液 −85.2", -85.2, (120, 190, 230))]
    for i, (lab, v, col) in enumerate(marks):
        x = ax(v)
        dr.line([(x, yy + 30), (x, yy + 62)], fill=col, width=2)
        dr.text((x - dr.textlength(lab, font=f_n) / 2, yy + 2 + (0 if i % 2 == 0 else 18)),
                lab, font=f_n, fill=col)
    cands = [("旧 −2.5", -2.5, (200, 90, 90)), ("A +16.0", 16.0, (120, 220, 120)),
             ("B +14.2", 14.2, (120, 190, 250))]
    for i, (lab, v, col) in enumerate(cands):
        x = ax(v)
        dr.ellipse([x - 7, yy + 86 - 7, x + 7, yy + 86 + 7], fill=col)
        dy = (i - 1) * 20                        # 三个点挨得近，标签错开三行免得叠
        dr.text((x - dr.textlength(lab, font=f_n) / 2, yy + 98 + dy), lab, font=f_n, fill=col)
    dr.text((X0, yy + 86 - 8), "被测 →", font=f_n, fill=(210, 204, 190))
    y = yy + 124

    # ── 段3：被测
    dr.text((20, y), "⑤ 被测 · 8 件 × 3 版（×4 放大）", font=f_h, fill=(240, 200, 130))
    y += 42
    for r, lab in enumerate(("旧（现在的 src）", "候选 A（全暖）", "候选 B（暖件+保冷窗）")):
        dr.text((20, y + 26), lab, font=f_r, fill=(232, 226, 212))
        for i, row in enumerate(rows):
            img = row[2 + r].resize((64, 64), Image.NEAREST) if row[2 + r].size != (64, 64) \
                else row[2 + r]
            if img.size != (64, 64):
                img = row[2 + r].resize((64, 64), Image.NEAREST)
            x = LW + i * (TILE + PAD)
            dr.rectangle([x - 5, y - 5, x + TILE + 4, y + TILE + 4], fill=(198, 198, 198))
            _slot(dr, x, y, TILE - 4, 4)
            im.paste(img, (x + 4, y + 4), img)
        y += TILE + 30

    # ── 段4：结论
    y += 6
    dr.text((20, y), "⑥ 读数结论（按「挨着谁」这条硬口径）", font=f_h, fill=(240, 200, 130))
    y += 34
    lines = [
        ("机身：A +16.0 / B +14.2 —— 与「机床方块族 +16.3」「1970s 本体 +17.4」几乎完全重合（挨着谁：对）",
         (140, 230, 140)),
        ("机身：旧 −2.5 —— 只与 Create 的中性结构铁 −0.4 重合，与它要挨着的机床方块差约 19 → 旧 ×",
         (240, 120, 120)),
        ("窗：B 保留的冷蓝（−22 ~ −31）正落在 Create 玻璃带 −27.8 里，且与本 mod 冷却液 −85.2 同属冷色",
         (140, 210, 250)),
        ("窗：A 把窗也暖到 +14 → 与「里面是冷却液」矛盾，且 Create 的 fluid_tank 本来就是「暖铜机身 + 冷蓝视窗」",
         (240, 190, 120)),
        ("→ 三版读数：B 最高（暖机身 + 冷窗，两条判据同时满足）；A 次（机身对、窗错）；旧 最低。",
         (255, 240, 200)),
    ]
    for t, col in lines:
        dr.text((30, y), t, font=f_r, fill=col)
        y += 30

    im = im.crop((0, 0, W, min(HT, y + 24)))     # 按实际用高裁掉多余画布
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    im.save(out_png)
    return out_png


def make_candidate_c_sheet(cimgs, crows, out_png):
    """候选 C 对照：**本 mod 冷却液流体** ／ 候选 B 的 coolant_unit ／ 候选 C 的 coolant_unit。

    另附一行「8 件 B vs C」证明**只有 coolant_unit 变了**（其余 7 件逐字节相同）。
    """
    from PIL import Image, ImageDraw, ImageFont
    FONT = "C:/Windows/Fonts/msyh.ttc"
    try:
        f_t = ImageFont.truetype(FONT, 29)
        f_h = ImageFont.truetype(FONT, 21)
        f_s = ImageFont.truetype(FONT, 15)
        f_n = ImageFont.truetype(FONT, 13)
    except OSError:                                          # pragma: no cover
        f_t = f_h = f_s = f_n = ImageFont.load_default()

    BIG, TILE, PAD, LW = 200, 76, 10, 300
    GAP1, GAP2 = 64, 56
    right = LW + BIG + GAP1 + BIG + GAP2 + BIG
    W = max(right, LW + 8 * (TILE + PAD) + PAD) + 90
    HT = 1000
    im = Image.new("RGB", (W, HT), (24, 22, 20))
    dr = ImageDraw.Draw(im)
    dr.text((20, 16), "候选 C · 冷却润滑单元的视窗锚到「本 mod 自己的冷却液」", font=f_t,
            fill=(245, 238, 220))
    dr.text((20, 54), "只动 coolant_unit 一件的那 40 px 窗；其余 7 件与候选 B 逐字节相同（下一段有证）。",
            font=f_s, fill=(160, 154, 140))
    y = 96

    # ── 三列对照
    dr.text((20, y), "① 本 mod 冷却液", font=f_h, fill=(140, 220, 235))
    dr.text((20, y + 26), "block/coolant_still.png", font=f_s, fill=(150, 146, 134))
    dr.text((20, y + 46), "五档青绿", font=f_s, fill=(150, 146, 134))
    dr.text((20, y + 64), "#16665B #207C6F #2C9184", font=f_s, fill=(150, 146, 134))
    dr.text((20, y + 82), "#3FA799 #5BBDB0", font=f_s, fill=(150, 146, 134))
    dr.text((20, y + 102), "mean(R−B) = −85.2（很冷）", font=f_s, fill=(150, 146, 134))
    p = "src/main/resources/assets/unit_operations/textures/block/coolant_still.png"
    if os.path.isfile(p):
        fl = Image.open(p).convert("RGBA").crop((0, 0, 16, 16))
        fl = fl.resize((BIG, BIG), Image.NEAREST)
        dr.rectangle([LW - 5, y - 5, LW + BIG + 4, y + BIG + 4], fill=(198, 198, 198))
        im.paste(fl, (LW, y), fl)

    bx = LW + BIG + GAP1
    for i, (tag, key) in enumerate((("候选 B · 通用蓝灰窗", "B"),
                                    ("候选 C · 锚到我们的冷却液", "C"))):
        row = [c for c in crows if c[0] == "coolant_unit"][0]
        w = row[2] if key == "B" else row[3]
        x = bx + i * (BIG + (GAP2 if i else 0))
        dr.text((x, y), tag, font=f_n, fill=(140, 220, 235) if key == "C" else (235, 200, 140))
        for k, ln in enumerate((
                "窗 R−B %+.1f" % w["win_R-B"],
                "窗色 %s" % w["win_colours"].replace("/", " / "),
                "离 Create 玻璃带(−27.8)：%.1f" % w["win_d_glass"],
                "离本 mod 冷却液(−85.2)：%.1f" % w["win_d_coolant"])):
            dr.text((x, y + 20 + k * 18), ln, font=f_n, fill=(150, 146, 134))
        iy = y + 20 + 4 * 18 + 6
        img = [c for c in cimgs if c[0] == "coolant_unit"][0][2 if key == "B" else 3]
        img = img.resize((BIG, BIG), Image.NEAREST)
        dr.rectangle([x - 5, iy - 5, x + BIG + 4, iy + BIG + 4], fill=(198, 198, 198))
        im.paste(img, (x, iy), img)
    y += 20 + 4 * 18 + 6 + BIG + 46

    # ── 8 件 B vs C
    dr.text((20, y), "② 8 件逐件对照：只有 coolant_unit 变了（其余 7 件 md5 与候选 B 相同）",
            font=f_h, fill=(240, 200, 130))
    y += 40
    for r, lab in enumerate(("候选 B", "候选 C")):
        dr.text((20, y + 22), lab, font=f_h, fill=(232, 226, 212))
        for i, (name, cn, b, c) in enumerate(cimgs):
            x = LW + i * (TILE + PAD)
            changed = (name == "coolant_unit")
            dr.rectangle([x - 5, y - 5, x + TILE + 4, y + TILE + 4],
                         fill=(255, 214, 120) if changed else (198, 198, 198))
            _slot(dr, x + 2, y + 2, TILE - 8, 3)
            im.paste((b if r == 0 else c).resize((TILE - 12, TILE - 12), Image.NEAREST),
                     (x + 6, y + 6))
            if r == 0:
                tw = dr.textlength(cn, font=f_n)
                dr.text((x + TILE // 2 - tw / 2, y + TILE + 2), cn, font=f_n,
                        fill=(255, 214, 120) if changed else (200, 194, 180))
        y += TILE + 30
    dr.text((20, y + 4), "黄框 = coolant_unit（唯一改动的一件，40 px）", font=f_s,
            fill=(255, 214, 120))
    y += 40

    dr.text((20, y), "③ 结论", font=f_h, fill=(240, 200, 130))
    y += 32
    for t, col in (
        ("两条都冷、都合法 —— C7「窗必须明显冷」B / C 都过。差别是「像谁」：", (220, 214, 200)),
        ("B 的窗（−22~−31）≈ Create 的液位计玻璃 −27.8 ⇒ 读作「一块玻璃」", (235, 200, 140)),
        ("C 的窗（青绿 −69~−79）≈ 本 mod 冷却液 −85.2 ⇒ 读作「里面就是我们的冷却液」", (140, 220, 235)),
        ("C 更贴「挨着谁」的材质语义 —— 这件物品本身就装着 coolant 流体；B 更贴 Create 的玻璃画法。",
         (220, 214, 200)),
        ("另：machine_enclosure 的窗没动（它透过去看的是工件/切削区，不是冷却液罐）—— 要一起改说一声。",
         (170, 165, 152)),
        ("③ 段图：左边「旧」一律取 git HEAD 的原图（src 已被落盘，不能当旧用）。", (170, 165, 152)),
        ("全部只出预览。落盘需用户本人授权。", (255, 200, 200)),
    ):
        dr.text((30, y), t, font=f_s, fill=col)
        y += 26

    im = im.crop((0, 0, W, min(HT, y + 20)))
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    im.save(out_png)
    return out_png


LAND_TAGS = {"c": "候选C", "b": "候选B", "a": "候选A"}

# 2026-12-30 沉睡资产清理：这三件机床零件（无配方/研究/代码引用）已注销并删除
# 模型与贴图；落盘时一律跳过，避免 --land 复活已删资产。
DELETED_20261230 = {"machine_enclosure", "machine_head_assembly", "coolant_unit"}


def land(args, out_root):
    """落盘 = **拷贝已经过全部判据的那份候选 png**（所见即所落），不重算（重算会绕过检查）。

    * `--land`    → 候选A，8 件
    * `--land-b`  → 候选B，8 件
    * `--land-c`  → 候选C，**只落 coolant_unit 一件**（其余 7 件一个字节都不碰）
    """
    which = "c" if args.land_c else ("b" if args.land_b else "a")
    tag = LAND_TAGS[which]
    srcdir = os.path.join(out_root, tag)
    dest = args.land_dest
    names = [n for n, _cn, _b in ITEMS]
    if which == "c":
        names = ["coolant_unit"]
    elif args.only:
        names = [n for n in names if n in args.only]
    names = [n for n in names if n not in DELETED_20261230]
    if which == "c" and not names:
        print("\n[落盘] 跳过：coolant_unit 已于 2026-12-30 随沉睡资产删除。")
        return

    print("\n[落盘] %s → %s（%d 件）" % (tag, dest, len(names)))
    if which == "c":
        # 🔴 前置校验：C 只补 1 件，其余 7 件应该**已经**在候选 B 上。
        #    若不在（例如 src 还是原始冷灰绿），落完会得到一棵**混色**的树。
        mism = []
        for n in [x for x, _c, _b in ITEMS if x != "coolant_unit"]:
            bp = os.path.join(out_root, "候选B", n + ".png")
            dp = os.path.join(dest, n + ".png")
            hb = hashlib.md5(open(bp, "rb").read()).hexdigest()
            hd = hashlib.md5(open(dp, "rb").read()).hexdigest() if os.path.isfile(dp) else "(缺)"
            if hb != hd:
                mism.append((n, hb, hd))
        if mism:
            print("  ⚠️ 前置警告：其余 7 件**不在候选 B 上** ⇒ 只落 C 会得到混色树。"
                  "应先 `--land-b`。")
            for n, hb, hd in mism:
                print("     %-24s 候选B %s  ←  目标现值 %s" % (n, hb[:12], hd[:12]))
        else:
            print("  前置校验：其余 7 件与候选 B 逐张一致 ✓（只会动 coolant_unit）")

    md5_before, n = [], 0
    for name in names:
        s = os.path.join(srcdir, name + ".png")
        d = os.path.join(dest, name + ".png")
        if not os.path.isfile(s):
            print("  [跳过] 源不存在：%s" % s)
            continue
        if os.path.isfile(d):
            md5_before.append((name, hashlib.md5(open(d, "rb").read()).hexdigest()))
        shutil.copy2(s, d)
        n += 1
        print("  覆盖 %s" % d)
    print("  共 %d 张。**覆盖前** md5（= 回滚基线）：" % n)
    for name, h in md5_before:
        print("    %-24s %s" % (name, h))
    print("  落盘后 md5：")
    for name in names:
        d = os.path.join(dest, name + ".png")
        if os.path.isfile(d):
            print("    %-24s %s" % (name, hashlib.md5(open(d, "rb").read()).hexdigest()))


def build_audit_tree(tag, cand_dir, dest_root):
    """ 造一棵完整的 assets 树，种子 = src，只把那 8 张物品贴图换成候选。

    为什么必须这么做（记忆 `mc-judge-fake-green-forms` 形态①「射程外」）：
    `check_coolant_window.py` / `audit_palette_generations.py` 都只认
    `textures/ + models/ + blockstates/` 的完整 assets 树；把 `--root` 直接指向
    `预览/物品换暖/候选A/`（只有 16 个 png）会让它们几乎没有可看的东西——
    那是"假绿"，不是通过。
    """
    dest = os.path.join(dest_root, tag, NS)
    shutil.rmtree(os.path.join(dest_root, tag), ignore_errors=True)
    for sub in ("textures", "models", "blockstates", "lang"):
        s = os.path.join(ASSETS, sub)
        if os.path.isdir(s):
            shutil.copytree(s, os.path.join(dest, sub))
    n = 0
    for name, _cn, _b in ITEMS:
        src = os.path.join(cand_dir, name + ".png")
        dst = os.path.join(dest, "textures", "item", name + ".png")
        if os.path.isfile(src):
            shutil.copy2(src, dst)
            n += 1
    return dest, n


def run(args):
    from PIL import Image
    ref = load_reference_colors()
    if not os.path.isdir(A_TEX):
        print("[错误] 找不到 A 版参考树：%s" % A_TEX)
        return 2
    print("参考集（不发明新色的比对基准）= A/textures 的不透明色 ∪ gen_pools 声明锚点，共 %d 色"
          % len(ref))
    print("BODY ramp   = " + " ".join("#%02X%02X%02X" % c for c in BODY_RAMP))
    print("ACCENT ramp = " + " ".join("#%02X%02X%02X" % c for c in ACCENT_RAMP))
    print("")

    base_md5 = ensure_baseline()
    landed, changed = baseline_status(base_md5)
    print("基线 = git HEAD 的原始 8 张 → %s" % BASELINE_DIR)
    if landed:
        print("⚠️ 注意：src 的这 %d 张**已与基线不同**（= 已被落盘）：%s"
              % (len(changed), ", ".join(changed)))
        print("   本轮「旧」行用的是 **git HEAD 的原始图**，不是 src 现值。")
        for n in changed:
            print("     %-24s 基线 %s  ←  src %s" % (
                n, base_md5[n][:12], hashlib.md5(
                    open(os.path.join(ITEM_TEX, n + ".png"), "rb").read()).hexdigest()[:12]))
    else:
        print("src 与基线一致（尚未落盘）。")
    print("")
    cr_ramp = coolant_ramp()
    print("本 mod 冷却液 ramp（候选 C 的窗锚点）= "
          + " ".join("#%02X%02X%02X" % c for c in cr_ramp))
    print("")
    out_root = args.out
    allrows, table_rows, fails, crows, cdiff, cimgs = [], [], [], [], [], []
    for name, cn, blkfile in ITEMS:
        size, src_px = load_src(name, args.root)
        tblA = build_table(src_px, keep_cool=False, gain=1.0)
        tblB = build_table(src_px, keep_cool=True, gain=args.gain)
        candA, maskA = apply_table(src_px, tblA)
        candB, maskB = apply_table(src_px, tblB)
        candC, c_changed = build_candidate_c(name, src_px, candB, cr_ramp)

        mA, rA = check_one(name, src_px, size, candA, "A", ref, args)
        mB, rB = check_one(name, src_px, size, candB, "B", ref, args)
        mC, rC = check_one(name, src_px, size, candC, "C", ref, args)

        # 🔴 C3 / C6 的统一口径：**只在「被本候选改动的像素」上评**。
        #    理由：B 保留下来的源窗、C 另锚到冷却液族的窗，都不是"暖化结果"，
        #    把它们算进 C3（暖化可量）/ C6（不发明新色）就是口径错。
        #      A: 全部不透明像素（它把窗也暖了）
        #      B: 排除保留下来的源窗像素
        #      C: 排除窗像素（窗另有 C6b 评，锚点族 = 本 mod 冷却液）
        cool_src = [c[3] > 0 and is_cool_func(c[:3]) for c in src_px]
        masks = {"A": maskA,
                 "B": [(not cs) for cs in cool_src],
                 "C": [(not cs) for cs in cool_src]}
        cands = {"A": candA, "B": candB, "C": candC}
        for tag, m, r in (("A", mA, rA), ("B", mB, rB), ("C", mC, rC)):
            cd, mk = cands[tag], masks[tag]
            m["kept_cool_px"] = sum(1 for i, cs in enumerate(cool_src)
                                    if cs and tag != "A")
            wv = mean_rb_masked(cd, mk)
            m["R-B_warmonly"] = round(wv, 2) if wv is not None else None
            m["max_anchor_dist"] = round(
                max_anchor_dist([c[:3] for c, k in zip(cd, mk) if c[3] > 0 and k], ref)[0], 1)
            r["C6_no_new_colour"] = m["max_anchor_dist"] <= args.max_anchor_dist
            sv = mean_rb_masked(src_px, mk)
            r["C3_warm"] = (wv is not None and wv > 0 and (sv is None or wv - sv >= WARM_DELTA_MIN))
            for k, v in r.items():
                if not v:
                    fails.append((name, tag, k))
            table_rows.append(dict(m, item=name, cn=cn))

        # ── 候选 C 专属：窗 + 与 B 的逐字节比较
        wB = window_metrics(src_px, candB)
        wC = window_metrics(src_px, candC)
        if wB is not None:
            # C7 窗必须明显冷；C6b 窗色必须落在「Create 玻璃带 ∪ 本 mod 冷却液族」里
            rC["C7_win_cold"] = wC["C7_cold"]
            win_cols = sorted({c[:3] for i, c in enumerate(candC)
                               if c[3] > 0 and cool_src[i]})
            # 允许的窗色族 = A 家族 ∪ 本 mod 冷却液族 ∪ **源窗原色**
            #（保留源窗 = 没发明新色；锚到冷却液 = 取本工程既有锚点。两条都合法）
            allowed = set(ref) | set(cr_ramp) | {c[:3] for i, c in enumerate(src_px)
                                                 if c[3] > 0 and cool_src[i]}
            dmax = max(min(max(abs(c[i] - r[i]) for i in range(3)) for r in allowed)
                       for c in win_cols)
            mC["win_anchor_dist"] = round(dmax, 1)
            rC["C6b_win_in_family"] = dmax <= args.max_anchor_dist
            if not rC["C7_win_cold"] or not rC["C6b_win_in_family"]:
                fails.append((name, "C", "C7_win_cold" if not rC["C7_win_cold"]
                              else "C6b_win_in_family"))
        same_as_B = (candC == candB)
        cdiff.append((name, cn, 0 if same_as_B else sum(1 for a, b in zip(candB, candC) if a != b)))
        crows.append((name, cn, wB, wC, same_as_B))

        diff_px = sum(1 for a, b in zip(candA, candB) if a != b)
        mB["diff_vs_A"] = diff_px
        n_op = sum(1 for c in src_px if c[3] > 0)
        n_warm = sum(1 for a, b in zip(src_px, candA) if b[3] > 0 and a[:3] != b[:3])
        sub = "全图改色 %d/%d px" % (n_warm, n_op)
        if mB["kept_cool_px"]:
            sub = "改色 %d/%d px" % (n_warm - mB["kept_cool_px"], n_op)
            sub += " · B 保冷 %d px" % mB["kept_cool_px"]
        else:
            sub = "全图 %d px 全改 · B 另加对比" % n_op

        if not args.selftest:
            dA = os.path.join(out_root, "候选A")
            dB = os.path.join(out_root, "候选B")
            dC = os.path.join(out_root, "候选C")
            save(candA, size, os.path.join(dA, name + ".png"))
            save(candB, size, os.path.join(dB, name + ".png"))
            save(candC, size, os.path.join(dC, name + ".png"))
            zoom(candA, size, args.zoom).save(
                os.path.join(dA, name + "_x%d.png" % args.zoom))
            zoom(candB, size, args.zoom).save(
                os.path.join(dB, name + "_x%d.png" % args.zoom))
            zoom(candC, size, args.zoom).save(
                os.path.join(dC, name + "_x%d.png" % args.zoom))

        def img(px, sz):
            i = Image.new("RGBA", sz, (0, 0, 0, 0))
            i.putdata(px)
            return i

        blkp = os.path.join(A_TEX, blkfile)
        blk = Image.open(blkp).convert("RGBA") if os.path.isfile(blkp) else img(src_px, size)
        allrows.append((name, cn, img(src_px, size), img(candA, size), img(candB, size), blk,
                        sub, (mean_rb(src_px), mean_rb(candA), mean_rb(candB))))
        cimgs.append((name, cn, img(candB, size), img(candC, size)))

    # ── 打印表
    print("%-22s %-3s %6s %6s %8s %8s %8s %7s %7s %7s %6s %7s %6s %6s"
          % ("物品", "候", "色数", "合并", "R-B旧", "R-B新", "ΔR-B",
             "冷灰旧", "冷灰新", "#656965", "#0x65", "孤立", "锚距", "保冷px"))
    print("-" * 152)
    for m in table_rows:
        merge = m["colors_src"] - m["colors_cand"]
        print("%-22s %-3s %6d %6d %8.2f %8.2f %8.2f %7d %7d %7d %6d %7.4f %6.1f %6d"
              % (m["item"], m["cand"], m["colors_src"], merge, m["R-B_src"], m["R-B_cand"],
                 m["dR-B"], m["greygreen_src"], m["greygreen_cand"],
                 m["old656965_cand"], m["c60635F_cand"], m["iso_cand"], m["max_anchor_dist"],
                 m["kept_cool_px"]))

    # ── 候选 C 专属表（窗 + 与 B 的逐字节比较）
    print("")
    print("候选 C（只动 coolant_unit 的窗，锚到本 mod 冷却液）：")
    print("%-22s %-6s %6s %9s %10s %12s %s" % ("物品", "窗px", "窗R-B",
                                               "离Create玻璃", "离本mod冷却液", "C 与 B 差", "窗色"))
    print("-" * 116)
    for name, cn, wB, wC, same in crows:
        if wB is None:
            print("%-22s %-6s %6s %9s %10s %12s %s" % (name, "—", "—", "—", "—",
                                                        "0 px 逐字节相同", "—"))
            continue
        print("%-22s %-6d %6.1f %9.1f %10.1f %12s %s" % (
            name, wC["win_px"], wC["win_R-B"], wC["win_d_glass"], wC["win_d_coolant"],
            "0 px 逐字节相同" if same else "%d px 变了" % sum(
                1 for a, b in zip(candB, candC) if a != b),
            wC["win_colours"]))
    print("  Create 玻璃族 mean(R−B) = %.1f ｜ 本 mod 冷却液 mean(R−B) = %.1f" % (
        CREATE_GLASS_RB, MOD_COOLANT_RB))
    print("  C7（窗必须明显冷，窗 mean(R−B) ≤ −20）：%s" % (
        "全部通过" if not [f for f in fails if f[2] == "C7_win_cold"] else "★有不过"))

    if not args.selftest:
        csh = os.path.join(out_root, "_候选C对照_冷却液窗_候选B_vs_候选C.png")
        make_candidate_c_sheet(cimgs, crows, csh)
        print("[写盘] 候选C对照图 %s" % csh)
        sheet = os.path.join(out_root, "_并排对比_8件_旧_候选A_候选B_机床方块.png")
        make_sheet(allrows, sheet)
        inv = os.path.join(out_root, "_物品栏实尺模拟_旧_候选A_候选B.png")
        make_inventory_sheet(allrows, inv)
        ax = os.path.join(out_root, "_判据轴_机械动力+1970s+挨着谁_旧_候选A_候选B.png")
        try:
            make_axis_sheet(allrows, ax)
        except Exception as exc:                             # noqa: BLE001
            print("[警告] 判据轴图生成失败：%s" % exc)
            ax = None
        if ax:
            print("[写盘] 判据轴图 %s" % ax)
        print("\n[写盘] 对比图 %s" % sheet)
        print("[写盘] 物品栏实尺模拟 %s" % inv)
        print("[写盘] 候选A %s" % os.path.join(out_root, "候选A"))
        print("[写盘] 候选B %s" % os.path.join(out_root, "候选B"))
        with open(os.path.join(out_root, "_metrics.json"), "w", encoding="utf-8", newline="\n") as fh:
            json.dump(table_rows, fh, ensure_ascii=False, indent=1)
        if args.audit:
            at = os.path.join(out_root, "_audit_tree")
            for tag, d in (("候选A", os.path.join(out_root, "候选A")),
                           ("候选B", os.path.join(out_root, "候选B")),
                           ("候选C", os.path.join(out_root, "候选C"))):
                dst, n = build_audit_tree(tag, d, at)
                print("[审计树] %s（%d 张已替换）%s" % (tag, n, dst))
            print("  下面两条脚本请用 --root 指到上面这两个目录：")
            print("    python 工具/audit_palette_generations.py --sampled --root "
                  "%s" % os.path.join(at, "候选A", NS))
            print("    python 工具/check_coolant_window.py            --root "
                  "%s" % os.path.join(at, "候选A", NS))
        if args.land:
            land(args, out_root)

    print("")
    if fails:
        print("★判据不过 %d 条：" % len(fails))
        for f in fails[:40]:
            print("   %s 候选%s  %s" % f)
        return 1
    print("[全部判据通过] C1 尺寸/掩码 · C2 分区 · C3 暖化 · C4 冷灰归零 · C5 孤立像素 · C6 不发明新色")
    return 0


# ───────────────────────────────────────────────────────────────── 注入自证
def selftest(args):
    """每条判据都要能被真实缺陷点亮。全部在内存里做，不写任何文件。"""
    ok = True
    from PIL import Image
    ref = load_reference_colors()
    size, src_px = load_src("coolant_unit")
    tbl = build_table(src_px, keep_cool=False, gain=1.0)
    good, warm_mask = apply_table(src_px, tbl)

    def report(tag, expect, got, extra=""):
        nonlocal ok
        good_ = (expect == got)
        ok &= good_
        print("  %-46s 期望 %-8s 实得 %-8s %s %s"
              % (tag, expect, got, "OK" if good_ else "★不符", extra))

    # —— C2 分区：把一个像素改成"另一个已存在的色"（= 分裂/合并真实缺陷）
    bad = list(good)
    changed = False
    for i, c in enumerate(bad):
        if c[3] > 0 and c[:3] != bad[0][:3]:
            bad[i] = (bad[0][0], bad[0][1], bad[0][2], c[3])
            changed = True
            break
    lab_s, _ = partition_signature(src_px)
    lab_b, _ = partition_signature(bad)
    report("C2 注入：把 1 px 涂成邻区的色（真实分区缺陷）", "red", "green" if lab_b == lab_s else "red")

    # —— C2 反例：整体平移 1px（真实"重画/错位"缺陷）应同样报红
    W, Hh = size
    shift = [src_px[0]] * len(src_px)
    for y in range(Hh):
        for x in range(W):
            shift[y * W + x] = src_px[y * W + (x + 1) % W]
    lab_s2, _ = partition_signature(shift)
    report("C2 注入：整图横移 1px", "red", "green" if lab_s2 == lab_s and
           alpha_md5(shift) == alpha_md5(src_px) else "red")

    # —— C4 冷灰：把源图（本来就含冷灰绿）当候选注入 → 必须报红
    report("C4 注入：候选 = 源图（含 #60635F 冷灰绿）", "red",
           "green" if g_dom_grey_px(src_px) == 0 else "red",
           "(源图 G 主导灰 = %d px)" % g_dom_grey_px(src_px))
    report("C4 对照：真候选（暖化后）", "green",
           "green" if g_dom_grey_px(good) == 0 else "red",
           "(候选 G 主导灰 = %d px)" % g_dom_grey_px(good))

    # —— C3 暖化：把候选整体调冷（R-B 减回去）→ 必须报红
    cold = [(max(0, c[0] - 40), c[1], min(255, c[2] + 40), c[3]) if c[3] else c for c in good]
    report("C3 注入：候选 R-40 / B+40（去掉暖化）", "red",
           "green" if (mean_rb(cold) > 0 and mean_rb(cold) - mean_rb(src_px) >= WARM_DELTA_MIN) else "red",
           "(注入后 R-B = %.2f)" % mean_rb(cold))

    # —— C5 孤立像素： 两层注入 ——
    #    ① 单点异色（轻微"碎"）→ 只要求"不比源图更差"，它不会越过 0.0664
    #       —— 这正是 `mc-judge-fake-green-forms` 记的已知盲区，如实标出；
    #    ② 整幅棋盘抖动（真"碎"）→ 必须越过 0.0664 报红。
    iso_s0 = iso_rate(src_px, W, Hh)[0]
    rnd = list(good)
    rnd[3 * W + 5] = ((rnd[3 * W + 5][0] + 60) & 0xFF, 10, 200, rnd[3 * W + 5][3])
    iso1, _, _ = iso_rate(rnd, W, Hh)
    report("C5a 注入：单点异色（轻微碎）", "worse",
           "worse" if iso1 > iso_s0 else "not-worse",
           "(%.4f→%.4f，仍 < %.4f → 已知盲区)" % (iso_s0, iso1, ISO_MAX))
    dither = list(good)
    for y in range(Hh):
        for x in range(W):
            c = src_px[y * W + x]
            if c[3] > 0 and (x + y) % 2 == 0:
                dither[y * W + x] = (0x26, 0x23, 0x1F, 255)
    iso2, _, _ = iso_rate(dither, W, Hh)
    report("C5b 注入：整幅棋盘抖动（真碎）", "red",
           "red" if iso2 > ISO_MAX else "green",
           "(%.4f，上限 %.4f)" % (iso2, ISO_MAX))

    # —— C6 不发明新色：塞一个确实离 A 家族很远的色（Create basin 的原版绿 #4E7A4E）
    alien = list(good)
    alien[0] = (0x4E, 0x7A, 0x4E, 255)
    d, _wc = max_anchor_dist([c[:3] for c in alien if c[3] > 0], ref)
    d0, wc0 = max_anchor_dist([c[:3] for c in good if c[3] > 0], ref)
    report("C6 注入：#4E7A4E（Create 原版绿，外族）", "red",
           "red" if d > args.max_anchor_dist else "green",
           "(注入后最远色距 %.1f vs 候选 %.1f，上限 %d)" % (d, d0, args.max_anchor_dist))
    report("C6 对照：真候选", "green",
           "green" if d0 <= args.max_anchor_dist else "red",
           "(最远色距 %.1f，最远色 #%02X%02X%02X)" % (d0, wc0[0], wc0[1], wc0[2]))

    print("[自证%s] 六条判据都能被真实缺陷点亮。" % ("通过" if ok else "★失败"))
    return 0 if ok else 1


def add_bad_monotone_flag():
    pass


def main():
    ap = argparse.ArgumentParser(description="8 张机床结构件物品图标的暖调候选（只出预览）")
    ap.add_argument("--root", default=None, help="另一棵 assets 树（薄封装自证用）")
    ap.add_argument("--out", default=DEF_OUT, help="预览输出根目录")
    ap.add_argument("--zoom", type=int, default=8, help="×N 最近邻放大图的倍数（默认 8）")
    ap.add_argument("--gain", type=float, default=1.08, help="候选B 的对比增益（默认 1.08）")
    ap.add_argument("--max-anchor-dist", type=int, default=4,
                    help="C6：候选色到参考集的最近 RGB 切比雪夫距离上限"
                         "（默认 4 = A 云自身分辨率 3 + 1）")
    ap.add_argument("--selftest", action="store_true", help="只跑注入自证（不写任何文件）")
    ap.add_argument("--land", action="store_true",
                    help=" 覆盖 src 原图（默认关；只出预览）")
    ap.add_argument("--land-b", action="store_true",
                    help="落盘用候选B（隐含 --land，8 件）")
    ap.add_argument("--land-c", action="store_true",
                    help="落盘用候选C（隐含 --land，**只落 coolant_unit 一件**，"
                         "其余 7 件一个字节都不碰）")
    ap.add_argument("--land-dest", default=ITEM_TEX,
                    help="落盘目标目录（默认 = src 的 textures/item；先指到别处可演练）")
    ap.add_argument("--only", nargs="*", default=None, help="只落盘指定的物品 id")
    ap.add_argument("--audit", action="store_true", default=True,
                    help="另造 _audit_tree/<候选>/unit_operations 完整 assets 树，"
                         "供 audit_palette_generations.py / check_coolant_window.py "
                         "用 --root 指过去（默认开）")
    args = ap.parse_args()

    #  `--land-b` 隐含 `--land`：否则 `--land-b` 单独用会静默不落盘
    #    （看起来"跑完了"，实际什么都没发生 —— 典型的假绿/静默无操作）。
    if args.land_b and args.land_c:
        print("[错误] --land-b 与 --land-c 不能同时用（要落两件请分两次跑）")
        return 2
    if args.land_b or args.land_c or args.land_dest != ITEM_TEX:
        args.land = True
    if args.land and args.land_dest == ITEM_TEX:
        _n = "1 张（只 coolant_unit）" if args.land_c else "8 张原图"
        print(" 落盘目标 = src（textures/item）—— 将覆盖 %s。回滚基线 md5 会在覆盖前打印。" % _n)
    if args.selftest:
        print("注入自证（全部在内存里，不写任何文件）：")
        return selftest(args)
    if not os.path.isdir(ITEM_TEX):
        print("[错误] 找不到 %s" % ITEM_TEX)
        return 2
    return run(args)


if __name__ == "__main__":
    sys.exit(main())

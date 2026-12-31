#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_gas_valve_lever_preview.py -- 气体阀门「把手(lever)」造型的**改前/实装对照预览**（只出图）。

背景：用户 2026-10-06 提出「阀门的那个把手在【关闭】时的位置优化一下」，**先看预览再定**；
四方案对照后**用户选定方案 C**（两态等长 6.0 · 同中心 · 开态 = 关态绕阀杆轴转 90°），
已落进 `gen_gas_valve.py`（2026-10-06）。

🔸 本脚本 2026-10-06 的改版（原为「四方案对照」）
------------------------------------------------------------------
  用户已定案 ⇒ 再画方案 A/B **没有新信息**（旧对照图已存在磁盘）。故本脚本改为**只画两行**：
    * **基线** = 改前的旧几何（关 7.6 横杆 / 开 4.4 顺拨杆），由本脚本**逐字写死复现**；
    * **实装C** = `gen_gas_valve.build()` 的**现状**（= 方案 C），并**断言**它确实等于方案 C
      的落盘值 —— 生成器几何被改坏时本脚本会红。
  这样既保留「改前 → 改后」的对照价值，又不再渲染已作废的方案。

🔴 本脚本的定位（硬规矩）
------------------------------------------------------------------
  * **只出不进**：不写任何 src 资产、不写 blockstate、**绝不**改 `gen_gas_valve.py`。
  * **不跑任何既有生成器**（gen_gas_valve / gen_gas_blocks / gen_gas_pipe_mp 一律不执行）。
    它只是 `import gen_gas_valve as GV`，**读**其中的几何常量与 `build()` / `finalize()` /
    `render_els()` —— 与生成器**同源**，因此预览里的几何与真产物逐字一致（本脚本跑完
    `src/` 一个字节没变，可用 `git status` 复核）。
  * 既有预览的**画法/尺寸/视角**原样沿用：`render_els(..., W=380, az=210, el=26)`，
    背景/光照/z-buffer 全部走 `工具/pool_render.py` 同一套。
  * 自检**不跑** `check_model_solid.py` 的 main（那会去扫 src），而是**直接 import 它的
    `analyze()`**，喂进"若按此方案生成会得到的 MC elements"（`GV.mc_model(live)`），
    ⇒ 判据口径一模一样，且**不落任何文件**。

产物（`预览/气体阀门把手/`）
    基线.png / 实装C.png / _基线vs实装.png

用法（工程根目录）：python 工具/gen_gas_valve_lever_preview.py
"""

import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from PIL import Image, ImageDraw                    # noqa: E402

import gen_gas_valve as GV                          # noqa: E402  (只读：几何 + 渲染)
import pool_render as PR                            # noqa: E402  (只读：同一套软渲染)
import check_model_solid as CS                      # noqa: E402  (只读：判据 analyze)
import gen_pools as GP                              # noqa: E402  (中文字体)

OUT = os.path.join(ROOT, "预览", "气体阀门把手")

# 沿用既有 预览/气体阀门/*.png 的口径
PH = 380                       # 单格边长
AZ, EL = 210.0, 26.0           # 斜视（既有预览就是这个角）
EL_TOP = 90.0                  # 纯俯视（needs 看清把手朝向）

BG = (0x1A, 0x18, 0x16, 255)
FG = (240, 234, 224, 255)
DIM = (170, 162, 152, 255)
ACC = (0xE8, 0xA0, 0x3C, 255)
WARN = (0xE0, 0x6A, 0x50, 255)

# ---------------------------------------------------------------- 方案定义
# authored 管轴 = Z；关=横杆(沿X)，开=拨杆(沿Z)。
# 基线 = **改前（2026-10-06 方案 C 之前）**的旧几何，逐字写死以便复现对照。
BASE_CLOSED = ([4.2, 15.4, 6.9], [11.8, 16.0, 9.1])   # 旧关杆：长 7.6（横跨、两端悬空 0.8）
BASE_OPEN = ([6.9, 15.4, 9.0], [9.1, 16.0, 13.4])     # 旧开杆：长 4.4（单侧、不居中）
BASE_STEM = ([7.0, 14.8, 7.0], [9.0, 15.4, 9.0])

# 实装 = 方案 C（2026-10-06 用户选定并落进 gen_gas_valve.py）—— 两态等长 6.0 · 同中心 x8,z8。
C_CLOSED = ([5.0, 15.4, 6.9], [11.0, 16.0, 9.1])      # 长 6.0 = 阀盖足印 x5..11
C_OPEN = ([6.9, 15.4, 5.0], [9.1, 16.0, 11.0])        # 长 6.0 = BASE_CLOSED 绕阀杆轴转 90°

SCHEMES = ["基线", "实装C"]
TITLE = {"基线": "基线（改前 · 2026-10-06 之前）",
         "实装C": "实装 · 方案C（两态等长 · 绕阀杆轴对称转 90°）"}
FILE = {"基线": "基线.png", "实装C": "实装C.png"}


def _set(els, name, frm, to):
    hit = 0
    for e in els:
        if e["name"] == name:
            e["frm"] = [float(v) for v in frm]
            e["to"] = [float(v) for v in to]
            hit += 1
    assert hit == 1, "%s 命中 %d 次（期望 1）" % (name, hit)


def make(scheme, open_):
    """造该方案在该状态下的 authored elements（其余几何与现状**逐字相同**）。"""
    els = GV.build(open_)
    if scheme == "基线":
        # 改前的旧几何：由 BASE_* **逐字写回**（GV.build 现在出的是方案 C，必须显式覆盖，
        # 否则"基线"会等于"实装C"、对照失去意义）。
        want = BASE_OPEN if open_ else BASE_CLOSED
        _set(els, "lever", want[0], want[1])
    elif scheme == "实装C":
        # 🔴 实装 = GV.build() 的现状（方案 C）——**不覆盖**，而是**断言**它确实等于 C 的
        #    落盘值：生成器几何被改坏（或被人手改产物前先跑了本脚本）时，这里会红。
        want = C_OPEN if open_ else C_CLOSED
        got = None
        for e in els:
            if e["name"] == "lever":
                got = (e["frm"], e["to"])
        assert got is not None, "GV.build 里没有 lever"
        assert ([float(v) for v in got[0]] == [float(v) for v in want[0]]
                and [float(v) for v in got[1]] == [float(v) for v in want[1]]), \
            "GV.build 的 lever=%s 与实装方案 C %s 不符 —— 生成器被改坏了？" % (got, want)
    else:
        raise AssertionError(scheme)
    return els


def build_live(scheme, open_):
    return GV.finalize(make(scheme, open_), "%s/%s" % (scheme, "open" if open_ else "closed"))


# ---------------------------------------------------------------- 读数 / 自检
def lever_of(live):
    for e in live:
        if e["name"] == "lever":
            return e["frm"], e["to"]
    raise AssertionError("live 里没有 lever")


def model_bbox(live):
    lo = [min(e["frm"][i] for e in live) for i in range(3)]
    hi = [max(e["to"][i] for e in live) for i in range(3)]
    return lo, hi


def selfcheck(live):
    """把「若按此方案生成会写出的 MC elements」喂给判据的 analyze()（= 真跑该判据，但不落文件）。"""
    return CS.analyze(GV.mc_model(live)["elements"])


def fmt3(v):
    return "[%s]" % ", ".join(("%g" % x) for x in v)


def lever_line(live):
    f, t = lever_of(live)
    ax = "X" if (t[0] - f[0]) > (t[2] - f[2]) else "Z"
    ln = max(t[0] - f[0], t[2] - f[2])
    return "from%s → to%s · 沿 %s · 长 %.1f · 顶面 y=%.1f" % (fmt3(f), fmt3(t), ax, ln, t[1])


# ---------------------------------------------------------------- 排版小工具
def panel(im, label, sub=None):
    """给一张渲染图套一个带标题栏的框，返回新图。"""
    pad, bar = 8, 46
    out = Image.new("RGBA", (im.width + pad * 2, im.height + bar + pad * 2), BG)
    d = ImageDraw.Draw(out)
    d.rectangle([pad, pad, pad + im.width, pad + bar - 6], outline=(70, 64, 58, 255))
    out.alpha_composite(im.convert("RGBA"), (pad, pad + bar))
    d.text((pad + 8, pad + 6), label, fill=FG, font=GP.get_font(16))
    if sub:
        d.text((pad + 8, pad + 25), sub, fill=DIM, font=GP.get_font(12))
    return out


def render(live, el, W=PH):
    return GV.render_els(live, AZ, el, W=W)


# 把手特写：把取景框收到阀盖上方那一小块（同样跑 pool_render，只是 fit 更紧）
ZOOM_FIT = (3.2, 12.4, 3.2, 12.8, 17.0, 12.8)


def render_zoom(live, el, W=PH, fit=ZOOM_FIT, az=AZ):
    tex = PR.to_tex(Image.open(GV.ATLAS_PNG))
    tris = []
    for e in live:
        conv = {"frm": e["frm"], "to": e["to"],
                "visible": {fc: ([v * GV.UV_PX for v in rect], 0, rot)
                            for fc, (_t, rect, rot) in e["visible"].items()}}
        tris += PR.model_tris([conv], tex_default=0)
    return PR.render([tex], tris, W=W, ss=2, az=az, el=el,
                     center=(8, 8, 8), fit=fit, margin=0.92)


# ---------------------------------------------------------------- 单方案卡（3×2）
def scheme_card(scheme, cl, op):
    panes = [
        ("关 · 斜视", "az=210° el=26°（既有预览同视角）", render(cl, EL)),
        ("开 · 斜视", "az=210° el=26°", render(op, EL)),
        ("关 · 俯视", "纯俯视 el=90° · 见把手朝向", render(cl, EL_TOP)),
        ("开 · 俯视", "纯俯视 el=90° · 见把手朝向", render(op, EL_TOP)),
        ("关 · 特写", "阀盖上方放大 · el=60°（看把手怎么架在阀杆上）", render_zoom(cl, 60.0)),
        ("开 · 特写", "阀盖上方放大 · el=60°", render_zoom(op, 60.0)),
    ]
    cards = [panel(im, a, b) for a, b, im in panes]

    pad, lh = 16, 24
    title_h = 74
    notes = [
        "关杆：%s" % lever_line(cl),
        "开杆：%s" % lever_line(op),
        "俯视图口径：屏幕竖直方向 = 管轴 Z（管从画面上下穿过）；屏幕水平方向 = 横轴 X。",
        "自检（check_model_solid.analyze 口径，逐件 AABB）：关 %d 条 / 开 %d 条违规。%s",
    ]
    bad_c, _ = selfcheck(cl)
    bad_o, _ = selfcheck(op)
    scl = ("无穿模、无同向共面。" if not (bad_c or bad_o) else "见下方红字。")
    notes[3] = notes[3] % (len(bad_c), len(bad_o), scl)

    W = pad + 2 * (cards[0].width + pad)
    H = pad + title_h + 3 * (cards[0].height + 30) + len(notes) * lh + pad + 40
    board = Image.new("RGBA", (W, H), BG)
    d = ImageDraw.Draw(board)

    d.text((pad, pad), TITLE[scheme], fill=ACC, font=GP.get_font(22))
    d.text((pad, pad + 32),
           "管轴 = Z · 阀盖足印 x5..11 / z5..11（顶面 y14.8）· 阀杆 7..9 × 7..9",
           fill=DIM, font=GP.get_font(13))

    for i, c in enumerate(cards):
        r, col = divmod(i, 2)
        board.alpha_composite(c, (pad + col * (c.width + pad),
                                  pad + title_h + r * (c.height + 30)))

    y = pad + title_h + 3 * (cards[0].height + 30) + 4
    for i, t in enumerate(notes):
        f = GP.get_font(14)
        fill = FG
        if i == 3 and (bad_c or bad_o):
            fill = WARN
        d.text((pad, y), t, fill=fill, font=f)
        y += lh
    if bad_c or bad_o:
        for b in (bad_c + bad_o):
            d.text((pad + 16, y), "· " + b, fill=WARN, font=GP.get_font(13))
            y += 20

    p = os.path.join(OUT, FILE[scheme])
    board.convert("RGB").save(p)
    return p, board, (len(bad_c), len(bad_o))


# ---------------------------------------------------------------- 改前/实装 对照
SHORT = {"基线": "改前 · 关 7.6 横杆 / 开 4.4 顺拨杆（两端悬空、开不居中）",
         "实装C": "实装 · 两态等长 6.0 · 同中心 · 对称 90°"}

# 对照板脚注（两处布局/绘制复用同一份，避免两版文字打架）
FOOT = [
    "【改前（基线）的两个观感问题】关杆 x4.2..11.8 比阀盖 x5..11 左右各多 0.8 ⇒ 两端悬空；",
    "关杆长 7.6 / 开杆长 4.4 且开杆不居中 ⇒ 读起来不像「同一个把手转了 90°」。方案 C 一并修掉。",
    "【已知保留项，用户知情并选了纯 C】两态把手顶面仍是 y=16.0 = 格顶：正上方再放方块/管道时与邻块底面同面 ⇒ 理论 z-fight。",
    "（工具/check_gas_pipe_zfight.py 只管 gas_pipe，此项无判据覆盖。）**不要**顺手降到 15.8（那是方案 B，用户没选）。",
    "自检口径 = 工具/check_model_solid.py 的 analyze()：穿模按「交集占小件 ≥90% 即视为合法嵌入」放行；同向共面零面积容差。",
]


def compare(all_cards):
    PW = 280                      # 对照板上的单格边长
    LBLW = 210
    pad = 16
    title_h, sub_h, col_h = 34, 24, 24
    rowcap = 52                   # 图下一行放"自检"标记
    nrow = len(all_cards)
    foot = FOOT
    cols = ["关 · 俯视", "开 · 俯视", "关 · 特写", "开 · 特写"]

    W = pad + LBLW + 4 * (PW + 12) + pad
    H = pad + title_h + sub_h + col_h + nrow * (PW + rowcap) + 8 + len(foot) * 20 + pad
    board = Image.new("RGBA", (W, H), BG)
    d = ImageDraw.Draw(board)

    d.text((pad, pad), "气体阀门 · 把手（lever）造型 · 改前（基线）vs 实装（方案C）",
           fill=ACC, font=GP.get_font(20))
    d.text((pad, pad + title_h),
           "俯视两列是判朝向的主证据（屏幕竖直 = 管轴 Z，左右为镜像）· 特写两列看把手怎么架在阀杆上",
           fill=DIM, font=GP.get_font(13))

    y0 = pad + title_h + sub_h
    for ci, cname in enumerate(cols):
        d.text((pad + LBLW + ci * (PW + 12) + 6, y0), cname, fill=FG, font=GP.get_font(14))

    y = y0 + col_h
    for scheme, images, viol in all_cards:
        d.text((pad + 2, y + 8), scheme, fill=ACC, font=GP.get_font(19))
        d.text((pad + 2, y + 34), SHORT[scheme], fill=FG, font=GP.get_font(13))
        fl, tl = images["closed_lever"]
        fo, to = images["open_lever"]
        d.text((pad + 2, y + 62), "关 %s→%s" % (fmt3(fl), fmt3(tl)),
               fill=DIM, font=GP.get_font(11))
        d.text((pad + 2, y + 78), "开 %s→%s" % (fmt3(fo), fmt3(to)),
               fill=DIM, font=GP.get_font(11))
        d.text((pad + 2, y + 100), "顶面 y=%.1f" % tl[1], fill=DIM, font=GP.get_font(12))
        for ci, key in enumerate(("c_top", "o_top", "c_zoom", "o_zoom")):
            im = images[key].convert("RGBA").resize((PW, PW), Image.LANCZOS)
            header_x = pad + LBLW + ci * (PW + 12)
            board.alpha_composite(im, (header_x, y))
            d.rectangle([header_x, y, header_x + PW, y + PW],
                        outline=(70, 64, 58, 255))
        tag = "自检 %d/%d 违规" % viol
        d.text((pad + 2, y + PW + 8), tag,
               fill=(WARN if (viol[0] or viol[1]) else DIM), font=GP.get_font(12))
        y += PW + rowcap

    # 脚注
    fy = y + 8
    foot = FOOT
    for i, t in enumerate(foot):
        d.text((pad, fy), t, fill=(ACC if i in (0, 2) else DIM), font=GP.get_font(13))
        fy += 20

    p = os.path.join(OUT, "_基线vs实装.png")
    board.convert("RGB").save(p)
    return p


# ---------------------------------------------------------------- main
def main():
    os.makedirs(OUT, exist_ok=True)
    report = []
    all_cards = []

    for scheme in SCHEMES:
        cl = build_live(scheme, False)
        op = build_live(scheme, True)
        bc, _ = selfcheck(cl)
        bo, _ = selfcheck(op)
        lc, lo = lever_of(cl), lever_of(op)
        bl, bh = model_bbox(cl), model_bbox(op)

        p, board, viol = scheme_card(scheme, cl, op)
        report.append((scheme, lc, lo, bl, bh, bc, bo))
        all_cards.append((scheme, {
            "c_top": render(cl, EL_TOP), "o_top": render(op, EL_TOP),
            "c_zoom": render_zoom(cl, 60.0), "o_zoom": render_zoom(op, 60.0),
            "closed_lever": lc, "open_lever": lo,
        }, (len(bc), len(bo))))
        print("== %s" % TITLE[scheme])
        print("   关杆 from%s to%s  (顶面 y=%.2f)" % (fmt3(lc[0]), fmt3(lc[1]), lc[1][1]))
        print("   开杆 from%s to%s  (顶面 y=%.2f)" % (fmt3(lo[0]), fmt3(lo[1]), lo[1][1]))
        print("   整模包围盒 关 %s..%s / 开 %s..%s" % (fmt3(bl[0]), fmt3(bl[1]),
                                                  fmt3(bh[0]), fmt3(bh[1])))
        print("   自检：关 %d 条 / 开 %d 条违规" % (len(bc), len(bo)))
        for b in bc + bo:
            print("      - %s" % b)
        print("   -> %s" % os.path.relpath(p, ROOT).replace("\\", "/"))

    pc = compare(all_cards)
    print("== 对照板 -> %s" % os.path.relpath(pc, ROOT).replace("\\", "/"))
    print("[done] 只写了 %s 下的 %d 个 PNG（%d 张单方案卡 + 1 张对照板）；src/ 未改动。" %
          (os.path.relpath(OUT, ROOT).replace("\\", "/"), len(SCHEMES) + 1, len(SCHEMES)))


if __name__ == "__main__":
    main()

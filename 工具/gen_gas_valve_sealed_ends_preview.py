#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_gas_valve_sealed_ends_preview.py -- 气体阀门「两端黑色封死」两种读法的对照预览（**只出图**）。

用户 2026-10-06 实机原话（就一句）
    「**气体阀门两端黑色封死就行**」

🔴 这句话有两种读法，本脚本把两种**都画出来**让用户挑（见 SCHEMES）
------------------------------------------------------------------
  甲「两端做成纯黑 · 仍可看进去」  = 端口留空，但把**端口那一圈端面**也贴成纯黑
                                     （管腔内壁本来就是纯黑 UV_BORE）
  乙「两端彻底封死」                = 在 z=0 与 z=16 各加一块**铺满内腔 5..11 的纯黑盲板**
                                     ⇒ 不可透视、没有内腔
  现状                              = `gen_gas_valve.build()` 的落盘现状（逐字，不改一个字）

🔴 本脚本的定位（硬规矩）
------------------------------------------------------------------
  * **只出不进**：不写任何 src 资产、不写 blockstate、**绝不**改 `gen_gas_valve.py`。
  * **不跑任何既有生成器**（gen_gas_valve / gen_gas_blocks / gen_gas_pipe_mp 一律不执行），
    也**不跑 gradle**。只是 `import gen_gas_valve as GV`，**读**其中的几何常量与
    `build()` / `finalize()`；预览里的几何与真产物**同源**。
  * 所有 PNG 只写进 `预览/气体阀门/两端封死/`（跑完 `git status` 可复核 src/ 一个字节没变）。
  * 判据影响**真跑**：`import check_dark_cavity as CD`，把「若按此方案生成会写出的 MC elements」
    喂给 `CD.analyze()`（= 该判据的原始入口），**不落任何文件**、不改判据本身。
  * 「能不能透视」的判别：正对管轴的视图后面放一块**透视屏**（浅色棋盘背景板，世界坐标里
    在模型正后方 60 单位）。能看穿 ⇒ 洞里有棋盘；封死 ⇒ 一片纯黑。棋盘板由本脚本用
    `pool_render` 的同一套 z-buffer 画出来（第 2 张贴图索引 1）。

用法（工程根目录）
    python 工具/gen_gas_valve_sealed_ends_preview.py
"""

import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import numpy as np                                  # noqa: E402
from PIL import Image, ImageDraw                    # noqa: E402

import gen_gas_valve as GV                          # noqa: E402  (只读：几何 + 渲染口径)
import pool_render as PR                            # noqa: E402  (只读：同一套软渲染)
import check_model_solid as CS                      # noqa: E402  (只读：判据 analyze)
import check_dark_cavity as CD                      # noqa: E402  (只读：判据 analyze)
import gen_pools as GP                              # noqa: E402  (中文字体)

OUT = os.path.join(ROOT, "预览", "气体阀门", "两端封死")

# 沿用既有 预览/气体阀门/*.png 的口径（380px / 斜视 az=210 el=26）
PH = 380
AZ, EL = 210.0, 26.0          # 斜视（既有预览同角度）
AZ_PORT, EL_PORT = 252.0, 12.0  # 看进端口（既有「5_端口_露暗孔」同角度）
AZ_AXIS, EL_AXIS = 90.0, 0.0  # 正对管轴（看到 z=16 那个端面；屏幕右=+X、上=+Y）
FIT_FULL = (0.0, 0.0, 0.0, 16.0, 17.0, 16.0)
FIT_PORT = (1.2, 1.2, 0.0, 14.8, 14.8, 16.0)   # 端面特写（放大到端口那一圈）

BG = (0x1A, 0x18, 0x16, 255)
FG = (240, 234, 224, 255)
DIM = (170, 162, 152, 255)
ACC = (0xE8, 0xA0, 0x3C, 255)
WARN = (0xE0, 0x6A, 0x50, 255)
OKC = (0x7F, 0xC2, 0x6A, 255)

PLUG_T = 0.5                  # 乙：盲板厚度

SCHEMES = ["现状", "甲", "乙"]
TITLE = {
    "现状": "现状（gen_gas_valve 落盘 · 逐字未改）",
    "甲": "甲：两端做成纯黑 · **仍留空可看进去**",
    "乙": "乙：两端做成纯黑 · **彻底封死（不可透视）**",
}
SHORT = {
    "现状": "管腔两端留空、内壁纯黑；端口那一圈端面是暖钢",
    "甲": "现状 + 端口那一圈端面（管壁 8 个端面）改贴纯黑 UV_BORE",
    "乙": "现状 + z=0 / z=16 各加一块 6x6 纯黑盲板（内腔被封住）",
}
FILE = {"现状": "1_现状.png", "甲": "2_甲_纯黑可看进去.png",
        "乙": "3_乙_纯黑封死.png"}


# ---------------------------------------------------------------- 造三种状态
def plug_el(name, z0, z1):
    """乙用的纯黑盲板（6 面全贴 UV_BORE）。铺满管腔内腔 x/y 5..11。"""
    faces = {fc: (0, list(GV.UV_BORE), 0) for fc in GV.FACES}
    return {"name": name, "frm": [5.0, 5.0, float(z0)], "to": [11.0, 11.0, float(z1)],
            "faces": faces, "group": "plug"}


def build_state(state, open_):
    """返回该状态在该开/关下的 authored elements（**过 finalize 闸之后**的 live 列表）。

    🔴 三种状态**共用** `GV.build()` 的同一份底稿，差别只在本函数里显式写出，
       ⇒ 对照里除这几处之外**没有别的变量**。
    """
    els = GV.build(open_)
    if state == "现状":
        pass
    elif state == "甲":
        # 只改 4 条管壁的 north/south 端面（= 端口那一圈的暖钢端面）→ 纯黑。
        hit = 0
        for e in els:
            if e["name"].startswith("tube."):
                for fc in ("north", "south"):
                    _t, rect, rot = e["faces"][fc]
                    e["faces"][fc] = (_t, list(GV.UV_BORE), rot)
                    hit += 1
        assert hit == 8, "甲：期望改 8 个管壁端面，实际 %d" % hit
    elif state == "乙":
        els.append(plug_el("plug.n", 0.0, PLUG_T))
        els.append(plug_el("plug.s", 16.0 - PLUG_T, 16.0))
    else:
        raise AssertionError(state)
    return GV.finalize(els, "两端封死/%s/%s" % (state, "open" if open_ else "closed"))


# ---------------------------------------------------------------- 判据影响（真跑，只读）
def judge(live, open_):
    """把「若按此方案生成会写出的 MC elements」喂给 check_dark_cavity.analyze()。"""
    name = "gas_valve_open.json" if open_ else "gas_valve.json"
    mc = GV.mc_model(live)["elements"]
    bad, notes = CD.analyze(name, CD.PORTS[name], mc)
    return bad, notes, mc


def solid_check(live):
    """check_model_solid.analyze() 口径（穿模 / 同向共面）。"""
    return CS.analyze(GV.mc_model(live)["elements"])


# ---------------------------------------------------------------- 渲染
def _checker_tex(n=64, cell=4):
    """透视屏贴图（第 2 张）：浅色细棋盘 —— 一眼看出「洞后面有东西」。"""
    c1 = np.array([168, 198, 220], dtype=np.float32)
    c2 = np.array([140, 172, 196], dtype=np.float32)
    a = np.zeros((n, n, 4), dtype=np.float32)
    a[..., 3] = 255.0
    for y in range(n):
        for x in range(n):
            a[y, x, :3] = c1 if ((x // cell + y // cell) % 2 == 0) else c2
    return a


_BD_S = 22.0        # 透视屏半边长（世界单位；fit 框半宽 ~12 ⇒ 够盖满）
_BD_DIST = 60.0     # 在模型**正后方**（−d 方向）多远


def backdrop_tris(az, el, tex_index=1):
    """一块垂直于视线的浅色棋盘板，放在模型正后方。

    🔴 方向：`PR._basis` 的 `d` 指向**相机**（pz 越大越近），所以「后方」= center − d*dist。
       放反了会整块盖住模型（这不是猜的：z-buffer 的 upd 判据是 z > sub）。
    """
    d, r, u = PR._basis(az, el)
    base = np.array([8.0, 8.0, 8.0]) - d * _BD_DIST

    def p(a, b):
        return (base + r * (_BD_S * a) + u * (_BD_S * b)).tolist()

    K = 64.0
    quad = [(p(-1, -1), (0.0, 0.0)), (p(1, -1), (K, 0.0)),
            (p(1, 1), (K, K)), (p(-1, 1), (0.0, K))]
    out = []
    for (i, j, k) in ((0, 1, 2), (0, 2, 3)):
        pts = [quad[i], quad[j], quad[k]]
        out.append({"p": [q[0] for q in pts], "uv": [q[1] for q in pts],
                    "shade": 1.0, "tex": tex_index})
    return out


_TEX_CACHE = {}


def _atlas_tex():
    if "a" not in _TEX_CACHE:
        _TEX_CACHE["a"] = PR.to_tex(Image.open(GV.ATLAS_PNG))
    if "c" not in _TEX_CACHE:
        _TEX_CACHE["c"] = _checker_tex()
    return _TEX_CACHE["a"], _TEX_CACHE["c"]


def render_live(live, az, el, W=PH, fit=None, backdrop=False, margin=0.9):
    atlas, checker = _atlas_tex()
    texs = [atlas, checker] if backdrop else [atlas]
    tris = []
    for e in live:
        conv = {"frm": e["frm"], "to": e["to"],
                "visible": {fc: ([v * GV.UV_PX for v in rect], 0, rot)
                            for fc, (_t, rect, rot) in e["visible"].items()}}
        tris += PR.model_tris([conv], tex_default=0)
    if backdrop:
        tris += backdrop_tris(az, el, tex_index=1)
    return PR.render(texs, tris, W=W, ss=2, az=az, el=el,
                     center=(8, 8, 8), fit=(fit or FIT_FULL), margin=margin)


# ---------------------------------------------------------------- 排版
def panel(im, label, sub=None, w=None):
    pad, bar = 8, 46
    out = Image.new("RGBA", (im.width + pad * 2, im.height + bar + pad * 2), BG)
    d = ImageDraw.Draw(out)
    d.rectangle([pad, pad, pad + im.width, pad + bar - 6], outline=(70, 64, 58, 255))
    out.alpha_composite(im.convert("RGBA"), (pad, pad + bar))
    d.text((pad + 8, pad + 6), label, fill=FG, font=GP.get_font(16))
    if sub:
        d.text((pad + 8, pad + 25), sub, fill=DIM, font=GP.get_font(12))
    return out


def fmt3(v):
    return "[%s]" % ", ".join(("%g" % x) for x in v)


def live_of(live, name):
    for e in live:
        if e["name"] == name:
            return e
    raise AssertionError("live 里没有 %s" % name)


# ---------------------------------------------------------------- 单状态卡（3 视角 × 开/关）
VIEWS = [
    ("斜视", "az=210° el=26°（既有预览同视角）· 看它跟阀体/把手/相邻管段的关系", "iso"),
    ("看进端口（带透视屏）", "az=252° el=12°（既有「端口_露暗孔」同角度）· 看进去有没有深度",
     "port"),
    ("正对管轴（带透视屏）", "az=90° el=0° · 能看穿 ⇒ 洞里有棋盘；封死 ⇒ 一片纯黑", "axis"),
]


def scheme_card(state, imgs, lives, cd_notes):
    cards = [panel(imgs[st][view], "%s · %s" % ("关" if st == "closed" else "开", lab), sub)
             for (lab, sub, view) in VIEWS for st in ("closed", "open")]

    pad, lh = 16, 24
    title_h = 74
    bad_c = solid_check(lives["closed"])[0]
    bad_o = solid_check(lives["open"])[0]
    notes = [
        "管轴 = Z（authored）· 内腔 x/y 5..11 · 法兰外框 3..13 · 阀盖足印 x5..11",
        "本态相对现状的改动：%s" % ("（无 —— 逐字等于 gen_gas_valve.build()）"
                                    if state == "现状" else SHORT[state]),
        "check_dark_cavity：%s" % cd_notes,
        "check_model_solid（只读口径）：关 %d 条 / 开 %d 条违规。%s"
        % (len(bad_c), len(bad_o), "无穿模、无同向共面。" if not (bad_c or bad_o) else "见下。"),
    ]
    W = pad + 2 * (cards[0].width + pad)
    nrow = len(VIEWS)
    H = pad + title_h + nrow * (cards[0].height + 30) + len(notes) * lh + pad + 40
    board = Image.new("RGBA", (W, H), BG)
    d = ImageDraw.Draw(board)
    d.text((pad, pad), TITLE[state].replace("**", ""), fill=ACC, font=GP.get_font(21))
    d.text((pad, pad + 32), SHORT[state], fill=FG, font=GP.get_font(13))
    for i, c in enumerate(cards):
        r, col = divmod(i, 2)
        board.alpha_composite(c, (pad + col * (c.width + pad),
                                  pad + title_h + r * (c.height + 30)))
    y = pad + title_h + nrow * (cards[0].height + 30) + 4
    for i, t in enumerate(notes):
        fill = FG
        if i == 2 and ("FAIL" in t or "红" in t):
            fill = WARN
        d.text((pad, y), t, fill=fill, font=GP.get_font(13))
        y += lh
    for b in (bad_c + bad_o):
        d.text((pad + 16, y), "· " + b, fill=WARN, font=GP.get_font(12))
        y += 19
    p = os.path.join(OUT, FILE[state])
    board.convert("RGB").save(p)
    return p


# ---------------------------------------------------------------- 总对照
ROWS = ["现状", "甲", "乙"]
COLS = [("关 · 斜视", "closed", "iso"), ("开 · 斜视", "open", "iso"),
        ("关 · 看进端口", "closed", "port"), ("开 · 看进端口", "open", "port"),
        ("关 · 正对轴", "closed", "axis"), ("开 · 正对轴", "open", "axis")]


def compare_board(cache, verdicts):
    PW = 260
    LBLW = 300
    pad = 16
    title_h, sub_h, col_h = 36, 24, 26
    rowcap = 46
    foot = [
        "【判据影响 · 真跑 check_dark_cavity.analyze（只读）】本脚本已把每种状态的 elements 喂进去，逐条结果见下方 tag。",
        "· 现状 = 甲（最小读法）＝绿：端口 Z=0/16 内腔铺满 0%、纯黑腔面 4 个（≥4）。**若你说的『甲』就是『内腔已经贴了纯黑』，那就不用改任何东西。**",
        "· 本图里的甲 = 现状 + 端口内圈端面也贴黑（更强的读法）⇒ 判据仍绿（A 段几何没动、B 段黑面只会变多）。",
        "· 乙（两端盲板封死）⇒ A 段必红：盲板落在 z=0 / z=16 端面平面上，内腔铺满 100%（判据阈值 90%）。check_dark_cavity 否掉的就是这一条。",
        "【透视屏口径】「看进端口」与「正对轴」四列，模型正后方 60 世界单位放了一块浅色棋盘板（不同 az/el 都垂直于视线）。洞是开的 ⇒ 洞里能看见棋盘；封死 ⇒ 端面一块纯黑、棋盘被挡住。",
        "【本图没画的东西】两侧邻管**没画**（gas_pipe 一家禁碰，也不给它加变量）；改用「正后方棋盘板」做透视判别 —— 它就是任务里说的「管子/背景」里的背景一路。",
    ]
    W = pad + LBLW + len(COLS) * (PW + 12) + pad
    H = pad + title_h + sub_h + col_h + len(ROWS) * (PW + rowcap) + 8 + len(foot) * 21 + pad
    board = Image.new("RGBA", (W, H), BG)
    d = ImageDraw.Draw(board)
    d.text((pad, pad), "气体阀门 · 两端黑色封死 · 现状 / 甲（可看进去）/ 乙（封死）· 开 + 关",
           fill=ACC, font=GP.get_font(21))
    d.text((pad, pad + title_h),
           "管轴 = Z · 开/关是两套模型 · 每态六个视角：斜视（跟阀体/把手的关系）+ 看进端口 + 正对轴（能不能透视）",
           fill=DIM, font=GP.get_font(13))
    y0 = pad + title_h + sub_h
    for ci, (cname, _st, _v) in enumerate(COLS):
        d.text((pad + LBLW + ci * (PW + 12) + 6, y0), cname, fill=FG, font=GP.get_font(14))
    y = y0 + col_h
    for state in ROWS:
        d.text((pad + 2, y + 6), state, fill=ACC, font=GP.get_font(20))
        for i, t in enumerate(_wrap(SHORT[state], 30)):
            d.text((pad + 2, y + 34 + i * 17), t, fill=FG, font=GP.get_font(12))
        bad, notes = verdicts[state]
        for i, t in enumerate(_wrap("判据：%s" % notes, 32)):
            d.text((pad + 2, y + 34 + 2 * 17 + i * 16), t,
                   fill=(WARN if bad else OKC), font=GP.get_font(11))
        for ci, (_cname, st, view) in enumerate(COLS):
            im = cache[(state, st, view)].convert("RGBA").resize((PW, PW), Image.LANCZOS)
            hx = pad + LBLW + ci * (PW + 12)
            board.alpha_composite(im, (hx, y))
            d.rectangle([hx, y, hx + PW, y + PW], outline=(70, 64, 58, 255))
        y += PW + rowcap
    fy = y + 8
    for i, t in enumerate(foot):
        d.text((pad, fy), t, fill=(ACC if t.startswith("【") else DIM), font=GP.get_font(12))
        fy += 21
    p = os.path.join(OUT, "_总对照_3态x开关.png")
    board.convert("RGB").save(p)
    return p


def _wrap(s, n):
    s = s.replace("**", "")
    return [s[i:i + n] for i in range(0, len(s), n)] or [""]


# ---------------------------------------------------------------- 端面特写
def closeup_board(cache, verdicts):
    PW = 420
    LBLW = 260
    pad = 16
    title_h, sub_h, col_h = 36, 26, 26
    rowcap = 30
    foot = [
        "【怎么读这张】正对管轴看**端口**：外圈奶油/暖钢 = 法兰；往里第 2 圈 = 管壁端面；再往里 = 管腔内壁。",
        "· 现状：端口留空，看进去能看见**深处的闸板**（关=整片、开=细条）——洞里不是黑底，能读作「通的」。",
        "· 甲：端口那一圈端面也贴成纯黑 ⇒ 整圈全黑、只剩中央的洞，看进去仍是**有深度的黑腔**（棋盘透出来一点点）。",
        "· 乙：z=0 / z=16 各一块 6x6 纯黑盲板 ⇒ 端面是一块**纯黑平面**，棋盘一像素也透不出来。",
        "🔴 判据：乙 会让 check_dark_cavity 的 A 段（端面留空）在 Z=0 与 Z=16 都报 100% 铺满 ⇒ 必红；甲 与现状都绿。",
    ]
    W = pad + LBLW + 2 * (PW + 12) + pad
    H = pad + title_h + sub_h + col_h + len(ROWS) * (PW + rowcap) + 8 + len(foot) * 21 + pad
    board = Image.new("RGBA", (W, H), BG)
    d = ImageDraw.Draw(board)
    d.text((pad, pad), "端面特写放大 · 正对管轴（az=90° el=0°）· 看「内腔」还是「平面」",
           fill=ACC, font=GP.get_font(21))
    d.text((pad, pad + title_h),
           "模型正后方有浅色棋盘板：**能透出来 = 还是洞；透不出来 = 封死**",
           fill=DIM, font=GP.get_font(13))
    y0 = pad + title_h + sub_h
    for ci, cn in enumerate(("关", "开")):
        d.text((pad + LBLW + ci * (PW + 12) + 6, y0), cn, fill=FG, font=GP.get_font(15))
    y = y0 + col_h
    for state in ROWS:
        d.text((pad + 2, y + 8), state, fill=ACC, font=GP.get_font(20))
        bad, notes = verdicts[state]
        for i, t in enumerate(_wrap(notes, 26)):
            d.text((pad + 2, y + 36 + i * 17), t,
                   fill=(WARN if bad else OKC), font=GP.get_font(12))
        for ci, st in enumerate(("closed", "open")):
            im = cache[(state, st, "zoom")].convert("RGBA").resize((PW, PW), Image.LANCZOS)
            hx = pad + LBLW + ci * (PW + 12)
            board.alpha_composite(im, (hx, y))
            d.rectangle([hx, y, hx + PW, y + PW], outline=(70, 64, 58, 255))
        y += PW + rowcap
    fy = y + 8
    for i, t in enumerate(foot):
        d.text((pad, fy), t, fill=(ACC if t.startswith("【") or t.startswith("🔴") else DIM),
               font=GP.get_font(12))
        fy += 21
    p = os.path.join(OUT, "_端面特写_内腔vs平面.png")
    board.convert("RGB").save(p)
    return p


# ---------------------------------------------------------------- 几何读数（给报告）
def describe(state):
    print("== %s" % state)
    for open_ in (False, True):
        live = build_state(state, open_)
        print("   %s：%d elements（finalize 之后）" % ("开" if open_ else "关", len(live)))
        for e in live:
            if e["name"] in ("tube.w", "tube.e", "tube.d", "tube.u",
                             "plug.n", "plug.s", "gate"):
                print("      %-8s from%s to%s  可见面=%s"
                      % (e["name"], fmt3(e["frm"]), fmt3(e["to"]),
                         ",".join(sorted(e["visible"]))))


def main():
    os.makedirs(OUT, exist_ok=True)
    cache = {}
    verdicts = {}
    live_cache = {}

    # ---- 判据 + 读数 ----
    print("# 基线与三态的几何读数 -------------------------------------------")
    for state in SCHEMES:
        describe(state)
        bad_c, notes_c, _ = judge(build_state(state, False), False)
        bad_o, notes_o, _ = judge(build_state(state, True), True)
        bad = bad_c + bad_o
        summary = ("绿（关：%s / 开：%s）" % (notes_c[0], notes_o[0]) if not bad
                   else "红 %d 条：%s" % (len(bad), bad[0]))
        verdicts[state] = (bad, summary)
        print("   check_dark_cavity：%s" % summary)
        for b in bad:
            print("      - %s" % b)
        if state == "现状":
            print("   现状 相对 gen_gas_valve.build() 的改动：无（本脚本不覆盖、只读取）")

    # ---- 渲染 ----
    print("\n# 出图 -----------------------------------------------------------")
    for state in SCHEMES:
        cl = build_state(state, False)
        op = build_state(state, True)
        live_cache[(state, "closed")] = cl
        live_cache[(state, "open")] = op
        for st, li in (("closed", cl), ("open", op)):
            cache[(state, st, "iso")] = render_live(li, AZ, EL)
            cache[(state, st, "port")] = render_live(li, AZ_PORT, EL_PORT, backdrop=True)
            cache[(state, st, "axis")] = render_live(li, AZ_AXIS, EL_AXIS, backdrop=True)
            cache[(state, st, "zoom")] = render_live(
                li, AZ_AXIS, EL_AXIS, W=PH, fit=FIT_PORT, backdrop=True, margin=0.96)

    for state in SCHEMES:
        p = scheme_card(state,
                        {st: {v: cache[(state, st, v)] for v in ("iso", "port", "axis")}
                         for st in ("closed", "open")},
                        {st: live_cache[(state, st)] for st in ("closed", "open")},
                        verdicts[state][1])
        print("   %s" % os.path.relpath(p, ROOT).replace("\\", "/"))

    # 每态每个开/关、每个视角的单图（方便直接翻看/挑图）
    for state in SCHEMES:
        for st in ("closed", "open"):
            for view, tag in (("iso", "斜视"), ("port", "看进端口_透视屏"),
                              ("axis", "正对轴_透视屏"), ("zoom", "端面特写")):
                im = cache[(state, st, view)]
                p = os.path.join(OUT, "%s_%s_%s.png" % (state, "开" if st == "open" else "关", tag))
                im.save(p)

    p1 = compare_board(cache, verdicts)
    print("   %s" % os.path.relpath(p1, ROOT).replace("\\", "/"))
    p2 = closeup_board(cache, verdicts)
    print("   %s" % os.path.relpath(p2, ROOT).replace("\\", "/"))

    n = len(os.listdir(OUT))
    print("\n[done] 只写了 %s 下的 %d 个 PNG；src/ 未改动、既有生成器未执行。"
          % (os.path.relpath(OUT, ROOT).replace("\\", "/"), n))


if __name__ == "__main__":
    main()

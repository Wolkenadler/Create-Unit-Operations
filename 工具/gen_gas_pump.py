# -*- coding: utf-8 -*-
"""
gen_gas_pump.py -- entry point for the Gas Pump round.

Deliverables (nothing registered, no java, no gradle, no src/ writes):
  预览/气体泵/                      previews + index.html + data.json
  预览/气体泵/mc/...                mirror of the resource-pack path so the
                                    PROJECT'S OWN UV checker can see it
  工具/bbmodel/gas_pump/            .bbmodel per item (png base64 embedded)

Usage: cd 工具 && python gen_gas_pump.py
"""

import os
import sys
import json
import math
import base64
import re

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import pump_lib as P
import sep_lib as S
import gas_pipe_lib as GPL
import gas_lib as GL
import pool_lib as PL
import pool_render as PR
import gen_pools as GP
from PIL import Image, ImageDraw

OUT = os.path.join(ROOT, "预览", "气体泵")
BB = os.path.join(ROOT, "工具", "bbmodel", "gas_pump")
MC = os.path.join(OUT, "mc", "src", "main", "resources", "assets", "unit_operations")

with open(os.path.join(HERE, "pump_texts.json"), encoding="utf-8") as fp:
    T = json.load(fp)

ITEM_W = 420
DOCK_W = 640
LINE_W = 980
AZ = 305.0
EL = 23.0


def trim(im, bg=(24, 22, 20), pad=12):
    import numpy as np
    a = np.asarray(im.convert("RGB")).astype(int)
    mask = np.any(np.abs(a - np.array(bg)) > 6, axis=2)
    ys, xs = np.where(mask)
    if len(xs) == 0:
        return im
    x0 = max(0, int(xs.min()) - pad)
    x1 = min(im.width, int(xs.max()) + pad + 1)
    y0 = max(0, int(ys.min()) - pad)
    y1 = min(im.height, int(ys.max()) + pad + 1)
    return im.crop((x0, y0, x1, y1))


def font(size=13):
    return GP.get_font(size)


def b64(path):
    with open(path, "rb") as fp:
        return base64.b64encode(fp.read()).decode("ascii")


def wrap(s, n):
    toks = re.findall(r"[0-9A-Za-z\.\-]+|.", s)
    lines, cur = [], ""
    for t in toks:
        if cur and len(cur) + len(t) > n:
            lines.append(cur)
            cur = ""
        cur += t
    if cur:
        lines.append(cur)
    return lines


def cull(all_els, coarse=0.5):
    orig = PL._sample

    def _step(face, frm, to, step=None):
        return orig(face, frm, to, step=coarse)
    PL._sample = _step
    try:
        PL.resolve_faces(all_els)
    finally:
        PL._sample = orig
    return all_els


def render_scene(textures, batches, az, el, W, ss=2, margin=0.9, fit=None):
    tris = []
    for els, idx in batches:
        tris.extend(PR.model_tris(els, tex_default=idx))
    all_els = [e for els, _ in batches for e in els]
    x0, y0, z0, x1, y1, z1 = S.GPL.bbox(all_els) if fit is None else fit
    center = ((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0)
    return PR.render(textures, tris, W=W, ss=ss, az=az, el=el,
                     center=center, fit=(x0, y0, z0, x1, y1, z1), margin=margin)


def rotate_tris_y(tris, deg, cx=P.WHEEL_AXIS[0], cz=P.WHEEL_AXIS[1]):
    """Rotate a triangle soup about the vertical axis x=cx,z=cz.  Used ONLY for
    the preview: the real rotation is a BER pose on the named 'wheel' group."""
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    out = []
    for t in tris:
        d = dict(t)
        pts = []
        for (x, y, z) in t["p"]:
            dx, dz = x - cx, z - cz
            pts.append((cx + dx * ca + dz * sa, y, cz - dx * sa + dz * ca))
        d["p"] = pts
        out.append(d)
    return out


def C(piece):
    return GPL.assemble_piece(piece, "C")


def sh(els, dx=0.0, dy=0.0, dz=0.0):
    return GPL.shift(els, dx, dy, dz)


def scene(*lists, coarse=0.5):
    all_els = []
    for L in lists:
        all_els.extend(L)
    return cull(all_els, coarse)


def caption(d, x, y, text, col=(240, 234, 224, 255), size=16):
    d.text((x, y), text, fill=col, font=font(size))


def compose_row(ims, caps, title, path, TEXTH=92, sub=None):
    PAD = 14
    W = PAD + sum(im.width + PAD for im in ims)
    H = PAD + 34 + max(im.height for im in ims) + TEXTH + PAD
    sheet = Image.new("RGBA", (W, H), (0x1A, 0x18, 0x16, 255))
    d = ImageDraw.Draw(sheet)
    caption(d, PAD, PAD, title, size=20)
    x = PAD
    y0 = PAD + 34
    for im, cap in zip(ims, caps):
        sheet.alpha_composite(im.convert("RGBA"), (x, y0))
        for j, line in enumerate(wrap(cap, 30)[:4]):
            d.text((x + 2, y0 + im.height + 6 + j * 16), line,
                   fill=(160, 152, 141, 255), font=font(12))
        x += im.width + PAD
    if sub:
        for j, line in enumerate(wrap(sub, 120)[:2]):
            d.text((PAD, y0 + max(im.height for im in ims) + 6 + 66 + j * 16), line,
                   fill=(196, 96, 42, 255), font=font(13))
    sheet.save(path)
    return sheet


# ------------------------------------------------------------------- gates
def check_banned(atlas):
    banned = (0xE7, 0x5B, 0x12)
    px = atlas.load()
    hits = []
    for y in range(atlas.height):
        for x in range(atlas.width):
            r, g, b, a = px[x, y]
            if a >= 128 and abs(r - banned[0]) <= 6 and abs(g - banned[1]) <= 6 \
                    and abs(b - banned[2]) <= 6:
                hits.append((x, y, (r, g, b)))
    if hits:
        print("\n[FAIL] banned colour #E75B12 found in %d texels: %s" % (len(hits), hits[:6]))
        return False
    print("[PASS] #E75B12 absent from the atlas (tolerance +-6/255).")
    return True


def check_family_untouched():
    """Rebuild the atlas WITHOUT the three pump tiles and assert the C tiles AND
    the separator round's tiles are byte-identical under the pump's additions."""
    extra = tuple(P.TILES_NEW.keys())
    full = dict(GPL.TILES)
    keep = {k: v for k, v in GPL.TILES.items() if k not in extra}
    GPL.TILES.clear()
    GPL.TILES.update(keep)
    try:
        pure = S.build_atlas().convert("RGBA")
    finally:
        GPL.TILES.clear()
        GPL.TILES.update(full)
    mine = P.build_atlas().convert("RGBA").crop((0, 0, 128, 80))
    same = pure.crop((0, 0, 128, 80)).tobytes() == mine.tobytes()
    if not same:
        print("\n[FAIL] the C/separator tiles drifted when the pump tiles were added.")
        return False
    print("[PASS] C + separator atlas rows (0..79) byte-identical after adding pump tiles.")
    return True


def check_port_marks_neutral(atlas):
    """**端面标记去方向化（乙）**的生成器侧自闸 —— 用户 2026-10-06 裁定：

        「(乙) 让端面标记不再假装表达方向（中性符号），方向只靠流向牌 + 色码」

    判据 = 「整格**左右镜像后逐像素与自己相同**」。两个端口法兰的端面瓦片必须都过。

    ⚠️ 本闸**必须在候选 C 之后跑**（`P.build_atlas()` 会洗气泵自己那 12 格，
       `PORT_IN/PORT_OUT` 都在里面）—— 实测候选 C 的 seam / rowgrad / 收口
       对这枚左右对称的徽记是**保持对称**的（洗前洗后逐像素镜像恒等），
       但那是实测结论、不是可依赖的性质 ⇒ 闸就压在建完 atlas 的那一份上。
    🔴 与 工具/check_gas_pump_arrow.py 的 B3 段 / 自测第 88、93 组读的是**同一条事实**，
       但**刻意各写一份**：那两处读**出货 PNG**（`gas_pump.png`），本处读内存图集。
    """
    bad = [k for k in sorted(P.PORT_MARK_TILES) if not S.port_mark_mirror_ok(atlas, k)]
    if bad:
        print("\n[FAIL] port marks are NOT left-right mirror-symmetric (they would "
              "pretend to express a direction): %s" % bad)
        return False
    print("[PASS] the %d end-face port marks are left-right mirror-symmetric "
          "(no direction is expressed): %s"
          % (len(P.PORT_MARK_TILES), sorted(P.PORT_MARK_TILES)))
    return True


def main():
    for p in (OUT, BB, MC, os.path.join(MC, "models", "block"),
              os.path.join(MC, "textures", "block")):
        os.makedirs(p, exist_ok=True)

    atlas = P.build_atlas()
    pipe_tex = PR.to_tex(atlas)
    png = PL.png_bytes(atlas)

    cham_els, _ = GL.assemble("V4")
    cham_tex = PR.to_tex(GL.build_atlas())

    data = {"generator": "工具/gen_gas_pump.py", "source_facts": T["facts"],
            "wheel": T["wheel"], "items": []}

    items = {}
    for item in ("pump_c", "pump_r"):
        els, gr = P.assemble(item)
        items[item] = (els, gr)

    # -------------------------------------------------- 1) single renders
    sims = []
    for item, (els, gr) in items.items():
        im = trim(render_scene([pipe_tex], [(els, 0)], AZ, EL, ITEM_W))
        im.save(os.path.join(OUT, "_item_%s.png" % item))
        sims.append(im)
        print("single  %-8s %d elements" % (item, len(els)))

    rows = [dict(id="C", cn=T["pumps"]["C"]["cn"], intent=T["pumps"]["C"]["intent"]),
            dict(id="R", cn=T["pumps"]["R"]["cn"], intent=T["pumps"]["R"]["intent"])]
    compose_row(sims, [T["pumps"]["C"]["intent"], T["pumps"]["R"]["intent"]],
                T["captions"]["compare"], os.path.join(OUT, "_pump_对比.png"))

    # -------------------------------------------------- 2) dock with C pipe
    for k, item in (("C", "pump_c"), ("R", "pump_r")):
        pump = items[item][0]
        line = scene(sh(pump, 0, 0, 0),
                     sh(C("run"), -16, 0, 0), sh(C("elbow"), -32, 0, 0),
                     sh(C("run"), 16, 0, 0), sh(C("endcap"), 32, 0, 0))
        im = render_scene([pipe_tex], [(line, 0)], 300.0, 20.0, DOCK_W)
        trim(im).save(os.path.join(OUT, "_pump_%s_dockC.png" % k.lower()))

    # -------------------------------------------------- 3) hand wheel closeups
    for k, item in (("C", "pump_c"), ("R", "pump_r")):
        els = items[item][0]
        wheel = P.elements_of(els, "wheel")
        static = [e for e in els if e.get("group") != "wheel"]
        panels = []
        caps = []
        for deg in (0, 30, 60):
            wt = rotate_tris_y(PR.model_tris(wheel, 0), deg)
            st = PR.model_tris(static, 0)
            tris = st + wt
            fit = (0.0, 9.0, 0.0, 16.0, 16.2, 16.0)
            cx = (fit[0] + fit[3]) / 2.0
            cy = (fit[1] + fit[4]) / 2.0
            cz = (fit[2] + fit[5]) / 2.0
            im = PR.render([pipe_tex], tris, W=300, ss=2, az=305.0, el=42.0,
                           center=(cx, cy, cz), fit=fit, margin=0.95)
            panels.append(trim(im))
            caps.append(T["captions"]["wheel_ang"] % deg)
        cmap = P.wheel_clearance_map(els, scale=20)
        compose_row(panels, caps, T["captions"]["wheel"] % k,
                    os.path.join(OUT, "_pump_%s_wheel.png" % k.lower()),
                    TEXTH=70, sub=T["captions"]["wheel_note"])
        cmap.save(os.path.join(OUT, "_pump_%s_clearance.png" % k.lower()))

    # -------------------------------------------------- 4) stress interface
    # the drive sits on the NORTH face of pump_c and the SOUTH face of pump_r,
    # so the preview coupler (authored along +X, exactly like the separator's)
    # is quarter-turned onto the matching face before it is bolted on.
    for k, item, kind, az in (("C", "pump_c", "R1", 272.0),
                              ("R", "pump_r", "R2", 88.0)):
        base = items[item][0]
        ims = []
        for maker, cap, fn in (
                (lambda E: S.coupler_shaft_x(E, "drive", x0=17.7),
                 "couple with a Create shaft (4x4)", "_pump_%s_drive_shaft.png" % k.lower()),
                (lambda E: S.coupler_gear_x(E, "drive", x0=17.7),
                 "couple with a Create cogwheel", "_pump_%s_drive_gear.png" % k.lower())):
            els = sh(base, 0, 0, 0)
            tmp = []
            maker(tmp)
            els.extend(P.rot_y(tmp, kind))
            els = cull(els)
            im = trim(render_scene([pipe_tex], [(els, 0)], az, 18.0, DOCK_W))
            im.save(os.path.join(OUT, fn))
            ims.append(im)
        compose_row(ims, ["couple with a Create shaft (4x4)", "couple with a Create cogwheel"],
                    T["captions"]["stress"], os.path.join(OUT, "_pump_%s_drive.png" % k.lower()),
                    TEXTH=44)

    # -------------------------------------------------- 5) whole line
    sep_els, _ = S.assemble("sep_a")
    pump = items["pump_c"][0]
    line = []
    for L in (sh(C("port"), 0, 16, 0), sh(C("spool"), 0, 32, 0),
              sh(C("elbow"), 0, 48, 0), sh(C("run"), 16, 48, 0),
              sh(pump, 32, 48, 0), sh(C("run"), 48, 48, 0),
              sh(sep_els, 64, 48, 0)):
        line.extend(L)
    scene(list(cham_els) + line)
    lim = render_scene([cham_tex, pipe_tex],
                       [(list(cham_els), 0), (line, 1)], 300.0, 18.0, LINE_W)
    trim(lim).save(os.path.join(OUT, "_pump_line.png"))

    # -------------------------------------------------- 6) atlas debug
    used = []
    for item in ("pump_c", "pump_r"):
        for k in P.used_tiles(items[item][0]):
            if k not in used:
                used.append(k)
    # 🔴 2026-10-04「哪边进、哪边出」轮：端口标识那两张瓦片是**气泵的出货美术**，
    #    但它们由 工具/gen_gas_pump_assets.py 的**插座那一步**落到模型上（预览装配里
    #    in/out 的法兰件会被 socket_lib 换成空心插座）⇒ 预览装配本身**用不到**它们，
    #    于是 iso / 每瓦片 ≤8 色 / 无纯黑 这三道闸会漏掉它们。这里显式并入，
    #    让新瓦片与别的出货瓦片受同一套门禁。
    for k in P.PORT_MARK_TILES:
        if k not in used:
            used.append(k)
    # 🔴 2026-10-06「流向牌」轮：两枚流向牌瓦片同理并入 —— 它们也只由
    #    gen_gas_pump_assets.py 的**改 uv** 那一步落到模型上（预览装配里牌子用的是
    #    正转那枚，反转那枚在预览里根本没人采样）⇒ 不显式并入就会漏过同一套门禁。
    for k in P.SIGN_TILES:
        if k not in used:
            used.append(k)
    # 🔴 2026-10-06「端口法兰 P2」轮：两枚**法兰侧面**瓦片同理并入 —— 它们只由
    #    gen_gas_pump_assets.py 的 hollow_port(uv_shell=...) 落到模型上（预览装配里
    #    法兰侧面还是暖钢）⇒ 不显式并入，iso / 每瓦片 <=8 色 / 无纯黑这三道闸会漏掉
    #    它们 —— 而它们恰是本轮新画的、最该被门禁盯住的两格。
    for k in P.PORT_COVER_TILES.values():
        if k not in used:
            used.append(k)
    # 🔴 2026-10-06「彩色圈箭头方向」轮：**反转态专用的镜像箭头瓦片**同理并入 ——
    #    它们只由 工具/gen_gas_pump_assets.with_rev_marks 落到**反转孪生**上，而预览
    #    装配画的是正转机身（三支箭头用的都是正转那三格）⇒ 不显式并入，那一格就
    #    完全没进过任何门禁（iso / 每瓦片 <=8 色 / 无纯黑 / 调色板顺序）。
    for k in P.ARROW_TILES:
        if k not in used:
            used.append(k)
    atlas.resize((P.ATLAS * 6, P.ATLAS * 6), Image.NEAREST).save(
        os.path.join(OUT, "_atlas.png"))
    S.debug_map(atlas, used, T["captions"]["atlas"]).save(
        os.path.join(OUT, "_tiles.png"))

    # -------------------------------------------------- 7) exports
    for item, (els, gr) in items.items():
        tex_name = "pump_%s.png" % item.split("_")[1]
        ref = "unit_operations:block/pump_%s" % item.split("_")[1]
        bb, mc = P.export_model(els, gr, tex_name, png, ref)
        with open(os.path.join(BB, "pump_%s.bbmodel" % item.split("_")[1]), "w",
                  encoding="utf-8", newline="\n") as fp:
            json.dump(bb, fp, ensure_ascii=False, indent=1)
        with open(os.path.join(MC, "models", "block", "pump_%s.json" % item.split("_")[1]), "w",
                  encoding="utf-8", newline="\n") as fp:
            json.dump(mc, fp, ensure_ascii=False, indent=2)
        with open(os.path.join(BB, tex_name), "wb") as fp:
            fp.write(png)
        with open(os.path.join(MC, "textures", "block", tex_name), "wb") as fp:
            fp.write(png)

    # -------------------------------------------------- 8) metrics + gates
    m = S.metrics(atlas, used)
    print()
    print("=" * 92)
    # 🔸 沿革（2026-10-06）：这句原写「+ 3 pump tiles in the empty v=80 row」。
    #    现在泵的专用瓦片占 **v=80（机构）/ v=96（三支箭头）/ v=112（端口标识 + 流向牌）**
    #    三行，逐行点名已经说不准 ⇒ 改成按行列出，免得下一人以为只有一行。
    print("pipeline: C atlas (%dx%d); pump tiles live in rows v=80/96/112; %d tiles used"
          % (P.ATLAS, P.ATLAS, len(used)))
    print("isoRate %.4f (<=0.0664)   colors %d   darkRate %.3f   lumMed %.3f"
          % (m["iso"], m["unique"], m["dark"], m["lum_med"]))
    tc = S.tile_colour_counts(atlas, used)
    print("per-tile opaque colours: %s" % ", ".join("%s=%d" % (k, tc[k]) for k in used))
    bad_tiles = {k: v for k, v in tc.items() if v > 8}
    # 🔴 2026-10-06「候选 C」轮：把「谁画的」一并印出来 —— 本闸对**全部** used 瓦片
    #    取同一个 <=8 口径（与 工具/gen_separator.py 同款，不放宽）。但气泵的图集里
    #    有一大半是**共享瓦片**（v=0..79，真值源在 工具/gas_pipe_lib.py）：
    #    候选 C 的洗通道（seam/rowgrad 按比例缩放）洗完会把它们顶到 9~15 色
    #    （实测 STEEL 4->9 / CREAM 7->15 / GAUGE 6->13），**而本生成器无权改它们**
    #    （改了 check_family_untouched 必红）。所以这里把两组分开点名：
    #      * 本族的格（TILES_NEW，v>=80）—— 由 pump_lib.tidy_pump_tiles 收口，必须全 <=8；
    #      * 共享的格 —— 超了是**共享库**的事，如实印出来 + 指出真值源，别冒充本族的失败。
    bad_mine = {k: v for k, v in bad_tiles.items() if k in P.TILES_NEW}
    bad_shared = {k: v for k, v in bad_tiles.items() if k not in P.TILES_NEW}
    print("all used tiles <= 8 colours: %s" % ("OK" if not bad_tiles else "FAIL %s" % bad_tiles))
    print("   pump-owned tiles (v>=80, 真值源 工具/pump_lib.py)      : %s"
          % ("OK" if not bad_mine else "FAIL %s" % bad_mine))
    print("   shared tiles    (v< 80, 真值源 工具/gas_pipe_lib.py)  : %s"
          % ("OK" if not bad_shared
             else "FAIL %s  <-- 另一族的瓦片；改了 check_family_untouched 必红" % bad_shared))
    # 🔴 2026-10-06 本 agent 更正（逐字留沿革）：这一闸原本把**「本族点名的暗腔格」
    #    也算进「不许纯黑」⇒ 自从 2026-10-04「气体族暗腔统一为纯黑」把 gas_pipe_lib
    #    的 DARK 格整格涂成 #000000，它就**恒红**（256 px = 整整一格）⇒ 这个生成器
    #    **自那时起每次都以退出码 1 结束**（产物在退出之前已全部写完，所以没人发现）。
    #    口径更正：暗腔格是**点名的纯黑**（判据侧同样点名，见
    #    工具/check_dark_cavity.py 的 DARK_TILES["gas_pump"] = [(64,0),(0,32)]），
    #    本闸只该管「**别处**不许有纯黑描边」⇒ 豁免这些点名格。**判别力一点没少**
    #    （别处出现纯黑照样红）。纯黑本意是抽象管道内壁，不是描边 —— 见 memory
    #    的「气体族暗腔=纯黑」口径。
    #    （点名格按 **16 px 对齐的格号**比 —— pure_black_hits 给的是绝对像素坐标。）
    DARK_EXEMPT = {GPL.TILES["DARK"], (64, 0)}   # (0,32) C 管暗腔 / (64,0) 泵的管腔
    blk = [h for h in S.pure_black_hits(atlas, used)
           if (h[1] // 16 * 16, h[2] // 16 * 16) not in DARK_EXEMPT]
    print("pure-black outline pixels OUTSIDE the named dark tiles: %d  %s"
          % (len(blk), "OK" if not blk else "FAIL %s" % blk[:4]))
    det = P.build_atlas().tobytes() == atlas.tobytes()
    print("ordered dither deterministic (atlas rebuilt byte-identical): %s"
          % ("OK" if det else "FAIL"))

    # ---- wheel rotation contract, printed for the report
    print("-" * 92)
    for item, (els, gr) in items.items():
        sw, bad = P.clearance_violations(els)
        wels = P.elements_of(els, "wheel")
        print("%-7s wheel: axis x=%.1f z=%.1f |Y | band y=%.1f..%.1f | %d parts | "
              "swept R=%.3f | clearance violations=%s"
              % (item, P.WHEEL_AXIS[0], P.WHEEL_AXIS[1], P.WHEEL_Y0, P.WHEEL_Y1,
                 len(wels), sw, bad if bad else "NONE"))
    print("=" * 92)

    ok_banned = check_banned(atlas)
    ok_family = check_family_untouched()
    ok_neutral = check_port_marks_neutral(atlas)
    ok = (m["iso"] <= 0.0664 and not bad_tiles and not blk and det
          and ok_banned and ok_family and ok_neutral)
    if not ok:
        print("\n[FAIL] a gate is out of range.")
        sys.exit(1)
    print("[PASS] palette gates green.")
    write_index()
    with open(os.path.join(OUT, "_data.json"), "w", encoding="utf-8", newline="\n") as fp:
        json.dump(data, fp, ensure_ascii=False, indent=1)


def write_index():
    def img(fn, cap, w=340):
        p = os.path.join(OUT, fn)
        if not os.path.exists(p):
            return ""
        return ('<figure><img style="width:%dpx" src="data:image/png;base64,%s">'
                '<figcaption>%s</figcaption></figure>' % (w, b64(p), cap))

    parts = ["<!doctype html><html lang='zh'><head><meta charset='utf-8'>",
             "<title>%s</title><style>" % T["title"],
             "body{margin:0;background:#1b1917;color:#e9e4da;font:14px/1.6 'Segoe UI','Microsoft YaHei',sans-serif}",
             "header{padding:26px 30px 8px}h1{margin:0 0 6px;font-size:22px}",
             "h2{margin:30px 30px 8px;font-size:17px;color:#c4602a;border-left:3px solid #c4602a;padding-left:10px}",
             "p.note{margin:4px 30px 14px;color:#a49b8c;max-width:1200px}",
             ".grid{display:flex;flex-wrap:wrap;gap:12px;padding:0 30px 10px}",
             "figure{margin:0;background:#242220;border:1px solid #3a3631;border-radius:6px;padding:8px}",
             "figure img{display:block;image-rendering:pixelated;background:#151311;border-radius:3px}",
             "figcaption{margin-top:6px;font-size:12px;color:#a49b8c;max-width:600px}",
             "code{background:#2a2724;padding:1px 5px;border-radius:3px;color:#e0b48a}",
             ".fact{background:#242220;border:1px solid #3a3631;border-radius:6px;padding:10px 14px;margin:4px 30px 12px;max-width:1200px}",
             "</style></head><body>"]
    parts.append("<header><h1>%s</h1><p class='note'>%s</p>" % (T["title"], T["subtitle"]))
    parts.append("<p class='note'>%s</p>" % T["hard_rule"])
    parts.append("<p class='note'>%s</p></header>" % T["captions"]["part_note"])

    parts.append("<h2>口径与接口事实</h2><div class='fact'>")
    for k in ("c_pipe", "shaft", "wheel_axis", "valve_note"):
        parts.append("<p class='note' style='margin:2px 0'>%s</p>" % T["facts"][k])
    parts.append("</div>")

    wl = T["wheel"]
    parts.append("<h2>手轮 · 旋转契约</h2><p class='note'>%s</p>" % wl["intent"])
    parts.append("<div class='fact'><p class='note' style='margin:2px 0'>%s</p>"
                 "<p class='note' style='margin:2px 0'>%s</p>"
                 "<p class='note' style='margin:2px 0'>%s</p></div>"
                 % (wl["axis"], wl["clearance"], wl["parts"]))

    parts.append("<h2>%s</h2><div class='grid'>" % T["captions"]["compare"])
    parts.append(img("_pump_对比.png", T["captions"]["compare"], 980))
    parts.append("</div>")

    for k, item in (("C", "pump_c"), ("R", "pump_r")):
        info = T["pumps"][k]
        parts.append("<h2>%s &nbsp; %s</h2>" % (k, info["cn"]))
        parts.append("<p class='note'>%s</p>" % info["intent"])
        parts.append("<p class='note'>signature: <code>%s</code></p>" % info["signature"])
        parts.append("<div class='grid'>")
        parts.append(img("_item_%s.png" % item, "%s · 单件" % k, 440))
        parts.append(img("_pump_%s_dockC.png" % k.lower(), T["captions"]["dock"], 600))
        parts.append("</div>")
        parts.append("<div class='grid'>")
        parts.append(img("_pump_%s_wheel.png" % k.lower(), T["captions"]["wheel"] % k, 980))
        parts.append(img("_pump_%s_clearance.png" % k.lower(), T["captions"]["clearance"], 360))
        parts.append("</div>")

    parts.append("<h2>%s</h2><div class='grid'>" % T["captions"]["line"])
    parts.append(img("_pump_line.png", T["captions"]["line"], 980))
    parts.append("</div>")

    parts.append("<h2>%s</h2><div class='grid'>" % T["captions"]["stress"])
    parts.append(img("_pump_c_drive.png", "C · " + T["captions"]["stress"], 1100))
    parts.append(img("_pump_r_drive.png", "R · " + T["captions"]["stress"], 1100))
    parts.append("</div>")

    parts.append("<h2>%s</h2><p class='note'>%s</p><div class='grid'>"
                 % (T["captions"]["atlas"], T["captions"]["atlas_note"]))
    parts.append(img("_tiles.png", T["captions"]["atlas"], 780))
    parts.append("</div>")

    parts.append("<h2>files</h2><p class='note'><code>%s</code> · <code>%s</code></p></body></html>"
                 % (os.path.relpath(BB, ROOT).replace("\\", "/"),
                    os.path.relpath(OUT, ROOT).replace("\\", "/")))
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="\n") as fp:
        fp.write("\n".join(parts))


if __name__ == "__main__":
    main()

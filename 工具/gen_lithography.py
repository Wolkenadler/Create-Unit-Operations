# -*- coding: utf-8 -*-
"""gen_lithography.py -- Lithography machine structural-parts art round.

Entry point. Delivers ONLY art (no java, no gradle):

  预览/光刻机结构件/            per-part renders + assembled renders + sheets + index.html
         mc/src/main/resources/assets/unit_operations/
             models/block/<part>.json      (0..16 UV, checked by check_model_uv.py)
             textures/block/lithography_parts.png
  工具/bbmodel/lithography/<part>/<part>.bbmodel        (png base64 embedded)
  工具/bbmodel/lithography/_assembled/                  (the whole 5x3x4, world coords)
  src/main/resources/assets/unit_operations/textures/gui/manual_litho_*.png
        ^ 🔴 2026-10-06 新增：工法手册「光刻机」页那 5 张配图（RGBA，带 alpha 与描边）。
          它们是**出货物**，不再是「从预览目录手拷进来的 RGB 文件」——
          ManualLayout.IMAGE_FILES 逐个指向这里的文件名。
          沿革（旧句逐字留此，可核对）：「Entry point. Delivers ONLY art
          (no java, no src/, no gradle)」—— 2026-10-06 之前本脚本一个字都不写进
          `src/`，手册那 5 张是人工从 预览/ 拷进去的；本波把「拷」这一步**收进生成器**，
          ⇒ 手册配图从此是产物，不是手抄件（改参数 → 重跑 → 逐字节可复现）。

Run:  cd 工具 && python gen_lithography.py
"""

import os
import sys
import json
import base64
import copy

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import litho_lib as LL
import pool_lib as PL
import pool_render as PR
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.join(ROOT, "预览", "光刻机结构件")
BB = os.path.join(ROOT, "工具", "bbmodel", "lithography")
MC = os.path.join(OUT, "mc")

# ── 工法手册配图（出货物）的落盘目录 ─────────────────────────────────────────
# 🔴 ManualLayout.IMAGE_FILES 逐个指向这里的 manual_litho_*.png；
#    src ↔ jar 的逐字节一致由 工具/check_src_jar_sync.py 钉住。
GUI_DIR = os.path.join(ROOT, "src", "main", "resources", "assets",
                       "unit_operations", "textures", "gui")

# 手册里一张图的**实际显示框**是 110×110：ManualLayout 的视口是 (34,50,164,110)，
# fitRect 对**方图**取 min(164/640, 110/640) ⇒ 110×110（见 ManualLayout.fitRect）。
MANUAL_DISPLAY_PX = 110

# 描边色 / 不透明度：逐字沿用 工具/gen_manual_image_preview.py 的三态预览
# （用户就是看着那份 C 方案拍的板，颜色与 235 的不透明度**不要另起一套**）。
MANUAL_INK = (0x3A, 0x36, 0x31)
MANUAL_INK_A = 235

with open(os.path.join(HERE, "litho_texts.json"), encoding="utf-8") as fp:
    T = json.load(fp)

PX_W, PX_H, PX_Z = 5, 4, 3          # 5 wide (X) x 4 tall (Y) x 3 deep (Z)
CORNERS = ((0, 0), (4, 0), (0, 2), (4, 2))

# ══════════════════════════════════════════════════════════════════════════
#  分层单渲的取景参数 —— 🔴 **只此一份**（2026-10-06）
# ══════════════════════════════════════════════════════════════════════════
#
#  吃这份参数的**三处**（改这里，三处一起动；绝不会分叉）：
#    ① 分层_Y<cy>.png（RGB 预览）
#    ② manual_litho_y<cy>.png（src/ 手册配图，同一组参数再渲一次只是要 alpha）
#    ③ 预览/手册配图/分层裁切修复_新旧对照.png 的"改后"一栏
#  🔴 为什么必须收成一份：本波修的**正是**「两处口径分叉」型事故 ——
#    摆放基准（每层停在自己那层）与取景（照 y 0..16 写的）各说各话，谁也没错、
#    合起来就把模型顶边切掉了。再留一份平行参数，等于把同一个坑挖第二遍。
#
#  不变量（由两把尺子各钉一半，缺一不可）：
#    · 一层高 == fit 的 y 跨度 == 16 == placed() 里那一格高；
#    · center.y == (fit.y0 + fit.y1)/2 == 8 —— 基准对齐后一层正好被框住、四面留白。
#  尺子①几何/像素：生成器自己 check_crop()（出图当场量四个余量，越界即 SystemExit(1)）。
#  尺子②参数/形状：dev/UnitOperationsSelfTest.java **第 81 组**（纯 JVM，读不了 PNG）。
LAYER_VIEW = dict(W=520, az=210.0, el=30.0, center=(40.0, 8.0, 24.0),
                  fit=(0.0, 0.0, 0.0, 80.0, 16.0, 48.0), margin=0.88)
LAYER_CELL_H = 16.0     # 一格高：== placed() 里的 16 == fit 的 y 跨度（对齐的锚点）


def font(size=15):
    return PL.GP.get_font(size)


# ------------------------------------------------------------ assembly plan
def layout():
    """(cx, cy, cz, part) for the 5x3x4 machine. Corners are posts, the
    optical axis (2,1) is the four functional parts, everything else is
    wall; free cells stay air."""
    L = []
    for cx in range(PX_W):                                   # Y0 plinth
        for cz in range(PX_Z):
            if (cx, cz) == (2, 1):
                L.append((cx, 0, cz, "wafer_stage"))
            elif (cx, cz) == (2, 0):
                continue                                     # wafer load port
            else:
                L.append((cx, 0, cz, "plinth"))
    for cx in range(PX_W):                                   # Y1 optics
        for cz in range(PX_Z):
            if (cx, cz) in ((1, 1), (3, 1)):
                continue                                     # air
            if (cx, cz) == (2, 1):
                L.append((cx, 1, cz, "lens_barrel"))
            elif (cx, cz) == (2, 0):
                L.append((cx, 1, cz, "control_panel"))
            elif (cx, cz) in CORNERS:
                L.append((cx, 1, cz, "frame_post"))
            else:
                L.append((cx, 1, cz, "casing"))
    for cx in range(PX_W):                                   # Y2 reticle
        for cz in range(PX_Z):
            if (cx, cz) in ((1, 1), (3, 1)):
                continue
            if (cx, cz) == (2, 1):
                L.append((cx, 2, cz, "reticle_stage"))
            elif (cx, cz) in CORNERS:
                L.append((cx, 2, cz, "frame_post"))
            elif (cx, cz) in ((2, 0), (2, 2)):
                L.append((cx, 2, cz, "viewport"))
            elif (cx, cz) in ((0, 1), (4, 1)):
                L.append((cx, 2, cz, "vent_panel"))
            elif (cx, cz) == (1, 2):
                L.append((cx, 2, cz, "fe_port"))
            else:
                L.append((cx, 2, cz, "casing"))
    for cx in range(PX_W):                                   # Y3 source
        for cz in range(PX_Z):
            if (cx, cz) in ((1, 1), (3, 1)):
                continue
            if (cx, cz) == (2, 1):
                L.append((cx, 3, cz, "source_chamber"))
            elif (cx, cz) in CORNERS:
                L.append((cx, 3, cz, "frame_post"))
            elif (cx, cz) in ((1, 0), (3, 0), (1, 2), (3, 2)):
                L.append((cx, 3, cz, "frame_beam"))
            elif (cx, cz) == (2, 0):
                L.append((cx, 3, cz, "viewport"))
            elif (cx, cz) in ((0, 1), (4, 1)):
                L.append((cx, 3, cz, "vent_panel"))
            else:
                L.append((cx, 3, cz, "casing"))
    return L


def placed(layers=None, explode=0.0, base=False):
    """Assemble a world-space element list. `layers` = set of cy to include.
    Each part is face-culled on its own first (that is what ships as a block
    model); we deliberately do NOT cull across parts -- MC does that itself
    and cross-part coplanar faces are internal, hence invisible anyway.

    <h3>base 开关（2026-10-06 新增，**默认关**）</h3>
    · {@code base=False}（默认）→ 每层停在自己那一层：{@code dy = 16*cy + explode*cy}。
      这是**整台 / 爆炸图**要的世界坐标（部件真的层层叠上去），默认路径必须逐字节不变。
    · {@code base=True} → {@code dy = 0}：**不管 cy 是几，整层都放到 y=0**，
      即「所有层共用同一基准高度」。这是**分层单渲**要的取景 —— 那句话本来就是
      分层视图的原注释写的（「each shown at y=0 for a flat read」），
      只是 2026-10-06 之前代码没照做，见下面分层循环处的沿革。
    """
    out = []
    for (cx, cy, cz, key) in layout():
        if layers is not None and cy not in layers:
            continue
        els = LL.build_part(key)
        PL.resolve_faces(els)
        dy = 0.0 if base else (16 * cy + explode * cy)
        for e in els:
            d = copy.deepcopy(e)
            d["frm"] = (e["frm"][0] + 16 * cx, e["frm"][1] + dy, e["frm"][2] + 16 * cz)
            d["to"] = (e["to"][0] + 16 * cx, e["to"][1] + dy, e["to"][2] + 16 * cz)
            out.append(d)
    return out


# ------------------------------------------------------------------ helpers
def save(im, name):
    p = os.path.join(OUT, name)
    im.save(p)
    return p


# ══════════════════════════════════════════════════════════════════════════
#  取景自证：内容不许被画布裁掉（2026-10-06 新增）
# ══════════════════════════════════════════════════════════════════════════
#
#  🔴 为什么把这条判据放进**生成器**（而不是另写一个 工具/check_*.py）：
#     生成器是唯一真相源 —— 「改参数 → 重跑 → 落盘」这条链上，
#     「出图的人自己就得证明没把模型切掉」是最不容易过期的地方。
#     取景参数一旦回退（最典型的就是分层循环那处 base=True 被删掉 ⇒ 分层_Y2/Y3
#     的顶边又被裁），这里**当场**量出来并让生成器以非零退出码收场，
#     而不是等下一轮有人肉眼在图上看出来（2026-10-06 第一轮就是这么漏过去的）。
#     🔸 不新增 check_*.py：本工程那 36 条判据是既有账本，本次不增不减。
#
#  🔴 判据（严格）：不透明内容包围盒到画布四边的**最小**余量 > 0。
#     0 就是「贴边」即「已被裁」（第一轮实测：分层_Y2/Y3 顶边余量恰为 0）。
#     这里只收「0 或负」这一种红，**不设「余量太小」的红线** ——
#     多少算"太贴"是审美问题，不是几何问题；审美由人看 _分层对比.png 定。

CROP_BG = (24, 22, 20)   # == pool_render.render 的 bg 默认值（不另写一套字面量）
CROP_MIN_MARGIN = 1      # 内容与画布四边的最小允许余量（px）；0 = 贴边 = 红

CROP_FAILURES = []       # 逐张记录越界者，main() 末尾据此定退出码


def crop_margins(im):
    """内容包围盒到画布四边的最小余量 (左, 上, 右, 下)。

    RGBA（手册配图那条路）看 alpha>0；RGB（预览那条路）看与底色 CROP_BG 的差异 ——
    两条路都用同一个"内容"定义：**画过的像素**。返回 None 表示整张图空（无内容）。
    """
    a = np.asarray(im)
    if a.shape[2] == 4:
        m = a[:, :, 3] > 0
    else:
        m = ((a[:, :, 0] != CROP_BG[0]) | (a[:, :, 1] != CROP_BG[1])
             | (a[:, :, 2] != CROP_BG[2]))
    ys, xs = np.nonzero(m)
    if len(xs) == 0:
        return None
    h, w = m.shape
    return (int(xs.min()), int(ys.min()),
            int(w - 1 - xs.max()), int(h - 1 - ys.max()))


def check_crop(im, name):
    """量一张**已渲好**的图并把四个余量打进日志；越界（min <= 0）则记账为失败。"""
    mg = crop_margins(im)
    if mg is None:
        CROP_FAILURES.append("%s：整张图没有内容（全底色/全透明）" % name)
        print("  crop %-24s 🔴 空图" % name)
        return mg
    tag = "OK " if min(mg) >= CROP_MIN_MARGIN else "🔴 裁切"
    print("  crop %-24s L=%-4d T=%-4d R=%-4d B=%-4d min=%-4d %s"
          % (name, mg[0], mg[1], mg[2], mg[3], min(mg), tag))
    if min(mg) < CROP_MIN_MARGIN:
        CROP_FAILURES.append("%s：最小余量 %d px（L=%d T=%d R=%d B=%d）—— 内容被画布裁掉"
                             % (name, min(mg), mg[0], mg[1], mg[2], mg[3]))
    return mg


# ══════════════════════════════════════════════════════════════════════════
#  工法手册配图（2026-10-06 新增）—— alpha 去背 + 描边，直接写进 src/
# ══════════════════════════════════════════════════════════════════════════
#
#  🔴 为什么会长出这一段：手册「光刻机」页那 5 张配图原来是**深色底不透明**的
#     （源图 520²/640² 的 RGB，底色就是渲染器的 bg=(24,22,20)），贴到手册的米色
#     纸页（#F2EEE3）上就是一块突兀的黑方块。用户看完三态预览后拍板：
#     **C 方案（去背 + 描边）** + **从源头出 alpha**。
#
#  「从源头出 alpha」的落点就是这里：渲染器 pool_render.render 本来就有 z-buffer
#  （画过的像素才更新），所以它**能给出逐像素精确的轮廓** —— 本脚本只要把
#  渲染时那句 alpha=True 打开，拿到的就是真轮廓，不需要「抠底色」那种近似
#  （抠色会把机器内部靠近底色的深色件误伤成洞，见 gen_manual_image_preview.py）。

# 本波出了哪几张手册配图（进 _data.json，供人核对「哪张预览图变的」）。
MANUAL_MANIFEST = []


def manual_stroke_px(src_w):
    """源图像素里 ≈ **显示 1px** 的描边宽度。

    折算：显示框 110px（{@link MANUAL_DISPLAY_PX}）要铺满整个源图 ⇒
    1 个显示像素 = src_w/110 个源像素：
        520 → 4.727 → round → **5**（缩回显示是 5×110/520 = 1.06 px）
        640 → 5.818 → round → **6**（缩回显示是 6×110/640 = 1.03 px）
    ⇒ 「约 1 显示像素宽」成立（上面两个数就是复核，不是照抄公式）。
    下限 2px 只为挡住「小图折算成 0/1px」那种等于没画的描边。
    """
    return max(2, int(round(src_w / float(MANUAL_DISPLAY_PX))))


def apply_manual_stroke(im, src_w):
    """沿 alpha 外缘给一张 RGBA 渲染图画一圈描边（工法手册 C 方案）。返回 RGBA。

    · 环 = {@code dilate(不透明区, w) − 不透明区} ⇒ **整个环落在轮廓之外**，
      环上像素一律置 (MANUAL_INK, MANUAL_INK_A) —— 用户口径「描边像素必须不透明」：
      描边就是用来把浅色件从米色纸面上「勾」出来的，半透明的描边勾不住。
    · 🔴 **不越界**：只做外扩，但**画布最外 w 像素带一律不画环**。
      理由（2026-10-06 第二轮更新数字，逻辑一字未动）：实测各图不透明内容离画布
      四边的最小余量 —— 改前 front 19px、分层_Y0 26px、Y1 8px、**Y2/Y3 = 0px（顶边
      被裁）**；改后 front 19px、四张分层均为 26px（RGBA 版）。外扩 w≤6px 够不到边
      ⇒ 环若出现在最外那条带里，只可能是**模型本身被画布裁掉了**。
      在裁切线上补一道墨条等于假造一条"边"，所以那一带直接不画。
      🔴 **本条保护即使现在不裁切了也照样留着**：它是「万一将来又裁」的保险丝，
      与当前是否裁切无关（用户明示）；删掉它，下次取景回退时会在裁切线上假造墨条，
      而且**看不出来**（那正是它当初存在的理由）。
      沿革（逐字留，2026-10-06 第一轮原文，可核对）：「理由有实测背书：本脚本这 5 张
      图的模型轮廓离画布四边至少 23px（front）到 30px（分层），外扩 w≤6px 根本够不到
      边 ⇒ 环若出现在最外那条带里，只可能是**模型本身被画布裁掉了**（分层_Y2/Y3 的
      顶边就是这种，属既有取景问题，见交付报告）。」
    """
    a = np.asarray(im.convert("RGBA"))
    hh, ww = a.shape[0], a.shape[1]
    w = manual_stroke_px(src_w)
    op = np.where(a[:, :, 3] > 127, 255, 0).astype(np.uint8)
    dil = np.asarray(Image.fromarray(op, "L").filter(ImageFilter.MaxFilter(2 * w + 1)))
    ring = (dil > 127) & (op <= 127)
    ring[:w, :] = False
    ring[hh - w:, :] = False
    ring[:, :w] = False
    ring[:, ww - w:] = False
    out = a.copy()
    out[ring] = (MANUAL_INK[0], MANUAL_INK[1], MANUAL_INK[2], MANUAL_INK_A)
    return Image.fromarray(out, "RGBA")


def save_manual(im_rgba, src_w, fname, src_view):
    """把一张 alpha 渲染图加描边后写进 src 的手册配图目录（出货物）。

    🔴 这是本脚本唯一写进 `src/` 的地方，且**只写这 5 个文件名**
    （ManualLayout.IMAGE_FILES 的那 5 个），别的 src 文件一个都不碰。
    """
    out = apply_manual_stroke(im_rgba, src_w)
    # 🔴 描边之前/之后都是同一套"画过的像素"（描边只落在轮廓之外且离边 ≥ 19px），
    #    所以这里量的是**含描边**的最终产物 —— 真正要"完整落在画布内"的就是它。
    check_crop(out, fname)
    p = os.path.join(GUI_DIR, fname)
    out.save(p)
    aa = np.asarray(out)[:, :, 3]
    ys, xs = np.nonzero(aa > 0)
    bbox = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
    MANUAL_MANIFEST.append(dict(file=fname, src_view=src_view, size=list(out.size),
                                mode=out.mode, stroke_src_px=manual_stroke_px(src_w),
                                display_px=MANUAL_DISPLAY_PX, alpha_bbox=bbox))
    print("manual -> %-24s %s %s  stroke=%dpx(源, ≈%.2fpx显示)  不透明bbox=%s"
          % (fname, out.size, out.mode, manual_stroke_px(src_w),
             manual_stroke_px(src_w) * MANUAL_DISPLAY_PX / float(src_w), bbox))
    return p


def layer_crop_compare(tex):
    """4 张分层图「改前 / 改后」并排的人眼复核图 → 预览/手册配图/分层裁切修复_新旧对照.png。

    🔴 为什么这张图是**生成器的产物**、而不是一次性的手工拼图：
      · 只有当场再渲一遍「改前」那条路（{@code placed(..., base=False)}，
        即 2026-10-06 之前分层循环的取法），这张图才**可重放、可幂等** ——
        拿磁盘上的旧 PNG 贴是贴不成的：改完就被覆盖了。
      · 两边同出一源、**同一组取景参数**（W/az/el/center/fit/margin 一字不差），
        唯一的差别就是**摆放基准**这一项 ⇒ 图上看到的位移**只**能归因于它。
      · 旧侧凡"内容碰到画布上缘"（余量 0）的画一条红线上边，一眼看出被切在哪。
    """
    CMP = os.path.join(ROOT, "预览", "手册配图")
    os.makedirs(CMP, exist_ok=True)
    UP, PAD, LBL, ROWH = 300, 14, 170, 38
    W = 20 + LBL + PAD + UP + PAD + UP + 20
    TOP = 122                                    # 第一排面板的 y
    H = TOP + PX_H * (UP + ROWH) + 20
    sheet = Image.new("RGBA", (W, H), (0x1B, 0x19, 0x17, 255))
    d = ImageDraw.Draw(sheet)
    ft, fh, fs = font(22), font(15), font(14)
    RED, DIM, WARM, INK = ((0xE0, 0x3A, 0x2A, 255), (0x8C, 0x84, 0x76, 255),
                           (0xC4, 0x60, 0x2A, 255), (0xE9, 0xE4, 0xDA, 255))
    d.text((20, 16), T["crop_compare"]["title"], fill=INK, font=ft)
    for i, ln in enumerate(wrap(T["crop_compare"]["note"], 52)[:3]):
        d.text((20, 44 + i * 17), ln, fill=(0xA4, 0x9B, 0x8C, 255), font=fs)
    for c, cap in enumerate((T["crop_compare"]["old"], T["crop_compare"]["new"])):
        d.text((20 + LBL + PAD + c * (UP + PAD), TOP - 26), cap, fill=WARM, font=fh)
    for cy in range(PX_H):
        y = TOP + cy * (UP + ROWH)
        for i, ln in enumerate(wrap(T["layers"][str(cy)], 9)[:3]):
            d.text((20, y + UP // 2 - 26 + i * 19), ln, fill=INK, font=fh)
        for c, (base, tag) in enumerate(((False, "old"), (True, "new"))):
            lels = placed(layers={cy}, base=base)
            # 取景也取自 LAYER_VIEW —— "改后"这一栏必须与 分层_Y<cy>.png 是一组参数，
            # 否则这张对照图会拿旧取景冒充"改后"（那正是两本账最坏的样子）。
            src = PR.render(tex, PR.model_tris(lels), **LAYER_VIEW)
            x = 20 + LBL + PAD + c * (UP + PAD)
            sheet.alpha_composite(src.convert("RGBA").resize((UP, UP), Image.LANCZOS), (x, y))
            mg = crop_margins(src)
            cut = mg is not None and min(mg) < CROP_MIN_MARGIN
            # 红线只画在"真被切"的那一侧（余量 0）；没切就不画假线。
            if cut:
                d.rectangle([x, y, x + UP - 1, y + 2], fill=RED)
            d.text((x, y + UP + 8),
                   "%s  L=%d T=%d R=%d B=%d" % (tag, mg[0], mg[1], mg[2], mg[3]),
                   fill=RED if cut else DIM, font=fs)
            if cut:
                # 裁切警示另起一行：与四个数字同一行会撞到右边那栏的说明（宽度不够）。
                d.text((x, y + UP + 22), T["crop_compare"]["cut"], fill=RED, font=fs)
    p = os.path.join(CMP, "分层裁切修复_新旧对照.png")
    sheet.save(p)
    print("human-check -> %s" % os.path.relpath(p, ROOT))
    return p


def wrap(s, n):
    import re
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


def b64(path):
    with open(path, "rb") as fp:
        return base64.b64encode(fp.read()).decode("ascii")


def main():
    # --tex-only：只重建 64x64 图集并同步到 src 贴图；不写模型 / bbmodel /
    # 渲染 / 手册配图。贴图清洗波次用。
    tex_only = "--tex-only" in sys.argv
    for p in (OUT, BB, MC, GUI_DIR,
              os.path.join(MC, "src", "main", "resources", "assets",
                           "unit_operations", "models", "block"),
              os.path.join(MC, "src", "main", "resources", "assets",
                           "unit_operations", "textures", "block")):
        os.makedirs(p, exist_ok=True)

    atlas = LL.build_atlas()
    png = PL.png_bytes(atlas)
    tex = [PR.to_tex(atlas)]

    # ---- family texture (shared by every part model)
    tex_path = os.path.join(MC, "src", "main", "resources", "assets",
                            "unit_operations", "textures", "block",
                            LL.ATLAS_FILE + ".png")
    with open(tex_path, "wb") as fp:
        fp.write(png)
    atlas.resize((LL.ATLAS * 8, LL.ATLAS * 8), Image.NEAREST).save(
        save(atlas, "_图集_%s.png" % LL.ATLAS_FILE))

    if tex_only:
        src_tex = os.path.join(ROOT, "src", "main", "resources", "assets",
                               "unit_operations", "textures", "block",
                               LL.ATLAS_FILE + ".png")
        with open(src_tex, "wb") as fp:
            fp.write(png)
        print("src texture -> %s" % os.path.relpath(src_tex, ROOT).replace("\\", "/"))
        print("OK（--tex-only）：只重写 %s.png" % LL.ATLAS_FILE)
        return

    tm = LL.tile_metrics(atlas)
    for k in LL.TILE_ORDER:
        m = tm[k]
        print("tile %-7s colors=%2d iso=%.4f" % (k, m["unique"], m["iso"]))

    data = {"generator": "工具/gen_lithography.py",
            "atlas": "%s.png" % LL.ATLAS_FILE,
            "layout": [[cx, cy, cz, key] for (cx, cy, cz, key) in layout()],
            "parts": [], "tile_metrics": tm}

    rows = []
    f = font(13)
    fs = font(15)

    # ---- per part : model + bbmodel + 2 renders
    for key in LL.PART_ORDER:
        info = T["pieces"][key]
        els = LL.build_part(key)
        PL.resolve_faces(els)
        groups = LL.groups_of(key, els)

        # MC block model + (drop-in) copy of the shared texture
        model = PL.build_mc_model(els, groups, LL.ATLAS_REF)
        mp = os.path.join(MC, "src", "main", "resources", "assets",
                          "unit_operations", "models", "block", key + ".json")
        with open(mp, "w", encoding="utf-8", newline="\n") as fp:
            json.dump(model, fp, ensure_ascii=False, indent=2)

        # bbmodel (embedded png)
        bb = PL.build_bbmodel(els, groups, LL.ATLAS_FILE + ".png", png)
        bdir = os.path.join(BB, key)
        os.makedirs(bdir, exist_ok=True)
        with open(os.path.join(bdir, key + ".bbmodel"), "w", encoding="utf-8", newline="\n") as fp:
            json.dump(bb, fp, ensure_ascii=False, indent=1)
        with open(os.path.join(bdir, LL.ATLAS_FILE + ".png"), "wb") as fp:
            fp.write(png)

        # renders
        for vn, az, el in (("iso32", 210.0, 32.0), ("top58", 210.0, 58.0)):
            im = PR.render(tex, PR.model_tris(els), W=360, az=az, el=el,
                           center=(8.0, 8.0, 8.0), fit=(0.0, 0.0, 0.0, 16.0, 16.0, 16.0),
                           margin=0.86)
            save(im, "%s_%s.png" % (key, vn))

        faces = sum(len(e["visible"]) for e in els)
        rows.append(dict(key=key, cn=info["cn"], layer=info["layer"],
                         intent=info["intent"], elements=len(els), faces=faces,
                         used=LL.used_tiles(els)))
        data["parts"].append(rows[-1])
        print("%-14s %-12s els=%2d faces=%2d tiles=%s"
              % (key, info["cn"], len(els), faces, ",".join(rows[-1]["used"])))

    # ---- assembled renders
    # 🔴 第 8 项 = 「这张视图要不要同时出手册配图（文件名）；None = 不出」。
    #    参数只此一份：手册配图与预览大图**共用同一个渲染调用点**，
    #    绝不再写第二组 az/el/center/fit（两本账必然分叉）。
    FIT_A = (0.0, 0.0, 0.0, 80.0, 64.0, 48.0)
    els = placed()
    tris = PR.model_tris(els)
    views = (
        ("assembled", 210.0, 28.0, (40.0, 32.0, 24.0), FIT_A, 0.90, 640, None),
        ("front",     270.0,  8.0, (40.0, 32.0, 24.0), FIT_A, 0.92, 640,
         "manual_litho_front.png"),
        ("top",       210.0, 58.0, (40.0, 32.0, 24.0), FIT_A, 0.90, 560, None),
    )
    for vn, az, el, ctr, fit, mg, w, manual in views:
        kw = dict(W=w, az=az, el=el, center=ctr, fit=fit, margin=mg)
        save(PR.render(tex, tris, **kw), "整台_%s.png" % vn)
        if manual:
            # 同一组参数再渲一次，只是这次要 alpha（RGB 那次不动 ⇒ 预览大图逐字节不变）。
            save_manual(PR.render(tex, tris, alpha=True, **kw), w, manual, "整台_%s.png" % vn)

    # exploded layers
    eels = placed(explode=12.0)
    etris = PR.model_tris(eels)
    im = PR.render(tex, etris, W=640, az=210.0, el=26.0, center=(40.0, 50.0, 24.0),
                   fit=(0.0, 0.0, 0.0, 80.0, 100.0, 48.0), margin=0.92)
    save(im, "整台_exploded.png")

    # one render per layer (同时出手册配图 manual_litho_y<cy>.png)
    #
    # 🔴 更正（2026-10-06 第二轮，用户拍板修法 (a)，逐字留沿革）：
    #    原注释写的是「one render per layer (each shown at y=0 for a flat read)」。
    #    2026-10-06 第一轮已发现**那句与代码不符**并逐字留了沿革：
    #      「placed(layers={cy}) 的 dy = 16*cy + explode*cy，即每层仍停在**自己那一层
    #        的高度**上，并没有挪到 y=0；而 center/fit 是照「内容在 y≈0..16」写的
    #        （center y=8、fit y 0..16）⇒ cy 越大、内容越往上跑，分层_Y2/Y3 的顶边
    #        已被画布裁掉。本波**只改注释不改取景**。」
    #    及由此写进 apply_manual_stroke 的那句：「本脚本这 5 张图的模型轮廓离画布
    #    四边至少 23px（front）到 30px（分层）…（分层_Y2/Y3 的顶边就是这种，属既有
    #    取景问题）」。
    #    ⇒ 2026-10-06 第二轮**用户拍板选 (a)：按原注释的意图把每层挪到 y=0 渲染**。
    #    落点就是 placed(..., base=True)：dy=0 ⇒ 四层都停在 y 0..16，
    #    与 center=(40,8,24) / fit y 0..16 **对齐**，内容完整落在画布内（实测四边余量
    #    见交付报告：改前 Y2/Y3 顶边余量 = 0px，改后 = 88/89px）。
    #    取景参数**一个都没动**（W/az/el/center/fit/margin 与第一轮逐字相同）——
    #    对齐的是「摆放基准」，不是「把镜头拉远糊过去」。
    for cy in range(PX_H):
        lels = placed(layers={cy}, base=True)
        ltris = PR.model_tris(lels)
        # 🔴 参数只此一份：取景取自模块级 LAYER_VIEW（预览大图 / 手册配图 /
        #    人眼复核图三处共用）—— 这里**一个数字都不写**，免得长出第二本账。
        im_rgb = PR.render(tex, ltris, **LAYER_VIEW)
        check_crop(im_rgb, "分层_Y%d.png" % cy)
        save(im_rgb, "分层_Y%d.png" % cy)
        save_manual(PR.render(tex, ltris, alpha=True, **LAYER_VIEW), 520,
                    "manual_litho_y%d.png" % cy, "分层_Y%d.png" % cy)

    # 人眼复核图：分层「改前 / 改后」并排（落 预览/手册配图/，新文件名，不覆盖既有产物）
    layer_crop_compare(tex)

    # assembled bbmodel (world coords, exceeds 16^3 -- that is real, do not scale)
    abb = PL.build_bbmodel(eels, [("assembled_5x3x4", 0, eels)],
                           LL.ATLAS_FILE + ".png", png)
    abdir = os.path.join(BB, "_assembled")
    os.makedirs(abdir, exist_ok=True)
    with open(os.path.join(abdir, "lithography_assembled.bbmodel"), "w",
              encoding="utf-8", newline="\n") as fp:
        json.dump(abb, fp, ensure_ascii=False, indent=1)
    with open(os.path.join(abdir, LL.ATLAS_FILE + ".png"), "wb") as fp:
        fp.write(png)

    # ---- sheet A : per-part catalogue
    UP, PAD, TEXTH, COLS = 300, 14, 96, 4
    ROWS = (len(rows) + COLS - 1) // COLS
    sheetA = Image.new("RGBA", (COLS * UP + (COLS + 1) * PAD,
                                ROWS * (UP + TEXTH) + (ROWS + 1) * PAD),
                       (0x1A, 0x18, 0x16, 255))
    d = ImageDraw.Draw(sheetA)
    for i, r in enumerate(rows):
        c, rr = i % COLS, i // COLS
        x = PAD + c * (UP + PAD)
        y = PAD + rr * (UP + TEXTH + PAD)
        src = Image.open(os.path.join(OUT, "%s_iso32.png" % r["key"])).convert("RGBA")
        sheetA.alpha_composite(src.resize((UP, UP), Image.LANCZOS), (x, y))
        d.text((x + 2, y + UP + 5), "%s  %s" % (r["key"], r["cn"]),
               fill=(240, 234, 224, 255), font=fs)
        d.text((x + 2, y + UP + 26), r["layer"], fill=(196, 96, 42, 255), font=f)
        for j, line in enumerate(wrap(r["intent"], 20)[:4]):
            d.text((x + 2, y + UP + 44 + j * 14), line,
                   fill=(150, 143, 132, 255), font=f)
    sheetA.save(save(sheetA, "_单件图鉴.png"))

    # ---- sheet B : the machine
    bigs = ["整台_assembled.png", "整台_front.png", "整台_top.png", "整台_exploded.png"]
    caps = [T["captions"]["assembled"], T["captions"]["front"],
            T["captions"]["top"], T["captions"]["exploded"]]
    UW, PAD2 = 460, 16
    sheetB = Image.new("RGBA", (2 * UW + 3 * PAD2, 2 * (UW + 40) + 3 * PAD2),
                       (0x1A, 0x18, 0x16, 255))
    d = ImageDraw.Draw(sheetB)
    for i, (fn, cap) in enumerate(zip(bigs, caps)):
        c, rr = i % 2, i // 2
        x = PAD2 + c * (UW + PAD2)
        y = PAD2 + rr * (UW + 40 + PAD2)
        src = Image.open(os.path.join(OUT, fn)).convert("RGBA")
        sheetB.alpha_composite(src.resize((UW, UW), Image.LANCZOS), (x, y))
        d.text((x + 2, y + UW + 8), cap, fill=(230, 220, 205, 255), font=fs)
    sheetB.save(save(sheetB, "_整台总览.png"))

    # ---- sheet C : layer strips
    LW = 420
    sheetC = Image.new("RGBA", (2 * LW + 3 * PAD2, 2 * (LW + 40) + 3 * PAD2),
                       (0x1A, 0x18, 0x16, 255))
    d = ImageDraw.Draw(sheetC)
    for cy in range(PX_H):
        c, rr = cy % 2, cy // 2
        x = PAD2 + c * (LW + PAD2)
        y = PAD2 + rr * (LW + 40 + PAD2)
        src = Image.open(os.path.join(OUT, "分层_Y%d.png" % cy)).convert("RGBA")
        sheetC.alpha_composite(src.resize((LW, LW), Image.LANCZOS), (x, y))
        d.text((x + 2, y + LW + 8), T["layers"][str(cy)],
               fill=(230, 220, 205, 255), font=fs)
    sheetC.save(save(sheetC, "_分层对比.png"))

    # ---- index.html
    def img(fn, cap, w=300):
        p = os.path.join(OUT, fn)
        if not os.path.exists(p):
            return ""
        return ('<figure><img style="width:%dpx" src="data:image/png;base64,%s">'
                '<figcaption>%s</figcaption></figure>' % (w, b64(p), cap))

    parts = ["<!doctype html><html lang='zh'><head><meta charset='utf-8'>",
             "<title>%s</title><style>" % T["title"],
             "body{margin:0;background:#1b1917;color:#e9e4da;"
             "font:14px/1.6 'Segoe UI','Microsoft YaHei',sans-serif}",
             "header{padding:26px 30px 8px}h1{margin:0 0 6px;font-size:22px}",
             "h2{margin:30px 30px 8px;font-size:17px;color:#c4602a;"
             "border-left:3px solid #c4602a;padding-left:10px}",
             "p.note{margin:4px 30px 14px;color:#a49b8c;max-width:1100px}",
             ".grid{display:flex;flex-wrap:wrap;gap:12px;padding:0 30px 10px}",
             "figure{margin:0;background:#242220;border:1px solid #3a3631;"
             "border-radius:6px;padding:8px}",
             "figure img{display:block;image-rendering:pixelated;"
             "background:#151311;border-radius:3px}",
             "figcaption{margin-top:6px;font-size:12px;color:#a49b8c;max-width:320px}",
             "code{background:#2a2724;padding:1px 5px;border-radius:3px;color:#e0b48a}",
             "</style></head><body>"]
    parts.append("<header><h1>%s</h1><p class='note'>%s</p>"
                 % (T["title"], T["subtitle"]))
    parts.append("<p class='note'>%s</p>" % T["hard_rule"])
    parts.append("<p class='note'>%s</p>" % T["pieces_note"])
    parts.append("<p class='note'>%s</p></header>" % T["layout_note"])

    parts.append("<h2>整台（这一套搭出来长什么样）</h2>")
    parts.append("<div class='grid'>")
    parts.append(img("整台_assembled.png", T["captions"]["assembled"], 460))
    parts.append(img("整台_front.png", T["captions"]["front"], 460))
    parts.append(img("整台_top.png", T["captions"]["top"], 460))
    parts.append(img("整台_exploded.png", T["captions"]["exploded"], 460))
    parts.append("</div>")

    parts.append("<h2>分层单渲</h2><div class='grid'>")
    for cy in range(PX_H):
        parts.append(img("分层_Y%d.png" % cy, T["layers"][str(cy)], 340))
    parts.append("</div>")

    for r in rows:
        parts.append("<h2>%s &nbsp; %s</h2>" % (r["key"], r["cn"]))
        parts.append("<p class='note'><b>%s</b> · %s</p>" % (r["layer"], r["intent"]))
        parts.append("<div class='grid'>")
        parts.append(img("%s_iso32.png" % r["key"], T["view_labels"]["iso32"], 300))
        parts.append(img("%s_top58.png" % r["key"], T["view_labels"]["top58"], 300))
        parts.append("</div>")

    parts.append("<h2>%s</h2>" % T["captions"]["atlas"])
    parts.append("<p class='note'>%s</p><div class='grid'>" % T["captions"]["atlas_note"])
    parts.append(img("_图集_%s.png" % LL.ATLAS_FILE, "64x64 atlas", 420))
    parts.append("</div>")
    parts.append("<h2>files</h2><p class='note'><code>%s</code> · <code>%s</code>"
                 "</p></body></html>" % (os.path.relpath(BB, ROOT), os.path.relpath(OUT, ROOT)))
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="\n") as fp:
        fp.write("\n".join(parts))

    occupied = len(layout())
    # 手册配图清单（哪张预览图 → 哪个 src 文件、多大、描边几像素、不透明区到哪）
    data["manual_images"] = MANUAL_MANIFEST
    data["stats"] = {"cells": PX_W * PX_H * PX_Z, "occupied": occupied,
                     "air": PX_W * PX_H * PX_Z - occupied,
                     "parts": len(rows),
                     "assembled_elements": len(els),
                     "assembled_faces": sum(len(e["visible"]) for e in els),
                     "assembled_tris": len(tris)}
    with open(os.path.join(OUT, "_data.json"), "w", encoding="utf-8", newline="\n") as fp:
        json.dump(data, fp, ensure_ascii=False, indent=1)

    print()
    print("=" * 92)
    print("cells=%d occupied=%d air=%d parts=%d"
          % (PX_W * PX_H * PX_Z, occupied, PX_W * PX_H * PX_Z - occupied, len(rows)))
    print("assembled: elements=%d faces=%d tris=%d"
          % (len(els), data["stats"]["assembled_faces"], len(tris)))
    print("out -> %s" % OUT)
    print("bb  -> %s" % BB)

    # ---- 取景自证结论（2026-10-06 新增）：越界就非零退出，不许"生成了但被裁"）
    print()
    if CROP_FAILURES:
        print("🔴 取景自证未过：有 %d 张图的内容碰到了画布边缘（= 被裁）" % len(CROP_FAILURES))
        for f in CROP_FAILURES:
            print("   - %s" % f)
        raise SystemExit(1)
    print("✅ 取景自证通过：被检查的每张图，不透明内容到画布四边的最小余量都 > 0（无一裁切）")
    return rows


if __name__ == "__main__":
    main()

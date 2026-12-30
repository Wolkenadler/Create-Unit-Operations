# -*- coding: utf-8 -*-
"""
工具/gen_manual_book.py -- 重出「工法手册」三张运行期底图 + 标注预览。

SCOPE (2026-10-03, third manual round):
    * 面板由 152x186 放大到 **192x192**（= 原版书写界面尺寸）。
      依据：BookViewScreen IMAGE_WIDTH/IMAGE_HEIGHT = 192 且
      blit(BOOK_LOCATION, (width-192)/2, 2, 0, 0, 192, 192)。
    * 写三张运行期贴图：manual_home.png / manual_page.png / manual_machines.png
    * 出**新的**标注预览到 预览/工法手册/（不覆盖任何旧图）

WHY IT EXISTS (the real bug it fixes):
    机器从 5 台加到 6 台时只改了 Java、没重跑生成脚本 ⇒ 底图上的背景框与
    代码里的行矩形错位（用户实机报：「背景按钮没对齐」，
    问题图片/2026-10-03_23.51.40.png）。这是本脚本存在的理由 ——
    **底图与 ManualLayout 是同一份布局的两半**，改一半必须重跑另一半。
    自测第 42 组直接读产物 PNG 逐行比对（不靠自觉）。

NO CHINESE LITERALS IN THIS FILE (Windows GBK source decoding trap) --
文本一律从 lang / manual_home_texts.json 读。
"""

import os
import io
import json
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_manual_home as gh          # noqa: E402

ROOT = gh.ROOT
OUT = os.path.join(ROOT, "预览", "工法手册")
# 🔴 2026-10-05 新增：本轮「一页 4 个模块 + 滚动」+「混合气页」的证据图落到
#    **预览/手册/**（用户/主 agent 指定的目录）。刻意**不**改 OUT（旧图一张都不动），
#    新主题新目录 —— 见记忆 preview-images-location「不要平铺」。
OUT2 = os.path.join(ROOT, "预览", "手册")
LANG = os.path.join(ROOT, "src", "main", "resources", "assets",
                    "unit_operations", "lang", "zh_cn.json")

# 🔴 这几个数字必须等于 client/ManualLayout.java 的同名常量。
#    真正的裁决者是自测第 42 组（它读产物 PNG），这里只是本脚本的自检。
EXPECT = {
    "BOOK": (20, 0, 192, 192),
    "ROW_YS": [34, 68, 102, 136],
    "ROW_H": 30,
    "MROW_YS": [34, 68, 102, 136],
    "MROW_H": 30,
    "HEAD_TOP": 8,
}
CONTENT_X, CONTENT_Y, CONTENT_W, LINE_H, VISIBLE_LINES = 34, 50, 164, 10, 11

LABEL_KEYS = [
    "gui.unit_operations.manual.machine.lithography",
    "gui.unit_operations.manual.machine.machine_tool",
    "gui.unit_operations.manual.machine.lathe",
    "gui.unit_operations.manual.machine.electrolysis_pool",
    "gui.unit_operations.manual.machine.chemistry_pool",
    "gui.unit_operations.manual.machine.bottling_station",
]
# 🔴 每页正文的键表（镜像 client/ManualLayout.MACHINE_CONTENT_KEYS 的**行数**）。
#    2026-10-04 正文整批重写后每页只剩 6~8 行；本表必须与那个数一致。
MACHINE_PAGES = [
    ("lithography", "manual.lithography", 8),
    ("machine_tool", "manual.machine_tool", 7),
    ("lathe", "manual.lathe", 6),
    ("electrolysis_pool", "manual.electrolysis_pool", 8),
    ("chemistry_pool", "manual.chemistry_pool", 6),
    ("bottling_station", "manual.bottling_station", 6),
]
CONTENT_KEYS = ["%s.l%d" % (p, i) for _, p, n in MACHINE_PAGES[:1] for i in range(1, n + 1)]

# 🔴 「机制」页（讲混合气，2026-10-05 新增）—— 键表必须镜像
#    client/ManualLayout.MECHANICS_CONTENT_KEYS 的**模块数**。
MECH_PREFIX = "manual.mechanics.gas"
MECH_MODULES = 8

# 🔴 「矿物」页（主页入口 0，2026-11-23 新增）—— 键表必须镜像
#    client/ManualLayout.MINERAL_CONTENT_KEYS 的**模块数**（10 个）。
MINERAL_PREFIX = "manual.minerals"
MINERAL_MODULES = 10


def _lang():
    with io.open(LANG, "r", encoding="utf-8") as f:
        return json.load(f)


def _t2p(tx, ty, scale):
    return ((tx - gh.BOOK_X) * scale, ty * scale)


def _crop_scaled(im, scale):
    b = gh._crop_book(im)
    return b.resize((b.width * scale, b.height * scale), Image.NEAREST)


def annotated_list(base, labels, ys, h, title, path, scale=3, marks=None):
    """底图 + 行标签 + 行中心线（青），并给每行标 y。"""
    im = _crop_scaled(base, scale)
    d = ImageDraw.Draw(im)
    f = gh.gm.get_font(int(9 * scale * 0.95))
    fs = gh.gm.get_font(14)
    if title:
        gh._draw_center(d, scale, title, gh.HEAD_TOP + 3, (242, 238, 227, 255))
    for i, y0 in enumerate(ys):
        cy = _t2p(0, y0 + h / 2.0, scale)[1]
        d.line([(6, cy), (im.width - 6, cy)], fill=(0, 170, 170, 255), width=1)
        lab = labels[i] if i < len(labels) else ("row %d" % i)
        d.text(_t2p(gh.ROW_X + 16, y0 + (h - 9) // 2, scale), lab, font=f,
               fill=(38, 35, 31, 255))
        d.text((4, _t2p(0, y0, scale)[1]), "y=%d" % y0, font=fs, fill=(150, 60, 30, 255))
    if marks:
        for tx, ty, txt in marks:
            d.text(_t2p(tx, ty, scale), txt, font=fs, fill=(0, 110, 110, 255))
    im.convert("RGB").save(path)
    return path


def machine_list_mock(base, labels, scroll, path, title, scale=3, visible=4):
    """机器列表页模拟：4 个固定行槽（滚的是"哪几台"）+ 固定页脚（返回主页/上翻/下翻/指示）。

    scroll = 第一槽显示第几台（0 基）。台数 > 4 时最后一屏不满 ⇒ 后面的槽空着。
    """
    im = _crop_scaled(base, scale)
    d = ImageDraw.Draw(im)
    f = gh.gm.get_font(int(9 * scale * 0.95))
    ft = gh.gm.get_font(int(9 * scale * 0.95))
    fs = gh.gm.get_font(14)
    gh._draw_center(d, scale, title, gh.HEAD_TOP + 3, (242, 238, 227, 255))
    count = len(labels)
    for slot in range(visible):
        idx = scroll + slot
        y0 = gh.MROW_YS[slot]
        d.line([(6, _t2p(0, y0 + gh.MROW_H / 2.0, scale)[1]),
                (im.width - 6, _t2p(0, y0 + gh.MROW_H / 2.0, scale)[1])],
               fill=(0, 170, 170, 255), width=1)
        d.text((4, _t2p(0, y0, scale)[1]), "y=%d" % y0, font=fs, fill=(150, 60, 30, 255))
        if idx >= count:
            continue
        d.text(_t2p(gh.MROW_X + 16, y0 + (gh.MROW_H - 9) // 2, scale), labels[idx],
               font=f, fill=(38, 35, 31, 255))
    # fixed footer: back + up/down + indicator
    bx, by = _t2p(38, 170, scale)
    d.polygon([(bx, by + 2), (bx + 5 * scale, by + 5 * scale), (bx, by + 8 * scale)],
              fill=(201, 162, 74, 255))
    d.text((bx + 8 * scale, by + 2), "back", font=fs, fill=(38, 35, 31, 255))
    for x, up in ((112, True), (138, False)):
        x0, y0 = _t2p(x, 170, scale)
        d.rectangle([x0, y0, x0 + 22 * scale, y0 + 14 * scale], outline=(150, 116, 44, 255))
        cx = x0 + 11 * scale
        d.polygon([(cx, y0 + 3 * scale), (cx + 4 * scale, y0 + 10 * scale),
                   (cx - 4 * scale, y0 + 10 * scale)] if up else
                  [(cx, y0 + 11 * scale), (cx - 4 * scale, y0 + 4 * scale),
                   (cx + 4 * scale, y0 + 4 * scale)], fill=(201, 162, 74, 255))
    d.text(_t2p(164, 172, scale), "%d/%d" % (scroll + 1, max(count, 1)), font=fs,
           fill=(74, 69, 62, 255))
    d.text((4, 4), "4 visible slots / total=%d / scroll=%d" % (count, scroll), font=fs,
           fill=(0, 110, 110, 255))
    im.convert("RGB").save(path)
    return path


# 🔴 一页最多几个模块 —— 必须等于 client/ManualLayout.MAX_MODULES_PER_PAGE。
#    用户 2026-10-05 口径：「教程书一页最多有四个模块，然后可以上下滚动来看其他模块」。
MAX_MODULES_PER_PAGE = 4
MODULE_GAP_SLOTS = 1          # = ManualLayout.MODULE_GAP_SLOTS


def _wrap(d, text, font, maxw):
    """把一段文字按宽度折行（与 Java 侧 Font#split 同一个口径：超宽才换行）。"""
    lines = []
    cur = ""
    for ch in text:
        if d.textlength(cur + ch, font=font) > maxw:
            lines.append(cur)
            cur = ch
        else:
            cur += ch
    lines.append(cur)
    return lines


def module_start_slots(line_counts, start):
    """Python 侧镜像 client/ManualLayout.moduleStartSlots（同一套装箱规则）。

    🔴 这份是**预览用**的镜像，不是运行期真值；真正的裁决者是自测第 41 组
    （它喂合成折行数验纯类）。两边的规则必须一致，否则预览图会撒谎。
    """
    out = []
    slot = 0
    for m in range(max(0, start), len(line_counts)):
        if len(out) >= MAX_MODULES_PER_PAGE:
            break
        h = max(1, line_counts[m])
        gap = 0 if not out else MODULE_GAP_SLOTS
        if slot + gap + h > VISIBLE_LINES:
            if not out:
                out.append(0)
            break
        slot += gap
        out.append(slot)
        slot += h
    return out


def content_image(page_base, texts, title, keys, scale=3, scroll=0,
                  back_key="gui.unit_operations.manual.back_list"):
    """内容页模拟的**图片本体**（不含保存）—— 供单屏预览与多屏拼图共用。"""
    im = _crop_scaled(page_base, scale)
    d = ImageDraw.Draw(im)
    f = gh.gm.get_font(int(8 * scale * 0.95))
    ft = gh.gm.get_font(int(9 * scale * 0.95))
    fs = gh.gm.get_font(14)
    # title
    gh._draw_center(d, scale, title, gh.HEAD_TOP + 3, (242, 238, 227, 255))
    # back row (leaf back = same rect as ManualLayout.BACK_*)
    bx, by = _t2p(34, 30, scale)
    d.polygon([(bx, by + scale), (bx + 5 * scale, by + 3 * scale),
               (bx, by + 6 * scale)], fill=(201, 162, 74, 255))
    d.text((bx + 8 * scale, by), texts.get(back_key, back_key),
           font=ft, fill=(38, 35, 31, 255))
    # body: each key is ONE module -> wrap inside the module, then pack the modules
    maxw = CONTENT_W * scale
    modules = [_wrap(d, texts.get(k, k), f, maxw) for k in keys]
    counts = [len(m) for m in modules]
    starts = module_start_slots(counts, scroll)
    for k, s0 in enumerate(starts):
        for j, line in enumerate(modules[scroll + k]):
            slot = s0 + j
            if slot >= VISIBLE_LINES:
                break
            d.text(_t2p(CONTENT_X, CONTENT_Y + slot * LINE_H + 1, scale), line,
                   font=f, fill=(38, 35, 31, 255))
    # content viewport outline (thin cyan) so the reader sees the slot area
    d.rectangle([_t2p(CONTENT_X, CONTENT_Y, scale),
                 _t2p(CONTENT_X + CONTENT_W, CONTENT_Y + VISIBLE_LINES * LINE_H, scale)],
                outline=(0, 170, 170, 255))
    # scroll row
    for x, w in ((38, 28), (72, 28)):
        x0, y0 = _t2p(x, 164, scale)
        d.rectangle([x0, y0, x0 + w * scale, y0 + 14 * scale], outline=(150, 116, 44, 255))
    x0, y0 = _t2p(108, 164, scale)
    d.text((x0, y0 + 2), "%d / %d" % (scroll + 1, max(1, len(keys))),
           font=fs, fill=(74, 69, 62, 255))
    # caption: module bookkeeping (the claim the picture is making)
    d.text((4, 4), "modules=%d  on screen=%d  scroll=%d  cap=%d/page"
           % (len(keys), len(starts), scroll, MAX_MODULES_PER_PAGE), font=fs,
           fill=(0, 110, 110, 255))
    return im


def content_mock(page_base, texts, path, title, keys, scale=3, scroll=0,
                 back_key="gui.unit_operations.manual.back_list"):
    """内容页模拟：标题 + 返回行 + **模块**正文（一屏 ≤ 4 个模块）+ 滚动按钮。

    几何全按 client/ManualLayout（CONTENT_* / VISIBLE_LINES）；「一个 lang 键 = 一个
    模块」，模块之间空 MODULE_GAP_SLOTS 个行槽，一屏最多 MAX_MODULES_PER_PAGE 个。
    """
    im = content_image(page_base, texts, title, keys, scale=scale, scroll=scroll,
                       back_key=back_key)
    im.convert("RGB").save(path)
    return path


def content_strip(page_base, texts, title, keys, path, scrolls, scale=3,
                  back_key="gui.unit_operations.manual.back_home"):
    """把同一页的几屏**竖着拼成一个 PNG**（单文件交付：一个产物看完所有模块）。

    每一屏都与游戏里同一套几何（content_image）—— 拼图只负责摞起来，
    不改任何坐标，所以预览不会与运行期撒谎。
    """
    shots = [content_image(page_base, texts, title, keys, scale=scale,
                           scroll=s, back_key=back_key).convert("RGB")
             for s in scrolls]
    width = max(im.width for im in shots)
    height = sum(im.height for im in shots)
    out = Image.new("RGB", (width, height), (28, 26, 23))
    y = 0
    for im in shots:
        out.paste(im, (0, y))
        y += im.height
    out.save(path)
    return path


def main():
    assert (gh.BOOK_X, gh.BOOK_Y, gh.BOOK_W, gh.BOOK_H) == EXPECT["BOOK"], gh.BOOK_W
    assert gh.ROW_YS == EXPECT["ROW_YS"] and gh.ROW_H == EXPECT["ROW_H"], gh.ROW_YS
    assert gh.MROW_YS == EXPECT["MROW_YS"] and gh.MROW_H == EXPECT["MROW_H"], gh.MROW_YS
    assert gh.HEAD_TOP == EXPECT["HEAD_TOP"], gh.HEAD_TOP

    os.makedirs(OUT, exist_ok=True)
    lang = _lang()
    labels = [lang[k] for k in LABEL_KEYS]

    home = gh.build_home_base()
    page = gh.build_page_base()
    mach = gh.build_machines_base()
    home.save(os.path.join(gh.GUI_TEX_DIR, "manual_home.png"))
    page.save(os.path.join(gh.GUI_TEX_DIR, "manual_page.png"))
    mach.save(os.path.join(gh.GUI_TEX_DIR, "manual_machines.png"))

    tagged = "_放大版192x192"
    p1 = os.path.join(OUT, "主页_4入口" + tagged + "_放大3x_带标注.png")
    p2 = os.path.join(OUT, "机器列表_6行" + tagged + "_放大3x_带标注.png")
    home_labels = [lang[k] for k in ("gui.unit_operations.manual.entry.ores",
                                     "gui.unit_operations.manual.entry.mechanics",
                                     "gui.unit_operations.manual.entry.mods",
                                     "gui.unit_operations.manual.entry.machines")]
    annotated_list(home, home_labels, gh.ROW_YS, gh.ROW_H,
                   lang["gui.unit_operations.manual.title"], p1)
    annotated_list(mach, labels, gh.MROW_YS, gh.MROW_H,
                   lang["gui.unit_operations.manual.entry.machines"], p2,
                   marks=[(110, 170, "footer y=170")])
    # 🔴 可拓展性证据：现状 6 台（滚到顶） vs **造假 10 台**（滚到底）
    p2a = os.path.join(OUT, "机器列表_可滚动4行_6台现状_放大3x_模拟.png")
    p2b = os.path.join(OUT, "机器列表_可滚动4行_假造10台_滚到底_放大3x_模拟.png")
    machine_list_mock(mach, labels, 0, p2a,
                      lang["gui.unit_operations.manual.entry.machines"])
    fake10 = labels + ["machine %d" % i for i in range(7, 11)]
    machine_list_mock(mach, fake10, len(fake10) - 4, p2b,
                      lang["gui.unit_operations.manual.entry.machines"])

    # 每台机器一页（用户只看图）。文件名带机器名，**不覆盖任何旧图**。
    pages = []
    for (mid, prefix, n) in MACHINE_PAGES:
        keys = ["%s.l%d" % (prefix, i) for i in range(1, n + 1)]
        title = lang[[k for k in LABEL_KEYS if mid in k][0]]
        path = os.path.join(OUT, "内容页_%s_%s_放大3x_模拟.png" % (title, "放大版192x192"))
        content_mock(page, lang, path, title, keys)
        pages.append(path)

    # ── 2026-10-05：「一页最多 4 个模块 + 上下滚动」的证据图（落 预览/手册/）────
    #    两组各两屏：第一屏（scroll=0）+ 滚到剩下那屏（scroll = 模块数 - 4）。
    os.makedirs(OUT2, exist_ok=True)
    mech_keys = ["%s.l%d" % (MECH_PREFIX, i) for i in range(1, MECH_MODULES + 1)]
    mech_title = lang["gui.unit_operations.manual.entry.mechanics"]
    evidence = []
    for label, keys2, title2, back_key in (
            ("内容页_光刻机", ["manual.lithography.l%d" % i for i in range(1, 9)],
             lang[LABEL_KEYS[0]], "gui.unit_operations.manual.back_list"),
            ("机制页_混合气", mech_keys, mech_title,
             "gui.unit_operations.manual.back_home")):
        bottom = max(0, len(keys2) - MAX_MODULES_PER_PAGE)
        for tag, sc in (("顶部", 0), ("滚到剩下", bottom)):
            p = os.path.join(OUT2, "%s_一屏最多4模块_%s_放大3x.png" % (label, tag))
            content_mock(page, lang, p, title2, keys2, scroll=sc, back_key=back_key)
            evidence.append(p)

    # ── 2026-11-23：矿物页（主页入口 0，10 个模块）—— **单文件**预览 ─────────
    #    自动算出「覆盖全部模块」所需的几个滚动位置，竖着拼成一张 PNG；
    #    每屏仍走 content_image（与运行期同一套几何），不是另画一份。
    mineral_keys = ["%s.l%d" % (MINERAL_PREFIX, i) for i in range(1, MINERAL_MODULES + 1)]
    mineral_title = lang["gui.unit_operations.manual.entry.ores"]
    dummy = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    mf = gh.gm.get_font(int(8 * 3 * 0.95))
    counts = [len(_wrap(dummy, lang.get(k, k), mf, CONTENT_W * 3)) for k in mineral_keys]
    scrolls = []
    sc = 0
    while sc < len(mineral_keys) and sc not in scrolls:
        scrolls.append(sc)
        sc += max(1, len(module_start_slots(counts, sc)))
    mineral_path = os.path.join(OUT2, "mineral_page_all10_3x.png")
    content_strip(page, lang, mineral_title, mineral_keys, mineral_path, scrolls,
                  back_key="gui.unit_operations.manual.back_home")
    print("[gen_manual_book] mineral scrolls:", scrolls)

    print("[gen_manual_book] wrote:")
    for p in [os.path.join(gh.GUI_TEX_DIR, "manual_home.png"), p2a, p2b,
              os.path.join(gh.GUI_TEX_DIR, "manual_page.png"),
              os.path.join(gh.GUI_TEX_DIR, "manual_machines.png"), p1, p2,
              mineral_path] + pages + evidence:
        print("   ", p)
    print("  一页最多 %d 个模块（client/ManualLayout.MAX_MODULES_PER_PAGE）"
          % MAX_MODULES_PER_PAGE)
    print("  book %dx%d at (%d,%d)" % (gh.BOOK_W, gh.BOOK_H, gh.BOOK_X, gh.BOOK_Y))
    print("  home rows :", gh.ROW_YS, "h =", gh.ROW_H)
    print("  mach rows :", gh.MROW_YS, "h =", gh.MROW_H)
    print("  content   : x=%d y=%d w=%d line_h=%d slots=%d"
          % (CONTENT_X, CONTENT_Y, CONTENT_W, LINE_H, VISIBLE_LINES))


if __name__ == "__main__":
    main()

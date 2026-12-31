# -*- coding: utf-8 -*-
"""研究界面非像素中文 TTF 子集生成器（幂等；输出到 assets/unit_operations/font/）。

来源：Source Han Sans CN Normal（思源黑体，SIL OFL 1.1，静态 TrueType，8.2 MB 全身）。
为了控制 jar 体积，本脚本只保留界面用到的字符（zh_cn.json 全部文案 + research_tree.json +
ASCII + 常用标点/符号），保持 glyph id 不变（maxp/hmtx 原样），重建 glyf / loca / cmap。

用法：
  python 工具/gen_research_font_subset.py [源 ttf 路径]
默认源路径依次尝试 `C:/Users/ROG/Desktop/战争雷霆插件/Fonts/SourceHanSansCN-Normal.ttf`、
工程 `预览/` 目录、系统字体目录里的思源/Noto 静态 Regular。
"""
import json
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_TTF = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations", "font", "research_ui.ttf")

CANDIDATES = [
    r"C:\Users\ROG\Desktop\战争雷霆插件\Fonts\SourceHanSansCN-Normal.ttf",
    r"C:\Windows\Fonts\Deng.ttf",
    r"C:\Windows\Fonts\NotoSansSC-VF.ttf",
]

EXTRA = (
    " !\"#$%&'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmnopqrstuvwxyz{|}~"
    "·×÷°±≤≥—–…、，。；：！？（）【】《》「」『』→←↑↓μΩ℃‰"
    "✓✔✕✖▲▼◀▶◆◇●○■□▪▫★☆"
)


def read_tables(d):
    sfnt, num_tables = struct.unpack(">IH", d[:6])
    if sfnt != 0x00010000:
        raise ValueError("不是 TrueType (glyf) 字体：sfnt=0x%08X" % sfnt)
    tables = {}
    for i in range(num_tables):
        tag, _cs, off, ln = struct.unpack(">4sIII", d[12 + i * 16: 28 + i * 16])
        tables[tag.decode("latin1")] = d[off:off + ln]
    return tables


def parse_cmap(cmap):
    """返回 {codepoint: glyph_id}（优先 format 12，其次 format 4）。"""
    _ver, n = struct.unpack(">HH", cmap[:4])
    best = None
    for i in range(n):
        pid, eid, so = struct.unpack(">HHI", cmap[4 + i * 8: 12 + i * 8])
        fmt = struct.unpack(">H", cmap[so:so + 2])[0]
        score = (fmt == 12, pid == 3, eid in (10, 1))
        if best is None or score > best[0]:
            best = (score, so, fmt)
    _score, so, fmt = best
    out = {}
    if fmt == 12:
        _f, _r, _len, _lang, ngroups = struct.unpack(">HHIII", cmap[so:so + 16])
        p = so + 16
        for _ in range(ngroups):
            sc, ec, sg = struct.unpack(">III", cmap[p:p + 12])
            p += 12
            for cp in range(sc, ec + 1):
                out[cp] = sg + (cp - sc)
    elif fmt == 4:
        _f, length, _lang, segx2 = struct.unpack(">HHHH", cmap[so:so + 8])
        seg = segx2 // 2
        ends = struct.unpack(">%dH" % seg, cmap[so + 14: so + 14 + segx2])
        p = so + 16 + segx2
        starts = struct.unpack(">%dH" % seg, cmap[p:p + segx2])
        p += segx2
        deltas = struct.unpack(">%dh" % seg, cmap[p:p + segx2])
        p += segx2
        ro_base = p
        ros = struct.unpack(">%dH" % seg, cmap[p:p + segx2])
        for k in range(seg):
            s, e, dl, ro = starts[k], ends[k], deltas[k], ros[k]
            if s == 0xFFFF:
                continue
            for cp in range(s, e + 1):
                if ro == 0:
                    g = (cp + dl) & 0xFFFF
                else:
                    gp = ro_base + k * 2 + ro + (cp - s) * 2
                    if gp + 2 > len(cmap):
                        continue
                    g = struct.unpack(">H", cmap[gp:gp + 2])[0]
                    if g != 0:
                        g = (g + dl) & 0xFFFF
                if g:
                    out[cp] = g
    else:
        raise ValueError("不支持的 cmap 格式：%d" % fmt)
    return out


def glyph_data(loca, glyf, gid, long_loca):
    if long_loca:
        a, b = struct.unpack(">II", loca[gid * 4: gid * 4 + 8])
    else:
        a, b = struct.unpack(">HH", loca[gid * 2: gid * 2 + 4])
        a *= 2
        b *= 2
    if b <= a:
        return b""
    return glyf[a:b]


def composite_components(gdata):
    """复合字形组件 glyph id 列表（非复合返回空）。"""
    if len(gdata) < 10:
        return []
    ncont = struct.unpack(">h", gdata[:2])[0]
    if ncont >= 0:
        return []
    out = []
    pos = 10
    while pos + 4 <= len(gdata):
        flags, gid = struct.unpack(">HH", gdata[pos:pos + 4])
        pos += 4
        out.append(gid)
        pos += 4 if (flags & 0x0001) else 2
        if flags & 0x0008:
            pos += 2
        elif flags & 0x0040:
            pos += 4
        elif flags & 0x0080:
            pos += 8
        if not (flags & 0x0020):
            break
    return out


def build_cmap4(pairs):
    """pairs: sorted [(codepoint, gid)] BMP → cmap 表（单个 format 4 子表，Windows Unicode）。"""
    # 单码点一段（idDelta），简单稳妥
    segs = []
    for cp, gid in pairs:
        if cp > 0xFFFF:
            continue
        segs.append((cp, cp, (gid - cp) & 0xFFFF))
    segs.append((0xFFFF, 0xFFFF, 1))
    seg_count = len(segs)
    seg_x2 = seg_count * 2
    sr = 2
    es = 0
    while sr * 2 <= seg_x2:
        sr *= 2
        es += 1
    sr = max(2, sr)
    rshift = seg_x2 - sr
    ends = b"".join(struct.pack(">H", s[1]) for s in segs)
    starts = b"".join(struct.pack(">H", s[0]) for s in segs)
    deltas = b"".join(struct.pack(">H", s[2]) for s in segs)
    ros = b"\x00\x00" * seg_count
    body = struct.pack(">HHHH", seg_count * 2, sr, es, rshift) + ends + b"\x00\x00" + starts + deltas + ros
    sub_len = 6 + len(body)
    sub = struct.pack(">HHH", 4, sub_len, 0) + body
    header = struct.pack(">HH", 0, 1) + struct.pack(">HHI", 3, 1, 12)
    return header + sub


def checksum(data):
    if len(data) % 4:
        data = data + b"\x00" * (4 - len(data) % 4)
    s = 0
    for i in range(0, len(data), 4):
        s = (s + struct.unpack(">I", data[i:i + 4])[0]) & 0xFFFFFFFF
    return s


def build_subset(src_path):
    d = open(src_path, "rb").read()
    tables = read_tables(d)
    if "glyf" not in tables:
        raise ValueError("源字体没有 glyf 表（CFF 字体不支持）：" + src_path)
    head = bytearray(tables["head"])
    long_loca = struct.unpack(">h", head[50:52])[0] == 1
    num_glyphs = struct.unpack(">H", tables["maxp"][4:6])[0]
    cmap_map = parse_cmap(tables["cmap"])

    # 收集字符集
    chars = set(EXTRA)
    for rel in ("src/main/resources/assets/unit_operations/lang/zh_cn.json",
                "src/main/resources/data/unit_operations/research_tree.json"):
        p = os.path.join(ROOT, rel)
        if os.path.exists(p):
            chars.update(open(p, encoding="utf-8").read())
    cps = sorted({ord(c) for c in chars if 0x20 <= ord(c) <= 0xFFFF})
    pairs = [(cp, cmap_map[cp]) for cp in cps if cp in cmap_map]

    # glyph 闭包（复合字形）
    keep = {0}
    for _cp, gid in pairs:
        keep.add(gid)
    stack = list(keep)
    while stack:
        gid = stack.pop()
        if gid >= num_glyphs:
            continue
        gd = glyph_data(tables["loca"], tables["glyf"], gid, long_loca)
        for comp in composite_components(gd):
            if comp not in keep:
                keep.add(comp)
                stack.append(comp)

    # 重建 glyf / loca（glyph id 不变；未用字形为空）
    loca = tables["loca"]
    glyf_out = bytearray()
    new_loca = []
    for gid in range(num_glyphs):
        new_loca.append(len(glyf_out))
        if gid in keep:
            gd = glyph_data(loca, tables["glyf"], gid, long_loca)
            if gd:
                glyf_out += gd
                while len(glyf_out) % 4:
                    glyf_out.append(0)
    new_loca.append(len(glyf_out))
    loca_out = b"".join(struct.pack(">I", o) for o in new_loca)
    struct.pack_into(">h", head, 50, 1)  # indexToLocFormat = long
    struct.pack_into(">I", head, 8, 0)   # checkSumAdjustment 稍后重算

    post = bytearray(tables["post"])
    if struct.unpack(">I", post[:4])[0] != 0x00030000:
        post = bytearray(32)
        struct.pack_into(">I", post, 0, 0x00030000)

    cmap_out = build_cmap4(pairs)
    new_tables = {
        b"cmap": cmap_out,
        b"glyf": bytes(glyf_out),
        b"head": bytes(head),
        b"hhea": tables["hhea"],
        b"hmtx": tables["hmtx"],
        b"loca": loca_out,
        b"maxp": tables["maxp"],
        b"name": tables["name"],
        b"OS/2": tables["OS/2"],
        b"post": bytes(post),
    }
    if b"gasp" in tables:
        new_tables[b"gasp"] = tables[b"gasp"]

    tags = sorted(new_tables)
    num = len(tags)
    sr = 16
    es = 0
    while sr * 2 <= num * 16:
        sr *= 2
        es += 1
    rshift = num * 16 - sr
    out = bytearray(struct.pack(">IHHHH", 0x00010000, num, sr, es, rshift))
    body = bytearray()
    head_off = -1
    off = 12 + num * 16
    entries = []
    for tag in tags:
        data = new_tables[tag]
        entries.append((tag, checksum(data), off, len(data)))
        if tag == b"head":
            head_off = off
        body += data
        pad = (4 - len(data) % 4) % 4
        body += b"\x00" * pad
        off += len(data) + pad
    for tag, cs, o, ln in entries:
        out += struct.pack(">4sIII", tag, cs, o, ln)
    out += body
    # 整体校验和
    total = checksum(bytes(out))
    adj = (0xB1B0AFBA - total) & 0xFFFFFFFF
    struct.pack_into(">I", out, head_off + 8, adj)
    return bytes(out), len(pairs), len(keep)


def verify(path):
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(path, 22)

    def render(s):
        img = Image.new("L", (260, 44), 0)
        ImageDraw.Draw(img).text((4, 4), s, font=f, fill=255)
        return img.tobytes()

    a = render("研究")
    b = render("工程")
    if a == b or a.count(0) == len(a):
        raise RuntimeError("子集字体渲染自检失败：字形疑似退回 .notdef")
    img = Image.new("RGB", (520, 60), (8, 16, 30))
    dr = ImageDraw.Draw(img)
    dr.text((6, 10), "研究树 晶体管 化学工程 电解 1234 ABC ·×℃≤", font=f, fill=(230, 240, 255))
    ink = sum(1 for px in img.convert("L").tobytes() if px > 60)
    if ink < 100:
        raise RuntimeError("子集字体渲染自检失败：墨点数 %d" % ink)
    return ink


def main():
    cands = ([sys.argv[1]] if len(sys.argv) > 1 else []) + CANDIDATES
    src = next((p for p in cands if os.path.exists(p)), None)
    if src is None:
        print("找不到源 TTF 字体")
        sys.exit(2)
    data, n_pairs, n_keep = build_subset(src)
    os.makedirs(os.path.dirname(OUT_TTF), exist_ok=True)
    with open(OUT_TTF, "wb") as f:
        f.write(data)
    print("源字体：%s (%d bytes)" % (src, os.path.getsize(src)))
    print("输出：%s (%d bytes) · 字符 %d · 字形 %d" % (OUT_TTF, len(data), n_pairs, n_keep))
    try:
        ink = verify(OUT_TTF)
        print("Pillow/FreeType 自检通过：墨点 %d" % ink)
    except ImportError:
        print("（未安装 Pillow，跳过渲染自检）")


if __name__ == "__main__":
    main()

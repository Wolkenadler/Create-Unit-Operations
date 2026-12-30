# -*- coding: utf-8 -*-
"""
预览/木质研究桌-20261228/_work/deskdata.py —— 全方块朴素工作台（第四版）的 element 表。

唯一形态：A 全方块 16³（单个 element [0,0,0 → 16,16,16]，原版工作台式），6 面各贴整张 16×16：
  up    = bench_top     台面（错缝木板 + 图纸 / 墨水瓶 / 笔 / 黄铜尺 / 手锯剪影 + 锯口 + 铅笔痕）
  north = bench_north   北 / 正面（单抽屉 + 4×2 黄铜拉手）
  east  = bench_east    东面（单抽屉：拉手偏上 + 2×2 黄铜锁牌）
  south = bench_south   南 / 背面（上下两层窄抽屉 + 2×2 黄铜拉手）
  west  = bench_west    西面（单抽屉：拉手偏左 + 底部横档）
  down  = bench_bottom  底面（错缝木板 + 四角腿根）
没有任何 3D 小物件 / 腿 / 底板 element；细节全部在贴图里（B / C 的「桌面+腿」3D 形态按用户反馈已去掉）。

坐标 = 像素（0..16，y 向上；正面 = 北 = z 0）。
⚠ 几何自查（gen_preview.py 会逐项断言）：盒 0..16、重叠 0、同向共面 0、每盒 6 个面齐全。
"""
FORMS = {
    "A": {
        "name": "A 全方块 16³（四面抽屉 + 台面细节贴图）★ 推荐",
        "short": "A 全方块 16³",
        "tag": "1 元素 · 六面各贴整张 16×16",
        "desc": "落地的全方块 16×16×16 单元素（原版工作台式体量）：顶面是重画后的干净台面（错缝木板 + 摊开图纸 / 墨水瓶 / 笔 / 黄铜尺 / 手锯剪影）；"
                "北 / 南 / 东 / 西 四个侧面全部画成抽屉面（北 = 单抽屉大拉手；南 = 上下两层窄抽屉；东 = 拉手偏上 + 黄铜锁牌；西 = 拉手偏左 + 底部横档，"
                "底部两角画腿、中间画暗部）；底面是错缝木板 + 四角腿根。没有任何 3D 小件、腿或底板盒子，全部细节都在 6 张 16×16 贴图里。",
        "elements": 1,
        "recommended": True,
    },
}


def F(tex, u0=0, v0=0, u1=16, v1=16):
    return [tex, u0, v0, u1, v1]


def el(name, box, faces):
    for k in ("up", "down", "north", "south", "east", "west"):
        if k not in faces:
            raise ValueError("%s 缺面 %s" % (name, k))
    return {"name": name, "box": list(box), "faces": faces}


def _a():
    return [el("bench.full", (0, 0, 0, 16, 16, 16), {
        "up": F("bench_top"), "down": F("bench_bottom"),
        "north": F("bench_north"), "south": F("bench_south"),
        "east": F("bench_east"), "west": F("bench_west"),
    })]


def build_forms():
    out = {"A": _a()}
    assert len(out["A"]) == FORMS["A"]["elements"]
    return out


def _inter(a, b):
    return all(max(a[i], b[i]) < min(a[i + 3], b[i + 3]) for i in range(3))


def _face_rect(box, face):
    x0, y0, z0, x1, y1, z1 = box
    if face == "up":
        return ("y", y1, x0, z0, x1, z1)
    if face == "down":
        return ("y", y0, x0, z0, x1, z1)
    if face == "north":
        return ("z", z0, x0, y0, x1, y1)
    if face == "south":
        return ("z", z1, x0, y0, x1, y1)
    if face == "east":
        return ("x", x1, y0, z0, y1, z1)
    return ("x", x0, y0, z0, y1, z1)


def self_check(forms):
    import itertools
    report = {}
    for fid, els in forms.items():
        boxes = [e["box"] for e in els]
        overlap = []
        for i, j in itertools.combinations(range(len(boxes)), 2):
            if _inter(boxes[i], boxes[j]):
                overlap.append((els[i]["name"], els[j]["name"]))
        coplanar = []
        for i, j in itertools.combinations(range(len(els)), 2):
            for fa in ("up", "down", "north", "south", "east", "west"):
                ra = _face_rect(boxes[i], fa)
                rb = _face_rect(boxes[j], fa)
                if ra[0] != rb[0] or ra[1] != rb[1]:
                    continue
                w = min(ra[4], rb[4]) - max(ra[2], rb[2])
                h = min(ra[5], rb[5]) - max(ra[3], rb[3])
                if w > 0 and h > 0:
                    coplanar.append((els[i]["name"], fa, els[j]["name"], fa, w * h))
        bounds = [min(b[0] for b in boxes), min(b[1] for b in boxes), min(b[2] for b in boxes),
                  max(b[3] for b in boxes), max(b[4] for b in boxes), max(b[5] for b in boxes)]
        report[fid] = {
            "elements": len(els), "overlap": len(overlap), "overlap_pairs": overlap,
            "coplanar": coplanar, "bounds": bounds,
            "solid_ok": not overlap and not coplanar and bounds == [0, 0, 0, 16, 16, 16],
        }
    return report


def build_all():
    forms = build_forms()
    report = self_check(forms)
    return {"forms": forms, "report": report}


if __name__ == "__main__":
    import sys
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    data = build_all()
    for fid, r in data["report"].items():
        print(fid, "elements=%d overlap=%d coplanar=%d bounds=%s ok=%s" % (
            r["elements"], r["overlap"], len(r["coplanar"]), r["bounds"], r["solid_ok"]))
    for fid, els in data["forms"].items():
        print("==", fid, len(els))
        for e in els:
            print("  %-12s %s" % (e["name"], e["box"]))
            for k in ("up", "down", "north", "south", "east", "west"):
                print("      %-5s %s" % (k, e["faces"][k][0]))

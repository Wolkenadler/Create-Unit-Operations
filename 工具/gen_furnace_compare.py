# -*- coding: utf-8 -*-
"""竖炉「旧运行布局 vs 新 spec」HTML 对比预览。

数据源：
  * 旧：src/main/resources/assets/unit_operations/schematics/zone_refiner_5x3x3.nbt
        + crystal_puller_3x3x6.nbt（运行期真正使用的 VerticalFurnaceLayout 产物）
  * 新：MachineSpecsLibrary.java 里的 zone_refiner / crystal_puller spec（未接运行期）

输出：预览/竖炉新旧对比/index.html（单文件、base64、0 外链）
跑法：python 工具/gen_furnace_compare.py
"""
import base64
import gzip
import io
import os
import sys

from PIL import Image

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import gen_ponder_schematic as PS  # noqa: E402
import gen_blueprint_machines as G  # noqa: E402
import machine_render as R  # noqa: E402

RES = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations", "schematics")
OUT = os.path.join(ROOT, "预览", "竖炉新旧对比")

COLORS = {
    "CONTROLLER": (217, 75, 75),
    "CORE": (224, 178, 60),
    "FE": (63, 127, 217),
    "STRESS": (217, 130, 63),
    "ITEM_IN": (76, 175, 80),
    "ITEM_OUT": (217, 194, 63),
    "FLUID_IN": (142, 91, 217),
    "FLUID_OUT": (176, 107, 217),
    "GAS": (63, 191, 176),
    "HEAT": (224, 96, 63),
    "GLASS": (111, 198, 217),
    "SHELL": (168, 173, 181),
    "FRAME": (111, 117, 125),
}
LABELS = {
    "CONTROLLER": "控制器",
    "CORE": "核心/功能件",
    "FE": "FE 电口",
    "STRESS": "应力口",
    "ITEM_IN": "物品进",
    "ITEM_OUT": "物品出",
    "FLUID_IN": "流体进",
    "FLUID_OUT": "流体出",
    "GAS": "气体口",
    "HEAT": "热口",
    "GLASS": "玻璃/观察窗",
    "SHELL": "外壳",
    "FRAME": "机架/砖/梁",
}
OLD_FILES = {
    "zone_refiner": "zone_refiner_5x3x3.nbt",
    "crystal_puller": "crystal_puller_3x3x6.nbt",
}
NAMES = {
    "zone_refiner": "区域熔炼炉",
    "crystal_puller": "直拉单晶炉",
}


def old_role(block_id):
    n = block_id.split(":")[-1]
    if n in ("zone_refiner", "crystal_puller") or "controller" in n:
        return "CONTROLLER"
    if "furnace_power_port" in n or n == "fe_port":
        return "FE"
    if "furnace_stress_port" in n:
        return "STRESS"
    if "window" in n:
        return "GLASS"
    if n in ("heating_coil", "crystal_heater", "crucible"):
        return "CORE"
    if "gas" in n:
        return "GAS"
    if "fluid" in n:
        return "FLUID_IN"
    if "item_input" in n or n == "item_input_port":
        return "ITEM_IN"
    if "item_output" in n or n == "item_output_port":
        return "ITEM_OUT"
    return "FRAME"


def load_old(mid):
    path = os.path.join(RES, OLD_FILES[mid])
    with gzip.open(path, "rb") as f:
        doc = G.decode_entry(PS.decode(f.read()))
    w, h, d = doc["size"]
    pal = doc["palette"]
    cells = []
    for b in doc["blocks"]:
        x, y, z = b["pos"]
        bid = pal[b["state"]]["Name"]
        cells.append((x, y, z, bid, old_role(bid)))
    return dict(mid=mid, w=w, h=h, d=d, cells=cells, source="旧运行布局")


def load_new(mid):
    for spec in G.parse_library():
        if spec.id != mid:
            continue
        cells = []
        for c in spec.cells:
            if c["role"] == "AIR" or c["ignored"]:
                continue
            cells.append((c["x"], c["y"], c["z"], c["ids"][0], c["role"]))
        return dict(mid=mid, w=spec.w, h=spec.h, d=spec.d, cells=cells,
                    source="新 MachineSpec（未接运行期）")
    raise SystemExit("找不到 spec " + mid)


def solid_textures():
    texs = []
    index = {}
    for role, color in COLORS.items():
        im = Image.new("RGBA", (16, 16), color + (255,))
        index[role] = len(texs)
        texs.append(R.to_tex(im))
    return texs, index


def render_voxels(layout, W=640):
    texs, index = solid_textures()
    elements = []
    for (x, y, z, _bid, role) in layout["cells"]:
        if role not in index:
            continue
        ti = index[role]
        faces = {face: {"uv": (0.0, 0.0, 16.0, 16.0), "texture": ti, "rotation": 0}
                 for face in ("north", "south", "east", "west", "up", "down")}
        elements.append({"frm": [x, y, z], "to": [x + 1, y + 1, z + 1],
                         "faces": faces})
    tris = R.model_tris(elements)
    w, h, d = layout["w"], layout["h"], layout["d"]
    return R.render(texs, tris, W=W, ss=2, az=225.0, el=28.0,
                    bg=(26, 28, 32), center=(w / 2.0, h / 2.0, d / 2.0),
                    fit=(0.0, 0.0, 0.0, float(w), float(h), float(d)),
                    margin=0.90)


def b64(im):
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def css_color(role):
    c = COLORS[role]
    return "rgb(%d,%d,%d)" % c


def layer_html(layout):
    w, h, d = layout["w"], layout["h"], layout["d"]
    grid = {}
    for (x, y, z, bid, role) in layout["cells"]:
        grid[(x, y, z)] = (bid, role)
    out = []
    for y in range(h - 1, -1, -1):
        rows = []
        for z in range(d):
            cells = []
            for x in range(w):
                item = grid.get((x, y, z))
                if item is None:
                    cells.append('<td class="air" title="空"></td>')
                else:
                    bid, role = item
                    cells.append(
                        '<td style="background:%s" title="%s (%d,%d,%d)">%s</td>'
                        % (css_color(role), bid, x, y, z, LABELS.get(role, role)[:2]))
            rows.append("<tr>%s</tr>" % "".join(cells))
        out.append('<div class="layer"><b>y=%d</b><table>%s</table></div>'
                   % (y, "".join(rows)))
    return "".join(out)


def stats(layout):
    roles = {}
    for (_x, _y, _z, _b, role) in layout["cells"]:
        roles[role] = roles.get(role, 0) + 1
    return roles


def port_summary(layout):
    pts = []
    for (x, y, z, bid, role) in layout["cells"]:
        if role in ("FE", "STRESS", "ITEM_IN", "ITEM_OUT", "FLUID_IN",
                    "FLUID_OUT", "GAS", "HEAT"):
            pts.append("%s (%d,%d,%d)" % (LABELS[role], x, y, z))
    return "、".join(pts) if pts else "无"


def card(layout, image):
    roles = stats(layout)
    role_chips = "".join(
        '<span class="chip" style="--c:%s">%s × %d</span>'
        % (css_color(r), LABELS.get(r, r), n)
        for r, n in sorted(roles.items(), key=lambda kv: -kv[1]))
    return """
    <section class="card">
      <h2>%s <small>%s</small></h2>
      <div class="meta">尺寸 %d × %d × %d（宽×高×深） · 方块 %d</div>
      <img src="data:image/png;base64,%s" alt="%s">
      <div class="chips">%s</div>
      <div class="ports"><b>端口：</b>%s</div>
      <details><summary>逐层网格（从上到下）</summary>%s</details>
    </section>""" % (
        layout["source"], NAMES[layout["mid"]],
        layout["w"], layout["h"], layout["d"], len(layout["cells"]),
        b64(image), NAMES[layout["mid"]], role_chips,
        port_summary(layout), layer_html(layout))


def main():
    for _mid, _fn in OLD_FILES.items():
        _p = os.path.join(RES, _fn)
        if not os.path.isfile(_p):
            print("竖炉新旧对比预览已停更：旧 ASCII 蓝图 %s 已按 Q26=A 删除（现用 区域熔炼炉蓝图.nbt / 直拉单晶炉蓝图.nbt）" % _fn)
            return
    layouts = {}
    for mid in ("zone_refiner", "crystal_puller"):
        old = load_old(mid)
        new = load_new(mid)
        layouts[mid] = (old, new)
    os.makedirs(OUT, exist_ok=True)
    old_imgs = {mid: render_voxels(old) for mid, (old, _new) in layouts.items()}
    new_imgs = {mid: render_voxels(new) for mid, (_old, new) in layouts.items()}
    for mid, im in {**{"old_" + k: v for k, v in old_imgs.items()},
                    **{"new_" + k: v for k, v in new_imgs.items()}}.items():
        im.save(os.path.join(OUT, mid + ".png"))
    sections = []
    for mid in ("zone_refiner", "crystal_puller"):
        old, new = layouts[mid]
        sections.append("""
        <h1 class="furnace">%s</h1>
        <div class="pair">
          %s
          %s
        </div>
        <table class="cmp">
          <tr><th>项</th><th>旧运行布局</th><th>新 spec</th></tr>
          <tr><td>是否参与运行期</td><td><b>是</b>（VerticalFurnaceLayout）</td><td><b>否</b>（只生成了表）</td></tr>
          <tr><td>尺寸</td><td>%d × %d × %d</td><td>%d × %d × %d</td></tr>
          <tr><td>方块数</td><td>%d</td><td>%d</td></tr>
          <tr><td>蓝图</td><td>%s（中文名已发）</td><td>未生成蓝图</td></tr>
          <tr><td>控制器/核心</td><td>旧布局自带的控制器 + 炉体件</td><td>通用件 + 23 核心里的对应核心</td></tr>
        </table>""" % (
            NAMES[mid],
            card(old, old_imgs[mid]),
            card(new, new_imgs[mid]),
            old["w"], old["h"], old["d"], new["w"], new["h"], new["d"],
            len(old["cells"]), len(new["cells"]),
            NAMES[mid] + "蓝图.nbt"))
    html = """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<title>竖炉新旧布局对比</title>
<style>
:root{--bg:#141518;--panel:#1d1f24;--line:#30343c;--tx:#e8eaee;--dim:#9aa3b0;--acc:#d9a441}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tx);
font:14px/1.6 "Segoe UI","Microsoft YaHei",sans-serif}
header{padding:28px 34px 12px;border-bottom:1px solid var(--line)}
h1{margin:0 0 8px;font-size:24px}p{margin:5px 0;color:var(--dim);max-width:1100px}
main{padding:20px 34px 48px}h1.furnace{font-size:22px;color:var(--acc);margin:30px 0 14px}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px}
.card h2{font-size:17px;margin:0 0 4px}.card small{color:var(--dim);font-weight:400;font-size:12px}
.meta{color:var(--dim);font-size:12px;margin-bottom:10px}
.card img{width:100%;border-radius:8px;background:#1a1c20}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}
.chip{font-size:12px;padding:3px 8px;border-radius:999px;border:1px solid var(--line);
background:color-mix(in srgb,var(--c) 22%,transparent);color:var(--tx)}
.ports{font-size:12px;color:var(--dim);margin-top:6px}
details{margin-top:10px}summary{cursor:pointer;color:var(--dim)}
.layer{margin:10px 0}.layer table{border-collapse:collapse;margin-top:4px}
.layer td{width:26px;height:26px;border:1px solid #0e0f12;text-align:center;
font-size:9px;color:#111;font-weight:700}
.layer td.air{background:#23262c;border-color:#2b2f36}
.cmp{width:100%;border-collapse:collapse;margin:12px 0 0;background:var(--panel);
border:1px solid var(--line);border-radius:10px;overflow:hidden}
.cmp th,.cmp td{padding:9px 12px;border-bottom:1px solid var(--line);text-align:left}
.cmp th{color:var(--acc);background:#181a1f}
.note{border:1px solid var(--line);border-radius:10px;padding:14px 16px;background:var(--panel);
color:var(--dim);margin:18px 0}
</style>
<header>
<h1>竖炉：旧运行布局 vs 新 spec</h1>
<p>左边是<b>游戏里真正用的</b>旧布局（VerticalFurnaceLayout）；右边是 2026-11-26 生成的
<b>新 MachineSpec</b>，目前<b>只存在于表里，运行期没接上</b>。颜色按角色区分。</p>
<p>红 = 控制器，金 = 核心/功能件，蓝 = FE，橙 = 应力，绿/黄 = 物品进出，
紫 = 流体，青 = 气体，浅蓝 = 玻璃，灰 = 机架/砖/梁。</p>
</header>
<main>
{{SECTIONS}}
<div class="note"><b>看图重点：</b>新 spec 的整体体积、核心位置、端口位置和旧布局差多少；
如果切到新 spec，区域炉的熔区往返、直拉炉的籽晶杆/坩埚逻辑都要按新坐标重新对位。
蓝图目前仍按旧布局生成，贴出来能成型；新 spec 没有蓝图。</div>
</main></html>"""
    html = html.replace("{{SECTIONS}}", "".join(sections))
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="\n").write(html)
    print("wrote", os.path.join(OUT, "index.html"), len(html), "bytes")


if __name__ == "__main__":
    main()

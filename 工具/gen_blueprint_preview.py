# -*- coding: utf-8 -*-
"""生成「机器蓝图」总览页（单文件、0 外链）。

读 src/main/resources/assets/unit_operations/schematics/*.nbt，
列出 24 张蓝图的中文名、尺寸、方块数、palette 数、来源（spec / 旧布局）。
跑法：python 工具/gen_blueprint_preview.py
"""
import gzip
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import gen_ponder_schematic as PS  # noqa: E402
import gen_blueprint_machines as G  # noqa: E402

SRC = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations", "schematics")
OUT = os.path.join(ROOT, "预览", "机器蓝图-20261126")

# 旧 ASCII 文件不列（它们是迁移对照，不会安装）。
SKIP = {"zone_refiner_5x3x3.nbt", "crystal_puller_3x3x6.nbt", "lithography_5x3x4.nbt"}
LEGACY = {"区域熔炼炉蓝图.nbt", "直拉单晶炉蓝图.nbt", "光刻机蓝图.nbt"}


def main():
    rows = []
    for fn in sorted(os.listdir(SRC)):
        if not fn.endswith(".nbt") or fn in SKIP:
            continue
        with gzip.open(os.path.join(SRC, fn), "rb") as f:
            doc = G.decode_entry(PS.decode(f.read()))
        w, h, d = doc["size"]
        rows.append((fn[:-4], w, h, d, len(doc["blocks"]), len(doc["palette"]),
                     "旧布局（已实机）" if fn in LEGACY else "MachineSpec"))
    rows.sort(key=lambda r: (r[6] != "MachineSpec", r[0]))
    body = "\n".join(
        "<tr><td><b>%s</b></td><td>%d × %d × %d</td><td>%d</td><td>%d</td><td>%s</td></tr>"
        % (name, w, h, d, blocks, pal, source)
        for name, w, h, d, blocks, pal, source in rows)
    html = """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<title>机器蓝图 · 2026-11-26</title>
<style>
:root{--bg:#141518;--panel:#1d1f24;--line:#30343c;--tx:#e8eaee;--dim:#9aa3b0;--acc:#d9a441}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tx);
font:14px/1.6 "Segoe UI","Microsoft YaHei",sans-serif}
header{padding:30px 34px 10px;border-bottom:1px solid var(--line)}
h1{margin:0 0 8px;font-size:24px}p{margin:5px 0;color:var(--dim);max-width:1100px}
main{padding:22px 34px 46px}
table{border-collapse:collapse;width:100%%;max-width:1100px;background:var(--panel);
border:1px solid var(--line);border-radius:10px;overflow:hidden}
th,td{padding:10px 14px;border-bottom:1px solid var(--line);text-align:left}
th{color:var(--acc);font-weight:600;background:#181a1f}
tr:last-child td{border-bottom:0}
code{color:var(--acc)}
.note{margin:18px 0 0;padding:14px 16px;border:1px solid var(--line);border-radius:10px;
background:var(--panel);max-width:1100px;color:var(--dim)}
</style>
<header><h1>机器蓝图 · 24 张</h1>
<p>随包安装到 Create 的 <code>schematics/</code> 目录；蓝图桌里显示的名字 = 文件名。
Create 的 <code>ClientSchematicLoader.refresh()</code> 用 <code>Component.literal(文件名)</code>
构造列表，只过滤 <code>.nbt</code>，没有 ASCII 白名单 ⇒ 中文文件名可显示。</p>
<p>尺寸为 X × Y × Z（宽 × 高 × 深）；方块数 = 蓝图里实际写入的非空气格。</p>
</header><main><table>
<tr><th>蓝图</th><th>尺寸</th><th>方块数</th><th>palette</th><th>来源</th></tr>
%s
</table><div class="note">
旧布局三张（区域熔炼炉 / 直拉单晶炉 / 光刻机）沿用已实机验证的 .nbt，只换成中文文件名；
其余 21 张由 <code>工具/gen_blueprint_machines.py</code> 从 MachineSpec 逐格生成并读回校验。
</div></main></html>""" % body
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="\n").write(html)
    print("wrote", os.path.join(OUT, "index.html"), "rows", len(rows))


if __name__ == "__main__":
    main()

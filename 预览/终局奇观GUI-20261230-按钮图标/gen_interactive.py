#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
预览/终局奇观GUI-20261230-按钮图标/gen_interactive.py
生成「终局奇观 6 台 GUI 交互模拟」单文件 HTML（interactive.html）：
  · 画布 208×240（面板 134 + 物品栏 96），按 EndgameMachineLayout / PanelIcons / EndgameGuiArt
    同一份坐标与图标数据在浏览器 canvas 里重绘；
  · 可点击：图标按钮（运行/暂停/复位/自动/上一档/下一档/取出成品/选档/锻造台 3×3 格）、
    输入槽 / 输出槽 / 玩家物品栏（左键拿放、右键分半）；
  · 可拖动：模拟状态机 —— 运行中进度条推进、产出入输出槽、暂停冻结、复位清进度、
    取出成品搬进背包、自动/锁定档位、空间压缩 mode×dir 合成、输出满停机等；
  · 右侧日志实时打印「点击 → 按钮 id → Menu.clickMenuButton → BE 动作」协议。

数据源（只读）：
  · 预览/终局奇观GUI-20261228/_work/<mid>/panel.json（静态美术 ops）
  · 工具/gen_endgame_gui_art.py 的 MASKS
  · src/.../client/gui/PanelIcons.java（11×11 点阵）
  · src/.../menu/EndgameMachineLayout.java（槽井 / 罐 / 条 / 状态 / 按钮 / 配方格）
  · src/.../block/EndgameMachineControl.java（配方组）
  · src/.../client/gui/EndgameGuiArt.java（饰面色 cols）
  · src/main/resources/assets/unit_operations/lang/zh_cn.json（tooltip 文案）

跑法：python 预览/终局奇观GUI-20261230-按钮图标/gen_interactive.py（幂等）
"""
from __future__ import annotations

import base64
import io
import json
import os
import re
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import gen_preview as GP  # noqa: E402

JAVA = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations")
LAYOUT = os.path.join(JAVA, "menu", "EndgameMachineLayout.java")
GUI_ART = os.path.join(JAVA, "client", "gui", "EndgameGuiArt.java")
LANG = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations",
                    "lang", "zh_cn.json")

ITEM_DIR = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations",
                        "textures", "item")
FORGE_ICON_ITEMS = {
    "HELMET": "bedrock_alloy_helmet.png",
    "CHESTPLATE": "bedrock_alloy_chestplate.png",
    "LEGGINGS": "bedrock_alloy_leggings.png",
    "BOOTS": "bedrock_alloy_boots.png",
    "SWORD": "bedrock_alloy_sword.png",
    "PICKAXE": "bedrock_alloy_pickaxe.png",
    "AXE": "bedrock_alloy_axe.png",
    "SHOVEL": "bedrock_alloy_shovel.png",
    "HOE": "bedrock_alloy_hoe.png",
}

MIDS = GP.MIDS
ZH = GP.ZH
VARS = {
    "aggregation_field": "AGG",
    "molecular_reassembler": "MOL",
    "void_distillation_tower": "VOID",
    "bedrock_foundry": "FOUNDRY",
    "spatial_compressor": "SPATIAL",
    "bedrock_forge": "FORGE",
}

# 颜色常量（与 EndgameMachineLayout 同字面量）
CONSTS = {
    "BRASS_D": 0xFF75511E, "BRASS_L": 0xFFD6A75C, "BRASS_H": 0xFFECC883,
    "COPPER_D": 0xFF733D1E, "COPPER_M": 0xFFA75F38, "COPPER_L": 0xFFCF8353,
    "COPPER_H": 0xFFE6A87A, "GBLUE_M": 0xFF417A98, "GBLUE_L": 0xFFA8D2E2,
    "HOT3": 0xFFE8853F, "HOT4": 0xFFEEA055,
}

# 模拟用的配方组显示名 / 产物 / 原料（仅演示状态机，不代表真实配方数值）
SIM = {
    "aggregation_field": {
        "groups": ["人工基岩"],
        "products": ["人工基岩"],
        "inputs": ["基岩粉"],
    },
    "molecular_reassembler": {
        "groups": ["星核重组", "点石成金", "铱兜底"],
        "products": ["人工下界之星", "金锭", "铱锭"],
        "inputs": ["星核样本", "原始样本", "原始样本"],
    },
    "void_distillation_tower": {
        "groups": ["高温段（人工下界之星）", "加热段（仿生龙息）", "应急（原版下界之星 / 龙息瓶）"],
        "products": ["人工下界之星", "仿生龙息", "应急产物"],
        "inputs": ["虚空残液桶", "虚空残液桶", "原版瓶"],
    },
    "bedrock_foundry": {
        "groups": ["基岩合金锭", "液态下界合金"],
        "products": ["基岩合金锭", "液态下界合金桶"],
        "inputs": ["下界合金残骸", "下界合金碎片"],
    },
    "spatial_compressor": {
        "groups": ["基岩合金块 · 压缩", "基岩合金块 · 解压", "金块 · 压缩", "金块 · 解压",
                   "铁块 · 压缩", "铁块 · 解压"],
        "products": ["基岩合金块（压缩）", "基岩合金块（解压）", "金块（压缩）", "金块（解压）",
                     "铁块（压缩）", "铁块（解压）"],
        "inputs": ["基岩合金锭", "基岩合金块", "金锭", "金块", "铁锭", "铁块"],
    },
    "bedrock_forge": {
        "groups": ["基岩合金头盔", "基岩合金胸甲", "基岩合金护腿", "基岩合金靴子", "基岩合金剑",
                   "基岩合金镐", "基岩合金斧", "基岩合金锹", "基岩合金锄"],
        "products": ["基岩合金头盔", "基岩合金胸甲", "基岩合金护腿", "基岩合金靴子", "基岩合金剑",
                     "基岩合金镐", "基岩合金斧", "基岩合金锹", "基岩合金锄"],
        "inputs": ["基岩合金锭"] * 9,
    },
}


def int_from_token(tok, src_consts=None):
    tok = tok.strip()
    if tok.startswith("0x") or tok.startswith("0X"):
        return int(tok, 16)
    if src_consts and tok in src_consts:
        return src_consts[tok]
    return int(tok)


def parse_specs():
    src = open(LAYOUT, encoding="utf8").read()
    # 省掉注释，避免把注释里的 new Tank 之类算进去
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    src = re.sub(r"//[^\n]*", "", src)
    out = {}
    for mid, var in VARS.items():
        start = src.index("private static final Spec %s = new Spec(" % var)
        nxt_idx = src.find("private static final Spec ", start + 10)
        block = src[start: nxt_idx if nxt_idx > 0 else len(src)]

        wm = re.search(
            r"new Wells\(\s*new int\[\]\s*\{([^}]*)\},\s*new int\[\]\s*\{([^}]*)\},\s*"
            r"new int\[\]\s*\{([^}]*)\},\s*new int\[\]\s*\{([^}]*)\},\s*"
            r"new int\[\]\s*\{([^}]*)\},\s*new int\[\]\s*\{([^}]*)\}\)", block)
        ints = lambda s: [int(x) for x in re.findall(r"-?\d+", s)]
        wells = {
            "inX": ints(wm.group(1)), "inY": ints(wm.group(2)), "inSpan": ints(wm.group(3)),
            "outX": ints(wm.group(4)), "outY": ints(wm.group(5)), "outSpan": ints(wm.group(6)),
        }

        bars = []
        bm = re.search(r"new Bar\[\]\s*\{(.*?)\}", block, re.S)
        if bm:
            for m in re.finditer(r"new Bar\(\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+)\)", bm.group(1)):
                bars.append({"x": int(m.group(1)), "y": int(m.group(2)), "w": int(m.group(3)),
                             "h": int(m.group(4)), "kind": int(m.group(5))})

        tanks = []
        tm = re.search(r"new Tank\[\]\s*\{(.*?)\}\s*,", block, re.S)
        if tm:
            for m in re.finditer(r"new Tank\(([^)]*)\)", tm.group(1), re.S):
                parts = [p.strip() for p in re.split(r",(?![^()]*\))", m.group(1))]
                x = int(parts[0]); y = int(parts[1]); w = int(parts[2]); h = int(parts[3])
                src_i = int(parts[4]); cap = int(parts[5])
                color = int_from_token(parts[6], CONSTS)
                hi = int_from_token(parts[7], CONSTS)
                frame = int_from_token(parts[8], CONSTS)
                labelX = float(parts[9].rstrip("Ff"))
                labelY = int(parts[10]); labelMaxW = int(parts[11])
                valX = float(parts[12].rstrip("Ff"))
                valY = int(parts[13]); valMaxW = int(parts[14])
                two = parts[15].strip() == "true"
                tanks.append({"x": x, "y": y, "w": w, "h": h, "src": src_i, "cap": cap,
                              "color": color & 0xFFFFFF, "hi": hi & 0xFFFFFF,
                              "frame": frame & 0xFFFFFF,
                              "labelX": labelX, "labelY": labelY, "labelMaxW": labelMaxW,
                              "valX": valX, "valY": valY, "valMaxW": valMaxW,
                              "twoLineVal": two})

        # 状态 LED / 状态文字 / 右侧提示：tanks 之后、decoWells 之前
        sm = re.search(r"(?:new Tank\[0\]|\}),\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(-?\d+),\s*(\d+),\s*(\d+),\s*"
                       r"(?:new int\[\]\s*\{([^}]*)\}|new int\[0\]),\s*(CHIPS_\w+),\s*(\d+),\s*(\d+),",
                       block, re.S)
        ledX, ledY, statusX, statusY, hintRightX, hintY, statusMaxW = [int(sm.group(i)) for i in range(1, 8)]
        deco = ints(sm.group(8)) if sm.group(8) else []
        chips_name = sm.group(9)
        chipsX = int(sm.group(10)); chipsY = int(sm.group(11))

        chips = parse_chips(src, chips_name)

        # 按钮：new Button[] { ... }
        btns = []
        btn_m = re.search(r"new Button\[\]\s*\{(.*?)\}\s*,\s*(forgeGrid\(\)|null)", block, re.S)
        for bm2 in re.finditer(
                r'b\((\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*Icon\.(\w+),\s*Action\.(\w+),\s*(\d+),\s*"(\w+)"\)',
                btn_m.group(1)):
            btns.append({"x": int(bm2.group(1)), "y": int(bm2.group(2)),
                         "w": int(bm2.group(3)), "h": int(bm2.group(4)),
                         "icon": bm2.group(5), "action": bm2.group(6),
                         "arg": int(bm2.group(7)), "tip": bm2.group(8)})
        has_grid = btn_m.group(2) == "forgeGrid()"
        tail = block[btn_m.end():]
        gm = re.search(r",\s*(\d+),\s*(\d+),\s*(\d+),\s*(true|false)\s*\)", tail)
        gridX, gridY, gridPerRow, lightFin = int(gm.group(1)), int(gm.group(2)), int(gm.group(3)), gm.group(4) == "true"

        cells = []
        if has_grid:
            for i, (ico, tip) in enumerate(zip(
                    ["HELMET", "CHESTPLATE", "LEGGINGS", "BOOTS", "SWORD",
                     "PICKAXE", "AXE", "SHOVEL", "HOE"],
                    ["forge_helmet", "forge_chestplate", "forge_leggings",
                     "forge_boots", "forge_sword", "forge_pickaxe",
                     "forge_axe", "forge_shovel", "forge_hoe"])):
                cells.append({"x": 7 + (i % 3) * 18, "y": 30 + (i // 3) * 18, "w": 18, "h": 18,
                              "icon": ico, "action": "SELECT", "arg": i, "tip": tip})

        out[mid] = {"wells": wells, "bars": bars, "tanks": tanks,
                    "ledX": ledX, "ledY": ledY, "statusX": statusX, "statusY": statusY,
                    "hintRightX": hintRightX, "hintY": hintY, "statusMaxW": statusMaxW,
                    "decoWells": deco, "chips": chips, "chipsX": chipsX, "chipsY": chipsY,
                    "buttons": btns, "recipeCells": cells, "recipeGridX": gridX,
                    "recipeGridY": gridY, "recipeCellsPerRow": gridPerRow,
                    "lightFin": lightFin}
    return out


def parse_chips(src, name):
    m = re.search(r"private static final String\[\]\s+%s\s*=\s*\{([^}]*)\};" % name, src)
    return re.findall(r'"([^"]*)"', m.group(1))


def parse_fin_cols():
    s = open(GUI_ART, encoding="utf8").read()
    out = {}
    for m in re.finditer(r'put\("([a-z_]+)",', s):
        mid = m.group(1)
        start = m.start()
        end = s.find('put("', start + 5)
        if end < 0:
            end = len(s)
        seg = s[start:end]
        cols = re.findall(r'new int\[\]\s*\{([^}]*)\}\s*,\s*(true|false)\s*\)', seg)
        if cols:
            vals = [int(x.strip(), 16) & 0xFFFFFF for x in cols[-1][0].split(",")]
            out[mid] = {"cols": vals, "lightFin": cols[-1][1] == "true"}
    return out


def render_base(mid, fin_k, masks):
    panel = json.load(open(os.path.join(GP.WORK, mid, "panel.json"), encoding="utf8"))
    ops = panel["canvas"]["ops"]
    base_rgb = ((fin_k >> 16) & 0xFF, (fin_k >> 8) & 0xFF, fin_k & 0xFF)
    full = GP.render_ops(ops, (0, 0, 392, 256), base_rgb)
    img = full.crop((38, 8, 38 + 208, 8 + 240))
    dr = ImageDraw.Draw(img)
    for (mx, my, mw, mh) in masks:
        dr.rectangle([mx, my, mx + mw - 1, my + mh - 1], fill=base_rgb)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def main():
    masks = GP.parse_masks()
    icons = GP.parse_icons()
    specs = parse_specs()
    fins = parse_fin_cols()
    lang = json.load(open(LANG, encoding="utf8"))

    data = {"machines": {}, "icons": icons, "tips": {}, "items": {}}
    for icon, fname in FORGE_ICON_ITEMS.items():
        data["items"][icon] = base64.b64encode(
            open(os.path.join(ITEM_DIR, fname), "rb").read()).decode("ascii")
    for mid in MIDS:
        sp = specs[mid]
        sp["zh"] = ZH[mid]
        sp["fin"] = fins[mid]["cols"]   # [finK, finE, finD, finM, finL, finH]
        sp["lightFin"] = fins[mid]["lightFin"]
        sp["sim"] = SIM[mid]
        sp["base"] = render_base(mid, fins[mid]["cols"][0], masks[mid])
        tips = {}
        for b in sp["buttons"] + sp["recipeCells"]:
            k = "gui.unit_operations.endgame.btn." + b["tip"]
            tips[b["tip"]] = lang.get(k, b["tip"])
        data["tips"][mid] = tips
        data["machines"][mid] = sp

    html_js = JS.replace("__DATA__", json.dumps(data, ensure_ascii=False))
    out_path = os.path.join(HERE, "interactive.html")
    old = open(out_path, encoding="utf8").read() if os.path.exists(out_path) else None
    if old == html_js:
        print("unchanged:", out_path)
    else:
        with open(out_path, "w", encoding="utf8", newline="\n") as f:
            f.write(html_js)
        print("written:", out_path)
    # 总入口目录（预览/交互试玩-20261230）里的单文件副本，保持同步
    copy_to = os.path.join(os.path.dirname(HERE), "交互试玩-20261230", "终局奇观6台.html")
    if os.path.isdir(os.path.dirname(copy_to)):
        old_c = open(copy_to, encoding="utf8").read() if os.path.exists(copy_to) else None
        if old_c == html_js:
            print("unchanged:", copy_to)
        else:
            with open(copy_to, "w", encoding="utf8", newline="\n") as f:
                f.write(html_js)
            print("written:", copy_to)


JS = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>终局奇观 6 台 GUI · 交互模拟</title>
<style>
  *{box-sizing:border-box}
  body{margin:0;background:#0f1215;color:#e8e4d8;font-family:"Microsoft YaHei",system-ui,sans-serif}
  .wrap{max-width:1220px;margin:0 auto;padding:20px 18px 48px}
  h1{font-size:20px;margin:0 0 4px}
  .sub{color:#9aa3ab;font-size:12px;line-height:1.6;margin:0 0 12px}
  .tabs{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0 14px}
  .tab{background:#1c2630;border:1px solid #333b46;color:#d6dee6;padding:6px 12px;border-radius:4px;cursor:pointer;font-size:13px;user-select:none;transition:transform .04s}
  .tab:hover{border-color:#eea055;background:#243240}
  .tab:active{transform:translateY(1px)}
  .tab.on{background:#d6a75c;color:#0d1013;border-color:#733d1e;font-weight:bold}
  .ops{display:flex;gap:10px;flex-wrap:wrap;align-items:center;justify-content:space-between;background:#131a21;border:1px solid #2a323b;border-radius:5px;padding:7px 10px;margin:0 0 10px}
  .ops-main{font-size:11.5px;color:#aab4bd;line-height:1.7;flex:1;min-width:280px}
  .ops-main b{color:#ecc883}
  .ops-main span{color:#f0d9a8;background:#1c2630;border:1px solid #333b46;border-radius:3px;padding:0 4px;font-family:Consolas,monospace;font-size:11px}
  .ops-ctl{display:flex;gap:8px;align-items:center;flex-wrap:wrap;font-size:12px;color:#c8d0d8}
  .ops-ctl button{background:#1c2630;border:1px solid #333b46;color:#d6dee6;padding:4px 10px;border-radius:4px;cursor:pointer;font-size:12px}
  .ops-ctl button:hover{border-color:#eea055;background:#243240}
  .ops-ctl button:active{transform:translateY(1px)}
  .ops-ctl select{background:#1c2630;border:1px solid #333b46;color:#d6dee6;border-radius:3px;font-size:12px;padding:1px 3px}
  .ops-ctl label{cursor:pointer;user-select:none}
  .main{display:flex;gap:18px;flex-wrap:wrap;align-items:flex-start}
  .stage{position:relative}
  canvas{display:block;background:#0d1013;border:1px solid #333b46;border-radius:4px;image-rendering:pixelated;cursor:default}
  .tip{position:absolute;pointer-events:none;background:#100010;border:2px solid #28055a;box-shadow:0 0 0 1px #100010 inset;color:#fff;font-size:12px;line-height:1.35;padding:3px 7px;border-radius:0;white-space:nowrap;display:none;z-index:9;text-shadow:0 1px 0 #3f3f3f}
  .side{flex:1;min-width:300px;max-width:560px}
  .card{background:#161d25;border:1px solid #2a323b;border-radius:5px;padding:10px 12px;margin-bottom:10px}
  .card h2{font-size:13px;color:#d9a441;margin:0 0 6px}
  .kv{display:grid;grid-template-columns:96px 1fr;gap:3px 8px;font-size:12px}
  .kv .k{color:#8a97a3}
  .kv .v{color:#eee7c9}
  .log{height:240px;overflow:auto;font-family:Consolas,monospace;font-size:11.5px;line-height:1.55;background:#0d1013;border:1px solid #2a323b;border-radius:4px;padding:6px 8px}
  .log div{border-bottom:1px dashed #1c2630;padding:1px 0}
  .log .b{color:#eea055}.log .ok{color:#63c06c}.log .s{color:#8fd0d4}
  .demo{display:flex;flex-wrap:wrap;gap:6px}
  .demo button,.pal button{background:#1c2630;border:1px solid #333b46;color:#d6dee6;padding:4px 9px;border-radius:4px;cursor:pointer;font-size:12px}
  .demo button:hover,.pal button:hover{border-color:#eea055;background:#243240}
  .demo button:active,.pal button:active{transform:translateY(1px)}
  .pal{display:flex;flex-wrap:wrap;gap:5px;margin-top:6px}
  .hint{color:#8a97a3;font-size:11.5px;line-height:1.6;margin-top:6px}
  details{margin-top:8px}
  summary{cursor:pointer;color:#d9a441;font-size:12px}
  .proto{font-size:11.5px;color:#9aa3ab;line-height:1.65}
  code{font-family:Consolas,monospace;color:#eea055}
</style>
</head>
<body>
<div class="wrap">
  <h1>终局奇观 6 台 GUI · 交互模拟（2026-12-30）</h1>
  <p class="sub">与游戏内 <code>EndgameMachineScreen</code> 同一份坐标 / 图标 / 按钮协议：图标按钮与 3×3 配方格可点，输入/输出槽与背包槽按原版容器手感操作（左键 / 右键 / Shift+左键 / 1–9 / Q / 拖拽平分 / 双击收集），模拟运行/暂停/复位/自动/选档/取出成品。右侧日志打印浏览器内模拟的「点击 → 按钮 id → Menu.clickMenuButton → BE 动作」协议链路（真实服务端逻辑见 Java 源码）。</p>
  <div class="ops" id="opsbar">
    <div class="ops-main"><b>操作（模拟原版容器）</b>：<span>左键</span> 拿起 / 放下 / 同类合并 / 不同类交换（输出槽只出不进） · <span>右键</span> 拿半叠（向上取整）/ 放 1 个 · <span>Shift+左键</span> 快速移动（背包 ↔ 输入槽；输出槽取出进背包） · 悬停槽位按 <span>1–9</span> 与快捷栏交换/放入 · 悬停槽位按 <span>Q</span> 丢 1 个（<span>Shift+Q</span> 整叠） · 按住左键拖过多格<span>均分</span>（右键拖每格 1 个） · <span>双击</span> 收集同类 · 点击空白 / <span>Esc</span> 放回背包</div>
    <div class="ops-ctl">
      <button id="resetPageBtn" title="把当前机器的状态、背包、日志恢复为初始演示状态">重置本页</button>
      <label title="画布按整数倍缩放，保持像素清晰">缩放 <select id="zoomSel"><option value="auto">自适应</option><option value="2">x2</option><option value="3">x3</option><option value="4">x4</option></select></label>
      <label title="WebAudio 合成的轻量点击音（离线可用）"><input type="checkbox" id="sfxChk"> 点击音效</label>
    </div>
  </div>
  <div class="tabs" id="tabs"></div>
  <div class="main">
    <div class="stage">
      <canvas id="cv" width="624" height="720"></canvas>
      <div class="tip" id="tip"></div>
    </div>
    <div class="side">
      <div class="card">
        <h2>模拟状态</h2>
        <div class="kv" id="kv"></div>
      </div>
      <div class="card">
        <h2>演示工具（仅预览用，游戏里无这些按钮）</h2>
        <div class="demo">
          <button id="fillBtn">装填一组原料</button>
          <button id="giveOutBtn">往输出槽放 1 个成品</button>
          <button id="clearBtn">清空机器</button>
          <button id="clearLogBtn">清空日志</button>
        </div>
        <div class="hint">模拟物品池（点一下拿在鼠标上，再点输入槽/背包槽放下）：</div>
        <div class="pal" id="pal"></div>
      </div>
      <div class="card">
        <h2>协议日志（模拟）</h2>
        <div class="log" id="log"></div>
      </div>
      <details>
        <summary>按钮协议 / 配方组对照表</summary>
        <div class="proto" id="proto"></div>
      </details>
    </div>
  </div>
</div>
<script>
const DATA = __DATA__;
let SCALE = 3;
const W = 208, H = 240;
let zoomMode = 'auto', sfxOn = false, audioCtx = null;

// 颜色（与 EndgameMachineScreen 同字面量）
const INK='#0d1013', SCR_S='#0d1013', SCR_T='#1c2630', SCR_G='#4e9a5a', SCR_A='#d9a441',
      LASER_G='#63c06c', HOT2='#cf6230', HOT4='#eea055', ALARM='#b24a26',
      GRAPHITE_D='#545f6c', GRAPHITE_E='#333b46', GRAPHITE_L='#798695', CREAM='#eee7c9',
      AMBER_HI='#eea055', COPPER_L='#cf8353', COPPER_H='#e6a87a', COPPER_D='#733d1e',
      BRASS_L='#d6a75c', BRASS_H='#ecc883', FE='#4a86c8', FE_HI='#a8d2e2',
      HOT3='#e8853f', SCR_HI='#63c06c';

const ICON_COLORS = {'基岩合金锭':'#8a94a6','基岩合金头盔':'#9fb0c8','基岩合金胸甲':'#9fb0c8',
  '基岩合金护腿':'#9fb0c8','基岩合金靴子':'#9fb0c8','基岩合金剑':'#9fb0c8','基岩合金镐':'#9fb0c8',
  '基岩合金斧':'#9fb0c8','基岩合金锹':'#9fb0c8','基岩合金锄':'#9fb0c8','金锭':'#e8c34a','金块':'#e8c34a',
  '铁锭':'#c9ced6','铁块':'#c9ced6','基岩合金块':'#4a4f58','基岩粉':'#5d6470','人工基岩':'#3a3f47',
  '人工下界之星':'#e7d9a8','仿生龙息':'#b69cff','星核样本':'#c58fe8','原始样本':'#c58fe8',
  '虚空残液桶':'#7a4bd0','下界合金残骸':'#6b4a3a','下界合金碎片':'#6b4a3a','特种钢件':'#8fa3b8',
  '液态下界合金桶':'#d96a3a','基岩合金块（压缩）':'#5b6472','基岩合金块（解压）':'#8a94a6',
  '金块（压缩）':'#f0cf5a','金块（解压）':'#e8c34a','铁块（压缩）':'#d6dbe2','铁块（解压）':'#c9ced6'};
function itemColor(name){
  if (ICON_COLORS[name]) return ICON_COLORS[name];
  let h=0; for (const ch of name) h=(h*31+ch.codePointAt(0))>>>0;
  const r=120+(h%90), g=120+((h>>8)%90), b=120+((h>>16)%90);
  return `rgb(${r},${g},${b})`;
}

let cur = 'bedrock_forge';
let states = {};
let logs = [];
let carried = null;       // {name,count}
let mouse = {x:-1,y:-1,in:false};
let hoverSlot = null;     // {kind,index}
let hoverBtn = null;
let mouseDown = false;
let dragState = null;     // 原版拖放平分 {button, defs:[hs], start}
let lastPickup = null;    // 双击收集 {name, t}
let pressedKey = null;    // 画布按钮按下态（1px 下压）

function mkStack(name, count){ return {name, count}; }
function copyStack(s){ return s ? {name:s.name, count:s.count} : null; }
function sameItem(a,b){ return a && a.name===b.name; }

// ── 轻量点击音效（WebAudio，离线可用；默认关闭）──
function sfx(kind){
  if (!sfxOn) return;
  try {
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return;
    if (!audioCtx) audioCtx = new AC();
    if (audioCtx.state === 'suspended') audioCtx.resume();
    const t = audioCtx.currentTime;
    const o = audioCtx.createOscillator(), g = audioCtx.createGain();
    const freq = kind==='pick' ? 640 : kind==='place' ? 460 : kind==='deny' ? 150 : kind==='drop' ? 240 : 520;
    const dur = kind==='deny' ? 0.10 : 0.055;
    o.type = 'square'; o.frequency.setValueAtTime(freq, t);
    if (kind==='pick') o.frequency.setValueAtTime(freq*1.22, t+0.028);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(0.045, t+0.006);
    g.gain.exponentialRampToValueAtTime(0.0001, t+dur);
    o.connect(g); g.connect(audioCtx.destination);
    o.start(t); o.stop(t+dur+0.02);
  } catch(e) {}
}

function initState(mid){
  const sp = DATA.machines[mid];
  const sim = sp.sim;
  const sinSlots = sp.wells.inX.length, soutSlots = sp.wells.outX.length;
  const st = {mid, sel:-1, paused:false, progress:0, time:100, energy:96000, rpm:64,
              inv:[], inputs:new Array(sinSlots).fill(null), outputs:new Array(soutSlots).fill(null),
              tanks:[0,0,0,0,0], seq:0, flash:''};
  for (let i=0;i<36;i++) st.inv.push(null);
  if (mid==='aggregation_field') st.sel=-1;
  else if (mid==='molecular_reassembler') st.sel=0;
  else if (mid==='void_distillation_tower') st.sel=0;
  else if (mid==='bedrock_foundry') st.sel=0;
  else if (mid==='spatial_compressor') st.sel=2;
  else st.sel=1;
  // 预填一点演示内容
  const g = st.sel>=0 ? st.sel : 0;
  if (st.inputs.length>0) st.inputs[0] = mkStack(sim.inputs[g], 4);
  if (mid==='bedrock_forge') {
    st.inputs[1] = mkStack(sim.inputs[g], 4);
    st.inputs[2] = mkStack(sim.inputs[g], 2);
    if (st.outputs.length) st.outputs[0] = mkStack('基岩合金胸甲', 1);
  } else {
    if (st.outputs.length) st.outputs[0] = null;
  }
  if (mid==='spatial_compressor') st.outputs[0] = null;
  if (mid==='spatial_compressor') st.inputs[0] = mkStack('金锭', 16);
  if (mid==='bedrock_foundry') { st.tanks[0]=2400; st.tanks[1]=1800; st.tanks[2]=600; }
  if (mid==='aggregation_field') { st.tanks[0]=2200; st.tanks[3]=1400; }
  if (mid==='molecular_reassembler') { st.tanks[3]=3000; st.tanks[4]=1200; }
  if (mid==='void_distillation_tower') { st.tanks[0]=1500; }
  if (mid==='spatial_compressor') { st.tanks[0]=2000; }
  if (mid==='aggregation_field') st.progress=30;
  if (mid==='molecular_reassembler') st.progress=55;
  if (mid==='bedrock_forge') st.progress=35;
  if (mid==='bedrock_foundry') st.progress=70;
  if (mid==='spatial_compressor') st.progress=45;
  return st;
}

function state(){ return states[cur]; }
function spec(){ return DATA.machines[cur]; }
function groupCount(){ return spec().sim.groups.length; }
function groupOf(st){ return st.sel>=0 ? st.sel : 0; }
function groupName(st, i){ return spec().sim.groups[i]; }
function productOf(st){ return spec().sim.products[groupOf(st)]; }
function inputOf(st){ return spec().sim.inputs[groupOf(st)]; }

function hasInput(st){ return st.inputs.some(s => s && s.count>0); }
function hasOutput(st){ return st.outputs.some(s => s && s.count>0); }
function outputCanFit(st){
  const p = productOf(st);
  for (const s of st.outputs) {
    if (!s) return true;
    if (s.name===p && s.count<64) return true;
  }
  return false;
}
function computeStatus(st){
  if (st.paused) return {key:'PAUSED', text:'已暂停 · 手动暂停', running:false, led:SCR_A, ledHi:HOT4, reason:null};
  if (!hasInput(st)) return {key:'IDLE', text:'待机 · 缺料', running:false, led:SCR_A, ledHi:HOT4, reason:'缺料'};
  if (!outputCanFit(st) && st.progress>=st.time) return {key:'WAITING_OUTPUT', text:'已停机 · 输出满', running:false, led:SCR_A, ledHi:HOT4, reason:'输出满'};
  if (st.energy<=0) return {key:'PAUSED_FE', text:'已停机 · 缺电', running:false, led:SCR_A, ledHi:HOT4, reason:'缺电'};
  return {key:'RUNNING', text:'运行中', running:true, led:SCR_G, ledHi:LASER_G, reason:null};
}

function log(html, cls){
  const st = state();
  const now = new Date();
  const t = String(now.getHours()).padStart(2,'0')+':'+String(now.getMinutes()).padStart(2,'0')+':'+String(now.getSeconds()).padStart(2,'0');
  logs.unshift(`<div><span style="color:#5c6773">${t}</span> ${cls?`<span class="${cls}">${html}</span>`:html}</div>`);
  if (logs.length>200) logs.length=200;
  document.getElementById('log').innerHTML = logs.join('');
}

function pushItem(arr, name, count){
  let rem = count;
  for (let i=0;i<arr.length && rem>0;i++){
    if (arr[i] && arr[i].name===name && arr[i].count<64){
      const add = Math.min(64-arr[i].count, rem); arr[i].count+=add; rem-=add;
    }
  }
  for (let i=0;i<arr.length && rem>0;i++){
    if (!arr[i]){ const add=Math.min(64,rem); arr[i]=mkStack(name,add); rem-=add; }
  }
  return rem;
}

// ── 按钮协议 ────────────────────────────────────────────────────────────────
function btnEnabled(b, st){
  const groups = groupCount();
  switch(b.action){
    case 'EXTRACT': return hasOutput(st);
    case 'PREV': case 'NEXT': return groups>1;
    case 'SELECT': return b.arg>=0 && b.arg<groups;
    case 'SELECT_MODE': return groups>=6 && b.arg>=0 && b.arg<3;
    case 'SELECT_DIR': return groups>=6 && b.arg>=0 && b.arg<2;
    default: return true;
  }
}
function btnActive(b, st){
  const stt = computeStatus(st);
  switch(b.action){
    case 'RUN': return stt.running;
    case 'PAUSE': return !stt.running;
    case 'AUTO': return st.sel<0;
    case 'SELECT': return st.sel===b.arg;
    case 'SELECT_MODE': return st.sel>=0 && Math.floor(st.sel/2)===b.arg;
    case 'SELECT_DIR': return st.sel>=0 && (st.sel%2)===b.arg;
    case 'EXTRACT': return hasOutput(st);
    default: return false;
  }
}
function buttonIdFor(b, st){
  switch(b.action){
    case 'RUN': return 0; case 'PAUSE': return 1; case 'RESET': return 2;
    case 'AUTO': return 3; case 'PREV': return 4; case 'NEXT': return 5; case 'EXTRACT': return 6;
    case 'SELECT': return 10+b.arg;
    case 'SELECT_MODE': { const dir = st.sel>=0 ? st.sel%2 : 0; return 10 + b.arg*2 + dir; }
    case 'SELECT_DIR': { const mode = st.sel>=0 ? Math.floor(st.sel/2) : 0; return 10 + mode*2 + b.arg; }
  }
  return -1;
}
function applyButton(st, b, id){
  const sim = spec().sim;
  const groups = groupCount();
  const tip = DATA.tips[st.mid][b.tip] || b.tip;
  let effect = '';
  switch(b.action){
    case 'RUN':
      st.paused = false; effect = 'setManualPaused(false)：解除手动暂停，从原进度续跑'; break;
    case 'PAUSE':
      st.paused = true; effect = 'setManualPaused(true)：冻结推进与启动（保留进度/已扣输入）'; break;
    case 'RESET':
      st.progress = 0; st.paused = false; effect = 'resetEndgameBatch()：中止当前批次、清进度与当前配方、解除暂停'; break;
    case 'AUTO': {
      const prev = st.sel;
      st.sel = st.sel<0 ? 0 : -1;
      effect = `toggleAutoSelection()：${prev<0?'自动匹配 → 锁定第 0 档':'锁定第 '+prev+' 档 → 自动匹配'}`;
      break;
    }
    case 'PREV': {
      const prev = st.sel;
      st.sel = st.sel<0 ? groups-1 : (st.sel-1+groups)%groups;
      effect = `cycleRecipeGroup(-1)：${prev<0?'自动':groupName(st,prev)} → ${groupName(st,st.sel)}`; break;
    }
    case 'NEXT': {
      const prev = st.sel;
      st.sel = st.sel<0 ? 0 : (st.sel+1)%groups;
      effect = `cycleRecipeGroup(+1)：${prev<0?'自动':groupName(st,prev)} → ${groupName(st,st.sel)}`; break;
    }
    case 'EXTRACT': {
      let moved = 0;
      for (let i=0;i<st.outputs.length;i++){
        const s = st.outputs[i]; if (!s) continue;
        const rem = pushItem(st.inv, s.name, s.count);
        moved += s.count - rem;
        if (rem<=0) st.outputs[i]=null; else s.count=rem;
      }
      effect = `extractOutputsToPlayer(player)：输出槽 → 玩家背包 ${moved} 件`; break;
    }
    case 'SELECT': case 'SELECT_MODE': case 'SELECT_DIR': {
      let sel = id - 10;
      if (sel<0 || sel>=groups) { effect='越界拒绝'; break; }
      const prev = st.sel; st.sel = sel;
      effect = `selectRecipeGroup(${sel})：${prev<0?'自动':groupName(st,prev)} → ${groupName(st,sel)}`; break;
    }
  }
  log(`点击「${tip}」 → <span class="b">按钮 id=${id}</span> → <span class="s">clickMenuButton(${id})</span> → ${effect}`, 'ok');
}

// ── 绘制 ────────────────────────────────────────────────────────────────────
const imgCache = {};
const itemImgCache = {};
function loadImages(cb){
  let left = Object.keys(DATA.machines).length + Object.keys(DATA.items).length;
  const done = () => { if (--left===0) cb(); };
  for (const mid in DATA.machines){
    const img = new Image();
    img.onload = done;
    img.src = 'data:image/png;base64,' + DATA.machines[mid].base;
    imgCache[mid] = img;
  }
  for (const icon in DATA.items){
    const img = new Image();
    img.onload = done;
    img.src = 'data:image/png;base64,' + DATA.items[icon];
    itemImgCache[icon] = img;
  }
}
function rgb(n){ return '#' + (n & 0xFFFFFF).toString(16).padStart(6,'0'); }
function fill(ctx,x,y,w,h,col){ ctx.fillStyle=col; ctx.fillRect(x,y,w,h); }
function plate(ctx,x,y,w,h,fillC,edge,hi){
  fill(ctx,x,y,w,h,edge); fill(ctx,x+1,y+1,w-2,h-2,fillC); fill(ctx,x+1,y+1,w-2,1,hi);
}
function border(ctx,x,y,w,h,col){
  fill(ctx,x,y,w,1,col); fill(ctx,x,y+h-1,w,1,col); fill(ctx,x,y,1,h,col); fill(ctx,x+w-1,y,1,h,col);
}
function drawIcon(ctx,name,x,y,col){
  const pat = DATA.icons[name]; if (!pat) return;
  ctx.fillStyle = col;
  for (let r=0;r<pat.length;r++) for (let c=0;c<pat[r].length;c++)
    if (pat[r][c]==='#') ctx.fillRect(x+c, y+r, 1, 1);
}
function text(ctx,s,x,y,col,size,align,bold,maxW){
  if (!s) return;
  ctx.save();
  ctx.font = (bold?'bold ':'') + (size*1.06) + 'px "Microsoft YaHei", "Consolas", sans-serif';
  ctx.fillStyle = col; ctx.textBaseline='top';
  ctx.textAlign = align===1 ? 'center' : (align===2 ? 'right' : 'left');
  let str = s;
  if (maxW){
    while (str.length>1 && ctx.measureText(str).width > maxW) str = str.slice(0,-1);
  }
  ctx.fillText(str, x, y);
  ctx.restore();
}
function drawWell(ctx,x,y,fin){
  fill(ctx,x,y,18,18,rgb(fin[5])); fill(ctx,x,y,17,17,INK);
  fill(ctx,x+1,y+1,16,16,SCR_S); fill(ctx,x+2,y+2,14,14,SCR_T);
}
function drawItem(ctx,x,y,stack,hover){
  if (!stack) return;
  fill(ctx,x,y,16,16,itemColor(stack.name));
  fill(ctx,x,y,16,1,'rgba(255,255,255,0.35)');
  fill(ctx,x,y+15,16,1,'rgba(0,0,0,0.4)');
  ctx.save();
  ctx.font = 'bold 7px "Microsoft YaHei", sans-serif'; ctx.fillStyle='#0d1013';
  ctx.textAlign='center'; ctx.textBaseline='middle';
  ctx.fillText(stack.name.slice(0,2), x+8, y+8);
  ctx.restore();
  if (stack.count>1){
    ctx.save();
    ctx.font='bold 7px Consolas, monospace'; ctx.fillStyle='#fff'; ctx.strokeStyle='#000'; ctx.lineWidth=1.6;
    ctx.textAlign='right'; ctx.textBaseline='bottom';
    ctx.strokeText(String(stack.count), x+16, y+16);
    ctx.fillText(String(stack.count), x+16, y+16);
    ctx.restore();
  }
  if (hover) fill(ctx,x,y,16,16,'rgba(255,255,255,0.28)');
}

function drawCurrent(ctx, time){
  const mid = cur, sp = spec(), st = state();
  const fin = sp.fin, light = sp.lightFin;
  const textCol = light ? INK : CREAM;
  const subCol = light ? GRAPHITE_D : GRAPHITE_L;

  // 底图
  if (imgCache[mid]) { ctx.imageSmoothingEnabled=false; ctx.drawImage(imgCache[mid],0,0,W,H); }

  // 分组标签
  const lbl = {
    aggregation_field: [[7,23,'输入 4 槽'],[47,23,'输出 4 槽']],
    molecular_reassembler: [[7,23,'输入 4 槽'],[53,23,'输出 4 槽']],
    void_distillation_tower: [[7,23,'输入 4 槽'],[49,23,'输出 4 槽']],
    bedrock_foundry: [[7,23,'输入 3 槽'],[67,23,'输出 2 槽']],
    spatial_compressor: [[7,23,'输入 4 槽'],[67,23,'输出 1 槽'],[7,86,'4 入槽 · 可交互']],
    bedrock_forge: [[65,23,'输入 4 槽'],[103,23,'输出'],[112,50,'装备×1'],[111,55, (computeStatus(st).key==='WAITING_OUTPUT'?'已满':'可放')]]
  }[mid];
  for (const l of lbl) {
    if (mid==='spatial_compressor' && l[2]==='4 入槽 · 可交互') text(ctx, l[2], l[0], l[1], subCol, 5, 0);
    else text(ctx, l[2], l[0], l[1], textCol, 6, 0);
  }
  if (mid==='spatial_compressor'){
    const sel = st.sel>=0?st.sel:0; const mode=Math.floor(sel/2), dir=sel%2;
    const names=['基岩合金块','金块','铁块'];
    text(ctx, names[Math.max(0,Math.min(2,mode))], 67, 50, textCol, 4.5, 0);
    text(ctx, dir===1?'1 块 → 9 锭':'9 锭 → 1 块', 67, 56, subCol, 4.5, 0);
  }
  if (mid==='bedrock_forge'){
    const outFull = computeStatus(st).key==='WAITING_OUTPUT';
    fill(ctx,104,55,5,5,INK);
    fill(ctx,105,56,3,3,outFull?ALARM:SCR_G);
    fill(ctx,105,56,3,1,outFull?HOT2:LASER_G);
  }

  // 槽位井
  const w = sp.wells;
  for (let i=0;i<w.inX.length;i++) drawWell(ctx, w.inX[i], w.inY[i], fin);
  for (let i=0;i<w.outX.length;i++) drawWell(ctx, w.outX[i], w.outY[i], fin);
  for (let i=0;i+1<sp.decoWells.length;i+=2) drawWell(ctx, sp.decoWells[i], sp.decoWells[i+1], fin);

  // 罐
  for (const t of sp.tanks){
    const amount = st.tanks[t.src] || 0;
    const frac = Math.max(0, Math.min(1, amount/Math.max(1,t.cap)));
    const x=t.x, y=t.y, tw=t.w, th=t.h;
    fill(ctx,x-1,y-1,tw+2,th+2,rgb(t.frame)); fill(ctx,x,y,tw,th,SCR_S);
    for (const p of [25,50,75]) { const ty = y + th - 1 - Math.floor((th-2)*p/100); fill(ctx,x,ty,tw,1,SCR_T); }
    const fh = Math.round((th-2)*frac);
    if (fh>0){ fill(ctx,x+1,y+th-1-fh,tw-2,Math.min(fh,th-2),rgb(t.color)); fill(ctx,x+1,y+th-1-fh,tw-2,1,rgb(t.hi)); }
    const names = {0:'演示液',1:'演示液Ⅱ',2:'出液',3:'演示气',4:'演示气Ⅱ'};
    text(ctx, amount>0?names[t.src]:'空', t.labelX, t.labelY, textCol, 4.5, 1, false, t.labelMaxW);
    if (t.twoLineVal){
      text(ctx, String(amount), t.valX, t.valY, textCol, 4.5, 1, false, t.valMaxW);
      text(ctx, 'mB', t.valX, t.valY+7, subCol, 4, 1, false, t.valMaxW);
    } else {
      text(ctx, amount+'mB', t.valX, t.valY, textCol, 4.2, 1, false, t.valMaxW);
    }
  }

  // 读数条
  const stt = computeStatus(st);
  for (const b of sp.bars){
    const x=b.x, y=b.y, bw=b.w, bh=b.h;
    let frac=0, col=SCR_G, hi=LASER_G, label='', right='';
    if (b.kind===0){ frac=st.energy/128000; col=FE; hi=FE_HI; label='FE'; right=st.energy+'/128000'; }
    else if (b.kind===1){ frac=Math.min(1,Math.abs(st.rpm)/64); col=COPPER_L; hi=COPPER_H; label='应力'; right=Math.abs(st.rpm)+' RPM'; }
    else if (b.kind===2){ frac=st.progress/st.time; col=SCR_G; hi=LASER_G; label='进度'; right=st.progress+'/'+st.time+' '+Math.round(st.progress/st.time*100)+'%'; }
    else { frac=(stt.key!=='PAUSED_HEAT' && st.energy>0)?1:0; col=HOT3; hi=HOT4; label='高温'; right=stt.key==='PAUSED_HEAT'?'缺热':'满足'; }
    fill(ctx,x,y,bw,bh,INK); fill(ctx,x+1,y+1,bw-2,bh-2,SCR_S);
    const fw = Math.round((bw-2)*Math.max(0,Math.min(1,frac)));
    if (fw>0){ fill(ctx,x+1,y+1,fw,bh-2,col); fill(ctx,x+1,y+1,fw,1,hi); }
    const ty = y + Math.floor((bh-5)/2);
    text(ctx, label, x+3, ty, CREAM, 5, 0, false, (right? (bw-6)*0.55 : bw-6));
    if (right) text(ctx, right, x+bw-3, ty, CREAM, 5, 2, false, (bw-6)*0.45);
  }

  // 状态 LED + 状态行 + 提示
  fill(ctx, sp.ledX, sp.ledY, 5, 5, INK);
  fill(ctx, sp.ledX+1, sp.ledY+1, 3, 3, stt.led);
  fill(ctx, sp.ledX+1, sp.ledY+1, 3, 1, stt.ledHi);
  text(ctx, stt.text, sp.statusX, sp.statusY, textCol, 6, 0, false, sp.statusMaxW);
  if (sp.hintRightX>=0){
    const hint = stt.running ? `运行中 · 进度 ${Math.round(st.progress/st.time*100)}%`
                             : `进度 ${st.progress}/${st.time} · 冻结`;
    const maxW = Math.max(40, sp.hintRightX - (sp.statusX + sp.statusMaxW + 4));
    text(ctx, hint, sp.hintRightX, sp.hintY, subCol, 5, 2, false, maxW);
  }

  // chips
  {
    let gap = 2;
    const widths = sp.chips.map(c => Math.round(c.length*5*0.56) + 4 + (c.match(/[一-龥]/g)? (c.match(/[一-龥]/g).length*5*0.44):0));
    let total = widths.reduce((a,b)=>a+b,0) + gap*(sp.chips.length-1);
    if (total>194){ gap=1; total = widths.reduce((a,b)=>a+b,0) + gap*(sp.chips.length-1); }
    let cx = sp.chipsX, cy = sp.chipsY;
    for (let i=0;i<sp.chips.length;i++){
      const chip = sp.chips[i], cw = widths[i];
      const on = stt.reason && stt.reason===chip;
      if (on){
        fill(ctx,cx,cy,cw,7,INK); fill(ctx,cx+1,cy+1,cw-2,5,ALARM); fill(ctx,cx+1,cy+1,cw-2,1,HOT2);
        text(ctx, chip, cx+cw/2, cy+1, CREAM, 5, 1);
      } else if (light){
        fill(ctx,cx,cy,cw,7,rgb(fin[1])); fill(ctx,cx+1,cy+1,cw-2,5,rgb(fin[3]));
        text(ctx, chip, cx+cw/2, cy+1, INK, 5, 1);
      } else {
        fill(ctx,cx,cy,cw,7,GRAPHITE_D); fill(ctx,cx+1,cy+1,cw-2,5,GRAPHITE_E);
        text(ctx, chip, cx+cw/2, cy+1, CREAM, 5, 1);
      }
      cx += cw + gap;
    }
  }

  // 锻造台 3×3 配方格
  if (sp.recipeCells && sp.recipeCells.length){
    for (let ci=0; ci<sp.recipeCells.length; ci++){
      const c = sp.recipeCells[ci];
      const on = st.sel===c.arg;
      const pr = pressedKey === 'cell:'+ci;
      const oy = pr ? 1 : 0;
      const hov = !pr && c.x<=mouse.x && mouse.x<c.x+c.w && c.y<=mouse.y && mouse.y<c.y+c.h && mouse.in;
      const fillC = on ? BRASS_L : (hov ? rgb(fin[5]) : rgb(fin[4]));
      const edge = on ? COPPER_D : (hov ? AMBER_HI : rgb(fin[1]));
      const hiC = on ? BRASS_H : rgb(fin[5]);
      plate(ctx, c.x, c.y+oy, c.w, c.h, fillC, edge, hiC);
      if (pr) fill(ctx, c.x, c.y+1, c.w, c.h, 'rgba(0,0,0,0.16)');
      if (itemImgCache[c.icon]) {
        ctx.imageSmoothingEnabled = false;
        ctx.drawImage(itemImgCache[c.icon], c.x+1, c.y+1+oy, 16, 16);
      } else {
        drawIcon(ctx, c.icon, c.x+(c.w-11)/2, c.y+(c.h-11)/2+oy, INK);
      }
      if (on) border(ctx, c.x-1, c.y-1+oy, c.w+2, c.h+2, AMBER_HI);
    }
    const summary = (st.sel>=0 && st.sel<sp.recipeCells.length)
        ? DATA.tips[mid][sp.recipeCells[st.sel].tip]
        : (DATA.tips[mid]['auto'] || '自动匹配');
    text(ctx, summary, 7, 85, textCol, 5, 0, false, 54);
  }

  // 按钮行（只画图标；按下时 1px 下压 + 暗化）
  for (let bi=0; bi<sp.buttons.length; bi++){
    const b = sp.buttons[bi];
    const en = btnEnabled(b, st), act = en && btnActive(b, st);
    const pr = pressedKey === 'btn:'+bi;
    const oy = pr ? 1 : 0;
    const hov = en && !pr && mouse.in && b.x<=mouse.x && mouse.x<b.x+b.w && b.y<=mouse.y && mouse.y<b.y+b.h;
    let fillC, edge, hiC, ico;
    if (!en){ fillC=rgb(fin[1]); edge=rgb(fin[2]); hiC=rgb(fin[1]); ico=rgb(fin[4]); }
    else if (act){ fillC=BRASS_L; edge=COPPER_D; hiC=BRASS_H; ico=INK; }
    else { fillC=hov?rgb(fin[5]):rgb(fin[4]); edge=hov?AMBER_HI:rgb(fin[1]); hiC=rgb(fin[5]); ico=INK; }
    plate(ctx, b.x, b.y+oy, b.w, b.h, fillC, edge, hiC);
    if (pr) fill(ctx, b.x, b.y+1, b.w, b.h, 'rgba(0,0,0,0.16)');
    drawIcon(ctx, b.icon, b.x+(b.w-11)/2, b.y+(b.h-11)/2+oy, ico);
    if (hov) border(ctx, b.x-1, b.y-1, b.w+2, b.h+2, AMBER_HI);
    b._hover = hov;
  }

  // 物品槽（机器 + 玩家背包）：先画物品，再叠原版式白色半透明悬停高亮（空槽也高亮）
  const invBaseX = 16 + 7 + 1, invBaseY = 144 + 17 + 1;
  for (let i=0;i<w.inX.length;i++){
    const x=w.inX[i]+1, y=w.inY[i]+1;
    const hov = hoverSlot && hoverSlot.kind==='in' && hoverSlot.index===i;
    if (st.inputs[i]) drawItem(ctx, x, y, st.inputs[i], false);
    if (hov) fill(ctx, x, y, 16, 16, 'rgba(255,255,255,0.5)');
  }
  for (let i=0;i<w.outX.length;i++){
    const x=w.outX[i]+1, y=w.outY[i]+1;
    const hov = hoverSlot && hoverSlot.kind==='out' && hoverSlot.index===i;
    if (st.outputs[i]) drawItem(ctx, x, y, st.outputs[i], false);
    if (hov) fill(ctx, x, y, 16, 16, 'rgba(255,255,255,0.5)');
  }
  for (let i=0;i<36;i++){
    const col=i%9, row=Math.floor(i/9);
    const x = invBaseX + col*18, y = row<3 ? invBaseY + row*18 : (144 + 75 + 1);
    const hov = hoverSlot && hoverSlot.kind==='inv' && hoverSlot.index===i;
    if (st.inv[i]) drawItem(ctx, x, y, st.inv[i], false);
    if (hov) fill(ctx, x, y, 16, 16, 'rgba(255,255,255,0.5)');
  }
  // 鼠标携带
  if (carried && mouse.in){
    drawItem(ctx, Math.floor(mouse.x)-8, Math.floor(mouse.y)-8, carried, false);
  }
}

// ── 命中测试 / 交互 ──────────────────────────────────────────────────────────
function hitButton(st, x, y){
  const sp = spec();
  if (sp.recipeCells){
    for (const c of sp.recipeCells) if (x>=c.x && x<c.x+c.w && y>=c.y && y<c.y+c.h) return {type:'cell', b:c};
  }
  for (const b of sp.buttons) if (x>=b.x && x<b.x+b.w && y>=b.y && y<b.y+b.h) return {type:'btn', b};
  return null;
}
function hitSlot(st, x, y){
  const sp = spec(), w = sp.wells;
  for (let i=0;i<w.inX.length;i++) if (x>=w.inX[i] && x<w.inX[i]+18 && y>=w.inY[i] && y<w.inY[i]+18) return {kind:'in', index:i};
  for (let i=0;i<w.outX.length;i++) if (x>=w.outX[i] && x<w.outX[i]+18 && y>=w.outY[i] && y<w.outY[i]+18) return {kind:'out', index:i};
  const invBaseX = 16 + 7 + 1, invBaseY = 144 + 17 + 1;
  for (let i=0;i<36;i++){
    const col=i%9, row=Math.floor(i/9);
    const sx = invBaseX + col*18, sy = row<3 ? invBaseY + row*18 : (144 + 75 + 1);
    if (x>=sx-1 && x<sx+17 && y>=sy-1 && y<sy+17) return {kind:'inv', index:i};
  }
  return null;
}
function arrayOf(st, hs){ return hs.kind==='in'?st.inputs : (hs.kind==='out'?st.outputs : st.inv); }
function slotName(hs){ return hs.kind==='in'?'输入槽 '+(hs.index+1):(hs.kind==='out'?'输出槽 '+(hs.index+1):'背包槽 '+(hs.index+1)); }
function slotKey(hs){ return hs.kind+':'+hs.index; }
function allSlotDefs(sp){
  const out = [];
  for (let i=0;i<sp.wells.inX.length;i++) out.push({kind:'in', index:i});
  for (let i=0;i<sp.wells.outX.length;i++) out.push({kind:'out', index:i});
  for (let i=0;i<36;i++) out.push({kind:'inv', index:i});
  return out;
}
function slotAccepts(hs, stack){ return hs && hs.kind !== 'out'; }

// ── 原版容器交互（左键 / 右键 / Shift+左键 / 1–9 / Q / 拖拽平分 / 双击收集）──
function onSlotClick(st, hs, right, shift){
  if (!hs) return;
  if (shift){ quickMove(st, hs); return; }
  const arr = arrayOf(st, hs);
  let slot = arr[hs.index];
  if (slot && slot.count<=0){ arr[hs.index]=null; slot=null; }
  if (!carried){
    if (!slot) return;
    if (right && slot.count>1){
      const take = Math.ceil(slot.count/2);
      carried = mkStack(slot.name, take); slot.count -= take;
      log(`右键 ${slotName(hs)} → 拿起 ${carried.name}×${carried.count}（留 ${slot.count}）`,'s');
    } else {
      carried = slot; arr[hs.index] = null;
      log(`${right?'右键':'左键'} ${slotName(hs)} → 拿起 ${carried.name}×${carried.count}`,'s');
    }
    lastPickup = {name: carried.name, t: Date.now(), key: slotKey(hs)};
    sfx('pick');
    return;
  }
  // 双击收集：左键拿起后 300ms 内再左键同一槽（原版双击），把其它槽里的同类收进光标（最多 64）
  if (!right && lastPickup && lastPickup.key===slotKey(hs) && lastPickup.name===carried.name && Date.now()-lastPickup.t<300 && carried.count<64){
    let total = 0;
    for (const d of allSlotDefs(spec())){
      if (d.kind==='out') continue;
      if (d.kind===hs.kind && d.index===hs.index) continue;
      const a = arrayOf(st, d), s = a[d.index];
      if (s && s.name===carried.name && s.count>0){
        const take = Math.min(s.count, 64-carried.count);
        if (take>0){
          s.count -= take; carried.count += take; total += take;
          if (s.count<=0) a[d.index]=null;
          if (carried.count>=64) break;
        }
      }
    }
    lastPickup = null;
    if (total>0){ log(`双击收集 → ${carried.name} 共 ${carried.count}（本次收 ${total}）`,'s'); sfx('pick'); return; }
  }
  if (!slotAccepts(hs, carried)){
    log(`输出槽只出不进：拒绝放入 ${carried.name}`,''); sfx('deny'); return;
  }
  if (!slot || slot.count<=0){
    if (right){
      arr[hs.index] = mkStack(carried.name, 1); carried.count--;
      if (carried.count<=0) carried=null;
      log(`右键 ${slotName(hs)} → 放入 1 个 ${arr[hs.index].name}`,'s');
    } else {
      arr[hs.index] = carried; carried = null;
      log(`左键 ${slotName(hs)} → 放入 ${arr[hs.index].name}×${arr[hs.index].count}`,'s');
    }
    sfx('place');
    return;
  }
  if (slot.name===carried.name){
    const add = right ? 1 : Math.min(64-slot.count, carried.count);
    if (add>0){
      slot.count+=add; carried.count-=add;
      if (carried.count<=0) carried=null;
      log(`${right?'右键':'左键'}并入 ${slotName(hs)} → ${slot.name}×${slot.count}`,'s');
      sfx('place');
    } else if (right) sfx('deny');
    return;
  }
  // 不同物品：交换（仅非输出槽）
  arr[hs.index] = carried; carried = slot;
  log(`交换 ${slotName(hs)} ↔ 手中 ${arr[hs.index].name}`,'s');
  sfx('place');
}

/** Shift+左键：背包 ↔ 输入槽；输入槽 / 输出槽 → 背包。先合并同类，再填空槽。 */
function quickMove(st, hs){
  const sp = spec();
  const arr = arrayOf(st, hs);
  let slot = arr[hs.index];
  if (slot && slot.count<=0){ arr[hs.index]=null; slot=null; }
  if (!slot) return;
  const fromInv = hs.kind==='inv';
  const targets = [];
  if (fromInv){ for (let i=0;i<sp.wells.inX.length;i++) targets.push({kind:'in', index:i}); }
  else { for (let i=0;i<36;i++) targets.push({kind:'inv', index:i}); }
  let remaining = slot.count;
  for (let pass=0; pass<2 && remaining>0; pass++){
    for (const t of targets){
      if (remaining<=0) break;
      const ta = arrayOf(st, t), ts = ta[t.index];
      if (pass===0){
        if (ts && ts.name===slot.name && ts.count<64){
          const add = Math.min(64-ts.count, remaining); ts.count+=add; remaining-=add;
        }
      } else if (!ts || ts.count<=0){
        const add = Math.min(64, remaining); ta[t.index] = mkStack(slot.name, add); remaining-=add;
      }
    }
  }
  const moved = slot.count - remaining;
  if (moved<=0){ log(`${slotName(hs)}：Shift+左键无可用目标槽（${slot.name}）`,''); sfx('deny'); return; }
  if (remaining<=0) arr[hs.index]=null; else slot.count = remaining;
  log(`Shift+左键 ${slotName(hs)} → ${fromInv?'输入槽':'背包'} 快速移动 ${slot.name}×${moved}`,'s');
  sfx('place');
}

/** 悬停槽位按 1–9：与快捷栏对应槽交换 / 放入 / 合并。 */
function hotbarSwap(st, hs, n){
  const hi = 27 + n;
  if (hs.kind==='inv' && hs.index===hi) return;
  const da = arrayOf(st, hs);
  const ds = da[hs.index], hs0 = st.inv[hi];
  if (!hs0 || hs0.count<=0){
    if (!ds || ds.count<=0) return;
    st.inv[hi] = ds; da[hs.index] = null;
    log(`数字键 ${n+1} → ${slotName(hs)} 的物品移入快捷栏 ${n+1}`,'s'); sfx('place'); return;
  }
  if (!ds || ds.count<=0){
    if (!slotAccepts(hs, hs0)){ log(`数字键 ${n+1} → ${slotName(hs)} 拒放：${hs0.name}`,''); sfx('deny'); return; }
    da[hs.index] = hs0; st.inv[hi] = null;
    log(`数字键 ${n+1} → 快捷栏物品放入 ${slotName(hs)}`,'s'); sfx('place'); return;
  }
  if (ds.name===hs0.name){
    if (!slotAccepts(hs, hs0)){ sfx('deny'); return; }
    const add = Math.min(64-ds.count, hs0.count);
    if (add>0){
      ds.count+=add; hs0.count-=add; if (hs0.count<=0) st.inv[hi]=null;
      log(`数字键 ${n+1} → 并入 ${slotName(hs)}：${ds.name}×${ds.count}`,'s'); sfx('place');
    } else sfx('deny');
    return;
  }
  if (!slotAccepts(hs, hs0)){ log(`数字键 ${n+1} → ${slotName(hs)} 拒放：${hs0.name}`,''); sfx('deny'); return; }
  da[hs.index] = hs0; st.inv[hi] = ds;
  log(`数字键 ${n+1} ↔ ${slotName(hs)} 交换`,'s'); sfx('place');
}

/** 悬停槽位按 Q：丢弃 1 个；Shift+Q 丢弃整叠（演示里直接消失，可「重置本页」恢复）。 */
function dropSlot(st, hs, all){
  const arr = arrayOf(st, hs), s = arr[hs.index];
  if (!s || s.count<=0) return;
  const n = all ? s.count : 1;
  s.count -= n;
  if (s.count<=0) arr[hs.index] = null;
  log(`${all?'Shift+Q 丢弃整叠':'Q 丢弃'} ${slotName(hs)} → ${s.name}×${n}`,'');
  sfx('drop');
}

/** 拖拽分发：左键拖每格均分（余数从前往后 +1），右键拖每格 1 个。 */
function finishDrag(ds, button){
  const st = state();
  if (!carried) return;
  const valid = [];
  for (const d of ds.defs){
    if (!slotAccepts(d, carried)) continue;
    const a = arrayOf(st, d), s = a[d.index];
    if (s && s.count>0){
      if (s.name!==carried.name) continue;
      if (s.count>=64) continue;
    }
    valid.push(d);
  }
  if (!valid.length){ sfx('deny'); return; }
  const total = carried.count;
  let moved = 0;
  for (let i=0;i<valid.length && carried;i++){
    const d = valid[i], a = arrayOf(st, d), s0 = a[d.index];
    const want = button===0 ? Math.floor(total/valid.length) + (i < total%valid.length ? 1 : 0) : 1;
    const space = 64 - (s0 && s0.name===carried.name ? s0.count : 0);
    const add = Math.max(0, Math.min(want, space, carried.count));
    if (add<=0) continue;
    if (s0 && s0.name===carried.name) s0.count += add;
    else a[d.index] = mkStack(carried.name, add);
    carried.count -= add; moved += add;
    if (carried.count<=0) carried = null;
  }
  const an = valid.length && arrayOf(st, valid[0])[valid[0].index] ? arrayOf(st, valid[0])[valid[0].index].name : '';
  log(`${button===0?'左键拖拽均分':'右键拖拽'} ${valid.length} 格 → ${an ? an+' ' : ''}${moved} 件`,'s');
  sfx('place');
}

/** 取消携带：把光标物品放回背包（放不下的部分继续留在光标上）。 */
function returnCarried(){
  if (!carried) return;
  const st = state();
  const rem = pushItem(st.inv, carried.name, carried.count);
  const moved = carried.count - rem;
  if (moved>0) log(`取消携带 → 放回背包 ${carried.name}×${moved}`,'s');
  if (rem>0){ carried.count = rem; log(`背包已满：${carried.name}×${rem} 仍在光标上`,''); }
  else carried = null;
  sfx('drop');
}

function refreshSide(){
  const st = state(), sp = spec(), stt = computeStatus(st);
  const kv = document.getElementById('kv');
  const selTxt = st.sel<0 ? '自动匹配（全部配方）' : `第 ${st.sel} 档 · ${groupName(st,st.sel)}`;
  let outTxt = st.outputs.map((s,i)=> s?`[${i+1}] ${s.name}×${s.count}`:null).filter(Boolean).join('，') || '（空）';
  let inTxt = st.inputs.map((s,i)=> s?`[${i+1}] ${s.name}×${s.count}`:null).filter(Boolean).join('，') || '（空）';
  kv.innerHTML = `
    <div class="k">机器</div><div class="v">${sp.zh}（${st.mid}）</div>
    <div class="k">状态</div><div class="v">${stt.text} · LED ${stt.led===SCR_G?'绿':(stt.led===SCR_A?'琥珀':'红')}</div>
    <div class="k">选中档位</div><div class="v">${selTxt}</div>
    <div class="k">进度</div><div class="v">${st.progress}/${st.time}（${Math.round(st.progress/st.time*100)}%）</div>
    <div class="k">输入槽</div><div class="v">${inTxt}</div>
    <div class="k">输出槽</div><div class="v">${outTxt}</div>
    <div class="k">鼠标携带</div><div class="v">${carried?carried.name+'×'+carried.count:'（空）'}</div>`;
}

// ── 事件 ────────────────────────────────────────────────────────────────────
const cv = document.getElementById('cv');
const ctx = cv.getContext('2d');
const tipEl = document.getElementById('tip');

function toLogical(ev){
  const r = cv.getBoundingClientRect();
  return { x: (ev.clientX - r.left) / (r.width || 1) * W, y: (ev.clientY - r.top) / (r.height || 1) * H };
}
function updateHover(ev, p){
  const st = state();
  hoverSlot = hitSlot(st, p.x, p.y);
  hoverBtn = null;
  let tip = null;
  const hb = hitButton(st, p.x, p.y);
  if (hb){ hoverBtn = hb; const b = hb.b; tip = DATA.tips[cur][b.tip] || b.tip; }
  if (hoverSlot && !tip){
    const s = arrayOf(st, hoverSlot)[hoverSlot.index];
    if (s) tip = `${s.name} × ${s.count}`;
  }
  if (tip){
    tipEl.textContent = tip; tipEl.style.display='block';
    tipEl.style.left = Math.min(cv.clientWidth - 4, ev.clientX - cv.getBoundingClientRect().left + 12) + 'px';
    tipEl.style.top = (ev.clientY - cv.getBoundingClientRect().top + 12) + 'px';
  } else tipEl.style.display='none';
  cv.style.cursor = (hoverSlot || (hb && btnEnabled(hb.b, st))) ? 'pointer' : 'default';
}
cv.addEventListener('mousemove', ev => {
  const p = toLogical(ev); mouse.x=p.x; mouse.y=p.y; mouse.in=true;
  updateHover(ev, p);
  if (dragState){
    const hs = hitSlot(state(), p.x, p.y);
    if (hs && !dragState.defs.some(d => slotKey(d)===slotKey(hs))) dragState.defs.push(hs);
  }
});
cv.addEventListener('mouseleave', () => {
  mouse.in=false; hoverSlot=null; hoverBtn=null; tipEl.style.display='none';
  mouseDown=false; pressedKey=null;
});
cv.addEventListener('contextmenu', ev => ev.preventDefault());
cv.addEventListener('mousedown', ev => {
  if (ev.button!==0 && ev.button!==2) return;
  const p = toLogical(ev), st = state(), sp = spec();
  mouseDown = true;
  if (ev.button===0){
    const hb = hitButton(st, p.x, p.y);
    if (hb){
      const b = hb.b;
      if (btnEnabled(b, st)){
        pressedKey = (hb.type==='cell' ? 'cell:'+sp.recipeCells.indexOf(b) : 'btn:'+sp.buttons.indexOf(b));
        const id = buttonIdFor(b, st);
        if (id>=0) applyButton(st, b, id);
        sfx('click');
      } else {
        log(`点击「${DATA.tips[cur][b.tip]||b.tip}」→ 禁用态：吃掉点击，不发送按钮包`, '');
        sfx('deny');
      }
      refreshSide(); return;
    }
  }
  const hs = hitSlot(st, p.x, p.y);
  if (hs){
    ev.preventDefault();
    if (ev.button===0 && ev.shiftKey){ quickMove(st, hs); refreshSide(); return; }
    if (!carried){ onSlotClick(st, hs, ev.button===2, false); refreshSide(); return; }
    // 光标有物品：先记下起点，松开时决定「单击放置」或「拖拽分发」
    dragState = { button: ev.button, defs: [hs], start: hs };
    return;
  }
  if (carried){ returnCarried(); refreshSide(); }
});
window.addEventListener('mouseup', ev => {
  mouseDown = false; pressedKey = null;
  if (dragState){
    const ds = dragState; dragState = null;
    const st = state();
    if (carried && ds.defs.length >= 2){
      finishDrag(ds, ds.button);
    } else if (carried){
      let target = ds.start;
      if (ev && typeof ev.clientX === 'number'){
        const p = toLogical(ev);
        const hs = hitSlot(st, p.x, p.y);
        if (hs) target = hs;
      }
      onSlotClick(st, target, ds.button===2, false);
    }
    refreshSide();
  }
});
window.addEventListener('keydown', ev => {
  if (ev.key === 'Escape'){
    if (carried){ returnCarried(); refreshSide(); ev.preventDefault(); }
    return;
  }
  if (!hoverSlot || !mouse.in) return;
  if (/^[1-9]$/.test(ev.key)){
    ev.preventDefault();
    hotbarSwap(state(), hoverSlot, parseInt(ev.key, 10) - 1);
    refreshSide();
  } else if (ev.key === 'q' || ev.key === 'Q'){
    ev.preventDefault();
    dropSlot(state(), hoverSlot, ev.shiftKey);
    refreshSide();
  }
});

function computeScale(){
  if (zoomMode!=='auto') return parseInt(zoomMode, 10) || 3;
  const winW = (typeof window!=='undefined' && window.innerWidth) || 1280;
  const sideW = winW >= 1000 ? 340 : 0;
  const avail = Math.min(1284, winW - 44) - sideW;
  return Math.max(1, Math.min(3, Math.floor(avail / W)));
}
function applyCanvasSize(){
  SCALE = computeScale();
  cv.width = W * SCALE; cv.height = H * SCALE;
  cv.style.width = (W * SCALE) + 'px';
  cv.style.height = (H * SCALE) + 'px';
  cv.style.imageRendering = 'pixelated';
}
function switchTo(mid){
  if (!DATA.machines[mid]) return;
  cur = mid;
  carried=null; hoverSlot=null; hoverBtn=null; dragState=null; pressedKey=null; mouseDown=false; lastPickup=null;
  document.querySelectorAll('.tab').forEach(x=>x.classList.toggle('on', x.dataset.mid===mid));
  logs=[]; document.getElementById('log').innerHTML='';
  applyCanvasSize(); buildProto(); refreshSide();
}
function resetCurrent(){
  carried=null; dragState=null; hoverSlot=null; hoverBtn=null; pressedKey=null; mouseDown=false; lastPickup=null;
  states[cur] = initState(cur);
  logs=[]; document.getElementById('log').innerHTML='';
  log(`重置本页：${spec().zh} 回到初始演示状态`,'s');
  buildProto(); refreshSide(); sfx('drop');
}
function wireToolbar(){
  const rb = document.getElementById('resetPageBtn');
  if (rb) rb.onclick = () => resetCurrent();
  const zs = document.getElementById('zoomSel');
  if (zs){
    zoomMode = zs.value || 'auto';
    zs.onchange = () => { zoomMode = zs.value || 'auto'; applyCanvasSize(); };
  }
  const sc = document.getElementById('sfxChk');
  if (sc){
    sfxOn = !!sc.checked;
    sc.onchange = () => { sfxOn = !!sc.checked; if (sfxOn) sfx('click'); };
  }
  window.addEventListener('resize', () => { if (zoomMode==='auto') applyCanvasSize(); });
}

function buildTabs(){
  const box = document.getElementById('tabs');
  box.innerHTML = '';
  for (const mid of Object.keys(DATA.machines)){
    const b = document.createElement('div');
    b.className = 'tab' + (mid===cur?' on':'');
    b.dataset.mid = mid;
    b.textContent = DATA.machines[mid].zh;
    b.onclick = () => switchTo(mid);
    box.appendChild(b);
  }
}

function buildPalette(){
  const pal = document.getElementById('pal');
  const names = ['基岩合金锭','金锭','铁锭','基岩粉','下界合金残骸','特种钢件','星核样本','演示物品'];
  pal.innerHTML = '';
  for (const n of names){
    const b = document.createElement('button');
    b.textContent = n;
    b.onclick = () => { if (carried) returnCarried(); carried = mkStack(n, 8); log(`演示物品：拿起 ${n}×8`,'s'); sfx('pick'); refreshSide(); };
    pal.appendChild(b);
  }
}

function buildProto(){
  const sp = spec(), sim = sp.sim;
  let rows = '<table style="border-collapse:collapse;margin-top:4px" border="1">';
  rows += '<tr><th>档位</th><th>配方组</th><th>模拟产物</th></tr>';
  sim.groups.forEach((g,i)=>{
    rows += `<tr><td>${i}${i===sp.sim.groups.length-1?'':'..'}</td><td>${g}</td><td>${sim.products[i]}</td></tr>`;
  });
  rows += '</table>';
  rows += `<p>按钮 id：运行 0 · 暂停 1 · 复位 2 · 自动 3 · 上一档 4 · 下一档 5 · 取出成品 6 · 选档 10+档位（空间压缩 = 10+模式×2+方向）。</p>`;
  document.getElementById('proto').innerHTML = rows;
}

document.getElementById('fillBtn').onclick = () => {
  const st = state(), sp = spec();
  const n = inputOf(st);
  for (let i=0;i<st.inputs.length;i++) pushItem(st.inputs, n, 4);
  log(`演示：装填 ${n} ×${4*st.inputs.length} 到输入槽`, 's');
  sfx('click'); refreshSide();
};
document.getElementById('giveOutBtn').onclick = () => {
  const st = state();
  const p = productOf(st);
  const rem = pushItem(st.outputs, p, 1);
  log(rem===0 ? `演示：往输出槽放入 ${p}×1` : `演示：输出槽已满，放不下 ${p}`, rem===0?'s':'');
  refreshSide();
};
document.getElementById('clearBtn').onclick = () => {
  const st = state();
  st.inputs.fill(null); st.outputs.fill(null); st.progress=0; st.paused=false;
  log('演示：清空机器输入/输出、进度清零、解除暂停','s'); refreshSide();
};
document.getElementById('clearLogBtn').onclick = () => { logs=[]; document.getElementById('log').innerHTML=''; };

// ── 主循环 ──────────────────────────────────────────────────────────────────
let lastT = performance.now();
function tick(now){
  const dt = Math.min(0.2, (now - lastT)/1000); lastT = now;
  const st = state();
  const stt = computeStatus(st);
  if (cur && stt.running){
    st.progress += dt * 22; // 100 进度约 4.5 秒跑完
    if (st.progress >= st.time){
      if (outputCanFit(st)){
        // 消耗 1 个输入
        for (let i=0;i<st.inputs.length;i++){
          const s = st.inputs[i];
          if (s && s.count>0){ s.count--; if (s.count<=0) st.inputs[i]=null; break; }
        }
        pushItem(st.outputs, productOf(st), 1);
        st.energy = Math.max(0, st.energy - 640);
        st.progress = 0;
        log(`模拟加工完成：消耗 1 个 ${inputOf(st)} → 产出 ${productOf(st)}×1 进入输出槽`,'ok');
      } else {
        st.progress = st.time;
        log('模拟：输出槽已满 → 状态 WAITING_OUTPUT（冻结，不消耗输入）','');
      }
    }
  }
  scheduleDraw(now);
  if (Math.floor(now/200) !== Math.floor((now-dt*1000)/200)) refreshSide();
  requestAnimationFrame(tick);
}
let drawScheduled = false;
function scheduleDraw(now){
  if (drawScheduled) return; drawScheduled = true;
  requestAnimationFrame(() => {
    drawScheduled = false;
    ctx.setTransform(SCALE,0,0,SCALE,0,0);
    drawCurrent(ctx, now);
  });
}

wireToolbar();
for (const mid of Object.keys(DATA.machines)) states[mid] = initState(mid);
buildTabs(); buildPalette(); buildProto(); refreshSide(); applyCanvasSize();
loadImages(() => { requestAnimationFrame(tick); });

if (typeof window !== 'undefined') {
  window.__sim = {
    DATA: DATA, states: states, initState: initState, switchTo: switchTo,
    resetCurrent: resetCurrent, applyCanvasSize: applyCanvasSize,
    setZoom: m => { zoomMode = m; applyCanvasSize(); },
    get cur() { return cur; },
    get carried() { return carried; },
    set carried(v) { carried = v; },
    get hoverSlot() { return hoverSlot; },
    get scale() { return SCALE; },
    spec: spec, state: state,
    defs: () => allSlotDefs(spec()),
    hitSlotAt: (x, y) => { const hs = hitSlot(state(), x, y); if (hs) hoverSlot = hs; return hs; },
    clickSlot: (hs, right, shift) => { onSlotClick(state(), hs, !!right, !!shift); refreshSide(); },
    quickMove: hs => { quickMove(state(), hs); refreshSide(); },
    keyAt: (key, shift) => {
      if (!hoverSlot) return;
      if (/^[1-9]$/.test(key)) hotbarSwap(state(), hoverSlot, parseInt(key, 10) - 1);
      else if (key === 'q' || key === 'Q') dropSlot(state(), hoverSlot, !!shift);
      refreshSide();
    },
    returnCarried: () => { returnCarried(); refreshSide(); },
    finishDrag: (ds, button) => { finishDrag(ds, button); refreshSide(); },
    refreshSide: refreshSide,
  };
}
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
芯片链写实重制 · 面向用户的 HTML 3D 预览生成器（F6）
=====================================================

输出：预览/芯片链-写实重制/index.html
自包含单文件：全部贴图 base64 内嵌、CSS/JS 内联；
Three.js r128 + OrbitControls 从 unpkg 引入（与 gen_chip_chain_preview3d.py 同口径）。

本脚本**不改**旧预览：旧的 gen_chip_chain_preview3d.py 仍然独立可跑。
两者共用 _b64_image / tex_file 这套 base64 工具，画风与 three.js 版本一致。

跑法： cd 工具 && python gen_chip_chain_preview_full.py
"""

import base64
import html
import io
import json
import os
import re
import sys
import zipfile

from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
MODEL_BLOCK = os.path.join(ASSETS, "models", "block")
LANG_FILE = os.path.join(ASSETS, "lang", "zh_cn.json")
OUT_DIR = os.path.join(ROOT, "预览", "芯片链-写实重制")
OUT = os.path.join(OUT_DIR, "index.html")
TEMPLATE_FILE = os.path.join(HERE, "chip_chain_preview_full_template.html")

MC_JAR = os.environ.get(
    "MC_CLIENT_JAR",
    os.path.join(os.path.expanduser("~"), ".gradle", "caches", "neoformruntime",
                 "artifacts", "minecraft_1.21.1_client.jar"),
)
CREATE_JAR = os.path.join(ROOT, "libs", "create-1.21.1-6.0.10.jar")

# 复用旧生成器的贴图工具（旧脚本 import 时不会跑 main）。
sys.path.insert(0, HERE)
import gen_chip_chain_preview3d as old  # noqa: E402


# ────────────────────────────────────────────────────────────────────────────
# 贴图
# ────────────────────────────────────────────────────────────────────────────

ITEM_B64 = {}
FLUID_B64 = {}
VANILLA_B64 = {}


def png_b64(im):
    return old._b64_image(im)


def crop_first_frame(im):
    """流体的 animated still 是 16×N 竖条；预览只要第一帧。"""
    if im.height > 16:
        im = im.crop((0, 0, 16, 16))
    return im


def item_b64(iid):
    """assets/unit_operations/textures/item/<iid>.png → data URI；没有返回 None。"""
    if iid in ITEM_B64:
        return ITEM_B64[iid]
    path = os.path.join(ASSETS, "textures", "item", iid + ".png")
    if os.path.exists(path):
        ITEM_B64[iid] = old.tex_file("textures/item/%s.png" % iid)
    else:
        ITEM_B64[iid] = None
    return ITEM_B64[iid]


def fluid_b64(name):
    if name in FLUID_B64:
        return FLUID_B64[name]
    src = None
    if name == "water":
        src = ("jar", "assets/minecraft/textures/block/water_still.png")
    else:
        local = os.path.join(ASSETS, "textures", "block", "%s_still.png" % name)
        if os.path.exists(local):
            src = ("file", local)
    if src is None:
        FLUID_B64[name] = None
        return None
    kind, path = src
    if kind == "jar":
        with zipfile.ZipFile(MC_JAR) as z:
            im = Image.open(io.BytesIO(z.read(path))).convert("RGBA")
    else:
        im = Image.open(path).convert("RGBA")
    FLUID_B64[name] = png_b64(crop_first_frame(im))
    return FLUID_B64[name]


def vanilla_b64(name):
    """原版物品 / 方块贴图（只有手搓链和流程图用得到）。"""
    if name in VANILLA_B64:
        return VANILLA_B64[name]
    candidates = [
        "assets/minecraft/textures/item/%s.png" % name,
        "assets/minecraft/textures/block/%s.png" % name,
        "assets/minecraft/textures/block/%s_side.png" % name,
    ]
    with zipfile.ZipFile(MC_JAR) as z:
        for path in candidates:
            try:
                data = z.read(path)
            except KeyError:
                continue
            im = Image.open(io.BytesIO(data)).convert("RGBA")
            VANILLA_B64[name] = png_b64(im)
            return VANILLA_B64[name]
    VANILLA_B64[name] = None
    return None


def icon_b64(token):
    """
    token 三种写法：
      - 物品 id（不带前缀）→ unit_operations 物品贴图
      - "mc:quartz"        → 原版贴图
      - "fluid:water"      → 流体第一帧
    """
    if token.startswith("mc:"):
        return vanilla_b64(token[3:])
    if token.startswith("fluid:"):
        return fluid_b64(token[6:])
    return item_b64(token)


def img_tag(token, size=20, cls="", alt=""):
    src = icon_b64(token)
    if not src:
        return '<span class="icon-missing" title="缺少贴图：%s"></span>' % html.escape(token)
    cls_attr = ' class="%s"' % cls if cls else ""
    return ('<img src="%s" alt="%s" width="%d" height="%d"%s>'
            % (src, alt, size, size, cls_attr))


# ────────────────────────────────────────────────────────────────────────────
# 模型
# ────────────────────────────────────────────────────────────────────────────

def atlas_of(model_json):
    for value in (model_json.get("textures") or {}).values():
        if "upstream_station_parts" in value:
            return "up"
        if "frontend_station_parts" in value:
            return "front"
        if "mask_station_parts" in value:
            return "mask"
        if "backend_station_parts" in value:
            return "back"
        if "furnace_controller_parts" in value:
            return "furnace_controller"
        if "fab_station_parts" in value:
            return "fab"
        if "process_station_parts" in value:
            return "proc"
        # 两台竖炉的结构件：4 件新件各自一张独立贴图，复用件仍走光刻机图集。
        if "block/heating_coil" in value:
            return "heating_coil"
        if "block/crucible" in value:
            return "crucible"
        if "block/pull_chamber" in value:
            return "pull_chamber"
        if "block/top_cap" in value:
            return "top_cap"
        # 2026-11-22：重工业耐火炉 7 件各一张独立贴图
        for _part in ("firebrick_base", "firebrick_wall", "iron_post", "iron_beam",
                      "heat_window", "exhaust_stack", "winch_cap"):
            if "block/" + _part in value:
                return _part
        # 2026-11-22：直拉炉独立石墨/钢/云母套件 5 件各一张独立贴图
        for _part in ("graphite_base", "steel_post", "steel_beam", "mica_window",
                      "crystal_heater"):
            if "block/" + _part in value:
                return _part
        # 2026-11-22：直拉炉封闭钢塔外壳（整格钢壳板）
        if "block/steel_shell" in value:
            return "steel_shell"
        if "lithography_parts" in value:
            return "litho"
    return "fab"


def slim_model(path):
    """只留预览真正要用的东西：元素名 / 包围盒 / 每面 UV / 图集。

    2026-11-22：``station_shaft.json`` 是 Create 传动轴，两张贴图
    （``create:block/axis`` 轴向面 / ``axis_top`` 端面）⇒ 单模型两个材质槽：
    ``atlas="shaft"``、``atlas_end="shaft_end"``，模板按 east/west 面选端面贴图。
    """
    with open(path, encoding="utf-8") as fp:
        data = json.load(fp)
    elements = []
    for element in data.get("elements") or []:
        faces = {}
        tex = None
        for face, face_data in (element.get("faces") or {}).items():
            faces[face] = {"uv": face_data.get("uv", [0, 0, 16, 16])}
            if face_data.get("texture"):
                tex = face_data.get("texture").lstrip("#")
        item = {
            "name": element.get("name", ""),
            "from": element["from"],
            "to": element["to"],
            "faces": faces,
        }
        if tex:
            item["tex"] = tex
        elements.append(item)
    atlas = atlas_of(data)
    out = {"atlas": atlas, "elements": elements}
    if os.path.basename(path) == "station_shaft.json":
        out["atlas"] = "shaft"
        out["atlas_end"] = "shaft_end"
    return out


# 19 站本体
STATION_BLOCKS = [
    "arc_furnace", "zone_refiner", "crystal_puller", "wafer_saw", "polisher",
    "clean_station", "furnace_station", "spin_coater", "develop_station",
    "etch_station", "strip_station", "inspect_station", "mask_writer",
    "sputter_station", "pellicle_station", "die_attacher", "wire_bonder",
    "package_station", "tester",
]

# 17 站统一运动件 + 两台保留旧单方块（区域熔炼 / 直拉占位）
MOTION_MODELS = [
    "arc_furnace_motion", "crystal_puller_motion", "wafer_saw_motion",
    "polisher_motion", "clean_station_motion", "furnace_station_motion",
    "spin_coater_motion", "develop_station_motion", "etch_station_motion",
    "strip_station_motion", "inspect_station_motion", "mask_writer_motion",
    "sputter_station_motion", "pellicle_station_motion",
    "die_attacher_motion", "wire_bonder_motion", "package_station_motion",
    "tester_motion", "zone_refiner_motion",
]

# 既有光刻机的拼装件（都在 lithography_parts 图集里）
LITHO_PARTS = [
    "plinth", "wafer_stage", "lens_barrel", "source_chamber",
    "control_panel", "fe_port",
]

# 两台竖炉的结构件（2026-11-22 换重工业耐火炉 7 件 + 直拉炉独立套件 5 件
# + 既有炉体 4 件；plinth 仍留在 LITHO_PARTS，只给光刻机用）
FURNACE_PARTS = [
    "firebrick_base", "firebrick_wall", "iron_post", "iron_beam",
    "heat_window", "exhaust_stack", "winch_cap",
    "graphite_base", "steel_post", "steel_beam", "mica_window", "crystal_heater",
    "steel_shell",
    "heating_coil", "crucible", "pull_chamber", "top_cap",
    # 2026-11-22：基座 (0,0,0) 的 FE 底座端子（结构格，随 cells 画）
    "furnace_power_port",
    # 2026-11-22：基座 (4,0,0)/(2,0,0) 的应力端口（结构格，随 cells 画；
    # 模型仍要加载进 MODELS，但不再走 extras）
    "furnace_stress_port",
]


def build_models():
    out = {}
    for name in STATION_BLOCKS + MOTION_MODELS + LITHO_PARTS + FURNACE_PARTS + [
            "station_shaft"]:
        path = os.path.join(MODEL_BLOCK, name + ".json")
        if os.path.exists(path):
            out[name] = slim_model(path)
    return out


# ────────────────────────────────────────────────────────────────────────────
# 站点数据（中文名 / 动力 / 动画 / 输入输出 / 刻数）
# ────────────────────────────────────────────────────────────────────────────

# 2026-11-22：每站动力端口侧别（与 Java StationKind.PortSide 完全同表）。
PORT_SIDE = {
    "arc_furnace": "LEFT", "wafer_saw": "BACK", "polisher": "RIGHT",
    "clean_station": "BACK", "furnace_station": "BACK",
    "spin_coater": "LEFT", "develop_station": "RIGHT", "etch_station": "RIGHT",
    "strip_station": "LEFT", "inspect_station": "BACK", "mask_writer": "RIGHT",
    "sputter_station": "LEFT", "pellicle_station": "BACK",
    "die_attacher": "LEFT", "wire_bonder": "BACK", "package_station": "RIGHT",
    "tester": "RIGHT",
    # 2026-11-22：两台竖炉的应力端口改到基座结构格，控制器不再有侧轴 ⇒ None，
    # 预览的站点卡片不为它们画中心传动轴（轴由基座端口承担）。
    "zone_refiner": None, "crystal_puller": None,
}


def st(key, cn, block, power, anim, ticks, inp, out, fluid="—",
       motion=None, out_item=None, note="", existing=False):
    if motion is None:
        motion = [] if block == "__litho__" else [block + "_motion"]
    return {
        "key": key,
        "cn": cn,
        "block": block,
        "power": power,          # KINETIC / ENERGY / HYBRID（两台竖炉）
        "anim": anim,
        "ticks": ticks,
        "input": inp,
        "output": out,
        "fluid": fluid,
        "motion": motion,
        "out_item": out_item,
        "note": note,
        "existing": existing,
        # 端口侧别（预览里 station_shaft 绕 Y 的附加旋转；None = 不画控制器侧轴）。
        "side": PORT_SIDE.get(block, "LEFT"),
    }


UPSTREAM = [
    st("arc", "电弧炉", "arc_furnace", "ENERGY", "ARC", 120,
       "石英×2 + 煤", "冶金硅锭", out_item="silicon_ingot",
       note="石英被碳还原成冶金硅；炉次短，是整条线的入口。"),
    st("zone", "区域熔炼炉", "zone_refiner", "HYBRID", "ZONE", 720,
       "冶金硅锭", "高纯多晶硅锭（斧切端后）", out_item="purified_silicon_ingot",
       note="FE 加热 + 轴驱动：应力接基座 (4,0,0) 的 furnace_stress_port 正面铜色 4×4 轴孔，FE 接基座 (0,0,0) 的 furnace_power_port 正面蓝色端子板，两路都在底盘；轴带熔区环沿横管 x=1..4 往返走 3 个道次，缺轴或缺电都停。走完环停在控制器端，必须用斧切端头才出产物。"),
    st("crystal", "直拉单晶炉", "crystal_puller", "HYBRID", "PULL", 400,
       "高纯多晶硅锭 + 籽晶（可补料）", "单晶硅锭（+ 籽晶副产）",
       out_item="monocrystal_silicon_ingot",
       note="FE 加热 + 轴驱动：应力接基座 (2,0,0) 的 furnace_stress_port 正面铜色 4×4 轴孔，FE 接基座 (0,0,0) 的 furnace_power_port 正面蓝色端子板，两路都在底盘，绞盘把籽晶杆旋转上提，缺一即停；晶体长到 100 后右键提拉腔收获，全线上游最慢的一炉。"),
    st("saw", "切片/划片机", "wafer_saw", "KINETIC", "SAW", 160,
       "单晶硅锭", "硅片×8（+ 籽晶副产）", out_item="silicon_wafer",
       note="锯片旋转切片；后道同一台机器换划片胶带切裸片。"),
    st("polish", "抛光机", "polisher", "KINETIC", "POLISH", 140,
       "硅片 + 石英粉 + 水", "抛光硅片", fluid="水 250 mB",
       out_item="polished_wafer",
       note="抛光盘旋转 + 石英粉研磨，把切片伤痕磨掉。"),
    st("clean", "清洗站", "clean_station", "KINETIC", "WASH", 100,
       "抛光硅片 + 水", "洁净硅片", fluid="水 250 mB",
       out_item="clean_wafer",
       note="超声水洗掉颗粒与残液；掩膜基板也走这一站。"),
    st("furnace", "高温炉", "furnace_station", "ENERGY", "HEAT", 200,
       "洁净硅片 + 氧气", "氧化硅片", fluid="氧气 250 mB",
       out_item="oxidized_wafer",
       note="炉膛辉光；长氧化层，也是熔融石英与最终钝化的落点。"),
]

FRONTEND = [
    st("spin", "涂胶站", "spin_coater", "KINETIC", "SPIN", 120,
       "氧化硅片 + 光刻胶", "涂胶晶圆（第 1 层）", out_item="coated_wafer",
       note="卡盘高速旋转甩匀光刻胶；掩模基板也在这里涂电子束胶。"),
    st("litho", "光刻机（既有）", "__litho__", "ENERGY", "—", 0,
       "涂胶晶圆 + 掩模版", "已曝光晶圆_tier", out_item="exposed_wafer_10um",
       motion=[], existing=True,
       note="既有方块，不在这 19 站内；档位由插着的掩模版决定。"),
    st("develop", "显影站", "develop_station", "KINETIC", "WASH", 100,
       "已曝光晶圆 + NaOH", "显影后晶圆", fluid="NaOH 250 mB",
       out_item="developed_wafer_10um",
       note="碱性显影液溶掉曝光区；卡盘旋转 + 搅拌。"),
    st("etch", "刻蚀站", "etch_station", "ENERGY", "PLASMA", 120,
       "显影后晶圆 + 氯气", "刻蚀后晶圆", fluid="氯气 250 mB",
       out_item="etched_wafer_10um",
       note="氯气干法等离子刻蚀；等离子辉光。"),
    st("strip", "去胶/检测站", "strip_station", "ENERGY", "PLASMA", 120,
       "刻蚀后晶圆 + 氧气", "图案化晶圆（按档位良品率）", fluid="氧气 250 mB",
       out_item="patterned_wafer_10um",
       note="氧气等离子烧胶，同一步掷检测良品率；失败产出缺陷晶圆。"),
]

MASK = [
    st("clean", "清洗站", "clean_station", "KINETIC", "WASH", 100,
       "熔融石英基板 + 水", "清洗后基板", fluid="水 250 mB",
       out_item="cleaned_substrate",
       note="洗掉抛光残渣，准备进溅射。"),
    st("sputter", "溅射镀膜站", "sputter_station", "ENERGY", "PLASMA", 160,
       "清洗后基板 + 铬靶 / 氧化铬靶", "镀铬基板 → 抗反射镀层基板",
       out_item="ar_coated_substrate",
       note="同一站两次溅射：先铬，再氧化铬抗反射层；靶材辉光。"),
    st("spin", "涂胶站", "spin_coater", "KINETIC", "SPIN", 120,
       "抗反射镀层基板 + 电子束胶", "掩模基板", out_item="mask_blank",
       note="旋涂电子束光刻胶；卡盘高速旋转。"),
    st("ebeam", "电子束直写站", "mask_writer", "ENERGY", "BEAM", 200,
       "掩模基板 + 芯片槽", "直写后掩模", out_item="written_mask",
       note="电子束按版图直写；芯片槽档位决定可写制程，每块掩模版扣 1 点耐久。"),
    st("develop", "显影站", "develop_station", "KINETIC", "WASH", 100,
       "直写后掩模 + NaOH", "显影后掩模", fluid="NaOH 250 mB",
       out_item="developed_mask",
       note="溶掉未曝光胶，图形显出来。"),
    st("etch", "刻蚀站", "etch_station", "ENERGY", "PLASMA", 120,
       "显影后掩模 + 氯气", "刻蚀后掩模", fluid="氯气 250 mB",
       out_item="etched_mask",
       note="把图形刻进铬层。"),
    st("strip", "去胶站", "strip_station", "ENERGY", "PLASMA", 120,
       "刻蚀后掩模 + 氧气", "去胶后掩模", fluid="氧气 250 mB",
       out_item="stripped_mask",
       note="氧等离子烧掉剩余光刻胶。"),
    st("inspect", "检测站", "inspect_station", "ENERGY", "SCAN", 80,
       "去胶后掩模", "检测后掩模（按档位良品率）",
       out_item="inspected_mask",
       note="扫描光逐块检查缺陷；失败产出缺陷掩模。"),
    st("pellicle", "贴膜站", "pellicle_station", "KINETIC", "ROLL", 100,
       "检测后掩模 + 防护膜", "掩模版_tier", out_item="reticle_10um",
       note="滚轮贴上防护膜；到这一步才是能插进光刻机的掩模版。"),
]

BACKEND = [
    st("saw", "切片/划片机", "wafer_saw", "KINETIC", "SAW", 160,
       "钝化晶圆 + 划片胶带", "裸片×4 / 6 / 8 / 12", out_item="diced_die",
       note="同一台切片机换划片胶带；每片裸片数按档位 4/6/8/12。"),
    st("die_attach", "贴片机", "die_attacher", "KINETIC", "PICK", 120,
       "裸片 + 贴片胶 + 引线框架", "贴片件", out_item="die_attached",
       note="取放臂把裸片点胶贴到引线框架上。"),
    st("wire_bond", "键合机", "wire_bonder", "ENERGY", "BOND", 140,
       "贴片件 + 键合金丝", "键合件", out_item="bonded_die",
       note="劈刀逐根点焊金丝；FE 驱动。"),
    st("mold", "塑封机", "package_station", "KINETIC", "PRESS", 160,
       "键合件 + 塑封料", "塑封件", out_item="molded_chip",
       note="压头下压塑封；方块 id 仍是 package_station，语义已改为 MOLD。"),
    st("test", "测试机", "tester", "ENERGY", "PROBE", 100,
       "塑封件", "芯片_tier（按档位测试良品率）", out_item="chip_10um",
       note="探针下压逐项测试；失败产出次品芯片。"),
]

SCENE_DATA = {
    "upstream": UPSTREAM,
    "frontend": FRONTEND,
    "mask": MASK,
    "backend": BACKEND,
}

# 3D 传送带上的物品贴图（只嵌这一小撮，避免把全部图鉴贴图重复塞进 JSON）
SPRITE_ITEMS = sorted({s["out_item"] for group in SCENE_DATA.values()
                       for s in group if s.get("out_item")}
                      | {"chip_10um", "mask_blank", "e_beam_resist"})


# ────────────────────────────────────────────────────────────────────────────
# 中文名 / 图鉴分组
# ────────────────────────────────────────────────────────────────────────────

with open(LANG_FILE, encoding="utf-8") as fp:
    LANG = json.load(fp)

NAMES = {}
for key, value in LANG.items():
    if key.startswith("item.unit_operations."):
        NAMES[key[len("item.unit_operations."):]] = value

# 方块 / 结构件中文名（悬停、物理模拟、卡片都用同一份 lang，避免预览与实机分叉）
BLOCK_NAMES = {}
for key, value in LANG.items():
    if key.startswith("block.unit_operations."):
        BLOCK_NAMES[key[len("block.unit_operations."):]] = value


def cn_of(iid):
    return NAMES.get(iid, iid)


NEW_GROUPS = [
    ("上游硅", ["purified_silicon_ingot", "monocrystal_silicon_ingot", "seed_crystal",
                "polished_wafer", "clean_wafer", "oxidized_wafer", "quartz_dust"]),
    ("光刻胶化工", ["coal_tar", "benzene", "phenol", "methanol", "formaldehyde",
                    "naphthalene", "naphthoquinone", "novolak_resin", "ethanol",
                    "toluene", "e_beam_resist"]),
    ("掩模与铬", ["fused_silica", "fused_silica_substrate", "cleaned_substrate",
                  "chromite_chunk", "chromium_ingot", "chromium_oxide",
                  "chromium_target", "chromium_oxide_target", "chromed_substrate",
                  "ar_coated_substrate", "written_mask", "developed_mask",
                  "etched_mask", "stripped_mask", "inspected_mask", "pellicle",
                  "defective_mask", "high_purity_quartz", "hand_polished_substrate",
                  "hand_coated_blank"]),
    ("晶圆中间件", ["patterned_wafer_10um", "patterned_wafer_6um",
                    "patterned_wafer_3um", "patterned_wafer_1um",
                    "passivated_wafer", "defective_wafer"]),
    ("后道", ["dicing_tape", "diced_die", "die_attached", "bonded_die",
              "molded_chip", "defective_chip", "molding_compound"]),
    ("芯片用途", ["control_pcb", "machine_control_module_10um",
                  "machine_control_module_6um", "machine_control_module_3um",
                  "machine_control_module_1um", "quantum_control_core",
                  "self_check_shield_module", "quest_command_core"]),
]

CARRY_ITEMS = [
    "silicon_ingot", "silicon_wafer", "photoresist", "mask_blank",
    "lead_frame", "bond_wire", "die_attach", "coated_wafer",
    "reticle_10um", "reticle_6um", "reticle_3um", "reticle_1um",
    "exposed_wafer_10um", "exposed_wafer_6um", "exposed_wafer_3um", "exposed_wafer_1um",
    "developed_wafer_10um", "developed_wafer_6um", "developed_wafer_3um", "developed_wafer_1um",
    "etched_wafer_10um", "etched_wafer_6um", "etched_wafer_3um", "etched_wafer_1um",
    "chip_10um", "chip_6um", "chip_3um", "chip_1um",
]


# ────────────────────────────────────────────────────────────────────────────
# HTML 片段
# ────────────────────────────────────────────────────────────────────────────

def esc(text):
    return html.escape(str(text), quote=True)


def flow_item(label, token, note=""):
    return ('<span class="flow-node item">%s<b>%s</b>%s</span>'
            % (img_tag(token, 18), esc(label),
               '<small>%s</small>' % esc(note) if note else ""))


def power_cls(power):
    """动力 → CSS 类：铜 = 应力，冷蓝 = FE，紫 = 双动力（两台竖炉）。"""
    return {"KINETIC": "kinetic", "ENERGY": "energy", "HYBRID": "hybrid"}.get(
        power, "kinetic")


def power_tag(power):
    """动力 → 图例短标签。"""
    return {"KINETIC": "🔧 应力", "ENERGY": "⚡ FE",
            "HYBRID": "⚡ FE + 🔧 应力"}.get(power, "🔧 应力")


def flow_station(label, power, sub=""):
    cls = power_cls(power)
    tag = power_tag(power)
    tail = (" · " + esc(sub)) if sub else ""
    return ('<span class="flow-node station %s"><b>%s</b><small>%s%s</small></span>'
            % (cls, esc(label), tag, tail))


def flow_arrow(text="→"):
    return '<span class="flow-arrow" aria-hidden="true">%s</span>' % text


def flow_plus():
    return '<span class="plus" aria-hidden="true">+</span>'


def build_flow_main():
    t = [
        flow_item("石英×2", "mc:quartz"), flow_plus(), flow_item("煤", "mc:coal"),
        flow_arrow(),
        flow_station("电弧炉", "ENERGY", "ARC"), flow_arrow(),
        flow_item("冶金硅锭", "silicon_ingot"), flow_arrow(),
        flow_station("区域熔炼炉", "HYBRID", "ZONE + FE 加热 + 斧切端"), flow_arrow(),
        flow_item("高纯多晶硅锭", "purified_silicon_ingot"), flow_arrow(),
        flow_station("直拉单晶炉", "HYBRID", "PULL + FE 加热 + 籽晶"), flow_arrow(),
        flow_item("单晶硅锭", "monocrystal_silicon_ingot"), flow_arrow(),
        flow_station("切片/划片机", "KINETIC", "×8"), flow_arrow(),
        flow_item("硅片", "silicon_wafer"), flow_arrow(),
        flow_station("抛光机", "KINETIC", "POLISH"), flow_arrow(),
        flow_item("抛光硅片", "polished_wafer"), flow_arrow(),
        flow_station("清洗站", "KINETIC", "WASH"), flow_arrow(),
        flow_item("洁净硅片", "clean_wafer"), flow_arrow(),
        flow_station("高温炉", "ENERGY", "HEAT"), flow_arrow(),
        flow_item("氧化硅片", "oxidized_wafer"), flow_arrow(),
        flow_station("涂胶站", "KINETIC", "SPIN"), flow_arrow(),
        flow_item("涂胶晶圆", "coated_wafer"), flow_arrow(),
        flow_station("光刻机（既有）", "ENERGY", "既有方块"), flow_arrow(),
        flow_item("已曝光晶圆_tier", "exposed_wafer_10um"), flow_arrow(),
        flow_station("显影站", "KINETIC", "WASH"), flow_arrow(),
        flow_item("显影后晶圆", "developed_wafer_10um"), flow_arrow(),
        flow_station("刻蚀站", "ENERGY", "PLASMA"), flow_arrow(),
        flow_item("刻蚀后晶圆", "etched_wafer_10um"), flow_arrow(),
        flow_station("去胶/检测", "ENERGY", "PLASMA + 良品率"), flow_arrow(),
        flow_item("图案化晶圆", "patterned_wafer_10um"),
        '<div class="loop-callout"><span class="loop-icon" aria-hidden="true">↺</span>'
        '<div><b>若层数未到：回涂胶站，再走一遍曝光 → 显影 → 刻蚀 → 去胶</b>'
        '<div class="loop-tiers">10μm ×1 · 6μm ×2 · 3μm ×3 · 1μm ×4</div></div></div>',
        flow_arrow(),
        flow_station("高温炉（钝化）", "ENERGY", "HEAT"), flow_arrow(),
        flow_item("钝化晶圆", "passivated_wafer"), flow_arrow(),
        flow_station("切片/划片机", "KINETIC", "×4 / 6 / 8 / 12"), flow_arrow(),
        flow_item("裸片", "diced_die"), flow_arrow(),
        flow_station("贴片机", "KINETIC", "PICK"), flow_arrow(),
        flow_station("键合机", "ENERGY", "BOND"), flow_arrow(),
        flow_station("塑封机", "KINETIC", "PRESS"), flow_arrow(),
        flow_station("测试机", "ENERGY", "PROBE + 良品率"), flow_arrow(),
        flow_item("芯片_tier", "chip_10um"),
    ]
    return "".join(t)


def build_flow_mask():
    t = [
        flow_item("石英块", "mc:quartz_block"), flow_arrow(),
        flow_station("高温炉", "ENERGY", "熔融"), flow_arrow(),
        flow_item("熔融石英", "fused_silica"), flow_arrow(),
        flow_station("抛光机", "KINETIC", "+ 石英粉"), flow_arrow(),
        flow_item("熔融石英基板", "fused_silica_substrate"), flow_arrow(),
        flow_station("清洗站", "KINETIC", "WASH"), flow_arrow(),
        flow_item("清洗后基板", "cleaned_substrate"), flow_arrow(),
        flow_station("溅射镀膜站", "ENERGY", "铬靶"), flow_arrow(),
        flow_item("镀铬基板", "chromed_substrate"), flow_arrow(),
        flow_station("溅射镀膜站", "ENERGY", "氧化铬靶"), flow_arrow(),
        flow_item("抗反射镀层基板", "ar_coated_substrate"), flow_arrow(),
        flow_station("涂胶站", "KINETIC", "电子束胶"), flow_arrow(),
        flow_item("掩模基板", "mask_blank"), flow_arrow(),
        flow_station("电子束直写站", "ENERGY", "BEAM + 芯片槽"), flow_arrow(),
        flow_item("直写后掩模", "written_mask"), flow_arrow(),
        flow_station("显影站", "KINETIC", "WASH"), flow_arrow(),
        flow_item("显影后掩模", "developed_mask"), flow_arrow(),
        flow_station("刻蚀站", "ENERGY", "PLASMA"), flow_arrow(),
        flow_item("刻蚀后掩模", "etched_mask"), flow_arrow(),
        flow_station("去胶站", "ENERGY", "PLASMA"), flow_arrow(),
        flow_item("去胶后掩模", "stripped_mask"), flow_arrow(),
        flow_station("检测站", "ENERGY", "SCAN + 良品率"), flow_arrow(),
        flow_item("检测后掩模", "inspected_mask"), flow_arrow(),
        flow_station("贴膜站", "KINETIC", "ROLL"), flow_arrow(),
        flow_item("掩模版_tier", "reticle_10um"),
    ]
    return "".join(t)


def power_label(power):
    return power_tag(power)


def build_cards(section, stations):
    out = []
    for index, s in enumerate(stations, 1):
        cls = power_cls(s["power"])
        existing = '<span class="pill existing">既有</span>' if s["existing"] else ""
        ticks = ("%d 刻 · %g 秒" % (s["ticks"], s["ticks"] / 20.0)) if s["ticks"] else "—"
        fluid = ('<span>流体 %s</span>' % esc(s["fluid"])) if s["fluid"] != "—" else ""
        # 两台竖炉在上游场景里只出现控制器柜；整机在 #furnaces。
        link = ""
        if s["block"] in ("zone_refiner", "crystal_puller"):
            link = ('<div class="sc-link"><a href="#furnaces">'
                    '这一格只是控制器柜 · 多方块整机见「两种竖炉」→</a></div>')
        out.append(
            '<article class="station-card %s" id="card-%s-%s" data-card="%s-%s">'
            '<div class="sc-top"><span class="sc-num">%02d</span><h3>%s</h3>%s'
            '<span class="pill %s">%s</span></div>'
            '<div class="sc-io"><span class="k">进</span><span>%s</span></div>'
            '<div class="sc-io"><span class="k">出</span><span>%s</span></div>'
            '<div class="sc-meta"><span>⏱ %s</span><span>动画 %s</span>%s</div>'
            '<p class="sc-note">%s</p>'
            '<code>%s</code>%s</article>'
            % (cls, section, s["key"], section, s["key"], index, esc(s["cn"]), existing,
               cls, power_label(s["power"]), esc(s["input"]), esc(s["output"]),
               ticks, esc(s["anim"]), fluid, esc(s["note"]), esc(s["block"]), link))
    return "\n".join(out)


def build_gallery():
    out = []
    for group_name, ids in NEW_GROUPS:
        out.append('<div class="gallery-group"><h3>%s <span class="group-count">%d</span></h3>'
                   '<div class="gallery-grid">' % (esc(group_name), len(ids)))
        for iid in ids:
            src = icon_b64(iid)
            name = cn_of(iid)
            if not src:
                continue
            out.append(
                '<button class="item-tile" type="button" data-name="%s" '
                'data-id="unit_operations:%s" data-group="%s" '
                'aria-label="%s，%s">'
                '<img src="%s" alt="%s 的 16×16 贴图" width="32" height="32">'
                '<span class="item-name">%s</span></button>'
                % (esc(name), esc(iid), esc(group_name), esc(name), esc(iid),
                   src, esc(name), esc(name)))
        out.append("</div></div>")
    # 沿用件
    out.append('<div class="gallery-group carry-group"><h3>沿用件（既有） '
               '<span class="group-count">%d</span></h3><div class="gallery-grid">'
               % len(CARRY_ITEMS))
    for iid in CARRY_ITEMS:
        src = icon_b64(iid)
        name = cn_of(iid)
        if not src:
            continue
        out.append(
            '<button class="item-tile carry" type="button" data-name="%s" '
            'data-id="unit_operations:%s" data-group="沿用件（既有）" '
            'aria-label="%s，%s，沿用件">'
            '<img src="%s" alt="%s 的 16×16 贴图" width="32" height="32">'
            '<span class="carry-badge">沿用</span>'
            '<span class="item-name">%s</span></button>'
            % (esc(name), esc(iid), esc(name), esc(iid), src, esc(name), esc(name)))
    out.append("</div></div>")
    return "\n".join(out)


def gui_slots(count, fill=None):
    """生成 count 个原版槽位；fill 是 {index: token}。"""
    fill = fill or {}
    out = []
    for i in range(count):
        token = fill.get(i)
        inner = img_tag(token, 26) if token else ""
        out.append('<div class="mc-slot">%s</div>' % inner)
    return "".join(out)


def build_gui():
    input_slots = gui_slots(6, {0: "mask_blank", 1: "e_beam_resist"})
    output_slots = gui_slots(2, {0: "written_mask"})
    inv_slots = gui_slots(27)
    hotbar = gui_slots(9)
    tier_buttons = "".join(
        '<button class="mc-tier %s" type="button" data-base="%s" data-tier="%d"%s>%s</button>'
        % (("unlocked selected" if t == 0 else "unlocked") if t <= 1 else "locked",
           label, t,
           "" if t <= 1 else ' disabled title="未解锁：需要更高档芯片"',
           label)
        for t, label in enumerate(["10μm", "6μm", "3μm", "1μm"])
    )
    chip_icon = img_tag("chip_10um", 34)
    tank_icon = img_tag("fluid:water", 16)
    return (
        '<div class="mc-panel" aria-label="电子束直写站 GUI 静态模拟">'
        '<div class="mc-title">电子束直写站</div>'
        '<div class="mc-top">'
        '<div class="mc-col">'
        '<div class="mc-sub">输入 6 格</div>'
        '<div class="mc-slot-grid">%s</div>'
        '<div class="mc-readout">罐：0 / 4000 mB <span class="mc-dim">（直写不吃流体）</span></div>'
        '<div class="mc-readout">电：2048 / 32000 FE</div>'
        '<div class="mc-tier-row">%s</div>'
        '</div>'
        '<div class="mc-center">'
        '<div class="mc-sub">进度</div>'
        '<div class="mc-progress"><div class="fill" style="width:62%%"></div><span>62%%</span></div>'
        '<div class="mc-hint">100 / 160 刻</div>'
        '<button class="mc-take" type="button">取出全部产物</button>'
        '<div class="mc-note">芯片槽里是 10μm 芯片 ⇒ 10μm 与 6μm 已解锁；3μm / 1μm 灰显。</div>'
        '</div>'
        '<div class="mc-col right">'
        '<div class="mc-sub">输出 2 格</div>'
        '<div class="mc-slot-grid two">%s</div>'
        '<div class="mc-chip-wrap">'
        '<div class="mc-chip-frame"><div class="mc-chip-slot">%s</div></div>'
        '<div class="mc-chip-info">'
        '<div class="mc-chip-name">芯片：10μm 芯片（剩余 100 点耐久）</div>'
        '<div class="mc-dura"><div style="width:100%%"></div></div>'
        '<div class="mc-selected-tier">当前档位：10μm</div>'
        '</div></div>'
        '<div class="mc-bars">'
        '<div class="mc-bar tank" title="流体">%s<div style="height:0%%"></div></div>'
        '<div class="mc-bar energy" title="FE"><div style="height:6.4%%"></div></div>'
        '</div>'
        '</div>'
        '</div>'
        '<div class="mc-inv-label">玩家背包（示意）</div>'
        '<div class="mc-inv">%s</div><div class="mc-inv hotbar">%s</div>'
        '</div>'
        % (input_slots, tier_buttons, output_slots, chip_icon, tank_icon,
           inv_slots, hotbar)
    )


def build_handcraft():
    steps = [
        ("01", "高纯石英", "high_purity_quartz",
         [("mc:quartz_block", "石英块×8"), ("mc:diamond", "钻石")],
         "合成台把 8 块石英块围着 1 颗钻石压成一块高纯石英。"),
        ("02", "手工抛光基板", "hand_polished_substrate",
         [("high_purity_quartz", "高纯石英"), ("mc:diamond", "钻石"),
          ("quartz_dust", "石英粉")],
         "无定形合成：手工磨掉表面，得到能当掩模衬底的平板。"),
        ("03", "手工镀铬涂胶基板", "hand_coated_blank",
         [("hand_polished_substrate", "手工抛光基板"),
          ("chromium_ingot", "铬锭"), ("e_beam_resist", "电子束光刻胶")],
         "无定形合成：手工镀铬、手工涂胶。"),
        ("04", "10μm 掩模版", "reticle_10um",
         [("hand_coated_blank", "手工镀铬涂胶基板"), ("mc:diamond", "钻石"),
          ("mc:gold_block", "金块×2"), ("mc:redstone", "红石")],
         "有形状合成：钻石 / 金块 / 红石把首块 10μm 掩模版“刻”出来。"),
    ]
    out = []
    for num, title, out_item, inputs, note in steps:
        input_html = "".join(
            '<span class="step-ing">%s<span>%s</span></span>' % (img_tag(token, 22), esc(label))
            for token, label in inputs)
        out.append(
            '<article class="step-card">'
            '<div class="step-head"><span class="step-num">%s</span><h3>%s</h3></div>'
            '<div class="step-ing-row">%s</div>'
            '<div class="step-arrow" aria-hidden="true">→</div>'
            '<div class="step-out">%s<span>%s</span></div>'
            '<p>%s</p></article>'
            % (num, esc(title), input_html, img_tag(out_item, 32),
               esc(cn_of(out_item)), esc(note)))
    return "\n".join(out)


def build_uses():
    uses = [
        ("reticle_10um", "掩膜版制造机",
         "芯片槽 + 耐久 100；每产出一块掩模版扣 1 点耐久。首块 10μm 掩模版被机器本体配方消耗。"),
        ("machine_control_module_1um", "机器控制模块 ×4",
         "10 / 6 / 3 / 1μm 各一件；对应档位芯片 + 控制电路板。"),
        ("quantum_control_core", "量子控制核心",
         "只吃 1μm 芯片 + 机器控制模块 + 基岩合金。全档最高制程。"),
        ("self_check_shield_module", "自检与能量护盾控制模块",
         "1μm 芯片 + 控制电路板 + 基岩合金。"),
        ("quest_command_core", "任务指挥核心",
         "3μm 芯片 + 控制电路板 + 绿宝石。"),
    ]
    return "".join(
        '<article class="use-card"><div class="use-icon">%s</div>'
        '<h3>%s</h3><p>%s</p><code>%s</code></article>'
        % (img_tag(icon, 40), esc(title), esc(desc), esc(icon))
        for icon, title, desc in uses)


# ────────────────────────────────────────────────────────────────────────────
# 两种竖炉：布局数据（唯一权威 = 两份 Layout.java，蓝图脚本已解析它）
# ────────────────────────────────────────────────────────────────────────────

# 最终自测条数：2026-11-22 端口定案（FE 底座端口 + 应力基座端口）后实测
# `unitOperationsSelfTest` = 12061（第 104 组重写：结构格 / 无 BE / 块级能力 / 基座端口）。
SELFTEST_COUNT = "12136"

# 物理模拟的数值口径 = 思路-两种竖炉-物理化重做.md §2.2 / §3.2。
# 预览每 20 刻推进一步（tickMs=900），环速 / 拉速仍按“每刻”公式换算。
FURNACE_SIM_CFG = {
    "zone_refiner": {
        "kind": "zone",
        "input": ["silicon_ingot"],
        "output": ["purified_silicon_ingot"],
        "init": {"rpm": 48, "maintenance": 1, "purity": 0.0, "ringPos": 0.0,
                 "passes": 0, "zoneReady": False, "formed": True,
                 "missing": 6, "turning": False},
        "note": "3 道次走完环停在控制器端：斧切端头才出高纯硅（纯度 ≥0.60 成功，"
                "≥0.90 额外 +1）；铲子清渣把维护归 0。维护每道次 +1，"
                "维护 5 时 3 道次约 0.51 必失败。",
    },
    "crystal_puller": {
        "kind": "crystal",
        "input": ["purified_silicon_ingot", "seed_crystal"],
        "output": ["monocrystal_silicon_ingot", "seed_crystal"],
        "init": {"rpm": 48, "maintenance": 1, "quality": 0.0, "length": 0,
                 "meltUnits": 4, "bouleReady": False, "seedLoaded": True,
                 "formed": True, "missing": 8, "turning": False},
        "note": "1 个高纯多晶硅 = 4 格熔体，每 25 长度耗 1 格（正好拉满 100）；"
                "生长中右键坩埚补料，右键提拉腔收获。品质 ≥0.40 且长度 ≥40 成功，"
                "≥0.80 额外产出。每收获一根坩埚磨损 +1，换新归 0。",
    },
}


def build_furnaces():
    """解析两份 Layout.java，生成预览用的逐格数据。

    直接 import `gen_blueprint_furnace` 的解析函数 —— 蓝图与预览、实机判定
    读同一张表；这里不另抄一份布局，避免三处分叉。
    """
    import gen_blueprint_furnace as bp

    out = []
    for entry in bp.SPECS:
        spec = bp.parse_layout(entry)
        sx, sy, sz = spec["size"]
        cells = []
        for (x, y, z), sid in sorted(
                spec["table"].items(), key=lambda kv: (kv[0][1], kv[0][2], kv[0][0])):
            if sid is None or sid == bp.AIR:
                continue
            cells.append({
                "x": x, "y": y, "z": z, "id": sid,
                "facing": "north" if (x, y, z) in spec["directional"] else None,
            })
        with open(entry["layout"], encoding="utf-8") as fp:
            text = fp.read()
        counts = {
            "total": sx * sy * sz,
            "blocks": len(cells),
            "required": len(cells) - text.count("free("),
            "air": text.count("air()"),
            "free": text.count("free("),
            "ignored": text.count("ignored()"),
            "directional": len(spec["directional"]),
        }
        out.append({
            "key": entry["key"],
            "size": [sx, sy, sz],
            "controller": spec["controller"],
            "cells": cells,
            # 外挂件（不参与结构判定、不进蓝图）：现在只剩区域炉顶部烟囱。
            # 应力端口已是基座结构格，走上面的 cells，不再从这里找。
            "extras": [dict(ex) for ex in bp.EXTERNAL_CHIMNEY.get(entry["key"], [])],
            "counts": counts,
        })
    return out


def _fc_slots(tokens):
    return "".join(
        '<span class="fc-slot">%s</span>' % (img_tag(t, 20) if t else "")
        for t in tokens)


def _rpm_row():
    return ('<div class="fc-rpmrow"><span class="lab">转速</span>'
            '<input class="fs-rpm" type="range" min="0" max="80" step="1" value="48" '
            'aria-label="模拟传动轴转速">'
            '<span class="fc-base">窗口 32–64 RPM · FE 加热 64/t · 应力接基座 (4,0,0)/(2,0,0) 的 furnace_stress_port 正面铜色 4×4 轴孔、FE 接基座 (0,0,0) 的 furnace_power_port 蓝色端子板（两路都在底盘，缺一即停）</span></div>')


def build_furnace_consoles(furnaces):
    """两台炉各一块 HTML/CSS 物理模拟（口径 = §2.2 / §3.2）。"""
    out = []
    for furnace in furnaces:
        key = furnace["key"]
        cfg = FURNACE_SIM_CFG[key]
        init = cfg["init"]
        name = BLOCK_NAMES.get(key, key)
        sx, sy, sz = furnace["size"]
        formed_cls = "formed" if init["formed"] else "missing"
        formed_text = "结构：已成型" if init["formed"] else "结构：缺 %d 格" % init["missing"]
        data = (
            'data-furnace="%s" data-kind="%s" '
            'data-rpm="%d" data-maint="%d" data-formed="%d" data-missing="%d" '
            'data-turning="0"'
            % (key, cfg["kind"], init["rpm"], init["maintenance"],
               1 if init["formed"] else 0, init["missing"]))
        if cfg["kind"] == "zone":
            data += (' data-purity="%.3f" data-ring="%.3f" data-passes="%d" data-ready="0"'
                     % (init["purity"], init["ringPos"], init["passes"]))
            body = (
                '<div class="fc-readout">熔区 <b class="fs-ring-v">0%%</b> · '
                '道次 <b class="fs-passes">0/3</b> · 纯度 <b class="fs-purity-v">0%%</b> · '
                '转速 <b class="fs-rpm-v">%d</b> RPM · 维护 <b class="fs-maint-v">%d</b>/5 · '
                'FE 加热 <b>64</b> FE/t</div>'
                '<div class="fc-barrow"><span class="lab">熔区</span>'
                '<div class="fc-bar ring"><span class="fill"></span><i class="needle"></i>'
                '<em>0%%</em></div></div>'
                '<div class="fc-barrow"><span class="lab">纯度</span>'
                '<div class="fc-bar purity"><span class="fill"></span><em>0%%</em></div></div>'
                '<div class="fc-barrow"><span class="lab">转速</span>'
                '<div class="fc-bar rpm"><span class="band"></span><i class="needle"></i>'
                '<em>%d</em></div></div>'
                '<div class="fc-barrow"><span class="lab">维护</span>'
                '<div class="fc-bar maint"><span class="fill"></span><em>%d/5</em></div></div>'
                % (init["rpm"], init["maintenance"], init["rpm"], init["maintenance"]))
            actions = (
                '<button class="fc-btn turn" type="button" data-act="turn">转动</button>'
                '<button class="fc-btn act" type="button" data-act="cut" disabled>切端头</button>'
                '<button class="fc-btn" type="button" data-act="clear">清渣</button>'
                '<button class="fc-btn demo" type="button" data-act="formed">模拟拆件</button>')
        else:
            data += (' data-quality="%.3f" data-length="%d" data-melt="%d" data-ready="0" '
                     'data-seed="%d"'
                     % (init["quality"], init["length"], init["meltUnits"],
                        1 if init["seedLoaded"] else 0))
            body = (
                '<div class="fc-readout">晶长 <b class="fs-length-v">0</b>/100 · '
                '熔体 <b class="fs-melt-v">%d</b> 格 · 品质 <b class="fs-purity-v">0%%</b> · '
                '转速 <b class="fs-rpm-v">%d</b> RPM · 维护 <b class="fs-maint-v">%d</b>/5 · '
                'FE 加热 <b>64</b> FE/t</div>'
                '<div class="fc-barrow"><span class="lab">晶长</span>'
                '<div class="fc-bar length"><span class="fill"></span><em>0/100</em></div></div>'
                '<div class="fc-barrow"><span class="lab">熔体</span>'
                '<div class="fc-bar melt"><span class="fill"></span><em>%d 格</em></div></div>'
                '<div class="fc-barrow"><span class="lab">品质</span>'
                '<div class="fc-bar purity"><span class="fill"></span><em>0%%</em></div></div>'
                '<div class="fc-barrow"><span class="lab">转速</span>'
                '<div class="fc-bar rpm"><span class="band"></span><i class="needle"></i>'
                '<em>%d</em></div></div>'
                '<div class="fc-barrow"><span class="lab">维护</span>'
                '<div class="fc-bar maint"><span class="fill"></span><em>%d/5</em></div></div>'
                '<div class="fc-stalk"><span class="stalk-track"><i class="stalk-rod"></i>'
                '<b class="stalk-crystal"></b></span>'
                '<span class="fc-base">籽晶杆 / 晶体随长度上移</span></div>'
                % (init["meltUnits"], init["rpm"], init["maintenance"],
                   init["meltUnits"], init["rpm"], init["maintenance"]))
            actions = (
                '<button class="fc-btn turn" type="button" data-act="turn">转动</button>'
                '<button class="fc-btn" type="button" data-act="refill">补料 +4</button>'
                '<button class="fc-btn act" type="button" data-act="harvest" disabled>收获</button>'
                '<button class="fc-btn" type="button" data-act="clear">换坩埚</button>'
                '<button class="fc-btn demo" type="button" data-act="formed">模拟拆件</button>')
        out.append(
            '<div class="fconsole" %s>'
            '<div class="fc-title"><span>%s · 物理模拟</span><span>%d×%d×%d</span></div>'
            '%s%s'
            '<div class="fc-actions">%s'
            '<span class="fc-struct %s">%s</span></div>'
            '<div class="fc-slots">'
            '<span class="fc-slotgroup"><span class="fc-slotlabel">进</span>%s</span>'
            '<span class="fc-slotgroup"><span class="fc-slotlabel">出</span>%s</span>'
            '</div>'
            '<div class="fc-note">%s</div>'
            '</div>'
            % (data, esc(name), sx, sz, sy, body, _rpm_row(), actions,
               formed_cls, esc(formed_text),
               _fc_slots(cfg["input"]), _fc_slots(cfg["output"]), esc(cfg["note"])))
    return "\n".join(out)


def build_furnace_facts(furnaces):
    """每台炉一行的计数摘要（方块 / 空气 / 自由 / 忽略 / 方向件）。"""
    rows = []
    for furnace in furnaces:
        c = furnace["counts"]
        name = BLOCK_NAMES.get(furnace["key"], furnace["key"])
        sx, sy, sz = furnace["size"]
        rows.append(
            '<tr><td><b>%s</b><br><code>%d×%d×%d</code></td>'
            '<td>⚡ FE + 🔧 应力</td>'
            '<td class="num">%d</td><td class="num">%d</td><td class="num">%d</td>'
            '<td class="num">%d</td><td class="num">%d</td><td class="num">%d</td></tr>'
            % (esc(name), sx, sz, sy, c["total"], c["required"],
               c["air"], c["free"], c["ignored"], c["directional"]))
    return "\n".join(rows)


# ────────────────────────────────────────────────────────────────────────────
# 主流程
# ────────────────────────────────────────────────────────────────────────────

def optional_tex(rel):
    """ART 还没落盘的新贴图返回 None（模板会跳过该图集），不中断生成。"""
    if not os.path.exists(os.path.join(ASSETS, rel)):
        return None
    return old.tex_file(rel)


def build_tex():
    tex = {
        "atlas_fab": old.tex_file("textures/block/fab_station_parts.png"),
        "atlas_proc": old.tex_file("textures/block/process_station_parts.png"),
        "atlas_litho": old.tex_file("textures/block/lithography_parts.png"),
        "atlas_up": old.tex_file("textures/block/upstream_station_parts.png"),
        "atlas_front": old.tex_file("textures/block/frontend_station_parts.png"),
        "atlas_mask": old.tex_file("textures/block/mask_station_parts.png"),
        "atlas_back": old.tex_file("textures/block/backend_station_parts.png"),
        "atlas_furnace_controller": old.tex_file("textures/block/furnace_controller_parts.png"),
        # 两台竖炉的 4 件新结构件各自一张 16×16 贴图
        "atlas_heating_coil": old.tex_file("textures/block/heating_coil.png"),
        "atlas_crucible": old.tex_file("textures/block/crucible.png"),
        "atlas_pull_chamber": old.tex_file("textures/block/pull_chamber.png"),
        "atlas_top_cap": old.tex_file("textures/block/top_cap.png"),
        # 2026-11-22：重工业耐火炉 7 件独立贴图（缺失时返回 None）
        "atlas_firebrick_base": optional_tex("textures/block/firebrick_base.png"),
        "atlas_firebrick_wall": optional_tex("textures/block/firebrick_wall.png"),
        "atlas_iron_post": optional_tex("textures/block/iron_post.png"),
        "atlas_iron_beam": optional_tex("textures/block/iron_beam.png"),
        "atlas_heat_window": optional_tex("textures/block/heat_window.png"),
        "atlas_heat_window_mica": optional_tex("textures/block/heat_window_mica.png"),
        "atlas_exhaust_stack": optional_tex("textures/block/exhaust_stack.png"),
        "atlas_winch_cap": optional_tex("textures/block/winch_cap.png"),
        # 2026-11-22：直拉炉独立石墨/钢/云母套件 5 件独立贴图（缺失时返回 None）
        "atlas_graphite_base": optional_tex("textures/block/graphite_base.png"),
        "atlas_steel_post": optional_tex("textures/block/steel_post.png"),
        "atlas_steel_beam": optional_tex("textures/block/steel_beam.png"),
        "atlas_mica_window": optional_tex("textures/block/mica_window.png"),
        "atlas_mica_window_mica": optional_tex("textures/block/mica_window_mica.png"),
        "atlas_crystal_heater": optional_tex("textures/block/crystal_heater.png"),
        # 2026-11-22：直拉炉封闭钢塔外壳
        "atlas_steel_shell": optional_tex("textures/block/steel_shell.png"),
        # 2026-11-22：Create 传动轴（BER 的 station_shaft）—— 直接从 Create jar
        # 读它自己的两张贴图，保证游戏内观感 1:1。
        "atlas_shaft": old.tex_zip(
            CREATE_JAR, "assets/create/textures/block/axis.png"),
        "atlas_shaft_end": old.tex_zip(
            CREATE_JAR, "assets/create/textures/block/axis_top.png"),
        "atlas_bearing": old.tex_zip(
            CREATE_JAR, "assets/create/textures/block/andesite_casing.png"),
    }
    for iid in SPRITE_ITEMS:
        src = item_b64(iid)
        if src:
            tex["item:" + iid] = src
    return tex


def render():
    os.makedirs(OUT_DIR, exist_ok=True)
    tex = build_tex()
    models = build_models()
    furnaces = build_furnaces()
    with open(TEMPLATE_FILE, encoding="utf-8") as fp:
        page = fp.read()

    replacements = {
        "__TEX__": json.dumps(tex, ensure_ascii=False, separators=(",", ":")),
        "__MODELS__": json.dumps(models, ensure_ascii=False, separators=(",", ":")),
        "__SCENES__": json.dumps(SCENE_DATA, ensure_ascii=False, separators=(",", ":")),
        "__FURNACES__": json.dumps(furnaces, ensure_ascii=False, separators=(",", ":")),
        "__PART_NAMES__": json.dumps(BLOCK_NAMES, ensure_ascii=False, separators=(",", ":")),
        "__SELFTEST_BADGE__": SELFTEST_COUNT,
        "__FLOW_MAIN__": build_flow_main(),
        "__FLOW_MASK__": build_flow_mask(),
        "__UP_CARDS__": build_cards("up", UPSTREAM),
        "__FRONT_CARDS__": build_cards("front", FRONTEND),
        "__MASK_CARDS__": build_cards("mask", MASK),
        "__BACK_CARDS__": build_cards("back", BACKEND),
        "__GALLERY__": build_gallery(),
        "__GUI__": build_gui(),
        "__HANDCRAFT__": build_handcraft(),
        "__USES__": build_uses(),
        "__FURNACE_CONSOLES__": build_furnace_consoles(furnaces),
        "__FURNACE_FACTS__": build_furnace_facts(furnaces),
    }
    for token, value in replacements.items():
        page = page.replace(token, value)

    with open(OUT, "w", encoding="utf-8", newline="\n") as fp:
        fp.write(page)

    size_kb = len(page.encode("utf-8")) / 1024.0
    print("OK -> %s（%.1f KB）" % (OUT, size_kb))
    print("     贴图 %d 张，模型 %d 个，站点 %d 个"
          % (len(tex), len(models), sum(len(v) for v in SCENE_DATA.values())))
    self_check(page)


def self_check(page):
    problems = []

    # 1) 不允许外部相对路径
    for match in re.finditer(r'src="([^"]+)"', page):
        src = match.group(1)
        if src.startswith("data:"):
            continue
        if src.startswith("https://unpkg.com/three@0.128.0/"):
            continue
        problems.append("非自包含 src：%s" % src[:80])

    # 2) 每个 img 的 base64 非空
    for match in re.finditer(r'<img\b[^>]*\bsrc="data:image/png;base64,([^"]*)"', page):
        if not match.group(1).strip():
            problems.append("空 base64 贴图")

    empty = page.count('src="data:image/png;base64,"')
    if empty:
        problems.append("发现 %d 个空 base64 img" % empty)

    # 3) three.js 两条 CDN 都在
    if 'src="https://unpkg.com/three@0.128.0/build/three.min.js"' not in page:
        problems.append("缺少 three.min.js CDN")
    if 'src="https://unpkg.com/three@0.128.0/examples/js/controls/OrbitControls.js"' not in page:
        problems.append("缺少 OrbitControls CDN")

    # 4) 模板占位符不能漏
    leftovers = re.findall(r"__[A-Z_]{3,}__", page)
    if leftovers:
        problems.append("未替换的占位符：%s" % ", ".join(sorted(set(leftovers))))

    # 5) 大小 < 16 MB
    size = len(page.encode("utf-8"))
    if size >= 16 * 1024 * 1024:
        problems.append("页面 %.1f MB，超过 16MB" % (size / 1024 / 1024))

    print("     自检：%d 个 img，%d 个 data URI，%.2f MB"
          % (len(re.findall(r"<img\b", page)),
             len(re.findall(r"data:image/png;base64,", page)),
             size / 1024 / 1024))
    if problems:
        print("     自检失败：")
        for p in problems[:20]:
            print("       -", p)
        raise SystemExit(1)
    print("     自检通过：无外部相对路径 / base64 非空 / three.js CDN 存在 / 无占位符残留")


if __name__ == "__main__":
    render()

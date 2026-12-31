# -*- coding: utf-8 -*-
"""
机械动力：工法 · 木质研究桌（前期单方块研究终端）· 设计方案 + 3D 预览 —— 幂等生成器

  python 预览/木质研究桌-20261228/gen_preview.py

读取：
  _work/template.html   页面骨架（占位：/*__THREE_JS__*/ /*__DESK_DATA__*/ /*__APP_JS__*/ 与 <!--__...__--> 内容块）
  _work/app.js          3D 场景 + 交互脚本
  _work/three.min.js    本地 Three.js r128（取自 预览/数据线场景-20261228/_work/three.min.js）
  _work/texgen.py       16×16 逐面像素贴图（确定性生成 + 校验）
  _work/deskdata.py     三种造型（A/B/C）的 element 表 + 几何自查
  src/main/resources/data/unit_operations/research_tree.json（节点 / 档位 / 成本 / 门禁 —— 现读）
  src/main/java/.../research/ResearchTuning.java          公式常量（现读）
  src/main/java/.../multiblock/{Transistor,Minicomputer}ComputerLayout.java / MinicomputerLayout.java
  src/main/java/.../client/ManualLayout.java              手册机器页数（现读）
只写本目录：index.html 与 _work/textures.json（重复运行逐字节一致）。
"""
import glob
import html
import json
import os
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "_work")
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SRC = os.path.join(ROOT, "src", "main", "resources")
JAVA = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations")

sys.path.insert(0, WORK)
import texgen      # noqa: E402
import deskdata    # noqa: E402


def read(p):
    with open(p, "r", encoding="utf-8") as f:
        return f.read()


def e(s):
    return html.escape(str(s), quote=True)


def jnum(src, name, integer=False):
    pat = r"\b" + re.escape(name) + r"\s*=\s*([0-9]+(?:\.[0-9]+)?)\s*(?:[dDfFlL])?\s*;"
    m = re.search(pat, src)
    if not m:
        raise SystemExit("[gen_preview] 常量未找到：%s" % name)
    return int(float(m.group(1))) if integer else float(m.group(1))


def fmt2(v):
    return ("%.2f" % v).rstrip("0").rstrip(".") if isinstance(v, float) else str(v)


# ═══════════════════════════════════════════════════════════════════════════
# 1) 现读仓库真值
# ═══════════════════════════════════════════════════════════════════════════
tree = json.loads(read(os.path.join(SRC, "data/unit_operations/research_tree.json")))
nodes = tree["nodes"]
root_node = [n for n in nodes if n.get("root")][0]
research_nodes = [n for n in nodes if not n.get("root")]
NODE_COUNT = len(nodes)
RESEARCH_COUNT = len(research_nodes)
GATES = sum(len(n.get("unlock", {}).get("recipes", [])) for n in nodes)
RECIPE_FILES = sorted(glob.glob(os.path.join(SRC, "data/unit_operations/recipe/*.json")))
RECIPE_COUNT = len(RECIPE_FILES)
assert (NODE_COUNT, RESEARCH_COUNT) == (44, 43), (NODE_COUNT, RESEARCH_COUNT)
# 门禁数随研究树实时读盘（2026-12-28 14:57 盘面为 297；前期方案预览快照 14:49 时为 296）
TREE_MTIME = __import__("time").strftime("%Y-%m-%d %H:%M", __import__("time").localtime(
    os.path.getmtime(os.path.join(SRC, "data/unit_operations/research_tree.json"))))

tuning = read(os.path.join(JAVA, "research/ResearchTuning.java"))
SPEED_BASE = jnum(tuning, "SPEED_BASE")
SPEED_PER_CPU = jnum(tuning, "SPEED_PER_CPU")
TAPE_PER = jnum(tuning, "TAPE_SPEED_PER_COL")
SLOTS_PER_STORAGE = jnum(tuning, "SLOTS_PER_STORAGE", True)
SLOTS_MIN = jnum(tuning, "SLOTS_MIN", True)
FE_CAP_PER_PSU = jnum(tuning, "FE_CAP_PER_PSU", True)
FE_CAP_MIN = jnum(tuning, "FE_CAP_MIN", True)
HEAT_BASE = jnum(tuning, "HEAT_CAP_BASE", True)
HEAT_PER_FAN = jnum(tuning, "HEAT_CAP_PER_FAN", True)
TEMP_IDLE = jnum(tuning, "TEMP_IDLE", True)
TEMP_PER_RANK = jnum(tuning, "TEMP_PER_RANK", True)
INITIAL_CARDS = jnum(tuning, "INITIAL_CARDS", True)
INITIAL_FE = jnum(tuning, "INITIAL_FE", True)
POWER_RATE = jnum(tuning, "POWER_RATE")

trans = read(os.path.join(JAVA, "multiblock/TransistorComputerLayout.java"))
mini = read(os.path.join(JAVA, "multiblock/MinicomputerLayout.java"))
T_HOST = [jnum(trans, "HOST_%s" % k, True) for k in ("CPU", "STORAGE", "PSU", "FANS", "TAPE")]
T_SIZE = [jnum(trans, "SIZE_%s" % k, True) for k in ("X", "Y", "Z")]
M_HOST = [jnum(mini, "HOST_%s" % k, True) for k in ("CPU", "STORAGE", "PSU", "FANS", "TAPE")]
M_SIZE = [jnum(mini, "SIZE_%s" % k, True) for k in ("X", "Y", "Z")]

manual_src = read(os.path.join(JAVA, "client/ManualLayout.java"))
_mk_block = manual_src.split("MACHINE_CONTENT_KEYS = {")[1].split("};")[0]
_mk_block = re.sub(r"//[^\n]*", "", _mk_block)
MANUAL_PAGES = len(re.findall(r"\b[A-Z][A-Z0-9_]{2,}\b", _mk_block))
# 手册页数随仓库实时读盘（2026-12-28 15:44 盘面已为 21 页：新增 COMPUTER_ARCHITECTURE 页；研究桌落盘后为第 MANUAL_PAGES+1 页）
assert 1 <= MANUAL_PAGES <= 99, MANUAL_PAGES
NEW_PAGE = MANUAL_PAGES + 1

# 桌面提案规格（常数）
DESK_SPEED = 0.5          # = SPEED_BASE + SPEED_PER_CPU × 0（cpu 列 0）
DESK_SLOTS = 1            # = max(SLOTS_MIN, 2 × 0)
DESK_MAX_RANK_FULL = 6    # 全树可研


def speed(cpu, tape):
    cpu = max(0, min(12, cpu))
    tape = max(0, min(8, tape))
    return (SPEED_BASE + SPEED_PER_CPU * cpu) * (1.0 + TAPE_PER * tape)


def slots(storage):
    return max(SLOTS_MIN, SLOTS_PER_STORAGE * max(0, min(10, storage)))


def fe_cap(psu):
    return max(FE_CAP_MIN, FE_CAP_PER_PSU * max(0, min(10, psu)))


def heat_cap(fans):
    return HEAT_BASE + HEAT_PER_FAN * max(0, min(12, fans))


def target_temp(rank, cpu):
    return TEMP_IDLE + TEMP_PER_RANK * max(0, rank) * (0.5 + cpu / 4.0)


S_DESK = speed(0, 0)
S_MINI = speed(M_HOST[0], M_HOST[4])
S_TRANS = speed(T_HOST[0], T_HOST[4])
assert abs(S_DESK - 0.5) < 1e-9 and abs(S_MINI - 3.0) < 1e-9 and abs(S_TRANS - 3.25) < 1e-9, (S_DESK, S_MINI, S_TRANS)
CAPS = {
    "desk": {"slots": slots(0), "fe": fe_cap(0), "heat": heat_cap(0)},
    "mini": {"slots": slots(M_HOST[1]), "fe": fe_cap(M_HOST[2]), "heat": heat_cap(M_HOST[3])},
    "trans": {"slots": slots(T_HOST[1]), "fe": fe_cap(T_HOST[2]), "heat": heat_cap(T_HOST[3])},
}

# 档位统计
ranks = {}
for n in research_nodes:
    r = n["rank"]
    d = ranks.setdefault(r, {"nodes": 0, "sec": 0, "cards": 0, "fe": 0, "ids": []})
    d["nodes"] += 1
    d["sec"] += n["cost"]["seconds"]
    d["cards"] += n["cost"]["cards"]
    d["fe"] += n["cost"]["fe"]
    d["ids"].append(n["id"])
TOTAL = {k: sum(ranks[r][k] for r in ranks) for k in ("nodes", "sec", "cards", "fe")}
TOTAL["card_batches"] = TOTAL["cards"] / 4.0
assert TOTAL["nodes"] == 43 and TOTAL["sec"] == 3345 and TOTAL["cards"] == 344 and TOTAL["fe"] == 400000, TOTAL

rank1_nodes = [n for n in research_nodes if n["rank"] == 1]
rank12 = sum(ranks[r]["nodes"] for r in ranks if r <= 2)
assert len(rank1_nodes) == 8 and rank12 == 20, (len(rank1_nodes), rank12)

# 贴图 / 模型
TEX = texgen.build(strict=True)
bulk = deskdata.build_all()
FORMS = bulk["forms"]
AUDIT = bulk["report"]
for fid in ("A",):
    assert AUDIT[fid]["solid_ok"], (fid, AUDIT[fid])
assert len(FORMS) == 1 and len(FORMS["A"]) == 1 and FORMS["A"][0]["box"] == [0, 0, 0, 16, 16, 16]
assert len(TEX) == 9 and set(TEX.keys()) == {"bench_top", "bench_north", "bench_east", "bench_south",
                                             "bench_west", "bench_bottom", "g_planks", "g_grass", "g_dirt"}

# ═══════════════════════════════════════════════════════════════════════════
# 2) 页面各块
# ═══════════════════════════════════════════════════════════════════════════
BADGES = ("""
<span class="badge ok">造型推荐：<b>A 全方块 16³</b>（单元素 · 四面抽屉 + 台面细节全在 6 张 16×16 贴图里）</span>
<span class="badge">方块 id <b>unit_operations:research_desk</b> · 木质研究桌（朴素全方块工作台）</span>
<span class="badge">配方 <b>3 木板 + 书 + 2 木棍</b> · 零研究零门禁</span>
<span class="badge ok">速度 <b>×0.5</b>（rank1 90 s / rank6 300 s）· <b>免 FE / 免过热</b> · 队列 <b>1 槽</b></span>
<span class="badge">复用 <b>ResearchTerminalHost</b> 界面 · 世界共享 <b>ResearchSavedData</b></span>
<span class="badge">研究树 <b>%d</b> 节点 / <b>%d</b> 门禁（读盘 %s）· 研究桌 <b>+0 节点 +0 门禁</b></span>
<span class="badge warn">6 张面贴图（16×16 手绘 · 细节全在 2D）· 实装量 ~1.5–2 天</span>
""" % (NODE_COUNT, GATES, TREE_MTIME))

# ── 贴图摊平 ────────────────────────────────────────────────────────────────
NOTE = {
    "bench_top": "台面俯视（重画 · 7 色：木 h/l/b/d + 纸 P + 墨 k + 黄铜 r）：4 条错缝木板（顶光 / 亮 / 基 / 缝 + 2px 顺纹短划 + 错缝竖缝）+ "
                 "3 处克制的锯口（2px 深色对）+ 1 个 2×2 铅笔角标；上左 = 摊开的图纸（纸底 + 2×2 黄铜夹 + 标题行 + 2×2 示意图 + 2 行字迹 + 底线）；"
                 "上右 = 墨水瓶（铜口 1 行 + 墨身 2×2）；中右 = 笔（黄铜尖 2px + 墨杆 3px）；右下 = 手锯剪影（锯柄 3×2 + 锯片 2×4）；"
                 "下左 = 黄铜尺条（10px 贴底边）。图像上方 = 方块正面（北）；主次分明：左边纸 / 右边瓶笔锯 / 底边尺。",
    "bench_north": "北面 / 正面（抽屉面 ① · 7 色）：厚台沿 4 行（顶光 / 亮 + 2px 木纹 / 基 + 2px 暗纹 + 阴影，带 2×2 崩口）+ "
                   "单抽屉（2px 深框 + 亮面 + 4 处 2px 基色木纹 + 居中 4×2 黄铜拉手：上基色下高光）+ 底部两角画腿 / 中间画暗部（WOOD_S）。",
    "bench_east": "东面（抽屉面 ③ · 7 色）：厚台沿 + 单抽屉（竖向 2px 木纹 + 偏上的 4×2 黄铜拉手 + 下方 2×2 黄铜锁牌）+ 底部两角腿 / 暗部。",
    "bench_south": "南面 / 背面（抽屉面 ② · 7 色）：厚台沿 + 上下两层窄抽屉（各 2px 深框 + 亮面 + 2×2 木纹 + 居中 2×2 黄铜拉手 上基色下高光）+ 底部两角腿 / 暗部。",
    "bench_west": "西面（抽屉面 ④ · 7 色）：厚台沿 + 单抽屉（2px 木纹 + 偏左 4×2 黄铜拉手）+ 底部横档（亮 / 影 2 行）+ 两角腿 / 暗部。",
    "bench_bottom": "底面俯视：4 行错缝木板 + 四角 3×3 深色腿根（3 色）。",
    "g_planks": "场景布景：工坊木地板（色调比台面更浅更灰，避免与台体混淆）。",
    "g_grass": "场景布景：草皮（2×2 明暗簇）。",
    "g_dirt": "场景布景：泥土（2×2 明暗簇）。",
}
KIND_ZH = {"bench": "工作台面贴图", "scene": "场景布景"}
tex_order = ["bench_top", "bench_north", "bench_east", "bench_south", "bench_west", "bench_bottom",
             "g_planks", "g_grass", "g_dirt"]
assert set(tex_order) == set(TEX.keys()) and len(tex_order) == len(TEX) == 9
tex_cards = []
for n in tex_order:
    v = TEX[n]
    tex_cards.append(
        '<div class="texcard" data-kind="%s">'
        '<div class="texwrap"><img data-tex="%s" alt="%s" width="256" height="256"></div>'
        '<div class="tn">%s <span class="muted small mono">%s</span></div>'
        '<div class="tm">%s · <b>%d 色</b> · 最大通道 %d · 孤立像素 %d</div>'
        '<div class="tm" style="text-align:left;margin-top:5px">%s</div>'
        '</div>' % (
            e(v["kind"]), e(n), e(v["title"]), e(v["title"]), e(n),
            e(KIND_ZH[v["kind"]]), v["colors"], v["max_ch"], v["isolated"], e(NOTE[n])))
TEX_SHEET = "\n".join(tex_cards)

# ── §三 外观设计 ─────────────────────────────────────────────────────────────
form_rows = []
for fid in ("A",):
    f = deskdata.FORMS[fid]
    form_rows.append(
        '<tr class="rec-row"><td><b>%s</b> <span class="chip ok">推荐 / 默认</span><br><span class="small muted">%s</span></td>'
        '<td class="num">%d</td><td>%s</td><td>%s</td></tr>' % (
            e(f["short"]), e(f["tag"]), len(FORMS[fid]),
            "0..16（满格 16³：顶 y=16；六面各贴整张 16×16）",
            e("朴素全方块工作台：四面抽屉 + 台面细节贴图；落地面可无缝拼接，检查最省事（单元素 6 面）")))

FACE_ROWS = [
    ("up", "顶面", "bench_top", "台面：错缝木板 + 锯口 / 铅笔痕 + 摊开图纸 / 墨水瓶 / 笔 / 黄铜尺 / 手锯剪影"),
    ("north", "北面（正面）", "bench_north", "抽屉面 ①：单抽屉 + 居中 4×2 黄铜拉手 + 底部两角腿 / 暗部"),
    ("east", "东面", "bench_east", "抽屉面 ③：单抽屉 + 偏上 4×2 黄铜拉手 + 2×2 黄铜锁牌 + 底部两角腿 / 暗部"),
    ("south", "南面（背面）", "bench_south", "抽屉面 ②：上下两层窄抽屉（各 2×2 黄铜拉手）+ 底部两角腿 / 暗部"),
    ("west", "西面", "bench_west", "抽屉面 ④：单抽屉 + 偏左 4×2 黄铜拉手 + 底部横档 + 两角腿 / 暗部"),
    ("down", "底面", "bench_bottom", "错缝木板 + 四角 3×3 腿根"),
]
face_rows = ["<tr><td class='mono'>%s</td><td>%s</td><td class='mono'>%s</td><td>%s</td></tr>" % (
    e(k), e(zh), e(tx), e(desc)) for k, zh, tx, desc in FACE_ROWS]

el_rows = [
    "<tr class='rec-row'><td class='mono'>bench.full</td><td class='mono'>[0, 0, 0] → [16, 16, 16]</td>"
    "<td class='mono'>bench_top</td><td>唯一一个 element：16×16×16 满格；6 面各贴整张 16×16（面 ↔ 贴图见下表）；无任何 3D 小件 / 腿 / 底板</td></tr>"
]

audit_rows = []
for fid in ("A",):
    a = AUDIT[fid]
    audit_rows.append(
        "<tr class='rec-row'><td>%s</td><td class='num'>%d</td><td class='num'>%d</td><td class='num'>%d</td>"
        "<td class='mono'>%s</td><td class='%s'>%s</td></tr>" % (
            fid, a["elements"], a["overlap"], len(a["coplanar"]),
            e(str(a["bounds"])), "ok-t" if a["solid_ok"] else "bad-t",
            "通过（不穿模 / 同向共面 = 0 / 包围盒 0..16）" if a["solid_ok"] else "不通过"))

PAL_KEYS = ["WOOD_S", "WOOD_D", "WOOD_B", "WOOD_L", "WOOD_H", "PAPER", "INK", "BRASS", "BRASS_H"]
pal_rows = []
for k in PAL_KEYS:
    hx, note = texgen.PALETTE[k]
    pal_rows.append("<tr><td class='mono'>%s</td><td><span style='display:inline-block;width:16px;height:16px;"
                    "vertical-align:-3px;border:1px solid var(--line);border-radius:3px;background:%s'></span> "
                    "<code>%s</code></td><td>%s</td></tr>" % (k, hx, hx, e(note)))

# 贴图校验表
tex_audit_rows = []
for n in tex_order:
    v = TEX[n]
    ok = 3 <= v["colors"] <= 7 and v["max_ch"] <= 238 and v["isolated"] == 0
    tex_audit_rows.append(
        "<tr><td class='mono'>%s</td><td>%s</td><td>%s</td><td class='num'>%d</td><td class='num'>%d</td>"
        "<td class='num'>%d</td><td class='%s'>%s</td></tr>" % (
            n, e(KIND_ZH[v["kind"]]), e(v["title"]), v["colors"], v["max_ch"], v["isolated"],
            "ok-t" if ok else "bad-t", "过" if ok else "不过"))

APPEAR = """
<h2 id="s-appear">三、外观设计（朴素全方块工作台 · 单方块）</h2>
<div class="callout wood">
  <div class="t">第四版改动：按用户反馈「四个面都用抽屉，台面再修一下，用全方块的」重做</div>
  <b>造型统一为 A 全方块 16³</b>（单个 element，原版工作台式体量；上一版 B / C 的 3D 腿 / 底板 / 抽屉板 element 全部去掉）。
  <b>北 / 南 / 东 / 西 四个侧面全部画成抽屉面</b>：北 = 单抽屉 + 居中 4×2 黄铜拉手；南 = 上下两层窄抽屉（各 2×2 黄铜拉手）；东 = 单抽屉 + 偏上拉手 + 2×2 黄铜锁牌；西 = 单抽屉 + 偏左拉手 + 底部横档 —— 四张同风格但不同版式、不是逐像素复制；四面底部两角都画了桌腿、中间画暗部（只作立面呈现）。
  <b>台面重画得更干净</b>：错缝木板 + 2px 顺纹 + 3 处克制的锯口 + 1 个 2×2 铅笔角标；上左摊开图纸（黄铜夹 + 标题 + 2×2 示意图 + 字迹 + 底线），上右墨水瓶，中右笔，右下手锯剪影，下左黄铜尺条 —— 主次分明、不挤成一团。
  方块 id / 名 / 功能 / 配方都不变（仍是 <code>research_desk</code> 木质研究桌）。
</div>
<div class="grid2">
  <div class="card accent-wood">
    <div class="card-head"><h3>命名与基础属性（不变）</h3><span class="chip wood">id 提案</span></div>
    <dl class="kv">
      <dt>方块 id</dt><dd><code>unit_operations:research_desk</code>（单方块，不叫 terminal）</dd>
      <dt>中文名</dt><dd><b>木质研究桌</b>（方块名 / 创造栏 / 手册页标题）；造型 = 朴素全方块工作台</dd>
      <dt>English</dt><dd><b>Wooden Research Desk</b>（Workbench）</dd>
      <dt>方块状态</dt><dd><code>facing</code> 水平四向（四面都是抽屉面：正面 = 北 = 大拉手单抽屉；放下时朝玩家）</dd>
      <dt>属性</dt><dd><code>MapColor.WOOD</code> · 硬度 2.0 / 抗爆 3.0 · <code>SoundType.WOOD</code> · 斧可挖 · <code>noOcclusion()</code>（底边画了暗部 / 腿，模型是 16³ 但保持与低矮模型一致的非遮挡口径）· <code>pushReaction(BLOCK)</code></dd>
      <dt>轮廓 / 碰撞</dt><dd>两者都 <code>Shapes.block()</code>（满格 1×1×1；全方块模型与碰撞天然一致）</dd>
      <dt>渲染</dt><dd><code>RenderShape.MODEL</code>（静态模型，无 BER）</dd>
      <dt>掉落</dt><dd>自掉 1 个（无内部物品）</dd>
      <dt>归属</dt><dd>创造页 <code>computing</code> 最前；手册第 __NEWPAGE__ 页；JEI 不需要额外信息页；<b>不需要蓝图</b></dd>
    </dl>
  </div>
  <div class="card accent-good">
    <div class="card-head"><h3>为什么推荐 A（朴素全方块工作台，细节全在贴图）</h3><span class="chip ok">推荐</span></div>
    <ul>
      <li><b>最朴素、最像原版工作台</b>：单个 16³ 元素，没有一处 3D 小件 / 腿 / 底板；轮廓就是扎实的一块，落地面可无缝拼接成排（工作坊里并排放也不穿帮）。</li>
      <li><b>四面都是抽屉面</b>：不管你转到哪一面，看到的都是一张工作台抽屉正面 —— 北（大拉手单抽屉）/ 南（双层窄抽屉）/ 东（高拉手 + 黄铜锁牌）/ 西（偏左拉手 + 底部横档）；风格统一、版式各不相同，绕一圈有细节可看。</li>
      <li><b>台面重画得更干净</b>：木板错缝 + 顺纹只留 2px 短划；锯口 / 铅笔痕克制；图纸 / 墨水瓶 / 笔 / 黄铜尺 / 手锯剪影各占一角，主次分明（左边纸、右边瓶笔锯、底边尺）。</li>
      <li><b>细节全在 2D 且过关</b>：6 张 16×16 逐面手绘，每张 3–7 色、逐通道 ≤238（最亮黄铜高光 236）、孤立像素 0；不复制 / 不拉伸原版木板。</li>
      <li><b>实装最省</b>：模型只有 1 个 element + 6 个面贴图，不用写 UV 子区、不用逐盒对位；检查脚本 / 碰撞 / 掉落都最简单。</li>
    </ul>
  </div>
</div>

<h3>形态（Q1 默认 A）</h3>
<div class="tbl-wrap"><table class="compact">
<tr><th>方案</th><th class="num">element</th><th>高度分布（像素）</th><th>评价</th></tr>
__FORM_ROWS__
</table></div>
<div class="callout good">
  <div class="t">默认推荐：A 全方块 16³（1 个 element，6 面各贴整张 16×16）</div>
  ① <code>bench.full [0,0,0 → 16,16,16]</code>，无任何 3D 小件；② 四面抽屉（北 / 南 / 东 / 西）+ 干净台面 + 底面木板 / 腿根，全部在 6 张贴图里；
  ③ 上一版 B（厚桌面 + 4 腿 + 下层底板 + 抽屉板）/ C 已按反馈去掉 3D element，如仍想要「桌面 + 4 腿」对照形态，见 Q1-B（默认不做）。
</div>

<h3>element 表（像素坐标，0..16；共 1 盒）</h3>
<div class="tbl-wrap"><table class="compact">
<tr><th>element</th><th>box [x0,y0,z0] → [x1,y1,z1]</th><th>顶面贴图</th><th>说明</th></tr>
__EL_ROWS__
</table></div>
<h4>6 面 ↔ 贴图映射</h4>
<div class="tbl-wrap"><table class="compact">
<tr><th>面（模型 / 方块状态）</th><th>方位</th><th>贴图</th><th>内容</th></tr>
__FACE_ROWS__
</table></div>

<h3>几何自查（生成器逐对断言；对应 <code>工具/check_model_solid.py</code> 的判据口径）</h3>
<div class="tbl-wrap"><table class="compact">
<tr><th>方案</th><th class="num">element</th><th class="num">体积重叠对</th><th class="num">同向共面（重叠面积 &gt; 0）</th><th>包围盒（像素）</th><th>结论</th></tr>
__AUDIT_ROWS__
</table></div>
<p class="small muted">注意：这是离线自查；实装时模型 JSON 由本页 <code>_work/deskdata.py</code> 直接落盘（单个 element + 6 个面各 uv [0,0,16,16]），再跑 <code>check_model_solid.py --all</code> / <code>check_model_faces.py</code> / <code>check_model_uv.py</code> / <code>check_blockstates.py</code> / <code>check_lang_keys.py</code> 全套。</p>

<h3>贴图设计（6 张 16×16 逐面手绘 · 细节清单）</h3>
<div class="grid">
  <div class="card"><h3>顶面 <code>bench_top</code>（7 色 · 重画）</h3><p class="small">4 条错缝木板（顶光 / 亮 / 基 / 缝 + 2px 顺纹短划 + 错缝竖缝）；3 处克制的锯口（2px 深色对）+ 1 个 2×2 墨色铅笔角标；<b>上左</b>摊开的图纸（纸底 + 2×2 黄铜夹 + 标题行 + 2×2 示意图 + 2 行字迹 + 底线）；<b>上右</b>墨水瓶（黄铜口 + 2×2 墨身）；<b>中右</b>笔（黄铜尖 + 墨杆）；<b>右下</b>手锯剪影（锯柄 3×2 + 锯片 2×4）；<b>下左</b>黄铜尺条（10px 贴底边）。</p></div>
  <div class="card"><h3>北面 <code>bench_north</code>（抽屉面 ① · 7 色）</h3><p class="small">厚台沿 4 行（顶光 / 亮 + 2px 木纹 / 基 + 2px 暗纹 / 阴影，2×2 崩口）；单抽屉（2px 深框 + 亮面 + 4 处 2px 木纹 + 居中 4×2 黄铜拉手上基色下高光）；底部两角画腿 / 中间暗部。</p></div>
  <div class="card"><h3>南面 <code>bench_south</code>（抽屉面 ②）· 东面 <code>bench_east</code>（③）</h3><p class="small">南面：上下两层窄抽屉，各 2px 深框 + 2×2 木纹 + 居中 2×2 黄铜拉手；东面：单抽屉 + 竖向 2px 木纹 + 偏上 4×2 拉手 + 下方 2×2 黄铜锁牌。都带底部两角腿 / 暗部。</p></div>
  <div class="card"><h3>西面 <code>bench_west</code>（抽屉面 ④）· 底面 <code>bench_bottom</code></h3><p class="small">西面：单抽屉 + 偏左 4×2 黄铜拉手 + 底部横档（亮 / 影 2 行）+ 两角腿 / 暗部；底面：4 行错缝木板 + 四角 3×3 深色腿根（3 色）。</p></div>
</div>
<p class="small muted">全套 9 张贴图（方块本体 6 张 + 场景布景 3 张）逐张过校验：<b>3–7 色</b>、<b>逐通道 ≤238</b>（最亮是黄铜高光 236）、<b>孤立像素 0</b>（每个像素 4 邻域至少一个同色邻居；线条 / 木纹 / 拉手 / 剪影全部 ≥2px 成对或成块）。</p>
<div class="tbl-wrap"><table class="compact">
<tr><th>贴图</th><th>类别</th><th>标题</th><th class="num">色数</th><th class="num">最大通道</th><th class="num">孤立像素</th><th>校验</th></tr>
__TEX_AUDIT_ROWS__
</table></div>

<h3>色板（表内为方块面贴图用色；场景布景 3 组色见贴图区）</h3>
<div class="tbl-wrap"><table class="compact">
<tr><th>键</th><th>色值</th><th>用途</th></tr>
__PAL_ROWS__
</table></div>
"""

APPEAR = (APPEAR.replace("<!--APPEAR-->\n", "")
          .replace("__FORM_ROWS__", "\n".join(form_rows))
          .replace("__EL_ROWS__", "\n".join(el_rows))
          .replace("__FACE_ROWS__", "\n".join(face_rows))
          .replace("__AUDIT_ROWS__", "\n".join(audit_rows))
          .replace("__TEX_AUDIT_ROWS__", "\n".join(tex_audit_rows))
          .replace("__PAL_ROWS__", "\n".join(pal_rows)))

# ── §四 功能设计 ─────────────────────────────────────────────────────────────
rank_rows = []
for r in sorted(ranks):
    d = ranks[r]
    sec = d["sec"] / d["nodes"]
    rank_rows.append(
        "<tr><td>rank %d</td><td class='num'>%d</td><td class='num'>%d</td>"
        "<td class='num'><b>%s</b></td><td class='num'>%s</td><td class='num'>%s</td>"
        "<td class='num'>%d</td><td class='num'>%s</td></tr>" % (
            r, d["nodes"], sec, fmt2(sec / S_DESK), fmt2(sec / S_MINI), fmt2(sec / S_TRANS),
            d["cards"] // d["nodes"], "{:,}".format(d["fe"] // d["nodes"])))

rank1_rows = []
order1 = ["leaching_vat", "electrolysis", "arc_smelting", "chemical_engineering",
          "organic_chemicals", "lathe", "atmosphere_collector", "bottling_station"]
rank1_map = {n["id"]: n for n in rank1_nodes}
assert set(order1) == set(rank1_map), sorted(rank1_map)
WHAT = {
    "leaching_vat": "浸出槽中控台 + 10 条酸/碱浸（12 矿 ×2~3 倍）+ 2 条水浸（锡石 / 硼砂）= %d 条 → 第一台「能翻倍产量」的机器从桌上开锁" % len(rank1_map["leaching_vat"]["unlock"]["recipes"]),
    "electrolysis": "电解水（O₂/H₂）+ 氯碱（Cl₂/H₂/NaOH）+ 电解铜 + 电解钕（%d 条）→ 化学池 / 电解池 / 电弧炉的 P0 线路钥匙" % len(rank1_map["electrolysis"]["unlock"]["recipes"]),
    "arc_smelting": "电弧炉石墨粉（煤×4）+ 冶金硅锭（%d 条）→ 石墨电极 / 小型机原料（silicon_ingot）" % len(rank1_map["arc_smelting"]["unlock"]["recipes"]),
    "chemical_engineering": "硫酸 / 盐酸 / 磷酸 / 硼酸 / 冷却液 / 煤焦油 / 苯酚 / 甲醛 / 酚醛树脂 等 %d 条（含小型机 novolak_resin；若采纳 P0 放行包则移出 5 条）" % len(rank1_map["chemical_engineering"]["unlock"]["recipes"]),
    "organic_chemicals": "control_pcb 链 %d 条 → 32 台中控台 + 小型机终端/内存/读卡机（小型机的硬前置）" % len(rank1_map["organic_chemicals"]["unlock"]["recipes"]),
    "lathe": "车床中控台 + 车床件（主轴 / 滚珠丝杠 / 车刀，共 %d 条）→ 卧式铣床入口" % len(rank1_map["lathe"]["unlock"]["recipes"]),
    "atmosphere_collector": "大气收集器中控台 + 空气收集（%d 条；P1 气体线起点）" % len(rank1_map["atmosphere_collector"]["unlock"]["recipes"]),
    "bottling_station": "灌装台中控台 + %d 条灌装配方（P1 气体 / 液体灌装）" % len(rank1_map["bottling_station"]["unlock"]["recipes"]),
}
for i, nid in enumerate(order1, 1):
    n = rank1_map[nid]
    rank1_rows.append(
        "<tr%s><td class='num'>%d</td><td><b>%s</b><br><span class='mono small muted'>%s</span></td>"
        "<td>%s</td><td class='num'>%d 卡</td><td class='num'>90 s</td><td>%s</td></tr>" % (
            ' class="rec-row"' if i <= 3 else "", i, e(n["title"]), e(nid),
            e("、".join(n["prereq"])), n["cost"]["cards"], e(WHAT[nid])))

FUNC = """
<h2 id="s-func">四、功能设计：前期单方块研究入口</h2>
<div class="callout">
  <div class="t">一句话定位</div>
  <b>便宜、木工时代可造的单方块研究终端（造型 = 木工工作台）</b>：让玩家在第 1 天就能打开 44 节点研究树，先点 rank1 节点；它<b>免 FE、免过热、只有 1 个队列槽、速度 ×0.5</b>，是「渐进式增强」的入口——后期换成 1980 年代小型机（×3.0）或晶体管主机（×3.25）只是更快，不是从 0 开始。进度<b>完全复用世界共享的 <code>ResearchSavedData</code></b>（done + queue），和两台大机器互通；在桌上排的队，主机可以接着跑，反过来也一样。
</div>
<div class="grid2">
  <div class="card accent-good"><div class="card-head"><h3>规则总表（推荐默认）</h3><span class="chip ok">默认</span></div>
    <dl class="kv">
      <dt>可研范围</dt><dd><b>全部 43 个可研节点</b>（rank 1–6）；根节点 <code>basic_computing</code> 在新世界里本就恒为已完成（<code>ResearchState</code> 构造 / <code>restore</code> 都补回），桌面打开即「基础计算 已完成」，不耗卡 / FE / 时间</dd>
      <dt>速度</dt><dd><b>×0.5</b>（<code>speedMultiplier(0) = 0.5 + 0.25×0</code>，直接复用公式）：rank1 45 s → <b>90 s</b>；rank6 150 s → <b>300 s</b></dd>
      <dt>队列</dt><dd><b>1 槽</b>（<code>queueSlots(0) = max(1, 0) = 1</code>）⇒ 一次只排 1 项，完成即空，<b>天然「手动推进」</b>（不自动接下一项），不需要额外代码</dd>
      <dt>空白卡</dt><dd>照常扣（4 / 6 / 8 / 10 / 12 / 16 张），完成吐等量废卡；<b>直接扣 / 退玩家背包</b>的空白卡与废卡（桌面不存卡，无物品槽），4 张废卡仍可无序合成回 1 张纸</dd>
      <dt>电 / 热</dt><dd><b>免 FE、免过热</b>：不扣 FE、不检查缺电；温度恒 40 °C、不算过热 —— 桌面上没有「缺电 / 过热」两种停机，只有「缺卡」</dd>
      <dt>停机</dt><dd>缺卡（背包空白卡不够）→ 暂停，补卡后自动续；前置未完成 / 队列满 → 入队被拒（照旧）</dd>
      <dt>交互</dt><dd>空手右键：打开界面（<code>ModMenus.openResearchTerminal</code>，标题 = 木质研究桌）；潜行右键：聊天栏报状态（空闲 / 正在研究：节点 进度%% / 已完成 n 项）；Create 扳手右键：只报状态不打开；戴护目镜：状态 + 正在研究 + 队列 + 速度 ×0.50 + 免电</dd>
      <dt>存档</dt><dd>世界共享 done / queue 不变（<code>unit_operations_research.dat</code>）；桌面 BE 无需落盘状态（无卡 / 无 FE / 无温度）</dd>
      <dt>破坏</dt><dd>自掉 1 个方块（无内部物品；正在研究的那一项留在世界队列里，进度不丢，换主机可继续）</dd>
      <dt>门禁</dt><dd>研究桌配方<b>无门禁</b>（不在 <code>research_tree.json</code> 任何节点里）；研究桌本身<b>不加节点、不加门禁</b>（44 节点 / __GATES__ 门禁不变）；<b>朴素全方块工作台造型不改配方</b>（图纸 / 四面抽屉 / 锯剪影只是 2D 贴图细节，不额外收料）</dd>
    </dl>
  </div>
  <div class="card accent-blue"><div class="card-head"><h3>怎么接到现有代码（最小路径）</h3><span class="chip blue">复用</span></div>
    <ul>
      <li><b>同一个宿主接口</b>：新 BE <code>ResearchDeskBlockEntity implements ContainerData, IHaveGoggleInformation, ResearchTerminalHost</code>（不实现 <code>MultiblockController</code>，单方块没有结构校验）；菜单 <code>ResearchTerminalMenu</code> 客户端按 <code>BlockPos</code> 取 BE 时只认 <code>instanceof ResearchTerminalHost</code> ⇒ <b>零改菜单就能打开</b>同一个全屏 420×236 树界面（<code>ResearchTerminalScreen</code>）。</li>
      <li><b>同一个引擎</b>：BE 持有 <code>ResearchMachine</code>，新增「桌面模式」（<code>configureForDesk()</code>：cpu / storage / psu / fans / tape 全 0，<code>externalPower=false</code>；<code>tick()</code> 跳过 FE 扣费与过热检查，其余扣卡 / 完成 / 废卡 / 日志 / 新可研究事件全复用）。</li>
      <li><b>同一份进度</b>：每 tick <code>ensureWorldState(server)</code>（照晶体管 BE 的「SavedData 被 reset 换对象就重建 machine」写法），完成时 <code>data.setDirty()</code> + 完成掩码变了就 <code>ResearchSync.broadcast(server)</code>（JEI「需研究」提示即时放行）。</li>
      <li><b>卡片走玩家背包</b>：<code>ResearchTerminalHost</code> 加一个 default 重载 <code>handleMenuButton(Player, int)</code>（老宿主默认转旧方法，零改动）；菜单 <code>clickMenuButton</code> 调带 player 的版本。桌面 BE 在入队 / 启动前从该玩家背包数空白卡、开始任务时扣、完成时把废卡塞回背包（满了掉在桌旁）；<code>D_CARDS / D_SPENT</code> 报该玩家背包数量。</li>
      <li><b>界面桌面模式</b>：<code>ResearchTerminalMenu.hostKind()</code>（<code>be instanceof ResearchDeskBlockEntity</code> → 1；不需要动 37 个数据槽协议）。Screen 在桌面模式下：副题换成「手写推演 · 世界共享」，顶栏胶囊只留「速度 ×0.50 / 队列 n/1 / 免电 · 免过热」（FE / °C 两条隐藏），详情成本行的 <code>4 张 · 4,000 FE · 45 s</code> 改显 <code>4 张 · 免电 · 45 s（桌面 90 s）</code>。约 20–40 行，晶体管 / 小型机界面逐像素不变。</li>
    </ul>
  </div>
</div>
  <div class="card accent-warn" style="margin-top:2px"><div class="card-head"><h3>规则选项对比（待拍板 Q2 / Q3 / Q4 / Q5）</h3><span class="chip warn">可改</span></div>
    <div class="tbl-wrap" style="margin-top:4px"><table class="compact" style="min-width:0">
      <tr><th>选项</th><th>效果</th><th>代价 / 风险</th></tr>
      <tr class="rec-row"><td><b>全树 ×0.5</b>（建议）</td><td>43 节点都能点；全树 3,345 s 基准 → 6,690 s（111.5 分钟）</td><td>耐心玩家可「木桌通关」，小型机 / 主机只剩速度优势；但卡片总量 344 张（86 批）仍要备料</td></tr>
      <tr><td>全树 ×0.25</td><td>全树 13,380 s（3.7 小时）</td><td>更劝退；rank1 180 s 还行，rank6 600 s 没人等</td></tr>
      <tr><td>仅 rank1~2（20 节点）</td><td>桌面上限 = 研究 5 个 rank1 主干（leaching_vat / electrolysis / arc_smelting / chemical_engineering / organic_chemicals）后即可造小型机；rank3+ 必须上小型机 / 主机</td><td>要加 rank 上限拒绝 + 新 fault 码 + 文案；桌→小型机是硬门而不是加速；与「渐进式增强」口径略冲突</td></tr>
      <tr><td>仅 rank1（8 节点）</td><td>桌面只能开 P0/P1 起步层</td><td>8 个点完（12 分钟）桌子就闲置；硬门更早</td></tr>
    </table></div>
    <p class="small muted" style="margin:6px 0 0">建议 Q2=A（全树 ×0.5）：与「渐进式增强」口径一致、零额外准入代码（不新增 fault 码 / 文案 / 测试分支），且 1 槽 + 手动推进 + 86 批卡 + 111 分钟本身已足够劝退「只用木桌通关」。</p>
  </div>

<h3>升级对比表（现读布局常量复算）</h3>
<div class="tbl-wrap"><table class="compact">
<tr><th></th><th>研究桌（新）</th><th>1980 年代小型机（现状）</th><th>晶体管计算机主机（现状）</th></tr>
<tr><td><b>形态 / 结构格</b></td><td>单方块 1×1×1（A 全方块 16³ 单元素：四面抽屉 + 台面细节全在 6 张 16×16 贴图里；无 3D 小件 / 腿 / 底板）</td><td>5×5×4 多方块 · 52 结构格 + 48 自由格</td><td>32×5×15 多方块 · 1,288 结构格</td></tr>
<tr><td><b>合成 / 造价</b></td><td><b>3 木板 + 书 + 2 木棍</b>（零研究；朴素工作台造型不额外收料，细节全在贴图里）</td><td>7 条机械合成：终端 + 6 模块（control_pcb / 电解铜 / 冶金硅锭 / 酚醛树脂 / 石墨粉 / 电子管 / 铁板 / 黄铜板…）</td><td>9 条晶体管 + 通用件配方（前期方案减负后 ≈ 234 铁板 · 64 电子管 · 428 铜板 · 244 玻璃 · 180 玄武岩…）</td></tr>
<tr><td><b>速度倍率</b></td><td><b>×%s</b>（CPU 0 列 + 无磁带）</td><td>×%s（CPU %d 列 ×%s · 磁带 %d 列 ×%s）</td><td>×%s（CPU %d 列 ×%s · 磁带 %d 列 ×%s）</td></tr>
<tr><td><b>rank1 / rank6 有效时长</b></td><td><b>90 s / 300 s</b></td><td>%s s / %s s</td><td>%s s / %s s</td></tr>
<tr><td><b>队列槽位</b></td><td><b>%d</b>（一次一项、手动推进）</td><td>%d（存储 %d 列）</td><td>%d（存储 %d 列）</td></tr>
<tr><td><b>FE 上限 / 耗电</b></td><td><b>无 FE 接口 · 免电</b></td><td>%s FE · 每项按进度线性扣（初始 %s FE）</td><td>%s FE · 每项按进度线性扣（初始 %s FE）</td></tr>
<tr><td><b>散热 / 过热</b></td><td><b>无过热</b>（温度恒 40 °C）</td><td>散热上限 %d °C（风扇 %d 组）；rank6 目标 %s °C</td><td>散热上限 %d °C（风扇 %d 组）；rank6 目标 %s °C</td></tr>
<tr><td><b>卡片</b></td><td>扣玩家背包空白卡；完成退废卡进背包</td><td>控制器 2 格内部清单 + 物品口</td><td>控制器 2 格内部清单 + 物品口</td></tr>
<tr><td><b>界面</b></td><td colspan="3">三台共用同一个 <code>ResearchTerminalMenu</code> / <code>ResearchTerminalScreen</code>（<code>ResearchTerminalHost</code> 接口）+ 同一份世界共享 <code>ResearchSavedData</code>（<code>unit_operations_research.dat</code>）</td></tr>
<tr><td><b>定位</b></td><td>第 1 天 · 研究入口前移（渐进式增强的起点）</td><td>前期基础线路终点（电解 + 电弧 + 化学池之后）</td><td>巨构里程碑 / 后期加速</td></tr>
</table></div>
<p class="small muted">迷你 / 主机的列数、倍率、槽位、FE 上限、散热上限、目标温度都从 <code>ResearchTuning.java</code> / <code>MinicomputerLayout.java</code> / <code>TransistorComputerLayout.java</code> 现读后按公式复算（CPU 倍率 = %s + %s × 列；磁带每列 +%s%%；槽位 = max(%d, %d × 存储列)；FE 上限 = max(%d, %d × 电源列)；散热上限 = %d + %d × 风扇组；rank6 目标 = %d + %d × 6 × (0.5 + CPU/4)）。</p>

<h3>研究时长 / 成本按 rank（全树 %d 节点 · 现读 research_tree.json）</h3>
<div class="tbl-wrap"><table class="compact">
<tr><th>档位</th><th class="num">节点</th><th class="num">基准 s</th><th class="num">研究桌 ×%s</th><th class="num">小型机 ×%s</th><th class="num">主机 ×%s</th><th class="num">卡 / 项</th><th class="num">FE / 项</th></tr>
__RANK_ROWS__
<tr><td><b>全树合计</b></td><td class="num"><b>%d</b></td><td class="num"><b>%s s</b></td><td class="num"><b>%s s（%.1f 分钟）</b></td><td class="num">%s s（%.1f 分钟）</td><td class="num">%s s（%.1f 分钟）</td><td class="num"><b>%d 张</b></td><td class="num">%s</td></tr>
</table></div>
<p class="small muted">卡 = 空白打孔卡（<code>blank_punch_card</code>：纸 + 红石 + 铜锭 → 4 张，零门禁）。全树 344 张 = 86 批 = 258 纸 + 86 红石 + 86 铜锭；研究桌还免掉全树 400,000 FE。研究桌的 1 槽队列意味着「一项一项点」，上表是纯研究时间，不含备料 / 移动。</p>

<h3>界面：复用全屏研究终端 + 桌面模式标识（示意）</h3>
<div class="grid2">
  <div class="card accent-blue"><div class="card-head"><h3>桌面模式的顶栏 / 详情（提案）</h3><span class="chip blue">Screen 约 20–40 行分支</span></div>
    <div class="uimock">
      <div class="bar">
        <span class="ttl">RESEARCH TERMINAL <i>//</i> RESEARCH TREE</span>
        <span class="pill dim">手写推演 · 世界共享</span>
        <span class="pill amb">速度 ×0.50</span>
        <span class="pill">队列 0 / 1</span>
        <span class="pill">免电 · 免过热</span>
      </div>
      <div style="margin-top:8px" class="mrow"><span>前置</span><span>基础计算</span></div>
      <div class="mrow"><span>成本</span><span>4 张 · <b style="color:#3ddc97">免电</b> · 45 s（桌面 90 s）</span></div>
      <div class="mrow"><span>样件 · 解锁</span><span>石墨电极 ×1 · 解锁 13 条</span></div>
      <div class="mrow"><span>有效时长</span><span>90.0 s（基准 45 s · 速度 ×0.50）</span></div>
    </div>
    <p class="small muted" style="margin:8px 0 0">数据槽 37 个协议保持不变；Screen 通过 <code>menu.hostKind()</code>（<code>be instanceof ResearchDeskBlockEntity</code>）切文案，晶体管 / 小型机界面不动。</p>
  </div>
  <div class="card accent-warn"><div class="card-head"><h3>如果不改 Screen 会怎样（不推荐）</h3><span class="chip warn">诚实提醒</span></div>
    <ul>
      <li>副题会写死「晶体管主机 · 世界共享」；顶栏胶囊会显示 <code>FE 0 / 2000</code>、<code>40 °C / 55 °C</code>、<code>主机 0/0/0/0</code>；详情成本行仍写 <code>4,000 FE</code> —— 对一张木桌来说是明显的口径错误。</li>
      <li>所以要么加 <code>hostKind</code> 分支（推荐，20–40 行），要么 Q6 选 B 另做简版面板（重，不建议：44 节点树画布 / 详情 / 队列 / 日志全要重写）。</li>
    </ul>
  </div>
</div>
""" % (
    fmt2(S_DESK),
    fmt2(S_MINI), M_HOST[0], fmt2(SPEED_BASE + SPEED_PER_CPU * M_HOST[0]), M_HOST[4], fmt2(1 + TAPE_PER * M_HOST[4]),
    fmt2(S_TRANS), T_HOST[0], fmt2(SPEED_BASE + SPEED_PER_CPU * T_HOST[0]), T_HOST[4], fmt2(1 + TAPE_PER * T_HOST[4]),
    fmt2(45 / S_MINI), fmt2(150 / S_MINI), fmt2(45 / S_TRANS), fmt2(150 / S_TRANS),
    CAPS["desk"]["slots"], CAPS["mini"]["slots"], M_HOST[1], CAPS["trans"]["slots"], T_HOST[1],
    "{:,}".format(CAPS["mini"]["fe"]), "{:,}".format(int(INITIAL_FE)),
    "{:,}".format(CAPS["trans"]["fe"]), "{:,}".format(int(INITIAL_FE)),
    CAPS["mini"]["heat"], M_HOST[3], fmt2(target_temp(6, M_HOST[0])),
    CAPS["trans"]["heat"], T_HOST[3], fmt2(target_temp(6, T_HOST[0])),
    fmt2(SPEED_BASE), fmt2(SPEED_PER_CPU), fmt2(TAPE_PER * 100), SLOTS_MIN, SLOTS_PER_STORAGE,
    FE_CAP_MIN, FE_CAP_PER_PSU, HEAT_BASE, HEAT_PER_FAN, TEMP_IDLE, TEMP_PER_RANK,
    TOTAL["nodes"], fmt2(S_DESK), fmt2(S_MINI), fmt2(S_TRANS),
    # rank_rows 走 .replace("__RANK_ROWS__") 注入（不占 % 位）
    TOTAL["nodes"], "{:,}".format(TOTAL["sec"]), fmt2(TOTAL["sec"] / S_DESK), TOTAL["sec"] / S_DESK / 60,
    fmt2(TOTAL["sec"] / S_MINI), TOTAL["sec"] / S_MINI / 60,
    fmt2(TOTAL["sec"] / S_TRANS), TOTAL["sec"] / S_TRANS / 60,
    TOTAL["cards"], "{:,}".format(TOTAL["fe"]))
FUNC = FUNC.replace("__RANK_ROWS__", chr(10).join(rank_rows))

# ── §五 配方与材料 ───────────────────────────────────────────────────────────
RECIPE = """
<h2 id="s-recipe">五、合成配方与材料（第 1 天可造 · 零门禁）</h2>
<div class="grid2">
  <div class="card accent-wood">
    <div class="card-head"><h3>合成：原版工作台 3×3（<code>craft_research_desk</code>）</h3><span class="chip ok">零研究 · 零门禁</span></div>
    <div class="craft">
      <div class="craft-grid">
        <div class="cell"><em>P</em><span>木板</span></div><div class="cell"><em>P</em><span>木板</span></div><div class="cell"><em>P</em><span>木板</span></div>
        <div class="cell"><em>S</em><span>木棍</span></div><div class="cell"><em>B</em><span>书</span></div><div class="cell"><em>S</em><span>木棍</span></div>
        <div class="cell empty">·</div><div class="cell empty">·</div><div class="cell empty">·</div>
      </div>
      <div class="craft-arrow">→</div>
      <div class="craft-out"><b>研究桌</b><span>×1</span></div>
    </div>
    <p class="small" style="margin-top:10px"><code>type: minecraft:crafting_shaped</code> · <code>pattern: ["PPP","SBS","   "]</code> · <code>P = #minecraft:planks</code>（任意木板）· <code>B = minecraft:book</code> · <code>S = minecraft:stick</code>。<b>不建议加门禁 / 不要求研究节点 / 不依赖 Create 或压板</b>（研究桌是前期入口，不能被自己锁住）。</p>
    <p class="small muted">备选配方（Q7）：把中排两根木棍换成墨囊（<code>pattern: ["PPP","IBI","   "]</code>，<code>I = minecraft:ink_sac</code>）或再加羽毛，更像写字台，但会在出生点远离水域 / 没有鸡时卡第 1 天，默认<b>不要</b>。</p>
  </div>
  <div class="card accent-good">
    <div class="card-head"><h3>材料来源与第 1 天可行性</h3><span class="chip ok">第 1 天</span></div>
    <div class="tbl-wrap" style="margin-top:4px"><table class="compact" style="min-width:0">
      <tr><th>材料</th><th>数量</th><th>来源</th><th>折合</th></tr>
      <tr><td>任意木板</td><td>3</td><td>撸树 → 原木 → 木板</td><td>~1 棵橡树的一部分</td></tr>
      <tr><td>木棍</td><td>2</td><td>2 木板 → 4 木棍</td><td>+1 木板（余 2 棍）</td></tr>
      <tr><td>书</td><td>1</td><td>原版：3 纸 + 1 皮革</td><td>3 甘蔗（3 纸）+ 1 皮革（牛）；或村庄 / 要塞箱子</td></tr>
      <tr><td><b>合计</b></td><td colspan="2"><b>≈ 4 木板 + 3 甘蔗 + 1 皮革</b></td><td>第 1 天（原版工具即可）</td></tr>
      <tr><td>第一研的卡</td><td>4 张</td><td><code>blank_punch_card</code>：1 纸 + 1 红石 + 1 铜锭 → 4 张</td><td>+1 甘蔗 + 1 红石 + 1 铜锭（铜矿地表可见）</td></tr>
    </table></div>
    <p class="small muted" style="margin:6px 0 0">对比：晶体管主机 ≈ 1,288 结构格 / 减负后仍 ≈ 234 铁板 + 64 电子管 + 428 铜板 + 244 玻璃 + 180 玄武岩…；小型机 52 结构格 + control_pcb 链。研究桌把「第一次看到研究树」从第 2~3 周压到第 1 天。</p>
  </div>
</div>
<div class="callout wood">
  <div class="t">合成之外要一起落盘的小件</div>
  <code>blockstates/research_desk.json</code>（facing 四向，0/90/180/270）· <code>models/block/research_desk.json</code>（A 全方块：单个 element [0,0,0 → 16,16,16]，6 面各贴整张 16×16）· <code>models/item/research_desk.json</code>（parent = block/research_desk）· 6 张面贴图（<code>textures/block/research_desk_*.png</code>：top / front / side_e / side_w / back / bottom）· <code>loot_table/blocks/research_desk.json</code>（自掉）· <code>recipe/craft_research_desk.json</code> · <code>lang/zh_cn.json</code> + <code>en_us.json</code>（<code>block.unit_operations.research_desk</code>、tooltip、手册页）· 创造页 <code>computing</code> 最前 · 手册第 __NEWPAGE__ 页（Q8）。
</div>
"""

# ── §六 衔接 ─────────────────────────────────────────────────────────────────
LINK = """
<h2 id="s-link">六、与《前期生存与正反馈》方案的衔接</h2>
<div class="grid2">
  <div class="card accent-good">
    <div class="card-head"><h3>原方案 Q1（入口前移）现在改成</h3><span class="chip ok">组合推荐</span></div>
    <ul>
      <li><b>A 只减负主机</b>（原推荐）：入口仍在第 3~5 天，第 1~2 天没有研究。</li>
      <li><b>B 只加研究桌</b>：第 1 天能研究，但主机仍是 32×5×15 / ≈ 847 铁板 + 518 电子管。</li>
      <li><b>C 研究桌 + 主机减负（新推荐）</b>：研究桌负责第 1 天「开门」与 rank1 解锁；H5 减负把主机压到第 3~5 天成型、当后期 ×3.25 加速；两者不冲突（研究桌不改主机配方，主机不改研究桌）。</li>
      <li><b>D 研究桌 + 减负 + P0 放行缩水</b>：研究桌让 <code>leaching_vat</code> 等 rank1 节点在第 1 天就能研出来 ⇒ 浸出槽中控台前移（H3 的 ①）从「必需」变「可选加速」；若想少动数据层，可把 H3 的 10 条放行缩到最小（只留 2 条水浸 + 土法冶炼）。</li>
    </ul>
    <p class="small muted">我的建议：<b>C</b>（研究桌 + 主机减负）；H3 / H4 的放行仍保留（成本低、对不造桌或第 2 天前就造好机器的玩家仍有价值，且让 P0 机器在首研前就能跑点东西）。若想给 P0 放行「瘦身」则选 D。</p>
  </div>
  <div class="card accent-wood">
    <div class="card-head"><h3>研究桌在第 1~2 天给玩家什么（正反馈三条判据）</h3><span class="chip wood">同次回报</span></div>
    <ul>
      <li><b>① 同次回报</b>：第 1 天造出桌子（~4 木板 + 书）→ 当场打开研究树点 <code>leaching_vat</code>（4 卡 / 90 s / 免电）→ 立刻解锁浸出槽中控台 + 10 条酸/碱浸配方；JEI 里「需研究：选矿浸出槽」的 13 条当场变绿。之后 <code>electrolysis</code> / <code>arc_smelting</code> 同样 90 s 各 4 卡，把 P0 机器「造出来就能跑」的配方全部对齐。</li>
      <li><b>② 先赚后买</b>：投入 ≈ 4.5 木板 + 3 甘蔗 + 1 皮革 + 首研 1 纸 + 1 红石 + 1 铜锭；回本点 = 处理 4 块锡石矿多出 8 个锡锭（对比直接高炉 8 → 16 锭，≈ 2 把青铜镐）或任一种非金属矿（硼砂 1 矿 → 10 粉，原来 0）。</li>
      <li><b>③ 看得见</b>：手册第 __NEWPAGE__ 页「研究桌」写清「第 1 天能造 / 90 s 一项 / 免电 / 一槽」；研究系统页补一句；原版进度「工法起步」链里可加一条「第一张研究桌」（可选）。</li>
    </ul>
  </div>
</div>

<h3>时间线（研究桌（A 全方块朴素工作台造型）+ 原 5 钩子）</h3>
<div class="flow">
  <span class="f">第 1 小时：淘洗盘 H1 + 木 / 石起步</span><span class="ar">→</span>
  <span class="f new">第 1 天：研究桌 + 首研 leaching_vat（90 s）</span><span class="ar">→</span>
  <span class="f">第 1~2 天：青铜 H2 + electrolysis / arc_smelting</span><span class="ar">→</span>
  <span class="f">第 2 天：浸出槽 H3（锡 ×2）</span><span class="ar">→</span>
  <span class="f">第 2~3 天：P0 放行 H4（硫酸线）</span><span class="ar">→</span>
  <span class="f">第 3~5 天：主机减负 H5（×3.25）</span><span class="ar">→</span>
  <span class="f">第 1 周：有机化工 → control_pcb → 小型机 / 芯片线</span>
</div>
<div class="tbl-wrap"><table class="compact">
<tr><th>时段</th><th>玩家做什么</th><th>研究桌给的正反馈</th></tr>
<tr class="rec-row"><td><b>第 1 天</b></td><td>撸树 → 木板 / 木棍；种 / 找甘蔗做 3 纸 + 打牛 1 皮革 → 书 → 合成研究桌；挖 1 铜 + 红石 → 1 批空白卡（4 张）</td><td>把「第一次研究」从第 2~3 周压到第 1 天：打开 44 节点树 → 点 <code>leaching_vat</code>（4 卡 / 90 s / 免电）→ 13 条门禁放行（中控台 + 2 水浸 + 10 酸/碱浸）</td></tr>
<tr><td><b>第 1~2 天</b></td><td>下界取烈焰人 → Create 加热搅拌 → 青铜；攒铁板 / 铜板 / 电子管；继续桌上点 <code>electrolysis</code>、<code>arc_smelting</code>（各 4 卡 / 90 s）</td><td>电解水 / 氯碱 / 石墨 / 冶金硅 四条 P0 配方在造机器之前就已放行；<b>机器造好当天就能跑</b></td></tr>
<tr><td><b>第 2 天</b></td><td>造浸出槽（或化学池 / 电解池 / 电弧炉）→ 水浸锡石 → 土法冶炼 4 锡锭 / 矿；桌上继续点 <code>chemical_engineering</code>、<code>organic_chemicals</code>、<code>lathe</code>（rank1 共 8 个 = 32 卡 / 12 分钟）</td><td>首台「造出来就能赚钱」的机器：锡 ×2 → 8 多锭 / 4 矿；硼砂从 0 到 10 粉；rank1 全开 = 小型机 7 条配方原料全部解锁</td></tr>
<tr><td><b>第 2~3 天</b></td><td>H4：化学池 / 电解池 / 电弧炉 + 放行包 → 硫酸线；或直接攒小型机（5×5×4 · 52 格）</td><td>在桌上把 rank2 节点排进唯一的那一槽（手工 120 s / 项）；或造出小型机后切 ×3.0</td></tr>
<tr><td><b>第 3~5 天</b></td><td>H5：主机减负后凑 32×5×15 → 成型接 FE 自动完成起点；之后所有主机 / 小型机 / 研究桌共享同一份进度</td><td>×3.25 vs 研究桌 ×0.5 = 6.5 倍速；研究桌不报废（可当第二台排队终端 / 装饰 / 拆回）</td></tr>
</table></div>

<h3>回本表</h3>
<div class="tbl-wrap"><table class="compact">
<tr><th>投入（本次）</th><th>当次 / 短期回报</th><th>回本点</th><th>长期收益</th></tr>
<tr><td>4 木板 + 3 甘蔗 + 1 皮革（研究桌）</td><td>第 1 天打开 44 节点研究树；根节点 <code>basic_computing</code> 已完成</td><td>点完第一项 <code>leaching_vat</code>（+1 纸 + 1 红石 + 1 铜锭，90 s）</td><td>全流程研究入口；进度世界共享，换主机不丢</td></tr>
<tr><td>首研 <code>leaching_vat</code>：4 卡 + 90 s</td><td>13 条放行：中控台 + 2 条水浸（锡石 / 硼砂）+ 10 条酸 / 碱浸</td><td>处理 4 块锡石矿 → 多 8 个锡锭（≈ 2 把青铜镐）；硼砂 1 矿 → 10 粉（原来 0）</td><td>12 矿的湿法倍矿入口（后期熔铸炉 ×3）</td></tr>
<tr><td>第二研 <code>electrolysis</code> + 第三研 <code>arc_smelting</code>：8 卡 + 180 s</td><td>电解水 / 氯碱 / 电解铜 / 电解钕 / 石墨粉 / 冶金硅 放行</td><td>P0 电解池 / 化学池 / 电弧炉造好即能跑，不需要再等主机</td><td>P0 线路 + 小型机原料（电解铜 / 硅 / 石墨粉）</td></tr>
<tr><td>rank1 全 8 项：32 卡（8 批）+ 12 分钟</td><td><code>chemical_engineering</code> / <code>organic_chemicals</code> / <code>lathe</code> / 气体入门 2 项</td><td>control_pcb 链 + 酚醛树脂 + 电解铜 + 冶金硅全部解锁 → 小型机 7 条配方可造</td><td>小型机（×3.0 / 8 槽 / 32,000 FE）；交棒给多方块主机</td></tr>
</table></div>

<h3>rank1 解锁顺序（桌面上推荐的点选顺序；8 个节点全 rank1 · 各 4 卡 · 桌面 90 s）</h3>
<div class="tbl-wrap"><table class="compact">
<tr><th class="num">#</th><th>节点</th><th>前置</th><th class="num">成本</th><th class="num">桌面时长</th><th>解锁即得（玩家当场能拿来做什么）</th></tr>
__RANK1_ROWS__
</table></div>
<p class="small muted">顺序按「同次回报」排：先点能直接让 P0 机器跑起来的 3 个（浸出槽 → 电解 → 电弧），再点打开化学 / 有机 / 车床 / 气体的 5 个。前 3 个合计 12 卡（3 批：3 纸 + 3 红石 + 3 铜锭）+ 4.5 分钟，是第 1~2 天的最小正反馈闭环。</p>
"""
LINK = (LINK.replace("__RANK1_ROWS__", "\n".join(rank1_rows)))

# ── §七 实装拆解 ─────────────────────────────────────────────────────────────
IMPL = """
<h2 id="s-impl">七、实装拆解（只列清单，不实现）</h2>
<div class="card accent-blue">
    <div class="card-head"><h3>新增文件</h3><span class="chip blue">新</span></div>
    <div class="tbl-wrap" style="margin-top:4px"><table class="compact kt" style="min-width:0">
      <tr><th>文件</th><th>内容</th></tr>
      <tr><td><code>block/ResearchDeskBlock.java</code></td><td>单方块：FACING 四向（放下朝玩家）；<code>useWithoutItem</code> 空手开界面（<code>ModMenus.openResearchTerminal(sp, be, 方块名)</code>）/ 潜行报状态；<code>useItemOn</code> Create 扳手只报状态；<code>Shapes.block()</code> 轮廓 + 碰撞；<code>newBlockEntity</code> + 服务端 ticker；<code>onRemove</code> 无内容可掉</td></tr>
      <tr><td><code>blockentity/ResearchDeskBlockEntity.java</code></td><td><code>implements ContainerData, IHaveGoggleInformation, ResearchTerminalHost</code>；持有 tree / researchNodes / <code>ResearchMachine</code>（桌面模式）；<code>serverTick()</code>：对齐 <code>ResearchSavedData</code> → 推进 → 扣/退玩家背包卡 → 完成时 <code>setDirty</code> + <code>ResearchSync.broadcast</code>；<code>getServerValue</code> 照晶体管 BE（CPU/存储/电源/风扇列全报 0）；<code>handleMenuButton(Player, int)</code>；护目镜 tooltip；客户端同步（update tag / <code>sendBlockUpdated</code>）</td></tr>
      <tr><td><code>bootstrap/ModResearchDesk.java</code></td><td>BLOCKS（<code>research_desk</code>）/ ITEMS（<code>registerSimpleBlockItem</code>）/ BE_TYPES + <code>ALL_ITEMS</code> + <code>register(bus)</code>，并在主类构造里挂总线</td></tr>
      <tr><td><code>assets/.../blockstates/research_desk.json</code></td><td>facing 四向（0/90/180/270）→ <code>block/research_desk</code></td></tr>
      <tr><td><code>assets/.../models/block/research_desk.json</code></td><td>16 个 element（按本预览 <code>_work/deskdata.py</code> 生成；面 + UV 子区逐面写出；<code>particle</code> 取 <code>research_desk_side</code>；<code>render_type: minecraft:solid</code>）</td></tr>
      <tr><td><code>assets/.../models/item/research_desk.json</code></td><td><code>parent: unit_operations:block/research_desk</code></td></tr>
      <tr><td>6 张面贴图 <code>textures/block/research_desk_*.png</code>（top / north / east / south / west / bottom）</td><td><code>bench_top</code>（顶面：错缝木板 + 锯口 / 铅笔痕 + 图纸 / 墨水瓶 / 笔 / 黄铜尺 / 手锯剪影）/ <code>bench_north</code>（北：单抽屉 + 居中 4×2 黄铜拉手）/ <code>bench_east</code>（东：单抽屉 + 偏上拉手 + 黄铜锁牌）/ <code>bench_south</code>（南：双层窄抽屉 + 2×2 黄铜拉手）/ <code>bench_west</code>（西：单抽屉 + 偏左拉手 + 底部横档）/ <code>bench_bottom</code>（底面：木板 + 腿根）；四面底部都画了两角腿 / 暗部。由本预览 <code>_work/texgen.py</code> 直接落盘（无 3D 小物件贴图；场景布景 3 张不落盘）</td></tr>
      <tr><td><code>data/.../loot_table/blocks/research_desk.json</code></td><td>自掉 1 个（<code>survives_explosion</code>）</td></tr>
      <tr><td><code>data/.../recipe/craft_research_desk.json</code></td><td><code>minecraft:crafting_shaped</code>：<code>["PPP","SBS","   "]</code>（P=#minecraft:planks · B=book · S=stick）→ 1</td></tr>
    </table></div>
  </div>
  <div class="card accent-warn" style="margin-top:2px">
    <div class="card-head"><h3>修改文件</h3><span class="chip warn">改</span></div>
    <div class="tbl-wrap" style="margin-top:4px"><table class="compact kt" style="min-width:0">
      <tr><th>文件</th><th>改什么</th></tr>
      <tr><td><code>research/ResearchMachine.java</code></td><td>新增桌面模式（如 <code>configureForDesk()</code> / <code>desk</code> 字段）：<code>tick()</code> 跳过 FE 扣费 / 缺电 / 过热与温度平滑（temp 恒 40）；扣卡 / 完成 / 废卡 / 事件 / 新可研究全部复用</td></tr>
      <tr><td><code>research/ResearchTuning.java</code></td><td>加 <code>DESK_SPEED = 0.5</code>、<code>DESK_QUEUE_SLOTS = 1</code>（注释写明 = <code>speedMultiplier(0)</code> / <code>queueSlots(0)</code>），公式不动</td></tr>
      <tr><td><code>blockentity/ResearchTerminalHost.java</code></td><td>加 default 重载 <code>boolean handleMenuButton(Player player, int buttonId)</code>（默认转旧方法；晶体管 / 小型机零改动）</td></tr>
      <tr><td><code>menu/ResearchTerminalMenu.java</code></td><td><code>clickMenuButton</code> 改调带 player 的重载；加 <code>hostKind()</code>（桌 → 1，其余 0）；客户端按 <code>BlockPos</code> 取 BE 仍只认 <code>ResearchTerminalHost</code>（现有写法不动）</td></tr>
      <tr><td><code>client/ResearchTerminalScreen.java</code></td><td><code>hostKind == 1</code> 时：副题「手写推演 · 世界共享」；顶栏隐藏 FE / °C 胶囊、主机胶囊换成「免电 · 免过热」、速度 / 队列照常（×0.50 · n/1）；详情成本行 FE 显示为「免电」+ 括号桌面有效时长</td></tr>
      <tr><td><code>bootstrap/ModCreativeTabs.java</code></td><td>COMPUTING 页最前加 <code>RESEARCH_DESK_ITEM</code>（研究桌 → 晶体管终端 → 小型机）</td></tr>
      <tr><td><code>client/ManualLayout.java</code> + <code>ManualScreen.java</code></td><td>追加第 __NEWPAGE__ 页 <code>RESEARCH_DESK</code>（10–12 个模块：是什么 / 合成 / 规则 / 界面 / 与小型机·主机对比 / 卡片 / 第 1 天路线）+ <code>MACHINE_KEYS</code> 末尾同名标题；研究系统页 l1/l16 各提一句</td></tr>
      <tr><td><code>lang/zh_cn.json</code> / <code>en_us.json</code></td><td><code>block.unit_operations.research_desk</code>、<code>tooltip.unit_operations.research_desk.*</code>、<code>gui.unit_operations.research_terminal.*</code> 桌面模式 5~6 个键、<code>manual.research_desk.l1..l12</code>、手册页标题</td></tr>
      <tr><td><code>dev/UnitOperationsSelfTest.java</code></td><td>新增桌面版断言（速度 ×0.5 / 单槽 / 免电 / 免过热 / 玩家背包扣卡退废卡 / 世界共享 done·queue 往返 / 模型 A 单盒 16³ + 6 面贴图齐全、uv 全 [0,0,16,16] / 方块注册 + lang）；<b>改</b>第 41 组 <code>machinePageCount()</code> 期望（读盘当前 __MANPAGES__ 页 → +1）、第 146 组「最后一页」断言 → 末页改为研究桌</td></tr>
    </table></div>
  </div>

<h3>不做的（避免范围膨胀）</h3>
<div class="tbl-wrap"><table class="compact">
<tr><th>项</th><th>为什么不做</th></tr>
<tr><td>研究树 / <code>research_tree.json</code> / 门禁数</td><td>研究桌不加节点、不加门禁（配方 <code>craft_research_desk</code> 不在树里）；44 节点 / __GATES__ 门禁 / 43 掩码位全部不变，老存档直接兼容</td></tr>
<tr><td><code>ResearchSavedData</code> 存档格式</td><td>完全复用 done + queue；桌面 BE 无卡 / 无 FE / 无温度，无需落盘</td></tr>
<tr><td>蓝图（.nbt）</td><td>蓝图只服务多方块；单方块放拆即可</td></tr>
<tr><td>FE / 物品端口 / 内部清单 UI</td><td>桌面免电、卡走玩家背包；不注册任何能力 provider</td></tr>
<tr><td>应力 / 动力</td><td>研究桌是纯人工终端，不接 Create 传动</td></tr>
<tr><td>JEI 插件 / 新信息页</td><td>JEI「需研究：节点名（前置链）」由 <code>ResearchGate</code> 自动跟随世界进度，研究桌解锁的就是现有节点</td></tr>
<tr><td>原版进度（可选）</td><td>若要加「第一张研究桌」可放进已有 8 条进度链（数据包 JSON），不属于本期必做</td></tr>
</table></div>

<h3>工作量 / 风险</h3>
<div class="tbl-wrap"><table class="compact">
<tr><th>分项</th><th>工作量</th><th>说明</th></tr>
<tr><td>ResearchDeskBlock + ResearchDeskBlockEntity + 注册</td><td>中 ~0.5 天</td><td>照 <code>MinicomputerTerminalBlock/BlockEntity</code> 删掉多方块 / 端口 / 结构校验；tick 照 <code>ResearchTerminalBlockEntity.tickResearch</code> 精简</td></tr>
<tr><td>模型 + 贴图落盘</td><td>轻 ~0.25 天</td><td>贴图与 element 表已在本预览生成（<code>texgen.py</code> / <code>deskdata.py</code>）→ 写 PNG + 生成模型 JSON；再跑全套模型检查</td></tr>
<tr><td>ResearchMachine 桌面模式 + Host 接口重载 + 菜单 hostKind + Screen 分支</td><td>轻中 ~0.5 天</td><td>最需要小心的耦合点：tick 分支别影响两条老路径（用独立 flag / 独立 <code>configureForDesk</code>）</td></tr>
<tr><td>配方 / loot / blockstate / 创造页 / lang / 手册第 __NEWPAGE__ 页</td><td>轻 ~0.25 天</td><td>手册页 + 自测页数断言一起改</td></tr>
<tr><td>自测 + 检查脚本 + 实机验证</td><td>轻中 ~0.25–0.5 天</td><td><code>check_model_solid --all</code> / <code>check_model_faces</code> / <code>check_model_uv</code> / <code>check_blockstates</code> / <code>check_lang_keys</code> + <code>UnitOperationsSelfTest</code> + 实机走一遍第 1 天流程</td></tr>
<tr><td><b>合计</b></td><td><b>~1.5–2 天</b></td><td>零新系统、零网络协议变更、零存档格式变更</td></tr>
</table></div>
<div class="tbl-wrap"><table class="compact">
<tr><th>风险</th><th>等级</th><th>说明 / 对策</th></tr>
<tr><td>多宿主同队列「叠加推进」（现有问题）</td><td>中低</td><td><code>ResearchState.queue</code> 世界共享；晶体管 / 小型机 / 研究桌同时存在且都在 tick 时，每台都会推进同一个队首（进度叠加、FE 各扣各的）——这是<b>现有</b>晶体管 + 小型机并存的同款行为，不是研究桌引入的。本期默认接受（Q9-A）；要彻底修需给 <code>Task</code> 加宿主归属字段（动存档格式，不建议本期做）。</td></tr>
<tr><td>玩家背包扣卡要 player 参数</td><td>低</td><td><code>ResearchTerminalHost</code> 加 default 重载 + 菜单一行；老宿主零改动。若 Q4 选桌内 2 格卡槽，则要加物品清单 / 手持交互 / 掉落（+0.25 天）。</td></tr>
<tr><td>Screen 复用出现「木桌显示 FE / °C」口径错</td><td>低中</td><td>必须做 <code>hostKind</code> 分支（20–40 行）；不做就是明显错误文案（见 §四 示意）。</td></tr>
<tr><td>自测硬编码</td><td>中低</td><td>自测里写死的「手册页数 / 最后一页 / MACHINE_KEYS 与 MACHINE_CONTENT_KEYS 等长」断言要随新增一页一起改（仓库现为 __MANPAGES__ 页）；<code>DATA_COUNT == 37</code>（第 140 组）不要动；研究树 44 / 43 / 门禁数断言全部不受影响（不加节点、不加门禁）。</td></tr>
<tr><td>全方块模型 / 面的贴图方向写错（北 / 南 / 东 / 西 抽屉面别装反）</td><td>中低</td><td>模型 JSON 由 <code>deskdata.py</code> 自动生成（不手抄 UV）；<code>check_model_solid --all</code>（不穿模 / 同向共面 = 0 已在预览里自查通过）+ <code>check_model_faces</code> + <code>check_model_uv</code> 兜底。</td></tr>
<tr><td>完成时 JEI 不同步</td><td>低</td><td>桌面 BE 完成时照晶体管 BE：done 掩码变化 → <code>ResearchSync.broadcast(server)</code>。</td></tr>
<tr><td>平衡：木桌通关全树</td><td>中低</td><td>全树 6,690 s（111.5 分钟）+ 344 卡（86 批）；若实机发现玩家「只点桌不造机」，把 Q2 改 B（仅 rank1~2）或 Q2-D（×0.25）都只是常量 / 一个判断。</td></tr>
<tr><td>实机验收欠账</td><td>中</td><td>12-26 起内容都未实机验收；落盘后需实机走：第 1 天合成 → 右键开界面 → 放卡点首研 → 90 s 完成 → JEI 放行 → 拆掉掉自己 / 老存档读取。</td></tr>
</table></div>
"""

# ── 待拍板（Q） ──────────────────────────────────────────────────────────────
DECISIONS = [
    ("Q1", "全方块朴素工作台（四面抽屉 + 新台面）按这版定吗？", [
        ("A", "就按这版：A 全方块 16³ + 四面抽屉 + 重画台面（推荐 / 默认）", True),
        ("B", "还想保留一个「桌面 + 4 腿 + 底板」的 3D 对照形态（默认不做的备选）", False),
        ("C", "方向对，但某个面的贴图还要调（回复说明哪一面：台面 / 北 / 南 / 东 / 西 / 底）", False),
        ("D", "都不对：请在回复里描述想要的造型或贴图细节", False),
    ], "建议 A：全方块 16³ + 北 / 南 / 东 / 西 四面抽屉面 + 重画的干净台面，朴素、细节全在 6 张 16×16 贴图里。"),
    ("Q2", "能研究哪些节点？", [
        ("A", "全部 43 个可研节点（rank1–6）· 速度 ×0.5", True),
        ("B", "仅 rank1~2（20 个节点）· 速度 ×0.5；rank3+ 必须上小型机 / 主机", False),
        ("C", "仅 rank1（8 个节点）· 速度 ×0.5", False),
        ("D", "全部节点 · 速度 ×0.25（更慢）", False),
    ], "建议 A：与「渐进式增强」口径一致、零额外准入代码；1 槽 + 手动推进 + 86 批卡 + 111 分钟已经足够慢。"),
    ("Q3", "研究桌速度倍率？", [
        ("A", "×0.50（rank1 90 s / rank6 300 s）", True),
        ("B", "×0.75（rank1 60 s / rank6 200 s）", False),
        ("C", "×0.25（rank1 180 s / rank6 600 s）", False),
    ], "建议 A：正好是公式 speedMultiplier(0) 的取值，不用造新数。"),
    ("Q4", "空白卡怎么供？", [
        ("A", "直接扣玩家背包的空白卡，完成退废卡进背包（推荐；桌面无物品槽）", True),
        ("B", "桌内 2 格卡槽：手持空白卡右键塞入、潜行空手取出、拆桌面掉出", False),
    ], "建议 A：零物品清单 / 零掉落逻辑；卡不够时停止并提示。"),
    ("Q5", "要不要吃电 / 过热？", [
        ("A", "免 FE、免过热（温度恒 40 °C）", True),
        ("B", "吃 FE（需要外部供电 / 端口，像主机一样按进度扣电）", False),
    ], "建议 A：前期单方块不应要求 FE 端口；FE 是小型机 / 主机的身份。"),
    ("Q6", "界面怎么做？", [
        ("A", "复用现有全屏研究终端 + 桌面模式标识（hostKind 分支，20–40 行）", True),
        ("B", "另做简版面板（新 Screen）", False),
    ], "建议 A：同一套 44 节点树画布 / 详情 / 队列 / 日志，省事且一致。"),
    ("Q7", "配方要不要墨囊 / 羽毛？", [
        ("A", "3 木板 + 书 + 2 木棍（不要墨囊；推荐）", True),
        ("B", "再加 1 墨囊（更像案头；远离水域可能卡第 1 天）", False),
        ("C", "墨囊 + 羽毛（更贵，可能卡鸡）", False),
    ], "建议 A：第 1 天原版木材 + 书即可；墨水瓶/纸墨感由贴图与桌上物件承担。"),
    ("Q8", "手册怎么进？", [
        ("A", "追加第 __NEWPAGE__ 页「研究桌」（10–12 模块）+ 研究系统页提一句（推荐）", True),
        ("B", "不新增页，只在「研究系统」页插 1–2 行", False),
    ], "建议 A：与小型机页同规格；需同步改第 41 / 146 组页数断言（20 → 21）。"),
    ("Q9", "研究桌与高级主机同世界共用一个队列（现有「叠加推进」怪癖）？", [
        ("A", "接受现状（与晶体管 + 小型机同款；本期不动存档格式）", True),
        ("B", "给队列任务加宿主归属字段（只有发起它的机器推进；动存档 / 协议 / 自测）", False),
    ], "建议 A：这是既有问题，单独开一期修更干净；研究桌不把它变坏。"),
    ("Q10", "和前期方案 P0 放行包（H3 / H4）的关系？", [
        ("A", "研究桌 + 主机减负，H3 / H4 放行照旧保留（推荐）", True),
        ("B", "研究桌 + 主机减负，P0 放行缩水（浸出槽中控台不前移，只留 2 条水浸 + 土法冶炼）", False),
    ], "建议 A：放行是数据层小改，对不造桌 / 早造机的玩家仍有用；想瘦身再选 B。"),
]
dec_html = []
for qid, title, opts, note in DECISIONS:
    btns = []
    for v, txt, rec in opts:
        btns.append('<button type="button" class="opt" data-q="%s" data-v="%s"><b>%s</b><span>%s</span>%s</button>' % (
            qid, v, v, e(txt), '<span class="rec">建议</span>' if rec else ""))
    dec_html.append(
        '<div class="card accent-blue decision"><div class="card-head"><h3>%s · %s</h3></div><div>%s</div>'
        '<p class="small muted" style="margin:6px 0 0">%s</p></div>' % (qid, e(title), "".join(btns), e(note)))
DECISIONS_HTML = "\n".join(dec_html).replace("__NEWPAGE__", str(NEW_PAGE)).replace("__MANPAGES__", str(MANUAL_PAGES))

FOOTER = """
<p><b>数据与出处（只读，未改 src / 工具 / memory）：</b>
<code>src/main/java/com/rog/unit_operations/research/ResearchTuning.java</code>（速度 / 槽位 / FE / 散热 / 温升公式常量）·
<code>research/ResearchMachine.java</code> · <code>ResearchState.java</code> · <code>ResearchSavedData.java</code> · <code>ResearchGate.java</code> ·
<code>blockentity/ResearchTerminalHost.java</code> / <code>ResearchTerminalBlockEntity.java</code> / <code>MinicomputerTerminalBlockEntity.java</code> ·
<code>block/TransistorComputerTerminalBlock.java</code> / <code>MinicomputerTerminalBlock.java</code> / <code>SortingTableBlock.java</code> ·
<code>menu/ResearchTerminalMenu.java</code> / <code>client/ResearchTerminalScreen.java</code> / <code>client/ResearchUiLayout.java</code> ·
<code>multiblock/TransistorComputerLayout.java</code> / <code>MinicomputerLayout.java</code> ·
<code>client/ManualLayout.java</code>（当前 %d 页）· <code>dev/UnitOperationsSelfTest.java</code>（第 41 / 140 / 146 组硬编码）·
<code>data/unit_operations/research_tree.json</code>（%d 节点 / %d 可研 / %d 门禁，现读）·
<code>data/unit_operations/recipe/*.json</code>（%d 条，现读）· <code>recipe/blank_punch_card.json</code>（纸 + 红石 + 铜锭 → 4 张）。
</p>
<p>快照 2026-12-28 · 贴图 / 模型 / 配方 / 规则数值均为提案值（待 Q1–Q10 拍板）；研究树 / 终端规格 / 配方条数为实时读盘值。门禁数按读盘时刻显示（%d 条 / 读盘 %s；《前期生存与正反馈》预览 14:49 快照为 296 条，差 1 条来自研究树 14:57 的并发改动）。</p>
<p>预览与生成：本页为自包含单文件（内联 CSS / JS / 本地 Three.js r128 / base64 PNG 贴图，无外链、离线可开）。重跑：<code>python 预览/木质研究桌-20261228/gen_preview.py</code>（幂等，只写本目录 <code>index.html</code> 与 <code>_work/textures.json</code>）。</p>
""" % (MANUAL_PAGES, NODE_COUNT, RESEARCH_COUNT, GATES, RECIPE_COUNT, GATES, TREE_MTIME)

CONTENT = (APPEAR + "\n" + FUNC + "\n" + RECIPE + "\n" + LINK + "\n" + IMPL).replace("__GATES__", str(GATES)).replace("__NEWPAGE__", str(NEW_PAGE)).replace("__MANPAGES__", str(MANUAL_PAGES))

# ═══════════════════════════════════════════════════════════════════════════
# 3) 合并 / 校验 / 写出
# ═══════════════════════════════════════════════════════════════════════════
def main():
    template = read(os.path.join(WORK, "template.html"))
    app = read(os.path.join(WORK, "app.js"))
    three = read(os.path.join(WORK, "three.min.js"))

    for name, code in (("three.min.js", three), ("app.js", app)):
        if re.search(r"</script", code, re.I):
            raise SystemExit("[gen_preview] %s 含 </script，不能内嵌" % name)

    form_meta = {}
    for fid, f in deskdata.FORMS.items():
        a = AUDIT[fid]
        form_meta[fid] = {
            "name": f["name"], "short": f["short"], "desc": f["desc"], "tag": f["tag"],
            "audit": "自查：%d 盒 · 重叠 %d · 同向共面 %d" % (a["elements"], a["overlap"], len(a["coplanar"])),
        }
    data = {
        "tex": {k: {"png": "data:image/png;base64," + v["png"], "colors": v["colors"],
                    "max_ch": v["max_ch"], "isolated": v["isolated"], "title": v["title"]}
                for k, v in TEX.items()},
        "forms": FORMS,
        "formMeta": form_meta,
        "palette": {k: v[0] for k, v in texgen.PALETTE.items()},
    }
    data_js = json.dumps(data, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    if "</script" in data_js.lower() or "<!--" in data_js:
        raise SystemExit("[gen_preview] 数据 JSON 含危险序列")

    replacements = {
        "<!--__BADGES__-->": BADGES,
        "<!--__TEX_SHEET__-->": TEX_SHEET,
        "<!--__CONTENT__-->": CONTENT,
        "<!--__DECISIONS__-->": DECISIONS_HTML,
        "<!--__FOOTER__-->": FOOTER,
        "/*__THREE_JS__*/": three,
        "/*__DESK_DATA__*/": data_js,
        "/*__APP_JS__*/": app,
    }
    out = template
    for token, val in replacements.items():
        if out.count(token) != 1:
            raise SystemExit("[gen_preview] 占位符异常：%s （命中 %d 次）" % (token, out.count(token)))
        out = out.replace(token, val)

    # 外链自检：模板 / app.js 不允许出现 http(s) 资源 / src= / @import
    for name, code in (("template.html", template), ("app.js", app)):
        if re.search(r"https?://", code, re.I):
            raise SystemExit("[gen_preview] %s 含外链 URL" % name)
        if re.search(r"<script[^>]+\bsrc\s*=|<link[^>]+\bhref\s*=|@import", code, re.I):
            raise SystemExit("[gen_preview] %s 含外部资源引用" % name)
    # 合并产物里只允许 Three.js 内部 XML 命名空间常量（不是网络请求）
    _out_wo_ns = out.replace("http://www.w3.org/1999/xhtml", "")
    if re.search(r"https?://", _out_wo_ns, re.I):
        raise SystemExit("[gen_preview] 产出 HTML 含 http(s)://")

    out_path = os.path.join(HERE, "index.html")
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(out)

    # _work/textures.json（贴图记录；幂等）
    tj = {
        "palette": {k: {"hex": v[0], "note": v[1]} for k, v in texgen.PALETTE.items()},
        "textures": {k: {kk: vv for kk, vv in v.items() if kk != "rows"} for k, v in TEX.items()},
    }
    with open(os.path.join(WORK, "textures.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(tj, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")

    size = os.path.getsize(out_path)
    print("[gen_preview] wrote %s (%d bytes, %.1f KB)" % (out_path, size, size / 1024.0))
    print("[gen_preview] inline: three.min.js %d B + app.js %d B + data %d B" % (len(three), len(app), len(data_js)))
    print("[gen_preview] repo: 节点 %d / 可研 %d / 门禁 %d / 配方 %d / 手册页 %d" % (
        NODE_COUNT, RESEARCH_COUNT, GATES, RECIPE_COUNT, MANUAL_PAGES))
    print("[gen_preview] speeds: desk ×%s (slots %d) · mini ×%s (slots %d) · trans ×%s (slots %d)" % (
        fmt2(S_DESK), CAPS["desk"]["slots"], fmt2(S_MINI), CAPS["mini"]["slots"], fmt2(S_TRANS), CAPS["trans"]["slots"]))
    print("[gen_preview] totals: %d nodes · %d s base · desk %s s · cards %d (%.1f 批) · FE %d" % (
        TOTAL["nodes"], TOTAL["sec"], fmt2(TOTAL["sec"] / S_DESK), TOTAL["cards"], TOTAL["card_batches"], TOTAL["fe"]))
    print("[gen_preview] forms: " + " · ".join("%s=%d盒(%s)" % (k, v["elements"], "ok" if v["solid_ok"] else "BAD")
                                                for k, v in AUDIT.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())

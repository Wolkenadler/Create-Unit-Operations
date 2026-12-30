# -*- coding: utf-8 -*-
"""
配方冲突审计 · 近似 / 包含 / 子集（2026-12-30，只读）
====================================================
补 `audit.py` 的盲区：audit.py 3.4 只看「输入输出完全同构 + 同属性」的重复，
3.4c 只看「同 type 同图案/同配料但产物不同」；本脚本进一步查：

  1. 合成池（原版 shaped/shapeless + Create mechanical_crafting）：
     · 同裁剪图案（含原版/Create 允许的镜像）逐格材料有交集（含 tag vs item 粒度）但产物不同；
     · shaped 与 shapeless 的格子多重集能双射匹配但产物不同；
     · shapeless 与 shapeless 等长可双射匹配但产物不同。
     （说明：原版/Create 合成匹配要求非空格集合与图案完全一致，所以「真子形状」不会互相命中；
      只有同几何 + 材料可重叠、或 shapeless 同多重集才会撞。）
  2. 单/首原料加工池（create:pressing/crushing/milling/splashing/cutting/haunting/deploying/
     filling/emptying/rolling/charging/liquid_burning 与 minecraft:smelting/blasting/smoking/
     campfire_cooking）：同类型下首原料可重叠（含 tag）、产物不同。
  3. 工作盆池（create:mixing / create:compacting）：按 Create BasinRecipe 实用语义
     （允许余料；getMatchingRecipes 按 ingredients.size() 降序，即「材料条目多=更专门」优先）：
     真子集（条目少）被更专门配方压住 → 安全；同条目数互相可满足且产物不同 → 真冲突。
  4. 我方 unit_operations:machine_recipe：按 GasMachineBlockEntity 选择语义
     （inputEntryCount 降序 → id 字典序）做「被遮蔽（shadow）」分析：
     若 B 的完整原料状态也能满足 A，且 A 排序在 B 前、产物不同 ⇒ B 永远抢不到。
  5. 我方 unit_operations:chemistry_pool：按 ChemistryPoolBlockEntity 排序
     （priority 降序 → inputEntryCount 降序 → id 升序）做同样遮蔽分析。
  6. create:sequenced_assembly 起始 ingredient 与 pressing/deploying/filling 首原料重叠，
     或两条序列装配起始料重叠且首步类型相同。

外部配方读取前按 neoforge:conditions 过滤（mod_loaded 只认本整合包已装模组；tag_empty 用真实标签展开）。

用法：python 工具/audit_recipes_20261227/conflict_audit.py
输出：工具/audit_recipes_20261227/conflict_audit.json + 终端摘要。
只读（除落盘本脚本自己的 json 外不改任何文件）。
"""
import collections
import glob
import json
import os
import re
import sys
import zipfile

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
RECIPE_DIR = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations", "recipe")
DATA_ROOT = os.path.join(ROOT, "src", "main", "resources", "data")

INSTALLED_MODS = {"minecraft", "neoforge", "create", "createaddition", "jei", "jade", "sodium",
                  "iris", "curios", "config", "mezz_config", "imblocker", "jecharacters",
                  "unit_operations"}

# ── 1. 标签（项目 + 原版 + create/createaddition + neoforge 公共 c: 标签）──────────

def _jar_paths():
    ps = glob.glob(os.path.join(ROOT, "versions", "*", "*.jar"))
    ps.append(os.path.join(ROOT, "[机械动力] create-1.21.1-6.0.10.jar"))
    ps.append(os.path.join(ROOT, "[机械动力：创想附加] createaddition-1.7.2.jar"))
    for ver in ("21.1.250", "21.1.264"):
        p = os.path.join(ROOT, "libraries", "net", "neoforged", "neoforge", ver,
                         "neoforge-%s-universal.jar" % ver)
        if os.path.exists(p):
            ps.append(p)
            break
    return [p for p in ps if os.path.exists(p)]


class TagBook:
    def __init__(self):
        self.members = {}
        for p in glob.glob(os.path.join(DATA_ROOT, "**", "tags", "item", "**", "*.json"), recursive=True):
            rel = os.path.relpath(p, DATA_ROOT).replace("\\", "/")
            m = re.match(r"([a-z0-9_]+)/tags/item/(.+)\.json$", rel)
            if not m:
                continue
            try:
                obj = json.load(open(p, encoding="utf-8"))
            except Exception:
                continue
            self._add(m.group(1) + ":" + m.group(2), obj)
        for jp in _jar_paths():
            try:
                z = zipfile.ZipFile(jp)
            except Exception:
                continue
            for n in z.namelist():
                m = re.match(r"data/([a-z0-9_]+)/tags/item/(.+)\.json$", n)
                if not m:
                    continue
                try:
                    obj = json.loads(z.read(n).decode("utf-8"))
                except Exception:
                    continue
                self._add(m.group(1) + ":" + m.group(2), obj)
        self._cache = {}

    def _add(self, key, obj):
        vals = obj.get("values", []) if isinstance(obj, dict) else []
        for v in vals:
            if isinstance(v, dict):
                v = v.get("id", "")
            if isinstance(v, str) and v:
                self.members.setdefault(key, []).append(v)

    def has(self, tag):
        return tag in self.members

    def expand(self, tag, seen=None):
        if tag in self._cache:
            return self._cache[tag]
        if seen is None:
            seen = set()
        if tag in seen or tag not in self.members:
            return set()
        seen = seen | {tag}
        out = set()
        for v in self.members[tag]:
            if v.startswith("#"):
                out |= self.expand(v[1:], seen)
            else:
                out.add(v)
        self._cache[tag] = out
        return out


TG = TagBook()


def overlap(a, b):
    """a/b 见 cref()：('item', id) / ('tag', tag) / ('fluid', id) / ('gas', id) / ('bottle', gas)"""
    ka, ia = a
    kb, ib = b
    if ka == kb == "item":
        return ia == ib
    if ka == kb == "tag":
        if ia == ib:
            return True
        return TG.has(ia) and TG.has(ib) and bool(TG.expand(ia) & TG.expand(ib))
    if ka == "item" and kb == "tag":
        return TG.has(ib) and ia in TG.expand(ib)
    if ka == "tag" and kb == "item":
        return overlap(b, a)
    if ka == kb and ka in ("fluid", "gas", "bottle"):
        return ia == ib
    return False


# ── 2. 外部配方加载 + 条件过滤 ─────────────────────────────────────────────────

def _eval_cond(c):
    if c is None:
        return True
    if isinstance(c, list):
        return all(_eval_cond(x) for x in c)
    if not isinstance(c, dict):
        return True
    t = c.get("type", "")
    if t == "neoforge:mod_loaded":
        return c.get("modid") in INSTALLED_MODS
    if t == "neoforge:not":
        return not _eval_cond(c.get("value"))
    if t == "neoforge:and":
        return all(_eval_cond(x) for x in c.get("values", []))
    if t == "neoforge:or":
        return any(_eval_cond(x) for x in c.get("values", []))
    if t == "neoforge:tag_empty":
        tag = c.get("tag", "")
        return not TG.has(tag) or not TG.expand(tag)
    if t == "neoforge:true":
        return True
    if t == "neoforge:false":
        return False
    return True


def load_raw():
    raw = {}
    for p in sorted(glob.glob(os.path.join(RECIPE_DIR, "*.json"))):
        name = os.path.basename(p)[:-5]
        raw[("uo", name)] = json.load(open(p, encoding="utf-8"))
    jars = []
    for jp in _jar_paths():
        try:
            z = zipfile.ZipFile(jp)
        except Exception:
            continue
        names = z.namelist()
        if any(n.startswith("data/minecraft/recipe/") for n in names):
            jars.append((jp, {"minecraft"}))
            continue
        bad = False
        if jp.endswith("createaddition-1.7.2.jar"):
            jars.append((jp, {"create", "createaddition"}))
        elif jp.endswith("create-1.21.1-6.0.10.jar"):
            jars.append((jp, {"create"}))
    for jp, nss in jars:
        with zipfile.ZipFile(jp) as z:
            for n in z.namelist():
                m = re.match(r"data/([a-z0-9_]+)/recipe/(.+)\.json$", n)
                if not m or m.group(1) not in nss:
                    continue
                try:
                    d = json.loads(z.read(n).decode("utf-8"))
                except Exception:
                    continue
                if not _eval_cond(d.get("neoforge:conditions")):
                    continue
                src = "van" if m.group(1) == "minecraft" else "cr"
                raw[(src, m.group(1) + ":" + m.group(2))] = d
    return raw


# ── 3. 规范化工具 ─────────────────────────────────────────────────────────────

def cref(x):
    if isinstance(x, str):
        return ("item", x)
    if isinstance(x, dict):
        if "item" in x:
            it = x["item"]
            if isinstance(it, str) and it.startswith("#"):
                return ("tag", it[1:])
            return ("item", it)
        if "tag" in x:
            return ("tag", x["tag"])
        if "fluid" in x or "fluidTag" in x:
            return ("fluid", x.get("fluid") or x.get("fluidTag"))
        if "gas" in x:
            return ("gas", x["gas"])
    return ("other", json.dumps(x, sort_keys=True))


def result_id(d):
    r = d.get("result")
    if isinstance(r, dict):
        return r.get("id") or r.get("item")
    return r


def parse_shaped(name, d):
    t = d.get("type", "")
    if t not in ("minecraft:crafting_shaped", "create:mechanical_crafting"):
        return None
    pat = d.get("pattern") or []
    key = d.get("key") or {}
    if not pat:
        return None
    W = max(len(r) for r in pat)
    grid = [[None if (r + " " * (W - len(r)))[j] == " "
             else cref(key.get((r + " " * (W - len(r)))[j], "?")) for j in range(W)]
            for r in pat]
    rows = [i for i in range(len(grid)) if any(c is not None for c in grid[i])]
    cols = [j for j in range(W) if any(grid[i][j] is not None for i in range(len(grid)))]
    if not rows or not cols:
        return None
    grid = [[grid[i][j] for j in range(min(cols), max(cols) + 1)]
            for i in range(min(rows), max(rows) + 1)]
    mirror = (t == "minecraft:crafting_shaped") or bool(d.get("accept_mirrored"))
    return {"grid": grid, "h": len(grid), "w": len(grid[0]), "out": result_id(d),
            "mirror": mirror, "type": t, "id": name}


def parse_shapeless(name, d):
    if d.get("type") != "minecraft:crafting_shapeless":
        return None
    ings = [cref(x) for x in (d.get("ingredients") or [])]
    return {"ings": ings, "out": result_id(d), "id": name}


def covers(ings_a, ings_b):
    """a 的每条原料可双射嵌入 b（len(a) <= len(b)）。"""
    n, m = len(ings_a), len(ings_b)
    if n > m:
        return False
    adj = [[j for j in range(m) if overlap(ings_a[i], ings_b[j])] for i in range(n)]
    if any(not x for x in adj):
        return False
    matchb = [-1] * m

    def dfs(i, seen):
        for j in adj[i]:
            if j in seen:
                continue
            seen.add(j)
            if matchb[j] == -1 or dfs(matchb[j], seen):
                matchb[j] = i
                return True
        return False
    return all(dfs(i, set()) for i in range(n))


def match_bijection(ings_a, ings_b):
    n = len(ings_a)
    if n != len(ings_b):
        return False
    adj = [[j for j in range(n) if overlap(ings_a[i], ings_b[j])] for i in range(n)]
    if any(not a for a in adj):
        return False
    matchb = [-1] * n

    def dfs(i, seen):
        for j in adj[i]:
            if j in seen:
                continue
            seen.add(j)
            if matchb[j] == -1 or dfs(matchb[j], seen):
                matchb[j] = i
                return True
        return False
    return all(dfs(i, set()) for i in range(n))


def shapes_overlap(a, b):
    ga, gb = a["grid"], b["grid"]
    if a["h"] != b["h"] or a["w"] != b["w"]:
        return False
    variants = [(ga, gb)]
    if b["mirror"]:
        variants.append((ga, [row[::-1] for row in gb]))
    if a["mirror"]:
        variants.append(([row[::-1] for row in ga], gb))
    for xa, xb in variants:
        ok = True
        for i in range(a["h"]):
            for j in range(a["w"]):
                ca, cb = xa[i][j], xb[i][j]
                if (ca is None) != (cb is None) or (ca is not None and not overlap(ca, cb)):
                    ok = False
                    break
            if not ok:
                break
        if ok:
            return True
    return False


SINGLE_TYPES = ("create:pressing", "create:crushing", "create:milling", "create:splashing",
                "create:haunting", "create:cutting", "create:deploying", "create:filling",
                "create:emptying", "createaddition:rolling", "createaddition:charging",
                "createaddition:liquid_burning", "create:item_application",
                "minecraft:smelting", "minecraft:blasting", "minecraft:smoking",
                "minecraft:campfire_cooking")


def ins_of(d):
    t = d.get("type", "")
    if t in SINGLE_TYPES or t == "create:sequenced_assembly" or t in ("create:mixing", "create:compacting"):
        return [cref(x) for x in (d.get("ingredients") or [])]
    return []


def outs_of(d):
    res = []
    if d.get("result") is not None:
        res.append(d["result"])
    res += d.get("results") or []
    out = []
    for x in res:
        if isinstance(x, str):
            out.append(x)
        elif isinstance(x, dict):
            out.append(x.get("id") or x.get("item"))
    return tuple(sorted(x for x in out if x))


def item_spec_match(need, tok):
    """machine_recipe / chemistry_pool 的 ItemSpec/Ingredient 对状态 token 的匹配。"""
    kind, tid = tok
    it = need.get("item")
    tag = need.get("tag")
    if it and it.startswith("#"):
        tag, it = it[1:], None
    if it:
        if kind == "item":
            return tid == it
        return kind == "tag" and TG.has(tid) and it in TG.expand(tid)
    if tag:
        if kind == "item":
            return TG.has(tag) and tid in TG.expand(tag)
        if kind == "tag":
            if tid == tag:
                return True
            return TG.has(tid) and TG.has(tag) and bool(TG.expand(tid) & TG.expand(tag))
    return False


def machine_state_satisfies(state, rec):
    rem = collections.Counter()
    for tok, bf in state["items"]:
        rem[(tok, bf)] += 1
    for need in rec["items"]:
        bf = need["bf"]
        found = False
        for key in list(rem.keys()):
            if rem[key] <= 0:
                continue
            if not item_spec_match(need["spec"], key[0]):
                continue
            if bf and key[1] != bf:
                continue
            rem[key] -= 1
            found = True
            break
        if not found:
            return False
    for fid, amt in rec["fluids"]:
        if amt <= 0:
            continue
        if state["fluids"].get(fid, 0) < amt:
            return False
    for gid, amt, comp in rec["gases"]:
        if amt <= 0:
            continue
        s = state["gases"].get(gid)
        if s is None or s[0] < amt:
            return False
        if gid.endswith(":mixed_gas") and comp and s[1] != comp:
            return False
    return True


def _norm_bf(x):
    if not x:
        return ""
    return x if ":" in x else "unit_operations:" + x


def parse_machine_recipe(name, d):
    items = []
    for x in (d.get("inputs") or {}).get("items") or []:
        bf = _norm_bf(x.get("bottle_fluid"))
        for _ in range(x.get("count", 1)):
            items.append({"spec": x, "bf": bf})
    fluids = [(x.get("fluid"), x.get("amount", 0) or 0)
              for x in (d.get("inputs") or {}).get("fluids") or []]
    gases = []
    for x in (d.get("inputs") or {}).get("gases") or []:
        comp = x.get("comp") or {}
        comp = {(k if ":" in k else "unit_operations:" + k): v for k, v in comp.items()}
        gases.append((x.get("gas") or x.get("fluid"), x.get("amount", 0) or 0, comp))
    ip = d.get("inputs") or {}
    ec = len(ip.get("items") or []) + len(ip.get("fluids") or []) + len(ip.get("gases") or [])
    op = d.get("outputs") or {}
    outs = []
    for x in op.get("items") or []:
        outs.append(("item", x.get("id"), x.get("count", 1)))
    for x in op.get("fluids") or []:
        outs.append(("fluid", x.get("fluid"), x.get("amount", 0)))
    for x in op.get("gases") or []:
        outs.append(("gas", x.get("gas") or x.get("fluid"), x.get("amount", 0)))
    return {"id": name, "machine": d.get("machine"), "items": items, "fluids": fluids,
            "gases": gases, "outs": tuple(sorted(outs)), "entry_count": ec}


def state_of(rec):
    def tok(x):
        if x.get("item"):
            it = x["item"]
            return ("tag", it[1:]) if it.startswith("#") else ("item", it)
        return ("tag", x.get("tag"))
    st = {"items": [(tok(x["spec"]), x["bf"]) for x in rec["items"]], "fluids": {}, "gases": {}}
    for fid, amt in rec["fluids"]:
        if amt > 0:
            st["fluids"][fid] = st["fluids"].get(fid, 0) + amt
    for gid, amt, comp in rec["gases"]:
        if amt > 0:
            old = st["gases"].get(gid, (0, None))
            st["gases"][gid] = (old[0] + amt, comp if comp else old[1])
    return st


def parse_chem(name, d):
    items = []
    for x in d.get("item_inputs") or []:
        ing = x.get("ingredient") or {}
        for _ in range(x.get("count", 1)):
            items.append({"spec": ing, "bf": ""})
    fluids = [(x.get("fluid"), x.get("amount", 0) or 0) for x in d.get("fluid_inputs") or []]
    gases = []
    for x in d.get("gas_inputs") or []:
        comp = x.get("comp") or {}
        comp = {(k if ":" in k else "unit_operations:" + k): v for k, v in comp.items()}
        gases.append((x.get("fluid") or x.get("gas"), x.get("amount", 0) or 0, comp))
    ec = (len(d.get("item_inputs") or []) + len(d.get("fluid_inputs") or [])
          + len(d.get("gas_inputs") or []))
    outs = []
    for x in d.get("item_outputs") or []:
        outs.append(("item", x.get("id"), x.get("count", 1)))
    for x in d.get("fluid_outputs") or []:
        outs.append(("fluid", x.get("fluid"), x.get("amount", 0)))
    for x in d.get("gas_outputs") or []:
        outs.append(("gas", x.get("fluid") or x.get("gas"), x.get("amount", 0)))
    return {"id": name, "machine": "chemistry_pool", "items": items, "fluids": fluids,
            "gases": gases, "outs": tuple(sorted(outs)), "entry_count": ec,
            "priority": d.get("priority", 0) or 0}


# ── 4. 各检查 ─────────────────────────────────────────────────────────────────

def audit(raw):
    res = {}
    # 1) 合成池
    shaped, shapeless = [], []
    for (src, name), d in raw.items():
        p = parse_shaped(name, d)
        if p:
            p["src"] = src
            shaped.append(p)
        q = parse_shapeless(name, d)
        if q:
            q["src"] = src
            shapeless.append(q)
    c1, c2, c3 = [], [], []
    for i in range(len(shaped)):
        a = shaped[i]
        for j in range(i + 1, len(shaped)):
            b = shaped[j]
            if a["src"] != "uo" and b["src"] != "uo":
                continue
            if a["out"] == b["out"]:
                continue
            if shapes_overlap(a, b):
                c1.append({"a": a["id"], "a_src": a["src"], "b": b["id"], "b_src": b["src"],
                           "a_out": a["out"], "b_out": b["out"]})
    for a in shaped:
        flat = [c for row in a["grid"] for c in row if c is not None]
        for b in shapeless:
            if a["src"] != "uo" and b["src"] != "uo":
                continue
            if a["out"] == b["out"]:
                continue
            if match_bijection(flat, b["ings"]):
                c2.append({"a": a["id"], "b": b["id"], "a_out": a["out"], "b_out": b["out"]})
    for i in range(len(shapeless)):
        a = shapeless[i]
        for j in range(i + 1, len(shapeless)):
            b = shapeless[j]
            if a["src"] != "uo" and b["src"] != "uo":
                continue
            if a["out"] == b["out"] or len(a["ings"]) != len(b["ings"]):
                continue
            if match_bijection(a["ings"], b["ings"]):
                c3.append({"a": a["id"], "b": b["id"], "a_out": a["out"], "b_out": b["out"]})
    res["craft_shaped_shaped"] = c1
    res["craft_shaped_shapeless"] = c2
    res["craft_shapeless_shapeless"] = c3

    # 2) 单/首原料加工池
    c4 = []
    for typ in SINGLE_TYPES:
        rs = [(src, name, d) for (src, name), d in raw.items() if d.get("type") == typ]
        for i in range(len(rs)):
            sa, na, da = rs[i]
            ia = ins_of(da)
            if not ia:
                continue
            for j in range(i + 1, len(rs)):
                sb, nb, db = rs[j]
                if sa != "uo" and sb != "uo":
                    continue
                if outs_of(da) == outs_of(db):
                    continue
                ib = ins_of(db)
                if not ib:
                    continue
                if not overlap(ia[0], ib[0]):
                    continue
                if typ in ("create:deploying", "create:filling", "create:emptying",
                           "create:item_application", "createaddition:liquid_burning"):
                    if not (all(any(overlap(x, y) for y in ib) for x in ia)
                            or all(any(overlap(x, y) for y in ia) for x in ib)):
                        continue
                c4.append({"type": typ, "a": na, "a_src": sa, "a_in": [list(x) for x in ia],
                           "a_out": list(outs_of(da)), "b": nb, "b_src": sb,
                           "b_in": [list(x) for x in ib], "b_out": list(outs_of(db))})
    res["single_input"] = c4

    # 3) 工作盆 mixing/compacting
    sub, tie = [], []
    for typ in ("create:mixing", "create:compacting"):
        rs = [(src, name, d) for (src, name), d in raw.items() if d.get("type") == typ]
        for i in range(len(rs)):
            sa, na, da = rs[i]
            ia = ins_of(da)
            for j in range(len(rs)):
                if i == j:
                    continue
                sb, nb, db = rs[j]
                if sa != "uo" and sb != "uo":
                    continue
                if outs_of(da) == outs_of(db):
                    continue
                ib = ins_of(db)
                if not ia or not ib or len(ia) > len(ib):
                    continue
                if not covers(ia, ib):
                    continue
                item = {"type": typ, "a": na, "a_src": sa, "a_n": len(ia),
                        "b": nb, "b_src": sb, "b_n": len(ib),
                        "a_out": list(outs_of(da)), "b_out": list(outs_of(db))}
                if len(ia) == len(ib) and match_bijection(ib, ia):
                    tie.append(item)
                else:
                    sub.append(item)
    res["basin_subset_benign"] = sub
    res["basin_equal_len_conflict"] = tie

    # 4) machine_recipe 遮蔽
    by_machine = collections.defaultdict(list)
    for (src, name), d in raw.items():
        if src == "uo" and d.get("type") == "unit_operations:machine_recipe":
            by_machine[d.get("machine")].append(parse_machine_recipe(name, d))
    shadows = []
    for m, rs in sorted(by_machine.items()):
        for B in rs:
            stB = state_of(B)
            sh = []
            for A in rs:
                if A is B or A["outs"] == B["outs"]:
                    continue
                if not machine_state_satisfies(stB, A):
                    continue
                if (A["entry_count"] > B["entry_count"]
                        or (A["entry_count"] == B["entry_count"] and A["id"] < B["id"])):
                    sh.append({"id": A["id"], "entries": A["entry_count"], "outs": A["outs"]})
            if sh:
                shadows.append({"machine": m, "shadowed": B["id"], "entries": B["entry_count"],
                                "outs": B["outs"], "by": sh})
    res["machine_recipe_shadows"] = shadows

    # 5) chemistry_pool 遮蔽
    cps = [parse_chem(name, d) for (src, name), d in raw.items()
           if src == "uo" and d.get("type") == "unit_operations:chemistry_pool"]
    chem_sh = []
    for B in cps:
        stB = state_of(B)
        sh = []
        for A in cps:
            if A is B or A["outs"] == B["outs"]:
                continue
            if not machine_state_satisfies(stB, A):
                continue
            ka = (-A["priority"], -A["entry_count"], A["id"])
            kb = (-B["priority"], -B["entry_count"], B["id"])
            if ka < kb:
                sh.append({"id": A["id"], "priority": A["priority"], "entries": A["entry_count"]})
        if sh:
            chem_sh.append({"shadowed": B["id"], "priority": B["priority"],
                            "entries": B["entry_count"], "outs": B["outs"], "by": sh})
    res["chemistry_pool_shadows"] = chem_sh

    # 6) 序列装配起始料
    seqs, proc = [], collections.defaultdict(list)
    for (src, name), d in raw.items():
        t = d.get("type", "")
        if t == "create:sequenced_assembly":
            steps = d.get("sequence") or []
            seqs.append((src, name, cref(d.get("ingredient")),
                         steps[0].get("type") if steps else None, outs_of(d)))
        elif t in ("create:pressing", "create:deploying", "create:filling"):
            proc[t].append((src, name, ins_of(d), outs_of(d)))
    c6 = []
    for src, name, ing, ft, o in seqs:
        for ps, pn, pi, po in proc.get(ft, []):
            if pi and overlap(ing, pi[0]):
                c6.append({"seq": name, "seq_src": src, "start": list(ing),
                           "first_step": ft, "other": pn, "other_src": ps,
                           "other_in": [list(x) for x in pi], "other_out": list(po)})
        for src2, name2, ing2, ft2, o2 in seqs:
            if name2 <= name or ft2 != ft:
                continue
            if (src == "uo" or src2 == "uo") and overlap(ing, ing2):
                c6.append({"seq": name, "seq_src": src, "start": list(ing),
                           "first_step": ft, "other": name2, "other_src": src2,
                           "other_in": [list(ing2)], "other_out": list(o2)})
    res["sequenced_start_overlap"] = c6
    return res


def main():
    raw = load_raw()
    res = audit(raw)
    out = {
        "meta": {"recipes": len(raw), "uo": sum(1 for k in raw if k[0] == "uo")},
        "counts": {k: len(v) for k, v in res.items()},
        "details": res,
    }
    with open(os.path.join(HERE, "conflict_audit.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print("读取配方 %d 条（我方 %d）" % (len(raw), out["meta"]["uo"]))
    print("合成池冲突： shaped-shaped %d | shaped-shapeless %d | shapeless-shapeless %d"
          % (len(res["craft_shaped_shaped"]), len(res["craft_shaped_shapeless"]),
             len(res["craft_shapeless_shapeless"])))
    print("单/首原料加工冲突： %d" % len(res["single_input"]))
    for x in res["single_input"]:
        print("  [%s] %s:%s <-> %s:%s" % (x["type"], x["a_src"], x["a"], x["b_src"], x["b"]))
    print("工作盆： 真子集(条目数少→被更专门配方压住，按 Create 排序安全) %d | 同条目数真冲突 %d"
          % (len(res["basin_subset_benign"]), len(res["basin_equal_len_conflict"])))
    print("machine_recipe 被遮蔽： %d" % len(res["machine_recipe_shadows"]))
    for s in res["machine_recipe_shadows"]:
        print("  [%s] %s 被 %s 压住" % (s["machine"], s["shadowed"],
                                    ", ".join(x["id"] for x in s["by"])))
    print("chemistry_pool 被遮蔽： %d" % len(res["chemistry_pool_shadows"]))
    for s in res["chemistry_pool_shadows"]:
        print("  %s 被 %s 压住" % (s["shadowed"], ", ".join(x["id"] for x in s["by"])))
    print("序列装配起始料重叠： %d" % len(res["sequenced_start_overlap"]))
    print("写到 %s" % os.path.join(HERE, "conflict_audit.json"))
    return 0


if __name__ == "__main__":
    sys.exit(main())

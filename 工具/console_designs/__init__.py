# -*- coding: utf-8 -*-
"""46 台终端活跃设计真值（R2 clean-only 五面区分版，由 gen_console_terminal_assets.py 汇总）。

2026-12-30 用户确认实装 R2（「终端还可以，实装改动吧」「只要 clean 版本」），随后追加两池
（「化学反应池和电解池也改了吧」）。唯一活跃设计源 = 预览目录 designs.py 逐组并入的 10 个模块：
  r2_a1.py  工艺前道 6 台     r2_a2.py  工艺前道 5 台
  r2_b1.py  工艺后道 5 台     r2_b2.py  工艺后道 + 分选/磁压 5 台
  r2_c1.py  气体处理 5 台     r2_c2.py  气体处理 + 板框压滤 4 台
  r2_d.py   冶金 + 机床 6 台  r2_e1.py  终局奇观 4 台    r2_e2.py  发电 4 台
  r2_pools.py  两池终端 2 台（chemistry_pool_terminal / electrolysis_pool_terminal；
               来自 预览/池终端贴图重置-R2-20261230/designs.py）
合计 46 台 = 44 台 machine_console_*（与 console_term_catalog.CATALOG 的 id 一一对应，无缺、无多、
无重名）+ 2 台池终端（独立清单 POOL_IDS，**不**并入 CATALOG 的 44 台统计）。
（2026-12-31：基岩合金锻造台机器/中控台移除，bedrock_forge 设计从 r2_e1 与 CATALOG 同步去掉，48/46 → 47/45。）
（2026-12-31：金属链优化熔铸炉整机/中控台移除，melting_furnace 设计从 r2_d 与 CATALOG 同步去掉，47/45 → 46/44。）

加载规则：本包**只加载 r2_*.py**（固定名单，顺序 = CATALOG 分组顺序 + 末尾两池）。
旧 ``group_*.py``（粗粒度）、``m*.py``（m01–m15 老细节版）与 ``s*.py``（减法备份）仅作历史保留，
不再被加载，避免同一 id 出现双真值 / 旧设计意外覆盖 R2；以后要回退请改这里的模块名单，
不要恢复 glob 通配。

每个子模块导出 DESIGNS = {machine_id: {"desc": str, "front": fn, "side": fn,
"top": fn, "back": fn, "bottom": fn}}，fn(canvas) 在 16×16 Canvas 上逐像素作画。
R2 模块只依赖 console_term_lib（r2_a1 另用 console_term_body 取主体色真值）；
机壳色由 LIB.set_machine_body(mid, BODY.BODY_COLORS[mid][0]) + LIB.render_face(..., "clean", mid=mid) 派生。
两池终端主体色（#8fa58c 鼠尾草绿搪瓷 / #7d92a8 钢蓝搪瓷）已补入 console_term_body.BODY_COLORS。
"""
import importlib
import os

import console_term_catalog as CAT

_HERE = os.path.dirname(os.path.abspath(__file__))

# 唯一活跃名单（R2 九组 + 两池；顺序 = CATALOG 的 A→E 分组顺序，两池在末尾）。
_MODULES = (
    "r2_a1", "r2_a2",
    "r2_b1", "r2_b2",
    "r2_c1", "r2_c2",
    "r2_d",
    "r2_e1", "r2_e2",
    "r2_pools",
)

# 44 台 machine_console_*（CATALOG 口径；2026-12-31 移出 bedrock_forge 46→45、melting_furnace 45→44）与两池终端（独立清单，不进 CATALOG）。
MACHINE_IDS = tuple(CAT.IDS)
POOL_IDS = ("chemistry_pool_terminal", "electrolysis_pool_terminal")
ALL_IDS = MACHINE_IDS + POOL_IDS

DESIGNS = {}
_SOURCES = {}
for _name in _MODULES:
    _mod = importlib.import_module("console_designs." + _name)
    for _k, _v in _mod.DESIGNS.items():
        if _k in DESIGNS:
            raise AssertionError(
                "R2 设计 id 重复：%s（%s 与 %s）" % (_k, _SOURCES[_k], _name))
        DESIGNS[_k] = _v
        _SOURCES[_k] = _name

assert set(DESIGNS) == set(ALL_IDS), (
    "R2 活跃设计清单与目录/池清单不一致：缺 %s / 多 %s" % (
        sorted(set(ALL_IDS) - set(DESIGNS)), sorted(set(DESIGNS) - set(ALL_IDS))))
assert len(DESIGNS) == 46 and len(MACHINE_IDS) == 44 and len(POOL_IDS) == 2 and len(_MODULES) == 10, (
    len(DESIGNS), len(MACHINE_IDS), len(POOL_IDS), len(_MODULES))

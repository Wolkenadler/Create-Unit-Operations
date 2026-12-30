# -*- coding: utf-8 -*-
"""46 台中控台逐像素绘制模块（按机器组/细粒度拆分，由 gen_console_terminal_assets.py 汇总）。

每个子模块导出 DESIGNS = {machine_id: {"desc": str, "front": fn, "side": fn,
"top": fn, "back": fn, "bottom": fn}}，fn(canvas) 在 16×16 Canvas 上逐像素作画。

加载顺序：先 group_*.py（粗粒度），再 m*.py（细粒度，每文件 2-4 台）。
后加载的同 id 定义覆盖前者 —— 细粒度模块优先，互不冲突。
"""
import glob
import importlib
import os

_HERE = os.path.dirname(os.path.abspath(__file__))

DESIGNS = {}
_SOURCES = {}
for _pattern in ("group_*.py", "m*.py"):
    # 2026-12-30 用户澄清：保留 m01–m15 老细节版为最终输出；s*.py 减法版仅作未用备份，不加载。
    for _path in sorted(glob.glob(os.path.join(_HERE, _pattern))):
        _name = os.path.splitext(os.path.basename(_path))[0]
        if _name.startswith("_"):
            continue
        _mod = importlib.import_module("console_designs." + _name)
        for _k, _v in _mod.DESIGNS.items():
            DESIGNS[_k] = _v
            _SOURCES[_k] = _name

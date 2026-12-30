# -*- coding: utf-8 -*-
"""历史入口已让位（2026-12-30）。

原脚本生成 23 台中控台「共用一套贴图/模型」的资源。现由
``工具/gen_console_terminal_assets.py`` 作为 ``machine_console_*`` 全部 46 台
（含原 21 台：19 工位 + sorting_table/magnetic_press）的**唯一写出点**：
每台机器按功能独立逐像素绘制 5 面贴图 × 3 档 palette，模型/blockstate/item
全部指向每台专属的 ``machine_console_<mid>_<palette>``。

保留本文件名只为兼容旧命令：运行它等同运行新的唯一生成器，不再写出共享
``machine_console_{neutral,clean,steel}.json`` 覆盖模型，也不会复活已退役的
``machine_console_chemistry_pool`` / ``machine_console_electrolysis_pool``。
（这两台方块的终端已是 ``chemistry_pool_terminal`` / ``electrolysis_pool_terminal``，
其模型仍走 v4_console_* 共享贴图，由 gen_v4_blocks_assets.py 维护。）
"""
import os
import sys

sys.dont_write_bytecode = True
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)


def main():
    import gen_console_terminal_assets as CT
    print("gen_machine_console.py → 已让位给 gen_console_terminal_assets.py")
    CT.main()


if __name__ == "__main__":
    main()

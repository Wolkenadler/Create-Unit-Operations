# -*- coding: utf-8 -*-
"""check_gas_pump_uv.py -- 已弃用（2026-10-04）。

本判据已被 工具/check_model_uv.py 取代，射程曾指向 预览/气体泵/mc/ （预览镜像树）。
保留本文件仅为留沿革，不再扫描；无论如何 exit 0。

为什么弃用：本 wrapper 相对 check_model_uv.py **没有任何自己的规则** —— 它只把
check_model_uv 的 ROOT / MODELS_DIR 重指到 「预览/气体泵/mc/...」 那棵**镜像树**。
那些镜像文件当初只为「本轮不许写进 src/」而生成，如今出货物已落在 src/，
镜像树陈旧且无人引用，于是本判据永远红、与出货物脱节、污染信噪。

注：本文件原有的 `--check` 参数闸（防「无参静默假绿」）随之作废 —— 弃用通告**每次运行都
无条件打印**，本就杜绝了静默假绿，故不再需要参数闸。

要扫出货物请直接跑： python 工具/check_model_uv.py
（它覆盖同一套检查：UV 越界 / 贴图缺失 / R4 零面 element，射程 = src/ 全树。）
"""

import sys

sys.stdout.reconfigure(encoding="utf-8")

print("本判据已被 check_model_uv.py 取代，射程曾指向 预览/ 镜像树（2026-10-04 弃用）")
print("  ⇒ 请运行：python 工具/check_model_uv.py（扫 src/ 全树：UV 越界 / 贴图缺失 / 零面 element）")

sys.exit(0)

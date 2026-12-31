#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_structure_assets.py -- 生成光刻机 12 件静态结构件的登记资产。

写入 src（这是本脚本的用途，与只读的 gen_part_shapes.py 不同）：
  * assets/unit_operations/blockstates/<id>.json
  * assets/unit_operations/models/item/<id>.json
  * data/unit_operations/loot_table/blocks/<id>.json

9 件四向对称结构件用单变体 ""；control_panel / viewport / fe_port
3 件有正面，用 4 个 facing 变体（control_panel 另有 formed 属性 → facing × formed 8 变体）。
旧竖炉 / 重工业炉 / 直拉炉旧结构件及其 block model / texture 生成条目已随旧体系删除。

🔴 单变体一律只写 ""（无显式键）—— 本工程实测「"" 与显式键同表」会
Overlapping definition（判据：工具/check_blockstates.py）。
🔴 变体键顺序/角度口径与 chemistry_pool.json 一致：north=0 / east=90 / south=180 / west=270。

用法（工程根目录）：python 工具/gen_structure_assets.py [--check]
  --check 只打印将写出的内容，不落盘。
"""

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, 'src', 'main', 'resources', 'assets', 'unit_operations')
DATA = os.path.join(ROOT, 'src', 'main', 'resources', 'data', 'unit_operations')

SYMMETRIC = [
    'casing', 'plinth', 'frame_post', 'frame_beam', 'wafer_stage',
    'lens_barrel', 'reticle_stage', 'source_chamber', 'vent_panel',
]
DIRECTIONAL = ['control_panel', 'viewport', 'fe_port']
FACINGS = [('north', 0), ('east', 90), ('south', 180), ('west', 270)]


def blockstate(bid, directional):
    model = 'unit_operations:block/%s' % bid
    if bid == 'control_panel':
        # 🔴 控制器多一个 formed 属性（LithographyControllerBlock.FORMED）：
        #    变体必须把 facing × formed 的 8 种组合都列全，不能用 facing 兜底键
        #    （否则 formed=true 会落到 missing model）。
        variants = {}
        for name, y in FACINGS:
            for formed in ('false', 'true'):
                entry = {'model': model}
                if y:
                    entry['y'] = y
                variants['facing=%s,formed=%s' % (name, formed)] = entry
        return {'variants': variants}
    if directional:
        variants = {}
        for name, y in FACINGS:
            entry = {'model': model}
            if y:
                entry['y'] = y
            variants['facing=%s' % name] = entry
        return {'variants': variants}
    # 四向对称：只用 "" 兜底键（不带任何显式键）
    return {'variants': {'': {'model': model}}}


def item_model(bid):
    return {'parent': 'unit_operations:block/%s' % bid}


def loot_table(bid):
    return {
        'type': 'minecraft:block',
        'pools': [{
            'rolls': 1,
            'bonus_rolls': 0,
            'entries': [{
                'type': 'minecraft:item',
                'name': 'unit_operations:%s' % bid,
            }],
            'conditions': [{'condition': 'minecraft:survives_explosion'}],
        }],
    }


def write(path, obj, check_only):
    text = json.dumps(obj, indent=2, ensure_ascii=False) + '\n'
    if check_only:
        print('=== %s ===' % os.path.relpath(path, ROOT).replace('\\', '/'))
        print(text)
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)
    print('wrote %s' % os.path.relpath(path, ROOT).replace('\\', '/'))


def main():
    check_only = '--check' in sys.argv
    blocks = [(b, False) for b in SYMMETRIC] + [(b, True) for b in DIRECTIONAL]
    for bid, directional in blocks:
        write(os.path.join(ASSETS, 'blockstates', '%s.json' % bid),
              blockstate(bid, directional), check_only)
        write(os.path.join(ASSETS, 'models', 'item', '%s.json' % bid),
              item_model(bid), check_only)
        write(os.path.join(DATA, 'loot_table', 'blocks', '%s.json' % bid),
              loot_table(bid), check_only)


if __name__ == '__main__':
    main()

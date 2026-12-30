#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_part_shapes.py -- 为「本轮新增的静态方块」推导碰撞/选中盒。

只读，不写工程。读入：
  * 光刻机结构件 12 件：预览/光刻机结构件/mc/.../models/block/<id>.json（本轮拷进 src）
  * （2026-12-28：气体收集室 gas_chamber 已退役删除，不再列入 BLOCKS）

算法与 工具/gen_machine_shapes.py 逐字同款（本文件是它在"非机床方块"上的复用）：
  1. 逐 element 出一个整数盒（rotation 感知的 AABB，各轴 floor-min / ceil-max），
     夹到该方块自己的 0..16（越出本格的装饰凸台在碰撞里不该占邻居格 -> 夹掉）；
  2. 贪心合并「并集多出来的体积最小」的一对盒，直到该方块剩 <= TARGET_BOXES 个。

为什么不是单一并集盒：藤框/笼架式模型（source_chamber / frame_post / viewport）
的 element 会碰到八个角 -> 单盒就是整格 -> 玩家撞空气。多盒贴着实心材料走。

覆盖率：每个最终盒都是 element 盒的并集 -> 恒包含参照（element 盒并集）-> 覆盖恒 1.0。
脚本照旧打印覆盖率，回归（丢盒/缩盒）肉眼可见。

用法（工程根目录）：python 工具/gen_part_shapes.py          # 报告
                      python 工具/gen_part_shapes.py --java  # 出 Java 字面量
"""

import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_MODELS = os.path.join(ROOT, 'src', 'main', 'resources', 'assets',
                          'unit_operations', 'models', 'block')
PREVIEW_MODELS = os.path.join(ROOT, '预览', '光刻机结构件', 'mc', 'src', 'main',
                              'resources', 'assets', 'unit_operations', 'models', 'block')

# (java 变量名, id, 模型绝对路径) —— 顺序 = 报告与 Java 输出顺序
BLOCKS = [
    ('CASING', 'casing', os.path.join(PREVIEW_MODELS, 'casing.json')),
    ('PLINTH', 'plinth', os.path.join(PREVIEW_MODELS, 'plinth.json')),
    ('FRAME_POST', 'frame_post', os.path.join(PREVIEW_MODELS, 'frame_post.json')),
    ('FRAME_BEAM', 'frame_beam', os.path.join(PREVIEW_MODELS, 'frame_beam.json')),
    ('WAFER_STAGE', 'wafer_stage', os.path.join(PREVIEW_MODELS, 'wafer_stage.json')),
    ('LENS_BARREL', 'lens_barrel', os.path.join(PREVIEW_MODELS, 'lens_barrel.json')),
    ('CONTROL_PANEL', 'control_panel', os.path.join(PREVIEW_MODELS, 'control_panel.json')),
    ('RETICLE_STAGE', 'reticle_stage', os.path.join(PREVIEW_MODELS, 'reticle_stage.json')),
    ('SOURCE_CHAMBER', 'source_chamber', os.path.join(PREVIEW_MODELS, 'source_chamber.json')),
    ('VIEWPORT', 'viewport', os.path.join(PREVIEW_MODELS, 'viewport.json')),
    ('VENT_PANEL', 'vent_panel', os.path.join(PREVIEW_MODELS, 'vent_panel.json')),
    ('FE_PORT', 'fe_port', os.path.join(PREVIEW_MODELS, 'fe_port.json')),
    # 🔸 2026-11-22：竖炉 4 件旧件 + 重工业耐火炉 7 件新件
    #    （模型由 工具/gen_structure_assets.py 写在 src，不在预览树）。
    ('HEATING_COIL', 'heating_coil', os.path.join(SRC_MODELS, 'heating_coil.json')),
    ('TOP_CAP', 'top_cap', os.path.join(SRC_MODELS, 'top_cap.json')),
    ('CRUCIBLE', 'crucible', os.path.join(SRC_MODELS, 'crucible.json')),
    ('PULL_CHAMBER', 'pull_chamber', os.path.join(SRC_MODELS, 'pull_chamber.json')),
    ('FIREBRICK_BASE', 'firebrick_base', os.path.join(SRC_MODELS, 'firebrick_base.json')),
    ('FIREBRICK_WALL', 'firebrick_wall', os.path.join(SRC_MODELS, 'firebrick_wall.json')),
    ('IRON_POST', 'iron_post', os.path.join(SRC_MODELS, 'iron_post.json')),
    ('IRON_BEAM', 'iron_beam', os.path.join(SRC_MODELS, 'iron_beam.json')),
    ('HEAT_WINDOW', 'heat_window', os.path.join(SRC_MODELS, 'heat_window.json')),
    ('EXHAUST_STACK', 'exhaust_stack', os.path.join(SRC_MODELS, 'exhaust_stack.json')),
    ('WINCH_CAP', 'winch_cap', os.path.join(SRC_MODELS, 'winch_cap.json')),
]

TARGET_BOXES = 10


def element_aabb(e):
    frm = e['from']
    to = e['to']
    corners = [[x, y, z] for x in (frm[0], to[0])
               for y in (frm[1], to[1])
               for z in (frm[2], to[2])]
    r = e.get('rotation')
    if r:
        ax = {'x': 0, 'y': 1, 'z': 2}[r['axis']]
        ang = math.radians(r['angle'])
        ox, oy, oz = r['origin']
        ca, sa = math.cos(ang), math.sin(ang)
        out = []
        for p in corners:
            v = [p[0] - ox, p[1] - oy, p[2] - oz]
            if ax == 0:
                nv = [v[0], v[1] * ca - v[2] * sa, v[1] * sa + v[2] * ca]
            elif ax == 1:
                nv = [v[0] * ca + v[2] * sa, v[1], -v[0] * sa + v[2] * ca]
            else:
                nv = [v[0] * ca - v[1] * sa, v[0] * sa + v[1] * ca, v[2]]
            out.append([nv[0] + ox, nv[1] + oy, nv[2] + oz])
        corners = out
    lo = [min(c[i] for c in corners) for i in range(3)]
    hi = [max(c[i] for c in corners) for i in range(3)]
    return lo, hi


def load_element_boxes(path):
    with open(path, encoding='utf-8') as fh:
        data = json.load(fh)
    out = []
    for e in data.get('elements') or []:
        lo, hi = element_aabb(e)
        lo = [float(max(0.0, min(16.0, int(math.floor(v))))) for v in lo]
        hi = [float(max(0.0, min(16.0, int(math.ceil(v))))) for v in hi]
        if all(hi[i] > lo[i] for i in range(3)):
            out.append((lo, hi))
    return out


def volume(b):
    return (b[1][0] - b[0][0]) * (b[1][1] - b[0][1]) * (b[1][2] - b[0][2])


def union_box(a, b):
    return ([min(a[0][i], b[0][i]) for i in range(3)],
            [max(a[1][i], b[1][i]) for i in range(3)])


def merge_to_target(boxes, target=TARGET_BOXES):
    bs = []
    for b in boxes:
        if b not in bs:
            bs.append(b)
    while len(bs) > 1:
        best = None
        best_cost = None
        for i in range(len(bs)):
            for j in range(i + 1, len(bs)):
                m = union_box(bs[i], bs[j])
                cost = volume(m) - volume(bs[i]) - volume(bs[j])
                if best_cost is None or cost < best_cost:
                    best_cost = cost
                    best = (i, j)
        if len(bs) > target or best_cost <= 1e-9:
            i, j = best
            m = union_box(bs[i], bs[j])
            bs = [b for k, b in enumerate(bs) if k not in (i, j)] + [m]
        else:
            break
    return bs


def voxel_set(boxes):
    s = set()
    for lo, hi in boxes:
        for x in range(int(lo[0]), int(hi[0])):
            for y in range(int(lo[1]), int(hi[1])):
                for z in range(int(lo[2]), int(hi[2])):
                    s.add((x, y, z))
    return s


def fmt(b):
    return '{%d, %d, %d, %d, %d, %d}' % (
        round(b[0][0]), round(b[0][1]), round(b[0][2]),
        round(b[1][0]), round(b[1][1]), round(b[1][2]))


def compute():
    result = []
    for var, bid, path in BLOCKS:
        els = load_element_boxes(path)
        boxes = merge_to_target(els)
        boxes.sort(key=lambda b: (b[0][0], b[0][1], b[0][2], b[1][0], b[1][1], b[1][2]))
        ref = voxel_set(els)
        shape = voxel_set(boxes)
        result.append({
            'var': var, 'id': bid, 'elements': len(els), 'boxes': boxes,
            'ref_vol': len(ref), 'shape_vol': len(shape),
            'coverage': (len(ref & shape) / len(ref)) if ref else 1.0,
            'fill': len(shape) / 4096.0,
            'is_full': (len(shape) == 4096),
        })
    return result


def report(result):
    print('%-16s %4s %5s %7s %8s %6s %6s  %s' % (
        'block', 'els', 'boxes', 'refVol', 'shapeVol', 'cov', 'fill', 'full'))
    print('-' * 100)
    for r in result:
        print('%-16s %4d %5d %7d %8d %6.3f %6.3f  %s' % (
            r['id'], r['elements'], len(r['boxes']), r['ref_vol'], r['shape_vol'],
            r['coverage'], r['fill'], 'YES' if r['is_full'] else 'no'))
    print()
    for r in result:
        print('// %s : %s' % (r['id'], r['shape_vol']))


def emit_java(result):
    for r in result:
        print('    /** %s（参照体积 %d px³，填充率 %.3f）。 */' % (
            r['id'], r['ref_vol'], r['fill']))
        print('    public static final double[][] %s = {' % r['var'])
        for b in r['boxes']:
            print('            %s,' % fmt(b))
        print('    };')
        print()


def main():
    result = compute()
    if '--java' in sys.argv:
        emit_java(result)
    else:
        report(result)


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_endgame_gui_art.py —— 把 6 台终局奇观定制 GUI 预览（预览/终局奇观GUI-20261228/_work/<mid>/panel.json）
导出成 Java 静态美术数据：

    src/main/java/com/rog/unit_operations/client/gui/EndgameGuiArt.java

口径（WP-D）：
  · 画布 392×256 裁剪成 in-game 的 208×240（机器面板 208×134 + 10px 缝 + 原版物品栏 176×96），
    裁掉 JEI 左右占位；坐标统一平移到面板局部 (0,0) = 画布 (38,8)。
  · 静态 ops：保留搪瓷底板 / 标题铭牌 / 动力徽标 / 标签 / 签名仪表窗 / 物品栏；动态区（槽位井、
    罐、读数条、状态行、停机 chips、底部按钮行）用 mask 表从静态 ops 里剔除，运行时按真实 BE
    数据重绘（mask 也导出给 Screen 用来先铺面板底色）。
  · 动画帧：anim.frames_ops（纯 r op，画布坐标）平移 -（38,8）导出；运行时 8fps 循环，停机冻结第 0 帧。
  · 幂等：同样的 panel.json ⇒ 同样的 EndgameGuiArt.java（无时间戳）。

跑法：python 工具/gen_endgame_gui_art.py
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TOOLS = HERE
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
sys.dont_write_bytecode = True

import gen_machine_gui_preview as G  # noqa: E402

ART_DIR = os.path.join(ROOT, "预览", "终局奇观GUI-20261228", "_work")
OUT_PATH = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations",
                        "client", "gui", "EndgameGuiArt.java")

# 画布裁剪区（canvas 坐标）：ui (38,8) 208×134 + 缝 10 + 物品栏 (54,152) 176×96 = 208×240
CROP = (38, 8, 208, 240)
CROP_X, CROP_Y, CROP_W, CROP_H = CROP

MACHINES = [
    "aggregation_field",
    "molecular_reassembler",
    "void_distillation_tower",
    "bedrock_foundry",
    "spatial_compressor",
    "bedrock_forge",
]


def _cell(x, y):
    return (x, y, 18, 18)


# 动态区 mask（面板局部坐标 0..208 × 0..134；与 client/EndgameMachineScreen + 布局常量同一套坐标）
MASKS = {
    # W1 聚合场：4 入 + 4 出 2×2 槽井 / 双罐（进液 + 进气）/ 3 条读数条 / 状态行 / chips / 按钮行
    "aggregation_field": [
        (6, 22, 80, 9),        # 输入 / 输出分组标签（运行时重写为「可交互槽」）
        _cell(7, 30), _cell(25, 30), _cell(7, 48), _cell(25, 48),
        _cell(47, 30), _cell(65, 30), _cell(47, 48), _cell(65, 48),
        (86, 22, 40, 43),      # 双罐（含标签 / mB）
        (7, 73, 114, 21),      # FE / 应力 / 进度
        (7, 94, 66, 10),       # 状态行（左段；右侧端口牌保留静态）
        (7, 105, 194, 10),     # chips 行
        (7, 116, 194, 13),     # 按钮行
    ],
    # W2 分子重组仪：4 入（2×2）+ 4 出（2×2 扩展）/ 双气体罐 / 3 条读数条 / 状态 / chips / 按钮行
    "molecular_reassembler": [
        _cell(7, 30), _cell(25, 30), _cell(7, 48), _cell(25, 48),
        _cell(53, 30), _cell(71, 30), _cell(53, 48), _cell(71, 48),
        (7, 22, 58, 9), (53, 22, 66, 9),   # 「输入 2 / 输出 1」分组标签 → 运行时重写 4 / 4
        (85, 22, 38, 44),      # H₂ / Ar 双罐（含标签 / mB）
        (7, 66, 114, 21),      # 3 条读数条
        (5, 95, 198, 9),       # 状态行
        (5, 105, 198, 9),      # chips
        (7, 116, 194, 13),     # 档位 + 启动 / 复位
    ],
    # W3 虚空蒸馏塔：4 入 + 4 出 / 进液罐 / 3 条读数条 / 状态 / chips / 档位按钮
    "void_distillation_tower": [
        (6, 22, 81, 9),        # 输入 / 输出分组标签（运行时重写为「可交互槽」）
        _cell(7, 30), _cell(25, 30), _cell(7, 48), _cell(25, 48),
        _cell(49, 30), _cell(67, 30), _cell(49, 48), _cell(67, 48),
        (87, 22, 18, 43),      # 仿生龙息进液罐（含标签 / mB）
        (7, 68, 95, 23),       # 3 条读数条
        (7, 94, 194, 10),      # 状态行
        (7, 104, 194, 8),      # chips 行
        (7, 112, 194, 13),     # 三档按钮
    ],
    # W4 基岩合金熔铸炉：3 入 + 2 出槽井 / 3 只流体罐 / 4 条读数条 / 状态 / chips / 档位按钮
    "bedrock_foundry": [
        (6, 22, 98, 9),        # 输入 / 输出分组标签（运行时重写为「可交互槽」）
        _cell(7, 30), _cell(25, 30), _cell(43, 30),
        _cell(67, 30), _cell(85, 30),
        (6, 48, 52, 44),       # 星馏分 / 息馏分 / 液合金三罐（含标签 / mB）
        (59, 50, 64, 31),      # FE / 应力 / 进度 / 高温
        (7, 95, 194, 8),       # 状态行
        (7, 106, 194, 7),      # chips 行
        (7, 116, 95, 13),      # 档位按钮（右侧端口牌保留静态）
    ],
    # W5 空间压缩工厂：3×3 输入槽（前 4 格为真实槽，其余空井）/ 1 输出槽 / 龙息罐 / 3 条读数条 / 状态 / chips
    "spatial_compressor": [
        (6, 117, 180, 15),     # 底部图标按钮行（旧静态汉字标签全部剔除）
        _cell(7, 30), _cell(25, 30), _cell(43, 30),
        _cell(7, 48), _cell(25, 48), _cell(43, 48),
        _cell(7, 66), _cell(25, 66), _cell(43, 66),
        _cell(67, 30),
        (66, 48, 62, 16),      # 输出格下方示例产物说明（运行时按选中模式重写）
        (7, 22, 70, 9), (67, 22, 24, 9),   # 槽组标签
        (7, 84, 64, 10),       # 「只读 · 9 锭已满」示例字
        (92, 22, 30, 44),      # 龙息罐（含标签 / 读数）
        (67, 68, 52, 23),      # 3 条读数条
        (7, 93, 194, 9),       # 状态行
        (7, 108, 194, 9),      # chips 行
    ],
    # W6 基岩合金锻造台：输入 2×2 + 输出 1 槽 / 输出满指示 / 3 条读数条 / 状态 / chips / 按钮行
    "bedrock_forge": [
        (64, 22, 54, 9),       # 输入 / 输出分组标签（运行时重写）
        (6, 28, 106, 63),      # 3×3 配方格（旧汉字格 + 选中环 + 「已选」行；运行时图标重绘）
        _cell(65, 30), _cell(83, 30), _cell(65, 48), _cell(83, 48),
        _cell(103, 30),
        (103, 48, 23, 14),     # 「装备×1 / 已满」指示
        (65, 68, 56, 23),      # 3 条读数条
        (7, 94, 95, 10),       # 状态行（右侧端口牌保留静态）
        (7, 105, 156, 9),      # chips 行
        (7, 116, 194, 13),     # 按钮行
    ],
}


def argb(hexv):
    return "ff" + hexv.lstrip("#").lower()


def hex_to_int(hexv):
    return int(hexv.lstrip("#"), 16) | 0xFF000000


def rect_inside(r, m):
    x, y, w, h = r
    mx, my, mw, mh = m
    return x >= mx and y >= my and x + w <= mx + mw and y + h <= my + mh


def bbox_inside(b, m):
    x0, y0, x1, y1 = b
    mx, my, mw, mh = m
    return x0 >= mx and y0 >= my and x1 <= mx + mw and y1 <= my + mh


def clip_rect(x, y, w, h, cx, cy, cw, ch):
    x0 = max(x, cx)
    y0 = max(y, cy)
    x1 = min(x + w, cx + cw)
    y1 = min(y + h, cy + ch)
    if x1 <= x0 or y1 <= y0:
        return None
    return (x0, y0, x1 - x0, y1 - y0)


def java_escape(s):
    return s.replace("\\", "\\\\").replace("\"", "\\\"") \
        .replace("\r", "").replace("\n", "\\n")


def chunk_lines(lines, limit=28000):
    chunks, cur, size = [], [], 0
    for ln in lines:
        add = len(ln.encode("utf-8")) + 1
        if cur and size + add > limit:
            chunks.append("\n".join(cur))
            cur, size = [], 0
        cur.append(ln)
        size += add
    if cur:
        chunks.append("\n".join(cur))
    return chunks or [""]


def build_machine(mid):
    with open(os.path.join(ART_DIR, mid, "panel.json"), encoding="utf-8") as f:
        panel = json.load(f)
    masks = MASKS[mid]
    ops = panel["canvas"]["ops"]
    out_lines = []
    texts = []
    dropped = 0
    kept_t = 0
    for o in ops:
        t = o[0]
        if t == "r":
            x, y, w, h, col = o[1], o[2], o[3], o[4], o[5]
            cl = clip_rect(x, y, w, h, CROP_X, CROP_Y, CROP_W, CROP_H)
            if cl is None:
                continue
            lx, ly, lw, lh = cl[0] - CROP_X, cl[1] - CROP_Y, cl[2], cl[3]
            if any(rect_inside((lx, ly, lw, lh), m) for m in masks):
                dropped += 1
                continue
            out_lines.append("r,%d,%d,%d,%d,%s" % (lx, ly, lw, lh, argb(col)))
        elif t == "t":
            x, y, s, col, size, flags, align = o[1], o[2], o[3], o[4], o[5], o[6], o[7]
            mono = bool(flags & 2)
            tw = G.tw(s, size, mono)
            if not (CROP_X <= x < CROP_X + CROP_W and CROP_Y <= y < CROP_Y + CROP_H):
                continue
            x0 = x - (tw / 2.0 if align == 1 else (tw if align == 2 else 0.0))
            lx0, ly0 = x0 - CROP_X, y - CROP_Y
            lx1, ly1 = lx0 + tw, ly0 + size
            if any(bbox_inside((lx0, ly0, lx1, ly1), m) for m in masks):
                dropped += 1
                continue
            jflags = (flags & 3) | ((align & 3) << 2)
            texts.append(s)
            out_lines.append("t,%d,%d,%s,%d,%d,%d" % (
                int(round((x - CROP_X) * 10)), int(y - CROP_Y), argb(col),
                int(round(size * 10)), jflags, len(texts) - 1))
            kept_t += 1
        else:
            raise ValueError("unexpected op %r" % (o,))
    # 动画帧（画布坐标 → 面板局部）
    anim = panel["anim"]
    frames = anim["frames_ops"]
    frame_strs = []
    for fr in frames:
        parts = []
        for o in fr:
            if o[0] != "r":
                raise ValueError("frames_ops 只允许 r op: %r" % (o,))
            parts.append("%d,%d,%d,%d,%s" % (o[1] - CROP_X, o[2] - CROP_Y, o[3], o[4], argb(o[5])))
        frame_strs.append(";".join(parts))
    fps = int(anim.get("fps", 8))
    fin = G.FIN[panel["fin"]]
    light = panel["fin"] in G.LIGHT_FIN
    cols = [hex_to_int(fin[k]) for k in ("k", "e", "d", "m", "l", "h")]
    mask_flat = ",".join("%d,%d,%d,%d" % m for m in masks)
    return {
        "id": mid,
        "ops_chunks": chunk_lines(out_lines),
        "texts": texts,
        "frame_chunks": chunk_lines(frame_strs),
        "fps": fps,
        "frames": len(frames),
        "masks": mask_flat,
        "cols": cols,
        "light": light,
        "stat": (len(out_lines), kept_t, dropped, len(frames)),
    }


HEADER = r'''/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client.gui;

import java.util.HashMap;
import java.util.Map;

/**
 * <b>6 台终局奇观定制 GUI 的静态美术 + 动画帧数据（生成文件，勿手改）</b>。
 *
 * <p>来源：{@code 工具/gen_endgame_gui_art.py}（读 预览/终局奇观GUI-20261228/_work/&lt;mid&gt;/panel.json）。
 * 重跑生成器即可幂等重建本文件。
 *
 * <h2>坐标</h2>
 * 画布 392×256 裁剪为 in-game 208×240（机器面板 208×134 + 10px 缝 + 原版物品栏 176×96），
 * 全部平移到面板局部 (0,0)（= 画布 (38,8)）；面板逻辑尺寸 208×134，物品栏框左上 (16,144)。
 *
 * <h2>op 编码</h2>
 * <ul>
 *   <li>r,x,y,w,h,aarrggbb —— 纯色矩形；</li>
 *   <li>t,x10,y,aarrggbb,size10,flags,textIdx —— 文本；flags bit0 粗体 / bit1 等宽 /
 *       bit2-3 对齐（0 左 / 1 中 / 2 右）；texts[textIdx] 为字面量。</li>
 * </ul>
 * <p>动态区（槽位井 / 罐 / 读数条 / 状态行 / chips / 按钮行）已用 {@link Art#masks} 从静态 ops 剔除，
 * 由 {@code EndgameMachineScreen} 按真实 BE 数据重绘；动画帧为纯 r op（每帧先整区覆盖再重绘）。
 */
public final class EndgameGuiArt {

    private EndgameGuiArt() {
    }

    /** 一台奇观的静态美术 + 动画帧。 */
    public static final class Art {
        /** 静态 ops：RECT = [0,x,y,w,h,argb]；TEXT = [1,x10,y,argb,size10,flags,textIdx]。 */
        public final int[] ops;
        public final String[] texts;
        /** 动画帧：每帧为扁平矩形数组 [x,y,w,h,argb, ...]，fps 播放、循环。 */
        public final int[][] frames;
        public final int fps;
        /** 动态区 mask：每 4 int 一个矩形（x,y,w,h，面板局部坐标）。 */
        public final int[] masks;
        /** 搪瓷饰面六档色：k / e / d / m / l / h（ARGB）。 */
        public final int finK, finE, finD, finM, finL, finH;
        /** 浅色饰面（olive / cream / steel / brick）：文字用 INK；graphite 用 CREAM_HI。 */
        public final boolean lightFin;

        Art(String[] opsChunks, String[] texts, String[] frameChunks, int fps, int[] masks,
            int finK, int finE, int finD, int finM, int finL, int finH, boolean lightFin) {
            this.texts = texts;
            this.fps = fps;
            this.masks = masks;
            this.finK = finK;
            this.finE = finE;
            this.finD = finD;
            this.finM = finM;
            this.finL = finL;
            this.finH = finH;
            this.lightFin = lightFin;
            this.ops = decodeOps(opsChunks);
            this.frames = decodeFrames(frameChunks);
        }

        private static int[] decodeOps(String[] chunks) {
            int[] tmp = new int[1 << 14];
            int n = 0;
            for (String chunk : chunks) {
                for (String ln : chunk.split("\n")) {
                    if (ln.isEmpty()) {
                        continue;
                    }
                    String[] p = ln.split(",");
                    if ("r".equals(p[0])) {
                        if (n + 6 > tmp.length) {
                            tmp = java.util.Arrays.copyOf(tmp, tmp.length * 2);
                        }
                        tmp[n++] = 0;
                        tmp[n++] = Integer.parseInt(p[1]);
                        tmp[n++] = Integer.parseInt(p[2]);
                        tmp[n++] = Integer.parseInt(p[3]);
                        tmp[n++] = Integer.parseInt(p[4]);
                        tmp[n++] = (int) Long.parseLong(p[5], 16);
                    } else {
                        if (n + 7 > tmp.length) {
                            tmp = java.util.Arrays.copyOf(tmp, tmp.length * 2);
                        }
                        tmp[n++] = 1;
                        tmp[n++] = Integer.parseInt(p[1]);
                        tmp[n++] = Integer.parseInt(p[2]);
                        tmp[n++] = (int) Long.parseLong(p[3], 16);
                        tmp[n++] = Integer.parseInt(p[4]);
                        tmp[n++] = Integer.parseInt(p[5]);
                        tmp[n++] = Integer.parseInt(p[6]);
                    }
                }
            }
            return java.util.Arrays.copyOf(tmp, n);
        }

        private static int[][] decodeFrames(String[] chunks) {
            java.util.List<int[]> out = new java.util.ArrayList<>();
            for (String chunk : chunks) {
                for (String fr : chunk.split("\n")) {
                    if (fr.isEmpty()) {
                        continue;
                    }
                    String[] parts = fr.split(";");
                    int[] f = new int[parts.length * 5];
                    int n = 0;
                    for (String p : parts) {
                        if (p.isEmpty()) {
                            continue;
                        }
                        String[] q = p.split(",");
                        f[n++] = Integer.parseInt(q[0]);
                        f[n++] = Integer.parseInt(q[1]);
                        f[n++] = Integer.parseInt(q[2]);
                        f[n++] = Integer.parseInt(q[3]);
                        f[n++] = (int) Long.parseLong(q[4], 16);
                    }
                    out.add(java.util.Arrays.copyOf(f, n));
                }
            }
            return out.toArray(new int[0][]);
        }
    }

    private static final Map<String, Art> ARTS = new HashMap<>();

    private static void put(String id, String[] opsChunks, String[] texts, String[] frameChunks,
                            int fps, int[] masks, int[] cols, boolean lightFin) {
        ARTS.put(id, new Art(opsChunks, texts, frameChunks, fps, masks,
                cols[0], cols[1], cols[2], cols[3], cols[4], cols[5], lightFin));
    }

    /** @return 该机器 id 的静态美术；未知 ⇒ null */
    public static Art of(String machineId) {
        return machineId == null ? null : ARTS.get(machineId);
    }

    /** @return 是否 6 台终局奇观之一 */
    public static boolean has(String machineId) {
        return machineId != null && ARTS.containsKey(machineId);
    }
'''


def str_array(items):
    if not items:
        return "new String[] {}"
    return "new String[] {\n" + ",\n".join("                \"%s\"" % java_escape(s) for s in items) + "}"


def generate():
    blocks = []
    total_ops = 0
    for mid in MACHINES:
        info = build_machine(mid)
        total_ops += info["stat"][0]
        ops_chunks = str_array(info["ops_chunks"])
        texts = str_array(info["texts"])
        frame_chunks = str_array(info["frame_chunks"])
        cols = ", ".join("0x%08X" % c for c in info["cols"])
        blocks.append(
            "    static {\n"
            "        put(\"%s\",\n"
            "            %s,\n"
            "            %s,\n"
            "            %s,\n"
            "            %d, new int[] {%s}, new int[] {%s}, %s);\n"
            "    }\n"
            % (mid, ops_chunks, texts, frame_chunks, info["fps"], info["masks"], cols,
               "true" if info["light"] else "false"))
        print("  %-24s ops=%d texts=%d dropped=%d frames=%d" % (
            mid, info["stat"][0], info["stat"][1], info["stat"][2], info["stat"][3]))
    out = HEADER + "\n".join(blocks) + "}\n"
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write(out)
    print("gen_endgame_gui_art: 6 台奇观静态美术已生成")
    print("  -> %s" % os.path.relpath(OUT_PATH, ROOT))
    print("  size: %.1f KB · static rect/text ops: %d" % (
        os.path.getsize(OUT_PATH) / 1024.0, total_ops))


if __name__ == "__main__":
    generate()

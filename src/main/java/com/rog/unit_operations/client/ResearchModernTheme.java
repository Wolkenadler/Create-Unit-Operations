/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

/**
 * <b>现代研究界面三机主题 / 阶段元数据（纯类，零 MC import）</b>。
 *
 * <p>设计真值：{@code 预览/研究界面-20261230/style.css}（三套 CSS 变量）与
 * {@code app.js}（STAGE_META / TIERS）。三台机器共用同一套竖向树布局与绘制逻辑，
 * 只在这里派生配色与规格：
 * <ul>
 *   <li>{@link #TIER_DESK} 木质研究桌（暖胡桃木 + 黄铜，侧栏 320）；</li>
 *   <li>{@link #TIER_T1} 1980 年代小型机终端（冷青 / 银灰，侧栏 344）；</li>
 *   <li>{@link #TIER_T2} 晶体管计算机终端（深海军蓝 + 琥珀金，侧栏 366）。</li>
 * </ul>
 */
public final class ResearchModernTheme {

    private ResearchModernTheme() {
    }

    /** 木质研究桌 T0。 */
    public static final int TIER_DESK = 0;
    /** 1980 年代小型机 T1。 */
    public static final int TIER_T1 = 1;
    /** 晶体管终端 T2。 */
    public static final int TIER_T2 = 2;

    /** 阶段顺序。 */
    public static final String[] STAGES = {"P0", "P1", "P2", "P3", "P4"};
    /** 阶段中文名（下标 = P 后数字）。 */
    public static final String[] STAGE_ZH = {"起步", "基础工业", "精密制造", "芯片制程", "终局奇观"};
    /** 阶段英文短码。 */
    public static final String[] STAGE_EN = {"START", "INDUSTRY", "PRECISION", "LITHOGRAPHY", "ENDPOINT"};
    /** 阶段点缀色（ARGB）。 */
    public static final int[] STAGE_COLOR = {
            0xFFCFD8E3, 0xFF5FD6E8, 0xFF6AA8FF, 0xFFC792EA, 0xFFFFB454};

    /** 阶段下标（"P0".."P4" → 0..4；未知 → 0）。 */
    public static int stageIndex(String stage) {
        for (int i = 0; i < STAGES.length; i++) {
            if (STAGES[i].equals(stage)) {
                return i;
            }
        }
        return 0;
    }

    /**
     * 一整套主题色（ARGB）+ 设计规格（1280×720 设计画布上的像素）。
     * 字段命名对齐 style.css 的 CSS 变量。
     */
    public static final class Theme {
        /** 等级：0 木桌 / 1 小型机 / 2 晶体管。 */
        public final int tier;
        public final String key;
        public final int bg0, bg1;
        public final int panel, panelHi;
        public final int stroke, strokeHi;
        public final int text, text2, dim;
        public final int accent, accentLight, accent2;
        public final int good, warn, bad, glow;
        public final int cardBg1, cardBg2, cardDone1, cardDone2;
        /** 侧栏设计宽（T0 320 / T1 344 / T2 366）。 */
        public final float sideW;
        /** 是否木纹背景（木质研究桌）。 */
        public final boolean wood;

        private Theme(int tier, String key, boolean wood, float sideW, int[] c) {
            this.tier = tier;
            this.key = key;
            this.wood = wood;
            this.sideW = sideW;
            bg0 = c[0]; bg1 = c[1];
            panel = c[2]; panelHi = c[3];
            stroke = c[4]; strokeHi = c[5];
            text = c[6]; text2 = c[7]; dim = c[8];
            accent = c[9]; accentLight = c[10]; accent2 = c[11];
            good = c[12]; warn = c[13]; bad = c[14]; glow = c[15];
            cardBg1 = c[16]; cardBg2 = c[17]; cardDone1 = c[18]; cardDone2 = c[19];
        }
    }

    /** 深海军蓝 + 琥珀金（晶体管终端 T2）。 */
    public static final Theme T2 = new Theme(TIER_T2, "t2", false, 366f, new int[] {
            0xFF050B15, 0xFF0A1830,
            0xD1091628, 0xE611253F,
            0x2E74B4FF, 0x94FFB454,
            0xFFE9F2FF, 0xFFB9CCE4, 0xFF7890AD,
            0xFFFFB454, 0xFFFFE0A8, 0xFF5FD8FF,
            0xFF56E0C4, 0xFFFFC857, 0xFFFF6B6B, 0x61FFB454,
            0xF0142742, 0xF50A1629, 0xEB0E3440, 0xF5081C27});

    /** 冷青 / 银灰（1980 年代小型机 T1）。 */
    public static final Theme T1 = new Theme(TIER_T1, "t1", false, 344f, new int[] {
            0xFF06100F, 0xFF0A1C1E,
            0xD109191B, 0xE60F2628,
            0x2B6EDCD4, 0x945FE0D0,
            0xFFE6F7F5, 0xFFB2D2D0, 0xFF739A99,
            0xFF5FE0D0, 0xFFBDF6EE, 0xFFA9E8FF,
            0xFF5FE0C8, 0xFFFFCF6B, 0xFFFF7A70, 0x575FE0D0,
            0xF00F282A, 0xF5081719, 0xEB0B322E, 0xF5061B1A});

    /** 暖胡桃木 + 黄铜（木质研究桌 T0）。 */
    public static final Theme DESK = new Theme(TIER_DESK, "desk", true, 320f, new int[] {
            0xFF140E08, 0xFF21170D,
            0xD621170E, 0xE6312315,
            0x33E0B25A, 0x9EE0B25A,
            0xFFF5ECDB, 0xFFD4C1A3, 0xFFA58D6E,
            0xFFE0B25A, 0xFFF7E3B8, 0xFFF0C878,
            0xFFA8D48A, 0xFFF0C060, 0xFFE97862, 0x57E0B25A,
            0xF0382818, 0xF523190E, 0xEB34321E, 0xF5201E10});

    /** 按等级取主题。 */
    public static Theme forTier(int tier) {
        return switch (tier) {
            case TIER_DESK -> DESK;
            case TIER_T1 -> T1;
            default -> T2;
        };
    }

    /** 等级英文标签（T0 / T1 / T2）。 */
    public static String tierLabel(int tier) {
        return switch (tier) {
            case TIER_DESK -> "T0";
            case TIER_T1 -> "T1";
            default -> "T2";
        };
    }

    /** 等级可见最高阶段。 */
    public static String maxStage(int tier) {
        return switch (tier) {
            case TIER_DESK -> "P1";
            case TIER_T1 -> "P3";
            default -> "P4";
        };
    }

    /** 节点是否在当前机器等级可见（T0：P0 全部 + P1 rank≤2；T1：P0–P3；T2：全部）。 */
    public static boolean visible(int tier, String stage, int rank) {
        return switch (tier) {
            case TIER_DESK -> "P0".equals(stage) || ("P1".equals(stage) && rank <= 2);
            case TIER_T1 -> !"P4".equals(stage);
            default -> true;
        };
    }

    /** ARGB 的透明度倍率（0..1 乘原 alpha）。 */
    public static int alpha(int color, double factor) {
        int a = (color >>> 24) & 0xFF;
        a = (int) Math.round(a * Math.max(0.0, Math.min(1.0, factor)));
        return (a << 24) | (color & 0x00FFFFFF);
    }

    /** RGB 颜色按 alpha（0..1）包成 ARGB。 */
    public static int argb(int rgb, double alpha) {
        int a = (int) Math.round(255.0 * Math.max(0.0, Math.min(1.0, alpha)));
        return (a << 24) | (rgb & 0x00FFFFFF);
    }

    /** 调整 ARGB 的透明度倍率（0..1 乘原 alpha）。 */
    public static int withAlpha(int color, double factor) {
        return alpha(color, factor);
    }

    /** 两色 ARGB 线性插值。 */
    public static int lerp(int a, int b, float t) {
        t = Math.max(0.0F, Math.min(1.0F, t));
        int aa = (a >>> 24) & 0xFF, ar = (a >> 16) & 0xFF, ag = (a >> 8) & 0xFF, ab = a & 0xFF;
        int ba = (b >>> 24) & 0xFF, br = (b >> 16) & 0xFF, bg = (b >> 8) & 0xFF, bb = b & 0xFF;
        int oa = Math.round(aa + (ba - aa) * t);
        int or = Math.round(ar + (br - ar) * t);
        int og = Math.round(ag + (bg - ag) * t);
        int ob = Math.round(ab + (bb - ab) * t);
        return (oa << 24) | (or << 16) | (og << 8) | ob;
    }
}

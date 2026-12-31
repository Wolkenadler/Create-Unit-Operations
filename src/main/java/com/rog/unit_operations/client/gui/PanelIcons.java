/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client.gui;

import com.rog.unit_operations.menu.EndgameMachineLayout.Icon;

import net.minecraft.client.gui.GuiGraphics;

/**
 * <b>面板按钮图标（11×11 像素，纯代码绘制，不依赖贴图 / 语言文件）</b>。
 *
 * <p>每个 {@link Icon} 是一张 11×11 的 {@code '#'}/{@code '.'} 点阵；按 1:1 像素用
 * {@link GuiGraphics#fill} 画出（不缩放，保持像素锐利），颜色由按钮状态传入
 * （浅色键帽上用墨色，黄铜激活键帽上用墨色，禁用态用弱化色）。
 * 图标语义与 {@code EndgameMachineScreen} 的绘制 / 命中矩形共用
 * {@code EndgameMachineLayout.Button} 里的同一份坐标。
 */
public final class PanelIcons {

    private PanelIcons() {
    }

    /** 图标点阵边长（像素）。 */
    public static final int SIZE = 11;

    private static final String[] PLAY = {
        "...........",
        "...........",
        "...#.......",
        "...##......",
        "...###.....",
        "...####....",
        "...#####...",
        "...####....",
        "...###.....",
        "...##......",
        "...#......."
    };
    private static final String[] PAUSE = {
        "...........",
        "..##...##..",
        "..##...##..",
        "..##...##..",
        "..##...##..",
        "..##...##..",
        "..##...##..",
        "..##...##..",
        "..##...##..",
        "..##...##..",
        "..........."
    };
    private static final String[] RESET = {
        "...........",
        "....####...",
        "...#....#..",
        "..#......#.",
        ".#.......#.",
        "###......#.",
        ".#.......#.",
        "..#......#.",
        "...#....#..",
        "....####...",
        "..........."
    };
    private static final String[] AUTO = {
        ".....#.....",
        ".#...#...#.",
        "..##.#.##..",
        "...#####...",
        ".##.....##.",
        "#..#...#..#",
        ".##.....##.",
        "...#####...",
        "..##.#.##..",
        ".#...#...#.",
        ".....#....."
    };
    private static final String[] PREV = {
        "...........",
        "...........",
        ".....#.....",
        "....##.....",
        "...###.....",
        "..####.....",
        "...###.....",
        "....##.....",
        ".....#.....",
        "...........",
        "..........."
    };
    private static final String[] NEXT = {
        "...........",
        "...........",
        ".....#.....",
        ".....##....",
        ".....###...",
        ".....####..",
        ".....###...",
        ".....##....",
        ".....#.....",
        "...........",
        "..........."
    };
    private static final String[] EXTRACT = {
        "...........",
        ".....#.....",
        ".....#.....",
        ".....#.....",
        "..#######..",
        "...#####...",
        "....###....",
        ".....#.....",
        "...........",
        ".#########.",
        ".#.......#."
    };
    private static final String[] RECIPE = {
        "...........",
        ".#########.",
        ".#.......#.",
        ".#.##.##.#.",
        ".#.......#.",
        ".#.#####.#.",
        ".#.......#.",
        ".#.##.##.#.",
        ".#.......#.",
        ".#########.",
        "..........."
    };
    private static final String[] STAR = {
        "...........",
        ".....#.....",
        "....###....",
        "....###....",
        "###########",
        ".#########.",
        "..#######..",
        ".####.####.",
        ".##.....##.",
        "...........",
        "..........."
    };
    private static final String[] GOLD = {
        "...........",
        "...........",
        "..#######..",
        ".#########.",
        ".#########.",
        "...........",
        "..#######..",
        ".#########.",
        ".#########.",
        "...........",
        "..........."
    };
    private static final String[] IRIDIUM = {
        "...........",
        ".....#.....",
        "....###....",
        "...#####...",
        "..##.#.##..",
        ".##..#..##.",
        ".#...#...#.",
        "..#.....#..",
        "...#####...",
        "...........",
        "..........."
    };
    private static final String[] FLAME_HIGH = {
        "...........",
        ".....#.....",
        "....##.....",
        "....###....",
        "...####.#..",
        "..#####.##.",
        "..########.",
        ".#########.",
        ".#########.",
        "..#######..",
        "...#####..."
    };
    private static final String[] FLAME_LOW = {
        "...........",
        "...........",
        ".....#.....",
        "....##.....",
        "...###.....",
        "...####....",
        "..######...",
        "..######...",
        "..######...",
        "...####....",
        "..........."
    };
    private static final String[] EMERGENCY = {
        "...........",
        "......####.",
        ".....####..",
        "....####...",
        "...####....",
        "..########.",
        ".....###...",
        "....###....",
        "...###.....",
        "..###......",
        "..........."
    };
    private static final String[] INGOT = {
        "...........",
        "...........",
        "....####...",
        "..#######..",
        ".#########.",
        "###########",
        "###########",
        ".#########.",
        "..#######..",
        "...........",
        "..........."
    };
    private static final String[] MOLTEN = {
        "...........",
        ".....#.....",
        "....##.....",
        "....###....",
        "...####....",
        "...#####...",
        "..######...",
        "..#######..",
        "..#######..",
        "...#####...",
        "....###...."
    };
    private static final String[] BLOCK_BEDROCK = {
        "...........",
        ".#########.",
        ".##..##..#.",
        ".#..##..#..",
        ".##..##..#.",
        ".#..##..#..",
        ".##..##..#.",
        ".#..#..##..",
        ".#########.",
        "...........",
        "..........."
    };
    private static final String[] BLOCK_GOLD = {
        "...........",
        "..#######..",
        ".#.......#.",
        ".#..###..#.",
        ".#..#.#..#.",
        ".#..###..#.",
        ".#.......#.",
        ".#########.",
        ".#.......#.",
        ".#########.",
        "..........."
    };
    private static final String[] BLOCK_IRON = {
        "...........",
        ".#########.",
        ".#.#...#.#.",
        ".#.......#.",
        ".#.......#.",
        ".#.......#.",
        ".#.......#.",
        ".#.#...#.#.",
        ".#########.",
        "...........",
        "..........."
    };
    private static final String[] COMPRESS = {
        "...........",
        ".....#.....",
        "....###....",
        "...#####...",
        "..#######..",
        ".....#.....",
        "...........",
        ".#########.",
        ".#.......#.",
        ".#.......#.",
        ".#########."
    };
    private static final String[] DECOMPRESS = {
        ".....#.....",
        "....###....",
        "...#####...",
        ".....#.....",
        ".....#.....",
        ".....#.....",
        "...........",
        ".#########.",
        ".#.......#.",
        ".#.......#.",
        ".#########."
    };
    /** @return 图标的 11×11 点阵（未知名返回 null）；供离线自测检查尺寸。 */
    public static String[] pattern(Icon icon) {
        if (icon == null) {
            return null;
        }
        return switch (icon) {
            case PLAY -> PLAY;
            case PAUSE -> PAUSE;
            case RESET -> RESET;
            case AUTO -> AUTO;
            case PREV -> PREV;
            case NEXT -> NEXT;
            case EXTRACT -> EXTRACT;
            case RECIPE -> RECIPE;
            case STAR -> STAR;
            case GOLD -> GOLD;
            case IRIDIUM -> IRIDIUM;
            case FLAME_HIGH -> FLAME_HIGH;
            case FLAME_LOW -> FLAME_LOW;
            case EMERGENCY -> EMERGENCY;
            case INGOT -> INGOT;
            case MOLTEN -> MOLTEN;
            case BLOCK_BEDROCK -> BLOCK_BEDROCK;
            case BLOCK_GOLD -> BLOCK_GOLD;
            case BLOCK_IRON -> BLOCK_IRON;
            case COMPRESS -> COMPRESS;
            case DECOMPRESS -> DECOMPRESS;
        };
    }

    /**
     * 画一个 11×11 图标（左上角 {@code x,y}，1:1 像素）。
     *
     * @param g     GUI 上下文（当前 pose 已处于面板逻辑坐标）
     * @param icon  图标
     * @param x     图标左上角 x
     * @param y     图标左上角 y
     * @param argb  颜色（0xAARRGGBB）
     */
    public static void draw(GuiGraphics g, Icon icon, int x, int y, int argb) {
        String[] p = pattern(icon);
        if (p == null) {
            return;
        }
        for (int r = 0; r < p.length; r++) {
            String row = p[r];
            for (int c = 0; c < row.length(); c++) {
                if (row.charAt(c) == '#') {
                    g.fill(x + c, y + r, x + c + 1, y + r + 1, argb);
                }
            }
        }
    }
}

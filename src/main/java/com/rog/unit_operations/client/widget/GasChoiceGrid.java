/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client.widget;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.function.IntFunction;

/**
 * <b>「选气网格」面板的纯几何 + 纯分页 + 纯搜索匹配</b> —— 一个
 * <b>零 MC import</b> 的类（工程铁律：能被离线自测的代码必须与 MC 解耦）。
 *
 * <h2>它是什么</h2>
 * 智能气体管的「气体过滤」网格屏（{@code client/GasSmartPipeFilterGridScreen}）用的
 * 全部几何数字、分页公式与搜索匹配规则都在这里；屏幕只负责「按这里的数字画 / 按这里的
 * 命中结果交互」。配色仍来自共用调色板 {@link FluidChoiceTrack#PALETTE_GAS}（唯一真值源）。
 *
 * <h2>可扩展分页（CAPACITY 是每页格数，不是档位总数）</h2>
 * 4 列 × 5 行 = {@link #CAPACITY}（20）格/页。档位总数 {@code total} 由调用方给
 * （气体过滤 = {@code GasSmartPipeFilter.count()}，现在是 19；将来加物种自动超过 20）：
 * <ul>
 *   <li>{@link #pageCount(int)} / {@link #clampPage(int, int)} / {@link #pagerVisible(int)}
 *       驱动分页；</li>
 *   <li>多页时面板加高 {@link #PAGER_ROW_H}（14px）出现翻页行：
 *       {@link #pagerPrevRect(int)} / {@link #pagerNextRect(int)} + 「p/P」文字（不用页点）；</li>
 *   <li>{@link #pageOnPage(int, int)} / {@link #globalIndex(int, int)} 把「过滤后的第几个」
 *       映射回档位全局下标（提交 = {@code visible.get(globalIndex(page, pos))}）。</li>
 * </ul>
 *
 * <h2>坐标系</h2>
 * 全部是<b>面板局部</b>坐标（原点 = 面板左上角，单位 = GUI 像素），与
 * {@code 预览/智能气体管道选气GUI-20261229/gen_preview.py} 顶部常数逐项一致。
 */
public final class GasChoiceGrid {

    private GasChoiceGrid() {
    }

    // ══════════════════════════════════════════════════════════════════
    //  面板整体
    // ══════════════════════════════════════════════════════════════════

    /** 面板宽。 */
    public static final int PANEL_W = 176;

    /** 单页面板高（气体过滤的基数；多页时 +{@link #PAGER_ROW_H}）。 */
    public static final int PANEL_H = 194;

    /** 外描边厚度。 */
    public static final int EDGE = 2;

    /** 标题带宽 / 标题文字位置。 */
    public static final int TITLE_H = 18;
    public static final int TITLE_X = 12;
    public static final int TITLE_Y = 5;

    // ══════════════════════════════════════════════════════════════════
    //  搜索框
    // ══════════════════════════════════════════════════════════════════

    public static final int SEARCH_X = 14;
    public static final int SEARCH_Y = 22;
    public static final int SEARCH_W = 148;
    public static final int SEARCH_H = 14;
    public static final int SEARCH_TEXT_INSET = 3;
    public static final int SEARCH_MAX_LEN = 16;

    // ══════════════════════════════════════════════════════════════════
    //  网格（凹槽 + 格）
    // ══════════════════════════════════════════════════════════════════

    public static final int GRID_GROOVE_X = 14;
    public static final int GRID_GROOVE_Y = 37;
    public static final int GRID_GROOVE_W = 148;
    public static final int GRID_GROOVE_H = 104;

    public static final int GRID_X = 17;
    public static final int GRID_Y = 40;
    public static final int COLS = 4;
    public static final int ROWS = 5;

    /** <b>每页格数</b>（不是档位总数！档位总数由 {@code total} 给）。 */
    public static final int CAPACITY = COLS * ROWS;

    public static final int TILE_W = 34;
    public static final int TILE_H = 18;
    public static final int TILE_GAP = 2;
    public static final int TILE_TEXT_INSET = 2;

    // ══════════════════════════════════════════════════════════════════
    //  读数框 / 提示 / 关闭
    // ══════════════════════════════════════════════════════════════════

    public static final int CURRENT_X = 14;
    public static final int CURRENT_Y = 142;
    public static final int CURRENT_W = 148;
    public static final int CURRENT_H = 18;
    public static final int SWATCH_W = 18;

    public static final int HINT_X = 14;
    public static final int HINT_W = 92;
    public static final int HINT_H = 16;

    public static final int CLOSE_X = 110;
    public static final int CLOSE_W = 52;
    public static final int CLOSE_H = 16;

    /** 底部一行（提示 / 关闭）距面板底边的高度：{@code y = baseH - 30}。 */
    public static final int BOTTOM_INSET = 30;

    // ══════════════════════════════════════════════════════════════════
    //  翻页行（只有 pageCount(total) > 1 才画；面板加高 PAGER_ROW_H）
    // ══════════════════════════════════════════════════════════════════

    public static final int PAGER_ROW_H = 14;
    public static final int PAGER_H = 12;
    public static final int PAGER_PREV_X = 14;
    public static final int PAGER_NEXT_X = 150;
    public static final int PAGER_ARROW_W = 12;

    // ══════════════════════════════════════════════════════════════════
    //  分离目标模式（mode = SEP）预留：读数框下多一个「源 → 产物」说明框
    // ══════════════════════════════════════════════════════════════════

    public static final int INFO_X = 14;
    public static final int INFO_Y = 162;
    public static final int INFO_W = 148;
    public static final int INFO_H = 34;
    public static final int PANEL_H_SEP = 230;
    public static final int PANEL_H_SEP_PAGED = PANEL_H_SEP + PAGER_ROW_H;

    // ══════════════════════════════════════════════════════════════════
    //  几何（v1）
    // ══════════════════════════════════════════════════════════════════

    /**
     * 第 {@code pos} 个格位（本页内 0..{@link #CAPACITY}-1）的矩形 {@code {x, y, w, h}}。
     *
     * @throws IllegalArgumentException 越界（不许静默给空框）
     */
    public static int[] tileRect(int pos) {
        if (pos < 0 || pos >= CAPACITY) {
            throw new IllegalArgumentException("格位越界: " + pos);
        }
        int col = pos % COLS;
        int row = pos / COLS;
        return new int[] {
                GRID_X + col * (TILE_W + TILE_GAP),
                GRID_Y + row * (TILE_H + TILE_GAP),
                TILE_W, TILE_H};
    }

    /**
     * 面板局部坐标 {@code (mx, my)} 落在哪个格位（0..{@link #CAPACITY}-1）。
     *
     * @return 不在任何格内（含格间缝）⇒ {@code -1}
     */
    public static int tileAt(double mx, double my) {
        for (int pos = 0; pos < CAPACITY; pos++) {
            if (contains(tileRect(pos), mx, my)) {
                return pos;
            }
        }
        return -1;
    }

    /** 搜索框矩形。 */
    public static int[] searchRect() {
        return new int[] {SEARCH_X, SEARCH_Y, SEARCH_W, SEARCH_H};
    }

    /** 网格凹槽矩形。 */
    public static int[] gridGrooveRect() {
        return new int[] {GRID_GROOVE_X, GRID_GROOVE_Y, GRID_GROOVE_W, GRID_GROOVE_H};
    }

    /** 「当前选中」读数框矩形。 */
    public static int[] currentRect() {
        return new int[] {CURRENT_X, CURRENT_Y, CURRENT_W, CURRENT_H};
    }

    /** 读数框左侧色片矩形。 */
    public static int[] swatchRect() {
        return new int[] {CURRENT_X + 1, CURRENT_Y + 1, SWATCH_W, CURRENT_H - 2};
    }

    /** 底部提示文字矩形（{@code y = baseH - 30}）。 */
    public static int[] hintRect(int baseH) {
        return new int[] {HINT_X, baseH - BOTTOM_INSET, HINT_W, HINT_H};
    }

    /** 「关闭」按钮矩形（{@code y = baseH - 30}）。 */
    public static int[] closeRect(int baseH) {
        return new int[] {CLOSE_X, baseH - BOTTOM_INSET, CLOSE_W, CLOSE_H};
    }

    // ══════════════════════════════════════════════════════════════════
    //  分页（v2）
    // ══════════════════════════════════════════════════════════════════

    /** 一共几页：{@code max(1, ceil(total / CAPACITY))}；{@code total <= 0} ⇒ 1。 */
    public static int pageCount(int total) {
        if (total <= 0) {
            return 1;
        }
        return (total + CAPACITY - 1) / CAPACITY;
    }

    /** 把页号夹进 {@code 0 .. pageCount(total)-1}。 */
    public static int clampPage(int page, int total) {
        if (page < 0) {
            return 0;
        }
        int last = pageCount(total) - 1;
        return Math.min(page, last);
    }

    /** 要不要画翻页行（页数 > 1）。 */
    public static boolean pagerVisible(int total) {
        return pageCount(total) > 1;
    }

    /** 面板总高：多页时 {@code baseH + PAGER_ROW_H}（过滤 194→208；分离 230→244）。 */
    public static int panelH(int baseH, int total) {
        return baseH + (pagerVisible(total) ? PAGER_ROW_H : 0);
    }

    /** 翻页行的 y（贴面板底：{@code baseH - PAGER_H}；194→182 / 230→218）。 */
    public static int pagerY(int baseH) {
        return baseH - PAGER_H;
    }

    /** 翻页「上一页」箭头矩形。 */
    public static int[] pagerPrevRect(int baseH) {
        return new int[] {PAGER_PREV_X, pagerY(baseH), PAGER_ARROW_W, PAGER_H};
    }

    /** 翻页「下一页」箭头矩形。 */
    public static int[] pagerNextRect(int baseH) {
        return new int[] {PAGER_NEXT_X, pagerY(baseH), PAGER_ARROW_W, PAGER_H};
    }

    /**
     * 面板局部坐标命中哪个翻页箭头。
     *
     * @return 0 = 上一页；1 = 下一页；-1 = 都没点到
     */
    public static int pagerArrowAt(double mx, double my, int baseH) {
        if (contains(pagerPrevRect(baseH), mx, my)) {
            return 0;
        }
        if (contains(pagerNextRect(baseH), mx, my)) {
            return 1;
        }
        return -1;
    }

    /** 全局档位下标落在第几页（{@code index < 0} ⇒ 0）。 */
    public static int pageOf(int index) {
        return index < 0 ? 0 : index / CAPACITY;
    }

    /** 第 {@code page} 页上有几个格（过滤后共 {@code filteredSize} 项）。 */
    public static int pageOnPage(int filteredSize, int page) {
        return Math.min(CAPACITY, Math.max(0, filteredSize - page * CAPACITY));
    }

    /** 页 + 本页格号 → 过滤后清单里的全局下标。 */
    public static int globalIndex(int page, int pos) {
        return page * CAPACITY + pos;
    }

    // ══════════════════════════════════════════════════════════════════
    //  搜索（v1；匹配发生在分页之前）
    // ══════════════════════════════════════════════════════════════════

    /**
     * <b>搜索匹配</b>：查询串 trim + 小写 + 按空白分词，<b>每个词</b>都要出现在
     * 命中字段拼成的串里（各字段用 {@code " | "} 连接，忽略大小写）；空查询恒 true。
     *
     * @param query  玩家输入（可 null / 空 / 全空白）
     * @param fields 该档的命中字段（全名 / 短名 / id 路径 / …；null 元素忽略）
     */
    public static boolean matches(String query, List<String> fields) {
        List<String> tokens = tokens(query);
        if (tokens.isEmpty()) {
            return true;
        }
        StringBuilder hay = new StringBuilder();
        if (fields != null) {
            boolean first = true;
            for (String f : fields) {
                if (f == null) {
                    continue;
                }
                if (!first) {
                    hay.append(" | ");
                }
                hay.append(f);
                first = false;
            }
        }
        String h = hay.toString().toLowerCase(Locale.ROOT);
        for (String t : tokens) {
            if (!h.contains(t)) {
                return false;
            }
        }
        return true;
    }

    /**
     * 在 {@code 0 .. count-1} 里筛出匹配的档位下标（保持原顺序）。
     *
     * @param query     查询串（空 ⇒ 全部下标）
     * @param count     档位总数
     * @param haystacks 下标 → 命中字段表
     */
    public static List<Integer> filter(String query, int count,
                                       IntFunction<List<String>> haystacks) {
        List<Integer> out = new ArrayList<>();
        if (count <= 0 || haystacks == null) {
            return out;
        }
        List<String> tokens = tokens(query);
        for (int i = 0; i < count; i++) {
            if (tokens.isEmpty() || matches(tokens, haystacks.apply(i))) {
                out.add(i);
            }
        }
        return out;
    }

    private static List<String> tokens(String query) {
        List<String> out = new ArrayList<>();
        if (query == null) {
            return out;
        }
        String q = query.trim().toLowerCase(Locale.ROOT);
        if (q.isEmpty()) {
            return out;
        }
        for (String tok : q.split("\\s+")) {
            if (!tok.isEmpty()) {
                out.add(tok);
            }
        }
        return out;
    }

    private static boolean matches(List<String> tokens, List<String> fields) {
        StringBuilder hay = new StringBuilder();
        if (fields != null) {
            boolean first = true;
            for (String f : fields) {
                if (f == null) {
                    continue;
                }
                if (!first) {
                    hay.append(" | ");
                }
                hay.append(f);
                first = false;
            }
        }
        String h = hay.toString().toLowerCase(Locale.ROOT);
        for (String t : tokens) {
            if (!h.contains(t)) {
                return false;
            }
        }
        return true;
    }

    // ══════════════════════════════════════════════════════════════════
    //  几何小工具
    // ══════════════════════════════════════════════════════════════════

    /** 一个矩形是否包含点（半开区间）。 */
    public static boolean contains(int[] r, double x, double y) {
        return x >= r[0] && x < r[0] + r[2] && y >= r[1] && y < r[1] + r[3];
    }

    /** 两个 {@code {x,y,w,h}} 矩形是否相交（半开区间；只贴边不算）。 */
    public static boolean intersects(int[] a, int[] b) {
        return a[0] < b[0] + b[2] && b[0] < a[0] + a[2]
                && a[1] < b[1] + b[3] && b[1] < a[1] + a[3];
    }
}

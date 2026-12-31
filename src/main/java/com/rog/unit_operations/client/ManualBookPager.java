/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import java.util.ArrayList;
import java.util.List;

/**
 * <b>「工法手册」原版书样式的纯分页器</b>（2026-12-31，task-145）—— 零 MC import：
 * 只吃字符串 + 一个「量宽函数」{@link WidthOf}（由 {@code ManualScreen} 传入
 * {@code font::width}），离线可单测。
 *
 * <h2>🔴 页面口径（逐字照 1.21.1 原版 {@code BookViewScreen}）</h2>
 * <ul>
 *   <li>每页文字区宽 114px、高 128px、行高 9px ⇒ {@link #LINES_PER_PAGE} = 14 行；</li>
 *   <li>{@link #PAGES_PER_SPREAD} = 2（对开双页）：左右各一页，先左后右；</li>
 *   <li>段间空 {@link #PARAGRAPH_GAP} 行；</li>
 *   <li>图片模块（{@code #img:} 前缀，与 {@link ManualLayout#IMAGE_KEY_PREFIX} 同值）独占一页，
 *       不参与文字流（由 Screen 等比缩放居中绘制）。</li>
 * </ul>
 *
 * <h2>🔴 折行规则（{@link #wrap}）</h2>
 * <ol>
 *   <li><b>按像素宽度</b>：逐码点累加，用 {@link WidthOf#width(String)} 取真实宽度，
 *       一行绝不超 {@code maxWidth}（唯一例外：单个字符本身宽于 maxWidth 时独占一行）；</li>
 *   <li><b>行首禁则</b>（{@link #prohibitedAtLineStart}）：逗号 / 句号 / 顿号 / 分号 / 冒号 / 问号 / 叹号 /
 *       右括号类 / 右引号 / 省略号 / 破折号 / 波浪号 / 间隔号 / 百分号 / 千分号 / 度与摄氏度等
 *       不落行首 —— 若下一位是这类标点，把前一个字符连同标点一起带到下一行；</li>
 *   <li><b>行尾禁则</b>（{@link #prohibitedAtLineEnd}）：左括号类 / 左引号类不留行尾 —— 直接退到下一行；</li>
 *   <li><b>ASCII 单词不拆</b>：断点两侧都是 ASCII 词字符时，退到本行最近的空格处（没有空格才硬断）；</li>
 *   <li>行尾空格不显示（<b>只是显示裁剪</b>，不改调用方文本；原文由 lang 键持有）；</li>
 *   <li>禁则回退到空行时保底取 1 个码点，保证一定前进（不会死循环）。</li>
 * </ol>
 *
 * <h2>🔴 分页规则（{@link #paginate}）</h2>
 * <ul>
 *   <li>一个模块（一段语言键文本）先 {@link #wrap} 成显示行；</li>
 *   <li><b>段间 1 空行</b>：新段落起在该页已有内容之后时先补 1 空行（页首段不加）；</li>
 *   <li><b>不孤行（段首）</b>：剩余行数 ≤2 的段必须整段放进当前页（放不下就整段下移）；剩余 ≥3 行的段，
 *       当前页（扣掉空行后）至少放得下 3 行才在本页起段，否则整段下移；</li>
 *   <li><b>不孤行（段尾）</b>：本页切走若干行后，下一次只剩 1 行时少切 1 行 —— 跨页段落两侧各 ≥2 行；</li>
 *   <li>图片模块：先结束当前文字页，然后自己独占一页；</li>
 *   <li>{@link #toSpreads} 两页一组配成跨页；页数为奇数时末跨页右页留白
 *       （{@link Page#blank()}）；完全没有内容时给一个全空跨页。</li>
 * </ul>
 */
public final class ManualBookPager {

    private ManualBookPager() {
    }

    /** 每页文字区宽（原版 114px）。 */
    public static final int TEXT_WIDTH = 114;
    /** 行高（原版 9px）。 */
    public static final int LINE_HEIGHT = 9;
    /** 每页行数（原版 128 / 9 = 14）。 */
    public static final int LINES_PER_PAGE = 14;
    /** 一个跨页的页数（对开双页）。 */
    public static final int PAGES_PER_SPREAD = 2;
    /** 段间空行数。 */
    public static final int PARAGRAPH_GAP = 1;
    /** 段落跨页时两侧至少保留的行数（不孤行）。 */
    public static final int MIN_SPLIT_LINES = 2;
    /** 图片模块前缀（与 {@link ManualLayout#IMAGE_KEY_PREFIX} 同值；纯类自持一份，避免依赖链）。 */
    public static final String IMAGE_PREFIX = "#img:";

    /** 量宽函数：由 Screen 传 {@code s -> font.width(s)}（离线测试可传任意宽度表）。 */
    @FunctionalInterface
    public interface WidthOf {
        /**
         * @param text 一段文本
         * @return 像素宽度
         */
        int width(String text);
    }

    /**
     * 一页：要么是文字行（最多 {@link #LINES_PER_PAGE} 行，空串表示段间空行），
     * 要么是一张图片（{@link #imageKey()} 非 null），要么是留白页（两者皆空）。
     */
    public record Page(List<String> lines, String imageKey) {

        public Page {
            lines = lines == null ? List.of() : List.copyOf(lines);
        }

        /** 文字页（防御性拷贝）。 */
        public static Page text(List<String> lines) {
            return new Page(lines, null);
        }

        /** 图片页（独占一页）。 */
        public static Page image(String imageKey) {
            return new Page(List.of(), imageKey);
        }

        /** 留白页（奇数页时补在跨页右页）。 */
        public static Page blank() {
            return new Page(List.of(), null);
        }

        /** @return 是不是图片页 */
        public boolean isImage() {
            return this.imageKey != null;
        }

        /** @return 是不是留白页（无文字、无图片） */
        public boolean isBlank() {
            return this.imageKey == null && this.lines.isEmpty();
        }
    }

    /** 一个对开跨页：左页 + 右页（阅读顺序：先左后右）。 */
    public record Spread(Page left, Page right) {
    }

    // ── 禁则字符表 ────────────────────────────────────────────────────────

    /** 不能出现在行首的标点（避头点）。 */
    public static boolean prohibitedAtLineStart(int cp) {
        return switch (cp) {
            case '，', '。', '、', '；', '：', '？', '！', '）', '】', '》', '」', '』', '〉', '〕', '］', '｝',
                 '”', '’', '…', '—', '～', '·',
                 ',', '.', ';', ':', '?', '!', ')', ']', '}', '%', '‰', '°', '℃' -> true;
            default -> false;
        };
    }

    /** 不能出现在行尾的标点（避尾点）。 */
    public static boolean prohibitedAtLineEnd(int cp) {
        return switch (cp) {
            case '（', '【', '《', '「', '『', '〈', '〔', '［', '｛', '“', '‘', '(', '[', '{' -> true;
            default -> false;
        };
    }

    /** ASCII 词字符（字母 / 数字 / 下划线 / 撇号）：跨行时尽量不从中间拆开。 */
    private static boolean isAsciiWordChar(int cp) {
        return (cp >= '0' && cp <= '9') || (cp >= 'A' && cp <= 'Z') || (cp >= 'a' && cp <= 'z')
                || cp == '_' || cp == '\'';
    }

    // ── 折行 ──────────────────────────────────────────────────────────────

    /**
     * <b>按像素宽度折行 + CJK 禁则</b>（见类 javadoc 的规则 1..6）。
     *
     * @param text     原文（可含换行；硬换行按原样保留成新行；空段产出空串行）
     * @param maxWidth 行宽上限（本手册 = {@link #TEXT_WIDTH} = 114）
     * @param width    量宽函数（不得为 null）
     * @return 显示行（空串 = 空行；不含末尾空格）
     */
    public static List<String> wrap(String text, int maxWidth, WidthOf width) {
        List<String> out = new ArrayList<>();
        if (text == null || text.isEmpty()) {
            return out;
        }
        int limit = Math.max(1, maxWidth);
        for (String para : text.split("\n", -1)) {
            if (para.isEmpty()) {
                out.add("");
                continue;
            }
            wrapParagraph(para, limit, width, out);
        }
        return out;
    }

    private static void wrapParagraph(String para, int maxWidth, WidthOf width, List<String> out) {
        int n = para.length();
        int start = 0;
        while (start < n) {
            // 1) 量出从 start 起能放下的最长前缀（至少 1 个码点）。
            int i = start;
            int lastFit = start;
            while (i < n) {
                int cp = para.codePointAt(i);
                int next = i + Character.charCount(cp);
                int w = width.width(para.substring(start, next));
                if (w > maxWidth && i > start) {
                    break;
                }
                i = next;
                lastFit = i;
                if (w > maxWidth) {
                    break;      // 单字符就超宽：独占一行，仍需前进
                }
            }
            int breakAt = lastFit;
            if (breakAt < n) {
                // 2) 行尾禁则：开括号/开引号不能留在行尾。
                while (breakAt > start) {
                    int prev = para.codePointBefore(breakAt);
                    if (!prohibitedAtLineEnd(prev)) {
                        break;
                    }
                    breakAt -= Character.charCount(prev);
                }
                // 3) 行首禁则：下一行行首若是避头标点，把上一字符连同它一起带到下一行。
                while (breakAt > start && breakAt < n) {
                    int next = para.codePointAt(breakAt);
                    if (!prohibitedAtLineStart(next)) {
                        break;
                    }
                    int prev = para.codePointBefore(breakAt);
                    breakAt -= Character.charCount(prev);
                }
                // 4) 回退后复查一次行尾禁则。
                while (breakAt > start) {
                    int prev = para.codePointBefore(breakAt);
                    if (!prohibitedAtLineEnd(prev)) {
                        break;
                    }
                    breakAt -= Character.charCount(prev);
                }
                // 5) ASCII 单词不拆：两侧都是词字符时退到本行最近的空格 / 连字符之后。
                if (breakAt > start && breakAt < n
                        && isAsciiWordChar(para.codePointAt(breakAt))
                        && isAsciiWordChar(para.codePointBefore(breakAt))) {
                    int j = breakAt;
                    while (j > start) {
                        int pc = para.codePointBefore(j);
                        if (pc == ' ' || pc == '\t' || pc == '-') {
                            break;
                        }
                        j -= Character.charCount(pc);
                    }
                    if (j > start) {
                        breakAt = j;
                    }
                }
                // 6) 保底：禁则回退到空行时至少取 1 个码点，保证前进。
                if (breakAt <= start) {
                    breakAt = start + Character.charCount(para.codePointAt(start));
                }
            }
            String line = para.substring(start, breakAt);
            int e = line.length();
            while (e > 0 && line.charAt(e - 1) == ' ') {
                e--;
            }
            out.add(line.substring(0, e));
            start = breakAt;
            while (start < n && para.charAt(start) == ' ') {
                start++;
            }
        }
    }

    /**
     * <b>把一页文字截到像素宽度内</b>（用于 running head / 目录行等单行显示；超宽加 {@code …}）。
     *
     * @param text     原文
     * @param maxWidth 宽度上限
     * @param width    量宽函数
     * @return 原文（够窄）或截断 + 省略号
     */
    public static String truncate(String text, int maxWidth, WidthOf width) {
        if (text == null || text.isEmpty()) {
            return "";
        }
        if (width.width(text) <= maxWidth) {
            return text;
        }
        String ellipsis = "…";
        int budget = maxWidth - width.width(ellipsis);
        if (budget <= 0) {
            return ellipsis;
        }
        int end = 0;
        while (end < text.length()) {
            int cp = text.codePointAt(end);
            int next = end + Character.charCount(cp);
            if (width.width(text.substring(0, next)) > budget) {
                break;
            }
            end = next;
        }
        return text.substring(0, end) + ellipsis;
    }

    // ── 分页 ──────────────────────────────────────────────────────────────

    /**
     * <b>把模块序列排成页</b>（每页 ≤ {@link #LINES_PER_PAGE} 行；规则见类 javadoc）。
     *
     * @param modules 每项 = 已解析的纯文本模块，或 {@code #img:} 开头的图片模块键（null 跳过）
     * @param width   量宽函数
     * @return 页列表（至少 1 页；最后一页可能未满）
     */
    public static List<Page> paginate(String[] modules, WidthOf width) {
        List<Page> pages = new ArrayList<>();
        if (modules == null) {
            pages.add(Page.text(List.of()));
            return pages;
        }
        List<String> cur = new ArrayList<>();
        for (String module : modules) {
            if (module == null) {
                continue;
            }
            if (module.startsWith(IMAGE_PREFIX)) {
                if (!cur.isEmpty()) {
                    pages.add(Page.text(cur));
                    cur = new ArrayList<>();
                }
                pages.add(Page.image(module));
                continue;
            }
            List<String> lines = wrap(module, TEXT_WIDTH, width);
            if (lines.isEmpty()) {
                continue;
            }
            int idx = 0;
            while (idx < lines.size()) {
                if (cur.size() >= LINES_PER_PAGE) {
                    pages.add(Page.text(cur));
                    cur = new ArrayList<>();
                }
                boolean fresh = cur.isEmpty();
                int remaining = lines.size() - idx;
                if (!fresh) {
                    int spaceAfterGap = LINES_PER_PAGE - cur.size() - PARAGRAPH_GAP;
                    int need;
                    if (remaining <= MIN_SPLIT_LINES) {
                        need = remaining;           // 尾段 ≤2 行：不拆，整段下移
                    } else {
                        need = Math.min(remaining, MIN_SPLIT_LINES + 1); // 起段至少 3 行（或整段）
                    }
                    if (spaceAfterGap < need) {
                        pages.add(Page.text(cur));
                        cur = new ArrayList<>();
                        continue;
                    }
                }
                int capacity = LINES_PER_PAGE - cur.size() - (fresh ? 0 : PARAGRAPH_GAP);
                int take = Math.min(remaining, capacity);
                if (remaining - take == 1) {
                    take -= 1;                      // 不把单行剩到下一页（段尾不孤行）
                }
                if (take <= 0) {
                    pages.add(Page.text(cur));
                    cur = new ArrayList<>();
                    continue;
                }
                if (!fresh) {
                    cur.add("");
                }
                for (int k = 0; k < take; k++) {
                    cur.add(lines.get(idx + k));
                }
                idx += take;
                if (idx < lines.size()) {
                    pages.add(Page.text(cur));
                    cur = new ArrayList<>();
                }
            }
        }
        if (!cur.isEmpty()) {
            pages.add(Page.text(cur));
        }
        if (pages.isEmpty()) {
            pages.add(Page.text(List.of()));
        }
        return pages;
    }

    /**
     * <b>两页一组配成跨页</b>；奇数页时末跨页右页留白。
     *
     * @param pages 页列表（null / 空 ⇒ 一个全空跨页）
     * @return 跨页列表（至少 1 个）
     */
    public static List<Spread> toSpreads(List<Page> pages) {
        List<Spread> out = new ArrayList<>();
        if (pages != null) {
            for (int i = 0; i < pages.size(); i += PAGES_PER_SPREAD) {
                Page left = pages.get(i);
                Page right = (i + 1 < pages.size()) ? pages.get(i + 1) : Page.blank();
                out.add(new Spread(left, right));
            }
        }
        if (out.isEmpty()) {
            out.add(new Spread(Page.blank(), Page.blank()));
        }
        return out;
    }
}

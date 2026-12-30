/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client.jei;

/**
 * <b>本模组全部 JEI 配方分类共用的排版几何 —— 「同族」的唯一落点</b>。
 *
 * <h2>🔴 为什么单独一个类，而不是每张分类页各写一份</h2>
 * 用户 2026-10-04 的裁定：光刻曝光这一页要「<b>与电解池分类逐像素同族</b>」。
 * 三张分类页（电解精炼 / 电解产气 / 光刻曝光）因此<b>共用同一组数字</b>：
 * 面板尺寸、四列 x、行距、箭头位、两行读数的位置与颜色。
 * ⇒ 结构上不可能出现「改了一页、另一页没跟上」的漂移
 * （工程元教训「判据必须能注入即红」的几何版：把常量收到一处，
 * 判据只需断言「各分类页不得自带一份局部字面量」）。
 *
 * <h2>🔴 朴素三段式的版式（左右两列各 3 格，箭头与读数在中）</h2>
 * <pre>
 *   x=6        34      56          109    127        ← WIDTH = 136
 *   ┌──────┐                                   ┌────┐
 *   │ 进料 │  ──►  耗能 N FE                    │出料│
 *   ├──────┤        耗时 N 刻                    ├────┤
 *   │ 进料 │                                     │出料│
 *   ├──────┤                                     ├────┤
 *   │ 进料 │                                     │出料│
 *   └──────┘                                     └────┘
 *   ↑ 进料框 [5,23)                              ↑ 出料框 [109,127)
 *     （全部 18×18 普通槽底 —— 见下「一律用普通槽底」）
 * </pre>
 *
 * <h2>🔴 槽位方框口径（JEI 19.57，从 jar 字节码核过）</h2>
 * <ul>
 *   <li>普通槽 {@code setStandardSlotBackground()}：18×18，可见方框 = {@code [x-1, x+17)}；</li>
 *   <li>产出槽 {@code setOutputSlotBackground()}：26×26，可见方框 = {@code [x-5, x+21)}；
 *       ⇒ 若用产出槽底，算宽度时要用 <b>21</b> 而不是 17（JEI 自己的
 *       {@code AbstractCookingCategory} 就是 {@code getWidth() - 21}）。</li>
 * </ul>
 *
 * <h2>🔴 本工程的三页<b>一律用普通槽底</b>（2026-10-04 用户裁定）</h2>
 * 「改普通槽底，不再重叠」——<b>产出的槽位也用 {@code setStandardSlotBackground()}</b>。
 * 理由：26×26 的产出框按 {@link #ROW_STEP} = 22 排会<b>互相重叠 4px</b>
 * （电解精炼页三个产出框：{@code rowY(0)=6→[1,27)}、{@code rowY(1)=28→[23,49)}、
 * {@code rowY(2)=50→[45,71)}），电解产气页两个产出框同理；
 * 改用 18×18 后相邻框<b>互不相交</b>。
 * <p>代价<b>如实记</b>：产物槽<b>没有 JEI 那个「产出」视觉标记</b>了。
 * <p>沿革：本工程原用 {@code setOutputSlotBackground()}（26×26、偏移 -5），
 * 上面那三个区间逐字是当时的实际占用。判定这条的判据是
 * {@code 工具/jei-preview/check_jei_categories.py} 的 <b>G8</b> ——
 * 它按<b>实际占用矩形</b>（含槽底的 padding）逐对判相交，不是只比坐标中心。
 * <p>因此本组常量下的可见方框一律是 {@code [x-1, x+17)}：产出列右沿 = {@code OUT_X + 17 = 127}，
 * 距面板右沿 {@code 136} 还有 9px，不压面板边框、也不与进料列相交（进料列右沿 23）。
 *
 * <h2>🔴 文字：本工程一律用 {@code GuiGraphics.drawString}，不用 JEI 的 addText 控件</h2>
 * JEI 的 {@code IRecipeExtrasBuilder.addText(文本, maxWidth, maxHeight)} 那两个参数
 * <b>不是坐标</b>（不接 {@code .setPosition(...)} 会落到面板左上角 (0,0)，
 * 本工程实机报过「黑字挡住东西」）。⇒ 本工程的三张分类页都在 {@code draw(...)} 里
 * 自己 {@code drawString}，位置就是下面的 {@link #TEXT_X} / {@link #TEXT_Y_ENERGY}
 * / {@link #TEXT_Y_DURATION} —— 这三个数<b>在每个分类页里都从本类读</b>。
 *
 * <h2>⚠️ 本类<b>不</b>引用任何 {@code mezz.jei.*}</h2>
 * 它是纯数字（一个 import 都没有）⇒ JEI 缺席时即便被加载也零风险
 * （见 {@code build.gradle} 的 jei 段与 {@code UnitOperationsJeiPlugin} 的类注释）。
 */
public final class JeiCategoryGeometry {

    private JeiCategoryGeometry() {
    }

    // ── 面板 ──────────────────────────────────────────────────────────────

    /**
     * 整个 JEI 面板宽（像素）。
     * <p>取 <b>136</b>：容下 {@code IN_X=6} 的 18×18 进料框、
     * {@code OUT_X=110} 的 26×26 产出框（右沿 131）、中间 22×16 的箭头与两行读数。
     * <p>🔴 {@code getWidth()/getHeight()} 签名上不带配方参数 ⇒
     * <b>一张分类页只能有一个尺寸</b>，三条配方共用一个宽高（本工程三页都用本值）。
     */
    public static final int WIDTH = 136;

    /** 整个 JEI 面板高（像素）。5 行内容（3 格高 + 两行读数）刚好排得下，见 {@link #TEXT_Y_DURATION}。 */
    public static final int HEIGHT = 74;

    /** 同一列里上下两格的行距（18×18 槽 + 4px 间隙）。 */
    public static final int ROW_STEP = 22;

    // ── 两列槽位 ──────────────────────────────────────────────────────────

    /** 进料列（左）的槽位左边界。 */
    public static final int IN_X = 6;

    /** 出料列（右）的槽位左边界。 */
    public static final int OUT_X = 110;

    /** 第一行的上边界（第 0 行的 y）。 */
    public static final int ROW_Y = 6;

    // ── 中间：箭头 + 两行读数 ─────────────────────────────────────────────

    /** 中间那支「进料 → 出料」箭头的左上角（JEI 的 {@code recipe_arrow.png} 是 22×16）。 */
    public static final int ARROW_X = 34;
    public static final int ARROW_Y = 24;

    /** 中间两行读数的左边界（与箭头左对齐）。 */
    public static final int TEXT_X = 34;

    /** 「耗能」那一行的 y（箭头下方第一行）。 */
    public static final int TEXT_Y_ENERGY = ARROW_Y + 22;

    /** 「耗时」那一行的 y（再下一行）。 */
    public static final int TEXT_Y_DURATION = ARROW_Y + 34;

    /**
     * 「需加热」那一行的 y（中间列顶部，箭头之上）。
     * <p>只有 {@code heat_requirement: heated} 的配方才画；铜电解（无热）不画，
     * 所以面板高度不必为它增加（{@link #HEIGHT} 仍是 74）。
     */
    public static final int TEXT_Y_HEAT = ROW_Y;

    /**
     * 「需加热」第二行的 y（{@code ≥KINDLED}）。
     * <p>面板只有 136px 宽，完整句子在中间列放不下 ⇒ 拆成两行短文本：
     * 第一行「需加热：烈焰人 / Heated: Burner」，第二行「≥KINDLED」。
     */
    public static final int TEXT_Y_HEAT2 = ROW_Y + 9;

    /** 读数的颜色（深灰，压在 JEI 的浅色底上可读；不用纯黑）。 */
    public static final int TEXT_COLOR = 0xFF404040;

    /**
     * 第 {@code index} 行槽位的 y 坐标（0 = 第一行）。
     *
     * @param index 行下标（0..2）
     * @return {@link #ROW_Y} + index × {@link #ROW_STEP}
     */
    public static int rowY(int index) {
        return ROW_Y + index * ROW_STEP;
    }
}

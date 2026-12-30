/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import java.util.Map;

/**
 * <b>「工法手册」界面的纯几何</b> —— 每一页的<b>可点热区</b>、
 * <b>不可点但会被看到的元素</b>（居中标题 / 占位文 / 左右下角的红标与黄铜角标），
 * 全部用底图纹理坐标（256×256 画布）写死在这里。
 *
 * <h2>🔴 为什么单独抽一个类</h2>
 * {@link ManualScreen} 里 import 了 {@code net.minecraft.client.*}，
 * 而离线自测跑在一个<b>不启动 FML、连 {@code ItemStack} 都加载不了</b>的 JVM 里，
 * {@code Screen} 更不可能加载。于是「两个可点矩形相交」这条判据若把矩形写在
 * Screen 里，就只能靠肉眼。
 * ⇒ 抽到这个<b>零 MC import</b>的类后，自测与 Screen <b>读同一组数字</b>
 * —— 判的不是副本，是运行时真正用的那一份（改动 Screen 若不同步改这里，
 * 编译期就散架；反过来这里被改坏，自测立刻红）。
 *
 * <h2>🔴 机器列表页的「返回主页」为什么另起一组</h2>
 * 它原来复用了{@link #BACK_X}/{@link #BACK_Y}（＝叶子页那一行），
 * 而 {@link #MROW_YS} 的第一行与它位置重叠 ⇒ 返回热区被第一行「光刻机」
 * <b>整块吞掉</b>。现在机器列表页改用{@link #LIST_BACK_X} 一组 —— 挪到页面底部留白。
 * <p>🔴 <b>沿革（旧句逐字留此，可核对）</b>：本条曾写作「而{@link #MROW_YS} 的第一行
 * 恰好也起于 {@code y=26} ⇒ 返回热区 (30,26,78,16) 被第一行 (30,26,126,23)
 * <b>完全包住</b>」—— 那串数字是<b>当时</b>的行框（第一行 y=26、行高 23）；
 * 现行几何第一行是 {@code y=34}、行高 {@code 30}（见 {@link #MROW_YS}/{@link #MROW_H}）。
 *
 * <h2>🔴 2026-10-03 新增：机器内容页（正文 + 滚动）</h2>
 * 六台机器页不再是「（内容待补）」，而是<b>带滚动的一屏正文</b>：
 * 视口 {@link #CONTENT_X}/{@link #CONTENT_Y}/{@link #CONTENT_W}/
 * {@link #CONTENT_H}，整行滚动，外加「上翻 / 下翻」两个热区与一个滚动指示。
 * <p>🔴 <b>滚动为什么也要进这个类</b>：一页有滚动 ⇒「玩家看得见的那几行」
 * 不再只有一组位置；判据若只量第一屏，滚动后的行就<b>跑到判据射程之外</b>
 * （射程外的假绿，见记忆 {@code mc-judge-fake-green-forms}）。
 * 这里把滚动的几何模型钉成「{@link #VISIBLE_LINES} 个<b>行槽</b>，
 * 槽位与滚动量无关」，于是<b>判完全部行槽 = 判完全部滚动状态</b>（穷举，非抽样）。
 *
 * <h2>🔴 2026-10-05 新增：「一页最多 4 个模块」推广到内容页</h2>
 * 用户口径：「<b>教程书一页最多有四个模块，然后可以上下滚动来看其他模块</b>」。
 * 机器列表页（4 行 + 滚动）**早就是这个形态**；本轮把它推广到<b>内容页</b>
 * —— 见 {@link #MAX_MODULES_PER_PAGE} / {@link #moduleStartSlots}。
 * 内容页与「机制」页（讲混合气）共用同一套几何。
 *
 * <h2>🔴 2026-10-06 新增：图片模块（一张图 = 一个模块）</h2>
 * 用户要求「光刻机教程那里，所有方块怎么搭建写的详细一点」+ 配图「要」。
 * 内容页原来只有「折行 + {@code drawString}」一条路，本波加一条<b>图片模块</b>
 * —— 键带 {@link #IMAGE_KEY_PREFIX} 前缀、占满一屏，走同一套滚动 / 分页。
 * 见 {@link #IMAGE_KEYS} / {@link #fitRect} / {@link #imageModuleRect}。
 *
 * <p><b>坐标系</b>：均为 256×256 底图里的纹理坐标。{@link ManualScreen} 用
 * {@code sx/sy} 把它换算成屏幕坐标（{@code sx(texX)=leftPos+(texX-BOOK_U)}）。
 */
public final class ManualLayout {

    private ManualLayout() {
    }

    // ══════════════════════════════════════════════════════════════════
    //  书的图形 / 标题带
    // ══════════════════════════════════════════════════════════════════

    /**
     * 书的图形在 256 画布里的框（居中要按这个框，不是按画布）。
     *
     * <p>🔴 <b>2026-10-03 放大：152×186 → 192×192</b>（用户：「手册做大一点，和书一样」）。
     * 192×192 是<b>原版书写界面的面板尺寸</b> —— `BookViewScreen.java:35-36`
     * （{@code IMAGE_WIDTH/IMAGE_HEIGHT = 192}）与 `:203` 的
     * {@code blit(BOOK_LOCATION, (width-192)/2, 2, 0, 0, 192, 192)} 都逐字核过
     * （从 `neoforge-21.1.250-sources.jar` 里读的源码，不是凭记忆）。
     * <p>🔴 放大**不是改一个数就完事**：底图要按新框重画、页内每一样
     * （标题带 / 行框 / 正文视口 / 滚动条 / 角标）都要重新排；这条注释里的数字
     * 与 {@code 工具/gen_manual.py} 的 {@code build_gui_page()} 是同一套。
     */
    public static final int BOOK_U = 20;
    public static final int BOOK_V = 0;
    public static final int BOOK_W = 192;
    public static final int BOOK_H = 192;

    /** 标题带（底图上那条炭色横条）—— 放大后 7/15 → 8/18。 */
    public static final int HEAD_TOP = 8;
    public static final int HEAD_H = 18;

    // ══════════════════════════════════════════════════════════════════
    //  主页 4 个入口格位
    // ══════════════════════════════════════════════════════════════════

    public static final int ROW_X = 34;
    public static final int ROW_W = 164;
    public static final int ROW_H = 30;
    public static final int[] ROW_YS = {34, 68, 102, 136};

    // ══════════════════════════════════════════════════════════════════
    //  机器列表的 4 个固定行槽（可滚动）
    // ══════════════════════════════════════════════════════════════════

    public static final int MROW_X = 34;
    public static final int MROW_W = 164;
    /**
     * 机器列表的行高 —— 2026-10-04 第三次改：**21 → 30，并改成可滚动、一屏 4 行**。
     * <p>用户原话：「机器教程那里做那种可以滚轮往下滑的、一页只有四个的，现在这个没有可拓展性」
     * ⇒ 不再为「放得下几台」而压缩行高：**可见 4 行**，台数再多也只管滚。
     * <p>🔴 行高与间距**逐字等于主页 4 入口**（{@link #ROW_YS}/{@link #ROW_H}）——
     * 两页观感一致，且"再也不会因为加了一台机器就得重排"。
     */
    public static final int MROW_H = 30;
    /** 机器列表的 4 个行槽 y（= 主页那 4 个入口的 y）。 */
    public static final int[] MROW_YS = {34, 68, 102, 136};

    /** 机器列表一屏看几行（= {@code MROW_YS.length}）。 */
    public static int machineListVisibleRows() {
        return MROW_YS.length;
    }

    /**
     * <b>机器列表最多能滚几行</b>（= 机器数 − 可见行数，不小于 0）。
     *
     * <p>🔴 <b>「可拓展性」的落点</b>：这个数**只由机器数决定**，与书页多高无关
     * —— 8 台、10 台都能滚到，不需要重新排版。
     *
     * @param machineCount 机器台数
     * @return 最大滚动量（行）
     */
    public static int machineListMaxScroll(int machineCount) {
        return Math.max(0, machineCount - machineListVisibleRows());
    }

    /**
     * <b>某个行槽此刻显示第几台机器</b>（滚动量 + 槽号）。
     *
     * @param scroll 滚动量（行，0 = 从第一台开始）
     * @param slot   行槽号（0..{@link #machineListVisibleRows()}）
     * @return 机器下标（可能 ≥ 机器数 ⇒ 调用方不画那一槽）
     */
    public static int machineListIndex(int scroll, int slot) {
        if (slot < 0 || slot >= machineListVisibleRows()) {
            throw new IllegalArgumentException("机器列表行槽越界: " + slot);
        }
        return Math.max(0, scroll) + slot;
    }

    /** 机器列表第 {@code slot} 个行槽的框（{@code slot ∈ 0..}{@link #machineListVisibleRows()}）。 */
    public static int[] machineListRowRect(int slot) {
        if (slot < 0 || slot >= machineListVisibleRows()) {
            throw new IllegalArgumentException("机器列表行槽越界: " + slot);
        }
        return new int[] {MROW_X, MROW_YS[slot], MROW_W, MROW_H};
    }

    // ══════════════════════════════════════════════════════════════════
    //  「返回」热区
    // ══════════════════════════════════════════════════════════════════

    /**
     * 叶子页（某台机器 / 矿物 / 机制 / 模组简介）的「返回上一层」热区：
     * 标题带正下方一整行。叶子页那一行没有别的东西（占位文在 {@link #PLACEHOLDER_Y}），
     * 所以这里安全。
     */
    public static final int BACK_X = 34;
    public static final int BACK_Y = 30;
    public static final int BACK_W = 96;
    public static final int BACK_H = 16;

    /**
     * 🔴 <b>机器列表页</b>的「返回主页」热区 —— 与滚动件同处<b>固定的页脚</b>
     * （{@code y=170}），不是标题带下那一行、也不跟着滚。
     *
     * <p>现行位置 {@code (38,170,72,14)}：在最后一行（{@link #MROW_YS} 末项 136、
     * 行高 {@link #MROW_H} 30 ⇒ 下缘 166）之下、仍在书页内；x 全部 ≤ 193，
     * 避开左下红标与右下黄铜角标（见 {@code 工具/gen_manual*.py} 与自测第 42/44 组）。
     * <p>🔴 它由自测第 30 组的 {@code LIST_BACK_Y >= 末行下缘} 断言与第 41 组的
     * 「列表行数 = 机器页数」钉住。
     * <p>🔴 <b>沿革（旧句逐字留此，可核对）</b>：本条曾写作「新位置：{@code y=167}
     * 在最后一行（现为 {@code 141..162}）之下……{@code x=32..142} 避开左下红标（x29..30）
     * 与右下黄铜角标（x153..162）……宽 110 也够放英文 {@code "Back to Contents"}（≈96px）」，
     * 以及「2026-10-03 机器由 5 台加到 6 台 ⇒ 行高 23→21、间距 29→23，末行下缘由 164
     * 收到 162」—— 那串尺寸是<b>被第三次改覆盖掉的中间版本</b>：2026-10-04 第三次改动把
     * 机器列表改成「一屏 4 行、行高 30、可滚动」（见 {@link #MROW_H}），返回键随页脚下移到
     * {@code y=170}、宽 72。旧文字里的 {@code y=167}/{@code 141..162}/行高 21 均已作废。
     */
    public static final int LIST_BACK_X = 38;
    public static final int LIST_BACK_Y = 170;
    public static final int LIST_BACK_W = 72;
    public static final int LIST_BACK_H = 14;

    // ── 机器列表页的滚动件（2026-10-04 新增）───────────────────────────────
    //
    //  🔴 「返回主页」与滚动件同处一条**固定的页脚**（y=170），**不跟着滚**。
    //     理由：跟着滚的话，"回主页"在第 1 台时才可见 —— 玩家滚到第 10 台想回去
    //     就得先滚回去；固定页脚则**任何滚动位置都点得到**（自测第 44 组穷举所有
    //     滚动量，断言页脚热区与任何行槽都不相交）。
    //  🔴 四个件的 x 全部 ≤ 193 —— 避开右下黄铜角标（196..205 × 182..184）。

    /** 机器列表页「上一屏」热区。 */
    public static final int MLIST_UP_X = 112;
    public static final int MLIST_UP_Y = 170;
    public static final int MLIST_UP_W = 22;
    public static final int MLIST_UP_H = 14;

    /** 机器列表页「下一屏」热区。 */
    public static final int MLIST_DOWN_X = 138;
    public static final int MLIST_DOWN_Y = 170;
    public static final int MLIST_DOWN_W = 22;
    public static final int MLIST_DOWN_H = 14;

    /** 机器列表页的滚动指示（不可点）—— 显示「第几台 / 共几台」。 */
    public static final int MLIST_INFO_X = 164;
    public static final int MLIST_INFO_Y = 170;
    public static final int MLIST_INFO_W = 30;
    public static final int MLIST_INFO_H = 14;

    // ══════════════════════════════════════════════════════════════════
    //  不可点、但会被看到的元素
    // ══════════════════════════════════════════════════════════════════

    /**
     * 「居中标题安全框」—— 标题画在书正中（纹理 x = {@code BOOK_U + BOOK_W/2} = 93），
     * 最长页名是「化学反应池」5 字（≈45px）⇒ 约 x71..116。
     * 这里取 x68..118、y7..22 把整条居中标语圈进去：任何可点热区都不许压进这里。
     */
    public static final int TITLE_SAFE_X = 88;
    public static final int TITLE_SAFE_Y = 8;
    public static final int TITLE_SAFE_W = 56;
    public static final int TITLE_SAFE_H = 18;

    /** 右下黄铜角标（底图烘焙，不可点）。 */
    public static final int BRASS_X = 196;
    public static final int BRASS_Y = 182;
    public static final int BRASS_W = 10;
    public static final int BRASS_H = 3;

    /** 左下 1px 红标（底图烘焙，不可点）。 */
    public static final int RED_X = 32;
    public static final int RED_Y = 182;
    public static final int RED_W = 2;
    public static final int RED_H = 2;

    /** 叶子页居中那行占位文「（内容待补）」所在的行框（居中的估计上界）。 */
    public static final int PLACEHOLDER_X = 60;
    public static final int PLACEHOLDER_Y = 104;
    public static final int PLACEHOLDER_W = 112;
    public static final int PLACEHOLDER_H = 9;

    // ══════════════════════════════════════════════════════════════════
    //  内容页（机器页）：正文视口 + 滚动（2026-10-03 新增）
    // ══════════════════════════════════════════════════════════════════
    //
    //  为什么滚动也要抽到这类里：机器页的正文一定超出一屏，于是「玩家看到的
    //  那几行」不再只有一种位置。若判据只量「第一屏那 11 行」，滚动之后的行
    //  就跑到判据射程之外 —— 那正是「射程外的假绿」（见 mc-judge-fake-green-forms）。
    //
    //  滚动的几何模型（🔴 整行滚动，没有半行）：
    //    · 视口是 [CONTENT_Y, CONTENT_Y + CONTENT_H) 里的 VISIBLE_LINES 个 <b>行槽</b>；
    //    · 每个行槽高 LINE_H，行槽 i 的 y = CONTENT_Y + i * LINE_H；
    //    · 行槽位置与「滚到第几行」<b>无关</b>（滚的是内容，不是槽位）。
    //  ⇒ 判「全部 VISIBLE_LINES 个行槽」== 判「所有滚动状态下的可见行」，
    //    不是抽样，是穷举（这条推理写在自测第 41 组里）。

    /** 正文视口左上角 x（纹理坐标）。 */
    public static final int CONTENT_X = 34;
    /** 正文视口顶端 y —— 在「返回」那一行（{@link #BACK_Y}+{@link #BACK_H}=46）之下 4px。 */
    public static final int CONTENT_Y = 50;
    /** 正文视口宽 —— 右缘 34+164=198，与行框同宽。 */
    public static final int CONTENT_W = 164;
    /** 一行的行高（字号 8px，行距 10px）。 */
    public static final int LINE_H = 10;
    /** 一屏能看见几行。 */
    public static final int VISIBLE_LINES = 11;
    /** 正文视口高 = 行槽数 × 行高。 */
    public static final int CONTENT_H = VISIBLE_LINES * LINE_H;

    /**
     * 「上翻」热区 —— 页面底部左侧。🔴 与正文视口（下缘 {@code 50+110=160}）之间
     * 留 4px；外扩 1px 的 hover 描边（上缘 163）也够不到正文。
     */
    public static final int SCROLL_UP_X = 38;
    public static final int SCROLL_UP_Y = 164;
    public static final int SCROLL_UP_W = 28;
    public static final int SCROLL_UP_H = 14;

    /** 「下翻」热区 —— 在「上翻」右侧，两者之间留 6px。 */
    public static final int SCROLL_DOWN_X = 72;
    public static final int SCROLL_DOWN_Y = 164;
    public static final int SCROLL_DOWN_W = 28;
    public static final int SCROLL_DOWN_H = 14;

    /**
     * 滚动位置指示（{@code 3 / 12}）的框 —— <b>不可点</b>，但要进
     * {@link #occluderRects}：它**会**被看到，热区不许压上去。
     */
    public static final int SCROLL_INFO_X = 108;
    public static final int SCROLL_INFO_Y = 164;
    public static final int SCROLL_INFO_W = 52;
    public static final int SCROLL_INFO_H = 14;

    /** 正文视口框（{@code {x,y,w,h}}）。 */
    public static int[] contentRect() {
        return new int[] {CONTENT_X, CONTENT_Y, CONTENT_W, CONTENT_H};
    }

    /** 第 {@code slot} 个行槽的框（{@code slot ∈ 0..}{@link #VISIBLE_LINES}）—— 与滚动位置无关。 */
    public static int[] lineRect(int slot) {
        if (slot < 0 || slot >= VISIBLE_LINES) {
            throw new IllegalArgumentException("行槽越界: " + slot);
        }
        return new int[] {CONTENT_X, CONTENT_Y + slot * LINE_H, CONTENT_W, LINE_H};
    }

    /** 一屏里全部行槽（{@link #VISIBLE_LINES} 个）—— 判据直接遍历它。 */
    public static int[][] visibleLineRects() {
        int[][] r = new int[VISIBLE_LINES][];
        for (int i = 0; i < VISIBLE_LINES; i++) {
            r[i] = lineRect(i);
        }
        return r;
    }

    // ══════════════════════════════════════════════════════════════════
    //  内容页的「模块」—— 一屏最多 4 个（2026-10-05 新增）
    // ══════════════════════════════════════════════════════════════════
    //
    //  🔴 用户口径（2026-10-05 原话逐字）：
    //     「教程书一页最多有四个模块，然后可以上下滚动来看其他模块」
    //
    //  「模块」= **一个独立的内容单元**：
    //    · 列表页里是一行条目（机器列表页那 4 行 —— 它**早就是这个形态**，
    //      2026-10-04 就已改成「一屏 4 行 + 滚动」）；
    //    · 内容页里是**一段正文**：一个 lang 键（`manual.*.lN`）= 一个模块。
    //  ⇒ 本条把列表页那条规则**推广到内容页**：六台机器页 + 新增的「机制」页
    //     （那个页面的第 6 个模块起要滚出来）。
    //
    //  🔴 几何仍然**落在行槽上**（VISIBLE_LINES 个槽、槽高 LINE_H、槽位与滚动无关）：
    //    模块只是「连续占用若干行槽」的**分组**，模块与模块之间空
    //    MODULE_GAP_SLOTS 个槽当间隔。=> 第 41 组那套
    //    「判完全部行槽 == 判完所有滚动状态」的推理**照旧成立**
    //    （装箱的输出一定落在 [0, VISIBLE_LINES) 这些槽里）。
    //
    //  🔴 「滚动量」在内容页上的含义因此从「第一行可见的显示行下标」改成
    //    「本屏第一个模块的下标」—— 两个页（机器列表 / 内容页）各有各的上界，
    //    混用会「滚不到最后一个模块」，或让列表页去问内容页要模块数（直接抛）。

    /**
     * <b>内容页一屏最多摆几个模块</b> —— 用户 2026-10-05 口径「一页最多四个模块」。
     * <p>🔴 这个数**只在这里有一份**：{@link ManualScreen} 的装箱与自测第 41 组
     * 都读它。想改成别的数，得连着用户口径一起改（自测有一条钉死 4）。
     */
    public static final int MAX_MODULES_PER_PAGE = 4;

    /** 两个模块之间空几个行槽（= 一行空白，读起来就是"分段"）。 */
    public static final int MODULE_GAP_SLOTS = 1;

    /**
     * <b>模块装箱</b>：从第 {@code startModule} 个模块开始，把模块依次放进
     * {@link #VISIBLE_LINES} 个行槽，模块间空 {@link #MODULE_GAP_SLOTS} 个槽；
     * 一屏最多 {@link #MAX_MODULES_PER_PAGE} 个。
     *
     * <p>🔴 <b>纯函数</b>（零 MC import）：自测能离线喂**合成**的折行数，
     * 验证「永远不超过 4 个模块」「模块不重叠」「最后一个模块滚得到」——
     * 这几条都**不依赖**真实字体（字体在离线 JVM 里加载不了）。
     *
     * @param lineCounts  每个模块折行后占几行（&lt;1 一律当 1 行；长度 = 模块总数）
     * @param startModule 本屏从第几个模块开始（0 起；**内容页的滚动量就是它**）
     * @return 本屏每个可见模块的**起始行槽**（长度 ≤ {@link #MAX_MODULES_PER_PAGE}）；
     *         第 k 个可见模块 = 总第 {@code startModule + k} 个（中间不跳号）
     */
    public static int[] moduleStartSlots(int[] lineCounts, int startModule) {
        if (lineCounts == null) {
            throw new IllegalArgumentException("lineCounts 不可为 null");
        }
        int[] out = new int[MAX_MODULES_PER_PAGE];
        int n = 0;
        int slot = 0;
        for (int m = Math.max(0, startModule); m < lineCounts.length; m++) {
            if (n >= MAX_MODULES_PER_PAGE) {
                break;
            }
            int h = Math.max(1, lineCounts[m]);
            int gap = n == 0 ? 0 : MODULE_GAP_SLOTS;
            if (slot + gap + h > VISIBLE_LINES) {
                if (n == 0) {
                    // 单个模块就比一屏还高（数据异常）：仍把它摆出来，
                    // 绘制端按行槽数截断（不静默给一屏空白 —— 那看起来像"没内容"）。
                    out[n++] = 0;
                }
                break;
            }
            slot += gap;
            out[n++] = slot;
            slot += h;
        }
        return java.util.Arrays.copyOf(out, n);
    }

    /** 本屏显示几个模块（= {@link #moduleStartSlots} 的长度）。 */
    public static int visibleModuleCount(int[] lineCounts, int startModule) {
        return moduleStartSlots(lineCounts, startModule).length;
    }

    /**
     * <b>内容页滚动的上界</b> = 模块数 − 1（0 个模块时为 0）。
     * <p>取「模块数 − 1」而不是「模块数 − 一屏能摆几个」，是为了**保证最后一个
     * 模块一定滚得到**（滚到它自己时它一定在第一个槽里）。一屏摆几个是
     * {@link #moduleStartSlots} 按折行数算的，会随正文长短变，拿它当上界
     * 会出现「滚不到底」。
     *
     * @param moduleCount 这一页有几个模块
     * @return 最大滚动量（模块数）
     */
    public static int maxModuleScroll(int moduleCount) {
        return Math.max(0, moduleCount - 1);
    }

    // ══════════════════════════════════════════════════════════════════
    //  图片模块（2026-10-06 新增）—— 内容页里「一张图」= 一个模块
    // ══════════════════════════════════════════════════════════════════
    //
    //  🔴 用户要求：「光刻机教程那里，所有方块怎么搭建写的详细一点」+ 确认「要」配图。
    //
    //  手册原来**没有图片槽**（内容页只有「折行 + drawString」一条路）。本波加一条
    //  **图片模块**绘制路径，落点选「模块」这一层而不是"烘焙进底图"：
    //    · 模块模型本来就支持滚动 / 分页（{@link #moduleStartSlots}）——
    //      把图当模块 ⇒ 图自动跟着滚、自动进"一屏 ≤ 4 个模块"的几何约束；
    //    · 烘焙进底图（{@code manual_page*.png}）则要改生成器 + 重跑，
    //      而且图会**跟滚动打架**（底图是不动的）。
    //
    //  🔴 一个图片模块 = 一条**带 {@link #IMAGE_KEY_PREFIX} 前缀的键**，占满一屏
    //  （{@link #imageModuleLines} 个行槽）；键的后半段是短名，映射到
    //  {@code textures/gui/} 下的一个 PNG（见 {@link #imageResourcePath}）。
    //  ⇒ 与文字模块**同一条模块流水线**：文字模块的键查 lang，图片模块的键查这张表。
    //
    //  🔴 图怎么放进视口：**等比缩放 + 居中**（{@link #fitRect}），
    //  绝不拉伸变形 —— 原图是 520×520 / 640×640 的方形渲染图，视口是 164×110。

    /** 图片模块的键前缀（后半段是 {@link #IMAGE_KEYS} 里的短名）。 */
    public static final String IMAGE_KEY_PREFIX = "#img:";

    /**
     * <b>光刻机那 5 张图</b>（键的短名，前缀 {@link #IMAGE_KEY_PREFIX}）。
     * <p>🔴 图源在 {@code 预览/光刻机结构件/}（美术侧渲染产物），本波**原样拷进**
     * {@code src/main/resources/assets/unit_operations/textures/gui/}（新文件，
     * 不覆盖任何已有图）；**没有**重采样、**没有**跑生成器。
     * <p>⚠️ 这些图比视口大得多（520×520 / 640×640 ⇒ 进 jar 共约 325 KB），
     * 进游戏是**显卡等比缩放**到约 110×110；如实记在交付报告里。
     */
    public static final String[] IMAGE_KEYS = {
            "#img:litho_front", "#img:litho_y0", "#img:litho_y1", "#img:litho_y2", "#img:litho_y3",
    };

    /** {@link #IMAGE_KEYS} 逐个对应的文件名（都在 {@code textures/gui/} 下）。 */
    private static final String[] IMAGE_FILES = {
            "manual_litho_front.png", "manual_litho_y0.png", "manual_litho_y1.png",
            "manual_litho_y2.png", "manual_litho_y3.png",
    };

    /** {@link #IMAGE_KEYS} 逐个的源像素尺寸 {@code {w, h}}（等比缩放要用）。 */
    private static final int[][] IMAGE_SIZES = {
            {640, 640}, {520, 520}, {520, 520}, {520, 520}, {520, 520},
    };

    /**
     * 一个图片模块占几个行槽 —— <b>占满一屏</b>（= {@link #VISIBLE_LINES}）。
     * <p>取满屏是为了「一张图一屏」：图看得清，滚动步进也自然（一滚一张）。
     * <p>🔴 正好等于 {@link #VISIBLE_LINES} ⇒ {@link #moduleStartSlots} 的
     * {@code slot + gap + h > VISIBLE_LINES} 判据不会把它挤掉（0+0+11 &gt; 11 为假）。
     */
    public static int imageModuleLines() {
        return VISIBLE_LINES;
    }

    /** 这个键是不是图片模块（前缀 {@link #IMAGE_KEY_PREFIX}）。 */
    public static boolean isImageKey(String key) {
        return key != null && key.startsWith(IMAGE_KEY_PREFIX);
    }

    /** 短名在 {@link #IMAGE_KEYS} 里的下标；找不到立刻抛（别静默给空图）。 */
    private static int imageIndex(String key) {
        for (int i = 0; i < IMAGE_KEYS.length; i++) {
            if (IMAGE_KEYS[i].equals(key)) {
                return i;
            }
        }
        throw new IllegalArgumentException("未知的图片模块键: " + key);
    }

    /** 图片模块键 → 资源路径（相对 {@code assets/<ns>/}）。坏键立刻抛。 */
    public static String imageResourcePath(String key) {
        return "textures/gui/" + IMAGE_FILES[imageIndex(key)];
    }

    /** 图片模块键 → 源宽（像素）。坏键立刻抛。 */
    public static int imageSourceWidth(String key) {
        return IMAGE_SIZES[imageIndex(key)][0];
    }

    /** 图片模块键 → 源高（像素）。坏键立刻抛。 */
    public static int imageSourceHeight(String key) {
        return IMAGE_SIZES[imageIndex(key)][1];
    }

    /** 全部图片模块键（自测遍历用的一份拷贝）。 */
    public static String[] imageKeys() {
        return IMAGE_KEYS.clone();
    }

    /**
     * <b>等比缩放 + 居中</b>：把 {@code srcW×srcH} 的图放进 {@code box={x,y,w,h}}，
     * 返回实际绘制框 {@code {x,y,w,h}}（不放大，只缩小；至少 1×1）。
     *
     * <p>纯整数运算（自测可穷举）。🔴 绝不拉伸：取 {@code scale = min(w/srcW, h/srcH)}。
     *
     * @param box  可用框 {@code {x,y,w,h}}
     * @param srcW 源宽
     * @param srcH 源高
     * @return 居中后的绘制框 {@code {x,y,w,h}}
     */
    public static int[] fitRect(int[] box, int srcW, int srcH) {
        if (box == null || box.length < 4 || srcW <= 0 || srcH <= 0) {
            throw new IllegalArgumentException("fitRect 参数非法");
        }
        int w = box[2];
        int h = box[3];
        // 等比：先按"铺满宽"算高；高若超框 ⇒ 改按"铺满高"算宽（两次都不变形）。
        int drawW = Math.max(1, w);
        int drawH = Math.max(1, (int) Math.round((double) w * srcH / srcW));
        if (drawH > h) {
            drawH = Math.max(1, h);
            drawW = Math.max(1, (int) Math.round((double) h * srcW / srcH));
        }
        int x = box[0] + (w - drawW) / 2;
        int y = box[1] + (h - drawH) / 2;
        return new int[] {x, y, drawW, drawH};
    }

    /**
     * 一个图片模块（从第 {@code startSlot} 个行槽起、占 {@link #imageModuleLines()} 槽）
     * 在正文视口里的可用框 {@code {x,y,w,h}}（按行槽截断，不越出视口）。
     *
     * @param startSlot 该模块的起始行槽
     * @return 可用框 {@code {x,y,w,h}}
     */
    public static int[] imageModuleRect(int startSlot) {
        int slot = Math.max(0, Math.min(startSlot, VISIBLE_LINES - 1));
        int lines = Math.min(imageModuleLines(), VISIBLE_LINES - slot);
        return new int[] {CONTENT_X, CONTENT_Y + slot * LINE_H, CONTENT_W, lines * LINE_H};
    }

    // ── 六台机器的正文内容键（纯 String，无 MC 类型）─────────────────────
    //
    //  🔴 为什么内容键也放在这个「几何类」里：自测要能离线回答
    //     「每个机器页到底有没有内容 / 中英两份是不是成对」，
    //     而它读得到的东西只有这个纯类。几何与内容键都是「一页长什么样」的一部分。
    //  🔴 渲染时按 CONTENT_W 自动折行 ⇒ 单行可以很长，英文不必写成电报体。
    //  🔴 顺序必须与 ManualScreen 的 MACHINE_KEYS 一致（光刻机/机床/车床/电解池/化学反应池）。

    /**
     * <b>光刻机 —— 2026-10-06 扩写</b>：由 8 句短话扩到 <b>13 段文字 + 5 张图</b>
     * （共 18 个模块，靠滚动翻）。用户原话：「<b>光刻机教程那里，所有方块怎么搭建写的
     * 详细一点</b>」+ 配图「<b>要</b>」。
     * <p>🔴 顺序 = 页面顺序 = {@link #moduleStartSlots} 装箱的顺序：文字讲一层、
     * 紧跟那一层的图。带 {@link #IMAGE_KEY_PREFIX} 的项是**图片模块**
     * （查 {@link #IMAGE_KEYS} 那张表，**不查 lang**）；其余是文字键（查 lang）。
     * <p>🔴 新文字键 {@code l9..l14} 与既有 {@code l1..l8} 共用一套文风
     * （第二人称「你」、无【怎么搭】那种小标题）。
     * <p>沿革（旧句逐字留此，可核对）：「光刻机 —— 8 行短句（2026-10-04 按用户文风重写：
     * 第二人称、去三段式）。」+ 旧数组 {@code {l1,l2,l3,l4,l5,l6,l7,l8}}。
     * 其中 {@code l3}（「自下往上：……光轴是中央竖列」那句总述）**本波不再被引用**
     * —— 它被"第一步~第四步"四个分步模块取代；**键仍留在 lang 里**（不删键的并发纪律，
     * 与 2026-10-04 那次一样）。
     */
    private static final String[] LITHOGRAPHY = {
            "manual.lithography.l1",       // 总览
            "manual.lithography.l9",       // 材料清单（12 种件 × 用量）
            "manual.lithography.l10",      // 第一步：地基 Y0
            "#img:litho_y0",               // Y0 层俯视图
            "manual.lithography.l11",      // 第二步：机身 Y1
            "#img:litho_y1",               // Y1 层俯视图
            "manual.lithography.l12",      // 第三步：控制层 Y2
            "#img:litho_y2",               // Y2 层俯视图
            "manual.lithography.l13",      // 第四步：光源层 Y3
            "#img:litho_y3",               // Y3 层俯视图
            "manual.lithography.l2",       // 朝向（哪些件是方向性的）
            "#img:litho_front",            // 正面立面图
            "manual.lithography.l4",       // 成型
            "manual.lithography.l5",       // 拆解
            "manual.lithography.l6",       // 运行 · 开面板
            "manual.lithography.l7",       // 掩模版 / 制程
            "manual.lithography.l8",       // 接电
            "manual.lithography.l14",      // 可选 · 蓝图
    };

    /** 机床 —— 7 行短句（同上）。 */
    private static final String[] MACHINE_TOOL = {
            "manual.machine_tool.l1", "manual.machine_tool.l2", "manual.machine_tool.l3",
            "manual.machine_tool.l4", "manual.machine_tool.l5", "manual.machine_tool.l6",
            "manual.machine_tool.l7"
    };

    /** 车床 —— 6 行短句（同上）。 */
    private static final String[] LATHE = {
            "manual.lathe.l1", "manual.lathe.l2", "manual.lathe.l3", "manual.lathe.l4",
            "manual.lathe.l5", "manual.lathe.l6"
    };

    /** 电解池 —— 8 行短句（同上）。 */
    private static final String[] ELECTROLYSIS_POOL = {
            "manual.electrolysis_pool.l1", "manual.electrolysis_pool.l2",
            "manual.electrolysis_pool.l3", "manual.electrolysis_pool.l4",
            "manual.electrolysis_pool.l5", "manual.electrolysis_pool.l6",
            "manual.electrolysis_pool.l7", "manual.electrolysis_pool.l8"
    };

    /**
     * 灌装台（bottling_station，2026-12-27 第 5 期替换原旋转填料床页）—— 6 行短句。
     */
    private static final String[] BOTTLING_STATION = {
            "manual.bottling_station.l1", "manual.bottling_station.l2",
            "manual.bottling_station.l3", "manual.bottling_station.l4",
            "manual.bottling_station.l5", "manual.bottling_station.l6"
    };

    /** 化学反应池 —— 6 行短句（同上）。 */
    private static final String[] CHEMISTRY_POOL = {
            "manual.chemistry_pool.l1", "manual.chemistry_pool.l2", "manual.chemistry_pool.l3",
            "manual.chemistry_pool.l4", "manual.chemistry_pool.l5", "manual.chemistry_pool.l6"
    };

    /**
     * 显影工位 —— 6 个模块（2 页，每页 ≤4 个）。
     * <p>🔴 2026-11-21 新增：单方块、只吃应力；两条配方（涂胶 / 显影）靠
     * 「输入 + 流体」区分。正文与 {@code StationBalance} / 配方 JSON 对齐。
     */
    private static final String[] DEVELOP_STATION = {
            "manual.develop_station.l1", "manual.develop_station.l2", "manual.develop_station.l3",
            "manual.develop_station.l4", "manual.develop_station.l5", "manual.develop_station.l6"
    };

    /** 刻蚀工位 —— 6 个模块（应力或 FE 任意一路）。 */
    private static final String[] ETCH_STATION = {
            "manual.etch_station.l1", "manual.etch_station.l2", "manual.etch_station.l3",
            "manual.etch_station.l4", "manual.etch_station.l5", "manual.etch_station.l6"
    };

    /** 封装工位 —— 6 个模块（FE 或应力任意一路，芯片链终点）。 */
    private static final String[] PACKAGE_STATION = {
            "manual.package_station.l1", "manual.package_station.l2", "manual.package_station.l3",
            "manual.package_station.l4", "manual.package_station.l5", "manual.package_station.l6"
    };

    /**
     * 电子束直写工位（mask_writer）—— 6 个模块（FE 或应力任意一路，芯片 → 掩模版的闭环）。
     * <p>🔴 2026-11-21 新增：芯片插槽的档位决定能写哪一档掩模版；每块耗 1 点芯片耐久。
     */
    private static final String[] MASK_WRITER = {
            "manual.mask_writer.l1", "manual.mask_writer.l2", "manual.mask_writer.l3",
            "manual.mask_writer.l4", "manual.mask_writer.l5", "manual.mask_writer.l6"
    };

    // ── 2026-11-21 新增：「芯片产线」章节（总览 + 4 个分组页）───────────────
    //
    //  🔴 为什么追加在「机器列表」这一支：主页只有 4 个入口、底图上的 4 个格位
    //     是烘死的（改入口数要重画底图 + 改 lang 的入口名，F4 不许动 lang）。
    //     机器列表本来就是「一屏 4 行、可滚动」⇒ 追加 5 页不挤掉原来 10 台机器，
    //     也不需要动主页几何。
    //  🔴 文字先用中文硬编码在 CHIP_LINE_FALLBACK 里，经
    //     Component.translatableWithFallback 显示；F5 补 lang 后自动改用翻译，
    //     代码不用再改。

    /** 芯片产线总览（8 个模块，靠滚动翻）。 */
    private static final String[] CHIP_LINE_OVERVIEW = {
            "manual.chip_line.l1", "manual.chip_line.l2", "manual.chip_line.l3",
            "manual.chip_line.l4", "manual.chip_line.l5", "manual.chip_line.l6",
            "manual.chip_line.l7", "manual.chip_line.l8"
    };

    /** 上游硅：电弧炉 / 区域熔炼 / 直拉 / 切片 / 抛光 / 清洗 / 氧化（7 站）。 */
    private static final String[] CHIP_LINE_UPSTREAM = {
            "manual.chip_line.upstream.l1", "manual.chip_line.upstream.l2",
            "manual.chip_line.upstream.l3", "manual.chip_line.upstream.l4",
            "manual.chip_line.upstream.l5", "manual.chip_line.upstream.l6",
            "manual.chip_line.upstream.l7"
    };

    /** 前道循环：涂胶 / 曝光 / 显影 / 刻蚀 / 去胶 / 检测（6 站）。 */
    private static final String[] CHIP_LINE_FRONTEND = {
            "manual.chip_line.frontend.l1", "manual.chip_line.frontend.l2",
            "manual.chip_line.frontend.l3", "manual.chip_line.frontend.l4",
            "manual.chip_line.frontend.l5", "manual.chip_line.frontend.l6"
    };

    /** 掩膜线：清洗 / 溅射 / 涂胶 / 直写 / 显影刻蚀 / 去胶检测 / 贴膜（7 站）。 */
    private static final String[] CHIP_LINE_MASK = {
            "manual.chip_line.mask.l1", "manual.chip_line.mask.l2",
            "manual.chip_line.mask.l3", "manual.chip_line.mask.l4",
            "manual.chip_line.mask.l5", "manual.chip_line.mask.l6",
            "manual.chip_line.mask.l7"
    };

    /** 后道：划片 / 贴片 / 键合 / 塑封 / 测试（5 站）。 */
    private static final String[] CHIP_LINE_BACKEND = {
            "manual.chip_line.backend.l1", "manual.chip_line.backend.l2",
            "manual.chip_line.backend.l3", "manual.chip_line.backend.l4",
            "manual.chip_line.backend.l5"
    };

    // ── 2026-11-21 F11c-3 新增：两台竖炉的手册页 ─────────────────────────
    //
    //  🔴 设计稿 §8.1 原计划给每层配一张渲染图（13 张 `#img:`）。
    //     本波按任务书**降级为文字/逐层表**：不新增 PNG，也不占用图片模块槽。
    //     逐层表写成「正面 / 中间 / 背面」三行 ASCII（lang 里的 `\n` 由
    //     Component 折行保留），与 §2.2 / §2.3 的 3×3 表逐行同序。
    //  🔴 一个键 = 一个模块（见 MAX_MODULES_PER_PAGE）；15 个模块靠滚动翻。
    //  🔴 文案与实装对齐：控制器 (0,1,0)、FE 与应力都在基座结构格、未成型不加工、
    //     控制台绿区 / 维护 / 失败返还都按 FurnaceControl / ProcessStationBlockEntity。

    /** 区域熔炼炉 5×3×3 横躺隧道（15 个模块：总览 / 材料 / Y0..Y2 / 朝向 / 成型 / 控制台 / 维护 / 失败 / 蓝图）。 */
    private static final String[] ZONE_REFINER = {
            "manual.zone_refiner.l1",   // 总览
            "manual.zone_refiner.l2",   // 材料清单
            "manual.zone_refiner.l3",   // Y0 基座 + 置物台位
            "manual.zone_refiner.l4",   // Y1 控制器 + 下密封
            "manual.zone_refiner.l5",   // Y2 加热（下）
            "manual.zone_refiner.l6",   // Y3 加热（上）
            "manual.zone_refiner.l7",   // Y4 顶盖
            "manual.zone_refiner.l8",   // 朝向 / 自由格 / FE 面
            "manual.zone_refiner.l9",   // 成型 / 拆解
            "manual.zone_refiner.l10",  // 控制台：温度绿区
            "manual.zone_refiner.l11",  // 加热 / 降温 / 手动自动
            "manual.zone_refiner.l12",  // 质量与产出
            "manual.zone_refiner.l13",  // 清渣维护
            "manual.zone_refiner.l14",  // 失败返还 / 自动模式
            "manual.zone_refiner.l15",  // 可选蓝图
    };

    /** 直拉单晶炉 3×3×6（15 个模块：总览 / 材料 / Y0..Y5 / 朝向 / 成型 / 控制台 / 维护 / 失败 / 蓝图）。 */
    private static final String[] CRYSTAL_PULLER = {
            "manual.crystal_puller.l1",   // 总览
            "manual.crystal_puller.l2",   // 材料清单
            "manual.crystal_puller.l3",   // Y0 基座 + 置物台位
            "manual.crystal_puller.l4",   // Y1 控制器 + 坩埚/加热
            "manual.crystal_puller.l5",   // Y2 颈部
            "manual.crystal_puller.l6",   // Y3 提拉腔（下）
            "manual.crystal_puller.l7",   // Y4 提拉腔（上）
            "manual.crystal_puller.l8",   // Y5 顶盖
            "manual.crystal_puller.l9",   // 朝向 / 自由格 / FE 面
            "manual.crystal_puller.l10",  // 控制台：直径绿区
            "manual.crystal_puller.l11",  // 加快 / 减慢 / 手动自动
            "manual.crystal_puller.l12",  // 质量与产出
            "manual.crystal_puller.l13",  // 坩埚维护
            "manual.crystal_puller.l14",  // 失败返还 / 自动模式
            "manual.crystal_puller.l15",  // 可选蓝图
    };

    /**
     * 晶体管计算机（2026-12-27 追加）—— 20 个模块：总览 / 坐标与朝向 / 三端口 /
     * 逐层表（后排 / 中排 / 前排）/ 用料 / 9 条配方（控制器、6 模块、2 卡）/
     * 蓝图 / 交互与自由格 / 护目镜 / 单柜图鉴 / 取消扩展 / 公式 / 默认数值 / 起点节点。
     * <p>文案与 {@code TransistorComputerLayout} /
     * {@code ResearchTuning} / 9 条配方 JSON 逐条对齐。
     */
    private static final String[] TRANSISTOR_COMPUTER = {
            "manual.transistor_computer.l1", "manual.transistor_computer.l2",
            "manual.transistor_computer.l3", "manual.transistor_computer.l4",
            "manual.transistor_computer.l5", "manual.transistor_computer.l6",
            "manual.transistor_computer.l7", "manual.transistor_computer.l8",
            "manual.transistor_computer.l9", "manual.transistor_computer.l10",
            "manual.transistor_computer.l11", "manual.transistor_computer.l12",
            "manual.transistor_computer.l13", "manual.transistor_computer.l14",
            "manual.transistor_computer.l15", "manual.transistor_computer.l16",
            "manual.transistor_computer.l17", "manual.transistor_computer.l18",
            "manual.transistor_computer.l19", "manual.transistor_computer.l20",
    };

    /**
     * 研究系统 / 科技树（2026-12-27 追加）—— 22 个模块：树与界面分区 / 画布操作 /
     * 阶段页签与缩放键 / 详情 / 队列 / 状态与日志 / 流程 / 卡片 / 成本档 / 故障 /
     * 过热回差 / 速度与温升 / 默认配置 / 槽位 / 起点 / 各分支主链 / 解锁范围 /
     * 同步与 JEI / 测试命令。
     * <p>文案与 {@code ResearchUiLayout} / {@code ResearchTerminalScreen} /
     * {@code ResearchMachine} / {@code ResearchTuning} / {@code research_tree.json} 对齐。
     */
    private static final String[] RESEARCH_SYSTEM = {
            "manual.research_system.l1", "manual.research_system.l2",
            "manual.research_system.l3", "manual.research_system.l4",
            "manual.research_system.l5", "manual.research_system.l6",
            "manual.research_system.l7", "manual.research_system.l8",
            "manual.research_system.l9", "manual.research_system.l10",
            "manual.research_system.l11", "manual.research_system.l12",
            "manual.research_system.l13", "manual.research_system.l14",
            "manual.research_system.l15", "manual.research_system.l16",
            "manual.research_system.l17", "manual.research_system.l18",
            "manual.research_system.l19", "manual.research_system.l20",
            "manual.research_system.l21", "manual.research_system.l22",
    };

    /**
     * 1980 年代小型机（2026-12-27 追加；2026-12-28 重置）—— 16 个模块：总览 / 坐标与朝向 / 朝向规则 /
     * 后排机柜 / 通道与空气 / 前排终端台 / 用料 / 7 条配方 / 前期基础线路定位与免门禁 /
     * 配方图案 / 蓝图 / 固定主机规格 / 与晶体管主机对比 / 交互 / 护目镜 / 起点。
     * <p>文案与 {@code MinicomputerLayout} / {@code ResearchTuning} / 7 条配方 JSON 逐条对齐。
     */
    private static final String[] MINICOMPUTER = {
            "manual.minicomputer.l1", "manual.minicomputer.l2",
            "manual.minicomputer.l3", "manual.minicomputer.l4",
            "manual.minicomputer.l5", "manual.minicomputer.l6",
            "manual.minicomputer.l7", "manual.minicomputer.l8",
            "manual.minicomputer.l9", "manual.minicomputer.l10",
            "manual.minicomputer.l11", "manual.minicomputer.l12",
            "manual.minicomputer.l13", "manual.minicomputer.l14",
            "manual.minicomputer.l15", "manual.minicomputer.l16",
    };

    /**
     * 计算设备新架构 v6 + 后期维护（2026-12-28 追加）—— 14 个模块：总览 / 6 柜 / 邻接簇与数据线 /
     * W 供电 / 公式 / 档位 / 维护总览 / 维护物品 / 维护操作 / 指示灯 / 旧模式兼容 / 新蓝图 /
     * 交互与护目镜 / FE 隔离。
     */
    private static final String[] COMPUTER_ARCHITECTURE = {
            "manual.computer_architecture.l1", "manual.computer_architecture.l2",
            "manual.computer_architecture.l3", "manual.computer_architecture.l4",
            "manual.computer_architecture.l5", "manual.computer_architecture.l6",
            "manual.computer_architecture.l7", "manual.computer_architecture.l8",
            "manual.computer_architecture.l9", "manual.computer_architecture.l10",
            "manual.computer_architecture.l11", "manual.computer_architecture.l12",
            "manual.computer_architecture.l13", "manual.computer_architecture.l14",
    };

    /**
     * 木质研究桌（2026-12-28 追加，第 22 页）—— 12 个模块：定位 / 合成 / 规则 / 卡片 /
     * 电与热 / 全屏木质界面 / 交互 / 与小型机·主机对比 / 共享进度与驱动租约 / 第 1 天路线 /
     * P0 放行关系 / 拆解与不加节点。
     * <p>文案与 {@code ResearchDeskBlockEntity} / {@code ResearchTuning.DESK_*} /
     * {@code craft_research_desk.json} 对齐。
     */
    private static final String[] RESEARCH_DESK = {
            "manual.research_desk.l1", "manual.research_desk.l2",
            "manual.research_desk.l3", "manual.research_desk.l4",
            "manual.research_desk.l5", "manual.research_desk.l6",
            "manual.research_desk.l7", "manual.research_desk.l8",
            "manual.research_desk.l9", "manual.research_desk.l10",
            "manual.research_desk.l11", "manual.research_desk.l12",
    };

    /**
     * 终局材料与奇观（2026-12-28 追加，第 23 页）—— 9 个模块：材料链主链总览 /
     * 6 新物品与 5 新流体 / 三台前置机器（聚合场 · 分子重组仪 · 蒸馏塔） / 虚空蒸馏塔明细 /
     * 熔铸炉 · 空间压缩 · 锻造台 / 9 件装备概览 / 中控台与蓝图研究树 / 旧配方变化 / 端口坐标。
     * <p>文案与 {@code EndgameMachineSpecs} / 30 条 machine_recipe / 3 条化学池 /
     * 1 条直拉配方 / 6 条中控台合成 / 6 张蓝图 / research_tree.json 对齐。
     */
    private static final String[] ENDGAME_MATERIALS = {
            "manual.endgame_materials.l1", "manual.endgame_materials.l2",
            "manual.endgame_materials.l3", "manual.endgame_materials.l4",
            "manual.endgame_materials.l5", "manual.endgame_materials.l6",
            "manual.endgame_materials.l7", "manual.endgame_materials.l8",
            "manual.endgame_materials.l9",
    };

    /**
     * 火力发电机组（2026-12-29 追加，第 24 页）—— 8 个模块：总览 / 燃料与公式 /
     * 代表值 / 功率分摊与封顶 / 水耗 / 缓冲与端口 / 液体分罐与暂停 / 状态与蓝图合成。
     * <p>文案与 {@code ThermalPowerBalance} / {@code GeneratorEnergyStorage} /
     * {@code ThermalPowerSpec} / {@code craft_machine_console_thermal_power_unit.json} 对齐。
     */
    private static final String[] THERMAL_POWER = {
            "manual.thermal_power.l1", "manual.thermal_power.l2",
            "manual.thermal_power.l3", "manual.thermal_power.l4",
            "manual.thermal_power.l5", "manual.thermal_power.l6",
            "manual.thermal_power.l7", "manual.thermal_power.l8",
    };

    /**
     * 氢氧燃料电池发电机组（2026-12-29 追加，第 25 页）—— 8 个模块：总览 / 反应配平 / 储罐输出 /
     * 双气口与应力 / 端口 / 8 态 / 结构与部件 / 面板蓝图。
     * <p>文案与 {@code FuelCellPlantBalance} / {@code FuelCellPlantSpec} /
     * {@code craft_machine_console_fuel_cell_plant.json} 对齐。
     */
    private static final String[] FUEL_CELL_PLANT = {
            "manual.fuel_cell_plant.l1", "manual.fuel_cell_plant.l2",
            "manual.fuel_cell_plant.l3", "manual.fuel_cell_plant.l4",
            "manual.fuel_cell_plant.l5", "manual.fuel_cell_plant.l6",
            "manual.fuel_cell_plant.l7", "manual.fuel_cell_plant.l8",
    };

    /**
     * 太阳能光伏电站（2026-12-29 追加，第 26 页）—— 8 个模块：总览 / 发电公式 / 缓冲输出 /
     * 5 态与优先级 / 棚下作物加速 / 端口 / 结构与部件 / 面板蓝图。
     * <p>文案与 {@code SolarPvPlantBalance} / {@code SolarPvPlantSpec} /
     * {@code craft_machine_console_solar_pv_plant.json} 对齐。
     */
    private static final String[] SOLAR_PV_PLANT = {
            "manual.solar_pv_plant.l1", "manual.solar_pv_plant.l2",
            "manual.solar_pv_plant.l3", "manual.solar_pv_plant.l4",
            "manual.solar_pv_plant.l5", "manual.solar_pv_plant.l6",
            "manual.solar_pv_plant.l7", "manual.solar_pv_plant.l8",
    };

    /**
     * 二十四页机器内容键表，下标 = 机器号（与 {@code ManualScreen.MACHINE_KEYS} 同序）。
     * <p>🔴 <b>2026-10-03 由 5 台加到 6 台</b>（新增气体分离器）；<b>2026-11-21 加到 10 台</b>
     * （依次追加显影 / 刻蚀 / 封装 / 电子束直写四个工位）；同一轮芯片产线章节再加
     * 5 页（总览 / 上游 / 前道 / 掩膜 / 后道）⇒ 15 页；F11c-3 再追加两台竖炉 ⇒ 17 页。
     * 机器列表页一屏 4 行（{@link #MROW_YS}）与机器页数无关（可滚动）；
     * 自测第 41 组钉住「机器页数 = 数组长度」与「能滚到最后一页」。
     * <p>🔴 <b>2026-10-04 正文整批重写</b>（用户：说明书式、更短、对着玩家说「你」）：
     * 每页由 14~28 行压到 6~8 行，<b>两段式小标题（【怎么搭】/【怎么用】/【要什么】）全部去掉</b>。
     * ⚠️ <b>按并发纪律「不增不删键」，被压掉的 {@code manual.*.lN} 键仍留在 lang 里</b>
     * （本数组不再引用它们）—— 见交付报告「未使用的键」一节。
     */
    public static final String[][] MACHINE_CONTENT_KEYS = {
            LITHOGRAPHY, MACHINE_TOOL, LATHE, ELECTROLYSIS_POOL, CHEMISTRY_POOL, BOTTLING_STATION,
            DEVELOP_STATION, ETCH_STATION, PACKAGE_STATION, MASK_WRITER,
            // 2026-11-21：芯片产线章节（总览 + 上游 / 前道 / 掩膜 / 后道）。
            CHIP_LINE_OVERVIEW, CHIP_LINE_UPSTREAM, CHIP_LINE_FRONTEND,
            CHIP_LINE_MASK, CHIP_LINE_BACKEND,
            // 2026-11-21 F11c-3：两台竖炉（顺序必须与 ManualScreen.MACHINE_KEYS 同序）。
            ZONE_REFINER, CRYSTAL_PULLER,
            // 🔴 2026-12-27 追加晶体管计算机 / 研究系统两页（顺序必须与 ManualScreen.MACHINE_KEYS 同序）。
            TRANSISTOR_COMPUTER, RESEARCH_SYSTEM,
            // 🔴 2026-12-27 末尾再追加第 20 页：1980 年代小型机。
            MINICOMPUTER,
            // 🔴 2026-12-28 计算设备新架构 v6 + 后期维护（第 21 页）。
            COMPUTER_ARCHITECTURE,
            // 🔴 2026-12-28 木质研究桌（第 22 页）。
            RESEARCH_DESK,
            // 🔴 2026-12-28 终局材料与奇观（第 23 页）。
            ENDGAME_MATERIALS,
            // 🔴 2026-12-29 火力发电机组（第 24 页）。
            THERMAL_POWER,
            // 🔴 2026-12-29 氢氧燃料电池发电机组（第 25 页）。
            FUEL_CELL_PLANT,
            // 🔴 2026-12-29 太阳能光伏电站（第 26 页）。
            SOLAR_PV_PLANT,
    };

    // ══════════════════════════════════════════════════════════════════
    //  芯片产线的中文兜底文案（F4 硬编码；F5 补 lang 后自动让位）
    // ══════════════════════════════════════════════════════════════════
    //
    //  🔴 为什么不直接往 lang JSON 里写：F4 明令不改 lang（F5 的领地）。
    //  ManualScreen 用 Component.translatableWithFallback(key, fallback) ——
    //  lang 里有这条键就显示翻译，没有就显示这里的中文。⇒ 两波之间不会出现
    //  一页「manual.chip_line.l1」这样的生键名。
    //
    //  🔴 文案口径：与 StationBalance / FabProcess / 设计稿 §三/§四逐条对齐；
    //  功率、耗时、流体量、良品率都不在这里另造数字，只复述既有真值点。

    private static final Map<String, String> CHIP_LINE_FALLBACK = Map.ofEntries(
            // ── 页标题 ─────────────────────────────────────────────────────
            Map.entry("gui.unit_operations.manual.machine.chip_line",
                    "芯片产线：总览"),
            Map.entry("gui.unit_operations.manual.machine.chip_line_upstream",
                    "芯片产线 · 上游硅"),
            Map.entry("gui.unit_operations.manual.machine.chip_line_frontend",
                    "芯片产线 · 前道循环"),
            Map.entry("gui.unit_operations.manual.machine.chip_line_mask",
                    "芯片产线 · 掩膜线"),
            Map.entry("gui.unit_operations.manual.machine.chip_line_backend",
                    "芯片产线 · 后道"),

            // ── 总览 ───────────────────────────────────────────────────────
            Map.entry("manual.chip_line.l1",
                    "总览：上游 → 前道循环 → 后道；掩膜线独立运行，最后把掩模版送回前道曝光。每一站均为通用单方块工位，配方由「工位种类 + 输入 + 流体 + 档位」决定。"),
            Map.entry("manual.chip_line.l2",
                    "上游：石英×2 + 煤 →[电弧炉] 冶金硅 →[区域熔炼] 高纯多晶硅 →[直拉 + 籽晶] 单晶硅 →[切片] 硅片×8 →[抛光 + 石英粉 + 水] 抛光硅片 →[清洗 + 水] 洁净硅片 →[高温炉 + 氧气] 氧化硅片。"),
            Map.entry("manual.chip_line.l3",
                    "前道（每层一遍）：氧化硅片 + 光刻胶 →[涂胶] 涂胶晶圆 →[光刻机 + 掩模版] 已曝光 →[显影 + NaOH] 显影 →[刻蚀 + 氯气] 刻蚀 →[去胶 + 氧气] 图案化 →[检测] 合格品或缺陷品；未达层数返回涂胶，达到层数后进入高温炉钝化。"),
            Map.entry("manual.chip_line.l4",
                    "掩膜线：石英块 →[高温炉] 熔融石英 →[抛光 + 石英粉] 基板 →[清洗] →[溅射 + 铬靶] 镀铬 →[溅射 + 氧化铬靶] 抗反射层 →[涂胶 + 电子束胶] 掩模基板 →[直写 + 芯片] 直写后掩模 →[显影] →[刻蚀] →[去胶] →[检测] →[贴膜] 掩模版。"),
            Map.entry("manual.chip_line.l5",
                    "后道：钝化晶圆 + 划片胶带 →[划片] 裸片×N →[贴片 + 贴片胶 + 引线框架] 贴片件 →[键合 + 键合金丝] 键合件 →[塑封 + 塑封料] 塑封件 →[测试] 芯片_tier 或次品。"),
            Map.entry("manual.chip_line.l6",
                    "动力：旋转驱动工位使用应力（≥32 RPM），电 / 束 / 等离子 / 真空工位使用 FE（64 FE/t）。每站仅使用一种动力；应力站是 4×4 轴口，FE 站是齐平端子，端口面按机种在左 / 右 / 背之一（同站只有一面）。"),
            Map.entry("manual.chip_line.l7",
                    "档位 / 层数 / 良品率：10μm=1 层、6μm=2 层、3μm=3 层、1μm=4 层；每片晶圆出 4/6/8/12 颗裸片；去胶检测良品率 98/96/94/92%，成品测试 98/95/90/85%。"),
            Map.entry("manual.chip_line.l8",
                    "首块 10μm 掩模版需手工合成（石英块 + 钻石 → 高纯石英 …），机器量产的 10μm 也走完整掩膜线。直写站插入芯片解锁下一档位（空槽→10μm；10μm→10/6μm；6μm→10/6/3μm；3μm / 1μm→全部档位）；每块掩模版消耗 1 点芯片耐久：芯片 → 掩模版 → 更高档芯片。"),

            // ── 上游（7 站）───────────────────────────────────────────────
            Map.entry("manual.chip_line.upstream.l1",
                    "电弧炉（arc_furnace，FE 64 FE/t，120 刻）：石英×2 + 煤 → 冶金硅锭。没有流体。加工中炉膛电弧脉动闪烁。"),
            Map.entry("manual.chip_line.upstream.l2",
                    "区域熔炼炉（zone_refiner，FE，240 刻）：冶金硅锭 → 高纯多晶硅锭。熔区沿 X 往返扫过，把杂质带到一端。"),
            Map.entry("manual.chip_line.upstream.l3",
                    "直拉单晶炉（crystal_puller，FE，400 刻，上游耗时最长）：高纯多晶硅锭 + 籽晶 → 单晶硅锭（籽晶作副产返还）。籽晶杆慢慢自转并上提。"),
            Map.entry("manual.chip_line.upstream.l4",
                    "切片 / 划片机（wafer_saw，应力 ≥32 RPM，160 刻）：单晶硅锭 → 硅片×8（籽晶副产）；后道同一台机器用「钝化晶圆 + 划片胶带」→ 裸片×N。锯片高速旋转。"),
            Map.entry("manual.chip_line.upstream.l5",
                    "抛光机（polisher，应力，140 刻）：硅片 + 石英粉 + 水 250 mB → 抛光硅片；掩膜线用「熔融石英 + 石英粉」→ 熔融石英基板。抛光盘绕 Y 旋转。"),
            Map.entry("manual.chip_line.upstream.l6",
                    "清洗站（clean_station，应力，100 刻）：抛光硅片 + 水 250 mB → 洁净硅片；熔融石英基板 → 清洗后基板。搅拌桨绕 Y 摆动并小幅上下。"),
            Map.entry("manual.chip_line.upstream.l7",
                    "高温炉（furnace_station，FE，200 刻）：洁净硅片 + 氧气 250 mB → 氧化硅片；石英块 → 熔融石英；图案化晶圆 + 氧气 → 钝化晶圆。加工中炉膛辉光脉动。"),

            // ── 前道（6 站）───────────────────────────────────────────────
            Map.entry("manual.chip_line.frontend.l1",
                    "涂胶站（spin_coater，应力，120 刻）：氧化硅片 + 光刻胶 → 涂胶晶圆（layer 1）；后续每层回到这里，层号 +1。掩膜线用「抗反射镀层基板 + 电子束胶」→ 掩模基板。卡盘高速旋转。"),
            Map.entry("manual.chip_line.frontend.l2",
                    "曝光（光刻机，FE，不是这 19 台单方块工位）：涂胶晶圆 + 掩模版 → 已曝光晶圆_tier，层号照抄。曝光的档位由掩模版决定；后道不再换档。"),
            Map.entry("manual.chip_line.frontend.l3",
                    "显影站（develop_station，应力，100 刻）：已曝光晶圆 + 氢氧化钠溶液 250 mB → 显影后晶圆；直写后掩模 + NaOH → 显影后掩模。卡盘 / 搅拌动作。"),
            Map.entry("manual.chip_line.frontend.l4",
                    "刻蚀站（etch_station，FE，120 刻）：显影后晶圆 + 氯气 250 mB → 刻蚀后晶圆；显影后掩模 + 氯气 → 刻蚀后掩模。等离子辉光脉动。"),
            Map.entry("manual.chip_line.frontend.l5",
                    "去胶站（strip_station，FE，120 刻）：刻蚀后晶圆 + 氧气 250 mB → 图案化晶圆；刻蚀后掩模 + 氧气 → 去胶后掩模。氧等离子烧掉残胶。"),
            Map.entry("manual.chip_line.frontend.l6",
                    "检测站（inspect_station，FE，80 刻）：图案化晶圆 / 去胶后掩模 → 合格品；失败产缺陷晶圆 / 缺陷掩模。良品率按档位：10μm 98%、6μm 96%、3μm 94%、1μm 92%。扫描头左右扫。"),

            // ── 掩膜线（7 站）─────────────────────────────────────────────
            Map.entry("manual.chip_line.mask.l1",
                    "掩膜线 · 清洗（clean_station，应力）：熔融石英基板 → 清洗后基板，耗水 250 mB。基板不干净会导致后续镀铬与涂胶产生缺陷。"),
            Map.entry("manual.chip_line.mask.l2",
                    "溅射镀膜站（sputter_station，FE，160 刻）：清洗后基板 + 铬靶 → 镀铬基板；再 + 氧化铬靶 → 抗反射镀层基板。靶材辉光脉动。"),
            Map.entry("manual.chip_line.mask.l3",
                    "涂胶（spin_coater，应力）：抗反射镀层基板 + 电子束胶 → 掩模基板。电子束胶与晶圆光刻胶为两种不同材料。"),
            Map.entry("manual.chip_line.mask.l4",
                    "直写站（mask_writer / ebeam，FE，200 刻）：掩模基板 + 芯片槽里的芯片 → 直写后掩模，产物档位 = 当前选中档位。芯片槽位决定可写档位上限：空槽→10μm；10μm 芯片→10/6μm；6μm 芯片→10/6/3μm；3μm / 1μm 芯片→全部档位。每块掩模版消耗 1 点芯片耐久；GUI 4 个档位按钮：已解锁可点，未解锁灰显 ✕。芯片耗尽即报废、槽位清空。"),
            Map.entry("manual.chip_line.mask.l5",
                    "显影 + 刻蚀（develop_station / etch_station）：直写后掩模 + NaOH → 显影后掩模；再 + 氯气 → 刻蚀后掩模。两站与晶圆线共用，靠输入物品区分。"),
            Map.entry("manual.chip_line.mask.l6",
                    "去胶 + 检测（strip_station / inspect_station）：刻蚀后掩模 + 氧气 → 去胶后掩模；检测站判良品率（92~98%），失败产缺陷掩模。"),
            Map.entry("manual.chip_line.mask.l7",
                    "贴膜站（pellicle_station，应力，100 刻）：检测后掩模 + 防护膜 → 掩模版_tier。滚轮绕 X 自转把膜压平；有膜的掩模版才能回到前道曝光。"),

            // ── 后道（5 站）───────────────────────────────────────────────
            Map.entry("manual.chip_line.backend.l1",
                    "划片（wafer_saw，应力，160 刻）：钝化晶圆 + 划片胶带 → 裸片×N。N 按档位：10μm 4 颗、6μm 6 颗、3μm 8 颗、1μm 12 颗。"),
            Map.entry("manual.chip_line.backend.l2",
                    "贴片机（die_attacher，应力，120 刻）：裸片 + 贴片胶 + 引线框架 → 贴片件（带档位组件）。取放臂按进度下压再回程。"),
            Map.entry("manual.chip_line.backend.l3",
                    "键合机（wire_bonder，FE，140 刻）：贴片件 + 键合金丝 → 键合件。劈刀按进度下压，端点高频脉动点焊。"),
            Map.entry("manual.chip_line.backend.l4",
                    "塑封机（package_station / mold，应力，160 刻）：键合件 + 塑封料 → 塑封件。压头按进度下压并固化；方块 id 仍是 package_station，旧存档不受影响。"),
            Map.entry("manual.chip_line.backend.l5",
                    "测试机（tester，FE，100 刻）：塑封件 → 芯片_tier；失败产次品芯片。良品率：10μm 98%、6μm 95%、3μm 90%、1μm 85%。探针按进度下压。"),
            // ── 晶体管计算机 / 研究系统（2026-12-27 追加；lang 优先，这里是中文兜底）──
            Map.entry("gui.unit_operations.manual.machine.transistor_computer",
                    "晶体管计算机 32×5×15"),
            Map.entry("gui.unit_operations.manual.machine.research_system",
                    "研究系统 · 科技树"),
            Map.entry("manual.transistor_computer.l1",
                    "晶体管计算机是 32×5×15 的露天半开放多方块（x 0..31 西→东、y 0..4 下→上、z 0..14 北/背→南/前）：1,288 格结构 + 1,112 格自由格，共 2,400 格；无地板、无屋顶、无围墙，过道全部 ≥2 格；整机正面朝南。所有机柜组统一 4 层（y=0..2 模块 + y=3 v4_cabinet 暖瓷顶盖），空白部分用暖瓷柜体填充（非走廊列 y=0..3 全部填实）；188 列走廊 / 凹口 / 门洞列在 y=0..4 整列留空；风扇全部在 y=4。它是研究科技树的唯一主机，产出研究进度而不是物品。"),
            Map.entry("manual.transistor_computer.l2",
                    "控制器是终端控制器 transistor_computer_terminal，在主控塔正面中层 (15,1,14) 朝南。三个端口位置固定：FE 口 machine_fe_port 在 (0,1,7) 朝西；物品输入口 item_input_port 在 (15,0,14) 朝南（控制器正下方）；物品输出口 item_output_port 在 (0,1,14) 朝西（西翼屏墙最西格中层）。"),
            Map.entry("manual.transistor_computer.l3",
                    "朝向：整机朝向 = 终端控制器的 FACING（放下时正面朝玩家）。CPU 凹形柜 / 存储 L 形柜 / 读卡机 I 形柜 / 冷却风扇朝南；中排北半的磁带 I 形柜与电源 I 形柜朝北（放反不成型）；复用的 v4_cabinet 柜体与 v4_grille 通风栅不约束朝向；v4_screen 屏面朝南、随整机旋转转向（放下时正面朝玩家，蓝图 / 虚影写入旋转后的朝向；为兼容旧存档，成型校验对屏面四向都容忍）。端口朝向也必须对：FE 朝西、输入朝南、输出朝西。"),
            Map.entry("manual.transistor_computer.l4",
                    "后排 z=0..4：4 台 CPU 凹形柜（5×5×4、模块 48 格/台，y=0..2 模块 + y=3 v4_cabinet 凹形顶盖，x=0..19，凹口朝南对主过道）与 2 台存储 L 形柜（5×4×4、模块 48 格/台，y=0..2 模块 + y=3 v4_cabinet L 形顶盖，x=20..29，z=1..4，切口朝南）；存储背后 z=0 补一排 v4_cabinet 背板（y=0..3），东端 x=30..31 是两列 v4_cabinet 端板（y=0..3）；CPU 凹口 3×3 ×4 与存储切口 2×2 ×2 整列 y=0..4 留空。主过道 A1 z=5..6 全宽 2 格、整列 y=0..4 留空；CPU 顶盖上方 y=4 压 4 组风扇（z=0..1、各 5×2），存储 L 形柜顶 y=4 留空。"),
            Map.entry("manual.transistor_computer.l5",
                    "中排 z=7..10：北半 z=7..8 朝北——西段 3 台电源 I 形柜（5×2×4，模块 18 格/台，y=0..2 模块 + y=3 v4_cabinet 顶盖，x=0..14，两端 v4_grille 端帽，首个端帽 (0,1,7) 换成 FE 口），东段 3 台磁带 I 形柜（5×2×4，模块 18 格/台，y=0..2 模块 + y=3 v4_cabinet 顶盖，x=17..31，两端 v4_cabinet 端帽）；南半 z=9..10 朝南——6 台读卡机 I 形柜（5×2×4，模块 30 格/台，y=0..2 模块 + y=3 v4_cabinet 顶盖，x=0..14 与 17..31）。x=15..16 是 2 宽中央纵向过道（整列 y=0..4 留空，无桥架）；副过道 A2 z=11..12 全宽 2 格、整列 y=0..4 留空。电源 / 磁带顶盖上方 y=4 各压 3 组风扇（共 6 组），读卡机顶 y=4 留空。"),
            Map.entry("manual.transistor_computer.l6",
                    "前排 z=13..14（朝南，前脸 z=14 = 南外表面）：主控塔 ★ 10 宽 ×2 深 ×5 高（x=11..20，y=0..4，居中的主体）——两侧 v4_cabinet 立柱、底座 v4_grille 散热栅（y=0，正面中层 (15,1,14)=Q 终端、底层 (15,0,14)=I 进卡口）、y=1..3 整面 v4_screen 屏墙、y=4 顶冠 2 组风扇（20 格）。两侧对称屏墙侧翼：外段 5 宽（x=0..4 / 27..31）+ 内段 4 宽（x=7..10 / 21..24），3 高屏面 + y=3 v4_grille 顶帽 = 4 高；西翼最西格中层 (0,1,14) 换成出卡口 O。侧翼与主控塔之间各留 2 宽南门洞（x=5..6 / 25..26），整列 y=0..4 留空（无门楣），可穿行。"),
            Map.entry("manual.transistor_computer.l7",
                    "整机用料（1,288 结构格）：终端控制器 1、CPU 凹形柜 192、存储 L 形柜 96、磁带 I 形柜 54、电源 I 形柜 54、读卡机 180、冷却风扇 120（12 组 ×10 格，全部在 y=4）、v4_cabinet 348（机柜顶盖 + 非走廊列空白填充 + 背板 / 东端板）、v4_screen 154、v4_grille 86、machine_fe_port 1、item_input_port 1、item_output_port 1；其余 1,112 格全是自由格（ignored=true：188 列走廊整列 940 格 + y=4 顶部空域 172 格）。"),
            Map.entry("manual.transistor_computer.l8",
                    "合成（都在 Create 机械合成台，不可镜像）：终端控制器 = 3×3 图案 SCS / PHP / MAM（S=v4_screen、C=铜板、P=control_pcb、H=v4_cabinet_brick、M=电子管、A=精密构件）→ 1 个；6 种模块方块各出 4 个。"),
            Map.entry("manual.transistor_computer.l9",
                    "CPU 柜：SES / PCP / SES（S=铁板、E=电子管、P=control_pcb、C=铜板）→ 4；存储柜：SCS / PRP / SCS（S=铁板、C=铜板、P=control_pcb、R=红石粉）→ 4。"),
            Map.entry("manual.transistor_computer.l10",
                    "磁带机：SBS / ECE / SBS（S=铁板、B=黄铜板、E=电子管、C=铜板）→ 4；电源柜：SCS / CWC / SCS（S=铁板、C=铜板、W=createaddition:copper_wire 铜线）→ 4。"),
            Map.entry("manual.transistor_computer.l11",
                    "读卡机：SRS / PCP / SRS（S=铁板、R=红石粉、P=control_pcb、C=铜板）→ 4；冷却风扇：SPS / ACA / SPS（S=铁板、P=螺旋桨、A=安山合金、C=铜板）→ 4。"),
            Map.entry("manual.transistor_computer.l12",
                    "程序卡：空白打孔卡 blank_punch_card = 纸 + 红石粉 + 铜锭（无序）→ 4 张；废打孔卡 spent_punch_card ×4（无序）→ 纸 ×1。以上 9 条配方全用 P0 起步材料，不锁研究。"),
            Map.entry("manual.transistor_computer.l13",
                    "蓝图：随包带「晶体管计算机蓝图.nbt」（32×5×15 异形单柜阵，1,288 结构格，含三个标准端口与控制器）。用 Create 蓝图桌或蓝图炮摆放；重启游戏后客户端会自动把它拷进实例 schematics/ 目录。粘贴前先清出 32×5×15 场地（无地板无屋顶，自由格不写进蓝图可留空）；朝向由蓝图里控制器的 FACING 决定。"),
            Map.entry("manual.transistor_computer.l14",
                    "交互与自由格：空手右键终端控制器，未成型会在聊天栏报结构状态；已成型打开研究终端界面。潜行右键只报状态、不开界面；手持 Create 扳手右键也报状态 / 缺几格。拆掉任意结构格就停运；拆控制器会把内部 2 格清单（空白卡 / 废卡）吐到世界里。除 1,288 个结构格外，其余 1,112 个自由格 ignored=true 不校验（188 列走廊 / 凹口 / 门洞列 y=0..4 整列留空，加 y=4 顶部空域 172 格），可放任意方块、可当走道 / 广场 / 房间。"),
            Map.entry("manual.transistor_computer.l15",
                    "护目镜：戴 Create 护目镜看控制器——结构状态（成型时显示 CPU / 存储 / 电源 / 冷却列数）、FE 缓冲 x/y、温度 x/y °C、正在研究的节点与进度（或空闲）、研究队列 n/N、磁带预读列数与倍率、停机故障（缺卡 / 缺电 / 过热）。"),
            Map.entry("manual.transistor_computer.l16",
                    "单柜图鉴：CPU 凹形柜 5 宽×5 深×4 高（y=0..2 模块 5×5 缺南侧 3×3 凹口，48 格 + y=3 v4_cabinet 凹形顶盖 16 格，2 列/台）；存储 L 形柜 5×4×4（y=0..2 模块缺东南 2×2 角，48 格 + y=3 顶盖 16 格，2 列/台）；磁带 / 电源 I 形柜 5×2×4（18 格模块芯 + 12 格端帽 + y=3 顶盖 10 格，1 列/台）；读卡机 I 形柜 5×2×4（30 格 + y=3 顶盖 10 格，1 列但不计入主机）；屏墙侧翼 5 / 4 宽×2 深×4 高（3 高屏面 + y=3 v4_grille 顶帽）；主控塔 10×2×5。列口径：1 标准列 = 24 格，单柜列数 = round(模块格数 / 24)。"),
            Map.entry("manual.transistor_computer.l17",
                    "取消扩展机柜：本版不再扫描核心左右扩展列，也没有扩展槽；主机规格固定为阵内单柜列数——CPU 8 列（4 台 CPU 凹形柜 ×2）、存储 4 列（2 台存储 L 形柜 ×2）、电源 3 列（3 台电源 I 形柜 ×1）、冷却风扇 12 组（全部在 y=4 风扇层：柜顶 10 组 + 主控塔顶冠 2 组）、磁带 3 列（3 台磁带 I 形柜 ×1）。"),
            Map.entry("manual.transistor_computer.l18",
                    "公式口径：CPU 倍率 = 0.5 + 0.25 × CPU 列（8 列 → ×2.50）；程序带预读 = 1 + 0.10 × 磁带列（3 列 → ×1.30），总速度 ×2.50 × ×1.30 = ×3.25；队列 = 2 × 存储列 = 8 槽；FE 上限 = 8,000 × 电源列 = 24,000 FE；散热上限 = 55 + 10 × 风扇组 = 175 °C。"),
            Map.entry("manual.transistor_computer.l19",
                    "默认主机（固定）= 8 CPU / 4 存储 / 3 电源 / 12 冷却 / 3 磁带：研究速度 ×3.25、队列 8 槽、FE 上限 24,000、散热上限 175 °C；rank6 运行温度目标 40 + 6×6×(0.5 + 8/4) = 130 °C ≤ 175 °C（不过热），CPU 负载 100%。FE 只能从 (0,1,7) 的 FE 口进（只进不出），外部供电 1,200 FE/s；空闲温度 40 °C。"),
            Map.entry("manual.transistor_computer.l20",
                    "起点「基础计算」：主机首次成型并且 FE 缓冲里确实有电（只可能来自 FE 口）就自动完成，聊天栏提示一次「基础计算 已完成：研究终端已就绪」。未成型时研究不推进。"),
            Map.entry("manual.research_system.l1",
                    "研究科技树共 63 个节点：起点 1 个 + 可研究 62 个，分 7 条分支（起点 / 化工与电解 / 冶金与材料 / 硅片前道 / 掩模与光刻 / 后道封装 / 气体化工）。进度按世界共享：换一台主机、多人游戏都读同一份已完成列表与队列。 第 1 天也可以先用木质研究桌打开同一棵树（×0.50 / 1 槽 / 免电），进度世界共享。"),
            Map.entry("manual.research_system.l2",
                    "界面是 420×236 的自绘面板：顶栏（标题 / 副标题 / FE 与温度 / 关闭键 ×）、左上树画布、右上节点详情、右中研究队列、右下状态、左下日志。"),
            Map.entry("manual.research_system.l3",
                    "树画布：左键点选节点；按住拖动平移；滚轮缩放（0.3×–1.8×，默认 0.85 聚焦选中节点）；鼠标悬停显示节点名 · 阶段 · 状态，以及成本（卡 · FE · 秒）。节点 84×18，列距 96、行距 24。"),
            Map.entry("manual.research_system.l4",
                    "画布左上 6 个阶段页签：全部 / P0 / P1 / P2 / P3 / P4，点了只显示该阶段节点。画布右下 4 个缩放键：「-」「+」「全」（全览适配）「聚」（聚焦选中节点）。"),
            Map.entry("manual.research_system.l5",
                    "右上详情：节点名 / 状态、副题、阶段 · 分支 · r 档位、说明（最多两行）、前置、成本（卡 + FE + 基准秒）、样件 ×1 与解锁配方条数；底部按钮随状态变化：已完成 / 研究中 % / 停机：原因 / 移出队列 / 加入研究队列 / 锁定 · 缺前置。"),
            Map.entry("manual.research_system.l6",
                    "右中研究队列：每页 4 行，标题行显示研究队列、页码 x/y 与 n/N 槽；点 ▲▼ 小按钮或在队列面板上滚滚轮翻页。第 1 行是队首（显示进度或停机原因），其余行是等待。点已入队但非队首的节点可移出队列（队首已扣卡不能移出）。"),
            Map.entry("manual.research_system.l7",
                    "右下状态：FE 储能 x/y（带条）、卡槽 n 空白 · n 废卡（带条）、温度 x/y °C（带条，超过上限变红）、故障码 [缺卡][缺电][过热]；左下日志：入队被拒原因 / 停机原因 / 正在研究的节点与进度 / 就绪可研究节点数，以及一行操作提示。"),
            Map.entry("manual.research_system.l8",
                    "研究流程：合空白打孔卡（纸 + 红石粉 + 铜锭 → 4）→ 从物品输入口 (15,0,14) 经读卡机送进主机 0 号卡槽（只收空白卡）→ 在界面里选节点、点「加入研究队列」→ 队首开始：一次性扣掉该节点的空白卡，按 CPU 速度推进、按进度线性扣 FE → 完成后节点变已完成，并吐出等量废打孔卡。"),
            Map.entry("manual.research_system.l9",
                    "卡片：空白卡与废卡各 64 张上限。输入口只插空白卡，输出口只抽废卡；4 张废卡无序合成回 1 张纸。空白卡不够时队首停机「缺卡」；扣卡后即使移出队列也不退。"),
            Map.entry("manual.research_system.l10",
                    "成本按节点档位 rank 1–6 分六档：空白卡 4 / 6 / 8 / 10 / 12 / 16 张；FE 4,000 / 6,000 / 8,000 / 12,000 / 16,000 / 24,000；基准秒 45 / 60 / 75 / 90 / 120 / 150。有效时长 = 基准秒 ÷ 速度倍率（默认 8 CPU + 3 磁带 → ×3.25，rank1 约 13.8 秒）；FE 按进度线性扣，不是开始时一次扣。"),
            Map.entry("manual.research_system.l11",
                    "停机故障三种：缺卡（空白卡不足）、缺电（外部供电关且 FE ≤ 0.5，或运行中 FE 不够）、过热（温度超过散热上限）。缺电 / 过热会保留进度，恢复后从原进度继续；界面与护目镜都会显示当前故障。"),
            Map.entry("manual.research_system.l12",
                    "散热上限 = 55 + 10 × 冷却风扇组（默认 12 组 → 175 °C）；运行温度目标 = 40 + 6 × rank × (0.5 + CPU / 4)，空闲温度 40 °C。过热恢复带回差：温度要降到 ≤ 上限 − 5 °C，且当前配置的运行温度目标本身 ≤ 上限，才会恢复；目标超过上限就一直停机，直到加冷却。"),
            Map.entry("manual.research_system.l13",
                    "速度与负载：研究速度倍率 = 0.5 + 0.25 × CPU 柜列（默认 8 → ×2.50）；磁带列每列再 +10% 预读（默认 3 列 → ×1.30，最多 8 列 ×1.80），与 CPU 倍率相乘 → 默认总速度 ×3.25。CPU 负载 = min(100, 30 + 12 × rank + 4 × (CPU − 1))%，空闲 8%。"),
            Map.entry("manual.research_system.l14",
                    "默认配置（固定，无扩展机柜）：8 CPU / 4 存储 / 3 电源 / 12 冷却 / 3 磁带列 → 速度 ×3.25、队列 8 槽、FE 上限 24,000、散热上限 175 °C；外部供电 1,200 FE/s。阵内单柜怎么搭见「晶体管计算机」页。"),
            Map.entry("manual.research_system.l15",
                    "队列槽位 = max(1, 2 × 存储柜列)：默认 4 列 → 8 槽（规格上限 10 列 → 20 槽；队列面板 4 行一页，靠翻页看后面）。前置未完成或队列满时入队会被拒、不扣卡；新世界自带起点节点「基础计算」已完成。"),
            Map.entry("manual.research_system.l16",
                    "起点「基础计算」：主机首次成型并接入 FE 后自动完成（聊天栏提示一次），它是所有分支的前置；之后从 7 条分支里挑节点排进队列。"),
            Map.entry("manual.research_system.l17",
                    "主链 1 · 化工与电解：化学工程（解锁化学池 4 条工艺）与电解（氯碱、电解水、铜电解精炼、电解钕）是 P0 起步节点；化学工程 → 分选摇床；化学工程 → 清洗站；电解 → 切片/划片机、抛光机。"),
            Map.entry("manual.research_system.l18",
                    "主链 2 · 冶金与材料：电弧冶金（电弧炉）→ 区域熔炼炉（+ 电解）与直拉单晶炉（+ 区域熔炼炉）→ 高温炉；电解 + 化学工程 → 磁场取向压机。掩模与光刻：电弧冶金 + 电解 → 电子束直写站。"),
            Map.entry("manual.research_system.l19",
                    "主链 3 · 硅片前道：化学工程 + 电解 → 涂胶站 → 显影站 → 检测站 → 贴膜站；高温炉 + 显影 + 电解 → 刻蚀站 → 去胶站（+ 抛光机）→ 10μm 制程 → 6μm（+ 溅射镀膜站）→ 3μm → 1μm。"),
            Map.entry("manual.research_system.l20",
                    "主链 4 · 后道封装：切片/划片机 + 电解 → 贴片机 → 键合机 → 塑封机（+ 化学工程、电解）→ 测试机。气体化工：电解 + 化学工程 → 深冷空分塔；电弧冶金 → 蒸汽重整炉；臭氧发生器 / 气体混配器（电解）；合成氨塔（电弧 + 电解 + 重整）、气相沉积炉（区域熔炼炉）。"),
            Map.entry("manual.research_system.l21",
                    "解锁范围：只有 unit_operations 专有配方（工位 / 化学池 / 气体机器 / 电解 / 光刻 / 磁压机 / 分选）和 53 条合成配方（44 条中控台 / 终端机械合成 + 9 条芯片应用）受研究锁定；原版、Create、创想附加以及不在树里的起步配方（如晶体管计算机 9 条、空白卡）不锁。 当前门禁 373 条 = 320 专有配方 + 44 中控台 / 终端 + 9 芯片应用。已知近似 / 按设计接受：C-09 两条 v5s 头部件出 1、C-10 v5s_cbe 成本偏低、C-11 v5s 母排单位成本偏高、C-12 光刻机 12 条 craft_litho_* 沿用旧输出名且 control_panel 不入树、C-13 注释口径、C-14 reticle_10um 双路径、G-15 SiH4 净式、G-16 FE 按刻取整与应力口径、F-07~F-13 芯片链近似、O-08/O-10/O-11/O-12/O-13/O-14 冶金与配方近似；对应手册 / JEI / 节点说明均已标注。"),
            Map.entry("manual.research_system.l22",
                    "研究进度进服就同步到客户端（登录 / 重生 / 换维度补发，完成或重置后广播）；JEI 里锁定的配方底部显示「需研究：节点名（前置：…）」，仍可查看配方内容。测试命令：/unitoperations research unlock <node>（解锁节点）、reset（重置进度）、status（查看状态）；unlock / reset 需 OP。"),
            // ── 1980 年代小型机（2026-12-27 追加；lang 优先，这里是中文兜底）──
            Map.entry("gui.unit_operations.manual.machine.minicomputer",
                    "1980 年代小型机 5×5×4"),
            Map.entry("manual.minicomputer.l1",
                    "1980 年代小型机是 5×5×4 的第二代研究计算机（x 0..4 西→东、y 0..3 下→上、z 0..4 北/背→南/前）：52 格结构 + 48 格必需空气，共 100 格；整机正面朝南。它接同一个 420×236 研究终端界面和同一份世界共享研究进度，比 32×5×15 晶体管主机小得多；是前期基础线路（电解 / 电弧冶金 / 化学工程）的终点设备：固定规格、无扩展机柜、不吃芯片。"),
            Map.entry("manual.minicomputer.l2",
                    "控制器是终端控制器 minicomputer_terminal，在 (2,1,4) 朝南。三个端口位置固定：FE 口 machine_fe_port 在 (0,1,0) 朝西；物品输入口 item_input_port 在 (2,0,4) 朝南；物品输出口 item_output_port 在 (1,0,4) 朝西。"),
            Map.entry("manual.minicomputer.l3",
                    "朝向：整机朝向 = 控制器的 FACING（放下时正面朝玩家）。6 种模块（处理器板 / 内存柜 / 磁带机 / 电源 / 冷却风扇 / 读卡机）都要求正面朝南（放反不成型）；复用的 v4_cabinet_brick 不约束朝向；v4_screen 控制屏朝南、随整机旋转转向（放下时正面朝玩家，蓝图 / 虚影写入旋转后的朝向；为兼容旧存档，成型校验对屏面四向都容忍）。端口朝向也必须对：FE 朝西、输入朝南、输出朝西。"),
            Map.entry("manual.minicomputer.l4",
                    "后排机柜 z=0..1（x0..4，y=0..3）：模块格数与固定主机列数一一对应 —— x1 的 z=1 整列内存柜 4、x0 的 z=1 整列电源 4、x3 的 z=1 的 y=2..3 磁带机 2、x2 跨 z=0..1 处理器板 8、x4 跨 z=0..1 冷却风扇 8；z=0 是砖柜背板（x0 的 y=0/2、x1 的 y=0..2、x3 的 y=0..2），顶层 y=3 只保留处理器 / 风扇两列（x2 C、x4 F），x0/x1/x3 留空成阶梯背板；z=1 的 x3 下两格（y=0..1）留空。这两处腾出的 5 格挪到底层 z=2 的砖柜桥；FE 口 (0,1,0) 替换 z=0 的一格砖柜。"),
            Map.entry("manual.minicomputer.l5",
                    "一体连通：底层 z=2 的 y=0 是一整排 5 格砖柜 v4_cabinet_brick（VVVVV，x=0..4），把后排机柜 z=0..1 与前排终端台 z=3..4 连成同一座整体（52 个非空气格 6 邻接全连通）。其余必需空气：z=2 的 y=1..3；y=2..3 的 z=3..4 两列；y=3 的 z=0 的 x0/x1/x3；z=1 的 x3 的 y=0..1 —— 这些空格不能填方块，否则不成型。"),
            Map.entry("manual.minicomputer.l6",
                    "前排终端台 z=3..4：z=3 的 y=0 是 .RRV.（x1-2 读卡机、x3 柜体）、y=1 是 .VVV.；z=4 的 y=0 是 .OIV.（x1 物品输出口、x2 物品输入口、x3 柜体）、y=1 是 .XQX.（x1/x3 控制屏 v4_screen、x2 控制器终端）。"),
            Map.entry("manual.minicomputer.l7",
                    "整机用料（52 格）：终端控制器 1、处理器板 8、内存柜 4、磁带机 2、电源 4、冷却风扇 8、读卡机 2、v4_cabinet_brick 18、v4_screen 2、machine_fe_port 1、item_input_port 1、item_output_port 1。"),
            Map.entry("manual.minicomputer.l8",
                    "合成：终端控制器与 6 种模块都在 Create 机械合成台（create:mechanical_crafting，不可镜像）合成，材料全部来自前期基础线路：铁板 / 铜板 / 黄铜板 / 铜线 / 电子管 / control_pcb / 螺旋桨 / 安山合金 / 红石粉 + 电解铜（电解池）+ 冶金硅锭 / 石墨粉（电弧炉）+ 酚醛树脂（化学池）；终端控制器出 1 个，6 种模块各出 4 个（共 7 条 craft_minicomputer_* 配方），不含任何芯片。"),
            Map.entry("manual.minicomputer.l9",
                    "这 7 条配方不在研究树门禁表里（树现有 41 个节点）；但原料本身受前三个基础节点门禁约束：电解铜要「电解」（粗铜浸出 → 电解精炼）、冶金硅锭与石墨粉要「电弧冶金」、酚醛树脂要「化学工程」（煤焦油 → 苯 / 甲醇 → 苯酚 / 甲醛 → 酚醛树脂）—— 所以小型机正好是前期基础线路（电解池 + 电弧炉 + 化学池）的终点设备，不依赖芯片线。"),
            Map.entry("manual.minicomputer.l10",
                    "配方图案：终端 SCS/PHP/MXM（S=v4_screen、C=铜板、P=control_pcb、H=v4_cabinet_brick、M=电子管、X=冶金硅锭，出 1）；处理器板 SES/CXC/SES（S=铁板、E=电子管、C=电解铜、X=冶金硅锭，出 4）；内存柜 SPS/RXR/SCS（S=铁板、P=control_pcb、R=红石粉、X=冶金硅锭、C=电解铜，出 4）。"),
            Map.entry("manual.minicomputer.l11",
                    "其余模块：磁带机 SBS/CXC/SNS（S=铁板、B=黄铜板、C=铜板、X=电解铜、N=酚醛树脂，出 4）；电源 SCS/WXW/SCS（S=铁板、C=铜板、W=createaddition:copper_wire、X=石墨粉，出 4）；冷却风扇 SPS/AXA/SPS（S=铁板、P=螺旋桨、A=安山合金、X=电解铜，出 4）；读卡机 SRS/PXP/SNS（S=铁板、R=红石粉、P=control_pcb、X=冶金硅锭、N=酚醛树脂，出 4）。"),
            Map.entry("manual.minicomputer.l12",
                    "蓝图：随包带「小型机蓝图.nbt」（5×5×4 核心，52 格，含三个标准端口与控制器）。用 Create 蓝图桌或蓝图炮摆放；重启游戏后客户端会自动把它拷进实例 schematics/ 目录。"),
            Map.entry("manual.minicomputer.l13",
                    "固定主机规格（无扩展机柜）：CPU 8 / 存储 4 / 电源 4 / 冷却 8 / 磁带 2。速度 = 0.5 + 0.25×8 = ×2.5，再乘磁带预读 2 列 ×1.2 = ×3.0；队列 8 槽；FE 上限 32,000；散热上限 55 + 10×8 = 135 °C。"),
            Map.entry("manual.minicomputer.l14",
                    "与 32×5×15 晶体管主机默认（×3.25 / 8 槽 / 24,000 FE / 175 °C）对比：速度 ×3.0 略低、队列同为 8 槽、FE 32,000 更高、散热 135 °C 更低；最高 rank6 运行温度目标 40 + 6×6×(0.5 + 8/4) = 130 °C ≤ 135 °C（不过热），CPU 负载 100%。没有扩展机柜，列数固定。"),
            Map.entry("manual.minicomputer.l15",
                    "交互：空手右键控制器，未成型报缺格、成型打开同一个 420×236 研究终端界面（可与晶体管主机混用，进度世界共享）；潜行右键或 Create 扳手只报状态。FE 只从 (0,1,0) 进；空白打孔卡从 (2,0,4) 进、废卡从 (1,0,4) 出；拆控制器掉出 2 格清单。"),
            Map.entry("manual.minicomputer.l16",
                    "护目镜：戴 Create 护目镜看控制器 —— 结构状态（成型时显示固定 8/4/4/8 列）、FE 缓冲 x/y、温度 x/y °C、正在研究的节点与进度（或空闲）、研究队列 n/8、速度倍率与停机故障（缺卡 / 缺电 / 过热）。首次成型并接入 FE 时起点「基础计算」照旧自动完成并提示一次。"),
            // ── 计算设备新架构 v6 + 后期维护（2026-12-28 追加）──────────────────
            Map.entry("gui.unit_operations.manual.machine.computer_architecture",
                    "计算设备新架构 v6 · 后期维护"),
            Map.entry("manual.computer_architecture.l1",
                    "计算设备新架构 v6 采用「同终端 id 双模式」：晶体管终端 transistor_computer_terminal（T2）与小型机终端 minicomputer_terminal（T1）方块 id 不变。放下终端先做旧结构哨兵检查（5 个紧邻格全命中才走旧版固定多方块）；否则进入网络模式 —— 邻接簇 + 数据线 + 电源柜 W 供电；旧多方块、旧蓝图、旧存档照旧可用。"),
            Map.entry("manual.computer_architecture.l2",
                    "6 种统一单格机柜（每格 1 台，任意位置 / 朝向，紧贴即自动并入邻接簇）：computer_cabinet_cpu 计算柜（CPU 列 +1；100 W；独立维护单元）、computer_cabinet_storage 存储柜（队列槽 +2；60 W）、computer_cabinet_psu 电源柜（已接电时供电 600 W；不计功耗；只进不出 FE）、computer_cabinet_fan 散热柜（散热上限 +10 °C；40 W）、computer_cabinet_tape 磁带柜（程序带预读 +10%/柜；30 W）、computer_card_reader 读卡柜（唯一物品进出口，空白卡进 / 废卡出；20 W）。终端自身功耗 50 W。旧 12 个模块方块保留为旧版结构件，不参与新计数。"),
            Map.entry("manual.computer_architecture.l3",
                    "邻接簇与数据线：终端 / 柜机 / 数据接线柱（unit_operations:data_connector，6 向表面贴装小接线柱）任意两者 6 邻接即自动成边；接线柱之间用 data_cable 连接 Links（连接表存于模组 SavedData，每维一份）：手持右键接线柱 A 选起点 → 右键 B 连线（耗 1 根，≤32 格、每柱 ≤6 条、单组件 ≤512 节点、不可重复；起点顺延至 B 以便连续拉线）；对已连两柱再右键断开并返还 1 根；空手或持数据线潜行右键接线柱断开该柱全部并返还；空手右键接线柱查看链接。方块事件 / 爆炸 / 活塞拆接线柱会清理 Links 并掉落数据线。从终端 BFS：组件恰好 1 台终端 → 柜机归它；≥2 台 → 线缆冲突红字、柜机不计；0 台 → 未接入不计。未加载区块冻结上次快照。"),
            Map.entry("manual.computer_architecture.l4",
                    "供电单元（PSU / W 口径）：每台「已接电」电源柜 = 600 W；已接电 = 近 5 秒（100 tick）有外部 FE 入库（FE 线 / 发电机 / 能量端口 / 创想附加接线器 + FE 线等）。总供电 = 已接电电源柜数 × 600；总功耗 = 终端 50 + 计算 100×n + 存储 60×n + 散热 40×n + 磁带 30×n + 读卡 20×n。总功耗 ≤ 总供电 → 满速；0 < 总供电 < 总功耗 → 按比例降速（速度 × 总供电/总功耗，进度不冻结）；总供电 0 → 停机冻结「电源柜未接电」，进度保留。旧「FE 上限 = max(2,000, 8,000×PSU)」「有效 CPU = min(CPU, 4×PSU)」仅旧固定模式保留，网络模式废除；节点原 FE 成本仍作为研究能耗从电源柜内部 FE 缓冲扣除。"),
            Map.entry("manual.computer_architecture.l5",
                    "公式：基础速度 = (0.5 + 0.25×CPU) × (1 + 0.10×磁带)，再乘供电倍率（≤1）与维护预警倍率；队列 = max(1, 2×存储)；运行目标温 = 40 + 6×rank×(0.5 + CPU/4)；散热上限 = 55 + 10×散热；rank6 需散热柜 = ceil((3 + 9×CPU)/10)。硬性底线：≥1 计算柜、≥1 存储柜、≥1 电源柜、≥1 散热柜（磁带 / 读卡可选）；缺任一项 → 停机冻结、红字列出缺什么、进度与队列保留。过热仍走原回差停机。"),
            Map.entry("manual.computer_architecture.l6",
                    "终端档位（上限）：T1 小型机终端 8/4/4/8/2（读卡柜 ≤4）；T2 晶体管终端 12/10/10/12/8（读卡柜 ≤8）。验证：旧配置 8/4/3/12/3+读卡 = 1,680 W ≤ 3×600=1,800 W；T1 满配 8/4/4/8/2+读卡 = 1,490 W ≤ 2,400 W；T2 满配 12/10/10/12/8+读卡 = 2,590 W ≤ 6,000 W（满速只需 ≥5 台 3,000 W）；最省蓝图 310 W ≤ 600 W。超过档位上限的多余柜机不计入也不计功耗。"),
            Map.entry("manual.computer_architecture.l7",
                    "后期维护总览：维护单元 = 计算柜（只 computer_cabinet_cpu；其它 5 种柜机没有寿命 / 灯 / 更换）。每个计算柜寿命 0..100% 存 BE NBT：晶体管计算柜（T2）满载寿命 3 小时（10,800 s），小型机计算柜（T1）10 小时（36,000 s）。只有研究真正推进时才按「时间 × 负载%」磨损，停机 / 待机不磨损。寿命 <30% 黄灯 + 黄字预警 + 整机速度 ×0.9（只乘一次不叠加）；寿命 = 0 红灯失效、该柜不计 CPU；全部计算柜失效 → 停机冻结「计算柜寿命耗尽」，进度与队列保留。"),
            Map.entry("manual.computer_architecture.l8",
                    "维护物品与配方：晶体管计算柜（T2）每柜更换消耗 4 个机械动力的电子管（create:electron_tube），无需额外模组物品；maintenance_kit 保养套件 = 滤布×1 + 纸×2（无序 → 1），小型机计算柜每柜更换消耗 1 个保养套件。旧版固定模式同样折算：晶体管主机 4 个 CPU 计算单元（每单元 2 列，失效扣 2 列、每单元 4 电子管）；小型机 8 块处理器板（每块 1 列、每块 1 保养套件）。"),
            Map.entry("manual.computer_architecture.l9",
                    "维护操作：手持机械动力电子管 / 保养套件右键计算柜 → 单柜更换（只消耗该柜所需）；右键终端 → 一键更换组件内全部磨损计算柜（旧固定模式更换全部折算单元）。空手右键计算柜（已接入终端时）或点研究终端界面顶栏「维护」按钮 → 打开维护 / 更换界面：逐柜列出位置编号、寿命条与百分比、指示灯（绿 / 黄 / 红）、所需维护物品与数量、背包持有数，提供「更换」与「全部更换」；缺件红字提示。换新只回满该柜寿命，不重置研究进度、队列与已投入材料。"),
            Map.entry("manual.computer_architecture.l10",
                    "计算柜外部指示灯：方块态 light = 0 绿（正常）/ 1 黄（低寿命预警 <30%）/ 2 红（失效，需要更换）。灯在模型正面右上方凸出小灯（三套模型 computer_cabinet_cpu / _light1 / _light2），由 BE 以 UPDATE_CLIENTS 单独更新（不触发邻居级联）；护目镜与终端界面也显示各计算柜寿命汇总（黄灯数 / 红柜数）。"),
            Map.entry("manual.computer_architecture.l11",
                    "旧版固定模式兼容：晶体管终端哨兵 = 下方 item_input_port + 上 / 北 v4_screen + 东 / 西 v4_screen（或 v4_cabinet_brick）；小型机终端哨兵 = 下方 item_input_port + 北 v4_cabinet_brick + 东 / 西 v4_screen（按终端朝向旋转）。全部命中 → 走旧 32×5×15 / 5×5×4 成型校验、旧蓝图、旧固定列数与旧 FE 上限，旧机维护按折算单元磨损；不命中 → 网络模式，不执行旧 2,400 格扫描。"),
            Map.entry("manual.computer_architecture.l12",
                    "新增两张蓝图（随包自动安装到 schematics/）：小型机房-最省蓝图.nbt = 3×1×3 共 7 格（T1 终端 + 计算 1 / 存储 1 / 电源 1 / 散热 2 / 读卡 1），全 6 邻接紧贴成一簇、无接线柱无线、310 W ≤ 600 W；晶体管机房-拉线分散蓝图.nbt = 54×1×5 共 72 格（T2 终端 + 53 柜 12/10/10/12/8+读卡 + 18 个 data_connector 数据接线柱，写 facing）。蓝图不含 Links：放置后需手持 data_cable 在相邻接线柱之间补齐 17 根数据线。旧 2 套蓝图保留不变。"),
            Map.entry("manual.computer_architecture.l13",
                    "交互与护目镜：右键终端（网络模式即使缺柜 / 未接电也打开研究界面，红字报缺项与停机理据；旧模式照旧）；潜行右键终端 / 机柜 / 接线器报状态摘要；Create 扳手右键只报状态不旋转；潜行右键机柜 / 终端强制下一 tick 重扫。护目镜：终端显示已用 / 总供电 W、供电倍率、柜机计数、邻接簇格数、接线柱 / 链接 / 终端数、电源柜接电台数与外部输入 FE/s、黄灯 / 红柜数、温度与当前研究；机柜显示角色、寿命与灯色、归属终端 / 未接入。多终端共享同一份研究进度时按「最小坐标就绪终端」驱动（驱动租约），防双倍推进与重复扣 FE。"),
            Map.entry("manual.computer_architecture.l14",
                    "FE 隔离：只有 computer_cabinet_psu 注册「只进不出」FE 能力；只有 computer_card_reader 注册物品输入 / 输出（代理归属终端的空白卡 / 废卡槽）；终端、其它 5 种柜机与数据接线柱零能力。data_cable 是普通物品、不带 FE；创想附加 FE 电线不作为数据线。数据接线柱不注册任何 FE 能力：贴着电源柜也不会变成电源柜的 FE 口，外部 FE 只经方块自身端口进出。数据接线柱无模式可切；剪断数据线不使用扳手（使用空手潜行右键）。"),

            // ── 2026-12-28 木质研究桌（第 22 页，12 个模块）──────────────────
            Map.entry("gui.unit_operations.manual.machine.research_desk", "木质研究桌"),
            Map.entry("manual.research_desk.l1",
                    "木质研究桌（research_desk）是第 1 天就能造的单方块研究终端：朴素全方块工作台（16³ 单元素、四面抽屉 + 台面细节贴图），打开和晶体管主机 / 小型机同一份全屏研究树；进度世界共享，换主机不丢。"),
            Map.entry("manual.research_desk.l2",
                    "合成（原版工作台 3×3，零研究零门禁）：3 木板（任意 #minecraft:planks）+ 书 + 2 木棍 → 1 研究桌。第 1 天原版材料即可：约 4 木板 + 3 甘蔗 + 1 皮革；第一研的 4 张空白卡 = 纸 + 红石 + 铜锭 → 4。"),
            Map.entry("manual.research_desk.l3",
                    "规则：全部 62 个可研节点都能研（rank 1–6）；速度 ×0.50（rank1 45 s → 90 s，rank6 150 s → 300 s）；队列只有 1 槽（一次一项、手动推进）；不加研究节点、不加门禁（研究树仍 63 节点 / 373 门禁）。"),
            Map.entry("manual.research_desk.l4",
                    "空白卡：不存桌面，直接扣「最近使用这张桌子的玩家」背包里的空白卡（按节点 rank 4 / 6 / 8 / 10 / 12 / 16 张），完成时把等量废卡放回该玩家背包（背包满时掉落在桌旁）。缺卡时停机冻结，补卡后自动续研。"),
            Map.entry("manual.research_desk.l5",
                    "电与热：免 FE、免过热（温度恒 40 °C、不检查缺电）；桌面上只有「缺卡」一种停机原因（前置未完成 / 队列满仍照旧拒绝入队）。"),
            Map.entry("manual.research_desk.l6",
                    "界面：全屏木质主题（深胡桃木板平铺背景 + 木牌卡片 + 黄铜边 + 羊皮纸字），参考终末地 / 戴森球计划：顶栏（RESEARCH DESK / 手写推演 · 世界共享 / 速度 ×0.50 / 队列 n/1 / 持有卡 / 免电 · 免过热）、全屏可拖动缩放科技树（7 条泳道 × 前置深度列，节点带物品图标）、右侧详情 / 队列 / 状态、底部日志。"),
            Map.entry("manual.research_desk.l7",
                    "交互：空手右键开界面；潜行右键聊天栏报状态；Create 扳手右键只报状态不旋转；戴工程师护目镜只读（研究状态 / 队列 / 持有卡 / 缺卡）。"),
            Map.entry("manual.research_desk.l8",
                    "三层终端对比：研究桌 = 单方块 1×1×1 · ×0.50 · 1 槽 · 免电免过热 · 扣背包卡；1980 年代小型机 = 5×5×4 / ×3.0 / 8 槽 / 32,000 FE；晶体管主机 = 32×5×15 / ×3.25 / 8 槽 / 24,000 FE / 175 °C。研究桌为起步终端，不替代主机。"),
            Map.entry("manual.research_desk.l9",
                    "共享进度与驱动租约：研究桌与主机 / 小型机读写同一份世界 ResearchSavedData（done + queue）。多宿主并存时计算终端（晶体管 / 小型机）优先驱动，没有就绪终端时才由研究桌驱动——不会双倍推进或重复扣费；在桌上排队的任务可由主机继续推进，反之亦然。"),
            Map.entry("manual.research_desk.l10",
                    "第 1 天路线：造桌 → 首研 leaching_vat（4 卡 / 90 s）放行浸出槽中控台 + 10 条酸 / 碱浸 → 再点 electrolysis、arc_smelting（各 4 卡 / 90 s）；配合 P0 零门禁的水浸 / 硫酸 / 石墨线，机器造出后即可运行。"),
            Map.entry("manual.research_desk.l11",
                    "与前期 P0 放行：浸出槽中控台与水浸锡石 / 硼砂、电解水 / 氯碱、岩盐溶水 / SO2 / SO3 / 硫酸 / 煤焦油 / 石墨粉共 11 条已零研究放行；研究桌可在第 1 天解锁后续节点，无需等待主机。"),
            Map.entry("manual.research_desk.l12",
                    "拆解与兼容：研究桌自掉 1 个（无内部物品、无 FE 端口、不接应力、无蓝图、无 BER）；拆掉后队列与进度留在世界共享存档里，换任意研究终端继续。"),

            // ── 2026-12-28 终局材料与奇观（第 23 页，9 个模块）────────────────
            Map.entry("gui.unit_operations.manual.machine.endgame_materials", "终局材料与奇观"),
            Map.entry("manual.endgame_materials.l1",
                    "终局材料与奇观是 P4 的 6 台奇观机器与一条完整材料链：碳化硅 / 特种钢 / 复合配料（真空电弧炉 + Create 粉碎 / 搅拌 + 车床）→ 复合压坯（磁压机，硬质相复合粉×2）→ 烧结坯（真空烧结炉，复合压坯×2）→ 人工基岩（超固态物质聚合场，烧结坯×2 + 液态下界合金 1000 mB + 氩气 1000 mB）→ 人工下界之星（分子重组仪，掺钕激光玻璃棒 + 钨锭×2 + 氢 / 氩）→ 虚空星馏分 / 虚空息馏分 / 虚空釜残（虚空蒸馏塔）→ 基岩合金锭（基岩合金熔铸炉，人工基岩×2 + 人工下界之星×1 + 虚空星馏分 1000 + 虚空息馏分 1000）→ 基岩合金块（空间压缩工厂）→ 9 件基岩合金装备（基岩合金锻造台，全部含特种钢件）。6 台中控台全部改为 Create 序列装配：以基础总成（machine_base_assembly）为过渡件，起始料为各机特征料（×1）；1 轮 5 步：4 次部署（柜体、显示屏、特征料、控制电路板）+ 1 次压片（loops=1，详见各机器 JEI）。"),
            Map.entry("manual.endgame_materials.l2",
                    "新物品 15 件（基础 6 件 + 加码包 9 件）：碳化钨（真空烧结炉：钨粉×2 + 石墨粉×2 → ×2，200 刻 · 24,000 FE · 高温）、稀土晶粒细化剂（化学池：氧化镧 + 氧化铈 → ×8，100 刻）、硬质相复合粉（真空烧结炉：复合配料×2 → ×2，200 刻 · 24,000 FE · 高温）、人工基岩（方块）、掺钕激光玻璃棒（直拉单晶炉：氧化钕 + 熔融石英×2 → ×1，400 刻 · 25,600 FE）、人工下界之星（分子重组仪）。加码包 9 件：碳化硅（真空电弧炉：石英块×2 + 石墨粉×2 → ×2，200 刻 · 24,000 FE · 64 SU · 高温）、碳化硅晶须（Create 粉碎碳化硅 → ×2，200 刻）、特种钢锭（真空电弧炉：高纯铁锭×4 + 铬锭×1 + 钨粉×1 + 石墨粉×1 → ×2，240 刻 · 36,000 FE · 64 SU · 高温）、特种钢坯（真空烧结炉：特种钢锭×1 → ×1，200 刻 · 16,000 FE · 48 SU · 高温）、特种钢件（车床：特种钢坯×1 + 冷却液 250 mB → ×2，100 刻 · 6,000 FE · 32 SU）、特种钢粘结相粉（Create 粉碎特种钢锭 → ×1，200 刻）、复合配料（Create 搅拌：碳化钨×2 + 碳-碳×2 + 碳化硅晶须×1 + 特种钢粘结相粉×1 + 铱锭×1 + 稀土晶粒细化剂×1 → ×2，200 刻）、复合压坯（磁场取向压机：硬质相复合粉×2 → ×1，100 刻 · 最低 16 RPM）、烧结坯（真空烧结炉：复合压坯×2 → ×1，300 刻 · 48,000 FE · 64 SU · 高温）。新流体 5 只（均带桶）：液态下界合金、仿生龙息、虚空星馏分、虚空息馏分、虚空釜残。"),
            Map.entry("manual.endgame_materials.l3",
                    "超固态物质聚合场（9×9×9）：烧结坯×2 + 液态下界合金 1000 mB + 氩气 1000 mB → 人工基岩×2（600 刻 · 240,000 FE · 128 SU · 高温）。分子重组仪（9×9×7）：掺钕激光玻璃棒×1 + 钨锭×2 + 氢 2000 + 氩 1000 → 人工下界之星×1（600 刻 · 480,000 FE · 128 SU · 高温）；点石成金 深板岩×32 + 星馏分 100 + 息馏分 100 → 金锭（240 刻 · 120,000 FE · 96 SU）；铱兜底 深板岩×64 + 星馏分 1000 + 息馏分 1000 → 铱锭（800 刻 · 800,000 FE · 128 SU · 高温，1000 FE/t）。"),
            Map.entry("manual.endgame_materials.l4",
                    "虚空蒸馏塔（7×7×13）：高温段 人工下界之星×1 → 虚空星馏分 2000 mB + 虚空釜残 250 mB（300 刻 · 48,000 FE · 48 SU · 高温）；加热段 仿生龙息 2000 mB → 虚空息馏分 1000 mB + 釜残 1000 mB（100 刻 · 16,000 FE · 32 SU）；原版下界之星 / 龙息瓶走 1/4 应急配方（500+50 mB、250+100 mB 并返还玻璃瓶）。仿生龙息在化学池配制：稀土荧光粉×1 + 萤石粉×2 + 硫粉×1 + 蒸汽 1000 → 仿生龙息 4000 mB（200 刻 · 40 FE/t · 加热）；釜残回炼：釜残 1000 + 蒸汽 1000 → 仿生龙息 500 mB（100 刻 · 20 FE/t · 加热，25% 回收）。双出液由 2 只出液罐（各 4000 mB）按流体种类自动分罐。"),
            Map.entry("manual.endgame_materials.l5",
                    "基岩合金熔铸炉（13×5×6）：熔 远古残骸 / 下界合金碎片 / 下界合金锭 → 液态下界合金 1000 / 1000 / 5000 mB（各 240 刻 · 36,000 FE · 64 SU · 高温）；浸渍熔铸 人工基岩×2 + 人工下界之星×1 + 虚空星馏分 1000 + 虚空息馏分 1000 → 基岩合金锭×2（600 刻 · 300,000 FE · 128 SU · 高温）。空间压缩工厂（11×9×7）：9 基岩合金锭 + 虚空息馏分 100 mB → 基岩合金块（100 刻 · 36,000 FE · 48 SU），反向解压 60 刻 · 12,000 FE · 32 SU；金 / 铁块 9↔1（压块耗息馏分 25 mB）。基岩合金锻造台（9×7×6，纯物品机）：9 件装备全部需基岩合金锭 + 特种钢件（护甲另需能力原料）：剑 2 锭 + 钢件×1、镐 3 锭 + 钢件×1、斧 3 锭 + 钢件×1、锹 1 锭 + 钢件×1、锄 2 锭 + 钢件×1；头盔 5 锭 + 碳化钨 + 钢件×2、胸甲 8 锭 + 铱锭 + 钢件×2、护腿 7 锭 + 碳-碳 + 钢件×2、靴子 4 锭 + 人工基岩 + 钢件×2。"),
            Map.entry("manual.endgame_materials.l6",
                    "基岩合金 9 件装备概览：5 工具（剑 2 锭 / 镐 3 锭 / 斧 3 锭 / 锹 1 锭 / 锄 2 锭，各 + 特种钢件×1）与 4 护甲（头盔 5 锭 + 碳化钨 + 钢件×2 / 胸甲 8 锭 + 铱锭 + 钢件×2 / 护腿 7 锭 + 碳-碳 + 钢件×2 / 靴子 4 锭 + 人工基岩 + 钢件×2），能力随所加原料；均由基岩合金锻造台独产（100–240 刻 · 24,000–96,000 FE · 48–96 SU · 高温）。"),
            Map.entry("manual.endgame_materials.l7",
                    "6 台中控台（machine_console_<机器 id>）改为 Create 序列装配：过渡件 machine_base_assembly，起始料分别为硬质相复合粉 / 掺钕激光玻璃棒 / 稀土荧光粉 / 碳化钨 / 基岩合金锭 / 镍基合金锭（×1）；1 轮 5 步：4 次部署（柜体、显示屏、特征料、控制电路板）+ 1 次压片（loops=1）。6 张蓝图默认随包：超固态物质聚合场 / 分子重组仪 / 虚空蒸馏塔 / 基岩合金熔铸炉 / 空间压缩工厂 / 基岩合金锻造台蓝图.nbt（另有 v6 计算设备 2 张与旧主机 2 张，随包共 49 张）。研究树新增 6 个 P4 rank 6 节点（metal 泳道，前置含 tier_1um，16 卡 · 24,000 FE · 150 s），加码包 9 条新配方已入树门禁（8 条归超固态物质聚合场、特种钢件归基岩合金锻造台），均需放中控台、供 FE 与应力；多液机器通过 2 进液罐 + 2 出液罐（各 4000 mB，按流体种类自动分罐）处理双液配方。"),
            Map.entry("manual.endgame_materials.l8",
                    "旧配方变化：删除 fab_chem_bedrock_alloy（由基岩合金熔铸炉 cast_bedrock_alloy 取代）；删除 fab_craft_bedrock_alloy_block 工作台 3×3 手搓（由空间压缩工厂 9→1 取代）；fab_craft_quantum_control_core、fab_craft_self_check_shield_module 保留配方但门禁从 1μm 制程改归基岩合金锻造台；bedrock_gold_composite 新增归基岩合金锻造台。真空电弧炉新增金属铱还原（贵金属精矿×2 + 氢 2000 → 铱锭，200 刻 · 24,000 FE · 高温）；直拉单晶炉新增拉制掺钕激光玻璃棒。加码包改动：sinter_hard_phase_blend 改为 复合配料×2 → 硬质相复合粉×2（不再要钴锭）；aggregate_artificial_bedrock 改为 烧结坯×2 + 液态下界合金 1000 + 氩气 1000（不再要钴锭）；cast_bedrock_alloy 改为 人工基岩×2 + 人工下界之星×1 + 星馏分 1000 + 息馏分 1000（600 刻 · 300,000 FE · 128 SU）；锻造台 9 件装备各追加特种钢件。"),
            Map.entry("manual.endgame_materials.l9",
                    "6 台机器控制器/端口坐标（正面朝南）：超固态物质聚合场 9×9×9 控制器 (4,0,8)、FE 西 (0,0,0)、应力东 (8,0,0)、气体北 (4,0,0)、液进东 (8,0,2)、物品进 (0,0,8) 出 (8,0,8)；分子重组仪 9×9×7 控制器 (4,0,8)、FE 西 (0,0,3)、应力东 (8,0,3)、气体北 (4,0,0)、液进东 (8,0,5)、物品进 (0,0,8) 出 (8,0,8)；虚空蒸馏塔 7×7×13 控制器 (3,0,6)、FE 东 (6,0,1)、应力北 (3,0,0)、液进西 (0,0,3)、液出东 (6,0,4)、物品进 (0,0,6) 出 (6,0,6)；基岩合金熔铸炉 13×5×6 控制器 (6,0,4)、FE 西 (0,0,2)、应力东 (12,0,1)、液进北 (3,0,0)、液出北 (0,0,0)、物品进 (0,0,4) 出 (12,0,3)；空间压缩工厂 11×9×7 控制器 (5,0,8)、FE 东 (10,0,3)、应力北 (5,0,0)、液进西 (0,0,3)、物品进 (1,0,8) 出 (9,0,8)；基岩合金锻造台 9×7×6 控制器 (4,0,6)、FE 西 (0,0,3)、应力东 (8,0,3)、物品进 (0,0,6) 出 (8,0,6)。"),

            // ── 2026-12-29 火力发电机组（第 24 页，8 个模块）──────────────────
            Map.entry("gui.unit_operations.manual.machine.thermal_power", "火力发电机组 13×9×6"),
            Map.entry("manual.thermal_power.l1",
                    "总览：火力发电机组（thermal_power_unit，13×9×6，P2）是卧式红砖电站（锅炉 + 汽轮机 + 发电机 + 大烟囱），382 非空气 / 320 空气（12 种 v5s_tpu_* 专属件 190 格 + 红砖 188 格 + 中控台 / 物品口 / 液口 / FE 口各 1）。控制器 machine_console_thermal_power_unit 在 (8,1,5) 朝南；它不是 machine_recipe 机器，而是直接烧燃料 + 耗水产 FE，固定并炉倍率 S = 128（无燃烧室拓建）。"),
            Map.entry("manual.thermal_power.l2",
                    "燃料：物品槽只收可烧物品（原版熔炉燃料 stack.getBurnTime(null)，如煤 / 木炭 1600 刻、煤炭块 16000 刻、岩浆桶 20000 刻）；液体燃料罐收有 Create Addition liquid_burning 配方的流体，每次起烧扣 1000 mB（岩浆 20000 刻）。一份燃料总电量 E = round(64000 × (b/1600)^1.2)，b 为燃烧刻（夹到 1–1,000,000）。"),
            Map.entry("manual.thermal_power.l3",
                    "例子（S = 128）：煤 / 木炭 b=1600 → 64,000 FE · 13 刻 · 4923 FE/t · 耗水 200 mB；煤炭块 b=16000 → 1,014,332 FE · 125 刻 · 8115 FE/t · 耗水 2000 mB；岩浆（1000 mB / 岩浆桶）b=20000 → 1,325,782 FE · 162 刻 · 8184 FE/t · 耗水 2500 mB。展示功率 = round(E/d)，实发基数 = floor(E/d)。"),
            Map.entry("manual.thermal_power.l4",
                    "功率：燃烧刻数 d = max(1, round(b/128))；每刻实发 floor(E/d)，余数 E % d 摊到末尾若干刻，全程求和严格等于 E；若 E > 8192 × d（额定输出上限 8192 FE/t），则拉长 d = ceil(E/8192)，总电量 E 不变。"),
            Map.entry("manual.thermal_power.l5",
                    "水耗：起烧时一次扣清 ceil(b/8) mB 水（蓄水罐 4000 mB，只认 minecraft:water）；水不足 → 状态「缺水 NO_WATER」，冻结燃烧进度，不扣料不耗燃料。"),
            Map.entry("manual.thermal_power.l6",
                    "缓冲与输出：内部 FE 缓冲 128,000 FE，只出不进（外部灌电恒 0，不能当电池回灌）；FE 从朝外蓝色 FE 端口 machine_fe_port 输出，每刻最多被抽走 8192 FE/t。端口（正面朝南）：物品进 (4,0,5) 朝南、液体进 (0,0,2) 朝西、FE (12,0,2) 朝东；无应力口、无气体口。"),
            Map.entry("manual.thermal_power.l7",
                    "液体口一个口分两罐：minecraft:water 进水罐，有 createaddition:liquid_burning 配方的流体进液体燃料罐（各 4000 mB）；物品槽只收可燃物。暂停状态（未成型 UNFORMED / 缺燃料 NO_FUEL / 缺水 NO_WATER / 输出缓冲满 OUTPUT_FULL）一律冻结燃烧进度，不清零、不退料。"),
            Map.entry("manual.thermal_power.l8",
                    "状态：空转 IDLE / 运行中 RUNNING / 未成型 UNFORMED / 缺燃料 NO_FUEL / 缺水 NO_WATER / 输出缓冲满 OUTPUT_FULL（中控台 196×190 面板与护目镜显示）；蓝图「火力发电机组蓝图.nbt」。中控台 Create 序列装配：起始 耐火砖柜体×1 → 部署 显示屏 / 石墨电极 / 铁板 / control_pcb → 压片（1 轮 5 步：4 次部署 + 1 次压片，loops=1；过渡件 machine_base_assembly）；研究节点 thermal_power（metal · P2 · rank 3，前置 熔铸炉 + 化学工程 + 有机化工）。")
,
            // ── 2026-12-29 氢氧燃料电池发电机组（第 25 页，8 个模块）────────────────
            Map.entry("gui.unit_operations.manual.machine.fuel_cell_plant", "氢氧燃料电池发电机组 7×3×4"),
            Map.entry("manual.fuel_cell_plant.l1",
                    "总览：氢氧燃料电池发电机组（fuel_cell_plant，7×3×4，P3）是暖瓷满铺底座 + 开放设备的 PEMFC 电站，非空气 46 / 空气 38（y=0 满铺 28 格暖瓷 dz:porcelain×22 + 6 接口 / 中控；y=1 12 格、y=2 6 格，不封顶、dg 0 格）。只吃 H₂ + O₂（2:1 化学计量）产 FE + 副产水，不烧煤油、无烟囱；控制器 machine_console_fuel_cell_plant 在 (3,0,3) 朝南。"),
            Map.entry("manual.fuel_cell_plant.l2",
                    "反应与配平：电堆单元 2 mB H₂ + 1 mB O₂ → 2 mB 水 + 16 FE（8 FE/mB H₂）；每刻 u = min(1,024, FE 余量//16, H₂//2, O₂, 水罐余量//2)；满功率 u=1,024 → H₂ 2,048 mB/t + O₂ 1,024 mB/t → 水 2,048 mB/t + 16,384 FE/t（2× 火电 8,192 FE/t）；停堆态（u=0）不扣气、不产水、不发电、不占应力。"),
            Map.entry("manual.fuel_cell_plant.l3",
                    "储罐与输出：H₂ 罐 32,000 mB（只收 unit_operations:hydrogen）/ O₂ 罐 16,000 mB（只收 unit_operations:oxygen）/ 副产水罐 32,000 mB（只出 minecraft:water）；内部 FE 缓冲 128,000 FE（GeneratorEnergyStorage，只出不进，不能当电池回灌），FE 经朝外蓝色 FE 口 machine_fe_port 输出（每刻最多被抽走 16,384 FE/t）；副产水经 FLUID_OUT 只出不进，可回送电解池闭环（电解 500 水 + 6,400 FE → 500 H₂ + 250 O₂，往返效率 62.5%）。"),
            Map.entry("manual.fuel_cell_plant.l4",
                    "气体口与应力：两个 machine_gas_port 按端口格号区分——GAS_H2 (1,0,0) 朝北 / GAS_O2 (5,0,0) 朝北，各只收对应纯气、只进不出（接错气或混合气拒收）；STRESS 口 (0,0,1) 朝西，256 RPM 满速 = 128 SU（2 RPM = 1 SU，su = clamp(RPM//2, 0, 128)），应力不足即 SU < 128 停堆。"),
            Map.entry("manual.fuel_cell_plant.l5",
                    "端口（正面朝南）：控制器 (3,0,3) 朝南、GAS_H2 (1,0,0) 朝北、GAS_O2 (5,0,0) 朝北、FLUID_OUT (0,0,3) 朝南（只出副产水）、FE (6,0,3) 朝南、STRESS (0,0,1) 朝西。"),
            Map.entry("manual.fuel_cell_plant.l6",
                    "8 态与优先级：未成型 UNFORMED → 缺氢 NO_H2 → 缺氧 NO_O2 → 水满 WATER_FULL → FE 满 FE_FULL → 应力不足 NO_STRESS → 运行中 RUNNING → 满功率 FULL；停堆态冻结进度不吞气，恢复后自动续跑。"),
            Map.entry("manual.fuel_cell_plant.l7",
                    "结构与部件：15 件 v5s_fcp_* 专属件每件只用 1 格（stack / stack_top / humidifier / separator / inverter / h2_tank / o2_tank / cooling_fan / tank_cap / radiator / regulator / exhaust / water_tank / dc_box / compressor）+ 通用件 dz:porcelain×22 / bp / mp / dy；中控台 Create 序列装配：起始 钢柜体×1 → 部署 显示屏 / 石墨电极 / 铁板 / control_pcb → 压片（1 轮 5 步：4 次部署 + 1 次压片，loops=1；过渡件 machine_base_assembly）。"),
            Map.entry("manual.fuel_cell_plant.l8",
                    "面板 / 护目镜 / 蓝图：中控台面板显示 H₂ / O₂ / 水三罐、FE 缓冲与功率、应力 RPM 与 8 态状态灯，护目镜与潜行右键显示状态摘要；蓝图「氢氧燃料电池发电机组蓝图.nbt」；研究节点 fuel_cell_power（gas · P3 · rank 5，12 卡 / 16,000 FE / 120 s，前置 火力发电机组 + 蒸汽重整炉 + 深冷空分塔 + 电解）。"),
            // ── 2026-12-29 太阳能光伏电站（第 26 页，8 个模块）────────────────
            Map.entry("gui.unit_operations.manual.machine.solar_pv_plant", "太阳能光伏电站 9×5×7"),
            Map.entry("manual.solar_pv_plant.l1",
                    "总览：太阳能光伏电站（solar_pv_plant，9×5×7，P3）是四角柱水平平顶光伏棚，非空气 103 / 空气 212（y=0 四角柱脚 4 格、y=1..2 四角支架 8 格、y=3 钢灰承托环 28 格、y=4 薄板 63 格；棚下开放空气 212 格：y=0 59 / y=1 59 / y=2 59 / y=3 35）。只靠太阳发电、零消耗，不烧料、不加水、无应力口；控制器 machine_console_solar_pv_plant 在 (0,0,6) 朝南，FE 口在 (8,0,6) 朝东。"),
            Map.entry("manual.solar_pv_plant.l2",
                    "发电公式：t = dayTime % 24000（0 日出 06:00 · 6000 正午 12:00 · 12000 日落 18:00）；0 ≤ t < 12000 时 P(t) = round(65,536 × sin²(π·t / 12000)) FE/t，夜间为 0。关键点：06:00 → 0、09:00 → 32,768、10:00 → 49,152、11:00 → 61,146、12:00 → 65,536（峰值 = 8× 火电 8,192 / 4× 燃料电池 16,384）、15:00 → 32,768、18:00 → 0。日总 ≈ 393,216,000 FE/日，24h 均摊 16,384 FE/t（= 火电 8,192 的 2×）。"),
            Map.entry("manual.solar_pv_plant.l3",
                    "缓冲与输出：内部只出不进 FE 缓冲 262,144 FE（GeneratorEnergyStorage，不能当电池回灌），FE 经朝外蓝色 FE 口 machine_fe_port (8,0,6) 朝东输出，每刻最多可被抽走 65,536 FE/t（正午满缓冲 4 刻抽空）。"),
            Map.entry("manual.solar_pv_plant.l4",
                    "5 态与优先级：未成型 UNFORMED → 遮挡 OCCLUDED → 夜间 NIGHT → 缓冲满 FE_FULL → 运行中 RUNNING；任一光伏板格正上方同列更高处有非空气方块即判遮挡（须露天）。缓冲满时不注入但面板仍按公式显示当前发电量 P(t)；正午 P = 65,536 仍为运行中并标注「正午峰值」。"),
            Map.entry("manual.solar_pv_plant.l5",
                    "棚下作物加速：成型时每 tick 对棚下 212 格开放区（y=0..3 的布局 AIR 格）每株未成熟作物（CropBlock / StemBlock / NetherWartBlock）以 3/4096 概率追加一次 randomTick（= 16³ 子区块随机刻选取概率的 3 倍）⇒ 棚下作物生长速度 ×2；只要求成型，与遮挡 / 缓冲 / 日夜无关（作物自身仍按光照生长）；未成型不触发。"),
            Map.entry("manual.solar_pv_plant.l6",
                    "端口（正面朝南）：仅 2 个接口——控制器 CONTROLLER (0,0,6) 朝南、FE (8,0,6) 朝东；无物品口、无液体口、无气体口、无应力口。底座四角：(0,0,0)(8,0,0) 为 v5k_deck_porcelain 暖瓷地台。"),
            Map.entry("manual.solar_pv_plant.l7",
                    "结构与部件：3 件 v5s_spv_* 专属件（spv_panel 光伏板·标准段×56 / spv_panel_end 光伏板·汇流端×7 / spv_trestle 高架支架×8）+ 通用件 v5k_deck（钢灰承托环 y=3）×28 / v5k_deck_porcelain（柱脚 y=0）×2；中控台 Create 序列装配：起始 单晶硅锭×1 → 部署 钢柜体 / 显示屏 / 硅片 / control_pcb → 压片（1 轮 5 步：4 次部署 + 1 次压片，loops=1；过渡件 machine_base_assembly）。"),
            Map.entry("manual.solar_pv_plant.l8",
                    "面板 / 护目镜 / 蓝图：中控台专用面板显示当前发电量（FE/t，正午标峰值）、内部电池、时间（24h 制）与 5 态状态灯，护目镜与潜行右键显示状态摘要；蓝图「太阳能光伏电站蓝图.nbt」；研究节点 solar_power（metal · P3 · rank 6，16 卡 / 24,000 FE / 150 s，前置 氢氧燃料电池发电机组 + 直拉单晶炉 + 10μm 制程 + 抛光机，样件 硅片）。")
    );

    /**
     * <b>某条手册文案的中文兜底</b>（没有兜底返回 {@code null}）。
     *
     * <p>ManualScreen 据此决定用 {@code translatable} 还是
     * {@code translatableWithFallback} —— lang 里一旦有这条键，翻译优先。
     *
     * @param key 手册文案键
     * @return 中文兜底；没有返回 {@code null}
     */
    public static String fallbackText(String key) {
        return CHIP_LINE_FALLBACK.get(key);
    }

    /**
     * <b>「机制」页的正文键（2026-10-05 新增）—— 讲混合气。</b>
     *
     * <h2>🔴 为什么放在「机制」这一支</h2>
     * <ul>
     *   <li>用户口径：「<b>教程书一页最多有四个模块</b>」 + 「<b>混合气写进教程就行，
     *       举个例子玩家就能学会</b>」；目的是让玩家<b>明确"这个配方产什么东西"</b>。
     *       混合气是一层<b>机制</b>（不是机器、不是矿物）⇒ 归「机制」入口；</li>
     *   <li>「机制」原来是四个入口里<b>唯一还挂着「（内容待补）」占位文</b>的那一支
     *       ⇒ 填它不挤掉任何已有内容，也不必新增顶层入口（主页那 4 个入口
     *       照旧是 4 个，几何一个像素都不动）；</li>
     *   <li>6 个模块 ⇒ 一屏 4 个、剩下 2 个靠滚动 —— 用户那条规则在这个新页上
     *      当场可见（也是它最直接的验收点）。</li>
     * </ul>
     *
     * <p>🔴 一个键 = <b>一个模块</b>（见 {@link #MAX_MODULES_PER_PAGE} 的说明）。
     * 顺序 = 页面上的先后顺序。改这里等于改页面上模块的先后。
     */
    private static final String[] MECHANICS_GAS = {
            "manual.mechanics.gas.l1", "manual.mechanics.gas.l2", "manual.mechanics.gas.l3",
            "manual.mechanics.gas.l4", "manual.mechanics.gas.l5", "manual.mechanics.gas.l6",
            "manual.mechanics.gas.l7", "manual.mechanics.gas.l8"
    };

    /** 「机制」页有几个模块（自测与滚动上界用）。 */
    public static int mechanicsModuleCount() {
        return MECHANICS_GAS.length;
    }

    /** 「机制」页第 {@code i} 个模块的键（越界立刻抛，别静默给空）。 */
    public static String[] mechanicsContentKeys() {
        return MECHANICS_GAS.clone();
    }

    /**
     * <b>「矿物」页的正文键（2026-11-23 新增）—— 主页入口 0。</b>
     *
     * <h2>🔴 为什么复用内容页几何</h2>
     * 入口 0 原来是一张「（内容待补）」叶子页。矿物资料天然是<b>多模块</b>
     * （总览 / O1 三组 / 稀土 / 岩石 / 倍矿 / 工业岩石 / 矿脉 / 工具标签），
     * 正好套用机器 / 机制页那套「一屏 ≤ 4 个模块 + 上下翻」
     * （{@link #PAGE_MACHINE}）—— <b>不新增第 5 个主页入口</b>，
     * 主页那 4 个格位一个像素都不动。
     *
     * <p>🔴 一个键 = <b>一个模块</b>（见 {@link #MAX_MODULES_PER_PAGE}）；
     * 10 个模块 ⇒ 一屏 4 个、其余靠滚动。顺序 = 页面上的先后顺序。
     * <p>🔴 文案与 2026-11-23 的密度 / worldgen 口径对齐：
     * 12 种 O1 矿名义 1080 块/区块、R1 五种岩石 948 + 碳酸岩 48、
     * 14 条大型矿脉、总账约 2274 块/区块（1.485×）。
     */
    private static final String[] MINERAL_CONTENT_KEYS = {
            "manual.minerals.start1", // 起步（2026-12-28 前期生存：淘洗盘 → 青铜 → 浸出槽 → 湿法线 → 研究桌/主机 → 第一研）
            "manual.minerals.l1",   // 总览 / 读法
            "manual.minerals.l2",   // O1-A 锡石 / 方铅矿 / 萤石 / 硫铁矿
            "manual.minerals.l3",   // O1-B 硼砂 / 磷灰石 / 镍 / 钨锰铁矿
            "manual.minerals.l4",   // O1-C 钛铁矿 / 锰 / 钴 / 辉钼矿
            "manual.minerals.l5",   // 稀土：独居石 / 氟碳铈矿
            "manual.minerals.l6",   // 岩石：R1 五种 + 碳酸岩
            "manual.minerals.l7",   // 精制矿 / 倍矿
            "manual.minerals.l8",   // 工业岩石
            "manual.minerals.l9",   // 矿脉 / 矿省
            "manual.minerals.l10",  // 工具 / 标签
    };

    /** 「矿物」页有几个模块（自测与滚动上界用）。 */
    public static int mineralModuleCount() {
        return MINERAL_CONTENT_KEYS.length;
    }

    /** 「矿物」页全部模块键（自测遍历 / {@code ManualScreen} 取正文用的一份拷贝）。 */
    public static String[] mineralContentKeys() {
        return MINERAL_CONTENT_KEYS.clone();
    }

    /** 有几台机器有内容页。 */
    public static int machinePageCount() {
        return MACHINE_CONTENT_KEYS.length;
    }

    /** 第 {@code machine} 台的正文键（越界立刻抛，别静默给空）。 */
    public static String[] contentKeys(int machine) {
        if (machine < 0 || machine >= MACHINE_CONTENT_KEYS.length) {
            throw new IllegalArgumentException("机器号越界: " + machine);
        }
        return MACHINE_CONTENT_KEYS[machine].clone();
    }

    // ══════════════════════════════════════════════════════════════════
    //  页面种类
    // ══════════════════════════════════════════════════════════════════

    /** 主页：4 个入口，无返回键。 */
    public static final int PAGE_HOME = 0;
    /** 机器列表页：6 台机器（4 行一屏、可滚动）+ 固定页脚（返回主页 / 上一屏 / 下一屏 / 指示）。 */
    public static final int PAGE_MACHINES = 1;
    /** 叶子页（只剩「模组简介」）：一个「返回上一层」+ 占位文。 */
    public static final int PAGE_LEAF = 2;
    /**
     * 内容页：一个「返回上一层」+ 正文视口（模块，一屏最多 4 个）+ 上翻 / 下翻。
     * <p>🔴 2026-10-05 起<b>多支共用这一套几何</b>：机器页（「机器搭建」下）、
     * 「机制」页（讲混合气，见 {@link #MECHANICS_CONTENT_KEYS}）与
     * 「矿物」页（2026-11-23 新增，见 {@link #MINERAL_CONTENT_KEYS}）——
     * 只差标题、正文键表与「返回」的文案（返回列表 / 返回主页）。
     */
    public static final int PAGE_MACHINE = 3;

    public static final int[] PAGE_KINDS = {PAGE_HOME, PAGE_MACHINES, PAGE_LEAF, PAGE_MACHINE};

    // ══════════════════════════════════════════════════════════════════
    //  查询：某页上有哪些矩形
    // ══════════════════════════════════════════════════════════════════

    /**
     * 某页上<b>所有可点热区</b>，每个都是 {@code {x, y, w, h}}。
     * <p>顺序 = 命中优先级。修复后各页两两不相交，顺序已无碍。
     */
    public static int[][] clickableRects(int page) {
        if (page == PAGE_HOME) {
            int[][] r = new int[ROW_YS.length][];
            for (int i = 0; i < ROW_YS.length; i++) {
                r[i] = new int[] {ROW_X, ROW_YS[i], ROW_W, ROW_H};
            }
            return r;
        }
        if (page == PAGE_MACHINES) {
            // 4 个**固定**行槽 + 固定页脚（返回主页 / 上一屏 / 下一屏）。
            // 🔴 行槽位置与滚动量无关 ⇒ 判这 4 个槽 == 判所有滚动状态（同第 41 组的推理）。
            int[][] r = new int[MROW_YS.length + 3][];
            for (int i = 0; i < MROW_YS.length; i++) {
                r[i] = machineListRowRect(i);
            }
            r[MROW_YS.length] = new int[] {LIST_BACK_X, LIST_BACK_Y, LIST_BACK_W, LIST_BACK_H};
            r[MROW_YS.length + 1] = new int[] {MLIST_UP_X, MLIST_UP_Y, MLIST_UP_W, MLIST_UP_H};
            r[MROW_YS.length + 2] =
                    new int[] {MLIST_DOWN_X, MLIST_DOWN_Y, MLIST_DOWN_W, MLIST_DOWN_H};
            return r;
        }
        if (page == PAGE_MACHINE) {
            return new int[][] {
                    {BACK_X, BACK_Y, BACK_W, BACK_H},
                    {SCROLL_UP_X, SCROLL_UP_Y, SCROLL_UP_W, SCROLL_UP_H},
                    {SCROLL_DOWN_X, SCROLL_DOWN_Y, SCROLL_DOWN_W, SCROLL_DOWN_H},
            };
        }
        return new int[][] {{BACK_X, BACK_Y, BACK_W, BACK_H}};
    }

    /** 某页上可点热区的名字（报告 / 失败信息用）。 */
    public static String[] clickableNames(int page) {
        if (page == PAGE_HOME) {
            return new String[] {"入口0/矿物", "入口1/机制", "入口2/模组简介", "入口3/机器搭建"};
        }
        if (page == PAGE_MACHINES) {
            // 🔴 必须与 clickableRects(PAGE_MACHINES) 等长（4 个行槽 + 3 个页脚热区）；
            //    长度对不上 ⇒ 第 30 组会数组越界（它逮到过一次）。
            return new String[] {"列表行槽0", "列表行槽1", "列表行槽2", "列表行槽3",
                    "返回主页", "上一屏", "下一屏"};
        }
        if (page == PAGE_MACHINE) {
            // 🔴 2026-10-05：内容页现在有**两支**（机器页 / 机制页），「返回」的文案
            //    一支一个（返回列表 / 返回主页）⇒ 这里用通用名（只进报告与失败信息）。
            return new String[] {"返回上一层", "上翻一屏", "下翻一屏"};
        }
        return new String[] {"返回上一层"};
    }

    /**
     * 某页上<b>不可点、但会盖住文字（或被热区盖住）的元素框</b>：
     * 居中标题 / 占位文 / 左右下角装饰。热区不许压进这些框。
     */
    public static int[][] occluderRects(int page) {
        int[] title = {TITLE_SAFE_X, TITLE_SAFE_Y, TITLE_SAFE_W, TITLE_SAFE_H};
        int[] brass = {BRASS_X, BRASS_Y, BRASS_W, BRASS_H};
        int[] red = {RED_X, RED_Y, RED_W, RED_H};
        if (page == PAGE_LEAF) {
            int[] ph = {PLACEHOLDER_X, PLACEHOLDER_Y, PLACEHOLDER_W, PLACEHOLDER_H};
            return new int[][] {title, ph, brass, red};
        }
        if (page == PAGE_MACHINE) {
            int[] info = {SCROLL_INFO_X, SCROLL_INFO_Y, SCROLL_INFO_W, SCROLL_INFO_H};
            return new int[][] {title, info, brass, red};
        }
        if (page == PAGE_MACHINES) {
            int[] info = {MLIST_INFO_X, MLIST_INFO_Y, MLIST_INFO_W, MLIST_INFO_H};
            return new int[][] {title, info, brass, red};
        }
        return new int[][] {title, brass, red};
    }

    /** 某页上不可点元素的名称（与 {@link #occluderRects} 一一对应）。 */
    public static String[] occluderNames(int page) {
        if (page == PAGE_LEAF) {
            return new String[] {"居中标题", "占位文", "右下黄铜角标", "左下红标"};
        }
        if (page == PAGE_MACHINE) {
            return new String[] {"居中标题", "滚动指示", "右下黄铜角标", "左下红标"};
        }
        if (page == PAGE_MACHINES) {
            return new String[] {"居中标题", "列表滚动指示", "右下黄铜角标", "左下红标"};
        }
        return new String[] {"居中标题", "右下黄铜角标", "左下红标"};
    }

    // ══════════════════════════════════════════════════════════════════
    //  几何小工具
    // ══════════════════════════════════════════════════════════════════

    /** 两个 {@code {x,y,w,h}} 矩形是否相交（半开区间；只贴边不算）。 */
    public static boolean intersects(int[] a, int[] b) {
        return a[0] < b[0] + b[2] && b[0] < a[0] + a[2]
                && a[1] < b[1] + b[3] && b[1] < a[1] + a[3];
    }

    /** 把矩形四边各外扩 {@code n} 像素（hover 描边会画在热区外一圈）。 */
    public static int[] inflate(int[] r, int n) {
        return new int[] {r[0] - n, r[1] - n, r[2] + 2 * n, r[3] + 2 * n};
    }

    /** 格式化打印一个矩形。 */
    public static String str(int[] r) {
        return "(" + r[0] + "," + r[1] + " " + r[2] + "x" + r[3] + ")";
    }

    // ══════════════════════════════════════════════════════════════════
    //  文字在行框里的竖直居中（2026-10-03 新增）
    // ══════════════════════════════════════════════════════════════════
    //
    //  🔴 为什么把它抽成函数：用户实机报了「每一行的**背景框**与**文字**没对齐」
    //     （`问题图片/2026-10-03_23.51.40.png`）。根因是**底图上的框**由
    //     `工具/gen_manual_home.py` 的 MROW_* 烘焙，而**文字/热区**由本类给 ——
    //     两处各有一份数字（**两本账**）。抽居中函数只能治"文字 vs 热区"那一对；
    //     "背景框 vs 本类"那一对由自测第 42 组**直接读 PNG** 钉住（见该组 javadoc）。
    //
    //  🔴 规矩（改代码的人请照做）：**Screen 里不许再出现 `(h - 8) / 2` 这种算式** ——
    //     一律调 {@link #labelY}。自测第 42 组有一条源码级窄检查盯着这句。

    /** 一行文字的字形高度（原版字体 8px；居中换算要它）。 */
    public static final int GLYPH_H = 8;

    /**
     * <b>把 8px 高的字放在行框竖直居中处的"文字顶端 y"</b>。
     *
     * @param rowTop 行框顶端 y（纹理坐标）
     * @param rowH   行框高
     * @return 交给 {@code drawString} 的 y
     */
    public static int labelY(int rowTop, int rowH) {
        return rowTop + (rowH - GLYPH_H) / 2;
    }

    /** 主页第 {@code index} 个入口的文字顶端 y。 */
    public static int homeRowLabelY(int index) {
        return labelY(ROW_YS[requireIndex(index, ROW_YS.length, "主页行")], ROW_H);
    }

    /** 机器列表页第 {@code index} 行的文字顶端 y。 */
    public static int machineRowLabelY(int index) {
        return labelY(MROW_YS[requireIndex(index, MROW_YS.length, "机器列表行")], MROW_H);
    }

    /** 内容页第 {@code slot} 个行槽的文字顶端 y。 */
    public static int contentLabelY(int slot) {
        return labelY(lineRect(slot)[1], LINE_H);
    }

    /** 「返回」那一行的文字顶端 y（叶子页与机器内容页共用）。 */
    public static int backLabelY() {
        return labelY(BACK_Y, BACK_H);
    }

    // ══════════════════════════════════════════════════════════════════
    //  层级导航（底部返回键走「回上一级」；ESC 走「直接关书」）
    // ══════════════════════════════════════════════════════════════════
    //
    //  🔴 2026-10-06 更正 —— 用户原话（逐字）：「工法手册的 esc 是直接关书，
    //     而不是返回上级，我要这个，而不是现在游戏内的是返回上级」
    //     ⇒ ESC = 关书（{@link #escClosesBook} 恒 true）；
    //       **画出来的底部返回键**才逐层回（{@link #upOneLevel}）。两条路**从此分开**。
    //  🔴 沿革（旧句逐字留此，可核对）：
    //     「🔴 用户口径（2026-10-03）：「手册按 esc 不是回到上一级，而是直接关闭」
    //      ⇒ 非主页按 ESC 回上一级；**只有主页**再按才关。」
    //     —— 上一轮（{@code 交接-20261004-待测试清单-第四批.md}）把用户那句**读反了**
    //      （当成 bug 描述，于是期望被写成"逐层返回、与底部返回键一致"）；
    //      **本轮已推翻**：那句正是期望，代码改成与它一致。
    //     「🔴 「回上一级」**只有这一处实现**：ESC 与画出来的返回按钮都调它
    //      （ManualScreen.goUpOneLevel 只是转发）。」
    //     —— 现在只剩**底部返回键**调它；ESC 不再经过这里。
    //  🔴 为什么放在这个纯类里：Screen 离线加载不了，而这两条都是**纯状态转移**。
    //     抽成纯函数后，自测第 43 组能把**所有** (section, machine) 组合穷举一遍 ——
    //     这比"读源码字符串"那种形式判据强得多（见 mc-judge-fake-green-forms）。

    /** 主页的 section 值（{@code < 0} = 不在任何入口里）。 */
    public static final int HOME_SECTION = -1;

    /**
     * <b>「回上一级」的下一站</b>：机器内容页 → 机器列表；机器列表/其它叶子页 → 主页；主页 → 原地。
     *
     * <p>🔴 <b>2026-10-06 起只被「底部返回键」调用</b>（ESC 改成直接关书，见
     * {@link #escClosesBook}）。沿革（旧句逐字留此，可核对）：本方法曾与 ESC 共用
     * （{@code ManualScreen#keyPressed} 也调它）。
     *
     * @param section 当前入口（{@code -1} = 主页）
     * @param machine 当前机器（{@code -1} = 不在机器页）
     * @return {@code {新 section, 新 machine}}
     */
    public static int[] upOneLevel(int section, int machine) {
        if (machine >= 0) {
            return new int[] {section, -1};
        }
        return new int[] {HOME_SECTION, -1};
    }

    /**
     * <b>此刻按 ESC 允不允许直接把书关掉</b> —— <b>2026-10-06 起恒 {@code true}</b>
     * （用户原话：「工法手册的 esc 是直接关书，而不是返回上级」）。
     *
     * <p>🔴 参数 {@code section} <b>保留但不再参与判断</b>：签名保持稳定，
     * 且「哪一层都关」这件事在这条纯函数上一眼可穷举（自测第 43 组仍逐层验它恒真）。
     *
     * <p>沿革（旧 javadoc 逐字留此，可核对）：「<b>此刻按 ESC 允不允许直接把书关掉</b>
     * —— <b>只有主页允许</b>。非主页时 ESC 应该走 {@link #upOneLevel}，不许关屏
     * （用户报的那个 bug）。」—— 上一轮把用户那句**读反了**（当成 bug 描述）；
     * 本波更正：非主页也不许"回上一级"了，ESC 一律关书。
     *
     * @param section 当前入口（保留；本波起不参与判断）
     * @return 恒 {@code true}
     */
    public static boolean escClosesBook(int section) {
        return true;
    }

    /** 行下标越界一律抛（静默夹取会把「多写一行」藏起来）。 */
    private static int requireIndex(int index, int count, String what) {
        if (index < 0 || index >= count) {
            throw new IllegalArgumentException(what + "下标越界: " + index);
        }
        return index;
    }
}

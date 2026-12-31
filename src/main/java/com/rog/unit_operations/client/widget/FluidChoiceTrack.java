/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client.widget;

/**
 * <b>「滑块选一种流体」面板的纯几何 + 纯配色 + 纯调色板</b> —— 一个
 * <b>零 MC import</b> 的类（工程铁律：能被离线自测验的代码必须与 MC 解耦）。
 *
 * <h2>🔴 它为什么存在（不是"顺手整理"）</h2>
 * 本工程已经栽过两次：
 * <ul>
 *   <li><b>「护目镜假读数」</b>与<b>「总控台客户端不同步」</b> —— 界面画出来的
 *       数字与真值源分叉；</li>
 *   <li><b>「工法手册返回键被第一行吞掉」</b> —— 可点矩形相交，只有肉眼看得出。</li>
 * </ul>
 * 把几何抽到<b>零 MC import</b> 的类里，离线自测就能直接读<b>运行时真正用的那一组数字</b>
 * （先例：{@link com.rog.unit_operations.client.ManualLayout} 的第 30 组判据、
 * 以及它的前身 {@code client/GasSeparatorLayout}）。
 *
 * <h2>🔴🔴 2026-10-06：从「分离器专用」升级成「两套 GUI 共用」</h2>
 * 用户口径：<b>「两套 GUI 共用同一套可扩展组件」</b>。原地有两处面板要做同一件事
 * （分离器选气 / 智能流体管道选液体），所以几何只留<b>这一份</b>：
 * <ul>
 *   <li>{@code client/FluidChoiceScreen} —— 共用的画法 / 点击 / 拖动吸附 / 滚轮 / 翻页；</li>
 *   <li>{@code menu/FluidChoiceTarget} —— 共用的「清单 / 当前项 / 写回」接口；</li>
 *   <li><b>本类</b> —— 共用的几何与调色板。</li>
 * </ul>
 * 🔴 <b>旧类 {@code client/GasSeparatorLayout} 已整条删除</b>（不是留着当别名）：
 * 留一份"别名版"就是第二本账，几何一改总有一边忘。旧名下的每一个常量都在本类里，
 * 名字不变（{@code COL_*} / {@code SLOT_XS} / …），出图脚本与判据改成解析本文件。
 *
 * <h2>🔴 调色板是<b>参数</b>，不是"再写一套"</h2>
 * 分离器沿用既有的<b>奶油 + 暖炭 + 低饱和烧橙</b>一代色（{@link #PALETTE_GAS}）；
 * 智能流体管道用<b>候选 C「铜框深底」</b>（{@link #PALETTE_PIPE}）——
 * 那些色值是 {@code 工具/gen_smart_pipe_filter_preview.py} <b>逐像素从 Create jar
 * 采出来</b>的（见 {@link #PIPE_TITLE_BG} 一族的 javadoc），不是这里另定的。
 * 两套色<b>不许混用</b>：屏幕拿到的是一整个 {@link Palette} 实例。
 *
 * <h2>🔴 可扩展性（N 种流体，不是写死 4）</h2>
 * 用户原话：旋转填料床的界面<b>也必须有可拓展性</b>。落成三件事：
 * <ol>
 *   <li><b>可见格恒 4 个</b>（{@link #SLOT_COUNT}）—— <b>0 几何改动</b>。
 *       轨道硬约束 {@code 2×SLOT_PAD + N×w + (N−1)×2 ≤ TRACK_W} 在 N=4 时 w=34
 *       <b>正好用满、零余量</b>；再挤就会掉到"中文名字根本读不出来"的字号
 *       （N=5 时 5 字/34px ≈ 3.8px/字，远低于 MC 中文可读下限 ~8px）。</li>
 *   <li><b>翻页</b>（{@link #pageCount(int)} / {@link #pageOfIndex(int, int)} /
 *       {@link #indexAt(int, int, int)}）—— 正是 Create 自己 {@code SelectionScrollInput}
 *       的做法，也跟分离器已有的机械手感同源。</li>
 *   <li><b>页指示</b>：左右小箭头 + 页点（{@link #pagerLeftRect()} /
 *       {@link #pagerRightRect()} / {@link #pageDotRect(int, int)}）——
 *       <b>只有一页时整条不画</b>（{@link #pagerVisible(int)}）⇒
 *       现有 4 档气的那块面板外观与升级前逐像素相同。</li>
 * </ol>
 * 🔴 <b>页号不是第二份状态</b>：它由"当前选中项的下标"<b>推导</b>出来
 * （{@link #pageOfIndex(int, int)}）⇒ 与"本工程忌两本账"同口径，
 * 也不存在"页号与选中项不一致"这种不可能状态。
 *
 * <h2>🔴 档位名的"压到 4 字"落在哪</h2>
 * 中文名太长才是真正的瓶颈（5 个汉字 = 45px &gt; 34px 格宽）。本类只提供
 * <b>几何侧的兜底</b>：{@link #fitScale(int, int)} 把放不下的名字按比例缩小
 * （屏幕用 {@code pose().scale}）。真正"压到 4 字"（冷却液 / 硫酸铜 / 氯化钠 /
 * 氢氧化钠）是<b>文案</b>的事，住在 {@code lang} 的
 * {@code gui.unit_operations.fluid_short.*} 键里，由 {@code FluidChoiceScreen} 取。
 * 两条合起来：短名让字号尽量不下探，兜底保证再长也不出格。
 *
 * <p><b>坐标系</b>：全部是<b>面板局部</b>坐标（原点 = 面板左上角，单位 = GUI 像素）。
 * 屏幕加 {@code leftPos/topPos} 即得屏幕坐标；离线出图脚本
 * {@code 工具/gen_separator_ui_preview.py} 与 {@code 工具/gen_smart_pipe_filter_preview.py}
 * 直接<b>解析本文件</b>取数字（所以图与实现同源，不会各画一套）。
 */
public final class FluidChoiceTrack {

    /** 工具类，不许实例化。 */
    private FluidChoiceTrack() {
    }

    // ══════════════════════════════════════════════════════════════════
    //  面板整体
    // ══════════════════════════════════════════════════════════════════

    /** 面板宽（GUI 像素）。原版箱子面板也是 176 ⇒ 竖屏也放得下。 */
    public static final int PANEL_W = 176;

    /** 面板高。 */
    public static final int PANEL_H = 126;

    /** 左右内边距（正文区 = 14..162，宽 148）。 */
    public static final int PAD = 14;

    /** 外描边厚度。 */
    public static final int EDGE = 2;

    /** 标题带宽。 */
    public static final int TITLE_H = 18;

    /** 标题文字位置。 */
    public static final int TITLE_X = 12;
    public static final int TITLE_Y = 5;

    // ══════════════════════════════════════════════════════════════════
    //  正文区各行的 y（全部为字面量，供离线脚本直接解析）
    // ══════════════════════════════════════════════════════════════════

    /** 标签行（「要分出的气体」/「要过滤的液体」）的 y。 */
    public static final int LABEL_Y = 24;

    /** 滑块凹槽。 */
    public static final int TRACK_X = 14;
    public static final int TRACK_Y = 38;
    public static final int TRACK_W = 148;
    public static final int TRACK_H = 24;

    /** 档位格相对凹槽的内缩（上 / 下 / 左 / 右一致）。 */
    public static final int SLOT_PAD = 3;

    /** 档位格尺寸 —— 148 = 2*3 内缩 + 4*34 格 + 3*2 缝（N=4 时零余量）。 */
    public static final int SLOT_W = 34;
    public static final int SLOT_H = 18;

    /**
     * <b>各档位格左缘的 x（字面量，不写算式）</b> —— 4 格：17 / 53 / 89 / 125，
     * 末格右缘 159，凹槽右缘内侧 159 ⇒ 左右各留 3px，对称。
     * <p>🔴 写成数组而不是算式，是为了让离线出图脚本<b>直接读这组数字</b>，
     * 不必在 python 里再实现一遍 java 的算术（两套算术迟早分叉）。
     * <p>🔴 <b>分页之后这组数字恒不变</b>：一页永远只画 {@link #SLOT_COUNT} 格，
     * 每格恒 34px。"第 5 种流体"不会把它挤小 —— 只会多出一页。
     */
    public static final int[] SLOT_XS = {17, 53, 89, 125};

    /** 档位格上缘 y。 */
    public static final int SLOT_Y = 41;

    /**
     * <b>一页可见的档位数</b>（= {@link #SLOT_XS} 的长度）。
     * <p>🔴 它是"可见"的格数，不是"一共有几种"。总数由调用方给（{@code n}）。
     */
    public static final int SLOT_COUNT = 4;

    /**
     * <b>吸附刻度</b>：每格中心下方的一小段竖线（宽 {@value #SNAP_TICK_W}、高
     * {@value #SNAP_TICK_H}），画在凹槽下沿 —— 它就是"机械手感"里那个"咔哒到位"的
     * <b>视觉锚点</b>（没有音效，全靠它 + 高亮块移动表达"吸附到格了"）。
     */
    public static final int SNAP_TICK_W = 2;
    public static final int SNAP_TICK_H = 4;

    /**
     * <b>拖动中的"将要吸附到哪一格"虚框</b>相对档位格的<b>内缩</b>像素。
     * 🔴 拖动时当前选中格仍是实心高亮（松手前不算数），指针附近的目标格画
     * {@link #ghostRect(int)} 的<b>虚线框</b> ⇒ 玩家看得出"松手会落到这里"。
     */
    public static final int GHOST_INSET = 2;

    /** 「当前选中」读数框（含左侧色片）。 */
    public static final int CURRENT_X = 14;
    public static final int CURRENT_Y = 72;
    public static final int CURRENT_W = 148;
    public static final int CURRENT_H = 18;

    /** 读数框里左侧色片的宽。 */
    public static final int SWATCH_W = 18;

    /** 底部提示文字区。 */
    public static final int HINT_X = 14;
    public static final int HINT_Y = 96;
    public static final int HINT_W = 88;
    public static final int HINT_H = 10;

    /** 「关闭」按钮。 */
    public static final int CLOSE_X = 110;
    public static final int CLOSE_Y = 96;
    public static final int CLOSE_W = 52;
    public static final int CLOSE_H = 16;

    // ── 翻页器（凹槽下沿与读数框之间那条 63..70 的空白带）──────────────────

    /** 翻页器所在的 y 与高（凹槽下缘 62 ⇒ 读数框上缘 72 之间，不压任何东西）。 */
    public static final int PAGER_Y = 63;
    public static final int PAGER_H = 7;

    /** 左右小箭头的宽（正方形按钮）与左缘 x。 */
    public static final int PAGER_ARROW_W = 7;
    public static final int PAGER_LEFT_X = 70;
    public static final int PAGER_RIGHT_X = 99;

    /** 页点：方点边长与点间距。 */
    public static final int PAGER_DOT = 3;
    public static final int PAGER_DOT_GAP = 3;

    /** 页点的上缘 y（在 {@link #PAGER_Y} 那条带里居中）。 */
    public static final int PAGER_DOT_Y = 65;

    /** 左右箭头之间那条带的宽（页点最多用到这么宽）。 */
    public static final int PAGER_BAND_W = PAGER_RIGHT_X - (PAGER_LEFT_X + PAGER_ARROW_W);

    // ══════════════════════════════════════════════════════════════════
    //  配色 A：分离器（奶油 + 暖炭 + 低饱和烧橙）—— 与 ManualScreen / 机床同源
    // ══════════════════════════════════════════════════════════════════
    //
    //  🔴 这二十二个常量<b>逐个沿用</b>旧 GasSeparatorLayout 的值（一个字节没改）——
    //     所以分离器这块面板升级成"共用组件"之后外观逐像素不变。
    //  🔴 #E75B12（旧荧光橙）在本工程是禁用色，本类一个字节都不含它。

    /** 面板主面 —— 奶油搪瓷底。 */
    public static final int COL_PANEL_FACE = 0xFFE6E1D3;
    /** 面板内的搪瓷高光（左上内线，1px）。 */
    public static final int COL_PANEL_HI = 0xFFF2EEE3;
    /** 面板外描边 —— 暖炭（不是纯黑）。 */
    public static final int COL_PANEL_EDGE = 0xFF26231F;
    /** 标题带底。 */
    public static final int COL_TITLE_BG = 0xFF3A3631;
    /** 标题带上的字 —— 纸白。 */
    public static final int COL_TITLE_TEXT = 0xFFF2EEE3;
    /** 正文文字 —— 暖炭。 */
    public static final int COL_LABEL = 0xFF26231F;
    /** 提示文字 —— 暖炭浅一档。 */
    public static final int COL_HINT = 0xFF4A453E;
    /** 凹槽底 —— 暖钢暗档。 */
    public static final int COL_GROOVE = 0xFFBDB6A3;
    /** 凹槽上内阴影（1px）。 */
    public static final int COL_GROOVE_SHADOW = 0xFFA29A86;
    /** 未选中档位格。 */
    public static final int COL_SLOT = 0xFFD5CFBE;
    /** 未选中档位格描边 —— 暖钢最深档。 */
    public static final int COL_SLOT_EDGE = 0xFF7C7768;
    /** 选中高亮 —— 低饱和烧橙。 */
    public static final int COL_SELECT = 0xFFC4602A;
    /** 选中高亮的描边 —— 烧橙暗档。 */
    public static final int COL_SELECT_EDGE = 0xFF96481E;
    /** 选中格上的字 —— 纸白。 */
    public static final int COL_SELECT_TEXT = 0xFFF2EEE3;
    /** 吸附刻度线（凹槽下沿）—— 暖钢最深档。 */
    public static final int COL_TICK = 0xFF7C7768;
    /** 拖动时"将要吸附到哪一格"的虚框描边 —— 烧橙暗档（与选中同族、一虚一实）。 */
    public static final int COL_GHOST_EDGE = 0xFF96481E;
    /** 拖动中指示<b>指针位置</b>的圆钮底 —— 暖炭。 */
    public static final int COL_DRAG_KNOB = 0xFF26231F;
    /** 指针圆钮的内点 —— 纸白（在暖炭钮上看得见）。 */
    public static final int COL_DRAG_KNOB_DOT = 0xFFF2EEE3;
    /** 「关闭」按钮底。 */
    public static final int COL_BTN = 0xFFD5CFBE;
    /** 「关闭」按钮描边。 */
    public static final int COL_BTN_EDGE = 0xFF26231F;
    /** 「关闭」按钮上的字。 */
    public static final int COL_BTN_TEXT = 0xFF26231F;
    /** 「当前选中」读数框底。 */
    public static final int COL_CURRENT_BG = 0xFFF2EEE3;
    /** 「当前选中」读数框描边。 */
    public static final int COL_CURRENT_EDGE = 0xFF4A453E;
    /** 深冷空分塔「放掉」整行 / 按钮底（深炭）。 */
    public static final int COL_DISCARD = 0xFF4A453E;
    /** 「放掉」描边（= 面板外描边暖炭）。 */
    public static final int COL_DISCARD_EDGE = 0xFF26231F;
    /** 「放掉」上的字（纸白）。 */
    public static final int COL_DISCARD_TEXT = 0xFFF2EEE3;
    /** 翻页箭头 / 未选中的页点 —— 暖钢最深档（与刻度同色）。 */
    public static final int COL_PAGER = 0xFF7C7768;
    /** 当前页的页点 —— 低饱和烧橙（与选中格同色）。 */
    public static final int COL_PAGER_ON = 0xFFC4602A;
    /** 分离器没有铜框（{@code 0} = 不画）—— 与 {@link #PIPE_FRAME_W} 对照。 */
    public static final int GAS_FRAME_W = 0;

    // ══════════════════════════════════════════════════════════════════
    //  配色 B：智能流体管道过滤菜单 —— 候选 C「铜框深底」（用户 2026-10-06 拍板）
    // ══════════════════════════════════════════════════════════════════
    //
    //  🔴 每一个色值都来自 工具/gen_smart_pipe_filter_preview.py 的取样结果 ——
    //     那条脚本**逐像素**从 Create 1.21.1-6.0.10 的
    //     block/pipes.png（铜管）/ copper_casing.png（铜机壳）/
    //     copper/copper_tiles.png（铜瓦）/ smart_pipe_1.png（智能管道本体）里采样，
    //     并对每个锚点打印 PASS/FAIL。这里是<b>那一次的采样结果</b>，
    //     由 工具/check_smart_pipe_filter.py 复算并逐值比对（注入即红）。
    //  🔴 候选 C 的定义（脚本 build_schemes 的 C 分支）：
    //       面板面 = casing（铜机壳灰）· 面板边 / 标题带 / 凹槽 / 各种描边 = maroon（深栗）
    //       档位格 = light（亮铜）· 选中 = marker（智能管道那颗黄标）· 3px 铜框 = mid
    //     下面这二十来个常量是它的**逐字段落点**。

    /** 外描边 / 所有描边 —— 深栗（取自 copper_tiles.png / encased_pipe.png 的暗档）。 */
    public static final int PIPE_PANEL_EDGE = 0xFF5B2924;
    /** 面板主面 —— 铜机壳灰（copper_casing.png 的中性灰）。 */
    public static final int PIPE_PANEL_FACE = 0xFF4B4948;
    /** 面板内高光 —— 铜机壳灰 × 白 18%（脚本的 mix，非另定色）。 */
    public static final int PIPE_PANEL_HI = 0xFF6B6A69;
    /** 标题带底 —— 深栗。 */
    public static final int PIPE_TITLE_BG = 0xFF5B2924;
    /** 标题带上的字 —— 智能管道那颗黄标（marker）。 */
    public static final int PIPE_TITLE_TEXT = 0xFFF7CB6C;
    /** 正文文字 —— 纸白（在铜机壳灰上 WCAG 7.72:1）。 */
    public static final int PIPE_LABEL = 0xFFF2EEE3;
    /** 提示文字 —— 纸白。 */
    public static final int PIPE_HINT = 0xFFF2EEE3;
    /** 凹槽底 —— 深栗。 */
    public static final int PIPE_GROOVE = 0xFF5B2924;
    /** 凹槽上内阴影 —— 铜机壳灰。 */
    public static final int PIPE_GROOVE_SHADOW = 0xFF4B4948;
    /** 未选中档位格 —— 亮铜（pipes.png 的 80 分位）。 */
    public static final int PIPE_SLOT = 0xFFD67B5B;
    /** 未选中档位格描边 —— 深栗。 */
    public static final int PIPE_SLOT_EDGE = 0xFF5B2924;
    /** 未选中格上的字 —— 深栗（亮铜底上 3.83:1）。 */
    public static final int PIPE_SLOT_TEXT = 0xFF5B2924;
    /** 选中高亮 —— 智能管道的黄标。 */
    public static final int PIPE_SELECT = 0xFFF7CB6C;
    /** 选中高亮的描边 —— 深栗。 */
    public static final int PIPE_SELECT_EDGE = 0xFF5B2924;
    /** 选中格上的字 —— 深栗（黄底上 7.67:1）。 */
    public static final int PIPE_SELECT_TEXT = 0xFF5B2924;
    /** 吸附刻度线 —— 铜中档。 */
    public static final int PIPE_TICK = 0xFFC26B4C;
    /** 拖动虚框描边 —— 深栗。 */
    public static final int PIPE_GHOST_EDGE = 0xFF5B2924;
    /** 指针钮底 —— 深栗。 */
    public static final int PIPE_DRAG_KNOB = 0xFF5B2924;
    /**
     * 指针钮的内点 —— 黄标（marker）。
     * <p>🔸 <b>与预览脚本的一处刻意分叉（如实记）</b>：候选 C 的脚本分支里那颗点
     * 用的是 {@code btn_text}（深栗）—— 而钮底也是深栗 ⇒ <b>实机上根本看不见</b>。
     * 实装改成黄标，既看得见、又与"选中"同色族。出图脚本已同步改成读本常量。
     */
    public static final int PIPE_DRAG_KNOB_DOT = 0xFFF7CB6C;
    /** 「关闭」按钮底 —— 铜中档。 */
    public static final int PIPE_BTN = 0xFFC26B4C;
    /** 「关闭」按钮描边 —— 深栗。 */
    public static final int PIPE_BTN_EDGE = 0xFF5B2924;
    /** 「关闭」按钮上的字 —— 深栗。 */
    public static final int PIPE_BTN_TEXT = 0xFF5B2924;
    /** 「当前选中」读数框底 —— 铜中档。 */
    public static final int PIPE_CURRENT_BG = 0xFFC26B4C;
    /** 「当前选中」读数框描边 —— 深栗。 */
    public static final int PIPE_CURRENT_EDGE = 0xFF5B2924;
    /** 读数框上的字 —— 深栗。 */
    public static final int PIPE_CURRENT_TEXT = 0xFF5B2924;
    /** 翻页箭头 / 未选中的页点 —— 亮铜（在铜机壳灰面板上看得清）。 */
    public static final int PIPE_PAGER = 0xFFD67B5B;
    /** 当前页的页点 —— 黄标。 */
    public static final int PIPE_PAGER_ON = 0xFFF7CB6C;
    /** 铜框厚度（候选 C 的"铜框深底"就是这个 3px 厚框）。 */
    public static final int PIPE_FRAME_W = 3;
    /** 铜框色 —— 铜中档。 */
    public static final int PIPE_FRAME = 0xFFC26B4C;

    // ══════════════════════════════════════════════════════════════════
    //  调色板（屏幕参数化的那一件）
    // ══════════════════════════════════════════════════════════════════

    /**
     * <b>一整套面板配色</b>（两套面板各自持有一个实例，互不混用）。
     *
     * <p>字段名与旧 {@code GasSeparatorLayout.COL_*} 一一对应；新增
     * {@link #slotText}（未选中格上的字色）、{@link #currentText}（读数框上的字色）、
     * {@link #pager} / {@link #pagerOn}（翻页器）与 {@link #frameW} / {@link #frame}
     * （铜框）—— 旧版把前三者<b>写死在屏幕里</b>（未选中格恒用 {@code COL_LABEL}、
     * 读数框恒用 {@code COL_LABEL}、没有翻页器），参数化之后才能"一套画法、两套色"。
     *
     * <h3>🔴🔴 2026-10-06 事故与订正：本记录第一个字段从 {@code edge} 改名成 {@code edgeColor}</h3>
     * <b>沿革（第一次的写法，逐字留）</b>：本记录的第一个字段<b>原来就叫 {@code edge}</b>
     * （{@code int edge, int panelFace, ...}）。
     * <p><b>出过什么事</b>：本类有一个<b>同名的几何常量</b> {@link #EDGE}（= 外描边<b>厚度</b> 2px）。
     * 屏幕侧从旧实现搬过来时写成了
     * <pre>int edge = p.edge();   // ← 想取厚度，实际取到的是**颜色** 0xFF26231F</pre>
     * 于是这个int（一个负的巨大值）被当成 x/y/宽/高参与面板底色那一次填充
     * ⇒ 那一块矩形被撑到<b>整个屏幕</b>（就是 2026-10-06 实机截图里那块整屏米色），
     * 而按 {@link #EDGE} 定位的<b>标题带</b>被推到屏幕外 ⇒ 标题的纸白字直接落在米色面上、
     * 几乎看不见。
     * <p><b>怎么改的</b>：把字段名改成 {@code edgeColor}（与 {@link #EDGE} 再无字面重合），
     * 让"颜色当厚度用"这种写法<b>编译期就不过</b>，而不是等实机截图。
     * <p>⚠️ 位置参数构造不受改名影响（{@link #PALETTE_GAS} / {@link #PALETTE_PIPE} 都是
     * 位置传参，一个字节没动）；判据见 {@code dev/UnitOperationsSelfTest} 第 82 组与
     * {@code 工具/check_gas_separator.py} 的 P 组。
     */
    public record Palette(
            int edgeColor, int panelFace, int panelHi, int titleBg, int titleText,
            int label, int hint, int groove, int grooveShadow,
            int slot, int slotEdge, int slotText,
            int select, int selectEdge, int selectText,
            int tick, int ghostEdge, int dragKnob, int dragKnobDot,
            int btn, int btnEdge, int btnText,
            int currentBg, int currentEdge, int currentText,
            int pager, int pagerOn, int frameW, int frame) {
    }

    /** 分离器那一套（奶油 + 暖炭 + 烧橙）。 */
    public static final Palette PALETTE_GAS = new Palette(
            COL_PANEL_EDGE, COL_PANEL_FACE, COL_PANEL_HI, COL_TITLE_BG, COL_TITLE_TEXT,
            COL_LABEL, COL_HINT, COL_GROOVE, COL_GROOVE_SHADOW,
            COL_SLOT, COL_SLOT_EDGE, COL_LABEL,
            COL_SELECT, COL_SELECT_EDGE, COL_SELECT_TEXT,
            COL_TICK, COL_GHOST_EDGE, COL_DRAG_KNOB, COL_DRAG_KNOB_DOT,
            COL_BTN, COL_BTN_EDGE, COL_BTN_TEXT,
            COL_CURRENT_BG, COL_CURRENT_EDGE, COL_LABEL,
            COL_PAGER, COL_PAGER_ON, GAS_FRAME_W, COL_PANEL_EDGE);

    /** 智能流体管道那一套（候选 C「铜框深底」）。 */
    public static final Palette PALETTE_PIPE = new Palette(
            PIPE_PANEL_EDGE, PIPE_PANEL_FACE, PIPE_PANEL_HI, PIPE_TITLE_BG, PIPE_TITLE_TEXT,
            PIPE_LABEL, PIPE_HINT, PIPE_GROOVE, PIPE_GROOVE_SHADOW,
            PIPE_SLOT, PIPE_SLOT_EDGE, PIPE_SLOT_TEXT,
            PIPE_SELECT, PIPE_SELECT_EDGE, PIPE_SELECT_TEXT,
            PIPE_TICK, PIPE_GHOST_EDGE, PIPE_DRAG_KNOB, PIPE_DRAG_KNOB_DOT,
            PIPE_BTN, PIPE_BTN_EDGE, PIPE_BTN_TEXT,
            PIPE_CURRENT_BG, PIPE_CURRENT_EDGE, PIPE_CURRENT_TEXT,
            PIPE_PAGER, PIPE_PAGER_ON, PIPE_FRAME_W, PIPE_FRAME);

    // ══════════════════════════════════════════════════════════════════
    //  分页（纯函数；页号由"当前选中项"推导，不是第二份状态）
    // ══════════════════════════════════════════════════════════════════

    /**
     * <b>一共几页</b>。
     *
     * @param n 可选流体的种数（{@code <= 0} ⇒ 按 1 页算，画出来是空面板而不是崩）
     * @return 页数（恒 &ge; 1）
     */
    public static int pageCount(int n) {
        if (n <= 0) {
            return 1;
        }
        return (n + SLOT_COUNT - 1) / SLOT_COUNT;
    }

    /**
     * <b>下标落在第几页</b>（0 起）。
     *
     * <p>🔴 <b>页号是推导出来的</b>，不是屏幕自己记的一个字段 —— 这样就不可能出现
     * "页号与选中项对不上"那种状态（本工程忌两本账）。
     *
     * @param index 选中项下标（可越界，自动夹到合法页）
     * @param n     可选流体的种数
     * @return 页号（0 .. {@link #pageCount(int)}−1）
     */
    public static int pageOfIndex(int index, int n) {
        int pages = pageCount(n);
        int page = index < 0 ? 0 : index / SLOT_COUNT;
        if (page >= pages) {
            return pages - 1;
        }
        return page;
    }

    /**
     * <b>页 + 格 → 全局下标</b>（该格在这一页上没有对应流体 ⇒ −1）。
     *
     * @param page       页号（会自动夹进合法范围）
     * @param slotOnPage 格号（0 .. {@link #SLOT_COUNT}−1）
     * @param n          可选流体的种数
     * @return 全局下标；该格为空 ⇒ −1
     */
    public static int indexAt(int page, int slotOnPage, int n) {
        if (slotOnPage < 0 || slotOnPage >= SLOT_COUNT) {
            return -1;
        }
        int pages = pageCount(n);
        int p = page < 0 ? 0 : (page >= pages ? pages - 1 : page);
        int index = p * SLOT_COUNT + slotOnPage;
        return index < n ? index : -1;
    }

    /**
     * <b>全局下标 → 它在本页里的格号</b>（画高亮 / 虚框用）。
     *
     * @param index 全局下标
     * @param n     可选流体的种数
     * @return 格号（0 .. {@link #SLOT_COUNT}−1）
     */
    public static int slotOnPage(int index, int n) {
        return index - pageOfIndex(index, n) * SLOT_COUNT;
    }

    /**
     * <b>滚轮 / 方向键换档</b>：当前下标 ± delta，夹在 {@code [0, n)} 里
     * （跨页是<b>自然发生</b>的 —— 页号由新下标推导）。
     *
     * @param index 当前下标
     * @param delta 步进（滚轮一格 = ±1）
     * @param n     可选流体的种数
     * @return 新下标；{@code n <= 0} ⇒ 0
     */
    public static int neighbourIndex(int index, int delta, int n) {
        if (n <= 0) {
            return 0;
        }
        int next = index + delta;
        if (next < 0) {
            return 0;
        }
        if (next >= n) {
            return n - 1;
        }
        return next;
    }

    // ══════════════════════════════════════════════════════════════════
    //  查询：矩形（坐标全部是面板局部）
    // ══════════════════════════════════════════════════════════════════

    /**
     * 第 {@code slotOnPage} 个档位格的框 {@code {x, y, w, h}}。
     *
     * @param slotOnPage 格号（0 起，&lt; {@link #SLOT_COUNT}）
     * @return 面板局部矩形
     * @throws IllegalArgumentException 越界（不许静默给空框）
     */
    public static int[] slotRect(int slotOnPage) {
        return new int[] {slotX(slotOnPage), SLOT_Y, SLOT_W, SLOT_H};
    }

    /**
     * 第 {@code slotOnPage} 个档位格的左缘 x。
     *
     * @param slotOnPage 格号（0 起）
     * @return 面板局部 x
     * @throws IllegalArgumentException 越界
     */
    public static int slotX(int slotOnPage) {
        if (slotOnPage < 0 || slotOnPage >= SLOT_XS.length) {
            throw new IllegalArgumentException("档位越界: " + slotOnPage);
        }
        return SLOT_XS[slotOnPage];
    }

    /** 第 {@code slotOnPage} 个档位格的<b>中心 x</b>（画刻度 / 箭头用）。 */
    public static int slotCenterX(int slotOnPage) {
        return slotX(slotOnPage) + SLOT_W / 2;
    }

    /**
     * <b>第 {@code slotOnPage} 格的吸附刻度</b>框 —— 画在格子中心正下方的凹槽沿上。
     * 拖动时高亮块"咔"地落到某格，玩家就是靠这几道刻度读出"档位在哪"。
     *
     * @param slotOnPage 格号（0 起）
     * @return 面板局部矩形
     */
    public static int[] snapTick(int slotOnPage) {
        int cx = slotCenterX(slotOnPage);
        int x = cx - SNAP_TICK_W / 2;
        int y = TRACK_Y + TRACK_H - SLOT_PAD - SNAP_TICK_H;
        return new int[] {x, y, SNAP_TICK_W, SNAP_TICK_H};
    }

    /**
     * <b>拖动中"松手会落到的那一格"的虚框</b> —— 档位格内缩 {@link #GHOST_INSET} 像素。
     * 🔴 当前选中格此刻仍是<b>实心高亮</b>（松手前不算数），虚框只表达"将要吸附到哪"。
     *
     * @param slotOnPage 目标格号（0 起）
     * @return 面板局部矩形
     */
    public static int[] ghostRect(int slotOnPage) {
        int[] s = slotRect(slotOnPage);
        return new int[] {s[0] + GHOST_INSET, s[1] + GHOST_INSET,
                s[2] - 2 * GHOST_INSET, s[3] - 2 * GHOST_INSET};
    }

    /**
     * <b>拖动中的指针位置</b> —— 把鼠标 x 夹在凹槽里（指针可以短暂拖到槽外，
     * 但指示钮不许跑出槽）。
     *
     * @param mx 面板局部 x（鼠标是 double）
     * @return 夹好的 x（整数像素）
     */
    public static int clampTrackX(double mx) {
        int x = (int) Math.floor(mx);
        if (x < TRACK_X) {
            return TRACK_X;
        }
        if (x > TRACK_X + TRACK_W - 1) {
            return TRACK_X + TRACK_W - 1;
        }
        return x;
    }

    /**
     * <b>吸附</b>：给一个 x 与"当前在第几页"，回它最近的<b>全局下标</b>
     * —— 拖动 / 松手"落到哪一格"的唯一口径。
     *
     * <p>🔴 与 {@link #hitSlot(double, double, int, int)} 的区别：那个要求点在凹槽
     * <b>矩形内</b>（点击的命中判定）；这个只看 x（拖动时指针可能短暂离开槽的上下沿，
     * 不该因此丢档）。
     *
     * @param mx   面板局部 x
     * @param page 当前页号
     * @param n    可选流体的种数
     * @return 全局下标（恒 &ge; 0；该页为空 ⇒ 0）
     */
    public static int snapSlot(double mx, int page, int n) {
        int best = 0;
        double bestDist = Double.MAX_VALUE;
        for (int i = 0; i < SLOT_XS.length; i++) {
            double d = Math.abs(mx - slotCenterX(i));
            if (d < bestDist) {
                bestDist = d;
                best = i;
            }
        }
        int index = indexAt(page, best, n);
        return index < 0 ? Math.max(0, n - 1) : index;
    }

    /**
     * 面板局部坐标 {@code (mx, my)} 落在哪个档位上（<b>全局下标</b>）。
     *
     * <p>🔴 <b>先在凹槽里再按 x 就近取档</b>：命中的是"最近的一档"，不是"必须精确点在格子里"
     * （格子之间有 2px 缝，点缝上不该落空）。
     *
     * @param mx   面板局部 x（可以是小数，鼠标是 double）
     * @param my   面板局部 y
     * @param page 当前页号
     * @param n    可选流体的种数
     * @return 全局下标；不在凹槽里 ⇒ {@code -1}
     */
    public static int hitSlot(double mx, double my, int page, int n) {
        if (mx < TRACK_X || mx >= TRACK_X + TRACK_W
                || my < TRACK_Y || my >= TRACK_Y + TRACK_H) {
            return -1;
        }
        int best = 0;
        double bestDist = Double.MAX_VALUE;
        for (int i = 0; i < SLOT_XS.length; i++) {
            double d = Math.abs(mx - slotCenterX(i));
            if (d < bestDist) {
                bestDist = d;
                best = i;
            }
        }
        return indexAt(page, best, n);
    }

    /** 凹槽矩形 {@code {x, y, w, h}}（可拖区域）。 */
    public static int[] trackRect() {
        return new int[] {TRACK_X, TRACK_Y, TRACK_W, TRACK_H};
    }

    /** 「关闭」按钮矩形。 */
    public static int[] closeRect() {
        return new int[] {CLOSE_X, CLOSE_Y, CLOSE_W, CLOSE_H};
    }

    /** 「当前选中」读数框矩形。 */
    public static int[] currentRect() {
        return new int[] {CURRENT_X, CURRENT_Y, CURRENT_W, CURRENT_H};
    }

    /** 「当前选中」读数框里左侧色片的矩形。 */
    public static int[] swatchRect() {
        return new int[] {CURRENT_X + 1, CURRENT_Y + 1, SWATCH_W, CURRENT_H - 2};
    }

    /** 底部提示文字的矩形。 */
    public static int[] hintRect() {
        return new int[] {HINT_X, HINT_Y, HINT_W, HINT_H};
    }

    /** 翻页「上一页」箭头矩形。 */
    public static int[] pagerLeftRect() {
        return new int[] {PAGER_LEFT_X, PAGER_Y, PAGER_ARROW_W, PAGER_H};
    }

    /** 翻页「下一页」箭头矩形。 */
    public static int[] pagerRightRect() {
        return new int[] {PAGER_RIGHT_X, PAGER_Y, PAGER_ARROW_W, PAGER_H};
    }

    /**
     * <b>页点间距（A1：按页数动态收紧）</b>：
     * {@code gap = clamp((bandW − pages*PAGER_DOT) / (pages−1), 0, PAGER_DOT_GAP)}，
     * 带宽 {@code bandW = PAGER_RIGHT_X − (PAGER_LEFT_X + PAGER_ARROW_W) = 22}。
     * <ul>
     *   <li>2–4 页：gap = 3（与原实现逐像素相同）；</li>
     *   <li>5 页：gap = 1；6–7 页：gap = 0（仍放得下）；</li>
     *   <li>8 页起：{@link #pagerUsesText(int)} 为真 —— 翻页器改用「p/P」文字
     *       （页点塞不下就不画点，见 {@code FluidChoiceScreen.drawPager}）。</li>
     * </ul>
     */
    public static int pageDotGap(int pages) {
        if (pages < 2) {
            return 0;
        }
        int fit = (PAGER_BAND_W - pages * PAGER_DOT) / (pages - 1);
        return Math.max(0, Math.min(PAGER_DOT_GAP, fit));
    }

    /**
     * <b>页数多到页点塞不下</b>（{@code pages * PAGER_DOT > bandW}）⇒ 翻页器改画「p/P」文字。
     * 实测 7 页放得下（21 ≤ 22）、8 页起放不下（24 &gt; 22）。
     */
    public static boolean pagerUsesText(int pages) {
        return pages * PAGER_DOT > PAGER_BAND_W;
    }

    /**
     * 第 {@code p} 个页点的矩形 —— 在两个箭头<b>之间</b>那条 {@code 77..99}（22px）的带上
     * 居中排布；间距取 {@link #pageDotGap(int)}（2–4 页仍是 3px，与旧实现逐像素相同）。
     *
     * <p>🔴 {@link #pagerUsesText(int)} 为真（8 页起）时不要调本方法画点 ——
     * 那时翻页器画文字。
     *
     * @param p     页号（0 起）
     * @param pages 总页数
     * @return 面板局部矩形
     */
    public static int[] pageDotRect(int p, int pages) {
        int x0 = PAGER_LEFT_X + PAGER_ARROW_W;
        int gap = pageDotGap(pages);
        int total = pages * PAGER_DOT + (pages - 1) * gap;
        int start = x0 + Math.max(0, (PAGER_BAND_W - total) / 2);
        int x = start + p * (PAGER_DOT + gap);
        return new int[] {x, PAGER_DOT_Y, PAGER_DOT, PAGER_DOT};
    }

    /**
     * <b>要不要画翻页器</b> —— 只有一页时<b>整条不画</b>。
     *
     * <p>🔴 这就是"现有 4 档气的分离器外观零改动"的落点：N=4 ⇒ 1 页 ⇒ 不画。
     *
     * @param n 可选流体的种数
     * @return 页数 &gt; 1
     */
    public static boolean pagerVisible(int n) {
        return pageCount(n) > 1;
    }

    // ══════════════════════════════════════════════════════════════════
    //  文字自适应（"压到 4 字"的几何兜底）
    // ══════════════════════════════════════════════════════════════════

    /**
     * <b>档位格里那个名字要缩到多少倍</b> —— 放得下就 1.0，放不下按比例缩。
     *
     * <p>🔴 为什么必须有这条兜底：中文名 5 个字 = 45px &gt; 格宽 34px ⇒ 原样画会
     * <b>压到隔壁格上</b>（本工程栽过"手册返回键被第一行吞掉"那种"只有肉眼看得出"
     * 的几何错）。真正"压到 4 字"由 lang 的短名键做（{@code fluid_short.*}），
     * 这里是<b>再长也不出格</b>的那道保险。
     *
     * @param textWidth 名字的实际像素宽（{@code font.width}）
     * @param availW    可用宽（档位格宽减左右各 2px 内缩）
     * @return 缩放倍数（{@code (0, 1]}）；输入非正 ⇒ 1.0
     */
    public static double fitScale(int textWidth, int availW) {
        if (textWidth <= 0 || availW <= 0 || textWidth <= availW) {
            return 1.0D;
        }
        return (double) availW / (double) textWidth;
    }

    // ══════════════════════════════════════════════════════════════════
    //  命中的几何工具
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

    /** 把矩形四边各外扩 {@code n} 像素。 */
    public static int[] inflate(int[] r, int n) {
        return new int[] {r[0] - n, r[1] - n, r[2] + 2 * n, r[3] + 2 * n};
    }

    /** 格式化打印一个矩形。 */
    public static String str(int[] r) {
        return "(" + r[0] + "," + r[1] + " " + r[2] + "x" + r[3] + ")";
    }
}

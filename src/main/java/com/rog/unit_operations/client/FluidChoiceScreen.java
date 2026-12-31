/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import java.util.List;

import com.rog.unit_operations.client.widget.FluidChoiceTrack;
import com.rog.unit_operations.menu.FluidChoiceTarget;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.inventory.AbstractContainerMenu;

/**
 * <b>「滑块选一种流体」面板的共用画布 / 交互</b> ——
 * 分离器（选气）与智能流体管道（选过滤液体）<b>共用这一份</b>，
 * 两个具体屏幕只换<b>标题 / 提示的 lang key、调色板、以及"名字与色片怎么取"</b>。
 *
 * <h2>🔴 用户裁定：几何 = 档位式，手感 = 机械动力那一档</h2>
 * 用户原话：<b>「要 A 但是结合 B 的机械动力手感」</b>。落成四件事：
 * <ol>
 *   <li><b>点某一档 ⇒ 直接选中</b>（{@link #mouseClicked} 里按下即提交）；</li>
 *   <li><b>按住左右拖 ⇒ 高亮跟手、松手吸附到最近的格</b>：拖动中不提交，只画
 *       「松手会落到哪一格」的虚线框（{@link FluidChoiceTrack#ghostRect(int)}）与跟手的
 *       指针钮（{@link FluidChoiceTrack#clampTrackX(double)}），松手才提交
 *       （{@link FluidChoiceTrack#snapSlot(double, int, int)} 是吸附口径的<b>唯一</b>来源）；</li>
 *   <li><b>滚轮上下 ⇒ 逐档切换</b>（{@link #mouseScrolled}，跨页是自然发生的）；</li>
 *   <li><b>翻页</b>：左右小箭头 + 页点（{@link FluidChoiceTrack#pagerVisible(int)}
 *       为假时整条不画 ⇒ 只有 4 档的分离器外观零改动）。</li>
 * </ol>
 * 🔴 <b>没有音效</b>（用户没点，本工程也无此先例）。"咔哒到位"的机械感由
 * <b>吸附刻度</b>（{@link FluidChoiceTrack#snapTick(int)}）+ 高亮块移动到位表达。
 *
 * <h2>🔴🔴 2026-10-06 事故：面板必须画成「面板」，不许画成「整屏」</h2>
 * 用户实机截图（{@code 问题图片/2026-10-06_14.54.11.png}）：整个屏幕被刷成面板底色、
 * 外框看不见、标题淡到读不出。根因是 {@link #renderBg} 的头一行把调色板里的
 * <b>描边颜色</b>当成了<b>内缩厚度</b>（详见那一行的沿革注释）。
 * <p>🔴 <b>两块面板都是 176×126 的「面板」，没有一块是“有意整屏”</b> ——
 * 分离器（{@link GasSeparatorScreen}）与智能流体管道（{@link SmartPipeFilterScreen}）
 * 走的是同一个 {@link #renderBg}，所以这处缺陷与这处修复都<b>同时</b>作用于两者；
 * 出图脚本 {@code 工具/gen_smart_pipe_filter_preview.py} 画的也是同样大小的面板。
 * <p>判据：{@code dev/UnitOperationsSelfTest} 第 82 组 + {@code 工具/check_gas_separator.py} 的 P 组。
 * <p>⚠️ 离线只证明得了"面板矩形就是 {@code PANEL_W × PANEL_H}"；它在屏幕上长什么样
 * 最终只有实机能证（{@code 工具/gen_separator_screen_mock.py} 出的只是示意图）。
 *
 * <h2>🔴🔴 几何与配色只有一个真值源：{@link FluidChoiceTrack}</h2>
 * 本类<b>一个几何字面量、一个颜色字面量都不许写</b>（面板尺寸、凹槽、档位、按钮、
 * 翻页器、颜色全部读那个纯类）。离线出图脚本
 * （{@code 工具/gen_separator_ui_preview.py} / {@code 工具/gen_smart_pipe_filter_preview.py}）
 * 解析的是<b>同一个文件</b>，所以"预览图"与"真界面"不会各画一套。
 *
 * <h2>🔴 选择走「按钮号」，读走「真值源」</h2>
 * 拖动 / 点击 / 滚轮最终都调 {@link #commit(int)} ⇒
 * {@code handleInventoryButtonClick(containerId, 下标)} ⇒ 服务端菜单的
 * {@code clickMenuButton} ⇒ {@link FluidChoiceTarget#select(int)} ⇒
 * 真值源更新 ⇒ 同步回客户端 ⇒ 本类下一次 {@code renderBg} 画出新的高亮。
 * <b>没有第二份「界面用的选中项」</b>（本工程忌两本账）。
 * <p>⚠️ 代价（如实记）：高亮要等一个来回（约 1 tick）才落到新档 —— 换来的是
 * 「界面看到的 = 机器真的设的」这一条不靠自觉。
 *
 * <h2>🔴 本面板没有物品槽 ⇒ 那几条槽位相关的契约都不适用</h2>
 * 没有 {@code Slot}、没有 tooltip、没有 {@code renderTooltip} 那一句。
 * 将来若给面板加物品槽，那一句必须补回来（1.21.1 的 {@code AbstractContainerScreen#render}
 * <b>自己不调</b>它）。
 *
 * <h2>🔴 客户端专属纪律</h2>
 * 本类 import 了 {@code net.minecraft.client.*} ⇒ 只许住在 {@code client/} 包下、
 * 只许被 {@link ClientSetup} 引用。
 *
 * @param <M> 具体菜单类型（分离器 / 智能管道各一个）
 */
public abstract class FluidChoiceScreen<M extends AbstractContainerMenu>
        extends AbstractContainerScreen<M> {

    // ── 面板几何：全部从纯类取（本类不许写几何字面量）──────────────────────
    private static final int PANEL_W = FluidChoiceTrack.PANEL_W;
    private static final int PANEL_H = FluidChoiceTrack.PANEL_H;

    /** 档位名左右各留的内缩（配合 {@link FluidChoiceTrack#fitScale(int, int)}）。 */
    private static final int LABEL_INSET = 2;

    /**
     * 有翻页器（{@code pagerVisible(n)}）时底部提示的替代键（A3）。
     * 单页仍用子类自己的 {@link #hintKey()}（外观零改动）。
     */
    public static final String PAGED_HINT_KEY = "gui.unit_operations.fluid_choice.hint_paged";

    /** 拖动中：手指按着不放。 */
    private boolean dragging;

    /** 拖动中「松手会落到哪一格」的<b>全局下标</b>；{@code -1} = 不在拖。 */
    private int dragSlot = -1;

    /** 拖动开始时锁定的页号（拖动全程不换页 —— 换页会让虚框突然跳到别的流体上）。 */
    private int dragPage;

    /** 指针在面板局部坐标里的 x（画跟手的指针钮用）。 */
    private int pointerX;

    /**
     * 造一个屏幕。
     *
     * @param menu      菜单
     * @param inventory 玩家背包
     * @param title     标题（服务端给的；本类那行标题自己画，见 {@link #renderLabels}）
     */
    protected FluidChoiceScreen(M menu, Inventory inventory, Component title) {
        super(menu, inventory, title);
        this.imageWidth = PANEL_W;
        this.imageHeight = PANEL_H;
        // 标题与「背包」那两行由本类自己画 / 根本没有 ⇒ 把原版那两个锚点挪出面板。
        this.titleLabelX = 0;
        this.titleLabelY = 0;
        this.inventoryLabelY = -1000;
    }

    // ══════════════════════════════════════════════════════════════════
    //  子类要填的那几个洞（两个具体屏幕的<b>全部</b>差异）
    // ══════════════════════════════════════════════════════════════════

    /** @return 这一屏在给谁选（分离器 BE / 智能管道菜单）。 */
    protected abstract FluidChoiceTarget target();

    /** @return 这一屏的面板配色（{@link FluidChoiceTrack#PALETTE_GAS} 或 {@code PALETTE_PIPE}）。 */
    protected abstract FluidChoiceTrack.Palette palette();

    /** @return 面板标题的 lang key（= 方块名 / 菜单名，不另起一套）。 */
    protected abstract String titleKey();

    /** @return 标签行（「要分出的气体」/「要过滤的液体」）的 lang key。 */
    protected abstract String labelKey();

    /** @return 「当前选中」标签的 lang key。 */
    protected abstract String currentKey();

    /** @return 底部提示的 lang key。 */
    protected abstract String hintKey();

    /** @return 「关闭」按钮的 lang key。 */
    protected abstract String closeKey();

    /**
     * 第 {@code index} 个流体在档位格 / 读数框里显示的名字。
     *
     * <p>🔴 具体屏幕负责"压到 4 字"那一半（走 {@code gui.unit_operations.fluid_short.*}
     * 短名键，缺键回落全名）；本类只负责"再长也不出格"（{@link FluidChoiceTrack#fitScale}）。
     *
     * @param index 下标
     * @return 显示名（恒非 null）
     */
    protected abstract Component optionName(int index);

    /**
     * 第 {@code index} 个流体的<b>色片色</b>（读数框左侧那一小块）。
     *
     * @param index 下标
     * @return {@code 0xAARRGGBB}；认不出 ⇒ {@code 0}（不画）
     */
    protected abstract int optionColor(int index);

    /**
     * <b>子类可选的额外图例</b>（默认不画；坐标原点 = 面板左上角）。
     * <p>分离器用它画「端口色 = 功能」的三个色块；其它选择面板不受影响。
     */
    protected void renderExtraLabels(GuiGraphics g, int mouseX, int mouseY) {
    }

    // ── 坐标换算：屏幕坐标 → 面板局部坐标 ────────────────────────────────

    /** @return 鼠标（屏幕坐标）在面板局部坐标里的 x（可越界，交给 {@code clamp} 夹）。 */
    private int panelX(double mouseX) {
        return (int) Math.floor(mouseX - this.leftPos);
    }

    /** @return 鼠标（屏幕坐标）在面板局部坐标里的 y。 */
    private int panelY(double mouseY) {
        return (int) Math.floor(mouseY - this.topPos);
    }

    /** @return 鼠标（屏幕坐标）落在面板矩形里吗。 */
    private boolean inPanel(double mouseX, double mouseY) {
        int px = panelX(mouseX);
        int py = panelY(mouseY);
        return px >= 0 && px < PANEL_W && py >= 0 && py < PANEL_H;
    }

    /** @return 当前选中项的下标（{@code -1} = 什么都没选）。 */
    private int selected() {
        return target().selectedIndex();
    }

    /** @return 现在该画第几页（拖动中锁在拖动起始页）。 */
    private int shownPage() {
        return this.dragging ? this.dragPage
                : FluidChoiceTrack.pageOfIndex(selected(), target().count());
    }

    // ══════════════════════════════════════════════════════════════════
    //  交互：点 / 拖（吸附）/ 滚轮 / 翻页
    // ══════════════════════════════════════════════════════════════════

    /**
     * <b>按下</b>：点在「关闭」上就关；点在翻页箭头上就翻页；点在凹槽上 ⇒
     * <b>立刻选中该档</b>并进入拖动（这就是「点某一档 ⇒ 直接选中」）。
     */
    @Override
    public boolean mouseClicked(double mouseX, double mouseY, int button) {
        if (button == 0 && inPanel(mouseX, mouseY)) {
            int px = panelX(mouseX);
            int py = panelY(mouseY);
            if (FluidChoiceTrack.contains(FluidChoiceTrack.closeRect(), px, py)) {
                this.onClose();
                return true;
            }
            int n = target().count();
            if (FluidChoiceTrack.pagerVisible(n)) {
                int page = shownPage();
                int pages = FluidChoiceTrack.pageCount(n);
                if (FluidChoiceTrack.contains(FluidChoiceTrack.pagerLeftRect(), px, py)) {
                    if (page > 0) {
                        commit(FluidChoiceTrack.indexAt(page - 1, 0, n));
                    }
                    return true;
                }
                if (FluidChoiceTrack.contains(FluidChoiceTrack.pagerRightRect(), px, py)) {
                    if (page < pages - 1) {
                        commit(FluidChoiceTrack.indexAt(page + 1, 0, n));
                    }
                    return true;
                }
            }
            if (FluidChoiceTrack.contains(FluidChoiceTrack.trackRect(), px, py)) {
                int page = shownPage();
                int slot = FluidChoiceTrack.snapSlot(px, page, n);
                commit(slot);
                this.dragging = true;
                this.dragPage = page;
                this.dragSlot = slot;
                this.pointerX = px;
                return true;
            }
            return true;   // 落在面板上但没意义 ⇒ 吃掉，别穿透到底下的世界
        }
        return super.mouseClicked(mouseX, mouseY, button);
    }

    /**
     * <b>拖动</b>：只更新「松手会落到哪一格」与指针位置，<b>不提交</b>
     * （拖动过程中反复提交会把服务端刷成一串按钮包，也拿不到"吸附"的手感）。
     */
    @Override
    public boolean mouseDragged(double mouseX, double mouseY, int button, double dragX, double dragY) {
        if (this.dragging) {
            this.pointerX = panelX(mouseX);
            this.dragSlot = FluidChoiceTrack.snapSlot(this.pointerX, this.dragPage, target().count());
            return true;
        }
        return super.mouseDragged(mouseX, mouseY, button, dragX, dragY);
    }

    /** <b>松手</b>：把吸附到的那一档提交上去（这就是「吸附到格，不是拖到哪算哪」）。 */
    @Override
    public boolean mouseReleased(double mouseX, double mouseY, int button) {
        if (this.dragging && button == 0) {
            this.dragging = false;
            if (this.dragSlot >= 0) {
                commit(this.dragSlot);
            }
            this.dragSlot = -1;
            return true;
        }
        return super.mouseReleased(mouseX, mouseY, button);
    }

    /** <b>滚轮</b>：逐档切换（一格一跳，夹在 {@code 0..count-1}，跨页自然发生）。 */
    @Override
    public boolean mouseScrolled(double mouseX, double mouseY, double scrollX, double scrollY) {
        if (inPanel(mouseX, mouseY) && scrollY != 0) {
            int n = target().count();
            int next = FluidChoiceTrack.neighbourIndex(selected(), scrollY > 0 ? -1 : 1, n);
            commit(next);
            return true;
        }
        return super.mouseScrolled(mouseX, mouseY, scrollX, scrollY);
    }

    /**
     * <b>把选中的下标发给服务端</b> —— 全类<b>唯一</b>的写入口。
     *
     * <p>与当前值相同就不发（省一个包）。真正改真值源的是服务端那半
     * （菜单的 {@code clickMenuButton}）；本类<b>不</b>自己记一份选中项。
     *
     * @param index 目标下标
     */
    private void commit(int index) {
        List<ResourceLocation> opts = target().options();
        if (index < 0 || index >= opts.size()) {
            return;
        }
        if (index == selected()) {
            return;
        }
        if (this.minecraft == null || this.minecraft.gameMode == null) {
            return;
        }
        this.minecraft.gameMode.handleInventoryButtonClick(this.menu.containerId, index);
    }

    // ══════════════════════════════════════════════════════════════════
    //  画
    // ══════════════════════════════════════════════════════════════════

    /**
     * <b>画面板</b>（原版在画槽位与文字之前调它）。
     *
     * <p>🔴 每一步的坐标都来自 {@link FluidChoiceTrack}；颜色都来自 {@link #palette()}。
     */
    @Override
    protected void renderBg(GuiGraphics g, float partialTick, int mouseX, int mouseY) {
        FluidChoiceTrack.Palette p = palette();
        // 🔴🔴 2026-10-06 事故订正：这里**曾经**写的是 `int edge = p.edge();`
        //    ——沿革（改前的原样，逐字留）：那一行取到的是调色板里的**描边颜色**
        //    （{@code COL_PANEL_EDGE = 0xFF26231F}，作为 int 是个负的巨大值），
        //    却被下面各处当作**内缩厚度**参与 x/y/宽/高的算术。
        //    后果（实机 2026-10-06_14.54.11）：面板底色那一块矩形被撑到整屏
        //    ⇒ 整屏米色、外框被盖掉；而按同一内缩定位的**标题带**被推到屏幕外
        //    ⇒ 标题的纸白字直接落在米色面上、几乎看不见。
        //    旧实现（HEAD 7826fbc 的 GasSeparatorScreen.renderBg）取的是
        //    {@code GasSeparatorLayout.EDGE}（= 厚度 2）——重构到共用外壳时，
        //    因为调色板记录的第一个字段当时**也叫 edge**，这一行被接错了对象。
        //    ⇒ 厚度恒从几何类取（{@link FluidChoiceTrack#EDGE}），
        //      调色板那边那个字段已改名 {@code edgeColor}，同名误接在编译期就不过。
        int edgeW = FluidChoiceTrack.EDGE;
        int n = target().count();
        int selected = selected();
        int page = shownPage();
        int pages = FluidChoiceTrack.pageCount(n);

        // 外描边 + 面板面 + 左上高光（1px）
        // 🔴 这四行的尺寸恒是 {@code PANEL_W × PANEL_H}（面板自身大小），
        //    与屏幕大小无关 —— 屏幕尺寸只经 {@link #box} 里的 leftPos/topPos 参与定位。
        box(g, 0, 0, PANEL_W, PANEL_H, p.edgeColor());
        box(g, edgeW, edgeW, PANEL_W - 2 * edgeW, PANEL_H - 2 * edgeW, p.panelFace());
        // 🔴 可选厚铜框（候选 C 的"铜框深底"就是这个）—— 宽 0 时一行都不画。
        if (p.frameW() > 0) {
            outlineWide(g, edgeW, edgeW, PANEL_W - 2 * edgeW, PANEL_H - 2 * edgeW,
                    p.frameW(), p.frame());
        }
        box(g, edgeW, edgeW, PANEL_W - 2 * edgeW, 1, p.panelHi());
        box(g, edgeW, edgeW, 1, PANEL_H - 2 * edgeW, p.panelHi());

        // 标题带
        box(g, edgeW, edgeW, PANEL_W - 2 * edgeW, FluidChoiceTrack.TITLE_H, p.titleBg());

        // 凹槽（底 + 上/左内阴影）
        int[] track = FluidChoiceTrack.trackRect();
        box(g, track[0], track[1], track[2], track[3], p.groove());
        box(g, track[0], track[1], track[2], 1, p.grooveShadow());
        box(g, track[0], track[1], 1, track[3], p.grooveShadow());

        // 吸附刻度 + 档位格（本页的每一格）
        for (int slotOnPage = 0; slotOnPage < FluidChoiceTrack.SLOT_COUNT; slotOnPage++) {
            int index = FluidChoiceTrack.indexAt(page, slotOnPage, n);
            if (index < 0) {
                continue;                       // 这一页最后一格是空的
            }
            int[] tick = FluidChoiceTrack.snapTick(slotOnPage);
            box(g, tick[0], tick[1], tick[2], tick[3], p.tick());

            int[] slot = FluidChoiceTrack.slotRect(slotOnPage);
            boolean on = index == selected;
            box(g, slot[0], slot[1], slot[2], slot[3], on ? p.select() : p.slot());
            outline(g, slot, on ? p.selectEdge() : p.slotEdge());
        }

        // 拖动中：吸附目标虚线框 + 槽顶的行程箭头 + 跟手的指针钮
        if (this.dragging && this.dragSlot >= 0) {
            int ghostOnPage = FluidChoiceTrack.slotOnPage(this.dragSlot, n);
            if (this.dragSlot != selected) {
                dashedOutline(g, FluidChoiceTrack.ghostRect(ghostOnPage), p.ghostEdge());
            }
            if (selected >= 0 && FluidChoiceTrack.pageOfIndex(selected, n) == page) {
                drawTravelArrow(g, p, FluidChoiceTrack.slotOnPage(selected, n), ghostOnPage);
            }
            int kx = FluidChoiceTrack.clampTrackX(this.pointerX);
            box(g, kx - 3, track[1] - 2, 7, track[3] + 4, p.dragKnob());
            box(g, kx, track[1] - 1, 1, 1, p.dragKnobDot());
            box(g, kx, track[1] + track[3], 1, 1, p.dragKnobDot());
        }

        // 翻页器（只有一页时整条不画 ⇒ 现有 4 档界面外观零改动）
        if (FluidChoiceTrack.pagerVisible(n)) {
            drawPager(g, p, page, pages);
        }

        // 「当前选中」读数框 + 左侧色片
        int[] current = FluidChoiceTrack.currentRect();
        box(g, current[0], current[1], current[2], current[3], p.currentBg());
        outline(g, current, p.currentEdge());
        int[] swatch = FluidChoiceTrack.swatchRect();
        int chip = optionColor(selected);
        if (chip != 0) {
            box(g, swatch[0], swatch[1], swatch[2], swatch[3], chip);
        }
        outline(g, swatch, p.edgeColor());

        // 「关闭」按钮
        int[] close = FluidChoiceTrack.closeRect();
        box(g, close[0], close[1], close[2], close[3], p.btn());
        outline(g, close, p.btnEdge());
    }

    /**
     * <b>画面板上所有的字</b>（原版在画完槽位之后调它；此时坐标原点已平移到面板左上角）。
     */
    @Override
    protected void renderLabels(GuiGraphics g, int mouseX, int mouseY) {
        FluidChoiceTrack.Palette p = palette();
        int n = target().count();
        int selected = selected();
        int page = shownPage();

        g.drawString(this.font, Component.translatable(titleKey()),
                FluidChoiceTrack.TITLE_X, FluidChoiceTrack.TITLE_Y, p.titleText(), false);
        g.drawString(this.font, Component.translatable(labelKey()),
                FluidChoiceTrack.PAD, FluidChoiceTrack.LABEL_Y, p.label(), false);

        // 档位名：短名（子类给）+ 放不下就缩（纯类的 fitScale 是唯一口径）
        for (int slotOnPage = 0; slotOnPage < FluidChoiceTrack.SLOT_COUNT; slotOnPage++) {
            int index = FluidChoiceTrack.indexAt(page, slotOnPage, n);
            if (index < 0) {
                continue;
            }
            int[] slot = FluidChoiceTrack.slotRect(slotOnPage);
            Component name = optionName(index);
            int cx = slot[0] + slot[2] / 2;
            int cy = slot[1] + (slot[3] - 8) / 2 + 1;
            int color = index == selected ? p.selectText() : p.slotText();
            drawFitted(g, name, cx, cy, FluidChoiceTrack.SLOT_W - 2 * LABEL_INSET, color);
        }

        if (selected >= 0) {
            Component readout = Component.translatable(currentKey())
                    .append(Component.literal("："))
                    .append(optionName(selected));
            int maxW = FluidChoiceTrack.CURRENT_W - FluidChoiceTrack.SWATCH_W - 10;
            drawFittedLeft(g, readout,
                    FluidChoiceTrack.CURRENT_X + FluidChoiceTrack.SWATCH_W + 6,
                    FluidChoiceTrack.CURRENT_Y + 5, maxW, p.currentText());
        }

        String shownHintKey = FluidChoiceTrack.pagerVisible(n) ? PAGED_HINT_KEY : hintKey();
        g.drawString(this.font, Component.translatable(shownHintKey),
                FluidChoiceTrack.HINT_X, FluidChoiceTrack.HINT_Y, p.hint(), false);

        Component close = Component.translatable(closeKey());
        int[] closeRect = FluidChoiceTrack.closeRect();
        g.drawString(this.font, close,
                closeRect[0] + closeRect[2] / 2 - this.font.width(close) / 2,
                closeRect[1] + (closeRect[3] - 8) / 2 + 1, p.btnText(), false);

        renderExtraLabels(g, mouseX, mouseY);
    }

    /**
     * <b>页指示</b>：左右小箭头 + 页点（当前页那个用高亮色）。
     *
     * <p>🔴 页号是<b>推导</b>出来的（{@link FluidChoiceTrack#pageOfIndex(int, int)}）——
     * 这里只是把它画出来，不存任何东西。
     *
     * <p>A1（2026-12-29）：页数 ≤ 7 时页点按 {@link FluidChoiceTrack#pageDotGap(int)}
     * 动态收紧间距（2–4 页与旧版逐像素相同、5 页 gap=1、6–7 页 gap=0）；
     * {@link FluidChoiceTrack#pagerUsesText(int)} 为真（8 页起）改画「p/P」文字
     * —— 页点塞不下就不再画点，不会顶到箭头上。
     */
    private void drawPager(GuiGraphics g, FluidChoiceTrack.Palette p, int page, int pages) {
        int[] left = FluidChoiceTrack.pagerLeftRect();
        int[] right = FluidChoiceTrack.pagerRightRect();
        drawArrow(g, left, true, page > 0 ? p.pager() : p.pagerOn());
        drawArrow(g, right, false, page < pages - 1 ? p.pager() : p.pagerOn());
        if (FluidChoiceTrack.pagerUsesText(pages)) {
            Component text = Component.literal((page + 1) + "/" + pages);
            int bandX0 = FluidChoiceTrack.PAGER_LEFT_X + FluidChoiceTrack.PAGER_ARROW_W;
            int bandW = FluidChoiceTrack.PAGER_RIGHT_X - bandX0;
            int tx = bandX0 + (bandW - this.font.width(text)) / 2;
            int ty = FluidChoiceTrack.PAGER_Y + (FluidChoiceTrack.PAGER_H - 8) / 2;
            g.drawString(this.font, text, tx, ty, p.pagerOn(), false);
            return;
        }
        for (int i = 0; i < pages; i++) {
            int[] dot = FluidChoiceTrack.pageDotRect(i, pages);
            box(g, dot[0], dot[1], dot[2], dot[3], i == page ? p.pagerOn() : p.pager());
        }
    }

    /**
     * 一个小三角箭头（用 1px 竖线堆出来，整数像素 ⇒ 缩放屏上也对得齐）。
     *
     * @param left  true = 指向左，false = 指向右
     * @param argb  颜色（"到头了"的那个方向用高亮色画，等于把"点了没用"说清楚）
     */
    private void drawArrow(GuiGraphics g, int[] r, boolean left, int argb) {
        int h = r[3];
        for (int i = 0; i < h; i++) {
            int half = Math.min(i, h - 1 - i);
            int x = left ? r[0] + half : r[0] + r[2] - 1 - half;
            box(g, x, r[1] + i, 1, 1, argb);
        }
    }

    // ── 画图小工具（全部按面板局部坐标）──────────────────────────────────

    /** 一块实心矩形。 */
    private void box(GuiGraphics g, int x, int y, int w, int h, int argb) {
        if (w <= 0 || h <= 0) {
            return;
        }
        g.fill(this.leftPos + x, this.topPos + y, this.leftPos + x + w, this.topPos + y + h, argb);
    }

    /** 一个 1px 实心描边。 */
    private void outline(GuiGraphics g, int[] r, int argb) {
        box(g, r[0], r[1], r[2], 1, argb);
        box(g, r[0], r[1] + r[3] - 1, r[2], 1, argb);
        box(g, r[0], r[1], 1, r[3], argb);
        box(g, r[0] + r[2] - 1, r[1], 1, r[3], argb);
    }

    /** 一个 {@code w}px 厚的矩形描边（铜框用；{@code w=1} 时与 {@link #outline} 等价）。 */
    private void outlineWide(GuiGraphics g, int x, int y, int w, int h, int thickness, int argb) {
        box(g, x, y, w, thickness, argb);
        box(g, x, y + h - thickness, w, thickness, argb);
        box(g, x, y, thickness, h, argb);
        box(g, x + w - thickness, y, thickness, h, argb);
    }

    /**
     * <b>一个 1px 虚线描边</b>（拖动中的"吸附目标"用）。
     *
     * <p>🔴 原版没有"虚线矩形"这个 API ⇒ 自己按 {@code 3 亮 2 灭} 点出来。
     */
    private void dashedOutline(GuiGraphics g, int[] r, int argb) {
        for (int x = 0; x < r[2]; x++) {
            if (x % 5 < 3) {
                box(g, r[0] + x, r[1], 1, 1, argb);
                box(g, r[0] + x, r[1] + r[3] - 1, 1, 1, argb);
            }
        }
        for (int y = 0; y < r[3]; y++) {
            if (y % 5 < 3) {
                box(g, r[0], r[1] + y, 1, 1, argb);
                box(g, r[0] + r[2] - 1, r[1] + y, 1, 1, argb);
            }
        }
    }

    /** 拖动时槽顶那条「从这里到那里」的行程箭头（两端格中心之间）。 */
    private void drawTravelArrow(GuiGraphics g, FluidChoiceTrack.Palette p, int from, int to) {
        if (from == to) {
            return;
        }
        int y = FluidChoiceTrack.TRACK_Y + 1;
        int x0 = FluidChoiceTrack.slotCenterX(from);
        int x1 = FluidChoiceTrack.slotCenterX(to);
        int lo = Math.min(x0, x1);
        int hi = Math.max(x0, x1);
        box(g, lo, y, hi - lo + 1, 1, p.ghostEdge());
        int step = x1 >= x0 ? 1 : -1;
        for (int k = 0; k < 3; k++) {
            box(g, x1 - step * k, y + k + 1, 1, 1, p.ghostEdge());
            box(g, x1 - step * k, y - k - 1, 1, 1, p.ghostEdge());
        }
    }

    /**
     * <b>居中画一个可能放不下的名字</b>：放得下就原样，放不下按
     * {@link FluidChoiceTrack#fitScale(int, int)} 缩放（围绕中心点缩）。
     */
    private void drawFitted(GuiGraphics g, Component text, int cx, int y, int maxW, int argb) {
        int w = this.font.width(text);
        if (w <= 0 || w <= maxW) {
            g.drawString(this.font, text, cx - w / 2, y, argb, false);
            return;
        }
        float s = (float) FluidChoiceTrack.fitScale(w, maxW);
        g.pose().pushPose();
        g.pose().translate(cx, y, 0.0F);
        g.pose().scale(s, s, 1.0F);
        g.drawString(this.font, text, -w / 2, 0, argb, false);
        g.pose().popPose();
    }

    /** <b>左对齐画一个可能放不下的名字</b>（读数框那一行用；放不下时从左边起缩）。 */
    private void drawFittedLeft(GuiGraphics g, Component text, int x, int y, int maxW, int argb) {
        int w = this.font.width(text);
        if (w <= 0 || w <= maxW) {
            g.drawString(this.font, text, x, y, argb, false);
            return;
        }
        float s = (float) FluidChoiceTrack.fitScale(w, maxW);
        g.pose().pushPose();
        g.pose().translate(x, y, 0.0F);
        g.pose().scale(s, s, 1.0F);
        g.drawString(this.font, text, 0, 0, argb, false);
        g.pose().popPose();
    }
}

/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import java.util.ArrayList;
import java.util.List;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.FormattedCharSequence;

/**
 * <b>「工法手册」的书界面 —— 三层目录骨架</b>（本模组第一个自写 {@link Screen}）。
 *
 * <h2>跳转关系</h2>
 * <pre>
 *                        ┌──────────── 主页 (HOME) ────────────┐
 *                        │  矿物      机制      模组简介     机器搭建 │
 *                        └──┬──────────┬──────────┬────────┬────┘
 *                           ▼          ▼          ▼        ▼
 *                      矿物页(内容) 机制页(内容) 简介页(占位) 机器列表 (MACHINES)
 *                       10 模块      6 模块
 *                                  │                  │ 光刻机/机床/车床/电解池/化学反应池/气体分离器
 *                                  ▼                  ▼
 *                          内容页 (MACHINE 几何,   某台机器页 (MACHINE, 正文+滚动)
 *                           一屏 ≤ 4 个模块 + 滚动)
 *
 *   返回：任意叶子页 ──画出来的「返回」按钮──▶ 上一层；  机器列表 ──▶ 主页；
 *         ESC（任意一层）──▶ 直接关书（2026-10-06 口径）
 * </pre>
 * 🔴 <b>2026-10-05</b>：「机制」入口由占位页变成<b>内容页</b>（讲混合气，6 个模块），
 * 与机器页<b>共用同一套几何与滚动</b>（{@link ManualLayout#PAGE_MACHINE}）——
 * 用户口径「一页最多 4 个模块 + 上下滚动」在它身上当场可见。
 * 🔴 <b>2026-10-06（ESC 口径更正）</b>：用户原话「<b>工法手册的 esc 是直接关书，
 * 而不是返回上级</b>」⇒ ESC 一律关书；逐层返回只走画出来的底部「返回」按钮。
 * <b>沿革（旧句逐字留此，可核对）</b>：本图那一行曾写作
 * 「返回：任意叶子页 ──「返回」/ESC──▶ 上一层；  机器列表 ──▶ 主页；  主页 ──ESC──▶ 关书」
 * —— 那是「ESC 逐层返回」的旧行为，本波已推翻。
 * 🔴 <b>沿革（旧句逐字留此，可核对）</b>：本节标题曾写作「跳转关系（本轮只搭骨架，
 * 所有叶子页都是占位）」，图里机器列表只列 <b>5</b> 台（无气体分离器）、某台机器页
 * 标着"占位" —— 那是本类早期的状态。后续批次里机器页已实装<b>正文 + 滚动</b>
 * （见 {@link ManualLayout} 的「机器内容页」一节），机器列表也由 5 台加到 6 台
 * （2026-10-03 追加气体分离器）；2026-10-05「机制」也实装成内容页（混合气）；
 * 仍<b>是</b>占位的只剩「模组简介」这一个叶子页（矿物已在 2026-11-23 改成
 * 10 个模块的内容页，复用 {@link ManualLayout#PAGE_MACHINE} 几何）。
 * 🔴 <b>每一层都有一条往上走的路</b>（画出来的「返回」按钮）—— 这是用户明确要的
 * "每一层都要能回到上一层"，也是防"第一次用的人被困在分页里"。
 * <b>沿革（旧句逐字留此，可核对）</b>：「🔴 <b>每一层都有一条往上走的路</b>
 * （ESC 与画出来的「返回」按钮各一条）」—— 2026-10-06 起 ESC 那一支撤掉（改成关书）。
 *
 * <h2>🔴 为什么不用原版 {@code BookViewScreen}</h2>
 * 核过原版实现（反编译源码，见交付报告）：{@code BookViewScreen} <b>不是</b>纯阅读 ——
 * 它的 {@code handleComponentClicked} 支持文本 {@code ClickEvent}（
 * {@code CHANGE_PAGE} 页内跳转、{@code OPEN_URL} 等）。但它<b>装不下我们的设计</b>：
 * <pre>
 *   · 底图写死 —— {@code renderBackground} 里就是
 *     {@code blit(BOOK_LOCATION, (width-192)/2, 2, 0, 0, 192, 192)}，
 *     用的是原版 {@code minecraft:textures/gui/book.png}，换不了我们这套 C 版底图；
 *   · 布局是"整页富文本流" —— 只有 114×128 的文字区与两个翻页按钮，
 *     没有"盒状条目 / 悬停高亮 / 按矩形命中"这一层；
 *   · 内容是 {@code List<Component>}（一页一个组件），要做出"两层目录格位"
 *     只能拿几行带 {@code change_page} 的文字去凑，得不到设计稿里那种目录行。
 * </pre>
 * ⇒ 自写 {@link Screen}。原版那套的<b>可复用之处</b>（点击命中、返回路径）
 * 在 {@link #mouseClicked} 写了一份（ESC 自 2026-10-06 起完全交给原版
 * {@code Screen#keyPressed} ⇒ 本类<b>不再</b>有自己的 {@code keyPressed}）。
 * <b>沿革（旧句逐字留此，可核对）</b>：「在 {@code #mouseClicked} / {@code #keyPressed}
 * 各写了一份。」—— 那一份 {@code keyPressed} 已删。
 *
 * <h2>🔴 客户端专属纪律</h2>
 * 本类 import 了 {@code net.minecraft.client.*} ⇒ <b>只许住在 {@code client/} 包下、
 * 只许被客户端分支引用</b>（与 {@code build.gradle} 对 {@code mezz.jei.*} 是同一条纪律）。
 * 它由 {@link ClientSetup} 装进 {@link com.rog.unit_operations.bootstrap.ModItems#OPEN_MANUAL}
 * 这个 hook；common 侧的物品类一个字都不碰客户端类。
 */
public class ManualScreen extends Screen {

    // ── 底图：与本工程 工具/gen_manual_home.py 的输出逐像素对应 ─────────────
    private static final ResourceLocation HOME_TEXTURE = rl("textures/gui/manual_home.png");
    private static final ResourceLocation PAGE_TEXTURE = rl("textures/gui/manual_page.png");
    private static final ResourceLocation MACHINES_TEXTURE = rl("textures/gui/manual_machines.png");

    private static ResourceLocation rl(String path) {
        return ResourceLocation.fromNamespaceAndPath(
                com.rog.unit_operations.UnitOperations.MODID, path);
    }

    /**
     * 🔴 书的图形在底图（256×256 画布）里的位置 —— <b>与生成脚本的
     * {@code BOOK_X/Y/W/H} 是同一组数字</b>。居中要按这个框居中，不是按 256 画布
     * （按画布会让书整体偏右下，因为左边留了 17px 透明）。
     */
    // 🔴 全部几何都在 ManualLayout（零 MC import）里 —— 离线自测直接读那一组数字。
    //    这里只做别名，Screen 与自测共享同一份，杜绝"两处各写一套"的再次错位。
    private static final int BOOK_U = ManualLayout.BOOK_U;
    private static final int BOOK_V = ManualLayout.BOOK_V;
    private static final int BOOK_W = ManualLayout.BOOK_W;
    private static final int BOOK_H = ManualLayout.BOOK_H;

    // ── 主页 4 个入口格位（底图纹理坐标系；生成脚本 ROW_* 同一组）──────────
    private static final int ROW_X = ManualLayout.ROW_X;
    private static final int ROW_W = ManualLayout.ROW_W;
    private static final int ROW_H = ManualLayout.ROW_H;
    private static final int[] ROW_YS = ManualLayout.ROW_YS;

    // ── 机器列表的行槽（4 个固定槽、可滚动；生成脚本 MROW_* 同一组）──────────
    private static final int MROW_X = ManualLayout.MROW_X;
    private static final int MROW_W = ManualLayout.MROW_W;
    private static final int MROW_H = ManualLayout.MROW_H;
    private static final int[] MROW_YS = ManualLayout.MROW_YS;

    /** 标题带（纹理坐标）：底图上那条炭色横条。 */
    private static final int HEAD_TOP = ManualLayout.HEAD_TOP;
    private static final int HEAD_H = ManualLayout.HEAD_H;

    /** 叶子页「返回」热区（纹理坐标）—— 标题带正下方那一行。 */
    private static final int BACK_X = ManualLayout.BACK_X;
    private static final int BACK_Y = ManualLayout.BACK_Y;
    private static final int BACK_W = ManualLayout.BACK_W;
    private static final int BACK_H = ManualLayout.BACK_H;

    /**
     * 🔴 <b>机器列表页</b>的「返回主页」热区（纹理坐标）—— <b>页面底部留白</b>。
     * 旧代码在列表页复用了上面的 {@link #BACK_X}…（＝叶子页那一行），
     * 而第一行「光刻机」正好也起于 y=26 ⇒ 返回热区被第一行整块吞掉。
     * 见 {@link ManualLayout#LIST_BACK_X}。
     */
    private static final int LIST_BACK_X = ManualLayout.LIST_BACK_X;
    private static final int LIST_BACK_Y = ManualLayout.LIST_BACK_Y;
    private static final int LIST_BACK_W = ManualLayout.LIST_BACK_W;
    private static final int LIST_BACK_H = ManualLayout.LIST_BACK_H;

    /** 占位行（纹理坐标，居中画）。 */
    private static final int PLACEHOLDER_Y = ManualLayout.PLACEHOLDER_Y;

    // ── 内容页正文视口 + 滚动（全部几何在 ManualLayout）────────────────────
    //  🔴 2026-10-05：内容页改成「模块」模型（一屏 ≤ 4 个模块）后，本类只还需要
    //     视口左上 x / 宽 / 行槽数三样；行高与视口顶端 y 由 ManualLayout 的
    //     contentLabelY(slot) 内部消化（原来那两个别名没人用了，已删）。
    private static final int CONTENT_X = ManualLayout.CONTENT_X;
    private static final int CONTENT_W = ManualLayout.CONTENT_W;
    private static final int VISIBLE_LINES = ManualLayout.VISIBLE_LINES;

    private static final int SCROLL_UP_X = ManualLayout.SCROLL_UP_X;
    private static final int SCROLL_UP_Y = ManualLayout.SCROLL_UP_Y;
    private static final int SCROLL_UP_W = ManualLayout.SCROLL_UP_W;
    private static final int SCROLL_UP_H = ManualLayout.SCROLL_UP_H;

    private static final int SCROLL_DOWN_X = ManualLayout.SCROLL_DOWN_X;
    private static final int SCROLL_DOWN_Y = ManualLayout.SCROLL_DOWN_Y;
    private static final int SCROLL_DOWN_W = ManualLayout.SCROLL_DOWN_W;
    private static final int SCROLL_DOWN_H = ManualLayout.SCROLL_DOWN_H;

    private static final int SCROLL_INFO_X = ManualLayout.SCROLL_INFO_X;
    private static final int SCROLL_INFO_Y = ManualLayout.SCROLL_INFO_Y;
    private static final int SCROLL_INFO_W = ManualLayout.SCROLL_INFO_W;
    private static final int SCROLL_INFO_H = ManualLayout.SCROLL_INFO_H;

    // ── 机器列表页的固定页脚（返回主页 / 上一屏 / 下一屏 / 指示）────────────
    private static final int MLIST_UP_X = ManualLayout.MLIST_UP_X;
    private static final int MLIST_UP_Y = ManualLayout.MLIST_UP_Y;
    private static final int MLIST_UP_W = ManualLayout.MLIST_UP_W;
    private static final int MLIST_UP_H = ManualLayout.MLIST_UP_H;
    private static final int MLIST_DOWN_X = ManualLayout.MLIST_DOWN_X;
    private static final int MLIST_DOWN_Y = ManualLayout.MLIST_DOWN_Y;
    private static final int MLIST_DOWN_W = ManualLayout.MLIST_DOWN_W;
    private static final int MLIST_DOWN_H = ManualLayout.MLIST_DOWN_H;
    private static final int MLIST_INFO_X = ManualLayout.MLIST_INFO_X;
    private static final int MLIST_INFO_Y = ManualLayout.MLIST_INFO_Y;
    private static final int MLIST_INFO_W = ManualLayout.MLIST_INFO_W;
    private static final int MLIST_INFO_H = ManualLayout.MLIST_INFO_H;

    // ── 颜色（ARGB）────────────────────────────────────────────────────
    private static final int COL_TITLE = 0xFFF2EEE3;         // 炭带上的字：纸白
    private static final int COL_LABEL = 0xFF26231F;         // 纸面上的字：暖炭
    private static final int COL_BRASS = 0xFFC9A24A;
    private static final int COL_HOVER_FILL = 0x33C9A24A;    // 悬停：半透明黄铜
    private static final int COL_HINT = 0xFF4A453E;
    private static final int COL_DISABLED = 0xFF8A8578;      // 滚到头时按钮的哑色

    /**
     * <b>四个入口</b>，顺序 = 用户口述顺序（矿物 / 机制 / 模组简介 / 机器搭建）。
     * 🔴 只放翻译键 —— 叶子页下一轮才填，这里全是空壳。
     */
    private static final String[] SECTION_KEYS = {
            "gui.unit_operations.manual.entry.ores",
            "gui.unit_operations.manual.entry.mechanics",
            "gui.unit_operations.manual.entry.mods",
            "gui.unit_operations.manual.entry.machines",
    };

    /** 「机器搭建」入口的下标 —— 它是两级的那一支（列表 → 某台机器）。 */
    private static final int MACHINES_ENTRY = 3;

    /**
     * 「矿物」入口的下标 —— <b>2026-11-23 起它也是一个内容页</b>（10 个模块，
     * 内容键在 {@link ManualLayout#mineralContentKeys()}）。
     * <p>它只有一级（直接进内容页、没有列表），所以不需要 machine 下标那一维；
     * 复用机器 / 机制页的 {@link ManualLayout#PAGE_MACHINE} 几何与滚动。
     */
    private static final int MINERALS_ENTRY = 0;

    /**
     * 「机制」入口的下标 —— <b>2026-10-05 起它也是一个内容页</b>（讲混合气，
     * 内容键在 {@link ManualLayout#mechanicsContentKeys()}）。
     * <p>它只有一级（直接进内容页、没有列表），所以不需要 machine 下标那一维。
     */
    private static final int MECHANICS_ENTRY = 1;

    /**
     * <b>十七页机器内容</b>，顺序照用户原话（光刻机 / 机床 / 车床 / 电解池 / 化学反应池），
     * 2026-10-03 追加<b>气体分离器</b>，2026-11-21 追加<b>显影 / 刻蚀 / 封装 / 电子束直写工位</b>、
     * 芯片产线章节 5 页，F11c-3 再追加<b>区域熔炼炉 / 直拉单晶炉</b>。
     * <p>🔴 顺序必须与 {@code ManualLayout.MACHINE_CONTENT_KEYS} 逐字对应
     * （自测第 41 组用「列表行数 = 机器页数」钉住两者等长）。
     * <p>🔸 第 6 台（2026-12-27 第 5 期起）是灌装台，标题键
     * {@code gui.unit_operations.manual.machine.bottling_station}。
     */
    private static final String[] MACHINE_KEYS = {
            "gui.unit_operations.manual.machine.lithography",
            "gui.unit_operations.manual.machine.machine_tool",
            "gui.unit_operations.manual.machine.lathe",
            "gui.unit_operations.manual.machine.electrolysis_pool",
            "gui.unit_operations.manual.machine.chemistry_pool",
            "gui.unit_operations.manual.machine.bottling_station",
            // 🔴 2026-11-21 追加芯片链三工位（顺序必须与
            //    ManualLayout.MACHINE_CONTENT_KEYS 末尾三组一致）。
            "gui.unit_operations.manual.machine.develop_station",
            "gui.unit_operations.manual.machine.etch_station",
            "gui.unit_operations.manual.machine.package_station",
            // 🔴 2026-11-21 再追加第 10 台：电子束直写工位（与
            //    ManualLayout.MACHINE_CONTENT_KEYS 末尾同名数组一致）。
            "gui.unit_operations.manual.machine.mask_writer",
            // 🔴 2026-11-21 芯片产线章节：总览 + 上游 / 前道 / 掩膜 / 后道。
            //    顺序必须与 ManualLayout.MACHINE_CONTENT_KEYS 末尾五组一致。
            "gui.unit_operations.manual.machine.chip_line",
            "gui.unit_operations.manual.machine.chip_line_upstream",
            "gui.unit_operations.manual.machine.chip_line_frontend",
            "gui.unit_operations.manual.machine.chip_line_mask",
            "gui.unit_operations.manual.machine.chip_line_backend",
            // 🔴 2026-11-21 F11c-3 追加两台竖炉页（顺序必须与
            //    ManualLayout.MACHINE_CONTENT_KEYS 末尾的 ZONE_REFINER / CRYSTAL_PULLER 一致）。
            "gui.unit_operations.manual.machine.zone_refiner",
            "gui.unit_operations.manual.machine.crystal_puller",
            // 🔴 2026-12-27 追加最后两页：晶体管计算机 / 研究系统（顺序必须与
            //    ManualLayout.MACHINE_CONTENT_KEYS 末尾同名数组一致）。
            "gui.unit_operations.manual.machine.transistor_computer",
            "gui.unit_operations.manual.machine.research_system",
            // 🔴 2026-12-27 末尾再追加第 20 页：1980 年代小型机。
            "gui.unit_operations.manual.machine.minicomputer",
            // 🔴 2026-12-28 第 21 页：计算设备新架构 v6 + 后期维护。
            "gui.unit_operations.manual.machine.computer_architecture",
            // 🔴 2026-12-28 第 22 页：木质研究桌。
            "gui.unit_operations.manual.machine.research_desk",
            // 🔴 2026-12-28 第 23 页：终局材料与奇观。
            "gui.unit_operations.manual.machine.endgame_materials",
            // 🔴 2026-12-29 第 24 页：火力发电机组。
            "gui.unit_operations.manual.machine.thermal_power",
            // 🔴 2026-12-29 第 25 页：氢氧燃料电池发电机组。
            "gui.unit_operations.manual.machine.fuel_cell_plant",
            // 🔴 2026-12-29 第 26 页：太阳能光伏电站。
            "gui.unit_operations.manual.machine.solar_pv_plant",
    };

    /** 当前入口：{@code -1} = 主页；{@code 0..3} = 第 i 个入口。 */
    private int section = -1;
    /** 当前机器（只在 {@link #MACHINES_ENTRY} 这一支下有意义）：{@code -1} = 列表页。 */
    private int machine = -1;
    /** 机器内容页的滚动位置 = 第一行可见的「显示行」下标（0 = 顶部）。 */
    private int scroll;

    /** 书本左上角（屏幕坐标，按 {@link #BOOK_W}/{@link #BOOK_H} 居中）。 */
    private int leftPos;
    private int topPos;

    /** 标题 —— 界面上那行字我们自己画，这里只给旁白用。 */
    public ManualScreen() {
        super(Component.translatable("gui.unit_operations.manual.title"));
    }

    @Override
    protected void init() {
        super.init();
        this.leftPos = (this.width - BOOK_W) / 2;
        this.topPos = (this.height - BOOK_H) / 2;
    }

    // ══════════════════════════════════════════════════════════════════════
    //  当前是哪一页
    // ══════════════════════════════════════════════════════════════════════

    private boolean atHome() {
        return this.section < 0;
    }

    private boolean atMachineList() {
        return this.section == MACHINES_ENTRY && this.machine < 0;
    }

    /** 是不是「某台机器的内容页」（带正文与滚动），区别于其它叶子页（仍是占位）。 */
    private boolean atMachineContent() {
        return this.section == MACHINES_ENTRY && this.machine >= 0;
    }

    /**
     * 是不是「矿物」内容页（2026-11-23 新增）—— 主页入口 0，10 个模块，
     * 与机器 / 机制内容页<b>共用同一套几何与滚动</b>
     * （{@link ManualLayout#PAGE_MACHINE}），区别只在正文键表与「返回主页」文案。
     */
    private boolean atMineralContent() {
        return this.section == MINERALS_ENTRY && this.machine < 0;
    }

    /**
     * 是不是「机制」内容页（2026-10-05 新增，讲混合气）—— 与机器内容页
     * <b>共用同一套几何与滚动</b>（{@link ManualLayout#PAGE_MACHINE}），
     * 区别只在「返回」的文案（返回主页 / 返回列表）与正文键表。
     */
    private boolean atMechanicsContent() {
        return this.section == MECHANICS_ENTRY && this.machine < 0;
    }

    /** 三支内容页任意一支（几何 / 滚动 / 滚轮都按它分支）。 */
    private boolean atAnyContent() {
        return atMachineContent() || atMechanicsContent() || atMineralContent();
    }

    /**
     * 当前内容页的正文键表（<b>一个键 = 一个模块</b>）。
     * <p>🔴 三支各有各的键表：机器页读 {@code MACHINE_KEYS[machine]},
     * 矿物页读 {@link ManualLayout#mineralContentKeys()}，
     * 机制页读 {@link ManualLayout#mechanicsContentKeys()}。
     * 在非内容页调它会抛（别把「当前机器号」当默认值用）。
     */
    private String[] contentKeys() {
        if (atMineralContent()) {
            return ManualLayout.mineralContentKeys();
        }
        return atMechanicsContent()
                ? ManualLayout.mechanicsContentKeys()
                : ManualLayout.contentKeys(this.machine);
    }

    /** 当前页的标题翻译键。 */
    private String titleKey() {
        if (atHome()) {
            return "gui.unit_operations.manual.title";
        }
        if (this.section == MACHINES_ENTRY && this.machine >= 0) {
            return MACHINE_KEYS[this.machine];
        }
        return SECTION_KEYS[this.section];
    }

    /** 当前页用的底图。 */
    private ResourceLocation texture() {
        if (atHome()) {
            return HOME_TEXTURE;
        }
        return atMachineList() ? MACHINES_TEXTURE : PAGE_TEXTURE;
    }

    // ══════════════════════════════════════════════════════════════════════
    //  坐标换算：纹理坐标 ⇄ 屏幕坐标（都用整数，避免 0.5 像素的描边毛刺）
    // ══════════════════════════════════════════════════════════════════════

    private int sx(int texX) {
        return this.leftPos + (texX - BOOK_U);
    }

    private int sy(int texY) {
        return this.topPos + (texY - BOOK_V);
    }

    private int texX(double screenX) {
        return (int) (screenX - this.leftPos) + BOOK_U;
    }

    private int texY(double screenY) {
        return (int) (screenY - this.topPos) + BOOK_V;
    }

    private boolean inRect(int tx, int ty, int x, int y, int w, int h) {
        return tx >= x && tx < x + w && ty >= y && ty < y + h;
    }

    // ══════════════════════════════════════════════════════════════════════
    //  绘制
    // ══════════════════════════════════════════════════════════════════════

    /**
     * <b>画背景</b> —— 照原版 {@code BookViewScreen} 的做法：先压一层透明底色，
     * 再 1:1 贴当前页的底图（7 参 {@code blit} 就是 1:1，见记忆 mc-gui-blit-overload）。
     */
    @Override
    public void renderBackground(GuiGraphics g, int mouseX, int mouseY, float partialTick) {
        this.renderTransparentBackground(g);
        g.blit(texture(), this.leftPos, this.topPos, BOOK_U, BOOK_V, BOOK_W, BOOK_H);
    }

    /** 画完整一屏：底图（super）→ 标题 → 内容。 */
    @Override
    public void render(GuiGraphics g, int mouseX, int mouseY, float partialTick) {
        super.render(g, mouseX, mouseY, partialTick);
        drawTitle(g);
        int tx = texX(mouseX);
        int ty = texY(mouseY);
        if (atHome()) {
            drawList(g, tx, ty, ROW_X, ROW_W, ROW_H, ROW_YS, SECTION_KEYS);
        } else if (atMachineList()) {
            drawMachineList(g, tx, ty);
        } else if (atAnyContent()) {
            // 机器页 → 「返回列表」；机制页是一级、直接回主页。
            drawBack(g, tx, ty, BACK_X, BACK_Y, BACK_W, BACK_H, atMachineContent()
                    ? "gui.unit_operations.manual.back_list"
                    : "gui.unit_operations.manual.back_home");
            drawMachineContent(g, tx, ty);
        } else {
            drawBack(g, tx, ty, BACK_X, BACK_Y, BACK_W, BACK_H, this.machine >= 0
                    ? "gui.unit_operations.manual.back_list"
                    : "gui.unit_operations.manual.back_home");
            drawCentered(g, Component.translatable("gui.unit_operations.manual.placeholder"),
                    this.leftPos + BOOK_W / 2, this.sy(PLACEHOLDER_Y), COL_HINT);
        }
    }

    /** 标题带上的页名（居中，纸白色）。 */
    private void drawTitle(GuiGraphics g) {
        drawCentered(g, manualComponent(titleKey()),
                this.leftPos + BOOK_W / 2,
                this.sy(HEAD_TOP) + (HEAD_H - 8) / 2, COL_TITLE);
    }

    /**
     * 手册文案的取用口径：<b>lang 优先，中文兜底第二</b>。
     *
     * <p>F4（本波）不许改 lang；新加的「芯片产线」页把中文兜底放在
     * {@link ManualLayout#fallbackText}。lang 里一旦补上同名键，
     * {@code translatableWithFallback} 自动改用翻译 —— 代码不用再动。
     *
     * @param key 手册文案键
     * @return 可绘制的文本组件
     */
    private static Component manualComponent(String key) {
        String fallback = ManualLayout.fallbackText(key);
        return fallback == null
                ? Component.translatable(key)
                : Component.translatableWithFallback(key, fallback);
    }

    /**
     * 一组可点条目 + 悬停高亮。
     * <p>🔴 文字的 y 一律走 {@link ManualLayout#labelY}（竖直居中）——
     * <b>这里不许自己算 {@code (h - 8) / 2}</b>：算错一次就是用户报的
     * 「背景框与文字没对齐」（自测第 42 组有源码级窄检查盯这句）。
     */
    private void drawList(GuiGraphics g, int tx, int ty,
                          int x, int w, int h, int[] ys, String[] keys) {
        for (int i = 0; i < ys.length; i++) {
            if (inRect(tx, ty, x, ys[i], w, h)) {
                hover(g, x, ys[i], w, h);
            }
            g.drawString(this.font, manualComponent(keys[i]),
                    this.sx(x + 16), this.sy(ManualLayout.labelY(ys[i], h)), COL_LABEL, false);
        }
    }

    /**
     * <b>机器列表页</b>：4 个<b>固定</b>行槽（滚的是"哪几台"，不是槽位）+ 固定页脚。
     * <p>🔴 槽位固定 ⇒ 自测判这 4 个槽就等于判<b>所有滚动状态</b>（同内容页那套推理）。
     * <p>🔴 页脚（返回主页 / 上一屏 / 下一屏 / 指示）**不跟着滚**：滚到第 10 台时
     * 仍然一眼看得见、点得到"返回主页"。
     */
    private void drawMachineList(GuiGraphics g, int tx, int ty) {
        int count = MACHINE_KEYS.length;
        int max = ManualLayout.machineListMaxScroll(count);
        if (this.scroll > max) {
            this.scroll = max;
        }
        if (this.scroll < 0) {
            this.scroll = 0;
        }
        for (int slot = 0; slot < ManualLayout.machineListVisibleRows(); slot++) {
            int idx = ManualLayout.machineListIndex(this.scroll, slot);
            if (idx >= count) {
                break;                      // 后面的槽没东西可画（最后一屏不满）
            }
            int[] r = ManualLayout.machineListRowRect(slot);
            if (inRect(tx, ty, r[0], r[1], r[2], r[3])) {
                hover(g, r[0], r[1], r[2], r[3]);
            }
            g.drawString(this.font, manualComponent(MACHINE_KEYS[idx]),
                    this.sx(r[0] + 16), this.sy(ManualLayout.labelY(r[1], r[3])),
                    COL_LABEL, false);
        }
        drawBack(g, tx, ty, LIST_BACK_X, LIST_BACK_Y, LIST_BACK_W, LIST_BACK_H,
                "gui.unit_operations.manual.back_home");
        drawScrollButton(g, tx, ty, MLIST_UP_X, MLIST_UP_Y, MLIST_UP_W, MLIST_UP_H,
                true, this.scroll > 0);
        drawScrollButton(g, tx, ty, MLIST_DOWN_X, MLIST_DOWN_Y, MLIST_DOWN_W, MLIST_DOWN_H,
                false, this.scroll < max);
        drawCentered(g, Component.literal((this.scroll + 1) + "/" + Math.max(count, 1)),
                this.sx(MLIST_INFO_X + MLIST_INFO_W / 2),
                this.sy(ManualLayout.labelY(MLIST_INFO_Y, MLIST_INFO_H)), COL_HINT);
    }

    /** 「返回上一层」：黄铜左向三角 + 文案（不靠字体里的箭头字形）。热区由调用方给。 */
    private void drawBack(GuiGraphics g, int tx, int ty, int x, int y, int w, int h, String key) {
        if (inRect(tx, ty, x, y, w, h)) {
            hover(g, x, y, w, h);
        }
        int ax = this.sx(x + 4);
        int ay = this.sy(y + 3);
        g.fill(ax, ay + 3, ax + 5, ay + 4, COL_BRASS);
        g.fill(ax + 1, ay + 2, ax + 5, ay + 5, COL_BRASS);
        g.fill(ax + 2, ay + 1, ax + 5, ay + 6, COL_BRASS);
        g.fill(ax + 3, ay, ax + 5, ay + 7, COL_BRASS);
        g.drawString(this.font, Component.translatable(key),
                this.sx(x + 12), this.sy(ManualLayout.labelY(y, h)), COL_LABEL, false);
    }

    // ══════════════════════════════════════════════════════════════════════
    //  机器内容页：正文（自动折行）+ 滚动
    // ══════════════════════════════════════════════════════════════════════
    //
    //  🔴 几何（视口 / 行高 / 行槽 / 两个滚动热区 / 指示框）全部读 ManualLayout
    //     —— 自测与这里读的是同一组数字，杜绝「判据量的是副本」。

    /**
     * 当前内容页的正文，<b>按模块分组</b>：一个模块 = 一个 lang 键（文字模块）
     * 或一图片模块键（{@link ManualLayout#IMAGE_KEY_PREFIX}），键内按视口宽度
     * {@link #CONTENT_W} <b>自动折行</b>。
     * <p>折行交给原版字体（{@code Font#split}）⇒ 中英混排、不同字宽都能对齐；
     * 每帧算一次（每页几个模块）开销可忽略。
     * <p>🔴 <b>为什么不拍平成一张行表</b>：用户口径「一页最多四个模块」是按
     * <b>模块</b>数的 —— 拍平之后就没法回答"这一屏摆到了第几个模块"，
     * 于是"最多四个"这条规则就<b>落不到判据射程里</b>。
     * <p>🔴 <b>2026-10-06 新增图片模块</b>：图片模块没有文字，占位见 {@link #moduleLines}。
     */
    private List<List<FormattedCharSequence>> contentModules() {
        List<List<FormattedCharSequence>> out = new ArrayList<>();
        for (String key : contentKeys()) {
            out.add(moduleLines(key));
        }
        return out;
    }

    /**
     * 一个模块折行后占几行 —— <b>文字模块</b>走 {@code Font#split}；
     * <b>图片模块</b>给 {@link ManualLayout#imageModuleLines()} 个空行当占位
     * （它的"高度"就是满屏）。
     * <p>🔴 图片模块<b>没有</b>可画的文字 ⇒ 占位用 {@link FormattedCharSequence#EMPTY}
     * （绘制端靠 {@link ManualLayout#isImageKey} 分流，根本不会去画这些空行）。
     */
    private List<FormattedCharSequence> moduleLines(String key) {
        if (ManualLayout.isImageKey(key)) {
            List<FormattedCharSequence> blank = new ArrayList<>();
            for (int i = 0; i < ManualLayout.imageModuleLines(); i++) {
                blank.add(FormattedCharSequence.EMPTY);
            }
            return blank;
        }
        return this.font.split(manualComponent(key), CONTENT_W);
    }

    /** 每个模块折行后占几行（喂给 {@link ManualLayout#moduleStartSlots}）。 */
    private int[] contentLineCounts(List<List<FormattedCharSequence>> modules) {
        int[] counts = new int[modules.size()];
        for (int i = 0; i < counts.length; i++) {
            counts[i] = modules.get(i).size();
        }
        return counts;
    }

    /** 滚到最底时本屏第一个模块的下标（不足一屏时为 0）。 */
    private int maxScroll() {
        return ManualLayout.maxModuleScroll(contentModules().size());
    }

    /**
     * 内容页「上翻 / 下翻」一屏走几个模块 = <b>本屏实际摆下的模块数</b>（至少 1）。
     * <p>🔴 不能写死 {@link ManualLayout#MAX_MODULES_PER_PAGE}：正文长的模块一屏
     * 摆不满 4 个（比如 3 个）—— 那时按 4 走会从 0 直接跳到 4，<b>把第 4 个模块整个
     * 跳过去</b>（玩家永远看不到它开头那一屏）。
     */
    private int pageStep() {
        List<List<FormattedCharSequence>> modules = contentModules();
        return Math.max(1, ManualLayout.visibleModuleCount(
                contentLineCounts(modules), this.scroll));
    }

    /**
     * 把滚动位置夹回合法区间（换页 / 窗口变化后都可能越界）。
     * <p>🔴 <b>两页各有各的上界</b>：机器列表看的是"几台机器"，内容页看的是"第几个模块"。
     * 用错一边的症状是「滚不到最后一台 / 最后一个模块」或
     * 「列表页去问内容页要模块数」（后者会直接抛）。
     */
    private void clampScroll() {
        int max = atMachineList()
                ? ManualLayout.machineListMaxScroll(MACHINE_KEYS.length)
                : maxScroll();
        if (this.scroll > max) {
            this.scroll = max;
        }
        if (this.scroll < 0) {
            this.scroll = 0;
        }
    }

    /**
     * 画一屏正文（<b>最多 {@link ManualLayout#MAX_MODULES_PER_PAGE} 个模块</b>）
     * + 两个滚动按钮 + 位置指示。
     * <p>🔴 摆哪几个模块、各自从第几个行槽开始，全部由纯类
     * {@link ManualLayout#moduleStartSlots} 决定（自测喂合成折行数验过
     * 「一屏 ≤ 4 个」）—— 本方法<b>不</b>自己写装箱算式。
     */
    private void drawMachineContent(GuiGraphics g, int tx, int ty) {
        List<List<FormattedCharSequence>> modules = contentModules();
        int count = modules.size();
        int max = ManualLayout.maxModuleScroll(count);
        if (this.scroll > max) {
            this.scroll = max;
        }
        if (this.scroll < 0) {
            this.scroll = 0;
        }

        // 第 k 个可见模块 = 总第 scroll + k 个（装箱不跳号）。
        int[] starts = ManualLayout.moduleStartSlots(contentLineCounts(modules), this.scroll);
        String[] keys = contentKeys();
        for (int k = 0; k < starts.length; k++) {
            int moduleIndex = this.scroll + k;
            // 🔴 图片模块：画图（占满本模块的行槽框），不画文字。
            if (ManualLayout.isImageKey(keys[moduleIndex])) {
                drawContentImage(g, keys[moduleIndex], starts[k]);
                continue;
            }
            List<FormattedCharSequence> module = modules.get(moduleIndex);
            for (int j = 0; j < module.size(); j++) {
                int slot = starts[k] + j;
                if (slot >= VISIBLE_LINES) {
                    break;      // 模块比一屏还高（异常数据）：按槽截断，不画到页脚上
                }
                g.drawString(this.font, module.get(j),
                        this.sx(CONTENT_X), this.sy(ManualLayout.contentLabelY(slot)),
                        COL_LABEL, false);
            }
        }

        boolean canUp = this.scroll > 0;
        boolean canDown = this.scroll < max;
        drawScrollButton(g, tx, ty, SCROLL_UP_X, SCROLL_UP_Y, SCROLL_UP_W, SCROLL_UP_H, true, canUp);
        drawScrollButton(g, tx, ty, SCROLL_DOWN_X, SCROLL_DOWN_Y, SCROLL_DOWN_W, SCROLL_DOWN_H,
                false, canDown);

        // 指示读的是「第几个模块 / 共几个模块」——与用户口径同一维（模块，不是行）。
        Component info = Component.literal((this.scroll + 1) + " / " + Math.max(count, 1));
        drawCentered(g, info, this.sx(SCROLL_INFO_X + SCROLL_INFO_W / 2),
                this.sy(ManualLayout.labelY(SCROLL_INFO_Y, SCROLL_INFO_H)), COL_HINT);
    }

    /**
     * <b>画一个图片模块</b>（2026-10-06 新增）—— 图占满本模块的行槽框，<b>等比缩放 + 居中</b>。
     *
     * <p>🔴 图源是 {@code textures/gui/} 下的<b>原图</b>（520×520 / 640×640）：
     * 尺寸与"该画多大"分别住在 {@link ManualLayout#imageSourceWidth} 与
     * {@link ManualLayout#fitRect}（纯类，离线可验）；这里只做坐标换算 + 一次缩放 blit
     * —— <b>不重采样文件、不在渲染层写死尺寸</b>。
     * <p>🔴 用的是 11 参 {@code blit}（{@code x,y,w,h} = 目标框，后 4 个 = 源框 / 源画布），
     * 它就是「把整张源图缩放进目标框」。7 参那条（1:1）在这里<b>不能用</b>
     * —— 图比视口大得多（见记忆 {@code mc-gui-blit-overload}）。
     *
     * @param g         绘制上下文
     * @param key       图片模块键（{@link ManualLayout#IMAGE_KEY_PREFIX} + 短名）
     * @param startSlot 该模块的起始行槽
     */
    private void drawContentImage(GuiGraphics g, String key, int startSlot) {
        ResourceLocation tex = rl(ManualLayout.imageResourcePath(key));
        int srcW = ManualLayout.imageSourceWidth(key);
        int srcH = ManualLayout.imageSourceHeight(key);
        int[] fit = ManualLayout.fitRect(ManualLayout.imageModuleRect(startSlot), srcW, srcH);
        g.blit(tex, this.sx(fit[0]), this.sy(fit[1]), fit[2], fit[3],
                0.0F, 0.0F, srcW, srcH, srcW, srcH);
    }

    /**
     * 一个滚动按钮：黄铜三角（向上 / 向下）+ 悬停高亮；滚到头时画成哑色、不响应 hover。
     *
     * @param up      画向上的三角吗
     * @param enabled 这个方向还能滚吗
     */
    private void drawScrollButton(GuiGraphics g, int tx, int ty, int x, int y, int w, int h,
                                  boolean up, boolean enabled) {
        if (enabled && inRect(tx, ty, x, y, w, h)) {
            hover(g, x, y, w, h);
        }
        int cx = this.sx(x + w / 2);
        int cy = this.sy(y + h / 2);
        int col = enabled ? COL_BRASS : COL_DISABLED;
        for (int r = 0; r < 5; r++) {
            if (up) {
                g.fill(cx - r, cy - 5 + r, cx + r + 1, cy - 4 + r, col);
            } else {
                g.fill(cx - r, cy + 4 - r, cx + r + 1, cy + 5 - r, col);
            }
        }
    }

    /** 悬停高亮：半透明黄铜铺底 + 1px 黄铜描边（纯 {@code fill}，不需要新贴图）。 */
    private void hover(GuiGraphics g, int x, int y, int w, int h) {
        int x0 = this.sx(x);
        int y0 = this.sy(y);
        g.fill(x0, y0, x0 + w, y0 + h, COL_HOVER_FILL);
        g.fill(x0 - 1, y0 - 1, x0 + w + 1, y0, COL_BRASS);
        g.fill(x0 - 1, y0 + h, x0 + w + 1, y0 + h + 1, COL_BRASS);
        g.fill(x0 - 1, y0, x0, y0 + h, COL_BRASS);
        g.fill(x0 + w, y0, x0 + w + 1, y0 + h, COL_BRASS);
    }

    private void drawCentered(GuiGraphics g, Component text, int centerX, int y, int color) {
        g.drawString(this.font, text, centerX - this.font.width(text) / 2, y, color, false);
    }

    // ══════════════════════════════════════════════════════════════════════
    //  交互
    // ══════════════════════════════════════════════════════════════════════

    /** 左键：主页点入口 → 下一层；列表点机器 → 机器页；叶子页点「返回」→ 上一层。 */
    @Override
    public boolean mouseClicked(double mouseX, double mouseY, int button) {
        if (button == 0) {
            int tx = texX(mouseX);
            int ty = texY(mouseY);
            if (atHome()) {
                for (int i = 0; i < ROW_YS.length; i++) {
                    if (inRect(tx, ty, ROW_X, ROW_YS[i], ROW_W, ROW_H)) {
                        this.section = i;
                        this.machine = -1;    // 入口 0（矿物）/ 1（机制）/ 3（机器列表）都是列表或一级内容页
                        this.scroll = 0;      // 进任何一层都从顶上开始
                        return true;
                    }
                }
            } else if (atMachineList()) {
                for (int slot = 0; slot < ManualLayout.machineListVisibleRows(); slot++) {
                    int[] r = ManualLayout.machineListRowRect(slot);
                    if (inRect(tx, ty, r[0], r[1], r[2], r[3])) {
                        int idx = ManualLayout.machineListIndex(this.scroll, slot);
                        if (idx < MACHINE_KEYS.length) {
                            this.machine = idx;
                            this.scroll = 0;      // 进新页永远从顶上开始
                        }
                        return true;
                    }
                }
                if (inRect(tx, ty, LIST_BACK_X, LIST_BACK_Y, LIST_BACK_W, LIST_BACK_H)) {
                    // 🔴 2026-10-06：返回键**只此一路**（ESC 已改成直接关书，不再走这里）。
                    // 沿革（旧注释逐字留此，可核对）：
                    //   goUpOneLevel();      // 🔴 与 ESC 走同一个函数（不许各写一套）
                    goUpOneLevel();
                    return true;
                }
                if (inRect(tx, ty, MLIST_UP_X, MLIST_UP_Y, MLIST_UP_W, MLIST_UP_H)) {
                    this.scroll -= ManualLayout.machineListVisibleRows();
                    clampScroll();
                    return true;
                }
                if (inRect(tx, ty, MLIST_DOWN_X, MLIST_DOWN_Y, MLIST_DOWN_W, MLIST_DOWN_H)) {
                    this.scroll += ManualLayout.machineListVisibleRows();
                    clampScroll();
                    return true;
                }
            } else if (atAnyContent()) {
                // 🔴 两个滚动热区排在返回之前判（本页三者两两不相交，次序其实无碍）。
                // 🔴 「上翻 / 下翻」一屏 = **本屏实际摆下的模块数**（长模块会不足 4 个）
                //    —— 用固定的 4 会**跳过一个模块**（3 个一屏时 0→4 跳过第 4 个）。
                if (inRect(tx, ty, SCROLL_UP_X, SCROLL_UP_Y, SCROLL_UP_W, SCROLL_UP_H)) {
                    this.scroll -= pageStep();
                    clampScroll();
                    return true;
                }
                if (inRect(tx, ty, SCROLL_DOWN_X, SCROLL_DOWN_Y, SCROLL_DOWN_W, SCROLL_DOWN_H)) {
                    this.scroll += pageStep();
                    clampScroll();
                    return true;
                }
                if (inRect(tx, ty, BACK_X, BACK_Y, BACK_W, BACK_H)) {
                    goUpOneLevel();
                    return true;
                }
            } else if (inRect(tx, ty, BACK_X, BACK_Y, BACK_W, BACK_H)) {
                goUpOneLevel();
                return true;
            }
        }
        return super.mouseClicked(mouseX, mouseY, button);
    }

    /**
     * <b>滚轮</b>：机器内容页一次滚一行（上滚减、下滚加），夹在合法区间里。
     * <p>返回 {@code true} 表示这次滚轮被本屏吃掉了（不往下传给别的控件）。
     */
    @Override
    public boolean mouseScrolled(double mouseX, double mouseY, double scrollX, double scrollY) {
        if (scrollY != 0.0D && (atAnyContent() || atMachineList())) {
            // 内容页滚一个**模块**（不是一行）；列表页滚一台机器。两页的上界不同，
            // 由 clampScroll 分别夹取。
            this.scroll += scrollY > 0.0D ? -1 : 1;
            clampScroll();
            return true;
        }
        return super.mouseScrolled(mouseX, mouseY, scrollX, scrollY);
    }

    /*
     * <b>🔴 2026-10-06：ESC 直接关书 —— 本类不再覆写 {@code keyPressed}。</b>
     *
     * <p>用户原话（逐字）：「工法手册的 esc 是直接关书，而不是返回上级，我要这个，
     * 而不是现在游戏内的是返回上级」
     * ⇒ 逐层返回只走画出来的底部「返回」按钮（goUpOneLevel）；
     * ESC 一律交给原版 Screen#keyPressed 的分支
     * （{@code Screen.java:130}：keyCode == 256 && shouldCloseOnEsc() → onClose()）。
     *
     * <p>🔴 为什么必须连 shouldCloseOnEsc 一起放开：原版 ESC 的唯一路是
     * keyPressed → shouldCloseOnEsc() → onClose()
     * （KeyboardHandler:411 只调 screen.keyPressed，没有旁路）——
     * 只删这个覆写、不放开 shouldCloseOnEsc ⇒ 按了没反应（卡住不关书）。
     *
     * <p>沿革（旧 javadoc 逐字留此，可核对）：
     * 「<b>ESC 的两段式/三段式行为</b>：叶子页 → 上一层；机器列表 → 主页；主页 → 关书
     * （走 {@code super} 的 {@code shouldCloseOnEsc} 分支）。🔴 不覆写的话，
     * 在任意一层按 ESC 都会直接关书，读者回不去目录。」
     * 以及<b>被删掉</b>的那个覆写体：
     * <pre>
     *   @Override
     *   public boolean keyPressed(int keyCode, int scanCode, int modifiers) {
     *       if (keyCode == 256) {                        // 256 = GLFW_KEY_ESCAPE
     *           if (!atHome()) {
     *               goUpOneLevel();
     *               return true;
     *           }
     *       }
     *       return super.keyPressed(keyCode, scanCode, modifiers);
     *   }
     * </pre>
     * —— 旧行为（ESC 逐层返回）来自上一轮交接单
     * （交接-20261004-待测试清单-第四批.md）把期望写成"与底部返回键一致"；
     * 本轮已推翻：ESC = 关书，底部返回键 = 逐层回。
     */

    /**
     * 往回走一层：机器页 → 机器列表 → 主页。
     * <p>🔴 <b>只有这一处实现</b>：画出来的底部「返回」按钮调它
     * —— 两条路径不许各写一套（用户报的 ESC bug 就死在这里）。
     * <p>🔴 <b>2026-10-06 更正</b>：<b>ESC 不再走这里</b>（ESC 改成直接关书）。
     * 沿革（旧句逐字留此，可核对）：「🔴 <b>只有这一处实现</b>：ESC（{@code #keyPressed}）
     * 与画出来的返回按钮都调它 —— 两条路径不许各写一套（用户报的 ESC bug 就死在这里）。」
     * —— ESC 那一支已随 {@code keyPressed} 覆写一起删除。
     * <p>真正的状态转移在纯类 {@link ManualLayout#upOneLevel}（离线可穷举验证）。
     */
    private void goUpOneLevel() {
        int[] next = ManualLayout.upOneLevel(this.section, this.machine);
        this.section = next[0];
        this.machine = next[1];
        this.scroll = 0;          // 离开内容页 ⇒ 位置复位，下次进来从顶上开始
    }

    /**
     * <b>ESC 允不允许直接把书关掉</b> —— <b>2026-10-06 起：恒允许</b>
     * （用户原话「工法手册的 esc 是直接关书，而不是返回上级」）。
     *
     * <p>🔴 核过原版 1.21.1：ESC 唯一的路是 {@code Screen#keyPressed}
     * （{@code Screen.java:130}：{@code keyCode == 256 && shouldCloseOnEsc()} → {@code onClose()}；
     * 且 {@code KeyboardHandler:411} 只调 {@code screen.keyPressed}，没有旁路）。
     * 本类<b>不再</b>覆写 {@code keyPressed} ⇒ ESC 直接落到原版这一支
     * ⇒ <b>本方法返回 {@code true} 就是"ESC 关书"的唯一闸</b>（见类里那段 2026-10-06 的说明）。
     *
     * <p>沿革（旧 javadoc 逐字留此，可核对）：「<b>ESC 允不允许直接把书关掉</b> ——
     * <b>只有主页允许</b>（用户口径：「按 esc 不是回到上一级，而是直接关闭」是 bug）。
     * …… ⇒ 这里两条闸都上：{@code #keyPressed} 自己处理非主页，
     * {@code #shouldCloseOnEsc} 兜住"任何别处问起"的情形。」
     * —— 上一轮把用户那句「按 esc 不是回到上一级，而是直接关闭」<b>读反了</b>
     * （当成 bug 描述），本轮更正：那句正是<b>期望</b>，代码已改到与它一致。
     */
    @Override
    public boolean shouldCloseOnEsc() {
        return ManualLayout.escClosesBook(this.section);
    }
}

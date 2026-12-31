/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import com.rog.unit_operations.block.FurnaceControl;
import com.rog.unit_operations.block.LithographyProcess;
import com.rog.unit_operations.block.ManualRunControl;
import com.rog.unit_operations.block.StationBalance;
import com.rog.unit_operations.block.StationKind;
import com.rog.unit_operations.client.gui.ClientResearchHint;
import com.rog.unit_operations.client.gui.ManualRunButton;
import com.rog.unit_operations.client.gui.StationGuiArt;
import com.rog.unit_operations.menu.ProcessStationMenu;
import com.rog.unit_operations.menu.StationGuiLayout;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.ItemStack;

/**
 * <b>19 个通用工位面板的画布（2026-12-26 定制化 GUI 实装）</b>。
 *
 * <h2>布局：独立双框（总高 240 逻辑像素，整屏居中）</h2>
 * <pre>
 *   机器 UI 面板   176/200/208 × 134（按工位；搪瓷仪表盘，StationGuiArt 静态美术）
 *   缝             10 px
 *   玩家物品栏     176 × 96（原版外观 #C6C6C6 + 原版槽位 + 深灰「物品栏」字，独立框）
 * </pre>
 * 几何常量在 {@link StationGuiLayout}，菜单与屏幕共用同一组。
 *
 * <h2>真实数据</h2>
 * 进度 / 能量 / 罐量 / 档位 / 芯片档位 / 状态 / 控制台 / 产能窗口 / 结构 / RPM / 芯片耐久
 * 全部来自 {@link ProcessStationMenu} 的 ContainerData getter 与芯片槽物品；没有数据源的签名读数
 * （温度 / 真空 / 龙门 / 焊头 / 液压 / 良品率等）图形保留、数值显示 {@code —}，不编造。
 *
 * <h2>动画（仅 10 台机构运动，严格绑定真实字段，运行中才动、停机/暂停冻结在基线帧）</h2>
 * 01 熔区指针 ← DATA_CONTROL（周期 ← RPM）；02 晶棒/籽晶 ← DATA_CONTROL（周期 ← RPM）；
 * 06 锯片 / 07 抛盘 / 16 靶材转盘 / 17 薄膜双辊 ← RPM；10 转速表指针 ← RPM（限位 BAND_MIN/MAX）；
 * 14 扫描线 / 15 电子束 / 21 探针下压 ← PROGRESS/REQUIRED 相位。约 8fps 阶梯（按 tick 计数换帧）。
 * 其余 9 台全静态；状态灯只按运行/停机换色，不做呼吸/闪烁/微抖/跳动数字等装饰动效。
 *
 * <h2>覆盖 {@code render} 只为末尾那句 {@code renderTooltip}</h2>
 * 1.21.1 的 {@code AbstractContainerScreen#render} 自己不调它（与 MachineScreen 同一条坑）。
 */
public class ProcessStationScreen extends AbstractContainerScreen<ProcessStationMenu> {

    private static final int PANEL_H = StationGuiLayout.PANEL_H;
    /** 左侧动力强调条宽度（应力 = 铜 / FE = 冷蓝 / 双动力 = 紫）。 */
    private static final int ACCENT_W = 3;

    // ── 整屏缩放（2026-12-27 曾放大到 1.5×；2026-12-30 用户要求物品栏普通大小，取消自动放大）──
    /** 整屏缩放上限：固定 1.0×（不自动放大；窗口不够高时下限 1.0，沿用既有小窗口行为）。 */
    private static final float MAX_UI_SCALE = 1.0F;
    /** 缩放后四周保留的屏幕像素边距。 */
    private static final int UI_MARGIN = 8;
    /**
     * 美术字号 → MC 字体缩放（9px = 1.0×）。2026-12-27 实测过放宽区间：
     * <ul>
     *   <li>下限提到 0.55~0.6 时，4.5px 静态说明行（如去胶站 "FE 64/t · 良品率按配方 92–98%"）
     *       会顶出面板右缘（预览按 1:1 字号排版，余量仅 ~3px），故下限保持 0.5；</li>
     *   <li>上限提到 1.1 时，9px 工位名会压住紧随其后的静态英文副标（副标 x 由生成器按 1.0× 定死），
     *       故上限保持 1.0。</li>
     * </ul>
     * 2026-12-30 起整屏缩放上限回到 1.0×（物品栏普通大小），实际字号回到 0.5×~1.0×；字号上下限不变。
     */
    private static final float MIN_TEXT_SCALE = 0.5F;
    private static final float MAX_TEXT_SCALE = 1.0F;

    // ── 动力配色（与预览 POWER 同族）──────────────────────────────────────
    private static final int COLOR_POWER_KINETIC = 0xFFC58A3A;
    private static final int COLOR_POWER_ENERGY = 0xFF4A86C8;
    private static final int COLOR_POWER_HYBRID = 0xFF8A6FC8;

    // 动力徽标悬停提示（复用既有语言键）
    private static final String KEY_POWER_KINETIC =
            "gui.unit_operations.process_station.power.kinetic";
    private static final String KEY_POWER_ENERGY =
            "gui.unit_operations.process_station.power.energy";
    private static final String KEY_POWER_HYBRID =
            "gui.unit_operations.process_station.power.hybrid";

    /** 两台竖炉 FE 读数行 y（左列底部，避开右列状态行与取出按钮）。 */
    private static final int FURNACE_FE_TEXT_Y = 89;

    /** 美术 / 运行期语言键前缀。 */
    private static final String ART = "gui.unit_operations.process_station.art.";
    private static final String CONTROL_STRUCTURE_PENDING =
            "gui.unit_operations.process_station.control.structure.pending";
    private static final String CONTROL_STRUCTURE_FORMED =
            "gui.unit_operations.process_station.control.structure.formed";
    private static final String CONTROL_STRUCTURE_MISSING =
            "gui.unit_operations.process_station.control.structure.missing";

    // ── v5 色板（与预览生成器同源）────────────────────────────────────────
    private static final int INK = 0xFF333B46;
    private static final int INK_SUB = 0xFF545F6C;
    private static final int CREAM_HI = 0xFFEEE7C9;
    private static final int SCR_S = 0xFF0D1013;
    private static final int SCR_T = 0xFF1C2630;
    private static final int SCR_A = 0xFFD9A441;
    private static final int SCR_G = 0xFF4E9A5A;
    private static final int SCR_C = 0xFF5FB3B8;
    private static final int HOT2 = 0xFFCF6230;
    private static final int HOT3 = 0xFFE8853F;
    private static final int HOT4 = 0xFFEEA055;
    private static final int ALARM = 0xFFB24A26;
    private static final int LASER_G = 0xFF63C06C;
    private static final int CYAN_C = 0xFF5FB3B8;
    private static final int CYAN_HI = 0xFF8FD0D4;
    private static final int BRASS_D = 0xFF75511E;
    private static final int BRASS_M = 0xFFAD7C32;
    private static final int BRASS_L = 0xFFD6A75C;
    private static final int BRASS_H = 0xFFECC883;
    private static final int COPPER_D = 0xFF733D1E;
    private static final int COPPER_M = 0xFFA75F38;
    private static final int COPPER_L = 0xFFCF8353;
    private static final int COPPER_H = 0xFFE6A87A;
    private static final int STEEL_M = 0xFF8F9488;
    private static final int STEEL_L = 0xFFA3A89B;
    private static final int STEEL_H = 0xFFB2B6A8;
    private static final int GRAPHITE_E = INK;
    private static final int GRAPHITE_D = INK_SUB;
    private static final int GRAPHITE_M = 0xFF687382;
    private static final int GRAPHITE_L = 0xFF798695;
    private static final int GRAPHITE_H = 0xFF8997A6;
    private static final int GBLUE_D = 0xFF2A5873;
    private static final int GBLUE_M = 0xFF417A98;
    private static final int GBLUE_K = 0xFF6FA6C0;
    private static final int GBLUE_L = 0xFFA8D2E2;
    private static final int GBLUE_H = 0xFFCFE6EE;
    private static final int LCHEM_L = 0xFFA8AE5C;
    private static final int LCHEM_H = 0xFFCFD486;
    private static final int QUARTZ_L = 0xFFDCD5BD;
    private static final int WATER = 0xFF3F76E4;

    // ── 原版物品栏取色（保持原版外观）──────────────────────────────────────
    private static final int VAN_PANEL = 0xFFC6C6C6;
    private static final int VAN_HI = 0xFFFFFFFF;
    private static final int VAN_LO = 0xFF555555;
    private static final int VAN_OUT = 0xFF000000;
    private static final int VAN_SLOT = 0xFF8B8B8B;
    private static final int VAN_SLOT_D = 0xFF373737;
    private static final int VAN_SLOT_L = 0xFFFFFFFF;

    private static final int COLOR_HIGHLIGHT = 0xFFFFCC33;

    private static final int COLOR_BAR_BACK = 0xFF2B2B2B;
    private static final int COLOR_TANK_BACK = 0xFF2B2B2B;

    private final StationKind kind;
    /** 当前帧的科研门禁提示（仅成型 + 手动开启 + 有动力 + 未运行且本站存在锁定配方时非空）。 */
    private ClientResearchHint.Hint researchHint;
    private final int panelW;
    private final int invX;
    private final StationGuiArt.Art art;

    // 档位按钮（EBEAM）：保留 Button[] 形态，自绘成预览的搪瓷按钮；点击仍走按钮号协议。
    private final Button[] tierButtons = new Button[LithographyProcess.TIER_COUNT];
    private int tickCount;
    /**
     * 整屏缩放系数（init 里按窗口逻辑尺寸重算；上限 1.0×，不再自动放大）。非渲染期
     * leftPos/topPos 是「缩放后面板」的屏幕左上角；渲染期（scaled pose 内）与鼠标事件分派期
     * 临时归零，所有绘制 / 命中都是面板逻辑坐标。
     */
    private float uiScale = 1.0F;

    public ProcessStationScreen(ProcessStationMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title);
        this.kind = menu.getStationKind();
        this.panelW = StationGuiLayout.panelWidth(this.kind);
        this.invX = StationGuiLayout.inventoryX(this.kind);
        this.art = StationGuiArt.of(this.kind);
        this.imageWidth = StationGuiLayout.screenWidth(this.kind);
        this.imageHeight = StationGuiLayout.STACK_H;
        // 标题由自绘搪瓷铭牌显示，原版标题标签移出屏幕。
        this.titleLabelX = -1000;
        this.titleLabelY = -1000;
        this.inventoryLabelX = this.invX + StationGuiLayout.INV_LABEL_X;
        this.inventoryLabelY = StationGuiLayout.INV_Y + StationGuiLayout.INV_LABEL_Y;
    }

    @Override
    protected void init() {
        super.init();
        this.uiScale = computeUiScale();
        // 居中缩放后的面板：leftPos/topPos = 缩放后面板的屏幕左上角。
        int scaledW = Math.round(this.imageWidth * this.uiScale);
        int scaledH = Math.round(this.imageHeight * this.uiScale);
        this.leftPos = (this.width - scaledW) / 2;
        this.topPos = (this.height - scaledH) / 2;
        if (this.menu.isEbeam()) {
            // 按钮按逻辑（面板相对）坐标建：渲染在 scaled pose 里统一缩放（常规 1.0×），命中用逆变换后的鼠标坐标。
            for (int tier = 0; tier < LithographyProcess.TIER_COUNT; tier++) {
                this.tierButtons[tier] = addRenderableWidget(new EnamelTierButton(
                        7 + tier * 29, 70, 27, 12, tier));
            }
        }
    }

    /** 窗口（逻辑 GUI 像素）容得下的缩放：上限 1.0×（不放大）、下限 1.0×（不缩小），因此恒为 1.0×。 */
    private float computeUiScale() {
        if (this.imageWidth <= 0 || this.imageHeight <= 0) {
            return 1.0F;
        }
        float fitW = (this.width - UI_MARGIN) / (float) this.imageWidth;
        float fitH = (this.height - UI_MARGIN) / (float) this.imageHeight;
        return Math.max(1.0F, Math.min(MAX_UI_SCALE, Math.min(fitW, fitH)));
    }

    /** 屏幕坐标 → 面板逻辑坐标（渲染 / 鼠标事件分派期 leftPos=topPos=0 时就是纯缩放逆变换）。 */
    private double toLogicalX(double screenX) {
        return (screenX - this.leftPos) / (double) this.uiScale;
    }

    private double toLogicalY(double screenY) {
        return (screenY - this.topPos) / (double) this.uiScale;
    }

    private void sendButton(int buttonId) {
        if (this.minecraft == null || this.minecraft.gameMode == null) {
            return;
        }
        this.minecraft.gameMode.handleInventoryButtonClick(this.menu.containerId, buttonId);
    }

    // ── 手动运行 toggle（2026-12-30；物品栏标题行右侧，与 MachinePanelScreen 同 rect）────

    /** 按钮左上角（面板逻辑坐标）：相对物品栏面板左上 (OFF_X, OFF_Y) —— 不占 footer。 */
    private int manualRunButtonX() {
        return this.invX + ManualRunButton.OFF_X;
    }

    private int manualRunButtonY() {
        return StationGuiLayout.INV_Y + ManualRunButton.OFF_Y;
    }

    @Override
    protected void containerTick() {
        super.containerTick();
        this.tickCount++;
        if (!this.menu.isEbeam()) {
            return;
        }
        // 🔴 unlocked = 可写最高档 = 芯片实际档位 + 1（空槽只能 10μm）。
        //    不能改成芯片本档：那会让 6/3/1μm 永远不可达（设计死锁）。
        int unlocked = this.menu.getChipTier();
        int selected = this.menu.getSelectedTier();
        if (selected < 0) {
            selected = unlocked;
        }
        // 🔴 芯片被取走后 unlocked 会下降；选中的高亮必须跟着夹住，
        //    否则未解锁档位仍会被画成「当前选中」。
        selected = Math.min(selected, unlocked);
        for (int tier = 0; tier < LithographyProcess.TIER_COUNT; tier++) {
            Button button = this.tierButtons[tier];
            if (button == null) {
                continue;
            }
            String label = LithographyProcess.micronLabel(tier);
            boolean isUnlocked = tier <= unlocked;
            button.active = isUnlocked;
            MutableComponent text = Component.literal((selected == tier ? "▶ " : "") + label);
            if (!isUnlocked) {
                text.append(Component.literal(" ✕"));
            }
            button.setMessage(text);
        }
    }

    /**
     * 整屏缩放渲染（2026-12-30 起上限 1.0×，不再自动放大物品栏）：
     * <ol>
     *   <li>屏幕空间压暗背景（{@code renderTransparentBackground}，不缩进 pose）；</li>
     *   <li>pose 平移 (leftPos, topPos) + scale(uiScale)，leftPos/topPos 临时归零，
     *       {@code super.render} 在面板逻辑坐标里画背景 / 控件 / 槽位物品 / 悬停高亮 / 标签
     *       （传入逆变换后的逻辑鼠标坐标，保证 {@code isHovering} 与控件 {@code isHovered} 一致）；</li>
     *   <li>恢复 leftPos/topPos 并 popPose 后，在屏幕坐标里画 tooltip（不缩放、不双画）。</li>
     * </ol>
     */
    @Override
    public void render(GuiGraphics graphics, int mouseX, int mouseY, float partialTick) {
        int saveLeft = this.leftPos;
        int saveTop = this.topPos;
        float s = this.uiScale;
        int lmx = (int) Math.floor((mouseX - saveLeft) / (double) s);
        int lmy = (int) Math.floor((mouseY - saveTop) / (double) s);
        this.renderTransparentBackground(graphics);
        graphics.pose().pushPose();
        graphics.pose().translate((float) saveLeft, (float) saveTop, 0.0F);
        graphics.pose().scale(s, s, 1.0F);
        this.leftPos = 0;
        this.topPos = 0;
        try {
            super.render(graphics, lmx, lmy, partialTick);
        } finally {
            this.leftPos = saveLeft;
            this.topPos = saveTop;
            graphics.pose().popPose();
        }
        this.renderTooltip(graphics, mouseX, mouseY);
        // 动力徽标悬停提示（既有语言键 KEY_POWER_*）：按屏幕坐标判命中。
        int bx = saveLeft + Math.round((this.panelW - 44) * s);
        int by = saveTop + Math.round(6 * s);
        int bw = Math.round(36 * s);
        int bh = Math.round(13 * s);
        if (mouseX >= bx && mouseX < bx + bw && mouseY >= by && mouseY < by + bh) {
            graphics.renderTooltip(this.font, Component.translatable(powerTooltipKey()),
                    mouseX, mouseY);
        }
        // 状态行正在显示「需研究」时，悬停状态行给出完整前置（与 forge 的 hover 同口径）。
        if (this.researchHint != null) {
            double lx = toLogicalX(mouseX);
            double ly = toLogicalY(mouseY);
            if (lx >= 7 && lx < this.panelW - 7 && ly >= 95 && ly < 105) {
                graphics.renderTooltip(this.font, this.researchHint.fullLine(), mouseX, mouseY);
            }
        }
        // 「开始 / 停止」toggle 悬停提示（物品栏标题行右侧，与 MachinePanelScreen 同 rect）。
        if (ManualRunButton.hit(manualRunButtonX(), manualRunButtonY(),
                ManualRunButton.W, ManualRunButton.H, toLogicalX(mouseX), toLogicalY(mouseY))) {
            graphics.renderTooltip(this.font, Component.translatable(
                    ManualRunButton.tooltipKey(this.menu.isManualRunEnabled())), mouseX, mouseY);
        }
    }

    /**
     * 1.21.1 的 {@code AbstractContainerScreen#renderBackground} 会先调
     * {@code renderTransparentBackground} 再调 {@code renderBg}；压暗已在 {@link #render}
     * 的屏幕空间里做过，这里只画缩放 pose 内的 {@code renderBg}（避免压暗被缩放 / 偏移）。
     */
    @Override
    public void renderBackground(GuiGraphics graphics, int mouseX, int mouseY, float partialTick) {
        this.renderBg(graphics, partialTick, mouseX, mouseY);
    }

    @Override
    public boolean mouseClicked(double mouseX, double mouseY, int button) {
        double lx = toLogicalX(mouseX);
        double ly = toLogicalY(mouseY);
        int saveLeft = this.leftPos;
        int saveTop = this.topPos;
        this.leftPos = 0;
        this.topPos = 0;
        try {
            if (button == 0) {
                if (ManualRunButton.hit(manualRunButtonX(), manualRunButtonY(),
                        ManualRunButton.W, ManualRunButton.H, lx, ly)) {
                    // 统一「开始 / 停止」toggle（2026-12-30）：服务端复核距离 + 改 BE 开关。
                    sendButton(ManualRunControl.BTN_TOGGLE);
                    return true;
                }
                int[] r = outputButtonRect();
                if (r != null && lx >= r[0] && lx < r[0] + r[2]
                        && ly >= r[1] && ly < r[1] + r[3]) {
                    if (this.menu.hasAnyOutput()) {
                        sendButton(ProcessStationMenu.BUTTON_TAKE_OUTPUT);
                    }
                    return true;
                }
            }
            return super.mouseClicked(lx, ly, button);
        } finally {
            this.leftPos = saveLeft;
            this.topPos = saveTop;
        }
    }

    @Override
    public boolean mouseReleased(double mouseX, double mouseY, int button) {
        double lx = toLogicalX(mouseX);
        double ly = toLogicalY(mouseY);
        int saveLeft = this.leftPos;
        int saveTop = this.topPos;
        this.leftPos = 0;
        this.topPos = 0;
        try {
            return super.mouseReleased(lx, ly, button);
        } finally {
            this.leftPos = saveLeft;
            this.topPos = saveTop;
        }
    }

    @Override
    public boolean mouseDragged(double mouseX, double mouseY, int button, double dragX,
                                double dragY) {
        double lx = toLogicalX(mouseX);
        double ly = toLogicalY(mouseY);
        float s = this.uiScale;
        int saveLeft = this.leftPos;
        int saveTop = this.topPos;
        this.leftPos = 0;
        this.topPos = 0;
        try {
            return super.mouseDragged(lx, ly, button, dragX / s, dragY / s);
        } finally {
            this.leftPos = saveLeft;
            this.topPos = saveTop;
        }
    }

    @Override
    public boolean mouseScrolled(double mouseX, double mouseY, double scrollX, double scrollY) {
        double lx = toLogicalX(mouseX);
        double ly = toLogicalY(mouseY);
        int saveLeft = this.leftPos;
        int saveTop = this.topPos;
        this.leftPos = 0;
        this.topPos = 0;
        try {
            return super.mouseScrolled(lx, ly, scrollX, scrollY);
        } finally {
            this.leftPos = saveLeft;
            this.topPos = saveTop;
        }
    }

    private int[] outputButtonRect() {
        if (this.art.footOutIndex < 0 || this.art.footRects.length < 4) {
            return null;
        }
        int i = this.art.footOutIndex * 4;
        if (i + 3 >= this.art.footRects.length) {
            return null;
        }
        return new int[] {this.art.footRects[i], this.art.footRects[i + 1],
                this.art.footRects[i + 2], this.art.footRects[i + 3]};
    }

    // ═══════════════════════════════════════════════════════════════════════
    // 背景层
    // ═══════════════════════════════════════════════════════════════════════

    @Override
    protected void renderBg(GuiGraphics g, float partialTick, int mouseX, int mouseY) {
        int ox = this.leftPos;
        int oy = this.topPos;
        // 静态美术（搪瓷底板 / 铭牌 / 动力徽标 / 签名仪表窗与静态机构）
        drawArt(g, this.art, ox, oy);
        // 左侧动力强调条：应力 = 铜 / FE = 冷蓝 / 双动力 = 紫
        fill(g, ox + 3, oy + 23, ACCENT_W, PANEL_H - 30, powerColor());
        // 真实槽位井（6 输入 3×2 + 2 输出 1×2；EBEAM 另加芯片槽）
        for (int row = 0; row < StationGuiLayout.INPUT_ROWS; row++) {
            for (int col = 0; col < StationGuiLayout.INPUT_COLS; col++) {
                drawSlotWell(g, ox + StationGuiLayout.WELL_INPUT_X + col * 18,
                        oy + StationGuiLayout.WELL_INPUT_Y + row * 18, false);
            }
        }
        for (int i = 0; i < StationBalance.OUTPUT_SLOTS; i++) {
            drawSlotWell(g, ox + StationGuiLayout.WELL_OUTPUT_X,
                    oy + StationGuiLayout.WELL_OUTPUT_Y + i * 18, false);
        }
        if (this.menu.isEbeam()) {
            drawChipFrame(g);
        }
        // 玩家物品栏（独立框 · 原版外观）
        drawInventory(g, ox + this.invX, oy + StationGuiLayout.INV_Y);

        // 动态层：读条 / 液罐 / 控制台 / 状态 / chips / 底部按钮
        boolean hasTank = this.menu.hasFluidTank();
        boolean hasEnergy = this.menu.acceptsEnergy();
        if (hasTank) {
            drawTank(g, ox, oy);
        }
        if (this.menu.isFurnace()) {
            drawFurnacePanel(g, ox, oy);
        } else {
            drawBars(g, ox, oy, hasEnergy);
        }
        if (this.menu.isEbeam()) {
            drawChipDurability(g, ox, oy);
            drawSelectedTierHighlight(g, ox, oy);
        }
        drawStatus(g, ox, oy);
        drawChips(g, ox, oy);
        drawFooter(g, ox, oy, mouseX, mouseY);
        drawMotion(g, ox, oy);
        if (this.menu.isFurnace()) {
            drawFurnaceLabels(g, ox, oy);
        }
        // 手动运行 toggle（2026-12-30）：物品栏标题行右侧（不占 footer / 不压静态美术按钮）。
        ManualRunButton.draw(g, this.font, manualRunButtonX(), manualRunButtonY(),
                ManualRunButton.W, ManualRunButton.H, this.menu.isManualRunEnabled(),
                ManualRunButton.hit(manualRunButtonX(), manualRunButtonY(), mouseX, mouseY));
    }

    private int powerColor() {
        if (this.kind == null) {
            return COLOR_POWER_KINETIC;
        }
        if (this.kind.isHybrid()) {
            return COLOR_POWER_HYBRID;
        }
        return this.kind.acceptsEnergy() ? COLOR_POWER_ENERGY : COLOR_POWER_KINETIC;
    }

    private String powerTooltipKey() {
        if (this.kind == null) {
            return KEY_POWER_KINETIC;
        }
        if (this.kind.isHybrid()) {
            return KEY_POWER_HYBRID;
        }
        return this.kind.acceptsKinetic() ? KEY_POWER_KINETIC : KEY_POWER_ENERGY;
    }

    // ── 静态美术 ───────────────────────────────────────────────────────────

    private void drawArt(GuiGraphics g, StationGuiArt.Art a, int ox, int oy) {
        int[] ops = a.ops;
        int i = 0;
        while (i < ops.length) {
            int type = ops[i];
            if (type == 0) {
                fill(g, ox + ops[i + 1], oy + ops[i + 2], ops[i + 3], ops[i + 4], ops[i + 5]);
                i += 6;
            } else {
                int x10 = ops[i + 1];
                int y = ops[i + 2];
                int color = ops[i + 3];
                int size10 = ops[i + 4];
                int flags = ops[i + 5];
                int ti = ops[i + 6];
                i += 7;
                String s = a.texts[ti];
                if (s.startsWith("@")) {
                    s = Component.translatable(s.substring(1)).getString();
                }
                drawScaledText(g, s, ox + x10 / 10.0F, oy + y, color, size10 / 10.0F,
                        (flags >> 2) & 3, (flags & 1) != 0);
            }
        }
    }

    // ── 槽位井 -------------------------------------------------------------

    private void drawSlotWell(GuiGraphics g, int ax, int ay, boolean interactive) {
        if (interactive) {
            fill(g, ax, ay, 18, 18, BRASS_H);
            fill(g, ax + 1, ay + 1, 16, 16, BRASS_L);
            fill(g, ax +2, ay + 2, 14, 14, SCR_S);
            fill(g, ax + 3, ay + 3, 12, 12, SCR_T);
            for (int k = 0; k < 4; k++) {
                int cx = ax + ((k & 1) == 0 ? 0 : 15);
                int cy = ay + ((k & 2) == 0 ? 0 : 15);
                fill(g, cx, cy, 3, 1, BRASS_H);
                fill(g, cx, cy + 0, 1, 3, BRASS_H);
            }
            return;
        }
        fill(g, ax, ay, 18, 18, this.art.finH);
        fill(g, ax, ay, 17, 17, INK);
        fill(g, ax + 1, ay + 1, 16, 16, SCR_S);
        fill(g, ax + 2, ay + 2, 14, 14, SCR_T);
    }

    /** 芯片槽外圈：可交互的黄铜亮框（EBEAM 专属）。 */
    private void drawChipFrame(GuiGraphics g) {
        drawSlotWell(g, this.leftPos + StationGuiLayout.WELL_CHIP_X,
                this.topPos + StationGuiLayout.WELL_CHIP_Y, true);
    }

    // ── 玩家物品栏（原版外观，不参与动画）──────────────────────────────────

    private void drawInventory(GuiGraphics g, int x, int y) {
        int w = StationGuiLayout.INV_W;
        int h = StationGuiLayout.INV_H;
        fillSpans(g, x, y, w, h, 2, VAN_OUT);
        fillSpans(g, x + 1, y + 1, w - 2, h - 2, 1, VAN_LO);
        fillSpans(g, x + 1, y + 1, w - 2, h - 3, 1, VAN_HI);
        fillSpans(g, x + 2, y + 2, w - 4, h - 4, 2, VAN_PANEL);
        for (int r = 0; r < 3; r++) {
            for (int c = 0; c < 9; c++) {
                vanillaSlot(g, x + 7 + c * 18, y + 17 + r * 18);
            }
        }
        for (int c = 0; c < 9; c++) {
            vanillaSlot(g, x + 7 + c * 18, y + 75);
        }
    }

    private void vanillaSlot(GuiGraphics g, int x, int y) {
        fill(g, x, y, 18, 18, VAN_SLOT);
        fill(g, x, y, 18, 1, VAN_SLOT_D);
        fill(g, x, y, 1, 18, VAN_SLOT_D);
        fill(g, x + 1, y + 17, 17, 1, VAN_SLOT_L);
        fill(g, x + 17, y + 1, 1, 17, VAN_SLOT_L);
    }

    // ═══════════════════════════════════════════════════════════════════════
    // 动态读条 / 液罐（真实 ContainerData）
    // ═══════════════════════════════════════════════════════════════════════

    private void drawBars(GuiGraphics g, int ox, int oy, boolean hasEnergy) {
        if (this.kind == null) {
            return;
        }
        int x = 7;
        int w = 114;
        int y = 67;
        switch (this.kind) {
            case EBEAM -> {
                drawFeBar(g, ox, oy, 7, 86, 62, 7, hasEnergy);
                drawStressBar(g, ox, oy, 73, 86, 62, 7);
                drawProgressBar(g, ox, oy, 139, 86, 62, 7);
            }
            case DEVELOP -> {
                drawStressBar(g, ox, oy, x, y, w, 7);
                drawProgressBar(g, ox, oy, x, y + 8, w, 7);
            }
            case INSPECT, TEST -> {
                drawFeBar(g, ox, oy, x, y, w, 7, hasEnergy);
                drawStressBar(g, ox, oy, x, y + 8, w, 7);
                drawYieldBar(g, ox, oy, x, y + 16, w, 7);
            }
            case ARC_FURNACE, WAFER_SAW, POLISHER, CLEAN, FURNACE, SPIN_COATER,
                 ETCH, STRIP, SPUTTER, PELLICLE, DIE_ATTACH, WIRE_BOND, MOLD -> {
                drawFeBar(g, ox, oy, x, y, w, 7, hasEnergy);
                drawStressBar(g, ox, oy, x, y + 8, w, 7);
                drawProgressBar(g, ox, oy, x, y + 16, w, 7);
            }
            default -> {
                // 两台竖炉走专用控制台（drawFurnacePanel），不画通用读条。
            }
        }
        // 签名仪表窗里的读数条（没有数据源 → 数值 —）
        switch (this.kind) {
            case ARC_FURNACE -> slimBar(g, ox, oy, 132, 83, 56, 7,
                    Component.translatable(ART + "arc.temp"), "—", 0.0F, HOT3, HOT4, true);
            case WAFER_SAW -> {
                slimBar(g, ox, oy, 131, 77, 66, 6,
                        Component.translatable(ART + "saw.cassette_a"), "—", 0.0F,
                        GBLUE_K, GBLUE_L, true);
                slimBar(g, ox, oy, 131, 84, 66, 6,
                        Component.translatable(ART + "saw.cassette_b"), "—", 0.0F,
                        GBLUE_K, GBLUE_L, true);
            }
            case INSPECT -> {
                // 进度 | 良品率 分栏（进度真实；良品率无数据槽 → —）
                drawSplitBar(g, ox, oy, 132, 78, 28, 7, progressFraction(), pctText(),
                        SCR_G, LASER_G);
                drawSplitBar(g, ox, oy, 169, 78, 28, 7, 0.0F, "—", SCR_A, BRASS_H);
            }
            case TEST -> {
                drawProgressBar(g, ox, oy, 131, 68, 66, 7, true);
                slimBar(g, ox, oy, 131, 77, 66, 7,
                        Component.translatable(ART + "bar.yield"), "—", 0.0F,
                        SCR_A, BRASS_H, true);
            }
            default -> {
            }
        }
    }

    private void drawFeBar(GuiGraphics g, int ox, int oy, int x, int y, int w, int h,
                           boolean hasEnergy) {
        Component label = Component.translatable(ART + (w >= 100 ? "bar.fe_buf" : "bar.fe"));
        if (!hasEnergy) {
            slimBar(g, ox, oy, x, y, w, h, label, "—", 0.0F, COLOR_POWER_ENERGY, GBLUE_L, false);
            return;
        }
        int stored = this.menu.getEnergy();
        int cap = StationBalance.ENERGY_CAPACITY;
        float frac = clamp01(cap <= 0 ? 0.0F : stored / (float) cap);
        slimBar(g, ox, oy, x, y, w, h, label, Math.round(frac * 100.0F) + "%", frac,
                COLOR_POWER_ENERGY, GBLUE_L, true);
    }

    private void drawStressBar(GuiGraphics g, int ox, int oy, int x, int y, int w, int h) {
        boolean kinetic = this.kind != null && this.kind.acceptsKinetic();
        Component label = Component.translatable(ART + "bar.stress");
        if (!kinetic) {
            slimBar(g, ox, oy, x, y, w, h, label, "—", 0.0F, COPPER_L, COPPER_H, false);
            return;
        }
        float rpm = this.menu.getRpm();
        float scale = Math.max(1.0F, this.art.rpmMax);
        float frac = clamp01(rpm / scale);
        slimBar(g, ox, oy, x, y, w, h, label, Math.round(rpm) + " RPM", frac,
                COPPER_L, COPPER_H, true);
    }

    private float progressFraction() {
        int required = this.menu.getProgressMax();
        int progress = this.menu.getProgress();
        if (required <= 0 || progress <= 0) {
            return 0.0F;
        }
        return clamp01(progress / (float) required);
    }

    private String pctText() {
        int required = this.menu.getProgressMax();
        if (required <= 0) {
            return "—";
        }
        int pct = Math.max(0, Math.min(100,
                (int) Math.round(100.0 * this.menu.getProgress() / required)));
        return pct + "%";
    }

    private void drawProgressBar(GuiGraphics g, int ox, int oy, int x, int y, int w, int h) {
        drawProgressBar(g, ox, oy, x, y, w, h, true);
    }

    private void drawProgressBar(GuiGraphics g, int ox, int oy, int x, int y, int w, int h,
                                 boolean withLabel) {
        slimBar(g, ox, oy, x, y, w, h,
                Component.translatable(ART + "bar.progress"), pctText(),
                progressFraction(), SCR_G, LASER_G, withLabel);
    }

    private void drawYieldBar(GuiGraphics g, int ox, int oy, int x, int y, int w, int h) {
        slimBar(g, ox, oy, x, y, w, h,
                Component.translatable(ART + "bar.yield"), "—", 0.0F, SCR_A, BRASS_H, true);
    }

    /** 分栏读数条（28 宽）：空标签 + 居中百分比（进度条用真实值；良品率显示 —）。 */
    private void drawSplitBar(GuiGraphics g, int ox, int oy, int x, int y, int w, int h,
                              float frac, String right, int color, int hi) {
        slimBar(g, ox, oy, x, y, w, h, Component.empty(), right, frac, color, hi, true);
    }

    /**
     * 嵌入式读数条：1px 暗框 + 玻璃槽 + 纯色填充 + 白字（左标签 / 右读数）。
     */
    private void slimBar(GuiGraphics g, int ox, int oy, int x, int y, int w, int h,
                         Component label, String right, float fraction, int color, int hi,
                         boolean showLabel) {
        fill(g, ox + x, oy + y, w, h, INK);
        fill(g, ox + x + 1, oy + y + 1, w - 2, h - 2, SCR_S);
        float f = clamp01(fraction);
        int fw = Math.round((w - 2) * f);
        if (fw > 0) {
            fill(g, ox + x + 1, oy + y + 1, fw, h - 2, color);
            fill(g, ox + x + 1, oy + y + 1, fw, 1, hi);
        }
        int ty = y + (h - 5) / 2;
        String labelStr = label.getString();
        if (showLabel && !labelStr.isEmpty()) {
            drawScaledText(g, labelStr, ox + x + 3, oy + ty, CREAM_HI, 5, 0, true);
        }
        if (right != null && !right.isEmpty()) {
            if (!showLabel || labelStr.isEmpty()) {
                // 标签为空（分栏条 / 芯片耐久）：读数居中
                int tw = Math.round(this.font.width(right) * textScale(5.0F));
                drawScaledText(g, right, ox + x + (w - tw) / 2.0F, oy + ty, CREAM_HI, 5, 0,
                        true);
            } else {
                drawScaledText(g, right, ox + x + w - 3, oy + ty, CREAM_HI, 5, 2, false);
            }
        }
    }

    /** 竖炉控制台的「控制量指针条（含绿区）」：玻璃槽 + 绿区 + 指针 + 标签 / 读数。 */
    private void bandBar(GuiGraphics g, int ox, int oy, int x, int y, int w, int h,
                         Component label, String right, float fraction, float band0,
                         float band1) {
        fill(g, ox + x, oy + y, w, h, INK);
        fill(g, ox + x + 1, oy + y + 1, w - 2, h - 2, SCR_S);
        int inner = w - 2;
        int bx0 = x + 1 + Math.round(inner * clamp01(band0));
        int bx1 = x + 1 + Math.round(inner * clamp01(band1));
        if (bx1 > bx0) {
            fill(g, ox + bx0, oy + y + 1, bx1 - bx0, h - 2, SCR_G);
            fill(g, ox + bx0, oy + y + 1, bx1 - bx0, 1, LASER_G);
        }
        int px = x + 1 + Math.round(inner * clamp01(fraction));
        fill(g, ox + px, oy + y + 1, 1, h - 2, CREAM_HI);
        fill(g, ox + px, oy + y, 1, 1, CREAM_HI);
        int ty = y + (h - 5) / 2;
        drawScaledText(g, label.getString(), ox + x + 3, oy + ty, CREAM_HI, 5, 0, true);
        if (right != null && !right.isEmpty()) {
            drawScaledText(g, right, ox + x + w - 3, oy + ty, CREAM_HI, 5, 2, false);
        }
    }

    // ── 液罐（真实 DATA_TANK；颜色按流体口径）──────────────────────────────

    private void drawTank(GuiGraphics g, int ox, int oy) {
        if (this.kind == null) {
            return;
        }
        int amount = this.menu.getTankAmount();
        int cap = this.menu.getTankCapacity();
        float frac = cap <= 0 ? 0.0F : clamp01(amount / (float) cap);
        switch (this.kind) {
            case POLISHER -> {
                tankBody(g, ox + 176, oy + 40, 16, 38, frac, WATER, GBLUE_H, BRASS_D);
                drawScaledText(g, amount + "/" + cap, ox + 184, oy + 81, SCR_A, 4.5F, 1, false);
            }
            case CLEAN -> {
                // 双槽：第一个槽按真实 DATA_TANK 灌液，第二个（HF 备用槽）恒空。
                tankBody(g, ox + 134, oy + 43, 18, 34, frac, WATER, GBLUE_H, BRASS_D);
                tankBody(g, ox + 158, oy + 43, 18, 34, 0.0F, CYAN_C, CYAN_HI, BRASS_D);
                String txt = Component.translatable(ART + "tank_batch_fmt", amount, cap,
                        StationBalance.CLEAN_WATER_MB).getString();
                drawScaledTextClipped(g, txt, ox + 131, oy + 86, GRAPHITE_L, 4.5F, 0, 66.0F);
            }
            case FURNACE -> {
                tankBody(g, ox + 182, oy + 37, 14, 38, frac, GBLUE_L, GBLUE_H, BRASS_D);
                drawScaledText(g, amount + "/" + cap, ox + 189, oy + 76, SCR_A, 4.5F, 1, false);
            }
            case DEVELOP -> {
                tankBody(g, ox + 135, oy + 43, 20, 38, frac, CYAN_C, CYAN_HI, BRASS_D);
                drawScaledText(g, String.valueOf(amount), ox + 163, oy + 40, SCR_A, 7, 0,
                        true);
                drawScaledText(g, "/ " + cap + " mB", ox + 163, oy + 49, GRAPHITE_L, 4.5F, 0,
                        false);
            }
            case ETCH -> {
                tankBody(g, ox + 181, oy + 38, 14, 36, frac, LCHEM_L, LCHEM_H, BRASS_D);
                drawScaledText(g, amount + "/" + cap, ox + 189, oy + 77, SCR_A, 4.5F, 1, false);
            }
            case STRIP -> {
                tankBody(g, ox + 181, oy + 38, 14, 36, frac, GBLUE_L, GBLUE_H, BRASS_D);
                drawScaledText(g, amount + "/" + cap, ox + 189, oy + 77, SCR_A, 4.5F, 1, false);
            }
            default -> {
            }
        }
    }

    /** 竖向液罐：暗框 + 深玻璃井 + 25/50/75 刻度 + 自下而上填充。 */
    private void tankBody(GuiGraphics g, int x, int y, int w, int h, float frac, int color,
                          int hi, int frame) {
        fill(g, x - 1, y - 1, w + 2, h + 2, frame);
        fill(g, x, y, w, h, SCR_S);
        for (int t : new int[] {25, 50, 75}) {
            int ty = y + h - 1 - (h - 2) * t / 100;
            fill(g, x, ty, w, 1, SCR_T);
        }
        float f = clamp01(frac);
        int fh = Math.round((h - 2) * f);
        if (fh > 0) {
            fill(g, x + 1, y + h - 1 - fh, w - 2, Math.min(fh, h - 2), color);
            fill(g, x + 1, y + h - 1 - fh, w - 2, 1, hi);
        }
    }

    // ═══════════════════════════════════════════════════════════════════════
    // 两台竖炉控制台（真实 getter / DATA_*）
    // ═══════════════════════════════════════════════════════════════════════

    private void drawFurnacePanel(GuiGraphics g, int ox, int oy) {
        boolean zone = this.kind == StationKind.ZONE_REFINER;
        int bandMin = this.menu.getBandMin();
        int bandMax = this.menu.getBandMax();
        float bandFull = Math.max(1.0F, bandMax * 3.0F / 2.0F);
        float frac = furnaceControlFraction();
        int pct = Math.round(clamp01(frac) * 100.0F);
        if (zone) {
            bandBar(g, ox, oy, 7, 68, 114, 7, Component.translatable(ART + "zone.zone"),
                    pct + "% · " + bandMin + "–" + bandMax, frac,
                    bandMin / bandFull, bandMax / bandFull);
            drawFurnaceBar(g, ox, oy, 7, 76, 114, 7,
                    Component.translatable(ART + "zone.purity"),
                    Math.round(this.menu.getQuality() * 100.0F) + "%",
                    this.menu.getQuality(), SCR_A, BRASS_H);
            drawFurnaceBar(g, ox, oy, 7, 84, 114, 7,
                    Component.translatable(ART + "zone.maint"),
                    this.menu.getMaintenance() + " / " + FurnaceControl.MAINTENANCE_MAX,
                    this.menu.getMaintenance() / (float) FurnaceControl.MAINTENANCE_MAX,
                    HOT3, HOT4);
        } else {
            bandBar(g, ox, oy, 91, 23, 58, 7, Component.translatable(ART + "crystal.len"),
                    pct + "%", frac, bandMin / bandFull, bandMax / bandFull);
            drawFurnaceBar(g, ox, oy, 91, 31, 58, 7,
                    Component.translatable(ART + "crystal.quality"),
                    Math.round(this.menu.getQuality() * 100.0F) + "%",
                    this.menu.getQuality(), SCR_A, BRASS_H);
            drawFurnaceBar(g, ox, oy, 91, 39, 58, 7,
                    Component.translatable(ART + "crystal.maint"),
                    this.menu.getMaintenance() + " / " + FurnaceControl.MAINTENANCE_MAX,
                    this.menu.getMaintenance() / (float) FurnaceControl.MAINTENANCE_MAX,
                    HOT3, HOT4);
        }
    }

    private void drawFurnaceBar(GuiGraphics g, int ox, int oy, int x, int y, int w, int h,
                                Component label, String right, float fraction, int color, int hi) {
        slimBar(g, ox, oy, x, y, w, h, label, right, fraction, color, hi, true);
    }

    private float furnaceControlFraction() {
        if (this.kind == StationKind.ZONE_REFINER) {
            return clamp01(this.menu.getControlValue() / 100.0F);
        }
        return clamp01(this.menu.getControlValue()
                / (float) StationBalance.CRYSTAL_TARGET_LENGTH);
    }

    /**
     * 两台竖炉的只读文字：右列（道次/熔体 · 转速 · 状态 · FE · 结构）。
     */
    private void drawFurnaceLabels(GuiGraphics g, int ox, int oy) {
        boolean zone = this.kind == StationKind.ZONE_REFINER;
        int bandMin = this.menu.getBandMin();
        int bandMax = this.menu.getBandMax();
        String rpm = String.valueOf(Math.round(this.menu.getRpm()));
        String status = furnaceStatusText();
        String structure = structureText();
        int maxW = this.panelW - 127 - 8;
        if (zone) {
            String line1 = Component.translatable(ART + "furnace.line_pass_rpm",
                    this.menu.getFurnaceProgress(), this.menu.getFurnaceProgressMax(),
                    rpm, status).getString();
            drawScaledTextClipped(g, line1, ox + 127, oy + 84, INK, 4.5F, 0, maxW);
            String line2 = Component.translatable(ART + "furnace.line_fe",
                    this.menu.getEnergy(), StationBalance.ENERGY_CAPACITY,
                    structure).getString();
            drawScaledTextClipped(g, line2, ox + 127, oy + FURNACE_FE_TEXT_Y, INK, 4.5F, 0,
                    maxW);
        } else {
            String line1 = Component.translatable(ART + "crystal.line_rpm", rpm, bandMin,
                    bandMax).getString();
            drawScaledTextClipped(g, line1, ox + 91, oy + 77, INK, 4F, 0, 74.0F);
            String line2 = Component.translatable(ART + "crystal.line_melt",
                    this.menu.getFurnaceProgress(), status).getString();
            drawScaledTextClipped(g, line2, ox + 91, oy + 82, INK, 4.5F, 0, 74.0F);
            String line3 = Component.translatable(ART + "furnace.line_fe",
                    this.menu.getEnergy(), StationBalance.ENERGY_CAPACITY,
                    structure).getString();
            drawScaledTextClipped(g, line3, ox + 91, oy + 87, INK, 4.5F, 0, 74.0F);
        }
    }

    /** 屏幕这一侧的只读状态文本（与 BE 护目镜同一判定顺序）。 */
    private String furnaceStatusText() {
        boolean zone = this.kind == StationKind.ZONE_REFINER;
        if (!this.menu.isFurnaceFormed()) {
            return tr("status.no_structure");
        }
        if (this.menu.isFurnaceReady()) {
            return tr(zone ? "state.furnace_ready_zone" : "state.furnace_ready_crystal");
        }
        if (!this.menu.isManualRunEnabled()) {
            // 手动停止 / 默认待机（2026-12-30）：盖过加热 / 生长 / 缺料等旧状态文案（「已就绪」仍优先）。
            return tr("state.manual_stopped");
        }
        // 双门：先报缺哪一路，再报缺料（与 BE 护目镜同一判定顺序）。
        boolean kineticOk = this.menu.isKineticOk();
        boolean energyOk = this.menu.isEnergyOk();
        if (!kineticOk && !energyOk) {
            return tr("state.no_axis_power");
        }
        if (!kineticOk) {
            return tr("state.no_axis");
        }
        if (!energyOk) {
            return Component.translatable(ART + "state.no_power",
                    StationBalance.FURNACE_FE_PER_TICK).getString();
        }
        if (zone) {
            return tr(this.menu.isRunning() ? "state.heating" : "state.idle");
        }
        if (!this.menu.isSeedLoaded()) {
            return tr("state.no_seed");
        }
        if (this.menu.getFurnaceProgress() <= 0 && !this.menu.isRunning()) {
            return tr("state.no_melt");
        }
        return tr(this.menu.isRunning() ? "state.growing" : "state.no_melt");
    }

    private String structureText() {
        int state = this.menu.getStructureState();
        if (state == 0) {
            return Component.translatable(CONTROL_STRUCTURE_PENDING).getString();
        }
        if (state == 1) {
            return Component.translatable(CONTROL_STRUCTURE_FORMED).getString();
        }
        return Component.translatable(CONTROL_STRUCTURE_MISSING,
                this.menu.getStructureMismatchCount()).getString();
    }

    private String tr(String sub) {
        return Component.translatable(ART + sub).getString();
    }

    // ═══════════════════════════════════════════════════════════════════════
    // EBEAM 芯片信息 / 档位高亮
    // ═══════════════════════════════════════════════════════════════════════

    /** 芯片耐久条 + 耐久读数 + 已解锁档位（全部来自芯片物品与 DATA_CHIP_TIER）。 */
    private void drawChipDurability(GuiGraphics g, int ox, int oy) {
        ItemStack chip = this.menu.getChipStack();
        int unlocked = this.menu.getChipTier();
        String unlockedTier = LithographyProcess.micronLabel(
                Math.max(0, Math.min(LithographyProcess.TIER_COUNT - 1, unlocked)));
        if (chip.isEmpty() || !chip.isDamageableItem() || chip.getMaxDamage() <= 0) {
            drawScaledText(g, tr("chip.empty"), ox + 152, oy + 23, INK, 5, 0, true);
            slimBar(g, ox, oy, 152, 30, 49, 7, Component.empty(), "—", 0.0F, SCR_G, LASER_G,
                    false);
        } else {
            int left = chip.getMaxDamage() - chip.getDamageValue();
            int max = chip.getMaxDamage();
            drawScaledText(g,
                    Component.translatable(ART + "chip.durability_fmt", left, max).getString(),
                    ox + 152, oy + 23, INK, 5, 0, true);
            slimBar(g, ox, oy, 152, 30, 49, 7, Component.empty(), left + "/" + max,
                    left / (float) max, SCR_G, LASER_G, false);
        }
        drawScaledText(g,
                Component.translatable(ART + "chip.unlocked_fmt", unlockedTier).getString(),
                ox + 152, oy + 40, INK_SUB, 5, 0, false);
    }

    private int effectiveTier() {
        int selected = this.menu.getSelectedTier();
        int cap = this.menu.getChipTier();
        return selected < 0 ? cap : Math.min(selected, cap);
    }

    /** 在选中档位按钮外面画一圈高亮边框（与 {@code containerTick} 的 ▶ 前缀互为双保险）。 */
    private void drawSelectedTierHighlight(GuiGraphics g, int ox, int oy) {
        int unlocked = this.menu.getChipTier();
        int selected = this.menu.getSelectedTier();
        if (selected < 0) {
            selected = unlocked;
        }
        // 与 containerTick 同一口径：芯片被取走后不再高亮未解锁档。
        selected = Math.min(selected, unlocked);
        if (selected < 0 || selected >= LithographyProcess.TIER_COUNT) {
            return;
        }
        int x = ox + 7 + selected * 29 - 1;
        int y = oy + 70 - 1;
        int w = 27 + 2;
        int h = 12 + 2;
        fill(g, x, y, w, 1, COLOR_HIGHLIGHT);
        fill(g, x, y + h - 1, w, 1, COLOR_HIGHLIGHT);
        fill(g, x, y, 1, h, COLOR_HIGHLIGHT);
        fill(g, x + w - 1, y, 1, h, COLOR_HIGHLIGHT);
    }

    /** 档位按钮：预览的搪瓷键帽（选中黄铜 + ▶ / 未解锁灰底 + ✕ / 可写普通键帽）。 */
    private final class EnamelTierButton extends Button {

        private final int tier;

        EnamelTierButton(int x, int y, int w, int h, int tier) {
            super(x, y, w, h, Component.literal(LithographyProcess.micronLabel(tier)),
                    b -> ProcessStationScreen.this.sendButton(
                            ProcessStationMenu.BUTTON_TIER_BASE + tier),
                    DEFAULT_NARRATION);
            this.tier = tier;
        }

        @Override
        protected void renderWidget(GuiGraphics g, int mouseX, int mouseY, float partialTick) {
            int x = this.getX();
            int y = this.getY();
            int w = this.getWidth();
            int h = this.getHeight();
            boolean unlocked = this.active;
            boolean selected = this.tier == effectiveTier();
            String label = LithographyProcess.micronLabel(this.tier);
            if (!unlocked) {
                plateAbs(g, x, y, w, h, art.finM, art.finE, art.finD, art.finE, 1);
                drawScaledTextAbs(g, label, x + 11, y + 2, INK_SUB, 5, 1, false);
                for (int j = 0; j < 5; j++) {
                    g.fill(x + 18 + j, y + 4 + j, x + 19 + j, y + 5 + j, INK_SUB);
                    g.fill(x + 22 - j, y + 4 + j, x + 23 - j, y + 5 + j, INK_SUB);
                }
            } else if (selected) {
                plateAbs(g, x, y, w, h, BRASS_L, COPPER_D, BRASS_H, BRASS_M, 1);
                g.fill(x + 3, y + 3, x + 4, y + 9, INK);
                g.fill(x + 4, y + 4, x + 5, y + 8, INK);
                g.fill(x + 5, y + 5, x + 6, y + 7, INK);
                g.fill(x + 6, y + 6, x + 7, y + 7, INK);
                drawScaledTextAbs(g, label, x + 17, y + 2, INK, 5, 1, true);
            } else {
                plateAbs(g, x, y, w, h, art.finL, art.finE, art.finH, art.finD, 1);
                if (this.isHovered()) {
                    borderAbs(g, x - 1, y - 1, w + 2, h + 2, CREAM_HI);
                }
                drawScaledTextAbs(g, label, x + w / 2.0F, y + 2, INK, 5, 1, true);
            }
        }
    }

    // ═══════════════════════════════════════════════════════════════════════
    // 状态行 / 故障 chips / 底部按钮
    // ═══════════════════════════════════════════════════════════════════════

    private void drawStatus(GuiGraphics g, int ox, int oy) {
        boolean running = this.menu.isRunning();
        int state = this.menu.getStructureState();
        ClientResearchHint.Hint hint = null;
        String statusText;
        if (running) {
            statusText = tr("status.running");
        } else if (state == 2) {
            statusText = tr("status.no_structure");
        } else if (state == 1 && !this.menu.isManualRunEnabled()) {
            // 手动停止 / 默认待机（2026-12-30）：成型后优先显示统一停止文案，不误报缺电/缺应力/需研究。
            statusText = Component.translatable("gui.unit_operations.manual_run.status.stopped").getString();
        } else if (state == 1 && this.menu.isPowered()) {
            // 已成型 / 已手动开启 / 有动力（无缺电·缺应力阻塞）却未运行：
            // 本站存在被科研门禁锁住的配方 ⇒ 「需研究：<节点>」；否则沿用既有「已停机」。
            hint = ClientResearchHint.forStation(this.minecraft, this.kind);
            statusText = hint != null ? hint.shortLine().getString() : tr("status.stopped");
        } else {
            statusText = tr("status.stopped");
        }
        this.researchHint = hint;
        fill(g, ox + 7, oy + 96, 5, 5, INK);
        fill(g, ox + 8, oy + 97, 3, 3, running ? SCR_G : SCR_A);
        fill(g, ox + 8, oy + 97, 3, 1, running ? LASER_G : HOT4);
        drawScaledText(g, statusText, ox + 16, oy + 96, INK, 6, 0, true);
        drawScaledTextClipped(g, structureText(), ox + this.panelW - 7, oy + 97, INK_SUB, 5, 2,
                100.0F);
    }

    private void drawChips(GuiGraphics g, int ox, int oy) {
        String[] keys = this.art.chipKeys;
        if (keys == null || keys.length == 0) {
            return;
        }
        float s = textScale(5.0F);
        int n = keys.length;
        int[] ws = new int[n];
        int gap = 2;
        int total = 0;
        for (int i = 0; i < n; i++) {
            String str = Component.translatable(keys[i]).getString();
            ws[i] = Math.max(10, (int) Math.ceil(this.font.width(str) * s)) + 4;
            total += ws[i];
        }
        total += gap * (n - 1);
        int maxW = this.panelW - 14;
        if (total > maxW) {
            gap = 1;
        }
        int cx = 7;
        int y = 106;
        for (int i = 0; i < n; i++) {
            String str = Component.translatable(keys[i]).getString();
            boolean on = chipOn(keys[i]);
            int cw = ws[i];
            if (cx + cw > 7 + maxW) {
                cw = Math.max(4, 7 + maxW - cx);
            }
            if (on) {
                fill(g, ox + cx, oy + y, cw, 7, INK);
                fill(g, ox + cx + 1, oy + y + 1, cw - 2, 5, ALARM);
                fill(g, ox + cx + 1, oy + y + 1, cw - 2, 1, HOT2);
                drawScaledText(g, str, ox + cx + cw / 2.0F, oy + y + 1, CREAM_HI, 5, 1, true);
            } else {
                fill(g, ox + cx, oy + y, cw, 7, this.art.finE);
                fill(g, ox + cx + 1, oy + y + 1, cw - 2, 5, this.art.finM);
                drawScaledText(g, str, ox + cx + cw / 2.0F, oy + y + 1, INK, 5, 1, false);
            }
            cx += cw + gap;
        }
    }

    /** 故障 chip 是否点亮：只认有真实数据支撑的（结构 / 缺电 / 缺应力）；其余无数据 → 灭。 */
    private boolean chipOn(String key) {
        if (key.endsWith(".incomplete")) {
            return this.menu.getStructureState() == 2;
        }
        if (key.endsWith(".nopower")) {
            return this.kind != null && this.kind.acceptsEnergy()
                    && this.menu.isManualRunEnabled()
                    && this.menu.getStructureState() != 2 && !this.menu.isPowered();
        }
        if (key.endsWith(".nostress")) {
            return this.kind != null && this.kind.acceptsKinetic() && !this.kind.isHybrid()
                    && this.menu.isManualRunEnabled()
                    && this.menu.getStructureState() != 2 && !this.menu.isPowered();
        }
        return false;
    }

    private void drawFooter(GuiGraphics g, int ox, int oy, int mouseX, int mouseY) {
        int[] rects = this.art.footRects;
        String[] keys = this.art.footKeys;
        if (rects == null || rects.length < 4 || keys == null) {
            return;
        }
        boolean running = this.menu.isRunning();
        boolean hasOutput = this.menu.hasAnyOutput();
        int active = 0;
        if (!running) {
            for (int i = 0; i < keys.length; i++) {
                if (keys[i].endsWith(".pause")) {
                    active = i;
                    break;
                }
            }
        }
        int count = Math.min(keys.length, rects.length / 4);
        for (int i = 0; i < count; i++) {
            int x = rects[i * 4];
            int y = rects[i * 4 + 1];
            int w = rects[i * 4 + 2];
            int h = rects[i * 4 + 3];
            boolean isOut = i == this.art.footOutIndex;
            boolean hover = isOut && hasOutput && mouseX >= ox + x && mouseX < ox + x + w
                    && mouseY >= oy + y && mouseY < oy + y + h;
            plateP(g, ox, oy, x, y, w, h,
                    isOut && !hasOutput ? this.art.finE : this.art.finL,
                    hover ? COPPER_D : this.art.finE, this.art.finH, this.art.finD, 1);
            int tx = x + this.art.footPad;
            if (i == active) {
                fill(g, ox + tx, oy + y + 5, 3, 3, running ? SCR_G : SCR_A);
                fill(g, ox + tx, oy + y + 5, 3, 1, running ? LASER_G : HOT4);
                tx += 6;
            }
            String label = Component.translatable(keys[i]).getString();
            drawScaledTextClipped(g, label, ox + tx, oy + y + 4, INK, 6, 0,
                    Math.max(4.0F, (x + w - 2) - tx), i == active);
            if (isOut && hover) {
                borderP(g, ox, oy, x, y, w, h, COLOR_HIGHLIGHT);
            }
        }
    }

    // ═══════════════════════════════════════════════════════════════════════
    // 动画（仅 10 台机构运动；运行中才动，停机冻结在基线帧；8fps 阶梯）
    // ═══════════════════════════════════════════════════════════════════════

    private void drawMotion(GuiGraphics g, int ox, int oy) {
        if (this.kind == null) {
            return;
        }
        switch (this.kind) {
            case ZONE_REFINER -> drawZoneTrack(g, ox, oy);
            case CRYSTAL_PULLER -> drawCrystalIngot(g, ox, oy);
            case WAFER_SAW -> drawSawDisc(g, ox, oy);
            case POLISHER -> drawPolisherDisc(g, ox, oy);
            case SPIN_COATER -> drawSpinGauge(g, ox, oy);
            case INSPECT -> drawScanLine(g, ox, oy);
            case EBEAM -> drawBeam(g, ox, oy);
            case SPUTTER -> drawSputterCarousel(g, ox, oy);
            case PELLICLE -> drawPellicleRolls(g, ox, oy);
            case TEST -> drawTesterNeedles(g, ox, oy);
            default -> {
                // 其余 9 台全静态（只状态灯随运行/停机换色）
            }
        }
    }

    /** 8fps 阶梯帧号（按 tick 计数换帧）；停机/暂停返回 0 = 基线帧。 */
    private int animFrame() {
        if (!this.menu.isRunning()) {
            return 0;
        }
        return this.tickCount * 8 / 20;
    }

    private int animStep(int frame) {
        float rpm = this.menu.getRpm();
        float scale = Math.max(1.0F, this.art.rpmMax);
        return (int) Math.floor(frame * rpm / scale);
    }

    private int animPeriod(float base) {
        float rpm = Math.max(1.0F, this.menu.getRpm());
        float scale = Math.max(1.0F, this.art.rpmMax);
        return Math.max(6, Math.round(base * scale / rpm));
    }

    private static float animWave(int f, int period) {
        return (float) (0.5 - 0.5 * Math.cos(2.0 * Math.PI * f / period));
    }

    /** 01 区域炉：9 格熔区轨道 + 指针 ← DATA_CONTROL（周期 ← RPM）。 */
    private void drawZoneTrack(GuiGraphics g, int ox, int oy) {
        fillP(g, ox, oy, 130, 42, 68, 9, GRAPHITE_E);
        int baseCell = Math.max(0, Math.min(8,
                Math.round(this.menu.getControlValue() / 100.0F * 8.0F)));
        int f = animFrame();
        int period = animPeriod(24.0F);
        int wave = Math.round((float) Math.sin(2.0 * Math.PI * f / period));
        int cell = Math.max(0, Math.min(8, baseCell + wave));
        for (int i = 0; i < 9; i++) {
            int cx = 133 + i * 7;
            int cc;
            int hi;
            if (i == cell) {
                cc = HOT3;
                hi = HOT4;
            } else if (i >= 3 && i <= 5) {
                cc = COPPER_M;
                hi = COPPER_L;
            } else {
                cc = GBLUE_D;
                hi = GBLUE_M;
            }
            fillP(g, ox, oy, cx, 44, 5, 7, INK);
            fillP(g, ox, oy, cx + 1, 45, 3, 5, cc);
            fillP(g, ox, oy, cx + 1, 45, 3, 1, hi);
        }
        int mcx = 133 + cell * 7 + 2;
        fillP(g, ox, oy, mcx - 3, 42, 6, 1, SCR_A);
        fillP(g, ox, oy, mcx - 1, 43, 2, 1, SCR_A);
        fillP(g, ox, oy, mcx - 1, 44, 2, 7, SCR_A);
    }

    /** 02 直拉炉：晶棒 / 籽晶 ← DATA_CONTROL（crystalLength；周期 ← RPM）。 */
    private void drawCrystalIngot(GuiGraphics g, int ox, int oy) {
        fillP(g, ox, oy, 180, 34, 7, 44, GRAPHITE_E);
        float frac = furnaceControlFraction();
        int baseTop = 80 - Math.round(frac * 46.0F);
        int f = animFrame();
        int period = animPeriod(24.0F);
        int ty = baseTop - Math.round(4.0F * animWave(f, period));
        ty = Math.max(34, Math.min(77, ty));
        int hh = 78 - ty;
        fillP(g, ox, oy, 181, ty, 6, hh, INK);
        fillP(g, ox, oy, 182, ty, 4, hh, GBLUE_K);
        fillP(g, ox, oy, 182, ty, 1, hh, GBLUE_L);
        fillP(g, ox, oy, 186, ty, 1, hh, GBLUE_D);
        fillP(g, ox, oy, 180, ty + 4, 6, 2, GBLUE_K);
        if (ty > 34) {
            fillP(g, ox, oy, 182, 34, 4, ty - 34, INK);
            if (ty > 35) {
                fillP(g, ox, oy, 183, 35, 2, ty - 35, STEEL_H);
            }
        }
        // 读数：右上百分比 + 长度（真实 DATA_CONTROL）
        int pct = Math.round(frac * 100.0F);
        drawScaledText(g, pct + "%", ox + 197, oy + 28, SCR_A, 6, 2, true);
        drawScaledText(g, this.menu.getControlValue() + "/"
                        + StationBalance.CRYSTAL_TARGET_LENGTH,
                ox + 197, oy + 44, GRAPHITE_L, 4.5F, 2, false);
    }

    /** 06 划片机：锯片旋转 ← RPM。 */
    private void drawSawDisc(GuiGraphics g, int ox, int oy) {
        int cx = 145;
        int cy = 42;
        fillP(g, ox, oy, cx - 11, cy - 11, 22, 22, GRAPHITE_E);
        discP(g, ox, oy, cx, cy, 10, INK);
        discP(g, ox, oy, cx, cy, 9, GRAPHITE_L);
        ringP(g, ox, oy, cx, cy, 9, GRAPHITE_H, 1);
        discP(g, ox, oy, cx, cy, 4, BRASS_M);
        discP(g, ox, oy, cx, cy, 2, BRASS_L);
        int f = animFrame();
        int step = animStep(f);
        double a0 = (step % 12) * 30.0;
        for (int k = 0; k < 4; k++) {
            double a = Math.toRadians(a0 + k * 90.0);
            int sx = cx + (int) Math.round(6.0 * Math.sin(a)) - 1;
            int sy = cy - (int) Math.round(6.0 * Math.cos(a)) - 1;
            fillP(g, ox, oy, sx, sy, 2, 2, GRAPHITE_D);
        }
        fillP(g, ox, oy, 154, 41, 5, 2, SCR_A);
    }

    /** 07 抛光机：抛盘三载具旋转 ← RPM。 */
    private void drawPolisherDisc(GuiGraphics g, int ox, int oy) {
        int cx = 149;
        int cy = 57;
        fillP(g, ox, oy, 129, 37, 41, 41, GRAPHITE_E);
        discP(g, ox, oy, cx, cy, 19, INK);
        discP(g, ox, oy, cx, cy, 18, BRASS_M);
        discP(g, ox, oy, cx, cy, 16, STEEL_L);
        ringP(g, ox, oy, cx, cy, 16, 0xFF4F544B, 1);
        ringP(g, ox, oy, cx, cy, 11, STEEL_M, 1);
        discP(g, ox, oy, cx, cy, 4, COPPER_M);
        discP(g, ox, oy, cx, cy, 2, COPPER_L);
        int f = animFrame();
        int step = animStep(f);
        double a0 = (step % 12) * 10.0;
        for (int k = 0; k < 3; k++) {
            double a = Math.toRadians(a0 + k * 120.0);
            int wx = cx + (int) Math.round(9.0 * Math.sin(a));
            int wy = cy - (int) Math.round(9.0 * Math.cos(a));
            discP(g, ox, oy, wx, wy, 3, INK);
            discP(g, ox, oy, wx, wy, 2, 0xFFE7DCBD);
        }
    }

    /** 10 匀胶机：转速表指针 ← RPM（限位 DATA_BAND_MIN / DATA_BAND_MAX 绿区）。 */
    private void drawSpinGauge(GuiGraphics g, int ox, int oy) {
        int cx = 164;
        int cy = 59;
        int r = 21;
        float span = 80.0F;
        int bandMin = this.menu.getBandMin();
        int bandMax = this.menu.getBandMax();
        float rpm = this.menu.getRpm();
        pxArc(g, ox, oy, cx, cy, r, 225.0, 495.0, STEEL_L, 2);
        for (int v = 0; v <= 80; v += 10) {
            double a = Math.toRadians(225.0 + v * 270.0 / span);
            int x0 = cx + (int) Math.round((r - 3) * Math.sin(a));
            int y0 = cy - (int) Math.round((r - 3) * Math.cos(a));
            int x1 = cx + (int) Math.round(r * Math.sin(a));
            int y1 = cy - (int) Math.round(r * Math.cos(a));
            pxLine(g, ox, oy, x0, y0, x1, y1, CREAM_HI, 1);
        }
        pxArc(g, ox, oy, cx, cy, r, 225.0 + bandMin * 270.0 / span,
                225.0 + bandMax * 270.0 / span, SCR_G, 3);
        int f = animFrame();
        float v = (float) (rpm + 2.5 * Math.sin(2.0 * Math.PI * f / 24.0));
        v = Math.max(bandMin, Math.min(bandMax, v));
        double a = Math.toRadians(225.0 + v * 270.0 / span);
        int nx = cx + (int) Math.round(16 * Math.sin(a));
        int ny = cy - (int) Math.round(16 * Math.cos(a));
        pxLine(g, ox, oy, cx, cy, nx, ny, SCR_A, 2);
        discP(g, ox, oy, cx, cy, 3, INK);
        discP(g, ox, oy, cx, cy, 2, COPPER_L);
        drawScaledText(g, Math.round(rpm) + " / " + bandMax, ox + cx, oy + 75, SCR_A, 8, 1,
                true);
        drawScaledText(g, Component.translatable(ART + "spin.sub_fmt", bandMin).getString(),
                ox + cx, oy + 84, GRAPHITE_L, 4.5F, 1, false);
    }

    /** 14 检测站：晶圆扫描线 ← PROGRESS/REQUIRED 相位。 */
    private void drawScanLine(GuiGraphics g, int ox, int oy) {
        int ph0 = Math.round(progressFraction() * 24.0F);
        int f = animFrame();
        int y = 39 + ((f + ph0) % 25);
        fillP(g, ox, oy, 132, y, 31, 1, SCR_C);
    }

    /** 15 掩模写入机：电子束沿掩模横移 ← PROGRESS/REQUIRED 相位。 */
    private void drawBeam(GuiGraphics g, int ox, int oy) {
        fillP(g, ox, oy, 133, 59, 16, 6, GRAPHITE_E);
        fillP(g, ox, oy, 139, 58, 2, 2, BRASS_L);
        fillP(g, ox, oy, 133, 63, 16, 2, QUARTZ_L);
        int ph0 = Math.round(progressFraction() * 12.0F);
        int f = animFrame();
        int bx = 134 + ((f + ph0) % 13);
        fillP(g, ox, oy, bx, 60, 2, 3, SCR_A);
        fillP(g, ox, oy, bx, 60, 1, 3, HOT4);
        fillP(g, ox, oy, bx, 63, 2, 1, HOT4);
    }

    /** 16 溅射台：三靶位转盘选中位置按 RPM 比例轮换。 */
    private void drawSputterCarousel(GuiGraphics g, int ox, int oy) {
        fillP(g, ox, oy, 136, 76, 48, 14, GRAPHITE_E);
        fillP(g, ox, oy, 138, 77, 44, 1, GRAPHITE_D);
        int f = animFrame();
        int step = animStep(f);
        int sel = Math.floorDiv(step, 8) % 3;
        int[] discs = {144, 160, 176};
        String[] labels = {tr("sputter.t1"), tr("sputter.t2"), tr("sputter.t3")};
        for (int i = 0; i < 3; i++) {
            int tx = discs[i];
            if (i == sel) {
                discP(g, ox, oy, tx, 79, 5, BRASS_H);
            }
            discP(g, ox, oy, tx, 79, 4, INK);
            discP(g, ox, oy, tx, 79, 3, i == sel ? GBLUE_L : GRAPHITE_L);
            drawScaledText(g, labels[i], ox + tx, oy + 84, i == sel ? CREAM_HI : GRAPHITE_L,
                    4.5F, 1, i == sel);
        }
    }

    /** 17 薄膜站：供膜 / 收卷双辊旋转 ← RPM。 */
    private void drawPellicleRolls(GuiGraphics g, int ox, int oy) {
        fillP(g, ox, oy, 131, 35, 27, 27, GRAPHITE_E);
        fillP(g, ox, oy, 174, 38, 21, 21, GRAPHITE_E);
        // 供膜卷（左大）
        discP(g, ox, oy, 144, 48, 12, INK);
        discP(g, ox, oy, 144, 48, 11, COPPER_L);
        ringP(g, ox, oy, 144, 48, 9, COPPER_M, 1);
        ringP(g, ox, oy, 144, 48, 6, COPPER_D, 1);
        discP(g, ox, oy, 144, 48, 3, BRASS_L);
        int f = animFrame();
        int step = animStep(f);
        double ang = -(step % 12) * 30.0;
        for (int k = 0; k < 3; k++) {
            double a = Math.toRadians(ang + k * 120.0);
            int dx = 144 + (int) Math.round(7.5 * Math.sin(a));
            int dy = 48 - (int) Math.round(7.5 * Math.cos(a)) - 1;
            fillP(g, ox, oy, dx, dy, 2, 2, COPPER_D);
        }
        // 收卷（右小）
        discP(g, ox, oy, 184, 48, 9, INK);
        discP(g, ox, oy, 184, 48, 8, STEEL_L);
        ringP(g, ox, oy, 184, 48, 5, STEEL_M, 1);
        discP(g, ox, oy, 184, 48, 2, INK);
        for (int k = 0; k < 2; k++) {
            double a = Math.toRadians(ang * 1.4 + k * 180.0);
            int dx = 184 + (int) Math.round(3.6 * Math.sin(a));
            int dy = 48 - (int) Math.round(3.6 * Math.cos(a));
            fillP(g, ox, oy, dx, dy, 1, 1, STEEL_M);
        }
        // 薄膜带（在双辊之上重画）
        fillP(g, ox, oy, 155, 56, 20, 2, 0xFFE7DCBD);
        fillP(g, ox, oy, 155, 56, 20, 1, CREAM_HI);
        fillP(g, ox, oy, 164, 58, 2, 9, 0xFFE7DCBD);
    }

    /** 21 测试机：探针下压 ← PROGRESS/REQUIRED 相位。 */
    private void drawTesterNeedles(GuiGraphics g, int ox, int oy) {
        fillP(g, ox, oy, 142, 42, 33, 7, GRAPHITE_E);
        float frac = progressFraction();
        int f = animFrame();
        int press = Math.round(2.0F * (float) (0.5 - 0.5 * Math.cos(
                2.0 * Math.PI * (f / 12.0 + frac))));
        int yEnd = 46 + press;
        for (int nx = 145; nx <= 175; nx += 5) {
            pxLine(g, ox, oy, nx, 42, nx, yEnd, BRASS_L, 1);
        }
    }

    // ═══════════════════════════════════════════════════════════════════════
    // 绘制原语
    // ═══════════════════════════════════════════════════════════════════════

    private static float clamp01(float v) {
        return v < 0.0F ? 0.0F : (v > 1.0F ? 1.0F : v);
    }

    /** 纯色矩形（屏幕绝对坐标）。 */
    private void fill(GuiGraphics g, int x, int y, int w, int h, int argb) {
        if (w <= 0 || h <= 0) {
            return;
        }
        g.fill(x, y, x + w, y + h, argb);
    }

    /** 纯色矩形（面板相对坐标）。 */
    private void fillP(GuiGraphics g, int ox, int oy, int x, int y, int w, int h, int argb) {
        fill(g, ox + x, oy + y, w, h, argb);
    }

    private void fillSpans(GuiGraphics g, int x, int y, int w, int h, int cut, int color) {
        for (int i = 0; i < h; i++) {
            int c = Math.min(cut, Math.min(i, Math.min(h - 1 - i, (w - 1) / 2)));
            int xa = x + c;
            int xb = x + w - c;
            if (xb > xa) {
                fill(g, xa, y + i, xb - xa, 1, color);
            }
        }
    }

    /** 搪瓷板（屏幕绝对坐标）：切角 + 1px 暗边 + 1px 斜面（左上 hi / 右下 lo）+ 面 fill。 */
    private void plateAbs(GuiGraphics g, int x, int y, int w, int h, int fill, int out,
                          int hi, int lo, int cut) {
        fillSpans(g, x, y, w, h, cut, out);
        fillSpans(g, x + 1, y + 1, w - 2, h - 2, Math.max(0, cut - 1), lo);
        fillSpans(g, x + 1, y + 1, w - 2, h - 3, Math.max(0, cut - 1), hi);
        fillSpans(g, x + 2, y + 2, w - 4, h - 4, Math.max(0, cut - 2), fill);
    }

    private void plateP(GuiGraphics g, int ox, int oy, int x, int y, int w, int h,
                        int fill, int out, int hi, int lo, int cut) {
        plateAbs(g, ox + x, oy + y, w, h, fill, out, hi, lo, cut);
    }

    private void borderAbs(GuiGraphics g, int x, int y, int w, int h, int color) {
        fill(g, x, y, w, 1, color);
        fill(g, x, y + h - 1, w, 1, color);
        fill(g, x, y, 1, h, color);
        fill(g, x + w - 1, y, 1, h, color);
    }

    private void borderP(GuiGraphics g, int ox, int oy, int x, int y, int w, int h, int color) {
        borderAbs(g, ox + x, oy + y, w, h, color);
    }

    private void discP(GuiGraphics g, int ox, int oy, int cx, int cy, int r, int color) {
        for (int dy = -r; dy <= r; dy++) {
            int hw = (int) Math.floor(Math.sqrt(r * r - dy * dy));
            fillP(g, ox, oy, cx - hw, cy + dy, 2 * hw + 1, 1, color);
        }
    }

    private void ringP(GuiGraphics g, int ox, int oy, int cx, int cy, int r, int color,
                       int thick) {
        int r2 = r - thick;
        for (int dy = -r; dy <= r; dy++) {
            int hw = (int) Math.floor(Math.sqrt(r * r - dy * dy));
            int hwi = Math.abs(dy) <= r2
                    ? (int) Math.floor(Math.sqrt(r2 * r2 - dy * dy)) : 0;
            if (hw > hwi) {
                fillP(g, ox, oy, cx - hw, cy + dy, hw - hwi, 1, color);
                fillP(g, ox, oy, cx + hwi + 1, cy + dy, hw - hwi, 1, color);
            }
        }
    }

    private void pxLine(GuiGraphics g, int ox, int oy, int x0, int y0, int x1, int y1,
                        int color, int thick) {
        int dx = Math.abs(x1 - x0);
        int dy = Math.abs(y1 - y0);
        int sx = x0 < x1 ? 1 : -1;
        int sy = y0 < y1 ? 1 : -1;
        int err = dx - dy;
        while (true) {
            fillP(g, ox, oy, x0, y0, thick, thick, color);
            if (x0 == x1 && y0 == y1) {
                break;
            }
            int e2 = 2 * err;
            if (e2 > -dy) {
                err -= dy;
                x0 += sx;
            }
            if (e2 < dx) {
                err += dx;
                y0 += sy;
            }
        }
    }

    private void pxArc(GuiGraphics g, int ox, int oy, int cx, int cy, int r, double a0,
                       double a1, int color, int thick) {
        int steps = Math.max(6, (int) Math.floor(Math.abs(a1 - a0) * Math.max(1, r) * 0.06) + 2);
        java.util.HashSet<Long> seen = new java.util.HashSet<>();
        for (int i = 0; i <= steps; i++) {
            double a = Math.toRadians(a0 + (a1 - a0) * i / steps);
            int px = (int) Math.round(cx + r * Math.sin(a));
            int py = (int) Math.round(cy - r * Math.cos(a));
            long key = ((long) px << 32) ^ (py & 0xFFFFFFFFL);
            if (!seen.add(key)) {
                continue;
            }
            fillP(g, ox, oy, px, py, thick, thick, color);
        }
    }

    /** 预览字号 → MC 字体缩放（9px = 1.0×；区间 [0.5, 1.0]，取值理由见 MIN_TEXT_SCALE）。 */
    private static float textScale(float size) {
        return Math.max(MIN_TEXT_SCALE, Math.min(MAX_TEXT_SCALE, size / 9.0F));
    }

    /** 缩放文本（绝对坐标）：预览字号 → MC 字体缩放（默认 9px 字号 = 1.0×，最小 0.5×）。 */
    private void drawScaledTextAbs(GuiGraphics g, String s, float ax, float ay, int color,
                                   float size, int align, boolean bold) {
        if (s == null || s.isEmpty()) {
            return;
        }
        float sc = textScale(size);
        g.pose().pushPose();
        g.pose().translate(ax, ay, 0.0F);
        g.pose().scale(sc, sc, 1.0F);
        int w = this.font.width(s);
        float dx = align == 1 ? -w / 2.0F : (align == 2 ? -w : 0.0F);
        g.drawString(this.font, s, Math.round(dx), 0, color & 0xFFFFFF, false);
        g.pose().popPose();
    }

    private void drawScaledText(GuiGraphics g, String s, float ax, float ay, int color,
                                float size, int align, boolean bold) {
        drawScaledTextAbs(g, s, ax, ay, color, size, align, bold);
    }

    private void drawScaledTextClipped(GuiGraphics g, String s, float ax, float ay, int color,
                                       float size, int align, float maxWidth) {
        drawScaledTextClipped(g, s, ax, ay, color, size, align, maxWidth, false);
    }

    private void drawScaledTextClipped(GuiGraphics g, String s, float ax, float ay, int color,
                                       float size, int align, float maxWidth, boolean bold) {
        if (s == null || s.isEmpty()) {
            return;
        }
        float sc = textScale(size);
        int unscaledMax = Math.max(1, (int) (maxWidth / sc));
        String clipped = this.font.plainSubstrByWidth(s, unscaledMax);
        drawScaledTextAbs(g, clipped, ax, ay, color, size, align, bold);
    }
}

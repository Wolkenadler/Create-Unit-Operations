/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import java.util.Locale;

import com.rog.unit_operations.block.LithographyBalance;
import com.rog.unit_operations.block.LithographyProcess;
import com.rog.unit_operations.client.gui.ClientResearchHint;
import com.rog.unit_operations.client.gui.MachinePanelScreen;
import com.rog.unit_operations.menu.LithographyMenu;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.ItemStack;

/**
 * <b>光刻机曝光面板（2026-12-30 新界面）</b> —— 暖瓷标题条 + 光路 / 曝光主题
 * 定制的 {@link MachinePanelScreen} 面板，对应 {@link LithographyMenu}。
 *
 * <h2>几何口径（与 {@link LithographyMenu} 建槽共用一组常量）</h2>
 * <pre>
 *   整屏逻辑尺寸  208 × 296 = 机器面板 208×190 + 10 px 缝 + 原版物品栏框 176×96
 *   标题条        (2,2) 204×15 暖瓷；黄铜下沿 y=17
 *   状态凹槽      (8,20) 192×12：LED + 状态文案 + UV 徽标
 *   电力竖条      (10,40) 14×112；右侧读数 (28,40)
 *   光路腔        (76,34) 56×124：汞灯 → 掩模版槽 → 投影物镜 → 涂胶晶圆槽
 *   掩模版槽      (95,55)      涂胶晶圆槽 (95,120)      产出槽 (159,92)
 *   曝光进度      (136,38)     条 (136,49) 64×10
 *   制程          (136,126)    档位条 (136,146) 4×14×8
 *   状态 chips    y=161（未成型 / 缺电 / 缺晶圆 / 输出满）
 *   页脚          y=175
 * </pre>
 * 缩放（1.0× 上限、不自动放大 / 0.8× 下限）、居中、槽位命中与 tooltip 全部继承
 * {@link MachinePanelScreen}；本类只重写 {@code drawMachine}。
 *
 * <h2>数据来源</h2>
 * 全部走 {@link LithographyMenu} 的只读窗口（数据槽 + 原版同步的槽内物品）：
 * 进度 / 所需刻数、FE / 容量、成型态、制程微米数、三格物品。屏幕不做本地状态修改，
 * 也不碰方块实体。
 *
 * <p>🔴 {@code net.minecraft.client.*} 只许住在本包（本工程硬纪律）。
 */
public class LithographyScreen extends MachinePanelScreen<LithographyMenu> {

    // ── 色板（与 预览/光刻机GUI-20261230/gen_preview.py 同值）─────────────────
    private static final int C_FRAME = 0xFF1B1813;
    private static final int C_PANEL = 0xFF23262B;
    private static final int C_PANEL_HI = 0xFF333840;
    private static final int C_PORCELAIN = 0xFFDCD2B4;
    private static final int C_PORCELAIN_HI = 0xFFEEE7C9;
    private static final int C_PORCELAIN_LO = 0xFFB7AB8C;
    private static final int C_BRASS_D = 0xFF75511E;
    private static final int C_BRASS = 0xFFB9833A;
    private static final int C_BRASS_L = 0xFFD6A75C;
    private static final int C_BRASS_H = 0xFFECC883;
    private static final int C_BRASS_OFF = 0xFF4A4034;
    private static final int C_CHAMBER = 0xFF0D1115;
    private static final int C_CHAMBER_EDGE = 0xFF3A4650;
    private static final int C_RECESS = 0xFF0E1114;
    private static final int C_RECESS_D = 0xFF07090B;
    private static final int C_TEXT = 0xFFEEE7C9;
    private static final int C_SUB = 0xFF8A97A3;
    private static final int C_DIM_TEXT = 0xFF7E8A96;
    private static final int C_INK = 0xFF2A251E;
    private static final int C_UV = 0xFF9B5BD0;
    private static final int C_UV_HI = 0xFFD8A6F5;
    private static final int C_UV_DIM = 0xFF5A3A78;
    private static final int C_UV_BASE = 0xFF1A1024;
    private static final int C_UV_STALL = 0xFF6B4A85;
    private static final int C_UV_STALL_HI = 0xFF9B7AB8;
    private static final int C_FE = 0xFFD9A441;
    private static final int C_FE_HI = 0xFFF2CD72;
    private static final int C_GREEN = 0xFF63C06C;
    private static final int C_GREEN_HI = 0xFF8FE08F;
    private static final int C_AMBER = 0xFFEEA055;
    private static final int C_AMBER_HI = 0xFFF2C078;
    private static final int C_ORANGE = 0xFFE8853F;
    private static final int C_RED = 0xFFCF6230;
    private static final int C_CYAN = 0xFF5FB3B8;
    private static final int C_CYAN_HI = 0xFFA8D2E2;
    private static final int C_DIM_MARK = 0xFF3C4A52;
    private static final int C_DIM_MARK_HI = 0xFF4E5C64;
    private static final int C_LENS_EDGE = 0xFF2A2118;
    private static final int C_LENS_SHADE = 0xFF8A5F26;
    private static final int C_LAMP_BODY = 0xFF262E36;
    private static final int C_LAMP_HI = 0xFF3B4650;
    private static final int C_LAMP_OFF = 0xFF2A1E36;

    private static final int PANEL_W = LithographyMenu.PANEL_W;
    private static final int PANEL_H = LithographyMenu.PANEL_H;
    private static final int FE_RAIL_BOTTOM = 150;
    private static final int FE_RAIL_H = 108;

    /** 面板当前状态（由数据槽 + 槽内物品推出）。 */
    private enum Phase {
        UNFORMED, MANUAL_STOPPED, NO_RETICLE, NO_WAFER, NO_POWER, OUTPUT_FULL, EXPOSING,
        RESEARCH_LOCKED, READY
    }

    /** 当前帧的科研门禁提示（仅成型 + 手动开启 + 无结构/料/电/输出阻塞且曝光配方被锁时非空）。 */
    private ClientResearchHint.Hint researchHint;

    public LithographyScreen(LithographyMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title, PANEL_W, PANEL_H);
    }

    // ═══════════════════════════════════════════════════════════════════════
    // 机器区绘制（父类画完底板后调用；ox/oy = 面板左上角的屏幕坐标）
    // ═══════════════════════════════════════════════════════════════════════

    @Override
    protected void drawMachine(GuiGraphics g, int ox, int oy, int mouseX, int mouseY) {
        Phase ph = phase();
        drawChassis(g, ox, oy);
        drawStatusStrip(g, ox, oy, ph);
        drawEnergyRail(g, ox, oy, ph);
        drawOpticalColumn(g, ox, oy, ph);
        drawProgressZone(g, ox, oy, ph);
        drawOutputZone(g, ox, oy, ph);
        drawProcessZone(g, ox, oy, ph);
        drawChips(g, ox, oy, ph);
        drawFooter(g, ox, oy);
    }

    // ── 状态判定 ───────────────────────────────────────────────────────────

    private Phase phase() {
        this.researchHint = null;
        if (!this.menu.isFormed()) {
            return Phase.UNFORMED;
        }
        if (!this.menu.isManualRunEnabled()) {
            // 手动停止 / 默认待机（2026-12-30）：成型后优先显示手动停止，避免旧相位与「开始」矛盾。
            return Phase.MANUAL_STOPPED;
        }
        int micron = this.menu.getProcessMicron();
        if (micron <= 0) {
            return Phase.NO_RETICLE;
        }
        int progress = this.menu.getProgress();
        boolean lowPower = this.menu.getEnergy() < LithographyBalance.FE_PER_TICK;
        boolean outFull = outputFull();
        if (progress > 0) {
            if (outFull) {
                return Phase.OUTPUT_FULL;
            }
            if (lowPower) {
                return Phase.NO_POWER;
            }
            return Phase.EXPOSING;
        }
        if (outFull) {
            return Phase.OUTPUT_FULL;
        }
        if (waferEmpty()) {
            return Phase.NO_WAFER;
        }
        if (lowPower) {
            return Phase.NO_POWER;
        }
        // 成型 / 已手动开启 / 掩模版 + 涂胶晶圆就位 / 电量够 / 未满进度 / 输出未满，仍不能曝光：
        // 4 条曝光配方全受科研门禁（tier_* 节点）⇒ 「需研究：<节点>」；
        // 没有锁定配方（已解锁）时才回到既有「就绪」。
        ClientResearchHint.Hint hint = ClientResearchHint.forLithography(this.minecraft);
        if (hint != null) {
            this.researchHint = hint;
            return Phase.RESEARCH_LOCKED;
        }
        return Phase.READY;
    }

    private boolean waferEmpty() {
        return this.menu.getWaferStack().isEmpty();
    }

    private boolean outputFull() {
        ItemStack out = this.menu.getOutputStack();
        return !out.isEmpty() && out.getCount() >= out.getMaxStackSize();
    }

    private static String statusKey(Phase ph) {
        return switch (ph) {
            case UNFORMED -> "gui.unit_operations.lithography.status.unformed";
            case MANUAL_STOPPED -> "gui.unit_operations.lithography.status.manual_stopped";
            case RESEARCH_LOCKED -> null;   // 文案由 researchHint.shortLine() 给出（带节点名）
            case NO_RETICLE -> "gui.unit_operations.lithography.status.no_reticle";
            case NO_WAFER -> "gui.unit_operations.lithography.status.no_wafer";
            case NO_POWER -> "gui.unit_operations.lithography.status.no_power";
            case OUTPUT_FULL -> "gui.unit_operations.lithography.status.output_full";
            case EXPOSING -> "gui.unit_operations.lithography.status.exposing";
            case READY -> "gui.unit_operations.lithography.status.ready";
        };
    }

    private static int statusColor(Phase ph) {
        return switch (ph) {
            case UNFORMED -> C_RED;
            case MANUAL_STOPPED -> C_AMBER;
            case RESEARCH_LOCKED -> C_AMBER;
            case EXPOSING -> C_GREEN;
            case READY -> C_TEXT;
            case OUTPUT_FULL -> C_ORANGE;
            default -> C_AMBER;
        };
    }

    private static int statusHi(Phase ph) {
        return switch (ph) {
            case UNFORMED -> C_ORANGE;
            case MANUAL_STOPPED -> C_AMBER_HI;
            case RESEARCH_LOCKED -> C_AMBER_HI;
            case EXPOSING -> C_GREEN_HI;
            case READY -> C_PORCELAIN_HI;
            case OUTPUT_FULL -> C_AMBER_HI;
            default -> C_AMBER_HI;
        };
    }

    // ── 底盘 / 标题条 ──────────────────────────────────────────────────────

    private void drawChassis(GuiGraphics g, int ox, int oy) {
        fill(g, ox, oy, PANEL_W, PANEL_H, C_FRAME);
        fill(g, ox + 2, oy + 2, PANEL_W - 4, PANEL_H - 4, C_PANEL);
        fill(g, ox + 2, oy + 2, PANEL_W - 4, 1, C_PANEL_HI);
        // 暖瓷标题条
        fill(g, ox + 2, oy + 2, PANEL_W - 4, 15, C_PORCELAIN);
        fill(g, ox + 2, oy + 2, PANEL_W - 4, 1, C_PORCELAIN_HI);
        fill(g, ox + 2, oy + 16, PANEL_W - 4, 1, C_PORCELAIN_LO);
        fill(g, ox + 2, oy + 17, PANEL_W - 4, 1, C_BRASS);
        fill(g, ox + 2, oy + 18, PANEL_W - 4, 1, 0xFF15120E);
        // 掩模版徽标（4 格图形）
        fill(g, ox + 8, oy + 5, 10, 10, C_BRASS_D);
        fill(g, ox + 9, oy + 6, 8, 8, 0xFFE8DCBC);
        fill(g, ox + 10, oy + 8, 2, 2, C_BRASS_D);
        fill(g, ox + 13, oy + 8, 2, 2, C_BRASS_D);
        fill(g, ox + 10, oy + 11, 2, 2, C_BRASS_D);
        fill(g, ox + 13, oy + 11, 2, 2, C_BRASS_D);
        drawTextClipped(g, tr("gui.unit_operations.lithography.header"),
                ox + PANEL_W / 2.0F, oy + 5, C_INK, 1.0F, 1, 168);
        fill(g, ox + 194, oy + 8, 3, 3, C_BRASS_D);
        fill(g, ox + 194, oy + 8, 1, 1, C_BRASS_H);
    }

    // ── 状态凹槽 ───────────────────────────────────────────────────────────

    private void drawStatusStrip(GuiGraphics g, int ox, int oy, Phase ph) {
        fill(g, ox + 8, oy + 20, 192, 12, C_RECESS);
        fill(g, ox + 8, oy + 20, 192, 1, C_RECESS_D);
        fill(g, ox + 8, oy + 31, 192, 1, 0xFF1B232A);
        int col = statusColor(ph);
        fill(g, ox + 11, oy + 23, 6, 6, C_FRAME);
        fill(g, ox + 12, oy + 24, 4, 4, col);
        fill(g, ox + 12, oy + 24, 4, 1, statusHi(ph));
        String statusText;
        if (ph == Phase.RESEARCH_LOCKED && this.researchHint != null) {
            statusText = this.researchHint.shortLine().getString();
        } else {
            String key = statusKey(ph);
            statusText = key == null ? "" : tr(key);
        }
        drawTextClipped(g, statusText, ox + 20, oy + 22, col, 1.0F, 0, 156);
        fill(g, ox + 181, oy + 22, 16, 9, C_UV_BASE);
        fill(g, ox + 181, oy + 22, 16, 1, C_UV_DIM);
        drawText(g, "UV", ox + 189, oy + 24, C_UV_HI, 0.62F, 1);
    }

    // ── 左侧：FE 电力竖条 + 读数 + 对准靶标 ─────────────────────────────────

    private void drawEnergyRail(GuiGraphics g, int ox, int oy, Phase ph) {
        fill(g, ox + 10, oy + 40, 14, 112, C_CHAMBER_EDGE);
        fill(g, ox + 11, oy + 41, 12, 110, C_RECESS_D);
        fill(g, ox + 12, oy + 42, 10, FE_RAIL_H, 0xFF10141A);
        int energy = Math.max(0, this.menu.getEnergy());
        int cap = Math.max(0, this.menu.getEnergyMax());
        float frac = ratio(energy, cap);
        int fh = Math.round(FE_RAIL_H * frac);
        if (energy > 0 && fh == 0) {
            fh = 1;
        }
        fh = Math.max(0, Math.min(FE_RAIL_H, fh));
        boolean low = energy > 0 && energy < LithographyBalance.FE_PER_TICK;
        int fc = low ? C_RED : C_FE;
        int fhi = low ? C_ORANGE : C_FE_HI;
        if (fh > 0) {
            fill(g, ox + 12, oy + FE_RAIL_BOTTOM - fh, 10, fh, fc);
            fill(g, ox + 12, oy + FE_RAIL_BOTTOM - fh, 10, 1, fhi);
        }
        for (int p : new int[] {25, 50, 75}) {
            int ty = FE_RAIL_BOTTOM - Math.round(FE_RAIL_H * p / 100.0F);
            fill(g, ox + 12, oy + ty, 10, 1, 0xFF2A323A);
        }
        drawText(g, tr("gui.unit_operations.lithography.energy"), ox + 28, oy + 40,
                C_TEXT, 0.95F, 0);
        drawTextClipped(g, fmt(energy), ox + 28, oy + 51, C_FE_HI, 0.85F, 0, 44);
        drawTextClipped(g, "/ " + fmt(cap), ox + 28, oy + 61, C_SUB, 0.75F, 0, 44);
        drawText(g, "FE", ox + 28, oy + 70, C_SUB, 0.7F, 0);
        fill(g, ox + 28, oy + 82, 40, 1, C_CHAMBER_EDGE);
        drawTextClipped(g,
                Component.translatable("gui.unit_operations.lithography.draw_value",
                        fmt(LithographyBalance.FE_PER_TICK)).getString(),
                ox + 28, oy + 88, C_TEXT, 0.72F, 0, 44);
        boolean aligned = ph != Phase.UNFORMED && this.menu.getProcessMicron() > 0
                && !waferEmpty();
        drawAlignmentTarget(g, ox + 50, oy + 125, aligned);
    }

    /** 左下角对准靶标（装饰；中心点亮 = 已对准）。 */
    private void drawAlignmentTarget(GuiGraphics g, int cx, int cy, boolean active) {
        int line = 0xFF3A4650;
        fill(g, cx - 12, cy, 25, 1, line);
        fill(g, cx, cy - 12, 1, 25, line);
        int ring = 0xFF6E5A36;
        int inner = active ? C_CYAN : C_DIM_MARK;
        int hi = active ? C_CYAN_HI : C_DIM_MARK_HI;
        for (int dy = -8; dy <= 8; dy++) {
            for (int dx = -8; dx <= 8; dx++) {
                double dist = Math.sqrt(dx * dx + dy * dy);
                if (dist >= 7.0D && dist <= 8.4D) {
                    fill(g, cx + dx, cy + dy, 1, 1, ring);
                }
                if (dist >= 2.4D && dist <= 3.4D) {
                    fill(g, cx + dx, cy + dy, 1, 1, inner);
                }
            }
        }
        fill(g, cx, cy, 1, 1, hi);
    }

    // ── 中央：光路腔（汞灯 → 掩模版 → 物镜 → 晶圆）──────────────────────────

    private void drawOpticalColumn(GuiGraphics g, int ox, int oy, Phase ph) {
        boolean formed = this.menu.isFormed();
        int micron = this.menu.getProcessMicron();
        int progress = this.menu.getProgress();
        int required = this.menu.getRequiredTicks();
        boolean waferPresent = !waferEmpty();
        boolean lowPower = this.menu.getEnergy() < LithographyBalance.FE_PER_TICK;
        boolean lampOn = formed && micron > 0 && (waferPresent || progress > 0);
        boolean exposing = ph == Phase.EXPOSING;
        boolean aligned = formed && micron > 0 && waferPresent;

        fill(g, ox + 76, oy + 34, 56, 124, C_CHAMBER);
        fill(g, ox + 76, oy + 34, 56, 1, C_CHAMBER_EDGE);
        fill(g, ox + 76, oy + 157, 56, 1, C_CHAMBER_EDGE);
        fill(g, ox + 76, oy + 34, 1, 124, C_CHAMBER_EDGE);
        fill(g, ox + 131, oy + 34, 1, 124, C_CHAMBER_EDGE);
        // 四角对准括角
        int corner = 0xFF3F4E5A;
        fill(g, ox + 79, oy + 37, 4, 1, corner);
        fill(g, ox + 79, oy + 37, 1, 4, corner);
        fill(g, ox + 126, oy + 37, 4, 1, corner);
        fill(g, ox + 129, oy + 37, 1, 4, corner);
        fill(g, ox + 79, oy + 153, 4, 1, corner);
        fill(g, ox + 79, oy + 150, 1, 4, corner);
        fill(g, ox + 126, oy + 153, 4, 1, corner);
        fill(g, ox + 129, oy + 150, 1, 4, corner);
        // 汞灯灯室
        fill(g, ox + 88, oy + 36, 4, 8, C_BRASS_L);
        fill(g, ox + 116, oy + 36, 4, 8, C_BRASS_L);
        fill(g, ox + 88, oy + 36, 4, 1, C_BRASS_H);
        fill(g, ox + 116, oy + 36, 4, 1, C_BRASS_H);
        fill(g, ox + 88, oy + 42, 4, 1, C_BRASS_D);
        fill(g, ox + 116, oy + 42, 4, 1, C_BRASS_D);
        fill(g, ox + 91, oy + 37, 26, 6, C_LAMP_BODY);
        fill(g, ox + 91, oy + 37, 26, 1, C_LAMP_HI);
        fill(g, ox + 94, oy + 38, 20, 4, C_UV_BASE);
        if (lampOn) {
            int lampMid = exposing ? C_UV_HI : C_UV;
            int lampHi = exposing ? 0xFFF4E6FF : C_UV_HI;
            fill(g, ox + 96, oy + 39, 16, 2, lampMid);
            fill(g, ox + 100, oy + 39, 8, 2, lampHi);
        } else {
            fill(g, ox + 96, oy + 39, 16, 2, C_LAMP_OFF);
        }
        int rail = lampOn ? C_UV_DIM : 0xFF2A1F33;
        fill(g, ox + 88, oy + 44, 2, 10, rail);
        fill(g, ox + 118, oy + 44, 2, 10, rail);
        drawText(g, tr("gui.unit_operations.lithography.slot.reticle"),
                ox + 104, oy + 45, C_TEXT, 0.85F, 1);
        drawSlotWell(g, ox + LithographyMenu.SLOT_RETICLE_X,
                oy + LithographyMenu.SLOT_RETICLE_Y);
        drawLFrame(g, ox, oy, 92, 52, 24, 24, 5, C_BRASS_L);

        // 投影物镜三环
        for (int cy : new int[] {83, 95, 107}) {
            fill(g, ox + 86, oy + cy - 2, 36, 1, C_LENS_EDGE);
            fill(g, ox + 85, oy + cy - 1, 38, 1, C_BRASS);
            fill(g, ox + 84, oy + cy, 40, 1, C_BRASS_L);
            fill(g, ox + 85, oy + cy + 1, 38, 1, C_LENS_SHADE);
            fill(g, ox + 86, oy + cy + 2, 36, 1, C_LENS_EDGE);
            fill(g, ox + 87, oy + cy - 1, 6, 1, C_BRASS_H);
            fill(g, ox + 117, oy + cy - 1, 4, 1, C_BRASS_H);
        }
        // 紫外光束（填充高度 = 曝光进度）
        fill(g, ox + 101, oy + 75, 6, 42, C_UV_BASE);
        for (int gy = 75; gy < 117; gy += 4) {
            fill(g, ox + 103, oy + gy, 1, 2, 0xFF2A1D3A);
        }
        float frac = ratio(progress, required);
        int bfh = Math.max(0, Math.min(42, Math.round(42 * frac)));
        if (bfh > 0) {
            int bc = lowPower ? C_UV_STALL : C_UV;
            int bhi = lowPower ? C_UV_STALL_HI : C_UV_HI;
            int bfront = lowPower ? C_UV_STALL_HI : 0xFFF4E6FF;
            int by = 117 - bfh;
            fill(g, ox + 101, oy + by, 6, bfh, bc);
            fill(g, ox + 103, oy + by, 2, bfh, bhi);
            fill(g, ox + 101, oy + by, 6, 1, bfront);
        }
        // 对准十字
        int ac = aligned ? C_CYAN : C_DIM_MARK;
        int ahi = aligned ? C_CYAN_HI : C_DIM_MARK_HI;
        drawCrosshair(g, ox + 80, oy + 95, ac, ahi);
        drawCrosshair(g, ox + 127, oy + 95, ac, ahi);

        // 涂胶晶圆槽 + 晶圆台
        drawSlotWell(g, ox + LithographyMenu.SLOT_WAFER_X,
                oy + LithographyMenu.SLOT_WAFER_Y);
        drawLFrame(g, ox, oy, 92, 117, 24, 24, 5, C_BRASS_L);
        drawText(g, tr("gui.unit_operations.lithography.slot.wafer_full"),
                ox + 104, oy + 143, C_TEXT, 0.85F, 1);
        fill(g, ox + 86, oy + 153, 36, 1, C_BRASS_L);
        fill(g, ox + 86, oy + 154, 36, 2, C_LENS_EDGE);
    }

    private void drawCrosshair(GuiGraphics g, int cx, int cy, int color, int center) {
        fill(g, cx, cy - 2, 1, 5, color);
        fill(g, cx - 2, cy, 5, 1, color);
        fill(g, cx, cy, 1, 1, center);
    }

    // ── 右上：曝光进度 ─────────────────────────────────────────────────────

    private void drawProgressZone(GuiGraphics g, int ox, int oy, Phase ph) {
        int progress = this.menu.getProgress();
        int required = this.menu.getRequiredTicks();
        float frac = ratio(progress, required);
        boolean lowPower = this.menu.getEnergy() < LithographyBalance.FE_PER_TICK;
        drawText(g, tr("gui.unit_operations.lithography.progress"), ox + 136, oy + 38,
                C_SUB, 0.78F, 0);
        drawText(g, Math.round(100 * frac) + "%", ox + 200, oy + 38,
                C_UV_HI, 0.9F, 2);
        fill(g, ox + 136, oy + 49, 64, 10, 0xFF0D1013);
        fill(g, ox + 137, oy + 50, 62, 8, 0xFF0B0E12);
        int fw = Math.max(0, Math.min(62, Math.round(62 * frac)));
        if (fw > 0) {
            fill(g, ox + 137, oy + 50, fw, 8, lowPower ? C_UV_STALL : C_UV);
            fill(g, ox + 137, oy + 50, fw, 1, lowPower ? C_UV_STALL_HI : C_UV_HI);
        }
        for (int p : new int[] {25, 50, 75}) {
            int tx = 137 + Math.round(62 * p / 100.0F);
            fill(g, ox + tx, oy + 51, 1, 6, 0xFF241A30);
        }
        drawTextClipped(g,
                Component.translatable("gui.unit_operations.lithography.ticks",
                        progress, required).getString(),
                ox + 136, oy + 62, C_TEXT, 0.75F, 0, 64);
        fill(g, ox + 136, oy + 73, 64, 1, 0xFF343E48);
    }

    // ── 右中：产出槽 + 流向箭头 ─────────────────────────────────────────────

    private void drawOutputZone(GuiGraphics g, int ox, int oy, Phase ph) {
        ItemStack out = this.menu.getOutputStack();
        boolean hasOut = !out.isEmpty();
        drawText(g, tr("gui.unit_operations.lithography.slot.output"), ox + 136, oy + 78,
                C_SUB, 0.8F, 0);
        String outState;
        int outCol;
        if (!hasOut) {
            outState = tr("gui.unit_operations.lithography.output.empty");
            outCol = C_DIM_TEXT;
        } else if (out.getCount() >= out.getMaxStackSize()) {
            outState = tr("gui.unit_operations.lithography.output.full");
            outCol = C_AMBER;
        } else {
            outState = tr("gui.unit_operations.lithography.output.ready");
            outCol = C_TEXT;
        }
        drawText(g, outState, ox + 200, oy + 78, outCol, 0.72F, 2);
        int arrow = hasOut ? C_GREEN
                : (this.menu.isFormed() && this.menu.getProcessMicron() > 0
                        ? C_BRASS_L : C_BRASS_OFF);
        fill(g, ox + 133, oy + 99, 19, 2, arrow);
        fill(g, ox + 152, oy + 96, 1, 8, arrow);
        fill(g, ox + 153, oy + 97, 1, 6, arrow);
        fill(g, ox + 154, oy + 98, 1, 4, arrow);
        fill(g, ox + 155, oy + 99, 1, 2, arrow);
        drawSlotWell(g, ox + LithographyMenu.SLOT_OUTPUT_X,
                oy + LithographyMenu.SLOT_OUTPUT_Y);
        drawLFrame(g, ox, oy, 156, 89, 22, 22, 4, C_BRASS_L);
        if (hasOut) {
            drawTextClipped(g, out.getHoverName().getString(), ox + 168, oy + 111,
                    C_TEXT, 0.68F, 1, 62);
        }
        fill(g, ox + 136, oy + 122, 64, 1, 0xFF343E48);
    }

    // ── 右下：制程档位 ─────────────────────────────────────────────────────

    private void drawProcessZone(GuiGraphics g, int ox, int oy, Phase ph) {
        int micron = this.menu.getProcessMicron();
        drawText(g, tr("gui.unit_operations.lithography.process"), ox + 136, oy + 126,
                C_SUB, 0.8F, 0);
        String value = micron > 0
                ? Component.translatable("gui.unit_operations.lithography.process.readout",
                        micron).getString()
                : "—";
        drawTextClipped(g, value, ox + 200, oy + 131,
                micron > 0 ? C_BRASS_H : 0xFF5A6570, 1.5F, 2, 62);
        for (int i = 0; i < LithographyProcess.TIER_COUNT; i++) {
            int x = 136 + 15 * i;
            boolean on = micron == LithographyProcess.MICRONS[i];
            int border = on ? C_BRASS_D : 0xFF343E48;
            int face = on ? C_BRASS_L : 0xFF1E242B;
            fill(g, ox + x, oy + 146, 14, 8, border);
            fill(g, ox + x + 1, oy + 147, 12, 6, face);
            if (on) {
                fill(g, ox + x + 1, oy + 147, 12, 1, C_BRASS_H);
            }
            drawTextClipped(g, String.valueOf(LithographyProcess.MICRONS[i]),
                    ox + x + 7, oy + 148, on ? C_INK : C_DIM_TEXT, 0.55F, 1, 12);
        }
    }

    // ── 底部：状态 chips ───────────────────────────────────────────────────

    private void drawChips(GuiGraphics g, int ox, int oy, Phase ph) {
        boolean formed = this.menu.isFormed();
        int micron = this.menu.getProcessMicron();
        int progress = this.menu.getProgress();
        int energy = this.menu.getEnergy();
        boolean lowPower = energy < LithographyBalance.FE_PER_TICK;
        boolean waferPresent = !waferEmpty();
        String[] names = {
                tr("gui.unit_operations.lithography.chip.unformed"),
                tr("gui.unit_operations.lithography.chip.no_power"),
                tr("gui.unit_operations.lithography.chip.no_wafer"),
                tr("gui.unit_operations.lithography.chip.output_full"),
        };
        boolean[] active = {
                !formed,
                formed && micron > 0 && (waferPresent || progress > 0) && lowPower,
                formed && micron > 0 && !waferPresent && progress == 0,
                outputFull(),
        };
        int[][] bg = {
                {0xFFB24A26, C_RED},
                {0xFFB8702E, C_AMBER},
                {0xFF9A7428, C_FE},
                {0xFFA04A24, C_ORANGE},
        };
        float ts = 0.8F;
        int n = names.length;
        int[] widths = new int[n];
        int total = 0;
        for (int i = 0; i < n; i++) {
            widths[i] = Math.round(this.font.width(names[i]) * ts) + 10;
            total += widths[i];
        }
        int gap = 3;
        total += gap * (n - 1);
        int cx = (PANEL_W - total) / 2;
        for (int i = 0; i < n; i++) {
            int w = widths[i];
            if (active[i]) {
                fill(g, ox + cx, oy + 161, w, 10, 0xFF0D1013);
                fill(g, ox + cx + 1, oy + 162, w - 2, 8, bg[i][0]);
                fill(g, ox + cx + 1, oy + 162, w - 2, 1, bg[i][1]);
                drawTextClipped(g, names[i], ox + cx + w / 2.0F, oy + 163, C_TEXT,
                        ts, 1, w - 4);
            } else {
                fill(g, ox + cx, oy + 161, w, 10, 0xFF343E48);
                fill(g, ox + cx + 1, oy + 162, w - 2, 8, 0xFF1E242B);
                drawTextClipped(g, names[i], ox + cx + w / 2.0F, oy + 163, C_DIM_TEXT,
                        ts, 1, w - 4);
            }
            cx += w + gap;
        }
    }

    // ── 页脚 ───────────────────────────────────────────────────────────────

    private void drawFooter(GuiGraphics g, int ox, int oy) {
        fill(g, ox + 8, oy + 175, 192, 1, 0xFF343E48);
        drawText(g, tr("gui.unit_operations.lithography.footer"),
                ox + 104, oy + 178, 0xFF7C8792, 0.68F, 1);
        fill(g, ox + 4, oy + 184, 3, 3, 0xFF100D0A);
        fill(g, ox + 5, oy + 185, 2, 2, C_BRASS);
        fill(g, ox + 201, oy + 184, 3, 3, 0xFF100D0A);
        fill(g, ox + 202, oy + 185, 2, 2, C_BRASS);
    }

    // ── 绘制原语 ───────────────────────────────────────────────────────────

    private void drawLFrame(GuiGraphics g, int ox, int oy, int x, int y, int w, int h,
                            int len, int color) {
        fill(g, ox + x, oy + y, len, 1, color);
        fill(g, ox + x, oy + y, 1, len, color);
        fill(g, ox + x + w - len, oy + y, len, 1, color);
        fill(g, ox + x + w - 1, oy + y, 1, len, color);
        fill(g, ox + x, oy + y + h - 1, len, 1, color);
        fill(g, ox + x, oy + y + h - len, 1, len, color);
        fill(g, ox + x + w - len, oy + y + h - 1, len, 1, color);
        fill(g, ox + x + w - 1, oy + y + h - len, 1, len, color);
    }

    private static String tr(String key) {
        return Component.translatable(key).getString();
    }

    /**
     * 父类 render 之后补 hover：状态凹槽（x=8..200、y=20..32，面板逻辑坐标）正在显示
     * 「需研究」时，悬停它给出完整前置（{@link ClientResearchHint.Hint#fullLine()}）。
     */
    @Override
    public void render(GuiGraphics graphics, int mouseX, int mouseY, float partialTick) {
        super.render(graphics, mouseX, mouseY, partialTick);
        if (this.researchHint == null) {
            return;
        }
        double lx = toLogicalX(mouseX);
        double ly = toLogicalY(mouseY);
        if (lx >= 8 && lx < 200 && ly >= 20 && ly < 32) {
            graphics.renderTooltip(this.font, this.researchHint.fullLine(), mouseX, mouseY);
        }
    }

    private static String fmt(int n) {
        return String.format(Locale.ROOT, "%,d", n);
    }
}

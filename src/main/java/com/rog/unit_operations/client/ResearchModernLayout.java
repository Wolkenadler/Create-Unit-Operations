/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

/**
 * <b>现代研究界面屏幕分区（纯类，零 MC import）</b>。
 *
 * <p>设计画布基准 1280×720（{@code 预览/研究界面-20261230/截图-审查后-T2-整屏.png}）：
 * <pre>
 *   顶栏 52：机器标识（EN 标题 + 中文名·副题）· 状态胶囊 · 维护 · ×
 *   中部：画布标题 38 + 竖向树画布 │ 右侧详情（滚动）+ 状态面板
 *   底部队列条 88
 * </pre>
 * 窗口逻辑尺寸变化时整体等比缩放：{@code scale = clamp(min(w/1280, h/720), 0.35, 3)}，
 * 所有 rect 坐标都在「设计单位」里（Screen 绘制时 pose 统一按 scale 放大；鼠标坐标除以 scale）。
 */
public final class ResearchModernLayout {

    private ResearchModernLayout() {
    }

    /** 设计画布基准。 */
    public static final float BASE_W = 1280f;
    /** 设计画布基准。 */
    public static final float BASE_H = 720f;
    /** 统一缩放上下限。 */
    public static final float MIN_SCALE = 0.35f;
    /** 统一缩放上下限。 */
    public static final float MAX_SCALE = 3.0f;
    /** 外留白 / 分区间隙。 */
    public static final float PAD = 12f;
    /** 分区间隙。 */
    public static final float GAP = 8f;
    /** 顶栏高。 */
    public static final float TOP_H = 52f;
    /** 画布标题栏高。 */
    public static final float CANVAS_HEAD_H = 38f;
    /** 底部队列条高。 */
    public static final float QUEUE_H = 88f;
    /** 顶栏关闭键边长。 */
    public static final float CLOSE_SIZE = 30f;
    /** 顶栏维护键宽。 */
    public static final float MAINT_W = 76f;

    /** 设计坐标矩形。 */
    public record Rect(float x, float y, float w, float h) {
        public boolean contains(double px, double py) {
            return px >= x && px < x + w && py >= y && py < y + h;
        }

        public float right() {
            return x + w;
        }

        public float bottom() {
            return y + h;
        }
    }

    /** 屏幕分区结果（设计坐标 + 缩放因子）。 */
    public record Screen(int width, int height, float scale, float designW, float designH,
                         Rect top, Rect closeBtn, Rect maintBtn, Rect canvas, Rect canvasHead,
                         Rect canvasBody, Rect side, Rect detail, Rect status, Rect queue, Rect minimap) {
        /** 逻辑窗口坐标 → 设计坐标 X。 */
        public double dx(double mouseX) {
            return mouseX / scale;
        }

        /** 逻辑窗口坐标 → 设计坐标 Y。 */
        public double dy(double mouseY) {
            return mouseY / scale;
        }
    }

    /** 按当前窗口逻辑尺寸与机器等级（0/1/2）计算分区。 */
    public static Screen layout(int width, int height, int tier) {
        int w = Math.max(1, width);
        int h = Math.max(1, height);
        float scale = Math.max(MIN_SCALE, Math.min(MAX_SCALE,
                Math.min(w / BASE_W, h / BASE_H)));
        float W = w / scale;
        float H = h / scale;
        ResearchModernTheme.Theme theme = ResearchModernTheme.forTier(tier);
        Rect top = new Rect(PAD, 10f, Math.max(0f, W - 2 * PAD), TOP_H);
        float cs = CLOSE_SIZE;
        Rect close = new Rect(top.right() - 10f - cs, top.y() + (TOP_H - cs) / 2f, cs, cs);
        float mw = MAINT_W;
        float mh = 30f;
        Rect maint = new Rect(close.x() - 6f - mw, top.y() + (TOP_H - mh) / 2f, mw, mh);
        float midTop = top.bottom() + GAP;
        Rect queue = new Rect(PAD, Math.max(midTop, H - 12f - QUEUE_H), Math.max(0f, W - 2 * PAD), QUEUE_H);
        float midBottom = Math.max(midTop, queue.y() - GAP);
        float midH = midBottom - midTop;
        float sideW = Math.min(theme.sideW, Math.max(220f, (W - 2 * PAD - GAP) * 0.42f));
        sideW = Math.max(0f, Math.min(sideW, Math.max(0f, W - 2 * PAD - GAP - 200f)));
        Rect side = new Rect(W - PAD - sideW, midTop, sideW, midH);
        float statusH = Math.max(120f, Math.min(176f, midH * 0.30f));
        if (statusH > midH) {
            statusH = midH;
        }
        Rect status = new Rect(side.x(), side.bottom() - statusH, sideW, statusH);
        float detailH = Math.max(0f, status.y() - GAP - midTop);
        Rect detail = new Rect(side.x(), midTop, sideW, detailH);
        float canvasW = Math.max(0f, side.x() - GAP - PAD);
        Rect canvas = new Rect(PAD, midTop, canvasW, midH);
        Rect canvasHead = new Rect(canvas.x(), canvas.y(), canvas.w(), Math.min(CANVAS_HEAD_H, canvas.h()));
        Rect canvasBody = new Rect(canvas.x(), canvasHead.bottom(), canvas.w(),
                Math.max(0f, canvas.h() - canvasHead.h()));
        float mmW = Math.min(132f, Math.max(60f, canvasBody.w() * 0.18f));
        float mmH = Math.min(100f, Math.max(48f, canvasBody.h() * 0.22f));
        Rect minimap = new Rect(canvasBody.right() - 10f - mmW, canvasBody.bottom() - 10f - mmH, mmW, mmH);
        return new Screen(w, h, scale, W, H, top, close, maint, canvas, canvasHead, canvasBody,
                side, detail, status, queue, minimap);
    }
}

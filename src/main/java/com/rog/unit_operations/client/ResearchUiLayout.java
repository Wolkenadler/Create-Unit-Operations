/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import com.rog.unit_operations.research.ResearchNode;
import com.rog.unit_operations.research.ResearchTree;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

/**
 * <b>研究终端界面的几何 / 配色 / 泳道树 / 同步编码唯一真值</b> —— 纯类，零 MC import（照 ManualLayout）。
 *
 * <h2>谁吃这一份</h2>
 * <ul>
 *   <li>{@code ResearchTerminalScreen}：全屏布局 {@link #layout(int, int)}（按窗口逻辑宽高动态算）、
 *       终末地式泳道树 {@link #bundledLanes()} / {@link #treeGeom(boolean, LaneTree)}、
 *       蓝图配色、缩放范围、按钮号；</li>
 *   <li>{@code ResearchTerminalMenu} / {@code ResearchTerminalBlockEntity} /
 *       {@code MinicomputerTerminalBlockEntity}：{@link #DATA_COUNT} 个容器数据下标（36 节点 / 20 槽队列）、
 *       故障码 / 相位编码、按钮号编解码；</li>
 *   <li>离线自测（第 140 组）：多分辨率下分区两两不相交 / 不越界、泳道树 35 节点落位、
 *       下标 ↔ 位掩码 ↔ 按钮号往返。</li>
 * </ul>
 *
 * <h2>全屏布局（逻辑像素；基准 1600×900 = 预览 C 节 预览/晶体管-巨构与UI-20261227）</h2>
 * <pre>
 *   (0,0) 顶栏 1600×44 ── 标题 / 副题 / 状态胶囊 / × 关闭 (1560,8,28,28)
 *   (12,56)  树画布 1160×748（7 条类别泳道 × 前置深度列 0..10）   (1184,56)  详情 404×430
 *   (12,816) 日志 1160×72                                      (1184,498) 队列 404×230
 *                                                              (1184,740) 状态 404×148
 * </pre>
 * <p>窗口尺寸变化时调用 {@link #layout(int, int)} 重算（顶栏高 clamp(h·0.049,34,56) · 日志高
 * clamp(h·0.080,52,84) · 侧栏宽 clamp(floor(w·0.253),268,460) · 三块侧栏按 430:230:148 分）；
 * 宽 &lt; 1000 用 compact 节点卡（120×42 / 列距 132 / 行距 48）；逻辑尺寸过小（w &lt; 900 或 h &lt; 480，
 * 如 GUI scale 3/4 的 640×360 / 480×270）时回退：间隙 12→6、侧栏收窄到 w×0.36（120..268）、顶栏下限 22、日志下限 30；
 * 侧栏三块不再按 430:230:148 分，而是队列 122 / 状态 74 / 详情余量（≥100），空间不足时详情保 100、其余按 38:62 分。
 * <p>「平滑面板 + 大字号」视觉返工（2026-12-27）：节点卡 / 列距 / 行距 / 泳道标题宽放大以容纳 1.25× 标题
 * （正常 136×48 / 150 / 54 / 96，整树世界 1752×930；compact 120×42 / 132 / 48 / 88，世界 1548×818），
 * 并为预烘焙圆角 / 柔光贴图新增 {@code COL_*_TOP/BOT} 渐变端点与柔光色（纯常量，零 MC import）。
 */
public final class ResearchUiLayout {

    private ResearchUiLayout() {
    }

    /**
     * 研究节点数（不含起点；= {@code ResearchTree.bundled().researchCount()}）。
     * 2026-12-29 储能电池终稿：57 → 60（+3 电池节点：镍氢 / 钴酸锂 / 锂硫；仍 &lt; 64 位掩码上限）。
     * 2026-12-29 氢氧燃料电池：60 → 61（+1 gas 节点 fuel_cell_power；仍 &lt; 64 位掩码上限）。
     * 2026-12-29 太阳能光伏电站：61 → 62（+1 metal 节点 solar_power；仍 &lt; 64 位掩码上限）。
     * 2026-12-31 附魔书：62 → 63（+1 metal 节点 relic_analysis）。
     * 2026-12-31 金属锭/发酵浸取罐：63 → 64（熔铸炉→热法冶金原位替换、末尾 +1 chem 节点 fermenter）。
     * 2026-12-31 食物/药剂：64 → 65（末尾 +1 chem 节点 formulation_nutrition，index 65）。
     * 65 超过单个 long 的 64 位：完成掩码统一用 {@link DoneMask} 两段 long（low 节点 0..63，
     * high 的 bit 0 = 节点 64），终端容器数据拆 5 段 16 位（0 / 35 / 36 / 62 / 63）。
     */
    public static final int NODE_COUNT = 65;

    // ── 全屏布局（逻辑像素；GUI scale 之后的逻辑坐标；基准 1600×900）──────────
    /** 紧凑布局阈值：窗口逻辑宽 &lt; 1000 时节点卡 / 列距 / 行距收窄。 */
    public static final int COMPACT_WIDTH = 1000;
    /** 面板外边距 / 分区间隙。 */
    public static final int GAP = 12;
    /** 顶栏高下限（clamp(h × 0.049, 34, 56)）。 */
    public static final int MIN_TOP_H = 34;
    /** 顶栏高上限。 */
    public static final int MAX_TOP_H = 56;
    /** 日志条高下限（clamp(h × 0.080, 52, 84)）。 */
    public static final int MIN_LOG_H = 52;
    /** 日志条高上限。 */
    public static final int MAX_LOG_H = 84;
    /** 侧栏宽下限（clamp(floor(w × 0.253), 268, 460)）。 */
    public static final int MIN_SIDE_W = 268;
    /** 侧栏宽上限。 */
    public static final int MAX_SIDE_W = 460;
    /** 顶栏关闭键边长。 */
    public static final int CLOSE_SIZE = 28;
    /** 侧栏三块（详情 / 队列 / 状态）高度权重：基准 1600×900 = 430 : 230 : 148。 */
    public static final int SIDE_WEIGHT_DETAIL = 430;
    /** 队列高度权重。 */
    public static final int SIDE_WEIGHT_QUEUE = 230;
    /** 状态高度权重。 */
    public static final int SIDE_WEIGHT_STATUS = 148;
    /** 三块权重之和。 */
    public static final int SIDE_WEIGHT_SUM = SIDE_WEIGHT_DETAIL + SIDE_WEIGHT_QUEUE + SIDE_WEIGHT_STATUS;

    /** 缩放范围下限。 */
    public static final double MIN_ZOOM = 0.35;
    /** 缩放范围上限。 */
    public static final double MAX_ZOOM = 2.4;
    /** 「全览」缩放上限（默认全览可能更小）。 */
    public static final double FIT_MAX_ZOOM = 1.0;
    /** 「聚焦」缩放。 */
    public static final double FOCUS_ZOOM = 1.15;
    /** 「全览」四周留白（世界像素）。 */
    public static final double FIT_PAD = 40.0;
    /** 节点副题显示阈值（zoom ≥ 0.92）。 */
    public static final double SUB_ZOOM = 0.92;
    /** 节点标题显示阈值（zoom ≥ 0.42）。 */
    public static final double LABEL_ZOOM = 0.42;
    /** 队列面板每页行数。 */
    public static final int QUEUE_ROWS = 8;
    /** 详情标题放大倍率（pose scale；2026-12-27 平滑返工 1.5 → 1.75）。 */
    public static final float DETAIL_TITLE_SCALE = 1.75f;

    /** 面板内矩形（逻辑像素）。 */
    public record Rect(int x, int y, int w, int h) {
        /** 点是否落在矩形内（左闭右开）。 */
        public boolean contains(int px, int py) {
            return px >= x && px < x + w && py >= y && py < y + h;
        }

        /** 右边界。 */
        public int right() {
            return x + w;
        }

        /** 下边界。 */
        public int bottom() {
            return y + h;
        }
    }

    // ── 终末地式泳道树（7 条类别泳道 + 深度列）────────────────────────────────
    /** 节点在泳道树里的位置：泳道下标、泳道内行、深度列、原 pos.row。 */
    public record Slot(int lane, int lrow, int col, int row) {
    }

    /** 一条类别泳道（终末地式）：id / 中文 / EN 短码 / 点缀色（ARGB）。 */
    public record Lane(String id, String zh, String en, int color) {
    }

    /** 7 条类别泳道（顺序 = 终末地式：基础/起点 → 化工与电解 → 气体化工 → 冶金与材料 → 硅片前道 → 掩模与光刻 → 后道封装）。 */
    public static final List<Lane> LANES = List.of(
            new Lane("root", "基础/起点", "START", 0xFFE8F4FF),
            new Lane("chem", "化工与电解", "CHEM", 0xFF5FD6E8),
            new Lane("gas", "气体化工", "GAS", 0xFF8C9EFF),
            new Lane("metal", "冶金与材料", "METAL", 0xFFFFB86B),
            new Lane("fab", "硅片前道", "FAB", 0xFF4DA8FF),
            new Lane("mask", "掩模与光刻", "MASK", 0xFFC792EA),
            new Lane("back", "后道封装", "BACK", 0xFF7EE0A8));

    /** 分支 id → 泳道下标；未知返回 -1。 */
    public static int laneIndex(String laneId) {
        for (int i = 0; i < LANES.size(); i++) {
            if (LANES.get(i).id().equals(laneId)) {
                return i;
            }
        }
        return -1;
    }

    /** 分支 id → 泳道点缀色（未知回落到起点色）。 */
    public static int laneColor(String laneId) {
        int i = laneIndex(laneId);
        return i < 0 ? LANES.get(0).color() : LANES.get(i).color();
    }

    /** 泳道树分布（从 {@link ResearchTree} 现算）：每节点 (lane, lrow) 唯一、每泳道行数 / 节点数 / 最大深度列。 */
    public static final class LaneTree {
        private final List<Lane> lanes;
        private final int[] rows;
        private final int[] counts;
        private final Map<String, Slot> slots;
        private final int maxCol;
        private final int nodeCount;

        private LaneTree(List<Lane> lanes, int[] rows, int[] counts, Map<String, Slot> slots,
                         int maxCol, int nodeCount) {
            this.lanes = List.copyOf(lanes);
            this.rows = rows.clone();
            this.counts = counts.clone();
            this.slots = Map.copyOf(slots);
            this.maxCol = maxCol;
            this.nodeCount = nodeCount;
        }

        /** 7 条泳道（顺序固定）。 */
        public List<Lane> lanes() {
            return lanes;
        }

        /** 泳道数（7）。 */
        public int laneCount() {
            return lanes.size();
        }

        /** 某泳道的行数（该泳道各深度列里最多的节点数）。 */
        public int rows(int laneIndex) {
            return rows[laneIndex];
        }

        /** 行数副本（按泳道顺序）。 */
        public int[] rows() {
            return rows.clone();
        }

        /** 某泳道的节点数。 */
        public int count(int laneIndex) {
            return counts[laneIndex];
        }

        /** 节点 id → 泳道位置；未知返回 null。 */
        public Slot slot(String nodeId) {
            return slots.get(nodeId);
        }

        /** 最大深度列（0..10）。 */
        public int maxCol() {
            return maxCol;
        }

        /** 树里的节点总数（含起点）。 */
        public int nodeCount() {
            return nodeCount;
        }
    }

    /**
     * 把整棵树按 7 条泳道排好：列 = {@code pos.col}（前置深度）；同泳道同列的节点按
     * ({@code pos.row}, JSON 顺序) 纵向排成泳道内行 0..rows-1。
     */
    public static LaneTree buildLaneTree(ResearchTree tree) {
        int nLanes = LANES.size();
        int[] rows = new int[nLanes];
        int[] counts = new int[nLanes];
        Map<String, Slot> slots = new HashMap<>();
        int maxCol = 0;
        for (int li = 0; li < nLanes; li++) {
            String lid = LANES.get(li).id();
            Map<Integer, List<ResearchNode>> byCol = new TreeMap<>();
            for (ResearchNode n : tree.nodes().values()) {
                if (!n.branch().equals(lid)) {
                    continue;
                }
                byCol.computeIfAbsent(n.col(), k -> new ArrayList<>()).add(n);
                counts[li]++;
                maxCol = Math.max(maxCol, n.col());
            }
            for (Map.Entry<Integer, List<ResearchNode>> e : byCol.entrySet()) {
                List<ResearchNode> arr = e.getValue();
                arr.sort(Comparator.comparingInt(ResearchNode::row));
                rows[li] = Math.max(rows[li], arr.size());
                for (int k = 0; k < arr.size(); k++) {
                    ResearchNode n = arr.get(k);
                    slots.put(n.id(), new Slot(li, k, n.col(), n.row()));
                }
            }
        }
        return new LaneTree(LANES, rows, counts, slots, maxCol, tree.nodeCount());
    }

    private static final class BundledLanes {
        static final LaneTree TREE = buildLaneTree(ResearchTree.bundled());
    }

    /** 随包研究树的泳道分布（懒加载一次；数据改了会自动跟着走）。 */
    public static LaneTree bundledLanes() {
        return BundledLanes.TREE;
    }

    /** 节点世界几何（世界像素；正常 136×48 / 列距 150 / 行距 54 / 泳道标题 96，compact 120×42 / 132 / 48 / 88）。 */
    public record TreeGeom(int pad, int header, int laneTitleW, int cardW, int cardH, int colW, int rowH,
                           int laneGap, int lanePadT, int laneExtra, int icon,
                           int maxCol, int worldW, int worldH, int[] laneRows) {
        /** 某泳道高（行数 × 行距 + 泳道内余量）。 */
        public int laneHeight(int laneIndex) {
            return laneRows[laneIndex] * rowH + laneExtra;
        }

        /** 某泳道顶（世界 Y；首条泳道在 header + pad）。 */
        public int laneTop(int laneIndex) {
            int y = header + pad;
            for (int i = 0; i < laneIndex; i++) {
                y += laneHeight(i) + laneGap;
            }
            return y;
        }

        /** 节点世界 X（左上角）。 */
        public int nodeX(int col) {
            return pad + laneTitleW + col * colW;
        }

        /** 节点世界 Y（左上角）。 */
        public int nodeY(int laneIndex, int lrow) {
            return laneTop(laneIndex) + lanePadT + lrow * rowH;
        }
    }

    /** 按布局档位（正常 / compact）和泳道分布算节点世界几何（整树世界 1752×930 / compact 1548×818）。 */
    public static TreeGeom treeGeom(boolean compact, LaneTree laneTree) {
        int pad = 10;
        int header = compact ? 22 : 24;
        int laneTitleW = compact ? 88 : 96;
        int laneGap = compact ? 8 : 10;
        int lanePadT = 6;
        int laneExtra = compact ? 8 : 10;
        int cardW = compact ? 120 : 136;
        int cardH = compact ? 42 : 48;
        int colW = compact ? 132 : 150;
        int rowH = compact ? 48 : 54;
        int icon = compact ? 22 : 26;
        int[] laneRows = laneTree.rows();
        int maxCol = laneTree.maxCol();
        int worldW = pad * 2 + laneTitleW + maxCol * colW + cardW;
        int sumLaneH = 0;
        for (int r : laneRows) {
            sumLaneH += r * rowH + laneExtra;
        }
        int worldH = header + pad * 2 + sumLaneH + (laneRows.length - 1) * laneGap;
        return new TreeGeom(pad, header, laneTitleW, cardW, cardH, colW, rowH, laneGap, lanePadT, laneExtra,
                icon, maxCol, worldW, worldH, laneRows);
    }

    /** 当前窗口的整屏布局（全屏覆盖；基准 1600×900 = 预览 C 节）。 */
    public record Layout(int width, int height, boolean compact,
                         Rect topBar, Rect close, Rect canvas, Rect detail, Rect queue, Rect status, Rect log,
                         TreeGeom tree) {
        /** 6 个互不重叠的主分区（自测两两不相交用；CLOSE 叠在 TOP_BAR 里不列入）。 */
        public Rect[] regions() {
            return new Rect[] {topBar, canvas, detail, queue, status, log};
        }
    }

    /** 全屏布局唯一真值：按窗口逻辑宽高动态算（GUI scale 已由 MC 处理，不再乘）。 */
    public static Layout layout(int w, int h) {
        int W = Math.max(0, w);
        int H = Math.max(0, h);
        boolean compact = W < COMPACT_WIDTH;
        // 小逻辑尺寸回退（如 1920×1080 @ GUI scale 3/4 → 640×360 / 480×270）：缩边距、收窄侧栏，保住画布宽度。
        boolean small = W < 900 || H < 480;
        int gap = small ? 6 : GAP;
        int topH = Math.min(H, clamp((int) Math.round(H * 0.049), small ? 22 : MIN_TOP_H, MAX_TOP_H));
        int logH = clamp((int) Math.round(H * 0.080), small ? 30 : MIN_LOG_H, MAX_LOG_H);
        int sideW = small
                ? clamp((int) Math.floor(W * 0.36), 120, MIN_SIDE_W)
                : clamp((int) Math.floor(W * 0.253), MIN_SIDE_W, MAX_SIDE_W);
        int sideX = Math.max(gap, W - gap - sideW);
        sideW = Math.max(0, Math.min(sideW, W - gap - sideX));
        int canvasX = gap;
        int canvasW = Math.max(0, sideX - gap - canvasX);
        int contentTop = Math.min(H, topH + gap);
        int logY = Math.max(contentTop, H - gap - logH);
        int logH2 = Math.max(0, Math.min(logH, H - logY));
        int canvasBottom = Math.max(contentTop, logY - gap);
        int canvasH = Math.max(0, canvasBottom - contentTop);
        int sideBottom = Math.max(contentTop, H - gap);
        int sideH = Math.max(0, sideBottom - contentTop);
        Rect topBar = new Rect(0, 0, W, topH);
        int closeSize = Math.min(CLOSE_SIZE, topH);
        Rect close = new Rect(Math.max(0, W - gap - closeSize), Math.max(0, (topH - closeSize) / 2),
                closeSize, closeSize);
        Rect canvas = new Rect(canvasX, contentTop, canvasW, canvasH);
        Rect log = new Rect(canvasX, logY, canvasW, logH2);
        int avail = Math.max(0, sideH - 2 * gap);
        int detailH = 0;
        int queueH = 0;
        int statusH = 0;
        int queueY = contentTop;
        int statusY = contentTop;
        if (avail > 0) {
            if (small) {
                // 小逻辑尺寸回退（640×360 / 480×270）：先保队列 122（8 行 1.0× 可读）与状态 74（4 条 + 故障码），
                // 其余给详情；空间不足时保详情 100，剩余按 38% / 62% 分给状态 / 队列。
                int qWant = 122;
                int sWant = 74;
                if (avail >= 100 + qWant + sWant) {
                    queueH = qWant;
                    statusH = sWant;
                    detailH = avail - qWant - sWant;
                } else {
                    detailH = Math.min(avail, 100);
                    int rest = Math.max(0, avail - detailH);
                    statusH = Math.min(rest, (int) Math.round(rest * 0.38));
                    queueH = rest - statusH;
                }
            } else {
                detailH = (int) Math.round(avail * (double) SIDE_WEIGHT_DETAIL / SIDE_WEIGHT_SUM);
                queueH = (int) Math.round(avail * (double) SIDE_WEIGHT_QUEUE / SIDE_WEIGHT_SUM);
                statusH = avail - detailH - queueH;
            }
            queueY = contentTop + detailH + gap;
            statusY = queueY + queueH + gap;
        }
        Rect detail = new Rect(sideX, contentTop, sideW, detailH);
        Rect queue = new Rect(sideX, queueY, sideW, queueH);
        Rect status = new Rect(sideX, statusY, sideW, statusH);
        return new Layout(W, H, compact, topBar, close, canvas, detail, queue, status, log,
                treeGeom(compact, bundledLanes()));
    }

    /** 「全览」缩放：min(1, max(0.35, min(cw / (worldW + 40), ch / (worldH + 40))))（1600×900 → 0.647321429）。 */
    public static double fitZoom(Layout layout) {
        TreeGeom g = layout.tree();
        Rect c = layout.canvas();
        double k = Math.min((double) c.w() / (g.worldW() + FIT_PAD),
                (double) c.h() / (g.worldH() + FIT_PAD));
        return Math.max(MIN_ZOOM, Math.min(FIT_MAX_ZOOM, k));
    }

    private static int clamp(int v, int lo, int hi) {
        return Math.max(lo, Math.min(hi, v));
    }

    /** 把 RGB 颜色按 alpha（0..1）包成 ARGB。 */
    public static int argb(int rgb, double alpha) {
        int a = (int) Math.round(255.0 * Math.max(0.0, Math.min(1.0, alpha)));
        return (a << 24) | (rgb & 0x00FFFFFF);
    }

    /** 调整 ARGB 的透明度倍率（0..1 乘原 alpha）。 */
    public static int withAlpha(int color, double factor) {
        int a = (color >>> 24) & 0xFF;
        a = (int) Math.round(a * Math.max(0.0, Math.min(1.0, factor)));
        return (a << 24) | (color & 0x00FFFFFF);
    }

    // ── ContainerData（DATA_COUNT = 64 个 int；索引是协议的一部分，不重排）──────
    // 🔴 原版 ContainerData 的增量同步包（ClientboundContainerSetDataPacket）是 writeShort
    //    （16 位/项）⇒ 65 位完成掩码拆成 5 段 16 位（下标 0 / 35 / 36 / 62 / 63），队列槽位值
    //    0..64 本来就在 16 位内；客户端读取时按 0xFFFF 掩码再拼回两段 long。
    /** 容器数据个数（64；协议下标不重排，2026-12-31 task-159 删除模式位后槽位 37 留空）。 */
    public static final int DATA_COUNT = 64;
    /** 已完成研究节点位掩码低 16 位（节点 0..15；bit k = 下标 k）。 */
    public static final int D_DONE_MASK = 0;
    /** 空白卡张数（0..64）。 */
    public static final int D_CARDS = 1;
    /** 废卡张数（0..64）。 */
    public static final int D_SPENT = 2;
    /** FE 缓冲（整数 FE）。 */
    public static final int D_FE = 3;
    /** 温度 ×10（°C）。 */
    public static final int D_TEMP = 4;
    /** CPU 负载 %（0..100）。 */
    public static final int D_LOAD = 5;
    /** 队首停机原因码（见 FAULT_*）。 */
    public static final int D_FAULT = 6;
    /** 队首相位（见 PHASE_*）。 */
    public static final int D_PHASE = 7;
    /** 队首节点下标（-1 = 空队列）。 */
    public static final int D_ACTIVE = 8;
    /** 队首进度 ×1000（0..1000）。 */
    public static final int D_PROGRESS = 9;
    /** 队列长度（0..N 槽）。 */
    public static final int D_QUEUE_SIZE = 10;
    /** 队列第 2 位（下标 +1；0 = 空）。 */
    public static final int D_QUEUE_1 = 11;
    /** 队列第 3 位（下标 +1；0 = 空）。 */
    public static final int D_QUEUE_2 = 12;
    /** 队列第 4 位（下标 +1；0 = 空）。 */
    public static final int D_QUEUE_3 = 13;
    /** 最近一次入队被拒码（0 / FAULT_PREREQ / FAULT_QUEUE_FULL）。 */
    public static final int D_REJECT = 14;
    /** CPU 柜总列数（4..12）。 */
    public static final int D_CPU_COLS = 15;
    /** 存储柜总列数（2..10）。 */
    public static final int D_STORAGE_COLS = 16;
    /** 电源柜总列数（2..10）。 */
    public static final int D_PSU_COLS = 17;
    /** 冷却风扇总组数（4..12）。 */
    public static final int D_FAN_COLS = 18;
    /** 队列第 5 位（下标 +1；0 = 空）。 */
    public static final int D_QUEUE_4 = 19;
    /** 队列第 6 位（下标 +1；0 = 空）。 */
    public static final int D_QUEUE_5 = 20;
    /** 队列第 7 位（下标 +1；0 = 空）。 */
    public static final int D_QUEUE_6 = 21;
    /** 队列第 8 位（下标 +1；0 = 空）。 */
    public static final int D_QUEUE_7 = 22;
    /** 队列第 9 位（下标 +1；0 = 空）。 */
    public static final int D_QUEUE_8 = 23;
    /** 队列第 10 位（下标 +1；0 = 空）。 */
    public static final int D_QUEUE_9 = 24;
    /** 队列第 11 位（下标 +1；0 = 空）。 */
    public static final int D_QUEUE_10 = 25;
    /** 队列第 12 位（下标 +1；0 = 空）。 */
    public static final int D_QUEUE_11 = 26;
    /** 队列第 13 位（下标 +1；0 = 空）。 */
    public static final int D_QUEUE_12 = 27;
    /** 队列第 14 位（下标 +1；0 = 空）。 */
    public static final int D_QUEUE_13 = 28;
    /** 队列第 15 位（下标 +1；0 = 空）。 */
    public static final int D_QUEUE_14 = 29;
    /** 队列第 16 位（下标 +1；0 = 空）。 */
    public static final int D_QUEUE_15 = 30;
    /** 队列第 17 位（下标 +1；0 = 空）。 */
    public static final int D_QUEUE_16 = 31;
    /** 队列第 18 位（下标 +1；0 = 空）。 */
    public static final int D_QUEUE_17 = 32;
    /** 队列第 19 位（下标 +1；0 = 空）。 */
    public static final int D_QUEUE_18 = 33;
    /** 队列第 20 位（下标 +1；0 = 空）。 */
    public static final int D_QUEUE_19 = 34;
    /** 已完成研究节点位掩码中 16 位（节点 16..31）。 */
    public static final int D_DONE_MASK_HI = 35;
    /** 已完成研究节点位掩码高段（节点 32..47，16 位）。 */
    public static final int D_DONE_MASK_TOP = 36;

    // ── 2026-12-28 计算设备新架构 v6 追加（协议只向后追加，旧 0..36 不重排）────
    // 🔸 2026-12-31 task-159：旧固定模式删除，原 D_NET_MODE（37）模式位一并移除；
    //    槽位 37 留空不占用，其余下标（38..63）保持不变。
    /** 计入的有效计算柜数（排除失效柜 / 夹档位上限）。 */
    public static final int D_CPU_COUNT = 38;
    /** 计入存储柜数。 */
    public static final int D_STORAGE_COUNT = 39;
    /** 计入电源柜数。 */
    public static final int D_PSU_COUNT = 40;
    /** 计入散热柜数。 */
    public static final int D_FAN_COUNT = 41;
    /** 计入磁带柜数。 */
    public static final int D_TAPE_COUNT = 42;
    /** 计入读卡柜数。 */
    public static final int D_READER_COUNT = 43;
    /** 总供电 W（已接电电源柜 × 600）。 */
    public static final int D_SUPPLY_W = 44;
    /** 总功耗 W（终端 + 各柜机）。 */
    public static final int D_DRAW_W = 45;
    /** 供电倍率 ×100（0..100；0 = 未接电停机）。 */
    public static final int D_POWER_RATIO_PCT = 46;
    /** 已接电电源柜数。 */
    public static final int D_ENERGIZED_PSU = 47;
    /** 紧贴邻接簇节点数（终端 + 6 邻接柜机 / 接线器）。 */
    public static final int D_CLUSTER_SIZE = 48;
    /** 线缆组件内柜机总数（含紧贴 + 数据线相连）。 */
    public static final int D_COMP_CABINETS = 49;
    /** 线缆组件内接线器数。 */
    public static final int D_COMP_CONNECTORS = 50;
    /** 线缆组件内 Links 条数。 */
    public static final int D_COMP_LINKS = 51;
    /** 线缆组件内终端数（≥2 = 冲突）。 */
    public static final int D_COMP_TERMINALS = 52;
    /** 缺项位掩码（1 计算 / 2 存储 / 4 电源 / 8 散热）。 */
    public static final int D_MISSING_MASK = 53;
    /** 网络状态码（0 正常 / 1 冲突 / 2 未加载 / 3 未接电 / 4 缺项 / 5 全部计算柜失效）。 */
    public static final int D_NET_STATUS = 54;
    /** 低寿命预警（黄）计算柜数。 */
    public static final int D_WARN_UNITS = 55;
    /** 失效（红 / 需要更换）计算柜数。 */
    public static final int D_RED_UNITS = 56;
    /** 外部 FE 输入功率 FE/s（电源柜，显示用）。 */
    public static final int D_EXT_INPUT_FE = 57;
    /** 实际速度倍率 ×100（含 CPU / 磁带 / 供电 / 预警）。 */
    public static final int D_SPEED_X100 = 58;
    /** 维护单元总数（组件内计算柜数）。 */
    public static final int D_UNIT_COUNT = 59;
    /** 网络组件是否停在未加载冻结（0/1）。 */
    public static final int D_NET_INCOMPLETE = 60;
    /** 终端档位（0 = 小型机 T1，1 = 晶体管 T2）。 */
    public static final int D_HOST_TIER = 61;
    /** 2026-12-28 终局 49 节点 + 板框压滤机：已完成研究节点位掩码第 4 段（节点 48..63，16 位；用 bit 0 = 节点 48 · bit 1 = 节点 49）。 */
    public static final int D_DONE_MASK_TOP2 = 62;
    /** 2026-12-31 食物/药剂（65 个研究节点）：已完成研究节点位掩码第 5 段（节点 64..79，16 位；bit 0 = 节点 64 = formulation_nutrition）。 */
    public static final int D_DONE_MASK_TOP3 = 63;

    /** 队列里「队首之后」的槽位数（D_QUEUE_1..D_QUEUE_19；对应队列位置 2..20）。 */
    public static final int QUEUE_SLOTS = 19;

    /**
     * 队列槽（0..18，对应队列第 2..20 位 = D_QUEUE_1..D_QUEUE_19）→ ContainerData 下标。
     * <p>下标不连续：D_QUEUE_1..3 在 11..13，D_QUEUE_4..19 在 19..34（15..18 是主机列数）。
     */
    public static int queueDataIndex(int slot) {
        if (slot < 0 || slot >= QUEUE_SLOTS) {
            throw new IllegalArgumentException("队列槽下标越界：" + slot);
        }
        return slot < 3 ? D_QUEUE_1 + slot : D_QUEUE_4 + (slot - 3);
    }

    /**
     * 两段 long 的完整完成掩码：{@code low} = 节点 0..63，{@code high} = 节点 64..127
     * （high 的 bit 0 = 节点 64）。65 节点后不再使用单 long，避免 {@code 1L << 64} 按 64 取模回绕。
     */
    public record DoneMask(long low, long high) {
        /** 空掩码。 */
        public static final DoneMask EMPTY = new DoneMask(0L, 0L);
    }

    /** 从五段同步值拼回完整完成掩码（每段按 16 位掩码；见 {@link #D_DONE_MASK} 注释）。 */
    public static DoneMask joinDoneMask(int lo, int hi, int top, int top2, int top3) {
        long low = (lo & 0xFFFFL) | ((hi & 0xFFFFL) << 16) | ((top & 0xFFFFL) << 32)
                | ((top2 & 0xFFFFL) << 48);
        long high = top3 & 0xFFFFL;
        return new DoneMask(low, high);
    }

    /** 完成掩码低 16 位（同步用）。 */
    public static int doneMaskLow(DoneMask mask) {
        return (int) (mask.low() & 0xFFFFL);
    }

    /** 完成掩码中 16 位（节点 16..31；同步用）。 */
    public static int doneMaskMid(DoneMask mask) {
        return (int) ((mask.low() >>> 16) & 0xFFFFL);
    }

    /** 完成掩码高段 16 位（节点 32..47；同步用）。 */
    public static int doneMaskTop(DoneMask mask) {
        return (int) ((mask.low() >>> 32) & 0xFFFFL);
    }

    /** 完成掩码第 4 段 16 位（节点 48..63；同步用）。 */
    public static int doneMaskTop2(DoneMask mask) {
        return (int) ((mask.low() >>> 48) & 0xFFFFL);
    }

    /** 完成掩码第 5 段 16 位（节点 64..79；同步用，high 的 bit 0 = 节点 64）。 */
    public static int doneMaskTop3(DoneMask mask) {
        return (int) (mask.high() & 0xFFFFL);
    }

    // ── 故障码 / 相位 ───────────────────────────────────────────────────────
    /** 无故障。 */
    public static final int FAULT_NONE = 0;
    /** 缺卡。 */
    public static final int FAULT_NO_CARD = 1;
    /** 缺电。 */
    public static final int FAULT_NO_POWER = 2;
    /** 过热。 */
    public static final int FAULT_OVERHEAT = 3;
    /** 前置未完成（入队被拒）。 */
    public static final int FAULT_PREREQ = 4;
    /** 队列满（入队被拒）。 */
    public static final int FAULT_QUEUE_FULL = 5;
    /** 线缆冲突：连通组件连到 ≥2 台终端（柜机不计）。 */
    public static final int FAULT_NET_CONFLICT = 6;
    /** 网络未完全加载（组件节点区块未加载 → 冻结上次快照）。 */
    public static final int FAULT_NET_UNLOADED = 7;
    /** 电源柜未接电（总供电 0 W → 停机冻结）。 */
    public static final int FAULT_NO_PSU = 8;
    /** 缺少最低柜机（计算 / 存储 / 电源 / 散热至少各 1）。 */
    public static final int FAULT_MISSING_CABINET = 9;
    /** 计算柜全部失效（寿命耗尽 → 无可用 CPU）。 */
    public static final int FAULT_CPU_FAILED = 10;

    /** 队列空 / 等待。 */
    public static final int PHASE_IDLE = 0;
    /** 运行中。 */
    public static final int PHASE_RUNNING = 1;
    /** 已暂停（停机）。 */
    public static final int PHASE_PAUSED = 2;

    /** 把引擎故障码文本（缺卡 / 缺电 / 过热）转成协议码；其它 → {@link #FAULT_NONE}。 */
    public static int faultCodeOf(String fault) {
        if (fault == null) {
            return FAULT_NONE;
        }
        return switch (fault) {
            case "缺卡" -> FAULT_NO_CARD;
            case "缺电" -> FAULT_NO_POWER;
            case "过热" -> FAULT_OVERHEAT;
            default -> FAULT_NONE;
        };
    }

    /** 网络状态码 → 协议故障码（0 正常；1 冲突；2 未加载；3 未接电；4 缺项；5 全部计算柜失效）。 */
    public static int networkFaultCode(int netStatus, int missingMask) {
        return switch (netStatus) {
            case 1 -> FAULT_NET_CONFLICT;
            case 2 -> FAULT_NET_UNLOADED;
            case 3 -> FAULT_NO_PSU;
            case 4 -> FAULT_MISSING_CABINET;
            case 5 -> FAULT_CPU_FAILED;
            default -> FAULT_NONE;
        };
    }

    /** 缺失位掩码 → 缺项数量（0..4）。 */
    public static int missingCountOf(int mask) {
        int n = 0;
        for (int bit = 1; bit <= 8; bit <<= 1) {
            if ((mask & bit) != 0) {
                n++;
            }
        }
        return n;
    }

    // ── 按钮号（clickMenuButton）────────────────────────────────────────────
    /**
     * 移出队列按钮基址（入队 = 节点下标 0..64，移出 = 128 + 下标 128..192）。
     * 65 个研究节点时旧的 64 基址会让入队 64 号节点与移出首节点撞号，故整体后移到 128；
     * 仍避开 200（打开计算柜维护）。
     */
    public static final int BTN_DEQUEUE_BASE = 128;
    /** 打开计算柜维护 / 更换界面（研究终端菜单拦截此按钮号）。 */
    public static final int BTN_OPEN_MAINTENANCE = 200;

    /** 入队按钮号 = 节点下标（0..64）；越界抛异常。 */
    public static int enqueueButton(int idx) {
        if (idx < 0 || idx >= NODE_COUNT) {
            throw new IllegalArgumentException("研究节点下标越界：" + idx);
        }
        return idx;
    }

    /** 移出队列按钮号 = 128 + 节点下标。 */
    public static int dequeueButton(int idx) {
        if (idx < 0 || idx >= NODE_COUNT) {
            throw new IllegalArgumentException("研究节点下标越界：" + idx);
        }
        return BTN_DEQUEUE_BASE + idx;
    }

    /** 按钮号是不是入队。 */
    public static boolean isEnqueueButton(int buttonId) {
        return buttonId >= 0 && buttonId < NODE_COUNT;
    }

    /** 按钮号是不是移出队列。 */
    public static boolean isDequeueButton(int buttonId) {
        return buttonId >= BTN_DEQUEUE_BASE && buttonId < BTN_DEQUEUE_BASE + NODE_COUNT;
    }

    // ── 编码往返 ────────────────────────────────────────────────────────────
    // 🔴 65 个研究节点 ⇒ 掩码必须是两段 long（单个 long 的 1L<<64 会回绕到 bit 0，与节点 0 撞位）。
    /** doneMask：把节点下标标记为已完成。 */
    public static DoneMask markDone(DoneMask mask, int idx) {
        if (idx < 0 || idx >= NODE_COUNT) {
            throw new IllegalArgumentException("研究节点下标越界：" + idx);
        }
        if (idx < Long.SIZE) {
            return new DoneMask(mask.low() | (1L << idx), mask.high());
        }
        return new DoneMask(mask.low(), mask.high() | (1L << (idx - Long.SIZE)));
    }

    /** doneMask：节点是否已完成。 */
    public static boolean isDone(DoneMask mask, int idx) {
        if (idx < 0 || idx >= NODE_COUNT) {
            return false;
        }
        return idx < Long.SIZE
                ? (mask.low() & (1L << idx)) != 0L
                : (mask.high() & (1L << (idx - Long.SIZE))) != 0L;
    }

    /** doneMask：已完成位计数（只计 NODE_COUNT 内的有效节点位）。 */
    public static int doneCount(DoneMask mask) {
        int extra = Math.max(0, NODE_COUNT - Long.SIZE);
        long highBits = extra >= Long.SIZE ? -1L : (1L << extra) - 1L;
        return Long.bitCount(mask.low()) + Long.bitCount(mask.high() & highBits);
    }

    /** 队列槽位编码：节点下标 → 值（下标 +1；0 留给空槽）。 */
    public static int encodeSlot(int idx) {
        return idx < 0 ? 0 : idx + 1;
    }

    /** 队列槽位解码：值 → 下标；0（空）→ -1。 */
    public static int decodeSlot(int value) {
        return value <= 0 ? -1 : value - 1;
    }

    /** 进度编码：0..1 → 0..1000。 */
    public static int encodeProgress(double progress) {
        double p = Double.isNaN(progress) ? 0.0 : Math.max(0.0, Math.min(1.0, progress));
        return (int) Math.round(p * 1000.0);
    }

    /** 进度解码：0..1000 → 0..1。 */
    public static double decodeProgress(int value) {
        return Math.max(0, Math.min(1000, value)) / 1000.0;
    }

    /** 温度编码：°C → ×10（客户端显示用）。 */
    public static int encodeTemp(double temp) {
        return (int) Math.round(temp * 10.0);
    }

    /** 温度解码：×10 → °C。 */
    public static double decodeTemp(int value) {
        return value / 10.0;
    }

    // ── 蓝图配色（ARGB；主题 A 海军蓝，与预览 C 节一致）────────────────────────
    /** 主背景 #0E2238。 */
    public static final int COL_BG = 0xFF0E2238;
    /** 次底（顶栏 / 按钮） #12304D。 */
    public static final int COL_SUB_BG = 0xFF12304D;
    /** 画布背景 #0B1C2E。 */
    public static final int COL_CANVAS_BG = 0xFF0B1C2E;
    /** 泳道标题条底 #10283F。 */
    public static final int COL_PANEL = 0xFF10283F;
    /** 分隔线 / 边框 #2A5578。 */
    public static final int COL_LINE = 0xFF2A5578;
    /** 暗线 #1E4463。 */
    public static final int COL_LINE_DIM = 0xFF1E4463;
    /** 主文字 #D6E9FA。 */
    public static final int COL_TEXT = 0xFFD6E9FA;
    /** 高亮文字 #F2F9FF。 */
    public static final int COL_TEXT_HI = 0xFFF2F9FF;
    /** 暗文字 #7FA3C4。 */
    public static final int COL_DIM = 0xFF7FA3C4;
    /** 青蓝强调 #6FD3FF。 */
    public static final int COL_CYAN = 0xFF6FD3FF;
    /** 琥珀强调（选中 / 进行中） #FFD166。 */
    public static final int COL_AMBER = 0xFFFFD166;
    /** 故障红 #FF6B6B。 */
    public static final int COL_BAD = 0xFFFF6B6B;
    /** 已完成 #5FE0C8。 */
    public static final int COL_DONE = 0xFF5FE0C8;
    /** 研究中 #FFD166。 */
    public static final int COL_DOING = 0xFFFFD166;
    /** 排队中 #FFE9A8。 */
    public static final int COL_QUEUED = 0xFFFFE9A8;
    /** 可研究 #EAF6FF。 */
    public static final int COL_READY = 0xFFEAF6FF;
    /** 锁定 #5B7E9C。 */
    public static final int COL_LOCKED = 0xFF5B7E9C;

    /** 全屏半透明遮罩（0xB80B1C2E）。 */
    public static final int COL_OVERLAY = 0xB80B1C2E;
    /** 侧栏 / 面板软底 rgba(14,40,64,.62)。 */
    public static final int COL_SOFT = 0x9E0E2840;
    /** 日志条软底 rgba(9,24,40,.74)。 */
    public static final int COL_SOFT2 = 0xBD091828;
    /** 按钮底 #143352。 */
    public static final int COL_BTN = 0xFF143352;
    /** chip 底 rgba(10,28,46,.82)。 */
    public static final int COL_CHIP = 0xD10A1C2E;
    /** 淡网格线 rgba(111,211,255,.075)。 */
    public static final int COL_GRID = 0x136FD3FF;
    /** 粗网格线 rgba(111,211,255,.13)。 */
    public static final int COL_GRID_STRONG = 0x216FD3FF;
    /** 列导轨虚线 rgba(111,211,255,.09)。 */
    public static final int COL_COL_GUIDE = 0x176FD3FF;
    /** 连线默认 rgba(111,211,255,.34)。 */
    public static final int COL_EDGE = 0x576FD3FF;
    /** 连线已完成 rgba(95,224,200,.58)。 */
    public static final int COL_EDGE_DONE = 0x945FE0C8;
    /** 连线变暗 rgba(111,211,255,.07)。 */
    public static final int COL_EDGE_DIM = 0x126FD3FF;
    /** 节点卡底 rgba(18,54,84,.95)。 */
    public static final int COL_CARD_BG = 0xF2123654;
    /** 已完成节点卡底 rgba(14,44,66,.94)。 */
    public static final int COL_CARD_DONE_BG = 0xF00E2C42;
    /** 锁定节点卡底 rgba(10,26,44,.88)。 */
    public static final int COL_CARD_LOCKED_BG = 0xE00A1A2C;
    /** 图标盒底 rgba(7,20,34,.84)。 */
    public static final int COL_ICON_BG = 0xD6071422;
    /** 锁定节点标题 #9FB9D2。 */
    public static final int COL_CARD_LOCKED_TEXT = 0xFF9FB9D2;
    /** 节点副题 #8FB2D2。 */
    public static final int COL_SUB_TEXT = 0xFF8FB2D2;
    /** 详情说明 #A9C8E2。 */
    public static final int COL_DESC = 0xFFA9C8E2;
    /** 日志淡行 #8FB6D6。 */
    public static final int COL_LOG = 0xFF8FB6D6;
    /** 空槽 / 禁用文字 #4F7394。 */
    public static final int COL_EMPTY = 0xFF4F7394;
    /** CPU 负载条 #C792EA。 */
    public static final int COL_LOAD = 0xFFC792EA;
    /** 行分隔 / 进度槽底 rgba(111,211,255,.16)。 */
    public static final int COL_TRACK = 0x296FD3FF;
    /** 行悬停底 rgba(111,211,255,.08)。 */
    public static final int COL_ROW_HOVER = 0x146FD3FF;
    /** 选中行底 rgba(255,209,102,.08)。 */
    public static final int COL_ROW_SEL = 0x14FFD166;

    // ── 平滑面板 / 渐变 / 柔光（2026-12-27 视觉返工；配合 textures/gui 的圆角+柔光遮罩贴图）──
    /** 全屏底渐变上端 #10263E。 */
    public static final int COL_BG_TOP = 0xFF10263E;
    /** 全屏底渐变下端 #0A1929。 */
    public static final int COL_BG_BOT = 0xFF0A1929;
    /** 顶栏渐变上端 #173C60。 */
    public static final int COL_TOP_TOP = 0xFF173C60;
    /** 顶栏渐变下端 #0E2945。 */
    public static final int COL_TOP_BOT = 0xFF0E2945;
    /** 画布面板渐变上端 #0D2238。 */
    public static final int COL_CANVAS_TOP = 0xFF0D2238;
    /** 画布面板渐变下端 #071626。 */
    public static final int COL_CANVAS_BOT = 0xFF071626;
    /** 侧栏 / 面板玻璃渐变上端 rgba(20,52,82,.94)。 */
    public static final int COL_PANEL_TOP = 0xF0143452;
    /** 侧栏 / 面板玻璃渐变下端 rgba(11,34,55,.94)。 */
    public static final int COL_PANEL_BOT = 0xF00B2237;
    /** 日志条玻璃渐变上端 rgba(10,30,49,.86)。 */
    public static final int COL_LOG_TOP = 0xDC0A1E31;
    /** 日志条玻璃渐变下端 rgba(7,20,34,.86)。 */
    public static final int COL_LOG_BOT = 0xDC071422;
    /** 面板顶部内侧高光（1px 白 6%）。 */
    public static final int COL_SHEEN = 0x10FFFFFF;
    /** 节点卡渐变上端 rgba(23,63,98,.96)。 */
    public static final int COL_CARD_TOP = 0xF5173F62;
    /** 节点卡渐变下端 rgba(14,39,64,.96)。 */
    public static final int COL_CARD_BOT = 0xF50E2740;
    /** 已完成卡渐变上端 rgba(16,60,74,.96)。 */
    public static final int COL_CARD_DONE_TOP = 0xF5103C4A;
    /** 已完成卡渐变下端 rgba(9,36,52,.96)。 */
    public static final int COL_CARD_DONE_BOT = 0xF5092434;
    /** 锁定卡渐变上端 rgba(11,30,49,.92)。 */
    public static final int COL_CARD_LOCKED_TOP = 0xEB0B1E31;
    /** 锁定卡渐变下端 rgba(7,20,33,.92)。 */
    public static final int COL_CARD_LOCKED_BOT = 0xEB071421;
    /** 图标盒渐变上端 rgba(6,18,32,.92)。 */
    public static final int COL_ICON_TOP = 0xEB061220;
    /** 图标盒渐变下端 rgba(4,13,24,.92)。 */
    public static final int COL_ICON_BOT = 0xEB040D18;
    /** 泳道标题条渐变上端 #143454。 */
    public static final int COL_LANE_TITLE_TOP = 0xF0143454;
    /** 泳道标题条渐变下端 #0B2439。 */
    public static final int COL_LANE_TITLE_BOT = 0xF00B2439;
    /** 按钮渐变上端 #1C4469。 */
    public static final int COL_BTN_TOP = 0xFF1C4469;
    /** 按钮渐变下端 #113050。 */
    public static final int COL_BTN_BOT = 0xFF113050;
    /** 按钮悬停渐变上端 #275480。 */
    public static final int COL_BTN_HOVER_TOP = 0xFF275480;
    /** 按钮悬停渐变下端 #173C60。 */
    public static final int COL_BTN_HOVER_BOT = 0xFF173C60;
    /** chip 渐变上端 rgba(15,42,68,.86)。 */
    public static final int COL_CHIP_TOP = 0xDB0F2A44;
    /** chip 渐变下端 rgba(9,29,48,.86)。 */
    public static final int COL_CHIP_BOT = 0xDB091D30;
    /** 进度槽（暗）上端 rgba(5,16,29,.80)。 */
    public static final int COL_TRACK_TOP = 0xCC05101D;
    /** 进度槽（暗）下端 rgba(9,28,46,.80)。 */
    public static final int COL_TRACK_BOT = 0xCC091C2E;
    /** 柔光 / 软阴影基色（乘到 glow_* 贴图；黑 40%）。 */
    public static final int COL_SHADOW = 0x66000000;
    /** 卡片软阴影基色（黑 34%）。 */
    public static final int COL_SHADOW_SOFT = 0x57000000;
    /** 选中 / 进行中琥珀柔光（55%）。 */
    public static final int COL_GLOW_AMBER = 0x8CFFD166;
    /** 悬停 / 青色柔光（38%）。 */
    public static final int COL_GLOW_CYAN = 0x616FD3FF;
    /** 琥珀进度高光上端 #FFE08A。 */
    public static final int COL_AMBER_HI = 0xFFFFE08A;
    /** 琥珀进度下端 #F4B63F。 */
    public static final int COL_AMBER_LO = 0xFFF4B63F;
    /** 故障红进度高光上端 #FF9C9C。 */
    public static final int COL_BAD_HI = 0xFFFF9C9C;
    /** 故障红进度下端 #E05252。 */
    public static final int COL_BAD_LO = 0xFFE05252;
    /** 青色进度高光上端 #9AE4FF。 */
    public static final int COL_CYAN_HI = 0xFF9AE4FF;
    /** 青色进度下端 #4FB8EE。 */
    public static final int COL_CYAN_LO = 0xFF4FB8EE;
    /** 已完成进度高光上端 #8CF2DE。 */
    public static final int COL_DONE_HI = 0xFF8CF2DE;
    /** 已完成进度下端 #3DC4AC。 */
    public static final int COL_DONE_LO = 0xFF3DC4AC;
    /** CPU 负载进度高光上端 #DEC0FF。 */
    public static final int COL_LOAD_HI = 0xFFDEC0FF;
    /** CPU 负载进度下端 #A878E0。 */
    public static final int COL_LOAD_LO = 0xFFA878E0;

    /**
     * <b>界面主题配色表</b>（纯数据）—— 晶体管 / 小型机 = 蓝图海军蓝（{@link #BLUEPRINT}）；
     * 木质研究桌 = 深胡桃木 + 黄铜 + 羊皮纸字（{@link #WOOD}）。
     * <p>Screen 按 {@code menu.hostKind()} 选主题；既有静态 {@code COL_*} 保留不变（旧调用 / 自测）。
     */
    public static final class Theme {
        public final int bgTop, bgBot, overlay;
        public final int topTop, topBot;
        public final int line, lineDim;
        public final int text, textHi, dim;
        public final int cyan, amber, bad, done, doing, queued, ready, locked;
        public final int canvasTop, canvasBot, panelTop, panelBot, logTop, logBot;
        public final int cardTop, cardBot, cardDoneTop, cardDoneBot, cardLockedTop, cardLockedBot;
        public final int iconTop, iconBot, laneTitleTop, laneTitleBot;
        public final int btnTop, btnBot, btnHoverTop, btnHoverBot;
        public final int chipTop, chipBot, trackTop, trackBot;
        public final int sheen, grid, gridStrong, colGuide;
        public final int edge, edgeDone, edgeDim;
        public final int subText, desc, log, empty, load;
        public final int cardLockedText, track;
        public final int shadow, shadowSoft, glowAmber, glowCyan;
        public final int amberHi, amberLo, badHi, badLo, cyanHi, cyanLo, doneHi, doneLo, loadHi, loadLo;
        public final int rowHover, rowSel;

        private Theme(int[] c) {
            bgTop = c[0]; bgBot = c[1]; overlay = c[2];
            topTop = c[3]; topBot = c[4];
            line = c[5]; lineDim = c[6];
            text = c[7]; textHi = c[8]; dim = c[9];
            cyan = c[10]; amber = c[11]; bad = c[12]; done = c[13];
            doing = c[14]; queued = c[15]; ready = c[16]; locked = c[17];
            canvasTop = c[18]; canvasBot = c[19]; panelTop = c[20]; panelBot = c[21];
            logTop = c[22]; logBot = c[23];
            cardTop = c[24]; cardBot = c[25]; cardDoneTop = c[26]; cardDoneBot = c[27];
            cardLockedTop = c[28]; cardLockedBot = c[29];
            iconTop = c[30]; iconBot = c[31]; laneTitleTop = c[32]; laneTitleBot = c[33];
            btnTop = c[34]; btnBot = c[35]; btnHoverTop = c[36]; btnHoverBot = c[37];
            chipTop = c[38]; chipBot = c[39]; trackTop = c[40]; trackBot = c[41];
            sheen = c[42]; grid = c[43]; gridStrong = c[44]; colGuide = c[45];
            edge = c[46]; edgeDone = c[47]; edgeDim = c[48];
            subText = c[49]; desc = c[50]; log = c[51]; empty = c[52]; load = c[53];
            cardLockedText = c[54]; track = c[55];
            shadow = c[56]; shadowSoft = c[57]; glowAmber = c[58]; glowCyan = c[59];
            amberHi = c[60]; amberLo = c[61]; badHi = c[62]; badLo = c[63];
            cyanHi = c[64]; cyanLo = c[65]; doneHi = c[66]; doneLo = c[67];
            loadHi = c[68]; loadLo = c[69]; rowHover = c[70]; rowSel = c[71];
        }

        /** 状态名（done / doing / queued / ready / locked）→ 主题状态色。 */
        public int stateColor(String state) {
            if (state == null) {
                return locked;
            }
            return switch (state) {
                case "done" -> done;
                case "doing" -> doing;
                case "queued" -> queued;
                case "ready" -> ready;
                default -> locked;
            };
        }
    }

    /** 蓝图海军蓝主题（晶体管 / 小型机；与既有 COL_* 逐字一致）。 */
    public static final Theme BLUEPRINT = new Theme(new int[] {
            COL_BG_TOP, COL_BG_BOT, COL_OVERLAY,
            COL_TOP_TOP, COL_TOP_BOT,
            COL_LINE, COL_LINE_DIM,
            COL_TEXT, COL_TEXT_HI, COL_DIM,
            COL_CYAN, COL_AMBER, COL_BAD, COL_DONE,
            COL_DOING, COL_QUEUED, COL_READY, COL_LOCKED,
            COL_CANVAS_TOP, COL_CANVAS_BOT, COL_PANEL_TOP, COL_PANEL_BOT,
            COL_LOG_TOP, COL_LOG_BOT,
            COL_CARD_TOP, COL_CARD_BOT, COL_CARD_DONE_TOP, COL_CARD_DONE_BOT,
            COL_CARD_LOCKED_TOP, COL_CARD_LOCKED_BOT,
            COL_ICON_TOP, COL_ICON_BOT, COL_LANE_TITLE_TOP, COL_LANE_TITLE_BOT,
            COL_BTN_TOP, COL_BTN_BOT, COL_BTN_HOVER_TOP, COL_BTN_HOVER_BOT,
            COL_CHIP_TOP, COL_CHIP_BOT, COL_TRACK_TOP, COL_TRACK_BOT,
            COL_SHEEN, COL_GRID, COL_GRID_STRONG, COL_COL_GUIDE,
            COL_EDGE, COL_EDGE_DONE, COL_EDGE_DIM,
            COL_SUB_TEXT, COL_DESC, COL_LOG, COL_EMPTY, COL_LOAD,
            COL_CARD_LOCKED_TEXT, COL_TRACK,
            COL_SHADOW, COL_SHADOW_SOFT, COL_GLOW_AMBER, COL_GLOW_CYAN,
            COL_AMBER_HI, COL_AMBER_LO, COL_BAD_HI, COL_BAD_LO,
            COL_CYAN_HI, COL_CYAN_LO, COL_DONE_HI, COL_DONE_LO,
            COL_LOAD_HI, COL_LOAD_LO, COL_ROW_HOVER, COL_ROW_SEL});

    /** 木质研究桌主题：深胡桃木底 / 木牌卡片 / 黄铜边 / 羊皮纸字。 */
    public static final Theme WOOD = new Theme(new int[] {
            0xFF2A1B10, 0xFF160D07, 0xC0140C07,
            0xFF5A3A1F, 0xFF3A2413,
            0xFFC89A48, 0xFF7E5A2A,
            0xFFEEDDBE, 0xFFFFF4DC, 0xFFC6AA7C,
            0xFFE6BA5A, 0xFFFFC857, 0xFFFF7A6B, 0xFF9AD46B,
            0xFFFFC857, 0xFFF4DE9E, 0xFFF8E9C8, 0xFF9A825F,
            0xE82B1B0F, 0xE0180E07, 0xDC3E2817, 0xD829190E,
            0xD2352215, 0xD225170D,
            0xF56B4526, 0xF554351C, 0xF5455A34, 0xF5334226,
            0xE83B2C1D, 0xE82C2115,
            0xF023160C, 0xF0160D07, 0xF2563A22, 0xF03C2615,
            0xFF6A4526, 0xFF482C16, 0xFF8A5C32, 0xFF5F3C1E,
            0xF2573A21, 0xF23E2917, 0xCC1F130B, 0xCC2C1C10,
            0x18FFE9C0, 0x16E6BA5A, 0x28E6BA5A, 0x1CE6BA5A,
            0x59E6BA5A, 0x999AD46B, 0x14E6BA5A,
            0xFFD8C094, 0xFFE8D6B2, 0xFFDCC7A0, 0xFF9E8765, 0xFFE0B36A,
            0xFFB49B74, 0x38E6BA5A,
            0x77000000, 0x5E000000, 0x8CFFC857, 0x61E6BA5A,
            0xFFFFE08A, 0xFFF4B63F, 0xFFFFA09A, 0xFFE05A4A,
            0xFFF4D58A, 0xFFC8963E, 0xFFC4EE9C, 0xFF6FAF4A,
            0xFFF4D5A0, 0xFFC58B48, 0x16E6BA5A, 0x16FFC857});

    /** 按是否木质主题选配色。 */
    public static Theme theme(boolean wood) {
        return wood ? WOOD : BLUEPRINT;
    }

    /** 状态名（done / doing / queued / ready / locked）→ 状态色（默认蓝图主题）。 */
    public static int stateColor(String state) {
        return BLUEPRINT.stateColor(state);
    }
}

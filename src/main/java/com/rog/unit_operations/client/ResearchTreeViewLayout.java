/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import com.rog.unit_operations.research.ResearchNode;
import com.rog.unit_operations.research.ResearchTree;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * <b>现代竖向研究树布局（纯类，零 MC import）</b> —— 设计真值 {@code 预览/研究界面-20261230/app.js}
 * 的 {@code buildLayout} 忠实移植：
 * <ol>
 *   <li><b>三机分级可见性</b>：按 {@link ResearchModernTheme#visible(int, String, int)} 过滤节点
 *       （T0 22 / T1 50 / T2 63），隐藏节点不占列、不连线、不参与计数；所有前置闭包在可见集内；</li>
 *   <li><b>阶段分段 × 前置深度分行</b>：P0→P4 阶段内按 {@code pos.col} 升序分行，每列每行一张卡；</li>
 *   <li><b>重心法 + 动态规划列分配</b>：每节点目标列 = 父/子列号均值，同排保序 DP 分配互不重复的
 *       0..C-1 列；上下交替迭代 6 轮后做最后一次向下对齐；</li>
 *   <li><b>显示层传递归约</b>：若前置 p 经另一子节点 m 可达本节点 b，则 p→b 显示线冗余不画；
 *       归约后显示边 T2 87 / T1 68 / T0 24（真实 {@code prereq} 数据与解锁门禁不动）；</li>
 *   <li><b>正交走线</b>：直连 0 弯 → 目标列/源列中心 2 弯 Z 形 → 列间通道专属轨 4 弯 → 左右外侧走廊
 *       4 弯；同源出线共用竖干、同目标入线汇成竖干；出线/入线轨按竖干长度排序（间距 8）；
 *       水平段遇「不同源且不同目标」的竖线开 ±4.5 过桥缺口；4 弯边按近→远尝试升级为 2 弯；</li>
 *   <li><b>几何自检</b>：{@link View#badPairs()}（不同源且不同目标边相交/共线/搭接数）与
 *       {@link View#bendMax()}（每条边 ≤4 弯）在构建时实时计算，自测直接断言。</li>
 * </ol>
 */
public final class ResearchTreeViewLayout {

    private ResearchTreeViewLayout() {
    }

    // ── 树形布局参数（与 app.js G / 走线常量逐项一致）───────────────────────────
    public static final int CARD_W = 256;
    public static final int CARD_H = 68;
    public static final int LEFT = 176;
    public static final int RIGHT = 104;
    public static final int TOP = 10;
    public static final int HEAD_H = 64;
    public static final int STAGE_HEAD = 50;
    public static final int STAGE_HEAD_GAP = 40;
    public static final int STAGE_GAP = 180;
    public static final int BOTTOM = 36;
    public static final double TRACK_STEP = 6.0;
    public static final double GAP_MIN_W = 72.0;
    public static final double GAP_MAX_W = 96.0;
    public static final int EXT_K = 12;
    public static final double LANE_STEP = 8.0;
    public static final double BRIDGE_GAP = 4.5;
    public static final double BAND_MIN = 96.0;
    public static final double STEM_MIN = 20.0;
    public static final double STEM_MAX = 40.0;
    public static final double STEM_STEP = 5.0;
    public static final double EPS = 0.25;

    // ── 输出记录 ───────────────────────────────────────────────────────────────

    /** 一段可绘制的正交线段（世界坐标；已开过桥缺口）。 */
    public record Seg(double x1, double y1, double x2, double y2) {
        public boolean vertical() {
            return Math.abs(x1 - x2) < 0.01;
        }
    }

    /** 一条显示边：from/to 节点 id、弯折数（0/2/4）、最终线段。 */
    public record EdgeView(String from, String to, int bends, List<Seg> segs) {
    }

    /** 节点落位（世界坐标，左上角 x/y；cx = 列中心）。 */
    public record NodePlace(String id, int row, int col, double x, double y, double cx) {
    }

    /** 一行（阶段内同一前置深度列）的节点。 */
    public record RowInfo(String stage, int col, double y, boolean first, List<String> nodeIds) {
    }

    /** 阶段标题带。 */
    public record StageBand(String stage, double headerY, double lastEnd, int count) {
    }

    /** 构建结果（不可变视图）。 */
    public static final class View {
        private final int tier;
        private final List<String> visibleIds;
        private final Set<String> visible;
        private final List<NodePlace> nodes;
        private final Map<String, NodePlace> nodeById;
        private final List<RowInfo> rows;
        private final List<EdgeView> edges;
        private final List<StageBand> stageBands;
        private final int columns;
        private final double worldW;
        private final double worldH;
        private final double[] gapWidths;
        private final int fullEdgeCount;
        private final int removedEdgeCount;
        private final int bridgeCount;
        private final int badPairs;
        private final int bendMax;
        private final int bendSum;
        private final int[] bendDist;
        private final int routesDirect, routesTarget, routesSource, routesGap, routesExt;
        private final int stageCounts;

        private View(int tier, List<String> visibleIds, List<NodePlace> nodes, List<RowInfo> rows,
                     List<EdgeView> edges, List<StageBand> stageBands, int columns, double worldW,
                     double worldH, double[] gapWidths, int fullEdgeCount, int removedEdgeCount,
                     int bridgeCount, int badPairs, int bendMax, int bendSum, int[] bendDist,
                     int routesDirect, int routesTarget, int routesSource, int routesGap, int routesExt) {
            this.tier = tier;
            this.visibleIds = List.copyOf(visibleIds);
            this.visible = Set.copyOf(visibleIds);
            this.nodes = List.copyOf(nodes);
            Map<String, NodePlace> byId = new HashMap<>();
            for (NodePlace p : nodes) {
                byId.put(p.id(), p);
            }
            this.nodeById = Map.copyOf(byId);
            this.rows = List.copyOf(rows);
            this.edges = List.copyOf(edges);
            this.stageBands = List.copyOf(stageBands);
            this.columns = columns;
            this.worldW = worldW;
            this.worldH = worldH;
            this.gapWidths = gapWidths.clone();
            this.fullEdgeCount = fullEdgeCount;
            this.removedEdgeCount = removedEdgeCount;
            this.bridgeCount = bridgeCount;
            this.badPairs = badPairs;
            this.bendMax = bendMax;
            this.bendSum = bendSum;
            this.bendDist = bendDist.clone();
            this.routesDirect = routesDirect;
            this.routesTarget = routesTarget;
            this.routesSource = routesSource;
            this.routesGap = routesGap;
            this.routesExt = routesExt;
            int n = 0;
            for (StageBand b : stageBands) {
                n++;
            }
            this.stageCounts = n;
        }

        public int tier() {
            return tier;
        }

        public List<String> visibleIds() {
            return visibleIds;
        }

        public boolean isVisible(String id) {
            return visible.contains(id);
        }

        public List<NodePlace> nodes() {
            return nodes;
        }

        public NodePlace node(String id) {
            return nodeById.get(id);
        }

        public List<RowInfo> rows() {
            return rows;
        }

        public List<EdgeView> edges() {
            return edges;
        }

        public List<StageBand> stageBands() {
            return stageBands;
        }

        public int columns() {
            return columns;
        }

        public double worldW() {
            return worldW;
        }

        public double worldH() {
            return worldH;
        }

        public double[] gapWidths() {
            return gapWidths.clone();
        }

        public int fullEdgeCount() {
            return fullEdgeCount;
        }

        public int removedEdgeCount() {
            return removedEdgeCount;
        }

        public int bridgeCount() {
            return bridgeCount;
        }

        /** 不同源且不同目标边之间：相交（非桥）/共线重叠/端点搭接的对数（必须为 0）。 */
        public int badPairs() {
            return badPairs;
        }

        public int bendMax() {
            return bendMax;
        }

        public int bendAvgX1000() {
            return edges.isEmpty() ? 0 : (int) Math.round(1000.0 * bendSum / edges.size());
        }

        /** 弯折分布：下标 = 弯数 0..4。 */
        public int[] bendDist() {
            return bendDist.clone();
        }

        public int routesDirect() {
            return routesDirect;
        }

        public int routesTarget() {
            return routesTarget;
        }

        public int routesSource() {
            return routesSource;
        }

        public int routesGap() {
            return routesGap;
        }

        public int routesExt() {
            return routesExt;
        }

        /** 阶段带数量（可见阶段数）。 */
        public int stageCount() {
            return stageCounts;
        }

        public int countInStage(String stage) {
            int n = 0;
            for (NodePlace p : nodes) {
                for (StageBand b : stageBands) {
                    if (b.stage().equals(stage)) {
                        if (p.y() >= b.headerY() && p.y() < b.lastEnd()) {
                            n++;
                        }
                        break;
                    }
                }
            }
            return n;
        }
    }

    // ── 缓存 ───────────────────────────────────────────────────────────────────
    private static final View[] CACHE = new View[3];

    /** 随包研究树的某等级布局（懒加载一次；数据改了随类加载重算）。 */
    public static View cached(int tier) {
        int t = Math.max(0, Math.min(2, tier));
        View v = CACHE[t];
        if (v == null) {
            v = build(t, ResearchTree.bundled());
            CACHE[t] = v;
        }
        return v;
    }

    /** 随包研究树按等级构建。 */
    public static View build(int tier) {
        return build(tier, ResearchTree.bundled());
    }

    // ── 内部结构 ───────────────────────────────────────────────────────────────
    private static final class Row {
        final String stage;
        final int col;
        final int[] nodes;
        final int idx;
        double y;
        boolean first;
        Double bandH;

        Row(String stage, int col, int[] nodes, int idx) {
            this.stage = stage;
            this.col = col;
            this.nodes = nodes;
            this.idx = idx;
        }
    }

    private static final class Edge {
        final int a;
        final int b;
        final int r1, r2, cs, ct;

        Edge(int a, int b, int[] row, int[] col) {
            this.a = a;
            this.b = b;
            this.r1 = row[a];
            this.r2 = row[b];
            this.cs = col[a];
            this.ct = col[b];
        }
    }

    private static final class Route {
        String type; // direct / target / source / gap / ext
        double x;
        int g = -1;
        int slot = -1;
        char side = 'L';
    }

    private record VSeg(double x, double y1, double y2) {
        double lo() {
            return Math.min(y1, y2);
        }

        double hi() {
            return Math.max(y1, y2);
        }
    }

    private record HSeg(double y, double x1, double x2) {
        double lo() {
            return Math.min(x1, x2);
        }

        double hi() {
            return Math.max(x1, x2);
        }
    }

    private static final class RawEdge {
        final int ei;
        final List<VSeg> vsegs;
        final List<HSeg> hsegs;

        RawEdge(int ei, List<VSeg> vsegs, List<HSeg> hsegs) {
            this.ei = ei;
            this.vsegs = vsegs;
            this.hsegs = hsegs;
        }
    }

    private static final class FinResult {
        List<EdgeView> edges = new ArrayList<>();
        int bridges;
        int[] bendDist = new int[8];
        int bendMax;
        int bendSum;
        int badPairs;
        List<StageBand> stageBands = new ArrayList<>();
        double worldH;
        double[] bandH;
    }

    private static final class AssignResult {
        double[] cx;
        double[] colLeft;
        double[] gapW;
        double rightCardRight;
        Route[] routeOf;
        int[] gapUsedCounts;
        int[] extUsedCounts;
    }

    private static final class Ctx {
        List<ResearchNode> vis;
        int nv;
        Map<String, Integer> vi;
        int[] jsonIdx;
        int[] col;
        int[] rowOf;
        Row[] rows;
        List<Integer>[] par;
        List<Integer>[] ch;
        int C;
        List<Edge> edges;
    }

    // ── 构建 ───────────────────────────────────────────────────────────────────

    /** 按等级与科技树构建布局（纯计算；同等级可重复调用）。 */
    @SuppressWarnings("unchecked")
    public static View build(int tier, ResearchTree tree) {
        // ① 可见集（JSON 顺序）
        List<ResearchNode> all = new ArrayList<>(tree.nodes().values());
        Map<String, Integer> allIdx = new HashMap<>();
        for (int i = 0; i < all.size(); i++) {
            allIdx.put(all.get(i).id(), i);
        }
        List<ResearchNode> vis = new ArrayList<>();
        for (ResearchNode n : all) {
            if (ResearchModernTheme.visible(tier, n.stage(), n.rank())) {
                vis.add(n);
            }
        }
        int nv = vis.size();
        Map<String, Integer> vi = new HashMap<>();
        for (int i = 0; i < nv; i++) {
            vi.put(vis.get(i).id(), i);
        }
        int[] jsonIdx = new int[nv];
        for (int i = 0; i < nv; i++) {
            jsonIdx[i] = allIdx.get(vis.get(i).id());
        }

        // ② 阶段 × pos.col 分行（每行节点保持可见集顺序）
        List<Row> rowList = new ArrayList<>();
        for (String st : ResearchModernTheme.STAGES) {
            boolean any = false;
            for (ResearchNode n : vis) {
                if (st.equals(n.stage())) {
                    any = true;
                    break;
                }
            }
            if (!any) {
                continue;
            }
            List<Integer> cols = new ArrayList<>();
            for (ResearchNode n : vis) {
                if (st.equals(n.stage()) && !cols.contains(n.col())) {
                    cols.add(n.col());
                }
            }
            cols.sort(Integer::compareTo);
            for (int c : cols) {
                List<Integer> members = new ArrayList<>();
                for (int i = 0; i < nv; i++) {
                    ResearchNode n = vis.get(i);
                    if (st.equals(n.stage()) && n.col() == c) {
                        members.add(i);
                    }
                }
                int[] arr = new int[members.size()];
                for (int k = 0; k < arr.length; k++) {
                    arr[k] = members.get(k);
                }
                rowList.add(new Row(st, c, arr, rowList.size()));
            }
        }
        Row[] rows = rowList.toArray(new Row[0]);
        int C = 1;
        for (Row r : rows) {
            C = Math.max(C, r.nodes.length);
        }
        int[] rowOf = new int[nv];
        for (Row r : rows) {
            for (int i : r.nodes) {
                rowOf[i] = r.idx;
            }
        }

        // ③ 可见子图父/子（前置闭包在可见集内）
        List<Integer>[] par = new List[nv];
        List<Integer>[] ch = new List[nv];
        for (int i = 0; i < nv; i++) {
            par[i] = new ArrayList<>();
            ch[i] = new ArrayList<>();
        }
        for (int i = 0; i < nv; i++) {
            for (String pid : vis.get(i).prereq()) {
                Integer pi = vi.get(pid);
                if (pi != null) {
                    par[i].add(pi);
                    ch[pi].add(i);
                }
            }
        }

        // ④ 重心法 + DP 列分配（6 轮上下交替 + 最后一次向下对齐）
        int[] col = new int[nv];
        for (int i = 0; i < nv; i++) {
            int li = ResearchUiLayout.laneIndex(vis.get(i).branch());
            if (li < 0) {
                li = 0;
            }
            col[i] = (int) Math.round(li * (double) (C - 1) / 6.0);
        }
        for (int it = 0; it < 6; it++) {
            passDown(rows, par, col, C, jsonIdx);
            passUp(rows, ch, col, C, jsonIdx);
        }
        passDown(rows, par, col, C, jsonIdx);

        // ⑤ 显示层传递归约
        Map<Integer, Set<Integer>> reachMemo = new HashMap<>();
        int fullEdgeCount = 0;
        List<Edge> edges = new ArrayList<>();
        for (int b = 0; b < nv; b++) {
            for (String pid : vis.get(b).prereq()) {
                Integer pi = vi.get(pid);
                if (pi == null) {
                    continue;
                }
                fullEdgeCount++;
                boolean redundant = false;
                for (int m : ch[pi]) {
                    if (m != b && reachOf(m, ch, reachMemo).contains(b)) {
                        redundant = true;
                        break;
                    }
                }
                if (!redundant) {
                    edges.add(new Edge(pi, b, rowOf, col));
                }
            }
        }
        int removedEdgeCount = fullEdgeCount - edges.size();

        // ⑥ 走线参数与列间通道局部自适应
        int nGaps = Math.max(0, C - 1);
        double[] gapW = new double[nGaps];
        Arrays.fill(gapW, GAP_MIN_W);
        // 每列每行有卡的 row 集合
        Map<Integer, List<Integer>> colRows = new HashMap<>();
        for (int i = 0; i < nv; i++) {
            colRows.computeIfAbsent(col[i], k -> new ArrayList<>()).add(rowOf[i]);
        }
        AssignResult state = null;
        for (int it = 0; it < 5; it++) {
            double[] colLeft = new double[C];
            colLeft[0] = LEFT;
            for (int g = 0; g < C - 1; g++) {
                colLeft[g + 1] = colLeft[g] + CARD_W + gapW[g];
            }
            double[] cx = new double[nv];
            for (int i = 0; i < nv; i++) {
                cx[i] = colLeft[col[i]] + CARD_W / 2.0;
            }
            double rightCardRight = colLeft[C - 1] + CARD_W;
            state = assignRoutes(edges, vis, nv, C, col, rowOf, colRows, cx, gapW, colLeft,
                    rightCardRight, jsonIdx);
            if (it == 4) {
                break;
            }
            boolean changed = false;
            double[] nextW = new double[nGaps];
            for (int g = 0; g < nGaps; g++) {
                double w = gapW[g];
                int cap = gapCap(w);
                int d = state.gapUsedCounts[g];
                int need = d + (d >= cap ? 2 : 0);
                double want = Math.max(GAP_MIN_W, Math.min(GAP_MAX_W, need * TRACK_STEP + 30.0));
                if (want != w) {
                    changed = true;
                }
                nextW[g] = want;
            }
            if (!changed) {
                break;
            }
            gapW = nextW;
        }
        double worldW = state.rightCardRight + RIGHT;

        // ⑦ 近距离优先 2 弯 Z 形升级
        Ctx ctx = new Ctx();
        ctx.vis = vis;
        ctx.nv = nv;
        ctx.vi = vi;
        ctx.jsonIdx = jsonIdx;
        ctx.col = col;
        ctx.rowOf = rowOf;
        ctx.rows = rows;
        ctx.par = par;
        ctx.ch = ch;
        ctx.C = C;
        ctx.edges = edges;

        Route[] routeOf = state.routeOf;
        List<Integer> cand = new ArrayList<>();
        for (int ei = 0; ei < edges.size(); ei++) {
            String tp = routeOf[ei].type;
            Edge e = edges.get(ei);
            if (("gap".equals(tp) || "ext".equals(tp)) && e.cs != e.ct) {
                cand.add(ei);
            }
        }
        cand.sort((x, y) -> {
            Edge ex = edges.get(x);
            Edge ey = edges.get(y);
            int dx = ((ex.r2 - ex.r1) * 3) + Math.abs(ex.cs - ex.ct);
            int dy = ((ey.r2 - ey.r1) * 3) + Math.abs(ey.cs - ey.ct);
            if (dx != dy) {
                return Integer.compare(dx, dy);
            }
            return Integer.compare(jsonIdx[ex.a], jsonIdx[ey.a]);
        });
        final double[] fCx = state.cx;
        FinResult curRes = finalizeLayout(ctx, routeOf, fCx, state, false);
        for (int pass = 0; pass < 3; pass++) {
            boolean changed = false;
            for (int ei : cand) {
                Route old = routeOf[ei];
                if (!"gap".equals(old.type) && !"ext".equals(old.type)) {
                    continue;
                }
                Edge e = edges.get(ei);
                Route best = null;
                int bestBridges = Integer.MAX_VALUE;
                Route[] opts = new Route[2];
                int no = 0;
                if (freeCol(colRows, e.ct, e.r1, e.r2)) {
                    Route r = new Route();
                    r.type = "target";
                    r.x = fCx[e.b];
                    opts[no++] = r;
                }
                if (freeCol(colRows, e.cs, e.r1, e.r2)) {
                    Route r = new Route();
                    r.type = "source";
                    r.x = fCx[e.a];
                    opts[no++] = r;
                }
                for (int oi = 0; oi < no; oi++) {
                    routeOf[ei] = opts[oi];
                    FinResult res = finalizeLayout(ctx, routeOf, fCx, state, false);
                    if (res.badPairs == 0 && res.bendMax <= 4 && res.bridges < bestBridges) {
                        best = opts[oi];
                        bestBridges = res.bridges;
                    }
                }
                if (best != null) {
                    routeOf[ei] = best;
                    curRes = finalizeLayout(ctx, routeOf, fCx, state, false);
                    changed = true;
                } else {
                    routeOf[ei] = old;
                }
            }
            if (!changed) {
                break;
            }
        }
        FinResult finalRes = finalizeLayout(ctx, routeOf, fCx, state, true);

        // ⑧ 统计与输出
        int rd = 0, rt = 0, rs = 0, rg = 0, re = 0;
        for (int ei = 0; ei < edges.size(); ei++) {
            switch (routeOf[ei].type) {
                case "direct" -> rd++;
                case "target" -> rt++;
                case "source" -> rs++;
                case "gap" -> rg++;
                default -> re++;
            }
        }
        List<NodePlace> nodes = new ArrayList<>(nv);
        for (int i = 0; i < nv; i++) {
            nodes.add(new NodePlace(vis.get(i).id(), rowOf[i], col[i],
                    fCx[i] - CARD_W / 2.0, rows[rowOf[i]].y, fCx[i]));
        }
        List<RowInfo> rowInfos = new ArrayList<>(rows.length);
        for (Row r : rows) {
            List<String> ids = new ArrayList<>(r.nodes.length);
            for (int i : r.nodes) {
                ids.add(vis.get(i).id());
            }
            rowInfos.add(new RowInfo(r.stage, r.col, r.y, r.first, ids));
        }
        List<String> visibleIds = new ArrayList<>(nv);
        for (ResearchNode n : vis) {
            visibleIds.add(n.id());
        }
        return new View(tier, visibleIds, nodes, rowInfos, finalRes.edges, finalRes.stageBands, C,
                worldW, finalRes.worldH, state.gapW, fullEdgeCount, removedEdgeCount, finalRes.bridges,
                finalRes.badPairs, finalRes.bendMax, finalRes.bendSum, finalRes.bendDist, rd, rt, rs, rg, re);
    }

    private static Set<Integer> reachOf(int id, List<Integer>[] ch, Map<Integer, Set<Integer>> memo) {
        Set<Integer> m = memo.get(id);
        if (m != null) {
            return m;
        }
        Set<Integer> s = new HashSet<>();
        for (int c : ch[id]) {
            s.add(c);
            s.addAll(reachOf(c, ch, memo));
        }
        memo.put(id, s);
        return s;
    }

    private static void passDown(Row[] rows, List<Integer>[] par, int[] col, int C, int[] jsonIdx) {
        for (Row row : rows) {
            int n = row.nodes.length;
            double[] des = new double[n];
            for (int i = 0; i < n; i++) {
                int id = row.nodes[i];
                List<Integer> ps = par[id];
                if (ps.isEmpty()) {
                    des[i] = col[id];
                } else {
                    double s = 0;
                    for (int p : ps) {
                        s += col[p];
                    }
                    des[i] = s / ps.size();
                }
            }
            int[] cs = assignColumns(row.nodes, des, C, jsonIdx);
            for (int i = 0; i < n; i++) {
                col[row.nodes[i]] = cs[i];
            }
        }
    }

    private static void passUp(Row[] rows, List<Integer>[] ch, int[] col, int C, int[] jsonIdx) {
        for (int ri = rows.length - 1; ri >= 0; ri--) {
            Row row = rows[ri];
            int n = row.nodes.length;
            double[] des = new double[n];
            for (int i = 0; i < n; i++) {
                int id = row.nodes[i];
                List<Integer> cs0 = ch[id];
                if (cs0.isEmpty()) {
                    des[i] = col[id];
                } else {
                    double s = 0;
                    for (int c : cs0) {
                        s += col[c];
                    }
                    des[i] = s / cs0.size();
                }
            }
            int[] cs = assignColumns(row.nodes, des, C, jsonIdx);
            for (int i = 0; i < n; i++) {
                col[row.nodes[i]] = cs[i];
            }
        }
    }

    /** 重心法 + 动态规划：保序分配互不重复列，使总偏移最小。 */
    static int[] assignColumns(int[] arr, double[] desired, int C, int[] jsonIdx) {
        int n = arr.length;
        Integer[] order = new Integer[n];
        for (int i = 0; i < n; i++) {
            order[i] = i;
        }
        Arrays.sort(order, (i, j) -> {
            int c = Double.compare(desired[i], desired[j]);
            if (c != 0) {
                return c;
            }
            return Integer.compare(jsonIdx[arr[i]], jsonIdx[arr[j]]);
        });
        int[] out = new int[n];
        if (n == 1) {
            out[0] = clamp((int) Math.round(desired[order[0]]), 0, C - 1);
            return out;
        }
        double INF = 1e18;
        double[][] dp = new double[n][C];
        int[][] par = new int[n][C];
        for (int i = 0; i < n; i++) {
            Arrays.fill(dp[i], INF);
            Arrays.fill(par[i], -1);
        }
        for (int c = 0; c <= C - n; c++) {
            dp[0][c] = Math.abs(c - desired[order[0]]);
        }
        for (int i = 1; i < n; i++) {
            double best = INF;
            int bestc = -1;
            for (int c = i; c <= C - n + i; c++) {
                if (dp[i - 1][c - 1] < best) {
                    best = dp[i - 1][c - 1];
                    bestc = c - 1;
                }
                if (best < INF) {
                    dp[i][c] = best + Math.abs(c - desired[order[i]]);
                    par[i][c] = bestc;
                }
            }
        }
        int endc = n - 1;
        double best = INF;
        for (int c = n - 1; c < C; c++) {
            if (dp[n - 1][c] < best) {
                best = dp[n - 1][c];
                endc = c;
            }
        }
        int[] colOf = new int[n];
        int c = endc;
        for (int i = n - 1; i >= 0; i--) {
            colOf[i] = c;
            c = par[i][c];
        }
        for (int i = 0; i < n; i++) {
            out[order[i]] = colOf[i];
        }
        return out;
    }

    private static int clamp(int v, int lo, int hi) {
        return Math.max(lo, Math.min(hi, v));
    }

    private static int gapCap(double w) {
        return Math.max(2, (int) Math.floor((w - 30.0) / TRACK_STEP) + 1);
    }

    private static int[] centerOrder(int K) {
        Integer[] o = new Integer[K];
        double mid = (K - 1) / 2.0;
        for (int k = 0; k < K; k++) {
            o[k] = k;
        }
        Arrays.sort(o, (a, b) -> {
            int c = Double.compare(Math.abs(a - mid), Math.abs(b - mid));
            return c != 0 ? c : Integer.compare(a, b);
        });
        int[] out = new int[K];
        for (int i = 0; i < K; i++) {
            out[i] = o[i];
        }
        return out;
    }

    private static boolean freeCol(Map<Integer, List<Integer>> colRows, int c, int r1, int r2) {
        List<Integer> list = colRows.get(c);
        if (list == null) {
            return true;
        }
        for (int r : list) {
            if (r > r1 && r < r2) {
                return false;
            }
        }
        return true;
    }

    private static boolean freeCards(Map<Integer, List<Integer>> colRows, int c, int a, int b) {
        List<Integer> list = colRows.get(c);
        if (list == null) {
            return true;
        }
        for (int r : list) {
            if (r >= a && r <= b) {
                return false;
            }
        }
        return true;
    }

    private static int takeSlot(List<Integer> used, int[] order) {
        for (int k : order) {
            if (!used.contains(k)) {
                used.add(k);
                return k;
            }
        }
        return -1;
    }

    private static AssignResult assignRoutes(List<Edge> edges, List<ResearchNode> vis, int nv, int C,
                                             int[] col, int[] rowOf, Map<Integer, List<Integer>> colRows,
                                             double[] cx, double[] gapW, double[] colLeft,
                                             double rightCardRight, int[] jsonIdx) {
        int nGaps = Math.max(0, C - 1);
        // 列中心占用（同源或同目标可合并）
        Map<Integer, List<int[]>> centerOcc = new HashMap<>();
        List<Integer>[] gapUsed = new List[nGaps];
        for (int g = 0; g < nGaps; g++) {
            gapUsed[g] = new ArrayList<>();
        }
        List<Integer> extL = new ArrayList<>();
        List<Integer> extR = new ArrayList<>();
        int[] gapCaps = new int[nGaps];
        for (int g = 0; g < nGaps; g++) {
            gapCaps[g] = gapCap(gapW[g]);
        }
        int[] extOrder = centerOrder(EXT_K);
        Route[] routeOf = new Route[edges.size()];
        boolean[] done = new boolean[edges.size()];
        int routesDirect = 0, routesTarget = 0, routesSource = 0, routesGap = 0, routesExt = 0;

        // 第 1 遍：直连（同列且列中心无卡遮挡）
        for (int ei = 0; ei < edges.size(); ei++) {
            Edge e = edges.get(ei);
            if (e.cs == e.ct && freeCol(colRows, e.cs, e.r1, e.r2)
                    && !centerConflict(centerOcc, e.cs, e.r1, e.r2, e.a, e.b)) {
                reserveCenter(centerOcc, e.cs, e.r1, e.r2, e.a, e.b);
                Route r = new Route();
                r.type = "direct";
                r.x = cx[e.a];
                routeOf[ei] = r;
                routesDirect++;
                done[ei] = true;
            }
        }

        // 第 2 遍：就近拐弯（目标列中心 / 源列中心），按跨列数从小到大
        List<Integer> rest2 = new ArrayList<>();
        for (int ei = 0; ei < edges.size(); ei++) {
            if (!done[ei]) {
                rest2.add(ei);
            }
        }
        rest2.sort((x, y) -> {
            Edge ex = edges.get(x);
            Edge ey = edges.get(y);
            int c = Integer.compare(Math.abs(ex.cs - ex.ct), Math.abs(ey.cs - ey.ct));
            if (c != 0) {
                return c;
            }
            c = Integer.compare(ex.r2, ey.r2);
            if (c != 0) {
                return c;
            }
            return Integer.compare(jsonIdx[ex.a], jsonIdx[ey.a]);
        });
        for (int ei : rest2) {
            Edge e = edges.get(ei);
            if (e.cs == e.ct) {
                continue;
            }
            if (freeCards(colRows, e.ct, e.r1, e.r2 - 1)
                    && !centerConflict(centerOcc, e.ct, e.r1, e.r2, e.a, e.b)) {
                reserveCenter(centerOcc, e.ct, e.r1, e.r2, e.a, e.b);
                Route r = new Route();
                r.type = "target";
                r.x = cx[e.b];
                routeOf[ei] = r;
                routesTarget++;
                done[ei] = true;
            } else if (freeCards(colRows, e.cs, e.r1 + 1, e.r2)
                    && !centerConflict(centerOcc, e.cs, e.r1, e.r2, e.a, e.b)) {
                reserveCenter(centerOcc, e.cs, e.r1, e.r2, e.a, e.b);
                Route r = new Route();
                r.type = "source";
                r.x = cx[e.a];
                routeOf[ei] = r;
                routesSource++;
                done[ei] = true;
            }
        }

        // 第 3 遍：列间通道（短跨/同列绕障）与外侧走廊（贴边长跨/通道满）
        List<Integer> rest3 = new ArrayList<>();
        for (int ei = 0; ei < edges.size(); ei++) {
            if (!done[ei]) {
                rest3.add(ei);
            }
        }
        rest3.sort((x, y) -> {
            Edge ex = edges.get(x);
            Edge ey = edges.get(y);
            int c = Integer.compare(Math.abs(ex.cs - ex.ct), Math.abs(ey.cs - ey.ct));
            if (c != 0) {
                return c;
            }
            return Integer.compare(jsonIdx[ex.a], jsonIdx[ey.a]);
        });
        double extLeftX0 = 58.0;
        double extRightX0 = rightCardRight + 22.0;
        for (int ei : rest3) {
            Edge e = edges.get(ei);
            Route placed = null;
            int span = Math.abs(e.cs - e.ct);
            int[] slots = new int[1];
            Route[] holder = new Route[1];
            // tryGap via helper (returns null if fail)
            if (e.cs == e.ct) {
                for (int d = 1; d <= C && placed == null; d++) {
                    placed = tryGap(e.cs - d, C, nGaps, gapUsed, gapCaps, gapW, colLeft, holder);
                    if (placed == null) {
                        placed = tryGap(e.cs + d - 1, C, nGaps, gapUsed, gapCaps, gapW, colLeft, holder);
                    }
                }
                if (placed == null) {
                    placed = tryExt(e, cx, extLeftX0, extRightX0, extOrder, extL, extR, holder);
                }
            } else {
                int a = Math.min(e.cs, e.ct);
                int b = Math.max(e.cs, e.ct);
                double loX = Math.min(cx[e.a], cx[e.b]);
                double hiX = Math.max(cx[e.a], cx[e.b]);
                double edgeDist = Math.min(loX - extLeftX0, extRightX0 - hiX);
                boolean preferExt = span >= 2 && edgeDist <= 420 && (extL.size() + extR.size()) < 6;
                if (preferExt) {
                    placed = tryExt(e, cx, extLeftX0, extRightX0, extOrder, extL, extR, holder);
                }
                if (placed == null) {
                    double mid = (a + b - 1) / 2.0;
                    List<Integer> gs = new ArrayList<>();
                    for (int g = a; g < b; g++) {
                        gs.add(g);
                    }
                    gs.sort((x, y) -> {
                        int c = Double.compare(Math.abs(x - mid), Math.abs(y - mid));
                        return c != 0 ? c : Integer.compare(x, y);
                    });
                    for (int g : gs) {
                        placed = tryGap(g, C, nGaps, gapUsed, gapCaps, gapW, colLeft, holder);
                        if (placed != null) {
                            break;
                        }
                    }
                    if (placed == null) {
                        placed = tryExt(e, cx, extLeftX0, extRightX0, extOrder, extL, extR, holder);
                    }
                }
            }
            if (placed == null) {
                Route r = new Route();
                r.type = "gap";
                r.x = cx[e.a] + 36.0;
                r.g = 0;
                r.slot = 0;
                placed = r;
            }
            routeOf[ei] = placed;
            switch (placed.type) {
                case "gap" -> routesGap++;
                case "ext" -> routesExt++;
                default -> {
                }
            }
            done[ei] = true;
        }
        AssignResult res = new AssignResult();
        res.cx = cx;
        res.colLeft = colLeft;
        res.gapW = gapW;
        res.rightCardRight = rightCardRight;
        res.routeOf = routeOf;
        res.gapUsedCounts = new int[nGaps];
        for (int g = 0; g < nGaps; g++) {
            res.gapUsedCounts[g] = gapUsed[g].size();
        }
        res.extUsedCounts = new int[] {extL.size(), extR.size()};
        return res;
    }

    private static Route tryGap(int g, int C, int nGaps, List<Integer>[] gapUsed, int[] gapCaps,
                                double[] gapW, double[] colLeft, Route[] holder) {
        if (g < 0 || g >= C - 1 || g >= nGaps) {
            return null;
        }
        int slot = takeSlot(gapUsed[g], centerOrder(gapCaps[g]));
        if (slot < 0) {
            return null;
        }
        Route r = new Route();
        r.type = "gap";
        r.x = colLeft[g + 1] - gapW[g] / 2.0 + (slot - (gapCaps[g] - 1) / 2.0) * TRACK_STEP;
        r.g = g;
        r.slot = slot;
        return r;
    }

    private static Route tryExt(Edge e, double[] cx, double extLeftX0, double extRightX0, int[] extOrder,
                                List<Integer> extL, List<Integer> extR, Route[] holder) {
        double loX = Math.min(cx[e.a], cx[e.b]);
        double hiX = Math.max(cx[e.a], cx[e.b]);
        double exL = loX - extLeftX0;
        double exR = extRightX0 - hiX;
        boolean leftFirst = exL <= exR;
        for (int side = 0; side < 2; side++) {
            boolean left = side == 0 ? leftFirst : !leftFirst;
            List<Integer> used = left ? extL : extR;
            int slot = takeSlot(used, extOrder);
            if (slot >= 0) {
                Route r = new Route();
                r.type = "ext";
                r.side = left ? 'L' : 'R';
                r.slot = slot;
                r.x = left ? extLeftX0 + slot * TRACK_STEP : extRightX0 + slot * TRACK_STEP;
                return r;
            }
        }
        return null;
    }

    private static boolean centerConflict(Map<Integer, List<int[]>> centerOcc, int c, int r1, int r2,
                                          int from, int to) {
        List<int[]> arr = centerOcc.get(c);
        if (arr == null) {
            return false;
        }
        for (int[] o : arr) {
            if (o[2] != from && o[3] != to && o[0] < r2 && r1 < o[1]) {
                return true;
            }
        }
        return false;
    }

    private static void reserveCenter(Map<Integer, List<int[]>> centerOcc, int c, int r1, int r2,
                                      int from, int to) {
        centerOcc.computeIfAbsent(c, k -> new ArrayList<>()).add(new int[] {r1, r2, from, to});
    }

    // ── 走线定型：轨/竖干 -> 行带 -> 全部线段 -> 过桥缺口/弯折 -> 几何校验 ────────

    private static double stemOf(int deg) {
        return Math.max(STEM_MIN, Math.min(STEM_MAX, STEM_MIN + STEM_STEP * (Math.max(1, deg) - 1)));
    }

    private static double[] laneOffsets(List<Integer> arr, Map<Integer, Integer> degMap, int[] visDeg) {
        double[] offs = new double[arr.size()];
        double prev = -1e9;
        for (int i = 0; i < arr.size(); i++) {
            int id = arr.get(i);
            double off = Math.max(stemOf(visDeg[id]), prev + LANE_STEP);
            offs[i] = off;
            prev = off;
        }
        return offs;
    }

    private static FinResult finalizeLayout(Ctx ctx, Route[] routeOf, double[] cx, AssignResult state,
                                            boolean makeD) {
        int nv = ctx.nv;
        Row[] rows = ctx.rows;
        List<Edge> edges = ctx.edges;
        int nb = Math.max(0, rows.length - 1);
        int[] exitDeg = new int[nv];
        int[] entryDeg = new int[nv];
        for (int ei = 0; ei < edges.size(); ei++) {
            String tp = routeOf[ei].type;
            Edge e = edges.get(ei);
            if ("target".equals(tp) || "gap".equals(tp) || "ext".equals(tp)) {
                exitDeg[e.a]++;
            }
            if ("source".equals(tp) || "gap".equals(tp) || "ext".equals(tp)) {
                entryDeg[e.b]++;
            }
        }
        List<Integer>[] exitNodes = new List[nb];
        List<Integer>[] entryNodes = new List[nb];
        int[] jsonIdx = ctx.jsonIdx;
        for (int r = 0; r < nb; r++) {
            List<Integer> ex = new ArrayList<>();
            for (int i : rows[r].nodes) {
                if (exitDeg[i] > 0) {
                    ex.add(i);
                }
            }
            ex.sort((a, b) -> {
                int c = Double.compare(stemOf(exitDeg[b]), stemOf(exitDeg[a]));
                if (c != 0) {
                    return c;
                }
                c = Double.compare(cx[a], cx[b]);
                if (c != 0) {
                    return c;
                }
                return Integer.compare(jsonIdx[a], jsonIdx[b]);
            });
            exitNodes[r] = ex;
            List<Integer> en = new ArrayList<>();
            for (int i : rows[r + 1].nodes) {
                if (entryDeg[i] > 0) {
                    en.add(i);
                }
            }
            en.sort((a, b) -> {
                int c = Double.compare(stemOf(entryDeg[a]), stemOf(entryDeg[b]));
                if (c != 0) {
                    return c;
                }
                c = Double.compare(cx[a], cx[b]);
                if (c != 0) {
                    return c;
                }
                return Integer.compare(jsonIdx[a], jsonIdx[b]);
            });
            entryNodes[r] = en;
        }
        double[][] exitOffs = new double[nb][];
        double[][] entryOffs = new double[nb][];
        for (int r = 0; r < nb; r++) {
            exitOffs[r] = laneOffsets(exitNodes[r], null, exitDeg);
            entryOffs[r] = laneOffsets(entryNodes[r], null, entryDeg);
        }
        Double[] bandH = new Double[nb];
        for (int r = 0; r < nb; r++) {
            boolean intra = rows[r].stage.equals(rows[r + 1].stage);
            if (intra) {
                double lo = exitOffs[r].length > 0 ? exitOffs[r][exitOffs[r].length - 1] : 0;
                double le = entryOffs[r].length > 0 ? entryOffs[r][entryOffs[r].length - 1] : 0;
                bandH[r] = Math.max(BAND_MIN, lo + le + 12.0);
            }
        }
        // 阶段分段 / 行 Y / 行带
        double[] yOfRow = new double[rows.length];
        List<StageBand> stageBands = new ArrayList<>();
        double y = TOP + HEAD_H + 16.0;
        for (String st : ResearchModernTheme.STAGES) {
            List<Row> sr = new ArrayList<>();
            for (Row row : rows) {
                if (row.stage.equals(st)) {
                    sr.add(row);
                }
            }
            if (sr.isEmpty()) {
                continue;
            }
            double headerY = y;
            y += STAGE_HEAD + STAGE_HEAD_GAP;
            int stageCount = 0;
            for (Row row : sr) {
                stageCount += row.nodes.length;
            }
            for (int i = 0; i < sr.size(); i++) {
                Row row = sr.get(i);
                row.first = i == 0;
                row.y = y;
                yOfRow[row.idx] = y;
                row.bandH = row.idx < nb ? bandH[row.idx] : null;
                y += CARD_H;
                if (i < sr.size() - 1) {
                    y += row.bandH == null ? 0 : row.bandH;
                }
            }
            stageBands.add(new StageBand(st, headerY, y, stageCount));
            y += STAGE_GAP;
        }
        double worldH = y - STAGE_GAP + BOTTOM;

        // 出线/入线索引：节点 id(vis index) -> {band, off}
        int[] exitBand = new int[nv];
        double[] exitOff = new double[nv];
        int[] entryBand = new int[nv];
        double[] entryOff = new double[nv];
        Arrays.fill(exitBand, -1);
        Arrays.fill(entryBand, -1);
        for (int r = 0; r < nb; r++) {
            for (int i = 0; i < exitNodes[r].size(); i++) {
                exitBand[exitNodes[r].get(i)] = r;
                exitOff[exitNodes[r].get(i)] = exitOffs[r][i];
            }
            for (int i = 0; i < entryNodes[r].size(); i++) {
                entryBand[entryNodes[r].get(i)] = r;
                entryOff[entryNodes[r].get(i)] = entryOffs[r][i];
            }
        }

        // 生成原始线段
        List<RawEdge> rawEdges = new ArrayList<>(edges.size());
        for (int ei = 0; ei < edges.size(); ei++) {
            Edge e = edges.get(ei);
            Route rt = routeOf[ei];
            double gaCx = cx[e.a];
            double gbCx = cx[e.b];
            double yTop = yOfRow[ctx.rowOf[e.a]] + CARD_H;
            double yBot = yOfRow[ctx.rowOf[e.b]];
            List<VSeg> vsegs = new ArrayList<>();
            List<HSeg> hsegs = new ArrayList<>();
            if ("direct".equals(rt.type)) {
                addV(vsegs, gaCx, yTop, yBot);
            } else if ("target".equals(rt.type)) {
                double yy = exitY(yOfRow, exitBand, exitOff, e.a);
                addV(vsegs, gaCx, yTop, yy);
                addH(hsegs, yy, gaCx, gbCx);
                addV(vsegs, gbCx, yy, yBot);
            } else if ("source".equals(rt.type)) {
                double yy = entryY(yOfRow, entryBand, entryOff, e.b);
                addV(vsegs, gaCx, yTop, yy);
                addH(hsegs, yy, gaCx, gbCx);
                addV(vsegs, gbCx, yy, yBot);
            } else {
                double yEx = exitY(yOfRow, exitBand, exitOff, e.a);
                double yEn = entryY(yOfRow, entryBand, entryOff, e.b);
                double tx = rt.x;
                addV(vsegs, gaCx, yTop, yEx);
                addH(hsegs, yEx, gaCx, tx);
                addV(vsegs, tx, yEx, yEn);
                addH(hsegs, yEn, tx, gbCx);
                addV(vsegs, gbCx, yEn, yBot);
            }
            rawEdges.add(new RawEdge(ei, vsegs, hsegs));
        }

        // 几何合法性校验（原始段；不同源且不同目标）
        int badPairs = 0;
        outer:
        for (int i = 0; i < rawEdges.size(); i++) {
            RawEdge A = rawEdges.get(i);
            Edge ea = edges.get(A.ei);
            for (int j = i + 1; j < rawEdges.size(); j++) {
                RawEdge B = rawEdges.get(j);
                Edge eb = edges.get(B.ei);
                if (ea.a == eb.a || ea.b == eb.b) {
                    continue;
                }
                // 检查 A 的 V/H 对 B 的 V/H
                for (VSeg s : A.vsegs) {
                    for (VSeg t : B.vsegs) {
                        if (Math.abs(s.x - t.x) <= EPS
                                && Math.min(s.hi(), t.hi()) - Math.max(s.lo(), t.lo()) > -EPS) {
                            badPairs++;
                            continue outer;
                        }
                    }
                    for (HSeg t : B.hsegs) {
                        if (crossBad(true, s.x, s.lo(), s.hi(), t.y, t.lo(), t.hi())) {
                            badPairs++;
                            continue outer;
                        }
                    }
                }
                for (HSeg s : A.hsegs) {
                    for (VSeg t : B.vsegs) {
                        if (crossBad(false, t.x, t.lo(), t.hi(), s.y, s.lo(), s.hi())) {
                            badPairs++;
                            continue outer;
                        }
                    }
                    for (HSeg t : B.hsegs) {
                        if (Math.abs(s.y - t.y) <= EPS
                                && Math.min(s.hi(), t.hi()) - Math.max(s.lo(), t.lo()) > -EPS) {
                            badPairs++;
                            continue outer;
                        }
                    }
                }
            }
        }

        // 竖直障碍（供水平段开过桥缺口）
        List<int[]> vOwner = new ArrayList<>();
        List<VSeg> verticals = new ArrayList<>();
        for (RawEdge re : rawEdges) {
            Edge e = edges.get(re.ei);
            for (VSeg v : re.vsegs) {
                verticals.add(v);
                vOwner.add(new int[] {e.a, e.b});
            }
        }

        FinResult res = new FinResult();
        res.badPairs = badPairs;
        int bridges = 0;
        int bendMax = 0;
        int bendSum = 0;
        int[] bendDist = new int[8];
        for (RawEdge re : rawEdges) {
            Edge e = edges.get(re.ei);
            int bends = Math.max(0, re.vsegs.size() + re.hsegs.size() - 1);
            bendDist[bends]++;
            bendMax = Math.max(bendMax, bends);
            bendSum += bends;
            List<Seg> segs = new ArrayList<>();
            if (makeD) {
                for (VSeg v : re.vsegs) {
                    segs.add(new Seg(v.x, v.lo(), v.x, v.hi()));
                }
                for (HSeg h : re.hsegs) {
                    List<double[]> gaps = gapCenters(verticals, vOwner, h.y, h.x1, h.x2, e.a, e.b);
                    List<double[]> pieces = horizPieces(h.x1, h.x2, gaps);
                    bridges += Math.max(0, pieces.size() - 1);
                    for (double[] pc : pieces) {
                        if (Math.abs(pc[1] - pc[0]) > EPS) {
                            segs.add(new Seg(pc[0], h.y, pc[1], h.y));
                        }
                    }
                }
            } else {
                // 也统计 bridges 以支持升级择优（不生成线段）
                for (HSeg h : re.hsegs) {
                    List<double[]> gaps = gapCenters(verticals, vOwner, h.y, h.x1, h.x2, e.a, e.b);
                    int pieces = horizPiecesCount(h.x1, h.x2, gaps);
                    bridges += Math.max(0, pieces - 1);
                }
            }
            res.edges.add(new EdgeView(ctx.vis.get(e.a).id(), ctx.vis.get(e.b).id(), bends, segs));
        }
        res.bridges = bridges;
        res.bendMax = bendMax;
        res.bendSum = bendSum;
        res.bendDist = bendDist;
        res.stageBands = stageBands;
        res.worldH = worldH;
        res.bandH = new double[0];
        return res;
    }

    private static void addV(List<VSeg> list, double x, double y1, double y2) {
        if (Math.abs(y2 - y1) > EPS) {
            list.add(new VSeg(x, Math.min(y1, y2), Math.max(y1, y2)));
        }
    }

    private static void addH(List<HSeg> list, double yy, double x1, double x2) {
        if (Math.abs(x2 - x1) > EPS) {
            list.add(new HSeg(yy, Math.min(x1, x2), Math.max(x1, x2)));
        }
    }

    private static double exitY(double[] yOfRow, int[] exitBand, double[] exitOff, int id) {
        int b = exitBand[id];
        int rowIdx = b; // band r 的行就是 rows[r]
        return yOfRow[rowIdx] + CARD_H + exitOff[id];
    }

    private static double entryY(double[] yOfRow, int[] entryBand, double[] entryOff, int id) {
        int b = entryBand[id];
        return yOfRow[b + 1] - entryOff[id];
    }

    /** 横竖交叉是否非法：横竖只在双方严格内部相交才合法（随后开过桥缺口），端点接触/搭接非法。 */
    private static boolean crossBad(boolean vFirst, double vx, double vlo, double vhi,
                                    double hy, double hlo, double hhi) {
        if (vx >= hlo - EPS && vx <= hhi + EPS && hy >= vlo - EPS && hy <= vhi + EPS) {
            return !(vx > hlo + EPS && vx < hhi - EPS && hy > vlo + EPS && hy < vhi - EPS);
        }
        return false;
    }

    private static List<double[]> gapCenters(List<VSeg> verticals, List<int[]> vOwner, double yy,
                                             double xa, double xb, int from, int to) {
        double lo = Math.min(xa, xb);
        double hi = Math.max(xa, xb);
        List<Double> xs = new ArrayList<>();
        for (int i = 0; i < verticals.size(); i++) {
            VSeg v = verticals.get(i);
            int[] own = vOwner.get(i);
            if (own[0] == from || own[1] == to) {
                continue;
            }
            if (v.lo() + EPS < yy && yy < v.hi() - EPS && v.x > lo + EPS && v.x < hi - EPS) {
                xs.add(v.x);
            }
        }
        xs.sort(Double::compare);
        List<double[]> out = new ArrayList<>();
        double last = Double.NaN;
        for (double x : xs) {
            if (out.isEmpty() || Math.abs(last - x) > 0.5) {
                out.add(new double[] {x});
                last = x;
            }
        }
        return out;
    }

    private static List<double[]> horizPieces(double xa, double xb, List<double[]> gaps) {
        double lo = Math.min(xa, xb);
        double hi = Math.max(xa, xb);
        double cur = lo;
        List<double[]> pieces = new ArrayList<>();
        for (double[] gxArr : gaps) {
            double gx = gxArr[0];
            double a = gx - BRIDGE_GAP;
            double b = gx + BRIDGE_GAP;
            if (a > cur + EPS) {
                pieces.add(new double[] {cur, a});
            }
            cur = Math.max(cur, b);
        }
        if (hi > cur + EPS) {
            pieces.add(new double[] {cur, hi});
        }
        return pieces;
    }

    private static int horizPiecesCount(double xa, double xb, List<double[]> gaps) {
        double lo = Math.min(xa, xb);
        double hi = Math.max(xa, xb);
        double cur = lo;
        int n = 0;
        for (double[] gxArr : gaps) {
            double gx = gxArr[0];
            double a = gx - BRIDGE_GAP;
            double b = gx + BRIDGE_GAP;
            if (a > cur + EPS) {
                n++;
            }
            cur = Math.max(cur, b);
        }
        if (hi > cur + EPS) {
            n++;
        }
        return n;
    }
}

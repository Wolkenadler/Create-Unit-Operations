/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.research;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * <b>计算设备新架构 v6 · 邻接簇 + 数据线图（纯类，零 MC import）</b>。
 *
 * <h2>图规则</h2>
 * <ul>
 *   <li>节点 = 终端 / 6 种单格机柜 / 数据接线柱（{@code unit_operations:data_connector}；
 *       方块 id 由 MC 侧翻译成 {@link Node}）；</li>
 *   <li>自动边 = 任意两节点 6 邻接（{@link #adjacent}）；</li>
 *   <li>手动边 = Links（接线器 ↔ 接线器，存我们的 SavedData，无向去重）；</li>
 *   <li>从终端出发 BFS（6 邻接 + Links）得到连通组件：
 *     恰好 1 台终端 → 组件内柜机归它；≥2 台终端 → 冲突（谁都不计）；0 台 → 未接入；</li>
 *   <li>每台柜机按坐标天然唯一（去重）；</li>
 *   <li>Links 校验：不连自己 / 双方都是接线器 / ≤32 格 / 每柱 ≤6 条 / 不重复 /
 *     合并后组件节点 ≤512。</li>
 * </ul>
 * <p>纯坐标类 {@link Pos} 不依赖 MC 的 {@code BlockPos}，离线自测可直接构造。
 */
public final class ComputerCableGraph {

    private ComputerCableGraph() {
    }

    /** 节点类型：终端。 */
    public static final int NODE_TERMINAL = 0;
    /** 节点类型：机柜。 */
    public static final int NODE_CABINET = 1;
    /** 节点类型：数据接线柱（{@code unit_operations:data_connector}）。 */
    public static final int NODE_CONNECTOR = 2;

    /** 组件归属：0 台终端 → 未接入（柜机不计）。 */
    public static final int OWNER_UNCONNECTED = 0;
    /** 组件归属：恰好 1 台终端 → 柜机归它。 */
    public static final int OWNER_OWNED = 1;
    /** 组件归属：≥2 台终端 → 冲突（谁都不计）。 */
    public static final int OWNER_CONFLICT = 2;

    /** 连线结果码。 */
    public static final int LINK_OK = 0;
    public static final int LINK_SELF = 1;
    public static final int LINK_NOT_CONNECTOR = 2;
    public static final int LINK_TOO_FAR = 3;
    public static final int LINK_DUPLICATE = 4;
    public static final int LINK_DEGREE_FULL = 5;
    public static final int LINK_COMPONENT_TOO_LARGE = 6;

    /** 纯坐标（与 MC BlockPos 解耦）。 */
    public record Pos(int x, int y, int z) {
        /** 6 邻接偏移之一（越界返回 null）。 */
        public Pos offset(int dx, int dy, int dz) {
            return new Pos(x + dx, y + dy, z + dz);
        }

        /** 曼哈顿距离（6 邻接 = 1）。 */
        public int manhattan(Pos o) {
            return Math.abs(x - o.x) + Math.abs(y - o.y) + Math.abs(z - o.z);
        }

        /** 欧氏距离平方。 */
        public long distSqr(Pos o) {
            long dx = (long) x - o.x;
            long dy = (long) y - o.y;
            long dz = (long) z - o.z;
            return dx * dx + dy * dy + dz * dz;
        }
    }

    /** 图节点：位置 + 类型 + 机柜角色（非机柜为 null）。 */
    public record Node(Pos pos, int type, ComputerCabinetRole role) {
        public static Node terminal(Pos p) {
            return new Node(p, NODE_TERMINAL, null);
        }

        public static Node cabinet(Pos p, ComputerCabinetRole role) {
            return new Node(p, NODE_CABINET, role);
        }

        public static Node connector(Pos p) {
            return new Node(p, NODE_CONNECTOR, null);
        }
    }

    /** 一条无向链接（构造时按位置字典序规范化两端）。 */
    public record Link(Pos a, Pos b) {
        public Link {
            if (compare(a, b) > 0) {
                Pos t = a;
                a = b;
                b = t;
            }
        }

        /** 是否包含某柱。 */
        public boolean touches(Pos p) {
            return a.equals(p) || b.equals(p);
        }

        /** 另一端（若 p 不在这条链接上返回 null）。 */
        public Pos other(Pos p) {
            if (a.equals(p)) {
                return b;
            }
            return b.equals(p) ? a : null;
        }
    }

    /** 连通组件汇总。 */
    public static final class Component {
        private final int owner; // OWNER_*
        private final List<Pos> terminals;
        private final List<Pos> connectors;
        private final List<Cabinets> cabinets;
        private final int links;
        private final int nodeCount;

        private Component(int owner, List<Pos> terminals, List<Pos> connectors,
                          List<Cabinets> cabinets, int links, int nodeCount) {
            this.owner = owner;
            this.terminals = Collections.unmodifiableList(terminals);
            this.connectors = Collections.unmodifiableList(connectors);
            this.cabinets = Collections.unmodifiableList(cabinets);
            this.links = links;
            this.nodeCount = nodeCount;
        }

        /** 归属码（{@link #OWNER_OWNED} 等）。 */
        public int owner() {
            return owner;
        }

        /** 组件内终端坐标（≥2 = 冲突）。 */
        public List<Pos> terminals() {
            return terminals;
        }

        /** 组件内接线器坐标。 */
        public List<Pos> connectors() {
            return connectors;
        }

        /** 组件内柜机（坐标 + 角色）。 */
        public List<Cabinets> cabinets() {
            return cabinets;
        }

        /** 组件内 Links 条数。 */
        public int links() {
            return links;
        }

        /** 组件节点总数（终端 + 柜机 + 接线柱）。 */
        public int nodeCount() {
            return nodeCount;
        }

        /** 某角色柜机数量（冲突 / 未接入时返回 0）。 */
        public int count(ComputerCabinetRole role) {
            if (owner != OWNER_OWNED) {
                return 0;
            }
            int n = 0;
            for (Cabinets c : cabinets) {
                if (c.role == role) {
                    n++;
                }
            }
            return n;
        }

        /** 某角色柜机坐标（冲突 / 未接入时为空）。 */
        public List<Pos> positionsOf(ComputerCabinetRole role) {
            if (owner != OWNER_OWNED) {
                return List.of();
            }
            List<Pos> out = new ArrayList<>();
            for (Cabinets c : cabinets) {
                if (c.role == role) {
                    out.add(c.pos);
                }
            }
            return out;
        }
    }

    /** 组件内的一台机柜。 */
    public record Cabinets(Pos pos, ComputerCabinetRole role) {
    }

    // ── 坐标比较 / 邻接 ─────────────────────────────────────────────────────

    /** 字典序比较 x → y → z。 */
    public static int compare(Pos a, Pos b) {
        if (a.x != b.x) {
            return Integer.compare(a.x, b.x);
        }
        if (a.y != b.y) {
            return Integer.compare(a.y, b.y);
        }
        return Integer.compare(a.z, b.z);
    }

    /** 6 邻接（曼哈顿距离 = 1）。 */
    public static boolean adjacent(Pos a, Pos b) {
        return a.manhattan(b) == 1;
    }

    /** 6 邻接偏移：{+x,-x,+y,-y,+z,-z}。 */
    public static final int[][] DIRS6 = {
            {1, 0, 0}, {-1, 0, 0}, {0, 1, 0}, {0, -1, 0}, {0, 0, 1}, {0, 0, -1}};

    // ── 建图 / 组件 ──────────────────────────────────────────────────────────

    /** 把链接集合展开成「柱 → 邻接对端集合」表。 */
    public static Map<Pos, List<Pos>> linkAdjacency(Set<Link> links) {
        Map<Pos, List<Pos>> adj = new HashMap<>();
        if (links != null) {
            for (Link l : links) {
                adj.computeIfAbsent(l.a(), k -> new ArrayList<>()).add(l.b());
                adj.computeIfAbsent(l.b(), k -> new ArrayList<>()).add(l.a());
            }
        }
        return adj;
    }

    /** 某接线柱已有链接数（度数）。 */
    public static int degree(Pos pos, Set<Link> links) {
        int n = 0;
        if (links != null) {
            for (Link l : links) {
                if (l.touches(pos)) {
                    n++;
                }
            }
        }
        return n;
    }

    /**
     * 从 {@code start}（通常是终端）出发做 BFS（6 邻接 + 接线器 Links），返回所在组件。
     * <p>{@code nodes}：节点坐标 → 节点；{@code links}：已存的链接集合（可空）。
     * 若 {@code start} 不在 {@code nodes} 里，返回未接入空组件。
     */
    public static Component componentFrom(Pos start, Map<Pos, Node> nodes, Set<Link> links) {
        if (start == null || nodes == null || !nodes.containsKey(start)) {
            return new Component(OWNER_UNCONNECTED, new ArrayList<>(), new ArrayList<>(),
                    new ArrayList<>(), 0, 0);
        }
        Map<Pos, List<Pos>> linkAdj = linkAdjacency(links);
        Set<Pos> visited = new HashSet<>();
        ArrayDeque<Pos> queue = new ArrayDeque<>();
        visited.add(start);
        queue.add(start);
        List<Pos> terminals = new ArrayList<>();
        List<Pos> connectors = new ArrayList<>();
        List<Cabinets> cabinets = new ArrayList<>();
        Set<Link> linksInComp = new HashSet<>();
        while (!queue.isEmpty()) {
            Pos cur = queue.poll();
            Node node = nodes.get(cur);
            if (node == null) {
                continue;
            }
            if (node.type == NODE_TERMINAL) {
                terminals.add(cur);
            } else if (node.type == NODE_CONNECTOR) {
                connectors.add(cur);
                for (Pos peer : linkAdj.getOrDefault(cur, List.of())) {
                    if (links != null) {
                        linksInComp.add(new Link(cur, peer));
                    }
                    if (!visited.contains(peer) && nodes.containsKey(peer)
                            && nodes.get(peer).type == NODE_CONNECTOR) {
                        visited.add(peer);
                        queue.add(peer);
                    }
                }
            } else if (node.type == NODE_CABINET && node.role != null) {
                cabinets.add(new Cabinets(cur, node.role));
            }
            for (int[] d : DIRS6) {
                Pos nb = cur.offset(d[0], d[1], d[2]);
                if (!visited.contains(nb) && nodes.containsKey(nb)) {
                    visited.add(nb);
                    queue.add(nb);
                }
            }
        }
        int owner = terminals.size() == 1 ? OWNER_OWNED
                : (terminals.size() >= 2 ? OWNER_CONFLICT : OWNER_UNCONNECTED);
        return new Component(owner, terminals, connectors, cabinets, linksInComp.size(),
                visited.size());
    }

    /** 只按 6 邻接（不跨 Links）从 {@code start} 出发的紧贴邻接簇节点数。 */
    public static int clusterSize(Pos start, Map<Pos, Node> nodes) {
        if (start == null || nodes == null || !nodes.containsKey(start)) {
            return 0;
        }
        Set<Pos> visited = new HashSet<>();
        ArrayDeque<Pos> queue = new ArrayDeque<>();
        visited.add(start);
        queue.add(start);
        while (!queue.isEmpty()) {
            Pos cur = queue.poll();
            for (int[] d : DIRS6) {
                Pos nb = cur.offset(d[0], d[1], d[2]);
                if (!visited.contains(nb) && nodes.containsKey(nb)) {
                    visited.add(nb);
                    queue.add(nb);
                }
            }
        }
        return visited.size();
    }

    /**
     * 校验一条新链接（同维度、两端接线器、≤32 格、不重复、每柱 &lt;6、合并后组件 ≤512）。
     *
     * @return {@link #LINK_OK} 或错误码
     */
    public static int checkLink(Pos a, Pos b, Map<Pos, Node> nodes, Set<Link> links) {
        if (a == null || b == null) {
            return LINK_NOT_CONNECTOR;
        }
        if (a.equals(b)) {
            return LINK_SELF;
        }
        if (!isConnector(a, nodes) || !isConnector(b, nodes)) {
            return LINK_NOT_CONNECTOR;
        }
        if (a.distSqr(b) > (long) ComputerNetworkRules.MAX_LINK_DISTANCE
                * ComputerNetworkRules.MAX_LINK_DISTANCE) {
            return LINK_TOO_FAR;
        }
        Link link = new Link(a, b);
        if (links != null && links.contains(link)) {
            return LINK_DUPLICATE;
        }
        if (degree(a, links) >= ComputerNetworkRules.MAX_LINKS_PER_CONNECTOR
                || degree(b, links) >= ComputerNetworkRules.MAX_LINKS_PER_CONNECTOR) {
            return LINK_DEGREE_FULL;
        }
        // 合并后组件节点数（同一组件不重复累加）
        Component ca = componentFrom(a, nodes, links);
        Component cb = componentFrom(b, nodes, links);
        boolean same = ca.terminals().contains(b) || ca.connectors().contains(b);
        int merged = same ? ca.nodeCount() : ca.nodeCount() + cb.nodeCount();
        // 两端自身已计入各自组件；同一组件时只算一次
        if (merged > ComputerNetworkRules.MAX_COMPONENT_NODES) {
            return LINK_COMPONENT_TOO_LARGE;
        }
        return LINK_OK;
    }

    private static boolean isConnector(Pos p, Map<Pos, Node> nodes) {
        Node n = nodes == null ? null : nodes.get(p);
        return n != null && n.type == NODE_CONNECTOR;
    }

    /** 方便测试：从节点列表建 Map（后写覆盖同坐标）。 */
    public static Map<Pos, Node> mapOf(Node... list) {
        Map<Pos, Node> m = new LinkedHashMap<>();
        if (list != null) {
            for (Node n : list) {
                if (n != null) {
                    m.put(n.pos(), n);
                }
            }
        }
        return m;
    }
}

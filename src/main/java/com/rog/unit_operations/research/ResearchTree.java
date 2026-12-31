/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.research;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParseException;
import com.google.gson.JsonParser;

import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * <b>研究科技树（整棵树，从 JSON 加载并校验）</b> —— 纯类（零 MC import ⇒ 离线自测可加载）。
 *
 * <h2>数据来自哪</h2>
 * 随模组打包的 {@code /data/unit_operations/research_tree.json}
 * （由 {@code 工具/gen_research_tree.py} 从 {@code 工具/research_tree_data.py} + 仓库实有配方生成）。
 * 本类在加载时<b>再校验一遍</b>（概念稿「ResearchTree · 加载校验」）：
 * <ul>
 *   <li>id 唯一且非空；根节点唯一，且只有根 {@code root=true}、无前置、零成本、零配方；</li>
 *   <li>前置必须存在、非自指；整体无环（DFS 三色）；</li>
 *   <li>每条解锁配方 id 全树<b>有且仅属于一个节点</b>（否则拒绝加载并点名冲突）；</li>
 *   <li>{@code console} 非空时必须在自己的 {@code recipes} 里；{@code machine} / {@code console} 同有同无；</li>
 *   <li>{@code pos.col} 必须等于最长前置链深度（列 = 深度）；同列 row 不重复；</li>
 *   <li>成本：非根节点 {@code cards / fe / seconds} 全为正，rank 在 1..6；</li>
 *   <li>阶段在 P0..P4；分支非空。</li>
 * </ul>
 * 校验失败抛 {@link IllegalArgumentException}（带节点 id / 配方 id），
 * <b>拒绝加载</b>而不是带着坏数据跑 —— 避免运行时死锁。
 */
public final class ResearchTree {

    /** 随模组打包的数据路径（{@code src/main/resources/data/unit_operations/research_tree.json}）。 */
    public static final String BUNDLED_RESOURCE = "/data/unit_operations/research_tree.json";

    /** 合法的阶段集合（与合成线路 P0–P4 阶梯一致）。 */
    public static final List<String> STAGES = List.of("P0", "P1", "P2", "P3", "P4");

    /** 合法的分支集合（预览页 7 条分支；2026-12-26 追加气体化工 gas）。 */
    public static final List<String> BRANCHES = List.of("root", "chem", "metal", "fab", "mask", "back", "gas");

    private final int version;
    private final String rootId;
    private final Map<String, ResearchNode> nodes;
    private final Map<String, Integer> depths;
    private final Map<String, String> recipeOwner;

    private ResearchTree(int version, String rootId, Map<String, ResearchNode> nodes,
                         Map<String, Integer> depths, Map<String, String> recipeOwner) {
        this.version = version;
        this.rootId = rootId;
        this.nodes = Collections.unmodifiableMap(nodes);
        this.depths = Collections.unmodifiableMap(depths);
        this.recipeOwner = Collections.unmodifiableMap(recipeOwner);
    }

    // ── 加载 ─────────────────────────────────────────────────────────────────

    /** 随模组打包的那棵树（懒加载一次；校验失败抛异常 ⇒ 调用方立刻暴露）。 */
    public static ResearchTree bundled() {
        return Bundled.TREE;
    }

    private static final class Bundled {
        static final ResearchTree TREE = loadBundled();

        private static ResearchTree loadBundled() {
            InputStream in = ResearchTree.class.getResourceAsStream(BUNDLED_RESOURCE);
            if (in == null) {
                throw new IllegalStateException("找不到随包的研究科技树资源：" + BUNDLED_RESOURCE);
            }
            try (InputStream stream = in;
                 Reader reader = new InputStreamReader(stream, StandardCharsets.UTF_8)) {
                return load(reader);
            } catch (IOException e) {
                throw new IllegalStateException("读取研究科技树失败：" + BUNDLED_RESOURCE, e);
            }
        }
    }

    /** 从 JSON 文本解析（离线自测 / 命令用）。 */
    public static ResearchTree parse(String json) {
        JsonElement el;
        try {
            el = JsonParser.parseString(json);
        } catch (JsonParseException e) {
            throw new IllegalArgumentException("研究科技树 JSON 解析失败：" + e.getMessage(), e);
        }
        if (el == null || !el.isJsonObject()) {
            throw new IllegalArgumentException("研究科技树 JSON 根必须是对象");
        }
        return fromJson(el.getAsJsonObject());
    }

    /** 从 Reader 解析。 */
    public static ResearchTree load(Reader reader) {
        JsonElement el;
        try {
            el = JsonParser.parseReader(reader);
        } catch (JsonParseException e) {
            throw new IllegalArgumentException("研究科技树 JSON 解析失败：" + e.getMessage(), e);
        }
        if (el == null || !el.isJsonObject()) {
            throw new IllegalArgumentException("研究科技树 JSON 根必须是对象");
        }
        return fromJson(el.getAsJsonObject());
    }

    private static ResearchTree fromJson(JsonObject obj) {
        int version = reqInt(obj, "version", "根");
        if (version != 1) {
            throw new IllegalArgumentException("不支持的研究科技树版本：" + version);
        }
        String rootId = reqString(obj, "root", "根");
        JsonArray arr = obj.getAsJsonArray("nodes");
        if (arr == null) {
            throw new IllegalArgumentException("研究科技树缺少 nodes 数组");
        }

        Map<String, ResearchNode> nodes = new LinkedHashMap<>();
        Map<String, String> recipeOwner = new LinkedHashMap<>();
        for (int i = 0; i < arr.size(); i++) {
            if (!arr.get(i).isJsonObject()) {
                throw new IllegalArgumentException("nodes[" + i + "] 不是对象");
            }
            ResearchNode node = parseNode(arr.get(i).getAsJsonObject(), i);
            if (nodes.containsKey(node.id())) {
                throw new IllegalArgumentException("研究节点 id 重复：" + node.id());
            }
            nodes.put(node.id(), node);
            for (String rid : node.recipes()) {
                String prev = recipeOwner.put(rid, node.id());
                if (prev != null) {
                    throw new IllegalArgumentException("配方重复归属：" + rid + "（" + prev + " 与 " + node.id() + "）");
                }
            }
        }
        if (!nodes.containsKey(rootId)) {
            throw new IllegalArgumentException("根节点不存在：" + rootId);
        }

        // 结构校验：前置存在 / 根的唯一性 / console 在 recipes 里 / 成本与阶段
        for (ResearchNode n : nodes.values()) {
            String ctx = "节点 " + n.id();
            if (n.title().isEmpty()) {
                throw new IllegalArgumentException(ctx + " 缺少 title");
            }
            if (!STAGES.contains(n.stage())) {
                throw new IllegalArgumentException(ctx + " 阶段非法：" + n.stage());
            }
            if (!BRANCHES.contains(n.branch())) {
                throw new IllegalArgumentException(ctx + " 分支非法：" + n.branch());
            }
            if (n.root() != n.id().equals(rootId)) {
                throw new IllegalArgumentException(ctx + " 的 root 标记与根节点不一致");
            }
            if (n.root()) {
                if (!n.prereq().isEmpty() || n.hasCost() || !n.recipes().isEmpty()
                        || n.machine() != null || n.console() != null) {
                    throw new IllegalArgumentException(ctx + "（根）必须无前置、零成本、零解锁配方");
                }
            } else {
                if (n.prereq().isEmpty()) {
                    throw new IllegalArgumentException(ctx + " 缺少前置（只有起点可以没有前置）");
                }
                if (n.rank() < 1 || n.rank() > 6) {
                    throw new IllegalArgumentException(ctx + " rank 必须在 1..6：" + n.rank());
                }
                if (n.cards() <= 0 || n.fe() <= 0 || n.seconds() <= 0) {
                    throw new IllegalArgumentException(ctx + " 成本必须全为正：cards=" + n.cards()
                            + " fe=" + n.fe() + " seconds=" + n.seconds());
                }
                if (n.recipes().isEmpty()) {
                    throw new IllegalArgumentException(ctx + " 没有解锁任何配方");
                }
                if ((n.machine() == null) != (n.console() == null)) {
                    throw new IllegalArgumentException(ctx + " 的 machine / console 必须同有同无");
                }
            }
            if (n.console() != null && !n.recipes().contains(n.console())) {
                throw new IllegalArgumentException(ctx + " 的 console 不在 recipes 里：" + n.console());
            }
            for (String p : n.prereq()) {
                if (p.equals(n.id())) {
                    throw new IllegalArgumentException(ctx + " 的前置指向自己");
                }
                if (!nodes.containsKey(p)) {
                    throw new IllegalArgumentException(ctx + " 的前置不存在：" + p);
                }
            }
        }

        // 环检测 + 深度（DFS 三色；父先于子）
        int[] color = new int[nodes.size()];
        Map<String, Integer> depth = new LinkedHashMap<>();
        List<String> order = new ArrayList<>();
        for (String id : nodes.keySet()) {
            if (color[indexOf(nodes, id)] == 0) {
                dfs(id, nodes, color, order, new ArrayList<>());
            }
        }
        for (String id : order) {
            ResearchNode n = nodes.get(id);
            int d = 0;
            for (String p : n.prereq()) {
                d = Math.max(d, depth.get(p) + 1);
            }
            depth.put(id, d);
        }

        // pos 校验：col == 深度；同列 row 不重复
        Set<String> slots = new HashSet<>();
        for (ResearchNode n : nodes.values()) {
            if (n.col() < 0 || n.col() != depth.get(n.id())) {
                throw new IllegalArgumentException("节点 " + n.id() + " 的 pos.col=" + n.col()
                        + " 与最长前置链深度 " + depth.get(n.id()) + " 不一致");
            }
            if (n.row() < 0 || !slots.add(n.col() + "," + n.row())) {
                throw new IllegalArgumentException("节点 " + n.id() + " 的坐标重复或非法：" + n.col() + "," + n.row());
            }
        }

        return new ResearchTree(version, rootId, nodes, depth, recipeOwner);
    }

    private static int indexOf(Map<String, ResearchNode> nodes, String id) {
        int i = 0;
        for (String k : nodes.keySet()) {
            if (k.equals(id)) {
                return i;
            }
            i++;
        }
        return -1;
    }

    private static void dfs(String id, Map<String, ResearchNode> nodes, int[] color,
                            List<String> order, List<String> stack) {
        int idx = indexOf(nodes, id);
        color[idx] = 1;
        stack.add(id);
        for (String p : nodes.get(id).prereq()) {
            int pi = indexOf(nodes, p);
            if (color[pi] == 1) {
                throw new IllegalArgumentException("研究前置存在环：" + String.join(" → ", stack) + " → " + p);
            }
            if (color[pi] == 0) {
                dfs(p, nodes, color, order, stack);
            }
        }
        stack.remove(stack.size() - 1);
        color[idx] = 2;
        order.add(id);
    }

    private static ResearchNode parseNode(JsonObject o, int index) {
        String id = reqString(o, "id", "nodes[" + index + "]");
        String ctx = "节点 " + id;
        JsonObject cost = reqObj(o, "cost", ctx);
        JsonObject unlock = reqObj(o, "unlock", ctx);
        JsonObject pos = reqObj(o, "pos", ctx);
        return new ResearchNode(
                id,
                optString(o, "title"),
                optString(o, "sub"),
                optString(o, "desc"),
                optString(o, "stage"),
                optString(o, "branch"),
                optInt(o, "rank", 0, ctx),
                optBool(o, "root", false),
                strList(o, "prereq", ctx),
                optInt(cost, "cards", 0, ctx + ".cost"),
                optInt(cost, "fe", 0, ctx + ".cost"),
                optInt(cost, "seconds", 0, ctx + ".cost"),
                optStringOrNull(cost, "item"),
                optStringOrNull(unlock, "machine"),
                optStringOrNull(unlock, "console"),
                strList(unlock, "recipes", ctx + ".unlock"),
                optInt(pos, "col", 0, ctx + ".pos"),
                optInt(pos, "row", 0, ctx + ".pos"),
                optString(o, "gate"));
    }

    private static String reqString(JsonObject o, String key, String ctx) {
        JsonElement e = o.get(key);
        if (e == null || !e.isJsonPrimitive() || !e.getAsJsonPrimitive().isString()
                || e.getAsString().isEmpty()) {
            throw new IllegalArgumentException(ctx + " 缺少字符串字段 " + key);
        }
        return e.getAsString();
    }

    private static String optString(JsonObject o, String key) {
        JsonElement e = o.get(key);
        return (e != null && e.isJsonPrimitive() && e.getAsJsonPrimitive().isString()) ? e.getAsString() : "";
    }

    private static String optStringOrNull(JsonObject o, String key) {
        JsonElement e = o.get(key);
        if (e == null || e.isJsonNull()) {
            return null;
        }
        if (!e.isJsonPrimitive() || !e.getAsJsonPrimitive().isString()) {
            throw new IllegalArgumentException("字段 " + key + " 必须是字符串或 null");
        }
        return e.getAsString();
    }

    private static int reqInt(JsonObject o, String key, String ctx) {
        JsonElement e = o.get(key);
        if (e == null || !e.isJsonPrimitive() || !e.getAsJsonPrimitive().isNumber()) {
            throw new IllegalArgumentException(ctx + " 缺少数值字段 " + key);
        }
        return e.getAsInt();
    }

    private static int optInt(JsonObject o, String key, int def, String ctx) {
        JsonElement e = o.get(key);
        if (e == null || e.isJsonNull()) {
            return def;
        }
        if (!e.isJsonPrimitive() || !e.getAsJsonPrimitive().isNumber()) {
            throw new IllegalArgumentException(ctx + " 的 " + key + " 必须是数值");
        }
        return e.getAsInt();
    }

    private static boolean optBool(JsonObject o, String key, boolean def) {
        JsonElement e = o.get(key);
        return (e != null && e.isJsonPrimitive() && e.getAsJsonPrimitive().isBoolean()) ? e.getAsBoolean() : def;
    }

    private static JsonObject reqObj(JsonObject o, String key, String ctx) {
        JsonElement e = o.get(key);
        if (e == null || !e.isJsonObject()) {
            throw new IllegalArgumentException(ctx + " 缺少对象字段 " + key);
        }
        return e.getAsJsonObject();
    }

    private static List<String> strList(JsonObject o, String key, String ctx) {
        JsonElement e = o.get(key);
        if (e == null || e.isJsonNull()) {
            return List.of();
        }
        if (!e.isJsonArray()) {
            throw new IllegalArgumentException(ctx + " 的 " + key + " 必须是数组");
        }
        JsonArray a = e.getAsJsonArray();
        List<String> out = new ArrayList<>(a.size());
        for (int i = 0; i < a.size(); i++) {
            JsonElement x = a.get(i);
            if (!x.isJsonPrimitive() || !x.getAsJsonPrimitive().isString() || x.getAsString().isEmpty()) {
                throw new IllegalArgumentException(ctx + " 的 " + key + "[" + i + "] 必须是非空字符串");
            }
            out.add(x.getAsString());
        }
        return out;
    }

    // ── 查询 ─────────────────────────────────────────────────────────────────

    /** 数据格式版本（当前 1）。 */
    public int version() {
        return version;
    }

    /** 根节点 id（{@code basic_computing}）。 */
    public String rootId() {
        return rootId;
    }

    /** 根节点。 */
    public ResearchNode root() {
        return nodes.get(rootId);
    }

    /** 全部节点（JSON 顺序，不可变）。 */
    public Map<String, ResearchNode> nodes() {
        return nodes;
    }

    /** 节点总数（含起点）。 */
    public int nodeCount() {
        return nodes.size();
    }

    /** 研究节点数（不含起点）。 */
    public int researchCount() {
        return nodes.size() - 1;
    }

    /** 按 id 取节点；不存在返回 {@code null}。 */
    public ResearchNode node(String id) {
        return id == null ? null : nodes.get(id);
    }

    /** 是否存在该节点。 */
    public boolean hasNode(String id) {
        return id != null && nodes.containsKey(id);
    }

    /** 最长前置链深度（根 = 0；未知节点 -1）。 */
    public int depthOf(String id) {
        Integer d = depths.get(id);
        return d == null ? -1 : d;
    }

    /** 配方 → 归属节点 id（不受门禁的配方返回 {@code null}）。 */
    public String ownerOf(String recipeId) {
        return recipeId == null ? null : recipeOwner.get(recipeId);
    }

    /** 全部受门禁配方 id（不可变）。 */
    public Set<String> gatedRecipeIds() {
        return Collections.unmodifiableSet(new LinkedHashSet<>(recipeOwner.keySet()));
    }

    /** 受门禁配方总数。 */
    public int gatedRecipeCount() {
        return recipeOwner.size();
    }

    /** 某节点缺哪些前置（已完成的集合里没有的；顺序按节点的 prereq）。 */
    public List<String> missingPrereqs(Collection<String> done, String nodeId) {
        ResearchNode n = node(nodeId);
        if (n == null) {
            return List.of();
        }
        List<String> out = new ArrayList<>();
        for (String p : n.prereq()) {
            if (!done.contains(p)) {
                out.add(p);
            }
        }
        return out;
    }

    /** 前置是否全部完成（起点恒为真）。 */
    public boolean prereqSatisfied(Collection<String> done, String nodeId) {
        ResearchNode n = node(nodeId);
        return n != null && missingPrereqs(done, nodeId).isEmpty();
    }

    /** 当前可研究的节点 id 列表（未完成、未在队列里由调用方过滤、前置全部完成；JSON 顺序）。 */
    public List<String> readyNodes(Collection<String> done) {
        List<String> out = new ArrayList<>();
        for (ResearchNode n : nodes.values()) {
            if (!n.root() && !done.contains(n.id()) && prereqSatisfied(done, n.id())) {
                out.add(n.id());
            }
        }
        return out;
    }

    /**
     * 到某节点的最长前置链（根 → … → 该节点；只用于 JEI「高亮前置链」与命令输出）。
     * <p>同级取 {@code prereq} 列表里靠前的那个（确定性）；未知节点返回空表。
     */
    public List<String> longestChain(String nodeId) {
        if (!hasNode(nodeId)) {
            return List.of();
        }
        List<String> chain = new ArrayList<>();
        String cur = nodeId;
        chain.add(cur);
        while (true) {
            ResearchNode n = nodes.get(cur);
            if (n.prereq().isEmpty()) {
                break;
            }
            String best = null;
            int bestDepth = -1;
            for (String p : n.prereq()) {
                int d = depths.get(p);
                if (d > bestDepth) {
                    bestDepth = d;
                    best = p;
                }
            }
            cur = best;
            chain.add(cur);
        }
        Collections.reverse(chain);
        return chain;
    }

    /**
     * 内部用：把一个节点加进已完成集合之前的合法性（其实不需要 —— 命令只认存在的 id）。
     * 保留给调用方做「命令里的节点名补全」。
     */
    public List<String> nodeIds() {
        return List.copyOf(nodes.keySet());
    }
}

/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.research;

import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;

/**
 * <b>世界共享的研究进度（持久状态）</b> —— 纯类（零 MC import ⇒ 离线自测可加载）。
 *
 * <h2>存什么</h2>
 * <ul>
 *   <li>{@code done}：已完成节点集合（新世界 = 只有起点 {@code basic_computing}）；</li>
 *   <li>{@code queue}：研究队列（队首 = 进行中任务；每个任务带 {@code progress 0..1}、
 *       {@code paid}「卡已扣」标记）。</li>
 * </ul>
 * <p>🔴 <b>不存</b>：空白卡 / 废卡 / 纸 / FE / 温度 / CPU 负载 —— 那些是主机方块的
 * 瞬时缓冲（见 {@link ResearchMachine}），世界存档里只留「研发进度」这一份真值
 * （概念稿口径：ResearchState 世界共享，FE 与卡槽在机器里）。
 *
 * <p>{@link Task} 的 {@code phase}（WAITING / RUNNING / PAUSED）与 {@code fault}
 * 是<b>瞬时</b>字段：每次 tick 由 {@link ResearchMachine} 重算，不落盘、不参与
 * {@link Snapshot}（省得存一份可能和机器状态打架的「上次停机原因」）。
 *
 * <p>MC 侧持久化：{@code ResearchSavedData}（SavedData）把 {@link Snapshot} 写成 NBT。
 */
public final class ResearchState {

    /** 队首任务的瞬时相位。 */
    public enum Phase {
        /** 等待启动（还没轮到 / 刚入队）。 */
        WAITING,
        /** 正在推进。 */
        RUNNING,
        /** 停机（fault 非空：缺卡 / 缺电 / 过热）。 */
        PAUSED
    }

    /** 入队校验结果。 */
    public enum EnqueueResult {
        /** 已入队。 */
        OK,
        /** 未知节点 id。 */
        UNKNOWN_NODE,
        /** 该节点已完成。 */
        ALREADY_DONE,
        /** 已在队列里。 */
        ALREADY_QUEUED,
        /** 前置未完成（故障码「前置未完成」）。 */
        MISSING_PREREQ,
        /** 队列满（故障码「队列满」）。 */
        QUEUE_FULL
    }

    /** 队列里的一项研究任务。 */
    public static final class Task {
        private final String nodeId;
        private double progress;
        private boolean paid;
        private Phase phase = Phase.WAITING;
        private String fault = "";

        Task(String nodeId, double progress, boolean paid) {
            this.nodeId = nodeId;
            this.progress = clamp01(progress);
            this.paid = paid;
        }

        private static double clamp01(double v) {
            if (Double.isNaN(v)) {
                return 0.0;
            }
            return Math.max(0.0, Math.min(1.0, v));
        }

        /** 节点 id。 */
        public String nodeId() {
            return nodeId;
        }

        /** 进度 0..1。 */
        public double progress() {
            return progress;
        }

        /** 空白卡是否已扣（停机恢复不重复扣）。 */
        public boolean paid() {
            return paid;
        }

        /** 瞬时相位。 */
        public Phase phase() {
            return phase;
        }

        /** 瞬时停机原因（空串 = 无）。 */
        public String fault() {
            return fault;
        }

        void progress(double v) {
            this.progress = clamp01(v);
        }

        void paid(boolean v) {
            this.paid = v;
        }

        void phase(Phase v) {
            this.phase = v == null ? Phase.WAITING : v;
        }

        void fault(String v) {
            this.fault = v == null ? "" : v;
        }
    }

    /** 一个任务的持久快照（只含落盘字段）。 */
    public record TaskSnap(String nodeId, double progress, boolean paid) {
    }

    /** 整份进度的持久快照。 */
    public record Snapshot(List<String> done, List<TaskSnap> queue) {
        public Snapshot {
            done = done == null ? List.of() : List.copyOf(done);
            queue = queue == null ? List.of() : List.copyOf(queue);
        }
    }

    private final LinkedHashSet<String> done = new LinkedHashSet<>();
    private final List<Task> queue = new ArrayList<>();

    /** 新世界：只有起点自动完成。 */
    public ResearchState(ResearchTree tree) {
        done.add(tree.rootId());
    }

    private ResearchState() {
    }

    // ── 已完成集合 ──────────────────────────────────────────────────────────

    /** 已完成节点集合（只读视图）。 */
    public Set<String> done() {
        return Collections.unmodifiableSet(done);
    }

    /** 该节点是否已完成。 */
    public boolean isDone(String nodeId) {
        return done.contains(nodeId);
    }

    /** 已完成节点数（含起点）。 */
    public int doneCount() {
        return done.size();
    }

    /** 已完成的研究节点数（不含起点）。 */
    public int researchDoneCount() {
        return Math.max(0, done.size() - 1);
    }

    /** 标记完成（命令 / 引擎完成时用）。 */
    public void markDone(String nodeId) {
        if (nodeId != null) {
            done.add(nodeId);
        }
    }

    /**
     * <b>解锁整棵科技树</b>（创造模式 + 作弊世界登录自动解锁 / 离线自测用）—— 纯逻辑，原地修改。
     *
     * <p>把 {@link ResearchTree#nodeIds()} 里的全部节点加入已完成集合，并清空研究队列
     * （包括已扣卡的队首任务：创造/作弊测试世界直接作废，不返还空白卡 / 废卡）。
     * <b>不替换</b> {@link ResearchState} 实例本身 —— 终端 BE 持有同一个引用，
     * 因此解锁后它们下一 tick 立刻看到全完成 / 空队列，不需要重建状态。
     *
     * <p>不改门禁 / 命令 / 研究树数据；只动本状态的 {@code done} 与 {@code queue}。
     * {@link #reset(ResearchTree)} 后再次调用仍会全解锁（是否再次自动解锁由调用方按登录条件决定）。
     *
     * @param tree 研究树（{@code null} 安全返回 0）
     * @return 本次<b>新</b>标记完成的节点数；新世界（仅根已完成）= {@code tree.researchCount()}；
     *         若所有节点本来已完成则返回 0（幂等 —— 调用方据此跳过 setDirty / 广播 / 提示）
     */
    public int unlockAll(ResearchTree tree) {
        if (tree == null) {
            return 0;
        }
        int newlyDone = 0;
        for (String id : tree.nodeIds()) {
            if (done.add(id)) {
                newlyDone++;
            }
        }
        clearQueue();
        return newlyDone;
    }

    // ── 队列 ────────────────────────────────────────────────────────────────

    /** 队列只读视图（队首 = 进行中）。 */
    public List<Task> queue() {
        return Collections.unmodifiableList(queue);
    }

    /** 队列长度。 */
    public int queueSize() {
        return queue.size();
    }

    /** 队首任务；空队列返回 {@code null}。 */
    public Task head() {
        return queue.isEmpty() ? null : queue.get(0);
    }

    /** 某节点在队列里的下标；不在返回 -1。 */
    public int queuedIndex(String nodeId) {
        for (int i = 0; i < queue.size(); i++) {
            if (queue.get(i).nodeId.equals(nodeId)) {
                return i;
            }
        }
        return -1;
    }

    /** 按 id 取队列任务；不在返回 {@code null}。 */
    public Task taskOf(String nodeId) {
        int i = queuedIndex(nodeId);
        return i < 0 ? null : queue.get(i);
    }

    /**
     * 入队校验 + 入队（与预览页「加入研究队列」同口径）。
     *
     * @param tree  研究树
     * @param nodeId 节点 id
     * @param slots 当前队列槽位（{@link ResearchTuning#queueSlots(int)}）
     * @return 校验结果；{@link EnqueueResult#OK} 时任务已追加在队尾
     */
    public EnqueueResult enqueue(ResearchTree tree, String nodeId, int slots) {
        if (!tree.hasNode(nodeId)) {
            return EnqueueResult.UNKNOWN_NODE;
        }
        if (done.contains(nodeId)) {
            return EnqueueResult.ALREADY_DONE;
        }
        if (queuedIndex(nodeId) >= 0) {
            return EnqueueResult.ALREADY_QUEUED;
        }
        if (!tree.missingPrereqs(done, nodeId).isEmpty()) {
            return EnqueueResult.MISSING_PREREQ;
        }
        if (queue.size() >= Math.max(ResearchTuning.SLOTS_MIN, slots)) {
            return EnqueueResult.QUEUE_FULL;
        }
        queue.add(new Task(nodeId, 0.0, false));
        return EnqueueResult.OK;
    }

    /** 把队首任务挪出队列（完成 / 重置时用；包内可见）。 */
    Task popHead() {
        return queue.isEmpty() ? null : queue.remove(0);
    }

    /**
     * 移出队列里的非队首、未扣卡任务（界面「移出队列」）。
     *
     * @return 是否移除成功（队首 / 已扣卡 / 不存在 → false）
     */
    public boolean removeQueued(String nodeId) {
        int i = queuedIndex(nodeId);
        if (i <= 0 || queue.get(i).paid) {
            return false;
        }
        queue.remove(i);
        return true;
    }

    /**
     * 强制移出队列里的某节点（不论位置、不论是否已扣卡）—— 命令直接解锁后用。
     *
     * @return 是否移除成功
     */
    public boolean forceRemoveQueued(String nodeId) {
        int i = queuedIndex(nodeId);
        if (i < 0) {
            return false;
        }
        queue.remove(i);
        return true;
    }

    /** 清空队列（重置 / 命令用）。 */
    public void clearQueue() {
        queue.clear();
    }

    // ── 状态查询 ────────────────────────────────────────────────────────────

    /**
     * 节点状态（与预览页颜色一致）：{@code done / doing / queued / ready / locked}；
     * 未知 id 返回 {@code unknown}。
     * <p>{@code doing} = 在队首（含停机暂停）；{@code queued} = 队尾等待。
     */
    public String nodeState(ResearchTree tree, String nodeId) {
        if (!tree.hasNode(nodeId)) {
            return "unknown";
        }
        if (done.contains(nodeId)) {
            return "done";
        }
        int i = queuedIndex(nodeId);
        if (i == 0) {
            return "doing";
        }
        if (i > 0) {
            return "queued";
        }
        return tree.missingPrereqs(done, nodeId).isEmpty() ? "ready" : "locked";
    }

    // ── 持久化（快照 / 恢复） ───────────────────────────────────────────────

    /** 导出持久快照（done + 队列的 id / 进度 / 扣卡标记；不含瞬时相位与故障）。 */
    public Snapshot snapshot() {
        List<TaskSnap> q = new ArrayList<>(queue.size());
        for (Task t : queue) {
            q.add(new TaskSnap(t.nodeId, t.progress, t.paid));
        }
        return new Snapshot(new ArrayList<>(done), q);
    }

    /**
     * 从快照恢复（存档读回 / 自测往返）。坏数据宽容：未知节点 id 过滤掉，
     * 进度夹到 0..1，重复队列项丢弃；根节点保证在 done 里。
     */
    public static ResearchState restore(ResearchTree tree, Snapshot snap) {
        ResearchState s = new ResearchState();
        s.done.add(tree.rootId());
        if (snap != null) {
            for (String id : snap.done()) {
                if (tree.hasNode(id)) {
                    s.done.add(id);
                }
            }
            for (TaskSnap ts : snap.queue()) {
                if (!tree.hasNode(ts.nodeId()) || s.done.contains(ts.nodeId())
                        || s.queuedIndex(ts.nodeId()) >= 0) {
                    continue;
                }
                s.queue.add(new Task(ts.nodeId(), ts.progress(), ts.paid()));
            }
        }
        return s;
    }

    /** 重置：回到新世界状态（只留起点，清空队列）。 */
    public void reset(ResearchTree tree) {
        done.clear();
        done.add(tree.rootId());
        queue.clear();
    }
}

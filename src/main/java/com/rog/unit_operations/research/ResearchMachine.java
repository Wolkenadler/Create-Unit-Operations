/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.research;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * <b>晶体管主机 + 研究终端的运转核心（纯类）</b> —— 零 MC import ⇒ 离线自测可加载。
 *
 * <h2>一个 tick 做什么（与预览页「终端仿真」逐条同口径）</h2>
 * <ol>
 *   <li>外部供电（{@code power=true}）按 {@link ResearchTuning#POWER_RATE} FE/s 回充缓冲（上限 = 电源柜）；</li>
 *   <li>温度 / CPU 负载向目标值平滑（每 tick 逼近 {@code min(1, dt × 0.9)}）；</li>
 *   <li>队首任务：
 *     <ul>
 *       <li>未在运行 → 依次查 过热 → 缺电 → 缺卡；都过则（若未扣卡）扣空白卡并开始 / 继续；</li>
 *       <li>运行中 → 过热停机；按有效时长推进进度并<b>按进度线性扣 FE</b>；</li>
 *       <li>进度满 → 写已完成集合、吐等量废卡、弹出队首、记录「新可研究」。</li>
 *     </ul>
 *   </li>
 * </ol>
 *
 * <h2>五种故障码</h2>
 * 缺卡 / 缺电 / 过热 是<b>队首任务</b>的停机原因（{@link #FAULT_NO_CARD} 等，写在
 * {@link ResearchState.Task#fault()}）；前置未完成 / 队列满 是<b>入队校验</b>的结果
 * （{@link ResearchState.EnqueueResult#MISSING_PREREQ} / {@link ResearchState.EnqueueResult#QUEUE_FULL}）。
 *
 * <h2>这个类在世界里挂在哪</h2>
 * 纯类本身不落盘、不碰方块。世界共享的持久进度是 {@link ResearchState}
 * （由 MC 侧 {@code ResearchSavedData} 存）；空白卡 / 废卡 / FE / 温度 / 负载是主机方块的
 * 瞬时缓冲（2026-12-26 这批只实装纯核心 + 门禁；终端方块 / GUI 在下一批接它）。
 */
public final class ResearchMachine {

    /** 故障码：缺卡（队首要点研究，空白卡不足）。 */
    public static final String FAULT_NO_CARD = "缺卡";
    /** 故障码：缺电（FE 缓冲空、外部供电关）。 */
    public static final String FAULT_NO_POWER = "缺电";
    /** 故障码：过热（运行温度 > 散热上限）。 */
    public static final String FAULT_OVERHEAT = "过热";
    /** 故障码：前置未完成（入队校验）。 */
    public static final String FAULT_PREREQ = "前置未完成";
    /** 故障码：队列满（入队校验）。 */
    public static final String FAULT_QUEUE_FULL = "队列满";

    /** 「开始 / 继续」判定：进度为 0 视为开始。 */
    private static final double COMPLETE_EPS = 0.999999;

    private final ResearchTree tree;
    private final ResearchState state;

    // 主机模块（列数）
    private int cpu = ResearchTuning.DEFAULT_CPU;
    private int storage = ResearchTuning.DEFAULT_STORAGE;
    private int psu = ResearchTuning.DEFAULT_PSU;
    private int fans = ResearchTuning.DEFAULT_FANS;
    /** 磁带列数（0..8；程序带预读：每列速度额外 +10%，与 CPU 倍率相乘）。 */
    private int tape = ResearchTuning.DEFAULT_TAPE;

    // 瞬时缓冲
    private int cards = ResearchTuning.INITIAL_CARDS;
    private int spent;
    private int paper;
    private double fe = ResearchTuning.INITIAL_FE;
    private double temp = ResearchTuning.TEMP_IDLE;
    private double load = ResearchTuning.LOAD_IDLE;
    private boolean power = true;

    /**
     * 网络模式额外速度倍率（v6 W 供电倍率 × 维护预警倍率；旧模式由维护预警倍率写入；
     * 默认 1.0 保持仿真器 / 旧测试行为不变）。有效时长 = 基准 ÷ (CPU×磁带倍率 × speedFactor)。
     */
    private double speedFactor = 1.0;
    /** 上一 tick 实际推进的研究秒数（0 = 未推进；维护磨损只在 &gt;0 时发生）。 */
    private double lastAdvanceSeconds;

    /**
     * 木质研究桌模式（2026-12-28）：CPU / 存储 / 电源 / 风扇 / 磁带列全 0、免 FE、免过热。
     * <p>🔴 {@code cpu=0} 时 {@code targetTemperature(rank, 0)} = 40 + 3×rank（rank6 = 58 °C）
     * 高于 {@code heatCapacity(0) = 55 °C} —— 桌面模式必须跳过过热 / 缺电检查与温度平滑，
     * 否则会误判过热。停机条件只剩「缺卡」（由玩家背包同步进 cards 缓冲）。
     */
    private boolean deskMode;

    private final List<String> events = new ArrayList<>();

    /** 新世界状态（{@link ResearchState} 只含起点）。 */
    public ResearchMachine(ResearchTree tree) {
        this(tree, new ResearchState(tree));
    }

    /** 接上已有的世界共享进度（存档读回 / 终端方块接 SavedData）。 */
    public ResearchMachine(ResearchTree tree, ResearchState state) {
        if (tree == null || state == null) {
            throw new IllegalArgumentException("tree / state 不能为 null");
        }
        this.tree = tree;
        this.state = state;
    }

    // ── 只读访问 ────────────────────────────────────────────────────────────

    /** 研究树。 */
    public ResearchTree tree() {
        return tree;
    }

    /** 世界共享进度。 */
    public ResearchState state() {
        return state;
    }

    /** CPU 柜列数。 */
    public int cpu() {
        return cpu;
    }

    /** 存储柜列数。 */
    public int storage() {
        return storage;
    }

    /** 电源柜列数。 */
    public int psu() {
        return psu;
    }

    /** 冷却风扇列数。 */
    public int fans() {
        return fans;
    }

    /** 磁带机扩展列数（0..8）。 */
    public int tape() {
        return tape;
    }

    /** 卡槽里的空白卡张数。 */
    public int cards() {
        return cards;
    }

    /** 累计吐出的废卡张数。 */
    public int spent() {
        return spent;
    }

    /** 累计回收出的纸张数（4 废卡 → 1 纸）。 */
    public int paper() {
        return paper;
    }

    /** FE 缓冲（0..feCapacity）。 */
    public double fe() {
        return fe;
    }

    /** 当前温度（°C）。 */
    public double temp() {
        return temp;
    }

    /** 当前 CPU 负载（%）。 */
    public double load() {
        return load;
    }

    /** 是否木质研究桌模式（免 FE / 免过热 / 0 列主机 / 1 槽队列 / ×0.50）。 */
    public boolean isDeskMode() {
        return deskMode;
    }

    /** 外部供电开关（开 = 按 POWER_RATE 回充缓冲）。 */
    public boolean power() {
        return power;
    }

    /**
     * 额外速度倍率（0..2）：网络模式 = 供电倍率 × 维护预警倍率；旧模式 = 维护预警倍率。
     * 设为 0 时研究不推进（但仍做温度/负载平滑）。
     */
    public void setSpeedFactor(double factor) {
        if (Double.isNaN(factor) || factor < 0.0) {
            this.speedFactor = 0.0;
        } else {
            this.speedFactor = Math.min(2.0, factor);
        }
    }

    /** 当前额外速度倍率。 */
    public double speedFactor() {
        return speedFactor;
    }

    /** 上一 tick 实际推进的研究秒数（维护磨损判定用）。 */
    public double lastAdvanceSeconds() {
        return lastAdvanceSeconds;
    }

    /** 含额外倍率的有效研究时长（秒）。 */
    private double effectiveSeconds(int baseSeconds, int cpu, int tape) {
        if (speedFactor <= 0.0) {
            return Double.POSITIVE_INFINITY;
        }
        return ResearchTuning.effectiveSeconds(baseSeconds, cpu, tape) / speedFactor;
    }

    /** 当前研究速度倍率（CPU 倍率 × 磁带机程序带预读倍率）。 */
    public double speedMultiplier() {
        return ResearchTuning.combinedSpeedMultiplier(cpu, tape);
    }

    /** 磁带机程序带预读倍率（1.00..1.80）。 */
    public double tapeSpeedMultiplier() {
        return ResearchTuning.tapeSpeedMultiplier(tape);
    }

    /** 当前队列槽位。 */
    public int queueSlots() {
        return ResearchTuning.queueSlots(storage);
    }

    /** 当前 FE 缓冲上限。 */
    public long feCapacity() {
        return ResearchTuning.feCapacity(psu);
    }

    /** 当前散热上限（°C）。 */
    public int heatCapacity() {
        return ResearchTuning.heatCapacity(fans);
    }

    /** 事件日志（只读视图；最新在末尾）。 */
    public List<String> events() {
        return Collections.unmodifiableList(events);
    }

    /** 取走并清空事件日志（方块 / 命令消费通知用）。 */
    public List<String> drainEvents() {
        List<String> out = new ArrayList<>(events);
        events.clear();
        return out;
    }

    /** 节点状态：{@code done / doing / queued / ready / locked}（见 {@link ResearchState#nodeState}）。 */
    public String stateOf(String nodeId) {
        return state.nodeState(tree, nodeId);
    }

    // ── 设置 ────────────────────────────────────────────────────────────────

    /** 设置主机模块列数（越界夹到规格上限）。 */
    public void setHost(int cpu, int storage, int psu, int fans) {
        this.cpu = clamp(cpu, 0, ResearchTuning.MAX_CPU);
        this.storage = clamp(storage, 0, ResearchTuning.MAX_STORAGE);
        this.psu = clamp(psu, 0, ResearchTuning.MAX_PSU);
        this.fans = clamp(fans, 0, ResearchTuning.MAX_FANS);
        long cap = feCapacity();
        if (fe > cap) {
            fe = cap;
        }
    }

    /**
     * <b>终端 BE 专用</b>：设置主机列数并直接指定「有没有免费外部供电」（不写事件日志）。
     *
     * <p>真实机器里 {@code externalPower = false} —— 引擎不再凭空回充 FE，
     * FE 只能经 {@code receiveFe(...)} 从 FE 口送进来（断电就「缺电」停机）。
     *
     * @param cpu            CPU 柜列数
     * @param storage        存储柜列数
     * @param psu            电源柜列数
     * @param fans           冷却风扇组数
     * @param externalPower  是否启用仿真器的免费外部供电（游戏里恒 false）
     */
    public void configureForHost(int cpu, int storage, int psu, int fans, boolean externalPower) {
        configureForHost(cpu, storage, psu, fans, 0, externalPower);
    }

    /**
     * <b>终端 BE 专用</b>：设置主机列数（含磁带机扩展列）并指定有没有免费外部供电。
     *
     * @param cpu           CPU 柜列数
     * @param storage       存储柜列数
     * @param psu           电源柜列数
     * @param fans          冷却风扇组数
     * @param tape          磁带列数（0..8；程序带预读，每列速度额外 +10%）
     * @param externalPower 是否启用仿真器的免费外部供电（游戏里恒 false）
     */
    public void configureForHost(int cpu, int storage, int psu, int fans, int tape,
                                 boolean externalPower) {
        this.cpu = clamp(cpu, 0, ResearchTuning.MAX_CPU);
        this.storage = clamp(storage, 0, ResearchTuning.MAX_STORAGE);
        this.psu = clamp(psu, 0, ResearchTuning.MAX_PSU);
        this.fans = clamp(fans, 0, ResearchTuning.MAX_FANS);
        this.tape = clamp(tape, 0, ResearchTuning.MAX_TAPE);
        this.power = externalPower;
        this.deskMode = false;
        long cap = feCapacity();
        if (fe > cap) {
            fe = cap;
        }
    }

    /**
     * <b>木质研究桌专用</b>：桌面模式配置 —— 全部主机列 0（×0.50 / 1 槽 / 无 FE 上限语义），
     * 外部供电关、FE 清 0、温度恒 40 °C、负载恒 8%。tick 会跳过供电 / 温度平滑 / 过热 / 缺电。
     */
    public void configureForDesk() {
        this.cpu = 0;
        this.storage = 0;
        this.psu = 0;
        this.fans = 0;
        this.tape = 0;
        this.power = false;
        this.deskMode = true;
        this.fe = 0.0;
        this.temp = ResearchTuning.TEMP_IDLE;
        this.load = ResearchTuning.LOAD_IDLE;
        this.speedFactor = 1.0;
    }

    /**
     * <b>终端 BE 专用</b>：用控制器内部清单的张数覆盖卡片缓冲（只夹 0..64，不写日志）。
     * <p>每 tick tick 前调：清单 0 号格 = 空白卡、1 号格 = 废卡；tick 后把差值写回清单。
     */
    public void syncBuffers(int cards, int spent) {
        this.cards = clamp(cards, 0, ResearchTuning.CARD_STACK);
        this.spent = clamp(spent, 0, ResearchTuning.CARD_STACK);
    }

    /**
     * <b>终端 BE 专用</b>：恢复瞬时缓冲（读档 / SavedData 对象被重置命令替换后重建引擎用；不写日志）。
     */
    public void restoreBuffers(int cards, int spent, int paper, double fe, double temp, double load) {
        this.cards = clamp(cards, 0, ResearchTuning.CARD_STACK);
        this.spent = clamp(spent, 0, ResearchTuning.CARD_STACK);
        this.paper = Math.max(0, paper);
        long cap = feCapacity();
        this.fe = Math.max(0.0, Math.min((double) cap, fe));
        this.temp = Math.max(-50.0, temp);
        this.load = Math.max(0.0, Math.min(100.0, load));
    }

    /** 外部供电开关。 */
    public void setPower(boolean on) {
        this.power = on;
        log(on ? "外部供电：开（+" + (long) ResearchTuning.POWER_RATE + " FE/s）"
                : "外部供电：关（缓冲耗尽后将缺电停机）");
    }

    /** 额外接收 FE（端子方块从 FE 口灌进来；不超过缓冲上限）。返回实际接收量。 */
    public double receiveFe(double amount) {
        if (!(amount > 0)) {
            return 0.0;
        }
        double cap = feCapacity();
        double got = Math.min(amount, Math.max(0.0, cap - fe));
        fe += got;
        return got;
    }

    private static int clamp(int v, int lo, int hi) {
        return Math.max(lo, Math.min(hi, v));
    }

    // ── 程序卡 / FE ─────────────────────────────────────────────────────────

    /** 投入空白卡（夹到 64 张上限）。返回实际投入张数。 */
    public int addCards(int n) {
        if (n <= 0) {
            return 0;
        }
        int before = cards;
        cards = Math.min(ResearchTuning.CARD_STACK, cards + n);
        int got = cards - before;
        if (got > 0) {
            log("投入空白打孔卡 +" + got + "（现有 " + cards + " / " + ResearchTuning.CARD_STACK + "）");
        }
        return got;
    }

    /**
     * 废卡回收：4 张废卡 → 1 张纸。
     *
     * @return 是否成功（废卡不足 4 张返回 false，不扣）
     */
    public boolean recycleSpent() {
        if (spent < ResearchTuning.SPENT_PER_PAPER) {
            return false;
        }
        spent -= ResearchTuning.SPENT_PER_PAPER;
        paper += 1;
        log("废卡回收：" + ResearchTuning.SPENT_PER_PAPER + " 张 spent_punch_card → 1 张纸（累计回收 " + paper + " 张）");
        return true;
    }

    // ── 队列操作 ────────────────────────────────────────────────────────────

    /**
     * 加入研究队列（与预览页同一套校验）：未知节点 / 已完成 / 已在队列 /
     * 前置未完成 / 队列满 都拒绝并返回原因。
     */
    public ResearchState.EnqueueResult enqueue(String nodeId) {
        ResearchState.EnqueueResult r = state.enqueue(tree, nodeId, queueSlots());
        if (r == ResearchState.EnqueueResult.OK) {
            ResearchNode n = tree.node(nodeId);
            log("加入队列：" + n.title() + "（卡 " + n.cards() + " · FE " + n.fe()
                    + " · 基准 " + n.seconds() + " s）");
        }
        return r;
    }

    /** 移出队列里的非队首、未扣卡任务。 */
    public boolean removeQueued(String nodeId) {
        boolean ok = state.removeQueued(nodeId);
        if (ok) {
            log("移出队列：" + tree.node(nodeId).title());
        }
        return ok;
    }

    /** 重置：回到新世界状态（只留起点、清空队列与全部瞬时缓冲、主机模块回默认）。 */
    public void reset() {
        state.reset(tree);
        cpu = ResearchTuning.DEFAULT_CPU;
        storage = ResearchTuning.DEFAULT_STORAGE;
        psu = ResearchTuning.DEFAULT_PSU;
        fans = ResearchTuning.DEFAULT_FANS;
        tape = ResearchTuning.DEFAULT_TAPE;
        cards = ResearchTuning.INITIAL_CARDS;
        spent = 0;
        paper = 0;
        fe = ResearchTuning.INITIAL_FE;
        temp = ResearchTuning.TEMP_IDLE;
        load = ResearchTuning.LOAD_IDLE;
        power = true;
        events.clear();
        log("重置：研发进度回到起点（世界共享进度清空）");
    }

    // ── 推进 ────────────────────────────────────────────────────────────────

    /**
     * 推进一个时间步。
     *
     * @param dt 模拟秒数（调用方按仿真倍速乘过；{@code <= 0} 或 NaN 直接返回）
     */
    public void tick(double dt) {
        lastAdvanceSeconds = 0.0;
        if (!(dt > 0)) {
            return;
        }
        // 1) 外部供电回充缓冲（不超过上限；桌面模式免电，不充）
        long capLong = feCapacity();
        double cap = capLong;
        if (!deskMode && power) {
            fe = Math.min(cap, fe + ResearchTuning.POWER_RATE * dt);
        }
        if (fe > cap) {
            fe = cap;
        }

        // 2) 温度 / 负载向目标平滑（桌面模式恒 40 °C / 8%，跳过温升目标）
        ResearchState.Task q = state.head();
        boolean working = q != null && q.phase() == ResearchState.Phase.RUNNING;
        int rank = q == null ? 0 : tree.node(q.nodeId()).rank();
        if (deskMode) {
            temp = ResearchTuning.TEMP_IDLE;
            load = ResearchTuning.LOAD_IDLE;
        } else {
            double smooth = Math.min(1.0, dt * 0.9);
            double targetT = ResearchTuning.targetTemperature(working ? rank : 0, cpu);
            temp += (targetT - temp) * smooth;
            double targetL = working ? ResearchTuning.cpuLoad(rank, cpu) : ResearchTuning.LOAD_IDLE;
            load += (targetL - load) * smooth;
        }

        if (q == null) {
            return;
        }
        ResearchNode n = tree.node(q.nodeId());
        int hcap = heatCapacity();

        // 3) 还没在跑：依次查 过热 / 缺电 / 缺卡，然后扣卡启动（或故障恢复后继续）
        if (q.phase() != ResearchState.Phase.RUNNING) {
            // 🔴 过热恢复要有回差，并且「当前配置下的运行温度目标」本身不能超过散热上限 ——
            //    否则 停机 → 降温到 65.2 → 继续 → 再过热 会来回抖动（每圈还偷走一点进度）。
            //    目标 > 上限（例如风扇 1 列时 rank3 目标 67 > 65）⇒ 一直停机，直到加强散热。
            boolean recoveringOverheat = FAULT_OVERHEAT.equals(q.fault());
            if (deskMode) {
                // 桌面模式免过热：温度恒 40 °C；cpu=0 的 rank6 温升目标 58 °C 高于 55 °C 也不停机
            } else if (recoveringOverheat) {
                boolean tooHotToResume = temp > hcap - 5.0
                        || ResearchTuning.targetTemperature(rank, cpu) > hcap;
                if (tooHotToResume) {
                    return;
                }
            } else if (temp > hcap + 0.2) {
                q.phase(ResearchState.Phase.PAUSED);
                q.fault(FAULT_OVERHEAT);
                log("停机：" + n.title() + " 过热（" + Math.round(temp) + "°C > 散热上限 " + hcap + "°C）");
                return;
            }
            if (!deskMode && !power && fe <= 0.5) {
                if (!FAULT_NO_POWER.equals(q.fault())) {
                    q.phase(ResearchState.Phase.PAUSED);
                    q.fault(FAULT_NO_POWER);
                    log("停机：" + n.title() + " 缺电（外部供电关）");
                }
                return;
            }
            if (!q.paid() && cards < n.cards()) {
                if (!FAULT_NO_CARD.equals(q.fault())) {
                    q.phase(ResearchState.Phase.PAUSED);
                    q.fault(FAULT_NO_CARD);
                    log("停机：" + n.title() + " 缺卡（需 " + n.cards() + " 张，现有 " + cards + " 张）");
                }
                return;
            }
            boolean newlyPaid = false;
            if (!q.paid()) {
                cards -= n.cards();
                q.paid(true);
                newlyPaid = true;
            }
            q.phase(ResearchState.Phase.RUNNING);
            q.fault("");
            double eff = effectiveSeconds(n.seconds(), cpu, tape);
            log((q.progress() > 0 ? "继续" : "开始") + "研究：" + n.title()
                    + (newlyPaid ? "（空白卡 −" + n.cards() + "；" : "（")
                    + "预计 " + Math.round(eff) + " s）");
            return;
        }

        // 4) 运行中：先查过热（桌面模式跳过），再按进度推进并线性扣 FE（桌面模式免 FE）
        if (!deskMode && temp > hcap) {
            q.phase(ResearchState.Phase.PAUSED);
            q.fault(FAULT_OVERHEAT);
            log("停机：" + n.title() + " 过热（" + Math.round(temp) + "°C > 散热上限 " + hcap + "°C）");
            return;
        }
        double dur = effectiveSeconds(n.seconds(), cpu, tape);
        if (Double.isInfinite(dur)) {
            return; // 额外倍率 = 0：停机冻结（不推进、不磨损）
        }
        double dp = dur <= 0 ? 1.0 : dt / dur;
        double stepP = Math.min(dp, 1.0 - q.progress());
        if (!deskMode) {
            double needFe = n.fe() * stepP;
            if (fe + 1.0e-6 < needFe) {
                double frac = needFe > 0 ? fe / needFe : 0.0;
                q.progress(q.progress() + stepP * frac);
                lastAdvanceSeconds = dt * frac;
                fe = 0.0;
                q.phase(ResearchState.Phase.PAUSED);
                q.fault(ResearchMachine.FAULT_NO_POWER);
                log("停机：" + n.title() + " 缺电（进度 " + Math.round(q.progress() * 100) + "%）");
                return;
            }
            fe -= needFe;
        }
        q.progress(q.progress() + stepP);
        lastAdvanceSeconds = dt * (dp > 0 ? Math.min(1.0, stepP / dp) : 1.0);

        // 5) 完成
        if (q.progress() >= COMPLETE_EPS) {
            q.progress(1.0);
            state.markDone(n.id());
            spent += n.cards();
            state.popHead();
            log("完成：" + n.title() + " → 解锁 " + n.recipes().size() + " 条配方；废卡 +" + n.cards());
            List<String> newly = new ArrayList<>();
            for (ResearchNode x : tree.nodes().values()) {
                if (x.id().equals(n.id()) || state.isDone(x.id()) || state.queuedIndex(x.id()) >= 0) {
                    continue;
                }
                if (x.prereq().contains(n.id()) && tree.missingPrereqs(state.done(), x.id()).isEmpty()) {
                    newly.add(x.title());
                }
            }
            if (!newly.isEmpty()) {
                log("新可研究：" + String.join("、", newly));
            }
        }
    }

    /** 队首任务的停机原因（空串 = 正常 / 空队列）。 */
    public String headFault() {
        ResearchState.Task q = state.head();
        return q == null ? "" : q.fault();
    }

    /** 队首任务的相位（空队列返回 {@code null}）。 */
    public ResearchState.Phase headPhase() {
        ResearchState.Task q = state.head();
        return q == null ? null : q.phase();
    }

    /** 队首任务进度 0..1（空队列返回 0）。 */
    public double headProgress() {
        ResearchState.Task q = state.head();
        return q == null ? 0.0 : q.progress();
    }

    private void log(String msg) {
        events.add(msg);
    }
}

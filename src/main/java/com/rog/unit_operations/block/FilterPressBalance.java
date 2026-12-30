/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>压滤机（filter_press）的数值口径 —— 全机「量」的唯一真值点</b>。
 *
 * <h2>🔴 为什么单开一个纯类（照 {@link StationBalance} / {@link LithographyBalance}）</h2>
 * <ol>
 *   <li><b>单一真值点</b>：BE、方块、BER、自测都读这里；任何一处都不许再抄一个数字。</li>
 *   <li><b>纯类</b>：零 {@code net.minecraft} import ⇒ 离线自测能逐条断言
 *       （本类进不了 jar 的 {@code dev/} 自测也能直接加载）。</li>
 * </ol>
 *
 * <h2>🔴 配方里的「量」为什么不在本类</h2>
 * 压滤机的输入 / 输出流体量与处理刻数、最低转速<b>都属于配方身份</b>
 * （不同料液可以有不同的处理时间 / 最小转速），所以它们写在
 * {@code data/unit_operations/recipe/filter_press_*.json} 的
 * {@code processing_time} / {@code min_rpm} / {@code input_fluid} / {@code output_fluid} 里。
 * 本类只放「机器本身的物理参数」：两个罐的容量、槽位数、应力占位值。
 *
 * <h2>⚠️ 本轮数值全部是占位（TODO）</h2>
 * 压滤机是 3a-1 的<b>第一版可跑通机器</b>，用户口径是「先立路线、数值细调留后续段」。
 * 下面标 {@code TODO} 的三处（应力 SU、罐容量、默认转速）在 3a-2 / 平衡阶段必须回来调。
 * 不要在别处复制这些数字 —— 调参只改本文件。
 */
@Deprecated
public final class FilterPressBalance {

    private FilterPressBalance() {
    }

    // ── 容量 ─────────────────────────────────────────────────────────────

    /**
     * 浆料进料罐容量（mB）。
     *
     * <p>取 {@value}：一桶 = 1000 mB，基础配方一次吃 1000 mB ⇒ 至少留一桶的余量，
     * 连续两次配料 2000 mB 也不会溢出。TODO（3a-2）：按真实板框的「一次进浆量」重定。
     */
    public static final int INPUT_TANK_CAPACITY = 4000;

    /**
     * 滤液产品罐容量（mB）。
     *
     * <p>基础配方一次出 800 mB，{@value} 能装 5 次循环；与进料罐同容量便于玩家
     * 用同一套管道 / 泵。TODO（3a-2）：按过滤收率重定。
     */
    public static final int OUTPUT_TANK_CAPACITY = 4000;

    /** 滤布输入槽数（1）。 */
    public static final int CLOTH_SLOTS = 1;

    /** 滤饼输出槽数（1）。 */
    public static final int CAKE_SLOTS = 1;

    /** 每个槽的堆叠上限（滤布 / 滤饼都是普通 64 堆叠）。 */
    public static final int SLOT_LIMIT = 64;

    // ── 动力 ─────────────────────────────────────────────────────────────

    /**
     * 压滤机占用的应力（SU）。
     *
     * <p>🔴 <b>占位值</b>（TODO 3a-2）：板框压滤的液压泵 / 压头是机械做功，
     * 具体 SU 要按 Create 网络的量级实测后调整。当前取与通用工位同档的
     * {@code 8.0}，保证「接上轴就会转、会占用网络」这一条先成立。
     */
    public static final float STRESS_SU = 8.0F;   // TODO(3a-2): 实测后重定

    /**
     * 配方没写 {@code min_rpm} 时使用的最低转速（RPM）。
     *
     * <p>与通用应力工位同口径（32 RPM）。配方里的 {@code min_rpm} 优先生效；
     * 这个常量只在数据包漏写时兜底。TODO(3a-2)：按液压泵现实转速档重定。
     */
    public static final float DEFAULT_MIN_RPM = StationBalance.MIN_RPM;

    // ── 客户端动画 / 同步 ────────────────────────────────────────────────

    /** 进度推给客户端的节流间隔（刻）：0.25 秒，BER 压头动画要跟手。 */
    public static final int PROGRESS_SYNC_TICKS = 5;

    /**
     * 压头下压行程（模型像素）。
     *
     * <p>取自 staging manifest 的 {@code motion.amp = 2.2}。BER 用它把
     * {@code filter_press_top_head} 沿 -Y 平移；**不**在渲染器里另写一个数。
     */
    public static final float PRESS_HEAD_TRAVEL_PX = 2.2F;

    /**
     * 压头一个压榨周期的名义时长（秒），取自 staging manifest 的
     * {@code motion.period = 3.2}。本轮 BER 用「进度 × π 的正弦」驱动下压 / 回程，
     * 这个常量留给以后做「与配方刻数无关的待机呼吸」时使用（当前不在渲染路径上，
     * 保留是为了让 manifest 的数值有唯一落点）。
     */
    public static final float PRESS_HEAD_PERIOD_SECONDS = 3.2F;
}

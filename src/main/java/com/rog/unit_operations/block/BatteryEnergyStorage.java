/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import net.neoforged.neoforge.energy.IEnergyStorage;

/**
 * <b>储能电池的 FE 储能（long 账本 + int 能力适配）</b> —— 全工程唯一<b>可充可放</b>的受控双向储能；
 * 设计定稿 {@code 预览/储能电池-20261229/设计.md} §8。
 *
 * <h2>🔴 为什么不再 {@code extends EnergyStorage}（2026-12-30 long 化）</h2>
 * NeoForge 的 {@code EnergyStorage} / {@code IEnergyStorage} 的容量、存量、单次收放全是
 * {@code int}（上限 2,147,483,647）。9 档电池单块容量 4,096,000 → 524,288,000 虽在 int 内，
 * 但合并柱体（同档、方形截面 1×1/2×2/3×3 × 竖向任意高）共享能量池，容量 = 单块 × N：
 * T7/T8 从 5 块起（3×3×1 = 4.72B、2×2×2 = 4.19B…）就越过 int 上限。因此本类自持
 * {@code long energy / capacity / maxReceive / maxExtract}，只 {@code implements IEnergyStorage}
 * 做 <b>int 适配层</b>：
 * <ul>
 *   <li>{@link #getEnergyStored()} / {@link #getMaxEnergyStored()}：超过 {@link Integer#MAX_VALUE}
 *       时夹到 int 上限返回（外部能力看到的读数饱和，但内部 long 记账不丢）；</li>
 *   <li>{@link #receiveEnergy(int, boolean)} / {@link #extractEnergy(int, boolean)}：单次入参
 *       本身是 int（每次调用最多 2.1B，足够），内部走 long 记账并返回本次实际收 / 放（≤ 入参）；</li>
 *   <li>long 版接口 {@link #storedLong()} / {@link #capacityLong()} /
 *       {@link #receiveEnergyLong(long, boolean)} / {@link #extractEnergyLong(long, boolean)} 供
 *       BE / 结构管理 / 同步 / 自测使用；旧的 int 访问器（{@link #stored()}、{@link #setStored(int)}、
 *       {@link #configure(int, int, int)}）保留为夹取包装，兼容既有调用。</li>
 * </ul>
 *
 * <h2>🔴 受控双向（{@code check_energy_sink.py} 口径）</h2>
 * 2026-10-03 的教训是「方块储能 {@code maxExtract > 0} ⇒ 创想附加连接器自动切 Pull
 * ⇒ 方块静默接不进电」。电池<b>本来就要双向</b>：
 * <ul>
 *   <li>连接器放下自动 Pull = 放电，开箱即用；</li>
 *   <li>充电时用扳手把贴在电池上的连接器切到 Push（设计 D3：全向双向 + 提示文案）。</li>
 * </ul>
 * 本类不再 {@code extends EnergyStorage}（没有 {@code super(...)} 构造），是 {@code IEnergyStorage}
 * 的直接实现，{@code check_energy_sink.py} 的 {@code VETTED_SUPER} 白名单不再被本类触发；
 * 它仍是全工程唯一可充可放的方块储能，别把双向语义推广到其它机器。
 *
 * <h2>🔴 满充满放 1:1 无损耗（2026-12-29 二稿，设计 §8）</h2>
 * 用户口径：「往返蓄电去掉吧，就是可以满充满放」。旧版的充电端折损（{@code effNum/effDen}
 * 分数、{@code inRoom} 反解、零头不收）<b>整体移除</b>：
 * <pre>
 *   存入 = min(maxReceive, 本档 maxIn, 剩余空间 room)        // 1:1，充多少存多少（long 运算）
 *   放出 = min(maxExtract, 本档 maxOut, 当前存量 energy)     // 1:1，放多少出多少（long 运算）
 * </pre>
 * <ul>
 *   <li>返回值是<b>实际存入 / 实际放出</b>的 FE；</li>
 *   <li>simulate 只算不改状态（不触发回调），真变化才写 {@code energy} 并触发回调；</li>
 *   <li>零头照收（喂 1 存 1）、满 / 空 / 大额夹取语义与原版 EnergyStorage 一致；</li>
 *   <li>{@code maxIn = 0} ⇒ 硬闸 {@code this.maxReceive <= 0} 直接返回 0，不可充。</li>
 * </ul>
 *
 * <h2>🔴 为什么没有 {@code produce()}</h2>
 * 电池没有内部发电，也不需要绕过受电闸写入：{@code receiveEnergy} 就是唯一的外部入口，
 * 读档 / 物品放置走 {@link #setStored(long)}（两头夹取）。
 *
 * <h2>🔴 变化回调</h2>
 * 真正改变存量（非 simulate）的 {@link #receiveEnergy} / {@link #extractEnergy} 会触发
 * {@link #setOnChanged} 挂的回调（BE 用它 {@code setChanged} + 同步客户端 + 比较器广播）。
 * {@link #setStored(long)} 不触发回调（读档时 level 可能还没就绪），由 BE 的 {@code setStored}
 * 自己负责标脏 / 同步。
 */
public class BatteryEnergyStorage implements IEnergyStorage {

    /** 当前存量（FE；long 记账）。 */
    private long energy;
    /** 容量（FE；合并池 = 单块 × N，可超过 int）。 */
    private long capacity;
    /** 最大充入速率（FE/t；0 = 不可充）。 */
    private long maxReceive;
    /** 最大放出速率（FE/t）。 */
    private long maxExtract;

    /** 存量真变化回调（非 simulate）；{@code null} = 不通知。 */
    private Runnable onChanged;

    /**
     * 按档位表构造空电池。
     *
     * @param tier 档位（{@link BatteryTier}）
     */
    public BatteryEnergyStorage(BatteryTier tier) {
        this((long) tier.capacity(), (long) tier.maxIn(), (long) tier.maxOut());
    }

    /**
     * int 构造（单块 / 旧调用方）：委托给 long 构造。
     *
     * @param capacity 容量（FE）
     * @param maxIn    最大充入（FE/t；0 = 不可充）
     * @param maxOut   最大放出（FE/t）
     */
    public BatteryEnergyStorage(int capacity, int maxIn, int maxOut) {
        this((long) capacity, (long) maxIn, (long) maxOut);
    }

    /**
     * long 构造（合并池：容量 / 速率可超过 int）。
     *
     * @param capacity 容量（FE）
     * @param maxIn    最大充入（FE/t；0 = 不可充）
     * @param maxOut   最大放出（FE/t）
     */
    public BatteryEnergyStorage(long capacity, long maxIn, long maxOut) {
        // 可充可放，初始空；负值夹到 0
        this.capacity = Math.max(0L, capacity);
        this.maxReceive = Math.max(0L, maxIn);
        this.maxExtract = Math.max(0L, maxOut);
        this.energy = 0L;
    }

    // ── IEnergyStorage（int 适配层）────────────────────────────────────────

    /**
     * 外部充电 1:1（IEnergyStorage int 适配）：返回本次实际存入的 FE（≤ maxReceive）。
     * 内部按 long 记账，合并大池不会丢掉超过 int 的存量。
     */
    @Override
    public int receiveEnergy(int maxReceive, boolean simulate) {
        return (int) receiveEnergyLong(maxReceive, simulate);
    }

    /**
     * 外部放电 1:1（IEnergyStorage int 适配）：返回本次实际放出的 FE（≤ maxExtract）。
     */
    @Override
    public int extractEnergy(int maxExtract, boolean simulate) {
        return (int) extractEnergyLong(maxExtract, simulate);
    }

    /** 对外能力读数（int 适配）：超过 int 上限时饱和到 {@link Integer#MAX_VALUE}。 */
    @Override
    public int getEnergyStored() {
        return clampToInt(this.energy);
    }

    /** 对外能力容量（int 适配）：超过 int 上限时饱和到 {@link Integer#MAX_VALUE}。 */
    @Override
    public int getMaxEnergyStored() {
        return clampToInt(this.capacity);
    }

    @Override
    public boolean canExtract() {
        return this.maxExtract > 0L;
    }

    @Override
    public boolean canReceive() {
        return this.maxReceive > 0L;
    }

    // ── long 账本 API（BE / 结构管理 / 物品 / 同步 / 自测用）────────────────

    /**
     * 外部充电 1:1（long 版，满充满放无损耗）：返回<b>实际存入</b>的 FE。
     *
     * <p>口径：{@code min(maxReceive, maxIn, room)}；零头照收（喂 1 存 1）、满电 0、
     * maxIn=0 恒 0；simulate 只算不改存量。
     *
     * @param maxReceive 请求充入上限（FE）
     * @param simulate   true = 只算不改
     * @return 实际存入（FE）
     */
    public long receiveEnergyLong(long maxReceive, boolean simulate) {
        // maxIn = 0 → this.maxReceive = 0；满电 / 非正输入同样不收
        if (maxReceive <= 0L || this.maxReceive <= 0L || this.energy >= this.capacity) {
            return 0L;
        }
        long room = this.capacity - this.energy;
        long accepted = Math.min(Math.min(maxReceive, this.maxReceive), room);
        if (accepted <= 0L) {
            return 0L;
        }
        if (!simulate) {
            this.energy += accepted;
            fireChanged();
        }
        return accepted;
    }

    /**
     * 外部放电 1:1（long 版，不折损）：受 {@code maxOut} 与当前存量夹取；simulate 不改存量。
     *
     * @param maxExtract 请求放出上限（FE）
     * @param simulate   true = 只算不改
     * @return 实际放出（FE）
     */
    public long extractEnergyLong(long maxExtract, boolean simulate) {
        if (maxExtract <= 0L || this.maxExtract <= 0L || this.energy <= 0L) {
            return 0L;
        }
        long extracted = Math.min(this.energy, Math.min(this.maxExtract, maxExtract));
        if (extracted <= 0L) {
            return 0L;
        }
        if (!simulate) {
            this.energy -= extracted;
            fireChanged();
        }
        return extracted;
    }

    /**
     * 重新配置容量 / 最大充放（int 兼容重载，单块 / 旧调用方）：委托给 long 版。
     *
     * @param capacity 新容量（FE）
     * @param maxIn    新最大充入（FE/t；0 = 不可充）
     * @param maxOut   新最大放出（FE/t）
     */
    public void configure(int capacity, int maxIn, int maxOut) {
        configure((long) capacity, (long) maxIn, (long) maxOut);
    }

    /**
     * 重新配置容量 / 最大充放（多方块合并 / 拆分时由结构管理器调用；long 版）。
     *
     * <p>🔴 保留同一个 storage 实例（controller 的容量 / 速率随合并块数 ×N 变化时，
     * 连接器手里缓存的 {@code IEnergyStorage} 引用不需要换对象）。存量夹到新容量
     * {@code [0, capacity]}；不触发变化回调（由调用方负责同步 / 比较器广播）。
     *
     * @param capacity 新容量（FE；long，可超过 int）
     * @param maxIn    新最大充入（FE/t；0 = 不可充）
     * @param maxOut   新最大放出（FE/t）
     */
    public void configure(long capacity, long maxIn, long maxOut) {
        this.capacity = Math.max(0L, capacity);
        this.maxReceive = Math.max(0L, maxIn);
        this.maxExtract = Math.max(0L, maxOut);
        if (this.energy > this.capacity) {
            this.energy = this.capacity;
        }
        if (this.energy < 0L) {
            this.energy = 0L;
        }
    }

    /** @return 当前存量（int 兼容读数；超过 int 上限饱和）。需要精确值用 {@link #storedLong()}。 */
    public int stored() {
        return clampToInt(this.energy);
    }

    /** @return 当前存量（FE，long 精确值；合并大池可超过 int）。 */
    public long storedLong() {
        return this.energy;
    }

    /** @return 当前容量（FE，long 精确值；合并大池可超过 int）。 */
    public long capacityLong() {
        return this.capacity;
    }

    /** @return 最大充入速率（FE/t，long）。 */
    public long maxReceiveLong() {
        return this.maxReceive;
    }

    /** @return 最大放出速率（FE/t，long）。 */
    public long maxExtractLong() {
        return this.maxExtract;
    }

    /**
     * 直接写存量（int 兼容重载）：委托给 long 版。
     *
     * @param value 要写入的存量
     */
    public void setStored(int value) {
        setStored((long) value);
    }

    /**
     * 直接写存量（读档 / 放置 / 调试）：两头夹取到 {@code [0, capacity]}。
     * 不触发 {@link #onChanged}（原因见类 javadoc）。
     *
     * @param value 要写入的存量（long，可为负 / 越界）
     */
    public void setStored(long value) {
        this.energy = Math.max(0L, Math.min(this.capacity, value));
    }

    /**
     * 挂存量真变化回调（BE 构造时挂 {@code setChanged + 同步 + 比较器}）。
     *
     * @param callback 回调（{@code null} = 关闭）
     */
    public void setOnChanged(Runnable callback) {
        this.onChanged = callback;
    }

    /** 触发变化回调（仅非 simulate 的真变化路径调用）。 */
    private void fireChanged() {
        Runnable callback = this.onChanged;
        if (callback != null) {
            callback.run();
        }
    }

    /**
     * long → int 饱和：{@code [0, Integer.MAX_VALUE]}。
     *
     * @param value long 值
     * @return 夹取后的 int
     */
    private static int clampToInt(long value) {
        if (value <= 0L) {
            return 0;
        }
        return value >= Integer.MAX_VALUE ? Integer.MAX_VALUE : (int) value;
    }
}

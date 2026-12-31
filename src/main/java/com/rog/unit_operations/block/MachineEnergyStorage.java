/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import net.neoforged.neoforge.energy.EnergyStorage;

/**
 * <b>机床的蓄电罐</b> —— NeoForge 标准 FE 缓冲的一个薄子类，只多一件事：
 * <b>内部扣电</b>（{@link #consume}）。
 *
 * <h2>🔴 为什么内部消耗必须走 {@code consume}，不能走 {@code extractEnergy}</h2>
 * {@code EnergyStorage#extractEnergy} 第一句就是 {@code if (!canExtract() || ...)}，
 * 而 {@code canExtract()} 的实现是 {@code maxExtract > 0}。本机的 {@code maxExtract}
 * <b>刻意是 0</b>（「机床不往外送电」）⇒ 机床自己调它会<b>静默返回 0、一 FE 都不扣</b>，
 * 而加工照样完成 —— 那就是「静默免费干活」。
 * ⇒ 内部消耗走 {@link #consume}：它直接动父类 {@code protected} 的 {@code energy} 字段，
 * 绕开那两道闸。
 *
 * <h2>🔴 {@code maxExtract = 0} 是设计决定</h2>
 * 它让机床<b>只能进不能出</b>：① 不能当电池用；② 不可能造出能量环
 * （本机在能量网里是纯汇）。
 */
public final class MachineEnergyStorage extends EnergyStorage {

    /**
     * 造一个空的蓄电罐。
     *
     * @param capacity   容量（FE）—— 传 {@link MachinePower#CAPACITY}
     * @param maxReceive 最大输入速率（FE/t）—— 传 {@link MachinePower#MAX_RECEIVE}
     */
    public MachineEnergyStorage(int capacity, int maxReceive) {
        // (capacity, maxReceive, maxExtract = 0, energy = 0)
        super(capacity, maxReceive, 0, 0);
    }

    /**
     * <b>内部烧掉</b> {@code amount} 这么多电 —— 加工推进一 tick 的付款动作。
     *
     * <p>🔴 不经过 {@code canExtract()} 那两道闸。夹取语义：最多只能烧掉现在有的那么多。
     *
     * @param amount 想烧掉多少 FE（&le; 0 时什么都不做）
     * @return 实际烧掉多少 FE
     */
    public int consume(int amount) {
        if (amount <= 0) {
            return 0;
        }
        int used = Math.min(this.energy, amount);
        this.energy -= used;
        return used;
    }

    /** @return 现在存了多少 FE（只用于存档 / 方块状态 / 比较器，不是「够不够干活」的判据）。 */
    public int stored() {
        return this.energy;
    }

    /**
     * 直接写存量（读档用）。两头都夹（负数当 0、超过容量当容量）：
     * 存档可能被外部工具改过，或来自容量更小的旧版本 —— 放任越界的症状是
     * 「这台机器再也存不进电」。
     *
     * @param value 存档里读出来的量
     */
    public void setStored(int value) {
        this.energy = Math.max(0, Math.min(this.capacity, value));
    }
}

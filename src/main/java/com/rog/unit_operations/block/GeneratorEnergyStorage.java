/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import net.neoforged.neoforge.energy.EnergyStorage;

/**
 * <b>火力发电机组（{@code thermal_power_unit}）的发电缓冲</b> —— NeoForge 标准
 * FE 缓冲的一个薄子类，但语义与全模组其它储能<b>相反</b>：
 * 它是全工程唯一一台<b>只出不进</b>的 FE 源（设计.md §5 技术定稿）。
 *
 * <h2>🔴 为什么 {@code maxReceive = 0}</h2>
 * 发电机缓冲<b>不能回灌</b>：
 * <ul>
 *   <li>不能当电池用 —— 外部连接器 / 机器往它灌电必须无效（{@link #receiveEnergy}
 *       直接返回 0，写死），否则「先充电、再放出来」就成了白送的 128,000 FE 电池；</li>
 *   <li>不能造能量环 —— 发电侧只由本机 {@link #produce(int)} 推进（燃烧进度换电），
 *       外部只可能抽走。</li>
 * </ul>
 * 所以 {@code super(capacity, 0, maxExtract, 0)}：maxReceive 恒 0、初始存量 0。
 *
 * <h2>🔴 为什么这是全工程唯一允许 maxExtract &gt; 0 的储能</h2>
 * 本模组 2026-10-03 的事故：方块储能一旦 {@code maxExtract > 0} ⇒
 * {@code canExtract() == true} ⇒ 创想附加的连接器自动切 Pull（从方块往外抽电）
 * 而不是 Push（往方块灌电）⇒ 方块静默接不上电。因此全工程方块储能一律是
 * <b>纯汇（只进不出）</b>，由 {@code 工具/check_energy_sink.py} 静态钉死。
 * 发电机是设计上唯一<b>真正往外送电</b>的方块（2026-12-29 用户裁定取消独立 FE
 * 输出端子：发电机复用既有朝外蓝色 FE 端口 {@code machine_fe_port} 朝外暴露它），
 * 所以在该脚本里开了
 * <b>受控例外</b>：只豁免 {@code GeneratorEnergyStorage} 这一个类名的
 * {@code super(...)}（见脚本 {@code VETTED_SUPER}），其它任何
 * {@code extends …EnergyStorage} 的 maxExtract 仍必须恒为 0。
 * <p>⚠️ 特权范围只限本类；{@code MachineEnergyStorage} 等纯汇不得学它。
 *
 * <h2>🔴 内部产电走 {@code produce}，不走 {@code receiveEnergy}</h2>
 * {@code receiveEnergy} 被 {@code canReceive()}（= maxReceive > 0）挡住，且我们
 * override 成恒 0；本机烧燃料产生的 FE 直接写父类 {@code protected energy} 字段
 * （{@link #produce}），绕开受电闸 —— 与 {@link MachineEnergyStorage#consume} 同一手法。
 */
public final class GeneratorEnergyStorage extends EnergyStorage {

    /**
     * 存量变化回调（2026-12-29 审查 P3-2）：外部 FE 端口每刻抽走后由 BE 挂的回调
     * 立即 {@code setChanged + syncNow}，把「面板 / 护目镜最多 20 刻才刷新」的窗口
     * 缩到当刻；{@code null} = 不通知（离线自测 / 其它调用方）。
     */
    private Runnable onChanged;

    /**
     * 造一个空的发电缓冲。
     *
     * @param capacity   缓冲容量（FE）—— 传 {@link ThermalPowerBalance#ENERGY_CAPACITY}（128,000）
     * @param maxExtract 每刻最多可被抽走（FE/t）—— 传 {@link ThermalPowerBalance#MAX_EXTRACT}（8192）
     */
    public GeneratorEnergyStorage(int capacity, int maxExtract) {
        // (capacity, maxReceive = 0, maxExtract, energy = 0)：只出不进
        super(capacity, 0, maxExtract, 0);
    }

    /**
     * <b>内部产电</b>：把 {@code amount} FE 灌进缓冲，最多灌到容量为止（设计 §5
     * 「每刻把 E/d 释放进缓冲」）。
     * <p>不经过 {@code receiveEnergy}（那是外部受电闸，恒 0）。夹取语义：
     * 空格不够就只灌得下多少算多少；BE 应在调用前先确认缓冲装得下本刻产出，
     * 装不下就冻结燃烧进度（状态 {@link ThermalPowerBalance.Status#OUTPUT_FULL}），
     * 不吞料。
     *
     * @param amount 想产多少 FE（{@code <= 0} 时什么都不做）
     * @return 实际灌入多少 FE（受剩余容量限制）
     */
    public int produce(int amount) {
        if (amount <= 0) {
            return 0;
        }
        int add = Math.min(amount, this.capacity - this.energy);
        if (add <= 0) {
            return 0;
        }
        this.energy += add;
        return add;
    }

    /** @return 当前缓冲存量（FE；存档 / GUI 进度条 / 比较器用）。 */
    public int stored() {
        return this.energy;
    }

    /**
     * @return 本机每刻最多可被抽走多少 FE（构造时传入的 {@code maxExtract}；火电 8,192）
     * —— 供 {@code MachineFePortBlockEntity.cappedView} 计算「每刻合计 ≤ min(本机 maxExtract, 65,536)」。
     */
    public int maxExtractPerTick() {
        return this.maxExtract;
    }

    /**
     * 设置存量变化回调（BE 构造时挂 {@code setChanged + syncNow}）。
     * 只在 {@link #extractEnergy} 真抽走 FE（非 simulate）时触发 —— 本机内部产电走
     * {@link #produce} / 读档走 {@link #setStored}，由 BE 自己负责同步，不重复回调。
     *
     * @param callback 回调（{@code null} = 关闭）
     */
    public void setOnChanged(Runnable callback) {
        this.onChanged = callback;
    }

    /**
     * 外部抽取 FE：先走父类夹取（maxExtract / 存量），真抽走时触发 {@link #onChanged}。
     * 能力实例 / {@link net.neoforged.neoforge.energy.IEnergyStorage} 接口不变。
     */
    @Override
    public int extractEnergy(int maxExtract, boolean simulate) {
        int before = this.energy;
        int extracted = super.extractEnergy(maxExtract, simulate);
        if (!simulate && extracted > 0 && this.energy != before) {
            Runnable callback = this.onChanged;
            if (callback != null) {
                callback.run();
            }
        }
        return extracted;
    }

    /**
     * 直接写存量（读档 / 调试用）。两头都夹（负数当 0、超过容量当容量）：
     * 存档可能被外部工具改过或来自容量更小的旧版本，放任越界会让
     * {@link #produce} 的 {@code capacity - energy} 变成负数、整台机再也发不出电。
     *
     * @param value 要写入的存量
     */
    public void setStored(int value) {
        this.energy = Math.max(0, Math.min(this.capacity, value));
    }

    /**
     * <b>外部灌电一律拒收</b>：恒返回 0（不写 {@code this.energy}）。
     * <p>父类 {@code maxReceive = 0} 已经让 {@code canReceive() == false}、
     * 基类实现本来也返回 0；这里显式 override 是把「发电缓冲不能当电池 / 不能回灌」
     * 写成硬契约，任何调用方都灌不进来（simulate 与否都一样）。
     *
     * @param maxReceive 外部想灌入的 FE（忽略）
     * @param simulate   是否只模拟（忽略，反正收 0）
     * @return 恒 0
     */
    @Override
    public int receiveEnergy(int maxReceive, boolean simulate) {
        return 0;
    }
}

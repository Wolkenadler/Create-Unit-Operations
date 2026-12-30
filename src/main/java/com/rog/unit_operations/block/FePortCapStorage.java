/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import java.util.function.LongSupplier;

import net.neoforged.neoforge.energy.IEnergyStorage;

/**
 * <b>{@code machine_fe_port} 的能力视图：给控制器蓄电罐加「单口上限 65,536 FE/t / 每刻合计」的硬夹取</b>
 * （设计：{@code 预览/电力连接器-20261229/design.md} §6 电力接口上限提升）。
 *
 * <ul>
 *   <li>口径：{@code machine_fe_port} 单口最大抽取上限 = {@link MachineFePortBlock#FE_PORT_CAP}
 *       （65,536 FE/t = 当前最高发电机峰值，太阳能正午）；</li>
 *   <li>实际仍受机器自己的 maxExtract 限制：火电 8,192 / 燃料电池 16,384 / 太阳能 65,536
 *       —— 本视图把每刻合计夹到 {@code min(源 maxExtract, FE_PORT_CAP)}，跨多个连接器共享；</li>
 *   <li>只出不进：{@code receiveEnergy} 恒 0、{@code canReceive} 恒 false（inner 本来 maxReceive = 0）；</li>
 *   <li>🔴 不是储能：本类 <b>implements {@link IEnergyStorage}</b>、不 extends EnergyStorage、
 *       不 new EnergyStorage、不缓存电量 —— {@code 工具/check_energy_sink.py} 白名单无需改。</li>
 * </ul>
 *
 * <p>每刻额度按 {@code level.getGameTime()} 惰性清零（不挂 ticker）：同一刻内被多个连接器 /
 * 创想附加连接器先后 {@code extractEnergy} 时，合计不超过每刻上限。
 */
public final class FePortCapStorage implements IEnergyStorage {

    private final IEnergyStorage inner;
    private final LongSupplier gameTime;
    private final int perTickCap;

    private long lastTick = Long.MIN_VALUE;
    private int pulledThisTick;

    /**
     * @param inner      控制器蓄电罐（{@code GeneratorEnergyStorage}，只出不进）
     * @param gameTime   当前游戏刻来源（{@code level::getGameTime}）
     * @param maxExtract 源自身的 maxExtract（每刻上限；火电 8,192 / 燃料电池 16,384 / 太阳能 65,536）
     */
    public FePortCapStorage(IEnergyStorage inner, LongSupplier gameTime, int maxExtract) {
        this.inner = inner;
        this.gameTime = gameTime;
        this.perTickCap = PowerConnectorRules.sourceTickCap(maxExtract, MachineFePortBlock.FE_PORT_CAP);
    }

    /** 本视图每刻最多允许抽走多少 FE（= min(源 maxExtract, 65,536)）。 */
    public int perTickCap() {
        return perTickCap;
    }

    /** 被包裹的控制器蓄电罐（缓存复用判据）。 */
    public IEnergyStorage inner() {
        return inner;
    }

    /** 本刻已被抽走的 FE（HUD / 自测读数）。 */
    public int pulledThisTick() {
        refresh();
        return pulledThisTick;
    }

    private void refresh() {
        long now = gameTime.getAsLong();
        if (now != lastTick) {
            lastTick = now;
            pulledThisTick = 0;
        }
    }

    @Override
    public int receiveEnergy(int toReceive, boolean simulate) {
        // 发电缓冲只能出不能进（inner 亦恒 0）
        return 0;
    }

    @Override
    public int extractEnergy(int toExtract, boolean simulate) {
        if (toExtract <= 0 || inner == null || !inner.canExtract()) {
            return 0;
        }
        refresh();
        int left = PowerConnectorRules.sourceBudgetLeft(perTickCap, pulledThisTick);
        int allow = PowerConnectorRules.clampRequest(toExtract, left);
        if (allow <= 0) {
            return 0;
        }
        int got = inner.extractEnergy(allow, simulate);
        if (!simulate && got > 0) {
            pulledThisTick += got;
        }
        return got;
    }

    @Override
    public int getEnergyStored() {
        return inner == null ? 0 : inner.getEnergyStored();
    }

    @Override
    public int getMaxEnergyStored() {
        return inner == null ? 0 : inner.getMaxEnergyStored();
    }

    @Override
    public boolean canExtract() {
        return inner != null && inner.canExtract();
    }

    @Override
    public boolean canReceive() {
        // 只出不进：永远不接受 FE（做受电方块时被忽略）
        return false;
    }
}

/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.blockentity;

import com.rog.unit_operations.block.FePortCapStorage;
import com.rog.unit_operations.block.GeneratorEnergyStorage;
import com.rog.unit_operations.block.MachineFePortBlock;
import com.rog.unit_operations.block.PowerConnectorRules;
import com.rog.unit_operations.bootstrap.ModMachinePorts;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.neoforge.energy.IEnergyStorage;

/**
 * <b>{@code machine_fe_port} 的「存在性 BE」</b> —— 不存状态、不 tick、不同步、不渲染。
 *
 * <p>唯一作用：让 {@code level.getBlockEntity(pos) != null}，从而让创想附加连接器的
 * {@code ConnectorMode.test} 能走到能力查询那一步（根因与
 * {@link FePortBlockEntity} 完全相同，见那边的类 javadoc）。
 *
 * <p>🔴 <b>不要</b>因为「BE 多写点更完整」而补 {@code getTicker} /
 * {@code getUpdatePacket} / {@code getUpdateTag}：那会把这一格从 0 开销变成每 tick / 每包开销，
 * 而端口的能力完全是方块级的、实时读控制器，自己没有任何状态要同步。
 */
public class MachineFePortBlockEntity extends BlockEntity {

    /**
     * 2026-12-29 电力接口上限提升：给控制器蓄电罐套的 capped view（每口每刻 ≤ min(源 maxExtract, 65,536)）。
     * 同一 BE 缓存同一个视图 ⇒ 多个连接器 / 多面共享「每刻合计」额度；不存任何电量（不是储能）。
     */
    private FePortCapStorage capView;

    public MachineFePortBlockEntity(BlockPos pos, BlockState state) {
        this(ModMachinePorts.FE_BE.get(), pos, state);
    }

    public MachineFePortBlockEntity(BlockEntityType<?> type, BlockPos pos, BlockState state) {
        super(type, pos, state);
    }

    /**
     * 取本端口的能力视图：{@code inner} 是控制器蓄电罐。
     * <ul>
     *   <li><b>源侧蓄电罐</b>（{@code GeneratorEnergyStorage}，{@code canExtract() == true}）→
     *       包 {@link FePortCapStorage}（implements IEnergyStorage，不是 EnergyStorage、不缓存电量）：
     *       每刻合计 ≤ min(源自身 maxExtract, 65,536)；</li>
     *   <li><b>纯受电蓄电罐</b>（{@code MachineEnergyStorage}：maxExtract = 0、只进不出）→
     *       <b>原样交出</b>。🔴 2026-12-29 紧急修复：FePortCapStorage 的
     *       {@code receiveEnergy} 恒 0、{@code canReceive()} 恒 false（它只该套在源侧），
     *       套在受电罐上 ⇒ 连接器看到 {@code canReceive() == false} ⇒ 所有机器的 FE 入口
     *       静默收不进电（「所有接口不能进东西」的根因之一）；</li>
     *   <li><b>不吃 FE 的控制器</b>（{@code energyStorage() == null}，GAP-3）→ 原样返回
     *       {@code null} ⇒ 端口不接能力（不能再包成一个 0 容量的假视图）。</li>
     * </ul>
     *
     * @param inner 控制器蓄电罐（可为 null）
     * @return 带「每刻上限 = min(源 maxExtract, 65,536)」的源侧视图；受电罐 / null 原样返回
     */
    public IEnergyStorage cappedView(IEnergyStorage inner) {
        if (inner == null || !inner.canExtract()) {
            return inner;
        }
        int cap = (inner instanceof GeneratorEnergyStorage g)
                ? g.maxExtractPerTick() : MachineFePortBlock.FE_PORT_CAP;
        int want = PowerConnectorRules.sourceTickCap(cap, MachineFePortBlock.FE_PORT_CAP);
        if (capView == null || capView.inner() != inner || capView.perTickCap() != want) {
            capView = new FePortCapStorage(inner, () -> {
                Level lvl = getLevel();
                return lvl == null ? 0L : lvl.getGameTime();
            }, cap);
        }
        return capView;
    }
}

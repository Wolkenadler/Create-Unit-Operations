/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.blockentity;

import com.rog.unit_operations.bootstrap.ModStructureBlocks;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;

/**
 * <b>{@code fe_port}（电气接口块）的「存在性 BE」</b> —— 它<b>不存任何状态、
 * 不 tick、不同步、不渲染</b>，唯一作用是让那一格
 * {@code level.getBlockEntity(pos) != null}。
 *
 * <h2>🔴 为什么需要它（根因，2026-10-04 javap 核实）</h2>
 * 创想附加 1.7.2 的 {@code ConnectorMode.test(Level, BlockPos, Direction)}
 * <b>第一件事就是 {@code level.getBlockEntity(pos)}，为 null 直接 {@code return None}</b>
 * —— <b>根本走不到能力查询那一步</b>。
 * 而 {@code fe_port} 原本是无 BE 的 {@link com.rog.unit_operations.block.DirectionalStructurePartBlock}
 * ⇒ 连接器贴上去永远是 {@code None} ⇒ {@code AbstractConnectorBlockEntity.tick()} 里
 * {@code if (getMode() == None) return;} ⇒ <b>一 FE 都不输</b>。
 * <p>🔴 我们的<b>方块级</b>能力注册（{@code ModBlockCapabilities#register} ④ +
 * {@code energyOfFePort}）<b>一直是正确的</b>，只是<b>没机会被调</b>。有了这个 BE，
 * {@code ConnectorMode.test} 才能往下走到能力查询，那块级 provider 才开始起作用。
 * <p>📌 由此得出的一条口径：{@code maxExtract = 0}（纯汇）是<b>必要条件、不是充分条件</b>
 * —— 那条判据（{@code 工具/check_energy_sink.py}）在它管不到的地方绿着，问题却在这里。
 *
 * <h2>🔴 性能：为什么它可以是「白送」的（三级字节码证据）</h2>
 * <ol>
 *   <li>本 BE 所在的方块<b>不重写 {@code EntityBlock#getTicker}</b> —— 该默认实现
 *       {@code aconst_null; areturn} 返回 null；</li>
 *   <li>{@code LevelChunk#updateBlockEntityTicker} 见 ticker 为 null ⇒
 *       {@code removeBlockEntityTicker(pos)}，<b>永不进 {@code blockEntityTickers} 列表</b>；</li>
 *   <li>{@code Level#tickBlockEntities} <b>只遍历那个列表</b> ⇒ 本 BE 永不被访问。</li>
 * </ol>
 * ⇒ <b>per-tick 成本恰好为 0</b>（不是「很小」）。内存 = 一个空 {@code BlockEntity}
 * 对象 + 区块 {@code blockEntities} 里一个表项（~150–200 B/格）。
 * <p>🔴 <b>也不发网络包</b>：{@code BlockEntity} 默认 {@code getUpdatePacket() == null}、
 * {@code getUpdateTag() == 空 CompoundTag} —— 本类<b>不重写</b>这两个（别加）。
 *
 * <h2>⚠️ 它故意什么都不实现</h2>
 * 不给护目镜读数（{@code fe_port} 的读数经
 * {@code IProxyHoveringInformation} 代理到控制器，见 {@code StructurePartBlock}）、
 * 不实现能力（能力仍按<b>方块</b>注册，面门控在 {@code energyOfFePort} 里）。
 *
 * @see com.rog.unit_operations.block.FePortBlock 唯一的挂载点
 */
public class FePortBlockEntity extends BlockEntity {

    public FePortBlockEntity(BlockPos pos, BlockState state) {
        this(ModStructureBlocks.FE_PORT_BE.get(), pos, state);
    }

    public FePortBlockEntity(BlockEntityType<?> type, BlockPos pos, BlockState state) {
        super(type, pos, state);
    }
}

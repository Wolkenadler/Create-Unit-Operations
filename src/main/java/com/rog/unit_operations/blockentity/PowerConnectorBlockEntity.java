/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.blockentity;

import java.util.List;

import com.rog.unit_operations.block.PowerConnectorBlock;
import com.rog.unit_operations.block.PowerConnectorRules;
import com.rog.unit_operations.block.PowerConnectorTier;
import com.rog.unit_operations.bootstrap.ModPowerConnectors;
import com.simibubi.create.api.equipment.goggles.IHaveGoggleInformation;
import com.simibubi.create.foundation.utility.CreateLang;

import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;

/**
 * <b>高压 / 特高压连接器方块实体（共用，按方块读 {@link PowerConnectorTier}）</b> ——
 * 设计：{@code 预览/电力连接器-20261229/design.md} §5 输电规则。
 *
 * <ul>
 *   <li><b>零缓存</b>：本 BE 不存电量、不 extends EnergyStorage、不注册任何能力；
 *       每刻只由 {@link PowerConnectorNetwork#serverTick} 做一次「抽 → 送」；</li>
 *   <li>运行读数（{@link #lastState()} / {@link #lastFlow()} / {@link #lastPulled()}）只留在内存里
 *       （每刻由网络领队回写），给 HUD（护目镜 / 潜行右键）看，不进存档；</li>
 *   <li>链接表在每维的 {@code PowerConnectorLinks}（SavedData），不在 BE NBT。</li>
 * </ul>
 */
public class PowerConnectorBlockEntity extends BlockEntity implements IHaveGoggleInformation {

    /** 本刻送入量（FE/t，本连接器相邻受电方块实际收到的量）。 */
    private int lastFlow;
    /** 本刻抽出量（FE/t，本连接器相邻 FE 源实际被抽走的量）。 */
    private int lastPulled;
    /** 本刻状态。 */
    private PowerConnectorRules.State lastState = PowerConnectorRules.State.UNLINKED;

    public PowerConnectorBlockEntity(BlockPos pos, BlockState state) {
        this(ModPowerConnectors.CONNECTOR_BE.get(), pos, state);
    }

    public PowerConnectorBlockEntity(BlockEntityType<?> type, BlockPos pos, BlockState state) {
        super(type, pos, state);
    }

    /** 本连接器的电压等级（按方块读；HV 16,384 / UHV 65,536）。 */
    public PowerConnectorTier tier() {
        Block b = getBlockState().getBlock();
        return b instanceof PowerConnectorBlock c ? c.tier() : PowerConnectorTier.HV;
    }

    /** 网络领队每刻回写运行读数。 */
    public void setRuntime(PowerConnectorRules.State state, int flow, int pulled) {
        this.lastState = state == null ? PowerConnectorRules.State.UNLINKED : state;
        this.lastFlow = Math.max(0, flow);
        this.lastPulled = Math.max(0, pulled);
    }

    /** 本刻送入量 FE/t。 */
    public int lastFlow() {
        return lastFlow;
    }

    /** 本刻抽出量 FE/t。 */
    public int lastPulled() {
        return lastPulled;
    }

    /** 本刻状态。 */
    public PowerConnectorRules.State lastState() {
        return lastState;
    }

    /** 服务端每刻（方块 getTicker 挂进来；客户端不 tick）。 */
    public void serverTick() {
        Level lvl = getLevel();
        if (lvl instanceof ServerLevel server) {
            PowerConnectorNetwork.serverTick(server, this);
        }
    }

    @Override
    public boolean addToGoggleTooltip(List<Component> tooltip, boolean isPlayerSneaking) {
        PowerConnectorTier t = tier();
        String tierNameKey = t == PowerConnectorTier.UHV
                ? "block.unit_operations.uhv_connector" : "block.unit_operations.hv_connector";
        CreateLang.builder()
                .add(Component.translatable("tooltip.unit_operations.power_connector.title"))
                .forGoggles(tooltip);
        CreateLang.builder()
                .add(Component.translatable("tooltip.unit_operations.power_connector.rated",
                        Component.translatable(tierNameKey), t.rated(), t.maxLength(), t.maxLinks()))
                .forGoggles(tooltip, 1);
        CreateLang.builder()
                .add(Component.translatable("tooltip.unit_operations.power_connector.flow",
                        lastFlow, lastPulled))
                .forGoggles(tooltip, 1);
        CreateLang.builder()
                .add(Component.translatable("tooltip.unit_operations.power_connector.state",
                        Component.translatable(stateKey(lastState))))
                .forGoggles(tooltip, 1);
        return true;
    }

    /** 状态 → 提示键（显示名）。 */
    public static String stateKey(PowerConnectorRules.State s) {
        if (s == null) {
            return "message.unit_operations.power_connector.state.unlinked";
        }
        return switch (s) {
            case UNLINKED -> "message.unit_operations.power_connector.state.unlinked";
            case NO_SOURCE -> "message.unit_operations.power_connector.state.no_source";
            case NO_SINK -> "message.unit_operations.power_connector.state.no_sink";
            case TRANSFER -> "message.unit_operations.power_connector.state.transfer";
            case SATURATED -> "message.unit_operations.power_connector.state.saturated";
        };
    }
}

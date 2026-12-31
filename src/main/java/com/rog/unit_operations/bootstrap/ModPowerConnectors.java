/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import java.util.List;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.PowerConnectorBlock;
import com.rog.unit_operations.block.PowerConnectorSpoolItem;
import com.rog.unit_operations.block.PowerConnectorTier;
import com.rog.unit_operations.block.PowerConnectorWireItem;
import com.rog.unit_operations.blockentity.PowerConnectorBlockEntity;

import net.minecraft.core.registries.Registries;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.material.PushReaction;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * <b>高压 / 特高压电力连接器 + 两种导线 + 两种导线轴 注册表</b>（2026-12-29 用户授权的实装；
 * 设计真值 {@code 预览/电力连接器-20261229/design.md}）。
 *
 * <ul>
 *   <li><b>2 个方块</b>：{@code hv_connector}（高压 · 16,384 FE/t · 导线 ≤ 24 格 · ≤ 6 链接）与
 *       {@code uhv_connector}（特高压 · 65,536 FE/t · 导线 ≤ 48 格 · ≤ 4 链接）——
 *       独立 1 格方块、无 facing、四重对称（中心对称）、每个面都可以放置；</li>
 *   <li><b>2 个方块物品</b>：{@code hv_connector} / {@code uhv_connector}（默认 BlockItem）；</li>
 *   <li><b>2 个导线物品</b>：{@code hv_wire} 高压导线 / {@code uhv_wire} 特高压导线
 *       （{@link PowerConnectorWireItem}：<b>中间件</b>，2026-12-31 线轴化后不再直接建链）；</li>
 *   <li><b>2 个导线轴物品</b>：{@code hv_wire_spool} 高压导线轴 / {@code uhv_wire_spool} 特高压导线轴
 *       （{@link PowerConnectorSpoolItem}：手持右键两个同型连接器建链；生存模式成功消耗 1 个并返还
 *       {@code createaddition:spool} 空线轴，创造不消耗；空线轴用于拆链）；</li>
 *   <li><b>1 个共用 BE 类型</b>：{@code power_connector}，绑定两个方块
 *       （{@link PowerConnectorBlockEntity}，按方块读 {@link PowerConnectorTier}）。</li>
 * </ul>
 *
 * <h2>🔴 方块 id 写字符串字面量</h2>
 * 让 {@code 工具/check_lang_keys.py} 能解析注册面并要求两份 lang 齐全（与
 * {@link ModThermalPower} / {@link ModBattery} 同）。不要改成循环 / 变量传参。
 *
 * <h2>🔴 顺序：方块 → 物品 → BE 类型</h2>
 * BE 类型的 {@code Builder.of(...)} 与方块物品的工厂都读方块句柄，必须在方块注册之后。
 *
 * <h2>🔴 不登记任何 FE 能力</h2>
 * 连接器不是储能（零缓存、不 extends EnergyStorage）；FE 端口上限的 capped view 在
 * {@code ModBlockCapabilities#energyOfMachineFePort} / {@code FePortCapStorage}。
 */
public final class ModPowerConnectors {

    private ModPowerConnectors() {
    }

    /** 方块注册器。 */
    public static final DeferredRegister.Blocks BLOCKS =
            DeferredRegister.createBlocks(UnitOperations.MODID);

    /** 物品注册器。 */
    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    /** BE 类型注册器。 */
    public static final DeferredRegister<BlockEntityType<?>> BE_TYPES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, UnitOperations.MODID);

    /** 高压电力连接器（16,384 FE/t · 四重对称 · 任意面可放）。 */
    public static final DeferredBlock<PowerConnectorBlock> HV_CONNECTOR =
            BLOCKS.register("hv_connector",
                    () -> new PowerConnectorBlock(PowerConnectorTier.HV, connectorProperties()));

    /** 特高压电力连接器（65,536 FE/t · 四重对称 · 任意面可放）。 */
    public static final DeferredBlock<PowerConnectorBlock> UHV_CONNECTOR =
            BLOCKS.register("uhv_connector",
                    () -> new PowerConnectorBlock(PowerConnectorTier.UHV, connectorProperties()));

    /** 高压电力连接器方块物品。 */
    public static final DeferredItem<BlockItem> HV_CONNECTOR_ITEM =
            ITEMS.registerSimpleBlockItem("hv_connector", HV_CONNECTOR);

    /** 特高压电力连接器方块物品。 */
    public static final DeferredItem<BlockItem> UHV_CONNECTOR_ITEM =
            ITEMS.registerSimpleBlockItem("uhv_connector", UHV_CONNECTOR);

    /** 高压导线（连 hv_connector ↔ hv_connector，≤ 24 格，≤ 6 链接/端）。 */
    public static final DeferredItem<PowerConnectorWireItem> HV_WIRE =
            ITEMS.register("hv_wire", () -> new PowerConnectorWireItem(PowerConnectorTier.HV, new Item.Properties()));

    /** 特高压导线（连 uhv_connector ↔ uhv_connector，≤ 48 格，≤ 4 链接/端）。 */
    public static final DeferredItem<PowerConnectorWireItem> UHV_WIRE =
            ITEMS.register("uhv_wire", () -> new PowerConnectorWireItem(PowerConnectorTier.UHV, new Item.Properties()));

    /**
     * 高压导线轴（{@code hv_wire_spool}）—— 已装高压导线，手持右键两个 hv_connector 建链；
     * 生存消耗 1 个返空线轴（{@code createaddition:spool}），创造不消耗。
     */
    public static final DeferredItem<PowerConnectorSpoolItem> HV_WIRE_SPOOL =
            ITEMS.register("hv_wire_spool",
                    () -> new PowerConnectorSpoolItem(PowerConnectorTier.HV, new Item.Properties().stacksTo(64)));

    /**
     * 特高压导线轴（{@code uhv_wire_spool}）—— 已装特高压导线，手持右键两个 uhv_connector 建链；
     * 生存消耗 1 个返空线轴（{@code createaddition:spool}），创造不消耗。
     */
    public static final DeferredItem<PowerConnectorSpoolItem> UHV_WIRE_SPOOL =
            ITEMS.register("uhv_wire_spool",
                    () -> new PowerConnectorSpoolItem(PowerConnectorTier.UHV, new Item.Properties().stacksTo(64)));

    /** 连接器共用 BE 类型（绑定 hv_connector + uhv_connector）。 */
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<PowerConnectorBlockEntity>> CONNECTOR_BE =
            BE_TYPES.register("power_connector",
                    () -> BlockEntityType.Builder.of(PowerConnectorBlockEntity::new,
                            HV_CONNECTOR.get(), UHV_CONNECTOR.get()).build(null));

    /** 本家族全部物品（创造栏 / 自测）。 */
    public static final List<DeferredItem<?>> ALL_ITEMS = List.of(
            HV_CONNECTOR_ITEM, UHV_CONNECTOR_ITEM, HV_WIRE, UHV_WIRE, HV_WIRE_SPOOL, UHV_WIRE_SPOOL);

    /**
     * 连接器方块（表面贴装小接线柱，第 4 版）：金属声、需镐、活塞推不动；
     * {@code noCollission} + {@code noOcclusion}（小柱体不挡路、不遮光，选取框 = 小 VoxelShape）。
     */
    private static BlockBehaviour.Properties connectorProperties() {
        return BlockBehaviour.Properties.of()
                .mapColor(MapColor.METAL)
                .strength(3.0F, 6.0F)
                .requiresCorrectToolForDrops()
                .sound(SoundType.METAL)
                .noCollission()
                .noOcclusion()
                .pushReaction(PushReaction.BLOCK);
    }

    /** 某电压等级对应的导线物品。 */
    public static Item wireItem(PowerConnectorTier tier) {
        return (tier == PowerConnectorTier.UHV ? UHV_WIRE : HV_WIRE).get();
    }

    /** 某电压等级对应的<b>已装导线轴</b>物品（建链消耗 / 拆链返还用）。 */
    public static Item spoolItem(PowerConnectorTier tier) {
        return (tier == PowerConnectorTier.UHV ? UHV_WIRE_SPOOL : HV_WIRE_SPOOL).get();
    }

    /**
     * 挂到 mod 总线上（由 {@code UnitOperations} 构造调用一次）。
     *
     * @param bus mod 事件总线
     */
    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
        ITEMS.register(bus);
        BE_TYPES.register(bus);
    }
}

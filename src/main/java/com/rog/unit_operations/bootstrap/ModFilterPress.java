/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.FilterPressBottomBlock;
import com.rog.unit_operations.block.FilterPressTopBlock;
import com.rog.unit_operations.blockentity.FilterPressBlockEntity;

import net.minecraft.core.registries.Registries;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.material.PushReaction;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.capabilities.RegisterCapabilitiesEvent;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * <b>稀土 3a-1：压滤机（1×1×2 板框）+ 基础稀土物品</b> —— 自包含的一支注册器。
 *
 * <h2>🔴 注册内容（一块机器 + 两件物品）</h2>
 * <ul>
 *   <li>方块：{@code filter_press_bottom}（控制器 + BE）、{@code filter_press_top}
 *       （结构件，无 BE）；</li>
 *   <li>物品：两块的方块物品 + {@code filter_cloth}（滤布）+ {@code filter_cake}（滤饼）；</li>
 *   <li>BE 类型：{@code filter_press}（只服务底块）。</li>
 * </ul>
 * 两个稀土流体（{@code rare_earth_leachate} / {@code rare_earth_filtrate}）与它们的桶
 * 仍登记在 {@link com.rog.unit_operations.fluid.ModFluids} / {@link ModItems} ——
 * 那是全工程流体 / 桶的统一写口，本类不另开一份。
 *
 * <h2>🔴 顺序：方块 → 物品 → BE 类型</h2>
 * <ul>
 *   <li>物品的工厂读方块句柄 ⇒ 方块先注册；</li>
 *   <li>BE 类型的 {@code Builder.of(...)} 读底块句柄 ⇒ 方块先注册；</li>
 *   <li>{@code DeferredRegister.register(bus)} 是<b>立即</b>把条目交给注册表的。</li>
 * </ul>
 *
 * <h2>🔴 能力按面分派（漏登记是静默的）</h2>
 * {@link #registerCapabilities} 只注册两条：物品 / 流体。真正的面门控在
 * {@link FilterPressBlockEntity#itemHandlerFor} / {@link #fluidHandlerFor}，
 * 判据住在纯类 {@code FilterPressPorts}。
 * <ul>
 *   <li>物品：顶 / 前滤布进、前 / 底滤饼出；</li>
 *   <li>流体：左浆料进（只 fill）、右滤液出（只 drain）；</li>
 *   <li>能量：<b>不注册</b>（压滤机只吃应力，不接 FE）。</li>
 * </ul>
 * 漏登记的症状：漏斗「放上去就是不进」、管道「接上就是不连」—— 都不报错。
 *
 * <h2>🔴 退役（2026-11-23 务实版）</h2>
 * 用户确认自定义 1×1×2 板框压滤机在游戏内实装成本过高 ⇒ 改用 Create 的
 * {@code create:compacting} 配方（旧过渡做法，2026-12-28 已退役；压滤改走板框压滤机
 * filter_press，3×2×3 正式多方块 + 机器配方 re_filter_press）。
 * 本类<b>不再被 {@code UnitOperations} 注册</b>：方块 / 方块物品 / BE 类型都不出现在
 * 注册表里，创造栏 / JEI / 配方也不再引用它。
 * <p>🔴 代码<b>保留</b>并标 {@link Deprecated}，供以后可选复活；{@code filter_cloth} /
 * {@code filter_cake} 已迁到 {@link ModRareEarthItems}（id 不变，仍然注册）。
 * 本类现在只作为「退役实现」的容器，不要在新的配方 / 机器里引用它。
 */
@Deprecated
public final class ModFilterPress {

    private ModFilterPress() {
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

    /** 压滤机底块（控制器 + BE）。 */
    public static final DeferredBlock<FilterPressBottomBlock> BOTTOM =
            BLOCKS.register("filter_press_bottom",
                    () -> new FilterPressBottomBlock(machineProperties()));

    /** 压滤机顶块（液压压头 + 背轴的结构件，无 BE）。 */
    public static final DeferredBlock<FilterPressTopBlock> TOP =
            BLOCKS.register("filter_press_top",
                    () -> new FilterPressTopBlock(machineProperties()));

    /**
     * 压滤机底块的 BE 类型（只服务底块）。
     *
     * <p>🔴 顶块<b>不进</b>这张表：它是无 BE 的结构件。把顶块塞进来会得到一个
     * 「放在顶块上也能拿到 BE」的假象，而顶块的 {@code newBlockEntity} 并不存在。
     */
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<FilterPressBlockEntity>> BE =
            BE_TYPES.register("filter_press",
                    () -> BlockEntityType.Builder.of(FilterPressBlockEntity::new, BOTTOM.get())
                            .build(null));

    /** 金属机件口径：石级硬度 / 需镐 / 金属声 / 活塞推不动 / 非红石导体。 */
    private static BlockBehaviour.Properties machineProperties() {
        return BlockBehaviour.Properties.of()
                .mapColor(MapColor.METAL)
                .strength(3.5F, 6.0F)
                .requiresCorrectToolForDrops()
                .sound(SoundType.METAL)
                .pushReaction(PushReaction.BLOCK)
                .noOcclusion();   // 背面轴 / 端口 / 压头凸出格体，去掉它避免邻居错误剔除
    }

    /**
     * 把方块 / 物品 / BE 类型挂到 <b>mod 事件总线</b>上（顺序不能反）。
     * <b>由 {@code UnitOperations} 构造调用一次。</b>
     *
     * @param bus mod 事件总线
     */
    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
        ITEMS.register(bus);
        BE_TYPES.register(bus);
    }

    /**
     * <b>本模组的压滤机能力注册</b>（mod 总线上的 {@code RegisterCapabilitiesEvent}）。
     *
     * <p>只登记两条：物品 / 流体。两条都转发到 BE 的面分派方法；面门控的真值表在
     * 纯类 {@code FilterPressPorts}。<b>不登记能量</b> —— 压滤机不吃 FE。
     *
     * <p>🔴 漏登记的后果是静默的：没有任何日志、方块也能正常放下，只是漏斗 / 管道
     * 永远接不上。
     *
     * @param event 能力注册事件（mod 总线）
     */
    public static void registerCapabilities(RegisterCapabilitiesEvent event) {
        event.registerBlockEntity(
                Capabilities.ItemHandler.BLOCK,
                BE.get(),
                (be, side) -> be.itemHandlerFor(side));
        event.registerBlockEntity(
                Capabilities.FluidHandler.BLOCK,
                BE.get(),
                (be, side) -> be.fluidHandlerFor(side));
    }
}

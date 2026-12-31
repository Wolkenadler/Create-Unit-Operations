/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.mojang.serialization.Codec;
import com.rog.unit_operations.UnitOperations;

import net.minecraft.core.component.DataComponentType;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.codec.ByteBufCodecs;

import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.fluids.SimpleFluidContent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * <b>本模组的数据组件（DataComponent）登记处</b> —— 本版六个：
 * <b>气瓶里装的那份流体</b>（{@code unit_operations:fluid_content}）、
 * <b>制程档位</b>（{@code unit_operations:tech_tier}）、
 * <b>光刻层号</b>（{@code unit_operations:wafer_layer}）、
 * <b>储能电池电量</b>（{@code unit_operations:battery_charge}）、
 * <b>装订书档位</b>（{@code unit_operations:binding_tier}）、
 * <b>装订书取向</b>（{@code unit_operations:binding_orientation}）。
 *
 * <h2>🔴 为什么气瓶需要一个数据组件</h2>
 * 气瓶 = 「气体的桶」：同一个物品 id，装什么气<b>由内容决定</b>（不是两个物品）。
 * 内容存在 {@link SimpleFluidContent} 里，落地在物品栈的数据组件上；
 * 气瓶的流体能力 {@code GasBottleFluidHandler} 就读写这一个组件。
 *
 * <h2>🔴 为什么档位 / 层号也要组件（2026-11-21 写实重制）</h2>
 * 掩模中间件、裸片 / 贴片件 / 键合件 / 塑封件是<b>同一件物品</b>在不同制程档下流转；
 * 晶圆则在 1..4 层之间循环。用「四个独立物品」会把「档位」抄成 4 份 id，
 * 配方与 JEI 都要跟着分叉 ⇒ 用一个 int 组件，物品只有一件。
 * <ul>
 *   <li>{@link #TECH_TIER}：0..3（{@code -1} = 未标记，读取方回落到「没有档位」）；</li>
 *   <li>{@link #WAFER_LAYER}：1..4（{@code 0} = 未标记）。</li>
 * </ul>
 *
 * <h2>🔴 为什么要能序列化 + 同步</h2>
 * <ul>
 *   <li>{@code persistent(CODEC)} —— 不写，存档一读那瓶气 / 那一档就没了。</li>
 *   <li>{@code networkSynchronized(STREAM_CODEC)} —— 不写，客户端拿不到内容 ⇒
 *       物品名后缀（{@code · 6μm}）与 GUI 读数都不会出现。</li>
 * </ul>
 *
 * <p>⚠️ 它走 {@code DeferredRegister}，所以要在 {@code UnitOperations} 构造期挂到
 * <b>mod 总线</b>；且必须<b>早于</b>任何引用它的能力登记 / 物品注册。
 */
public final class ModDataComponents {

    /** 工具类，不许实例化。 */
    private ModDataComponents() {
    }

    /** 数据组件注册器。 */
    public static final DeferredRegister.DataComponents DATA_COMPONENTS =
            DeferredRegister.createDataComponents(Registries.DATA_COMPONENT_TYPE, UnitOperations.MODID);

    /**
     * <b>气瓶内容物</b>（{@code unit_operations:fluid_content}）—— 一份流体。
     *
     * <p>读写它的两处：气瓶的流体能力（{@code GasBottleFluidHandler}）。
     */
    public static final DeferredHolder<DataComponentType<?>, DataComponentType<SimpleFluidContent>> FLUID_CONTENT =
            DATA_COMPONENTS.registerComponentType("fluid_content",
                    b -> b.persistent(SimpleFluidContent.CODEC)
                            .networkSynchronized(SimpleFluidContent.STREAM_CODEC));

    /**
     * <b>制程档位</b>（{@code unit_operations:tech_tier}）—— int，缺省 {@code -1}。
     *
     * <p>用在：涂胶晶圆（第 2 层起）、掩模中间件、裸片 / 贴片 / 键合 / 塑封件。
     * 读取口径见 {@code ModFabItems#tierOf(ItemStack)}（缺失 → {@code -1}）。
     */
    public static final DeferredHolder<DataComponentType<?>, DataComponentType<Integer>> TECH_TIER =
            DATA_COMPONENTS.registerComponentType("tech_tier",
                    b -> b.persistent(Codec.INT)
                            .networkSynchronized(ByteBufCodecs.VAR_INT));

    /**
     * <b>光刻层号</b>（{@code unit_operations:wafer_layer}）—— int，缺省 {@code 0}。
     *
     * <p>用在：涂胶 / 曝光 / 显影 / 刻蚀 / 图案化晶圆。
     * 读取口径见 {@code ModFabItems#layerOf(ItemStack)}（缺失 → {@code 0}）。
     */
    public static final DeferredHolder<DataComponentType<?>, DataComponentType<Integer>> WAFER_LAYER =
            DATA_COMPONENTS.registerComponentType("wafer_layer",
                    b -> b.persistent(Codec.INT)
                            .networkSynchronized(ByteBufCodecs.VAR_INT));

    /**
     * <b>电池电量组件的持久化 / 同步 Codec</b>（long）。
     *
     * <p>2026-12-30 long 化：合并柱体拆块份额可超过 {@link Integer#MAX_VALUE}（T7/T8 大池），
     * 组件改存 {@code long}。
     */
    private static final Codec<Long> BATTERY_CHARGE_CODEC = Codec.LONG;

    /**
     * <b>储能电池电量</b>（{@code unit_operations:battery_charge}）—— long（FE），缺省 {@code 0}。
     *
     * <p>🔴 设计定稿 {@code 预览/储能电池-20261229/设计.md} §5.3「拆下带电」：
     * 电池方块破坏 / 中键 / 放置三处读写本组件（0 <b>不写</b> ⇒ 空电可堆叠；
     * 不同电量 = 组件值不同 ⇒ 不堆叠）。存 {@code long}（合并池拆下份额可超过 int，
     * 如 T7/T8 大池）；网络同步用 {@code VAR_LONG}。
     * <p>读取口径：{@code BatteryBlock}/{@code BatteryBlockItem} 读到 null 当 0，
     * 并按所在档位 {@code clampCharge(long)} 夹到 {@code [0, capacity]}（防越界 / 旧版本）。
     */
    public static final DeferredHolder<DataComponentType<?>, DataComponentType<Long>> BATTERY_CHARGE =
            DATA_COMPONENTS.registerComponentType("battery_charge",
                    b -> b.persistent(BATTERY_CHARGE_CODEC)
                            .networkSynchronized(ByteBufCodecs.VAR_LONG));

    /**
     * <b>装订书档位</b>（{@code unit_operations:binding_tier}）—— int 0–4。
     *
     * <p>附魔书系统（旧世界遗产）：0 = 基础（0.1%）、1 = 档 I（0.4%）、2 = 档 II（1.0%）、
     * 3 = 档 III（2.5%）、4 = 档 IV（5.0%）。只记录本次成功装订所用的档位、供 tooltip 显示，
     * <b>不影响开封</b>；由动力合成概率抽卡成功时写入（失败产物是普通书、不写组件）。
     * <p>persistent + network 同步：存档不丢、客户端 tooltip 能读到（{@code BindingBookItem#appendHoverText}）。
     */
    public static final DeferredHolder<DataComponentType<?>, DataComponentType<Integer>> BINDING_TIER =
            DATA_COMPONENTS.registerComponentType("binding_tier",
                    b -> b.persistent(Codec.INT)
                            .networkSynchronized(ByteBufCodecs.VAR_INT));

    /**
     * <b>装订书取向</b>（{@code unit_operations:binding_orientation}）—— String：
     * {@code combat}（战斗）/ {@code tools}（工具）/ {@code other}（其他）。
     *
     * <p>🔴 <b>缺省不存在 = 未取向</b>（不设默认值）：未取向的装订书不能开封，右键提示
     * {@code message.unit_operations.binding_book.no_orientation} 且不消耗；
     * 取向由原版锻造台三条 {@code smithing_transform} 配方写进结果组件（基底上的
     * {@code binding_tier} 随 {@code transmuteCopy} 保留）。
     * <p>用 String + {@code Codec.STRING}：数据包 JSON 的 {@code result.components} 直接写
     * {@code "unit_operations:binding_orientation": "combat"}，无需枚举序列化映射。
     * 读取方一律经 {@code BindingBalance.isKnownOrientation} 校验（非法值按未取向处理）。
     */
    public static final DeferredHolder<DataComponentType<?>, DataComponentType<String>> BINDING_ORIENTATION =
            DATA_COMPONENTS.registerComponentType("binding_orientation",
                    b -> b.persistent(Codec.STRING)
                            .networkSynchronized(ByteBufCodecs.STRING_UTF8));

    /**
     * 把数据组件挂到 <b>mod 事件总线</b>上。<b>由 {@code UnitOperations} 构造调用一次。</b>
     *
     * @param modBus mod 事件总线（<b>不是</b> {@code NeoForge.EVENT_BUS}）
     */
    public static void register(IEventBus modBus) {
        DATA_COMPONENTS.register(modBus);
    }
}

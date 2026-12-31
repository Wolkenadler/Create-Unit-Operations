/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.fluid.ModFluids;
import com.rog.unit_operations.bootstrap.ModDataComponents;
import com.rog.unit_operations.fluid.GasBottleFluidHandler;

import net.minecraft.ChatFormatting;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;

import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.entity.player.ItemTooltipEvent;
import net.neoforged.neoforge.fluids.FluidStack;
import net.neoforged.neoforge.fluids.SimpleFluidContent;

/**
 * <b>把「瓶里是什么气、还有多少」写进气瓶（物品形态）的预览（tooltip）</b>。
 *
 * <h2>🔴 为什么必须补（用户 2026-10-03 原话）</h2>
 * 「<b>护目镜要能看见里面是什么气体，还有多少</b>，因为<b>气体的扩散需要时间</b>」。
 * 物品形态的气瓶<b>气种</b>已由 {@code neoforge:fluid_container} 模型按内容着色表达
 * （窗口会变色），但<b>存量数字</b>在物品上<b>看不到</b>，气种也只是一层颜色，
 * 读不出名字 ⇒ 补「气种 + 存量」两行。
 * <p>🔴 <b>2026-10-03 追加：混合气的「成分明细」</b>（见 {@link ModFluids#addCompositionLines}）——
 * 只显示「混合气 / 1000 mB」看不出配比（用户原话「能看出来里面有什么气体」）。
 * 纯气 / 无成分 ⇒ 那一份共用实现自己直接 return ⇒ <b>氯/氢/氧的 tooltip 与加它之前逐字相同</b>。
 *
 * <h2>🔴 数据从哪来：气瓶的内容就是那一个数据组件</h2>
 * 气瓶物品的流体能力 {@link GasBottleFluidHandler} 把内容落在
 * {@link ModDataComponents#FLUID_CONTENT}（{@code SimpleFluidContent}）这一个组件上，
 * 且该组件 {@code networkSynchronized} ⇒ <b>客户端拿得到</b>。
 * 本类只读它，不另开任何同步通道 —— 单一真值源。
 *
 * <h2>🔴 为什么走事件，而不是覆写 {@code Item#appendHoverText}</h2>
 * 与 {@link MachineStressTooltip} 同一条口径：气瓶是普通 {@code Item}（不是
 * {@code BucketItem}，用户明确定过「气体别做桶」），覆写要造子类 + 改注册面；
 * {@link ItemTooltipEvent} 是唯一不动注册面的落点，且覆盖背包 / 容器 / JEI 四条路。
 *
 * <h2>🔴 判据用物品 id，不用 {@code instanceof}</h2>
 * 与 {@link MachineStressTooltip} 同理：{@code instanceof Item} 会命中全 Minecraft。
 *
 * <h2>⚠️ 本工程禁用 {@code \n}</h2>
 * 会显示成字形 "LF"（{@code ␊}）⇒ <b>一行一次 {@code tooltip.add(...)}</b>，
 * 绝不把两行拼进一个字符串。
 *
 * @see MachineStressTooltip 本工程唯一的同形态先例（{@code @EventBusSubscriber} + 事件）
 */
@EventBusSubscriber(modid = UnitOperations.MODID, value = Dist.CLIENT)
public final class GasBottleItemTooltip {

    /** 要挂这两行的物品 id —— 只有气瓶（物品形态）。 */
    private static final ResourceLocation GAS_BOTTLE =
            ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "gas_bottle");

    /** 「气体」标签键（中英各一条）。 */
    private static final String GAS_KEY = "tooltip.unit_operations.gas_bottle.item.gas";

    /** 「存量」标签键（中英各一条）。 */
    private static final String AMOUNT_KEY = "tooltip.unit_operations.gas_bottle.item.amount";

    /** 空瓶那一句（中英各一条）—— 明确写「空」，不显示 {@code 0 / 1000} 蒙混过去。 */
    private static final String EMPTY_KEY = "tooltip.unit_operations.gas_bottle.item.empty";

    /** 工具类，不许实例化。 */
    private GasBottleItemTooltip() {
    }

    /**
     * <b>往气瓶的物品预览里补两行：气种 + 存量</b>（game bus，仅客户端）。
     *
     * <p>⚠️ 本方法会在「没有玩家」的场合被调到（启动期建搜索树）⇒ 一个字都不许读玩家、
     * 也不许读 {@code level}（只读物品栈上的数据组件，那是安全的）。
     *
     * @param event 物品 tooltip 事件
     */
    @SubscribeEvent
    public static void onItemTooltip(ItemTooltipEvent event) {
        ItemStack stack = event.getItemStack();
        if (stack.isEmpty()) {
            return;
        }
        if (!GAS_BOTTLE.equals(BuiltInRegistries.ITEM.getKey(stack.getItem()))) {
            return;
        }
        SimpleFluidContent content = stack.get(ModDataComponents.FLUID_CONTENT.get());
        if (content == null || content.isEmpty()) {
            // 空瓶：一句明确的「空」，不显示 0 / 1000 那种要靠人脑补的数。
            event.getToolTip().add(Component.translatable(GAS_KEY).withStyle(ChatFormatting.GRAY)
                    .append(Component.literal(": ").withStyle(ChatFormatting.GRAY))
                    .append(Component.translatable(EMPTY_KEY).withStyle(ChatFormatting.DARK_GRAY)));
            return;
        }
        FluidStack shown = content.copy();
        // 第一行：气种（氯气 / 氢气 / 氧气 …）。
        event.getToolTip().add(Component.translatable(GAS_KEY).withStyle(ChatFormatting.GRAY)
                .append(Component.literal(": ").withStyle(ChatFormatting.GRAY))
                .append(shown.getHoverName().copy().withStyle(ChatFormatting.AQUA)));
        // 第二行：存量 mB —— 容量取自物品形态的权威常量（GasBottleFluidHandler.CAPACITY）。
        event.getToolTip().add(Component.translatable(AMOUNT_KEY).withStyle(ChatFormatting.GRAY)
                .append(Component.literal(": ").withStyle(ChatFormatting.GRAY))
                .append(Component.literal(shown.getAmount() + " / "
                        + GasBottleFluidHandler.CAPACITY + " mB").withStyle(ChatFormatting.AQUA)));
        // 第三段：**混合气才有**的成分明细（「里面是什么气、各多少」）。
        //   🔴 复用现成的**共用实现** ModFluids.addCompositionLines —— 收集室 / 气瓶方块 /
        //      池子与这里共用同一份，本类<b>不</b>再写第二份解析（javadoc 原文「不许再写第二份」）。
        //      它自己就是 `compositionOf(gas)` + 逐气 `mbOf(id, total)`。
        //   🔴 **纯气 / 无成分 ⇒ 它内部直接 return**（一行都不加）⇒ 氯/氢/氧的 tooltip 与
        //      加这一行之前<b>逐字相同</b>（回归面）。
        //   🔴 本工程禁用 `\n`：每一行由它内部逐次 forGoggles 加，不拼多行串。
        ModFluids.addCompositionLines(event.getToolTip(), shown);
    }
}

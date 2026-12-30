/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

import java.util.ArrayList;
import java.util.List;

/**
 * <b>30-B3 剩余部分：贵金属链 + 基岩-金复合体</b>（2026-11-23）—— 6 件普通物品，无方块。
 *
 * <h2>🔴 为什么独立成表</h2>
 * 贵金属链是 {@code anode_slime}（铜电解副产）的下游消费者，属于稀土/贵金属这一支的
 * 收尾，不是 12 矿产物、也不是 30-C 工业岩石。照 {@link ModRareEarthItems} /
 * {@link ModSmeltSlags} 的做法自包含一个物品注册器，不往 {@link ModItems} 里塞。
 * 旧 id 一件不动，30-C 与倍矿 A 的 id 一件不碰。
 *
 * <h2>🔴 复用现有机器，不新增机器 / 配方类型</h2>
 * <pre>
 * anode_slime + 硫酸 500 + 氯气 500（mixing + heated，chemistry_pool / 工作盆）
 *   → precious_metal_concentrate
 * precious_metal_concentrate + 氢气 1000（mixing + heated）
 *   → platinum_ingot + 50% palladium_ingot + 15% rhodium_ingot + 8% iridium_ingot
 * bedrock_alloy_ingot + gold_block + ndfeb_magnet + platinum_ingot
 *   + palladium_ingot + nickel_superalloy_ingot（create:mechanical_crafting，5×5）
 *   → bedrock_gold_composite
 * </pre>
 * 氯气 / 氢气走现有自建气体管网；{@code chemistry_pool} 输入罐已挂
 * {@code GasHandlers.GAS_HANDLER}，不新造气体 / 机器 / recipe 类型。
 * 4 个产出正好在 Create 盆地 4 产出上限内。
 *
 * <h2>🔴 {@code bedrock_gold_composite} 是终局材料</h2>
 * 允许没有下游消费者；镜头文案（用途）走 {@code appendHoverText} 的 lang 键
 * {@code tooltip.unit_operations.bedrock_gold_composite.desc}。
 *
 * <h2>🔴 声明口径</h2>
 * {@link #PRODUCT_IDS} 必须是 {@code String[]}（不是 {@code List}）：
 * {@code 工具/check_lang_keys.py} 按「数组 → for 循环变量 → 注册实参」解析注册面；
 * 写 {@code List.of(...)} 会让它解析不出 id 而 fail-closed（exit 2）。
 * 理由与 {@link ModOres#PRODUCT_IDS} 完全一致。
 */
public final class ModPreciousMetals {

    private ModPreciousMetals() {
    }

    /** 物品注册器（6 件普通物品）。 */
    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    /**
     * <b>6 件物品</b>，顺序 = 创造栏 / 生成器 / 自测：
     * <pre>
     * 贵金属链：精矿 → 铂锭 → 钯锭 → 铑锭 → 铱锭
     * 终局：基岩-金复合体
     * </pre>
     */
    public static final String[] PRODUCT_IDS = {
            "precious_metal_concentrate",
            "platinum_ingot", "palladium_ingot", "rhodium_ingot", "iridium_ingot",
            "bedrock_gold_composite"};

    /** 创造栏 / 自测循环用的 6 件句柄（顺序 = {@link #PRODUCT_IDS}）。 */
    public static final List<DeferredItem<Item>> PRODUCT_ITEMS = new ArrayList<>();

    static {
        for (String productId : PRODUCT_IDS) {
            if ("bedrock_gold_composite".equals(productId)) {
                // 终局材料：带一行 lang 用途文案（见 TerminalCompositeItem）。
                PRODUCT_ITEMS.add(ITEMS.register(productId,
                        () -> new TerminalCompositeItem(new Item.Properties())));
            } else {
                PRODUCT_ITEMS.add(ITEMS.registerSimpleItem(productId,
                        new Item.Properties()));
            }
        }
    }

    /**
     * 终局材料物品：只多一行静态说明（{@code tooltip.unit_operations.
     * bedrock_gold_composite.desc}），不参与任何机器 / 配方类型。
     */
    static final class TerminalCompositeItem extends Item {

        TerminalCompositeItem(Item.Properties properties) {
            super(properties);
        }

        @Override
        public void appendHoverText(ItemStack stack, Item.TooltipContext context,
                                    List<Component> tooltip, TooltipFlag flag) {
            tooltip.add(Component.translatable(
                    "tooltip.unit_operations.bedrock_gold_composite.desc")
                    .withStyle(ChatFormatting.GRAY));
        }
    }

    /**
     * 挂到 mod 总线上（由 {@link UnitOperations} 构造调用一次）。
     * <p>⚠️ 必须排在自定义配方（{@code ModRecipes}）之前：配方数据包加载时
     * 按名反查这些物品。
     *
     * @param bus mod 事件总线
     */
    public static void register(IEventBus bus) {
        ITEMS.register(bus);
    }
}

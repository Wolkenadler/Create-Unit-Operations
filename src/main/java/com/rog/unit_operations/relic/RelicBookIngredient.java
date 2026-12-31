/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.relic;

import java.util.stream.Stream;

import com.mojang.serialization.MapCodec;
import com.rog.unit_operations.UnitOperations;

import net.minecraft.core.Holder;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.tags.TagKey;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.ItemEnchantments;
import net.neoforged.neoforge.common.crafting.ICustomIngredient;
import net.neoforged.neoforge.common.crafting.IngredientType;

/**
 * <b>自定义 Ingredient {@code unit_operations:relic_book}</b> —— 只匹配“含本模组遗物附魔”的
 * 原版附魔书（动力锯拆书 {@code saw_relic_book} 的输入，100 刻 → 残卷×1）。
 *
 * <h2>🔴 匹配口径</h2>
 * <ul>
 *   <li>物品必须是 {@code minecraft:enchanted_book}；</li>
 *   <li>读取 {@code minecraft:stored_enchantments}，只要其中<b>任意一条</b>附魔属于附魔标签
 *       {@code #unit_operations:relic_book_enchantments}（18 条自定义附魔，ranged-core 建标签），
 *       任意等级都匹配（含铁砧合出的多附魔书 —— 一本仍只拆出 1 张残卷）；</li>
 *   <li>原版附魔书、其他模组附魔书、普通书 / 书与笔 / 成书等一律不匹配。</li>
 * </ul>
 * <p>用标签而不是硬编码 18 个 id；标签在运行时由数据包加载，未加载时视为不匹配（不会误拆原版书）。
 * <p>{@link #getItems()} 只用于 JEI / 列表展示（返回一本空的原版附魔书作占位）；
 * {@link #isSimple()} 为 {@code false}，匹配一律走 {@link #test(ItemStack)}（组件感知）。
 * <p>类型 {@link #TYPE} 由 {@link RelicRegistries} 登记到
 * {@code NeoForgeRegistries.INGREDIENT_TYPES}，JSON 写法：
 * {@code "ingredients": [{"type": "unit_operations:relic_book"}]}。
 */
public record RelicBookIngredient() implements ICustomIngredient {

    /** 无参单例（JSON 没有额外字段，Codec / StreamCodec 都是 unit）。 */
    public static final RelicBookIngredient INSTANCE = new RelicBookIngredient();

    /** 附魔标签：18 条遗物附魔（ranged-core 的 {@code data/unit_operations/tags/enchantment/relic_book_enchantments.json}）。 */
    public static final TagKey<Enchantment> RELIC_BOOK_ENCHANTMENTS =
            TagKey.create(Registries.ENCHANTMENT,
                    ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "relic_book_enchantments"));

    /** JSON 编解码：无字段，直接返回单例。 */
    public static final MapCodec<RelicBookIngredient> CODEC = MapCodec.unit(INSTANCE);

    /** 网络同步：无字段。{@code isSimple() = false} 时需要流编解码（类型登记用）。 */
    public static final StreamCodec<RegistryFriendlyByteBuf, RelicBookIngredient> STREAM_CODEC =
            StreamCodec.unit(INSTANCE);

    /** 注册用类型实例（在 {@link RelicRegistries} 登记到 INGREDIENT_TYPES）。 */
    public static final IngredientType<RelicBookIngredient> TYPE = new IngredientType<>(CODEC, STREAM_CODEC);

    @Override
    public boolean test(ItemStack stack) {
        if (stack == null || stack.isEmpty() || !stack.is(Items.ENCHANTED_BOOK)) {
            return false;
        }
        ItemEnchantments stored = stack.getOrDefault(DataComponents.STORED_ENCHANTMENTS, ItemEnchantments.EMPTY);
        for (Holder<Enchantment> enchantment : stored.keySet()) {
            if (enchantment.is(RELIC_BOOK_ENCHANTMENTS)) {
                return true;
            }
        }
        return false;
    }

    /** 展示用占位（实际可匹配的附魔书随组件变化，不穷举）。 */
    @Override
    public Stream<ItemStack> getItems() {
        return Stream.of(new ItemStack(Items.ENCHANTED_BOOK));
    }

    /** 组件感知：必须走 {@link #test(ItemStack)}，不能只按物品类型批量匹配。 */
    @Override
    public boolean isSimple() {
        return false;
    }

    @Override
    public IngredientType<?> getType() {
        return TYPE;
    }
}

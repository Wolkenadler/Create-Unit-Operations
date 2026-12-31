/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.relic;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.rog.unit_operations.bootstrap.ModItems;

import it.unimi.dsi.fastutil.objects.ObjectArrayList;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.storage.loot.LootContext;
import net.minecraft.world.level.storage.loot.predicates.LootItemCondition;
import net.neoforged.neoforge.common.loot.IGlobalLootModifier;
import net.neoforged.neoforge.common.loot.LootModifier;

/**
 * <b>遗迹箱子 · 残卷掉落的 Global Loot Modifier</b>（NeoForge 21.1.250 Global Loot Modifier）。
 *
 * <h2>🔴 口径（2026-12-31 附魔书方案 §7.2）</h2>
 * 仅服务端；在原有战利品之外<b>追加</b>一次独立判定（不改原版箱子表）：
 * <ul>
 *   <li>高危结构（远古城市 / 试炼密室 / 末地城）：每箱 12%；</li>
 *   <li>普通结构（要塞 / 地牢 / 废弃矿井 / 林地府邸 / 沙漠神殿）：每箱 8%；</li>
 *   <li>命中时追加 1 张 {@code unit_operations:relic_scroll}；每个箱子独立判定、最多 1 张；</li>
 *   <li><b>不受幸运影响</b>：用 {@code context.getRandom()}（服务端随机源），不读
 *       {@code context.getLuck()}。</li>
 * </ul>
 *
 * <h2>🔴 JSON 结构（已核 NeoForge 21.1.250 源码）</h2>
 * 注册表：{@code NeoForgeRegistries.Keys.GLOBAL_LOOT_MODIFIER_SERIALIZERS}，类型 id
 * {@code unit_operations:relic_scroll_ruins}（{@link RelicRegistries} 登记）。
 * <ul>
 *   <li>{@code data/neoforge/loot_modifiers/global_loot_modifiers.json} 的 {@code entries}
 *       列出 9 个修改器文件（每个战利品表一个：试炼密室有 reward / reward_ominous 两张表）；</li>
 *   <li>每个修改器文件：
 *       {@code {"type": "unit_operations:relic_scroll_ruins", "conditions": [{"condition":
 *       "neoforge:loot_table_id", "loot_table_id": "minecraft:chests/..."}], "chance": 0.12}}。
 *       {@code conditions} 是 {@link LootModifier} 的战利品条件（由 {@code AllOfCondition} 判定），
 *       {@code neoforge:loot_table_id} 的条件类型在 NeoForge 的 {@code NeoForgeMod} 注册；
 *       加载条件用 {@code neoforge:conditions}（本实现不需要）。</li>
 * </ul>
 */
public class RelicScrollLootModifier extends LootModifier {

    /** 修改器序列化 codec：{@code conditions}（LootModifier 基类字段）+ {@code chance}（0–1）。 */
    public static final MapCodec<RelicScrollLootModifier> CODEC = RecordCodecBuilder.mapCodec(instance ->
            codecStart(instance)
                    .and(Codec.doubleRange(0.0D, 1.0D).fieldOf("chance")
                            .forGetter(RelicScrollLootModifier::chance))
                    .apply(instance, RelicScrollLootModifier::new));

    /** 该修改器每个匹配箱子的独立掉落概率（12% / 8%）。 */
    private final double chance;

    public RelicScrollLootModifier(LootItemCondition[] conditions, double chance) {
        super(conditions);
        this.chance = chance;
    }

    /** JSON 里的 {@code chance}（0–1）。 */
    public double chance() {
        return this.chance;
    }

    /**
     * 战利品条件已通过后执行：服务端按 {@code chance} 独立掷一次，命中追加 1 张残卷。
     * 不读幸运值；一个箱子只会调用一次本修改器（每个战利品表只有一条匹配条件），所以最多 1 张。
     */
    @Override
    protected ObjectArrayList<ItemStack> doApply(ObjectArrayList<ItemStack> generatedLoot,
                                                 LootContext context) {
        if (context.getLevel() == null || context.getLevel().isClientSide()) {
            return generatedLoot;
        }
        if (context.getRandom().nextDouble() < this.chance) {
            generatedLoot.add(new ItemStack(ModItems.RELIC_SCROLL.get()));
        }
        return generatedLoot;
    }

    @Override
    public MapCodec<? extends IGlobalLootModifier> codec() {
        return CODEC;
    }
}

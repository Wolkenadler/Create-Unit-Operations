/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import java.util.EnumMap;
import java.util.List;
import java.util.Map;
import java.util.function.Supplier;

import com.rog.unit_operations.UnitOperations;

import net.minecraft.core.Holder;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.tags.BlockTags;
import net.minecraft.tags.TagKey;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.ArmorMaterial;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Tier;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraft.world.level.block.Block;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * <b>六档金属装备的护甲材质（6 个）与工具等级（5 个）</b> —— 数值全部取自
 * {@link MetalGearBalance}（本类不写任何数值字面量）。
 *
 * <p>与 {@link ModMaterials} 同形：{@link DeferredRegister} 在 mod 构造期注册，
 * 由 {@link UnitOperations} 在<b>物品注册之前</b>调用 {@link #register(IEventBus)}。
 *
 * <p>护甲层贴图：{@code textures/models/armor/<material>_layer_1/2.png}，
 * 材质 id（Layer 名 = 注册 id）= {@code bronze} / {@code steel} / {@code stainless_steel} /
 * {@code titanium} / {@code nickel_superalloy} / {@code special_steel}。
 * <p>修复材料：青铜 → {@link ModEarlyGame#BRONZE_INGOT}，其余 → {@link ModMetalGear} 对应新锭。
 * <p>穿戴音效：青铜 / 钢 / 不锈钢 / 钛 / 镍基高温合金 = {@code ARMOR_EQUIP_IRON}；
 * 特种钢 = {@code ARMOR_EQUIP_NETHERITE}。
 */
public final class MetalGearMaterials {

    private MetalGearMaterials() {
    }

    /** 六档护甲材质注册器（注册名 = 材质 id = Layer 名）。 */
    public static final DeferredRegister<ArmorMaterial> ARMOR_MATERIALS =
            DeferredRegister.create(Registries.ARMOR_MATERIAL, UnitOperations.MODID);

    // =================================================================
    // 护甲材质（6 个）
    // =================================================================
    /** 青铜甲材质（P1；修复 = 青铜锭；无能力）。 */
    public static final DeferredHolder<ArmorMaterial, ArmorMaterial> BRONZE_ARMOR =
            armor("bronze", MetalGearBalance.BRONZE_ARMOR, SoundEvents.ARMOR_EQUIP_IRON,
                    () -> Ingredient.of(ModEarlyGame.BRONZE_INGOT.get()));
    /** 钢甲材质（P2；修复 = 钢锭；无能力）。 */
    public static final DeferredHolder<ArmorMaterial, ArmorMaterial> STEEL_ARMOR =
            armor("steel", MetalGearBalance.STEEL_ARMOR, SoundEvents.ARMOR_EQUIP_IRON,
                    () -> Ingredient.of(ModMetalGear.STEEL_INGOT.get()));
    /** 不锈钢甲材质（P2 晚；修复 = 不锈钢锭；无能力）。 */
    public static final DeferredHolder<ArmorMaterial, ArmorMaterial> STAINLESS_STEEL_ARMOR =
            armor("stainless_steel", MetalGearBalance.STAINLESS_STEEL_ARMOR, SoundEvents.ARMOR_EQUIP_IRON,
                    () -> Ingredient.of(ModMetalGear.STAINLESS_STEEL_INGOT.get()));
    /** 钛甲材质（P3；修复 = 钛锭；全套移速 +8% 在 {@link ModEvents}）。 */
    public static final DeferredHolder<ArmorMaterial, ArmorMaterial> TITANIUM_ARMOR =
            armor("titanium", MetalGearBalance.TITANIUM_ARMOR, SoundEvents.ARMOR_EQUIP_IRON,
                    () -> Ingredient.of(advancedItem("titanium_ingot")));
    /** 镍基高温合金甲材质（P3 晚；修复 = 镍基高温合金锭；全套火/岩浆减半在 {@link ModEvents}）。 */
    public static final DeferredHolder<ArmorMaterial, ArmorMaterial> NICKEL_SUPERALLOY_ARMOR =
            armor("nickel_superalloy", MetalGearBalance.NICKEL_SUPERALLOY_ARMOR, SoundEvents.ARMOR_EQUIP_IRON,
                    () -> Ingredient.of(advancedItem("nickel_superalloy_ingot")));
    /** 特种钢甲材质（P4；修复 = 特种钢锭；无能力、不防火）。 */
    public static final DeferredHolder<ArmorMaterial, ArmorMaterial> SPECIAL_STEEL_ARMOR =
            armor("special_steel", MetalGearBalance.SPECIAL_STEEL_ARMOR, SoundEvents.ARMOR_EQUIP_NETHERITE,
                    () -> Ingredient.of(ModEndgameItems.SPECIAL_STEEL_INGOT.get()));

    private static DeferredHolder<ArmorMaterial, ArmorMaterial> armor(String id,
                                                                      MetalGearBalance.ArmorSpec spec,
                                                                      Holder<SoundEvent> equipSound,
                                                                      Supplier<Ingredient> repair) {
        return ARMOR_MATERIALS.register(id, () -> new ArmorMaterial(
                defense(spec),
                spec.enchantmentValue(),
                equipSound,
                repair,
                List.of(new ArmorMaterial.Layer(
                        ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, id))),
                spec.toughness(),
                spec.knockbackResistance()));
    }

    /** 把 {@link MetalGearBalance.ArmorSpec} 的四部位防御装成 {@code ArmorMaterial} 要的 Map。 */
    private static Map<ArmorItem.Type, Integer> defense(MetalGearBalance.ArmorSpec spec) {
        Map<ArmorItem.Type, Integer> m = new EnumMap<>(ArmorItem.Type.class);
        m.put(ArmorItem.Type.HELMET, spec.helmetDefense());
        m.put(ArmorItem.Type.CHESTPLATE, spec.chestplateDefense());
        m.put(ArmorItem.Type.LEGGINGS, spec.leggingsDefense());
        m.put(ArmorItem.Type.BOOTS, spec.bootsDefense());
        m.put(ArmorItem.Type.BODY, spec.chestplateDefense());
        return m;
    }

    // =================================================================
    // 工具等级（5 个；青铜等级仍在 ModEarlyGame.BRONZE_TIER）
    // =================================================================
    /** 钢工具等级：钻石级挖掘（{@code INCORRECT_FOR_DIAMOND_TOOL}），修复 = 钢锭。 */
    public static final Tier STEEL_TIER = tier(MetalGearBalance.STEEL_TOOL,
            BlockTags.INCORRECT_FOR_DIAMOND_TOOL, () -> ModMetalGear.STEEL_INGOT.get());
    /** 不锈钢工具等级：钻石级挖掘，修复 = 不锈钢锭。 */
    public static final Tier STAINLESS_STEEL_TIER = tier(MetalGearBalance.STAINLESS_STEEL_TOOL,
            BlockTags.INCORRECT_FOR_DIAMOND_TOOL, () -> ModMetalGear.STAINLESS_STEEL_INGOT.get());
    /** 钛工具等级：钻石级挖掘，修复 = 钛锭。 */
    public static final Tier TITANIUM_TIER = tier(MetalGearBalance.TITANIUM_TOOL,
            BlockTags.INCORRECT_FOR_DIAMOND_TOOL, () -> advancedItem("titanium_ingot"));
    /** 镍基高温合金工具等级：下界合金级挖掘，修复 = 镍基高温合金锭。 */
    public static final Tier NICKEL_SUPERALLOY_TIER = tier(MetalGearBalance.NICKEL_SUPERALLOY_TOOL,
            BlockTags.INCORRECT_FOR_NETHERITE_TOOL, () -> advancedItem("nickel_superalloy_ingot"));
    /** 特种钢工具等级：下界合金级挖掘，修复 = 特种钢锭；逐件耐久由 5 个子类覆写。 */
    public static final Tier SPECIAL_STEEL_TIER = tier(MetalGearBalance.SPECIAL_STEEL_TOOL,
            BlockTags.INCORRECT_FOR_NETHERITE_TOOL, () -> ModEndgameItems.SPECIAL_STEEL_INGOT.get());

    private static Tier tier(MetalGearBalance.ToolSpec spec, TagKey<Block> incorrect,
                             Supplier<Item> repairItem) {
        return new Tier() {
            @Override
            public int getUses() {
                return spec.uses();
            }

            @Override
            public float getSpeed() {
                return spec.speed();
            }

            @Override
            public float getAttackDamageBonus() {
                return spec.attackDamageBonus();
            }

            @Override
            public TagKey<Block> getIncorrectBlocksForDrops() {
                return incorrect;
            }

            @Override
            public int getEnchantmentValue() {
                return spec.enchantmentValue();
            }

            @Override
            public Ingredient getRepairIngredient() {
                return Ingredient.of(repairItem.get());
            }
        };
    }

    /**
     * 按 id 从 {@link ModAdvancedMaterials#PRODUCT_ITEMS} 取既有锭（钛锭 / 镍基高温合金锭）——
     * 该类是循环注册，没有单独字段，这里按 id 查表而不是写死下标（顺序漂移也不会取错）。
     */
    private static Item advancedItem(String id) {
        for (var item : ModAdvancedMaterials.PRODUCT_ITEMS) {
            if (id.equals(item.getId().getPath())) {
                return item.get();
            }
        }
        throw new IllegalStateException("ModAdvancedMaterials.PRODUCT_ITEMS 缺少物品: " + id);
    }

    /** 在 mod 构造期挂载护甲材质注册器（须早于任何物品 / 配方引用）。 */
    public static void register(IEventBus bus) {
        ARMOR_MATERIALS.register(bus);
    }
}

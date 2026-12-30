/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.recipe;

import java.util.List;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.rog.unit_operations.block.ElectrolysisBalance;
import com.simibubi.create.content.processing.recipe.HeatCondition;

import net.minecraft.core.HolderLookup;
import net.minecraft.core.NonNullList;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraft.world.item.crafting.Recipe;
import net.minecraft.world.item.crafting.RecipeInput;
import net.minecraft.world.item.crafting.RecipeSerializer;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.level.Level;
import net.neoforged.neoforge.fluids.FluidStack;
import net.neoforged.neoforge.fluids.crafting.FluidIngredient;

/**
 * <b>铜电解精炼配方</b>（以及熔盐电解钕）—— 本工程<b>第一个</b>自定义 {@link Recipe} /
 * {@link RecipeSerializer}。
 *
 * <h2>🔴 为什么要有它（而不是让 Create 的机器来跑）</h2>
 * 化学专有工序必须自己写 tick：Create 的搅拌器不认自定义配方类型，
 * 所以「配方类型 + 自己的 tick」这一对必须我们亲自落地。
 * 本类就是那个「类型」；tick 在
 * {@code blockentity/ElectrolysisCellBlockEntity#tickElectrolysis()}。
 *
 * <h2>🔴 结构（1.21.1 codec 制 recipe）</h2>
 * 1.21.1 的 {@link RecipeSerializer} 用 {@code MapCodec} + {@code StreamCodec}；
 * 注册在 {@link ModRecipes}。
 *
 * <h2>🔴 2026-12-26：全部数量搬进 JSON（数据驱动）</h2>
 * 每条配方在自己的 JSON 里写全部的量：
 * <ul>
 *   <li>{@code anode_count} —— 每循环消耗的阳极个数（缺省 1）；</li>
 *   <li>{@code electrolyte_amount} —— 每循环消耗的电解液（mB）；</li>
 *   <li>{@code products} —— 三种产物各自 {@code {"id": …, "count": N}}；</li>
 *   <li>{@code processing_time} —— 单循环刻数；</li>
 *   <li>{@code fe_per_tick} —— 运行中每刻耗电（FE/t）；</li>
 *   <li>{@code heat_requirement} —— 可选加热要求（缺省 NONE）。</li>
 * </ul>
 * BE / JEI / 护目镜全部读这些配方字段，不再读 Java 常量。
 *
 * <h2>🔴 三种产物按「角色」命名，不是按位置</h2>
 * {@link Products} 里 {@code deposit} = 阴极沉积（主产物，铜电解是电解铜）、
 * {@code spent_anode} = 残极、{@code anode_slime} = 阳极泥。
 * 每个产物带自己的数量（{@code count}），不再共用一个 Java 常量。
 *
 * <h2>🔴 阳极消耗 / 阴极不消耗</h2>
 * {@link #anode} 是<b>消耗品</b>（每循环吃 {@link #anodeCount()} 块）；
 * {@link #cathode} <b>只作条件、永不消耗</b>（铜种板与石墨电极都进
 * {@code #unit_operations:cathode} 标签，任一即可）。
 */
public record ElectrolysisRefiningRecipe(
        Ingredient anode,
        int anodeCount,
        Ingredient cathode,
        FluidIngredient electrolyte,
        int electrolyteAmount,
        Products products,
        int processingTime,
        int fePerTick,
        HeatCondition heat) implements Recipe<ElectrolysisRefiningRecipe.Input> {

    /**
     * <b>是否需要外部加热源</b>。
     * <p>可选字段 {@code heat_requirement}：缺省 = {@link HeatCondition#NONE}（铜电解常温湿法），
     * 写 {@code "heat_requirement": "heated"} 的配方（熔盐电解钕）要求池子下方有加热源。
     * <p>判据在 {@code ElectrolysisCellBlockEntity#tickElectrolysis()}。
     *
     * @return {@code true} = 本配方要求池子下方有加热源
     */
    public boolean requiresHeat() {
        return heat != null && heat != HeatCondition.NONE;
    }

    /**
     * 一种产物：物品 + 数量。
     *
     * @param item  产物物品
     * @param count 每循环产出数量（≥ 1）
     */
    public record Product(Item item, int count) {

        /** JSON 编解码（{@code count} 缺省 1）。 */
        public static final Codec<Product> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                BuiltInRegistries.ITEM.byNameCodec().fieldOf("id").forGetter(Product::item),
                Codec.INT.optionalFieldOf("count", 1).forGetter(Product::count)
        ).apply(instance, Product::new));

        /** 网络同步编解码。 */
        public static final StreamCodec<RegistryFriendlyByteBuf, Product> STREAM_CODEC =
                StreamCodec.composite(
                        ByteBufCodecs.registry(Registries.ITEM), Product::item,
                        ByteBufCodecs.VAR_INT, Product::count,
                        Product::new);

        /** 防御：数量至少 1。 */
        public Product {
            count = Math.max(1, count);
        }

        /** @return 一条产物栈 */
        public ItemStack stack() {
            return new ItemStack(item, count);
        }
    }

    /**
     * <b>三种产物按角色命名</b>，各自带数量。
     *
     * @param deposit    阴极沉积，主产物
     * @param spentAnode 残极
     * @param anodeSlime 阳极泥
     */
    public record Products(Product deposit, Product spentAnode, Product anodeSlime) {

        /** JSON 编解码：三个字段各取一个 {@code {"id", "count"}} 对象。 */
        public static final MapCodec<Products> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Product.CODEC.fieldOf("deposit").forGetter(Products::deposit),
                Product.CODEC.fieldOf("spent_anode").forGetter(Products::spentAnode),
                Product.CODEC.fieldOf("anode_slime").forGetter(Products::anodeSlime)
        ).apply(instance, Products::new));

        /** 网络同步编解码。 */
        public static final StreamCodec<RegistryFriendlyByteBuf, Products> STREAM_CODEC = StreamCodec.composite(
                Product.STREAM_CODEC, Products::deposit,
                Product.STREAM_CODEC, Products::spentAnode,
                Product.STREAM_CODEC, Products::anodeSlime,
                Products::new);
    }

    /** JSON 编解码（9 个字段：字段顺序与记录组件声明顺序逐字一致）。 */
    public static final MapCodec<ElectrolysisRefiningRecipe> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
            Ingredient.CODEC_NONEMPTY.fieldOf("anode").forGetter(ElectrolysisRefiningRecipe::anode),
            Codec.INT.optionalFieldOf("anode_count", 1).forGetter(ElectrolysisRefiningRecipe::anodeCount),
            Ingredient.CODEC_NONEMPTY.fieldOf("cathode").forGetter(ElectrolysisRefiningRecipe::cathode),
            FluidIngredient.CODEC_NON_EMPTY.fieldOf("electrolyte").forGetter(ElectrolysisRefiningRecipe::electrolyte),
            Codec.INT.fieldOf("electrolyte_amount").forGetter(ElectrolysisRefiningRecipe::electrolyteAmount),
            // 必须 fieldOf("products") 把三个产物字段嵌进 products 子对象。
            Products.CODEC.codec().fieldOf("products").forGetter(ElectrolysisRefiningRecipe::products),
            Codec.INT.fieldOf("processing_time").forGetter(ElectrolysisRefiningRecipe::processingTime),
            Codec.INT.fieldOf("fe_per_tick").forGetter(ElectrolysisRefiningRecipe::fePerTick),
            // 可选加热要求：缺省 NONE（铜电解 JSON 不写这个字段）。
            HeatCondition.CODEC.optionalFieldOf("heat_requirement", HeatCondition.NONE)
                    .forGetter(ElectrolysisRefiningRecipe::heat)
    ).apply(instance, ElectrolysisRefiningRecipe::new));

    /**
     * 网络同步编解码（显式顺序 = 协议，改字段必须同步改这里）。
     * <p>字段超过 6 个 ⇒ 不走 {@code StreamCodec.composite}，照 {@link SortingRecipe} 手写。
     */
    public static final StreamCodec<RegistryFriendlyByteBuf, ElectrolysisRefiningRecipe> STREAM_CODEC =
            StreamCodec.of(ElectrolysisRefiningRecipe::encode, ElectrolysisRefiningRecipe::decode);

    private static void encode(RegistryFriendlyByteBuf buf, ElectrolysisRefiningRecipe recipe) {
        Ingredient.CONTENTS_STREAM_CODEC.encode(buf, recipe.anode);
        buf.writeVarInt(recipe.anodeCount);
        Ingredient.CONTENTS_STREAM_CODEC.encode(buf, recipe.cathode);
        FluidIngredient.STREAM_CODEC.encode(buf, recipe.electrolyte);
        buf.writeVarInt(recipe.electrolyteAmount);
        Products.STREAM_CODEC.encode(buf, recipe.products);
        buf.writeVarInt(recipe.processingTime);
        buf.writeVarInt(recipe.fePerTick);
        HeatCondition.STREAM_CODEC.encode(buf, recipe.heat);
    }

    private static ElectrolysisRefiningRecipe decode(RegistryFriendlyByteBuf buf) {
        Ingredient anode = Ingredient.CONTENTS_STREAM_CODEC.decode(buf);
        int anodeCount = buf.readVarInt();
        Ingredient cathode = Ingredient.CONTENTS_STREAM_CODEC.decode(buf);
        FluidIngredient electrolyte = FluidIngredient.STREAM_CODEC.decode(buf);
        int electrolyteAmount = buf.readVarInt();
        Products products = Products.STREAM_CODEC.decode(buf);
        int processingTime = buf.readVarInt();
        int fePerTick = buf.readVarInt();
        HeatCondition heat = HeatCondition.STREAM_CODEC.decode(buf);
        return new ElectrolysisRefiningRecipe(anode, anodeCount, cathode,
                electrolyte, electrolyteAmount, products, processingTime, fePerTick, heat);
    }

    /** 防御：消耗 / 时长至少 1，耗电不为负，加热条件 null 归 NONE。 */
    public ElectrolysisRefiningRecipe {
        anodeCount = Math.max(1, anodeCount);
        electrolyteAmount = Math.max(1, electrolyteAmount);
        processingTime = Math.max(1, processingTime);
        fePerTick = Math.max(0, fePerTick);
        heat = heat == null ? HeatCondition.NONE : heat;
    }

    /**
     * 逐条产物的实物清单（数量取自本配方 JSON 的 {@code products.*.count}）。
     *
     * @return 三件产物（沉积 / 残极 / 阳极泥），顺序固定
     */
    public List<ItemStack> resultStacks() {
        return List.of(
                products.deposit().stack(),
                products.spentAnode().stack(),
                products.anodeSlime().stack());
    }

    /** @return 一次循环的总耗能（FE）= 刻数 × 每刻能耗 */
    public int fePerOperation() {
        return ElectrolysisBalance.fePerOperation(processingTime, fePerTick);
    }

    /**
     * 输入是否命中本配方。
     * <p>只比身份：阳极物品属于 {@link #anode}、阴极属于 {@link #cathode} 标签、
     * 电解液属于 {@link #electrolyte}。量够不够是 BE 的便宜前置短路。
     */
    @Override
    public boolean matches(Input input, Level level) {
        return anode.test(input.anode())
                && cathode.test(input.cathode())
                && electrolyte.test(input.fluid());
    }

    @Override
    public ItemStack assemble(Input input, HolderLookup.Provider registries) {
        return products.deposit().stack();
    }

    /** 不是合成台/石切配方，网格里「放不下」。 */
    @Override
    public boolean canCraftInDimensions(int width, int height) {
        return false;
    }

    @Override
    public ItemStack getResultItem(HolderLookup.Provider registries) {
        return products.deposit().stack();
    }

    /** 物品类输入（阳极 / 阴极），供配方书 / JEI 之类「看得到配料」用。 */
    @Override
    public NonNullList<Ingredient> getIngredients() {
        NonNullList<Ingredient> list = NonNullList.create();
        list.add(anode);
        list.add(cathode);
        return list;
    }

    @Override
    public RecipeSerializer<?> getSerializer() {
        return ModRecipes.ELECTROLYSIS_REFINING_SERIALIZER.get();
    }

    @Override
    public RecipeType<?> getType() {
        return ModRecipes.ELECTROLYSIS_REFINING.get();
    }

    /**
     * <b>本配方的输入</b>：阳极槽那一叠、阴极槽那一叠、电解池输入罐里的电解液。
     * <p>{@link RecipeInput#getItem(int)} 的口径：0 = 阳极、1 = 阴极。
     */
    public record Input(ItemStack anode, ItemStack cathode, FluidStack fluid) implements RecipeInput {

        @Override
        public ItemStack getItem(int index) {
            return switch (index) {
                case 0 -> anode;
                case 1 -> cathode;
                default -> throw new IllegalArgumentException("电解释配方输入只有 2 个物品槽，收到下标 " + index);
            };
        }

        @Override
        public int size() {
            return 2;
        }
    }

    /**
     * <b>序列化器</b> —— 只把 {@link #CODEC} / {@link #STREAM_CODEC} 交出去。
     */
    public static class Serializer implements RecipeSerializer<ElectrolysisRefiningRecipe> {

        @Override
        public MapCodec<ElectrolysisRefiningRecipe> codec() {
            return CODEC;
        }

        @Override
        public StreamCodec<RegistryFriendlyByteBuf, ElectrolysisRefiningRecipe> streamCodec() {
            return STREAM_CODEC;
        }
    }
}

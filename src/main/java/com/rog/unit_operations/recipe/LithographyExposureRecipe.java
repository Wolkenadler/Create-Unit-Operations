/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.recipe;

import java.util.List;

import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.rog.unit_operations.block.LithographyBalance;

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

/**
 * <b>光刻曝光配方</b> —— 本工程<b>第二套</b>自定义 {@link Recipe} / {@link RecipeSerializer}
 * （第一套是 {@link ElectrolysisRefiningRecipe}，本类<b>逐条照它的形状写</b>）。
 *
 * <h2>🔴 它是什么 / 不是什么</h2>
 * 「涂胶晶圆 + 掩模版 ⇒ 已曝光的 Xμm 晶圆」这一条映射。
 * <b>换掩模版 = 换制程</b>（用户已定）：因此每个制程档各有一条配方 JSON，
 * 差别只在 {@link #reticle} 与 {@link #result}（产出那一档的已曝光晶圆）。
 *
 * <h2>🔴 掩模版不消耗 —— 这是与电解配方最大的不同</h2>
 * 电解配方里 {@code anode} 是<b>消耗品</b>；本配方的 {@link #reticle} 是
 * <b>循环件</b>（用户已定：不做耐久、插着就一直用）⇒ 它只作<b>条件</b>、
 * <b>永不消耗</b>。真正被消耗的只有 {@link #wafer}（涂胶晶圆，
 * 每循环吃 {@link LithographyBalance#WAFER_PER_OPERATION} 片）。
 * 这条语义的落点在 {@code LithographyControllerBlockEntity#finishExposure()}：
 * 它只 shrink 晶圆槽，<b>一个字节都不碰掩模版槽</b>。
 * <p>⚠️ 「掩模版不消耗」这件事<b>不进 JSON</b>（JSON 只写身份）——它是本配方类型的
 * <b>固定语义</b>，写在实现里、由自测第 47 组的源码级检查钉死。
 *
 * <h2>🔴 JSON 只有「身份」，没有「数量」</h2>
 * 照 {@link ElectrolysisRefiningRecipe}：刻数 / FE / 产出个数的唯一真值点是
 * {@link LithographyBalance}，本配方的 JSON 只写
 * <b>掩模版物品 · 涂胶晶圆物品 · 产出晶圆的物品 id</b>。
 *
 * @see LithographyBalance 数值口径（唯一真值点）
 * @see com.rog.unit_operations.block.LithographyProcess 四档制程与 id 口径
 */
public record LithographyExposureRecipe(
        Ingredient reticle,
        Ingredient wafer,
        Item result) implements Recipe<LithographyExposureRecipe.Input> {

    /** JSON 编解码。 */
    public static final MapCodec<LithographyExposureRecipe> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
            Ingredient.CODEC_NONEMPTY.fieldOf("reticle").forGetter(LithographyExposureRecipe::reticle),
            Ingredient.CODEC_NONEMPTY.fieldOf("wafer").forGetter(LithographyExposureRecipe::wafer),
            BuiltInRegistries.ITEM.byNameCodec().fieldOf("result").forGetter(LithographyExposureRecipe::result)
    ).apply(instance, LithographyExposureRecipe::new));

    /** 网络同步编解码。 */
    public static final StreamCodec<RegistryFriendlyByteBuf, LithographyExposureRecipe> STREAM_CODEC = StreamCodec.composite(
            Ingredient.CONTENTS_STREAM_CODEC, LithographyExposureRecipe::reticle,
            Ingredient.CONTENTS_STREAM_CODEC, LithographyExposureRecipe::wafer,
            ByteBufCodecs.registry(Registries.ITEM), LithographyExposureRecipe::result,
            LithographyExposureRecipe::new);

    /**
     * 本配方产出的实物清单（数量取自 {@link LithographyBalance}）。
     *
     * <p>🔴 这是「配方身份 × 数值口径」的唯一交汇点：配方说「产出是这件物品」，
     * {@link LithographyBalance} 说「出几个」，拼起来才是真正的产出。
     *
     * @return 一件产物（已曝光的 Xμm 晶圆）
     */
    public List<ItemStack> resultStacks() {
        return List.of(new ItemStack(result, LithographyBalance.RESULT_PER_OPERATION));
    }

    /**
     * 输入是否命中本配方。
     *
     * <p>🔴 <b>只比身份</b>：掩模版槽那一叠是否属于 {@link #reticle}、晶圆槽那一叠
     * 是否属于 {@link #wafer}。「量够不够」是便宜的前置短路，放在 BE 的 tick 里先判，
     * 不进这里（与电解配方同一口径）。
     */
    @Override
    public boolean matches(Input input, Level level) {
        return reticle.test(input.reticle()) && wafer.test(input.wafer());
    }

    @Override
    public ItemStack assemble(Input input, HolderLookup.Provider registries) {
        return new ItemStack(result, LithographyBalance.RESULT_PER_OPERATION);
    }

    /** 不是合成台 / 石切配方，网格里「放不下」。 */
    @Override
    public boolean canCraftInDimensions(int width, int height) {
        return false;
    }

    @Override
    public ItemStack getResultItem(HolderLookup.Provider registries) {
        return new ItemStack(result, LithographyBalance.RESULT_PER_OPERATION);
    }

    /** 物品类输入（掩模版 / 涂胶晶圆），供配方书 / JEI 之类「看得到配料」用。 */
    @Override
    public NonNullList<Ingredient> getIngredients() {
        NonNullList<Ingredient> list = NonNullList.create();
        list.add(reticle);
        list.add(wafer);
        return list;
    }

    @Override
    public RecipeSerializer<?> getSerializer() {
        return ModRecipes.LITHOGRAPHY_EXPOSURE_SERIALIZER.get();
    }

    @Override
    public RecipeType<?> getType() {
        return ModRecipes.LITHOGRAPHY_EXPOSURE.get();
    }

    /**
     * <b>本配方的输入</b>：掩模版槽那一叠、晶圆槽那一叠。
     *
     * <p>{@link RecipeInput#getItem(int)} 的口径：0 = 掩模版、1 = 涂胶晶圆
     * （与 {@link #getIngredients()} 的顺序一致）。
     */
    public record Input(ItemStack reticle, ItemStack wafer) implements RecipeInput {

        @Override
        public ItemStack getItem(int index) {
            return switch (index) {
                case 0 -> reticle;
                case 1 -> wafer;
                default -> throw new IllegalArgumentException("曝光配方输入只有 2 个物品槽，收到下标 " + index);
            };
        }

        @Override
        public int size() {
            return 2;
        }
    }

    /**
     * <b>序列化器</b> —— 只把 {@link #CODEC} / {@link #STREAM_CODEC} 交出去
     * （照 {@link ElectrolysisRefiningRecipe.Serializer} 的最小样板）。
     */
    public static class Serializer implements RecipeSerializer<LithographyExposureRecipe> {

        @Override
        public MapCodec<LithographyExposureRecipe> codec() {
            return CODEC;
        }

        @Override
        public StreamCodec<RegistryFriendlyByteBuf, LithographyExposureRecipe> streamCodec() {
            return STREAM_CODEC;
        }
    }
}

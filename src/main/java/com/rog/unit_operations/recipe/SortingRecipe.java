/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.recipe;

import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.rog.unit_operations.block.SortingBalance;

import net.minecraft.core.HolderLookup;
import net.minecraft.core.NonNullList;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.util.RandomSource;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraft.world.item.crafting.Recipe;
import net.minecraft.world.item.crafting.RecipeInput;
import net.minecraft.world.item.crafting.RecipeSerializer;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.level.Level;

/**
 * <b>分选机配方（{@code unit_operations:sorting}）</b> —— 本工程的第一台
 * 「按粒度 / 密度分开」的机器配方（Create 只有粉碎，没有分选）。
 *
 * <h2>🔴 语义：一件输入 → 逐条独立掷骰的出料表</h2>
 * {@link #results()} 里每一条 {@link Output} 的 {@code chance} 是<b>独立概率</b>，
 * 不是「按权重归一化后只出一样」：
 * <ul>
 *   <li>尾矿 {@code tailings} 写 {@code chance: 1.0} ⇒ <b>每件必出</b>；</li>
 *   <li>12 种 {@code low_grade_*} 各写 <b>约 0.03% ~ 0.10%</b>
 *       （总概率 1%，见 {@link SortingBalance#TOTAL_ORE_CHANCE}）⇒
 *       偶尔额外冒一个。</li>
 * </ul>
 * ⇒ 玩家看到的就是「筛了半天全是尾矿，偶尔一粒矿」—— 这正是这条线「贵」的地方。
 *
 * <h2>🔴 为什么 {@code processing_time} 在 JSON</h2>
 * 它是<b>配方身份</b>（不同物料可以分选不同的时长），不是工位物理参数；
 * 与 19 站那种「JSON 只写身份、量在纯类」的分工不同。{@code stone_grit}
 * 那一条的耗时由自测钉住 == {@link SortingBalance#STONE_GRIT_TICKS}。
 *
 * <h2>🔴 输入只有一件</h2>
 * 分选机不接流体、不接辅料：输入就是传送带 / 置物台上经过的那一叠。
 * {@link Input} 是单物品的 {@link RecipeInput}。
 */
public record SortingRecipe(
        Ingredient input,
        int processingTime,
        List<Output> results) implements Recipe<SortingRecipe.Input> {

    /**
     * 一条出料。
     *
     * @param item   产物物品
     * @param count  数量（≥ 1）
     * @param chance 独立概率（0..1；1.0 = 必出）
     */
    public record Output(Item item, int count, double chance) {

        /** JSON 编解码（{@code count} 缺省 1、{@code chance} 缺省 1.0）。 */
        public static final Codec<Output> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                BuiltInRegistries.ITEM.byNameCodec().fieldOf("id").forGetter(Output::item),
                Codec.INT.optionalFieldOf("count", 1).forGetter(Output::count),
                Codec.DOUBLE.optionalFieldOf("chance", 1.0D).forGetter(Output::chance)
        ).apply(instance, Output::new));

        /** 网络同步编解码。 */
        public static final StreamCodec<RegistryFriendlyByteBuf, Output> STREAM_CODEC =
                StreamCodec.composite(
                        ByteBufCodecs.registry(Registries.ITEM), Output::item,
                        ByteBufCodecs.VAR_INT, Output::count,
                        ByteBufCodecs.DOUBLE, Output::chance,
                        Output::new);

        /** 防御：数量至少 1、概率夹到 0..1。 */
        public Output {
            count = Math.max(1, count);
            chance = Math.max(0.0D, Math.min(1.0D, chance));
        }

        /** @return 一条出料栈（不掷骰） */
        public ItemStack stack() {
            return new ItemStack(item, count);
        }
    }

    /** JSON 编解码。 */
    public static final MapCodec<SortingRecipe> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
            Ingredient.CODEC_NONEMPTY.fieldOf("input").forGetter(SortingRecipe::input),
            Codec.INT.optionalFieldOf("processing_time", SortingBalance.STONE_GRIT_TICKS)
                    .forGetter(SortingRecipe::processingTime),
            Output.CODEC.listOf().fieldOf("results").forGetter(SortingRecipe::results)
    ).apply(instance, SortingRecipe::new));

    /** 网络同步编解码（显式顺序 = 协议，改字段必须同步改这里）。 */
    public static final StreamCodec<RegistryFriendlyByteBuf, SortingRecipe> STREAM_CODEC =
            StreamCodec.of(SortingRecipe::encode, SortingRecipe::decode);

    private static void encode(RegistryFriendlyByteBuf buf, SortingRecipe recipe) {
        Ingredient.CONTENTS_STREAM_CODEC.encode(buf, recipe.input);
        buf.writeVarInt(recipe.processingTime);
        buf.writeVarInt(recipe.results.size());
        for (Output output : recipe.results) {
            Output.STREAM_CODEC.encode(buf, output);
        }
    }

    private static SortingRecipe decode(RegistryFriendlyByteBuf buf) {
        Ingredient input = Ingredient.CONTENTS_STREAM_CODEC.decode(buf);
        int processingTime = buf.readVarInt();
        int size = buf.readVarInt();
        List<Output> outputs = new ArrayList<>(size);
        for (int i = 0; i < size; i++) {
            outputs.add(Output.STREAM_CODEC.decode(buf));
        }
        return new SortingRecipe(input, processingTime, outputs);
    }

    /** 防御：耗时至少 1 刻、出料表只读。 */
    public SortingRecipe {
        processingTime = Math.max(1, processingTime);
        results = List.copyOf(results);
    }

    /**
     * <b>掷一次出料表</b>：每条独立掷骰。
     *
     * @param random 世界随机源
     * @return 本次真实产出的栈（尾矿那条 chance=1 时必定至少 1 件）
     */
    public List<ItemStack> roll(RandomSource random) {
        List<ItemStack> out = new ArrayList<>(results.size());
        for (Output output : results) {
            if (output.chance() >= 1.0D || random.nextDouble() < output.chance()) {
                out.add(output.stack());
            }
        }
        return out;
    }

    /**
     * JEI / 配方书口径的<b>候选出料</b>（不掷骰、不含「必出」语义）。
     *
     * @return 全部出料栈（每条一份）
     */
    public List<ItemStack> candidateStacks() {
        List<ItemStack> out = new ArrayList<>(results.size());
        for (Output output : results) {
            out.add(output.stack());
        }
        return out;
    }

    @Override
    public boolean matches(Input input, Level level) {
        return input != null
                && !input.stack().isEmpty()
                && this.input.test(input.stack());
    }

    @Override
    public ItemStack assemble(Input input, HolderLookup.Provider registries) {
        return getResultItem(registries);
    }

    @Override
    public boolean canCraftInDimensions(int width, int height) {
        return false;
    }

    @Override
    public ItemStack getResultItem(HolderLookup.Provider registries) {
        return results.isEmpty() ? ItemStack.EMPTY : results.get(0).stack();
    }

    @Override
    public NonNullList<Ingredient> getIngredients() {
        NonNullList<Ingredient> list = NonNullList.create();
        list.add(this.input);
        return list;
    }

    @Override
    public RecipeSerializer<?> getSerializer() {
        return ModRecipes.SORTING_SERIALIZER.get();
    }

    @Override
    public RecipeType<?> getType() {
        return ModRecipes.SORTING.get();
    }

    /**
     * 分选机的配方输入 —— 传送带 / 置物台上经过的那一叠。
     *
     * @param stack 被分选的物品（不会为空；空叠在 BE 侧就早退了）
     */
    public record Input(ItemStack stack) implements RecipeInput {

        /** 防御性拷贝：null 归为空栈。 */
        public Input {
            stack = stack == null ? ItemStack.EMPTY : stack;
        }

        @Override
        public ItemStack getItem(int index) {
            return index == 0 ? stack : ItemStack.EMPTY;
        }

        @Override
        public int size() {
            return 1;
        }

        @Override
        public boolean isEmpty() {
            return stack.isEmpty();
        }

        /** @return 输入物品（供调试 / 日志） */
        public Optional<Item> item() {
            return stack.isEmpty() ? Optional.empty() : Optional.of(stack.getItem());
        }
    }

    /** 序列化器 —— 只把 {@link #CODEC} / {@link #STREAM_CODEC} 交出去。 */
    public static class Serializer implements RecipeSerializer<SortingRecipe> {

        @Override
        public MapCodec<SortingRecipe> codec() {
            return CODEC;
        }

        @Override
        public StreamCodec<RegistryFriendlyByteBuf, SortingRecipe> streamCodec() {
            return STREAM_CODEC;
        }
    }
}

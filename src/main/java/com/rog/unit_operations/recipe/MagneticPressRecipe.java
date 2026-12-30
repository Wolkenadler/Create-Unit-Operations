/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.recipe;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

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
 * <b>磁压机配方（{@code unit_operations:magnetic_press}）</b> —— 2026-12-26 数据化。
 *
 * <h2>🔴 语义：一件输入 → 一件产物，按刻推进</h2>
 * 输入槽里的物品按 {@link #input()} 匹配（吃 {@link #inputCount()} 个），
 * 转速取绝对值 ≥ {@link #minRpm()} 才允许推进；进度走满
 * {@link #processingTime()} 刻产出 {@link #result()}。
 * 形状照 {@link SortingRecipe}：JSON 里写全
 * <pre>
 * {
 *   "type": "unit_operations:magnetic_press",
 *   "input":  { "item": "unit_operations:ndfeb_powder" },
 *   "input_count": 1,
 *   "result": { "id": "unit_operations:ndfeb_green_compact", "count": 1 },
 *   "processing_time": 60,
 *   "min_rpm": 16.0
 * }
 * </pre>
 * 旧版写死在 {@code MagneticPressProcess} 里的
 * {@code INPUT_ID / OUTPUT_ID / TICKS_PER_PRESS / MIN_RPM} 已随本次数据化删除。
 *
 * <h2>🔴 单件输入</h2>
 * 磁压机不接流体、不接辅料：输入就是控制器输入槽里那一叠。{@link Input} 是
 * 单物品的 {@link RecipeInput}（照 {@link SortingRecipe.Input}）。
 *
 * @param input          输入物品条件
 * @param inputCount     每次压制消耗的输入数量（≥ 1）
 * @param result         产物（物品 + 数量）
 * @param processingTime 单次压制周期（刻，≥ 1）
 * @param minRpm         最低转速门槛（RPM，取绝对值比较）
 */
public record MagneticPressRecipe(
        Ingredient input,
        int inputCount,
        Result result,
        int processingTime,
        float minRpm) implements Recipe<MagneticPressRecipe.Input> {

    /**
     * 磁压机产物：物品 + 数量。
     *
     * @param item  产物物品
     * @param count 每次产出数量（≥ 1）
     */
    public record Result(Item item, int count) {

        /** JSON 编解码（{@code count} 缺省 1）。 */
        public static final Codec<Result> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                BuiltInRegistries.ITEM.byNameCodec().fieldOf("id").forGetter(Result::item),
                Codec.INT.optionalFieldOf("count", 1).forGetter(Result::count)
        ).apply(instance, Result::new));

        /** 网络同步编解码。 */
        public static final StreamCodec<RegistryFriendlyByteBuf, Result> STREAM_CODEC =
                StreamCodec.composite(
                        ByteBufCodecs.registry(Registries.ITEM), Result::item,
                        ByteBufCodecs.VAR_INT, Result::count,
                        Result::new);

        /** 防御：数量至少 1。 */
        public Result {
            count = Math.max(1, count);
        }

        /** @return 一条产物栈 */
        public ItemStack stack() {
            return new ItemStack(item, count);
        }
    }

    /** JSON 编解码。 */
    public static final MapCodec<MagneticPressRecipe> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
            Ingredient.CODEC_NONEMPTY.fieldOf("input").forGetter(MagneticPressRecipe::input),
            Codec.INT.optionalFieldOf("input_count", 1).forGetter(MagneticPressRecipe::inputCount),
            Result.CODEC.fieldOf("result").forGetter(MagneticPressRecipe::result),
            Codec.INT.fieldOf("processing_time").forGetter(MagneticPressRecipe::processingTime),
            Codec.FLOAT.fieldOf("min_rpm").forGetter(MagneticPressRecipe::minRpm)
    ).apply(instance, MagneticPressRecipe::new));

    /** 网络同步编解码（显式顺序 = 协议）。 */
    public static final StreamCodec<RegistryFriendlyByteBuf, MagneticPressRecipe> STREAM_CODEC =
            StreamCodec.of(MagneticPressRecipe::encode, MagneticPressRecipe::decode);

    private static void encode(RegistryFriendlyByteBuf buf, MagneticPressRecipe recipe) {
        Ingredient.CONTENTS_STREAM_CODEC.encode(buf, recipe.input);
        buf.writeVarInt(recipe.inputCount);
        Result.STREAM_CODEC.encode(buf, recipe.result);
        buf.writeVarInt(recipe.processingTime);
        buf.writeFloat(recipe.minRpm);
    }

    private static MagneticPressRecipe decode(RegistryFriendlyByteBuf buf) {
        Ingredient input = Ingredient.CONTENTS_STREAM_CODEC.decode(buf);
        int inputCount = buf.readVarInt();
        Result result = Result.STREAM_CODEC.decode(buf);
        int processingTime = buf.readVarInt();
        float minRpm = buf.readFloat();
        return new MagneticPressRecipe(input, inputCount, result, processingTime, minRpm);
    }

    /** 防御：消耗数 / 时长至少 1，转速门槛不为负。 */
    public MagneticPressRecipe {
        inputCount = Math.max(1, inputCount);
        processingTime = Math.max(1, processingTime);
        minRpm = Math.max(0.0F, minRpm);
    }

    /** @return 一次产出的产物栈（数量来自配方 JSON） */
    public ItemStack resultStack() {
        return result.stack();
    }

    @Override
    public boolean matches(Input input, Level level) {
        return input != null
                && !input.stack().isEmpty()
                && input.stack().getCount() >= this.inputCount
                && this.input.test(input.stack());
    }

    @Override
    public ItemStack assemble(Input input, HolderLookup.Provider registries) {
        return result.stack();
    }

    @Override
    public boolean canCraftInDimensions(int width, int height) {
        return false;
    }

    @Override
    public ItemStack getResultItem(HolderLookup.Provider registries) {
        return result.stack();
    }

    @Override
    public NonNullList<Ingredient> getIngredients() {
        NonNullList<Ingredient> list = NonNullList.create();
        list.add(this.input);
        return list;
    }

    @Override
    public RecipeSerializer<?> getSerializer() {
        return ModRecipes.MAGNETIC_PRESS_SERIALIZER.get();
    }

    @Override
    public RecipeType<?> getType() {
        return ModRecipes.MAGNETIC_PRESS.get();
    }

    /**
     * 磁压机的配方输入 —— 控制器输入槽里那一叠。
     *
     * @param stack 被压制的物品（空叠在 BE 侧就早退）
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
    }

    /** 序列化器 —— 只把 {@link #CODEC} / {@link #STREAM_CODEC} 交出去。 */
    public static class Serializer implements RecipeSerializer<MagneticPressRecipe> {

        @Override
        public MapCodec<MagneticPressRecipe> codec() {
            return CODEC;
        }

        @Override
        public StreamCodec<RegistryFriendlyByteBuf, MagneticPressRecipe> streamCodec() {
            return STREAM_CODEC;
        }
    }
}

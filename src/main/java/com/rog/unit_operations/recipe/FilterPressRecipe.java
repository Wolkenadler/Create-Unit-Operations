/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.recipe;

import java.util.Optional;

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
import net.neoforged.neoforge.fluids.FluidStack;

/**
 * <b>压滤机配方（{@code unit_operations:filter_press}）</b> —— 浆料 → 滤液 + 滤饼。
 *
 * <h2>🔴 数据驱动的「身份」</h2>
 * 一条配方写清：
 * <ul>
 *   <li>{@code input_fluid}：浆料（流体 id + mB）；</li>
 *   <li>{@code cloth}（可选）：消耗的滤布物品；不写表示不需要滤布（例如纯液固分离以外的场景）；</li>
 *   <li>{@code output_fluid}：滤液（流体 id + mB）；</li>
 *   <li>{@code result} / {@code result_count}：滤饼物品与数量；</li>
 *   <li>{@code processing_time}：处理刻数；</li>
 *   <li>{@code min_rpm}：最低转速（RPM，绝对值）。</li>
 * </ul>
 *
 * <h2>🔴 JSON 形状（与 {@link FilterPressRecipe#CODEC} 逐字对应）</h2>
 * <pre>
 * {
 *   "type": "unit_operations:filter_press",
 *   "input_fluid":  { "id": "unit_operations:rare_earth_leachate", "amount": 1000 },
 *   "cloth": "unit_operations:filter_cloth",
 *   "output_fluid": { "id": "unit_operations:rare_earth_filtrate", "amount": 800 },
 *   "result": "unit_operations:filter_cake",
 *   "result_count": 1,
 *   "processing_time": 160,
 *   "min_rpm": 32.0
 * }
 * </pre>
 * {@code input_fluid} / {@code output_fluid} 走 NeoForge 的 {@link FluidStack#CODEC}
 * （字段名 {@code id} + {@code amount}）—— <b>不是</b>手写两段；
 * 这样流体 id 的命名空间 / 空流体校验由引擎统一做。
 *
 * <h2>⚠️ 数值</h2>
 * {@code processing_time} 与 {@code min_rpm} 在本轮是<b>占位</b>（TODO 3a-2 / 平衡阶段）。
 * 机器本身的物理参数（罐容量 / 应力 SU）在 {@code FilterPressBalance}；
 * 配方只写「这一条产线怎么跑」。
 *
 * <h2>🔴 为什么第一个（也是唯一的）物品输入是滤布</h2>
 * 压滤机的物品口只有「滤布进」与「滤饼出」两类。滤布是<b>消耗品 / 配方料</b>，
 * 所以它既是 {@link Input#cloth()} 也是本配方的 {@code cloth} 字段；滤饼是产物，
 * 不参与匹配。这样 {@code matches} 只需判「浆料对不对 + 滤布在不在」。
 */
@Deprecated
public record FilterPressRecipe(
        FluidStack inputFluid,
        Optional<Item> cloth,
        FluidStack outputFluid,
        Item result,
        int resultCount,
        int processingTime,
        float minRpm) implements Recipe<FilterPressRecipe.Input> {

    /**
     * 紧凑构造器：把数值夹到合法范围，并拷贝两个流体栈。
     *
     * <p>🔴 {@link FluidStack} 是可变的（{@code shrink / setAmount}）；配方是共享数据，
     * 不拷贝的话任何一次误改都会污染所有查询。这里只做一层的 {@code copy()}。
     */
    public FilterPressRecipe {
        inputFluid = inputFluid == null ? FluidStack.EMPTY : inputFluid.copy();
        outputFluid = outputFluid == null ? FluidStack.EMPTY : outputFluid.copy();
        cloth = cloth == null ? Optional.empty() : cloth;
        resultCount = Math.max(1, resultCount);
        processingTime = Math.max(1, processingTime);
        minRpm = Math.max(0.0F, minRpm);
    }

    /** JSON 编解码。 */
    public static final MapCodec<FilterPressRecipe> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
            FluidStack.CODEC.fieldOf("input_fluid").forGetter(FilterPressRecipe::inputFluid),
            BuiltInRegistries.ITEM.byNameCodec().optionalFieldOf("cloth")
                    .forGetter(FilterPressRecipe::cloth),
            FluidStack.CODEC.fieldOf("output_fluid").forGetter(FilterPressRecipe::outputFluid),
            BuiltInRegistries.ITEM.byNameCodec().fieldOf("result").forGetter(FilterPressRecipe::result),
            Codec.INT.optionalFieldOf("result_count", 1).forGetter(FilterPressRecipe::resultCount),
            Codec.INT.optionalFieldOf("processing_time", 160).forGetter(FilterPressRecipe::processingTime),
            Codec.FLOAT.optionalFieldOf("min_rpm", 32.0F).forGetter(FilterPressRecipe::minRpm)
    ).apply(instance, FilterPressRecipe::new));

    /** 物品网络编解码（按注册表 id，不写死资源路径）。 */
    private static final StreamCodec<RegistryFriendlyByteBuf, Item> ITEM_CODEC =
            ByteBufCodecs.registry(Registries.ITEM);

    /**
     * 网络同步编解码。
     *
     * <p>写成显式 {@link StreamCodec#of} 而不是 {@code composite}：本记录有 7 个组件，
     * 显式写法的顺序就是协议；改字段时必须同步改这里（编译期不会提示顺序错）。
     */
    public static final StreamCodec<RegistryFriendlyByteBuf, FilterPressRecipe> STREAM_CODEC =
            StreamCodec.of(FilterPressRecipe::encode, FilterPressRecipe::decode);

    private static void encode(RegistryFriendlyByteBuf buf, FilterPressRecipe recipe) {
        FluidStack.STREAM_CODEC.encode(buf, recipe.inputFluid);
        buf.writeBoolean(recipe.cloth.isPresent());
        recipe.cloth.ifPresent(item -> ITEM_CODEC.encode(buf, item));
        FluidStack.STREAM_CODEC.encode(buf, recipe.outputFluid);
        ITEM_CODEC.encode(buf, recipe.result);
        buf.writeVarInt(recipe.resultCount);
        buf.writeVarInt(recipe.processingTime);
        buf.writeFloat(recipe.minRpm);
    }

    private static FilterPressRecipe decode(RegistryFriendlyByteBuf buf) {
        FluidStack input = FluidStack.STREAM_CODEC.decode(buf);
        Optional<Item> cloth = buf.readBoolean() ? Optional.of(ITEM_CODEC.decode(buf)) : Optional.empty();
        FluidStack output = FluidStack.STREAM_CODEC.decode(buf);
        Item result = ITEM_CODEC.decode(buf);
        int resultCount = buf.readVarInt();
        int processingTime = buf.readVarInt();
        float minRpm = buf.readFloat();
        return new FilterPressRecipe(input, cloth, output, result, resultCount, processingTime, minRpm);
    }

    /**
     * 输入是否命中本配方。
     *
     * <ol>
     *   <li>浆料是同种流体且量 ≥ {@link #inputFluid()} 的 amount；</li>
     *   <li>配方写了 {@code cloth} ⇒ 滤布槽里必须是该物品（只判类型，不判数量；
     *       一次循环固定消耗 1 件，见 BE 的结算段）。</li>
     * </ol>
     * <p>🔴 不在这里判「出料空间」—— 那是机器状态，不是配方身份；
     * 出料空间判定在 {@code FilterPressBlockEntity#canProcess}。
     */
    @Override
    public boolean matches(Input input, Level level) {
        if (input == null || inputFluid.isEmpty()) {
            return false;
        }
        FluidStack fluid = input.fluid();
        if (fluid.isEmpty()
                || fluid.getFluid() != inputFluid.getFluid()
                || fluid.getAmount() < inputFluid.getAmount()) {
            return false;
        }
        return cloth.isEmpty() || input.cloth().is(cloth.get());
    }

    /** 主产物（不带输入时的默认，JEI / 配方书用）。 */
    @Override
    public ItemStack getResultItem(HolderLookup.Provider registries) {
        return new ItemStack(result, resultCount);
    }

    /** 配方书 / JEI 的「一进一出」物品侧视图：只有滤布（如果有）。 */
    @Override
    public NonNullList<Ingredient> getIngredients() {
        NonNullList<Ingredient> list = NonNullList.create();
        cloth.ifPresent(item -> list.add(Ingredient.of(item)));
        return list;
    }

    @Override
    public ItemStack assemble(Input input, HolderLookup.Provider registries) {
        return new ItemStack(result, resultCount);
    }

    @Override
    public boolean canCraftInDimensions(int width, int height) {
        return false;
    }

    @Override
    public RecipeSerializer<?> getSerializer() {
        return ModRecipes.FILTER_PRESS_SERIALIZER.get();
    }

    @Override
    public RecipeType<?> getType() {
        return ModRecipes.FILTER_PRESS.get();
    }

    /**
     * <b>本配方的输入</b>：浆料罐里的流体 + 滤布槽里的物品。
     *
     * <p>{@link RecipeInput#getItem(int)} 的口径：下标 0 = 滤布；没有更多物品输入。
     */
    public record Input(FluidStack fluid, ItemStack cloth) implements RecipeInput {

        /** 防御性拷贝：null 流体归为 EMPTY、null 物品归为空栈。 */
        public Input {
            fluid = fluid == null ? FluidStack.EMPTY : fluid;
            cloth = cloth == null ? ItemStack.EMPTY : cloth;
        }

        @Override
        public ItemStack getItem(int index) {
            return index == 0 ? cloth : ItemStack.EMPTY;
        }

        @Override
        public int size() {
            return 1;
        }
    }

    /** 序列化器 —— 只把 {@link #CODEC} / {@link #STREAM_CODEC} 交出去。 */
    public static class Serializer implements RecipeSerializer<FilterPressRecipe> {

        @Override
        public MapCodec<FilterPressRecipe> codec() {
            return CODEC;
        }

        @Override
        public StreamCodec<RegistryFriendlyByteBuf, FilterPressRecipe> streamCodec() {
            return STREAM_CODEC;
        }
    }
}

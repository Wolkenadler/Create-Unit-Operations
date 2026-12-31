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
import com.rog.unit_operations.block.ElectrolysisGasBalance;

import net.minecraft.core.HolderLookup;
import net.minecraft.core.NonNullList;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraft.world.item.crafting.Recipe;
import net.minecraft.world.item.crafting.RecipeInput;
import net.minecraft.world.item.crafting.RecipeSerializer;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.material.Fluid;

import net.neoforged.neoforge.fluids.FluidStack;
import net.neoforged.neoforge.fluids.crafting.FluidIngredient;

/**
 * <b>电解产气配方</b>（氯碱 / 电解水）—— 本工程电解池的<b>第二条配方类型</b>，
 * 形状逐条照 {@link ElectrolysisRefiningRecipe}（第一条：铜电解精炼）。
 *
 * <h2>它是什么</h2>
 * <pre>
 *   氯碱   ：氯化钠溶液 + 电 → 阳极 氯气 / 阴极 氢气 / 溶液里 氢氧化钠溶液
 *   电解水 ：水          + 电 → 阳极 氧气 / 阴极 氢气
 * </pre>
 * 进料是流体 + 两个电极条件、产物全是流体（两路气体 + 可选副产碱液）。
 *
 * <h2>🔴 2026-10-06：两极<b>必须</b>插着电极（用户口径）</h2>
 * 本配方有 {@link Electrodes} 条件：阳极槽 / 阴极槽两个条件都要满足（不只是
 * 任一侧）。电极<b>只作条件、不消耗</b>：产气支路一行也不 shrink 电极栈
 * （与精炼的阳极「每循环消耗」不同）。石墨是中性电极，同时在
 * {@code #unit_operations:anode} 与 {@code #unit_operations:cathode} 两个标签里。
 *
 * <h2>🔴 2026-12-26：全部数量搬进 JSON（数据驱动）</h2>
 * 每条配方在自己的 JSON 里写全部的量：
 * <ul>
 *   <li>{@code electrolyte_amount} —— 每循环消耗的电解液（mB）；</li>
 *   <li>{@code anode_gas} / {@code anode_gas_amount} —— 阳极气体 + 产量（mB）；</li>
 *   <li>{@code cathode_gas} / {@code cathode_gas_amount} —— 阴极气体 + 产量（mB）；</li>
 *   <li>{@code byproduct} / {@code byproduct_amount} —— 可选副产液体 + 产量（mB，缺省 0）；</li>
 *   <li>{@code processing_time} —— 单循环刻数；</li>
 *   <li>{@code fe_per_tick} —— 运行中每刻耗电（FE/t）。</li>
 * </ul>
 * 配比不再用 {@code hydrogen_rich} 开关：两路气各自报自己的产量，
 * 成分表由 {@link ElectrolysisGasBalance#compositionOf(Fluid, int, Fluid, int)}
 * 从这两个数归一成千分比。BE / JEI / 护目镜全部读这些配方字段，不再读 Java 常量。
 *
 * <h2>🔴 两路气体并成<b>一路混合气</b>装进池内罐</h2>
 * 池内只有一种流体 {@code unit_operations:mixed_gas}，成分挂在 {@code FluidStack}
 * 的数据组件上，由气体收集室经 {@code GasSource} 从顶面抽走。
 * 本配方只说「阳极气是哪种、出多少 mB；阴极气是哪种、出多少 mB」。
 *
 * <h2>🔴 副产碱液可选</h2>
 * {@link #byproduct} 是 {@code Optional<Fluid>}：氯碱有（氢氧化钠溶液），
 * 电解水没有 ⇒ JSON 里那个字段干脆不写（{@code byproduct_amount} 缺省 0）。
 *
 * @param electrodes        两极电极条件（阳极槽 / 阴极槽各一个物品条件；只作条件、不消耗）
 * @param electrolyte       电解液（氯化钠溶液 / 水）
 * @param electrolyteAmount 每循环电解液消耗（mB）
 * @param anodeGas          阳极组分产的气（氯气 / 氧气）
 * @param anodeGasAmount    阳极组分产量（mB）
 * @param cathodeGas        阴极组分产的气（氢气）
 * @param cathodeGasAmount  阴极组分产量（mB）
 * @param byproduct         溶液里留下的副产流体（氢氧化钠溶液；电解水无）
 * @param byproductAmount   副产流体产量（mB；无副产时为 0）
 * @param processingTime    单循环刻数
 * @param fePerTick         每刻耗电（FE/t）
 */
public record ElectrolysisGasRecipe(
        Electrodes electrodes,
        FluidIngredient electrolyte,
        int electrolyteAmount,
        Fluid anodeGas,
        int anodeGasAmount,
        Fluid cathodeGas,
        int cathodeGasAmount,
        Optional<Fluid> byproduct,
        int byproductAmount,
        int processingTime,
        int fePerTick) implements Recipe<ElectrolysisGasRecipe.Input> {

    /**
     * <b>两极电极条件</b>（2026-10-06 新增）—— 阳极槽一个、阴极槽一个，
     * <b>两个都要有</b>才开工。
     *
     * <h2>🔴 为什么单独一个 record，而不是把两个字段平铺进配方</h2>
     * <ol>
     *   <li><b>JSON 结构</b>：配方根层写成一个 {@code electrodes} 子对象
     *       （子对象里是 {@code anode} / {@code cathode} 两个字段），与精炼配方的
     *       {@code products} 子对象同形；</li>
     *   <li><b>成组可读</b>：两个字段是一组「电极门槛」，嵌在一起一眼看得出。</li>
     * </ol>
     *
     * @param anode   阳极槽的物品条件（{@code #unit_operations:anode} 标签：石墨电极）
     * @param cathode 阴极槽的物品条件（{@code #unit_operations:cathode} 标签：铜种板 / 石墨电极）
     */
    public record Electrodes(Ingredient anode, Ingredient cathode) {

        /** JSON 编解码：两个字段各取一个物品条件（可以写 {@code {"tag": …}}）。 */
        public static final MapCodec<Electrodes> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Ingredient.CODEC_NONEMPTY.fieldOf("anode").forGetter(Electrodes::anode),
                Ingredient.CODEC_NONEMPTY.fieldOf("cathode").forGetter(Electrodes::cathode)
        ).apply(instance, Electrodes::new));

        /** 网络同步编解码（照 {@code ElectrolysisRefiningRecipe.Products} 的写法）。 */
        public static final StreamCodec<RegistryFriendlyByteBuf, Electrodes> STREAM_CODEC = StreamCodec.composite(
                Ingredient.CONTENTS_STREAM_CODEC, Electrodes::anode,
                Ingredient.CONTENTS_STREAM_CODEC, Electrodes::cathode,
                Electrodes::new);
    }

    /**
     * JSON 编解码。
     * <p>🔴 2026-12-26：数量 / 时长 / 耗电全部成为每配方的字段（见类 javadoc）。
     * <p>⚠️ {@code StreamCodec.composite} 最多 6 对；本配方字段超过 6 个 ⇒
     * 网络同步改用手写 {@link StreamCodec#of}（照 {@link SortingRecipe} 的写法）。
     */
    public static final MapCodec<ElectrolysisGasRecipe> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
            Electrodes.CODEC.codec().fieldOf("electrodes").forGetter(ElectrolysisGasRecipe::electrodes),
            FluidIngredient.CODEC_NON_EMPTY.fieldOf("electrolyte").forGetter(ElectrolysisGasRecipe::electrolyte),
            Codec.INT.fieldOf("electrolyte_amount").forGetter(ElectrolysisGasRecipe::electrolyteAmount),
            BuiltInRegistries.FLUID.byNameCodec().fieldOf("anode_gas").forGetter(ElectrolysisGasRecipe::anodeGas),
            Codec.INT.fieldOf("anode_gas_amount").forGetter(ElectrolysisGasRecipe::anodeGasAmount),
            BuiltInRegistries.FLUID.byNameCodec().fieldOf("cathode_gas").forGetter(ElectrolysisGasRecipe::cathodeGas),
            Codec.INT.fieldOf("cathode_gas_amount").forGetter(ElectrolysisGasRecipe::cathodeGasAmount),
            // 副产缺省（可选字段）：电解水配方不写 "byproduct" / "byproduct_amount"。
            BuiltInRegistries.FLUID.byNameCodec().optionalFieldOf("byproduct").forGetter(ElectrolysisGasRecipe::byproduct),
            Codec.INT.optionalFieldOf("byproduct_amount", 0).forGetter(ElectrolysisGasRecipe::byproductAmount),
            Codec.INT.fieldOf("processing_time").forGetter(ElectrolysisGasRecipe::processingTime),
            Codec.INT.fieldOf("fe_per_tick").forGetter(ElectrolysisGasRecipe::fePerTick)
    ).apply(instance, ElectrolysisGasRecipe::new));

    /**
     * 网络同步编解码（显式顺序 = 协议，改字段必须同步改这里）。
     */
    public static final StreamCodec<RegistryFriendlyByteBuf, ElectrolysisGasRecipe> STREAM_CODEC =
            StreamCodec.of(ElectrolysisGasRecipe::encode, ElectrolysisGasRecipe::decode);

    private static void encode(RegistryFriendlyByteBuf buf, ElectrolysisGasRecipe recipe) {
        Electrodes.STREAM_CODEC.encode(buf, recipe.electrodes);
        FluidIngredient.STREAM_CODEC.encode(buf, recipe.electrolyte);
        buf.writeVarInt(recipe.electrolyteAmount);
        ByteBufCodecs.registry(Registries.FLUID).encode(buf, recipe.anodeGas);
        buf.writeVarInt(recipe.anodeGasAmount);
        ByteBufCodecs.registry(Registries.FLUID).encode(buf, recipe.cathodeGas);
        buf.writeVarInt(recipe.cathodeGasAmount);
        ByteBufCodecs.optional(ByteBufCodecs.registry(Registries.FLUID)).encode(buf, recipe.byproduct);
        buf.writeVarInt(recipe.byproductAmount);
        buf.writeVarInt(recipe.processingTime);
        buf.writeVarInt(recipe.fePerTick);
    }

    private static ElectrolysisGasRecipe decode(RegistryFriendlyByteBuf buf) {
        Electrodes electrodes = Electrodes.STREAM_CODEC.decode(buf);
        FluidIngredient electrolyte = FluidIngredient.STREAM_CODEC.decode(buf);
        int electrolyteAmount = buf.readVarInt();
        Fluid anodeGas = ByteBufCodecs.registry(Registries.FLUID).decode(buf);
        int anodeGasAmount = buf.readVarInt();
        Fluid cathodeGas = ByteBufCodecs.registry(Registries.FLUID).decode(buf);
        int cathodeGasAmount = buf.readVarInt();
        Optional<Fluid> byproduct =
                ByteBufCodecs.optional(ByteBufCodecs.registry(Registries.FLUID)).decode(buf);
        int byproductAmount = buf.readVarInt();
        int processingTime = buf.readVarInt();
        int fePerTick = buf.readVarInt();
        return new ElectrolysisGasRecipe(electrodes, electrolyte, electrolyteAmount,
                anodeGas, anodeGasAmount, cathodeGas, cathodeGasAmount,
                byproduct, byproductAmount, processingTime, fePerTick);
    }

    /** 防御：用量 / 时长至少 1，产量不为负；没有副产时产量归 0。 */
    public ElectrolysisGasRecipe {
        electrolyteAmount = Math.max(1, electrolyteAmount);
        anodeGasAmount = Math.max(0, anodeGasAmount);
        cathodeGasAmount = Math.max(0, cathodeGasAmount);
        byproductAmount = byproduct.isPresent() ? Math.max(0, byproductAmount) : 0;
        processingTime = Math.max(1, processingTime);
        fePerTick = Math.max(0, fePerTick);
    }

    /**
     * 逐条产流体的实物清单（数量取自本配方 JSON 的字段）。
     * @return 阳极气 · 阴极气（+ 副产碱液）的 {@link FluidStack} 列表，顺序固定
     */
    public List<FluidStack> resultFluids() {
        List<FluidStack> out = new ArrayList<>(3);
        out.add(new FluidStack(anodeGas, anodeGasAmount));
        out.add(new FluidStack(cathodeGas, cathodeGasAmount));
        if (byproduct.isPresent() && byproductAmount > 0) {
            out.add(new FluidStack(byproduct.get(), byproductAmount));
        }
        return out;
    }

    /** @return 本配方一循环的混合气总量（mB）= 阳极产量 + 阴极产量 */
    public int totalGasAmount() {
        return ElectrolysisGasBalance.mixtureAmount(anodeGasAmount, cathodeGasAmount);
    }

    /** @return 一次循环的总耗能（FE）= 刻数 × 每刻能耗 */
    public int fePerOperation() {
        return processingTime * fePerTick;
    }

    /**
     * 输入是否命中本配方 —— <b>比「两极都有电极 + 电解液种类」</b>。
     * <p>「量够不够」（电解液 ≥ {@link #electrolyteAmount()} mB）是 BE 里的便宜前置短路，
     * 不进这里；电极<b>没有数量门槛</b>（只要有）。
     */
    @Override
    public boolean matches(Input input, Level level) {
        return electrodes.anode().test(input.anode())
                && electrodes.cathode().test(input.cathode())
                && electrolyte.test(input.fluid());
    }

    /** 本配方没有物品产物 ⇒ 空栈。 */
    @Override
    public ItemStack assemble(Input input, HolderLookup.Provider registries) {
        return ItemStack.EMPTY;
    }

    @Override
    public boolean canCraftInDimensions(int width, int height) {
        return false;
    }

    /** 本配方没有物品产物 ⇒ 空栈。 */
    @Override
    public ItemStack getResultItem(HolderLookup.Provider registries) {
        return ItemStack.EMPTY;
    }

    /**
     * 物品类输入（阳极 / 阴极电极条件），供配方书 / JEI 之类「看得到配料」用。
     * <p>下标：0 = 阳极、1 = 阴极。⚠️ 它们<b>是条件不是耗材</b>。
     */
    @Override
    public NonNullList<Ingredient> getIngredients() {
        NonNullList<Ingredient> list = NonNullList.create();
        list.add(electrodes.anode());
        list.add(electrodes.cathode());
        return list;
    }

    @Override
    public RecipeSerializer<?> getSerializer() {
        return ModRecipes.ELECTROLYSIS_GAS_SERIALIZER.get();
    }

    @Override
    public RecipeType<?> getType() {
        return ModRecipes.ELECTROLYSIS_GAS.get();
    }

    /**
     * <b>本配方的输入</b>：阳极槽那一叠、阴极槽那一叠、电解池输入罐里的那一份电解液。
     * <p>{@link RecipeInput#getItem(int)} 的口径：0 = 阳极、1 = 阴极。
     * <p>🔴 覆盖 {@link #isEmpty()}：按<b>流体</b>判空（电极只作条件）。
     */
    public record Input(ItemStack anode, ItemStack cathode, FluidStack fluid) implements RecipeInput {

        @Override
        public ItemStack getItem(int index) {
            return switch (index) {
                case 0 -> anode;
                case 1 -> cathode;
                default -> throw new IllegalArgumentException("电解产气配方输入只有 2 个物品槽，收到下标 " + index);
            };
        }

        @Override
        public int size() {
            return 2;
        }

        @Override
        public boolean isEmpty() {
            return fluid.isEmpty();
        }
    }

    /** 序列化器（照 {@link ElectrolysisRefiningRecipe.Serializer} 的最小样板）。 */
    public static class Serializer implements RecipeSerializer<ElectrolysisGasRecipe> {

        @Override
        public MapCodec<ElectrolysisGasRecipe> codec() {
            return CODEC;
        }

        @Override
        public StreamCodec<RegistryFriendlyByteBuf, ElectrolysisGasRecipe> streamCodec() {
            return STREAM_CODEC;
        }
    }
}

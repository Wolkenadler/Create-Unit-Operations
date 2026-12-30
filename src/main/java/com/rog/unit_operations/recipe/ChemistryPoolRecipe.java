/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.recipe;

import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.rog.unit_operations.block.ChemistryPoolBalance;
import com.rog.unit_operations.block.GasMachineBalance;
import com.rog.unit_operations.fluid.ModFluids;
import com.simibubi.create.content.processing.recipe.HeatCondition;

import net.minecraft.core.HolderLookup;
import net.minecraft.core.NonNullList;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.RandomSource;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraft.world.item.crafting.Recipe;
import net.minecraft.world.item.crafting.RecipeInput;
import net.minecraft.world.item.crafting.RecipeSerializer;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.material.Fluid;
import net.neoforged.neoforge.fluids.FluidStack;

/**
 * <b>化学池新配方（{@code unit_operations:chemistry_pool}）</b>。
 *
 * <h2>🔴 语义（用户口径）</h2>
 * 输入进缓冲 → <b>凑齐一整份</b> → 原子扣除全部输入 → 按 {@code processing_time}
 * 逐刻推进（满足热 / 转速 / FE 条件）→ 完成时掷骰并交付到输出侧。
 * 本类型与 Create 的 {@code create:mixing} 完全无关（现 72 条 mixing 配方仍留给 Create 工作盆 /
 * 搅拌机；2026-12-27 配方整改第 1 批：12 条迁移至本类型、2 条删除、9 条 compacting 改 mixing）。
 *
 * <h2>🔴 字段顺序 = CODEC 顺序 = STREAM_CODEC 顺序</h2>
 * {@code STREAM_CODEC} 手写（字段 &gt; 6 个），协议顺序见 {@code encode/decode}。
 *
 * <h2>🔴 为什么 CODEC 要 flatXmap 校验</h2>
 * 空输入 / 空输出 / 把气体写进流体列表 / 超过罐数或容量等「永远配不出来」的配方
 * 必须在<b>数据包加载期</b>报错进日志，而不是运行时静默卡死。
 *
 * <h2>🔴 气体条目（{@code gas_inputs / gas_outputs}）—— 2026-12-26 气体线收尾</h2>
 * 每条是 {@link GasAmount}：{@code fluid} 流体 id + {@code amount} mB + 可选 {@code comp}
 * 千分比表（键写物种短名如 {@code nitrogen}，与 {@code MachineRecipe} 的 {@code comp}
 * 同口径：统一归一成 {@code unit_operations:<短名>}，和必须恰为 1000）。
 * <ul>
 *   <li>纯气体物种：{@code comp} 不许写，按物种直接匹配；</li>
 *   <li>{@code unit_operations:mixed_gas}：输入带 {@code comp} = 指定成分（不带 = 任意成分），
 *       输出必须带 {@code comp}；匹配 / 扣减 / 落盘完全复用
 *       {@link GasMachineBalance#planGasConsume} / {@link GasMachineBalance#planGasOutputs}；</li>
 *   <li>出气最多 2 种（2 只 4000 mB 出气罐，各占一罐）。</li>
 * </ul>
 * 液体条目（{@code fluid_inputs / fluid_outputs}）仍是 {@link FluidAmount}：
 * 硝酸 {@code unit_operations:nitric_acid} 是液体（不在 {@code GasSpeciesRegistry}）⇒ 写这里。
 */
public record ChemistryPoolRecipe(
        List<ItemInput> itemInputs,
        List<FluidAmount> fluidInputs,
        List<GasAmount> gasInputs,
        List<ItemOutput> itemOutputs,
        List<FluidAmount> fluidOutputs,
        List<GasAmount> gasOutputs,
        int processingTime,
        int fePerTick,
        float minRpm,
        float stress,
        HeatCondition heat,
        int priority) implements Recipe<ChemistryPoolRecipe.Input> {

    /** 物品输入：{@code ingredient} + 每次启动消耗的总件数（缺省 1）。 */
    public record ItemInput(Ingredient ingredient, int count) {

        public static final Codec<ItemInput> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Ingredient.CODEC_NONEMPTY.fieldOf("ingredient").forGetter(ItemInput::ingredient),
                Codec.INT.optionalFieldOf("count", 1).forGetter(ItemInput::count)
        ).apply(instance, ItemInput::new));

        public static final StreamCodec<RegistryFriendlyByteBuf, ItemInput> STREAM_CODEC =
                StreamCodec.of(ItemInput::encode, ItemInput::decode);

        private static void encode(RegistryFriendlyByteBuf buf, ItemInput input) {
            Ingredient.CONTENTS_STREAM_CODEC.encode(buf, input.ingredient);
            buf.writeVarInt(input.count);
        }

        private static ItemInput decode(RegistryFriendlyByteBuf buf) {
            return new ItemInput(Ingredient.CONTENTS_STREAM_CODEC.decode(buf), buf.readVarInt());
        }

        /** 防御：数量至少 1。 */
        public ItemInput {
            count = Math.max(1, count);
        }
    }

    /** 流体 / 气体量：精确 fluid id + mB（{@code amount} 必填）。 */
    public record FluidAmount(Fluid fluid, int amount) {

        public static final Codec<FluidAmount> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                BuiltInRegistries.FLUID.byNameCodec().fieldOf("fluid").forGetter(FluidAmount::fluid),
                Codec.INT.fieldOf("amount").forGetter(FluidAmount::amount)
        ).apply(instance, FluidAmount::new));

        private static final StreamCodec<RegistryFriendlyByteBuf, Fluid> FLUID_STREAM =
                ByteBufCodecs.registry(Registries.FLUID);

        public static final StreamCodec<RegistryFriendlyByteBuf, FluidAmount> STREAM_CODEC =
                StreamCodec.of(FluidAmount::encode, FluidAmount::decode);

        private static void encode(RegistryFriendlyByteBuf buf, FluidAmount amount) {
            FLUID_STREAM.encode(buf, amount.fluid);
            buf.writeVarInt(amount.amount);
        }

        private static FluidAmount decode(RegistryFriendlyByteBuf buf) {
            return new FluidAmount(FLUID_STREAM.decode(buf), buf.readVarInt());
        }

        /** 防御：量至少 1 mB。 */
        public FluidAmount {
            amount = Math.max(1, amount);
        }
    }

    /**
     * 气体条目：{@code fluid} 流体 id + {@code amount} mB + 可选 {@code comp} 千分比表。
     * <p>JSON 键名沿用既有化学池配方（{@code "fluid"} / {@code "amount"}），新增可选
     * {@code "comp"}；comp 键在紧凑构造器里统一归一（短名补 {@code unit_operations:}），
     * 之后匹配 / 扣减 / 产物组件只看完整 id 的 map（与 {@code MachineRecipe.GasSpec} 同口径）。
     */
    public record GasAmount(Fluid fluid, int amount, Map<String, Integer> comp) {

        public static final Codec<GasAmount> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                BuiltInRegistries.FLUID.byNameCodec().fieldOf("fluid").forGetter(GasAmount::fluid),
                Codec.INT.fieldOf("amount").forGetter(GasAmount::amount),
                Codec.unboundedMap(Codec.STRING, Codec.INT)
                        .optionalFieldOf("comp", Map.of()).forGetter(GasAmount::comp)
        ).apply(instance, GasAmount::new));

        public static final StreamCodec<RegistryFriendlyByteBuf, GasAmount> STREAM_CODEC =
                StreamCodec.of(GasAmount::encode, GasAmount::decode);

        private static void encode(RegistryFriendlyByteBuf buf, GasAmount gas) {
            FluidAmount.FLUID_STREAM.encode(buf, gas.fluid());
            buf.writeVarInt(gas.amount());
            buf.writeVarInt(gas.comp().size());
            for (Map.Entry<String, Integer> e : gas.comp().entrySet()) {
                buf.writeUtf(e.getKey());
                buf.writeVarInt(e.getValue());
            }
        }

        private static GasAmount decode(RegistryFriendlyByteBuf buf) {
            Fluid fluid = FluidAmount.FLUID_STREAM.decode(buf);
            int amount = buf.readVarInt();
            int n = buf.readVarInt();
            LinkedHashMap<String, Integer> comp = new LinkedHashMap<>();
            for (int i = 0; i < n; i++) {
                comp.put(buf.readUtf(), buf.readVarInt());
            }
            return new GasAmount(fluid, amount, comp);
        }

        /** 防御：量至少 1 mB；comp 键归一成完整物种 id 并存不可变拷贝。 */
        public GasAmount {
            amount = Math.max(1, amount);
            if (comp == null || comp.isEmpty()) {
                comp = Map.of();
            } else {
                LinkedHashMap<String, Integer> norm = new LinkedHashMap<>();
                for (Map.Entry<String, Integer> e : comp.entrySet()) {
                    norm.put(GasMachineBalance.normalizeSpeciesId(e.getKey()),
                            e.getValue() == null ? 0 : e.getValue());
                }
                comp = Collections.unmodifiableMap(norm);
            }
        }

        /** @return 是否带成分表（只有 mixed_gas 允许 / 需要） */
        public boolean hasComp() {
            return !this.comp.isEmpty();
        }

        /** @return 纯类口径（气体机器匹配 / 扣减 / 干跑共用） */
        public GasMachineBalance.GasAmount toBalance() {
            return new GasMachineBalance.GasAmount(fluidIdOf(this.fluid), this.amount, this.comp);
        }

        private static String fluidIdOf(Fluid fluid) {
            return fluid == null ? "" : BuiltInRegistries.FLUID.getKey(fluid).toString();
        }
    }

    /** 物品输出：{@code id} + 数量 + 独立概率（缺省 1.0 = 必出）。 */
    public record ItemOutput(Item item, int count, double chance) {

        public static final Codec<ItemOutput> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                BuiltInRegistries.ITEM.byNameCodec().fieldOf("id").forGetter(ItemOutput::item),
                Codec.INT.optionalFieldOf("count", 1).forGetter(ItemOutput::count),
                Codec.DOUBLE.optionalFieldOf("chance", 1.0D).forGetter(ItemOutput::chance)
        ).apply(instance, ItemOutput::new));

        private static final StreamCodec<RegistryFriendlyByteBuf, Item> ITEM_STREAM =
                ByteBufCodecs.registry(Registries.ITEM);

        public static final StreamCodec<RegistryFriendlyByteBuf, ItemOutput> STREAM_CODEC =
                StreamCodec.of(ItemOutput::encode, ItemOutput::decode);

        private static void encode(RegistryFriendlyByteBuf buf, ItemOutput output) {
            ITEM_STREAM.encode(buf, output.item);
            buf.writeVarInt(output.count);
            buf.writeDouble(output.chance);
        }

        private static ItemOutput decode(RegistryFriendlyByteBuf buf) {
            return new ItemOutput(ITEM_STREAM.decode(buf), buf.readVarInt(), buf.readDouble());
        }

        /** 防御：数量至少 1、概率夹到 0..1（NaN 归 0）。 */
        public ItemOutput {
            count = Math.max(1, count);
            chance = Double.isNaN(chance) ? 0.0D : Math.max(0.0D, Math.min(1.0D, chance));
        }

        /** @return 一条产物栈（不掷骰） */
        public ItemStack stack() {
            return new ItemStack(item, count);
        }
    }

    private static final MapCodec<ChemistryPoolRecipe> RAW_CODEC =
            RecordCodecBuilder.mapCodec(instance -> instance.group(
                    ItemInput.CODEC.listOf().optionalFieldOf("item_inputs", List.of())
                            .forGetter(ChemistryPoolRecipe::itemInputs),
                    FluidAmount.CODEC.listOf().optionalFieldOf("fluid_inputs", List.of())
                            .forGetter(ChemistryPoolRecipe::fluidInputs),
                    GasAmount.CODEC.listOf().optionalFieldOf("gas_inputs", List.of())
                            .forGetter(ChemistryPoolRecipe::gasInputs),
                    ItemOutput.CODEC.listOf().optionalFieldOf("item_outputs", List.of())
                            .forGetter(ChemistryPoolRecipe::itemOutputs),
                    FluidAmount.CODEC.listOf().optionalFieldOf("fluid_outputs", List.of())
                            .forGetter(ChemistryPoolRecipe::fluidOutputs),
                    GasAmount.CODEC.listOf().optionalFieldOf("gas_outputs", List.of())
                            .forGetter(ChemistryPoolRecipe::gasOutputs),
                    Codec.INT.optionalFieldOf("processing_time",
                                    ChemistryPoolBalance.DEFAULT_PROCESSING_TIME)
                            .forGetter(ChemistryPoolRecipe::processingTime),
                    Codec.INT.optionalFieldOf("fe_per_tick", 0)
                            .forGetter(ChemistryPoolRecipe::fePerTick),
                    Codec.FLOAT.optionalFieldOf("min_rpm", 0.0F)
                            .forGetter(ChemistryPoolRecipe::minRpm),
                    Codec.FLOAT.optionalFieldOf("stress", 0.0F)
                            .forGetter(ChemistryPoolRecipe::stress),
                    HeatCondition.CODEC.optionalFieldOf("heat_requirement", HeatCondition.NONE)
                            .forGetter(ChemistryPoolRecipe::heat),
                    Codec.INT.optionalFieldOf("priority", 0)
                            .forGetter(ChemistryPoolRecipe::priority)
            ).apply(instance, ChemistryPoolRecipe::new));

    /** JSON 编解码（加载期 flatXmap 校验）。 */
    public static final MapCodec<ChemistryPoolRecipe> CODEC = RAW_CODEC.flatXmap(
            recipe -> {
                String err = recipe.validate();
                return err == null
                        ? DataResult.<ChemistryPoolRecipe>success(recipe)
                        : DataResult.<ChemistryPoolRecipe>error(() -> err);
            },
            DataResult::success);

    /** 网络同步编解码（显式顺序 = 协议，改字段必须同步改这里）。 */
    public static final StreamCodec<RegistryFriendlyByteBuf, ChemistryPoolRecipe> STREAM_CODEC =
            StreamCodec.of(ChemistryPoolRecipe::encode, ChemistryPoolRecipe::decode);

    private static void encode(RegistryFriendlyByteBuf buf, ChemistryPoolRecipe recipe) {
        buf.writeVarInt(recipe.itemInputs.size());
        for (ItemInput input : recipe.itemInputs) {
            ItemInput.STREAM_CODEC.encode(buf, input);
        }
        buf.writeVarInt(recipe.fluidInputs.size());
        for (FluidAmount amount : recipe.fluidInputs) {
            FluidAmount.STREAM_CODEC.encode(buf, amount);
        }
        buf.writeVarInt(recipe.gasInputs.size());
        for (GasAmount gas : recipe.gasInputs) {
            GasAmount.STREAM_CODEC.encode(buf, gas);
        }
        buf.writeVarInt(recipe.itemOutputs.size());
        for (ItemOutput output : recipe.itemOutputs) {
            ItemOutput.STREAM_CODEC.encode(buf, output);
        }
        buf.writeVarInt(recipe.fluidOutputs.size());
        for (FluidAmount amount : recipe.fluidOutputs) {
            FluidAmount.STREAM_CODEC.encode(buf, amount);
        }
        buf.writeVarInt(recipe.gasOutputs.size());
        for (GasAmount gas : recipe.gasOutputs) {
            GasAmount.STREAM_CODEC.encode(buf, gas);
        }
        buf.writeVarInt(recipe.processingTime);
        buf.writeVarInt(recipe.fePerTick);
        buf.writeFloat(recipe.minRpm);
        buf.writeFloat(recipe.stress);
        HeatCondition.STREAM_CODEC.encode(buf, recipe.heat);
        buf.writeVarInt(recipe.priority);
    }

    private static ChemistryPoolRecipe decode(RegistryFriendlyByteBuf buf) {
        int n = buf.readVarInt();
        List<ItemInput> itemInputs = new ArrayList<>(n);
        for (int i = 0; i < n; i++) {
            itemInputs.add(ItemInput.STREAM_CODEC.decode(buf));
        }
        n = buf.readVarInt();
        List<FluidAmount> fluidInputs = new ArrayList<>(n);
        for (int i = 0; i < n; i++) {
            fluidInputs.add(FluidAmount.STREAM_CODEC.decode(buf));
        }
        n = buf.readVarInt();
        List<GasAmount> gasInputs = new ArrayList<>(n);
        for (int i = 0; i < n; i++) {
            gasInputs.add(GasAmount.STREAM_CODEC.decode(buf));
        }
        n = buf.readVarInt();
        List<ItemOutput> itemOutputs = new ArrayList<>(n);
        for (int i = 0; i < n; i++) {
            itemOutputs.add(ItemOutput.STREAM_CODEC.decode(buf));
        }
        n = buf.readVarInt();
        List<FluidAmount> fluidOutputs = new ArrayList<>(n);
        for (int i = 0; i < n; i++) {
            fluidOutputs.add(FluidAmount.STREAM_CODEC.decode(buf));
        }
        n = buf.readVarInt();
        List<GasAmount> gasOutputs = new ArrayList<>(n);
        for (int i = 0; i < n; i++) {
            gasOutputs.add(GasAmount.STREAM_CODEC.decode(buf));
        }
        int processingTime = buf.readVarInt();
        int fePerTick = buf.readVarInt();
        float minRpm = buf.readFloat();
        float stress = buf.readFloat();
        HeatCondition heat = HeatCondition.STREAM_CODEC.decode(buf);
        int priority = buf.readVarInt();
        return new ChemistryPoolRecipe(itemInputs, fluidInputs, gasInputs,
                itemOutputs, fluidOutputs, gasOutputs,
                processingTime, fePerTick, minRpm, stress, heat, priority);
    }

    /** 防御：列表只读、时长/耗电/门槛夹到合法范围、加热 null 归 NONE。 */
    public ChemistryPoolRecipe {
        itemInputs = itemInputs == null ? List.of() : List.copyOf(itemInputs);
        fluidInputs = fluidInputs == null ? List.of() : List.copyOf(fluidInputs);
        gasInputs = gasInputs == null ? List.of() : List.copyOf(gasInputs);
        itemOutputs = itemOutputs == null ? List.of() : List.copyOf(itemOutputs);
        fluidOutputs = fluidOutputs == null ? List.of() : List.copyOf(fluidOutputs);
        gasOutputs = gasOutputs == null ? List.of() : List.copyOf(gasOutputs);
        processingTime = Math.max(1, processingTime);
        fePerTick = Math.max(0, fePerTick);
        minRpm = Float.isNaN(minRpm) ? 0.0F : Math.max(0.0F, minRpm);
        stress = Float.isNaN(stress) ? 0.0F : Math.max(0.0F, stress);
        heat = heat == null ? HeatCondition.NONE : heat;
    }

    // ── 气体 / 液体（运行期复核；与纯类 id 判定同口径）────────────────────

    /**
     * 纯气体物种：属于我们的气体名单（{@code GasSpeciesRegistry.isKnown} / 分离器清单），
     * 且不是 {@code mixed_gas}（它带成分组件，必须走 {@link GasAmount} + comp）。
     */
    public static boolean isPureRecipeGas(Fluid fluid) {
        if (fluid == null || fluid == ModFluids.MIXED_GAS.get()) {
            return false;
        }
        return ModFluids.isOneOfOurGases(new FluidStack(fluid, 1));
    }

    /** 可写进 gas_* 的气体：纯气体物种或 {@code mixed_gas}。 */
    public static boolean isRecipeGas(Fluid fluid) {
        if (fluid == null) {
            return false;
        }
        return ModFluids.isOneOfOurGases(new FluidStack(fluid, 1));
    }

    /** 可写进 fluid_* 的液体：不是我们气体名单里的任何一种（硝酸在这里，不在气体里）。 */
    public static boolean isRecipeLiquid(Fluid fluid) {
        if (fluid == null) {
            return false;
        }
        return !ModFluids.isOneOfOurGases(new FluidStack(fluid, 1));
    }

    /**
     * 运行期复核一条气体条目（与加载期 {@link #validate()} 同口径）。
     *
     * @param gas    气体条目
     * @param output 是不是输出条目（输出 mixed_gas 必须带 comp）
     * @return 是否合法
     */
    public static boolean isValidGasEntry(GasAmount gas, boolean output) {
        if (gas == null || gas.fluid() == null) {
            return false;
        }
        String id = fluidId(gas.fluid());
        boolean mixed = ChemistryPoolBalance.MIXED_GAS_ID.equals(id);
        if (!isRecipeGas(gas.fluid())) {
            return false;
        }
        if (gas.hasComp()) {
            if (!mixed) {
                return false;
            }
            return GasMachineBalance.validateComposition(gas.comp()) == null;
        }
        return !(output && mixed);
    }

    /** 成分表（完整物种 id → 千分比）→ {@code GasComposition} 数据组件值。 */
    public static ModFluids.GasComposition compositionOf(Map<String, Integer> comp) {
        if (comp == null || comp.isEmpty()) {
            return ModFluids.GasComposition.EMPTY;
        }
        LinkedHashMap<ResourceLocation, Integer> permille = new LinkedHashMap<>();
        for (Map.Entry<String, Integer> e : comp.entrySet()) {
            ResourceLocation loc = ResourceLocation.tryParse(e.getKey());
            if (loc != null && e.getValue() != null) {
                permille.put(loc, e.getValue());
            }
        }
        return permille.isEmpty() ? ModFluids.GasComposition.EMPTY
                : new ModFluids.GasComposition(permille);
    }

    /** {@code FluidStack} 的成分表 → 纯类字符串 map（纯气 / 无组件 ⇒ 空 map）。 */
    public static Map<String, Integer> compositionMap(FluidStack stack) {
        ModFluids.GasComposition comp = ModFluids.compositionOf(stack);
        if (comp.isEmpty()) {
            return Map.of();
        }
        LinkedHashMap<String, Integer> out = new LinkedHashMap<>();
        for (Map.Entry<ResourceLocation, Integer> e : comp.permille().entrySet()) {
            out.put(e.getKey().toString(), e.getValue());
        }
        return out;
    }

    // ── 校验 ──────────────────────────────────────────────────────────────

    /** @return {@code null} = 合法；否则为中文错误原因（纯类 {@link ChemistryPoolBalance#validate} 的适配） */
    public String validate() {
        int[] itemIn = new int[itemInputs.size()];
        for (int i = 0; i < itemIn.length; i++) {
            itemIn[i] = itemInputs.get(i).count();
        }
        int[] itemOut = new int[itemOutputs.size()];
        for (int i = 0; i < itemOut.length; i++) {
            itemOut[i] = itemOutputs.get(i).count();
        }
        List<String> fluidInIds = new ArrayList<>(fluidInputs.size());
        int[] fluidInAmt = new int[fluidInputs.size()];
        for (int i = 0; i < fluidInputs.size(); i++) {
            fluidInIds.add(fluidId(fluidInputs.get(i).fluid()));
            fluidInAmt[i] = fluidInputs.get(i).amount();
        }
        List<String> gasInIds = new ArrayList<>(gasInputs.size());
        int[] gasInAmt = new int[gasInputs.size()];
        List<Map<String, Integer>> gasInComps = new ArrayList<>(gasInputs.size());
        for (int i = 0; i < gasInputs.size(); i++) {
            gasInIds.add(fluidId(gasInputs.get(i).fluid()));
            gasInAmt[i] = gasInputs.get(i).amount();
            gasInComps.add(gasInputs.get(i).comp());
        }
        List<String> fluidOutIds = new ArrayList<>(fluidOutputs.size());
        int[] fluidOutAmt = new int[fluidOutputs.size()];
        for (int i = 0; i < fluidOutputs.size(); i++) {
            fluidOutIds.add(fluidId(fluidOutputs.get(i).fluid()));
            fluidOutAmt[i] = fluidOutputs.get(i).amount();
        }
        List<String> gasOutIds = new ArrayList<>(gasOutputs.size());
        int[] gasOutAmt = new int[gasOutputs.size()];
        List<Map<String, Integer>> gasOutComps = new ArrayList<>(gasOutputs.size());
        for (int i = 0; i < gasOutputs.size(); i++) {
            gasOutIds.add(fluidId(gasOutputs.get(i).fluid()));
            gasOutAmt[i] = gasOutputs.get(i).amount();
            gasOutComps.add(gasOutputs.get(i).comp());
        }
        return ChemistryPoolBalance.validate(itemIn,
                fluidInIds, fluidInAmt, gasInIds, gasInAmt, gasInComps,
                itemOut, fluidOutIds, fluidOutAmt, gasOutIds, gasOutAmt, gasOutComps);
    }

    private static String fluidId(Fluid fluid) {
        if (fluid == null) {
            return "";
        }
        return BuiltInRegistries.FLUID.getKey(fluid).toString();
    }

    // ── 产物辅助（BE / JEI 共用）──────────────────────────────────────────

    /**
     * <b>逐条独立掷骰</b>（不是权重、不是「只出一件」）：
     * {@code chance >= 1} 必出、{@code chance <= 0} 永不出，0&lt;chance&lt;1 用
     * {@code random.nextDouble() < chance}。
     */
    public List<ItemStack> rollItemOutputs(RandomSource random) {
        List<ItemStack> out = new ArrayList<>(itemOutputs.size());
        for (ItemOutput output : itemOutputs) {
            double roll = random.nextDouble();
            if (ChemistryPoolBalance.rollChance(output.chance(), roll)) {
                out.add(output.stack());
            }
        }
        return out;
    }

    /** 液体产物（确定性，必出）。 */
    public List<FluidStack> fluidOutputStacks() {
        List<FluidStack> out = new ArrayList<>(fluidOutputs.size());
        for (FluidAmount amount : fluidOutputs) {
            out.add(new FluidStack(amount.fluid(), amount.amount()));
        }
        return out;
    }

    /** 气体产物（确定性，必出；输出 mixed_gas 时挂上 {@code GAS_COMPOSITION} 成分组件）。 */
    public List<FluidStack> gasOutputStacks() {
        List<FluidStack> out = new ArrayList<>(gasOutputs.size());
        for (GasAmount gas : gasOutputs) {
            FluidStack stack = new FluidStack(gas.fluid(), gas.amount());
            if (gas.hasComp()) {
                ModFluids.withComposition(stack, compositionOf(gas.comp()));
            }
            out.add(stack);
        }
        return out;
    }

    /** @return 气体输入需求（纯类口径；匹配 / 扣减复用 {@link GasMachineBalance}）。 */
    public List<GasMachineBalance.GasAmount> gasNeeds() {
        List<GasMachineBalance.GasAmount> out = new ArrayList<>(gasInputs.size());
        for (GasAmount gas : gasInputs) {
            out.add(gas.toBalance());
        }
        return out;
    }

    /** @return 气体产出（纯类口径；出气罐空间干跑复用 {@link GasMachineBalance#planGasOutputs}）。 */
    public List<GasMachineBalance.GasAmount> gasResults() {
        List<GasMachineBalance.GasAmount> out = new ArrayList<>(gasOutputs.size());
        for (GasAmount gas : gasOutputs) {
            out.add(gas.toBalance());
        }
        return out;
    }

    /** 概率 >= 1.0 的物品产出（必出部分）。 */
    public List<ItemStack> guaranteedItemOutputs() {
        List<ItemStack> out = new ArrayList<>();
        for (ItemOutput output : itemOutputs) {
            if (output.chance() >= 1.0D) {
                out.add(output.stack());
            }
        }
        return out;
    }

    /** 有没有至少一件必出产出（必出物品，或确定性的液体 / 气体产出）。 */
    public boolean hasGuaranteedOutputs() {
        if (!fluidOutputs.isEmpty() || !gasOutputs.isEmpty()) {
            return true;
        }
        for (ItemOutput output : itemOutputs) {
            if (output.chance() >= 1.0D) {
                return true;
            }
        }
        return false;
    }

    /**
     * <b>最坏情况全量物品产出</b>（含概率条目按 full count）—— 启动前干跑用，
     * 保证「启动后无论怎么掷骰，输出缓冲都放得下」，运行中不会中途堵死。
     */
    public List<ItemStack> potentialItemOutputs() {
        List<ItemStack> out = new ArrayList<>(itemOutputs.size());
        for (ItemOutput output : itemOutputs) {
            out.add(output.stack());
        }
        return out;
    }

    /** 三类输入条目总数（多配方竞争的第二排序键）。 */
    public int inputEntryCount() {
        return itemInputs.size() + fluidInputs.size() + gasInputs.size();
    }

    /** 一次消耗的输入总览（仅调试 / 护目镜用；不参与扣料）。 */
    public boolean hasInputs() {
        return !itemInputs.isEmpty() || !fluidInputs.isEmpty() || !gasInputs.isEmpty();
    }

    // ── Recipe ────────────────────────────────────────────────────────────

    /**
     * 输入是否命中本配方（纯判定、不改状态）。
     * <ol>
     *   <li>物品：按 {@code itemInputs} 顺序逐条按数量贪心匹配；</li>
     *   <li>液体：同种流体跨罐求和（同一种流体写了多条时按总量合并判断）；</li>
     *   <li>气体：交 {@link GasMachineBalance#planGasConsume} —— 纯气按物种直接匹配；
     *       {@code mixed_gas} 按成分千分比匹配 / 扣减（与气体机器同一套纯函数）；</li>
     *   <li>三类全满足且输入非全空 ⇒ true。</li>
     * </ol>
     */
    @Override
    public boolean matches(Input input, Level level) {
        if (input == null || input.isEmpty()) {
            return false;
        }
        // ① 物品
        List<ItemStack> items = input.items();
        int[] remaining = new int[items.size()];
        for (int i = 0; i < items.size(); i++) {
            ItemStack stack = items.get(i);
            remaining[i] = stack == null || stack.isEmpty() ? 0 : stack.getCount();
        }
        List<boolean[]> rows = new ArrayList<>();
        for (ItemInput need : itemInputs) {
            boolean[] row = new boolean[items.size()];
            for (int i = 0; i < items.size(); i++) {
                ItemStack stack = items.get(i);
                row[i] = stack != null && !stack.isEmpty() && need.ingredient().test(stack);
            }
            for (int k = 0; k < need.count(); k++) {
                rows.add(row);
            }
        }
        if (ChemistryPoolBalance.greedyConsume(remaining,
                rows.toArray(new boolean[0][])) == null) {
            return false;
        }
        // ② 液体（跨罐求和）
        if (!tanksSatisfy(input.liquids(), fluidInputs)) {
            return false;
        }
        // ③ 气体（纯气按物种 / mixed_gas 按成分；与气体机器同一套纯函数）
        if (!gasInputs.isEmpty()) {
            List<FluidStack> gases = input.gases();
            GasMachineBalance.GasTankState[] tanks =
                    new GasMachineBalance.GasTankState[gases.size()];
            for (int i = 0; i < tanks.length; i++) {
                tanks[i] = MachineRecipe.toTankState(gases.get(i));
            }
            if (GasMachineBalance.planGasConsume(tanks, gasNeeds()) == null) {
                return false;
            }
        }
        return true;
    }

    private static boolean tanksSatisfy(List<FluidStack> tanks, List<FluidAmount> demands) {
        if (demands.isEmpty()) {
            return true;
        }
        Map<Fluid, Integer> total = new LinkedHashMap<>();
        for (FluidAmount need : demands) {
            total.merge(need.fluid(), need.amount(), Integer::sum);
        }
        for (Map.Entry<Fluid, Integer> e : total.entrySet()) {
            FluidStack probe = new FluidStack(e.getKey(), 1);
            String id = fluidId(e.getKey());
            List<String> ids = new ArrayList<>();
            List<Integer> amounts = new ArrayList<>();
            for (FluidStack tank : tanks) {
                if (tank != null && !tank.isEmpty()
                        && FluidStack.isSameFluidSameComponents(tank, probe)) {
                    ids.add(id);
                    amounts.add(tank.getAmount());
                }
            }
            int[] amts = new int[amounts.size()];
            for (int i = 0; i < amts.length; i++) {
                amts[i] = amounts.get(i);
            }
            if (!ChemistryPoolBalance.fluidMatch(ids.toArray(new String[0]), amts,
                    id, e.getValue())) {
                return false;
            }
        }
        return true;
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
        return itemOutputs.isEmpty() ? ItemStack.EMPTY : itemOutputs.get(0).stack();
    }

    @Override
    public NonNullList<Ingredient> getIngredients() {
        NonNullList<Ingredient> list = NonNullList.create();
        for (ItemInput input : itemInputs) {
            list.add(input.ingredient());
        }
        return list;
    }

    @Override
    public RecipeSerializer<?> getSerializer() {
        return ModRecipes.CHEMISTRY_POOL_SERIALIZER.get();
    }

    @Override
    public RecipeType<?> getType() {
        return ModRecipes.CHEMISTRY_POOL.get();
    }

    /**
     * <b>配方输入快照</b>：18 格输入物品 + 2 只液体输入罐 + 2 只气体输入罐。
     */
    public record Input(List<ItemStack> items, List<FluidStack> liquids,
                        List<FluidStack> gases) implements RecipeInput {

        /** 防御性拷贝：外部拿着快照改不动缓冲。 */
        public Input {
            List<ItemStack> itemCopies = new ArrayList<>();
            if (items != null) {
                for (ItemStack stack : items) {
                    itemCopies.add(stack == null ? ItemStack.EMPTY : stack.copy());
                }
            }
            items = List.copyOf(itemCopies);
            List<FluidStack> liquidCopies = new ArrayList<>();
            if (liquids != null) {
                for (FluidStack stack : liquids) {
                    liquidCopies.add(stack == null ? FluidStack.EMPTY : stack.copy());
                }
            }
            liquids = List.copyOf(liquidCopies);
            List<FluidStack> gasCopies = new ArrayList<>();
            if (gases != null) {
                for (FluidStack stack : gases) {
                    gasCopies.add(stack == null ? FluidStack.EMPTY : stack.copy());
                }
            }
            gases = List.copyOf(gasCopies);
        }

        @Override
        public ItemStack getItem(int index) {
            return items.get(index);
        }

        @Override
        public int size() {
            return items.size();
        }

        @Override
        public boolean isEmpty() {
            for (ItemStack stack : items) {
                if (!stack.isEmpty()) {
                    return false;
                }
            }
            for (FluidStack stack : liquids) {
                if (!stack.isEmpty()) {
                    return false;
                }
            }
            for (FluidStack stack : gases) {
                if (!stack.isEmpty()) {
                    return false;
                }
            }
            return true;
        }
    }

    /** 序列化器 —— 只把 {@link #CODEC} / {@link #STREAM_CODEC} 交出去。 */
    public static class Serializer implements RecipeSerializer<ChemistryPoolRecipe> {

        @Override
        public MapCodec<ChemistryPoolRecipe> codec() {
            return CODEC;
        }

        @Override
        public StreamCodec<RegistryFriendlyByteBuf, ChemistryPoolRecipe> streamCodec() {
            return STREAM_CODEC;
        }
    }
}

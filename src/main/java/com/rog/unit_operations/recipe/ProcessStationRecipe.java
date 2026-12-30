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
import com.mojang.serialization.DataResult;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.rog.unit_operations.block.StationBalance;
import com.rog.unit_operations.block.StationKind;
import com.rog.unit_operations.bootstrap.ModFabItems;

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
import net.minecraft.world.level.material.Fluid;
import net.neoforged.neoforge.fluids.FluidStack;

/**
 * <b>通用工位配方</b> —— 19 个工位共用的一种配方类型。
 *
 * <h2>🔴 为什么只有一种配方类型</h2>
 * 19 个工位共用同一个方块类、同一个 BE、同一种配方；差异只在 {@link #station} 字段
 * （{@link StationKind}）+ 物品 / 流体 / 产出 / 档位规则。
 *
 * <h2>🔴 JSON 只写「身份」，不写「量」</h2>
 * 刻数 / 流体量 / FE / 应力全部在 {@link StationBalance} ⇒ 结构上不可能出现
 * 「JSON 一个数、Java 一个数」。JSON 可以写的数量只有<b>产出数</b>
 * （{@link #resultCount} / {@link #byproductCount}），因为它是配方的身份差异，
 * 不是工位的物理参数。
 *
 * <h2>🔴 {@code chance} 是【概率】，不是 Create 的权重</h2>
 * 本工程里 {@code chance = 0.92} 表示<b>92% 成功、8% 转 {@code fail_result}</b>；
 * 不是「权重 0.92 和其他条目一起归一化」。范围 0..1，缺省 1.0（必成）。
 * 判定在 BE 完成时掷一次骰（{@link #succeeds(RandomSource)}），
 * 配方本身保持纯函数。
 *
 * <h2>🔴 {@code tier} / {@code layer} 与 {@code tier_op} / {@code layer_op}</h2>
 * <ul>
 *   <li>{@code tier} / {@code layer}（可选）：<b>输入约束</b> —— 写了就要求 subject
 *       的对应组件严格相等（{@code ModFabItems.tierOf / layerOf}）；</li>
 *   <li>{@code tier_op}：<b>产物上怎么写档位</b> ——
 *       {@code NONE} / {@code COPY}（照抄 subject）/ {@code SET}（用 {@code tier}）/
 *       {@code CHIP_TIER}（用电子束站当前选中的档位）；</li>
 *   <li>{@code layer_op}：{@code NONE} / {@code COPY} / {@code NEXT}（subject 层号 +1）/
 *       {@code SET}（用 {@code layer}）。</li>
 * </ul>
 *
 * <h2>🔴 subject（被加工的那一叠）</h2>
 * 每条配方的<b>第一个 ingredient</b> 恰好匹配 {@link Input#subject()}；
 * 其余 ingredient 在工位输入格里贪心匹配。这样同一条配方在「传送带上经过」与
 * 「手动塞进输入格」两条路径上语义一致 —— 传送带把经过的物品当 subject。
 *
 * @param station       工位种类
 * @param ingredients   物品条件（第一个匹配 subject，其余匹配输入格）
 * @param fluid         可缺省流体（显影 = NaOH；刻蚀 = 氯气；氧化 / 去胶 = 氧气 …）
 * @param result        主产物
 * @param resultCount   主产物数量（缺省 1）
 * @param byproduct     可缺省副产
 * @param byproductCount 副产数量（缺省 1）
 * @param chance        成功率（<b>概率</b> 0..1，缺省 1.0）
 * @param failResult    可缺省失败产物（chance &lt; 1 时掷骰落在这里）
 * @param chipTier      电子束直写要求的<b>精确</b>档位（缺省 0）；其它站不参与匹配
 * @param tier          输入档位约束（可选）
 * @param layer         输入层号约束（可选）
 * @param tierOp        产物档位写法（缺省 NONE）
 * @param layerOp       产物层号写法（缺省 NONE）
 */
public record ProcessStationRecipe(
        StationKind station,
        List<Ingredient> ingredients,
        Optional<Fluid> fluid,
        Item result,
        int resultCount,
        Optional<Item> byproduct,
        int byproductCount,
        double chance,
        Optional<Item> failResult,
        int chipTier,
        Optional<Integer> tier,
        Optional<Integer> layer,
        TierOp tierOp,
        LayerOp layerOp) implements Recipe<ProcessStationRecipe.Input> {

    /** 产物档位的写法。 */
    public enum TierOp {
        /** 不写档位组件。 */
        NONE,
        /** 照抄 subject 的档位。 */
        COPY,
        /** 写 {@link ProcessStationRecipe#tier} 给的档位。 */
        SET,
        /** 写电子束站当前选中的档位（{@link Input#selectedTier()}）。 */
        CHIP_TIER;

        /** JSON / 网络里的编解码（大小写不敏感；认不出给出明确错误）。 */
        public static final Codec<TierOp> CODEC = Codec.STRING.comapFlatMap(
                name -> {
                    for (TierOp op : values()) {
                        if (op.name().equalsIgnoreCase(name)) {
                            return DataResult.success(op);
                        }
                    }
                    return DataResult.error(() -> "未知 tier_op: " + name);
                },
                TierOp::name);
    }

    /** 产物层号的写法。 */
    public enum LayerOp {
        /** 不写层号组件。 */
        NONE,
        /** 照抄 subject 的层号。 */
        COPY,
        /** subject 层号 + 1（下一层）。 */
        NEXT,
        /** 写 {@link ProcessStationRecipe#layer} 给的层号。 */
        SET;

        /** JSON / 网络里的编解码（大小写不敏感；认不出给出明确错误）。 */
        public static final Codec<LayerOp> CODEC = Codec.STRING.comapFlatMap(
                name -> {
                    for (LayerOp op : values()) {
                        if (op.name().equalsIgnoreCase(name)) {
                            return DataResult.success(op);
                        }
                    }
                    return DataResult.error(() -> "未知 layer_op: " + name);
                },
                LayerOp::name);
    }

    /** 工位种类在 JSON / 网络里的编解码（认不出时给出明确错误，不静默落到 0）。 */
    private static final Codec<StationKind> STATION_CODEC = Codec.STRING.comapFlatMap(
            id -> {
                StationKind kind = StationKind.byId(id);
                return kind == null
                        ? DataResult.error(() -> "未知工位种类: " + id)
                        : DataResult.success(kind);
            },
            StationKind::id);

    /** JSON 编解码（老 JSON 不写新字段 ⇒ 取缺省值，向后兼容）。 */
    public static final MapCodec<ProcessStationRecipe> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
            STATION_CODEC.fieldOf("station").forGetter(ProcessStationRecipe::station),
            Ingredient.CODEC_NONEMPTY.listOf().fieldOf("ingredients").forGetter(ProcessStationRecipe::ingredients),
            BuiltInRegistries.FLUID.byNameCodec().optionalFieldOf("fluid").forGetter(ProcessStationRecipe::fluid),
            BuiltInRegistries.ITEM.byNameCodec().fieldOf("result").forGetter(ProcessStationRecipe::result),
            Codec.INT.optionalFieldOf("result_count", 1).forGetter(ProcessStationRecipe::resultCount),
            BuiltInRegistries.ITEM.byNameCodec().optionalFieldOf("byproduct").forGetter(ProcessStationRecipe::byproduct),
            Codec.INT.optionalFieldOf("byproduct_count", 1).forGetter(ProcessStationRecipe::byproductCount),
            Codec.DOUBLE.optionalFieldOf("chance", 1.0).forGetter(ProcessStationRecipe::chance),
            BuiltInRegistries.ITEM.byNameCodec().optionalFieldOf("fail_result").forGetter(ProcessStationRecipe::failResult),
            Codec.INT.optionalFieldOf("chip_tier", 0).forGetter(ProcessStationRecipe::chipTier),
            Codec.INT.optionalFieldOf("tier").forGetter(ProcessStationRecipe::tier),
            Codec.INT.optionalFieldOf("layer").forGetter(ProcessStationRecipe::layer),
            TierOp.CODEC.optionalFieldOf("tier_op", TierOp.NONE).forGetter(ProcessStationRecipe::tierOp),
            LayerOp.CODEC.optionalFieldOf("layer_op", LayerOp.NONE).forGetter(ProcessStationRecipe::layerOp)
    ).apply(instance, ProcessStationRecipe::new));

    /** 物品 / 流体的网络编解码（走注册表 id，不写死资源路径）。 */
    private static final StreamCodec<RegistryFriendlyByteBuf, Item> ITEM_CODEC =
            ByteBufCodecs.registry(Registries.ITEM);
    private static final StreamCodec<RegistryFriendlyByteBuf, Fluid> FLUID_CODEC =
            ByteBufCodecs.registry(Registries.FLUID);

    /**
     * 网络同步编解码。
     *
     * <p>写成显式 {@link StreamCodec#of} 而不是 {@code composite}：本记录有 14 个组件，
     * 显式写法的顺序就是协议，改字段时必须同步改这里（编译期不会提示顺序错）。
     */
    public static final StreamCodec<RegistryFriendlyByteBuf, ProcessStationRecipe> STREAM_CODEC =
            StreamCodec.of(ProcessStationRecipe::encode, ProcessStationRecipe::decode);

    private static void encode(RegistryFriendlyByteBuf buf, ProcessStationRecipe recipe) {
        buf.writeUtf(recipe.station.id());
        buf.writeVarInt(recipe.ingredients.size());
        for (Ingredient ingredient : recipe.ingredients) {
            Ingredient.CONTENTS_STREAM_CODEC.encode(buf, ingredient);
        }
        buf.writeBoolean(recipe.fluid.isPresent());
        recipe.fluid.ifPresent(f -> FLUID_CODEC.encode(buf, f));
        ITEM_CODEC.encode(buf, recipe.result);
        buf.writeVarInt(recipe.resultCount);
        buf.writeBoolean(recipe.byproduct.isPresent());
        recipe.byproduct.ifPresent(i -> ITEM_CODEC.encode(buf, i));
        buf.writeVarInt(recipe.byproductCount);
        buf.writeDouble(recipe.chance);
        buf.writeBoolean(recipe.failResult.isPresent());
        recipe.failResult.ifPresent(i -> ITEM_CODEC.encode(buf, i));
        buf.writeVarInt(recipe.chipTier);
        buf.writeBoolean(recipe.tier.isPresent());
        recipe.tier.ifPresent(buf::writeVarInt);
        buf.writeBoolean(recipe.layer.isPresent());
        recipe.layer.ifPresent(buf::writeVarInt);
        buf.writeEnum(recipe.tierOp);
        buf.writeEnum(recipe.layerOp);
    }

    private static ProcessStationRecipe decode(RegistryFriendlyByteBuf buf) {
        StationKind station = StationKind.byId(buf.readUtf());
        if (station == null) {
            throw new IllegalStateException("网络包里的工位种类认不出");
        }
        int ingredientCount = buf.readVarInt();
        List<Ingredient> ingredients = new ArrayList<>(ingredientCount);
        for (int i = 0; i < ingredientCount; i++) {
            ingredients.add(Ingredient.CONTENTS_STREAM_CODEC.decode(buf));
        }
        Optional<Fluid> fluid = buf.readBoolean() ? Optional.of(FLUID_CODEC.decode(buf)) : Optional.empty();
        Item result = ITEM_CODEC.decode(buf);
        int resultCount = buf.readVarInt();
        Optional<Item> byproduct = buf.readBoolean() ? Optional.of(ITEM_CODEC.decode(buf)) : Optional.empty();
        int byproductCount = buf.readVarInt();
        double chance = buf.readDouble();
        Optional<Item> failResult = buf.readBoolean() ? Optional.of(ITEM_CODEC.decode(buf)) : Optional.empty();
        int chipTier = buf.readVarInt();
        Optional<Integer> tier = buf.readBoolean() ? Optional.of(buf.readVarInt()) : Optional.empty();
        Optional<Integer> layer = buf.readBoolean() ? Optional.of(buf.readVarInt()) : Optional.empty();
        TierOp tierOp = buf.readEnum(TierOp.class);
        LayerOp layerOp = buf.readEnum(LayerOp.class);
        return new ProcessStationRecipe(station, ingredients, fluid, result, resultCount,
                byproduct, byproductCount, chance, failResult, chipTier,
                tier, layer, tierOp, layerOp);
    }

    /**
     * 本配方产出的实物清单（<b>不带输入时的默认</b>：主产物 + 副产，不写档位组件）。
     *
     * <p>JEI / 配方书这类「只看身份」的场景调它；真正加工请用
     * {@link #resultStacks(Input)}（带组件与档位规则）。
     *
     * @return 主产物 + 副产（可能 1~2 件）
     */
    public List<ItemStack> resultStacks() {
        List<ItemStack> out = new ArrayList<>(2);
        out.add(new ItemStack(result, resultCount));
        byproduct.ifPresent(item -> out.add(new ItemStack(item, byproductCount)));
        return out;
    }

    /**
     * <b>带输入</b>的产出清单：主产物按 {@link #tierOp} / {@link #layerOp} 写组件，
     * 再追加副产。
     *
     * @param input 命中的输入（提供 subject / selectedTier）
     * @return 主产物 + 副产
     */
    public List<ItemStack> resultStacks(Input input) {
        ItemStack main = new ItemStack(result, resultCount);
        applyComponentOps(main, input);
        List<ItemStack> out = new ArrayList<>(2);
        out.add(main);
        byproduct.ifPresent(item -> out.add(new ItemStack(item, byproductCount)));
        return out;
    }

    /** 失败时的产物（没有 {@code fail_result} 就空清单）。 */
    public List<ItemStack> failureStacks() {
        if (failResult.isEmpty()) {
            return List.of();
        }
        return List.of(new ItemStack(failResult.get(), 1));
    }

    /**
     * <b>掷一次成功骰</b>（{@code chance} 是概率，不是权重）。
     *
     * @param random 世界随机源
     * @return {@code chance >= 1} 恒真；否则 {@code random.nextDouble() < chance}
     */
    public boolean succeeds(RandomSource random) {
        if (chance >= 1.0D) {
            return true;
        }
        if (chance <= 0.0D) {
            return false;
        }
        return random.nextDouble() < chance;
    }

    /** 按 {@code tier_op} / {@code layer_op} 给产物写组件。 */
    private void applyComponentOps(ItemStack main, Input input) {
        switch (tierOp) {
            case NONE -> {
                // 不写档位
            }
            case COPY -> ModFabItems.copyTierFrom(main, input.subject());
            case SET -> ModFabItems.withTier(main, tier.orElse(0));
            case CHIP_TIER -> ModFabItems.withTier(main, Math.max(0, input.selectedTier()));
        }
        switch (layerOp) {
            case NONE -> {
                // 不写层号
            }
            case COPY -> ModFabItems.copyLayerFrom(main, input.subject());
            case NEXT -> ModFabItems.withLayer(main, ModFabItems.layerOf(input.subject()) + 1);
            case SET -> ModFabItems.withLayer(main, layer.orElse(0));
        }
    }

    /**
     * 输入是否命中本配方。
     *
     * <ol>
     *   <li>工位种类一致；</li>
     *   <li>电子束直写：{@code input.selectedTier() == chipTier}（<b>精确相等</b>，
     *       不是 {@code >=}；由 GUI 让玩家在已解锁档位里选）；</li>
     *   <li>第一个 ingredient 匹配 {@link Input#subject()}；写了 {@code tier} / {@code layer}
     *       就要求 subject 的组件严格相等；</li>
     *   <li>其余 ingredient 在 {@link Input#items()} 里<b>按数量</b>匹配
     *       （同一槽的 2 件可以满足两条同种 ingredient）；</li>
     *   <li>配方要求流体时，罐里必须是同种流体且量 ≥ {@link StationBalance#fluidMbOf}。</li>
     * </ol>
     */
    @Override
    public boolean matches(Input input, Level level) {
        if (input.station() != station) {
            return false;
        }
        // 🔴 直写：GUI 选中的档位必须与配方要求精确相等（空槽 / 默认 = 取芯片最高档）。
        if (station == StationKind.EBEAM && input.selectedTier() != chipTier) {
            return false;
        }
        if (ingredients.isEmpty()) {
            return false;
        }
        ItemStack subject = input.subject();
        if (subject.isEmpty() || !ingredients.get(0).test(subject)) {
            return false;
        }
        if (tier.isPresent() && ModFabItems.tierOf(subject) != tier.get()) {
            return false;
        }
        if (layer.isPresent() && ModFabItems.layerOf(subject) != layer.get()) {
            return false;
        }
        if (!hasAllIngredients(input.items(),
                ingredients.subList(1, ingredients.size()))) {
            return false;
        }
        if (fluid.isPresent()) {
            int need = StationBalance.fluidMbOf(station);
            if (need <= 0) {
                return false;
            }
            return !input.fluid().isEmpty()
                    && input.fluid().getFluid() == fluid.get()
                    && input.fluid().getAmount() >= need;
        }
        return true;
    }

    /**
     * <b>按数量</b>匹配：每个槽的可用件数 = {@code stack.getCount()}，
     * 同一槽可以连续满足多条同种 ingredient。
     *
     * <p>例：{@code [石英×2, 煤×1]} 满足 {@code [石英, 石英, 煤]}；
     * {@code [石英×1, 煤×1]} 不满足。这是「同格重复配料」的必要条件 ——
     * 旧的「一格只能用一次」会让 2 个石英塞在 1 格里时配方永远对不上。
     *
     * @param stacks 输入格（可为空栈）
     * @param needs  配方要求（已去掉 subject 那一条）
     * @return 是否全部满足
     */
    public static boolean hasAllIngredients(List<ItemStack> stacks, List<Ingredient> needs) {
        int[] remaining = new int[stacks.size()];
        for (int i = 0; i < stacks.size(); i++) {
            ItemStack stack = stacks.get(i);
            remaining[i] = stack.isEmpty() ? 0 : stack.getCount();
        }
        for (Ingredient need : needs) {
            boolean found = false;
            for (int i = 0; i < stacks.size(); i++) {
                if (remaining[i] <= 0) {
                    continue;
                }
                if (need.test(stacks.get(i))) {
                    remaining[i]--;
                    found = true;
                    break;
                }
            }
            if (!found) {
                return false;
            }
        }
        return true;
    }

    @Override
    public ItemStack assemble(Input input, HolderLookup.Provider registries) {
        if (input == null) {
            return getResultItem(registries);
        }
        List<ItemStack> results = resultStacks(input);
        return results.isEmpty() ? getResultItem(registries) : results.get(0);
    }

    @Override
    public boolean canCraftInDimensions(int width, int height) {
        return false;
    }

    @Override
    public ItemStack getResultItem(HolderLookup.Provider registries) {
        return new ItemStack(result, resultCount);
    }

    @Override
    public NonNullList<Ingredient> getIngredients() {
        NonNullList<Ingredient> list = NonNullList.create();
        list.addAll(ingredients);
        return list;
    }

    @Override
    public RecipeSerializer<?> getSerializer() {
        return ModRecipes.PROCESS_STATION_SERIALIZER.get();
    }

    @Override
    public RecipeType<?> getType() {
        return ModRecipes.PROCESS_STATION.get();
    }

    /**
     * <b>本配方的输入</b>：工位种类 + subject（被加工的那一叠）+ 其余输入格 + 罐里的流体
     * + 芯片档位。
     *
     * <p>{@link RecipeInput#getItem(int)} 的口径：下标 0 = subject，其后 = {@link #items}。
     * 配方匹配只看「有没有」，不看「在哪一格」。
     *
     * @param station      工位种类
     * @param items        <b>除 subject 以外</b>的输入格
     * @param fluid        罐里的流体
     * @param chipTier     芯片槽最高档
     * @param subject      被加工的那一叠（传送带经过的物品 / 手动路径里被选中的那格）
     * @param selectedTier 电子束当前选中档位（其他站传 {@code -1}）
     */
    public record Input(StationKind station, List<ItemStack> items, FluidStack fluid,
                        int chipTier, ItemStack subject, int selectedTier) implements RecipeInput {

        /** 防御性拷贝：null 流体归为 EMPTY、null subject 归为空栈。 */
        public Input {
            items = List.copyOf(items);
            fluid = fluid == null ? FluidStack.EMPTY : fluid;
            subject = subject == null ? ItemStack.EMPTY : subject;
        }

        @Override
        public ItemStack getItem(int index) {
            if (index == 0) {
                return subject;
            }
            int i = index - 1;
            return i >= 0 && i < items.size() ? items.get(i) : ItemStack.EMPTY;
        }

        @Override
        public int size() {
            return items.size() + 1;
        }

        /** 非空物品的个数（调试 / 读数用）。 */
        public int nonEmptyCount() {
            int n = subject.isEmpty() ? 0 : 1;
            for (ItemStack stack : items) {
                if (!stack.isEmpty()) {
                    n++;
                }
            }
            return n;
        }
    }

    /** 序列化器 —— 只把 {@link #CODEC} / {@link #STREAM_CODEC} 交出去。 */
    public static class Serializer implements RecipeSerializer<ProcessStationRecipe> {

        @Override
        public MapCodec<ProcessStationRecipe> codec() {
            return CODEC;
        }

        @Override
        public StreamCodec<RegistryFriendlyByteBuf, ProcessStationRecipe> streamCodec() {
            return STREAM_CODEC;
        }
    }

    /** 调试用：把「要了哪些料」拼成一行（自测 / 日志）。 */
    public String describeNeeds() {
        List<String> parts = new ArrayList<>();
        for (Ingredient ingredient : ingredients) {
            parts.add(ingredient.toString());
        }
        if (fluid.isPresent()) {
            parts.add(fluid.get().toString() + " " + StationBalance.fluidMbOf(station) + "mB");
        }
        return String.join(" + ", parts);
    }
}

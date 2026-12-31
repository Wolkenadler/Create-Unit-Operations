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
import com.rog.unit_operations.block.GasMachineBalance.GasAmount;
import com.rog.unit_operations.block.GasMachineBalance.GasTankState;
import com.rog.unit_operations.bootstrap.ModDataComponents;
import com.rog.unit_operations.fluid.ModFluids;
import com.rog.unit_operations.gas.thermo.GasSpeciesRegistry;

import net.minecraft.core.HolderLookup;
import net.minecraft.core.NonNullList;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.tags.TagKey;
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
import net.neoforged.neoforge.fluids.SimpleFluidContent;

/**
 * <b>气体机器配方（{@code unit_operations:machine_recipe}）</b> ——
 * 深冷空分塔 / 合成氨塔（以及后续蒸汽重整炉 / 臭氧发生器 / 气相沉积炉 / 气体混配器）
 * 共用的一种配方类型（设计 §5.6）。
 *
 * <h2>🔴 JSON 形状（逐字照 方案 §5.6 落盘示例）</h2>
 * <pre>
 * {
 *   "type": "unit_operations:machine_recipe",
 *   "machine": "cryo_air_tower",
 *   "inputs":  { "items":  [ {"item": "unit_operations:x", "count": 1} ],   // 或 {"tag": "minecraft:coals"} / {"item": "#minecraft:coals"}
 *                "fluids": [ {"fluid": "minecraft:water", "amount": 1000} ],
 *                "gases":  [ {"gas": "unit_operations:steam", "amount": 1000} ] },
 *   "outputs": { "items": [...], "fluids": [...],
 *                "gases":  [ {"gas": "unit_operations:mixed_gas", "amount": 4000,
 *                             "comp": {"nitrogen": 780, "oxygen": 210, "argon": 9, "carbon_dioxide": 1}} ] },
 *   "ticks": 200, "fe": 4000, "stress": 64, "heat": "—"
 * }
 * </pre>
 *
 * <h2>🔴 气体条目口径</h2>
 * <ul>
 *   <li>{@code gas} = 流体 id（如 {@code unit_operations:ammonia} / {@code unit_operations:mixed_gas}）；</li>
 *   <li>{@code comp}（可选）= 成分千分比表，<b>键写物种短名</b>（{@code nitrogen} / {@code oxygen} /
 *       {@code argon} / {@code carbon_dioxide} / {@code hydrogen} / …）或完整 id，codec 统一归一成
 *       {@code unit_operations:<短名>}（与 {@code ModFluids.GasComposition} 的
 *       {@code Map<ResourceLocation,Integer>} 同口径；和必须恰为 1000）；</li>
 *   <li>只有 {@code mixed_gas} 允许 / 需要带 {@code comp}：输出 {@code mixed_gas} 必须带，
 *       输入 {@code mixed_gas} 带 comp = 指定成分，不带 = 任意成分；
 *       <b>纯气条目不带 comp，按物种直接匹配</b>（合成氨塔本轮就是纯气两路
 *       N₂ 500 + H₂ 1500 → NH₃ 1000，照设计注「也可写成纯气 N₂ 500 + H₂ 1500」）。</li>
 * </ul>
 *
 * <h2>🔴 条件字段</h2>
 * <ul>
 *   <li>{@code ticks} 加工刻数；{@code fe} 每条配方总 FE（BE 按
 *       {@link GasMachineBalance#fePerTick(int,int)} 按刻分摊）；{@code stress} 运转所需 SU；</li>
 *   <li>{@code heat} = {@code "—"} / {@code "加热"} / {@code "高温"}（机内电加热：
 *       FE 供电充足即满足，不加烈焰人锚点）。</li>
 * </ul>
 *
 * <h2>🔴 加载期校验</h2>
 * {@link #CODEC} 用 {@code flatXmap} 在数据包加载期调 {@link #validate()}：machine 必须是
 * 八台气体机器之一（{@link GasMachineBalance#KNOWN_MACHINES}）、至少一条产出、
 * 每条 item / fluid 条目的 id 非空合法、气体 id 是 {@link GasSpeciesRegistry} 已知物种
 * （{@code indexOf >= 0}）或混合气、comp 千分比和 = 1000 且键是已知物种、comp 只挂在
 * mixed_gas 上、mixed_gas 输出必须带 comp、{@code heat ≠ —} 必须配 {@code fe > 0}
 * 等「永远配不出来」的写错法在加载期进日志报错，而不是运行时静默卡死。
 * <p>注：<b>输入允许为空</b>（大气收集机的 {@code gas_air_collect} 从环境免费取气，无进料）。
 */
public record MachineRecipe(
        String machine,
        List<ItemSpec> itemInputs,
        List<FluidAmount> fluidInputs,
        List<GasSpec> gasInputs,
        List<ItemOut> itemOutputs,
        List<FluidAmount> fluidOutputs,
        List<GasSpec> gasOutputs,
        int ticks,
        int fe,
        int stress,
        GasMachineBalance.Heat heat) implements Recipe<MachineRecipe.Input> {

    // ── 条目类型 ──────────────────────────────────────────────────────────

    /**
     * 物品输入：{@code item} / {@code tag} 二选一 + 一次启动消耗的总件数（缺省 1）
     * + 可选 {@code bottle_fluid}（气瓶内容物要求，气体混配器用）。
     * <p>支持三种写法：{@code {"item":"unit_operations:x"}}、
     * {@code {"tag":"minecraft:coals"}}、{@code {"item":"#minecraft:coals"}}
     * （带 # 的 item 按 tag 解析，照 方案 §5.6 落盘示例）。
     *
     * <h2>🔴 {@code bottle_fluid}（2026-12-26 第二批新增）</h2>
     * 气体混配器的 5 条 {@code gas_mix_*} 配方吃「气瓶（某气）×N」：
     * {@code items[].bottle_fluid} 写气体流体 id（如 {@code unit_operations:nitrogen}；
     * 不带冒号的短名补 {@code unit_operations:} 前缀）。匹配时除了物品 id 必须是
     * {@code unit_operations:gas_bottle}，还要求该气瓶数据组件
     * {@code unit_operations:fluid_content} 里的气体流体 id 与之相同且是<b>满瓶</b>
     * （存量 == {@link GasMachineBalance#BOTTLE_FLUID_CAPACITY}，与
     * {@code GasBottleFluidHandler.CAPACITY} 同口径；1 mB 残瓶不算原料）
     * （纯类判定 {@link GasMachineBalance#bottleFluidMatches}）；不一致不算原料。
     * 空串（缺省）= 不限制瓶内气体。消耗整瓶（不返空瓶，按设计 {@code items_out} 为空）。
     */
    public record ItemSpec(String itemId, String tagId, int count, String bottleFluid,
                           boolean bottleEmpty) {

        /** 「不限制瓶内气体」的原样写法。 */
        public static final String ANY_BOTTLE_FLUID = "";

        public static final Codec<ItemSpec> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.STRING.optionalFieldOf("item", "").forGetter(ItemSpec::itemId),
                Codec.STRING.optionalFieldOf("tag", "").forGetter(ItemSpec::tagId),
                Codec.INT.optionalFieldOf("count", 1).forGetter(ItemSpec::count),
                Codec.STRING.optionalFieldOf("bottle_fluid", "")
                        .forGetter(ItemSpec::bottleFluid),
                Codec.BOOL.optionalFieldOf("bottle_empty", false)
                        .forGetter(ItemSpec::bottleEmpty)
        ).apply(instance, ItemSpec::new));

        /** 旧 4 参写法（{@code bottle_empty} 缺省 false）。 */
        public ItemSpec(String itemId, String tagId, int count, String bottleFluid) {
            this(itemId, tagId, count, bottleFluid, false);
        }

        /** 归一：# 前缀搬进 tagId；数量至少 1；bottle_fluid 短名补命名空间。 */
        public ItemSpec {
            String item = itemId == null ? "" : itemId.trim();
            String tag = tagId == null ? "" : tagId.trim();
            if (item.startsWith("#")) {
                if (tag.isEmpty()) {
                    tag = item.substring(1);
                }
                item = "";
            }
            if (tag.startsWith("#")) {
                tag = tag.substring(1);
            }
            itemId = item;
            tagId = tag;
            count = Math.max(1, count);
            String bottle = bottleFluid == null ? "" : bottleFluid.trim();
            if (!bottle.isEmpty() && bottle.indexOf(':') < 0) {
                bottle = GasMachineBalance.normalizeFluidId(bottle);
            }
            bottleFluid = bottle;
        }

        /** @return 是不是 tag 原料 */
        public boolean isTag() {
            return !this.tagId.isEmpty();
        }

        /** @return 原料 / tag 的 id（不带 #） */
        public String key() {
            return isTag() ? this.tagId : this.itemId;
        }

        /** @return 是否要求气瓶内装指定气体 */
        public boolean hasBottleFluid() {
            return !this.bottleFluid.isEmpty();
        }
    }

    /**
     * 物品产出：{@code id} + 数量（缺省 1；机器配方没有概率条目）
     * + 可选 {@code fluid} / {@code amount} / {@code comp}（灌装台满瓶产出，见 §7.2）。
     * <ul>
     *   <li>{@code fluid}：给产出物品写入 {@code FLUID_CONTENT}（仅 {@code gas_bottle}）；</li>
     *   <li>{@code amount}：写入 mB（缺省 {@code 1000}，校验 1..1000）；</li>
     *   <li>{@code comp}：仅 {@code mixed_gas} 可写；不写 = 从输入继承（携带栈）。</li>
     * </ul>
     */
    public record ItemOut(String itemId, int count, String fluidId, int amount,
                          Map<String, Integer> comp) {

        /** 满瓶缺省量（mB）。 */
        public static final int DEFAULT_AMOUNT = 1000;

        public static final Codec<ItemOut> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.STRING.fieldOf("id").forGetter(ItemOut::itemId),
                Codec.INT.optionalFieldOf("count", 1).forGetter(ItemOut::count),
                Codec.STRING.optionalFieldOf("fluid", "").forGetter(ItemOut::fluidId),
                Codec.INT.optionalFieldOf("amount", DEFAULT_AMOUNT).forGetter(ItemOut::amount),
                Codec.unboundedMap(Codec.STRING, Codec.INT)
                        .optionalFieldOf("comp", Map.of()).forGetter(ItemOut::comp)
        ).apply(instance, ItemOut::new));

        /** 旧 2 参写法（无气体组件）。 */
        public ItemOut(String itemId, int count) {
            this(itemId, count, "", DEFAULT_AMOUNT, Map.of());
        }

        public ItemOut {
            itemId = itemId == null ? "" : itemId.trim();
            count = Math.max(1, count);
            fluidId = fluidId == null ? "" : fluidId.trim();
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

        /** @return 是否给产出物品写入气体组件 */
        public boolean hasFluid() {
            return !this.fluidId.isEmpty();
        }

        /** @return 是否带固定成分表 */
        public boolean hasComp() {
            return !this.comp.isEmpty();
        }
    }

    /** 流体条目：精确流体 id + mB（{@code amount} 缺省 1，至少 1）。 */
    public record FluidAmount(String fluidId, int amount) {

        public static final Codec<FluidAmount> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.STRING.fieldOf("fluid").forGetter(FluidAmount::fluidId),
                Codec.INT.optionalFieldOf("amount", 1).forGetter(FluidAmount::amount)
        ).apply(instance, FluidAmount::new));

        public FluidAmount {
            fluidId = fluidId == null ? "" : fluidId.trim();
            amount = Math.max(1, amount);
        }
    }

    /**
     * 气体条目：{@code gas} 流体 id + {@code amount} mB + 可选 {@code comp} 千分比表。
     * <p>🔴 comp 键在这里统一归一（短名补 {@code unit_operations:}）并存不可变拷贝，
     * 之后全工程（匹配 / 扣减 / 产物 FluidStack 组件）都只看完整 id 的 map。
     */
    public record GasSpec(String gasId, int amount, Map<String, Integer> comp) {

        public static final Codec<GasSpec> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.STRING.fieldOf("gas").forGetter(GasSpec::gasId),
                Codec.INT.optionalFieldOf("amount", 1).forGetter(GasSpec::amount),
                Codec.unboundedMap(Codec.STRING, Codec.INT)
                        .optionalFieldOf("comp", Map.of()).forGetter(GasSpec::comp)
        ).apply(instance, GasSpec::new));

        public GasSpec {
            gasId = gasId == null ? "" : gasId.trim();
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

        /** @return 是否带成分表 */
        public boolean hasComp() {
            return !this.comp.isEmpty();
        }

        /** 转成纯类口径（匹配 / 扣减 / 空间干跑用）。 */
        public GasAmount toBalance() {
            return new GasAmount(this.gasId, this.amount, this.comp);
        }
    }

    /** JSON 里的 {@code inputs} 三件套。 */
    private record Inputs(List<ItemSpec> items, List<FluidAmount> fluids, List<GasSpec> gases) {
        static final Inputs EMPTY = new Inputs(List.of(), List.of(), List.of());

        static final Codec<Inputs> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                ItemSpec.CODEC.listOf().optionalFieldOf("items", List.of()).forGetter(Inputs::items),
                FluidAmount.CODEC.listOf().optionalFieldOf("fluids", List.of()).forGetter(Inputs::fluids),
                GasSpec.CODEC.listOf().optionalFieldOf("gases", List.of()).forGetter(Inputs::gases)
        ).apply(instance, Inputs::new));

        Inputs {
            items = items == null ? List.of() : List.copyOf(items);
            fluids = fluids == null ? List.of() : List.copyOf(fluids);
            gases = gases == null ? List.of() : List.copyOf(gases);
        }
    }

    /** JSON 里的 {@code outputs} 三件套。 */
    private record Outputs(List<ItemOut> items, List<FluidAmount> fluids, List<GasSpec> gases) {

        static final Codec<Outputs> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                ItemOut.CODEC.listOf().optionalFieldOf("items", List.of()).forGetter(Outputs::items),
                FluidAmount.CODEC.listOf().optionalFieldOf("fluids", List.of()).forGetter(Outputs::fluids),
                GasSpec.CODEC.listOf().optionalFieldOf("gases", List.of()).forGetter(Outputs::gases)
        ).apply(instance, Outputs::new));

        Outputs {
            items = items == null ? List.of() : List.copyOf(items);
            fluids = fluids == null ? List.of() : List.copyOf(fluids);
            gases = gases == null ? List.of() : List.copyOf(gases);
        }
    }

    // ── 热档 Codec ────────────────────────────────────────────────────────

    /** 热档字符串 Codec：认不出 ⇒ 加载期 DataResult 报错（不让脏值进运行期）。 */
    private static final Codec<GasMachineBalance.Heat> HEAT_CODEC =
            Codec.STRING.comapFlatMap(s -> {
                GasMachineBalance.Heat h = GasMachineBalance.Heat.parse(s);
                return h == null
                        ? DataResult.error(() -> "未知 heat 值（只认 \"—\" / \"加热\" / \"高温\"）: " + s)
                        : DataResult.success(h);
            }, GasMachineBalance.Heat::label);

    // ── CODEC ─────────────────────────────────────────────────────────────

    private static final MapCodec<MachineRecipe> RAW_CODEC =
            RecordCodecBuilder.mapCodec(instance -> instance.group(
                    Codec.STRING.fieldOf("machine").forGetter(MachineRecipe::machine),
                    Inputs.CODEC.optionalFieldOf("inputs", Inputs.EMPTY).forGetter(r ->
                            new Inputs(r.itemInputs(), r.fluidInputs(), r.gasInputs())),
                    Outputs.CODEC.fieldOf("outputs").forGetter(r ->
                            new Outputs(r.itemOutputs(), r.fluidOutputs(), r.gasOutputs())),
                    Codec.INT.optionalFieldOf("ticks", 100).forGetter(MachineRecipe::ticks),
                    Codec.INT.optionalFieldOf("fe", 0).forGetter(MachineRecipe::fe),
                    Codec.INT.optionalFieldOf("stress", 0).forGetter(MachineRecipe::stress),
                    HEAT_CODEC.optionalFieldOf("heat", GasMachineBalance.Heat.NONE)
                            .forGetter(MachineRecipe::heat)
            ).apply(instance, (machine, inputs, outputs, ticks, fe, stress, heat) ->
                    new MachineRecipe(machine,
                            inputs.items(), inputs.fluids(), inputs.gases(),
                            outputs.items(), outputs.fluids(), outputs.gases(),
                            ticks, fe, stress, heat)));

    /** JSON 编解码（加载期 flatXmap 校验）。 */
    public static final MapCodec<MachineRecipe> CODEC = RAW_CODEC.flatXmap(
            recipe -> {
                String err = recipe.validate();
                return err == null
                        ? DataResult.<MachineRecipe>success(recipe)
                        : DataResult.error(() -> err);
            },
            DataResult::success);

    // ── STREAM_CODEC（显式顺序 = 协议）───────────────────────────────────

    /** 网络同步编解码（编码 / 解码顺序逐字对称，改字段两边一起改）。 */
    public static final StreamCodec<RegistryFriendlyByteBuf, MachineRecipe> STREAM_CODEC =
            StreamCodec.of(MachineRecipe::encode, MachineRecipe::decode);

    private static void encode(RegistryFriendlyByteBuf buf, MachineRecipe r) {
        buf.writeUtf(r.machine);
        buf.writeVarInt(r.ticks);
        buf.writeVarInt(r.fe);
        buf.writeVarInt(r.stress);
        buf.writeEnum(r.heat);
        buf.writeVarInt(r.itemInputs.size());
        for (ItemSpec spec : r.itemInputs) {
            buf.writeUtf(spec.itemId());
            buf.writeUtf(spec.tagId());
            buf.writeVarInt(spec.count());
            buf.writeUtf(spec.bottleFluid());
            buf.writeBoolean(spec.bottleEmpty());
        }
        buf.writeVarInt(r.fluidInputs.size());
        for (FluidAmount a : r.fluidInputs) {
            buf.writeUtf(a.fluidId());
            buf.writeVarInt(a.amount());
        }
        writeGases(buf, r.gasInputs);
        buf.writeVarInt(r.itemOutputs.size());
        for (ItemOut out : r.itemOutputs) {
            buf.writeUtf(out.itemId());
            buf.writeVarInt(out.count());
            buf.writeUtf(out.fluidId());
            buf.writeVarInt(out.amount());
            buf.writeVarInt(out.comp().size());
            for (Map.Entry<String, Integer> e : out.comp().entrySet()) {
                buf.writeUtf(e.getKey());
                buf.writeVarInt(e.getValue());
            }
        }
        buf.writeVarInt(r.fluidOutputs.size());
        for (FluidAmount a : r.fluidOutputs) {
            buf.writeUtf(a.fluidId());
            buf.writeVarInt(a.amount());
        }
        writeGases(buf, r.gasOutputs);
    }

    private static void writeGases(RegistryFriendlyByteBuf buf, List<GasSpec> gases) {
        buf.writeVarInt(gases.size());
        for (GasSpec g : gases) {
            buf.writeUtf(g.gasId());
            buf.writeVarInt(g.amount());
            buf.writeVarInt(g.comp().size());
            for (Map.Entry<String, Integer> e : g.comp().entrySet()) {
                buf.writeUtf(e.getKey());
                buf.writeVarInt(e.getValue());
            }
        }
    }

    private static List<GasSpec> readGases(RegistryFriendlyByteBuf buf) {
        int n = buf.readVarInt();
        List<GasSpec> out = new ArrayList<>(n);
        for (int i = 0; i < n; i++) {
            String gas = buf.readUtf();
            int amount = buf.readVarInt();
            int cn = buf.readVarInt();
            LinkedHashMap<String, Integer> comp = new LinkedHashMap<>();
            for (int k = 0; k < cn; k++) {
                comp.put(buf.readUtf(), buf.readVarInt());
            }
            out.add(new GasSpec(gas, amount, comp));
        }
        return out;
    }

    private static MachineRecipe decode(RegistryFriendlyByteBuf buf) {
        String machine = buf.readUtf();
        int ticks = buf.readVarInt();
        int fe = buf.readVarInt();
        int stress = buf.readVarInt();
        GasMachineBalance.Heat heat = buf.readEnum(GasMachineBalance.Heat.class);
        int n = buf.readVarInt();
        List<ItemSpec> itemIns = new ArrayList<>(n);
        for (int i = 0; i < n; i++) {
            String itemId = buf.readUtf();
            String tagId = buf.readUtf();
            int count = buf.readVarInt();
            String bottleFluid = buf.readUtf();
            boolean bottleEmpty = buf.readBoolean();
            itemIns.add(new ItemSpec(itemId, tagId, count, bottleFluid, bottleEmpty));
        }
        n = buf.readVarInt();
        List<FluidAmount> fluidIns = new ArrayList<>(n);
        for (int i = 0; i < n; i++) {
            fluidIns.add(new FluidAmount(buf.readUtf(), buf.readVarInt()));
        }
        List<GasSpec> gasIns = readGases(buf);
        n = buf.readVarInt();
        List<ItemOut> itemOuts = new ArrayList<>(n);
        for (int i = 0; i < n; i++) {
            String itemId = buf.readUtf();
            int count = buf.readVarInt();
            String fluidId = buf.readUtf();
            int amount = buf.readVarInt();
            int cn = buf.readVarInt();
            LinkedHashMap<String, Integer> comp = new LinkedHashMap<>();
            for (int k = 0; k < cn; k++) {
                comp.put(buf.readUtf(), buf.readVarInt());
            }
            itemOuts.add(new ItemOut(itemId, count, fluidId, amount, comp));
        }
        n = buf.readVarInt();
        List<FluidAmount> fluidOuts = new ArrayList<>(n);
        for (int i = 0; i < n; i++) {
            fluidOuts.add(new FluidAmount(buf.readUtf(), buf.readVarInt()));
        }
        List<GasSpec> gasOuts = readGases(buf);
        return new MachineRecipe(machine, itemIns, fluidIns, gasIns,
                itemOuts, fluidOuts, gasOuts, ticks, fe, stress, heat);
    }

    /** 紧凑构造器：列表只读、时长 / 消耗 / 应力夹到合法范围、热档 null 归 NONE。 */
    public MachineRecipe {
        machine = machine == null ? "" : machine.trim();
        itemInputs = itemInputs == null ? List.of() : List.copyOf(itemInputs);
        fluidInputs = fluidInputs == null ? List.of() : List.copyOf(fluidInputs);
        gasInputs = gasInputs == null ? List.of() : List.copyOf(gasInputs);
        itemOutputs = itemOutputs == null ? List.of() : List.copyOf(itemOutputs);
        fluidOutputs = fluidOutputs == null ? List.of() : List.copyOf(fluidOutputs);
        gasOutputs = gasOutputs == null ? List.of() : List.copyOf(gasOutputs);
        ticks = Math.max(1, ticks);
        fe = Math.max(0, fe);
        stress = Math.max(0, stress);
        heat = heat == null ? GasMachineBalance.Heat.NONE : heat;
    }

    // ── 校验 ──────────────────────────────────────────────────────────────

    /**
     * @return {@code null} = 合法；否则为中文错误原因（加载期 DataResult 报错用）
     */
    public String validate() {
        if (this.machine.isEmpty()) {
            return "machine 不能为空";
        }
        if (!GasMachineBalance.isKnownMachine(this.machine)) {
            return "machine 不是八台气体机器之一: " + this.machine;
        }
        if (this.heat != GasMachineBalance.Heat.NONE && this.fe <= 0) {
            return "heat 非 — 时必须 fe > 0（机内电加热靠 FE 供电）";
        }
        if (this.itemOutputs.isEmpty() && this.fluidOutputs.isEmpty() && this.gasOutputs.isEmpty()) {
            return "outputs 至少要有一条产出（items / fluids / gases）";
        }
        for (ItemSpec spec : this.itemInputs) {
            if (spec.itemId().isEmpty() == spec.tagId().isEmpty()) {
                return "inputs.items 每条必须恰好写 item 或 tag 之一: " + spec;
            }
            if (!validId(spec.key())) {
                return "inputs.items 原料 id 非法: " + spec.key();
            }
            if (spec.hasBottleFluid()) {
                if (spec.isTag()) {
                    return "inputs.items 的 bottle_fluid 只能配具体 item（不能配 tag）: " + spec;
                }
                if (!validId(spec.bottleFluid())) {
                    return "inputs.items 的 bottle_fluid 流体 id 非法: " + spec.bottleFluid();
                }
                if (!GAS_BOTTLE_ITEM_ID.equals(spec.itemId())) {
                    return "inputs.items 写了 bottle_fluid 但原料不是 gas_bottle: " + spec;
                }
            }
            if (spec.bottleEmpty()) {
                if (spec.isTag()) {
                    return "inputs.items 的 bottle_empty 只能配具体 item（不能配 tag）: " + spec;
                }
                if (!GAS_BOTTLE_ITEM_ID.equals(spec.itemId())) {
                    return "inputs.items 写了 bottle_empty 但原料不是 gas_bottle: " + spec;
                }
                if (spec.hasBottleFluid()) {
                    return "inputs.items 的 bottle_empty 与 bottle_fluid 不能同时写: " + spec;
                }
            }
        }
        for (ItemOut out : this.itemOutputs) {
            if (!validId(out.itemId())) {
                return "outputs.items 产出 id 非法: " + out.itemId();
            }
            if (out.hasComp() && !out.hasFluid()) {
                return "outputs.items 的 comp 只能配合 fluid 使用: " + out.itemId();
            }
            if (out.hasFluid()) {
                if (!GAS_BOTTLE_ITEM_ID.equals(out.itemId())) {
                    return "outputs.items 的 fluid 只能配 gas_bottle: " + out.itemId();
                }
                if (!GasMachineBalance.isKnownGasId(out.fluidId())) {
                    return "outputs.items 的 fluid 不是已知气体物种 / mixed_gas: "
                            + out.fluidId();
                }
                if (out.amount() < 1
                        || out.amount() > GasMachineBalance.BOTTLE_FLUID_CAPACITY) {
                    return "outputs.items 的 amount 必须在 1..1000 mB: " + out.amount();
                }
                if (out.hasComp()) {
                    if (!GasMachineBalance.MIXED_GAS_ID.equals(out.fluidId())) {
                        return "outputs.items 的 comp 只能写在 mixed_gas 上: " + out.fluidId();
                    }
                    String compErr = GasMachineBalance.validateComposition(out.comp());
                    if (compErr != null) {
                        return "outputs.items " + compErr;
                    }
                } else if (GasMachineBalance.MIXED_GAS_ID.equals(out.fluidId())
                        && !hasCarrierSource(this.itemInputs, this.gasInputs)) {
                    return "outputs.items 的 mixed_gas 无 comp 需要输入 bottle_fluid=mixed_gas "
                            + "或 mixed_gas 进气";
                }
            }
        }
        for (FluidAmount in : this.fluidInputs) {
            if (!validId(in.fluidId())) {
                return "inputs.fluids 流体 id 非法: " + in.fluidId();
            }
        }
        for (FluidAmount out : this.fluidOutputs) {
            if (!validId(out.fluidId())) {
                return "outputs.fluids 流体 id 非法: " + out.fluidId();
            }
        }
        String gasErr = validateGases(this.gasInputs, false);
        if (gasErr != null) {
            return gasErr;
        }
        return validateGases(this.gasOutputs, true);
    }

    /** 有没有能携带混合气成分的输入源：满瓶 bottle_fluid=mixed_gas 或 mixed_gas 进气。 */
    private static boolean hasCarrierSource(List<ItemSpec> itemInputs, List<GasSpec> gasInputs) {
        for (ItemSpec spec : itemInputs) {
            if (spec.hasBottleFluid()
                    && GasMachineBalance.MIXED_GAS_ID.equals(spec.bottleFluid())) {
                return true;
            }
        }
        for (GasSpec spec : gasInputs) {
            if (GasMachineBalance.MIXED_GAS_ID.equals(spec.gasId()) && !spec.hasComp()) {
                return true;
            }
        }
        return false;
    }

    private static boolean hasMixedBottleInput(List<ItemSpec> itemInputs) {
        for (ItemSpec spec : itemInputs) {
            if (spec.hasBottleFluid()
                    && GasMachineBalance.MIXED_GAS_ID.equals(spec.bottleFluid())) {
                return true;
            }
        }
        return false;
    }

    private String validateGases(List<GasSpec> list, boolean output) {
        for (GasSpec spec : list) {
            if (spec.gasId().isEmpty() || !GasMachineBalance.isKnownGasId(spec.gasId())) {
                return (output ? "outputs.gases" : "inputs.gases")
                        + " 气体 id 不是已知物种 / mixed_gas: " + spec.gasId();
            }
            boolean mixed = GasMachineBalance.MIXED_GAS_ID.equals(spec.gasId());
            if (spec.hasComp()) {
                if (!mixed) {
                    return "comp 只能写在 mixed_gas 上: " + spec.gasId();
                }
                String compErr = GasMachineBalance.validateComposition(spec.comp());
                if (compErr != null) {
                    return (output ? "outputs.gases " : "inputs.gases ") + compErr;
                }
            } else if (output && mixed) {
                // 放气配方：输出 mixed_gas 无 comp = 继承输入满瓶的成分（§7.4 例外）
                if (!hasMixedBottleInput(this.itemInputs)) {
                    return "outputs.gases 的 mixed_gas 必须带 comp 成分表"
                            + "（或输入含 bottle_fluid=mixed_gas 的满瓶）";
                }
            }
        }
        return null;
    }

    private static boolean validId(String id) {
        return id != null && !id.isEmpty() && id.indexOf(':') > 0
                && ResourceLocation.tryParse(id) != null;
    }

    // ── 产物 / 输入辅助（BE / JEI 共用）───────────────────────────────────

    /** @return 气体输入需求（纯类口径） */
    public List<GasAmount> gasNeeds() {
        List<GasAmount> out = new ArrayList<>(this.gasInputs.size());
        for (GasSpec spec : this.gasInputs) {
            out.add(spec.toBalance());
        }
        return out;
    }

    /** @return 液体输入需求（纯类口径；BE 的 FLUID_IN 缓冲按此匹配 / 扣减） */
    public List<GasMachineBalance.FluidNeed> fluidNeeds() {
        List<GasMachineBalance.FluidNeed> out = new ArrayList<>(this.fluidInputs.size());
        for (FluidAmount a : this.fluidInputs) {
            out.add(new GasMachineBalance.FluidNeed(a.fluidId(), a.amount()));
        }
        return out;
    }

    /** @return 气体产出（纯类口径；mixed_gas 无 comp 的条目以空成分占位） */
    public List<GasAmount> gasResults() {
        List<GasAmount> out = new ArrayList<>(this.gasOutputs.size());
        for (GasSpec spec : this.gasOutputs) {
            out.add(spec.toBalance());
        }
        return out;
    }

    /**
     * <b>气体产出（带携带栈）</b>：{@code outputs.gases} 里 {@code mixed_gas} 且无 {@code comp}
     * 的条目用 {@code carriedGas} 的实际成分（放气配方继承满瓶成分）。
     *
     * @param carriedGas 携带栈（非混合气 / 空 ⇒ 只有需要它的配方会解析失败）
     * @return 产出列表；有「mixed_gas 无 comp」但携带栈无效 ⇒ {@code null}
     */
    public List<GasAmount> gasResults(FluidStack carriedGas) {
        List<GasAmount> out = new ArrayList<>(this.gasOutputs.size());
        for (GasSpec spec : this.gasOutputs) {
            if (GasMachineBalance.MIXED_GAS_ID.equals(spec.gasId()) && !spec.hasComp()) {
                if (!isMixedCarrier(carriedGas)) {
                    return null;
                }
                out.add(new GasAmount(spec.gasId(), spec.amount(),
                        compositionMap(ModFluids.compositionOf(carriedGas))));
            } else {
                out.add(spec.toBalance());
            }
        }
        return out;
    }

    /** @return 物品产出栈（确定性，必出；无携带栈版） */
    public List<ItemStack> itemOutputStacks() {
        return itemOutputStacks(FluidStack.EMPTY);
    }

    /**
     * <b>物品产出栈（带携带栈）</b>：{@code ItemOut} 有 {@code fluid} 时给产出物品写入
     * {@code FLUID_CONTENT}；{@code fluid == mixed_gas} 且无 {@code comp} 时用
     * {@code carriedGas} 的成分继承（无效 ⇒ 该产出解析失败、列表变短 ⇒ 不允许交付）。
     */
    public List<ItemStack> itemOutputStacks(FluidStack carriedGas) {
        List<ItemStack> out = new ArrayList<>(this.itemOutputs.size());
        for (ItemOut o : this.itemOutputs) {
            Item item = BuiltInRegistries.ITEM.getOptional(ResourceLocation.parse(o.itemId()))
                    .orElse(null);
            if (item == null) {
                continue;
            }
            ItemStack stack = new ItemStack(item, o.count());
            if (o.hasFluid()) {
                Fluid fluid = BuiltInRegistries.FLUID
                        .getOptional(ResourceLocation.parse(o.fluidId())).orElse(null);
                if (fluid == null) {
                    continue;
                }
                FluidStack s = new FluidStack(fluid, o.amount());
                if (GasMachineBalance.MIXED_GAS_ID.equals(o.fluidId())) {
                    if (o.hasComp()) {
                        ModFluids.GasComposition comp = compositionFromMap(o.comp());
                        if (!comp.isEmpty()) {
                            ModFluids.withComposition(s, comp);
                        }
                    } else {
                        if (!isMixedCarrier(carriedGas)) {
                            continue;
                        }
                        ModFluids.withComposition(s, ModFluids.compositionOf(carriedGas));
                    }
                }
                stack.set(ModDataComponents.FLUID_CONTENT.get(), SimpleFluidContent.copyOf(s));
            }
            out.add(stack);
        }
        return out;
    }

    /** @return 是否有「fluid=mixed_gas 且无 comp」的物品产出（需要 BE 捕获携带栈） */
    public boolean itemOutNeedsCarrier() {
        for (ItemOut o : this.itemOutputs) {
            if (o.hasFluid() && !o.hasComp()
                    && GasMachineBalance.MIXED_GAS_ID.equals(o.fluidId())) {
                return true;
            }
        }
        return false;
    }

    /** @return 是否有「mixed_gas 且无 comp」的气体产出（放气继承瓶成分，需要携带栈） */
    public boolean gasOutputNeedsCarrier() {
        for (GasSpec g : this.gasOutputs) {
            if (!g.hasComp() && GasMachineBalance.MIXED_GAS_ID.equals(g.gasId())) {
                return true;
            }
        }
        return false;
    }

    /** 携带栈是不是有效的混合气（{@code mixed_gas} 且非空）。 */
    public static boolean isMixedCarrier(FluidStack stack) {
        return stack != null && !stack.isEmpty()
                && GasMachineBalance.MIXED_GAS_ID.equals(
                        BuiltInRegistries.FLUID.getKey(stack.getFluid()).toString());
    }

    /** 完整 id 字符串 map → {@code GasComposition}（键转 ResourceLocation）。 */
    private static ModFluids.GasComposition compositionFromMap(Map<String, Integer> comp) {
        LinkedHashMap<ResourceLocation, Integer> m = new LinkedHashMap<>();
        for (Map.Entry<String, Integer> e : comp.entrySet()) {
            ResourceLocation loc = ResourceLocation.tryParse(e.getKey());
            if (loc != null) {
                m.put(loc, e.getValue());
            }
        }
        return m.isEmpty() ? ModFluids.GasComposition.EMPTY
                : new ModFluids.GasComposition(m);
    }

    /** {@code GasComposition} → 完整 id 字符串 map（纯类口径）。 */
    private static Map<String, Integer> compositionMap(ModFluids.GasComposition comp) {
        if (comp == null || comp.isEmpty()) {
            return Map.of();
        }
        LinkedHashMap<String, Integer> m = new LinkedHashMap<>();
        for (Map.Entry<ResourceLocation, Integer> e : comp.permille().entrySet()) {
            m.put(e.getKey().toString(), e.getValue());
        }
        return m;
    }

    /**
     * @return 有没有液体输入 / 产出
     * <p>2026-12-26 第二批：BE 已有 1 只液体输入罐（蒸汽重整炉 FLUID_IN，进水 1000 mB →
     * 水蒸气）；液体产出仍未支持（BE 会在 runtimeValid 跳过带液体产出的配方）。
     */
    public boolean hasFluids() {
        return !this.fluidInputs.isEmpty() || !this.fluidOutputs.isEmpty();
    }

    /** 配方条目总数（多配方竞争时按此排序：条目多 = 更专门优先，与化学池同口径；平手按配方 id 字典序）。 */
    public int inputEntryCount() {
        return this.itemInputs.size() + this.fluidInputs.size() + this.gasInputs.size();
    }

    // ── 匹配 ──────────────────────────────────────────────────────────────

    /**
     * 输入快照是否满足本配方（纯判定、不改状态）。
     * <ol>
     *   <li>物品：按 {@link ItemSpec} 顺序逐条贪心匹配（tag / id 都认）；</li>
     *   <li>流体：同 id 跨罐求和；</li>
     *   <li>气体：交 {@link GasMachineBalance#planGasConsume} —— 纯气按物种、
     *       混合气按成分千分比扣减。</li>
     * </ol>
     * 空输入配方（如空气分馏）空快照也返回 true（不要求输入非空）。
     */
    @Override
    public boolean matches(Input input, Level level) {
        if (input == null) {
            return false;
        }
        if (!itemsMatch(input.items(), this.itemInputs)) {
            return false;
        }
        if (!fluidsMatch(input.liquids(), this.fluidInputs)) {
            return false;
        }
        if (this.gasInputs.isEmpty()) {
            return true;
        }
        GasTankState[] tanks = new GasTankState[input.gases().size()];
        for (int i = 0; i < tanks.length; i++) {
            tanks[i] = toTankState(input.gases().get(i));
        }
        return GasMachineBalance.planGasConsume(tanks, gasNeeds()) != null;
    }

    private static boolean itemsMatch(List<ItemStack> items, List<ItemSpec> specs) {
        if (specs.isEmpty()) {
            return true;
        }
        int slotCount = items.size();
        int[] remaining = new int[slotCount];
        for (int i = 0; i < slotCount; i++) {
            ItemStack stack = items.get(i);
            remaining[i] = stack == null || stack.isEmpty() ? 0 : stack.getCount();
        }
        List<boolean[]> rows = new ArrayList<>();
        for (ItemSpec spec : specs) {
            boolean[] row = new boolean[slotCount];
            for (int i = 0; i < slotCount; i++) {
                ItemStack stack = items.get(i);
                row[i] = stack != null && !stack.isEmpty() && stackMatches(spec, stack);
            }
            for (int k = 0; k < spec.count(); k++) {
                rows.add(row);
            }
        }
        return ChemistryPoolBalance.greedyConsume(remaining, rows.toArray(new boolean[0][])) != null;
    }

    /** 超类未声明在这里的常量：气瓶物品 id（{@code bottle_fluid} 校验用）。 */
    private static final String GAS_BOTTLE_ITEM_ID = "unit_operations:gas_bottle";

    /**
     * 单个物品栈是否认作某条 ItemSpec（tag / id 二选一）。
     * <p>🔴 带 {@code bottle_fluid} 的条目还要求气瓶数据组件
     * {@code unit_operations:fluid_content} 里装的气体流体 id 与要求一致且是满瓶
     * （存量 == {@link GasMachineBalance#BOTTLE_FLUID_CAPACITY} = 1000 mB，排除残瓶；
     * 匹配 / 模拟 / 消耗三处共用 {@link #stackMatches} 这一口径，
     * 纯判定在 {@link GasMachineBalance#bottleFluidMatches}）。
     */
    public static boolean stackMatches(ItemSpec spec, ItemStack stack) {
        if (spec == null || stack == null || stack.isEmpty()) {
            return false;
        }
        boolean itemOk;
        if (spec.isTag()) {
            ResourceLocation loc = ResourceLocation.tryParse(spec.tagId());
            if (loc == null) {
                return false;
            }
            itemOk = stack.is(TagKey.create(Registries.ITEM, loc));
        } else {
            itemOk = BuiltInRegistries.ITEM.getKey(stack.getItem()).toString()
                    .equals(spec.itemId());
        }
        if (!itemOk) {
            return false;
        }
        if (!spec.hasBottleFluid() && !spec.bottleEmpty()) {
            return true;
        }
        String actualFluid = "";
        int actualAmount = 0;
        SimpleFluidContent content = stack.get(ModDataComponents.FLUID_CONTENT.get());
        boolean contentEmpty = content == null || content.isEmpty();
        if (!contentEmpty) {
            FluidStack stored = content.copy();
            if (!stored.isEmpty()) {
                actualFluid = BuiltInRegistries.FLUID.getKey(stored.getFluid()).toString();
                actualAmount = stored.getAmount();
            }
        }
        if (spec.bottleEmpty()) {
            // 只认空瓶：物品 id 已是 gas_bottle，且 FLUID_CONTENT 缺失 / 空
            return contentEmpty || (actualFluid.isEmpty() && actualAmount <= 0);
        }
        return GasMachineBalance.bottleFluidMatches(spec.bottleFluid(), actualFluid,
                actualAmount);
    }

    private static boolean fluidsMatch(List<FluidStack> liquids, List<FluidAmount> needs) {
        if (needs.isEmpty()) {
            return true;
        }
        if (liquids == null || liquids.isEmpty()) {
            return false;
        }
        Map<String, Integer> have = new LinkedHashMap<>();
        for (FluidStack stack : liquids) {
            if (stack == null || stack.isEmpty()) {
                continue;
            }
            String id = BuiltInRegistries.FLUID.getKey(stack.getFluid()).toString();
            have.merge(id, stack.getAmount(), Integer::sum);
        }
        for (FluidAmount need : needs) {
            if (have.getOrDefault(need.fluidId(), 0) < need.amount()) {
                return false;
            }
        }
        return true;
    }

    /** FluidStack → 纯类罐快照（成分表键统一成完整 id 字符串）。 */
    public static GasTankState toTankState(FluidStack stack) {
        if (stack == null || stack.isEmpty()) {
            return GasTankState.EMPTY;
        }
        String id = BuiltInRegistries.FLUID.getKey(stack.getFluid()).toString();
        ModFluids.GasComposition comp = ModFluids.compositionOf(stack);
        if (comp.isEmpty()) {
            return new GasTankState(id, stack.getAmount(), Map.of());
        }
        LinkedHashMap<String, Integer> m = new LinkedHashMap<>();
        for (Map.Entry<ResourceLocation, Integer> e : comp.permille().entrySet()) {
            m.put(e.getKey().toString(), e.getValue());
        }
        return new GasTankState(id, stack.getAmount(), m);
    }

    // ── Recipe 杂项 ───────────────────────────────────────────────────────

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
        List<ItemStack> stacks = itemOutputStacks();
        return stacks.isEmpty() ? ItemStack.EMPTY : stacks.get(0);
    }

    @Override
    public NonNullList<Ingredient> getIngredients() {
        NonNullList<Ingredient> list = NonNullList.create();
        for (ItemSpec spec : this.itemInputs) {
            if (!spec.isTag()) {
                Item item = BuiltInRegistries.ITEM.getOptional(
                        ResourceLocation.parse(spec.itemId())).orElse(null);
                if (item != null) {
                    list.add(Ingredient.of(item));
                }
            }
        }
        return list;
    }

    @Override
    public RecipeSerializer<?> getSerializer() {
        return ModRecipes.MACHINE_RECIPE_SERIALIZER.get();
    }

    @Override
    public RecipeType<?> getType() {
        return ModRecipes.MACHINE_RECIPE.get();
    }

    /**
     * <b>配方输入快照</b>：物品槽 + 液体罐 + 气体罐（每只罐一个 FluidStack；空罐用 EMPTY 占位）。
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
    public static class Serializer implements RecipeSerializer<MachineRecipe> {

        @Override
        public MapCodec<MachineRecipe> codec() {
            return CODEC;
        }

        @Override
        public StreamCodec<RegistryFriendlyByteBuf, MachineRecipe> streamCodec() {
            return STREAM_CODEC;
        }
    }
}

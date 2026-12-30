/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.recipe;

import com.rog.unit_operations.UnitOperations;

import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.crafting.RecipeSerializer;
import net.minecraft.world.item.crafting.RecipeType;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * <b>本模组的配方类型 / 序列化器注册表</b> —— 全工程第一份，规范由本类确立。
 *
 * <h2>🔴 命名与结构照哪个规范</h2>
 * 工程里此前<b>一个</b> {@code RecipeType}/{@code RecipeSerializer} 都没有
 * （已 {@code grep -rn "RecipeType\|RecipeSerializer" src/} 确认，零命中），
 * 所以这里按 <b>NeoForge / 原版 1.21.1 的标准做法</b>建：
 * <ul>
 *   <li>两个类型各一份独立 {@link DeferredRegister}（{@code RECIPE_TYPE} / {@code RECIPE_SERIALIZER}）；</li>
 *   <li>{@code RecipeType} 用 {@code RecipeType.simple(ResourceLocation)} 造
 *       —— 这是 NeoForge 给模组配方预留的工厂（原版 {@code register} 会写死 {@code minecraft:} 命名空间）；</li>
 *   <li>序列化器用「实现 {@link RecipeSerializer} 的内部 {@code Serializer} 类」的
 *       经典形状（见 {@code ElectrolysisRefiningRecipe.Serializer}）；</li>
 *   <li>两个注册器的 <b>id 与配方类型 id 逐字一致</b>（{@code electrolysis_refining}）
 *       —— 配方 JSON 的 {@code "type"} 字段就是拿这个名字去反查序列化器。</li>
 * </ul>
 *
 * <h2>🔴 配方数据放在哪</h2>
 * {@code src/main/resources/data/unit_operations/recipe/}
 * —— 1.21.1 的目录名是<b>单数 {@code recipe}</b>（Create 的 jar 里也是
 * {@code data/create/recipe/…}，已核）。写成 {@code recipes} 会静默不加载。
 */
public final class ModRecipes {

    private ModRecipes() {
    }

    /** 配方类型注册器。 */
    public static final DeferredRegister<RecipeType<?>> RECIPE_TYPES =
            DeferredRegister.create(Registries.RECIPE_TYPE, UnitOperations.MODID);

    /** 配方序列化器注册器。 */
    public static final DeferredRegister<RecipeSerializer<?>> RECIPE_SERIALIZERS =
            DeferredRegister.create(Registries.RECIPE_SERIALIZER, UnitOperations.MODID);

    /**
     * <b>{@code unit_operations:electrolysis_refining} —— 铜电解精炼的配方类型</b>。
     * <p>电解池的 tick 用 {@code level.getRecipeManager().getRecipeFor(本类型, 输入, level)} 查它。
     */
    public static final DeferredHolder<RecipeType<?>, RecipeType<ElectrolysisRefiningRecipe>> ELECTROLYSIS_REFINING =
            RECIPE_TYPES.register("electrolysis_refining",
                    () -> RecipeType.simple(
                            ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "electrolysis_refining")));

    /** 上述类型的序列化器。 */
    public static final DeferredHolder<RecipeSerializer<?>, ElectrolysisRefiningRecipe.Serializer>
            ELECTROLYSIS_REFINING_SERIALIZER =
            RECIPE_SERIALIZERS.register("electrolysis_refining", ElectrolysisRefiningRecipe.Serializer::new);

    /**
     * <b>{@code unit_operations:electrolysis_gas} —— 电解产气的配方类型</b>
     * （第二条：氯碱 / 电解水，见 {@link ElectrolysisGasRecipe}）。
     * <p>电解池的 tick 在精炼那条查不中时查这一条；两条各查各的类型，互不干扰。
     */
    public static final DeferredHolder<RecipeType<?>, RecipeType<ElectrolysisGasRecipe>> ELECTROLYSIS_GAS =
            RECIPE_TYPES.register("electrolysis_gas",
                    () -> RecipeType.simple(
                            ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "electrolysis_gas")));

    /** 上述产气类型的序列化器。 */
    public static final DeferredHolder<RecipeSerializer<?>, ElectrolysisGasRecipe.Serializer>
            ELECTROLYSIS_GAS_SERIALIZER =
            RECIPE_SERIALIZERS.register("electrolysis_gas", ElectrolysisGasRecipe.Serializer::new);

    /**
     * <b>{@code unit_operations:lithography_exposure} —— 光刻曝光的配方类型</b>（2026-10-03 新增）。
     * <p>光刻机控制器的 tick 用 {@code level.getRecipeManager().getRecipeFor(本类型, 输入, level)} 查它。
     * <p>🔸 形状逐条照上面的 {@link #ELECTROLYSIS_REFINING}（本工程第一套自定义配方的规范）。
     */
    public static final DeferredHolder<RecipeType<?>, RecipeType<LithographyExposureRecipe>> LITHOGRAPHY_EXPOSURE =
            RECIPE_TYPES.register("lithography_exposure",
                    () -> RecipeType.simple(
                            ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "lithography_exposure")));

    /** 上述曝光类型的序列化器。 */
    public static final DeferredHolder<RecipeSerializer<?>, LithographyExposureRecipe.Serializer>
            LITHOGRAPHY_EXPOSURE_SERIALIZER =
            RECIPE_SERIALIZERS.register("lithography_exposure", LithographyExposureRecipe.Serializer::new);

    /**
     * <b>{@code unit_operations:process_station} —— 通用工位（显影 / 刻蚀 / 封装）的配方类型</b>
     * （2026-11-21 新增）。
     * <p>三个工位共用这一种类型，工位种类写在配方的 {@code station} 字段里
     * （见 {@link ProcessStationRecipe} / {@code StationKind}）。
     * <p>🔸 形状逐条照 {@link #LITHOGRAPHY_EXPOSURE}（本工程自定义配方的规范）。
     */
    public static final DeferredHolder<RecipeType<?>, RecipeType<ProcessStationRecipe>> PROCESS_STATION =
            RECIPE_TYPES.register("process_station",
                    () -> RecipeType.simple(
                            ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "process_station")));

    /** 上述通用工位类型的序列化器。 */
    public static final DeferredHolder<RecipeSerializer<?>, ProcessStationRecipe.Serializer>
            PROCESS_STATION_SERIALIZER =
            RECIPE_SERIALIZERS.register("process_station", ProcessStationRecipe.Serializer::new);

    /**
     * <b>{@code unit_operations:sorting} —— 分选机（{@code sorting_table}）的配方类型</b>
     * （2026-11-23 · 30-C 低品位富集线）。
     * <p>Create 只有粉碎（碎）没有分选（按粒度 / 密度分开），所以「分选」是本工程
     * 唯一必须自写 tick 的原料线缺口。配方形状见 {@link SortingRecipe}：
     * 一件输入 + {@code processing_time} + 逐条独立概率的出料表。
     */
    public static final DeferredHolder<RecipeType<?>, RecipeType<SortingRecipe>> SORTING =
            RECIPE_TYPES.register("sorting",
                    () -> RecipeType.simple(
                            ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "sorting")));

    /** 上述分选类型的序列化器。 */
    public static final DeferredHolder<RecipeSerializer<?>, SortingRecipe.Serializer>
            SORTING_SERIALIZER =
            RECIPE_SERIALIZERS.register("sorting", SortingRecipe.Serializer::new);

    /**
     * <b>{@code unit_operations:magnetic_press} —— 磁场取向压机的配方类型</b>
     * （2026-12-26 数据化：原写死在 {@code MagneticPressProcess} 的 ndfeb 配方落成 JSON）。
     * <p>配方形状见 {@link MagneticPressRecipe}：输入条件 + {@code processing_time} +
     * {@code min_rpm} + 产物（物品 + 数量）。控制器 BE 用
     * {@code level.getRecipeManager().getRecipeFor(本类型, 输入, level)} 查它。
     */
    public static final DeferredHolder<RecipeType<?>, RecipeType<MagneticPressRecipe>> MAGNETIC_PRESS =
            RECIPE_TYPES.register("magnetic_press",
                    () -> RecipeType.simple(
                            ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "magnetic_press")));

    /** 上述磁压机类型的序列化器。 */
    public static final DeferredHolder<RecipeSerializer<?>, MagneticPressRecipe.Serializer>
            MAGNETIC_PRESS_SERIALIZER =
            RECIPE_SERIALIZERS.register("magnetic_press", MagneticPressRecipe.Serializer::new);

    /**
     * <b>{@code unit_operations:chemistry_pool} —— 化学池新配方体系的配方类型</b>
     * （2026-12-26 化学池配方数据化）。
     *
     * <p>化学池 BE（{@code ChemistryPoolBlockEntity}）只查这一种类型；
     * 现 72 条 {@code create:mixing} 继续留给 Create 工作盆 / 搅拌机（含气的 12 条已迁入本类型）。
     * 形状见 {@link ChemistryPoolRecipe}。
     */
    public static final DeferredHolder<RecipeType<?>, RecipeType<ChemistryPoolRecipe>> CHEMISTRY_POOL =
            RECIPE_TYPES.register("chemistry_pool",
                    () -> RecipeType.simple(
                            ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "chemistry_pool")));

    /** 上述化学池类型的序列化器。 */
    public static final DeferredHolder<RecipeSerializer<?>, ChemistryPoolRecipe.Serializer>
            CHEMISTRY_POOL_SERIALIZER =
            RECIPE_SERIALIZERS.register("chemistry_pool", ChemistryPoolRecipe.Serializer::new);

    /**
     * <b>{@code unit_operations:machine_recipe} —— 气体机器配方类型</b>
     * （2026-12-26 气体机器第一批：深冷空分塔 + 合成氨塔，设计 §5.6）。
     *
     * <p>字段：{@code machine}（机器 id）+ {@code inputs}/{@code outputs}
     * （items / fluids / gases）+ {@code ticks} + {@code fe}（每条总 FE）+
     * {@code stress}（SU）+ {@code heat}（{@code —}/{@code 加热}/{@code 高温}）。
     * 形状与加载期校验见 {@link MachineRecipe}。
     */
    public static final DeferredHolder<RecipeType<?>, RecipeType<MachineRecipe>> MACHINE_RECIPE =
            RECIPE_TYPES.register("machine_recipe",
                    () -> RecipeType.simple(
                            ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "machine_recipe")));

    /** 上述气体机器配方类型的序列化器。 */
    public static final DeferredHolder<RecipeSerializer<?>, MachineRecipe.Serializer>
            MACHINE_RECIPE_SERIALIZER =
            RECIPE_SERIALIZERS.register("machine_recipe", MachineRecipe.Serializer::new);

    /**
     * <b>{@code unit_operations:filter_press} —— 退役的 1×1×2 压滤机配方类型</b>
     * （2026-11-23 · 稀土 3a-1；同日务实版退役）。
     *
     * <p>🔴 <b>退役</b>：机器（{@code ModFilterPress}）不再注册，{@code filter_press_rare_earth.json}
     * 已删除，JEI 类别已删除。稀土 3a 的压滤改用 Create 的 {@code create:compacting}
     * （2026-12-28 起现役压滤头 {@code filter_press_head} 已移除 ⇒ 暂用 Create
     * 压滤已改走板框压滤机 filter_press 正式多方块（机器配方 re_filter_press）；此旧配方类型保留但不再使用）。
     * <p>⚠️ 本类型 / 序列化器<b>仍登记</b>，只为让保留的 deprecated 机器代码
     * （{@code FilterPressBlockEntity} / {@code FilterPressRecipe}）编译通过；
     * <b>没有任何配方 JSON 使用它</b>，玩家看不到。以后若彻底删除 deprecated 机器，
     * 这里可一并删除。
     */
    @Deprecated
    public static final DeferredHolder<RecipeType<?>, RecipeType<FilterPressRecipe>> FILTER_PRESS =
            RECIPE_TYPES.register("filter_press",
                    () -> RecipeType.simple(
                            ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "filter_press")));

    /** 上述退役压滤机类型的序列化器（仅保留供 deprecated 代码编译）。 */
    @Deprecated
    public static final DeferredHolder<RecipeSerializer<?>, FilterPressRecipe.Serializer>
            FILTER_PRESS_SERIALIZER =
            RECIPE_SERIALIZERS.register("filter_press", FilterPressRecipe.Serializer::new);

    /**
     * 把两个注册器挂到 <b>mod 事件总线</b>上。
     * <b>由 {@code UnitOperations} 构造调用一次。</b>
     *
     * @param modBus mod 事件总线（<b>不是</b> {@code NeoForge.EVENT_BUS}）
     */
    public static void register(IEventBus modBus) {
        RECIPE_TYPES.register(modBus);
        RECIPE_SERIALIZERS.register(modBus);
    }
}

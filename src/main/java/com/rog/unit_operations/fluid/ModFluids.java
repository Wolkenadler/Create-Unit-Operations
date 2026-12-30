/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.fluid;

import com.mojang.serialization.Codec;
import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.bootstrap.ModBatteryMaterials;
import com.rog.unit_operations.bootstrap.ModEndgameItems;
import com.rog.unit_operations.bootstrap.ModItems;
import com.rog.unit_operations.gas.thermo.GasSpeciesRegistry;

import com.simibubi.create.foundation.utility.CreateLang;
import net.createmod.catnip.lang.LangBuilder;
import net.minecraft.ChatFormatting;
import net.minecraft.core.component.DataComponentType;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.tags.TagKey;
import net.minecraft.world.level.block.LiquidBlock;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.FlowingFluid;
import net.minecraft.world.level.material.Fluid;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.material.PushReaction;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.fluids.BaseFlowingFluid;
import net.neoforged.neoforge.fluids.FluidStack;
import net.neoforged.neoforge.fluids.FluidType;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.neoforge.registries.NeoForgeRegistries;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * <b>本模组的自建流体</b> —— 登记十七种（2026-11-22 · 30-A 再补 5 种：
 * {@link #SULFURIC_ACID} / {@link #HYDROFLUORIC_ACID} / {@link #PHOSPHORIC_ACID} /
 * {@link #SULFUR_DIOXIDE} / {@link #SULFUR_TRIOXIDE}；2026-11-23 · 稀土 3a-1 再补 2 种：
 * {@link #RARE_EARTH_LEACHATE} / {@link #RARE_EARTH_FILTRATE}；3a-2 再补 1 种：
 * {@link #RARE_EARTH_PURIFIED}；3c-1 再补 1 种：{@link #MOLTEN_SALT}）：
 * {@link #COOLANT}（{@code unit_operations:coolant}，
 * 机床冷却液，机床界面「满桶进」那一格与 BER 液位窗需要的东西）、
 * {@link #COPPER_SULFATE}（{@code unit_operations:copper_sulfate_solution}，
 * 铜电解精炼的电解液 —— 2026-10-03 电解精炼第一轮补进），
 * 2026-10-03 氯碱工业线三种：{@link #SODIUM_CHLORIDE_SOLUTION}（氯化钠溶液，进料）、
 * {@link #CHLORINE}（氯气，阳极产物）、{@link #HYDROGEN}（氢气，阴极产物），
 * 以及 2026-10-03 补进的 {@link #OXYGEN}（氧气 —— 电解水的阳极产物；与氢气同为无色气体，
 * 靠「偏蓝的色相 + 更暗一档的整体明度」区分，见 {@link #OXYGEN_TYPE} 的 javadoc）、
 * {@link #SODIUM_HYDROXIDE_SOLUTION}（氢氧化钠溶液，氯碱的溶液产物），
 * 与 2026-10-03 池子积气这一轮的 {@link #MIXED_GAS}（混合气 —— 池子顶面出来的通用气体，
 * <b>成分挂在 {@link FluidStack} 的数据组件 {@link #GAS_COMPOSITION} 上</b>，
 * 不是「一种配比一种流体」）。
 *
 * <p>🔸 氯碱 = 电解食盐水：{@code 食盐水 + 电 → 阳极氯气 / 阴极氢气 / 溶液里剩烧碱}。
 * 本轮只做这三种流体的注册与美术；配方 / 电解池 / 收集室 / 管网逻辑不在本轮。
 *
 * <h2>🔴 三条注册线缺一不可，症状各不相同、都不喊</h2>
 * <table border="1">
 *   <tr><th>漏掉</th><th>症状</th></tr>
 *   <tr><td>{@code FLUID_TYPES}</td><td>界面 / JEI 取不到名字 ⇒ 显示原始键名，日志干净</td></tr>
 *   <tr><td>{@code FLUIDS}</td><td>方块放下去是空气、管道抽不动</td></tr>
 *   <tr><td>{@code FLUID_BLOCKS}</td><td>没法铺、水龙头浇不出来</td></tr>
 * </table>
 *
 * <h2>🔴 第四条线：客户端贴图（{@code IClientFluidTypeExtensions}）</h2>
 * 它不在 {@code DeferredRegister} 体系里，走 {@code RegisterClientExtensionsEvent}（仅客户端）。
 * <b>漏了它的症状不是「紫黑格」而是崩</b>：默认扩展的 {@code getStillTexture()} 返回
 * {@code null}，而 {@code FluidSpriteCache} 把它拿去当不可变 Map 的键 ⇒ NPE ⇒
 * 区块重建崩溃。清单在 {@link #CLIENT_TYPES}，挂载点在 {@code client/ClientSetup}。
 *
 * <h2>⚠️ 客户端贴图对应的资源已存在</h2>
 * {@code textures/block/coolant_still.png} + {@code coolant_flow.png}（含 {@code .mcmeta}）、
 * {@code blockstates/coolant.json} + {@code models/block/coolant.json}
 * —— 本轮<b>不重画</b>，只把注册线接上。
 *
 * <h2>🔴 2026-10-03 氯碱线本轮：为什么<b>气体</b>流体一律「不接 {@code .block(...)}」</h2>
 * 用户口径：「<b>气体管道末端没东西的话气体直接消散掉</b>，但那些气体方块不是，
 * 默认他们自带自动控制阀门」。
 *
 * <p>本轮<b>顶回任务书的说法</b>并给出真相：任务书写「Create 的管道默认不会在开口端漏」，
 * <b>这句是错的</b>。反汇编 {@code create-1.21.1-6.0.10} 的
 * {@code OpenEndedPipe#provideFluidToSpace} / {@code OpenEndFluidHandler#fill} 逐条核过：
 * <ul>
 *   <li><b>有方块态</b>的流体（{@code FluidHelper.hasBlockState == true}）在开口端会被
 *       Create <b>铺成流体方块</b>（{@code setBlock(f.defaultFluidState().createLegacyBlock())}）；
 *       且若一次恰好灌满它的 1000 mB 缓冲，那一份会被<b>永久囤住</b>（既不铺、也不散）。</li>
 *   <li><b>无方块态</b>的流体在开口端：{@code provideFluidToSpace} 提前返回 true，
 *       {@code fill} 每拍把缓冲清空 ⇒ <b>吸收消散</b>，永不铺方块。</li>
 * </ul>
 * ⇒ <b>放空逻辑的正确落点就是「流体的方块态」这一层</b>：气体一律不接
 * {@code .block(...)}（见 {@code propsCHLORINE}/{@code propsHYDROGEN}/{@code propsOXYGEN}），
 * 于是 Create <b>自己</b>的开口端处理就把它消散掉，我们<b>一行 Create 代码/配置都不改</b>，
 * 也不影响 Create 自己的管道与其它流体。
 *
 * <p>🔸 <b>装置天然不受影响</b>：Create 的 {@code FluidPropagator.isOpenEnd} 只要邻居
 * 暴露了 {@code Capabilities.FluidHandler.BLOCK} 就返回 false ⇒ 罐 / 瓶 / 收集室 /
 * 分气池 / 气体接口这些「有能力的装置」永远不是开口端，气存在里面不漏 —— 这正是用户
 * 说的「那些气体方块默认自带自动控制阀门」。
 * <p>🔸 <b>代价（如实记）</b>：气体因此<b>不能在地上铺成液体方块</b>。气体本来就没有桶、
 * 不该倒在地上，这个代价与用户口径一致。
 * <p>⚠️ <b>离线验不了</b>「气体在开口端真的散了」——要起游戏（见交付报告的实机验法）。
 * 离线能钉住的是「气体属性里没有 {@code .block(...)}」这条源码级不变式
 * （自测第 58 组），把这一行加回去即红。
 */
public final class ModFluids {

    /** 工具类，不许实例化。 */
    private ModFluids() {
    }

    /** 流体类型注册器。 */
    public static final DeferredRegister<FluidType> FLUID_TYPES =
            DeferredRegister.create(NeoForgeRegistries.Keys.FLUID_TYPES, UnitOperations.MODID);

    /** 流体本体注册器（源 + 流动）。 */
    public static final DeferredRegister<Fluid> FLUIDS =
            DeferredRegister.create(Registries.FLUID, UnitOperations.MODID);

    /** 流体方块注册器。 */
    public static final DeferredRegister.Blocks FLUID_BLOCKS =
            DeferredRegister.createBlocks(UnitOperations.MODID);

    /**
     * <b>混合气成分表的数据组件注册器</b> —— 单独一个注册器活在本类里。
     *
     * <p>🔴 为什么不放进 {@code bootstrap/ModDataComponents}：那个文件不在本轮
     * 「池子积气 + 混合气」这一摊的名下（并发期间只许改自己名下的文件）。
     * 组件是<b>流体的载荷</b>，与 {@link #MIXED_GAS} 同生共死，放在这里也讲得通。
     * <p>🔴 它必须在 {@link #register(IEventBus)} 里挂到 mod 总线上，否则
     * {@link #GAS_COMPOSITION} 取不到（{@code DeferredHolder.get()} 抛未绑定）。
     * <p>⚠️ 同一个注册表（{@code DATA_COMPONENT_TYPE}）上有<b>两个</b>
     * {@code DeferredRegister}（本类一个、{@code ModDataComponents} 一个）——
     * 这是允许的，各自注册各自的条目。
     */
    public static final DeferredRegister.DataComponents DATA_COMPONENTS =
            DeferredRegister.createDataComponents(Registries.DATA_COMPONENT_TYPE, UnitOperations.MODID);

    /**
     * <b>{@code unit_operations:coolant} —— 机床冷却液</b>。
     *
     * <p>🔴 它同时落四条线：三条注册线（见类 javadoc 的表）+ 客户端贴图线
     * （{@link #CLIENT_TYPES} + {@code client/UnitOperationsFluidExtensions}）。
     * <p>🔴 它的 id 必须与 {@code block/MachineCoolant#FLUID_ID} 逐字一致
     * （那是纯类里的字符串常量，离线自测钉着「同一个名字同时出现在两处」）。
     */
    public static final DeferredHolder<FluidType, FluidType> COOLANT_TYPE =
            FLUID_TYPES.register("coolant", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.coolant")));
    public static final DeferredHolder<Fluid, FlowingFluid> COOLANT =
            FLUIDS.register("coolant", () -> new BaseFlowingFluid.Source(propsCOOLANT()));
    public static final DeferredHolder<Fluid, FlowingFluid> COOLANT_FLOWING =
            FLUIDS.register("flowing_coolant", () -> new BaseFlowingFluid.Flowing(propsCOOLANT()));
    public static final DeferredBlock<LiquidBlock> COOLANT_BLOCK =
            FLUID_BLOCKS.register("coolant", () -> new LiquidBlock(COOLANT.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    /**
     * <b>{@code unit_operations:copper_sulfate_solution} —— 硫酸铜溶液</b>
     * （铜电解精炼的电解液）。
     *
     * <p>照 {@link #COOLANT} 的四条线落：三条注册线（类型 → 本体 → 方块）
     * + 客户端贴图线（{@link #CLIENT_TYPES} 加一项，{@code client/ClientSetup}
     * 自动逐条挂 {@code IClientFluidTypeExtensions}）。
     *
     * <p>🔴 <b>2026-10-03 更正</b>：上一轮这一处写「不接 {@code .bucket(...)}」——
     * 本轮<b>已补</b>，见 {@link #propsCOPPER_SULFATE()} 与
     * {@code ModItems.COPPER_SULFATE_BUCKET}。原因：电解池要玩家亲手灌液才测得了，
     * 没有桶这条流程走不通。
     */
    public static final DeferredHolder<FluidType, FluidType> COPPER_SULFATE_TYPE =
            FLUID_TYPES.register("copper_sulfate_solution", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.copper_sulfate_solution")));
    public static final DeferredHolder<Fluid, FlowingFluid> COPPER_SULFATE =
            FLUIDS.register("copper_sulfate_solution", () -> new BaseFlowingFluid.Source(propsCOPPER_SULFATE()));
    public static final DeferredHolder<Fluid, FlowingFluid> COPPER_SULFATE_FLOWING =
            FLUIDS.register("flowing_copper_sulfate_solution", () -> new BaseFlowingFluid.Flowing(propsCOPPER_SULFATE()));
    public static final DeferredBlock<LiquidBlock> COPPER_SULFATE_BLOCK =
            FLUID_BLOCKS.register("copper_sulfate_solution", () -> new LiquidBlock(COPPER_SULFATE.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    // ==================================================================
    // 2026-10-03 氯碱工业线：氯化钠溶液（进料）/ 氯气（阳极产物）/ 氢气（阴极产物）
    //   电解氯化钠溶液：氯化钠溶液 + 电 → 阳极氯气、阴极氢气、溶液里剩烧碱。
    //   三种逐字照 COOLANT / COPPER_SULFATE 的四条线落：类型 → 本体 → 流动 → 方块
    //   （+ 客户端贴图线，见 CLIENT_TYPES）。
    //   🔸 溶液 id 用化学名 {@code sodium_chloride_solution}（与 COPPER_SULFATE 同口径，
    //      中文名即「氯化钠溶液」）；两种气体仍用元素英文名 {@code chlorine}/{@code hydrogen}。
    //   🔸 气体不做桶（用户 2026-10-03 定）：只有氯化钠溶液有桶。
    // ==================================================================

    /**
     * <b>{@code unit_operations:sodium_chloride_solution} —— 氯化钠溶液</b>（氯碱的进料）。
     *
     * <p>🔸 2026-10-03 更名：原 id {@code brine}（行业词「盐水 / 卤水」）改为化学名
     * {@code sodium_chloride_solution}，与已有的 {@code copper_sulfate_solution} 同口径
     * （本模组的溶液一律用完整化学名），中文名同步改为「氯化钠溶液」。
     * 这是一次<b>全工程一致</b>的重命名：注册名 / Java 标识符 / blockstate / 方块模型 /
     * 贴图名（{@code sodium_chloride_solution_still/_flow}）/ lang 键 / 桶 id 一并改。
     */
    public static final DeferredHolder<FluidType, FluidType> SODIUM_CHLORIDE_SOLUTION_TYPE =
            FLUID_TYPES.register("sodium_chloride_solution", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.sodium_chloride_solution")));
    public static final DeferredHolder<Fluid, FlowingFluid> SODIUM_CHLORIDE_SOLUTION =
            FLUIDS.register("sodium_chloride_solution", () -> new BaseFlowingFluid.Source(propsSODIUM_CHLORIDE_SOLUTION()));
    public static final DeferredHolder<Fluid, FlowingFluid> SODIUM_CHLORIDE_SOLUTION_FLOWING =
            FLUIDS.register("flowing_sodium_chloride_solution", () -> new BaseFlowingFluid.Flowing(propsSODIUM_CHLORIDE_SOLUTION()));
    public static final DeferredBlock<LiquidBlock> SODIUM_CHLORIDE_SOLUTION_BLOCK =
            FLUID_BLOCKS.register("sodium_chloride_solution", () -> new LiquidBlock(SODIUM_CHLORIDE_SOLUTION.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    /**
     * <b>{@code unit_operations:chlorine} —— 氯气</b>（电解食盐水的阳极产物）。
     *
     * <p>id 取 {@code chlorine}：元素英文名，与原版流体命名同风格。
     */
    public static final DeferredHolder<FluidType, FluidType> CHLORINE_TYPE =
            FLUID_TYPES.register("chlorine", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.chlorine")));
    public static final DeferredHolder<Fluid, FlowingFluid> CHLORINE =
            FLUIDS.register("chlorine", () -> new BaseFlowingFluid.Source(propsCHLORINE()));
    public static final DeferredHolder<Fluid, FlowingFluid> CHLORINE_FLOWING =
            FLUIDS.register("flowing_chlorine", () -> new BaseFlowingFluid.Flowing(propsCHLORINE()));
    public static final DeferredBlock<LiquidBlock> CHLORINE_BLOCK =
            FLUID_BLOCKS.register("chlorine", () -> new LiquidBlock(CHLORINE.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    /**
     * <b>{@code unit_operations:hydrogen} —— 氢气</b>（电解食盐水的阴极产物）。
     *
     * <p>id 取 {@code hydrogen}：元素英文名，与 {@link #CHLORINE} 成对。
     */
    public static final DeferredHolder<FluidType, FluidType> HYDROGEN_TYPE =
            FLUID_TYPES.register("hydrogen", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.hydrogen")));
    public static final DeferredHolder<Fluid, FlowingFluid> HYDROGEN =
            FLUIDS.register("hydrogen", () -> new BaseFlowingFluid.Source(propsHYDROGEN()));
    public static final DeferredHolder<Fluid, FlowingFluid> HYDROGEN_FLOWING =
            FLUIDS.register("flowing_hydrogen", () -> new BaseFlowingFluid.Flowing(propsHYDROGEN()));
    public static final DeferredBlock<LiquidBlock> HYDROGEN_BLOCK =
            FLUID_BLOCKS.register("hydrogen", () -> new LiquidBlock(HYDROGEN.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    // ==================================================================
    // 2026-10-03 氧气（{@code oxygen}）—— 电解水的阳极产物 / 通用氧化剂气体。
    //   口径逐字照两种气体（CHLORINE / HYDROGEN）：四条线（类型 → 本体 → 流动 → 方块）
    //   + 客户端贴图线（见 CLIENT_TYPES）。🔸 气体不做桶（用户 2026-10-03 定）⇒
    //   propsOXYGEN() 不接 .bucket(...)。
    //   🔸 贴图 oxygen_still/_flow 由 工具/gen_fluids_v2.py 的 RAMPS["oxygen"] 出。
    // ==================================================================

    /**
     * <b>{@code unit_operations:oxygen} —— 氧气</b>（电解水的阳极产物）。
     *
     * <p>id 取 {@code oxygen}：元素英文名，与 {@link #CHLORINE} / {@link #HYDROGEN}
     * 同风格；中文名「氧气」。
     *
     * <h2>🔴 与氢气同为「无色气体」，游戏里怎么分开</h2>
     * 现实里氧气<b>与氢气一样是无色</b>，但两根管道并排时若都渲染成同一片近白冷雾就分不出。
     * 本工程取两条轴同时错开（见 {@code 工具/gen_fluids_v2.py} 的 {@code RAMPS}）：
     * <ul>
     *   <li><b>色相</b>：氢气 hue 188（偏青的冷白雾）、氧气 hue 218（明显更蓝的淡蓝雾）；</li>
     *   <li><b>明度</b>：氧气的整条 V 梯比氢气<b>压低约 0.10</b>（0.50..0.84 对 0.60..0.94）
     *       ⇒ 氧气读起来是「更冷、更暗一档的淡蓝」，氢气是「更亮、近白的冷雾」。</li>
     * </ul>
     * 🔸 <b>代价（如实记）</b>：严格说氧气无色，这里给它上了一层很淡的蓝
     * （S ≤ 0.20，锚点是现实里<b>液氧的淡蓝</b>），是<b>为可辨识度做的一次小物理妥协</b>，
     * 不是写实还原。两条轴同时不同，是为了让它在最差情况（只看缩略图）也分得开。
     */
    public static final DeferredHolder<FluidType, FluidType> OXYGEN_TYPE =
            FLUID_TYPES.register("oxygen", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.oxygen")));
    public static final DeferredHolder<Fluid, FlowingFluid> OXYGEN =
            FLUIDS.register("oxygen", () -> new BaseFlowingFluid.Source(propsOXYGEN()));
    public static final DeferredHolder<Fluid, FlowingFluid> OXYGEN_FLOWING =
            FLUIDS.register("flowing_oxygen", () -> new BaseFlowingFluid.Flowing(propsOXYGEN()));
    public static final DeferredBlock<LiquidBlock> OXYGEN_BLOCK =
            FLUID_BLOCKS.register("oxygen", () -> new LiquidBlock(OXYGEN.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    // ==================================================================
    // 2026-10-03 氯碱线：氢氧化钠溶液（{@code sodium_hydroxide_solution}）
    //   —— 电解食盐水的第三路产物（阳极氯气 / 阴极氢气 / 溶液里剩氢氧化钠溶液）。
    //   口径逐字照 COOLANT / COPPER_SULFATE / 氯化钠溶液的四条线落：
    //   类型 → 本体 → 流动 → 方块（+ 客户端贴图线，见 CLIENT_TYPES）。
    //   🔴 用户明确：溶液一律用<b>化学名</b>，不许用俗称「烧碱 / 苛性钠」
    //      ⇒ id 取 {@code sodium_hydroxide_solution}，中文名「氢氧化钠溶液」。
    //   🔸 它是<b>溶液不是气体</b>⇒ 有桶（照氯化钠溶液桶），能装能倒。
    //   🔸 贴图 sodium_hydroxide_solution_still/_flow 由 工具/gen_fluids_v2.py
    //      的 RAMPS["lye"] 出（palette key 与注册名不同名，故用 layouts 映射）。
    // ==================================================================

    /**
     * <b>{@code unit_operations:sodium_hydroxide_solution} —— 氢氧化钠溶液</b>
     * （氯碱的溶液产物）。
     *
     * <p>🔸 现实里氢氧化钠溶液<b>无色</b>；这里给它一层很淡的冷绿
     * （见 {@code 工具/gen_fluids_v2.py} 的 {@code RAMPS["lye"]}），
     * 只为与同样近无色的氯化钠溶液 / 氢气 / 氧气在同一屏里分得开，不是写实还原。
     */
    public static final DeferredHolder<FluidType, FluidType> SODIUM_HYDROXIDE_SOLUTION_TYPE =
            FLUID_TYPES.register("sodium_hydroxide_solution", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.sodium_hydroxide_solution")));
    public static final DeferredHolder<Fluid, FlowingFluid> SODIUM_HYDROXIDE_SOLUTION =
            FLUIDS.register("sodium_hydroxide_solution", () -> new BaseFlowingFluid.Source(propsSODIUM_HYDROXIDE_SOLUTION()));
    public static final DeferredHolder<Fluid, FlowingFluid> SODIUM_HYDROXIDE_SOLUTION_FLOWING =
            FLUIDS.register("flowing_sodium_hydroxide_solution", () -> new BaseFlowingFluid.Flowing(propsSODIUM_HYDROXIDE_SOLUTION()));
    public static final DeferredBlock<LiquidBlock> SODIUM_HYDROXIDE_SOLUTION_BLOCK =
            FLUID_BLOCKS.register("sodium_hydroxide_solution", () -> new LiquidBlock(SODIUM_HYDROXIDE_SOLUTION.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    // ==================================================================
    // 2026-10-03 混合气（{@code mixed_gas}）—— 唯一的一种「通用混合气」流体。
    //   🔴 用户 2026-10-03 改案（覆盖「每种配比一种流体」的旧案）：
    //      玩家可以自由混气，若按配比枚举流体就是组合爆炸（4 种气随意图 = 15 种）
    //      ⇒ 只做一种 mixed_gas，**成分随 FluidStack 走**
    //      （数据组件 {@link #GAS_COMPOSITION}，千分比）。
    //   口径照三种纯气（CHLORINE / HYDROGEN / OXYGEN）：类型 → 本体 → 流动 → 方块。
    //   🔸 气体不接 .block(...)（开口端消散）/ 不接 .bucket(...)。
    //   🔴 贴图是**中性（灰阶）**的、颜色由客户端按 stack 成分动态 tint
    //      （见 {@link #tintColorFor(FluidStack)}）。这与三种纯气
    //      「颜色烤进 PNG」的口径**不同** —— 不是不一致，是两条不同的路（见下）。
    // ==================================================================

    /**
     * <b>{@code unit_operations:mixed_gas} —— 混合气</b>（池子顶面出来的那种气）。
     *
     * <h2>🔴 一种流体，成分挂在 stack 上</h2>
     * 「里面是什么气、各占多少」不靠流体 id 区分，而靠在 {@link FluidStack} 上挂
     * 数据组件 {@link #GAS_COMPOSITION}（<b>千分比</b>，和为 1000）。
     * 氯碱产出的混合气带 {@code {chlorine:500, hydrogen:500}}；
     * 电解水带 {@code {hydrogen:667, oxygen:333}}。
     *
     * <h2>🔴 为什么千分比、不是 mB（下一个人一定会想改，先堵住）</h2>
     * 存 mB 会在<b>任何一次部分抽取</b>后立刻失真：
     * {@code FluidStack.shrink/copyWithAmount}（以及罐的 {@code drain}）<b>只改 amount、
     * 不碰组件</b>（反汇编过 {@code FluidStack.copyWithAmount} = {@code copy()+setAmount}）
     * ⇒ 一个「成分和为 1000 mB、总量只剩 300 mB」的栈，goggles 会读出 1000 mB 的假账。
     * 千分比与总量无关，抽多少都不失真；要显示 mB 时用
     * {@link GasComposition#mbOf(ResourceLocation, int)} 现算。
     *
     * <h2>🔴 为什么贴图是中性色 + 动态 tint（纯气不是）</h2>
     * 三种纯气的颜色是<b>烤进 PNG 像素</b>的（见 {@code 工具/gen_fluids_v2.py} 的
     * {@code RAMPS}），注册侧与客户端扩展都<b>没有</b>覆写 {@code getTintColor}
     * （默认白 = 不染色）。混合气做不到这一点：<b>一种贴图要服务所有配比</b>
     * ⇒ 只能「中性灰阶贴图 × 按 stack 成分现算的 tint」。
     * 两条路并存是刻意的（纯气保真、混合气可组合），不是漏了统一。
     *
     * <p>🔸 代价（如实记）：混合气渲染出来比同色的纯气<b>略暗、对比略低</b>
     * （中性贴图的明度梯 × tint 色自身的明度）。这是「一种流体服务所有混合」换来的。
     */
    public static final DeferredHolder<FluidType, FluidType> MIXED_GAS_TYPE =
            FLUID_TYPES.register("mixed_gas", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.mixed_gas")));
    public static final DeferredHolder<Fluid, FlowingFluid> MIXED_GAS =
            FLUIDS.register("mixed_gas", () -> new BaseFlowingFluid.Source(propsMIXED_GAS()));
    public static final DeferredHolder<Fluid, FlowingFluid> MIXED_GAS_FLOWING =
            FLUIDS.register("flowing_mixed_gas", () -> new BaseFlowingFluid.Flowing(propsMIXED_GAS()));
    public static final DeferredBlock<LiquidBlock> MIXED_GAS_BLOCK =
            FLUID_BLOCKS.register("mixed_gas", () -> new LiquidBlock(MIXED_GAS.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    // ==================================================================
    // 2026-11-22 · 30-A 第一段：硫酸 / HF / 磷酸 / 硼酸 化学桥
    //   5 种新流体：3 种酸液（有 block + bucket）+ 2 种含硫气体
    //   （无 block、无 bucket —— 气体口径逐字照 CHLORINE / HYDROGEN / OXYGEN）。
    //   颜色取 工具/phase30a_design.json 的 color（低饱和淡色）：
    //     硫酸 #C9D6A8 / 氢氟酸 #A8D6C9 / 磷酸 #D6C9A8 /
    //     二氧化硫 #D6D0A8（淡黄）/ 三氧化硫 #D6D6D6（淡灰）。
    //   四条线逐字照既有 8 种流体：FLUID_TYPES → FLUIDS（源 + flowing）
    //   → FLUID_BLOCKS（仅酸液）→ CLIENT_TYPES（见下）。
    // ==================================================================

    /**
     * <b>{@code unit_operations:sulfuric_acid} —— 硫酸</b>（H₂SO₄，SO₃ + 水）。
     *
     * <p>🔸 酸液：有方块态、有桶（与气体相反）。
     */
    public static final DeferredHolder<FluidType, FluidType> SULFURIC_ACID_TYPE =
            FLUID_TYPES.register("sulfuric_acid", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.sulfuric_acid")));
    public static final DeferredHolder<Fluid, FlowingFluid> SULFURIC_ACID =
            FLUIDS.register("sulfuric_acid", () -> new BaseFlowingFluid.Source(propsSULFURIC_ACID()));
    public static final DeferredHolder<Fluid, FlowingFluid> SULFURIC_ACID_FLOWING =
            FLUIDS.register("flowing_sulfuric_acid", () -> new BaseFlowingFluid.Flowing(propsSULFURIC_ACID()));
    public static final DeferredBlock<LiquidBlock> SULFURIC_ACID_BLOCK =
            FLUID_BLOCKS.register("sulfuric_acid", () -> new LiquidBlock(SULFURIC_ACID.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    /**
     * <b>{@code unit_operations:hydrofluoric_acid} —— 氢氟酸</b>（HF，用于硅片湿法清洗）。
     */
    public static final DeferredHolder<FluidType, FluidType> HYDROFLUORIC_ACID_TYPE =
            FLUID_TYPES.register("hydrofluoric_acid", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.hydrofluoric_acid")));
    public static final DeferredHolder<Fluid, FlowingFluid> HYDROFLUORIC_ACID =
            FLUIDS.register("hydrofluoric_acid", () -> new BaseFlowingFluid.Source(propsHYDROFLUORIC_ACID()));
    public static final DeferredHolder<Fluid, FlowingFluid> HYDROFLUORIC_ACID_FLOWING =
            FLUIDS.register("flowing_hydrofluoric_acid", () -> new BaseFlowingFluid.Flowing(propsHYDROFLUORIC_ACID()));
    public static final DeferredBlock<LiquidBlock> HYDROFLUORIC_ACID_BLOCK =
            FLUID_BLOCKS.register("hydrofluoric_acid", () -> new LiquidBlock(HYDROFLUORIC_ACID.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    /**
     * <b>{@code unit_operations:phosphoric_acid} —— 磷酸</b>（H₃PO₄，磷矿 + 硫酸）。
     */
    public static final DeferredHolder<FluidType, FluidType> PHOSPHORIC_ACID_TYPE =
            FLUID_TYPES.register("phosphoric_acid", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.phosphoric_acid")));
    public static final DeferredHolder<Fluid, FlowingFluid> PHOSPHORIC_ACID =
            FLUIDS.register("phosphoric_acid", () -> new BaseFlowingFluid.Source(propsPHOSPHORIC_ACID()));
    public static final DeferredHolder<Fluid, FlowingFluid> PHOSPHORIC_ACID_FLOWING =
            FLUIDS.register("flowing_phosphoric_acid", () -> new BaseFlowingFluid.Flowing(propsPHOSPHORIC_ACID()));
    public static final DeferredBlock<LiquidBlock> PHOSPHORIC_ACID_BLOCK =
            FLUID_BLOCKS.register("phosphoric_acid", () -> new LiquidBlock(PHOSPHORIC_ACID.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    /**
     * <b>{@code unit_operations:sulfur_dioxide} —— 二氧化硫</b>（SO₂，硫粉 + 氧）。
     *
     * <p>🔴 气体：<b>不接 {@code .block(...)} / {@code .bucket(...)}</b> ——
     * 口径逐字照 {@link #CHLORINE}（开口端消散、不做桶）。
     */
    public static final DeferredHolder<FluidType, FluidType> SULFUR_DIOXIDE_TYPE =
            FLUID_TYPES.register("sulfur_dioxide", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.sulfur_dioxide")));
    public static final DeferredHolder<Fluid, FlowingFluid> SULFUR_DIOXIDE =
            FLUIDS.register("sulfur_dioxide", () -> new BaseFlowingFluid.Source(propsSULFUR_DIOXIDE()));
    public static final DeferredHolder<Fluid, FlowingFluid> SULFUR_DIOXIDE_FLOWING =
            FLUIDS.register("flowing_sulfur_dioxide", () -> new BaseFlowingFluid.Flowing(propsSULFUR_DIOXIDE()));

    /**
     * <b>{@code unit_operations:sulfur_trioxide} —— 三氧化硫</b>（SO₃，SO₂ + 氧，接触法）。
     *
     * <p>🔴 气体：<b>不接 {@code .block(...)} / {@code .bucket(...)}</b>。
     */
    public static final DeferredHolder<FluidType, FluidType> SULFUR_TRIOXIDE_TYPE =
            FLUID_TYPES.register("sulfur_trioxide", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.sulfur_trioxide")));
    public static final DeferredHolder<Fluid, FlowingFluid> SULFUR_TRIOXIDE =
            FLUIDS.register("sulfur_trioxide", () -> new BaseFlowingFluid.Source(propsSULFUR_TRIOXIDE()));
    public static final DeferredHolder<Fluid, FlowingFluid> SULFUR_TRIOXIDE_FLOWING =
            FLUIDS.register("flowing_sulfur_trioxide", () -> new BaseFlowingFluid.Flowing(propsSULFUR_TRIOXIDE()));

    // ==================================================================
    // 2026-11-23 · 稀土 3a-1：压滤机的基础两流体
    //   2026-12-28 稀土前端重做：进料由笼统的「稀土浆料」换成「稀土浸出液」
    //   （氟碳铈矿酸浸 / 独居石碱饼硫酸溶解的浸出液，过滤后成滤液）。
    //   两者都是「溶液 / 悬浮液」不是气体 ⇒
    //   四条线照既有溶液落：FLUID_TYPES → FLUIDS（源 + flowing）→ FLUID_BLOCKS
    //   → CLIENT_TYPES（见下）；propsXxx() 里同时接 .block(...) + .bucket(...)。
    //   颜色取「低饱和、工业脏色」：
    //     浸出液 = 浑褐绿（酸性浸出液带少量未溶物）；滤液 = 淡琥珀（清但带色）。
    //   🔴 纹理仍由 工具/gen_fluids_v2.py 的唯一写口出（RAMPS["re_leachate"] /
    //      RAMPS["re_filtrate"]），不在别处手画。
    // ==================================================================

    /**
     * <b>{@code unit_operations:rare_earth_leachate} —— 稀土浸出液</b>（压滤机进料）。
     *
     * <p>两条矿线汇合后的酸性稀土硫酸盐浸出液：独居石粗矿 NaOH 碱分解出稀土氢氧化物
     * 碱饼后再硫酸溶解；氟碳铈矿粗矿经焙烧回转窑氧化焙烧后硫酸酸浸（副产氢氟酸）。
     * 压滤机把固体（未溶物 / 铁渣前体）压成滤饼，液体穿过滤布成为滤液。
     */
    public static final DeferredHolder<FluidType, FluidType> RARE_EARTH_LEACHATE_TYPE =
            FLUID_TYPES.register("rare_earth_leachate", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.rare_earth_leachate")));
    public static final DeferredHolder<Fluid, FlowingFluid> RARE_EARTH_LEACHATE =
            FLUIDS.register("rare_earth_leachate", () -> new BaseFlowingFluid.Source(propsRARE_EARTH_LEACHATE()));
    public static final DeferredHolder<Fluid, FlowingFluid> RARE_EARTH_LEACHATE_FLOWING =
            FLUIDS.register("flowing_rare_earth_leachate", () -> new BaseFlowingFluid.Flowing(propsRARE_EARTH_LEACHATE()));
    public static final DeferredBlock<LiquidBlock> RARE_EARTH_LEACHATE_BLOCK =
            FLUID_BLOCKS.register("rare_earth_leachate", () -> new LiquidBlock(RARE_EARTH_LEACHATE.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    /**
     * <b>{@code unit_operations:rare_earth_filtrate} —— 稀土滤液</b>（压滤机产品）。
     *
     * <p>穿过滤布的清液，下一步（3a-2）用于净化除铁 / 萃取。本轮只做注册 /
     * 客户端贴图 / 桶；它本身是稳定液体，有方块态、有桶。
     */
    public static final DeferredHolder<FluidType, FluidType> RARE_EARTH_FILTRATE_TYPE =
            FLUID_TYPES.register("rare_earth_filtrate", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.rare_earth_filtrate")));
    public static final DeferredHolder<Fluid, FlowingFluid> RARE_EARTH_FILTRATE =
            FLUIDS.register("rare_earth_filtrate", () -> new BaseFlowingFluid.Source(propsRARE_EARTH_FILTRATE()));
    public static final DeferredHolder<Fluid, FlowingFluid> RARE_EARTH_FILTRATE_FLOWING =
            FLUIDS.register("flowing_rare_earth_filtrate", () -> new BaseFlowingFluid.Flowing(propsRARE_EARTH_FILTRATE()));
    public static final DeferredBlock<LiquidBlock> RARE_EARTH_FILTRATE_BLOCK =
            FLUID_BLOCKS.register("rare_earth_filtrate", () -> new LiquidBlock(RARE_EARTH_FILTRATE.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    /**
     * <b>{@code unit_operations:rare_earth_purified} —— 稀土净化液</b>（3a-2 链）。
     *
     * <p>滤液 + NaOH 净化除铁后的清液；下一步与硫酸反应生成稀土硫酸盐。
     * 颜色取很淡的冷绿（与滤液的琥珀色分开），低饱和、近无色但可辨识。
     * 有方块态、有桶；客户端贴图走 {@link #CLIENT_TYPES}。
     */
    public static final DeferredHolder<FluidType, FluidType> RARE_EARTH_PURIFIED_TYPE =
            FLUID_TYPES.register("rare_earth_purified", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.rare_earth_purified")));
    public static final DeferredHolder<Fluid, FlowingFluid> RARE_EARTH_PURIFIED =
            FLUIDS.register("rare_earth_purified", () -> new BaseFlowingFluid.Source(propsRARE_EARTH_PURIFIED()));
    public static final DeferredHolder<Fluid, FlowingFluid> RARE_EARTH_PURIFIED_FLOWING =
            FLUIDS.register("flowing_rare_earth_purified", () -> new BaseFlowingFluid.Flowing(propsRARE_EARTH_PURIFIED()));
    public static final DeferredBlock<LiquidBlock> RARE_EARTH_PURIFIED_BLOCK =
            FLUID_BLOCKS.register("rare_earth_purified", () -> new LiquidBlock(RARE_EARTH_PURIFIED.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    /**
     * <b>{@code unit_operations:molten_salt} —— 熔盐电解液</b>（3c-1 Nd 电解）。
     *
     * <p>复用现有电解池（{@code electrolysis_pool}）的电解液罐；玩家用桶/管道补。
     * 现实熔盐无色 / 高温发暖光，这里取低饱和暖琥珀色，便于与硫酸铜的蓝、
     * 稀土滤液的琥珀区分（色相 32，S 0.22，V 0.66）。有方块态、有桶。
     */
    public static final DeferredHolder<FluidType, FluidType> MOLTEN_SALT_TYPE =
            FLUID_TYPES.register("molten_salt", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.molten_salt")));
    public static final DeferredHolder<Fluid, FlowingFluid> MOLTEN_SALT =
            FLUIDS.register("molten_salt", () -> new BaseFlowingFluid.Source(propsMOLTEN_SALT()));
    public static final DeferredHolder<Fluid, FlowingFluid> MOLTEN_SALT_FLOWING =
            FLUIDS.register("flowing_molten_salt", () -> new BaseFlowingFluid.Flowing(propsMOLTEN_SALT()));
    public static final DeferredBlock<LiquidBlock> MOLTEN_SALT_BLOCK =
            FLUID_BLOCKS.register("molten_salt", () -> new LiquidBlock(MOLTEN_SALT.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    // ==================================================================
    // 2026-12-26 · 气体线第一批：空分线 / 合成氨线要用的 4 种气体
    //   —— 氮气 / 氩气 / 二氧化碳（既有纸面物种，本轮管网化）+ 氨（新物种）。
    //   口径逐字照 CHLORINE / HYDROGEN / OXYGEN / SULFUR_DIOXIDE：
    //     类型 → 本体 → 流动 → 方块登记（不接 .block(...) ⇒ 开口端消散）
    //     客户端贴图（CLIENT_TYPES）；气体一律不做桶。
    //   颜色取 预览/气体线-20261226/design_data.py 的 SPECIES.color：
    //     氮气 #B8C4D0 / 氩气 #B69CFF / 二氧化碳 #9A9A9A / 氨 #9FD0B8。
    //   🔴 贴图 nitrogen/argon/carbon_dioxide/ammonia_still/_flow 由
    //      工具/gen_fluids_v2.py 的 RAMPS 出（身体色 == 设计色）。
    // ==================================================================

    /**
     * <b>{@code unit_operations:nitrogen} —— 氮气</b>（N₂，空气主组分 780‰；
     * 空分线经旋转填料床分走 → 合成氨塔的原料气）。
     */
    public static final DeferredHolder<FluidType, FluidType> NITROGEN_TYPE =
            FLUID_TYPES.register("nitrogen", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.nitrogen")));
    public static final DeferredHolder<Fluid, FlowingFluid> NITROGEN =
            FLUIDS.register("nitrogen", () -> new BaseFlowingFluid.Source(propsNITROGEN()));
    public static final DeferredHolder<Fluid, FlowingFluid> NITROGEN_FLOWING =
            FLUIDS.register("flowing_nitrogen", () -> new BaseFlowingFluid.Flowing(propsNITROGEN()));
    public static final DeferredBlock<LiquidBlock> NITROGEN_BLOCK =
            FLUID_BLOCKS.register("nitrogen", () -> new LiquidBlock(NITROGEN.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    /**
     * <b>{@code unit_operations:argon} —— 氩气</b>（Ar，空气组分 9‰；
     * 空分线分走后作刻蚀站 Ar 等离子清洗气）。
     */
    public static final DeferredHolder<FluidType, FluidType> ARGON_TYPE =
            FLUID_TYPES.register("argon", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.argon")));
    public static final DeferredHolder<Fluid, FlowingFluid> ARGON =
            FLUIDS.register("argon", () -> new BaseFlowingFluid.Source(propsARGON()));
    public static final DeferredHolder<Fluid, FlowingFluid> ARGON_FLOWING =
            FLUIDS.register("flowing_argon", () -> new BaseFlowingFluid.Flowing(propsARGON()));
    public static final DeferredBlock<LiquidBlock> ARGON_BLOCK =
            FLUID_BLOCKS.register("argon", () -> new LiquidBlock(ARGON.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    /**
     * <b>{@code unit_operations:carbon_dioxide} —— 二氧化碳</b>（CO₂，空气组分 1‰；
     * 空分线 / 水煤气变换 / 羰基法尾气 → 二氧化碳加氢制甲醇）。
     */
    public static final DeferredHolder<FluidType, FluidType> CARBON_DIOXIDE_TYPE =
            FLUID_TYPES.register("carbon_dioxide", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.carbon_dioxide")));
    public static final DeferredHolder<Fluid, FlowingFluid> CARBON_DIOXIDE =
            FLUIDS.register("carbon_dioxide", () -> new BaseFlowingFluid.Source(propsCARBON_DIOXIDE()));
    public static final DeferredHolder<Fluid, FlowingFluid> CARBON_DIOXIDE_FLOWING =
            FLUIDS.register("flowing_carbon_dioxide", () -> new BaseFlowingFluid.Flowing(propsCARBON_DIOXIDE()));
    public static final DeferredBlock<LiquidBlock> CARBON_DIOXIDE_BLOCK =
            FLUID_BLOCKS.register("carbon_dioxide", () -> new LiquidBlock(CARBON_DIOXIDE.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    /**
     * <b>{@code unit_operations:ammonia} —— 氨</b>（NH₃，合成氨塔产品；
     * 氨氧化 → NO → 硝酸线 / CVD 氮化硅钝化的原料气）。
     */
    public static final DeferredHolder<FluidType, FluidType> AMMONIA_TYPE =
            FLUID_TYPES.register("ammonia", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.ammonia")));
    public static final DeferredHolder<Fluid, FlowingFluid> AMMONIA =
            FLUIDS.register("ammonia", () -> new BaseFlowingFluid.Source(propsAMMONIA()));
    public static final DeferredHolder<Fluid, FlowingFluid> AMMONIA_FLOWING =
            FLUIDS.register("flowing_ammonia", () -> new BaseFlowingFluid.Flowing(propsAMMONIA()));
    public static final DeferredBlock<LiquidBlock> AMMONIA_BLOCK =
            FLUID_BLOCKS.register("ammonia", () -> new LiquidBlock(AMMONIA.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    // ==================================================================
    // 2026-12-26 · 气体线第二批：9 种新气体 + 1 种新液体（硝酸）。
    //   颜色取 预览/气体线-20261226/design_data.py 的 SPECIES.color：
    //     一氧化碳 #D0B48C / 水蒸气 #E2E8EE / 一氧化氮 #B7B0D6 / 二氧化氮 #C8703E /
    //     氯化氢 #D6CFA0 / 三氯氢硅 #C4A6C9 / 硅烷 #7FC4C8 / 臭氧 #6FA8E0 /
    //     硫化氢 #C7C08A；硝酸 #D9C49A。
    //   🔴 9 种气体口径逐字照第一批（类型 → 本体 → 流动 → 方块登记，不接 .block(...) /
    //      .bucket(...) ⇒ 开口端消散、不做桶）。
    //   🔴 硝酸是液体（不是气体）：照既有酸液（硫酸 / 氢氟酸 / 磷酸）—— 接
    //      .block(...) + .bucket(ModItems.NITRIC_ACID_BUCKET)；不进气体管网
    //      （GasSpeciesRegistry 没有它 ⇒ isOneOfOurGases 不认它）。
    //   贴图 <stem>_still/_flow 由 工具/gen_fluids_v2.py 的 RAMPS 出（body == 设计色）。
    // ==================================================================

    /** <b>{@code unit_operations:carbon_monoxide} —— 一氧化碳</b>（CO，蒸汽重整炉产物）。 */
    public static final DeferredHolder<FluidType, FluidType> CARBON_MONOXIDE_TYPE =
            FLUID_TYPES.register("carbon_monoxide", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.carbon_monoxide")));
    public static final DeferredHolder<Fluid, FlowingFluid> CARBON_MONOXIDE =
            FLUIDS.register("carbon_monoxide", () -> new BaseFlowingFluid.Source(propsCARBON_MONOXIDE()));
    public static final DeferredHolder<Fluid, FlowingFluid> CARBON_MONOXIDE_FLOWING =
            FLUIDS.register("flowing_carbon_monoxide", () -> new BaseFlowingFluid.Flowing(propsCARBON_MONOXIDE()));
    public static final DeferredBlock<LiquidBlock> CARBON_MONOXIDE_BLOCK =
            FLUID_BLOCKS.register("carbon_monoxide", () -> new LiquidBlock(CARBON_MONOXIDE.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    /** <b>{@code unit_operations:steam} —— 水蒸气</b>（H₂O(g)，蒸汽重整炉汽化产物）。 */
    public static final DeferredHolder<FluidType, FluidType> STEAM_TYPE =
            FLUID_TYPES.register("steam", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.steam")));
    public static final DeferredHolder<Fluid, FlowingFluid> STEAM =
            FLUIDS.register("steam", () -> new BaseFlowingFluid.Source(propsSTEAM()));
    public static final DeferredHolder<Fluid, FlowingFluid> STEAM_FLOWING =
            FLUIDS.register("flowing_steam", () -> new BaseFlowingFluid.Flowing(propsSTEAM()));
    public static final DeferredBlock<LiquidBlock> STEAM_BLOCK =
            FLUID_BLOCKS.register("steam", () -> new LiquidBlock(STEAM.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    /** <b>{@code unit_operations:nitric_oxide} —— 一氧化氮</b>（NO，氨氧化产物）。 */
    public static final DeferredHolder<FluidType, FluidType> NITRIC_OXIDE_TYPE =
            FLUID_TYPES.register("nitric_oxide", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.nitric_oxide")));
    public static final DeferredHolder<Fluid, FlowingFluid> NITRIC_OXIDE =
            FLUIDS.register("nitric_oxide", () -> new BaseFlowingFluid.Source(propsNITRIC_OXIDE()));
    public static final DeferredHolder<Fluid, FlowingFluid> NITRIC_OXIDE_FLOWING =
            FLUIDS.register("flowing_nitric_oxide", () -> new BaseFlowingFluid.Flowing(propsNITRIC_OXIDE()));
    public static final DeferredBlock<LiquidBlock> NITRIC_OXIDE_BLOCK =
            FLUID_BLOCKS.register("nitric_oxide", () -> new LiquidBlock(NITRIC_OXIDE.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    /** <b>{@code unit_operations:nitrogen_dioxide} —— 二氧化氮</b>（NO₂，NO + O₂ 产物）。 */
    public static final DeferredHolder<FluidType, FluidType> NITROGEN_DIOXIDE_TYPE =
            FLUID_TYPES.register("nitrogen_dioxide", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.nitrogen_dioxide")));
    public static final DeferredHolder<Fluid, FlowingFluid> NITROGEN_DIOXIDE =
            FLUIDS.register("nitrogen_dioxide", () -> new BaseFlowingFluid.Source(propsNITROGEN_DIOXIDE()));
    public static final DeferredHolder<Fluid, FlowingFluid> NITROGEN_DIOXIDE_FLOWING =
            FLUIDS.register("flowing_nitrogen_dioxide", () -> new BaseFlowingFluid.Flowing(propsNITROGEN_DIOXIDE()));
    public static final DeferredBlock<LiquidBlock> NITROGEN_DIOXIDE_BLOCK =
            FLUID_BLOCKS.register("nitrogen_dioxide", () -> new LiquidBlock(NITROGEN_DIOXIDE.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    /** <b>{@code unit_operations:hydrogen_chloride} —— 氯化氢</b>（HCl，H₂ + Cl₂ / CVD 尾气）。 */
    public static final DeferredHolder<FluidType, FluidType> HYDROGEN_CHLORIDE_TYPE =
            FLUID_TYPES.register("hydrogen_chloride", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.hydrogen_chloride")));
    public static final DeferredHolder<Fluid, FlowingFluid> HYDROGEN_CHLORIDE =
            FLUIDS.register("hydrogen_chloride", () -> new BaseFlowingFluid.Source(propsHYDROGEN_CHLORIDE()));
    public static final DeferredHolder<Fluid, FlowingFluid> HYDROGEN_CHLORIDE_FLOWING =
            FLUIDS.register("flowing_hydrogen_chloride", () -> new BaseFlowingFluid.Flowing(propsHYDROGEN_CHLORIDE()));
    public static final DeferredBlock<LiquidBlock> HYDROGEN_CHLORIDE_BLOCK =
            FLUID_BLOCKS.register("hydrogen_chloride", () -> new LiquidBlock(HYDROGEN_CHLORIDE.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    /** <b>{@code unit_operations:trichlorosilane} —— 三氯氢硅</b>（SiHCl₃，Si + 3HCl 产物）。 */
    public static final DeferredHolder<FluidType, FluidType> TRICHLOROSILANE_TYPE =
            FLUID_TYPES.register("trichlorosilane", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.trichlorosilane")));
    public static final DeferredHolder<Fluid, FlowingFluid> TRICHLOROSILANE =
            FLUIDS.register("trichlorosilane", () -> new BaseFlowingFluid.Source(propsTRICHLOROSILANE()));
    public static final DeferredHolder<Fluid, FlowingFluid> TRICHLOROSILANE_FLOWING =
            FLUIDS.register("flowing_trichlorosilane", () -> new BaseFlowingFluid.Flowing(propsTRICHLOROSILANE()));
    public static final DeferredBlock<LiquidBlock> TRICHLOROSILANE_BLOCK =
            FLUID_BLOCKS.register("trichlorosilane", () -> new LiquidBlock(TRICHLOROSILANE.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    /** <b>{@code unit_operations:silane} —— 硅烷</b>（SiH₄，SiHCl₃ + 3H₂ 产物）。 */
    public static final DeferredHolder<FluidType, FluidType> SILANE_TYPE =
            FLUID_TYPES.register("silane", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.silane")));
    public static final DeferredHolder<Fluid, FlowingFluid> SILANE =
            FLUIDS.register("silane", () -> new BaseFlowingFluid.Source(propsSILANE()));
    public static final DeferredHolder<Fluid, FlowingFluid> SILANE_FLOWING =
            FLUIDS.register("flowing_silane", () -> new BaseFlowingFluid.Flowing(propsSILANE()));
    public static final DeferredBlock<LiquidBlock> SILANE_BLOCK =
            FLUID_BLOCKS.register("silane", () -> new LiquidBlock(SILANE.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    /** <b>{@code unit_operations:ozone} —— 臭氧</b>（O₃，臭氧发生器 O₂ 高压放电产物）。 */
    public static final DeferredHolder<FluidType, FluidType> OZONE_TYPE =
            FLUID_TYPES.register("ozone", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.ozone")));
    public static final DeferredHolder<Fluid, FlowingFluid> OZONE =
            FLUIDS.register("ozone", () -> new BaseFlowingFluid.Source(propsOZONE()));
    public static final DeferredHolder<Fluid, FlowingFluid> OZONE_FLOWING =
            FLUIDS.register("flowing_ozone", () -> new BaseFlowingFluid.Flowing(propsOZONE()));
    public static final DeferredBlock<LiquidBlock> OZONE_BLOCK =
            FLUID_BLOCKS.register("ozone", () -> new LiquidBlock(OZONE.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    /** <b>{@code unit_operations:hydrogen_sulfide} —— 硫化氢</b>（H₂S，硫粉 + H₂ 产物）。 */
    public static final DeferredHolder<FluidType, FluidType> HYDROGEN_SULFIDE_TYPE =
            FLUID_TYPES.register("hydrogen_sulfide", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.hydrogen_sulfide")));
    public static final DeferredHolder<Fluid, FlowingFluid> HYDROGEN_SULFIDE =
            FLUIDS.register("hydrogen_sulfide", () -> new BaseFlowingFluid.Source(propsHYDROGEN_SULFIDE()));
    public static final DeferredHolder<Fluid, FlowingFluid> HYDROGEN_SULFIDE_FLOWING =
            FLUIDS.register("flowing_hydrogen_sulfide", () -> new BaseFlowingFluid.Flowing(propsHYDROGEN_SULFIDE()));
    public static final DeferredBlock<LiquidBlock> HYDROGEN_SULFIDE_BLOCK =
            FLUID_BLOCKS.register("hydrogen_sulfide", () -> new LiquidBlock(HYDROGEN_SULFIDE.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    /**
     * <b>{@code unit_operations:nitric_acid} —— 硝酸</b>（HNO₃，NO₂ + 水吸收）。
     * <p>🔴 液体（不是气体）：有方块态、有桶（照既有硫酸 / 氢氟酸 / 磷酸口径）；
     * 不进气体管网（{@link GasSpeciesRegistry} 没有它 ⇒ {@link #isOneOfOurGases} 不认）。
     */
    public static final DeferredHolder<FluidType, FluidType> NITRIC_ACID_TYPE =
            FLUID_TYPES.register("nitric_acid", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.nitric_acid")));
    public static final DeferredHolder<Fluid, FlowingFluid> NITRIC_ACID =
            FLUIDS.register("nitric_acid", () -> new BaseFlowingFluid.Source(propsNITRIC_ACID()));
    public static final DeferredHolder<Fluid, FlowingFluid> NITRIC_ACID_FLOWING =
            FLUIDS.register("flowing_nitric_acid", () -> new BaseFlowingFluid.Flowing(propsNITRIC_ACID()));
    public static final DeferredBlock<LiquidBlock> NITRIC_ACID_BLOCK =
            FLUID_BLOCKS.register("nitric_acid", () -> new LiquidBlock(NITRIC_ACID.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    // ==================================================================
    // 2026-12-28 · 终局材料与奇观 P1：5 只新液体
    //   liquid_netherite / bionic_dragon_breath / void_star_distillate /
    //   void_breath_distillate / void_residue
    //   全部普通液体（有方块态 + 有桶），口径逐字照 NITRIC_ACID：
    //   类型 → 本体 → 流动 → 方块（+ CLIENT_TYPES）。
    //   桶物品在 bootstrap/ModEndgameItems（propsXxx 里 .bucket(...)）。
    //   贴图 <id>_still/_flow 由 工具/gen_endgame_items_fluids.py 出。
    // ==================================================================

    /** <b>{@code unit_operations:liquid_netherite} —— 液态下界合金</b>（基岩合金熔铸炉产物）。 */
    public static final DeferredHolder<FluidType, FluidType> LIQUID_NETHERITE_TYPE =
            FLUID_TYPES.register("liquid_netherite", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.liquid_netherite")));
    public static final DeferredHolder<Fluid, FlowingFluid> LIQUID_NETHERITE =
            FLUIDS.register("liquid_netherite", () -> new BaseFlowingFluid.Source(propsLIQUID_NETHERITE()));
    public static final DeferredHolder<Fluid, FlowingFluid> LIQUID_NETHERITE_FLOWING =
            FLUIDS.register("flowing_liquid_netherite", () -> new BaseFlowingFluid.Flowing(propsLIQUID_NETHERITE()));
    public static final DeferredBlock<LiquidBlock> LIQUID_NETHERITE_BLOCK =
            FLUID_BLOCKS.register("liquid_netherite", () -> new LiquidBlock(LIQUID_NETHERITE.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    /** <b>{@code unit_operations:bionic_dragon_breath} —— 仿生龙息</b>（化学池配制 / 釜残回流）。 */
    public static final DeferredHolder<FluidType, FluidType> BIONIC_DRAGON_BREATH_TYPE =
            FLUID_TYPES.register("bionic_dragon_breath", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.bionic_dragon_breath")));
    public static final DeferredHolder<Fluid, FlowingFluid> BIONIC_DRAGON_BREATH =
            FLUIDS.register("bionic_dragon_breath", () -> new BaseFlowingFluid.Source(propsBIONIC_DRAGON_BREATH()));
    public static final DeferredHolder<Fluid, FlowingFluid> BIONIC_DRAGON_BREATH_FLOWING =
            FLUIDS.register("flowing_bionic_dragon_breath", () -> new BaseFlowingFluid.Flowing(propsBIONIC_DRAGON_BREATH()));
    public static final DeferredBlock<LiquidBlock> BIONIC_DRAGON_BREATH_BLOCK =
            FLUID_BLOCKS.register("bionic_dragon_breath", () -> new LiquidBlock(BIONIC_DRAGON_BREATH.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    /** <b>{@code unit_operations:void_star_distillate} —— 虚空星馏分</b>（虚空蒸馏塔高温段轻馏分）。 */
    public static final DeferredHolder<FluidType, FluidType> VOID_STAR_DISTILLATE_TYPE =
            FLUID_TYPES.register("void_star_distillate", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.void_star_distillate")));
    public static final DeferredHolder<Fluid, FlowingFluid> VOID_STAR_DISTILLATE =
            FLUIDS.register("void_star_distillate", () -> new BaseFlowingFluid.Source(propsVOID_STAR_DISTILLATE()));
    public static final DeferredHolder<Fluid, FlowingFluid> VOID_STAR_DISTILLATE_FLOWING =
            FLUIDS.register("flowing_void_star_distillate", () -> new BaseFlowingFluid.Flowing(propsVOID_STAR_DISTILLATE()));
    public static final DeferredBlock<LiquidBlock> VOID_STAR_DISTILLATE_BLOCK =
            FLUID_BLOCKS.register("void_star_distillate", () -> new LiquidBlock(VOID_STAR_DISTILLATE.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    /** <b>{@code unit_operations:void_breath_distillate} —— 虚空息馏分</b>（虚空蒸馏塔加热段中馏分）。 */
    public static final DeferredHolder<FluidType, FluidType> VOID_BREATH_DISTILLATE_TYPE =
            FLUID_TYPES.register("void_breath_distillate", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.void_breath_distillate")));
    public static final DeferredHolder<Fluid, FlowingFluid> VOID_BREATH_DISTILLATE =
            FLUIDS.register("void_breath_distillate", () -> new BaseFlowingFluid.Source(propsVOID_BREATH_DISTILLATE()));
    public static final DeferredHolder<Fluid, FlowingFluid> VOID_BREATH_DISTILLATE_FLOWING =
            FLUIDS.register("flowing_void_breath_distillate", () -> new BaseFlowingFluid.Flowing(propsVOID_BREATH_DISTILLATE()));
    public static final DeferredBlock<LiquidBlock> VOID_BREATH_DISTILLATE_BLOCK =
            FLUID_BLOCKS.register("void_breath_distillate", () -> new LiquidBlock(VOID_BREATH_DISTILLATE.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    /** <b>{@code unit_operations:void_residue} —— 虚空釜残</b>（虚空蒸馏塔塔底重馏分）。 */
    public static final DeferredHolder<FluidType, FluidType> VOID_RESIDUE_TYPE =
            FLUID_TYPES.register("void_residue", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.void_residue")));
    public static final DeferredHolder<Fluid, FlowingFluid> VOID_RESIDUE =
            FLUIDS.register("void_residue", () -> new BaseFlowingFluid.Source(propsVOID_RESIDUE()));
    public static final DeferredHolder<Fluid, FlowingFluid> VOID_RESIDUE_FLOWING =
            FLUIDS.register("flowing_void_residue", () -> new BaseFlowingFluid.Flowing(propsVOID_RESIDUE()));
    public static final DeferredBlock<LiquidBlock> VOID_RESIDUE_BLOCK =
            FLUID_BLOCKS.register("void_residue", () -> new LiquidBlock(VOID_RESIDUE.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    // ==================================================================
    // 2026-12-29 · 储能电池终稿：3 只新液体
    //   lithium_sulfate_solution（锂链）/ dimethyl_carbonate（DMC 中间体）/
    //   battery_electrolyte（通用电解液，取代旧钠/锂双电解液）。
    //   溶液（不是气体）⇒ 逐字照 NITRIC_ACID：类型 → 本体 → 流动 → 方块 + .block + .bucket
    //   （桶在 bootstrap/ModBatteryMaterials；+ CLIENT_TYPES 客户端贴图线）。
    //   贴图 <id>_still/_flow 16×16 静态（无 .mcmeta），由 gen_battery_materials_assets.py 出。
    // ==================================================================

    /**
     * <b>{@code unit_operations:lithium_sulfate_solution} —— 硫酸锂溶液</b>
     * （锂辉石焙砂水浸，化学池产物；沉锂前体）。
     */
    public static final DeferredHolder<FluidType, FluidType> LITHIUM_SULFATE_SOLUTION_TYPE =
            FLUID_TYPES.register("lithium_sulfate_solution", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.lithium_sulfate_solution")));
    public static final DeferredHolder<Fluid, FlowingFluid> LITHIUM_SULFATE_SOLUTION =
            FLUIDS.register("lithium_sulfate_solution", () -> new BaseFlowingFluid.Source(propsLITHIUM_SULFATE_SOLUTION()));
    public static final DeferredHolder<Fluid, FlowingFluid> LITHIUM_SULFATE_SOLUTION_FLOWING =
            FLUIDS.register("flowing_lithium_sulfate_solution", () -> new BaseFlowingFluid.Flowing(propsLITHIUM_SULFATE_SOLUTION()));
    public static final DeferredBlock<LiquidBlock> LITHIUM_SULFATE_SOLUTION_BLOCK =
            FLUID_BLOCKS.register("lithium_sulfate_solution", () -> new LiquidBlock(LITHIUM_SULFATE_SOLUTION.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    /** <b>{@code unit_operations:dimethyl_carbonate} —— 碳酸二甲酯</b>（DMC 中间体，制通用电解液）。 */
    public static final DeferredHolder<FluidType, FluidType> DIMETHYL_CARBONATE_TYPE =
            FLUID_TYPES.register("dimethyl_carbonate", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.dimethyl_carbonate")));
    public static final DeferredHolder<Fluid, FlowingFluid> DIMETHYL_CARBONATE =
            FLUIDS.register("dimethyl_carbonate", () -> new BaseFlowingFluid.Source(propsDIMETHYL_CARBONATE()));
    public static final DeferredHolder<Fluid, FlowingFluid> DIMETHYL_CARBONATE_FLOWING =
            FLUIDS.register("flowing_dimethyl_carbonate", () -> new BaseFlowingFluid.Flowing(propsDIMETHYL_CARBONATE()));
    public static final DeferredBlock<LiquidBlock> DIMETHYL_CARBONATE_BLOCK =
            FLUID_BLOCKS.register("dimethyl_carbonate", () -> new LiquidBlock(DIMETHYL_CARBONATE.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    /** <b>{@code unit_operations:battery_electrolyte} —— 通用电解液</b>（电芯注液共用，单罐 8000 mB）。 */
    public static final DeferredHolder<FluidType, FluidType> BATTERY_ELECTROLYTE_TYPE =
            FLUID_TYPES.register("battery_electrolyte", () -> new FluidType(
                    FluidType.Properties.create()
                            .descriptionId("fluid_type.unit_operations.battery_electrolyte")));
    public static final DeferredHolder<Fluid, FlowingFluid> BATTERY_ELECTROLYTE =
            FLUIDS.register("battery_electrolyte", () -> new BaseFlowingFluid.Source(propsBATTERY_ELECTROLYTE()));
    public static final DeferredHolder<Fluid, FlowingFluid> BATTERY_ELECTROLYTE_FLOWING =
            FLUIDS.register("flowing_battery_electrolyte", () -> new BaseFlowingFluid.Flowing(propsBATTERY_ELECTROLYTE()));
    public static final DeferredBlock<LiquidBlock> BATTERY_ELECTROLYTE_BLOCK =
            FLUID_BLOCKS.register("battery_electrolyte", () -> new LiquidBlock(BATTERY_ELECTROLYTE.get(),
                    BlockBehaviour.Properties.of().mapColor(MapColor.WATER)
                            .replaceable().noCollission().strength(100.0F)
                            .pushReaction(PushReaction.DESTROY).noLootTable()));

    /**
     * <b>全部流体的 {@code FluidType} 登记项视图</b> —— {@code client/} 拿它逐条挂
     * {@code IClientFluidTypeExtensions}。
     *
     * <p>🔴 注册的键是 {@code FluidType}，不是 {@code Fluid}
     * （{@code IClientFluidTypeExtensions.of(Fluid)} 内部走 {@code fluid.getFluidType()}）。
     * <p>⚠️ 加流体时这个列表也要加一行；漏了它不崩、不红，进游戏才炸。
     */
    public static final List<DeferredHolder<FluidType, FluidType>> CLIENT_TYPES =
            List.of(COOLANT_TYPE, COPPER_SULFATE_TYPE,
                    SODIUM_CHLORIDE_SOLUTION_TYPE, CHLORINE_TYPE, HYDROGEN_TYPE,
                    OXYGEN_TYPE, SODIUM_HYDROXIDE_SOLUTION_TYPE, MIXED_GAS_TYPE,
                    // 2026-11-22 · 30-A 化学桥：3 酸液 + 2 气体 —— 漏一条即区块重建 NPE。
                    SULFURIC_ACID_TYPE, HYDROFLUORIC_ACID_TYPE, PHOSPHORIC_ACID_TYPE,
                    SULFUR_DIOXIDE_TYPE, SULFUR_TRIOXIDE_TYPE,
                    // 2026-11-23 · 稀土 3a-1：压滤机两流体 —— 漏一条即区块重建 NPE。
                    RARE_EARTH_LEACHATE_TYPE, RARE_EARTH_FILTRATE_TYPE,
                    // 2026-11-23 · 稀土 3a-2：净化液 —— 漏一条即区块重建 NPE。
                    RARE_EARTH_PURIFIED_TYPE,
                    // 2026-11-23 · 稀土 3c-1：熔盐电解液 —— 漏一条即区块重建 NPE。
                    MOLTEN_SALT_TYPE,
                    // 2026-12-26 · 气体线第一批：氮 / 氩 / 二氧化碳 / 氨 —— 漏一条即区块重建 NPE。
                    NITROGEN_TYPE, ARGON_TYPE, CARBON_DIOXIDE_TYPE, AMMONIA_TYPE,
                    // 2026-12-26 · 气体线第二批：9 气体 + 硝酸液体 —— 漏一条即区块重建 NPE。
                    CARBON_MONOXIDE_TYPE, STEAM_TYPE, NITRIC_OXIDE_TYPE, NITROGEN_DIOXIDE_TYPE,
                    HYDROGEN_CHLORIDE_TYPE, TRICHLOROSILANE_TYPE, SILANE_TYPE, OZONE_TYPE,
                    HYDROGEN_SULFIDE_TYPE, NITRIC_ACID_TYPE,
                    // 2026-12-28 终局材料与奇观 P1：5 只新液体 —— 漏一条即区块重建 NPE。
                    LIQUID_NETHERITE_TYPE, BIONIC_DRAGON_BREATH_TYPE,
                    VOID_STAR_DISTILLATE_TYPE, VOID_BREATH_DISTILLATE_TYPE,
                    VOID_RESIDUE_TYPE,
                    // 2026-12-29 储能电池终稿：3 只新液体 —— 漏一条即区块重建 NPE。
                    LITHIUM_SULFATE_SOLUTION_TYPE, DIMETHYL_CARBONATE_TYPE,
                    BATTERY_ELECTROLYTE_TYPE);

    // ==================================================================
    // 混合气：成分表（数据组件）+ 各气代表色 + tint 纯函数
    //   🔴 这里全是**纯数据 + 纯函数**，不 import 任何客户端类 ——
    //      client/ 只做一次转发（见 UnitOperationsFluidExtensions#getTintColor(FluidStack)）。
    // ==================================================================

    /**
     * <b>氯气代表色</b>（{@code (135,145,93)}）—— {@code 工具/gen_fluids_v2.py}
     * 里 {@code RAMPS["chlorine"]} 的 <b>body 槽（key {@code 'b'}）</b>，
     * 即那张贴图的主色调。
     * <p>🔴 数字不许手改：{@code 工具/gen_fluids_mixed_gas.py} 会解析本文件里的这几个
     * 常量、与 {@code RAMPS} 逐条比对，改一边不改另一边即报红。
     */
    public static final int COLOR_CHLORINE = 0x87915D;
    /** <b>氢气代表色</b>（{@code (186,195,196)}，{@code RAMPS["hydrogen"]} 的 body 槽）。 */
    public static final int COLOR_HYDROGEN = 0xBAC3C4;
    /** <b>氧气代表色</b>（{@code (145,155,171)}，{@code RAMPS["oxygen"]} 的 body 槽）。 */
    public static final int COLOR_OXYGEN = 0x919BAB;

    /**
     * <b>各种气的代表色表</b>（{@link ResourceLocation} → {@code 0xRRGGBB}）。
     * <p>🔸 键取各流体<b>登记项自己的 id</b>（{@code DeferredHolder.getId()}）——
     * 与 {@code register("chlorine")} 同源，不可能漂。
     */
    /** <b>氮气代表色</b>（{@code (184,196,208)}，设计色 {@code 0xB8C4D0}）。 */
    public static final int COLOR_NITROGEN = 0xB8C4D0;
    /** <b>氩气代表色</b>（{@code (182,156,255)}，设计色 {@code 0xB69CFF}）。 */
    public static final int COLOR_ARGON = 0xB69CFF;
    /** <b>二氧化碳代表色</b>（{@code (154,154,154)}，设计色 {@code 0x9A9A9A}）。 */
    public static final int COLOR_CARBON_DIOXIDE = 0x9A9A9A;
    /** <b>氨代表色</b>（{@code (159,208,184)}，设计色 {@code 0x9FD0B8}）。 */
    public static final int COLOR_AMMONIA = 0x9FD0B8;
    // 2026-12-26 气体线第二批：9 种新气体代表色（design_data.SPECIES.color，body == 设计色）。
    /** <b>一氧化碳代表色</b>（设计色 {@code 0xD0B48C}）。 */
    public static final int COLOR_CARBON_MONOXIDE = 0xD0B48C;
    /** <b>水蒸气代表色</b>（设计色 {@code 0xE2E8EE}）。 */
    public static final int COLOR_STEAM = 0xE2E8EE;
    /** <b>一氧化氮代表色</b>（设计色 {@code 0xB7B0D6}）。 */
    public static final int COLOR_NITRIC_OXIDE = 0xB7B0D6;
    /** <b>二氧化氮代表色</b>（设计色 {@code 0xC8703E}）。 */
    public static final int COLOR_NITROGEN_DIOXIDE = 0xC8703E;
    /** <b>氯化氢代表色</b>（设计色 {@code 0xD6CFA0}）。 */
    public static final int COLOR_HYDROGEN_CHLORIDE = 0xD6CFA0;
    /** <b>三氯氢硅代表色</b>（设计色 {@code 0xC4A6C9}）。 */
    public static final int COLOR_TRICHLOROSILANE = 0xC4A6C9;
    /** <b>硅烷代表色</b>（设计色 {@code 0x7FC4C8}）。 */
    public static final int COLOR_SILANE = 0x7FC4C8;
    /** <b>臭氧代表色</b>（设计色 {@code 0x6FA8E0}）。 */
    public static final int COLOR_OZONE = 0x6FA8E0;
    /** <b>硫化氢代表色</b>（设计色 {@code 0xC7C08A}）。 */
    public static final int COLOR_HYDROGEN_SULFIDE = 0xC7C08A;
    /** <b>硝酸代表色</b>（设计色 {@code 0xD9C49A}；液体，不进 {@link #GAS_COLORS}）。 */
    public static final int COLOR_NITRIC_ACID = 0xD9C49A;

    // 🔸 2026-12-26 气体线第二批：条目数 9 → 18，超过 Map.of 的 10 对上限 ⇒ 改用 Map.ofEntries。
    public static final Map<ResourceLocation, Integer> GAS_COLORS = Map.ofEntries(
            Map.entry(CHLORINE.getId(), COLOR_CHLORINE),
            Map.entry(HYDROGEN.getId(), COLOR_HYDROGEN),
            Map.entry(OXYGEN.getId(), COLOR_OXYGEN),
            // 2026-11-23 补：SO₂/SO₃ 已进气体管网；混合气成分里含它们时，
            // 按量加权混色不能把这两种当未知跳过。色值与 GasSpeciesRegistry 的物种色同源。
            Map.entry(SULFUR_DIOXIDE.getId(), 0xD6D0A8),
            Map.entry(SULFUR_TRIOXIDE.getId(), 0xD6D6D6),
            // 2026-12-26 气体线第一批：氮 / 氩 / 二氧化碳 / 氨 —— 空气配比混合气与
            // 合成氨原料气的混色 tint 必须认得它们。
            Map.entry(NITROGEN.getId(), COLOR_NITROGEN),
            Map.entry(ARGON.getId(), COLOR_ARGON),
            Map.entry(CARBON_DIOXIDE.getId(), COLOR_CARBON_DIOXIDE),
            Map.entry(AMMONIA.getId(), COLOR_AMMONIA),
            // 2026-12-26 气体线第二批：9 种新气体 —— 混合气成分 tint 认得它们；
            // 硝酸是液体，不在 GAS_COLORS（不是气体组成）。
            Map.entry(CARBON_MONOXIDE.getId(), COLOR_CARBON_MONOXIDE),
            Map.entry(STEAM.getId(), COLOR_STEAM),
            Map.entry(NITRIC_OXIDE.getId(), COLOR_NITRIC_OXIDE),
            Map.entry(NITROGEN_DIOXIDE.getId(), COLOR_NITROGEN_DIOXIDE),
            Map.entry(HYDROGEN_CHLORIDE.getId(), COLOR_HYDROGEN_CHLORIDE),
            Map.entry(TRICHLOROSILANE.getId(), COLOR_TRICHLOROSILANE),
            Map.entry(SILANE.getId(), COLOR_SILANE),
            Map.entry(OZONE.getId(), COLOR_OZONE),
            Map.entry(HYDROGEN_SULFIDE.getId(), COLOR_HYDROGEN_SULFIDE));

    /** <b>纯气 / 溶液 / 非混合气</b>的 tint（白 = 不染色 —— 颜色烤在 PNG 里）。 */
    public static final int TINT_NONE = 0xFFFFFFFF;

    /**
     * <b>混合气没有成分 / 成分里一种气都不认识</b>时的 tint —— <b>中性灰</b>
     * （用户口径「无成分 / 未知回退中性灰」）。混合气贴图本身是中性灰阶，
     * 乘一层中性灰 = 一份不偏色的灰气，比"白 ⇒ 露出贴图原灰"更明确地读作「未知配比」。
     * <p>R == G == B（真中性，不带任何色相）。这是唯一的真灰回退：只有无成分 / 全未知走它。
     */
    public static final int TINT_MIXED_UNKNOWN = 0xFFBEBEBE;

    /** <b>痕量噪声线（‰）</b>：低于它的组分不参与混色（空气里的 Ar 9‰ / CO₂ 1‰ 被忽略）。 */
    public static final int TRACE_FLOOR_PERMILLE = 20;
    /** <b>色度保底</b>：加权平均后的 {@code max−min ∈ [CHROMA_MIN_SPAN, CHROMA_FLOOR)} 时拉到 {@code CHROMA_FLOOR}。 */
    public static final int CHROMA_FLOOR = 24;
    /** 低于它视为真中性（如 18 种等分），不做保底、保持灰。 */
    public static final int CHROMA_MIN_SPAN = 3;

    /**
     * <b>按 {@code FluidStack} 现算的 tint</b> —— <b>只服务混合气 {@code mixed_gas}</b>。
     *
     * <h2>🔴 只有 mixed_gas 返回彩色，其余一律白</h2>
     * 三种纯气（氯 / 氢 / 氧）以及两种含硫气体、全部溶液的颜色都<b>烤进 PNG 像素</b>
     * （见 {@code 工具/gen_fluids_v2.py} 的 {@code RAMPS}）⇒ 它们必须拿
     * {@link #TINT_NONE}（白 = 原样显示），<b>不许 tint</b>（否则会二次乘色、发暗发脏）。
     * 混合气只有<b>一张中性灰阶贴图</b>要服务所有配比 ⇒ 颜色只能按该 stack 的成分现算。
     * <p>判定用<b>流体类型</b>（不是流体 id）：{@code mixed_gas} 与
     * {@code flowing_mixed_gas} 共享同一个 {@link #MIXED_GAS_TYPE}，按 id 比会把流动态漏掉。
     *
     * <h2>🔴 按成分千分比加权混色 + 色度保底</h2>
     * 用户 2026-12-29 批准的规则（见 {@link #blendedCompositionColor(GasComposition)}）：
     * 只取 {@link #GAS_COLORS} 认得且 permille ≥ {@link #TRACE_FLOOR_PERMILLE} 的组分
     * （一种都不够量则退回全部已知项），按 permille 加权 sRGB 平均（整数四舍五入），
     * 再对 {@code max−min ∈ [CHROMA_MIN_SPAN, CHROMA_FLOOR)} 的淡色以中点为轴拉直到
     * {@link #CHROMA_FLOOR}；{@code d < CHROMA_MIN_SPAN} 视为真中性不动。
     * 旧「取最深 = Rec.709 相对亮度最小」规则已废（痕量劫持 + 并列看 Map 遍历序 ⇒
     * 空气 / 提 O₂ 余气 / CO₂+H₂ 都渲染成灰）。N 种组分同样支持，结果与遍历序无关。
     *
     * <p>🔴 <b>这是 tint 的唯一真值源</b>：客户端扩展（
     * {@code UnitOperationsFluidExtensions} 的子类）只许转发到这里，不许再写一份；
     * 气瓶 / 储气罐 / 气瓶物品窗的颜色也读同一函数。<b>两本账 = 三种表面颜色不一致。</b>
     *
     * @param stack 任意流体栈（可以不带成分）
     * @return {@code 0xAARRGGBB} 的 tint；非混合气 / 空栈 ⇒ {@link #TINT_NONE}；
     *         混合气但无成分 / 认不出 ⇒ {@link #TINT_MIXED_UNKNOWN}
     */
    public static int tintColorFor(FluidStack stack) {
        if (stack == null || stack.isEmpty()) {
            return TINT_NONE;
        }
        // 🔴 只给 mixed_gas 染色。纯气 / 溶液颜色烤在 PNG 里 ⇒ 白 = 不染。
        if (stack.getFluid().getFluidType() != MIXED_GAS_TYPE.get()) {
            return TINT_NONE;
        }
        int blended = blendedCompositionColor(compositionOf(stack));
        return blended < 0 ? TINT_MIXED_UNKNOWN : (0xFF000000 | blended);
    }

    /**
     * <b>白色 / 中性遮罩窗片专用的 tint</b>（储气罐观察窗、气瓶物品窗的
     * {@code tintindex: 0} 面）—— 与 {@link #tintColorFor(FluidStack)} 分工不同，别混用：
     * <ul>
     *   <li>{@link #tintColorFor(FluidStack)} 染的是<b>流体贴图</b>（BER 画的那层、
     *       混合气共用一张灰阶贴图）：纯气颜色烤在 PNG 里 ⇒ 必须返回白，不能再染；</li>
     *   <li>本方法染的是<b>窗片遮罩</b>：遮罩本身是中性浅色 ⇒ 纯气必须按物种代表色上色，
     *       否则 18 种纯气的储罐窗 / 气瓶物品窗全是灰白的。</li>
     * </ul>
     * <p>行为：空栈 / 未知流体 ⇒ {@link #TINT_NONE}；{@code mixed_gas}（含流动态，
     * 按 FluidType 判）⇒ 原样转发 {@link #tintColorFor(FluidStack)}（成分现算 /
     * 无成分回退中性灰）；纯气 ⇒ {@link GasSpeciesRegistry} 查到的物种代表色，
     * 查不到再回落 {@link #GAS_COLORS}；仍未知 ⇒ {@link #TINT_NONE}。
     * <p>⚠️ <b>只给窗遮罩用</b>：流体扩展 / JEI / BER 的 {@code getTintColor} 仍走
     * {@code tintColorFor}，否则纯气液体会被二次染色变暗。
     *
     * @param stack 任意流体栈
     * @return {@code 0xAARRGGBB} 的 tint
     */
    public static int windowTintFor(FluidStack stack) {
        if (stack == null || stack.isEmpty()) {
            return TINT_NONE;
        }
        // 混合气：按成分现算，语义与 tintColorFor 完全一致（含无成分回退中性灰）。
        if (stack.getFluid().getFluidType() == MIXED_GAS_TYPE.get()) {
            return tintColorFor(stack);
        }
        ResourceLocation id = BuiltInRegistries.FLUID.getKey(stack.getFluid());
        if (id == null) {
            return TINT_NONE;
        }
        // 流动体 id 带 flowing_ 前缀 ⇒ 归一成静态体的 id 再查物种。
        if (id.getPath().startsWith("flowing_")) {
            id = ResourceLocation.fromNamespaceAndPath(id.getNamespace(),
                    id.getPath().substring("flowing_".length()));
        }
        int index = GasSpeciesRegistry.indexOf(id.toString());
        if (index >= 0) {
            return 0xFF000000 | GasSpeciesRegistry.byIndex(index).tint();
        }
        Integer rgb = GAS_COLORS.get(id);
        return rgb == null ? TINT_NONE : (0xFF000000 | rgb);
    }

    /**
     * <b>按成分千分比加权混色 + 色度保底</b> —— 纯函数，只依赖 {@link #GAS_COLORS}。
     * <ol>
     *   <li>只取 {@code GAS_COLORS} 认得且 permille ≥ {@link #TRACE_FLOOR_PERMILLE} 的组分；
     *       一种都不够量 ⇒ 退回「全部已知项」（{@code floor = 1}）；</li>
     *   <li>按 permille 加权 sRGB 平均（整数、四舍五入）：{@code (Σ p·c + total/2) / total}；</li>
     *   <li>色度保底：{@code d = max−min}；若 {@code 3 ≤ d < 24}，以中点为轴向两侧把色差拉直到 24；
     *       {@code d < 3} 视为真中性（如 18 种等分）不动；</li>
     *   <li>无已知组分 / 空 ⇒ {@code -1}（调用方回退 {@link #TINT_MIXED_UNKNOWN}）。</li>
     * </ol>
     * 求和是整数加法 ⇒ 与 {@code Map.copyOf} 的遍历序无关。
     *
     * @param composition 成分表（可空）
     * @return {@code 0xRRGGBB}（不含 alpha）；空 / 全未知 ⇒ {@code -1}
     */
    public static int blendedCompositionColor(GasComposition composition) {
        if (composition == null || composition.isEmpty()) {
            return -1;
        }
        int total = 0;
        for (Map.Entry<ResourceLocation, Integer> e : composition.permille().entrySet()) {
            if (GAS_COLORS.containsKey(e.getKey()) && e.getValue() >= TRACE_FLOOR_PERMILLE) {
                total += e.getValue();
            }
        }
        int floor = TRACE_FLOOR_PERMILLE;
        if (total == 0) {
            for (Map.Entry<ResourceLocation, Integer> e : composition.permille().entrySet()) {
                if (GAS_COLORS.containsKey(e.getKey())) {
                    total += e.getValue();
                }
            }
            floor = 1;
        }
        if (total == 0) {
            return -1;
        }
        int sr = 0, sg = 0, sb = 0;
        for (Map.Entry<ResourceLocation, Integer> e : composition.permille().entrySet()) {
            Integer rgb = GAS_COLORS.get(e.getKey());
            int p = e.getValue();
            if (rgb == null || p < floor) {
                continue;
            }
            sr += ((rgb >> 16) & 0xFF) * p;
            sg += ((rgb >> 8) & 0xFF) * p;
            sb += (rgb & 0xFF) * p;
        }
        int r = (sr + total / 2) / total;
        int g = (sg + total / 2) / total;
        int b = (sb + total / 2) / total;
        int mx = Math.max(r, Math.max(g, b));
        int mn = Math.min(r, Math.min(g, b));
        int d = mx - mn;
        if (d >= CHROMA_MIN_SPAN && d < CHROMA_FLOOR) {
            int mid2 = mx + mn;
            r = clamp255((int) Math.round((mid2 + (2 * r - mid2) * (double) CHROMA_FLOOR / d) / 2.0));
            g = clamp255((int) Math.round((mid2 + (2 * g - mid2) * (double) CHROMA_FLOOR / d) / 2.0));
            b = clamp255((int) Math.round((mid2 + (2 * b - mid2) * (double) CHROMA_FLOOR / d) / 2.0));
        }
        return (r << 16) | (g << 8) | b;
    }

    private static int clamp255(int v) {
        return v < 0 ? 0 : Math.min(v, 255);
    }

    /**
     * <b>读一个 {@link FluidStack} 上的混合气成分表</b>。
     *
     * @param stack 任意流体栈
     * @return 成分表；没有组件 / 空栈时返回 {@link GasComposition#EMPTY}（恒非 null）
     */
    public static GasComposition compositionOf(FluidStack stack) {
        if (stack == null || stack.isEmpty()) {
            return GasComposition.EMPTY;
        }
        GasComposition composition = stack.get(gasComponentType());
        return composition == null ? GasComposition.EMPTY : composition;
    }

    /**
     * <b>混合气的成分明细行</b>（护目镜 / 物品 tooltip）——
     * <b>气体管道、智能管道、储气罐、气瓶共用这一份，不许再写第二份</b>。
     *
     * <h2>🔴 为什么必须有这一行</h2>
     * {@code mixed_gas} 只有<b>一个</b>流体名（「混合气」）—— 光看名字<b>看不出</b>
     * 里面是氯氢还是氢氧、各占多少。
     *
     * <h2>🔴 唯一真值源</h2>
     * 成分读的是 {@code FluidStack} 上的数据组件（{@link #compositionOf}，
     * <b>千分比</b>、和恒 1000），mB 由
     * {@link GasComposition#mbOf(net.minecraft.resources.ResourceLocation, int)}
     * <b>现算</b> —— 不在任何 BE 里另存一份「里面有多少氯气」（两本账）。
     *
     * <p>🔸 纯气 / 空罐没有成分组件 ⇒ {@code compositionOf} 返回 {@code EMPTY} ⇒ 一行都不加。
     *
     * @param tooltip 护目镜行表 / 物品 tooltip
     * @param gas     要展示的流体栈（可为空栈）
     */
    public static void addCompositionLines(List<Component> tooltip, FluidStack gas) {
        GasComposition composition = compositionOf(gas);
        if (composition.isEmpty()) {
            return;
        }
        // 🔴 自己的键直接 Component.translatable（走 CreateLang 会被拼上 create. 前缀）。
        CreateLang.text(" ")
                .add(Component.translatable("tooltip.unit_operations.gas.components")
                        .withStyle(ChatFormatting.GRAY))
                .forGoggles(tooltip, 1);
        int total = gas.getAmount();
        for (ResourceLocation id : composition.gases()) {
            LangBuilder component = CreateLang.text("  ");
            Fluid fluid = BuiltInRegistries.FLUID.get(id);
            if (fluid == null) {
                component.add(Component.literal(id.toString()));
            } else {
                component.add(CreateLang.fluidName(new FluidStack(fluid, 1)));
            }
            component.text(" ")
                    .add(CreateLang.number(composition.mbOf(id, total)))
                    .add(CreateLang.translate("generic.unit.millibuckets"))
                    .forGoggles(tooltip, 1);
        }
    }

    /**
     * <b>这是不是「我们的一种气」</b> —— 氯 / 氢 / 氧 / 混合气，或任何带着
     * {@link #GAS_COMPOSITION} 组件的东西。
     *
     * <h2>🔴 为什么它是<b>全工程唯一</b>的一份（别再抄第二份）</h2>
     * 气体管网的每一格（{@code GasPipeBlockEntity} 的缓冲、{@code GasValveBlockEntity}
     * 的阀腔）都要用<b>同一把尺</b>决定「这份流体收不收」。两处各写一份的后果是
     * <b>静默</b>的：一处改了、另一处没改，气在管网里走到某一格就<b>凭空消失</b>
     * 或把非气体（冷却液 / 硫酸铜溶液 / 水）收进气管。
     * <p>⇒ 口径住这里；调用方只调它（{@code GasPipeBlockEntity#isOneOfOurGases}
     * 现在是本方法的薄委托）。
     * <p>🔴 挡掉别的流体是刻意的：气体管网只服务气体线，不然它会变成「什么都收」的
     * 垃圾桶，也会把非气体改写成 {@code mixed_gas}。
     *
     * @param stack 任意流体栈（可为 {@code null}）
     * @return 能不能进我们的气体管网
     */
    public static boolean isOneOfOurGases(FluidStack stack) {
        if (stack == null || stack.isEmpty()) {
            return false;
        }
        // 2026-12-27 第 5 期：退役旋转填料床后，「哪些算我们的气」统一读
        // GasSpeciesRegistry（物种唯一名单）+ mixed_gas 容器 + 带成分组件的混合气。
        String fluidId = BuiltInRegistries.FLUID.getKey(stack.getFluid()).toString();
        // GasSpeciesRegistry 是物种唯一名单 ⇒ 凡注册物种都算本工程的气。
        if (GasSpeciesRegistry.isKnown(fluidId)) {
            return true;
        }
        // 混合气容器（成分挂在组件上；即使暂时没有成分，mixed_gas 本身也是我们的气）。
        if (GasSpeciesRegistry.MIXED_GAS_ID.equals(fluidId)) {
            return true;
        }
        // 带成分组件的混合气（成分才是它的真身）。
        return !compositionOf(stack).isEmpty();
    }

    /**
     * <b>{@link #GAS_COMPOSITION} 的解析结果缓存</b>。
     *
     * <p>🔴 为什么要缓存：{@code DeferredHolder.get()} <b>每次调用都做一次注册表查找</b>
     * （它不缓存值），而 {@link #tintColorFor(FluidStack)} 在<b>渲染路径</b>上、
     * 每一帧每一份被画的混合气都会走到这里 ⇒ 别每帧做注册表查找。
     * <p>🔸 只写一次、读取无锁（值是同一个对象；最坏情况并发初次解析两次，无害）。
     */
    private static volatile DataComponentType<GasComposition> cachedGasComponentType;

    /** @return 解析好的成分表组件类型（首次调用时解析并缓存） */
    private static DataComponentType<GasComposition> gasComponentType() {
        DataComponentType<GasComposition> type = cachedGasComponentType;
        if (type == null) {
            type = GAS_COMPOSITION.get();
            cachedGasComponentType = type;
        }
        return type;
    }

    /**
     * 把一个成分表挂到 {@code stack} 上并返回它（{@code stack} 原对象，便于链式）。
     *
     * @param stack       目标流体栈
     * @param composition 成分表；{@link GasComposition#EMPTY} 时不挂
     * @return 同一个 {@code stack}
     */
    public static FluidStack withComposition(FluidStack stack, GasComposition composition) {
        if (!composition.isEmpty()) {
            stack.set(gasComponentType(), composition);
        }
        return stack;
    }

    /**
     * <b>{@code unit_operations:gas_composition} —— 混合气的成分表</b>（千分比）。
     *
     * <p>🔴 {@code persistent} 不写 ⇒ 存档一读成分就没了；
     * {@code networkSynchronized} 不写 ⇒ <b>客户端永远拿不到成分</b> ⇒
     * {@link #tintColorFor(FluidStack)} 恒返回白、护目镜成分明细恒为空。
     * 两条缺一不可。
     */
    public static final DeferredHolder<DataComponentType<?>, DataComponentType<GasComposition>> GAS_COMPOSITION =
            DATA_COMPONENTS.registerComponentType("gas_composition",
                    b -> b.persistent(GasComposition.CODEC)
                            .networkSynchronized(GasComposition.STREAM_CODEC));

    /**
     * <b>混合气的成分表</b> —— 「里面有什么气、各占多少」的唯一载体，挂在
     * {@link FluidStack} 的数据组件上。
     *
     * <h2>🔴 单位是千分比（permille），和恒为 {@value #TOTAL_PERMILLE}</h2>
     * 不存 mB 的理由见 {@link ModFluids#MIXED_GAS} 的 javadoc（部分抽取会失真）。
     * 要 mB 现算：{@link #mbOf(ResourceLocation, int)}。
     *
     * <h2>🔴 不可变</h2>
     * 数据组件按约定必须是不可变值（共享、可能被缓存）⇒ 紧凑构造器里
     * {@code Map.copyOf}（顺带拒绝 null 键值）。
     *
     * @param permille 各气 id → 千分比份额（整数；不变量：和 == 1000，除非空表）
     */
    public record GasComposition(Map<ResourceLocation, Integer> permille) {

        /** 空成分（没有成分表时的返回值，恒非 null）。 */
        public static final GasComposition EMPTY = new GasComposition(Map.of());

        /** 千分比的分母。 */
        public static final int TOTAL_PERMILLE = 1000;

        /** 落盘 / 网络前先把 map 类型固定下来（泛型推断用，别删）。 */
        private static final StreamCodec<RegistryFriendlyByteBuf, Map<ResourceLocation, Integer>> MAP_STREAM =
                ByteBufCodecs.map(HashMap::new, ResourceLocation.STREAM_CODEC, ByteBufCodecs.VAR_INT);

        /** JSON / NBT 编解码（存档用）。 */
        public static final Codec<GasComposition> CODEC =
                Codec.unboundedMap(ResourceLocation.CODEC, Codec.INT)
                        .xmap(GasComposition::new, GasComposition::permille);

        /** 网络同步编解码（客户端 tint / 护目镜要用，漏了它客户端恒为空白）。 */
        public static final StreamCodec<RegistryFriendlyByteBuf, GasComposition> STREAM_CODEC =
                MAP_STREAM.map(GasComposition::new, GasComposition::permille);

        /** 🔴 紧凑构造器：拷成不可变（数据组件不许可变）。 */
        public GasComposition {
            permille = Map.copyOf(permille);
        }

        /** @return 是否一种气都没有 */
        public boolean isEmpty() {
            return permille.isEmpty();
        }

        /** @return 成分里的全部气 id（顺序不保证） */
        public Set<ResourceLocation> gases() {
            return permille.keySet();
        }

        /**
         * 某种气在成分里的千分比份额。
         *
         * @param gas 气 id
         * @return 千分比（不在成分里 ⇒ 0）
         */
        public int permilleOf(ResourceLocation gas) {
            return permille.getOrDefault(gas, 0);
        }

        /**
         * 某种气在一个总量为 {@code totalAmount} mB 的栈里占多少 mB（向下取整）。
         *
         * @param gas         气 id
         * @param totalAmount 整个栈的 mB 数
         * @return 该气的 mB 数
         */
        public int mbOf(ResourceLocation gas, int totalAmount) {
            return (int) ((long) totalAmount * permilleOf(gas) / TOTAL_PERMILLE);
        }

        /**
         * 由「各气一次循环的产出量（mB）」归一成千分比。
         *
         * <p>🔴 <b>最大余数法</b>：先取整、再把差出来的份额按余数从大到小补，
         * 保证和<b>恰好</b> 1000（否则 1:2 这种会得到 667+333=1000 或 666+333=999，
         * 后者会让 goggles 各气相加少 1 mB）。
         *
         * @param amounts 各气 id → mB 产出量
         * @return 归一后的成分表；全零 / 空 ⇒ {@link #EMPTY}
         */
        public static GasComposition fromAmounts(Map<ResourceLocation, Integer> amounts) {
            long total = 0;
            for (int v : amounts.values()) {
                total += v;
            }
            if (total <= 0) {
                return EMPTY;
            }
            Map<ResourceLocation, Integer> out = new HashMap<>();
            List<Map.Entry<ResourceLocation, Integer>> byRemainder = new ArrayList<>();
            int assigned = 0;
            for (Map.Entry<ResourceLocation, Integer> e : amounts.entrySet()) {
                long exact = (long) e.getValue() * TOTAL_PERMILLE;
                int base = (int) (exact / total);
                out.put(e.getKey(), base);
                byRemainder.add(Map.entry(e.getKey(), (int) (exact % total)));
                assigned += base;
            }
            byRemainder.sort((a, b) -> Integer.compare(b.getValue(), a.getValue()));
            for (int i = 0; assigned < TOTAL_PERMILLE && !byRemainder.isEmpty(); i++) {
                ResourceLocation gas = byRemainder.get(i % byRemainder.size()).getKey();
                out.merge(gas, 1, Integer::sum);
                assigned++;
            }
            return new GasComposition(out);
        }
    }

    /**
     * <b>一种流体的两张贴图</b> —— 纯数据、零客户端 import。
     *
     * <h2>🔴 路径是推出来的，不是另写一份</h2>
     * {@code unit_operations:<注册名>} ⇒ {@code unit_operations:block/<注册名>_still} 与 {@code _flow}。
     * <p>⚠️ 返回的是 {@code ResourceLocation} 引用，<b>没有 {@code textures/} 也没有 {@code .png}</b>
     * —— 多写一段就是「找不到 sprite」。
     *
     * @param still   静止贴图的引用
     * @param flowing 流动贴图的引用
     */
    public record FluidTexture(ResourceLocation still, ResourceLocation flowing) {

        /**
         * 按 {@code FluidType} 的注册名推出两张贴图。
         *
         * @param type 流体类型登记项
         * @return 该流体的贴图引用对
         */
        public static FluidTexture of(DeferredHolder<FluidType, FluidType> type) {
            String path = type.getId().getPath();
            return new FluidTexture(
                    ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "block/" + path + "_still"),
                    ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "block/" + path + "_flow"));
        }
    }

    /**
     * {@code coolant} 的流体属性。
     *
     * <p>🔴 写成<b>方法</b>而不是 {@code static final} 字段：字段会被上面几行
     * {@code register(...)} 的 lambda 引用，而「静态初始化器里引用<b>后面</b>声明的字段」
     * 是 javac 的非法前向引用。方法调用不受那条规则约束。
     * <p>⚠️ 每次调用新建一份 Properties：{@code Source} 与 {@code Flowing} 各拿一份。
     *
     * <p>🔴 {@code .bucket(ModItems.COOLANT_BUCKET)} —— 让冷却液能装能倒
     * （{@code BucketItem} 那条"空桶右键取液"的路依赖的正是它）。
     * 传的是 {@code DeferredItem} 本体（它 implements {@code Supplier}），求值是懒的，
     * 所以注册顺序在这里不构成风险。
     */
    private static BaseFlowingFluid.Properties propsCOOLANT() {
        return new BaseFlowingFluid.Properties(COOLANT_TYPE, COOLANT, COOLANT_FLOWING)
                .block(COOLANT_BLOCK).bucket(ModItems.COOLANT_BUCKET)
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    /**
     * {@code copper_sulfate_solution} 的流体属性。
     *
     * <p>🔴 与 {@link #propsCOOLANT()} 一样写成<b>方法</b>（理由见其 javadoc：
     * 避免静态初始化器里的非法前向引用）。{@code Source} 与 {@code Flowing} 各拿一份。
     * <p>🔴 2026-10-03 电解精炼本轮<b>补上 {@code .bucket(ModItems.COPPER_SULFATE_BUCKET)}</b>：
     * 没有它玩家无法用桶把电解液灌进电解池，整套流程就测不了。
     * 传的是 {@code DeferredItem} 本体（懒求值），注册顺序不构成风险。
     */
    private static BaseFlowingFluid.Properties propsCOPPER_SULFATE() {
        return new BaseFlowingFluid.Properties(COPPER_SULFATE_TYPE, COPPER_SULFATE, COPPER_SULFATE_FLOWING)
                .block(COPPER_SULFATE_BLOCK).bucket(ModItems.COPPER_SULFATE_BUCKET)
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    /**
     * {@code sodium_chloride_solution} 的流体属性（照 {@link #propsCOOLANT()}：写成方法
     * 避开静态前向引用；{@code .bucket(...)} 让氯化钠溶液能装能倒）。
     */
    private static BaseFlowingFluid.Properties propsSODIUM_CHLORIDE_SOLUTION() {
        return new BaseFlowingFluid.Properties(SODIUM_CHLORIDE_SOLUTION_TYPE, SODIUM_CHLORIDE_SOLUTION, SODIUM_CHLORIDE_SOLUTION_FLOWING)
                .block(SODIUM_CHLORIDE_SOLUTION_BLOCK).bucket(ModItems.SODIUM_CHLORIDE_SOLUTION_BUCKET)
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    /**
     * {@code sodium_hydroxide_solution} 的流体属性（口径逐字同
     * {@link #propsSODIUM_CHLORIDE_SOLUTION()}：写成方法避开静态前向引用；
     * {@code .bucket(...)} 让氢氧化钠溶液能装能倒 —— 它是溶液不是气体，有桶）。
     */
    private static BaseFlowingFluid.Properties propsSODIUM_HYDROXIDE_SOLUTION() {
        return new BaseFlowingFluid.Properties(SODIUM_HYDROXIDE_SOLUTION_TYPE, SODIUM_HYDROXIDE_SOLUTION, SODIUM_HYDROXIDE_SOLUTION_FLOWING)
                .block(SODIUM_HYDROXIDE_SOLUTION_BLOCK).bucket(ModItems.SODIUM_HYDROXIDE_SOLUTION_BUCKET)
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    // ── 2026-11-22 · 30-A：3 酸液（有 block + bucket，写法同上面的溶液）──────

    /** {@code sulfuric_acid} 的流体属性（酸液：接 {@code .block(...)} + {@code .bucket(...)}）。 */
    private static BaseFlowingFluid.Properties propsSULFURIC_ACID() {
        return new BaseFlowingFluid.Properties(SULFURIC_ACID_TYPE, SULFURIC_ACID, SULFURIC_ACID_FLOWING)
                .block(SULFURIC_ACID_BLOCK).bucket(ModItems.SULFURIC_ACID_BUCKET)
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    /** {@code hydrofluoric_acid} 的流体属性（酸液：接 {@code .block(...)} + {@code .bucket(...)}）。 */
    private static BaseFlowingFluid.Properties propsHYDROFLUORIC_ACID() {
        return new BaseFlowingFluid.Properties(HYDROFLUORIC_ACID_TYPE, HYDROFLUORIC_ACID, HYDROFLUORIC_ACID_FLOWING)
                .block(HYDROFLUORIC_ACID_BLOCK).bucket(ModItems.HYDROFLUORIC_ACID_BUCKET)
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    /** {@code phosphoric_acid} 的流体属性（酸液：接 {@code .block(...)} + {@code .bucket(...)}）。 */
    private static BaseFlowingFluid.Properties propsPHOSPHORIC_ACID() {
        return new BaseFlowingFluid.Properties(PHOSPHORIC_ACID_TYPE, PHOSPHORIC_ACID, PHOSPHORIC_ACID_FLOWING)
                .block(PHOSPHORIC_ACID_BLOCK).bucket(ModItems.PHOSPHORIC_ACID_BUCKET)
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    // ── 2026-11-23 · 稀土 3a-1：浆料 / 滤液（有 block + bucket）───────────

    /** {@code rare_earth_leachate} 的流体属性（溶液：接 {@code .block(...)} + {@code .bucket(...)}）。 */
    private static BaseFlowingFluid.Properties propsRARE_EARTH_LEACHATE() {
        return new BaseFlowingFluid.Properties(RARE_EARTH_LEACHATE_TYPE, RARE_EARTH_LEACHATE,
                RARE_EARTH_LEACHATE_FLOWING)
                .block(RARE_EARTH_LEACHATE_BLOCK).bucket(ModItems.RARE_EARTH_LEACHATE_BUCKET)
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    /** {@code rare_earth_filtrate} 的流体属性（溶液：接 {@code .block(...)} + {@code .bucket(...)}）。 */
    private static BaseFlowingFluid.Properties propsRARE_EARTH_FILTRATE() {
        return new BaseFlowingFluid.Properties(RARE_EARTH_FILTRATE_TYPE, RARE_EARTH_FILTRATE,
                RARE_EARTH_FILTRATE_FLOWING)
                .block(RARE_EARTH_FILTRATE_BLOCK).bucket(ModItems.RARE_EARTH_FILTRATE_BUCKET)
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    /** {@code rare_earth_purified} 的流体属性（溶液：接 {@code .block(...)} + {@code .bucket(...)}）。 */
    private static BaseFlowingFluid.Properties propsRARE_EARTH_PURIFIED() {
        return new BaseFlowingFluid.Properties(RARE_EARTH_PURIFIED_TYPE, RARE_EARTH_PURIFIED,
                RARE_EARTH_PURIFIED_FLOWING)
                .block(RARE_EARTH_PURIFIED_BLOCK).bucket(ModItems.RARE_EARTH_PURIFIED_BUCKET)
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    /** {@code molten_salt} 的流体属性（溶液：接 {@code .block(...)} + {@code .bucket(...)}）。 */
    private static BaseFlowingFluid.Properties propsMOLTEN_SALT() {
        return new BaseFlowingFluid.Properties(MOLTEN_SALT_TYPE, MOLTEN_SALT,
                MOLTEN_SALT_FLOWING)
                .block(MOLTEN_SALT_BLOCK).bucket(ModItems.MOLTEN_SALT_BUCKET)
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    // ── 2026-11-22 · 30-A：2 含硫气体（不接 block / bucket —— 开口端消散）──

    // ── 2026-12-26 · 气体线第一批：氮 / 氩 / 二氧化碳 / 氨（不接 block / bucket）──

    /** {@code nitrogen} 的流体属性（气体：不接 {@code .block(...)} / {@code .bucket(...)}）。 */
    private static BaseFlowingFluid.Properties propsNITROGEN() {
        return new BaseFlowingFluid.Properties(NITROGEN_TYPE, NITROGEN, NITROGEN_FLOWING)
                // 🔴 气体不接 .block(...)：开口端消散，见 propsCHLORINE() 与类末那一节。
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    /** {@code argon} 的流体属性（气体：不接 {@code .block(...)} / {@code .bucket(...)}）。 */
    private static BaseFlowingFluid.Properties propsARGON() {
        return new BaseFlowingFluid.Properties(ARGON_TYPE, ARGON, ARGON_FLOWING)
                // 🔴 气体不接 .block(...)：开口端消散，见 propsCHLORINE() 与类末那一节。
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    /** {@code carbon_dioxide} 的流体属性（气体：不接 {@code .block(...)} / {@code .bucket(...)}）。 */
    private static BaseFlowingFluid.Properties propsCARBON_DIOXIDE() {
        return new BaseFlowingFluid.Properties(CARBON_DIOXIDE_TYPE, CARBON_DIOXIDE, CARBON_DIOXIDE_FLOWING)
                // 🔴 气体不接 .block(...)：开口端消散，见 propsCHLORINE() 与类末那一节。
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    /** {@code ammonia} 的流体属性（气体：不接 {@code .block(...)} / {@code .bucket(...)}）。 */
    private static BaseFlowingFluid.Properties propsAMMONIA() {
        return new BaseFlowingFluid.Properties(AMMONIA_TYPE, AMMONIA, AMMONIA_FLOWING)
                // 🔴 气体不接 .block(...)：开口端消散，见 propsCHLORINE() 与类末那一节。
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    // ── 2026-12-26 · 气体线第二批：9 种新气体（不接 block / bucket）──

    /** {@code carbon_monoxide} 的流体属性（气体：不接 {@code .block(...)} / {@code .bucket(...)}）。 */
    private static BaseFlowingFluid.Properties propsCARBON_MONOXIDE() {
        return new BaseFlowingFluid.Properties(CARBON_MONOXIDE_TYPE, CARBON_MONOXIDE, CARBON_MONOXIDE_FLOWING)
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    /** {@code steam} 的流体属性（气体：不接 {@code .block(...)} / {@code .bucket(...)}）。 */
    private static BaseFlowingFluid.Properties propsSTEAM() {
        return new BaseFlowingFluid.Properties(STEAM_TYPE, STEAM, STEAM_FLOWING)
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    /** {@code nitric_oxide} 的流体属性（气体：不接 {@code .block(...)} / {@code .bucket(...)}）。 */
    private static BaseFlowingFluid.Properties propsNITRIC_OXIDE() {
        return new BaseFlowingFluid.Properties(NITRIC_OXIDE_TYPE, NITRIC_OXIDE, NITRIC_OXIDE_FLOWING)
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    /** {@code nitrogen_dioxide} 的流体属性（气体：不接 {@code .block(...)} / {@code .bucket(...)}）。 */
    private static BaseFlowingFluid.Properties propsNITROGEN_DIOXIDE() {
        return new BaseFlowingFluid.Properties(NITROGEN_DIOXIDE_TYPE, NITROGEN_DIOXIDE, NITROGEN_DIOXIDE_FLOWING)
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    /** {@code hydrogen_chloride} 的流体属性（气体：不接 {@code .block(...)} / {@code .bucket(...)}）。 */
    private static BaseFlowingFluid.Properties propsHYDROGEN_CHLORIDE() {
        return new BaseFlowingFluid.Properties(HYDROGEN_CHLORIDE_TYPE, HYDROGEN_CHLORIDE, HYDROGEN_CHLORIDE_FLOWING)
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    /** {@code trichlorosilane} 的流体属性（气体：不接 {@code .block(...)} / {@code .bucket(...)}）。 */
    private static BaseFlowingFluid.Properties propsTRICHLOROSILANE() {
        return new BaseFlowingFluid.Properties(TRICHLOROSILANE_TYPE, TRICHLOROSILANE, TRICHLOROSILANE_FLOWING)
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    /** {@code silane} 的流体属性（气体：不接 {@code .block(...)} / {@code .bucket(...)}）。 */
    private static BaseFlowingFluid.Properties propsSILANE() {
        return new BaseFlowingFluid.Properties(SILANE_TYPE, SILANE, SILANE_FLOWING)
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    /** {@code ozone} 的流体属性（气体：不接 {@code .block(...)} / {@code .bucket(...)}）。 */
    private static BaseFlowingFluid.Properties propsOZONE() {
        return new BaseFlowingFluid.Properties(OZONE_TYPE, OZONE, OZONE_FLOWING)
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    /** {@code hydrogen_sulfide} 的流体属性（气体：不接 {@code .block(...)} / {@code .bucket(...)}）。 */
    private static BaseFlowingFluid.Properties propsHYDROGEN_SULFIDE() {
        return new BaseFlowingFluid.Properties(HYDROGEN_SULFIDE_TYPE, HYDROGEN_SULFIDE, HYDROGEN_SULFIDE_FLOWING)
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    // ── 2026-12-26 · 气体线第二批：硝酸液体（有 block + bucket，照既有酸液）──

    /** {@code nitric_acid} 的流体属性（酸液：接 {@code .block(...)} + {@code .bucket(...)}）。 */
    private static BaseFlowingFluid.Properties propsNITRIC_ACID() {
        return new BaseFlowingFluid.Properties(NITRIC_ACID_TYPE, NITRIC_ACID, NITRIC_ACID_FLOWING)
                .block(NITRIC_ACID_BLOCK).bucket(ModItems.NITRIC_ACID_BUCKET)
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    // ── 2026-12-28 · 终局材料与奇观 P1：5 只新液体（有 block + bucket）──

    /** {@code liquid_netherite} 的流体属性（液体：接 {@code .block(...)} + {@code .bucket(...)}）。 */
    private static BaseFlowingFluid.Properties propsLIQUID_NETHERITE() {
        return new BaseFlowingFluid.Properties(LIQUID_NETHERITE_TYPE, LIQUID_NETHERITE, LIQUID_NETHERITE_FLOWING)
                .block(LIQUID_NETHERITE_BLOCK).bucket(ModEndgameItems.LIQUID_NETHERITE_BUCKET)
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    /** {@code bionic_dragon_breath} 的流体属性（液体：接 {@code .block(...)} + {@code .bucket(...)}）。 */
    private static BaseFlowingFluid.Properties propsBIONIC_DRAGON_BREATH() {
        return new BaseFlowingFluid.Properties(BIONIC_DRAGON_BREATH_TYPE, BIONIC_DRAGON_BREATH,
                BIONIC_DRAGON_BREATH_FLOWING)
                .block(BIONIC_DRAGON_BREATH_BLOCK).bucket(ModEndgameItems.BIONIC_DRAGON_BREATH_BUCKET)
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    /** {@code void_star_distillate} 的流体属性（液体：接 {@code .block(...)} + {@code .bucket(...)}）。 */
    private static BaseFlowingFluid.Properties propsVOID_STAR_DISTILLATE() {
        return new BaseFlowingFluid.Properties(VOID_STAR_DISTILLATE_TYPE, VOID_STAR_DISTILLATE,
                VOID_STAR_DISTILLATE_FLOWING)
                .block(VOID_STAR_DISTILLATE_BLOCK).bucket(ModEndgameItems.VOID_STAR_DISTILLATE_BUCKET)
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    /** {@code void_breath_distillate} 的流体属性（液体：接 {@code .block(...)} + {@code .bucket(...)}）。 */
    private static BaseFlowingFluid.Properties propsVOID_BREATH_DISTILLATE() {
        return new BaseFlowingFluid.Properties(VOID_BREATH_DISTILLATE_TYPE, VOID_BREATH_DISTILLATE,
                VOID_BREATH_DISTILLATE_FLOWING)
                .block(VOID_BREATH_DISTILLATE_BLOCK).bucket(ModEndgameItems.VOID_BREATH_DISTILLATE_BUCKET)
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    /** {@code void_residue} 的流体属性（液体：接 {@code .block(...)} + {@code .bucket(...)}）。 */
    private static BaseFlowingFluid.Properties propsVOID_RESIDUE() {
        return new BaseFlowingFluid.Properties(VOID_RESIDUE_TYPE, VOID_RESIDUE,
                VOID_RESIDUE_FLOWING)
                .block(VOID_RESIDUE_BLOCK).bucket(ModEndgameItems.VOID_RESIDUE_BUCKET)
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    // ── 2026-12-29 · 储能电池终稿：3 只新液体（有 block + bucket；钠/锂双电解液已并成通用电解液）──
    // 🔴 .bucket(...) 必须接（漏了 = 桶拾取先抹方块不给桶，见 memory mc-fluid-bucket-pickup）；
    //    传 DeferredItem 本身（Supplier，懒求值）而不是 .get()。

    /** {@code lithium_sulfate_solution} 的流体属性（溶液：接 {@code .block(...)} + {@code .bucket(...)}）。 */
    private static BaseFlowingFluid.Properties propsLITHIUM_SULFATE_SOLUTION() {
        return new BaseFlowingFluid.Properties(LITHIUM_SULFATE_SOLUTION_TYPE, LITHIUM_SULFATE_SOLUTION,
                LITHIUM_SULFATE_SOLUTION_FLOWING)
                .block(LITHIUM_SULFATE_SOLUTION_BLOCK).bucket(ModBatteryMaterials.LITHIUM_SULFATE_SOLUTION_BUCKET)
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    /** {@code dimethyl_carbonate} 的流体属性（溶液：接 {@code .block(...)} + {@code .bucket(...)}）。 */
    private static BaseFlowingFluid.Properties propsDIMETHYL_CARBONATE() {
        return new BaseFlowingFluid.Properties(DIMETHYL_CARBONATE_TYPE, DIMETHYL_CARBONATE,
                DIMETHYL_CARBONATE_FLOWING)
                .block(DIMETHYL_CARBONATE_BLOCK).bucket(ModBatteryMaterials.DIMETHYL_CARBONATE_BUCKET)
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    /** {@code battery_electrolyte} 的流体属性（溶液：接 {@code .block(...)} + {@code .bucket(...)}）。 */
    private static BaseFlowingFluid.Properties propsBATTERY_ELECTROLYTE() {
        return new BaseFlowingFluid.Properties(BATTERY_ELECTROLYTE_TYPE, BATTERY_ELECTROLYTE,
                BATTERY_ELECTROLYTE_FLOWING)
                .block(BATTERY_ELECTROLYTE_BLOCK).bucket(ModBatteryMaterials.BATTERY_ELECTROLYTE_BUCKET)
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    /** {@code sulfur_dioxide} 的流体属性（气体：不接 {@code .block(...)} / {@code .bucket(...)}）。 */
    private static BaseFlowingFluid.Properties propsSULFUR_DIOXIDE() {
        return new BaseFlowingFluid.Properties(SULFUR_DIOXIDE_TYPE, SULFUR_DIOXIDE, SULFUR_DIOXIDE_FLOWING)
                // 🔴 气体不接 .block(...)：开口端消散，见 propsCHLORINE() 与类末那一节。
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    /** {@code sulfur_trioxide} 的流体属性（气体：不接 {@code .block(...)} / {@code .bucket(...)}）。 */
    private static BaseFlowingFluid.Properties propsSULFUR_TRIOXIDE() {
        return new BaseFlowingFluid.Properties(SULFUR_TRIOXIDE_TYPE, SULFUR_TRIOXIDE, SULFUR_TRIOXIDE_FLOWING)
                // 🔴 气体不接 .block(...)：开口端消散，见 propsCHLORINE() 与类末那一节。
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    /** {@code chlorine} 的流体属性（口径同 {@link #propsSODIUM_CHLORIDE_SOLUTION()}；
     *  🔸 气体不做桶，故<b>不接</b> {@code .bucket(...)}）。 */
    private static BaseFlowingFluid.Properties propsCHLORINE() {
        return new BaseFlowingFluid.Properties(CHLORINE_TYPE, CHLORINE, CHLORINE_FLOWING)
                // 🔴 2026-10-03 氯碱线本轮：气体<b>不接</b> {@code .block(...)} —— 见类末
                //    「开口端放空」那一节的完整推理。这一行就是「管道开口端消散」的落点：
                //    没有方块态 ⇒ Create 的 OpenEndedPipe 吸收而非铺方块；装置（罐）不受影响。
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    /** {@code hydrogen} 的流体属性（口径同 {@link #propsSODIUM_CHLORIDE_SOLUTION()}；
     *  🔸 气体不做桶，故<b>不接</b> {@code .bucket(...)}）。 */
    private static BaseFlowingFluid.Properties propsHYDROGEN() {
        return new BaseFlowingFluid.Properties(HYDROGEN_TYPE, HYDROGEN, HYDROGEN_FLOWING)
                // 🔴 气体不接 .block(...)：开口端消散，见 propsCHLORINE() 与类末那一节。
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    /** {@code oxygen} 的流体属性（口径同 {@link #propsCHLORINE()}；
     *  🔸 气体不做桶，故<b>不接</b> {@code .bucket(...)}）。 */
    private static BaseFlowingFluid.Properties propsOXYGEN() {
        return new BaseFlowingFluid.Properties(OXYGEN_TYPE, OXYGEN, OXYGEN_FLOWING)
                // 🔴 气体不接 .block(...)：开口端消散，见 propsCHLORINE() 与类末那一节。
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    /**
     * {@code mixed_gas} 的流体属性（口径逐字同 {@link #propsCHLORINE()}：
     * 气体<b>不接</b> {@code .block(...)} ⇒ 开口端消散；<b>不接</b>
     * {@code .bucket(...)} —— 混合气不做桶）。
     *
     * <p>🔸 成分不在这里 —— 它挂在每个 {@link FluidStack} 的数据组件上
     * （{@link #GAS_COMPOSITION}），与流体属性无关。
     */
    private static BaseFlowingFluid.Properties propsMIXED_GAS() {
        return new BaseFlowingFluid.Properties(MIXED_GAS_TYPE, MIXED_GAS, MIXED_GAS_FLOWING)
                // 🔴 气体不接 .block(...)：开口端消散，见 propsCHLORINE() 与类末那一节。
                .slopeFindDistance(4).levelDecreasePerBlock(1);
    }

    /**
     * 把三条注册线挂到 <b>mod 事件总线</b>上（顺序 = 类型 → 本体 → 方块）。
     * <b>由 {@code UnitOperations} 构造调用一次。</b>
     *
     * @param modBus mod 事件总线（<b>不是</b> {@code NeoForge.EVENT_BUS}）
     */
    public static void register(IEventBus modBus) {
        FLUID_TYPES.register(modBus);
        FLUIDS.register(modBus);
        FLUID_BLOCKS.register(modBus);
        // 🔴 混合气成分表的数据组件 —— 漏了它 GAS_COMPOSITION.get() 抛未绑定，
        //    且客户端拿不到成分（tint 恒白、护目镜成分恒空）。
        DATA_COMPONENTS.register(modBus);
    }
}

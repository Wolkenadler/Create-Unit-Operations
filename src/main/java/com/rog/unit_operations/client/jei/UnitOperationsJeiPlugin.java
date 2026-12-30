/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client.jei;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.StationKind;
import com.rog.unit_operations.bootstrap.ModDataComponents;
import com.rog.unit_operations.bootstrap.ModGasMachines;
import com.rog.unit_operations.bootstrap.ModItems;
import com.rog.unit_operations.bootstrap.ModLowGrade;
import com.rog.unit_operations.bootstrap.ModOres;
import com.rog.unit_operations.bootstrap.ModRefinedOres;
import com.rog.unit_operations.bootstrap.ModMachineConsoles;
import com.rog.unit_operations.bootstrap.ModComputerBlocks;
import com.rog.unit_operations.bootstrap.ModMinicomputerBlocks;
import com.rog.unit_operations.bootstrap.ModPoolItems;
import com.rog.unit_operations.bootstrap.ModProcessStations;
import com.rog.unit_operations.bootstrap.ModResearchDesk;
import com.rog.unit_operations.bootstrap.ModEarlyGame;
import com.rog.unit_operations.bootstrap.ModTransistorBlocks;
import com.rog.unit_operations.bootstrap.ModFuelCellPlant;
import com.rog.unit_operations.bootstrap.ModSolarPvPlant;
import com.rog.unit_operations.bootstrap.ModThermalPower;
import com.rog.unit_operations.fluid.ModFluids;
import com.rog.unit_operations.recipe.ElectrolysisGasRecipe;
import com.rog.unit_operations.recipe.ElectrolysisRefiningRecipe;
import com.rog.unit_operations.recipe.LithographyExposureRecipe;
import com.rog.unit_operations.recipe.ModRecipes;

import mezz.jei.api.IModPlugin;
import mezz.jei.api.JeiPlugin;
import mezz.jei.api.constants.RecipeTypes;
import mezz.jei.api.helpers.IGuiHelper;
import mezz.jei.api.ingredients.subtypes.ISubtypeInterpreter;
import mezz.jei.api.ingredients.subtypes.UidContext;
import mezz.jei.api.neoforge.NeoForgeTypes;
import mezz.jei.api.recipe.category.extensions.IRecipeCategoryDecorator;
import mezz.jei.api.registration.IAdvancedRegistration;
import mezz.jei.api.registration.IIngredientAliasRegistration;
import mezz.jei.api.registration.IRecipeCatalystRegistration;
import mezz.jei.api.registration.IRecipeCategoryRegistration;
import mezz.jei.api.registration.IRecipeRegistration;
import mezz.jei.api.registration.ISubtypeRegistration;

import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.crafting.Recipe;
import net.minecraft.world.item.crafting.RecipeHolder;
import net.minecraft.world.item.crafting.RecipeInput;
import net.minecraft.world.item.crafting.RecipeType;

import net.neoforged.neoforge.fluids.FluidStack;
import net.neoforged.neoforge.fluids.SimpleFluidContent;

/**
 * <b>本模组的 JEI 插件</b> —— 挂上本模组<b>玩家可见的四张</b>配方分类。
 *
 * <h2>🔴 4 张分类 = 4 个玩家可见的 {@code RecipeType}</h2>
 * <ul>
 *   <li>{@code unit_operations:electrolysis_refining} —— 铜电解精炼（数据包里 1 条）；</li>
 *   <li>{@code unit_operations:electrolysis_gas} —— 电解产气：氯碱 / 电解水（2 条）；</li>
 *   <li>{@code unit_operations:lithography_exposure} —— 光刻曝光（4 档，4 条）；</li>
 *   <li>{@code unit_operations:process_station} —— 19 个通用工位（已实装，62 条工艺配方）。</li>
 * </ul>
 * 🔴 退役的 {@code unit_operations:filter_press} 类型仍登记（供 deprecated 机器代码编译），
 * 但<b>没有 recipe JSON、没有 JEI 分类</b>，玩家看不到。稀土 3a 务实版的压滤配方
 * 是 Create 的 {@code create:compacting}，出现在 Create 自己的 JEI 类别里。
 * <p>🔴 <b>分离器没有 JSON 配方</b>（按成分拆气是机械过程，见
 * {@code block/GasSeparation}），所以<b>它没有、也不该有</b> JEI 分类 ——
 * 硬造一条「配方」只会显示一个玩家实际做不出来的东西。
 * <p>🔴 <b>2026-10-05 用户定案：纯气「从哪来」不必另开分离器类目</b> ——
 * 用户原话「我查电解水和氯碱工业的配方指的是我去查<b>氯气怎么来</b>」，
 * 但紧接着定案「<b>配方产物需要写成「氯气+氢气」，但数据里是一份 mixed_gas</b>」
 * ⇒ 做法是<b>把电解产气页的产物按配方的成分表拆成两种纯气画出来</b>
 * （见 {@link ElectrolysisGasCategory}），<b>纯气因此天然以 OUTPUT 角色进索引</b>，
 * 对氯气 / 氢气 / 氧气按 <b>R</b> 就查到本页。
 * ⇒ 既满足了「查氯气怎么来」，又<b>不动数据</b>（盘上仍是 {@code mixed_gas} 一份），
 * 也<b>不把混合气拉回索引</b>（混合气在这一页根本不出现）。
 *
 * <h2>🔴 JEI 是怎么找到本类的</h2>
 * JEI 在它自己的客户端入口里扫 {@code @JeiPlugin} 注解（不是我们主动注册）。
 * 所以本类<b>不需要</b> {@code @EventBusSubscriber}、也不需要在 mod 主类里挂任何东西。
 * 对应的加载顺序保证写在 {@code neoforge.mods.toml} 的 {@code jei} 依赖里
 * （{@code ordering="AFTER"}，那一行是为此而加的，别删）。
 *
 * <h2>🔴 为什么本类住在 client/jei/ 下</h2>
 * 见 {@code build.gradle} 的 jei 段：整个 mod 只允许 {@code client/} 下的类碰
 * {@code mezz.jei.*}。JEI 缺席时没有任何人来找 {@code @JeiPlugin} ⇒
 * 这些类根本不被加载 ⇒ 本 mod 照常启动、机器照常干活（JEI 是 optional 依赖，
 * 见 {@code neoforge.mods.toml} 的 jei 段）。
 *
 * <h2>🔴 催化剂口径（用户拍板）：点机器看配方，像原版铁砧那样</h2>
 * 每张分类的催化剂 = <b>那台机器的方块物品</b>：
 * <ul>
 *   <li>电解精炼 / 电解产气 ⇒ 电解池（{@code unit_operations:electrolysis_pool}）
 *       —— 两条配方跑在同一只池子上；</li>
 *   <li>光刻曝光 ⇒ 光刻机主机柜（{@code unit_operations:control_panel}）。</li>
 * </ul>
 * 🔸 2026-10-04 追加：<b>气瓶</b>也是电解产气的催化剂（玩家拿到成品的就是它），
 * 见 {@link #registerRecipeCatalysts}（按 U 有效、按 R 无效）。
 * <p>落点就是下面的 {@link #registerRecipeCatalysts}。
 *
 * <h2>🔴 本插件一共干五件事（别再找第六件）</h2>
 * <ol>
 *   <li>{@link #registerCategories} —— 四张分类本体；</li>
 *   <li>{@link #registerRecipes} —— 四类配方 + 三种纯气的「信息」页
 *       （{@link #addFluidInfo}；混合气无信息页，改在工法手册里讲）；</li>
 *   <li>{@link #registerRecipeCatalysts} —— 机器（+ 气瓶）当催化剂；</li>
 *   <li>{@link #registerItemSubtypes} —— 气瓶按内容物拆条目；</li>
 *   <li>{@link #registerIngredientAliases} —— 「氯碱 / 电解水」等中文搜索别名
 *       （含挂在<b>电解池</b>上的过程名，搜到它按 U 即两张产气配方）。</li>
 * </ol>
 * 🔴 后两者都是「让玩家搜得到」的补丁，<b>不改任何配方内容</b>；
 * 也别顺手去注册流体子类型 / 加额外原料（那是另一档，用户没要）。
 */
@JeiPlugin
public final class UnitOperationsJeiPlugin implements IModPlugin {

    /** 插件自身的唯一 id（与分类 id 区分开，JEI 用它去重插件）。 */
    private static final ResourceLocation PLUGIN_UID =
            ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "jei");

    /**
     * 三种<b>纯气</b>的 JEI「信息」页文案键前缀（后缀 {@code .1} / {@code .2} 各一行）。
     * <p>🔸 键住在 lang（{@code jei.unit_operations.info.<气>.<行>}），中英各一份 ——
     * 文案是给玩家看的，不写死在 Java 里。
     * <p>🔴 2026-10-05 用户裁定：「混合气不要查到配方，这个混合气在教程书里写」——
     * 混合气<b>没有</b> JEI 信息页（本处此前那一条 {@code INFO_MIXED_GAS} 已撤），
     * 它的说明改由<b>工法手册</b>讲。
     */
    private static final String INFO_CHLORINE = "jei.unit_operations.info.chlorine";
    private static final String INFO_HYDROGEN = "jei.unit_operations.info.hydrogen";
    private static final String INFO_OXYGEN = "jei.unit_operations.info.oxygen";

    /**
     * <b>原版 / Create 既有矿的 JEI「信息」页</b>（2026-11-22 提纯链）。
     * <p>键格式与纯气一致（{@code jei.unit_operations.info.<矿>.<行>}），中英各一份。
     * <ul>
     *   <li>{@code hematite} —— {@code minecraft:iron_ore}：赤铁矿（Fe₂O₃）；</li>
     *   <li>{@code copper_ore} —— {@code minecraft:copper_ore}：黄铜矿 / 氧化铜；</li>
     *   <li>{@code sphalerite} —— {@code create:zinc_ore}：闪锌矿（ZnS）。</li>
     * </ul>
     * <p>🔴 Create 缺席时不挂锌矿那一页（按注册表查不到 {@code create:zinc_ore}），
     * 其余两页照常。Create 是本模组的硬依赖，正常情况下三页都在。
     */
    private static final String INFO_HEMATITE = "jei.unit_operations.info.hematite";
    private static final String INFO_COPPER_ORE =
            "jei.unit_operations.info.copper_ore";
    private static final String INFO_SPHALERITE =
            "jei.unit_operations.info.sphalerite";

    /**
     * <b>空瓶的子类型串</b>（空串）—— 与「装了气」的瓶子（非空串）必然不同 ⇒
     * 空瓶在 JEI 物品表里自成一条。
     */
    private static final String SUBTYPE_EMPTY = "";

    @Override
    public ResourceLocation getPluginUid() {
        return PLUGIN_UID;
    }

    /** 登记四张分类本体（电解精炼 / 电解产气 / 光刻曝光 / 19 站通用工位；版式同族，见 {@link JeiCategoryGeometry}）。 */
    @Override
    public void registerCategories(IRecipeCategoryRegistration registration) {
        IGuiHelper guiHelper = registration.getJeiHelpers().getGuiHelper();
        registration.addRecipeCategories(
                new ElectrolysisRefiningCategory(guiHelper),
                new ElectrolysisGasCategory(guiHelper),
                new LithographyExposureCategory(guiHelper),
                // 2026-11-21：19 个通用工位（芯片链已实装）共用一张分类。
                new ProcessStationCategory(guiHelper),
                // 2026-11-23 30-C：低品位富集线的分选摇床（独立配方类型）。
                new SortingCategory(guiHelper),
                // 2026-12-26：化学池新配方体系（unit_operations:chemistry_pool）。
                new ChemistryPoolCategory(guiHelper),
                // 2026-12-26 气体机器第一批（unit_operations:machine_recipe）。
                new GasMachineCategory(guiHelper),
                // 2026-12-27：磁场取向压机（unit_operations:magnetic_press，此前有配方无分类）。
                new MagneticPressCategory(guiHelper));
    }

    /**
     * <b>研究门禁提示装饰器</b>（JEI 19.57 {@code IRecipeCategoryDecorator}）：
     * 给本模组 8 张分类 + 原版工作台分类（7 条芯片应用）+ Create 机械合成分类（26 条中控台）
     * 各挂一个 {@link ResearchLockDecorator}；配方归属节点未完成时，配方页底部画一行
     * 「需研究：<节点标题>（前置：…）」。不拦截配方显示（JEI 仍列出全部配方）。
     */
    @Override
    public void registerAdvanced(IAdvancedRegistration registration) {
        addResearchLockDecorator(registration, ElectrolysisRefiningCategory.RECIPE_TYPE);
        addResearchLockDecorator(registration, ElectrolysisGasCategory.RECIPE_TYPE);
        addResearchLockDecorator(registration, LithographyExposureCategory.RECIPE_TYPE);
        addResearchLockDecorator(registration, ProcessStationCategory.RECIPE_TYPE);
        addResearchLockDecorator(registration, SortingCategory.RECIPE_TYPE);
        addResearchLockDecorator(registration, ChemistryPoolCategory.RECIPE_TYPE);
        addResearchLockDecorator(registration, GasMachineCategory.RECIPE_TYPE);
        // 2026-12-27：磁场取向压机（magnetic_press_ndfeb 在研究树 magnetic_press 节点下）。
        addResearchLockDecorator(registration, MagneticPressCategory.RECIPE_TYPE);
        // 原版工作台（7 条芯片应用）。
        addResearchLockDecorator(registration, RecipeTypes.CRAFTING);
        // Create 机械合成分类（26 条中控台）：uid 与 CreateJEI 的 build("mechanical_crafting") 一致。
        addResearchLockDecorator(registration, mezz.jei.api.recipe.RecipeType.createRecipeHolderType(
                ResourceLocation.fromNamespaceAndPath("create", "mechanical_crafting")));
    }

    /** 把同一个装饰器单例挂到某个配方类型上（泛型擦除后在 JEI 里按 RecipeType 精确匹配）。 */
    @SuppressWarnings({"unchecked", "rawtypes"})
    private static void addResearchLockDecorator(IAdvancedRegistration registration,
                                                 mezz.jei.api.recipe.RecipeType<?> type) {
        registration.addRecipeCategoryDecorator((mezz.jei.api.recipe.RecipeType) type,
                (IRecipeCategoryDecorator) ResearchLockDecorator.INSTANCE);
    }

    /**
     * 把「数据包里真实存在的」各类型配方交给 JEI。
     *
     * <p>🔴 不另外抄一份配方内容：直接问客户端当前这一局已经加载的
     * {@link net.minecraft.world.item.crafting.RecipeManager} 要各类型的全部配方
     * （= {@code data/unit_operations/recipe/} 下的工艺 JSON 加载出来的东西）。
     * ⇒ JSON 改了、配方被数据包覆盖了，JEI 里跟着变，不需要两边同步。
     */
    @Override
    public void registerRecipes(IRecipeRegistration registration) {
        registration.addRecipes(ElectrolysisRefiningCategory.RECIPE_TYPE,
                findRecipes(ModRecipes.ELECTROLYSIS_REFINING.get()));
        registration.addRecipes(ElectrolysisGasCategory.RECIPE_TYPE,
                findRecipes(ModRecipes.ELECTROLYSIS_GAS.get()));
        registration.addRecipes(LithographyExposureCategory.RECIPE_TYPE,
                findRecipes(ModRecipes.LITHOGRAPHY_EXPOSURE.get()));
        // 2026-11-21：19 个通用工位的全部工艺配方（已实装，62 条）。
        registration.addRecipes(ProcessStationCategory.RECIPE_TYPE,
                findRecipes(ModRecipes.PROCESS_STATION.get()));
        // 2026-11-23 30-C：分选机配方（低品位富集）。
        registration.addRecipes(SortingCategory.RECIPE_TYPE,
                findRecipes(ModRecipes.SORTING.get()));
        // 2026-12-26：化学池配方（unit_operations:chemistry_pool）。
        registration.addRecipes(ChemistryPoolCategory.RECIPE_TYPE,
                findRecipes(ModRecipes.CHEMISTRY_POOL.get()));
        // 2026-12-26 气体机器第一批：深冷空分塔 / 合成氨塔配方（unit_operations:machine_recipe）。
        registration.addRecipes(GasMachineCategory.RECIPE_TYPE,
                findRecipes(ModRecipes.MACHINE_RECIPE.get()));
        // 2026-12-27：磁场取向压机配方（unit_operations:magnetic_press）。
        registration.addRecipes(MagneticPressCategory.RECIPE_TYPE,
                findRecipes(ModRecipes.MAGNETIC_PRESS.get()));
        // 三种纯气的 JEI「信息」页（不是配方、不是 tooltip，见 addFluidInfo）。
        addFluidInfo(registration);
        // 2026-11-22 三种既有矿的「信息」页（提纯链入口，见 addOreInfo）。
        addOreInfo(registration);
        // 2026-11-23 3c-1：化学反应池复用说明（稀土混合 / 压滤走板框压滤机）。
        addPoolInfo(registration);
        // 2026-12-27：新机器与晶体管计算机的「信息」页（见 addMachineInfo）。
        addMachineInfo(registration);
    }

    /**
     * <b>化学反应池的 JEI 信息页</b> —— 说明化学池跑自己的
     * {@code unit_operations:chemistry_pool} 配方；Create 的 {@code create:mixing}
     * 仍在工作盆 / 搅拌机；稀土浸出液压滤走板框压滤机 filter_press（3×2×3，机器配方 re_filter_press）。
     *
     * <p>挂的是<b>物品</b>（化学池方块物品），不是配方；不改任何配方内容。
     *
     * @param registration 配方登记口
     */
    private static void addPoolInfo(IRecipeRegistration registration) {
        // 2026-12-26 第四代：正式入口是 chemistry_pool_terminal（旧 chemistry_pool 已删除）。
        registration.addIngredientInfo(ModPoolItems.CHEMISTRY_POOL_TERMINAL_ITEM.get(),
                Component.translatable("jei.unit_operations.info.chemistry_pool.1"),
                Component.translatable("jei.unit_operations.info.chemistry_pool.2"));
    }

    /**
     * <b>新机器与晶体管计算机的 JEI「信息」页</b>（2026-12-27 补）—— 挂在物品上
     * （JEI 内置 {@code jei:information} 分类），按 R / U 在物品表里看。
     *
     * <p>覆盖（不重复已有说明：化学池终端走 {@link #addPoolInfo}、三种纯气 / 三种矿走
     * {@link #addFluidInfo} / {@link #addOreInfo}）：
     * <ul>
     *   <li>晶体管计算机 7 方块 + 2 卡（终端 2 行：搭建 / 蓝图 / 端口 / FE / 开终端）；</li>
     *   <li>6 台气体机器中控台；</li>
     *   <li>19 个工位固定中控台（{@link StationKind} 顺序）；</li>
     *   <li>分选摇床 / 磁场取向压机中控台；</li>
     *   <li>电解池终端、光刻机主机柜。</li>
     * </ul>
     * 文案键格式 {@code jei.unit_operations.info.<id>.<行>}，中英各一份。
     */
    private static void addMachineInfo(IRecipeRegistration registration) {
        // 晶体管计算机：7 方块 + 2 卡。
        addInfo(registration, ModTransistorBlocks.TERMINAL_ITEM.get(),
                "transistor_computer_terminal", 2);
        addInfo(registration, ModTransistorBlocks.CPU_ITEM.get(), "transistor_cpu_cabinet", 1);
        addInfo(registration, ModTransistorBlocks.STORAGE_ITEM.get(), "transistor_storage_cabinet", 1);
        addInfo(registration, ModTransistorBlocks.TAPE_ITEM.get(), "transistor_tape_drive", 1);
        addInfo(registration, ModTransistorBlocks.PSU_ITEM.get(), "transistor_psu_cabinet", 1);
        addInfo(registration, ModTransistorBlocks.READER_ITEM.get(), "transistor_card_reader", 1);
        addInfo(registration, ModTransistorBlocks.FAN_ITEM.get(), "transistor_cooling_fan", 1);
        addInfo(registration, ModTransistorBlocks.BLANK_PUNCH_CARD.get(), "blank_punch_card", 1);
        addInfo(registration, ModTransistorBlocks.SPENT_PUNCH_CARD.get(), "spent_punch_card", 1);
        // 2026-12-28 前期生存：木质研究桌 / 淘洗盘 / 青铜锭。
        addInfo(registration, ModResearchDesk.RESEARCH_DESK_ITEM.get(), "research_desk", 2);
        addInfo(registration, ModEarlyGame.GOLD_PAN.get(), "gold_pan", 2);
        addInfo(registration, ModEarlyGame.BRONZE_INGOT.get(), "bronze_ingot", 1);
        // 1980 年代小型机：7 方块（终端 2 行）。
        addInfo(registration, ModMinicomputerBlocks.TERMINAL_ITEM.get(), "minicomputer_terminal", 2);
        addInfo(registration, ModMinicomputerBlocks.PROCESSOR_ITEM.get(), "minicomputer_processor", 1);
        addInfo(registration, ModMinicomputerBlocks.MEMORY_ITEM.get(), "minicomputer_memory", 1);
        addInfo(registration, ModMinicomputerBlocks.TAPE_ITEM.get(), "minicomputer_tape_drive", 1);
        addInfo(registration, ModMinicomputerBlocks.PSU_ITEM.get(), "minicomputer_psu", 1);
        addInfo(registration, ModMinicomputerBlocks.FAN_ITEM.get(), "minicomputer_fan", 1);
        addInfo(registration, ModMinicomputerBlocks.READER_ITEM.get(), "minicomputer_card_reader", 1);
        // 2026-12-28 计算设备新架构 v6：6 柜 + 数据线 / 晶体管 / 保养套件。
        addInfo(registration, ModComputerBlocks.CPU_ITEM.get(), "computer_cabinet_cpu", 1);
        addInfo(registration, ModComputerBlocks.STORAGE_ITEM.get(), "computer_cabinet_storage", 1);
        addInfo(registration, ModComputerBlocks.PSU_ITEM.get(), "computer_cabinet_psu", 1);
        addInfo(registration, ModComputerBlocks.FAN_ITEM.get(), "computer_cabinet_fan", 1);
        addInfo(registration, ModComputerBlocks.TAPE_ITEM.get(), "computer_cabinet_tape", 1);
        addInfo(registration, ModComputerBlocks.READER_ITEM.get(), "computer_card_reader", 1);
        addInfo(registration, ModComputerBlocks.DATA_CONNECTOR_ITEM.get(), "data_connector", 1);
        addInfo(registration, ModComputerBlocks.DATA_CABLE.get(), "data_cable", 1);
        addInfo(registration, ModComputerBlocks.MAINTENANCE_KIT.get(), "maintenance_kit", 1);
        // 6 台气体机器中控台。
        addInfo(registration, ModGasMachines.CRYO_AIR_TOWER_CONSOLE_ITEM.get(), "cryo_air_tower", 1);
        addInfo(registration, ModGasMachines.AMMONIA_SYNTHESIS_TOWER_CONSOLE_ITEM.get(),
                "ammonia_synthesis_tower", 1);
        addInfo(registration, ModGasMachines.STEAM_REFORMER_CONSOLE_ITEM.get(), "steam_reformer", 1);
        addInfo(registration, ModGasMachines.OZONE_GENERATOR_CONSOLE_ITEM.get(), "ozone_generator", 1);
        addInfo(registration, ModGasMachines.CVD_FURNACE_CONSOLE_ITEM.get(), "cvd_furnace", 1);
        addInfo(registration, ModGasMachines.GAS_MIXER_CONSOLE_ITEM.get(), "gas_mixer", 1);
        addInfo(registration, ModGasMachines.ATMOSPHERE_COLLECTOR_CONSOLE_ITEM.get(),
                "atmosphere_collector", 1);
        addInfo(registration, ModGasMachines.BOTTLING_STATION_CONSOLE_ITEM.get(),
                "bottling_station", 1);
        // 5 台冶金缺失机器中控台（2026-12-28）。
        addInfo(registration, ModGasMachines.ROASTING_KILN_CONSOLE_ITEM.get(), "roasting_kiln", 1);
        addInfo(registration, ModGasMachines.MELTING_FURNACE_CONSOLE_ITEM.get(), "melting_furnace", 1);
        addInfo(registration, ModGasMachines.VACUUM_ARC_FURNACE_CONSOLE_ITEM.get(),
                "vacuum_arc_furnace", 1);
        addInfo(registration, ModGasMachines.SINTERING_FURNACE_CONSOLE_ITEM.get(),
                "sintering_furnace", 1);
        addInfo(registration, ModGasMachines.LEACHING_VAT_CONSOLE_ITEM.get(), "leaching_vat", 1);
        addInfo(registration, ModGasMachines.FILTER_PRESS_CONSOLE_ITEM.get(), "filter_press", 1);
        addInfo(registration, ModGasMachines.LATHE_CONSOLE_ITEM.get(), "lathe", 1);
        addInfo(registration, ModGasMachines.MACHINE_TOOL_CONSOLE_ITEM.get(), "machine_tool", 1);
        // 19 个工位固定中控台（键 = StationKind.blockId()）。
        for (StationKind kind : StationKind.values()) {
            addInfo(registration, ModProcessStations.CONSOLE_ITEMS.get(kind).get(),
                    kind.blockId(), 1);
        }
        // 分选摇床 / 磁场取向压机中控台。
        addInfo(registration, ModMachineConsoles.SORTING_CONSOLE_ITEM.get(), "sorting_table", 1);
        addInfo(registration, ModMachineConsoles.MAGNETIC_PRESS_CONSOLE_ITEM.get(),
                "magnetic_press", 1);
        // 两池终端与光刻机主机柜（化学池终端已有独立说明，不重复）。
        addInfo(registration, ModPoolItems.ELECTROLYSIS_POOL_TERMINAL_ITEM.get(),
                "electrolysis_pool", 1);
        addInfo(registration, LithographyExposureCategory.controllerItem(), "lithography", 1);
        // 6 台终局奇观中控台（2026-12-28）。
        addInfo(registration, ModGasMachines.AGGREGATION_FIELD_CONSOLE_ITEM.get(),
                "aggregation_field", 2);
        addInfo(registration, ModGasMachines.MOLECULAR_REASSEMBLER_CONSOLE_ITEM.get(),
                "molecular_reassembler", 2);
        addInfo(registration, ModGasMachines.VOID_DISTILLATION_TOWER_CONSOLE_ITEM.get(),
                "void_distillation_tower", 2);
        addInfo(registration, ModGasMachines.BEDROCK_FOUNDRY_CONSOLE_ITEM.get(),
                "bedrock_foundry", 2);
        addInfo(registration, ModGasMachines.SPATIAL_COMPRESSOR_CONSOLE_ITEM.get(),
                "spatial_compressor", 2);
        addInfo(registration, ModGasMachines.BEDROCK_FORGE_CONSOLE_ITEM.get(),
                "bedrock_forge", 2);
        // 2026-12-29 火力发电机组中控台（烧燃料 + 耗水产 FE，非 machine_recipe 机器）。
        addInfo(registration, ModThermalPower.CONSOLE_ITEM.get(), "thermal_power_unit", 1);
        // 2026-12-29 氢氧燃料电池发电机组中控台（H₂ + O₂ 产 FE + 水，非 machine_recipe 机器）。
        addInfo(registration, ModFuelCellPlant.CONSOLE_ITEM.get(), "fuel_cell_plant", 1);
        // 2026-12-29 太阳能光伏电站中控台（只靠太阳产 FE，非 machine_recipe 机器）。
        addInfo(registration, ModSolarPvPlant.CONSOLE_ITEM.get(), "solar_pv_plant", 1);
    }

    /**
     * 给一个物品挂 {@code lines} 行 JEI 信息页（键：{@code jei.unit_operations.info.<id>.<n>}）。
     *
     * @param registration 配方登记口
     * @param item         目标物品
     * @param id           文案键里的短 id
     * @param lines        行数（从 1 起）
     */
    private static void addInfo(IRecipeRegistration registration, Item item, String id, int lines) {
        Component[] text = new Component[lines];
        for (int i = 0; i < lines; i++) {
            text[i] = Component.translatable("jei.unit_operations.info." + id + "." + (i + 1));
        }
        registration.addIngredientInfo(item, text);
    }

    /**
     * <b>给三种纯气各挂一页 JEI「信息」说明</b>（{@code addIngredientInfo}）——
     * 氯气 / 氢气 / 氧气。
     *
     * <h2>🔴 这一页挂在哪里、是什么、不是什么</h2>
     * 挂的是 {@link NeoForgeTypes#FLUID_STACK} 上的<b>流体栈</b>（不是气瓶物品、
     * 不是物品 tooltip）。在 JEI 原料表里搜到该流体图标，光标悬停后按 <b>R 或 U</b>
     * 都会多出一页「信息」（JEI 内置分类 {@code jei:information}，内容用滚动框渲染）。
     * <p>🔴 <b>它不进入任何槽位、也不改变配方内容</b> —— 电解产气那一页的出料仍然
     * 只有一份带成分的混合气（见 {@link ElectrolysisGasCategory}：本页明令不许把两种
     * 纯气画成产物）。信息页只是把「这种气从哪来、怎么拿到纯的」讲清楚。
     * <p>🔴 2026-10-05：<b>混合气不再挂信息页</b>（用户「混合气不要查到配方，这个混合气
     * 在教程书里写」）—— 它的说明改到<b>工法手册</b>；JEI 里它连配方页也不再是查询目标
     * （见 {@link ElectrolysisGasCategory#setRecipe} 的 {@code RENDER_ONLY} 槽）。
     *
     * <h2>🔴 每一条的文案都必须与机器实际行为一致</h2>
     * 文案写在 lang（{@code jei.unit_operations.info.<气>.<行>}，中英各一份）。
     * 依据：电解产气两条配方 JSON（{@code data/unit_operations/recipe/}）+
     * {@code block/PoolGeometry} 的产气口径 + {@code block/GasSeparation}
     * （旋转填料床按成分拆混合气）+ {@code fluid/ModFluids} 的「气体不接 .block(..)
     * ⇒ 管道开口端消散」。<b>不许写机器做不到的事</b>。
     * <p>🔴 <b>2026-10-06 更正（#11）</b>：上面那一串依据里最后一条
     * 「{@code ModFluids} 的『气体不接 {@code .block(..)} ⇒ 管道开口端消散』」
     * <b>是错的</b>（逐字留在此处作沿革）：不接 {@code .block(..)} 与「开口端消不消散」
     * <b>没有因果关系</b> —— 旧版它之所以成立，是因为那时管子是 Create 的
     * {@code OpenEndedPipe} 每拍白送排空；而 <b>P1 脱离 Create 之后那条白送就没了</b>
     * ⇒ 从 P1 到 2026-10-06 之前，这句 JEI 文案<b>一直在承诺机器做不到的事</b>
     * （正是本节最后一句要防的那种）。
     * <p>⇒ <b>现在的真依据</b>是 {@code block/GasVenting}（「开口端 ⇒ 排空」的唯一真值点）
     * 与它在 {@code GasPipeBlockEntity#step()} 里的调用点：<b>2026-10-06 那条规则补回之后，
     * 本页文案才真的成立</b>（自测第 74 组把「文案承诺」与「实现」成对钉住）。
     * <p>🔸 每条 1~2 行：JEI 的 info 页把<b>每个 {@link Component} 参数当一行</b>，
     * 所以这里传多个 Component（本工程禁用 {@code \n}）。
     *
     * @param registration 配方登记口（{@code addIngredientInfo} 就挂在它上面）
     */
    private static void addFluidInfo(IRecipeRegistration registration) {
        registration.addIngredientInfo(new FluidStack(ModFluids.CHLORINE.get(), 1),
                NeoForgeTypes.FLUID_STACK,
                Component.translatable(INFO_CHLORINE + ".1"),
                Component.translatable(INFO_CHLORINE + ".2"));
        registration.addIngredientInfo(new FluidStack(ModFluids.HYDROGEN.get(), 1),
                NeoForgeTypes.FLUID_STACK,
                Component.translatable(INFO_HYDROGEN + ".1"),
                Component.translatable(INFO_HYDROGEN + ".2"));
        registration.addIngredientInfo(new FluidStack(ModFluids.OXYGEN.get(), 1),
                NeoForgeTypes.FLUID_STACK,
                Component.translatable(INFO_OXYGEN + ".1"),
                Component.translatable(INFO_OXYGEN + ".2"));
        // 🔴 混合气【不】在这里挂信息页（2026-10-05 用户：「混合气不要查到配方，
        //    这个混合气在教程书里写」）—— 它的说明写在工法手册里。
    }

    /**
     * <b>给三种既有矿各挂一页 JEI「信息」说明</b>（提纯链入口，2026-11-22）。
     *
     * <h2>🔴 挂的是物品，不是流体</h2>
     * 与 {@link #addFluidInfo} 同一种「信息页」（JEI 内置 {@code jei:information}），
     * 但对象是 {@code ItemLike} —— 用 JEI 的默认重载（内部走
     * {@code VanillaTypes.ITEM_STACK}）。玩家在 JEI 物品表里悬停矿石按 R / U
     * 就能看到「这块矿在本设定里是什么矿物、怎么提纯」。
     * <p>🔴 <b>它不改变任何配方内容</b>，也不把矿石塞进新槽位；只是把
     * {@code 工具/purification_design.json} 的 {@code jei_info} 文案接到 JEI 上。
     * <p>🔴 文案写在 lang（{@code jei.unit_operations.info.<矿>.<行>}），中英各一份。
     * 本处每条只传一行（后缀 {@code .1}），后续要补第二行时在 lang 加
     * {@code .2} 并在这里多传一个 {@link Component} 即可。
     * <p>🔴 {@code create:zinc_ore} 按注册表查：Create 缺席时跳过该页，而不是
     * 给空气挂一页说明。Create 是本模组硬依赖，正常三页都在。
     *
     * @param registration 配方登记口（{@code addIngredientInfo} 就挂在它上面）
     */
    private static void addOreInfo(IRecipeRegistration registration) {
        registration.addIngredientInfo(Items.IRON_ORE,
                Component.translatable(INFO_HEMATITE + ".1"));
        registration.addIngredientInfo(Items.COPPER_ORE,
                Component.translatable(INFO_COPPER_ORE + ".1"));
        Item zincOre = BuiltInRegistries.ITEM.get(
                ResourceLocation.fromNamespaceAndPath("create", "zinc_ore"));
        if (zincOre != Items.AIR) {
            registration.addIngredientInfo(zincOre,
                    Component.translatable(INFO_SPHALERITE + ".1"));
        }
    }

    /**
     * <b>给气瓶登记子类型解释器</b> —— 让 JEI 的物品表把气瓶按<b>内容物</b>拆成多个条目。
     *
     * <h2>🔴 这一段治的是什么病（实测）</h2>
     * 气瓶是<b>一个物品 id 装多种气</b>（内容存在数据组件
     * {@link ModDataComponents#FLUID_CONTENT} 上，见 {@code bootstrap/ModCreativeTabs}）。
     * JEI 拿不到子类型解释器时，创造栏里那几只气瓶（空瓶 + 三纯气 + 两配比混合气）
     * <b>UID 完全相同 ⇒ 全部塌缩成先入表的那一只</b>（引擎日志会打
     * {@code duplicate items were found in '<tab>' creative tab's}），
     * 于是「氯气瓶」搜不到、也看不见。
     * <p>🔴 JEI 的物品表是<b>扫创造栏</b>建的（本工程气瓶的 5 只装气瓶都在
     * {@code ModCreativeTabs} 里，见 {@code filledBottleEntries()}），所以只要
     * UID 分得开，条目就分得开。
     * <p>🔸 子类型串从<b>栈上的内容组件</b>现算（与 {@code ModItems.GasBottleBlockItem#getName}
     * 读同一个键、同一个口径），不另存「这瓶叫什么」的第二本账。
     * <p>🔸 混合气把<b>成分千分比</b>也拼进子类型串 ⇒ 氯碱（氯+氢）与电解水（氢+氧）
     * 两只瓶<b>不会并成一个条目</b>（它们的显示名本来就不同，见 {@code getName}）。
     * <p>🔴 用<b>非废弃</b>的 {@link ISubtypeInterpreter}（不是 JEI 19.57 已标
     * {@code forRemoval} 的 {@code IIngredientSubtypeInterpreter}）。
     *
     * @param registration 子类型登记口
     */
    @Override
    public void registerItemSubtypes(ISubtypeRegistration registration) {
        registration.registerSubtypeInterpreter(ModItems.GAS_BOTTLE.get(),
                new GasBottleSubtypeInterpreter());
    }

    /**
     * <b>气瓶子类型解释器</b>（{@link ISubtypeInterpreter} 的实现）。
     *
     * <h2>🔴 为什么按 {@link UidContext} 分两种回答（不是两本账，是两种用途）</h2>
     * <ul>
     *   <li><b>{@link UidContext#Ingredient}</b>（JEI 物品表）⇒ 返回
     *       {@link #gasBottleSubtype(ItemStack)} 的内容串 ⇒ 空瓶 / 氯气瓶 / … 拆成多条；</li>
     *   <li><b>{@link UidContext#Recipe}</b>（配方 / 催化剂）⇒ 一律返回
     *       {@link #SUBTYPE_EMPTY}（空串）⇒ 所有气瓶在配方侧<b>同一 UID</b>。</li>
     * </ul>
     * 🔴 配方侧必须同一 UID 的原因（反编译核过 JEI 19.57）：催化剂查找
     * （{@code RecipeMap#getRecipeTypes} / {@code #isCatalystForRecipeCategory}）
     * 用的是 {@code UidContext.Recipe} 下的 UID 做<b>精确匹配</b>（{@code MatchBuckets#exact()}），
     * <b>没有</b>「物品级分组」回落。气瓶注册成催化剂时是空瓶（{@code new ItemStack(item)}），
     * 若 Recipe 上下文也按内容分串，则<b>只有空瓶</b>按 U 进得来，装了气的氯气瓶按 U 会落空。
     * ⇒ 让 Recipe 上下文恒为空串，任何一只气瓶按 U 都能命中。
     * <p>🔸 气瓶不是任何配方的输入 / 输出（电解产气只把 mixed_gas 当产物），
     * 所以 Recipe 侧 UID 合并<b>不会</b>误伤任何配方匹配。
     * <p>🔴 {@code @SuppressWarnings("deprecation")} 只为压掉「覆写了过时方法」这一条编译注记 ——
     * 接口强制要实现 {@code getLegacyStringSubtypeInfo}，不是我们在用旧 API。
     */
    @SuppressWarnings("deprecation")
    private static final class GasBottleSubtypeInterpreter implements ISubtypeInterpreter<ItemStack> {

        @Override
        public Object getSubtypeData(ItemStack stack, UidContext context) {
            return subtypeString(stack, context);
        }

        @Override
        public String getLegacyStringSubtypeInfo(ItemStack stack, UidContext context) {
            return subtypeString(stack, context);
        }
    }

    /**
     * <b>一只气瓶在某个 {@link UidContext} 下的子类型串</b>
     * （两个解释器入口共用的唯一实现，见 {@link GasBottleSubtypeInterpreter}）。
     *
     * @param stack   任意气瓶栈
     * @param context JEI 问的用途：物品表（Ingredient）还是配方（Recipe）
     * @return Recipe ⇒ 恒 {@link #SUBTYPE_EMPTY}；Ingredient ⇒ 见 {@link #gasBottleSubtype(ItemStack)}
     */
    private static String subtypeString(ItemStack stack, UidContext context) {
        if (context == UidContext.Recipe) {
            return SUBTYPE_EMPTY;
        }
        return gasBottleSubtype(stack);
    }

    /**
     * <b>一只气瓶的<b>内容派生</b>子类型串</b> —— 只用于 {@link UidContext#Ingredient}
     * （物品表拆条目）；配方侧走 {@link #subtypeString} 的恒空串分支。
     *
     * @param stack 任意气瓶栈
     * @return 空瓶 / 无内容 ⇒ {@code ""}（空串 = 不细分，空瓶自成一条）；
     *         纯气 ⇒ 流体 id；混合气 ⇒ 流体 id + 排序后的成分千分比
     */
    private static String gasBottleSubtype(ItemStack stack) {
        SimpleFluidContent content = stack.get(ModDataComponents.FLUID_CONTENT.get());
        if (content == null || content.isEmpty()) {
            return SUBTYPE_EMPTY;   // 空瓶 = 它自己一条
        }
        FluidStack shown = content.copy();
        ResourceLocation fluidId = BuiltInRegistries.FLUID.getKey(shown.getFluid());
        ModFluids.GasComposition composition = ModFluids.compositionOf(shown);
        if (composition.isEmpty()) {
            return fluidId.toString();
        }
        // 🔴 成分是 Map（顺序不定）⇒ 排序后再拼，否则同一瓶每次进游戏可能得到不同的
        //    子类型串（条目会随机漂）。与 ModItems#getName 的排序口径一致。
        List<ResourceLocation> gases = new ArrayList<>(composition.gases());
        Collections.sort(gases);
        StringBuilder out = new StringBuilder(fluidId.toString());
        for (ResourceLocation gas : gases) {
            out.append('|').append(gas).append('=').append(composition.permilleOf(gas));
        }
        return out.toString();
    }

    /**
     * <b>中文搜索别名</b> —— 让「氯碱」这类玩家口语能在 JEI 搜索框里命中对应流体。
     *
     * <p>🔴 别名<b>不改物品/流体的显示名</b>，只是往 JEI 的搜索索引里多挂一个词
     * （{@code addAlias}）。给的是「氯碱」这一族的入口：
     * <ul>
     *   <li>{@code mixed_gas} ⇒「氯碱」「混合气」—— 氯碱线在管网里跑的就是它；</li>
     *   <li>{@code sodium_chloride_solution} ⇒「氯碱工业」「食盐水」—— 它的进料。</li>
     * </ul>
     *
     * <h2>🔴 2026-10-05 追加：把【过程名】挂到【电解池】物品上</h2>
     * 用户要「在 JEI 里查到<b>电解水</b>和<b>氯碱工业</b>的配方」。可配方页标题叫
     * 「电解产气」、两条配方本身没有名字 ⇒ 光搜过程名一无所获。
     * 于是把过程名挂到<b>那台机器</b>（电解池）上：搜到它、按 <b>U</b> 就是两张配方
     * （催化剂口径见 {@link #registerRecipeCatalysts}）。
     *
     * @param registration 别名登记口
     */
    @Override
    public void registerIngredientAliases(IIngredientAliasRegistration registration) {
        registration.addAlias(ModFluids.MIXED_GAS.get(), "氯碱");
        registration.addAlias(ModFluids.MIXED_GAS.get(), "混合气");
        registration.addAlias(ModFluids.SODIUM_CHLORIDE_SOLUTION.get(), "氯碱工业");
        registration.addAlias(ModFluids.SODIUM_CHLORIDE_SOLUTION.get(), "食盐水");
        // 过程名 → 电解池终端（搜到终端按 U 看两张产气配方）。
        // 2026-12-26 第四代：electrolysis_pool_terminal 是唯一正式入口（旧池方块/旧中控台已删除）。
        registration.addAlias(ModPoolItems.ELECTROLYSIS_POOL_TERMINAL_ITEM.get(), "电解水");
        registration.addAlias(ModPoolItems.ELECTROLYSIS_POOL_TERMINAL_ITEM.get(), "氯碱工业");
        registration.addAlias(ModPoolItems.ELECTROLYSIS_POOL_TERMINAL_ITEM.get(), "氯碱");
        registration.addAlias(ModPoolItems.ELECTROLYSIS_POOL_TERMINAL_ITEM.get(), "电解食盐水");
        // 2026-12-29 倍矿可发现性：L14 把 refine_* / refined_smelt_* 从 Create 搅拌/高炉
        // 迁进 unit_operations:machine_recipe（共用一张 JEI 分类）后，玩家搜「倍矿」一无所获。
        // 把过程名挂到精制矿 / 粗矿 / 三台冶金机中控台上：搜到后按 U 看机器配方。
        for (var item : ModRefinedOres.PRODUCT_ITEMS) {
            registration.addAliases(item.get(), List.of("倍矿", "精制矿"));
        }
        for (var item : ModOres.PRODUCT_ITEMS) {
            if (BuiltInRegistries.ITEM.getKey(item.get()).getPath().startsWith("crushed_")) {
                registration.addAlias(item.get(), "倍矿");
            }
        }
        for (var item : ModLowGrade.ALL_ITEMS) {
            String path = BuiltInRegistries.ITEM.getKey(item.get()).getPath();
            if (path.startsWith("low_grade_")) {
                registration.addAliases(item.get(), List.of("倍矿", "低品位矿"));
            }
        }
        registration.addAliases(ModGasMachines.LEACHING_VAT_CONSOLE_ITEM.get(),
                List.of("倍矿", "浸出槽", "浸出", "选矿"));
        registration.addAliases(ModGasMachines.ROASTING_KILN_CONSOLE_ITEM.get(),
                List.of("倍矿", "焙烧回转窑", "焙烧"));
        registration.addAliases(ModGasMachines.MELTING_FURNACE_CONSOLE_ITEM.get(),
                List.of("倍矿", "熔铸炉", "熔炼"));
    }

    /**
     * <b>把三台机器登记成对应分类的催化剂</b>
     * （用户口径：像铁砧那样，点机器看配方）。
     *
     * <p>电解池同时是<b>两张</b>分类的催化剂（精炼 + 产气都跑在同一只池子里）。
     */
    @Override
    public void registerRecipeCatalysts(IRecipeCatalystRegistration registration) {
        // 电解池终端 → 铜电解精炼（v4 spec 的 CONTROLLER 方块）
        registration.addRecipeCatalyst(ModPoolItems.ELECTROLYSIS_POOL_TERMINAL_ITEM.get(),
                ElectrolysisRefiningCategory.RECIPE_TYPE);
        // 电解池终端 → 电解产气（氯碱 / 电解水）
        registration.addRecipeCatalyst(ModPoolItems.ELECTROLYSIS_POOL_TERMINAL_ITEM.get(),
                ElectrolysisGasCategory.RECIPE_TYPE);
        // 🔴 气瓶 → 电解产气（2026-10-04 补）—— 「鼠标放气瓶上按 U 能看到两张产气配方」。
        //    为什么气瓶也算催化剂：气瓶是这条线的「气体容器」，玩家手里拿到的成品就是它；
        //    把它的内容物当成「电解产出的东西」的直接入口，和铁砧/工作台是配方催化剂同一个思路。
        //    ⚠️ 按 <b>R</b> 无效、只有按 <b>U</b> 有效：催化剂只命中 INPUT / CATALYST 角色，
        //    而气瓶既不是任何配方的输入也不是输出（电解产气只把 mixed_gas 当产物）
        //    ⇒ 按 R（查「用它做什么」）永远是零配方，这是数据事实、不是 bug。
        //    🔸 装气的气瓶也能命中：催化剂查找是**精确 UID** 匹配（UidContext.Recipe），
        //    而气瓶的子类型解释器在 Recipe 上下文里对**任何**气瓶都返回空串
        //    （见 registerItemSubtypes / GasBottleSubtypeInterpreter）
        //    ⇒ 空瓶 / 氯气瓶 / 氢气瓶 / 混合气瓶在配方侧同一 UID ⇒ 任何一只按 U 都进得来。
        //    （物品表那一侧仍按内容拆条目，两件事互不干扰。）
        registration.addRecipeCatalyst(ModItems.GAS_BOTTLE.get(),
                ElectrolysisGasCategory.RECIPE_TYPE);
        // 光刻机主机柜 → 光刻曝光
        registration.addRecipeCatalyst(LithographyExposureCategory.controllerItem(),
                LithographyExposureCategory.RECIPE_TYPE);
        // 2026-11-21：19 个通用工位全部登记成同一张分类的催化剂 ——
        // 点任意一台工位都能按 U 看它参与的配方（图标就是该站自己的方块物品）。
        for (StationKind kind : StationKind.values()) {
            registration.addRecipeCatalyst(
                    ProcessStationCategory.iconItemFor(kind),
                    ProcessStationCategory.RECIPE_TYPE);
        }
        // 2026-11-23 30-C：分选摇床 → 分选分类。
        registration.addRecipeCatalyst(SortingCategory.iconItem(), SortingCategory.RECIPE_TYPE);
        // 2026-12-26：化学池终端 → 化学池分类（旧池方块 / 旧中控台已删除）。
        registration.addRecipeCatalyst(ModPoolItems.CHEMISTRY_POOL_TERMINAL_ITEM.get(),
                ChemistryPoolCategory.RECIPE_TYPE);
        // 2026-12-26 气体机器第一批：两台机器中控台 → 气体机器分类。
        registration.addRecipeCatalyst(
                ModGasMachines.CRYO_AIR_TOWER_CONSOLE_ITEM.get(),
                GasMachineCategory.RECIPE_TYPE);
        registration.addRecipeCatalyst(
                ModGasMachines.AMMONIA_SYNTHESIS_TOWER_CONSOLE_ITEM.get(),
                GasMachineCategory.RECIPE_TYPE);
        // 2026-12-27：磁场取向压机中控台 → 磁场取向压机分类。
        registration.addRecipeCatalyst(MagneticPressCategory.iconItem(),
                MagneticPressCategory.RECIPE_TYPE);
        // 2026-12-26 气体机器第二批：蒸汽重整炉 / 臭氧发生器 / 气相沉积炉 / 气体混配器中控台。
        registration.addRecipeCatalyst(
                ModGasMachines.STEAM_REFORMER_CONSOLE_ITEM.get(),
                GasMachineCategory.RECIPE_TYPE);
        registration.addRecipeCatalyst(
                ModGasMachines.OZONE_GENERATOR_CONSOLE_ITEM.get(),
                GasMachineCategory.RECIPE_TYPE);
        registration.addRecipeCatalyst(
                ModGasMachines.CVD_FURNACE_CONSOLE_ITEM.get(),
                GasMachineCategory.RECIPE_TYPE);
        registration.addRecipeCatalyst(
                ModGasMachines.GAS_MIXER_CONSOLE_ITEM.get(),
                GasMachineCategory.RECIPE_TYPE);
        registration.addRecipeCatalyst(
                ModGasMachines.ATMOSPHERE_COLLECTOR_CONSOLE_ITEM.get(),
                GasMachineCategory.RECIPE_TYPE);
        registration.addRecipeCatalyst(
                ModGasMachines.BOTTLING_STATION_CONSOLE_ITEM.get(),
                GasMachineCategory.RECIPE_TYPE);
        // 2026-12-28 冶金缺失机器 5 台中控台（共用 machine_recipe → GasMachineCategory）。
        registration.addRecipeCatalyst(
                ModGasMachines.ROASTING_KILN_CONSOLE_ITEM.get(),
                GasMachineCategory.RECIPE_TYPE);
        registration.addRecipeCatalyst(
                ModGasMachines.MELTING_FURNACE_CONSOLE_ITEM.get(),
                GasMachineCategory.RECIPE_TYPE);
        registration.addRecipeCatalyst(
                ModGasMachines.VACUUM_ARC_FURNACE_CONSOLE_ITEM.get(),
                GasMachineCategory.RECIPE_TYPE);
        registration.addRecipeCatalyst(
                ModGasMachines.SINTERING_FURNACE_CONSOLE_ITEM.get(),
                GasMachineCategory.RECIPE_TYPE);
        registration.addRecipeCatalyst(
                ModGasMachines.LEACHING_VAT_CONSOLE_ITEM.get(),
                GasMachineCategory.RECIPE_TYPE);
        // 2026-12-28 板框压滤机中控台（共用 machine_recipe → GasMachineCategory）。
        registration.addRecipeCatalyst(
                ModGasMachines.FILTER_PRESS_CONSOLE_ITEM.get(),
                GasMachineCategory.RECIPE_TYPE);
        // 2026-12-28 机床 / 车床重置 2 台中控台（共用 machine_recipe → GasMachineCategory）。
        registration.addRecipeCatalyst(
                ModGasMachines.LATHE_CONSOLE_ITEM.get(),
                GasMachineCategory.RECIPE_TYPE);
        registration.addRecipeCatalyst(
                ModGasMachines.MACHINE_TOOL_CONSOLE_ITEM.get(),
                GasMachineCategory.RECIPE_TYPE);
        // 2026-12-28 终局奇观 6 台中控台（共用 machine_recipe → GasMachineCategory）。
        registration.addRecipeCatalyst(
                ModGasMachines.AGGREGATION_FIELD_CONSOLE_ITEM.get(),
                GasMachineCategory.RECIPE_TYPE);
        registration.addRecipeCatalyst(
                ModGasMachines.MOLECULAR_REASSEMBLER_CONSOLE_ITEM.get(),
                GasMachineCategory.RECIPE_TYPE);
        registration.addRecipeCatalyst(
                ModGasMachines.VOID_DISTILLATION_TOWER_CONSOLE_ITEM.get(),
                GasMachineCategory.RECIPE_TYPE);
        registration.addRecipeCatalyst(
                ModGasMachines.BEDROCK_FOUNDRY_CONSOLE_ITEM.get(),
                GasMachineCategory.RECIPE_TYPE);
        registration.addRecipeCatalyst(
                ModGasMachines.SPATIAL_COMPRESSOR_CONSOLE_ITEM.get(),
                GasMachineCategory.RECIPE_TYPE);
        registration.addRecipeCatalyst(
                ModGasMachines.BEDROCK_FORGE_CONSOLE_ITEM.get(),
                GasMachineCategory.RECIPE_TYPE);
    }

    /**
     * 从客户端已加载的配方表里取某一类型的全部配方。
     *
     * <p>🔴 泛型照着 {@code RecipeManager.getAllRecipesFor} 的签名逐字写
     * （{@code <I extends RecipeInput, T extends Recipe<I>>}）：1.21.1 的
     * {@link Recipe} 是<b>按输入类型</b>参数化的（{@code Recipe<C extends RecipeInput>}），
     * 写成 {@code T extends Recipe<?>} 过不了 javac。
     * 五个类型共用同一段取数逻辑 ⇒ 不为每张分类抄一遍（抄一遍就多一处能漂的地方）。
     * <p>🔴 客户端还没进世界（{@code level == null}）时<b>返回空表</b>，不 NPE。
     *
     * @param type 注册好的配方类型
     * @return 每条配方一项；客户端还没进世界时返回空表
     */
    private static <I extends RecipeInput, T extends Recipe<I>> List<T> findRecipes(RecipeType<T> type) {
        ClientLevel level = Minecraft.getInstance().level;
        if (level == null) {
            return List.of();
        }
        return level.getRecipeManager()
                .getAllRecipesFor(type)
                .stream()
                .map(RecipeHolder::value)
                .toList();
    }
}

/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client.jei;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.ElectrolysisGasBalance;
import com.rog.unit_operations.blockentity.ChemicalReactionPoolBlockEntity;
import com.rog.unit_operations.bootstrap.ModPoolItems;
import com.rog.unit_operations.recipe.ElectrolysisGasRecipe;

import mezz.jei.api.gui.builder.IRecipeLayoutBuilder;
import mezz.jei.api.gui.builder.IRecipeSlotBuilder;
import mezz.jei.api.gui.drawable.IDrawable;
import mezz.jei.api.gui.ingredient.IRecipeSlotsView;
import mezz.jei.api.helpers.IGuiHelper;
import mezz.jei.api.recipe.IFocusGroup;
import mezz.jei.api.recipe.RecipeIngredientRole;
import mezz.jei.api.recipe.RecipeType;
import mezz.jei.api.recipe.category.IRecipeCategory;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.fluids.FluidStack;

/**
 * <b>电解产气（氯碱 / 电解水）的 JEI 配方分类</b>（{@code unit_operations:electrolysis_gas}）。
 *
 * <h2>🔴 它的版式与电解精炼那一页<b>逐像素同族</b></h2>
 * 几何数字全部读 {@link JeiCategoryGeometry}（一个都不自带）。区别只在
 * <b>进料里电解液是流体</b>、<b>出料按配方的成分表拆成两种纯气</b>：
 * <pre>
 *      进料（左）                中                    出料（右）
 *   ┌──────────┐                        ┌──────────┐
 *   │ 阳极电极  │  ──►  耗能 6400 FE     阳极气（纯）
 *   ├──────────┤        耗时 100 刻    ├──────────┤
 *   │ 阴极电极  │                        阴极气（纯）
 *   ├──────────┤                        ├──────────┤
 *   │ 氯化钠溶液│                        氢氧化钠溶液（可选副产）
 *   └──────────┘                        └──────────┘
 * </pre>
 * 🔴 左列三行的<b>行序与电解精炼那一页逐行相同</b>（row0 阳极 / row1 阴极 /
 * row2 电解液）—— 两页同族，玩家换页不用重新找位置。
 *
 * <h2>🔴 2026-10-06：左列多了<b>两格电极</b>（用户要求）</h2>
 * 用户原话：「氯碱工业和电解水<b>必须要有电极才能进行</b>」+「是需要（在）电解池的
 * 阴极和阳极插<b>对应</b>的电极」⇒ 本页<b>必须画出这两个门槛</b>，
 * 否则玩家在 JEI 里看不到「还得插电极」这件事（本次加槽的<b>唯一</b>原因）。
 * <ul>
 *   <li>身份全部来自配方对象（{@code recipe.electrodes().anode()} /
 *       {@code .cathode()}）⇒ 本类里<b>没有</b> {@code "graphite_electrode"} 之类字面量；</li>
 *   <li>🔴 <b>不给数量</b>：电极是<b>存在性门槛、不消耗</b>（用户「必须<b>要有</b>电极」）
 *       ⇒ 用 {@code addIngredients(...)} 按标签原样展开（数量 = 1），
 *       <b>不</b>走精炼页阳极那种 {@code JeiStacks.withCount(..., ANODE_PER_OPERATION)}
 *       的耗材写法；</li>
 *   <li>🔸 标签是 {@code #unit_operations:anode} / {@code #unit_operations:cathode}，
 *       石墨电极<b>同时在两个标签里</b>（中性电极）⇒ 两格都能看到它。</li>
 * </ul>
 *
 * <h2>🔴 出料为什么画成两种纯气 —— 2026-10-05 用户定案</h2>
 * <b>盘上的产物一个字没改</b>：机器照旧把阳极气 + 阴极气<b>并成一路</b>
 * {@code unit_operations:mixed_gas}（一份流体 + 挂在 {@code FluidStack} 上的
 * 成分组件，千分比）装进池内罐（见 {@link ElectrolysisGasRecipe} 的类 javadoc）。
 * 本页只是<b>呈现</b>上按配方的成分表把这一份<b>拆成两种纯气</b>画出来 ——
 * 用户原话：「<b>配方产物需要写成「氯气+氢气」，但数据里是一份 mixed_gas</b>」。
 * <p>🔴 这么做换来的是一件<b>硬需求</b>：三种纯气（氯 / 氢 / 氧）以
 * {@link RecipeIngredientRole#OUTPUT} 角色进 JEI 索引 ⇒ 对氯气 / 氢气 / 氧气
 * 按 <b>R</b> 就能查到「<b>它怎么来</b>」（用户：「我查氯气怎么来…是查出来的」）。
 * <p>🔴 <b>本页没有 {@code mixed_gas} 槽</b>（用户「混合气不要查到配方」）——
 * 它既不被画、也不进 INDEX。
 *
 * <h2>🔴 全部数字都从配方字段读（本页不写死配比 / 数量）</h2>
 * 进料 mB 取 {@code recipe.electrolyteAmount()}、
 * 阳极气 mB 取 {@code recipe.anodeGasAmount()}、
 * 阴极气 mB 取 {@code recipe.cathodeGasAmount()}、
 * 副产 mB 取 {@code recipe.byproductAmount()}、
 * 耗时 / 耗电取 {@code recipe.processingTime()} / {@code recipe.fePerOperation()}
 * （2026-12-26 起全部由每配方 JSON 决定）。
 * ⇒ 本类里<b>没有</b> {@code "chlorine"} 之类字面量，也没有 500 / 250 之类数字；
 * 「这一锅出哪两种气、各多少」由<b>配方对象</b>回答（{@code recipe.anodeGas()} 等）。
 */
public class ElectrolysisGasCategory implements IRecipeCategory<ElectrolysisGasRecipe> {

    /**
     * <b>JEI 侧的配方类型</b> —— 命名空间 + 路径与
     * {@code ModRecipes.ELECTROLYSIS_GAS} 的注册 id <b>逐字一致</b>
     * （都叫 {@code unit_operations:electrolysis_gas}）。
     */
    public static final RecipeType<ElectrolysisGasRecipe> RECIPE_TYPE =
            RecipeType.create(UnitOperations.MODID, "electrolysis_gas", ElectrolysisGasRecipe.class);

    /** 分类标题的翻译键（lang 里有 zh_cn / en_us 两份）。 */
    private static final String TITLE_KEY = "gui.unit_operations.jei.electrolysis_gas";

    /** 中间「耗能」读数的翻译键，参数是 FE 总量。 */
    private static final String ENERGY_KEY = TITLE_KEY + ".energy";

    /** 中间「耗时」读数的翻译键，参数是游戏刻。 */
    private static final String DURATION_KEY = TITLE_KEY + ".duration";

    /** 分类图标：电解池方块物品（玩家点它就能进来）。 */
    private final IDrawable icon;

    /** 中间那支「进料 → 出料」的箭头，由 JEI 提供。 */
    private final IDrawable arrow;

    /**
     * @param guiHelper JEI 的绘制辅助（由 {@code IRecipeCategoryRegistration} 交进来）
     */
    public ElectrolysisGasCategory(IGuiHelper guiHelper) {
        this.icon = guiHelper.createDrawableItemStack(new ItemStack(ModPoolItems.ELECTROLYSIS_POOL_TERMINAL_ITEM.get()));
        this.arrow = guiHelper.getRecipeArrow();
    }

    @Override
    public RecipeType<ElectrolysisGasRecipe> getRecipeType() {
        return RECIPE_TYPE;
    }

    @Override
    public Component getTitle() {
        return Component.translatable(TITLE_KEY);
    }

    /** 面板宽 —— 读 {@link JeiCategoryGeometry#WIDTH}（三页同一个数，见该类的类注释）。 */
    @Override
    public int getWidth() {
        return JeiCategoryGeometry.WIDTH;
    }

    /** 面板高，见 {@link #getWidth()}。 */
    @Override
    public int getHeight() {
        return JeiCategoryGeometry.HEIGHT;
    }

    @Override
    public IDrawable getIcon() {
        return icon;
    }

    /**
     * <b>左列三格进料（阳极电极 / 阴极电极 / 电解液）+ 右列出料</b>
     * （两种纯气，副产碱液可选）。
     * <p>🔴 出料是<b>按配方的成分表拆出来的两种纯气</b>（{@code recipe.anodeGas()} /
     * {@code cathodeGas()}），<b>不是</b>盘上那一份 {@code mixed_gas} —— 见类注释。
     */
    @Override
    public void setRecipe(IRecipeLayoutBuilder builder, ElectrolysisGasRecipe recipe, IFocusGroup focuses) {
        // ── 左①：阳极电极、左②：阴极电极（2026-10-06 新增的两格，见类注释）。
        // 🔴 身份全来自配方对象（recipe.electrodes()），本类不抄标签成员表。
        // 🔴 不给数量：电极只作门槛、**不消耗** ⇒ 按 Ingredient 原样展开（数量 1）。
        builder.addSlot(RecipeIngredientRole.INPUT, JeiCategoryGeometry.IN_X, JeiCategoryGeometry.rowY(0))
                .setStandardSlotBackground()
                .addIngredients(recipe.electrodes().anode());
        builder.addSlot(RecipeIngredientRole.INPUT, JeiCategoryGeometry.IN_X, JeiCategoryGeometry.rowY(1))
                .setStandardSlotBackground()
                .addIngredients(recipe.electrodes().cathode());

        // ── 左③：进料（电解液，流体）。mB 从配方 electrolyte_amount 读；
        //    渲染上限用池子输入罐的容量（那台机器自己的真值点），让 250 mB 显示成一小截而非满格。
        // 🔴 槽底一律普通 18×18（用户 2026-10-04 裁定「三页槽底一致」）——
        //    不设槽底时 JEI 什么都不画（background 为 null），会与同列的其它槽不一致。
        // 🔸 沿革：本槽原在 {@code rowY(0)}（那时左列只有它一格）；加了电极两行之后
        //    下移到 {@code rowY(2)}，与电解精炼页的「电解液在第三行」对齐（两页同族）。
        IRecipeSlotBuilder electrolyteSlot = builder
                .addSlot(RecipeIngredientRole.INPUT, JeiCategoryGeometry.IN_X, JeiCategoryGeometry.rowY(2))
                .setStandardSlotBackground()
                .setFluidRenderer(ChemicalReactionPoolBlockEntity.INPUT_CAPACITY, true, 16, 16);
        for (FluidStack stack : recipe.electrolyte().getStacks()) {
            electrolyteSlot.addFluidStack(stack.getFluid(), recipe.electrolyteAmount());
        }

        // ── 右①：阳极气（本锅的两种纯气之一）。
        // 🔴 2026-10-05 用户定案：盘上的产物是【一份 mixed_gas + 成分组件】（机器行为不变），
        //    但这一页要按配方的成分表把它【拆成两种纯气】画出来 —— 用户原话
        //    「配方产物需要写成「氯气+氢气」，但数据里是一份 mixed_gas」。
        //    ⇒ 氯气 / 氢气 / 氧气因此以【OUTPUT】角色进 JEI 索引 ⇒ 对它们按 R
        //    就能查到「它怎么来」（硬需求，判据 工具/check_jei_gas.py C8）。
        //    ⇒ 本页【没有】mixed_gas 槽（用户「混合气不要查到配方」）。
        //    🔴 产出槽一律普通 18×18 槽底（用户 2026-10-04「三页槽底一致」）：
        //    若用 26×26 的产出槽底、按 ROW_STEP=22 排会互相重叠 4px。
        int anodeAmount = recipe.anodeGasAmount();
        builder.addSlot(RecipeIngredientRole.OUTPUT, JeiCategoryGeometry.OUT_X, JeiCategoryGeometry.rowY(0))
                .setStandardSlotBackground()
                .setFluidRenderer(ElectrolysisGasBalance.GAS_TANK_CAPACITY, true, 16, 16)
                .addFluidStack(recipe.anodeGas(), anodeAmount);

        // ── 右②：阴极气（另一种纯气）。氯碱 = 氢气、电解水 = 氢气。
        int cathodeAmount = recipe.cathodeGasAmount();
        builder.addSlot(RecipeIngredientRole.OUTPUT, JeiCategoryGeometry.OUT_X, JeiCategoryGeometry.rowY(1))
                .setStandardSlotBackground()
                .setFluidRenderer(ElectrolysisGasBalance.GAS_TANK_CAPACITY, true, 16, 16)
                .addFluidStack(recipe.cathodeGas(), cathodeAmount);

        // ── 右③：副产碱液（可选 —— 氯碱有、电解水没有；由配方 JSON 是否写 byproduct 决定）。
        recipe.byproduct().ifPresent(byproduct -> builder
                .addSlot(RecipeIngredientRole.OUTPUT, JeiCategoryGeometry.OUT_X, JeiCategoryGeometry.rowY(2))
                .setStandardSlotBackground()
                .setFluidRenderer(ElectrolysisGasBalance.BYPRODUCT_TANK_CAPACITY, true, 16, 16)
                .addFluidStack(byproduct, recipe.byproductAmount()));
    }

    /**
     * 中间的箭头 + 两行读数（耗时 / FE）。
     *
     * <p>🔴 时长 / 耗电读<b>本配方自己的</b> {@code processing_time} / {@code fe_per_tick}
     * （2026-12-26 起与精炼一样全部数据驱动）。
     */
    @Override
    public void draw(ElectrolysisGasRecipe recipe, IRecipeSlotsView slotsView,
                     GuiGraphics graphics, double mouseX, double mouseY) {
        arrow.draw(graphics, JeiCategoryGeometry.ARROW_X, JeiCategoryGeometry.ARROW_Y);

        Font font = Minecraft.getInstance().font;
        graphics.drawString(font,
                Component.translatable(ENERGY_KEY, recipe.fePerOperation()),
                JeiCategoryGeometry.TEXT_X, JeiCategoryGeometry.TEXT_Y_ENERGY,
                JeiCategoryGeometry.TEXT_COLOR, false);
        graphics.drawString(font,
                Component.translatable(DURATION_KEY, recipe.processingTime()),
                JeiCategoryGeometry.TEXT_X, JeiCategoryGeometry.TEXT_Y_DURATION,
                JeiCategoryGeometry.TEXT_COLOR, false);
    }

    /** 供外部（调试 / 未来判据）取本分类对应的 JEI 类型 id。 */
    public static ResourceLocation recipeTypeId() {
        return RECIPE_TYPE.getUid();
    }
}

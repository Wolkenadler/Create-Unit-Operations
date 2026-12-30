/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client.jei;

import java.util.List;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.blockentity.ChemicalReactionPoolBlockEntity;
import com.rog.unit_operations.bootstrap.ModPoolItems;
import com.rog.unit_operations.recipe.ElectrolysisRefiningRecipe;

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
 * <b>铜电解精炼的 JEI 配方分类</b>（{@code unit_operations:electrolysis_refining}）。
 *
 * <h2>🔴 它长什么样：朴素三段式，不做机器壳</h2>
 * <pre>
 *      进料（左）                中                   出料（右）
 *   ┌──────────┐                        ┌──────────┐
 *   │ 铜阳极板  │  ──►  腐蚀        电解铜 ×3
 *   ├──────────┤        6400 FE    ├──────────┤
 *   │ 阴极 +      100 刻          残极 ×1
 *   ├──────────┤                        ├──────────┤
 *   │ 硫酸铜溶液 │                      阳极泥 ×1
 *   └──────────┘                        └──────────┘
 * </pre>
 * 左边三格 = 阳极物品 + 阴极物品（标签 {@code #unit_operations:cathode}，
 * 铜种板 / 石墨电极任一）+ 电解液；右边三格 = 主产物 / 残极 / 阳极泥。
 * 中间只画一支箭头与两行读数，<b>不模拟机器外壳</b>（用户口径）。
 *
 * <h2>🔴 版式几何：三页共用 {@link JeiCategoryGeometry}（2026-10-04 起）</h2>
 * 用户裁定光刻曝光那一页要与本页「<b>逐像素同族</b>」⇒ 面板尺寸、两列 x、行距、
 * 箭头位、两行读数的位与色<b>全部</b>读共享类 {@link JeiCategoryGeometry}，
 * 本类<b>不再自带任何几何字面量</b>。
 * 沿革：搬走的那十个字面量（{@code WIDTH=136} / {@code HEIGHT=74} / {@code ROW_STEP=22} /
 * {@code IN_X=6} / {@code OUT_X=110} / {@code ROW_Y=6} / {@code ARROW_X=34} /
 * {@code ARROW_Y=24} / {@code TEXT_X=34} / {@code TEXT_COLOR=0xFF404040}）
 * 的值与共享类同名常量<b>逐字相等</b>，本页外观一个像素都没变。
 *
 * <h2>🔴 全部数字都从配方字段读，本类一个都不写死</h2>
 * 进料里阳极的<b>个数</b>读 {@code recipe.anodeCount()}、
 * 电解液的 <b>mB</b> 读 {@code recipe.electrolyteAmount()}、
 * 出料的三个<b>个数</b>直接取 {@link ElectrolysisRefiningRecipe#resultStacks()}
 * （那个方法本身就是「配方身份 × 数值口径」的唯一交汇点），
 * 中间的 FE 与刻数读 {@code recipe.fePerOperation()} /
 * {@code recipe.processingTime()}（都由每配方 JSON 决定）。
 * ⇒ 「同一个数出现两次」在本类里结构上不可能。
 *
 * <h2>🔴 为什么这个类住在 client/jei/ 下</h2>
 * 见 {@code build.gradle} 的 jei 段：<b>整个 mod 只允许 client/ 那几个类碰
 * {@code mezz.jei.*}</b>。JEI 缺席时没有任何人去找 {@code @JeiPlugin}，
 * 这些类根本不被加载 ⇒ 机器照常跑。本类另 import 的
 * {@code net.minecraft.client.*}（{@code GuiGraphics} 等）同理只在客户端解析。
 */
public class ElectrolysisRefiningCategory implements IRecipeCategory<ElectrolysisRefiningRecipe> {

    /**
     * <b>JEI 侧的配方类型</b> —— 命名空间 + 路径与
     * {@code ModRecipes.ELECTROLYSIS_REFINING} 的注册 id <b>逐字一致</b>
     * （都叫 {@code unit_operations:electrolysis_refining}）。
     * <p>🔴 一致不是巧合：本分类「吃」的就是那个配方类型的实例，
     * 两边同名才能让玩家从「配方类型」一路对到「JEI 分类」。
     */
    public static final RecipeType<ElectrolysisRefiningRecipe> RECIPE_TYPE =
            RecipeType.create(UnitOperations.MODID, "electrolysis_refining", ElectrolysisRefiningRecipe.class);

    /** 分类标题的翻译键（lang 里有 zh_cn / en_us 两份）。 */
    private static final String TITLE_KEY = "gui.unit_operations.jei.electrolysis_refining";

    /** 中间「耗能」读数的翻译键，参数是 FE 总量。 */
    private static final String ENERGY_KEY = TITLE_KEY + ".energy";

    /** 中间「耗时」读数的翻译键，参数是游戏刻。 */
    private static final String DURATION_KEY = TITLE_KEY + ".duration";

    /**
     * 「需加热」那一行的翻译键（2026-11-23）。
     * <p>只有 {@code recipe.requiresHeat()} 为真才画 —— 铜电解不写 heat_requirement
     * （缺省 NONE），因此这一行不会出现在铜电解页上。
     */
    private static final String HEAT_KEY = TITLE_KEY + ".heat";

    /** 「需加热」第二行（{@code ≥KINDLED}）的翻译键；与 {@link #HEAT_KEY} 成对出现。 */
    private static final String HEAT2_KEY = TITLE_KEY + ".heat2";

    // ── 朴素三段式的排版常量（只影响画在哪，不影响任何游戏数值）──────────
    //
    // 🔴 2026-10-04：本类原来自带一份几何字面量（WIDTH=136 / HEIGHT=74 / ROW_STEP=22 /
    //    IN_X=6 / OUT_X=110 / ROW_Y=6 / ARROW_X=34 / ARROW_Y=24 / TEXT_X=34 /
    //    TEXT_COLOR=0xFF404040），数值一个没变，但**挪进了共享类
    //    {@link JeiCategoryGeometry}** —— 用户裁定光刻那一页要与本页「逐像素同族」，
    //    三页共用一组数字才能在结构上杜绝「改了一页、另一页没跟上」的漂移。
    //    （沿革：旧字面量的值就是 JeiCategoryGeometry 里同名常量的值，逐字相等。）

    /** 分类图标：电解池方块物品（玩家点它就能进来）。 */
    private final IDrawable icon;

    /** 中间那支「进料 → 出料」的箭头，由 JEI 提供。 */
    private final IDrawable arrow;

    /**
     * @param guiHelper JEI 的绘制辅助（由 {@code IRecipeCategoryRegistration} 交进来）
     */
    public ElectrolysisRefiningCategory(IGuiHelper guiHelper) {
        this.icon = guiHelper.createDrawableItemStack(new ItemStack(ModPoolItems.ELECTROLYSIS_POOL_TERMINAL_ITEM.get()));
        this.arrow = guiHelper.getRecipeArrow();
    }

    @Override
    public RecipeType<ElectrolysisRefiningRecipe> getRecipeType() {
        return RECIPE_TYPE;
    }

    @Override
    public Component getTitle() {
        return Component.translatable(TITLE_KEY);
    }

    /**
     * 面板宽。
     *
     * <p>🔴 JEI 19.57 的口径：{@code getBackground()} 已过时（默认返回 null）；
     * 只要它返回 null，就<b>必须</b>自己覆写宽高，否则 JEI 抛
     * {@code getWidth() and getHeight() must be overridden if background is null}。
     * 本分类不做背景贴图，于是走这条新路。
     */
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
     * <b>三段式排布</b>：左列三格进料、右列三格出料。
     *
     * <p>🔴 出料直接取 {@link ElectrolysisRefiningRecipe#resultStacks()} ——
     * 顺序是「沉积 / 残极 / 阳极泥」，数量已经由配方 JSON 的 {@code products.*.count} 填好。
     */
    @Override
    public void setRecipe(IRecipeLayoutBuilder builder, ElectrolysisRefiningRecipe recipe, IFocusGroup focuses) {
        // ── 左：进料 ──────────────────────────────────────────────
        // ① 阳极（铜阳极板，消耗品）。个数从配方 anode_count 读。
        builder.addSlot(RecipeIngredientRole.INPUT, JeiCategoryGeometry.IN_X, JeiCategoryGeometry.rowY(0))
                .setStandardSlotBackground()
                .addItemStacks(JeiStacks.withCount(recipe.anode(), recipe.anodeCount()));

        // ② 阴极（#unit_operations:cathode 标签，铜种板 / 石墨电极任一，不消耗）。
        //    标签展开交给 Ingredient 自己，本类不抄那份成员表。
        builder.addSlot(RecipeIngredientRole.INPUT, JeiCategoryGeometry.IN_X, JeiCategoryGeometry.rowY(1))
                .setStandardSlotBackground()
                .addIngredients(recipe.cathode());

        // ③ 电解液（硫酸铜溶液，流体）。mB 从配方 electrolyte_amount 读；
        //    渲染上限用池子输入罐的容量（那台机器自己的真值点），让 250 mB 显示成一小截而非满格。
        //    🔴 2026-10-04 补 `.setStandardSlotBackground()`：本槽原来**一个槽底都没设**，
        //       而 JEI 在 background 为 null 时**什么都不画**（`RecipeSlot.draw` 里的
        //       `if (background != null)`）⇒ 实机是「一格里只有流体、没有槽框」，
        //       与同列/同页其它槽不一致。用户裁定「三页槽底一致」⇒ 补成普通槽底。
        //       沿革：旧写法是 `IRecipeSlotBuilder fluidSlot = builder.addSlot(...).setFluidRenderer(...);`
        IRecipeSlotBuilder fluidSlot = builder
                .addSlot(RecipeIngredientRole.INPUT, JeiCategoryGeometry.IN_X, JeiCategoryGeometry.rowY(2))
                .setStandardSlotBackground()
                .setFluidRenderer(ChemicalReactionPoolBlockEntity.INPUT_CAPACITY, true, 16, 16);
        for (FluidStack stack : recipe.electrolyte().getStacks()) {
            fluidSlot.addFluidStack(stack.getFluid(), recipe.electrolyteAmount());
        }

        // ── 右：出料（沉积 / 残极 / 阳极泥，数量与顺序都由 resultStacks() 定）──
        List<ItemStack> results = recipe.resultStacks();
        for (int i = 0; i < results.size(); i++) {
            // 🔴 2026-10-04 用户裁定：产出槽一律用**普通槽底**，不再用 26×26 的产出槽底。
            //    原因：产出框是 26×26（偏移 -5），按 ROW_STEP=22 排会**互相重叠 4px**
            //    （本页三个产出框：rowY(0)=6→[1,27)、rowY(1)=28→[23,49)、rowY(2)=50→[45,71)）。
            //    ⇒ 改用 18×18 普通槽底后相邻框互不相交；代价如实记：**产物没有视觉标记**。
            //    判据 check_jei_categories.py 的 G8 按「实际占用矩形」逐对钉这条（不是只比中心）。
            //    沿革：旧写法是 `.setOutputSlotBackground()`（26×26、偏移 -5）。
            builder.addSlot(RecipeIngredientRole.OUTPUT, JeiCategoryGeometry.OUT_X, JeiCategoryGeometry.rowY(i))
                    .setStandardSlotBackground()
                    .addItemStack(results.get(i));
        }
    }

    /**
     * 中间的箭头 + 两行读数。
     *
     * <p>🔴 FE 与刻数都从配方字段现算，不在本类写死：
     * FE = {@code recipe.fePerOperation()}（= 刻数 × 每刻能耗）。
     */
    @Override
    public void draw(ElectrolysisRefiningRecipe recipe, IRecipeSlotsView slotsView,
                     GuiGraphics graphics, double mouseX, double mouseY) {
        Font font = Minecraft.getInstance().font;
        // 2026-11-23：真实熔盐电解要求加热 —— 只对有 heat_requirement 的配方显示。
        // 位置在中间列顶部（箭头之上），铜电解不显示，面板高度不变。
        if (recipe.requiresHeat()) {
            graphics.drawString(font, Component.translatable(HEAT_KEY),
                    JeiCategoryGeometry.TEXT_X, JeiCategoryGeometry.TEXT_Y_HEAT,
                    JeiCategoryGeometry.TEXT_COLOR, false);
            graphics.drawString(font, Component.translatable(HEAT2_KEY),
                    JeiCategoryGeometry.TEXT_X, JeiCategoryGeometry.TEXT_Y_HEAT2,
                    JeiCategoryGeometry.TEXT_COLOR, false);
        }
        arrow.draw(graphics, JeiCategoryGeometry.ARROW_X, JeiCategoryGeometry.ARROW_Y);

        graphics.drawString(font,
                Component.translatable(ENERGY_KEY, recipe.fePerOperation()),
                JeiCategoryGeometry.TEXT_X, JeiCategoryGeometry.TEXT_Y_ENERGY,
                JeiCategoryGeometry.TEXT_COLOR, false);
        graphics.drawString(font,
                Component.translatable(DURATION_KEY, recipe.processingTime()),
                JeiCategoryGeometry.TEXT_X, JeiCategoryGeometry.TEXT_Y_DURATION,
                JeiCategoryGeometry.TEXT_COLOR, false);
    }

    // 🔴 2026-10-04：原来这里有一个私有 static 的 `stacksWithCount(...)`，
    //    光刻曝光那一页也要同一件 ⇒ 抽到共享类 {@link JeiStacks}（行为逐字不变）。
    //    沿革：旧方法签名是 `private static List<ItemStack> stacksWithCount(Ingredient, int)`。

    /** 供外部（调试 / 未来判据）取本分类对应的 JEI 类型 id。 */
    public static ResourceLocation recipeTypeId() {
        return RECIPE_TYPE.getUid();
    }
}

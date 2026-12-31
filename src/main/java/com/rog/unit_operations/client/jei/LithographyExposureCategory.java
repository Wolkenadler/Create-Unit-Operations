/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client.jei;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.LithographyBalance;
import com.rog.unit_operations.block.StructureShapes;
import com.rog.unit_operations.bootstrap.ModStructureItems;
import com.rog.unit_operations.recipe.LithographyExposureRecipe;

import mezz.jei.api.gui.builder.IRecipeLayoutBuilder;
import mezz.jei.api.gui.drawable.IDrawable;
import mezz.jei.api.gui.ingredient.IRecipeSlotsView;
import mezz.jei.api.helpers.IGuiHelper;
import mezz.jei.api.recipe.IFocusGroup;
import mezz.jei.api.recipe.RecipeIngredientRole;
import mezz.jei.api.recipe.RecipeType;
import mezz.jei.api.recipe.category.IRecipeCategory;

import net.minecraft.ChatFormatting;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

/**
 * <b>光刻曝光的 JEI 配方分类</b>（{@code unit_operations:lithography_exposure}）。
 *
 * <h2>🔴 它的版式 = 电解池那一页的版式（用户 2026-10-04 的裁定）</h2>
 * 用户原话：「<b>完全照电解池那个先例：输入竖排一列在左，产物在右，箭头在中。
 * 与电解池分类逐像素同族</b>」。
 * ⇒ 本类<b>一个几何数字都不自带</b>：宽高 / 两列的 x / 行距 / 箭头位 /
 * 两行读数的位与色，全部读 {@link JeiCategoryGeometry}（与
 * {@link ElectrolysisRefiningCategory} / {@link ElectrolysisGasCategory} 同一组数）。
 * <pre>
 *      进料（左，竖排一列）              中                出料（右）
 *   ┌──────────┐                        ┌──────────┐
 *   │ 掩模版    │  ──►  耗能 204800 FE   已曝光的
 *   ├──────────┤        耗时 200 刻    Xμm 晶圆
 *   │ 涂胶晶圆  │                        └──────────┘
 *   └──────────┘
 * </pre>
 *
 * <h2>🔴 掩模版不消耗 —— 所以它不是「数量」</h2>
 * 掩模版是<b>循环件</b>（用户已定：不做耐久、插着不消耗，见
 * {@link LithographyExposureRecipe} 的类 javadoc）⇒ 它的槽位<b>不显示数量</b>，
 * 而是挂一行 tooltip 明说「循环件，不消耗」。真正被消耗的是涂胶晶圆
 * （{@link LithographyBalance#WAFER_PER_OPERATION} 片）。
 *
 * <h2>🔴 配方内容全部来自运行期配方表，本类不写任何一个物品 id</h2>
 * 「这一档的掩模版是哪件、产出是哪件」只从
 * {@link LithographyExposureRecipe} 的 {@code reticle()} / {@code wafer()} /
 * {@code resultStacks()} 读（它们由
 * {@code data/unit_operations/recipe/lithography_exposure_<n>um.json} 加载）。
 * 本类里<b>没有</b> {@code "reticle_1um"} 这类字面量 ⇒
 * 「JSON 改了、JEI 里跟着变」不需要两边同步。
 *
 * <h2>🔴 全部数字都从 LithographyBalance 读</h2>
 * 中间两行读数的 FE 取 {@link LithographyBalance#fePerOperation()}、
 * 刻数取 {@link LithographyBalance#TICKS_PER_OPERATION}，
 * 产物个数走 {@link LithographyExposureRecipe#resultStacks()}。
 */
public class LithographyExposureCategory implements IRecipeCategory<LithographyExposureRecipe> {

    /**
     * <b>JEI 侧的配方类型</b> —— 命名空间 + 路径与
     * {@code ModRecipes.LITHOGRAPHY_EXPOSURE} 的注册 id <b>逐字一致</b>
     * （都叫 {@code unit_operations:lithography_exposure}）。
     */
    public static final RecipeType<LithographyExposureRecipe> RECIPE_TYPE =
            RecipeType.create(UnitOperations.MODID, "lithography_exposure", LithographyExposureRecipe.class);

    /** 分类标题的翻译键（lang 里有 zh_cn / en_us 两份）。 */
    private static final String TITLE_KEY = "gui.unit_operations.jei.lithography_exposure";

    /** 中间「耗能」读数的翻译键，参数是 FE 总量。 */
    private static final String ENERGY_KEY = TITLE_KEY + ".energy";

    /** 中间「耗时」读数的翻译键，参数是游戏刻。 */
    private static final String DURATION_KEY = TITLE_KEY + ".duration";

    /** 掩模版槽位的附注（它会显示在鼠标悬停的 tooltip 里）—— 说明它不消耗。 */
    private static final String RETICLE_NOTE_KEY = TITLE_KEY + ".reticle_note";

    /**
     * <b>本机器的主方块 id</b>（{@code unit_operations:control_panel}，主机柜 = 光刻机控制器）。
     * <p>取它作分类图标与催化剂 —— 玩家点这台机器就能看它的配方（用户口径「像铁砧那样」）。
     */
    private static final String CONTROLLER_ID = "control_panel";

    /** 分类图标：光刻机控制器方块物品（玩家点它就能进来）。 */
    private final IDrawable icon;

    /** 中间那支「进料 → 出料」的箭头，由 JEI 提供。 */
    private final IDrawable arrow;

    /**
     * @param guiHelper JEI 的绘制辅助（由 {@code IRecipeCategoryRegistration} 交进来）
     */
    public LithographyExposureCategory(IGuiHelper guiHelper) {
        this.icon = guiHelper.createDrawableItemStack(new ItemStack(controllerItem()));
        this.arrow = guiHelper.getRecipeArrow();
    }

    /**
     * 取光刻机主方块（主机柜）的方块物品。
     *
     * <p>🔴 下标由 {@link StructureShapes#indexOf(String)} 现算，<b>不写死数字</b>
     * ——「13 件结构件的顺序」是 {@code StructureShapes.IDS} 的契约，
     * 写死下标会在顺序变动时静默指到别的方块（自测第 24 组守的是另一头）。
     *
     * @return {@code unit_operations:control_panel} 的方块物品
     */
    public static Item controllerItem() {
        return ModStructureItems.ALL.get(StructureShapes.indexOf(CONTROLLER_ID)).get();
    }

    @Override
    public RecipeType<LithographyExposureRecipe> getRecipeType() {
        return RECIPE_TYPE;
    }

    @Override
    public Component getTitle() {
        return Component.translatable(TITLE_KEY);
    }

    /**
     * 面板宽 —— 读 {@link JeiCategoryGeometry#WIDTH}（与电解池那一页同一个数）。
     *
     * <p>🔴 JEI 19.57 的口径：{@code getBackground()} 已过时（默认返回 null）；
     * 只要它返回 null，就<b>必须</b>自己覆写宽高，否则 JEI 抛
     * {@code getWidth() and getHeight() must be overridden if background is null}。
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
     * <b>竖排一列进料 + 一格出料</b>（用户选定的排布）。
     *
     * <p>进料从配方读 {@code reticle()} / {@code wafer()}，出料从
     * {@link LithographyExposureRecipe#resultStacks()} 读
     * （数量已由 {@link LithographyBalance#RESULT_PER_OPERATION} 填好）。
     */
    @Override
    public void setRecipe(IRecipeLayoutBuilder builder, LithographyExposureRecipe recipe, IFocusGroup focuses) {
        // ① 掩模版（循环件，永不消耗）。不显示数量，挂一行 tooltip 说明。
        builder.addSlot(RecipeIngredientRole.INPUT, JeiCategoryGeometry.IN_X, JeiCategoryGeometry.rowY(0))
                .setStandardSlotBackground()
                .addIngredients(recipe.reticle())
                .addRichTooltipCallback((view, tooltip) -> tooltip.add(
                        Component.translatable(RETICLE_NOTE_KEY).withStyle(ChatFormatting.GRAY)));

        // ② 涂胶晶圆（真正被消耗的那一件）。个数从 LithographyBalance 读。
        builder.addSlot(RecipeIngredientRole.INPUT, JeiCategoryGeometry.IN_X, JeiCategoryGeometry.rowY(1))
                .setStandardSlotBackground()
                .addItemStacks(JeiStacks.withCount(recipe.wafer(), LithographyBalance.WAFER_PER_OPERATION));

        // ③ 出料：本档「已曝光的 Xμm 晶圆」。身份来自配方，个数来自 Balance。
        //    🔴 2026-10-04 用户裁定：**三页的产出槽一律用普通槽底**（本页只有一个产出、
        //    本不会重叠，但「三页一致」优先）—— 代价：产物没有视觉标记。
        //    沿革：旧写法是 `.setOutputSlotBackground()`（26×26、偏移 -5）。
        builder.addSlot(RecipeIngredientRole.OUTPUT, JeiCategoryGeometry.OUT_X, JeiCategoryGeometry.rowY(0))
                .setStandardSlotBackground()
                .addItemStacks(recipe.resultStacks());
    }

    /**
     * 中间的箭头 + 两行读数（耗时 / FE）。
     *
     * <p>🔴 两个数都从 {@link LithographyBalance} 现算，本类不写死：
     * FE = {@link LithographyBalance#fePerOperation()}（= 刻数 × 每刻能耗）。
     */
    @Override
    public void draw(LithographyExposureRecipe recipe, IRecipeSlotsView slotsView,
                     GuiGraphics graphics, double mouseX, double mouseY) {
        arrow.draw(graphics, JeiCategoryGeometry.ARROW_X, JeiCategoryGeometry.ARROW_Y);

        Font font = Minecraft.getInstance().font;
        graphics.drawString(font,
                Component.translatable(ENERGY_KEY, LithographyBalance.fePerOperation()),
                JeiCategoryGeometry.TEXT_X, JeiCategoryGeometry.TEXT_Y_ENERGY,
                JeiCategoryGeometry.TEXT_COLOR, false);
        graphics.drawString(font,
                Component.translatable(DURATION_KEY, LithographyBalance.TICKS_PER_OPERATION),
                JeiCategoryGeometry.TEXT_X, JeiCategoryGeometry.TEXT_Y_DURATION,
                JeiCategoryGeometry.TEXT_COLOR, false);
    }

    /** 供外部（调试 / 未来判据）取本分类对应的 JEI 类型 id。 */
    public static ResourceLocation recipeTypeId() {
        return RECIPE_TYPE.getUid();
    }
}

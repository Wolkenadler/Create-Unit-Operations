/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client.jei;

import java.util.Locale;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.MagneticPressBalance;
import com.rog.unit_operations.bootstrap.ModMachineConsoles;
import com.rog.unit_operations.recipe.MagneticPressRecipe;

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
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

/**
 * <b>磁场取向压机（{@code unit_operations:magnetic_press}）的 JEI 配方分类</b>
 * （2026-12-27 补：此前该类型有配方却没有任何 JEI 分类 ⇒ 玩家的压机配方在 JEI 里查不到）。
 *
 * <h2>版式</h2>
 * 与电解 / 光刻那几页同族：几何全部读 {@link JeiCategoryGeometry}
 * （136×74、左进料 / 右出料 / 中间箭头 + 两行读数）。
 * <ul>
 *   <li>输入：{@code recipe.input()} × {@code recipe.inputCount()}（{@link JeiStacks#withCount}）；</li>
 *   <li>输出：{@code recipe.result().stack()}；</li>
 *   <li>读数：耗能 {@link MagneticPressBalance#FE_PER_PRESS} FE（每次压制扣一笔）、
 *       耗时 {@code recipe.processingTime()} 刻；</li>
 *   <li>输入槽 tooltip：机器需求应力 {@link MagneticPressBalance#STRESS_SU} SU（2026-12-31 统一应力口径；
 *       不再读配方 {@code min_rpm()}）。</li>
 * </ul>
 * 配方内容全部从运行期 {@link MagneticPressRecipe} 读，本类不写任何物品 id。
 * 催化剂 = 磁场取向压机中控台（{@link #iconItem()}）。
 */
public class MagneticPressCategory implements IRecipeCategory<MagneticPressRecipe> {

    /** JEI 侧的配方类型 —— 命名空间 + 路径与 {@code ModRecipes.MAGNETIC_PRESS} 逐字一致。 */
    public static final RecipeType<MagneticPressRecipe> RECIPE_TYPE =
            RecipeType.create(UnitOperations.MODID, "magnetic_press", MagneticPressRecipe.class);

    /** 分类标题键。 */
    private static final String TITLE_KEY = "gui.unit_operations.jei.magnetic_press";
    /** 耗时读数键（参数：刻）。 */
    private static final String DURATION_KEY = TITLE_KEY + ".duration";
    /** 耗能读数键（参数：FE）。 */
    private static final String ENERGY_KEY = TITLE_KEY + ".energy";
    /** 需求应力 tooltip 键（参数：SU）。键名沿用历史 {@code ...rpm}，lang 值已改为“需求应力 %s SU”。 */
    private static final String RPM_KEY = TITLE_KEY + ".rpm";

    private final IDrawable icon;
    private final IDrawable arrow;

    public MagneticPressCategory(IGuiHelper guiHelper) {
        this.icon = guiHelper.createDrawableItemStack(new ItemStack(iconItem()));
        this.arrow = guiHelper.getRecipeArrow();
    }

    /** 分类图标 / 催化剂物品：磁场取向压机中控台。 */
    public static Item iconItem() {
        return ModMachineConsoles.MAGNETIC_PRESS_CONSOLE_ITEM.get();
    }

    @Override
    public RecipeType<MagneticPressRecipe> getRecipeType() {
        return RECIPE_TYPE;
    }

    @Override
    public Component getTitle() {
        return Component.translatable(TITLE_KEY);
    }

    @Override
    public int getWidth() {
        return JeiCategoryGeometry.WIDTH;
    }

    @Override
    public int getHeight() {
        return JeiCategoryGeometry.HEIGHT;
    }

    @Override
    public IDrawable getIcon() {
        return this.icon;
    }

    @Override
    public void setRecipe(IRecipeLayoutBuilder builder, MagneticPressRecipe recipe, IFocusGroup focuses) {
        builder.addSlot(RecipeIngredientRole.INPUT, JeiCategoryGeometry.IN_X, JeiCategoryGeometry.rowY(0))
                .setStandardSlotBackground()
                .addItemStacks(JeiStacks.withCount(recipe.input(), recipe.inputCount()))
                .addRichTooltipCallback((view, tooltip) -> tooltip.add(
                        Component.translatable(RPM_KEY,
                                        String.format(Locale.ROOT, "%.0f", MagneticPressBalance.STRESS_SU))
                                .withStyle(ChatFormatting.GRAY)));
        builder.addSlot(RecipeIngredientRole.OUTPUT, JeiCategoryGeometry.OUT_X, JeiCategoryGeometry.rowY(0))
                .setStandardSlotBackground()
                .addItemStack(recipe.result().stack());
    }

    @Override
    public void draw(MagneticPressRecipe recipe, IRecipeSlotsView slotsView,
                     GuiGraphics graphics, double mouseX, double mouseY) {
        this.arrow.draw(graphics, JeiCategoryGeometry.ARROW_X, JeiCategoryGeometry.ARROW_Y);
        Font font = Minecraft.getInstance().font;
        graphics.drawString(font,
                Component.translatable(ENERGY_KEY, MagneticPressBalance.FE_PER_PRESS),
                JeiCategoryGeometry.TEXT_X, JeiCategoryGeometry.TEXT_Y_ENERGY,
                JeiCategoryGeometry.TEXT_COLOR, false);
        graphics.drawString(font,
                Component.translatable(DURATION_KEY, recipe.processingTime()),
                JeiCategoryGeometry.TEXT_X, JeiCategoryGeometry.TEXT_Y_DURATION,
                JeiCategoryGeometry.TEXT_COLOR, false);
    }
}

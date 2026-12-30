/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client.jei;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.SortingBalance;
import com.rog.unit_operations.bootstrap.ModMachineConsoles;
import com.rog.unit_operations.recipe.SortingRecipe;

import mezz.jei.api.gui.builder.IRecipeLayoutBuilder;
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
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

/**
 * <b>分选机（{@code unit_operations:sorting}）的 JEI 配方分类</b>。
 *
 * <h2>🔴 为什么每个出料各占一格</h2>
 * {@link SortingRecipe} 的 {@code chance} 是<b>独立概率</b>：尾矿每件必出，
 * 12 种低品位矿各自极低概率。JEI 若把 13 条塞进同一格，玩家会读成
 * 「轮换出一件」—— 与真实语义相反。所以这里逐条 {@code OUTPUT}，
 * tooltip 标出各自概率；尾矿那条恒 100%。
 *
 * <h2>🔴 版式</h2>
 * 左侧一件进料；中间箭头 + 两行读数（耗时 / 总出矿概率）；右侧 4×4 出料网格。
 * 4 列 × 4 行容得下 12 矿 + 尾矿（13 格）。
 */
public class SortingCategory implements IRecipeCategory<SortingRecipe> {

    /** JEI 侧的配方类型 —— 命名空间 + 路径与 {@code ModRecipes.SORTING} 逐字一致。 */
    public static final RecipeType<SortingRecipe> RECIPE_TYPE =
            RecipeType.create(UnitOperations.MODID, "sorting", SortingRecipe.class);

    private static final String TITLE_KEY = "gui.unit_operations.jei.sorting";
    private static final String DURATION_KEY = TITLE_KEY + ".duration";
    private static final String YIELD_KEY = TITLE_KEY + ".yield";
    private static final String CHANCE_KEY = TITLE_KEY + ".chance";

    private static final int WIDTH = 182;
    private static final int HEIGHT = 126;
    private static final int IN_X = 6;
    private static final int IN_Y = 6;
    private static final int ARROW_X = 34;
    private static final int ARROW_Y = 24;
    private static final int TEXT_X = 6;
    private static final int TEXT_Y_TOP = 96;
    private static final int OUT_X0 = 62;
    private static final int OUT_Y0 = 6;
    private static final int OUT_STEP = 22;
    private static final int OUT_COLUMNS = 4;
    private static final int TEXT_COLOR = 0xFF404040;

    private final IDrawable icon;
    private final IDrawable arrow;

    public SortingCategory(IGuiHelper guiHelper) {
        this.icon = guiHelper.createDrawableItemStack(
                new ItemStack(ModMachineConsoles.SORTING_CONSOLE_ITEM.get()));
        this.arrow = guiHelper.getRecipeArrow();
    }

    @Override
    public RecipeType<SortingRecipe> getRecipeType() {
        return RECIPE_TYPE;
    }

    @Override
    public Component getTitle() {
        return Component.translatable(TITLE_KEY);
    }

    @Override
    public int getWidth() {
        return WIDTH;
    }

    @Override
    public int getHeight() {
        return HEIGHT;
    }

    @Override
    public IDrawable getIcon() {
        return this.icon;
    }

    @Override
    public void setRecipe(IRecipeLayoutBuilder builder, SortingRecipe recipe, IFocusGroup focuses) {
        builder.addSlot(RecipeIngredientRole.INPUT, IN_X, IN_Y)
                .setStandardSlotBackground()
                .addIngredients(recipe.input());

        for (int i = 0; i < recipe.results().size(); i++) {
            SortingRecipe.Output output = recipe.results().get(i);
            int col = i % OUT_COLUMNS;
            int row = i / OUT_COLUMNS;
            int pct = (int) Math.round(output.chance() * 100.0D * 100.0D);
            builder.addSlot(RecipeIngredientRole.OUTPUT,
                            OUT_X0 + col * OUT_STEP, OUT_Y0 + row * OUT_STEP)
                    .setStandardSlotBackground()
                    .addItemStack(output.stack())
                    .addRichTooltipCallback((view, tooltip) ->
                            tooltip.add(Component.translatable(CHANCE_KEY,
                                    String.format(java.util.Locale.ROOT, "%.4f", pct / 100.0D))));
        }
    }

    @Override
    public void draw(SortingRecipe recipe, IRecipeSlotsView slotsView,
                     GuiGraphics graphics, double mouseX, double mouseY) {
        this.arrow.draw(graphics, ARROW_X, ARROW_Y);
        Font font = Minecraft.getInstance().font;
        graphics.drawString(font,
                Component.translatable(DURATION_KEY, recipe.processingTime()),
                TEXT_X, TEXT_Y_TOP, TEXT_COLOR, false);
        graphics.drawString(font,
                Component.translatable(YIELD_KEY,
                        String.format(java.util.Locale.ROOT, "%.2f",
                                SortingBalance.TOTAL_ORE_CHANCE * 100.0D)),
                TEXT_X, TEXT_Y_TOP + 12, TEXT_COLOR, false);
    }

    /** 分类图标物品（催化剂 / 判据共用）。 */
    public static Item iconItem() {
        return ModMachineConsoles.SORTING_CONSOLE_ITEM.get();
    }
}

/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client.jei;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.bootstrap.ModPoolItems;
import com.rog.unit_operations.fluid.ModFluids;
import com.rog.unit_operations.recipe.ChemistryPoolRecipe;

import com.simibubi.create.content.processing.recipe.HeatCondition;

import mezz.jei.api.gui.builder.IRecipeLayoutBuilder;
import mezz.jei.api.gui.drawable.IDrawable;
import mezz.jei.api.gui.ingredient.IRecipeSlotsView;
import mezz.jei.api.helpers.IGuiHelper;
import mezz.jei.api.neoforge.NeoForgeTypes;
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
import net.minecraft.world.item.crafting.Ingredient;
import net.neoforged.neoforge.fluids.FluidStack;

import java.util.Locale;

/**
 * <b>化学池新配方（{@code unit_operations:chemistry_pool}）的 JEI 配方分类</b>。
 *
 * <h2>🔴 版式</h2>
 * 左侧输入（物品格 2 列 + 液体 / 气体流体槽），中间箭头，右侧输出（物品格 + 液体 / 气体槽），
 * 下方读数行：耗时 / 热要求 / 每刻耗电 / 最低转速 / 应力占用。
 * 概率产出（{@code chance < 1}）按<b>独立概率</b>标注（照 {@link SortingCategory}），
 * 每条产出各占一格 —— 不合并成「轮换出一件」。
 */
public class ChemistryPoolCategory implements IRecipeCategory<ChemistryPoolRecipe> {

    /** JEI 侧的配方类型 —— 命名空间 + 路径与 {@code ModRecipes.CHEMISTRY_POOL} 逐字一致。 */
    public static final RecipeType<ChemistryPoolRecipe> RECIPE_TYPE =
            RecipeType.create(UnitOperations.MODID, "chemistry_pool", ChemistryPoolRecipe.class);

    private static final String TITLE_KEY = "gui.unit_operations.jei.chemistry_pool";
    private static final String DURATION_KEY = TITLE_KEY + ".duration";
    private static final String HEAT_KEY = TITLE_KEY + ".heat";
    private static final String FE_KEY = TITLE_KEY + ".fe";
    private static final String RPM_KEY = TITLE_KEY + ".rpm";
    private static final String STRESS_KEY = TITLE_KEY + ".stress";
    private static final String CHANCE_KEY = TITLE_KEY + ".chance";
    private static final String COUNT_KEY = TITLE_KEY + ".count";

    private static final int WIDTH = 182;
    private static final int HEIGHT = 158;

    private static final int IN_ITEM_X = 6;
    private static final int IN_FLUID_X = 48;
    private static final int OUT_ITEM_X = 96;
    private static final int OUT_FLUID_X = 140;
    private static final int SLOT_ROW0 = 6;
    private static final int SLOT_STEP = 18;
    private static final int SLOT_COLUMNS = 2;

    private static final int ARROW_X = 68;
    private static final int ARROW_Y = 24;

    private static final int TEXT_X = 6;
    private static final int TEXT_Y = 98;
    private static final int TEXT_LINE = 11;
    private static final int TEXT_COLOR = 0xFF404040;

    private final IDrawable icon;
    private final IDrawable arrow;

    public ChemistryPoolCategory(IGuiHelper guiHelper) {
        this.icon = guiHelper.createDrawableItemStack(
                new ItemStack(iconItem()));
        this.arrow = guiHelper.getRecipeArrow();
    }

    @Override
    public RecipeType<ChemistryPoolRecipe> getRecipeType() {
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

    /** 分类图标物品（催化剂 / 判据共用）：正式入口终端。 */
    public static Item iconItem() {
        return ModPoolItems.CHEMISTRY_POOL_TERMINAL_ITEM.get();
    }

    @Override
    public void setRecipe(IRecipeLayoutBuilder builder, ChemistryPoolRecipe recipe, IFocusGroup focuses) {
        // ① 物品输入（每格 2 列 × 4 行）
        for (int i = 0; i < recipe.itemInputs().size() && i < 8; i++) {
            ChemistryPoolRecipe.ItemInput input = recipe.itemInputs().get(i);
            int col = i % SLOT_COLUMNS;
            int row = i / SLOT_COLUMNS;
            var slot = builder.addSlot(RecipeIngredientRole.INPUT,
                            IN_ITEM_X + col * SLOT_STEP, SLOT_ROW0 + row * SLOT_STEP)
                    .setStandardSlotBackground()
                    .addIngredients(input.ingredient());
            if (input.count() > 1) {
                slot.addRichTooltipCallback((view, tooltip) ->
                        tooltip.add(Component.translatable(COUNT_KEY, input.count())));
            }
        }
        // ② 液体输入 + 气体输入（各最多 2 槽，紧挨着竖排）
        int fluidRow = 0;
        for (ChemistryPoolRecipe.FluidAmount amount : recipe.fluidInputs()) {
            if (fluidRow >= 2) {
                break;
            }
            addFluidSlot(builder, RecipeIngredientRole.INPUT,
                    IN_FLUID_X, SLOT_ROW0 + fluidRow * SLOT_STEP, amount);
            fluidRow++;
        }
        for (ChemistryPoolRecipe.GasAmount gas : recipe.gasInputs()) {
            if (fluidRow >= 4) {
                break;
            }
            addGasSlot(builder, RecipeIngredientRole.INPUT,
                    IN_FLUID_X, SLOT_ROW0 + fluidRow * SLOT_STEP, gas);
            fluidRow++;
        }
        // ③ 物品输出（概率产出逐条占格 + 概率 tooltip）
        for (int i = 0; i < recipe.itemOutputs().size() && i < 8; i++) {
            ChemistryPoolRecipe.ItemOutput output = recipe.itemOutputs().get(i);
            int col = i % SLOT_COLUMNS;
            int row = i / SLOT_COLUMNS;
            var slot = builder.addSlot(RecipeIngredientRole.OUTPUT,
                            OUT_ITEM_X + col * SLOT_STEP, SLOT_ROW0 + row * SLOT_STEP)
                    .setStandardSlotBackground()
                    .addItemStack(output.stack());
            if (output.chance() < 1.0D) {
                slot.addRichTooltipCallback((view, tooltip) -> tooltip.add(
                        Component.translatable(CHANCE_KEY,
                                String.format(Locale.ROOT, "%.2f", output.chance() * 100.0D))));
            }
        }
        // ④ 液体输出 + 气体输出
        int outRow = 0;
        for (ChemistryPoolRecipe.FluidAmount amount : recipe.fluidOutputs()) {
            if (outRow >= 2) {
                break;
            }
            addFluidSlot(builder, RecipeIngredientRole.OUTPUT,
                    OUT_FLUID_X, SLOT_ROW0 + outRow * SLOT_STEP, amount);
            outRow++;
        }
        for (ChemistryPoolRecipe.GasAmount gas : recipe.gasOutputs()) {
            if (outRow >= 4) {
                break;
            }
            addGasSlot(builder, RecipeIngredientRole.OUTPUT,
                    OUT_FLUID_X, SLOT_ROW0 + outRow * SLOT_STEP, gas);
            outRow++;
        }
    }

    private static void addFluidSlot(IRecipeLayoutBuilder builder, RecipeIngredientRole role,
                                     int x, int y, ChemistryPoolRecipe.FluidAmount amount) {
        addFluidStack(builder, role, x, y, new FluidStack(amount.fluid(), amount.amount()));
    }

    /** 气体条目 → 流体槽（mixed_gas 带 {@code GAS_COMPOSITION} 成分组件，JEI 才能显示配比）。 */
    private static void addGasSlot(IRecipeLayoutBuilder builder, RecipeIngredientRole role,
                                   int x, int y, ChemistryPoolRecipe.GasAmount gas) {
        FluidStack stack = new FluidStack(gas.fluid(), gas.amount());
        if (gas.hasComp()) {
            ModFluids.withComposition(stack, ChemistryPoolRecipe.compositionOf(gas.comp()));
        }
        addFluidStack(builder, role, x, y, stack);
    }

    private static void addFluidStack(IRecipeLayoutBuilder builder, RecipeIngredientRole role,
                                      int x, int y, FluidStack stack) {
        builder.addSlot(role, x, y)
                .setStandardSlotBackground()
                .addIngredient(NeoForgeTypes.FLUID_STACK, stack);
    }

    @Override
    public void draw(ChemistryPoolRecipe recipe, IRecipeSlotsView slotsView,
                     GuiGraphics graphics, double mouseX, double mouseY) {
        this.arrow.draw(graphics, ARROW_X, ARROW_Y);
        Font font = Minecraft.getInstance().font;
        int y = TEXT_Y;
        graphics.drawString(font,
                Component.translatable(DURATION_KEY, recipe.processingTime()),
                TEXT_X, y, TEXT_COLOR, false);
        y += TEXT_LINE;
        if (recipe.heat() != HeatCondition.NONE) {
            graphics.drawString(font,
                    Component.translatable(HEAT_KEY, recipe.heat().getSerializedName()),
                    TEXT_X, y, TEXT_COLOR, false);
            y += TEXT_LINE;
        }
        if (recipe.fePerTick() > 0) {
            graphics.drawString(font,
                    Component.translatable(FE_KEY, recipe.fePerTick()),
                    TEXT_X, y, TEXT_COLOR, false);
            y += TEXT_LINE;
        }
        if (recipe.minRpm() > 0.0F) {
            graphics.drawString(font,
                    Component.translatable(RPM_KEY,
                            String.format(Locale.ROOT, "%.1f", recipe.minRpm())),
                    TEXT_X, y, TEXT_COLOR, false);
            y += TEXT_LINE;
        }
        if (recipe.stress() > 0.0F) {
            graphics.drawString(font,
                    Component.translatable(STRESS_KEY,
                            String.format(Locale.ROOT, "%.1f", recipe.stress())),
                    TEXT_X, y, TEXT_COLOR, false);
        }
    }
}

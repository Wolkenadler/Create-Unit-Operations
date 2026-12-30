/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client.jei;

import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Map;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.GasMachineBalance;
import com.rog.unit_operations.bootstrap.ModDataComponents;
import com.rog.unit_operations.bootstrap.ModGasMachines;
import com.rog.unit_operations.fluid.ModFluids;
import com.rog.unit_operations.recipe.MachineRecipe;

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
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.material.Fluid;
import net.neoforged.neoforge.fluids.FluidStack;
import net.neoforged.neoforge.fluids.SimpleFluidContent;

/**
 * <b>气体机器配方（{@code unit_operations:machine_recipe}）的 JEI 配方分类</b>。
 *
 * <h2>🔴 版式</h2>
 * 照 {@link ChemistryPoolCategory}：左侧输入（物品格 + 流体 / 气体槽），中间箭头，
 * 右侧输出；下方读数行：耗时 / 总耗电（含按刻分摊）/ 应力 SU / 热档。
 * 混合气（{@code mixed_gas}）的产物槽带上 {@code ModFluids.GAS_COMPOSITION}
 * 成分组件（颜色 / 护目镜成分跟着栈走）。
 *
 * <h2>🔴 本轮限制</h2>
 * 物品输入若写的是 tag（{@code {"tag": ...}}），JEI 侧没有注册表上下文可以展开 tag
 * ⇒ 该条目在 JEI 里不画（机器本身照常匹配）；带 {@code bottle_fluid} 的气瓶条目
 * 按瓶内容物画成带 {@code fluid_content} 组件的 {@code gas_bottle}。
 */
public class GasMachineCategory implements IRecipeCategory<MachineRecipe> {

    /** JEI 侧的配方类型 —— 命名空间 + 路径与 {@code ModRecipes.MACHINE_RECIPE} 逐字一致。 */
    public static final RecipeType<MachineRecipe> RECIPE_TYPE =
            RecipeType.create(UnitOperations.MODID, "machine_recipe", MachineRecipe.class);

    private static final String TITLE_KEY = "gui.unit_operations.jei.gas_machine";
    private static final String MACHINE_KEY = TITLE_KEY + ".machine";
    private static final String DURATION_KEY = TITLE_KEY + ".duration";
    private static final String FE_KEY = TITLE_KEY + ".fe";
    private static final String STRESS_KEY = TITLE_KEY + ".stress";
    private static final String HEAT_KEY = TITLE_KEY + ".heat.";

    private static final int WIDTH = 182;
    private static final int HEIGHT = 130;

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
    private static final int TEXT_Y = 76;
    private static final int TEXT_LINE = 11;
    private static final int TEXT_COLOR = 0xFF404040;

    private final IDrawable icon;
    private final IDrawable arrow;

    public GasMachineCategory(IGuiHelper guiHelper) {
        this.icon = guiHelper.createDrawableItemStack(
                new ItemStack(ModGasMachines.CRYO_AIR_TOWER_CONSOLE_ITEM.get()));
        this.arrow = guiHelper.getRecipeArrow();
    }

    @Override
    public RecipeType<MachineRecipe> getRecipeType() {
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
    public void setRecipe(IRecipeLayoutBuilder builder, MachineRecipe recipe, IFocusGroup focuses) {
        // ① 物品输入（最多 8 格；tag 原料 JEI 没有注册表上下文展开 ⇒ 不画；
        //    带 bottle_fluid 的气瓶条目按瓶内容物画成「装该气的 gas_bottle」）
        int inIdx = 0;
        for (MachineRecipe.ItemSpec spec : recipe.itemInputs()) {
            if (spec.isTag() || inIdx >= 8) {
                continue;
            }
            ItemStack stack = bottleItemStack(spec);
            if (stack.isEmpty()) {
                continue;
            }
            int col = inIdx % SLOT_COLUMNS;
            int row = inIdx / SLOT_COLUMNS;
            var slot = builder.addSlot(RecipeIngredientRole.INPUT,
                            IN_ITEM_X + col * SLOT_STEP, SLOT_ROW0 + row * SLOT_STEP)
                    .setStandardSlotBackground()
                    .addItemStack(stack);
            if (spec.count() > 1) {
                slot.addRichTooltipCallback((view, tooltip) -> tooltip.add(
                        Component.translatable(TITLE_KEY + ".count", spec.count())));
            }
            inIdx++;
        }
        // ② 流体 / 气体输入（最多 4 槽竖排）
        int fluidRow = 0;
        for (MachineRecipe.FluidAmount amount : recipe.fluidInputs()) {
            if (fluidRow >= 2) {
                break;
            }
            addFluidSlot(builder, RecipeIngredientRole.INPUT,
                    IN_FLUID_X, SLOT_ROW0 + fluidRow * SLOT_STEP,
                    fluidStack(amount.fluidId(), amount.amount()));
            fluidRow++;
        }
        for (MachineRecipe.GasSpec gas : recipe.gasInputs()) {
            if (fluidRow >= 4) {
                break;
            }
            addFluidSlot(builder, RecipeIngredientRole.INPUT,
                    IN_FLUID_X, SLOT_ROW0 + fluidRow * SLOT_STEP, gasStack(gas));
            fluidRow++;
        }
        // ③ 物品输出
        int outIdx = 0;
        for (MachineRecipe.ItemOut out : recipe.itemOutputs()) {
            if (outIdx >= 8) {
                break;
            }
            ItemStack stack = itemOutStack(out);
            if (stack.isEmpty()) {
                continue;
            }
            int col = outIdx % SLOT_COLUMNS;
            int row = outIdx / SLOT_COLUMNS;
            builder.addSlot(RecipeIngredientRole.OUTPUT,
                            OUT_ITEM_X + col * SLOT_STEP, SLOT_ROW0 + row * SLOT_STEP)
                    .setStandardSlotBackground()
                    .addItemStack(stack);
            outIdx++;
        }
        // ④ 流体 / 气体输出（混合气带成分组件）
        int outRow = 0;
        for (MachineRecipe.FluidAmount amount : recipe.fluidOutputs()) {
            if (outRow >= 2) {
                break;
            }
            addFluidSlot(builder, RecipeIngredientRole.OUTPUT,
                    OUT_FLUID_X, SLOT_ROW0 + outRow * SLOT_STEP,
                    fluidStack(amount.fluidId(), amount.amount()));
            outRow++;
        }
        for (MachineRecipe.GasSpec gas : recipe.gasOutputs()) {
            if (outRow >= 4) {
                break;
            }
            addFluidSlot(builder, RecipeIngredientRole.OUTPUT,
                    OUT_FLUID_X, SLOT_ROW0 + outRow * SLOT_STEP, gasStack(gas));
            outRow++;
        }
    }

    private static void addFluidSlot(IRecipeLayoutBuilder builder, RecipeIngredientRole role,
                                     int x, int y, FluidStack stack) {
        if (stack == null || stack.isEmpty()) {
            return;
        }
        builder.addSlot(role, x, y)
                .setStandardSlotBackground()
                .addIngredient(NeoForgeTypes.FLUID_STACK, stack);
    }

    /**
     * 物品产出条目 → JEI 显示的物品栈：{@code ItemOut} 写了 {@code fluid} 时
     * 带 {@code fluid_content} 组件（满瓶 / 固定成分混合瓶）。
     */
    private static ItemStack itemOutStack(MachineRecipe.ItemOut out) {
        ItemStack stack = itemStack(out.itemId(), out.count());
        if (stack.isEmpty() || !out.hasFluid()) {
            return stack;
        }
        FluidStack gas = fluidStack(out.fluidId(), out.amount());
        if (gas.isEmpty()) {
            return stack;
        }
        if (GasMachineBalance.MIXED_GAS_ID.equals(out.fluidId()) && out.hasComp()) {
            Map<ResourceLocation, Integer> permille = new LinkedHashMap<>();
            for (Map.Entry<String, Integer> e : out.comp().entrySet()) {
                ResourceLocation loc = ResourceLocation.tryParse(e.getKey());
                if (loc != null) {
                    permille.put(loc, e.getValue());
                }
            }
            if (!permille.isEmpty()) {
                ModFluids.withComposition(gas, new ModFluids.GasComposition(permille));
            }
        }
        stack.set(ModDataComponents.FLUID_CONTENT.get(), SimpleFluidContent.copyOf(gas));
        return stack;
    }

    private static ItemStack itemStack(String itemId, int count) {
        ResourceLocation loc = ResourceLocation.tryParse(itemId);
        if (loc == null) {
            return ItemStack.EMPTY;
        }
        return BuiltInRegistries.ITEM.getOptional(loc)
                .map(item -> new ItemStack(item, Math.max(1, count)))
                .orElse(ItemStack.EMPTY);
    }

    private static FluidStack fluidStack(String fluidId, int amount) {
        ResourceLocation loc = ResourceLocation.tryParse(fluidId);
        if (loc == null) {
            return FluidStack.EMPTY;
        }
        Fluid fluid = BuiltInRegistries.FLUID.getOptional(loc).orElse(null);
        return fluid == null ? FluidStack.EMPTY : new FluidStack(fluid, Math.max(1, amount));
    }

    /**
     * 物品输入条目 → JEI 显示的物品栈：写了 {@code bottle_fluid} 的气瓶条目
     * 带上 {@code fluid_content} 组件（各 1000 mB），让 JEI 看得见「装的是什么气」。
     */
    private static ItemStack bottleItemStack(MachineRecipe.ItemSpec spec) {
        ItemStack stack = itemStack(spec.itemId(), 1);
        if (stack.isEmpty() || !spec.hasBottleFluid()) {
            return stack;
        }
        FluidStack gas = fluidStack(spec.bottleFluid(), 1000);
        if (!gas.isEmpty()) {
            stack.set(ModDataComponents.FLUID_CONTENT.get(),
                    SimpleFluidContent.copyOf(gas));
        }
        return stack;
    }

    /** 气体条目 → FluidStack（mixed_gas 带成分组件；纯气不带）。 */
    private static FluidStack gasStack(MachineRecipe.GasSpec spec) {
        FluidStack stack = fluidStack(spec.gasId(), spec.amount());
        if (stack.isEmpty() || !spec.hasComp()) {
            return stack;
        }
        Map<ResourceLocation, Integer> permille = new LinkedHashMap<>();
        for (Map.Entry<String, Integer> e : spec.comp().entrySet()) {
            ResourceLocation loc = ResourceLocation.tryParse(e.getKey());
            if (loc != null) {
                permille.put(loc, e.getValue());
            }
        }
        if (!permille.isEmpty()) {
            ModFluids.withComposition(stack, new ModFluids.GasComposition(permille));
        }
        return stack;
    }

    @Override
    public void draw(MachineRecipe recipe, IRecipeSlotsView slotsView,
                     GuiGraphics graphics, double mouseX, double mouseY) {
        this.arrow.draw(graphics, ARROW_X, ARROW_Y);
        Font font = Minecraft.getInstance().font;
        int y = TEXT_Y;
        // 2026-12-29 可发现性：machine_recipe 共用一张分类（22 台机器），
        // 配方页必须写明这台机器是谁，否则玩家看不出 refine_* / refined_smelt_*
        // 到底在哪台机器上跑（倍矿配方「找不到」的根因之一）。
        graphics.drawString(font,
                Component.translatable(MACHINE_KEY,
                        Component.translatable("block.unit_operations.machine_console_"
                                + recipe.machine())),
                TEXT_X, y, TEXT_COLOR, false);
        y += TEXT_LINE;
        graphics.drawString(font,
                Component.translatable(DURATION_KEY, recipe.ticks()),
                TEXT_X, y, TEXT_COLOR, false);
        y += TEXT_LINE;
        if (recipe.fe() > 0) {
            graphics.drawString(font,
                    Component.translatable(FE_KEY, recipe.fe(),
                            GasMachineBalance.fePerTick(recipe.fe(), recipe.ticks())),
                    TEXT_X, y, TEXT_COLOR, false);
            y += TEXT_LINE;
        }
        if (recipe.stress() > 0) {
            graphics.drawString(font,
                    Component.translatable(STRESS_KEY, recipe.stress()),
                    TEXT_X, y, TEXT_COLOR, false);
            y += TEXT_LINE;
        }
        if (recipe.heat() != GasMachineBalance.Heat.NONE) {
            graphics.drawString(font,
                    Component.translatable(HEAT_KEY
                                    + recipe.heat().name().toLowerCase(Locale.ROOT)),
                    TEXT_X, y, TEXT_COLOR, false);
        }
    }
}

/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client.jei;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.function.Supplier;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.GasMachineBalance;
import com.rog.unit_operations.bootstrap.ModDataComponents;
import com.rog.unit_operations.bootstrap.ModFermentMachines;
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
 * <b>机器配方（数据包类型 {@code unit_operations:machine_recipe}）的 JEI 配方分类</b>。
 *
 * <h2>🔴 一台机器一张分类（2026-12-30）</h2>
 * 用户要求「明确一下每个机器怎么合成，不要把他们归大一个大类里面」⇒ 不再用一张
 * {@code unit_operations:machine_recipe} JEI 类型展示全部机器。每台<b>有 machine_recipe
 * 配方的机器</b>各建一个 JEI {@link RecipeType}（uid {@code unit_operations:machine_recipe/<machine>}，
 * 只是 JEI 分类标识，与数据包 {@code ModRecipes.MACHINE_RECIPE} / 配方 JSON 无关）；
 * 分类条目集中在 {@link #ENTRIES}，标题键 {@code gui.unit_operations.jei.machine_recipe.<machine>}，
 * 图标就是本机中控台物品。{@code UnitOperationsJeiPlugin} 按 {@link MachineEntry#machineId()}
 * 过滤运行期配方，催化剂 / 研究门禁装饰器也按条目一一注册。
 * <p>🔴 <b>深冷空分塔（{@code cryo_air_tower}）没有 machine_recipe 配方</b>（0 条；
 * 分离走面板动态分馏），所以这里<b>不建空分类</b>、也不把它的中控台登记成任何分类的催化剂；
 * 它仍有自己的 JEI 信息页。
 *
 * <h2>🔴 版式</h2>
 * 照 {@link ChemistryPoolCategory}：左侧输入（物品格 + 流体 / 气体槽），中间箭头，
 * 右侧输出；下方读数行：机器 / 耗时 / 总耗电（含按刻分摊）/ 应力 SU / 热档。
 * 混合气（{@code mixed_gas}）的产物槽带上 {@code ModFluids.GAS_COMPOSITION}
 * 成分组件（颜色 / 护目镜成分跟着栈走）。
 * 读数键沿用旧的 {@code gui.unit_operations.jei.gas_machine.*}（只保留读数子键，
 * 旧共用标题裸键已删除），文案 / 版式与拆分前逐字不变。
 *
 * <h2>🔴 本轮限制</h2>
 * 物品输入若写的是 tag（{@code {"tag": ...}}），JEI 侧没有注册表上下文可以展开 tag
 * ⇒ 该条目在 JEI 里不画（机器本身照常匹配）；带 {@code bottle_fluid} 的气瓶条目
 * 按瓶内容物画成带 {@code fluid_content} 组件的 {@code gas_bottle}。
 */
public class GasMachineCategory implements IRecipeCategory<MachineRecipe> {

    /** 每台有 machine_recipe 配方的机器一条：机器 id + 中控台物品（供给侧）+ 自己的 JEI 类型。 */
    public record MachineEntry(String machineId, Supplier<? extends Item> consoleSupplier,
                               RecipeType<MachineRecipe> recipeType) {

        /** 该机的 JEI 分类标题键（中英 lang 各一条）。 */
        public String titleKey() {
            return "gui.unit_operations.jei.machine_recipe." + this.machineId;
        }

        /** 该机的中控台物品（图标 / 催化剂共用）。 */
        public Item consoleItem() {
            return this.consoleSupplier.get();
        }
    }

    /**
     * 21 台有 machine_recipe 配方的机器（按气体 → 冶金 / 压滤 → 机床 → 终局 → 发酵浸取罐顺序；
     * 2026-12-31 熔铸炉整机删除后少熔铸炉 1 台，新增发酵浸取罐 1 台）。
     * <p>深冷空分塔不在表内：machine_recipe 0 条（2026-12-27 起走面板动态分馏），不建空分类。
     */
    private static final List<MachineEntry> ENTRIES = List.of(
            entry("ammonia_synthesis_tower", ModGasMachines.AMMONIA_SYNTHESIS_TOWER_CONSOLE_ITEM),
            entry("steam_reformer", ModGasMachines.STEAM_REFORMER_CONSOLE_ITEM),
            entry("ozone_generator", ModGasMachines.OZONE_GENERATOR_CONSOLE_ITEM),
            entry("cvd_furnace", ModGasMachines.CVD_FURNACE_CONSOLE_ITEM),
            entry("gas_mixer", ModGasMachines.GAS_MIXER_CONSOLE_ITEM),
            entry("atmosphere_collector", ModGasMachines.ATMOSPHERE_COLLECTOR_CONSOLE_ITEM),
            entry("bottling_station", ModGasMachines.BOTTLING_STATION_CONSOLE_ITEM),
            entry("roasting_kiln", ModGasMachines.ROASTING_KILN_CONSOLE_ITEM),
            entry("vacuum_arc_furnace", ModGasMachines.VACUUM_ARC_FURNACE_CONSOLE_ITEM),
            entry("sintering_furnace", ModGasMachines.SINTERING_FURNACE_CONSOLE_ITEM),
            entry("leaching_vat", ModGasMachines.LEACHING_VAT_CONSOLE_ITEM),
            entry("filter_press", ModGasMachines.FILTER_PRESS_CONSOLE_ITEM),
            entry("lathe", ModGasMachines.LATHE_CONSOLE_ITEM),
            entry("machine_tool", ModGasMachines.MACHINE_TOOL_CONSOLE_ITEM),
            entry("aggregation_field", ModGasMachines.AGGREGATION_FIELD_CONSOLE_ITEM),
            entry("molecular_reassembler", ModGasMachines.MOLECULAR_REASSEMBLER_CONSOLE_ITEM),
            entry("void_distillation_tower", ModGasMachines.VOID_DISTILLATION_TOWER_CONSOLE_ITEM),
            entry("bedrock_foundry", ModGasMachines.BEDROCK_FOUNDRY_CONSOLE_ITEM),
            entry("spatial_compressor", ModGasMachines.SPATIAL_COMPRESSOR_CONSOLE_ITEM),
            entry("fermenter", ModFermentMachines.FERMENTER_CONSOLE_ITEM));

    /** JEI 分类条目（只读；注册、配方过滤、装饰器、催化剂共用这一份）。 */
    public static List<MachineEntry> entries() {
        return ENTRIES;
    }

    /** 造一条机器分类条目：id + 中控台物品 + 本机专属 JEI 类型。 */
    private static MachineEntry entry(String machineId, Supplier<? extends Item> console) {
        return new MachineEntry(machineId, console,
                RecipeType.create(UnitOperations.MODID, "machine_recipe/" + machineId,
                        MachineRecipe.class));
    }

    /** 读数子键前缀（沿用旧键名，保证现有中英读数文案不变；不含旧标题裸键）。 */
    private static final String READOUT_KEY = "gui.unit_operations.jei.gas_machine";
    private static final String MACHINE_KEY = READOUT_KEY + ".machine";
    private static final String DURATION_KEY = READOUT_KEY + ".duration";
    private static final String FE_KEY = READOUT_KEY + ".fe";
    private static final String STRESS_KEY = READOUT_KEY + ".stress";
    private static final String HEAT_KEY = READOUT_KEY + ".heat.";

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

    /** 本分类对应的机器条目（类型 / 图标 / 标题都跟着条目走）。 */
    private final MachineEntry entry;
    private final IDrawable icon;
    private final IDrawable arrow;

    /**
     * @param guiHelper JEI 的绘制辅助
     * @param entry     本机条目（机器 id + 中控台物品 + 独立 RecipeType）
     */
    public GasMachineCategory(IGuiHelper guiHelper, MachineEntry entry) {
        this.entry = entry;
        this.icon = guiHelper.createDrawableItemStack(
                new ItemStack(entry.consoleItem()));
        this.arrow = guiHelper.getRecipeArrow();
    }

    @Override
    public RecipeType<MachineRecipe> getRecipeType() {
        return this.entry.recipeType();
    }

    @Override
    public Component getTitle() {
        return Component.translatable(this.entry.titleKey());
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
                        Component.translatable(READOUT_KEY + ".count", spec.count())));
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
        // 2026-12-29 可发现性：配方页写明这台机器是谁（拆分后分类标题也带机器名，
        // 但同一版式 / 读数行保持不动，旧读数文案逐字不变）。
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

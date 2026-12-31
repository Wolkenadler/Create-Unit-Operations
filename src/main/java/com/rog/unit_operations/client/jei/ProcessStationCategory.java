/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client.jei;

import java.util.EnumMap;
import java.util.Map;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.LithographyProcess;
import com.rog.unit_operations.block.StationBalance;
import com.rog.unit_operations.block.StationKind;
import com.rog.unit_operations.bootstrap.ModLithoItems;
import com.rog.unit_operations.bootstrap.ModProcessStations;
import com.rog.unit_operations.recipe.ProcessStationRecipe;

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

/**
 * <b>工位配方（数据包类型 {@code unit_operations:process_station}）按工位拆分的 JEI 配方分类</b>。
 *
 * <h2>🔴 一个工位一张分类（2026-12-30）</h2>
 * 19 个工位在数据包里仍共用一种配方类型（差异只在 {@code station} 字段），但用户要求
 * 「明确一下每个机器怎么合成，不要把他们归大一个大类里面」⇒ JEI 侧每个工位各建一个
 * {@link RecipeType}（uid {@code unit_operations:process_station/<kind.id()>}，只是 JEI
 * 分类标识，与数据包配方类型 / JSON 无关）。本类用 {@link StationKind} 参数化，
 * {@code UnitOperationsJeiPlugin} 遍历 {@link StationKind#values()} 各建一张分类、按
 * {@code recipe.station() == kind} 过滤运行期配方，并给每张分类各挂一个中控台催化剂与
 * 研究门禁装饰器。标题键 {@code gui.unit_operations.jei.process_station.<kind.id()>}。
 * <b>配方内容全部来自运行期配方表</b>（{@code data/unit_operations/recipe/process_*.json}），
 * 本类不写任何物品 id。读数键沿用旧的 {@code gui.unit_operations.jei.process_station.*}
 * 子键（旧共用标题裸键已删除），文案 / 版式与拆分前逐字不变。
 *
 * <h2>🔴 版式</h2>
 * 进料竖排一列在左、产物在右、箭头与读数在中间（与 {@link JeiCategoryGeometry} 同族）。
 * 本页比曝光页高：19 站里最多 6 个物品进料 + 1 流体 + 1 芯片槽，外加 5 行读数
 * （耗时 / 动力 / 成功率 / 失败产物 / 档位与层数约束），所以 {@link #getHeight()}
 * 单独放大到 182；宽度与列位置仍读 {@link JeiCategoryGeometry}，不改其它分类页。
 *
 * <h2>🔴 多产物</h2>
 * 主产物 / 副产 / 失败产物各占一个 OUTPUT 槽（右列第 0/1/2 行），
 * <b>不</b>把 {@code resultStacks()} 一股脑塞进同一格 —— 那样 JEI 只会把它们
 * 当成「轮换候选」，玩家看不出「一次出两样」。
 */
public class ProcessStationCategory implements IRecipeCategory<ProcessStationRecipe> {

    /** 每个工位自己的 JEI 类型（只用于 JEI 分类与查找；数据包配方类型仍是 process_station）。 */
    private static final Map<StationKind, RecipeType<ProcessStationRecipe>> TYPES =
            new EnumMap<>(StationKind.class);

    static {
        for (StationKind kind : StationKind.values()) {
            TYPES.put(kind, RecipeType.create(UnitOperations.MODID,
                    "process_station/" + kind.id(), ProcessStationRecipe.class));
        }
    }

    /** 某一工位的 JEI 配方类型（一条工位一张分类）。 */
    public static RecipeType<ProcessStationRecipe> recipeTypeFor(StationKind kind) {
        return TYPES.get(kind);
    }

    /** 读数行的键前缀（沿用旧键名，保证现有中英读数文案不变；不含旧标题裸键）。 */
    private static final String READOUT_KEY = "gui.unit_operations.jei.process_station";

    /** 读数行的键。 */
    private static final String DURATION_KEY = READOUT_KEY + ".duration";
    private static final String POWER_KINETIC_KEY = READOUT_KEY + ".power.kinetic";
    private static final String POWER_ENERGY_KEY = READOUT_KEY + ".power.energy";
    private static final String POWER_HYBRID_KEY = READOUT_KEY + ".power.hybrid";
    private static final String CHANCE_KEY = READOUT_KEY + ".chance";
    private static final String FAIL_KEY = READOUT_KEY + ".fail";
    private static final String TIER_KEY = READOUT_KEY + ".tier";
    private static final String LAYER_KEY = READOUT_KEY + ".layer";
    private static final String CHIP_TIER_KEY = READOUT_KEY + ".chip_tier";
    private static final String SUBJECT_KEY = READOUT_KEY + ".subject";
    private static final String BYPRODUCT_KEY = READOUT_KEY + ".byproduct";
    private static final String FAIL_SLOT_KEY = READOUT_KEY + ".fail_slot";

    /** 本页高度：7 行进料（6 物品 + 1 流体/芯片）+ 5 行读数。 */
    private static final int PAGE_HEIGHT = 182;

    /** 本分类对应的工位（标题 / 类型 / 图标都跟着它走）。 */
    private final StationKind kind;

    /** 分类图标：本工位的中控台物品（只作自己分类的图标 / 催化剂）。 */
    private final IDrawable icon;

    /** 进料 → 出料的箭头。 */
    private final IDrawable arrow;

    /**
     * @param guiHelper JEI 的绘制辅助
     * @param kind      本分类对应的工位
     */
    public ProcessStationCategory(IGuiHelper guiHelper, StationKind kind) {
        this.kind = kind;
        this.icon = guiHelper.createDrawableItemStack(
                new ItemStack(iconItemFor(kind)));
        this.arrow = guiHelper.getRecipeArrow();
    }

    @Override
    public RecipeType<ProcessStationRecipe> getRecipeType() {
        return recipeTypeFor(this.kind);
    }

    @Override
    public Component getTitle() {
        return Component.translatable(READOUT_KEY + "." + this.kind.id());
    }

    @Override
    public int getWidth() {
        return JeiCategoryGeometry.WIDTH;
    }

    @Override
    public int getHeight() {
        return PAGE_HEIGHT;
    }

    @Override
    public IDrawable getIcon() {
        return this.icon;
    }

    @Override
    public void setRecipe(IRecipeLayoutBuilder builder, ProcessStationRecipe recipe, IFocusGroup focuses) {
        int row = 0;
        // ① 物品进料（第一个 = subject / 被加工件，其余 = 配料）。
        for (int i = 0; i < recipe.ingredients().size(); i++) {
            Ingredient ingredient = recipe.ingredients().get(i);
            var slot = builder.addSlot(RecipeIngredientRole.INPUT,
                            JeiCategoryGeometry.IN_X, JeiCategoryGeometry.rowY(row++))
                    .setStandardSlotBackground()
                    .addIngredients(ingredient);
            if (i == 0) {
                slot.addRichTooltipCallback((view, tooltip) ->
                        tooltip.add(Component.translatable(SUBJECT_KEY)));
            }
        }
        // ② 流体进料（显影液 / 氯气 / 氧气 / 水）。
        if (recipe.fluid().isPresent()) {
            builder.addSlot(RecipeIngredientRole.INPUT,
                            JeiCategoryGeometry.IN_X, JeiCategoryGeometry.rowY(row++))
                    .setStandardSlotBackground()
                    .addIngredient(NeoForgeTypes.FLUID_STACK,
                            new FluidStack(recipe.fluid().get(),
                                    StationBalance.fluidMbOf(recipe.station())));
        }
        // ③ 直写工位：芯片插槽（只作条件 + 耗耐久，不是一次性消耗）。
        if (recipe.station() == StationKind.EBEAM) {
            int tier = Math.min(Math.max(recipe.chipTier(), 0), ModLithoItems.CHIPS.size() - 1);
            builder.addSlot(RecipeIngredientRole.INPUT,
                            JeiCategoryGeometry.IN_X, JeiCategoryGeometry.rowY(row++))
                    .setStandardSlotBackground()
                    .addItemStack(new ItemStack(ModLithoItems.CHIPS.get(tier).get()))
                    .addRichTooltipCallback((view, tooltip) -> tooltip.add(
                            Component.translatable(CHIP_TIER_KEY,
                                    LithographyProcess.micronLabel(recipe.chipTier()))));
        }
        // ④ 产物：主产物 / 副产 / 失败产物各占一格（玩家要能同时看见）。
        builder.addSlot(RecipeIngredientRole.OUTPUT,
                        JeiCategoryGeometry.OUT_X, JeiCategoryGeometry.rowY(0))
                .setStandardSlotBackground()
                .addItemStack(new ItemStack(recipe.result(), recipe.resultCount()));
        recipe.byproduct().ifPresent(item ->
                builder.addSlot(RecipeIngredientRole.OUTPUT,
                                JeiCategoryGeometry.OUT_X, JeiCategoryGeometry.rowY(1))
                        .setStandardSlotBackground()
                        .addItemStack(new ItemStack(item, recipe.byproductCount()))
                        .addRichTooltipCallback((view, tooltip) ->
                                tooltip.add(Component.translatable(BYPRODUCT_KEY))));
        recipe.failResult().ifPresent(item ->
                builder.addSlot(RecipeIngredientRole.OUTPUT,
                                JeiCategoryGeometry.OUT_X, JeiCategoryGeometry.rowY(2))
                        .setStandardSlotBackground()
                        .addItemStack(new ItemStack(item))
                        .addRichTooltipCallback((view, tooltip) ->
                                tooltip.add(Component.translatable(FAIL_SLOT_KEY))));
    }

    @Override
    public void draw(ProcessStationRecipe recipe, IRecipeSlotsView slotsView,
                     GuiGraphics graphics, double mouseX, double mouseY) {
        this.arrow.draw(graphics, JeiCategoryGeometry.ARROW_X, JeiCategoryGeometry.ARROW_Y);
        Font font = Minecraft.getInstance().font;

        // 第 1 行：工位名（19 站各说各的）。
        graphics.drawString(font,
                Component.translatable(recipe.station().langKey()),
                JeiCategoryGeometry.TEXT_X, JeiCategoryGeometry.TEXT_Y_ENERGY,
                JeiCategoryGeometry.TEXT_COLOR, false);

        // 第 2 行：耗时。
        graphics.drawString(font,
                Component.translatable(DURATION_KEY, StationBalance.ticksOf(recipe.station())),
                JeiCategoryGeometry.TEXT_X, JeiCategoryGeometry.TEXT_Y_DURATION,
                JeiCategoryGeometry.TEXT_COLOR, false);

        // 第 3 行：动力口径（应力 / FE）。
        graphics.drawString(font, powerLine(recipe.station()),
                JeiCategoryGeometry.TEXT_X, JeiCategoryGeometry.TEXT_Y_DURATION + 12,
                JeiCategoryGeometry.TEXT_COLOR, false);

        int y = JeiCategoryGeometry.TEXT_Y_DURATION + 24;

        // 第 4 行：成功率（chance < 1 才出）。
        if (recipe.chance() < 1.0D) {
            int pct = (int) Math.round(Math.max(0.0D, Math.min(1.0D, recipe.chance())) * 100.0D);
            graphics.drawString(font, Component.translatable(CHANCE_KEY, pct),
                    JeiCategoryGeometry.TEXT_X, y, JeiCategoryGeometry.TEXT_COLOR, false);
            y += 12;
        }

        // 第 5 行：失败产物名。
        if (recipe.failResult().isPresent()) {
            Item fail = recipe.failResult().get();
            graphics.drawString(font,
                    Component.translatable(FAIL_KEY, new ItemStack(fail).getHoverName()),
                    JeiCategoryGeometry.TEXT_X, y, JeiCategoryGeometry.TEXT_COLOR, false);
            y += 12;
        }

        // 第 6 行：输入档位约束。
        if (recipe.tier().isPresent()) {
            graphics.drawString(font,
                    Component.translatable(TIER_KEY, recipe.tier().get()),
                    JeiCategoryGeometry.TEXT_X, y, JeiCategoryGeometry.TEXT_COLOR, false);
            y += 12;
        }

        // 第 7 行：输入层号约束。
        if (recipe.layer().isPresent()) {
            graphics.drawString(font,
                    Component.translatable(LAYER_KEY, recipe.layer().get()),
                    JeiCategoryGeometry.TEXT_X, y, JeiCategoryGeometry.TEXT_COLOR, false);
            y += 12;
        }

        // 第 8 行：直写档位要求。
        if (recipe.station() == StationKind.EBEAM) {
            graphics.drawString(font,
                    Component.translatable(CHIP_TIER_KEY,
                            LithographyProcess.micronLabel(recipe.chipTier())),
                    JeiCategoryGeometry.TEXT_X, y, JeiCategoryGeometry.TEXT_COLOR, false);
        }
    }

    /** 某一工位的动力口径读数（2026-12-31 统一为应力口径：应力站显示“需求应力 STRESS_SU SU”，不再传 RPM 门槛）。 */
    private static Component powerLine(StationKind kind) {
        if (kind.isHybrid()) {
            return Component.translatable(POWER_HYBRID_KEY,
                    (int) StationBalance.STRESS_SU,
                    (int) StationBalance.FURNACE_FE_PER_TICK);
        }
        if (kind.acceptsEnergy()) {
            return Component.translatable(POWER_ENERGY_KEY, StationBalance.FE_PER_TICK);
        }
        return Component.translatable(POWER_KINETIC_KEY, (int) StationBalance.STRESS_SU);
    }

    /**
     * <b>工位 → 方块物品</b>（JEI 催化剂 / 图标用）。
     *
     * @param kind 工位
     * @return 该站对应的方块物品
     */
    public static Item iconItemFor(StationKind kind) {
        // 2026-11-26：一台机器一个固定中控台（machine_console_<station>）。
        return ModProcessStations.CONSOLE_ITEMS.get(kind).get();
    }

}

/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client.jei;

import com.rog.unit_operations.client.ClientResearchCache;
import com.rog.unit_operations.research.ResearchText;
import com.rog.unit_operations.research.ResearchTree;

import mezz.jei.api.gui.ingredient.IRecipeSlotsView;
import mezz.jei.api.recipe.category.IRecipeCategory;
import mezz.jei.api.recipe.category.extensions.IRecipeCategoryDecorator;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.crafting.RecipeHolder;
import net.minecraft.world.item.crafting.RecipeManager;

import java.util.IdentityHashMap;

/**
 * <b>JEI 配方页「需研究」提示装饰器</b>（JEI 19.57 的 {@link IRecipeCategoryDecorator}）。
 *
 * <p>由 {@code UnitOperationsJeiPlugin.registerAdvanced} 挂到：本模组全部自有分类
 * （2026-12-30 起 6 张专用 + 19 张工位 + 21 张机器 = 46 张，含每台机器 / 每个工位各自拆出的分类）+
 * 原版工作台分类（7 条芯片应用）+ Create 机械合成分类（26 条中控台）。
 * 每次绘制配方时按配方 id 查 {@link ResearchTree} 与 {@link ClientResearchCache}：
 * 归属节点未完成（或未同步，集合只有根节点）就在配方页底部画一行
 * {@code 需研究：<节点标题>（前置：<未完成前置…>）}（见 {@link ResearchText#lockedLine}）。
 *
 * <p>拿不到配方 id / 没有世界（单人刚进服、JEI 初始化阶段）时直接不画，不抛异常。
 * 配方 id 来源：原版 / Create 的分类配方是 {@link RecipeHolder}（直接取 {@code id()}）；
 * 本模组分类注册的是裸配方对象，按<b>实例同一性</b>到客户端 {@code RecipeManager} 的
 * 全量配方表里反查 id（随 RecipeManager 换代重建缓存）。
 */
public final class ResearchLockDecorator<T> implements IRecipeCategoryDecorator<T> {

    /** 通用单例（所有被挂的分类共用；画法只看配方 id）。 */
    public static final ResearchLockDecorator<Object> INSTANCE = new ResearchLockDecorator<>();

    /** 提示文字颜色（琥珀）。 */
    private static final int TEXT_COLOR = 0xFFE3B25C;
    /** 文字底衬（半透明深色，压在槽位上也能读）。 */
    private static final int BACK_COLOR = 0xC00C120E;

    private static RecipeManager cachedManager;
    private static IdentityHashMap<Object, ResourceLocation> cachedIds;

    /** 断线 / 退出世界时清掉缓存的 RecipeManager 与反查表（由客户端断线事件调用）。 */
    public static void clear() {
        cachedManager = null;
        cachedIds = null;
    }

    private ResearchLockDecorator() {
    }

    @Override
    public void draw(T recipe, IRecipeCategory<T> category, IRecipeSlotsView recipeSlotsView,
                     GuiGraphics guiGraphics, double mouseX, double mouseY) {
        Component line = hintLine(recipe);
        if (line == null) {
            return;
        }
        Minecraft mc = Minecraft.getInstance();
        Font font = mc.font;
        String text = line.getString();
        int x = 2;
        int y = Math.max(0, category.getHeight() - font.lineHeight - 1);
        int w = font.width(text);
        guiGraphics.fill(x - 1, y - 1, x + w + 1, y + font.lineHeight, BACK_COLOR);
        guiGraphics.drawString(font, text, x, y, TEXT_COLOR, false);
    }

    /** 该配方当前是否应画提示行；不该画返回 {@code null}。 */
    public static Component hintLine(Object recipe) {
        try {
            ClientLevel level = Minecraft.getInstance().level;
            if (level == null || recipe == null || !ClientResearchCache.isSynced()) {
                return null;
            }
            ResourceLocation id = recipeIdOf(recipe, level);
            if (id == null) {
                return null;
            }
            return ResearchText.lockedLine(ResearchTree.bundled(), ClientResearchCache.done(),
                    id.toString());
        } catch (RuntimeException e) {
            return null;
        }
    }

    /** 取配方 id：RecipeHolder 直接取；裸配方按实例同一性查客户端 RecipeManager 全量表。 */
    private static ResourceLocation recipeIdOf(Object recipe, ClientLevel level) {
        if (recipe instanceof RecipeHolder<?> holder) {
            return holder.id();
        }
        RecipeManager manager = level.getRecipeManager();
        if (manager != cachedManager || cachedIds == null) {
            IdentityHashMap<Object, ResourceLocation> map = new IdentityHashMap<>();
            for (RecipeHolder<?> holder : manager.getRecipes()) {
                map.put(holder.value(), holder.id());
            }
            cachedIds = map;
            cachedManager = manager;
        }
        return cachedIds.get(recipe);
    }
}

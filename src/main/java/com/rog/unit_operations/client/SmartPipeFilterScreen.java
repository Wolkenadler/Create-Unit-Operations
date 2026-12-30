/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import com.rog.unit_operations.bootstrap.SmartPipeFilterFluids;
import com.rog.unit_operations.client.widget.FluidChoiceTrack;
import com.rog.unit_operations.menu.FluidChoiceTarget;
import com.rog.unit_operations.menu.SmartPipeFilterMenu;

import net.minecraft.client.resources.language.I18n;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.player.Inventory;

/**
 * <b>智能流体管道「过滤哪种液体」面板</b> —— 与分离器<b>同一套外壳</b>
 * （{@link FluidChoiceScreen}），只换三样：<b>文字键 / 调色板 / 清单来源</b>。
 *
 * <h2>🔴 配色 = 候选 C「铜框深底」（用户 2026-10-06 拍板）</h2>
 * {@link FluidChoiceTrack#PALETTE_PIPE} —— 色值是
 * {@code 工具/gen_smart_pipe_filter_preview.py} <b>逐像素从 Create jar 采出来</b>的
 * （铜管 / 铜机壳 / 铜瓦 / 智能管道本体），不是这里另定的。
 * 预览图 {@code 预览/智能流体管道过滤/候选C_铜框深底.png} 与它同源。
 *
 * <h2>🔴 清单 = 4 种有桶的液体</h2>
 * 见 {@link SmartPipeFilterFluids} 的 javadoc：Create 的过滤器只存一只
 * {@code ItemStack} ⇒ <b>只有"有桶的流体"写得进去</b>；
 * 本模组 4 种气没有桶、气瓶的 {@code FluidHandler.ITEM} 也已刻意撤掉
 * ⇒ 4 种气<b>不进这个菜单</b>。
 *
 * <h2>🔴 名字"压到 4 字"落在这里</h2>
 * 液体全名太长（「氢氧化钠溶液」6 个汉字 = 54px），档位格只有 34px 宽。
 * ⇒ 本类先试<b>短名键</b> {@code gui.unit_operations.fluid_short.<ns>.<path>}
 * （中英成对写进 lang：冷却液 / 硫酸铜 / 氯化钠 / 氢氧化钠），
 * <b>没有短名键就回落全名</b>（新加的液体不改 lang 也能用，只是格子里的字会被
 * 父类按 {@link FluidChoiceTrack#fitScale(int, int)} 缩小）。
 */
public class SmartPipeFilterScreen extends FluidChoiceScreen<SmartPipeFilterMenu> {

    /** 面板标题（这块面板服务的是 Create 的方块 ⇒ 没有方块名可复用，走自己的键）。 */
    public static final String TITLE_KEY = "gui.unit_operations.smart_pipe_filter.title";

    /** 标签行「要过滤的液体」。 */
    public static final String LABEL_KEY = "gui.unit_operations.smart_pipe_filter.label";

    /** 「当前选中」标签。 */
    public static final String CURRENT_KEY = "gui.unit_operations.smart_pipe_filter.current";

    /** 底部提示「点击选择 · 滚轮切换」。 */
    public static final String HINT_KEY = "gui.unit_operations.smart_pipe_filter.hint";

    /** 「关闭」按钮。 */
    public static final String CLOSE_KEY = "gui.unit_operations.smart_pipe_filter.close";

    /**
     * 短名键的前缀（`gui.unit_operations.fluid_short.<命名空间>.<路径>`）。
     * <p>🔴 用完整的命名空间 + 路径（与 {@code fluid_type.<ns>.<path>} 同口径）——
     * 别的模组的流体进来时不会撞键。
     */
    public static final String SHORT_KEY_PREFIX = "gui.unit_operations.fluid_short.";

    /**
     * 造一个屏幕。
     *
     * @param menu      菜单
     * @param inventory 玩家背包
     * @param title     标题（服务端给的；那行标题由父类自己画）
     */
    public SmartPipeFilterScreen(SmartPipeFilterMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title);
    }

    @Override
    protected FluidChoiceTarget target() {
        return this.menu;
    }

    @Override
    protected FluidChoiceTrack.Palette palette() {
        return FluidChoiceTrack.PALETTE_PIPE;
    }

    @Override
    protected String titleKey() {
        return TITLE_KEY;
    }

    @Override
    protected String labelKey() {
        return LABEL_KEY;
    }

    @Override
    protected String currentKey() {
        return CURRENT_KEY;
    }

    @Override
    protected String hintKey() {
        return HINT_KEY;
    }

    @Override
    protected String closeKey() {
        return CLOSE_KEY;
    }

    /**
     * @return 第 {@code index} 种液体的名字：<b>先短名、缺键回落全名</b>。
     */
    @Override
    protected Component optionName(int index) {
        ResourceLocation id = this.menu.optionAt(index);
        if (id == null) {
            return Component.empty();
        }
        String shortKey = shortKeyFor(id);
        if (I18n.exists(shortKey)) {
            return Component.translatable(shortKey);
        }
        return Component.translatable("fluid_type." + id.getNamespace() + "." + id.getPath());
    }

    /** @return 第 {@code index} 种液体的色片色（{@link SmartPipeFilterFluids#CHIP_COLORS}）。 */
    @Override
    protected int optionColor(int index) {
        return SmartPipeFilterFluids.chipColor(index);
    }

    /**
     * <b>一个流体 id 的短名键</b>（{@code unit_operations:coolant} ⇒
     * {@code gui.unit_operations.fluid_short.unit_operations.coolant}）。
     *
     * @param id 流体 id
     * @return 语言键
     */
    public static String shortKeyFor(ResourceLocation id) {
        return SHORT_KEY_PREFIX + id.getNamespace() + "." + id.getPath();
    }
}

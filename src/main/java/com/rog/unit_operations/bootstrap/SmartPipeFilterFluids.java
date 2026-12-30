/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import java.util.ArrayList;
import java.util.List;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.BucketItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.material.Fluid;
import net.neoforged.neoforge.registries.DeferredItem;

/**
 * <b>智能流体管道的过滤菜单能选的那几种液体</b> —— 「本模组有桶的液体」那张清单。
 *
 * <h2>🔴 为什么只有 4 种液体，4 种气不进来（用户 2026-10-06 已确认）</h2>
 * Create 的智能流体管道，它的过滤行为是 {@code FilteringBehaviour} ——
 * <b>只存一只 {@code ItemStack}</b>，"是什么流体"是<b>测试时现解析</b>出来的
 * （{@code FilterItemStack.resolveFluid} → {@code GenericItemEmptying}，三条路：
 * 药水 / {@code create:emptying} 配方 / {@code Capabilities.FluidHandler.ITEM}）。
 * ⇒ <b>能写进去的只有"有桶的流体"</b>。
 * <p>本模组 8 种流体里：{@code coolant} / {@code copper_sulfate_solution} /
 * {@code sodium_chloride_solution} / {@code sodium_hydroxide_solution} <b>有桶</b>；
 * 4 种气<b>没有桶</b>，而且气瓶的 {@code FluidHandler.ITEM} 已经在 P8 被<b>刻意撤掉</b>
 * （为了修用户报障「气瓶为啥归到分液池」）。
 * <p>🔴 所以用户口径「要工法 mod 的液体」= <b>只列这 4 种有桶的液体</b>，
 * 4 种气<b>不进菜单</b>（写不进去的选项放进菜单 = 点了没反应的假按钮）。
 *
 * <h2>🔴🔴 「哪几种」只有一个真值源：本表登记的桶本身</h2>
 * 液体的 id 不是<b>再抄一遍</b>出来的，而是从 {@link BucketItem#content}
 * （原版 {@code BucketItem} 的公开字段，javap 现核）<b>反查</b>出来的
 * —— 桶替哪一个流体登记，这里就出哪一个流体。
 * ⇒ {@code fluid/ModFluids} 里 {@code .bucket(...)} 一改，本菜单<b>跟着改</b>，
 * 不存在"清单忘了同步"（这正是 {@code isOneOfOurGases} 那份暗清单栽过的坑）。
 * <p>判据：{@code 工具/check_smart_pipe_filter.py} 比对
 * 「本表的 4 个桶 == {@code ModFluids} 里所有带 {@code .bucket(...)} 的流体」
 * 且「{@code .bucket(...)} 指的就是本表那 4 只桶」——注入即红。
 *
 * <h2>🔴 顺序 = 按钮号 = 存档语义</h2>
 * 顺序就是 {@link #BUCKETS} 的顺序（也是屏幕从左到右的顺序）。
 * 中间插一项会让老档 / 老界面按下标取值的地方漂 —— 但智能管道的"选中项"存在
 * <b>Create 的 FilteringBehaviour 里（一只 ItemStack）</b>，压根不存下标
 * ⇒ 插项不会漂（这条比分离器还稳）。
 *
 * <h2>🔴 色片色从哪来</h2>
 * 取自各自 {@code textures/block/<id>_still.png} 的<b>主色像素</b>
 * （{@code 工具/gen_smart_pipe_filter_preview.py} 现场采样并打印）；
 * 由 {@code 工具/check_smart_pipe_filter.py} 复算比对（注入即红）。不自己发明色。
 */
public final class SmartPipeFilterFluids {

    /** 工具类，不许实例化。 */
    private SmartPipeFilterFluids() {
    }

    /**
     * <b>可选液体 = 本模组那 4 只桶</b>（顺序即屏幕从左到右的顺序）。
     *
     * <p>🔴 加一种"有桶的液体" ⇒ 这里加一行（并同步 {@link #CHIP_COLORS}），
     * 菜单自动多一格 / 多一页 —— 屏幕侧零改动。
     */
    public static final List<DeferredItem<Item>> BUCKETS = List.of(
            ModItems.COOLANT_BUCKET,
            ModItems.COPPER_SULFATE_BUCKET,
            ModItems.SODIUM_CHLORIDE_SOLUTION_BUCKET,
            ModItems.SODIUM_HYDROXIDE_SOLUTION_BUCKET);

    /**
     * <b>各液体的色片色</b>（读数框左侧那一小块）—— {@code 0xAARRGGBB}。
     *
     * <p>值 = 各自 {@code textures/block/<id>_still.png} 里<b>不透明像素的众数</b>
     * （即玩家真正看到的那个颜色），由
     * {@code 工具/gen_smart_pipe_filter_preview.py} 现场采样得到：
     * 冷却液 {@code #2C9184} / 硫酸铜溶液 {@code #24558C} /
     * 氯化钠溶液 {@code #8E9AA3} / 氢氧化钠溶液 {@code #889C92}。
     * <p>🔴 与 {@link #BUCKETS} <b>一一对应、长度必须相等</b>
     * （判据 {@code 工具/check_smart_pipe_filter.py} 钉住；注入"换一项"即红）。
     */
    public static final int[] CHIP_COLORS = {
            0xFF2C9184, 0xFF24558C, 0xFF8E9AA3, 0xFF889C92,
    };

    /** {@link #options()} 的缓存（值是同一个不可变表；最坏情况并发算两次，无害）。 */
    private static volatile List<ResourceLocation> cachedOptions;

    /** @return 可选液体的种数。 */
    public static int count() {
        return BUCKETS.size();
    }

    /**
     * <b>可选液体的完整 id（按显示顺序）</b> —— 由 {@link #BUCKETS} 的桶反查。
     *
     * @return 只读清单（长度 = 成功反查出流体的桶数）
     */
    public static List<ResourceLocation> options() {
        List<ResourceLocation> cached = cachedOptions;
        if (cached == null) {
            List<ResourceLocation> out = new ArrayList<>(BUCKETS.size());
            for (DeferredItem<Item> holder : BUCKETS) {
                Fluid fluid = fluidOf(holder);
                if (fluid == null) {
                    continue;
                }
                ResourceLocation id = BuiltInRegistries.FLUID.getKey(fluid);
                if (id != null) {
                    out.add(id);
                }
            }
            cached = List.copyOf(out);
            cachedOptions = cached;
        }
        return cached;
    }

    /**
     * <b>第 {@code index} 个液体对应的桶物品</b> —— 写回 {@code FilteringBehaviour}
     * 的就是这一只（Create 只认物品）。
     *
     * @param index 下标
     * @return 一只新的桶物品栈（{@code new ItemStack(bucket)}）；越界 ⇒
     *         {@link ItemStack#EMPTY}
     */
    public static ItemStack bucketStack(int index) {
        if (index < 0 || index >= BUCKETS.size()) {
            return ItemStack.EMPTY;
        }
        return new ItemStack(BUCKETS.get(index).get());
    }

    /**
     * <b>过滤器里那只物品对应哪一种液体</b>（认不出 ⇒ {@code -1}）。
     *
     * <p>🔴 这是<b>反向映射</b>，不是"再解析一遍 Create 的流体解析链"：
     * 我们写进去的永远只有本表那 4 只桶 ⇒ 直接比物品就够了，也绕开了
     * "客户端能不能解析 {@code FilterItemStack}"那个未验证的问题。
     *
     * @param stack 过滤器里的物品栈（可为 {@link ItemStack#EMPTY}）
     * @return 下标；不是我们的桶 ⇒ {@code -1}
     */
    public static int indexOfFilterItem(ItemStack stack) {
        if (stack == null || stack.isEmpty()) {
            return -1;
        }
        for (int i = 0; i < BUCKETS.size(); i++) {
            if (stack.is(BUCKETS.get(i).get())) {
                return i;
            }
        }
        return -1;
    }

    /** @return 第 {@code index} 个液体的色片色（越界 ⇒ 0 = 不画）。 */
    public static int chipColor(int index) {
        if (index < 0 || index >= CHIP_COLORS.length) {
            return 0;
        }
        return CHIP_COLORS[index];
    }

    /**
     * <b>一只桶替哪一个流体登记</b> —— 读原版 {@link BucketItem#content} 公开字段
     * （javap 现核：{@code public final Fluid content;}）。
     *
     * @param holder 桶物品的登记项
     * @return 那个流体；不是桶（不可能，除非有人改了本表）⇒ {@code null}
     */
    private static Fluid fluidOf(DeferredItem<Item> holder) {
        Item item = holder.get();
        return item instanceof BucketItem bucket ? bucket.content : null;
    }
}

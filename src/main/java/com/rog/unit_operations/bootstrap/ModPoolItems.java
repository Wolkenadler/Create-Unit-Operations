/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;

import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.Item;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * <b>池子这一支的物品</b>：阳极铜板 + 两台池子的方块物品。
 *
 * <h2>阳极铜板（{@code copper_anode}）</h2>
 * 旧工程（craftmethod）冶金链里的<b>实物阳极</b>，中文名逐字是「<b>铜阳极板</b>」。
 * 迁移遵守「保留贴图 + 中文名，英文 id 重起」：id 用 {@code copper_anode}，
 * 中文名照旧工程写「铜阳极板」，英文名照旧工程写「Copper Anode」。
 * <p>🔴 同时迁了 {@code textures/item/copper_anode.png} 与
 * {@code models/item/copper_anode.json} <b>两边</b> —— 只搬 PNG 不搬模型
 * 正是旧工程那次「紫黑格、日志零报错」事故的形态。
 *
 * <h2>候选中文名（给用户裁）</h2>
 * 旧工程里与「阳极铜板」相关的近义名不止一个，全部列出供选：
 * <ul>
 *   <li>{@code copper_anode} = <b>铜阳极板</b>（本类注册的就是它，字面最贴「阳极铜板」）；</li>
 *   <li>{@code copper_fire_refined} = 阳极铜（火法精炼后、铸板<b>之前</b>那一步）；</li>
 *   <li>{@code loaded_anode} = 装槽阳极（已装进电解槽的阳极，是<b>下游</b>形态）；</li>
 *   <li>{@code spent_anode} = 残极；{@code anode_slime} = 阳极泥（电解的<b>副产物</b>）。</li>
 * </ul>
 * 已注册的：{@code copper_anode}（阳极）、{@code graphite_electrode}（电极棒）、
 * 以及 2026-10-03 电解精炼第一轮补进的 {@code copper_cathode}（铜种板）、
 * {@code electrolytic_copper}（电解铜）、{@code spent_anode}（残极）、
 * {@code anode_slime}（阳极泥）。仅 {@code loaded_anode} / {@code copper_fire_refined}
 * 仍是候选、未注册。
 *
 * <p>🔴 <b>方块物品挂在本表</b>（而不是 {@link ModItems#ITEMS}）：一个物品属于哪一支，
 * 看它是不是「这一支的方块」的直接产物，比看它名字里有没有 pool 可靠。
 */
public final class ModPoolItems {

    private ModPoolItems() {
    }

    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    /** <b>铜阳极板</b> —— 电解池阳极的实物；本轮唯一迁进来的旧工程物品。 */
    public static final DeferredItem<Item> COPPER_ANODE =
            ITEMS.registerSimpleItem("copper_anode");

    /**
     * <b>石墨电极</b> —— 电解池插进去的电极棒（与铜阳极板成套）。
     *
     * <p>🔴 新做件：旧工程没有这个名字的物品，贴图（{@code textures/item/graphite_electrode.png}）
     * 与模型（{@code models/item/graphite_electrode.json}）<b>同时</b>新建 ——
     * 只搬 PNG 不搬模型正是旧工程「紫黑格、日志零报错」事故的形态。
     *
     * <p>🔸 电解池的电极渲染器只读槽里的 {@code ItemStack}、不认具体物品，
     * 所以本件注册后插进电解池会自动显示，渲染器不用改一行。
     */
    public static final DeferredItem<Item> GRAPHITE_ELECTRODE =
            ITEMS.registerSimpleItem("graphite_electrode");

    /**
     * <b>铜种板</b>（阴极种板）—— 电解精炼里插进阴极的<b>纯铜始极片</b>，
     * 阳极溶解出的铜沉积在它上面长成电解铜。
     *
     * <p>🔴 <b>新做件</b>：老工程一个 {@code cathode} 贴图都没有（已 grep 确认）。
     * 贴图（{@code textures/item/copper_cathode.png}）与模型
     * （{@code models/item/copper_cathode.json}）<b>同时</b>新画/新建 ——
     * 只搬 PNG 不搬模型正是老工程「紫黑格、日志零报错」事故的形态。
     *
     * <p>🔸 它进物品标签 {@code unit_operations:cathode}，与石墨电极并列
     * —— 用户口径「两个板都能参与配方」（二者皆可当阴极）。
     */
    public static final DeferredItem<Item> COPPER_CATHODE =
            ITEMS.registerSimpleItem("copper_cathode");

    /**
     * <b>电解铜</b> —— 铜电解精炼的<b>阴极产物</b>（高纯铜）。
     *
     * <p>🔴 <b>新做件</b>：老工程铜的产物叫 {@code refined_copper}
     * （火法精炼铜），<b>没有</b> {@code electrolytic_copper}
     * —— 铅/银/金/镍/铁/铝都有 {@code electrolytic_*.png}，唯铜缺。
     * 本件贴图照同族 {@code electrolytic_*.png} 的画风新画。
     */
    public static final DeferredItem<Item> ELECTROLYTIC_COPPER =
            ITEMS.registerSimpleItem("electrolytic_copper");

    /**
     * <b>残极</b> —— 阳极溶解到后期剩下的<b>残阳极</b>（电解的副产物/回炉料）。
     *
     * <p>✅ 遗产件：贴图 {@code textures/item/spent_anode.png} 与模型
     * {@code models/item/spent_anode.json} <b>两边</b>都从老工程 craftmethod 迁入
     * （模型里的 {@code layer0} 命名空间已改写为 {@code unit_operations}）。
     * 中文名照老工程逐字「残极」。
     */
    public static final DeferredItem<Item> SPENT_ANODE =
            ITEMS.registerSimpleItem("spent_anode");

    /**
     * <b>阳极泥</b> —— 阳极里不溶的贵金属/杂质沉到槽底的<b>泥状副产物</b>。
     *
     * <p>✅ 遗产件：同 {@link #SPENT_ANODE}，贴图与模型两边都迁，
     * {@code layer0} 命名空间改写为 {@code unit_operations}。中文名照老工程「阳极泥」。
     */
    public static final DeferredItem<Item> ANODE_SLIME =
            ITEMS.registerSimpleItem("anode_slime");

    /** 第四代化学反应池终端的方块物品（创造栏收录；v4 spec 的 CONTROLLER）。 */
    public static final DeferredItem<BlockItem> CHEMISTRY_POOL_TERMINAL_ITEM =
            ITEMS.registerSimpleBlockItem("chemistry_pool_terminal",
                    ModPoolBlocks.CHEMISTRY_POOL_TERMINAL);

    /** 第四代电解池终端的方块物品（创造栏收录；v4 spec 的 CONTROLLER）。 */
    public static final DeferredItem<BlockItem> ELECTROLYSIS_POOL_TERMINAL_ITEM =
            ITEMS.registerSimpleBlockItem("electrolysis_pool_terminal",
                    ModPoolBlocks.ELECTROLYSIS_POOL_TERMINAL);

    public static void register(IEventBus bus) {
        ITEMS.register(bus);
    }
}

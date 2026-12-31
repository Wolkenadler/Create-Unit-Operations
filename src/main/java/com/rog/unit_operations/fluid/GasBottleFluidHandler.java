/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.fluid;

import com.rog.unit_operations.bootstrap.ModDataComponents;
import com.rog.unit_operations.bootstrap.ModItems;

import net.minecraft.world.item.ItemStack;

import net.neoforged.neoforge.fluids.capability.IFluidHandlerItem;
import net.neoforged.neoforge.fluids.capability.templates.FluidHandlerItemStack;

/**
 * <b>气瓶的流体存取器</b> —— 「气体的桶」的那一半。
 *
 * <h2>🔴 为什么是它（而不是让气瓶继承 {@code BucketItem}）</h2>
 * 桶（{@code BucketItem}）自带流体能力，但<b>右键会把流体倒成一个源方块</b>。
 * 用户明确定过「气体<b>别做桶</b>」—— 气要进管网，不该倒在地上。
 * 所以气瓶是<b>自建物品</b>。<b>不倒方块</b>。
 *
 * <h2>🔴 2026-10-06（P8）：<b>不再登记到 <code>Capabilities.FluidHandler.ITEM</code> 上</b></h2>
 * 旧实现把本类登记成气瓶的<b>物品流体能力</b>（{@code ModItemCapabilities}），
 * 理由是让上游 Create 的 {@code GenericItemEmptying} 认得气瓶。代价是
 * <b>用户报障 #3</b>：「<b>气瓶为啥归到分液池了</b>」—— Create 的 JEI
 * {@code ItemDrainCategory.consumeRecipes} 会遍历 JEI 里<b>所有物品</b>
 * （{@code IIngredientManager.getAllIngredients(VanillaTypes.ITEM_STACK)}），
 * 凡带该能力、且 {@code drain} 能倒出流体的，就现造一条「分液」配方收进那一页，
 * 催化剂图标是 {@code create:item_drain}（官方中文「分液池」）
 * ⇒ 按 U 看气瓶 = 看到 Create 的分液页。
 * <p>⇒ P8 把登记<b>整条撤掉</b>（{@code ModItemCapabilities} 已删除）：气瓶不再被
 * Create 的液体装置 / JEI 分液页认领。<b>存取改走本类的直接入口</b>
 * （{@link #of(ItemStack)}）—— 全工程只此一处「物品栈 → 气瓶存取器」的换算：
 * 分气池排空、收集室灌瓶，两边都调它（判据 {@code 工具/check_gas_isolation.py} C10）。
 *
 * <h2>🔴 为什么继承模板而不是自己写 IFluidHandlerItem</h2>
 * {@link FluidHandlerItemStack} 是 NeoForge 的官方模板：读写都落在
 * {@link ModDataComponents#FLUID_CONTENT} 这一个数据组件上，
 * {@code fill}/{@code drain} 的边界（容量、同流体判定、空瓶判定）都替我们写好了。
 * 自己写只会多一处会错的地方。
 * <p>🔸 模板<b>就地改写构造时传进来的那个栈</b>（{@code container.set(...)}，
 * 字节码 + NeoForge 源码现核）⇒ 「拿到的改动」与「手里那只瓶」是同一个对象，
 * 不需要第二份写回逻辑。
 *
 * <h2>🔴 容量 = 1000 mB</h2>
 * 用户口径：「参考液体，计量也是 1000 mB」—— 一桶当量。两个形态（气瓶 / 储气罐）
 * 装同一份 1000 mB。
 *
 * <h2>🔴 一个 id 装多种气</h2>
 * 模板按<b>实例内容</b>回答（读的是这个 {@code ItemStack} 的组件），
 * 所以「氯气瓶 / 氢气瓶」是同一个物品 id 的两种内容，不是两个物品。
 */
public class GasBottleFluidHandler extends FluidHandlerItemStack {

    /** 气瓶容量（mB）—— 一桶当量。 */
    public static final int CAPACITY = 1000;

    /**
     * 给一个气瓶物品栈造一个流体存取器。
     *
     * @param container 气瓶物品栈（存取器直接读写它上面的 {@code fluid_content} 组件）
     */
    public GasBottleFluidHandler(ItemStack container) {
        super(ModDataComponents.FLUID_CONTENT, container, CAPACITY);
    }

    /**
     * 🔴 <b>全工程唯一的「物品栈 → 气瓶存取器」换算</b>（P8 起的能力登记撤离后的替代入口）。
     *
     * <p>旧写法是 {@code stack.getCapability(Capabilities.FluidHandler.ITEM)}；撤登记之后
     * 那一路恒 {@code null} ⇒ 改由本方法直接认物品 id。两处调用方
     * （分气池排空 {@code GasDrainBlockEntity}、收集室灌瓶 {@code GasChamberBlockEntity}）
     * 都走它，<b>不各写一份 instanceof</b>。
     *
     * <p>🔸 <b>不是气瓶 ⇒ {@code null}</b>（与 NeoForge 能力查询「没有能力就 null」同语义）
     * —— 调用方据此判「这物品我处理不了」，不需要再问第二个问题。
     *
     * @param stack 任意物品栈（可为 {@code null} / 空栈）
     * @return 指向<b>该栈本身</b>的存取器；不是气瓶 ⇒ {@code null}
     */
    public static IFluidHandlerItem of(ItemStack stack) {
        if (stack == null || stack.isEmpty() || !stack.is(ModItems.GAS_BOTTLE.get())) {
            return null;
        }
        return new GasBottleFluidHandler(stack);
    }
}

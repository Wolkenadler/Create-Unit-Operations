/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.menu;

import java.util.List;

import net.minecraft.resources.ResourceLocation;

/**
 * <b>「滑块选一种流体」面板背后的那个东西</b> —— 分离器（选气）与
 * 智能流体管道（选过滤的液体）<b>各实现一份</b>，屏幕那半边因此可以完全共用
 * （见 {@code client/FluidChoiceScreen}）。
 *
 * <h2>🔴 为什么是接口而不是"把两边的 BE 合成一个基类"</h2>
 * 两边的存储根本不同：分离器存的是<b>我们自己的一个下标 / 流体 id</b>（BE 的 NBT），
 * 智能管道存的是 <b>Create 的 {@code FilteringBehaviour} 里的一只 {@code ItemStack}</b>
 * （我们把"哪种液体"编码成"那只液体对应的桶物品"）。硬合成一个基类会逼着其中一边
 * 说谎（要么智能管道假装自己有 NBT，要么分离器假装自己有 FilteringBehaviour）。
 * 接口只要求四件事：<b>几种 / 都是谁 / 当前选的是第几个 / 选第几个</b>。
 *
 * <h2>🔴 顺序就是协议的一部分</h2>
 * {@link #options()} 的<b>下标</b>就是屏幕发过来的"按钮号"
 * （原版 {@code ServerboundContainerButtonClickPacket} 只带一个 int）。
 * 所以：
 * <ul>
 *   <li>客户端与服务端必须在<b>同一份清单、同一个顺序</b>上取值
 *       （两边都从同几个注册项派生 ⇒ 不可能分叉）；</li>
 *   <li>清单<b>中间插一项</b>会让老存档的选择漂到别的流体上 —— 所以分离器的存档
 *       写的是<b>流体 id 字符串</b>（{@code GasSeparatorBlockEntity.KEY_SELECTED}），
 *       不是下标（这是"可扩展性"的硬前提）。</li>
 * </ul>
 *
 * <h2>🔴 读的那一半：不另存一份</h2>
 * {@link #selectedIndex()} 必须<b>现场读真值源</b>（分离器读 BE 的字段、智能管道读
 * {@code FilteringBehaviour}）—— 屏幕<b>不许</b>自己记一份"界面用的选中项"
 * （本工程忌两本账；判据见 {@code 工具/check_gas_separator.py} 的「UI 往返」那一组）。
 */
public interface FluidChoiceTarget {

    /** @return 可选流体的种数（0 ⇒ 面板画成空的，不许崩）。 */
    int count();

    /**
     * <b>可选流体的完整 id（按显示顺序）</b>。
     * <p>🔴 这个顺序就是"按钮号"的语义 —— 增删项只能往<b>尾部</b>加，
     * 中间插会让老档的选择漂（见类 javadoc）。
     *
     * @return 只读清单
     */
    List<ResourceLocation> options();

    /**
     * <b>当前选中的是第几个</b>（屏幕画高亮的唯一读数）。
     *
     * @return 下标；"什么都没选" ⇒ 允许返回 {@code -1}
     */
    int selectedIndex();

    /**
     * <b>选中第 {@code index} 个</b>（屏幕把下标当"按钮号"发过来，服务端调）。
     *
     * <p>🔴 越界必须<b>什么都不做</b>（不许静默改成 0 —— 那会把"点歪了"变成
     * "悄悄改了机器设置"）。
     *
     * @param index 目标下标
     */
    void select(int index);

    /**
     * 第 {@code index} 个流体的 id（越界 ⇒ {@code null}）。
     *
     * @param index 下标
     * @return 流体 id
     */
    default ResourceLocation optionAt(int index) {
        List<ResourceLocation> list = options();
        if (index < 0 || index >= list.size()) {
            return null;
        }
        return list.get(index);
    }
}

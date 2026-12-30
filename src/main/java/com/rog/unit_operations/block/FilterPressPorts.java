/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>压滤机的面 → 端口真值表（纯类，零 {@code net.minecraft} import）</b>。
 *
 * <h2>🔴 为什么把「哪个面能做什么」抽成一个纯类</h2>
 * 端口语义同时被三处消费：<b>方块 / BE 的能力注册</b>（{@code IItemHandler} /
 * {@code IFluidHandler} 按面分派）、<b>模型 / 手册</b>（左浆料 / 右滤液 / 前顶滤布 /
 * 前底滤饼 / 背轴）、以及<b>离线自测</b>。三处各写一份旋转表的后果是静默的：
 * 改了模型上的端口面、能力却还开在旧面 ⇒ 管道「接上就是不连」、漏斗「放上去就是不进」。
 * <p>⇒ 把「相对面」与「角色」收敛到这里；渲染 / 方块 / BE 只做转发。
 *
 * <h2>🔴 相对面怎么来的（与 {@code FACING} 同一套旋转）</h2>
 * 机器正面 = {@code FACING}（模型 authored 正面 = {@code north}，与 staging
 * blockstate 的 {@code facing=north → y=0} 一致）。世界方向用 MC 的
 * {@link net.minecraft.core.Direction#get2DDataValue()} 口径：<b>S=0, W=1, N=2, E=3</b>。
 * <ul>
 *   <li>{@code delta = (side2d - facing2d + 4) % 4}</li>
 *   <li>{@code 0 = FRONT}（正面）</li>
 *   <li>{@code 1 = RIGHT}（机器右侧 / 顺时针）</li>
 *   <li>{@code 2 = BACK}（背面，应力轴）</li>
 *   <li>{@code 3 = LEFT}（机器左侧 / 逆时针）</li>
 * </ul>
 * 竖直面（UP / DOWN）不看水平 delta，直接落 {@link Side#TOP} / {@link Side#BOTTOM}。
 *
 * <h2>端口口径（取自预览页机器卡）</h2>
 * <ul>
 *   <li>流体：<b>LEFT = 浆料进</b>（只进）、<b>RIGHT = 滤液出</b>（只出）；</li>
 *   <li>物品：<b>TOP = 滤布进</b>、<b>FRONT = 滤布进 + 滤饼出</b>、
 *       <b>BOTTOM = 滤饼出</b>；</li>
 *   <li>应力：<b>BACK = 应力轴</b>（方块的 {@code hasShaftTowards} 用 {@link #isShaftFace}）。</li>
 * </ul>
 */
@Deprecated
public final class FilterPressPorts {

    private FilterPressPorts() {
    }

    /** 相对机器正面的六个面。 */
    public enum Side {
        /** 正面（模型 north）。 */
        FRONT,
        /** 背面（模型 south）。 */
        BACK,
        /** 机器左侧。 */
        LEFT,
        /** 机器右侧。 */
        RIGHT,
        /** 顶面。 */
        TOP,
        /** 底面。 */
        BOTTOM
    }

    /** 流体端口角色。 */
    public enum FluidRole {
        /** 这个面不暴露流体能力。 */
        NONE,
        /** 浆料进：只允许 fill。 */
        SLURRY_IN,
        /** 滤液出：只允许 drain。 */
        FILTRATE_OUT
    }

    /** 物品端口角色。 */
    public enum ItemRole {
        /** 这个面不暴露物品能力。 */
        NONE,
        /** 只允许送入滤布。 */
        CLOTH_IN,
        /** 只允许取出滤饼。 */
        CAKE_OUT,
        /** 滤布进 + 滤饼出（正面）。 */
        CLOTH_IN_CAKE_OUT
    }

    /** 竖直面标记：底面。 */
    public static final int VERTICAL_DOWN = 0;
    /** 竖直面标记：水平面（侧 / 前 / 后）。 */
    public static final int VERTICAL_MIDDLE = 1;
    /** 竖直面标记：顶面。 */
    public static final int VERTICAL_UP = 2;

    /**
     * 把「世界方向」换算成「相对机器正面的面」。
     *
     * @param facing2d 方块 {@code FACING} 的 {@code get2DDataValue()}（S=0,W=1,N=2,E=3）
     * @param side2d   被问那一面的 {@code get2DDataValue()}；
     *                 竖直面传 0 即可（{@code vertical != VERTICAL_MIDDLE} 时忽略）
     * @param vertical {@link #VERTICAL_DOWN} / {@link #VERTICAL_MIDDLE} / {@link #VERTICAL_UP}
     * @return 相对面；{@code vertical} 越界时按水平面处理（防御）
     */
    public static Side relativeSide(int facing2d, int side2d, int vertical) {
        if (vertical == VERTICAL_UP) {
            return Side.TOP;
        }
        if (vertical == VERTICAL_DOWN) {
            return Side.BOTTOM;
        }
        int delta = Math.floorMod(side2d - facing2d, 4);
        return switch (delta) {
            case 0 -> Side.FRONT;
            case 1 -> Side.RIGHT;
            case 2 -> Side.BACK;
            default -> Side.LEFT;
        };
    }

    /**
     * 流体端口角色（左进右出）。
     *
     * @param side 相对面
     * @return 该面的流体角色
     */
    public static FluidRole fluidRole(Side side) {
        if (side == null) {
            return FluidRole.NONE;
        }
        return switch (side) {
            case LEFT -> FluidRole.SLURRY_IN;
            case RIGHT -> FluidRole.FILTRATE_OUT;
            default -> FluidRole.NONE;
        };
    }

    /**
     * 物品端口角色（顶/前滤布进、前/底滤饼出）。
     *
     * @param side 相对面
     * @return 该面的物品角色
     */
    public static ItemRole itemRole(Side side) {
        if (side == null) {
            return ItemRole.NONE;
        }
        return switch (side) {
            case TOP -> ItemRole.CLOTH_IN;
            case FRONT -> ItemRole.CLOTH_IN_CAKE_OUT;
            case BOTTOM -> ItemRole.CAKE_OUT;
            default -> ItemRole.NONE;
        };
    }

    /**
     * 这一面是不是应力轴面（背面）。
     *
     * @param side 相对面
     * @return 只有 {@link Side#BACK}
     */
    public static boolean isShaftFace(Side side) {
        return side == Side.BACK;
    }

    /**
     * <b>顶块是否恰好在底块正上方</b>（1×1×2 的唯一合法叠法）。
     *
     * @param bottomY 底块 y
     * @param topY    顶块 y
     * @return {@code topY == bottomY + 1}
     */
    public static boolean isTopDirectlyAbove(int bottomY, int topY) {
        return topY == bottomY + 1;
    }

    /**
     * <b>结构是否完整</b>：正上方是顶块，且顶块朝向与底块一致。
     *
     * <p>朝向也要一致：顶块的压头 / 背轴模型是按 {@code FACING} 旋转的；
     * 朝向不一致时即使两块叠在一起，视觉与端口也会错位，按未成型处理。
     *
     * @param topPresent    正上方是不是 {@code filter_press_top}
     * @param facingMatches 顶块 {@code FACING} == 底块 {@code FACING}
     * @return 两者都为真
     */
    public static boolean structureComplete(boolean topPresent, boolean facingMatches) {
        return topPresent && facingMatches;
    }
}

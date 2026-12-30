/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.gas.network;

/**
 * <b>异流同管的碰撞判据 —— 纯类、零 MC import</b>。
 *
 * <p>一个输运件同时收到两股不同（或同流体但成分组件不同）的流 ⇒ <b>碰撞</b>：
 * 不混合、不损耗（清掉本格各连接上的流，流体留在各自端点罐里），不做化学反应。
 */
public final class GasFlowCollision {

    private GasFlowCollision() {
    }

    /**
     * 两股流是否碰撞：两者都非空且 <b>不是</b> {@code isSameFluidSameComponents}。
     */
    public static boolean collides(boolean firstEmpty, boolean secondEmpty,
                                   boolean sameFluidSameComponents) {
        return !firstEmpty && !secondEmpty && !sameFluidSameComponents;
    }

    /** 碰撞后本格的动作：清流（不混、不耗）。 */
    public static boolean clearsFlows() {
        return true;
    }
}

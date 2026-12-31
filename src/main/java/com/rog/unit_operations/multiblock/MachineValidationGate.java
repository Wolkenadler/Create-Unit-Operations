/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.multiblock;

/**
 * <b>结构核对的「这次到底能不能下结论」闸门</b> —— 纯类，零 MC import。
 *
 * <h2>🔴 为什么未加载区块不能判「未成型」</h2>
 * 45 格里只要有一格在未加载区块，{@code getBlockState} 会返回空气。
 * 若直接把空气喂给成型判定 ⇒ 结论是「缺 N 格」，玩家会看到机器无故散架、
 * 控制器停机；而原因只是玩家走远了一个区块。正确口径：
 * <b>本次不下结论</b>（保留上一次态并下 tick 重试），只有「全部格都加载」
 * 时才允许把 {@code formed / missing} 写进状态机。
 *
 * <p>本类把这条分支抽成纯函数，离线自测可直接断言
 * {@code decide(false, true) == PENDING_UNLOADED}，不必进游戏。
 */
public final class MachineValidationGate {

    private MachineValidationGate() {
    }

    /** 一次结构核对的可能状态。 */
    public enum Status {
        /** 全部加载且每格都对 ⇒ 成型。 */
        FORMED,
        /** 全部加载但至少一格不对 ⇒ 未成型（可报缺格表）。 */
        MISSING,
        /** 有格未加载 ⇒ <b>本次不下结论</b>，保留上一次态并下 tick 重试。 */
        PENDING_UNLOADED
    }

    /**
     * @param allChunksLoaded 该机器的所有格是否都已加载
     * @param formed          若全部加载，成型判定结果
     * @return 本次可以写进状态机的结论
     */
    public static Status decide(boolean allChunksLoaded, boolean formed) {
        if (!allChunksLoaded) {
            return Status.PENDING_UNLOADED;
        }
        return formed ? Status.FORMED : Status.MISSING;
    }

    /**
     * @param status 状态
     * @return 这次是否得到了结论性判定（{@code false} ⇒ 下 tick 必须重试）
     */
    public static boolean isConclusive(Status status) {
        return status == Status.FORMED || status == Status.MISSING;
    }
}

/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>机器「手动开始 / 停止」统一切换协议（纯类，零 MC import）</b>（2026-12-30）。
 *
 * <h2>协议</h2>
 * <ul>
 *   <li>所有机器面板的「开始 / 停止」按钮共用按钮号 {@link #BTN_TOGGLE} = 64：屏幕
 *       {@code handleInventoryButtonClick(containerId, 64)} → 服务端各 Menu 的
 *       {@code clickMenuButton} → 复核 {@code stillValid} → {@link ManualRunnable} 的
 *       {@code setManualRunEnabled} / {@code toggleManualRunEnabled} → 改 BE 状态并同步回客户端。</li>
 *   <li>64 避开已有面板按钮号：分离塔 0..25（0..7 选气、8..25 放掉位）、终局
 *       {@link EndgameMachineControl} 0..18、工位 0（取出产物）与 10..13（档位）。</li>
 *   <li>按钮 64 不进 {@link EndgameMachineControl#isProtocolButton} —— 那是终局图标键协议，
 *       统一开关由各机器 Menu 自己处理。</li>
 * </ul>
 *
 * <h2>默认语义（可切换，只改 {@link #DEFAULT_ENABLED}）</h2>
 * <ul>
 *   <li>{@code false}（<b>当前批准口径，语义 A</b>）：默认待机 —— 新放置 / 旧存档缺键的机器
 *       一律先停着，必须按「开始」才运行；停止 = 冻结进度、保留已扣输入与批次，再按恢复。</li>
 *   <li>{@code true}（语义 B）：保持原有自动运行，按钮只做「停止 / 继续」。</li>
 * </ul>
 * 一旦玩家按过开关，显式状态以 {@link #NBT_KEY} 持久到 BE NBT（默认值只用于「读不到键」时）。
 */
public final class ManualRunControl {

    private ManualRunControl() {
    }

    /** 所有机器菜单共用的「手动开始 / 停止」按钮号（避开 0..25 / 0..18 / 0,10..13）。 */
    public static final int BTN_TOGGLE = 64;

    /** 默认运行开关：false = 默认待机（语义 A）；true = 保持自动（语义 B）。 */
    public static final boolean DEFAULT_ENABLED = false;

    /** 手动运行开关的存档键（所有 BE 共用；同时进 update tag，客户端 BE 可读）。 */
    public static final String NBT_KEY = "ManualRunEnabled";

    /** @return 该按钮号是不是统一的手动运行开关。 */
    public static boolean isToggleButton(int buttonId) {
        return buttonId == BTN_TOGGLE;
    }

    /** @return 该 BE 的手动运行开关是否打开（null 安全，false）。 */
    public static boolean isEnabled(ManualRunnable be) {
        return be != null && be.isManualRunEnabled();
    }

    /** 切换手动运行开关（null 安全，false）。 */
    public static boolean toggle(ManualRunnable be) {
        return be != null && be.toggleManualRunEnabled();
    }
}

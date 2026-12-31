/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

/**
 * 标记接口：<b>这件工具带"范围采掘"能力</b>（合金镐 / 合金锹）。
 *
 * <h2>🔴 为什么是一个空接口，而不是一个布尔字段</h2>
 * 判定发生在 {@link ModEvents#onBlockBreak} 里，那里拿到的是
 * {@code ItemStack} ⇒ 它只能问"这个 Item 是不是那种工具"。
 * <ul>
 *   <li><b>空接口</b>：在**类型层面**回答这个问题 —— 加一件新工具时，
 *       它要么实现了接口、要么没有，**没有第三种可能**；</li>
 *   <li>布尔字段：要有人记得在注册时把它设对，**忘了设就是静默失效**
 *       （本工程记过很多次这类病）。</li>
 * </ul>
 *
 * <h2>🔴 开关：<b>潜行 = 展开 3×3</b>（默认单格）</h2>
 * 用户 2026-10-03：「合金稿和锹**要给个能力开关**」。
 * 约定取**通用做法**：默认**只挖一格**，**按住潜行**才展开 3×3。
 * 实现见 {@link ModEvents#onBlockBreak}（那里那句
 * {@code if (!player.isShiftKeyDown()) { return; }} —— 不潜行直接退回单格）。
 * 好处：**零 UI、零 keybind、零网络包**，而且玩家一看就懂。
 * <p>🔴 <b>沿革（旧句逐字留此，可核对、可回滚，不删）</b>：本 javadoc 曾写作
 * 「<b>潜行 = 只挖一格</b>」／「**按住潜行 = 退回单格**」—— 那是**更早版本**的口径，
 * 与现在的实现**正好相反**（更早那版是"潜行 = 只挖一格、不潜行 = 3×3"）。
 * 用户 2026-10-03 把方向翻了过来（原话：「**工具那里你改成默认单格**」），
 * 旧句没跟着改，于是这份 javadoc 与 {@code ModEvents} 打架。本次按代码更正。
 * <p>⚠️ <b>要做"按一下永久切换"的持久开关</b>，需要 keybind + 网络包
 * + 一个存进物品的 data component —— 那是另一批工作，用户已同意放到以后。
 */
public interface AreaMiner {
}

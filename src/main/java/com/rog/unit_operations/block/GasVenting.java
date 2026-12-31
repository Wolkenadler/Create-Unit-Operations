/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>「哪里会直接漏掉、哪里不漏」的唯一真值点</b> —— 纯类、
 * <b>零 {@code net.minecraft} import</b> ⇒ 离线自测可直接对着真类跑真值表（注入即红）。
 *
 * <h2>🔴 它守的是用户的哪句话（原话，唯一权威）</h2>
 * <pre>
 *   2026-10-03：「气体管道末端没东西的话气体直接消散掉，
 *                但那些气体方块不是，默认他们自带自动控制阀门」
 *
 *   2026-10-06：「只有气体接口和气体管道的末端
 *                还有两个池子生成的未收集的气会直接漏掉消失，
 *                其他的不会，默认有封装气体的能力」
 * </pre>
 * ⇒ 本类只剩<b>气体管道的开口端</b>这一处判据（{@link #openEndDrains}）；
 * 旧 {@code gas_port} 接口的 {@code unconnectedPortDrains} 已随退役删除（2026-12-27 第 5 期）。
 * 「两个池子未收集的气」那一份不在这里（它在池子自己的文件里，另一路）。
 *
 * <h2>🔴 2026-10-06 用户两次裁定：封口臂不算开口端；但「对端是管子」的那根要算</h2>
 *
 * <h3>① 第一次裁定：「封口臂是封住的，不算开口端」</h3>
 * 上一轮发现并报给用户：「<b>储气罐上只接一根管子 —— 气会从管子那头漏掉，还会把罐里的气
 * 持续吸出来放掉</b>」。根因是 {@code GasPipeBlock#updateBlockState} 的<b>单开口端特判</b>
 * （刷完六向后恰好只有一个方向连着东西 ⇒ 把它的<b>对面</b>也置真，长出那句注释里写的
 * 「封口臂」），而那根臂恰好满足旧的放空判据。
 * <p>用户 2026-10-06 裁定：<b>「封口臂是封住的，不算开口端」</b>
 * ⇒ 判据拆出 {@link #isCapArm}，把「封口臂」那一档从放空里<b>排除</b>。
 * <p>⚠️ <b>第一次口径的代价（用户已确认不能接受）</b>：方块层按「<b>恰好一根连接</b>」补臂，
 * 而<b>管网末端那一段</b>（一串管子走到头、最后一根只连了前一根）也正好是「恰好一根连接」
 * ⇒ 它<b>也被认成封口臂</b> ⇒ 那一端不再放空 ⇒ <b>#11 复发</b>
 * （「泵气时气体管道里的气会停住」最硬的那条又回来了）。
 *
 * <h3>② 第二次裁定（本版落地）：<b>按「对端是什么」区分</b></h3>
 * 用户 2026-10-06 拍板：
 * <pre>
 *   唯一那一根连接，接的是【装置】⇒ 封口臂、不漏；
 *                     接的是【另一根管子】⇒ 那是真末端、要漏。
 * </pre>
 * 现实对应（写进 {@link #isCapArm} 当理由）：从设备上伸出来的一截短管是
 * <b>管嘴（nozzle）</b>，端头是法兰盖、<b>本来就封着</b>；而<b>管路</b>的尽头
 * 没接东西就是<b>敞口</b>。
 * <p>⇒ 判据在「恰好一根」这一档上<b>再问一维</b>：那一根接的是装置还是管子。
 * 「装置 / 管子」的分类真值源在 {@link GasConnection#isGasDevice} /
 * {@link GasConnection#isGasPipe}（本类<b>不</b>另写名单）。
 * <p>🔸 <b>方块层一行没动</b>：封口臂照旧按「恰好一根连接」补出来（画面 / 模型不变，用户
 * 明确「2 就行」）—— 变的只是<b>输运层要不要把那一根当开口端放空</b>。
 *
 * <p>⚠️ <b>本类不许把口径私自分叉</b>：补臂的规则在方块层 {@code GasPipeBlock}，
 * 本类只负责「按补臂规则反推哪一根是封口臂」—— 两处一旦不同步，症状是静默的
 * （有的布局漏、有的不漏，最难查）。
 *
 * <h2>🔴 为什么必须是「纯类 + 单一真值点」，而不是各写一个 {@code if}</h2>
 * 与 {@link GasConnection} 同一条理由：这条规则有<b>两个</b>调用点（管道 / 接口），
 * 而「谁能接」已经有过一次「两本账 ⇒ 静默分叉」的教训。只要有人在自己家里写
 * 第二份 {@code if (!connected) drain()}，两个放空点的口径就会分家
 * （症状是「接口会漏、管子不漏」这种一半对一半的怪事，最难查）。
 * ⇒ 口径：<b>凡是要问「这里漏不漏」，只能调本类</b>。要改规则，改这里，调用方一行不用动。
 *
 * <h2>🔴 为什么它不做成「每 tick 扫六面」</h2>
 * 性能口径（{@code memory/mc-unit-operations.md} §四·五：不要有很多每 tick 计算）：
 * 本类只提供<b>判据</b>，节流一律在调用方（管道的 {@code step()} 与接口的
 * {@code serverTick()} 都挂在既有节拍上）⇒ <b>零新增每 tick 开销</b>。
 *
 * @see GasConnection 「谁和谁能接」的真值点（本类只管「接不上会怎样」）
 * @see GasFlow 一格的量怎么搬到邻格（放空的<b>步长</b> {@code STEP_MAX} 在那边）
 */
public final class GasVenting {

    /** 工具类，不许实例化。 */
    private GasVenting() {
    }

    /**
     * <b>本格朝空气的那根臂是不是「封口臂」</b> —— 纯布尔，离线可断言。
     *
     * <p>🔴 <b>判据（用户 2026-10-06 两次裁定叠加后的口径）</b>：
     * <ol>
     *   <li><b>方块层的前提</b>：{@code GasPipeBlock#updateBlockState} 的第 ② 步 ——
     *       刷完六向后若<b>恰好只有一个</b>方向连着东西，就把它的<b>对面</b>也置真，
     *       长出那根「封口臂」。于是「本格有朝空气的臂 + 恰好一根接着东西」就是那根补出来的臂；</li>
     *   <li><b>用户第二次裁定（本版新增的那一维）</b>：<b>那一根接的必须还是「装置」</b>
     *       —— 从设备上伸出来的一截短管是<b>管嘴（nozzle）</b>，端头是法兰盖、本来就封着；
     *       若那唯一一根接的是<b>另一根管子</b>，那是管网真末端、管口敞着 ⇒ <b>不是</b>封口臂。</li>
     * </ol>
     * ⇒ 判据 = <b>有朝空气的臂 && 恰好一根连接 && 那一根接的是装置</b>。
     *
     * <p>⚠️ 反过来说清「不是什么」：
     * <ul>
     *   <li>{@code movableArmCount == 0} ⇒ <b>不是</b>封口臂（方块层第 ② 步只在「恰好一根」时
     *       动手；0 根时那些臂来自第 ③/④ 步的默认置位）⇒ 是<b>真开口端</b>（一根都没接上）；</li>
     *   <li>{@code movableArmCount >= 2} ⇒ <b>不是</b>封口臂（第 ② 步已经提前返回）；</li>
     *   <li>{@code movableArmCount == 1} 但那根接的是<b>管子</b>（{@code deviceArmCount == 0}）
     *       ⇒ <b>不是</b>封口臂 ⇒ 那是<b>管网真末端</b>，要漏（#11 的验收目标）。</li>
     * </ul>
     *
     * @param hasAirFacingArm 本格有没有「开着、却朝空气」的臂（那一面无可搬邻居）
     * @param movableArmCount 本格有几根臂真接上了东西（我们的管 / 交出 GasHandler 的端点件）
     * @param deviceArmCount  上面那些臂里，接的是<b>装置</b>（端点件）的那几根
     *                        （分类真值源：{@link GasConnection#isGasDevice}）
     * @return 朝空气的那根臂是「封口臂」⇒ {@code true}
     */
    public static boolean isCapArm(boolean hasAirFacingArm, int movableArmCount, int deviceArmCount) {
        return hasAirFacingArm && movableArmCount == 1 && deviceArmCount == 1;
    }

    /**
     * <b>① 气体管道这一拍要不要放空</b> —— 纯布尔，离线可断言。
     *
     * <p>判据有三个输入（🔴 <b>2026-10-06 换过两次入参语义</b>，见下面的「沿革」）：
     * <ul>
     *   <li>{@code hasAirFacingArm} —— 本格<b>有没有</b>「开着、却朝空气」的臂：
     *       那一面的方向布尔为真，但那一面<b>没有任何可搬的邻居</b>
     *       （既不是我们的另一个管道格，{@code GasHandlers.get(...)} 也是 {@code null}）；</li>
     *   <li>{@code movableArmCount} —— 本格<b>有几根臂真接上了东西</b>
     *       （我们的管道格 / 朝我们这一面交出 {@code GasHandler} 的端点件）；</li>
     *   <li>{@code deviceArmCount} —— 上面那些臂里，接的是<b>装置</b>的那几根
     *       （用户 2026-10-06 第二次裁定新增的那一维）。</li>
     * </ul>
     * 真值表：
     * <pre>
     *   hasAirFacingArm | movableArmCount | deviceArmCount | 放空？
     *        false      |      任意        |     任意        | false   （本格压根没有朝空气的臂）
     *        true       |        0        |      0         | TRUE    （← 谁也没接上：「真开口端」/ 孤立管）
     *        true       |        1        |      1         | false   （← 🔴 封口臂：唯一一根接的是「装置」）
     *        true       |        1        |      0         | TRUE    （← 🔴 唯一一根接的是「管子」：管网真末端）
     *        true       |     2 及以上      |     任意        | TRUE    （不是封口臂 —— 特判只在「恰好一根」时动手）
     * </pre>
     * 🔸 <b>布局对照（用户那张表，2026-10-06）</b>：
     * <pre>
     *   甲 储气罐 + 一根管（管子另一头悬空）  ⇒ (true, 1, 1) ⇒ 不漏（用户要的）
     *   乙 管网末端那一段                    ⇒ (true, 1, 0) ⇒ 漏   （#11 的验收目标）
     *   丙 T / 十字上伸出的那截朝空气的支管   ⇒ (true, 1, 0) ⇒ 漏
     *      （它自己只连分叉本体一处，而分叉本体也是管 ⇒ 唯一邻居是管子 ⇒ 真末端）
     *   丁 孤立管（一根都没接上）             ⇒ (true, 0, 0) ⇒ 判据为真
     *      （⚠️ 但那种管格无可搬邻居 ⇒ 气进不来 ⇒ 实机≈无动作）
     *   戊 直管两头都接上                     ⇒ (false, ≥2, *) ⇒ 不适用（本格没有朝空气的臂）
     * </pre>
     *
     * <p>🔴 <b>沿革（入参语义换过两次，旧真值表逐字留着）</b>：
     * <pre>
     *   2026-10-06 之前（#11 那一轮落地时），本方法逐字是：
     *     public static boolean openEndDrains(boolean armOpen, boolean hasMovableNeighbour) {
     *         return armOpen && !hasMovableNeighbour;
     *     }
     *     armOpen | hasMovableNeighbour | 放空？
     *       false |       false         | false   （这一面根本没开）
     *       false |       true          | false
     *       true  |       false         | TRUE    （← 用户说的「开口端」）
     *       true  |       true          | false   （← 接上了东西，气走那边）
     *   🔴 旧口径「开着的面 + 没有任何可搬的邻居 ⇒ 放空」把<b>两种东西混成了一种</b>：
     *   ① 真开口端；② 方块层单开口端特判补出来的<b>封口臂</b>。
     *   用户 2026-10-06 报「储气罐上只接一根管子 —— 气会从管子那头漏掉」后裁定
     *   「封口臂是封住的，不算开口端」⇒ 拆出 {@link #isCapArm} 并把那一档排除。
     *
     *   2026-10-06 第一次收窄（本版改掉的），本方法逐字是：
     *     public static boolean openEndDrains(boolean hasAirFacingArm, int movableArmCount) {
     *         return hasAirFacingArm && !isCapArm(hasAirFacingArm, movableArmCount);
     *     }
     *     isCapArm(hasAirFacingArm, movableArmCount) = hasAirFacingArm && movableArmCount == 1
     *     hasAirFacingArm | movableArmCount | 放空？
     *        false      |   0 / 1 / 2 …   | false   （本格压根没有朝空气的臂）
     *        true       |        0        | TRUE    （← 谁也没接上：「真开口端」）
     *        true       |        1        | false   （← 封口臂，用户裁定不放空）
     *        true       |     2 及以上      | TRUE    （不是封口臂）
     *   🔴 这一版把「恰好一根连接」**一律**当封口臂，于是<b>管网末端那一段也被封上了</b>
     *   （末端同样只有一根连接）⇒ #11 复发。用户 2026-10-06 拍板「按对端是什么区分」
     *   （装置 ⇒ 封口臂；管子 ⇒ 真末端）⇒ 本方法加上第三维 {@code deviceArmCount}。
     * </pre>
     *
     * <p>🔴 <b>这就是 P1 那轮静默丢掉、2026-10-06 补回来的那条规则</b>：旧版继承 Create 的
     * {@code OpenEndedPipe} 时，「开口端 ⇒ 排空」是<b>白送</b>的（Create 自己每拍清空）；
     * 我们脱离 Create 之后它<b>整条消失</b>（全仓只剩注释与文案）⇒ 死胡同里的气永久冻住，
     * 泵还在往里推、管格推到 1000 后连泵也搬不动 —— 这就是用户报的
     * <b>「泵气时气体管道里的气会停住」最硬的一条</b>。
     *
     * <p>⚠️ <b>别把「装置」也算进来</b>（用户 2026-10-03：「千万别把'装置'也一起放空，
     * 那会把罐子变成筛子」）：判据只作用在 {@code GasPipeBlockEntity} 自己那一步里，
     * 端点件（罐 / 瓶 / 收集室 / 分离器 / 泵 / 分气池 / 接口自己的罐）一律不调本方法。
     *
     * <p>🔴 <b>副作用（如实记，这是用户要的）</b>：这条一上，<b>把管子当临时仓库会漏气</b>
     * —— 想留住气就把两端都接进装置 / 储气罐，或者用储气罐存。
     * <p>🔸 <b>2026-10-06 第二次裁定把上一条的「代价」还回去了</b>：第一次口径下
     * 「管道放空在实机上≈不再发生」的那个缺口<b>已经补上</b> —— 管网末端（唯一邻居是管子）
     * 重新会漏；只有真正的管嘴（唯一邻居是装置）才封。⚠️ 仍<u>存留</u>的一条：
     * 「孤立管」那一档虽然判据为真，但那种管格本来就存不住气（无可搬邻居）⇒ 实际观感≈无动作。
     *
     * @param hasAirFacingArm 本格有没有「开着、却朝空气」的臂（那一面无可搬邻居）
     * @param movableArmCount 本格有几根臂真接上了东西（我们的管 / 交出 GasHandler 的端点件）
     * @param deviceArmCount  上面那些臂里接的是<b>装置</b>的那几根
     * @return 该把本格的缓冲按 {@code GasFlow.STEP_MAX} 丢一份 ⇒ {@code true}
     */
    public static boolean openEndDrains(boolean hasAirFacingArm, int movableArmCount,
                                        int deviceArmCount) {
        return hasAirFacingArm && !isCapArm(hasAirFacingArm, movableArmCount, deviceArmCount);
    }
}

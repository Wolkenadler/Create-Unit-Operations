/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>光刻曝光这一环的数值口径 —— 这台机器全部「量」的唯一真值点</b>。
 *
 * <h2>🔴 为什么这些数全在这一个纯类里（照 {@link ElectrolysisBalance} 的做法）</h2>
 * <ol>
 *   <li><b>单一真值点</b>：控制器的 tick 逻辑、面板读数、护目镜读数、判据都读这里，
 *       任何一处都<b>不许</b>再抄一个数字。调参只改这一个文件。</li>
 *   <li><b>纯类</b>：本类<b>一个 {@code net.minecraft} import 都没有</b>（签名里也没有），
 *       所以能在不启动 FML 的离线自测里被逐条断言 —— 这是让「改坏一个数就报红」
 *       成为可能的唯一办法（{@code UnitOperationsSelfTest} 第 1 组守这条资格）。</li>
 *   <li><b>配方 JSON 里不写任何数量</b>：{@code data/unit_operations/recipe/lithography_exposure_*.json}
 *       只写<b>身份</b>（掩模版物品 / 涂胶晶圆物品 / 产出晶圆物品的 id），
 *       刻数 / FE / 产出个数全部在本类 ⇒ 结构上不可能出现「JSON 一个数、Java 一个数」。</li>
 * </ol>
 *
 * <h2>🔴 这些是「先让机器能跑起来测」的量级，不是最终平衡值</h2>
 * 方案 {@code 思路-光刻机.md §4.3} 只给量级建议（耗时「数十秒级」、功耗「数千 FE/t 级」），
 * 并<b>明说具体数字留到配方阶段</b>。本轮就是那个配方阶段，取的是
 * 「实机十秒内能看到产物 + 一次循环吃得下一个蓄电罐」的量级：
 * <ul>
 *   <li>耗时 {@link #TICKS_PER_OPERATION} = 200 刻 = <b>10 秒</b>（方案建议「数十秒」，
 *       本轮取更容易实测的<b>十秒级</b>；量级建议本就不写死）；</li>
 *   <li>功耗 {@link #FE_PER_TICK} = <b>1024 FE/t</b>（方案说「数千」，这里取<b>千级</b>，
 *       理由是让一次循环 <b>204 800 FE</b> 能装进一个蓄电罐里跑完 —— 见下）；</li>
 *   <li>控制器蓄电罐容量已随之从 200 000 提到 <b>400 000 FE</b>
 *       （见 {@code LithographyControllerBlockEntity#CAPACITY} 的沿革），
 *       一次循环约占 <b>半罐</b>，玩家接一个连接器充一次电就能完整看到好几轮。</li>
 * </ul>
 * <p>⚠️ 与 {@link ElectrolysisBalance} 的关系：两者彼此独立，<b>不共享数字</b>。
 * 电解是「秒级、64 FE/t」，光刻是「十秒级、千 FE/t」——光刻是慢工序、高耗能，
 * 这是方案 §4.2 / §4.3 亲口点的形态差异。
 *
 * <h2>掩模版为什么没有出现在这里</h2>
 * 🔴 掩模版是<b>循环件</b>（用户已定：不做耐久、插着不消耗）⇒ 它<b>不是</b>「量」，
 * 没有「每循环消耗几个掩模版」这种常量。掩模版只决定<b>制程</b>（{@link LithographyProcess}）。
 * 真正被消耗的只有涂胶晶圆（{@link #WAFER_PER_OPERATION}）。
 *
 * <h2>单位约定</h2>
 * <ul>
 *   <li>{@code TICKS_*} —— 游戏刻（20 刻 = 1 秒）。</li>
 *   <li>{@code FE_*} —— 能量单位 FE（Forge Energy）。</li>
 *   <li>{@code *_PER_OPERATION}（物品）—— 个（次）。</li>
 * </ul>
 */
public final class LithographyBalance {

    private LithographyBalance() {
    }

    // ── 过程量（一次曝光循环要多久 / 吃多少）──────────────────────────────

    /**
     * 一次曝光循环所需的<b>游戏刻</b>数（20 刻 = 1 秒）。
     * <p>取 200 刻 = <b>10 秒</b>：实机测试时「插上掩模版 + 晶圆就开始、10 秒出料」，
     * 看得出在跑又不枯燥。⚠️ 方案建议「数十秒」，本轮取十秒级是为了更易实测，
     * 量级建议本就不写死（{@code 思路-光刻机.md §4.3}）。
     */
    public static final int TICKS_PER_OPERATION = 200;

    /**
     * 运行中<b>每游戏刻</b>消耗的 FE（Forge Energy）。
     * <p>取 1024 FE/t：一次循环合计 {@code 200 × 1024 = 204800}（见 {@link #fePerOperation()}）——
     * ⚠️ 这个数不在别处重复，只由 {@link #fePerOperation()} 算。
     * <p>🔸 选 1024（= 2^10）而不是「数千」：光刻是 1970s 慢工序，
     * 功耗取千级已明显高于电解（64 FE/t）一个量级，且让单次循环的耗能
     * <b>装得进一个蓄电罐</b>（见类 javadoc 的容量口径）⇒ 可实机端到端验证。
     */
    public static final int FE_PER_TICK = 1024;

    /**
     * 一次曝光循环消耗的<b>涂胶晶圆个数</b>。
     * <p>取 1：一次曝光吃一片涂胶晶圆，产出正好一片已曝光晶圆（1:1）。
     */
    public static final int WAFER_PER_OPERATION = 1;

    // ── 产物量（一次循环出多少）────────────────────────────────────────

    /**
     * 一次曝光循环产出的<b>已曝光晶圆个数</b>。
     * <p>取 1：1 片涂胶晶圆 → 1 片已曝光晶圆（曝光不改数量，只改这一片的状态）。
     */
    public static final int RESULT_PER_OPERATION = 1;

    // ── 芯片（2026-11-21）────────────────────────────────────────────────
    // 显影 / 刻蚀 / 封装的「量」不在本类 —— 它们在 StationBalance
    // （三个通用单方块工位共用一份数值口径，见 思路-芯片链.md §四）。
    // 本类只留芯片自身的耐久契约（掩膜版制造机的直写工位将来读它）。

    /** 芯片的总耐久（100 = 设计稿「每块掩膜版消耗 1%」的底）。 */
    public static final int CHIP_DURABILITY = 100;

    /**
     * 每生产一块掩膜版消耗的芯片耐久。
     * <p>取 1（= 总耐久的 1%）：设计稿 §一「每块掩膜版的生产，必须消耗极其微量的
     * 芯片耐久度（比如 1%）」。🔴 <b>消费者是电子束直写工位（已实装，
     * {@code ProcessStationBlockEntity#damageChip}）</b>；自测第 48 组钉住这个数，
     * 自测第 97 组钉住直写工位的消耗路径。
     */
    public static final int CHIP_DURABILITY_PER_RETICLE = 1;

    // ── 工程节流量（与工艺无关，属于「别每 tick 干重活」）──────────────

    /**
     * 配方<b>未命中</b>时的重查退避间隔（游戏刻）。
     * <p>取 20 刻 = <b>1 秒</b>：插了东西但配方对不上时，每秒才查一次配方表，
     * 而不是每刻都扫 —— 这就是「稳态开销要小」的落点。
     */
    public static final int RECIPE_RECHECK_TICKS = 20;

    // ── 纯函数（BE 与判据共用；判据逐条钉这些）──────────────────────────

    /**
     * 一次曝光循环的<b>总耗能</b>（FE = 刻数 × 每刻能耗）。
     *
     * @return {@link #TICKS_PER_OPERATION} × {@link #FE_PER_TICK}，单位 FE
     */
    public static int fePerOperation() {
        return TICKS_PER_OPERATION * FE_PER_TICK;
    }

    /**
     * 进度是否已够一个完整循环。
     *
     * @param progress 已累计的刻数（0 .. {@link #TICKS_PER_OPERATION}）
     * @return 累计刻数 ≥ 循环刻数时为 {@code true}
     */
    public static boolean isComplete(int progress) {
        return progress >= TICKS_PER_OPERATION;
    }

    /**
     * 推进一刻（封顶在 {@link #TICKS_PER_OPERATION}，不会无限增长）。
     *
     * @param progress 当前累计刻数
     * @return 推进后的累计刻数
     */
    public static int advance(int progress) {
        return Math.min(progress + 1, TICKS_PER_OPERATION);
    }

    /**
     * 进度占比（0.0 .. 1.0），供读数 / 渲染用。
     *
     * @param progress 当前累计刻数
     * @return 进度占比（越界自动夹在 0..1）
     */
    public static float progressFraction(int progress) {
        if (progress <= 0) {
            return 0.0F;
        }
        if (progress >= TICKS_PER_OPERATION) {
            return 1.0F;
        }
        return (float) progress / TICKS_PER_OPERATION;
    }
}

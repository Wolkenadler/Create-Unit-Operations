/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>低品位富集线（30-C）的唯一数值真值点 —— 纯类，零 {@code net.minecraft} import</b>。
 *
 * <h2>🔴 这条线为什么必须「极低收率」</h2>
 * 刷石机让<b>圆石无限</b>，如果分选能把圆石稳定变成矿，倍矿链就被无限原料打穿。
 * 用户裁定（{@code 思路-重写总纲.md} §二②）：<b>「损耗率极高，产线极复杂」</b>
 * ⇒ 无限原料 + 极低收率，才等价于一个有限矿源。
 *
 * <h2>🔴 收率口径（自测逐条钉住）</h2>
 * <ul>
 *   <li>每消化 <b>1 个 {@code stone_grit}</b>，<b>必定</b>产出 1 个
 *       {@code tailings}（概率 1.0，尾矿不是死端，见
 *       {@code data/unit_operations/recipe/tailings_to_gravel.json}）；</li>
 *   <li>同一件 {@code stone_grit} <b>再</b>按 12 种矿的重量表掷骰，
 *       总出矿概率 {@link #TOTAL_ORE_CHANCE} = <b>1%</b>（12 种分权）；
 *       ⇒ 平均 <b>~100 个 stone_grit ⟺ 1 个 low-grade</b>；</li>
 *   <li>1 个圆石 → 烧成石头（原版熔炉）→ 粉碎成 1 个 {@code stone_grit}；
 *       ⇒ 平均 <b>~100 个圆石 ⟺ 1 个 low-grade</b>，再经既有 3.5× 链的
 *       2~7 个矿单元折算，<b>1 个矿方块当量需要成百上千个圆石</b>。</li>
 * </ul>
 * <p>🔴 <b>稀有矿权重更低</b>：钨 / 钴 / 辉钼各 3，其余 9 种各 10
 * （合计 99）。总概率摊到单矿后，常见矿约 0.101%、稀有矿约 0.0303%。
 *
 * <h2>🔴 12 矿 → 既有第一段产物</h2>
 * 提纯步<b>不新造第三套「精炼」物品层</b>：{@code low_grade_<矿>} + 水经
 * {@code create:splashing} 直接变成<b>既有</b>的粗矿中间物（萤石 / 硼砂 / 磷灰石
 * 也各有 {@code crushed_*}，见 {@link #FIRST_STAGE_PRODUCTS}），
 * 再走既有的 {@code refine_*} → 研磨 ×4 倍矿链（1 粗矿 → 4 成品粉）。
 *
 * <h2>🔴 机器口径</h2>
 * 分选机是<b>独立第 20 类机器</b>（{@code sorting_table}，单方块 / 应力），
 * <b>不塞进</b> {@link StationKind} 的 19 站枚举 / 计数 / 端口表。
 * 应力口径：需求 = {@link #STRESS_SU}（“需求应力 8 SU”），运行时要求应力口接入、网络不过载且确实在转
 * （{@link StationBalance#MIN_SPIN_RPM} = 1 RPM 的最低事实门槛，不再有 32 RPM 门槛）；一次分选 1 件、
 * 耗时 {@link #STONE_GRIT_TICKS} 刻（3 秒，吞吐即瓶颈的一部分）。
 */
public final class SortingBalance {

    private SortingBalance() {
    }

    // ── 12 种矿（顺序 = ModOres.ORE_IDS / 世界生成 / 创造栏）────────────────

    /** 与本线相关的 12 种矿 id（不是方块 id，取 {@code ModOres.ORE_IDS} 的矿种名）。 */
    public static final String[] ORES = {
            "cassiterite", "galena", "fluorite", "pyrite",
            "borax", "apatite", "nickel", "wolframite",
            "ilmenite", "manganese", "cobalt", "molybdenite"};

    /**
     * 每个 low-grade 提纯后落到的<b>既有第一段产物</b>（顺序同 {@link #ORES}）。
     * <p>12 种矿全部是 {@code crushed_*} 粗矿中间物：金属 / 硫矿之外，萤石 / 硼砂 /
     * 磷灰石也各有 {@code crushed_fluorite} / {@code crushed_borax} /
     * {@code crushed_apatite}。粗矿与最终成品粉是不同物品、精制 1:1 只换形态不增殖，
     * 所以「1 粗矿 → 精制 → 研磨 ×4 成品粉」无 1→4 增殖环
     * （矿方块 → 粉碎 2.5 粗矿 → 研磨 ×4 = 10.0× / 矿方块）。
     */
    public static final String[] FIRST_STAGE_PRODUCTS = {
            "crushed_cassiterite", "crushed_galena", "crushed_fluorite",
            "crushed_pyrite", "crushed_borax", "crushed_apatite",
            "crushed_nickel", "crushed_wolframite", "crushed_ilmenite",
            "crushed_manganese", "crushed_cobalt", "crushed_molybdenite"};

    /** 常见矿权重（9 种）。 */
    public static final int WEIGHT_COMMON = 10;
    /** 稀有矿权重（钨 / 钴 / 辉钼）。 */
    public static final int WEIGHT_RARE = 3;

    /** 稀有矿 id —— 与 {@link #WEIGHT_RARE} 对应。 */
    private static final String[] RARE = {"wolframite", "cobalt", "molybdenite"};

    /** 12 种矿权重之和（自测 + 概率表生成共用）。 */
    public static final int WEIGHT_TOTAL =
            (ORES.length - RARE.length) * WEIGHT_COMMON + RARE.length * WEIGHT_RARE;

    // ── 收率 ────────────────────────────────────────────────────────────────

    /**
     * 每件 {@code stone_grit} 的<b>总出矿概率</b>（12 种合计）。
     * <p>1% ⇒ 平均 ~100 个 stone_grit 才出一个 low-grade。
     */
    public static final double TOTAL_ORE_CHANCE = 0.01D;

    /** 尾矿概率 = 1.0（每件必出 1 个 {@code tailings}）。 */
    public static final double TAILINGS_CHANCE = 1.0D;

    /** 平均多少个 {@code stone_grit} 出 1 个 low-grade（只用于文案 / 预览）。 */
    public static int gritPerLowGrade() {
        return (int) Math.round(1.0D / TOTAL_ORE_CHANCE);
    }

    // ── 机器 ────────────────────────────────────────────────────────────────

    /** 分选机占用应力 = {@value} SU（与通用应力工位同口径）。 */
    public static final float STRESS_SU = 8.0F;

    /** 一件 {@code stone_grit} 的分选耗时 = {@value} 刻（3 秒）。 */
    public static final int STONE_GRIT_TICKS = 60;

    /** 分选机的护目镜 / 进度同步间隔（刻）：0.5 秒。 */
    public static final int SYNC_INTERVAL = 10;

    // ── 纯函数（BE / 自测 / 生成器共用）────────────────────────────────────

    /**
     * 某种矿的重量。
     *
     * @param oreId {@link #ORES} 之一
     * @return {@link #WEIGHT_COMMON} 或 {@link #WEIGHT_RARE}；未知 id 抛异常
     */
    public static int weightOf(String oreId) {
        boolean rare = false;
        for (String id : RARE) {
            if (id.equals(oreId)) {
                rare = true;
                break;
            }
        }
        for (String id : ORES) {
            if (id.equals(oreId)) {
                return rare ? WEIGHT_RARE : WEIGHT_COMMON;
            }
        }
        throw new IllegalArgumentException("SortingBalance 里没有这个矿 id: " + oreId);
    }

    /**
     * 某种矿在每件 {@code stone_grit} 上的<b>概率</b>（不是权重）。
     *
     * @param oreId {@link #ORES} 之一
     * @return {@link #TOTAL_ORE_CHANCE} × 该矿权重 ÷ {@link #WEIGHT_TOTAL}
     */
    public static double chanceOf(String oreId) {
        return TOTAL_ORE_CHANCE * weightOf(oreId) / WEIGHT_TOTAL;
    }

    /**
     * 12 种矿概率之和（自测断言它 == {@link #TOTAL_ORE_CHANCE}）。
     *
     * @return 概率和
     */
    public static double totalOreChance() {
        double sum = 0.0D;
        for (String id : ORES) {
            sum += chanceOf(id);
        }
        return sum;
    }

    /**
     * 某种矿的 low-grade 物品 id（{@code low_grade_<矿>}）。
     *
     * @param oreId {@link #ORES} 之一
     * @return 物品注册 id
     */
    public static String lowGradeId(String oreId) {
        weightOf(oreId);   // 顺带校验
        return "low_grade_" + oreId;
    }

    /**
     * 某种矿的 low-grade 提纯后落到的既有第一段产物 id。
     *
     * @param oreId {@link #ORES} 之一
     * @return 物品注册 id（{@code crushed_*} 粗矿中间物）
     */
    public static String firstStageProduct(String oreId) {
        for (int i = 0; i < ORES.length; i++) {
            if (ORES[i].equals(oreId)) {
                return FIRST_STAGE_PRODUCTS[i];
            }
        }
        throw new IllegalArgumentException("SortingBalance 里没有这个矿 id: " + oreId);
    }

    /**
     * 分选机的<b>应力需求是否满足</b>（与 {@link StationBalance#stressSatisfied} 同一口径）：
     * {@code stress <= 0} 无需应力恒真；{@code stress > 0} 时只要求「确实在转」——{@code |speed| >= 1 RPM}
     * （{@link StationBalance#MIN_SPIN_RPM}）；是否真正供得起由 Create 网络按 {@link #STRESS_SU} 结算，
     * 调用方另用 {@code kineticOverStressed()} 判过载。反向旋转也认。
     *
     * @param stress 应力需求（SU）
     * @param speed  当前转速（RPM，可负）
     * @return 应力需求是否满足
     */
    public static boolean stressSatisfied(float stress, float speed) {
        return StationBalance.stressSatisfied(stress, speed);
    }
}

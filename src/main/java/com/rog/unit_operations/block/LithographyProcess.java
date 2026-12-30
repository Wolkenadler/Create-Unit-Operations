/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>光刻制程四档 —— 「哪一档 = 哪个物品 id」的唯一真值点</b>。
 *
 * <h2>🔴 用户已拍板（2026-10-03，别再当待定）</h2>
 * <ul>
 *   <li><b>制程是微米制程</b>：<b>10 / 6 / 3 / 1 μm</b> 四档（1970s 真实节点，<b>不是纳米</b>）；</li>
 *   <li><b>换掩模版 = 换制程</b> —— 掩模版是循环件（不做耐久、插着就一直用、<b>不消耗</b>）；</li>
 *   <li><b>产出是「已曝光的 Xμm 晶圆」</b>（<b>不是芯片</b> —— 芯片要等后面的显影 / 刻蚀）；</li>
 *   <li><b>制程等级直接写进物品名</b>（{@code 10μm 掩模版} / {@code 已曝光的 10μm 晶圆}）。</li>
 * </ul>
 *
 * <h2>🔴 为什么它是一个「一个 {@code net.minecraft} import 都没有」的纯类</h2>
 * 本类与 {@link LithographyBalance} 一样，是离线自测（{@code UnitOperationsSelfTest}）
 * 能加载的前提：物品 id 表、微米数、档位互查全在这里，注册表（{@code ModLithoItems}）
 * 与配方 JSON 都<b>读同一份表</b> ⇒「某一档的掩模版 id 与晶圆 id 对不上」这种
 * 抄写错误在结构上就不可能发生（自测第 45 / 46 组会逐档钉死）。
 *
 * <h2>🔴 命名口径</h2>
 * <ul>
 *   <li>掩模版：{@code reticle_10um / reticle_6um / reticle_3um / reticle_1um}；</li>
 *   <li>已曝光晶圆：{@code exposed_wafer_10um / …_6um / …_3um / …_1um}；</li>
 *   <li>显影后的晶圆：{@code developed_wafer_10um / …_6um / …_3um / …_1um}；</li>
 *   <li>刻蚀后的晶圆：{@code etched_wafer_10um / …_6um / …_3um / …_1um}；</li>
 *   <li>芯片：{@code chip_10um / chip_6um / chip_3um / chip_1um}；</li>
 *   <li>涂胶晶圆（曝光<b>输入</b>）：{@code coated_wafer}（一档通用 —— 决定制程的是掩模版，
 *       不是涂胶这一道工序本身）。</li>
 * </ul>
 * ⚠️ 档位顺序是<b>由粗到精</b>（10 → 1），下标 0 = 10μm、3 = 1μm。
 *
 * <h2>🔴 芯片链（2026-11-21）</h2>
 * 曝光之后的 <b>显影 → 刻蚀 → 封装</b> 三步各留一件中间物品（{@code developed_wafer_*} /
 * {@code etched_wafer_*}），最后落到 {@code chip_*}。后三步<b>不换档</b>：
 * 一件 10μm 已曝光晶圆只会变成 10μm 芯片 —— 档位在曝光那一步就由掩模版定死了。
 * 落点与近似见 {@code 思路-芯片链.md}。
 *
 * @see LithographyBalance 数值口径（刻数 / FE / 产出个数）的唯一真值点
 * @see com.rog.unit_operations.recipe.LithographyExposureRecipe 曝光配方（消费本类的 id 口径）
 */
public final class LithographyProcess {

    private LithographyProcess() {
    }

    /** 本 mod 的命名空间（拼完整物品 id 用）。 */
    public static final String NS = "unit_operations";

    /** 制程档数（10 / 6 / 3 / 1 μm 共四档）。 */
    public static final int TIER_COUNT = 4;

    // ── 2026-11-21 写实重制：层数 / 每片裸片数 / 良品率 ─────────────────────
    // 🔴 这三张表的唯一真值点就在这里；自测 F5 会逐档钉死
    //    （思路-芯片链-写实重制.md §四）。

    /**
     * 四档的<b>光刻层数</b>：10μm = 1 层、6μm = 2 层、3μm = 3 层、1μm = 4 层。
     * <p>层数越多，越要把「涂胶 → 曝光 → 显影 → 刻蚀 → 去胶」循环走更多遍。
     */
    public static final int[] LAYERS = {1, 2, 3, 4};

    /**
     * 四档<b>一片钝化晶圆能划出多少裸片</b>：4 / 6 / 10 / 16。
     * <p>制程越细，单片可放的芯片越多 —— 这是越先进越值钱的现实来源之一。
     * <p>2026-12-28 F-06：3/1μm 档由 8/12 提到 10/16，拉陡收益曲线
     * （1μm 期望芯片 9.74 / 片 ≈ 10μm 3.84 的 2.54×，原 1.9×）。
     */
    public static final int[] DICE_PER_WAFER = {4, 6, 10, 16};

    /**
     * 四档<b>去胶 + 检测</b>的良品率（0..1）：0.98 / 0.96 / 0.94 / 0.92。
     * <p>失败产出 {@code defective_wafer}（见 {@code FabProcess.DEFECTIVE_WAFER}）。
     */
    public static final double[] INSPECT_YIELD = {0.98, 0.96, 0.94, 0.92};

    /**
     * 四档<b>成品测试</b>的良品率（0..1）：0.98 / 0.95 / 0.90 / 0.85。
     * <p>失败产出 {@code defective_chip}（见 {@code FabProcess.DEFECTIVE_CHIP}）。
     * <p>🔴 与 {@link #INSPECT_YIELD} 分开：检测是「图形有没有坏」，
     * 测试是「封装后电性能过不过」，现实里后者更严格。
     */
    public static final double[] TEST_YIELD = {0.98, 0.95, 0.90, 0.85};

    /**
     * 四档的<b>微米数</b>，下标 = 档位号（0 = 10μm … 3 = 1μm）。
     * <p>🔴 <b>不是纳米</b> —— 这是 1970s 真实工艺节点：10μm(1971 4004) / 6μm / 3μm(1977) / 1μm(1984)。
     */
    public static final int[] MICRONS = {10, 6, 3, 1};

    /**
     * 四档写进物品 id 的那一段（{@code "10um"} …）。
     * <p>与 {@link #MICRONS} 同序、<b>逐档一一对应</b>（自测第 45 组逐档比对）。
     */
    public static final String[] TIER_KEYS = {"10um", "6um", "3um", "1um"};

    /** 「认不出是哪一档」—— {@link #tierOfReticleId} / {@link #tierOfWaferId} 的返回值。 */
    public static final int NO_TIER = -1;

    /** 涂胶晶圆（曝光输入）的 id —— 四档共用一件。 */
    public static final String COATED_WAFER = "coated_wafer";

    // ── 上游三件（2026-11-21 芯片链闭环）──────────────────────────────────

    /** 多晶硅锭（冶金硅）的 id —— 石英 + 碳还原的产物，切片前的原料。 */
    public static final String SILICON_INGOT = "silicon_ingot";

    /** 裸硅片（未涂胶）的 id —— 切片产物，涂胶的前一步。 */
    public static final String SILICON_WAFER = "silicon_wafer";

    /** 光刻胶的 id —— 涂胶工位的耗材（已由化工线产出，见 {@code fab_chem_photoresist}）。 */
    public static final String PHOTORESIST = "photoresist";

    /** 掩模基板（石英 + 铬近似 + 光刻胶）—— 直写工位的输入。 */
    public static final String MASK_BLANK = "mask_blank";

    // ── 后道封装组件（贴图借老库，但它们是【新链自己的部件】）──────────────

    /** 引线框架（序列的机械手步骤用）。 */
    public static final String LEAD_FRAME = "lead_frame";

    /** 键合丝。 */
    public static final String BOND_WIRE = "bond_wire";

    /** 贴片胶。 */
    public static final String DIE_ATTACH = "die_attach";

    // ── 档位 → id ──────────────────────────────────────────────────────────

    /**
     * 某一档<b>掩模版</b>的短 id（不带命名空间）。
     *
     * @param tier 档位（0..3）
     * @return 形如 {@code "reticle_10um"}
     * @throws IllegalArgumentException 档位越界
     */
    public static String reticleId(int tier) {
        requireTier(tier);
        return "reticle_" + TIER_KEYS[tier];
    }

    /**
     * 某一档<b>已曝光晶圆</b>的短 id（不带命名空间）。
     *
     * @param tier 档位（0..3）
     * @return 形如 {@code "exposed_wafer_10um"}
     * @throws IllegalArgumentException 档位越界
     */
    public static String waferId(int tier) {
        requireTier(tier);
        return "exposed_wafer_" + TIER_KEYS[tier];
    }

    /**
     * 某一档<b>显影后的晶圆</b>短 id。
     *
     * @param tier 档位（0..3）
     * @return 形如 {@code "developed_wafer_10um"}
     * @throws IllegalArgumentException 档位越界
     */
    public static String developedWaferId(int tier) {
        requireTier(tier);
        return "developed_wafer_" + TIER_KEYS[tier];
    }

    /**
     * 某一档<b>刻蚀后的晶圆</b>短 id。
     *
     * @param tier 档位（0..3）
     * @return 形如 {@code "etched_wafer_10um"}
     * @throws IllegalArgumentException 档位越界
     */
    public static String etchedWaferId(int tier) {
        requireTier(tier);
        return "etched_wafer_" + TIER_KEYS[tier];
    }

    /**
     * 某一档<b>图案化晶圆</b>（去胶 + 检测之后）短 id。
     *
     * <p>2026-11-21 写实重制新增：它是「这一层做完了」的产物 ——
     * 若还没到该档层数，拿它回去再涂胶；到了层数就拿它去高温炉钝化。
     *
     * @param tier 档位（0..3）
     * @return 形如 {@code "patterned_wafer_10um"}
     * @throws IllegalArgumentException 档位越界
     */
    public static String patternedWaferId(int tier) {
        requireTier(tier);
        return "patterned_wafer_" + TIER_KEYS[tier];
    }

    /**
     * 某一档<b>芯片</b>短 id。
     *
     * @param tier 档位（0..3）
     * @return 形如 {@code "chip_10um"}
     * @throws IllegalArgumentException 档位越界
     */
    public static String chipId(int tier) {
        requireTier(tier);
        return "chip_" + TIER_KEYS[tier];
    }

    /** 某一档掩模版 id 的<b>完整</b>形式（{@code unit_operations:reticle_10um}）。 */
    public static String fullReticleId(int tier) {
        return NS + ":" + reticleId(tier);
    }

    /** 某一档已曝光晶圆 id 的<b>完整</b>形式（{@code unit_operations:exposed_wafer_10um}）。 */
    public static String fullWaferId(int tier) {
        return NS + ":" + waferId(tier);
    }

    /** 某一档显影后晶圆 id 的<b>完整</b>形式（{@code unit_operations:developed_wafer_10um}）。 */
    public static String fullDevelopedWaferId(int tier) {
        return NS + ":" + developedWaferId(tier);
    }

    /** 某一档刻蚀后晶圆 id 的<b>完整</b>形式（{@code unit_operations:etched_wafer_10um}）。 */
    public static String fullEtchedWaferId(int tier) {
        return NS + ":" + etchedWaferId(tier);
    }

    /** 某一档图案化晶圆 id 的<b>完整</b>形式（{@code unit_operations:patterned_wafer_10um}）。 */
    public static String fullPatternedWaferId(int tier) {
        return NS + ":" + patternedWaferId(tier);
    }

    /** 某一档芯片 id 的<b>完整</b>形式（{@code unit_operations:chip_10um}）。 */
    public static String fullChipId(int tier) {
        return NS + ":" + chipId(tier);
    }

    /** 涂胶晶圆的<b>完整</b> id。 */
    public static String fullCoatedWaferId() {
        return NS + ":" + COATED_WAFER;
    }

    /** 多晶硅锭的<b>完整</b> id。 */
    public static String fullSiliconIngotId() {
        return NS + ":" + SILICON_INGOT;
    }

    /** 裸硅片的<b>完整</b> id。 */
    public static String fullSiliconWaferId() {
        return NS + ":" + SILICON_WAFER;
    }

    /** 光刻胶的<b>完整</b> id。 */
    public static String fullPhotoresistId() {
        return NS + ":" + PHOTORESIST;
    }

    /** 掩模基板的<b>完整</b> id。 */
    public static String fullMaskBlankId() {
        return NS + ":" + MASK_BLANK;
    }

    // ── 档位 → 微米 / 标签 / 层数 / 良品率 ─────────────────────────────────

    /** 某一档的微米数。 */
    public static int micronOf(int tier) {
        requireTier(tier);
        return MICRONS[tier];
    }

    /** 某一档的显示标签（{@code "10μm"}，供护目镜 / 面板读数）。 */
    public static String micronLabel(int tier) {
        return micronOf(tier) + "μm";
    }

    /** 某一档需要走几层光刻（{@link #LAYERS}）。 */
    public static int layerCount(int tier) {
        requireTier(tier);
        return LAYERS[tier];
    }

    /** 某一档一片钝化晶圆能划出多少裸片（{@link #DICE_PER_WAFER}）。 */
    public static int dicePerWafer(int tier) {
        requireTier(tier);
        return DICE_PER_WAFER[tier];
    }

    /** 某一档去胶 + 检测的良品率（{@link #INSPECT_YIELD}，0..1）。 */
    public static double inspectYield(int tier) {
        requireTier(tier);
        return INSPECT_YIELD[tier];
    }

    /** 某一档成品测试的良品率（{@link #TEST_YIELD}，0..1）。 */
    public static double testYield(int tier) {
        requireTier(tier);
        return TEST_YIELD[tier];
    }

    // ── 直写站：芯片能解锁到哪一档（2026-11-21 设计死锁修正）────────────────

    /**
     * <b>芯片插槽当前能写到哪一档</b> —— 写入档位 = <b>芯片实际档位 + 1</b>（夹到 3）。
     *
     * <h2>🔴 为什么是「下一档」而不是「本档」</h2>
     * 设计稿原表规定 <b>6μm 芯片产 6μm 掩模版</b>，但 6μm 芯片又必须先用
     * 6μm 掩模版曝光 —— 若直写站只允许「芯片本档」，玩家永远卡在 10μm，
     * 6/3/1μm 三档<b>结构上不可达</b>。
     * ⇒ 规则改为：<b>10μm 芯片解锁 6μm，6μm 解锁 3μm，3μm 解锁 1μm</b>；
     * 1μm 已是最高档，只能写 1μm（外加更低档）。
     * 空槽仍视为 10μm（{@code raw = -1} ⇒ 只能写 10μm），保住首块手搓掩模的 Bootstrap。
     *
     * @param chipTierRaw 芯片实际档位（0..3）；空槽 / 非芯片传 {@code -1}
     * @return 可写最高档：空槽 → 0；10μm → 1；6μm → 2；3μm/1μm → 3
     */
    public static int writableTierCap(int chipTierRaw) {
        if (chipTierRaw < 0) {
            return 0;
        }
        return Math.min(TIER_COUNT - 1, chipTierRaw + 1);
    }

    // ── id → 档位（护目镜 / 面板从槽里的实物反查档位用）─────────────────────

    /**
     * 从<b>掩模版短 id</b>反查档位。
     *
     * @param shortId 形如 {@code "reticle_10um"}（不带命名空间）
     * @return 档位（0..3）；认不出返回 {@link #NO_TIER}
     */
    public static int tierOfReticleId(String shortId) {
        if (shortId == null) {
            return NO_TIER;
        }
        for (int t = 0; t < TIER_COUNT; t++) {
            if (reticleId(t).equals(shortId)) {
                return t;
            }
        }
        return NO_TIER;
    }

    /**
     * 从<b>已曝光晶圆短 id</b>反查档位。
     *
     * @param shortId 形如 {@code "exposed_wafer_10um"}（不带命名空间）
     * @return 档位（0..3）；认不出返回 {@link #NO_TIER}
     */
    public static int tierOfWaferId(String shortId) {
        if (shortId == null) {
            return NO_TIER;
        }
        for (int t = 0; t < TIER_COUNT; t++) {
            if (waferId(t).equals(shortId)) {
                return t;
            }
        }
        return NO_TIER;
    }

    /**
     * 从<b>显影后晶圆短 id</b>反查档位。
     *
     * @param shortId 形如 {@code "developed_wafer_10um"}
     * @return 档位（0..3）；认不出返回 {@link #NO_TIER}
     */
    public static int tierOfDevelopedWaferId(String shortId) {
        return tierOf(shortId, LithographyProcess::developedWaferId);
    }

    /**
     * 从<b>刻蚀后晶圆短 id</b>反查档位。
     *
     * @param shortId 形如 {@code "etched_wafer_10um"}
     * @return 档位（0..3）；认不出返回 {@link #NO_TIER}
     */
    public static int tierOfEtchedWaferId(String shortId) {
        return tierOf(shortId, LithographyProcess::etchedWaferId);
    }

    /**
     * 从<b>图案化晶圆短 id</b>反查档位。
     *
     * @param shortId 形如 {@code "patterned_wafer_10um"}
     * @return 档位（0..3）；认不出返回 {@link #NO_TIER}
     */
    public static int tierOfPatternedWaferId(String shortId) {
        return tierOf(shortId, LithographyProcess::patternedWaferId);
    }

    /**
     * 从<b>芯片短 id</b>反查档位。
     *
     * @param shortId 形如 {@code "chip_10um"}
     * @return 档位（0..3）；认不出返回 {@link #NO_TIER}
     */
    public static int tierOfChipId(String shortId) {
        return tierOf(shortId, LithographyProcess::chipId);
    }

    /** 三个下游物品族共用的「短 id → 档位」反查（空 id 直接 {@link #NO_TIER}）。 */
    private static int tierOf(String shortId, java.util.function.IntFunction<String> idOf) {
        if (shortId == null) {
            return NO_TIER;
        }
        for (int t = 0; t < TIER_COUNT; t++) {
            if (idOf.apply(t).equals(shortId)) {
                return t;
            }
        }
        return NO_TIER;
    }

    // ── 入参校验（档位越界一律抛，不静默给 0）───────────────────────────────

    private static void requireTier(int tier) {
        if (tier < 0 || tier >= TIER_COUNT) {
            throw new IllegalArgumentException("光刻制程档位越界: " + tier);
        }
    }
}

/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>「戴着基岩合金头盔 ⇒ 等于戴了 Create 工程师护目镜」的判据 —— 纯类、单一真值点</b>。
 *
 * <h2>🔴 用户口径（2026-10-04 拍板）</h2>
 * 用户原话：「给基岩合金头盔新增一个特殊能力就是集成上护目镜，文字描述别有 ai 味」。
 * ⇒ <b>只认头盔这一件</b>：胸甲 / 护腿 / 靴子<b>不给</b>护目镜
 * （与 {@code ModEvents} 那套「一件管一种伤害」的部位绑定口径一致 —— 能力跟着部位走）。
 *
 * <h2>🔴 为什么这条判据放在 {@code block/} 而不是 {@code bootstrap/}</h2>
 * 本工程所有<b>能被离线自测加载</b>的纯类都集中在 {@code com.rog.unit_operations.block}
 * 这个包（{@code MachineLayout} / {@code GasPressureBalance} / {@code LithographyLayout} …），
 * 自测的纯类白名单与加载口径也以这个包为准。
 * 本条判据判的虽然是<b>物品 / 装备位</b>而不是方块，但它与那批同类 —— 是「零 MC import、
 * 能被 {@code UnitOperationsSelfTest} 直接调用」的纯真值点。放进 {@code bootstrap/}
 * 会和 {@code ModEvents} 那批带 MC 类型的类混住，把「纯类在哪儿」这件事弄分叉。
 * <p>⚠️ 注意它与 {@code bootstrap.ModEvents#wears(Player, EquipmentSlot, Item)} 的关系：
 * {@code wears} 是运行时的「这一格是不是这件」的<b>实现手段</b>（签名里有 MC 类型，离线加载不了）；
 * 本类只留「哪个格子 × 哪件物品才给护目镜」这条<b>规则</b>，实现手段（取头槽、比物品）
 * 留在挂载点的 lambda 里，这样规则本身能被机器验。
 *
 * <h2>🔴 Create 挂钩的契约（已用 javap 在 {@code create-1.21.1-6.0.10} 上核过，逐字引用）</h2>
 * 走的是 Create 的<b>公开静态钩子</b>
 * {@code GogglesItem.addIsWearingPredicate(Predicate<Player>)}，<b>不是 mixin、不改 Create</b>。
 * <pre>
 * public static boolean isWearingGoggles(Player);
 *   // 遍历 IS_WEARING_PREDICATES，任一 test(player) 为真即 return true ⇒ anyMatch（短路）
 * public static synchronized void addIsWearingPredicate(Predicate&lt;Player&gt;);  // 只 add，不 remove
 * private static boolean lambda$static$0(Player);
 *   // 默认谓词 = AllItems.GOGGLES.isIn(player.getItemBySlot(EquipmentSlot.HEAD))
 *   // ⇒ 拿到的就是玩家本人；**头槽是谓词自己取的**；只要是「任一为真」即可
 * </pre>
 * ⇒ 推论：<b>我们的谓词必须自己取头槽</b>（调用方不会递给我们 ItemStack），
 * 且和 Create 自带的护目镜是<b>并列、或</b>的关系（戴 Create 护目镜或戴本头盔，都给读数）。
 *
 * <h2>它<b>不</b>做的事</h2>
 * 不碰 Create、不加 mixin、不新增方块 / 物品 / 注册表项；不改护甲的免耐久与免疫逻辑。
 */
public final class IntegratedGoggles {

    private IntegratedGoggles() {
    }

    /** 唯一会给护目镜的装备位名 —— 头槽（= {@code EquipmentSlot.HEAD.getName()}，javap 核过是 {@code "head"}）。 */
    public static final String SOURCE_SLOT_NAME = "head";

    /**
     * <b>该装备位上的基岩合金头盔是否该给护目镜 —— 纯函数、单一真值点。</b>
     *
     * <p>规则一句话：「<b>头槽</b> × <b>基岩合金头盔</b>」两条同时成立才给。
     * <ul>
     *   <li>槽不是头槽 ⇒ {@code false}（胸甲 / 护腿 / 靴子一律不给）；</li>
     *   <li>头槽上不是这件头盔 ⇒ {@code false}（普通头盔 / Create 护目镜走 Create 自己那条）。</li>
     * </ul>
     * <p>调用点在 {@code UnitOperations} 的 mod 构造器：谓词体取头槽、拿
     * {@code ModItems.BEDROCK_ALLOY_HELMET} 比一下，再把结果喂进本方法。
     *
     * @param slotName             该件护甲所在的装备位名（{@code EquipmentSlot#getName()}）
     * @param isBedrockAlloyHelmet 该件是不是 {@code ModItems.BEDROCK_ALLOY_HELMET}
     * @return 两条都成立时为 {@code true}
     */
    public static boolean grantsGoggles(String slotName, boolean isBedrockAlloyHelmet) {
        return SOURCE_SLOT_NAME.equals(slotName) && isBedrockAlloyHelmet;
    }
}

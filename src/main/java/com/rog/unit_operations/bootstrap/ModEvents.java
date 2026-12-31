/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;

import java.util.ArrayList;
import java.util.List;

import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.neoforged.neoforge.event.entity.living.MobEffectEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.event.entity.living.LivingEquipmentChangeEvent;
import net.neoforged.neoforge.event.level.BlockEvent;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.player.Player;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingKnockBackEvent;

/**
 * 基岩合金护甲的<b>能力</b> —— <b>一件管一种伤害</b>。
 *
 * <h2>🔴 口径一：能力<b>跟着部位走</b>，不要求穿满全套</h2>
 * 用户 2026-10-03 原话：「**最好和对于的部位绑定，比如免疫摔落给靴子，
 * 免疫爆炸和击退给胸甲，免疫火焰和岩浆给裤子，头盔给个免疫弹射物伤害吧**」。
 * <p>这比"穿满全套才生效"好，理由两条：
 * ① <b>玩家一眼知道该戴什么</b> —— 怕摔就穿靴子，不用记"四件套凑齐才有用"；
 * ② <b>每件甲的强度不再依赖另外三件</b> ⇒ 部分掉落不会把整套能力一起清零。
 *
 * <h2>🔴 口径二：每一项能力都<b>追溯到一种原料</b></h2>
 * 这样它不破坏本 mod「还原现实」的定位 —— 能力不是魔法，是材料学。
 * <table border="1">
 *   <caption>部位 ← 能力 ← 原料</caption>
 *   <tr><th>部位</th><th>能力</th><th>原料与它的性质</th></tr>
 *   <tr><td><b>头盔</b></td><td>免疫弹射物伤害</td><td>碳化钨 —— 已知最硬的材料之一</td></tr>
 *   <tr><td><b>胸甲</b></td><td>免疫爆炸伤害 + 完全免击退</td><td>铱 —— 极高密度</td></tr>
 *   <tr><td><b>护腿</b></td><td>免疫火焰 / 岩浆伤害</td><td>碳-碳复合材料 —— 耐高温</td></tr>
 *   <tr><td><b>靴子</b></td><td>免疫摔落伤害</td><td>人工基岩 —— 它<b>就是地面</b></td></tr>
 * </table>
 *
 * <h2>🔴 口径三：还有两条<b>穿满全套</b>才有的</h2>
 * 上面四条是**按件**的（戴哪件得哪条）。另外两条是**整套**的：
 * <ul>
 *   <li><b>固定减伤 99%</b>（{@code event.setNewDamage(event.getNewDamage()
 *       * }{@link Balance#FULL_SET_DAMAGE_MULTIPLIER}{@code )}，倍率常量就是 0.01F）——
 *       不受护甲值、韧性、护甲穿透影响，就是一刀 0.01 倍；
 *       <br>沿革：原 80% → 2026-10-03 某轮改 95%（javadoc 未同步，属失真的由来）
 *       → 2026-10-03 改 99%。</li>
 *   <li><b>护甲不掉耐久</b>（{@link BedrockAlloyArmorItem#damageItem} 直接返回 0）——
 *       依据是<b>下界之星</b>「提供超越物理规则的能量」。</li>
 * </ul>
 * ⚠️ 顺序：减伤那条**必须排在四条免疫之后**，否则会把"100% 免"的四类
 * 按 1% 漏过去。
 *
 * <p>🔸 判定写在<b>伤害事件 / 击退事件</b>上，而不是给玩家挂标记 ——
 * 这样它<b>只在那一刻</b>起作用，不影响"会不会着火 / 会不会被击飞"的其它逻辑。
 * <p>🔸 2026-12-30 R2 六档金属装备新增两条<b>全套</b>能力（同样事件驱动、不每 tick）：
 * 钛四件齐全 → 移动速度 +8%（固定 id {@code unit_operations:titanium_full_set_speed}，
 * 换甲 / 登录 / 重生时同步，见 {@link #wearsTitaniumFullSet}）；
 * 镍基高温合金四件齐全 → {@code IS_FIRE} 伤害 ×0.5（{@link #onIncomingDamage} 末尾，
 * 不取消、不与基岩免疫叠加，见 {@link #wearsSuperalloyFullSet}）。
 * <p>⚠️ <b>验不到</b>的：本工程<b>没有客户端</b>，「穿靴子跳崖不掉血」这条
 * 只能由用户实机确认。代码里能保证的只有"满足条件时把这一类伤害/击退取消"。
 */
@EventBusSubscriber(modid = UnitOperations.MODID)
public final class ModEvents {

    private ModEvents() {
    }

    @SubscribeEvent
    public static void onIncomingDamage(LivingIncomingDamageEvent event) {
        if (!(event.getEntity() instanceof Player player)) {
            return;
        }
        var src = event.getSource();

        // 头盔（碳化钨：最硬）—— 弹射物
        if (src.is(DamageTypeTags.IS_PROJECTILE)
                && wears(player, EquipmentSlot.HEAD, ModItems.BEDROCK_ALLOY_HELMET.get())) {
            event.setCanceled(true);
            return;
        }
        // 胸甲（铱：极高密度）—— 爆炸
        if (src.is(DamageTypeTags.IS_EXPLOSION)
                && wears(player, EquipmentSlot.CHEST, ModItems.BEDROCK_ALLOY_CHESTPLATE.get())) {
            event.setCanceled(true);
            return;
        }
        // 护腿（碳-碳复合材料：耐高温）—— 火焰 / 岩浆
        // IS_FIRE 覆盖 in_fire / on_fire / lava / hot_floor 四类
        if (src.is(DamageTypeTags.IS_FIRE)
                && wears(player, EquipmentSlot.LEGS, ModItems.BEDROCK_ALLOY_LEGGINGS.get())) {
            event.setCanceled(true);
            return;
        }
        // 靴子（人工基岩：它就是地面）—— 摔落
        if (src.is(DamageTypes.FALL)
                && wears(player, EquipmentSlot.FEET, ModItems.BEDROCK_ALLOY_BOOTS.get())) {
            event.setCanceled(true);
            return;
        }

        // 镍基高温合金全套（P3 晚，耐热）—— 火焰 / 岩浆伤害 ×0.5（非免疫，不取消）
        // 只对穿满四件高温合金甲生效；与基岩护腿的 100% 取消不同级，且全套高温合金
        // 不可能同时穿基岩护腿 ⇒ 两个分支不会叠加。与抗火药水 / 保护附魔仍按乘法自然结算。
        if (src.is(DamageTypeTags.IS_FIRE) && wearsSuperalloyFullSet(player)) {
            event.setAmount(event.getAmount() * MetalGearBalance.SUPERALLOY_FULL_SET_FIRE_MULTIPLIER);
        }

        // 🔴 固定减伤 99% **不在这里** —— 见 onFinalDamage。
        //    本事件触发在**护甲/附魔/抗性结算之前**，在这里乘 0.01 的话，
        //    护甲还会再削一次 ⇒ 实际减伤**远超 99%**（叠加了）。
        //    用户 2026-10-03 明确：「**这个减伤是给最终结算后减伤的**」。
    }

    /**
     * 🔴 <b>穿满全套 ⇒ 固定减伤 99%（作用在最终结算之后）</b>。
     *
     * <h2>为什么必须是这个事件，不能是 {@code LivingIncomingDamageEvent}</h2>
     * 两者差在<b>在伤害链的哪一段</b>：
     * <pre>
     *   LivingIncomingDamageEvent   <- 护甲/附魔/抗性结算【之前】  ✗ 在这里乘 0.01 会与护甲叠加
     *   ... getDamageAfterAbsorb / getDamageAfterMagicAbsorb ...
     *   LivingDamageEvent.Pre       <- 【最终伤害】，即将落地  ✔ 就是这里
     *   LivingDamageEvent.Post      <- 已经掉完血
     * </pre>
     * 用户 2026-10-03 原话：「**这个减伤是给最终结算后减伤的**」。
     * <p>🔸 「固定」= 不受护甲值、韧性、**护甲穿透**影响 —— 它就是一刀 0.01 倍。
     * <p>🔸 与四条免疫的<b>分工</b>：免疫是"**直接取消**"（伤害根本不落地），
     * 这一条是"**按比例削**"。所以免疫仍然留在 Incoming 事件上（越早越好），
     * 而这条留在最终结算处 —— 两者不重叠、不叠加。
     */
    @SubscribeEvent
    public static void onFinalDamage(net.neoforged.neoforge.event.entity.living.LivingDamageEvent.Pre event) {
        if (!(event.getEntity() instanceof Player player)) {
            return;
        }
        if (!wearsFullSet(player)) {
            return;
        }
        event.setNewDamage(event.getNewDamage() * Balance.FULL_SET_DAMAGE_MULTIPLIER);
    }

    /**
     * 胸甲（铱：极高密度）—— <b>完全免击退</b>。
     *
     * <p>🔴 这里**刻意不用 ArmorMaterial 的 knockbackResistance**：
     * 那个是**按材质**生效的，一戴就四件都给 ⇒ 做不到"绑在胸甲上"。
     * 而这条要求正是用户定的（"免击退给胸甲"）⇒ 只能走事件。
     * <p>⚠️ 代价如实记：这比属性方式**多一次事件调用**，且**护甲属性面板里不显示** ——
     * 所以提示文案（{@link BedrockAlloyArmorItem}）必须写清楚，否则玩家看不见。
     */
    @SubscribeEvent
    public static void onKnockBack(LivingKnockBackEvent event) {
        if (event.getEntity() instanceof Player player
                && wears(player, EquipmentSlot.CHEST, ModItems.BEDROCK_ALLOY_CHESTPLATE.get())) {
            event.setCanceled(true);
        }
    }

    // =================================================================
    // 🔴 范围耕地（合金锄）—— 用户 2026-10-03：「**然后锄头也要特殊能力**」
    // -----------------------------------------------------------------
    // 与外两条工具**同款开关**：默认单格（走原版右键），**潜行**时把周围 8 格也耕了。
    // ⚠️ 与挖掘那条**不同**：挖掘挂在 `BlockEvent.BreakEvent`，耕地挂在
    //    `PlayerInteractEvent.RightClickBlock` —— 两者是**两条不同的输入路径**，
    //    所以守卫也不用共享（挖不会触发右键）。
    // 🔸 只动**原版那几种可耕地方块**，不碰别的 —— 免得拿锄头在村里乱耕。
    // =================================================================
    @SubscribeEvent
    public static void onRightClickBlock(PlayerInteractEvent.RightClickBlock event) {
        Player player = event.getEntity();
        if (!player.isShiftKeyDown()) {
            return;                                  // 默认单格
        }
        ItemStack tool = player.getItemInHand(event.getHand());
        if (!(tool.getItem() instanceof BedrockAlloyHoeItem)) {
            return;                                  // 只有合金锄
        }
        if (!(event.getLevel() instanceof Level level) || level.isClientSide) {
            return;
        }

        BlockPos origin = event.getPos();
        for (int a = -1; a <= 1; a++) {
            for (int b = -1; b <= 1; b++) {
                if (a == 0 && b == 0) {
                    continue;                        // 中心那一格原版自己会耕
                }
                BlockPos np = origin.offset(a, 0, b);
                BlockState st = level.getBlockState(np);
                if (isTillable(st)) {
                    level.setBlockAndUpdate(np, Blocks.FARMLAND.defaultBlockState());
                }
            }
        }
    }

    /** 原版锄头能耕的那几种（照抄 `HoeItem` 的表，不引它的私有成员）。 */
    private static boolean isTillable(BlockState st) {
        return st.is(Blocks.GRASS_BLOCK) || st.is(Blocks.DIRT) || st.is(Blocks.COARSE_DIRT)
                || st.is(Blocks.ROOTED_DIRT) || st.is(Blocks.PODZOL) || st.is(Blocks.MYCELIUM)
                || st.is(Blocks.DIRT_PATH);
    }

    // =================================================================
    // 🔴 头盔的能力之二：**免疫任何负面效果**
    // -----------------------------------------------------------------
    // 用户 2026-10-03：「**然后你头盔新增一个特殊能力，免疫任何负面 buff**」。
    // 依据：**碳化钨** —— 它是这里最硬、最惰性的那一件；面罩挡的就是"外来的东西"。
    //
    // 🔴 **需要两道，缺一不可**：
    //   ① `MobEffectEvent.Applicable` —— 挡**新施加**的（连粒子都不出现）；
    //   ② `LivingEquipmentChangeEvent` —— 清**已经挂在身上的**（只在"戴上头盔"那一下跑一次）。
    //   只做 ① 的话，**「戴头盔之前中的毒」会一直留着** —— 那是这个功能最容易被
    //   当成"没生效"的一种情况（实测口径：先中毒、再戴头盔）。
    //   🔴 **沿革（旧句逐字留此，可核对）**：② 曾写作 `PlayerTickEvent.Post` ——
    //      那是我第一版（见下面 onEquipmentChange 的 javadoc），因为"每 tick 遍历效果表"
    //      被用户否掉，已改成事件驱动（稳态开销 = 0）。
    //
    // ⚠️ 判据用 `MobEffect#isBeneficial()`，**不是**自己维护一张黑名单 ——
    //    黑名单会漏掉所有其它 mod 的负面效果。原版这个方法是数据驱动的（效果自带标记）。
    // =================================================================
    @SubscribeEvent
    public static void onEffectApplicable(MobEffectEvent.Applicable event) {
        if (!(event.getEntity() instanceof Player player)) {
            return;
        }
        if (!wears(player, EquipmentSlot.HEAD, ModItems.BEDROCK_ALLOY_HELMET.get())) {
            return;
        }
        if (!event.getEffectInstance().getEffect().value().isBeneficial()) {
            event.setResult(MobEffectEvent.Applicable.Result.DO_NOT_APPLY);
        }
    }

    /**
     * 见上面第 ② 条：把**已经挂在身上**的负面效果清掉。
     *
     * <p>🔴 <b>用装备变更事件，不用每 tick</b> —— 用户 2026-10-03：
     * 「**别每tick，开销太大**」。
     * 我第一版写成 `PlayerTickEvent.Post`，那样**每个戴头盔的玩家、每一 tick**
     * 都要遍历一次效果表 —— 而真正需要"清理"的**只有"戴上去"的那一瞬间**。
     * <p>⇒ 判据：**只在 `to` 是合金头盔、且槽位是头**的那一刻跑一次。
     * 之后新增的负面效果由 {@link #onEffectApplicable} 挡住 ⇒ 两条都是事件驱动，
     * **稳态开销 = 0**。
     */
    @SubscribeEvent
    public static void onEquipmentChange(LivingEquipmentChangeEvent event) {
        if (event.getSlot() != EquipmentSlot.HEAD) {
            return;
        }
        if (!(event.getEntity() instanceof Player player)) {
            return;
        }
        if (!event.getTo().is(ModItems.BEDROCK_ALLOY_HELMET.get())) {
            return;                                  // 只有"戴上"那一下
        }
        var active = player.getActiveEffectsMap();
        if (active.isEmpty()) {
            return;
        }
        for (var holder : new ArrayList<>(active.keySet())) {
            var inst = active.get(holder);
            if (inst != null && !inst.getEffect().value().isBeneficial()) {
                player.removeEffect(holder);
            }
        }
    }

    private static boolean wears(Player p, EquipmentSlot slot, net.minecraft.world.item.Item item) {
        return p.getItemBySlot(slot).is(item);
    }

    /** 穿满四件合金甲（给 {@link BedrockAlloyArmorItem} 的"不掉耐久"用）。 */
    public static boolean wearsFullSet(Player p) {
        return wears(p, EquipmentSlot.HEAD, ModItems.BEDROCK_ALLOY_HELMET.get())
                && wears(p, EquipmentSlot.CHEST, ModItems.BEDROCK_ALLOY_CHESTPLATE.get())
                && wears(p, EquipmentSlot.LEGS, ModItems.BEDROCK_ALLOY_LEGGINGS.get())
                && wears(p, EquipmentSlot.FEET, ModItems.BEDROCK_ALLOY_BOOTS.get());
    }

    /** 穿满四件钛甲（全套移动速度 +8% 用；缺一不可）。 */
    public static boolean wearsTitaniumFullSet(Player p) {
        return wears(p, EquipmentSlot.HEAD, ModMetalGear.TITANIUM_HELMET.get())
                && wears(p, EquipmentSlot.CHEST, ModMetalGear.TITANIUM_CHESTPLATE.get())
                && wears(p, EquipmentSlot.LEGS, ModMetalGear.TITANIUM_LEGGINGS.get())
                && wears(p, EquipmentSlot.FEET, ModMetalGear.TITANIUM_BOOTS.get());
    }

    /** 穿满四件镍基高温合金甲（全套火焰 / 岩浆伤害 ×0.5 用；缺一不可）。 */
    public static boolean wearsSuperalloyFullSet(Player p) {
        return wears(p, EquipmentSlot.HEAD, ModMetalGear.NICKEL_SUPERALLOY_HELMET.get())
                && wears(p, EquipmentSlot.CHEST, ModMetalGear.NICKEL_SUPERALLOY_CHESTPLATE.get())
                && wears(p, EquipmentSlot.LEGS, ModMetalGear.NICKEL_SUPERALLOY_LEGGINGS.get())
                && wears(p, EquipmentSlot.FEET, ModMetalGear.NICKEL_SUPERALLOY_BOOTS.get());
    }

    // =================================================================
    // 🔴 范围采掘（合金镐 / 合金锹）
    // -----------------------------------------------------------------
    // 用户 2026-10-03：「合金稿和锹**要给个能力开关**」。
    // **开关 = 潜行**：默认只挖一格，**潜行**才展开 3×3
    // （与下面 `onBlockBreak` 里那段逐字一致 —— 那处本来就写对了，只有这段摘要没跟上）。
    // 🔴 **沿革（旧句逐字留此，可核对、可回滚，不删）**：这一行曾写作
    //    「不潜行挖 3×3，潜行只挖一格」—— 那是**上一版**的口径，与现在的代码
    //    **正好相反**。用户 2026-10-03 把方向翻了过来（原话：「工具那里你改成默认单格」），
    //    `onBlockBreak` 已按新口径改（`if (!player.isShiftKeyDown()) { return; }`），
    //    只有这段摘要注释没跟上 ⇒ 两处打架。
    //    本次按代码把这里改成一致，旧句逐字留在上面这一行。
    // 取这个约定是因为它**零 UI、零 keybind、零网络包**，而且所有范围采掘
    // 工具都是这么做的 —— 玩家不用学。
    //
    // ⚠️ `aoeGuard` 是这个功能**唯一会咬人**的地方：
    //    `Level#destroyBlock` 会**再触发一次本事件** ⇒ 没有它的话
    //    3×3 里的每一格都会再展开一次 3×3 ⇒ **递归炸开一整片地图**。
    //    它只在服务端主线程上用，所以一个静态布尔就够了（不需要 ThreadLocal）。
    // =================================================================
    private static boolean aoeGuard = false;

    @SubscribeEvent
    public static void onBlockBreak(BlockEvent.BreakEvent event) {
        if (aoeGuard) {
            return;                                  // 见上面那条：防递归
        }
        Player player = event.getPlayer();
        if (player == null) {
            return;
        }
        // 🔴 用户 2026-10-03：「**工具那里你改成默认单格**」。
        //    ⇒ 默认**只挖一格**（不会手滑整片铲平），**潜行**才展开 3×3。
        //    ⚠️ 这与上一版**正好相反**（上一版是"不潜行=3×3"）。
        //       反过来的代价：潜行本来还兼着"别掉下悬崖"的语义，现在多了一层
        //       "要开范围" ⇒ 挖方块边缘时注意一下。这是**用户点名要的方向**。
        if (!player.isShiftKeyDown()) {
            return;
        }
        ItemStack tool = player.getMainHandItem();
        if (!(tool.getItem() instanceof AreaMiner)) {
            return;                                  // 只有合金镐 / 合金锹有这能力
        }
        if (!(event.getLevel() instanceof Level level)) {
            return;
        }

        BlockPos origin = event.getPos();
        // 展开平面 = **垂直于视线主轴**的那个平面（跟玩家在挖哪一面一致）
        Vec3 look = player.getViewVector(1.0F);
        double ax = Math.abs(look.x), ay = Math.abs(look.y), az = Math.abs(look.z);
        List<BlockPos> targets = new ArrayList<>(8);
        for (int a = -1; a <= 1; a++) {
            for (int b = -1; b <= 1; b++) {
                if (a == 0 && b == 0) {
                    continue;
                }
                targets.add((ax >= ay && ax >= az) ? origin.offset(0, a, b)
                        : (ay >= az) ? origin.offset(a, 0, b)
                        : origin.offset(a, b, 0));
            }
        }

        aoeGuard = true;
        try {
            for (BlockPos np : targets) {
                BlockState st = level.getBlockState(np);
                if (st.isAir()) {
                    continue;
                }
                // 🔴 只啃**这把工具啃得动的**：
                //    否则拿合金镐对着石头挥一下，会把旁边的泥土/木头也带走。
                if (!tool.isCorrectToolForDrops(st)) {
                    continue;
                }
                level.destroyBlock(np, true, player);
            }
        } finally {
            aoeGuard = false;                        // 异常也要复位，否则能力永久失效
        }
    }

    // =================================================================
    // 🔴 靴子（人工基岩）：穿着时 +20% 移动速度
    // -----------------------------------------------------------------
    // 用户 2026-10-03：靴子要 +20% 移速；**不做按键开关、不做生命回复**，
    // 且**不许出现在状态栏** ⇒ 只能用**属性修饰符**，**不能挂 MobEffect**
    // （药水效果会在右上角显示图标）。
    //
    // 🔴 为什么是「瞬态(transient)修饰符 + 固定 id」：
    //   · 固定 id ⇒ 幂等：挂之前先按下同一个 id 移除 ⇒ 重复穿**不会叠成 +40%**；
    //     （{@code addTransientModifier} 对同 id 会抛 IllegalArgument ⇒
    //      "先移除"是必须的，不是可选的美化）
    //   · transient ⇒ 不写进存档；原版"速度"药水走的也是 transient
    //     （效果每刻重挂）。代价：**登录时已穿着 / 死亡重生** 都不会自动带上
    //     ⇒ 必须补事件（见下）。
    //
    // 🔴 覆盖路径（**全部事件驱动，没有一处每 tick**）：
    //   ① {@link LivingEquipmentChangeEvent}（槽位=脚）—— 穿 / 脱 / 换的主路径；
    //   ② {@link PlayerEvent.PlayerLoggedInEvent} —— 登录时就已经穿着
    //      （transient 不持久化，实测 {@code AttributeInstance.save()} 只写
    //       permanentModifiers）；
    //   ③ {@link PlayerEvent.PlayerRespawnEvent} —— 死亡重生：实测
    //      {@code AttributeMap.assignBaseValues} **只搬 base value、不搬修饰符**，
    //      且重生是 {@code new ServerPlayer} ⇒ 必须重挂。
    //   🔸 维度切换**不需要**补：实测 {@code ServerPlayer.changeDimension} 不重建
    //      玩家实体（字节码里没有 new ServerPlayer），同一实体的修饰符原样保留。
    // =================================================================
    private static final ResourceLocation BOOTS_SPEED_MODIFIER_ID =
            ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "bedrock_alloy_boots_speed");

    @SubscribeEvent
    public static void onBootsEquipmentChange(LivingEquipmentChangeEvent event) {
        if (event.getSlot() != EquipmentSlot.FEET) {
            return;
        }
        if (!(event.getEntity() instanceof Player player)) {
            return;
        }
        syncBootsSpeed(player);
    }

    @SubscribeEvent
    public static void onPlayerLoggedIn(PlayerEvent.PlayerLoggedInEvent event) {
        syncBootsSpeed(event.getEntity());
        syncTitaniumSpeed(event.getEntity());
    }

    @SubscribeEvent
    public static void onPlayerRespawn(PlayerEvent.PlayerRespawnEvent event) {
        syncBootsSpeed(event.getEntity());
        syncTitaniumSpeed(event.getEntity());
    }

    /**
     * 把靴子移速修饰符**同步到当前状态** —— 幂等的唯一入口。
     *
     * <p>无论"穿上 / 脱下 / 换成别的靴子 / 登录 / 重生"，都走这一个方法：
     * 先按固定 id 移除旧修饰符，再（仅当穿着合金靴子时）挂一份新的。
     * ⇒ 不可能叠加、也不可能残留。
     */
    private static void syncBootsSpeed(Player player) {
        if (player.level().isClientSide) {
            return;                                  // 属性由服务端同步，客户端别自己挂
        }
        AttributeInstance speed = player.getAttribute(Attributes.MOVEMENT_SPEED);
        if (speed == null) {
            return;
        }
        // 🔴 幂等关键：先移除同 id，杜绝"+20% → +40%"
        speed.removeModifier(BOOTS_SPEED_MODIFIER_ID);
        if (wears(player, EquipmentSlot.FEET, ModItems.BEDROCK_ALLOY_BOOTS.get())) {
            speed.addTransientModifier(new AttributeModifier(
                    BOOTS_SPEED_MODIFIER_ID, Balance.BOOTS_SPEED_BONUS,
                    AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL));
        }
    }

    // =================================================================
    // 🔴 钛甲全套：四件齐全 +8% 移动速度
    // -----------------------------------------------------------------
    // 口径（R2 方案 §6.4 / §8.2）：
    //   · 固定 id `unit_operations:titanium_full_set_speed`，ADD_MULTIPLIED_TOTAL 0.08；
    //   · 仅四件钛甲齐全生效（wearsTitaniumFullSet），缺一件即移除；
    //   · transient 修饰符 + 固定 id：挂之前先按同 id 移除 ⇒ 幂等，不会叠成 +16%；
    //   · 全部事件驱动（换甲 / 登录 / 重生），不每 tick、不上状态栏（不是 MobEffect）；
    //   · 客户端不挂：属性由服务端同步（与 syncBootsSpeed 同口径）。
    //   全套钛不含基岩靴 ⇒ 不会与基岩靴子的 +20% 叠加。
    // =================================================================
    private static final ResourceLocation TITANIUM_SPEED_MODIFIER_ID =
            ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "titanium_full_set_speed");

    /** 头 / 胸 / 腿 / 脚任一护甲槽变更 ⇒ 重新同步钛全套移速（非护甲槽不处理）。 */
    @SubscribeEvent
    public static void onArmorEquipmentChange(LivingEquipmentChangeEvent event) {
        if (!(event.getEntity() instanceof Player player)) {
            return;
        }
        EquipmentSlot slot = event.getSlot();
        if (slot == EquipmentSlot.HEAD || slot == EquipmentSlot.CHEST
                || slot == EquipmentSlot.LEGS || slot == EquipmentSlot.FEET) {
            syncTitaniumSpeed(player);
        }
    }

    /**
     * 把钛全套移速修饰符同步到当前状态 —— 幂等的唯一入口。
     *
     * <p>无论"穿上 / 脱下 / 换成别的甲 / 登录 / 重生"，都先按固定 id 移除旧修饰符，
     * 仅当四件钛甲齐全时再挂一份 {@code 0.08}（{@code ADD_MULTIPLIED_TOTAL}）。
     * ⇒ 不可能叠加、也不可能残留。
     */
    private static void syncTitaniumSpeed(Player player) {
        if (player.level().isClientSide) {
            return;                                  // 属性由服务端同步，客户端别自己挂
        }
        AttributeInstance speed = player.getAttribute(Attributes.MOVEMENT_SPEED);
        if (speed == null) {
            return;
        }
        // 🔴 幂等关键：先移除同 id，杜绝"+8% → +16%"
        speed.removeModifier(TITANIUM_SPEED_MODIFIER_ID);
        if (wearsTitaniumFullSet(player)) {
            speed.addTransientModifier(new AttributeModifier(
                    TITANIUM_SPEED_MODIFIER_ID, MetalGearBalance.TITANIUM_FULL_SET_SPEED_BONUS,
                    AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL));
        }
    }

}

/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.enchant;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

import com.rog.unit_operations.UnitOperations;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.Holder;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.ItemEnchantments;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.entity.living.LivingEquipmentChangeEvent;
import net.neoforged.neoforge.event.entity.living.LivingKnockBackEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.level.BlockDropsEvent;
import net.neoforged.neoforge.event.level.BlockEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * <b>遗物附魔：护甲 / 工具 7 条效果</b>（R8 实装；数据驱动附魔 JSON 的空 {@code effects}
 * 由本类事件层实现；全部服务端判定，不新增注册表对象、无 Mixin）。
 *
 * <ol>
 *   <li><b>定力 {@code steadfast}</b>（护甲任一部位，I–III）：{@code Attributes.KNOCKBACK_RESISTANCE}
 *       +0.05 / +0.10 / +0.15（{@code ADD_VALUE}）；四件只取最高等级不叠加；总击退抗性
 *       （含护甲材质自带）封顶 {@code 0.75}。用固定 id 的瞬态修饰符实现，换装 / 登录 / 重生 /
 *       击退前重算，不每 tick 扫描。</li>
 *   <li><b>精工 {@code finecraft}</b>（镐 / 斧 / 锹 / 锄，I–III）：主手工具的有效挖掘速度
 *       +0.4 / +0.8 / +1.2（加法）；与热管理共存，二者合计加成不超过
 *       <b>工具基础挖速（{@code tool.getDestroySpeed(state)}）的 +40%</b>。服务端在
 *       {@code PlayerEvent.BreakSpeed} 里计算合计加成并写入玩家瞬态
 *       {@code Attributes.MINING_EFFICIENCY}（原版效率同款同步属性），客户端预测自动读取
 *       同步后的属性；非有效方块（工具基础挖速 ≤1.0）不生效。</li>
 *   <li><b>富集 {@code enrichment}</b>（镐 / 锹，I–III）：破坏方块掉落确定后，额外追加
 *       <b>1 个</b>同种基础掉落物的概率 +10% / +15% / +30%；每方块最多 1 次；只按“剥离全部附魔的
 *       工具”重算基础掉落（不经时运 / 精准采集），不含方块实体（容器）；精准采集不触发。</li>
 *   <li><b>磁吸 {@code magnet}</b>（护甲任一部位，I–III）：在原版拾取盒
 *       （玩家包围盒外扩 1.0 / 0.5 / 1.0 格）基础上额外外扩 1 / 2 / 3 格；每 5 刻处理一次；
 *       只吸 {@link ItemEntity}（不吸经验球 / 箭 / 方块），多件取最高；跳过有拾取延迟、
 *       已被指定给其他拾取者、已移除或空物品的物品实体；只拉向玩家、不直接入包。</li>
 *   <li><b>应急护盾 {@code emergency_shield}</b>（胸甲，I）：在伤害结算之后（{@code LivingDamageEvent.Post}）
 *       若仍存活且生命值 ≤30%，获得 4 点伤害吸收（{@code MobEffects.ABSORPTION} I 级，100 刻 = 5 秒）；
 *       冷却 1800 刻 = 90 秒，按玩家 UUID 共享、不叠加；吸收在伤害之后生效，不参与本次减伤乘算。</li>
 *   <li><b>顺纹伐木 {@code grain_felling}</b>（斧，I）：潜行破坏原木时，6 向 BFS 连锁同一树种
 *       相连原木；<b>总连锁 ≤32 块（含被直接破坏的触发块）</b>，即额外最多 31 块；额外每块消耗
 *       1 点耐久（触发块仍由原版扣 1 点），每块用 {@code ServerLevel#destroyBlock} 正常掉落；
 *       工具耐久归零立即停止；不含菌柄（绯红 / 诡异）、竹、方块实体 / 容器。</li>
 *   <li><b>热管理 {@code thermal_management}</b>（镐，I）：连续有效挖掘（相邻两次破坏间隔 ≤30 刻）；
 *       正在挖第 5 块（此前已连破 4 块）起挖速 +15%，第 10 块（此前已连破 9 块）起 +30% 封顶；
 *       间隔超过 30 刻即视为断链，停止 40 刻（2 秒）后清理 / 清零；与精工合计封顶见第 2 条。</li>
 * </ol>
 *
 * <p>按玩家 UUID 的轻量状态只有 3 张表（连击 / 护盾冷却 / 定力待同步），只在对应事件与
 * {@code ServerTickEvent.Post} 末尾访问；登出清空该玩家，死亡清空连击，服务器实例切换时整体清空。
 * 全部事件只处理服务端（{@link ServerPlayer} / {@link ServerLevel}），无每 tick 全服扫描。
 * <p>🔸 视觉反馈（R9，纯视觉）：只在既有触发点由服务端 {@code ServerLevel#sendParticles} 发原版粒子，
 * 不新增资源 / 音效，不影响数值与判定 —— 富集命中（HAPPY_VILLAGER 5 + CRIT 5）、磁吸每件被吸物品
 * （ELECTRIC_SPARK 1，最多 12 件/周期）、应急护盾触发（TOTEM_OF_UNDYING 12 + HEART 5）、
 * 顺纹伐木每块额外原木（CRIT 3）、热管理刚跨过第 5 / 第 10 块档位（FLAME 4 + SMOKE 3，只跨档一次）、
 * 定力击退且实际给出加成（ENCHANTED_HIT 4）。精工为常驻被动，不另发粒子。
 */
@EventBusSubscriber(modid = UnitOperations.MODID)
public final class GearEnchantEffects {

    private GearEnchantEffects() {
    }

    // ══════════════════════════════════════════════════════════════════
    //  常量（public：自测 / 文档共用）
    // ══════════════════════════════════════════════════════════════════

    /** 定力：总击退抗性封顶（含护甲材质自带值）。 */
    public static final double STEADFAST_CAP = 0.75D;
    /** 附魔通用最高等级（I–III）。 */
    public static final int MAX_ENCHANT_LEVEL = 3;

    /** 精工：每级增加的挖掘速度（加法，+0.4 / +0.8 / +1.2）。 */
    public static final float FINECRAFT_SPEED_PER_LEVEL = 0.4F;
    /** 精工 + 热管理：合计挖速加成不超过工具基础挖速的 +40%。 */
    public static final float FINECRAFT_THERMAL_CAP_FRACTION = 0.40F;

    /** 热管理：连续两次破坏的最大间隔（30 刻 = 1.5 秒）。 */
    public static final int THERMAL_CHAIN_WINDOW_TICKS = 30;
    /** 热管理：停手多久后清理连击状态（40 刻 = 2 秒）。 */
    public static final int THERMAL_RESET_TICKS = 40;
    /** 热管理：从第 5 块起 +15%。 */
    public static final int THERMAL_STAGE1_BLOCK = 5;
    /** 热管理：从第 10 块起 +30%（封顶）。 */
    public static final int THERMAL_STAGE2_BLOCK = 10;
    /** 热管理：第一档挖速加成（15%）。 */
    public static final float THERMAL_STAGE1_BONUS = 0.15F;
    /** 热管理：第二档挖速加成（30%）。 */
    public static final float THERMAL_STAGE2_BONUS = 0.30F;

    /** 磁吸：处理间隔（5 刻 = 0.25 秒，最多 1 次）。 */
    public static final int MAGNET_INTERVAL_TICKS = 5;
    /** 磁吸：每级额外吸附半径（1.0 格）。 */
    public static final double MAGNET_RADIUS_PER_LEVEL = 1.0D;
    /** 磁吸：每 5 刻给物品实体设置的朝玩家速度（格/刻）。 */
    public static final double MAGNET_PULL_SPEED = 0.45D;
    /** 磁吸：每个处理周期最多为多少件被吸物品发 1 粒 ELECTRIC_SPARK（超过时只取最近的）。 */
    public static final int MAGNET_MAX_PARTICLES_PER_PERIOD = 12;

    /** 应急护盾：触发生命阈值（≤30% 最大生命）。 */
    public static final float SHIELD_HEALTH_THRESHOLD = 0.30F;
    /** 应急护盾：伤害吸收持续（100 刻 = 5 秒）。 */
    public static final int SHIELD_DURATION_TICKS = 100;
    /** 应急护盾：冷却（1800 刻 = 90 秒，按玩家 UUID 共享）。 */
    public static final int SHIELD_COOLDOWN_TICKS = 1800;
    /** 应急护盾：伤害吸收点数（4 点 = 2 颗心；{@code MobEffects.ABSORPTION} I 级）。 */
    public static final int SHIELD_ABSORPTION_POINTS = 4;

    /** 顺纹伐木：总连锁上限（含触发块本身）。 */
    public static final int GRAIN_FELLING_MAX_BLOCKS = 32;
    /** 顺纹伐木：额外连锁上限（总上限 − 触发块 = 31）。 */
    public static final int GRAIN_FELLING_MAX_EXTRA_BLOCKS = GRAIN_FELLING_MAX_BLOCKS - 1;

    // ══════════════════════════════════════════════════════════════════
    //  内部常量 / 轻量状态
    // ══════════════════════════════════════════════════════════════════

    /** 定力属性修饰符的固定 id（先按同 id 移除再按需挂，天然幂等 / 不叠加）。 */
    private static final ResourceLocation STEADFAST_MODIFIER_ID =
            ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "enchant_steadfast");
    /** 精工 + 热管理合计挖速加成：写在玩家 {@code Attributes.MINING_EFFICIENCY} 上的固定 id。 */
    private static final ResourceLocation MINING_SPEED_MODIFIER_ID =
            ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "enchant_finecraft_thermal");
    /** 原版精准采集 key（富集与之共存时不触发）。 */
    private static final ResourceKey<Enchantment> SILK_TOUCH = ResourceKey.create(Registries.ENCHANTMENT,
            ResourceLocation.withDefaultNamespace("silk_touch"));
    /** 护甲四个槽位（定力 / 磁吸取最高等级用）。 */
    private static final EquipmentSlot[] ARMOR_SLOTS = {
            EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET};
    /** 原木系列去掉的前缀 / 后缀（同树种归一化）。 */
    private static final String STRIPPED_PREFIX = "stripped_";
    private static final String[] LOG_SUFFIXES = {"_log", "_wood", "_stem", "_hyphae"};

    /** 热管理：玩家 UUID → （当前连击已破坏块数, 上一块破坏时的服务器刻）。 */
    private static final Map<UUID, ThermalState> THERMAL_CHAIN = new HashMap<>();
    /** 应急护盾：玩家 UUID → 冷却结束的服务器刻。 */
    private static final Map<UUID, Long> SHIELD_READY_AT = new HashMap<>();
    /** 定力：等待在本 tick 末尾（装备属性已更新）重新同步的玩家 UUID。 */
    private static final Set<UUID> PENDING_STEADFAST = new HashSet<>();
    /** 顺纹伐木递归保护（同一线程内进行额外连锁时，忽略被再次触发的破坏事件）。 */
    private static final ThreadLocal<Boolean> GRAIN_FELLING_ACTIVE = ThreadLocal.withInitial(() -> Boolean.FALSE);
    /** 上一次服务 tick 的服务器实例；切换存档 / 重启服务器时清空计时表。 */
    private static MinecraftServer lastServer;

    /** 热管理连击状态：已连续破坏的块数 + 上次破坏时刻。 */
    private record ThermalState(int count, long lastBreakTick) {
    }

    // ══════════════════════════════════════════════════════════════════
    //  公共纯函数（自测 / 其它效果类可复用）
    // ══════════════════════════════════════════════════════════════════

    /**
     * 读取物品栈上某条附魔的等级（0 = 未附魔）。直接读 {@code minecraft:enchantments} 组件，
     * 不做附魔注册表 Holder 查找，离线 / 服务端皆安全。
     */
    public static int enchantLevel(ItemStack stack, ResourceKey<Enchantment> enchantment) {
        if (stack == null || stack.isEmpty()) {
            return 0;
        }
        ItemEnchantments enchantments = stack.getOrDefault(DataComponents.ENCHANTMENTS, ItemEnchantments.EMPTY);
        for (var entry : enchantments.entrySet()) {
            Holder<Enchantment> holder = entry.getKey();
            if (holder.is(enchantment)) {
                return entry.getIntValue();
            }
        }
        return 0;
    }

    /** 定力：等级 I/II/III → 击退抗性 +0.05 / +0.10 / +0.15（其余 / 越界夹到 0–3）。 */
    public static double steadfastBonus(int level) {
        return switch (Math.max(0, Math.min(MAX_ENCHANT_LEVEL, level))) {
            case 1 -> 0.05D;
            case 2 -> 0.10D;
            case 3 -> 0.15D;
            default -> 0.0D;
        };
    }

    /** 精工：等级 I/II/III → 挖掘速度 +0.4 / +0.8 / +1.2（加法）。 */
    public static float finecraftSpeedBonus(int level) {
        return Math.max(0, Math.min(MAX_ENCHANT_LEVEL, level)) * FINECRAFT_SPEED_PER_LEVEL;
    }

    /** 富集：等级 I/II/III → 额外 1 个基础掉落物的概率 0.10 / 0.15 / 0.30。 */
    public static float enrichmentChance(int level) {
        return switch (Math.max(0, Math.min(MAX_ENCHANT_LEVEL, level))) {
            case 1 -> 0.10F;
            case 2 -> 0.15F;
            case 3 -> 0.30F;
            default -> 0.0F;
        };
    }

    /** 磁吸：等级 I/II/III → 额外吸附半径 +1.0 / +2.0 / +3.0 格。 */
    public static double magnetRadiusBonus(int level) {
        return Math.max(0, Math.min(MAX_ENCHANT_LEVEL, level)) * MAGNET_RADIUS_PER_LEVEL;
    }

    /**
     * 热管理：给定“此前已连续破坏的原木 / 方块数”，返回正在挖下一块时的挖速加成比例。
     * <p>第 5 块 = 此前已连破 4 块 ⇒ 0.15；第 10 块 = 此前已连破 9 块 ⇒ 0.30；其余 0。
     */
    public static float thermalSpeedFraction(int priorConsecutiveBlocks) {
        int currentBlock = priorConsecutiveBlocks + 1;
        if (currentBlock >= THERMAL_STAGE2_BLOCK) {
            return THERMAL_STAGE2_BONUS;
        }
        if (currentBlock >= THERMAL_STAGE1_BLOCK) {
            return THERMAL_STAGE1_BONUS;
        }
        return 0.0F;
    }

    // ── 纯视觉粒子帮手（只发原版粒子；调用点都在实际触发分支内） ──

    /** 在方块中心发一组粒子（三轴 spread 相同，speed 为原版粒子速度参数）。 */
    private static void sendBlockParticles(ServerLevel level, BlockPos pos, ParticleOptions type,
                                           int count, double spread, double speed) {
        level.sendParticles(type, pos.getX() + 0.5D, pos.getY() + 0.5D, pos.getZ() + 0.5D,
                count, spread, spread, spread, speed);
    }

    /** 在玩家身体中心发一组粒子。 */
    private static void sendPlayerParticles(ServerLevel level, Player player, ParticleOptions type,
                                            int count, double spread, double speed) {
        level.sendParticles(type, player.getX(), player.getY() + player.getBbHeight() * 0.5D, player.getZ(),
                count, spread, spread, spread, speed);
    }

    // ══════════════════════════════════════════════════════════════════
    //  1) 定力 steadfast：属性修饰符 + 换装 / 登录 / 重生 / 击退前同步
    // ══════════════════════════════════════════════════════════════════
    // 时序说明：原版 LivingEntity.collectEquipmentChanges() 在发出 LivingEquipmentChangeEvent
    // 之后才移除旧装备 / 添加新装备的属性修饰符，因此事件里读到的是旧装备抗性 —— 这里只登记待同步，
    // 统一在 ServerTickEvent.Post（本 tick 所有实体 tick 完、装备属性已更新）重算；
    // 另外 LivingKnockBackEvent 里原版尚未读取 KNOCKBACK_RESISTANCE，也即时 sync 一次兜底。

    @SubscribeEvent
    public static void onEquipmentChange(LivingEquipmentChangeEvent event) {
        if (!(event.getEntity() instanceof ServerPlayer player)) {
            return;
        }
        EquipmentSlot slot = event.getSlot();
        if (slot == EquipmentSlot.MAINHAND) {
            // 切到没有精工 / 热管理的物品（含工具损坏变空）时立刻清掉旧挖速修饰符
            ItemStack to = event.getTo();
            if (enchantLevel(to, RelicEnchantKeys.FINECRAFT) <= 0
                    && enchantLevel(to, RelicEnchantKeys.THERMAL_MANAGEMENT) <= 0) {
                AttributeInstance efficiency = player.getAttribute(Attributes.MINING_EFFICIENCY);
                if (efficiency != null) {
                    efficiency.removeModifier(MINING_SPEED_MODIFIER_ID);
                }
            }
            return;
        }
        if (slot == EquipmentSlot.HEAD || slot == EquipmentSlot.CHEST
                || slot == EquipmentSlot.LEGS || slot == EquipmentSlot.FEET) {
            PENDING_STEADFAST.add(player.getUUID());
        }
    }

    @SubscribeEvent
    public static void onPlayerLoggedIn(PlayerEvent.PlayerLoggedInEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            PENDING_STEADFAST.add(player.getUUID());
        }
    }

    @SubscribeEvent
    public static void onPlayerRespawn(PlayerEvent.PlayerRespawnEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            PENDING_STEADFAST.add(player.getUUID());
        }
    }

    @SubscribeEvent
    public static void onLivingKnockBack(LivingKnockBackEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            double bonus = syncSteadfast(player); // 原版随后读取 Attributes.KNOCKBACK_RESISTANCE
            // 视觉：本次确实给出定力加成（非 0、未被 0.75 上限吃掉）时，在玩家周围发一次
            if (bonus > 0.0D && player.level() instanceof ServerLevel level) {
                sendPlayerParticles(level, player, ParticleTypes.ENCHANTED_HIT, 4, 0.4D, 0.05D);
            }
        }
    }

    /**
     * 幂等同步定力修饰符：先按固定 id 移除，再按“四件最高等级”计算。
     * <p>总抗性（含护甲材质自带）封顶 0.75：若当前已有抗性 ≥0.75，不再追加（不会削减护甲自带值）；
     * 否则追加的量为 {@code min(定力加成, 0.75 - 当前抗性)}。
     *
     * @return 本次实际追加的抗性数值（0 = 未追加；仅供纯视觉粒子判断，不改变同步逻辑）
     */
    private static double syncSteadfast(ServerPlayer player) {
        AttributeInstance knockback = player.getAttribute(Attributes.KNOCKBACK_RESISTANCE);
        if (knockback == null) {
            return 0.0D;
        }
        knockback.removeModifier(STEADFAST_MODIFIER_ID);
        int level = maxArmorEnchantLevel(player, RelicEnchantKeys.STEADFAST);
        if (level <= 0) {
            return 0.0D;
        }
        double bonus = steadfastBonus(level);
        if (bonus <= 0.0D) {
            return 0.0D;
        }
        double current = knockback.getValue(); // 已移除本类修饰符，含护甲材质 / 其它来源
        double add = Math.min(bonus, Math.max(0.0D, STEADFAST_CAP - current));
        if (add > 1.0E-6D) {
            knockback.addTransientModifier(new AttributeModifier(
                    STEADFAST_MODIFIER_ID, add, AttributeModifier.Operation.ADD_VALUE));
            return add;
        }
        return 0.0D;
    }

    /** 四件护甲中某条附魔的最高等级（多件取最高，不叠加）。 */
    private static int maxArmorEnchantLevel(Player player, ResourceKey<Enchantment> enchantment) {
        int max = 0;
        for (EquipmentSlot slot : ARMOR_SLOTS) {
            max = Math.max(max, enchantLevel(player.getItemBySlot(slot), enchantment));
        }
        return max;
    }

    // ══════════════════════════════════════════════════════════════════
    //  2) 精工 finecraft + 7) 热管理 thermal_management：
    //     PlayerEvent.BreakSpeed（服务端计算 → 同步属性 MINING_EFFICIENCY）
    // ══════════════════════════════════════════════════════════════════

    /**
     * 主手工具挖速：精工（加法）+ 热管理（百分比）合计封顶“工具基础挖速的 +40%”。
     *
     * <p>口径：工具基础挖速 = {@code tool.getDestroySpeed(state)}（Tool 组件为该方块给出的采矿速度，
     * 通常 = Tier 速度；非有效方块为 1.0，此时与效率附魔一样不生效）。
     * <ul>
     *   <li>精工加成 = 0.4 × clamp(等级, 0, 3)（绝对加法）；</li>
     *   <li>热管理加成 = 工具基础挖速 × 15% 或 30%（按正在挖的是第几块）；</li>
     *   <li>实际加成 = min(精工加成 + 热管理加成, 工具基础挖速 × 40%)。</li>
     * </ul>
     * 只有服务端（{@link ServerPlayer}）计算，并把结果写到玩家的瞬态
     * {@code Attributes.MINING_EFFICIENCY} 修饰符（固定 id；{@code addOrUpdateTransientModifier}
     * 仅数值变化时标脏同步）。客户端预测读取的是同步后的属性 —— 与效率附魔同一路径，
     * 因此玩家实际看到的挖掘进度同步加快（不改 {@code BreakSpeed} 事件值本身，避免双端不一致）。
     * <p>注：原版 {@code getDigSpeed} 先读属性再发 BreakSpeed 事件，所以属性变化从下一次
     * {@code getDigSpeed}（下一 tick）起生效；随后客户端收到属性同步。
     */
    @SubscribeEvent
    public static void onBreakSpeed(PlayerEvent.BreakSpeed event) {
        if (!(event.getEntity() instanceof ServerPlayer player)) {
            return;
        }
        if (!(player.level() instanceof ServerLevel level)) {
            return;
        }
        AttributeInstance efficiency = player.getAttribute(Attributes.MINING_EFFICIENCY);
        if (efficiency == null) {
            return;
        }
        ItemStack tool = player.getMainHandItem();
        int fineLevel = enchantLevel(tool, RelicEnchantKeys.FINECRAFT);
        boolean thermal = enchantLevel(tool, RelicEnchantKeys.THERMAL_MANAGEMENT) > 0;
        if (tool.isEmpty() || (fineLevel <= 0 && !thermal)) {
            efficiency.removeModifier(MINING_SPEED_MODIFIER_ID);
            return;
        }
        BlockState state = event.getState();
        float toolBase = tool.getDestroySpeed(state);
        if (toolBase <= 1.0F) {
            return; // 与效率附魔同门槛：仅对该工具有效的方块（getDigSpeed 对 <=1.0 不叠加属性）
        }
        long now = level.getServer().getTickCount();
        float finecraft = finecraftSpeedBonus(fineLevel);
        float thermalFraction = thermal ? currentThermalFraction(player.getUUID(), now) : 0.0F;
        float bonus = Math.min(finecraft + toolBase * thermalFraction,
                toolBase * FINECRAFT_THERMAL_CAP_FRACTION);
        if (bonus <= 1.0E-6F) {
            efficiency.removeModifier(MINING_SPEED_MODIFIER_ID);
        } else {
            efficiency.addOrUpdateTransientModifier(new AttributeModifier(
                    MINING_SPEED_MODIFIER_ID, bonus, AttributeModifier.Operation.ADD_VALUE));
        }
    }

    /** 当前连击对应的热管理比例（仅当距上次破坏 ≤30 刻；>40 刻顺手清理）。 */
    private static float currentThermalFraction(UUID playerId, long now) {
        ThermalState state = THERMAL_CHAIN.get(playerId);
        if (state == null) {
            return 0.0F;
        }
        long gap = now - state.lastBreakTick();
        if (gap > THERMAL_RESET_TICKS) {
            THERMAL_CHAIN.remove(playerId);
            return 0.0F;
        }
        if (gap > THERMAL_CHAIN_WINDOW_TICKS) {
            return 0.0F; // 已超过 1.5 秒：连击断开（状态等 2 秒清理或下次破坏重置）
        }
        return thermalSpeedFraction(state.count());
    }

    // ══════════════════════════════════════════════════════════════════
    //  6) 顺纹伐木 grain_felling + 7) 热管理记录：BlockEvent.BreakEvent
    // ══════════════════════════════════════════════════════════════════

    @SubscribeEvent(priority = EventPriority.LOWEST)
    public static void onBlockBreak(BlockEvent.BreakEvent event) {
        if (event.isCanceled() || GRAIN_FELLING_ACTIVE.get()) {
            return;
        }
        if (!(event.getLevel() instanceof ServerLevel level)) {
            return;
        }
        Player player = event.getPlayer();
        if (player.isSpectator()) {
            return;
        }
        ItemStack tool = player.getMainHandItem();
        // 热管理：记录连续破坏（只统计该镐有效的方块，与 BreakSpeed 同门槛）
        recordThermalBreak(level, player, tool, event.getState());
        // 顺纹伐木：潜行 + 原木 + 斧上带附魔
        if (player.isShiftKeyDown() && isFellableLog(event.getState())
                && enchantLevel(tool, RelicEnchantKeys.GRAIN_FELLING) > 0) {
            fellTree(level, player, event.getPos(), event.getState());
        }
    }

    // ── 热管理记录 ──

    /**
     * 每次玩家成功破坏一块（未取消的 BreakEvent）时推进连击计数。
     * <p>只有“主手镐带热管理且该方块对镐有效（基础挖速 >1.0）”才计数；
     * 与上次破坏间隔 ≤30 刻则连击 +1（封顶 10 以免无意义增长），否则重新从 1 开始。
     * <p>注意：此处 count 是<b>已经破坏</b>的块数；正在挖下一块时由
     * {@link #thermalSpeedFraction(int)} 换算成“第 5 / 10 块”的门槛（此前 4 / 9 块）。
     */
    private static void recordThermalBreak(ServerLevel level, Player player, ItemStack tool, BlockState state) {
        if (enchantLevel(tool, RelicEnchantKeys.THERMAL_MANAGEMENT) <= 0) {
            return;
        }
        if (tool.getDestroySpeed(state) <= 1.0F) {
            return;
        }
        long now = level.getServer().getTickCount();
        UUID id = player.getUUID();
        ThermalState previous = THERMAL_CHAIN.get(id);
        int previousCount = 0;
        int count = 1;
        if (previous != null && now - previous.lastBreakTick() <= THERMAL_CHAIN_WINDOW_TICKS) {
            previousCount = previous.count();
            count = Math.min(previousCount + 1, THERMAL_STAGE2_BLOCK);
        }
        THERMAL_CHAIN.put(id, new ThermalState(count, now));
        // 视觉：只在刚达到第 5 块 / 第 10 块档位的那一下提示一次（连击封顶后不重复触发）
        boolean reachedStage1 = previousCount < THERMAL_STAGE1_BLOCK && count >= THERMAL_STAGE1_BLOCK;
        boolean reachedStage2 = previousCount < THERMAL_STAGE2_BLOCK && count >= THERMAL_STAGE2_BLOCK;
        if (reachedStage1 || reachedStage2) {
            sendPlayerParticles(level, player, ParticleTypes.FLAME, 4, 0.35D, 0.02D);
            sendPlayerParticles(level, player, ParticleTypes.SMOKE, 3, 0.35D, 0.02D);
        }
    }

    // ── 顺纹伐木 ──

    /**
     * 只对原木类生效：在 {@code #minecraft:logs} 中，但排除 {@code #minecraft:crimson_stems} /
     * {@code #minecraft:warped_stems}（绯红 / 诡异菌柄与菌核）以及方块实体（容器）。
     * 竹块不在 {@code #minecraft:logs}，天然不参与。
     */
    private static boolean isFellableLog(BlockState state) {
        return state.is(BlockTags.LOGS)
                && !state.is(BlockTags.CRIMSON_STEMS)
                && !state.is(BlockTags.WARPED_STEMS)
                && !state.hasBlockEntity();
    }

    /**
     * 同树种口径：同 Block，或同“命名空间 + 去前缀 {@code stripped_} + 去后缀
     * {@code _log / _wood / _stem / _hyphae}”后的树种键。
     * <p>因此原版橡木 / 云杉 / 白桦 / 丛林 / 金合欢 / 深色橡木 / 红树 / 樱花等
     * “原木 / 木头 / 去皮原木 / 去皮木头”互相匹配，按同样命名的模组原木也按系列匹配；
     * 仅同树种且 6 向相连（上下 / 四邻）的原木会被连锁。
     */
    private static String treeSpeciesKey(BlockState state) {
        ResourceLocation id = BuiltInRegistries.BLOCK.getKey(state.getBlock());
        String path = id.getPath();
        if (path.startsWith(STRIPPED_PREFIX)) {
            path = path.substring(STRIPPED_PREFIX.length());
        }
        for (String suffix : LOG_SUFFIXES) {
            if (path.endsWith(suffix)) {
                path = path.substring(0, path.length() - suffix.length());
                break;
            }
        }
        return id.getNamespace() + ":" + path;
    }

    /**
     * 连锁砍倒：总上限 32 块含触发块，因此 BFS 最多收集 31 块额外原木。
     * <p>耐久：触发块由原版正常扣 1 点；每块额外原木用
     * {@code hurtAndBreak(1, player, MAINHAND)} 扣 1 点，工具空 / 归零立即停止。
     * <p>掉落：额外原木用 {@code serverLevel.destroyBlock(pos, true, player)} 按原方块正常掉落。
     */
    private static void fellTree(ServerLevel level, Player player, BlockPos origin, BlockState originState) {
        String species = treeSpeciesKey(originState);
        List<BlockPos> extra = collectConnectedLogs(level, origin, species);
        if (extra.isEmpty()) {
            return;
        }
        GRAIN_FELLING_ACTIVE.set(Boolean.TRUE);
        try {
            for (BlockPos pos : extra) {
                ItemStack tool = player.getMainHandItem();
                if (tool.isEmpty()) {
                    break; // 工具已损坏：停止继续连锁
                }
                BlockState current = level.getBlockState(pos);
                if (!isFellableLog(current) || !species.equals(treeSpeciesKey(current))) {
                    continue; // 期间被改动 / 不再是同树种原木
                }
                if (level.destroyBlock(pos, true, player)) {
                    sendBlockParticles(level, pos, ParticleTypes.CRIT, 3, 0.3D, 0.02D);
                    tool.hurtAndBreak(1, player, EquipmentSlot.MAINHAND);
                }
            }
        } finally {
            GRAIN_FELLING_ACTIVE.remove();
        }
    }

    /** 6 向 BFS 收集同树种相连原木（不含触发块），额外最多 31 块（总连锁 ≤32）。 */
    private static List<BlockPos> collectConnectedLogs(ServerLevel level, BlockPos origin, String species) {
        Set<BlockPos> visited = new HashSet<>();
        ArrayDeque<BlockPos> queue = new ArrayDeque<>();
        List<BlockPos> result = new ArrayList<>();
        visited.add(origin);
        queue.add(origin);
        while (!queue.isEmpty() && result.size() < GRAIN_FELLING_MAX_EXTRA_BLOCKS) {
            BlockPos current = queue.poll();
            for (Direction direction : Direction.values()) { // 6 向：下上北南西东
                BlockPos next = current.relative(direction);
                if (!visited.add(next)) {
                    continue;
                }
                BlockState state = level.getBlockState(next);
                if (!isFellableLog(state) || !species.equals(treeSpeciesKey(state))) {
                    continue;
                }
                result.add(next);
                queue.add(next);
                if (result.size() >= GRAIN_FELLING_MAX_EXTRA_BLOCKS) {
                    break;
                }
            }
        }
        return result;
    }

    // ══════════════════════════════════════════════════════════════════
    //  3) 富集 enrichment：BlockDropsEvent
    // ══════════════════════════════════════════════════════════════════

    /**
     * 方块掉落确定后（{@link BlockDropsEvent}）：若破坏者主手工具带富集，按 10/15/30% 掷骰；
     * 命中则用“剥离全部附魔的工具副本”重算该方块的基础掉落（不经时运 / 精准采集），
     * 取其中一个非空基础掉落物复制 1 个，作为新的 {@link ItemEntity} 追加到事件掉落列表。
     * <ul>
     *   <li>精准采集（与富集可共存）：检测到即不触发；</li>
     *   <li>容器 / 方块实体：{@code state.hasBlockEntity() || getBlockEntity() != null} 直接排除；</li>
     *   <li>每方块最多 1 次：单个 BlockDropsEvent 只追加 1 个物品实体；</li>
     *   <li>附加物沿用原版默认 10 刻拾取延迟（{@code setDefaultPickUpDelay}）。</li>
     * </ul>
     */
    @SubscribeEvent
    public static void onBlockDrops(BlockDropsEvent event) {
        if (event.isCanceled()) {
            return;
        }
        if (!(event.getBreaker() instanceof ServerPlayer)) {
            return;
        }
        ItemStack tool = event.getTool();
        int level = enchantLevel(tool, RelicEnchantKeys.ENRICHMENT);
        if (level <= 0) {
            return;
        }
        if (enchantLevel(tool, SILK_TOUCH) > 0) {
            return; // 精准采集生效时不触发
        }
        BlockState state = event.getState();
        if (state.hasBlockEntity() || event.getBlockEntity() != null) {
            return; // 容器 / 方块实体战利品不参与
        }
        float chance = enrichmentChance(level);
        if (chance <= 0.0F) {
            return;
        }
        ServerLevel serverLevel = event.getLevel();
        if (serverLevel.getRandom().nextFloat() >= chance) {
            return;
        }
        // 基础掉落：工具副本剥离所有附魔（时运 / 精准等），其它组件保留
        ItemStack baseTool = tool.copy();
        baseTool.set(DataComponents.ENCHANTMENTS, ItemEnchantments.EMPTY);
        baseTool.set(DataComponents.STORED_ENCHANTMENTS, ItemEnchantments.EMPTY);
        List<ItemStack> baseDrops = Block.getDrops(state, serverLevel, event.getPos(), null, null, baseTool);
        ItemStack chosen = null;
        for (ItemStack drop : baseDrops) {
            if (!drop.isEmpty()) {
                chosen = drop;
                break;
            }
        }
        if (chosen == null) {
            return; // 该方块没有基础掉落（如基岩 / 无掉落方块）
        }
        BlockPos pos = event.getPos();
        ItemEntity extra = new ItemEntity(serverLevel, pos.getX() + 0.5D, pos.getY() + 0.5D, pos.getZ() + 0.5D,
                chosen.copyWithCount(1));
        extra.setDefaultPickUpDelay();
        event.getDrops().add(extra);
        // 视觉：确实追加了额外掉落才发粒子（方块中心）
        sendBlockParticles(serverLevel, pos, ParticleTypes.HAPPY_VILLAGER, 5, 0.4D, 0.05D);
        sendBlockParticles(serverLevel, pos, ParticleTypes.CRIT, 5, 0.4D, 0.05D);
    }

    // ══════════════════════════════════════════════════════════════════
    //  4) 磁吸 magnet：PlayerTickEvent（每 5 刻）
    // ══════════════════════════════════════════════════════════════════

    /**
     * 每名服务端玩家每 5 刻至多处理一次（{@code player.tickCount % 5 == 0}），仅对四件护甲中
     * 带磁吸（取最高等级）的玩家生效：把原版拾取盒外扩 {@code 1 / 2 / 3} 格范围内、可被该玩家
     * 拾取的 {@link ItemEntity} 朝玩家轻推（设置速度 + {@code hurtMarked} 同步），不直接入包、
     * 不跨维度、不吸经验球 / 箭 / 其他实体。
     */
    @SubscribeEvent
    public static void onPlayerTick(PlayerTickEvent.Post event) {
        if (!(event.getEntity() instanceof ServerPlayer player)) {
            return;
        }
        if (player.tickCount % MAGNET_INTERVAL_TICKS != 0) {
            return;
        }
        if (player.isSpectator() || !player.isAlive()) {
            return;
        }
        int level = maxArmorEnchantLevel(player, RelicEnchantKeys.MAGNET);
        if (level <= 0) {
            return;
        }
        double extra = magnetRadiusBonus(level); // 1 / 2 / 3 格
        // 原版拾取盒 = 玩家包围盒外扩 (1.0, 0.5, 1.0)；磁吸再额外外扩 (extra, extra, extra)
        var area = player.getBoundingBox().inflate(1.0D + extra, 0.5D + extra, 1.0D + extra);
        Vec3 target = player.position().add(0.0D, player.getBbHeight() * 0.5D, 0.0D);
        List<ItemEntity> pulled = new ArrayList<>();
        for (ItemEntity item : player.level().getEntitiesOfClass(ItemEntity.class, area,
                item -> canMagnetPull(item, player))) {
            Vec3 delta = target.subtract(item.position());
            double distance = delta.length();
            if (distance < 1.0E-3D) {
                continue;
            }
            double speed = Math.min(MAGNET_PULL_SPEED, distance);
            item.setDeltaMovement(delta.scale(speed / distance));
            item.hurtMarked = true; // 同步速度给客户端
            pulled.add(item);
        }
        // 视觉：每个实际被吸的物品 1 粒 ELECTRIC_SPARK；数量多时只取最近的 12 件，避免刷屏
        if (!pulled.isEmpty()) {
            if (pulled.size() > MAGNET_MAX_PARTICLES_PER_PERIOD) {
                pulled.sort(Comparator.comparingDouble(
                        item -> item.distanceToSqr(player.getX(), player.getY(), player.getZ())));
            }
            ServerLevel serverLevel = player.serverLevel();
            int shown = Math.min(pulled.size(), MAGNET_MAX_PARTICLES_PER_PERIOD);
            for (int i = 0; i < shown; i++) {
                ItemEntity item = pulled.get(i);
                serverLevel.sendParticles(ParticleTypes.ELECTRIC_SPARK, item.getX(), item.getY() + 0.25D, item.getZ(),
                        1, 0.0D, 0.0D, 0.0D, 0.02D);
            }
        }
    }

    /** 磁吸资格：存活 / 有物品 / 无拾取延迟（含永不拾取）/ 拾取目标为空或就是本玩家。 */
    private static boolean canMagnetPull(ItemEntity item, ServerPlayer player) {
        if (item.isRemoved() || !item.isAlive() || item.getItem().isEmpty()) {
            return false;
        }
        if (item.hasPickUpDelay()) {
            return false; // pickupDelay > 0（含 32767 永不拾取）
        }
        UUID target = item.getTarget();
        return target == null || target.equals(player.getUUID());
    }

    // ══════════════════════════════════════════════════════════════════
    //  5) 应急护盾 emergency_shield：LivingDamageEvent.Post
    // ══════════════════════════════════════════════════════════════════

    /**
     * 伤害结算之后（{@code LivingDamageEvent.Post}，生命与已有吸收均已扣除）：胸甲带应急护盾、
     * 仍存活、受到的实际伤害 &gt;0 且当前生命 ≤30% 最大生命时，若冷却已好则：
     * 记下 90 秒（1800 刻）冷却（UUID 共享，换胸甲不重置），并施加
     * {@code MobEffects.ABSORPTION} I 级 100 刻（4 点吸收 = 2 颗心，5 秒）。
     * <p>因为是在伤害结算之后施加，所以不与保护附魔 / 基岩 99% 最终减伤叠乘，也不减少本次伤害。
     */
    @SubscribeEvent
    public static void onDamagePost(LivingDamageEvent.Post event) {
        if (!(event.getEntity() instanceof ServerPlayer player)) {
            return;
        }
        if (event.getNewDamage() <= 0.0F) {
            return;
        }
        if (!player.isAlive() || player.getHealth() <= 0.0F) {
            return;
        }
        if (player.getHealth() > player.getMaxHealth() * SHIELD_HEALTH_THRESHOLD) {
            return;
        }
        if (enchantLevel(player.getItemBySlot(EquipmentSlot.CHEST), RelicEnchantKeys.EMERGENCY_SHIELD) <= 0) {
            return;
        }
        if (!(player.level() instanceof ServerLevel level)) {
            return;
        }
        long now = level.getServer().getTickCount();
        UUID id = player.getUUID();
        Long readyAt = SHIELD_READY_AT.get(id);
        if (readyAt != null) {
            if (now < readyAt) {
                return; // 90 秒共享冷却中
            }
            SHIELD_READY_AT.remove(id);
        }
        SHIELD_READY_AT.put(id, now + SHIELD_COOLDOWN_TICKS);
        // I 级吸收 = 4 点（AbsorptionMobEffect#onEffectStarted: max(当前吸收, 4×(1+amplifier))）
        player.addEffect(new MobEffectInstance(MobEffects.ABSORPTION, SHIELD_DURATION_TICKS, 0));
        // 视觉：护盾实际触发（已写冷却并施加吸收）后，在玩家周围发一次
        sendPlayerParticles(level, player, ParticleTypes.TOTEM_OF_UNDYING, 12, 0.6D, 0.05D);
        sendPlayerParticles(level, player, ParticleTypes.HEART, 5, 0.6D, 0.05D);
    }

    // ══════════════════════════════════════════════════════════════════
    //  状态清理：登出 / 死亡 / 服务器实例切换 / 周期到期
    // ══════════════════════════════════════════════════════════════════

    @SubscribeEvent
    public static void onPlayerLoggedOut(PlayerEvent.PlayerLoggedOutEvent event) {
        UUID id = event.getEntity().getUUID();
        THERMAL_CHAIN.remove(id);
        SHIELD_READY_AT.remove(id);
        PENDING_STEADFAST.remove(id);
    }

    @SubscribeEvent
    public static void onLivingDeath(LivingDeathEvent event) {
        if (event.getEntity() instanceof Player player) {
            THERMAL_CHAIN.remove(player.getUUID());
            PENDING_STEADFAST.remove(player.getUUID());
            // 护盾冷却保留到 1800 刻自然到期（死亡不刷新 90 秒冷却）
        }
    }

    /**
     * 服务端末 tick：
     * <ol>
     *   <li>服务器实例变化（退出重进 / 换存档）⇒ 整体清空计时表，并把在线玩家登记为待同步定力；</li>
     *   <li>处理待同步定力（只在换装 / 登录 / 重生后的少数 tick 有内容，通常为空）；</li>
     *   <li>每 200 刻清理一次过期的热管理连击（&gt;40 刻）与护盾冷却（已到期）——不每 tick 扫全服。</li>
     * </ol>
     */
    @SubscribeEvent
    public static void onServerTick(ServerTickEvent.Post event) {
        MinecraftServer server = event.getServer();
        if (lastServer != server) {
            THERMAL_CHAIN.clear();
            SHIELD_READY_AT.clear();
            PENDING_STEADFAST.clear();
            lastServer = server;
            for (ServerPlayer player : server.getPlayerList().getPlayers()) {
                PENDING_STEADFAST.add(player.getUUID());
            }
        }
        long now = server.getTickCount();
        if (!PENDING_STEADFAST.isEmpty()) {
            List<UUID> pending = new ArrayList<>(PENDING_STEADFAST);
            PENDING_STEADFAST.clear();
            for (UUID id : pending) {
                ServerPlayer player = server.getPlayerList().getPlayer(id);
                if (player != null && !player.hasDisconnected()) {
                    syncSteadfast(player);
                }
            }
        }
        if (now % 200L == 0L) {
            if (!THERMAL_CHAIN.isEmpty()) {
                var iterator = THERMAL_CHAIN.entrySet().iterator();
                while (iterator.hasNext()) {
                    var entry = iterator.next();
                    if (now - entry.getValue().lastBreakTick() > THERMAL_RESET_TICKS) {
                        iterator.remove();
                        ServerPlayer player = server.getPlayerList().getPlayer(entry.getKey());
                        if (player != null) {
                            AttributeInstance efficiency = player.getAttribute(Attributes.MINING_EFFICIENCY);
                            if (efficiency != null) {
                                efficiency.removeModifier(MINING_SPEED_MODIFIER_ID);
                            }
                        }
                    }
                }
            }
            SHIELD_READY_AT.entrySet().removeIf(entry -> entry.getValue() <= now);
        }
    }
}

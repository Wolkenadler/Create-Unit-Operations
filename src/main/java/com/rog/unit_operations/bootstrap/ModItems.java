/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.fluid.ModFluids;
import com.rog.unit_operations.relic.BindingBookItem;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.tags.TagKey;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.BucketItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.material.Fluid;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.fluids.FluidStack;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

import java.util.List;

/**
 * 基岩合金的物品：<b>锭 · 四件护甲 · 人工鞘翅 · 集成式喷气背包 · 集成鞘翅与四件细节材料 · 五件工具</b>
 * （方块物品在 {@link ModBlocks}）。
 *
 * <p>🔴 主件（锭、四件护甲、集成式喷气背包、集成鞘翅、星锻镶边、星锻铆钉与五件工具 / 唐刀）都带
 * {@code fireResistant()} —— 它是下界合金之上的材料，掉进岩浆不该烧掉
 * （原版下界合金的物品就是这条待遇）。
 * <p>🔸 <b>不防火</b>的三件：{@link #ARTIFICIAL_ELYTRA}（人工鞘翅，可独立穿戴的胸槽滑翔件）、
 * {@link #REINFORCED_GRIP}、{@link #LEATHER_WRAP}（普通合成材料，见各自条目）。
 * <p>🔸 集成式喷气背包 / 集成鞘翅都是基岩合金胸甲配方的实体部件（不是独立护甲）；
 * 胸甲穿上后授予的创造式飞行见 {@link JetpackFlightEvents}，滑翔见 {@link BedrockAlloyArmorItem}。
 * <p>🔸 本类末尾另登记附魔书系统（旧世界遗产）的两件：{@link #RELIC_SCROLL}、{@link #BINDING_BOOK}
 * （不属于基岩合金；逻辑在 {@code com.rog.unit_operations.relic} 包）。
 *
 * <p>数值全部来自 {@link ModMaterials}（那里有一张与下界合金的逐项对照表）。
 */
public final class ModItems {

    private ModItems() {
    }

    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    /** 基岩合金锭 —— <b>材料的本体</b>，也是创造栏图标。 */
    public static final DeferredItem<Item> BEDROCK_ALLOY_INGOT =
            ITEMS.registerSimpleItem("bedrock_alloy_ingot",
                    new Item.Properties().fireResistant());

    // ── 护甲 ────────────────────────────────────────────────────────
    public static final DeferredItem<BedrockAlloyArmorItem> BEDROCK_ALLOY_HELMET =
            armor("bedrock_alloy_helmet", ArmorItem.Type.HELMET);
    public static final DeferredItem<BedrockAlloyArmorItem> BEDROCK_ALLOY_CHESTPLATE =
            armor("bedrock_alloy_chestplate", ArmorItem.Type.CHESTPLATE);
    public static final DeferredItem<BedrockAlloyArmorItem> BEDROCK_ALLOY_LEGGINGS =
            armor("bedrock_alloy_leggings", ArmorItem.Type.LEGGINGS);
    public static final DeferredItem<BedrockAlloyArmorItem> BEDROCK_ALLOY_BOOTS =
            armor("bedrock_alloy_boots", ArmorItem.Type.BOOTS);

    private static DeferredItem<BedrockAlloyArmorItem> armor(String name, ArmorItem.Type type) {
        return ITEMS.register(name, () -> new BedrockAlloyArmorItem(
                ModMaterials.BEDROCK_ALLOY_ARMOR,
                type,
                new Item.Properties()
                        .fireResistant()
                        .durability(type.getDurability(ModMaterials.ARMOR_DURABILITY))));
    }

    // ── 人工鞘翅（可穿戴的胸槽滑翔件，不是护甲）──────────────────────
    /**
     * <b>人工鞘翅</b>（{@code artificial_elytra}）—— R3 定稿的独立胸槽滑翔件。
     *
     * <p>🔴 不是基岩合金护甲：护甲值 0、不参与全套判定、<b>不防火</b>；耐久 600
     * （{@code durability(600)} 同时把堆叠设为 1）。滑翔时每 20 刻扣 1 点、剩 1 点不能飞，
     * 见 {@link ArtificialElytraItem}；铁砧修复材料是<b>碳-碳复合材料</b>
     * （{@link ModFabItems#CARBON_CARBON}），不是怪物掉落。
     */
    public static final DeferredItem<ArtificialElytraItem> ARTIFICIAL_ELYTRA =
            ITEMS.register("artificial_elytra", () -> new ArtificialElytraItem(
                    new Item.Properties().durability(600)));

    // ── 喷气背包部件 ────────────────────────────────────────────────
    /**
     * <b>集成式喷气背包</b>（{@code integrated_jetpack}）—— 终局部件，
     * 由 Create 动力合成器 5×5 装配，再作为第 4 种输入被锻进基岩合金胸甲。
     *
     * <p>🔴 不是独立护甲：不可穿戴、无耐久、无右键功能；堆叠 64、{@code fireResistant()}
     * （无状态，可物流、可批量装配）。胸前飞行能力（双击跳跃切换）只看胸甲本身，
     * 见 {@link JetpackFlightEvents}。
     */
    public static final DeferredItem<IntegratedJetpackItem> INTEGRATED_JETPACK =
            ITEMS.register("integrated_jetpack", () -> new IntegratedJetpackItem(
                    new Item.Properties().fireResistant()));

    // ── 集成鞘翅与四件细节材料（胸甲 / 装备配方的实体部件）────────────
    /**
     * <b>集成鞘翅</b>（{@code integrated_elytra}）—— 胸甲配方的实体部件（R3 定稿），
     * 由人工鞘翅 + 特种钢件×3 + 1μm 机器控制模块在动力合成器里装成。
     *
     * <p>🔴 不可穿戴：不占装备槽、无耐久、无右键、不提供滑翔；堆叠 64、{@code fireResistant()}。
     * 它被锻进基岩合金胸甲后，胸甲才获得滑翔能力（滑翔不扣胸甲耐久，见
     * {@link BedrockAlloyArmorItem#canElytraFly} / {@link BedrockAlloyArmorItem#elytraFlightTick}）。
     */
    public static final DeferredItem<IntegratedElytraItem> INTEGRATED_ELYTRA =
            ITEMS.register("integrated_elytra", () -> new IntegratedElytraItem(
                    new Item.Properties().fireResistant()));

    /** <b>强化握柄</b>（{@code reinforced_grip}）—— 工具主握柄的合成材料；普通物品、堆叠 64、不防火。 */
    public static final DeferredItem<Item> REINFORCED_GRIP =
            ITEMS.registerSimpleItem("reinforced_grip", new Item.Properties());

    /** <b>防滑缠带</b>（{@code leather_wrap}）—— 握把缠带 / 甲片接缝衬条的合成材料；普通物品、堆叠 64、不防火。 */
    public static final DeferredItem<Item> LEATHER_WRAP =
            ITEMS.registerSimpleItem("leather_wrap", new Item.Properties());

    /** <b>星锻镶边</b>（{@code alloy_trim}）—— 护甲 / 武器镶边的合成材料；普通物品、堆叠 64、防火。 */
    public static final DeferredItem<Item> ALLOY_TRIM =
            ITEMS.registerSimpleItem("alloy_trim", new Item.Properties().fireResistant());

    /** <b>星锻铆钉</b>（{@code star_rivet}）—— 铆钉 / 尖端 / 箍环的合成材料；普通物品、堆叠 64、防火。 */
    public static final DeferredItem<Item> STAR_RIVET =
            ITEMS.registerSimpleItem("star_rivet", new Item.Properties().fireResistant());

    // ── 工具 ────────────────────────────────────────────────────────
    // 🔴 武器伤害 / 攻速（用户 2026-10-03：「还是不够超模，尤其是武器伤害，剑和斧子」
    //    ＋「武器攻速也可以提高，尤其是剑和斧子」）。
    //    伤害 = 1（基础）+ 等级加成 **30** + 这件自己的加成；攻速 = 4 + 下面那个负数。
    //    🔴 **沿革（旧值 20 逐字留此，可核对、可回滚，不删）**：这一行原写
    //       「等级加成 **20**」，与 `ModMaterials.BEDROCK_ALLOY_TIER#getAttackDamageBonus()`
    //       的 `return 30.0F;` 以及本段下面的 `1+30+34`／`1+30+64` 对不上（同段自相矛盾）。
    //       20 → 30 的**变更日期不详**（代码早已是 30.0F），本次按代码更正为 30。
    //    🔴 用户 2026-10-03 三连改，最终口径是：
    //       「**攻速依旧要比原版强，伤害也要提高的，理论 dps 要破 150 以上**」
    //    ⇒ 两条约束同时满足，而且**两件之间仍要分得开**：
    //
    //    🔴 **最终口径**（用户 2026-10-03）：
    //       「**攻速基本不变，就是提一下伤害，伤害提高幅度大于攻速，攻速也可以适当提高**」
    //
    //    ⚠️ **基准是「上一版」，不是「原版」** —— 用户原话纠正：「**不是原版啊**」。
    //       我有一版把攻速从 3.6/2.4 拉回 2.0/1.2（那是在对齐原版），**方向反了**：
    //       本合金的攻速**本来就该比原版高一截**（那是它的一档强度），
    //       "基本不变"的意思**只是别再动它**，把杠杆全给伤害。
    //
    //    🔴 **当前值（2026-10-06 按代码重算）** —— 加成参数以 `Balance` 为准：
    //      剑  1+30+50 = **81** 伤害 / 4-0.3 = **3.7 次每秒** ⇒ **标称 DPS = 299.7**
    //      斧  1+30+89 = **120** 伤害 / 4-1.5 = **2.5 次每秒** ⇒ **标称 DPS = 300.0**
    //
    //    🔴 **沿革（旧句子逐字留此，可核对、可回滚，不删）** —— 更正前本段写的是：
    //      「剑  1+30+34 = **65** 伤害 / 4-0.3 = **3.7 次每秒** ⇒ **DPS = 240.5**
    //       斧  1+30+64 = **95** 伤害 / 4-1.5 = **2.5 次每秒** ⇒ **DPS = 237.5**
    //       相对上一版（58/3.6 与 85/2.4）：**伤害 +12%，攻速只 +2.8% / +4.2%**」
    //      ⇒ 那组 34/64 是**更早一轮**的"这件自己的加成"（`Balance` 里现为 50/89），
    //        这三行没跟上 —— 即 `comment-drift`：注释不在任何判据的射程内，只会漂。
    //      ⚠️ 那句「伤害 +12%」是「65/95 相对 58/85」的**旧一轮**比较，
    //        **不是当前值相对任何一版**；当前值相对那一版是 **+39.7% / +41.2%**
    //        （= 81/58 与 120/85）。🔸 结论不变：**伤害涨幅仍远大于攻速涨幅**
    //        （+40% vs +3~4%）—— 这正是用户"最终口径"要的那个比例。
    //
    //    ⚠️ 攻速属性默认值 4.0，这里那个负数就是"每击冷却"：
    //       剑 -0.3 ⇒ 1/3.7 = **0.27** 秒一记；斧 -1.5 ⇒ 1/2.5 = **0.40** 秒一记。
    //       🔴 沿革：旧句把斧写成「**0.63 秒一记**」—— 那是算错的（1/2.5 ≠ 0.63）。
    //       **别把它推到 0 或正数** —— 那会变成"无冷却连击"，而原版只对负数做冷却计算。
    //
    //    🔴 **DPS 必须分「标称」与「实战」** —— 实战受**无敌帧**封顶：
    //       有效攻速 = min(攻速, 2)/秒 ⇒ 攻速 >2 的武器，实战 DPS 只有标称的一半
    //       （`LivingEntity.hurt` 的 `invulnerableTime > 10` 判据，1.21.1 的豁免标签是空集；
    //        机制与出处见 memory `mc-attack-speed-ifame-cap.md`）。
    //       剑 3.7 > 2 ⇒ 标称 299.7 / 实战 ≈ 81×2 = **162**
    //       斧 2.5 > 2 ⇒ 标称 300.0 / 实战 ≈ 120×2 = **240**
    //       ⇒ 两件的**实战**都过用户那条「理论 dps 破 150」。
    //       ⚠️ 旧值 65 封顶后只有 ≈130（记忆标注 ±1 tick ⇒ ≈118~130）—— **旧口径实战不达标**。
    //
    // 🔴 用户 2026-10-06：「**再给所有的基岩合金工具的交互距离 +2**」。
    //    五件（剑 / 镐 / 斧 / 锹 / 锄）**两条都加**：方块交互距离 +2、「实体」交互距离 +2，
    //    都挂**主手**，都是 ADD_VALUE（**基准 +2**，不是"设成 2"）——
    //    方块 4.5→6.5、实体 3.0→5.0。攻击力 / 攻速**一个字没动**。
    //    ⚠️ 实现**不许**在本文件里再写 `new ItemAttributeModifiers(...)`：
    //       那个组件是**替换型**的，会把 createAttributes 算出来的攻击力 / 攻速整个冲掉。
    //       基准与追加都在 {@link BedrockAlloyToolAttributes}（本文件只引用它的工厂方法）。
    public static final DeferredItem<BedrockAlloySwordItem> BEDROCK_ALLOY_SWORD =
            ITEMS.register("bedrock_alloy_sword", () -> new BedrockAlloySwordItem(
                    ModMaterials.BEDROCK_ALLOY_TIER,
                    new Item.Properties().fireResistant()
                            .attributes(BedrockAlloyToolAttributes.sword())));

    // 基岩合金唐刀：用户 2026-12-30「就这版实装吧」（定稿 R9 贴图）；随后用户：
    // 「唐刀的数值呢，我想的是用一定攻速换取攻击力」⇒ 属性走 tangDao()：100 伤害 / 3.0 攻速
    // （基岩剑 81 / 3.7；每击 +19、攻速 −0.7，标称 DPS 299.7→300 持平），见 Balance 的唐刀两常量。
    // 与基岩合金剑共用 BedrockAlloySwordItem / DUR_SWORD=80000 / fireResistant / tier；
    // 重锻配方见 data/unit_operations/recipe/craft_bedrock_alloy_tang_dao.json
    // （基岩合金剑 + Create 金板 → 唐刀，不另立锻造台档位，也不进研究树）。剑标签仍走 #minecraft:swords。
    public static final DeferredItem<BedrockAlloySwordItem> BEDROCK_ALLOY_TANG_DAO =
            ITEMS.register("bedrock_alloy_tang_dao", () -> new BedrockAlloySwordItem(
                    ModMaterials.BEDROCK_ALLOY_TIER,
                    new Item.Properties().fireResistant()
                            .attributes(BedrockAlloyToolAttributes.tangDao())));

    public static final DeferredItem<BedrockAlloyPickaxeItem> BEDROCK_ALLOY_PICKAXE =
            ITEMS.register("bedrock_alloy_pickaxe", () -> new BedrockAlloyPickaxeItem(
                    ModMaterials.BEDROCK_ALLOY_TIER,
                    new Item.Properties().fireResistant()
                            .attributes(BedrockAlloyToolAttributes.pickaxe())));

    public static final DeferredItem<BedrockAlloyAxeItem> BEDROCK_ALLOY_AXE =
            ITEMS.register("bedrock_alloy_axe", () -> new BedrockAlloyAxeItem(
                    ModMaterials.BEDROCK_ALLOY_TIER,
                    new Item.Properties().fireResistant()
                            .attributes(BedrockAlloyToolAttributes.axe())));

    public static final DeferredItem<BedrockAlloyShovelItem> BEDROCK_ALLOY_SHOVEL =
            ITEMS.register("bedrock_alloy_shovel", () -> new BedrockAlloyShovelItem(
                    ModMaterials.BEDROCK_ALLOY_TIER,
                    new Item.Properties().fireResistant()
                            .attributes(BedrockAlloyToolAttributes.shovel())));

    public static final DeferredItem<BedrockAlloyHoeItem> BEDROCK_ALLOY_HOE =
            ITEMS.register("bedrock_alloy_hoe", () -> new BedrockAlloyHoeItem(
                    ModMaterials.BEDROCK_ALLOY_TIER,
                    new Item.Properties().fireResistant()
                            .attributes(BedrockAlloyToolAttributes.hoe())));

    // ══════════════════════════════════════════════════════════════════════
    //  机床的刀具 / 零件 / 耗材（2026-10-03 功能层移植）
    // ══════════════════════════════════════════════════════════════════════
    //
    // 🔴 本轮只登记**资源已经存在**的那些件（models/item + textures/item + lang 三处都在）。
    //    旧工程另有 tap / cast_iron_billet / guide_rail / servo_drive / control_panel
    //    五件，本工程的资源树里**没有**它们 ⇒ 本轮不登记（登记了会变成缺贴图的物品）。
    //    完整的资源清单见交付报告。

    /**
     * <b>造一把「带耐久的刀」</b> —— 五把刀共用。
     *
     * <p>🔴 耐久值只有一处真相（{@link MachineWear#TOOL_DURABILITY}）：各写一遍的话，
     * 将来调耐久就有多处要同步改，而漏掉一处没有任何检查会红。
     * <p>⚠️ {@code Item.Properties#durability} 内部同时把堆叠上限设成 1（原版行为）。
     *
     * @param props 注册器给的默认属性
     * @return 一把带耐久的刀
     */
    /**
     * 刀类物品的耐久上限（旧 {@code MachineWear#TOOL_DURABILITY} 随旧 3×2×2 机床退役后搬到这里）。
     * <p>🔴 2026-12-28：机床刀头重新启用 —— 1 个刀头 1000 点：用冷却液每刀 −1（1000 次），
     * 用水每刀 −20（50 次）。与 {@code MachiningBalance.TOOL_DURABILITY} 同值（自测钉住）。
     */
    public static final int TOOL_DURABILITY = 1_000;

    private static Item tool(Item.Properties props) {
        return new Item(props.durability(TOOL_DURABILITY));
    }

    /** <b>钻头</b>（{@code drill_bit}）—— 开出「钻」这道工法。 */
    public static final DeferredItem<Item> DRILL_BIT =
            ITEMS.registerItem("drill_bit", ModItems::tool);

    /** <b>铣刀</b>（{@code milling_cutter}）—— 开出「铣」这道工法。 */
    public static final DeferredItem<Item> MILLING_CUTTER =
            ITEMS.registerItem("milling_cutter", ModItems::tool);

    /** <b>折弯模</b>（{@code bending_die}）—— 开出「折」这道工法。 */
    public static final DeferredItem<Item> BENDING_DIE =
            ITEMS.registerItem("bending_die", ModItems::tool);

    /** <b>磨轮</b>（{@code grinding_wheel}）—— 开出「磨」这道工法。 */
    public static final DeferredItem<Item> GRINDING_WHEEL =
            ITEMS.registerItem("grinding_wheel", ModItems::tool);

    /** <b>车刀</b>（{@code turning_tool}）—— 开出「车」这道工法（六把里唯一能做回转体的）。 */
    public static final DeferredItem<Item> TURNING_TOOL =
            ITEMS.registerItem("turning_tool", ModItems::tool);

    /**
     * <b>丝锥</b>（{@code tap}）—— 开出「<b>攻</b>」这道工法（攻丝：在已有的孔里攻出内螺纹）。
     *
     * <p>🔸 本轮从旧工程（craftmethod）补迁的<b>第 6 把刀</b>。中文名逐字照旧工程
     * {@code item.craftmethod.tap = 丝锥}；旧工程 javadoc 写明它「开出「攻」这道工法」，
     * 这里照该口径写。
     * <p>🔴 贴图 {@code textures/item/tap.png} 与模型 {@code models/item/tap.json}
     * <b>两边都迁了</b> —— 只搬 PNG 不搬模型正是旧工程那次「紫黑格、日志零报错」事故。
     * <p>现实原型：机用丝锥。先在工件上钻一个底孔，再把丝锥拧进去攻出内螺纹 ——
     * 这一点在链上会自然表达成「攻丝配方的原料本身是钻过孔的件」（配方本轮不写）。
     */
    public static final DeferredItem<Item> TAP =
            ITEMS.registerItem("tap", ModItems::tool);

    // ── 机床零件（3 件）───────────────────────────────────────────────────
    // 🔸 2026-12-31 用户：“旧机床的那4个东西都删掉吧”→“不止四个，就是旧机床的孤品都删掉”。
    //    删除旧机床遗留且已无有效用途的 5 件：machine_bed / machine_column / work_table /
    //    spindle_headstock / ball_screw（ball_screw 只被 lathe_ball_screw 产出、只被
    //    mill_work_table 消耗，删 work_table 后彻底孤品）。保留下面 3 件：spindle_blank、
    //    spindle_unit（车床链 → 卧式铣床中控台 craft_machine_console_machine_tool 仍用）、
    //    machine_base_assembly（23 个中控台仍用）。

    /** <b>主轴坯</b>（{@code spindle_blank}）。 */
    public static final DeferredItem<Item> SPINDLE_BLANK =
            ITEMS.registerItem("spindle_blank", Item::new);

    /** <b>主轴</b>（{@code spindle_unit}）。 */
    public static final DeferredItem<Item> SPINDLE_UNIT =
            ITEMS.registerItem("spindle_unit", Item::new);

    /** <b>基础总成</b>（{@code machine_base_assembly}）。 */
    public static final DeferredItem<Item> MACHINE_BASE_ASSEMBLY =
            ITEMS.registerItem("machine_base_assembly", Item::new);

    /**
     * <b>桶装冷却液</b>（{@code coolant_bucket}）—— 一只装满 {@code unit_operations:coolant}
     * 的原版口径桶（{@link BucketItem}）。
     *
     * <p>用 {@link BucketItem} 而不是自建子类：一桶 = 1000 mB = 一个源方块（与水桶同形）、
     * 能真的倒在地上、自带「倒空留空桶」。
     * <p>🔴 {@code ModFluids.COOLANT.get()} 在 lambda 里求值（注册期 RegisterEvent），
     * 那时流体的注册早已完成 ⇒ 安全。
     */
    public static final DeferredItem<Item> COOLANT_BUCKET =
            ITEMS.registerItem("coolant_bucket", props -> new BucketItem(
                    ModFluids.COOLANT.get(),
                    props.craftRemainder(Items.BUCKET).stacksTo(1)));

    /**
     * <b>硫酸铜溶液桶</b>（{@code copper_sulfate_bucket}）—— 电解池的电解液容器，
     * 让玩家能<b>手动把电解液灌进池子</b>（没有它就无法实机测试电解）。
     *
     * <p>🔴 <b>逐条照 {@link #COOLANT_BUCKET} 的做法</b>：
     * Java 侧同样用原版 {@link BucketItem}（一桶 = 1000 mB = 一个源方块、
     * 能倒在地上、倒空留空桶）；模型侧同样用 NeoForge 原生的
     * {@code neoforge:fluid_container} loader、{@code base} 直接引用
     * {@code minecraft:item/bucket}（贴图见
     * {@code models/item/copper_sulfate_bucket.json}）。
     * <p>🔴 另有一处<b>必须配套</b>：{@code ModFluids.propsCOPPER_SULFATE()} 里要
     * 加 {@code .bucket(本件)}，否则 {@link BucketItem}「空桶右键取液 / 倒液」这条路
     * 找不到流体对应的桶，桶会变成摆设。两处是同一个功能的两半。
     */
    public static final DeferredItem<Item> COPPER_SULFATE_BUCKET =
            ITEMS.registerItem("copper_sulfate_bucket", props -> new BucketItem(
                    ModFluids.COPPER_SULFATE.get(),
                    props.craftRemainder(Items.BUCKET).stacksTo(1)));

    /**
     * <b>氯化钠溶液桶</b>（{@code sodium_chloride_solution_bucket}）—— 氯碱的进料容器，
     * 逐字照 {@link #COPPER_SULFATE_BUCKET} 的做法（原版 {@link BucketItem}，
     * 一桶 = 1000 mB = 一个源方块，倒空留空桶）。
     *
     * <p>🔴 两处必须配套：{@code ModFluids.propsSODIUM_CHLORIDE_SOLUTION()} 里加了
     * {@code .bucket(本件)}；模型侧是
     * {@code models/item/sodium_chloride_solution_bucket.json}
     * （NeoForge 原生 {@code neoforge:fluid_container} loader）。
     *
     * <p>🔸 2026-10-03 用户定：<b>气体不做桶</b> —— 氯气 / 氢气仍是流体（有用例、有流体方块），
     * 但<b>不再注册桶物品</b>。此前那两只 {@code chlorine_bucket} / {@code hydrogen_bucket}
     * 已整条撤除（注册 / 模型 / lang / 创造栏 / 自测表一处不留）。
     * 本件是氯碱线唯一保留的桶（液体，桶是正常的）。
     */
    public static final DeferredItem<Item> SODIUM_CHLORIDE_SOLUTION_BUCKET =
            ITEMS.registerItem("sodium_chloride_solution_bucket", props -> new BucketItem(
                    ModFluids.SODIUM_CHLORIDE_SOLUTION.get(),
                    props.craftRemainder(Items.BUCKET).stacksTo(1)));

    /**
     * <b>氢氧化钠溶液桶</b>（{@code sodium_hydroxide_solution_bucket}）—— 氯碱的溶液产物容器，
     * 逐字照 {@link #SODIUM_CHLORIDE_SOLUTION_BUCKET} 的做法（原版 {@link BucketItem}，
     * 一桶 = 1000 mB = 一个源方块，倒空留空桶）。
     *
     * <p>🔴 两处必须配套：{@code ModFluids.propsSODIUM_HYDROXIDE_SOLUTION()} 里加了
     * {@code .bucket(本件)}；模型侧是
     * {@code models/item/sodium_hydroxide_solution_bucket.json}
     * （NeoForge 原生 {@code neoforge:fluid_container} loader）。
     * <p>🔸 用户明确：溶液一律用化学名，不许叫「烧碱 / 苛性钠」。
     */
    public static final DeferredItem<Item> SODIUM_HYDROXIDE_SOLUTION_BUCKET =
            ITEMS.registerItem("sodium_hydroxide_solution_bucket", props -> new BucketItem(
                    ModFluids.SODIUM_HYDROXIDE_SOLUTION.get(),
                    props.craftRemainder(Items.BUCKET).stacksTo(1)));

    // ── 2026-11-22 · 30-A 化学桥：三种酸桶 ────────────────────────────────
    // 🔴 逐字照上面的溶液桶（原版 BucketItem，一桶 = 1000 mB = 一个源方块，
    //    倒空留空桶）。三处必须配套：① ModFluids.propsX() 里 .bucket(本件)；
    //    ② models/item/<id>_bucket.json（neoforge:fluid_container）；
    //    ③ lang 的 item.unit_operations.<id>_bucket。

    /** <b>硫酸桶</b>（{@code sulfuric_acid_bucket}）—— H₂SO₄，制 HF / 磷酸 / 硼酸的原料。 */
    public static final DeferredItem<Item> SULFURIC_ACID_BUCKET =
            ITEMS.registerItem("sulfuric_acid_bucket", props -> new BucketItem(
                    ModFluids.SULFURIC_ACID.get(),
                    props.craftRemainder(Items.BUCKET).stacksTo(1)));

    /** <b>氢氟酸桶</b>（{@code hydrofluoric_acid_bucket}）—— HF，硅片湿法清洗用。 */
    public static final DeferredItem<Item> HYDROFLUORIC_ACID_BUCKET =
            ITEMS.registerItem("hydrofluoric_acid_bucket", props -> new BucketItem(
                    ModFluids.HYDROFLUORIC_ACID.get(),
                    props.craftRemainder(Items.BUCKET).stacksTo(1)));

    /** <b>磷酸桶</b>（{@code phosphoric_acid_bucket}）—— H₃PO₄，磷矿 + 硫酸的产物。 */
    public static final DeferredItem<Item> PHOSPHORIC_ACID_BUCKET =
            ITEMS.registerItem("phosphoric_acid_bucket", props -> new BucketItem(
                    ModFluids.PHOSPHORIC_ACID.get(),
                    props.craftRemainder(Items.BUCKET).stacksTo(1)));

    /**
     * <b>硝酸桶</b>（{@code nitric_acid_bucket}，2026-12-26 气体线第二批）—— HNO₃，
     * NO₂ + 水吸收产物（硝酸化学氧化洁净硅片用）。
     * <p>🔴 逐字照上面的酸桶（原版 {@link BucketItem}，一桶 = 1000 mB = 一个源方块，
     * 倒空留空桶）。三处必须配套：① {@code ModFluids.propsNITRIC_ACID()} 里
     * {@code .bucket(本件)}；② {@code models/item/nitric_acid_bucket.json}
     * （{@code neoforge:fluid_container}）；③ lang 的
     * {@code item.unit_operations.nitric_acid_bucket}。
     */
    public static final DeferredItem<Item> NITRIC_ACID_BUCKET =
            ITEMS.registerItem("nitric_acid_bucket", props -> new BucketItem(
                    ModFluids.NITRIC_ACID.get(),
                    props.craftRemainder(Items.BUCKET).stacksTo(1)));

    // ── 2026-11-23 · 稀土 3a-1：压滤机两流体的桶 ─────────────────────────
    // 🔴 逐字照上面的酸桶 / 溶液桶（原版 BucketItem，一桶 = 1000 mB = 一个源方块，
    //    倒空留空桶）。三处必须配套：① ModFluids.propsRARE_EARTH_* 里 .bucket(本件)；
    //    ② models/item/<id>_bucket.json（neoforge:fluid_container + 原版铁桶）；
    //    ③ lang 的 item.unit_operations.<id>_bucket。

    /** <b>稀土浸出液桶</b>（{@code rare_earth_leachate_bucket}）—— 压滤机进料的手动容器。 */
    public static final DeferredItem<Item> RARE_EARTH_LEACHATE_BUCKET =
            ITEMS.registerItem("rare_earth_leachate_bucket", props -> new BucketItem(
                    ModFluids.RARE_EARTH_LEACHATE.get(),
                    props.craftRemainder(Items.BUCKET).stacksTo(1)));

    /** <b>稀土滤液桶</b>（{@code rare_earth_filtrate_bucket}）—— 压滤机产品的手动容器。 */
    public static final DeferredItem<Item> RARE_EARTH_FILTRATE_BUCKET =
            ITEMS.registerItem("rare_earth_filtrate_bucket", props -> new BucketItem(
                    ModFluids.RARE_EARTH_FILTRATE.get(),
                    props.craftRemainder(Items.BUCKET).stacksTo(1)));

    /** <b>稀土净化液桶</b>（{@code rare_earth_purified_bucket}）—— 3a-2 净化液的手动容器。 */
    public static final DeferredItem<Item> RARE_EARTH_PURIFIED_BUCKET =
            ITEMS.registerItem("rare_earth_purified_bucket", props -> new BucketItem(
                    ModFluids.RARE_EARTH_PURIFIED.get(),
                    props.craftRemainder(Items.BUCKET).stacksTo(1)));

    /** <b>熔盐桶</b>（{@code molten_salt_bucket}）—— 3c-1 电解池电解液的手动容器。 */
    public static final DeferredItem<Item> MOLTEN_SALT_BUCKET =
            ITEMS.registerItem("molten_salt_bucket", props -> new BucketItem(
                    ModFluids.MOLTEN_SALT.get(),
                    props.craftRemainder(Items.BUCKET).stacksTo(1)));

    // ── 2026-11-22 · 30-A 化学桥：两种化学桥固体产物 ─────────────────────

    /** <b>石膏</b>（{@code gypsum}，CaSO₄）—— HF / 磷酸的副产。 */
    public static final DeferredItem<Item> GYPSUM =
            ITEMS.registerSimpleItem("gypsum", new Item.Properties());

    /** <b>硼酸</b>（{@code boric_acid}，H₃BO₃）—— 硼砂 + 硫酸的产物。 */
    public static final DeferredItem<Item> BORIC_ACID =
            ITEMS.registerSimpleItem("boric_acid", new Item.Properties());

    /**
     * <b>气瓶</b>（{@code gas_bottle}，2026-10-03，2026-10-03 当晚改判为「一个物品两态」）
     * —— 「气体的桶」：手持、可灌可排，装同一份 1000 mB 的气，插进分气池把气放进管网；
     * <b>同时能直接放到地上</b>，落地就是 {@code gas_bottle_block}（内容一起带过去）。
     *
     * <h2>🔴 「一个物品两态」（用户 2026-10-03 拍板方案 B）</h2>
     * 用户原话「**掉回便携气瓶物品**」+ 随后拍板「**方案 B：统一成一个物品两态**」。
     * 记忆里那条口径本来写的就是「气瓶 `gas_bottle`（**物品 + 方块两态**，1000 mB）」
     * —— 之前被实现成<b>两个注册项</b>（{@code gas_bottle} + {@code gas_bottle_block}），
     * 那是<b>注册面约束下的实现产物</b>。现在收回原意：<b>便携瓶自己就能放置</b>，
     * 方块物品 {@code ModGasBottleBlock.BOTTLE_BLOCK_ITEM} <b>退场</b>。
     * 🔸 沿革：本物品原先注册成普通 {@link Item}（{@code new Item(props.stacksTo(1))}）
     * —— 那时候它<b>放不下去</b>；现在改成 {@link BlockItem} 子类。
     *
     * <h2>🔴 内容怎么跟着走（一行转换代码都没有）</h2>
     * 放置走原版 {@link BlockItem#place} 那条链：
     * {@code updateBlockEntityComponents} → {@code BlockEntity#applyComponentsFromItemStack}
     * → {@code BlockEntity#applyImplicitComponents}，而
     * {@code GasBottleBlockEntity#applyImplicitComponents} 读的正是
     * {@link ModDataComponents#FLUID_CONTENT} —— 与气瓶流体能力
     * （{@code GasBottleFluidHandler}）读写的<b>同一个键</b>。
     * ⇒ 「放下去气还在、拆下来气还在」是**组件桥**的自然结果，不是另写的转换。
     * ⇒ 于是「放置 → 拆掉」是<b>无损循环</b>（同一瓶气，不多不少）。
     *
     * <h2>🔴 不是 {@link BucketItem}</h2>
     * 桶右键会把流体倒成源方块，而用户定过「气体<b>别做桶</b>」—— 气要进管网，
     * 不该倒在地上。气瓶的存取走
     * {@link com.rog.unit_operations.fluid.GasBottleFluidHandler}（容量
     * {@link com.rog.unit_operations.fluid.GasBottleFluidHandler#CAPACITY} = 1000 mB）。
     * <p>🔴 <b>2026-10-06（P8）：不再登记 {@code Capabilities.FluidHandler.ITEM}</b>
     * —— 挂着它就会被 Create 的 JEI「分液」页收走（用户报障 #3「气瓶为啥归到分液池了」）；
     * 现在只有<b>一个直接入口</b>，见
     * {@link com.rog.unit_operations.fluid.GasBottleFluidHandler#of(ItemStack)}。
     * <p>🔴 <b>一个 id 装多种气</b>：装的是氯气还是氢气由物品栈的内容
     * （{@code ModDataComponents.FLUID_CONTENT}）决定，不是两个物品 id。
     * <p>🔴 2026-10-03：外观已按用户拍板换成<b>候选外观 b2</b>（护笼气瓶）——
     * {@code models/item/gas_bottle.json} 改指 {@code textures/item/gas_bottle_b2*.png}。
     * （P8 之前这里写着「能力一个字未动」；P8 把 {@code FluidHandler.ITEM} 那条撤了，
     * 已随上面那段一并订正。）
     * <p>🔸 <b>空瓶也能放置</b>（它就是一个 {@code BlockItem}，没有「必须有气才让放」这种额外规则）。
     */
    public static final DeferredItem<Item> GAS_BOTTLE =
            ITEMS.registerItem("gas_bottle", props -> new GasBottleItem(props.stacksTo(1)));

    /**
     * <b>气瓶物品类</b>（{@code gas_bottle}）—— 2026-12-27 第 5 期起是普通 {@link Item}
     * （方块形态 {@code gas_bottle_block} 已退役）。
     *
     * <p>🔴 显示名钉在 {@code item.unit_operations.gas_bottle}（「气瓶」）；
     * 覆写 {@link #getName(ItemStack)} 按栈上的 {@link ModDataComponents#FLUID_CONTENT}
     * 组件拼出「气瓶（氯气）」/「气瓶（氯气+氢气）」。
     */
    public static final class GasBottleItem extends Item {

        /**
         * @param props 物品属性（{@code stacksTo(1)} —— 与流体容器口径一致）
         */
        GasBottleItem(Item.Properties props) {
            super(props);
        }

        /** 显示名钉在<b>物品</b>那一套键上。 */
        @Override
        public String getDescriptionId() {
            return "item.unit_operations.gas_bottle";
        }

        /**
         * <b>装了气的气瓶显示「气瓶（氯气）」。</b>数据只读那一个组件
         * （{@link ModDataComponents#FLUID_CONTENT}）；混合气按成分里的气名排序后拼接。
         */
        @Override
        public Component getName(ItemStack stack) {
            net.neoforged.neoforge.fluids.SimpleFluidContent content =
                    stack.get(ModDataComponents.FLUID_CONTENT.get());
            if (content == null || content.isEmpty()) {
                return super.getName(stack);   // 空瓶 = 「气瓶」
            }
            FluidStack shown = content.copy();
            ModFluids.GasComposition composition = ModFluids.compositionOf(shown);
            if (composition.isEmpty()) {
                return Component.translatable("item.unit_operations.gas_bottle.filled",
                        shown.getHoverName());
            }
            java.util.List<ResourceLocation> ids = new java.util.ArrayList<>(composition.gases());
            java.util.Collections.sort(ids);
            MutableComponent list = Component.empty();
            boolean first = true;
            for (ResourceLocation id : ids) {
                Fluid gas = BuiltInRegistries.FLUID.get(id);
                if (gas == null) {
                    continue;
                }
                if (!first) {
                    list.append(Component.literal("+"));
                }
                list.append(new FluidStack(gas, 1).getHoverName());
                first = false;
            }
            return Component.translatable("item.unit_operations.gas_bottle.filled_mixed", list);
        }
    }

    /**
     * <b>本模组全部 3 件机床零件</b>（不含机床本体、五把刀、耗材）—— 视图，不参与注册。
     *
     * <p>🔸 2026-12-31 旧机床孤品清理：原 8 件 → 现 3 件。已删除
     * {@code machine_bed / machine_column / work_table / spindle_headstock / ball_screw}；
     * 保留 {@code spindle_blank / spindle_unit / machine_base_assembly}。创造栏
     * {@code machine.parts} 分区直接吃本列表，会自动少 5 条（由自测同步页计数）。
     */
    public static final List<DeferredItem<Item>> MACHINE_PARTS = List.of(
            SPINDLE_BLANK,
            SPINDLE_UNIT,
            MACHINE_BASE_ASSEMBLY);

    /**
     * 🔴 <b>「哪些算刀」的扩展点：物品标签 {@code #unit_operations:tools}</b>。
     * <p>权威是 {@link #isTool} 里硬编码的五把；标签是数据包的扩展点。
     */
    public static final TagKey<Item> TOOLS_TAG =
            TagKey.create(Registries.ITEM,
                    ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "tools"));

    /**
     * <b>这一叠是不是本模组的刀</b> —— 「右键手里这把该进刀架还是该进原料槽」的唯一判据。
     *
     * <p>两条路都走：① 硬编码的五把（权威、离线可验、不依赖任何运行期同步）；
     * ② {@link #TOOLS_TAG} 扩展点（数据包加一条，那把刀就能进刀架）。
     * <p>⚠️ {@code DeferredItem#get()} 只能在注册表建好之后调 —— 收在这里，时机只有一处要审。
     *
     * @param stack 手里（或某一格）那一叠
     * @return 是不是本模组的刀
     */
    public static boolean isTool(ItemStack stack) {
        if (stack.isEmpty()) {
            return false;
        }
        return stack.is(DRILL_BIT.get())
                || stack.is(MILLING_CUTTER.get())
                || stack.is(BENDING_DIE.get())
                || stack.is(TAP.get())            // 🔸 2026-10-03 补迁的第 6 把刀（唯一一处改动 isTool）
                || stack.is(GRINDING_WHEEL.get())
                || stack.is(TURNING_TOOL.get())
                || stack.is(TOOLS_TAG);
    }

    // ══════════════════════════════════════════════════════════════════════
    //  附魔书系统 · 旧世界遗产（残卷 / 装订书，2026-12-31）
    // ══════════════════════════════════════════════════════════════════════

    /**
     * <b>残卷</b>（{@code relic_scroll}）—— 旧世界遗留的残页，附魔书系统的基础原料，
     * <b>普通物品、堆叠 64</b>（模型用原版纸 {@code minecraft:item/paper}，不新增 PNG）。
     *
     * <p>来源（均不靠研究门禁）：遗迹箱子（高危 12% / 普通 8%，见 {@code RelicScrollLootModifier}）、
     * Boss 掉落（首杀 ×2；重复 1 张必掉 + 50% 额外 1 张，见 {@code RelicDrops}）、
     * Create 序列装配仪式 {@code ritual_scroll}；也可由动力锯拆本模组附魔书回收 1 张。
     * 消耗：五条装订配方的基础输入（每次尝试 1 张，失败不返、无保底）。
     */
    public static final DeferredItem<Item> RELIC_SCROLL =
            ITEMS.registerSimpleItem("relic_scroll", new Item.Properties());

    /**
     * <b>装订书（未开封）</b>（{@code binding_book}）—— 五条 {@code bind_scroll_*} 动力合成配方
     * 的产物，<b>堆叠 1</b>（{@link BindingBookItem}；模型用原版书 {@code minecraft:item/book}）。
     *
     * <p>🔴 动力合成的实际结果由服务端 Mixin（{@code MechanicalCrafterMixin}）抽卡决定：
     * 成功才是本物品并带 {@code binding_tier}（0–4）；失败是 {@code minecraft:book}（普通书）。
     * 之后经原版锻造台写 {@code binding_orientation}（combat / tools / other），
     * 右键开封才是 100% 成书（详见 {@link BindingBookItem}）。
     */
    public static final DeferredItem<BindingBookItem> BINDING_BOOK =
            ITEMS.register("binding_book", () -> new BindingBookItem(
                    new Item.Properties().stacksTo(1)));

    // ══════════════════════════════════════════════════════════════════════
    //  工法手册（2026-10-03）
    // ══════════════════════════════════════════════════════════════════════

    /**
     * 🔴 <b>「右键打开书」那一句住在 {@code client/}，这里是 common 侧唯一的接口。</b>
     *
     * <p>道具类**不许** import {@code net.minecraft.client.*}（本工程纪律：客户端类只许
     * 住在 {@code client/}，与 {@code build.gradle} 对 {@code mezz.jei.*} 是同一条）。
     * 所以开界面那一句由 {@code client/ClientSetup} 在客户端就绪时装进来；
     * <b>缺省是空实现</b> —— 专服上永远跑的是它，右键一声不响，也绝不会去解析任何客户端类。
     *
     * <p>⚠️ 为什么触发点是 {@code Item#use}/{@code Item#useOn} 而不是事件：
     * 核过反编译的 {@code MultiPlayerGameMode}（客户端那半）——
     * {@code useItem} 第 396 行调 {@code itemstack.use(...)}、{@code performUseItemOn}
     * 第 361/364 行调 {@code itemstack.useOn(...)}，<b>两个都在客户端被调用</b>，
     * 且 {@code useOn} 那条路径覆盖"对着方块右键"（那一路**不**触发
     * {@code PlayerInteractEvent.RightClickItem}，只触发 {@code RightClickBlock}）。
     * ⇒ 覆写这两个方法就同时盖住"对空 / 对方块"，不必再挂两个事件。
     */
    public static Runnable OPEN_MANUAL = () -> {
    };

    /**
     * <b>工法手册</b>（{@code manual}）—— 本模组的教程书。
     *
     * <p>🔴 <b>本轮只做框架</b>：右键打开主页（四个入口：矿物 / 机制 / 模组简介 / 机器搭建），
     * 点进去是空白占位页，内容下一轮才填。界面见
     * {@code client/ManualScreen}（客户端专属类）。
     * <p>底图走本工程自己的 C 版「技术规格书」：暖炭深封面 + 黄铜压边 + 安全红标记，
     * 物品贴图 {@code textures/item/manual.png} 与界面底图
     * {@code textures/gui/manual_home.png} / {@code manual_page.png} 同族。
     */
    public static final DeferredItem<Item> MANUAL = ITEMS.registerItem("manual", props -> new Item(props) {
        @Override
        public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
            ItemStack stack = player.getItemInHand(hand);
            if (level.isClientSide()) {
                OPEN_MANUAL.run();
            }
            return InteractionResultHolder.sidedSuccess(stack, level.isClientSide());
        }

        @Override
        public InteractionResult useOn(UseOnContext context) {
            if (context.getLevel().isClientSide()) {
                OPEN_MANUAL.run();
            }
            return InteractionResult.sidedSuccess(context.getLevel().isClientSide());
        }
    });

    public static void register(IEventBus bus) {
        ITEMS.register(bus);
    }
}

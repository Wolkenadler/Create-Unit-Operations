/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.LithographyBalance;
import com.rog.unit_operations.block.LithographyProcess;

import net.minecraft.tags.TagKey;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceLocation;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

import java.util.ArrayList;
import java.util.List;

/**
 * <b>光刻制程物品族</b>（2026-10-03 新增）—— 一个自包含的 {@link DeferredRegister.Items}：
 * <ul>
 *   <li><b>4 张掩模版</b>（{@code reticle_10um / …_6um / …_3um / …_1um}）——
 *       <b>循环件</b>（不做耐久、插着就一直用、不消耗）；</li>
 *   <li><b>4 种「已曝光的 Xμm 晶圆」</b>（{@code exposed_wafer_10um / …}）——
 *       曝光这一环的产物，交下一步「显影」；</li>
 *   <li><b>4 种「显影后的 Xμm 晶圆」</b>（{@code developed_wafer_10um / …}）——
 *       2026-11-21 芯片链：显影的产物，交下一步「刻蚀」；</li>
 *   <li><b>4 种「刻蚀后的 Xμm 晶圆」</b>（{@code etched_wafer_10um / …}）——
 *       刻蚀的产物，交下一步「封装」；</li>
 *   <li><b>4 种「Xμm 芯片」</b>（{@code chip_10um / …}）—— 芯片链的终点，
 *       科技树准入证；<b>带耐久</b>（{@link LithographyBalance#CHIP_DURABILITY}）；</li>
 *   <li><b>1 件涂胶晶圆</b>（{@code coated_wafer}）—— 曝光的<b>输入</b>，四档共用一件。</li>
 * </ul>
 *
 * <h2>🔴 id 全部取自纯类 {@link LithographyProcess}（不在这里重抄一遍）</h2>
 * 四个循环各注册一件，id 从 {@code LithographyProcess.reticleId/waferId} 现取 ——
 * 「某一档掩模版 id 与晶圆 id 对不上」这种抄写错误在结构上就不可能发生。
 * 自测第 45 / 46 组会按 {@code LithographyProcess} 的同一份表逐档钉死
 * （模型 / 贴图 / lang / 配方 JSON 四处的 id 一致）。
 *
 * <h2>🔴 掩模版「不做耐久」怎么落地</h2>
 * 就是 <b>普通 {@link Item} + 默认属性</b>：不加 {@code durability()}、不覆写
 * {@code isDamageable}。插在光刻机掩模版槽里只作条件、永不消耗（见
 * {@code LithographyExposureRecipe} 的类 javadoc 与 BE 的 {@code finishExposure}）。
 *
 * <h2>🔴 涂胶晶圆为什么是本轮新建的一件</h2>
 * 方案 {@code 思路-光刻机.md §4.1} 点名的输入 {@code coated_wafer}（「涂胶晶圆」）
 * 来自上游「涂胶」一环，而那一环的机器本工程<b>尚未实装</b> ⇒ 本工程里此前
 * <b>没有</b>任何晶圆类物品。没有输入，曝光配方就无从测起，故本轮把这一件
 * 一并建出来（见交付报告「顶回 / 新增」一节）。
 */
public final class ModLithoItems {

    private ModLithoItems() {
    }

    /** 物品注册器（自包含一份，与 ModItems / ModPoolItems / ModStructureItems 同口径）。 */
    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    /** 四张掩模版，下标 = 制程档位（0 = 10μm … 3 = 1μm），顺序同 {@link LithographyProcess}。 */
    public static final List<DeferredItem<Item>> RETICLES = new ArrayList<>();

    /** 四种已曝光晶圆，下标 = 制程档位，顺序同 {@link LithographyProcess}。 */
    public static final List<DeferredItem<Item>> EXPOSED_WAFERS = new ArrayList<>();

    /** 四种显影后的晶圆，下标 = 制程档位，顺序同 {@link LithographyProcess}（2026-11-21）。 */
    public static final List<DeferredItem<Item>> DEVELOPED_WAFERS = new ArrayList<>();

    /** 四种刻蚀后的晶圆，下标 = 制程档位，顺序同 {@link LithographyProcess}（2026-11-21）。 */
    public static final List<DeferredItem<Item>> ETCHED_WAFERS = new ArrayList<>();

    /** 四种芯片，下标 = 制程档位，顺序同 {@link LithographyProcess}（2026-11-21）。 */
    public static final List<DeferredItem<Item>> CHIPS = new ArrayList<>();

    static {
        for (int tier = 0; tier < LithographyProcess.TIER_COUNT; tier++) {
            // 掩模版：普通物品、无耐久（循环件）。
            RETICLES.add(ITEMS.registerSimpleItem(LithographyProcess.reticleId(tier), new Item.Properties()));
            // 已曝光晶圆：带层号显示（wafer_layer 组件写进物品名：· 第 N 层）。
            EXPOSED_WAFERS.add(ITEMS.register(LithographyProcess.waferId(tier),
                    () -> new LayerItem(new Item.Properties())));
            // 显影 / 刻蚀晶圆：同样带层号显示（中间产物，不消耗耐久）。
            DEVELOPED_WAFERS.add(ITEMS.register(
                    LithographyProcess.developedWaferId(tier),
                    () -> new LayerItem(new Item.Properties())));
            ETCHED_WAFERS.add(ITEMS.register(
                    LithographyProcess.etchedWaferId(tier),
                    () -> new LayerItem(new Item.Properties())));
            // 🔴 芯片：带耐久的「科技树准入证」——每块掩膜版消耗 1%（见 LithographyBalance）。
            CHIPS.add(ITEMS.registerSimpleItem(
                    LithographyProcess.chipId(tier),
                    new Item.Properties().durability(LithographyBalance.CHIP_DURABILITY)));
        }
    }

    /**
     * <b>涂胶晶圆</b>（{@code coated_wafer}）—— 曝光的输入，四档共用一件。
     * <p>决定制程的是<b>掩模版</b>，不是涂胶这道工序本身 ⇒ 涂胶晶圆不分档。
     * <p>🔸 2026-11-21：改用 {@link TieredItem} —— 它既能按需显示 {@code tech_tier}
     * （第 2 层起），也能显示写入的 {@code wafer_layer}（{@code · 第 N 层}）。
     */
    public static final DeferredItem<Item> COATED_WAFER =
            ITEMS.register(LithographyProcess.COATED_WAFER,
                    () -> new TieredItem(new Item.Properties()));

    // ── 上游三件（2026-11-21 芯片链闭环）──────────────────────────────────

    /** 多晶硅锭（石英 + 碳还原）。 */
    public static final DeferredItem<Item> SILICON_INGOT =
            ITEMS.registerSimpleItem(LithographyProcess.SILICON_INGOT, new Item.Properties());

    /** 裸硅片（机械锯切片）。 */
    public static final DeferredItem<Item> SILICON_WAFER =
            ITEMS.registerSimpleItem(LithographyProcess.SILICON_WAFER, new Item.Properties());

    /** 光刻胶（涂胶工位耗材；占位实现）。 */
    public static final DeferredItem<Item> PHOTORESIST =
            ITEMS.registerSimpleItem(LithographyProcess.PHOTORESIST, new Item.Properties());

    /** 掩模基板（直写工位的输入）。 */
    public static final DeferredItem<Item> MASK_BLANK =
            ITEMS.registerSimpleItem(LithographyProcess.MASK_BLANK, new Item.Properties());

    // ── 后道封装组件（新链自己的部件；贴图借老库）──────────────────────────
    public static final DeferredItem<Item> LEAD_FRAME =
            ITEMS.registerSimpleItem(LithographyProcess.LEAD_FRAME, new Item.Properties());
    public static final DeferredItem<Item> BOND_WIRE =
            ITEMS.registerSimpleItem(LithographyProcess.BOND_WIRE, new Item.Properties());
    public static final DeferredItem<Item> DIE_ATTACH =
            ITEMS.registerSimpleItem(LithographyProcess.DIE_ATTACH, new Item.Properties());

    /**
     * 🔴 <b>「哪些算掩模版」的扩展点：物品标签 {@code #unit_operations:reticles}</b>。
     * <p>权威是 {@link #isReticle} 里硬编码的四张；标签留给数据包扩展。
     */
    public static final TagKey<Item> RETICLES_TAG =
            TagKey.create(Registries.ITEM,
                    ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, "reticles"));

    /**
     * <b>这一叠是不是掩模版</b> —— 「右键该进掩模版槽还是晶圆槽」的唯一判据。
     *
     * <p>两条路都走：① 硬编码的四张（权威、离线可验、不依赖运行期同步）；
     * ② {@link #RETICLES_TAG} 扩展点。
     *
     * @param stack 手里（或某一格）那一叠
     * @return 是不是掩模版
     */
    public static boolean isReticle(ItemStack stack) {
        if (stack.isEmpty()) {
            return false;
        }
        if (stack.is(RETICLES_TAG)) {
            return true;
        }
        for (DeferredItem<Item> reticle : RETICLES) {
            if (stack.is(reticle.get())) {
                return true;
            }
        }
        return false;
    }

    /**
     * <b>这一叠是不是涂胶晶圆</b>（曝光的唯一输入晶圆）。
     *
     * @param stack 待判的一叠
     * @return 是不是涂胶晶圆
     */
    public static boolean isCoatedWafer(ItemStack stack) {
        return !stack.isEmpty() && stack.is(COATED_WAFER.get());
    }

    /** @return 这一叠是不是裸硅片 */
    public static boolean isSiliconWafer(ItemStack stack) {
        return !stack.isEmpty() && stack.is(SILICON_WAFER.get());
    }

    /** @return 这一叠是不是光刻胶 */
    public static boolean isPhotoresist(ItemStack stack) {
        return !stack.isEmpty() && stack.is(PHOTORESIST.get());
    }

    /**
     * <b>这一叠是不是芯片</b>（四档任一）。
     *
     * @param stack 待判的一叠
     * @return 是不是芯片
     */
    public static boolean isChip(ItemStack stack) {
        return tierOfChip(stack) >= 0;
    }

    /**
     * 从一叠芯片反查<b>制程档位</b> —— 掩膜版制造机「插槽芯片决定档位」的入口。
     *
     * @param stack 待判的一叠
     * @return 档位（0..3）；不是芯片返回 {@link LithographyProcess#NO_TIER}
     */
    public static int tierOfChip(ItemStack stack) {
        if (stack.isEmpty()) {
            return LithographyProcess.NO_TIER;
        }
        for (int tier = 0; tier < CHIPS.size(); tier++) {
            if (stack.is(CHIPS.get(tier).get())) {
                return tier;
            }
        }
        return LithographyProcess.NO_TIER;
    }

    /**
     * 把本族的物品注册器挂到 mod 总线上。
     * <b>由 {@code UnitOperations} 构造调用一次。</b>
     *
     * @param bus mod 事件总线
     */
    public static void register(IEventBus bus) {
        ITEMS.register(bus);
    }
}

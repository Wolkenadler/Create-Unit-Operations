/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;

import net.minecraft.world.item.Item;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

import java.util.ArrayList;
import java.util.List;

/**
 * <b>稀土 3a：压滤机消耗品 + 3a-2 化学链物品</b>（2026-11-23 务实版）—— 自包含一支。
 *
 * <h2>🔴 为什么把 filter_cloth / filter_cake 也收进这里</h2>
 * 3a-1 曾把这两件登记在 {@code ModFilterPress} 里；务实版把自定义 1×1×2 压滤机
 * 退役后，{@code ModFilterPress} 不再注册任何方块 / 物品。为了让 3a-1 的
 * 滤布 / 滤饼<b>继续存在</b>，它们移到这里；id 不变（旧存档 / 配方仍按名可用）。
 *
 * <h2>🔴 16 件 3a-2 / 3b / 3c 物品</h2>
 * <pre>
 * 独居石 → 粗矿 → +NaOH（加热）→ 稀土氢氧化物（碱饼）+ 50% 磷矿石
 *   → +硫酸（加热）→ 稀土浸出液(流体)
 * 氟碳铈矿 → 粗矿 → 焙烧回转窑氧化焙烧 → 焙烧氟碳铈矿
 *   → +硫酸（加热）→ 稀土浸出液(流体) + 125 mB 氢氟酸
 * 稀土浸出液 → 压滤(板框压滤机 filter_press，3×2×3 正式多方块) → 滤液(流体) + 滤饼 → +NaOH（加热）→ 净化液(流体) + 铁渣
 *   → +硫酸（加热）→ 稀土硫酸盐
 *   → P507 萃取（化学池，两级 SX）→ CeO₂ / Nd₂O₃ / La₂O₃ / 稀土荧光粉
 *   → Nd₂O₃ 进现有电解池（FE + 电极 + 熔盐）→ 钕金属（3c-1）
 *   → 钕金属 + 铁 + 硼砂（加热混合）→ NdFeB 合金 → 粉碎 → 生坯
 *   → 磁场取向压机（应力 + FE）→ 烧结 → 钕铁硼磁体（3c-2）
 * </pre>
 * <p>🔴 2026-12-28 稀土前端重做：退役笼统的 {@code rare_earth_concentrate}（稀土精矿）与
 * {@code rare_earth_slurry}（浆料）；按矿种分开碱分解 / 氧化焙烧 + 酸浸，汇合到
 * {@code rare_earth_leachate}（浸出液）后压滤。
 * <p>🔴 <b>2026-11-23 收尾：改真实两级 SX（仍是 Create 盆，不建萃取柱）</b>：
 * 萃取段 {@code re_extract_load}（硫酸盐 + P507 + NaOH → {@code loaded_extractant}）
 * 与反萃段 {@code re_extract_strip}（负载相 + 硫酸 → 三氧化物 + {@code spent_extractant}）
 * 分开。Create 盆单条配方最多 4 个物品产出 ⇒ 荧光粉从反萃段移出（物品保留、后续单独配方）；
 * {@code spent_extractant} 不再是无产出的占位物：{@code p507_regen} 用 NaOH 把它再生回 P507
 * （2 废 → 1，模拟真实 P507 的降解损耗）。
 * P507 自身也有真实有机磷前驱体路线（{@code phosphorus_trichloride}）。
 * <p>🔴 <b>3c-1 复用现有电解池</b>：{@code neodymium_oxide} 作阳极粉料、石墨电极作阴极、
 * {@code molten_salt} 作电解液 → {@code neodymium_metal}；不新建电解槽。
 * <p>🔴 <b>3c-2 务实版</b>：合金/制粉/烧结用现有 Create 机器 + 加热混合 / 粉碎 / 鼓风；
 * 磁场取向压机只做「Create 压机行为 + FE 门槛」，不做取向质量系统。
 * <p>🔴 末端氧化物 / 荧光粉 / 磁体交给后续；滤饼 / 铁渣 / 废萃取剂是副产。
 * 链图与终端判定在纯类 {@code block/RareEarthChain}。
 * <p>🔴 {@code rare_earth_hydroxide} 仅作为独居石 NaOH 碱分解的碱饼中间物（不是 3b v1 的
 * 「硫酸盐 → 氢氧化物 → 煅烧分离」旁路；该旁路配方仍退役）。
 *
 * <h2>🔴 声明口径</h2>
 * {@link #PRODUCT_IDS} 必须是 {@code String[]}（不是 {@code List}）：
 * {@code 工具/check_lang_keys.py} 按「数组 → for 循环变量 → 注册实参」解析
 * 注册面；写 {@code List.of(...)} 会让它解析不出 id 而 fail-closed（exit 2）。
 */
public final class ModRareEarthItems {

    private ModRareEarthItems() {
    }

    /** 物品注册器（2 件 3a-1 消耗品 + 16 件 3a-2 链物品）。 */
    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    /**
     * <b>滤布</b>（{@code filter_cloth}）—— 压滤机器配方（{@code re_filter_press}，板框压滤机 filter_press）的消耗品。
     * <p>id 与 3a-1 完全一致；图标由 {@code 工具/gen_re_filter_items.py} 出。
     */
    public static final DeferredItem<Item> FILTER_CLOTH_ITEM =
            ITEMS.registerSimpleItem("filter_cloth", new Item.Properties());

    /**
     * <b>滤饼</b>（{@code filter_cake}）—— 压滤的固体产物（铁渣 / 未溶物）。
     * <p>id 与 3a-1 完全一致；图标由 {@code 工具/gen_re_filter_items.py} 出。
     */
    public static final DeferredItem<Item> FILTER_CAKE_ITEM =
            ITEMS.registerSimpleItem("filter_cake", new Item.Properties());

    /**
     * <b>负载萃取剂</b>（{@code loaded_extractant}）—— P507 在萃取段负载稀土后的
     * 有机相（2026-11-23 真实两级 SX 收尾新增）。
     * <p>🔴 为什么不塞进 {@link #PRODUCT_IDS}：{@code UnitOperationsSelfTest} 第 114 组
     * 把「16 件链物品」钉成 32 个引号；本件是<b>流程中间相</b>、不是 v1 链终产物，
     * 单列一个句柄即可（注册/创造栏/自测由第 119 组另行钉住）。
     */
    public static final DeferredItem<Item> LOADED_EXTRACTANT_ITEM =
            ITEMS.registerSimpleItem("loaded_extractant", new Item.Properties());

    /**
     * <b>负载荧光萃取剂</b>（{@code loaded_extractant_phosphor}）—— 选择性萃取段
     * 负载 Eu/Y/Tb 等荧光组分的有机相（2026-11-23 荧光粉独立两级）。
     * <p>与 {@link #LOADED_EXTRACTANT_ITEM} 平行：主萃取段出 Ce/Nd/La，
     * 本件单独反萃出 {@code rare_earth_phosphor}，避开 Create 盆 4 产出上限。
     * <p>🔴 现实对应：同一 P507 体系靠不同 pH / 萃取级数实现的选择性分离的简化
     * （不是第二种萃取剂；Eu/Y/Tb 在真实厂里也常走单独的反萃/沉淀段）。
     */
    public static final DeferredItem<Item> LOADED_EXTRACTANT_PHOSPHOR_ITEM =
            ITEMS.registerSimpleItem("loaded_extractant_phosphor", new Item.Properties());

    /**
     * <b>三氯化磷</b>（{@code phosphorus_trichloride}）—— P507 的真实有机磷前驱体
     * （磷矿 + 碳 + 氯气 → PCl₃ → P507）。同样单列、不进 {@link #PRODUCT_IDS}。
     */
    public static final DeferredItem<Item> PHOSPHORUS_TRICHLORIDE_ITEM =
            ITEMS.registerSimpleItem("phosphorus_trichloride", new Item.Properties());

    /**
     * <b>16 件链物品</b>，顺序 = {@code RareEarthChain.CHAIN_ITEMS}
     * = 创造栏 / 生成器 / 自测。
     * <p>🔴 2026-12-28：退役 {@code rare_earth_concentrate}；新增矿种专属中间物
     * {@code roasted_bastnasite}（焙烧氟碳铈矿）与 {@code rare_earth_hydroxide}
     * （独居石碱分解的稀土氢氧化物碱饼）。
     * <p>🔴 3b v1：新增 {@code p507_extractant} / {@code spent_extractant}。
     * <p>🔴 3c-1：新增 {@code neodymium_metal}（现有电解池从 Nd₂O₃ 产出）。
     * <p>🔴 3c-2：新增 {@code ndfeb_alloy} / {@code ndfeb_powder} /
     * {@code ndfeb_green_compact} / {@code ndfeb_magnet}。
     */
    public static final String[] PRODUCT_IDS = {
            "crushed_monazite", "crushed_bastnasite",
            "roasted_bastnasite", "rare_earth_hydroxide", "rare_earth_sulfate",
            "p507_extractant", "cerium_oxide", "neodymium_oxide",
            "neodymium_metal", "ndfeb_alloy", "ndfeb_powder",
            "ndfeb_green_compact", "ndfeb_magnet",
            "lanthanum_oxide", "rare_earth_phosphor", "spent_extractant"};

    /** 创造栏 / 自测循环用的 16 件产物句柄（顺序 = {@link #PRODUCT_IDS}）。 */
    public static final List<DeferredItem<Item>> PRODUCT_ITEMS = new ArrayList<>();

    static {
        for (String productId : PRODUCT_IDS) {
            PRODUCT_ITEMS.add(ITEMS.registerSimpleItem(productId, new Item.Properties()));
        }
    }

    /**
     * 挂到 mod 总线上（由 {@code UnitOperations} 构造调用一次）。
     * <p>⚠️ 必须排在自定义配方（{@code ModRecipes}）之前：配方数据包加载时
     * 按名反查这些物品。
     *
     * @param bus mod 事件总线
     */
    public static void register(IEventBus bus) {
        ITEMS.register(bus);
    }
}

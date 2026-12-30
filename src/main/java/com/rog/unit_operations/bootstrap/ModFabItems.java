/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.FabProcess;
import com.rog.unit_operations.block.LithographyProcess;

import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

import java.util.ArrayList;
import java.util.List;

/**
 * <b>芯片制程新增物品族</b>（2026-11-21 写实重制）—— 一个自包含的
 * {@link DeferredRegister.Items}。
 *
 * <h2>🔴 id 全部取自纯类（不在这里重抄一遍）</h2>
 * <ul>
 *   <li>非档位专属件取 {@link FabProcess}；</li>
 *   <li>四档的 {@code patterned_wafer_<tier>} 取 {@link LithographyProcess#patternedWaferId}；</li>
 *   <li>四档的 {@code machine_control_module_<tier>} 取 {@link FabProcess#controlModuleId}。</li>
 * </ul>
 * ⇒「注册名与配方 JSON 对不上」这种抄写错误在结构上就不可能发生。
 *
 * <h2>🔴 哪些件用自定义 Item 类</h2>
 * <ul>
 *   <li>{@link TieredItem}：带 {@code tech_tier} 的通用件（掩模中间件、裸片 / 贴片 / 键合 / 塑封件、
 *       钝化晶圆）—— 名称后追加 {@code " · 6μm"}；</li>
 *   <li>{@link LayerItem}：带 {@code wafer_layer} 的晶圆件（本条只注册
 *       {@code patterned_wafer_<tier>}）—— 名称后追加 {@code " · 第 2 层"}。</li>
 * </ul>
 *
 * <h2>🔴 不碰 {@link ModLithoItems} 里仍被引用的老件</h2>
 * {@code reticle_*} / {@code exposed_wafer_*} / {@code developed_wafer_*} /
 * {@code etched_wafer_*} / {@code chip_*} / {@code coated_wafer} / {@code silicon_ingot} /
 * {@code silicon_wafer} / {@code photoresist} / {@code mask_blank} / {@code lead_frame} /
 * {@code bond_wire} / {@code die_attach} 仍由老表注册 —— 两处都注册会直接
 * {@code Duplicate registration}。
 */
public final class ModFabItems {

    private ModFabItems() {
    }

    /** 物品注册器（自包含一份，与 ModItems / ModLithoItems 同口径）。 */
    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    /** 本波注册的全部物品（创造栏按这个顺序摆，漏一件就是「拿不到」）。 */
    public static final List<DeferredItem<?>> ALL = new ArrayList<>();

    // ── 2.1 上游硅 ─────────────────────────────────────────────────────────

    public static final DeferredItem<Item> PURIFIED_SILICON_INGOT = plain(FabProcess.PURIFIED_SILICON_INGOT);
    public static final DeferredItem<Item> MONOCRYSTAL_SILICON_INGOT = plain(FabProcess.MONOCRYSTAL_SILICON_INGOT);
    public static final DeferredItem<Item> SEED_CRYSTAL = plain(FabProcess.SEED_CRYSTAL);
    public static final DeferredItem<Item> POLISHED_WAFER = plain(FabProcess.POLISHED_WAFER);
    public static final DeferredItem<Item> CLEAN_WAFER = plain(FabProcess.CLEAN_WAFER);
    public static final DeferredItem<Item> OXIDIZED_WAFER = plain(FabProcess.OXIDIZED_WAFER);
    public static final DeferredItem<Item> QUARTZ_DUST = plain(FabProcess.QUARTZ_DUST);

    // ── 2.2 光刻胶化工 ─────────────────────────────────────────────────────

    public static final DeferredItem<Item> COAL_TAR = plain(FabProcess.COAL_TAR);
    public static final DeferredItem<Item> BENZENE = plain(FabProcess.BENZENE);
    public static final DeferredItem<Item> PHENOL = plain(FabProcess.PHENOL);
    public static final DeferredItem<Item> METHANOL = plain(FabProcess.METHANOL);
    public static final DeferredItem<Item> FORMALDEHYDE = plain(FabProcess.FORMALDEHYDE);
    public static final DeferredItem<Item> NAPHTHALENE = plain(FabProcess.NAPHTHALENE);
    public static final DeferredItem<Item> NAPHTHOQUINONE = plain(FabProcess.NAPHTHOQUINONE);
    public static final DeferredItem<Item> NOVOLAK_RESIN = plain(FabProcess.NOVOLAK_RESIN);
    public static final DeferredItem<Item> ETHANOL = plain(FabProcess.ETHANOL);
    public static final DeferredItem<Item> TOLUENE = plain(FabProcess.TOLUENE);
    public static final DeferredItem<Item> E_BEAM_RESIST = plain(FabProcess.E_BEAM_RESIST);
    /** O-06：2-乙基己醇（P507 烷基化原料）。 */
    public static final DeferredItem<Item> TWO_ETHYLHEXANOL = plain(FabProcess.TWO_ETHYLHEXANOL);

    // ── 2.2b 有机化工链（L3，2026-12-28）──────────────────────────────────

    public static final DeferredItem<Item> COAL_TAR_PITCH = plain(FabProcess.COAL_TAR_PITCH);
    public static final DeferredItem<Item> PITCH_FIBER = plain(FabProcess.PITCH_FIBER);
    public static final DeferredItem<Item> STABILIZED_FIBER = plain(FabProcess.STABILIZED_FIBER);
    public static final DeferredItem<Item> CARBON_FIBER = plain(FabProcess.CARBON_FIBER);
    public static final DeferredItem<Item> CARBON_FIBER_PREPREG = plain(FabProcess.CARBON_FIBER_PREPREG);
    public static final DeferredItem<Item> CURED_PREPREG = plain(FabProcess.CURED_PREPREG);
    public static final DeferredItem<Item> CARBON_CARBON = plain(FabProcess.CARBON_CARBON);
    public static final DeferredItem<Item> PHENOLIC_LAMINATE = plain(FabProcess.PHENOLIC_LAMINATE);
    public static final DeferredItem<Item> COPPER_CLAD_LAMINATE = plain(FabProcess.COPPER_CLAD_LAMINATE);
    public static final DeferredItem<Item> ETCHED_PCB = plain(FabProcess.ETCHED_PCB);
    public static final DeferredItem<Item> QUARTZ_RESONATOR = plain(FabProcess.QUARTZ_RESONATOR);

    // ── 2.3 掩模基板与铬 ───────────────────────────────────────────────────

    public static final DeferredItem<Item> FUSED_SILICA = plain(FabProcess.FUSED_SILICA);
    public static final DeferredItem<Item> FUSED_SILICA_SUBSTRATE = plain(FabProcess.FUSED_SILICA_SUBSTRATE);
    public static final DeferredItem<Item> CLEANED_SUBSTRATE = plain(FabProcess.CLEANED_SUBSTRATE);
    public static final DeferredItem<Item> CHROMITE_CHUNK = plain(FabProcess.CHROMITE_CHUNK);
    public static final DeferredItem<Item> CHROMIUM_INGOT = plain(FabProcess.CHROMIUM_INGOT);
    public static final DeferredItem<Item> CHROMIUM_OXIDE = plain(FabProcess.CHROMIUM_OXIDE);
    public static final DeferredItem<Item> CHROMIUM_TARGET = plain(FabProcess.CHROMIUM_TARGET);
    public static final DeferredItem<Item> CHROMIUM_OXIDE_TARGET = plain(FabProcess.CHROMIUM_OXIDE_TARGET);
    public static final DeferredItem<Item> CHROMED_SUBSTRATE = plain(FabProcess.CHROMED_SUBSTRATE);
    public static final DeferredItem<Item> AR_COATED_SUBSTRATE = plain(FabProcess.AR_COATED_SUBSTRATE);
    public static final DeferredItem<Item> WRITTEN_MASK = tiered(FabProcess.WRITTEN_MASK);
    public static final DeferredItem<Item> DEVELOPED_MASK = tiered(FabProcess.DEVELOPED_MASK);
    public static final DeferredItem<Item> ETCHED_MASK = tiered(FabProcess.ETCHED_MASK);
    public static final DeferredItem<Item> STRIPPED_MASK = tiered(FabProcess.STRIPPED_MASK);
    public static final DeferredItem<Item> INSPECTED_MASK = tiered(FabProcess.INSPECTED_MASK);
    public static final DeferredItem<Item> PELLICLE = plain(FabProcess.PELLICLE);
    public static final DeferredItem<Item> DEFECTIVE_MASK = plain(FabProcess.DEFECTIVE_MASK);

    // ── 2.4 晶圆制程的通用废品 / 钝化 ─────────────────────────────────────

    public static final DeferredItem<Item> PASSIVATED_WAFER = tiered(FabProcess.PASSIVATED_WAFER);
    public static final DeferredItem<Item> DEFECTIVE_WAFER = plain(FabProcess.DEFECTIVE_WAFER);

    // ── 2.5 后道 ───────────────────────────────────────────────────────────

    public static final DeferredItem<Item> DICING_TAPE = plain(FabProcess.DICING_TAPE);
    public static final DeferredItem<Item> DICED_DIE = tiered(FabProcess.DICED_DIE);
    public static final DeferredItem<Item> DIE_ATTACHED = tiered(FabProcess.DIE_ATTACHED);
    public static final DeferredItem<Item> BONDED_DIE = tiered(FabProcess.BONDED_DIE);
    public static final DeferredItem<Item> MOLDED_CHIP = tiered(FabProcess.MOLDED_CHIP);
    public static final DeferredItem<Item> DEFECTIVE_CHIP = plain(FabProcess.DEFECTIVE_CHIP);
    public static final DeferredItem<Item> MOLDING_COMPOUND = plain(FabProcess.MOLDING_COMPOUND);

    // ── 2.6 芯片用途 ───────────────────────────────────────────────────────

    public static final DeferredItem<Item> CONTROL_PCB = plain(FabProcess.CONTROL_PCB);
    public static final DeferredItem<Item> QUANTUM_CONTROL_CORE = plain(FabProcess.QUANTUM_CONTROL_CORE);
    public static final DeferredItem<Item> SELF_CHECK_SHIELD_MODULE = plain(FabProcess.SELF_CHECK_SHIELD_MODULE);
    public static final DeferredItem<Item> QUEST_COMMAND_CORE = plain(FabProcess.QUEST_COMMAND_CORE);

    // ── 手搓首块 10μm 掩模版的三件中间物（只走合成台）─────────────────────

    public static final DeferredItem<Item> HIGH_PURITY_QUARTZ = plain(FabProcess.HIGH_PURITY_QUARTZ);
    public static final DeferredItem<Item> HAND_POLISHED_SUBSTRATE = plain(FabProcess.HAND_POLISHED_SUBSTRATE);
    public static final DeferredItem<Item> HAND_COATED_BLANK = plain(FabProcess.HAND_COATED_BLANK);

    // ── 四档：图案化晶圆（带层号，名称后缀显示）────────────────────────────

    /** 四档图案化晶圆，下标 = 制程档位，顺序同 {@link LithographyProcess}。 */
    public static final List<DeferredItem<Item>> PATTERNED_WAFERS = new ArrayList<>();

    // ── 四档：机器控制模块 ─────────────────────────────────────────────────

    /** 四档机器控制模块，下标 = 制程档位。 */
    public static final List<DeferredItem<Item>> CONTROL_MODULES = new ArrayList<>();

    static {
        for (int tier = 0; tier < LithographyProcess.TIER_COUNT; tier++) {
            DeferredItem<Item> patterned = ITEMS.register(
                    LithographyProcess.patternedWaferId(tier),
                    () -> new LayerItem(new Item.Properties()));
            PATTERNED_WAFERS.add(patterned);
            ALL.add(patterned);

            DeferredItem<Item> module = ITEMS.registerSimpleItem(
                    FabProcess.controlModuleId(tier), new Item.Properties());
            CONTROL_MODULES.add(module);
            ALL.add(module);
        }
    }

    // ── 组件便利方法（BE / 配方 / GUI 共用）────────────────────────────────

    /**
     * 读这一叠的<b>制程档位</b>。
     *
     * @param stack 待读的一叠
     * @return 档位 0..3；没有组件 / 空栈 → {@code -1}
     */
    public static int tierOf(ItemStack stack) {
        if (stack.isEmpty()) {
            return -1;
        }
        Integer tier = stack.get(ModDataComponents.TECH_TIER.get());
        return tier == null ? -1 : tier;
    }

    /**
     * 读这一叠的<b>光刻层号</b>。
     *
     * @param stack 待读的一叠
     * @return 层号 1..4；没有组件 / 空栈 → {@code 0}
     */
    public static int layerOf(ItemStack stack) {
        if (stack.isEmpty()) {
            return 0;
        }
        Integer layer = stack.get(ModDataComponents.WAFER_LAYER.get());
        return layer == null ? 0 : layer;
    }

    /**
     * 给这一叠写上制程档位（{@code < 0} 视为清除）。
     *
     * @param stack 目标栈（原地改）
     * @param tier  档位
     * @return 同一个栈，便于链式调用
     */
    public static ItemStack withTier(ItemStack stack, int tier) {
        if (tier < 0) {
            stack.remove(ModDataComponents.TECH_TIER.get());
        } else {
            stack.set(ModDataComponents.TECH_TIER.get(), tier);
        }
        return stack;
    }

    /**
     * 给这一叠写上光刻层号（{@code <= 0} 视为清除）。
     *
     * @param stack 目标栈（原地改）
     * @param layer 层号
     * @return 同一个栈
     */
    public static ItemStack withLayer(ItemStack stack, int layer) {
        if (layer <= 0) {
            stack.remove(ModDataComponents.WAFER_LAYER.get());
        } else {
            stack.set(ModDataComponents.WAFER_LAYER.get(), layer);
        }
        return stack;
    }

    /**
     * 把 {@code from} 的档位组件复制到 {@code to}（{@code from} 没有就清掉 {@code to} 的）。
     *
     * @param to   目标栈（原地改）
     * @param from 源栈
     * @return 目标栈
     */
    public static ItemStack copyTierFrom(ItemStack to, ItemStack from) {
        Integer tier = from.isEmpty() ? null : from.get(ModDataComponents.TECH_TIER.get());
        if (tier == null) {
            to.remove(ModDataComponents.TECH_TIER.get());
        } else {
            to.set(ModDataComponents.TECH_TIER.get(), tier);
        }
        return to;
    }

    /**
     * 把 {@code from} 的层号组件复制到 {@code to}（{@code from} 没有就清掉 {@code to} 的）。
     *
     * @param to   目标栈（原地改）
     * @param from 源栈
     * @return 目标栈
     */
    public static ItemStack copyLayerFrom(ItemStack to, ItemStack from) {
        Integer layer = from.isEmpty() ? null : from.get(ModDataComponents.WAFER_LAYER.get());
        if (layer == null || layer <= 0) {
            to.remove(ModDataComponents.WAFER_LAYER.get());
        } else {
            to.set(ModDataComponents.WAFER_LAYER.get(), layer);
        }
        return to;
    }

    // ── 注册小工具 ─────────────────────────────────────────────────────────

    /** 注册一件普通物品并记入 {@link #ALL}。 */
    private static DeferredItem<Item> plain(String id) {
        DeferredItem<Item> item = ITEMS.registerSimpleItem(id, new Item.Properties());
        ALL.add(item);
        return item;
    }

    /** 注册一件带档位后缀的物品并记入 {@link #ALL}。 */
    private static DeferredItem<Item> tiered(String id) {
        DeferredItem<Item> item = ITEMS.register(id, () -> new TieredItem(new Item.Properties()));
        ALL.add(item);
        return item;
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

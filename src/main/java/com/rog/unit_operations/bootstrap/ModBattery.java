/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import java.util.ArrayList;
import java.util.List;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.block.BatteryBlock;
import com.rog.unit_operations.block.BatteryTier;
import com.rog.unit_operations.blockentity.BatteryBlockEntity;

import net.minecraft.core.registries.Registries;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * <b>储能电池九档（2026-12-29 终稿）注册表</b> —— 9 个方块 + 9 个方块物品 + 1 个共用 BE 类型。
 *
 * <h2>🔴 终稿：干电池改为普通物品，电池方块 9 档 T0–T8 全部可充</h2>
 * 干电池（{@code dry_battery}）不再是方块 / 不进 BE / 不占电池档位，由
 * {@link ModBatteryMaterials} 注册为普通物品（低级配方原料）；本类只保留 9 档电池方块。
 * 方块 id 与设计 {@code 预览/储能电池-20261229/设计.md} §2 逐字一致：
 * <pre>
 * T0 lead_acid_battery    T1 nimh_battery        T2 sodium_ion_battery
 * T3 lco_18650_battery    T4 lfp_blade_battery   T5 ncm_4680_battery
 * T6 solid_state_battery  T7 li_s_battery        T8 supercapacitor
 * </pre>
 *
 * <h2>🔴 一个 BE 类型绑定全部 9 块</h2>
 * 档位不是 9 个 BE 类型，而是方块自己持有的 {@link BatteryTier}（BE 构造时从
 * {@code state.getBlock()} 读）。能力登记见 {@link BatteryCapabilities}：
 * {@code Capabilities.EnergyStorage.BLOCK} 的 provider 交出 BE 的 {@code getEnergyStorage()}，
 * 6 面同一实例。
 *
 * <h2>🔴 方块 id 写字符串字面量</h2>
 * 让 {@code 工具/check_lang_keys.py} 能解析注册面并要求两份 lang 齐全（与
 * {@link ModThermalPower} 同）。不要改成循环 / 变量传参。
 *
 * <h2>🔴 顺序：方块 → 物品 → BE 类型</h2>
 * BE 类型的 {@code Builder.of(...)} 与方块物品的工厂都读方块句柄，必须在方块注册之后。
 */
public final class ModBattery {

    private ModBattery() {
    }

    /** 方块注册器。 */
    public static final DeferredRegister.Blocks BLOCKS =
            DeferredRegister.createBlocks(UnitOperations.MODID);

    /** 方块物品注册器。 */
    public static final DeferredRegister.Items ITEMS =
            DeferredRegister.createItems(UnitOperations.MODID);

    /** BE 类型注册器。 */
    public static final DeferredRegister<BlockEntityType<?>> BE_TYPES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, UnitOperations.MODID);

    // ── 9 档方块（T0..T8，全部可充）──────────────────────────────────────────

    /** T0 铅酸蓄电池（Pb–PbO₂）。 */
    public static final DeferredBlock<BatteryBlock> LEAD_ACID_BATTERY =
            BLOCKS.register("lead_acid_battery", () -> new BatteryBlock(
                    BatteryTier.LEAD_ACID_BATTERY, BatteryBlock.properties(BatteryTier.LEAD_ACID_BATTERY)));
    /** T1 镍氢电池（NiMH）。 */
    public static final DeferredBlock<BatteryBlock> NIMH_BATTERY =
            BLOCKS.register("nimh_battery", () -> new BatteryBlock(
                    BatteryTier.NIMH_BATTERY, BatteryBlock.properties(BatteryTier.NIMH_BATTERY)));
    /** T2 钠离子电池（Na-ion）。 */
    public static final DeferredBlock<BatteryBlock> SODIUM_ION_BATTERY =
            BLOCKS.register("sodium_ion_battery", () -> new BatteryBlock(
                    BatteryTier.SODIUM_ION_BATTERY, BatteryBlock.properties(BatteryTier.SODIUM_ION_BATTERY)));
    /** T3 钴酸锂电池（LCO 18650）。 */
    public static final DeferredBlock<BatteryBlock> LCO_18650_BATTERY =
            BLOCKS.register("lco_18650_battery", () -> new BatteryBlock(
                    BatteryTier.LCO_18650_BATTERY, BatteryBlock.properties(BatteryTier.LCO_18650_BATTERY)));
    /** T4 磷酸铁锂刀片电池（LFP）。 */
    public static final DeferredBlock<BatteryBlock> LFP_BLADE_BATTERY =
            BLOCKS.register("lfp_blade_battery", () -> new BatteryBlock(
                    BatteryTier.LFP_BLADE_BATTERY, BatteryBlock.properties(BatteryTier.LFP_BLADE_BATTERY)));
    /** T5 4680 三元锂电池（NCM811）。 */
    public static final DeferredBlock<BatteryBlock> NCM_4680_BATTERY =
            BLOCKS.register("ncm_4680_battery", () -> new BatteryBlock(
                    BatteryTier.NCM_4680_BATTERY, BatteryBlock.properties(BatteryTier.NCM_4680_BATTERY)));
    /** T6 固态电池（LATP）。 */
    public static final DeferredBlock<BatteryBlock> SOLID_STATE_BATTERY =
            BLOCKS.register("solid_state_battery", () -> new BatteryBlock(
                    BatteryTier.SOLID_STATE_BATTERY, BatteryBlock.properties(BatteryTier.SOLID_STATE_BATTERY)));
    /** T7 锂硫电池（Li–S）。 */
    public static final DeferredBlock<BatteryBlock> LI_S_BATTERY =
            BLOCKS.register("li_s_battery", () -> new BatteryBlock(
                    BatteryTier.LI_S_BATTERY, BatteryBlock.properties(BatteryTier.LI_S_BATTERY)));
    /** T8 超级电容器（EDLC）。 */
    public static final DeferredBlock<BatteryBlock> SUPERCAPACITOR =
            BLOCKS.register("supercapacitor", () -> new BatteryBlock(
                    BatteryTier.SUPERCAPACITOR, BatteryBlock.properties(BatteryTier.SUPERCAPACITOR)));

    // ── 9 个方块物品（自定义 BlockItem：tooltip 显示电量）───────────────────

    /** 铅酸蓄电池物品。 */
    public static final DeferredItem<BatteryBlockItem> LEAD_ACID_BATTERY_ITEM =
            ITEMS.register("lead_acid_battery", () -> new BatteryBlockItem(LEAD_ACID_BATTERY.get(), new Item.Properties()));
    /** 镍氢电池物品。 */
    public static final DeferredItem<BatteryBlockItem> NIMH_BATTERY_ITEM =
            ITEMS.register("nimh_battery", () -> new BatteryBlockItem(NIMH_BATTERY.get(), new Item.Properties()));
    /** 钠离子电池物品。 */
    public static final DeferredItem<BatteryBlockItem> SODIUM_ION_BATTERY_ITEM =
            ITEMS.register("sodium_ion_battery", () -> new BatteryBlockItem(SODIUM_ION_BATTERY.get(), new Item.Properties()));
    /** 钴酸锂电池物品。 */
    public static final DeferredItem<BatteryBlockItem> LCO_18650_BATTERY_ITEM =
            ITEMS.register("lco_18650_battery", () -> new BatteryBlockItem(LCO_18650_BATTERY.get(), new Item.Properties()));
    /** 磷酸铁锂刀片电池物品。 */
    public static final DeferredItem<BatteryBlockItem> LFP_BLADE_BATTERY_ITEM =
            ITEMS.register("lfp_blade_battery", () -> new BatteryBlockItem(LFP_BLADE_BATTERY.get(), new Item.Properties()));
    /** 4680 三元锂电池物品。 */
    public static final DeferredItem<BatteryBlockItem> NCM_4680_BATTERY_ITEM =
            ITEMS.register("ncm_4680_battery", () -> new BatteryBlockItem(NCM_4680_BATTERY.get(), new Item.Properties()));
    /** 固态电池物品。 */
    public static final DeferredItem<BatteryBlockItem> SOLID_STATE_BATTERY_ITEM =
            ITEMS.register("solid_state_battery", () -> new BatteryBlockItem(SOLID_STATE_BATTERY.get(), new Item.Properties()));
    /** 锂硫电池物品。 */
    public static final DeferredItem<BatteryBlockItem> LI_S_BATTERY_ITEM =
            ITEMS.register("li_s_battery", () -> new BatteryBlockItem(LI_S_BATTERY.get(), new Item.Properties()));
    /** 超级电容器物品。 */
    public static final DeferredItem<BatteryBlockItem> SUPERCAPACITOR_ITEM =
            ITEMS.register("supercapacitor", () -> new BatteryBlockItem(SUPERCAPACITOR.get(), new Item.Properties()));

    // ── 共用 BE 类型 ────────────────────────────────────────────────────────

    /** 9 档电池共用的 BE 类型（{@code unit_operations:battery}）。 */
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<BatteryBlockEntity>> BATTERY_BE =
            BE_TYPES.register("battery",
                    () -> BlockEntityType.Builder.of(BatteryBlockEntity::new,
                            LEAD_ACID_BATTERY.get(), NIMH_BATTERY.get(), SODIUM_ION_BATTERY.get(),
                            LCO_18650_BATTERY.get(), LFP_BLADE_BATTERY.get(), NCM_4680_BATTERY.get(),
                            SOLID_STATE_BATTERY.get(), LI_S_BATTERY.get(), SUPERCAPACITOR.get()).build(null));

    /** 本家族 9 个方块（T0..T8 顺序；创造栏 / 自测）。 */
    public static final List<DeferredBlock<?>> ALL_BLOCKS = List.of(
            LEAD_ACID_BATTERY, NIMH_BATTERY, SODIUM_ION_BATTERY, LCO_18650_BATTERY,
            LFP_BLADE_BATTERY, NCM_4680_BATTERY, SOLID_STATE_BATTERY, LI_S_BATTERY, SUPERCAPACITOR);

    /** 本家族 9 个物品（与 {@link #ALL_BLOCKS} 同序）。 */
    public static final List<DeferredItem<?>> ALL_ITEMS = buildAllItems();

    private static List<DeferredItem<?>> buildAllItems() {
        List<DeferredItem<?>> out = new ArrayList<>(9);
        out.add(LEAD_ACID_BATTERY_ITEM);
        out.add(NIMH_BATTERY_ITEM);
        out.add(SODIUM_ION_BATTERY_ITEM);
        out.add(LCO_18650_BATTERY_ITEM);
        out.add(LFP_BLADE_BATTERY_ITEM);
        out.add(NCM_4680_BATTERY_ITEM);
        out.add(SOLID_STATE_BATTERY_ITEM);
        out.add(LI_S_BATTERY_ITEM);
        out.add(SUPERCAPACITOR_ITEM);
        return List.copyOf(out);
    }

    /**
     * 挂到 mod 总线上（由 {@code UnitOperations} 构造调用一次）。
     * 顺序：方块 → 物品 → BE 类型。
     *
     * @param bus mod 事件总线
     */
    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
        ITEMS.register(bus);
        BE_TYPES.register(bus);
    }
}

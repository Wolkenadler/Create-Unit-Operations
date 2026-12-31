/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.UnitOperations;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.Item;

/**
 * <b>四种特殊箭的种类</b>（R5 §7.1 的枚举设计，R6 沿用；信号箭按最终机制实现）。
 *
 * <p>物品、实体、拾取与工具提示共用同一份映射；实体同步只传序数（{@code Byte}），
 * 因此枚举顺序 <b>不可改动</b>（只能追加）。
 * <ul>
 *   <li>{@link #ARMOR_PIERCING} 穿甲箭 —— 命中追加 2.0 点无视护甲伤害；</li>
 *   <li>{@link #INCENDIARY} 燃烧箭 —— 命中生物点燃 6 秒，不点燃方块；</li>
 *   <li>{@link #BLAST} 爆裂箭 —— 命中点半径 2.0 / 中心 6.0 小爆炸，不破坏方块、不伤射手；</li>
 *   <li>{@link #FLARE} 信号箭 —— 升空 24 格化作信号弹（32 格内发光 45 秒）；未达高度命中则轻微燃烧。</li>
 * </ul>
 */
public enum SpecialArrowKind {

    /** 穿甲箭（armor_piercing_arrow）。 */
    ARMOR_PIERCING("armor_piercing_arrow"),
    /** 燃烧箭（incendiary_arrow）。 */
    INCENDIARY("incendiary_arrow"),
    /** 爆裂箭（blast_arrow）。 */
    BLAST("blast_arrow"),
    /** 信号箭（flare_arrow）。 */
    FLARE("flare_arrow");

    private final String itemId;

    SpecialArrowKind(String itemId) {
        this.itemId = itemId;
    }

    /** 对应物品注册 id 的路径（也是实体贴图 {@code textures/entity/<itemId>.png} 的文件名）。 */
    public String itemId() {
        return itemId;
    }

    /** 对应物品的完整 id（{@code unit_operations:<itemId>}）。 */
    public ResourceLocation itemResourceLocation() {
        return ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID, itemId);
    }

    /** 工具提示 lang 键：{@code tooltip.unit_operations.<itemId>}。 */
    public String tooltipKey() {
        return "tooltip.unit_operations." + itemId;
    }

    /** 对应特殊箭物品（注册完成后调用；按 id 查注册表，不在枚举初始化期引用 {@link ModRangedGear}）。 */
    public Item item() {
        return BuiltInRegistries.ITEM.get(itemResourceLocation());
    }

    /** 按网络 / 存档序数还原；越界回落 {@link #ARMOR_PIERCING}（防损坏数据）。 */
    public static SpecialArrowKind byId(int id) {
        SpecialArrowKind[] values = values();
        return id >= 0 && id < values.length ? values[id] : ARMOR_PIERCING;
    }
}

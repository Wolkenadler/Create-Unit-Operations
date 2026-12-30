/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import net.minecraft.util.StringRepresentable;
import net.minecraft.world.level.block.state.properties.EnumProperty;

/**
 * <b>机器构造材质 palette</b> —— 中控台 / 多方块通用件的成型变色属性。
 *
 * <p>2026-12-26 旧基座 {@code machine_plinth}（{@code MachinePlinthBlock}）整体退役，
 * 但「成型只换材质、不变形」的 3 档 palette（neutral / clean / steel）仍由
 * 19 个工位中控台、分选/磁压中控台与各多方块 BE 的 {@code applyPalette} 使用，
 * 故把枚举与 {@code palette} 属性搬到这里，序列化名逐字不变。
 *
 * <p>枚举必须实现 {@link StringRepresentable}：1.21.1 的
 * {@code EnumProperty.create} 要求 {@code T extends Enum<T> & StringRepresentable}。
 */
public final class MachinePalette {

    private MachinePalette() {
    }

    /**
     * 机器构造材质 palette —— <b>唯一枚举序 = blockstate 的 3 个值</b>。
     */
    public enum Palette implements StringRepresentable {
        /** 中性灰 / 白（默认；物品形态与刚放下时）。 */
        NEUTRAL("neutral"),
        /** 洁净白 / 蓝玻璃的现有结构件材质（复用 {@code lithography_parts}）。 */
        CLEAN("clean"),
        /** 不锈钢材质（复用 {@code steel_shell}）。 */
        STEEL("steel");

        /** 刚放下 / 物品形态默认用它。 */
        public static final Palette DEFAULT = NEUTRAL;

        private final String id;

        Palette(String id) {
            this.id = id;
        }

        @Override
        public String getSerializedName() {
            return this.id;
        }
    }

    /**
     * <b>材质 palette 属性</b> —— 3 个值，默认 {@link Palette#DEFAULT}。
     * <p>属性名固定为 {@code palette}；blockstate 键因此是
     * {@code facing=<dir>,palette=<neutral|clean|steel>}。
     */
    public static final EnumProperty<Palette> PALETTE =
            EnumProperty.create("palette", Palette.class);
}

/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.rog.unit_operations.entity.SpecialArrowEntity;

import net.minecraft.core.Direction;
import net.minecraft.core.Position;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.projectile.AbstractArrow;
import net.minecraft.world.entity.projectile.Projectile;
import net.minecraft.world.item.ArrowItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;

import javax.annotation.Nullable;

/**
 * <b>特殊箭物品（4 种共用一个类）</b> —— {@code SpecialArrowItem extends ArrowItem}，字段 {@link SpecialArrowKind}。
 *
 * <p>R5 §7.3 口径：
 * <ul>
 *   <li>{@link #createArrow} 生成统一的 {@link SpecialArrowEntity}（同步 kind，构造时传武器栈 ⇒
 *       Power / Punch / Flame / Piercing 经原版附魔管线自动生效）；</li>
 *   <li>{@link #asProjectile} 给发射器留口（无主实体，{@code pickup = ALLOWED}；原版只自动注册 3 种箭的
 *       发射器行为，本模组不额外注册，特殊箭默认仍被发射器当普通物品丢出）；</li>
 *   <li>{@code isInfinite} 沿用 {@link ArrowItem} 默认 false ⇒ Infinity 只保 {@code minecraft:arrow}，
 *       特殊箭照常消耗；</li>
 *   <li><b>物品提示</b>：按用户要求删除效果说明注释——{@code appendHoverText} 不再覆写（{@link SpecialArrowKind#tooltipKey()}
 *       保留但本类不再引用）；效果信息见工法手册。</li>
 * </ul>
 */
public class SpecialArrowItem extends ArrowItem {

    private final SpecialArrowKind kind;

    public SpecialArrowItem(SpecialArrowKind kind, Item.Properties properties) {
        super(properties);
        this.kind = kind;
    }

    /** 这支箭的种类。 */
    public SpecialArrowKind kind() {
        return kind;
    }

    @Override
    public AbstractArrow createArrow(Level level, ItemStack ammo, LivingEntity shooter, @Nullable ItemStack weapon) {
        return new SpecialArrowEntity(level, shooter, ammo.copyWithCount(1), weapon, this.kind);
    }

    @Override
    public Projectile asProjectile(Level level, Position pos, ItemStack stack, Direction direction) {
        SpecialArrowEntity arrow = new SpecialArrowEntity(level, pos.x(), pos.y(), pos.z(),
                stack.copyWithCount(1), null, this.kind);
        arrow.pickup = AbstractArrow.Pickup.ALLOWED;
        return arrow;
    }
}

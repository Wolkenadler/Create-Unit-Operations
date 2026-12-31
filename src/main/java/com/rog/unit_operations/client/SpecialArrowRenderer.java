/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.entity.SpecialArrowEntity;

import net.minecraft.client.renderer.entity.ArrowRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.resources.ResourceLocation;

/**
 * <b>特殊箭实体渲染器</b> —— 继承原版 {@link ArrowRenderer}，按同步的 kind 取四张贴图：
 * <ul>
 *   <li>{@code assets/unit_operations/textures/entity/armor_piercing_arrow.png}</li>
 *   <li>{@code assets/unit_operations/textures/entity/incendiary_arrow.png}</li>
 *   <li>{@code assets/unit_operations/textures/entity/blast_arrow.png}</li>
 *   <li>{@code assets/unit_operations/textures/entity/flare_arrow.png}</li>
 * </ul>
 * 32×32、原版箭 UV 约定（与数据同事已落盘的 4 张贴图逐字一致）；在
 * {@code ClientSetup#onRegisterRenderers} 里注册给 {@code ModRangedGear.SPECIAL_ARROW}。
 */
public class SpecialArrowRenderer extends ArrowRenderer<SpecialArrowEntity> {

    public SpecialArrowRenderer(EntityRendererProvider.Context context) {
        super(context);
    }

    @Override
    public ResourceLocation getTextureLocation(SpecialArrowEntity entity) {
        return ResourceLocation.fromNamespaceAndPath(UnitOperations.MODID,
                "textures/entity/" + entity.getKind().itemId() + ".png");
    }
}

/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.worldgen;

import com.rog.unit_operations.UnitOperations;

import net.minecraft.core.registries.Registries;
import net.minecraft.world.level.levelgen.feature.Feature;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * <b>自定义世界生成 Feature 注册</b>（2026-11-23）。
 *
 * <p>目前只有一项：{@code unit_operations:large_vein} —— 大型矿脉。
 * configured_feature JSON 的 {@code "type"} 直接写
 * {@code "unit_operations:large_vein"}，config 用
 * {@link LargeVeinConfig#CODEC} 解码。
 *
 * <h2>🔴 为什么用 DeferredRegister 而不是 BuiltInRegistries.register</h2>
 * Feature 属于内置注册表 {@link Registries#FEATURE}；NeoForge 下必须走
 * mod 事件总线的延迟注册，才能保证注册发生在世界生成数据包加载之前。
 * 由 {@link UnitOperations} 构造调用一次。
 *
 * <h2>🔴 为什么不能直接用原版 OreVeinifier</h2>
 * 见 {@link LargeVeinFeature} 的类注释：它是 NoiseChunk 内的硬编码噪声注入，
 * 只认 IRON / COPPER，数据包无法扩展；所以这里提供数据驱动的近似实现。
 */
public final class ModWorldgenFeatures {

    private ModWorldgenFeatures() {
    }

    /** Feature 注册器（内置注册表 {@code minecraft:feature}）。 */
    public static final DeferredRegister<Feature<?>> FEATURES =
            DeferredRegister.create(Registries.FEATURE, UnitOperations.MODID);

    /** 大型矿脉 Feature（14 种矿各一条 configured_feature 复用本类型）。 */
    public static final DeferredHolder<Feature<?>, LargeVeinFeature> LARGE_VEIN =
            FEATURES.register("large_vein",
                    () -> new LargeVeinFeature(LargeVeinConfig.CODEC));

    /**
     * 挂到 mod 总线上（由 {@link UnitOperations} 构造调用一次）。
     *
     * @param bus mod 事件总线
     */
    public static void register(IEventBus bus) {
        FEATURES.register(bus);
    }
}

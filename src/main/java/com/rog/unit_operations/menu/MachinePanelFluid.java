/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.menu;

import java.util.List;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.level.material.Fluid;
import net.neoforged.neoforge.fluids.FluidStack;

/**
 * <b>面板里「罐里装的是什么」的整数编码</b> —— {@code ContainerData} 只能传 int，
 * 所以把流体 id 编成固定小名单里的下标，客户端再用同一张表还原显示名。
 *
 * <p>名单覆盖本模组全部 {@code fluid_type.unit_operations.*} 键 + 原版水；
 * 没收录的流体编码为 0（只丢名字、不丢量）。
 * 0 = 空 / 未知；{@code i + 1} = {@link #KNOWN_IDS} 第 {@code i} 项。
 */
public final class MachinePanelFluid {

    private MachinePanelFluid() {
    }

    /**
     * 固定名单（只追加、不重排 —— 它是同步协议的一部分）。
     * <p>顺序与 {@code zh_cn.json / en_us.json} 的 {@code fluid_type.unit_operations.*} 一致。
     */
    private static final List<String> KNOWN_IDS = List.of(
            "minecraft:water",
            "unit_operations:coolant",
            "unit_operations:copper_sulfate_solution",
            "unit_operations:sodium_chloride_solution",
            "unit_operations:chlorine",
            "unit_operations:hydrogen",
            "unit_operations:oxygen",
            "unit_operations:nitrogen",
            "unit_operations:argon",
            "unit_operations:carbon_dioxide",
            "unit_operations:ammonia",
            "unit_operations:carbon_monoxide",
            "unit_operations:steam",
            "unit_operations:nitric_oxide",
            "unit_operations:nitrogen_dioxide",
            "unit_operations:hydrogen_chloride",
            "unit_operations:trichlorosilane",
            "unit_operations:silane",
            "unit_operations:ozone",
            "unit_operations:hydrogen_sulfide",
            "unit_operations:sodium_hydroxide_solution",
            "unit_operations:mixed_gas",
            "unit_operations:sulfuric_acid",
            "unit_operations:hydrofluoric_acid",
            "unit_operations:phosphoric_acid",
            "unit_operations:nitric_acid",
            "unit_operations:sulfur_dioxide",
            "unit_operations:sulfur_trioxide",
            "unit_operations:rare_earth_leachate",
            "unit_operations:rare_earth_filtrate",
            "unit_operations:rare_earth_purified",
            "unit_operations:molten_salt",
            // 2026-12-28 终局奇观 5 只新流体（只追加、不重排）
            "unit_operations:liquid_netherite",
            "unit_operations:bionic_dragon_breath",
            "unit_operations:void_star_distillate",
            "unit_operations:void_breath_distillate",
            "unit_operations:void_residue");

    /**
     * @param id 流体完整 id（如 {@code minecraft:water} / {@code unit_operations:coolant}）
     * @return 0 = 未收录；否则为名单下标 + 1（与 {@link #encode(FluidStack)} 同一编码）
     */
    public static int codeOf(String id) {
        if (id == null) {
            return 0;
        }
        int idx = KNOWN_IDS.indexOf(id);
        return idx < 0 ? 0 : idx + 1;
    }

    /**
     * @param stack 流体栈（允许 null / 空）
     * @return 0 = 空 / 未收录；否则为名单下标 + 1
     */
    public static int encode(FluidStack stack) {
        if (stack == null || stack.isEmpty()) {
            return 0;
        }
        return encode(stack.getFluid());
    }

    /**
     * @param fluid 流体（允许 null）
     * @return 0 = 空 / 未收录；否则为名单下标 + 1
     */
    public static int encode(Fluid fluid) {
        if (fluid == null) {
            return 0;
        }
        ResourceLocation key = BuiltInRegistries.FLUID.getKey(fluid);
        if (key == null) {
            return 0;
        }
        String id = key.toString();
        int idx = KNOWN_IDS.indexOf(id);
        return idx < 0 ? 0 : idx + 1;
    }

    /**
     * @param code {@link #encode} 给出的编码
     * @return 流体完整 id（如 {@code unit_operations:nitrogen}）；0 / 越界 ⇒ 空串
     */
    public static String idOf(int code) {
        if (code <= 0 || code > KNOWN_IDS.size()) {
            return "";
        }
        return KNOWN_IDS.get(code - 1);
    }

    /**
     * @param code {@link #encode} 给出的编码
     * @return 显示名语言键；0 / 越界 ⇒ {@code null}
     */
    public static String nameKey(int code) {
        if (code <= 0 || code > KNOWN_IDS.size()) {
            return null;
        }
        String id = KNOWN_IDS.get(code - 1);
        int colon = id.indexOf(':');
        String ns = id.substring(0, colon);
        String path = id.substring(colon + 1);
        if ("minecraft".equals(ns) && ("water".equals(path) || "lava".equals(path))) {
            return "block.minecraft." + path;
        }
        return "fluid_type." + ns + "." + path;
    }

    /**
     * @param code {@link #encode} 给出的编码
     * @return 当前语言的显示名；0 / 越界 ⇒ {@code "—"}
     */
    public static String displayName(int code) {
        String key = nameKey(code);
        return key == null ? "—" : Component.translatable(key).getString();
    }
}

/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.gas.thermo;

/**
 * <b>一种气体的物理常数与显示信息</b> —— 纯数据、零 {@code net.minecraft} import。
 *
 * <h2>🔴 为什么 id 用 {@code String} 而不是 {@code ResourceLocation}</h2>
 * 本工程没有客户端可跑，能被机器验证的只有<b>纯类</b>。自测 JVM 里连
 * {@code ItemStack} 都加载不了，更不会有 Minecraft 的 {@code ResourceLocation}。
 * ⇒ 热力学核心一律用命名空间字符串（如 {@code "unit_operations:chlorine"}），
 * 到方块/流体边界层再转成 {@code ResourceLocation}。
 *
 * <h2>🔴 为什么空气组分单独标出来</h2>
 * 大气边界要按<b>干燥空气</b>的固定组成交换；只有空气组分（N₂ / O₂ / Ar / CO₂）
 * 带 {@link #airPermille()}。工艺气体（氯 / 氢）在空气里的本底浓度按 0 处理，
 * 于是「纯氯管道开口 ⇒ 氯往外跑、空气往里灌」是分压差的自然结果，不需要特判。
 *
 * @param id            命名空间 id（唯一真值源，如 {@code unit_operations:chlorine}）
 * @param zhName        中文显示名
 * @param enName        英文显示名
 * @param molarMass     摩尔质量（g/mol）
 * @param densityKgM3   标准状态（1 atm, 20°C）密度（kg/m³）
 * @param tint          显示色（0xRRGGBB；沿用 {@code ModFluids} 的既有代表色）
 * @param airComponent  是不是干燥空气的组分
 * @param airPermille   在干燥空气里的体积千分比（0..1000；非空气组分恒 0）
 */
public record GasSpecies(
        String id,
        String zhName,
        String enName,
        double molarMass,
        double densityKgM3,
        int tint,
        boolean airComponent,
        int airPermille
) {

    /**
     * 构造即校验 —— 让坏数据在注册表初始化时就炸，而不是在求解器里变成静默的 0。
     */
    public GasSpecies {
        if (id == null || id.isBlank()) {
            throw new IllegalArgumentException("气体 id 不能为空");
        }
        if (!id.contains(":")) {
            throw new IllegalArgumentException("气体 id 必须是命名空间形式：" + id);
        }
        if (zhName == null || zhName.isBlank()) {
            throw new IllegalArgumentException("气体中文名不能为空：" + id);
        }
        if (enName == null || enName.isBlank()) {
            throw new IllegalArgumentException("气体英文名不能为空：" + id);
        }
        if (!(molarMass > 0.0)) {
            throw new IllegalArgumentException("摩尔质量必须 > 0：" + id);
        }
        if (!(densityKgM3 >= 0.0)) {
            throw new IllegalArgumentException("密度不能为负：" + id);
        }
        if (airPermille < 0 || airPermille > 1000) {
            throw new IllegalArgumentException("空气千分比必须在 0..1000：" + id);
        }
        if (airComponent != (airPermille > 0)) {
            throw new IllegalArgumentException("airComponent 与 airPermille 必须一致：" + id);
        }
    }
}

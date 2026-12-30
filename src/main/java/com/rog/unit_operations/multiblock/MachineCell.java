/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.multiblock;

import java.util.Arrays;

/**
 * <b>多方块布局里的一格期望</b> —— 纯 record，零 MC import。
 *
 * <p>字段与 {@code VerticalFurnaceLayout.Cell} 同形，但多一个
 * {@link #role()}（{@link MachineRole}）。竖炉那张表只有「是什么方块」，
 * 因为那里的端口能力按固定格子单独写；本框架要让<b>任意机器</b>的端口
 * 都能反查、都能注册能力，所以角色必须进数据表，而不是留在 Java 的
 * if-else 里。
 *
 * <h2>🔴 为什么 {@code acceptedIds} 允许 1~3 个</h2>
 * 结构件经常是「同族几选一」：例如同一台机器的立面可以接受
 * {@code create:industrial_iron_block} 或 {@code create:andesite_casing}。
 * 校验时只要命中<b>任意一个</b>即算对。第一个 id 是报缺文案 / 默认期望值。
 *
 * <h2>🔴 为什么构造里要 clone / 校验</h2>
 * record 的数组字段默认是「引用」，外部改一次数组就会悄悄改掉布局表；
 * 越界的 authoredFacing 又会让 {@link MachineSpec#rotateFacing} 算出脏值。
 * 两种错都会静默，所以在构造里炸掉。
 *
 * <h2>🔴 {@code acceptedFacingMask}：朝向容差（2026-12-28）</h2>
 * <p>默认 {@code 0} = 严格比对（实际朝向必须等于 {@link MachineSpec#rotateFacing}）。
 * 非 0 时是「authored 坐标系下可接受的朝向下标位掩码」：bit f = 接受 authored 朝向 f
 * （{@link #ALL_FACINGS} = 四向都接受）。用于 {@code v4_screen}：它 2026-12-28 才补上
 * facing 属性，旧存档里的屏统一落到默认态 {@code facing=south}，为了让旧的四向机器
 * 不因迁移散架，成型校验对该格容忍四向；新放置 / 蓝图 / 虚影仍写旋转后的正确朝向。
 * <p>为不破坏现有 4 参调用点（含生成的 v5 布局 helper），保留 4 参构造重载
 * （{@code acceptedFacingMask = 0}）。
 *
 * @param acceptedIds  这一格接受的完整方块 id（1~3 个，不能为空 / null）
 * @param authoredFacing 结构件在 authored 坐标系里的朝向下标（0..3；
 *                       {@link MachineSpec#NO_FACING} = 不约束）
 * @param role         这一格的角色（决定端口能力 / 未来蓝图配色）
 * @param ignored      是否忽略这一格（{@code true} ⇒ 成型校验直接跳过）
 * @param acceptedFacingMask 可接受的 authored 朝向下标位掩码；{@code 0} = 严格比对
 */
public record MachineCell(String[] acceptedIds, int authoredFacing, MachineRole role,
                          boolean ignored, int acceptedFacingMask) {

    /** 四向水平朝向全接受（{@code acceptedFacingMask} 取它 = 不比对实际朝向）。 */
    public static final int ALL_FACINGS = (1 << MachineSpec.FACING_COUNT) - 1;

    /** 兼容构造：{@code acceptedFacingMask = 0}（严格朝向比对）。 */
    public MachineCell(String[] acceptedIds, int authoredFacing, MachineRole role, boolean ignored) {
        this(acceptedIds, authoredFacing, role, ignored, 0);
    }

    /** 构造校验：把「数组别名 / 空表 / 角色 null / 朝向越界 / 掩码越界」当场炸掉。 */
    public MachineCell {
        if (acceptedIds == null || acceptedIds.length == 0) {
            throw new IllegalArgumentException("MachineCell.acceptedIds 不能为空");
        }
        if (role == null) {
            throw new IllegalArgumentException("MachineCell.role 不能为空");
        }
        if (authoredFacing != MachineSpec.NO_FACING
                && (authoredFacing < 0 || authoredFacing >= MachineSpec.FACING_COUNT)) {
            throw new IllegalArgumentException("MachineCell.authoredFacing 越界: " + authoredFacing);
        }
        if (acceptedFacingMask < 0 || acceptedFacingMask > ALL_FACINGS) {
            throw new IllegalArgumentException("MachineCell.acceptedFacingMask 越界: "
                    + acceptedFacingMask);
        }
        if (acceptedFacingMask != 0
                && (authoredFacing == MachineSpec.NO_FACING
                || (acceptedFacingMask & (1 << authoredFacing)) == 0)) {
            throw new IllegalArgumentException("MachineCell.acceptedFacingMask 必须包含 authoredFacing: "
                    + acceptedFacingMask + " / " + authoredFacing);
        }
        // 每个 id 必须是「命名空间:路径」的完整 id；短名在这里不接受。
        // 🔴 如果允许短名，同一份表在不同注册阶段会拼出不同 id（静默不匹配），
        //    所以统一要求调用方走 MachineSpecs 的 fullId()。
        for (String id : acceptedIds) {
            if (id == null || id.indexOf(':') <= 0) {
                throw new IllegalArgumentException("MachineCell.acceptedIds 必须是完整 id: " + id);
            }
        }
        acceptedIds = acceptedIds.clone();
    }

    /**
     * @param actualId 实际方块完整 id
     * @return 这一格是否接受该 id（自由格命中任意一个即可）
     */
    public boolean accepts(String actualId) {
        for (String accepted : this.acceptedIds) {
            if (accepted.equals(actualId)) {
                return true;
            }
        }
        return false;
    }

    /**
     * @return 这一格要求的 authored 朝向是否被约束（{@code false} = 不约束）
     */
    public boolean constrainsFacing() {
        return this.authoredFacing != MachineSpec.NO_FACING;
    }

    /**
     * @return 这一格期望的「默认 id」（报缺 / 蓝图用；= acceptedIds[0]）
     */
    public String expectedId() {
        return this.acceptedIds[0];
    }

    /** @return acceptedIds 的副本（防御性拷贝，避免外部改表）。 */
    @Override
    public String[] acceptedIds() {
        return this.acceptedIds.clone();
    }

    /** 数组字段按内容比较 / 哈希（record 默认是引用比较，必须覆盖）。 */
    @Override
    public boolean equals(Object o) {
        if (this == o) {
            return true;
        }
        if (!(o instanceof MachineCell other)) {
            return false;
        }
        return this.authoredFacing == other.authoredFacing
                && this.ignored == other.ignored
                && this.acceptedFacingMask == other.acceptedFacingMask
                && this.role == other.role
                && Arrays.equals(this.acceptedIds, other.acceptedIds);
    }

    @Override
    public int hashCode() {
        int result = Arrays.hashCode(this.acceptedIds);
        result = 31 * result + this.authoredFacing;
        result = 31 * result + this.role.hashCode();
        result = 31 * result + (this.ignored ? 1 : 0);
        result = 31 * result + this.acceptedFacingMask;
        return result;
    }

    @Override
    public String toString() {
        return "MachineCell{" + String.join("|", this.acceptedIds)
                + ", facing=" + this.authoredFacing
                + ", facingMask=" + this.acceptedFacingMask
                + ", role=" + this.role
                + (this.ignored ? ", ignored" : "") + '}';
    }
}

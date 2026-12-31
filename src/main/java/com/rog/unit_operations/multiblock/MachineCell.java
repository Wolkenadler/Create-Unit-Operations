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
 * <p>除「是哪一种方块」外还带 {@link #role()}（{@link MachineRole}）：本框架要让
 * <b>任意机器</b>的端口都能反查、都能注册能力，所以角色必须进数据表，
 * 而不是留在 Java 的 if-else 里。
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
 * <p>🔸 2026-12-31 task-159：旧版固定模式计算设备的删除一并移除了旧的
 * {@code acceptedFacingMask}（`v4_screen` 旧存档四向容差）。现在朝向校验<b>只有严格比对</b>：
 * 实际朝向必须等于 {@link MachineSpec#rotateFacing}。
 *
 * @param acceptedIds  这一格接受的完整方块 id（1~3 个，不能为空 / null）
 * @param authoredFacing 结构件在 authored 坐标系里的朝向下标（0..3；
 *                       {@link MachineSpec#NO_FACING} = 不约束）
 * @param role         这一格的角色（决定端口能力 / 未来蓝图配色）
 * @param ignored      是否忽略这一格（{@code true} ⇒ 成型校验直接跳过）
 */
public record MachineCell(String[] acceptedIds, int authoredFacing, MachineRole role,
                          boolean ignored) {

    /** 构造校验：把「数组别名 / 空表 / 角色 null / 朝向越界」当场炸掉。 */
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
                && this.role == other.role
                && Arrays.equals(this.acceptedIds, other.acceptedIds);
    }

    @Override
    public int hashCode() {
        int result = Arrays.hashCode(this.acceptedIds);
        result = 31 * result + this.authoredFacing;
        result = 31 * result + this.role.hashCode();
        result = 31 * result + (this.ignored ? 1 : 0);
        return result;
    }

    @Override
    public String toString() {
        return "MachineCell{" + String.join("|", this.acceptedIds)
                + ", facing=" + this.authoredFacing
                + ", role=" + this.role
                + (this.ignored ? ", ignored" : "") + '}';
    }
}

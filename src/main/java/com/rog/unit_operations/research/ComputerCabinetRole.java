/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.research;

/**
 * <b>计算设备新架构 v6 · 6 种单格机柜角色（纯枚举，零 MC import）</b>。
 *
 * <p>每个角色对应一个方块 id 与功耗 W（PSU 例外：它是供电单元 600 W/台，不计入功耗）。
 * 旧 12 个模块（{@code transistor_*} / {@code minicomputer_*}）不在此枚举内，不参与新计数。
 */
public enum ComputerCabinetRole {

    /** 计算柜：CPU 列 +1（每个 = 1 个独立维护单元，内置晶体管组有寿命）。 */
    CPU("computer_cabinet_cpu", 100),
    /** 存储柜：队列槽 +2。 */
    STORAGE("computer_cabinet_storage", 60),
    /** 电源柜（PSU）：已接电时 600 W/台，不计功耗。 */
    PSU("computer_cabinet_psu", 0),
    /** 散热柜：散热上限 +10 °C。 */
    FAN("computer_cabinet_fan", 40),
    /** 磁带柜：程序带预读 +10%/柜。 */
    TAPE("computer_cabinet_tape", 30),
    /** 读卡柜：唯一物品进出口（空白卡进 / 废卡出）。 */
    READER("computer_card_reader", 20);

    private final String blockId;
    private final int powerW;

    ComputerCabinetRole(String blockId, int powerW) {
        this.blockId = blockId;
        this.powerW = powerW;
    }

    /** 方块短 id（补 {@code unit_operations:}）。 */
    public String blockId() {
        return blockId;
    }

    /** 每台功耗 W（PSU 返回 0：它不计功耗，只供 600 W）。 */
    public int powerW() {
        return powerW;
    }

    /** 按方块短 id 查角色；未知返回 null。 */
    public static ComputerCabinetRole byBlockId(String shortId) {
        if (shortId == null) {
            return null;
        }
        for (ComputerCabinetRole r : values()) {
            if (r.blockId.equals(shortId)) {
                return r;
            }
        }
        return null;
    }
}

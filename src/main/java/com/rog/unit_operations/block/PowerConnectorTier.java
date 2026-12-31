/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>高压 / 特高压电力连接器的电压等级（纯枚举，无 MC 类型）</b> ——
 * 设计真值：{@code 预览/电力连接器-20261229/design.md} §2 规格总表。
 *
 * <table>
 *   <caption>冻结数值</caption>
 *   <tr><th>等级</th><th>额定 FE/t</th><th>单根导线最长</th><th>每连接器最多链接</th></tr>
 *   <tr><td>{@link #HV} 高压</td><td>16,384</td><td>24 格</td><td>6 条</td></tr>
 *   <tr><td>{@link #UHV} 特高压</td><td>65,536</td><td>48 格</td><td>4 条</td></tr>
 * </table>
 *
 * <p>🔴 分型：高压导线只认同 {@link #HV}，特高压导线只认同 {@link #UHV}；跨型建链被拒
 * （{@link PowerConnectorRules.Reject#TYPE_MISMATCH}）。
 */
public enum PowerConnectorTier {

    /** 高压电力连接器（{@code hv_connector}）：额定 16,384 FE/t · 导线 ≤ 24 格 · ≤ 6 链接。 */
    HV("hv", 16_384, 24, 6),

    /** 特高压电力连接器（{@code uhv_connector}）：额定 65,536 FE/t · 导线 ≤ 48 格 · ≤ 4 链接。 */
    UHV("uhv", 65_536, 48, 4);

    private final String id;
    private final int rated;
    private final int maxLength;
    private final int maxLinks;

    PowerConnectorTier(String id, int rated, int maxLength, int maxLinks) {
        this.id = id;
        this.rated = rated;
        this.maxLength = maxLength;
        this.maxLinks = maxLinks;
    }

    /** 短 id：{@code "hv"} / {@code "uhv"}（存档 / 同步包 / 提示键用）。 */
    public String id() {
        return id;
    }

    /** 额定输电（FE/t）：每连接器每刻抽 / 送上限。 */
    public int rated() {
        return rated;
    }

    /** 单根导线最长（格；两端连接器方块中心欧氏距离）。 */
    public int maxLength() {
        return maxLength;
    }

    /**
     * 每连接器最多链接条数（每端总容量额度；一次选点建链只占用其中 1 条，
     * 要连下一对需重新选点，不会自动连锁）。
     */
    public int maxLinks() {
        return maxLinks;
    }

    /** 按短 id 查等级（找不到返回 {@code null}）。 */
    public static PowerConnectorTier byId(String id) {
        if (id != null) {
            for (PowerConnectorTier t : values()) {
                if (t.id.equals(id)) {
                    return t;
                }
            }
        }
        return null;
    }
}

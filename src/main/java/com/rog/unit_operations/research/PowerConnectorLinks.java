/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.research;

import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;

import com.rog.unit_operations.block.PowerConnectorTier;

import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.saveddata.SavedData;

/**
 * <b>高压 / 特高压连接器链接表（每维一份 SavedData）</b> ——
 * 设计：{@code 预览/电力连接器-20261229/design.md} §5.1 建链规则。
 *
 * <ul>
 *   <li>无向去重：每条链接按两端坐标字典序规范化；同型（{@link PowerConnectorTier}）链接才合法；</li>
 *   <li>每端 ≤ 6 条（HV）/ 4 条（UHV），单根 ≤ 24 / 48 格 —— 校验在
 *       {@code PowerConnectorInteractions} 里走纯函数 {@code PowerConnectorRules.checkLink}；</li>
 *   <li>存档：{@code data/unit_operations_power_connector_links.dat}；</li>
 *   <li>拆连接器时由方块事件调用 {@link #removeAllAt(BlockPos)} 清链并掉落返还导线。</li>
 * </ul>
 */
public final class PowerConnectorLinks extends SavedData {

    /** 存档文件名。 */
    public static final String DATA_NAME = "unit_operations_power_connector_links";

    /** 一条无向链接（两端按坐标字典序规范化，带电压等级）。 */
    public record Link(BlockPos a, BlockPos b, PowerConnectorTier tier) {
        public Link {
            if (compare(a, b) > 0) {
                BlockPos t = a;
                a = b;
                b = t;
            }
        }

        /** 该链接是否包含某格。 */
        public boolean touches(BlockPos p) {
            return a.equals(p) || b.equals(p);
        }

        /** 另一端（不在这条链接上返回 null）。 */
        public BlockPos other(BlockPos p) {
            if (a.equals(p)) {
                return b;
            }
            return b.equals(p) ? a : null;
        }
    }

    private final Set<Link> links = new LinkedHashSet<>();

    /** 新存档。 */
    public PowerConnectorLinks() {
    }

    /** 按坐标字典序 x → y → z 比较。 */
    public static int compare(BlockPos a, BlockPos b) {
        if (a.getX() != b.getX()) {
            return Integer.compare(a.getX(), b.getX());
        }
        if (a.getY() != b.getY()) {
            return Integer.compare(a.getY(), b.getY());
        }
        return Integer.compare(a.getZ(), b.getZ());
    }

    /** 取该维度（世界）的链接存档。 */
    public static PowerConnectorLinks get(ServerLevel level) {
        return level.getDataStorage().computeIfAbsent(
                new SavedData.Factory<>(PowerConnectorLinks::new, PowerConnectorLinks::load),
                DATA_NAME);
    }

    /** 只读链接集合。 */
    public Set<Link> links() {
        return Collections.unmodifiableSet(links);
    }

    /** 某格的全部对端坐标（按链接插入顺序）。 */
    public List<BlockPos> peersOf(BlockPos pos) {
        List<BlockPos> out = new ArrayList<>();
        for (Link l : links) {
            BlockPos other = l.other(pos);
            if (other != null) {
                out.add(other);
            }
        }
        return out;
    }

    /** 某格的全部链接。 */
    public List<Link> linksOf(BlockPos pos) {
        List<Link> out = new ArrayList<>();
        for (Link l : links) {
            if (l.touches(pos)) {
                out.add(l);
            }
        }
        return out;
    }

    /** 某格已有链接数。 */
    public int degreeOf(BlockPos pos) {
        int n = 0;
        for (Link l : links) {
            if (l.touches(pos)) {
                n++;
            }
        }
        return n;
    }

    /** 两格之间的链接（没有返回 null）。 */
    public Link linkBetween(BlockPos a, BlockPos b) {
        for (Link l : links) {
            if (l.touches(a) && l.touches(b)) {
                return l;
            }
        }
        return null;
    }

    /** 两格是否已连接。 */
    public boolean isLinked(BlockPos a, BlockPos b) {
        return linkBetween(a, b) != null;
    }

    /** 添加链接（重复返回 false）。 */
    public boolean addLink(BlockPos a, BlockPos b, PowerConnectorTier tier) {
        boolean ok = links.add(new Link(a, b, tier));
        if (ok) {
            setDirty();
        }
        return ok;
    }

    /** 移除一条链接（不存在返回 false）。 */
    public boolean removeLink(BlockPos a, BlockPos b) {
        boolean ok = links.removeIf(l -> l.touches(a) && l.touches(b));
        if (ok) {
            setDirty();
        }
        return ok;
    }

    /** 移除某格的全部链接，返回被移除的链接（拆连接器 / 剪线返还导线用）。 */
    public List<Link> removeAllAt(BlockPos pos) {
        List<Link> removed = new ArrayList<>();
        var it = links.iterator();
        while (it.hasNext()) {
            Link l = it.next();
            if (l.touches(pos)) {
                it.remove();
                removed.add(l);
            }
        }
        if (!removed.isEmpty()) {
            setDirty();
        }
        return removed;
    }

    @Override
    public CompoundTag save(CompoundTag tag, HolderLookup.Provider registries) {
        ListTag list = new ListTag();
        for (Link l : links) {
            CompoundTag c = new CompoundTag();
            c.putIntArray("A", new int[] {l.a().getX(), l.a().getY(), l.a().getZ()});
            c.putIntArray("B", new int[] {l.b().getX(), l.b().getY(), l.b().getZ()});
            c.putString("Tier", l.tier() == null ? PowerConnectorTier.HV.id() : l.tier().id());
            list.add(c);
        }
        tag.put("Links", list);
        return tag;
    }

    /** 读回（坏条目宽容跳过）。 */
    public static PowerConnectorLinks load(CompoundTag tag, HolderLookup.Provider registries) {
        PowerConnectorLinks data = new PowerConnectorLinks();
        ListTag list = tag.getList("Links", Tag.TAG_COMPOUND);
        for (int i = 0; i < list.size(); i++) {
            CompoundTag c = list.getCompound(i);
            int[] a = c.getIntArray("A");
            int[] b = c.getIntArray("B");
            if (a.length == 3 && b.length == 3) {
                PowerConnectorTier tier = PowerConnectorTier.byId(c.getString("Tier"));
                if (tier == null) {
                    tier = PowerConnectorTier.HV;
                }
                data.links.add(new Link(new BlockPos(a[0], a[1], a[2]),
                        new BlockPos(b[0], b[1], b[2]), tier));
            }
        }
        return data;
    }
}

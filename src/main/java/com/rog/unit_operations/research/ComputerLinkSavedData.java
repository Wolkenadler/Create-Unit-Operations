/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.research;

import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.saveddata.SavedData;

import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;

/**
 * <b>计算设备新架构 v6 · 数据线 Links 存档（每维一份 SavedData）</b>。
 *
 * <p>只存数据接线柱（{@code unit_operations:data_connector}）之间建的双向去重链接表。
 * 存在各 {@link ServerLevel} 自己的 DataStorage：{@code data/unit_operations_computer_links.dat}。
 * <ul>
 *   <li>无向去重：每条链接按两端坐标字典序规范化；</li>
 *   <li>载入 / 区块加载时校验两端仍是数据接线柱（{@code unit_operations:data_connector}；
 *       由网络逻辑调用 {@link #removeLink(BlockPos, BlockPos)} 清掉失效条目）；</li>
 *   <li>拆接线器 / 爆炸 / 活塞时由方块事件调用 {@link #removeAllAt(BlockPos)} 并掉落返还数据线。</li>
 * </ul>
 */
public final class ComputerLinkSavedData extends SavedData {

    /** 存档文件名。 */
    public static final String DATA_NAME = "unit_operations_computer_links";

    /** 一条无向链接（两端按坐标字典序规范化）。 */
    public record Link(BlockPos a, BlockPos b) {
        public Link {
            if (compare(a, b) > 0) {
                BlockPos t = a;
                a = b;
                b = t;
            }
        }

        /** 该链接是否包含某柱。 */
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
    public ComputerLinkSavedData() {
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
    public static ComputerLinkSavedData get(ServerLevel level) {
        return level.getDataStorage().computeIfAbsent(
                new SavedData.Factory<>(ComputerLinkSavedData::new, ComputerLinkSavedData::load),
                DATA_NAME);
    }

    /** 只读链接集合。 */
    public Set<Link> links() {
        return Collections.unmodifiableSet(links);
    }

    /** 某柱的全部对端坐标。 */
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

    /** 某柱已有链接数。 */
    public int degreeOf(BlockPos pos) {
        int n = 0;
        for (Link l : links) {
            if (l.touches(pos)) {
                n++;
            }
        }
        return n;
    }

    /** 两柱是否已连接。 */
    public boolean isLinked(BlockPos a, BlockPos b) {
        return links.contains(new Link(a, b));
    }

    /** 添加链接（重复返回 false）。 */
    public boolean addLink(BlockPos a, BlockPos b) {
        boolean ok = links.add(new Link(a, b));
        if (ok) {
            setDirty();
        }
        return ok;
    }

    /** 移除一条链接（不存在返回 false）。 */
    public boolean removeLink(BlockPos a, BlockPos b) {
        boolean ok = links.remove(new Link(a, b));
        if (ok) {
            setDirty();
        }
        return ok;
    }

    /** 移除某柱的全部链接；返回移除条数（拆柱 / 剪线返还数据线用）。 */
    public int removeAllAt(BlockPos pos) {
        int removed = 0;
        var it = links.iterator();
        while (it.hasNext()) {
            if (it.next().touches(pos)) {
                it.remove();
                removed++;
            }
        }
        if (removed > 0) {
            setDirty();
        }
        return removed;
    }

    /** 转成纯图坐标集合（供 {@link ComputerCableGraph} 使用）。 */
    public Set<ComputerCableGraph.Link> toGraphLinks() {
        Set<ComputerCableGraph.Link> out = new LinkedHashSet<>();
        for (Link l : links) {
            out.add(new ComputerCableGraph.Link(
                    new ComputerCableGraph.Pos(l.a().getX(), l.a().getY(), l.a().getZ()),
                    new ComputerCableGraph.Pos(l.b().getX(), l.b().getY(), l.b().getZ())));
        }
        return out;
    }

    @Override
    public CompoundTag save(CompoundTag tag, HolderLookup.Provider registries) {
        ListTag list = new ListTag();
        for (Link l : links) {
            CompoundTag c = new CompoundTag();
            c.putIntArray("A", new int[] {l.a().getX(), l.a().getY(), l.a().getZ()});
            c.putIntArray("B", new int[] {l.b().getX(), l.b().getY(), l.b().getZ()});
            list.add(c);
        }
        tag.put("Links", list);
        return tag;
    }

    /** 读回（坏条目宽容跳过）。 */
    public static ComputerLinkSavedData load(CompoundTag tag, HolderLookup.Provider registries) {
        ComputerLinkSavedData data = new ComputerLinkSavedData();
        ListTag list = tag.getList("Links", Tag.TAG_COMPOUND);
        for (int i = 0; i < list.size(); i++) {
            CompoundTag c = list.getCompound(i);
            int[] a = c.getIntArray("A");
            int[] b = c.getIntArray("B");
            if (a.length == 3 && b.length == 3) {
                data.links.add(new Link(new BlockPos(a[0], a[1], a[2]),
                        new BlockPos(b[0], b[1], b[2])));
            }
        }
        return data;
    }
}

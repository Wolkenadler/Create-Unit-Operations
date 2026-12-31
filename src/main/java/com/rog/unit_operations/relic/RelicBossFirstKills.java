/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.relic;

import java.util.HashSet;
import java.util.Set;
import java.util.UUID;

import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.StringTag;
import net.minecraft.nbt.Tag;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.level.saveddata.SavedData;

/**
 * <b>Boss 首杀记账（SavedData）</b> —— “每名玩家每个 Boss 仅首杀一次”的唯一真源。
 *
 * <p>条目 = {@code <玩家 UUID>|<Boss key>}（Boss key 见 {@link RelicDrops#BOSS_KEYS}），
 * 存在主世界（overworld）的 {@code DataStorage}，存档名
 * {@code unit_operations_relic_boss_first_kills}（对应文件
 * {@code data/unit_operations_relic_boss_first_kills.dat}）。
 * <ul>
 *   <li>只记录由 {@code ServerPlayer} 击杀的首杀；无玩家击杀（环境 / 生物）不写记录、按重复规则掉落；</li>
 *   <li>同一玩家再次击杀同一 Boss → {@link #markFirstKill} 返回 {@code false}，走重复规则；</li>
 *   <li>旧存档首次安装后，该玩家第一次击杀算首杀（不补发历史击杀）。</li>
 * </ul>
 */
public final class RelicBossFirstKills extends SavedData {

    /** 存档名（DataStorage key）。 */
    public static final String DATA_NAME = "unit_operations_relic_boss_first_kills";
    /** NBT 列表键。 */
    private static final String TAG_FIRST_KILLS = "FirstKills";

    /** 已领取首杀的 {@code uuid|bossKey} 集合。 */
    private final Set<String> firstKills = new HashSet<>();

    /** 新存档。 */
    public RelicBossFirstKills() {
    }

    /** 取主世界共享的首杀记账（每名玩家的首杀是全服一次性事实，与维度无关）。 */
    public static RelicBossFirstKills get(MinecraftServer server) {
        return server.overworld().getDataStorage().computeIfAbsent(
                new SavedData.Factory<>(RelicBossFirstKills::new, RelicBossFirstKills::load),
                DATA_NAME);
    }

    /** 该玩家是否已经拿过这个 Boss 的首杀。 */
    public boolean hasFirstKill(UUID playerId, String bossKey) {
        return playerId != null && bossKey != null && this.firstKills.contains(key(playerId, bossKey));
    }

    /**
     * 尝试把“该玩家已首杀该 Boss”写入账本：
     * 首次 → 写入并 {@code setDirty()}，返回 {@code true}；已记录 / 参数非法 → 返回 {@code false}。
     */
    public boolean markFirstKill(UUID playerId, String bossKey) {
        if (playerId == null || !RelicDrops.isBossKey(bossKey)) {
            return false;
        }
        if (this.firstKills.add(key(playerId, bossKey))) {
            setDirty();
            return true;
        }
        return false;
    }

    /** 已登记的首杀条目数（只读，供调试 / 自测）。 */
    public int size() {
        return this.firstKills.size();
    }

    private static String key(UUID playerId, String bossKey) {
        return playerId + "|" + bossKey;
    }

    @Override
    public CompoundTag save(CompoundTag tag, HolderLookup.Provider registries) {
        ListTag list = new ListTag();
        for (String entry : this.firstKills) {
            list.add(StringTag.valueOf(entry));
        }
        tag.put(TAG_FIRST_KILLS, list);
        return tag;
    }

    /** 读档：缺失 / 损坏的条目直接跳过，不影响其他玩家。 */
    public static RelicBossFirstKills load(CompoundTag tag, HolderLookup.Provider registries) {
        RelicBossFirstKills data = new RelicBossFirstKills();
        ListTag list = tag.getList(TAG_FIRST_KILLS, Tag.TAG_STRING);
        for (int i = 0; i < list.size(); i++) {
            String entry = list.getString(i);
            int split = entry.indexOf('|');
            if (split <= 0 || split >= entry.length() - 1) {
                continue;
            }
            try {
                UUID playerId = UUID.fromString(entry.substring(0, split));
                String bossKey = entry.substring(split + 1);
                if (RelicDrops.isBossKey(bossKey)) {
                    data.firstKills.add(key(playerId, bossKey));
                }
            } catch (IllegalArgumentException ignored) {
                // 损坏条目：忽略
            }
        }
        return data;
    }
}

/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.research;

import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.StringTag;
import net.minecraft.nbt.Tag;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.saveddata.SavedData;

import java.util.ArrayList;
import java.util.List;

/**
 * <b>研究进度的世界级存档（ResearchState · 世界共享）</b>。
 *
 * <h2>存什么</h2>
 * 只存 {@link ResearchState} 的持久部分：已完成节点集合 + 研究队列
 * （节点 id / 进度 / 是否已扣卡）。空白卡 / 废卡 / FE / 温度在主机方块里，不在本存档。
 * <p>存在<b>主世界</b>的 {@code data/unit_operations_research.dat}（{@link #DATA_NAME}）：
 * 单人 / 好友服共用一棵树；玩家登录同步给客户端的口径由终端方块后续接。
 *
 * <h2>NBT 形状</h2>
 * <pre>
 *   Done:  [ "basic_computing", "chemical_engineering", … ]   （字符串列表）
 *   Queue: [ { Id: "zone_refiner", Progress: 0.37d, Paid: 1b }, … ] （复合标签列表）
 * </pre>
 * 根节点 {@code basic_computing} 在 {@link ResearchState#restore} 里保证补回；
 * 存档里的未知节点 id 会被宽容过滤，不因删过节点而整档读坏。
 */
public final class ResearchSavedData extends SavedData {

    /** 存档文件名（{@code data/unit_operations_research.dat}）。 */
    public static final String DATA_NAME = "unit_operations_research";

    private static final String TAG_DONE = "Done";
    private static final String TAG_QUEUE = "Queue";
    private static final String TAG_ID = "Id";
    private static final String TAG_PROGRESS = "Progress";
    private static final String TAG_PAID = "Paid";

    private ResearchState state;

    /** 新世界：只含起点。 */
    public ResearchSavedData(ResearchTree tree) {
        this.state = new ResearchState(tree);
    }

    private ResearchSavedData(ResearchState state) {
        this.state = state;
    }

    /** 当前进度（世界共享）。 */
    public ResearchState state() {
        return state;
    }

    /** 整份替换（重置命令 / 自测用）；标脏以落盘。 */
    public void setState(ResearchState newState) {
        this.state = newState == null ? new ResearchState(ResearchTree.bundled()) : newState;
        setDirty();
    }

    /** 取宿主世界的研究存档（任何维度都落到主世界那份上）。 */
    public static ResearchSavedData get(ServerLevel level) {
        return get(level.getServer());
    }

    /** 取服务器的研究存档。 */
    public static ResearchSavedData get(MinecraftServer server) {
        ServerLevel overworld = server.overworld();
        return overworld.getDataStorage().computeIfAbsent(
                new SavedData.Factory<>(
                        () -> new ResearchSavedData(ResearchTree.bundled()),
                        ResearchSavedData::load),
                DATA_NAME);
    }

    /** 存档读回（坏数据宽容交给 {@link ResearchState#restore}）。 */
    public static ResearchSavedData load(CompoundTag tag, HolderLookup.Provider registries) {
        ResearchTree tree = ResearchTree.bundled();
        List<String> done = new ArrayList<>();
        ListTag doneTag = tag.getList(TAG_DONE, Tag.TAG_STRING);
        for (int i = 0; i < doneTag.size(); i++) {
            done.add(doneTag.getString(i));
        }
        List<ResearchState.TaskSnap> queue = new ArrayList<>();
        ListTag qTag = tag.getList(TAG_QUEUE, Tag.TAG_COMPOUND);
        for (int i = 0; i < qTag.size(); i++) {
            CompoundTag t = qTag.getCompound(i);
            queue.add(new ResearchState.TaskSnap(
                    t.getString(TAG_ID), t.getDouble(TAG_PROGRESS), t.getBoolean(TAG_PAID)));
        }
        return new ResearchSavedData(
                ResearchState.restore(tree, new ResearchState.Snapshot(done, queue)));
    }

    @Override
    public CompoundTag save(CompoundTag tag, HolderLookup.Provider registries) {
        ResearchState.Snapshot snap = state.snapshot();
        ListTag doneTag = new ListTag();
        for (String id : snap.done()) {
            doneTag.add(StringTag.valueOf(id));
        }
        ListTag qTag = new ListTag();
        for (ResearchState.TaskSnap t : snap.queue()) {
            CompoundTag c = new CompoundTag();
            c.putString(TAG_ID, t.nodeId());
            c.putDouble(TAG_PROGRESS, t.progress());
            c.putBoolean(TAG_PAID, t.paid());
            qTag.add(c);
        }
        tag.put(TAG_DONE, doneTag);
        tag.put(TAG_QUEUE, qTag);
        return tag;
    }
}

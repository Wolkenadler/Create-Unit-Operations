/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.research;

import com.rog.unit_operations.UnitOperations;
import com.rog.unit_operations.network.ResearchSync;

import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.storage.WorldData;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;

/**
 * <b>创造模式 + 作弊世界：进入世界自动解锁全部科技</b>（2026-12-30 用户需求：
 * 「创造模式作弊进入世界默认解锁所有科技」）。
 *
 * <h2>判定（只认「创造 + 世界作弊」两个条件）</h2>
 * <ul>
 *   <li><b>创造</b>：{@code player.isCreative()}（{@code ServerPlayer} 覆写为
 *       {@code gameMode == CREATIVE}；生存 / 旁观 / 冒险均不是创造）；</li>
 *   <li><b>世界作弊</b>：{@code server.getWorldData().isAllowCommands()}（世界存档的
 *       {@code allowCommands} 标志，见 {@code WorldData#isAllowCommands()} /
 *       {@code PrimaryLevelData}；单人主机与多人服同口径）。</li>
 * </ul>
 * <p>不要求 OP 权限（不查 {@code hasPermissions(2)}），也<b>不</b>把 LAN
 * {@code allowCommandsForAllPlayers} 混进判定 —— 判定就是「玩家当前是创造 + 世界开了作弊」。
 * 普通生存 / 旁观 / 无作弊世界（{@code allowCommands=false}）一律<b>不触发</b>。
 *
 * <h2>⚠️ 多人服权衡（已知代价）</h2>
 * 研究进度是<b>世界共享</b>的单份存档（{@code data/unit_operations_research.dat}）。
 * 多人服的世界若 {@code allowCommands=true}，任何处于创造模式的玩家登录都会把<b>全服</b>
 * （包括生存玩家）的研究一次性解锁 —— 这是用「创造 + 世界作弊」作为条件的必然结果。
 * 若要只限单人主机，可再收紧 {@code server.isSingleplayer()}（本次按确认口径未加）；
 * 普通生存 / 无作弊世界不受影响；服主可关闭 allowCommands 或避免以创造模式进入来规避。
 *
 * <h2>触发点与线程</h2>
 * 只在 {@link PlayerEvent.PlayerLoggedInEvent}（玩家进入世界）处理，<b>不挂重生 / 换维度 /
 * 切模式事件，也绝不每 tick 检查</b>。登录事件在服务器线程触发，玩家此时已被加入在线列表
 * （{@code PlayerList.placeNewPlayer} 先 add 再 fire）⇒ 随后的广播会同步到本人与所有在线玩家。
 * 处理器只接 {@code ServerPlayer}（客户端 LocalPlayer 被挡），并显式检查
 * {@code server.isSameThread()} 与主世界就绪，客户端不跑。
 *
 * <h2>持久化 / 同步 / 幂等</h2>
 * <ol>
 *   <li>{@code state.unlockAll(tree)} 原地把全部节点标完成 + 清空队列；</li>
 *   <li>仅当返回 {@code > 0}：{@code data.setDirty()} 标脏落盘、
 *       {@code ResearchSync.broadcast(server)} 广播全量位掩码（所有在线客户端
 *       {@code ClientResearchCache} 立即更新）、给登录玩家一行提示；</li>
 *   <li>已全部完成时返回 0：<b>完全 no-op</b>（不标脏 / 不广播 / 不提示，不会刷屏）。</li>
 * </ol>
 * <p>不改配方门禁本身：服务端 {@code ResearchServerGate} / JEI 装饰器读的就是这份 done 集合，
 * 全完成后所有受门禁配方立即放行。{@code /unitoperations research unlock} 与
 * {@code research_tree} 数据不动。{@code /unitoperations research reset} 不特殊处理：
 * 重置后当次会话保持重置；若仍在创造 + 作弊世界，<b>下一次进入世界（登录）</b>会再次自动解锁。
 */
@EventBusSubscriber(modid = UnitOperations.MODID)
public final class CreativeResearchUnlock {

    /** 自动解锁提示 lang 键（zh_cn / en_us 成对；%s = 本次新解锁节点数）。 */
    public static final String MESSAGE_KEY =
            "message.unit_operations.research.creative_auto_unlock";

    private CreativeResearchUnlock() {
    }

    /** 纯判定：创造模式 + 世界开启作弊（allowCommands）同时成立才自动解锁；供离线自测真值表。 */
    public static boolean shouldAutoUnlock(boolean creative, boolean allowCommands) {
        return creative && allowCommands;
    }

    /**
     * 玩家登录（服务器侧）：创造模式 + 作弊世界 → 解锁整棵科技树。
     */
    @SubscribeEvent
    public static void onPlayerLoggedIn(PlayerEvent.PlayerLoggedInEvent event) {
        if (!(event.getEntity() instanceof ServerPlayer player)) {
            return; // 客户端 LocalPlayer / 非服务端实体：不执行
        }
        MinecraftServer server = player.getServer();
        if (server == null || !server.isSameThread() || server.overworld() == null) {
            return; // 空安全 + 只在服务端线程 / 主世界就绪时操作 SavedData 与广播
        }
        WorldData worldData = server.getWorldData();
        if (worldData == null
                || !shouldAutoUnlock(player.isCreative(), worldData.isAllowCommands())) {
            return; // 非创造 / 世界未开作弊：绝不自动解锁
        }
        ResearchTree tree = ResearchTree.bundled();
        ResearchSavedData data = ResearchSavedData.get(server);
        ResearchState state = data.state();
        int unlocked = state.unlockAll(tree);
        if (unlocked <= 0) {
            return; // 已全部完成：完全 no-op（不标脏 / 不广播 / 不提示）
        }
        data.setDirty();
        ResearchSync.broadcast(server);
        player.displayClientMessage(Component.translatable(MESSAGE_KEY, unlocked), false);
    }
}

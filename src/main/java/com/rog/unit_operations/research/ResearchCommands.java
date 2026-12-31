/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.research;

import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import com.mojang.brigadier.suggestion.SuggestionProvider;

import com.rog.unit_operations.network.ResearchSync;

import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.neoforged.neoforge.event.RegisterCommandsEvent;

import java.util.ArrayList;
import java.util.List;

/**
 * <b>研究命令：{@code /unitoperations research …}</b>（概念稿「测试命令 · 设计层面」）。
 *
 * <pre>
 *   /unitoperations research unlock &lt;node&gt;   解锁单个节点（写世界共享 SavedData；需 OP）
 *   /unitoperations research reset           重置研发进度（世界级；需 OP）
 *   /unitoperations research status          查看已完成 / 可研究 / 队列（所有人可用）
 * </pre>
 *
 * <p>在 {@code RegisterCommandsEvent}（游戏总线）里注册；挂载点见 {@code UnitOperations} 构造器。
 * 命令本身只读写 {@link ResearchSavedData}（{@link ResearchState} 的持久部分），
 * 不碰主机方块的瞬时缓冲（FE / 卡 / 温度）。
 */
public final class ResearchCommands {

    private ResearchCommands() {
    }

    /** 节点 id 补全。 */
    private static final SuggestionProvider<CommandSourceStack> NODE_SUGGESTIONS = (ctx, builder) -> {
        ResearchTree tree = ResearchTree.bundled();
        List<String> ids = new ArrayList<>();
        for (ResearchNode n : tree.nodes().values()) {
            if (!n.root() && !ResearchSavedData.get(ctx.getSource().getServer()).state().isDone(n.id())) {
                ids.add(n.id());
            }
        }
        return SharedSuggestionProvider.suggest(ids, builder);
    };

    /** 挂到 {@code RegisterCommandsEvent}（在 mod 构造器里 {@code NeoForge.EVENT_BUS.addListener}）。 */
    public static void register(RegisterCommandsEvent event) {
        CommandDispatcher<CommandSourceStack> dispatcher = event.getDispatcher();
        LiteralArgumentBuilder<CommandSourceStack> research = Commands.literal("research")
                .then(Commands.literal("unlock")
                        .requires(src -> src.hasPermission(2))
                        .then(Commands.argument("node", StringArgumentType.word())
                                .suggests(NODE_SUGGESTIONS)
                                .executes(ctx -> unlock(ctx.getSource(),
                                        StringArgumentType.getString(ctx, "node")))))
                .then(Commands.literal("reset")
                        .requires(src -> src.hasPermission(2))
                        .executes(ctx -> reset(ctx.getSource())))
                .then(Commands.literal("status")
                        .executes(ctx -> status(ctx.getSource())));
        dispatcher.register(Commands.literal("unitoperations").then(research));
    }

    private static ResearchSavedData data(CommandSourceStack source) {
        MinecraftServer server = source.getServer();
        ServerLevel overworld = server.overworld();
        return ResearchSavedData.get(overworld);
    }

    private static int unlock(CommandSourceStack source, String nodeId) {
        ResearchTree tree = ResearchTree.bundled();
        ResearchNode node = tree.node(nodeId);
        if (node == null) {
            source.sendFailure(Component.literal("未知研究节点：" + nodeId + "（共 " + tree.nodeCount() + " 个节点，含起点）"));
            return 0;
        }
        ResearchSavedData data = data(source);
        ResearchState state = data.state();
        if (state.isDone(nodeId)) {
            Component msg = Component.literal("节点已完成，无需重复解锁：")
                    .append(ResearchText.title(node))
                    .append(Component.literal("（" + nodeId + "）"));
            source.sendSuccess(() -> msg, false);
            return 1;
        }
        state.markDone(nodeId);
        // 清掉队列里同 id 的任务（命令直接解锁的节点不该还排着队）
        state.forceRemoveQueued(nodeId);
        data.setDirty();
        ResearchSync.broadcast(source.getServer());
        Component msg = Component.literal("已解锁研究节点：")
                .append(ResearchText.title(node))
                .append(Component.literal("（" + nodeId + "）→ 放行 " + node.recipes().size() + " 条配方"));
        source.sendSuccess(() -> msg, true);
        return 1;
    }

    private static int reset(CommandSourceStack source) {
        ResearchTree tree = ResearchTree.bundled();
        ResearchSavedData data = data(source);
        data.setState(new ResearchState(tree));
        ResearchSync.broadcast(source.getServer());
        Component msg = Component.literal("研究进度已重置：仅保留起点「")
                .append(ResearchText.title(tree.root()))
                .append(Component.literal("」，可研究 " + tree.readyNodes(data.state().done()).size() + " 个节点"));
        source.sendSuccess(() -> msg, true);
        return 1;
    }

    private static int status(CommandSourceStack source) {
        ResearchTree tree = ResearchTree.bundled();
        ResearchState state = data(source).state();
        MutableComponent msg = Component.literal("研究进度：已完成 " + state.researchDoneCount()
                + "/" + tree.researchCount());
        List<ResearchNode> doneNodes = new ArrayList<>();
        for (String id : state.done()) {
            ResearchNode n = tree.node(id);
            if (n != null && !n.root()) {
                doneNodes.add(n);
            }
        }
        if (!doneNodes.isEmpty()) {
            msg.append(Component.literal("（"));
            for (int i = 0; i < doneNodes.size(); i++) {
                if (i > 0) {
                    msg.append(Component.literal("、"));
                }
                msg.append(ResearchText.title(doneNodes.get(i)));
            }
            msg.append(Component.literal("）"));
        }
        List<ResearchNode> ready = new ArrayList<>();
        for (String id : tree.readyNodes(state.done())) {
            if (state.queuedIndex(id) < 0) {
                ResearchNode n = tree.node(id);
                if (n != null) {
                    ready.add(n);
                }
            }
        }
        msg.append(Component.literal("；可研究 " + ready.size() + " 个"));
        if (!ready.isEmpty()) {
            msg.append(Component.literal("（"));
            for (int i = 0; i < ready.size(); i++) {
                if (i > 0) {
                    msg.append(Component.literal("、"));
                }
                msg.append(ResearchText.title(ready.get(i)));
            }
            msg.append(Component.literal("）"));
        }
        msg.append(Component.literal("；队列 " + state.queueSize() + " 项"));
        Component out = msg;
        source.sendSuccess(() -> out, false);
        return 1;
    }
}

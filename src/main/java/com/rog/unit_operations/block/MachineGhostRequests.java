/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import java.util.concurrent.ConcurrentLinkedQueue;

import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.level.Level;

/**
 * <b>公共侧的「请显示这台机器的虚影」请求队列</b>。
 *
 * <h2>🔴 为什么需要它，而不是方块类直接调客户端类</h2>
 * 四个中控台方块（19 工位 / 分选 / 磁压 / 两台池子）都是<b>公共代码</b>：
 * 专服也会加载它们。如果 {@code onPlace} 里直接写
 * {@code MachineGhostClient.request(...)}，专服常量池就会去解析
 * {@code net.minecraft.client.*} ⇒ {@code NoClassDefFoundError}
 * （栈顶看起来与客户端毫无关系 —— 本工程 {@code ClientSetup} 的类 javadoc 记过这个坑）。
 *
 * <p>所以公共侧只往一个队列里塞 {@code (维度, 坐标)} 就结束；
 * 真正「这坐标是哪台机器 / 缺哪些格 / 怎么画」全部留在
 * {@code client/MachineGhostClient}（带 {@code value = Dist.CLIENT}，专服不加载）。
 *
 * <h2>🔴 为什么只在客户端入队</h2>
 * 原版的 {@code Block.onPlace} 只在<b>服务端</b>调用
 * （{@code LevelChunk#setBlockState} 里那句 {@code if (!this.level.isClientSide ...)}）。
 * 这里保留 {@code level.isClientSide} 闸门，是为了让以后任何「只在客户端发生」的
 * 触发路径（例如右键重显）可以复用同一队列，而服务端永远不积压。
 *
 * <h2>🔴 队列为什么可以无界</h2>
 * 客户端每个 tick 都会 {@link #poll(ResourceKey)} 抽干；一次放置最多入队一条。
 * 它不跨会话、不落盘，也不会把 {@code Level} 引用长期留住 ——
 * 存的只有维度 key 与不可变坐标。
 */
public final class MachineGhostRequests {

    private MachineGhostRequests() {
    }

    /**
     * @param dimension 请求发生的维度
     * @param pos       中控台坐标（已 immutable）
     */
    private record Request(ResourceKey<Level> dimension, BlockPos pos) {
    }

    /** 跨线程安全：入队可能在主线程之外的服务端路径上发生（本项目当前没有，但保持契约）。 */
    private static final ConcurrentLinkedQueue<Request> QUEUE = new ConcurrentLinkedQueue<>();

    /**
     * <b>登记一次「请显示虚影」请求</b>（非客户端 / null 入参直接忽略）。
     *
     * @param level 发生放置的世界
     * @param pos   中控台坐标
     */
    public static void request(Level level, BlockPos pos) {
        if (level == null || pos == null || !level.isClientSide) {
            return;
        }
        QUEUE.offer(new Request(level.dimension(), pos.immutable()));
    }

    /**
     * <b>取出下一条属于该维度的请求</b>（客户端 tick 调用）。
     *
     * <p>不属于该维度的旧请求会被顺手丢弃：客户端同一时刻只有一个
     * {@code ClientLevel}，留着也永远不会有人消费。
     *
     * @param dimension 当前客户端维度
     * @return 坐标；队列空 / 没有该维度的请求 ⇒ {@code null}
     */
    public static BlockPos poll(ResourceKey<Level> dimension) {
        if (dimension == null) {
            return null;
        }
        Request request;
        while ((request = QUEUE.poll()) != null) {
            if (dimension.equals(request.dimension())) {
                return request.pos();
            }
        }
        return null;
    }
}

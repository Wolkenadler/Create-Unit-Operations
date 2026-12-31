/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.bootstrap;

import com.mojang.serialization.Codec;
import com.rog.unit_operations.UnitOperations;

import net.minecraft.core.component.DataComponentType;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.tags.ItemTags;
import net.minecraft.world.item.ItemStack;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

import java.util.ArrayList;
import java.util.List;

/**
 * <b>连弩运行态的数据组件（R5 §6.5 / §9.3，R6 沿用）</b> —— 两个组件：
 * <ul>
 *   <li>{@code unit_operations:magazine}：有序弹匣 {@link Magazine}（每项 1 支、FIFO 顺序），
 *       <b>持久 + 网络同步</b>；</li>
 *   <li>{@code unit_operations:repeater_state}：连弩状态机 {@link RepeaterState}
 *       （{@link RepeaterPhase} + 下一次可发射的游戏刻），<b>只网络同步、不持久</b>
 *       ⇒ 重登 / 重载自动回 {@code IDLE}，不会卡在“装填中”。</li>
 * </ul>
 *
 * <p>🔴 与 {@link ModDataComponents} 分开登记：既有四个组件（气瓶 / 档位 / 层号 / 电量）的语义不动。
 * 必须在连弩物品注册<b>之前</b>把本注册器挂到 mod 总线（{@link ModRangedGear#register} 先调
 * {@link #register} 再挂物品注册器），否则连弩的默认组件工厂取不到组件类型。
 *
 * <p>🔴 名字区分：物品 {@code repeating_crossbow_magazine}（连弩弹匣，合成材料）与这里的
 * 数据组件 {@code unit_operations:magazine}（连弩物品栈里当前装着的箭）是两回事。
 *
 * <p>🔴 读取一律走 {@link #sanitizeMagazine(List, int)}：截断到该档容量、过滤空栈 / 非
 * {@code #minecraft:arrows}、每项 {@code copyWithCount(1)}，防外部数据写入超长或非箭物品。
 */
public final class ModRangedComponents {

    /** 工具类，不许实例化。 */
    private ModRangedComponents() {
    }

    /** 连弩组件注册器（数据组件类型注册表）。 */
    public static final DeferredRegister.DataComponents RANGED_COMPONENTS =
            DeferredRegister.createDataComponents(Registries.DATA_COMPONENT_TYPE, UnitOperations.MODID);

    /** 网络解码允许的弹匣列表上限（远大于最大容量 11，只防恶意 / 损坏数据包；读档后仍会按档位截断）。 */
    public static final int MAX_SERIALIZED_ROUNDS = 64;

    // ══════════════════════════════════════════════════════════════════
    //  状态机三态（R5 §6.5）
    // ══════════════════════════════════════════════════════════════════

    /** 连弩使用态：空闲 / 装填中 / 连发中。 */
    public enum RepeaterPhase {
        /** 空闲：本次按住不做任何事；松开后再次右键才重新进入装填或连发。 */
        IDLE,
        /** 装填中：经过 R_eff 刻后从背包扫箭填入弹匣。 */
        RELOADING,
        /** 连发中：每 I 刻从弹匣队首取箭发射，空仓即停。 */
        FIRING;

        /** 按序数还原；越界回落 {@link #IDLE}（防损坏数据）。 */
        public static RepeaterPhase byOrdinal(int ordinal) {
            RepeaterPhase[] values = values();
            return ordinal >= 0 && ordinal < values.length ? values[ordinal] : IDLE;
        }
    }

    /**
     * 连弩运行态：{@code (phase, nextShotGameTick)}。
     * <p>{@code nextShotGameTick} 只在 {@code FIRING} 有意义：{@code level.getGameTime() >= nextShotGameTick}
     * 时打下一发。{@code IDLE} 恒为 {@link #IDLE}。
     */
    public record RepeaterState(RepeaterPhase phase, long nextShotGameTick) {

        /** 默认态（非持久组件缺失时的回落值）。 */
        public static final RepeaterState IDLE = new RepeaterState(RepeaterPhase.IDLE, 0L);

        public RepeaterState {
            phase = phase == null ? RepeaterPhase.IDLE : phase;
        }

        /** 是否处于装填中。 */
        public boolean isReloading() {
            return phase == RepeaterPhase.RELOADING;
        }

        /** 是否处于连发中。 */
        public boolean isFiring() {
            return phase == RepeaterPhase.FIRING;
        }

        /** 网络同步：1 字节状态序数 + varint long 下一发射刻。 */
        public static final StreamCodec<FriendlyByteBuf, RepeaterState> STREAM_CODEC = StreamCodec.of(
                (buf, state) -> {
                    buf.writeByte(state.phase().ordinal());
                    buf.writeVarLong(state.nextShotGameTick());
                },
                buf -> new RepeaterState(RepeaterPhase.byOrdinal(buf.readByte() & 0xFF), buf.readVarLong()));
    }

    // ══════════════════════════════════════════════════════════════════
    //  弹匣（有序、不可变包一层）
    // ══════════════════════════════════════════════════════════════════

    /**
     * 弹匣内容：有序、每项数量 1、FIFO 发射顺序。
     * <p>构造时 {@code List.copyOf} 固定列表本身；列表里的 {@link ItemStack} 由读写方按
     * {@code copyWithCount(1)} 保证不共享可变实例。
     */
    public record Magazine(List<ItemStack> rounds) {

        /** 空弹匣。 */
        public static final Magazine EMPTY = new Magazine(List.of());

        public Magazine {
            rounds = rounds == null ? List.of() : List.copyOf(rounds);
        }

        /** 当前弹数。 */
        public int size() {
            return rounds.size();
        }

        /** 是否为空。 */
        public boolean isEmpty() {
            return rounds.isEmpty();
        }

        /** 持久化：{@code ItemStack.CODEC.listOf()}（只应写入非空、数量 1 的箭）。 */
        public static final Codec<Magazine> CODEC =
                ItemStack.CODEC.listOf().xmap(Magazine::new, Magazine::rounds);

        /** 网络同步：{@code ItemStack.OPTIONAL_STREAM_CODEC} 列表（逐项带完整组件）。 */
        public static final StreamCodec<RegistryFriendlyByteBuf, Magazine> STREAM_CODEC =
                ItemStack.OPTIONAL_STREAM_CODEC.apply(ByteBufCodecs.list(MAX_SERIALIZED_ROUNDS))
                        .map(Magazine::new, Magazine::rounds);
    }

    // ══════════════════════════════════════════════════════════════════
    //  组件类型
    // ══════════════════════════════════════════════════════════════════

    /** <b>弹匣</b>（{@code unit_operations:magazine}）—— 持久 + 同步。 */
    public static final DeferredHolder<DataComponentType<?>, DataComponentType<Magazine>> MAGAZINE =
            RANGED_COMPONENTS.registerComponentType("magazine",
                    b -> b.persistent(Magazine.CODEC)
                            .networkSynchronized(Magazine.STREAM_CODEC));

    /**
     * <b>连弩状态</b>（{@code unit_operations:repeater_state}）—— 只同步、不持久。
     * <p>不写 {@code persistent}：存档 / 重载后组件缺失 ⇒ {@link #stateOf} 回落 {@link RepeaterState#IDLE}。
     */
    public static final DeferredHolder<DataComponentType<?>, DataComponentType<RepeaterState>> REPEATER_STATE =
            RANGED_COMPONENTS.registerComponentType("repeater_state",
                    b -> b.networkSynchronized(RepeaterState.STREAM_CODEC));

    // ══════════════════════════════════════════════════════════════════
    //  安全读写帮手（连弩物品 / 客户端 predicate / 工具提示共用）
    // ══════════════════════════════════════════════════════════════════

    /** 是否为可装填 / 可发射的箭（读 {@code #minecraft:arrows}，含 4 种特殊箭；不含烟花）。 */
    public static boolean isArrowAmmo(ItemStack stack) {
        return stack != null && !stack.isEmpty() && stack.is(ItemTags.ARROWS);
    }

    /**
     * 把任意来源的弹匣列表清洗成可安全使用的形式：截断到 {@code capacity}、跳过 null / 空栈 /
     * 非箭物品、每项 {@code copyWithCount(1)}。返回不可变列表。
     */
    public static List<ItemStack> sanitizeMagazine(List<ItemStack> rounds, int capacity) {
        if (rounds == null || rounds.isEmpty() || capacity <= 0) {
            return List.of();
        }
        List<ItemStack> out = new ArrayList<>(Math.min(rounds.size(), capacity));
        for (ItemStack round : rounds) {
            if (out.size() >= capacity) {
                break;
            }
            if (isArrowAmmo(round)) {
                out.add(round.copyWithCount(1));
            }
        }
        return List.copyOf(out);
    }

    /** 读物品栈上的原始弹匣（未清洗；缺省空列表）。业务读取请再走 {@link #sanitizeMagazine}。 */
    public static List<ItemStack> magazineOf(ItemStack stack) {
        Magazine magazine = stack.get(MAGAZINE.get());
        return magazine == null ? List.of() : magazine.rounds();
    }

    /** 读并清洗到该档容量（连弩的实际弹匣）。 */
    public static List<ItemStack> sanitizedMagazineOf(ItemStack stack, int capacity) {
        return sanitizeMagazine(magazineOf(stack), capacity);
    }

    /** 写弹匣（先清洗再 copy 进不可变 {@link Magazine}）。 */
    public static void writeMagazine(ItemStack stack, List<ItemStack> rounds, int capacity) {
        List<ItemStack> clean = sanitizeMagazine(rounds, capacity);
        stack.set(MAGAZINE.get(), clean.isEmpty() ? Magazine.EMPTY : new Magazine(clean));
    }

    /** 读连弩状态（缺省 {@link RepeaterState#IDLE}）。 */
    public static RepeaterState stateOf(ItemStack stack) {
        RepeaterState state = stack.get(REPEATER_STATE.get());
        return state == null ? RepeaterState.IDLE : state;
    }

    /** 写连弩状态；{@code IDLE} 一律写回默认 {@link RepeaterState#IDLE}（下一发射刻清零）。 */
    public static void setState(ItemStack stack, RepeaterPhase phase, long nextShotGameTick) {
        stack.set(REPEATER_STATE.get(), phase == RepeaterPhase.IDLE
                ? RepeaterState.IDLE
                : new RepeaterState(phase, nextShotGameTick));
    }

    /**
     * 把数据组件挂到 mod 事件总线。<b>由 {@link ModRangedGear#register} 在连弩物品注册前调用一次。</b>
     *
     * @param modBus mod 事件总线（<b>不是</b> {@code NeoForge.EVENT_BUS}）
     */
    public static void register(IEventBus modBus) {
        RANGED_COMPONENTS.register(modBus);
    }
}

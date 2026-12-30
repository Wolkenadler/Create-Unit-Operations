/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.menu;

import java.util.List;

import com.rog.unit_operations.bootstrap.SmartPipeFilterFluids;

import com.simibubi.create.content.fluids.pipes.SmartFluidPipeBlockEntity;
import com.simibubi.create.foundation.blockEntity.behaviour.filtering.FilteringBehaviour;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.DataSlot;
import net.minecraft.world.item.ItemStack;

/**
 * <b>智能流体管道「过滤哪种液体」菜单</b> —— 与分离器那块面板<b>同一套外壳</b>
 * （无物品槽 + 一个滑块 + 读数 + 关闭键），只是清单与调色板不同。
 *
 * <h2>🔴 怎么挂上来的（不是方块右键）</h2>
 * 智能管道是 <b>Create 的方块</b>，我们不 mixin 它（工程铁律）。
 * 挂载点是我们自己的 {@code bootstrap/SmartPipeFilterInteraction}：
 * <b>潜行 + 空手/非扳手 + 右键</b>时，Create 的 {@code ValueSettingsInputHandler.canInteract}
 * 第一句就把潜行排除掉 ⇒ 它对整段 {@code onBlockActivated} 直接放行 ⇒
 * 我们的事件钩子拿得到。判断与执行全在那个类里。
 *
 * <h2>🔴 写回：把"哪种液体"编码成"那只液体对应的桶物品"</h2>
 * Create 的 {@code FilteringBehaviour} <b>只存一只 {@code ItemStack}</b>
 * （它没有流体字段）⇒ 我们写的就是 {@code new ItemStack(ModItems.XXX_BUCKET.get())}
 * （见 {@link SmartPipeFilterFluids#bucketStack(int)}）。
 * {@code setFilter} 内部自己会 {@code setChanged()} + {@code sendData()}
 * （javap 现核：{@code FilteringBehaviour#setFilter(ItemStack)} 的字节码末尾就是这两句），
 * 所以这里<b>不用</b>再补同步。
 *
 * <h2>🔴🔴 当前选中的是哪一个 —— 保守做法：原版 {@link DataSlot}</h2>
 * <b>能确定的事实</b>：我们在<b>服务端</b>读 {@code FilteringBehaviour#getFilter()}
 * 一定是对的（那就是真值源）。
 * <b>不确定的事实</b>：<b>客户端</b>能不能直接读 Create 的 BE 副本上的
 * {@code getFilter()}（那是 Create 自己的同步链路，没有实机验证过）。
 * ⇒ 按用户口径走<b>保守做法</b>：用原版 {@code AbstractContainerMenu#addDataSlot}
 * 每 tick 同步一个"由那只物品派生的下标"。
 * <ul>
 *   <li>它是<b>纯原版机制、零新网络包</b>（工程里 {@code RegisterPayloadHandlersEvent} /
 *       {@code CustomPacketPayload} 命中 0 条 —— 能不加包就不加包）；</li>
 *   <li>初始值<b>一定会到客户端</b>：{@code ServerPlayer} 开菜单时
 *       {@code setSynchronizer} → {@code sendAllDataToRemote()} 会把每个 dataSlot 的
 *       {@code get()} 写进 {@code remoteDataSlots} 并<b>随开屏包一起发</b>
 *       （javap 现核 {@code AbstractContainerMenu.sendAllDataToRemote} 第 41-48 行）；</li>
 *   <li>之后每 tick {@code broadcastChanges()} 比对，变了才发差分包
 *       ⇒ <b>稳态开销 = 每 tick 一次 4 元素线性查找</b>（菜单只在玩家开着界面时存在）。</li>
 * </ul>
 * 🔸 <b>如实记（取舍）</b>：如果哪天实机验证了"客户端能直接读
 * {@code FilteringBehaviour#getFilter()}"，这块可以简化成<b>直接读 BE</b>、
 * 删掉 dataSlot 与 {@link #clientSelected} —— 那时唯一要动的是
 * {@link #selectedIndex()} 与构造器里那一句 {@code addDataSlot}。
 * 现在<b>不</b>这么写：没验证过的东西不许当事实用（本工程栽过"客户端不同步"）。
 *
 * <h2>🔴 无物品槽 ⇒ 那几条槽位契约都不适用</h2>
 * 没有 {@code Slot} ⇒ {@link #quickMoveStack} 恒 {@link ItemStack#EMPTY}，
 * 也没有 tooltip 可丢。
 */
public class SmartPipeFilterMenu extends AbstractContainerMenu implements FluidChoiceTarget {

    /**
     * 那只智能管道（<b>可能为 null</b>：客户端、且那一格的 BE 还没到 / 已卸载时）。
     */
    private final SmartFluidPipeBlockEntity pipe;

    /** 那只智能管道的位置（{@link #stillValid} 与重新取 BE 都靠它）。 */
    private final BlockPos pos;

    /**
     * <b>客户端</b>那份"当前选中项的派生下标"（{@code -1} = 没选 / 还没收到同步）。
     * <p>🔴 只在客户端有意义；服务端一律读真值源（见 {@link #selectedIndex()}）。
     */
    private int clientSelected = -1;

    /**
     * <b>服务端构造</b>：从那只智能管道造一个菜单。
     *
     * @param windowId  容器窗口号
     * @param inventory 玩家的背包
     * @param pipe      那只智能管道（非 null）
     */
    public SmartPipeFilterMenu(int windowId, Inventory inventory, SmartFluidPipeBlockEntity pipe) {
        this(windowId, inventory, pipe.getBlockPos(), pipe);
    }

    /**
     * <b>客户端构造</b>：只从一个 {@code BlockPos} 复原。
     *
     * <p>🔴 读的顺序必须与服务端写的顺序逐字一致（见 {@code ModMenus#openSmartPipeFilter}）。
     *
     * @param windowId  容器窗口号
     * @param inventory 玩家背包
     * @param buf       服务端写过来的那一段（只有一个 BlockPos）
     */
    public SmartPipeFilterMenu(int windowId, Inventory inventory, RegistryFriendlyByteBuf buf) {
        this(windowId, inventory, buf.readBlockPos(), null);
    }

    /**
     * 真正的构造器（上面两个公开构造器都落到这里）。
     *
     * @param pipe 服务端那条路传进来的 BE；客户端传 {@code null} ⇒ 在这里从 level 捞
     */
    private SmartPipeFilterMenu(int windowId, Inventory inventory, BlockPos pos,
                                SmartFluidPipeBlockEntity pipe) {
        super(ModMenus.SMART_PIPE_FILTER.get(), windowId);
        this.pos = pos;
        this.pipe = pipe != null ? pipe
                : (inventory.player.level().getBlockEntity(pos)
                        instanceof SmartFluidPipeBlockEntity found ? found : null);
        // 🔴 唯一的同步通道（原版机制）：get() 在服务端被 broadcastChanges 每 tick 读一次，
        //    set() 在客户端被 ClientboundContainerSetDataPacket 写回。
        addDataSlot(new DataSlot() {
            @Override
            public int get() {
                return serverSelectedIndex();
            }

            @Override
            public void set(int value) {
                clientSelected = value;
            }
        });
    }

    // ── FluidChoiceTarget ────────────────────────────────────────────────

    @Override
    public int count() {
        return SmartPipeFilterFluids.count();
    }

    @Override
    public List<ResourceLocation> options() {
        return SmartPipeFilterFluids.options();
    }

    /**
     * <b>当前选中的是第几个</b> —— 客户端读同步过来的 {@link #clientSelected}，
     * 服务端读 Create 的真值源（见类 javadoc 的取舍说明）。
     */
    @Override
    public int selectedIndex() {
        SmartFluidPipeBlockEntity live = livePipe();
        if (live == null || live.getLevel() == null || live.getLevel().isClientSide) {
            return this.clientSelected;
        }
        return SmartPipeFilterFluids.indexOfFilterItem(filterOf(live));
    }

    /**
     * <b>选中第 {@code index} 种液体</b>（屏幕把下标当"按钮号"发过来；只在服务端做动作）。
     *
     * <p>🔴 写的是那只液体<b>对应的桶物品</b>（Create 只认物品，见类 javadoc）。
     *
     * @param index 目标下标
     */
    @Override
    public void select(int index) {
        SmartFluidPipeBlockEntity live = livePipe();
        if (live == null) {
            return;
        }
        ItemStack bucket = SmartPipeFilterFluids.bucketStack(index);
        if (bucket.isEmpty()) {
            return;
        }
        FilteringBehaviour filter = live.getBehaviour(FilteringBehaviour.TYPE);
        if (filter == null) {
            return;                            // 理论上到不了（BE 构造期必加这个行为）
        }
        // 🔴 这个 Direction 参数被 Create 的实现<b>直接丢掉</b>（javap 现核：
        //    setFilter(Direction, ItemStack) 的字节码只有一句
        //    `return this.setFilter(stack);`）—— 传 NORTH 只是为了走"任务指定的那个签名"，
        //    它<b>不</b>表示"只对上北面生效"。
        filter.setFilter(Direction.NORTH, bucket);
        // setFilter 内部已经 setChanged() + sendData()（javap 现核），这里不再补。
    }

    // ── 读写那只管道 ──────────────────────────────────────────────────────

    /** @return 那一格里<b>还是</b>这只 BE 时的它；否则（拆了 / 换人了 / 没同步到）{@code null}。 */
    private SmartFluidPipeBlockEntity livePipe() {
        if (this.pipe == null || this.pipe.getLevel() == null) {
            return null;
        }
        return this.pipe.getLevel().getBlockEntity(this.pos) == this.pipe ? this.pipe : null;
    }

    /** @return 过滤器里那只物品（没有行为 / 空 ⇒ {@link ItemStack#EMPTY}）。 */
    private static ItemStack filterOf(SmartFluidPipeBlockEntity live) {
        FilteringBehaviour filter = live.getBehaviour(FilteringBehaviour.TYPE);
        return filter == null ? ItemStack.EMPTY : filter.getFilter();
    }

    /**
     * <b>喂给 {@link DataSlot#get()} 的那个 int</b>（只在服务端被调）。
     *
     * <p>🔴 它 <b>= {@link #selectedIndex()}</b>（客户端与服务端必须是同一套下标语义，
     * 否则"界面看到的 ≠ 机器设的"）。
     */
    private int serverSelectedIndex() {
        return selectedIndex();
    }

    // ── 契约 ──────────────────────────────────────────────────────────────

    /**
     * <b>滑块选定了某一档</b>（屏幕发过来的按钮号 = 下标；只在服务端做动作）。
     *
     * @param player   谁点的（本方法不用它）
     * @param buttonId 目标下标
     * @return 这次点击算不算被处理了（越界 / 那只管道没了 ⇒ false，不退化成静默改 0）
     */
    @Override
    public boolean clickMenuButton(Player player, int buttonId) {
        if (buttonId < 0 || buttonId >= count() || livePipe() == null) {
            return false;
        }
        select(buttonId);
        return true;
    }

    /** @return 界面还该不该开着（拆了 / 走远了就关）。 */
    @Override
    public boolean stillValid(Player player) {
        SmartFluidPipeBlockEntity live = livePipe();
        if (live == null) {
            return false;
        }
        return player.distanceToSqr(this.pos.getX() + 0.5D, this.pos.getY() + 0.5D,
                this.pos.getZ() + 0.5D) <= 64.0D;
    }

    /**
     * <b>Shift + 点击</b> —— 本面板一个槽都没有 ⇒ 永远搬不动东西。
     *
     * @param player 谁在搬
     * @param index  被点击的那个槽的菜单下标
     * @return 恒 {@link ItemStack#EMPTY}（＝没搬）
     */
    @Override
    public ItemStack quickMoveStack(Player player, int index) {
        return ItemStack.EMPTY;
    }
}

/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.menu;

import java.util.ArrayList;
import java.util.List;

import com.rog.unit_operations.blockentity.GasSmartPipeBlockEntity;
import com.rog.unit_operations.gas.network.GasSmartPipeFilter;

import net.minecraft.core.BlockPos;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.DataSlot;
import net.minecraft.world.item.ItemStack;

/**
 * <b>智能气体管「过滤哪种气体」菜单</b> —— 与分离器 / 智能流体管道<b>同一套外壳</b>
 * （{@link FluidChoiceTarget} + 客户端 {@code FluidChoiceScreen}），清单与调色板不同。
 *
 * <h2>清单（下标 0..18，共 19 项）</h2>
 * 全部来自纯类 {@link GasSmartPipeFilter}（0 = 无 / 1..18 纯气；v2.1 起无混合气档）——
 * 菜单<b>不另抄一份</b>；0 号「无」在 {@code options()} 里用占位
 * {@link GasSmartPipeFilter#NONE_OPTION_ID}，屏幕的 {@code optionShortName(0)} 走自己的短名键。
 *
 * <h2>选中项怎么同步</h2>
 * 保守做法照 {@code SmartPipeFilterMenu}：原版 {@link DataSlot}（零新网络包）：
 * <ul>
 *   <li>服务端 {@code get()} 现场读 BE 的真值源（{@code filterGas} → 档位下标）；</li>
 *   <li>客户端 {@code set()} 写进 {@link #clientSelected} 镜像（屏幕画高亮读它）。</li>
 * </ul>
 *
 * <h2>写回</h2>
 * 屏幕把档位下标当「按钮号」发过来（{@code handleInventoryButtonClick}）⇒
 * {@link #clickMenuButton} ⇒ {@link #select(int)} ⇒
 * {@link GasSmartPipeBlockEntity#setFilterGas(String)}（内部重传播 + 广播）。
 */
public class GasSmartPipeFilterMenu extends AbstractContainerMenu implements FluidChoiceTarget {

    /** 那只智能气体管（客户端那一瞬间可能为 null）。 */
    private final GasSmartPipeBlockEntity pipe;

    /** 那只智能气体管的位置（{@link #stillValid} 与重新取 BE 都靠它）。 */
    private final BlockPos pos;

    /** 客户端镜像的当前档位下标（{@code -1} = 还没收到同步）。 */
    private int clientSelected = -1;

    /** 菜单清单：由纯类 20 档 → ResourceLocation（0 号是占位 id）。 */
    private static final List<ResourceLocation> OPTIONS = buildOptions();

    private static List<ResourceLocation> buildOptions() {
        List<ResourceLocation> out = new ArrayList<>(GasSmartPipeFilter.count());
        for (int i = 0; i < GasSmartPipeFilter.count(); i++) {
            String token = GasSmartPipeFilter.optionTokenAt(i);
            ResourceLocation rl = token == null ? null : ResourceLocation.tryParse(token);
            if (rl != null) {
                out.add(rl);
            }
        }
        return List.copyOf(out);
    }

    /** 服务端构造：从 BE 造菜单。 */
    public GasSmartPipeFilterMenu(int windowId, Inventory inventory, GasSmartPipeBlockEntity pipe) {
        this(windowId, inventory, pipe.getBlockPos(), pipe);
    }

    /** 客户端构造：只从 BlockPos 复原（读顺序与服务端 {@code ModMenus.openGasSmartPipeFilter} 一致）。 */
    public GasSmartPipeFilterMenu(int windowId, Inventory inventory, RegistryFriendlyByteBuf buf) {
        this(windowId, inventory, buf.readBlockPos(), null);
    }

    private GasSmartPipeFilterMenu(int windowId, Inventory inventory, BlockPos pos,
                                   GasSmartPipeBlockEntity pipe) {
        super(ModMenus.GAS_SMART_PIPE_FILTER.get(), windowId);
        this.pos = pos;
        this.pipe = pipe != null ? pipe
                : (inventory.player.level().getBlockEntity(pos)
                        instanceof GasSmartPipeBlockEntity found ? found : null);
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
        return GasSmartPipeFilter.count();
    }

    @Override
    public List<ResourceLocation> options() {
        return OPTIONS;
    }

    @Override
    public int selectedIndex() {
        GasSmartPipeBlockEntity live = livePipe();
        if (live == null || live.getLevel() == null || live.getLevel().isClientSide) {
            return this.clientSelected;
        }
        return GasSmartPipeFilter.indexOf(live.getFilterGas());
    }

    @Override
    public void select(int index) {
        GasSmartPipeBlockEntity live = livePipe();
        if (live == null) {
            return;
        }
        if (index < 0 || index >= GasSmartPipeFilter.count()) {
            return;
        }
        live.setFilterGas(GasSmartPipeFilter.idAt(index));
    }

    // ── 读写那只管道 ──────────────────────────────────────────────────────

    private GasSmartPipeBlockEntity livePipe() {
        if (this.pipe == null || this.pipe.getLevel() == null) {
            return null;
        }
        return this.pipe.getLevel().getBlockEntity(this.pos) == this.pipe ? this.pipe : null;
    }

    private int serverSelectedIndex() {
        return selectedIndex();
    }

    // ── 契约 ──────────────────────────────────────────────────────────────

    @Override
    public boolean clickMenuButton(Player player, int buttonId) {
        if (buttonId < 0 || buttonId >= count() || livePipe() == null) {
            return false;
        }
        select(buttonId);
        return true;
    }

    @Override
    public boolean stillValid(Player player) {
        GasSmartPipeBlockEntity live = livePipe();
        if (live == null) {
            return false;
        }
        return player.distanceToSqr(this.pos.getX() + 0.5D, this.pos.getY() + 0.5D,
                this.pos.getZ() + 0.5D) <= 64.0D;
    }

    @Override
    public ItemStack quickMoveStack(Player player, int index) {
        return ItemStack.EMPTY;
    }
}

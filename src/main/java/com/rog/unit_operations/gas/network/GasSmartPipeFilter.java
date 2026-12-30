/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.gas.network;

import com.rog.unit_operations.gas.thermo.GasSpecies;
import com.rog.unit_operations.gas.thermo.GasSpeciesRegistry;

import java.util.ArrayList;
import java.util.List;

/**
 * <b>智能气体管的过滤规则（纯类，零 {@code net.minecraft} import）</b> ——
 * 第 2 期「按气种筛网」的唯一真值点。
 *
 * <h2>档位清单（v2.1：0 = 无 + 1..18 = 18 种纯气，共 19 档）</h2>
 * <p>🔴 <b>v2.1（2026-12-29）移除「混合气」档</b>（与「全部」语义重复）：
 * <ol>
 *   <li>0 = {@link #NONE}（空串 = 不过滤，全部放行 —— 混合气也放行）；</li>
 *   <li>1..18 = {@link GasSpeciesRegistry} 注册顺序的 18 种纯气
 *       （chlorine, hydrogen, oxygen, nitrogen, argon, carbon_dioxide, sulfur_dioxide,
 *       sulfur_trioxide, ammonia, carbon_monoxide, steam, nitric_oxide, nitrogen_dioxide,
 *       hydrogen_chloride, trichlorosilane, silane, ozone, hydrogen_sulfide）。</li>
 * </ol>
 * 显示名直接复用 {@code fluid_type.unit_operations.<path>} 既有键；0 号档走自己的短名键
 * {@link #NONE_NAME_KEY}（面板格子里写「全部」）。
 *
 * <h2>匹配规则（拍板口径 §_impl_decisions #7）</h2>
 * <ul>
 *   <li>空栈（{@code fluidId} 空）⇒ 放行（Create {@code SmartPipeBehaviour} 同口径，
 *       避免卡死 flow 收尾）；</li>
 *   <li>无过滤（过滤空串）⇒ 放行一切（含 {@code mixed_gas}）；</li>
 *   <li>过滤 = 纯气 S ⇒ <b>按流体 id 精确匹配</b>（不放行「含 S 成分的 mixed_gas」——
 *       否则空分塔「氮气」过滤会把含 N₂ 的余气也抽走，破坏分罐）。</li>
 * </ul>
 * 不做「含成分放行」开关、不做止回阀（见方案 §13 未决问题 #7）。
 */
public final class GasSmartPipeFilter {

    private GasSmartPipeFilter() {
    }

    /** 无过滤（不过滤，全部放行）——空串。 */
    public static final String NONE = "";

    /** 混合气流体 id（来自物种注册表的同一个常量，不另抄字面量）。 */
    public static final String MIXED_GAS_ID = GasSpeciesRegistry.MIXED_GAS_ID;

    /** 下标 0：无过滤。 */
    public static final int NONE_INDEX = 0;

    /** 档位总数 = 1（无）+ 18 纯气 = 19（下标 0..18）。v2.1 起不再有混合气档。 */
    public static final int COUNT = GasSpeciesRegistry.COUNT + 1;

    /**
     * 面板清单里 0 号档（「无」）的占位 {@code ResourceLocation} 串 ——
     * 菜单的 {@code options()} 必须给每个下标一个合法 id，但「无」不是流体 ⇒ 用这个
     * 不与任何真实流体冲突的占位（屏幕的 {@code optionShortName(0)} 走 {@link #NONE_NAME_KEY}，
     * 不会把它显示出来）。
     */
    public static final String NONE_OPTION_ID = "unit_operations:gas_smart_pipe_none";

    /** 0 号档在面板格子 / 读数里的名字键（短名「全部」/ "All"）。 */
    public static final String NONE_NAME_KEY = "gui.unit_operations.gas_smart_pipe_filter.none";

    /** 全部档位的过滤 id（下标 = 档位号；0 = 空串，1..18 = 纯气）。 */
    private static final List<String> IDS = buildIds();

    private static List<String> buildIds() {
        List<String> out = new ArrayList<>(COUNT);
        out.add(NONE);
        for (int i = 0; i < GasSpeciesRegistry.COUNT; i++) {
            out.add(GasSpeciesRegistry.byIndex(i).id());
        }
        return List.copyOf(out);
    }

    /** @return 档位总数（19 = 0 号「无」+ 1..18 纯气）。 */
    public static int count() {
        return COUNT;
    }

    /** @return 只读档位过滤 id 表（长度 {@link #COUNT}；0 号是空串）。 */
    public static List<String> ids() {
        return IDS;
    }

    /**
     * 第 {@code index} 档的过滤 id（写进 BE 的那个串）。
     *
     * @param index 档位下标
     * @return 0 号 ⇒ {@link #NONE}；纯气 ⇒ 流体 id；越界 ⇒ {@code null}
     */
    public static String idAt(int index) {
        if (index < 0 || index >= COUNT) {
            return null;
        }
        return IDS.get(index);
    }

    /**
     * 第 {@code index} 档交给菜单 {@code options()} 的 id 串（0 号换成占位
     * {@link #NONE_OPTION_ID}，其余 = {@link #idAt(int)}）。
     */
    public static String optionTokenAt(int index) {
        if (index < 0 || index >= COUNT) {
            return null;
        }
        return index == NONE_INDEX ? NONE_OPTION_ID : IDS.get(index);
    }

    /**
     * 过滤 id → 档位下标（读档 / 菜单读高亮用）。
     *
     * @param filterGas BE 里存的过滤 id（可为 {@code null} / 空串）
     * @return 空 / {@code null} ⇒ 0；已知纯气 ⇒ 1..18；<b>非法 id（含旧档 {@code mixed_gas}）⇒ -1</b>
     */
    public static int indexOf(String filterGas) {
        if (filterGas == null || filterGas.isEmpty()) {
            return NONE_INDEX;
        }
        return IDS.indexOf(filterGas);
    }

    /** 这个过滤 id 合法吗（空 / {@code null} = 合法「无过滤」；其余必须正好在 19 档清单里）。 */
    public static boolean isAllowedFilter(String filterGas) {
        return filterGas == null || indexOf(filterGas) >= 0;
    }

    /**
     * 把任意来路的过滤 id 收口成合法值：合法 ⇒ 原样（{@code null} → 空串）；
     * 非法 / 占位 id / 旧存档里的 {@code mixed_gas} ⇒ {@link #NONE}。读档 / 菜单写回都过这一道。
     */
    public static String sanitize(String filterGas) {
        if (filterGas == null || filterGas.isEmpty()) {
            return NONE;
        }
        if (filterGas.equals(NONE_OPTION_ID) || indexOf(filterGas) < 0) {
            return NONE;
        }
        return filterGas;
    }

    /**
     * <b>核心匹配规则</b>（纯字符串版；{@code FluidStack} → 流体 id 的转换在方块层
     * {@code GasSmartPipeBlock.fluidIdOf}）。
     *
     * @param filterGas 过滤 id（空 / null = 无过滤）
     * @param fluidId   被抽 / 被放行流体的 id（空 / null = 空栈）
     * @return 放行 ⇒ true
     */
    public static boolean matches(String filterGas, String fluidId) {
        if (fluidId == null || fluidId.isEmpty()) {
            return true;                              // 空栈放行（收尾不卡）
        }
        if (filterGas == null || filterGas.isEmpty()) {
            return true;                              // 无过滤 = 普通管
        }
        return filterGas.equals(fluidId);             // 纯气档：按流体 id 精确匹配
    }

    /** {@link #matches(String, String)} 的运输层别名（语义完全相同，名字对应
     *  {@code GasTransportBlock#canPullFluidFrom}）。 */
    public static boolean canPullFluidFrom(String filterGas, String fluidId) {
        return matches(filterGas, fluidId);
    }

    /**
     * 过滤 id 的显示名键（护目镜 / 任何按 id 查名字的地方）。
     *
     * @return 空 / 非法 ⇒ {@link #NONE_NAME_KEY}；纯气 ⇒ {@code fluid_type.<命名空间>.<路径>}
     */
    public static String nameKeyFor(String filterGas) {
        if (filterGas == null || filterGas.isEmpty() || indexOf(filterGas) < 0) {
            return NONE_NAME_KEY;
        }
        return "fluid_type." + filterGas.replace(':', '.');
    }

    /** 第 {@code index} 档的显示名键（越界 ⇒ {@link #NONE_NAME_KEY}）。 */
    public static String nameKey(int index) {
        if (index == NONE_INDEX) {
            return NONE_NAME_KEY;
        }
        String id = idAt(index);
        return id == null ? NONE_NAME_KEY : nameKeyFor(id);
    }

    /**
     * 第 {@code index} 档的色片色（{@code 0xAARRGGBB}）。
     * <ul>
     *   <li>0 号（无）⇒ {@code 0}（不画色片）；</li>
     *   <li>纯气 ⇒ 该物种代表色（{@link GasSpeciesRegistry} 同一个 {@code tint}，不另抄表）；</li>
     *   <li>越界 ⇒ {@code 0}。</li>
     * </ul>
     */
    public static int chipColor(int index) {
        if (index < 0 || index >= COUNT || index == NONE_INDEX) {
            return 0;
        }
        GasSpecies species = GasSpeciesRegistry.byIndex(index - 1);
        return 0xFF000000 | species.tint();
    }
}

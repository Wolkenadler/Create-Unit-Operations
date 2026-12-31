/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

import net.minecraft.util.StringRepresentable;

import java.util.Locale;

/**
 * <b>芯片链的 19 个通用单方块工位</b> —— 一条 1970s 写实制程线。
 *
 * <h2>🔴 为什么是「一个枚举 + 一个方块类 + 一个 BE」</h2>
 * 用户 2026-11-21 订正：生产链条用「<b>通用部件</b>」，和需要应力 / FE 的那种。
 * ⇒ 19 个工位共用同一套方块框架、同一种配方类型、同一套物品-流体-能量能力，
 * 只在「工位种类」上分叉。这样不会出现 19 份 BE 各自漂移。
 *
 * <h2>🔴 两个 id 必须分清（2026-11-21 协调者口径）</h2>
 * <ul>
 *   <li>{@link #id()} = <b>配方 JSON 的 {@code station} 键</b> + {@code langKey} 后缀，
 *       用短键（{@code "develop"} / {@code "etch"} / {@code "mold"} / {@code "arc"} …）；</li>
 *   <li>{@link #blockId()} = <b>方块注册 id</b>（{@code "develop_station"} / {@code "package_station"}
 *       / {@code "arc_furnace"} …），由 {@code ModProcessStations} 用它注册方块。</li>
 * </ul>
 * 两者<b>不是一回事</b>：{@code EBEAM} 的配方键是 {@code "ebeam"}，方块 id 却是
 * {@code "mask_writer"}。把 {@code id()} 当方块 id 用会导致「配方能写、方块拿不到」。
 *
 * <h2>🔴 动力口径（2026-11-21 用户：「该用电的用 FE，该接应力的接应力」）</h2>
 * 绝大多数站<b>只吃一种</b>动力：要「转」的吃应力（{@link PowerKind#KINETIC}），
 * 要「电 / 束 / 等离子 / 真空」的吃 FE（{@link PowerKind#ENERGY}）。
 * <p>2026-11-22 用户裁定：两台竖炉是<b>双接口</b> ——
 * FE 加热 + Create 轴驱动，缺任一路就停（{@link PowerKind#HYBRID}）。
 * 同日再次裁定「应力接口和 FE 一样放到基座」⇒ 两路都进<b>基座结构格</b>，
 * 控制器上没有轴口、也没有 FE 面（{@link #side()} 为 {@code null}）。
 *
 * <p>本类是<b>纯类</b>（零 {@code net.minecraft} import），离线自测可直接调。
 */
public enum StationKind implements StringRepresentable {

    // ── 上游硅 ─────────────────────────────────────────────────────────────

    /** 电弧炉：石英 + 煤 → 冶金硅；吃 FE，电弧闪烁。端口在左。 */
    ARC_FURNACE("arc", "arc_furnace", PowerKind.ENERGY, Animation.ARC, PortSide.LEFT),

    /**
     * 区域熔炼炉：冶金硅 → 高纯多晶硅；<b>双动力</b>（2026-11-22 裁定）——
     * 2026-11-26 起走 v5 布局（8×3×3，控制器 {@code machine_console_zone_refiner}）；
     * 两路都从<b>基座</b>进：<b>FE</b> 在 {@code (0,0,0)} 的 {@code machine_fe_port}
     * 朝西，<b>应力</b>在 {@code (7,0,0)} 的 {@code machine_stress_port} 朝东
     * （均在底座两端、朝外；以控制器朝南的 authored 朝向为准）。
     * 控制器本身<b>没有</b>轴口也没有 FE 面（{@link #side()} 为 {@code null}）。
     * 缺任一路就停。接轴后熔区环沿横管往返走，斧切端头才出料。
     */
    ZONE_REFINER("zone", "zone_refiner", PowerKind.HYBRID, Animation.ZONE,
            null, null),

    /**
     * 直拉单晶炉：高纯多晶硅 + 籽晶 → 单晶硅锭；<b>双动力</b>（2026-11-22 裁定）——
     * 2026-11-26 起走 v5 布局（5×6×4，控制器 {@code machine_console_crystal_puller}）；
     * 两路都从<b>基座</b>进：<b>FE</b> 在 {@code (0,0,1)} 的 {@code machine_fe_port}
     * 朝西，<b>应力</b>在 {@code (4,0,1)} 的 {@code machine_stress_port} 朝东
     * （均在底座两端、朝外；以控制器朝南的 authored 朝向为准）。
     * 控制器本身没有轴口 / FE 面（{@link #side()} 为 {@code null}）。
     * 绞盘带着籽晶杆旋转上提，潜行空手右键中控台收获。
     */
    CRYSTAL_PULLER("crystal", "crystal_puller", PowerKind.HYBRID, Animation.PULL,
            null, null),

    /** 切片 / 划片机：单晶硅锭 → 硅片，钝化晶圆 → 裸片；吃应力，锯片旋转。轴口在背面。 */
    WAFER_SAW("saw", "wafer_saw", PowerKind.KINETIC, Animation.SAW, PortSide.BACK),

    /** 抛光机：硅片 / 熔融石英 → 抛光件；吃应力，抛光盘旋转。轴口在右。 */
    POLISHER("polish", "polisher", PowerKind.KINETIC, Animation.POLISH, PortSide.RIGHT),

    /** 清洗站：水洗去掉颗粒与残液；吃应力，超声搅拌。轴口在背。 */
    CLEAN("clean", "clean_station", PowerKind.KINETIC, Animation.WASH, PortSide.BACK),

    /** 高温炉：氧化 / 熔融石英；吃 FE，炉膛辉光。端子在后。 */
    FURNACE("furnace", "furnace_station", PowerKind.ENERGY, Animation.HEAT, PortSide.BACK),

    // ── 前道 ───────────────────────────────────────────────────────────────

    /** 涂胶站：晶圆 / 掩模基板旋涂光刻胶；吃应力，卡盘高速旋转。轴口在左。 */
    SPIN_COATER("spin", "spin_coater", PowerKind.KINETIC, Animation.SPIN, PortSide.LEFT),

    /** 显影站：碱性显影液溶掉曝光区的胶；只吃应力。轴口在右。 */
    DEVELOP("develop", "develop_station", PowerKind.KINETIC, Animation.WASH, PortSide.RIGHT),

    /** 刻蚀站：干法等离子（氯气）；只吃 FE。端子在右。 */
    ETCH("etch", "etch_station", PowerKind.ENERGY, Animation.PLASMA, PortSide.RIGHT),

    /** 去胶站：氧气等离子烧掉残留光刻胶；吃 FE。端子在左。 */
    STRIP("strip", "strip_station", PowerKind.ENERGY, Animation.PLASMA, PortSide.LEFT),

    /** 检测站：扫描光检查图形缺陷与良品率；吃 FE。端子在后。 */
    INSPECT("inspect", "inspect_station", PowerKind.ENERGY, Animation.SCAN, PortSide.BACK),

    /**
     * 电子束直写工位（{@code mask_writer}）：电子束 = 电，只吃 <b>FE</b>。
     * <p>🔴 它是<b>芯片插槽</b>的落点：插槽里的芯片档位决定可用制程，
     * 每产出一块掩模版消耗 {@link LithographyBalance#CHIP_DURABILITY_PER_RETICLE} 点芯片耐久。
     * <p>它的配方键仍是 {@code "ebeam"}，方块 id 是 {@code "mask_writer"} —— 两者不同。
     * 端子在右。
     */
    EBEAM("ebeam", "mask_writer", PowerKind.ENERGY, Animation.BEAM, PortSide.RIGHT),

    /** 溅射镀膜站：铬 / 氧化铬靶材溅射到基板上；吃 FE，靶材辉光。端子在左。 */
    SPUTTER("sputter", "sputter_station", PowerKind.ENERGY, Animation.PLASMA, PortSide.LEFT),

    /** 贴膜站：给检测后的掩模贴防护膜；吃应力，滚轮贴膜。轴口在背。 */
    PELLICLE("pellicle", "pellicle_station", PowerKind.KINETIC, Animation.ROLL, PortSide.BACK),

    // ── 后道 ───────────────────────────────────────────────────────────────

    /** 贴片机：裸片 + 贴片胶 + 引线框架；吃应力，取放臂。轴口在左。 */
    DIE_ATTACH("die_attach", "die_attacher", PowerKind.KINETIC, Animation.PICK, PortSide.LEFT),

    /** 键合机：贴片件 + 键合金丝；吃 FE，劈刀点焊。端子在后。 */
    WIRE_BOND("wire_bond", "wire_bonder", PowerKind.ENERGY, Animation.BOND, PortSide.BACK),

    /**
     * 塑封机：键合件 + 塑封料；吃应力，压头下压。轴口在右。
     * <p>🔴 方块 id 仍是 {@code "package_station"}（不能改，旧存档 / 数据包按它认方块），
     * 但语义从旧的「封装」改为「塑封」（{@code MOLD}）。配方键是 {@code "mold"}。
     */
    MOLD("mold", "package_station", PowerKind.KINETIC, Animation.PRESS, PortSide.RIGHT),

    /** 测试机：塑封件 → 芯片（良品率）；吃 FE，探针下压。端子在右。 */
    TEST("test", "tester", PowerKind.ENERGY, Animation.PROBE, PortSide.RIGHT);

    /**
     * <b>动力端口在机器正面的哪一侧</b>（2026-11-22 用户裁定）。
     *
     * <p>方向全部<b>相对机器正面</b>（{@code front = FACING}，模型正面 = {@code north}）：
     * <ul>
     *   <li>{@link #LEFT} = 机器左侧（模型 WEST）；</li>
     *   <li>{@link #RIGHT} = 机器右侧（模型 EAST）；</li>
     *   <li>{@link #BACK} = 机器背面（模型 SOUTH）。</li>
     * </ul>
     * 单动力站<b>只有一面</b>动力口：应力站是轴，FE 站是端子，<b>不贯穿、不对面</b>。
     * HYBRID 站（两台竖炉）<b>控制器上没有动力口</b>：{@link #side()} 为 {@code null}，
     * 应力与 FE 两路都做进<b>基座结构格</b>（v5 布局）：FE 走 {@code machine_fe_port}、
     * 应力走 {@code machine_stress_port} —— 区域炉 {@code (0,0,0)} 朝西 / {@code (7,0,0)}
     * 朝东，直拉炉 {@code (0,0,1)} 朝西 / {@code (4,0,1)} 朝东（均在底座两端、朝外；
     * 以控制器朝南的 authored 朝向为准）。控制器本身没有 FE 面（{@link #feSide()} 恒 {@code null}）。
     * 侧别由本枚举钉死，Java / 两个 Python 生成器 / 自测共用这一张表。
     */
    public enum PortSide {
        /** 机器左侧（模型 WEST）。 */
        LEFT,
        /** 机器右侧（模型 EAST）。 */
        RIGHT,
        /** 机器背面（模型 SOUTH）。 */
        BACK
    }

    /**
     * <b>这个工位接受哪一路动力</b>。
     * <p>口径：<b>要「转」的吃应力，要「电/束/真空」的吃 FE</b>；
     * 现实中两种都成立的站，按<b>当前配方的主工序</b>取一种。
     * <p>2026-11-22 用户裁定：两台竖炉例外，改为 {@link #HYBRID}
     * —— FE 加热 + 应力运动，两个接口缺一不可。
     */
    public enum PowerKind {
        /** 只接受应力（旋转 / 搅拌 / 压合）。 */
        KINETIC,
        /** 只接受 FE（电场 / 电子束 / 等离子）。 */
        ENERGY,
        /** 同时接受应力与 FE（两台竖炉：FE 加热 + 轴驱动，缺一即停）。 */
        HYBRID;

        /** @return 接受应力时为 true（HYBRID 也接受） */
        public boolean acceptsKinetic() {
            return this == KINETIC || this == HYBRID;
        }

        /** @return 接受 FE 时为 true（HYBRID 也接受） */
        public boolean acceptsEnergy() {
            return this == ENERGY || this == HYBRID;
        }
    }

    /**
     * <b>加工动画族</b> —— 由 BER（{@code StationShaftRenderer}）据此选运动部件。
     * <p>它只是「这一类站动作像什么」的标签；具体模型/贴图是 F2 资产波的事。
     */
    public enum Animation {
        /** 电弧闪烁。 */
        ARC,
        /** 熔区移动。 */
        ZONE,
        /** 籽晶旋转上提。 */
        PULL,
        /** 锯片旋转。 */
        SAW,
        /** 抛光盘旋转。 */
        POLISH,
        /** 超声搅拌 / 液体翻动。 */
        WASH,
        /** 炉膛辉光。 */
        HEAT,
        /** 卡盘高速旋转。 */
        SPIN,
        /** 等离子辉光。 */
        PLASMA,
        /** 扫描光栅。 */
        SCAN,
        /** 电子束脉动。 */
        BEAM,
        /** 滚轮贴膜。 */
        ROLL,
        /** 取放臂。 */
        PICK,
        /** 劈刀点焊。 */
        BOND,
        /** 压头下压。 */
        PRESS,
        /** 探针下压。 */
        PROBE
    }

    /** <b>配方 JSON 的 {@code station} 键 + langKey 后缀</b>（小写短键）。 */
    private final String id;

    /** <b>方块注册 id</b>（{@code ModProcessStations} 用它注册方块与方块物品）。 */
    private final String blockId;

    /** 动力口径。 */
    private final PowerKind power;

    /** 加工动画族。 */
    private final Animation animation;

    /** 动力端口相对机器正面的侧别（轴侧；FE 站的端子侧）。 */
    private final PortSide side;

    /**
     * FE 端子相对机器正面的侧别 —— <b>只有 HYBRID 有意义</b>；
     * 单动力站为 {@code null}（FE 站的端子仍读 {@link #side()}）。
     */
    private final PortSide feSide;

    StationKind(String id, String blockId, PowerKind power, Animation animation,
                PortSide side) {
        this(id, blockId, power, animation, side, null);
    }

    StationKind(String id, String blockId, PowerKind power, Animation animation,
                PortSide side, PortSide feSide) {
        this.id = id;
        this.blockId = blockId;
        this.power = power;
        this.animation = animation;
        this.side = side;
        this.feSide = feSide;
    }

    /**
     * @return <b>配方键</b>（{@code "develop"} / {@code "mold"} / {@code "arc"} …）
     *         —— 不是方块 id，见类 javadoc
     */
    public String id() {
        return this.id;
    }

    /**
     * @return <b>方块注册 id</b>（{@code "develop_station"} / {@code "package_station"} …）
     */
    @Override
    public String getSerializedName() {
        return name().toLowerCase(Locale.ROOT);
    }

    public String blockId() {
        return this.blockId;
    }

    /** @return 动力口径 */
    public PowerKind power() {
        return this.power;
    }

    /** @return 加工动画族 */
    public Animation animation() {
        return this.animation;
    }

    /**
     * @return 动力端口相对机器正面的侧别（{@link PortSide}）。
     *         <b>纯函数</b>；{@link StationPorts} 用它把局部侧别旋到世界朝向。
     *         HYBRID（两台竖炉）= {@code null}：控制器上没有动力口，两路都在基座。
     */
    public PortSide side() {
        return this.side;
    }

    /**
     * @return FE 端子那一面；两台竖炉的 FE 改走基座 {@code machine_fe_port} 结构格，
     *         控制器上恒为 {@code null}。
     *         单动力站的 FE 面请用 {@link StationPorts#feSideOf(StationKind)}。
     */
    public PortSide feSide() {
        return this.feSide;
    }

    /** @return 是否双动力（两台竖炉：FE 加热 + 应力运动）。 */
    public boolean isHybrid() {
        return this.power == PowerKind.HYBRID;
    }

    /** @return 是否接受应力 */
    public boolean acceptsKinetic() {
        return this.power.acceptsKinetic();
    }

    /** @return 是否接受 FE */
    public boolean acceptsEnergy() {
        return this.power.acceptsEnergy();
    }

    /**
     * <b>这一站的气体口在正面的哪一侧</b>（2026-11-23 气体兼容）。
     *
     * <p>只有三站吃气体配方，且给了<b>可见的侧面气体口</b>（模型里是
     * {@code gas_in_pipe} + 黄铜法兰环）：
     * <ul>
     *   <li>{@link #ETCH} → <b>背面</b>（氯气；FE 端子在南面，气体口避开）；</li>
     *   <li>{@link #FURNACE} → <b>右面</b>（氧气；FE 端子在南面，气体口避开）；</li>
     *   <li>{@link #STRIP} → <b>右面</b>（氧气；FE 端子在左面，气体口避开）。</li>
     * </ul>
     * 清洗（水 / 氢氟酸）、显影（NaOH 溶液）、抛光（水）都是<b>液体</b>，返回
     * {@code null}；化学池的气体口在 {@code chemistry_pool} 上单独登记。
     *
     * <p>🔴 本方法是<b>配方表 + 模型口的静态投影</b>：新增气体配方站时必须同步
     * 这里、模型与自测，否则气体管会接在看不见的面。
     *
     * @return 气体口相对正面的侧别；不吃气体配方时为 {@code null}
     */
    public PortSide gasSide() {
        return switch (this) {
            case ETCH -> PortSide.BACK;
            case FURNACE -> PortSide.RIGHT;
            case STRIP -> PortSide.RIGHT;
            default -> null;
        };
    }

    /**
     * @return 该站的配方会消费气体时为 {@code true}（= {@link #gasSide()} 非 null）
     */
    public boolean usesGasRecipes() {
        return gasSide() != null;
    }

    /**
     * <b>这个工位是不是两台带物理状态机的竖炉</b> —— 区域熔炼炉 {@link #ZONE_REFINER}
     * 与直拉单晶炉 {@link #CRYSTAL_PULLER}。
     *
     * <p>结构检测对 19 站统一走 {@code MachineSpec}；本判据保留给这两站的专属物理状态机、
     * 机身手势与护目镜读数。
     *
     * <p>纯函数：只依赖枚举常量，离线自测可穷举 19 站。
     *
     * @return 只有 {@link #ZONE_REFINER} / {@link #CRYSTAL_PULLER} 为 {@code true}
     */
    public boolean requiresStructure() {
        return this == ZONE_REFINER || this == CRYSTAL_PULLER;
    }

    /** @return 显示名 lang 键（{@code "station.unit_operations.develop"} …） */
    public String langKey() {
        return "station.unit_operations." + this.id;
    }

    /**
     * @return 端口提示的 lang 键（物品 tooltip 与护目镜共用同一组）。
     *         单动力站 LEFT / RIGHT / BACK 各有 {@code port.left / port.right / port.back}；
     *         两台双动力竖炉各用专用短键 {@code port.zone_refiner / port.crystal_puller}
     *         （2026-12-30 简化：只保留基座端口坐标与朝向，细节交工法手册）；
     *         旧共享 {@code port.base} 仍保留，但不再被 HYBRID 引用。
     */
    public String portLangKey() {
        if (this == ZONE_REFINER) {
            return "tooltip.unit_operations.station.port.zone_refiner";
        }
        if (this == CRYSTAL_PULLER) {
            return "tooltip.unit_operations.station.port.crystal_puller";
        }
        // 兜底：将来新增无侧别工位仍回落旧共享键。
        if (this.side == null) {
            return "tooltip.unit_operations.station.port.base";
        }
        return sideLangKey(this.side);
    }

    /**
     * @return FE 端子那一面的 lang 键（HYBRID 读 {@link #feSide()}；
     *         单动力 FE 站回退到 {@link #portLangKey()}）
     */
    public String fePortLangKey() {
        if (this.isHybrid()) {
            // 竖炉的 FE 在基座 machine_fe_port 上，应力在基座另一端的 machine_stress_port 上；
            // 两路都不在控制器上 ⇒ 与 portLangKey() 共用同一份 per-kind「基座端口」文案。
            return portLangKey();
        }
        return this.feSide != null ? sideLangKey(this.feSide) : portLangKey();
    }

    /** 侧别 → 端口面 lang 键（{@link #portLangKey()} / {@link #fePortLangKey()} 共用）。 */
    public static String sideLangKey(PortSide side) {
        return switch (side) {
            case LEFT -> "tooltip.unit_operations.station.port.left";
            case RIGHT -> "tooltip.unit_operations.station.port.right";
            case BACK -> "tooltip.unit_operations.station.port.back";
        };
    }

    /**
     * 从<b>配方 JSON 的 {@code station} 字段</b>反查。
     *
     * @param id 形如 {@code "develop"} / {@code "mold"}（大小写敏感）
     * @return 对应的工位；认不出返回 {@code null}（由调用方决定报错方式）
     */
    public static StationKind byId(String id) {
        if (id == null) {
            return null;
        }
        for (StationKind kind : values()) {
            if (kind.id.equals(id)) {
                return kind;
            }
        }
        return null;
    }

    /**
     * 从<b>方块注册 id</b>反查（护目镜 / 调试用；配方解析请用 {@link #byId}）。
     *
     * @param blockId 形如 {@code "develop_station"} / {@code "mask_writer"}
     * @return 对应的工位；认不出返回 {@code null}
     */
    public static StationKind byBlockId(String blockId) {
        if (blockId == null) {
            return null;
        }
        for (StationKind kind : values()) {
            if (kind.blockId.equals(blockId)) {
                return kind;
            }
        }
        return null;
    }
}

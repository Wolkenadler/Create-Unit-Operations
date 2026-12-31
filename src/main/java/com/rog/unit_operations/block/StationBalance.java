/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>19 个通用工位的数值口径 —— 全链路「量」的唯一真值点</b>。
 *
 * <h2>🔴 为什么这些数全在这一个纯类里（照 {@link LithographyBalance}）</h2>
 * <ol>
 *   <li><b>单一真值点</b>：工位 BE、护目镜读数、配方 JSON 的校验、自测都读这里；
 *       任何一处都<b>不许</b>再抄一个数字。调参只改这一个文件。</li>
 *   <li><b>纯类</b>：零 {@code net.minecraft} import ⇒ 离线自测能逐条断言。</li>
 *   <li>配方 JSON <b>只写身份</b>（工位种类 / 物品 / 流体 / 产出与数量），
 *       刻数 / 流体量 / FE / 应力全部在本类 ⇒ 结构上不可能「JSON 一个数、Java 一个数」。</li>
 * </ol>
 *
 * <h2>🔴 2026-11-21 写实重制：新增 15 站的量级依据</h2>
 * 本轮按「现实工序的相对快慢」给初始值，不追求最终平衡（F3 配方波之后可再调）：
 * <ul>
 *   <li>直拉单晶（{@link #CRYSTAL_PULLER_TICKS} 400 刻 = 20 秒）与区域熔炼
 *       （{@link #ZONE_REFINER_TICKS} 240 刻）最慢 —— 现实里就是数十小时 / 数小时的炉次；</li>
 *   <li>切割 / 抛光 / 溅射 / 塑封（120~160 刻）是中速机械 / 真空工序；</li>
 *   <li>清洗 / 去胶 / 检测 / 测试（80~120 刻）是流水线上反复过的短线工序。</li>
 * </ul>
 * 流体量只给<b>真的用液/气的站</b>（抛光水、清洗水、氧化氧、显影液、刻蚀氯、去胶氧）；
 * 其余站 0 —— {@code ProcessStationRecipe} 里写了 {@code fluid} 就必须在本类有正数，
 * 否则匹配恒假（这是刻意的结构防线）。
 *
 * <h2>单位约定</h2>
 * <ul>
 *   <li>{@code *_TICKS} —— 游戏刻（20 刻 = 1 秒）；</li>
 *   <li>{@code *_MB} —— 流体 mB（一桶 = 1000 mB）；</li>
 *   <li>{@code FE_*} —— Forge Energy；</li>
 *   <li>{@code STRESS_SU} —— Create 应力单位；应力工位/竖炉的<b>需求</b>统一为「需求应力 N SU」，
 *       运行时只看应力口是否供得起（网络不过载）且确实在转（{@link #MIN_SPIN_RPM} = 1 RPM 的
 *       最低事实门槛），不再有 32 RPM 之类的人为转速门槛。</li>
 * </ul>
 */
public final class StationBalance {

    private StationBalance() {
    }

    // ── 每站耗时（刻）──────────────────────────────────────────────────────

    /** 电弧炉耗时 = {@value} 刻（6 秒）：石英还原，炉次短于区域熔炼。 */
    public static final int ARC_FURNACE_TICKS = 120;
    /** 区域熔炼炉耗时 = {@value} 刻（12 秒）：多次区熔提纯，比电弧炉慢一倍。 */
    public static final int ZONE_REFINER_TICKS = 240;
    /** 直拉单晶炉耗时 = {@value} 刻（20 秒）：全线上游最慢的一炉。 */
    public static final int CRYSTAL_PULLER_TICKS = 400;
    /** 切片 / 划片机耗时 = {@value} 刻（8 秒）：机械锯切。 */
    public static final int WAFER_SAW_TICKS = 160;
    /** 抛光机耗时 = {@value} 刻（7 秒）：机械研磨 + 水。 */
    public static final int POLISHER_TICKS = 140;
    /** 清洗站耗时 = {@value} 刻（5 秒）：超声水洗。 */
    public static final int CLEAN_TICKS = 100;
    /** 高温炉耗时 = {@value} 刻（10 秒）：氧化 / 熔融石英。 */
    public static final int FURNACE_TICKS = 200;
    /** 涂胶站耗时 = {@value} 刻（6 秒）：旋涂 + 烘胶。 */
    public static final int SPIN_COATER_TICKS = 120;
    /** 显影耗时 = {@value} 刻（5 秒）。 */
    public static final int DEVELOP_TICKS = 100;
    /** 刻蚀耗时 = {@value} 刻（6 秒）—— 比显影慢一档。 */
    public static final int ETCH_TICKS = 120;
    /** 去胶耗时 = {@value} 刻（6 秒）：氧等离子烧胶。 */
    public static final int STRIP_TICKS = 120;
    /** 检测耗时 = {@value} 刻（4 秒）：扫描检查。 */
    public static final int INSPECT_TICKS = 80;
    /** 电子束直写耗时 = {@value} 刻（10 秒）—— 掩模最贵的一步。 */
    public static final int EBEAM_TICKS = 200;
    /** 溅射耗时 = {@value} 刻（8 秒）：真空镀铬 / 氧化铬。 */
    public static final int SPUTTER_TICKS = 160;
    /** 贴膜耗时 = {@value} 刻（5 秒）：滚轮贴防护膜。 */
    public static final int PELLICLE_TICKS = 100;
    /** 贴片耗时 = {@value} 刻（6 秒）：取放裸片 + 点胶。 */
    public static final int DIE_ATTACH_TICKS = 120;
    /** 键合耗时 = {@value} 刻（7 秒）：逐根引线点焊。 */
    public static final int WIRE_BOND_TICKS = 140;
    /** 塑封耗时 = {@value} 刻（8 秒）：模具压合 + 固化（沿用旧封装速率）。 */
    public static final int MOLD_TICKS = 160;
    /** 测试耗时 = {@value} 刻（5 秒）：探针逐项测试。 */
    public static final int TEST_TICKS = 100;

    // ── 每站一次循环消耗的流体（mB）────────────────────────────────────────

    /** 抛光液（水）消耗 = {@value} mB。 */
    public static final int POLISHER_MB = 250;
    /** 清洗用水消耗 = {@value} mB。 */
    public static final int CLEAN_WATER_MB = 250;
    /** 氧化 / 去胶用氧气 = {@value} mB。 */
    public static final int OXYGEN_MB = 250;
    /** 一次显影消耗的氢氧化钠溶液 = {@value} mB。 */
    public static final int DEVELOPER_MB = 250;
    /** 一次刻蚀消耗的氯气 = {@value} mB。 */
    public static final int ETCHANT_MB = 250;

    // ── 动力 ───────────────────────────────────────────────────────────────

    /**
     * 应力工位“确实在转”的最低事实门槛（RPM）= {@value}。
     * <p>需求口径统一为 {@link #STRESS_SU}（“需求应力 N SU”）：只要机器吃了应力（stress &gt; 0），
     * 就要求应力口接入、Create 网络不过载且 |转速| 达到这个最低门槛；不再要求 32 RPM 之类的人为转速。
     * 与 {@link GasMachineBalance#MIN_SPIN_RPM} 同一真值。
     */
    public static final float MIN_SPIN_RPM = GasMachineBalance.MIN_SPIN_RPM;

    /** FE 工位每刻耗能 = {@value} FE/t。 */
    public static final int FE_PER_TICK = 64;

    /**
     * <b>两台竖炉的 FE 加热耗能</b> = {@value} FE/t。
     *
     * <p>2026-11-22 用户裁定「FE 加热 + Create 轴驱动」；加热是常驻负载，
     * 两路都满足才推进（缺轴 / 缺电都停）。沿用工位 FE 口径，容量 32000
     * 可连续加热 500 刻 = 25 秒。
     */
    public static final int FURNACE_FE_PER_TICK = FE_PER_TICK;

    /** 工位蓄电罐容量 = {@value} FE（够 64 FE/t 跑 500 刻 = 25 秒；按 32000 取整）。 */
    public static final int ENERGY_CAPACITY = 32000;

    /** 工位蓄电罐最大输入 = {@value} FE/t。 */
    public static final int MAX_RECEIVE = 1024;

    /** 应力工位占用的应力 = {@value} SU。 */
    public static final float STRESS_SU = 8.0F;

    // ── 两台竖炉：物理化 + 机械动力（2026-11-22）──────────────────────────
    //   施工图：思路-两种竖炉-物理化重做.md §2.2 / §3.2。逐字照抄，禁止散写。

    /** 区域炉需要几个完整道次（环 0→1→0 算一道次）。 */
    public static final int ZONE_PASSES = 3;
    /** 32 RPM 时半程（0→1 或 1→0）的刻数。 */
    public static final int ZONE_HALF_PASS_TICKS = 120;
    /** 转速在窗口内、每道次纯度增量。 */
    public static final double ZONE_GAIN_IN_BAND = 0.34D;
    /** 窗口外每道次纯度增量。 */
    public static final double ZONE_GAIN_OUT_BAND = 0.17D;
    /** {@code purity >=} 此值出高纯硅，否则返还冶金硅。 */
    public static final double ZONE_SUCCESS = 0.60D;
    /** {@code purity >=} 此值额外 +1 高纯硅。 */
    public static final double ZONE_BONUS = 0.90D;

    /** 1 个高纯多晶硅 = 4 格熔体。 */
    public static final int CRYSTAL_MELT_PER_INGOT = 4;
    /** 一根完整晶棒的目标长度单位。 */
    public static final int CRYSTAL_TARGET_LENGTH = 100;
    /** 低于此长度算失败。 */
    public static final int CRYSTAL_MIN_LENGTH = 40;
    /** 每 25 长度单位消耗 1 格熔体（1 个锭正好拉满 100）。 */
    public static final int CRYSTAL_LENGTH_PER_MELT = 25;
    /** 品质达到此值才出单晶锭。 */
    public static final double CRYSTAL_QUALITY_SUCCESS = 0.40D;
    /** 品质达到此值才掷额外产出。 */
    public static final double CRYSTAL_QUALITY_BONUS = 0.80D;
    /** 转速在窗口内时，每刻品质增量。 */
    public static final double CRYSTAL_QUALITY_GAIN_PER_TICK = 0.005D;
    /** 转速出窗口时，每刻品质衰减。 */
    public static final double CRYSTAL_QUALITY_LOSS_PER_TICK = 0.02D;

    /** 两台竖炉的效率窗口下沿（RPM）。 */
    public static final int RPM_BAND_MIN = 32;
    /** 两台竖炉的效率窗口上沿（RPM）。 */
    public static final int RPM_BAND_MAX = 64;

    // ── 容器 ───────────────────────────────────────────────────────────────

    /**
     * 输入物品格数 = {@value}。
     * <p>2026-11-21 写实重制从 4 提到 6：后道一次要吃「主件 + 贴片胶 + 引线框架 +
     * 键合丝 + 塑封料」等最多 5 种，外加传送带/手动两条路共用的余量。
     */
    public static final int INPUT_SLOTS = 6;

    /** 输出物品格数 = {@value}（主产物 + 副产）。 */
    public static final int OUTPUT_SLOTS = 2;

    /** 输入流体罐容量 = {@value} mB（与化学反应池同口径）。 */
    public static final int TANK_CAPACITY = 4000;

    /** 配方未命中时的重查退避 = {@value} 刻（1 秒）。 */
    public static final int RECIPE_RECHECK_TICKS = 20;

    // ── 纯函数（BE / 自测共用）────────────────────────────────────────────

    /**
     * 这一站一次循环要跑多少刻。
     *
     * @param kind 工位种类
     * @return 该站的 {@code *_TICKS} 常量
     */
    public static int ticksOf(StationKind kind) {
        return switch (kind) {
            case ARC_FURNACE -> ARC_FURNACE_TICKS;
            case ZONE_REFINER -> ZONE_REFINER_TICKS;
            case CRYSTAL_PULLER -> CRYSTAL_PULLER_TICKS;
            case WAFER_SAW -> WAFER_SAW_TICKS;
            case POLISHER -> POLISHER_TICKS;
            case CLEAN -> CLEAN_TICKS;
            case FURNACE -> FURNACE_TICKS;
            case SPIN_COATER -> SPIN_COATER_TICKS;
            case DEVELOP -> DEVELOP_TICKS;
            case ETCH -> ETCH_TICKS;
            case STRIP -> STRIP_TICKS;
            case INSPECT -> INSPECT_TICKS;
            case EBEAM -> EBEAM_TICKS;
            case SPUTTER -> SPUTTER_TICKS;
            case PELLICLE -> PELLICLE_TICKS;
            case DIE_ATTACH -> DIE_ATTACH_TICKS;
            case WIRE_BOND -> WIRE_BOND_TICKS;
            case MOLD -> MOLD_TICKS;
            case TEST -> TEST_TICKS;
        };
    }

    /**
     * 这一站一次循环要消耗多少 mB 流体。
     *
     * <p>🔴 配方里写了 {@code fluid} 的站，这里必须 &gt; 0，否则
     * {@code ProcessStationRecipe#matches} 恒假（结构上防止「配方写液、站不喝液」）。
     *
     * @param kind 工位种类
     * @return 该站一次循环的 mB；不吃流体的站为 0
     */
    public static int fluidMbOf(StationKind kind) {
        return switch (kind) {
            case POLISHER -> POLISHER_MB;
            case CLEAN -> CLEAN_WATER_MB;
            case FURNACE -> OXYGEN_MB;
            case DEVELOP -> DEVELOPER_MB;
            case ETCH -> ETCHANT_MB;
            case STRIP -> OXYGEN_MB;
            case ARC_FURNACE, ZONE_REFINER, CRYSTAL_PULLER, WAFER_SAW, SPIN_COATER,
                 INSPECT, EBEAM, SPUTTER, PELLICLE, DIE_ATTACH, WIRE_BOND, MOLD, TEST -> 0;
        };
    }

    /**
     * <b>应力需求是否满足</b>（统一口径）：
     * <ul>
     *   <li>{@code stress <= 0}：无需应力 → 恒 {@code true}（纯 FE 站 / 0 SU 配方不需要轴）；</li>
     *   <li>{@code stress > 0}：要求已接应力口且网络不过载（调用方另行用
     *       {@code kineticOverStressed()} 判），并且确实在转——{@code |speed| >= MIN_SPIN_RPM}（1 RPM）。</li>
     * </ul>
     * 反向旋转也认（Create 的轴可以反着接）。转速高低不再放大或缩小需求；真正的应力充足与否由 Create
     * 网络按 {@code STRESS_SU} 结算（供不起时端口过载/停转）。
     *
     * @param stress 该工位/配方的应力需求（SU）；{@code <= 0} 视为无需应力
     * @param speed  当前转速（RPM，可负）
     * @return 应力需求是否满足
     */
    public static boolean stressSatisfied(float stress, float speed) {
        if (stress <= 0.0F) {
            return true;
        }
        return Math.abs(speed) >= MIN_SPIN_RPM;
    }

    /**
     * FE 是否够付这一 tick。
     *
     * @param stored 当前蓄电
     * @return 够不够
     */
    public static boolean energyReady(int stored) {
        return stored >= FE_PER_TICK;
    }

    /**
     * 两台竖炉的 FE 是否够付这一 tick 的加热费。
     *
     * @param stored 当前蓄电
     * @return 够不够 {@link #FURNACE_FE_PER_TICK}
     */
    public static boolean furnaceEnergyReady(int stored) {
        return stored >= FURNACE_FE_PER_TICK;
    }

    /**
     * 这一 tick 该不该由通用路径的 FE 付款。
     *
     * <p>2026-11-21 起单动力站各付各的：FE 站（刻蚀 / 直写 / 测试 …）在 FE 可用时付款；
     * 应力站（显影 / 塑封 …）恒不付款。
     *
     * <p>🔴 2026-11-22 HYBRID（两台竖炉）<b>恒返回 {@code false}</b>：
     * 竖炉在自己的 {@code tickZone} / {@code tickPull} 里扣
     * {@link #FURNACE_FE_PER_TICK}。若这里再返回 true，同一 tick 会被扣两次电。
     *
     * @param kind      工位种类
     * @param kineticOk 应力是否可用（FE 站不看这一项，保留参数便于调用点统一）
     * @param energyOk  FE 是否可用
     * @return 由通用路径的 FE 付款时为 true（HYBRID 恒 false）
     */
    public static boolean chargeEnergy(StationKind kind, boolean kineticOk, boolean energyOk) {
        if (kind.isHybrid()) {
            return false;
        }
        return kind.acceptsEnergy() && energyOk;
    }
}

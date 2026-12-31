/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.block;

/**
 * <b>芯片制程新增物品的 id 表 —— 唯一真值点（纯类）</b>。
 *
 * <h2>🔴 为什么这些 id 全在一个「零 {@code net.minecraft} import」的纯类里</h2>
 * 与 {@link LithographyProcess} 同口径：注册表（{@code ModFabItems}）、配方 JSON、
 * 自测都读<b>同一份表</b> ⇒「某一处把 {@code novolak_resin} 抄成 {@code novolac_resin}」
 * 这种错误在结构上就不可能发生。
 *
 * <h2>🔴 本发明什么 / 不发明什么</h2>
 * <ul>
 *   <li><b>只放 2026-11-21 写实重制新增的、非档位专属的物品</b>
 *       （见 {@code 思路-芯片链-写实重制.md §二}）；</li>
 *   <li>四档专属的四族（{@code reticle_*} / {@code exposed_wafer_*} /
 *       {@code developed_wafer_*} / {@code etched_wafer_*} / {@code chip_*}）仍在
 *       {@link LithographyProcess}；新加的 {@code patterned_wafer_<tier>} 也在那里；</li>
 *   <li>沿用件（{@code silicon_ingot} / {@code silicon_wafer} / {@code photoresist} /
 *       {@code mask_blank} / {@code lead_frame} / {@code bond_wire} / {@code die_attach}）
 *       仍由 {@code ModLithoItems} 持有，本类不重复声明 —— 两处各写一个常量，
 *       迟早在「谁才是真值点」上分叉。</li>
 * </ul>
 *
 * <h2>🔴 三件「只走合成台」的手搓中间物</h2>
 * {@link #HIGH_PURITY_QUARTZ} / {@link #HAND_POLISHED_SUBSTRATE} /
 * {@link #HAND_COATED_BLANK} 是<b>首块 10μm 掩模版</b>的纯手搓路线中间物：
 * 配方波（F3）里<b>只允许合成台配方</b>，任何机器工位配方都不许引用它们。
 * 最终仍产出沿用件 {@code reticle_10um}。
 */
public final class FabProcess {

    private FabProcess() {
    }

    // ── 2.1 上游硅 ─────────────────────────────────────────────────────────

    /** 高纯多晶硅锭 —— 区域熔炼炉的产物，直拉单晶的输入。 */
    public static final String PURIFIED_SILICON_INGOT = "purified_silicon_ingot";
    /** 单晶硅锭 —— 直拉单晶炉的产物，切片机的输入。 */
    public static final String MONOCRYSTAL_SILICON_INGOT = "monocrystal_silicon_ingot";
    /** 籽晶 —— 直拉单晶的引子；切片副产 / 首枚手搓。 */
    public static final String SEED_CRYSTAL = "seed_crystal";
    /** 抛光硅片 —— 抛光机的产物，清洗站的输入。 */
    public static final String POLISHED_WAFER = "polished_wafer";
    /** 洁净硅片 —— 清洗站的产物，高温氧化的输入。 */
    public static final String CLEAN_WAFER = "clean_wafer";
    /** 氧化硅片 —— 高温炉 + 氧气的产物，前道光刻循环的起点。 */
    public static final String OXIDIZED_WAFER = "oxidized_wafer";
    /** 石英粉 —— 粉碎石英；抛光 / 熔融石英基板 / 塑封料的耗材。 */
    public static final String QUARTZ_DUST = "quartz_dust";

    // ── 2.2 光刻胶化工（简化但写实命名）──────────────────────────────────

    /** 煤焦油 —— 煤干馏的产物，芳香族化工的起点。 */
    public static final String COAL_TAR = "coal_tar";
    /** 苯 —— 煤焦油分馏。 */
    public static final String BENZENE = "benzene";
    /** 苯酚 —— 苯 + 氯气 + 氢氧化钠溶液。 */
    public static final String PHENOL = "phenol";
    /** 甲醇 —— 煤 + 水 + 加热（合成气近似）。 */
    public static final String METHANOL = "methanol";
    /** 甲醛 —— 甲醇 + 氧气。 */
    public static final String FORMALDEHYDE = "formaldehyde";
    /** 萘 —— 煤焦油分馏。 */
    public static final String NAPHTHALENE = "naphthalene";
    /** 萘醌 —— 萘 + 氧化铬 + 氧气；光刻胶的感光组分。 */
    public static final String NAPHTHOQUINONE = "naphthoquinone";
    /** 酚醛树脂 —— 苯酚 + 甲醛（加热搅拌）。 */
    public static final String NOVOLAK_RESIN = "novolak_resin";
    /** 乙醇 —— 煤焦油 / 糖发酵近似；光刻胶溶剂。 */
    public static final String ETHANOL = "ethanol";
    /** 甲苯 —— 煤焦油分馏；电子束胶溶剂。 */
    public static final String TOLUENE = "toluene";
    /** 电子束光刻胶 —— 酚醛树脂 + 萘醌 + 甲苯。 */
    public static final String E_BEAM_RESIST = "e_beam_resist";

    /** 2-乙基己醇（O-06）—— P507 烷基化真实原料；乙醇 + 甲醛 + 氢气近似合成。 */
    public static final String TWO_ETHYLHEXANOL = "2_ethylhexanol";

    // ── 2.2b 有机化工链（L3，2026-12-28）──────────────────────────────────

    /** 煤沥青 —— 煤焦油蒸馏重馏分；沥青纤维的原料。 */
    public static final String COAL_TAR_PITCH = "coal_tar_pitch";
    /** 沥青纤维 —— 熔融纺丝（化学池 32 RPM / 16 SU）。 */
    public static final String PITCH_FIBER = "pitch_fiber";
    /** 预氧化纤维 —— 沥青纤维在氧气中氧化稳定化。 */
    public static final String STABILIZED_FIBER = "stabilized_fiber";
    /** 碳纤维 —— 预氧化纤维超热碳化（密封电炉近似）。 */
    public static final String CARBON_FIBER = "carbon_fiber";
    /** 碳纤维预浸料 —— 碳纤维 + 酚醛树脂 + 石英粉。 */
    public static final String CARBON_FIBER_PREPREG = "carbon_fiber_prepreg";
    /** 固化预浸料 —— 预浸料热压固化（Create 压实 heated）。 */
    public static final String CURED_PREPREG = "cured_prepreg";
    /** 碳-碳复合材料 —— 固化预浸料超热炭化；终局 L1 旁路材料（不用于 PCB 链）。 */
    public static final String CARBON_CARBON = "carbon_carbon";
    /** 酚醛层压板 —— 固化预浸料 + 酚醛树脂叠压而成；覆铜板基材。 */
    public static final String PHENOLIC_LAMINATE = "phenolic_laminate";
    /** 覆铜层压板（CCL）—— 酚醛层压板 + 双面铜板 + 红石阻燃助剂。 */
    public static final String COPPER_CLAD_LAMINATE = "copper_clad_laminate";
    /** 蚀刻电路板（裸板）—— 覆铜板经显影 / 蚀刻 / 去胶。 */
    public static final String ETCHED_PCB = "etched_pcb";
    /** 石英谐振器 —— 石英 + 金粒压实；控制电路板总装件。 */
    public static final String QUARTZ_RESONATOR = "quartz_resonator";

    // ── 2.3 掩模基板与铬 ───────────────────────────────────────────────────

    /** 熔融石英 —— 高温炉熔炼石英块的产物。 */
    public static final String FUSED_SILICA = "fused_silica";
    /** 熔融石英基板 —— 抛光机：熔融石英 + 石英粉。 */
    public static final String FUSED_SILICA_SUBSTRATE = "fused_silica_substrate";
    /** 清洗后基板 —— 清洗站洗掉抛光残渣。 */
    public static final String CLEANED_SUBSTRATE = "cleaned_substrate";
    /** 铬铁矿碎块 —— 粉碎深板岩 / 黑石的副产；炼铬的原料。 */
    public static final String CHROMITE_CHUNK = "chromite_chunk";
    /** 铬锭 —— 熔炼铬铁矿碎块。 */
    public static final String CHROMIUM_INGOT = "chromium_ingot";
    /** 氧化铬 —— 铬锭 + 氧气。 */
    public static final String CHROMIUM_OXIDE = "chromium_oxide";
    /** 铬靶材 —— 压床压制铬锭；溅射镀铬用。 */
    public static final String CHROMIUM_TARGET = "chromium_target";
    /** 氧化铬靶材 —— 压床压制氧化铬；溅射抗反射层用。 */
    public static final String CHROMIUM_OXIDE_TARGET = "chromium_oxide_target";
    /** 镀铬基板 —— 溅射站 + 铬靶。 */
    public static final String CHROMED_SUBSTRATE = "chromed_substrate";
    /** 抗反射镀层基板 —— 溅射站 + 氧化铬靶。 */
    public static final String AR_COATED_SUBSTRATE = "ar_coated_substrate";
    /** 直写后掩模 —— 电子束直写站的产物，带 {@code tech_tier} 组件。 */
    public static final String WRITTEN_MASK = "written_mask";
    /** 显影后掩模 —— 显影站。 */
    public static final String DEVELOPED_MASK = "developed_mask";
    /** 刻蚀后掩模 —— 刻蚀站。 */
    public static final String ETCHED_MASK = "etched_mask";
    /** 去胶后掩模 —— 去胶站。 */
    public static final String STRIPPED_MASK = "stripped_mask";
    /** 检测后掩模 —— 检测站；通过良品率的那一块。 */
    public static final String INSPECTED_MASK = "inspected_mask";
    /** 防护膜（pellicle）—— 贴膜站给检测后掩模贴的膜。 */
    public static final String PELLICLE = "pellicle";
    /** 缺陷掩模 —— 检测失败的废品（可回收少量材料）。 */
    public static final String DEFECTIVE_MASK = "defective_mask";

    // ── 2.4 晶圆制程的通用废品 / 钝化 ─────────────────────────────────────

    /** 钝化晶圆 —— 走完该档全部层数后高温氧化的产物，带 {@code tech_tier}。 */
    public static final String PASSIVATED_WAFER = "passivated_wafer";
    /** 缺陷晶圆 —— 检测 / 刻蚀失败。 */
    public static final String DEFECTIVE_WAFER = "defective_wafer";

    // ── 2.5 后道 ───────────────────────────────────────────────────────────

    /** 划片胶带 —— 纸 + 黏液；划片时固定晶圆。 */
    public static final String DICING_TAPE = "dicing_tape";
    /** 裸片 —— 划片机：钝化晶圆 + 划片胶带，带 {@code tech_tier}。 */
    public static final String DICED_DIE = "diced_die";
    /** 贴片件 —— 贴片机：裸片 + 贴片胶 + 引线框架，带 {@code tech_tier}。 */
    public static final String DIE_ATTACHED = "die_attached";
    /** 键合件 —— 键合机：贴片件 + 键合金丝，带 {@code tech_tier}。 */
    public static final String BONDED_DIE = "bonded_die";
    /** 塑封件 —— 塑封机：键合件 + 塑封料，带 {@code tech_tier}。 */
    public static final String MOLDED_CHIP = "molded_chip";
    /** 次品芯片 —— 测试失败的废品。 */
    public static final String DEFECTIVE_CHIP = "defective_chip";
    /** 塑封料 —— 黏土 + 石英粉 + 煤 + 黏液。 */
    public static final String MOLDING_COMPOUND = "molding_compound";

    // ── 2.6 芯片用途 ───────────────────────────────────────────────────────

    /** 控制电路板 —— 铜 + 金粒 + 石英 + 红石；控制模块的载体。 */
    public static final String CONTROL_PCB = "control_pcb";
    /** 量子控制核心 —— 1μm 芯片 + 机器控制模块 + 基岩合金。 */
    public static final String QUANTUM_CONTROL_CORE = "quantum_control_core";
    /** 自检与能量护盾控制模块 —— 1μm 芯片 + 控制电路板 + 基岩合金。 */
    public static final String SELF_CHECK_SHIELD_MODULE = "self_check_shield_module";
    /** 任务指挥核心 —— 3μm 芯片 + 控制电路板 + 绿宝石。 */
    public static final String QUEST_COMMAND_CORE = "quest_command_core";

    // ── 手搓首块 10μm 掩模版的三件中间物（只走合成台）─────────────────────

    /** 高纯石英 —— 首块掩模版手搓路线的第 1 步；只允许合成台配方。 */
    public static final String HIGH_PURITY_QUARTZ = "high_purity_quartz";
    /** 手工抛光基板 —— 手搓路线第 2 步；只允许合成台配方。 */
    public static final String HAND_POLISHED_SUBSTRATE = "hand_polished_substrate";
    /** 手工镀铬涂胶基板 —— 手搓路线第 3 步；只允许合成台配方。 */
    public static final String HAND_COATED_BLANK = "hand_coated_blank";

    // ── 档位专属：机器控制模块 ─────────────────────────────────────────────

    /**
     * 某一档<b>机器控制模块</b>的短 id。
     *
     * @param tier 档位（0..3）
     * @return 形如 {@code "machine_control_module_10um"}
     * @throws IllegalArgumentException 档位越界
     */
    public static String controlModuleId(int tier) {
        requireTier(tier);
        return "machine_control_module_" + LithographyProcess.TIER_KEYS[tier];
    }

    /**
     * 把短 id 拼成完整 id（{@code unit_operations:xxx}）。
     *
     * @param shortId 本类 / {@link LithographyProcess} 给的短 id
     * @return 完整 id
     */
    public static String fullId(String shortId) {
        return LithographyProcess.NS + ":" + shortId;
    }

    /** 某一档机器控制模块的<b>完整</b> id。 */
    public static String fullControlModuleId(int tier) {
        return fullId(controlModuleId(tier));
    }

    /** 入参校验（与 {@link LithographyProcess} 同口径：越界一律抛，不静默给 0）。 */
    private static void requireTier(int tier) {
        if (tier < 0 || tier >= LithographyProcess.TIER_COUNT) {
            throw new IllegalArgumentException("光刻制程档位越界: " + tier);
        }
    }
}

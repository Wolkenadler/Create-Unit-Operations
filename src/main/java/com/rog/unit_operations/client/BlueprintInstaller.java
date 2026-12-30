/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client;

import com.rog.unit_operations.UnitOperations;

import com.simibubi.create.foundation.utility.CreatePaths;

import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.fml.event.lifecycle.FMLClientSetupEvent;

import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.Path;

/**
 * <b>把 jar 里随包发的 Create 蓝图（{@code .nbt}）复制到 Create 认的那个文件夹</b> ——
 * 客户端启动各一次。
 *
 * <h2>🔴 为什么必须"复制"而不是"让 Create 直接读 jar"</h2>
 * {@code javap -p} 核过 Create 1.21.1-6.0.10（{@code com.simibubi.create.foundation.utility.CreatePaths}），
 * 原始输出：
 * <pre>
 * public static final java.nio.file.Path GAME_DIR;
 * public static final java.nio.file.Path CONFIG_DIR;
 * public static final java.nio.file.Path MODS_DIR;
 * public static final java.nio.file.Path SCHEMATICS_DIR;
 * public static final java.nio.file.Path UPLOADED_SCHEMATICS_DIR;
 * </pre>
 * 其 {@code static {}} 逐字是：
 * <pre>
 * GAME_DIR              = FMLPaths.GAMEDIR.get()
 * CONFIG_DIR            = FMLPaths.CONFIGDIR.get()
 * MODS_DIR              = FMLPaths.MODSDIR.get()
 * SCHEMATICS_DIR        = GAME_DIR.resolve("schematics")
 * UPLOADED_SCHEMATICS_DIR = SCHEMATICS_DIR.resolve("uploaded")
 * </pre>
 * 而 {@code ClientSchematicLoader#refresh()}（客户端类）逐字做：
 * <pre>
 * FilesHelper.createFolderIfMissing(CreatePaths.SCHEMATICS_DIR);
 * Files.list(CreatePaths.SCHEMATICS_DIR)   // 过滤 .nbt ⇒ availableSchematics
 * </pre>
 * {@code SchematicTableScreen#init()} 里调 {@code CreateClient.SCHEMATIC_SENDER.refresh()}
 * ⇒ <b>Create 只认"游戏目录（实例根）下的 {@code schematics/}"这一个文件系统目录</b>，
 * <b>不按 namespace 扫、不读 jar、不读资源包</b>（蓝图物品里只存文件名）。
 * 所以"随包发"的唯一可行动作 = 由我们把文件写进那个目录。
 *
 * <h2>🔴 时机为什么是"客户端启动一次"而不是"打开蓝图界面时"</h2>
 * {@code SchematicTableScreen#init()} <b>每次打开蓝图桌都会重新扫目录</b>
 * （外加一个"Refresh Files"按钮也调 refresh）⇒ 只要在玩家能开蓝图桌之前把文件放好，
 * 之后每次打开都能看见。客户端启动期（{@link FMLClientSetupEvent}）满足这一点，
 * 且**只在启动时跑一次**，不是轮询、不是每 tick（本工程硬口径「别每 tick」）。
 * 不选"打开界面时"：那需要 mixin/事件去钩 Create 的 GUI，侵入第三方代码。
 *
 * <h2>🔴 三条硬约束（逐条对应任务书）</h2>
 * <ol>
 *   <li><b>同名覆盖</b> —— 2026-11-26 测试阶段：还没有外部玩家，蓝图修正必须能到已有实例；
 *       见 {@link #install}。发布前如果要保护玩家改过的文件，再改回 exists 守卫；</li>
 *   <li><b>失败只打日志不崩</b> —— 整个 {@link #install} 体被 {@code try/catch} 包住，
 *       最外层 {@link #installAll} 再兜一层 {@code Throwable}。蓝图装不上只该少一张蓝图，
 *       不该让游戏起不来；</li>
 *   <li><b>只在客户端跑</b> —— 类上 {@code value = Dist.CLIENT}（照 {@link ClientSetup}）：
 *       NeoForge 先读 ASM 扫出来的注解再决定加不加载这个类 ⇒ 专服根本不会加载它。</li>
 * </ol>
 *
 * <h2>⚠️ 它验不到什么</h2>
 * "游戏里蓝图桌到底列不列得出来"要进游戏看（本工程没有客户端自测）。
 * 本类只保证"文件确实被放到 Create 认的那个目录、且不改动玩家已有文件"。
 *
 * @see com.rog.unit_operations.block.LithographyLayout 蓝图内容（光刻机 53+7 格）的权威
 */
@EventBusSubscriber(modid = UnitOperations.MODID, value = Dist.CLIENT)
public final class BlueprintInstaller {

    /**
     * <b>随包发的蓝图清单</b>（jar 内的资源名 = 复制到 {@code schematics/} 的文件名）。
     * <p>🔴 用一张写死的清单，而不是"扫 jar 里的 schematics 目录"：
     * 扫目录会在"多打包了一个半成品文件"时静默多发一张，清单则要求有人显式加一行。
     * <p>资源实际路径 = {@link #RESOURCE_ROOT} + 这里的名字
     * （{@code src/main/resources/assets/unit_operations/schematics/...}）。
     */
    private static final String[] BLUEPRINTS = {
            // 2026-11-26：23 台机器 + 光刻机，共 24 张；显示名 = 文件名（中文）。
            // 生成器 = 工具/gen_blueprint_machines.py（20 台 spec + 磁压机 + 3 张旧布局）。
            "区域熔炼炉蓝图.nbt",
            "直拉单晶炉蓝图.nbt",
            "化学反应池蓝图.nbt",
            "电解池蓝图.nbt",
            "电弧炉蓝图.nbt",
            "划片机蓝图.nbt",
            "抛光机蓝图.nbt",
            "清洗站蓝图.nbt",
            "高温氧化炉蓝图.nbt",
            "匀胶机蓝图.nbt",
            "显影站蓝图.nbt",
            "蚀刻站蓝图.nbt",
            "去胶站蓝图.nbt",
            "检测站蓝图.nbt",
            "掩模写入机蓝图.nbt",
            "溅射台蓝图.nbt",
            "薄膜站蓝图.nbt",
            "贴片机蓝图.nbt",
            "键合机蓝图.nbt",
            "塑封机蓝图.nbt",
            "测试机蓝图.nbt",
            "磁场取向压机蓝图.nbt",
            "分选机蓝图.nbt",
            "光刻机蓝图.nbt",
            // 🔴 2026-12-26 第二批：晶体管计算机（32×5×15 异形单柜阵 · 1,068 结构格 + 3 标准端口 + 控制器）。
            //    生成器 = 工具/gen_blueprint_transistor.py（布局来自 TransistorComputerLayout 字面量）。
            "晶体管计算机蓝图.nbt",
            // 🔴 2026-12-27：1980 年代小型机核心（5×5×4 · 52 格 + 3 标准端口 + 控制器）。
            //    生成器 = 工具/gen_blueprint_minicomputer.py（布局来自 MinicomputerLayout 字面量）。
            "小型机蓝图.nbt",
            // 🔴 2026-12-26 气体机器第一批：深冷空分塔 5×7×5（50 格）/ 合成氨塔 5×6×5（39 格）。
            //    生成器 = 工具/gen_blueprint_gas.py（布局来自 GasMachineSpecs 字面量）。
            "深冷空分塔蓝图.nbt",
            "合成氨塔蓝图.nbt",
            // 2026-12-26 气体机器第二批四台（新版四台第 5 版布局）：
            "蒸汽重整炉蓝图.nbt",
            "臭氧发生器蓝图.nbt",
            "气相沉积炉蓝图.nbt",
            "气体混配器蓝图.nbt",
            // 2026-12-27 气体线第七台：大气收集机 5×4×4（52 格）。
            "大气收集机蓝图.nbt",
            // 2026-12-27 气体线第八台（第 4 期）：灌装台 5×4×3（37 格）。
            "灌装台蓝图.nbt",
            // 🔴 2026-12-28 冶金缺失机器 5 台 + 板框压滤机 1 台（生成器 = 工具/gen_blueprint_gas.py，
            //    布局来自 MetallurgyMachineSpecs 字面量）。
            "焙烧回转窑蓝图.nbt",
            "熔铸炉蓝图.nbt",
            "真空电弧炉蓝图.nbt",
            "真空烧结炉蓝图.nbt",
            "选矿浸出槽蓝图.nbt",
            // 2026-12-28 板框压滤机（压滤套件 预览/新一系-压滤-20261228；生成器同上）。
            "板框压滤机蓝图.nbt",
            // 2026-12-28 机床 / 车床重置 2 台
            "车床蓝图.nbt",
            "卧式铣床蓝图.nbt",
            // 🔴 2026-12-28 计算设备新架构 v6：两套省事版新蓝图（生成器 = 工具/gen_blueprint_computer.py）。
            //    只铺终端 + 机柜 + 数据接线柱 data_connector，不含 Links；拉线版铺完手动补 17 根数据线。
            "小型机房-最省蓝图.nbt",
            "晶体管机房-拉线分散蓝图.nbt",
            // 🔴 2026-12-28 终局奇观 6 台（生成器 = 工具/gen_blueprint_gas.py，
            //    布局来自 EndgameMachineSpecs 字面量）。
            "超固态物质聚合场蓝图.nbt",
            "分子重组仪蓝图.nbt",
            "虚空蒸馏塔蓝图.nbt",
            "基岩合金熔铸炉蓝图.nbt",
            "空间压缩工厂蓝图.nbt",
            "基岩合金锻造台蓝图.nbt",
            // 🔴 2026-12-29 火力发电机组（生成器 = 工具/gen_blueprint_gas.py，
            //    布局来自 ThermalPowerSpec.java）。
            "火力发电机组蓝图.nbt",
            // 🔴 2026-12-29 氢氧燃料电池发电机组（生成器 = 工具/gen_blueprint_gas.py，
            //    布局来自 FuelCellPlantSpec.java）。
            "氢氧燃料电池发电机组蓝图.nbt",
            // 🔴 2026-12-29 太阳能光伏电站（生成器 = 工具/gen_blueprint_gas.py，
            //    布局来自 SolarPvPlantSpec.java）。
            "太阳能光伏电站蓝图.nbt",
    };

    /**
     * <b>旧版 ASCII 蓝图（2026-11-26 之前）→ 当初随包发的 md5</b>。
     *
     * <p>中文蓝图与旧 ASCII 蓝图是同一份内容；升级后如果旧文件还在，
     * 蓝图桌会同时列出中英两份。这里<b>只记录、不删除</b>：
     * 旧文件名可能已经被玩家的蓝图物品 / 蓝图炮引用，删文件会让那些物品失效。
     * 日志里说明「未修改 / 已修改」，玩家想清理再自己删。
     */
    private static final java.util.Map<String, String> LEGACY = java.util.Map.of(
            "zone_refiner_5x3x3.nbt", "57cd1024b187012ff04118e9e26334fb",
            "crystal_puller_3x3x6.nbt", "8ff89be24599d41b1e9ff7755f37f978",
            "lithography_5x3x4.nbt", "ed6cc1d0c24ea78a21455b955fef4017");

    /** jar 内蓝图的资源根（以 {@code /} 开头 = 从 classpath 根解析）。 */
    private static final String RESOURCE_ROOT = "/assets/unit_operations/schematics/";

    private BlueprintInstaller() {
    }

    /**
     * <b>客户端加载期</b>把蓝图装进 {@code CreatePaths.SCHEMATICS_DIR}。
     * <p>用 {@code enqueueWork} 而不直接跑：文件 IO 不该占着并行加载的工作线程
     * （写法与 {@code ClientSetup#onClientSetup} 一致；两者互不干扰 —— 事件订阅是逐类的）。
     *
     * @param event 客户端加载事件（mod 总线）
     */
    @SubscribeEvent
    public static void onClientSetup(FMLClientSetupEvent event) {
        event.enqueueWork(BlueprintInstaller::installAll);
    }

    /** 把 {@link #BLUEPRINTS} 里的每一份都装一遍；单份失败不影响其余。 */
    private static void installAll() {
        Path dir;
        try {
            // 🔴 直接读 Create 的公开常量，绝不自己拼 "schematics" —— 拼错/版本改名都会静默失效。
            dir = CreatePaths.SCHEMATICS_DIR;
        } catch (Throwable t) {
            UnitOperations.LOGGER.warn("[蓝图] 拿不到 Create 的蓝图目录，跳过安装", t);
            return;
        }
        noticeLegacy(dir);
        for (String fileName : BLUEPRINTS) {
            try {
                install(dir, fileName);
            } catch (Throwable t) {
                // 一份失败不能拖垮其余，更不能崩游戏。
                UnitOperations.LOGGER.warn("[蓝图] 安装 {} 失败（已跳过）", fileName, t);
            }
        }
    }

    /**
     * <b>只提示、不删除</b>旧 ASCII 蓝图。
     * <p>旧文件名可能已经被玩家的蓝图物品 / 蓝图炮引用；删文件会让那些物品失效。
     * 这里留一条 info 日志（未修改 / 已修改），玩家想清理再自己删。
     */
    private static void noticeLegacy(Path dir) {
        LEGACY.forEach((fileName, md5) -> {
            Path old = dir.resolve(fileName);
            try {
                if (!Files.isRegularFile(old)) {
                    return;
                }
                String state = md5.equals(md5(old)) ? "未修改" : "已被玩家修改";
                UnitOperations.LOGGER.info(
                        "[蓝图] 旧版 {} 仍在（{}）；与中文蓝图并存，未删除以免破坏已有引用", fileName, state);
            } catch (Throwable t) {
                UnitOperations.LOGGER.warn("[蓝图] 检查旧版 {} 失败（已跳过）", fileName, t);
            }
        });
    }

    /** @return 文件 md5（小写十六进制）；读不了返回空串（不匹配任何常量）。 */
    private static String md5(Path file) {
        try (InputStream in = Files.newInputStream(file)) {
            java.security.MessageDigest digest = java.security.MessageDigest.getInstance("MD5");
            byte[] buf = new byte[8192];
            int n;
            while ((n = in.read(buf)) > 0) {
                digest.update(buf, 0, n);
            }
            StringBuilder out = new StringBuilder(32);
            for (byte b : digest.digest()) {
                out.append(String.format("%02x", b));
            }
            return out.toString();
        } catch (Throwable t) {
            return "";
        }
    }

    /**
     * 装<b>一份</b>蓝图。
     * <p>🔴 2026-11-26 测试阶段：<b>同名覆盖</b>。还没有外部玩家，蓝图修正
     * （尤其是两台竖炉切新布局）必须能到已有实例；发布前要保护玩家改过的文件，
     * 再把这里改回 {@code Files.exists} 守卫。
     *
     * @param dir      目标目录（{@code CreatePaths.SCHEMATICS_DIR}）
     * @param fileName 文件名（同时是 jar 内资源名）
     */
    private static void install(Path dir, String fileName) throws Exception {
        Path target = dir.resolve(fileName);
        Files.createDirectories(dir);
        String resource = RESOURCE_ROOT + fileName;
        try (InputStream in = BlueprintInstaller.class.getResourceAsStream(resource)) {
            if (in == null) {
                // jar 里没有这份资源（打包漏了 / 路径改名）—— 明确报出来，别当成功。
                UnitOperations.LOGGER.warn("[蓝图] jar 里找不到资源 {}，跳过 {}", resource, fileName);
                return;
            }
            Files.copy(in, target, java.nio.file.StandardCopyOption.REPLACE_EXISTING);
        }
        UnitOperations.LOGGER.info("[蓝图] 已安装/更新 {} -> {}", fileName, target);
    }
}

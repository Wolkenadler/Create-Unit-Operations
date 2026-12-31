/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.dev.gametest;

import java.lang.reflect.Method;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;

/**
 * <b>只给本机离线 runGameTestServer 用的 DevLaunch 最小替身</b>（dev-only，不进 jar）。
 *
 * <p>背景：ModDevGradle 2.0.91 把每条 run 的 mainClass 固定为
 * {@code net.neoforged.devlaunch.Main}，并把 {@code net.neoforged:DevLaunch:1.0.1}
 * 注入 run 的 runtimeClasspath。本机 Gradle 缓存里没有 DevLaunch 的 jar，
 * {@code --offline} 会直接报 “Could not download DevLaunch-1.0.1.jar”。
 *
 * <p>这里做的事与 DevLaunch 在本机 run 里等价：读取 MDG 生成的
 * {@code @build/moddev/gameTestServerRunProgramArgs.txt}：
 * <ul>
 *   <li>以 {@code #} 开头是注释、空行跳过；</li>
 *   <li>第一个有效行 = 目标 mainClass（{@code cpw.mods.bootstraplauncher.BootstrapLauncher}）；</li>
 *   <li>其余有效行 = 该 mainClass 的 program args（run-type 参数 + 用户参数）；</li>
 *   <li>JVM 参数（{@code -p} / {@code --add-opens} / {@code -D...}）已经由 java 启动器
 *       展开 {@code @gameTestServerRunVmArgs.txt} 生效，本类无需再管。</li>
 * </ul>
 * 然后在当前 JVM 里反射调用目标 mainClass.main(String[])。GameTestServer 的
 * {@code System.exit(失败 required 数)} 会直接成为本次 JVM 的退出码，Gradle 照常收到。
 *
 * <p>只用于 {@code runGameTestServer} 这一条 run 的 mainClass 覆盖；
 * 不碰生产代码、不碰其它 run，也不增加任何发布依赖。
 */
public final class DevLaunchShim {

    private DevLaunchShim() {
    }

    public static void main(String[] args) throws Exception {
        List<String> tokens = new ArrayList<>();
        for (String arg : args) {
            if (arg.startsWith("@")) {
                Path file = Path.of(arg.substring(1));
                for (String line : Files.readAllLines(file, StandardCharsets.UTF_8)) {
                    String token = line.trim();
                    if (token.isEmpty() || token.startsWith("#")) {
                        continue;
                    }
                    tokens.add(unquote(token));
                }
            } else {
                tokens.add(unquote(arg));
            }
        }
        if (tokens.isEmpty()) {
            System.err.println("[DevLaunchShim] no program args (missing @programArgs file?)");
            System.exit(2);
            return;
        }
        String mainClass = tokens.get(0);
        String[] gameArgs = tokens.subList(1, tokens.size()).toArray(new String[0]);
        System.out.println("[DevLaunchShim] mainClass=" + mainClass + " argCount=" + gameArgs.length);
        System.out.flush();

        Class<?> target = Class.forName(mainClass, true,
                Thread.currentThread().getContextClassLoader());
        Method main = target.getMethod("main", String[].class);
        main.setAccessible(true);
        try {
            main.invoke(null, (Object) gameArgs);
        } catch (java.lang.reflect.InvocationTargetException e) {
            Throwable cause = e.getCause();
            if (cause instanceof Error err) {
                throw err;
            }
            if (cause instanceof Exception ex) {
                throw ex;
            }
            throw new RuntimeException(cause);
        }
        // 注意：dev server 的 BootstrapLauncher.main 会启动非守护的 server 线程后立即返回，
        // 不能在这里 System.exit（会把还在启动的 GameTestServer 杀掉）。
        // 返回后 JVM 由非守护 server 线程保持存活；GameTestServer 成功/失败收尾会在
        // onServerExit 里自己 System.exit(失败 required 数)。启动崩溃导致 JVM 自然退出的
        // 假绿由外部 run-gametest.ps1 的日志标记校验（All N required tests passed /
        // GAME TESTS COMPLETE / Game test server shutting down + 退出码）拦截。
        System.out.println("[DevLaunchShim] target main (" + mainClass
                + ") returned; non-daemon server thread keeps the JVM alive");
        System.out.flush();
    }

    /** MDG 的 RunUtils.escapeJvmArg 对含空白/引号的参数会用双引号包起来；这里做最小还原。 */
    private static String unquote(String token) {
        if (token.length() >= 2 && token.startsWith("\"") && token.endsWith("\"")) {
            String inner = token.substring(1, token.length() - 1);
            return inner.replace("\\\"", "\"").replace("\\\\", "\\");
        }
        return token;
    }
}

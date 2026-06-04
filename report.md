# 基于 frida-trace 构建 Android 应用方法调用图实验报告

## 一、实验目的

本次实验基于 Frida 动态插桩工具，对 Android 应用运行过程中的方法进行追踪，并将采集结果转换为浏览器可直接查看的可视化页面。实验目标包括：

- 配置 Android 模拟器和 Frida 运行环境；
- 使用 `frida-server` 连接 Android 进程；
- 使用 `frida-trace` 对目标 App 方法进行插桩追踪；
- 编写 Python 脚本解析 trace 日志；
- 生成方法调用图、时间线和调用树形式的 HTML 页面；
- 将结果上传到 GitHub，便于通过链接展示。

本次实验分析对象为 Mihon Android 应用，目标包名为 `app.mihon.dev`。

## 二、实验环境

| 项目 | 内容 |
| --- | --- |
| 主机系统 | macOS |
| Android 环境 | Android Studio 模拟器 |
| 目标应用 | Mihon Debug APK |
| 目标包名 | `app.mihon.dev` |
| Frida 版本 | `17.10.1` |
| 设备架构 | `arm64-v8a` |
| Frida Server | `frida-server-17.10.1-android-arm64` |
| 主要工具 | `adb`、`frida-tools`、`frida-trace`、Python、GitHub Pages |

Frida 工具链通过 Python 虚拟环境安装：

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install frida-tools frida
```

通过以下命令确认模拟器连接状态：

```bash
adb devices
```

通过以下命令确认设备架构：

```bash
adb shell getprop ro.product.cpu.abi
```

输出结果为：

```text
arm64-v8a
```

因此选择对应的 `frida-server-17.10.1-android-arm64`。

## 三、实验过程

### 1. 配置 Android 模拟器

实验初期，使用的模拟器执行 `adb root` 时出现：

```text
adbd cannot run as root in production builds
```

该问题说明当前模拟器系统镜像属于 production build，不适合直接运行 `frida-server`。之后重新选择 Google APIs 类型的 Android 系统镜像，并确认模拟器能够被 `adb` 正常识别。

### 2. 安装并启动目标应用

Mihon 项目的基础 applicationId 为：

```text
app.mihon
```

Debug 构建类型配置了后缀：

```text
.dev
```

因此实际安装到模拟器中的包名为：

```text
app.mihon.dev
```

使用以下命令启动应用：

```bash
adb shell monkey -p app.mihon.dev 1
```

### 3. 使用 frida-trace 追踪方法

最初尝试追踪具体业务方法，例如：

```bash
frida-trace -U -N app.mihon.dev -j 'tachiyomi.domain.chapter.service.ChapterRecognition!parseChapterNumber'
```

但返回：

```text
Started tracing 0 functions
```

说明该方法在当前时刻没有匹配到或尚未加载。之后改为先追踪更容易命中的 Application 相关方法：

```bash
frida-trace -U -N app.mihon.dev -j '*Application*!*' 2>&1 | tee frida-trace.log
```

该命令成功生成并加载 Frida handler，日志保存为：

```text
frida-trace.log
```

日志中包含大量类似记录：

```text
ApplicationRuntime.$init: Loaded handler at ...
ApplicationPackageManager.get: Loaded handler at ...
GetApplicationRelease.await: Loaded handler at ...
```

说明 `frida-trace` 已经成功对目标进程中的方法进行插桩。

### 4. 解析日志并生成可视化结果

实验中编写 Python 脚本对 `frida-trace.log` 进行解析，提取被插桩的方法、类和包信息，并生成浏览器可查看的 HTML 页面。

首先生成普通方法调用图：

```text
callgraph.html
```

该图以节点和连线形式展示方法之间的关系。

随后为了更接近课堂展示效果，又生成了时间线和调用树形式的页面：

```text
index.html
```

对应生成脚本为：

```text
trace_to_timeline.py
```

最终结果页面包含：

- `Relative Timeline`：按照 trace 记录顺序展示相对时间线；
- `Call Tree / Instrumented Method Tree`：按照包、类、方法组织成树状结构；
- `Top Classes`：统计被插桩方法数量最多的类。

## 四、实验结果

最终生成的主要文件如下：

| 文件 | 作用 |
| --- | --- |
| `frida-trace.log` | Frida 追踪日志 |
| `trace_to_graph.py` | 生成普通方法调用图的脚本 |
| `trace_to_timeline.py` | 生成时间线和调用树页面的脚本 |
| `callgraph.html` | 普通方法调用图页面 |
| `index.html` | 最终展示用的时间线/调用树页面 |

项目已上传至 GitHub 仓库：

```text
https://github.com/YichangLi16/frida-callgraph
```

开启 GitHub Pages 后，可通过以下链接查看展示结果：

```text
https://yichangli16.github.io/frida-callgraph/
```

需要说明的是，本实验生成的不是整个 Mihon 项目的静态全量调用图，而是基于 Frida 在 Android 模拟器运行过程中采集到的动态追踪结果。也就是说，图中展示的是本次运行和操作过程中被 `frida-trace` hook 到的方法集合及其相对顺序。

### 1. 时间线与调用树展示

下图为最终生成的时间线和调用树页面。页面上方展示了被插桩方法数量、类数量、包数量以及 Mihon/Tachiyomi 相关方法数量；中间区域展示相对时间线；下方展示方法树和 Top Classes 统计。

![时间线与调用树展示](report-assets/timeline-overview.png)

### 2. 普通方法调用图局部

下图为普通方法调用图的局部展示。图中节点表示方法，边表示根据日志解析出的调用或顺序关系。

![方法调用图局部](report-assets/callgraph-detail.png)

### 3. 普通方法调用图整体

下图为普通调用图的整体效果。由于 hook 范围较大，节点和连线较多，因此整体图较为密集。

![方法调用图整体](report-assets/callgraph-overview.png)

## 五、与 Codex 协作完成实验的流程

本次实验过程中，我借助 Codex 辅助完成了环境配置、命令排错、日志解析、页面生成和 GitHub 上传。

首先，我向 Codex 提供了课堂任务要求：基于 `frida-trace` 实现代码，构建 Android 应用方法调用图，并要求结果可以通过浏览器直接浏览。Codex 根据任务要求给出了完整操作流程，包括 Frida 安装、Android 模拟器配置、`frida-server` 启动、APK 安装、`frida-trace` 追踪、Python 解析日志以及 HTML 可视化页面生成。

在安装 Frida 时，我遇到了 `pip: command not found` 和 `externally-managed-environment` 问题。Codex 判断这是因为 macOS 中 Homebrew 管理的 Python 不适合直接全局安装 pip 包，并指导我使用 Python 虚拟环境安装 Frida 工具链。

在配置模拟器时，我遇到了 `adb root` 失败的问题。Codex 分析后指出当前模拟器镜像不适合运行 `frida-server`，并指导我重新选择 Google APIs 或 AOSP 类型的模拟器镜像。之后根据设备架构 `arm64-v8a`，Codex 指导我下载对应版本的 `frida-server`。

在运行目标应用时，我最初使用了错误包名 `app.mihon.debug`，导致出现：

```text
No activities found to run
```

Codex 通过检查 Mihon 项目的 Gradle 配置和设备中已安装包，确认 Debug 包实际名称为 `app.mihon.dev`。随后目标应用成功启动。

在使用 `frida-trace` 时，我遇到了命令粘贴混乱、Java 方法查询格式错误以及 `Started tracing 0 functions` 等问题。Codex 逐步帮助我简化命令，并从具体业务方法追踪调整为先追踪更容易命中的 Application 相关方法，最终成功生成 `frida-trace.log`。

之后，Codex 编写 Python 脚本将日志转换为 HTML 可视化页面。最初生成的是普通网络调用图，但展示效果较密集。根据课堂示例和网上参考图，Codex 进一步调整展示方式，生成了更适合作业展示的“时间线 / 调用树”形式页面。

最后，Codex 指导我在 GitHub 上创建公开仓库 `frida-callgraph`，上传实验文件，并说明如何开启 GitHub Pages，使老师可以通过链接直接查看结果。

## 六、总结

本次实验完成了从 Android 应用运行、Frida 动态插桩、日志采集、Python 解析到浏览器可视化展示的完整流程。通过本次实验，我掌握了 Frida 在 Android 动态分析中的基本使用方式，也理解了动态调用图与静态全量调用图之间的区别。

实验结果展示了目标应用在运行过程中被 Frida 捕获到的方法集合，并通过时间线、调用树和方法调用图形式进行展示。后续如果需要进一步提升结果准确性，可以继续修改 Frida handler，在 `onEnter` 和 `onLeave` 中记录真实时间戳、线程 ID 和调用深度，从而生成更接近 Traceview 的真实方法耗时调用树。


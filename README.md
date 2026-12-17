# DroidDeck-LX04 · 小爱触屏音箱的桌面终极形态

> **让吃灰的小爱触屏音箱（LX04）满血重生 —— 化身 60fps 桌面副屏、Macro Deck 宏控制台、PC 硬件监控仪、多平台 AI 余额看板与无线投屏终端。**

[![Platform](https://img.shields.io/badge/Platform-Windows%2010%2F11%20%2B%20XiaoAI%20LX04-0A84FF?style=flat-square)](#)
[![Android](https://img.shields.io/badge/Android-8.0%2B%20(84KB%20Native%20APK)-34C759?style=flat-square)](#)
[![License](https://img.shields.io/badge/License-MIT-F59E0B?style=flat-square)](LICENSE)

`DroidDeck-LX04` 是 **DroidDeck** 针对 **小米小爱触屏音箱（LX04，4 英寸 `800×480` 横屏）** 深度定制的专属版本：PC 端可视化控制台内置 **LX04 拟真壳体预览**，音箱端为 **84 KB 纯原生 Java APK**（零 WebView、极低内存占用、60fps 丝滑动画），开箱即用。

> [!IMPORTANT]
> - **适用前提**：该应用仅适用于**已完成刷机**（已开启 ADB 调试并支持安装第三方 APK）的小米小爱触屏音箱 LX04；未刷机的原厂官方固件无法直接安装，请先自行完成刷机后再使用本项目。
> - **独立 App 声明**：**本项目只是一个独立的第三方安卓 App，并非刷机包或系统固件**，不会修改、覆盖或影响您音箱里已刷好的系统，随时可像普通应用一样正常退出或卸载。设备是否保留小爱语音等原生功能与本软件无关，仅取决于您所刷入的刷机包本身是否保留。

> 📌 **版本说明**：本仓库为 **小爱触屏音箱 LX04 专版**；通用全安卓手机/平板版本（`DroidDeck`）将在后续独立演进。

---

## 📸 界面实机预览

### 电脑信息，近在眼底
> 抬眼即是桌面全景：CPU / 内存实时环形监控、像素风多日天气、物理阻尼音量滑块、媒体控制与一键显示桌面，全都在 4 英寸触屏上有序排布。

<p align="center">
  <img src="docs/preview-home.jpg" alt="DroidDeck-LX04 主仪表盘" width="760" />
</p>

---

### AI 消耗，一触洞悉
> 余额数字滚动、24 周活跃热力图与 14 天趋势曲线 **三卡联动切换**；轻触屏幕即可在 DeepSeek、OpenRouter、WorkBuddy、Qoder、ZCode 等多平台间瞬切，额度与使用节奏一目了然。

<table>
  <tr>
    <td align="center" width="50%">
      <img src="docs/preview-ai-deepseek.jpg" alt="AI 用量看板 - DeepSeek" />
      <br /><sub><b>DeepSeek 实时余额、活跃热力图与趋势曲线</b></sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/preview-ai-openrouter.jpg" alt="AI 用量看板 - OpenRouter" />
      <br /><sub><b>一触联动切换至 OpenRouter（自动切换币种与历史曲线）</b></sub>
    </td>
  </tr>
</table>

---

### 三套听歌皮肤，沉浸每一段旋律
> 自动接管电脑正在播放的音乐与同步歌词，提供 **黑胶唱片**、**全屏歌词**、**氛围海报** 三种沉浸式全屏视图，让闲置音箱秒变桌面歌词机。

<table>
  <tr>
    <td align="center" width="33%">
      <img src="docs/preview-music-vinyl.jpg" alt="黑胶模式" />
      <br /><sub><b>黑胶模式</b> · 旋转封面与同步歌词</sub>
    </td>
    <td align="center" width="33%">
      <img src="docs/preview-music-lyrics.png" alt="全屏歌词模式" />
      <br /><sub><b>全屏歌词</b> · 逐句聚焦大字滚动</sub>
    </td>
    <td align="center" width="33%">
      <img src="docs/preview-music-poster.jpg" alt="海报氛围模式" />
      <br /><sub><b>海报模式</b> · 专辑弥散光晕背景</sub>
    </td>
  </tr>
</table>

---

### 常用软件，一触即达
> 一键自动提取电脑本地软件高清图标，秒变专属桌面 Macro Deck 快捷启动台，工作聊天应用随点随开。

<p align="center">
  <img src="docs/preview-apps.png" alt="应用快捷启动页" width="760" />
</p>

---

### 大格大字，随心伸缩
> 无论是 `1×1` 精致小格还是 `3×2` / `6×3` 巨幕大格，**时钟、番茄专注、波形监控、单指标与功能瓷砖** 都会按卡片实际尺寸自动放大字号与图标并防裁切，远距离扫一眼也清晰饱满。

<p align="center">
  <img src="docs/preview-adaptive-clock.png" alt="大格子自适应时钟预览" width="760" />
</p>

---

## 🖥️ PC 端可视化控制台（DroidDeck Studio）

### 所见即所得，排版如拼积木
> 内置 **LX04 拟真壳体实时预览**，支持多页面自由增删、重命名与拖拽排序；右侧属性面板提供全尺寸快捷样式、纯白线性图标库、本地软件图标提取与一键同步设备，支持按当前前台软件自动切换对应页面。

<p align="center">
  <img src="docs/studio-editor.jpg" alt="DroidDeck Studio Bento 可视化排版" width="820" />
</p>

### 有线无线一键投屏，ADB 零门槛
> 自动发现 USB / Wi-Fi 连接的 LX04 设备，无需敲命令行即可 **一键安装 APK**、**一键启动客户端** 与 **scrcpy 超清投屏反控**；支持自定义码率、帧率、窗口置顶与投屏常亮，针对 Android 8.1 做了专属兼容优化。

<p align="center">
  <img src="docs/studio-scrcpy.jpg" alt="DroidDeck Studio 超清投屏与 ADB 管理" width="820" />
</p>

### 全局联动与 AI 接入，一站式掌控
> 集中管理电脑名称、歌词同步提前量、天气城市一键定位、开机静默自启、全屏媒体自动呼出与已连接设备状态；下方内置 **多平台 Agent API 接入中心**，所有 Key 仅保存在本地电脑，支持模拟消耗与一键刷新全部余额。

<p align="center">
  <img src="docs/studio-settings.jpg" alt="DroidDeck Studio 全局设置与 AI API 接入" width="820" />
</p>

> 🎬 项目内还附带一份离线网页端动效宣传片 [`docs/promo.html`](docs/promo.html)，双击即可在浏览器预览完整动效并一键录制导出高清视频。

---

## ✨ 核心特性

- **⚡ 极致轻量（APK 仅 84 KB！）**：专为 LX04 仅有 512MB 运存与有限存储的硬件环境打造——**零 WebView、零 Flutter/React Native 框架、零第三方重型 SDK**，全手写纯原生 Java + Canvas 自绘动效；安装不到 1 秒、长期常驻几乎不吃内存，老硬件也能稳跑 60fps 丝滑动画。
- **🔔 Windows 原生消息通知推送 & 灵动岛胶囊**：免管理员权限实时同步电脑上的 **微信 / QQ / 飞书 / 钉钉 / 浏览器** 系统通知到 LX04 顶部弹窗，采用 **Liquid Glass 液态玻璃 + 顶部胶囊灵动展开** 动效，支持隐私保护模式与屏蔽词过滤；所有操作反馈同步升级为顶部悬浮 **灵动岛小胶囊**。
- **🎨 Bento 仪表盘自由排版 & 全组件自适应缩放**：内置 `主仪表盘`、`效率与媒体`、`AI用量` 三个默认页面，支持 `6×3` 与 `4×2` 网格自由切换、长按拖拽排序、双击/按钮重命名页面、18 种快捷尺寸（`1×1` ~ `6×3`），时钟/番茄钟/波形/监控/瓷砖字号与图标随卡片大小自动缩放；PC 控制台遵循 **Apple HIG** 规范设计（Liquid Glass 浮层 + macOS 原生胶囊开关）。
- **⚡ 开机自动唤醒与无感常驻**：支持 **Windows 开机静默自启** + **电脑启动自动唤醒并拉起设备端 DroidDeck**（支持 USB 与已配对无线 ADB，开机后自动亮屏解锁打开 App，彻底免手动点击）。
- **🤖 多平台 AI Agent 余额与用量看板**：
  - 内置 **WorkBuddy、Qoder、ZCode、DeepSeek、OpenRouter、SiliconFlow、Moonshot、OneAPI/NewAPI、自定义接口**；
  - 独立拆分为 **数字余额卡（NumberFlow 滚动动画）**、**24 周活跃热力图**、**14 天消耗趋势曲线** 与 **全景看板**；
  - 支持 **多卡联动切换（`🔗`）** 与 **独立切换**，支持 `CNY (¥)` / `USD ($)` / `PTS (积分)` 与自定义换算汇率，内置演示模式可零配置体验。
- **💻 PC 实时硬件监控**：支持 **环形仪表盘（CPU / 内存 / GPU / 电池 / 磁盘）** 与实时波形曲线，免安装额外驱动即可监控 Windows PC 状态。
- **🎵 自适应影音与同步歌词（全屏游戏可用）**：自动接管 Windows 正在播放的音乐/视频（网易云、QQ 音乐、Spotify、B 站等），显示封面、进度条与同步歌词；切歌/暂停与静音采用 **WinRT SMTC + CoreAudio 底层直控**，全屏打游戏时也能丝滑操控不失效。
- **🎚️ 物理阻尼音量滑块（Wake Slider）**：无滑块刻度条设计，支持 60fps 弹簧波浪物理动画与震动反馈，竖向/横向卡片自动适配。
- **🌤️ 像素风实时天气 & 翻页时钟 & 番茄专注**：多日预报像素天气卡、点击时钟直达全屏翻页时钟、桌面番茄钟。
- **🚀 Macro Deck 宏按键 & 软件自动切页**：一键提取本地软件图标、支持快捷键组合/打开网页/启动软件/系统控制，支持按当前前台窗口自动切换对应页面。
- **📺 scrcpy 有线 / 无线投屏与 ADB 管理**：内置 `adb` 与 `scrcpy`，支持一键向 LX04 推送安装 APK、USB 有线免 Wi-Fi 延迟直连、有线与无线键鼠反控。

---

## 📦 快速开始（普通用户推荐）

前往右侧 **[Releases](../../releases)** 页面下载最新安装包：

| 文件 | 说明 |
| --- | --- |
| `DroidDeck-LX04-Win64.zip` | Windows 64 位绿色免安装版（内含 `DroidDeck.exe`、`scrcpy`、`adb` 与 `DroidDeck.apk`） |
| `DroidDeck-LX04.apk` | 小爱触屏音箱 LX04 独立客户端（纯原生 Java，约 76 KB） |

### 第 1 步：启动 Windows PC 端
1. 解压 `DroidDeck-LX04-Win64.zip` 到任意目录，双击运行 **`DroidDeck.exe`**。
2. 程序会在右下角系统托盘常驻，并自动在浏览器打开可视化控制台（默认 `http://127.0.0.1:18191`）。
3. 首次运行会自动在同目录生成默认 `config.json`（包含 **主仪表盘**、**效率与媒体**、**AI用量** 三个预设页面）。

### 第 2 步：安装 APK 到小爱触屏音箱 LX04
> 前提：小爱触屏音箱 LX04 已刷入/开启 ADB 调试（Micro-USB 数据线连接电脑）。

1. 用数据线将 LX04 连接到电脑。
2. 打开 PC 控制台，切换到 **「📺 投屏与 ADB 设备」** 标签页。
3. 在识别到的设备卡片上点击 **「📦 一键安装 APK」**，等待提示安装成功即可。
4. （可选）也可手动执行：
   ```powershell
   adb install -r DroidDeck-LX04.apk
   ```

### 第 3 步：连接音箱与电脑
- **Wi-Fi 无线连接（推荐）**：确保 LX04 与电脑在同一局域网，打开音箱上的 `DroidDeck`，软件会通过 UDP 广播自动发现并连接电脑；若未自动连上，点击右上角连接按钮手动输入电脑局域网 IP。
- **USB 有线直连（零延迟）**：连接数据线后，在 PC 控制台点击 **「🔌 建立 USB 面板通道」**，在音箱端选择 **USB 有线直连** 即可。

### 第 4 步：配置 AI 用量监控（可选）
1. 在 PC 控制台切换到 **「🤖 AI Agent 余额」** 页面。
2. 选择平台预设（如 DeepSeek、WorkBuddy、Qoder、ZCode、OpenRouter 等），填入对应 API Key 即可实时同步余额、消耗曲线与活跃热力图。
3. 未配置真实 Key 前，也可开启 **演示模式** 体验完整动态效果。

---

## 🛠️ 从源码运行与构建

### 环境要求
- **PC 端**：Windows 10 / 11，Python 3.11+（推荐 3.13）
- **Android 端**：JDK 11+，Android SDK（`build-tools 35.0.0` + `platforms/android-34`，无需 Gradle）

### 1. 运行 PC 端源码
```powershell
cd pc
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python main.py
```

### 2. 打包 Windows 绿色版
将 [scrcpy Windows 64-bit](https://github.com/Genymobile/scrcpy/releases) 解压至 `pc\tools\scrcpy\` 后运行：
```powershell
powershell -ExecutionPolicy Bypass -File pc\build_pc.ps1
```
产物输出至 `dist\DroidDeck-Win64\` 与 `dist\DroidDeck-Win64.zip`（脚本会自动排除本地 `config.json` 与日志，确保分享安全）。

### 3. 编译 Android APK
```powershell
powershell -ExecutionPolicy Bypass -File android\build_apk.ps1
```
产物输出至 `dist\DroidDeck.apk`（首次编译若无 `debug.keystore` 会自动生成本地调试签名）。

---

## 📁 项目结构

```text
DroidDeck-LX04/
├── android/                  # LX04 原生 Android 客户端（纯 Java，无 Gradle 依赖）
│   ├── src/com/lx04deck/app/ # 核心界面、Bento 组件、WebSocket 通信与交互动画
│   ├── res/                  # 资源文件
│   ├── AndroidManifest.xml
│   └── build_apk.ps1         # aapt2 + javac + d8 + apksigner 一键编译脚本
├── pc/                       # Windows PC 服务端 & Web 可视化控制台
│   ├── main.py               # 系统托盘入口与服务生命周期管理
│   ├── server.py             # aiohttp HTTP/WebSocket 服务与 UDP 局域网发现
│   ├── config_store.py       # 默认页面（主仪表盘 / 效率与媒体 / AI用量）与配置持久化
│   ├── agent_tracker.py      # 多平台 AI API 余额查询、历史消耗与热力图统计
│   ├── monitor.py            # Windows CPU / 内存 / GPU / 电池 / 磁盘监控
│   ├── media_tracker.py      # WinRT 媒体会话抓取、SMTC 直控与封面/歌词同步
│   ├── notification_tracker.py # Windows 原生通知免权监听、品牌配色与过滤
│   ├── weather_tracker.py    # 实时天气与多日预报抓取
│   ├── window_watcher.py     # 前台软件监控与自动切页
│   ├── scrcpy_manager.py     # ADB 设备管理与 scrcpy 有线/无线投屏控制
│   ├── actions.py            # 宏按键动作执行引擎
│   ├── static/               # PC 可视化控制台前端（含 LX04 拟真壳体）
│   ├── requirements.txt
│   └── build_pc.ps1          # PyInstaller 绿色版打包脚本
├── LICENSE                   # MIT 开源协议
└── README.md
```

---

## 📝 更新日志

### v1.2.0
- **重构** PC 控制台 UI 严格遵循 **Apple HIG** 规范（Liquid Glass 两层材质纪律、macOS 沉静暗色分组卡片、原生绿色胶囊开关与无障碍降级）；
- **优化** 全组件大格子自适应缩放：时钟、番茄专注、实时波形、单指标监控与功能瓷砖在双端均按卡片实际宽高动态放大字号与图标；
- **新增** **电脑开机/启动自动唤醒并打开 DroidDeck** 开关（配合开机静默自启，自动亮屏解锁并拉起音箱端 App，附一键唤醒测试按钮）。

### v1.1.0
- **新增** Windows 原生消息通知推送（微信 / QQ / 飞书 / 钉钉等），支持隐私保护模式、停留时长、应用过滤与一键测试；
- **升级** 通知弹窗为 **Liquid Glass 液态玻璃 + 顶部胶囊灵动展开** 动效，操作反馈升级为 **灵动岛小胶囊**；
- **修复** 歌词内容不符与 Folia 等播放器进度错位问题（歌名+歌手+时长三维度精准匹配 + 自适应 SMTC 时间轴同步）；
- **修复** 全屏游戏下媒体播放/暂停、上下曲与静音失效问题（改为 WinRT SMTC + CoreAudio 底层直控）；
- **优化** 补全服务端实时指标广播机制，提升稳定性。

### v1.0.0
- 首个 LX04 专版正式发布：内置 `主仪表盘` / `效率与媒体` / `AI用量` 三大默认模板、多平台 AI 余额三卡联动、三套听歌皮肤、Wake 音量滑块、环形硬件监控与 scrcpy 一键投屏。

---

## ❓ 常见问题

- **Q：所有配置和 API Key 保存在哪里？会上传到云端吗？**
  - A：所有配置、页面布局与 AI API Key 仅保存在 PC 端本地 `config.json` 中，由您本机直接请求对应 AI 服务商接口，**不经过任何第三方中转服务器**。
- **Q：Windows 首次运行提示防火墙拦截怎么办？**
  - A：请勾选允许「专用网络」访问，否则局域网内的 LX04 音箱无法通过 Wi-Fi 连接电脑。
- **Q：除 LX04 外，其他旧安卓手机能安装吗？**
  - A：可以安装并正常使用（支持 Android 8.0 ~ 14），但本版本 PC 控制台预览壳体专为 LX04 比例设计；通用全安卓多比例适配版将在后续单独发布。

---

## 📄 开源协议与第三方致谢

- 本项目源码基于 **[MIT License](LICENSE)** 开源。
- Windows 绿色发布包内原样附带了以下优秀开源工具，均保留原协议文件并遵循其各自开源协议：
  - **[scrcpy](https://github.com/Genymobile/scrcpy)**（Apache-2.0）及其随附运行时组件（FFmpeg / libusb / SDL3）
  - **Android Platform Tools (`adb`)**（Apache-2.0）
  - Python 开源生态依赖（`aiohttp`、`Pillow`、`psutil`、`pycaw`、`pystray`、`winrt`、`PyInstaller` 等）

## ⚖️ 免责声明

本项目为个人发起的社区开源项目，与 **小米集团** 及文中提及的任何 AI 服务商、软件厂商（包括但不限于 DeepSeek、OpenRouter、WorkBuddy、Qoder、ZCode、网易云音乐等）均**无官方合作或隶属关系**；相关产品名称、界面截图与商标归各自所有者所有。本项目仅提供本地化工具能力，不对任何刷机操作或第三方接口变动承担责任。

---

## ☕ 请作者喝杯咖啡

本项目完全免费开源，利用业余时间持续打磨。如果 **DroidDeck-LX04** 成功拯救了你吃灰的小爱触屏音箱，或者让你的桌面多了一点点酷炫，欢迎点个 **Star ⭐** 支持；如果愿意请作者喝杯咖啡（或投喂一点 AI Token 续命 😆），将是我继续迭代 **通用全安卓版** 的最大动力！

<table align="center">
  <tr>
    <td align="center" width="240">
      <img src="docs/donate-wechat.jpg" alt="微信赞赏" width="200" />
      <br /><sub><b>微信赞赏</b></sub>
    </td>
    <td align="center" width="240">
      <img src="docs/donate-alipay.jpg" alt="支付宝赞赏" width="200" />
      <br /><sub><b>支付宝赞赏</b></sub>
    </td>
  </tr>
</table>

<div align="center">

# 在 ONEXSUGAR Sugar 1 上运行 ArmadaOS

**展开双屏玩 Steam，接上显示器用 KDE Plasma 桌面。**

从 microSD 直接启动，或安装到内置存储，与 Android 共存。

![项目版本](https://img.shields.io/badge/Sugar_1-0.1.1-2563eb) ![系统](https://img.shields.io/badge/Fedora_bootc-45-294172) ![内核](https://img.shields.io/badge/Linux-7.4.0-333333) ![架构](https://img.shields.io/badge/ARM64-aarch64-087f72)

[亮点](#亮点) · [支持状态](#支持状态) · [选择镜像](#选择镜像) · [构建](#构建) · [解锁与 OpenABL](#解锁-bootloader-与-openabl) · [安装与启动](#安装与启动) · [常见问题](#常见问题) · [开发指南](#开发指南) · [更新记录](CHANGELOG-SUGAR1.md) · [许可](#来源许可与-ai-辅助声明)

</div>

> **发布说明**
>
> 本项目由 ChatGPT 辅助完成。由于本人没有代码审查能力，本仓库仅发布工程文件和构建说明，**不提供预构建的安装镜像**。如需安装，请按照下文的[构建流程](#构建)自行生成镜像。

## 亮点

- **双屏独立触控**。主屏运行游戏时，副屏可以单独开关。两块屏幕分别响应触摸，机身变形时副屏和陀螺仪方向会跟着调整。
- **保留掌机的操作习惯**。内置手柄默认使用原生输入，爱心键映射为 Guide 键，支持长按。开启手柄接管后，可以切换模拟手柄类型、调节震动和摇杆灯环。
- **在游戏中管理硬件**。进入游戏模式，打开 **Decky → Armada Sugar Control**，可切换性能模式、查看温度和风扇转速，设置充电上限或开启旁路供电。
- **一根 USB-C 线连接桌面**。在 DELL U2720Q 上实测可同时输出 4K 60 Hz 画面、播放 DP 音频并给掌机充电。带线开机和显示器 USB Hub 仍有已知问题。

## 支持状态

适配设备为 **ONEXSUGAR Sugar 1（骁龙 G3 Gen 3）**，启动 Linux 需要 [OpenABL](#解锁-bootloader-与-openabl)。系统基于 [ArmadaOS](https://github.com/armada-os/armada/tree/c8e8a363d71391c64d6687cc5473d73d04927218) 和 Fedora bootc 45，使用 Linux 7.4.0 内核。

下表汇总开发期间不同版本的分项实测。0.1.1 镜像已通过构建校验，安装卡调整 Plasma 自动登录后的首次启动、全新安装和重装仍待实机复验。详细过程见[移植与开发记录](docs/SUGAR1-DEVELOPMENT.md)。

### 屏幕与操控

| 功能 | 使用体验 | 实测范围与限制 |
| --- | --- | --- |
| 双屏与触控 | 主屏运行游戏，副屏可开关，两屏可独立触摸，折叠时副屏联动 | 已实测，连续变形和双屏长时间高负载待测 |
| 内置手柄 | 支持原生输入和接管开关，可切换模拟手柄类型，唤醒后恢复按键布局 | 已实测 |
| 爱心键 | 映射为手柄 Guide 键，按住时保持按下状态 | 长按与松开事件已实测 |
| 摇杆灯环 | 可调颜色、亮度和预设灯效 | 已实测调色，全部预设待复验 |
| 陀螺仪 | Steam Deck 和 DualSense 模式可用，变形后自动调整方向 | 已实测方向和睡醒后恢复，长期漂移待测 |
| 机身马达 | 控制器页可调强度、跟随震动和仅使用机身线性马达 | 强度、时长和跟随已实测，仅机身模式待测 |

### 音频与外设

| 功能 | 使用体验 | 实测范围与限制 |
| --- | --- | --- |
| 内置扬声器 | 变形后自动切换左右声道 | 两种形态方向正确，变形后右侧偏弱，待排查 |
| DisplayPort 音频 | 接入支持音频的显示器时优先于机身扬声器，拔线后恢复机身输出 | DELL U2720Q 实测自动切换及外屏发声正常 |
| 内置麦克风 | 系统可识别并录音，两个采集声道内容相同 | 已实测 |
| 蓝牙音频 | 可播放声音，断开后切回扬声器 | 已实测 MOONDROP LittleWhite，耳机麦克风和 HFP 通话未测 |
| USB 声卡 | 可外接播放，拔出后切回扬声器 | 已实测 AUDIRECT Atom3 的 UAC1 输出，UAC2 未测 |
| 外接显示与扩展坞 | 游戏模式优先使用 USB-C 外屏。带线开机曾出现黑屏，重新插线后恢复 | DELL U2720Q 实测重新插线后 4K 60 Hz 显示并充电。启动失败自动回退、双向插接和扩展坞数据传输待验证 |
| 无线连接 | Wi-Fi 与蓝牙长时间同时使用的稳定性 | 未实测 |

**显示器 USB Hub** 目前在 DELL U2720Q 上不可用。带线开机遇到黑屏时，实测重新插拔 USB-C 线可恢复画面。详见[外接显示适配记录](CHANGELOG-SUGAR1.md)。

### 性能、充电与休眠

| 功能 | 使用体验 | 实测范围与限制 |
| --- | --- | --- |
| 性能与风扇 | 可选省电、均衡、性能或自动模式，风扇随温度调速 | 已实测模式切换，平滑调速经模拟验证，持续高温负载待测 |
| 硬件状态 | 机身温度汇总 SoC、电池温度和风扇转速，接电显示 USB 输入功率 | 数据读取已实测，新布局待复验 |
| 充电管理 | 可设充电上限，旁路按原厂档位限流至 100 mA，退出后检查充电状态 | 实测一轮，开启后电池电流约 0.05 A，关闭后恢复到约 1.54 A |
| 入睡前冷却 | 浅睡和深睡时，温度超过 46 °C 会先熄屏，降至 46 °C 以下并停扇后再入睡 | 长时间高温场景待测 |
| 深度休眠（实验性） | 支持电源键和定时唤醒，待机统计保留在系统日志中 | 已实测，**夜间仍出现过自动唤醒** |

## 选择镜像

| 想怎么用 | 构建参数 | 写入 microSD 的文件 | 启动后 |
| --- | --- | --- | --- |
| 先体验，保留内置存储布局 | `sd` | `armada-sugar1-0.1.1-sd.img` | 直接进入游戏模式，系统运行在卡上 |
| 把 ArmadaOS 装到内置存储 | `installer` | `armada-sugar1-0.1.1-installer.img` | 进入 Plasma 桌面，打开双系统安装向导 |

> **写卡会覆盖整张 microSD。内置双系统首装还会清空 Android 用户数据。** 先备份个人文件和游戏存档。两种镜像都写入 microSD，请勿直接写入内置 UFS。

## 构建

在 Ubuntu 24.04 x86_64、WSL2、Arch Linux 或 CachyOS x86_64 上，按[安装依赖](source/README.md#安装依赖)配置构建环境。使用普通用户，在 Linux 文件系统上至少预留 120 GiB，首次构建需要联网。

```bash
git clone --depth=1 https://github.com/TwistTsai/ArmadaOS-Sugar1.git
cd ArmadaOS-Sugar1
./build-local.sh both
```

按提示设置系统内 `armada` 账户的密码。`both` 共用一次内核和系统编译，先生成安装卡，再生成直启卡。省略参数效果相同。只做一张卡时，将 `both` 改为 `sd` 或 `installer`。

成品和 SHA-256 校验文件保存在 `out/`，脚本会自动校验。再次构建前，请先移走同名镜像和对应的 `.sha256` 文件。

### Arch Linux 与 CachyOS

按 [Arch 系依赖说明](source/README.md#arch-linux-x86_64) 检查 Podman、QEMU 和本机镜像工具。脚本支持没有 `VERSION_ID` 的系统，直接调用 `fakeroot`，无需手动创建 `fakeroot-sysv` 软链接。CachyOS x86_64 已实测通过系统编译、RPM 清单和 OSTree 校验。

## 解锁 Bootloader 与 OpenABL

[OpenABL](https://github.com/OpenHandheldCollective/OpenABL) 为高通掌机提供图形启动菜单，可以选择启动 Android、microSD 上的 Linux 或内置存储上的 Linux。**解锁 Bootloader 不会自动安装 OpenABL**。如果掌机已能通过 OpenABL 启动 Linux，直接跳到[安装与启动](#安装与启动)。

> **确认解锁会恢复出厂设置，清空 Android 的 `/data`，包括 `/sdcard` 中的文件。** 即使只准备使用 SD 直启卡，首次解锁也会清除这些数据。先将游戏存档、应用数据和个人文件备份到另一台设备，并确认备份可读。

以下步骤仅在一台 ONEXSUGAR Sugar 1（FT01，原厂 Android 14，固件 `V1.0.10.8.CN.G`）上实测通过。其他固件的解锁码规则尚未验证。

### 1. 核对设备和固件

电脑准备好 `adb` 和 `fastboot`。在掌机的开发者选项中打开「USB 调试」和「OEM 解锁」，用 USB 数据线连接电脑，在掌机上允许调试。运行 `adb devices -l`，找到 `model:SUGAR_1` 对应的设备，将下面的 `ADB_ID` 替换为该行第一列的值。

```sh
adb -s ADB_ID shell getprop ro.build.display.id
```

确认固件与实测版本一致后，进入 Bootloader。

```sh
adb -s ADB_ID reboot bootloader
fastboot devices
```

### 2. 检查解锁条件并读取序列号

用 `fastboot devices` 列出的设备标识替换下文的 `FASTBOOT_ID`。

```sh
fastboot -s FASTBOOT_ID getvar is-userspace
fastboot -s FASTBOOT_ID flashing get_unlock_ability
```

第一项应为 `no`，表示当前处于 Bootloader Fastboot。第二项应为 `1`，表示已允许 OEM 解锁。若为 `0`，返回 Android 检查「OEM 解锁」开关。

```sh
fastboot -s FASTBOOT_ID getvar serialno
```

读取输出中 `serialno:` 后面的值。将下面的 `SERIALNO` 替换为这个值，保留紧随其后的四个小写字母 `sxyd`，中间不加空格。不要使用 ADB 序列号。

```sh
fastboot -s FASTBOOT_ID oem unlock SERIALNOsxyd
```

### 3. 在掌机上确认

电脑显示 `OKAY` 只表示口令通过。此时掌机还在等待确认。

1. 将左右手柄装在主屏两侧。用**机顶电源键旁的长条音量键**选中 `UNLOCK THE BOOTLOADER`。侧面音量滚轮在此菜单中无效。
2. 再次核对备份。短按一次电源键确认后，设备会清除数据并重启。若决定取消，在按电源键前执行 `fastboot -s FASTBOOT_ID continue` 返回 Android。

### 4. 验证解锁并准备 OpenABL

完成 Android 初始设置，重新打开 USB 调试并允许连接。再次运行 `adb devices -l`，用当前设备标识替换 `NEW_ADB_ID`。

```sh
adb -s NEW_ADB_ID shell getprop ro.boot.flash.locked
adb -s NEW_ADB_ID shell getprop ro.boot.vbmeta.device_state
adb -s NEW_ADB_ID shell getprop ro.boot.verifiedbootstate
```

三项依次应为 `0`、`unlocked`、`orange`。确认后按 [OpenABL 使用说明](https://github.com/OpenHandheldCollective/OpenABL#using-it) 核对适配机型的引导文件和安装方法。上游命令中的芯片型号仅为示例。本工程使用的版本见 [OpenABL 1.4 源码](OpenABL-v1.4-fcc75aa8/README.md)。进入 OpenABL 菜单后，按下节步骤从卡启动。

## 安装与启动

1. **核对卡容量**。运行 `stat -c '%n %s' out/*.img` 查看镜像字节数。卡的实际容量至少要等于所选镜像大小，安装卡使用 32 GB 卡更有余量。
2. **写入整张卡**。用磁盘镜像写入工具选择对应的 `.img` 和目标 microSD，写完后将卡插入 Sugar 1。
3. **从卡启动**。在 OpenABL 中依次选择 **Linux → SD card → Start Linux**。直启卡到这里即可使用。安装卡继续执行下方步骤。

### 安装到内置存储

安装器匹配的 UFS 容量为 **507376566272 字节**，逻辑扇区为 **4096 字节**。进入向导后先运行 **CHECK**，只读核对设备、GPT 布局和安装载荷。

| 操作 | 适用布局 | 数据变化 |
| --- | --- | --- |
| `SETUP` 首装 | 原厂 15 分区 | 清空 Android 用户数据，重新分配空间给 Android 和 ArmadaOS |
| `REINSTALL` 重装 | 已匹配的 18 分区 | 保留 GPT 和 Android，清空并重写 ArmadaOS 的 sda16 至 sda18 |

**首装时填写的是留给 Android 的容量**，单位为 GiB。直接回车默认 58，当前机型可选 8–419，实际范围以向导根据 GPT 计算的结果为准。ESP 占 512 MiB，启动分区占 1 GiB，剩余对齐空间分配给 ArmadaOS 根分区，至少保留 32 GiB。

例如输入 `128`，预览中的 ArmadaOS 根分区约为 323.74 GiB。核对预览后，用键盘依次输入 `ERASE ANDROID DATA` 和 `INSTALL 128`。选用其他容量时，将第二条口令里的数字换成所选容量。

**重装**沿用现有分区大小，两次确认口令为 `ERASE ARMADAOS` 和 `REINSTALL 16-18`。确认阶段直接回车可取消。安装完成后关机、取出 microSD，在 OpenABL 中选择 **Linux → Internal** 启动内置系统。

## 常见问题

### 可以直接下载镜像吗？

仓库只发布工程文件和构建说明。按[构建步骤](#构建)从新目录克隆即可，无需旧镜像、私有归档、Git LFS 或子模块。

### 从桌面返回游戏模式后找不到 Decky 怎么办？

先保存本次启动的日志，便于排查。

```bash
journalctl -b -u plugin_loader.service -u sugar1-decky.service -u armada-decky-ui.service > decky.log
```

系统在同一页面连续五次检测不到 Decky 时，会尝试重启已运行的加载器。正常页面已实测，入口消失后的自动恢复仍待复验。

### 系统已编译完成，SD 镜像组装失败需要重编吗？

如果旧版脚本因缺少 `btrfs-root/bin/btrfs` 返回 127，先保存组装日志，再在仓库根目录执行以下命令。这样会清理临时分区，保留内核和系统镜像缓存。

```bash
git pull --ff-only
bash upstream/tools.sh "$PWD/.work/tools"
make clean-image
make assemble-sd
```

### 两次构建的软件包版本会完全一样吗？

Fedora bootc 和 37 个 Armada 组件按摘要获取。设备适配所需的 RPM 保留版本锁，普通依赖由 DNF 选择兼容版本，Terra 仓库和密钥包自动选取最新版。实际安装清单保存在 `.work/system-rpm.txt`，详见[自动获取与版本校验](source/README.md#自动获取与版本校验)。

## 开发指南

| 修改目标 | 入口 |
| --- | --- |
| Decky 控制页面与插件后端 | [Armada Sugar Control](Armada-Sugar-Control-862d942a/)，单独构建用 `make plugin` |
| 性能策略、风扇和控制接口 | [runtime](runtime/) 和 [overlay/etc/armada](overlay/etc/armada/) |
| 手柄、触摸、休眠与设备树 | [drivers](drivers/) 和 [设备内核工程](source/files/packages/kernel/) |
| 屏幕布局、桌面、硬件服务 | [overlay](overlay/) |
| 音频与麦克风 | [audio](audio/) |
| 安装向导和分区 | [installer](installer/) |
| 系统组装与上游替换 | [source](source/)，可运行 `make source-check` 校验源码和插件 |

克隆后可直接修改上述源码，不需要 Git LFS、子模块初始化或解密密钥。Linux 源码采用 XZ 分卷，硬件固件以 Zstandard 压缩。部分固件、厂商签名文件及上游预编译依赖为二进制，仓库不包含厂商私钥或全部二进制的原始源码。

<details>
<summary>上游工程、源码快照与版本</summary>

Sugar 1 的驱动、硬件服务、系统配置、音频和安装器直接放在根目录的 `drivers/`、`runtime/`、`overlay/`、`audio/` 和 `installer/`。构建入口为 `build-local.sh`。各来源目录名末尾是提交短哈希，完整记录见 [source/INPUTS](source/INPUTS)。

| 工程 | 版本与用途 |
| --- | --- |
| [ArmadaOS](ArmadaOS-c8e8a363/) | 上游源码、构建配方、内核配置与组件工程 |
| [Armada Sugar Control](Armada-Sugar-Control-862d942a/) | 独立插件快照，构建时覆盖原版 |
| [Fedora bootc](Fedora-bootc-45-7a4e8dda/) | Fedora 45 基础镜像配方参考快照，实际构建配方提交未能从原镜像确认 |
| [bootc](bootc-d01e723a/) | bootc 1.17.1 源码 |
| [Linux](Linux-87b69755/) | Linux 7.4 官方源码分卷，构建时合并并校验 |
| [OpenABL](OpenABL-v1.4-fcc75aa8/) 和 [dtbloader](dtbloader-1.5.5-b1bf23e8/) | 启动相关工程，分别为 1.4 和 1.5.5 |
| Decky Loader [3.3.1](decky-loader-v3.3.1-ffd103b9/) 和 [4.0.0](decky-loader-v4.0.0-374ac9bb/) | 对应两种 Steam 界面的源码，用发行文件摘要校验下载内容 |

系统内只安装 Armada Sugar Control。上游工程目录下保留原项目文件与许可，各子目录的工作流仅作为上游源码存档。

</details>

## 来源、许可与 AI 辅助声明

本项目基于 [Armada](https://github.com/armada-os/armada)、[Linux](https://www.kernel.org/) 及 [OpenABL](https://github.com/OpenHandheldCollective/OpenABL)。保留 [Armada 原始许可声明](LICENSE.md)、[GPL v2 正文](COPYING)、源码署名和 SPDX 标识。Armada 原创软件和脚本采用 GPL-2.0-or-later。上游引用的 Universal Blue、Bazzite、ROCKNIX 和其他组件沿用各自条款，对现有组件的修改沿用该组件的许可。

本项目由 ChatGPT 辅助完成，使用范围包括代码编写、驱动适配、日志分析、构建流程和文档整理。硬件测试范围见上表。本项目由社区维护，并非 ArmadaOS 或设备厂商的官方发行版。

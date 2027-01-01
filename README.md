# ArmadaOS for ONEXSUGAR Sugar 1 · 0.1.1

> **发布说明**
>
> 本项目由 ChatGPT 辅助完成。由于本人没有代码审查能力，本仓库仅发布工程文件和构建说明，**不提供预构建的安装镜像**。如需安装，请按照下文的[构建流程](#构建)自行生成镜像。

本分支从 Fedora bootc 45 和 [ArmadaOS 源码](https://github.com/armada-os/armada/tree/c8e8a363d71391c64d6687cc5473d73d04927218) 构建 Linux 7.4.0 系统，集成 Sugar 1 设备适配与独立维护的 Armada Sugar Control。支持制作 Android + ArmadaOS 双系统安装卡和独立运行的 SD 直启卡。详见[构建与本地复用](source/README.md)。

[Sugar 1 ArmadaOS 移植成果与开发记录](docs/SUGAR1-DEVELOPMENT.md)汇总了实现方式、实机验证范围、已知问题和后续验收计划。

## 硬件现状与实测结果

安装到内置存储后，在游戏模式打开 **Decky → Armada Sugar Control** 即可管理硬件。手柄接管默认关闭。

**待修复 · 显示器 USB Hub**　Sugar 1 通过 USB-C 连接 DELL U2720Q 时，视频、DP 音频和充电可用，但显示器内置 USB Hub 无法使用。详见[本轮适配记录](CHANGELOG-SUGAR1.md)。

**已知问题**　从桌面返回游戏模式后，有用户遇到整个 Decky 入口消失。进入游戏模式时会检查 Steam 前端，同一页面连续五次未加载 Decky 时尝试重启已运行的加载器。正常页面已实测，故障恢复仍待复现验证。排查时请先保存本次启动的 `plugin_loader.service` 和 `armada-decky-ui.service` 日志。

| 功能 | 当前效果 | Sugar 1 实测状态 |
| --- | --- | --- |
| 双屏与触控 | 主屏运行游戏，副屏可开关，两屏可独立触摸，折叠时副屏联动 | 已实测，连续变形和双屏长时间高负载待测 |
| 内置手柄 | 支持原生输入和接管开关，可切换模拟手柄类型，唤醒后恢复按键布局 | 已实测 |
| 爱心键 | 映射为手柄 Guide 键，按住时保持按下状态 | 长按与松开事件已实测 |
| 摇杆灯环 | 可调颜色、亮度和预设灯效 | 已实测调色，全部预设待复验 |
| 陀螺仪 | Steam Deck 和 DualSense 模式可用，变形后自动调整方向 | 已实测方向和睡醒后恢复，长期漂移待测 |
| 机身马达 | 控制器页可调强度、跟随震动和仅使用机身线性马达 | 强度、时长和跟随已实测，仅机身模式待测 |
| 内置扬声器 | 变形后自动切换左右声道 | 两种形态方向正确，变形后右侧偏弱，待排查 |
| DisplayPort 音频 | 接入支持音频的显示器时优先于机身扬声器，拔线后恢复机身输出 | DELL U2720Q 实测自动切换及外屏发声正常 |
| 内置麦克风 | 系统可识别并录音，两个采集声道内容相同 | 已实测 |
| 蓝牙音频 | 可播放声音，断开后切回扬声器 | 已实测 MOONDROP LittleWhite，耳机麦克风和 HFP 通话未测 |
| USB 声卡 | 可外接播放，拔出后切回扬声器 | 已实测 AUDIRECT Atom3 的 UAC1 输出，UAC2 未测 |
| 性能与风扇 | 可选省电、均衡、性能或自动模式，风扇随温度调速 | 已实测模式切换，平滑调速经模拟验证，持续高温负载待测 |
| 硬件状态 | 机身温度汇总 SoC、电池温度和风扇转速，接电显示 USB 输入功率 | 数据读取已实测，新布局待复验 |
| 充电管理 | 可设充电上限，旁路按原厂档位限流至 100 mA，退出后检查充电状态 | 实测一轮，开启后电池电流约 0.05 A，关闭后恢复到约 1.54 A |
| 入睡前冷却 | 浅睡和深睡时，温度超过 46 °C 会先熄屏，降至 46 °C 以下并停扇后再入睡 | 长时间高温场景待测 |
| 深度休眠（实验性） | 支持电源键和定时唤醒，待机统计保留在系统日志中 | 已实测，**夜间仍出现过自动唤醒** |
| 外接显示与扩展坞 | 游戏模式优先使用 USB-C 外屏。带线开机曾出现黑屏，重新插线后恢复 | DELL U2720Q 实测重新插线后 4K 60 Hz 显示并充电。启动失败自动回退、双向插接和扩展坞数据传输待验证 |
| 无线连接 | Wi-Fi 与蓝牙长时间同时使用的稳定性 | 未实测 |

以上为开发期间的分项实测结果。0.1.1 镜像已通过构建校验，全新安装和重装仍待实机复验。

## 两种镜像

| 用途 | 生成的文件 | 启动行为 |
| --- | --- | --- |
| 内置存储安装卡 | `armada-sugar1-0.1.1-installer.img` | 从 microSD 进入 Plasma，打开内置双系统安装向导 |
| SD 直启卡 | `armada-sugar1-0.1.1-sd.img` | 从 microSD 运行完整系统，默认进入游戏模式，不带内置安装向导 |

两种镜像都写入整张 microSD。只想从 SD 卡运行时，选择直启卡。安装卡已调整 Plasma 自动登录，修复后的首次启动仍待实机复验。

## 构建

构建脚本已适配 **Arch Linux 和 CachyOS x86_64**，也可在 Ubuntu 24.04 x86_64 或 WSL2 上构建。按发行版配置[构建环境](source/README.md#安装依赖)后，使用普通用户在 Linux 文件系统内操作。建议至少预留 120 GiB。首次构建需联网下载公开依赖，无需旧镜像、私有仓库、开发者的本地归档或 Fedora AMD64 容器。

```bash
git clone --depth=1 https://github.com/TwistTsai/ArmadaOS-Sugar1.git
cd ArmadaOS-Sugar1
./build-local.sh both
```

按提示设置本地账户密码。省略参数默认构建两种镜像，与 `both` 一样共用一次内核和系统编译。只需安装卡时使用 `./build-local.sh installer`，只需直启卡时使用 `./build-local.sh sd`。输出目录为 `out/`，脚本会自动校验两种镜像。同名成品存在时脚本会停止，请先移走旧镜像和对应的 .sha256 文件。

脚本自动按摘要获取 Fedora bootc 和 37 个 Armada 组件，保留设备适配所需的 RPM 版本锁。普通软件包由 DNF 从 Fedora 45 和已启用的第三方仓库选择兼容版本，允许依赖增减。实际安装清单保存在 `.work/system-rpm.txt`。详见[自动获取与版本校验](source/README.md#自动获取与版本校验)。

### Arch Linux 与 CachyOS

CachyOS x86_64 已实测通过内核和驱动编译、RPM 清单校验及 OSTree 完整性检查。Btrfs 工具路径修复已通过临时镜像读写验证，完整 SD 直启镜像仍待实机复验。

首次构建前，按 [Arch 系依赖说明](source/README.md#arch-linux-x86_64) 检查 Podman、QEMU 和本机镜像工具。脚本可在缺少 `VERSION_ID` 的系统上运行，直接使用系统的 `fakeroot`，无需手动创建 `fakeroot-sysv` 软链接。Fedora bootc 已改从 Fedora 官方镜像仓库按原摘要获取，每次构建基础系统时由 DNF 自动获取最新版 `terra-release` 和 `terra-gpg-keys`。

如果旧版脚本已完成系统编译，在 `assemble-sd` 阶段因找不到 `btrfs-root/bin/btrfs` 返回 127，可先保存组装日志，再在仓库根目录执行以下命令。此操作清理临时分区，保留内核和系统镜像缓存。

```bash
git pull --ff-only
bash upstream/tools.sh "$PWD/.work/tools"
make clean-image
make assemble-sd
```

## 二次开发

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

## 工程目录与来源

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

## 使用

以下步骤仅适用于内置存储安装卡。直启卡写入后直接通过 OpenABL 的 SD card 入口运行。

适用设备为已能通过 OpenABL 启动 Linux 的 Sugar 1，UFS 容量 507376566272 字节，逻辑扇区 4096 字节。将镜像写入整张 microSD。容量按成品实际字节数核对，容量必须大于或等于 `stat -c%s out/armada-sugar1-0.1.1-installer.img` 的输出，32 GB 卡有更充足的余量。请勿把安装卡镜像直接写入 UFS。通过 OpenABL 的 Linux、SD card、Start Linux 启动，先运行 CHECK。

| 入口 | 用途 |
| --- | --- |
| CHECK | 只读检查设备、现有 GPT 和安装载荷 |
| SETUP | 原厂 15 分区首装，输入 Android userdata 大小，清空 Android 用户数据并创建双系统布局 |
| REINSTALL | 匹配的 18 分区布局重装，保留 GPT 与 Android，清空并重写 sda16 至 sda18 |

写入前备份个人文件和游戏存档。实际写入需要两次键盘确认。

- 首装时，输入 Android 用户数据区的整数 GiB 数，回车默认 58。当前机型可选 8–419 GiB，实际范围由安装器根据 GPT 计算。ESP 占 512 MiB，启动分区占 1 GiB，剩余对齐空间全部分配给 ArmadaOS 根分区，至少保留 32 GiB。
- 例如输入 `128`，预览中 ArmadaOS 根分区约 323.74 GiB。核对后依次输入 `ERASE ANDROID DATA` 和 `INSTALL 128`。确认阶段按回车可取消。
- 已安装设备执行 `REINSTALL` 时沿用原分区大小，无须输入容量。该操作保留 Android 数据，清空 ArmadaOS。

## 来源、许可与 AI 辅助声明

本项目基于 [Armada](https://github.com/armada-os/armada)、[Linux](https://www.kernel.org/) 及 [OpenABL](https://github.com/OpenHandheldCollective/OpenABL)。保留 [Armada 原始许可声明](LICENSE.md)、[GPL v2 正文](COPYING)、源码署名和 SPDX 标识。Armada 原创软件和脚本采用 GPL-2.0-or-later。上游引用的 Universal Blue、Bazzite、ROCKNIX 和其他组件沿用各自条款，对现有组件的修改沿用该组件的许可。

本项目由 ChatGPT 辅助完成，使用范围包括代码编写、驱动适配、日志分析、构建流程和文档整理。硬件测试范围见上表。本项目由社区维护，并非 ArmadaOS 或设备厂商的官方发行版。

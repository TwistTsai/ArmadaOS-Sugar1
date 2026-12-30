# ArmadaOS for ONEXSUGAR Sugar 1 · 0.1.1

> **发布说明**
>
> 本项目由 ChatGPT 辅助完成。由于本人没有代码审查能力，本仓库仅发布工程文件和构建说明，**不提供预构建的安装镜像**。如需安装，请按照下文的[构建流程](#构建)自行生成镜像。

用 [ArmadaOS 官方 arm64 OCI](https://github.com/armada-os/armada/pkgs/container/armada) 和仓库内的设备文件构建 Android + ArmadaOS 双系统 microSD 安装卡。无需掌机、原厂 OTA 或旧版镜像。**安装前请阅读[安装说明](#使用)，首装会清空 Android 用户数据。**

## 硬件现状与实测结果

安装到内置存储后，在游戏模式打开 **Decky → Armada Control** 即可管理硬件。手柄接管默认关闭。

| 功能 | 当前效果 | Sugar 1 实测状态 |
| --- | --- | --- |
| 双屏与触控 | 主屏运行游戏，副屏可开关，两屏可独立触摸，折叠时副屏联动 | 已实测，连续变形和双屏长时间高负载待测 |
| 内置手柄 | 支持原生输入和接管开关，可切换模拟手柄类型，唤醒后恢复按键布局 | 已实测 |
| 爱心键 | 映射为手柄 Guide 键 | 待复验 |
| 摇杆灯环 | 可调颜色、亮度和预设灯效 | 已实测调色，全部预设待复验 |
| 陀螺仪 | Steam Deck 和 DualSense 模式可用，变形后自动调整方向 | 已实测方向和睡醒后恢复，长期漂移待测 |
| 机身马达 | 跟随手柄振动，强弱和长短可区分 | 已实测 |
| 内置扬声器 | 变形后自动切换左右声道 | 两种形态均已实测 |
| 内置麦克风 | 系统可识别并录音，两个采集声道内容相同 | 已实测 |
| 蓝牙音频 | 可播放声音，断开后切回扬声器 | 已实测 MOONDROP LittleWhite，耳机麦克风和 HFP 通话未测 |
| USB 声卡 | 可外接播放，拔出后切回扬声器 | 已实测 AUDIRECT Atom3 的 UAC1 输出，UAC2 未测 |
| 性能与风扇 | 可选省电、均衡、性能或自动模式，风扇随温度调速 | 已实测模式切换，持续高温负载待测 |
| 电池信息 | 显示电量、充放电功率、USB 输入功率及预计续航 | 已实测显示，读数和续航估算精度待测 |
| 充电管理 | 可设充电上限和旁路供电 | 实际限充和旁路效果待验证 |
| 入睡前冷却 | 浅睡和深睡时，温度超过 46 °C 会先熄屏，降至 46 °C 以下并停扇后再入睡 | 长时间高温场景待测 |
| 深度休眠（实验性） | 支持电源键和定时唤醒，可查看分段待机耗电 | 已实测，**夜间仍出现过自动唤醒** |
| 外接显示与扩展坞 | DisplayPort 音视频、多外设同时连接 | 未实测 |
| 无线连接 | Wi-Fi 与蓝牙长时间同时使用的稳定性 | 未实测 |

以上为开发期间的分项实测结果。0.1.1 镜像已通过构建校验，全新安装和重装仍待实机复验。

## 构建

在 Ubuntu 24.04 x86_64 或 WSL2 的 Linux 文件系统中操作。使用普通用户，安装 Node.js 22 和 npm 10。文件系统需支持硬链接、用户扩展属性和稀疏文件。为构建预留 65 GiB 和 60 万个 inode。WSL2 还需检查宿主机实际剩余空间。

```bash
sudo apt-get update
sudo apt-get install -y make gcc-aarch64-linux-gnu binutils-aarch64-linux-gnu ca-certificates curl python3 cpio e2fsprogs util-linux gzip tar coreutils findutils
node --version
npm --version
unshare -Urm true
```

~~~bash
git clone --branch v0.1.1 --depth 1 https://github.com/TwistTsai/ArmadaOS-Sugar1.git
cd ArmadaOS-Sugar1
make -j2 image
~~~

构建先检查宿主机和设备资产，再并行编译插件及外置驱动。可用 `make preflight` 单独检查，或用 `make fetch` 预下载并校验 OCI。已有官方 OCI 时，在仓库根目录指定含 `blobs/sha256/` 的目录。路径使用绝对路径。

```bash
ARMADA_OCI=/path/to/oci make image
```

直接运行 `make image` 会将官方层下载到 `sugar1/.cache/oci`，约 5 GiB。npm 与 Ubuntu 工具包首次构建也需联网。脚本校验每个 OCI 层、系统架构和源提交，缺少的层从 GHCR 补齐。

| 输入 | 固定值 |
| --- | --- |
| 官方 OCI | `ghcr.io/armada-os/armada@sha256:8bc1083e7a46f79049c8780e84ba35dabed301e45deae6b52a11823b84e5291d` |
| Armada 源提交 | `76a057478fab9e9ee40ccb396ae4323c67c221a4` |
| 设备内核 | Linux 7.2.6，arm64 |

官方 OCI 来自 GitHub Container Registry，对应 [Armada 源码提交](https://github.com/armada-os/armada/tree/76a057478fab9e9ee40ccb396ae4323c67c221a4)。仓库包含匹配的内核、固件等设备资产，不含 OCI 层或成品镜像。

## 镜像校验

构建完成后，镜像与校验记录位于 `sugar1/out/`。

```bash
(cd sugar1/out && sha256sum -c armada-sugar1-0.1.1-installer.img.sha256)
```

构建成功后自动清理中间文件。中断后执行 `make clean` 再重新构建。清理保留 out 和下载缓存，下一次构建前先移走旧成品和摘要。

## 使用

适用设备为已能通过 OpenABL 启动 Linux 的 Sugar 1，UFS 容量 507376566272 字节，逻辑扇区 4096 字节。将镜像写入整张 microSD。本次验证镜像为 15,359,541,248 字节（约 14.30 GiB），不同构建的大小可能略有变化，16 GB 卡需核对实际字节数，容量必须大于或等于 `stat -c%s sugar1/out/armada-sugar1-0.1.1-installer.img` 的输出，32 GB 卡有更充足的余量。请勿把安装卡镜像直接写入 UFS。通过 OpenABL 的 Linux、SD card、Start Linux 启动，先运行 CHECK。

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

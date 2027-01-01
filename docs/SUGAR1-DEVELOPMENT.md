# Sugar 1 ArmadaOS 移植成果与开发记录

更新于 2027-01-01 · 工程版本 0.1.1 · 设备 ONEXSUGAR Sugar 1（骁龙 G3 Gen 3）

**目前已经可以从本地工程构建系统，支持从 microSD 独立运行，也支持安装到内置存储与 Android 共存。** 实机跑通过 Steam 游戏模式、KDE 桌面、双屏与变形联动、手柄接管、传感器、音频、电源管理和 USB-C 外接显示。近期仍需优先处理带线启动黑屏、显示器 USB Hub 不可用和夜间自动唤醒。

本文汇总开发期间的实机反馈、当前源码和构建记录。**分项实测**指开发机上实际观察到的结果，可能来自不同阶段的系统。**构建通过**指文件、分区和摘要检查通过。**模拟通过**仅覆盖指定逻辑分支。最新安装镜像尚未完成全新安装与重装回归。

- 使用者请先看[硬件状态与安装说明](../README.md)。
- 构建环境、下载来源和复用输入见[本地构建](../source/README.md)和[输入清单](../source/INPUTS)。
- 最近一轮改动见[适配记录](../CHANGELOG-SUGAR1.md)。本文还覆盖早期开发过程和保留方案。

## 1. 从验证镜像到可维护工程

| 阶段 | 移植成果 | 当前保留方式 |
| --- | --- | --- |
| 启动与实机验证 | 从 SD 卡启动，逐项验证面板、触控、手柄和 Android 共存布局 | 启动文件、设备树、内核改动和安装器分别纳入源码树，构建不需要早期验证镜像 |
| 整理设备适配 | 将实机临时调整转成驱动、配置、系统服务和用户会话服务 | 通过构建流程安装到目标文件系统，保留必要的上游内核补丁，开发期测试程序和一次性修复脚本不进入系统 |
| 独立维护插件 | 从 Armada Control 拆出 Armada Sugar Control，统一设备设置入口 | 独立维护源码，主仓库保存匹配快照。构建时替换同一插件位置，不再附带旧 Sugar Control |
| 跟随上游构建 | 从组装现成 ArmadaOS 镜像演进到按锁定版本生成 ARM64 系统 | 使用 ARM64 Fedora bootc 基础、ArmadaOS 源码、固定组件和本地编译的内核、插件、驱动 |
| 两种交付形式 | 共用一套系统内容，安装卡与 SD 直启卡分别封装 | 安装器负责在目标 UFS 上划分空间，SD 直启卡有独立启动和根文件系统 |

### 构建边界

当前基线为 Fedora bootc 45.20261230.0 ARM64、[ArmadaOS c8e8a363](../ArmadaOS-c8e8a363/)、Linux 7.4.0 和 [Armada Sugar Control](../Armada-Sugar-Control-862d942a/)。目录短哈希标识来源快照，工作树叠加了本地修改。合并上游更新时需要主动更新锁文件并重新验证。

首次构建需要联网。仓库提供 Fedora 构建配方及相关源码快照供追溯，实际拉取锁定摘要的 ARM64 基础镜像和 37 个上游组件，另行获取 RPM、npm 依赖和 Decky Loader。内核和 Sugar 1 外置模块在本地编译。无需下载完整 ArmadaOS 成品 OCI，仍使用 OCI 作为组件和系统组装格式。Windows 下已验证的环境为 WSL2 Ubuntu 24.04 x86_64，宿主交叉编译 ARM64 内核，QEMU 执行目标架构脚本，无需 Fedora bootc AMD64 基础镜像。原生 ARM64 主机构建待复验。

## 2. 启动、部署与安装

**启动路径**　OpenABL 选择介质，加载对应启动文件和设备树，initramfs 准备 OSTree 部署，再进入用户会话。安装卡启动 Plasma 和安装向导，直启卡进入独立系统。排查时先确认实际挂载来源，仅凭启动画面不能区分 SD 与 UFS。

- 早期曾卡在 Preparing Armada，日志出现 `ostree-prepare-root.service` 和 `boot.mount` 失败。当前 [deploy.sh](../source/deploy.sh) 准备物理根的 `/sysroot` 挂载点、OSTree 布局和部署目录，[initrd.sh](../upstream/initrd.sh) 与 [boot.sh](../installer/boot.sh) 生成启动文件。[回读检查](../installer/check-root.sh)还会验证挂载点是实际目录。后续验证卡已确认从 SD 进入系统。
- 安装卡另有停在 SDDM 登录界面的历史反馈。新镜像应实测自动进入 Plasma、启动向导以及 CHECK，不能用直启卡成功代替这项验证。
- 小屏触控 CST3640 曾在面板供电前反复超时，拖慢启动。现由 [sugar1-touch](../overlay/etc/armada/sugar1-touch) 等按屏幕状态管理，休眠时配合触控服务。回归时记录开机到日志出现、进入会话两个时间点，检查驱动是否重复探测。

### 内置存储的操作边界

| 入口 | 作用与数据影响 |
| --- | --- |
| CHECK | 只读核对设备、GPT 和安装载荷 |
| SETUP | 支持匹配的原厂 15 分区布局。调整 Android userdata 会清空 Android 用户数据，后方建立 ESP、boot、根分区 |
| REINSTALL | 支持匹配的 18 分区布局。保持原有 GPT 和 Android，清空重写 sda16 至 sda18，不能借此调整 Android 空间 |

首装时 Android 用户数据区默认 58 GiB，当前 512 GB 机型约可选 8–419 GiB，实际以 CHECK 和安装器计算为准。ArmadaOS 使用 512 MiB ESP、1 GiB boot，其余空间划给根分区，根分区至少 32 GiB。安装卡含压缩分区载荷，镜像文件大小不等于安装后容量。**只将安装镜像写入 microSD，不要直接覆盖 UFS。**

[安装器](../installer/base.inc)依赖 Android userdata 和已有分区布局。目前支持双系统，尚未实现彻底清除 Android 的独占安装。选择最小 userdata 后的 Android 初始化也未验证。OpenABL 的 UNINSTALL CFW 设计为移除 Linux、扩展 userdata 并请求清除 Android 数据。它不能恢复个人文件或补回手动删除的原厂系统分区。本机完整卸载恢复仍待实测，原厂整机救援固件及工具也未确认。

## 3. 双屏、触摸与形态联动

| 部件 | 实现方式 | 验证结论 |
| --- | --- | --- |
| 主屏 DSI-2 | 面板驱动和设备树描述显示硬件。Gamescope 管理游戏画面，KDE 使用独立旋转配置 | 主屏、触摸和变形方向已实测 |
| 副屏 DSI-1 | Gamescope 保留 DRM 连接器供独立会话使用，按需启动 Plasma。CST3640 归副屏，主会话忽略该触摸设备，touch.py 将多点触摸转发至副屏 Plasma 的 Wayland 输入席位 | 开关副屏、双屏分别触摸、折叠联动已实测。副屏 KWin 禁用边缘发光，左上角光晕消失 |
| 手柄方向和折叠 | 霍尔状态驱动各自的屏幕旋转、触摸映射、声道和传感器坐标修正。唤醒时重新读取状态 | 两种形态都做过分项验证，连续变形与双屏长时间高负载待测 |
| 外屏 DP-1 | 优先级为 DP-1、DSI-2，副屏继续独立保留 | 已验证拔线回内屏和重新插线输出，带线启动仍有异常 |

修改入口包括[内核设备树和补丁](../source/files/packages/kernel/)、[游戏会话配置](../overlay/home/.config/gamescope-session-plus/sessions.d/steam)、[副屏配置](../overlay/home/.config/sugar1-mobile/)和[用户态联动程序](../overlay/home/.local/lib/sugar1/)。其中 rotate、fold、touch 和 speaker_orientation 分别负责不同联动，排查时应将手柄方向变化与屏幕折叠分开复现。

双屏融合为一个逻辑画面、上下屏实时互换 Gamescope 与 KDE 会话都只讨论过可行性，尚未实现。现有双屏验证针对独立会话。

## 4. Armada Sugar Control 与输入设备

### 控制入口

[插件源码](../Armada-Sugar-Control-862d942a/)负责页面与交互，[armada-control](../runtime/armada-control)分发设备操作，[sugar1_hw.py](../overlay/etc/armada/sugar1_hw.py)和 [sugar1_controller.py](../overlay/etc/armada/sugar1_controller.py)处理硬件状态、充电、休眠及接管设置。安装路径中仍使用 `armada-control` 这一上游标识。更新独立插件时，应同步主仓库快照、前后端接口和打包产物，避免仅替换用户目录中的前端文件，开机同步插件时可能覆盖该文件。

- **硬件状态**将充电上限、旁路供电放在顶部，机身温度汇总 SoC 温度、电池温度、风扇转速。接电时可查看 USB 输入功率。已移除重复的风扇状态、电池功率、预计续航、电池健康度和跟随手柄方向开关。
- **控制器**集中手柄接管、模拟类型、陀螺仪加载状态、震动强度、跟随手柄震动和仅机身马达设置。独立的传感器配置与上次休眠展示已移除，诊断信息留在日志中。
- **设置**沿用休眠模式选择器，提供原生、模拟休眠、深度休眠。三项和页面焦点曾在验证卡确认，后续布局整理仍需在最新安装版复查。

### 手柄、陀螺仪与震动

| 成果 | 关键实现 | 已验证与待验证 |
| --- | --- | --- |
| 原生与接管模式 | 内置 Xbox 设备由 [xpad](../drivers/xpad.c) 校正按键布局。接管默认关闭，启用时 InputPlumber 组合手柄与可用的 IMU，支持 Steam Deck、Xbox Series、Xbox 360、DualSense 目标 | 已验证接管和类型切换。逐类型检查震动、热重连、休眠恢复仍有价值 |
| 心型键长按 | [heart.py](../overlay/home/.local/lib/sugar1-heart/heart.py) 把独立 HID 心型键映射为 BTN_MODE。内置 xpad 仅在原生 Guide 位变化时上报，避免空闲数据包立即覆盖注入状态 | 原来约 0.926 ms 即释放，修复后实测超过 3 秒，能与 A 键事件重叠。Steam Deck 模拟有独立 QuickAccess，已按决定撤销强制组合映射和额外服务 |
| 陀螺仪 | [sugar1-ssc](../overlay/etc/armada/sugar1-ssc) 准备 SSC 配置，从本机 persist 读取传感器注册数据，经 ADSP、FastRPC 和 InputPlumber 提供运动输入。根据手柄方向修正安装矩阵 | 通过静置、左右侧倾、抬低上沿、水平旋转验证两种形态，实测 Steam Deck 和 DualSense 模式及唤醒后恢复。长期漂移待测 |
| 机身线性马达 | [sugar1-haptics](../overlay/etc/armada/sugar1-haptics) 读取 xpad 混合震动，合成强弱通道并按实测曲线插值，驱动 AW86927。仅机身模式保留震动信号并静音握把马达 | 长短和四档强度差异、跟随震动已确认。仅机身模式需要同时核对握把停振和机身仍响应 |
| 摇杆灯环 | 设备配置、[灯效预设](../runtime/profiles.json)和插件 RGB 页面协作 | 已实测调色，全部灯效与重启后恢复待复验 |

### Decky 入口恢复

从 KDE 返回游戏模式时曾出现整个 Decky 入口消失。仅看 `plugin_loader.service` 存活不足以证明 Steam 已加载前端。当前 [sugar1-decky](../overlay/etc/armada/sugar1-decky) 由会话标记变化触发，以普通用户检查 Steam 本机调试接口的 SharedJSContext。每 5 秒检查一次，最多约 120 秒。同一已就绪页面连续五次缺失前端才尝试重启已运行的加载器。页面切换或检测失败不会被当成连续缺失。

正常会话已验证跳过重启，异常分支做过模拟。完整故障尚未再次捕获，仍需区分前端未注入和已注入但入口不可见两类现象。临时验证机使用的前端覆盖配置不属于镜像发布方案。

## 5. 音频与外设

### 内置音频

[内核音频和 UCM 配置](../source/files/)定义声卡、功放和设备路由。[PipeWire 滤镜](../overlay/etc/pipewire/sugar1-speakers.conf)将机身扬声器作为独立输出，霍尔变化时由 [speaker_orientation.py](../overlay/home/.local/lib/sugar1/speaker_orientation.py) 在同一次更新中交换左右通道增益。两种形态下先左后右均正确，但变形后右侧明显偏弱，反序重复播放也确认右弱左强。后续用相同音量、同一信号和固定位置区分物理遮挡、功放增益及通道路由。

早期麦克风没有可用输入。[microphone.dtso](../audio/microphone.dtso) 补充数字麦克风、1.8 V 供电、2.4 MHz 时钟和采集路径。实机可录到测试提示音，两个采集通道内容相同，不标为独立立体声录音。

### 外接音频与默认路由

| 设备 | 结果 |
| --- | --- |
| MOONDROP LittleWhite | 蓝牙播放与断开回切已验证，耳机麦克风、HFP 通话及 Wi-Fi 并发长测待做 |
| AUDIRECT Atom3 | UAC1 播放与拔出回切已验证，UAC2 和高速数据传输待测 |
| DELL U2720Q | 手动选中“内置音频 DisplayPort playback”可发声，后续已验证重新插线自动发声及拔线回切 |

DP 输出的节点名包含 `HiFi__HDMI__sink`。原优先级 737 低于机身滤镜 1010，导致已识别外屏却默认走机身。当前 [WirePlumber 规则](../overlay/etc/wireplumber/wireplumber.conf.d/)设置蓝牙 1012、DP 1011、机身滤镜 1010。实机原始扬声器为 1009。测试已清除临时手动固定的输出，确认静音流实际进入 DP 节点，用户确认外屏发声。手动指定设备仍可优先，蓝牙和 DP 同接待验证。

## 6. USB-C 视频与显示器 USB Hub

初始状态下已协商 PD、掌机作为 USB 主机并受电，DP 仍为 disconnected、通道数为零。参考原厂硬件定义，在 [Sugar 1 设备树](../source/files/packages/kernel/dts/sm8650-onexsugar-sugar1.dts) 中补全 SBU 开关、方向切换及 PMIC GLINK 连接。GPIO62 低有效，GPIO63 选择方向。旧实机内核已有对应模块，本轮更新设备树后识别显示器。新构建内核使用 `CONFIG_TYPEC_MUX_GPIO_SBU=y`。

**已验证**　DELL U2720Q 可读取 EDID，重新插线后 4 通道 HBR2、3840×2160 60 Hz，用户确认可见游戏画面并能同时充电。单看连接状态或模式列表不足以确认已经出画。

**带线启动黑屏**　一次启动中 `disp_cc_mdss_dptx0_link_clk` 未启动，`ctrl_link` 返回 -16，随后链路训练失败、vblank 超时。拔线恢复内屏，再插线恢复外屏。[sugar1-dp](../overlay/etc/armada/sugar1-dp) 在游戏会话启动时检查外屏启用、主屏停用及链路时钟计数。连续 5 秒异常时临时关闭 DP，等待 4 秒再检测一次。再次失败时保留内屏至拔线或退出会话。依赖 debugfs 导出的时钟计数。正常输出分支已实测，失败分支仅模拟，底层原因仍待处理。

**显示器 USB Hub 不可用**　用户已确认通过 USB-C 直连该显示器时，其内置 USB Hub 无法使用。显示、PD、音频和 USB 数据分别验收。当前四通道 DP 读数不足以解释 Hub 整体不可用。下一轮记录正反插、冷插与热插、显示器上行端口设置、USB 2.0 与 SuperSpeed 根集线器拓扑，分别接入鼠标和存储设备，比较有无 Hub 枚举、下游枚举及传输。保留同一条线和显示器的对照结果，暂不预判根因。

## 7. 性能、电池、风扇与休眠

### 性能和散热

[armada-powerd](../runtime/armada-powerd) 读取 [Sugar 1 电源配置](../overlay/etc/armada/sugar1-power.conf)，把设备调度策略接入插件原有模式。省电和均衡使用 schedutil，保留插件性能档。三档风扇曲线分别采用不同的温度点、升降速限制和平滑系数，避免阈值附近转速突变。模式切换已实测，转速平滑只做过模拟，需记录持续负载下的温度、PWM、转速与帧时间。

自动策略在省电、均衡间切换。SoC 达 80 °C、电池达 42 °C，或未接电且电量不高于 20% 时进入省电。退出采用更低的温度和更高的电量阈值，手动切档时解除自动管理。自动策略不会主动切到性能档。

### 充电与旁路

硬件页显示的 USB 输入功率包含整机消耗，不能用于直接判断流入电池的电流。旁路沿用原厂 100 mA 限流档，不代表电池物理断开。曾出现关闭开关后仍保持低电流的故障。当前后端保存原电流限制，退出时恢复并检查硬件状态，结合约 15 秒一次的策略定时器有限重试，保留充电阈值和温控约束。插件显示恢复进度和异常。

| 实测项目 | 开启前 | 开启旁路 | 关闭旁路后 |
| --- | ---: | ---: | ---: |
| 充电限制 | 4350 mA | 100 mA | 4350 mA |
| 电池电流 | 约 1535 mA | 约 50 mA | 约 1540 mA |

本轮约 85% 电量、26 °C，起充及停充阈值保持 80% 和 90%。待补充多轮开关、拔插电源、达到上限及温控限制中的恢复测试。若电池已达到充电上限，不应仅凭没有充电电流判定恢复失败。

### 休眠和唤醒

| 模式 | 路径 |
| --- | --- |
| 原生 | 使用 Armada 的 s2idle 浅睡路径 |
| 模拟休眠 | 使用上游 fake 模式，和内核深度挂起分开处理 |
| 深度休眠 | 在系统支持 deep 时，通过 Sugar 1 后端和 systemd 挂起配置选用深睡，入睡前重新应用选择，避免被上游 s2idle 设置覆盖 |

- **高温入睡**　原生浅睡和深睡入口若峰值超过 46 °C，先熄屏散热。温度低于 46 °C、PWM 和转速均为零后复核，再继续挂起。超过 120 秒仍不满足条件时取消本次挂起。模拟休眠不计入这项验证。
- **唤醒延迟**　曾观察到电源键唤醒耗时超过 5 秒。WCN7850 恢复供电时处于 PCIe noirq 阶段，AOSS 中断仍被屏蔽，多个请求逐次等待超时。[AOSS 改动](../drivers/aoss/qcom_aoss.c)在挂起恢复过程中轮询共享内存确认，保留单次一秒超时。实机已完成唤醒和手柄复测，尚无统一条件下的延迟分布。
- **手柄恢复**　曾出现左右反向和部分按键失效，手动变形后恢复。[MCU 服务](../overlay/etc/systemd/system/sugar1-mcu.service)与触控、方向服务配合睡前断电和唤醒重连。后续一轮亮屏即正常，两种形态均需多轮复验。
- **夜间自动唤醒**　早期有一次电源键唤醒已由用户确认是手动操作，另有多次过夜自动唤醒反馈，不能混为同一事件。[IPCC 改动](../drivers/ipcc/qcom-ipcc.c)对 Sugar 1 的 SM8650 在深睡时采用及时屏蔽中断，仍需用整夜日志验证效果。电源键和定时唤醒已测，整夜净耗电、非预期唤醒次数和来源仍待确认。

## 8. 构建复现与证据

完整依赖与密码输入方式见[构建指南](../source/README.md)。在仓库根目录按目标运行下列命令之一。重建前保存同名产物和必要日志，按指南清理已有镜像工作目录。密码在本地交互输入，不写入开发记录。

```bash
./build-local.sh installer
./build-local.sh sd
./build-local.sh both
```

[prepare.py](../source/prepare.py) 在工作目录准备上游源码并合入设备改动，[kernel.sh](../source/kernel.sh) 和 [modules.sh](../source/modules.sh) 编译内核与模块，[rootfs.py](../source/rootfs.py) 组装 ARM64 系统，[deploy.sh](../source/deploy.sh) 生成部署，[stage.sh](../stage.sh) 放入配置、驱动和服务链接，最后由 [build.sh](../build.sh) 按目标生成磁盘镜像。开发应改源目录，避免只改自动生成的 .work 内容。

| 构建记录 | 覆盖范围 |
| --- | --- |
| 较早的干净克隆验证 | 一次生成安装卡和 SD 直启卡，分别校验摘要、分区和启动文件，各回读 155 个文件 |
| 2026-12-31 本轮安装卡 | 355 个内核补丁应用成功，38 个组件哈希、3 个插件包、1640 个 RPM 版本校验通过。Btrfs 回读 166 项，校验启动分区及 sda16–18 压缩和解压后的载荷 |
| 本轮增量核对 | 回读文件与当前 DP 保护、Decky 检查、充电后端、DP 音频配置、xpad 和插件前端相符。未重新生成含这些变更的 SD 直启卡 |

本地安装卡文件为 `out/armada-sugar1-0.1.1-installer.img`。以下 SHA-256 仅用于识别这一次产物。重新构建时应对照新生成的校验文件。

```text
394793c03f5aaf7bcefaf77afc9b042bb97d6c9e5c0d6c9097d809a545989f7a
```

```bash
(cd out && sha256sum -c armada-sugar1-0.1.1-installer.img.sha256)
cat out/readback.log out/verify.log
```

**未闭合的检查**　当前 QEMU 环境执行 bootc 1.17.1 的 `bootc container lint` 时返回系统调用未实现（errno 38），工程记录为缺少 openat2。构建脚本对这条错误放行，其他 lint 错误仍会中止。日志没有列出已完成的逐项检查，不能据此判定 lint 通过。后续在具备对应系统调用的环境补跑。分区和文件校验也不能替代实机启动。

## 9. 下一轮工作与验收

优先级按对启动、数据和日常使用的影响排序。此表是后续安排，未对实机执行写盘或恢复操作。

| 优先级 | 工作 | 验收依据 |
| --- | --- | --- |
| P0 | 安装卡启动与安装回归 | 从 SD 进入 Plasma 和向导，先通过 CHECK。分别在有备份的对应布局验证首装与重装，核对启动来源、分区容量、Android 保留范围和首次进入游戏模式 |
| P0 | DP 带线启动 | 记录正反插冷启动、热插拔及休眠恢复。正常时外屏持续出画，训练失败时内屏可操作，核对时钟、内核错误和回退日志 |
| P1 | 显示器 USB Hub | 实测上行枚举、下游鼠标与存储读写，确认音视频、充电和 USB 数据能否并用，单独记录速率 |
| P1 | 夜间自动唤醒与耗电 | 区分电源键、定时器和其他唤醒，记录入睡与醒来电量、充电计数、有效睡眠时长及唤醒源，跨夜重复 |
| P1 | 桌面返回游戏模式 | 多次往返 KDE 和 Gamescope，检查 Decky 入口、插件交互、手柄方向及副屏状态，收集入口消失时的前后端日志 |
| P1 | 变形后右声道偏弱 | 固定音量和测量位置，正反序分别播放相同信号，确认声道映射和响度 |
| P2 | 外设和耐久性 | 验证仅机身震动、长期陀螺仪漂移、灯效、UAC2、HFP、无线并发、持续高温散热、重复旁路开关和双屏负载 |
| P2 | 构建完整性 | 用最新源码再生成 SD 直启卡，补跑 bootc lint、原生 ARM64 构建和完整双镜像复现 |
| 研究项 | 游戏兼容与显示模式 | 《空之轨迹 1st》高亮遮挡仍需相同场景对照 Turnip、转译层与游戏设置。双屏融合和会话互换需独立原型，尚无性能或可用性结论 |

### 现场排查入口

以下命令用于读取状态。带 `--user` 的命令在掌机图形会话用户下运行。日志对外分享前删除账号、网络信息、令牌和设备标识。

```bash
# 启动介质、挂载与系统故障
lsblk -o NAME,SIZE,FSTYPE,PARTLABEL,MOUNTPOINTS
findmnt /sysroot
findmnt /boot
systemctl --failed

# 外接显示、USB 和音频路由
cat /sys/class/drm/card*-DP-*/{status,enabled,modes}
lsusb -t
wpctl status -n
pactl get-default-sink
journalctl -b -u sugar1-dp.service
journalctl -b -k | grep -Ei 'ctrl_link|dptx|link training|vblank|ucsi|typec'

# 会话、手柄和休眠
journalctl -b -u plugin_loader.service -u sugar1-decky.service -u armada-decky-ui.service
journalctl --user -b -u gamescope-session-plus@steam.service -u sugar1-heart.service
inputplumber device 0 targets list
cat /sys/power/mem_sleep
journalctl -b -k | grep -Ei 'suspend|resume|wakeup|aoss|ipcc'
journalctl -b | grep -F 'Sugar 1: sleep battery'
```

发生重启后用 `journalctl --list-boots` 核对故障所在启动周期，再将对应命令的 `-b` 换成 `-b -1` 等实际编号。记录镜像摘要、启动介质、手柄形态、接管类型、供电状态、复现步骤及人工观察，便于下一轮对照。

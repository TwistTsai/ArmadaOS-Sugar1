# ArmadaOS for ONEXSUGAR Sugar 1 · 0.1.1

> **发布说明**
>
> 本项目由 ChatGPT 辅助完成。由于本人没有代码审查能力，本仓库仅发布工程文件和构建说明，**不提供预构建的安装镜像**。如需安装，请按照下文的[构建流程](#构建)自行生成镜像。

用 [ArmadaOS 官方 arm64 OCI](https://github.com/armada-os/armada/pkgs/container/armada) 和仓库内的设备文件构建 Android + ArmadaOS 双系统 microSD 安装卡。无需掌机、原厂 OTA 或旧版镜像。**安装前请阅读[安装说明](#使用)，首装会清空 Android 用户数据。**

## 功能与验证范围

下表依据 Sugar 1 实机开发期间的分项测试整理。构建校验覆盖镜像结构和文件内容，0.1.1 成品的全新安装与重装尚待实机复验。

| 模块 | 当前可用功能 | 验证范围与限制 |
| --- | --- | --- |
| 双屏与变形 | 主屏游戏、副屏开关、双屏触摸、折叠联动、Plasma Mobile | 长时间双屏高负载和连续变形压力测试待做 |
| 手柄 | 原生输入、Armada Control 接管与类型切换、唤醒后恢复布局、摇杆 RGB | Steam Deck、DualSense 体感方向已验证，游戏内长期漂移待测 |
| 触觉 | 机身马达跟随手柄振动 | 已实测长短和强弱反馈 |
| 音频 | 双形态扬声器左右声道切换、内置麦克风、蓝牙和 USB 输出 | 麦克风两路采样相同。蓝牙实测 MOONDROP LittleWhite 的 AAC 播放，USB 实测 AUDIRECT Atom3 的 UAC1 输出及拔出回切 |
| 电源与散热 | 性能策略、自动风扇、充电上限、旁路、USB 输入功率、续航估算 | 续航预测精度及长时间高温负载下的风扇曲线待验证 |
| 待机 | 浅睡、实验性深睡、入睡前冷却、分段耗电记录 | 电源键和 RTC 唤醒已验证。**深睡期间曾出现非预期唤醒，原因仍待确认** |

尚未实测的硬件组合包括 USB Audio Class 2、蓝牙耳机麦克风与 HFP 通话、DisplayPort 视频和音频、多外设同时接入扩展坞、Wi-Fi 与蓝牙长期并发。USB 接口版本与 USB Audio Class 是两个不同的指标。

## Sugar 1 特有硬件如何工作

| 硬件 | 处理过程 | 工程入口 |
| --- | --- | --- |
| 折叠与手柄霍尔 | 分开读取折叠和手柄方向状态。前者控制副屏，后者联动显示旋转、按键布局、体感坐标和扬声器声道 | [会话服务](sugar1/overlay/home/.local/lib/sugar1/)、[驱动](sugar1/drivers/) |
| 双屏触控 | Gamescope 为副屏保留 DSI-1，副屏供电后创建 CST3640 设备，按输出方向映射触摸坐标 | [启动配置](sugar1/upstream/initrd/usr/lib/sugar1/)、[触摸服务](sugar1/overlay/etc/armada/sugar1-touch) |
| 手柄与传感器 | 内置手柄通过 xpad 和 HID 驱动工作。开启接管后由 InputPlumber 模拟目标手柄，SSC 提供体感数据 | [设备服务](sugar1/overlay/etc/armada/)、[Armada Control](decky/armada-control/) |
| 散热和供电 | 插件经系统服务读写性能策略、风扇和充电设置，systemd 在睡眠前执行冷却检查 | [运行时](sugar1/runtime/)、[系统服务](sugar1/overlay/etc/systemd/system/) |
| 内置音频 | PipeWire 提供固定扬声器输出，设备树与 ALSA UCM 配置麦克风供电、时钟和采集路径 | [音频配置](sugar1/audio/) |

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

[下载程序](sugar1/upstream/fetch.py) 从 GitHub Container Registry 匿名拉取固定摘要，并核对 [Armada 源码版本](https://github.com/armada-os/armada/tree/76a057478fab9e9ee40ccb396ae4323c67c221a4)。[组装程序](sugar1/upstream/compose.py) 按清单和 SHA-256 从官方层与设备差分中取出文件。仓库不含 OCI 层或成品镜像。内核、固件和基础系统以匹配的二进制资产参与组装，不在此流程中从源码重编。Ubuntu 工具包按 APT 索引校验后复用缓存。

## 控制入口

安装卡和内置系统均只打包本仓库修改的 **Armada Control** 作为硬件控制插件。安装卡启动到 Plasma 安装桌面，完整硬件服务在安装到内置存储后启用。进入游戏模式，打开 Decky → Armada Control 管理设备，无需另装控制插件。

## 手柄接管

打开 Decky → Armada Control → 控制器模拟，切换「接管内置手柄」。新安装默认关闭，Steam 使用原生 Xbox 360 输入。开启后可以选择 Steam Deck、Xbox Series、Xbox 360 或 DualSense。首次开启默认 Steam Deck。关闭时保留模拟类型，再次开启时恢复。切换期间手柄会短暂断开。

接管规则仅匹配内置 USB 端口 `usb-0001:01:00.0-1/input0` 的 `045e:028e`。开关通过增删 `/etc/inputplumber/devices.d/00-sugar1.yaml` 并重启 InputPlumber 生效，模拟类型保存在 `/etc/armada/controller.conf`。更换类型时只更新 Sugar 1 的虚拟手柄。接管关闭时系统跳过手柄模拟启动检查。

爱心键由 [heart.py](sugar1/overlay/home/.local/lib/sugar1-heart/heart.py) 读取实体按键事件并转发为 Guide 键。休眠时 [MCU 服务](sugar1/overlay/etc/systemd/system/sugar1-mcu.service) 关闭手柄控制器供电，恢复后重新上电，由 [sugar1-pad](sugar1/overlay/etc/armada/sugar1-pad) 处理重连与布局恢复。

摇杆灯由 [armada-control](sugar1/runtime/armada-control) 通过 LED 设备的 sysfs 路径动态定位 hidraw，向控制器写入 64 字节的灯效报告。开关和亮度使用命令 0xFD，自定义颜色使用 0xFE。无需固定 USB 枚举编号。

## Sugar 1 硬件控制

进入 Decky → Armada Control → 配置文件 → Sugar 1 硬件。全新安装沿用系统充电阈值、原生手柄和默认休眠方式。自动调度、旁路和机身跟随振动默认关闭。

| 设置 | 工作方式 |
| --- | --- |
| 深度休眠（实验） | 选择内核 `deep`，下一次休眠使用该模式。关闭时切回 `s2idle`。记录休眠时长。起止均未接 USB 且间隔至少 60 秒时，根据电荷差估算平均电流。 |
| 充电上限 | 提供 60%、70%、80%、90%、100% 五档。恢复充电阈值比上限低 10 个百分点。固件阈值和电流限制均做回读。 |
| 旁路供电 | 接入 USB 且电量至少 25% 时可开启。临时将电池充电电流限制设为零，保留 USB 供电。每 15 秒检查拔线和电量，电量降至 20% 或拔线时退出。休眠与正常关机前恢复原限制。 |
| 机身线性马达 | 打开「跟随手柄振动」后，AW86927 跟随内置手柄的振动强度和持续时间，支持提前停止。独立强度可选 0%、25%、50%、75%、100%，0% 静音。 |
| 性能模式 → 自动 | 每 15 秒读取 armada-power 及电池状态。SoC 达 80 °C、电池达 42 °C 或未接电且电量降至 20% 时使用 Eco。SoC 低于 70 °C、电池低于 39 °C 且已接电或电量高于 25% 时恢复 Balanced。跟随各档 Sugar 1 风扇曲线和内核热保护。手动改档后退出自动调度。 |

电池管理显示电池端电压、电流、净充放电功率、固件健康度、循环次数及满充容量。USB 输入功率单列。打开硬件页时，续航和充至设定上限的时间按近一分钟内最多 6 个电池电流样本估算，首个样本使用当时的电流。切换供电状态、修改充电上限、休眠唤醒或采样中断超过 30 秒后重新计量。旁路和电流过小时隐藏估算。充电后期电流下降时，实际用时会延长。休眠记录包含时长和起止电量，起止均未接 USB、时长至少 60 秒且电荷下降时显示消耗量、平均电流和按满充容量折算的每小时耗电比例。最近一次至少 1 小时的记录单独保留。

跟随振动依赖配套的 `sugar1-xpad.ko` 和 `sugar1-haptics`。驱动仅为内置手柄发布只读 `sugar1_rumble` 属性。服务将强弱通道合成为单个机身马达的振幅，再按实机调校的曲线输出。短时间内的多次变化可能合并，单马达无法分别再现左右振动或重放高精度触觉波形。关闭跟随后服务停止。

在「性能模式」里选择省电、均衡（默认）、性能或自动。这里和 Steam 快捷菜单共用 armada-powerd 的档位。手动选择固定档位会关闭自动调度。

- 省电和均衡采用原厂 `init.kernel.post_boot-pineapple_default_2_3_2_1.sh` 在缺少 WALT 时使用的 schedutil 配置。实机 SoC 2.0 的 policy0、2、5、7 最低频率依次为 556800、614400、499200、672000 kHz。自定义频率上限优先。
- 主线内核缺少 Android WALT。原厂 OneXConsole 调用 Android 系统省电接口，省电档的 CPU 和 GPU 上限沿用 Armada Eco。均衡档默认解除 CPU 降频限制。
- 性能档保留 Armada 原始 CPU 和 GPU 调度。插件编辑的 `/etc/armada/power-profiles.conf` 优先于设备默认值 `/etc/armada/sugar1-power.conf`。重置档位时恢复对应的设备默认值。

在 Armada Control 的「性能模式」中切档会同步切换风扇曲线。「风扇配置」仍可编辑曲线和恢复设备默认值。自动模式跟随实际选择的省电或均衡档。

| 模式 | 默认曲线 | 低负载行为 | 曲线满速温度 |
|---|---|---|---|
| 省电 | Relaxed | 平滑温度 ≤42 °C 停转，≥46 °C 重新起转 | 80 °C |
| 均衡 | Moderate | 最低 PWM 56/255 | 78 °C |
| 性能 | Aggressive | 最低 PWM 80/255 | 72 °C |

每 3 秒采样一次，以最热的三个芯片温区均值平滑调速。原厂 Android 使用机身温区，表中温度为 Sugar 1 Linux 芯片温区的调校值。单个受监测温区达到 70 °C 时立即提至至少 80% 占空比，达到 80 °C 时满速。温度读数全部丢失时至少维持 PWM 128。非零运行值下限为 51，起转时至少为 80。启用充电风扇下限时，接电期间优先满足该下限。深度休眠由内核关闭风扇 PWM，唤醒后重新调速。

体感设置位于控制器页面。使用接管模式并选择 Steam Deck 或 DualSense。工程内的 `sugar1-ssc.tar.xz` 仅含 Sugar 1 原厂 vendor 的 `etc/sensors/config` 和 `sns_reg_config`。vendor 镜像 SHA-256 为 `b1463b3e206be9219d5288c00aef57f47a4001e476f116fba8e4d48cf63f184c`。启动时用 debugfs 只读提取本机 persist 分区的传感器记录到 `/run/armada/ssc`，不在镜像中保存单机校准数据。重新构建无需 OTA。

启用接管和陀螺仪后，Steam Deck 和 DualSense 可随手柄变形自动调整体感方向。使用默认方向即可。霍尔状态为 0 时，系统在 SSC 坐标系中绕 Z 轴旋转 180°，保留插件设置的手动方向修正。状态回到 1 时撤销自动修正。切换时会重启 InputPlumber，虚拟手柄会短暂断开，其他由 InputPlumber 管理的设备也会重连。连接稳定后平放几秒，让自动校准完成。

实机已验证两种模拟模式下的抬上边缘、抬右手柄、水平顺时针旋转和深度休眠后数据恢复。变形前后方向对照使用 DualSense。原生手柄模式下自动停止方向监听，关闭体感会移除 FastRPC 输入源。游戏内灵敏度和长时间漂移仍需验证。

## 深度休眠与唤醒

在「Sugar 1 硬件」中打开「深度休眠」。使用系统真实休眠时，`sugar1-power-sleep.service` 在进入休眠前按已保存的设置生成 `/run/systemd/sleep.conf.d/95-sugar1.conf`，让 systemd-sleep 在 Armada 调度程序之后选择 deep。唤醒时清理临时文件。关闭开关恢复 s2idle。模拟休眠不经过内核深度休眠流程。

深睡和浅睡共用 46 °C 入睡条件。系统请求休眠时，若任一受监测的芯片温区超过 46 °C，先关闭正在亮起的屏幕并降低 CPU、GPU 频率，风扇以 80% 占空比降温，达到 70 °C 时满速。所有温区低于 46 °C 且 PWM 和转速都归零后才进入休眠。初始温度正好 46 °C 时按原流程休眠。等待达到 120 秒仍未满足条件则取消休眠并恢复屏幕与性能档位。充电浅睡期间仍遵循内核的充电风扇设置。

Armada Control → Sugar 1 硬件 → 最近一次分段待机，显示最近一组至少两次的离电休眠。相邻间隔不超过 20 分钟且未检测到接电时，分别累计休眠、期间清醒的时长和净耗电。清醒时间也可能包含手动使用。未知来源次数仅表示内核未识别唤醒中断。缺少电荷采样、净电荷增加或时间不足一分钟时只显示时长。重启后重新分组，上一组结果保留到下一组形成。

用 `journalctl -b -u systemd-suspend -u sugar1-power-sleep` 查看入睡前温度、冷却时间、唤醒中断和每段电量变化。IRQ 0 表示系统未报告唤醒中断来源。

设备内核 在系统休眠和恢复期间轮询高通 AOSS 消息回执，保留每条消息 1 秒的超时保护。正常运行仍由中断通知。修改后的驱动源码位于 `sugar1/drivers/aoss/qcom_aoss.c`，对应 Linux 7.2.6 的 `drivers/soc/qcom/qcom_aoss.c`。构建安装镜像直接使用仓库内的 `linux.delta` 和 `linux-sleep.delta`，保留基础 OSTree 对象，并将修改后的内核 同步到部署目录、ESP 和 boot。

实机 已验证一次 RTC 唤醒和两次电源键唤醒。内核从恢复非启动 CPU 到退出休眠约 1.92–1.95 秒。该时间不含屏幕和用户会话完全就绪的时间。

可用以下命令核对运行版本、实际进入的模式和手柄重连记录。

```bash
uname -v
sudo dmesg | grep -E 'PM: suspend (entry|exit)|Enabling non-boot CPUs|retaining firmware layout'
sudo journalctl -b -u sugar1-power-sleep.service
cat /sys/power/suspend_stats/{success,fail}
```

## 内置扬声器

Steam 游戏模式和桌面共用 PipeWire 的「Sugar 1 Speakers」输出。内置扬声器声道随手柄霍尔状态切换，变形过程中已播放的音频流继续使用同一个输出。显式选择原始 ALSA 扬声器输出的应用会绕过方向修正。DisplayPort、USB 和蓝牙音频仍使用各自的输出。

实机已验收两种手柄形态的左右声道。

## 内置麦克风与启动设备树

系统声音设置中的「Internal Microphone」使用 48 kHz、16 位双通道采集。实机两路信号相同。录音期间由 ALSA DAPM 启用 1.8 V 麦克风电源，输入流关闭并进入空闲挂起后释放电源。可用 `pactl get-default-source` 检查默认输入，内置麦克风的名称为 `alsa_input.platform-sound.HiFi__Mic__source`。

构建时以启动分区的 Sugar 1 设备树为基准，合入 `sugar1/audio/microphone.dtso`，再同步到 EFI、启动分区和系统内核目录。保留副屏 CST3640 的 `status = "disabled"`，由 `sugar1-touch` 在副屏供电后按需创建触控设备。直接使用官方系统内核目录的原始设备树会导致单屏启动时反复等待副屏触控响应。

## 蓝牙音频

在系统蓝牙设置中配对耳机。使用自动输出选择时，WirePlumber 优先选择蓝牙耳机，断开后恢复 Sugar 1 Speakers。手动指定输出的应用仍按自身设置播放。听音乐或玩游戏时选择 A2DP 高保真回放。HFP 通话尚未实测。

## 镜像与空间管理

成品为 `sugar1/out/armada-sugar1-0.1.1-installer.img`。构建会回读 Btrfs 文件、两套 BLS 和 KERNEL 启动参数、分区边界及三个内置分区的压缩和解压摘要。通过后发布到 out，同目录包含摘要和校验记录。

```bash
(cd sugar1/out && sha256sum -c armada-sugar1-0.1.1-installer.img.sha256)
```

安装卡使用 Ubuntu 的 btrfs-progs 6.17.1（构建时下载并校验 SHA-256），以 Zstd 级别 6 压缩可写的 SD 根文件系统。安装桌面直接启动 Plasma，Steam 运行库只放入内置系统。内置系统使用独立的 Zstd 级别 9 压缩载荷，安装器写入后将 Btrfs 扩展到实际分配的分区大小。

流程先制作 SD 根分区，再复用展开目录制作内置系统。支持插入文件区间的文件系统会直接在 SD 根分区文件前腾出启动分区空间。构建成功后自动清理中间文件。中断后执行 `make clean` 再重新构建。清理保留 out 和下载缓存，下一次构建前先移走旧成品和摘要。

## 适配文件

- `sugar1/upstream/` 存放 OCI 部署清单、匹配的预编译内核、DTB、基础模块、固件、initramfs、OSTree 元数据及外置模块构建头文件。更换官方 OCI 需同步更新匹配的部署清单和设备资产。
- `sugar1/drivers/` 从 C 源码交叉编译 hid-oxp、sugar1-xpad、sugar1_touch。原内核使用 Arm GNU 14.2，Ubuntu GCC 13 走 Kbuild 兼容对齐选项，外置模块省略 BTF 调试信息。
- `decky/armada-control/` 与 `sugar1/runtime/` 提供前端、Python 后端、设备识别和特权服务。小屏状态与开关、摇杆灯效、风扇曲线及转速统一在 Armada Control 中管理。
- `sugar1/overlay/` 包含 Gamescope、Plasma Mobile、触控、折叠和系统服务。主屏为 DSI-2，副屏为 DSI-1。
- `sugar1/installer/sugar1.conf` 是两套启动项的源模板。生成时分别使用 s.r=8s 和 s.r=8i，校验时拒绝会关闭副屏的 video=DSI-1:d 参数。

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

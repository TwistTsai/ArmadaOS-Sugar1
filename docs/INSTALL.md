# 0.1 安装卡（R11.1）与 Android 容量恢复

仅用于 ONEXSUGAR Sugar 1，主 UFS 容量 507376566272 字节，逻辑扇区 4096 字节，原厂 15 分区或本项目 58 GiB Android 双系统 18 分区布局。需要已可启动 Linux 的 OpenABL。菜单按 [v1.3](https://github.com/OpenHandheldCollective/OpenABL/blob/v1.3/README.md) 编写。R8 已完成实机安装，R11.1 新卡和卸载流程尚未实机执行。

**首次安装会删除 Android 用户数据。卸载会同时删除 Linux 和 Android 用户数据。** 请先将个人资料和游戏存档备份到其他介质并验证备份。GPT 备份只包含分区结构。重装会清空 ArmadaOS 分区上的用户文件、游戏、存档和设置。

## 已安装 ArmadaOS，保留 Android 重装

使用 0.1 或 R11.1 安装卡。旧 R11 没有重装入口。重装使用原分区边界，不重新分区。安装系统内容与 R11 相同。

1. 备份 ArmadaOS 用户文件、存档及其他重要资料。使用 32 GB 或更大的 microSD，在镜像所在目录执行 `sha256sum -c armada-sugar1-0.1-ufs58-installer.img.sha256`。将 IMG 写入整张 microSD 并回读校验。不要直接写入 UFS。
2. 接入持续供电和 USB 键盘。关机插卡，音量下加电源进入 OpenABL，选择 Linux、SD card、Start Linux。保持内置分区卸载，勿在文件管理器打开内置盘。
3. 在安装桌面打开「Sugar 1 内置双系统安装与重装」，或执行 `bash /run/sugar1-r11/start`。输入 `CHECK` 并按提示输入安装卡用户的 sudo 密码。核对输出为 `REINSTALL` 和 `CHECK OK`。检查只读，首次安装与重装命令不能互换。
4. 再次打开安装入口，输入 `REINSTALL`。复核目标为 sda16 ARMADA、sda17 ARMADA_BOOT、sda18 ARMADA_ROOT。确认备份完成后依次输入 `ERASE ARMADAOS` 和 `REINSTALL 16-18`。在任一确认处按回车取消。
5. 安装器按 sda18、sda17、sda16 顺序写入并回读，扩展 Btrfs 至原有分区大小。保留 sda1–15、GPT、分区 GUID 和 OpenABL。看到 `REINSTALL COMPLETE` 和 `INSTALL COMPLETE` 后关机拔卡，从 Linux / Internal 启动。音量上加电源验证 Android。
6. 出现 STOPPED 时先检查输出。若写入途中断电或失败，留在安装卡环境，保留日志。文件系统损坏、UUID 或标签不符时重装入口会停止，切勿改用 SETUP 或手动删除分区。

| 命令 | 适用布局 | 写入范围 |
| --- | --- | --- |
| CHECK | 两种已知布局 | 只读检查 |
| REINSTALL | 已安装的 18 分区双系统，Android 约 58 GiB | 仅 sda16–18 |
| SETUP | 原厂 15 分区 | 修改 GPT，重建 Android 用户数据区并安装 ArmadaOS |

## 首次安装

1. 准备持续供电、USB 键盘、32 GB 或更大的 microSD。在镜像所在目录运行 `sha256sum -c armada-sugar1-0.1-ufs58-installer.img.sha256`。写整卡并回读校验。严禁将该镜像直接写入 UFS 或 Android boot。
2. 关机插卡，音量下加电源进入 OpenABL。选择 Linux、SD card、Start Linux。预期进入 Plasma 安装桌面。使用 Sugar 1 专用安装入口，或执行 `bash /run/sugar1-r11/start`。首次输入 `CHECK`，按提示输入安装卡用户的 sudo 密码。此步骤只读。
3. 核对 /sysroot 来源为 /dev/mmcblk0p3、/boot/efi 为 /dev/mmcblk0p1，参数包含 s.r=8s。R11 沿用 R8 启动标识以保持 510 字节内核命令行。确认预检顺利校验全部三个载荷并退出。出现 STOPPED 或容量、分区、来源不符时停止。
4. 重新打开入口并输入 `SETUP`。计划保留 sda1–14，sda15 为 Android userdata 约 58 GiB，新增 sda16 ARMADA 512 MiB、sda17 ARMADA_BOOT 1 GiB、sda18 ARMADA_ROOT 约 393.74 GiB。确认已备份再依次输入 `ERASE ANDROID DATA` 和 `INSTALL 58`。写盘期间保持供电，等待 INSTALL COMPLETE。
5. 完成后关机，拔卡，将卡第一分区 SUGAR1-R11-backup 中 gpt.bin、before.sfdisk、plan.sfdisk 另存到电脑。若写入中断，保留卡和现场日志，先从 SD 启动检查 GPT，不要重复 SETUP 或直接回写旧分区表。
6. OpenABL 设置 Linux、Internal，音量上保留默认 Android 行为。单电源进入 ArmadaOS，音量上加电源进入 Android，音量下加电源回 OpenABL。首次 Android 可能要求 Recovery 重置。内置系统核对 s.r=8i、/sysroot 为 sda18、/boot 为 sda17、/boot/efi 为 sda16。首次 Steam 初始化需要联网。及时更改系统初始密码。

## 归还 Android 容量

1. 再次备份两个系统，确认 GPT 备份属于当前机器。拔卡，从 OpenABL 选择 Uninstall CFW。核对 userdata 之后只有上述三个 Linux 分区。v1.3 按位置删除后续分区，遇到额外分区、菜单缺失或 GPT 异常先停止。
2. 两次确认后等待 GPT 扩展和校验完成。进入 Android Recovery 完成数据清除并重启。若 GPT 写入或回读失败，停止操作并保留故障信息。
3. 再进 OpenABL，明确设 Boot mode 为 Android。拔卡启动并完成初始化，核对 userdata 恢复原始约 453.125 GiB 分区容量，系统可用量会扣除文件系统开销。该流程保留 OpenABL。原厂 A/B OTA 不包含 userdata 和整盘 GPT，不能代替容量恢复。

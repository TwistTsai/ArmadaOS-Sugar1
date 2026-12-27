# R10 安装卡与 Android 容量恢复

仅用于 ONEXSUGAR Sugar 1，主 UFS 容量 507376566272 字节，逻辑扇区 4096 字节，原厂 15 分区。需要已可启动 Linux 的 OpenABL。菜单按 [v1.3](https://github.com/OpenHandheldCollective/OpenABL/blob/v1.3/README.md) 编写。R8 已完成实机安装，R10 新卡和卸载流程尚未实机执行。

**首次安装会删除 Android 用户数据。卸载会同时删除 Linux 和 Android 用户数据。** 请先将个人资料和游戏存档备份到其他介质并验证备份。GPT 备份只包含分区结构。已装双系统时不要用此卡更新。

## 首次安装

1. 准备持续供电、USB 键盘、32 GB 或更大的 microSD。在 out 目录运行 `sha256sum -c armada-sugar1-r10-ufs58-installer.img.sha256`。写整卡并回读校验。严禁将该镜像直接写入 UFS 或 Android boot。
2. 关机插卡，音量下加电源进入 OpenABL。选择 Linux、SD card、Start Linux。预期进入 Plasma 安装桌面。使用 Sugar 1 专用安装入口，或执行 `bash /run/sugar1-r10/start`。首次输入 `CHECK`，按提示输入安装卡用户的 sudo 密码。此步骤只读。
3. 核对 /sysroot 来源为 /dev/mmcblk0p3、/boot/efi 为 /dev/mmcblk0p1，参数包含 s.r=8s。R10 沿用 R8 启动标识以保持 510 字节内核命令行。确认预检顺利校验全部三个载荷并退出。出现 STOPPED 或容量、分区、来源不符时停止。
4. 重新打开入口并输入 `SETUP`。计划保留 sda1–14，sda15 为 Android userdata 约 58 GiB，新增 sda16 ARMADA 512 MiB、sda17 ARMADA_BOOT 1 GiB、sda18 ARMADA_ROOT 约 393.74 GiB。确认已备份再依次输入 `ERASE ANDROID DATA` 和 `INSTALL 58`。写盘期间保持供电，等待 INSTALL COMPLETE。
5. 完成后关机，拔卡，将卡第一分区 SUGAR1-R10-backup 中 gpt.bin、before.sfdisk、plan.sfdisk 另存到电脑。若写入中断，保留卡和现场日志，先从 SD 启动检查 GPT，不要重复 SETUP 或直接回写旧分区表。
6. OpenABL 设置 Linux、Internal，音量上保留默认 Android 行为。单电源进入 ArmadaOS，音量上加电源进入 Android，音量下加电源回 OpenABL。首次 Android 可能要求 Recovery 重置。内置系统核对 s.r=8i、/sysroot 为 sda18、/boot 为 sda17、/boot/efi 为 sda16。首次 Steam 初始化需要联网。及时更改系统初始密码。

## 归还 Android 容量

1. 再次备份两个系统，确认 GPT 备份属于当前机器。拔卡，从 OpenABL 选择 Uninstall CFW。核对 userdata 之后只有上述三个 Linux 分区。v1.3 按位置删除后续分区，遇到额外分区、菜单缺失或 GPT 异常先停止。
2. 两次确认后等待 GPT 扩展和校验完成。进入 Android Recovery 完成数据清除并重启。若 GPT 写入或回读失败，停止操作并保留故障信息。
3. 再进 OpenABL，明确设 Boot mode 为 Android。拔卡启动并完成初始化，核对 userdata 恢复原始约 453.125 GiB 分区容量，系统可用量会扣除文件系统开销。该流程保留 OpenABL。原厂 A/B OTA 不包含 userdata 和整盘 GPT，不能代替容量恢复。

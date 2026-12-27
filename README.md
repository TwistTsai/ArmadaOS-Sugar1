# ArmadaOS for ONEXSUGAR Sugar 1

R10 是基于 ArmadaOS 76a0574 与 Linux 7.2.6 #17 的社区移植。开发基线为从 R8 安装到 UFS 后逐步升级的实机。R10 整卡镜像用于原厂分区设备首次安装，尚未用这份新镜像重新刷机。

**已装双系统的设备不要重复安装。安装会清空 Android 用户数据。** 请先阅读[安装和恢复](docs/INSTALL.md)。

| 组件 | 当前行为 |
| --- | --- |
| 大屏 | 默认进入 Steam Gamescope，随手柄翻转，触控同步 |
| 小屏 | 默认关闭，由 Sugar Control 启动独立 Plasma Mobile 6.8.4 会话。Wayland 触摸、隐藏光标、简体拼音和英文键盘 |
| 手柄 | 下右左上对应 A B X Y，心形键 Guide，返回键 KEY_RECORD。休眠前停止震动 |
| Decky | Sugar Control 0.1.4 控制小屏和风扇曲线 |
| 性能浮窗 | 保留系统默认预设。未取得独立 CPU 和 GPU 实测功耗 |

## 开发

没有全局 make 的本地主机可直接运行 `bash check.sh && bash release.sh`。同名成品需先归档。

在仓库根目录运行 `make check` 可离线测试分区计划、拒绝错误布局、校验移动桌面配置和透明光标。测试不访问块设备。使用 Node.js 22 和 npm 执行 `make plugin` 可重编 Decky 前端。

完整镜像采用已准备好的 R5b OSTree 部署、SD 系统、内核及固件。Git 只保存移植代码、安装器、布局测试样本、插件和构建流程。单独克隆仓库不能还原基础系统。已有离线输入时执行 `make image`，详见[构建和复现](docs/BUILD.md)。

- `overlay/` 是内置系统的配置和用户服务，`stage.sh` 负责启用服务。
- `drivers/` 包含内置手柄 xpad、hid-oxp 和副屏触控驱动源码。
- `installer/` 生成内置文件系统、SD 启动文件和分区校验清单。
- `plugin/` 包含 Sugar Control 的前后端、依赖锁和已构建前端。
- [版本与回归范围](docs/STATUS.md)

## 来源与许可

项目基于 [Armada](https://github.com/armada-os/armada/tree/76a0574)、Linux 及 [OpenABL](https://github.com/OpenHandheldCollective/OpenABL/tree/v1.3)。安装器复用了 Armada 的分区规划代码。保留[上游许可说明](docs/Armada-LICENSE.md)和驱动各自的 SPDX 标识，GPL v2 正文见 [COPYING](COPYING)。基础系统、硬件固件和 Android OTA 未随 Git 源码分发。

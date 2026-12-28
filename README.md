# ArmadaOS for ONEXSUGAR Sugar 1 · 0.1

[安装与重装](docs/INSTALL.md) · [源码构建](docs/BUILD.md) · [硬件适配](hardware/README.md) · [灯光协议](docs/RGB.md) · [验证记录](docs/STATUS.md)

适用于 ONEXSUGAR Sugar 1（SM8650）的 ArmadaOS 社区移植。版本 0.1 汇总 R11 的系统配置和 R11.1 的双系统安装器。基于 [Armada 76a0574](https://github.com/armada-os/armada/tree/76a057478fab9e9ee40ccb396ae4323c67c221a4)、Linux 7.2.6 #17 和 Sugar Control 0.1.7。

## 使用体验

| 功能 | 行为 |
| --- | --- |
| 大屏 | 默认进入 Steam 游戏模式。切换桌面后进入 Plasma Mobile，可从桌面返回游戏模式 |
| 小屏 | 在游戏模式中展开开启、折叠关闭。允许手动切换，直到下一次折叠状态变化或重新进入游戏模式 |
| 显示与触控 | 大小屏随手柄翻转，副屏使用独立 KWin 和 Wayland 多点触控。两屏使用 2 倍缩放、暗色主题和中英文键盘 |
| 手柄 | 调整 ABXY 映射，心形键触发 Guide，返回键映射到 KEY_RECORD。支持休眠停振和唤醒恢复 |
| Sugar Control | Decky 插件提供小屏开关、三档风扇策略、灯环开关、四档亮度、十个灯效预设和圆形色盘 |

## 安装前

## 一键构建

在具备[主机依赖](docs/BUILD.md)的 Ubuntu 24.04 x86_64 上，以普通用户执行。预留 120 GiB Linux 文件系统空间。

```bash
git clone https://github.com/TwistTsai/ArmadaOS-Sugar1.git
cd ArmadaOS-Sugar1
make image
```

产物为 `out/armada-sugar1-0.1-ufs58-installer.img` 和同名 SHA-256 校验文件。首次构建自动拉取约 5 GiB 的 ArmadaOS arm64 OCI 层，叠加 Sugar 1 设备差异和 R11.1 安装器。无需 R5b 整盘、私有输入包或连接实机。默认使用仓库内的适配内核、固件、模块和插件产物。

## 安装模式

| 安装卡命令 | 适用设备 | 数据变化 |
| --- | --- | --- |
| `CHECK` | 原厂 15 分区或本项目 18 分区布局 | 检查布局和载荷，只读 |
| `SETUP` | 原厂 15 分区 | 修改 GPT，清空 Android 用户数据，为 Android 保留约 58 GiB |
| `REINSTALL` | 已安装、与本项目匹配的 58 GiB Android 双系统布局 | 保留 GPT 和 Android，清空并重写 ArmadaOS 的 sda16–18 |

安装前请备份资料，按[安装指南](docs/INSTALL.md)从 microSD 启动。R11.1 已通过离线镜像校验和实机分区样本测试，尚未在设备上执行重装。

## 开发入口

在 Linux 上使用 Bash、Python 3.11+、Node.js 22 和 npm。

```bash
git clone https://github.com/TwistTsai/ArmadaOS-Sugar1.git
cd ArmadaOS-Sugar1
bash check.sh
(cd plugin && npm ci && npx tsc --noEmit && npm run build)
node tests/rgb-ui.mjs
```

| 目录 | 内容 |
| --- | --- |
| [upstream/](upstream/) | 官方 OCI 下载、OSTree 部署清单、设备差异和启动配置 |
| [hardware/](hardware/) | 对应上游提交的设备树、11 个内核补丁、音频拓扑、UCM 和系统集成差异 |
| [drivers/](drivers/) | xpad、hid-oxp、Sugar 1 触摸模块源码 |
| [overlay/](overlay/) | 安装目标的系统配置、用户服务、触控桥、旋转与折叠控制 |
| [plugin/](plugin/) | Sugar Control 的 Python 后端、React 前端和编译产物 |
| [installer/](installer/) | SD 安装环境、分区识别、载荷写入与回读校验 |
| [tests/](tests/) | 多点触控、双屏旋转、折叠、灯光协议和界面测试 |

## 来源与许可

本项目基于 [Armada](https://github.com/armada-os/armada)、Linux 及 [OpenABL](https://github.com/OpenHandheldCollective/OpenABL)。保留上游署名、源码中的 SPDX 标识和各组件的许可条款。参见 [COPYING](COPYING) 与 [Armada 许可说明](docs/Armada-LICENSE.md)。

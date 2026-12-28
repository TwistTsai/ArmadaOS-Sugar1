# 0.1 验证范围与历史记录

最新基线见本文的 R11 与 R11.1 两节。以下依次列出各开发阶段的测试结果。

- R8 由 SD 安装到 UFS，用户确认与 Android 共存。保留 OpenABL 启动方式与 Android 约 58 GiB 的 userdata。此数值来自安装器 8 GiB 下限加 50 GiB，并未测试 8 GiB 单独运行 Android。
- R9 将内置 Xbox 360 接口下、右、左、上修正为 304、305、307、308。F20 转 Guide，F17 转 KEY_RECORD。未单独核实游戏内截图落盘。外接 Xbox 手柄不匹配内置路径。
- R10 保留主 Gamescope 的 DSI-1 租赁。离线镜像 r10-offline 的副屏使用独立 Plasma Mobile，CST3640 触摸经 XTest 转给 1240×1080 副 Xwayland。已实测点击、拖动、重新打开小屏、隐藏光标和拼音输入。没有原生多点手势。
- 仅 XFixes 隐藏仍可见箭头，增加透明 SugarInvisible 光标主题。小屏 KWin 的键盘配置与移动桌面共享，地球键在 zh_CN 和 en_US 之间切换。
- Sugar Control 0.1.4 移除估算功耗。PMIC 遥测数据页未读到有效功率，保留原生 MangoHud。没有部署自定义功耗服务。
- 游戏库封面补丁只处理已知 Steam 资源文件和函数签名。Steam 更新后不匹配时跳过。大比例网格效果未再次确认。
- 发布前仍需在备用设备上验证本次新卡全流程，复测冷启动、双屏切换、反向触控、休眠唤醒、手柄、截图保存、无线、音频、风扇和双系统切换。旧版安装卡只支持首装。

## R10 后的小屏触控开发

本地归档的 r10-offline 使用单指鼠标模拟。后续源码改由 KWin 的 org_kde_kwin_fake_input 协议传递触摸按下、移动、抬起和帧边界。只连接 armada-plasma-bottom，按副屏的实际逻辑尺寸换算坐标。每个接触序列固定初始方向，支持独立触点，单次滑动途中不会突然翻转。协议定义见 [KDE plasma-wayland-protocols](https://github.com/KDE/plasma-wayland-protocols/blob/master/src/protocols/fake-input.xml)。

R10 用户在设备端进入解压后的源码目录执行 `bash update-touch.sh`，仅重启小屏触控服务。执行 `bash update-touch.sh --rollback` 恢复首次保存的脚本。首次安装的新镜像会直接包含当前源码中的触控脚本。

实测首次接入后出现重复事件。网页单指收到两个触点，双指收到四个，单指滑动会放大到 500%。现在仅在副屏会话运行时对 CST3640 使用 EVIOCGRAB，阻断其他读取器的重复转发。测试页确认单指滑动前后均为 100%，双指缩放保留。停止服务或关闭文件描述符时自动解除独占。主屏 CST3548 不参与。尚需回归休眠、切换方向、不同应用和设备冷启动。

## Sugar Control 小屏折叠联动

在 armada 用户下执行 `bash update-fold.sh` 安装用户服务。它随 gamescope-session-plus@steam.service 启停，进入游戏模式后按 GPIO65 初始化。每 150 ms 读取 folded，连续三次相同才处理。展开开启、折叠关闭，手动切换保持至下次折叠状态变化或重新进入游戏模式。读取异常时保留当前状态。执行 `bash update-fold.sh --rollback` 停用联动，保留手动开关。旧版 0.1.4 可以直接操作相同的服务。执行 `bash update-fold-ui.sh` 可同步 0.1.5 界面说明，需要 sudo 并重启 Decky。

## Sugar Control 0.1.6 手柄灯光

手柄开关、4 档亮度、10 个原厂预设和 RGB 常亮编辑见 [RGB.md](RGB.md)。实际灯效取决于手柄固件。tests/plugin_rgb.py 校验报文字节、参数范围、设置保存、短写和设备断开。

## R11 安装卡

R11 使用实机相同的 Sugar Control 0.1.7、内核 7.2.6 #17 和三份模块。保留开机游戏模式及大屏独立 Plasma Mobile 会话，双屏采用各自的 2 倍缩放、简体中文、拼音和英文键盘、Breeze Dark、桌面布局。小屏含设置菜单补丁、透明指针、原生触摸桥和折叠联动。保持实机 Balanced 档的强冷曲线与 Performance 档的均衡曲线。Steam 及返回游戏共用 Steam 图标。

安装目标使用干净 R5b 基础系统预置的 Steam 客户端，不包含实机更新、游戏、登录资料、无线网络凭据或 SSH 密钥。灯光设置文件位于实机 root 私有目录，本次保留控制功能，不预设上次选色。安装后仍需按首次开机流程联网和登录 Steam。当前实机桌面与安装卡分开验证，成品未刷写 UFS。

## R11.1 识别现有分区并重装
保留 R11 内置系统载荷。启动入口仍为 /run/sugar1-r11/start。CHECK 显示当前识别模式，SETUP 只接受原厂 15 分区，REINSTALL 只接受实机匹配的 58 GiB Android 和三个 ArmadaOS 分区。核对 GPT 位置、大小、类型、名称和文件系统类型、标签、UUID。拒绝挂载、交换区和被其他块设备占用的目标。重装保留 GPT 与 Android，只覆盖 sda16–18。详见 INSTALL.md。

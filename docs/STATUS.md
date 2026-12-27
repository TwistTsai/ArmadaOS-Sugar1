# R10 实机基线与测试范围

- R8 由 SD 安装到 UFS，用户确认与 Android 共存。保留 OpenABL 启动方式与 Android 约 58 GiB 的 userdata。此数值来自安装器 8 GiB 下限加 50 GiB，并未测试 8 GiB 单独运行 Android。
- R9 将内置 Xbox 360 接口下、右、左、上修正为 304、305、307、308。F20 转 Guide，F17 转 KEY_RECORD。未单独核实游戏内截图落盘。外接 Xbox 手柄不匹配内置路径。
- R10 保留主 Gamescope 的 DSI-1 租赁。副屏使用独立 Plasma Mobile，CST3640 触摸经 XTest 转给 1240×1080 副 Xwayland。已实测点击、拖动、重新打开小屏、隐藏光标和拼音输入。没有原生多点手势。
- 仅 XFixes 隐藏仍可见箭头，增加透明 SugarInvisible 光标主题。小屏 KWin 的键盘配置与移动桌面共享，地球键在 zh_CN 和 en_US 之间切换。
- Sugar Control 0.1.4 移除估算功耗。PMIC 遥测数据页未读到有效功率，保留原生 MangoHud。没有部署自定义功耗服务。
- 游戏库封面补丁只处理已知 Steam 资源文件和函数签名。Steam 更新后不匹配时跳过。大比例网格效果未再次确认。
- 发布前仍需在备用设备上验证本次新卡全流程，复测冷启动、双屏切换、反向触控、休眠唤醒、手柄、截图保存、无线、音频、风扇和双系统切换。不要对已经在使用的双系统重复安装。

# Armada Sugar Control

ONEXSUGAR Sugar 1 的 Decky 插件，基于 [Armada Control](https://github.com/armada-os/armada/tree/76a057478fab9e9ee40ccb396ae4323c67c221a4/decky/armada-control) 独立维护，使用 GPL-2.0-or-later，保留原作者声明。项目由 ChatGPT 辅助完成。

使用 Node.js 22、npm 10、Python 3 和 GNU Make，运行 `make`。输出在 `out/`，包含前端、Python 后端、元数据、文件清单和 SHA-256。Sugar 1 硬件功能需要系统端 hardware_api 1。

系统仓库默认从同级的 `Armada-Sugar-Control` 读取插件。系统镜像保留 Decky 同步目录 `armada-control`，安装时完整替换原版。仅保留一份插件，避免重复注册。

## Sugar 1 设置

“硬件状态”页顶部提供充电上限和旁路供电。“机身温度”汇总 SoC 温度、电池温度和风扇转速。接电时显示 USB 输入功率。性能模式和风扇曲线保留在“配置文件”页。

“控制器”页的“陀螺仪”下方显示传感器加载状态。“震动”分组提供震动强度和跟随手柄震动。配套的 Sugar 1 驱动支持“仅使用机身线性马达”，开启跟随后可选。关闭跟随会同时取消仅机身模式。强度设为 0 时机身马达静音。

“设置 → 休眠模式”中的“原生”使用 s2idle，“模拟休眠”熄屏并尝试冻结应用，系统仍运行。“深度休眠”使用 deep，仅在 Sugar 1 内核同时提供 s2idle 和 deep 时显示。已有深睡设置会自动回显，模拟休眠优先于已保存的深睡偏好。

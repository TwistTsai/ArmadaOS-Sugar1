# Sugar 1 硬件适配源码

此目录保存以 Armada 提交 `76a057478fab9e9ee40ccb396ae4323c67c221a4` 为基础的硬件适配。用于审阅或移植到上游源码树。默认构建从上游 OCI 与本仓库的设备差异恢复适配系统，并通过仓库根目录的 [stage.sh](../stage.sh) 叠加实际部署配置和外置驱动。单独应用这里的文件不会生成安装卡。

## 在独立副本中应用

从本仓库根目录执行，目标目录为新建的同级目录。

```bash
set -e
git clone https://github.com/armada-os/armada.git ../armada-sugar1-base
target=../armada-sugar1-base
git -C "$target" checkout --detach "$(cat hardware/UPSTREAM)"
git -C "$target" apply --check "$PWD/hardware/integration.patch"
git -C "$target" apply "$PWD/hardware/integration.patch"
cp -a hardware/files/. "$target/"
(cd "$target" && bash tests/armada-control-settings-test.sh)
```

`integration.patch` 修改构建配置、内核补丁顺序、设备识别、早期固件清单和 Armada Control 等上游文件。新增文件保留上游相对路径。

| 位置 | 内容 |
| --- | --- |
| [设备树](files/packages/kernel/dts/sm8650-onexsugar-sugar1.dts) | 双 DSI、触控、电源、手柄、蓝牙、音频与传感器 |
| [内核补丁](files/packages/kernel/patches/) | 1319–1329，按上游补丁系列中的顺序应用 |
| [音频拓扑](files/audio_topology/sugar1/) | 双 AW88399 的 M4 源文件 |
| [ALSA UCM](files/system_files/usr/share/alsa/ucm2/) | Sugar 1 声卡配置 |
| [设备配置](files/system_files/usr/lib/armada/devices/onexsugar-sugar1.conf) | DSI-2 大屏、DSI-1 小屏及触摸名称绑定 |

GPIO65 是折叠霍尔，低电平表示折叠。GPIO66 是手柄翻转霍尔。上游集成差异保留 PMIC 的 `sugar1:rgb` 配置。实机 Sugar Control 使用 [USB HID 接口 2](../docs/RGB.md) 控制摇杆灯环。

自行构建硬件系统还需准备匹配的 SM8650 ADSP、GPU、WCN7850 蓝牙固件、AW88399 音频参数及 AW86927 触觉资源。默认镜像构建由 upstream/ 提供匹配的设备差异和固件，未包含整包原厂 OTA。

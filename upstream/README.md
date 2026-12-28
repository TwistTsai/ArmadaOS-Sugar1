# ArmadaOS 上游输入

`make image` 使用官方 arm64 OCI 的文件内容，版本固定到 [76a0574](https://github.com/armada-os/armada/tree/76a057478fab9e9ee40ccb396ae4323c67c221a4)。fetch.py 对 manifest、config 和各层按内容寻址校验。compose.py 仅读取 tar 普通文件，目标路径和链接来自仓库的部署清单。上游标签移动不影响这个选择，原摘要需要在 GHCR 或本地缓存中可用。

## 设备差异

首次制作清单时，分别计算原版 OCI 普通文件和 Sugar 1 基线部署树的 SHA-256。同一摘要在 OCI 出现过就从上游取内容，其余内容按下表分类并去重。原整盘的 MBR、KERNEL、启动标记和两份分区 initramfs 在构建时重新生成。R11 的文件变更由根目录 stage.sh 应用，R11.1 的安装逻辑在 installer/ 中。

| 文件 | 内容 |
| --- | --- |
| linux.delta | 适配内核 Image |
| modules.delta | 匹配的内核模块、索引及设备树 |
| firmware.delta | Sugar 1 对应的固件差异 |
| initramfs.delta | 内核配套的初始内存盘，由 initrd.sh 追加 initrd/ 配置 |
| ostree.delta | OSTree 目录、提交、部署及文件系统元数据 |
| platform.delta | 设备配置、启动文件及基线脚本等剩余差异 |
| modules/*.ko.gz | 外置手柄和触摸驱动，源码在 drivers/ |

上述文件含预编译产物。硬件源码与集成补丁见 [hardware/](../hardware/README.md)。原厂 OTA、R5b 整盘和安装卡成品均不参与默认构建。

## 清单格式

layout.json.gz 解压后为三元素 JSON 数组。第一项按相对路径记录部署树。目录记录为 `["d", mode]`，普通文件为 `["f", mode, sha256, size]`，硬链接为 `["h", target]`，符号链接为 `["s", target]`。第二项记录扩展属性，构建时恢复 user 命名空间。第三项给出各差异文件内的摘要顺序。每个 .delta 是一个 zstd 流，按该顺序拼接普通文件内容，每个对象的长度取自第一项。compose.py 在写入前逐项校验。ownership.json.gz、modes.json 供 fakeroot 恢复属主和特殊权限。

在工作目录中查看还原后的部署树可单独执行 `bash upstream/prepare.sh`，目标为 `.work/native-inputs/base/r5b-full/`。再次构建前执行 `make clean`，下载缓存位于 .cache。

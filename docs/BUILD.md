# 从固定基础系统构建 0.1

## 主机和输入

0.1 对应 R11.1 安装器。既有安装卡文件名中的 `r11.1` 在本版新构建时改为 `0.1`。保留原 `/run/sugar1-r11/start` 入口、R10 私有输入包名和 R8 启动标识。

使用 x86_64 Linux、支持硬链接和扩展属性的本地文件系统、普通用户及可用的用户和挂载命名空间。需要 GNU Make、Bash、Python 3.11+、GNU tar、coreutils、findutils、util-linux、cpio、e2fsprogs、zstd。预留至少 120 GiB。构建过程不需要连接设备。安装卡与内置系统使用不同的根分区 UUID。

本地开发机的 inputs 已就绪。迁移到另一台主机时，在全新仓库根目录放入来自维护者的私有构建包及其同名校验文件后执行

```bash
sha256sum -c sugar1-r10-inputs.tar.zst.sha256
test ! -e inputs
tar --zstd --xattrs --acls --no-same-owner -xf sugar1-r10-inputs.tar.zst
make image
cd out
sha256sum -c armada-sugar1-0.1-ufs58-installer.img.sha256
```

维护者可执行 `make export-inputs` 生成私有输入包。包内保留以下结构。

| 位置 | 用途 |
| --- | --- |
| inputs/base.img | R5b 完整 SD 镜像，复用 MBR 和第三分区 |
| inputs/base | OSTREE_COMMIT、OSTREE_BOOTSUM、oci-ownership.json、r5b-full 下的 p1-root、p2-root、p3-root 和 special-modes.json |
| inputs/modules | 经实机测试的三份 7.2.6 模块，指纹见 base.sha256 |
| inputs/tools | btrfs-root、fakeroot-root、deb-mtools/root、zstd-root |

## 构建流程

1. make image 先跑离线测试与基础镜像校验。build.sh 复制基础树，stage.sh 应用白名单配置。不会复制真实用户目录、联网记录、账号和存档。
2. 使用 fakeroot 恢复所有权和特殊权限，生成 Btrfs 并执行只读检查。重新生成内置 FAT16、ext4、SD FAT32 和 SD 启动镜像，验证两轮启动文件同步一致。
3. 将安装工具和清单附加到 SD initramfs。第四分区包含三个独立的 zstd 压缩文件系统。脚本校验启动参数、分区边界、关键文件回读、压缩与解压数据的 SHA-256。
4. 通过后在 out 生成 IMG、校验值和验证日志。重复构建前先将上一份成品移出 out，执行 `make clean && make image`。clean 只删除 .work。各次构建的时间戳、文件系统元数据和镜像哈希可以不同。

## 开发驱动

以与 #17 完全匹配的已编译内核树为 KDIR，需要生成过 Module.symvers。运行 `KDIR=/path/to/linux-7.2.6 CROSS_COMPILE=aarch64-linux-gnu- make drivers`，产物在 .work/modules。交叉工具链必须已加入 PATH。出厂构建默认使用已实测模块。驱动变更经实机验证后再替换 inputs/modules 中的对应文件，将 xpad.ko 命名为 sugar1-xpad.ko，并更新 base.sha256 和私有包。更换内核还需同步启动文件、模块 ABI 与版本检查。

## GitHub

只发布此仓库的受控文件。inputs、out、.work 和原始日志均留在本地。工作流仅测试源码和插件，不依赖私有输入。发布前核对 git ls-files 和 git diff --cached，禁止把私有输入包作为源码附件。

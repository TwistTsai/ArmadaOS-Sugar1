# 从 ArmadaOS 构建 Sugar 1 0.1

## 主机准备

使用 Ubuntu 24.04 x86_64 或对应的 WSL2 发行版。仓库放在支持硬链接和用户扩展属性的 Linux 文件系统中，例如 `~/src`。预留 120 GiB 和至少 100 万个空闲 inode。构建使用普通用户，要求 `unshare -Urm true` 成功。建议至少 8 GiB 内存。

首次配置主机时安装基础工具。

```bash
sudo apt-get update
sudo apt-get install -y git make ca-certificates curl python3 cpio e2fsprogs util-linux gzip tar coreutils findutils
```

## 一键构建

```bash
git clone https://github.com/TwistTsai/ArmadaOS-Sugar1.git
cd ArmadaOS-Sugar1
make image
(cd out && sha256sum -c armada-sugar1-0.1-ufs58-installer.img.sha256)
```

使用 main 分支。最初的 v0.1 标签保留发布时的构建流程。无需连接实机。镜像生成在 `out/armada-sugar1-0.1-ufs58-installer.img`，构建过程只操作普通文件。

## 构建流程

1. 执行离线测试并检查部署清单、设备差异和模块指纹。用主机的 APT 索引下载 btrfs-progs、fakeroot、mtools、dosfstools、zstd 和依赖，通过 dpkg-deb 解到工作目录。
2. 从 `ghcr.io/armada-os/armada` 读取 arm64 OCI 清单，摘要为 `sha256:8bc1083e7a46f79049c8780e84ba35dabed301e45deae6b52a11823b84e5291d`。核对架构和 [上游提交](../hardware/UPSTREAM)，校验每一层。首次下载约 5 GiB。可用 `ARMADA_OCI=/path/to/oci make image` 指定含 blobs/sha256 的缓存。
3. 按 [部署清单](../upstream/) 从原版 OCI 匹配文件内容，应用 Sugar 1 差异，恢复 OSTree 对象、硬链接、用户扩展属性、权限和归属。启动配置沿用 selinux=0。重新生成早期启动配置、SD 根文件系统和 MBR。
4. 将 R11 双屏服务、Sugar Control、设备驱动和系统配置叠加到内置系统。重建独立 UUID 的 Btrfs、FAT 和 ext4 文件系统。生成 R11.1 双系统安装器与压缩载荷。
5. 核对启动参数、启动文件同步结果、分区边界、Btrfs 文件回读、三个压缩载荷及解压后内容。校验成功才发布到 out。时间戳和文件系统元数据可导致不同构建的镜像哈希不同。

## 缓存和重建

下载中断时，运行 `make clean && make image`。clean 会删除 .work，保留 .cache 下的 OCI 层和 APT 包，也保留 out。已有成品时先将它和校验文件移出 out。只检查代码和部署清单可运行 `make check`。保留的 `make legacy-image` 专供已有完整旧 inputs 的开发环境。

## 更换设备组件

默认使用已适配的 Linux 7.2.6 #17、配套设备树和驱动二进制。上游源码补丁见 [硬件适配](../hardware/README.md)。修改内核或设备树后需要同步更新部署清单和匹配的设备差异。修改插件后先执行 `make plugin`，再构建镜像。

要重编外置驱动，请准备生成过 Module.symvers 的匹配内核树和交叉工具链，执行 `KDIR=/path/to/linux-7.2.6 CROSS_COMPILE=aarch64-linux-gnu- make drivers`。产物在 .work/modules。实机验证通过后，用 gzip -n 更新 upstream/modules 下对应文件，xpad.ko 对应 sugar1-xpad.ko.gz，同步更新 base.sha256 和 upstream/SHA256SUMS。

# Sugar 1 本地构建

两种镜像都生成在仓库根目录的 `out/`。脚本用普通用户运行。请使用支持硬链接、扩展属性和稀疏文件的 Linux 文件系统。在 WSL2 中使用 Linux 主目录，避免把工作目录放在 /mnt/c。整机构建建议预留 120 GiB 可用空间，包括 Podman 存储。不要同时在同一目录制作两张卡。

## 从仓库源码构建

建议使用原生 ARM64 Ubuntu 26.04，Node.js 22、npm 10、Python 3.12 或更高版本、rootless Podman 和支持 `mkfs.btrfs --rootdir --compress` 的 btrfs-progs 6.17 或更高版本。以下命令假设已安装 Node.js 和 npm。此路径尚待在原生 ARM64 主机上完整验证。

```bash
sudo apt-get update
sudo apt-get install -y git make ca-certificates curl openssl python3 podman uidmap ostree \
  zstd tar gzip cpio e2fsprogs util-linux coreutils findutils udev \
  btrfs-progs device-tree-compiler fakeroot dosfstools mtools
node -v
npm -v
unshare -Urm true
podman unshare id
mkfs.btrfs --help 2>&1 | grep -- --compress
git clone https://github.com/TwistTsai/ArmadaOS-Sugar1.git
cd ArmadaOS-Sugar1
./build-local.sh installer
make clean
./build-local.sh sd
```

在组装前按提示为本机 armada 账户设置密码，输入时终端不显示字符。上游用户脚本已去掉固定口令。可单独执行一种构建。两次之间运行 `make clean` 清除临时工作树与驱动副本，保留 out 和 .cache。再次生成同名文件前移走旧镜像和对应的 .sha256 文件。需要已配置 /etc/subuid 和 /etc/subgid，用户命名空间可用。

- `make components` 生成插件和运行时包。插件源码默认取自根目录的 Armada-Sugar-Control-862d942a，可用 SUGAR_CONTROL 指向独立工作副本。
- `make source-check` 在 .work/src 组装 ArmadaOS 工程，替换插件并运行上游商店及模拟器插件的检查。
- `make kernel` 在 ARM64 Fedora 45 容器中编译内核、设备树和配套驱动。
- `make source-system` 按 [组件哈希](components.lock) 解析 Armada 组件，生成 ARM64 系统。bootc 在目标容器中执行检查，宿主机 systemd-hwdb 负责生成设备数据库。
- `make image` 和 `make source-sd` 分别对应安装卡和直启卡。

源码路径使用仓库内的 ArmadaOS、适配工程、Linux 7.4 源码分卷和插件，联网获取 ARM64 Fedora、RPM、Armada 组件、npm 依赖和 Decky Loader。仓库中的 Fedora 构建配方、bootc、OpenABL、dtbloader 和 Decky 源码用于追溯。系统组装使用发行方的基础镜像和组件，未从零重编全部上游软件包。修改 packages 内的组件后应重建对应包并核对哈希，避免混用旧容器。

默认基础镜像为 `quay.io/fedora/fedora-bootc:45` 的 ARM64 版本，该标签会更新。可指定 `FEDORA_BOOTC` 使用本地已保存的 ARM64 镜像。原构建使用 Fedora 45.20261229.0，OSTree 提交为 `84059a984eef6897d2fce2fe32838d572aaed619435d59c3f1d28a33a4d2d78a`。基础镜像未记录对应的构建配方 Git 提交，Fedora-bootc-45-7a4e8dda 是该镜像生成时间之前的参考快照。bootc RPM 版本为 1.17.1-1.fc45。版本记录见 [INPUTS](INPUTS)。新构建的包版本、时间戳和镜像哈希可能变化。

## 从已有本地输入重新组装

此路径面向持有 c8e8a363 归档的 Ubuntu 24.04 x86_64 或 WSL2 用户。归档模式保留原系统的账户设置。归档内含已构建的 ARM64 系统、插件、内核、模块及 x86_64 组装工具。GitHub 仓库不含该归档或 OCI 镜像。无需 ARM64 模拟器或 Fedora AMD64 容器。

```bash
sudo apt-get update
sudo apt-get install -y make python3 podman uidmap skopeo ostree udev zstd \
  tar gzip cpio e2fsprogs util-linux coreutils findutils
cd ~/codexworks/ArmadaOS-Sugar1
inputs="$HOME/codexworks/sugar1-inputs/c8e8a363"
./build-local.sh installer "$inputs"
make clean
./build-local.sh sd "$inputs"
```

脚本校验本次使用的 ARM64 系统层和组装包，再生成 OSTree 部署。更改插件、驱动或内核后应走源码路径。归档模式仅重新组装已有编译产物。

## 校验与启动

```bash
(cd out && sha256sum -c armada-sugar1-0.1.1-installer.img.sha256)
(cd out && sha256sum -c armada-sugar1-0.1.1-sd.img.sha256)
```

只执行已构建镜像对应的校验。用整盘写入方式刷到 microSD。安装卡启动 Plasma 和安装向导，先执行 CHECK。直启卡包含 Steam、系统和插件，直接进入游戏模式，未集成写入内置分区的向导。写卡前备份卡中数据，具体步骤见[主页](../README.md#使用)。

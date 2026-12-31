# Sugar 1 本地构建

两种镜像都生成在仓库根目录的 `out/`。脚本用普通用户运行。请使用支持硬链接、扩展属性和稀疏文件的 Linux 文件系统。在 WSL2 中使用 Linux 主目录，避免把工作目录放在 /mnt/c。整机构建建议预留 120 GiB 可用空间，包括 Podman 存储。不要同时在同一目录制作两张卡。

## 安装依赖

首选 Ubuntu 24.04 x86_64 或 WSL2。安装 Git、Podman、QEMU 用户态模拟、Python 3.12、Node.js、npm 和本机镜像工具。Node 低于 22 时，主脚本把 Node 22 和 npm 10 安装到本项目的 .cache/node，不替换系统版本。直接使用 Makefile 做插件开发时请先准备 Node 22+。

```bash
sudo apt-get update
sudo apt-get install -y git make ca-certificates curl openssl python3 podman uidmap ostree \
  zstd tar gzip cpio e2fsprogs util-linux coreutils findutils udev nodejs npm \
  qemu-user-static binfmt-support slirp4netns fuse-overlayfs
sudo update-binfmts --enable qemu-aarch64
grep '^flags:' /proc/sys/fs/binfmt_misc/qemu-aarch64
unshare -Urm true
podman unshare id
```

要求 binfmt 的 flags 含 F，普通用户具备 /etc/subuid 和 /etc/subgid 的映射。Podman 的用户命名空间内应显示 UID 0。WSL2 应启用 systemd。发行版若限制非特权用户命名空间，请先按本机管理策略配置。不要用 sudo 运行构建脚本。

原生 ARM64 主机使用 Ubuntu 26.04、Python 3.12+、Node.js 22+、Podman 及 btrfs-progs 6.17+。将上面的 QEMU 和 binfmt 软件包换成 `btrfs-progs device-tree-compiler fakeroot dosfstools mtools`，跳过 binfmt 两行，并检查 `mkfs.btrfs --help 2>&1 | grep -- --compress`。此环境仍待完整实测。

## 从仓库源码构建

```bash
git clone --depth=1 https://github.com/TwistTsai/ArmadaOS-Sugar1.git
cd ArmadaOS-Sugar1
./build-local.sh both
(cd out && sha256sum -c armada-sugar1-0.1.1-{installer,sd}.img.sha256)
```

- `both` 编译一次，先制作安装卡，再释放临时分区并制作直启卡。可改用 `installer` 或 `sd` 单独生成。
- 首次提示设置镜像内 armada 账户密码，输入时不回显。脚本仅临时保存散列，结束时删除。自动化构建可用 `SUGAR_PASSWORD_HASH_FILE` 指向仓库外一个权限为 0600 的绝对路径，内容为 `openssl passwd -6` 生成的单行散列。避免上传该文件、工作目录和个人镜像。
- x86_64 主机用 Debian 工具容器交叉编译 ARM64 Linux 和驱动，原生运行 DNF5，QEMU 执行目标系统程序。内核源码从仓库分卷合并并校验。设备工具通过 Ubuntu 签名索引及固定哈希获取。原生 ARM64 主机直接使用 ARM64 工具链。
- 同名成品存在时先移出 out。`make clean-image` 只清除分区组装现场，`make clean` 还会清除 .work 和 modules，保留 out 及 .cache。完整系统编译已完成时可用 `make assemble-installer` 或 `make assemble-sd` 复用内核和系统层，两次组装之间运行 `make clean-image`。
- `make source-packages` 下载并校验 [37 个上游组件容器](containers.lock)。另一个组件是本地编译的内核。组件源码哈希见 [components.lock](components.lock)。

- `make components` 生成插件和运行时包。插件源码默认取自根目录的 Armada-Sugar-Control-862d942a，可用 SUGAR_CONTROL 指向独立工作副本。
- `make source-check` 在 .work/src 组装 ArmadaOS 工程，替换插件并运行上游商店及模拟器插件的检查，校验 38 个组件的源码哈希和三个插件包。
- `make kernel` 选择宿主架构对应的容器编译内核、设备树和配套驱动。
- `make source-system` 按 [组件哈希](components.lock) 解析 Armada 组件，生成 ARM64 系统。bootc 在目标容器中执行检查，旧版 QEMU 缺少 openat2 时会显式报告 lint 未完成，宿主机 systemd-hwdb 负责生成设备数据库。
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

## 已验证的构建范围

在 Ubuntu 24.04 x86_64（WSL2）上，从公开仓库克隆 `630fd8d` 后分阶段执行源码构建和两种镜像的组装。使用 Fedora bootc ARM64 45.20261230.0、公开软件源和本机缓存的已校验组件，交叉编译 Linux 7.4 与设备模块。基础系统包含 1,355 个 aarch64 RPM 和 254 个 noarch RPM。

安装镜像和 SD 直启镜像均通过 SHA-256、分区校验、启动文件路径检查和 Btrfs 文件回读（各 155 个文件）。该环境的 QEMU 缺少 openat2，`bootc container lint` 未完成。此次构建未验证真机启动、写入内置存储或原生 ARM64 主机构建。主页硬件测试记录来自此前的实机测试。

# Sugar 1 本地构建

两种镜像都生成在仓库根目录的 `out/`。脚本用普通用户运行。请使用支持硬链接、扩展属性和稀疏文件的 Linux 文件系统。在 WSL2 中使用 Linux 主目录，避免把工作目录放在 /mnt/c。整机构建建议预留 120 GiB 可用空间，包括 Podman 存储。不要同时在同一目录制作两张卡。

## 安装依赖

首选 Ubuntu 24.04 x86_64 或 WSL2。安装 Git、Podman、QEMU 用户态模拟、Python 3.12、Node.js、npm 和本机镜像工具。主脚本使用 Node 22.24.0 和 npm 12.2.3。主机版本不匹配时，脚本通过 npm 和[锁文件](node/package-lock.json)自动安装到本项目的 .cache/node，不替换系统版本。直接使用 Makefile 做插件开发时请先准备 Node 22+。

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

### Arch Linux x86_64

Arch Linux 和 CachyOS 均使用本机镜像工具。先准备上述基础构建环境，确认 Python 版本至少为 3.12、Podman 用户映射正常且 QEMU 的 binfmt 标志包含 F。克隆仓库后，在仓库根目录执行以下命令。

```bash
sudo pacman -S --needed dtc fakeroot btrfs-progs mtools dosfstools e2fsprogs zstd
command -v dtc fdtoverlay fakeroot
mkfs.btrfs --help 2>&1 | grep -- --compress
bash upstream/tools.sh "$PWD/.work/tools"
```

`dtc` 包同时提供 `fdtoverlay`。构建直接调用系统 `fakeroot`， 无需创建 `fakeroot-sysv` 软链接或设置 `VERSION_ID`。需 btrfs-progs 6.17+。CachyOS 已通过系统编译和 OSTree 校验，完整镜像组装仍待复验。

## 从仓库源码构建

```bash
git clone --depth=1 https://github.com/TwistTsai/ArmadaOS-Sugar1.git
cd ArmadaOS-Sugar1
./build-local.sh both
(cd out && sha256sum -c armada-sugar1-0.1.1-{installer,sd}.img.sha256)
```

- `both` 编译一次，先制作安装卡，再释放临时分区并制作直启卡。可改用 `installer` 或 `sd` 单独生成。
- 首次提示设置镜像内 armada 账户密码，输入时不回显。脚本仅临时保存散列，结束时删除。自动化构建可用 `SUGAR_PASSWORD_HASH_FILE` 指向仓库外一个权限为 0600 的绝对路径，内容为 `openssl passwd -6` 生成的单行散列。避免上传该文件、工作目录和个人镜像。
- x86_64 主机用 Debian 工具容器交叉编译 ARM64 Linux 和驱动，原生运行 DNF5，QEMU 执行目标系统程序。内核源码从仓库分卷合并并校验。Ubuntu 24.04 x86_64 的设备工具通过 Ubuntu 签名索引及固定哈希获取。原生 ARM64 主机直接使用 ARM64 工具链。
- 同名成品存在时先移出 out。`make clean-image` 只清除分区组装现场，`make clean` 还会清除 .work 和 modules，保留 out 及 .cache。完整系统编译已完成时可用 `make assemble-installer` 或 `make assemble-sd` 复用内核和系统层，两次组装之间运行 `make clean-image`。
- `make source-packages` 按摘要下载并校验 ARM64 Fedora bootc 和 [37 个上游组件容器](containers.lock)。另一个组件是本地编译的内核。组件源码哈希见 [components.lock](components.lock)。

- `make components` 生成插件和运行时包。插件源码默认取自根目录的 Armada-Sugar-Control-862d942a，可用 SUGAR_CONTROL 指向独立工作副本。
- `make source-check` 在 .work/src 组装 ArmadaOS 工程，替换插件并运行上游商店及模拟器插件的检查，校验 38 个组件的源码哈希和三个插件包。
- `make kernel` 选择宿主架构对应的容器编译内核、设备树和配套驱动。
- `make source-system` 按 [组件哈希](components.lock) 解析 Armada 组件，生成 ARM64 系统。bootc 在目标容器中执行检查，旧版 QEMU 缺少 openat2 时会显式报告 lint 未完成，宿主机 systemd-hwdb 负责生成设备数据库。
- `make image` 和 `make source-sd` 分别对应安装卡和直启卡。

源码路径使用仓库内的 ArmadaOS、适配工程、Linux 7.4 源码分卷和插件，联网获取 ARM64 Fedora、RPM、Armada 组件、npm 依赖和 Decky Loader。仓库中的 Fedora 构建配方、bootc、OpenABL、dtbloader 和 Decky 源码用于追溯。系统组装使用发行方的基础镜像和组件，未从零重编全部上游软件包。修改 packages 内的组件后应重建对应包并核对哈希，避免混用旧容器。

### 自动获取与版本校验

运行 `./build-local.sh` 默认生成两种镜像，与 `./build-local.sh both` 等效。请先安装上方的主机依赖。无需手动寻找历史镜像、下载组件或导入容器。脚本按阶段获取依赖，首次构建全程需要网络。

| 构建输入 | 获取方式 |
|---|---|
| Fedora bootc 45.20261230.0 ARM64 | 从 registry.fedoraproject.org 按[清单摘要](fedora.lock)获取。对应上一次源码构建成功的版本。基础镜像配方目录是参考快照。 |
| ArmadaOS c8e8a363 | 组件按 [GHCR 摘要](containers.lock) 下载并用于构建。内核和设备模块本地编译。 |
| x86_64 交叉工具链 | [Debian 基础镜像](CrossContainerfile)按摘要选取。[225 个安装包](cross-downloads.lock)优先从 Debian 镜像下载，缺失时查找 20261231T010000Z 快照。校验 SHA-256 后断网安装，复核[工具链包版本](cross-deb.lock)。 |
| Ubuntu 24.04 x86_64 组装工具 | [11 个安装包](noble.lock)按 SHA-256 校验，解包到 .work/tools。 |
| Fedora 与第三方 RPM | 仅锁定[移植所需的版本](system-rpm.lock)和[对应的 Fedora 基础版本](base-extra.lock)。其他依赖由 DNF 选择兼容版本。 |
| 插件与运行时 | npm ci 使用各工程的锁文件。Decky Loader 3.3.1 和 4.0.0、Winetricks、Flathub 配置按 SHA-256 校验。 |

当前主机的 Podman、npm 和仓库内 .cache 会复用下载。若下载中断，修复网络后重跑原命令。若已经开始分区组装，请按上面的清理说明处理。版本不符时先查看日志差异，脚本不会切换到新版本继续出图。上游删除历史包且本地无缓存时，构建会停止。镜像创建时间、账户密码和文件系统标识会变化，校验针对本次生成的文件。

[成品清单](system-rpm.lock)中 65 个包固定版本，包括 Armada 定制组件、设备固件、ALSA UCM 和与 KWin 匹配的 Plasma 组件。另有 13 个必需包用 `*` 标记，只检查包名和架构。构建基础系统时刷新 Terra 仓库，安装最新版 `terra-release` 和 `terra-gpg-keys`。中间清单允许先安装与定制包配套的 Fedora 版本，再由 Armada 组件替换。

组装前检查所有 RPM 的架构，接受 `aarch64` 和 `noarch`，排除 RPM 公钥记录。普通依赖的版本或数量变化可通过校验。每次构建的实际包名、版本和架构保存在 `.work/system-rpm.txt`，运行 `make clean` 前可复制到工作目录外留档。

开发时可显式设置 `FEDORA_BOOTC` 覆盖基础镜像，最终 RPM 检查仍生效。原生 ARM64 主机的内核工具镜像单独按摘要选取，容器内工具使用 Fedora 软件源，未按 x86_64 交叉工具链清单锁定。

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

在 Ubuntu 24.04 x86_64（WSL2）上，用新的本地克隆目录和本次构建脚本运行 `./build-local.sh`，一次生成两种镜像。使用 Fedora bootc ARM64 45.20261230.0，交叉编译 Linux 7.4 与设备模块。最终系统的 1,640 个 RPM 与上次成功构建的包名、版本和架构一致。

测试使用了本机 Podman 和 npm 缓存，未在另一台空缓存主机上全量下载。另行匿名校验了 40 个容器清单，并用独立空存储验证按摘要拉取一个 Armada 组件。

安装镜像和 SD 直启镜像均通过 SHA-256、分区校验、启动文件路径检查和 Btrfs 文件回读（各 155 个文件）。该环境的 QEMU 缺少 openat2，`bootc container lint` 未完成。此次构建未验证真机启动、写入内置存储或原生 ARM64 主机构建。主页硬件测试记录来自此前的实机测试。

### 2026-12-31 更新后的安装卡

在上述 x86_64 环境运行 `./build-local.sh installer`，重新编译内核、设备模块和插件，核对 38 个组件哈希、3 个插件包和 1,640 个 RPM 版本。安装卡通过 SHA-256、分区载荷校验和 166 项 Btrfs 回读。此轮只生成安装卡，早期 SD 直启卡没有本轮新改动。要制作含当前适配的直启卡，请从当前检出运行 `./build-local.sh sd` 或 `./build-local.sh both`。

本轮仍有 QEMU 下 bootc lint 未完成的限制。最新安装卡的全新安装与重装、最新直启卡的启动均待实机回归。详细结果见[移植成果与开发记录](../docs/SUGAR1-DEVELOPMENT.md)。

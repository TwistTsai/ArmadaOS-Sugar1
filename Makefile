.DEFAULT_GOAL := image
SHELL := /bin/bash
export SUGAR_CONTROL := $(abspath $(or $(SUGAR_CONTROL),Armada-Sugar-Control-862d942a))
export PYTHONOPTIMIZE :=
.PHONY: image source-sd local-image plugin components runtime source-tree source-check kernel source-system clean
image: source-system
	bash source/image.sh
source-sd: source-system
	SUGAR_SD_ONLY=1 bash source/image.sh
.PHONY: local-sd
local-sd:
	SUGAR_SD_ONLY=1 bash source/reassemble.sh
local-image:
	bash source/reassemble.sh
plugin:
	$(MAKE) -C "$(SUGAR_CONTROL)" build
	mkdir -p .work
	python3 source/plugin.py
components: plugin runtime
runtime:
	python3 source/bundle.py runtime
source-tree: plugin
	python3 source/prepare.py
source-check: source-tree
	bash source/check.sh
	python3 source/rootfs.py --check
HOST_ARCH := $(shell uname -m)
.PHONY: builder source-base assemble-installer assemble-sd
ifeq ($(HOST_ARCH),x86_64)
BUILDER := localhost/sugar1-cross:45
BUILDER_ARCH := amd64
CONTAINERFILE := source/CrossContainerfile
CROSS := aarch64-linux-gnu-
BUILD_NETWORK := none
BUILD_FLAGS := -v "$(CURDIR)/.cache/cross-debs:/debs:ro"
.PHONY: cross-debs
cross-debs:
	python3 source/debs.py cross-downloads
builder: cross-debs
source-base: source-tree builder
	podman unshare bash source/base.sh
else ifeq ($(HOST_ARCH),aarch64)
BUILDER := localhost/sugar1-kbuild-arm64:45
BUILDER_ARCH := arm64
BUILD_NETWORK := host
CONTAINERFILE := source/KernelContainerfile
source-base: source-tree
else
$(error Supported build hosts are x86_64 and aarch64)
endif
builder:
	podman build --network $(BUILD_NETWORK) $(BUILD_FLAGS) --layers --arch $(BUILDER_ARCH) -f $(CONTAINERFILE) -t $(BUILDER) source
kernel: source-tree builder
	podman run --rm --network none --arch $(BUILDER_ARCH) -e CROSS_COMPILE=$(CROSS) -v "$(CURDIR):/project" -w /project $(BUILDER) bash source/kernel.sh
.PHONY: source-packages
source-packages:
	python3 source/packages.py
source-system: source-packages kernel source-base source-check
	bash upstream/tools.sh "$(CURDIR)/.work/tools"
	bash source/system.sh
assemble-installer:
	bash source/image.sh
assemble-sd:
	SUGAR_SD_ONLY=1 bash source/image.sh
.PHONY: clean-image
clean-image:
	@test ! -L .work
	@for dir in .work/native-inputs .work/work; do if test -d "$$dir"; then podman unshare find "$$dir" -xdev -depth -delete; fi; done
clean:
	@test ! -L .work
	@if test -d .work; then podman unshare find .work -xdev -depth -delete; fi
	@if test -d modules; then find modules -depth -delete; fi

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
kernel: source-tree
	podman build --arch arm64 -f source/KernelContainerfile -t localhost/sugar1-kbuild-arm64:45 source
	podman run --rm --arch arm64 -v "$(CURDIR):/project" -w /project localhost/sugar1-kbuild-arm64:45 bash source/kernel.sh
source-system: kernel source-check
	bash upstream/tools.sh "$(CURDIR)/.work/tools"
	bash source/system.sh
clean:
	@test ! -L .work
	@if test -d .work; then podman unshare find .work -xdev -depth -delete; fi
	@if test -d modules; then find modules -depth -delete; fi

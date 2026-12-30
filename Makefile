.DEFAULT_GOAL := image
SHELL := /bin/bash
.PHONY: image plugin drivers clean fetch preflight
export PYTHONOPTIMIZE :=
fetch:
	cd sugar1 && python3 upstream/fetch.py
preflight:
	cd sugar1 && bash upstream/prepare.sh --check
	for tool in node npm $(CROSS_COMPILE)gcc tar; do command -v "$$tool" || exit 1; done
plugin drivers: | preflight
image: plugin drivers
	cd sugar1 && bash upstream/prepare.sh && bash release.sh
	$(MAKE) clean
plugin:
	cd decky/armada-control && npm ci --prefer-offline --no-audit --no-fund && npm run build
CROSS_COMPILE ?= aarch64-linux-gnu-
drivers:
	mkdir -p sugar1/.work/kbuild sugar1/.work/drivers sugar1/modules
	tar xzf sugar1/upstream/linux-7.2.6-headers.tar.gz -C sugar1/.work/kbuild
	cp sugar1/drivers/{Makefile,*.c} sugar1/.work/drivers/
	$(MAKE) -C sugar1/.work/kbuild M="$(CURDIR)/sugar1/.work/drivers" ARCH=arm64 CROSS_COMPILE=$(CROSS_COMPILE) $(if $(filter 13,$(shell $(CROSS_COMPILE)gcc -dumpversion)),CONFIG_CC_HAS_MIN_FUNCTION_ALIGNMENT=) modules
	cd sugar1 && cp .work/drivers/{hid-oxp,sugar1_touch}.ko modules/ && cp .work/drivers/xpad.ko modules/sugar1-xpad.ko
clean:
	@test ! -L sugar1/.work
	@if test -d sugar1/.work; then find sugar1/.work -type d ! -writable -exec chmod u+rwx {} +; fi
	rm -rf -- sugar1/.work sugar1/modules decky/armada-control/node_modules decky/armada-control/dist

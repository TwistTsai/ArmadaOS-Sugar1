SHELL := /bin/bash
.PHONY: legacy-image check image plugin drivers clean export-inputs
check:
	bash check.sh
plugin:
	cd plugin && npm ci && npm run build
drivers:
	bash drivers.sh
image: check
	bash upstream/prepare.sh
	INPUTS="$(CURDIR)/.work/native-inputs" bash release.sh
legacy-image: check
	bash release.sh
clean:
	@test ! -L .work
	if test -d .work; then find .work -type d ! -writable -exec chmod u+rwx {} +; fi
	rm -rf -- .work
export-inputs:
	bash export-inputs.sh

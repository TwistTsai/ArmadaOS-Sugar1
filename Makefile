SHELL := /bin/bash
.PHONY: check image plugin drivers clean export-inputs
check:
	bash check.sh
plugin:
	cd plugin && npm ci && npm run build
drivers:
	bash drivers.sh
image: check
	bash release.sh
clean:
	@test ! -L .work
	if test -d .work; then find .work -type d ! -writable -exec chmod u+rwx {} +; fi
	rm -rf -- .work
export-inputs:
	bash export-inputs.sh

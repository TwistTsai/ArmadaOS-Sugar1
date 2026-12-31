.PHONY: build
build:
	npm ci --prefer-offline --no-audit --no-fund
	node_modules/.bin/tsc --noEmit
	npm run build
	python3 bundle.py
	cd out && sha256sum -c armada-sugar-control-$$(node -p "require('../package.json').version").tar.gz.sha256

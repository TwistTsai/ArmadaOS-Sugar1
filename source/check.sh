#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.work/src"
cmp decky/armada-control/dist/index.js ../control/dist/index.js
cmp decky/armada-control/main.py ../control/main.py
for plugin in armada-store armada-emulation; do
    (cd "decky/$plugin" && npm ci --prefer-offline --no-audit --no-fund && npm test && npm run build)
done

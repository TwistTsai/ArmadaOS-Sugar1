set -euo pipefail
cd "$(dirname "$0")"
cat base.inc installer.inc >install.py
for f in tree/usr/lib/sugar1-installer/{init,start,desktop};do bash -n "$f";done
python3 -u assemble.py

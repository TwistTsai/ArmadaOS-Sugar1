set -euo pipefail
cd "$(dirname "$0")"
cat base.inc installer.inc >install.py
python3 test.py >plan.log
for f in tree/usr/lib/sugar1-r10/{init,start,desktop};do bash -n "$f";done
python3 -u assemble.py

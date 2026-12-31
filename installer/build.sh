set -euo pipefail
cd "$(dirname "$0")"
commit=$(cat ../OSTREE_COMMIT)
[[ $commit =~ ^[0-9a-f]{64}$ ]]
sed "s/@OSTREE_COMMIT@/$commit/g" base.inc installer.inc >install.py
for f in tree/usr/lib/sugar1-installer/{init,start,desktop};do bash -n "$f";done
python3 -u assemble.py

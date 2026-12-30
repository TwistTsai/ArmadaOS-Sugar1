#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
name=armada-sugar1-0.1.1-installer.img
mkdir -p out
test ! -e "out/$name"
grep -q 'verified compressed and raw 18' .work/work/installer/verify.log
grep -q 'Btrfs readback:' .work/work/installer/readback.log
test -s ".work/$name.sha256"
mv ".work/$name" ".work/$name.sha256" out/
cp .work/work/installer/{verify.log,readback.log,checks.log,p3-result,p3-check.log} out/
cp .work/work/installer/tree/usr/lib/sugar1-installer/payload.json out/

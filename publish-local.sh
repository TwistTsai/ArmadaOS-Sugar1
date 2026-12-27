#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
name=armada-sugar1-r10-ufs58-installer.img
mkdir -p out
test ! -e "out/$name"
grep -q 'verified compressed and raw 18' .work/work/r10/verify.log
grep -q 'Btrfs readback:' .work/work/r10/readback.log
test -s ".work/$name.sha256"
mv ".work/$name" ".work/$name.sha256" out/
cp .work/work/r10/{verify.log,readback.log,checks.log,plan.log,p3-result,p3-check.log} out/
cp .work/work/r10/tree/usr/lib/sugar1-r10/payload.json out/

#!/usr/bin/env bash
# GTC · full package QA
# Rebuild → zip → verify, repeating until the shipped checks.txt is self-consistent.
# (The report lives inside the package, so its own freshness can only be proven
#  on the following pass — the loop converges in ≤3 iterations.)
set -u
cd "$(dirname "$0")/.."
PKG=$(pwd)
OUT="$PKG/../GTC-GamalTankCalc-Icon-Package.zip"

for i in 1 2 3 4 5; do
  rm -f "$OUT"
  ( cd "$PKG" && zip -r -q "$OUT" . -x '*.DS_Store' '*__pycache__*' )
  if ( cd "$PKG" && python3 tools/verify.py --report checks.txt > /tmp/gtc_qa_$i.log 2>&1 ); then
    echo "QA converged on pass $i"
    ( cd "$PKG" && python3 tools/verify.py --report checks.txt | tail -3 )
    exit 0
  fi
  echo "pass $i: not converged yet"
done
echo "QA did NOT converge"; tail -6 /tmp/gtc_qa_5.log; exit 1

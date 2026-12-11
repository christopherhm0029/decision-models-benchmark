#!/bin/sh
# Offline reproducibility check: no network, no keys, no installs, Python 3.11+ standard library only.
# Verifies the task files against their published hashes, reruns both rules baselines, scores them and checks
# every rules count against the paper. Model rows need your own API keys (see README).
set -e
cd "$(dirname "$0")"
echo "1/4 task file hashes"
(cd suites/decisions-v2 && shasum -a 256 -c tasks/SOURCE-FROZEN.sha256)
echo "2/4 decisions-v2 rules baseline"
for d in d1 d2; do for s in dev heldout; do python3 bench/baselines.py $d $s >/dev/null; done; done
python3 bench/score.py >/dev/null
OUT=$(python3 bench/compare.py --strict)   # a rules mismatch exits non-zero and stops the script here
echo "$OUT" | grep -E "^(mechanism|baseline)"
echo "3/4 open-zero-shot rules baseline (paper: 0.875 held-out)"
if python3 bench/open_zero_shot/rules.py heldout | grep -q "accuracy 0.875 "; then echo "rules heldout accuracy 0.875: exact match"; else echo "MISMATCH: open-zero-shot rules accuracy is not 0.875"; exit 1; fi
echo "4/4 OK: rules reliable counts (decisions-v2) and rules accuracy (open-zero-shot) reproduce the paper exactly"

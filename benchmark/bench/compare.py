"""Compares your run of the decisions-v2 suite with the counts reported in the paper (reference/expected_counts.json).
Why: readers rerun hosted models whose versions and routes may have changed; this prints, per task, your count, the
paper's count and whether the difference is larger than run-to-run noise would explain (outside the paper's 95 % interval).
Run bench/score.py first. Usage: python3 bench/compare.py [--strict]   (--strict exits 1 on any rules mismatch)"""
import json, math, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = json.load(open(os.path.join(ROOT, "reference", "expected_counts.json")))["decisions-v2"]
FP = os.path.join(ROOT, "suites", "decisions-v2", "results", "fingerprints.json")


def wilson(k, n, z=1.96):
    """Same interval as the paper (Wilson 95 %)."""
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - h) / d, (c + h) / d


def main():
    if not os.path.exists(FP):
        sys.exit("run python3 bench/score.py first")
    mine = json.load(open(FP))["fingerprints"]; bad = 0
    print(f"{'mechanism/domain/task':24} {'yours':>9} {'paper':>9}  note")
    for key, ref in sorted(REF.items()):
        if key not in mine:
            continue
        f = mine[key]; k = round(f["reliable_rate"] * f["n"]); lo, hi = wilson(ref["reliable"], ref["n"])
        if key.startswith("baseline/"):
            note = "exact match" if k == ref["reliable"] else "MISMATCH (rules are deterministic: this should not happen)"
            bad += k != ref["reliable"]
        else:
            note = "within the paper's 95 % interval" if lo <= k / f["n"] <= hi else "OUTSIDE the paper's 95 % interval"
        print(f"{key:24} {k:>4}/{f['n']:<4} {ref['reliable']:>4}/{ref['n']:<4} {note}")
    if "--strict" in sys.argv and bad:
        sys.exit(1)


if __name__ == "__main__":
    main()

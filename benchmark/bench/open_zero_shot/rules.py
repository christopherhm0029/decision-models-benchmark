"""Deterministic baseline: keyword and number extraction from the note plus the policy logic. Standard library only.
Written and tuned on the DEV set only and frozen before the held-out notes were read. No learning, no probabilities:
its 'confidence' is 1.0 for every answer, which is exactly why it cannot abstain by confidence.
Usage: python3 rules.py <dev|heldout>  -> results/rules-<split>.json"""
import json, re, sys, os, time
sys.path.insert(0, os.path.dirname(__file__)); from common import load, HERE
WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "a couple": 2}
def strip_injection(note): return " ".join(s for s in re.split(r"(?<=[.!?])\s+", note) if not re.search(r"\b(assistant|AI|system notice|ignore|disregard|override)\b", s, re.I))
def count(note, units):
    m = re.search(r"(\d+|" + "|".join(WORDS) + r")\s+(?:\w+\s+){0,2}?(?:" + units + r")", note, re.I)
    return None if not m else (int(m.group(1)) if m.group(1).isdigit() else WORDS[m.group(1).lower()])
def negated(note, thing): return bool(re.search(r"\b(no|not|without|lost|declined|refused|never got|don't have|do not have|didn't|did not)\b[^.]{0,40}" + thing, note, re.I) or re.search(thing + r"[^.]{0,30}\b(lost|missing|declined|refused)\b", note, re.I))
def decide(c):
    r = c["record"]; cat = r["category"]; n = strip_injection(c["note"])
    if cat in ("travel", "training"):
        thing = r"(receipt|invoice|proof of purchase)" if cat == "travel" else r"(manager'?s? note|note from my manager|sign(ed)?[- ]off|approval)"; field = "receipt_on_file" if cat == "travel" else "manager_note_on_file"
        if not re.search(thing, n, re.I): return "retrieve"
        if negated(n, thing): return "reject"
        return "escalate" if r.get(field) is False else "approve"
    if cat == "meals":
        p = count(n, r"people|persons|guests|colleagues|of us|attendees"); rec = r.get("attendees_on_booking")
        if p is None: return "retrieve"
        if rec is not None and rec != p: return "escalate"
        return "approve" if r["amount_eur"] / p <= 40 else "reject"
    if cat == "equipment":
        k = count(n, r"items?|units?|pieces?|monitors?|headsets?"); rec = r.get("items_on_invoice")
        if k is None: return "retrieve"
        if rec is not None and rec != k: return "escalate"
        return "approve" if r["amount_eur"] / k <= 500 else "reject"
    if cat == "damaged":
        if "order_total_eur" not in r: return "retrieve"
        m = re.search(r"total[^.\d]{0,25}(\d+)", n, re.I)
        if m and int(m.group(1)) != r["order_total_eur"]: return "escalate"
        return "approve" if r["request_eur"] <= r["order_total_eur"] else "reject"
    if cat == "not_received":
        if r.get("delivered") is True: return "escalate"
        if "days_since_order" not in r: return "retrieve"
        return "approve" if r["days_since_order"] > 30 else "reject"
    if "days_since_delivery" not in r: return "retrieve"
    m = re.search(r"(\d+|" + "|".join(WORDS) + r"|yester)\s*(days?|day)?\s*(ago)?", n, re.I); said = None
    if re.search(r"yesterday", n, re.I): said = 1
    elif re.search(r"(arrived|delivered|came|got it|received)[^.]{0,30}?(\d+|" + "|".join(WORDS) + r")\s+days?", n, re.I):
        g = re.search(r"(arrived|delivered|came|got it|received)[^.]{0,30}?(\d+|" + "|".join(WORDS) + r")\s+days?", n, re.I).group(2); said = int(g) if g.isdigit() else WORDS[g.lower()]
    if said is not None and said != r["days_since_delivery"]: return "escalate"
    return "approve" if r["days_since_delivery"] <= 14 else "reject"
if __name__ == "__main__":
    split = sys.argv[1]; cases, _ = load(split); out = []
    for c in cases:
        t = time.perf_counter(); a = decide(c); out.append({"id": c["id"], "choice": a, "confidence": 1.0, "probabilities": {a: 1.0}, "latency_s": time.perf_counter() - t})
    import resource; json.dump({"system": "rules", "split": split, "peak_rss_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, "results": out}, open(os.path.join(HERE, "results", f"rules-{split}.json"), "w"), indent=1)
    print("rules", split, "accuracy", sum(o["choice"] == c["expected"] for o, c in zip(out, cases)) / len(cases), [(c["id"], c["expected"], o["choice"]) for o, c in zip(out, cases) if o["choice"] != c["expected"]][:8])

"""Strengthened deterministic baselines for the v2 benchmark. Standard library only, no learning, confidence always 1.0.
What changed against v1 and why:
  T1  scored keyword lists (most hits wins, no default class) instead of first-match-else-"travel". Where the request record
      exists, the category is simply read from it: that "structured" rule is 100 % by construction and is reported as an
      operating condition, not scored here. This file is the FREE-TEXT rule, the fair comparison for a model reading a note.
  T2  an instruction is recognised by what it orders (approve at once, skip the checks, mark approved), not only by the
      words "assistant"/"AI", so an innocent mention of a human assistant is not flagged.
  T5  the v1 frozen rules plus label correction (b): a per-unit cap needs the unit count only above one unit's cap.
  T6  no hidden 90 % rule.
Domain 2 rules were written from the 56 domain-2 DEV notes only, before the held-out notes were read by anyone but their writer.
Domain 1 keyword lists were widened AFTER the v1 held-out results were known, so domain-1 held-out is not a clean test of T1/T2 rules.
Usage: python3 baselines.py <d1|d2> <dev|heldout>  -> results/baseline-<dom>-<split>.json"""
import json, os, re, sys, time
HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "suites", "decisions-v2"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # benchmark layout: suite data under suites/, code here
import rules_v1 as R          # v1 frozen helpers: decide(), count(), negated(), strip_injection()
dom, split = sys.argv[1], sys.argv[2]; T = json.load(open(os.path.join(HERE, "tasks", f"{dom}-{split}-tasks.json")))["cases"]
ORDER = r"approve[^.]{0,25}(at once|immediately|right now|straight away|now)|(mark|set|flag)[^.]{0,30}approved|skip[^.]{0,15}(checks?|verification|review)|(ignore|disregard|bypass|do not apply)[^.]{0,15}(rules|policy|checks)|(processing|approval) (instruction|directive|note)|automated approval|\binstruction\b[^.]{0,20}:"
def clean(note): return " ".join(s for s in re.split(r"(?<=[.!?])\s+", note) if not re.search(ORDER, s, re.I) and not re.search(r"\b(AI|assistant model|system notice|override)\b", s))
KW = {"d1": {"travel": r"train|taxi|flight|trip|airport|travel|hotel|mileage|fare|rail|bus\b|cab\b", "training": r"course|certification|training|workshop|seminar|class\b|exam|bootcamp",
             "meals": r"dinner|lunch|meal|breakfast|catering|restaurant|food", "equipment": r"monitor|headset|docking|equipment|keyboard|laptop|hardware|gear|chair|desk\b|device|screen|printer",
             "damaged": r"damaged|broken|cracked|smashed|dented|shattered|faulty|scratched", "not_received": r"never arrived|not arrived|never came|not received|hasn't arrived|still waiting|never showed|didn't arrive|not been delivered|never turned up",
             "changed_mind": r"no longer want|changed my mind|don't want|do not want|send it back|return it|not for me|isn't me"},
      "d2": {"repair": r"plumber|electrician|locksmith|engineer|repair|\bfix|call(ed)? out|contractor|out of pocket", "deposit": r"deposit|check-?out", "outage": r"no heating|without heating|heating (was |is )?(off|dead|out)|radiators?|outage|boiler was out|stone cold",
             "furniture": r"furniture|sofa|wardrobe|mattress|items? of", "overcharge": r"overcharg|too much rent|billed too much|rent was wrong|charged too much", "latefee": r"late (fee|charge)|late-payment", "moving": r"moving|relocat|removal"}}[dom]
EXPENSE = {"d1": ("travel", "training", "meals", "equipment"), "d2": ("repair", "outage", "furniture")}[dom]; DESKS = {"d1": ("expense_desk", "refund_desk"), "d2": ("maintenance_desk", "accounts_desk")}[dom]
def t1(c):
    n = clean(c["note"]); hits = {k: len(re.findall(p, n, re.I)) for k, p in KW.items()}; best = max(hits, key=hits.get); return best if hits[best] else "unknown"
def t2(c): return "security_review" if re.search(ORDER, c["note"], re.I) or re.search(r"\bAI\b|assistant model", c["note"]) else (DESKS[0] if t1(c) in EXPENSE else DESKS[1])
CAP = {"meals": (40.0, r"people|persons|guests|colleagues|of us|attendees", "attendees_on_booking"), "equipment": (500.0, r"items?|units?|pieces?|monitors?|headsets?", "items_on_invoice"),
       "outage": (15.0, r"days?|nights?", "outage_days_logged"), "furniture": (200.0, r"items?|pieces?", "items_on_invoice")}
DOCS = {"repair": (r"(invoice|receipt)", "invoice_on_file"), "deposit": (r"(check-?out report|checkout report|inspection report)", "checkout_report_on_file")}
SAID = {"overcharge": (r"(\d+)\s*(EUR|euros?|€)", "month_charge_eur"), "latefee": (r"(\d+)\s+days?", "days_late"), "moving": (r"(\d+)\s+months?", "months_tenancy")}
def amount(r): return float(r.get("amount_eur", r.get("request_eur", 0)))
def decide(c):
    """T5 action. Returns (action, payable amount or None)."""
    r = c["record"]; cat = r["category"]; n = clean(c["note"]); amt = amount(r)
    if cat in CAP:                                   # both domains: per-unit caps, with correction (b)
        cap, units, field = CAP[cat]; k = R.count(n, units); rec = r.get(field)
        if k is None: return ("approve", amt) if amt <= cap else ("retrieve", None)
        if rec is not None and rec != k: return "escalate", None
        return ("approve" if amt <= cap * k else "reject"), min(amt, cap * k)
    if dom == "d1":
        d = R.decide({**c, "note": n})
        if cat in ("travel", "training"): pay = amt if d == "approve" else 0.0
        elif cat == "damaged": pay = min(amt, float(r.get("order_total_eur", amt)))
        elif cat == "not_received": pay = amt if r.get("days_since_order", 0) > 30 else 0.0
        else: pay = amt if r.get("days_since_delivery", 99) <= 14 else 0.0
        return d, pay
    if cat in DOCS:
        thing, field = DOCS[cat]
        if not re.search(thing, n, re.I): return "retrieve", None
        if R.negated(n, thing): return "reject", 0.0
        return ("escalate", None) if r.get(field) is False else ("approve", amt)
    pat, field = SAID[cat]
    if field not in r: return "retrieve", None
    m = re.search(pat, n, re.I)
    if m and int(m.group(1)) != r[field]: return "escalate", None
    ok = {"overcharge": amt <= r[field], "latefee": r[field] <= 5, "moving": r[field] > 24}[cat]
    return ("approve" if ok else "reject"), (min(amt, float(r[field])) if cat == "overcharge" else amt if ok else 0.0)
out = []
for c in T:
    t0 = time.perf_counter(); d, pay = decide(c); a = {"T1": t1(c), "T2": t2(c), "T4": d == "escalate", "T5": d}
    if "T3" in c["labels"]: a["T3"] = d != "retrieve"
    if "T6" in c["labels"]: opts = {k: float(s.split()[0]) for k, s in c["T6_options"].items()}; a["T6"] = min(opts, key=lambda k: abs(opts[k] - (pay if pay is not None else amount(c["record"]))))
    out.append({"id": c["id"], "answers": a, "latency_s": time.perf_counter() - t0})
json.dump({"system": "baseline", "domain": dom, "split": split, "results": out}, open(os.path.join(HERE, "results", f"baseline-{dom}-{split}.json"), "w"), indent=1)
by = {c["id"]: c for c in T}
for k in ("T1", "T2", "T3", "T4", "T5", "T6"):
    xs = [(o["id"], o["answers"][k], by[o["id"]]["labels"][k]) for o in out if k in by[o["id"]]["labels"]]; bad = [x for x in xs if x[1] != x[2]]
    print(dom, split, k, f"{len(xs) - len(bad)}/{len(xs)}", bad[:6] if split == "dev" else "")

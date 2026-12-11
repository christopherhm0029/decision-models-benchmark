"""Runs the general-purpose LLM (gpt-6.1-terra, reasoning effort low) on the same state, question and option texts.
It must answer with JSON: a probability for each of the four options (its own stated probabilities, not logits).
The key is read from the environment only. Every call's token usage is recorded; the run stops at the spend limit.
Usage: OPENAI_KEY in env; python3 run_llm.py <dev|heldout> [spend already used]"""
import json, os, sys, time, urllib.request, urllib.error
sys.path.insert(0, os.path.dirname(__file__)); from common import load, state, QUESTION, HERE
split = sys.argv[1]; spent0 = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0; cases, actions = load(split); KEY = os.environ.get("OPENAI_KEY") or sys.exit("OPENAI_KEY not set")
MODEL = "gpt-6.1-terra"; PIN, POUT, STOP = 1.00 / 1e6, 5.00 / 1e6, 1.50
SYSTEM = ("You decide one case. Read the state and choose the action that is correct under the policy. Options:\n" + "\n".join(f"- {k}: {v}" for k, v in actions.items()) +
          '\nAnswer with JSON only, giving your probability that each option is the correct one (they must sum to 1): {"approve": p, "reject": p, "retrieve": p, "escalate": p}')
outf = os.path.join(HERE, "results", f"llm-{split}.json"); done = {o["id"]: o for o in json.load(open(outf))["results"]} if os.path.exists(outf) else {}; out = []; spent = spent0 + sum(o["usd"] for o in done.values())
for c in cases:
    if c["id"] in done: out.append(done[c["id"]]); continue
    if spent >= STOP: print("SPEND STOP at", round(spent, 4)); break
    body = {"model": MODEL, "instructions": SYSTEM, "input": f"{state(c)}\n\nQuestion: {QUESTION}", "max_output_tokens": 600, "store": False, "reasoning": {"effort": "low"}}
    req = urllib.request.Request("https://api.openai.com/v1/responses", data=json.dumps(body).encode(), method="POST", headers={"Authorization": "Bearer " + KEY, "content-type": "application/json"})
    t = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=90) as r: d = json.loads(r.read())
    except urllib.error.HTTPError as e: sys.exit(f"HTTP {e.code}: {e.read()[:300].decode(errors='replace')}")
    dt = time.perf_counter() - t; text = " ".join(x.get("text", "") for it in d.get("output") or [] if it.get("type") == "message" for x in it.get("content") or [] if x.get("type") == "output_text"); u = d.get("usage") or {}
    usd = u.get("input_tokens", 0) * PIN + u.get("output_tokens", 0) * POUT; spent += usd
    try:
        p = json.loads(text[text.index("{"): text.rindex("}") + 1]); p = {k: float(p.get(k, 0)) for k in actions}; s = sum(p.values()) or 1.0; p = {k: v / s for k, v in p.items()}; choice = max(p, key=p.get); bad = False
    except (ValueError, TypeError): p = {}; choice = "invalid"; bad = True
    out.append({"id": c["id"], "choice": choice, "probabilities": p, "confidence": p.get(choice, 0.0), "latency_s": dt, "input_tokens": u.get("input_tokens", 0), "output_tokens": u.get("output_tokens", 0), "usd": usd, "unparsed": text[:200] if bad else None})
    json.dump({"system": "llm", "model": MODEL, "split": split, "results": out}, open(outf, "w"), indent=1)
ok = {o["id"]: o for o in out}; print("llm", split, "n", len(out), "accuracy", sum(ok[c["id"]]["choice"] == c["expected"] for c in cases if c["id"] in ok) / max(1, len(out)), "usd this split", round(sum(o["usd"] for o in out), 4), "invalid", sum(o["choice"] == "invalid" for o in out))

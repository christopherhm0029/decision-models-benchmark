"""Runs one mechanism on the six tasks with identical states, questions and option texts. Up to three requests per case:
  A  state = the note only            -> T1 classification, T2 routing
  B  state = policy + record + note   -> T3 sufficiency (if applicable), T4 conflict, T5 decision, T6 amount (if applicable)
  C  state = policy + record + note   -> T6 alone, when ISR_SPLIT_T6=1 (as in the paper)
Systems:  jev   TypeSafe's hosted decision model through a gateway (native System One request shape; key and base URL from the environment)
          llm   gpt-6.1-terra, reasoning low, asked for a probability per option as JSON
          laya  the open decision encoder (pip install -r requirements-open-model.txt), zero-shot
Every answer is stored with the probability of each option, the chosen option, latency and reported usage. Keys never touch disk.
Usage: python run.py <jev|msd|foundry|llm|laya> <dev|heldout> [--limit N]
Benchmark copy of the study runner (intelligence-suitability v2). Changes from the study: suite paths; the "foundry" adapter (untested);
LLM model name configurable with LLM_MODEL. Keys are read from the environment only and never written."""
import json, os, sys, time, urllib.request, urllib.error
HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "suites", "decisions-v2")  # benchmark layout
system, split = sys.argv[1], sys.argv[2]
if system not in ("jev", "msd", "foundry", "llm", "laya"): sys.exit(f"unknown system {system!r}: use jev, msd, foundry, llm or laya")   # a typo must not silently load Laya
limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
# v2: ISR_TASKS / ISR_OUT point at a v2 task file and a per-repetition result file; ISR_SPLIT_T6=1 asks T6 in its own request (v1 asked it with T3-T5, which shifted the LLM's T5 answers)
D = json.load(open(os.environ.get("ISR_TASKS") or os.path.join(HERE, "tasks", f"{split}-tasks.json"))); Q = D["questions"]; cases = D["cases"][:limit] if limit else D["cases"]
SPLIT6 = os.environ.get("ISR_SPLIT_T6") == "1"
def qset(c, part):
    if part == "A": return {"T1": Q["T1"], "T2": Q["T2"]}
    t6 = {"T6": {**Q["T6"], "criteria": c["T6_options"]}} if "T6" in c["labels"] else {}
    if part == "C": return t6
    q = {"T4": Q["T4"], "T5": Q["T5"]}
    if "T3" in c["labels"]: q["T3"] = Q["T3"]
    return q if SPLIT6 else {**q, **t6}
def post(url, body, key, timeout=90):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST", headers={"Authorization": "Bearer " + key, "content-type": "application/json"}); t = time.perf_counter()
    for attempt in range(4):        # transport errors only (flaky networks drop connections): same request, the retry is logged; HTTP errors stop the run
        t = time.perf_counter()
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r: return json.loads(r.read()), time.perf_counter() - t
        except urllib.error.HTTPError as e: sys.exit(f"HTTP {e.code}: {e.read()[:300].decode(errors='replace')}")
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            msg = f"transport error, retry {attempt + 1}: {str(e)[:80]}"; print(msg, file=sys.stderr); time.sleep(3 * (attempt + 1))
            if os.environ.get("ISR_OUT"): open(os.environ["ISR_OUT"] + ".retries.log", "a").write(time.strftime("%H:%M:%S ") + msg + "\n")      # v2: retries are kept on disk
    sys.exit("transport failed four times")
def norm(qs, raw):
    """one shape for every system: {task: {"answer": option or bool, "probabilities": {...}, "confidence": p of the answer}}"""
    out = {}
    for k, q in qs.items():
        a = raw.get(k) or {}
        if q["type"] == "noul":
            p = a.get("noul", a.get("p_true")); p = float(p) if p is not None else None; out[k] = {"answer": None if p is None else p >= 0.5, "probabilities": {"true": p}, "confidence": None if p is None else max(p, 1 - p)}
        else:
            pr = {o: float(v) for o, v in (a.get("probabilities") or {}).items() if o in q["criteria"]}; ch = a.get("choice") or (max(pr, key=pr.get) if pr else None); out[k] = {"answer": ch, "probabilities": pr, "confidence": pr.get(ch)}
    return out
if system == "jev":
    KEY = os.environ.get("JEV_API_KEY") or sys.exit("JEV_API_KEY not set"); URL = os.environ.get("JEV_URL") or sys.exit("JEV_URL not set (the gateway's native System One endpoint)"); MODEL = os.environ.get("JEV_MODEL") or sys.exit("JEV_MODEL not set (a pinned version id)")
    def ask(state, qs): d, dt = post(URL, {"model": MODEL, "state": state, "questions": qs}, KEY); return norm(qs, d.get("answers") or {}), dt, {"input_tokens": (d.get("usage") or {}).get("input_tokens", 0), "model": d.get("model")}
elif system == "msd":      # Microsoft-Decision-1.1 through OpenRouter (Azure is the only provider); same request and response shape as Jev, confirmed by one toy call
    KEY = os.environ.get("MSD_API_KEY") or sys.exit("MSD_API_KEY not set"); MODEL = os.environ.get("MSD_MODEL", "microsoft/microsoft-decision-1.1-20261117")
    def ask(state, qs): d, dt = post("https://openrouter.ai/api/alpha/decisions", {"model": MODEL, "state": state, "questions": qs}, KEY); u = d.get("usage") or {}; return norm(qs, d.get("answers") or {}), dt, {"input_tokens": u.get("input_tokens", 0), "billed_usd": u.get("cost"), "model": d.get("model")}
elif system == "foundry":  # BENCHMARK ADDITION, NOT USED IN THE PAPER'S RESULTS AND NOT YET EXECUTED: Microsoft-Decision-1.1 deployed in your own
    # Microsoft Foundry resource. Endpoint path and api-key header taken from Microsoft Learn (use-foundry-models-microsoft-decision, read 2026-12-10).
    KEY = os.environ.get("FOUNDRY_API_KEY") or sys.exit("FOUNDRY_API_KEY not set"); BASE = (os.environ.get("FOUNDRY_ENDPOINT") or sys.exit("FOUNDRY_ENDPOINT not set (your Foundry resource endpoint)")).rstrip("/")
    DEPLOY = os.environ.get("FOUNDRY_DEPLOYMENT") or sys.exit("FOUNDRY_DEPLOYMENT not set (your deployment name)")
    def ask(state, qs):
        req = urllib.request.Request(BASE + "/providers/microsoft/v1/systemone", data=json.dumps({"model": DEPLOY, "state": state, "questions": qs}).encode(), method="POST", headers={"api-key": KEY, "content-type": "application/json"})
        t = time.perf_counter()
        with urllib.request.urlopen(req, timeout=90) as r: d = json.loads(r.read())
        u = d.get("usage") or {}; return norm(qs, d.get("answers") or {}), time.perf_counter() - t, {"input_tokens": u.get("input_tokens", 0), "model": d.get("model")}
elif system == "llm":
    KEY = os.environ.get("OPENAI_KEY") or sys.exit("OPENAI_KEY not set")
    def ask(state, qs):
        spec = "\n".join(f'- "{k}": {q["instructions"]} ' + ("Answer with p_true, your probability that the answer is yes." if q["type"] == "noul" else "Options: " + "; ".join(f"{o} = {d}" for o, d in q["criteria"].items()) + ". Give your probability for every option (they sum to 1).") for k, q in qs.items())
        shape = "{" + ", ".join(f'"{k}": ' + ('{"p_true": p}' if q["type"] == "noul" else '{"probabilities": {' + ", ".join(f'"{o}": p' for o in q["criteria"]) + "}}") for k, q in qs.items()) + "}"
        body = {"model": os.environ.get("LLM_MODEL", "gpt-6.1-terra"), "instructions": "You answer questions about one case. Use only the text given.\n" + spec + "\nAnswer with JSON only, exactly this shape: " + shape, "input": state, "max_output_tokens": 900, "store": False, "reasoning": {"effort": "low"}}
        d, dt = post("https://api.openai.com/v1/responses", body, KEY); text = " ".join(x.get("text", "") for it in d.get("output") or [] if it.get("type") == "message" for x in it.get("content") or [] if x.get("type") == "output_text"); u = d.get("usage") or {}
        try: raw = json.loads(text[text.index("{"): text.rindex("}") + 1])
        except ValueError: raw = {}
        return norm(qs, raw), dt, {"input_tokens": u.get("input_tokens", 0), "output_tokens": u.get("output_tokens", 0)}
else:  # laya (system name checked at start)
    os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1"); os.environ.setdefault("HF_HUB_OFFLINE", "1"); import laya
    agent = laya.load("convaiinnovations/laya", vegaml=False, revision="246177e5cb70334c9831c0730864a93c836aac8f"); agent.predict("warm-up", {"T4": Q["T4"]})
    def ask(state, qs): t = time.perf_counter(); r = agent.predict(state, qs); return norm(qs, r["answers"]), time.perf_counter() - t, {"input_tokens": r["usage"].get("input_tokens", 0)}
outf = os.environ.get("ISR_OUT") or os.path.join(HERE, "results", f"{system}-{split}.json"); done = {o["id"]: o for o in json.load(open(outf))["results"]} if os.path.exists(outf) and not limit else {}; out = []
for c in cases:
    if c["id"] in done: out.append(done[c["id"]]); continue
    a1, t1, u1 = ask(c["state_note"], qset(c, "A")); a2, t2, u2 = ask(c["state_full"], qset(c, "B"))
    o = {"id": c["id"], "answers": {**a1, **a2}, "latency_s": {"A": t1, "B": t2}, "usage": {"A": u1, "B": u2}}
    if SPLIT6 and qset(c, "C"): a3, t3, u3 = ask(c["state_full"], qset(c, "C")); o["answers"].update(a3); o["latency_s"]["C"] = t3; o["usage"]["C"] = u3
    out.append(o)
    if not limit: json.dump({"system": system, "split": split, "results": out}, open(outf, "w"), indent=1)
by = {c["id"]: c for c in cases}
for k in ("T1", "T2", "T3", "T4", "T5", "T6"):
    xs = [(o["answers"][k]["answer"], by[o["id"]]["labels"][k]) for o in out if k in by[o["id"]]["labels"]]; print(system, split, k, f"{sum(a == b for a, b in xs)}/{len(xs)}")

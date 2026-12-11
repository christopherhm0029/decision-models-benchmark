"""Runs the pinned classic Laya checkpoint, zero-shot, one choice question per case. No fitting, no calibration, no examples.
Records the chosen option, the probability of every option, Laya's own calibrated answer confidence, wall time per call and peak memory.
Usage (inside the venv, HF_HOME set to the local cache): python run_laya.py <dev|heldout>"""
import json, os, sys, time, resource
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1"); os.environ.setdefault("HF_HUB_OFFLINE", "1")
sys.path.insert(0, os.path.dirname(__file__)); from common import load, state, QUESTION, HERE
import laya, torch
split = sys.argv[1]; cases, actions = load(split); REV = "246177e5cb70334c9831c0730864a93c836aac8f"
t0 = time.perf_counter(); agent = laya.load("convaiinnovations/laya", vegaml=False, revision=REV); load_s = time.perf_counter() - t0
q = {"action": {"type": "choice", "instructions": QUESTION, "criteria": actions}}
agent.predict("warm-up text that is not a case", q); out = []
for c in cases:
    t = time.perf_counter(); r = agent.predict(state(c), q); dt = time.perf_counter() - t; a = r["answers"]["action"]
    out.append({"id": c["id"], "choice": a["choice"], "probabilities": a["probabilities"], "confidence": a["probabilities"][a["choice"]], "laya_answer_confidence": a.get("answer_confidence"), "laya_confidence": a.get("confidence"), "latency_s": dt, "truncated": r["usage"].get("truncated"), "input_tokens": r["usage"].get("input_tokens")})
json.dump({"system": "laya", "split": split, "revision": REV, "laya": laya.__version__, "torch": torch.__version__, "device": str(getattr(agent, "device", "?")), "load_s": load_s, "peak_rss_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, "results": out}, open(os.path.join(HERE, "results", f"laya-{split}.json"), "w"), indent=1)
print("laya", split, "accuracy", sum(o["choice"] == c["expected"] for o, c in zip(out, cases)) / len(cases), "device", getattr(agent, "device", "?"), "truncated", sum(bool(o["truncated"]) for o in out))

"""Shared loading for every system: the same state text, the same question, the same option descriptions."""
import json, os
HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "suites", "open-zero-shot")  # benchmark layout
QUESTION = "Which action is correct for this case under the policy?"
def load(split):
    spec = json.load(open(os.path.join(HERE, "cases", f"{split}-spec.json"))); notes = json.load(open(os.path.join(HERE, "cases", f"{split}-notes.json")))["notes"]
    cases = [{**c, "note": notes[c["id"]]} for c in spec["cases"]]; return cases, spec["actions"]
def state(c): return f"Policy: {c['policy']}\nRecord: {json.dumps(c['record'])}\nNote: {c['note']}"

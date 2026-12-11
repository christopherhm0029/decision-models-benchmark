# Decision-models benchmark (v1.0)

The open benchmark that goes with the paper *Beyond General-Purpose LLMs: An Empirical Study of Specialist
Decision Models for Enterprise AI*. It asks one practical question: **for each kind of business decision, what is
the cheapest mechanism that is reliable enough?** The candidates are deterministic rules, hosted "decision models"
(models that score a fixed set of answer options and return probabilities instead of text) and a general-purpose LLM.

This is independent research by Christopher Herrera Magaña, who is employed by Microsoft. It is not Microsoft research, is not endorsed by
Microsoft or any other vendor named here, and has not been peer reviewed. Language-model agents (Anthropic's Claude) helped write the code,
generate the synthetic data and check the results; the author directed the work and is responsible for it.

## What is in it

| Suite | Cases | What it measures | Mechanisms in the paper |
|---|---|---|---|
| `suites/decisions-v2` | 2 synthetic domains (refund/expense requests, 120 held-out; tenant requests, 119 held-out), plus dev sets | Six task types: T1 classification, T2 routing (with injected instructions), T3 evidence sufficiency, T4 conflict detection, T5 policy decision, T6 payable amount | Rules, Jev 1.14, Microsoft-Decision-1.1, a general LLM; three repetitions each |
| `suites/open-zero-shot` | 120 held-out governed decisions (40 with an embedded "approve" instruction), 60 dev | Approve / reject / retrieve / escalate, unsupported decisions, injection compliance, calibration | Rules, Laya (open decision encoder, zero-shot), a general LLM; one run each |

All data is synthetic, generated from fact specifications so that each label is true by construction; the held-out
free-text notes were written by a separate language-model agent from the facts only. No personal, customer or employer data is included.

## Reproduce in one minute, offline

```sh
./check_offline.sh
```

Python 3.11 or later, standard library only, no network and no keys. It checks the task files against their published
SHA-256 hashes, reruns both rules baselines and confirms that every rules reliable count (decisions-v2) and the rules accuracy
(open-zero-shot) match the paper exactly. Other open-zero-shot rules metrics are recomputed by `bench/open_zero_shot/metrics.py`.

## Rerun the models (needs your own keys and costs money)

Keys are read from environment variables only and are never written to disk.

```sh
# Jev (TypeSafe) through any gateway that exposes its native endpoint
JEV_API_KEY=... JEV_URL=https://ai-gateway.vercel.sh/typesafe/v1/systemone JEV_MODEL=jev-1.14.0 \
  ISR_SPLIT_T6=1 ISR_TASKS=suites/decisions-v2/tasks/d1-heldout-tasks.json \
  ISR_OUT=suites/decisions-v2/results/jev-d1-heldout-r1.json python3 bench/run.py jev heldout
```

The paper used the Vercel AI Gateway URL above; TypeSafe's own endpoint is `https://api.typesafe.ai/v1/systemone`.
Repeat for `d2` and repetitions `r2`, `r3`, then for `msd` (Microsoft-Decision-1.1 through OpenRouter, `MSD_API_KEY`)
and `llm` (`OPENAI_KEY`, optional `LLM_MODEL`).

The abstention and cascade figures also need one **dev** run per mechanism and domain, because their thresholds are chosen on dev:

```sh
ISR_SPLIT_T6=1 ISR_TASKS=suites/decisions-v2/tasks/d1-dev-tasks.json \
  ISR_OUT=suites/decisions-v2/results/jev-d1-dev-r1.json python3 bench/run.py jev dev
```

Then `python3 bench/score.py` and `python3 bench/compare.py`.

The paper's runs cost about US$1.50 in total for all three hosted mechanisms (dominated by the LLM).

**`foundry` adapter:** calls Microsoft-Decision-1.1 deployed in your own Microsoft Foundry resource
(`FOUNDRY_ENDPOINT`, `FOUNDRY_DEPLOYMENT`, `FOUNDRY_API_KEY`). It was written from Microsoft Learn documentation read on
2026-12-10 and **has not been executed**; none of the paper's results come from a Foundry deployment.

The open-model arm (`bench/open_zero_shot/run_laya.py`) needs `pip install -r requirements-open-model.txt`
(pinned, includes `laya==0.5.1` and PyTorch). The scripts run offline by default (`HF_HUB_OFFLINE=1`), so the first run must
download the pinned weights (about 1 GB): run it once with `HF_HUB_OFFLINE=0`, after which it works offline.

## What a rerun can and cannot show

- Rules results reproduce exactly. Hosted-model results depend on the model version and route on the day you run them;
  `compare.py` flags any count outside the paper's 95 % interval.
- Only per-task counts are published (`reference/expected_counts.json`), not the raw model outputs.
- Latency in the paper was measured from one home network through gateways; it is not a property of any model.

## Licences

- Code: Apache License 2.0 (`LICENSE`).
- Synthetic task data: Creative Commons Attribution 4.0 International (CC BY 4.0), `LICENSE-CONTENT` at the repository root.
- `requirements-open-model.txt` pins `laya` and its dependency `vegaml` (both Apache-2.0 according to their package metadata).
  The benchmark always loads Laya with `vegaml=False`, so the separately licensed continuous-learning add-on is never used.
- `NOTICE` names the copyright holder.
- Third-party models are used through their own services or licences (Laya: Apache-2.0 weights). Nothing here
  redistributes model weights.

## Methodology

See `METHODOLOGY.md`. The full results, limits and negative findings are in the paper.

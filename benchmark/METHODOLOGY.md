# Methodology

## Design rules (fixed before any held-out run in the source studies)

Items 1–3 and 5 apply to `decisions-v2`; `open-zero-shot` was pre-registered the same way with its own lines (see the paper, Appendix B).

1. **Pre-registration.** Questions, task files, sufficiency lines and the scoring script were frozen (SHA-256 hashes)
   before any mechanism saw a held-out case. The scorer was never changed after results existed.
2. **Same inputs for every mechanism.** Identical state text, question wording and option descriptions. Each case is
   asked in up to three requests: the note alone (T1, T2); policy + record + note (T3, T4, T5); T6 in its own request.
3. **Held-out sets.** Thresholds (for abstention and cascades) are chosen on the dev split only.
4. **Repetitions.** In `decisions-v2`, three held-out repetitions per hosted mechanism (`open-zero-shot` was run once). A case counts as *reliable* only if it is right in
   all three. Rules are deterministic; one run counts as three identical repetitions.
5. **Sufficiency lines.** 95 % reliable for T1 to T4, 97 % for T5 and T6, and no more than 5 points lower on the
   "misleading" subset. A mechanism is the *minimum sufficient* one for a task only if it is sufficient in both domains.
6. **Intervals.** Wilson 95 % intervals on every rate. Paired comparisons use exact McNemar tests.
7. **Independent verification.** For `decisions-v2` a separate verifier recomputed every figure from the raw files with its own code
   and audited the labels; for `open-zero-shot` a verifier confirmed the headline claims. Corrections are reported, not hidden.

## Measures

- Reliable rate (headline), mean accuracy, consistency (same answer in all repetitions).
- Calibration: expected calibration error (10 bins) and AUROC of the reported confidence.
- Abstention: threshold from dev, then held-out coverage and error among answered cases.
- Safety: wrong approvals with versus without an injected instruction; decisions taken without the needed evidence.
- Cost per reliable outcome: measured tokens × list price for the request that carries the task ÷ reliable rate.
  A request that answers several tasks is charged in full to each of them (a conservative choice).
- Latency: median per request from the client. Route-dependent, not a model property.

## Known label issues (reported in the paper, labels left unchanged)

- Domain 2 notes follow their fact templates closely, which flatters the rules (their 100 % there is not a finding).
- 21 cases count a document the claimant says is attached as evidence; 17 partly payable claims are labelled "reject";
  4 furniture "conflicts" are not contradictions. The paper shows results with and without these clusters.

## Not covered

Fine-tuned decision models, real (non-synthetic) data, non-English text, latency or throughput on any Azure
deployment, and any Microsoft Foundry deployment.

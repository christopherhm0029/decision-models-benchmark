# Beyond General-Purpose LLMs

**An Empirical Study of Specialist Decision Models for Enterprise AI**
*Accuracy, reliability, inference economics and practical considerations for Microsoft Azure*

Christopher Herrera Magaña · Independent researcher · December 2026 · DOI: [10.5281/zenodo.25074652](https://doi.org/10.5281/zenodo.25074652)

> **Disclosure.** The author is employed by Microsoft. This is independent research done on personal time and personal accounts. It is
> not Microsoft research and is not endorsed by Microsoft or by any other vendor named here. It has not been peer reviewed. No experiment ran
> on a Microsoft Foundry deployment. Language-model agents (Anthropic's Claude) helped with the analysis code, synthetic data, drafting and
> checking; the author directed the work and is responsible for it.

## What this is

"Decision models" score a fixed set of answer options and return probabilities instead of generating text. This repository holds a paper
and an open benchmark that ask, task by task, whether such a model is reliable enough to replace a general-purpose LLM or a set of rules
in enterprise decisions, and what each reliable answer costs.

| | |
|---|---|
| Paper (PDF) | [`paper/paper.pdf`](paper/paper.pdf) |
| Paper (HTML, responsive) | [`paper/index.html`](paper/index.html) |
| Benchmark | [`benchmark/`](benchmark/) (start with its README) |
| Charts (SVG) | [`charts/`](charts/) |
| How to cite | [`CITATION.cff`](CITATION.cff) |

## Headline results (synthetic data, small samples; see the paper for intervals and limits)

- **Classification from free text:** Jev 1.14 and Microsoft-Decision-1.1 were right in all three runs on 239 of 239 cases, like the LLM,
  at about 30× and 80× lower cost per reliable answer.
- **Policy decision:** no model reached the 97 % bar in either domain. A hybrid that accepts an answer when rules and Jev agree, and
  escalates the rest, reached 94.7–96.1 % with 15–17 % escalated (91.3–93.1 % with Microsoft-Decision-1.1). That is still below the bar,
  so agreed answers on consequential decisions need human checks too.
- **Payable amounts:** only the LLM was reliable (113/114). Computing amounts in code from record fields is recommended but was not
  measured.
- **Open models, zero-shot:** both were negative results. Laya scored below a majority-class baseline on governed decisions. Strands
  Decider 2B selected HotpotQA evidence worse than a standard reranker.

What was measured, and what is only proposed, are kept apart in the paper. Its Azure section is guidance, not a measurement.

## Reproduce

```sh
cd benchmark && ./check_offline.sh
```

Standard-library Python 3.11+, no network, no keys. It reproduces every rules reliable count in study A and the rules accuracy in study B exactly. Rerunning the hosted models
needs your own keys and costs about US$1.50 (see `benchmark/README.md`).

## Licences

- Code: Apache License 2.0 (`LICENSE`).
- Paper, charts and synthetic data: Creative Commons Attribution 4.0 International (CC BY 4.0), `LICENSE-CONTENT`.
- Third-party models are used through their own services or licences; no model weights are redistributed.

## Contact

Issues and corrections are welcome through this repository's issue tracker.

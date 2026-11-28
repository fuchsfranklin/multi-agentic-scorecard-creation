# Changelog

## 28 Nov 2026: first real run

No code changes. `python run.py check` passed with a key, then I ran one trial with one repeat as a smoke test ($0.04, `runs/20261128_110214`) before the full default run ($0.44 for 60 calls, `runs/20261128_110327`). All 48 jobs came back without errors, so the JSON Schema fallback never had to kick in.

Mean NHB error: full_context 5.8, multi_agent 6.2, rag 6.8, closed_book 12.2. The README goes through where the error comes from. In short, the enzalutamide tail-of-curve bonus is never found (13.8 points low in every document-based run), the trastuzumab HR is read as 0.63 against the paper's 0.59, and the rest is toxicity counting.

The cost estimate in `check` came out about 3.5 times too high ($1.52 against $0.44). I've left it, since overestimating is the safe direction for a spend cap.

## v4.0.0 (17 Nov 2026): rebuild after an audit

I went back through v3 before showing it to anyone and found that its headline result (single LLM 78.2%, multi-agent 62.8%, RAG 23.9%) wasn't a fair test. This version starts over. It hasn't been run against a real model yet; the first real run is what will replace the v3 numbers.

### What was wrong in v3

1. The answers were in the prompts. `single_llm_scorecard.py` and `rag_llm_scorecard.py` gave the model a "scenario hint" for every trial with the published hazard ratio and both toxicity figures, for example "HR = 0.75 for DFS. Grade 3-4 AE rates: ~38.5% vs ~28%". The worked example in both prompts was the ibrutinib scorecard (one of the four being scored), final NHB 77.2 included. Extractor A in the multi-agent pipeline was told "for enzalutamide vs placebo (AFFIRM), the correct values are HR=0.63, tox_exp=15.0, tox_ctrl=13.5". So the single-LLM "win" mostly measured copying.
2. The multi-agent pipeline used the wrong enzalutamide trial. NCT01212991 is PREVAIL (chemotherapy-naive, OS hazard ratio 0.706 on ClinicalTrials.gov); AFFIRM is NCT00974311. It also listed only one of the two trastuzumab trials.
3. Toxicity was modelled as a ratio of two grade 3-5 adverse-event rates. The framework scores each toxicity by grade and frequency, sums the points per arm, and compares the sums. Ibrutinib's "27.5 vs 20.5" are points (8×1 + 13×1.5 = 27.5 from Table A4), not percentages, and the prompts called them "AE rates".
4. The adjuvant trials were scored with the advanced-disease rules. The 2016 adjuvant framework has a tail-of-curve bonus only.
5. `src/evaluate.py` matched result files by trial name, but the scripts had been changed to write `trial_001.csv` and so on. It found nothing and still printed a report. The committed `results/evaluation_report.md` came from older code and couldn't be reproduced.
6. The LLM judge (deepeval GEval) was the same model that wrote the outputs it graded.
7. The paper was cited as "Langdon et al." throughout. The first author is Schnipper; Langdon is eighth.
8. The repo held the publisher's PDF, a full-text markdown copy with a download watermark, `.venv`, `__pycache__`, a LanceDB folder and run traces.
9. The default extraction model, `openai/gpt-5.1-mini`, is no longer on OpenRouter's model list.

### What changed

- New package `scorecard/` with one entry point, `run.py` (`check`, `evidence`, `prompts`, `run`, `evaluate`, `all`). The old `src/`, `run_all.py`, `setup_and_validate.py`, logs, results and docs are out of the tree (still in history).
- Models only extract facts, with quotes. `scorecard/asco.py` does all the scoring for both settings: the 0.8 weight on progression endpoints, toxicity points by grade and frequency with the ±20 cap, the 5-point deduction for unresolved toxicity, and the bonus caps.
- The published values live in `scorecard/gold.py` and only the evaluator imports them. `tests/test_leakage.py` fails if another module imports them or if any published HR, toxicity value or NHB shows up in a rendered prompt.
- All approaches share one schema and one frozen evidence pool per trial: PubMed records up to 31 May 2016, open-access PMC full text, and ClinicalTrials.gov results. Records about value frameworks are dropped.
- The approaches are now closed_book, rag, full_context and multi_agent. The multi-agent reviewer is from a different provider.
- Evaluation is deterministic. It reports per-trial NHB error, its spread across repeats, which component caused it, and whether the quotes are verbatim. If outputs are missing, it stops with an error. There's no accuracy percentage and no LLM judge.
- The OpenRouter client sends `provider.require_parameters` so strict JSON Schema can't be silently dropped. It reads cost from `usage`, stops at `MAX_SPEND_USD`, and falls back to JSON mode if a provider rejects the schema.
- Lancet abstracts print decimals with a middle dot (0·75). These are now normalised to 0.75 on download.
- Embeddings moved from all-mpnet-base-v2 to BAAI/bge-small-en-v1.5. LanceDB full-text search now uses `create_index(config=FTS())`.
- requirements.txt went from 14 packages to 7. deepeval, openai, beautifulsoup4, openpyxl, scikit-learn, matplotlib and ipykernel were either unused or only needed by the judge.

### Checks run on 17 Nov 2026 (Python 3.11.9, clean venv)

- `pytest`: 44 passed. That includes the calculator reproducing all four published tables (NHB 70.8, 41.0, 17.4, 77.2), and the appendix counts reproducing the published toxicity points for ipilimumab and ibrutinib.
- `python run.py evidence`: 11, 13, 2 and 3 documents for enzalutamide, trastuzumab, ipilimumab and ibrutinib. A second build gave the same hashes. Searching the pools found no framework scorecards. The only "17.4" hits are AFFIRM medians and a QoL subscale.
- `python run.py run --mock --repeats 2`: 32 runs, no failures, $0 spent. The mock copies the first hazard ratio it sees, so closed_book got none right and the other approaches got 6 of 8. That shows the evidence reaches the model and the gold values don't.
- I repeated those steps in a folder holding only the files that would be pushed, and they all passed. A real run without a key stops with "OPENROUTER_API_KEY is not set" before creating anything.
- Not checked: any real model call. There's no OpenRouter key on this machine.

### v3 numbers, for the record

| Approach (v3, 24 Feb 2026) | Reported accuracy | Valid? |
|---|---|---|
| Single LLM | 78.2% | No, gold values in the prompt |
| Multi-agent | 62.8% | No, wrong trial and a gold example in prompt A |
| RAG | 23.9% | No, gold values in the prompt |

The v1 to v3 history is in git, in `docs/CHANGELOG.md` before this commit.


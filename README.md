# Can an LLM fill in an ASCO value scorecard?

This started from conversations with former Pfizer colleagues [Brett South](https://www.linkedin.com/in/brett-south-phd-famia-50242349), [Ajit Jadhav](https://www.linkedin.com/in/ajit-jadhav-pfizer), [Jay Ronquillo](https://www.linkedin.com/in/geronimoronquillo), [Jon Mauer](https://www.linkedin.com/in/jonathan-mauer) and [Stephen Watt](https://scholar.google.com/citations?user=LXkHB_8AAAAJ&hl=en) about whether LLMs could take over some of the manual work behind oncology value frameworks. I tested one framework, the ASCO Value Framework, on the four trials that Schnipper et al. scored by hand in the 2016 revision ([J Clin Oncol 34:2925](https://doi.org/10.1200/JCO.2016.68.2518)).

The current version (v4) is a rebuild. The earlier version reported that a single prompted LLM got 78% accuracy, beating a multi-agent pipeline (63%) and RAG (24%). Those numbers don't hold up. The prompts contained the published hazard ratios and toxicity figures for the trials being scored, one of the four trials was the worked example inside the prompt, and the multi-agent pipeline pulled the wrong trial from ClinicalTrials.gov. [CHANGELOG.md](CHANGELOG.md) has the details.

## Results (28 Nov 2026)

First real run after the rebuild: four trials, four approaches, three repeats each, 60 model calls, 44 cents in total. The full tables are in [runs/20261128_110327/evaluation.md](runs/20261128_110327/evaluation.md).

| Approach | Mean NHB error (points) | Within 5 points | HR matches the paper | Cost |
|---|---|---|---|---|
| closed_book | 12.2 | 5 of 12 | 6 of 12 | $0.04 |
| rag | 6.8 | 8 of 12 | 6 of 12 | $0.08 |
| full_context | 5.8 | 8 of 12 | 9 of 12 | $0.16 |
| multi_agent | 6.2 | 7 of 12 | 8 of 12 | $0.16 |

Giving the model the documents roughly halves the error compared with asking from memory. Past that I can't separate the three document-based approaches; the gaps between them are smaller than the spread across repeats on a single trial (ibrutinib under rag ranges from 73.0 to 84.6). The reviewer in multi_agent didn't lower the error, though every one of its quotes checked out verbatim against the evidence, against 15 of 18 for full_context.

Most of the error comes from two places I expected before running anything:

- Enzalutamide is 13.8 points low for every document-based run. The models found the palliation and quality-of-life bonuses, with quotes, but none claimed the tail-of-curve bonus, which needs a survival-curve reading at a given time. Without the documents closed_book missed all three bonuses and came in 34 points low.
- Trastuzumab is 4 points low because the models report HR 0.63 from the abstracts where the paper used 0.59, a figure I couldn't find in any pre-2016 abstract.

Ipilimumab and ibrutinib land within a few points on average, and what's left is toxicity counting, which also explains the run-to-run spread. The folder `runs/20261128_110214` is a one-trial smoke test (ipilimumab, one repeat, 4 cents) I ran first to check the client before paying for the full run.

## How it works now

The models never do arithmetic. They read a fixed set of documents and report the facts the framework needs: which efficacy measure applies, the hazard ratio, each toxicity with its grade band and frequency, and whether there's evidence for each bonus. Each fact comes with a verbatim quote. A small calculator in `scorecard/asco.py` turns those facts into points. Before any model output is scored, the tests check that the calculator reproduces all four published tables exactly.

Every approach fills in the same JSON schema from the same evidence:

| Approach | What the model sees | Calls per trial |
|---|---|---|
| closed_book | Only the trial description. A floor, and a rough test of how much it remembers. | 1 |
| rag | Chunks retrieved by hybrid search (BM25 plus embeddings, LanceDB) | 1 |
| full_context | The whole evidence pool for that trial, 9k to 47k tokens | 1 |
| multi_agent | full_context, then a model from a different provider checks the extraction against the documents | 2 |

The evidence pool is frozen per trial. It holds the PubMed abstracts linked to the trial's registry IDs and published on or before 31 May 2016 (the paper's online date), open-access full text from PubMed Central where the publisher allows it, and the ClinicalTrials.gov results record. Anything that mentions value frameworks or net health benefit is filtered out.

Scoring is deterministic. It reports the NHB error in points, whether the hazard ratio and measure are right, which ingredient (benefit, toxicity or bonus) caused each miss, and whether the quotes actually appear in the evidence. I dropped the LLM judge from v3, because every field has a right answer and model judges tend to favour output that looks like their own ([Panickssery et al. 2024](https://arxiv.org/abs/2404.13076)).

## Running it

You need Python 3.10 or newer. An OpenRouter key is only needed for the real run.

```bash
pip install -r requirements.txt
cp .env.example .env          # add OPENROUTER_API_KEY, and NCBI_EMAIL if you like
python run.py check           # versions, data sources, model IDs, key, cost estimate
python run.py evidence        # downloads the evidence pools, about a minute
python run.py run --mock      # full pipeline with a fake model, free
python run.py run             # the real run
```

`check` looks up the configured models in OpenRouter's live model list, so a retired model fails there and not halfway through a run. It also prints a cost estimate. With the defaults (four approaches, four trials, three repeats) it says about $1.50; the real run on 28 Nov cost $0.44, because the estimate assumes long answers. `MAX_SPEND_USD` (default $5) is a hard stop. To try it cheaply first, `python run.py run --trials ipilimumab_eortc18071 --repeats 1` costs a few cents. Each run writes every raw model response, token count and cost to `runs/<timestamp>/`, along with `evaluation.md`. `python run.py evaluate runs/<timestamp>` re-scores a saved run without calling a model, and `python run.py prompts` writes the exact prompts to `prompts_preview/` if you want to read them first.

Default models (checked again 28 Nov 2026): `google/gemini-3.8-flash` extracts and `anthropic/claude-haiku-5.5` reviews. Both can be changed in `.env`.

## What I'd push back on

Four trials isn't enough to rank anything. I'd read the results as four case studies and look at where each approach goes wrong, not at a headline number. These are the caveats I wrote down before the first run; the first three turned out to explain most of the error.

- Toxicity is the hard part. The framework counts each toxicity in a grade-by-frequency bucket. The published points for ipilimumab (38.5 vs 28) and ibrutinib (27.5 vs 20.5) come from appendix counts that I could rebuild exactly, but trial papers don't always lay out their adverse-event tables that way, and ClinicalTrials.gov records don't give grades at all. For the trastuzumab trial the paper left toxicity blank and scored it as zero, so the schema lets a model say "not assessable".
- The trastuzumab hazard ratio of 0.59 isn't stated in any pre-2016 abstract I could find. The 2005 paper reports a 33% reduction in the risk of death and the 2011 follow-up reports 39%. A model that reads the HR straight from an abstract (it found 0.63) may be reading correctly and still miss the published value.
- The enzalutamide tail-of-curve bonus needs a Kaplan-Meier reading at a specific time point, which text alone rarely gives.
- I expected closed book to do better than it deserves, because these are famous trials published long before the models' training cut-offs. It recalled the hazard ratios for enzalutamide and ibrutinib but not the bonuses, so it was the worst of the four anyway.

## Layout

```
run.py                       command line
scorecard/asco.py            the framework's arithmetic (tested against all four published tables)
scorecard/trials.py          trial descriptions, registry IDs and reference PMIDs, no results
scorecard/gold.py            published values; only the evaluator may import it (a test enforces this)
scorecard/sources.py         PubMed, PMC and ClinicalTrials.gov clients
scorecard/evidence.py        builds and loads the frozen pools
scorecard/retrieval.py       hybrid search for the rag approach
scorecard/approaches.py      the four approaches
scorecard/llm.py             OpenRouter client, spend cap, mock model
scorecard/evaluate.py        deterministic scoring (report.py writes the tables)
tests/                       calculator, leakage, client and end-to-end tests (pytest, no network)
data/evidence_manifest.json  document IDs and hashes for the pools
```

The pool text itself isn't committed, since the abstracts belong to their publishers. The manifest lets you check that a rebuild matches. The old v3 code is out of the tree but still in the git history.

## References

- Schnipper LE, Davidson NE, Wollins DS, et al. Updating the American Society of Clinical Oncology Value Framework: revisions and reflections in response to comments received. J Clin Oncol 2016;34:2925-34.
- Trial papers: Scher HI et al., NEJM 2012 and Fizazi K et al., Lancet Oncol 2014 (AFFIRM); Romond EH et al., NEJM 2005 and Perez EA et al., JCO 2011 (B-31/N9831); Eggermont AM et al., Lancet Oncol 2015 (EORTC 18071); Burger JA et al., NEJM 2015 (RESONATE-2).
- Zheng L et al. Judging LLM-as-a-judge with MT-Bench and Chatbot Arena. NeurIPS 2023.
- Panickssery A, Bowman SR, Feng S. LLM evaluators recognize and favor their own generations. 2024.
- Smit A et al. Should we be going MAD? A look at multi-agent debate strategies for LLMs. 2024.
- Miller E. Adding error bars to evals: a statistical approach to language model evaluations. 2024.


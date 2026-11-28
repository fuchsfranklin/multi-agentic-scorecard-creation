# Evaluation: 20261128_110214

Extractor `google/gemini-3.8-flash`, reviewer `anthropic/claude-haiku-5.5`, 1 repeat(s), 5 calls, $0.0357 spent.

## Summary

NHB error is our score minus the published one, in NHB points. MAE is the mean absolute error over every trial and repeat.

| Approach | Runs (failed) | NHB MAE | within 5 | within 10 | HR exact | measure right | bonus flags right | quotes verbatim | cost |
|---|---|---|---|---|---|---|---|---|---|
| closed_book | 1 (0) | 0.6 | 1/1 | 1/1 | 0/1 | 0/1 | 1/1 | 0/0 | $0.0032 |
| full_context | 1 (0) | 7.6 | 0/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | $0.0141 |
| multi_agent | 1 (0) | 1.0 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | $0.0077 |
| rag | 1 (0) | 4.0 | 1/1 | 1/1 | 0/1 | 0/1 | 1/1 | 1/1 | $0.0107 |

## Mean NHB error by trial (spread across repeats in brackets)

| Approach | Ipilimumab (gold 17.4) |
|---|---|
| closed_book | +0.6 (0.0) |
| full_context | +7.6 (0.0) |
| multi_agent | +1.0 (0.0) |
| rag | +4.0 (0.0) |

## Where the error came from (each run)

| Trial | Approach | Rep | NHB | error | HR | CB err | tox err | bonus err |
|---|---|---|---|---|---|---|---|---|
| Ipilimumab | closed_book | 0 | 18.0 | +0.6 | 0.72 | +3.0 | -2.4 | +0.0 |
| Ipilimumab | full_context | 0 | 25.0 | +7.6 | 0.75 | +0.0 | +7.6 | +0.0 |
| Ipilimumab | multi_agent | 0 | 18.4 | +1.0 | 0.75 | +0.0 | +1.0 | +0.0 |
| Ipilimumab | rag | 0 | 21.4 | +4.0 | 0.72 | +3.0 | +1.0 | +0.0 |

Four trials is a very small test set. Read these as case studies, not as a ranking.

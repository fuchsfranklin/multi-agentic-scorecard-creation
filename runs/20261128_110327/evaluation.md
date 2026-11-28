# Evaluation: 20261128_110327

Extractor `google/gemini-3.8-flash`, reviewer `anthropic/claude-haiku-5.5`, 3 repeat(s), 60 calls, $0.4418 spent.

## Summary

NHB error is our score minus the published one, in NHB points. MAE is the mean absolute error over every trial and repeat.

| Approach | Runs (failed) | NHB MAE | within 5 | within 10 | HR exact | measure right | bonus flags right | quotes verbatim | cost |
|---|---|---|---|---|---|---|---|---|---|
| closed_book | 12 (0) | 12.2 | 5/12 | 8/12 | 6/12 | 9/12 | 9/12 | 0/0 | $0.0438 |
| full_context | 12 (0) | 5.8 | 8/12 | 9/12 | 9/12 | 12/12 | 9/12 | 15/18 | $0.1569 |
| multi_agent | 12 (0) | 6.2 | 7/12 | 9/12 | 8/12 | 11/12 | 9/12 | 18/18 | $0.1565 |
| rag | 12 (0) | 6.8 | 8/12 | 9/12 | 6/12 | 9/12 | 9/12 | 17/18 | $0.0846 |

## Mean NHB error by trial (spread across repeats in brackets)

| Approach | Enzalutamide (gold 70.8) | Trastuzumab (gold 41.0) | Ipilimumab (gold 17.4) | Ibrutinib (gold 77.2) |
|---|---|---|---|---|
| closed_book | -34.1 (0.8) | -9.7 (5.0) | +1.5 (1.6) | +2.3 (7.4) |
| full_context | -13.8 (0.0) | -4.0 (0.0) | +3.2 (6.6) | +1.6 (5.6) |
| multi_agent | -13.8 (0.0) | -5.3 (4.0) | +2.0 (3.0) | +3.7 (8.4) |
| rag | -13.8 (0.0) | -4.0 (0.0) | +4.0 (0.0) | +2.4 (11.6) |

## Where the error came from (each run)

| Trial | Approach | Rep | NHB | error | HR | CB err | tox err | bonus err |
|---|---|---|---|---|---|---|---|---|
| Enzalutamide | closed_book | 0 | 37.0 | -33.8 | 0.63 | +0.0 | +2.2 | -36.0 |
| Enzalutamide | closed_book | 1 | 37.0 | -33.8 | 0.63 | +0.0 | +2.2 | -36.0 |
| Enzalutamide | closed_book | 2 | 36.2 | -34.6 | 0.63 | +0.0 | +1.4 | -36.0 |
| Enzalutamide | full_context | 0 | 57.0 | -13.8 | 0.63 | +0.0 | +2.2 | -16.0 |
| Enzalutamide | full_context | 1 | 57.0 | -13.8 | 0.63 | +0.0 | +2.2 | -16.0 |
| Enzalutamide | full_context | 2 | 57.0 | -13.8 | 0.63 | +0.0 | +2.2 | -16.0 |
| Enzalutamide | multi_agent | 0 | 57.0 | -13.8 | 0.63 | +0.0 | +2.2 | -16.0 |
| Enzalutamide | multi_agent | 1 | 57.0 | -13.8 | 0.63 | +0.0 | +2.2 | -16.0 |
| Enzalutamide | multi_agent | 2 | 57.0 | -13.8 | 0.63 | +0.0 | +2.2 | -16.0 |
| Enzalutamide | rag | 0 | 57.0 | -13.8 | 0.63 | +0.0 | +2.2 | -16.0 |
| Enzalutamide | rag | 1 | 57.0 | -13.8 | 0.63 | +0.0 | +2.2 | -16.0 |
| Enzalutamide | rag | 2 | 57.0 | -13.8 | 0.63 | +0.0 | +2.2 | -16.0 |
| Ibrutinib | closed_book | 0 | 82.8 | +5.6 | 0.16 | +0.0 | +5.6 | +0.0 |
| Ibrutinib | closed_book | 1 | 80.4 | +3.2 | 0.16 | +0.0 | +3.2 | +0.0 |
| Ibrutinib | closed_book | 2 | 75.4 | -1.8 | 0.16 | +0.0 | -1.8 | +0.0 |
| Ibrutinib | full_context | 0 | 82.2 | +5.0 | 0.16 | +0.0 | +5.0 | +0.0 |
| Ibrutinib | full_context | 1 | 76.6 | -0.6 | 0.16 | +0.0 | -0.6 | +0.0 |
| Ibrutinib | full_context | 2 | 77.6 | +0.4 | 0.16 | +0.0 | +0.4 | +0.0 |
| Ibrutinib | multi_agent | 0 | 86.0 | +8.8 | 0.16 | +0.0 | +8.8 | +0.0 |
| Ibrutinib | multi_agent | 1 | 77.6 | +0.4 | 0.16 | +0.0 | +0.4 | +0.0 |
| Ibrutinib | multi_agent | 2 | 79.2 | +2.0 | 0.16 | +0.0 | +2.0 | +0.0 |
| Ibrutinib | rag | 0 | 73.0 | -4.2 | 0.16 | +0.0 | -4.2 | +0.0 |
| Ibrutinib | rag | 1 | 84.6 | +7.4 | 0.16 | +0.0 | +7.4 | +0.0 |
| Ibrutinib | rag | 2 | 81.2 | +4.0 | 0.16 | +0.0 | +4.0 | +0.0 |
| Ipilimumab | closed_book | 0 | 18.0 | +0.6 | 0.72 | +3.0 | -2.4 | +0.0 |
| Ipilimumab | closed_book | 1 | 19.0 | +1.6 | 0.72 | +3.0 | -1.4 | +0.0 |
| Ipilimumab | closed_book | 2 | 19.6 | +2.2 | 0.72 | +3.0 | -0.8 | +0.0 |
| Ipilimumab | full_context | 0 | 25.0 | +7.6 | 0.75 | +0.0 | +7.6 | +0.0 |
| Ipilimumab | full_context | 1 | 18.4 | +1.0 | 0.75 | +0.0 | +1.0 | +0.0 |
| Ipilimumab | full_context | 2 | 18.4 | +1.0 | 0.75 | +0.0 | +1.0 | +0.0 |
| Ipilimumab | multi_agent | 0 | 18.4 | +1.0 | 0.75 | +0.0 | +1.0 | +0.0 |
| Ipilimumab | multi_agent | 1 | 18.4 | +1.0 | 0.75 | +0.0 | +1.0 | +0.0 |
| Ipilimumab | multi_agent | 2 | 21.4 | +4.0 | 0.72 | +3.0 | +1.0 | +0.0 |
| Ipilimumab | rag | 0 | 21.4 | +4.0 | 0.72 | +3.0 | +1.0 | +0.0 |
| Ipilimumab | rag | 1 | 21.4 | +4.0 | 0.72 | +3.0 | +1.0 | +0.0 |
| Ipilimumab | rag | 2 | 21.4 | +4.0 | 0.72 | +3.0 | +1.0 | +0.0 |
| Trastuzumab | closed_book | 0 | 33.0 | -8.0 | 0.67 | -8.0 | -0.0 | +0.0 |
| Trastuzumab | closed_book | 1 | 33.0 | -8.0 | 0.67 | -8.0 | -0.0 | +0.0 |
| Trastuzumab | closed_book | 2 | 28.0 | -13.0 | 0.67 | -8.0 | -5.0 | +0.0 |
| Trastuzumab | full_context | 0 | 37.0 | -4.0 | 0.63 | -4.0 | +0.0 | +0.0 |
| Trastuzumab | full_context | 1 | 37.0 | -4.0 | 0.63 | -4.0 | +0.0 | +0.0 |
| Trastuzumab | full_context | 2 | 37.0 | -4.0 | 0.63 | -4.0 | +0.0 | +0.0 |
| Trastuzumab | multi_agent | 0 | 37.0 | -4.0 | 0.63 | -4.0 | +0.0 | +0.0 |
| Trastuzumab | multi_agent | 1 | 37.0 | -4.0 | 0.63 | -4.0 | +0.0 | +0.0 |
| Trastuzumab | multi_agent | 2 | 33.0 | -8.0 | 0.67 | -8.0 | +0.0 | +0.0 |
| Trastuzumab | rag | 0 | 37.0 | -4.0 | 0.63 | -4.0 | +0.0 | +0.0 |
| Trastuzumab | rag | 1 | 37.0 | -4.0 | 0.63 | -4.0 | +0.0 | +0.0 |
| Trastuzumab | rag | 2 | 37.0 | -4.0 | 0.63 | -4.0 | +0.0 | +0.0 |

Four trials is a very small test set. Read these as case studies, not as a ranking.

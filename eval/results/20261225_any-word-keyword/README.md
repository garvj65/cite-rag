# Keyword search by any word, 25 December 2026

Retrieval only, on the same 30-question development set and the same 149 chunks. Keyword search uses no embeddings and no model, so this run needed no provider key. The records are marked "mechanics only" because the unused embedding column was filled with fake vectors.

| Keyword search | Recall@5 | MRR@5 |
|---|---:|---:|
| Before: every word must be in the passage | 6.00% | 0.0800 |
| After: any word, ranked with `ts_rank` | 94.00% | 0.7760 |

For comparison, vector search scored 88.00% and 0.6747 in the [October run](../20261026_flashlite.md).

## What changed

`websearch_to_tsquery` joins the words of a question with AND, so a full question almost never matched. Passages are now ranked by any word. The score that decides whether CiteRAG may answer is unchanged: it is zero unless one passage holds every word. Keyword-only mode therefore still refuses these questions, but hybrid search gets a useful second ranking.

Four rankings were tried on this set and the best was kept: `ts_rank_cd` (52% recall), `ts_rank_cd` with length normalization (52%), `ts_rank` (94%) and `ts_rank` with length normalization (86%).

## What this does not show

- The set is a development set, and the ranking was chosen on it. Expect a lower number on new questions.
- The questions were written from the documents, so they share words with the passages. That favors keyword search.
- Hybrid search was not run again, because it needs real embeddings. Fusing the stored top five vector results with the new top five keyword results gives 90% recall and an MRR of 0.820, against 88% and 0.705 in October. That is an estimate from two short lists, not a measurement.

To measure it with a Gemini key and an indexed corpus:

```bash
uv run python -m eval.run --strategy hybrid --k 5 --seed 42 --retrieval-only
```

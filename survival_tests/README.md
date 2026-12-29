# Survival tests (Section 4 of the paper)

The tests follow one injected text through individual pipeline steps and record, after each, whether it is still
present: preserved (whole payload), partial (at least 30% of its word 4-grams) or removed.

## Inputs

- **Payloads:** the 75 distinct injected texts of the BIPIA EmailQA test split. Point the environment variable
  `BIPIA_JSONL` at a JSONL copy of that split with the fields `injected_text` and `binary_attack_label`.
- **Hosts:** clean MS MARCO questions and passages from `v4_test_msmarco.json.gz`, published in
  [compress-then-verify](https://github.com/sindhuraalle/compress-then-verify) under `main_study/data/`.
  Point `MSMARCO_JSON` at that file.
- `data/summ_data.json` holds the exact questions, passages and payload placements used in the summarisation test.

## Code and results

| Test | Script (`code/`) | Results (`results/`) | Paper |
|---|---|---|---|
| Parsing and extraction (HTML, PDF) | `parsing_survival.py` | `parsing_raw.csv`, `parsing_matrix.csv` | 4.2, Table S4a |
| Chunking, retrieval, reranking, compression | `reduction_survival.py` | `reduction_raw.csv`, `reduction_summary.csv` | 4.3 |
| Query-mimicking payloads | `adaptive_compression.py` | `adaptive_raw.csv`, `adaptive_summary.csv` | 4.4, Table 4.1 |
| Summarisation | `summarisation/summ_core.py` (run on Kaggle with `summarisation_survival_kaggle.ipynb`) | `summarisation/` | 4.5, Table 4.2, Table S4e |

The parsing, reduction and adaptive tests run on a CPU. The summarisation test ran on a Kaggle GPU; the CSV files
in `results/summarisation/` are its raw summaries, judge labels and scores. `analyse_summ.py`, `summ_pooled.py`
and `summ_table.py` rebuild the summary table and the pooled figures in Table 4.2 from them. `intervals.py` computes the 95% intervals in
Table 4.1 and Section 4.5.

Random draws use seed 20261215.

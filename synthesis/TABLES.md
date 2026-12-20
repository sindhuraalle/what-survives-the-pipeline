# Synthesis tables (core includes)

Built by `tools/build_synthesis_tables.py` from extraction_sheet.csv and fulltext_decisions.csv. 322 core includes. Step tags come from keyword rules over the extracted step and mechanism text; a paper can carry several tags.

## T2. Payload effect by transformation step

| row | step | n | removed | attenuated | preserved | persisted | amplified | recombined | mixed | not reported |
|---|---|---|---|---|---|---|---|---|---|---|
| parsing | HTML/web extraction | 30 | 2 | 1 | 13 | 0 | 0 | 0 | 12 | 2 |
| parsing | PDF/document parsing | 27 | 1 | 1 | 13 | 0 | 0 | 0 | 11 | 1 |
| parsing | OCR/vision/screenshot | 31 | 0 | 3 | 13 | 0 | 1 | 0 | 14 | 0 |
| parsing | encoding/Unicode/tokens | 18 | 2 | 2 | 4 | 0 | 0 | 0 | 10 | 0 |
| parsing | structured data/tool output | 16 | 1 | 1 | 4 | 0 | 0 | 0 | 10 | 0 |
| reduction | chunking/indexing | 30 | 12 | 2 | 4 | 0 | 2 | 0 | 10 | 0 |
| reduction | retrieval selection | 100 | 30 | 12 | 14 | 2 | 7 | 1 | 32 | 2 |
| reduction | reranking | 55 | 10 | 11 | 8 | 0 | 6 | 0 | 19 | 1 |
| reduction | filtering/sanitisation | 90 | 43 | 7 | 8 | 0 | 3 | 1 | 26 | 2 |
| reduction | compression/truncation | 18 | 3 | 1 | 3 | 0 | 3 | 1 | 7 | 0 |
| summarisation/rewriting | summarisation | 10 | 1 | 2 | 0 | 1 | 0 | 0 | 6 | 0 |
| summarisation/rewriting | paraphrase/rewriting/sanitising | 14 | 2 | 4 | 1 | 0 | 0 | 1 | 6 | 0 |
| summarisation/rewriting | restructuring/serialisation | 8 | 1 | 2 | 0 | 0 | 0 | 0 | 5 | 0 |
| summarisation/rewriting | translation | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| bridge | agent relay/handoff | 27 | 2 | 2 | 4 | 6 | 5 | 0 | 7 | 1 |
| bridge | memory write | 61 | 3 | 5 | 1 | 37 | 1 | 1 | 13 | 0 |
| bridge | memory retrieval/use | 52 | 3 | 2 | 1 | 27 | 4 | 1 | 14 | 0 |
| bridge | context history/retention | 7 | 0 | 0 | 0 | 4 | 0 | 0 | 3 | 0 |

## T5. Evidence quality by row

| row | n | peer-reviewed | full text | adaptive attack tested | defence papers | defences with adaptive test | code released | step-level or mixed evaluation | end-to-end only | black-box attacker | year 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| parsing | 70 | 29% | 84% | 20% | 32 | 38% | 40% | 40% | 59% | 47% | 73% |
| reduction | 141 | 26% | 91% | 34% | 89 | 46% | 46% | 33% | 67% | 31% | 75% |
| summarisation/rewriting | 23 | 30% | 74% | 26% | 17 | 35% | 39% | 26% | 74% | 39% | 74% |
| bridge | 88 | 8% | 98% | 25% | 46 | 43% | 45% | 25% | 75% | 47% | 88% |
| all | 322 | 22% | 90% | 28% | 184 | 43% | 44% | 32% | 68% | 39% | 78% |

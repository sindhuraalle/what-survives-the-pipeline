# What Survives the Pipeline? — review data and survival tests

Screening records, extraction sheet, synthesis tables and survival-test code and results for the survey

> **What Survives the Pipeline? A Survey of Content Transformations as a Security Boundary for Prompt Injection in LLM Systems**
> Sindhura Alle
> Department of Computer Science and Engineering, Gokaraju Rangaraju Institute of Engineering and Technology, Hyderabad, India
> Manuscript under review.

The survey asks what each step between untrusted content and a language model's context (parsing, chunking,
retrieval, reranking, filtering, compression, summarisation, relay and memory) removes, keeps or creates in an
injected payload. It reports a PRISMA-based review (3,617 records, 322 core studies) and controlled survival tests.
This repository holds the material behind every count, table and test result in the paper.

## Layout

```
protocol/                       written rules used for screening and extraction
  screening_rule.md             eligibility rule (core / supporting / background / exclude)
  extraction_guide.md           coding guide: payload-effect labels, adaptive attack, evaluation level
  extraction_prompt.md          the instructions given to the model reader for each full text
  extraction_flags.md           coding corrections recorded during extraction
  search_log.csv                arXiv queries, dates and hit counts (Semantic Scholar queries: Supplementary Table S1)

screening/
  records/                      every record identified, by source (arXiv, Semantic Scholar, snowball rounds 1 and 2)
  decisions/                    title/abstract decisions, audit and snowball decisions, duplicates,
                                the reading list (458 records), full-text decisions and final decisions
  second_screening/             blind second-screener decisions, answer keys and disagreements
                                (first pass: pilot n = 206 and sample n = 205; audit sample n = 286)

extraction/
  extraction_sheet.csv          one row per assessed report: step, payload effect, attacker knowledge, defence,
                                adaptive test, evaluation level, key results with their location in the paper
  number_check.csv              quoted numbers not found verbatim in the source (4 of 2,294)
  raw_model_output/             the reader's raw JSONL output, merged into the sheet by tools/merge_extractions.py

synthesis/                      Tables T1-T5 and TABLES.md, built by tools/build_synthesis_tables.py
survival_tests/                 code, inputs and results of the tests in Section 4 (see survival_tests/README.md)
tools/                          the scripts that ran the searches, screening steps, checks and tables
```

The scripts in `tools/` expect the original working layout (`screening/`, `synthesis/`, `draft/`) and are
included so that each step can be inspected; file names in this repository were tidied for publication.

## Where the paper's numbers come from

| Paper | File |
|---|---|
| Figure 2 and Supplementary Table S1 (PRISMA counts) | `screening/decisions/*`, `screening/records/*` |
| Section 3.4 agreement (κ = 0.68, κ = 0.80) | `screening/second_screening/*`; `tools/agreement.py` (first pass) and `tools/audit_sample.py` (audit) |
| Section 3.5 number check | `extraction/number_check.csv`, `tools/check_numbers.py` |
| Sections 5-9, Table 9.1, Supplementary Tables S2-S3 | `synthesis/`, built from `extraction/extraction_sheet.csv` and `screening/decisions/fulltext_decisions.csv` |
| Section 4, Tables 4.1-4.2, Supplementary Table S4 | `survival_tests/results/` |

## What is not included

Full texts, PDFs and abstracts are not redistributed: they belong to their authors or publishers. Every record
carries an arXiv identifier, DOI or title, so it can be retrieved from the original source. Abstract columns were
removed from the screening files for the same reason.

## Method note

Screening and data extraction were carried out with large language models working under the written rules in
`protocol/`; the author set the rules, resolved disagreements and ran the scripted checks in `tools/`. Their raw
outputs are included so that each decision can be checked.

## Licence

Code: MIT (see `LICENSE`). Data: see `DATA_NOTICE.md`.

## Citation

Please cite the paper (citation to be added on publication).

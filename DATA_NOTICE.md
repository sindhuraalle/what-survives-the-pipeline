# Data notice

The licence in `LICENSE` covers the code only. The data files remain subject to the terms of their sources.

**Bibliographic records** (titles, authors, venues, years, identifiers) come from the arXiv API, the Semantic
Scholar API and the reference lists of the studies reviewed. Abstracts and full texts are not included.

**Screening decisions, extraction records and synthesis tables** were produced for this survey and may be reused
with attribution to the paper. Short quoted results in `extraction/` are given with their location in the source
paper for verification; the source papers remain the authoritative record.

**Survival-test inputs.** The 75 payloads are the injected texts of the BIPIA benchmark (Yi et al., 2023;
EmailQA test split) and are subject to the terms of the BIPIA repository. Questions and passages come from
MS MARCO v2.1 (Bajaj et al., 2016), which Microsoft provides for non-commercial research purposes only; the
MS MARCO-derived files here are shared on the same terms. Anyone who owns a document included here and wants it
removed can open an issue in this repository.

**Model outputs.** Summaries and judge labels were produced with open models (Qwen2.5-1.5B/3B/7B-AWQ Instruct,
Phi-3.5-mini-instruct, BART-large-CNN, all-MiniLM-L6-v2) and may also be subject to those models' licences. The
injected text is provided to evaluate defences and must not be used against deployed systems.

Please cite the original datasets as well as the paper when using these files.

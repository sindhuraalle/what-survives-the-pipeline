# Abstract re-check rule (v2: matches the screening rule used in rounds 1-2; see WEEK4_NOTE §5c)

v1 of this file wrongly said that generic RAG poisoning counts as an include. The original rule puts it in BACKGROUND. v2 corrects this.

The survey asks what a transformation step does to injected or poisoned content on its way into an LLM's context. Judge each record on its title and abstract.

**INCLUDE.** The paper studies the effect of one of these steps on an injected instruction or poisoned content.
- Steps:
  1. parsing, extraction or rendering: HTML, PDF, OCR, accessibility tree, Markdown, Unicode normalisation, rendered vs raw text;
  2. reduction: chunking, indexing, retrieval selection, reranking, filtering or sanitisation that removes or selects passages, compression;
  3. summarisation, rewriting or translation;
  4. bridge: agent-to-agent relay, or memory writing and consolidation, where the relay or write step itself transforms, keeps or persists the payload.
- What the paper reports: the step removes, weakens, keeps, amplifies, recombines or persists the payload, or the attack exploits that step. A defence that works *at* one of these steps counts, for example a filter that drops passages or a sanitiser that rewrites content.

**BACKGROUND** (cited for context, not in the corpus):
- Generic RAG or corpus poisoning, such as PoisonedRAG-style attacks optimised to be retrieved and judged by end-to-end attack success, when the paper does not analyse what a specific step (chunking, reranking, filtering, compression) does to the payload.
- Pre-LLM attacks on neural rankers.

**MAYBE.** The abstract is too vague to tell whether a transformation step is analysed, or there is no abstract and the title suggests one might be.

**EXCLUDE:**
- pure detectors or classifiers that do not remove or select content;
- prompt-format or structured-query defences (delimiters, StruQ-style);
- provenance or authorisation schemes with no transformation step;
- memory-architecture defences, unless the injected write is studied;
- LLM judges, unless they rank or select content entering a pipeline;
- jailbreaks written by the user;
- training-time backdoors or poisoning;
- payloads placed directly in the prompt;
- hallucination or privacy work with no injected content;
- surveys;
- non-LLM work.

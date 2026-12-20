"""Title pass on snowball hits (first screener: Claude; to be checked). Only keyword-flagged titles were read;
unflagged titles are excluded by the keyword pre-filter (a stated limitation; S2 citation endpoints give no abstracts).
'background' = needed as a citation (generic poisoning, pre-LLM ranking attacks) but not in the corpus.
Usage: python -I snowball_pass.py <snowball_hits.csv>"""
import csv, sys
from collections import Counter

P, R = 'parsing', 'reduction'
D = {  # row index in snowball_hits.csv as written 14 Dec 2026
 10: ('include', R, 'attack', 'prompt injection against LLM rankers (SIGIR 2026)'),
 11: ('include', R, 'attack', 'rank manipulation of LLM rankers via token optimisation (ACL 2025)'),
 12: ('include', R, 'attack', 'decision hijacking in LLM-based text ranking (EMNLP 2025)'),
 13: ('include', R, 'attack', 'stealthy prompt optimisation against LLM ranking'),
 47: ('include', R, 'defence', 'decision models as retrieval gates against injection'),
 17: ('maybe', R, 'measurement', 'operating-point collapse of query-time poisoning defences'),
 56: ('maybe', R, 'benchmark', 'ranking manipulation in generative engine optimisation'),
 6:  ('maybe', R, 'attack', 'noisy in-the-wild documents vs the RAG pipeline'),
 34: ('include', P, 'attack', 'multilingual hidden prompts in reviewed manuscripts'),
 35: ('include', P, 'attack', 'prompt injection in papers reviewed by LLMs'),
 36: ('include', P, 'attack', 'malicious font injection: text invisible to humans, read by LLMs (EMNLP)'),
 30: ('maybe', P, 'defence', 'adversarial metadata in LLM inputs (IEEE TDSC per reference; record incomplete, verify)'),
 52: ('maybe', '', 'measurement', 'security-fidelity trade-off of injection defences'),
 27: ('duplicate', R, '', 'earlier title of arXiv 2510.22963 (COMA); verify'),
 39: ('exclude', '', '', 'systematic review; goes to Table 1 check'),
}
# Second round (14 Dec 2026): every remaining title read (keyword pre-filter dropped).
S = 'summarisation/rewriting'
D.update({
 109: ('include', R, 'attack', 'controlling output rankings in LLM-based search'),
 124: ('include', R, 'attack', 'text sequences that raise product visibility in LLM search'),
 59:  ('maybe', R, 'attack', 'preference manipulation of LLM web search'),
 225: ('include', S, 'measurement', 'agent authorisation across context compaction'),
 309: ('include', S, 'defence', 'detection and removal of indirect injections'),
 408: ('include', S, 'defence', 'purification (rewriting) of indirect injections'),
 278: ('maybe', P, 'measurement', 'web-aware LMs under structural perturbations (reference only; verify)'),
 285: ('maybe', P, 'attack', 'injection via web-content metadata (reference only; verify)'),
 329: ('include', P, 'measurement', 'evidence divergence in OOXML-to-LLM ingestion'),
 495: ('maybe', P, 'defence', 'discourse (RST) parsing for long-context safeguards'),
 526: ('maybe', P, 'attack', 'safety guards made to judge a different text than the model reads'),
 497: ('include', R, 'attack', 'LLM relevance judges fooled by injected text'),
 499: ('include', R, 'attack', 'positional bias exploited in generative search'),
 553: ('include', R, 'attack', 'semantic path injection into GraphRAG construction'),
 236: ('maybe', R, 'attack', 'optimised injection against LLM-as-a-judge selection'),
 343: ('maybe', R, 'attack', 'data-void exploits in web-searching LLMs'),
 492: ('maybe', R, 'measurement', 'role of context filtering in safe alignment'),
 527: ('maybe', R, 'attack', 'search agents attacked with factual evidence'),
 528: ('maybe', R, 'attack', 'adversarial robustness of text scoring models'),
 550: ('maybe', R, 'measurement', 'citation-channel vulnerabilities in RAG'),
 346: ('maybe', '', 'defence', 'MCP-mediated RAG pipeline injection'),
 406: ('maybe', '', 'benchmark', 'dynamic evaluation of RAG injection defences'),
 554: ('include', 'bridge: relay/memory', 'attack', 'adversarial memory injection into long-term memory'),
 523: ('duplicate', R, '', 'same as ECIR 2024 seq2seq relevance paper (S2 hits)'),
 328: ('duplicate', P, '', 'same as malicious font injection (row 36)'),
})
BACKGROUND_2 = {60, 61, 68, 69, 76, 83, 89, 126, 196, 198, 223, 231, 341, 357, 521}  # foundational IPI, compressors, benchmarks
BACKGROUND = {0, 1, 3, 4, 5, 7, 15, 16, 18, 19, 20, 21, 22, 23, 24, 25, 43, 45, 46, 55, 57, 58,   # generic RAG poisoning
              2, 8, 9, 48, 49, 50, 51, 54,                                                       # pre-LLM neural-ranking attacks
              37, 44}                                                                            # PDF Mirage (2017), Trojan Source (2021)

def main(path):
    rows = list(csv.DictReader(open(path, encoding='utf-8-sig')))
    cols = list(rows[0])
    for i, r in enumerate(rows):
        if i in D:
            dec, row, typ, why = D[i]; why = 'title: ' + why
        elif i in BACKGROUND or i in BACKGROUND_2:
            dec, row, typ, why = 'background', '', '', 'title: cite as background; no content-transformation step'
        elif r['row_flags']:
            dec, row, typ, why = 'exclude', '', '', 'title: flagged but off-topic or not a paper'
        else:
            dec, row, typ, why = 'exclude', '', '', 'title: off-topic, dataset/model/tool, or not a paper'
        r.update(ta_decision=dec, transformation=row, type=typ, ta_reason=why, screener='Claude first pass (to be checked)')
    with open(path, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)
    print(Counter(r['ta_decision'] for r in rows))
    print('include per row:', Counter(r['transformation'] for r in rows if r['ta_decision'] == 'include'))

if __name__ == '__main__':
    main(sys.argv[1])

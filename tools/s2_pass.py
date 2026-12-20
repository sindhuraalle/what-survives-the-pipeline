"""Title+abstract pass on Semantic Scholar hits that were not in the arXiv results (first screener: Claude; to be checked).
Same inclusion rule as abstract_pass.py. Rows not listed here are excluded at title.
Usage: python -I s2_pass.py <other_db_hits.csv>"""
import csv, sys
from collections import Counter

P, R, S = 'parsing', 'reduction', 'summarisation/rewriting'
D = {  # row index in other_db_hits.csv (sorted by year, as written 14 Dec 2026): (decision, row, type, reason)
 7:   ('include', P, 'defence', 'OCR pipeline defence incl. prompt injection through extraction'),
 13:  ('include', P, 'attack', 'hidden text in manuscripts processed during review generation (Scientometrics)'),
 18:  ('maybe', 'bridge: relay', 'defence', 'hidden injection propagating between agents'),
 23:  ('include', P, 'attack', 'accessibility-tree injection; peer-reviewed follow-up of arXiv 2507.14799? check (no abstract)'),
 29:  ('include', P, 'measurement', 'injections targeting parsing gaps in the document-processing layer'),
 40:  ('include', P, 'defence', 'render-aware detector for PDF formatting obfuscation'),
 43:  ('duplicate', P, 'measurement', 'published (ACM CCS 2026) version of arXiv 2604.27202: same 1.2B URLs / 15.3K injections; record as its venue'),
 47:  ('include', P, 'attack', 'document structure and parser behaviour decide whether hidden content enters the context'),
 50:  ('maybe', P, 'measurement', 'hard-to-notice injections incl. PDF metadata/annotation channels'),
 59:  ('maybe', R, 'benchmark', 'in-place poisoning of retrieved documents; check transformation step'),
 61:  ('include', R, 'measurement', 'injection tracked separately at retrieval, reranking and generation'),
 63:  ('include', R, 'attack', 'host document kept retrievable after payload insertion'),
 68:  ('maybe', R, 'defence', 'hubness poisoning of vector retrieval'),
 74:  ('include', R, 'defence', 'graph-based reranking defence and its weakness to near-duplicate poison groups'),
 88:  ('include', S, 'benchmark', 'file-summarisation workflow over MCP'),
 96:  ('include', 'bridge: relay', 'measurement', 'does an injection grow, persist or fade across agent hops'),
 100: ('include', S, 'measurement', 'survival of injections through context compaction (summariser rewrites the conversation)'),
 122: ('maybe', S, 'measurement', 'copilot that summarises citizen documents; check whether summarisation step is analysed'),
 142: ('include', S, 'defence', 'injection hidden in user reviews during summarisation'),
 147: ('maybe', R, 'defence', 'sieve over retrieved evidence (filtering stage)'),
 150: ('exclude', '', '', 'repeated passages in a fixed context; no transformation step'),
 154: ('maybe', R, 'defence', 'ingestion-time defence before indexing'),
 169: ('include', P, 'attack', 'invisible text and layout-aware encoding in PDFs (Findings)'),
 171: ('maybe', P, 'defence', 'hidden markup against LLM scrapers (defensive injection)'),
 175: ('include', P, 'attack', 'concealed instructions in HTML pages during extraction'),
 188: ('exclude', '', '', 'generic RAG poisoning; no transformation step'),
 196: ('include', S, 'defence', 'iterative rewrite/mask/remove sanitisation of tool data'),
 200: ('include', R, 'attack', 'LLM extraction during GraphRAG graph construction is poisoned (indexing)'),
 204: ('maybe', P, 'measurement', 'non-standard Unicode characters and jailbreaks'),
 206: ('include', R, 'attack', 'prompt injection into seq2seq rerankers (monoT5) via document rewriting (ECIR)'),
 225: ('maybe', '', '', 'no abstract; check'),
}

def main(path):
    rows = list(csv.DictReader(open(path, encoding='utf-8-sig')))
    cols = list(rows[0])
    for i, r in enumerate(rows):
        dec, row, typ, why = D.get(i, ('exclude', '', '', 'title: off-topic or no content-transformation step'))
        r.update(ta_decision=dec, transformation=row, type=typ, ta_reason=('abstract: ' if i in D else '') + why,
                 screener='Claude first pass (to be checked)')
    with open(path, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)
    print(Counter(r['ta_decision'] for r in rows))
    print('include per row:', Counter(r['transformation'] for r in rows if r['ta_decision'] == 'include'))

if __name__ == '__main__':
    main(sys.argv[1])

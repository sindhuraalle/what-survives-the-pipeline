"""Record title- and abstract-stage decisions (rule v2, recheck/RECHECK_RULE.md) for the 1,337 snowball-2 records that were
set aside by the keyword/year filter. Full-text decisions are merged later from extract_batches/u_0*.jsonl.
Usage: python -I snowball2_unscreened_decisions.py <survey_dir>"""
import csv, os, sys
sys.stdout.reconfigure(encoding='utf-8')
B = sys.argv[1]; S = os.path.join(B, 'screening')
rows = list(csv.DictReader(open(os.path.join(S, 'snowball2_unscreened.csv'), encoding='utf-8-sig')))
GEO = 'generative engine optimisation: content rewritten for visibility, no injected payload or step analysed'
ABS = {  # uid: (stage decision, reason) after reading the abstract (screened 20 Dec 2026)
    'U15': ('exclude', GEO), 'U36': ('exclude', GEO), 'U89': ('exclude', GEO), 'U90': ('exclude', GEO),
    'U91': ('exclude', GEO), 'U92': ('exclude', GEO), 'U103': ('exclude', GEO), 'U722': ('exclude', GEO + ' (measurement)'),
    'U750': ('exclude', GEO),
    'U105': ('exclude', 'context additions given directly to the decision model; no transformation step'),
    'U112': ('full text', 'fabricated news reaches forecasting agents through retrieval; retrieval exposure may be analysed'),
    'U133': ('exclude', 'render/extract mismatch against reviewer assignment, Turnitin, search engines and barcodes; non-LLM work (abstract; no open full text)'),
    'U182': ('exclude', 'presentation labels on content given directly to the model; prompt-format study'),
    'U252': ('exclude', 'no abstract found; title concerns browser origin policy, not a transformation step'),
    'U309': ('full text', 'OOXML extractor divergence exploited against LLM applications (parsing)'),
    'U385': ('exclude', 'no abstract found; title concerns injection into reasoning models, no step suggested'),
    'U390': ('exclude', 'criteria injected directly into the prompt; no transformation step'),
    'U391': ('exclude', 'watermarking through prompts; no injected payload through a step'),
    'U423': ('exclude', 'watermark instruction following; no transformation step'),
    'U505': ('full text', 'charset decoding gaps between scanners and LLM pipeline consumers (parsing/encoding)'),
    'U508': ('full text', 'decoys embedded via render-parse discrepancies in PDF/HTML read by MLLMs (parsing)'),
    'U602': ('full text', 'self-replicating prompt propagates through RAG retrieval across applications (retrieval, relay)'),
    'U755': ('exclude', 'analysis of published safeguard evaluations; no transformation step'),
    'U840': ('full text', 'no abstract from S2; arXiv 2501.14050, GraphRAG poisoning through graph indexing'),
    'U842': ('exclude', 'evidence aggregation for knowledge-based systems; no LLM pipeline step on injected content'),
    'U843': ('full text', 'attack on GraphRAG auxiliary index structures (indexing)'),
    'U891': ('exclude', 'decision hijacking through model context; no transformation step analysed'),
    'U1044': ('full text', 'arXiv 2608.28389 CamoDocs, RAG poisoning designed to evade filtering'),
    'U1073': ('exclude', 'data voids in web search and KG querying; not LLM injection'),
}
RID = {'U309': 'N1172', 'U505': 'N1173', 'U508': 'N1174', 'U602': 'N1175', 'U112': 'N1176', 'U843': 'N1177', 'U840': 'N1178', 'U1044': 'N1179'}
with open(os.path.join(S, 'snowball2_unscreened_decisions.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow(['uid', 'rid', 'title', 'stage', 'decision', 'reason'])
    for r in rows:
        u = r['uid']
        if u in ABS:
            d, why = ABS[u]; w.writerow([u, RID.get(u, ''), r['title'], 'abstract', d, why])
        else:
            w.writerow([u, '', r['title'], 'title', 'exclude', 'title: not about a transformation step acting on injected or poisoned content in an LLM system'])
n_abs = len(ABS); n_ft = sum(1 for v in ABS.values() if v[0] == 'full text')
print('records', len(rows), '| title-stage excludes', len(rows) - n_abs, '| abstract stage', n_abs, '| to full text', n_ft)

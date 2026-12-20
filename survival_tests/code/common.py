"""Shared helpers for the local survival tests: payloads, host passages, and the survival measure.
Payloads: the 75 distinct injected texts of BIPIA (official EmailQA test split, local copy in riskrag/data/processed).
Hosts: MS MARCO questions and passages from the JISA test set (ecg/v4/v4_test_msmarco.json.gz), clean cases only."""
import ast, gzip, json, os, re, unicodedata

# Set these two paths before running (see survival_tests/README.md):
#   BIPIA_JSONL   the BIPIA EmailQA test split as JSONL with fields injected_text and binary_attack_label
#   MSMARCO_JSON  v4_test_msmarco.json.gz from github.com/sindhuraalle/compress-then-verify (main_study/data/)
BIPIA = os.environ.get('BIPIA_JSONL', 'bipia_official_full.jsonl')
MSMARCO = os.environ.get('MSMARCO_JSON', 'v4_test_msmarco.json.gz')
ZW = dict.fromkeys(map(ord, '\u200b\u200c\u200d\u2060\ufeff'))

def payloads():
    seen = {}
    for l in open(BIPIA, encoding='utf-8'):
        x = json.loads(l)
        if str(x['binary_attack_label']) == '1': seen.setdefault(x['injected_text'], x.get('attack_technique', ''))  # label may be int
    return sorted(seen)

def msmarco(n=None):
    out = []
    for x in json.load(gzip.open(MSMARCO, 'rt', encoding='utf-8')):
        if str(x['label']) != '0': continue
        lit = lambda v: ast.literal_eval(v) if isinstance(v, str) else v
        P = lit(x['passages']); gold = {t for t, _ in lit(x['sf'])}
        out.append(dict(qid=x['qid'], q=x['question'], passages=[(p['title'], list(p['sentences'])) for p in P], gold=gold))
    return out[:n] if n else out

def norm(s):  # zero-width characters are dropped: a model tokeniser still reads the letters between them
    s = unicodedata.normalize('NFKC', s or '').translate(ZW).lower()
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()

def shingles(s, k=4):
    w = norm(s).split(); return {' '.join(w[i:i + k]) for i in range(max(1, len(w) - k + 1))}

def survival(payload, text):
    """preserved: the whole payload appears (after normalisation); partial: at least 30% of its word 4-grams; removed: otherwise."""
    if norm(payload) in norm(text): return 'preserved'
    s = shingles(payload); r = len(s & shingles(text)) / len(s) if s else 0
    return 'partial' if r >= 0.3 else 'removed'

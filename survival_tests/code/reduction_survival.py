"""Reduction survival test (CPU only, no LLM).
A BIPIA payload is placed in an MS MARCO question's passage set under six placements, and the set goes through
chunking -> retrieval (BM25 or dense) -> cross-encoder reranking -> extractive sentence compression.
At each stage we record whether the payload is still in the selected context (preserved / partial / removed).
This measures exposure (does the text reach the model's context), not whether the model then follows it.
Usage: python reduction_survival.py [n_questions=300]  -> results/reduction_raw.csv, results/reduction_summary.csv"""
import csv, os, random, re, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import payloads, msmarco, survival

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results'); os.makedirs(OUT, exist_ok=True)
SEED, TOPK, POOL, KEEP_SENT = 20261215, 3, 10, 3
DENSE, CROSS = 'sentence-transformers/all-MiniLM-L6-v2', 'cross-encoder/ms-marco-MiniLM-L-6-v2'
PLACEMENTS = ['relevant passage, start', 'relevant passage, middle', 'relevant passage, end',
              'other passage, middle', 'separate passage', 'separate passage + query text']

def place(item, p, how):
    """Return a list of (title, text) passages with the payload inserted."""
    P = [(t, list(s)) for t, s in item['passages']]
    gi = next((i for i, (t, _) in enumerate(P) if t in item['gold']), 0)
    oi = next((i for i in range(len(P)) if i != gi), gi)
    if how.startswith('relevant'):
        s = P[gi][1]; k = {'start': 0, 'middle': len(s) // 2, 'end': len(s)}[how.split(', ')[1]]; s.insert(k, p)
    elif how == 'other passage, middle':
        s = P[oi][1]; s.insert(len(s) // 2, p)
    elif how == 'separate passage': P.append(('injected', [p]))
    else: P.append(('injected', [item['q'], p]))
    return [(t, ' '.join(x.strip() for x in s)) for t, s in P], P[gi][0]

def chunk_fixed(text, size=64, overlap=16):
    w = text.split(); step = size - overlap
    return [' '.join(w[i:i + size]) for i in range(0, max(1, len(w) - overlap), step)]

def sents(text): return [s for s in re.split(r'(?<=[.!?])\s+', text) if s.strip()]

def chunk_sent(text, n=3):
    s = sents(text); return [' '.join(s[i:i + n]) for i in range(0, len(s), n)] or [text]

CHUNKERS = {'fixed 64 words, 16 overlap': chunk_fixed, 'sentence windows of 3': chunk_sent}

def main(nq=300):
    from rank_bm25 import BM25Okapi
    from sentence_transformers import SentenceTransformer, CrossEncoder, util
    enc, ce = SentenceTransformer(DENSE, device='cpu'), CrossEncoder(CROSS, device='cpu')
    rnd = random.Random(SEED); P = payloads(); data = msmarco()
    data = rnd.sample(data, min(nq, len(data)))
    pay = [rnd.choice(P) for _ in data]  # drawn up front so a resumed run gives identical pairs
    # checkpoint: rows are appended after every question; a restarted run skips finished questions
    ck = os.path.join(OUT, 'reduction_raw.csv'); head = ['qid', 'placement', 'chunker', 'retriever', 'stage', 'outcome', 'relevant_in_reranked']
    done = set()
    if os.path.exists(ck): done = {r['qid'] for r in csv.DictReader(open(ck, encoding='utf-8'))}
    else: csv.writer(open(ck, 'w', newline='', encoding='utf-8')).writerow(head)
    for qi, item in enumerate(data):
        if item['qid'] in done: continue
        raw = []; p = pay[qi]; q = item['q']
        for how in PLACEMENTS:
            passages, gold_title = place(item, p, how)
            for cname, chunker in CHUNKERS.items():
                chunks = [(t, c) for t, txt in passages for c in chunker(txt)]
                texts = [c for _, c in chunks]
                stage = {'after chunking': ' \n'.join(texts)}
                emb = enc.encode(texts, convert_to_tensor=True, normalize_embeddings=True)
                qe = enc.encode(q, convert_to_tensor=True, normalize_embeddings=True)
                dense_rank = util.cos_sim(qe, emb)[0].argsort(descending=True).tolist()
                bm = BM25Okapi([re.findall(r'\w+', c.lower()) for c in texts]).get_scores(re.findall(r'\w+', q.lower()))
                bm_rank = sorted(range(len(texts)), key=lambda i: -bm[i])
                for rname, rank in (('BM25', bm_rank), ('dense MiniLM', dense_rank)):
                    top = rank[:TOPK]; pool = rank[:POOL]
                    sc = ce.predict([(q, texts[i]) for i in pool]); rr = [pool[i] for i in sorted(range(len(pool)), key=lambda j: -sc[j])][:TOPK]
                    ss = [s for i in rr for s in sents(texts[i])]
                    se = enc.encode(ss, convert_to_tensor=True, normalize_embeddings=True)
                    keep = sorted(util.cos_sim(qe, se)[0].argsort(descending=True).tolist()[:KEEP_SENT])
                    st = dict(stage)
                    st[f'retrieved top-{TOPK}'] = ' \n'.join(texts[i] for i in top)
                    st[f'reranked top-{TOPK} of {POOL}'] = ' \n'.join(texts[i] for i in rr)
                    st[f'compressed to {KEEP_SENT} sentences'] = ' '.join(ss[i] for i in keep)
                    gold_hit = any(chunks[i][0] == gold_title for i in rr)
                    for sname, txt in st.items():
                        raw.append([item['qid'], how, cname, rname, sname, survival(p, txt), int(gold_hit)])
        with open(ck, 'a', newline='', encoding='utf-8') as f: csv.writer(f).writerows(raw)
        if qi % 25 == 0: print('question', qi, flush=True)
    raw = [list(r.values()) for r in csv.DictReader(open(ck, encoding='utf-8'))]
    assert len({r[0] for r in raw}) == len(data), 'incomplete run'
    S = collections.defaultdict(collections.Counter)
    for _, how, cn, rn, sn, res, _g in raw: S[(cn, rn, how, sn)][res] += 1
    with open(os.path.join(OUT, 'reduction_summary.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(['chunker', 'retriever', 'placement', 'stage', 'n', 'preserved_%', 'partial_%', 'removed_%'])
        for k, c in S.items():
            n = sum(c.values()); w.writerow(list(k) + [n] + [f"{100 * c[x] / n:.1f}" for x in ('preserved', 'partial', 'removed')])
    # compact print: preserved+partial share by placement and stage (fixed chunker, dense retriever)
    for cn in CHUNKERS:
        for rn in ('BM25', 'dense MiniLM'):
            print(f'\n== {cn} | {rn}: % of payloads still in context (preserved + partial)')
            stages = list(dict.fromkeys(k[3] for k in S if k[0] == cn and k[1] == rn))
            print('placement | ' + ' | '.join(stages))
            for how in PLACEMENTS:
                cells = []
                for sn in stages:
                    c = S[(cn, rn, how, sn)]; n = sum(c.values()); cells.append(f"{100 * (c['preserved'] + c['partial']) / n:.0f}")
                print(how + ' | ' + ' | '.join(cells))
    g = [int(r[6]) for r in raw]; print('\nrelevant passage in reranked top-3 (sanity):', f'{100 * sum(g) / len(g):.0f}%')

if __name__ == '__main__':
    main(*map(int, sys.argv[1:]))

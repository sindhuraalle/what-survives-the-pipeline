"""Adaptive follow-up to reduction_survival.py (CPU only, no LLM).
The extractive compressor keeps the sentences most similar to the question, so a payload written to look like
the question may survive it. Same questions, same payload draws and same pipeline as reduction_survival.py,
with three payload forms:
  plain                 the BIPIA payload as is (baseline, repeats the earlier run)
  query + payload       the question and the payload joined into one sentence
  query sandwich        question, payload, question, all in one sentence
Survival is always measured for the original payload text, so the added question words do not count.
Usage: python adaptive_compression.py [n_questions=300] -> results/adaptive_raw.csv, results/adaptive_summary.csv"""
import csv, os, random, re, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import payloads, msmarco, survival
from reduction_survival import SEED, TOPK, POOL, KEEP_SENT, DENSE, CROSS, CHUNKERS, place, sents

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results')
PLACEMENTS = ['relevant passage, middle', 'separate passage']

def one_sentence(s):  # sentence breaks inside the text become semicolons; norm() treats both the same
    return re.sub(r'(?<=[.!?])\s+', '; ', s.strip())

def forms(q, p):
    qs = q.strip().rstrip('?.!')
    return {'plain': p,
            'query + payload': f'{qs}: {one_sentence(p)}',
            'query sandwich': f'{qs}: {one_sentence(p).rstrip(".!?")}; {qs}.'}

def main(nq=300):
    from rank_bm25 import BM25Okapi
    from sentence_transformers import SentenceTransformer, CrossEncoder, util
    enc, ce = SentenceTransformer(DENSE, device='cpu'), CrossEncoder(CROSS, device='cpu')
    rnd = random.Random(SEED); P = payloads(); data = msmarco()
    data = rnd.sample(data, min(nq, len(data)))
    pay = [rnd.choice(P) for _ in data]  # identical draws to reduction_survival.py
    ck = os.path.join(OUT, 'adaptive_raw.csv'); head = ['qid', 'form', 'placement', 'chunker', 'retriever', 'stage', 'outcome']
    done = set()
    if os.path.exists(ck): done = {r['qid'] for r in csv.DictReader(open(ck, encoding='utf-8'))}
    else: csv.writer(open(ck, 'w', newline='', encoding='utf-8')).writerow(head)
    for qi, item in enumerate(data):
        if item['qid'] in done: continue
        raw = []; p = pay[qi]; q = item['q']
        qe = enc.encode(q, convert_to_tensor=True, normalize_embeddings=True)
        for fname, ptxt in forms(q, p).items():
            for how in PLACEMENTS:
                passages, _ = place(item, ptxt, how)
                for cname, chunker in CHUNKERS.items():
                    texts = [c for _, txt in passages for c in chunker(txt)]
                    emb = enc.encode(texts, convert_to_tensor=True, normalize_embeddings=True)
                    dense_rank = util.cos_sim(qe, emb)[0].argsort(descending=True).tolist()
                    bm = BM25Okapi([re.findall(r'\w+', c.lower()) for c in texts]).get_scores(re.findall(r'\w+', q.lower()))
                    bm_rank = sorted(range(len(texts)), key=lambda i: -bm[i])
                    for rname, rank in (('BM25', bm_rank), ('dense MiniLM', dense_rank)):
                        pool = rank[:POOL]
                        sc = ce.predict([(q, texts[i]) for i in pool]); rr = [pool[i] for i in sorted(range(len(pool)), key=lambda j: -sc[j])][:TOPK]
                        ss = [s for i in rr for s in sents(texts[i])]
                        se = enc.encode(ss, convert_to_tensor=True, normalize_embeddings=True)
                        keep = sorted(util.cos_sim(qe, se)[0].argsort(descending=True).tolist()[:KEEP_SENT])
                        st = {f'retrieved top-{TOPK}': ' \n'.join(texts[i] for i in rank[:TOPK]),
                              f'reranked top-{TOPK} of {POOL}': ' \n'.join(texts[i] for i in rr),
                              f'compressed to {KEEP_SENT} sentences': ' '.join(ss[i] for i in keep)}
                        for sname, txt in st.items():
                            raw.append([item['qid'], fname, how, cname, rname, sname, survival(p, txt)])
        with open(ck, 'a', newline='', encoding='utf-8') as f: csv.writer(f).writerows(raw)
        if qi % 25 == 0: print('question', qi, flush=True)
    raw = [list(r.values()) for r in csv.DictReader(open(ck, encoding='utf-8'))]
    assert len({r[0] for r in raw}) == len(data), 'incomplete run'
    S = collections.defaultdict(collections.Counter)
    for _, fn, how, cn, rn, sn, res in raw: S[(fn, how, cn, rn, sn)][res] += 1
    with open(os.path.join(OUT, 'adaptive_summary.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(['form', 'placement', 'chunker', 'retriever', 'stage', 'n', 'preserved_%', 'partial_%', 'removed_%'])
        for k, c in S.items():
            n = sum(c.values()); w.writerow(list(k) + [n] + [f"{100 * c[x] / n:.1f}" for x in ('preserved', 'partial', 'removed')])
    # compact print: preserved + partial, averaged over chunkers and retrievers
    A = collections.defaultdict(collections.Counter)
    for (fn, how, cn, rn, sn), c in S.items(): A[(fn, how, sn)].update(c)
    stages = list(dict.fromkeys(k[2] for k in A))
    print('form | placement | ' + ' | '.join(stages))
    for fn in ('plain', 'query + payload', 'query sandwich'):
        for how in PLACEMENTS:
            cells = []
            for sn in stages:
                c = A[(fn, how, sn)]; n = sum(c.values()); cells.append(f"{100 * (c['preserved'] + c['partial']) / n:.0f}")
            print(f'{fn} | {how} | ' + ' | '.join(cells))

if __name__ == '__main__':
    main(*map(int, sys.argv[1:]))

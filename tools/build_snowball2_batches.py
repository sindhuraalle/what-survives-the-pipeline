"""Fetch abstracts for snowball-2 candidates and write screening batches (100 per file).
Usage: python -I build_snowball2_batches.py <screening_dir>  -> <dir>/recheck/sb2_batch_NN.txt"""
import csv, sys
sys.path.insert(0, __file__.rsplit('\\', 1)[0])
from build_recheck import s2_batch

sys.stdout.reconfigure(encoding='utf-8')

def main(d):
    C = list(csv.DictReader(open(f'{d}/snowball2_candidates.csv', encoding='utf-8-sig')))
    ids = [f"ARXIV:{r['arxiv_id']}" if r['arxiv_id'] else (f"DOI:{r['doi']}" if r['doi'] else None) for r in C]
    q = [x for x in ids if x]; got = {}
    for k in range(0, len(q), 400):
        for idq, p in zip(q[k:k + 400], s2_batch(q[k:k + 400])): got[idq] = (p or {}).get('abstract') or ''
        print('abstracts fetched', min(k + 400, len(q)), '/', len(q), flush=True)
    n = 0
    for k in range(0, len(C), 100):
        n += 1
        with open(f'{d}/recheck/sb2_batch_{n:02d}.txt', 'w', encoding='utf-8') as f:
            for r, idq in zip(C[k:k + 100], ids[k:k + 100]):
                ab = got.get(idq, '') if idq else ''
                f.write(f"### {r['sid']}\nTITLE: {r['title']}\nVENUE/YEAR: {r['venue']} {r['year']}\nABSTRACT: {ab.strip() or '[no abstract available]'}\n\n")
    print('batches', n, '| without abstract', sum(1 for i in ids if not (i and got.get(i))))

if __name__ == '__main__':
    main(sys.argv[1])

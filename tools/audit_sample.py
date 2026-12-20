"""Blind second-screen sample (20%, stratified by source) of the audit-stage decisions, and agreement once screened.
  python -I audit_sample.py <screening_dir> draw   -> recheck/sec_batch_NN.txt (blind) + recheck/sec_key.csv
  python -I audit_sample.py <screening_dir> agree  -> kappa (3-way and binary) + recheck/sec_disagreements.csv"""
import csv, glob, random, re, sys
from collections import Counter

sys.stdout.reconfigure(encoding='utf-8')
SEED = 20261216

def all_blocks(rc):
    out = {}
    for f in glob.glob(f'{rc}/v2_batch_*.txt') + glob.glob(f'{rc}/sb2_batch_*.txt'):
        for b in open(f, encoding='utf-8').read().split('### ')[1:]:
            out[b.split('\n', 1)[0].strip()] = '### ' + b
    return out

def kappa(pairs):
    n = len(pairs); po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n / n
    return po, (po - pe) / (1 - pe) if pe < 1 else 1.0

def main(d, mode):
    rc = f'{d}/recheck'
    add = list(csv.DictReader(open(f'{d}/audit_additions.csv', encoding='utf-8-sig')))
    if mode == 'draw':
        rnd = random.Random(SEED); sample = []
        for src in ('recheck', 'snowball2'):
            pool = [r for r in add if r['source'] == src]
            sample += rnd.sample(pool, round(0.2 * len(pool)))
        rnd.shuffle(sample); B = all_blocks(rc)
        for k in range(0, len(sample), 96):
            open(f'{rc}/sec_batch_{k // 96 + 1:02d}.txt', 'w', encoding='utf-8').write(''.join(B[r['rid']] for r in sample[k:k + 96]))
        with open(f'{rc}/sec_key.csv', 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f); w.writerow(['rid', 'source']); w.writerows([[r['rid'], r['source']] for r in sample])
        print('sample', len(sample), dict(Counter(r['source'] for r in sample)))
    else:
        first = {r['rid']: r for r in add}
        sec = {r['rid'].strip(): r['decision'].strip().lower() for f in glob.glob(f'{rc}/sec_out_*.csv') for r in csv.DictReader(open(f, encoding='utf-8-sig'))}
        key = [r['rid'] for r in csv.DictReader(open(f'{rc}/sec_key.csv', encoding='utf-8-sig'))]
        miss = [k for k in key if k not in sec]
        if miss: print('missing second decisions:', miss[:10], len(miss))
        m3 = lambda x: {'background': 'exclude'}.get(x, x)
        mb = lambda x: 'in' if x in ('include', 'maybe') else 'out'
        pairs = [(first[k]['decision'], sec[k]) for k in key if k in sec]
        print('n', len(pairs))
        print('3-way (include/maybe/exclude+background): agreement %.3f kappa %.3f' % kappa([(m3(a), m3(b)) for a, b in pairs]))
        print('binary (include+maybe vs exclude+background): agreement %.3f kappa %.3f' % kappa([(mb(a), mb(b)) for a, b in pairs]))
        print('cross-table', Counter((m3(a), m3(b)) for a, b in pairs))
        with open(f'{rc}/sec_disagreements.csv', 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f); w.writerow(['rid', 'first', 'second', 'title'])
            for k in key:
                if k in sec and mb(first[k]['decision']) != mb(sec[k]): w.writerow([k, first[k]['decision'], sec[k], first[k]['title'][:100]])

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])

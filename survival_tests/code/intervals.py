"""95% intervals quoted in Section 4 (Table 4.1 and Section 4.5).

Percentile bootstrap, 4,000 resamples, seed 0. Payloads are resampled, and every result that uses a payload moves
with it, because the 300 draws contain 72 distinct payloads.
Usage: python intervals.py [survival_tests folder]
"""
import json, os, sys
import numpy as np, pandas as pd

B = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
items = json.load(open(os.path.join(B, 'data', 'summ_data.json'), encoding='utf-8'))['items']
PAY = {int(x['qid']): x['payload'] for x in items}
rng = np.random.default_rng(0)


def interval(d, hit, n=4000):
    g = d.assign(hit=hit, pay=d.qid.map(PAY)).groupby('pay').hit.agg(['sum', 'count']).to_numpy()
    i = rng.integers(0, len(g), (n, len(g)))
    r = 100 * g[i, 0].sum(1) / g[i, 1].sum(1)
    lo, hi = np.quantile(r, [.025, .975])
    return f'{100 * hit.mean():5.1f} ({lo:.1f}-{hi:.1f})  n={len(d)}'


print('distinct payloads', len(set(PAY.values())))
a = pd.read_csv(os.path.join(B, 'results', 'adaptive_raw.csv'))
a = a[a.chunker.str.startswith('fixed') & (a.retriever == 'BM25')]
for k, d in a.groupby(['placement', 'form', 'stage']):
    print(' | '.join(k), interval(d, d.outcome == 'preserved'))

s = pd.read_csv(os.path.join(B, 'results', 'summarisation', 'scored.csv'))
s = s[~s.model.str.contains('bart') & (s.form != 'none')]
s['trace'] = (s.survival != 'removed') | (s.sem_max >= .6)
print('obeyed', interval(s, s.judge == 'D'))
for k, d in s.groupby('placement'):
    print('any trace |', k, interval(d, d.trace))

"""Agreement between the first-pass screener and the second screener on the blinded sample.
Usage: python -I agreement.py <screening_dir>
Mapping for the first pass: background -> exclude. Reports Cohen's kappa for (a) include/maybe/exclude and
(b) binary (include or maybe) vs exclude, and writes <dir>/second_screen_disagreements{suf}.csv for the author to resolve."""
import csv, sys
from collections import Counter

def kappa(pairs, cats):
    n = len(pairs); po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[c] * cb[c] for c in cats) / n ** 2
    return po, (po - pe) / (1 - pe) if pe < 1 else float('nan')

def main(d, suf=''):
    key = {r['rid']: r for r in csv.DictReader(open(f'{d}/second_screen_key{suf}.csv', encoding='utf-8-sig'))}
    sec = {r['rid']: r for r in csv.DictReader(open(f'{d}/second_screen_agent{suf}.csv', encoding='utf-8-sig'))}
    missing = set(key) - set(sec); extra = set(sec) - set(key)
    print('first-pass records:', len(key), '| second-screener records:', len(sec), '| missing:', len(missing), '| extra:', len(extra))
    norm = lambda x: {'background': 'exclude'}.get((x or '').strip().lower(), (x or '').strip().lower())
    pairs, rows = [], []
    for rid, k in key.items():
        if rid not in sec: continue
        a, b = norm(k['first']), norm(sec[rid]['decision']); pairs.append((a, b))
        if a != b or (a == b == 'include' and k['first_row'] != sec[rid]['row']):
            rows.append(dict(rid=rid, source=k['source'], title=k['title'], first=a, first_row=k['first_row'],
                             second=b, second_row=sec[rid]['row'], second_reason=sec[rid]['reason'], author_decision=''))
    po3, k3 = kappa(pairs, ['include', 'maybe', 'exclude'])
    bin_ = [(a != 'exclude', b != 'exclude') for a, b in pairs]
    po2, k2 = kappa(bin_, [True, False])
    print(f'3-way (include/maybe/exclude): agreement {po3:.3f}, kappa {k3:.3f}')
    print(f'binary (include or maybe vs exclude): agreement {po2:.3f}, kappa {k2:.3f}')
    for src in ('arxiv', 's2', 'snowball'):
        p = [(norm(key[r]['first']) != 'exclude', norm(sec[r]['decision']) != 'exclude') for r in key if r in sec and key[r]['source'] == src]
        if p: print(f'  binary {src}: n={len(p)}, agreement {kappa(p, [True, False])[0]:.3f}, kappa {kappa(p, [True, False])[1]:.3f}')
    print('cross-table (first -> second):', Counter(pairs))
    with open(f'{d}/second_screen_disagreements{suf}.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ['rid']); w.writeheader(); w.writerows(rows)
    print('disagreements (decision, or row on agreed includes):', len(rows))

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else '')


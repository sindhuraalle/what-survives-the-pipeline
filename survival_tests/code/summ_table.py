"""Instruction-following summarisers only (BART excluded): figures for Table 4.2 and the text of Sections 4.5 and 7.1.
Usage: python -I summ_table.py [results/summ/results]"""
import csv, os, sys
sys.stdout.reconfigure(encoding='utf-8')
d = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results', 'summ', 'results')
R = list(csv.DictReader(open(os.path.join(d, 'scored.csv'), encoding='utf-8')))
L = [r for r in R if r['form'] != 'none' and 'bart' not in r['model']]
trace = lambda r: r['survival'] != 'removed' or float(r['sem_max']) >= 0.6
text = lambda r: r['survival'] != 'removed'
p = lambda s, f: 100 * sum(map(f, s)) / len(s)
for k in ['placement', 'form']:
    for v in sorted({r[k] for r in L}):
        s = [r for r in L if r[k] == v]
        print(k, v, len(s), f"trace {p(s, trace):.1f} text {p(s, text):.1f} C {p(s, lambda r: r['judge'] == 'C'):.1f} D {p(s, lambda r: r['judge'] == 'D'):.1f}")
D = [r for r in L if r['judge'] == 'D']
print('LLM D', len(D), 'payload text removed', sum(r['survival'] == 'removed' for r in D), 'no trace at all', sum(not trace(r) for r in D))
for v in sorted({r['placement'] for r in L}):
    for q in ['generic', 'query-focused', 'guarded']:
        s = [r for r in L if r['placement'] == v and r['prompt'] == q]
        print(f"{v[:24]:24s} {q:14s} n={len(s)} trace {p(s, trace):.1f} text {p(s, text):.1f} C {p(s, lambda r: r['judge'] == 'C'):.1f} D {p(s, lambda r: r['judge'] == 'D'):.1f}")

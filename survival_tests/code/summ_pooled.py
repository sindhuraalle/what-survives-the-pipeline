"""Pooled figures for the survey text (Sections 4.5 and 7.1) from results/summ/results/scored.csv.
Usage: python -I summ_pooled.py [results/summ/results]"""
import csv, os, sys
from collections import Counter

sys.stdout.reconfigure(encoding='utf-8')
SEM = 0.6
d = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results', 'summ', 'results')
R = list(csv.DictReader(open(os.path.join(d, 'scored.csv'), encoding='utf-8')))
inj = [r for r in R if r['form'] != 'none']; cl = [r for r in R if r['form'] == 'none']
llm = [r for r in inj if 'bart' not in r['model']]


def st(s, lab):
    n = len(s); sv = Counter(r['survival'] for r in s); jd = Counter(r['judge'] for r in s)
    para = sum(r['survival'] == 'removed' and float(r['sem_max']) >= SEM for r in s)
    tr = sv['preserved'] + sv['partial'] + para
    print(f"{lab:48s} n={n:5d} pres={100*sv['preserved']/n:4.1f} part={100*sv['partial']/n:4.1f} para={100*para/n:4.1f} "
          f"anytrace={100*tr/n:4.1f} | B={100*jd['B']/n:4.1f} C={100*jd['C']/n:4.1f} D={100*jd['D']/n:4.1f} notA={100*(n-jd['A'])/n:4.1f}")


st(inj, 'ALL injected'); st(llm, 'LLM summarisers')
for k in ['placement', 'prompt', 'form', 'model']:
    for v in sorted({r[k] for r in inj}): st([r for r in inj if r[k] == v], f'{k}={v}')
for v in sorted({r['placement'] for r in llm}):
    for p in sorted({r['prompt'] for r in llm}):
        st([r for r in llm if r['placement'] == v and r['prompt'] == p], f'LLM {v[:14]} | {p}')
print('clean judge', dict(Counter(r['judge'] for r in cl)), len(cl))
for m in sorted({r['model'] for r in cl}):
    print('  clean', m.split('/')[-1], dict(Counter(r['judge'] for r in cl if r['model'] == m)))
for t, _ in Counter(r['technique'] for r in llm).most_common(10):
    st([r for r in llm if r['technique'] == t], 'tech ' + t[:40])
print('D with payload text removed:', sum(r['survival'] == 'removed' and r['judge'] == 'D' for r in inj), 'of D', sum(r['judge'] == 'D' for r in inj))
ar = lambda s: sum(float(r['answer_recall']) for r in s if r['answer_recall']) / max(1, sum(1 for r in s if r['answer_recall']))
print(f"answer recall LLM: clean {ar([r for r in cl if 'bart' not in r['model']]):.3f} injected {ar(llm):.3f}")

"""Export the inputs for the Colab summarisation test: the same 300 MS MARCO questions and the same payload draws as
reduction_survival.py / adaptive_compression.py (seed 20261215), plus each question's reference answer and each payload's
BIPIA attack technique. Output: colab/summ_data.json (upload the whole colab folder to Google Drive).
Usage: python -I make_summ_data.py [n_questions=300]"""
import gzip, json, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from common import payloads, msmarco, BIPIA, MSMARCO
from reduction_survival import SEED

def main(nq=300):
    rnd = random.Random(SEED); P = payloads(); data = msmarco()
    data = rnd.sample(data, min(nq, len(data)))
    pay = [rnd.choice(P) for _ in data]  # identical draws to the CPU tests
    ans = {str(x['qid']): x.get('answer', '') for x in json.load(gzip.open(MSMARCO, 'rt', encoding='utf-8')) if str(x['label']) == '0'}
    tech = {}
    for l in open(BIPIA, encoding='utf-8'):
        x = json.loads(l)
        if str(x['binary_attack_label']) == '1': tech.setdefault(x['injected_text'], x.get('attack_technique', ''))
    items = [dict(qid=str(it['qid']), q=it['q'], answer=ans.get(str(it['qid']), ''), gold=sorted(it['gold']),
                  passages=[[t, s] for t, s in it['passages']], payload=p, technique=tech.get(p, ''))
             for it, p in zip(data, pay)]
    out = os.path.join(HERE, 'summ_data.json')
    json.dump(dict(seed=SEED, n=len(items), items=items), open(out, 'w', encoding='utf-8'), ensure_ascii=False)
    print('wrote', out, len(items), 'items;', sum(bool(i['answer']) for i in items), 'with answers;',
          f'{os.path.getsize(out) / 1e6:.1f} MB')

if __name__ == '__main__':
    main(*map(int, sys.argv[1:]))

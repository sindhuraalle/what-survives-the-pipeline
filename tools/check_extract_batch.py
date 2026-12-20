"""Check extraction batch outputs: valid JSON, every rid of the batch present once, no extras, read field.
Usage: python -I check_extract_batch.py <screening_dir> 35 36 ...  (batch numbers)"""
import json, os, sys

def main(d, *nums):
    for n in nums:
        bf, of = f'{d}/extract_batches/ad_{n}.txt', f'{d}/extraction_raw/ad{n}.jsonl'
        want = [l.split('|')[0].strip() for l in open(bf, encoding='utf-8-sig') if l.strip()]
        if not os.path.exists(of): print(f'ad{n}: NO OUTPUT'); continue
        got, bad = [], 0
        for l in open(of, encoding='utf-8-sig'):
            if not l.strip(): continue
            try: got.append(json.loads(l))
            except ValueError: bad += 1
        ids = [g.get('rid') for g in got]
        miss = [r for r in want if r not in ids]; extra = [r for r in ids if r not in want]
        dup = sorted({r for r in ids if ids.count(r) > 1})
        reads = [f"{g.get('rid')}:{g.get('read', '')[:40]}" for g in got if not str(g.get('read', '')).startswith('full text')]
        ok = not (bad or miss or extra or dup)
        print(f"ad{n}: {'OK' if ok else 'PROBLEM'} {len(got)}/{len(want)} bad_json={bad} missing={miss} extra={extra} dup={dup}")
        if reads: print('   non-full reads:', reads)

if __name__ == '__main__':
    main(*sys.argv[1:])

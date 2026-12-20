"""From duplicates_add.csv, choose which copy of each duplicate to drop from the additions. Keep the one already on the original
reading list; else the one with an arXiv link; else a clean title (not a reference string like "2024. ..."); else the lower rid.
Usage: python -I drop_duplicates_add.py <screening_dir>  -> <dir>/additions_dropped.csv"""
import csv, re, sys

sys.stdout.reconfigure(encoding='utf-8')

def main(d):
    old = {r['rid']: r for r in csv.DictReader(open(f'{d}/reading_list.csv', encoding='utf-8-sig'))}
    new = {r['rid']: r for r in csv.DictReader(open(f'{d}/reading_list_add.csv', encoding='utf-8-sig'))}
    def score(rid, in_old):
        r = old[rid] if in_old else new[rid]
        return (in_old, 'arxiv.org' in r['link'], not re.match(r'\d{4}[a-z]?\.', r['title']), -int(re.sub(r'\D', '', rid) or 0))
    drop = {}
    for h in csv.DictReader(open(f'{d}/duplicates_add.csv', encoding='utf-8-sig')):
        a, b = h['add_rid'], h['other_rid']
        if a == b: drop[a] = f'already on the original reading list ({a})'; continue
        b_old = b in old and b not in new
        loser, winner = (a, b) if score(a, False) < score(b, b_old) else (b, a)
        if loser in old and loser not in new: continue  # never drop an original-list record
        drop.setdefault(loser, f"duplicate of {winner} ({h['why']})")
    with open(f'{d}/additions_dropped.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(['rid', 'reason', 'title'])
        for k, v in sorted(drop.items()): w.writerow([k, v, (new.get(k) or old.get(k))['title'][:100]])
    print(len(drop), 'dropped:', drop)

if __name__ == '__main__':
    main(sys.argv[1])

"""Synthesis tables for the core includes (fulltext_decisions.csv decision == include), from extraction_sheet.csv.
Step tags are assigned by keyword rules over the extracted specific_step (+ mechanism) text; a paper can carry several.
Outputs go to survey/synthesis/: T1_overview, T2_step_effect, T3_evidence_<row>, T4_defences, T5_quality (CSV) and TABLES.md.
Usage: python -I build_synthesis_tables.py <survey_dir>"""
import csv, os, re, sys
from collections import Counter, defaultdict

sys.stdout.reconfigure(encoding='utf-8')
ROWS = ['parsing', 'reduction', 'summarisation/rewriting', 'bridge']
STEPS = {  # row -> [(tag, regex over specific_step + mechanism)]; first matching tags are all kept
    'parsing': [('HTML/web extraction', r'html|\bdom\b|web ?page|markdown|browser|accessibilit|\baria\b|scrap|crawl|fetch|\bcss\b'),
                ('PDF/document parsing', r'pdf|docx|document pars|office|resume|r[eé]sum[eé]|text extraction|extractor'),
                ('OCR/vision/screenshot', r'\bocr\b|screenshot|image|visual|\bvlm|vision|pixel|\bgui\b|camera|speech|audio|video'),
                ('encoding/Unicode/tokens', r'unicode|encod|charset|token|homoglyph|invisible char|zero-width|emoji|base64'),
                ('structured data/tool output', r'json|tool (output|result|description|return)|schema|structured|api response|\bmcp\b|\bgraph\b|manifest|llms\.txt|decompil|binar|prompt-render|context assembly')],
    'reduction': [('chunking/indexing', r'chunk|index|ingest|segment'),
                  ('retrieval selection', r'retriev|top-?k|bm25|dense|embedding|search|recall|selection|citation|corpus'),
                  ('reranking', r'rerank|re-rank|\brank'),
                  ('filtering/sanitisation', r'filter|detect|sanitis|sanitiz|remov|purif|quarantin|admission|prun|gate|firewall|guard|mask|strip|block'),
                  ('compression/truncation', r'compress|truncat|context window|evict|summar|condens|budget')],
    'summarisation/rewriting': [('summarisation', r'summar|condens|digest|compaction'),
                                ('paraphrase/rewriting/sanitising', r'paraphras|rewrit|rephras|normali|purif|sanitis|sanitiz|scrub|replac|remov'),
                                ('restructuring/serialisation', r'serialis|serializ|structur|\bxml\b|json|template|key=value|datamark'),
                                ('translation', r'translat')],
    'bridge': [('agent relay/handoff', r'relay|agent-to-agent|inter-agent|handoff|hand-off|multi-agent|orchestrat|sub-?agent|delegat|planner|message passing'),
               ('memory write', r'memory write|\bwrit(e|es|ing)\b|stor(e|ing)|sav(e|ing)|persist|consolidat|insert|update|skill|distill|experience'),
               ('memory retrieval/use', r'memory retriev|retriev|recall|\bread(s|ing)?\b|replay|reuse'),
               ('context history/retention', r'retention|history|re-?ingest')],
}
EFFECTS = ['removed', 'attenuated', 'preserved', 'persisted', 'amplified', 'recombined', 'mixed', 'not reported']
ADAPTIVE_FIX = {'N333': 'no', 'N334': 'qualitative only'}  # FLAGS.md

def eff(v):
    w = (v.split(':')[0].split() or [''])[0].lower()
    return w if w in EFFECTS else 'not reported'

def adaptive(rid, v):
    if rid in ADAPTIVE_FIX: return ADAPTIVE_FIX[rid]
    w = (re.split(r'[\s:;,.(]', v.strip().lower()) or [''])[0]
    return {'yes': 'yes', 'no': 'no', 'n/a': 'n/a'}.get(w, 'not reported')

def first(v): return (re.split(r'[\s:;,(]', v.strip().lower()) or [''])[0]

def year(v):
    m = re.findall(r'(20\d\d)', v); return m[-1] if m else ''

def pct(a, b): return f'{100 * a / b:.0f}%' if b else '–'

def main(base):
    d = f'{base}/screening'; out = f'{base}/synthesis'; os.makedirs(out, exist_ok=True)
    fd = {r['rid']: r for r in csv.DictReader(open(f'{d}/fulltext_decisions.csv', encoding='utf-8-sig'))}
    ex = {r['rid']: r for r in csv.DictReader(open(f'{d}/extraction_sheet.csv', encoding='utf-8-sig'))}
    core = []
    for rid, f in fd.items():
        if f['fulltext_decision'] != 'include': continue
        e = ex[rid]; row = f['row'].split(':')[0].strip()
        txt = (e['specific_step'] + ' ' + e['mechanism']).lower()
        tags = [t for t, rx in STEPS[row] if re.search(rx, txt)] or ['other/unclear']
        core.append(dict(rid=rid, row=row, tags=tags, effect=eff(e['payload_effect']), type=first(e['type']) or 'not reported',
                         adaptive=adaptive(rid, e['adaptive_attack']), knowledge=first(e['attacker_knowledge']),
                         setting=first(e['eval_setting']), code='yes' if 'http' in e['code'] or 'huggingface' in e['code'] else 'no',
                         peer=e['peer_reviewed'] or 'no', year=year(e['venue_year']), basis=f['evidence_basis'],
                         list=f['list'], e=e))
    # T1 overview by row
    with open(f'{out}/T1_overview.csv', 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.writer(fh); w.writerow(['row', 'n'] + [f'effect: {x}' for x in EFFECTS] + ['attack', 'defence', 'measurement', 'benchmark', 'mixed type'])
        for row in ROWS + ['all']:
            s = [c for c in core if row in (c['row'], 'all')]; ce = Counter(c['effect'] for c in s); ct = Counter(c['type'] for c in s)
            w.writerow([row, len(s)] + [ce[x] for x in EFFECTS] + [ct['attack'], ct['defence'], ct['measurement'], ct['benchmark'], ct['mixed']])
    # T2 step x effect
    with open(f'{out}/T2_step_effect.csv', 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.writer(fh); w.writerow(['row', 'step', 'n'] + EFFECTS + ['rids'])
        for row in ROWS:
            for tag in [t for t, _ in STEPS[row]] + ['other/unclear']:
                s = [c for c in core if c['row'] == row and tag in c['tags']]
                if not s: continue
                ce = Counter(c['effect'] for c in s)
                w.writerow([row, tag, len(s)] + [ce[x] for x in EFFECTS] + [' '.join(c['rid'] for c in s)])
    # T3 evidence tables per row
    cols = ['rid', 'title', 'venue_year', 'steps', 'type', 'payload_effect', 'adaptive', 'attacker_knowledge', 'eval_setting',
            'specific_step', 'mechanism', 'defence_mechanism', 'key_result_with_location', 'utility_cost', 'code', 'read']
    for row in ROWS:
        with open(f"{out}/T3_evidence_{row.split('/')[0]}.csv", 'w', newline='', encoding='utf-8-sig') as fh:
            w = csv.writer(fh); w.writerow(cols)
            for c in sorted([c for c in core if c['row'] == row], key=lambda c: (c['tags'][0], c['effect'], c['rid'])):
                e = c['e']
                w.writerow([c['rid'], e['title'], e['venue_year'], '; '.join(c['tags']), c['type'], e['payload_effect'], c['adaptive'],
                            e['attacker_knowledge'], e['eval_setting'], e['specific_step'], e['mechanism'], e['defence_mechanism'],
                            e['key_result_with_location'], e['utility_cost'], e['code'], e['read']])
    # T4 defences (type defence or mixed with a stated mechanism)
    with open(f'{out}/T4_defences.csv', 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.writer(fh); w.writerow(['rid', 'row', 'steps', 'effect', 'adaptive', 'defence_mechanism', 'utility_cost', 'key_result_with_location'])
        for c in sorted(core, key=lambda c: (ROWS.index(c['row']), c['tags'][0], c['rid'])):
            dm = c['e']['defence_mechanism']
            if c['type'] == 'defence' or (c['type'] == 'mixed' and dm and not dm.lower().startswith('none')):
                w.writerow([c['rid'], c['row'], '; '.join(c['tags']), c['effect'], c['adaptive'], dm, c['e']['utility_cost'], c['e']['key_result_with_location']])
    # T5 evidence quality by row
    q = []
    with open(f'{out}/T5_quality.csv', 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.writer(fh)
        hdr = ['row', 'n', 'peer-reviewed', 'full text', 'adaptive attack tested', 'defence papers', 'defences with adaptive test',
               'code released', 'step-level or mixed evaluation', 'end-to-end only', 'black-box attacker', 'year 2026']
        w.writerow(hdr)
        for row in ROWS + ['all']:
            s = [c for c in core if row in (c['row'], 'all')]; n = len(s)
            dfn = [c for c in s if c['type'] in ('defence', 'mixed') and c['e']['defence_mechanism'] and not c['e']['defence_mechanism'].lower().startswith('none')]
            vals = [row, n, pct(sum(c['peer'] == 'yes' for c in s), n), pct(sum(c['basis'] == 'full text' for c in s), n),
                    pct(sum(c['adaptive'] == 'yes' for c in s), n), len(dfn), pct(sum(c['adaptive'] == 'yes' for c in dfn), len(dfn)),
                    pct(sum(c['code'] == 'yes' for c in s), n), pct(sum(c['setting'] in ('step', 'step-level', 'mixed') for c in s), n),
                    pct(sum(c['setting'] == 'end-to-end' for c in s), n), pct(sum(c['knowledge'] == 'black-box' for c in s), n),
                    pct(sum(c['year'] == '2026' for c in s), n)]
            w.writerow(vals); q.append(vals)
    # TABLES.md
    L = ['# Synthesis tables (core includes)', '', f'Built by `tools/build_synthesis_tables.py` from extraction_sheet.csv and fulltext_decisions.csv. '
         f'{len(core)} core includes. Step tags come from keyword rules over the extracted step and mechanism text; a paper can carry several tags.', '',
         '## T2. Payload effect by transformation step', '', '| row | step | n | ' + ' | '.join(EFFECTS) + ' |', '|' + '---|' * (3 + len(EFFECTS))]
    for r in csv.reader(open(f'{out}/T2_step_effect.csv', encoding='utf-8-sig')):
        if r[0] == 'row': continue
        L.append('| ' + ' | '.join(r[:-1]) + ' |')
    L += ['', '## T5. Evidence quality by row', '', '| ' + ' | '.join(hdr) + ' |', '|' + '---|' * len(hdr)] + ['| ' + ' | '.join(map(str, v)) + ' |' for v in q]
    open(f'{out}/TABLES.md', 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('\n'.join(L))
    print('\nuntagged:', [(c['rid'], c['row']) for c in core if c['tags'] == ['other/unclear']])

if __name__ == '__main__':
    main(sys.argv[1])

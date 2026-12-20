"""Write supp/SUPPLEMENT.md (Supplementary Tables S1-S4) from the long draft, TABLES.md and the evidence CSVs.
Build it with: node tools/build_docx.js . submission/survey_supplementary.docx supp
Usage: python -I make_supplement.py <survey_dir>"""
import csv, os, re, sys
sys.stdout.reconfigure(encoding='utf-8')
B = sys.argv[1]
rd = lambda p: open(os.path.join(B, p), encoding='utf-8-sig').read()

def tables(md):   # list of (caption, table lines) in order
    out, lines = [], md.splitlines()
    for i, l in enumerate(lines):
        if re.match(r'^\*\*Table [\d.a-z]+\.\*\*', l):
            j = i + 1
            while j < len(lines) and not lines[j].strip().startswith('|'): j += 1
            k = j
            while k < len(lines) and lines[k].strip().startswith('|'): k += 1
            out.append((re.sub(r'^\*\*Table [\d.a-z]+\.\*\*\s*', '', l), lines[j:k]))
    return out

meth, surv, T = rd('draft/long_v1/03_method.md'), rd('draft/long_v1/04_survival_tests.md'), rd('synthesis/TABLES.md')
o = ['# Supplementary material', '',
     'What Survives the Pipeline? A Survey of Content Transformations as a Security Boundary for Prompt Injection in LLM Systems', '']
mt = tables(meth)
o += ['## S1 Search and selection', '']
for lab, (cap, tb) in zip(['S1a', 'S1b'], mt[:2]): o += [f'**Table {lab}.** {cap}', ''] + tb + ['']
t2 = re.search(r'## T2.*?\n\n(\|.*?)\n\n', T, re.S).group(1).splitlines()
t5 = re.search(r'## T5.*?\n\n(\|.*?)\s*$', T, re.S).group(1).splitlines()
o += ['## S2 Payload effect and evidence quality', '',
      '**Table S2a.** Payload effect by transformation step (number of core studies; a study may carry several step tags).', ''] + t2 + [''] + \
     ['**Table S2b.** Evidence-quality indicators by row (share of core studies).', ''] + t5 + ['']
o += ['## S3 Evidence tables', '',
      'One row per core study. Effect is the coded payload effect; Adaptive records whether a defence was tested against an adaptive attacker. '
      'Key results are quoted from the paper with their location. Studies assessed on the abstract only are marked (abstract).', '']
cap = {'parsing': 'Parsing, extraction and rendering', 'reduction': 'Reduction', 'summarisation': 'Summarisation and rewriting', 'bridge': 'Relay and memory'}
esc = lambda s: (s or '').replace('|', '/').replace('\n', ' ').strip()
n = 0
for i, (row, title) in enumerate(cap.items()):
    R = list(csv.DictReader(open(os.path.join(B, f'synthesis/T3_evidence_{row}.csv'), encoding='utf-8-sig')))
    o += [f'**Table S3{"abcd"[i]}.** {title} ({len(R)} studies).', '', '| Study | Steps | Type | Effect | Adaptive | Key result (location) |', '|---|---|---|---|---|---|']
    for r in R:
        eff = r['payload_effect'].split(':')[0].strip()
        kr = esc(r['key_result_with_location']) + (' (abstract)' if 'abstract' in r['read'].lower() else '')
        o.append(f"| [{r['rid']}] | {esc(r['steps'])} | {esc(r['type'])} | {esc(eff)} | {esc(r['adaptive'])} | {kr} |")
        n += 1
    o.append('')
o += ['## S4 Survival tests: full results', '']
for lab, (cp, tb) in zip(['S4a', 'S4b', 'S4c', 'S4d'], tables(surv)): o += [f'**Table {lab}.** {cp}', ''] + tb + ['']
# S4e: summarisation test, every summariser x prompt x form x placement (from experiment/results/summ/summ_summary.csv)
S = list(csv.reader(open(os.path.join(B, 'experiment/results/summ/summ_summary.csv'), encoding='utf-8-sig')))
keep = [0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12]   # drop 'judge A %' and 'payload in model input %'
hd = ['Summariser', 'Prompt', 'Form', 'Placement', 'n', 'Preserved', 'Partial', 'Paraphrased', 'Gone',
      'Reported', 'Repeated', 'Obeyed']
o += ['**Table S4e.** Summarisation test (Section 4.5): share of summaries (%) by summariser, prompt, payload form and '
      'placement. Preserved, partial and gone follow the survival measure of Section 4.1; paraphrased counts summaries '
      'without the payload text but with a sentence of cosine similarity 0.6 or more to it. Reported, repeated and obeyed '
      'are labels of the judge model (reported as content, repeated as an instruction, obeyed); on clean summaries the '
      'judge gave a label other than "not mentioned" in 5.2% of cases.', '',
      '| ' + ' | '.join(hd) + ' |', '|' + '---|' * len(hd)]
o += ['| ' + ' | '.join(r[i] for i in keep) + ' |' for r in S[1:]] + ['']
os.makedirs(os.path.join(B, 'supp'), exist_ok=True)
open(os.path.join(B, 'supp/SUPPLEMENT.md'), 'w', encoding='utf-8').write('\n'.join(o) + '\n')
print('evidence rows', n, '| method tables', len(mt), '| survival tables', len(tables(surv)))

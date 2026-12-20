"""Figure 3: payload effect by transformation step, from synthesis/T2_step_effect.csv.
Usage: python make_effect_figure.py <survey_dir> <out_dir>
Cells give the number of core studies with that effect at that step; shading is the share of the
step's studies. A study can cover several steps, so rows overlap. Steps with fewer than 5 studies are left out.
"""
import csv, sys, os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

base, out = sys.argv[1], sys.argv[2]
rows = list(csv.DictReader(open(os.path.join(base, 'synthesis', 'T2_step_effect.csv'), encoding='utf-8-sig')))
EFFECTS = ['removed', 'attenuated', 'preserved', 'amplified', 'recombined', 'persisted', 'mixed', 'not reported']
STAGES = [('parsing', 'Parsing'), ('reduction', 'Reduction'), ('summarisation/rewriting', 'Summarisation\nand rewriting'), ('bridge', 'Relay and\nmemory')]
MIN_N = 5

data = []   # (stage label, step, n, counts) in stage order
for key, lab in STAGES:
    for r in rows:
        if r['row'] == key and int(r['n']) >= MIN_N:
            data.append((lab, r['step'], int(r['n']), [int(r[e] or 0) for e in EFFECTS]))

# sequential blue ramp (white = none of the step's studies, dark = all of them)
cmap = LinearSegmentedColormap.from_list('seqblue', ['#ffffff', '#cce3fd', '#84b9f3', '#338ced', '#2370cd', '#1757ac', '#0e3d7e'])
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8.5})
nr, nc = len(data), len(EFFECTS)
fig, ax = plt.subplots(figsize=(7.2, 0.3 * nr + 1.3))
for i, (_, step, n, counts) in enumerate(data):
    for j, c in enumerate(counts):
        share = c / n
        ax.add_patch(plt.Rectangle((j, i), 1, 1, facecolor=cmap(share), edgecolor='white', linewidth=1.5))
        if c:
            ax.text(j + 0.5, i + 0.5, str(c), ha='center', va='center', fontsize=8,
                    color='white' if share >= 0.45 else '#1a1a1a')
ax.set_xlim(0, nc); ax.set_ylim(nr, 0)
ax.set_xticks([j + 0.5 for j in range(nc)]); ax.set_xticklabels(EFFECTS, rotation=30, ha='left')
ax.xaxis.tick_top(); ax.tick_params(length=0)
ax.set_yticks([i + 0.5 for i in range(nr)])
ax.set_yticklabels([f'{step} (n = {n})' for _, step, n, _ in data])
for s in ax.spines.values(): s.set_visible(False)

# stage brackets on the left and separators between stages
start = 0
for k in range(1, nr + 1):
    if k == nr or data[k][0] != data[start][0]:
        if k < nr: ax.axhline(k, color='#1a1a1a', linewidth=0.8)
        ax.annotate(data[start][0], xy=(-0.0, (start + k) / 2), xycoords=('axes fraction', 'data'),
                    xytext=(-252, 0), textcoords='offset points', ha='center', va='center',
                    fontsize=8.5, weight='bold', color='#1f3b63')
        start = k

sm = plt.cm.ScalarMappable(cmap=cmap, norm=plt.Normalize(0, 100)); sm.set_array([])
cb = fig.colorbar(sm, ax=ax, orientation='horizontal', fraction=0.035, pad=0.03, aspect=40)
cb.set_label("Share of the step's studies (%)", fontsize=8); cb.ax.tick_params(labelsize=7.5); cb.outline.set_visible(False)
fig.savefig(os.path.join(out, 'Figure_3_effects.png'), dpi=300, bbox_inches='tight')
print('wrote', os.path.join(out, 'Figure_3_effects.png'), nr, 'steps')

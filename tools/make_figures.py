"""Figure 1 (content pipeline) and Figure 2 (PRISMA 2020 flow) for the survey. Usage: python -I make_figures.py <out_dir>
Counts in Figure 2 are those of Table 3.2 (draft/03_method.md)."""
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

out = sys.argv[1]
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9})

def box(ax, x, y, w, h, text, fc='#ffffff', ec='#333333', fs=9, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.02,rounding_size=0.08', fc=fc, ec=ec, lw=1))
    ax.text(x + w / 2, y + h / 2, text, ha='center', va='center', fontsize=fs, weight='bold' if bold else 'normal', wrap=True)

def arrow(ax, x1, y1, x2, y2):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle='->', lw=1, color='#333333'))

# ---------- Figure 1: pipeline ----------
fig, ax = plt.subplots(figsize=(10.6, 2.9)); ax.set_xlim(0, 10.8); ax.set_ylim(0.2, 3.0); ax.axis('off')
box(ax, 0.05, 1.45, 1.2, 0.9, 'Untrusted\nsource\n(web, files,\ntools, agents)', fc='#f2f2f2', fs=8)
stages = [('Parsing, extraction\nand rendering\n(Section 5)', 'HTML, PDF, OCR,\nencoding, tool output'),
          ('Reduction\n(Section 6)', 'chunking, retrieval,\nreranking, filtering,\ncompression'),
          ('Summarisation\nand rewriting\n(Section 7)', 'summary, paraphrase,\nsanitising rewrite,\ntranslation'),
          ('Relay and memory\n(Section 8)', 'agent handoff,\nmemory write,\nretrieval of memory')]
x = 1.55
for title, sub in stages:
    box(ax, x, 1.45, 1.75, 0.9, title, fc='#dce6f2', bold=True, fs=8.5)
    ax.text(x + 0.875, 1.25, sub, ha='center', va='top', fontsize=7.5, color='#333333')
    arrow(ax, x - 0.3, 1.9, x - 0.02, 1.9)
    x += 2.05
box(ax, x, 1.45, 0.85, 0.9, 'Model\ncontext', fc='#f2f2f2', fs=8)
arrow(ax, x - 0.3, 1.9, x - 0.02, 1.9)
ax.text(5.4, 2.75, 'At each stage a payload may be removed, attenuated, preserved, amplified, recombined or persisted',
        ha='center', fontsize=8.5, style='italic')
fig.savefig(f'{out}/Figure_1_pipeline.png', dpi=300, bbox_inches='tight'); plt.close(fig)

# ---------- Figure 2: PRISMA 2020 ----------
fig, ax = plt.subplots(figsize=(8.2, 9.6)); ax.set_xlim(0, 10); ax.set_ylim(-0.2, 12); ax.axis('off')
L, W, R, RW = 0.4, 5.0, 6.0, 3.6
for y, lab in [(10.2, 'Identification'), (6.6, 'Screening'), (3.4, 'Eligibility'), (0.9, 'Included')]:
    ax.text(0.05, y, lab, rotation=90, va='center', ha='center', fontsize=9, weight='bold', color='#1f3b63')
box(ax, L, 9.5, W, 1.9, 'Records identified (n = 3,617)\n arXiv searches: 323\n Semantic Scholar (new): 228\n Snowballing round 1: 555\n Snowballing round 2: 2,509\n Other leads: 2', fs=8.5)
box(ax, R, 9.9, RW, 1.1, 'Not screened (n = 2)\n leads added directly: 2', fs=7.8)
arrow(ax, L + W, 10.45, R, 10.45)
box(ax, L, 7.3, W, 1.2, 'Records screened on title or abstract\n(n = 3,615)', fs=8.5)
arrow(ax, L + W / 2, 9.5, L + W / 2, 8.5)
box(ax, R, 7.0, RW, 1.8, 'Removed at screening\n excluded: 2,979\n background (context only): 153\n duplicates: 4', fs=7.8)
arrow(ax, L + W, 7.9, R, 7.9)
box(ax, L, 5.3, W, 1.2, 'Forwarded to the reading list (n = 458)\n first pass 121 + audit 358 + leads 2\n − duplicates 23', fs=8.5)
arrow(ax, L + W / 2, 7.3, L + W / 2, 6.5)
box(ax, L, 3.4, W, 1.0, 'Reports sought (n = 458)', fs=8.5)
arrow(ax, L + W / 2, 5.3, L + W / 2, 4.4)
box(ax, R, 3.4, RW, 1.0, 'Reports not retrieved (n = 25)', fs=7.8)
arrow(ax, L + W, 3.9, R, 3.9)
box(ax, L, 1.7, W, 1.0, 'Reports assessed for eligibility (n = 433)', fs=8.5)
arrow(ax, L + W / 2, 3.4, L + W / 2, 2.7)
box(ax, R, 1.2, RW, 2.0, 'Not included as core (n = 111)\n not a research report: 23\n excluded: 40\n background: 23\n undecided (abstract only): 16\n supporting (cited for context): 9', fs=7.8)
arrow(ax, L + W, 2.2, R, 2.2)
box(ax, L, 0.0, W, 1.2, 'Core studies included (n = 322)\nreduction 141 · relay/memory 88 · parsing 70\nsummarisation/rewriting 23', fc='#dce6f2', fs=8.5, bold=False)
arrow(ax, L + W / 2, 1.7, L + W / 2, 1.2)
fig.savefig(f'{out}/Figure_2_prisma.png', dpi=300, bbox_inches='tight'); plt.close(fig)
print('figures written')

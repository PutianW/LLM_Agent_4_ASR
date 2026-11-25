"""The report's figures, from results/tables/figures_data.json (analysis/figures_data.py). Static PNG and PDF in
results/figures/; scores only. Runs in the plot env (analysis/requirements-plot.txt):
  /opt/p10/venvs/plot/bin/python -I analysis/plot_figures.py
Colors follow the dataviz reference palette (light mode): categorical slots 1-3 (blue, orange, aqua), which the palette
documents as passing every pair of the colorblind and normal-vision checks; text in the primary/secondary ink; a
recessive grid. Every figure has a table view in results/tables/.
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / 'results' / 'tables' / 'figures_data.json').read_text())
OUT = ROOT / 'results' / 'figures'
BLUE, ORANGE, AQUA = '#2a78d6', '#eb6834', '#1baf7a'
INK, INK2, GRID, SURFACE = '#0b0b0b', '#52514e', '#e4e3df', '#fcfcfb'
plt.rcParams.update({
    'font.family': 'DejaVu Sans', 'font.size': 9, 'axes.edgecolor': GRID, 'axes.labelcolor': INK2,
    'xtick.color': INK2, 'ytick.color': INK, 'text.color': INK, 'axes.titlesize': 10, 'axes.titleweight': 'bold',
    'axes.titlelocation': 'left', 'figure.facecolor': SURFACE, 'axes.facecolor': SURFACE, 'savefig.facecolor': SURFACE,
    'axes.spines.top': False, 'axes.spines.right': False, 'legend.frameon': False,
})


def systems(split):
    return {s['key']: s for s in DATA['splits'][split]['systems']}


def style(ax, xlabel):
    ax.grid(axis='x', color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_xlabel(xlabel)
    ax.tick_params(axis='y', length=0)


def dot(ax, y, s, metric, color, marker='o', label=None, value_side='right'):
    v, (lo, hi) = 100 * s[metric], (100 * s[f'{metric}_ci'][0], 100 * s[f'{metric}_ci'][1])
    ax.plot([lo, hi], [y, y], color=color, linewidth=1.6, solid_capstyle='round', zorder=2)
    ax.plot([v], [y], marker=marker, markersize=6.5, color=color, markeredgecolor=SURFACE, markeredgewidth=1.2,
            linestyle='none', zorder=3, label=label)
    ax.annotate(f'{v:.1f}', (hi if value_side == 'right' else lo, y), xytext=(4 if value_side == 'right' else -4, 0),
                textcoords='offset points', va='center', ha='left' if value_side == 'right' else 'right',
                fontsize=8, color=INK2)


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f'{name}.png', dpi=200, bbox_inches='tight')
    fig.savefig(OUT / f'{name}.pdf', bbox_inches='tight')
    plt.close(fig)


def e1_main():
    """Core entity accuracy of E1's systems on Eval-10 and Test-B with 95% bootstrap intervals over calls."""
    order = [('b0', 'B0 (OWSM-CTC)'), ('b1q', 'B1-Q (Qwen, no tools)'), ('agent', 'Agent (Qwen + tools)'),
             ('b1f', 'B1-F (Gemini, no tools)')]
    fig, ax = plt.subplots(figsize=(6.4, 2.9))
    for split, color, off, name in (('eval10', BLUE, 0.16, 'Eval-10'), ('testB', ORANGE, -0.16, 'Test-B')):
        sy = systems(split)
        n = DATA['splits'][split]
        for i, (key, _) in enumerate(order):
            dot(ax, len(order) - 1 - i + off, sy[key], 'acc', color,
                label=f"{name} ({n['n_calls']} calls, {sy[key]['n_entities']:,} entities)" if i == 0 else None)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([lab for _, lab in reversed(order)])
    ax.set_xlim(58, 93)
    style(ax, 'Core entity accuracy (%), 95% bootstrap interval over calls')
    ax.set_title('E1: core entity accuracy')
    ax.legend(loc='upper right', fontsize=8)
    save(fig, 'e1_main')


def ablations():
    """E2, E3 and E4 on Eval-10: entity accuracy (top) and WER (bottom) of each variant, with B0 for reference."""
    sy = systems('eval10')
    groups = [
        ('E2: agentic flow', [('agent', '(b) ReAct (default)'), ('e2a_ctc', '(a) fixed pipeline,\nCTC check only'),
                              ('e2a_full', '(a) fixed pipeline,\nfull harness')]),
        ('E3: tools', [('e3_none', 'no tools'), ('e3_asr', 'ASR tools only'), ('e3_kb', 'knowledge tools only'),
                       ('agent', 'both (default)')]),
        ('E4: harness', [('agent', 'full harness (default)'), ('e4_noev', 'no evidence rule'),
                         ('e4_noctc', 'no CTC check'), ('e4_none', 'no evidence rule,\nno CTC check'),
                         ('e4_nocontract', 'no output contract')]),
    ]
    fig, axes = plt.subplots(2, 3, figsize=(11.5, 5.6), gridspec_kw={'height_ratios': [1, 1]})
    for col, (title, rows) in enumerate(groups):
        for row, (metric, xlabel, lim) in enumerate((('acc', 'Core entity accuracy (%)', (60, 82)),
                                                      ('wer', 'WER (%)', (7.5, 12.2)))):
            ax = axes[row][col]
            b0 = 100 * sy['b0'][metric]
            ax.axvline(b0, color=INK2, linewidth=1, linestyle=(0, (3, 3)), zorder=1)
            ax.annotate('B0', (b0, len(rows) - 0.45), xytext=(3, 0), textcoords='offset points', fontsize=8,
                        color=INK2, va='center')
            for i, (key, _) in enumerate(rows):
                default = key == 'agent'
                dot(ax, len(rows) - 1 - i, sy[key], metric, BLUE, marker='D' if default else 'o')
            ax.set_yticks(range(len(rows)))
            ax.set_yticklabels([lab for _, lab in reversed(rows)], fontsize=8)
            ax.set_ylim(-0.6, len(rows) - 0.3)
            ax.set_xlim(*lim)
            style(ax, xlabel)
            if row == 0:
                ax.set_title(title)
    fig.suptitle('Ablations on Eval-10 (diamond: the default agent; whiskers: 95% bootstrap interval over the 11 calls)',
                 x=0.01, ha='left', fontsize=9, color=INK2)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    save(fig, 'ablations_eval10')


def accuracy_harm():
    """Accuracy against harm on Eval-10: segments made worse, and the harmful edit rate."""
    sy = systems('eval10')
    short = {'b0': 'B0', 'b1q': 'B1-Q', 'b1f': 'B1-F', 'agent': 'Agent', 'e2a_ctc': 'E2 (a) CTC only',
             'e2a_full': 'E2 (a) full harness', 'e3_none': 'E3 no tools', 'e3_asr': 'E3 ASR only',
             'e3_kb': 'E3 knowledge only', 'e4_noev': 'E4 no evidence rule', 'e4_noctc': 'E4 no CTC check',
             'e4_none': 'E4 no checks', 'e4_nocontract': 'E4 no contract'}
    group = {'b0': 0, 'b1q': 0, 'b1f': 0, 'agent': 1, 'e2a_ctc': 1, 'e2a_full': 1, 'e3_none': 1, 'e3_asr': 1,
             'e3_kb': 1, 'e4_noev': 2, 'e4_noctc': 2, 'e4_none': 2, 'e4_nocontract': 2}
    colors = [BLUE, ORANGE, AQUA]
    names = ['Baselines', 'Agent, E2 and E3', 'E4 harness variants']
    # label offsets (points) chosen after looking at the rendered figure, to keep labels apart
    off = {
        'worse': {'b0': (6, 0), 'b1q': (-6, 0), 'b1f': (6, 0), 'agent': (6, -8), 'e2a_ctc': (6, 6),
                  'e2a_full': (-6, 0), 'e3_none': (-6, 0), 'e3_asr': (-6, -6), 'e3_kb': (-6, 7), 'e4_noev': (6, 7),
                  'e4_noctc': (6, -8), 'e4_none': (-6, 0), 'e4_nocontract': (6, 0)},
        'harmful_edit_rate': {'b1q': (-6, 0), 'b1f': (6, 0), 'agent': (-6, 0), 'e2a_ctc': (6, 3),
                              'e2a_full': (-6, 0), 'e3_none': (-6, 0), 'e3_asr': (-6, -7), 'e3_kb': (-6, 9),
                              'e4_noev': (6, 10), 'e4_noctc': (0, -11), 'e4_none': (6, 0), 'e4_nocontract': (6, 0)},
    }
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.3))
    for ax, (metric, xlabel, title) in zip(axes, (
            ('worse', 'Segments made worse (of 1,849)', 'Accuracy against segments made worse'),
            ('harmful_edit_rate', 'Harmful edit rate (%): worse / segments whose WER changed',
             'Accuracy against the harmful edit rate'))):
        for key, s in sy.items():
            x = s[metric]
            if x is None:
                continue
            x = 100 * x if metric == 'harmful_edit_rate' else x
            ax.plot([x], [100 * s['acc']], marker='o', markersize=7, color=colors[group[key]],
                    markeredgecolor=SURFACE, markeredgewidth=1.2, linestyle='none', zorder=3)
            dx, dy = off[metric].get(key, (6, 0))
            ax.annotate(short[key], (x, 100 * s['acc']), xytext=(dx, dy), textcoords='offset points', fontsize=7.5,
                        color=INK, va='center', ha='left' if dx > 0 else 'right' if dx < 0 else 'center')
        ax.grid(color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        if metric == 'harmful_edit_rate':
            ax.set_xlim(3, 80)
        ax.set_xlabel(xlabel)
        ax.set_ylabel('Core entity accuracy (%)')
        ax.set_title(title)
    for c, n in zip(colors, names):
        axes[0].plot([], [], marker='o', color=c, linestyle='none', label=n)
    axes[0].legend(loc='upper right', fontsize=8)
    fig.suptitle('Eval-10: up and to the left is better (more entities right, fewer segments harmed)', x=0.01, ha='left',
                 fontsize=9, color=INK2)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    save(fig, 'accuracy_harm_eval10')


if __name__ == '__main__':
    e1_main()
    ablations()
    accuracy_harm()
    print('figures:', sorted(p.name for p in OUT.iterdir()))

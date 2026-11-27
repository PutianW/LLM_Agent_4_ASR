"""The report's figures, from results/tables/figures_data.json (analysis/figures_data.py); scores only. Runs in the plot
env (analysis/requirements-plot.txt):
  /opt/p10/venvs/plot/bin/python -I analysis/plot_figures.py [screen] [report] [slides]
  screen (the default): e1_main, ablations_eval10, accuracy_harm_eval10 (PNG and PDF, screen size) in results/figures/,
          labelled with the run codes of results/ and steps/ (B0, E2 (a), ...)
  report: accuracy_worse_col.pdf, sized for one column of the spconf report (86 mm), 7 pt text, in report/figures/
  slides: e1_main_slide, ablations_delta_slide (paired differences from Agent), accuracy_worse_slide, harm_sources_slide
          (Agent's kept edits by the origin of their words, results/tables/auto_errors_eval10.json): PNG for a 16:9
          slide (13.33 x 7.5 in) placed at about 1:1, 13-16 pt text, in report/figures/
The report and slide figures use the names of report/names.md (Baseline-ASR, Agent-KB, ...).
Colors follow the dataviz reference palette (light mode): categorical slots 1-3 (blue, orange, aqua), which the palette
documents as passing every pair of the colorblind and normal-vision checks; text in the primary/secondary ink; a
recessive grid. Every figure has a table view in results/tables/.
"""
import json
import sys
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


COL_W = 3.39  # spconf: 178 mm text width, 6 mm column gap -> 86 mm columns
PRESENT = ROOT / 'report' / 'figures'  # the report's and the slides' figures
# report/names.md: the names the report and the slides use for each system (results/ keeps the run codes)
NAME = {'b0': 'Baseline-ASR', 'b1q': 'Baseline-Qwen', 'b1f': 'Baseline-Gemini', 'agent': 'Agent',
        'e2a_ctc': 'Agent-Pipeline, CTC check only', 'e2a_full': 'Agent-Pipeline, full harness',
        'e3_none': 'Agent-NoTools', 'e3_asr': 'Agent-ASR', 'e3_kb': 'Agent-KB', 'e4_noev': 'w/o evidence rule',
        'e4_noctc': 'w/o CTC check', 'e4_none': 'w/o both checks', 'e4_nocontract': 'w/o JSON contract'}
POINT_LABEL = {**NAME, 'e2a_ctc': 'Agent-Pipeline,\nCTC check only', 'e2a_full': 'Agent-Pipeline,\nfull harness'}
E1_ORDER = [('b0', 'Baseline-ASR (OWSM-CTC)'), ('b1q', 'Baseline-Qwen (no tools)'), ('agent', 'Agent (Qwen + tools)'),
            ('b1f', 'Baseline-Gemini (no tools)')]
GROUP = {'b0': 0, 'b1q': 0, 'b1f': 0, 'agent': 1, 'e2a_ctc': 1, 'e2a_full': 1, 'e3_none': 1, 'e3_asr': 1,
         'e3_kb': 1, 'e4_noev': 2, 'e4_noctc': 2, 'e4_none': 2, 'e4_nocontract': 2}
GROUP_NAMES = ['Baselines', 'Agent, flow/tool ablations', 'Harness ablation']
GROUP_COLORS = [INK2, BLUE, AQUA]  # baselines gray, agent family blue, harness variants aqua; orange = errors only


def save_as(fig, name, kinds, dpi=200):
    """Save to report/figures/ without timestamps, so that a redraw of unchanged data gives the same files."""
    PRESENT.mkdir(parents=True, exist_ok=True)
    for kind in kinds:
        meta = {'CreationDate': None} if kind == 'pdf' else {}
        fig.savefig(PRESENT / f'{name}.{kind}', dpi=dpi, bbox_inches='tight', pad_inches=0.02, metadata=meta)
    plt.close(fig)


def e1_dots(ax, ms, lw, value_size, label_fmt):
    """E1's four systems on both test splits: a dot per system and split with its 95% interval."""
    for split, color, off, name in (('eval10', BLUE, 0.16, 'Eval-10'), ('testB', AQUA, -0.16, 'Test-B')):
        sy, n = systems(split), DATA['splits'][split]
        for i, (key, _) in enumerate(E1_ORDER):
            s, y = sy[key], len(E1_ORDER) - 1 - i + off
            v, lo, hi = 100 * s['acc'], 100 * s['acc_ci'][0], 100 * s['acc_ci'][1]
            ax.plot([lo, hi], [y, y], color=color, linewidth=lw, solid_capstyle='round', zorder=2)
            ax.plot([v], [y], marker='o', markersize=ms, color=color, markeredgecolor='white', markeredgewidth=0.8,
                    linestyle='none', zorder=3, label=label_fmt(name, n, s) if i == 0 else None)
            ax.annotate(f'{v:.1f}', (hi, y), xytext=(3, 0), textcoords='offset points', va='center', ha='left',
                        fontsize=value_size, color=INK2)
    ax.set_yticks(range(len(E1_ORDER)))
    ax.set_yticklabels([lab for _, lab in reversed(E1_ORDER)])
    ax.set_ylim(-0.5, len(E1_ORDER) - 0.5)
    ax.grid(axis='x', color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.tick_params(axis='y', length=0)


def accuracy_worse_broken(name, kinds, size, fs, ms, off, ratio, white):
    """Accuracy against segments made worse on Eval-10, with a broken y axis so that Baseline-Gemini fits."""
    sy = systems('eval10')
    face = {'figure.facecolor': 'white', 'axes.facecolor': 'white', 'savefig.facecolor': 'white'} if white else {}
    with plt.rc_context({'font.size': fs, 'axes.labelsize': fs, 'xtick.labelsize': fs - 0.5,
                         'ytick.labelsize': fs - 0.5, 'legend.fontsize': fs - 0.5, **face}):
        fig, (top, bot) = plt.subplots(2, 1, sharex=True, figsize=size,
                                       gridspec_kw={'height_ratios': [1, ratio], 'hspace': 0.08})
        for ax in (top, bot):
            for key, s in sy.items():
                x, y = s['worse'], 100 * s['acc']
                ax.plot([x], [y], marker='o', markersize=ms, color=GROUP_COLORS[GROUP[key]], markeredgecolor='white',
                        markeredgewidth=0.7 * ms / 4.2, linestyle='none', zorder=3)
                dx, dy = off[key]
                ax.annotate(POINT_LABEL[key], (x, y), xytext=(dx, dy), textcoords='offset points', fontsize=fs - 0.8,
                            color=INK, va='center', ha='left' if dx > 0 else 'right' if dx < 0 else 'center',
                            clip_on=True, linespacing=0.95)
            ax.grid(color=GRID, linewidth=0.6 * ms / 4.2)
            ax.set_axisbelow(True)
        top.set_ylim(85.8, 89.2)
        top.set_yticks([87, 89])
        bot.set_ylim(64.6, 77.0)
        bot.set_xlim(-25, 790)
        top.spines['bottom'].set_visible(False)
        top.tick_params(axis='x', length=0)
        for ax, y, k in ((top, 0, ratio), (bot, 1, 1)):  # break marks on the y axis
            ax.plot([-0.015, 0.015], [y - 0.02 * k, y + 0.02 * k], transform=ax.transAxes, color=INK2,
                    linewidth=0.8 * ms / 4.2, clip_on=False)
        bot.set_xlabel('Segments made worse (of 1,849)')
        fig.supylabel('Core-entity accuracy (%)', x=0.0, fontsize=fs, color=INK2)
        for c, n in zip(GROUP_COLORS, GROUP_NAMES):
            top.plot([], [], marker='o', markersize=ms, color=c, linestyle='none', label=n)
        top.legend(loc='center right', ncol=1, handletextpad=0.2, borderaxespad=0.1, labelspacing=0.15,
                   bbox_to_anchor=(1.0, 0.45))
        save_as(fig, name, kinds)


def report_accuracy_worse():
    off = {'b0': (4, -5), 'b1q': (0, -7), 'b1f': (5, 0), 'agent': (-4, -4), 'e2a_ctc': (4, 3), 'e2a_full': (-4, 3),
           'e3_none': (4, 0), 'e3_asr': (-4, 0), 'e3_kb': (-4, 4), 'e4_noev': (4, 4), 'e4_noctc': (4, -4),
           'e4_none': (-3, -6), 'e4_nocontract': (4, 0)}
    accuracy_worse_broken('accuracy_worse_col', ['pdf'], (COL_W, 2.15), 7, 4.2, off, 5.4, True)


def slide_e1():
    with plt.rc_context({'font.size': 15, 'axes.labelsize': 15, 'xtick.labelsize': 14, 'ytick.labelsize': 16,
                         'legend.fontsize': 14, 'figure.facecolor': 'white', 'axes.facecolor': 'white', 'savefig.facecolor': 'white'}):
        fig, ax = plt.subplots(figsize=(12.0, 4.6))
        e1_dots(ax, 11, 3.0, 14, lambda name, n, s: f"{name} ({n['n_calls']} calls, {s['n_entities']:,} entities)")
        ax.set_xlim(58, 93)
        ax.set_xlabel('Core-entity accuracy (%) with 95% bootstrap interval over calls')
        ax.legend(loc='lower left', bbox_to_anchor=(0.0, 0.99), ncol=2, handletextpad=0.4, borderaxespad=0.1,
                  columnspacing=2.0)
        save_as(fig, 'e1_main_slide', ['png'])


def slide_ablations_delta():
    """The flow, tool and harness ablations on Eval-10 as paired differences from Agent, with 95% paired bootstrap
    intervals over the 11 calls (results/tables/significance_eval10.json, analysis/stats.py, whose keys are the run
    codes). Gray: the interval includes 0."""
    pairs = json.loads((ROOT / 'results' / 'tables' / 'significance_eval10.json').read_text())['pairs']
    vs_agent = {p['b']: p for p in pairs if p['a'] == 'Agent'}
    b0 = next(p for p in pairs if p['a'] == 'B0' and p['b'] == 'Agent')
    rows = [(NAME['e2a_ctc'], 'E2 (a) CTC only'), (NAME['e2a_full'], 'E2 (a) full harness'),
            (NAME['e3_none'], 'E3 none'), (NAME['e3_asr'], 'E3 ASR'), (NAME['e3_kb'], 'E3 knowledge'),
            (NAME['e4_noev'], 'E4 no evidence rule'), (NAME['e4_noctc'], 'E4 no CTC check'),
            (NAME['e4_none'], 'E4 no checks'), (NAME['e4_nocontract'], 'E4 no contract')]
    groups = [('Flow', 0, 1), ('Tools', 2, 4), ('Harness', 5, 8)]  # first and last row of each group
    muted = '#a8a7a2'
    with plt.rc_context({'font.size': 14, 'axes.labelsize': 14, 'xtick.labelsize': 13, 'ytick.labelsize': 14,
                         'figure.facecolor': 'white', 'axes.facecolor': 'white', 'savefig.facecolor': 'white'}):
        fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.6), sharey=True, gridspec_kw={'width_ratios': [1.2, 1]})
        ys = list(range(len(rows)))[::-1]
        panels = ((axes[0], 'd_acc', 'd_acc_ci', -100 * b0['d_acc'], 1, 'Accuracy minus Agent (points)'),
                  (axes[1], 'd_wer', 'd_wer_ci', -100 * b0['d_wer'], 2, 'WER minus Agent (points)'))
        for ax, key, ci_key, b0_x, digits, xlabel in panels:
            for y in (len(rows) - 2.5, len(rows) - 5.5):  # between the flow, tool and harness rows
                ax.axhline(y, color=GRID, linewidth=1.0, zorder=0)
            ax.axvline(0, color=INK, linewidth=1.4, zorder=1)
            ax.axvline(b0_x, color=INK2, linewidth=1.3, linestyle=(0, (3, 3)), zorder=1)
            top = len(rows) - 0.45
            b0_left = b0_x < 0  # the label of the line further left goes on its left side
            ax.annotate('Baseline-ASR', (b0_x, top), xytext=(-4 if b0_left else 4, 0), textcoords='offset points',
                        fontsize=13, color=INK2, va='center', ha='right' if b0_left else 'left')
            ax.annotate('Agent', (0, top), xytext=(4 if b0_left else -4, 0), textcoords='offset points',
                        fontsize=13, color=INK, va='center', ha='left' if b0_left else 'right')
            for y, (_, name) in zip(ys, rows):
                pr = vs_agent[name]
                v, lo, hi = 100 * pr[key], 100 * pr[ci_key][0], 100 * pr[ci_key][1]
                color = BLUE if (lo > 0 or hi < 0) else muted
                ax.plot([lo, hi], [y, y], color=color, linewidth=2.6, solid_capstyle='round', zorder=2)
                ax.plot([v], [y], marker='o', markersize=10, color=color, markeredgecolor='white',
                        markeredgewidth=1.2, linestyle='none', zorder=3)
                text = f'{v:+.{digits}f}'
                if float(text) == 0:
                    text = f'{0:.{digits}f}'
                neg = text.startswith('-')  # negative values are labelled on the left, away from the zero line
                ax.annotate(text.replace('-', '−'), (lo if neg else hi, y), xytext=(-5 if neg else 5, 0),
                            textcoords='offset points', va='center', ha='right' if neg else 'left', fontsize=13,
                            color=INK2, zorder=4,  # a white box keeps the reference lines from crossing the value
                            bbox={'boxstyle': 'square,pad=0.08', 'facecolor': 'white', 'edgecolor': 'none'})
            ax.set_xlabel(xlabel)
            ax.grid(axis='x', color=GRID, linewidth=0.8)
            ax.set_axisbelow(True)
            ax.tick_params(axis='y', length=0)
        axes[0].set_xlim(-10.3, 8.5)
        axes[1].set_xlim(-1.0, 1.95)
        axes[0].set_yticks(ys)
        axes[0].set_yticklabels([lab for lab, _ in rows])
        axes[0].set_ylim(-0.6, len(rows) - 0.1)
        for name, first, last in groups:  # group names to the right of the WER panel
            axes[1].annotate(name, (1.02, (ys[first] + ys[last]) / 2), xycoords=('axes fraction', 'data'),
                             va='center', ha='left', fontsize=14, fontweight='bold', color=INK2)
        fig.tight_layout(w_pad=1.5)
        save_as(fig, 'ablations_delta_slide', ['png'])


def slide_accuracy_worse():
    off = {'b0': (10, -10), 'b1q': (0, -16), 'b1f': (10, 0), 'agent': (-10, -8), 'e2a_ctc': (10, 7),
           'e2a_full': (-10, 7), 'e3_none': (10, 0), 'e3_asr': (-10, 0), 'e3_kb': (-10, 8), 'e4_noev': (10, 9),
           'e4_noctc': (10, -9), 'e4_none': (-8, -14), 'e4_nocontract': (10, 0)}
    accuracy_worse_broken('accuracy_worse_slide', ['png'], (8.4, 5.6), 14, 10.5, off, 5.0, True)


def slide_harm_sources():
    """Agent's kept edits on Eval-10 by the origin of the words they bring in: the shares that are helpful, neutral and
    harmful, each edit applied alone to h0 (analysis/auto_errors.py; counted from the logs, no manual labels)."""
    r = json.loads((ROOT / 'results' / 'tables' / 'auto_errors_eval10.json').read_text())
    rows_data = r['kept']['by_origin_row']
    kinds = [('helpful', 'Helpful', BLUE, 'white'), ('neutral', 'Neutral', '#c9c8c3', INK),
             ('harmful', 'Harmful', ORANGE, 'white')]
    rows = [('new words in two or more groups', 'New words in 2+ groups'),
            ('new words in Whisper only', 'New words in Whisper only'),
            ('new words in 5-best only', 'New words in 5-best only'),
            ('new words in word list only', 'New words in word list only'),
            ('only words of h0', 'Only words of h0'), ('deletes only', 'Delete words only')]
    if any(rows_data['other'].values()):
        rows.append(('other', 'Other'))
    with plt.rc_context({'font.size': 15, 'xtick.labelsize': 14, 'ytick.labelsize': 15, 'legend.fontsize': 15,
                         'figure.facecolor': 'white', 'axes.facecolor': 'white', 'savefig.facecolor': 'white'}):
        fig, ax = plt.subplots(figsize=(7.6, 4.3))
        for y, (key, _) in zip(range(len(rows))[::-1], rows):
            counts = [rows_data[key][k] for k, *_ in kinds]
            total, left = sum(counts), 0.0
            for (_, label, color, ink), c in zip(kinds, counts):
                w = 100 * c / total
                ax.barh(y, w, left=left, height=0.62, color=color, edgecolor='white', linewidth=2,
                        label=label if y == len(rows) - 1 else None)
                if label != 'Neutral' and w >= 9:
                    ax.annotate(f'{w:.0f}%', (left + w / 2, y), ha='center', va='center', fontsize=14,
                                fontweight='bold', color=ink)
                left += w
            ax.annotate(f'n = {total:,}', (100, y), xytext=(8, 0), textcoords='offset points', va='center',
                        ha='left', fontsize=13, color=INK2)
        ax.set_yticks(range(len(rows)))
        ax.set_yticklabels([lab for _, lab in reversed(rows)])
        ax.set_xlim(0, 100)
        ax.set_xticks([0, 25, 50, 75, 100])
        ax.set_xticklabels(['0', '25', '50', '75', '100%'])
        ax.tick_params(axis='y', length=0)
        ax.spines['left'].set_visible(False)
        ax.set_xlabel('Share of the kept edits')
        ax.legend(loc='lower left', bbox_to_anchor=(0.0, 1.0), ncol=3, handletextpad=0.4, borderaxespad=0.2,
                  columnspacing=1.4, frameon=False)
        save_as(fig, 'harm_sources_slide', ['png'])


if __name__ == '__main__':
    targets = sys.argv[1:] or ['screen']
    if 'screen' in targets:
        e1_main()
        ablations()
        accuracy_harm()
    if 'report' in targets:
        report_accuracy_worse()
    if 'slides' in targets:
        slide_e1()
        slide_ablations_delta()
        slide_accuracy_worse()
        slide_harm_sources()
    print('figures:', sorted(p.name for p in (OUT if targets == ['screen'] else PRESENT).iterdir()))

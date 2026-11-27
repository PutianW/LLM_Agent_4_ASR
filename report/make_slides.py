"""Builds report/slides.pptx, the 7-minute final presentation (16:9, 9 slides), with python-pptx.

All text is in editable text boxes or native tables, the system diagram is native shapes, and the plots are the PNGs in
report/figures/ (analysis/plot_figures.py slides). Each slide's speaker notes hold its talking points and its time.
Numbers come from results/tables/ and steps/ (see report/report.tex). Systems and experiments are named as in
report/names.md.
Runs in the plot env: /opt/p10/venvs/plot/bin/python -I report/make_slides.py
"""
import datetime
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / 'report' / 'figures'
OUT = ROOT / 'report' / 'slides.pptx'
FONT = 'Calibri'
INK, INK2, MUTED = '0B0B0B', '52514E', '8A8984'
BLUE, ORANGE, AQUA = '2A78D6', 'EB6834', '1BAF7A'
LIGHT_BLUE, LIGHT_GRAY, LINE = 'EEF4FD', 'F3F2EE', 'D8D7D2'
W, H = 13.333, 7.5
N_SLIDES = 9
SHORT_TITLE = 'LLM agents for named-entity correction in ASR'


def rgb(h):
    return RGBColor.from_string(h)


def style_run(run, size=18, bold=False, color=INK, italic=False):
    f = run.font
    f.name, f.size, f.bold, f.italic = FONT, Pt(size), bold, italic
    f.color.rgb = rgb(color)


def add_bullet(paragraph, char='•', indent=0.28, level=0):
    """A hanging bullet; python-pptx has no API for bullets in a text box."""
    p_pr = paragraph._p.get_or_add_pPr()
    left = Inches(indent * (level + 1))
    p_pr.set('marL', str(int(left)))
    p_pr.set('indent', str(-int(Inches(indent))))
    bu_font = etree.SubElement(p_pr, qn('a:buFont'))
    bu_font.set('typeface', 'Arial')
    bu_char = etree.SubElement(p_pr, qn('a:buChar'))
    bu_char.set('char', char)


def text_box(slide, x, y, w, h, paras, anchor=MSO_ANCHOR.TOP, fill=None, line=None, margin=0.08):
    """paras: list of dicts {runs: [(text, {size, bold, color, italic})], bullet, level, after, align}."""
    if fill or line:
        shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        shape.adjustments[0] = 0.06
        if fill:
            shape.fill.solid()
            shape.fill.fore_color.rgb = rgb(fill)
        else:
            shape.fill.background()
        if line:
            shape.line.color.rgb = rgb(line)
            shape.line.width = Pt(1)
        else:
            shape.line.fill.background()
        shape.shadow.inherit = False
    else:
        shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = shape.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = anchor
    for side in ('left', 'right', 'top', 'bottom'):
        setattr(tf, f'margin_{side}', Inches(margin))
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = para.get('align', PP_ALIGN.LEFT)
        p.space_after = Pt(para.get('after', 6))
        for text, style in para['runs']:
            if text == '\n':  # a line break inside the paragraph
                p.add_line_break()
                continue
            r = p.add_run()
            r.text = text
            style_run(r, **style)
        if para.get('bullet'):
            add_bullet(p, level=para.get('level', 0))
    return shape


def P(*runs, bullet=False, level=0, after=6, align=PP_ALIGN.LEFT):
    """A paragraph from runs; a run is a string or (string, {format})."""
    rs = [(r, {}) if isinstance(r, str) else r for r in runs]
    return {'runs': rs, 'bullet': bullet, 'level': level, 'after': after, 'align': align}


def fmt(text, **kw):
    return (text, kw)


def set_title(slide, text, size=30):
    t = slide.shapes.title
    t.left, t.top, t.width, t.height = Inches(0.6), Inches(0.32), Inches(12.1), Inches(0.85)
    tf = t.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    for i, line in enumerate(text.split('\n')):
        if i:
            p.add_line_break()
        r = p.add_run()
        r.text = line
        style_run(r, size=size, bold=True, color=INK)


def footer(slide, k):
    text_box(slide, 0.6, 7.05, 8.0, 0.35, [P(fmt(SHORT_TITLE, size=11, color=MUTED))])
    text_box(slide, 11.7, 7.05, 1.05, 0.35, [P(fmt(f'{k} / {N_SLIDES}', size=11, color=MUTED), align=PP_ALIGN.RIGHT)])


def notes(slide, seconds, points):
    body = f'Time: about {seconds} s\n' + '\n'.join(f'- {pt}' for pt in points)
    slide.notes_slide.notes_text_frame.text = body


def picture(slide, name, x, y, w=None, h=None):
    path = FIG / name
    kw = {}
    if w is not None:
        kw['width'] = Inches(w)
    if h is not None:
        kw['height'] = Inches(h)
    return slide.shapes.add_picture(str(path), Inches(x), Inches(y), **kw)


def box(slide, x, y, w, h, title, body, fill=LIGHT_GRAY, title_color=INK, body_color=INK2, size=15, line=None):
    paras = [P(fmt(title, size=size + 1, bold=True, color=title_color), after=4, align=PP_ALIGN.CENTER)]
    for b in body:
        paras.append(P(fmt(b, size=size, color=body_color), after=2, align=PP_ALIGN.CENTER))
    return text_box(slide, x, y, w, h, paras, anchor=MSO_ANCHOR.MIDDLE, fill=fill, line=line)


def arrow(slide, x1, y1, x2, y2, color=INK2, both=False, width=2.0):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = rgb(color)
    c.line.width = Pt(width)
    ln = c.line._get_or_add_ln()
    for tag in (['a:headEnd'] if both else []) + ['a:tailEnd']:
        e = etree.SubElement(ln, qn(tag))
        e.set('type', 'triangle')
        e.set('w', 'med')
        e.set('len', 'med')
    return c


def callout(slide, x, y, w, h, head, text, color=BLUE, size=15, anchor=MSO_ANCHOR.MIDDLE):
    return text_box(slide, x, y, w, h, [P(fmt(head, size=size + 3, bold=True, color=color), after=2),
                                         P(fmt(text, size=size, color=INK))],
                    fill=LIGHT_GRAY, anchor=anchor, margin=0.12)


def table(slide, x, y, w, h, rows, col_w, size=15, header_fill=BLUE):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = shape.table
    for j, cw in enumerate(col_w):
        tbl.columns[j].width = Inches(cw)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = tbl.cell(i, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(header_fill if i == 0 else ('FFFFFF' if i % 2 else LIGHT_GRAY))
            cell.margin_left = cell.margin_right = Inches(0.08)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = cell.text_frame
            tf.clear()
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.RIGHT
            r = p.add_run()
            r.text = val
            style_run(r, size=size, bold=(i == 0), color='FFFFFF' if i == 0 else INK)
    return shape


def slide_title(prs):
    s = prs.slides.add_slide(prs.slide_layouts[5])
    set_title(s, 'Audio- and Knowledge-Grounded LLM Agents\nfor Named-Entity Error Correction in ASR', size=36)
    s.shapes.title.top, s.shapes.title.height = Inches(1.7), Inches(1.6)
    text_box(s, 0.6, 3.45, 12.1, 0.8, [P(fmt('Can a frozen 7B LLM with ASR and knowledge tools fix the names ASR '
                                             'gets wrong?', size=22, color=INK2))])
    text_box(s, 0.6, 4.55, 12.1, 1.4, [
        P(fmt('Putian Wang*, Jim Zhou*', size=22, bold=True)),
        P(fmt('*Equal contributions', size=14, color=INK2), after=12),
        P(fmt('Carnegie Mellon University  ·  11-751/18-781 Speech Recognition and Understanding  ·  '
              'Final project, November 2026', size=16, color=INK2)),
    ])
    accent = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(1.45), Inches(1.4), Inches(0.08))
    accent.fill.solid()
    accent.fill.fore_color.rgb = rgb(BLUE)
    accent.line.fill.background()
    notes(s, 10, ['Our project: can a tool-using LLM agent correct the names and domain terms that ASR gets wrong, '
                  'without training any model?'])


def slide_problem(prs):
    s = prs.slides.add_slide(prs.slide_layouts[5])
    set_title(s, 'ASR gets most words right, but often not the names')
    text_box(s, 0.6, 1.25, 7.4, 0.4, [P(fmt('An Eval-10 earnings call (Earnings-21); "3" equals "three" after '
                                             'normalization', size=14, color=INK2))])
    panel = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6), Inches(1.7), Inches(7.4), Inches(2.5))
    panel.adjustments[0] = 0.06
    panel.fill.solid()
    panel.fill.fore_color.rgb = rgb(LIGHT_GRAY)
    panel.line.fill.background()
    panel.shadow.inherit = False
    rows = [('Reference', 'Ingersoll Rand', INK, 'three'), ('Baseline-ASR', 'Igrisol Ran', ORANGE, '3'),
            ('Agent', 'Ingersoll Rand', BLUE, '3')]
    for i, (label, name, color, number) in enumerate(rows):
        y = 1.82 + i * 0.78
        text_box(s, 0.7, y, 1.75, 0.7, [P(fmt(label, size=16, bold=True, color=INK2))])
        text_box(s, 2.45, y, 5.45, 0.75, [P(fmt('The strength of ', size=19), fmt(name, size=19, bold=True, color=color),
                                          fmt(f' team aligned around these {number} priorities.', size=19))])
    callout(s, 8.3, 1.25, 4.45, 1.4, 'WER 9.4%, entities 67%',
            'Baseline-ASR (OWSM-CTC v4) on Eval-10: only 67% of 2,351 named entities are exactly right',
            color=ORANGE)
    callout(s, 8.3, 2.8, 4.45, 1.4, 'N-best rewriting is not enough',
            'An LLM that sees only the N-best list can add a missing name only from its own memory, and it changes '
            'correct words',
            color=ORANGE)
    text_box(s, 0.6, 4.35, 12.15, 0.65, [P(
        fmt('Prior work: ', size=14, bold=True, color=INK2),
        fmt('contextual biasing changes or retrains the recognizer (Pundak 2018; Le 2021); generative error '
            'correction rewrites the N-best list (HyPoradise 2023; Yang 2023); recent agents re-listen to spans or '
            'retrieve entity candidates (Agentic-GER; RECOVER, 2026)', size=14, color=INK2))])
    text_box(s, 0.6, 5.05, 12.1, 1.9, [
        P(fmt('Research questions', size=20, bold=True), after=6),
        P(fmt('RQ1  ', size=18, bold=True, color=BLUE),
          fmt('Does a tool-using agent beat the CTC output and tool-free LLM correction, even a stronger LLM?',
              size=18), after=4),
        P(fmt('RQ2  ', size=18, bold=True, color=BLUE),
          fmt('What matters most: the agentic flow, the tools, or the harness?', size=18), after=4),
        P(fmt('RQ3  ', size=18, bold=True, color=BLUE),
          fmt('When does the agent make a transcript worse, and why?', size=18)),
    ])
    footer(s, 2)
    notes(s, 45, [
        'Earnings calls: the recognizer gets most words right; WER is 9.4% on Eval-10.',
        'But only 67% of the 2,351 named entities are exactly right, and names carry the content.',
        'Example: Baseline-ASR, the OWSM-CTC output, misrecognizes both words of the company name; Agent restores '
        'it ("3" and "three" match after normalization).',
        'Prior work: contextual biasing changes or retrains the recognizer; generative error correction rewrites the '
        'N-best list, but can add a missing word only from the model\'s own memory and often breaks correct words; '
        'recent agents re-listen or retrieve candidates.',
        'So we give a frozen LLM evidence from the audio and from the call\'s own documents, and ask three questions: '
        'does it beat the baselines, which part matters, and when does it hurt.',
    ])


def slide_system(prs):
    s = prs.slides.add_slide(prs.slide_layouts[5])
    set_title(s, 'Our agent: frozen models, five tools, a deterministic harness')
    y, h = 1.55, 1.55
    box(s, 0.6, y, 1.6, h, 'Audio', ['segment', '≤ 29.5 s'], size=14)
    box(s, 2.6, y, 2.4, h, 'OWSM-CTC v4', ['greedy h0, 5-best,', 'word confidences'], size=14)
    box(s, 5.4, y, 2.6, h, 'Qwen2.5-7B agent', ['ReAct, ≤ 8 tool calls,', 'temperature 0'], fill=BLUE,
        title_color='FFFFFF', body_color='FFFFFF', size=14)
    box(s, 8.4, y, 2.65, h, 'Harness', ['JSON contract:', '≤ 3 edits, ≤ 4 words', 'evidence rule', 'CTC check Δ ≥ −15'],
        fill=LIGHT_BLUE, size=14)
    box(s, 11.45, y, 1.3, h, 'Output', ['corrected', 'transcript'], size=14)
    mid = y + h / 2
    for x1, x2 in ((2.2, 2.6), (5.0, 5.4), (8.0, 8.4), (11.05, 11.45)):
        arrow(s, x1, mid, x2, mid)
    ty, th = 3.75, 1.75
    box(s, 2.75, ty, 3.85, th, 'ASR tools', ['listen_full: Whisper large-v3 on the segment',
                                            'listen_span: Whisper on one span',
                                            'verify: CTC re-scoring of an edit'], fill=LIGHT_GRAY, size=14)
    box(s, 6.85, ty, 3.85, th, 'Knowledge tools', ['lookup_terms: the call\'s word list',
                                                  'search_docs: retrieval over slides,',
                                                  'press releases, participant names'], fill=LIGHT_GRAY, size=14)
    arrow(s, 6.1, y + h, 4.7, ty, both=True)
    arrow(s, 7.3, y + h, 8.75, ty, both=True)
    text_box(s, 0.6, 5.75, 12.1, 1.25, [
        P(fmt('Evidence rule: ', size=16, bold=True),
          fmt('every new word must appear in a tool result or where a 5-best alternative differs from h0', size=16),
          after=3),
        P(fmt('CTC check: ', size=16, bold=True),
          fmt('Δ = log P(edited | audio) − log P(h0 | audio) ≥ τ = −15', size=16), after=3),
        P(fmt('No model is trained or fine-tuned: any gain comes from prompting and the agent infrastructure',
              size=16, color=INK2)),
    ])
    footer(s, 3)
    notes(s, 60, [
        'OWSM-CTC gives the first transcript h0, a 5-best list and word confidences; low-confidence words are marked.',
        'A frozen Qwen2.5-7B agent decides which tools to call, at most 8 per segment.',
        'ASR tools re-listen with Whisper large-v3 and re-score a proposed edit with the CTC model.',
        'Knowledge tools search the call\'s context from ConEC: the word list (with distractors) and retrieval '
        'over the slides, press releases and participant names.',
        'The harness: the JSON contract, an answer of at most 3 edits of at most 4 words; an edit is kept only if its new '
        'words come from evidence '
        'and the CTC score does not drop by more than 15.',
        'Following our TA, nothing is trained; we only build prompts and infrastructure.',
    ])


def slide_setup(prs):
    s = prs.slides.add_slide(prs.slide_layouts[5])
    set_title(s, 'Data, baselines and protocol')
    table(s, 0.6, 1.45, 6.2, 2.0, [
        ['Split', 'Calls', 'Hours', 'Segments', 'Scored entities'],
        ['Dev (tuning)', '4', '4.0', '704', '1,011'],
        ['Eval-10 (test)', '11', '10.2', '1,849', '2,351'],
        ['Test-B (test)', '29', '24.3', '4,417', '5,457'],
    ], [1.85, 0.8, 0.9, 1.2, 1.45], size=16)
    text_box(s, 0.6, 3.6, 6.2, 1.6, [
        P(fmt('Earnings-21 + ConEC: ', size=16, bold=True),
          fmt('44 earnings calls; per call a context word list (with distractors), slides, press releases and '
              'participant names. Entities: PERSON, ORG, GPE, LOC, PRODUCT.', size=16, color=INK)),
    ])
    text_box(s, 0.6, 4.7, 6.2, 1.7, [
        P(fmt('Protocol: ', size=16, bold=True),
          fmt('prompt, θ and τ tuned on the 4 dev calls (flow, tools and JSON contract as planned); configurations frozen '
              'with a git tag; '
              'each test configuration run once.', size=16)),
        P(fmt('Metric: ', size=16, bold=True),
          fmt('strict core-entity accuracy, plus WER and harm; paired bootstrap over calls and McNemar.', size=16)),
    ])
    text_box(s, 7.3, 1.45, 5.45, 5.5, [
        P(fmt('Baselines', size=19, bold=True), after=4),
        P(fmt('Baseline-ASR: ', size=15, bold=True), fmt('OWSM-CTC output, no correction', size=15), bullet=True,
          after=3),
        P(fmt('Baseline-Qwen: ', size=15, bold=True), fmt('Qwen2.5-7B, no tools; h0, 5-best and the whole word list '
                                                          'in one prompt', size=15), bullet=True, after=3),
        P(fmt('Baseline-Gemini: ', size=15, bold=True), fmt('the same prompt to Gemini 3.8 Flash', size=15),
          bullet=True, after=12),
        P(fmt('Experiments', size=19, bold=True), after=4),
        P(fmt('Main comparison: ', size=15, bold=True), fmt('baselines vs Agent, Eval-10 and Test-B', size=15),
          bullet=True, after=3),
        P(fmt('Flow ablation: ', size=15, bold=True), fmt('Agent-Pipeline vs Agent (ReAct)', size=15), bullet=True,
          after=3),
        P(fmt('Tool ablation: ', size=15, bold=True), fmt('Agent-NoTools, Agent-ASR, Agent-KB', size=15),
          bullet=True, after=3),
        P(fmt('Harness ablation: ', size=15, bold=True), fmt('Agent w/o evidence rule, w/o CTC check, w/o both '
                                                             'checks, w/o JSON contract', size=15), bullet=True,
          after=3),
        P(fmt('Error analysis: ', size=15, bold=True), fmt('counted automatically from Agent\'s logs', size=15),
          bullet=True),
    ])
    footer(s, 4)
    notes(s, 40, [
        'Earnings-21 with ConEC: real earnings calls with a context word list, documents and participant names.',
        'Split by call: 4 dev calls for all tuning, then Eval-10 and the 29 other calls (Test-B) as test sets.',
        'Baselines: Baseline-ASR is the CTC output; Baseline-Qwen and Baseline-Gemini are LLMs that read the same '
        'prompt without tools: our Qwen and Gemini 3.8 Flash.',
        'Experiments: the main comparison; flow, tool and harness ablations of Agent; an error analysis counted '
        'automatically from Agent\'s logs.',
        'We froze everything with a git tag before testing, and ran each test configuration once.',
        'The metric is strict: an entity counts only if every word is right.',
    ])


def slide_e1(prs):
    s = prs.slides.add_slide(prs.slide_layouts[5])
    set_title(s, 'Main comparison: Agent beats two baselines, not Baseline-Gemini', size=27)
    picture(s, 'e1_main_slide.png', 0.75, 1.3, w=11.8)
    y = 5.85
    callout(s, 0.6, y, 3.9, 1.1, '+4.2 / +3.3 points', 'over Baseline-ASR on Eval-10 / Test-B (paired tests, '
            'p < 10⁻¹⁶); WER not worse', color=BLUE, size=14)
    callout(s, 4.7, y, 3.9, 1.1, '+3.0 / +2.5 points', 'over Baseline-Qwen, which barely beats Baseline-ASR and '
            'raises WER', color=BLUE, size=14)
    callout(s, 8.8, y, 3.95, 1.1, 'Baseline-Gemini: +16 over Agent', 'same prompt, no tools: +20.3 / +19.8 over '
            'Baseline-ASR; Baseline-Qwen only +1.2 / +0.8', color=ORANGE, size=14)
    footer(s, 5)
    notes(s, 55, [
        'Core-entity accuracy with 95% bootstrap intervals over calls; blue is Eval-10, green Test-B.',
        'Agent improves over Baseline-ASR, the CTC output, by 4.2 points on Eval-10 and 3.3 on Test-B. The whiskers are per '
        'system and overlap because calls differ; the paired 95% interval of the gain is +2.7 to +5.8 points on '
        'Eval-10 and +2.5 to +4.1 on Test-B, and WER does not get worse.',
        'It also beats Baseline-Qwen, Qwen without tools, which barely helps and raises WER, because it rewrites '
        'correct words.',
        'But Baseline-Gemini, Gemini 3.8 Flash without any tools, is 16 points above Agent. Given exactly the same '
        'prompt, Baseline-Gemini gains 20 points over Baseline-ASR and Baseline-Qwen about 1: that difference is the '
        'model, through its use of the word list or what it already knows about these companies.',
    ])


def slide_ablations(prs):
    s = prs.slides.add_slide(prs.slide_layouts[5])
    set_title(s, 'Ablations: tools help most; the JSON contract costs 4.4 points')
    picture(s, 'ablations_delta_slide.png', 1.1, 1.2, w=11.12)
    text_box(s, 0.6, 5.45, 12.1, 0.4, [P(fmt('Each system minus Agent on Eval-10; whiskers: paired 95% bootstrap '
                                              'interval over the 11 calls; gray: the interval includes 0; lower WER '
                                              'is better', size=13, color=INK2))])
    y, w, gap = 5.95, 2.9, 0.17
    items = [('Flow', 'Agent-Pipeline +2.5 to +2.8 over Agent (ReAct)'),
             ('Tools', 'Agent-NoTools −5.4; Agent-KB as good as Agent'),
             ('Harness: checks', 'accuracy within 1 point; WER +1.4 w/o both'),
             ('Harness: JSON', 'w/o JSON contract +4.4, but breaks 50 entities (vs 25)')]
    for i, (head, text) in enumerate(items):
        callout(s, 0.6 + i * (w + gap), y, w, 1.05, head, text, color=BLUE, size=14, anchor=MSO_ANCHOR.TOP)
    footer(s, 6)
    notes(s, 70, [
        'Each dot is a system minus Agent, with its paired 95% interval over the 11 calls; gray means the interval '
        'includes zero; the dashed line is Baseline-ASR.',
        'Flow: Agent-Pipeline runs the tools for the model in a fixed order and beats Agent, which chooses its tools '
        'with ReAct, by 2.5 points under the same harness (2.8 with the CTC check only). On development data, the '
        'ReAct agent more often proposed the right words for a span one word too wide.',
        'Tools: Agent-NoTools drops 5.4 points, below Baseline-ASR; Agent-KB, with the knowledge tools only, is as '
        'good as Agent; the ASR tools add no accuracy on top of the knowledge tools.',
        'Harness: Agent without one check keeps its accuracy but raises WER; without both checks WER rises by 1.4 '
        'points and 86 entities break instead of 25.',
        'Surprise: Agent w/o JSON contract writes the corrected sentence, which we align to h0. It adds 4.4 points '
        'and lowers WER by 0.3, but it changes many more words: it breaks 50 correct entities instead of 25, and '
        '403 segments get worse instead of 283 (627 better instead of 371).',
    ])


def slide_harm(prs):
    s = prs.slides.add_slide(prs.slide_layouts[5])
    set_title(s, 'Harm: the checks cut worse segments from 725 to 283')
    picture(s, 'accuracy_worse_slide.png', 0.55, 1.4, h=5.2)
    nb = '\u00a0'
    text_box(s, 8.95, 1.35, 3.85, 5.6, [
        P(fmt('Harm on Eval-10', size=19, bold=True), after=4),
        P(fmt(f'Agent: 283 of 1,849 segments worse, 371{nb}better', size=16), bullet=True, after=3),
        P(fmt('Of the segments whose WER changed, worse:', size=16), ('\n', {}),
          fmt(f'Agent{nb}43%, Baseline-Qwen{nb}62%, Baseline-Gemini{nb}7.5%', size=16), bullet=True, after=3),
        P(fmt(f'Agent w/o both checks: 725{nb}worse', size=16), bullet=True, after=3),
        P(fmt('Agent breaks 1.6% of correct entities; most harm is outside entities', size=16), bullet=True,
          after=12),
        P(fmt('Cost', size=19, bold=True), after=4),
        P(fmt(f'Agent: 4.3 tool calls, 13.8k prompt tokens, 32–63{nb}s per segment', size=16), bullet=True, after=3),
        P(fmt(f'5–7{nb}s per segment for Baseline-Qwen and Baseline-Gemini', size=16), bullet=True, after=3),
        P(fmt(f'Whole project: L40S instance 25.7{nb}h ($57.5), Gemini{nb}$21.96', size=16), bullet=True),
    ])
    footer(s, 7)
    notes(s, 40, [
        'Up and to the left is better: more entities right, fewer segments made worse.',
        'Agent makes 283 of 1,849 segments worse; among the segments it changes, 43% get worse. Baseline-Qwen is '
        'worse (62%), Baseline-Gemini much better (7.5%).',
        'Agent w/o both checks, the evidence rule and the CTC check, makes 725 segments worse: the checks are what '
        'keep harm down.',
        'Cost: about 4 tool calls and 14k prompt tokens per segment, 32-63 s; the whole project used one L40S for '
        '25.7 hours and $22 of Gemini calls.',
    ])


def slide_why_worse(prs):
    s = prs.slides.add_slide(prs.slide_layouts[5])
    set_title(s, 'When and why Agent makes a transcript worse')
    picture(s, 'harm_sources_slide.png', 0.45, 1.3, w=7.6)
    text_box(s, 0.6, 5.0, 7.4, 0.6, [P(fmt('Agent\'s 1,113 kept edits on Eval-10, by where the words they bring in '
                                            'appear; each edit applied alone to h0. Counted automatically from the '
                                            'logs, no manual labels.', size=13, color=INK2))])
    callout(s, 0.6, 5.7, 7.4, 1.05, 'Risky: deleting, reusing h0\'s words, 5-best or word list alone',
            '42–55% harmful when an edit deletes, uses only h0\'s words, or takes a new word only from the 5-best '
            'or the word list; 18–22% when Whisper or 2+ groups have it', color=ORANGE, size=14)
    nb = '\u00a0'
    text_box(s, 8.35, 1.3, 4.45, 5.65, [
        P(fmt('358 harmful kept edits', size=19, bold=True), after=4),
        P(fmt(f'Add 379 word errors, only 27 inside{nb}entities', size=16), bullet=True, after=3),
        P(fmt(f'26 only delete words; only 4 rest on Whisper{nb}alone', size=16), bullet=True, after=3),
        P(fmt(f'51 leave a word twice in a{nb}row', size=16), bullet=True, after=12),
        P(fmt('Checks', size=19, bold=True), after=4),
        P(fmt(f'Reject 917 edits: 685 harmful, 67 helpful (23{nb}exact)', size=16), bullet=True, after=12),
        P(fmt('652 entities left wrong', size=19, bold=True), after=4),
        P(fmt(f'55%: no evidence adds the correct{nb}form', size=16), bullet=True, after=3),
        P(fmt(f'40%: in the evidence (mostly Whisper), but no edit fixes{nb}them', size=16), bullet=True, after=3),
        P(fmt(f'6%: a fixing edit rejected (14 net{nb}gains)', size=16), bullet=True),
    ])
    footer(s, 8)
    notes(s, 55, [
        'We did not label errors by hand: a script counts them from Agent\'s logs with fixed rules. Each edit is '
        'applied alone to h0 and scored against the reference.',
        'The bars sort the kept edits by where the words they bring in appear. Edits whose new words Whisper or two '
        'or more evidence groups contain are mostly helpful; edits that only delete, only reuse h0\'s own words, or '
        'take a new word only from the 5-best or only from the word list are harmful 42 to 55% of the time.',
        'Deleting what Whisper leaves out is rare: 26 harmful edits only delete words, 4 of them backed by Whisper '
        'alone. 51 leave a word twice in a row.',
        'The checks reject 917 edits, three quarters of them harmful and 67 helpful.',
        'Of the 652 entities that stay wrong, for 55% no evidence adds the correct form to what h0 has; 40% have it, mostly in a '
        'Whisper transcript, but no proposed edit fixes them; 6% had a fixing edit rejected.',
    ])


def slide_conclusion(prs):
    s = prs.slides.add_slide(prs.slide_layouts[5])
    set_title(s, 'Conclusions and future directions')
    text_box(s, 0.6, 1.4, 6.0, 5.5, [
        P(fmt('Conclusions', size=22, bold=True, color=BLUE), after=10),
        P(fmt('RQ1: ', size=19, bold=True), fmt('tools and harness help a frozen 7B model (+4.2 / +3.3 points), '
                                                'but Baseline-Gemini is 16 points better', size=19),
          bullet=True, after=12),
        P(fmt('RQ2: ', size=19, bold=True), fmt('tools help most (5.4 points), mainly the knowledge tools; the '
                                                'harness cuts both ways: checks cut harm, the JSON contract costs 4.4 '
                                                'points; Agent-Pipeline beats ReAct by 2.5–2.8', size=19),
          bullet=True,
          after=12),
        P(fmt('RQ3: ', size=19, bold=True), fmt('15–16% of segments made worse, mostly outside entities; on '
                                                'Eval-10, 71% of harmful edits bring in no new word or one only from '
                                                'the 5-best or the word list', size=19), bullet=True),
    ])
    text_box(s, 7.0, 1.4, 5.75, 5.5, [
        P(fmt('Future directions', size=22, bold=True, color=AQUA), after=10),
        P(fmt('A stronger LLM inside the same tools and harness', size=19), bullet=True, after=12),
        P(fmt('Free-text output aligned to the transcript, with checks adapted to its larger edits', size=19),
          bullet=True, after=12),
        P(fmt('Planned but not done: re-decoding with hint words, plan-act-verify and proposer-critic flows, '
              'LibriSpeech, a budget of 16 tool calls, leaving out one tool at a time', size=19), bullet=True, after=12),
        P(fmt('A manual error analysis with the audio', size=19), bullet=True, after=12),
        P(fmt('Faster agent: parallel tool calls and batching', size=19), bullet=True),
    ])
    footer(s, 9)
    notes(s, 45, [
        'RQ1: Agent is a real but modest improvement for a 7B model; Baseline-Gemini, a stronger model without '
        'tools, wins.',
        'RQ2: the tools help accuracy most, mostly the knowledge tools; the harness is as big a lever '
        'in both directions (checks against harm, the JSON contract against accuracy); Agent-Pipeline beats ReAct.',
        'RQ3: Agent still hurts 15–16% of segments, mostly words outside the entities. On Eval-10, most harmful edits '
        'delete words, reuse words of h0, or take a new word that only the 5-best or only the word list has; and for '
        'more than half of the entities it misses, no evidence has the correct form.',
        'Next: put a stronger model in the same harness, make free-text output the default, analyse errors by hand '
        'with the audio, and run the parts of our plan we did not reach.',
        'Thank you; happy to take questions.',
    ])


def main():
    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(12192000), Emu(6858000)  # PowerPoint's 16:9 widescreen, 13.333 x 7.5 in
    prs.part._element.sldSz.attrib.pop('type', None)  # the default template marks its size as 4:3
    for build in (slide_title, slide_problem, slide_system, slide_setup, slide_e1, slide_ablations, slide_harm,
                  slide_why_worse, slide_conclusion):
        build(prs)
    cp = prs.core_properties
    cp.title = 'Audio- and Knowledge-Grounded LLM Agents for Named-Entity Error Correction in ASR'
    cp.author = cp.last_modified_by = 'Putian Wang, Jim Zhou'
    cp.comments = cp.subject = cp.keywords = ''
    cp.created = cp.modified = datetime.datetime(2026, 11, 25)
    cp.revision = 1
    for part in prs.part.package.iter_parts():  # the template's app.xml still names its 4:3 format
        if str(part.partname) == '/docProps/app.xml':
            part._blob = part.blob.replace(b'On-screen Show (4:3)', b'Widescreen')
    prs.save(OUT)
    print(f'wrote {OUT.relative_to(ROOT)} ({len(prs.slides)} slides)')


if __name__ == '__main__':
    main()

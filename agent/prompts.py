"""Prompts of the agent (README, System: "Agent prompt: h0 with confidence marks and the 5-best list"). The agent
reaches the call's word list only through lookup_terms, and its documents only through search_docs.

h0 is shown as numbered words; a word is marked * when its confidence is below theta or the n-best list disagrees
there (the low-confidence spans of README, System). The n-best alternatives are shown as differences from h0 over
h0's word indices, which are also candidate edits.
"""
import json
import re

SYSTEM = """You correct errors in names and domain terms (people, companies, products, places, financial terms) in \
the automatic transcript of one segment of a company's earnings call.

The transcript h0 comes from a speech recognizer. Its words are numbered from 0; a word marked * has low confidence \
or the recognizer's alternatives disagree there. You can call tools to collect evidence:
- listen_full / listen_span: a second recognizer (Whisper) transcribes the whole segment or a span again;
- verify: checks a proposed edit against the audio with the first recognizer (delta > 0: the audio prefers it);
- lookup_terms: the closest words of this call's word list (names and terms from its documents) to a span;
- search_docs: passages of this call's slides, press releases and participant list.

How to work:
1. From the marked (*) words and the alternatives, pick the spans that could be a misrecognized name or term.
2. For each, call lookup_terms on its span. If a list word is a plausible correct spelling, check it: listen_span on the span (you may give the candidate as a hint) or verify with the edit.
3. Propose an edit only when the tool results support it. An alternative that merely differs from h0 is not enough: alternatives are often worse than h0.

Rules:
- Only change words when the evidence supports the new words: they appear in the alternatives, in a transcript from \
listen_full or listen_span, in the word list, or in the documents. Words you put in a tool's hints are not evidence \
for themselves.
- Never rewrite style, grammar, numbers or punctuation; ignore errors that are not names or terms.
- You have at most {budget} tool calls. Stop calling tools when you have enough evidence or nothing looks wrong.
- When you stop, you will be asked for your final answer: at most 3 edits over h0's word indices \
(w_start inclusive, w_end exclusive, replacement of at most 4 words), or abstain."""

FINAL = """Give your final answer now as JSON: {"abstain": true, "edits": []} to keep h0 unchanged, or \
{"abstain": false, "edits": [{"w_start": i, "w_end": j, "replacement": "...", "evidence": "which tool result or \
alternative supports it"}]} with at most 3 edits. w_start/w_end index h0's words (w_end exclusive); w_start == w_end \
inserts; an empty replacement deletes."""

REPAIR = """That answer could not be used: {problems}. Answer again with valid JSON as described, or abstain."""

_SIMPLE = re.compile(r'[^a-z0-9]+')


def simple(w):
    return _SIMPLE.sub('', w.lower())


def nbest_diffs(words, nbest, max_items=12):
    """Differences of each n-best text from h0, ignoring case and punctuation: [(w_start, w_end, alternative)]."""
    from eval.edit_eval import lev_align
    a = [simple(w) for w in words]
    out, seen = [], set()
    for alt in nbest:
        b_words = alt['text'].split()
        b = [simple(w) for w in b_words]
        ops, _ = lev_align(a, b)
        k, run = 0, None  # run: [w_start, w_end, alternative words]
        for op, i, j in ops + [('C', len(a), None)]:
            if op == 'C':
                if run:
                    key = (run[0], run[1], ' '.join(run[2]))
                    if key not in seen:
                        seen.add(key)
                        out.append(key)
                    run = None
                k = (i + 1) if i is not None else k
                continue
            if run is None:
                run = [i if i is not None else k, i if i is not None else k, []]
            if op in ('S', 'D'):
                run[1] = i + 1
                k = i + 1
            if op in ('S', 'I'):
                run[2].append(b_words[j])
    return out[:max_items]


def low_conf(words, conf, diffs, theta):
    marks = {i for i, c in enumerate(conf) if c < theta}
    for s, e, _ in diffs:
        marks.update(range(s, max(e, s + 1)))
    return {i for i in marks if i < len(words)}


def segment_prompt(rec, theta, max_diffs=12):
    """The user message for one segment, from its front-end record."""
    words = rec['words']
    diffs = nbest_diffs(words, rec['nbest'][1:], max_diffs)
    marks = low_conf(words, rec['word_conf'], diffs, theta)
    numbered = ' '.join(f'{i}:{w}{"*" if i in marks else ""}' for i, w in enumerate(words))
    lines = [f'h0 ({len(words)} words):', numbered]
    if diffs:
        lines.append('Alternatives from the recognizer (h0 words [w_start, w_end) -> alternative):')
        lines += [f'- [{s}, {e}) "{" ".join(words[s:e])}" -> "{alt}"' for s, e, alt in diffs]
    else:
        lines.append('The recognizer has no alternatives for this segment.')
    return '\n'.join(lines)


def tool_message(result, limit=1500):
    """A tool result as the agent sees it (truncated)."""
    text = json.dumps(result, ensure_ascii=False)
    return text if len(text) <= limit else text[:limit] + ' ...(truncated)'

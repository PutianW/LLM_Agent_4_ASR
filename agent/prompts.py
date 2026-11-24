"""Prompts of the agent (README, System: "Agent prompt: h0 with confidence marks and the 5-best list"). The agent
reaches the call's word list only through lookup_terms, and its documents only through search_docs.

h0 is shown as numbered words; a word is marked * when its confidence is below theta or the n-best list disagrees
there (the low-confidence spans of README, System). The n-best alternatives are shown as differences from h0 over
h0's word indices, which are also candidate edits.
"""
import json
import re

INTRO = """You correct errors in names and domain terms (people, companies, products, places, financial terms) in \
the automatic transcript of one segment of a company's earnings call.

The transcript h0 comes from a speech recognizer. Its words are numbered from 0; a word marked * has low confidence \
or the recognizer's alternatives disagree there. Misrecognized names are often NOT marked: the recognizer can be sure \
of a wrong name."""

TOOL_LINES = {
    'listen_full': "- listen_full: a second recognizer (Whisper) transcribes the whole segment again.",
    'listen_span': "- listen_span: Whisper transcribes the audio of a span of h0 (with a little context). With hints \
it may write a hint word it did not hear, so hinted output is no evidence for its own hints: listen without hints first.",
    'verify': "- verify: scores an edit against the audio with the first recognizer; delta is the edited sentence's \
log-likelihood minus h0's. That recognizer prefers its own output, so a correct name it misheard usually scores between \
about -20 and 0; far below -20, the audio does not support the edit.",
    'lookup_terms': "- lookup_terms: the words of this call's word list (names and terms from its documents; it also \
holds distractors) closest to a span of h0 in spelling or sound.",
    'search_docs': "- search_docs: passages of this call's slides, press releases and participant list for a query.",
}

def rules(tools, budget, version='v1'):
    out = ["Rules:"]
    if tools:
        out.append("- Only change words when a tool result supports the new words: they must appear in a lookup, "
                   "transcript or document result of this segment, or where the recognizer's alternatives differ from "
                   "h0. An alternative that merely differs from h0 is not enough: alternatives are often worse than h0. "
                   "Shortening or deleting needs a transcript or alternative that has the shorter text at that place.")
    else:
        out.append("- Only change words to what a recognizer alternative has at that place; alternatives are often "
                   "worse than h0, so abstain unless one clearly fixes a name or term.")
    out.append("- Never rewrite style, grammar, numbers, punctuation or common words; fix names and terms only.")
    if tools:
        out.append(f"- You have at most {budget} tool calls. Stop calling tools when you have checked the candidates "
                   "or nothing looks wrong.")
    span = ("w_first and w_last, the first and the last word replaced" if version == 'v3'
            else "w_start inclusive, w_end exclusive")
    out.append("- When you stop, you will be asked for your final answer: at most 3 edits over h0's word indices "
               f"({span}, replacement of at most 4 words), or abstain.")
    return '\n'.join(out)


SPAN_RULE = ("A span [w_start, w_end) covers h0 words w_start to w_end - 1: word 7 alone is [7, 8). Use only the "
             "words that may be wrong.")
SPAN_RULE_V3 = ("A span is given by w_first and w_last, its first and its last word: word 7 alone is w_first 7, "
                "w_last 7; words 7 and 8 are w_first 7, w_last 8. Use only the words that may be wrong.")


def procedure(tools, version='v1'):
    if version in ('v2', 'v3'):
        return procedure_v2(tools, version)
    steps = ["List the candidate spans: every name or term in h0 (people, companies, products, places; usually "
             "capitalized), and marked (*) words that could be part of one."]
    if 'lookup_terms' in tools:
        steps.append("Call lookup_terms on each candidate span, the most doubtful first. A list word spelled "
                     "differently but sounding alike is a likely correction; look up a span before you edit it.")
    elif 'search_docs' in tools:
        steps.append("Search the call's documents for the candidates (search_docs) to find the right spelling.")
    checks = [t for t in ('listen_span', 'listen_full', 'verify') if t in tools]
    if checks:
        steps.append("Check a likely correction against the audio with " + ' or '.join(checks) + ".")
    steps.append("Propose an edit only when the results support it; leave everything else unchanged.")
    return "How to work:\n" + '\n'.join(f"{k}. {x}" for k, x in enumerate(steps, 1))


def procedure_v2(tools, version='v2'):
    """v2 (tuned on dev): v1 lost correct names to 2-word spans copied from its lookups into one-word edits, which
    delete a neighbour; and it hardly listened (listen_full in 5 of 704 dev segments). v3: v2's spans were still one
    word too wide in 15 of the 18 right replacements it lost, so spans are given as first and last word (inclusive),
    and the lookups start with the most doubtful candidates."""
    v3 = version == 'v3'
    span_rule = SPAN_RULE_V3 if v3 else SPAN_RULE
    steps = []
    if 'listen_full' in tools:
        steps.append("Call listen_full first and compare its transcript with h0: where they differ in a name or term, "
                     "h0 may be wrong (Whisper can be wrong too).")
    cands = ("List the candidate spans: every name or term in h0 (people, companies, products, places; usually "
             "capitalized), and marked (*) words that could be part of one")
    steps.append(cands + (", and the places where listen_full differs from h0 in a name or term. " if 'listen_full'
                          in tools else ". ") + span_rule)
    if 'lookup_terms' in tools:
        first = (" (marked words" + (" and places where listen_full differs from h0" if 'listen_full' in tools else "")
                 + "), then the other names") if v3 else ""
        steps.append(f"Call lookup_terms on each candidate span, the most doubtful first{first}. A list word spelled "
                     "differently but sounding alike is a likely correction; look up a span before you edit it.")
    elif 'search_docs' in tools:
        steps.append("Search the call's documents for the candidates (search_docs) to find the right spelling.")
    checks = [t for t in ('verify', 'listen_span') if t in tools]
    if checks:
        steps.append("Check a likely correction against the audio with " + ' or '.join(checks) + ".")
    steps.append("Propose an edit only when the results support it; leave everything else unchanged. An edit "
                 "replaces exactly the words of its span" + (" (w_first to w_last)" if v3 else "") + ": h0 words of "
                 "the span that the replacement leaves out are deleted.")
    return "How to work:\n" + '\n'.join(f"{k}. {x}" for k, x in enumerate(steps, 1))


def system_prompt(tools, budget, version='v1'):
    """Agent prompt v1 or v2 for the tools it has (E3 runs it with fewer tools, or none)."""
    if not tools:
        rule = {'v2': SPAN_RULE, 'v3': SPAN_RULE_V3}.get(version)
        extra = ("\n- " + rule + " An edit replaces exactly the words of its span.") if rule else ''
        return INTRO + "\n\nYou have no tools: decide from h0, its marks and the recognizer's alternatives.\n\n" \
            + rules(tools, budget, version) + extra
    return (INTRO + "\n\nYou can call tools to collect evidence:\n" + '\n'.join(TOOL_LINES[t] for t in tools)
            + "\n\n" + procedure(tools, version) + "\n\n" + rules(tools, budget, version))


# agent v0's prompt (kept so that the v0 run can be reproduced)
SYSTEM_V0 = """You correct errors in names and domain terms (people, companies, products, places, financial terms) in \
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

FINAL_V2 = """Give your final answer now as JSON: {"abstain": true, "edits": []} to keep h0 unchanged, or \
{"abstain": false, "edits": [{"w_start": i, "w_end": j, "replacement": "...", "evidence": "which tool result or \
alternative supports it"}]} with at most 3 edits. w_start/w_end index h0's words, w_end exclusive: word 7 alone is \
w_start 7, w_end 8. The replacement takes the place of exactly those words; w_start == w_end inserts; an empty \
replacement deletes."""

FINAL_V3 = """Give your final answer now as JSON: {"abstain": true, "edits": []} to keep h0 unchanged, or \
{"abstain": false, "edits": [{"w_first": i, "w_last": j, "replacement": "...", "evidence": "which tool result or \
alternative supports it"}]} with at most 3 edits. w_first and w_last are the first and the last h0 word you replace: \
word 7 alone is w_first 7, w_last 7. The replacement takes the place of exactly those words; an empty replacement \
deletes them; to insert before word 7, use w_first 7, w_last 6."""

FINAL_SENTENCE = """Give your final answer now: the corrected transcript of the whole segment, h0's words with \
your corrections (h0 unchanged if nothing needs correcting). Reply with the transcript only: no word numbers, no marks, \
no other text."""

REPAIR = """That answer could not be used: {problems}. Answer again with valid JSON as described, or abstain."""

_SIMPLE = re.compile(r'[^a-z0-9]+')


def simple(w):
    return _SIMPLE.sub('', w.lower())


def nbest_diffs(words, nbest, max_items=12):
    """Differences of each n-best text from h0, ignoring case and punctuation (punctuation-only tokens are not
    aligned at all): [(w_start, w_end, alternative)] over h0's word indices."""
    from eval.edit_eval import lev_align
    idx = [i for i, w in enumerate(words) if simple(w)]  # h0's content words and their indices
    a = [simple(words[i]) for i in idx]
    out, seen = [], set()

    def h0_pos(k):  # h0 index of content position k (an insertion point at the end maps to len(words))
        return idx[k] if k < len(idx) else len(words)

    for alt in nbest:
        b_words = [w for w in alt['text'].split() if simple(w)]
        b = [simple(w) for w in b_words]
        if b == a:
            continue
        ops, _ = lev_align(a, b)
        k, run = 0, None  # run: [content start, content end, alternative words]
        for op, i, j in ops + [('C', len(a), None)]:
            if op == 'C':
                if run:
                    s0 = h0_pos(run[0])
                    s1 = idx[run[1] - 1] + 1 if run[1] > run[0] else s0
                    key = (s0, s1, ' '.join(run[2]))
                    if key not in seen:
                        seen.add(key)
                        out.append(key)
                    run = None
                k = (i + 1) if i is not None else k
                continue
            if run is None:
                start = i if i is not None else k
                run = [start, start, []]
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


def segment_prompt(rec, theta, max_diffs=12, inclusive=False):
    """The user message for one segment, from its front-end record (inclusive: alternatives over first-last word
    ranges, for prompt v3)."""
    words = rec['words']
    diffs = nbest_diffs(words, rec['nbest'], max_diffs)  # the best entry differs from greedy h0 in 1 dev segment in 5
    marks = low_conf(words, rec['word_conf'], diffs, theta)
    numbered = ' '.join(f'{i}:{w}{"*" if i in marks else ""}' for i, w in enumerate(words))
    lines = [f'h0 ({len(words)} words):', numbered]
    if diffs and inclusive:
        lines.append('Alternatives from the recognizer (h0 words -> alternative):')
        lines += [f'- words {s}-{e - 1} "{" ".join(words[s:e])}" -> "{alt}"' if e > s
                  else f'- before word {s}: insert "{alt}"' for s, e, alt in diffs]
    elif diffs:
        lines.append('Alternatives from the recognizer (h0 words [w_start, w_end) -> alternative):')
        lines += [f'- [{s}, {e}) "{" ".join(words[s:e])}" -> "{alt}"' for s, e, alt in diffs]
    else:
        lines.append('The recognizer has no alternatives for this segment.')
    return '\n'.join(lines)


def tool_message(result, limit=1500):
    """A tool result as the agent sees it (truncated)."""
    text = json.dumps(result, ensure_ascii=False)
    return text if len(text) <= limit else text[:limit] + ' ...(truncated)'

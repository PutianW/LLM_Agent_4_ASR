"""The harness around the LLM (README, System): output contract, evidence rule and acoustic (CTC) check.

Both checks are computed for every edit the agent proposes, whatever the other one says (CLAUDE.md, Run outputs), so
that tau can be tuned and E4's variants without the evidence rule or without the CTC check can be scored from one
run's logged edits. An edit is kept when it passes the checks that the configuration switches on.

Evidence rule (words compared lower-case, letters and digits only):
- every word an edit brings in must appear in a tool result obtained for this segment (a listen/redecode transcript,
  a lookup_terms entry, a search_docs passage) or where an n-best alternative differs from h0: words that h0 already
  has elsewhere, or that an alternative shares with h0, are no evidence;
- an edit that brings in no new word (it shortens, deletes or reorders) must be matched at its position: an n-best
  alternative or a listen/redecode transcript, aligned to h0, must have exactly the replacement there;
- a call's own hint words are not evidence from that call; verify results are not evidence.
CTC check: verify's delta (CTC log-likelihood of the edited sentence minus that of h0) must be at least tau.
"""
from agent.prompts import simple
from agent.schema import apply, changed_words, validate
from eval.edit_eval import lev_align

TRANSCRIPT_TOOLS = ('listen_full', 'listen_span', 'redecode_with_hints')
EVIDENCE_TOOLS = TRANSCRIPT_TOOLS + ('lookup_terms', 'search_docs')
SPAN_CONTEXT = 3  # h0 words on each side of a listen_span span, when the result does not say what it covered


def texts_of(name, result):
    if not isinstance(result, dict):
        return []
    if name in TRANSCRIPT_TOOLS:
        return [result.get('text') or '']
    if name == 'lookup_terms':
        return [t.get('term', '') for t in result.get('terms', [])]
    if name == 'search_docs':
        return [p.get('text', '') for p in result.get('passages', [])]
    return []


def _words(text):
    """A source's words: punctuation-only tokens are not words."""
    return [w for w in (simple(x) for x in str(text).split()) if w]


def _h0_content(words):
    """h0's content words with their h0 indices: punctuation-only words are not aligned at all (a placeholder for
    them could be substituted for a real word, and an alignment tie would then misplace a span)."""
    return [(i, w) for i, w in enumerate(simple(x) for x in words) if w]


class Source:
    """One piece of evidence: its words, its hint words, and for a transcript its alignment to h0's content words in
    the window of h0 words [lo, hi) that its audio covered (all of h0 for a whole-segment transcript)."""

    def __init__(self, name, vocab, hints=(), h0=None, words=None, lo=0, hi=None):
        self.name, self.vocab, self.hints = name, set(vocab), set(hints)
        self.ops, self.words, self.lo, self.hi = None, words, lo, hi
        if h0 is not None and words is not None:
            self.win = [i for i, _ in h0 if lo <= i < hi]
            self.ops, _ = lev_align([w for i, w in h0 if lo <= i < hi], words)

    def at(self, ws, we):
        """The source's words aligned to h0's span [ws, we), or None when the source does not cover the span. Words
        inserted strictly inside the span belong to it, and for an insertion those inserted at that point."""
        import bisect
        if self.ops is None or ws < self.lo or we > self.hi:
            return None
        a, b = bisect.bisect_left(self.win, ws), bisect.bisect_left(self.win, we)
        out, k = [], 0
        for op, i, j in self.ops:
            if op in ('C', 'S'):
                if a <= i < b:
                    out.append(self.words[j])
                k = i + 1
            elif op == 'D':
                k = i + 1
            elif a < k < b or a == b == k:
                out.append(self.words[j])
        return out


def evidence_sources(rec, tool_log):
    """The segment's evidence: n-best alternatives (only where they differ from h0) and the tools' results."""
    h0 = _h0_content(rec['words'])
    n = len(rec['words'])
    content = [w for _, w in h0]
    srcs = []
    for alt in rec['nbest']:
        words = _words(alt['text'])
        if words == content:
            continue
        ops, _ = lev_align(content, words)
        differing = {words[j] for op, _, j in ops if op in ('S', 'I')} - set(content)  # h0's own words are no evidence
        srcs.append(Source('nbest', differing, h0=h0, words=words, lo=0, hi=n))
    for call in tool_log:
        if not call.get('ok') or call['name'] not in EVIDENCE_TOOLS:
            continue
        args, res = call.get('args') or {}, call.get('result') or {}
        raw_hints = args.get('hints') or []
        if isinstance(raw_hints, str):  # the server accepts one hint as a bare string
            raw_hints = [raw_hints]
        hints = {w for h in raw_hints for w in _words(h)}
        if call['name'] in TRANSCRIPT_TOOLS:
            words = _words(res.get('text') or '')
            lo, hi = 0, n
            if call['name'] == 'listen_span':
                if isinstance(res.get('covers'), list) and len(res['covers']) == 2:
                    lo, hi = int(res['covers'][0]), int(res['covers'][1])
                else:
                    lo = int(args.get('w_start', 0)) - SPAN_CONTEXT
                    hi = int(args.get('w_end', 0)) + SPAN_CONTEXT
                lo, hi = max(0, min(lo, n)), max(0, min(hi, n))
            srcs.append(Source(call['name'], words, hints, h0=h0, words=words, lo=lo, hi=hi))
        else:
            for text in texts_of(call['name'], res):
                srcs.append(Source(call['name'], _words(text), hints))
    return srcs


def hinted(w, hints):
    """True when w is one of the hints or a near copy: Whisper may respell or re-inflect a hint it was primed
    with, so the same word with a shared stem of 4 or more letters counts as the hint."""
    for h in hints:
        if w == h or (min(len(w), len(h)) >= 4 and (w.startswith(h) or h.startswith(w))):
            return True
    return False


def check_evidence(words, edit, srcs):
    """(passes, [(word or 'position', first source that supports it)])."""
    found = []
    new = changed_words(words, edit)
    for w in new:
        src = next((s.name for s in srcs if w in s.vocab and not hinted(w, s.hints)), None)
        if src is None:
            return False, found + [(w, None)]
        found.append((w, src))
    rep = _words(edit['replacement'])
    span_len = sum(1 for w in words[edit['w_start']:edit['w_end']] if simple(w))
    if not new or len(rep) < span_len:  # shortens, deletes or brings in nothing new
        src = next((s.name for s in srcs if not any(hinted(w, s.hints) for w in rep)
                    and s.at(edit['w_start'], edit['w_end']) == rep), None)
        if src is None:
            return False, found + [('position', None)]
        found.append(('position', src))
    return True, found


def decide(rec, answer, tool_log, verify, cfg):
    """Apply the contract and the checks to the agent's final answer.
    verify(edit) -> a tool response {ok, result: {delta, ...}}; called for every well-formed proposed edit.
    Without the output contract (cfg output_contract: false, E4) the answer's edits come from the agent's sentence
    (schema.edits_from_sentence) and are checked as they are: no limit on their number or length.
    Returns (final words, kept edits, proposed edits with their checks, contract problems)."""
    words = rec['words']
    if cfg.get('output_contract', True):
        edits, problems = validate(answer, len(words), words)
    else:
        edits, problems = list(answer.get('edits') or []), []
    srcs = evidence_sources(rec, tool_log)
    proposed = []
    for ed in edits:
        ev_ok, found = check_evidence(words, ed, srcs)
        v = verify({k: ed[k] for k in ('w_start', 'w_end', 'replacement')})
        delta = (v.get('result') or {}).get('delta') if v.get('ok') else None
        ctc_ok = delta is not None and delta >= cfg['tau']
        keep = (ev_ok or not cfg.get('evidence_rule', True)) and (ctc_ok or not cfg.get('ctc_check', True))
        proposed.append({**ed, 'evidence_ok': ev_ok, 'evidence_words': found, 'delta': delta, 'ctc_ok': ctc_ok,
                         'kept': keep})
    kept = [{k: p[k] for k in ('w_start', 'w_end', 'replacement')} for p in proposed if p['kept']]
    return apply(words, kept), kept, proposed, problems

"""Build the Earnings-21 segment manifests data/earnings21/{dev,eval10,testB}.jsonl from the ConEC files.

Usage (from the repo root; data/ holds untrusted downloads, so run with -I):
  python -I data_prep/earnings21/build_manifests.py [--raw data/earnings21/raw] [--out data/earnings21] [--no-align]
(after align_untimed.py, whose output it requires unless --no-align is given)

Input: the raw/ layout of e21_split_counts.py (ConEC timestamped .nlp and wer_tag files, the two metadata CSVs) and
raw/audio/<call>.wav for each call's length. Output: one JSON line per segment, in call and time order:
  utt_id    "<call>_<k:04d>", k counting the call's segments from 0
  call, split, speaker (of the first word)
  t0, t1    the audio window in seconds of the call: t0 includes the 0.1 s pre-roll; t1 - t0 <= 29.6
  words     the reference tokens as ConEC writes them (cased, without punctuation)
  punct     the punctuation ConEC attaches to each token ("" for none)
  ref       words and punctuation joined into one display string
  rows      [first, last + 1) row numbers of the segment's tokens in the call's .nlp file (header not counted)
  untimed   how many of the segment's tokens have no ConEC timestamp
  entities  one per entity span of a core type (PERSON, ORG, GPE, LOC, PRODUCT): {id, type, group, s, e[, alt]}, where
            [s, e) are word indices into `words` and group is core (scored), fin (COVID, COVID-19, EBITDA, GAAP,
            non-GAAP, SEC tagged ORG: scored separately), quarter (Q1-Q4 tagged GPE or PRODUCT: scored separately) or
            stop ("the", "and": dropped), with e21_split_counts.py's filter. ConEC kept Rev's original id beside its own
            re-tagged id on some spans (468 spans in all, mostly with two different types); such a span is one entity
            here, with ConEC's id and type (the id that Rev's wer_tags do not have), and the dropped ids in `alt`. So
            the counts are lower than e21_split_counts.py's, which counts every id.

The final segmentation rule (README, Data):
1. Sentences end after a token whose punctuation is . ? or ! and at a speaker change (e21_split_counts.py's rule).
2. ConEC gives no time to any token that carries punctuation, nor to some others: 32% of all tokens, and 43% of
   sentences start with an untimed token. align_untimed.py aligns those tokens with OWSM-CTC, pinned to the timed
   tokens around them (data/earnings21/align/<call>.json); their aligned times are used like ConEC's. (Starting them
   0.15 s before the CTC spike was tried on dev: first-word deletions 56 -> 53, last-word deletions 14 -> 19, WER
   8.10% -> 8.16%; dropped.) The few left
   without a time (tags such as <inaudible>) are estimated between their neighbours, with a generous duration per
   token (about the 90th percentile of the timed ones); time left over goes to the likely pauses (a speaker change
   first, then a sentence end, then other punctuation). ConEC's end time of a token without a start time is kept.
   A sentence without any ConEC-timed token joins the sentence before it, as in e21_split_counts.py, unless its
   speaker differs from that sentence's and is the next timed sentence's speaker ("Thanks, John." before an answer):
   then it joins the next one. The first ones of a call join the next.
3. Units that an entity crosses are joined, so that no entity is ever cut.
4. A boundary between two units lies in the pause between them, at most 0.5 s before the next unit's first token
   (the middle of a pause up to 1 s) and at most 1.2 s after the previous unit's last token: the rest of a longer
   pause belongs to no window (it may hold untranscribed sound). The call's last unit ends 1.2 s after its last
   token. Aligned times are first clamped between the ConEC-timed tokens around them. (--energy cuts at the quietest
   10 ms of the pause instead; on dev that gave a WER of 7.94% against 7.84%, so it is off.)
5. A unit longer than 29.5 s is trimmed when its words end at least 0.5 s before the limit (the rest is a pause) and
   split otherwise, at the best pauses between its tokens (longest pause first; pieces under 3 s are avoided), never
   inside an entity. At a pause longer than 2.4 s the left piece ends 1.2 s after its last token.
6. Consecutive units of the same speaker merge while the merged window is at most 29.5 s and the pause between
   them is at most 3 s.
7. Each window starts 0.1 s earlier (pre-roll), so t1 - t0 <= 29.6 s.
It prints counts only, never text: the output goes to a log that is committed.
"""
import argparse
import ast
import collections
import csv
import json
import math
import os
import re
import sys
import wave

DEV = {'4364366', '4385388', '4375653', '4384744'}
CORE = ('PERSON', 'ORG', 'GPE', 'LOC', 'PRODUCT')
STOP = {'the', 'and'}
FIN = {'covid', 'covid-19', 'ebitda', 'gaap', 'non-gaap', 'sec'}
QTR = {'q1', 'q2', 'q3', 'q4'}
SENT_END = ('.', '?', '!')
MAX_WIN = 29.5      # longest window before the pre-roll
PREROLL = 0.1
LEAD = 0.5          # longest pause kept before a unit's first token
TAIL_PAUSE = 1.2    # longest pause kept after a unit's last token
MAX_MERGE_GAP = 3.0  # units further apart than this are not merged
ALIGN_LEAD = 0.0    # start an aligned token this much before its CTC spike; 0.15 was tried on dev and was no better
TRIM_MARGIN = 0.5   # a long unit is trimmed only if its words end this long before the limit
MIN_PIECE = 3.0     # shortest piece a split may leave


def key(s):  # e21_split_counts.py's entity text key
    return re.sub(r"[^a-z0-9\- ]", '', s.lower()).strip()


def group_of(typ, text):
    k = key(text)
    if k in STOP:
        return 'stop'
    if typ == 'ORG' and k in FIN:
        return 'fin'
    if typ in ('GPE', 'PRODUCT') and k in QTR:
        return 'quarter'
    return 'core'


def dur(tok):
    """A generous duration for a token: about the 90th percentile of the timed tokens of its length."""
    return 0.055 * len(tok) + 0.15


def read_rows(path):
    with open(path, encoding='utf-8') as f:
        rows = [line.rstrip('\n').split('|') for line in f][1:]
    return [r for r in rows if len(r) == 8]


def audio_seconds(path):
    with wave.open(path) as w:
        return w.getnframes() / w.getframerate()


def call_energy(path, smooth=5):
    """Log energy (dB) of a 16-bit mono wav per 10 ms frame, smoothed over `smooth` frames (50 ms), so that the
    short closure of a stop consonant inside a word is not taken for a pause."""
    import numpy as np
    with wave.open(path) as w:
        assert w.getsampwidth() == 2 and w.getnchannels() == 1, path
        hop = w.getframerate() // 100
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32)
    n = len(x) // hop
    db = 10 * np.log10((x[:n * hop].reshape(n, hop) ** 2).mean(axis=1) + 1.0)
    return np.convolve(db, np.ones(smooth) / smooth, mode='same') if smooth > 1 else db


def estimate_times(rows, audio_len, aligned=None):
    """(start, end) in seconds for every token, and whether ConEC timed it: ConEC's times where it has them, then
    the aligned times of align_untimed.py ({row: [start, end]}), estimated for the rest."""
    n = len(rows)
    ts = [float(r[2]) if r[2].strip() else None for r in rows]
    te = [float(r[3]) if r[3].strip() else None for r in rows]
    conec = [t is not None for t in ts]
    # the ConEC-timed tokens around each token bound its aligned time (align_untimed.py pads its windows by 0.3 s)
    prev_end, next_start, last = [0.0] * n, [audio_len] * n, 0.0
    for i in range(n):
        prev_end[i] = last
        if conec[i]:
            last = te[i] if te[i] is not None else ts[i]
    nxt = audio_len
    for i in range(n - 1, -1, -1):
        next_start[i] = nxt
        if conec[i]:
            nxt = ts[i]
    for k, (a_s, a_e) in (aligned or {}).items():
        if conec[k]:
            continue
        lo, hi = prev_end[k], max(prev_end[k], next_start[k])
        a_s = min(max(a_s - ALIGN_LEAD, lo), hi)
        a_e = min(max(a_e, a_s), hi)
        if te[k] is not None:  # ConEC knows its end: keep it
            ts[k] = min(a_s, te[k] - 0.05)
        else:
            ts[k], te[k] = a_s, a_e
    for k in range(n):  # a ConEC end without a start or an aligned time: start one natural duration before it
        if ts[k] is None and te[k] is not None:
            ts[k] = max(prev_end[k], te[k] - dur(rows[k][0]))
    s, e = [None] * n, [None] * n
    anchors = [i for i in range(n) if ts[i] is not None]
    for k, i in enumerate(anchors):
        nxt = ts[anchors[k + 1]] if k + 1 < len(anchors) else audio_len
        s[i] = ts[i]
        end = te[i] if te[i] is not None else ts[i] + dur(rows[i][0])
        e[i] = max(s[i] + 0.02, min(end, max(nxt, s[i] + 0.02)))  # no overlap with the next timed token

    def pause_weight(j):  # how likely a pause after token j is: a speaker change, a sentence end, other punctuation
        w = 10.0 if j + 1 < n and rows[j + 1][1] != rows[j][1] else 0.0
        p = rows[j][4].strip()
        return w + (3.0 if p in SENT_END else 0.3 if p else 0.0)

    def place(run, left, right, mode):
        """Lay the untimed tokens `run` out in [left, right]."""
        d = [dur(rows[j][0]) for j in run]
        total = sum(d)
        if mode == 'lead':          # before the first timed token: end at `right`
            left = max(0.0, right - total)
        span = max(0.0, right - left)
        if mode == 'tail':          # after the last timed token: natural durations from `left`
            span = max(span, 0.0)
            scale, gaps = 1.0, [0.0] * (len(run) + 1)
            if left + total > right:
                scale = span / total if total > 0 else 0.0
        elif total >= span:
            scale, gaps = (span / total if total > 0 else 0.0), [0.0] * (len(run) + 1)
        else:
            scale, slack = 1.0, span - total
            # gap g lies before run[g] (gap 0 after the timed token before the run); the last gap lies after the run
            w = [pause_weight(run[0] - 1)] + [pause_weight(run[g - 1]) for g in range(1, len(run) + 1)]
            if sum(w) == 0:
                w = [1.0] * (len(run) + 1)
            gaps = [slack * x / sum(w) for x in w]
        t = left
        for g, j in enumerate(run):
            t += gaps[g]
            s[j] = t
            t += d[g] * scale
            e[j] = t

    i = 0
    while i < n:
        if s[i] is not None:
            i += 1
            continue
        j = i
        while j < n and s[j] is None:
            j += 1
        run = list(range(i, j))
        if i == 0 and j == n:
            place(run, 0.0, audio_len, 'tail')
        elif i == 0:
            place(run, 0.0, s[j], 'lead')
        elif j == n:
            place(run, e[i - 1], audio_len, 'tail')
        else:
            place(run, e[i - 1], s[j], 'mid')
        i = j
    for i in range(n):  # keep time order
        if i and s[i] < e[i - 1] - 1e-6 and not conec[i]:
            s[i] = e[i - 1]
        e[i] = max(e[i], s[i])
    return s, e, conec


def build_call(fid, rows, wt, audio_len, aligned=None, energy=None, rev_ids=None):
    """energy: the call's smoothed log energy per 10 ms frame (cuts snap to its minimum in a pause); rev_ids: the
    entity ids of Rev's own wer_tags for this call (to tell ConEC's re-tagged ids from Rev's)."""
    n = len(rows)
    s, e, timed = estimate_times(rows, audio_len, aligned)

    # entities of the core types, as token index lists
    ents = collections.defaultdict(list)
    for i, r in enumerate(rows):
        for eid in ast.literal_eval(r[7]):
            ents[eid].append(i)
    core = {}
    for eid, idx in ents.items():
        typ = wt.get(eid, {}).get('entity_type')
        if typ not in CORE:
            continue
        assert idx == list(range(idx[0], idx[-1] + 1)), (fid, eid, 'entity tokens not contiguous')
        core[eid] = (typ, idx[0], idx[-1] + 1)
    # ConEC kept Rev's id beside its own re-tagged id on some spans: one entity per span, ConEC's id first
    by_span = collections.defaultdict(list)
    for eid, (typ, a, b) in core.items():
        by_span[(a, b)].append(eid)
    alt = {}
    stats_dups = 0
    for span, eids in by_span.items():
        if len(eids) < 2:
            continue
        eids.sort(key=lambda x: (rev_ids is not None and x in rev_ids, int(x) if x.isdigit() else 0, x))
        keep, drop = eids[0], eids[1:]
        alt[keep] = [{'id': d, 'type': core[d][0]} for d in drop]
        for d in drop:
            del core[d]
        stats_dups += len(drop)

    # 1. sentences (e21_split_counts.py)
    sents, cur = [], []
    for i, r in enumerate(rows):
        if cur and r[1] != rows[cur[-1]][1]:
            sents.append(cur)
            cur = []
        cur.append(i)
        if r[4] in SENT_END:
            sents.append(cur)
            cur = []
    if cur:
        sents.append(cur)
    # 2. a sentence without a timed token joins the one before it, or the next one when it is the next speaker's
    units = []
    pending = []
    has_time = [any(timed[i] for i in sent) for sent in sents]
    next_timed = [None] * len(sents)
    nxt = None
    for k in range(len(sents) - 1, -1, -1):
        next_timed[k] = nxt
        if has_time[k]:
            nxt = k
    for k, sent in enumerate(sents):
        if not has_time[k]:
            spk = rows[sent[0]][1]
            nt = next_timed[k]
            to_next = nt is not None and spk == rows[sents[nt][0]][1] and (not units or spk != rows[units[-1][-1]][1])
            if pending or not units or to_next:  # keep token order: once pending, the rest waits too
                pending += sent
            else:
                units[-1] = units[-1] + sent
            continue
        units.append(pending + sent)
        pending = []
    if pending:  # a call without any timed token
        units.append(pending)
    stats = collections.Counter(sentences=len(sents), untimed_sentences=sum(1 for x in sents if not any(timed[i] for i in x)),
                                duplicate_entities_dropped=stats_dups)
    # 3. join units that an entity crosses
    first_tok = [u[0] for u in units]
    unit_of = [0] * n
    for k, u in enumerate(units):
        for i in u:
            unit_of[i] = k
    joins = set()
    for typ, a, b in core.values():
        for k in range(unit_of[a], unit_of[b - 1]):
            joins.add(k)  # join unit k with k + 1
    merged = []
    for k, u in enumerate(units):
        if k - 1 in joins:
            merged[-1] = merged[-1] + u
        else:
            merged.append(u)
    stats['entity_joins'] += len(joins)
    units = [(u[0], u[-1] + 1) for u in merged]  # [first, last + 1) token ranges
    assert units[0][0] == 0 and units[-1][1] == n and all(a[1] == b[0] for a, b in zip(units, units[1:]))

    inside_entity = [False] * (n + 1)  # inside_entity[i]: a cut before token i would cut an entity
    for typ, a, b in core.values():
        for i in range(a + 1, b):
            inside_entity[i] = True

    cut_cache = {}

    def cut(i):
        """The cut before token i (0 < i < n): in the pause before it, at most LEAD before its start (the middle of a
        pause up to 1 s); with `energy`, the quietest 10 ms frame between the end of token i - 1 and the start of
        token i instead."""
        if i not in cut_cache:
            lo, hi = e[i - 1], s[i]
            c = hi - min(max(0.0, hi - lo) / 2, LEAD)
            if energy is not None and hi - lo >= 0.05:
                f0, f1 = int(math.ceil(lo * 100)), int(math.floor(hi * 100))
                if f1 > f0 and f0 >= 0 and f1 <= len(energy):
                    seg = energy[f0:f1]
                    best = float(seg.min())
                    cands = [f for f in range(f0, f1) if energy[f] <= best + 1e-6]
                    f = min(cands, key=lambda f: abs((f + 0.5) / 100 - (lo + hi) / 2))
                    c = (f + 0.5) / 100
            cut_cache[i] = c
        return cut_cache[i]

    def boundary(i):  # where the window of the unit starting at token i starts
        return max(cut(i), s[i] - LEAD)

    def win_start(i):
        return max(0.0, s[0] - LEAD) if i == 0 else boundary(i)

    def win_end(j):  # window end of a unit ending before token j
        if j == n:
            return min(audio_len, e[n - 1] + TAIL_PAUSE)
        return min(cut(j), e[j - 1] + TAIL_PAUSE)

    # 4-5. windows; trim or split the long units
    pieces = []  # (first, last + 1, t_start, t_end)
    for a, b in units:
        t_a, t_b = win_start(a), win_end(b)
        if t_b - t_a <= MAX_WIN:
            pieces.append((a, b, t_a, t_b))
            continue
        if e[b - 1] + TRIM_MARGIN - t_a <= MAX_WIN:
            pieces.append((a, b, t_a, t_a + MAX_WIN))
            stats['trimmed'] += 1
            continue
        stats['split_units'] += 1
        start_tok, t0 = a, t_a
        while True:
            speech_end = min(t_b, e[b - 1] + TRIM_MARGIN)
            if speech_end - t0 <= MAX_WIN:
                pieces.append((start_tok, b, t0, min(t_b, t0 + MAX_WIN)))
                break
            cands = []
            for i in range(start_tok + 1, b):
                if inside_entity[i]:
                    continue
                nxt = boundary(i)                       # the right piece starts here
                end = win_end(i)                        # the left piece ends here (a long pause belongs to neither)
                if end - t0 > MAX_WIN or speech_end - nxt < 1.0:
                    continue
                gap = max(0.0, s[i] - e[i - 1])
                score = (gap + (0.3 if rows[i - 1][4].strip() else 0.0) + (0.2 if timed[i - 1] and timed[i] else 0.0)
                         - (1.0 if end - t0 < MIN_PIECE else 0.0))
                cands.append((speech_end - nxt <= MAX_WIN, score, i, end, nxt))
            if not cands:
                raise RuntimeError(f'{fid}: no place to split the unit at rows {start_tok}-{b}')
            if any(x[0] for x in cands):  # prefer cuts after which the rest fits in one piece
                cands = [x for x in cands if x[0]]
            _, _, i, end, nxt = max(cands, key=lambda x: (x[1], x[2]))
            pieces.append((start_tok, i, t0, end))
            stats['split_pieces'] += 1
            start_tok, t0 = i, nxt

    # 6. merge consecutive units of the same speaker
    segs = []
    for a, b, t_a, t_b in pieces:
        spk = rows[a][1]
        if (segs and segs[-1]['spk'] == spk and t_b - segs[-1]['t_a'] <= MAX_WIN
                and s[a] - e[segs[-1]['b'] - 1] <= MAX_MERGE_GAP):
            segs[-1]['b'] = b
            segs[-1]['t_b'] = t_b
        else:
            segs.append(dict(a=a, b=b, t_a=t_a, t_b=t_b, spk=spk))

    out = []
    for k, g in enumerate(segs):
        a, b = g['a'], g['b']
        words = [r[0] for r in rows[a:b]]
        punct = [r[4] for r in rows[a:b]]
        entities = []
        for eid, (typ, x, y) in sorted(core.items(), key=lambda kv: kv[1][1]):
            if a <= x and y <= b:
                text = ' '.join(r[0] for r in rows[x:y])
                ent = dict(id=eid, type=typ, group=group_of(typ, text), s=x - a, e=y - a)
                if eid in alt:
                    ent['alt'] = alt[eid]
                entities.append(ent)
            else:
                assert y <= a or x >= b, (fid, eid, 'entity cut by a segment boundary')
        t0 = round(max(0.0, g['t_a'] - PREROLL), 3)
        t1 = round(g['t_b'], 3)
        assert 0 < t1 - t0 <= MAX_WIN + PREROLL + 1e-6, (fid, k, t0, t1)
        out.append(dict(utt_id=f'{fid}_{k:04d}', call=fid, speaker=g['spk'], t0=t0, t1=t1, words=words, punct=punct,
                        ref=' '.join(w + p for w, p in zip(words, punct)), rows=[a, b],
                        untimed=sum(1 for i in range(a, b) if not timed[i]), entities=entities))
    # invariants: every token once, inside its own window (within 30 ms: at crosstalk the aligner can put a token
    # after the next speaker's ConEC start, and clamping then leaves its 20 ms minimum length overlapping it)
    assert [x for o in out for x in range(*o['rows'])] == list(range(n))
    for o in out:
        for i in range(*o['rows']):
            if not (o['t0'] - 0.03 <= s[i] and e[i] <= o['t1'] + 0.03):
                stats['tokens_outside_window'] += 1
    for p, q in zip(out, out[1:]):
        assert q["t0"] >= p["t1"] - PREROLL - 2e-3, (fid, p['utt_id'], q['utt_id'], 'windows overlap')
    stats['units'] = len(units)
    stats['pieces'] = len(pieces)
    return out, stats


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--raw', default='data/earnings21/raw')
    ap.add_argument('--out', default='data/earnings21')
    ap.add_argument('--align', default='data/earnings21/align', help="align_untimed.py's output folder")
    ap.add_argument('--no-align', action='store_true', help='estimate every untimed token instead of using aligned times')
    ap.add_argument('--energy', action='store_true',
                    help='cut at the quietest point of a pause (tried on dev: WER 7.94%% against 7.84%%; not used)')
    args = ap.parse_args()
    meta = {r['file_id']: r for r in csv.DictReader(open(os.path.join(args.raw, 'meta/earnings21-file-metadata.csv')))}
    eval10 = {r['file_id'] for r in csv.DictReader(open(os.path.join(args.raw, 'probe/eval10-file-metadata.csv')))}
    assert len(meta) == 44 and len(eval10) == 11 and not (eval10 & DEV) and DEV <= set(meta)
    split_of = {fid: 'dev' if fid in DEV else 'eval10' if fid in eval10 else 'testB' for fid in meta}
    per = collections.defaultdict(list)
    agg = collections.defaultdict(collections.Counter)
    durs = collections.defaultdict(list)
    for fid in sorted(meta):
        rows = read_rows(os.path.join(args.raw, 'conec_e21/ts', fid + '.nlp'))
        with open(os.path.join(args.raw, 'conec_e21/wt', fid + '.wer_tag.json'), encoding='utf-8') as f:
            wt = json.load(f)
        audio_len = audio_seconds(os.path.join(args.raw, 'audio', fid + '.wav'))
        assert abs(audio_len - float(meta[fid]['audio_length'])) < 1.0, (fid, audio_len)
        aligned = None
        if not args.no_align:
            with open(os.path.join(args.align, fid + '.json'), encoding='utf-8') as f:
                aligned = {int(k): v for k, v in json.load(f)['times'].items()}
            assert all(0 <= k < len(rows) and not rows[k][2].strip() for k in aligned), (fid, 'aligned rows do not match')
        energy = call_energy(os.path.join(args.raw, 'audio', fid + '.wav')) if args.energy else None
        rev_path = os.path.join(args.raw, 'rev/wer_tags', fid + '.wer_tag.json')
        rev_ids = set(json.load(open(rev_path, encoding='utf-8'))) if os.path.exists(rev_path) else None
        if rev_ids is None:
            print(f'[manifest] {fid}: no Rev wer_tags file; duplicate spans keep their lowest id', flush=True)
        segs, st = build_call(fid, rows, wt, audio_len, aligned, energy, rev_ids)
        st['aligned_tokens'] = len(aligned or {})
        sp = split_of[fid]
        for g in segs:
            g['split'] = sp
            per[sp].append(g)
            durs[sp].append(g['t1'] - g['t0'])
            for ent in g['entities']:
                agg[sp]['ent_' + ent['group']] += 1
                if ent['group'] == 'core':
                    agg[sp]['core_' + ent['type']] += 1
        agg[sp].update(st)
        agg[sp]['calls'] += 1
        agg[sp]['segments'] += len(segs)
        agg[sp]['tokens'] += len(rows)
        agg[sp]['untimed_tokens'] += sum(g['untimed'] for g in segs)
    os.makedirs(args.out, exist_ok=True)
    for sp in ('dev', 'eval10', 'testB'):
        path = os.path.join(args.out, f'{sp}.jsonl')
        with open(path + '.tmp', 'w', encoding='utf-8') as f:
            for g in per[sp]:
                f.write(json.dumps(g, ensure_ascii=False) + '\n')
        os.replace(path + '.tmp', path)
        d = sorted(durs[sp])
        print(f'[manifest] {sp}: {path}', dict(sorted(agg[sp].items())))
        print(f'[manifest] {sp}: window seconds mean {sum(d) / len(d):.2f} median {d[len(d) // 2]:.2f} '
              f'max {d[-1]:.2f}, over 29.6 s: {sum(x > 29.6 + 1e-6 for x in d)}, hours {sum(d) / 3600:.2f}')
    print('[manifest] core entities dev/eval10/testB:', [agg[sp]['ent_core'] for sp in ('dev', 'eval10', 'testB')],
          '(planning: 1089/2466/5734)')
    return 0


if __name__ == '__main__':
    sys.exit(main())

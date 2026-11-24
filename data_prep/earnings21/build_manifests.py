"""Build the Earnings-21 segment manifests data/earnings21/{dev,eval10,testB}.jsonl from the ConEC files.

Usage (from the repo root; data/ holds untrusted downloads, so run with -I):
  python -I data_prep/earnings21/build_manifests.py [--raw data/earnings21/raw] [--out data/earnings21]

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
  entities  one per entity of a core type (PERSON, ORG, GPE, LOC, PRODUCT): {id, type, group, s, e}, where [s, e) are
            word indices into `words` and group is core (scored), fin (COVID, COVID-19, EBITDA, GAAP, non-GAAP, SEC tagged
            ORG: scored separately), quarter (Q1-Q4 tagged GPE or PRODUCT: scored separately) or stop ("the", "and":
            dropped), exactly as e21_split_counts.py counts them.

The final segmentation rule (README, Data):
1. Sentences end after a token whose punctuation is . ? or ! and at a speaker change (e21_split_counts.py's rule).
2. ConEC gives no time to any token that carries punctuation, nor to some others: 32% of all tokens, and 43% of
   sentences start with an untimed token. Their times are estimated between the neighbouring timed tokens, with a
   generous duration per token (about the 90th percentile of the timed ones); time left over in a gap goes to the
   pauses after punctuation. A sentence without any timed token joins the sentence before it (the first one of a
   call joins the next), as in e21_split_counts.py.
3. Units that an entity crosses are joined, so that no entity is ever cut.
4. A boundary between two units lies in the pause between them, at most 0.5 s before the next unit's first token; the
   call's last unit ends 1 s after its last token's estimated end.
5. A unit longer than 29.5 s is trimmed when its words end at least 0.5 s before the limit (the rest is a pause) and
   split otherwise, at the best pauses between its tokens, never inside an entity.
6. Consecutive units of the same speaker merge while the merged window is at most 29.5 s.
7. Each window starts 0.1 s earlier (pre-roll), so t1 - t0 <= 29.6 s.
It prints counts only, never text: the output goes to a log that is committed.
"""
import argparse
import ast
import collections
import csv
import json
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
TAIL = 1.0          # pause kept after the call's last token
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


def estimate_times(rows, audio_len):
    """(start, end) in seconds for every token: ConEC's where it has them, estimated in between."""
    n = len(rows)
    ts = [float(r[2]) if r[2].strip() else None for r in rows]
    te = [float(r[3]) if r[3].strip() else None for r in rows]
    s, e = [None] * n, [None] * n
    anchors = [i for i in range(n) if ts[i] is not None]
    for k, i in enumerate(anchors):
        nxt = ts[anchors[k + 1]] if k + 1 < len(anchors) else audio_len
        s[i] = ts[i]
        end = te[i] if te[i] is not None else ts[i] + dur(rows[i][0])
        e[i] = max(s[i] + 0.02, min(end, max(nxt, s[i] + 0.02)))  # no overlap with the next timed token

    def pause_after(j):  # a pause is likely after punctuation or before a speaker change
        return bool(rows[j][4].strip()) or (j + 1 < n and rows[j + 1][1] != rows[j][1])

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
            # gap g lies before run[g]; the last gap lies after the run
            where = [g for g in range(1, len(run) + 1) if pause_after(run[g - 1])]
            if not where:
                where = list(range(len(run) + 1))
            gaps = [0.0] * (len(run) + 1)
            for g in where:
                gaps[g] = slack / len(where)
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
        if i and s[i] < e[i - 1] - 1e-6 and ts[i] is None:
            s[i] = e[i - 1]
        e[i] = max(e[i], s[i])
    return s, e, [t is not None for t in ts]


def build_call(fid, rows, wt, audio_len):
    n = len(rows)
    s, e, timed = estimate_times(rows, audio_len)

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
    # 2. a sentence without a timed token joins the one before it (the first ones join the next)
    units = []
    pending = []
    for sent in sents:
        if not any(timed[i] for i in sent):
            if units:
                units[-1] = units[-1] + sent
            else:
                pending += sent
            continue
        units.append(pending + sent)
        pending = []
    if pending:  # a call without any timed token
        units.append(pending)
    stats = collections.Counter(sentences=len(sents), untimed_sentences=sum(1 for x in sents if not any(timed[i] for i in x)))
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

    def boundary(i):
        """Cut time before token i (0 < i < n): in the pause before it, at most LEAD before its start."""
        gap = max(0.0, s[i] - e[i - 1])
        return s[i] - min(gap / 2, LEAD)

    def win_start(i):
        return max(0.0, s[0] - LEAD) if i == 0 else boundary(i)

    def win_end(j):  # window end of a unit ending before token j
        return min(audio_len, e[n - 1] + TAIL) if j == n else boundary(j)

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
                c = boundary(i)
                if c - t0 > MAX_WIN or c - t0 < MIN_PIECE or speech_end - c < 1.0:
                    continue
                balanced = speech_end - c <= MAX_WIN
                gap = max(0.0, s[i] - e[i - 1])
                score = gap + (0.3 if rows[i - 1][4].strip() else 0.0) + (0.2 if timed[i - 1] and timed[i] else 0.0)
                cands.append((balanced, score, i, c))
            if not cands:
                raise RuntimeError(f'{fid}: no place to split the unit at rows {start_tok}-{b}')
            if any(x[0] for x in cands) and speech_end - t0 <= 2 * MAX_WIN:
                cands = [x for x in cands if x[0]]
            _, _, i, c = max(cands, key=lambda x: (x[1], x[2]))
            pieces.append((start_tok, i, t0, c))
            stats['split_pieces'] += 1
            start_tok, t0 = i, c

    # 6. merge consecutive units of the same speaker
    segs = []
    for a, b, t_a, t_b in pieces:
        spk = rows[a][1]
        if segs and segs[-1]['spk'] == spk and t_b - segs[-1]['t_a'] <= MAX_WIN and segs[-1]['t_b'] >= t_a - 1e-9:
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
                entities.append(dict(id=eid, type=typ, group=group_of(typ, text), s=x - a, e=y - a))
            else:
                assert y <= a or x >= b, (fid, eid, 'entity cut by a segment boundary')
        t0 = round(max(0.0, g['t_a'] - PREROLL), 3)
        t1 = round(g['t_b'], 3)
        assert 0 < t1 - t0 <= MAX_WIN + PREROLL + 1e-6, (fid, k, t0, t1)
        out.append(dict(utt_id=f'{fid}_{k:04d}', call=fid, speaker=g['spk'], t0=t0, t1=t1, words=words, punct=punct,
                        ref=' '.join(w + p for w, p in zip(words, punct)), rows=[a, b],
                        untimed=sum(1 for i in range(a, b) if not timed[i]), entities=entities))
    # invariants: every token once, windows in order
    assert [x for o in out for x in range(*o['rows'])] == list(range(n))
    for p, q in zip(out, out[1:]):
        assert q["t0"] >= p["t1"] - PREROLL - 2e-3, (fid, p['utt_id'], q['utt_id'], 'windows overlap')
    stats['units'] = len(units)
    stats['pieces'] = len(pieces)
    return out, stats


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--raw', default='data/earnings21/raw')
    ap.add_argument('--out', default='data/earnings21')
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
        segs, st = build_call(fid, rows, wt, audio_len)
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

"""Per-split Earnings-21 (ConEC) segment and core-entity counts, before and after the entity filter described in README.md.
Usage: python e21_split_counts.py <root>
Expected layout under <root> (all files downloaded from the public repos):
  meta/earnings21-file-metadata.csv      revdotcom/speech-datasets earnings21/earnings21-file-metadata.csv
  probe/eval10-file-metadata.csv         revdotcom/speech-datasets earnings21/eval10-file-metadata.csv
  conec_e21/ts/<file_id>.nlp             huangruizhe/ConEC earnings21/transcripts/timestamps/<file_id>.nlp
  conec_e21/wt/<file_id>.wer_tag.json    huangruizhe/ConEC earnings21/transcripts/wer_tags/<file_id>.wer_tag.json
Planning-time output (2026-11-11): dev 688 segs, core 1,129 raw / 1,089 filtered; Test-A 1,820 / 2,577 / 2,466;
Test-B 4,314 / 6,087 / 5,734; total 6,822 / 9,793 / 9,289; segments longer than 30 s: 7 / 15 / 84.
Reproduces the segmentation logic of conec_stats.py (sentence split at . ? ! and speaker change; start = first
timestamped token; end = next sentence start; merge same-speaker consecutive sentences while <= 30 s)."""
import sys, os, json, csv, ast, collections, re
root = sys.argv[1]
meta = {r['file_id']: r for r in csv.DictReader(open(os.path.join(root, 'meta/earnings21-file-metadata.csv')))}
eval10 = {r['file_id'] for r in csv.DictReader(open(os.path.join(root, 'probe/eval10-file-metadata.csv')))}
DEV = {'4364366', '4375653', '4385388', '4384744'}
CORE = ['PERSON', 'ORG', 'GPE', 'LOC', 'PRODUCT']
STOP = {'the', 'and'}
FIN = {'covid', 'covid-19', 'ebitda', 'gaap', 'non-gaap', 'sec'}
QTR = {'q1', 'q2', 'q3', 'q4'}
def key(s): return re.sub(r"[^a-z0-9\- ]", '', s.lower()).strip()
agg = collections.defaultdict(lambda: collections.Counter())
for fid in sorted(meta):
    split = 'testA' if fid in eval10 else ('dev' if fid in DEV else 'testB')
    rows = [l.rstrip('\n').split('|') for l in open(os.path.join(root, 'conec_e21/ts', fid + '.nlp'), encoding='utf-8')][1:]
    rows = [r for r in rows if len(r) == 8]
    wt = json.load(open(os.path.join(root, 'conec_e21/wt', fid + '.wer_tag.json'), encoding='utf-8'))
    toks = [r[0] for r in rows]
    ids = collections.defaultdict(list)
    for i, r in enumerate(rows):
        for e in ast.literal_eval(r[7]):
            ids[e].append(i)
    for e, idx in ids.items():
        typ = wt.get(e, {}).get('entity_type')
        if typ not in CORE: continue
        txt = key(' '.join(toks[i] for i in idx))
        agg[split]['core_raw'] += 1
        if txt in STOP: agg[split]['drop_stopword'] += 1; continue
        if typ == 'ORG' and txt in FIN: agg[split]['sep_fin_abbrev'] += 1; continue
        if typ in ('GPE', 'PRODUCT') and txt in QTR: agg[split]['sep_quarter'] += 1; continue
        agg[split]['core_filtered'] += 1
        agg[split]['f_' + typ] += 1
    # segmentation (same as conec_stats.py)
    sents, cur = [], []
    for i, r in enumerate(rows):
        if cur and r[1] != rows[cur[-1]][1]:
            sents.append(cur); cur = []
        cur.append(i)
        if r[4] in ('.', '?', '!'):
            sents.append(cur); cur = []
    if cur: sents.append(cur)
    def first_ts(s):
        for i in s:
            if rows[i][2].strip(): return float(rows[i][2])
        return None
    def last_te(s):
        for i in reversed(s):
            if rows[i][3].strip():
                try: return float(rows[i][3])
                except ValueError: pass
        return None
    st = []
    for s_ in sents:
        t_ = first_ts(s_)
        if t_ is None and st: st[-1] = (st[-1][0] + s_, st[-1][1])
        elif t_ is not None: st.append((s_, t_))
    spans = []
    for k, (s, t) in enumerate(st):
        end = st[k + 1][1] if k + 1 < len(st) else last_te(s)
        if end is None or end <= t: end = t + 0.5
        spans.append((t, end, s))
    segs, cs = [], None
    for t, e, s in spans:
        spk = rows[s[0]][1]
        if cs and cs['spk'] == spk and e - cs['start'] <= 30.0:
            cs['end'] = e; cs['idx'] += s
        else:
            if cs: segs.append(cs)
            cs = {'start': t, 'end': e, 'spk': spk, 'idx': list(s)}
    if cs: segs.append(cs)
    agg[split]['segments'] += len(segs)
    agg[split]['seg_over_30s'] += sum(1 for g in segs if g['end'] - g['start'] > 30)
    agg[split]['calls'] += 1
    agg[split]['hours_x1000'] += round(float(meta[fid]['audio_length']) / 3.6)
tot = collections.Counter()
for sp in ['dev', 'testA', 'testB']:
    a = agg[sp]; tot.update(a)
    print(sp, dict(a))
print('total', dict(tot))

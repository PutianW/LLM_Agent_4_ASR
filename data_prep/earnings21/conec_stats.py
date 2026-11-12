import sys, os, json, csv, ast, collections, statistics, re, difflib
root = sys.argv[1]  # research/earnings
meta = {r['file_id']: r for r in csv.DictReader(open(os.path.join(root, 'meta/earnings21-file-metadata.csv')))}
eval10 = {r['file_id'] for r in csv.DictReader(open(os.path.join(root, 'probe/eval10-file-metadata.csv')))}
NE = ['PERSON','ORG','GPE','LOC','PRODUCT','EVENT','NORP','FAC']
CORE = ['PERSON','ORG','GPE','LOC','PRODUCT']
def norm(t): return re.sub(r"('s|’s|s')$", '', t.lower()).strip(".,;:!?\"'()-")
mention = collections.Counter(); tokc = collections.Counter(); cov = collections.Counter(); cov_any = collections.Counter()
ctx_sizes = []; ctx_second = collections.Counter()
ts_tok = 0; all_tok = 0; orig_tok = 0; diff_tok = 0; unk_orig = 0; unk_conec = 0
segs_all = []; seg_ne = 0; seg_core = 0; long_sents = 0; nsent = 0
per_file = {}
DROP = collections.Counter()
uncov = collections.defaultdict(collections.Counter); strs = collections.defaultdict(collections.Counter)
uniq = collections.defaultdict(set)
for fid in sorted(meta):
    ctxl = [l.split() for l in open(os.path.join(root, 'conec_e21/ctx', fid + '.txt'), encoding='utf-8') if l.strip()]
    ctx = {w[0].lower() for w in ctxl}
    for w in ctxl:
        ctx_second[len(w)] += 1
    ctx_sizes.append(len(ctx))
    rows = [l.rstrip('\n').split('|') for l in open(os.path.join(root, 'conec_e21/ts', fid + '.nlp'), encoding='utf-8')][1:]
    rows = [r for r in rows if len(r) == 8]
    wt = json.load(open(os.path.join(root, 'conec_e21/wt', fid + '.wer_tag.json'), encoding='utf-8'))
    orig = [l.split('|')[0] for l in open(os.path.join(root, 'refs', fid + '.nlp'), encoding='utf-8')][1:]
    toks = [r[0] for r in rows]
    unk_orig += sum(1 for t in orig if t.lower() in ('<unk>', '<inaudible>'))
    unk_conec += sum(1 for t in toks if t.lower() in ('<unk>', '<inaudible>'))
    sm = difflib.SequenceMatcher(None, orig, toks, autojunk=False)
    diff_tok += sum(max(i2 - i1, j2 - j1) for op, i1, i2, j1, j2 in sm.get_opcodes() if op != 'equal')
    orig_tok += len(orig); all_tok += len(toks)
    ids = collections.defaultdict(list)
    tok_ne = [None] * len(rows)
    for i, r in enumerate(rows):
        if r[2].strip(): ts_tok += 1
        for e in ast.literal_eval(r[7]):
            ids[e].append(i)
    fc = collections.Counter()
    for e, idx in ids.items():
        typ = wt.get(e, {}).get('entity_type')
        if typ not in NE: continue
        mention[typ] += 1; fc[typ] += 1
        uniq[typ].add(' '.join(toks[i] for i in idx).lower())
        hit_all = True; hit_any = False
        for i in idx:
            tokc[typ] += 1
            if norm(toks[i]) in ctx: cov[typ] += 1; hit_any = True
            else: hit_all = False
            tok_ne[i] = typ
        if hit_all: cov_any[typ] += 1
        strs[typ][' '.join(toks[i] for i in idx)] += 1
        if not hit_any: uncov[typ][' '.join(toks[i] for i in idx)] += 1
    # sentence segmentation using timestamps
    sents = []; cur = []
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
        if t_ is None and st: st[-1] = (st[-1][0] + s_, st[-1][1]); DROP['merged'] += len(s_)
        elif t_ is None: DROP['lost'] += len(s_)
        else: st.append((s_, t_))
    spans = []
    for k, (s, t) in enumerate(st):
        end = st[k + 1][1] if k + 1 < len(st) else last_te(s)
        if end is None or end <= t: end = t + 0.5
        spans.append((t, end, s))
        nsent += 1
        if end - t > 30: long_sents += 1
    # greedy merge into <=30 s segments, same speaker, consecutive
    segs = []; cs = None
    for t, e, s in spans:
        spk = rows[s[0]][1]
        if cs and cs['spk'] == spk and e - cs['start'] <= 30.0:
            cs['end'] = e; cs['idx'] += s
        else:
            if cs: segs.append(cs)
            cs = {'start': t, 'end': e, 'spk': spk, 'idx': list(s)}
    if cs: segs.append(cs)
    for sg in segs:
        d = sg['end'] - sg['start']; segs_all.append(d)
        types = {tok_ne[i] for i in sg['idx'] if tok_ne[i]}
        if types: seg_ne += 1
        if types & set(CORE): seg_core += 1
    per_file[fid] = dict(ctx=len(ctx), segs=len(segs), core=sum(fc[t] for t in CORE))
H = sum(float(m['audio_length']) for m in meta.values()) / 3600
print(f'ConEC tokens={all_tok} (orig {orig_tok}); token-level edit ops vs orig={diff_tok} ({100*diff_tok/orig_tok:.2f}%); <unk>/<inaudible> orig={unk_orig} conec={unk_conec}')
print(f'tokens with ts={ts_tok} ({100*ts_tok/all_tok:.1f}%)')
print('ctx list: columns per line', dict(ctx_second), f'unique words/file min={min(ctx_sizes)} median={statistics.median(ctx_sizes)} max={max(ctx_sizes)} total={sum(ctx_sizes)}')
print('ConEC NE: type mentions tokens uniq_lc per_h tokcov% mentioncov_all%')
for t in NE:
    print(f'  {t:8s} {mention[t]:5d} {tokc[t]:5d} {len(uniq[t]):5d} {mention[t]/H:6.1f} {100*cov[t]/max(1,tokc[t]):5.1f} {100*cov_any[t]/max(1,mention[t]):5.1f}')
print(f'  core mentions={sum(mention[t] for t in CORE)} per_h={sum(mention[t] for t in CORE)/H:.1f}; all8 mentions={sum(mention.values())}')
q = statistics.quantiles(segs_all, n=20)
print(f'sentences(with ts)={nsent} >30s={long_sents}; merged <=30s segs={len(segs_all)} total_dur_h={sum(segs_all)/3600:.2f} median={statistics.median(segs_all):.1f}s p5={q[0]:.1f} p95={q[-1]:.1f} >30s={sum(1 for d in segs_all if d > 30)}')
print(f'segments with any NE(8 types)={seg_ne} ({100*seg_ne/len(segs_all):.1f}%), with core NE={seg_core} ({100*seg_core/len(segs_all):.1f}%)')
for name, grp in [('eval10', [f for f in per_file if f in eval10]), ('rest', [f for f in per_file if f not in eval10])]:
    print(name, 'files', len(grp), 'segs', sum(per_file[f]['segs'] for f in grp), 'core mentions', sum(per_file[f]['core'] for f in grp))

print('sentence tokens merged into previous (no ts in sentence)=', DROP['merged'], 'lost=', DROP['lost'])
for t in ['PERSON','ORG','PRODUCT','GPE']:
    print(f'ConEC top {t}:', '; '.join(f'{a} ({n})' for a, n in strs[t].most_common(14)))
    print(f'  NOT in context list ({sum(uncov[t].values())} mentions):', '; '.join(f'{a} ({n})' for a, n in uncov[t].most_common(14)))

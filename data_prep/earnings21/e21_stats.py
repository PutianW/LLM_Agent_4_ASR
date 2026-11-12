import sys, os, json, csv, ast, collections, statistics, re
refdir, metacsv, eval10csv = sys.argv[1], sys.argv[2], sys.argv[3]
meta = {r['file_id']: r for r in csv.DictReader(open(metacsv))}
eval10 = {r['file_id'] for r in csv.DictReader(open(eval10csv))}
NE = ['PERSON','ORG','GPE','LOC','PRODUCT','NORP','FAC','EVENT','WORK_OF_ART','LAW','LANGUAGE']
tot_tok = 0; tot_sec = 0.0
ts_nonempty = 0; end_nonempty = 0
ent_mentions = collections.Counter(); ent_tokens = collections.Counter()
ent_strings = collections.defaultdict(collections.Counter)
tagcol_types = collections.Counter()
noncontig = 0; ids_missing_in_json = 0; multi_id_tokens = 0
per_file = {}
header_set = set()
speaker_turns = 0; turn_lens = []; sent_lens = []
for fid in sorted(meta):
    lines = open(os.path.join(refdir, fid + '.nlp'), encoding='utf-8').read().splitlines()
    header_set.add(lines[0])
    wt = json.load(open(os.path.join(refdir, fid + '.wer_tag.json'), encoding='utf-8'))
    rows = [l.split('|') for l in lines[1:] if l.strip()]
    bad = [r for r in rows if len(r) != 8]
    assert not bad, (fid, bad[:3])
    id_tokens = collections.defaultdict(list)
    prev_spk = None; cur_turn = 0; cur_sent = 0
    for i, r in enumerate(rows):
        tok, spk, ts, te, punc, case, tags, wtags = r
        if ts.strip(): ts_nonempty += 1
        if te.strip(): end_nonempty += 1
        for t in ast.literal_eval(tags):
            tagcol_types[t.split(':', 1)[1]] += 1
        ids = ast.literal_eval(wtags)
        if len(ids) > 1: multi_id_tokens += 1
        for e in ids:
            id_tokens[e].append((i, tok))
        if spk != prev_spk:
            if prev_spk is not None: turn_lens.append(cur_turn); speaker_turns += 1
            cur_turn = 0; prev_spk = spk
        cur_turn += 1
        cur_sent += 1
        if punc in ('.', '?', '!'):
            sent_lens.append(cur_sent); cur_sent = 0
    turn_lens.append(cur_turn); speaker_turns += 1
    if cur_sent: sent_lens.append(cur_sent)
    fc = collections.Counter()
    for e, toks in id_tokens.items():
        if e not in wt: ids_missing_in_json += 1; continue
        typ = wt[e]['entity_type']
        idx = [i for i, _ in toks]
        if idx != list(range(idx[0], idx[0] + len(idx))): noncontig += 1
        ent_mentions[typ] += 1; ent_tokens[typ] += len(toks); fc[typ] += 1
        ent_strings[typ][' '.join(t for _, t in toks)] += 1
    sec = float(meta[fid]['audio_length'])
    tot_tok += len(rows); tot_sec += sec
    per_file[fid] = dict(tokens=len(rows), sec=sec, ne=sum(fc[t] for t in NE), person=fc['PERSON'], org=fc['ORG'], product=fc['PRODUCT'], gpe=fc['GPE'] + fc['LOC'], json_ids=len(wt), eval10=fid in eval10)
H = tot_sec / 3600
print('headers:', header_set)
print(f'files={len(meta)} eval10={len(eval10)} hours={H:.2f} tokens={tot_tok} tokens/hour={tot_tok/H:.0f} words/sec(incl. silence)={tot_tok/tot_sec:.2f}')
print(f'rows with nonempty ts={ts_nonempty} endTs={end_nonempty}')
print('tags-column types:', dict(tagcol_types))
print(f'noncontiguous entities={noncontig} ids missing in json={ids_missing_in_json} tokens with >1 id={multi_id_tokens}')
print('\nENTITY MENTIONS (all types), mentions, tokens, per hour, unique strings (exact), unique (lowercased):')
for typ, c in ent_mentions.most_common():
    uniq = len(ent_strings[typ]); uniq_l = len({s.lower() for s in ent_strings[typ]})
    print(f'  {typ:13s} {c:6d} tok={ent_tokens[typ]:6d} per_h={c/H:7.1f} uniq={uniq:5d} uniq_lc={uniq_l:5d}')
ne_total = sum(ent_mentions[t] for t in NE); ne_tok = sum(ent_tokens[t] for t in NE)
print(f'NE-classes ({"/".join(NE)}): mentions={ne_total} per_h={ne_total/H:.1f} tokens={ne_tok} ({100*ne_tok/tot_tok:.2f}% of tokens)')
core = ['PERSON','ORG','GPE','LOC','PRODUCT']
cm = sum(ent_mentions[t] for t in core); ct = sum(ent_tokens[t] for t in core)
print(f'core (PERSON/ORG/GPE/LOC/PRODUCT): mentions={cm} per_h={cm/H:.1f} tokens={ct} ({100*ct/tot_tok:.2f}% of tokens) uniq={sum(len(ent_strings[t]) for t in core)}')
for typ in ['PERSON','ORG','PRODUCT','GPE','LOC','NORP','FAC','EVENT','LAW','ABBREVIATION']:
    mc = ent_strings[typ].most_common(15)
    print(f'\nTop {typ}:', '; '.join(f'{s} ({n})' for s, n in mc))
    singletons = [s for s, n in ent_strings[typ].items() if n == 1]
    print(f'  {typ} singletons={len(singletons)} e.g.', '; '.join(sorted(singletons)[:12]))
# per-file
print('\nper-file: fid sec tokens NE person org product gpe+loc eval10 company')
for fid, d in sorted(per_file.items(), key=lambda x: -x[1]['ne']):
    print(f"  {fid} {d['sec']:7.0f} {d['tokens']:6d} {d['ne']:4d} {d['person']:4d} {d['org']:4d} {d['product']:4d} {d['gpe']:4d} {'E10' if d['eval10'] else '   '} {meta[fid]['company_name']}")
e10 = [d for d in per_file.values() if d['eval10']]; rest = [d for d in per_file.values() if not d['eval10']]
for name, grp in [('eval10', e10), ('rest', rest)]:
    hh = sum(d['sec'] for d in grp)/3600
    print(f"{name}: files={len(grp)} hours={hh:.2f} tokens={sum(d['tokens'] for d in grp)} NE={sum(d['ne'] for d in grp)} person={sum(d['person'] for d in grp)} org={sum(d['org'] for d in grp)} product={sum(d['product'] for d in grp)} gpe+loc={sum(d['gpe'] for d in grp)}")
q = statistics.quantiles
print(f'\nspeaker turns={speaker_turns}; tokens/turn median={statistics.median(turn_lens)} p90={q(turn_lens, n=10)[-1]:.0f} max={max(turn_lens)}; turns>75 tok={sum(1 for x in turn_lens if x > 75)}')
print(f'sentences={len(sent_lens)}; tokens/sent median={statistics.median(sent_lens)} p90={q(sent_lens, n=10)[-1]:.0f} max={max(sent_lens)}; sents>75 tok={sum(1 for x in sent_lens if x > 75)}')

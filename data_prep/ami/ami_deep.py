import sys, re, os, glob, collections, statistics, json
import xml.etree.ElementTree as ET
from wordfreq import zipf_frequency
root = sys.argv[1]
NS = '{http://nite.sourceforge.net/}'
ont = ET.parse(os.path.join(root, 'ontologies', 'ne-types.xml')).getroot()
id2path = {}
def walk(node, path):
    nid = node.attrib.get(NS+'id'); name = node.attrib.get('name')
    p = path + [name] if name and name != 'ne-root' else path
    if nid: id2path[nid] = '/'.join(p)
    for ch in node: walk(ch, p)
walk(ont, [])
SPL = {
 'scenario-only dev': 'ES2003 ES2011 IS1008 TS3004 TS3006'.split(),
 'scenario-only test': 'ES2004 ES2014 IS1009 TS3003 TS3007'.split(),
 'full-corpus-asr dev': 'ES2011 IS1008 TS3004 IB4001 IB4002 IB4003 IB4004 IB4010 IB4011'.split(),
 'full-corpus-asr test': 'ES2004 IS1009 TS3003 EN2002'.split(),
}
rng = re.compile(r'#id\(([^)]+)\)(?:\.\.id\(([^)]+)\))?')
ROLE = set('''project manager|manager|marketing|marketing expert|marketing executive|industrial designer|designer|user interface|user interface designer|interface specialist|interface designer|ui designer|coach|coaches|secretary|admin|administrator|account manager|product manager|project leader|program manager|program ma manager|project supervisor|dude|boss|team|user interface specialist|marketing person|market researcher|industrial design|u_i_|u_i_ designer|i_d_|p_m_|pm|me|id|ui'''.split('|'))
FILLERS = set('um uh hmm mm mm-hmm uh-huh huh oh ah eh er erm'.split())
def load(meet, spk):
    f = os.path.join(root, 'words', f'{meet}.{spk}.words.xml')
    order, d = [], {}
    for w in ET.parse(f).getroot():
        wid = w.attrib.get(NS+'id'); order.append(wid)
        d[wid] = (w.tag, w.text or '', w.attrib.get('punc') == 'true', float(w.attrib.get('starttime', 'nan') or 'nan'), float(w.attrib.get('endtime', 'nan') or 'nan'))
    return order, d
out = {}
for split, sessions in SPL.items():
    segs = []  # (meet, spk, start, end, [wids])
    ne_in = []  # entity records
    rare3 = rare35 = rare3_in_ne = ntok = 0
    rare_examples = collections.Counter()
    meets = sorted({os.path.basename(f).split('.')[0] for f in glob.glob(os.path.join(root,'segments','*.segments.xml')) if os.path.basename(f)[:6] in sessions})
    meets_ne = set()
    for meet in meets:
        for sf in sorted(glob.glob(os.path.join(root, 'segments', f'{meet}.*.segments.xml'))):
            spk = os.path.basename(sf).split('.')[1]
            if not os.path.exists(os.path.join(root, 'words', f'{meet}.{spk}.words.xml')): continue
            order, d = load(meet, spk); pos = {w:i for i,w in enumerate(order)}
            wid2seg = {}
            for seg in ET.parse(sf).getroot().iter('segment'):
                st, et = float(seg.attrib['transcriber_start']), float(seg.attrib['transcriber_end'])
                wids = []
                for c in seg:
                    if c.tag != NS+'child': continue
                    m = rng.search(c.attrib['href']); a, b = m.group(1), m.group(2) or m.group(1)
                    if a in pos and b in pos: wids += order[pos[a]:pos[b]+1]
                words = [d[w][1] for w in wids if d[w][0]=='w' and not d[w][2]]
                if not words: continue
                si = len(segs); segs.append((meet, spk, st, et, wids, words))
                for w in wids: wid2seg[w] = si
            # NE
            nef = os.path.join(root, 'namedEntities', f'{meet}.{spk}.ne.xml')
            ne_wids = set()
            if os.path.exists(nef):
                meets_ne.add(meet)
                for ne in ET.parse(nef).getroot().iter('named-entity'):
                    tp = [c for c in ne if c.tag==NS+'pointer' and c.attrib.get('role')=='type']
                    tid = re.search(r'id\(([^)]+)\)', tp[0].attrib['href']).group(1) if tp else None
                    toks, ws = [], []
                    for c in ne:
                        if c.tag != NS+'child': continue
                        m = rng.search(c.attrib['href']); a, b = m.group(1), m.group(2) or m.group(1)
                        if a in pos and b in pos:
                            for w in order[pos[a]:pos[b]+1]:
                                if d[w][0]=='w' and not d[w][2]: toks.append(d[w][1]); ws.append(w)
                    if not toks: continue
                    ne_wids.update(ws)
                    seg_ids = {wid2seg.get(w) for w in ws}
                    typ = id2path.get(tid, str(tid))
                    txt = ' '.join(toks); low = txt.lower()
                    cat = None
                    if typ.startswith('ENAMEX/PERSON'):
                        is_role = low in ROLE or all(t.lower() in ROLE for t in toks) or not any(t[:1].isupper() for t in toks)
                        cat = 'PERSON-role' if is_role else 'PERSON-name'
                    elif typ.startswith('ENAMEX/ORGANIZATION'): cat = 'ORG'
                    elif typ.startswith('ENAMEX/LOCATION'): cat = 'LOC'
                    elif typ.startswith('ARTEFACT') or typ in ('MATERIALS','COLOUR','SHAPE'): cat = 'DOMAIN-TERM'
                    else: cat = 'NUM/TIME'
                    ne_in.append(dict(meet=meet, cat=cat, typ=typ, text=txt, nseg=len(seg_ids), seg=min(s for s in seg_ids if s is not None) if any(s is not None for s in seg_ids) else None, ntok=len(toks)))
            # rare words
            for w in order:
                tag, txt, punc, _, _ = d[w]
                if tag!='w' or punc: continue
                t = txt.lower().strip("'")
                if not t or t in FILLERS or '_' in t: continue
                ntok += 1
                z = zipf_frequency(t, 'en')
                if z < 3.0:
                    rare3 += 1; rare_examples[t] += 1
                    if w in ne_wids: rare3_in_ne += 1
                if z < 3.5: rare35 += 1
    durs = [s[3]-s[2] for s in segs]; nw = [len(s[5]) for s in segs]
    c = collections.Counter(e['cat'] for e in ne_in)
    segs_with = {cat: len({e['seg'] for e in ne_in if e['cat']==cat and e['seg'] is not None}) for cat in c}
    segs_target = len({e['seg'] for e in ne_in if e['cat'] in ('PERSON-name','ORG','LOC') and e['seg'] is not None})
    names = collections.Counter(e['text'] for e in ne_in if e['cat'] in ('PERSON-name','ORG','LOC'))
    durs_target = [segs[e['seg']][3]-segs[e['seg']][2] for e in ne_in if e['cat'] in ('PERSON-name','ORG','LOC') and e['seg'] is not None]
    print(f'\n===== {split} =====')
    print(f' meetings: {len(meets)}  (with NE annotation: {len(meets_ne)}; without: {sorted(set(meets)-meets_ne)})')
    print(f' segments: {len(segs)}, hours: {sum(durs)/3600:.2f}, median dur {statistics.median(durs):.2f}s, mean dur {statistics.mean(durs):.2f}s, median words {statistics.median(nw)}, segs>=5 words: {sum(1 for x in nw if x>=5)}')
    print(f' word tokens: {ntok}; rare (Zipf<3.0): {rare3} ({100*rare3/ntok:.2f}%), of which inside NE spans: {rare3_in_ne}; Zipf<3.5: {rare35}')
    print(' NE mentions by category:', dict(c))
    print(' segments containing category:', segs_with, '| segs with PERSON-name/ORG/LOC:', segs_target)
    print(' median duration of segments with target NE: %.2fs' % (statistics.median(durs_target) if durs_target else float('nan')))
    print(' entities spanning >1 segment:', sum(1 for e in ne_in if e['nseg']>1))
    print(' top PERSON-name/ORG/LOC strings:', names.most_common(30))
    print(' top PERSON-role strings:', collections.Counter(e['text'].lower() for e in ne_in if e['cat']=='PERSON-role').most_common(12))
    print(' top rare words (Zipf<3):', rare_examples.most_common(30))

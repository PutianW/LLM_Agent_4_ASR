import sys, re, os, glob, collections, json
import xml.etree.ElementTree as ET
root = sys.argv[1]
NS = '{http://nite.sourceforge.net/}'
# --- ontology: id -> full path name
ont = ET.parse(os.path.join(root, 'ontologies', 'ne-types.xml')).getroot()
id2path = {}
def walk(node, path):
    nid = node.attrib.get(NS+'id'); name = node.attrib.get('name')
    p = path + [name] if name and name != 'ne-root' else path
    if nid: id2path[nid] = '/'.join(p)
    for ch in node: walk(ch, p)
walk(ont, [])
# --- partitions (copied from lhotse ami.py, sessions only)
P = {
 'scen_train': 'ES2002 ES2005 ES2006 ES2007 ES2008 ES2009 ES2010 ES2012 ES2013 ES2015 ES2016 IS1000 IS1001 IS1002 IS1003 IS1004 IS1005 IS1006 IS1007 TS3005 TS3008 TS3009 TS3010 TS3011 TS3012'.split(),
 'scen_dev': 'ES2003 ES2011 IS1008 TS3004 TS3006'.split(),
 'scen_test': 'ES2004 ES2014 IS1009 TS3003 TS3007'.split(),
 'asr_dev': 'ES2011 IS1008 TS3004 IB4001 IB4002 IB4003 IB4004 IB4010 IB4011'.split(),
 'asr_test': 'ES2004 IS1009 TS3003 EN2002'.split(),
}
def session(m):
    return m[:6]
# --- words cache
wcache = {}
def load_words(meet, spk):
    key = (meet, spk)
    if key in wcache: return wcache[key]
    f = os.path.join(root, 'words', f'{meet}.{spk}.words.xml')
    d = {}; order = []
    if os.path.exists(f):
        for w in ET.parse(f).getroot():
            wid = w.attrib.get(NS+'id')
            order.append(wid)
            d[wid] = (w.tag, w.text, w.attrib.get('starttime'), w.attrib.get('endtime'))
    wcache[key] = (d, order)
    return wcache[key]
rng = re.compile(r'#id\(([^)]+)\)(?:\.\.id\(([^)]+)\))?')
rows = []
for f in sorted(glob.glob(os.path.join(root, 'namedEntities', '*.ne.xml'))):
    meet, spk = os.path.basename(f).split('.')[:2]
    d, order = load_words(meet, spk)
    pos = {wid: i for i, wid in enumerate(order)}
    for ne in ET.parse(f).getroot().iter('named-entity'):
        tptr = [c for c in ne if c.tag == NS+'pointer' and c.attrib.get('role') == 'type']
        tid = re.search(r'id\(([^)]+)\)', tptr[0].attrib['href']).group(1) if tptr else None
        ch = [c for c in ne if c.tag == NS+'child']
        toks = []
        for c in ch:
            m = rng.search(c.attrib['href'])
            a, b = m.group(1), m.group(2) or m.group(1)
            if a in pos and b in pos:
                for wid in order[pos[a]:pos[b]+1]:
                    tag, txt, st, et = d[wid]
                    if tag == 'w' and txt: toks.append(txt)
        rows.append(dict(meet=meet, spk=spk, type=id2path.get(tid, tid), text=' '.join(toks)))
print('total NE annotations:', len(rows))
meets_with_ne = sorted({r['meet'] for r in rows})
def top(t): return t.split('/')[0] if t else t
def lvl2(t):
    parts = t.split('/') if t else ['?']
    return '/'.join(parts[:2])
for name, sess in P.items():
    ms = [r for r in rows if session(r['meet']) in sess]
    annotated_meetings = sorted({r['meet'] for r in ms})
    c = collections.Counter(lvl2(r['type']) for r in ms)
    print(f'\n== {name}: sessions={sess}\n   meetings w/ NE ann: {len(annotated_meetings)} -> {annotated_meetings}')
    print('   counts:', dict(sorted(c.items(), key=lambda x:-x[1])))
# overall type distribution
c = collections.Counter(r['type'] for r in rows)
print('\n== overall fine-grained types:'); [print(f'   {k}: {v}') for k, v in c.most_common()]
# examples for target types
for T in ['ENAMEX/PERSON/OTHER','ENAMEX/ORGANIZATION','ENAMEX/LOCATION','ENAMEX/PERSON/PARTICIPANT/PROJECT_MANAGER','ENAMEX/PERSON/EXPERIMENTER','ARTEFACT/CONSTRUCTED','MATERIALS']:
    ex = collections.Counter(r['text'].lower() for r in rows if r['type'] == T)
    print(f'\n== top strings for {T} (n={sum(ex.values())}, unique={len(ex)}):')
    print('   ', ex.most_common(40))
json.dump(rows, open(sys.argv[2], 'w'))

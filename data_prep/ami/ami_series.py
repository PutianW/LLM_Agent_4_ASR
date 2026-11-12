import json, collections, sys
rows = json.load(open(sys.argv[1]))
ROLE = set('project manager|manager|marketing|marketing expert|industrial designer|designer|user interface|user interface designer|interface specialist|interface designer|coach|coaches|secretary|admin|administrator|account manager|product manager|project leader|program manager|project supervisor|dude|marketing manager|marketing team|marketing person|i_d_|u_i_'.split('|'))
dev = 'ES2011 IS1008 TS3004 IB4001 IB4002 IB4003 IB4004 IB4010 IB4011'.split()
ev = 'ES2004 IS1009 TS3003 EN2002'.split()
def cat(r):
    t = r['type'] or ''
    low = r['text'].lower()
    if t.startswith('ENAMEX/PERSON'):
        if low in ROLE: return None
        sub = 'PARTICIPANT' if '/PARTICIPANT' in t else ('EXPERIMENTER' if 'EXPERIMENTER' in t else 'OTHER')
        return 'PER-' + sub
    if t.startswith('ENAMEX/ORGANIZATION'): return 'ORG'
    if t.startswith('ENAMEX/LOCATION'): return 'LOC'
    return None
per_series = collections.defaultdict(collections.Counter)
for r in rows:
    s = r['meet'][:6]
    if s in dev or s in ev:
        c = cat(r)
        if c: per_series[('dev' if s in dev else 'eval') + ':' + s][c] += 1
tot = collections.Counter()
for k in sorted(per_series):
    v = per_series[k]; tot.update(v)
    print(f'{k:12s} total={sum(v.values()):4d}  {dict(v)}')
print('TOTAL dev+eval:', sum(tot.values()), dict(tot))

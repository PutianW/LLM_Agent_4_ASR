"""Reference implementation (stdlib only): fix/break/neutral edit regions, utterance-level
made-worse, entity 2x2 + McNemar, B-WER/U-WER, hallucinated entities, bootstrap helpers."""
import math, random
from collections import Counter

def lev_align(a, b):
    """Min-edit alignment a->b. ops: ('C'|'S', i, j), ('D', i, None) a[i] unmatched, ('I', None, j) b[j] unmatched.
    Deterministic tie-break on backtrace: diagonal > D > I."""
    n, m = len(a), len(b)
    d = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1): d[i][0] = i
    for j in range(m + 1): d[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            d[i][j] = min(d[i-1][j-1] + (a[i-1] != b[j-1]), d[i-1][j] + 1, d[i][j-1] + 1)
    ops, i, j = [], n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0 and d[i][j] == d[i-1][j-1] + (a[i-1] != b[j-1]):
            ops.append(('C' if a[i-1] == b[j-1] else 'S', i-1, j-1)); i -= 1; j -= 1
        elif i > 0 and d[i][j] == d[i-1][j] + 1:
            ops.append(('D', i-1, None)); i -= 1
        else:
            ops.append(('I', None, j-1)); j -= 1
    return ops[::-1], d[n][m]

def project(h0, x):
    """Project x onto the 2n+1 slots of h0 (even slot 2k = gap before h0[k]; odd slot 2k+1 = h0[k])."""
    ops, cost = lev_align(h0, x)
    slots, k = [[] for _ in range(2 * len(h0) + 1)], 0
    for op, i, j in ops:
        if op in ('C', 'S'): slots[2*i+1].append(x[j]); k = i + 1
        elif op == 'D': k = i + 1
        else: slots[2*k].append(x[j])
    return slots, cost

def classify_edits(h0, h1, r, pad=0):
    L = 2 * len(h0) + 1
    S0 = [[h0[s // 2]] if s % 2 else [] for s in range(L)]
    S1, _ = project(h0, h1)
    SR, err0 = project(h0, r)
    edited = [S1[s] != S0[s] for s in range(L)]
    inrun = edited[:]                                   # bridge empty unedited gaps between edited tokens
    for q in range(2, L - 2, 2):
        if not edited[q] and edited[q-1] and edited[q+1]: inrun[q] = True
    runs, s = [], 0
    while s < L:
        if not inrun[s]: s += 1; continue
        t = s
        while t + 1 < L and inrun[t+1]: t += 1
        lo, hi = s, t
        if lo % 2 == 1 and SR[lo-1]: lo -= 1          # attach adjacent gap holding ref tokens
        if hi % 2 == 1 and SR[hi+1]: hi += 1
        lo, hi = max(0, lo - 2 * pad), min(L - 1, hi + 2 * pad)   # optional unchanged context
        runs.append([lo, hi]); s = t + 1
    merged = []
    for lo, hi in runs:
        if merged and lo <= merged[-1][1]: merged[-1][1] = max(merged[-1][1], hi)
        else: merged.append([lo, hi])
    covered, regions = [False] * L, []
    for lo, hi in merged:
        cat = lambda S: [w for q in range(lo, hi + 1) for w in S[q]]
        h0R, h1R, rR = cat(S0), cat(S1), cat(SR)
        o0, e0 = lev_align(h0R, rR); o1, e1 = lev_align(h1R, rR)
        m0 = {j for op, i, j in o0 if op == 'C'}; m1 = {j for op, i, j in o1 if op == 'C'}
        dlt = e0 - e1
        regions.append(dict(h0=' '.join(h0R), h1=' '.join(h1R), ref=' '.join(rR), e0=e0, e1=e1, delta=dlt,
                            label='fix' if dlt > 0 else 'break' if dlt < 0 else 'neutral', mixed=(len(m1 - m0) > 0 and len(m0 - m1) > 0),
                            fixed_tok=len(m1 - m0), broken_tok=len(m0 - m1)))
        for q in range(lo, hi + 1): covered[q] = True
    out_err = sum(lev_align(S0[q], SR[q])[1] for q in range(L) if not covered[q])
    err1 = lev_align(h1, r)[1]
    assert out_err + sum(x['e0'] for x in regions) == err0          # exact decomposition for h0
    assert err1 <= out_err + sum(x['e1'] for x in regions)          # upper bound for h1
    return dict(regions=regions, err0=err0, err1=err1, n_ref=len(r),
                residual=(err0 - err1) - sum(x['delta'] for x in regions),
                utt=('worse' if err1 > err0 else 'better' if err1 < err0 else ('same-touched' if h1 != h0 else 'untouched')))

def ref_view(h, r):
    ops, cost = lev_align(r, h)            # r as source: 'D' = deleted ref word, 'I' = inserted hyp word
    status, ins_before, k = [None] * len(r), Counter(), 0
    for op, i, j in ops:
        if op == 'I': ins_before[k] += 1
        else: status[i] = op; k = i + 1
    return status, ins_before, ops

def entity_correct(h, r, spans):
    st, ins, _ = ref_view(h, r)
    return [all(st[t] == 'C' for t in range(s, e)) and all(ins[t] == 0 for t in range(s + 1, e)) for s, e in spans]

def bu_wer(h, r, blist):   # Le et al. 2021 definition
    _, _, ops = ref_view(h, r)
    nB = sum(w in blist for w in r); eB = eU = 0
    for op, i, j in ops:
        if op in ('S', 'D'): (eB := eB + 1) if r[i] in blist else (eU := eU + 1)
        elif op == 'I': (eB := eB + 1) if h[j] in blist else (eU := eU + 1)
    return eB / max(nB, 1), eU / max(len(r) - nB, 1)

def occ(seq, phrase):
    n = len(phrase); return sum(seq[i:i+n] == phrase for i in range(len(seq) - n + 1))

def halluc_entities(h0, h1, r, catalog):
    out = sum(occ(h1, c) for c in catalog)
    hall = sum(max(0, occ(h1, c) - occ(r, c)) for c in catalog)
    intro = sum(max(0, occ(h1, c) - max(occ(h0, c), occ(r, c))) for c in catalog)
    return dict(entity_outputs=out, hallucinated=hall, introduced_by_corrector=intro)

def mcnemar_exact(b, c):
    D = b + c
    if D == 0: return 1.0
    return min(1.0, 2 * sum(math.comb(D, i) for i in range(min(b, c) + 1)) / 2 ** D)

def wilson(k, n, z=1.96):
    p = k / n; den = 1 + z*z/n; c = (p + z*z/(2*n)) / den; hw = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / den
    return c - hw, c + hw

def paired_bootstrap(units, B=10000, seed=0):
    """units: per resampling unit (utterance OR speaker/meeting) tuples (err_A, err_B, n_ref).
    Returns 95% percentile CI of WER_B - WER_A (ratio of sums) and P(A better) a la Bisani & Ney 'POI'."""
    rng, K, ds = random.Random(seed), len(units), []
    for _ in range(B):
        smp = [units[rng.randrange(K)] for _ in range(K)]
        ds.append((sum(u[1] for u in smp) - sum(u[0] for u in smp)) / sum(u[2] for u in smp))
    ds.sort(); return ds[int(.025 * B)], ds[int(.975 * B) - 1], sum(d > 0 for d in ds) / B

if __name__ == '__main__':
    T = lambda s: s.split()
    ex = [("normalisation break", "the bid is valued at sixty six point six million", "the bid is valued at sixty six point six million", "the bid is valued at $66.6 million"),
          ("entity fixes", "we deployed kubernetes at acme corp", "we deployed cooper netties at acne corp", "we deployed kubernetes at acme corp"),
          ("wrong->wrong", "ask doctor nguyen today", "ask doctor when today", "ask doctor win today"),
          ("fix+break same utt", "call jan kowalski tomorrow", "call yan kowalski tomorrow", "call jan kowalsky tomorrow"),
          ("inserted entity", "thanks everyone", "thanks everyone", "thanks everyone at nvidia"),
          ("deletion repaired", "jan kowalski said", "kowalsky said", "jan kowalski said")]
    for name, r, h0, h1 in ex:
        o = classify_edits(T(h0), T(h1), T(r))
        print(f"[{name}] err0={o['err0']} err1={o['err1']} utt={o['utt']} residual={o['residual']}")
        for g in o['regions']: print('    ', g)
    r, h0, h1 = T("call jan kowalski tomorrow"), T("call yan kowalski tomorrow"), T("call jan kowalsky tomorrow")
    print('entity [jan kowalski] correct h0/h1:', entity_correct(h0, r, [(1, 3)]), entity_correct(h1, r, [(1, 3)]))
    print('B/U-WER h1 (blist={kowalski,jan}):', bu_wer(h1, r, {'kowalski', 'jan'}))
    print('halluc:', halluc_entities(T("thanks everyone"), T("thanks everyone at nvidia"), T("thanks everyone"), [["nvidia"], ["acme", "corp"]]))
    print('McNemar exact b=15,c=5:', round(mcnemar_exact(15, 5), 4), ' b=14,c=6:', round(mcnemar_exact(14, 6), 4))

def tables():
    print('\n(a) Wilson 95% half-width (points) for entity accuracy p, n mentions')
    for n in (100, 200, 500, 1000):
        print('  n=%4d ' % n + '  '.join('p=%.1f: +-%.1f' % (p, 50 * (lambda lo, hi: hi - lo)(*wilson(round(p * n), n))) for p in (0.5, 0.7, 0.9)))
    print('(b) paired diff (McNemar) normal-approx 95% half-width, d = discordant fraction')
    for n in (100, 200, 500, 1000):
        print('  n=%4d ' % n + '  '.join('d=%.2f: +-%.1f' % (d, 196 * math.sqrt(d / n)) for d in (0.05, 0.10, 0.20)))
    print('(c) exact McNemar: min net gain (b-c)/n in points for p<0.05, D=d*n discordant')
    for n in (100, 200, 500, 1000):
        row = []
        for d in (0.05, 0.10, 0.20):
            D = round(d * n); best = None
            for b in range(D + 1):
                if mcnemar_exact(b, D - b) < 0.05 and b > D - b: best = b - (D - b); break
            row.append('d=%.2f(D=%d): %s' % (d, D, ('%.1f' % (100 * best / n)) if best else 'n/a'))
        print('  n=%4d ' % n + '  '.join(row))

def sim(K=16, m=30, reps=300, B=1000, seed=1):
    rng = random.Random(seed)
    def dataset():
        cl = []
        for _ in range(K):
            p0 = rng.betavariate(7, 3); f = rng.betavariate(3, 7); bk = rng.betavariate(0.6, 19.4)
            fx = br = 0
            for _ in range(m):
                if rng.random() < p0: br += rng.random() < bk
                else: fx += rng.random() < f
            cl.append((fx, br, m))
        return cl
    def boot(cl, cluster):
        if cluster:
            return [ (lambda smp: (sum(c[0] for c in smp) - sum(c[1] for c in smp)) / sum(c[2] for c in smp))([cl[rng.randrange(K)] for _ in range(K)]) for _ in range(B)]
        n = sum(c[2] for c in cl); fx = sum(c[0] for c in cl); br = sum(c[1] for c in cl)
        pop = [1] * fx + [-1] * br + [0] * (n - fx - br)
        return [sum(rng.choices(pop, k=n)) / n for _ in range(B)]
    ests = []; wi = []; wc = []
    for r_ in range(reps):
        cl = dataset(); ests.append((sum(c[0] for c in cl) - sum(c[1] for c in cl)) / (K * m))
        if r_ < 15:
            for cluster, acc in ((False, wi), (True, wc)):
                v = sorted(boot(cl, cluster)); acc.append(100 * (v[int(.975 * B) - 1] - v[int(.025 * B)]) / 2)
    mu = sum(ests) / reps; sd = math.sqrt(sum((e - mu) ** 2 for e in ests) / (reps - 1))
    print('(d) sim K=%d meetings x m=%d mentions: true 95%% half-width ~ +-%.1f pts; iid-bootstrap +-%.1f; cluster-bootstrap +-%.1f' % (K, m, 196 * sd, sum(wi) / len(wi), sum(wc) / len(wc)))

import sys as _s
if len(_s.argv) > 1 and _s.argv[1] == '--tables':
    tables(); sim(16, 30); sim(44, 12)

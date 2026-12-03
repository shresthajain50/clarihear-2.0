#!/usr/bin/env python3
"""Compare app thresholds with clinical audiogram. Usage: compare_clinical.py data.csv"""
import csv, sys, math, collections
rows=list(csv.DictReader(open(sys.argv[1])))
def f(x):
    try: return float(x)
    except: return None
P=[(r['id'],r['ear'],int(r['freq_hz']),f(r['clinical_db_hl']),f(r['app_db_hl']),f(r.get('app_retest_db_hl'))) for r in rows]
P=[p for p in P if p[3] is not None and p[4] is not None]
n=len(P); assert n, 'no data'
d=[p[4]-p[3] for p in P]
mean=sum(d)/n; sd=math.sqrt(sum((x-mean)**2 for x in d)/max(1,n-1))
mae=sum(abs(x) for x in d)/n
w5=100*sum(abs(x)<=5 for x in d)/n; w10=100*sum(abs(x)<=10 for x in d)/n
print(f'n={n}  MAE={mae:.1f} dB  bias={mean:+.1f} dB  SD={sd:.1f}')
print(f'within ±5 dB: {w5:.0f}%   within ±10 dB: {w10:.0f}%')
print(f'Bland-Altman 95% limits: {mean-1.96*sd:+.1f} to {mean+1.96*sd:+.1f} dB')
print('per frequency (MAE, bias):')
for fr in sorted({p[2] for p in P}):
    x=[p[4]-p[3] for p in P if p[2]==fr]
    print(f'  {fr:5d} Hz  n={len(x):3d}  MAE={sum(map(abs,x))/len(x):.1f}  bias={sum(x)/len(x):+.1f}')
tr=[abs(p[5]-p[4]) for p in P if p[5] is not None]
tr_ok=None
if tr:
    tr_ok=100*sum(x<=5 for x in tr)/len(tr)
    print(f'test-retest: MAE {sum(tr)/len(tr):.1f} dB, within ±5 dB {tr_ok:.0f}%')
def grade(p): return 0 if p<20 else 1 if p<35 else 2 if p<50 else 3 if p<65 else 4 if p<80 else 5 if p<95 else 6
g=collections.defaultdict(dict)
for i,e,fr,c,a,_ in P: g[(i,e)][fr]=(c,a)
pairs=[]
for k,v in g.items():
    if all(x in v for x in (500,1000,2000,4000)):
        pairs.append((grade(sum(v[x][0] for x in (500,1000,2000,4000))/4),grade(sum(v[x][1] for x in (500,1000,2000,4000))/4)))
kap=None
if pairs:
    m=len(pairs); agree=sum(a==b for a,b in pairs)/m
    ca=collections.Counter(a for a,_ in pairs); cb=collections.Counter(b for _,b in pairs)
    pe=sum(ca[k]*cb[k] for k in ca)/m**2
    kap=(agree-pe)/(1-pe) if pe<1 else 1.0
    print(f'PTA4 WHO-grade agreement: {100*agree:.0f}% (ears={m}), kappa={kap:.2f}')
    if m<20: print('  (fewer than 20 ears: treat as anecdotal)')
ok=[mae<=7, w10>=80, abs(mean)<=5, (pairs and agree>=.8 and kap>=.6), (tr_ok is None or tr_ok>=80)]
print('\nVERDICT:', 'meets pre-set pilot criteria (screening aid only; not diagnostic)' if all(ok) else 'does NOT meet pre-set criteria; do not claim clinical accuracy')
if n<100: print(f'Note: n={n} data points gives wide uncertainty.')

"""Virtual patient profiles. Frequencies = app-supported bands (250,500,1k,2k,4k,8k).
125/3000/6000 Hz are NOT supported by the app and are not simulated."""
import json, numpy as np, pandas as pd, sys
FREQS=[250,500,1000,2000,4000,8000]
rng=np.random.default_rng(20241203)
def r5(x): return [int(np.clip(5*round(v/5),-10,120)) for v in x]
def ear(pattern,sev,rng):
    f=np.arange(6)
    if pattern=='flat': base=np.full(6,sev)
    elif pattern=='sloping': base=sev*np.array([.4,.5,.7,.9,1.1,1.2])
    elif pattern=='high_freq': base=sev*np.array([.05,.1,.3,.8,1.2,1.3])
    elif pattern=='low_freq': base=sev*np.array([1.3,1.1,.7,.3,.1,.05])
    elif pattern=='mid_freq': base=sev*np.array([.1,.6,1.2,1.2,.6,.1])
    elif pattern=='noise_notch': base=np.array([5,5,8,15,sev,sev*.5]) 
    elif pattern=='normal': base=np.full(6,5.)
    else: base=np.full(6,sev)
    return r5(base+rng.normal(0,4,6))
pats=['flat','sloping','high_freq','low_freq','mid_freq','noise_notch']
sevs={'mild':(25,35),'moderate':(40,50),'mod_severe':(55,65),'severe':(70,80),'profound':(85,105)}
P=[]
def add(cat,l,r,src='synthetic'): P.append(dict(id=f'{src[:3]}{len(P):05d}',source=src,category=cat,left=l,right=r))
for i in range(120): add('normal',ear('normal',5,rng),ear('normal',5,rng))
for s,(a,b) in sevs.items():
    for pt in pats:
        for i in range(24 if s!='profound' else 12):
            lv=rng.uniform(a,b); add(f'{s}/{pt}',ear(pt,lv,rng),ear(pt,lv+rng.normal(0,4),rng))
for i in range(80):  # unilateral
    lv=rng.uniform(30,90); l,r=ear(rng.choice(pats),lv,rng),ear('normal',5,rng)
    add('unilateral',l,r) if i%2 else add('unilateral',r,l)
for i in range(80):  # asymmetric
    lv=rng.uniform(25,60); pt=rng.choice(pats); add('asymmetric',ear(pt,lv,rng),ear(pt,lv+rng.uniform(15,30),rng))
for i in range(60):  # mixed (random per-frequency)
    add('mixed',r5(rng.uniform(0,75,6)),r5(rng.uniform(0,75,6)))
for i in range(60):  # beyond supported range (>~75-80 dB HL at some freq)
    l=ear('sloping',rng.uniform(80,95),rng); l=[max(v,95) if k>=3 else v for k,v in enumerate(l)]
    add('out_of_range',l,ear('sloping',rng.uniform(80,100),rng))
n_syn=len(P)
# ---- NHANES 2017-2018 (AUX_J), CDC. Codes: 666 = no response, 888 = could not obtain, . = missing
d=pd.read_sas('data/AUX_J.xpt',encoding='latin1')
cols={'R':['AUXU500R','AUXU1K1R','AUXU2KR','AUXU4KR','AUXU8KR'],'L':['AUXU500L','AUXU1K1L','AUXU2KL','AUXU4KL','AUXU8KL']}
kept=0;drop=0
for _,row in d.iterrows():
    e={}
    for s in 'RL':
        v=[row[c] for c in cols[s]]
        if any(pd.isna(x) or x==888 for x in v): e[s]=None; continue
        v=[110 if x==666 else int(round(x)) for x in v]   # no response -> 110 (beyond range, flagged)
        e[s]=v
    for s in 'RL':
        if e[s] is None: drop+=1; continue
        v=e[s]; six=[v[0]]+v  # 250 Hz not measured by NHANES: imputed = 500 Hz, EXCLUDED from metrics
        other=e['L' if s=='R' else 'R']
        P.append(dict(id=f'nh{int(row.SEQN)}{s}',source='nhanes',category='real',left=six,right=six,mask250=True,ear_only=s))
        kept+=1
json.dump(P,open('data/profiles.json','w'))
print('synthetic',n_syn,'nhanes ears',kept,'dropped(invalid)',drop)

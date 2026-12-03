import json,sys,pandas as pd
NH,OUT=sys.argv[1],sys.argv[2]
P=[]
n_syn=0
# ---- NHANES 2017-2018 (AUX_J), CDC. Codes: 666 = no response, 888 = could not obtain, . = missing
d=pd.read_sas('data/'+NH+'.xpt',encoding='latin1')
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
json.dump(P,open(OUT,'w'))
print('synthetic',n_syn,'nhanes ears',kept,'dropped(invalid)',drop)

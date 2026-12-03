"""Compare app-measured thresholds with real NHANES audiograms. usage: real_compare.py <suffix: I|J> <tag>"""
import json,sys,numpy as np,pandas as pd
S,tag=sys.argv[1],sys.argv[2]
FR=[250,500,1000,2000,4000,8000]; MAXHL=[75,80,80,80,80,80]
P={p['id']:p for p in json.load(open(f'data/profiles_{S}.json'))}
rows=[]
for r in json.load(open(f'results/real_{S}.{tag}.json')):
    p=P[r['id']]; side=p['ear_only']; name='left' if side=='L' else 'right'
    e=r['left']  # profiles store same audiogram in both slots; test run on both, use left
    for fi in range(1,6):
        t=p['left'][fi]
        rows.append(dict(id=r['id'],ear=side,freq=FR[fi],real_db_hl=t,app_db_hl=e['est'][fi],no_resp_flag=e['nr'][fi],oor=t>MAXHL[fi]))
d=pd.DataFrame(rows); d['err']=d.app_db_hl-d.real_db_hl
d.to_csv(f'results/real_record_{S}_{tag}.csv',index=False)
x=d[~d.oor].err; a=x.abs()
g=lambda v:0 if v<20 else 1 if v<35 else 2 if v<50 else 3 if v<65 else 4 if v<80 else 5 if v<95 else 6
pt=d.pivot_table(index='id',columns='freq',values=['real_db_hl','app_db_hl'])
pr=pt['real_db_hl'][[500,1000,2000,4000]].mean(1); pa=pt['app_db_hl'][[500,1000,2000,4000]].mean(1)
gr=pr.map(g);ga=pa.map(g)
print(f'{S}/{tag}: ears={d.id.nunique()} n={len(x)} MAE={a.mean():.2f} bias={x.mean():+.2f} SD={x.std():.2f} w5={100*(a<=5).mean():.1f}% w10={100*(a<=10).mean():.1f}% | PTA4 err MAE={abs(pa-pr).mean():.2f} bias={(pa-pr).mean():+.2f} WHOgrade exact={100*(gr==ga).mean():.1f}% ±1={100*(abs(gr-ga)<=1).mean():.1f}%')
print(' by real band: '+' '.join(f'{lo}-{hi}:{d[(~d.oor)&(d.real_db_hl>=lo)&(d.real_db_hl<hi)].err.mean():+.1f}' for lo,hi in [(-20,10),(10,25),(25,40),(40,60),(60,100)]))

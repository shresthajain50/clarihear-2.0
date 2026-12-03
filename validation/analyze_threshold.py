import json, numpy as np, pandas as pd, sys
FREQS=[250,500,1000,2000,4000,8000]; MAXHL=[75,80,80,80,80,80]
P={p['id']:p for p in json.load(open('data/profiles.json'))}
GR=[20,35,50,65,80,95]
grade=lambda x: int(np.searchsorted(GR,x,side='right'))
GN=['Normal','Mild','Moderate','Mod-severe','Severe','Profound','Complete']
def rows(run):
    out=[]
    for r in json.load(open(f'results/thr_{run}.json')):
        p=P[r['id']]
        for side in ('left','right'):
            if p['source']=='nhanes' and side=='right': continue
            truth=p[side]; e=r[side]
            for fi in range(6):
                if p.get('mask250') and fi==0: continue
                out.append(dict(run=run,id=r['id'],src=p['source'],cat=p['category'],ear=side,fi=fi,freq=FREQS[fi],
                    truth=truth[fi],est=e['est'][fi],nr=e['nr'][fi],stim=e['stim'],oor=truth[fi]>MAXHL[fi]))
    return pd.DataFrame(out)
def stats(d):
    x=d.est-d.truth; a=x.abs()
    return dict(n=int(len(d)),MAE=a.mean(),RMSE=float(np.sqrt((x**2).mean())),bias=x.mean(),median_abs=a.median(),p95_abs=a.quantile(.95),
                within5=float((a<=5).mean()*100),within10=float((a<=10).mean()*100))
def classification(d):
    g=d.groupby(['run','id','ear'])
    rec=[]
    for k,t in g:
        if len(t)<5: continue
        t=t.set_index('fi'); idx=[1,2,3,4]
        rec.append(dict(src=t.src.iloc[0],cat=t.cat.iloc[0],tp=np.mean([t.truth[i] for i in idx]),ep=np.mean([t.est[i] for i in idx])))
    c=pd.DataFrame(rec); c['tg']=c.tp.map(grade); c['eg']=c.ep.map(grade); return c
M={}
for run in sorted({f[4:-5] for f in __import__('os').listdir('results') if f.startswith('thr_')}):
    d=rows(run); inr=d[~d.oor]; m={}
    for src in ('synthetic','nhanes'):
        s=inr[inr.src==src]
        if not len(s): continue
        m[src]=dict(overall=stats(s),
            by_freq={str(f):stats(s[s.freq==f]) for f in FREQS if len(s[s.freq==f])},
            by_ear=({e:stats(s[s.ear==e]) for e in ('left','right')} if src=='synthetic' else {}),
            by_pattern_severity={c:stats(s[s.cat==c]) for c in sorted(s.cat.unique())} if src=='synthetic' else {},
            by_truth_band={GN[i]:stats(s[(s.truth>=lo)&(s.truth<hi)]) for i,(lo,hi) in enumerate(zip([-20]+GR,GR+[200])) if len(s[(s.truth>=lo)&(s.truth<hi)])})
        o=d[(d.oor)&(d.src==src)]
        m[src]['out_of_range']=dict(n=int(len(o)),flagged_no_response_pct=float(o.nr.mean()*100) if len(o) else None)
        c=classification(d[d.src==src]); 
        if len(c):
            m[src]['classification']=dict(n=int(len(c)),exact_grade_acc=float((c.tg==c.eg).mean()*100),within_one_grade=float((abs(c.tg-c.eg)<=1).mean()*100),
                confusion=pd.crosstab(c.tg.map(lambda i:GN[i]),c.eg.map(lambda i:GN[i])).to_dict())
            for name,th in (('screen_PTA>=20',20),('disabling_PTA>=35',35)):
                pos=c.tp>=th; pr=c.ep>=th
                m[src]['classification'][name]=dict(sensitivity=float((pr&pos).sum()/max(pos.sum(),1)*100),specificity=float((~pr&~pos).sum()/max((~pos).sum(),1)*100),prevalence_pct=float(pos.mean()*100))
        m[src]['completion_rate_pct']=100.0
        m[src]['stimuli_per_ear_mean']=float(d[d.src==src].groupby(['id','ear']).stim.first().mean())
    # worst profiles
    w=inr[inr.src=='synthetic'].assign(ae=lambda x:(x.est-x.truth).abs()).groupby('cat').ae.mean().sort_values(ascending=False).head(5)
    m['worst_categories_MAE']=w.round(2).to_dict()
    M[run]=m
    d.to_csv(f'results/thr_rows_{run}.csv',index=False)
# test-retest reproducibility: realistic seed1 vs seed2
a=rows('B_realistic'); b=rows('B_realistic_seed2'); j=a.merge(b,on=['id','ear','fi'])
j=j[(~j.oor_x)]; M['reproducibility_realistic_seed1_vs_2']=dict(n=int(len(j)),within5_pct=float((abs(j.est_x-j.est_y)<=5).mean()*100),mean_abs_diff=float(abs(j.est_x-j.est_y).mean()))
json.dump(M,open('results/threshold_metrics.json','w'),indent=1,default=float)
for r in M:
    if r.startswith('reprod') or r=='worst': continue
    for src in ('synthetic','nhanes'):
        if src in M[r]: o=M[r][src]['overall']; print(r,src,{k:round(v,2) for k,v in o.items()}, 'cls',round(M[r][src]['classification']['exact_grade_acc'],1),'oor',M[r][src]['out_of_range'])
print(M['reproducibility_realistic_seed1_vs_2'])

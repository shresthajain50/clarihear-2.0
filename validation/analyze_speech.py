import json,numpy as np,pandas as pd
d=pd.DataFrame(json.load(open('results/speech_rows.json')))
rng=np.random.default_rng(3)
def boot(x,n=2000):
    x=np.asarray(x); m=[x[rng.integers(0,len(x),len(x))].mean() for _ in range(n)]; return float(x.mean()),float(np.percentile(m,2.5)),float(np.percentile(m,97.5))
d['sev']=pd.cut(d.pta4,[-99,34.99,49.99,64.99,200],labels=['mild(<35)','moderate(35-50)','mod-severe(50-65)','severe+(>=65)'])
d['scen']=d.pid+d.noise+d.snr.astype(str)
piv={m:d.pivot_table(index=['pid','noise','snr'],columns='cond',values=m) for m in('haspi','hasqi')}
S={'n_scenarios':int(len(piv['haspi'])),'n_patients':int(d.pid.nunique()),'conditions':sorted(d.cond.unique())}
S['means']={m:{c:boot(piv[m][c]) for c in piv[m].columns} for m in piv}
S['paired_diff_vs']={}
for base in ('A_unassisted','B_uniform_halfgain','D_reference_NALR','C_app_baseline'):
    for c in ('C_app_baseline','C_app_fixed'):
        if c==base: continue
        S['paired_diff_vs'][f'{c} - {base}']={m:boot(piv[m][c]-piv[m][base]) for m in piv}
S['by_snr']={m:{str(s):{c:float(g[c].mean()) for c in g.columns} for s,g in piv[m].reset_index().groupby('snr')[list(piv[m].columns)]} for m in piv}
S['by_severity']={}
sev=d.drop_duplicates(['pid','noise','snr']).set_index(['pid','noise','snr']).sev
for m in piv: S['by_severity'][m]={str(k):{c:float(v[c].mean()) for c in piv[m].columns} for k,v in piv[m].join(sev).groupby('sev',observed=True)}
S['by_noise']={m:{k:{c:float(v[c].mean()) for c in piv[m].columns} for k,v in piv[m].reset_index().groupby('noise')} for m in piv}
lv=d.pivot_table(index=['pid','noise','snr'],columns='cond',values='out_level_db'); S['output_level_db_mean']={c:float(lv[c].mean()) for c in lv.columns}
S['clipping_pct_mean']={c:float(g.clip_pct.mean()) for c,g in d.groupby('cond')}
# loudness vs intelligibility: does app gain in HASPI persist when level matched to unassisted? report corr
S['corr_haspi_gain_vs_level_gain']=float(np.corrcoef((piv['haspi']['C_app_fixed']-piv['haspi']['A_unassisted']),(lv['C_app_fixed']-lv['A_unassisted']))[0,1])
json.dump(S,open('results/speech_metrics.json','w'),indent=1,default=float)
for m in piv: print(m,{c:round(v[0],3) for c,v in S['means'][m].items()})

import json,sys,numpy as np
from scipy.signal import freqz
from clarity.enhancer.nalr import NALR
from clarity.utils.audiogram import Audiogram
FREQS=np.array([250,500,1000,2000,4000,8000]); tag=sys.argv[1]
P={p['id']:p for p in json.load(open('data/profiles.json'))}
G=json.load(open(f'results/gains_{tag}.json'))
nalr=NALR(nfir=220,sample_rate=44100)
rows=[]
for g in G:
    p=P[g['id']]
    if p['source']=='nhanes' and np.random.default_rng(hash(g['id'])%2**32).random()>0.1: continue  # subsample real ears
    for side in ('left','right'):
        if p['source']=='nhanes' and side=='right': continue
        th=np.array(p[side],float)
        # Clarity audiogram: 250..6000 Hz (6 kHz taken as the 8 kHz threshold is NOT used by NAL-R)
        ag=Audiogram(frequencies=np.array([250,500,1000,2000,4000,6000]),levels=np.array([th[0],th[1],th[2],th[3],th[4],th[4]]))
        fir,_=nalr.build(ag)
        w,h=freqz(fir,worN=FREQS[:5],fs=44100)
        ref=20*np.log10(np.abs(h)+1e-12)
        app=np.array(g[side][:5])
        rows.append((p['category'] if p['source']=='synthetic' else 'real',p['source'],app-ref,max(th)))
import collections
D=np.array([r[2] for r in rows]); 
out=dict(tag=tag,n_ears=len(rows),mean_signed_diff_by_freq={str(f):float(D[:,i].mean()) for i,f in enumerate(FREQS[:5])},
  mean_abs_diff_by_freq={str(f):float(abs(D[:,i]).mean()) for i,f in enumerate(FREQS[:5])},
  overall_mae=float(abs(D).mean()),overall_bias=float(D.mean()),
  pct_within_3dB=float((abs(D)<=3).mean()*100),pct_over_amplified_gt3dB=float((D>3).mean()*100),pct_under_gt3dB=float((D<-3).mean()*100),
  max_app_gain=float(max(max(g['left']+g['right']) for g in G)))
json.dump(out,open(f'results/nalr_benchmark_{tag}.json','w'),indent=1); print(json.dumps(out,indent=1))

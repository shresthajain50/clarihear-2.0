import json,sys,numpy as np
from dsp_lib import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
tag=sys.argv[1]; FREQS=[250,500,1000,2000,4000,8000]
P=json.load(open('data/profiles.json')); G={g['id']:g for g in json.load(open(f'results/gains_{tag}.json'))}
R={}
# pick 40 representative synthetic profiles
rng=np.random.default_rng(7); syn=[p for p in P if p['source']=='synthetic']; sel=[syn[i] for i in rng.choice(len(syn),40,replace=False)]
# ---- 1. gain accuracy (linear region, -60 dBFS: below compressor knee) at band centres
err=[];per_f={f:[] for f in FREQS}
for p in sel:
    g=G[p['id']]; gl,gr=g['left'],g['right']; comp=dict(zip(('thr','ratio','knee','att','rel','mk'),(g['comp']['thresholdDb'],g['comp']['ratio'],g['comp']['kneeDb'],g['comp']['attackMs'],g['comp']['releaseMs'],g['comp']['makeupGainDb'])))
    for fi,f in enumerate(FREQS):
        x=tone(f,-60,1.0); y,_=run(x,gl,gr,comp)
        for ch,gg in ((0,gl),(1,gr)):
            m=gain_db(x[:,ch],y[:,ch]); e=m-gg[fi]; err.append(e); per_f[f].append(e)
err=np.array(err)
R['gain_accuracy']=dict(n=len(err),p95_abs_err_db=float(np.percentile(abs(err),95)),mean_abs_err_db=float(abs(err).mean()),max_abs_err_db=float(abs(err).max()),mean_signed_db=float(err.mean()),
    within_1dB_pct=float((abs(err)<=1).mean()*100),by_freq={str(f):dict(mean_abs=float(np.abs(v).mean()),max_abs=float(np.abs(v).max())) for f,v in per_f.items()})
# ---- 2. frequency response (60 log-spaced tones, one example profile with a 40 dB sloping loss)
ex=dict(gl=[10,15,25,35,40,40],gr=[10,15,25,35,40,40]); fr=np.geomspace(100,12000,60)
resp=[gain_db(tone(f,-60,.8)[:,0],run(tone(f,-60,.8),ex['gl'],ex['gr'])[0][:,0],.3) for f in fr]
plt.figure(figsize=(7,4)); plt.semilogx(fr,resp,label='measured'); plt.plot(FREQS,ex['gl'],'ro',label='intended (band centres)')
plt.xlabel('Hz');plt.ylabel('gain dB');plt.grid(alpha=.3);plt.legend();plt.title(f'Frequency response ({tag})');plt.savefig(f'results/freq_response_{tag}.png',dpi=110,bbox_inches='tight');plt.close()
R['freq_response_example']=dict(freqs=fr.tolist(),gain_db=[float(r) for r in resp],intended={str(f):g for f,g in zip(FREQS,ex['gl'])})
# ---- 3. compression curve at 1 kHz, flat 20 dB gain
lv=np.arange(-80,1,5); out=[]
for l in lv:
    x=tone(1000,l,1.0); y,_=run(x,[20]*6,[20]*6,{'thr':-45,'ratio':2,'knee':10,'att':5,'rel':150,'mk':0}); out.append(gain_db(x[:,0],y[:,0]))
R['compression_curve']=dict(in_dbfs=lv.tolist(),gain_db=[float(o) for o in out])
plt.figure(figsize=(6,4));plt.plot(lv,[l+o for l,o in zip(lv,out)]);plt.plot(lv,lv,'--');plt.xlabel('in dBFS');plt.ylabel('out dBFS');plt.grid(alpha=.3);plt.title('I/O (20 dB EQ gain, WDRC 2:1 @ -45)');plt.savefig(f'results/compression_{tag}.png',dpi=110,bbox_inches='tight');plt.close()
# ---- 4. THD at -60 dBFS, 1 kHz, 30 dB gain
x=tone(1000,-60,1.0); y,_=run(x,[30]*6,[0]*6); Y=np.abs(np.fft.rfft(y[48000//2:,0]*np.hanning(len(y)-24000)));fb=int(1000*(len(y)-24000)/SR)
fund=Y[fb-3:fb+4].max(); harm=np.sqrt(sum(Y[h*fb-3:h*fb+4].max()**2 for h in range(2,6)))
R['thd_1k_pct']=float(harm/fund*100)
# ---- 5. channel separation (left-only input, right EQ different)
x=tone(1000,-40,1.0,(1,0)); y,_=run(x,[20]*6,[20]*6); R['channel_separation_db']=float(20*np.log10((rms(y[24000:,0])+1e-12)/(rms(y[24000:,1])+1e-12)))
# ---- 6. clipping / limiter behaviour: full-scale-ish input with high gain
cl={}
for name,sig,gl in (('0dBFS_1k_gain45',tone(1000,0,1.0),[45]*6),('-6dBFS_1k_gain30',tone(1000,-6,1.0),[30]*6),('-20dBFS_1k_gain45',tone(1000,-20,1.0),[45]*6)):
    y,_=run(sig,gl,gl,{'thr':-45,'ratio':3,'knee':10,'att':5,'rel':150,'mk':0}); cl[name]=dict(clipped_pct=float((np.abs(y)>=0.9999).mean()*100),peak=float(np.abs(y).max()))
# transient: silence then loud burst
sil=np.zeros((SR//2,2),np.float32); burst=tone(1000,-10,0.2); x=np.concatenate([sil,burst]); y,_=run(x,[40]*6,[40]*6,{'thr':-45,'ratio':3,'knee':10,'att':5,'rel':150,'mk':0}); cl['transient_burst_-10dBFS_gain40']=dict(clipped_pct=float((np.abs(y)>=0.9999).mean()*100),peak=float(np.abs(y).max()),first_10ms_peak=float(np.abs(y[SR//2:SR//2+480]).max()))
R['clipping']=cl
# ---- 7. robustness
rb={}
y,_=run(np.zeros((SR,2),np.float32),[45]*6,[45]*6); rb['silence_gain45_max_abs']=float(np.abs(y).max())
x=tone(1000,-40,1.0); x[1000,:]=np.nan; y,_=run(x,[20]*6,[20]*6); rb['nan_input_output_nonfinite_pct']=float((~np.isfinite(y)).mean()*100)
x=tone(1000,-40,1.0); x[1000,:]=np.inf; y,_=run(x,[20]*6,[20]*6); rb['inf_input_output_nonfinite_pct']=float((~np.isfinite(y)).mean()*100)
y,_=run(tone(1000,-40,1.0),[999]*6,[999]*6); rb['extreme_gain_999dB_nonfinite_pct']=float((~np.isfinite(y)).mean()*100); rb['extreme_gain_999dB_peak']=float(np.nanmax(np.abs(y)))
y,_=run(tone(1000,-40,1.0),[-999]*6,[-999]*6); rb['gain_minus999_nonfinite_pct']=float((~np.isfinite(y)).mean()*100)
for sr_block in (64,240,480,1024):
    x=tone(1000,-50,1.0); y,_=run(x,[20]*6,[20]*6,block=sr_block); rb[f'block{sr_block}_gain_db']=float(gain_db(x[:,0],y[:,0]))
R['robustness']=rb
# ---- 8. latency (impulse group delay) and CPU time
imp=np.zeros((4800,2),np.float32); imp[100,:]=0.01; y,_=run(imp,[20]*6,[20]*6)
R['impulse_peak_delay_samples']=int(np.argmax(np.abs(y[:,0]))-100)
x=np.random.default_rng(1).normal(0,.05,(SR*10,2)).astype(np.float32); import time; t=time.time(); run(x,[30]*6,[30]*6); wall=time.time()-t
R['cpu_realtime_factor_10s_noise_mac_host']=float(wall/10)
json.dump(R,open(f'results/dsp_metrics_{tag}.json','w'),indent=1)
print(json.dumps({k:v for k,v in R.items() if k not in('freq_response_example','compression_curve')},indent=1)[:2500])

"""Paired speech-in-noise evaluation. Level convention (documented assumption, MSBG default):
0 dBFS = 100 dB SPL; clean speech scaled to 65 dB SPL (= -35 dBFS RMS). HASPI/HASQI level1=100.
HASPI/HASQI model the impairment internally => applied to processed audio directly (NOT after MSBG)."""
import json,glob,os,sys,logging,numpy as np,soundfile as sf
from scipy.signal import resample_poly
from multiprocessing import Pool
logging.disable(logging.CRITICAL)
FREQS=[250,500,1000,2000,4000,8000]; SR=44100; L1=100.0; SPEECH_RMS=10**(-35/20)
GAINS={t:{g['id']:g for g in json.load(open(f'results/gains_{t}.json'))} for t in ('baseline','fixed')}
PROF={p['id']:p for p in json.load(open('data/profiles.json'))}
def load_speech():
    files=[]
    for f in sorted(glob.glob('data/libri/**/*.flac',recursive=True)):
        try: sf.read(f); files.append(f)           # the download was truncated: drop partial files
        except Exception: os.remove(f)
    by={}
    for f in files: by.setdefault(f.split('/')[-3],[]).append(f)
    return by
def noise(kind,n,rng,others):
    if kind=='babble':
        x=np.zeros(n)
        for o in others[:4]:
            y=o[:n] if len(o)>=n else np.tile(o,n//len(o)+1)[:n]; x+=y/np.sqrt(np.mean(y**2))
        return x
    w=rng.normal(size=n); F=np.fft.rfft(w); f=np.fft.rfftfreq(n,1/SR); f[0]=1
    if kind=='pink': F/=np.sqrt(f)
    elif kind=='traffic': F/=f; F[f>1500]=0                      # brown-like, low-pass: traffic/rumble proxy
    elif kind=='fan': F*=(f<800)/np.sqrt(f)+0.05*(f>=800)         # low-frequency fan proxy
    return np.fft.irfft(F,n)
def engine(sig44,gl,comp,which):
    from dsp_lib import run
    import dsp_lib; dsp_lib.CLI=os.path.join(os.path.dirname(os.path.abspath(__file__)),'harness','engine_cli_baseline' if which=='baseline' else 'engine_cli')
    x48=resample_poly(sig44,160,147).astype(np.float32)
    y,_=run(np.stack([x48,x48],1),gl,gl,comp,1.0,afc=1 if which=='baseline' else 0)  # baseline default had AFC ON
    return resample_poly(y[:,0].astype(np.float64),147,160)
def scenario(job):
    from clarity.evaluator.haspi import haspi_v2
    from clarity.evaluator.hasqi import hasqi_v2
    from clarity.utils.audiogram import Audiogram
    from clarity.enhancer.nalr import NALR
    pid,spk_files,kind,snr,seed,save=job
    rng=np.random.default_rng(seed); f=spk_files[0]
    x,sr=sf.read(f); x=resample_poly(x,441,160)[:SR*5]; x=x/np.sqrt(np.mean(x**2))*SPEECH_RMS
    others=[resample_poly(sf.read(o)[0],441,160)[:SR*5] for o in spk_files[1:5]]
    n=noise(kind,len(x),rng,others); n=n/np.sqrt(np.mean(n**2))*SPEECH_RMS*10**(-snr/20)
    mix=x+n
    p=PROF[pid]; th=np.array(p['left'],float); ag=Audiogram(frequencies=np.array(FREQS),levels=th)
    pta=th[1:5].mean(); out={'A_unassisted':mix}
    out['B_uniform_halfgain']=mix*10**(0.5*max(pta-0,0)/20)
    for tag,key in (('C_app_baseline','baseline'),('C_app_fixed','fixed')):
        g=GAINS[key][pid]; c=g['comp']
        out[tag]=engine(mix,g['left'],dict(thr=c['thresholdDb'],ratio=c['ratio'],knee=c['kneeDb'],att=c['attackMs'],rel=c['releaseMs'],mk=c['makeupGainDb']),key)
    nalr=NALR(220,SR); fir,delay=nalr.build(Audiogram(frequencies=np.array([250,500,1000,2000,4000,6000]),levels=np.array([th[0],th[1],th[2],th[3],th[4],th[4]])))
    out['D_reference_NALR']=nalr.apply(fir,mix)[:len(mix)] if th.max()>0 else mix
    rows=[]
    for cond,y in out.items():
        y=np.asarray(y,float); m=min(len(y),len(x)); y=np.nan_to_num(y[:m]); xr=x[:m]
        hp=haspi_v2(xr,SR,y,SR,ag,level1=L1)[0]; hq=hasqi_v2(xr,SR,y,SR,ag,level1=L1)[0]
        rows.append(dict(pid=pid,cat=p['category'],src=p['source'],pta4=float(pta),noise=kind,snr=snr,cond=cond,haspi=float(hp),hasqi=float(hq),
                         out_level_db=float(20*np.log10(np.sqrt(np.mean(y**2))+1e-12)),clip_pct=float((np.abs(y)>=0.999).mean()*100)))
    if save:
        os.makedirs('audio',exist_ok=True); pk=max(np.abs(np.nan_to_num(v)).max() for v in out.values())
        sf.write(f'audio/{save}_clean.wav',x/ pk*0.5*0+x*0.3/np.abs(x).max(),SR)
        for cond,y in out.items(): sf.write(f'audio/{save}_{cond}.wav',np.clip(np.nan_to_num(y)*0.9/pk,-1,1),SR)
        # MSBG hearing-loss simulation of each condition (listen-through for the impaired ear)
        from clarity.evaluator.msbg.msbg import Ear
        ear=Ear(); ear.set_audiogram(Audiogram(frequencies=np.array(FREQS),levels=np.clip(th,0,90)))
        for cond,y in out.items():
            s=ear.process(np.nan_to_num(y))[0]; sf.write(f'audio/{save}_MSBG_{cond}.wav',np.clip(s*0.9/max(np.abs(s).max(),1e-6),-1,1),SR)
    return rows
if __name__=='__main__':
    by=load_speech(); spks=sorted(by); rng=np.random.default_rng(11)
    syn=[p for p in PROF.values() if p['source']=='synthetic' and p['category'] not in('normal','unilateral','out_of_range')]
    nh=[p for p in PROF.values() if p['source']=='nhanes' and max(p['left'])<=100 and max(p['left'])>20]
    pats=[syn[i]['id'] for i in rng.choice(len(syn),int(sys.argv[1]) if len(sys.argv)>1 else 20,replace=False)]+[nh[i]['id'] for i in rng.choice(len(nh),int(sys.argv[2]) if len(sys.argv)>2 else 10,replace=False)]
    jobs=[];kinds=['babble','pink','traffic','fan'];snrs=[-5,0,5,10,20]
    for pi,pid in enumerate(pats):
        for k in range(10):
            sp=rng.choice(spks,5,replace=False); fl=[by[s][rng.integers(len(by[s]))] for s in sp]
            jobs.append((pid,fl,kinds[k%4],snrs[(k+pi)%5],int(rng.integers(1e9)),f'demo{pi}' if (k==0 and pi in(0,10,20)) else None))
    print(len(jobs),'scenarios',flush=True)
    with Pool(9) as pool: R=[r for rows in pool.imap_unordered(scenario,jobs) for r in rows]
    json.dump(R,open('results/speech_rows.json','w')); print('done',len(R))

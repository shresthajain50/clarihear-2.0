import subprocess, numpy as np, os, tempfile, json
SR=48000; CLI=os.path.join(os.path.dirname(__file__),'harness',os.environ.get('ENGINE','engine_cli'))
COMP0=dict(thr=-45,ratio=1.5,knee=10,att=5,rel=150,mk=0)
def run(sig,gl=(0,)*6,gr=(0,)*6,comp=COMP0,vol=1.0,afc=0,block=240):
    """sig: (N,2) float32. Returns (N,2) output of the real C++ AudioEngine."""
    with tempfile.TemporaryDirectory() as t:
        a,b=os.path.join(t,'i'),os.path.join(t,'o'); np.asarray(sig,np.float32).tofile(a)
        args=[CLI,a,b,*map(str,gl),*map(str,gr),*(str(comp[k]) for k in ('thr','ratio','knee','att','rel','mk')),str(vol),str(afc),str(block)]
        r=subprocess.run(args,capture_output=True,text=True)
        if r.returncode: raise RuntimeError(r.stderr)
        return np.fromfile(b,np.float32).reshape(-1,2),r.stderr
def tone(f,dbfs,dur=1.5,ch=(1,1)):
    t=np.arange(int(SR*dur))/SR; x=10**(dbfs/20)*np.sin(2*np.pi*f*t)
    return np.stack([x*ch[0],x*ch[1]],1).astype(np.float32)
def rms(x): return np.sqrt(np.mean(np.square(x.astype(np.float64))))
def gain_db(inp,out,skip=0.5):
    s=int(SR*skip); return 20*np.log10((rms(out[s:])+1e-12)/(rms(inp[s:])+1e-12))

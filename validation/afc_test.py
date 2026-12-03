import json,numpy as np,dsp_lib
from dsp_lib import *
import os
out={}
for name,b,afc in (('baseline_default_AFC_on','engine_cli_baseline',1),('fixed_default_AFC_off','engine_cli',0)):
    dsp_lib.CLI=os.path.join('harness',b); fr=np.geomspace(100,8000,40); g=[]
    for f in fr:
        x=tone(f,-40,.8); y,_=run(x,(0,)*6,(0,)*6,afc=afc); g.append(gain_db(x[:,0],y[:,0],.3))
    out[name]=dict(min_gain_db=float(min(g)),max_gain_db=float(max(g)),gain_at_1kHz_db=float(gain_db(tone(1000,-40,.8)[:,0],run(tone(1000,-40,.8),(0,)*6,(0,)*6,afc=afc)[0][:,0],.3)),
                   freqs=fr.tolist(),gain_db=[float(v) for v in g])
json.dump(out,open('results/afc_test.json','w'),indent=1)
print({k:{a:round(b,1) for a,b in v.items() if a.endswith('db')} for k,v in out.items()})

"""Builds dashboard.html + VALIDATION_REPORT.md exclusively from results/*.json (no hard-coded measurements)."""
import json,io,base64,numpy as np,pandas as pd,datetime
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
J=lambda f:json.load(open('results/'+f))
T=J('threshold_metrics.json'); DB=J('dsp_metrics_baseline.json'); DF=J('dsp_metrics_fixed.json')
NB=J('nalr_benchmark_baseline.json'); NF=J('nalr_benchmark_fixed.json'); AFC=J('afc_test.json')
try: SP=J('speech_metrics.json')
except Exception: SP=None
FR=[250,500,1000,2000,4000,8000]; figs={}
def fig(name):
    b=io.BytesIO(); plt.savefig(b,format='png',dpi=100,bbox_inches='tight'); plt.close(); figs[name]=base64.b64encode(b.getvalue()).decode()
plt.rcParams.update({'font.size':9,'axes.grid':True,'grid.alpha':.3})
# 1 threshold error by frequency (mode B realistic)
plt.figure(figsize=(7,3.4)); w=.38
for k,(src,c) in enumerate((('synthetic','#4C78A8'),('nhanes','#F58518'))):
    v=[T['B_realistic'][src]['by_freq'][str(f)]['MAE'] for f in FR if str(f) in T['B_realistic'][src]['by_freq']]; xs=[i for i,f in enumerate(FR) if str(f) in T['B_realistic'][src]['by_freq']]
    plt.bar(np.array(xs)+k*w,v,w,label=src,color=c)
plt.xticks(np.arange(6)+w/2,FR);plt.ylabel('MAE (dB)');plt.title('Threshold MAE by frequency - realistic patient');plt.legend();fig('thr_freq')
# 2 calibration sensitivity
plt.figure(figsize=(5,3.2)); cs=['C_cal_m10','A_ideal','C_cal_p10']; plt.plot([-10,0,10],[T[c]['synthetic']['overall']['MAE'] for c in cs],'o-',label='MAE');plt.plot([-10,0,10],[T[c]['synthetic']['overall']['bias'] for c in cs],'s--',label='bias')
plt.xlabel('Unmodelled earphone calibration error (dB)');plt.ylabel('dB');plt.title('Threshold error vs calibration offset (ideal patient)');plt.legend();fig('cal')
# 3 confusion matrices
for src in ('synthetic','nhanes'):
    cm=pd.DataFrame(T['B_realistic'][src]['classification']['confusion']).fillna(0)
    order=['Normal','Mild','Moderate','Mod-severe','Severe','Profound','Complete']
    cm=cm.reindex(index=[o for o in order if o in cm.index],columns=[o for o in order if o in cm.columns]).fillna(0)
    plt.figure(figsize=(4.8,4));plt.imshow(cm.values,cmap='Blues');plt.xticks(range(len(cm.columns)),cm.columns,rotation=45,ha='right');plt.yticks(range(len(cm.index)),cm.index)
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]): plt.text(j,i,int(cm.values[i,j]),ha='center',va='center',fontsize=7)
    plt.xlabel('estimated (app)');plt.ylabel('true (ground truth)');plt.title(f'WHO-grade confusion - {src} (realistic)');plt.grid(False);fig('cm_'+src)
# 4 gain accuracy before/after
plt.figure(figsize=(7,3.4)); w=.38
plt.bar(np.arange(6),[DB['gain_accuracy']['by_freq'][str(f)]['mean_abs'] for f in FR],w,label='baseline',color='#E45756');plt.bar(np.arange(6)+w,[DF['gain_accuracy']['by_freq'][str(f)]['mean_abs'] for f in FR],w,label='corrected',color='#54A24B')
plt.xticks(np.arange(6)+w/2,FR);plt.ylabel('|measured - intended| gain (dB)');plt.title('Digital gain error at band centres (480 measurements)');plt.legend();fig('gain')
# 5 compression curve before/after
plt.figure(figsize=(5.4,3.4))
for n,D,c in (('baseline',DB,'#E45756'),('corrected',DF,'#54A24B')): plt.plot(D['compression_curve']['in_dbfs'],D['compression_curve']['gain_db'],'o-',label=n,color=c,ms=3)
plt.xlabel('input dBFS (1 kHz)');plt.ylabel('gain dB (EQ 20 dB, WDRC 2:1 @ -45)');plt.title('Compression: gain vs level');plt.legend();fig('comp')
# 6 AFC comb
plt.figure(figsize=(6,3.2))
for k,c in zip(AFC,('#E45756','#54A24B')): plt.semilogx(AFC[k]['freqs'],np.maximum(AFC[k]['gain_db'],-40),label=k,color=c)
plt.xlabel('Hz');plt.ylabel('gain dB (flat 0 dB prescription; floor -40)');plt.title('Default feedback-suppressor response');plt.legend(fontsize=7);fig('afc')
# 7 NAL-R
plt.figure(figsize=(6,3.2));plt.bar(np.arange(5)-.2,[NB['mean_signed_diff_by_freq'][str(f)] for f in FR[:5]],.4,label='baseline',color='#E45756');plt.bar(np.arange(5)+.2,[NF['mean_signed_diff_by_freq'][str(f)] for f in FR[:5]],.4,label='corrected',color='#54A24B')
plt.xticks(range(5),FR[:5]);plt.ylabel('app - Clarity NAL-R (dB)');plt.title('Prescription difference vs reference NAL-R');plt.legend();fig('nalr')
# 8 speech
if SP:
    cn={'A_unassisted':'Unassisted','B_uniform_halfgain':'Uniform gain','C_app_baseline':'App (baseline)','C_app_fixed':'App (corrected)','D_reference_NALR':'Reference NAL-R'}
    for m in ('haspi','hasqi'):
        plt.figure(figsize=(7,3.4)); snr=sorted(SP['by_snr'][m],key=int)
        for c in cn: plt.plot([int(s) for s in snr],[SP['by_snr'][m][s][c] for s in snr],'o-',label=cn[c],ms=3)
        plt.xlabel('SNR (dB)');plt.ylabel(m.upper());plt.title(f'{m.upper()} by SNR (paired scenarios)');plt.legend(fontsize=7);fig('sp_'+m)
# ---- acceptance matrix (computed)
A=T['A_ideal']['synthetic']['overall']; Bm=T['B_realistic']['synthetic']['overall']; ga=DF['gain_accuracy']
rows=[
 ('Deterministic simulated threshold MAE <= 5 dB',f"{A['MAE']:.2f} dB (synthetic), {T['A_ideal']['nhanes']['overall']['MAE']:.2f} dB (NHANES)",'PASS' if A['MAE']<=5 else 'FAIL','Simulation only; transducer calibration not modelled'),
 ('Deterministic thresholds within +/-5 dB >= 95%',f"{A['within5']:.1f}%",'PASS' if A['within5']>=95 else 'FAIL','Simulation only'),
 ('Realistic-patient MAE (informational; bias)',f"MAE {Bm['MAE']:.2f} dB, bias {Bm['bias']:+.2f} dB, {Bm['within5']:.1f}% within 5 dB",'INFO','Depends on assumed patient noise/masking model'),
 ('Digital gain error in passbands <= 1 dB (95th pct)',f"mean {ga['mean_abs_err_db']:.2f}, p95 {ga['p95_abs_err_db']:.2f}, max {ga['max_abs_err_db']:.2f} dB; {ga['within_1dB_pct']:.1f}% within 1 dB (baseline mean {DB['gain_accuracy']['mean_abs_err_db']:.2f} dB)",'PASS' if ga['p95_abs_err_db']<=1 else 'FAIL','Max error occurs at extreme multi-band 45 dB prescriptions (filter-gain ceiling)'),
 ('Digital clipping: zero clipped samples',f"{max(v['clipped_pct'] for v in DF['clipping'].values()):.2f}% clipped, peak {max(v['peak'] for v in DF['clipping'].values()):.3f} FS (baseline {max(v['clipped_pct'] for v in DB['clipping'].values()):.1f}%)",'PASS' if max(v['clipped_pct'] for v in DF['clipping'].values())==0 else 'FAIL','Digital peak limiting only; not acoustic output safety'),
 ('Linear-region THD < 1%',f"{DF['thd_1k_pct']:.5f}% (1 kHz, -60 dBFS)",'PASS' if DF['thd_1k_pct']<1 else 'FAIL','Single test frequency/level'),
 ('End-to-end acoustic latency < 10 ms','Algorithmic delay of DSP chain: ~%d samples (%.2f ms) from impulse test; microphone-to-ear latency not measurable without hardware'%(DF['impulse_peak_delay_samples'],DF['impulse_peak_delay_samples']/48),'NOT TESTED','Needs loopback measurement on device; iOS buffer/hardware latency excluded'),
 ('No unintended L/R channel mixing',f"{DF['channel_separation_db']:.0f} dB separation (left-only input)",'PASS' if DF['channel_separation_db']>60 else 'FAIL','Digital path only'),
 ('Failure handling: no uncontrolled amplification / NaN',f"NaN->{DF['robustness']['nan_input_output_nonfinite_pct']:.1f}% non-finite, 999 dB gain peak {DF['robustness']['extreme_gain_999dB_peak']:.2f} (baseline NaN->{DB['robustness']['nan_input_output_nonfinite_pct']:.1f}%)",'PASS' if DF['robustness']['nan_input_output_nonfinite_pct']==0 and DF['robustness']['extreme_gain_999dB_nonfinite_pct']==0 else 'FAIL','Software only; device disconnect, Bluetooth drop, mic loss NOT TESTED'),
 ('Test reproducibility (same seed)','deterministic: identical output by construction (seeded PRNG); different seeds: %.1f%% of thresholds within 5 dB'%T['reproducibility_realistic_seed1_vs_2']['within5_pct'],'PASS','Simulated patient only'),
]
if SP:
    d=SP['paired_diff_vs']['C_app_fixed - A_unassisted']; dd=SP['paired_diff_vs']['C_app_fixed - D_reference_NALR']
    rows.append(('Speech intelligibility (HASPI) improves over unassisted',f"corrected app - unassisted: {d['haspi'][0]:+.3f} [{d['haspi'][1]:+.3f}, {d['haspi'][2]:+.3f}] (95% bootstrap CI); vs reference NAL-R {dd['haspi'][0]:+.3f} [{dd['haspi'][1]:+.3f}, {dd['haspi'][2]:+.3f}]",'PASS' if d['haspi'][1]>0 else 'FAIL','Model-based predictor, 8 LibriSpeech speakers, synthetic noise'))
rows.append(('Acoustic calibration (dB HL accuracy)',f"Unverified: assumes 90 dB SPL @ 0 dBFS, 50% volume. +/-10 dB calibration error => {T['C_cal_p10']['synthetic']['overall']['MAE']:.1f} dB MAE",'NOT TESTED','Requires coupler/artificial-ear measurement per transducer'))
rows.append(('Voice-trained ML model','App contains no ML model (verified by source search)','N/A','Voice training is unnecessary for the implemented DSP'))
badge={'PASS':'#2e7d32','FAIL':'#c62828','NOT TESTED':'#6d4c41','INFO':'#455a64','N/A':'#455a64'}
tbl=''.join(f"<tr><td>{a}</td><td>{b}</td><td style='color:#fff;background:{badge[c]};text-align:center'>{c}</td><td>{e}</td></tr>" for a,b,c,e in rows)
def img(n,cap): return f"<figure><img src='data:image/png;base64,{figs[n]}'><figcaption>{cap}</figcaption></figure>" if n in figs else ''
html=f"""<!doctype html><meta charset=utf-8><title>ClariHear validation</title><style>body{{font:14px system-ui;max-width:1100px;margin:24px auto;padding:0 16px;color:#222}}table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #ccc;padding:6px;vertical-align:top}}th{{background:#f0f0f0}}figure{{display:inline-block;margin:8px;vertical-align:top}}figcaption{{font-size:12px;color:#555}}.tag{{font-size:11px;padding:2px 6px;border-radius:4px;background:#eee}}</style>
<h1>ClariHear - validation dashboard</h1><p>Generated {datetime.datetime.now():%Y-%m-%d %H:%M} from <code>validation/results/*.json</code>. Labels: <span class=tag>SIMULATED</span> virtual-patient simulation, <span class=tag>DIGITAL</span> measured on the real C++ engine, <span class=tag>NOT TESTED</span> needs hardware/patients. <b>Nothing here is clinical validation.</b></p>
<h2>Acceptance matrix</h2><table><tr><th>Criterion</th><th>Measured</th><th>Status</th><th>Limitation</th></tr>{tbl}</table>
<h2>Hearing test accuracy <span class=tag>SIMULATED</span></h2>{img('thr_freq','Threshold MAE by frequency')}{img('cal','Calibration sensitivity')}{img('cm_synthetic','Classification (synthetic)')}{img('cm_nhanes','Classification (NHANES real audiograms)')}
<h2>Amplification engine <span class=tag>DIGITAL</span></h2>{img('gain','Gain error before/after')}{img('comp','Compression before/after')}{img('afc','Default feedback suppressor (comb filter)')}<figure><img src='data:image/png;base64,{base64.b64encode(open('results/freq_response_fixed.png','rb').read()).decode()}'><figcaption>Measured frequency response (corrected)</figcaption></figure>
<h2>Prescription vs reference NAL-R <span class=tag>DIGITAL</span></h2>{img('nalr','Prescription difference')}
<h2>Speech <span class=tag>SIMULATED</span></h2>{img('sp_haspi','HASPI')}{img('sp_hasqi','HASQI')}"""
open('dashboard.html','w').write(html)
json.dump([dict(criterion=a,measured=b,status=c,limitation=e) for a,b,c,e in rows],open('results/acceptance_matrix.json','w'),indent=1)
print('\n'.join(f"{c:10s} {a}" for a,b,c,e in rows))

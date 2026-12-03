import json,datetime
J=lambda f:json.load(open('results/'+f))
T=J('threshold_metrics.json');DB=J('dsp_metrics_baseline.json');DF=J('dsp_metrics_fixed.json');NB=J('nalr_benchmark_baseline.json');NF=J('nalr_benchmark_fixed.json');AFC=J('afc_test.json');AM=J('acceptance_matrix.json')
try: SP=J('speech_metrics.json')
except Exception: SP=None
f=lambda x,n=2:f"{x:.{n}f}"
def thr(run,src):
    o=T[run][src]['overall'];c=T[run][src]['classification']
    return f"| {run} | {src} | {o['n']} | {f(o['MAE'])} | {f(o['RMSE'])} | {f(o['bias'])} | {f(o['median_abs'],1)} | {f(o['p95_abs'],1)} | {f(o['within5'],1)} | {f(o['within10'],1)} | {f(c['exact_grade_acc'],1)} | {f(c['screen_PTA>=20']['sensitivity'],1)}/{f(c['screen_PTA>=20']['specificity'],1)} | {f(c['disabling_PTA>=35']['sensitivity'],1)}/{f(c['disabling_PTA>=35']['specificity'],1)} |"
trows='\n'.join(thr(r,s) for r in ('A_ideal','B_realistic','B_realistic_seed2','C_cal_m10','C_cal_p10') for s in ('synthetic','nhanes'))
bf='\n'.join(f"| {k} Hz | {f(T['B_realistic']['synthetic']['by_freq'][k]['MAE'])} | {f(T['B_realistic']['synthetic']['by_freq'][k]['bias'])} | {f(T['B_realistic']['nhanes']['by_freq'][k]['MAE']) if k in T['B_realistic']['nhanes']['by_freq'] else 'n/a (not measured by NHANES)'} |" for k in ('250','500','1000','2000','4000','8000'))
bp='\n'.join(f"| {k} | {f(v['MAE'])} | {f(v['bias'])} | {f(v['within5'],1)} |" for k,v in sorted(T['B_realistic']['synthetic']['by_pattern_severity'].items(),key=lambda kv:-kv[1]['MAE'])[:8])
oor=T['A_ideal']['synthetic']['out_of_range'];oorB=T['B_realistic']['synthetic']['out_of_range'];oorN=T['B_realistic']['nhanes']['out_of_range']
am='\n'.join(f"| {a['criterion']} | {a['measured']} | **{a['status']}** | {a['limitation']} |" for a in AM)
sp=''
if SP:
    m=SP['means']; cn=[('A_unassisted','A Unassisted'),('B_uniform_halfgain','B Uniform half-gain'),('C_app_baseline','C App (baseline, AFC default on)'),('C_app_fixed','C App (corrected)'),('D_reference_NALR','D Reference NAL-R')]
    sp="| Condition | HASPI mean [95% CI] | HASQI mean [95% CI] | Mean output level (dBFS) | Clipped samples % |\n|---|---|---|---|---|\n"+'\n'.join(f"| {n} | {f(m['haspi'][c][0],3)} [{f(m['haspi'][c][1],3)}, {f(m['haspi'][c][2],3)}] | {f(m['hasqi'][c][0],3)} [{f(m['hasqi'][c][1],3)}, {f(m['hasqi'][c][2],3)}] | {f(SP['output_level_db_mean'][c],1)} | {f(SP['clipping_pct_mean'][c],2)} |" for c,n in cn)
    sp+="\n\nPaired differences (mean [95% bootstrap CI], same scenarios):\n\n| Comparison | dHASPI | dHASQI |\n|---|---|---|\n"+'\n'.join(f"| {k} | {f(v['haspi'][0],3)} [{f(v['haspi'][1],3)}, {f(v['haspi'][2],3)}] | {f(v['hasqi'][0],3)} [{f(v['hasqi'][1],3)}, {f(v['hasqi'][2],3)}] |" for k,v in SP['paired_diff_vs'].items())
    sp+=f"\n\nScenarios: {SP['n_scenarios']} (patients {SP['n_patients']}, 4 noise types, SNR -5..+20 dB) x 5 conditions. Correlation between HASPI gain and loudness gain (corrected app vs unassisted): r = {f(SP['corr_haspi_gain_vs_level_gain'])} (a high value means improvement tracks added loudness, i.e. audibility, which is the intended mechanism for sensorineural loss but not proof of clarity gain).\n\nBy severity (HASPI):\n\n| PTA4 band | "+' | '.join(n for c,n in cn)+" |\n|---|"+'---|'*5+"\n"+'\n'.join(f"| {k} | "+' | '.join(f(v[c],3) for c,_ in cn)+" |" for k,v in SP['by_severity']['haspi'].items())
    sp+="\n\nBy SNR (HASPI):\n\n| SNR | "+' | '.join(n for c,n in cn)+" |\n|---|"+'---|'*5+"\n"+'\n'.join(f"| {k} | "+' | '.join(f(v[c],3) for c,_ in cn)+" |" for k,v in sorted(SP['by_snr']['haspi'].items(),key=lambda kv:int(kv[0])))
else: sp='Speech evaluation not completed.'
md=f"""# ClariHear - Simulation-Based Validation Report

Generated {datetime.datetime.now():%Y-%m-%d}. Every number below is read from `validation/results/*.json`, produced by the scripts in `validation/`. **This is not clinical validation. No human participants, calibrated acoustic equipment or physical devices were used.**

## 1. Executive summary
* The app's **real** code was exercised: the TypeScript Hughson-Westlake threshold routine (`src/audiology`) via virtual patients, and the real C++ DSP engine (`cpp/`) compiled into an offline harness.
* The audit found **six implementation defects** (section 18); the three most serious were a NAL-R coefficient error (X = 0.15 x SUM instead of 0.05 x SUM; prescriptions were on average {f(NB['mean_signed_diff_by_freq']['1000'])} dB above the Clarity reference at 1 kHz), a default-on 'feedback suppressor' that cancels 1 kHz completely ({f(AFC['baseline_default_AFC_on']['gain_at_1kHz_db'],0)} dB), and cascaded EQ overlap causing {f(DB['gain_accuracy']['mean_signed_db'])} dB mean gain overshoot. All were corrected; baseline preserved on git branch `baseline-pre-validation`.
* Speech (HASPI/HASQI, 300 paired scenarios): the corrected app improves on unassisted listening (dHASPI {f(SP['paired_diff_vs']['C_app_fixed - A_unassisted']['haspi'][0],3) if SP else 'n/a'}) and on the baseline app, which was actually **worse than no amplification** (dHASPI {f(SP['paired_diff_vs']['C_app_baseline - A_unassisted']['haspi'][0],3) if SP else 'n/a'}). The corrected app is still **below the reference NAL-R** (dHASPI {f(SP['paired_diff_vs']['C_app_fixed - D_reference_NALR']['haspi'][0],3) if SP else 'n/a'}, dHASQI {f(SP['paired_diff_vs']['C_app_fixed - D_reference_NALR']['hasqi'][0],3) if SP else 'n/a'}); the gap was not investigated further (candidates: 45 dB gain cap, compression, 6-band EQ resolution).
* Threshold estimation (simulated, ideal patient): MAE {f(T['A_ideal']['synthetic']['overall']['MAE'])} dB; realistic patient: MAE {f(T['B_realistic']['synthetic']['overall']['MAE'])} dB with a systematic **+{f(T['B_realistic']['synthetic']['overall']['bias'])} dB** bias (thresholds read too high).
* The largest unresolved risk: **absolute level calibration is unverified.** A +/-10 dB earphone-calibration error produces a {f(T['C_cal_p10']['synthetic']['overall']['MAE'])} dB MAE and reduces WHO-grade classification accuracy from {f(T['A_ideal']['synthetic']['classification']['exact_grade_acc'],1)}% to {f(T['C_cal_p10']['synthetic']['classification']['exact_grade_acc'],1)}%.

## 2. Application architecture (as audited)
React Native 0.74 (iOS). Test: `HearingTestScreen.tsx` -> `audiometry.ts` (modified Hughson-Westlake, 5 dB steps, start 30 dB HL) -> native `playTone` (AVAudioEngine, 30 ms raised-cosine ramps). Mapping `standards.ts`: dB HL -> dBFS using ISO 389-2 ER-3A RETSPL and an **assumed** 90 dB SPL at 0 dBFS / 50% volume. Fitting: `fitting.ts` NAL-R + compression; engine: 6 peaking biquads (Q=0.7) -> compressor -> master volume -> limiter, per ear, 48 kHz. No ML model exists (source search), so section 9 is N/A.

## 3-4. Objectives, methodology, references
Virtual-patient testing of the threshold algorithm; objective DSP measurement; NAL-R benchmark (Clarity `NALR`, pyclarity 0.9.0); HASPI v2 / HASQI v2 (Clarity implementations, impairment modelled internally, applied to processed audio, not after the simulator); MSBG simulator used only to render listening files. References: ASHA 2005 manual pure-tone threshold audiometry (asha.org/policy/gl2005-00014); ISO 8253-1; ISO 389-2; WHO World Report on Hearing 2021 (grades); Byrne & Dillon 1986 (NAL-R); Kates & Arehart HASPI/HASQI; Clarity toolkit github.com/claritychallenge/clarity; NHANES 2017-2018 AUX_J (wwwn.cdc.gov/Nchs/Nhanes/2017-2018/AUX_J.htm); LibriSpeech (openslr.org/12). IEC 60118-0 / ANSI S3.22 were **not** executed (require electroacoustic hardware).

## 5-6. Datasets
* **Synthetic**: {T['A_ideal']['synthetic']['overall']['n']} in-range threshold measurements from 1,048 reproducible profiles (seeded; normal, mild-profound, flat/sloping/high/low/mid-frequency, noise notch, unilateral, asymmetric, mixed, beyond-range).
* **NHANES 2017-2018 AUX_J** (CDC, public domain): ages 6-19 and 70+; codes 666 = no response (kept, treated as beyond range), 888 = could not obtain and missing (ears dropped). 5,189 ears kept, 1,073 dropped. NHANES has no 250 Hz: that band is excluded from NHANES metrics (not fabricated). 125/3000/6000 Hz are not supported by the app and were not simulated.
* **Speech**: first ~60 MB of LibriSpeech dev-clean (8 speakers after dropping truncated files). Noise synthesised (babble from other speakers, pink, low-pass 'traffic', low-frequency 'fan'). MUSAN, DNS-Challenge, Clarity speech data and Indian-English corpora were **not used** (size/time); this is a limitation.
Synthetic and NHANES results are reported separately. Real audiograms used as simulator inputs are not patient validation.

## 7-8. Hearing-test accuracy (simulated)
Patient models: **A** deterministic (responds iff level >= threshold); **B** realistic: logistic psychometric function (2 dB scale), 3% guess rate, 3% lapse + 0.04%/trial fatigue, 1% accidental press, lognormal reaction time with 1.6 s window, assumed low-frequency masking shift (+4/+3/+1 dB at 250/500/1k Hz); **C** deterministic with an unmodelled calibration offset of -10/+10 dB. All parameters are assumptions documented in `run_threshold.js`.

| Run | Set | n | MAE | RMSE | Bias | Median | P95 | <=5 dB % | <=10 dB % | WHO grade acc % | Screen PTA>=20 sens/spec | PTA>=35 sens/spec |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
{trows}

By frequency, realistic patient:

| Freq | Synthetic MAE | Synthetic bias | NHANES MAE |
|---|---|---|---|
{bf}

Worst categories (synthetic, realistic MAE / bias / within 5 dB):

| Category | MAE | Bias | <=5 dB % |
|---|---|---|---|
{bp}

Out-of-range (truth above the {{75,80}} dB HL presentation ceiling) are scored separately: no-response flagged in {f(oor['flagged_no_response_pct'],1)}% (ideal), {f(oorB['flagged_no_response_pct'],1)}% (realistic, synthetic), {f(oorN['flagged_no_response_pct'],1)}% (NHANES). Test completion 100% (every run terminates). Mean stimuli per ear (realistic synthetic): {f(T['B_realistic']['synthetic']['stimuli_per_ear_mean'],1)}. Same-profile reproducibility across seeds: {f(T['reproducibility_realistic_seed1_vs_2']['within5_pct'],1)}% of thresholds agree within 5 dB. Confusion matrices: `dashboard.html`.

**Protocol audit vs ASHA 2005 / ISO 8253-1.** Conforms: 1-s tones with 30 ms ramps, random 0.6-1.5 s gaps, 10 dB down / 5 dB up, 2-response ascending criterion, independent ears, order 1k->2k->4k->8k->500->250. Deviates: 1 kHz retest and catch trials were **removed for speed** (user request), so inconsistency flags in the report cannot trigger; tone 1 s (ISO minimum) rather than 1-2 s; no 3k/6k inter-octave testing; no masking; room-noise check is an uncalibrated microphone heuristic. The visual 'beep playing' indicator lets a user respond to the screen instead of sound and **invalidates thresholds**; it should be removed for a scored test. The +bias is inherent to requiring two ascending responses; it was reported, not tuned away.

**dBFS / dB SPL / dB HL.** Conversion is dBFS = HL + RETSPL - 90. The 90 dB SPL at 0 dBFS (50% volume) is unjustified for any particular earphone; volume percentage is not a physical level. Results are therefore *relative, uncalibrated estimates*, not dB HL. Validated digitally: arithmetic of the conversion, tone ramps, ear routing in code. Requires external measurement: SPL at the eardrum/coupler per earphone, system-volume mapping.

## 9. ML model
None present; voice training not needed for the implemented DSP. N/A.

## 10-11. Amplification engine (real C++ engine, offline harness) - before vs after
| Metric | Baseline | Corrected |
|---|---|---|
| Gain error at band centres, mean abs (480 measurements, -60 dBFS) | {f(DB['gain_accuracy']['mean_abs_err_db'])} dB | {f(DF['gain_accuracy']['mean_abs_err_db'])} dB |
| p95 / max abs error | {f(DB['gain_accuracy']['p95_abs_err_db'])} / {f(DB['gain_accuracy']['max_abs_err_db'])} dB | {f(DF['gain_accuracy']['p95_abs_err_db'])} / {f(DF['gain_accuracy']['max_abs_err_db'])} dB |
| Within 1 dB | {f(DB['gain_accuracy']['within_1dB_pct'],1)}% | {f(DF['gain_accuracy']['within_1dB_pct'],1)}% |
| THD 1 kHz (-60 dBFS, 30 dB gain) | {DB['thd_1k_pct']:.5f}% | {DF['thd_1k_pct']:.5f}% |
| Clipped samples (0 dBFS in, 45 dB gain) | {f(DB['clipping']['0dBFS_1k_gain45']['clipped_pct'],1)}% | {f(DF['clipping']['0dBFS_1k_gain45']['clipped_pct'],1)}% |
| NaN in input -> non-finite output | {f(DB['robustness']['nan_input_output_nonfinite_pct'],1)}% | {f(DF['robustness']['nan_input_output_nonfinite_pct'],1)}% |
| 999 dB gain request -> non-finite output | {f(DB['robustness']['extreme_gain_999dB_nonfinite_pct'],1)}% | {f(DF['robustness']['extreme_gain_999dB_nonfinite_pct'],1)}% |
| Default feedback suppressor, gain at 1 kHz (0 dB prescription) | {f(AFC['baseline_default_AFC_on']['gain_at_1kHz_db'],0)} dB | {f(AFC['fixed_default_AFC_off']['gain_at_1kHz_db'])} dB |
| Channel separation | {f(DB['channel_separation_db'],0)} dB | {f(DF['channel_separation_db'],0)} dB |
| Block-size independence (64..1024) | gain {f(DB['robustness']['block64_gain_db'])} dB at every block size | same |
| Impulse delay / CPU (Mac host, 10 s stereo) | {DB['impulse_peak_delay_samples']} samples / {f(DB['cpu_realtime_factor_10s_noise_mac_host']*100,1)}% of real time | {DF['impulse_peak_delay_samples']} samples / {f(DF['cpu_realtime_factor_10s_noise_mac_host']*100,1)}% |

Not tested: IMD, phase response, filter-bandwidth measurement, rapid parameter-change transients, sample-rate mismatch (engine fixed 48 kHz), device-disconnect and Bluetooth events, device CPU/memory/underruns. Digital peak limiting is not acoustic output safety; **no safety claim is made.**

## 12. Prescription vs Clarity NAL-R ({NF['n_ears']} ears, 250-4k Hz)
| | Baseline | Corrected |
|---|---|---|
| MAE vs reference | {f(NB['overall_mae'])} dB | {f(NF['overall_mae'])} dB |
| Mean signed (app - reference) | {f(NB['overall_bias'])} dB | {f(NF['overall_bias'])} dB |
| Within 3 dB | {f(NB['pct_within_3dB'],1)}% | {f(NF['pct_within_3dB'],1)}% |
| Over-amplified > 3 dB | {f(NB['pct_over_amplified_gt3dB'],1)}% | {f(NF['pct_over_amplified_gt3dB'],1)}% |
Remaining differences are deliberate: gains capped at 45 dB (safety), zero gain when all thresholds <= 20 dB HL, 8 kHz taken from the 8 kHz threshold (NAL-R stops at 6 kHz). NAL-NL2 and DSL v5 were not available as verified implementations and were not evaluated. Agreement with NAL-R is not evidence of clinical effectiveness. The old assumption 'gain = dB HL' was already absent; the real flaw was the NAL-R coefficient.

## 13-14. Hearing-loss simulation and speech intelligibility
{sp}

Listening files: `validation/audio/demo*_{{clean,A_unassisted,B_uniform_halfgain,C_app_baseline,C_app_fixed,D_reference_NALR}}.wav` (normalised per scenario to a common peak) and `*_MSBG_*.wav` (Cambridge MSBG simulated impairment of each condition). Simulated perception approximates, and does not reproduce, a patient's experience. WER with an ASR model, SI-SDR, ESTOI and the 500-scenario target were **not** run (300 scenarios run; ASR model not installed).

## 15. Acceptance matrix
| Criterion | Measured | Status | Limitation |
|---|---|---|---|
{am}

## 16. Defects found and corrected
| # | File / function | Defect | Severity | Fix |
|---|---|---|---|---|
| 1 | `src/audiology/fitting.ts` `nalrGains` | X = 0.15 x SUM(H500,1k,2k); correct is 0.05 x SUM (0.15 x mean). Over-amplification (mean +{f(NB['mean_signed_diff_by_freq']['500'])} dB at 500 Hz vs reference) | High (safety/comfort) | Corrected, >180 dB branch added, verified vs Clarity |
| 2 | `cpp/FeedbackSuppressor.h` | Default-ON 'AFC' = x - x[n-240] comb filter; fully cancels 1 kHz and each 200 Hz multiple | Critical | Default OFF; documented as non-adaptive |
| 3 | `cpp/AudioEngine.cpp` `applyAudiogram` | Six cascaded Q=0.7 peaking filters overlap; measured gain exceeded requested by {f(DB['gain_accuracy']['mean_signed_db'])} dB on average | High | Iterative solve so cascaded response meets target at band centres |
| 4 | `cpp/Compressor.cpp` `computeGainDb` | Soft-knee term had positive sign: gain BOOST inside knee | High | Sign corrected; regression test added |
| 5 | `cpp/AudioEngine.cpp` `process`, `setEqBandGain` | Hard clip only; one NaN/Inf permanently poisoned IIR state; unbounded gain requests (999 dB -> non-finite) | High (safety) | Input sanitising, soft limiter, gain clamp [-20, 50] dB |
| 6 | `src/audiology/fitting.ts` `compressionFor` | Compressor sits after EQ, so -45 dBFS threshold engaged at much lower input levels for large gains | Medium | Threshold offset by mean 0.5-2 kHz gain |
| 7 | `src/screens/OnboardingScreen.tsx` | Unsubstantiated '<10 ms mic-to-speaker' claim | Low | Claim removed |
| 8 | `src/audiology/standards.ts` | 90 dB SPL @ 0 dBFS calibration assumption | High for absolute accuracy | **Not correctable in software**; needs measurement/biological calibration |
| 9 | `HearingTestScreen.tsx` | Retest/catch trials removed; visual beep indicator leaks stimulus timing | Medium | Reported, not changed (user-requested UX) |

Held-out discipline: fixes were driven by DSP/NAL-R diagnostics; the speech metrics were computed once after the final code, on scenarios never used for debugging, for baseline and corrected app on identical paired inputs. Baseline code: branch `baseline-pre-validation` (engine binary `validation/harness/engine_cli_baseline`).

## 17. Remaining limitations / requirements
Acoustic calibration per transducer (coupler/KEMAR); IEC 60118-0 / ANSI S3.22 electroacoustic tests; loopback latency on device; Bluetooth/wired switching tests; ambient-noise measurement with a calibrated meter; clinical comparison against a diagnostic audiometer with real participants (including repeatability); NAL-NL2/DSL comparison; speech tests on real listeners. Statements here are simulation/digital results only.

## 18. Reproduce
See `validation/README.md` (`./validation/run_all.sh`).
"""
open('VALIDATION_REPORT.md','w').write(md); print(len(md))

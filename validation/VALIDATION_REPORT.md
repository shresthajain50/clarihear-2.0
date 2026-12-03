# ClariHear - Simulation-Based Validation Report

Generated 2026-12-03. Every number below is read from `validation/results/*.json`, produced by the scripts in `validation/`. **This is not clinical validation. No human participants, calibrated acoustic equipment or physical devices were used.**

## 1. Executive summary
* The app's **real** code was exercised: the TypeScript Hughson-Westlake threshold routine (`src/audiology`) via virtual patients, and the real C++ DSP engine (`cpp/`) compiled into an offline harness.
* The audit found **six implementation defects** (section 18); the three most serious were a NAL-R coefficient error (X = 0.15 x SUM instead of 0.05 x SUM; prescriptions were on average 3.23 dB above the Clarity reference at 1 kHz), a default-on 'feedback suppressor' that cancels 1 kHz completely (-197 dB), and cascaded EQ overlap causing 9.09 dB mean gain overshoot. All were corrected; baseline preserved on git branch `baseline-pre-validation`.
* Speech (HASPI/HASQI, 300 paired scenarios): the corrected app improves on unassisted listening (dHASPI 0.059) and on the baseline app, which was actually **worse than no amplification** (dHASPI -0.134). The corrected app is still **below the reference NAL-R** (dHASPI -0.029, dHASQI -0.067); the gap was not investigated further (candidates: 45 dB gain cap, compression, 6-band EQ resolution).
* Threshold estimation (simulated, ideal patient): MAE 0.00 dB; realistic patient: MAE 4.93 dB with a systematic **+4.72 dB** bias (thresholds read too high).
* The largest unresolved risk: **absolute level calibration is unverified.** A +/-10 dB earphone-calibration error produces a 9.94 dB MAE and reduces WHO-grade classification accuracy from 95.5% to 46.0%.

## 2. Application architecture (as audited)
React Native 0.74 (iOS). Test: `HearingTestScreen.tsx` -> `audiometry.ts` (modified Hughson-Westlake, 5 dB steps, start 30 dB HL) -> native `playTone` (AVAudioEngine, 30 ms raised-cosine ramps). Mapping `standards.ts`: dB HL -> dBFS using ISO 389-2 ER-3A RETSPL and an **assumed** 90 dB SPL at 0 dBFS / 50% volume. Fitting: `fitting.ts` NAL-R + compression; engine: 6 peaking biquads (Q=0.7) -> compressor -> master volume -> limiter, per ear, 48 kHz. No ML model exists (source search), so section 9 is N/A.

## 3-4. Objectives, methodology, references
Virtual-patient testing of the threshold algorithm; objective DSP measurement; NAL-R benchmark (Clarity `NALR`, pyclarity 0.9.0); HASPI v2 / HASQI v2 (Clarity implementations, impairment modelled internally, applied to processed audio, not after the simulator); MSBG simulator used only to render listening files. References: ASHA 2005 manual pure-tone threshold audiometry (asha.org/policy/gl2005-00014); ISO 8253-1; ISO 389-2; WHO World Report on Hearing 2021 (grades); Byrne & Dillon 1986 (NAL-R); Kates & Arehart HASPI/HASQI; Clarity toolkit github.com/claritychallenge/clarity; NHANES 2017-2018 AUX_J (wwwn.cdc.gov/Nchs/Nhanes/2017-2018/AUX_J.htm); LibriSpeech (openslr.org/12). IEC 60118-0 / ANSI S3.22 were **not** executed (require electroacoustic hardware).

## 5-6. Datasets
* **Synthetic**: 11388 in-range threshold measurements from 1,048 reproducible profiles (seeded; normal, mild-profound, flat/sloping/high/low/mid-frequency, noise notch, unilateral, asymmetric, mixed, beyond-range).
* **NHANES 2017-2018 AUX_J** (CDC, public domain): ages 6-19 and 70+; codes 666 = no response (kept, treated as beyond range), 888 = could not obtain and missing (ears dropped). 5,189 ears kept, 1,073 dropped. NHANES has no 250 Hz: that band is excluded from NHANES metrics (not fabricated). 125/3000/6000 Hz are not supported by the app and were not simulated.
* **Speech**: first ~60 MB of LibriSpeech dev-clean (8 speakers after dropping truncated files). Noise synthesised (babble from other speakers, pink, low-pass 'traffic', low-frequency 'fan'). MUSAN, DNS-Challenge, Clarity speech data and Indian-English corpora were **not used** (size/time); this is a limitation.
Synthetic and NHANES results are reported separately. Real audiograms used as simulator inputs are not patient validation.

## 7-8. Hearing-test accuracy (simulated)
Patient models: **A** deterministic (responds iff level >= threshold); **B** realistic: logistic psychometric function (2 dB scale), 3% guess rate, 3% lapse + 0.04%/trial fatigue, 1% accidental press, lognormal reaction time with 1.6 s window, assumed low-frequency masking shift (+4/+3/+1 dB at 250/500/1k Hz); **C** deterministic with an unmodelled calibration offset of -10/+10 dB. All parameters are assumptions documented in `run_threshold.js`.

| Run | Set | n | MAE | RMSE | Bias | Median | P95 | <=5 dB % | <=10 dB % | WHO grade acc % | Screen PTA>=20 sens/spec | PTA>=35 sens/spec |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A_ideal | synthetic | 11388 | 0.00 | 0.00 | 0.00 | 0.0 | 0.0 | 100.0 | 100.0 | 95.5 | 100.0/100.0 | 99.6/100.0 |
| A_ideal | nhanes | 25240 | 0.00 | 0.00 | 0.00 | 0.0 | 0.0 | 100.0 | 100.0 | 99.2 | 100.0/100.0 | 99.7/100.0 |
| B_realistic | synthetic | 11388 | 4.93 | 5.95 | 4.72 | 5.0 | 10.0 | 81.0 | 99.0 | 77.4 | 100.0/74.5 | 99.8/87.5 |
| B_realistic | nhanes | 25240 | 4.37 | 5.38 | 4.00 | 5.0 | 10.0 | 87.3 | 99.3 | 88.0 | 99.9/93.2 | 100.0/95.8 |
| B_realistic_seed2 | synthetic | 11388 | 4.94 | 5.96 | 4.74 | 5.0 | 10.0 | 80.7 | 99.1 | 76.1 | 100.0/74.2 | 99.8/86.5 |
| B_realistic_seed2 | nhanes | 25240 | 4.33 | 5.34 | 3.97 | 5.0 | 10.0 | 87.6 | 99.5 | 88.6 | 99.9/93.5 | 100.0/95.9 |
| C_cal_m10 | synthetic | 11388 | 9.87 | 9.90 | 9.87 | 10.0 | 10.0 | 2.7 | 100.0 | 48.2 | 100.0/60.0 | 100.0/65.1 |
| C_cal_m10 | nhanes | 25240 | 9.96 | 9.97 | 9.96 | 10.0 | 10.0 | 0.9 | 100.0 | 68.4 | 100.0/78.5 | 100.0/90.3 |
| C_cal_p10 | synthetic | 11388 | 9.94 | 9.96 | -9.94 | 10.0 | 10.0 | 1.1 | 100.0 | 46.0 | 76.1/100.0 | 69.4/100.0 |
| C_cal_p10 | nhanes | 25240 | 9.49 | 9.65 | -9.49 | 10.0 | 10.0 | 8.6 | 100.0 | 80.1 | 69.0/100.0 | 58.7/100.0 |

By frequency, realistic patient:

| Freq | Synthetic MAE | Synthetic bias | NHANES MAE |
|---|---|---|---|
| 250 Hz | 7.35 | 7.26 | n/a (not measured by NHANES) |
| 500 Hz | 6.44 | 6.34 | 6.42 |
| 1000 Hz | 4.58 | 4.43 | 4.52 |
| 2000 Hz | 3.57 | 3.29 | 3.55 |
| 4000 Hz | 3.66 | 3.36 | 3.65 |
| 8000 Hz | 3.70 | 3.34 | 3.62 |

Worst categories (synthetic, realistic MAE / bias / within 5 dB):

| Category | MAE | Bias | <=5 dB % |
|---|---|---|---|
| out_of_range | 5.96 | 5.78 | 71.5 |
| profound/sloping | 5.68 | 5.68 | 71.6 |
| profound/mid_freq | 5.52 | 5.10 | 77.1 |
| severe/high_freq | 5.50 | 5.40 | 74.0 |
| severe/mid_freq | 5.47 | 5.42 | 75.7 |
| profound/high_freq | 5.43 | 5.32 | 76.3 |
| severe/sloping | 5.39 | 5.30 | 75.1 |
| moderate/flat | 5.21 | 5.07 | 77.4 |

Out-of-range (truth above the {75,80} dB HL presentation ceiling) are scored separately: no-response flagged in 100.0% (ideal), 99.2% (realistic, synthetic), 99.3% (NHANES). Test completion 100% (every run terminates). Mean stimuli per ear (realistic synthetic): 63.3. Same-profile reproducibility across seeds: 92.0% of thresholds agree within 5 dB. Confusion matrices: `dashboard.html`.

**Protocol audit vs ASHA 2005 / ISO 8253-1.** Conforms: 1-s tones with 30 ms ramps, random 0.6-1.5 s gaps, 10 dB down / 5 dB up, 2-response ascending criterion, independent ears, order 1k->2k->4k->8k->500->250. Deviates: 1 kHz retest and catch trials were **removed for speed** (user request), so inconsistency flags in the report cannot trigger; tone 1 s (ISO minimum) rather than 1-2 s; no 3k/6k inter-octave testing; no masking; room-noise check is an uncalibrated microphone heuristic. The visual 'beep playing' indicator lets a user respond to the screen instead of sound and **invalidates thresholds**; it should be removed for a scored test. The +bias is inherent to requiring two ascending responses; it was reported, not tuned away.

**dBFS / dB SPL / dB HL.** Conversion is dBFS = HL + RETSPL - 90. The 90 dB SPL at 0 dBFS (50% volume) is unjustified for any particular earphone; volume percentage is not a physical level. Results are therefore *relative, uncalibrated estimates*, not dB HL. Validated digitally: arithmetic of the conversion, tone ramps, ear routing in code. Requires external measurement: SPL at the eardrum/coupler per earphone, system-volume mapping.

## 9. ML model
None present; voice training not needed for the implemented DSP. N/A.

## 10-11. Amplification engine (real C++ engine, offline harness) - before vs after
| Metric | Baseline | Corrected |
|---|---|---|
| Gain error at band centres, mean abs (480 measurements, -60 dBFS) | 9.40 dB | 0.18 dB |
| p95 / max abs error | 24.26 / 34.58 dB | 0.52 / 8.30 dB |
| Within 1 dB | 17.7% | 95.6% |
| THD 1 kHz (-60 dBFS, 30 dB gain) | 0.00036% | 0.00003% |
| Clipped samples (0 dBFS in, 45 dB gain) | 84.4% | 0.0% |
| NaN in input -> non-finite output | 97.9% | 0.0% |
| 999 dB gain request -> non-finite output | 100.0% | 0.0% |
| Default feedback suppressor, gain at 1 kHz (0 dB prescription) | -197 dB | -1.47 dB |
| Channel separation | 227 dB | 209 dB |
| Block-size independence (64..1024) | gain 33.73 dB at every block size | same |
| Impulse delay / CPU (Mac host, 10 s stereo) | 2 samples / 1.1% of real time | 1 samples / 0.8% |

Not tested: IMD, phase response, filter-bandwidth measurement, rapid parameter-change transients, sample-rate mismatch (engine fixed 48 kHz), device-disconnect and Bluetooth events, device CPU/memory/underruns. Digital peak limiting is not acoustic output safety; **no safety claim is made.**

## 12. Prescription vs Clarity NAL-R (2606 ears, 250-4k Hz)
| | Baseline | Corrected |
|---|---|---|
| MAE vs reference | 6.54 dB | 1.15 dB |
| Mean signed (app - reference) | 3.57 dB | -0.89 dB |
| Within 3 dB | 36.8% | 88.3% |
| Over-amplified > 3 dB | 44.8% | 0.0% |
Remaining differences are deliberate: gains capped at 45 dB (safety), zero gain when all thresholds <= 20 dB HL, 8 kHz taken from the 8 kHz threshold (NAL-R stops at 6 kHz). NAL-NL2 and DSL v5 were not available as verified implementations and were not evaluated. Agreement with NAL-R is not evidence of clinical effectiveness. The old assumption 'gain = dB HL' was already absent; the real flaw was the NAL-R coefficient.

## 13-14. Hearing-loss simulation and speech intelligibility
| Condition | HASPI mean [95% CI] | HASQI mean [95% CI] | Mean output level (dBFS) | Clipped samples % |
|---|---|---|---|---|
| A Unassisted | 0.573 [0.534, 0.613] | 0.278 [0.255, 0.301] | -32.8 | 0.00 |
| B Uniform half-gain | 0.654 [0.615, 0.695] | 0.344 [0.320, 0.368] | -15.2 | 4.71 |
| C App (baseline, AFC default on) | 0.439 [0.404, 0.474] | 0.192 [0.177, 0.208] | -17.8 | 2.90 |
| C App (corrected) | 0.631 [0.592, 0.671] | 0.397 [0.370, 0.426] | -28.5 | 0.00 |
| D Reference NAL-R | 0.660 [0.621, 0.697] | 0.463 [0.429, 0.499] | -20.4 | 2.24 |

Paired differences (mean [95% bootstrap CI], same scenarios):

| Comparison | dHASPI | dHASQI |
|---|---|---|
| C_app_baseline - A_unassisted | -0.134 [-0.156, -0.112] | -0.086 [-0.096, -0.076] |
| C_app_fixed - A_unassisted | 0.059 [0.046, 0.073] | 0.119 [0.104, 0.134] |
| C_app_baseline - B_uniform_halfgain | -0.216 [-0.237, -0.196] | -0.152 [-0.165, -0.138] |
| C_app_fixed - B_uniform_halfgain | -0.023 [-0.033, -0.014] | 0.053 [0.047, 0.060] |
| C_app_baseline - D_reference_NALR | -0.222 [-0.242, -0.203] | -0.271 [-0.297, -0.247] |
| C_app_fixed - D_reference_NALR | -0.029 [-0.037, -0.021] | -0.067 [-0.079, -0.055] |
| C_app_fixed - C_app_baseline | 0.193 [0.173, 0.212] | 0.205 [0.188, 0.222] |

Scenarios: 300 (patients 30, 4 noise types, SNR -5..+20 dB) x 5 conditions. Correlation between HASPI gain and loudness gain (corrected app vs unassisted): r = 0.35 (a high value means improvement tracks added loudness, i.e. audibility, which is the intended mechanism for sensorineural loss but not proof of clarity gain).

By severity (HASPI):

| PTA4 band | A Unassisted | B Uniform half-gain | C App (baseline, AFC default on) | C App (corrected) | D Reference NAL-R |
|---|---|---|---|---|---|
| mild(<35) | 0.669 | 0.701 | 0.534 | 0.695 | 0.703 |
| moderate(35-50) | 0.517 | 0.586 | 0.303 | 0.572 | 0.620 |
| mod-severe(50-65) | 0.405 | 0.610 | 0.305 | 0.540 | 0.599 |
| severe+(>=65) | 0.267 | 0.519 | 0.256 | 0.436 | 0.531 |

By SNR (HASPI):

| SNR | A Unassisted | B Uniform half-gain | C App (baseline, AFC default on) | C App (corrected) | D Reference NAL-R |
|---|---|---|---|---|---|
| -5 | 0.272 | 0.294 | 0.199 | 0.295 | 0.298 |
| 0 | 0.431 | 0.484 | 0.309 | 0.468 | 0.486 |
| 5 | 0.632 | 0.729 | 0.438 | 0.700 | 0.738 |
| 10 | 0.726 | 0.835 | 0.587 | 0.808 | 0.849 |
| 20 | 0.802 | 0.930 | 0.659 | 0.886 | 0.931 |

Listening files: `validation/audio/demo*_{clean,A_unassisted,B_uniform_halfgain,C_app_baseline,C_app_fixed,D_reference_NALR}.wav` (normalised per scenario to a common peak) and `*_MSBG_*.wav` (Cambridge MSBG simulated impairment of each condition). Simulated perception approximates, and does not reproduce, a patient's experience. WER with an ASR model, SI-SDR, ESTOI and the 500-scenario target were **not** run (300 scenarios run; ASR model not installed).

## 15. Acceptance matrix
| Criterion | Measured | Status | Limitation |
|---|---|---|---|
| Deterministic simulated threshold MAE <= 5 dB | 0.00 dB (synthetic), 0.00 dB (NHANES) | **PASS** | Simulation only; transducer calibration not modelled |
| Deterministic thresholds within +/-5 dB >= 95% | 100.0% | **PASS** | Simulation only |
| Realistic-patient MAE (informational; bias) | MAE 4.93 dB, bias +4.72 dB, 81.0% within 5 dB | **INFO** | Depends on assumed patient noise/masking model |
| Digital gain error in passbands <= 1 dB (95th pct) | mean 0.18, p95 0.52, max 8.30 dB; 95.6% within 1 dB (baseline mean 9.40 dB) | **PASS** | Max error occurs at extreme multi-band 45 dB prescriptions (filter-gain ceiling) |
| Digital clipping: zero clipped samples | 0.00% clipped, peak 0.980 FS (baseline 84.4%) | **PASS** | Digital peak limiting only; not acoustic output safety |
| Linear-region THD < 1% | 0.00003% (1 kHz, -60 dBFS) | **PASS** | Single test frequency/level |
| End-to-end acoustic latency < 10 ms | Algorithmic delay of DSP chain: ~1 samples (0.02 ms) from impulse test; microphone-to-ear latency not measurable without hardware | **NOT TESTED** | Needs loopback measurement on device; iOS buffer/hardware latency excluded |
| No unintended L/R channel mixing | 209 dB separation (left-only input) | **PASS** | Digital path only |
| Failure handling: no uncontrolled amplification / NaN | NaN->0.0% non-finite, 999 dB gain peak 0.98 (baseline NaN->97.9%) | **PASS** | Software only; device disconnect, Bluetooth drop, mic loss NOT TESTED |
| Test reproducibility (same seed) | deterministic: identical output by construction (seeded PRNG); different seeds: 92.0% of thresholds within 5 dB | **PASS** | Simulated patient only |
| Speech intelligibility (HASPI) improves over unassisted | corrected app - unassisted: +0.059 [+0.046, +0.073] (95% bootstrap CI); vs reference NAL-R -0.029 [-0.037, -0.021] | **PASS** | Model-based predictor, 8 LibriSpeech speakers, synthetic noise |
| Acoustic calibration (dB HL accuracy) | Unverified: assumes 90 dB SPL @ 0 dBFS, 50% volume. +/-10 dB calibration error => 9.9 dB MAE | **NOT TESTED** | Requires coupler/artificial-ear measurement per transducer |
| Voice-trained ML model | App contains no ML model (verified by source search) | **N/A** | Voice training is unnecessary for the implemented DSP |

## 16. Defects found and corrected
| # | File / function | Defect | Severity | Fix |
|---|---|---|---|---|
| 1 | `src/audiology/fitting.ts` `nalrGains` | X = 0.15 x SUM(H500,1k,2k); correct is 0.05 x SUM (0.15 x mean). Over-amplification (mean +4.66 dB at 500 Hz vs reference) | High (safety/comfort) | Corrected, >180 dB branch added, verified vs Clarity |
| 2 | `cpp/FeedbackSuppressor.h` | Default-ON 'AFC' = x - x[n-240] comb filter; fully cancels 1 kHz and each 200 Hz multiple | Critical | Default OFF; documented as non-adaptive |
| 3 | `cpp/AudioEngine.cpp` `applyAudiogram` | Six cascaded Q=0.7 peaking filters overlap; measured gain exceeded requested by 9.09 dB on average | High | Iterative solve so cascaded response meets target at band centres |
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

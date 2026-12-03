# Real audiograms vs. the app's engine: record and fix

**Data (real, public):** CDC NHANES pure-tone audiometry, US adults. 2015-16 (AUX_I): 8,589 ears, 42,522 thresholds (held-out; the estimator was not tuned on it). 2017-18 (AUX_J): 5,189 ears, 25,240 thresholds. Bands 500 Hz–8 kHz (NHANES has no 250 Hz). Ears whose audiogram is beyond the app's 80 dB HL ceiling are excluded from the error figures.

**Method:** each real audiogram is the "true" threshold of a virtual listener (logistic psychometric function, lapses/guesses/false presses, ambient-noise masking). The app's real test code measures it. The measured thresholds go through the app's real NAL-R fitting. Compared with the real audiogram (thresholds, PTA4 WHO grade) and with the gains prescribed from the real audiogram.

**Limit (important):** only the audiograms are real. The listener's *responses* are simulated. No public dataset holds real app-style response data. These results show the algorithm is right under a plausible listener model, not that it is clinically accurate. Real earphone calibration and volunteers are still needed (see VALIDATION_PROTOCOL.md).

## Discrepancy found
The original estimator (lowest level with 2 ascending responses) read **about 4 dB too high** (bias +4.1 dB on both datasets) and misclassified about 12–16% of ears' WHO grade.

## Fix
`src/audiology/audiometry.ts`: after the Hughson-Westlake run, a maximum-likelihood fit of a logistic psychometric function to all presentations (generic values: slope 2.5 dB, 3% guess, 3% lapse), rounded to the 5 dB clinical grid, bounded to [rule−10, rule]. Parameters were not tuned to the simulator.

## Results (realistic listener)
| Dataset | Version | Threshold MAE | Bias | ±5 dB | PTA4 WHO grade exact | NAL-R gain MAE (within 3 dB) |
|---|---|---|---|---|---|---|
| 2015-16 (held-out) | before | 4.34 | +4.10 | 87.6% | 84.1% | 1.56 dB (86.6%) |
| 2015-16 (held-out) | **after** | **2.40** | +1.65 | **97.1%** | **93.7%** | **0.77 dB (94.9%)** |
| 2017-18 | before | 4.36 | +4.03 | 87.4% | 88.0% | 1.15 dB (89.7%) |
| 2017-18 | **after** | **2.42** | +1.60 | **96.9%** | **94.8%** | **0.61 dB (95.9%)** |

WHO grade was within one grade for 100% of ears in all cases. Worst-case gain errors still reach about 12–13 dB for a few ears.

## Known trade-off / remaining
- A perfectly consistent (non-random) listener now reads about 2.4 dB low (all still within ±5 dB); real listeners are not deterministic.
- Remaining +1.6 dB bias is mostly the simulated ambient-noise masking and lapses.
- No 250 Hz real data; no hardware calibration; no real response data.

Raw per-ear/per-frequency records: `results/real_record_{I,J}_{base,ml}.csv` (real vs app threshold). Reproduce: `PROFILES=data/profiles_J.json node run_threshold.js realistic 0 1 results/real_J.ml.json; python real_compare.py J ml; node real_gain_compare.js J ml` (profiles: `python gen_real.py AUX_J data/profiles_J.json`).

# Pilot validation protocol: app vs. clinical audiogram

**Aim:** estimate agreement between ClariHear thresholds and a clinical pure-tone audiogram. A small pilot (n=10–30). It does NOT establish diagnostic accuracy.

**Before starting:** ethics approval/consent as required locally (a university or hospital IRB; a clinic partner can provide it); calibrate the earphones (CALIBRATION.md); recruit adults 18+ with a spread of hearing (normal to moderate/severe). Include a few people with known hearing loss. Exclude active ear infection/wax (check with otoscopy at the clinic).

**Procedure (per participant, same day, same earphone type where possible):**
1. Informed consent; record age, sex, known hearing history, an anonymous ID (no names).
2. Clinical audiogram by a licensed audiologist (air conduction, 250–8000 Hz, both ears).
3. Quiet room (<35 dBA if possible). ClariHear test with the calibrated earphones; counterbalance the order (half app-first).
4. Repeat the app test after >=1 week for a subset (test-retest).
5. Fill `validation/clinical_data_template.csv` (one row per participant/ear/frequency: `id,ear,freq_hz,clinical_db_hl,app_db_hl,app_retest_db_hl`). Use 85 for no response.

**Analyse:** `python3 validation/compare_clinical.py your_data.csv` -> prints MAE, bias, % within ±5 and ±10 dB, Bland-Altman limits, per-frequency results, and PTA4 WHO-grade agreement (Cohen's kappa), test-retest ICC-like MAE, plus an automatic verdict.

**Suggested acceptance (stated in advance):** MAE <= 7 dB; >=80% of thresholds within ±10 dB; PTA4 WHO-grade agreement >=80% (kappa >=0.6); |bias| <= 5 dB; test-retest within ±5 dB for >=80%. Meeting these supports use as a *screening aid* only, not diagnosis.

**Limits:** small samples give wide confidence intervals; one earphone model; not a regulatory submission (FDA/CE/CDSCO require their own process).

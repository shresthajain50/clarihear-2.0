# ClariHear validation suite
Simulation-based validation of the hearing test, NAL-R prescription and the real C++ DSP engine. **Not clinical validation.**
* Run everything: `./validation/run_all.sh`  (needs Python 3, Node, clang++, internet for NHANES / LibriSpeech)
* Dashboard: `validation/dashboard.html` (static; generated from `results/*.json`)
* Report: `validation/VALIDATION_REPORT.md`; raw data: `validation/results/` (JSON/CSV); listening files: `validation/audio/`
* Layout: `gen_profiles.py` (virtual patients, NHANES), `run_threshold.js` (runs the app's real `audiometry.ts`), `harness/engine_cli.cpp` (real engine, offline), `dsp_tests.py`, `benchmark_nalr.py` (Clarity NAL-R), `speech_eval.py` (HASPI/HASQI, MSBG), `afc_test.py`.
* Baseline (pre-fix) code: git branch `baseline-pre-validation`; its engine binary is `harness/engine_cli_baseline`.
* Regression tests: `cpp/test/dsp_test.cpp` (now 11 tests incl. NaN safety, knee sign, cascaded gain accuracy).

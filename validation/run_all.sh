#!/usr/bin/env bash
# Reproduce the full validation. Run from the repo root:  ./validation/run_all.sh
set -e
cd "$(dirname "$0")"
[ -d .venv ] || { python3 -m venv .venv; .venv/bin/pip install numpy scipy matplotlib pandas pyreadstat soundfile pystoi pyclarity; }
PY=.venv/bin/python
# data
[ -f data/AUX_J.xpt ] || curl -sO --output-dir data https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/AUX_J.xpt
if [ -z "$(find data/libri -name '*.flac' 2>/dev/null | head -1)" ]; then
  mkdir -p data/libri; curl -sL https://www.openslr.org/resources/12/dev-clean.tar.gz | head -c 60000000 | tar -xz -C data/libri 2>/dev/null || true
fi
# build real app code + engine harness
(cd .. && npx tsc src/audiology/standards.ts src/audiology/audiometry.ts src/audiology/fitting.ts --outDir validation/build --module commonjs --target es2019 --skipLibCheck)
(cd harness && clang++ -std=c++17 -O2 -I ../../cpp ../../cpp/BiquadFilter.cpp ../../cpp/Compressor.cpp ../../cpp/AudioEngine.cpp engine_cli.cpp -o engine_cli)
# C++ unit/regression tests
clang++ -std=c++17 -O2 -I ../cpp ../cpp/BiquadFilter.cpp ../cpp/Compressor.cpp ../cpp/AudioEngine.cpp ../cpp/test/dsp_test.cpp -o /tmp/dsp_test && /tmp/dsp_test
$PY gen_profiles.py
for cfg in "ideal 0 1 A_ideal" "realistic 0 1 B_realistic" "realistic 0 2 B_realistic_seed2" "ideal -10 1 C_cal_m10" "ideal 10 1 C_cal_p10"; do set -- $cfg; node run_threshold.js $1 $2 $3 results/thr_$4.json; done
$PY analyze_threshold.py
node get_gains.js results/gains_fixed.json
$PY benchmark_nalr.py fixed
$PY dsp_tests.py fixed
$PY afc_test.py
$PY speech_eval.py 20 10 && $PY analyze_speech.py
$PY build_report.py && $PY build_markdown.py
echo "Open validation/dashboard.html  and  validation/VALIDATION_REPORT.md"
# NOTE: baseline results (gains_baseline.json, *_baseline.*) were produced from git branch baseline-pre-validation.

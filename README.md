# ClariHear 2.0

A React Native hearing-assistance app. It runs a pure-tone hearing test on your earphones, turns the result into an audiogram, computes a NAL-R hearing-aid prescription, and applies it to live microphone audio through a real-time C++ DSP engine.

> **ClariHear is a screening and assistance aid, not a medical device.** Earphones are not calibrated by default, so dB HL values are estimates. It has not been clinically validated. See [Validation status](#validation-status).

## How it works

```
Onboarding → Hearing test (both ears) → Audiogram report → NAL-R fitting → Live DSP (mic → earphones)
```

1. **Hearing test** ([src/audiology/audiometry.ts](src/audiology/audiometry.ts)): a Hughson-Westlake pure-tone procedure following ASHA and ISO 8253-1, covering the WHO grading frequencies. It includes a room-noise check, catch trials, a 1 kHz retest, and an "I don't hear it" button. A maximum-likelihood refinement on the 5 dB clinical grid reduces threshold bias.
2. **Audiogram and report**: thresholds are plotted per ear and graded using WHO hearing-loss categories ([src/audiology/standards.ts](src/audiology/standards.ts)).
3. **Fitting** ([src/audiology/fitting.ts](src/audiology/fitting.ts)): NAL-R gains per band, plus compression parameters.
4. **Real-time DSP** ([cpp/](cpp/)): shared C++17 engine with a 6-band biquad EQ, a wide-dynamic-range compressor, a soft limiter, NaN protection and a feedback suppressor. It is exposed to JS through a JSI module.

The test requires connected wired or Bluetooth earphones.

## Repository layout

| Path | What's there |
|---|---|
| `src/` | React Native UI (TypeScript): screens, components, audiology logic, native bridge |
| `src/audiology/` | Test protocol, NAL-R fitting, clinical constants |
| `cpp/` | C++17 DSP engine (`AudioEngine`, `BiquadFilter`, `Compressor`, `FeedbackSuppressor`), JSI bindings, and unit tests in `cpp/test/` |
| `ios/` | Xcode project, CoreAudio player, native module and JSI glue |
| `android/` | Android project scaffold |
| `ClarihearDSP.podspec` | CocoaPods spec that builds the shared C++ core for iOS |
| `validation/` | Simulation-based validation suite, reports and calibration procedure |

## Getting started

### Prerequisites

- Node.js 18+ and npm
- macOS with Xcode and CocoaPods for iOS builds
- `clang++` (included with the Xcode command-line tools) to run the DSP tests

### Install and run (iOS)

```sh
git clone https://github.com/shresthajain50/clarihear-2.0.git
cd clarihear-2.0
npm install
cd ios && pod install && cd ..
npm start            # Metro bundler
npm run ios          # in a second terminal
```

For realistic testing, use a physical iPhone with earphones. The simulator has no meaningful audio routing or microphone path.

You can also open `ios/ClariHear.xcworkspace` in Xcode and run from there.

### Tests

```sh
npm test             # Jest

# C++ DSP regression tests (11 tests, including NaN safety and compressor knee)
clang++ -std=c++17 -O2 -I cpp \
  cpp/BiquadFilter.cpp cpp/Compressor.cpp cpp/AudioEngine.cpp \
  cpp/test/dsp_test.cpp -o /tmp/dsp_test && /tmp/dsp_test
```

## Validation status

The [validation suite](validation/README.md) runs the app's real test and fitting code and the real C++ engine against virtual patients and real public data. Run it with `./validation/run_all.sh`.

| Area | Result (simulation) |
|---|---|
| Threshold accuracy on 8,589 real NHANES ears (2015-16, held out) | MAE 2.4 dB, bias +1.65 dB (was +4.1 dB), 97% within ±5 dB |
| WHO grade (PTA4) exact match | 93.7% (100% within one grade) |
| NAL-R gain error vs. gains from the real audiogram | 0.77 dB mean |
| Speech-in-noise (HASPI), modeled impaired listener | +0.059 on a 0–1 score |
| Engine gain accuracy / clipping | 0.18 dB error / 0% clipped samples |

Eight bugs found by the suite are fixed (NAL-R coefficient, EQ band overlap, compressor sign and threshold, NaN handling, clipping, and others). Details are in [validation/VALIDATION_REPORT.md](validation/VALIDATION_REPORT.md), with a plain-language summary in [validation/SIMPLE_REPORT.md](validation/SIMPLE_REPORT.md).

**What this does not show:** only the audiograms are real. Listener responses are simulated, and there has been no testing on real earphones or with real people.

### Known limitations

- **Earphone calibration is assumed** (90 dB SPL at full scale, 50% volume). Measure real hardware using [validation/CALIBRATION.md](validation/CALIBRATION.md) and set `CAL_DB` in `standards.ts`.
- **Not yet tested on device:** mic-to-ear latency, Bluetooth behavior and disconnects.
- The clinical validation plan is in [validation/VALIDATION_PROTOCOL.md](validation/VALIDATION_PROTOCOL.md).

## Branches

- `main`: current development
- `baseline-pre-validation`: code before the validation fixes, kept for before/after comparison
- `clarihear-mvp-rebuild`: earlier, separate rebuild, not merged into `main`

## License

No license file has been added yet.

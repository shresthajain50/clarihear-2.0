# ClariHear: Test Results in Plain Language

All tests used computer simulations (virtual patients and the app's real code). **No real people or real earphones were tested, so none of this is proof the app is clinically safe or accurate.**

## Bottom line
- The software is now mostly correct and safe in simulation. Testing found 8 real bugs, and all 8 are fixed.
- The app still can't be called accurate for real hearing until it is calibrated with real earphones and tested on real people.

## What was tested and how it went

| Question | Result | Meaning |
|---|---|---|
| Does the hearing test find the right thresholds? | 0 dB error for a perfect virtual patient (6,237 ears: 1,048 virtual + 5,189 real-world NHANES audiograms) | The test logic is correct. |
| Same, with a realistic, imperfect patient | About 5 dB error, reading ~4.7 dB too high; 81% within 5 dB | Expected for a fast test; consistent with a shortened protocol. |
| Does the amplifier give the gain it should? | Average error 0.18 dB (was 9.4 dB) | Fixed. |
| Does it distort or clip? | 0% clipped samples (was 84%); distortion 0.00003% | Fixed. |
| Left and right ears kept separate? | Yes, 209 dB separation | Pass. |
| Does bad input (NaN or huge gain) break it? | No, now handled (it used to silence the output) | Fixed. |
| Does it help understanding speech in noise? | Yes: +0.059 on a 0–1 intelligibility score (95% CI +0.046 to +0.073). The old version made it worse (−0.134) | Helps, but trails the reference prescription (NAL-R) by 0.029. |
| Does the prescription match the standard (NAL-R)? | Average difference 1.15 dB | Close match. |
| Is the sound level actually right in dB HL? | **NOT TESTED** | Needs real earphones and measuring equipment. A ±10 dB calibration error causes about 10 dB error. |
| Delay from mic to ear (<10 ms)? | **NOT TESTED** | Needs the phone. I removed the "<10 ms" claim from the app. |
| Bluetooth and disconnect behaviour? | **NOT TESTED** | Needs real devices. |
| Voice-trained AI model? | Not applicable | The app has no ML model. |

## Bugs found and fixed
1. **NAL-R formula** had a coefficient 3× too large, so it over-amplified.
2. **Feedback suppressor** was on by default and wiped out 1 kHz. Now off.
3. **EQ filters overlapped**, giving about 9 dB too much gain. Fixed.
4. **Compressor** boosted where it should have reduced, so the sign was wrong. Fixed.
5. **A single bad (NaN) sample** silenced the audio permanently. Fixed.
6. **Extreme gain requests** produced garbage output. Now capped.
7. **Loud sounds hard-clipped** (84% of samples). A soft limiter now prevents it.
8. **Compressor threshold** engaged far too low. Fixed.

## Known weaknesses (not fixed)
- The earphone loudness calibration is an assumption (90 dB SPL at full scale, 50% volume).
- The test dropped its repeat and catch trials for speed, so it can't detect inconsistent answers.
- The on-screen "beep playing" indicator lets users respond to the screen rather than the sound, which can bias results.
- The speech tests used only 8 speakers, synthetic noise, and 300 scenarios.

## Next steps to make it trustworthy
1. Measure the real earphone output with a coupler or sound meter and set the calibration.
2. Restore the catch trials, and consider hiding the beep indicator.
3. Compare the app's thresholds with a professional audiogram on real volunteers.

*Details: `dashboard.html`, `VALIDATION_REPORT.md`. Reproduce with `./validation/run_all.sh`.*

# Earphone calibration (replaces the assumed 90 dB SPL @ 0 dBFS)

Needed: Class 1/2 sound level meter (or measurement mic) + 711 ear simulator/coupler (or a 2 cc coupler for inserts), the exact earphones, an iPhone at the app's test volume (50%).

1. In the app (or `playTone`), play a 1 s tone at **0 dBFS** at each of 250, 500, 1000, 2000, 4000, 8000 Hz, one ear at a time (left and right).
2. Record the measured SPL (dB, Leq, flat/Z-weighting) for each frequency and ear.
3. Set `CAL_DB[i] = measured_SPL - 90` in `src/audiology/standards.ts` (average L/R, or measure each ear separately; check they differ <3 dB).
4. Check that distortion at 80 dB HL is acceptable (use the meter's spectrum, or listen for clipping), and that 0 dBFS is not above ~100 dB SPL (safety: the app never exceeds 80 dB HL).
5. Re-measure after changing the volume, the earphone model or the iOS version. Calibration is valid for that exact earphone model only.
6. Record the date, device, earphones, instrument serial and calibration date in `results/calibration_log.csv`.

Until this is done, all dB HL values are estimates and the app is a screening aid only.

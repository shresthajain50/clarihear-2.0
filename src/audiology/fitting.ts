// ============================================================
//  audiology/fitting.ts — NAL-R prescription (Byrne & Dillon 1986)
//  Insertion gain per band from hearing thresholds, plus WDRC
//  compression settings scaled to loss severity.
// ============================================================
import {Six, pta4} from './standards';
import type {CompressorParams} from '../native/types';

/** NAL-R band constants k(f) for 250, 500, 1k, 2k, 4k, 8k (8k uses the 6k value). */
const K: Six = [-17, -8, 1, -1, -2, -2];
const MAX_GAIN_DB = 45; // feedback / safety ceiling

export function nalrGains(t: Six): Six {
  // Validation fix: X = 0.15 * MEAN(H500,H1k,H2k) = 0.05 * SUM (Byrne & Dillon 1986). The earlier
  // 0.15 * SUM tripled X. Above a 180 dB sum the published/Clarity form is used.
  const sum = t[1] + t[2] + t[3];
  const x = sum <= 180 ? 0.05 * sum : 9 + 0.116 * (sum - 180);
  // Ears with every threshold <= 20 dB HL (WHO 'normal') get no amplification.
  const normal = Math.max(...t) <= 20;
  const g = t.map((h, i) => {
    if (normal) return 0;
    return Math.max(0, Math.min(MAX_GAIN_DB, x + 0.31 * h + K[i]));
  });
  return g.map(v => Math.round(v * 2) / 2) as Six;
}

/**
 * The engine's compressor runs AFTER the EQ, so its threshold is measured on the amplified
 * signal. Validation showed WDRC engaging at very low input levels (e.g. -85 dBFS for a 40 dB
 * gain). The knee is therefore raised by the mean 0.5-2 kHz prescribed gain so compression
 * starts at the intended -45 dBFS INPUT level.
 */
export function compressionFor(t: Six, gains: Six): CompressorParams {
  const g = (gains[1] + gains[2] + gains[3]) / 3;
  const p = pta4(t);
  const ratio = p < 40 ? 1.5 : p < 55 ? 2 : p < 70 ? 2.5 : 3;
  return {thresholdDb: Math.min(-6, -45 + g), ratio, kneeDb: 10, attackMs: 5, releaseMs: 150, makeupGainDb: 0};
}

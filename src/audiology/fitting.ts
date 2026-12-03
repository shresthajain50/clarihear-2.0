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
  const x = 0.15 * (t[1] + t[2] + t[3]);
  const g = t.map((h, i) => {
    const v = x + 0.31 * h + K[i];
    // No amplification where hearing is within normal limits (<= 20 dB HL)
    if (h <= 20) return 0;
    return Math.max(0, Math.min(MAX_GAIN_DB, v));
  });
  return g.map(v => Math.round(v * 2) / 2) as Six;
}

export function compressionFor(t: Six): CompressorParams {
  const p = pta4(t);
  const ratio = p < 40 ? 1.5 : p < 55 ? 2 : p < 70 ? 2.5 : 3;
  return {thresholdDb: -45, ratio, kneeDb: 10, attackMs: 5, releaseMs: 150, makeupGainDb: 0};
}

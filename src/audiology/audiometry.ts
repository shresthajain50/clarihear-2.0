// ============================================================
//  audiology/audiometry.ts — modified Hughson-Westlake procedure
//  (ASHA 2005 / ISO 8253-1): start 40 dB HL, -10 dB after a response,
//  +5 dB after no response (+10 until the first response),
//  threshold = lowest level with 2 responses on ascending runs.
// ============================================================
import {MIN_HL} from './standards';

/**
 * Maximum-likelihood refinement (validation finding: the 2-of-ascending rule reads ~4 dB high
 * against the 50 %-detection point). Fits a logistic psychometric function (slope scale 2.5 dB,
 * guess 3 %, lapse 3 %: generic literature-style values, not tuned to the simulator) to ALL
 * presentations, then rounds to the clinical 5 dB grid. Bounded to [rule-10, rule].
 */
export function refineThreshold(h: Array<[number, boolean]>, rule: number, maxLevel: number): number {
  const G = 0.03, L = 0.03, SIG = 2.5;
  let best = rule, bestLL = -Infinity;
  for (let th = rule - 10; th <= rule; th += 0.5) {
    let ll = 0;
    for (const [lvl, heard] of h) {
      const p = G + (1 - G - L) / (1 + Math.exp(-(lvl - th) / SIG));
      ll += Math.log(heard ? p : 1 - p);
    }
    if (ll > bestLL + 1e-9) { bestLL = ll; best = th; }
  }
  return Math.max(MIN_HL, Math.min(maxLevel, 5 * Math.round(best / 5)));
}

export class HughsonWestlake {
  level = 40;
  done = false;
  threshold = 0;
  noResponse = false;
  trials = 0;
  private ascending = false;
  private everHeard = false;
  private misses = 0;
  private counts: Record<number, number> = {};
  /** every presentation: [level dB HL, heard] — used by the maximum-likelihood refinement */
  readonly history: Array<[number, boolean]> = [];
  /** classic modified-HW result (lowest level with 2 ascending responses) */
  ruleThreshold = 0;
  constructor(private readonly maxLevel: number, start = 40) {
    this.level = Math.min(start, maxLevel);
  }

  record(heard: boolean) {
    this.trials++;
    this.history.push([this.level, heard]);
    if (heard) {
      this.everHeard = true;
      if (this.ascending) {
        this.counts[this.level] = (this.counts[this.level] ?? 0) + 1;
        if (this.counts[this.level] >= 2) return this.finish(this.level);
      }
      if (this.level <= MIN_HL) return this.finish(MIN_HL);
      this.level = Math.max(MIN_HL, this.level - 10);
      this.ascending = false;
    } else {
      if (this.level >= this.maxLevel) {
        if (++this.misses >= 2) {
          this.noResponse = true;
          return this.finish(this.maxLevel + 5);
        }
      } else {
        this.level = Math.min(this.maxLevel, this.level + (this.everHeard ? 5 : 10));
      }
      this.ascending = true;
    }
    if (this.trials >= 25) {
      const heardLevels = Object.keys(this.counts).map(Number);
      if (heardLevels.length) this.finish(Math.min(...heardLevels));
      else { this.noResponse = true; this.finish(this.maxLevel + 5); }
    }
  }

  private finish(th: number) {
    this.done = true;
    this.ruleThreshold = th;
    this.threshold = this.noResponse || th <= MIN_HL ? th : refineThreshold(this.history, th, this.maxLevel);
  }
}

/** One frequency/ear run of the procedure. Shared by the UI and the validation harness. */
export async function measureThreshold(
  present: (level: number) => Promise<boolean>,
  maxLevel: number,
  shouldStop: () => boolean = () => false,
  start = 30,
): Promise<HughsonWestlake> {
  const hw = new HughsonWestlake(maxLevel, start);
  while (!hw.done && !shouldStop()) hw.record(await present(hw.level));
  return hw;
}

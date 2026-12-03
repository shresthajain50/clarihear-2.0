// ============================================================
//  audiology/audiometry.ts — modified Hughson-Westlake procedure
//  (ASHA 2005 / ISO 8253-1): start 40 dB HL, -10 dB after a response,
//  +5 dB after no response (+10 until the first response),
//  threshold = lowest level with 2 responses on ascending runs.
// ============================================================
import {MIN_HL} from './standards';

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
  constructor(private readonly maxLevel: number, start = 40) {
    this.level = Math.min(start, maxLevel);
  }

  record(heard: boolean) {
    this.trials++;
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

  private finish(th: number) { this.done = true; this.threshold = th; }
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

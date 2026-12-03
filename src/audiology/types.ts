import type {Thresholds} from './standards';
export interface Profile {
  thresholds: Thresholds;
  /** true where no response up to the presentation ceiling */
  noResponse: {left: boolean[]; right: boolean[]};
  falsePositives: number;
  retestDiff: number;
  date: string;
}

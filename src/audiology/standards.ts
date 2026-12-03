// ============================================================
//  audiology/standards.ts — clinical constants & classification
//  Sources: ISO 8253-1 (pure-tone audiometry), ISO 389-2 (RETSPL,
//  insert earphones), ASHA 2005 manual pure-tone threshold guideline,
//  WHO World Report on Hearing 2021 (grades of hearing loss).
// ============================================================

export const FREQS = [250, 500, 1000, 2000, 4000, 8000] as const;
export type Six = [number, number, number, number, number, number];
export interface Thresholds {left: Six; right: Six}

/** ISO 389-2 RETSPL (dB SPL) for insert earphones (ER-3A), per FREQS. */
export const RETSPL: Six = [14, 5.5, 0, 3, 5.5, 0];

/**
 * ASSUMED output of a 0 dBFS tone through typical earbuds at 50 % system
 * volume (dB SPL). Consumer phones are NOT calibrated: results are a
 * screening estimate, never a diagnosis.
 */
export const REF_SPL_AT_0DBFS = 90;
export const TEST_VOLUME = 0.5;
/**
 * Per-frequency calibration correction (dB) for the recommended earphones, measured with a
 * coupler/ear simulator (see validation/CALIBRATION.md): measured SPL at 0 dBFS minus
 * REF_SPL_AT_0DBFS. All zeros = uncalibrated (assumed) output.
 */
export const CAL_DB: Six = [0, 0, 0, 0, 0, 0];
const ref = (fi: number) => REF_SPL_AT_0DBFS + CAL_DB[fi];

export const MIN_HL = -10;
/** Safety ceiling: never present above 80 dB HL (or full scale). */
export const maxHL = (fi: number) =>
  Math.min(80, Math.floor((ref(fi) - RETSPL[fi]) / 5) * 5);

export const hlToDbfs = (hl: number, fi: number) =>
  Math.min(0, hl + RETSPL[fi] - ref(fi));

/** Pure-tone average of 0.5, 1, 2, 4 kHz (WHO 2021 definition). */
export const pta4 = (t: Six) => (t[1] + t[2] + t[3] + t[4]) / 4;

export interface Grade {label: string; color: string; short: string}
/** WHO 2021 grades, based on better-ear/each-ear PTA4. */
export function whoGrade(pta: number): Grade {
  if (pta < 20) return {label: 'Normal hearing', short: 'Normal', color: '#22D3A5'};
  if (pta < 35) return {label: 'Mild hearing loss', short: 'Mild', color: '#A3E635'};
  if (pta < 50) return {label: 'Moderate hearing loss', short: 'Moderate', color: '#FACC15'};
  if (pta < 65) return {label: 'Moderately severe loss', short: 'Mod. severe', color: '#FFB347'};
  if (pta < 80) return {label: 'Severe hearing loss', short: 'Severe', color: '#FB7185'};
  if (pta < 95) return {label: 'Profound hearing loss', short: 'Profound', color: '#F43F5E'};
  return {label: 'Complete / total loss', short: 'Complete', color: '#E11D48'};
}

export interface Flags {asymmetry: boolean; unreliable: boolean; notes: string[]}
export function clinicalFlags(t: Thresholds, falsePositives: number, retestDiff: number): Flags {
  const notes: string[] = [];
  // Interaural asymmetry: >=15 dB PTA difference warrants medical referral.
  const asymmetry = Math.abs(pta4(t.left) - pta4(t.right)) >= 15;
  if (asymmetry) notes.push('Your ears differ by 15 dB or more. Please have an ENT/audiologist check this.');
  const unreliable = falsePositives >= 3 || retestDiff > 5;
  if (unreliable) notes.push('Responses were inconsistent. Retake the test in a quieter place.');
  if (pta4(t.left) >= 20 || pta4(t.right) >= 20)
    notes.push('Screening only. Confirm with a licensed audiologist before relying on amplification.');
  return {asymmetry, unreliable, notes};
}

/** Mic-based room check (iPhone mic, uncalibrated): above this average level the room is too noisy (ISO 8253-1 requires a quiet room). */
export const AMBIENT_MAX_DBFS = -50;

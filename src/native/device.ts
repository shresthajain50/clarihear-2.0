import {NativeModules} from 'react-native';
const N = NativeModules.ClarihearAudio;
const mem: Record<string, string> = {};

export const playTone = (hz: number, dbfs: number, ear: 0 | 1, ms: number) =>
  N?.playTone?.(hz, dbfs, ear, ms) ?? Promise.resolve(false);
export const stopTone = () => N?.stopTone?.();
export const getOutputVolume = (): Promise<number> =>
  N?.getOutputVolume?.() ?? Promise.resolve(0.5);
export const bridgeCompressor = (p: {thresholdDb: number; ratio: number; kneeDb: number;
  attackMs: number; releaseMs: number; makeupGainDb: number}) =>
  N?.setCompressorParams?.(p.thresholdDb, p.ratio, p.kneeDb, p.attackMs, p.releaseMs, p.makeupGainDb);

export async function saveJSON(key: string, v: unknown) {
  const s = JSON.stringify(v);
  mem[key] = s;
  N?.saveItem?.(key, s);
}
export async function loadJSON<T>(key: string): Promise<T | null> {
  try {
    const s: string | null = (await N?.loadItem?.(key)) ?? mem[key] ?? null;
    return s ? (JSON.parse(s) as T) : null;
  } catch { return null; }
}

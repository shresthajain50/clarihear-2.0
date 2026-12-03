import {NativeModules} from 'react-native';
const N = NativeModules.ClarihearAudio;
const mem: Record<string, string> = {};

export const playTone = async (hz: number, dbfs: number, ear: 0 | 1, ms: number) => {
  try {
    if (!N?.playTone) { console.warn('[tone] native playTone missing', Object.keys(NativeModules)); return false; }
    return await N.playTone(hz, dbfs, ear, ms);
  } catch (e) { console.warn('[tone] failed', e); return false; }
};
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

/** Name of the connected wired/Bluetooth headphones, or null if audio plays from the phone speaker. */
export const getHeadphoneName = async (): Promise<string | null> => {
  try { return (await N?.getHeadphoneName?.()) ?? null; } catch { return null; }
};
export const measureAmbientDb = (): Promise<number> => N?.measureAmbientDb?.() ?? Promise.resolve(-90);

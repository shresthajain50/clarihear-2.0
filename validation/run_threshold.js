// Runs the app's REAL threshold procedure (src/audiology, compiled to build/) against virtual patients.
// usage: node run_threshold.js <mode ideal|realistic> <calOffsetDb> <seed> <out.json>
const fs = require('fs');
const S = require('./build/audiology/standards');
const A = require('./build/audiology/audiometry');
const [mode, cal, seed0, out] = [process.argv[2], +process.argv[3], +process.argv[4], process.argv[5]];
const profiles = JSON.parse(fs.readFileSync(process.env.PROFILES || 'data/profiles.json'));
function rng(a) { return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const gauss = r => Math.sqrt(-2 * Math.log(r() + 1e-12)) * Math.cos(2 * Math.PI * r());
const MASK = [4, 3, 1, 0, 0, 0];            // assumed ambient-noise masking shift (dB) per band (documented assumption)
const FREQ_ORDER = [2, 3, 4, 5, 1, 0];
const ENGINE_START = 30;      // same order as HearingTestScreen.tsx
function patient(truth, r) {
  let n = 0; const st = {stim: 0};
  return {st, respond(fi, hl) {
    st.stim++; n++;
    const eff = hl + cal;                                      // calibration error: perceived HL = presented HL + offset
    if (mode === 'ideal') return eff >= truth[fi];
    const th = truth[fi] + MASK[fi];
    const p = 1 / (1 + Math.exp(-(eff - th) / 2.0));            // logistic psychometric fn, 2 dB scale
    const lapse = 0.03 + 0.0004 * n, guess = 0.03;              // fatigue grows lapse; false-positive floor
    let pr = guess + (1 - guess - lapse) * p;
    if (r() < 0.01) return true;                               // accidental press
    const rt = Math.exp(Math.log(0.5 + 0.04 * Math.max(0, 10 - (eff - th))) + 0.5 * gauss(r));
    if (rt > 1.6) return false;                                // response after window closes
    return r() < pr;
  }};
}
async function testEar(truth, r) {
  const p = patient(truth, r), est = [], nr = [];
  for (const fi of FREQ_ORDER) {
    const hw = await A.measureThreshold(async lvl => p.respond(fi, lvl), S.maxHL(fi));
    est[fi] = hw.threshold; nr[fi] = hw.noResponse;
  }
  return {est, nr, stim: p.st.stim};
}
(async () => {
  const res = [];
  for (let i = 0; i < profiles.length; i++) {
    const P = profiles[i], r = rng(seed0 * 100003 + i);
    res.push({id: P.id, left: await testEar(P.left, r), right: await testEar(P.right, r)});
  }
  fs.writeFileSync(out, JSON.stringify(res));
  console.log('done', res.length, mode, cal);
})();

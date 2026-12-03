import React, {useCallback, useEffect, useRef, useState} from 'react';
import {Pressable, SafeAreaView, StyleSheet, Text, View} from 'react-native';
import {Colors, Fonts, Radius, Spacing} from '../theme';
import {FREQS, Six, hlToDbfs, maxHL} from '../audiology/standards';
import {HughsonWestlake} from '../audiology/audiometry';
import {playTone, stopTone} from '../native/device';
import type {Profile} from '../audiology/types';

// ASHA 2005 order: 1k, 2k, 4k, 8k, 1k retest, 500, 250 Hz.
const ORDER = [2, 3, 4, 5, 2, 1, 0];
const EARS = ['right', 'left'] as const;
const TONE_MS = 1500; // ISO 8253-1: 1-2 s
const CHANNEL = {right: 1, left: 0} as const; // native: 0 = left channel, 1 = right
type Phase = 'idle' | 'wait' | 'tone' | 'resp';

const sleep = (ms: number) => new Promise<void>(r => setTimeout(r, ms));
const rnd = (a: number, b: number) => a + Math.random() * (b - a);

export default function HearingTestScreen({onComplete, onCancel}: {
  onComplete: (p: Profile) => void; onCancel: () => void;
}) {
  const [stage, setStage] = useState<'intro' | 'run'>('intro');
  const [earIdx, setEarIdx] = useState(0);
  const [step, setStep] = useState(0);
  const [pressed, setPressed] = useState(false);
  const [noPressed, setNoPressed] = useState(false);
  const [playing, setPlaying] = useState(false);
  const phase = useRef<Phase>('idle');
  const heard = useRef(false);
  const noHear = useRef(false);
  const falsePos = useRef(0);
  const cancelled = useRef(false);
  const results = useRef({
    left: [0, 0, 0, 0, 0, 0] as Six, right: [0, 0, 0, 0, 0, 0] as Six,
    nrL: Array(6).fill(false), nrR: Array(6).fill(false), retest: 0,
  });

  useEffect(() => () => { cancelled.current = true; stopTone(); }, []);

  const onPress = () => {
    setPressed(true); setTimeout(() => setPressed(false), 150);
    if (phase.current === 'tone' || phase.current === 'resp') heard.current = true;
    else if (phase.current === 'wait') falsePos.current++;
  };

  const onNoHear = () => {
    // "I don't hear it": ends this trial's response window early as a miss.
    setNoPressed(true); setTimeout(() => setNoPressed(false), 250);
    if (!heard.current) noHear.current = true;
  };

  const present = useCallback(async (fi: number, hl: number, ear: 0 | 1, isCatch: boolean) => {
    heard.current = false;
    noHear.current = false;
    phase.current = 'wait';
    // randomised interval (ISO 8253-1); 'I don't hear it' skips ahead to the next beep
    const gap = rnd(1000, 3000);
    for (let t = 0; t < gap && !noHear.current; t += 50) await sleep(50);
    if (noHear.current) await sleep(300);
    if (cancelled.current) return false;
    heard.current = false;
    phase.current = 'tone';
    if (isCatch) await sleep(TONE_MS);
    else {
      await playTone(FREQS[fi], hlToDbfs(hl, fi), ear, TONE_MS);
      setPlaying(true);
      await sleep(TONE_MS);
      setPlaying(false);
    }
    phase.current = 'resp';
    for (let t = 0; t < 1000 && !heard.current && !noHear.current; t += 50) await sleep(50);
    phase.current = 'wait';
    if (isCatch) { if (heard.current) falsePos.current++; return false; }
    return heard.current;
  }, []);

  const runEar = useCallback(async (e: number) => {
    const ear = EARS[e];
    for (let k = 0; k < ORDER.length; k++) {
      const fi = ORDER[k];
      setStep(k);
      const ch = CHANNEL[ear];
      const hw = new HughsonWestlake(maxHL(fi), 30); // ASHA: familiarise/start at 30 dB HL
      while (!hw.done && !cancelled.current) {
        if (hw.trials > 0 && Math.random() < 0.12) await present(fi, 0, ch, true); // catch trial
        hw.record(await present(fi, hw.level, ch, false));
      }
      if (cancelled.current) return;
      const arr = results.current[ear];
      if (k === 4) { // 1 kHz retest: keep the lower value, log disagreement
        results.current.retest = Math.max(results.current.retest, Math.abs(arr[2] - hw.threshold));
        arr[2] = Math.min(arr[2], hw.threshold);
      } else {
        arr[fi] = hw.threshold;
        (ear === 'left' ? results.current.nrL : results.current.nrR)[fi] = hw.noResponse;
      }
    }
    phase.current = 'idle';
    if (e === 0) { setEarIdx(1); setStage('intro'); }
    else {
      const r = results.current;
      onComplete({
        thresholds: {left: r.left, right: r.right},
        noResponse: {left: r.nrL, right: r.nrR},
        falsePositives: falsePos.current, retestDiff: r.retest,
        date: new Date().toISOString(),
      });
    }
  }, [present, onComplete]);

  const start = () => { setStage('run'); runEar(earIdx); };
  const earName = EARS[earIdx];
  const col = earIdx === 0 ? '#FF5E7D' : '#4DA3FF';

  if (stage === 'intro') {
    return (
      <SafeAreaView style={s.root}>
        <View style={s.center}>
          <View style={[s.earDot, {borderColor: col}]}><Text style={[s.earT, {color: col}]}>{earIdx === 0 ? 'R' : 'L'}</Text></View>
          <Text style={s.step}>EAR {earIdx + 1} OF 2</Text>
          <Text style={s.title}>{earName === 'right' ? 'Right' : 'Left'} ear</Text>
          <Text style={s.sub}>Beeps will play in your {earName} ear only. Tap the big button the moment you hear one — even a very faint one. Don't tap if you hear nothing.</Text>
        </View>
        <View style={s.foot}>
          <Pressable onPress={start} style={s.btn}><Text style={s.btnT}>Start</Text></Pressable>
          <Pressable onPress={onCancel}><Text style={s.link}>Cancel</Text></Pressable>
        </View>
      </SafeAreaView>
    );
  }
  return (
    <SafeAreaView style={s.root}>
      <View style={s.top}>
        <Text style={[s.ear, {color: col}]}>{earName.toUpperCase()} EAR · {earIdx + 1} OF 2</Text>
        <View style={s.dots}>
          {ORDER.map((_, i) => (
            <View key={i} style={[s.d, i < step && {backgroundColor: col}, i === step && {borderColor: col, borderWidth: 2}]} />
          ))}
        </View>
      </View>
      <View style={s.center}>
        <View style={[s.ind, playing && {backgroundColor: col + '30', borderColor: col}]}>
          <View style={[s.indDot, playing && {backgroundColor: col}]} />
          <Text style={[s.indT, playing && {color: col}]}>{playing ? 'Beep playing' : 'No beep'}</Text>
        </View>
        <Pressable onPressIn={onPress} style={[s.big, {borderColor: col}, pressed && {backgroundColor: col + '40', transform: [{scale: 0.96}]}]}>
          <Text style={s.bigT}>I hear it</Text>
        </Pressable>
        <Pressable onPressIn={onNoHear} style={[s.no, noPressed && {backgroundColor: Colors.bg3, transform: [{scale: 0.97}]}]}>
          <Text style={s.noT}>I don't hear it</Text>
        </Pressable>
        <Text style={s.hint}>Tap when you hear a beep, even a faint one</Text>
      </View>
      <View style={s.foot}><Pressable onPress={onCancel}><Text style={s.link}>Stop test</Text></Pressable></View>
    </SafeAreaView>
  );
}

const s = StyleSheet.create({
  root: {flex: 1, backgroundColor: Colors.bg1},
  center: {flex: 1, alignItems: 'center', justifyContent: 'center', padding: Spacing.lg, gap: Spacing.md},
  top: {padding: Spacing.lg, alignItems: 'center', gap: Spacing.md},
  ear: {fontSize: Fonts.sizes.sm, letterSpacing: 2, fontFamily: Fonts.bold},
  dots: {flexDirection: 'row', gap: 8},
  d: {width: 10, height: 10, borderRadius: 5, backgroundColor: Colors.bg3},
  earDot: {width: 96, height: 96, borderRadius: 48, borderWidth: 3, alignItems: 'center', justifyContent: 'center'},
  earT: {fontSize: 40, fontFamily: Fonts.bold},
  step: {color: Colors.textMuted, fontSize: Fonts.sizes.xs, letterSpacing: 2},
  title: {fontSize: Fonts.sizes.xxl, color: Colors.textPrimary, fontFamily: Fonts.bold},
  sub: {fontSize: Fonts.sizes.base, color: Colors.textSecondary, textAlign: 'center', lineHeight: 22},
  big: {width: 190, height: 190, borderRadius: 95, borderWidth: 3, backgroundColor: Colors.bg2, alignItems: 'center', justifyContent: 'center'},
  bigT: {fontSize: Fonts.sizes.xl, color: Colors.textPrimary, fontFamily: Fonts.bold, textAlign: 'center'},
  no: {alignSelf: 'stretch', marginHorizontal: Spacing.lg, padding: Spacing.md, borderRadius: Radius.pill, backgroundColor: Colors.bg2, alignItems: 'center'},
  noT: {color: Colors.textSecondary, fontSize: Fonts.sizes.md, fontFamily: Fonts.medium},
  ind: {flexDirection: 'row', alignItems: 'center', gap: 8, paddingHorizontal: 16, paddingVertical: 8, borderRadius: Radius.pill, borderWidth: 1, borderColor: Colors.bg3},
  indDot: {width: 10, height: 10, borderRadius: 5, backgroundColor: Colors.bg3},
  indT: {color: Colors.textMuted, fontSize: Fonts.sizes.sm, fontFamily: Fonts.medium},
  hint: {color: Colors.textMuted, fontSize: Fonts.sizes.sm},
  foot: {padding: Spacing.lg, gap: Spacing.md, alignItems: 'center'},
  btn: {alignSelf: 'stretch', backgroundColor: Colors.primary, padding: Spacing.md, borderRadius: Radius.pill, alignItems: 'center'},
  btnT: {color: Colors.bg0, fontSize: Fonts.sizes.md, fontFamily: Fonts.bold},
  link: {color: Colors.textMuted, fontSize: Fonts.sizes.sm},
});

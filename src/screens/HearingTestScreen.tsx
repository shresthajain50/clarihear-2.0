import React, {useCallback, useEffect, useRef, useState} from 'react';
import {Pressable, SafeAreaView, StyleSheet, Text, View} from 'react-native';
import {Colors, Fonts, Radius, Spacing} from '../theme';
import {FREQS, Six, hlToDbfs, maxHL} from '../audiology/standards';
import {HughsonWestlake} from '../audiology/audiometry';
import {playTone, stopTone} from '../native/device';
import type {Profile} from '../audiology/types';

// WHO grading frequencies, 1k first: 1k, 2k, 4k, 500 Hz. 250 / 8 kHz are estimated from 500 / 4k.
const ORDER = [2, 3, 4, 1];
const EARS = ['right', 'left'] as const;
const TONE_MS = 1000;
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
  const phase = useRef<Phase>('idle');
  const heard = useRef(false);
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

  const present = useCallback(async (fi: number, hl: number, ear: 0 | 1, isCatch: boolean) => {
    heard.current = false;
    phase.current = 'wait';
    await sleep(rnd(800, 1600));        // randomised interval
    if (cancelled.current) return false;
    heard.current = false;
    phase.current = 'tone';
    if (isCatch) await sleep(TONE_MS);
    else { await playTone(FREQS[fi], hlToDbfs(hl, fi), ear, TONE_MS); await sleep(TONE_MS); }
    phase.current = 'resp';
    await sleep(700);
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
      // 1) Quick pass check at 20 dB HL (WHO "normal hearing" limit): heard twice -> done.
      let threshold = 0, noResp = false;
      const a = await present(fi, 20, ch, false);
      const b = a && (await present(fi, 20, ch, false));
      if (cancelled.current) return;
      if (a && b) threshold = 20;
      else {
        // 2) Otherwise find threshold: modified Hughson-Westlake from 30 dB HL.
        const hw = new HughsonWestlake(maxHL(fi), 30);
        while (!hw.done && !cancelled.current) hw.record(await present(fi, hw.level, ch, false));
        if (cancelled.current) return;
        threshold = hw.threshold; noResp = hw.noResponse;
      }
      const arr = results.current[ear];
      arr[fi] = threshold;
      (ear === 'left' ? results.current.nrL : results.current.nrR)[fi] = noResp;
    }
    {
      const arr = results.current[ear];
      const nr = ear === 'left' ? results.current.nrL : results.current.nrR;
      arr[0] = arr[1]; nr[0] = nr[1]; // 250 Hz estimated from 500 Hz
      arr[5] = arr[4]; nr[5] = nr[4]; // 8 kHz estimated from 4 kHz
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
        <Pressable onPressIn={onPress} style={[s.big, {borderColor: col}, pressed && {backgroundColor: col + '40', transform: [{scale: 0.96}]}]}>
          <Text style={s.bigT}>I hear{'\n'}a beep</Text>
        </Pressable>
        <Text style={s.hint}>Stay still and listen</Text>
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
  big: {width: 220, height: 220, borderRadius: 110, borderWidth: 3, backgroundColor: Colors.bg2, alignItems: 'center', justifyContent: 'center'},
  bigT: {fontSize: Fonts.sizes.xl, color: Colors.textPrimary, fontFamily: Fonts.bold, textAlign: 'center'},
  hint: {color: Colors.textMuted, fontSize: Fonts.sizes.sm},
  foot: {padding: Spacing.lg, gap: Spacing.md, alignItems: 'center'},
  btn: {alignSelf: 'stretch', backgroundColor: Colors.primary, padding: Spacing.md, borderRadius: Radius.pill, alignItems: 'center'},
  btnT: {color: Colors.bg0, fontSize: Fonts.sizes.md, fontFamily: Fonts.bold},
  link: {color: Colors.textMuted, fontSize: Fonts.sizes.sm},
});

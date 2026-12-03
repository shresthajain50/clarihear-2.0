import React, {useEffect, useState} from 'react';
import {Pressable, SafeAreaView, StyleSheet, Text, View} from 'react-native';
import {Colors, Fonts, Radius, Spacing} from '../theme';
import {measureAmbientDb, getHeadphoneName, getOutputVolume, playTone} from '../native/device';
import {AMBIENT_MAX_DBFS, TEST_VOLUME} from '../audiology/standards';

export default function TestIntroScreen({onStart, onBack}: {onStart: () => void; onBack?: () => void}) {
  const [vol, setVol] = useState<number | null>(null);
  const [phones, setPhones] = useState<string | null>(null);
  useEffect(() => {
    const t = setInterval(() => {
      getOutputVolume().then(setVol).catch(() => {});
      getHeadphoneName().then(setPhones);
    }, 700);
    getHeadphoneName().then(setPhones);
    getOutputVolume().then(setVol).catch(() => {});
    return () => clearInterval(t);
  }, []);
  const sample = async () => {
    await playTone(1000, -25, 1, 1000);
    await new Promise(r => setTimeout(r, 1300));
    await playTone(1000, -25, 0, 1000);
  };
  const volOk = vol !== null && Math.abs(vol - TEST_VOLUME) <= 0.07;
  const [noisy, setNoisy] = useState(false);
  const [checking, setChecking] = useState(false);
  const begin = async () => {
    setChecking(true);
    const db = await measureAmbientDb().catch(() => -90);
    setChecking(false);
    if (db > AMBIENT_MAX_DBFS) setNoisy(true); else { setNoisy(false); onStart(); }
  };
  const ready = volOk && !!phones;
  const items = [
    ['🎧', 'Connect wired or Bluetooth earphones', phones ? `${phones} connected ✓` : 'Not connected. Plug in or pair earphones to continue.'],
    ['🤫', 'Find a quiet room', 'Background noise hides soft tones.'],
    ['🔉', `Set phone volume to 50%`, vol === null ? '' : volOk ? 'Volume is correct ✓' : `Now ${Math.round(vol * 100)}%. Use the volume buttons.`],
  ];
  return (
    <SafeAreaView style={s.root}>
      <View style={s.body}>
        <Text style={s.title}>Hearing test</Text>
        <Text style={s.sub}>About 4 minutes. You'll hear soft beeps in one ear at a time. Tap the button each time you hear one, even if it's very faint.</Text>
        {items.map(([e, t, d]) => (
          <View key={t} style={s.row}>
            <Text style={s.emoji}>{e}</Text>
            <View style={{flex: 1}}>
              <Text style={s.rt}>{t}</Text>
              {!!d && <Text style={[s.rd, d.includes('✓') && {color: Colors.success}]}>{d}</Text>}
            </View>
          </View>
        ))}
        <Pressable disabled={!phones} onPress={sample} style={[s.sample, !phones && {opacity: 0.35}]}><Text style={s.sampleT}>🔊  Play sample beep (right, then left)</Text></Pressable>
        {noisy && <Text style={[s.rd, {color: Colors.warning}]}>The room is too noisy for an accurate test. Move somewhere quieter and try again.</Text>}
        <Text style={s.fine}>This is a hearing screening, not a medical diagnosis. Phones aren't calibrated audiometers, so results are estimates.</Text>
      </View>
      <View style={s.foot}>
        <Pressable disabled={!ready || checking} onPress={begin} style={[s.btn, !ready && {opacity: 0.35}]}>
          <Text style={s.btnT}>{checking ? 'Checking room noise…' : 'Begin test'}</Text>
        </Pressable>
        {onBack && <Pressable onPress={onBack}><Text style={s.link}>Cancel</Text></Pressable>}
      </View>
    </SafeAreaView>
  );
}
const s = StyleSheet.create({
  root: {flex: 1, backgroundColor: Colors.bg1},
  body: {flex: 1, padding: Spacing.lg, gap: Spacing.md, justifyContent: 'center'},
  title: {fontSize: Fonts.sizes.xxl, color: Colors.textPrimary, fontFamily: Fonts.bold},
  sub: {fontSize: Fonts.sizes.base, color: Colors.textSecondary, lineHeight: 22},
  row: {flexDirection: 'row', gap: Spacing.md, alignItems: 'center', backgroundColor: Colors.bg2, padding: Spacing.md, borderRadius: Radius.md},
  emoji: {fontSize: 28},
  rt: {fontSize: Fonts.sizes.base, color: Colors.textPrimary, fontFamily: Fonts.medium},
  rd: {fontSize: Fonts.sizes.sm, color: Colors.textSecondary, marginTop: 2},
  sample: {borderWidth: 1, borderColor: Colors.primary, padding: Spacing.md, borderRadius: Radius.pill, alignItems: 'center'},
  sampleT: {color: Colors.primary, fontSize: Fonts.sizes.sm, fontFamily: Fonts.medium},
  fine: {fontSize: Fonts.sizes.xs, color: Colors.textMuted, lineHeight: 16},
  foot: {padding: Spacing.lg, gap: Spacing.md, alignItems: 'center'},
  btn: {alignSelf: 'stretch', backgroundColor: Colors.primary, padding: Spacing.md, borderRadius: Radius.pill, alignItems: 'center'},
  btnT: {color: Colors.bg0, fontSize: Fonts.sizes.md, fontFamily: Fonts.bold},
  link: {color: Colors.textMuted, fontSize: Fonts.sizes.sm},
});

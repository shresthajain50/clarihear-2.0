import React, {useEffect, useState} from 'react';
import {Pressable, SafeAreaView, StyleSheet, Text, View} from 'react-native';
import {Colors, Fonts, Radius, Spacing} from '../theme';
import PowerButton from '../components/PowerButton';
import VUMeter from '../components/VUMeter';
import {useAudio, useLevel} from '../hooks/useAudio';
import {pta4, whoGrade} from '../audiology/standards';
import type {Profile} from '../audiology/types';

export default function DashboardScreen({profile, onReport, onRetake}: {
  profile: Profile; onReport: () => void; onRetake: () => void;
}) {
  const audio = useAudio();
  const {inputDb, outputDb} = useLevel(audio.isRunning);
  const [vol, setVol] = useState(0.5);
  useEffect(() => { audio.setVolume(vol); }, [vol]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => () => audio.stop(), []); // eslint-disable-line react-hooks/exhaustive-deps

  const gl = whoGrade(pta4(profile.thresholds.left));
  const gr = whoGrade(pta4(profile.thresholds.right));
  const step = (d: number) => setVol(v => Math.max(0, Math.min(1, Math.round((v + d) * 10) / 10)));

  return (
    <SafeAreaView style={s.root}>
      <View style={s.head}>
        <Text style={s.title}>ClariHear</Text>
        <Text style={s.status}>{audio.isRunning ? 'Personalised amplification on' : 'Tap to start'}</Text>
      </View>

      <View style={s.center}>
        <PowerButton on={audio.isRunning} loading={audio.isLoading} onPress={audio.toggle} size={140} />
        {audio.error && <Text style={s.err}>{audio.error}</Text>}
        <Text style={s.tip}>Use headphones to avoid feedback</Text>
      </View>

      <View style={s.card}><VUMeter inputDb={inputDb} outputDb={outputDb} /></View>

      <View style={[s.card, s.volRow]}>
        <Pressable onPress={() => step(-0.1)} style={s.vb}><Text style={s.vbT}>−</Text></Pressable>
        <View style={{flex: 1, alignItems: 'center'}}>
          <Text style={s.volL}>VOLUME</Text>
          <Text style={s.volV}>{Math.round(vol * 100)}%</Text>
        </View>
        <Pressable onPress={() => step(0.1)} style={s.vb}><Text style={s.vbT}>+</Text></Pressable>
      </View>

      <Pressable onPress={onReport} style={[s.card, s.prof]}>
        <View style={s.pe}><Text style={s.pl}>RIGHT</Text><Text style={[s.pg, {color: gr.color}]}>{gr.short}</Text></View>
        <View style={s.pe}><Text style={s.pl}>LEFT</Text><Text style={[s.pg, {color: gl.color}]}>{gl.short}</Text></View>
        <Text style={s.view}>Report ›</Text>
      </Pressable>

      <Pressable onPress={onRetake} style={s.retake}><Text style={s.retakeT}>Retake hearing test</Text></Pressable>
    </SafeAreaView>
  );
}
const s = StyleSheet.create({
  root: {flex: 1, backgroundColor: Colors.bg1, padding: Spacing.lg, gap: Spacing.md},
  head: {alignItems: 'center', gap: 2},
  title: {fontSize: Fonts.sizes.xl, color: Colors.textPrimary, fontFamily: Fonts.bold},
  status: {fontSize: Fonts.sizes.sm, color: Colors.textSecondary},
  center: {flex: 1, alignItems: 'center', justifyContent: 'center', gap: Spacing.md},
  err: {color: Colors.danger, fontSize: Fonts.sizes.sm, textAlign: 'center'},
  tip: {color: Colors.textMuted, fontSize: Fonts.sizes.xs},
  card: {backgroundColor: Colors.bg2, borderRadius: Radius.lg, padding: Spacing.md},
  volRow: {flexDirection: 'row', alignItems: 'center'},
  vb: {width: 48, height: 48, borderRadius: 24, backgroundColor: Colors.bg3, alignItems: 'center', justifyContent: 'center'},
  vbT: {color: Colors.textPrimary, fontSize: 26},
  volL: {color: Colors.textMuted, fontSize: Fonts.sizes.xs, letterSpacing: 1.5},
  volV: {color: Colors.textPrimary, fontSize: Fonts.sizes.xl, fontFamily: Fonts.bold},
  prof: {flexDirection: 'row', alignItems: 'center', gap: Spacing.lg},
  pe: {gap: 2},
  pl: {color: Colors.textMuted, fontSize: Fonts.sizes.xs, letterSpacing: 1.5},
  pg: {fontSize: Fonts.sizes.md, fontFamily: Fonts.bold},
  view: {marginLeft: 'auto', color: Colors.primary, fontSize: Fonts.sizes.sm},
  retake: {alignItems: 'center', padding: Spacing.sm},
  retakeT: {color: Colors.textMuted, fontSize: Fonts.sizes.sm},
});

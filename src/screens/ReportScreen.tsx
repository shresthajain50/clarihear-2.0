import React from 'react';
import {Pressable, SafeAreaView, ScrollView, StyleSheet, Text, View} from 'react-native';
import {Colors, Fonts, Radius, Spacing} from '../theme';
import AudiogramChart from '../components/AudiogramChart';
import {FREQS, clinicalFlags, pta4, whoGrade} from '../audiology/standards';
import {nalrGains} from '../audiology/fitting';
import type {Profile} from '../audiology/types';

const fl = (f: number) => (f >= 1000 ? f / 1000 + 'k' : String(f));

export default function ReportScreen({profile, primaryLabel, onPrimary, onRetake}: {
  profile: Profile; primaryLabel: string; onPrimary: () => void; onRetake: () => void;
}) {
  const {left, right} = profile.thresholds;
  const flags = clinicalFlags(profile.thresholds, profile.falsePositives, profile.retestDiff);
  const gL = nalrGains(left), gR = nalrGains(right);
  const ears = [
    {n: 'Right', c: '#FF5E7D', t: right, g: gR},
    {n: 'Left', c: '#4DA3FF', t: left, g: gL},
  ];
  return (
    <SafeAreaView style={s.root}>
      <ScrollView contentContainerStyle={s.scroll}>
        <Text style={s.title}>Your hearing report</Text>
        <Text style={s.date}>{new Date(profile.date).toLocaleDateString()}</Text>

        <View style={s.card}><AudiogramChart left={left} right={right} /></View>

        <View style={s.row}>
          {ears.map(e => {
            const g = whoGrade(pta4(e.t));
            return (
              <View key={e.n} style={[s.card, {flex: 1, gap: 4}]}>
                <Text style={[s.ear, {color: e.c}]}>{e.n.toUpperCase()}</Text>
                <Text style={s.pta}>{Math.round(pta4(e.t))}<Text style={s.unit}> dB HL</Text></Text>
                <View style={[s.badge, {backgroundColor: g.color + '28'}]}>
                  <Text style={[s.badgeT, {color: g.color}]}>{g.label}</Text>
                </View>
              </View>
            );
          })}
        </View>

        <View style={s.card}>
          <Text style={s.h}>Amplification prescribed (NAL-R, dB)</Text>
          <View style={s.tr}><Text style={[s.th, {flex: 0.8}]} />{FREQS.map(f => <Text key={f} style={s.th}>{fl(f)}</Text>)}</View>
          {ears.map(e => (
            <View key={e.n} style={s.tr}>
              <Text style={[s.td, {flex: 0.8, color: e.c, textAlign: 'left'}]}>{e.n[0]}</Text>
              {e.g.map((v, i) => <Text key={i} style={s.td}>{v ? `+${v}` : '–'}</Text>)}
            </View>
          ))}
        </View>

        {flags.notes.map(n => (
          <View key={n} style={s.note}><Text style={s.noteT}>{n}</Text></View>
        ))}
        <Text style={s.fine}>Method: modified Hughson-Westlake (ASHA/ISO 8253-1), WHO 2021 grading on the 0.5–4 kHz average. Uncalibrated consumer hardware: an estimate, not a diagnosis.</Text>
      </ScrollView>
      <View style={s.foot}>
        <Pressable onPress={onPrimary} style={s.btn}><Text style={s.btnT}>{primaryLabel}</Text></Pressable>
        <Pressable onPress={onRetake}><Text style={s.link}>Retake test</Text></Pressable>
      </View>
    </SafeAreaView>
  );
}
const s = StyleSheet.create({
  root: {flex: 1, backgroundColor: Colors.bg1},
  scroll: {padding: Spacing.lg, gap: Spacing.md},
  title: {fontSize: Fonts.sizes.xxl, color: Colors.textPrimary, fontFamily: Fonts.bold},
  date: {color: Colors.textMuted, fontSize: Fonts.sizes.sm, marginTop: -8},
  card: {backgroundColor: Colors.bg2, borderRadius: Radius.lg, padding: Spacing.md},
  row: {flexDirection: 'row', gap: Spacing.md},
  ear: {fontSize: Fonts.sizes.xs, letterSpacing: 2, fontFamily: Fonts.bold},
  pta: {fontSize: Fonts.sizes.xxl, color: Colors.textPrimary, fontFamily: Fonts.bold},
  unit: {fontSize: Fonts.sizes.sm, color: Colors.textSecondary},
  badge: {borderRadius: Radius.pill, paddingHorizontal: 10, paddingVertical: 4, alignSelf: 'flex-start'},
  badgeT: {fontSize: Fonts.sizes.xs, fontFamily: Fonts.medium},
  h: {color: Colors.textSecondary, fontSize: Fonts.sizes.sm, marginBottom: Spacing.sm},
  tr: {flexDirection: 'row', paddingVertical: 4},
  th: {flex: 1, textAlign: 'center', color: Colors.textMuted, fontSize: Fonts.sizes.xs},
  td: {flex: 1, textAlign: 'center', color: Colors.textPrimary, fontSize: Fonts.sizes.sm, fontFamily: Fonts.medium},
  note: {backgroundColor: Colors.warning + '1F', borderRadius: Radius.md, padding: Spacing.md},
  noteT: {color: Colors.warning, fontSize: Fonts.sizes.sm, lineHeight: 19},
  fine: {color: Colors.textMuted, fontSize: Fonts.sizes.xs, lineHeight: 16},
  foot: {padding: Spacing.lg, gap: Spacing.md, alignItems: 'center'},
  btn: {alignSelf: 'stretch', backgroundColor: Colors.primary, padding: Spacing.md, borderRadius: Radius.pill, alignItems: 'center'},
  btnT: {color: Colors.bg0, fontSize: Fonts.sizes.md, fontFamily: Fonts.bold},
  link: {color: Colors.textMuted, fontSize: Fonts.sizes.sm},
});

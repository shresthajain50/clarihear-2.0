// Clinical audiogram: right ear = red O, left ear = blue X (ASHA convention),
// dB HL increases downward, WHO grade bands shaded.
import React, {useState} from 'react';
import {StyleSheet, Text, View} from 'react-native';
import {Colors, Fonts} from '../theme';
import {FREQS, Six} from '../audiology/standards';

const H = 230, TOP = -10, BOT = 100, PADL = 30;
const RIGHT = '#FF5E7D', LEFT = '#4DA3FF';
const BANDS: [number, number, string][] = [
  [-10, 20, '#22D3A5'], [20, 35, '#A3E635'], [35, 50, '#FACC15'],
  [50, 65, '#FFB347'], [65, 80, '#FB7185'], [80, 100, '#F43F5E'],
];
const y = (hl: number) => ((Math.min(BOT, Math.max(TOP, hl)) - TOP) / (BOT - TOP)) * H;

export default function AudiogramChart({left, right}: {left: Six; right: Six}) {
  const [w, setW] = useState(0);
  const plotW = Math.max(0, w - PADL);
  const x = (i: number) => PADL + ((i + 0.5) / FREQS.length) * plotW;

  const series = (t: Six, color: string, sym: string) => (
    <>
      {t.slice(0, -1).map((_, i) => {
        const x1 = x(i), y1 = y(t[i]), x2 = x(i + 1), y2 = y(t[i + 1]);
        const len = Math.hypot(x2 - x1, y2 - y1);
        const ang = Math.atan2(y2 - y1, x2 - x1);
        return (
          <View key={i} style={{
            position: 'absolute', left: (x1 + x2) / 2 - len / 2, top: (y1 + y2) / 2 - 1,
            width: len, height: 2, backgroundColor: color + '99',
            transform: [{rotate: `${ang}rad`}],
          }} />
        );
      })}
      {t.map((v, i) => (
        <Text key={i} style={[s.mark, {left: x(i) - 10, top: y(v) - 11, color}]}>{sym}</Text>
      ))}
    </>
  );

  return (
    <View onLayout={e => setW(e.nativeEvent.layout.width)}>
      <View style={{height: H}}>
        {BANDS.map(([a, b, c]) => (
          <View key={a} style={{
            position: 'absolute', left: PADL, right: 0, top: y(a), height: y(b) - y(a),
            backgroundColor: c + '16',
          }} />
        ))}
        {[0, 20, 40, 60, 80, 100].map(hl => (
          <React.Fragment key={hl}>
            <Text style={[s.yl, {top: y(hl) - 7}]}>{hl}</Text>
            <View style={[s.hl, {top: y(hl), left: PADL}]} />
          </React.Fragment>
        ))}
        {w > 0 && series(right, RIGHT, 'O')}
        {w > 0 && series(left, LEFT, 'X')}
      </View>
      <View style={[s.xr, {paddingLeft: PADL}]}>
        {['250', '500', '1k', '2k', '4k', '8k'].map(f => (
          <Text key={f} style={s.xl}>{f}</Text>
        ))}
      </View>
      <Text style={s.cap}>Frequency (Hz) · Hearing level (dB HL)</Text>
    </View>
  );
}

const s = StyleSheet.create({
  yl: {position: 'absolute', left: 0, width: 24, textAlign: 'right', fontSize: 10, color: Colors.textMuted},
  hl: {position: 'absolute', right: 0, height: StyleSheet.hairlineWidth, backgroundColor: 'rgba(255,255,255,0.15)'},
  mark: {position: 'absolute', width: 20, textAlign: 'center', fontSize: 20, fontFamily: Fonts.bold},
  xr: {flexDirection: 'row', marginTop: 6},
  xl: {flex: 1, textAlign: 'center', fontSize: 11, color: Colors.textSecondary},
  cap: {textAlign: 'center', fontSize: 10, color: Colors.textMuted, marginTop: 4},
});

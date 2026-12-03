// ============================================================
//  App.tsx  —  ClariHear 2.0 Root [Phase 5]
//
//  Navigation state machine (no external routing library):
//
//    onboarding → permission → audiogram → dashboard
//                    ↓
//               (if denied) → dashboard (limited mode)
//
//  The app state persists across sessions using a simple
//  flag so first-time users see onboarding but returning
//  users land directly on the dashboard.
// ============================================================

import React, {useCallback, useEffect, useState} from 'react';
import {Alert, PermissionsAndroid, Platform, StatusBar, StyleSheet, View} from 'react-native';
import {Colors} from './theme';
import OnboardingScreen from './screens/OnboardingScreen';
import PermissionScreen from './screens/PermissionScreen';
import TestIntroScreen from './screens/TestIntroScreen';
import HearingTestScreen from './screens/HearingTestScreen';
import ReportScreen from './screens/ReportScreen';
import DashboardScreen from './screens/DashboardScreen';
import {applyAudiogram, setCompressorParams} from './native/ClarihearAudio';
import {loadJSON, saveJSON} from './native/device';
import {nalrGains, compressionFor} from './audiology/fitting';
import {pta4} from './audiology/standards';
import type {Profile} from './audiology/types';

type Screen = 'loading' | 'onboarding' | 'permission' | 'intro' | 'test' | 'report' | 'dashboard';
const KEY = 'clarihear.profile.v1';

// Hearing test → audiogram → NAL-R prescription → DSP engine.
function fit(p: Profile) {
  const {left, right} = p.thresholds;
  applyAudiogram({left: nalrGains(left), right: nalrGains(right)});
  // Compression follows the worse ear so both ears share one safe setting.
  const worseLeft = pta4(left) > pta4(right);
  setCompressorParams(compressionFor(worseLeft ? left : right, worseLeft ? nalrGains(left) : nalrGains(right)));
}

export default function App() {
  const [screen, setScreen] = useState<Screen>('loading');
  const [profile, setProfile] = useState<Profile | null>(null);
  const [fresh, setFresh] = useState(false);

  useEffect(() => {
    loadJSON<Profile>(KEY).then(p => {
      if (p) { setProfile(p); fit(p); setScreen('dashboard'); }
      else setScreen('onboarding');
    });
  }, []);

  const requestMic = useCallback(async () => {
    if (Platform.OS === 'android') {
      const r = await PermissionsAndroid.request(PermissionsAndroid.PERMISSIONS.RECORD_AUDIO);
      return r === PermissionsAndroid.RESULTS.GRANTED;
    }
    return true;
  }, []);

  const onTestDone = useCallback((p: Profile) => {
    setProfile(p); saveJSON(KEY, p); fit(p); setFresh(true); setScreen('report');
  }, []);

  return (
    <View style={s.root}>
      <StatusBar barStyle="light-content" backgroundColor={Colors.bg1} />
      {screen === 'onboarding' && <OnboardingScreen onComplete={() => setScreen('permission')} />}
      {screen === 'permission' && (
        <PermissionScreen
          onGranted={async () => {
            if (await requestMic()) setScreen('intro');
            else Alert.alert('Microphone needed', 'Enable microphone access in Settings to use ClariHear.');
          }}
          onDenied={() => Alert.alert('Microphone needed', 'ClariHear needs the microphone to amplify sound. Enable it in Settings.')}
        />
      )}
      {screen === 'intro' && <TestIntroScreen onStart={() => setScreen('test')} onBack={profile ? () => setScreen('dashboard') : undefined} />}
      {screen === 'test' && <HearingTestScreen onComplete={onTestDone} onCancel={() => setScreen(profile ? 'dashboard' : 'intro')} />}
      {screen === 'report' && profile && (
        <ReportScreen profile={profile} primaryLabel={fresh ? 'Start hearing' : 'Back'}
          onPrimary={() => { setFresh(false); setScreen('dashboard'); }} onRetake={() => setScreen('intro')} />
      )}
      {screen === 'dashboard' && profile && (
        <DashboardScreen profile={profile} onReport={() => setScreen('report')} onRetake={() => setScreen('intro')} />
      )}
    </View>
  );
}

const s = StyleSheet.create({root: {flex: 1, backgroundColor: Colors.bg1}});

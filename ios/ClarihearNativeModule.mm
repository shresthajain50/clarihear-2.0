// ============================================================
//  ClarihearNativeModule.mm  —  iOS React Native Bridge (Phase 3)
//  Exposes CoreAudioPlayer to React Native JS.
//  Phase 4 replaces this with a JSI host object for sync access.
// ============================================================

#import "ClarihearNativeModule.h"
#import "CoreAudioPlayer.h"
#import "../cpp/AudioEngine.h"

#import <AVFoundation/AVFoundation.h>

@implementation ClarihearNativeModule {
    AVAudioEngine     *_toneEngine;
    AVAudioPlayerNode *_tonePlayer;
}

// ── Audiometry tone generator ────────────────────────────────
// Pure tone with 30 ms raised-cosine rise/fall (ISO 8253-1), routed to one ear.
// levelDbFS: peak level re full scale (<= 0). ear: 0 = left, 1 = right.
RCT_EXPORT_METHOD(playTone:(float)freqHz
                  levelDbFS:(float)levelDbFS
                  ear:(int)ear
                  durationMs:(float)durationMs
                  resolver:(RCTPromiseResolveBlock)resolve
                  rejecter:(RCTPromiseRejectBlock)reject) {
    NSError *err = nil;
    AVAudioSession *session = [AVAudioSession sharedInstance];
    if (![CoreAudioPlayer shared].isRunning) {
        [session setCategory:AVAudioSessionCategoryPlayback error:&err];
        [session setActive:YES error:&err];
    }
    const double sr = 48000.0;
    if (!_toneEngine) {
        _toneEngine = [[AVAudioEngine alloc] init];
        _tonePlayer = [[AVAudioPlayerNode alloc] init];
        [_toneEngine attachNode:_tonePlayer];
        AVAudioFormat *fmt = [[AVAudioFormat alloc] initStandardFormatWithSampleRate:sr channels:2];
        [_toneEngine connect:_tonePlayer to:_toneEngine.mainMixerNode format:fmt];
    }
    if (!_toneEngine.isRunning) {
        if (![_toneEngine startAndReturnError:&err]) { reject(@"TONE_FAILED", err.localizedDescription, err); return; }
    }
    AVAudioFormat *fmt = [[AVAudioFormat alloc] initStandardFormatWithSampleRate:sr channels:2];
    AVAudioFrameCount n = (AVAudioFrameCount)(sr * durationMs / 1000.0);
    AVAudioPCMBuffer *buf = [[AVAudioPCMBuffer alloc] initWithPCMFormat:fmt frameCapacity:n];
    buf.frameLength = n;
    const float amp = powf(10.f, MIN(0.f, levelDbFS) / 20.f);
    const double ramp = sr * 0.030;
    float *L = buf.floatChannelData[0], *R = buf.floatChannelData[1];
    for (AVAudioFrameCount i = 0; i < n; ++i) {
        double env = 1.0;
        if (i < ramp)          env = 0.5 * (1.0 - cos(M_PI * i / ramp));
        else if (i > n - ramp) env = 0.5 * (1.0 - cos(M_PI * (n - i) / ramp));
        float v = amp * (float)(env * sin(2.0 * M_PI * freqHz * i / sr));
        L[i] = (ear == 0) ? v : 0.f;
        R[i] = (ear == 1) ? v : 0.f;
    }
    [_tonePlayer stop];
    [_tonePlayer scheduleBuffer:buf completionHandler:nil];
    [_tonePlayer play];
    resolve(@YES);
}

RCT_EXPORT_METHOD(stopTone) {
    [_tonePlayer stop];
    [_toneEngine stop];
}

// Average mic level (dBFS) over ~1.5 s, used to verify the room is quiet before testing.
RCT_EXPORT_METHOD(measureAmbientDb:(RCTPromiseResolveBlock)resolve
                  rejecter:(RCTPromiseRejectBlock)reject) {
    NSError *err = nil;
    AVAudioSession *ses = [AVAudioSession sharedInstance];
    [ses setCategory:AVAudioSessionCategoryPlayAndRecord error:&err];
    [ses setActive:YES error:&err];
    NSURL *url = [NSURL fileURLWithPath:[NSTemporaryDirectory() stringByAppendingPathComponent:@"amb.caf"]];
    NSDictionary *set = @{AVFormatIDKey: @(kAudioFormatAppleIMA4), AVSampleRateKey: @44100, AVNumberOfChannelsKey: @1};
    AVAudioRecorder *rec = [[AVAudioRecorder alloc] initWithURL:url settings:set error:&err];
    if (!rec) { reject(@"MIC_FAILED", err.localizedDescription, err); return; }
    rec.meteringEnabled = YES;
    [rec record];
    __block float sum = 0; __block int n = 0;
    dispatch_async(dispatch_get_main_queue(), ^{
        NSTimer *t = [NSTimer scheduledTimerWithTimeInterval:0.1 repeats:YES block:^(NSTimer *tm) {
            [rec updateMeters]; sum += [rec averagePowerForChannel:0]; n++;
            if (n >= 15) {
                [tm invalidate]; [rec stop];
                [ses setCategory:AVAudioSessionCategoryPlayback error:nil];
                resolve(@(sum / n));
            }
        }];
        (void)t;
    });
}

RCT_EXPORT_METHOD(getHeadphoneName:(RCTPromiseResolveBlock)resolve
                  rejecter:(RCTPromiseRejectBlock)reject) {
    for (AVAudioSessionPortDescription *o in [AVAudioSession sharedInstance].currentRoute.outputs) {
        NSString *t = o.portType;
        if ([t isEqualToString:AVAudioSessionPortHeadphones] ||
            [t isEqualToString:AVAudioSessionPortBluetoothA2DP] ||
            [t isEqualToString:AVAudioSessionPortBluetoothHFP] ||
            [t isEqualToString:AVAudioSessionPortBluetoothLE] ||
            [t isEqualToString:AVAudioSessionPortUSBAudio]) {
            resolve(o.portName ?: @"Headphones");
            return;
        }
    }
    resolve([NSNull null]);
}

RCT_EXPORT_METHOD(getOutputVolume:(RCTPromiseResolveBlock)resolve
                  rejecter:(RCTPromiseRejectBlock)reject) {
    NSError *err = nil;
    [[AVAudioSession sharedInstance] setActive:YES error:&err];
    resolve(@([AVAudioSession sharedInstance].outputVolume));
}

RCT_EXPORT_METHOD(setCompressorParams:(float)thresholdDb ratio:(float)ratio knee:(float)knee
                  attackMs:(float)attack releaseMs:(float)release makeupDb:(float)makeup) {
    clarihear::CompressorParams p;
    p.thresholdDb = thresholdDb; p.ratio = ratio; p.kneeDb = knee;
    p.attackMs = attack; p.releaseMs = release; p.makeupGainDb = makeup;
    [CoreAudioPlayer shared].dspEngine->setCompressorParams(p);
}

RCT_EXPORT_METHOD(saveItem:(NSString *)key value:(NSString *)value) {
    [[NSUserDefaults standardUserDefaults] setObject:value forKey:key];
}

RCT_EXPORT_METHOD(loadItem:(NSString *)key
                  resolver:(RCTPromiseResolveBlock)resolve
                  rejecter:(RCTPromiseRejectBlock)reject) {
    resolve([[NSUserDefaults standardUserDefaults] stringForKey:key] ?: [NSNull null]);
}

// Register this module with the RN bridge under the name "ClarihearAudio"
RCT_EXPORT_MODULE(ClarihearAudio);

// ── Audio lifecycle ───────────────────────────────────────────

RCT_EXPORT_METHOD(start:(RCTPromiseResolveBlock)resolve
                  rejecter:(RCTPromiseRejectBlock)reject) {
    [[CoreAudioPlayer shared] startWithCompletion:^(BOOL success, NSError *err) {
        if (success) {
            resolve(@YES);
        } else {
            reject(@"AUDIO_START_FAILED",
                   err.localizedDescription ?: @"Unknown error",
                   err);
        }
    }];
}

RCT_EXPORT_METHOD(stop) {
    [[CoreAudioPlayer shared] stop];
}

RCT_EXPORT_METHOD(isRunning:(RCTPromiseResolveBlock)resolve
                  rejecter:(RCTPromiseRejectBlock)reject) {
    resolve(@([CoreAudioPlayer shared].isRunning));
}

// ── DSP parameter control ─────────────────────────────────────
// Note: these go through the async bridge (non-realtime use only).
// Phase 4's JSI host object provides synchronous access for sliders.

RCT_EXPORT_METHOD(setEqBandGain:(int)band
                  gainLeft:(float)gainL
                  gainRight:(float)gainR) {
    [CoreAudioPlayer shared].dspEngine->setEqBandGain(band, gainL, gainR);
}

RCT_EXPORT_METHOD(setMasterVolume:(float)linear) {
    [CoreAudioPlayer shared].dspEngine->setMasterVolume(linear);
}

RCT_EXPORT_METHOD(setFeedbackSuppression:(BOOL)enabled) {
    [CoreAudioPlayer shared].dspEngine->setFeedbackSuppression(enabled);
}

RCT_EXPORT_METHOD(applyAudiogram:(NSArray<NSNumber*>*)leftGains
                  rightGains:(NSArray<NSNumber*>*)rightGains) {
    if (leftGains.count != 6 || rightGains.count != 6) return;

    float l[6], r[6];
    for (int i = 0; i < 6; ++i) {
        l[i] = leftGains[i].floatValue;
        r[i] = rightGains[i].floatValue;
    }
    [CoreAudioPlayer shared].dspEngine->applyAudiogram(l, r);
}

// ── Metering ──────────────────────────────────────────────────
RCT_EXPORT_METHOD(getLevels:(RCTPromiseResolveBlock)resolve
                  rejecter:(RCTPromiseRejectBlock)reject) {
    auto *eng = [CoreAudioPlayer shared].dspEngine;
    resolve(@{
        @"inputDb":  @(eng->inputLevelDb()),
        @"outputDb": @(eng->outputLevelDb()),
    });
}

// Module runs on the main queue by default
// (Phase 4 JSI will bypass the queue entirely for sync calls)
+ (BOOL)requiresMainQueueSetup { return NO; }

@end

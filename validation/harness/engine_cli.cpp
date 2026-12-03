// Offline harness around the REAL ClariHear C++ engine (cpp/AudioEngine.cpp).
// usage: engine_cli in.f32 out.f32 gl0..gl5 gr0..gr5 thr ratio knee att rel makeup vol afc [block]
#include "AudioEngine.h"
#include <cstdio>
#include <cstdlib>
#include <vector>
int main(int c, char** v) {
    if (c < 20) { fprintf(stderr, "bad args\n"); return 2; }
    FILE* fi = fopen(v[1], "rb"); if (!fi) return 3;
    std::vector<float> in; float t[2048]; size_t n;
    while ((n = fread(t, 4, 2048, fi)) > 0) in.insert(in.end(), t, t + n);
    fclose(fi);
    clarihear::AudioEngine e;
    float gl[6], gr[6]; for (int i = 0; i < 6; i++) { gl[i] = atof(v[3 + i]); gr[i] = atof(v[9 + i]); }
    e.applyAudiogram(gl, gr);
    clarihear::CompressorParams p;
    p.thresholdDb = atof(v[15]); p.ratio = atof(v[16]); p.kneeDb = atof(v[17]);
    p.attackMs = atof(v[18]); p.releaseMs = atof(v[19]); p.makeupGainDb = atof(v[20]);
    e.setCompressorParams(p);
    e.setMasterVolume(atof(v[21]));
    e.setFeedbackSuppression(atoi(v[22]) != 0);
    int block = c > 23 ? atoi(v[23]) : 240;
    std::vector<float> out(in.size());
    size_t frames = in.size() / 2;
    for (size_t i = 0; i < frames; i += block) {
        int nf = (int)std::min<size_t>(block, frames - i);
        e.process(&in[i * 2], &out[i * 2], nf);
    }
    FILE* fo = fopen(v[2], "wb"); fwrite(out.data(), 4, out.size(), fo); fclose(fo);
    return 0;
}

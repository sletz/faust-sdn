// SDNReverb and its Faust port at the same extreme settings: every control of the reverb at a random bound, every menu at a random choice, the same noise.
// How many settings give values that are not numbers, a peak over 10 000, or a sound that still grows; for the README, no judgement.
//   extremes_both [settings] [threads]
#include <atomic>
#include <memory>
#include <random>
#include <set>
#include <thread>
#include <vector>
#define FAUSTFLOAT float
#define FORMAT 0
#include "reverb_parts_dsp.h"
#include "settings.h"

int main(int argc, char** argv) {
    const int settings = argc > 1 ? std::atoi(argv[1]) : 240, workers = argc > 2 ? std::atoi(argv[2]) : 8, rate = 48000, block = 480;
    const std::set<std::string> menus = { "Room shape", "Rotunda sides", "Polygon corners", "Mic array", "Wall links", "First order", "Wall filters", "Decay mode", "RT60 formula" };
    struct Result { double top = 0, middle = 0, end = 0; bool broken = false; };
    std::vector<Result> results[2] = { std::vector<Result>(settings), std::vector<Result>(settings) };
    std::atomic<int> next(0);
    auto work = [&] {
        std::unique_ptr<Program> dsp(new Program);
        dsp->init(rate);
        Controls c;
        dsp->buildUserInterface(&c);
        for (int k; (k = next++) < settings;) {
            std::mt19937 bound(1000 + k / 2);
            Values values;
            for (auto& e : c.all) {
                const unsigned r = bound();
                const bool place = (e.first.rfind("Band", 0) == 0 && e.first.find("freq") != std::string::npos) || e.first.rfind("Corner", 0) == 0;
                values[e.first] = menus.count(e.first) ? e.second.low + r % int(e.second.high - e.second.low + 1) : k % 2 && place ? e.second.init : r & 1 ? e.second.high : e.second.low;
            }
            c.set(values);
            for (int who = 0; who < 2; ++who) {
                std::unique_ptr<sdnr::dsp::ReverbEngine> engine;
                if (who) dsp->instanceClear();
                else { engine.reset(new sdnr::dsp::ReverbEngine); engine->SetSettings(settingsOf(c)); engine->Prepare(rate); }
                std::mt19937 random(1);
                std::normal_distribution<float> normal(0, .3f);
                Result& r = results[who][k];
                std::vector<float> x[2] = { std::vector<float>(block), std::vector<float>(block) }, y[8];
                for (auto& v : y) v.resize(block);
                for (int b = 0; b < 600; ++b) {
                    for (auto& v : x) for (float& s : v) s = b >= 60 && b < 90 ? normal(random) : 0;
                    if (who) { float *in[2] = { x[0].data(), x[1].data() }, *out[6]; for (int o = 0; o < 6; ++o) out[o] = y[o].data(); dsp->compute(block, in, out); for (int o = 2; o < 4; ++o) for (int i = 0; i < block; ++i) y[o][i] += y[o + 2][i]; }
                    else {
                        float spare[8][64], *wet[8], *dry[8];
                        for (int i = 0; i < block; i += 32) {
                            for (int o = 0; o < 8; ++o) { wet[o] = o < 2 ? &y[2 + o][i] : spare[o]; dry[o] = o < 2 ? &y[o][i] : spare[o]; }
                            engine->Process(&x[0][i], &x[1][i], wet, dry, 32);
                        }
                    }
                    double now = 0;
                    for (int o = 0; o < 4; ++o) for (float s : y[o]) { if (!std::isfinite(s)) r.broken = true; else now = std::max(now, double(std::fabs(s))); }
                    r.top = std::max(r.top, now);
                    if (b >= 300 && b < 450) r.middle = std::max(r.middle, now);
                    if (b >= 450) r.end = std::max(r.end, now);
                }
            }
        }
    };
    std::vector<std::thread> threads;
    for (int w = 0; w < workers; ++w) threads.emplace_back(work);
    for (auto& t : threads) t.join();
    for (int who = 0; who < 2; ++who) {
        int broken = 0, high = 0, grows = 0, first = -1;
        double top = 0;
        for (int k = 0; k < settings; ++k) {
            const Result& r = results[who][k];
            broken += r.broken; high += !r.broken && r.top > 1e4; grows += !r.broken && r.end > 0.01 && r.end > 1.2 * r.middle; top = std::max(top, r.top);
            if (first < 0 && (r.broken || r.top > 1e4)) first = k;
        }
        std::printf("%s: %d settings, %d with values that are not numbers, %d others over 10 000, %d still growing; highest finite peak %.3g; first bad setting %d\n", who ? "port    " : "original", settings, broken, high, grows, top, first);
    }
    std::vector<double> apart;
    for (int k = 0; k < settings; ++k) if (!results[0][k].broken && results[0][k].top < 1e4) apart.push_back(std::fabs(20 * std::log10(results[1][k].top / results[0][k].top)));
    std::sort(apart.begin(), apart.end());
    std::printf("peaks of the port against those of the original where it is sane: median %.2f dB apart, 9 in 10 within %.2f dB\n", apart[apart.size() / 2], apart[apart.size() * 9 / 10]);
}

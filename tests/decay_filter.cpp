// sd.decayFilter at random settings, every one within its bounds and many at them: the highest gain of its response, by the
// transform of its impulse response. In a loop, a gain over 0 dB would make a sound that grows without end.
//   decay_filter SETTINGS SAMPLE_RATE
#include <algorithm>
#include <cmath>
#include <complex>
#include <cstdio>
#include <cstdlib>
#include <random>
#include <string>
#include <vector>
#define FAUSTFLOAT double
#include HEADER

struct Controls : UI {
    struct Control { std::string name; double *zone, low, high; };
    std::vector<Control> list;
    void openTabBox(const char *) override {} void openHorizontalBox(const char *) override {} void openVerticalBox(const char *) override {} void closeBox() override {}
    void addButton(const char *, double *) override {} void addCheckButton(const char *, double *) override {}
    void addVerticalSlider(const char *n, double *z, double, double a, double b, double) override { list.push_back({n, z, a, b}); }
    void addHorizontalSlider(const char *n, double *z, double, double a, double b, double) override { list.push_back({n, z, a, b}); }
    void addNumEntry(const char *n, double *z, double, double a, double b, double) override { list.push_back({n, z, a, b}); }
    void addHorizontalBargraph(const char *, double *, double, double) override {} void addVerticalBargraph(const char *, double *, double, double) override {}
    void addSoundfile(const char *, const char *, Soundfile **) override {}
};

static void transform(std::vector<std::complex<double>> &x) {
    const std::size_t n = x.size();
    for (std::size_t i = 1, j = 0; i < n; ++i) { std::size_t b = n >> 1; for (; j & b; b >>= 1) j ^= b; j ^= b; if (i < j) std::swap(x[i], x[j]); }
    for (std::size_t len = 2; len <= n; len <<= 1) {
        std::vector<std::complex<double>> w(len / 2);
        for (std::size_t k = 0; k < len / 2; ++k) w[k] = std::polar(1., -2 * M_PI * k / len);
        for (std::size_t i = 0; i < n; i += len) for (std::size_t k = 0; k < len / 2; ++k) { const auto u = x[i + k], v = x[i + k + len / 2] * w[k]; x[i + k] = u + v; x[i + k + len / 2] = u - v; }
    }
}

int main(int argc, char **argv) {
    const int settings = argc > 1 ? std::atoi(argv[1]) : 200, rate = argc > 2 ? std::atoi(argv[2]) : 48000, length = rate > 100000 ? 1 << 19 : rate > 50000 ? 1 << 18 : 1 << 17; // 2.7 s
    static Program filter;
    filter.init(rate);
    Controls ui; filter.buildUserInterface(&ui);
    std::mt19937 random(1);
    std::uniform_real_distribution<double> uniform(0, 1);
    int bad = 0; double highest = -1e9, slowest = 0;
    for (int s = 0; s < settings; ++s) {
        // the frequencies go up; a third of the settings are at the bounds of the times
        std::vector<double> freq;
        const double low = 20 * std::pow(1000, .6 * uniform(random)), high = low * std::pow(20000 / low, uniform(random));
        for (int b = 0; b < 12; ++b) freq.push_back(low * std::pow(high / low, uniform(random)));
        std::sort(freq.begin(), freq.end());
        int f = 0; const int kind = s % 3;
        for (auto &c : ui.list) {
            const double u = kind == 0 ? double(uniform(random) < .5) : uniform(random);
            if (c.name.find("freq") != std::string::npos) *c.zone = freq[f++];
            else *c.zone = c.low * std::pow(c.high / c.low, u);
        }
        filter.instanceClear();
        std::vector<double> x(length), y(length); x[0] = 1;
        double *in[] = {x.data()}, *out[] = {y.data()};
        filter.compute(length, in, out);
        std::vector<std::complex<double>> h(y.begin(), y.end());
        transform(h);
        double top = 0, end = 0;
        for (int k = 0; k <= length / 2; ++k) top = std::max(top, std::abs(h[k]));
        for (int i = length - length / 16; i < length; ++i) end = std::max(end, std::abs(y[i]));
        const double level = 20 * std::log10(top);
        slowest = std::max(slowest, end);
        if (!(level < 0)) { ++bad; std::printf("setting %d: %g dB\n", s, level); }
        highest = std::max(highest, level);
    }
    std::printf("decayFilter, %d settings at %d Hz: %d over 0 dB, the highest %.4f dB; what is left of the responses at their end: %.1e\n", settings, rate, bad, highest, slowest);
    return bad > 0;
}

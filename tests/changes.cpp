// The room changes while it sounds: its plan, its number of walls and its links jump at random moments of a noise. The sound stays finite
// and does not jump above what the rooms give by themselves; the room where it ends then sounds as if it had been there from the start.
// (Without the all-pass filter at the end of the lines and without their movement: the length of that filter depends on the past, as in SDNReverb,
// where it changes only when it is wrong by a factor of 2. The decay is short, so that nothing is left of the sound of the rooms before.)
//   changes [worst accepted (dB)] [sample rate]
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <map>
#include <memory>
#include <random>
#include <string>
#include <thread>
#include <vector>
#define FAUSTFLOAT float
#include HEADER

struct Controls : public UI {
    std::map<std::string, float*> all;
    void openTabBox(const char*) override {}
    void openHorizontalBox(const char*) override {}
    void openVerticalBox(const char*) override {}
    void closeBox() override {}
    void addButton(const char* l, float* z) override { all[l] = z; }
    void addCheckButton(const char* l, float* z) override { all[l] = z; }
    void addVerticalSlider(const char* l, float* z, float, float, float, float) override { all[l] = z; }
    void addHorizontalSlider(const char* l, float* z, float, float, float, float) override { all[l] = z; }
    void addNumEntry(const char* l, float* z, float, float, float, float) override { all[l] = z; }
    void addHorizontalBargraph(const char*, float*, float, float) override {}
    void addVerticalBargraph(const char*, float*, float, float) override {}
    void addSoundfile(const char*, const char*, Soundfile**) override {}
    void declare(float*, const char*, const char*) override {}
};
using Room = std::map<std::string, float>;

int main(int argc, char** argv) {
    const double worst = argc > 1 ? std::atof(argv[1]) : -90;
    const int rate = argc > 2 ? std::atoi(argv[2]) : 48000, block = 64;
    const std::vector<Room> rooms = {
        { { "Room shape", 4 }, { "Rotunda sides", 16 }, { "Wall links", 6 } },
        { { "Room shape", 2 }, { "Wall links", 2 }, { "Vault rise", 5 } },
        { { "Room shape", 3 }, { "Wall links", 5 }, { "Room width", 30 }, { "Room length", 40 } },
        { { "Room shape", 1 }, { "Polygon corners", 5 }, { "Size", 0.5 } },
        { { "Room shape", 4 }, { "Rotunda sides", 6 }, { "Vault rise", 0 }, { "Listener Y", 12 } },
        { { "Room shape", 0 }, { "Room height", 5 }, { "Source X", 4 } },
    };
    std::vector<std::string> report(rooms.size());
    std::vector<double> peak(rooms.size()), alone(rooms.size()), apart(rooms.size());
    auto work = [&](int r) {
        std::unique_ptr<Program> changed(new Program), steady(new Program);
        Controls a, b;
        changed->init(rate); changed->buildUserInterface(&a);
        steady->init(rate); steady->buildUserInterface(&b);
        const std::map<std::string, float> usual = [&] { std::map<std::string, float> u; for (auto& c : b.all) u[c.first] = *c.second; return u; }();
        auto enter = [&](Controls& c, const Room& room) { for (auto& u : usual) *c.all[u.first] = u.second; *c.all.at("Line diffusion") = 0; *c.all.at("Mod depth") = 0; *c.all.at("Decay") = 0.4; for (auto& v : room) *c.all.at(v.first) = v.second; };
        const int outs = changed->getNumOutputs(), blocks = 5 * rate / block, last = 3 * rate / 2 / block;
        std::mt19937 random(r + 1);
        std::normal_distribution<float> normal(0, .1f);
        std::vector<std::vector<float>> x(2, std::vector<float>(block)), y(outs, std::vector<float>(block)), z = y;
        std::vector<float*> in, one, two;
        for (auto& v : x) in.push_back(v.data());
        for (auto& v : y) one.push_back(v.data());
        for (auto& v : z) two.push_back(v.data());
        enter(b, rooms[r]);
        enter(a, rooms[(r + 1) % rooms.size()]);
        int next = 20, count = 0;
        double loud = 0, calm = 0, e = 0, s = 0;
        bool finite = true;
        for (int k = 0; k < blocks; ++k) {
            const double t = double(k) * block / rate;
            if (k == next && k < last) { // from 13 ms to 270 ms later: often before the change before is over
                enter(a, rooms[(r + 1 + random() % (rooms.size() - 1)) % rooms.size()]);
                next += 10 + random() % 190; ++count;
            }
            if (k == last) enter(a, rooms[r]);
            const bool on = t < 1.7 || (t > 3.8 && t < 4.2);
            for (auto& v : x) for (float& i : v) i = on ? normal(random) : 0;
            changed->compute(block, in.data(), one.data());
            steady->compute(block, in.data(), two.data());
            for (int o = 0; o < outs; ++o) for (int i = 0; i < block; ++i) {
                finite = finite && std::isfinite(y[o][i]);
                loud = std::max(loud, double(std::fabs(y[o][i]))); calm = std::max(calm, double(std::fabs(z[o][i])));
                if (t > 3.8 && o >= 2 * outs / 3) { e += std::pow(double(y[o][i]) - z[o][i], 2); s += double(z[o][i]) * z[o][i]; }
            }
        }
        const double db = 10 * std::log10((e + 1e-30) / (s + 1e-30));
        peak[r] = finite ? loud : 1e99; alone[r] = calm; apart[r] = s > 1e-6 ? db : 1e99;
        char line[160];
        std::snprintf(line, sizeof line, "room %d after %2d changes: late field %6.1f dB from that of the same room, peak %.2f (alone %.2f)%s", r, count, db, loud, calm, apart[r] <= worst ? "" : " !");
        report[r] = line;
    };
    std::vector<std::thread> threads;
    for (int r = 0; r < int(rooms.size()); ++r) {
        threads.emplace_back(work, r);
        if (threads.size() == 3) { for (auto& t : threads) t.join(); threads.clear(); }
    }
    for (auto& t : threads) t.join();
    for (auto& l : report) std::puts(l.c_str());
    const double highest = *std::max_element(peak.begin(), peak.end()), usual = *std::max_element(alone.begin(), alone.end());
    std::printf("changes: highest peak %.2f, of the rooms alone %.2f\n", highest, usual);
    return highest > usual || *std::max_element(apart.begin(), apart.end()) > worst;
}

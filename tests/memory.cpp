// The lines of the network share one memory. When a large room fills most of it, each line must keep its own place: the sound is that of the same
// room in a memory four times as large, where the lines are far from each other.
// The program is compiled twice, with reverb_parts.dsp (a memory for 192 kHz) and with reverb_parts_tight.dsp (for 48 kHz), and runs at 48 kHz.
//   memory FILE           write the late field of the rooms in FILE
//   memory FILE WORST     compare it with FILE: fail over WORST (dB)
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
struct Room { const char* name; std::map<std::string, float> controls; };

int main(int argc, char** argv) {
    if (argc < 2) { std::fprintf(stderr, "usage: memory FILE [WORST]\n"); return 1; }
    const int rate = 48000, block = 64, blocks = 2 * rate / block;
    // Their lines take 43 to 88 % of the memory for 48 kHz. Over 88 % the lines are made shorter, and the sound is another one; so is it when a
    // wall is further from the listener than its part of another memory, POOLB: 312 m here for a room of six nodes.
    const std::vector<Room> rooms = {
        { "rotunda, 16 sides", { { "Room shape", 4 }, { "Rotunda sides", 16 }, { "Wall links", 5 }, { "Room width", 24 }, { "Room length", 24 }, { "Room height", 12 } } },
        { "rotunda, 16 sides, flat", { { "Room shape", 4 }, { "Rotunda sides", 16 }, { "Wall links", 5 }, { "Room width", 30 }, { "Room length", 30 }, { "Room height", 4 } } },
        { "rotunda, 12 sides", { { "Room shape", 4 }, { "Rotunda sides", 12 }, { "Wall links", 5 }, { "Room width", 36 }, { "Room length", 36 }, { "Room height", 15 } } },
        { "Latin cross", { { "Room shape", 3 }, { "Wall links", 5 }, { "Room width", 40 }, { "Room length", 60 }, { "Room height", 15 } } },
        { "basilica", { { "Room shape", 2 }, { "Wall links", 5 }, { "Room width", 40 }, { "Room length", 90 }, { "Room height", 20 } } },
        { "shoebox, long and narrow", { { "Size", 2 }, { "Room width", 10 }, { "Room length", 150 }, { "Room height", 8 } } },
    };
    std::vector<std::vector<float>> late(rooms.size());
    auto work = [&](size_t r) {
        std::unique_ptr<Program> dsp(new Program);
        Controls c;
        dsp->init(rate); dsp->buildUserInterface(&c);
        for (auto& v : rooms[r].controls) {
            if (!c.all.count(v.first)) { std::fprintf(stderr, "no control named %s\n", v.first.c_str()); std::exit(1); }
            *c.all[v.first] = v.second;
        }
        const int outs = dsp->getNumOutputs();
        std::mt19937 random(1);
        std::normal_distribution<float> normal(0, .1f);
        std::vector<std::vector<float>> x(2, std::vector<float>(block)), y(outs, std::vector<float>(block));
        std::vector<float*> in, out;
        for (auto& v : x) in.push_back(v.data());
        for (auto& v : y) out.push_back(v.data());
        for (int b = 0; b < blocks; ++b) {
            for (auto& v : x) for (float& s : v) s = b < blocks / 2 ? normal(random) : 0;
            dsp->compute(block, in.data(), out.data());
            for (int o = 2 * outs / 3; o < outs; ++o) late[r].insert(late[r].end(), y[o].begin(), y[o].end());
        }
    };
    std::vector<std::thread> threads;
    for (size_t r = 0; r < rooms.size(); ++r) {
        threads.emplace_back(work, r);
        if (threads.size() == 3) { for (auto& t : threads) t.join(); threads.clear(); }
    }
    for (auto& t : threads) t.join();

    std::FILE* f = std::fopen(argv[1], argc > 2 ? "rb" : "wb");
    if (!f) { std::perror(argv[1]); return 1; }
    bool good = true;
    for (size_t r = 0; r < rooms.size(); ++r) {
        if (argc == 2) { good = std::fwrite(late[r].data(), sizeof(float), late[r].size(), f) == late[r].size() && good; continue; }
        std::vector<float> wide(late[r].size());
        if (std::fread(wide.data(), sizeof(float), wide.size(), f) != wide.size()) { std::fprintf(stderr, "%s is too short\n", argv[1]); return 1; }
        double e = 0, s = 0;
        for (size_t i = 0; i < wide.size(); ++i) { e += std::pow(double(late[r][i]) - wide[i], 2); s += double(wide[i]) * wide[i]; }
        const double db = 10 * std::log10((e + 1e-30) / (s + 1e-30));
        const bool ok = s > 1e-3 && db <= std::atof(argv[2]); // false for a value that is not a number, and for a silence
        std::printf("memory: %-26s late field %7.1f dB from that of a larger memory%s\n", rooms[r].name, db, ok ? "" : " !");
        good = good && ok;
    }
    return std::fclose(f) != 0 || !good;
}

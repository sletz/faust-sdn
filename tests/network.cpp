// The network that the plan of the plugin draws (plugin/Network.h) against that of SDNReverb, for rooms taken at random; and the same rooms
// with the network of SDNReverb, a line of JSON for each, for tests/network.mjs:   network rooms.json [rooms]
#include "../plugin/Network.h"
#include "dsp/Sdn.h"
#include <cstdlib>
#include <map>
#include <random>

int main(int argc, char** argv) {
    struct Range { const char* name; double low, high; bool whole; };
    const Range ranges[] = { { "Room shape", 0, 4, true }, { "Size", .25, 4, false }, { "Room width", 1, 60, false }, { "Room length", 1, 150, false }, { "Room height", 2, 50, false },
        { "Nave width", 2, 40, false }, { "Transept depth", 2, 60, false }, { "Rotunda sides", 6, 16, true }, { "Vault rise", 0, 30, false }, { "Polygon corners", 3, 16, true },
        { "Source X", 0, 60, false }, { "Source Y", 0, 150, false }, { "Source height", 0, 50, false }, { "Listener X", 0, 60, false }, { "Listener Y", 0, 150, false }, { "Listener height", 0, 50, false },
        { "Wall links", 0, 6, true } };
    const int reaches[] = { 1, 2, 3, 4, 6, 16, 0 }, rooms = argc > 2 ? std::atoi(argv[2]) : 20000;
    std::FILE* f = argc > 1 ? std::fopen(argv[1], "w") : nullptr;
    if (!f) return 2;
    std::mt19937 random(1);
    std::uniform_real_distribution<double> unit(0, 1);
    double worst = 0;
    int wrong = 0;
    for (int r = 0; r < rooms; ++r) {
        std::map<std::string, double> v;
        // One in four at a bound; the others inside a room of a usual size, half of the time
        const bool usual = unit(random) < .5;
        for (const Range& c : ranges) {
            double x = c.low + (c.high - c.low) * unit(random);
            if (!c.whole && unit(random) < .25) x = unit(random) < .5 ? c.low : c.high;
            v[c.name] = c.whole ? std::floor(c.low + (c.high - c.low + 1) * std::min(unit(random), .999999)) : x;
        }
        // Under 1 m, SDNReverb calls std::clamp with its bounds reversed: what it draws is not defined.
        if (v["Room width"] * v["Size"] < 1 || .6 * v["Room length"] * v["Size"] < 1) v["Size"] = 2;
        if (usual) for (const char* who : { "Source", "Listener" }) { v[std::string(who) + " X"] = v["Room width"] * unit(random); v[std::string(who) + " Y"] = v["Room length"] * unit(random); v[std::string(who) + " height"] = v["Room height"] * unit(random); }
        sdnr::acoustics::RoomSettings s;
        s.width = v["Room width"]; s.length = v["Room length"]; s.height = v["Room height"]; s.scale = v["Size"];
        s.shape.shape = sdnr::acoustics::RoomShape(int(v["Room shape"])); s.shape.naveWidth = v["Nave width"]; s.shape.transeptWidth = v["Transept depth"];
        s.shape.rotundaSides = int(v["Rotunda sides"]); s.shape.vaultRise = v["Vault rise"]; s.shape.polygonCount = int(v["Polygon corners"]);
        for (int i = 0; i < 16; ++i) {
            char name[16];
            const double a = 2 * network::pi * i / v["Polygon corners"], far = .2 + .3 * unit(random);
            std::snprintf(name, sizeof name, "Corner %2d X", i + 1); v[name] = 100 * (.5 + far * std::sin(a)); s.shape.polygon[2 * i] = v[name] / 100;
            std::snprintf(name, sizeof name, "Corner %2d Y", i + 1); v[name] = 100 * (.5 - far * std::cos(a)); s.shape.polygon[2 * i + 1] = v[name] / 100;
        }
        s.source = { v["Source X"], v["Source Y"], v["Source height"] };
        s.listener = { v["Listener X"], v["Listener Y"], v["Listener height"] };
        const auto theirs = sdnr::dsp::MakeSdnLayout(s, false, sdnr::spatial::MakeMicArray({}, s.listener * s.scale, 0), reaches[int(v["Wall links"])], 0, 1, 48000);
        const network::Network ours = network::make([&](const char* name) { return v.at(name); });
        std::vector<std::pair<int, int>> links;
        for (int l = 0; l < theirs.lines; ++l) if (theirs.from[l] < theirs.to[l]) links.push_back({ theirs.from[l], theirs.to[l] });
        std::sort(links.begin(), links.end());
        bool same = int(ours.nodes.size()) == theirs.nodes && ours.links == links;
        std::fprintf(f, "{\"controls\":{");
        for (auto c = v.begin(); c != v.end(); ++c) std::fprintf(f, "%s\"%s\":%.17g", c == v.begin() ? "" : ",", c->first.c_str(), c->second);
        std::fprintf(f, "},\"nodes\":[");
        for (int i = 0; i < theirs.nodes; ++i) {
            const double x = theirs.position[i].x / s.scale, y = theirs.position[i].y / s.scale;
            std::fprintf(f, "%s[%.17g,%.17g,%d]", i ? "," : "", x, y, theirs.surface[i]);
            if (same) { worst = std::max({ worst, std::abs(ours.nodes[i].x - x), std::abs(ours.nodes[i].y - y) }); same = ours.nodes[i].surface == theirs.surface[i]; }
        }
        std::fprintf(f, "],\"links\":%d}\n", int(links.size()));
        wrong += !same;
    }
    std::fclose(f);
    std::printf("network of the plugin: %d rooms, %d with other nodes or links, places within %.2g m\n", rooms, wrong, worst);
    return wrong || worst > 1e-6;
}

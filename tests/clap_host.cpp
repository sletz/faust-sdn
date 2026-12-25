// The CLAP plugin as a host sees it: loaded, opened with each of its numbers of channels, compared with the Faust programs that it
// contains, its format changed while it plays, its state saved and loaded, then closed.
//   clap_host FaustSDN.clap/Contents/MacOS/FaustSDN [bundle path]
#include "Rooms.h"
#include "clap/clap.h"
#include <algorithm>
#include <cmath>
#include <cstring>
#include <dlfcn.h>
#ifdef __APPLE__
#include <CoreFoundation/CoreFoundation.h>
#endif

static const void *extension(const clap_host_t *, const char *) { return nullptr; }
static void nothing(const clap_host_t *) {}
static const clap_host_t host{CLAP_VERSION, nullptr, "test", "Grame", "", "1", extension, nothing, nothing, nothing};
static int failures = 0;
static void check(bool good, const std::string &what) { std::printf("%s %s\n", good ? "ok  " : "FAIL", what.c_str()); failures += !good; }
template <typename... T> std::string text(const char *format, T... values) { char line[240]; std::snprintf(line, sizeof line, format, values...); return line; }
static void idle() { // the timer of the plugin, which builds the program of a new format
#ifdef __APPLE__
    for (int i = 0; i < 10; ++i) CFRunLoopRunInMode(kCFRunLoopDefaultMode, .02, false);
#endif
}

using Sound = std::vector<std::vector<double>>; // by channel
static double peak(const std::vector<double> &x, double from = 0, double to = 1) {
    double most = 0;
    for (std::size_t i = std::size_t(from * double(x.size())); i < std::size_t(to * double(x.size())); ++i) most = std::max(most, std::abs(x[i]));
    return most;
}
// The input of every test: a short noise, one for each channel.
struct Noise { unsigned seed = 1; double operator()() { seed = seed * 1664525u + 1013904223u; return double(int(seed)) / 2147483648. * .5; } };

struct Instance {
    const clap_plugin_t *plugin;
    const clap_plugin_params_t *params;
    const clap_plugin_state_t *state;
    const clap_plugin_audio_ports_config_t *configs;
    std::vector<clap_event_param_value_t> events;
    int ins = 2, outs = 2;
    long time = 0;
    double rate = 48000;

    Instance(const clap_plugin_factory_t *factory, const char *id) : plugin(factory->create_plugin(factory, &host, id)) {
        plugin->init(plugin);
        params = static_cast<const clap_plugin_params_t *>(plugin->get_extension(plugin, CLAP_EXT_PARAMS));
        state = static_cast<const clap_plugin_state_t *>(plugin->get_extension(plugin, CLAP_EXT_STATE));
        configs = static_cast<const clap_plugin_audio_ports_config_t *>(plugin->get_extension(plugin, CLAP_EXT_AUDIO_PORTS_CONFIG));
    }
    ~Instance() { plugin->destroy(plugin); }
    bool open(double r, int in, int out) {
        clap_audio_ports_config_t c{};
        for (std::uint32_t i = 0; i < configs->count(plugin); ++i)
            if (configs->get(plugin, i, &c) && int(c.main_input_channel_count) == in && int(c.main_output_channel_count) == out && configs->select(plugin, c.id)) {
                ins = in; outs = out; rate = r; time = 0;
                return plugin->activate(plugin, rate, 1, 512) && plugin->start_processing(plugin);
            }
        return false;
    }
    void close() { plugin->stop_processing(plugin); plugin->deactivate(plugin); }
    clap_param_info_t info(const char *name) const {
        clap_param_info_t about{};
        for (std::uint32_t i = 0; i < params->count(plugin); ++i) if (params->get_info(plugin, i, &about) && !std::strcmp(about.name, name)) return about;
        check(false, std::string("no parameter ") + name);
        return about;
    }
    double get(const char *name) const { double value = -1; params->get_value(plugin, info(name).id, &value); return value; }
    // What this format gives to a parameter: a place from 0 to 1, or the number of a choice
    void set(const char *name, double value) {
        const auto about = info(name);
        clap_event_param_value_t e{};
        e.header = {sizeof e, 0, CLAP_CORE_EVENT_SPACE_ID, CLAP_EVENT_PARAM_VALUE, 0};
        e.param_id = about.id; e.cookie = about.cookie; e.note_id = -1; e.port_index = e.channel = e.key = -1; e.value = value;
        events.push_back(e);
    }
    clap_input_events_t input() {
        return {&events, [](const clap_input_events_t *l) { return std::uint32_t(static_cast<std::vector<clap_event_param_value_t> *>(l->ctx)->size()); },
            [](const clap_input_events_t *l, std::uint32_t i) -> const clap_event_header_t * { return &(*static_cast<std::vector<clap_event_param_value_t> *>(l->ctx))[i].header; }};
    }
    static constexpr clap_output_events_t output{nullptr, [](const clap_output_events_t *, const clap_event_header_t *) { return true; }};
    void flush() { const auto in = input(); params->flush(plugin, &in, &output); events.clear(); } // without sound, before it opens
    // The next seconds, with a noise during the first ones; `sent`, if any, gets the input.
    Sound play(double seconds, double noise = 0, Sound *sent = nullptr) {
        Sound sound(static_cast<std::size_t>(outs));
        if (sent) sent->assign(std::size_t(ins), {});
        Noise next;
        const std::uint32_t n = 480;
        std::vector<std::vector<float>> x(static_cast<std::size_t>(ins)), y(static_cast<std::size_t>(outs));
        for (auto *side : {&x, &y}) for (auto &c : *side) c.resize(n);
        std::vector<float *> px, py;
        for (auto &c : x) px.push_back(c.data());
        for (auto &c : y) py.push_back(c.data());
        for (long i = 0; i < long(seconds * rate); i += n) {
            for (std::uint32_t k = 0; k < n; ++k) for (auto &c : x) c[k] = i + long(k) < long(noise * rate) ? float(next()) : 0;
            if (sent) for (std::size_t c = 0; c < x.size(); ++c) (*sent)[c].insert((*sent)[c].end(), x[c].begin(), x[c].end());
            clap_audio_buffer_t in{px.data(), nullptr, std::uint32_t(ins), 0, 0}, out{py.data(), nullptr, std::uint32_t(outs), 0, 0};
            const auto list = input();
            clap_process_t process{time, n, nullptr, &in, &out, 1, 1, &list, &output};
            plugin->process(plugin, &process);
            events.clear();
            time += n;
            for (std::size_t c = 0; c < y.size(); ++c) for (const float v : y[c]) { sound[c].push_back(v); if (!std::isfinite(v)) ++failures; }
        }
        return sound;
    }
    std::string save() const {
        std::string bytes;
        clap_ostream_t to{&bytes, [](const clap_ostream_t *s, const void *data, std::uint64_t size) { static_cast<std::string *>(s->ctx)->append(static_cast<const char *>(data), size); return std::int64_t(size); }};
        return state->save(plugin, &to) ? bytes : "";
    }
    bool load(const std::string &bytes) const {
        std::pair<const std::string *, std::size_t> at{&bytes, 0};
        clap_istream_t from{&at, [](const clap_istream_t *s, void *data, std::uint64_t size) {
            auto &[all, done] = *static_cast<std::pair<const std::string *, std::size_t> *>(s->ctx);
            const auto n = std::min<std::size_t>(size, all->size() - done);
            std::memcpy(data, all->data() + done, n);
            done += n;
            return std::int64_t(n);
        }};
        return state->load(plugin, &from);
    }
};

// What the Faust program of a format gives, without the plugin.
static Sound program(int kind, double rate, const Sound &in, int outs, bool sevenOne) {
    rooms::Room room(kind, int(rate));
    if (room.channels) *room.channels = outs;
    if (room.sevenOne) *room.sevenOne = sevenOne;
    const int n = int(in[0].size()), made = room.program->getNumOutputs();
    Sound copy = in, out(static_cast<std::size_t>(made), std::vector<double>(static_cast<std::size_t>(n), 0.));
    for (int i = 0; i < n; i += 64) {
        std::vector<double *> x, y;
        for (int c = 0; c < 2; ++c) x.push_back(&copy[std::size_t(c) % in.size()][std::size_t(i)]);
        for (auto &c : out) y.push_back(&c[std::size_t(i)]);
        room.program->compute(std::min(64, n - i), x.data(), y.data());
    }
    out.resize(std::size_t(std::min(outs, made)));
    return out;
}

int main(int argc, char **argv) {
    void *library = argc > 1 ? dlopen(argv[1], RTLD_NOW) : nullptr;
    if (!library) return std::fprintf(stderr, "%s\n", argc > 1 ? dlerror() : "clap_host PLUGIN [BUNDLE]"), 1;
    const auto *entry = static_cast<const clap_plugin_entry_t *>(dlsym(library, "clap_entry"));
    if (!entry || !entry->init(argc > 2 ? argv[2] : argv[1])) return std::fprintf(stderr, "no entry\n"), 1;
    const auto *factory = static_cast<const clap_plugin_factory_t *>(entry->get_factory(CLAP_PLUGIN_FACTORY_ID));
    const auto *about = factory->get_plugin_descriptor(factory, 0);
    {
        Instance sdn(factory, about->id);
        std::printf("%s %s, %u parameters, channels:", about->name, about->version, sdn.params->count(sdn.plugin));
        clap_audio_ports_config_t c{};
        for (std::uint32_t i = 0; i < sdn.configs->count(sdn.plugin); ++i) if (sdn.configs->get(sdn.plugin, i, &c)) std::printf(" %s", c.name);
        std::printf("\n");
    }
    // The same sound as the Faust programs. A format, a program, channels.
    struct Case { const char *name; int format, kind, in, out; double rate; };
    for (const Case &c : {Case{"stereo", 0, 0, 2, 2, 48000}, {"stereo", 0, 0, 2, 2, 96000}, {"5.1", 1, 1, 2, 6, 48000}, {"7.1", 2, 1, 2, 8, 44100}, {"binaural", 3, 2, 2, 2, 48000},
             {"Ambisonics", 4, 3, 2, 4, 48000}, {"Ambisonics", 4, 3, 2, 9, 48000}, {"Ambisonics", 4, 3, 2, 16, 44100}, {"Ambisonics", 4, 3, 2, 25, 48000}}) {
        Instance sdn(factory, about->id);
        sdn.set("Output format", c.format);
        sdn.flush();
        if (!sdn.open(c.rate, c.in, c.out)) { check(false, text("%s, %d channels: does not open", c.name, c.out)); continue; }
        Sound sent;
        const Sound heard = sdn.play(1.2, .3, &sent), wanted = program(c.kind, c.rate, sent, c.out, c.format == 2);
        double away = 0, loud = 0, weakest = 1e9;
        for (std::size_t o = 0; o < heard.size(); ++o) {
            const double p = peak(heard[o]);
            loud = std::max(loud, p);
            if (!(c.kind == 1 && o == 3)) weakest = std::min(weakest, p); // the low frequencies are silent unless LFE is on
            for (std::size_t i = 0; i < heard[o].size(); ++i) away = std::max(away, std::abs(heard[o][i] - wanted[o][i]));
        }
        check(away < 1e-6 * loud && weakest > 1e-3 && loud < 4, text("%s, %d channels, %.0f Hz: the samples of the Faust program to %.1e, peaks of %.3f to %.3f", c.name, c.out, c.rate, away / loud, weakest, loud));
        sdn.close();
    }
    { // one channel in, a surround input
        Instance sdn(factory, about->id);
        bool good = sdn.open(48000, 1, 2);
        const Sound mono = sdn.play(1, .2);
        good = good && peak(mono[0]) > .01 && peak(mono[1]) > .01;
        sdn.close();
        sdn.set("Output format", 1);
        sdn.set("Bypass", 1);
        sdn.flush();
        good = good && sdn.open(48000, 6, 6);
        Sound sent;
        const Sound same = sdn.play(1, .9, &sent);
        double away = 0;
        for (std::size_t c = 0; c < 6; ++c) for (std::size_t i = 24000; i < same[c].size(); ++i) away = std::max(away, std::abs(same[c][i] - sent[c][i]));
        check(good && away < 1e-6, text("a mono input is heard on both sides; six channels that are bypassed come back as they are, to %.1e", away));
        sdn.close();
    }
    std::string ours;
    double after = 0;
    { // the format changes while it plays, then a room of our own, saved
        Instance sdn(factory, about->id);
        sdn.open(48000, 2, 2);
        sdn.play(.5, .5);
        double most = 0;
        for (const int format : {3, 4, 1, 0}) {
            sdn.set("Output format", format);
            sdn.play(.02, .02);
            idle();
            const Sound x = sdn.play(1, 1);
            most = std::max({most, peak(x[0]), peak(x[1])});
            check(peak(x[0], .5) > .02 && peak(x[1], .5) > .02, text("format %d chosen while it plays: heard, peak %.3f", format, peak(x[0], .5)));
        }
        check(most < 4, text("no burst when the format changes: %.3f at most", most));
        sdn.set("Room width", .3);
        sdn.set("Room shape", 4);
        sdn.set("Wet", 1);
        sdn.play(.1);
        ours = sdn.save();
        after = sdn.get("Room width");
        sdn.close();
    }
    {
        Instance one(factory, about->id), two(factory, about->id);
        const bool loaded = one.load(ours) && two.load(ours);
        check(loaded && ours.size() > 1000 && std::abs(one.get("Room width") - after) < 1e-9 && one.get("Room shape") == 4, text("the state, %zu bytes, gives the room back", ours.size()));
        one.open(48000, 2, 2); two.open(48000, 2, 2);
        const Sound a = one.play(1.5, .3), b = two.play(1.5, .3);
        check(a == b && peak(a[0]) > .01, text("two plugins with the same state give the same samples, peak %.3f", peak(a[0])));
        const Sound tail = one.play(20);
        check(peak(tail[0], .97) < 1e-4, text("then silence: %.1e at the end of 20 s", peak(tail[0], .97)));
        one.close(); two.close();
    }
    entry->deinit();
    std::printf("%d failures\n", failures);
    return failures != 0;
}

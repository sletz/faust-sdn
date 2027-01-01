# Faust SDN

A reverb computed from a room by a **scattering delay network**, as a Faust library, a plugin and a web page. Draw the plan, choose the
materials, place the source and the microphones: a node stands on each wall, on the ceiling and on the floor, and delay lines as long as the
distances join them. No impulse response is recorded.

This is the Faust port of [SDNReverb](https://github.com/pemaceelectro-cmd/SDNReverb) 2.1.0 by Pemace Electro (C++, GPL-3.0). All the
signal processing is Faust, the design of the network included.

> **Patent notice.** The scattering delay network method is patented in the United States (US 8,908,875, De Sena et al., in force until about
> 2032-11-28). Read [docs/PATENTS.md](https://github.com/pemaceelectro-cmd/SDNReverb/blob/main/docs/PATENTS.md) of SDNReverb, section 0,
> before distributing this program, or anything made with its library.

**[Try it in the browser](https://sletz.github.io/faust-sdn/)** ·
**[Plugin](https://github.com/sletz/faust-sdn/releases)** ·
**[Documentation of the library, with its diagrams](docs/sdnreverb.md)**

![The plugin: the network of a rotunda, seen from above](docs/images/plugin.jpg)

*The plugin (iPlug2), with the network of a rotunda.*

![The web page: the network of a basilica](docs/images/web.jpg)

*The web page: the same programs compiled to WebAssembly.*

## What is in it

| | |
| --- | --- |
| [`dsp/sdnreverb.lib`](dsp/sdnreverb.lib) | the library, prefix `sd`: the reverb and its network |
| [`dsp/roomreverb.lib`](dsp/roomreverb.lib) | the room, its images, its microphones and the equalizer: the library of [Faust VibeReverb](https://github.com/sletz/faust-vibereverb), copied at the commit of [`libs.lock`](libs.lock) |
| `dsp/sdnreverb.dsp` | the whole program in stereo; `sdnreverb_surround.dsp` (5.1 and 7.1), `sdnreverb_binaural.dsp` and `sdnreverb_ambisonics.dsp` are the same with another format |
| `dsp/demo.dsp`, `dsp/ambisonics_decoder.dsp` | the dry sounds and the Ambisonic decoder of the web page |
| [`presets/spaces.json`](presets/spaces.json) | the ten spaces of SDNReverb, each in three tones |
| [`plugin/`](plugin) | the iPlug2 plugin: standalone, VST3, CLAP, Audio Unit |
| [`web/`](web) | the page and its AudioWorklet |

SDNReverb is VibeReverb with another late field. The direct sound, the first reflections, the materials, the air and the microphones are the same;
the feedback delay network is replaced by a network that has the shape of the room. **A node** mixes the waves that arrive and sends them back
without any loss. **A line** delays them, and takes in twelve bands what the walls and the air absorb. The network has 6 nodes and
30 lines in a shoebox, up to 19 nodes and 342 lines in a rotunda.

![A shoebox with its six nodes and their fifteen links; a rotunda of sixteen sides from above](docs/images/sdnreverb-room.svg)

## The library

```faust
import("stdfaust.lib");
sd = library("sdnreverb.lib");
rr = library("roomreverb.lib");

// a round chapel of stone under a dome; the listener walks towards the source
chapel = sd.reverb[
  shape = 4; rotundaSides = 8; vaultRise = 5; roomWidth = 14; roomLength = 14; roomHeight = 6;
  sourceX = 7; sourceY = 3; listenerX = 7; listenerY = hslider("listener[unit:m]", 10, 4, 12, 0.1);
  absorption(surface, band) = rr.materialAbsorption(5, chapel.bandFreq(band));
];
process = chapel.dryAndWet : *(dry), *(dry), *(wet), *(wet) :> _, _ with {
  dry = 0.7;
  wet = hslider("wet", 0.5, 0, 1, 0.01) : si.smoo;
};
```

It needs [faust-rs](https://github.com/grame-cncm/faust-rs) 0.10, and does not compile with the C++ `faust`: the design runs in `ondemand`, only while a
control moves, and so do the lines, one after the other, as many times in a sample as the room has lines. Compile with
`-double --timeout 0`; it takes some 15 seconds on an Apple M5 and some 3 GB of memory. Every field is documented in [docs/sdnreverb.md](docs/sdnreverb.md);
`make check-lib` compiles and runs what the documentation shows.

### Its blocks

Four parts of the library work alone, in other programs. All but `turns` also compile with the C++ `faust`.

| | |
| --- | --- |
| `sd.decayFilter(freq, time, delay)` | the losses of a loop, from a decay time in each of 12 bands: for a comb, a string, a feedback delay network. Its gain stays under 0 dB |
| `sd.shoebox` | a small network, written plainly: six surfaces, 30 lines, and what each surface does to a wave is a block of yours. 0.9 % of a core with simple gains |
| `sd.turns(most, states, count, block)` | `sum(n, count, block(n))` where `count` is a signal: partials, filters or voices in a number that changes, for a time that follows it |
| `sd.ambisonicSpread(N, ahead, leftward, upward, angle)` | four sounds around a direction, for a wide source in Ambisonics |

![The four blocks](docs/images/sdnreverb-blocks.svg)

## The plugin

The [releases](https://github.com/sletz/faust-sdn/releases) are for macOS (Apple silicon and Intel) and Windows. The binaries are **not
notarized** by Apple: on macOS, run this on the unpacked folder first.

```sh
xattr -dr com.apple.quarantine "Faust SDN"
```

Then copy the plugins you use into the folders of `~/Library/Audio/Plug-Ins` (`Components`, `VST3`, `CLAP`), or open the application.

- **Room**: drag the source, the listener, the end of their arrows, and the corners of a polygon.
- **Materials**: 22 materials for the walls, the ceiling and the floor; draw on the bars to change a band.
- **Microphones**: the stereo array, the surround tree, the head.
- **Decay**: the reverberation time by frequency, from the room, by hand, or the one trimmed by the other.
- **Network**: its nodes and its links on the plan, how many walls a wall is linked to, how much its lines and its nodes move.
- **Equalizers**: one on the dry sound, one on the reverb. Double click to add or remove a band, wheel for its Q, right click for its type.
- **Output format**, next to the presets: stereo, 5.1, 7.1, binaural or Ambisonics. The VST3 and the CLAP have surround outputs; the Audio Unit and
  the application play the surround formats folded down to stereo.

### Ambisonics

The format that SDNReverb does not have: the channels describe the sound that reaches the listener from every direction, and a decoder after the
plugin makes from them the sound of your loudspeakers, or of headphones. Choose *Ambisonics*, and give the track the number of channels of the
order you want:

| Channels of the track | 4 | 9 | 16 | 25 | 2 |
| --- | :---: | :---: | :---: | :---: | :---: |
| Order | 1 | 2 | 3 | 4 | an XY pair, to listen without a decoder |

- **Convention**: AmbiX (ACN order, SN3D norm), that of the VST3 format and of most decoders.
- **The direct sound and each reflection** come from their direction, height included.
- **The late sound comes from the nodes**: each one is heard from where it is around the listener, spread over four directions at 30 degrees around it,
  for a whole wall sends it back. This is the difference with Faust VibeReverb, whose late field has no direction.
- **The input** is stereo, or mono. When the plugin is bypassed, or with the raw input as dry signal, its two channels are placed at 30 degrees on each
  side of the front.
- The microphones, *Width* and *Spatialization* have no effect: turn or widen the sound in the decoder, or turn the listener.

![Six nodes around the listener, with four directions around each](docs/images/sdnreverb-sphere.svg)

### Building it

With `faust-rs`, the headers of `faust`, CMake and a C++20 compiler:

```sh
make iplug2      # iPlug2 and the VST3 and CLAP SDKs, at pinned versions, in build/iPlug2
make plugin      # build/plugin/out/FaustSDN.{app,vst3,clap,component}; installs nothing
make plugin-test # loads the CLAP as a host does, in each format (macOS)
```

[The workflow](.github/workflows/plugins.yml) builds the same on GitHub, runs Steinberg's validator and `auval` on the macOS plugins, and publishes a
release for each tag `vX.Y.Z`.

## The web page

`make web-serve` serves it on <http://127.0.0.1:8090/web/>; the compiled programs are in the repository. It plays four dry sounds, a sound file or the
microphone (with headphones) in the room, in stereo, in 5.1, in 7.1, for headphones or in Ambisonics. A format is loaded and computed only while it is
chosen; 5.1 and 7.1 need an audio output of 6 or 8 channels, and are folded down to stereo without one.

The page has its own Ambisonic decoder, that of Faust VibeReverb, so the order 4 can be heard at once:

- **Ambisonics (headphones)**. *Turn your head* turns you in the sound: the room is not computed again. The sound is decoded for 32 points of a sphere, and
  the browser plays each through its model of a head.
- **Ambisonics (loudspeakers)**. For 5.1 or 7.1, by the outputs of your interface; with two, an XY pair. Or for **your own loudspeakers**, up to
  32, from a CSV file.
- **Ambisonics (25 channels, AmbiX)**. The channels as they are, for a decoder after the page. This format appears once the audio has started, on an
  interface of 25 outputs or more.

The CSV file has a line for each loudspeaker, with its position in metres: `X` to the right, `Y` ahead, `Z` above the floor. Give the height of your
ears next to the button. The page never sends the file anywhere. It starts like this:

```csv
output,name,X,Y,Z
1,L,-1.8,3.1,1.2
2,R,1.8,3.1,1.2
3,Top,0,0,3.2
4,SW,-2.4,3.6,0.4
```

With `A` and `E` in place of `X`, `Y`, `Z`, it gives directions in degrees: azimuth to the right, elevation up. A name that starts with `SW`, `SUB` or
`LFE` is a subwoofer, which stays silent. The loudspeakers must surround you, and their distances are not corrected. The same decoder can be written as a
Faust program, for Max, Pure Data or a plugin of its own:

```sh
node scripts/layout_decoder.mjs loudspeakers.csv decoder.dsp 1.24      # the ears at 1.24 m
```

The [README of Faust VibeReverb](https://github.com/sletz/faust-vibereverb#ambisonics-in-the-page) says more about these files.

## Checked

### Against the original

`make parity` compiles SDNReverb from its own sources, gives both the same controls and the same sound, and subtracts the results. Each figure is the
level of the worst difference, against that of the original.

| Format | Settings compared | Direct sound | Early reflections | Late sound, worst | Late sound, median | Mix and equalizers |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Stereo | 60 | -83 dB | -63 dB | -45 dB | -67 dB | -84 dB |
| 5.1 and 7.1 | 22 | -83 dB | -70 dB | -60 dB | -68 dB | -83 dB |
| Binaural | 23 | -81 dB | -69 dB | -59 dB | -67 dB | -83 dB |

The late sound of the original as it is differs more: -34 dB at worst, -40 dB in the median. The reason is in the original: it keeps the places in its delay lines in single
precision, and each place is then a fraction of a sample away, which the network carries round for seconds. Compiled with these places in double
precision, it gives the figures of the table.

The network that the plugin and the page draw is that of SDNReverb in 20 000 random rooms. The curves of the equalizers are drawn by formulas apart from the
filters: `tests/eq_curve.mjs` finds them within 2 x 10^-10 dB. The WebAssembly programs differ from the C++ of the plugin by less than -229 dB, and
the plugin gives the samples of the Faust programs, to 5 x 10^-8, in nine combinations of format, channels and sample rate.

`make check-robust` runs [faustcheck](https://github.com/grame-cncm/faustcheck) on the whole stereo program and on the equalizer: controls at their
bounds and jumping between them, second `init`, two minutes at 192 kHz, other sample rates, single against double precision, clicks. Then
`tests/extremes.py` feeds the whole program white noise with each control at its two bounds and with all of them at random bounds, and `make stability`
runs the tests of [Corrected here](#corrected-here), then `tests/memory.cpp`: the lines share one memory, and in six rooms that fill 43 to 88 % of it, each
line keeps its place. The late sound is that of a memory four times as large, to -337 dB.

The noise test takes one second at each of 576 settings in stereo and 563 in Ambisonics, and finds no value that is not a number. With one control at a bound, no
peak passes 200 for a noise of peak 1. With all of them at random bounds but the bands of the equalizers, which stay off, the highest is 5 x 10^3 in stereo and
7 x 10^4 in Ambisonics: loud, as a tiny room that rings for 30 s is, with 24 dB more at the input and at the output, but bounded.

### Ambisonics, against the theory

The original has nothing to compare this format with. `make ambisonics` compares it with the spherical harmonics, computed apart, and with the stereo
format of the port:

| | Worst difference |
| --- | ---: |
| Direct sound and reflections: two cardioids of the order 1 against the XY pair of the stereo format, 4 rooms | -250 dB |
| Gains of the first sound of each of the six nodes, against the harmonics in its four directions | 1 x 10^-15 |
| Its instant, against the distance of the node | 0.44 sample |
| Late sound: level of a cardioid of the order 1 against the stereo format, 4 rooms (0.6 dB in the mean) | 2.6 dB |
| Diffuse field: power of each degree against that of a field without direction | 0.02 dB |
| Diffuse field: highest correlation of two channels among 25 (0: independent) | 0.06 |

The late sound does come from the nodes: the 24 directions of a shoebox explain 94 % of the products of its 25 channels, two by two.

### The blocks, against the theory

`make blocks` compares each one with a computation that shares nothing with it:

| | Worst difference |
| --- | ---: |
| `decayFilter`: gain in the 12 bands, for losses of 0.7 to 3.6 dB | 0.04 dB |
| `decayFilter`: highest gain at 5800 random settings, at four sample rates | under 0 dB |
| `shoebox`: response of the six nodes against the equations of the network, solved at 400 frequencies | -248 dB |
| `shoebox`: gain of the first reflections against 1 / distance of the image | 2 x 10^-16 |
| `turns`: against `sum()`, while the number of turns changes | 5 x 10^-14 |
| `ambisonicSpread`: gains against the spherical harmonics | 7 x 10^-16 |

### The page

`make web-test` checks the decoders of the page: the points of the sphere to -313 dB of the harmonics, the loudspeakers of a file to -141 dB of their
matrix, and the Faust program of a file to 9 x 10^-17.

## What it costs

On one core of an Apple M5, at 48 kHz, once the design is at rest. *Auto* is the usual value of *Wall links*.

| Plugin | Stereo | 5.1 | Binaural | Ambisonics |
| --- | ---: | ---: | ---: | ---: |
| Shoebox, 30 lines | 11 % | 15 % | 12 % | 16 % |
| Basilica, 86 lines | 21 % | 29 % | 24 % | 33 % |
| Rotunda of 12 sides, *Auto*, 102 lines | 24 % | 33 % | 27 % | 38 % |
| Rotunda of 16 sides, *Auto*, 134 lines | 30 % | 40 % | 34 % | 48 % |
| Rotunda of 16 sides, *All walls*, 342 lines | 67 % | 80 % | 70 % | 98 % |

In the largest rotunda, *All walls* leaves little room for anything else, and none in Ambisonics.

The programs of the web page take 18 % of a core in stereo, 22 % for headphones, 23 % in Ambisonics, 27 % in 5.1 and 31 % in 7.1, all in a shoebox, measured in
Node by `make web-parity`. A room of many walls may be too much for the page: *Wall links* lightens it.

**The port takes four to five times the time of the original**, both compiled with the same options:

| Stereo, without the equalizers | SDNReverb | Port | Ratio |
| --- | ---: | ---: | ---: |
| Shoebox, 30 lines | 2.0 % | 10.0 % | 5.0 |
| Basilica, 86 lines | 4.3 % | 20.6 % | 4.8 |
| Rotunda of 12 sides, 102 lines | 5.0 % | 23.5 % | 4.7 |
| Rotunda of 16 sides, 134 lines | 6.7 % | 29.6 % | 4.4 |
| The same, all walls linked, 342 lines | 15.3 % | 65.3 % | 4.3 |

- **SIMD: a factor of 1.6.** The original keeps the filters of all its lines side by side, in single precision, and the compiler computes four lines at
  once. The filters of the port use no SIMD.
- **Double precision: a factor of 1.1**, once the lines are computed one at a time.
- **The rest, a factor of about 2.4, is what remains once these two are taken out; it was not measured apart.** The original does one step for all its
  lines, then the next step. The port goes from line to line, a turn of `ondemand` for each: this is how a Faust program can choose the number of lines while
  it runs. Each turn finds the state and the coefficients of its line in tables, and writes them back even when nothing has changed. Only the filters go
  two lines at a time: the last six of a line, with the first six of the next one.

The first two figures come from the original compiled again without SIMD, then in double precision, in the largest rotunda.

## Known differences with the original

- **Not ported**: the solo of an equalizer band and the spectrum analyzer, the 3D view of the impulse response with its measured decay, undo and A/B
  comparison, the reflections drawn on the plan.
- **Another number of nodes or of links** makes another network. The original keeps both for a while and fades from one to the other in 120 ms. Here the late field
  fades out in 60 ms, then the new network starts from silence: two networks at once would cost twice as much.
- **The design** runs in the audio thread, a part per sample, instead of a thread of its own: a control is heard from the next frame, faded over another.
- **A change of type or of slope** of an equalizer band fades the band out, then in.
- **The presets** set the same controls, but not the state of the original's sessions, which cannot be opened.
- **Extreme settings** are tamed: see [Corrected here](#corrected-here).
- The interface is new.

## Corrected here

**Extreme settings no longer make the sound explode.** On the same 240 random settings, with every control at a bound and the same noise at the input
(`make extremes-both`):

| | SDNReverb 2.1.0 | This port |
| --- | ---: | ---: |
| Settings that give values that are not numbers | 24 | **0** |
| Other settings with a peak over 10 000 | 18 | **0** |
| Settings whose sound still grows at the end | 19 | **0** |
| Highest finite peak | 1 x 10^37 | **2 300** |

**A usual room sounds the same**: the 105 settings of `make parity` are those of the table above.

The cause: the decay in twelve bands is turned into a few filters by least squares. With bands crowded at one end of the spectrum, or neighbours at opposite
extremes, these filters can reach gains of hundreds of dB, and the gain of a line can pass 0 dB: the sound then grows without end.

- **In the lines**, the whole response is kept under 0 dB, with a margin, on the summits between the bands too. `tests/loop_gain.cpp` computes the gain of the
  lines on 3000 random settings with every control at a bound, at 44.1, 48, 96 and 192 kHz: **the highest is -0.02 dB**. As the nodes keep the energy, the
  sound always dies away.
- **In the reflections, the diffuse field and the start of the late field**, the corrections are those of
  [Faust VibeReverb](https://github.com/sletz/faust-vibereverb#corrected-here), whose library this is.

`tests/stability.cpp` listens to the reverb on 60 more settings in each format: its level stays sane and it dies away.

## Licence

GNU General Public License v3, see [LICENSE](LICENSE). The GPL does not grant a licence to the US patent mentioned above.

SDNReverb has the same licence. The model of the room, the network, its presets and most of its methods are the work of Pemace Electro; see [NOTICE](NOTICE)
for who wrote what.

**What the patent means here.** SDNReverb's [docs/PATENTS.md](https://github.com/pemaceelectro-cmd/SDNReverb/blob/main/docs/PATENTS.md) records where each
method comes from and the patents its author knows of. It is not legal advice. The port uses the same methods, so what it says holds here:

- the patent on the network covers **the United States only**, as far as its author found; no European patent was found;
- with *All walls*, and with the usual settings in a shoebox, the network has every element of the first claim: distributing or using it in the
  United States before 2032-11-28 "would very probably infringe". Fewer links are not a safe way round;
- a free licence changes nothing: a patent covers a free download too, and a download offered to users in the United States is the risky case;
- the file lists what can be done before a distribution there: a licence from the holder, no download for the United States, another late reverb, or the
  written opinion of a patent attorney.

**Ambisonics is an addition of the port.** The same file names "directional / spatial FDNs coupled to Ambisonics or object-based rendering" among the areas that its
author left out, because their patents had not been checked. They have not been checked here either.

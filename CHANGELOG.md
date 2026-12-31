# Changes

## 0.6.2

The sound is that of 0.6.1.

- **Audio Unit**: it announces its version to the host. It said 1.0.0 whatever the version. If an older copy stays in another plug-in
  folder, delete it: it announces a higher number.

## 0.6.1

The late sound takes less time to compute, and very large rooms are corrected. The usual rooms sound the same as in 0.6.0.

- **Corrected**: when a room filled most of the memory of the lines, a long line could play the sound of the line next to it. This took a very large room with
  many walls, or a large one at a high sample rate: a rotunda of 16 sides, 40 m wide, at 192 kHz.
- **Faster**: the twelve filters of a line run in two halves, side by side. The plugin takes 9 to 17 % less time in stereo, 5 to 13 % in 5.1, 9 to 14 % for
  headphones and 3 to 6 % in Ambisonics, the most in the rooms of many walls; the page takes 11 to 14 % less in a shoebox.
- **`tests/memory.cpp`**, in `make stability`: rooms that fill the memory sound the same as in a memory four times as large.
- The Windows build no longer fails when the VST3 and the CLAP are linked at the same time.

## 0.6.0

The library has four more public blocks, which work without the reverb. The reverb, the plugin and the page sound the same as in 0.5.0.

- **`decayFilter`**: the losses of a loop, from a decay time in each of 12 bands; its gain stays under 0 dB.
- **`shoebox`**: a small scattering delay network, written plainly: six nodes, 30 lines. It also compiles with the C++ `faust`.
- **`turns`**: runs a block as many times in a sample as a signal says, and adds the results (faust-rs only).
- **`ambisonicSpread`**: four sounds around a direction, for a wide source in Ambisonics.

## 0.5.0

First version: the Faust port of [SDNReverb](https://github.com/pemaceelectro-cmd/SDNReverb) 2.1.0.

- **`sdnreverb.lib`**, a documented Faust library: a reverb computed from a room by a scattering delay network, in stereo, in 5.1 and 7.1, for
  headphones, or in Ambisonics.
- **Ambisonics**, a format that SDNReverb does not have: orders 1 to 4, in the AmbiX convention (ACN, SN3D). Each node of the network is heard
  from its direction.
- **A plugin** (iPlug2) for macOS and Windows: VST3, CLAP, Audio Unit, standalone application; 30 presets, and a drawing of the network.
- **A web page** with the same programs in WebAssembly, and its own Ambisonic decoder for headphones and loudspeakers.
- **Corrected**: at extreme settings the original could give values that are not numbers, or a sound that grows without end. The usual rooms
  sound the same (README, "Corrected here").

To know before installing: the method is patented in the United States until about 2032-11-28 (README, "Licence"). The macOS plugins are
signed ad hoc and not notarized: run `xattr -dr com.apple.quarantine "Faust SDN"` on the unpacked folder. Nobody has played the Windows
build yet.

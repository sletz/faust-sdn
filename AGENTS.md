# Agent instructions for faust-sdn

The Faust port of [SDNReverb](https://github.com/pemaceelectro-cmd/SDNReverb), at the commit of `reference/UPSTREAM_COMMIT`. `README.md`
describes the port, its validation and its known differences.

- `dsp/sdnreverb.lib` is the network and the whole reverb, a documented library. `dsp/roomreverb.lib` and `dsp/roomtables.lib` are the
  room: copies of those of faust-vibereverb, at the commit of `libs.lock`. Never change them here: a correction goes to faust-vibereverb,
  then `make update-libs` takes them again. `extraOf` and `scatteredField` are there for the network; `make check-libs` compares the copies.
- `decayFilter`, `shoebox`, `turns` and `ambisonicSpread`, at the end of the library, work alone: `make blocks` checks them. The reverb does not call them: it
  computes one set of losses for all its lines, and its loop puts its results in tables. They share what both are made of: `_losses` and `_under`
  (`decayFilter`), `_counted`, `_summed` and `_kept` (`turns`), `_apart` (`shoebox`), `_unit` and `_beside` (`ambisonicSpread`). Correct it there, once.
- `dsp/sdnreverb.dsp` is the whole program; the surround, binaural and Ambisonic ones are the same with another `FORMAT`.
- `plugin/` and `web/app.js` find the controls by their **labels**: a label that changes breaks both, and saved sessions.
- `plugin/Network.h` and `web/network.js` draw the same network, `plugin/EqCurve.h` and `web/eq-curve.js` the same curves: change
  them together, then run `make web-parity`. The colours of `plugin/RoomView.h` are those of `web/style.css`.
- `make help` lists the commands. `web/wasm/` and `web/presets.js` are generated and committed: GitHub Pages serves them from `main`.
  `docs/sdnreverb.md` and `tests/sdnreverb_tests.dsp` come from the library (`make lib-doc`), the diagrams from `scripts/gen_diagrams.py`
  (`make diagrams`). `generated/`, `build/` and `plugin/resources/` never are.

## Rules

1. **The C++ of SDNReverb is the reference.** A change of `dsp/` runs `make check`, `make check-robust`, `make web`, `make web-test`,
   `make plugin plugin-test`, `make ambisonics`, `make blocks`, `make web-parity` and `make parity`. Bounds are not loosened to pass; a deliberate departure goes
   into *Known differences* or *Corrected here* of the README.
2. **Double precision**, compiled with `--timeout 0`. Only faust-rs compiles this project: the network needs `ondemand`.
3. **The number of lines is a clock**, not a size: `(N, x) : ondemand(line)` runs `N` times in a sample. Inside, `'` is the line before, not the
   sample before; what lives from a sample to the next is in tables at the number of the line. A state read outside a block is copied.
4. **The network cannot grow.** All the losses are in the lines, and `_under` keeps their gain under 0 dB: `tests/loop_gain.cpp` is the judge.
5. **An error of arity can take all the memory** of the machine: faust-rs 0.10 writes its message without sharing what is common.
   Try an uncertain change under a limit of memory and time.
6. **Speed is measured**, against the version before. `make web` needs `-imcbs`: without it `wasm-opt` leaves the small functions of
   these large programs as calls. The programs take 3 to 5 GB each to compile: no more than three at a time.
7. **The Faust libraries first.** A block that exists in them is called, not written again.
8. **Patents**: the method is patented in the United States. The notice at the top of the README, its section *Licence* and `NOTICE` stay. A new
   method gets a look at `docs/PATENTS.md` of the original first.
9. The version is that of `scripts/version.py`; `CHANGELOG.md` has a section for it. A tag `vX.Y.Z` makes GitHub build and
   publish the release (`.github/workflows/plugins.yml`).

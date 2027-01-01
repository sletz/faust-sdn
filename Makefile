.DEFAULT_GOAL := help

FAUSTRS ?= faust-rs
FAUSTPROBE ?= faustprobe
FAUST ?= faust
PYTHON ?= python3
NODE ?= node
CMAKE ?= cmake
WASMOPT ?= wasm-opt -O3 -imcbs 100000000 --enable-bulk-memory --enable-nontrapping-float-to-int --enable-sign-ext
PORT ?= 8090
JOBS ?= 6
# The folders of faust that have faust/gui/UI.h, faust/gui/meta.h and faust/dsp/dsp.h
FAUST_INC_DIR ?= $(shell $(FAUST) --includedir)
FAUST_ARCH_DIR ?= $(shell $(FAUST) --archdir)
# A checkout of SDNReverb at the commit of reference/UPSTREAM_COMMIT, for parity
SDN ?= $(if $(wildcard ../SDN/src/dsp/Sdn.cpp),../SDN,build/SDN)
# A checkout of Faust VibeReverb, where dsp/roomreverb.lib and dsp/roomtables.lib come from, for update-libs
ROOM ?= ../faust-vibereverb

PROGRAMS = sdnreverb sdnreverb_surround sdnreverb_binaural sdnreverb_ambisonics
PAGES = $(PROGRAMS)
LIBS = dsp/sdnreverb.lib dsp/roomreverb.lib dsp/roomtables.lib
CPP = $(FAUSTRS) -lang cpp -double -i --timeout 0 -A "$(FAUST_ARCH_DIR)" -I "$(FAUST_INC_DIR)" -I dsp -a plugin/faust-class.cpp

.PHONY: help check check-lib check-libs update-libs lib-doc check-robust diagrams cpp web web-serve web-test ambisonics blocks iplug2 plugin plugin-test
.DELETE_ON_ERROR:

help:
	@printf '%s\n' \
	  'Faust SDN: the Faust port of SDNReverb, a reverb computed from a room by a scattering delay network' '' \
	  '  make check         The version, every program of dsp/ compiled, the libraries (check-libs, check-lib)' \
	  '  make check-lib     dsp/sdnreverb.lib: every public function documented, its Usage, Example and Test compiled and run' \
	  '  make check-libs    dsp/roomreverb.lib and dsp/roomtables.lib are those of Faust VibeReverb that libs.lock names' \
	  '  make update-libs   Take them again from ROOM=DIR, a checkout of Faust VibeReverb (default: ../faust-vibereverb)' \
	  '  make lib-doc       Rewrite docs/sdnreverb.md and tests/sdnreverb_tests.dsp from the documentation of the library' \
	  '  make check-robust  faustcheck: extremes, jumps, reinit, long, sr, precision, clicks (faustcheck.json); then every control at its bounds' \
	  '  make stability     The gain of the lines of the network at random settings, sounds that die away, rooms that change while they sound or fill the memory' \
	  '  make web           Compile the programs of the page to web/wasm (committed)' \
	  '  make web-serve     Serve the page on http://127.0.0.1:$(PORT)/web/' \
	  '  make web-test      The Ambisonics of the page: its decoder, the loudspeakers of a file, its AudioWorklet' \
	  '  make cpp           Write the C++ of the programs and the presets to generated/' \
	  '  make iplug2        Download iPlug2 and the VST3 and CLAP SDKs to build/iPlug2, at pinned versions' \
	  '  make plugin        Build the plugin: build/plugin/out/FaustSDN.{app,vst3,clap,component}' \
	  '  make plugin-test   Load the CLAP as a host does: the samples of the Faust programs, the formats, the state (macOS)' \
	  '  make parity        The reverb and what surrounds it, in the three formats, against SDNReverb' \
	  '  make ambisonics    The Ambisonic format against the theory and against the stereo format (needs numpy)' \
	  '  make blocks        decayFilter, shoebox, turns and ambisonicSpread against the theory (needs numpy)' \
	  '  make web-parity    The programs of the page against the C++ of the plugin' \
	  '  make extremes-both SDNReverb and the port at the same extreme settings' \
	  '  make diagrams      Rewrite the diagrams of docs/images' '' \
	  'SDN=DIR for parity: a checkout of SDNReverb (default: ../SDN, or else downloaded to build/SDN).' \
	  'Needs faust-rs 0.10 (the network uses ondemand), faustprobe, Node 18; for make web wasm-opt (binaryen); for make cpp the headers of faust;' \
	  'for the plugin CMake and a C++20 compiler; for check-robust: python3 -m pip install faustcheck'

# The whole program takes 3 to 5 GB to compile: two at a time
check:
	$(PYTHON) scripts/version.py
	$(MAKE) check-libs
	ls dsp/*.dsp | xargs -P 2 -I{} $(FAUSTRS) --timeout 0 -double -I dsp {} -o /dev/null
	$(MAKE) check-lib

check-lib:
	FAUSTRS="$(FAUSTRS)" FAUSTPROBE="$(FAUSTPROBE)" FAUST="$(FAUST)" $(PYTHON) scripts/check_lib.py

# The libraries of Faust VibeReverb, copied in dsp/: libs.lock says from which commit
check-libs:
	$(PYTHON) scripts/shared_libs.py

update-libs:
	$(PYTHON) scripts/shared_libs.py $(ROOM)

lib-doc:
	FAUSTRS="$(FAUSTRS)" FAUSTPROBE="$(FAUSTPROBE)" FAUST="$(FAUST)" $(PYTHON) scripts/check_lib.py --write

check-robust:
	for s in extremes jumps reinit long sr precision clicks; do $(PYTHON) -m faustcheck $$s faustcheck.json -j 2 || exit 1; done
	$(PYTHON) tests/extremes.py
	$(MAKE) stability

diagrams:
	$(PYTHON) scripts/gen_diagrams.py

ambisonics:
	FAUSTPROBE="$(FAUSTPROBE)" $(PYTHON) tests/ambisonics.py

# The four blocks of the library that work alone, then the highest gain of the decay filter at random settings
blocks: build/parity/decay_filter
	FAUSTPROBE="$(FAUSTPROBE)" $(PYTHON) tests/blocks.py
	printf '%s\n' '2000 44100' '2000 48000' '1000 96000' '800 192000' | xargs -P 4 -L 1 build/parity/decay_filter
build/parity/decay_filter_dsp.h: tests/blocks.dsp $(LIBS) plugin/faust-class.cpp
	@mkdir -p build/parity
	$(CPP) -cn Program -pn filtered $< -o $@
build/parity/decay_filter: tests/decay_filter.cpp build/parity/decay_filter_dsp.h
	$(CXX) -std=c++17 -O2 -I build/parity -DHEADER='"decay_filter_dsp.h"' $< -o $@

# ---- C++
cpp: $(PROGRAMS:%=generated/%.cpp) $(PROGRAMS:%=generated/%_dsp.h) generated/Presets.h

generated/%_dsp.h: dsp/%.dsp dsp/sdnreverb.dsp $(LIBS) plugin/faust-class.cpp
	@mkdir -p generated
	$(CPP) -cn $*_dsp $< -o $@

generated/%.cpp: Makefile
	@mkdir -p generated
	@printf '#define FAUSTFLOAT double\n#include "$*_dsp.h"\nnamespace rooms { dsp *new_$*() { return new $*_dsp; } }\n' > $@

generated/Presets.h web/presets.js: %: scripts/embed_presets.py presets/spaces.json dsp/roomreverb.lib dsp/roomtables.lib
	$(PYTHON) scripts/embed_presets.py $@

# ---- Web
web: $(PAGES:%=web/wasm/%.wasm) web/wasm/ambisonics_decoder.wasm web/wasm/demo.wasm web/presets.js

web/wasm/%.wasm: dsp/%.dsp dsp/sdnreverb.dsp $(LIBS)
	@mkdir -p web/wasm
	$(FAUSTRS) -lang wasm -double --timeout 0 -I dsp $< -o $@
	$(WASMOPT) $@ -o $@

web-test:
	$(NODE) tests/layout.mjs
	$(NODE) tests/processor.mjs
	FAUSTPROBE="$(FAUSTPROBE)" $(NODE) tests/layout_decoder.mjs

web-serve:
	$(PYTHON) scripts/web_serve.py $(PORT)

# ---- Plugin
iplug2:
	scripts/fetch_iplug2.sh

plugin: cpp
	$(CMAKE) -S plugin -B build/plugin -DCMAKE_BUILD_TYPE=Release -DFAUST_INCLUDE_DIR="$(FAUST_INC_DIR)" $(CMAKE_FLAGS)
	$(CMAKE) --build build/plugin --config Release --parallel $(JOBS)

plugin-test:
	$(CXX) -std=c++20 -O1 -I build/iPlug2/Dependencies/IPlug/CLAP_SDK/include -I plugin -I "$(FAUST_INC_DIR)" tests/clap_host.cpp build/plugin/librooms_dsp.a -framework CoreFoundation -o build/clap_host
	build/clap_host build/plugin/out/FaustSDN.clap/Contents/MacOS/FaustSDN "$(CURDIR)/build/plugin/out/FaustSDN.clap"

include tests/parity.mk

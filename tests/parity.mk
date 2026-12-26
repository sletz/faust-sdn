# make parity: the reverb and what surrounds it against SDNReverb, compiled from its own sources (../SDN or build/SDN, or SDN=DIR).
# SDNReverb sets the SSE flags of its processors; on an ARM machine sse2neon.h (MIT) stands for them.
REF = AttenuationEq EarlyDiffuse EarlyReflections ParametricEq ReflectionEq ReverbEngine Sdn
PARITYFLAGS = -std=c++20 -O1 -ffp-contract=off -I build/parity/shim -I $(SDN)/src -I build/parity
SSE2NEON = 92f6de174717aef09033ad21568d5bb9e5470404
REVERBS = reverb_parts reverb_parts_surround reverb_parts_binaural
# The programs that have an original to be compared with
PORTED = sdnreverb sdnreverb_surround sdnreverb_binaural
HEARD = $(REVERBS) reverb_parts_ambisonics
# The same reverb, with a large memory and with one that large rooms fill
MEMORIES = reverb_parts reverb_parts_tight
FORMAT_reverb_parts = 0
FORMAT_reverb_parts_surround = 1
FORMAT_reverb_parts_binaural = 2
FORMAT_sdnreverb = 0
FORMAT_sdnreverb_surround = 1
FORMAT_sdnreverb_binaural = 2
.PHONY: parity web-parity stability extremes-both

# The network cannot grow: every line stays under 0 dB, whatever the settings; every sound dies away; the room can change while it sounds;
# each line keeps its place in the memory when a large room fills it.
stability: build/parity/loop_gain $(HEARD:%=build/parity/stability_%) build/parity/changes $(MEMORIES:%=build/parity/memory_%)
	printf '%s\n' 44100 48000 96000 192000 | xargs -P 4 -I{} build/parity/loop_gain 1000 {}
	printf '%s\n' $(HEARD) | xargs -P 3 -I{} sh -c 'build/parity/stability_{} 60 48000 2'
	build/parity/changes -90
	build/parity/memory_reverb_parts build/parity/memory.f32
	build/parity/memory_reverb_parts_tight build/parity/memory.f32 -120
build/parity/changes: tests/changes.cpp build/parity/reverb_parts_dsp.h
	$(CXX) -std=c++17 -O2 -I build/parity -DHEADER='"reverb_parts_dsp.h"' $< -o $@
$(MEMORIES:%=build/parity/memory_%): build/parity/memory_%: tests/memory.cpp build/parity/%_dsp.h
	$(CXX) -std=c++17 -O2 -I build/parity -DHEADER='"$*_dsp.h"' $< -o $@
build/parity/loop_filters_dsp.h: tests/loop_filters.dsp dsp/sdnreverb.dsp $(LIBS) plugin/faust-class.cpp
	@mkdir -p build/parity
	$(CPP) -cn Program $< -o $@
build/parity/loop_gain: tests/loop_gain.cpp build/parity/loop_filters_dsp.h
	$(CXX) -std=c++17 -O2 -I build/parity -DHEADER='"loop_filters_dsp.h"' $< -o $@
$(HEARD:%=build/parity/stability_%): build/parity/stability_%: tests/stability.cpp build/parity/%_dsp.h
	$(CXX) -std=c++17 -O2 -I build/parity -DHEADER='"$*_dsp.h"' $< -o $@

build/parity/shim/ready:
	@mkdir -p build/parity/shim
	case "$$(uname -m)" in arm64|aarch64) \
	  curl -fsSL -o build/parity/shim/sse2neon.h https://raw.githubusercontent.com/DLTcollab/sse2neon/$(SSE2NEON)/sse2neon.h && \
	  echo '#include "sse2neon.h"' > build/parity/shim/xmmintrin.h ;; esac
	touch $@

build/SDN:
	git init -q $@
	cd $@ && git fetch -q --depth 1 https://github.com/pemaceelectro-cmd/SDNReverb.git "$$(cat ../../reference/UPSTREAM_COMMIT)" && git checkout -q FETCH_HEAD

$(REF:%=build/parity/%.o): build/parity/%.o: build/parity/shim/ready | $(SDN)
	$(CXX) $(PARITYFLAGS) -c $(SDN)/src/dsp/$*.cpp -o $@

# The same, with the delays of its network in double precision (tests/double_delays.py)
DOUBLEFLAGS = $(subst -I $(SDN)/src,-I build/parity/double/src,$(PARITYFLAGS))
build/parity/double/ready: tests/double_delays.py | $(SDN)
	$(PYTHON) tests/double_delays.py $(SDN)/src build/parity/double/src
	touch $@
$(REF:%=build/parity/double/%.o): build/parity/double/%.o: build/parity/double/ready build/parity/shim/ready
	$(CXX) $(DOUBLEFLAGS) -c build/parity/double/src/dsp/$*.cpp -o $@
$(REVERBS:%=build/parity/double/compare_%): build/parity/double/compare_%: tests/compare_reverb.cpp tests/settings.h tests/spaces.h build/parity/%_dsp.h $(REF:%=build/parity/double/%.o)
	$(CXX) $(DOUBLEFLAGS) -DFORMAT=$(FORMAT_$*) $< $(REF:%=build/parity/double/%.o) -o $@

$(PAGES:%=build/parity/%_dsp.h): build/parity/%_dsp.h: dsp/%.dsp dsp/sdnreverb.dsp $(LIBS) plugin/faust-class.cpp build/parity/shim/ready
	$(CPP) -cn Program $< -o $@
$(HEARD:%=build/parity/%_dsp.h) build/parity/reverb_parts_tight_dsp.h: build/parity/%_dsp.h: tests/%.dsp dsp/sdnreverb.dsp $(LIBS) plugin/faust-class.cpp build/parity/shim/ready
	$(CPP) -cn Program $< -o $@

$(REVERBS:%=build/parity/compare_%): build/parity/compare_%: tests/compare_reverb.cpp tests/settings.h tests/spaces.h build/parity/%_dsp.h $(REF:%=build/parity/%.o) | $(SDN)
	$(CXX) $(PARITYFLAGS) -DFORMAT=$(FORMAT_$*) $< $(REF:%=build/parity/%.o) -o $@
$(PORTED:%=build/parity/compare_%): build/parity/compare_%: tests/compare_chain.cpp tests/settings.h build/parity/%_dsp.h $(REF:%=build/parity/%.o) | $(SDN)
	$(CXX) $(PARITYFLAGS) -DFORMAT=$(FORMAT_$*) $< $(REF:%=build/parity/%.o) -o $@

# Both at the same extreme settings, for the README
extremes-both: build/parity/extremes_both
	build/parity/extremes_both 240
build/parity/extremes_both: tests/extremes_both.cpp tests/settings.h build/parity/reverb_parts_dsp.h $(REF:%=build/parity/%.o) | $(SDN)
	$(CXX) $(PARITYFLAGS) -O2 $< $(REF:%=build/parity/%.o) -o $@

# The WebAssembly of the page against the C++ of the plugin
$(PAGES:%=build/parity/render_%): build/parity/render_%: tests/render.cpp build/parity/%_dsp.h
	$(CXX) -std=c++17 -O1 -ffp-contract=off -I build/parity -DHEADER='"$*_dsp.h"' $< -o $@

# The worst accepted, in dB: of the direct sound, of the reflections, of the late field; then of the whole without its late field.
# SDNReverb keeps the places in its delay lines in single precision, and its late field differs by some -36 dB from that of the same
# program in double precision: the second comparison, with these places in double precision, is the severe one.
parity: $(REVERBS:%=build/parity/compare_%) $(REVERBS:%=build/parity/double/compare_%) $(PORTED:%=build/parity/compare_%)
	for f in $(REVERBS); do build/parity/compare_$$f -80 -62 -33 || exit 1; done
	for f in $(REVERBS); do build/parity/double/compare_$$f -80 -62 -45 || exit 1; done
	for f in $(PORTED); do build/parity/compare_$$f -78 || exit 1; done

# The page against the plugin, then what both draw: the equalizers against the filter, the network against that of SDNReverb
web-parity: $(PAGES:%=build/parity/render_%) build/parity/network
	for f in $(PAGES); do build/parity/render_$$f build/parity/$$f.f64 && $(NODE) tests/web_parity.mjs $$f build/parity/$$f.f64 || exit 1; done
	build/parity/render_sdnreverb_surround build/parity/sdnreverb_7.1.f64 7.1=1 LFE=1 && $(NODE) tests/web_parity.mjs sdnreverb_surround build/parity/sdnreverb_7.1.f64 7.1=1 LFE=1
	FAUSTPROBE="$(FAUSTPROBE)" $(NODE) tests/eq_curve.mjs
	build/parity/network build/parity/rooms.json && $(NODE) tests/network.mjs build/parity/rooms.json
build/parity/network: tests/network.cpp plugin/Network.h build/parity/Sdn.o build/parity/AttenuationEq.o | $(SDN)
	$(CXX) $(PARITYFLAGS) $< build/parity/Sdn.o build/parity/AttenuationEq.o -o $@

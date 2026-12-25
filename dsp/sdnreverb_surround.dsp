declare name "Faust SDN surround";
declare author "Grame, after SDNReverb by Pemace Electro";
declare copyright "Copyright (C) 2026 Pemace Electro (SDNReverb), Grame (Faust port)";
declare license "GPL-3.0-only";
declare version "0.5.0";

process = library("sdnreverb.dsp")[FORMAT = 1;].process;

declare name "Faust SDN Ambisonics";
declare author "Grame, after SDNReverb by Pemace Electro";
declare copyright "Copyright (C) 2026 Pemace Electro (SDNReverb), Grame (Faust port)";
declare license "GPL-3.0-only";
declare version "0.6.1";

process = library("sdnreverb.dsp")[FORMAT = 3;].process;

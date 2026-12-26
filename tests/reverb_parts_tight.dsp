// The parts of the reverb in stereo, with a memory for 48 kHz only: large rooms fill it (memory.cpp).
process = library("sdnreverb.dsp").theReverb[maxRate = 48000;].parts;

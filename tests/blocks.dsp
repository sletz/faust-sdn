// The blocks of dsp/sdnreverb.lib, for tests/blocks.py: one definition for each test.
import("stdfaust.lib");
sd = library("sdnreverb.lib");
rr = library("roomreverb.lib");

// decayFilter: 12 frequencies, 12 times and a delay (tests/decay_filter.cpp); the usual one, alone and in a loop
filtered = sd.decayFilter(\(b).(hslider("freq %2b", 1000, 20, 20000, 0.01)), \(b).(hslider("time %2b", 1, 0.05, 30, 0.001)), hslider("delay", 1000, 1, 100000, 0.01));
bands(b) = ba.take(b + 1, (63, 100, 160, 250, 400, 630, 1000, 1600, 2500, 4000, 6300, 10000));
times(b) = ba.take(b + 1, (3.4, 3.2, 3.0, 2.7, 2.4, 2.2, 2.0, 1.8, 1.6, 1.3, 1.0, 0.7));
usual = sd.decayFilter(bands, times, 2000);
looped = + ~ (de.delay(8192, 1999) : usual);

// shoebox: each surface sends back its own part of the waves
walls(k) = *(ba.take(k + 1, (0.7, 0.75, 0.6, 0.65, 0.5, 0.8)));
box = sd.shoebox[roomWidth = 7.3; roomLength = 9.1; roomHeight = 3.7; sourceX = 2.2; sourceY = 1.9; sourceZ = 1.5; listenerX = 4.9; listenerY = 6.4; listenerZ = 1.2; wall(k) = walls(k);];
network = _ <: box.direct, box.nodes;
lossless = sd.shoebox[wall(k) = _;].nodes;
sent = 0 : ! : par(k, 6, par(i, 3, box.directionOf(box.node(k), i)));

// turns: a bank of partials, and the same without tables; then a block with an input and two outputs
partial(n) = \(p).(ma.frac(p + 110 * (n + 1) / ma.SR) <: _, sin(2 * ma.PI * _) / (n + 1));
count = hslider("count", 20, 0, 64, 1);
bank = sd.turns(64, 1, count, partial);
plainBank = sum(i, 64, gated(i)) with { gated(i) = (*(i < count') : partial(i)) ~ _ : !, *(i < count); };
echoes(n) = \(a, b, x).(b * 0.5 + x, a, a / (n + 1), b); // two states, one input, two outputs
comb = no.noise : sd.turns(16, 2, count, echoes);
plainComb = no.noise <: par(i, 16, gated(i)) :> _, _ with { gated(i) = (\(a, b).(a * (i < min(16, count)'), b * (i < min(16, count)')), _ : echoes(i)) ~ (_, _) : !, !, *(i < min(16, count)), *(i < min(16, count)); };

// ambisonicSpread
spread = sd.ambisonicSpread(4, hslider("x", 1, -1, 1, 0.0001), hslider("y", 0, -1, 1, 0.0001), hslider("z", 0, -1, 1, 0.0001), hslider("angle", 29.67, 0, 80, 0.01));

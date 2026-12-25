// The losses of each line of the network, as they are designed. While `Read` is held, a line per sample: its number (-1: there is no
// such line), then its 12 sections of 5 coefficients, its level, its length in samples.
sd = library("sdnreverb.lib"); ba = library("basics.lib");
theReverb = library("sdnreverb.dsp").theReverb;
read = button("Read");
n = (\(y).(ba.if(read, y + 1, -1))) ~ _;
W = theReverb.netWalls; others = theReverb.netOthers; links = theReverb.netLinks;
process = ba.if(read & (n < theReverb.netLines), n, -1), par(q, 12, ofLine(q, sections(q))), ofLine(0, rest) with {
  ofLine(q, f) = (read, n, W, others, links, theReverb.materials, theReverb.topLow, theReverb.topHigh, theReverb.freqFor(q), theReverb.qFor(q), theReverb.lineSettingsFor(\(s).(theReverb.lossOf(s, q))))
    : ondemand(\(n, W, others, links, materials, low, high, freq, Q).(sd._named(theReverb.settings, f(n, W, others, links, materials, low, high, freq, Q))));
  class(n, W, others, links, h) = (theReverb.layout(n, W, others, links, 1, h) : ba.selector(0, 6)) >> 15;
  length(n, W, others, links, h) = theReverb.layout(n, W, others, links, 1, h) : ba.selector(3, 6);
  sections(q, n, W, others, links, materials, low, high, freq, Q, h) = theReverb.sectionOf(class(n, W, others, links, h), length(n, W, others, links, h), materials, 0, q, freq, Q, h);
  rest(n, W, others, links, materials, low, high, freq, Q, h) = theReverb.levelOf(class(n, W, others, links, h), length(n, W, others, links, h), materials, low, high, h), length(n, W, others, links, h);
};

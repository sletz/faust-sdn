#!/usr/bin/env python3
"""Copies the sources of SDNReverb with the delays of its network in double precision.

    double_delays.py SDN_SOURCES DESTINATION

The original keeps the position of its moving delays in single precision: a delay of 4000 samples is known to
0.0002 sample, so the moment when it passes a whole sample, where the interpolation changes, moves by one sample
or two. With this copy, `make parity` tells that rounding from an error of the port. Nothing else changes."""
import pathlib, shutil, sys

EDITS = {
    'Sdn.h': [
        ('std::array<float, kMaxLines> mCurrent', 'std::array<double, kMaxLines> mCurrent'),
        ('std::array<float, kMaxLines> mApLengthF', 'std::array<double, kMaxLines> mApLengthF'),
        ('std::array<float, kMaxLines> mTarget', 'std::array<double, kMaxLines> mTarget'),
        ('std::array<float, kMaxLines> mOscCos', 'std::array<double, kMaxLines> mOscCos'),
    ],
    'Sdn.cpp': [
        ('mOscCos[static_cast<size_t>(i)] = static_cast<float>', 'mOscCos[static_cast<size_t>(i)] = static_cast<double>'),
        ('mOscSin[static_cast<size_t>(i)] = static_cast<float>', 'mOscSin[static_cast<size_t>(i)] = static_cast<double>'),
        ('mOscRotC[static_cast<size_t>(i)] = static_cast<float>', 'mOscRotC[static_cast<size_t>(i)] = static_cast<double>'),
        ('mOscRotS[static_cast<size_t>(i)] = static_cast<float>', 'mOscRotS[static_cast<size_t>(i)] = static_cast<double>'),
        ('mCurrent[static_cast<size_t>(l)] = static_cast<float>', 'mCurrent[static_cast<size_t>(l)] = static_cast<double>'),
        ('mApLengthF[li] = static_cast<float>', 'mApLengthF[li] = static_cast<double>'),
        ('mTarget[li] = static_cast<float>', 'mTarget[li] = static_cast<double>'),
        ('constexpr float kMaxGlide = 1.f / 16.f', 'constexpr double kMaxGlide = 1. / 16.'),
        ('const float c = mOscCos', 'const double c = mOscCos'),
        ('const float sn = mOscSin', 'const double sn = mOscSin'),
        ('const float d = std::max(2.f, mCurrent', 'const double d = std::max(2., mCurrent'),
        ('const float fl = static_cast<float>(static_cast<int>(d - 0.5f))', 'const double fl = static_cast<int>(d - 0.5)'),
        ('const float frac = d - fl', 'const float frac = static_cast<float>(d - fl)'),
        ('readPos[l] = fl', 'readPos[l] = static_cast<float>(fl)'),
        ('const float mag = std::sqrt(mOscCos', 'const double mag = std::sqrt(mOscCos'),
    ],
}

source, destination = map(pathlib.Path, sys.argv[1:])
shutil.copytree(source, destination, dirs_exist_ok=True)
for name, edits in EDITS.items():
    file = destination / 'dsp' / name
    text = file.read_text(encoding='utf-8-sig')
    for old, new in edits:
        if text.count(old) != 1:
            sys.exit(f'{name}: "{old}" is there {text.count(old)} times, not once')
        text = text.replace(old, new)
    file.write_text(text)

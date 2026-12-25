#!/usr/bin/env python3
"""The blocks of dsp/sdnreverb.lib against computations that share nothing with them (tests/blocks.dsp has the programs):
- decayFilter: its gain in each band, and the decay of a loop, against the times that were asked (tests/decay_filter.cpp looks for its highest gain);
- shoebox: the response of the network against the solution of its equations at each frequency, with the responses of the interpolated delays; the first
  reflections against the images of the source; without losses, the energy of the waves is kept;
- turns: the same samples as sum(), while the number of turns changes;
- ambisonicSpread: its gains against the spherical harmonics, the angle of its four directions, its power.

  python3 tests/blocks.py       FAUSTPROBE: the program; needs numpy
"""
import os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
PROBE, RATE = os.environ.get("FAUSTPROBE", "faustprobe"), 48000
FILE = os.path.join("tests", "blocks.dsp")
failed = 0


def check(name, value, limit, unit=""):
    global failed
    good = value <= limit
    failed += not good
    print(f"{'ok  ' if good else 'FAIL'} {name}: {value:.3g}{unit} (limit {limit:g}{unit})")


def probe(*args):
    r = subprocess.run([PROBE, "--double", "-I", "dsp", "--sr", str(RATE), "--quiet", *args], capture_output=True, text=True, cwd=ROOT)
    if r.returncode and "--compare" not in args:
        sys.exit(f"{args}: {r.stderr[:1500]}")
    return r


def render(name, frames, *args):
    with tempfile.TemporaryDirectory() as tmp:
        probe("-n", str(frames), "--out", os.path.join(tmp, "x.npy"), "-pn", name, *args, FILE)
        return np.load(os.path.join(tmp, "x.npy")).reshape(frames, -1)


# ---- decayFilter
FREQ = np.array([63, 100, 160, 250, 400, 630, 1000, 1600, 2500, 4000, 6300, 10000])
TIME = np.array([3.4, 3.2, 3.0, 2.7, 2.4, 2.2, 2.0, 1.8, 1.6, 1.3, 1.0, 0.7])


def decay_filter():
    h = render("usual", 1 << 17)[:, 0]
    t = np.arange(len(h))
    level = np.array([20 * np.log10(abs(h @ np.exp(-2j * np.pi * f * t / RATE))) for f in FREQ])
    check("decayFilter, 2000 samples, gain in the 12 bands", np.abs(level + 60 * 2000 / RATE / TIME).max(), 0.05, " dB")


# ---- shoebox, the room of tests/blocks.dsp
SIZE, S, L = np.array([7.3, 9.1, 3.7]), np.array([2.2, 1.9, 1.5]), np.array([4.9, 6.4, 1.2])
WALL = np.array([0.7, 0.75, 0.6, 0.65, 0.5, 0.8])


def node(k):
    """Where the segment from the image of the source to the listener meets the surface k."""
    a, plane = k // 2, (k % 2) * SIZE[k // 2]
    image = S.copy()
    image[a] = 2 * plane - S[a]
    u = (plane - image[a]) / (L[a] - image[a])
    return image + u * (L - image), np.linalg.norm(image - L)


def lagrange(d, z):
    """de.fdelay3: its 4 delays and their weights."""
    whole = int(d - 1.000005)
    f = d - whole
    return sum(z ** (whole + i) * np.prod([(f - j) / (i - j) for j in range(4) if j != i]) for i in range(4))


def allpass(d, z):
    """de.fdelay1a."""
    whole = int(d - 0.49999)
    eta = (1 - (d - whole)) / (1 + (d - whole))
    return z ** whole * (eta + z) / (1 + eta * z)


def shoebox():
    n = 1 << 17
    y = render("network", n)
    nodes, images = zip(*(node(k) for k in range(6)))
    dist = lambda a, b: np.linalg.norm(a - b)
    steps = lambda d: d / 343 * RATE
    check("shoebox, instant of the first reflections", max(abs(np.argmax(np.abs(y[:int(steps(images[k])) + 3, k + 1])) - steps(images[k])) for k in range(6)), 1.0, " sample")
    H = np.fft.rfft(y, axis=0)
    worst = 0
    pairs = [(k, i) for k in range(6) for i in range(6) if i != k]           # the wave that leaves k for i
    index = {p: q for q, p in enumerate(pairs)}
    for b in np.linspace(3, n // 2 - 3, 400).astype(int):
        z = np.exp(-2j * np.pi * b / n)
        # what arrives on k from i: the wave (i, k) after its delay; what leaves: twice the mean, less the wave, with half of the source on each
        A, B, src = np.eye(30, dtype=complex), np.zeros(30, dtype=complex), [lagrange(steps(dist(S, nodes[k])), z) / dist(S, nodes[k]) for k in range(6)]
        for k, i in pairs:
            for j in range(6):
                if j != k:
                    c = WALL[k] * (2 / 5 - (j == i))
                    A[index[k, i], index[j, k]] -= c * z * allpass(steps(dist(nodes[j], nodes[k])) - 1, z)
                    B[index[k, i]] += c * src[k] / 2
        waves = np.linalg.solve(A, B)
        for k in range(6):
            heard = 2 / 5 * sum(waves[index[k, i]] for i in range(6) if i != k) * lagrange(steps(dist(nodes[k], L)), z) / (1 + dist(nodes[k], L) / dist(S, nodes[k]))
            worst = max(worst, abs(H[b, k + 1] - heard) / np.abs(H[:, k + 1]).max())
        worst = max(worst, abs(H[b, 0] - lagrange(steps(dist(S, L)), z) / dist(S, L)) * dist(S, L))
    check("shoebox, response of the direct sound and of the six nodes against the equations", 20 * np.log10(worst), -200, " dB")
    # gain of the first reflections, where the second ones come late enough to be told from them
    later = lambda k: steps(min(dist(S, nodes[i]) + dist(nodes[i], nodes[k]) for i in range(6) if i != k) - dist(S, nodes[k]))
    first = [abs(y[:int(steps(images[k])) + 6, k + 1].sum() / WALL[k] * images[k] - 1) for k in range(6) if later(k) > 8]
    check(f"shoebox, gain of {len(first)} of the first reflections against 1 / distance of the image", max(first), 1e-9)
    ways = render("sent", 1, "--in", "zero")[0].reshape(6, 3)
    true = [((lambda v: np.array([-v[1], -v[0], v[2]]) / np.linalg.norm(v))(p - L)) for p in nodes]
    check("shoebox, directions of the nodes", np.abs(ways - true).max(), 1e-12)
    # without losses: the level does not move after one minute
    y = render("lossless", 60 * RATE)
    e = [np.mean(y[a * RATE:(a + 5) * RATE] ** 2) for a in (5, 55)]
    check("shoebox without losses, level after one minute", abs(10 * np.log10(e[1] / e[0])), 0.3, " dB")


# ---- turns
def turns():
    changes = [a for frame, count in ((3000, 40), (5000, 7), (5001, 8), (9000, 0), (9100, 33), (15000, 16)) for a in ("--at", str(frame), f"count={count}")]
    for a, b, what in (("bank", "plainBank", "64 partials"), ("comb", "plainComb", "a block with an input and two outputs")):
        x, y = (render(n, 20000, "--in", "zero", *changes) for n in (a, b))
        check(f"turns, {what}, against sum()", np.abs(x - y).max() / np.abs(y).max(), 1e-12)


# ---- ambisonicSpread
def harmonics(d):
    """Order 4, ACN, SN3D, from the associated polynomials of Legendre."""
    from math import factorial
    x, y, z = d
    az, s, out = np.arctan2(y, x), np.hypot(x, y), []
    P = {(0, 0): 1.0}
    for m in range(1, 5):
        P[m, m] = (2 * m - 1) * s * P[m - 1, m - 1]
    for m in range(5):
        for l in range(m + 1, 5):
            P[l, m] = ((2 * l - 1) * z * P[l - 1, m] - (l + m - 1) * P.get((l - 2, m), 0)) / (l - m)
    for l in range(5):
        for m in range(-l, l + 1):
            k = np.sqrt((2 - (m == 0)) * factorial(l - abs(m)) / factorial(l + abs(m)))
            out.append(k * P[l, abs(m)] * (np.cos(m * az) if m >= 0 else np.sin(-m * az)))
    return np.array(out)


def spread():
    worst, angle, power, middle = 0, 0, 0, 0
    for v, a in (((1, 0, 0), 29.67), ((0.3, -0.5, 0.4), 29.67), ((-0.2, 0.1, 0.95), 45), ((0.1, 0.3, -0.9), 10), ((0, 0, 1), 29.67)):
        d = np.array(v) / np.linalg.norm(v)
        sets = [a for n, x in zip(("x", "y", "z", "angle"), (*v, a)) for a in ("--set", f"/blocks/{n}={x}")]
        four = [render("spread", 1, "--in", f"impulse:{p}", *sets)[0] * 2 for p in range(4)]
        ways = [np.array([g[3], g[1], g[2]]) for g in four]
        worst = max(worst, max(np.abs(g - harmonics(w)).max() for g, w in zip(four, ways)))
        angle = max(angle, max(abs(np.degrees(np.arccos(np.clip(w @ d, -1, 1))) - a) for w in ways))
        middle = max(middle, np.abs(np.cross(sum(ways), d)).max())
        power = max(power, abs(sum((g[0] / 2) ** 2 for g in four) - 1))
    check("ambisonicSpread, its gains against the harmonics of its four directions", worst, 1e-9)
    check("ambisonicSpread, angle from the direction asked", angle, 1e-5, " degrees")
    check("ambisonicSpread, the middle of the four beside the direction asked", middle, 1e-9)
    check("ambisonicSpread, power of four different sounds of power 1/4 each, beside 1/4", power, 1e-12)


for part in (decay_filter, shoebox, turns, spread):
    part()
print(f"blocks: {failed} failed")
sys.exit(failed > 0)

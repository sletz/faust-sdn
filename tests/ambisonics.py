#!/usr/bin/env python3
"""The Ambisonic format, which SDNReverb does not have: against the theory of AmbiX, and against the stereo format.

  - the gains of `ambisonicGains`, and those of the direct sound of a source around the listener: the spherical harmonics,
    computed here by the recurrence of the Legendre functions (ACN order, SN3D norm);
  - the direct sound and the reflections: two cardioids made of the first four channels give what the XY pair of the stereo
    format hears;
  - the network: its nodes are where the first reflections meet the surfaces, computed here by the images of the source. The first
    sound that each node sends has the gains of its direction, and the late sound comes from the 24 directions around the six nodes, no
    two of them alike;
  - the diffuse field that comes before it: the channels of the degree d have a power of 1 / (2 d + 1), and no two channels are alike;
  - the whole program: fewer channels are those of a lower order, two are an XY pair, and the bypass is the raw input.

  python3 tests/ambisonics.py        (needs numpy; a minute)
"""
import os, subprocess, sys, tempfile, warnings
from concurrent.futures import ThreadPoolExecutor
from math import atan2, cos, factorial, hypot, log10, pi, radians, sin, sqrt
import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
PROBE = os.environ.get("FAUSTPROBE", "faustprobe")
RATE, ORDER = 48000, 4
C = (ORDER + 1) ** 2
WHOLE, PARTS, STEREO, STEREO_PARTS = "dsp/sdnreverb_ambisonics.dsp", "tests/reverb_parts_ambisonics.dsp", "dsp/sdnreverb.dsp", "tests/reverb_parts.dsp"
XY = {"Mic_array": 1, "Mic_spacing": 0, "Mic_angle": 90, "Mic_pattern": 0.5}
failed = 0
warnings.filterwarnings("ignore", message=".*encountered in matmul")   # numpy on Apple silicon warns of products that are right


def check(what, value, limit, unit=""):
    global failed
    good = value < limit
    failed += not good
    print(f"{'ok  ' if good else 'FAIL'} {what}: {value:.3g}{unit} (limit {limit:g}{unit})", flush=True)


def legendre(l, m, x):   # without the sign of Condon and Shortley
    low = 1.0
    for i in range(1, m + 1):
        low *= (2 * i - 1) * sqrt(1 - x * x)
    if l == m:
        return low
    high = x * (2 * m + 1) * low
    for n in range(m + 2, l + 1):
        low, high = high, ((2 * n - 1) * x * high - (n + m - 1) * low) / (n - m)
    return high


def ambix(azimuth, elevation):
    return np.array([sqrt((2 if m else 1) * factorial(l - abs(m)) / factorial(l + abs(m))) * legendre(l, abs(m), sin(elevation))
                     * (cos(m * azimuth) if m >= 0 else sin(-m * azimuth)) for l in range(ORDER + 1) for m in range(-l, l + 1)])


def towards(d, angle):   # the gains of a direction of the room (x to the right, y to the back, z up), for a listener turned by this angle
    a = radians(angle)
    ahead, left = d[0] * sin(a) - d[1] * cos(a), -d[0] * cos(a) - d[1] * sin(a)
    return ambix(atan2(left, ahead), atan2(d[2], hypot(d[0], d[1])))


def level(a, b):   # of the difference of two sounds, dB
    return 10 * log10(((a - b) ** 2).sum() / (b ** 2).sum() + 1e-40)


def render(tmp, name, dsp, steps, sound=None, seconds=3):
    """One render for several settings, `seconds` each: the program takes longer to compile than to run. The end of each step is kept."""
    out, usual = os.path.join(tmp, name + ".npy"), {"Spatialization": 100}
    for s in steps:
        usual.update({k: DEFAULTS[k] for k in s if k not in usual})
    args = [a for n, s in enumerate(steps) for k, v in {**usual, **s}.items() for a in (("--at", str(n * seconds * RATE), f"{k}={v}") if n else ("--set", f"{k}={v}"))]
    r = subprocess.run([PROBE, "--double", "-I", "dsp", "--sr", str(RATE), "-n", str(len(steps) * seconds * RATE), "--in", sound or "white:1", "--quiet", "--out", out, *args, dsp],
                       capture_output=True, text=True, cwd=ROOT)
    if r.returncode:
        sys.exit(f"{name}: {r.stderr[:2000]}")
    y = np.load(out, mmap_mode="r")
    return [np.array(y[(n * seconds + seconds // 2) * RATE + RATE // 2:(n + 1) * seconds * RATE]) for n in range(len(steps))]


DEFAULTS = {"Listener_angle": 0, "Source_X": 10, "Source_Y": 6, "Source_height": 1.6, "Source_directivity": 0, "Source_angle": 0, "Room_shape": 0, "Room_length": 30, "Room_width": 20,
            "Room_height": 12, "Mono_source": 0, "Listener_X": 10, "Listener_Y": 18, "Listener_height": 1.2, "Late": 0, "Diffuse": 0, "Output_channels": 25, "Dry_signal": 0, "Wet": -8,
            "Bypass": 0, "Mic_array": 2, "Mic_spacing": 17, "Mic_angle": 110, "Mic_pattern": 0.5, "First_order": 0, "Diffusion": 30}
rooms = {"usual": {}, "turned": {"Listener_angle": 35, "Source_X": 6, "Source_height": 4, "Source_directivity": 60, "Source_angle": -20},
         "basilica": {"Room_shape": 2, "Room_length": 50, "Room_width": 30}, "near": {"Source_X": 10.7, "Source_Y": 17, "Mono_source": 1, "Listener_angle": -120}}
places = {"front left, above": (6, 6, 9, 0), "behind": (14, 25, 1.2, 0), "right, listener turned": (16, 15, 3, 50), "overhead": (10, 18, 8, 0)}   # x, y, height, angle
no_late = {"Late": -70, "Diffuse": -70}
SIZE, S, R, ANGLE = (14, 22, 9), (5, 6, 2.5), (8.5, 15, 1.7), 25   # a room whose nodes are heard one after the other
nodes = {"Room_width": SIZE[0], "Room_length": SIZE[1], "Room_height": SIZE[2], "Source_X": S[0], "Source_Y": S[1], "Source_height": S[2], "Listener_X": R[0], "Listener_Y": R[1],
         "Listener_height": R[2], "Listener_angle": ANGLE, "Mono_source": 1, "Diffusion": 0}
channels = (24, 16, 9, 6, 4)
wholes = {"whole": {}, **{f"{c} channels": {"Output_channels": c} for c in channels}, "2 channels": {**no_late, "Output_channels": 2}, "raw": {"Dry_signal": 1, "Wet": -70}, "bypass": {"Bypass": 1}}

worst = 0
for a, e in ((0.3, 0.2), (2.5, -1.1), (-1.7, 0.9)):
    direction = f"{cos(a) * cos(e)!r}, {sin(a) * cos(e)!r}, {sin(e)!r}"
    r = subprocess.run([PROBE, "--double", "-n", "1", "--in", "zero", "-I", "dsp", "--eval", f"ambisonicGains({ORDER}, {direction})", "dsp/roomreverb.lib"], capture_output=True, text=True, cwd=ROOT)
    if r.returncode:
        sys.exit(r.stderr[:2000])
    row = next(l for l in r.stdout.splitlines() if l.startswith("0,"))
    worst = max(worst, abs(np.array([float(v) for v in row.split(",")[1:]]) - ambix(a, e)).max())
check("ambisonicGains, three directions, worst channel", worst, 1e-12)

with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(3) as pool:   # a program takes 1 to 3 GB to compile
    click = np.zeros(6 * RATE)
    click[9 * RATE // 2 + RATE // 10] = 1   # in the part that is kept of the second step
    click.tofile(os.path.join(tmp, "click.f64"))
    parts_steps = [*rooms.values(), {**nodes, "Diffuse": -70}, {**nodes, "Late": -70},
                   *({"Mono_source": 1, "Source_X": x, "Source_Y": y, "Source_height": z, "Listener_angle": angle} for x, y, z, angle in places.values())]
    jobs = [pool.submit(render, tmp, "parts", PARTS, parts_steps), pool.submit(render, tmp, "stereo", STEREO_PARTS, [{**s, **XY} for s in rooms.values()]),
            pool.submit(render, tmp, "click", PARTS, [nodes, {**nodes, "First_order": 1}], "file:" + os.path.join(tmp, "click.f64")),
            pool.submit(render, tmp, "whole", WHOLE, list(wholes.values())), pool.submit(render, tmp, "pair", STEREO, [{**no_late, **XY}] * 7)]
    parts, stereo, clicks, whole, pair = (j.result() for j in jobs)
whole = dict(zip(wholes, whole))

levels = []
for n, a, b in zip(rooms, parts, stereo):
    for part, name in enumerate(("direct sound", "reflections")):
        w, y, _, x = a[:, part * C:part * C + 4].T
        made = np.stack([0.5 * w + sqrt(0.125) * (x + y), 0.5 * w + sqrt(0.125) * (x - y)], 1)
        check(f"room {n}, {name}, XY pair against the stereo format", level(made, b[:, 2 * part:2 * part + 2]), -200, " dB")
    late = a[:, 2 * C:]
    heard = 10 * log10(((0.5 * late[:, 0] + 0.5 * late[:, 3]) ** 2).mean() / (b[:, 4:6] ** 2).mean())
    levels.append(heard)
    check(f"room {n}, late field, level of a cardioid against the stereo format", abs(heard), 3, " dB")
check("late field, mean of these levels", abs(np.mean(levels)), 1, " dB")

# The nodes: the point of each surface where the way from an image of the source to the listener crosses it.
points = []
for axis in range(3):
    for wall in (0, SIZE[axis]):
        image = list(S)
        image[axis] = 2 * wall - S[axis]
        t = (wall - R[axis]) / (image[axis] - R[axis])
        points.append(np.array([R[i] + t * (image[i] - R[i]) for i in range(3)]))
ways = [np.linalg.norm(p - S) + np.linalg.norm(p - R) for p in points]
sent = clicks[1][:, C:2 * C]
check("six nodes, first sound: level against the direct sound", -20 * log10(max(1e-30, abs(sent[:, 0]).max()) / abs(clicks[1][:, 0]).max()), 20, " dB")
at = np.argmax(abs(clicks[1][:, 0]))   # the direct sound
speed = 331.3 * sqrt(1 + 20 / 273.15)
# The all-pass filters before the network are delays when `Diffusion` is 0: the nearest node, the floor, tells their length.
nearest = at + (min(ways) - np.linalg.norm(np.array(S) - R)) / speed * RATE
delay = np.argmax(abs(sent[:int(nearest) + 1300 + 100, 0])) - nearest
worst, spread = 0, []
for p, way in zip(points, ways):
    middle = delay + at + (way - np.linalg.norm(np.array(S) - R)) / speed * RATE
    here = sent[int(middle) - 6:int(middle) + 7]
    k = np.argmax(abs(here[:, 0]))
    spread.append(abs((here[:, 0] ** 2 @ np.arange(13)) / max(1e-30, (here[:, 0] ** 2).sum()) + int(middle) - 6 - middle))
    worst = max(worst, abs(here[k] / here[k, 0] - towards((p - R) / np.linalg.norm(p - R), ANGLE)).max())
check("six nodes, first sound: when it is heard", max(spread), 1.5, " samples")
check("six nodes, first sound: gain of the channels", worst, 1e-9)

around = []
for p in points:
    d = (p - R) / np.linalg.norm(p - R)
    level_axis = np.cross((0, 1, 0) if abs(d[2]) > sqrt(0.5) else (0, 0, 1), d)
    level_axis /= np.linalg.norm(level_axis)
    other = np.cross(d, level_axis)
    around.append(sum(np.outer(g, g) for g in (towards(u / np.linalg.norm(u), ANGLE) for u in (d + 0.402846 * (s * level_axis + t * other) for s in (1, -1) for t in (1, -1)))) / 4)
late = parts[4][:, 2 * C:]
measured = late.T @ late / len(late)
model = np.array([m.ravel() for m in around]).T
power = np.linalg.lstsq(model, measured.ravel(), rcond=None)[0]
check("six nodes, late sound: least power of a node against the loudest", -10 * log10(max(1e-30, power.min()) / power.max()), 12, " dB")
check("six nodes, late sound: what the 24 directions do not explain of the products of channels", np.linalg.norm(measured.ravel() - model @ power) / np.linalg.norm(measured), 0.1)
field = parts[5][:, 2 * C:]
power = (field ** 2).mean(0)
check("diffuse field, power of each degree against 1 / (2 d + 1)", max(abs(10 * log10(power[l * l:(l + 1) ** 2].mean() / power[0] * (2 * l + 1))) for l in range(ORDER + 1)), 0.5, " dB")
check("diffuse field, highest correlation of two channels", abs(np.corrcoef(field.T) - np.eye(C)).max(), 0.12)

for (n, (x, y, z, angle)), a in zip(places.items(), parts[6:]):
    a = a[:, :C]
    check(f"source {n}, gain of the direct sound, worst channel", abs((a * a[:, :1]).sum(0) / (a[:, 0] ** 2).sum() - towards((x - 10, y - 18, z - 1.2), angle)).max(), 1e-10)

# Each step of the whole program hears another part of the noise: a step is compared with the same step of another render, or with itself.
first = whole["whole"]
check("channels missing", C - first.shape[1], 1)
for c, kept in zip(channels, (16, 16, 9, 4, 4)):
    a = whole[f"{c} channels"]
    check(f"{c} channels, silent ones among the first {kept}", sum(abs(a[:, :kept]).max(0) < 1e-3), 1)
    check(f"{c} channels, peak of the others", abs(a[:, kept:]).max(), 1e-12)
check("2 channels against the XY pair", level(whole["2 channels"][:, :2], pair[6]), -200, " dB")
check("2 channels, peak of the others", abs(whole["2 channels"][:, 2:]).max(), 1e-12)
raw = [np.concatenate([[g] for g in ambix(s * pi / 6, 0)]) for s in (1, -1)]
for n in ("raw", "bypass"):
    a = whole[n]
    given = np.linalg.lstsq(np.array(raw).T, a.T, rcond=None)[0]
    check(f"{n}: two sounds at 30 degrees, what is left", level((np.array(raw).T @ given).T, a), -200, " dB")
print(f"Ambisonics: {failed} failed")
sys.exit(bool(failed))

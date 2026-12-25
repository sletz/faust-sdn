#!/usr/bin/env python3
"""The diagrams of the documentation of sdnreverb.lib, docs/images/sdnreverb-{room,node,model,turns,sphere,library}.svg, in the
style of those of faust-kickback. `make diagrams` writes them. The networks are those of web/network.js, computed by node."""
import json
import math
import os
import re
import subprocess
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / 'docs/images'
LIGHT = dict(page='#ffffff', edge='#d0d7de', ink='#2d2418', quiet='#6a5a45', key='#9c5d0b', box='#ffffff', line='#8a7d6a', green='#1f7567',
             b1='#fbefd9', b2='#e1f1ed', b3='#eaeff6', b4='#f2ecf6', room='#fdf6e8', wash='#f1dfb9')
DARK = dict(page='#0d1117', edge='#30363d', ink='#ece4d6', quiet='#b0a48f', key='#e5a64a', box='#1a1813', line='#7d7360', green='#5fc7b3',
            b1='#2f2413', b2='#12302b', b3='#1a2433', b4='#271f2f', room='#1b1710', wash='#57401a')


def style():
    def colors(c):
        return f'''
    .page {{ fill: {c['page']}; stroke: {c['edge']} }}
    text {{ fill: {c['ink']} }}
    .quiet, .rate, .l, .f {{ fill: {c['quiet']} }}
    .k, .kt {{ fill: {c['key']} }} .gt {{ fill: {c['green']} }}
    .b1 {{ fill: {c['b1']} }} .b2 {{ fill: {c['b2']} }} .b3 {{ fill: {c['b3']} }} .b4 {{ fill: {c['b4']} }}
    .box {{ fill: {c['box']}; stroke: {c['line']} }}
    .key {{ stroke: {c['ink']} }}
    .s, .wall {{ stroke: {c['ink']} }}
    .c, .link, .g1 {{ stroke: {c['key']} }}
    .g {{ stroke: {c['green']} }}
    .thin {{ stroke: {c['line']} }}
    .is {{ fill: {c['ink']} }} .ic {{ fill: {c['key']} }} .ig {{ fill: {c['green']} }}
    .ring {{ stroke: {c['key']}; fill: {c['room']} }}
    .room {{ fill: {c['room']} }} .wash {{ fill: {c['wash']} }}
    .on {{ fill: {c['page']}; font-weight: bold }} .halo {{ stroke: {c['page']} }} .haloroom {{ stroke: {c['room']} }}'''
    return f'''  <style>
    text {{ font-size: 13px }}
    .bt {{ font-size: 16px; font-weight: bold }}
    .t {{ font-size: 14.5px; font-weight: bold }}
    .rate {{ font-style: italic }}
    .l {{ font-size: 12px }}
    .k, .f {{ font-family: Menlo, Consolas, monospace; font-size: 11.5px }}
    .k {{ font-weight: bold }}
    .kt, .gt {{ font-weight: bold }}
    .box {{ stroke-width: 1.2 }}
    .halo, .haloroom {{ stroke-width: 4; paint-order: stroke }}
    .key {{ stroke-width: 2.2 }}
    .s, .g, .wall {{ fill: none; stroke-width: 1.8 }}
    .wall {{ stroke-width: 2; stroke-linejoin: round }}
    .c {{ fill: none; stroke-width: 1.6; stroke-dasharray: 5 4 }}
    .link {{ fill: none; stroke-width: 1.1; opacity: .6 }}
    .g1 {{ fill: none; stroke-width: 1.8 }}
    .thin {{ fill: none; stroke-width: 1 }}
    .dash {{ stroke-dasharray: 5 4 }}
    .ring {{ stroke-width: 2 }}{colors(LIGHT)}
    @media (prefers-color-scheme: dark) {{{colors(DARK)}
    }}
  </style>
  <defs>
    <marker id="s" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="9" markerHeight="9" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" class="is"/></marker>
    <marker id="c" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="9" markerHeight="9" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" class="ic"/></marker>
    <marker id="g" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="9" markerHeight="9" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" class="ig"/></marker>
  </defs>'''


class Drawing:
    def __init__(self, height, title, desc):
        self.out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 {height}" font-family="Helvetica, Arial, sans-serif" '
                    'role="img" aria-labelledby="title desc">', f'  <title id="title">{title}</title>', f'  <desc id="desc">{desc}</desc>', style(),
                    f'  <rect x="0.5" y="0.5" width="999" height="{height - 1}" rx="12" class="page"/>']
        self.head, self.bands = len(self.out), []   # the bands are drawn first, under the arrows

    def add(self, s):
        self.out.append('  ' + s)

    def text(self, x, y, s, cls='', anchor='middle'):
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" text-anchor="{anchor}">{escape(s)}</text>')

    def band(self, y, h, n, title, rate=''):
        self.bands.append(f'  <rect x="10" y="{y}" width="980" height="{h}" rx="10" class="b{n}"/>')
        self.text(34, y + 24, title, 'bt', 'start')
        if rate:
            self.text(974, y + 24, rate, 'rate', 'end')

    def box(self, x, y, w, h, title, *lines, key=False):
        """A line is plain text, k:fields or f:names of the library."""
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" class="box{" key" if key else ""}"/>')
        at = y + h / 2 - (len(lines) * 17) / 2 + 5
        self.text(x + w / 2, at, title, 't')
        for i, line in enumerate(lines):
            m = re.match(r'([kf]):(.*)', line)
            self.text(x + w / 2, at + 18 + 17 * i, m[2] if m else line, m[1] if m else 'd')

    def path(self, d, cls, more=''):
        self.add(f'<path d="{d}" class="{cls}"{more}/>')

    def line(self, *points, cls='thin', close=False):
        self.path('M' + ' L'.join(f'{x:.1f} {y:.1f}' for x, y in points) + (' Z' if close else ''), cls)

    def arrow(self, *points, kind='s', head=True):
        self.path('M' + ' L'.join(f'{x:.1f} {y:.1f}' for x, y in points), kind, f' marker-end="url(#{kind})"' if head else '')

    def dot(self, x, y, cls='is', r=3.2, more=''):
        self.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" class="{cls}"{more}/>')

    def who(self, x, y, letter, cls):
        self.dot(x, y, cls, 11)
        self.text(x, y + 4.7, letter, 'on')

    def save(self, name):
        DOCS.mkdir(parents=True, exist_ok=True)
        (DOCS / name).write_text('\n'.join(self.out[:self.head] + self.bands + self.out[self.head:]) + '\n</svg>\n', encoding='utf-8')


def networks(*settings):
    """The nodes, the links and the plan of rooms, by web/network.js: the usual values are those of dsp/sdnreverb.dsp."""
    usual = {'Size': 1, 'Room width': 20, 'Room length': 30, 'Room height': 12, 'Room shape': 0, 'Nave width': 10, 'Transept depth': 10, 'Rotunda sides': 12, 'Vault rise': 5,
             'Polygon corners': 6, 'Source X': 10, 'Source Y': 6, 'Source height': 1.6, 'Listener X': 10, 'Listener Y': 18, 'Listener height': 1.2, 'Wall links': 6}
    code = ('import { network, corners } from "./web/network.js"; console.log(JSON.stringify(JSON.parse(process.argv[1]).map((s) => { const get = (n) => s[n]; '
            'return { ...network(get), plan: corners(get, s["Room width"], s["Room length"], 1) }; })));')
    done = subprocess.run([os.environ.get('NODE', 'node'), '--input-type=module', '-e', code, json.dumps([{**usual, **s} for s in settings])], capture_output=True, text=True, cwd=ROOT)
    if done.returncode:
        raise SystemExit(done.stderr)
    return json.loads(done.stdout)


def room():
    size, S, R = (10, 14, 6), (3.4, 4, 1.7), (6.4, 10.2, 1.6)
    nodes = []
    for axis in range(3):
        for wall in (0, size[axis]):
            image = list(S)
            image[axis] = 2 * wall - S[axis]
            t = (wall - R[axis]) / (image[axis] - R[axis])
            nodes.append(tuple(R[i] + t * (image[i] - R[i]) for i in range(3)))
    d = Drawing(570, 'A room and its scattering delay network',
                'On the left a shoebox room in perspective, with a source, a listener, six nodes where the first reflections meet the surfaces, and fifteen links between '
                'them. On the right a rotunda of sixteen sides from above, with nineteen nodes and sixty-seven links.')

    def at(p):
        x, y, z = p
        return 44 + 30 * x + 13 * y, 262 + 3 * x + 13 * y - 26 * z

    d.text(34, 40, 'A node on each surface, a link between two nodes', 'bt', 'start')
    d.text(34, 60, 'six nodes, fifteen links: thirty delay lines, one in each direction', 'rate', 'start')
    corner = lambda i, j, k: (i * size[0], j * size[1], k * size[2])
    d.line(*(at(corner(*c)) for c in ((0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0))), cls='room', close=True)
    for a, b, hidden in (((0, 0, 0), (1, 0, 0), 1), ((0, 0, 0), (0, 1, 0), 1), ((0, 0, 0), (0, 0, 1), 1), ((1, 0, 0), (1, 1, 0), 0), ((0, 1, 0), (1, 1, 0), 0), ((0, 0, 1), (1, 0, 1), 0),
                         ((0, 0, 1), (0, 1, 1), 0), ((1, 0, 1), (1, 1, 1), 0), ((0, 1, 1), (1, 1, 1), 0), ((1, 0, 0), (1, 0, 1), 0), ((0, 1, 0), (0, 1, 1), 0), ((1, 1, 0), (1, 1, 1), 0)):
        d.line(at(corner(*a)), at(corner(*b)), cls='thin dash' if hidden else 'wall')
    for i in range(6):
        for j in range(i):
            d.line(at(nodes[i]), at(nodes[j]), cls='link')
    chosen = nodes[1]                     # the first reflection on the wall at the right
    d.arrow(at(S), tuple(a + 0.96 * (b - a) for a, b in zip(at(S), at(chosen))), kind='g')
    d.arrow(at(chosen), tuple(a + 0.93 * (b - a) for a, b in zip(at(chosen), at(R))), kind='g')
    for n, (p, name, dx, dy, anchor) in enumerate(zip(nodes, ('left wall', 'right wall', 'front wall', 'back wall', 'floor', 'ceiling'), (-9, 11, 10, 0, 12, 0), (-10, -7, -10, 22, 15, -13),
                                                      ('middle', 'start', 'start', 'middle', 'start', 'middle'))):
        d.dot(*at(p), 'ring', 6)
        d.text(at(p)[0] + dx, at(p)[1] + dy, name, 'l halo' if n != 4 else 'l haloroom', anchor)
    d.who(*at(S), 'S', 'ig')
    d.who(*at(R), 'L', 'ic')
    d.text(34, 528, 'Green: the first reflection on the right wall. Its node is where it touches the wall;', 'd', 'start')
    d.text(34, 547, 'the node moves with the source (S) and the listener (L).', 'd', 'start')

    net = networks({'Room shape': 4, 'Rotunda sides': 16, 'Room width': 30, 'Room length': 30, 'Source X': 15, 'Source Y': 8, 'Listener X': 14, 'Listener Y': 21})[0]
    lines, count = 2 * len(net['links']), len(net['nodes'])
    place = lambda p: (592 + 11.6 * p[0], 92 + 11.6 * p[1])
    xy = lambda n: place((n['x'], n['y']))
    d.text(560, 40, 'A rotunda of sixteen sides under a dome', 'bt', 'start')
    d.text(560, 60, f'{count} nodes, {lines} delay lines out of {count * (count - 1)}: each wall keeps its two neighbours', 'rate', 'start')
    d.line(*map(place, net['plan']), cls='room', close=True)
    d.line(*map(place, net['plan']), cls='wall', close=True)
    for i, j in net['links']:
        d.line(xy(net['nodes'][i]), xy(net['nodes'][j]), cls='link')
    for n in net['nodes']:
        d.dot(*xy(n), 'ring', 5 if n['surface'] == 0 else 8 if n['surface'] == 1 else 5)
    d.who(*place((15, 8)), 'S', 'ig')
    d.who(*place((14, 21)), 'L', 'ic')
    d.text(560, 490, 'Large rings: the two halves of the dome. Near the centre: the floor.', 'd', 'start')
    d.text(560, 509, 'These three are linked to every node.', 'd', 'start')
    d.text(560, 528, 'wallLinks', 'k', 'start')
    d.text(630, 528, 'chooses how many neighbours a wall keeps: more links', 'd', 'start')
    d.text(560, 547, 'make a denser sound, and cost more.', 'd', 'start')
    d.save('sdnreverb-room.svg')


def node():
    d = Drawing(620, 'A node and a line of the network',
                'On top, a node: five waves arrive, half the pressure of the source is added, the pressure is two fifths of their sum, and each wave leaves as the pressure less itself. '
                'Below, a line: a delay whose length sways slowly, an all-pass filter in its last quarter, twelve sections for the losses and a level.')
    d.band(10, 320, 1, 'A node, here with 5 lines, as in a shoebox')
    names = ['left wall', 'front wall', 'back wall', 'floor', 'ceiling']
    for i, name in enumerate(names):
        y = 78 + 44 * i
        d.text(34, y + 4, name, 'd', 'start')
        d.arrow((112, y), (196, y))
        d.text(154, y - 6, f'in {i + 1}', 'l')
        d.arrow((770, y), (858, y))
        d.text(814, y - 6, f'out {i + 1}', 'l')
        d.text(868, y + 4, name, 'd', 'start')
    d.box(196, 54, 176, 224, 'Pairs of waves turn', 'by a slow angle, which', 'keeps their energy and', 'moves the resonances', 'k:scatterModulation', 'k:scatterRate')
    d.box(424, 54, 152, 224, 'Pressure', '2 / 5 of the sum', 'of the five waves', key=True)
    d.box(624, 54, 146, 224, 'Each wave out', 'the pressure', 'less the wave that', 'came by this line', '')
    for i in range(5):
        d.arrow((372, 78 + 44 * i), (424, 78 + 44 * i))
        d.arrow((576, 78 + 44 * i), (624, 78 + 44 * i))
    d.arrow((398, 78), (398, 292), (696, 292), (696, 278), head=True)
    d.dot(398, 78)
    d.arrow((500, 312), (500, 278), kind='g')
    d.text(512, 312, 'half the sound of the source, late by the way from it to the node', 'gt', 'start')
    d.arrow((599, 78), (599, 40), (700, 40), kind='c')
    d.dot(599, 78, 'ic')
    d.text(710, 45, 'to the microphones', 'kt', 'start')

    d.band(344, 170, 2, 'A line', 'from one node to another, as long as the way between them')
    d.arrow((34, 430), (76, 430))
    d.box(76, 388, 196, 84, 'Delay', 'its length sways slowly', 'k:modRate, modDepth', key=True)
    d.box(316, 388, 176, 84, 'All-pass filter', 'the last quarter', 'k:lineDiffusion')
    d.box(536, 388, 226, 84, 'Losses', '12 sections and a level, fitted to', 'the decay in 12 bands', 'k:decay, wallFilters', key=True)
    d.box(806, 388, 120, 84, 'Next node')
    for a, b in ((272, 316), (492, 536), (762, 806)):
        d.arrow((a, 430), (b, 430))
    d.text(34, 500, 'The losses of a line grow with its length: every way round the room fades at the same rate, that of the walls and of the air.', 'd', 'start')

    d.text(34, 546, 'Nothing is lost in a node: the energy of the waves that leave is that of the waves that arrive.', 'd', 'start')
    d.text(34, 566, 'All the losses are in the lines, whose gain never reaches 0 dB, whatever the settings: the sound always dies away.', 'd', 'start')
    d.text(34, 592, 'De Sena, Hacıhabiboğlu, Cvetković and Smith, 2015', 'rate', 'start')
    d.save('sdnreverb-node.svg')


def model():
    d = Drawing(880, 'The structure of the reverb of sdnreverb.lib',
                'The design, which runs while a control moves, goes from the room to the nodes, the lengths and the losses of the lines, and the mixture of the capsules. The sound path has '
                'four branches: the direct sound, the first reflections, the network and the diffuse field before it. They are then mixed to the outputs.')
    d.band(10, 330, 1, 'Design', 'in ondemand, only while a control moves · a part in each sample')
    d.box(34, 46, 210, 118, 'Room', 'plan, walls, vault, air,', 'images of the source', 'f:roomreverb.lib', 'k:shape, roomWidth …', 'k:sourceX, listenerX …')
    d.box(290, 46, 214, 118, 'Nodes', 'where the first reflections', 'meet the surfaces', 'k:wallLinks', key=True)
    d.box(550, 46, 196, 118, 'Lines', 'their lengths, the parts', 'of the memory')
    d.box(792, 46, 182, 118, 'What a capsule hears', 'delay and gain, or the', 'gains of 4 directions', 'k:format, micArray')
    d.box(34, 206, 210, 118, 'Reverberation time', 'in twelve bands, from the', 'walls and the air', 'k:absorption, humidity', 'k:decayMode, decay')
    d.box(290, 206, 214, 118, 'Losses', '12 sections by least squares,', 'the same decay for all, or', 'those of each surface', 'k:wallFilters', key=True)
    d.box(550, 206, 196, 118, 'Level and start', 'of the network, after', 'the first reflections', 'k:lateLevel')
    d.box(792, 206, 182, 118, 'Mixture', 'two capsules as alike', 'as in a diffuse field', 'k:spatialization')
    for a, b in ((244, 290), (504, 550), (746, 792)):
        d.arrow((a, 105), (b, 105), kind='c')
    d.arrow((139, 164), (139, 206), kind='c')
    d.arrow((244, 265), (290, 265), kind='c')
    d.arrow((504, 265), (550, 265), kind='c')
    d.arrow((883, 164), (883, 206), kind='c')
    d.arrow((648, 164), (648, 185), (470, 185), (470, 206), kind='c')

    d.band(350, 118, 2, 'Direct sound and first reflections', 'at each sample')
    d.box(34, 386, 150, 66, 'Pre-delay', 'k:preDelay')
    d.box(244, 386, 260, 66, 'Image sources', 'a tap for each image and capsule')
    d.box(564, 386, 182, 66, 'Wall filters', '7 sections each')
    d.box(792, 386, 182, 66, 'Early level', 'k:earlyLevel')
    d.arrow((184, 419), (244, 419))
    d.arrow((504, 419), (564, 419))
    d.arrow((746, 419), (792, 419))

    d.band(480, 210, 3, 'Late sound', 'the network at each sample, one line after the other')
    d.box(34, 516, 150, 74, 'Diffusers', 'four all-passes', 'k:diffusion')
    d.box(244, 516, 260, 74, 'Network', '5 to 19 nodes, 20 to 342 lines', 'k:modDepth, scatterModulation', key=True)
    d.box(564, 516, 182, 74, 'Readings', 'each node, by', 'each capsule', key=True)
    d.box(792, 516, 182, 74, 'Mixture', 'two bands')
    d.box(244, 610, 260, 64, 'Sparse echoes', 'what the walls scatter at first', 'k:scattering')
    d.box(792, 610, 182, 64, 'Diffuse level', 'k:diffuseLevel')
    d.arrow((184, 553), (244, 553))
    d.arrow((504, 553), (564, 553))
    d.arrow((746, 553), (792, 553))
    d.arrow((214, 553), (214, 642), (244, 642))
    d.dot(214, 553)
    d.arrow((504, 642), (792, 642))

    d.band(700, 118, 4, 'Outputs', 'stereo, 5.1 and 7.1, binaural, or Ambisonics to the order 4')
    d.box(34, 736, 470, 66, 'From the capsules to the channels', 'Decca tree, mid-side, the shadow of the head; Ambisonics as they are')
    d.box(564, 736, 182, 66, 'Width', 'k:width')
    d.box(792, 736, 182, 66, 'dryAndWet', 'direct sound, reverb', key=True)
    d.arrow((504, 769), (564, 769))
    d.arrow((746, 769), (792, 769))
    d.arrow((34, 852), (70, 852))
    d.text(80, 856, 'sound', 'd', 'start')
    d.arrow((140, 852), (176, 852), kind='c')
    d.text(186, 856, 'design', 'd', 'start')
    d.text(250, 856, 'fieldName', 'k', 'start')
    d.text(326, 856, 'a field of the environment', 'd', 'start')
    d.text(500, 856, 'With firstOrder = 1, the nodes give the first reflections, and not the images.', 'l', 'start')
    d.save('sdnreverb-model.svg')


def turns():
    shapes = [('Shoebox', {}), ('Basilica', {'Room shape': 2}), ('Rotunda, 12 sides', {'Room shape': 4}), ('Rotunda, 16 sides', {'Room shape': 4, 'Rotunda sides': 16}),
              ('the same, "All walls"', {'Room shape': 4, 'Rotunda sides': 16, 'Wall links': 5})]
    nets = networks(*(s for _, s in shapes))
    d = Drawing(500, 'How the lines are computed, one after the other',
                'In each sample, one block runs as many times as the network has lines: each turn computes a line. The number of turns goes from 30 in a shoebox to 342 in a large rotunda.')
    d.band(10, 236, 3, 'One sample of sound', 'the same code for all the lines')
    x0, w = 34, 61
    for i in range(15):
        x = x0 + i * w
        label = str(i) if i < 6 else '…' if i in (6, 7) else ''
        last = i in (13, 14)
        if i in (8, 9, 10, 11, 12):
            label = f'N - {13 - i}'
        d.add(f'<rect x="{x}" y="56" width="{w - 5}" height="40" rx="5" class="{"wash" if i not in (6, 7) else "room"}"/>')
        if last:
            d.out.pop()
            continue
        d.text(x + (w - 5) / 2, 81, label, 't' if i not in (6, 7) else 'quiet')
    d.text(844, 72, 'N lines, N turns', 't', 'start')
    d.text(844, 90, 'of ondemand', 'l', 'start')
    d.box(34, 128, 250, 96, 'A turn', 'reads its state in tables, computes', 'delay, all-pass and 12 sections,', 'writes its state', 'k:(N, x) : ondemand(line)', key=True)
    d.box(330, 128, 250, 96, 'A node is complete', 'after its last line: the pressure', 'and the waves that leave', 'are for the next sample')
    d.box(626, 128, 348, 96, 'A reading, in the same loop', 'a node is heard by a capsule: 6 nodes by 2 capsules', 'in stereo; in Ambisonics once by each node,', 'whatever the number of channels')
    d.arrow((62, 96), (62, 128))
    d.arrow((284, 176), (330, 176))
    d.arrow((580, 176), (626, 176))

    d.text(34, 280, 'The room chooses the number of turns, while the program runs', 'bt', 'start')
    d.text(966, 280, 'nodes, delay lines', 'rate', 'end')
    for i, ((name, _), net) in enumerate(zip(shapes, nets)):
        y, lines = 300 + 32 * i, 2 * len(net['links'])
        d.text(206, y + 16, name, 'd', 'end')
        d.add(f'<rect x="220" y="{y}" width="{lines * 1.72:.1f}" height="22" rx="4" class="{"ic" if i < 4 else "wash"}"/>')
        d.text(230 + lines * 1.72, y + 16, f'{len(net["nodes"])} nodes, {lines} lines', 't', 'start')
    d.text(34, 484, 'Without this loop, the program would have to compute 342 lines in every room.', 'd', 'start')
    d.save('sdnreverb-turns.svg')


def sphere():
    d = Drawing(470, 'Where the late sound comes from in Ambisonics',
                'A sphere around the listener with the six nodes of a room, and four directions at thirty degrees around each of them. On the right, what goes to the channels.')
    cx, cy, r, turn, tilt = 235, 250, 172, math.radians(28), math.radians(24)

    def at(v):
        x, y, z = v   # x ahead, y left, z up
        a, b = x * math.cos(turn) - y * math.sin(turn), x * math.sin(turn) + y * math.cos(turn)
        depth = a * math.cos(tilt) - z * math.sin(tilt)
        return cx - r * b, cy - r * (z * math.cos(tilt) + a * math.sin(tilt)), depth

    d.text(34, 40, 'The late sound of a shoebox, around the listener', 'bt', 'start')
    d.dot(cx, cy, 'room', r)
    d.path(f'M{cx - r} {cy} A{r} {r} 0 1 0 {cx + r} {cy} A{r} {r} 0 1 0 {cx - r} {cy}', 'thin')
    for ring in (lambda t: (math.cos(t), math.sin(t), 0), lambda t: (math.cos(t), 0, math.sin(t)), lambda t: (0, math.cos(t), math.sin(t))):
        for front in (0, 1):
            run = []
            for i in range(145):
                x, y, depth = at(ring(2 * math.pi * i / 144))
                if (depth <= 0) == bool(front):
                    run.append((x, y))
                elif len(run) > 1:
                    d.line(*run, cls='thin' if front else 'thin dash')
                    run = []
                else:
                    run = []
            if len(run) > 1:
                d.line(*run, cls='thin' if front else 'thin dash')
    side, axes = 0.402846, [(s * (i == 0), s * (i == 1), s * (i == 2)) for i in range(3) for s in (1, -1)]
    names = {(1, 0, 0): 'front', (-1, 0, 0): 'back', (0, 1, 0): 'left', (0, -1, 0): 'right', (0, 0, 1): 'above', (0, 0, -1): 'below'}
    items = []
    for a in axes:
        i = next(k for k in range(3) if a[k])
        around = []
        for s in (1, -1):
            for t in (1, -1):
                v = list(a)
                v[(i + 1) % 3], v[(i + 2) % 3] = side * s, side * t
                n = math.sqrt(sum(c * c for c in v))
                around.append([c / n for c in v])
        items.append((a, around))
    for a, around in sorted(items, key=lambda it: -at(it[0])[2]):
        x, y, depth = at(a)
        faint = ' opacity=".45"' if depth > 0 else ''
        for v in around:
            px, py, _ = at(v)
            d.path(f'M{x:.1f} {y:.1f} L{px:.1f} {py:.1f}', 'link')
            d.dot(px, py, 'ic', 5, faint)
        d.dot(x, y, 'ring', 5.5, faint)
        d.text(x, y + (22 if a != (0, 0, 1) else -12), names[tuple(int(c) for c in a)], 'l haloroom')
    d.text(34, 452, 'Rings: the nodes. Dots: the four directions of each one, 24 in all.', 'd', 'start')

    d.box(490, 66, 476, 74, 'A node scatters its sound in four versions', 'its pressure, and three other sums of its waves,', 'with the same energy and nothing in common')
    d.box(490, 176, 476, 74, 'Each version has its direction', 'at 30 degrees around the node: a whole wall', 'sends the late sound, and not one point', key=True)
    d.box(490, 286, 476, 74, 'The spherical harmonics give the gains', 'f:ambisonicGains', 'k:ambisonicOrder')
    d.box(490, 396, 476, 54, '(N + 1)² channels, AmbiX', '4, 9, 16 or 25, for the decoder of your choice')
    for y in (140, 250, 360):
        d.arrow((728, y), (728, y + 36))
    d.save('sdnreverb-sphere.svg')


def library():
    d = Drawing(440, 'The files of the port',
                'The three libraries, the four programs that use them, and the page and the plugin that run these programs.')
    d.band(10, 130, 1, 'Libraries', 'dsp/*.lib')
    d.box(34, 46, 280, 78, 'sdnreverb.lib', 'the network, its design', 'f:sd.reverb', key=True)
    d.box(360, 46, 280, 78, 'roomreverb.lib', 'the room, its images, its microphones,', 'the equalizer: from faust-vibereverb')
    d.box(686, 46, 280, 78, 'roomtables.lib', 'random times of the echoes')
    d.arrow((360, 85), (314, 85))
    d.arrow((686, 85), (640, 85))
    d.band(150, 130, 3, 'Programs', 'dsp/*.dsp · the same one, with another FORMAT')
    for i, (name, what) in enumerate((('sdnreverb', 'stereo'), ('sdnreverb_surround', '5.1 and 7.1'), ('sdnreverb_binaural', 'headphones'), ('sdnreverb_ambisonics', '25 channels, AmbiX'))):
        d.box(34 + 236 * i, 186, 224, 78, name, what, key=i == 0)
    d.arrow((174, 124), (174, 186))
    for i in range(3):
        d.arrow((258 + 236 * i, 225), (270 + 236 * i, 225))
    d.band(290, 130, 2, 'Hosts', 'they find the controls by their names')
    d.box(34, 326, 460, 78, 'Web page', 'web/ · WebAssembly by faust-rs, in an AudioWorklet; its own', 'Ambisonic decoder for headphones and loudspeakers')
    d.box(518, 326, 448, 78, 'Plugin', 'plugin/ · C++ by faust-rs and iPlug2:', 'standalone, VST3, CLAP, Audio Unit')
    d.arrow((264, 280), (264, 326))
    d.arrow((742, 280), (742, 326))
    d.save('sdnreverb-library.svg')


for f in (room, node, model, turns, sphere, library):
    f()

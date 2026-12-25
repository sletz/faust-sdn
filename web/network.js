// The network of dsp/sdnreverb.lib seen from above, for the plan of the page: where its nodes are and which of them are linked.
// The same as plugin/Network.h; tests/network.mjs and tests/network.cpp compare both with SDNReverb.

const clamp = (x, lo, hi) => Math.min(hi, Math.max(lo, x));
const REACHES = [1, 2, 3, 4, 6, 16, 0]; // the menu "Wall links"; 0: Auto

/** The lines of a network: each wall has the 2 * reach nearest ones as neighbours, the other nodes have every node. */
export function lineCount(walls, reach, top) {
  const others = top + 1;
  return walls * (Math.min(walls - 1, 2 * reach) + others) + others * (walls + others - 1);
}
/** Auto: the most links that keep the network within 100 lines. */
export const reachOf = (walls, choice, top) => REACHES[choice] || ([16, 6, 4, 3, 2].find((r) => lineCount(walls, r, top) <= 100) ?? 1);

/** The corners of a room of w by l metres, its other sizes multiplied by k: as in rr.reverb. */
export function corners(get, w, l, k) {
  const turn = (n, f) => Array.from({ length: n }, (_, i) => f(i)), two = (n) => String(n).padStart(2);
  const plan = (() => {
    const nave = clamp(get("Nave width") * k, 1, w), box = [[0, 0], [w, 0], [w, l], [0, l]];
    switch (get("Room shape")) {
      case 1: return turn(get("Polygon corners"), (i) => [(get(`Corner ${two(i + 1)} X`) / 100) * w, (get(`Corner ${two(i + 1)} Y`) / 100) * l]);
      case 2: { const r = nave / 2, f = Math.min(r, 0.45 * l); return [[0, f], ...turn(6, (i) => [w / 2 - r * Math.cos((Math.PI * i) / 5), f - f * Math.sin((Math.PI * i) / 5)]), [w, f], [w, l], [0, l]]; }
      case 3: { const t = clamp(get("Transept depth") * k, 1, 0.6 * l), a = Math.min(nave, l - t - 1), x0 = (w - nave) / 2, x1 = (w + nave) / 2; return [[x0, 0], [x1, 0], [x1, a], [w, a], [w, a + t], [x1, a + t], [x1, l], [x0, l], [x0, a + t], [0, a + t], [0, a], [x0, a]]; }
      case 4: { const n = get("Rotunda sides"); return turn(n, (i) => { const a = (2 * Math.PI * (i + 0.5)) / n; return [(w / 2) * (1 - Math.sin(a)), (l / 2) * (1 - Math.cos(a))]; }); }
      default: return box;
    }
  })();
  // Without the corners that are less than 1 cm from the one before, and turning the same way as a shoebox.
  const near = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]) < 0.01, kept = [];
  for (const p of plan) if (!kept.length || !near(p, kept.at(-1))) kept.push(p);
  while (kept.length > 1 && near(kept[0], kept.at(-1))) kept.pop();
  if (kept.length < 3) return [[0, 0], [w, 0], [w, l], [0, l]];
  const area = kept.reduce((s, [x, y], i) => { const [u, v] = kept[(i + 1) % kept.length]; return s + x * v - y * u; }, 0);
  return area < 0 ? kept.reverse() : kept;
}

const contains = (plan, [x, y]) => plan.reduce((inside, a, i) => {
  const b = plan[(i + 1) % plan.length];
  return (a[1] > y) !== (b[1] > y) && x < a[0] + ((y - a[1]) * (b[0] - a[0])) / (b[1] - a[1]) ? !inside : inside;
}, false);
/** The point itself, or the nearest one of the plan, 10 cm inside. */
function inside(plan, p) {
  if (contains(plan, p)) return p;
  let least = Infinity, best = p, wall = [1, 0];
  plan.forEach((a, i) => {
    const b = plan[(i + 1) % plan.length], dx = b[0] - a[0], dy = b[1] - a[1], t = clamp(((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / Math.max(1e-12, dx * dx + dy * dy), 0, 1);
    const c = [a[0] + dx * t, a[1] + dy * t], d = Math.sqrt((p[0] - c[0]) ** 2 + (p[1] - c[1]) ** 2);
    if (d < least) { least = d; best = c; wall = [dx, dy]; }
  });
  const size = Math.max(1e-9, Math.hypot(...wall)), middle = [0, 1].map((m) => plan.reduce((s, q) => s + q[m], 0) / plan.length);
  let q = [best[0] - (0.1 * wall[1]) / size, best[1] + (0.1 * wall[0]) / size];
  for (let i = 1; i <= 20 && !contains(plan, q); i += 1) q = [0, 1].map((m) => best[m] + (middle[m] - best[m]) * 0.02 * i);
  return q;
}

/**
 * The nodes, in metres before "Size", with their surface (0 a wall, 1 the ceiling or a half of the vault, 2 the floor), and the links,
 * each pair once. get gives the value of a control of dsp/sdnreverb.dsp by its name.
 */
export function network(get) {
  const k = get("Size"), w = get("Room width") * k, l = get("Room length") * k, high = get("Room height") * k, shape = get("Room shape"), plan = corners(get, w, l, k);
  const rise = shape > 1 ? get("Vault rise") * k : 0, dome = shape === 4, span = dome ? Math.min(w, l) : clamp(get("Nave width") * k, 1, w);
  const ceiling = high + rise * (dome ? 2 / 3 : Math.PI / 4), kept = (x, size) => clamp(x, Math.min(0.05, size / 2), size - Math.min(0.05, size / 2));
  const place = (who) => {
    const p = [kept(get(`${who} X`) * k, w), kept(get(`${who} Y`) * k, l)];
    return [...(shape ? inside(plan, p) : p), kept(get(`${who} height`) * k, ceiling)];
  };
  const S = place("Source"), R = place("Listener"), walls = plan.length, top = rise > 0.05 ? 2 : 1;
  const nodes = plan.map((a, i) => {
    // Where the first reflection of the source meets the wall, towards the listener; not in its corners.
    const b = plan[(i + 1) % walls], dx = b[0] - a[0], dy = b[1] - a[1], t = ((S[0] - a[0]) * dx + (S[1] - a[1]) * dy) / Math.max(1e-12, dx * dx + dy * dy);
    const rx = 2 * (a[0] + dx * t) - S[0] - R[0], ry = 2 * (a[1] + dy * t) - S[1] - R[1], across = rx * dy - ry * dx;
    const v = Math.abs(across) < 1e-12 ? 0.5 : clamp(((a[0] - R[0]) * ry - (a[1] - R[1]) * rx) / across, 0.05, 0.95);
    return { x: a[0] + dx * v, y: a[1] + dy * v, surface: 0 };
  });
  const between = (toListener, toSource) => {
    const a = Math.max(0.01, toListener), t = a / (a + Math.max(0.01, toSource));
    return inside(plan, [R[0] + (S[0] - R[0]) * t, R[1] + (S[1] - R[1]) * t]);
  };
  const crown = top === 2 ? high + rise : Math.max(0.5, ceiling), over = between(crown - R[2], crown - S[2]);
  if (top === 1) nodes.push({ x: over[0], y: over[1], surface: 1 });
  else for (const side of [-1, 1]) { const q = inside(plan, [w / 2 + side * (span / 2) * Math.sin((50 * Math.PI) / 180), over[1]]); nodes.push({ x: q[0], y: q[1], surface: 1 }); }
  const under = between(R[2], S[2]);
  nodes.push({ x: under[0], y: under[1], surface: 2 });
  const reach = reachOf(walls, get("Wall links"), top), links = [];
  nodes.forEach((_, i) => { for (let j = i + 1; j < nodes.length; j += 1) if (j >= walls || Math.min(j - i, walls - (j - i)) <= reach) links.push([i, j]); });
  for (const n of nodes) { n.x /= k; n.y /= k; }
  return { nodes, links };
}

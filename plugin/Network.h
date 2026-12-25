// The network of dsp/sdnreverb.lib seen from above, for the plan of the plugin: where its nodes are and which of them are linked.
// The same as web/network.js; tests/network.mjs and tests/network.cpp compare both with SDNReverb.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <string>
#include <utility>
#include <vector>

namespace network {
struct Point { double x, y; };
struct Node { double x, y; int surface; }; // 0 a wall, 1 the ceiling or a half of the vault, 2 the floor
struct Network { std::vector<Node> nodes; std::vector<std::pair<int, int>> links; }; // metres before "Size"; each link once
constexpr double pi = 3.14159265358979323846;

// The lines of a network: each wall has the 2 * reach nearest ones as neighbours, the other nodes have every node.
inline int lineCount(int walls, int reach, int top) {
    const int others = top + 1;
    return walls * (std::min(walls - 1, 2 * reach) + others) + others * (walls + others - 1);
}
// The menu "Wall links". Auto: the most links that keep the network within 100 lines.
inline int reachOf(int walls, int choice, int top) {
    static const int reaches[] = {1, 2, 3, 4, 6, 16};
    if (choice < 6) return reaches[std::max(choice, 0)];
    for (const int r : {16, 6, 4, 3, 2}) if (lineCount(walls, r, top) <= 100) return r;
    return 1;
}

// The corners of a room of w by l metres, its other sizes multiplied by k: as in rr.reverb. get gives the value of a control by its name.
template <class Get> std::vector<Point> corners(const Get &get, double w, double l, double k) {
    std::vector<Point> p;
    const double nave = std::clamp(get("Nave width") * k, 1., w);
    switch (int(get("Room shape"))) {
    case 1:
        for (int i = 0, n = int(get("Polygon corners")); i < n; ++i) {
            char x[16], y[16];
            std::snprintf(x, sizeof x, "Corner %2d X", i + 1);
            std::snprintf(y, sizeof y, "Corner %2d Y", i + 1);
            p.push_back({get(x) / 100 * w, get(y) / 100 * l});
        }
        break;
    case 2: {
        const double r = nave / 2, front = std::min(r, .45 * l);
        p = {{0, front}};
        for (int i = 0; i <= 5; ++i) p.push_back({w / 2 - r * std::cos(pi * i / 5), front - front * std::sin(pi * i / 5)});
        for (const Point &q : {Point{w, front}, {w, l}, {0, l}}) p.push_back(q);
        break;
    }
    case 3: {
        const double t = std::clamp(get("Transept depth") * k, 1., std::max(1., .6 * l)), a = std::min(nave, l - t - 1), x0 = (w - nave) / 2, x1 = (w + nave) / 2;
        p = {{x0, 0}, {x1, 0}, {x1, a}, {w, a}, {w, a + t}, {x1, a + t}, {x1, l}, {x0, l}, {x0, a + t}, {0, a + t}, {0, a}, {x0, a}};
        break;
    }
    case 4:
        for (int i = 0, n = int(get("Rotunda sides")); i < n; ++i) { const double a = 2 * pi * (i + .5) / n; p.push_back({w / 2 * (1 - std::sin(a)), l / 2 * (1 - std::cos(a))}); }
        break;
    default: p = {{0, 0}, {w, 0}, {w, l}, {0, l}};
    }
    // Without the corners that are less than 1 cm from the one before, and turning the same way as a shoebox
    const auto touching = [](const Point &a, const Point &b) { return std::hypot(a.x - b.x, a.y - b.y) < .01; };
    std::vector<Point> kept;
    for (const Point &q : p) if (kept.empty() || !touching(q, kept.back())) kept.push_back(q);
    while (kept.size() > 1 && touching(kept.front(), kept.back())) kept.pop_back();
    if (kept.size() < 3) return {{0, 0}, {w, 0}, {w, l}, {0, l}};
    double area = 0;
    for (std::size_t i = 0; i < kept.size(); ++i) { const Point &a = kept[i], &b = kept[(i + 1) % kept.size()]; area += a.x * b.y - a.y * b.x; }
    if (area < 0) std::reverse(kept.begin(), kept.end());
    return kept;
}

inline bool contains(const std::vector<Point> &plan, const Point &p) {
    bool in = false;
    for (std::size_t i = 0; i < plan.size(); ++i) {
        const Point &a = plan[i], &b = plan[(i + 1) % plan.size()];
        if ((a.y > p.y) != (b.y > p.y) && p.x < a.x + (p.y - a.y) * (b.x - a.x) / (b.y - a.y)) in = !in;
    }
    return in;
}
// The point itself, or the nearest one of the plan, 10 cm inside
inline Point inside(const std::vector<Point> &plan, const Point &p) {
    if (contains(plan, p)) return p;
    double least = 1e300, dx = 1, dy = 0;
    Point best = p, middle{0, 0};
    for (std::size_t i = 0; i < plan.size(); ++i) {
        const Point &a = plan[i], &b = plan[(i + 1) % plan.size()];
        const double x = b.x - a.x, y = b.y - a.y, t = std::clamp(((p.x - a.x) * x + (p.y - a.y) * y) / std::max(1e-12, x * x + y * y), 0., 1.);
        const Point c{a.x + x * t, a.y + y * t};
        const double d = std::sqrt((p.x - c.x) * (p.x - c.x) + (p.y - c.y) * (p.y - c.y));
        if (d < least) { least = d; best = c; dx = x; dy = y; }
        middle.x += a.x / double(plan.size()); middle.y += a.y / double(plan.size());
    }
    const double size = std::max(1e-9, std::hypot(dx, dy));
    Point q{best.x - .1 * dy / size, best.y + .1 * dx / size};
    for (int i = 1; i <= 20 && !contains(plan, q); ++i) q = {best.x + (middle.x - best.x) * .02 * i, best.y + (middle.y - best.y) * .02 * i};
    return q;
}

template <class Get> Network make(const Get &get) {
    const double k = get("Size"), w = get("Room width") * k, l = get("Room length") * k, high = get("Room height") * k;
    const int shape = int(get("Room shape"));
    const std::vector<Point> plan = corners(get, w, l, k);
    const bool dome = shape == 4;
    const double rise = shape > 1 ? get("Vault rise") * k : 0, span = dome ? std::min(w, l) : std::clamp(get("Nave width") * k, 1., w);
    const double ceiling = high + rise * (dome ? 2. / 3 : pi / 4);
    const auto kept = [](double x, double size) { const double m = std::min(.05, size / 2); return std::clamp(x, m, size - m); };
    struct Place { Point p; double z; };
    const auto place = [&](const char *x, const char *y, const char *z) {
        const Point p{kept(get(x) * k, w), kept(get(y) * k, l)};
        return Place{shape ? inside(plan, p) : p, kept(get(z) * k, ceiling)};
    };
    const Place S = place("Source X", "Source Y", "Source height"), R = place("Listener X", "Listener Y", "Listener height");
    const int walls = int(plan.size()), top = rise > .05 ? 2 : 1;
    Network net;
    for (int i = 0; i < walls; ++i) {
        // Where the first reflection of the source meets the wall, towards the listener; not in its corners
        const Point &a = plan[std::size_t(i)], &b = plan[std::size_t((i + 1) % walls)];
        const double dx = b.x - a.x, dy = b.y - a.y, t = ((S.p.x - a.x) * dx + (S.p.y - a.y) * dy) / std::max(1e-12, dx * dx + dy * dy);
        const double rx = 2 * (a.x + dx * t) - S.p.x - R.p.x, ry = 2 * (a.y + dy * t) - S.p.y - R.p.y, across = rx * dy - ry * dx;
        const double v = std::abs(across) < 1e-12 ? .5 : std::clamp(((a.x - R.p.x) * ry - (a.y - R.p.y) * rx) / across, .05, .95);
        net.nodes.push_back({a.x + dx * v, a.y + dy * v, 0});
    }
    const auto between = [&](double toListener, double toSource) {
        const double a = std::max(.01, toListener), t = a / (a + std::max(.01, toSource));
        return inside(plan, {R.p.x + (S.p.x - R.p.x) * t, R.p.y + (S.p.y - R.p.y) * t});
    };
    const double crown = top == 2 ? high + rise : std::max(.5, ceiling);
    const Point over = between(crown - R.z, crown - S.z), under = between(R.z, S.z);
    if (top == 1) net.nodes.push_back({over.x, over.y, 1});
    else for (const int side : {-1, 1}) { const Point q = inside(plan, {w / 2 + side * span / 2 * std::sin(50 * pi / 180), over.y}); net.nodes.push_back({q.x, q.y, 1}); }
    net.nodes.push_back({under.x, under.y, 2});
    const int reach = reachOf(walls, int(get("Wall links")), top), n = int(net.nodes.size());
    for (int i = 0; i < n; ++i) for (int j = i + 1; j < n; ++j) if (j >= walls || std::min(j - i, walls - (j - i)) <= reach) net.links.push_back({i, j});
    for (Node &q : net.nodes) { q.x /= k; q.y /= k; }
    return net;
}
}

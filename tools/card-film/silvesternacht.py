"""Baut und rendert den Kartenfilm "Silvesternacht": Flug in der blauen Stunde über ein verschneites Tal zu einem dunklen Holzhaus.

Auf einer Kuppe davor sitzen Fuchs und Hase im Schnee, neben ihnen brennt eine Wunderkerze. Über dem Dorf weiter hinten
im Tal steigt das Feuerwerk auf und taucht den Schnee in buntes Licht.
Aufruf und Bausteine siehe bausteine.py, das Feuerwerk steht in feuerwerk.py.
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bausteine import *  # noqa: E402,F403  bringt auch bpy, math, np und Vector mit
from feuerwerk import Feuerwerk  # noqa: E402

rng = np.random.default_rng(31)
random.seed(31)
tall = opt.format == "tall"
UP = np.array([0, 0, 1.0])
CUBE = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]

# ---------------------------------------------------------------- Zeitplan und Aufbau
# Bis SHOW steigen nur zwei einzelne Raketen. Ab SHOW brennt das große Feuerwerk, sein Muster wiederholt sich alle
# LOOP Bilder. Die Musik (tools/card-music/silvesternacht.mjs) rechnet mit denselben Bildern.
FLIGHT, SHOW = 262, FILM - LOOP
EARLY = (62, 140)

# Im Querformat steht alles Wichtige links, rechts bleibt Platz für den Gruß. Im Hochformat zeigen schmale Handys nur
# die mittleren zwei Drittel der Breite: Haus, Paar und Feuerwerk rücken deshalb zusammen, und das Feuerwerk steht
# tiefer, damit ein Teil davon unter dem Gruß (obere 43 Prozent) frei bleibt.
PAIR = (1.2, 0.0) if tall else (0.0, 0.0)
HOUSE_AT = (-5.6, 36.0) if tall else (-9.5, 36.0)
HOUSE_TURN = math.radians(16 if tall else 22)
FIRE_Y = 225.0
FIRE_X, FIRE_W = (0.0, 36.0) if tall else (-12.0, 66.0)
FIRE_Z, FIRE_H = (27.0, 78.0) if tall else (44.0, 66.0)
VIEW = (-15, 15) if tall else (-25, 19)  # Winkel, in dem der Blick von der Kamera zum Feuerwerk frei bleibt


# ---------------------------------------------------------------- Gelände
def axis(y):
    """Mitte des Tals. Sie schwingt nur weit vor dem Haus."""
    return 9 * np.sin(y * 0.013 + 0.4) * smooth(-25, -130, y)


def _land(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    side = np.abs(x - axis(y))
    slopes = 38 * smooth(44, 240, side) ** 1.25
    mound = 5.0 * np.exp(-((x - FIRE_X) / 95) ** 2 - ((y - FIRE_Y - 8) / 58) ** 2)  # das Dorf liegt auf einer flachen Anhöhe am Talende
    crag = (0.55 * (1 - np.abs(np.sin(x * 0.019 + y * 0.011 + 1))) + 0.3 * (1 - np.abs(np.sin(x * 0.043 - y * 0.029 + 2)))
            + 0.15 * (1 - np.abs(np.sin(x * 0.097 + y * 0.071))))
    far = 78 * smooth(340, 660, y) ** 1.2 * (0.65 + 0.6 * crag)
    near = np.hypot(x - PAIR[0], y - 0.6)
    waves = 0.75 * (1.1 * np.sin(x * 0.07 + 1) * np.sin(y * 0.05) + 0.4 * np.sin(x * 0.21) * np.cos(y * 0.17)) * smooth(6, 28, near)
    knoll = 0.95 * np.exp(-((x - PAIR[0]) / 5.5) ** 2 - ((y - 0.6) / 4.5) ** 2)
    # Kleine Wehen. Die verbogenen Phasen verhindern, dass sie von oben als gleichmäßiges Raster zu sehen sind.
    small = (0.045 * np.sin(x * 1.7 + 0.4 * y + 2.3 * np.sin(0.23 * x - 0.31 * y)) * np.sin(y * 1.3 + 1 + 1.9 * np.sin(0.29 * x + 0.17 * y + 1))
             + 0.018 * np.sin(x * 4.1 + 1.5 * np.sin(0.7 * y)) * np.sin(y * 3.7 + 1.3 * np.sin(0.9 * x))) * smooth(0.6, 2.2, near)
    return slopes + mound + far + waves + knoll + small


HOUSE_Z = float(_land(*HOUSE_AT))


def ground(x, y):
    """Höhe des Schnees: Talboden mit der Kuppe des Paars, Hänge, hinten die Anhöhe mit dem Dorf und die Berge. Am Haus ist er eben."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    yard = smooth(12.5, 6.5, np.hypot(x - HOUSE_AT[0], y - HOUSE_AT[1]))
    return _land(x, y) * (1 - yard) + HOUSE_Z * yard


# ---------------------------------------------------------------- Kamerapfad
END_XY = (0.0, -12.5) if tall else (0.4, -9.6)
END = Vector((*END_XY, float(ground(*END_XY)) + 2.5))
_yaw, _pitch = (math.radians(a) for a in ((0.0, 12.5) if tall else (10.3, 8.1)))
AIM_END = END + 100 * Vector((math.sin(_yaw) * math.cos(_pitch), math.cos(_yaw) * math.cos(_pitch), math.sin(_pitch)))
LENS = 26 if tall else 27
# Zeit (0 bis 1), Position. Erst hoch über dem Tal, dann hinab und flach den Schlittenspuren nach.
KEYS = [(0.0, (-10, -205, 50)), (0.2, (-13, -160, 41)), (0.42, (-9, -108, 24)), (0.58, (-4, -70, 10.5)), (0.7, (-1, -48, 6.2)),
        (0.84, (0.6, -27, 4.0)), (1.0, tuple(END))]
PATH = np.array([spline(KEYS, t) for t in np.linspace(0, 1, 400)])


def path_x(y):
    return np.interp(y, PATH[:, 1], PATH[:, 0])


# ---------------------------------------------------------------- Fuchs und Hase (zuerst, felt() rechnet sonst die ganze Szene durch)
pair = fox_and_hare(PAIR[0], PAIR[1], float(ground(*PAIR)) - 0.03)
stand(PAIR[0] - 1.35, PAIR[1] - 0.25, float(ground(PAIR[0] - 1.35, PAIR[1] - 0.25)) - 0.02, 0.95, 40)


# ---------------------------------------------------------------- Helfer (Wall, box, balls, shell und Nodes wie in winterbach.py)
class Wall:
    """Koordinaten einer Wand: u quer, v nach oben, n nach außen."""

    def __init__(self, org, right, face=0.0):
        self.org, self.right, self.face = np.asarray(org, float), np.asarray(right, float), face
        self.normal = np.cross(self.right, UP)

    def at(self, u, v, n=0.0):
        return self.org + self.right * u + UP * v + self.normal * (n + self.face)

    def slab(self, out, u, v, n, mat):
        out.add([self.at(a, b, c) for a in u for b in v for c in n], CUBE, mat)


def box(out, x, y, z, mat):
    out.add([(a, b, c) for a in x for b in y for c in z], CUBE, mat)


def balls(out, centers, radius, mat=0, seg=6):
    one = Mesh()
    ball(one, (0, 0, 0), radius, 0, seg)
    v, f, c = one.v[0], np.array(one.f), np.asarray(centers, float).reshape(-1, 3)
    if len(c):
        out.add((v[None] + c[:, None]).reshape(-1, 3), (f[None] + (np.arange(len(c)) * len(v))[:, None, None]).reshape(-1, 4), mat)


def shell(out, top, bottom, mat):
    """Geschlossene Schale zwischen zwei Gittern gleicher Form (Zeilen, Spalten, 3)."""
    rows, cols = top.shape[:2]
    idx = np.arange(rows * cols).reshape(rows, cols)
    quads = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    ring = np.concatenate([idx[0, :-1], idx[:-1, -1], idx[-1, :0:-1], idx[:0:-1, 0]])
    a, b, c = top[0, 0], top[1, 0], top[1, 1]
    if np.dot(np.cross(b - a, c - b), top[0, 0] - bottom[0, 0] + 1e-9 * UP) < 0:
        quads = quads[:, ::-1]
    else:
        ring = ring[::-1]
    nxt, low = np.roll(ring, -1), rows * cols
    sides = np.stack([ring, ring + low, nxt + low, nxt], -1)
    out.add(np.concatenate([top.reshape(-1, 3), bottom.reshape(-1, 3)]), np.concatenate([quads, quads[:, ::-1] + low, sides]), mat)


def dist_poly(x, y, pts):
    x, y = np.asarray(x, float), np.asarray(y, float)
    best = np.full(np.broadcast(x, y).shape, 1e9)
    for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
        dx, dy = bx - ax, by - ay
        u = np.clip(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy), 0, 1)
        best = np.minimum(best, np.hypot(x - ax - u * dx, y - ay - u * dy))
    return best


class Nodes:
    """Kurzschrift zum Verdrahten von Shader-Knoten. Werte dürfen Zahlen, Farben oder Ausgänge anderer Knoten sein."""

    def __init__(self, tree):
        self.n, self.l = tree.nodes, tree.links

    def put(self, socket, value):
        if value is None:
            return
        if isinstance(value, bpy.types.NodeSocket):
            self.l.new(value, socket)
        elif isinstance(value, (int, float)):
            socket.default_value = value
        else:
            socket.default_value = tuple(value) + (1,) * (len(socket.default_value) - len(value))

    def new(self, kind, **props):
        node = self.n.new(kind)
        for name, value in props.items():
            setattr(node, name, value)
        return node

    def value(self, name, start=0.0):
        node = self.new("ShaderNodeValue", name=name)
        node.outputs[0].default_value = start
        return node.outputs[0]

    def math(self, op, a, b=None, c=None):
        node = self.new("ShaderNodeMath", operation=op)
        for socket, value in zip(node.inputs, (a, b, c)):
            self.put(socket, value)
        return node.outputs[0]

    def vmath(self, op, a, b=None):
        node = self.new("ShaderNodeVectorMath", operation=op)
        self.put(node.inputs[0], a), self.put(node.inputs[1], b)
        return node.outputs["Value" if op in ("DOT_PRODUCT", "LENGTH") else "Vector"]

    def noise(self, vector, scale, detail):
        node = self.new("ShaderNodeTexNoise")
        node.inputs["Scale"].default_value, node.inputs["Detail"].default_value = scale, detail
        self.put(node.inputs["Vector"], vector)
        return node.outputs["Fac"]

    def remap(self, value, lo, hi, to_lo=0.0, to_hi=1.0):
        node = self.new("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        for name, v in (("Value", value), ("From Min", lo), ("From Max", hi), ("To Min", to_lo), ("To Max", to_hi)):
            self.put(node.inputs[name], v)
        return node.outputs[0]

    def ramp(self, fac, stops):
        node = self.new("ShaderNodeValToRGB")
        elements = node.color_ramp.elements
        for i, (pos, color) in enumerate(stops):
            element = elements[i] if i < 2 else elements.new(pos)
            element.position, element.color = pos, (*color, 1)
        self.put(node.inputs[0], fac)
        return node.outputs[0]

    def mix(self, fac, a, b, blend="MIX"):
        """Mischt zwei Farben. Mit blend="ADD" kommt b mal fac zu a hinzu."""
        node = self.new("ShaderNodeMix", data_type="RGBA", blend_type=blend)
        self.put(node.inputs[0], fac), self.put(node.inputs[6], a), self.put(node.inputs[7], b)
        return node.outputs[2]

    def blend(self, fac, a, b):
        node = self.new("ShaderNodeMix")
        self.put(node.inputs[0], fac), self.put(node.inputs[2], a), self.put(node.inputs[3], b)
        return node.outputs[0]


# ---------------------------------------------------------------- Spuren im Schnee
def curve(points, step=0.3):
    """Weiche Linie durch die Punkte, in gleichmäßigen Schritten abgetastet."""
    keys = [(i, (px, py, 0.0)) for i, (px, py) in enumerate(points)]
    dense = np.array([spline(keys, t)[:2] for t in np.linspace(0, len(points) - 1, 30 * len(points))])
    far = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(dense, axis=0).T))])
    along = np.arange(0, far[-1], step)
    return np.stack([np.interp(along, far, dense[:, 0]), np.interp(along, far, dense[:, 1])], -1)


_front = np.array([math.sin(HOUSE_TURN), -math.cos(HOUSE_TURN)])  # Richtung, in die die Haustür schaut
DOOR = np.array(HOUSE_AT) + _front * 5.4
TRACK_X = 3.6 if tall else 5.8
# Schlittenspur: das Tal herauf, rechts an der Kuppe vorbei und in einem Bogen zum Haus
TRACK = ([(float(path_x(y)) + 2.2, float(y)) for y in range(-215, -34, 14)]
         + [(TRACK_X - 1.2, -22), (TRACK_X, -9), (TRACK_X + 0.2, 2), (TRACK_X - 1.4, 12), (0.3 * PAIR[0] + 1.0, 21), (HOUSE_AT[0] + 6.5, 27.5),
            tuple(DOOR + _front * 1.2)])
TRACK_LINE = curve(TRACK)

# ---------------------------------------------------------------- Boden
gx = np.concatenate([np.linspace(-540, -150, 30), np.linspace(-144, -34, 40), np.arange(-32, 32.01, 0.4), np.linspace(34, 144, 40),
                     np.linspace(150, 540, 30)])
gy = np.concatenate([np.linspace(-340, -226, 14), np.arange(-222, -40, 0.8), np.arange(-40, 62.01, 0.3), np.linspace(63, 300, 150),
                     np.linspace(304, 700, 70)])
X, Y = np.meshgrid(gx, gy)
Z = ground(X, Y)
terrain = Mesh()
idx = np.arange(X.size).reshape(X.shape)
terrain.add(np.stack([X, Y, Z], -1), np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4))
place(terrain.build("Boden", [SNOW], (0,)))


def floor(x, y):
    """Höhe des Bodennetzes an einer Stelle, damit Spuren genau aufliegen."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    i, j = np.clip(np.searchsorted(gx, x) - 1, 0, len(gx) - 2), np.clip(np.searchsorted(gy, y) - 1, 0, len(gy) - 2)
    u, v = (x - gx[i]) / (gx[i + 1] - gx[i]), (y - gy[j]) / (gy[j + 1] - gy[j])
    return (Z[j, i] * (1 - u) + Z[j, i + 1] * u) * (1 - v) + (Z[j + 1, i] * (1 - u) + Z[j + 1, i + 1] * u) * v


STEP = plain("Spur", (0.3, 0.4, 0.62), 0.95)
TROD = plain("Schlittenbahn", (0.56, 0.66, 0.86), 0.9)
marks = Mesh()


def ribbons(line, offsets, width, lift, mat):
    """Bänder entlang einer Linie, seitlich um offsets versetzt."""
    d = np.gradient(line, axis=0)
    d /= np.hypot(d[:, 0], d[:, 1])[:, None]
    normal = np.stack([-d[:, 1], d[:, 0]], -1)
    count = len(line)
    row = np.arange(count - 1)
    for off in offsets:
        both = np.concatenate([line + normal * (off - width / 2), line + normal * (off + width / 2)])
        marks.add(np.column_stack([both, floor(both[:, 0], both[:, 1]) + lift]), np.stack([row, row + 1, row + 1 + count, row + count], -1), mat)


ribbons(TRACK_LINE, (0.0,), 0.62, 0.012, 1)
ribbons(TRACK_LINE, (-0.21, 0.21), 0.085, 0.02, 0)


def trail(points, size, stride=0.33):
    """Fußspuren entlang eines Wegs, abwechselnd links und rechts."""
    line = curve(points, stride)
    d = np.gradient(line, axis=0)
    for i, ((x, y), (dx, dy)) in enumerate(zip(line, d)):
        n = math.hypot(dx, dy)
        dx, dy = dx / n, dy / n
        x, y = x - dy * (0.09 if i % 2 else -0.09) + rng.uniform(-0.02, 0.02), y + dx * (0.09 if i % 2 else -0.09) + rng.uniform(-0.03, 0.03)
        turn = math.atan2(dy, dx) - math.pi / 2
        print_ = Mesh()
        ball(print_, (0, 0, 0), (size, size * 1.5, 0.012), 0, 10)
        rot = np.array([[math.cos(turn), -math.sin(turn), 0], [math.sin(turn), math.cos(turn), 0], [0, 0, 1]])
        marks.add(print_.v[0] @ rot.T + np.array([x, y, float(floor(x, y)) + 0.012]), print_.f)


# Die beiden sind vom Haus zur Kuppe gestapft
for off, size in ((-0.28, 0.06), (0.26, 0.045)):
    trail([tuple(DOOR + _front * 0.6 + np.array([off, 0])), (HOUSE_AT[0] + 4.5 + off, 22), (PAIR[0] - 1.6 + off, 9), (PAIR[0] - 0.9 + off, 2.6),
           (PAIR[0] + (FOX_X if off < 0 else HARE_X), 0.55)], size)
place(marks.build("Spuren", [STEP, TROD], (0,)))


# ---------------------------------------------------------------- Holzhaus
def planked(mat, per_meter, strength=0.6):
    """Waagerechte Bretterfugen als Relief."""
    n, l = mat.node_tree.nodes, mat.node_tree.links
    bsdf = n["Principled BSDF"]
    k = Nodes(mat.node_tree)
    sep = k.new("ShaderNodeSeparateXYZ")
    k.put(sep.inputs[0], k.new("ShaderNodeTexCoord").outputs["Object"])
    groove = k.remap(k.math("FRACT", k.math("MULTIPLY", sep.outputs["Z"], per_meter)), 0.0, 0.14)
    bump = k.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = strength, 0.03
    k.put(bump.inputs["Height"], groove)
    before = bsdf.inputs["Normal"].links
    if before:
        l.new(before[0].from_socket, bump.inputs["Normal"])
    l.new(bump.outputs[0], bsdf.inputs["Normal"])
    return mat


def window_glow(name, strength):
    """Warm leuchtende Scheibe, von Fenster zu Fenster etwas anders."""
    mat, _, _, bsdf = material(name)
    k = Nodes(mat.node_tree)
    tex = k.noise(k.new("ShaderNodeTexCoord").outputs["Object"], 0.8, 2)
    k.put(bsdf.inputs["Emission Color"], k.ramp(tex, [(0.32, (1.0, 0.45, 0.08)), (0.7, (1.0, 0.7, 0.25))]))
    bsdf.inputs["Base Color"].default_value = (0.3, 0.12, 0.03, 1)
    bsdf.inputs["Emission Strength"].default_value = strength
    return mat


WOOD = planked(snowy("Holz dunkel", (0.022, 0.012, 0.008), (0.1, 0.052, 0.028), 1.0, 1.3, 2.2, bump=0.5, stretch=(0.5, 0.5, 6)), 5.5)
TRIM = snowy("Fensterholz", (0.5, 0.46, 0.38), (0.66, 0.62, 0.52), 1.0, 1.3, 2, bump=0.1)
ROOFWOOD = snowy("Dachholz", (0.02, 0.011, 0.008), (0.085, 0.042, 0.024), 1.0, 1.3, 2.2, bump=0.5, stretch=(0.5, 0.5, 6))
STONE = snowy("Stein", (0.08, 0.08, 0.09), (0.27, 0.26, 0.25), 1.0, 1.3, 4.5, bump=1.0)
BRICK = snowy("Ziegel", (0.12, 0.035, 0.025), (0.3, 0.1, 0.06), 1.0, 1.3, 5, bump=0.8)
DOORWOOD = planked(snowy("Tür", (0.05, 0.02, 0.01), (0.16, 0.07, 0.03), 1.0, 1.3, 2.2, bump=0.5, stretch=(0.5, 0.5, 6)), 5.5)
PANE = window_glow("Fenster", 1.7)
DARK_PANE = plain("Fenster dunkel", (0.015, 0.025, 0.05), 0.12)
CURTAIN = plain("Vorhang", (0.75, 0.27, 0.05), 0.9, 0, 0.55)
GREEN = snowy("Tannengrün", (0.012, 0.05, 0.028), (0.045, 0.14, 0.06), 1.15, 1.7, 9)
ICE = plain("Eiszapfen", (0.72, 0.84, 0.96), 0.12)
BULB = plain("Lichterkette", (1.0, 0.6, 0.24), 1, 0, 30)
M = dict(wood=0, trim=1, roof=2, snow=3, pane=4, stone=5, brick=6, door=7, green=8, ice=9, dark=10, iron=11, glow=12, curtain=13, bulb=14)
HOUSE_MATS = [WOOD, TRIM, ROOFWOOD, SNOW, PANE, STONE, BRICK, DOORWOOD, GREEN, ICE, DARK_PANE, IRON, GLASS, CURTAIN, BULB]
SMOOTH = (M["snow"], M["green"], M["bulb"])


def window(out, wall, u, v, ww, wh, lit=True):
    """Sprossenfenster mit Rahmen, Vorhängen und Schnee auf dem Sims."""
    l, r, b, t = u - ww / 2, u + ww / 2, v - wh / 2, v + wh / 2
    wall.slab(out, (l, r), (b, t), (0.0, 0.02), M["pane"] if lit else M["dark"])
    for u0, u1, v0, v1 in ((l - 0.08, l, b - 0.08, t + 0.08), (r, r + 0.08, b - 0.08, t + 0.08), (l, r, t, t + 0.08), (l, r, b - 0.08, b)):
        wall.slab(out, (u0, u1), (v0, v1), (0.0, 0.07), M["trim"])
    wall.slab(out, (u - 0.02, u + 0.02), (b, t), (0.02, 0.05), M["trim"])
    wall.slab(out, (l, r), (v - 0.02, v + 0.02), (0.02, 0.05), M["trim"])
    wall.slab(out, (l - 0.13, r + 0.13), (b - 0.14, b - 0.08), (0.0, 0.19), M["trim"])
    ball(out, wall.at(u, b - 0.07, 0.1), np.abs(wall.right) * ww * 0.56 + np.abs(wall.normal) * 0.1 + UP * 0.07, M["snow"], 10)
    if lit:
        fold = ww * 0.36
        out.add([wall.at(l, t, 0.03), wall.at(l, b + 0.1, 0.03), wall.at(l + fold, t, 0.03)], [[0, 1, 2]], M["curtain"])
        out.add([wall.at(r, t, 0.03), wall.at(r - fold, t, 0.03), wall.at(r, b + 0.1, 0.03)], [[0, 1, 2]], M["curtain"])


def blanket(out, surface, normal, thick, seed, rows=10, cols=17):
    """Schneedecke auf einer Dachfläche. surface(S, T): S läuft vom First (0) zur Traufe (1), T entlang des Firsts von -1 bis 1."""
    r = np.random.default_rng(int(abs(seed * 7 + 3)))
    S, T = np.meshgrid(np.linspace(0, 1.05, rows), np.linspace(-1.02, 1.02, cols), indexing="ij")
    rounded = np.sqrt(np.clip((1.05 - S) / 0.17, 0, 1)) * np.sqrt(np.clip((1.02 - np.abs(T)) / 0.07, 0, 1))
    drift = thick * (1 + 0.28 * np.sin(T * 5 + seed) * np.cos(S * 4 + seed * 0.7)) + r.normal(0, 0.02, S.shape) * smooth(0, 0.2, S)
    lean = smooth(0, 0.3, S)[..., None]
    base = surface(S, T)
    cover = base + (UP * (1 - lean) + normal * lean) * (drift * rounded)[..., None] - UP * (0.7 * np.clip(S - 1, 0, 1))[..., None]
    shell(out, cover, base, M["snow"])


def cottage(seed, w, d, pitch=42.0, wall_h=2.9):
    """Dunkles Holzhaus mit steilem Schneedach und zwei Gauben, Vorderseite bei -y, First entlang x.

    Liefert das Netz, die Stellen für Lichter als (Ort, Stärke, Reichweite) und die Schornsteinspitze.
    """
    r = np.random.default_rng(seed)
    out, lights = Mesh(), []
    top = wall_h
    walls = {"front": (Wall((0, -d / 2, 0), (1, 0, 0)), w), "right": (Wall((w / 2, 0, 0), (0, 1, 0)), d),
             "back": (Wall((0, d / 2, 0), (-1, 0, 0)), w), "left": (Wall((-w / 2, 0, 0), (0, -1, 0)), d)}
    for wall, width in walls.values():
        wall.slab(out, (-width / 2, width / 2), (-2.5, top), (-0.25, 0.0), M["wood"])
        wall.slab(out, (-width / 2 - 0.04, width / 2 + 0.04), (-2.5, 0.4), (-0.25, 0.05), M["stone"])
        for u in (-width / 2, width / 2):
            wall.slab(out, (u - 0.1, u + 0.1), (0.4, top), (0.0, 0.035), M["trim"])
    box(out, (-w / 2 + 0.2, w / 2 - 0.2), (-d / 2 + 0.2, d / 2 - 0.2), (top - 0.1, top), M["roof"])

    # Dach: s läuft vom First (0) zur Traufe (1), t entlang des Firsts von -1 bis 1
    across, along = np.array([0, 1.0, 0]), np.array([-1.0, 0, 0])
    span, length = d / 2, w / 2
    tan = math.tan(math.radians(pitch))
    eave, verge = 0.6, 0.5
    peak = top + 0.18 + span * tan

    def roof(side, s, t):
        out_ = (span + eave) * np.asarray(s, float)[..., None]
        return across * side * out_ + along * np.asarray(t, float)[..., None] * (length + verge) + UP * (peak - out_ * tan)

    for side in (-1, 1):
        S, T = np.meshgrid([0.0, 1.0], [-1.0, 1.0], indexing="ij")
        deck = roof(side, S, T)
        shell(out, deck, deck - UP * 0.18, M["roof"])
        normal = across * side * math.sin(math.radians(pitch)) + UP * math.cos(math.radians(pitch))
        blanket(out, lambda S, T: roof(side, S, T), normal, 0.32, seed + side)
        for t in np.arange(-0.97, 0.97, 0.36 / (length + verge)):
            if r.random() < 0.6:
                tip = roof(side, 1.02, t + r.uniform(-0.01, 0.01)) - UP * 0.16
                tube(out, [tip, tip - UP * r.uniform(0.15, 0.5)], [0.03, 0.003], 5, M["ice"])
    # Lichterkette unter der vorderen Traufe, sie hängt zwischen den Haken leicht durch
    chain = np.linspace(-0.97, 0.97, 41)
    balls(out, [roof(-1, 1.0, t) - UP * (0.3 + 0.1 * abs(math.sin(t * 13))) for t in chain], 0.04, M["bulb"], 6)
    for t in (-0.6, 0.0, 0.6):
        lights.append((roof(-1, 1.0, t) - UP * 0.5 - across * 0.4, 22, 7))

    # Giebel mit Dachfenster
    for name in ("left", "right"):
        wall, width = walls[name]
        half = width / 2
        out.add([wall.at(-half, top), wall.at(half, top), wall.at(0, top + half * tan)], [[0, 1, 2]], M["wood"])
        window(out, wall, 0, top + 0.95, 0.75, 0.85)

    # Schornstein
    place_ = across * span * 0.3 + along * length * 0.42
    px, py, high = float(place_[0]), float(place_[1]), peak + 0.75
    box(out, (px - 0.33, px + 0.33), (py - 0.33, py + 0.33), (top, high), M["brick"])
    box(out, (px - 0.41, px + 0.41), (py - 0.41, py + 0.41), (high, high + 0.1), M["brick"])
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        ball(out, (px + sx * 0.27, py + sy * 0.27, high + 0.12), (0.2, 0.2, 0.1), M["snow"], 8)

    # Zwei Gauben auf der vorderen Dachfläche
    q = span * 0.6  # waagerechter Abstand der Gaubenfront vom First
    base = peak - q * tan
    dw, dh, dt = 0.75, 1.2, math.tan(math.radians(40))
    for xc in (-w * 0.22, w * 0.22):
        face = Wall((xc, -q, base), (1, 0, 0))
        face.slab(out, (-dw, dw), (-0.4, dh), (-0.15, 0.0), M["wood"])
        out.add([face.at(-dw, dh), face.at(dw, dh), face.at(0, dh + dw * dt)], [[0, 1, 2]], M["wood"])
        window(out, face, 0, 0.62, 0.8, 0.85)
        low, high_ = base + dh - 0.18 * dt, base + dh + dw * dt
        for sx in (-1, 1):
            edge = xc + sx * (dw + 0.18)
            out.add([(xc + sx * dw, -q, base - 0.4), (xc + sx * dw, -q, base + dh), (xc + sx * dw, -q + dh / tan, base + dh)], [[0, 1, 2]], M["wood"])
            corners = np.array([[(xc, -q - 0.25, high_), (xc, -q + (high_ - base) / tan, high_)],
                                [(edge, -q - 0.25, low), (edge, -q + (low - base) / tan, low)]])

            def slope(S, T, c=corners):
                u = ((np.asarray(T, float) + 1) / 2)[..., None]
                first, drip = c[0, 0] + (c[0, 1] - c[0, 0]) * u, c[1, 0] + (c[1, 1] - c[1, 0]) * u
                return first + (drip - first) * np.asarray(S, float)[..., None]

            shell(out, corners, corners - UP * 0.1, M["roof"])
            blanket(out, slope, np.array([sx * math.sin(math.radians(40)), 0, math.cos(math.radians(40))]), 0.2, seed + xc + sx, 6, 7)
        lights.append((face.at(0, 0.5, 0.9), 10, 6))

    # Fenster, Tür mit Vordach, Kranz und Wandlaterne
    for name, (wall, width) in walls.items():
        front = name == "front"
        count = max(2, round(width / 2.6)) if name != "back" else max(1, round(width / 3.6))
        door_at = count // 2 if front else -1
        us = [-width / 2 + width * (i + 0.5) / count for i in range(count)]
        for i, u in enumerate(us):
            if i != door_at:
                window(out, wall, u, 1.6, 0.95, 1.15, lit=front or r.random() < 0.8)
        if front:
            u = us[door_at]
            wall.slab(out, (u - 0.48, u + 0.48), (0.0, 2.0), (-0.02, 0.03), M["door"])
            for u0, u1, v0, v1 in ((u - 0.6, u - 0.48, 0, 2.12), (u + 0.48, u + 0.6, 0, 2.12), (u - 0.48, u + 0.48, 2.0, 2.12)):
                wall.slab(out, (u0, u1), (v0, v1), (0.0, 0.08), M["trim"])
            wall.slab(out, (u - 0.95, u + 0.95), (-0.4, 0.1), (0.0, 1.0), M["stone"])
            wall.slab(out, (u - 1.0, u + 1.0), (2.33, 2.43), (0.0, 1.05), M["roof"])
            ball(out, wall.at(u, 2.47, 0.52), np.abs(wall.right) * 1.05 + np.abs(wall.normal) * 0.6 + UP * 0.14, M["snow"], 12)
            for side in (-1, 1):
                wall.slab(out, (u + side * 0.9 - 0.05, u + side * 0.9 + 0.05), (0.1, 2.33), (0.9, 1.0), M["roof"])
            ring = np.array([wall.at(u + 0.24 * math.cos(a), 1.45 + 0.24 * math.sin(a), 0.1) for a in np.linspace(0, 2 * math.pi, 15)[:-1]])
            balls(out, ring, 0.07, M["green"], 8)
            balls(out, ring[1::3] + wall.normal * 0.07, 0.022, M["bulb"], 6)
            wall.slab(out, (u + 0.78, u + 0.94), (1.66, 1.94), (0.05, 0.21), M["glow"])
            wall.slab(out, (u + 0.75, u + 0.97), (1.94, 1.99), (0.02, 0.24), M["iron"])
            lights.append((wall.at(u + 0.86, 1.8, 0.45), 30, 9))
        lights.append((wall.at(0, 1.3, 1.0), 36 if front else 24, 8))
    return out, lights, np.array([px, py, high + 0.2])


house_mesh, house_spots, chimney = cottage(7, 8.8, 7.2)
HOUSE = np.array([*HOUSE_AT, HOUSE_Z])
house_turn = np.array(Matrix.Rotation(HOUSE_TURN, 3, "Z"))
place(house_mesh.build("Haus", HOUSE_MATS, SMOOTH), tuple(HOUSE), (0, 0, HOUSE_TURN))
house_lights = []
for p, energy, far in house_spots:
    light = lamp(tuple(house_turn @ p + HOUSE), energy, radius=0.5, reach=far)
    light.data.use_shadow = False
    house_lights.append((light, energy))
chimney = house_turn @ chimney + HOUSE

# Rauch aus dem Schornstein: eine helle Fahne, die leicht verweht
SMOKE = bpy.data.materials.new("Rauch")
SMOKE.use_nodes = True
SMOKE.node_tree.nodes.clear()
k = Nodes(SMOKE.node_tree)
_pos = k.new("ShaderNodeNewGeometry").outputs["Position"]
# Das Rauschen steigt. Zwei um eine Schleifenlänge versetzte Kopien blenden ineinander über, so geht die Schleife nahtlos auf.
_drifts = [k.new("ShaderNodeMapping") for _ in range(2)]
_fade = k.new("ShaderNodeMix")
for _socket, _drift in zip((_fade.inputs[2], _fade.inputs[3]), _drifts):
    k.put(_drift.inputs["Vector"], _pos)
    k.put(_socket, k.noise(_drift.outputs[0], 1.4, 3))
SMOKE_RISE = np.array([0.25, 0.05, 1.0]) * LOOP / FPS  # Weg des Rauchs in einer Schleife
_puffs = k.remap(_fade.outputs[0], 0.36, 0.7)
_rim = k.math("POWER", k.math("SUBTRACT", 1.0, k.new("ShaderNodeLayerWeight").outputs["Facing"]), 1.6)
_dense = k.new("ShaderNodeAttribute", attribute_name="dicht").outputs["Fac"]
_glow, _clear, _both, _out = (k.new(kind) for kind in ("ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeOutputMaterial"))
_glow.inputs["Color"].default_value = (0.55, 0.62, 0.8, 1)
_glow.inputs["Strength"].default_value = 0.22
k.put(_both.inputs[0], k.math("MULTIPLY", k.math("MULTIPLY", _puffs, _rim), k.math("MULTIPLY", _dense, 0.6)))
k.put(_both.inputs[1], _clear.outputs[0]), k.put(_both.inputs[2], _glow.outputs[0])
k.put(_out.inputs["Surface"], _both.outputs[0])
SMOKE.surface_render_method = "BLENDED"
smoke, _u = Mesh(), np.linspace(0, 1, 16)
_sway = np.stack([0.35 * np.sin(_u * 5), 0.3 * np.sin(_u * 4 + 2.1), np.zeros(16)], -1) * _u[:, None]
tube(smoke, chimney + np.outer(_u, [0, 0, 8.0]) + np.outer(_u ** 1.8, [4.2, 1.0, 0]) + _sway, 0.17 + 1.3 * _u ** 0.8, 12)
smoke_mesh = smoke.build("Rauch", [SMOKE], (0,))
smoke_mesh.attributes.new("dicht", "FLOAT", "POINT").data.foreach_set("value", np.repeat(smooth(0, 0.14, _u) * (1 - smooth(0.4, 1.0, _u)), 12))
place(smoke_mesh).visible_shadow = False

# ---------------------------------------------------------------- Dorf im Tal
HUT_WOOD = snowy("Dorfholz", (0.02, 0.013, 0.01), (0.09, 0.05, 0.03), 1.0, 1.3, 2.2)
PANE_FAR = plain("Fenster fern", (1.0, 0.58, 0.2), 1, 0, 11)
SPARK = plain("Dorflicht", (1.0, 0.66, 0.3), 1, 0, 60)


def prism(out, corners, mat):
    """Satteldach als geschlossener Körper: zwei Giebeldreiecke, zwei Dachflächen und der Boden."""
    out.add(corners, [(0, 1, 2), (3, 5, 4)], mat)
    out.add(corners, [(0, 2, 5, 3), (1, 4, 5, 2), (0, 3, 4, 1)], mat)


def hut(seed, w, d, h):
    """Einfaches Haus für die Ferne: Wände, Schneedach, leuchtende Fenster."""
    r = np.random.default_rng(seed)
    out = Mesh()
    box(out, (-w / 2, w / 2), (-d / 2, d / 2), (-5, h), 0)
    peak, o = h + w * 0.42, 0.35
    prism(out, [(-w / 2 - o, -d / 2 - o, h - 0.1), (w / 2 + o, -d / 2 - o, h - 0.1), (0, -d / 2 - o, peak),
                (-w / 2 - o, d / 2 + o, h - 0.1), (w / 2 + o, d / 2 + o, h - 0.1), (0, d / 2 + o, peak)], 1)
    for u in np.linspace(-w / 2, w / 2, 4)[1:-1]:
        if r.random() < 0.85:
            box(out, (u - 0.5, u + 0.5), (-d / 2 - 0.04, -d / 2), (1.0, 2.2), 2)
    if r.random() < 0.7:
        box(out, (-0.45, 0.45), (-d / 2 - 0.04, -d / 2), (h + 0.5, h + 1.5), 2)
    for sx in (-1, 1):
        for v in np.linspace(-d / 2, d / 2, 4)[1:-1]:
            if r.random() < 0.6:
                box(out, sorted((sx * w / 2, sx * (w / 2 + 0.04))), (v - 0.5, v + 0.5), (1.0, 2.2), 2)
    return out.build(f"Dorfhaus {seed}", [HUT_WOOD, SNOW, PANE_FAR], ())


def church():
    out = Mesh()
    box(out, (-4, 4), (0, 15), (-5, 6.5), 0)
    prism(out, [(-4.4, -0.3, 6.4), (4.4, -0.3, 6.4), (0, -0.3, 11.2), (-4.4, 15.3, 6.4), (4.4, 15.3, 6.4), (0, 15.3, 11.2)], 1)
    box(out, (-2.2, 2.2), (-4.4, 0), (-5, 15.5), 0)
    tube(out, [(0, -2.2, 15.4), (0, -2.2, 17.0), (0, -2.2, 25.5)], [3.3, 1.9, 0.05], 4, 1)
    for x in (-1.0, 1.0):
        box(out, (x - 0.4, x + 0.4), (-4.45, -4.4), (11.8, 14.0), 2)
    box(out, (-0.7, 0.7), (-4.45, -4.4), (3.0, 6.2), 2)
    for sx in (-1, 1):
        box(out, sorted((sx * 2.2, sx * 2.25)), (-2.8, -1.6), (11.8, 14.0), 2)
        for v in (2.5, 6.0, 9.5, 13.0):
            box(out, sorted((sx * 4.0, sx * 4.05)), (v - 0.5, v + 0.5), (1.6, 5.0), 2)
    return out.build("Kirche", [HUT_WOOD, SNOW, PANE_FAR], ())


village = []  # (x, y, Radius)
CHURCH = (FIRE_X + 0.12 * FIRE_W, FIRE_Y + 12)
place(church(), (*CHURCH, float(ground(*CHURCH))), (0, 0, 0.25))
village.append((CHURCH[0], CHURCH[1] + 6, 13))
huts = [hut(i, *size) for i, size in enumerate(((7, 8, 3.2), (8, 7, 3.6), (6.5, 9, 3.0), (9, 8, 4.2)))]
for _ in range(400):
    x, y = FIRE_X + rng.uniform(-0.95, 0.95) * FIRE_W, FIRE_Y + rng.uniform(-36, 34)
    if len(village) >= 20:
        break
    if any(math.hypot(x - a, y - b) < c + 7 for a, b, c in village):
        continue
    place(random.choice(huts), (x, y, float(ground(x, y)) - 0.1), (0, 0, rng.uniform(-0.6, 0.6)))
    village.append((x, y, 6.5))
dots, village_lights = Mesh(), []
for i, (x, y, radius) in enumerate(village):
    a = rng.uniform(3.4, 6.0)
    px, py = x + radius * 0.9 * math.cos(a), y + radius * 0.9 * math.sin(a)
    balls(dots, [(px, py, float(ground(px, py)) + 3.2)], 0.3, 0, 6)
    if i % 3 == 0:
        light = lamp((px, py, float(ground(px, py)) + 3.4), 2600, radius=1.5, reach=45)
        light.data.use_shadow = False
        village_lights.append((light, 2600))
place(dots.build("Dorflichter", [SPARK], (0,)))
print("Dorf:", len(village))

# ---------------------------------------------------------------- Bäume
FROST = plain("Raureif", (0.7, 0.8, 0.93), 0.6)


def bare_tree(seed, height, lean=(0.0, 0.0)):
    """Kahler Laubbaum, die feinen Zweige tragen Raureif."""
    r = np.random.default_rng(seed)
    out = Mesh()
    steps = np.linspace(0, 1, 6)
    trunk = np.stack([lean[0] * steps ** 2 + r.normal(0, 0.12, 6) * steps, lean[1] * steps ** 2 + r.normal(0, 0.12, 6) * steps,
                      -0.4 + steps * height * 0.66], -1)
    tube(out, trunk, np.linspace(0.3, 0.09, 6) * height / 8, 14, 0, ridges=0.15, flare=0.8, seed=seed, steps=5)

    def grow(start, direction, length, radius, depth):
        pts, p, d = [np.array(start, float)], np.array(start, float), np.array(direction, float)
        for _ in range(5):
            d = d + r.normal(0, 0.24, 3) + np.array([0, 0, 0.07])
            d /= np.linalg.norm(d)
            p = p + d * length / 5
            pts.append(p)
        tube(out, pts, np.linspace(radius, radius * 0.35, 6), 8 if depth > 1 else 5, 0 if depth > 0 else 1)
        if depth:
            for i in range(2, 6):
                for _ in range(2 if depth > 1 else 3):
                    nd = d + r.normal(0, 0.7, 3)
                    grow(pts[i], nd / np.linalg.norm(nd), length * r.uniform(0.42, 0.62), radius * 0.42, depth - 1)

    for i in range(2, 6):
        for _ in range(2 + (i > 3)):
            d = r.normal(0, 0.6, 3) + np.array([0, 0, 0.55]) + (trunk[i] - trunk[i - 1]) * 0.3
            grow(trunk[i], d / np.linalg.norm(d), height * r.uniform(0.3, 0.46), 0.12 * height / 8 * (1.2 - 0.12 * i), 2)
    return out


def rotated(xy, turn=HOUSE_TURN):
    """Stelle neben dem Haus: xy im Maß des Hauses (x nach rechts, y nach hinten)."""
    return np.array(HOUSE_AT) + np.array(Matrix.Rotation(turn, 2)) @ np.array(xy, float)


# Ein großer Baum vor dem Haus und einer dahinter, im Vordergrund ein bereifter Strauch
solo = []
for i, (spot, height) in enumerate(((rotated((8.4, -4.6)), 8.2), (rotated((-8.6, 5.5)), 9.0), ((PAIR[0] + (4.4 if tall else 9.6), -2.2), 2.9),
                                    ((PAIR[0] + (-5.0 if tall else -8.4), 5.0), 2.4))):
    x, y = float(spot[0]), float(spot[1])
    place(bare_tree(300 + i * 17, height, (rng.uniform(-0.8, 0.8), rng.uniform(-0.6, 0.6))).build(f"Baum {i}", [BARK, FROST], (0, 1)),
          (x, y, float(ground(x, y))))
    solo.append((x, y))

far_firs = [fir(10, 15, 9, 7, 0, 0.75, seed=i).build(f"Tanne fern {i}", [NEEDLE, SNOW, BARK], (1, 2)) for i in range(4)]
near_firs = [fir(10, 24, 11, 13, 9, 0.8, seed=20 + i).build(f"Tanne nah {i}", [NEEDLE, SNOW, BARK], (1, 2)) for i in range(4)]

# Tannen: an den Hängen dicht, im Talgrund licht. Frei bleiben die Wiese um Kuppe und Haus, die Spuren, das Dorf,
# die Flugbahn und der Blick von der Kamera zum Feuerwerk.
tries = 64000
cx, cy = rng.uniform(-400, 400, tries), rng.uniform(-330, 640, tries)
cz = ground(cx, cy)
sizes = rng.uniform(0.75, 1.5, tries) * np.where(rng.random(tries) > 0.2, 1.0, 0.5)
side = np.abs(cx - axis(cy))
keep = rng.random(tries) <= np.maximum(0.06 + 0.94 * smooth(34, 95, side), 0.42 * smooth(120, 170, cy)) * smooth(96, 70, cz)
keep &= np.hypot((cx + 2) / 30, (cy - 16) / 46) > 1
keep &= dist_poly(cx, cy, TRACK) >= 2.4 + 2.0 * sizes
for a, b, radius in village:
    keep &= np.hypot(cx - a, cy - b) >= radius + 2.2 * sizes
_gap = np.hypot(cx[:, None] - PATH[None, ::4, 0], cy[:, None] - PATH[None, ::4, 1])
_over = PATH[::4, 2][np.argmin(_gap, axis=1)]
keep &= (np.min(_gap, axis=1) > 3.4 * sizes + 3) | (_over > cz + 16 * sizes + 2)
_az, _far = np.degrees(np.arctan2(cx - END.x, cy - END.y)), np.hypot(cx - END.x, cy - END.y)
_top = np.degrees(np.arctan2(cz + 13 * sizes - END.z, _far))
keep &= ~((_az > VIEW[0]) & (_az < VIEW[1]) & (cy > END.y) & (_top > 0.6) & (_far < FIRE_Y + 48))
spots, cells = [], {}
for x, y, size in zip(cx[keep], cy[keep], sizes[keep]):
    gap = 3.4 if abs(x) < 150 and y < 300 else 5.0
    c = (int(x // 6), int(y // 6))
    if any(math.hypot(x - a, y - b) < gap for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b in cells.get((c[0] + i, c[1] + j), [])):
        continue
    cells.setdefault(c, []).append((x, y))
    spots.append((x, y, size))
for x, y, size in spots:
    close = math.hypot(x - END.x, y - END.y) < 75 or (abs(x - path_x(y)) < 22 and -110 < y < 40)
    place(random.choice(near_firs if close else far_firs), (x, y, float(ground(x, y)) - 0.25),
          (rng.normal(0, 0.025), rng.normal(0, 0.025), rng.uniform(0, 6.28)), (size * 0.92, size * 0.92, size * rng.uniform(0.95, 1.25)))
print("Tannen:", len(spots))

# Tannen, die das Haus rahmen, und Jungwuchs am Rand der Wiese
for spot, size in ((rotated((-11.5, -1.0)), 1.15), (rotated((-14.5, 4.5)), 0.85), (rotated((11.5, 7.5)), 0.7), (rotated((-9.5, -7.5)), 0.3),
                   (rotated((12.5, -2.5)), 0.24)):
    x, y = float(spot[0]), float(spot[1])
    place(random.choice(near_firs), (x, y, float(ground(x, y)) - 0.2), (0, 0, rng.uniform(0, 6.28)), size)
for _ in range(40):
    x, y = PAIR[0] + rng.uniform(-22, 22), rng.uniform(-8, 30)
    if abs(x - PAIR[0]) < 9 or float(dist_poly(x, y, TRACK)) < 2.5 or math.hypot(x - HOUSE_AT[0], y - HOUSE_AT[1]) < 11:
        continue
    place(random.choice(near_firs), (x, y, float(ground(x, y)) - 0.05), (0, 0, rng.uniform(0, 6.28)), rng.uniform(0.07, 0.24))

# ---------------------------------------------------------------- Feuerwerk
# Takt in der Schleife, Art, Farbe, Ort quer (-1 bis 1) und in der Höhe (0 bis 1), Größe in Metern.
# Jede Bombe zündet bei SHOW + Takt zum ersten Mal und danach alle LOOP Bilder wieder. Die goldene Weide fällt mit
# Takt 78 auf Bild 288, also auf den Einsatz des Grußes bei 9,6 Sekunden.
BOMBS = [(0, "paeonie", "rot", -0.35, 0.45, 36), (14, "paeonie", "gruen", 0.5, 0.12, 26), (26, "chrysantheme", "gold", -0.8, 0.3, 29),
         (40, "ring", "violett", 0.15, 0.75, 32), (52, "knistern", "silber", -0.1, 0.05, 18), (64, "paeonie", "rosa", 0.85, 0.5, 29),
         (78, "weide", "gold", -0.2, 0.9, 44), (92, "paeonie", "tuerkis", -0.95, 0.2, 26), (104, "palme", "orange", 0.4, 0.15, 27)]
# Zwei Ungeduldige zünden schon während des Flugs
FIRST = [(EARLY[0], "paeonie", "rot", 0.25, 0.3, 22), (EARLY[1], "chrysantheme", "gold", -0.3, 0.42, 25)]
# Weit hinten feiern die Nachbartäler mit
DISTANT = [(20, "paeonie", "gold", -2.4, 0.62, 13), (58, "paeonie", "rosa", 1.9, 0.5, 12), (98, "paeonie", "gruen", 0.75, 0.74, 11)]

fw = Feuerwerk(seed=11)
for bombs, period in ((BOMBS, LOOP), (FIRST, 0)):
    for beat, kind, color, u, v, size in bombs:
        x, y = FIRE_X + u * FIRE_W, FIRE_Y + rng.uniform(-18, 22)
        lx, ly = FIRE_X + 0.4 * u * FIRE_W + rng.uniform(-5, 5), y - 14 + rng.uniform(-4, 4)
        # Mit Periode zählt das Zündbild in der Schleife, zu sehen ist die Bombe schon eine Periode früher.
        fw.shell(kind, color, (x, y, FIRE_Z + v * FIRE_H), size * (0.85 if tall and v < 0.35 else 1.0), FILM + beat if period else beat, period,
                 launch=(lx, ly, float(ground(lx, ly))), rise=36, light=1.0 if period else 0.45)
fw.thick = 0.6  # die fernen Bomben brauchen dickere Spuren, sonst sind sie schmaler als ein Bildpunkt
for beat, kind, color, u, v, size in DISTANT:
    x = FIRE_X + u * FIRE_W
    fw.shell(kind, color, (x, 560.0, float(ground(x, 560.0)) + 55 + 30 * v), size, FILM + beat, LOOP, light=0.0)
fw.build()

# Wunderkerze neben den beiden: kurze Funken, die immer wieder aus der Spitze schießen. Ihre Perioden teilen LOOP.
STICK = (PAIR[0] + 1.1, PAIR[1] + 0.55)
stick_foot = np.array([*STICK, float(ground(*STICK))])
TIP = stick_foot + np.array([0.05, 0.03, 0.72])
stick = Mesh()
tube(stick, [stick_foot - UP * 0.1, TIP], [0.006, 0.005], 5)
ball(stick, TIP, 0.016, 1, 8)
place(stick.build("Wunderkerze", [IRON, plain("Glut", (1.0, 0.82, 0.5), 1, 0, 45)], (1,)))
sparkler = Feuerwerk(seed=5, strength=16.0, thick=0.0045, name="Wunderkerzenfunken")
for period in (8, 10, 12, 15, 20, 24, 30, 40):
    count = 34
    dirs = sparkler.directions(count, 3.0)
    reach = rng.uniform(0.07, 0.24, count)
    paths = sparkler.fly(TIP, dirs, reach, 7, 0.2, 2.5, 5)
    sparkler.trails(paths, (1.0, 0.8, 0.5), rng.integers(0, period, count), rng.uniform(4, 7.5, count), period, first=-9999, tail=0.7, bright=1.0)
sparkler.build()
sparkler_light = lamp(tuple(TIP + UP * 0.05), 9, (1.0, 0.8, 0.52), 0.05, reach=9)
sparkler_light.data.use_shadow = False

# ---------------------------------------------------------------- Sterne und Himmel
STAR = plain("Stern", (0.95, 0.95, 1.0), 1, 0, 7)
stars = Mesh()
_turn, _lift = rng.uniform(0, 2 * math.pi, 900), np.arcsin(rng.uniform(0.06, 0.97, 900))
dome = np.stack([np.cos(_turn) * np.cos(_lift), np.sin(_turn) * np.cos(_lift), np.sin(_lift)], -1) * 1000
for size in (0.5, 0.75, 1.1):
    balls(stars, dome[rng.random(len(dome)) < (0.45 if size < 1 else 0.12)], size, 0, 4)
place(stars.build("Sterne", [STAR])).visible_shadow = False

world = bpy.data.worlds.new("Blaue Stunde")
scene.world = world
world.use_nodes = True
k = Nodes(world.node_tree)
look = k.new("ShaderNodeTexCoord").outputs["Generated"]
sep = k.new("ShaderNodeSeparateXYZ")
k.put(sep.inputs[0], look)
night = k.ramp(sep.outputs["Z"], [(0.0, (0.05, 0.062, 0.17)), (1.0, (0.002, 0.004, 0.022)), (0.08, (0.026, 0.038, 0.115)), (0.3, (0.007, 0.013, 0.05))])
# Letztes Abendrot links hinter den Bergen
DUSK = Vector((-0.6, 0.8, 0.04)).normalized()
dusk = k.math("MULTIPLY", k.math("POWER", k.remap(k.vmath("DOT_PRODUCT", look, tuple(DUSK)), 0.45, 1.0), 2.0), k.remap(sep.outputs["Z"], 0.17, 0.0))
seen = k.mix(dusk, night, (0.24, 0.085, 0.15), "ADD")
rays = k.new("ShaderNodeLightPath")
k.put(world.node_tree.nodes["Background"].inputs[0], k.mix(rays.outputs["Is Camera Ray"], (0.1, 0.17, 0.36), seen))
k.put(world.node_tree.nodes["Background"].inputs[1], k.blend(rays.outputs["Is Camera Ray"], 0.6, 1.0))


def sun(name, toward, color, energy, angle):
    """Paralleles Licht, das in Richtung toward scheint."""
    data = bpy.data.lights.new(name, "SUN")
    data.color, data.energy, data.angle = color, energy, angle
    ob = bpy.data.objects.new(name, data)
    ob.rotation_euler = Vector(toward).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(ob)
    return data


# Mondlicht von links hinten streift flach über den Schnee, der Himmel hellt von oben auf
moon_data = sun("Mondlicht", (0.62, -0.5, -0.58), (0.62, 0.74, 1.0), 0.8, 0.05)
moon_data.volume_factor = 0.35
sun("Himmelslicht", (0.2, 0.3, -1), (0.42, 0.58, 1.0), 0.24, 0.7)
# Das Licht des Feuerwerks kommt aus seiner Mitte und wirft lange Schatten auf die Kamera zu. Während des Flugs scheint es
# ohne Schatten: Von oben gesehen zeichnet das flache Licht sonst das Raster der Schattenkarte auf den Schnee.
FIRE_LIGHT = 5.0
_from_fire = Vector((PAIR[0], PAIR[1], 0)) - Vector((FIRE_X, FIRE_Y, FIRE_Z + 0.5 * FIRE_H))
fire_lights = [sun(name, _from_fire, (1, 1, 1), 0.0, 0.22) for name in ("Feuerwerkslicht", "Feuerwerkslicht im Flug")]
fire_lights[1].use_shadow = False
for data in fire_lights:
    data.volume_factor = 0.1

# ---------------------------------------------------------------- Dunst im Tal
fog = Mesh()
fog.add(np.array([(x, y, z) for x in (-540, 540) for y in (-340, 700) for z in (-12, 90)], float), CUBE)
FOG = bpy.data.materials.new("Dunst")
FOG.use_nodes = True
FOG.node_tree.nodes.clear()
k = Nodes(FOG.node_tree)
fog_out, vol = k.new("ShaderNodeOutputMaterial"), k.new("ShaderNodeVolumePrincipled")
k.put(fog_out.inputs["Volume"], vol.outputs[0])
vol.inputs["Color"].default_value = (0.7, 0.8, 1.0, 1)
vol.inputs["Anisotropy"].default_value = 0.45
_pos = k.new("ShaderNodeNewGeometry").outputs["Position"]
sep = k.new("ShaderNodeSeparateXYZ")
k.put(sep.inputs[0], _pos)
layer = k.remap(sep.outputs["Z"], 40, -6, 0.00015, 0.0024)
banks = k.remap(k.noise(_pos, 0.03, 3), 0.38, 0.7, 0.4, 1.8)
k.put(vol.inputs["Density"], k.math("MULTIPLY", layer, banks))
place(fog.build("Dunst", [FOG])).display_type = "WIRE"

# ---------------------------------------------------------------- Kamera und Ablauf
cam, cam_data = camera()
wanted = {int(x) + d for x in opt.frames.split(",") for d in (-1, 0, 1)} if opt.frames else None
prev = None
for f in range(FILM + LOOP + 1):
    if wanted is not None and f not in wanted:
        continue
    t = min(f / FLIGHT, 1)
    pos = Vector(spline(KEYS, t))
    ahead = Vector(spline(KEYS, min(t + 0.1, 1))) + Vector((0, 14, 0))
    ahead.z -= 0.8 * (1 - t)
    look_at = ahead.lerp(AIM_END, float(smooth(0.3, 0.95, t)))
    quat = (look_at - pos).to_track_quat("-Z", "Y")
    e = quat.to_euler("XYZ", prev) if prev else quat.to_euler()
    prev = e
    cam.location, cam.rotation_euler = pos, e
    cam_data.lens = LENS - 3 * (1 - float(smooth(0.3, 1, t)))
    key(cam, "location", f), key(cam, "rotation_euler", f), key(cam_data, "lens", f)

    phase = 2 * math.pi * (f - FILM) / LOOP
    lit = (f - SHOW - 12) / 88  # 0 bis 1, während das Feuerwerk beginnt: Die beiden rücken zusammen
    animate_lanterns(f, phase)
    animate_pair(pair, f, lit, phase)

    # Feuerwerk und sein Licht auf dem Schnee
    rgb = fw.animate(f)
    sparkler.animate(f)
    strength = float(rgb.max())
    landed = float(smooth(SHOW - 24, SHOW - 4, f))
    for data, share in zip(fire_lights, (landed, 1 - landed)):
        data.color = tuple(rgb / strength) if strength > 1e-4 else (1, 1, 1)
        data.energy = FIRE_LIGHT * strength * share
        key(data, "color", f), key(data, "energy", f)
    sparkler_light.data.energy = 9 * (1 + 0.3 * math.sin(phase * 7 + 1) + 0.2 * math.sin(phase * 13) + 0.15 * math.sin(phase * 29 + 2))
    key(sparkler_light.data, "energy", f)

    for i, (light, energy) in enumerate(house_lights + village_lights):
        light.data.energy = energy * (1 + 0.05 * math.sin(phase * 2 + i) + 0.03 * math.sin(phase * 5 + i * 1.7))
        key(light.data, "energy", f)
    part = ((f - FILM) % LOOP) / LOOP
    for _drift, shift in zip(_drifts, (part, part - 1)):
        _drift.inputs["Location"].default_value = tuple(-SMOKE_RISE * shift)
        key(_drift.inputs["Location"], "default_value", f)
    _fade.inputs[0].default_value = part
    key(_fade.inputs[0], "default_value", f)

render(exposure=0.6, fog_end=620)

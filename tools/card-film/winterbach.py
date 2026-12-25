"""Baut und rendert den Kartenfilm "Winterbach": Gleitflug dicht über einem offenen Bach hinauf zu einem Steg mit Fuchs und Hase.
Über dem Tal bricht der Mond durch die Wolken, und der Bach beginnt zu glitzern.

Aufruf und Bausteine siehe bausteine.py.
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bausteine import *  # noqa: E402,F403  bringt auch bpy, math, np und Vector mit

rng = np.random.default_rng(41)
random.seed(41)
tall = opt.format == "tall"
UP = np.array([0, 0, 1.0])

# ---------------------------------------------------------------- Bachlauf
# Der Bach kommt aus dem Tal (+y) auf die Kamera zu. Stützpunkte als (y, x), dazwischen weich gerundet.
_BROOK = np.array([(-150, 15), (-118, 9.5), (-96, 8), (-72, 3), (-52, 2.4), (-36, 4.6), (-20, 5.6), (-9, 5.2), (-1, 3.9), (6, 1.7),
                   (14, 0.6), (30, 0.6), (45, 0.0), (60, 1.5), (80, -1.0), (110, 2.0), (180, 0.0)], float)
_ys = np.arange(-160, 190.01, 0.1)
_kernel = np.exp(-0.5 * (np.arange(-120, 121) / 40.0) ** 2)
_xs = np.convolve(np.pad(np.interp(_ys, _BROOK[:, 0], _BROOK[:, 1]), 120, mode="edge"), _kernel / _kernel.sum(), "valid")
_slope = np.gradient(_xs, _ys)


def brook_x(y):
    """Mitte des Bachs."""
    return np.interp(y, _ys, _xs)


def half_width(y):
    return 0.9 + 1.2 * smooth(60, 5, y)


def water(y):
    """Höhe des Wasserspiegels. Talaufwärts steigt er etwas schneller."""
    y = np.asarray(y, float)
    return 0.012 * (y + 10) + 0.02 * np.maximum(y - 35, 0)


def brook_dist(x, y):
    return np.abs(x - brook_x(y)) / np.sqrt(1 + np.interp(y, _ys, _slope) ** 2)


# ---------------------------------------------------------------- Kamerapfad
# Im Hochformat steht der Gruß in den oberen 43 Prozent. Die Kamera schaut dort etwas höher, damit der Mond knapp darunter bleibt.
END = Vector((2.6, -15.6, 2.5)) if tall else Vector((2.2, -14.8, 2.8))
AIM_END = END + 40 * (Vector((-0.02, 1, 0.121)) if tall else Vector((0.2, 0.98, 0.055)))
LENS = 26 if tall else 27
MOON_UP = math.radians(8.5)
MOON_DIR = Vector((math.sin(math.radians(-2.0)) * math.cos(MOON_UP), math.cos(math.radians(-2.0)) * math.cos(MOON_UP), math.sin(MOON_UP)))


def over(y, height, dx=0.0):
    return (float(brook_x(y)) + dx, y, float(water(y)) + height)


# Zeit (0 bis 1), Position. Dicht über dem Wasser bachaufwärts, zuletzt hinauf über das linke Ufer hinter den Steg.
KEYS = [(0.0, over(-96, 1.7)), (0.22, over(-76, 1.25)), (0.45, over(-55, 1.15)), (0.66, over(-36, 1.3)), (0.83, over(-24, 1.9, -0.9)),
        (1.0, tuple(END))]
FLIGHT = 262
PATH = np.array([spline(KEYS, t) for t in np.linspace(0, 1, 400)])


# ---------------------------------------------------------------- Helfer (Wall, box, balls und shell wie in alpendorf.py)
CUBE = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]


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
    Wall((0, 0, 0), (1, 0, 0)).slab(out, x, z, (-y[1], -y[0]), mat)


def brick(out, center, ax, ay, az, mat):
    """Quader um center mit den halben Kanten ax, ay, az."""
    c, ax, ay, az = (np.asarray(v, float) for v in (center, ax, ay, az))
    out.add([c + i * ax + j * ay + k * az for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)], CUBE, mat)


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
        """Zahl, die später je Bild gesetzt wird."""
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


flows = []


def flowing(nodes, vector, scale, detail, speed):
    """Rauschen, das mit speed (Meter je Sekunde) wandert und sich nach LOOP Bildern nahtlos wiederholt.

    Zwei um eine Schleifenlänge versetzte Kopien werden ineinander überblendet, siehe animate_flows.
    """
    maps = [nodes.new("ShaderNodeMapping") for _ in range(2)]
    for m in maps:
        nodes.put(m.inputs["Vector"], vector)
    fade = nodes.new("ShaderNodeMix")
    for socket, m in zip((fade.inputs[2], fade.inputs[3]), maps):
        nodes.put(socket, nodes.noise(m.outputs[0], scale, detail))
    flows.append((maps, fade.inputs[0], np.asarray(speed, float)))
    return fade.outputs[0]


def animate_flows(f):
    part = ((f - FILM) % LOOP) / LOOP
    seconds = LOOP / FPS
    for maps, fade, speed in flows:
        for m, shift in zip(maps, (part, part - 1)):
            m.inputs["Location"].default_value = tuple(-speed * shift * seconds)
            key(m.inputs["Location"], "default_value", f)
        fade.default_value = part
        key(fade, "default_value", f)


# ---------------------------------------------------------------- Wege
def left_bank(y, off):
    return (float(brook_x(y)) - off, float(y))


BRIDGE_A, BRIDGE_B = np.array([-3.5, 14.5]), np.array([4.7, 15.4])
# Der Weg folgt dem linken Ufer, führt über die Brücke und drüben das Tal hinauf.
WAY = ([left_bank(y, 7.0) for y in range(-125, -28, 8)] + [(-5.2, -14), (-4.3, -4), (-4.7, 6), tuple(BRIDGE_A), tuple(BRIDGE_B), (6.6, 22), (6.0, 32),
       (5.6, 44), (7.5, 56), (8.5, 70), (6.0, 88), (8.0, 110), (6.0, 145)])
SIDE_WAYS = [[(-4.7, 6), (-7.6, 13.5)], [(6.3, 28), (8.6, 28.5)]]


def way(x, y):
    """1 auf dem festgetretenen Weg, 0 im Schnee."""
    near = dist_poly(x, y, WAY)
    for pts in SIDE_WAYS:
        near = np.minimum(near, dist_poly(x, y, pts) + 0.3)
    return smooth(1.5, 0.8, near)


# ---------------------------------------------------------------- Gelände
def ground(x, y):
    """Höhe des Schnees: Bachbett, flacher Talboden, Hänge links und rechts, hinten Berge mit einer Lücke für den Mond."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    d, hw = brook_dist(x, y), half_width(y)
    bank = -0.42 + 0.8 * smooth(hw - 0.5, hw + 1.3, d)
    rise = 3.2 * smooth(hw + 1, 75, d)
    side = np.abs(x - 2)
    slopes = 115 * smooth(50, 400, side) ** 1.35
    back = 150 * smooth(140, 520, y) ** 1.3 * (0.12 + 0.88 * smooth(15, 150, side))
    crag = (0.55 * (1 - np.abs(np.sin(x * 0.019 + y * 0.011 + 1))) + 0.3 * (1 - np.abs(np.sin(x * 0.043 - y * 0.029 + 2)))
            + 0.15 * (1 - np.abs(np.sin(x * 0.097 + y * 0.071))))
    mountains = (slopes + back) * (0.7 + 0.6 * crag)
    waves = (1.0 * np.sin(x * 0.07 + 1) * np.sin(y * 0.05) + 0.4 * np.sin(x * 0.21) * np.cos(y * 0.17)) * smooth(5, 34, d)
    dry = smooth(hw, hw + 2, d)
    small = (0.05 * np.sin(x * 1.7 + 0.4 * y) * np.sin(y * 1.3 + 1) + 0.02 * np.sin(x * 4.1) * np.sin(y * 3.7)) * dry
    return water(y) + bank + rise + mountains + waves + small - 0.06 * way(x, y) * dry


def ground_material():
    """Schnee, an steilen Hängen Fels. Auf den Wegen (Attribut "weg") ist der Schnee festgetreten."""
    mat, _, _, bsdf = material("Boden")
    k = Nodes(mat.node_tree)
    coord, geo = k.new("ShaderNodeTexCoord"), k.new("ShaderNodeNewGeometry")
    fine, coarse = k.noise(coord.outputs["Object"], 3, 6), k.noise(coord.outputs["Object"], 0.11, 8)
    trodden = k.noise(coord.outputs["Object"], 9, 3)
    snow = k.ramp(fine, [(0.35, (0.74, 0.82, 0.94)), (0.68, (0.84, 0.89, 0.97))])
    rock = k.ramp(coarse, [(0.3, (0.035, 0.04, 0.055)), (0.7, (0.17, 0.17, 0.2))])
    sep = k.new("ShaderNodeSeparateXYZ")
    k.put(sep.inputs[0], geo.outputs["Normal"])
    steep = k.remap(k.math("MULTIPLY_ADD", coarse, 0.3, sep.outputs["Z"]), 0.86, 0.7)
    path = k.new("ShaderNodeAttribute", attribute_name="weg").outputs["Fac"]
    land = k.mix(k.math("MULTIPLY", path, 0.55), k.mix(steep, snow, rock), (0.5, 0.57, 0.72))
    k.put(bsdf.inputs["Base Color"], land)
    k.put(bsdf.inputs["Roughness"], k.math("MULTIPLY_ADD", path, -0.2, 0.85))
    bump = k.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.7, 0.07
    k.put(bump.inputs["Height"], k.math("MULTIPLY_ADD", k.math("MULTIPLY", trodden, path), 0.6, k.math("MULTIPLY", fine, 0.25)))
    k.put(bsdf.inputs["Normal"], bump.outputs[0])
    return mat


gx = np.concatenate([np.linspace(-480, -45, 55), np.linspace(-42, -8.5, 48), np.arange(-8.2, 15.01, 0.22), np.linspace(15.5, 45, 42),
                     np.linspace(48, 480, 55)])
gy = np.concatenate([np.linspace(-330, -135, 28), np.linspace(-131, -111, 12), np.arange(-110, 45.01, 0.3), np.linspace(45.6, 132, 110),
                     np.linspace(136, 560, 60)])
X, Y = np.meshgrid(gx, gy)
terrain = Mesh()
idx = np.arange(X.size).reshape(X.shape)
terrain.add(np.stack([X, Y, ground(X, Y)], -1), np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4))
terrain_mesh = terrain.build("Boden", [ground_material()], (0,))
terrain_mesh.attributes.new("weg", "FLOAT", "POINT").data.foreach_set("value", way(X, Y).ravel())
place(terrain_mesh)


# ---------------------------------------------------------------- Wasser
def water_material():
    """Dunkles, glattes Wasser. Kleine Wellen wandern bachabwärts und brechen das Mondlicht zu einer Glitzerbahn."""
    mat, _, _, bsdf = material("Wasser")
    k = Nodes(mat.node_tree)
    pos = k.new("ShaderNodeNewGeometry").outputs["Position"]
    ripples = flowing(k, pos, 5.0, 3, (0.1, -0.8, 0))
    swell = flowing(k, pos, 1.1, 2, (-0.05, -0.5, 0))
    bump = k.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.7, 0.08
    k.put(bump.inputs["Height"], k.math("MULTIPLY_ADD", swell, 0.8, k.math("MULTIPLY", ripples, 0.5)))
    k.put(bsdf.inputs["Normal"], bump.outputs[0])
    bsdf.inputs["Base Color"].default_value = (0.004, 0.011, 0.028, 1)
    bsdf.inputs["Roughness"].default_value = 0.09
    bsdf.inputs["IOR"].default_value = 1.33
    bsdf.inputs["Specular IOR Level"].default_value = 0.75
    return mat


wy = np.arange(-155, 182.01, 0.5)
reach = half_width(wy) + 1.9
stream = np.concatenate([np.stack([brook_x(wy) + s * reach, wy, water(wy)], -1) for s in (-1, 1)])
count = len(wy)
row = np.arange(count - 1)
water_mesh = Mesh()
water_mesh.add(stream, np.stack([row, row + count, row + count + 1, row + 1], -1))
place(water_mesh.build("Wasser", [water_material()], (0,)))


# ---------------------------------------------------------------- Holzhäuser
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


def timber(name, dark, light):
    return planked(snowy(name, dark, light, 1.0, 1.3, 2.2, bump=0.5, stretch=(0.5, 0.5, 6)), 5.5)


def window_glow():
    """Warm leuchtende Scheibe, von Fenster zu Fenster etwas anders."""
    mat, _, _, bsdf = material("Fenster")
    k = Nodes(mat.node_tree)
    tex = k.noise(k.new("ShaderNodeTexCoord").outputs["Object"], 0.8, 2)
    k.put(bsdf.inputs["Emission Color"], k.ramp(tex, [(0.32, (1.0, 0.45, 0.08)), (0.7, (1.0, 0.7, 0.25))]))
    bsdf.inputs["Base Color"].default_value = (0.3, 0.12, 0.03, 1)
    bsdf.inputs["Emission Strength"].default_value = 1.6
    return mat


WOODS = [timber("Holz braun", (0.045, 0.024, 0.013), (0.17, 0.09, 0.045)), timber("Holz grau", (0.05, 0.045, 0.04), (0.16, 0.14, 0.12)),
         timber("Holz rot", (0.07, 0.018, 0.012), (0.21, 0.06, 0.04)), timber("Holz honig", (0.09, 0.05, 0.02), (0.26, 0.15, 0.07))]
TRIM = snowy("Fensterholz", (0.5, 0.46, 0.38), (0.66, 0.62, 0.52), 1.0, 1.3, 2, bump=0.1)
ROOFWOOD = snowy("Dachholz", (0.02, 0.011, 0.008), (0.085, 0.042, 0.024), 1.0, 1.3, 2.2, bump=0.5, stretch=(0.5, 0.5, 6))
STONE = snowy("Stein", (0.08, 0.08, 0.09), (0.27, 0.26, 0.25), 1.0, 1.3, 4.5, bump=1.0)
BRICK = snowy("Ziegel", (0.12, 0.035, 0.025), (0.3, 0.1, 0.06), 1.0, 1.3, 5, bump=0.8)
DOOR = timber("Tür", (0.05, 0.02, 0.01), (0.16, 0.07, 0.03))
PANE = window_glow()
DARK_PANE = plain("Fenster dunkel", (0.015, 0.025, 0.05), 0.12)
CURTAIN = plain("Vorhang", (0.75, 0.27, 0.05), 0.9, 0, 0.55)
GREEN = snowy("Tannengrün", (0.012, 0.05, 0.028), (0.045, 0.14, 0.06), 1.15, 1.7, 9)
BOW = plain("Schleife", (0.55, 0.015, 0.03), 0.55, sheen=0.4)
ICE = plain("Eiszapfen", (0.72, 0.84, 0.96), 0.12)
BULB = plain("Lichterkette", (1.0, 0.6, 0.24), 1, 0, 30)
M = dict(wood=0, trim=1, roof=2, snow=3, pane=4, stone=5, brick=6, door=7, green=8, bow=9, ice=10, dark=11, iron=12, glow=13, curtain=14, bulb=15)
SMOOTH = (M["snow"], M["green"], M["bow"], M["bulb"])


def house_materials(wood):
    return [WOODS[wood], TRIM, ROOFWOOD, SNOW, PANE, STONE, BRICK, DOOR, GREEN, BOW, ICE, DARK_PANE, IRON, GLASS, CURTAIN, BULB]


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


def cottage(seed, w, d, ridge="x", dormers=1, pitch=42.0, wall_h=2.9):
    """Holzhaus mit steilem Schneedach, Vorderseite bei -y. Mit ridge="y" zeigt der Giebel nach vorn.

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
    across, along = (np.array([1.0, 0, 0]), np.array([0, 1.0, 0])) if ridge == "y" else (np.array([0, 1.0, 0]), np.array([-1.0, 0, 0]))
    span, length = (w / 2, d / 2) if ridge == "y" else (d / 2, w / 2)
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
        blanket(out, lambda S, T: roof(side, S, T), normal, 0.3, seed + side)
        for t in np.arange(-0.97, 0.97, 0.36 / (length + verge)):
            if r.random() < 0.6:
                tip = roof(side, 1.02, t + r.uniform(-0.01, 0.01))[0] - UP * 0.16
                tube(out, [tip, tip - UP * r.uniform(0.15, 0.5)], [0.03, 0.003], 5, M["ice"])

    # Giebel mit Dachfenster
    for name in (("front", "back") if ridge == "y" else ("left", "right")):
        wall, width = walls[name]
        half = width / 2
        out.add([wall.at(-half, top), wall.at(half, top), wall.at(0, top + half * tan)], [[0, 1, 2]], M["wood"])
        window(out, wall, 0, top + 0.95, 0.75, 0.85, lit=r.random() < 0.7)

    # Schornstein
    place_ = across * span * 0.3 + along * length * 0.42
    px, py, high = float(place_[0]), float(place_[1]), peak + 0.75
    box(out, (px - 0.33, px + 0.33), (py - 0.33, py + 0.33), (top, high), M["brick"])
    box(out, (px - 0.41, px + 0.41), (py - 0.41, py + 0.41), (high, high + 0.1), M["brick"])
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        ball(out, (px + sx * 0.27, py + sy * 0.27, high + 0.12), (0.2, 0.2, 0.1), M["snow"], 8)

    # Gauben auf der vorderen Dachfläche
    if ridge == "x" and dormers:
        q = span * 0.6  # waagerechter Abstand der Gaubenfront vom First
        base = peak - q * tan
        dw, dh, dt = 0.75, 1.2, math.tan(math.radians(40))
        for xc in ((0.0,) if dormers == 1 else (-w * 0.22, w * 0.22)):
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
                window(out, wall, u, 1.6, 0.95, 1.15, lit=r.random() < (0.9 if front else 0.75))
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
            balls(out, [wall.at(u, 1.21, 0.17), wall.at(u - 0.08, 1.14, 0.17), wall.at(u + 0.08, 1.14, 0.17)], 0.055, M["bow"], 6)
            balls(out, ring[1::3] + wall.normal * 0.07, 0.022, M["bulb"], 6)
            wall.slab(out, (u + 0.78, u + 0.94), (1.66, 1.94), (0.05, 0.21), M["glow"])
            wall.slab(out, (u + 0.75, u + 0.97), (1.94, 1.99), (0.02, 0.24), M["iron"])
            lights.append((wall.at(u + 0.86, 1.8, 0.45), 30, 9))
        lights.append((wall.at(0, 1.3, 1.0), 34 if front else 24, 8))
    return out, lights, np.array([px, py, high + 0.2])


houses, chimneys = [], []  # (x, y, Radius) für Abstände, Schornsteinspitzen für den Rauch


def put(seed, w, d, x, y, turn, wood=0, lit=1.0, **more):
    """Baut ein Haus und stellt es hin. turn ist die Richtung, in die die Vorderseite schaut (0 = nach -y, zur Kamera am Ende)."""
    out, lights, chimney = cottage(seed, w, d, **more)
    z = float(ground(x, y))
    place(out.build(f"Haus {seed}", house_materials(wood), SMOOTH), (x, y, z), (0, 0, turn))
    rot, at = np.array(Matrix.Rotation(turn, 3, "Z")), np.array([x, y, z])
    for p, energy, far in lights:
        light = lamp(tuple(rot @ p + at), energy * lit, radius=0.5, reach=far)
        light.data.use_shadow = False
    houses.append((x, y, max(w, d) * 0.5 + 3.5))
    chimneys.append(rot @ chimney + at)


# Um die Brücke
put(1, 8.0, 7.4, -10.8, 20.5, math.radians(38), 0, dormers=2)
put(2, 6.6, 7.4, -9.5, 37.0, math.radians(18), 2, ridge="y")
put(3, 7.6, 7.4, 12.0, 31.0, math.radians(-32), 3)
put(4, 6.4, 7.0, -6.0, 57.5, math.radians(10), 1, ridge="y")
put(5, 7.2, 7.4, 12.5, 61.0, math.radians(-20), 0)
# Weiter oben im Tal
for i, (x, y, turn) in enumerate(((-14, 82, 14), (13, 92, -12), (-9, 112, 6), (14, 128, -16), (-4, 150, 4), (17, 168, -10), (-16, 190, 12))):
    put(6 + i, 6.8, 7.2, x, y, math.radians(turn), i % 4, lit=0.8, ridge="xy"[i % 2])
# Am Bach unterhalb des Stegs, die Kamera fliegt an ihnen vorbei
put(20, 7.4, 7.4, float(brook_x(-46)) + 15.5, -46, math.radians(-80), 2)
put(21, 6.6, 7.2, float(brook_x(-68)) - 17.5, -68, math.radians(78), 3, ridge="y")
put(22, 7.2, 7.4, float(brook_x(-90)) + 15, -90, math.radians(-70), 1)
put(23, 6.8, 7.2, float(brook_x(-14)) + 16, -15, math.radians(-64), 0, ridge="y")
print("Häuser:", len(houses))


# ---------------------------------------------------------------- Rauch aus den Schornsteinen
def smoke_material():
    """Heller Dunst, der durch wanderndes Rauschen aufsteigt. "dicht" blendet ihn unten und oben aus."""
    mat = bpy.data.materials.new("Rauch")
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    k = Nodes(mat.node_tree)
    pos = k.new("ShaderNodeNewGeometry").outputs["Position"]
    puffs = k.remap(flowing(k, pos, 1.4, 3, (0.25, 0.05, 1.0)), 0.36, 0.7)
    rim = k.math("POWER", k.math("SUBTRACT", 1.0, k.new("ShaderNodeLayerWeight").outputs["Facing"]), 1.6)
    dense = k.new("ShaderNodeAttribute", attribute_name="dicht").outputs["Fac"]
    glow, clear, both, out = (k.new(kind) for kind in ("ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeOutputMaterial"))
    glow.inputs["Color"].default_value = (0.55, 0.62, 0.8, 1)
    k.put(glow.inputs["Strength"], k.value("Mond", 0.1))
    k.put(both.inputs[0], k.math("MULTIPLY", k.math("MULTIPLY", puffs, rim), k.math("MULTIPLY", dense, 0.6)))
    k.put(both.inputs[1], clear.outputs[0]), k.put(both.inputs[2], glow.outputs[0])
    k.put(out.inputs["Surface"], both.outputs[0])
    mat.surface_render_method = "BLENDED"
    return mat


SMOKE = smoke_material()
smoke, dense = Mesh(), []
for i, top in enumerate(chimneys):
    u = np.linspace(0, 1, 16)
    sway = np.stack([0.35 * np.sin(u * 5 + i), 0.3 * np.sin(u * 4 + i * 2.1), np.zeros(16)], -1) * u[:, None]
    tube(smoke, top + np.outer(u, [0, 0, 8.0]) + np.outer(u ** 1.8, [4.2, 1.0, 0]) + sway, 0.17 + 1.3 * u ** 0.8, 12)
    dense += list(np.repeat(smooth(0, 0.14, u) * (1 - smooth(0.4, 1.0, u)), 12))
smoke_mesh = smoke.build("Rauch", [SMOKE], (0,))
smoke_mesh.attributes.new("dicht", "FLOAT", "POINT").data.foreach_set("value", dense)
smoke_ob = place(smoke_mesh)
smoke_ob.visible_shadow = False


# ---------------------------------------------------------------- Brücke, Steg und Zäune
PLANK = snowy("Bohlen", (0.035, 0.02, 0.012), (0.15, 0.085, 0.045), 1.12, 1.4, 2.2, bump=0.5, stretch=(6, 0.5, 0.5))
BEAM = snowy("Balken", (0.03, 0.017, 0.01), (0.12, 0.065, 0.035), 1.0, 1.3, 2.2, bump=0.5, stretch=(0.5, 0.5, 6))
bridge_dir = np.array([*(BRIDGE_B - BRIDGE_A), 0.0])
BRIDGE_LEN = float(np.linalg.norm(bridge_dir))
bridge_dir /= BRIDGE_LEN
bridge_side = np.cross(UP, bridge_dir)  # zeigt bachaufwärts


def deck(u, off=0.0):
    """Punkt auf der Brücke: u von 0 (linkes Ufer) bis 1, off seitlich in Metern (positiv bachaufwärts)."""
    u = float(np.clip(u, -0.05, 1.05))
    p = np.array([*(BRIDGE_A + (BRIDGE_B - BRIDGE_A) * u), 0.72 + 0.8 * 4 * u * (1 - u)])
    return p + bridge_side * off


bridge = Mesh()
for u in np.arange(-0.02, 1.021, 0.26 / BRIDGE_LEN):
    brick(bridge, deck(u) - UP * 0.035, bridge_dir * 0.115, bridge_side * 0.85, UP * 0.035, 0)
for off in (-0.6, 0.6):
    tube(bridge, [deck(u, off) - UP * 0.17 for u in np.linspace(-0.03, 1.03, 9)], [0.09] * 9, 6, 1, steps=3)
rail_posts = np.linspace(0, 1, 6)
for off in (-0.8, 0.8):
    for u in rail_posts:
        foot = deck(u, off)
        tube(bridge, [foot - UP * 0.3, foot + UP * 1.02], [0.055, 0.05], 6, 1)
        ball(bridge, foot + UP * 1.05, (0.09, 0.09, 0.07), 2, 8)
    for height in (0.5, 0.95):
        tube(bridge, [deck(u, off) + UP * height for u in rail_posts], [0.04] * 6, 6, 1, steps=4)
    tube(bridge, [deck(u, off) + UP * 1.0 for u in rail_posts], [0.045] * 6, 6, 2, steps=4)
    # Lichterkette, die zwischen den Pfosten durchhängt
    for a, b in zip(rail_posts[:-1], rail_posts[1:]):
        hang_ = np.linspace(0, 1, 9)[1:-1]
        balls(bridge, [deck(a + (b - a) * h, off * 1.07) + UP * (0.84 - 0.13 * math.sin(math.pi * h)) for h in hang_], 0.03, 3, 6)
place(bridge.build("Brücke", [PLANK, BEAM, SNOW, BULB], (2, 3)))
for u in (0.25, 0.75):
    light = lamp(tuple(deck(u) + UP * 1.3), 26, radius=0.4, reach=8)
    light.data.use_shadow = False

# Steg, auf dem Fuchs und Hase sitzen: vom linken Ufer quer aufs Wasser hinaus
JETTY_Y, JETTY_HALF, JETTY_X = -6.55, 0.72, (0.1, 4.25)
DECK_Z = float(water(JETTY_Y)) + 0.5
jetty = Mesh()
for x in np.arange(JETTY_X[0], JETTY_X[1], 0.25):
    box(jetty, (x, x + 0.225), (JETTY_Y - JETTY_HALF, JETTY_Y + JETTY_HALF), (DECK_Z - 0.06, DECK_Z), 0)
for y in (JETTY_Y - 0.5, JETTY_Y + 0.5):
    box(jetty, (JETTY_X[0], JETTY_X[1]), (y - 0.06, y + 0.06), (DECK_Z - 0.2, DECK_Z - 0.06), 1)
for x in (2.6, 4.13):
    for y in (JETTY_Y - JETTY_HALF - 0.02, JETTY_Y + JETTY_HALF + 0.02):
        tube(jetty, [(x, y, DECK_Z - 1.3), (x, y, DECK_Z + 0.22)], [0.075, 0.065], 7, 1)
        ball(jetty, (x, y, DECK_Z + 0.25), (0.1, 0.1, 0.07), 2, 8)
place(jetty.build("Steg", [PLANK, BEAM, SNOW], (2,)))

FENCE_WOOD = snowy("Zaunholz", (0.03, 0.02, 0.014), (0.13, 0.08, 0.05), 1.0, 1.3, 3, bump=0.5)


def fence(mesh, pts):
    """Zaun entlang einer Linie: Pfosten alle zwei Meter, zwei Riegel, Schnee obenauf."""
    pts = np.array(pts, float)
    far = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
    along = np.linspace(0, far[-1], max(2, round(far[-1] / 2.0) + 1))
    xy = np.stack([np.interp(along, far, pts[:, 0]), np.interp(along, far, pts[:, 1])], -1)
    posts = np.column_stack([xy, ground(xy[:, 0], xy[:, 1])])
    for p in posts:
        tip = p + np.array([rng.normal(0, 0.03), rng.normal(0, 0.03), 1.02])
        tube(mesh, [p - UP * 0.3, tip], [0.065, 0.055], 6, 0)
        ball(mesh, tip + UP * 0.04, (0.095, 0.095, 0.075), 1, 8)
    for height in (0.45, 0.86):
        tube(mesh, posts + UP * height, [0.036] * len(posts), 5, 0)
    tube(mesh, posts + UP * 0.905, [0.04] * len(posts), 5, 1)


fences = Mesh()
fence(fences, [left_bank(y, 5.6) for y in range(-118, -28, 6)] + [(-3.9, -15), (-3.3, -9.5)])
fence(fences, [(-2.9, -1.5), (-3.3, 6), (-3.0, 12.4)])
fence(fences, [(5.3, 18.2), (5.0, 25), (4.6, 33), (4.2, 44), (6.1, 56), (7.1, 70)])
place(fences.build("Zäune", [FENCE_WOOD, SNOW], (1,)))

# Laternen am Weg
POST = Mesh()
tube(POST, [(0, 0, -0.3), (0, 0, 0.5), (0, 0, 0.6), (0, 0, 2.75)], [0.1, 0.085, 0.05, 0.04], 8)
for z in (0.55, 2.7):
    ball(POST, (0, 0, z), (0.075, 0.075, 0.04), 0, 8)
POST = POST.build("Laternenpfahl", [snowy("Gusseisen", (0.02, 0.02, 0.022), (0.05, 0.05, 0.055), 1.0, 1.3, 6)], (0,))
posts = []


def street_lamp(x, y, energy, shadow=False, reach=17):
    z = float(ground(x, y))
    place(POST, (x, y, z))
    place(lantern_mesh, (x, y, z + 2.74), (0, 0, x), 1.5).visible_shadow = False
    light = lamp((x, y, z + 3.05), energy, radius=0.2, reach=reach)
    light.data.use_shadow = shadow
    lantern_lamps.append((light, energy))
    posts.append((x, y))


for x, y, energy, shadow in ((-1.3, -8.3, 150, True), (-5.8, 1.5, 150, True), (-4.5, 13.4, 150, True), (5.8, 16.7, 150, True), (7.6, 27.5, 130, False),
                             (4.5, 40, 130, False), (8.8, 55, 120, False), (9.6, 71, 120, False), (4.8, 90, 110, False), (9.2, 112, 110, False)):
    street_lamp(x, y, energy, shadow)
for i, y in enumerate((-112, -92, -72, -52, -33)):
    street_lamp(*left_bank(y, 8.2 if i % 2 else 5.8), 140)
street_lamp(-6.0, -17.5, 140)

# ---------------------------------------------------------------- Steine im Bach
ROCK = snowy("Bachstein", (0.03, 0.035, 0.045), (0.14, 0.15, 0.17), 0.72, 1.02, 5, bump=1.0)
rocks = Mesh()
for _ in range(280):
    y = rng.uniform(-112, 70)
    mid = rng.random() < 0.1
    size = rng.uniform(0.1, 0.26) if mid else rng.uniform(0.14, 0.44)
    off = rng.uniform(-0.55, 0.55) * float(half_width(y)) if mid else rng.choice([-1, 1]) * (float(half_width(y)) + 0.44 + rng.normal(0, 0.4))
    x = float(brook_x(y)) + off
    if mid and np.min(np.hypot(PATH[:, 0] - x, PATH[:, 1] - y)) < 1.6 or abs(y - JETTY_Y) < 1.4 and x < 5:
        continue
    one = Mesh()
    ball(one, (0, 0, 0), (size, size * rng.uniform(0.6, 0.9), size * rng.uniform(0.45, 0.7)), 0, 10)
    turn = np.array(Matrix.Rotation(rng.uniform(0, 3.14), 3, "Z") @ Matrix.Rotation(rng.normal(0, 0.2), 3, "X"))
    rocks.add(one.v[0] @ turn.T + np.array([x, y, max(float(water(y)), float(ground(x, y))) + size * 0.12]), one.f)
place(rocks.build("Bachsteine", [ROCK], (0,)))


# ---------------------------------------------------------------- Bäume
FROST = plain("Raureif", (0.7, 0.8, 0.93), 0.6)


def bare_tree(seed, height, lean):
    """Kahle Erle, die sich über den Bach neigt. Die feinen Zweige tragen Raureif."""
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


def near_path(points, margin):
    """Kommt etwas der Kamera in die Quere?"""
    points = np.asarray(points, float)[::7]
    gap = np.linalg.norm(points[:, None, :] - PATH[None, ::8, :], axis=-1)
    return bool(np.any(gap < margin))


trees = []
for i, (y, side, height, more) in enumerate(((-88, 1, 8.5, 0), (-70, -1, 7.5, 0), (-58, 1, 9, 0), (-41, -1, 8, 0), (-30, 1, 8.5, 0), (-17, 1, 7.5, 0),
                                             (2.5, 1, 8.5, 0.9), (24, -1, 8, 0))):
    x = float(brook_x(y)) + side * (float(half_width(y)) + (2.3 if side > 0 else 1.9) + more)
    at = np.array([x, y, float(ground(x, y))])
    for attempt in range(12):
        tree = bare_tree(100 + i * 13 + attempt, height, (-side * rng.uniform(0.8, 2.0), rng.uniform(-0.8, 0.8)))
        if not near_path(np.concatenate(tree.v) + at, 1.25):
            break
    place(tree.build(f"Erle {i}", [BARK, FROST], (0, 1)), tuple(at))
    trees.append((x, y))

far_firs = [fir(10, 15, 9, 7, 0, 0.75, seed=i).build(f"Tanne fern {i}", [NEEDLE, SNOW, BARK], (1, 2)) for i in range(4)]
near_firs = [fir(10, 24, 11, 13, 9, 0.8, seed=20 + i).build(f"Tanne nah {i}", [NEEDLE, SNOW, BARK], (1, 2)) for i in range(3)]


# Tannen: Bach, Wege, Häuser, Laternen und die Flugbahn bleiben frei, an den Hängen steht der Wald dichter.
tries = 56000
cx, cy = rng.uniform(-330, 330, tries), rng.uniform(-260, 480, tries)
cz, cd = ground(cx, cy), brook_dist(cx, cy)
sizes = rng.uniform(0.75, 1.5, tries) * np.where(rng.random(tries) > 0.2, 1.0, 0.5)
keep = rng.random(tries) <= (0.12 + 0.88 * smooth(13, 60, cd)) * smooth(140, 85, cz - water(cy))
keep &= cd >= half_width(cy) + 3.2 + 2.6 * sizes
keep &= dist_poly(cx, cy, WAY) >= 2.2 + 1.6 * sizes
for pts in SIDE_WAYS:
    keep &= dist_poly(cx, cy, pts) >= 2.5
for a, b, rad in houses:
    keep &= np.hypot(cx - a, cy - b) >= rad + 1.8 * sizes
for a, b in posts + trees:
    keep &= np.hypot(cx - a, cy - b) >= 2.2 + sizes
keep &= ~((cy > -16) & (cy < 9) & (cx > -9) & (cx < 3.5))  # Ufer am Steg
keep &= np.min(np.hypot(cx[:, None] - PATH[None, ::4, 0], cy[:, None] - PATH[None, ::4, 1]), axis=1) > 3.4 * sizes + 2.5
spots, cells = [], {}
for x, y, d, size in zip(cx[keep], cy[keep], cd[keep], sizes[keep]):
    gap = 3.4 if d < 90 else 5.0
    c = (int(x // 6), int(y // 6))
    if any(math.hypot(x - a, y - b) < gap for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b in cells.get((c[0] + i, c[1] + j), [])):
        continue
    cells.setdefault(c, []).append((x, y))
    spots.append((x, y, size, d < 24 and -112 < y < 48))
for x, y, size, close in spots:
    place(random.choice(near_firs if close else far_firs), (x, y, float(ground(x, y)) - 0.25),
          (rng.normal(0, 0.025), rng.normal(0, 0.025), rng.uniform(0, 6.28)), (size * 0.92, size * 0.92, size * rng.uniform(0.95, 1.25)))
print("Tannen:", len(spots))

# Kleiner geschmückter Baum am linken Brückenkopf, seine Lichter brennen von Anfang an
tree_at = (-6.6, 16.4)
tree_lamps = christmas_tree(rng, (*tree_at, float(ground(*tree_at)) - 0.05), 0.5)


# ---------------------------------------------------------------- Fuchs und Hase auf dem Steg
PAIR_X, PAIR_Y = 3.05, JETTY_Y + 0.3
pair = fox_and_hare(PAIR_X, PAIR_Y, DECK_Z)
stand(4.0, JETTY_Y - 0.35, DECK_Z, 0.95, 44)
stand(1.55, JETTY_Y - 0.4, DECK_Z, 0.8, 30)

# Spuren vom Weg hinüber zum Steg
STEP = plain("Spur", (0.42, 0.52, 0.72), 0.95)
steps = Mesh()
for i in range(30):
    u = i / 29
    cx, cy = -4.0 + 4.3 * u, -3.6 - 3.0 * u ** 0.8
    for x0, s in ((-0.22, 0.06), (0.24, 0.045)):
        x, y = cx + x0 * 0.4, cy + x0 + (0.09 if i % 2 else -0.09) + rng.uniform(-0.03, 0.03)
        ball(steps, (x, y, float(ground(x, y)) + 0.004), (s * 1.5, s, 0.012), 0, 10)
place(steps.build("Spuren", [STEP], (0,)))


# ---------------------------------------------------------------- Spaziergänger
SKIN, NIGHT, WOOL = (0.75, 0.5, 0.38), (0.05, 0.04, 0.05), (0.85, 0.85, 0.82)


def person(name, size, coat, hat, scarf, head=1.0):
    """Filzfigur im Wintermantel mit Bommelmütze, Blick nach +y. size 1 ist ein Erwachsener."""
    blobs = [((-0.09, 0, 0.24), (0.085, 0.1, 0.26), NIGHT), ((0.09, 0, 0.24), (0.085, 0.1, 0.26), NIGHT),
             ((-0.09, 0.05, 0.05), (0.09, 0.15, 0.06), NIGHT), ((0.09, 0.05, 0.05), (0.09, 0.15, 0.06), NIGHT),
             ((0, 0, 0.74), (0.25, 0.2, 0.36), coat), ((0, 0, 1.1), (0.22, 0.17, 0.3), coat),
             ((-0.26, 0, 1.02), (0.075, 0.085, 0.3), coat), ((0.26, 0, 1.02), (0.075, 0.085, 0.3), coat),
             ((-0.28, 0.02, 0.73), (0.06, 0.06, 0.07), hat), ((0.28, 0.02, 0.73), (0.06, 0.06, 0.07), hat),
             ((0, 0, 1.37), (0.16, 0.15, 0.075), scarf), ((0.06, -0.15, 1.2), (0.05, 0.04, 0.16), scarf),
             ((0, 0.01, 1.5 + 0.02 * head), (0.125 * head, 0.13 * head, 0.145 * head), SKIN),
             ((0, -0.015, 1.5 + 0.12 * head), (0.14 * head, 0.14 * head, 0.115 * head), hat), ((0, -0.03, 1.5 + 0.27 * head), 0.06 * head, WOOL)]
    return felt(name, [(tuple(np.array(c) * size), tuple(np.broadcast_to(r_, 3) * size), col) for c, r_, col in blobs], 0.024 * max(size, 0.75))


# Weg der Gruppe: vom Haus am linken Ufer auf die Brücke. Dort bleiben sie stehen und schauen zum Mond.
_walk = [np.array([x, y, float(ground(x, y))]) for x, y in ((-9.6, 11.2), (-7.6, 12.3), (-5.6, 13.4))] + [deck(u) for u in np.linspace(0, 1, 21)]
_walk = np.array(_walk)
_walked = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(_walk, axis=0), axis=1))])
_bridge_start = _walked[3]
WALK_END, WALK_LEN = 250, 8.2
# Figur, Halt auf der Brücke (u), seitlicher Versatz beim Gehen und beim Stehen, Schrittlänge
walkers = [(person("Frau", 1.0, (0.5, 0.03, 0.04), (0.82, 0.8, 0.74), (0.1, 0.25, 0.14)), 0.6, 0.15, 0.42, 0.72),
           (person("Kind", 0.62, (0.75, 0.48, 0.08), (0.55, 0.05, 0.06), (0.8, 0.8, 0.76), 1.22), 0.49, -0.1, 0.45, 0.48),
           (person("Mann", 1.06, (0.07, 0.14, 0.3), (0.3, 0.2, 0.12), (0.6, 0.1, 0.08)), 0.39, 0.25, 0.4, 0.76)]
carried = place(lantern_mesh, (0.36, 0.14, 0.42), scale=0.62, parent=walkers[0][0])
carried.visible_shadow = False
carried_light = lamp((0.36, 0.14, 0.6), 46, radius=0.15, reach=10)
carried_light.parent = walkers[0][0]
lantern_lamps.append((carried_light, 46))


def animate_walkers(f, phase, calm):
    """Gehen mit leichtem Wippen, dann Halt am Geländer und Drehung zum Mond."""
    moving = min(f / WALK_END, 1)
    gone = 1 - (1 - moving) ** 1.4
    pace = (1 - moving) ** 0.4
    turned = float(smooth(WALK_END - 22, WALK_END + 34, f))
    for i, (ob, stop, off_walk, off_stand, step) in enumerate(walkers):
        s = _bridge_start + stop * BRIDGE_LEN - WALK_LEN * (1 - gone)
        p = np.array([np.interp(s, _walked, _walk[:, c]) for c in range(3)])
        ahead = np.array([np.interp(s + 0.3, _walked, _walk[:, c]) for c in range(3)]) - p
        side = np.array([-ahead[1], ahead[0], 0]) / (np.hypot(ahead[0], ahead[1]) + 1e-9)
        stride = math.pi * s / step
        p = p + side * (off_walk * (1 - turned) + off_stand * turned) + UP * 0.035 * abs(math.sin(stride)) * pace
        heading = math.atan2(-ahead[0], ahead[1]) * (1 - turned)
        ob.location = tuple(p)
        ob.rotation_euler = (0.03 * pace + 0.012 * math.sin(phase + i * 1.7) * calm, 0.05 * math.sin(stride) * pace, heading)
        key(ob, "location", f), key(ob, "rotation_euler", f)


# ---------------------------------------------------------------- Mond, Sterne und Himmel
def moon_material():
    """Leuchtende Scheibe mit blassen Flecken. Hinter den Wolken ("Mond" nahe 0) scheint sie nur schwach durch."""
    mat, _, _, bsdf = material("Mond")
    k = Nodes(mat.node_tree)
    seas = k.remap(k.noise(k.new("ShaderNodeTexCoord").outputs["Object"], 0.045, 4), 0.35, 0.7, 0.72, 1.0)
    shine = k.value("Mond", 0.0)
    bsdf.inputs["Base Color"].default_value = (0, 0, 0, 1)
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.92, 0.76, 1)
    k.put(bsdf.inputs["Emission Strength"], k.math("MULTIPLY", seas, k.math("MULTIPLY_ADD", shine, 6.0, 2.0)))
    veil, clear = k.new("ShaderNodeMixShader"), k.new("ShaderNodeBsdfTransparent")
    k.put(veil.inputs[0], k.math("MULTIPLY_ADD", shine, 0.94, 0.06))
    k.put(veil.inputs[1], clear.outputs[0]), k.put(veil.inputs[2], bsdf.outputs[0])
    k.put(mat.node_tree.nodes["Material Output"].inputs["Surface"], veil.outputs[0])
    mat.surface_render_method = "BLENDED"  # weich überblendet, sonst zeigt die halb durchsichtige Scheibe ein Punktraster
    return mat


MOON = moon_material()
disc = Mesh()
ball(disc, tuple(MOON_DIR * 900), 21, 0, 40)
moon_ob = place(disc.build("Mond", [MOON], (0,)))
moon_ob.visible_shadow = False

STAR = plain("Stern", (1.0, 0.93, 0.82), 1, 0, 7)
stars = Mesh()
turn_, lift = rng.uniform(0, 2 * math.pi, 750), np.arcsin(rng.uniform(0.16, 0.97, 750))
dome = np.stack([np.cos(turn_) * np.cos(lift), np.sin(turn_) * np.cos(lift), np.sin(lift)], -1) * 1000
dome = dome[(dome / 1000) @ np.array(MOON_DIR) < 0.985]  # nicht im Hof des Monds
for size in (0.5, 0.75, 1.1):
    balls(stars, dome[rng.random(len(dome)) < (0.45 if size < 1 else 0.12)], size, 0, 4)
star_ob = place(stars.build("Sterne", [STAR]))
star_ob.visible_shadow = False

world = bpy.data.worlds.new("Nacht")
scene.world = world
world.use_nodes = True
k = Nodes(world.node_tree)
look = k.new("ShaderNodeTexCoord").outputs["Generated"]
sep = k.new("ShaderNodeSeparateXYZ")
k.put(sep.inputs[0], look)
MOONLIGHT, CLOUD_EDGE, AMBIENT = k.value("Mond", 0.0), k.value("Decke", 0.2), k.value("Umgebung", 1.0)
night = k.ramp(sep.outputs["Z"], [(0.0, (0.03, 0.055, 0.12)), (1.0, (0.003, 0.007, 0.028)), (0.22, (0.011, 0.025, 0.07))])
toward = k.vmath("DOT_PRODUCT", look, tuple(MOON_DIR))
halo, court = k.math("POWER", k.remap(toward, 0.8, 1.0), 2.0), k.math("POWER", k.remap(toward, 0.95, 1.0), 3.0)
clear_sky = k.mix(k.math("MULTIPLY", court, MOONLIGHT), night, (0.2, 0.26, 0.42), "ADD")
stretched = k.new("ShaderNodeMapping")
stretched.inputs["Scale"].default_value = (1, 1, 3.4)
k.put(stretched.inputs["Vector"], look)
puffs = k.noise(stretched.outputs[0], 2.3, 6)
edge = k.math("MULTIPLY_ADD", k.math("MULTIPLY", court, MOONLIGHT), 0.16, CLOUD_EDGE)  # um den Mond reißt es zuerst auf
cover = k.remap(puffs, k.math("SUBTRACT", edge, 0.1), k.math("ADD", edge, 0.1))
billows = k.ramp(k.noise(stretched.outputs[0], 0.9, 4), [(0.35, (0.009, 0.015, 0.034)), (0.7, (0.03, 0.045, 0.085))])
clouds = k.mix(k.math("MULTIPLY", halo, k.math("MULTIPLY_ADD", MOONLIGHT, 0.4, 0.1)), billows, (0.55, 0.62, 0.82), "ADD")
seen = k.mix(cover, clear_sky, clouds)
# Die Kamera sieht den gemalten Himmel, der Schnee bekommt ein gleichmäßiges blaues Streulicht.
rays = k.new("ShaderNodeLightPath")
k.put(world.node_tree.nodes["Background"].inputs[0], k.mix(rays.outputs["Is Camera Ray"], (0.1, 0.17, 0.36), seen))
k.put(world.node_tree.nodes["Background"].inputs[1], k.blend(rays.outputs["Is Camera Ray"], AMBIENT, 1.0))

moon_data = bpy.data.lights.new("Mondlicht", "SUN")
moon_data.color, moon_data.angle, moon_data.volume_factor, moon_data.specular_factor = (0.72, 0.82, 1.0), 0.045, 0.35, 0.45
moon_light = bpy.data.objects.new("Mondlicht", moon_data)
moon_light.rotation_euler = (-MOON_DIR).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(moon_light)
sky_data = bpy.data.lights.new("Himmelslicht", "SUN")
sky_data.color, sky_data.angle = (0.42, 0.58, 1.0), 0.7
sky_light = bpy.data.objects.new("Himmelslicht", sky_data)
sky_light.rotation_euler = Vector((0.25, 0.3, -1)).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(sky_light)

# ---------------------------------------------------------------- Dunst im Tal
fog = Mesh()
corners = np.array([(x, y, z) for x in (-480, 480) for y in (-330, 560) for z in (-8, 80)], float)
fog.add(corners, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
FOG = bpy.data.materials.new("Dunst")
FOG.use_nodes = True
FOG.node_tree.nodes.clear()
k = Nodes(FOG.node_tree)
fog_out, vol = k.new("ShaderNodeOutputMaterial"), k.new("ShaderNodeVolumePrincipled")
k.put(fog_out.inputs["Volume"], vol.outputs[0])
vol.inputs["Color"].default_value = (0.7, 0.8, 1.0, 1)
vol.inputs["Anisotropy"].default_value = 0.45
pos = k.new("ShaderNodeNewGeometry").outputs["Position"]
sep = k.new("ShaderNodeSeparateXYZ")
k.put(sep.inputs[0], pos)
# Die Höhe zählt ab dem Wasserspiegel, der talaufwärts steigt
above = k.math("SUBTRACT", sep.outputs["Z"], k.math("MULTIPLY", k.math("MAXIMUM", sep.outputs["Y"], 0.0), 0.03))
layer = k.remap(above, 38, 0, 0.00025, 0.0034)
banks = k.remap(k.noise(pos, 0.03, 3), 0.38, 0.7, 0.4, 1.8)
k.put(vol.inputs["Density"], k.math("MULTIPLY", layer, banks))
fog_ob = place(fog.build("Dunst", [FOG]))
fog_ob.display_type = "WIRE"

# ---------------------------------------------------------------- Schneeflocken im Flugraum
flake = Mesh()
ball(flake, (0, 0, 0), 1, 0, 5)
FLAKE = plain("Flocke", (0.85, 0.9, 1), 1, 0, 0.5)
flakes = Mesh()
for _ in range(5200):  # nur entlang der Flugstrecke: Am Steg hört es auf zu schneien, wenn die Wolken aufreißen
    y = rng.uniform(-108, -21)
    x = float(np.interp(y, PATH[:, 1], PATH[:, 0])) + rng.normal(0, 6)
    z = float(water(y)) + rng.uniform(0.15, 9)
    flakes.add(flake.v[0] * rng.uniform(0.007, 0.02) + np.array([x, y, z]), flake.f)
flake_ob = place(flakes.build("Flocken", [FLAKE]))

# ---------------------------------------------------------------- Kamera und Ablauf
cam, cam_data = camera()
MOON_VALUES = [mat.node_tree.nodes["Mond"].outputs[0] for mat in (MOON, world, SMOKE)]
STAR_GLOW = STAR.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]

prev = None
for f in range(FILM + LOOP + 1):
    t = min(f / FLIGHT, 1)
    pos = Vector(spline(KEYS, t))
    ahead = Vector(spline(KEYS, min(t + 0.12, 1))) + Vector((-0.4, 14, 1.3))
    look = ahead.lerp(AIM_END, float(smooth(0.5, 0.96, t)))
    quat = (look - pos).to_track_quat("-Z", "Y")
    e = quat.to_euler("XYZ", prev) if prev else quat.to_euler()
    prev = e
    cam.location, cam.rotation_euler = pos, e
    cam_data.lens = LENS - 3 * (1 - float(smooth(0.3, 1, t)))
    key(cam, "location", f), key(cam, "rotation_euler", f), key(cam_data, "lens", f)

    phase = 2 * math.pi * (f - FILM) / LOOP
    lit = (f - 222) / 88  # 0 bis 1, während der Mond durch die Wolken bricht
    shine = float(smooth(0.0, 0.8, lit))
    animate_tree(f, 1.3, phase, tree_lamps)
    animate_lanterns(f, phase)
    animate_pair(pair, f, lit, phase)
    animate_walkers(f, phase, shine)
    animate_flows(f)

    # Erst verhangene Nacht mit gleichmäßigem Streulicht, dann Mondlicht von vorn mit langen Schatten
    for value, dim, bright in zip(MOON_VALUES, (0.0, 0.0, 0.08), (1.0, 1.0, 0.36)):
        value.default_value = dim + (bright - dim) * shine
        key(value, "default_value", f)
    CLOUD_EDGE.default_value = 0.2 + 0.34 * shine
    AMBIENT.default_value = 1.0 - 0.38 * shine
    STAR_GLOW.default_value = 7 * float(smooth(0.35, 1.0, lit))
    moon_data.energy = 0.008 + 2.6 * shine
    sky_data.energy = 0.42 - 0.18 * shine
    key(CLOUD_EDGE, "default_value", f), key(AMBIENT, "default_value", f), key(STAR_GLOW, "default_value", f)
    key(moon_data, "energy", f), key(sky_data, "energy", f)

    flake_ob.location.z = -0.02 * f
    flake_ob.hide_render = f > FLIGHT - 20
    key(flake_ob, "location", f), key(flake_ob, "hide_render", f)

render(fog_end=520)

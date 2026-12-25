"""Baut und rendert den Kartenfilm "Alpendorf": Flug durch ein verschneites Tal auf den Dorfplatz mit dem Weihnachtsbaum.

Aufruf und Bausteine siehe bausteine.py.
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bausteine import *  # noqa: E402,F403  bringt auch bpy, math, np und Vector mit

rng = np.random.default_rng(12)
random.seed(12)
tall = opt.format == "tall"
UP = np.array([0, 0, 1.0])

# ---------------------------------------------------------------- Kamerapfad
TREE = 1.3  # Der Baum auf dem Platz ist größer als der im Wald
END = Vector((0.0, -16.4, 1.8)) if tall else Vector((0.5, -13.5, 1.75))
AIM_END = Vector((0.0, 0.0, 5.4)) if tall else Vector((2.6, 0.0, 3.55))
LENS = 26 if tall else 27
# Zeit (0 bis 1), Position. Erst hoch über dem Tal, dann über die Dächer hinab in die Gasse und auf den Platz.
KEYS = [(0.0, (-6, -185, 46)), (0.2, (-9, -145, 38)), (0.42, (-7, -100, 24)), (0.58, (-4, -68, 10.5)), (0.7, (-1.5, -48, 4.8)),
        (0.84, (0.0, -28, 2.7)), (1.0, tuple(END))]
FLIGHT = 262
PATH = np.array([spline(KEYS, t) for t in np.linspace(0, 1, 400)])


def road_x(y):
    """Die Straße ins Dorf liegt unter der Flugbahn."""
    return np.interp(y, PATH[:, 1], PATH[:, 0])


def dist_poly(x, y, pts):
    x, y = np.asarray(x, float), np.asarray(y, float)
    best = np.full(np.broadcast(x, y).shape, 1e9)
    for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
        dx, dy = bx - ax, by - ay
        u = np.clip(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy), 0, 1)
        best = np.minimum(best, np.hypot(x - ax - u * dx, y - ay - u * dy))
    return best


# Geräumte Wege über den Platz: links zur Bäckerei, rechts zum Gasthaus
FORKS = [[(0.4, -15), (-2.6, -9.5), (-5.6, -4.5), (-7.6, 1.5), (-7.4, 5.6)], [(0.4, -15), (3.6, -10), (7.2, -5.5), (9.6, 0.5), (10.6, 5.2)]]


def way(x, y):
    """1 auf geräumtem Pflaster, 0 im Schnee."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    half = 1.5 + 1.0 * smooth(-58, -48, y) * smooth(-12, -18, y)  # in der Gasse breiter
    road = smooth(half + 0.7, half - 0.2, np.abs(x - road_x(y))) * smooth(-12.5, -15, y) * smooth(-235, -225, y)
    forks = [smooth(1.7, 0.9, dist_poly(x, y, pts)) for pts in FORKS]
    return np.maximum(road, np.maximum(*forks))


# ---------------------------------------------------------------- Gelände
def ground(x, y):
    """Höhe des Schnees: flacher Talboden mit dem Dorf, Hänge links und rechts, hinten Berge mit einem Sattel."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    side = np.abs(x + 10 * np.sin(y * 0.012))
    slopes = 120 * smooth(62, 420, side) ** 1.35
    back = 185 * smooth(110, 520, y) ** 1.3 * (0.4 + 0.6 * smooth(10, 170, np.abs(x + 30)))
    crag = (0.55 * (1 - np.abs(np.sin(x * 0.019 + y * 0.011 + 1))) + 0.3 * (1 - np.abs(np.sin(x * 0.043 - y * 0.029 + 2)))
            + 0.15 * (1 - np.abs(np.sin(x * 0.097 + y * 0.071))))
    mountains = (slopes + back) * (0.7 + 0.6 * crag)
    hill = 11 * smooth(13, 75, y) * smooth(95, 30, np.abs(x))
    waves = 1.3 * np.sin(x * 0.07 + 1) * np.sin(y * 0.05) + 0.45 * np.sin(x * 0.21) * np.cos(y * 0.17)
    near_road = 1 - (1 - smooth(3, 16, np.abs(x - road_x(y)))) * smooth(5, -10, y)
    calm = smooth(15, 55, np.hypot(x, y + 4)) * near_road
    small = 0.05 * np.sin(x * 1.7 + 0.4 * y) * np.sin(y * 1.3 + 1) + 0.02 * np.sin(x * 4.1) * np.sin(y * 3.7)
    cleared = way(x, y)
    return mountains + hill + waves * calm + small * (1 - cleared) - 0.07 * cleared


def ground_material():
    """Schnee, an steilen Hängen Fels, auf den Wegen (Attribut "weg") schaut Kopfsteinpflaster heraus."""
    mat, n, l, bsdf = material("Boden")
    coord, geo = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeNewGeometry")

    def math_node(op, a, b=None, c=None):
        node = n.new("ShaderNodeMath")
        node.operation = op
        for socket, value in zip(node.inputs, (a, b, c)):
            if value is None:
                continue
            if isinstance(value, (int, float)):
                socket.default_value = value
            else:
                l.new(value, socket)
        return node.outputs[0]

    def ramp(fac, lo, hi, c0, c1):
        node = n.new("ShaderNodeValToRGB")
        node.color_ramp.elements[0].position, node.color_ramp.elements[1].position = lo, hi
        node.color_ramp.elements[0].color, node.color_ramp.elements[1].color = (*c0, 1), (*c1, 1)
        l.new(fac, node.inputs[0])
        return node.outputs[0]

    def mix(fac, a, b):
        node = n.new("ShaderNodeMix")
        node.data_type = "RGBA"
        l.new(fac, node.inputs[0])
        for socket, value in ((node.inputs[6], a), (node.inputs[7], b)):
            if isinstance(value, tuple):
                socket.default_value = (*value, 1)
            else:
                l.new(value, socket)
        return node.outputs[2]

    def noise_tex(scale, detail):
        node = n.new("ShaderNodeTexNoise")
        node.inputs["Scale"].default_value, node.inputs["Detail"].default_value = scale, detail
        l.new(coord.outputs["Object"], node.inputs["Vector"])
        return node.outputs["Fac"]

    def remap(value, lo, hi):
        node = n.new("ShaderNodeMapRange")
        node.interpolation_type = "SMOOTHSTEP"
        node.inputs["From Min"].default_value, node.inputs["From Max"].default_value = lo, hi
        l.new(value, node.inputs[0])
        return node.outputs[0]

    fine, coarse, patches = noise_tex(3, 6), noise_tex(0.11, 8), noise_tex(1.1, 3)
    snow = ramp(fine, 0.35, 0.68, (0.74, 0.82, 0.94), (0.84, 0.89, 0.97))
    rock = ramp(coarse, 0.3, 0.7, (0.035, 0.04, 0.055), (0.17, 0.17, 0.2))
    sep = n.new("ShaderNodeSeparateXYZ")
    l.new(geo.outputs["Normal"], sep.inputs[0])
    steep = remap(math_node("MULTIPLY_ADD", coarse, 0.3, sep.outputs["Z"]), 0.86, 0.7)
    land = mix(steep, snow, rock)

    cells = n.new("ShaderNodeTexVoronoi")
    cells.inputs["Scale"].default_value = 4.6
    l.new(coord.outputs["Object"], cells.inputs["Vector"])
    stone = mix(math_node("MULTIPLY", cells.outputs["Color"], 1.0), (0.1, 0.09, 0.085), (0.3, 0.27, 0.24))
    joint = remap(cells.outputs["Distance"], 0.43, 0.58)
    path, paved = n.new("ShaderNodeAttribute"), n.new("ShaderNodeAttribute")
    path.attribute_name, paved.attribute_name = "weg", "pflaster"
    land = mix(math_node("MULTIPLY", path.outputs["Fac"], 0.5), land, (0.5, 0.57, 0.7))
    shown = remap(math_node("MULTIPLY_ADD", patches, 1.1, math_node("MULTIPLY_ADD", paved.outputs["Fac"], 1.25, -0.9)), 0.42, 0.62)
    bare = math_node("MULTIPLY", shown, math_node("SUBTRACT", 1.0, joint))
    l.new(mix(bare, land, stone), bsdf.inputs["Base Color"])
    l.new(math_node("MULTIPLY_ADD", bare, -0.42, 0.85), bsdf.inputs["Roughness"])

    height = math_node("ADD", math_node("MULTIPLY", fine, 0.25), math_node("MULTIPLY", shown, math_node("MULTIPLY_ADD", cells.outputs["Distance"], -1.6, 0.9)))
    bump = n.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.9, 0.06
    l.new(height, bump.inputs["Height"])
    l.new(bump.outputs[0], bsdf.inputs["Normal"])
    return mat


gx = np.concatenate([np.linspace(-480, -62, 70), np.linspace(-60, 60, 241), np.linspace(62, 480, 70)])
gy = np.concatenate([np.linspace(-330, -212, 20), np.linspace(-210, -72, 139), np.linspace(-71.5, 34, 212), np.linspace(35, 120, 86), np.linspace(124, 560, 60)])
X, Y = np.meshgrid(gx, gy)
terrain = Mesh()
idx = np.arange(X.size).reshape(X.shape)
terrain.add(np.stack([X, Y, ground(X, Y)], -1), np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4))
terrain_mesh = terrain.build("Boden", [ground_material()], (0,))
terrain_mesh.attributes.new("weg", "FLOAT", "POINT").data.foreach_set("value", way(X, Y).ravel())
terrain_mesh.attributes.new("pflaster", "FLOAT", "POINT").data.foreach_set("value", (way(X, Y) * smooth(-90, -62, Y)).ravel())
place(terrain_mesh)


# ---------------------------------------------------------------- Chalets
def planked(mat, per_meter, strength=0.6):
    """Waagerechte Bretterfugen als Relief."""
    n, l = mat.node_tree.nodes, mat.node_tree.links
    bsdf = n["Principled BSDF"]
    coord, sep = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ")
    l.new(coord.outputs["Object"], sep.inputs[0])
    rows = n.new("ShaderNodeMath")
    rows.operation = "MULTIPLY"
    rows.inputs[1].default_value = per_meter
    l.new(sep.outputs["Z"], rows.inputs[0])
    part = n.new("ShaderNodeMath")
    part.operation = "FRACT"
    l.new(rows.outputs[0], part.inputs[0])
    groove = n.new("ShaderNodeMapRange")
    groove.interpolation_type = "SMOOTHSTEP"
    groove.inputs["From Max"].default_value = 0.14
    l.new(part.outputs[0], groove.inputs[0])
    bump = n.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = strength, 0.03
    l.new(groove.outputs[0], bump.inputs["Height"])
    before = bsdf.inputs["Normal"].links
    if before:
        l.new(before[0].from_socket, bump.inputs["Normal"])
    l.new(bump.outputs[0], bsdf.inputs["Normal"])
    return mat


def timber(name, dark, light):
    return planked(snowy(name, dark, light, 1.0, 1.3, 2.2, bump=0.5, stretch=(0.5, 0.5, 6)), 5.5)


def plaster(name, color):
    dark = tuple(c * 0.82 for c in color)
    return snowy(name, dark, color, 1.0, 1.3, 1.4, bump=0.12)


def window_glow():
    """Warm leuchtende Scheibe, von Fenster zu Fenster etwas anders."""
    mat, n, l, bsdf = material("Fenster")
    coord, tex = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value = 0.8, 2
    l.new(coord.outputs["Object"], tex.inputs["Vector"])
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.32, 0.7
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (1.0, 0.47, 0.09, 1), (1.0, 0.72, 0.27, 1)
    l.new(tex.outputs["Fac"], ramp.inputs[0])
    l.new(ramp.outputs[0], bsdf.inputs["Emission Color"])
    bsdf.inputs["Base Color"].default_value = (0.3, 0.12, 0.03, 1)
    bsdf.inputs["Emission Strength"].default_value = 1.35
    return mat


TIMBERS = [timber("Holz dunkel", (0.03, 0.016, 0.01), (0.12, 0.06, 0.032)), timber("Holz warm", (0.07, 0.032, 0.014), (0.21, 0.105, 0.048)),
           timber("Holz grau", (0.05, 0.042, 0.038), (0.15, 0.125, 0.105))]
PLASTERS = [plaster("Putz creme", (0.62, 0.56, 0.45)), plaster("Putz weiss", (0.66, 0.65, 0.62)), plaster("Putz rosa", (0.6, 0.43, 0.38)),
            plaster("Putz salbei", (0.44, 0.5, 0.4)), plaster("Putz ocker", (0.62, 0.47, 0.25))]
SHUTTERS = [plain("Laden gruen", (0.03, 0.13, 0.06), 0.6), plain("Laden rot", (0.3, 0.025, 0.03), 0.6), plain("Laden blau", (0.05, 0.11, 0.24), 0.6),
            plain("Laden braun", (0.1, 0.045, 0.02), 0.6)]
ROOFWOOD = snowy("Dachholz", (0.02, 0.011, 0.008), (0.085, 0.042, 0.024), 1.0, 1.3, 2.2, bump=0.5, stretch=(0.5, 0.5, 6))
STONE = snowy("Stein", (0.08, 0.08, 0.09), (0.27, 0.26, 0.25), 1.0, 1.3, 4.5, bump=1.0)
TRIM = snowy("Fensterholz", (0.5, 0.46, 0.38), (0.66, 0.62, 0.52), 1.0, 1.3, 2, bump=0.1)
DOOR = timber("Tür", (0.05, 0.02, 0.01), (0.16, 0.07, 0.03))
PANE = window_glow()
CURTAIN = plain("Vorhang", (0.75, 0.27, 0.05), 0.9, 0, 0.55)
DARK_PANE = plain("Fenster dunkel", (0.015, 0.025, 0.05), 0.12)
BULB = plain("Lichterkette", (1.0, 0.6, 0.24), 1, 0, 32)
GREEN = snowy("Tannengrün", (0.012, 0.05, 0.028), (0.045, 0.14, 0.06), 1.15, 1.7, 9)
BOW = plain("Schleife", (0.55, 0.015, 0.03), 0.55, sheen=0.4)
ICE = plain("Eiszapfen", (0.72, 0.84, 0.96), 0.12)
CLOCK = plain("Zifferblatt", (1.0, 0.86, 0.62), 0.6, 0, 2.2)
M = dict(wall=0, timber=1, roof=2, snow=3, pane=4, trim=5, shutter=6, bulb=7, green=8, bow=9, stone=10, ice=11, curtain=12, dark=13, iron=14,
         door=15, glow=16, clock=17)
SMOOTH = (M["snow"], M["bulb"], M["green"], M["bow"])
CUBE = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]


def house_materials(wall, wood, shutter):
    return [PLASTERS[wall], TIMBERS[wood], ROOFWOOD, SNOW, PANE, TRIM, SHUTTERS[shutter], BULB, GREEN, BOW, STONE, ICE, CURTAIN, DARK_PANE, IRON,
            DOOR, GLASS, CLOCK]


class Wall:
    """Koordinaten einer Wand: u quer, v nach oben, n nach außen."""

    def __init__(self, org, right, face=0.0):
        self.org, self.right, self.face = np.asarray(org, float), np.asarray(right, float), face
        self.normal = np.cross(self.right, UP)

    def at(self, u, v, n=0.0):
        return self.org + self.right * u + UP * v + self.normal * (n + self.face)

    def slab(self, out, u, v, n, mat):
        out.add([self.at(a, b, c) for a in u for b in v for c in n], CUBE, mat)

    def raised(self, face):
        return Wall(self.org, self.right, face)


def box(out, x, y, z, mat):
    Wall((0, 0, 0), (1, 0, 0)).slab(out, x, z, (-y[1], -y[0]), mat)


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


def window(out, wall, u, v, ww, wh, lit=True, shutters=True, greens=False, curtains=True):
    """Fenster mit Rahmen, Sprossen, Sims und Vorhängen."""
    l, r, b, t = u - ww / 2, u + ww / 2, v - wh / 2, v + wh / 2
    wall.slab(out, (l, r), (b, t), (0.0, 0.02), M["pane"] if lit else M["dark"])
    for u0, u1, v0, v1 in ((l - 0.08, l, b - 0.08, t + 0.08), (r, r + 0.08, b - 0.08, t + 0.08), (l, r, t, t + 0.08), (l, r, b - 0.08, b)):
        wall.slab(out, (u0, u1), (v0, v1), (0.0, 0.08), M["trim"])
    wall.slab(out, (u - 0.022, u + 0.022), (b, t), (0.02, 0.055), M["trim"])
    wall.slab(out, (l, r), (b + wh * 0.62 - 0.02, b + wh * 0.62 + 0.02), (0.02, 0.055), M["trim"])
    wall.slab(out, (l - 0.14, r + 0.14), (b - 0.14, b - 0.08), (0.0, 0.2), M["trim"])
    if lit and curtains:
        fold = ww * 0.4
        out.add([wall.at(l, t, 0.035), wall.at(l, b + 0.12, 0.035), wall.at(l + fold, t, 0.035)], [[0, 1, 2]], M["curtain"])
        out.add([wall.at(r, t, 0.035), wall.at(r - fold, t, 0.035), wall.at(r, b + 0.12, 0.035)], [[0, 1, 2]], M["curtain"])
    if shutters:
        for side in (-1, 1):
            mid = u + side * (ww / 2 + 0.1 + ww * 0.24)
            wall.slab(out, (mid - ww * 0.24, mid + ww * 0.24), (b - 0.04, t + 0.04), (0.0, 0.045), M["shutter"])
            for vv in (b + 0.18, t - 0.18):
                wall.slab(out, (mid - ww * 0.24, mid + ww * 0.24), (vv - 0.035, vv + 0.035), (0.045, 0.065), M["shutter"])
    if greens:
        wall.slab(out, (l - 0.05, r + 0.05), (b - 0.36, b - 0.14), (0.0, 0.24), M["timber"])
        spots = np.array([wall.at(l + ww * k / 5, b - 0.1 + 0.04 * math.sin(k * 2.1), 0.13 + 0.03 * math.cos(k * 1.7)) for k in range(6)])
        balls(out, spots, 0.13, M["green"], 8)
        balls(out, [wall.at(u, b - 0.12, 0.27), wall.at(u - 0.07, b - 0.2, 0.27), wall.at(u + 0.07, b - 0.2, 0.27)], 0.055, M["bow"], 6)


def swag(out, points, bulbs=True, bows=True):
    """Tannengirlande, die zwischen den Punkten durchhängt, mit Lichtern und Schleifen."""
    for p, q in zip(points[:-1], points[1:]):
        k = np.linspace(0, 1, 9)[:, None]
        path = p + (q - p) * k - UP * 0.16 * np.sin(math.pi * k)
        tube(out, path, [0.06] * 9, 6, M["green"], ridges=0.35, seed=float(p[0] + p[1]))
        if bulbs:
            balls(out, path[1:-1] + np.array([0, 0, 0.07]), 0.028, M["bulb"], 6)
    if bows:
        balls(out, np.concatenate([np.array(points) + s * UP for s in (0.0, -0.11)]), 0.07, M["bow"], 6)


def chalet(seed, w, d, floors=2, ridge="y", pitch=24.0, colors=(0, 0, 0), balcony=True, shop=False):
    """Chalet mit der Vorderseite bei -y: unten Putz, oben Holz, weites Dach mit Schnee und Lichterkette.

    Liefert das Netz und die Stellen für Lichter als (Ort, Stärke, Reichweite).
    """
    r = np.random.default_rng(seed)
    out, lights = Mesh(), []
    h1, h2 = 2.9, 2.6
    top = h1 + (floors - 1) * h2 + 0.45
    walls = {"front": (Wall((0, -d / 2, 0), (1, 0, 0)), w), "right": (Wall((w / 2, 0, 0), (0, 1, 0)), d),
             "back": (Wall((0, d / 2, 0), (-1, 0, 0)), w), "left": (Wall((-w / 2, 0, 0), (0, -1, 0)), d)}
    for wall, width in walls.values():
        wall.slab(out, (-width / 2, width / 2), (-2.5, h1), (-0.3, 0.0), M["wall"])
        wall.slab(out, (-width / 2 - 0.04, width / 2 + 0.04), (-2.5, 0.5), (-0.3, 0.05), M["stone"])
        wall.slab(out, (-width / 2 - 0.07, width / 2 + 0.07), (h1, top), (-0.3, 0.07), M["timber"])
        wall.slab(out, (-width / 2 - 0.11, width / 2 + 0.11), (h1 - 0.1, h1 + 0.1), (-0.3, 0.12), M["roof"])
    box(out, (-w / 2 + 0.2, w / 2 - 0.2), (-d / 2 + 0.2, d / 2 - 0.2), (top - 0.1, top), M["roof"])

    # Dach: s läuft vom First (0) zur Traufe (1), t entlang des Firsts von -1 bis 1
    across, along = (np.array([1.0, 0, 0]), np.array([0, 1.0, 0])) if ridge == "y" else (np.array([0, 1.0, 0]), np.array([-1.0, 0, 0]))
    span, length = (w / 2, d / 2) if ridge == "y" else (d / 2, w / 2)
    tan = math.tan(math.radians(pitch))
    eave, verge = 1.15, 1.3

    def roof(side, s, t):
        reach = (span + eave) * np.asarray(s, float)[..., None]
        return across * side * reach + along * np.asarray(t, float)[..., None] * (length + verge) + UP * (top + 0.18 + span * tan - reach * tan)

    for side in (-1, 1):
        S, T = np.meshgrid([0.0, 1.0], [-1.0, 1.0], indexing="ij")
        deck = roof(side, S, T)
        shell(out, deck, deck - UP * 0.18, M["roof"])
        # Schneedecke, an den Rändern rund und an der Traufe etwas überhängend
        S, T = np.meshgrid(np.linspace(0, 1.05, 10), np.linspace(-1.02, 1.02, 17), indexing="ij")
        rounded = np.sqrt(np.clip((1.05 - S) / 0.17, 0, 1)) * np.sqrt(np.clip((1.02 - np.abs(T)) / 0.07, 0, 1))
        drift = 0.36 + 0.1 * np.sin(T * 5 + seed) * np.cos(S * 4 + seed * 0.7) + r.normal(0, 0.022, S.shape) * smooth(0, 0.2, S)
        lean = smooth(0, 0.3, S)[..., None]
        normal = across * side * math.sin(math.radians(pitch)) + UP * math.cos(math.radians(pitch))
        base = roof(side, S, T)
        cover = base + (UP * (1 - lean) + normal * lean) * (drift * rounded)[..., None] - UP * (0.9 * np.clip(S - 1, 0, 1))[..., None]
        shell(out, cover, base, M["snow"])
        # Lichterkette und Eiszapfen an der Traufe, Lichterkette auch an den Giebelkanten
        count = int((length + verge) * 2 / 0.27)
        balls(out, roof(side, np.full(count, 1.0), np.linspace(-1, 1, count)) - UP * 0.27, 0.036, M["bulb"], 6)
        for end in (-1, 1):
            count = int((span + eave) / 0.27)
            balls(out, roof(side, np.linspace(0.02, 0.98, count), np.full(count, end)) - UP * 0.27 + along * end * 0.02, 0.036, M["bulb"], 6)
        for t in np.arange(-0.97, 0.97, 0.36 / (length + verge)):
            if r.random() < 0.6:
                tip = roof(side, 1.02, t + r.uniform(-0.01, 0.01))[0] - UP * 0.2
                tube(out, [tip, tip - UP * r.uniform(0.15, 0.55)], [0.03, 0.003], 5, M["ice"])

    # Giebeldreiecke
    for name in (("front", "back") if ridge == "y" else ("left", "right")):
        wall, width = walls[name]
        half = width / 2 + 0.07
        out.add([wall.at(-half, top, 0.07), wall.at(half, top, 0.07), wall.at(0, top + half * tan, 0.07)], [[0, 1, 2]], M["timber"])
        if half * tan > 1.9:
            window(out, wall.raised(0.07), 0, top + 0.75, 0.7, 0.8, lit=r.random() < 0.6, shutters=False)
        # Pfettenköpfe unter dem Dachüberstand
        for u in (-half + 0.15, 0.0, half - 0.15):
            v = top + (half - abs(u)) * tan - 0.14
            wall.slab(out, (u - 0.09, u + 0.09), (v - 0.2, v), (0.0, 1.05), M["roof"])

    # Schornstein
    cx, cy = across * span * 0.42 + along * length * 0.35, None
    px, py = float(cx[0]), float(cx[1])
    box(out, (px - 0.36, px + 0.36), (py - 0.36, py + 0.36), (top, top + 0.18 + span * tan + 0.75), M["stone"])
    box(out, (px - 0.46, px + 0.46), (py - 0.46, py + 0.46), (top + 0.18 + span * tan + 0.75, top + 0.18 + span * tan + 0.86), M["stone"])

    # Fenster, Tür und Balkon
    for name, (wall, width) in walls.items():
        front = name == "front"
        count = max(2, round(width / (2.5 if front else 3.1))) if name != "back" else max(1, round(width / 3.6))
        door_at = count // 2 if front else -1
        us = [-width / 2 + width * (k + 0.5) / count for k in range(count)]
        for k, u in enumerate(us):
            if k == door_at:
                continue
            if front and shop:
                continue
            window(out, wall, u, 1.6, 1.0, 1.25, lit=r.random() < 0.82, greens=front or r.random() < 0.3)
        for level in range(1, floors):
            base = h1 + (level - 1) * h2
            upper = wall.raised(0.07)
            has_balcony = balcony and front
            for u in us:
                window(out, upper, u, base + 1.42, 0.95, 1.2, lit=r.random() < 0.78, shutters=not has_balcony, greens=not has_balcony and r.random() < 0.35)
            if has_balcony:
                u0, u1, v = -width / 2 + 0.25, width / 2 - 0.25, base + 0.22
                upper.slab(out, (u0, u1), (v - 0.14, v), (0.0, 1.05), M["roof"])
                posts = np.linspace(u0 + 0.06, u1 - 0.06, max(3, round(width / 2.4) + 1))
                for u in posts:
                    upper.slab(out, (u - 0.055, u + 0.055), (v, v + 1.0), (0.94, 1.05), M["roof"])
                    upper.slab(out, (u - 0.07, u + 0.07), (v - 0.5, v - 0.14), (0.0, 0.14), M["roof"])
                    out.add([upper.at(u - 0.05, v - 0.5, 0.14), upper.at(u + 0.05, v - 0.5, 0.14), upper.at(u + 0.05, v - 0.14, 0.8), upper.at(u - 0.05, v - 0.14, 0.8)], [[0, 1, 2, 3]], M["roof"])
                upper.slab(out, (u0, u1), (v + 0.93, v + 1.01), (0.9, 1.09), M["roof"])
                for u in np.arange(u0 + 0.16, u1 - 0.1, 0.21):
                    upper.slab(out, (u - 0.075, u + 0.075), (v + 0.07, v + 0.9), (0.97, 1.0), M["timber"])
                for u in (u0, u1 - 0.04):
                    upper.slab(out, (u, u + 0.04), (v + 0.07, v + 0.95), (0.0, 0.95), M["timber"])
                swag(out, [upper.at(u, v + 1.0, 1.13) for u in posts])
        if front:
            u = us[door_at]
            wall.slab(out, (u - 0.5, u + 0.5), (0.0, 2.05), (-0.02, 0.03), M["door"])
            for u0, u1, v0, v1 in ((u - 0.62, u - 0.5, 0, 2.17), (u + 0.5, u + 0.62, 0, 2.17), (u - 0.5, u + 0.5, 2.05, 2.17)):
                wall.slab(out, (u0, u1), (v0, v1), (0.0, 0.09), M["trim"])
            wall.slab(out, (u - 0.95, u + 0.95), (-0.4, 0.1), (0.0, 0.8), M["stone"])
            wall.slab(out, (u - 0.95, u + 0.95), (2.4, 2.5), (0.0, 0.85), M["roof"])
            ring = np.array([wall.at(u + 0.25 * math.cos(a), 1.45 + 0.25 * math.sin(a), 0.1) for a in np.linspace(0, 2 * math.pi, 15)[:-1]])
            balls(out, ring, 0.075, M["green"], 8)
            balls(out, [wall.at(u, 1.2, 0.17), wall.at(u - 0.08, 1.13, 0.17), wall.at(u + 0.08, 1.13, 0.17)], 0.055, M["bow"], 6)
            balls(out, ring[1::3] + wall.normal * 0.07, 0.022, M["bulb"], 6)
            # Wandlaterne neben der Tür
            wall.slab(out, (u + 0.86, u + 0.9), (2.0, 2.04), (0.0, 0.3), M["iron"])
            wall.slab(out, (u + 0.8, u + 0.96), (1.7, 1.98), (0.2, 0.36), M["glow"])
            wall.slab(out, (u + 0.77, u + 0.99), (1.98, 2.03), (0.17, 0.39), M["iron"])
            lights.append((wall.at(u + 0.88, 1.85, 0.5), 30, 9))
            if shop:
                for side in (-1, 1):
                    mid = u + side * (width / 4 + 0.55)
                    half = width / 4 - 1.0
                    window(out, wall, mid, 1.55, half * 2, 1.7, shutters=False, curtains=False)
                    for v in (0.86, 1.5, 2.05):  # Auslage: Brote und Kuchen als dunkle Umrisse vor dem Licht
                        wall.slab(out, (mid - half, mid + half), (v - 0.03, v), (0.02, 0.07), M["door"])
                        for uu in np.arange(mid - half + 0.2, mid + half - 0.1, 0.34):
                            ball(out, wall.at(uu + r.uniform(-0.04, 0.04), v + 0.1, 0.06), (0.13 * r.uniform(0.8, 1.2), 0.05, r.uniform(0.07, 0.13)), M["door"], 8)
                    wall.slab(out, (mid - half - 0.2, mid + half + 0.2), (2.62, 2.7), (0.0, 0.9), M["bow"])
                    lights.append((wall.at(mid, 1.3, 1.1), 55, 9))
        lights.append((wall.at(0, 1.3, 1.0), 26 if not front else 34, 8))
        lights.append((wall.at(0, top - 0.6, 1.0 if not front else 1.6), 14, 7))
    return out, lights


def church():
    """Kleine Dorfkirche: Schiff mit Steildach, davor der Turm mit Uhr und spitzem Helm."""
    out, lights = Mesh(), []
    box(out, (-3.6, 3.6), (-6, 8), (-3, 6.2), M["wall"])
    tan = math.tan(math.radians(50))
    for side in (-1, 1):
        S, T = np.meshgrid([0.0, 1.0], [-1.0, 1.0], indexing="ij")
        deck = np.stack([side * 4.1 * S, 7.4 * T + 1, 6.1 + 4.1 * tan * (1 - S)], -1)
        shell(out, deck, deck - UP * 0.2, M["roof"])
        S, T = np.meshgrid(np.linspace(0, 1.03, 8), np.linspace(-1.01, 1.01, 9), indexing="ij")
        base = np.stack([side * 4.1 * S, 7.4 * T + 1, 6.1 + 4.1 * tan * (1 - S)], -1)
        rounded = np.sqrt(np.clip((1.03 - S) / 0.15, 0, 1)) * np.sqrt(np.clip((1.01 - np.abs(T)) / 0.06, 0, 1))
        shell(out, base + (np.array([side * 0.77, 0, 0.64]) * (0.24 * rounded)[..., None]), base, M["snow"])
        wall = Wall((side * 3.6, 1, 0), (0, side, 0))
        for u in (-4.6, -1.5, 1.6, 4.7):
            wall.slab(out, (u - 0.45, u + 0.45), (1.6, 4.4), (0.0, 0.03), M["pane"])
            ball(out, wall.at(u, 4.4, 0.0), (0.45 if side else 0, 0.45, 0.45), M["pane"], 10)
            wall.slab(out, (u - 0.02, u + 0.02), (1.6, 4.85), (0.03, 0.06), M["trim"])
        lights.append((wall.at(0, 2.5, 1.4), 40, 9))
    box(out, (-2.0, 2.0), (-9.8, -5.8), (-3, 15), M["wall"])
    box(out, (-2.2, 2.2), (-10, -5.6), (15, 15.3), M["stone"])
    for z, wide in ((0.0, 2.9), (13.9, 2.8)):
        box(out, (-wide / 2 - 0.0, wide / 2), (-10.0, -5.6), (z + 14.9 if z else 8.1, z + 15.05 if z else 8.3), M["stone"]) if not z else None
    apex = np.array([0, -7.8, 25.5])
    corners = [np.array([sx * 2.3, -7.8 + sy * 2.3, 15.3]) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for a, b in zip(corners, corners[1:] + corners[:1]):
        out.add([a, b, apex], [[0, 1, 2]], M["roof"])
    ball(out, apex + UP * 0.2, 0.28, M["glow"], 10)
    tube(out, [apex, apex + UP * 1.5], [0.04, 0.04], 5, M["iron"])
    tube(out, [apex + UP * 1.1 - np.array([0.4, 0, 0]), apex + UP * 1.1 + np.array([0.4, 0, 0])], [0.04, 0.04], 5, M["iron"])
    for org, right in (((0, -9.8, 0), (1, 0, 0)), ((2.0, -7.8, 0), (0, 1, 0)), ((0, -5.8, 0), (-1, 0, 0)), ((-2.0, -7.8, 0), (0, -1, 0))):
        wall = Wall(org, right)
        ball(out, wall.at(0, 12.6, 0.0), tuple(abs(c) * 0.05 + (1 - abs(c)) * 1.05 for c in wall.normal), M["clock"], 20)
        for angle, long in ((math.radians(-55), 0.9), (math.radians(175), 0.58)):  # zehn nach sechs
            tip = wall.at(math.sin(angle) * long, 12.6 + math.cos(angle) * long, 0.09)
            tube(out, [wall.at(0, 12.6, 0.09), tip], [0.05, 0.03], 4, M["iron"])
        for u in (-0.6, 0.6):
            wall.slab(out, (u - 0.32, u + 0.32), (9.0, 10.6), (0.0, 0.03), M["curtain"])
            wall.slab(out, (u - 0.38, u + 0.38), (8.9, 9.0), (0.0, 0.12), M["stone"])
        wall.slab(out, (-0.5, 0.5), (3.2, 4.6), (0.0, 0.03), M["pane"])
    Wall((0, -9.8, 0), (1, 0, 0)).slab(out, (-0.8, 0.8), (0, 2.6), (0.0, 0.05), M["door"])
    lights.append((np.array([0, -11.5, 2.2]), 60, 12))
    lights.append((np.array([0, -11.2, 11.0]), 55, 12))
    return out, lights


# Varianten, die mehrfach im Tal stehen
VARIANTS = [
    chalet(1, 9.0, 10.0, 2, "y", 24, (0, 0, 0)), chalet(2, 10.0, 8.5, 2, "x", 23, (1, 1, 1)), chalet(3, 8.5, 9.5, 2, "y", 26, (2, 0, 2)),
    chalet(4, 11.0, 8.0, 3, "x", 22, (3, 1, 3)), chalet(5, 8.0, 8.0, 2, "y", 25, (4, 2, 0), balcony=False), chalet(6, 9.5, 9.0, 2, "y", 23, (1, 2, 1)),
]
VARIANTS = [(out.build(f"Chalet {i}", house_materials(*colors), SMOOTH), lights) for i, ((out, lights), colors) in
            enumerate(zip(VARIANTS, [(0, 0, 0), (1, 1, 1), (2, 0, 2), (3, 1, 3), (4, 2, 0), (1, 2, 1)]))]
houses = []  # (x, y, Radius) für Abstände


def put(variant, x, y, turn, lit=1.0, radius=8.0):
    """Stellt ein Haus hin. turn ist die Richtung, in die die Vorderseite schaut (0 = zur Kamera am Ende, also nach -y)."""
    mesh, lights = variant
    z = float(ground(x, y))
    place(mesh, (x, y, z), (0, 0, turn))
    rot = np.array(Matrix.Rotation(turn, 3, "Z"))
    for p, energy, reach in lights:
        if lit:
            light = lamp(tuple(rot @ p + np.array([x, y, z])), energy * lit, radius=0.5, reach=reach)
            light.data.use_shadow = False
    houses.append((x, y, radius))


def build(seed, w, d, floors, ridge, pitch, colors, **more):
    out, lights = chalet(seed, w, d, floors, ridge, pitch, colors, **more)
    return out.build(f"Haus {seed}", house_materials(*colors), SMOOTH), lights


# Rund um den Platz
put(build(11, 9.0, 10.0, 2, "y", 24, (0, 1, 1), shop=True), -11.5, 9.0, math.radians(59))            # Bäckerei links
put(build(12, 14.0, 9.0, 3, "x", 22, (1, 0, 0)), 15.0, 8.0, math.radians(-68), radius=10)             # Gasthaus rechts
put(build(13, 9.0, 10.0, 2, "y", 25, (2, 0, 2)), -7.0, 23.5, math.radians(10))                        # hinter dem Baum links
put(build(14, 9.5, 9.0, 2, "y", 23, (3, 2, 3)), 8.0, 23.0, math.radians(-12))                         # hinter dem Baum rechts
# Gasse
put(build(15, 10.0, 8.0, 2, "x", 23, (4, 0, 0)), -9.3, -25.0, math.radians(90))
put(build(16, 10.0, 8.0, 2, "y", 24, (1, 1, 1)), 9.3, -27.0, math.radians(-90))
put(build(17, 10.5, 8.0, 3, "x", 22, (0, 2, 2)), -9.6, -40.5, math.radians(90))
put(build(18, 9.5, 8.5, 2, "y", 25, (2, 0, 3)), 9.5, -43.0, math.radians(-90))
# Kirche am Hang
church_mesh, church_lights = church()
church_at = (17.0, 50.0)
put((church_mesh.build("Kirche", house_materials(1, 0, 0), SMOOTH), church_lights), *church_at, math.radians(-14), radius=11)
# Das übrige Dorf: am Hang, seitlich des Platzes und am Ortsrand
for x, y, turn, v in ((-21, 42, 15, 0), (1, 44, -5, 2), (-36, 30, 35, 5), (33, 36, -30, 1), (-12, 62, 8, 4), (36, 58, -20, 3), (-27, 12, 70, 2),
                      (-26, -9, 95, 5), (30, -8, -85, 0), (33, 17, -60, 4), (-24, -31, 80, 3), (25, -30, -95, 2), (-23, -52, 70, 0),
                      (22, -58, -80, 5), (-18, -74, 60, 1), (17, -80, -70, 4), (-34, -70, 30, 2), (38, -52, -40, 3), (52, 6, -75, 0), (-48, 2, 80, 1)):
    put(VARIANTS[v], x, y, math.radians(turn), lit=0.8)
# Einzelne Höfe im Tal und an den Hängen
for _ in range(400):
    x, y = rng.uniform(-130, 130), rng.uniform(-215, 150)
    z = float(ground(x, y))
    if z > 45 or abs(x - road_x(y)) < 22 or any(math.hypot(x - a, y - b) < 26 for a, b, _ in houses):
        continue
    put(random.choice(VARIANTS), x, y, rng.uniform(-3.14, 3.14), lit=0.6 if len(houses) % 2 else 0)
    if len(houses) > 46:
        break
print("Häuser:", len(houses))

# ---------------------------------------------------------------- Laternen, Lichterketten, Straße
POST = Mesh()
tube(POST, [(0, 0, -0.3), (0, 0, 0.5), (0, 0, 0.6), (0, 0, 2.75)], [0.1, 0.085, 0.05, 0.04], 8)
for z in (0.55, 2.7):
    ball(POST, (0, 0, z), (0.075, 0.075, 0.04), 0, 8)
POST = POST.build("Laternenpfahl", [snowy("Gusseisen", (0.02, 0.02, 0.022), (0.05, 0.05, 0.055), 1.0, 1.3, 6)], (0,))


def street_lamp(x, y, energy, shadow=False, reach=18):
    z = float(ground(x, y))
    place(POST, (x, y, z))
    place(lantern_mesh, (x, y, z + 2.74), (0, 0, x), 1.5).visible_shadow = False
    light = lamp((x, y, z + 3.05), energy, radius=0.2, reach=reach)
    light.data.use_shadow = shadow
    lantern_lamps.append((light, energy))


street_lamp(-6.6, 2.4, 190, True)
street_lamp(8.6, 15.0, 150, True)
street_lamp(-3.4, 14.5, 120, True)
street_lamp(4.2, -17.5, 150, True)
for i, y in enumerate(np.arange(-178, -60, 19.5)):
    street_lamp(float(road_x(y)) + (3.4 if i % 2 else -3.4), y, 130)
for x, y in ((-20, 28), (14, 34), (-30, 4), (27, 4), (-17, -62), (18, -66), (2, 58)):
    street_lamp(x, y, 110)

strings = Mesh()
for y, x0, x1, z0, z1 in ((-46.5, -4.6, 5.0, 6.2, 5.9), (-39.5, -4.9, 4.6, 6.4, 6.1), (-33, -4.6, 5.0, 6.1, 6.0), (-27, -4.7, 4.7, 5.9, 6.1), (-21.5, -4.6, 4.6, 5.8, 5.9)):
    k = np.linspace(0, 1, 41)
    wire = np.stack([x0 + (x1 - x0) * k, y + 1.2 * (k - 0.5), z0 + (z1 - z0) * k - 1.0 * np.sin(math.pi * k)], -1)
    tube(strings, wire, [0.008] * 41, 4, 0)
    balls(strings, wire[1:-1] - UP * 0.06, 0.05, 1, 6)
    light = lamp(tuple(wire[20] - UP * 0.4), 70, radius=0.6, reach=11)
    light.data.use_shadow = False
place(strings.build("Lichterketten", [IRON, BULB], (1,)))

# ---------------------------------------------------------------- Wald
far_firs = [fir(10, 15, 9, 7, 0, 0.75, seed=i).build(f"Tanne fern {i}", [NEEDLE, SNOW, BARK], (1, 2)) for i in range(4)]
near_firs = [fir(10, 24, 11, 13, 9, 0.8, seed=20 + i).build(f"Tanne nah {i}", [NEEDLE, SNOW, BARK], (1, 2)) for i in range(3)]


def blocks_camera(x, y, size):
    """Ragt eine Tanne dieser Größe in die Flugbahn?"""
    top = float(ground(x, y)) + 12.5 * size
    near = np.hypot(PATH[:, 0] - x, PATH[:, 1] - y) < 3.4 * size + 1.5
    return bool(np.any(near & (PATH[:, 2] < top + 1.5)))


def free(x, y, margin):
    if abs(x - road_x(y)) < 5 + margin and y < -10 or math.hypot(x, y + 2) < 17 + margin:
        return False
    if any(dist_poly(x, y, pts) < 2.5 for pts in FORKS):
        return False
    return not any(math.hypot(x - a, y - b) < rad + margin for a, b, rad in houses)


spots, cells = [], {}
for _ in range(52000):
    x, y = rng.uniform(-330, 330), rng.uniform(-300, 470)
    z = float(ground(x, y))
    side = abs(x + 10 * math.sin(y * 0.012))
    wooded = max(float(smooth(42, 75, side)), float(smooth(70, 100, y)) * 0.9) * float(smooth(135, 80, z)) + 0.05
    size = rng.uniform(0.75, 1.5) * (1.0 if rng.random() > 0.2 else 0.5)
    if rng.random() > wooded or not free(x, y, 2.5 * size) or blocks_camera(x, y, size):
        continue
    gap = 3.6 if z < 60 else 5.0
    c = (int(x // 6), int(y // 6))
    if any(math.hypot(x - a, y - b) < gap for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b in cells.get((c[0] + i, c[1] + j), [])):
        continue
    cells.setdefault(c, []).append((x, y))
    spots.append((x, y, size))
for x, y, size in spots:
    place(random.choice(far_firs), (x, y, float(ground(x, y)) - 0.25), (rng.normal(0, 0.025), rng.normal(0, 0.025), rng.uniform(0, 6.28)),
          (size * 0.92, size * 0.92, size * rng.uniform(0.95, 1.25)))
print("Tannen:", len(spots))
# Tannen mit Nadeln nahe am Platz und an der Gasse
for x, y, size in ((-17.5, -2.5, 0.95), (19, -4, 1.1), (-2.5, 33, 1.0), (-15.5, 20, 0.8), (16.5, 19.5, 0.9), (-15, -14, 0.9), (15.5, -15.5, 1.0),
                   (24, 9, 1.2), (-22, 22, 1.1), (4, 36, 0.8), (-13.5, -51, 1.0), (14, -55, 0.9), (27, 26, 1.15), (-30, 16, 1.0)):
    place(random.choice(near_firs), (x, y, float(ground(x, y)) - 0.2), (0, 0, rng.uniform(0, 6.28)), size)

# ---------------------------------------------------------------- Weihnachtsbaum
TEAL = plain("Kugel türkis", (0.02, 0.3, 0.34), 0.18, 0.5)
tree_lamps = christmas_tree(rng, scale=TREE, third=TEAL)
for x, y, s in ((-3.0, -8.4, 1.0), (2.9, -7.6, 1.0), (-4.3, -3.6, 0.9), (3.6, -2.8, 0.9)):
    stand(x, y, float(ground(x, y)), s)

# Geschenke unter dem Baum
PAPER = [plain("Papier rot", (0.5, 0.02, 0.03), 0.5), plain("Papier grün", (0.03, 0.2, 0.09), 0.5), plain("Papier creme", (0.75, 0.68, 0.52), 0.5),
         plain("Papier blau", (0.04, 0.12, 0.3), 0.5), plain("Band gold", (0.9, 0.55, 0.14), 0.3, 0.8), plain("Band rot", (0.55, 0.02, 0.03), 0.4)]
gifts = Mesh()
for i, (x, y, w, d, h, turn) in enumerate(((-1.9, -2.3, 0.6, 0.45, 0.4, 0.3), (-1.2, -2.75, 0.42, 0.42, 0.5, -0.2), (1.35, -2.65, 0.7, 0.5, 0.36, -0.4),
                                           (2.0, -2.1, 0.4, 0.4, 0.42, 0.5), (0.75, -2.95, 0.36, 0.3, 0.26, 0.15), (-2.5, -1.6, 0.34, 0.34, 0.3, 0.8),
                                           (-1.75, -2.35, 0.34, 0.28, 0.22, -0.5))):
    side = Wall((x, y, float(ground(x, y)) + (0.4 if i == 6 else 0.0)), (math.cos(turn), math.sin(turn), 0))
    ribbon = 4 if i % 4 != 2 else 5
    side.slab(gifts, (-w / 2, w / 2), (-0.03, h), (-d / 2, d / 2), i % 4)
    side.slab(gifts, (-0.035, 0.035), (-0.03, h + 0.006), (-d / 2 - 0.006, d / 2 + 0.006), ribbon)
    side.slab(gifts, (-w / 2 - 0.006, w / 2 + 0.006), (-0.03, h + 0.006), (-0.035, 0.035), ribbon)
    for a in (0.5, 2.6, 4.2):
        ball(gifts, side.at(0.07 * math.cos(a), h + 0.045, 0.07 * math.sin(a)), (0.075, 0.075, 0.045), ribbon, 8)
place(gifts.build("Geschenke", PAPER, (4, 5)))

# Sterne
stars = Mesh()
turn, lift = rng.uniform(0, 2 * math.pi, 750), np.arcsin(rng.uniform(0.14, 0.97, 750))
dome = np.stack([np.cos(turn) * np.cos(lift), np.sin(turn) * np.cos(lift), np.sin(lift)], -1) * 1000
for size in (0.5, 0.75, 1.1):
    balls(stars, dome[rng.random(750) < (0.45 if size < 1 else 0.12)], size, 0, 4)
place(stars.build("Sterne", [plain("Stern", (1.0, 0.93, 0.82), 1, 0, 7)]))

# ---------------------------------------------------------------- Fuchs und Hase auf dem Schlitten
PY = -6.5
pz = float(ground(0, PY))
SLED = timber("Schlittenholz", (0.1, 0.045, 0.018), (0.3, 0.15, 0.06))
sled = Mesh()
for sx in (-0.56, 0.56):
    tube(sled, [(sx, -0.62, 0.035), (sx, 0.42, 0.035), (sx, 0.72, 0.1), (sx, 0.9, 0.3), (sx, 0.93, 0.56)], [0.03] * 5, 7, 0, steps=6)
    for sy in (-0.42, 0.28):
        tube(sled, [(sx, sy, 0.035), (sx * 0.93, sy, 0.23)], [0.024] * 2, 6)
for sy in (-0.42, 0.28):
    box(sled, (-0.57, 0.57), (sy - 0.035, sy + 0.035), (0.21, 0.25), 0)
for lx in np.linspace(-0.5, 0.5, 8):
    box(sled, (lx - 0.058, lx + 0.058), (-0.62, 0.5), (0.25, 0.275), 0)
tube(sled, [(-0.56, 0.93, 0.54), (0.56, 0.93, 0.54)], [0.026] * 2, 7)
place(sled.build("Schlitten", [SLED], (0,)), (-0.06, PY + 0.05, pz))
pair = fox_and_hare(0.0, PY, pz + 0.27)
tail = pair[2]
tail_pivot = place(None, tuple(tail.location), tuple((Matrix.Rotation(math.radians(38), 3, "X") @ Matrix.Rotation(math.radians(100), 3, "Z")).to_euler()))
tail.parent, tail.location = tail_pivot, (0, 0, 0)

STEP = plain("Spur", (0.42, 0.52, 0.72), 0.95)
tracks = Mesh()
for sx in (-0.62, 0.5):
    for i in range(44):
        y = PY - 0.75 - i * 0.2
        x = sx + 0.5 * math.sin(i * 0.085) * (i / 44)
        ball(tracks, (x, y, float(ground(x, y)) + 0.003), (0.035, 0.12, 0.01), 0, 8)
for i in range(22):
    y = PY - 0.95 - i * 0.36
    for x0, s in ((-0.28, 0.06), (0.16, 0.045)):
        x = x0 + (0.09 if i % 2 else -0.09) + 0.5 * math.sin(i * 0.085 * 1.8) * (i / 24)
        ball(tracks, (x, y + rng.uniform(-0.04, 0.04), float(ground(x, y)) + 0.004), (s, s * 1.5, 0.012), 0, 10)
place(tracks.build("Spuren", [STEP], (0,)))

# Schneemann, der zum Baum schaut
snowman = Mesh()
for z, rad in ((0.42, 0.5), (1.08, 0.36), (1.58, 0.25)):
    ball(snowman, (0, 0, z), (rad, rad, rad * 0.92), 0, 20)
tube(snowman, [(0, 0, 1.8), (0, 0, 1.84)], [0.3, 0.3], 14, 1)
tube(snowman, [(0, 0, 1.84), (0, 0, 2.12)], [0.19, 0.17], 14, 1)
ball(snowman, (0, 0, 2.12), (0.17, 0.17, 0.03), 1, 14)
tube(snowman, [(0, 0.22, 1.58), (0, 0.5, 1.55)], [0.045, 0.004], 7, 2)
for sx in (-1, 1):
    ball(snowman, (sx * 0.09, 0.215, 1.66), 0.028, 1, 6)
    tube(snowman, [(sx * 0.3, 0, 1.15), (sx * 0.62, 0.08, 1.38), (sx * 0.8, 0.1, 1.62)], [0.022, 0.018, 0.012], 5, 3, steps=3)
    tube(snowman, [(sx * 0.62, 0.08, 1.38), (sx * 0.78, 0.2, 1.4)], [0.014, 0.008], 5, 3)
loop = [(math.cos(a) * 0.27, math.sin(a) * 0.27, 1.37 + 0.02 * math.sin(a * 2)) for a in np.linspace(0, 2 * math.pi, 25)]
tube(snowman, loop, [0.07] * 25, 10, 4, ridges=0.12)
tube(snowman, [(0.2, -0.17, 1.36), (0.27, -0.24, 1.15), (0.3, -0.27, 0.9)], [0.06, 0.065, 0.07], 10, 4, ridges=0.12, steps=4)
sm_at = (-5.2, 1.2)
place(snowman.build("Schneemann", [SNOW, IRON, plain("Möhre", (0.85, 0.3, 0.04), 0.6), BARK, SCARF], (0, 1, 2, 4)),
      (*sm_at, float(ground(*sm_at)) - 0.04), (0, 0, math.atan2(-sm_at[0], sm_at[1]) + math.pi))

# Schneeflocken im Flugraum
flake = Mesh()
ball(flake, (0, 0, 0), 1, 0, 5)
FLAKE = plain("Flocke", (0.85, 0.9, 1), 1, 0, 0.5)
flakes = Mesh()
for _ in range(5200):
    y = rng.uniform(-160, 4)
    x = float(road_x(y)) + rng.normal(0, 7)
    z = rng.uniform(0.3, 14 + 42 * float(smooth(-30, -140, y)))
    if y > -19 and abs(x) < 2.4:
        continue
    flakes.add(flake.v[0] * rng.uniform(0.007, 0.02) + np.array([x, y, z]), flake.f)
flake_ob = place(flakes.build("Flocken", [FLAKE]))

# ---------------------------------------------------------------- Licht und Nebel
world = bpy.data.worlds.new("Abend")
scene.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
tc, sp = wn.new("ShaderNodeTexCoord"), wn.new("ShaderNodeSeparateXYZ")
wl.new(tc.outputs["Generated"], sp.inputs[0])
sky = wn.new("ShaderNodeValToRGB")
sky.color_ramp.elements[0].position, sky.color_ramp.elements[0].color = 0.0, (0.5, 0.27, 0.22, 1)
sky.color_ramp.elements[1].position, sky.color_ramp.elements[1].color = 1.0, (0.01, 0.025, 0.085, 1)
for pos, col in ((0.07, (0.78, 0.4, 0.25, 1)), (0.17, (0.36, 0.22, 0.34, 1)), (0.36, (0.07, 0.1, 0.23, 1))):
    sky.color_ramp.elements.new(pos).color = col
wl.new(sp.outputs["Z"], sky.inputs[0])
wl.new(sky.outputs[0], wn["Background"].inputs[0])
WORLD = wn["Background"].inputs[1]

# Letztes Abendlicht durch den Sattel hinter dem Dorf, dazu kühles Licht vom Himmel
sun_data = bpy.data.lights.new("Abendrot", "SUN")
sun_data.color, sun_data.angle = (1.0, 0.5, 0.26), 0.05
sun = bpy.data.objects.new("Abendrot", sun_data)
sun.rotation_euler = Vector((0.22, -1, -0.3)).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(sun)
moon_data = bpy.data.lights.new("Himmelslicht", "SUN")
moon_data.color, moon_data.angle = (0.45, 0.62, 1.0), 0.4
moon = bpy.data.objects.new("Himmelslicht", moon_data)
moon.rotation_euler = Vector((0.5, 0.7, -1)).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(moon)

back_lights = []
for loc, col, energy in (((-2.0, 9, 6.0), (0.4, 0.8, 0.85), 1700), ((8.3, 14.6, 3.2), (1.0, 0.62, 0.32), 550)):
    back_lights.append((lamp(loc, energy, col, 1.5), energy))

fog = Mesh()
corners = np.array([(x, y, z) for x in (-480, 480) for y in (-330, 560) for z in (-6, 70)], float)
fog.add(corners, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
FOG = bpy.data.materials.new("Nebel")
FOG.use_nodes = True
fn, fl = FOG.node_tree.nodes, FOG.node_tree.links
fn.clear()
fout, vol, geo = fn.new("ShaderNodeOutputMaterial"), fn.new("ShaderNodeVolumePrincipled"), fn.new("ShaderNodeNewGeometry")
fl.new(vol.outputs[0], fout.inputs["Volume"])
vol.inputs["Color"].default_value = (0.72, 0.8, 0.95, 1)
vol.inputs["Anisotropy"].default_value = 0.55
sepf = fn.new("ShaderNodeSeparateXYZ")
fl.new(geo.outputs["Position"], sepf.inputs[0])
hgt = fn.new("ShaderNodeMapRange")
hgt.interpolation_type = "SMOOTHERSTEP"
hgt.inputs["From Min"].default_value, hgt.inputs["From Max"].default_value = 40, 0
hgt.inputs["To Min"].default_value, hgt.inputs["To Max"].default_value = 0.0003, 0.0036
fl.new(sepf.outputs["Z"], hgt.inputs[0])
clouds = fn.new("ShaderNodeTexNoise")
clouds.inputs["Scale"].default_value, clouds.inputs["Detail"].default_value = 0.03, 3
fl.new(geo.outputs["Position"], clouds.inputs["Vector"])
cr = fn.new("ShaderNodeMapRange")
cr.inputs["From Min"].default_value, cr.inputs["From Max"].default_value = 0.38, 0.7
cr.inputs["To Min"].default_value, cr.inputs["To Max"].default_value = 0.4, 1.9
fl.new(clouds.outputs["Fac"], cr.inputs[0])
dens = fn.new("ShaderNodeMath")
dens.operation = "MULTIPLY"
fl.new(hgt.outputs[0], dens.inputs[0])
fl.new(cr.outputs[0], dens.inputs[1])
# Dichter Dunst hinter dem Baum trennt ihn von den Häusern
off = fn.new("ShaderNodeVectorMath")
off.operation = "MULTIPLY_ADD"
off.inputs[1].default_value, off.inputs[2].default_value = (1 / 11, 1 / 6, 1 / 9), (0, -9 / 6, -2 / 9)
fl.new(geo.outputs["Position"], off.inputs[0])
ln = fn.new("ShaderNodeVectorMath")
ln.operation = "LENGTH"
fl.new(off.outputs[0], ln.inputs[0])
puff = fn.new("ShaderNodeMapRange")
puff.interpolation_type = "SMOOTHSTEP"
puff.inputs["From Min"].default_value, puff.inputs["From Max"].default_value = 1, 0.3
puff.inputs["To Max"].default_value = 0.03
fl.new(ln.outputs["Value"], puff.inputs[0])
total = fn.new("ShaderNodeMath")
fl.new(dens.outputs[0], total.inputs[0])
fl.new(puff.outputs[0], total.inputs[1])
fl.new(total.outputs[0], vol.inputs["Density"])
fog_ob = place(fog.build("Nebel", [FOG]))
fog_ob.display_type = "WIRE"

# ---------------------------------------------------------------- Kamera
cam, cam_data = camera()

prev = None
for f in range(FILM + LOOP + 1):
    t = min(f / FLIGHT, 1)
    pos = Vector(spline(KEYS, t))
    ahead = Vector(spline(KEYS, min(t + 0.1, 1))) + Vector((0, 9, 0))
    ahead.z -= 0.8 * (1 - t)
    w = float(smooth(0.6, 0.95, t))
    look = ahead.lerp(AIM_END, w)
    quat = (look - pos).to_track_quat("-Z", "Y")
    e = quat.to_euler("XYZ", prev) if prev else quat.to_euler()
    prev = e
    cam.location, cam.rotation_euler = pos, e
    cam_data.lens = LENS - 3 * (1 - float(smooth(0.3, 1, t)))
    key(cam, "location", f), key(cam, "rotation_euler", f), key(cam_data, "lens", f)

    phase = 2 * math.pi * (f - FILM) / LOOP
    lit = (f - 222) / 88  # 0 bis 1 während die Lichter am Baum angehen
    animate_tree(f, lit, phase, tree_lamps)
    animate_lanterns(f, phase)
    animate_pair(pair, f, lit, phase)
    for light, energy in back_lights:
        light.data.energy = energy * float(smooth(0.55, 0.95, t))
        key(light.data, "energy", f)

    flake_ob.location.z = -0.02 * f
    flake_ob.hide_render = f > FLIGHT - 20
    key(flake_ob, "location", f), key(flake_ob, "hide_render", f)

    # Abendrot über dem Tal, blaue Stunde auf dem Platz
    dusk = float(smooth(0.3, 0.95, t))
    sun_data.energy = 5.0 * (1 - float(smooth(0.15, 0.6, t)))
    moon_data.energy = 0.55 + 0.2 * dusk
    WORLD.default_value = 0.5 * (1 - dusk) + 0.32 * dusk
    key(sun_data, "energy", f), key(moon_data, "energy", f), key(WORLD, "default_value", f)

render(fog_end=520)

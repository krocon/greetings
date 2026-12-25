"""Baut und rendert den Kartenfilm "Königstein": Silvesternacht über Königstein im Taunus. Die Kamera beginnt an der
angestrahlten Burgruine, gleitet über die verschneiten Dächer der Altstadt und steigt den Gaisberg hinauf zur Villa
auf der Kuppe. Im Turm wandert ein Licht von Fenster zu Fenster nach oben, und wenn es in der Turmstube ankommt,
zündet hinter dem Spitzhelm das große Feuerwerk.

Die Villa (erbaut 1891) ist frei nachgebaut: hoher Turm mit Spitzhelm und vier Ecktürmchen, Treppengiebel, Schieferdach,
roter Sandstein an hellem Putz. Maße, Grundriss, Park, Stadt und Burg sind vereinfacht und kein Aufmaß.
Aufruf und Bausteine siehe bausteine.py, das Feuerwerk steht in feuerwerk.py.
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bausteine import *  # noqa: E402,F403  bringt auch bpy, math, np und Vector mit
from feuerwerk import Feuerwerk  # noqa: E402

rng = np.random.default_rng(91)
random.seed(91)
tall = opt.format == "tall"
DRAFT = bool(os.environ.get("KOENIGSTEIN_ENTWURF"))  # schneller Aufbau für Standbilder: weniger Bäume und Häuser
ONLY = os.environ.get("KOENIGSTEIN_NUR", "")  # "villa": nur die Villa auf ihrer Kuppe, ohne Stadt, Burg und Wald
UP = np.array([0, 0, 1.0])
CUBE = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]

# ---------------------------------------------------------------- Zeitplan (Bilder bei 30 je Sekunde)
# Die Musik (tools/card-music/koenigstein.mjs) rechnet mit denselben Bildern, beide Seiten nur gemeinsam ändern.
BEAT = 15  # ein Schlag der Musik: eine halbe Sekunde
THEME = 288  # 9,6 s: Gruß und Thema, das Licht erreicht die Turmstube, die goldene Bombe zündet
CLIMB = [THEME - (4 - k) * BEAT for k in range(4)]  # 228, 243, 258, 273: Tür und drei Turmfenster, je ein Schlag
SHOW = FILM - LOOP  # 210: Beginn des großen Feuerwerks, sein Muster wiederholt sich alle LOOP Bilder
FLIGHT = 222  # Bilder, bis die Kamera steht

# ---------------------------------------------------------------- Maße der Villa (1 Einheit = 1 m, die Kamera blickt am Ende nach +y)
PLINTH, FLOOR2, EAVE = 1.0, 4.5, 7.9  # Sockel, Gurtgesims, Traufe
AX0, AX1, AY0, AY1 = -19.0, -11.0, -3.0, 11.0  # Querflügel mit dem Treppengiebel nach vorn
BX1, BY0, BY1 = 0.0, 0.0, 11.0  # Längsflügel zwischen Querflügel und Turm
A_PITCH, B_PITCH = 58.5, 50.0
A_MID, B_MID = (AX0 + AX1) / 2, (BY0 + BY1) / 2
PEAK = EAVE + 0.15 + (AX1 - AX0) / 2 * math.tan(math.radians(A_PITCH))  # First beider Dächer
TX0, TX1, TY0, TY1 = 0.0, 6.4, -2.2, 4.2  # Turm
TCX, TCY, THW = (TX0 + TX1) / 2, (TY0 + TY1) / 2, (TX1 - TX0) / 2
T_SHAFT, T_ROOM0, T_ROOM1 = 15.6, 16.5, 19.7  # Unterkante Kragfries, Boden und Traufe der Turmstube
ROOM_HW = THW + 0.25  # die Turmstube kragt vor
SPIRE = T_ROOM1 + 13.6  # Spitze des Helms
WX0, WX1, WY0, WY1, W_FLOOR, W_EAVE = TX1, 16.0, 0.5, 8.5, 3.3, 6.2  # Fachwerkflügel rechts vom Turm
TERRACE_Y = -4.6


def toward(azimuth, elevation, distance=1.0):
    """Richtung aus Grad: 0 schaut nach +y, positive Winkel drehen nach rechts."""
    az, el = math.radians(azimuth), math.radians(elevation)
    return Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el))) * distance


# ---------------------------------------------------------------- Helfer (Wall, box, balls, shell, lathe und Nodes wie in neujahrsstaendchen.py)
class Wall:
    """Koordinaten einer Wand: u quer, v nach oben, n nach außen."""

    def __init__(self, org, right, face=0.0):
        self.org, self.right, self.face = np.asarray(org, float), np.asarray(right, float), face
        self.normal = np.cross(self.right, UP)

    def at(self, u, v, n=0.0):
        return self.org + self.right * u + UP * v + self.normal * (n + self.face)

    def slab(self, out, u, v, n, mat):
        out.add([self.at(a, b, c) for a in sorted(u) for b in sorted(v) for c in sorted(n)], CUBE, mat)


def box(out, x, y, z, mat):
    out.add([(a, b, c) for a in sorted(x) for b in sorted(y) for c in sorted(z)], CUBE, mat)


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


def prism(out, corners, mat):
    """Satteldach als geschlossener Körper: zwei Giebeldreiecke, zwei Dachflächen und der Boden."""
    out.add(corners, [(0, 1, 2), (3, 5, 4)], mat)
    out.add(corners, [(0, 2, 5, 3), (1, 4, 5, 2), (0, 3, 4, 1)], mat)


def lathe(out, profile, center, seg, mat, turn=0.0, squash=(1.0, 1.0)):
    """Drehkörper um die Hochachse. profile: (Radius, Höhe) von unten nach oben. Bei seg = 4 oder 8 und turn = pi / seg
    liegen die Flächen parallel zu den Achsen."""
    prof = np.asarray(profile, float)
    th = np.linspace(0, 2 * math.pi, seg, endpoint=False) + turn
    rings = np.stack([np.outer(prof[:, 0], np.cos(th)) * squash[0], np.outer(prof[:, 0], np.sin(th)) * squash[1], np.repeat(prof[:, 1][:, None], seg, 1)], -1)
    idx = np.arange(len(prof) * seg).reshape(len(prof), seg)
    nxt = np.roll(idx, -1, 1)
    out.add(rings + np.asarray(center, float), np.stack([idx[:-1], nxt[:-1], nxt[1:], idx[1:]], -1).reshape(-1, 4), mat)


def beam(out, wall, a, b, width, depth, mat):
    """Schräger Balken auf einer Wand von a nach b, beide als (u, v)."""
    a, b = np.array(a, float), np.array(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    s = np.array([-d[1], d[0]]) * width / 2
    out.add([wall.at(*(p + k * s), n) for p in (a, b) for k in (-1, 1) for n in (0.0, depth)], CUBE, mat)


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
        node = self.new("ShaderNodeMix", data_type="RGBA", blend_type=blend)
        self.put(node.inputs[0], fac), self.put(node.inputs[6], a), self.put(node.inputs[7], b)
        return node.outputs[2]

    def blend(self, fac, a, b):
        node = self.new("ShaderNodeMix")
        self.put(node.inputs[0], fac), self.put(node.inputs[2], a), self.put(node.inputs[3], b)
        return node.outputs[0]


def sun(name, toward_, color, energy, angle):
    """Paralleles Licht, das in Richtung toward_ scheint."""
    data = bpy.data.lights.new(name, "SUN")
    data.color, data.energy, data.angle = color, energy, angle
    ob = bpy.data.objects.new(name, data)
    ob.rotation_euler = Vector(toward_).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(ob)
    return data


def spot(loc, at, energy, color, cone=60.0, shadow=True, reach=0, soft=0.4):
    """Scheinwerfer von loc auf den Punkt at."""
    data = bpy.data.lights.new("Strahler", "SPOT")
    data.energy, data.color, data.spot_size, data.spot_blend, data.shadow_soft_size = energy, color, math.radians(cone), 0.7, soft
    data.use_shadow = shadow
    if reach:
        data.use_custom_distance, data.cutoff_distance = True, reach
    ob = bpy.data.objects.new("Strahler", data)
    ob.location = loc
    ob.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(ob)
    return ob


# ---------------------------------------------------------------- Materialien
def window_glow(name, strength, cool=(1.0, 0.45, 0.1), warm=(1.0, 0.72, 0.3), scale=0.8):
    """Warm leuchtende Scheibe, von Fenster zu Fenster etwas anders."""
    mat, _, _, bsdf = material(name)
    k = Nodes(mat.node_tree)
    tex = k.noise(k.new("ShaderNodeTexCoord").outputs["Object"], scale, 2)
    k.put(bsdf.inputs["Emission Color"], k.ramp(tex, [(0.32, cool), (0.7, warm)]))
    bsdf.inputs["Base Color"].default_value = (0.3, 0.12, 0.03, 1)
    bsdf.inputs["Emission Strength"].default_value = strength
    return mat


def slate(name, bare=1.02, full=1.14):
    """Schiefer, auf dem je nach Neigung Schnee liegt: flache Dächer sind weiß, steile fleckig, die Turmhelme fast blank.
    bare und full verschieben die Schwelle, ab der Schnee liegen bleibt."""
    mat, _, _, bsdf = material(name)
    k = Nodes(mat.node_tree)
    geo = k.new("ShaderNodeNewGeometry")
    sep = k.new("ShaderNodeSeparateXYZ")
    k.put(sep.inputs[0], geo.outputs["Normal"])
    patch, fine = k.noise(geo.outputs["Position"], 0.27, 3), k.noise(geo.outputs["Position"], 2.2, 2)
    lie = k.math("ADD", k.math("MULTIPLY_ADD", patch, 0.8, sep.outputs["Z"]), k.math("MULTIPLY", fine, 0.16))
    snow = k.remap(lie, bare, full)
    stone = k.ramp(k.noise(geo.outputs["Position"], 5.0, 4), [(0.3, (0.022, 0.03, 0.042)), (0.75, (0.07, 0.085, 0.11))])
    k.put(bsdf.inputs["Base Color"], k.mix(snow, stone, (0.8, 0.87, 0.97)))
    k.put(bsdf.inputs["Roughness"], k.blend(snow, 0.38, 0.85))
    bump = k.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.5, 0.12
    k.put(bump.inputs["Height"], k.math("MULTIPLY_ADD", fine, 0.25, snow))
    k.put(bsdf.inputs["Normal"], bump.outputs[0])
    return mat


def stair_light(name):
    """Fenster im Turm: Seine Leuchtkraft wird je Bild gesetzt, so wandert das Licht nach oben."""
    mat, _, _, bsdf = material(name)
    bsdf.inputs["Base Color"].default_value = (0.05, 0.035, 0.03, 1)
    bsdf.inputs["Roughness"].default_value = 0.2
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.62, 0.22, 1)
    bsdf.inputs["Emission Strength"].default_value = 0.0
    return mat


PLASTER = snowy("Putz", (0.6, 0.56, 0.47), (0.74, 0.7, 0.6), 1.3, 1.6, 2.5, bump=0.1)
STONE = snowy("Roter Sandstein", (0.3, 0.075, 0.05), (0.47, 0.15, 0.1), 1.22, 1.5, 3.5, bump=0.6)
SLATE = slate("Schiefer")
BRICK = snowy("Backstein", (0.24, 0.07, 0.04), (0.4, 0.14, 0.08), 1.2, 1.5, 5, bump=0.5)
TIMBER = snowy("Fachwerk", (0.06, 0.03, 0.018), (0.15, 0.08, 0.04), 1.25, 1.5, 6, bump=0.5, stretch=(1, 1, 5))
INFILL = snowy("Gefach", (0.62, 0.58, 0.48), (0.76, 0.72, 0.6), 1.3, 1.6, 2.5, bump=0.1)
FRAME = snowy("Fensterholz", (0.66, 0.64, 0.58), (0.8, 0.78, 0.7), 1.1, 1.4, 2, bump=0.1)
DOORWOOD = snowy("Eiche", (0.07, 0.03, 0.012), (0.2, 0.09, 0.035), 1.1, 1.4, 2.2, bump=0.5, stretch=(4, 4, 0.5))
PANE = window_glow("Fenster", 2.3)
DIM_PANE = window_glow("Fenster matt", 0.7, (0.9, 0.4, 0.1), (1.0, 0.6, 0.25))
DARK_PANE = plain("Fenster dunkel", (0.012, 0.02, 0.045), 0.12)
GLOBE = plain("Laternenkugel", (1.0, 0.7, 0.36), 1, 0, 22)
STAIR = [stair_light(f"Turmlicht {i}") for i in range(5)]  # Tür, drei Fenster des Schafts, Turmstube
M = dict(plaster=0, stone=1, slate=2, snow=3, pane=4, frame=5, brick=6, timber=7, gold=8, iron=9, dark=10, door=11, dim=12,
         t0=13, t1=14, t2=15, t3=16, top=17, infill=18, globe=19)
VILLA_MATS = [PLASTER, STONE, SLATE, SNOW, PANE, FRAME, BRICK, TIMBER, GOLD, IRON, DARK_PANE, DOORWOOD, DIM_PANE, *STAIR, INFILL, GLOBE]
SMOOTH = (M["snow"], M["gold"], M["globe"])


# ---------------------------------------------------------------- Bauteile
def snowcap(out, wall, u, v, width, n=0.1, deep=0.11, high=0.065):
    """Schneepolster auf einem Sims."""
    ball(out, wall.at(u, v, n), np.abs(wall.right) * width / 2 + np.abs(wall.normal) * deep + UP * high, M["snow"], 10)


def window(out, wall, u, v, ww, wh, pane="pane", stone=True, bars=(1, 1), transom=0.66, hood=True, sill=True):
    """Fenster mit Gewände aus rotem Sandstein, Fensterkreuz, Verdachung und Schnee auf der Sohlbank."""
    l, r, b, t = u - ww / 2, u + ww / 2, v - wh / 2, v + wh / 2
    f, fm = (0.17, M["stone"]) if stone else (0.08, M["frame"])
    wall.slab(out, (l, r), (b, t), (0.0, 0.025), M[pane])
    for u0, u1, v0, v1 in ((l - f, l, b, t), (r, r + f, b, t), (l - f, r + f, t, t + f)):
        wall.slab(out, (u0, u1), (v0, v1), (0.0, 0.09), fm)
    for k in range(1, bars[0] + 1):
        x = l + ww * k / (bars[0] + 1)
        wall.slab(out, (x - 0.035, x + 0.035), (b, t), (0.025, 0.07), M["frame"])
    for k in range(1, bars[1] + 1):
        y = b + wh * (transom if bars[1] == 1 else k / (bars[1] + 1))
        wall.slab(out, (l, r), (y - 0.035, y + 0.035), (0.025, 0.07), M["frame"])
    if sill:
        wall.slab(out, (l - f - 0.07, r + f + 0.07), (b - 0.14, b), (0.0, 0.19), fm)
        snowcap(out, wall, u, b + 0.01, ww * 1.1 + 2 * f)
    if hood:
        wall.slab(out, (l - f - 0.09, r + f + 0.09), (t + f, t + f + 0.1), (0.0, 0.17), fm)
        snowcap(out, wall, u, t + f + 0.1, ww * 1.05 + 2 * f, 0.09, 0.09, 0.05)


def quoins(out, cx, cy, sx, sy, z0, z1, step=0.46):
    """Eckquader aus Sandstein, abwechselnd lang und kurz. (sx, sy) zeigt von der Ecke nach außen."""
    for k, z in enumerate(np.arange(z0, z1 - step * 0.8, step)):
        la, lb = (0.95, 0.5) if k % 2 == 0 else (0.5, 0.95)
        box(out, (cx + sx * 0.05, cx - sx * la), (cy + sy * 0.05, cy - sy * lb), (z, z + step * 0.84), M["stone"])


def band(out, x, y, z, grow, mat):
    """Umlaufendes Gesims: ein Kasten, der um grow über den Baukörper vorsteht."""
    box(out, (x[0] - grow, x[1] + grow), (y[0] - grow, y[1] + grow), z, mat)


def stepped_gable(out, wall, half, v0, pitch, steps=5, thick=0.5, wins=(), vane=False):
    """Treppengiebel: Die Giebelwand überragt das Dach in Stufen, jede Stufe trägt eine Abdeckplatte aus Sandstein,
    einen kleinen Aufsatz und ein Schneepolster. wins: (u, v, Breite, Höhe, Scheibe)."""
    run = half / (steps + 0.5)
    rise = run * math.tan(math.radians(pitch))
    for i in range(steps + 1):
        h = half - i * run if i < steps else run * 0.62
        top = v0 + (i + 1) * rise + (0.5 if i == steps else 0.0)
        wall.slab(out, (-h, h), (v0 + i * rise - 0.02, top), (-thick, 0.0), M["plaster"])
        inner = half - (i + 1) * run if i < steps - 1 else run * 0.62 if i == steps - 1 else 0.0
        for sx in (-1, 1):
            wall.slab(out, (sx * (h - 0.3), sx * h), (v0 + i * rise, top), (0.0, 0.04), M["stone"])  # roter Rand der Stufe
            if i < steps:
                wall.slab(out, (sx * inner, sx * (h + 0.07)), (top, top + 0.13), (-thick - 0.06, 0.07), M["stone"])
                mid = sx * (inner + h) / 2
                ball(out, wall.at(mid, top + 0.15, -thick / 2), np.abs(wall.right) * (h - inner) * 0.5 + np.abs(wall.normal) * thick * 0.62 + UP * 0.13, M["snow"], 10)
                wall.slab(out, (sx * (h - 0.3), sx * (h + 0.02)), (top + 0.13, top + 0.47), (-thick / 2 - 0.16, -thick / 2 + 0.16), M["stone"])
                ball(out, wall.at(sx * (h - 0.14), top + 0.6, -thick / 2), 0.15, M["stone"], 8)
    crown = v0 + (steps + 1) * rise + 0.5
    wall.slab(out, (-run * 0.62 - 0.07, run * 0.62 + 0.07), (crown, crown + 0.14), (-thick - 0.06, 0.07), M["stone"])
    ball(out, wall.at(0, crown + 0.17, -thick / 2), np.abs(wall.right) * run * 0.6 + np.abs(wall.normal) * thick * 0.62 + UP * 0.13, M["snow"], 10)
    tip = wall.at(0, crown + 0.14, -thick / 2)
    lathe(out, [(0.2, 0.0), (0.2, 0.5), (0.27, 0.55), (0.27, 0.66), (0.0, 1.25)], tip, 4, M["stone"], math.pi / 4)
    if vane:  # Wetterfahne
        tube(out, [tip + UP * 1.2, tip + UP * 2.7], [0.022, 0.016], 5, M["gold"])
        ball(out, tip + UP * 1.75, 0.09, M["gold"], 8)
        out.add([tip + UP * 2.25, tip + UP * 2.42 + wall.right * 0.62, tip + UP * 2.25 + wall.right * 0.42, tip + UP * 2.08 + wall.right * 0.62], [[0, 1, 2], [0, 2, 3]], M["gold"])
    for u, v, ww, wh, pane in wins:
        window(out, wall, u, v, ww, wh, pane)


def roof(out, origin, along, half_len, span, wall_top, pitch, eave=0.35, mat="slate"):
    """Satteldach aus Schiefer mit einem Schneewulst auf dem First. origin: Punkt unter der Mitte des Firsts (x, y),
    along: Richtung des Firsts. Liefert die Firsthöhe."""
    along = np.array([along[0], along[1], 0.0])
    across = np.cross(UP, along)
    tan = math.tan(math.radians(pitch))
    peak = wall_top + 0.15 + span * tan
    base = np.array([origin[0], origin[1], 0.0])
    for side in (-1, 1):
        S, T = np.meshgrid([0.0, 1.0], [-1.0, 1.0], indexing="ij")
        deck = base + across * side * ((span + eave) * S)[..., None] + along * (T * half_len)[..., None] + UP * (peak - (span + eave) * S * tan)[..., None]
        shell(out, deck, deck - UP * 0.2, M[mat])
    a, b = base - along * half_len + UP * (peak + 0.02), base + along * half_len + UP * (peak + 0.02)
    tube(out, [a, (a + b) / 2, b], [0.17, 0.19, 0.17], 8, M["snow"])
    return peak


def chimney(out, x, y, base, top, w=1.25, d=0.85, pots=3):
    """Hoher Backsteinschornstein mit ausladendem Kopf, Tonrohren und Schneehaube."""
    box(out, (x - w / 2, x + w / 2), (y - d / 2, y + d / 2), (base, top), M["brick"])
    box(out, (x - w / 2 - 0.08, x + w / 2 + 0.08), (y - d / 2 - 0.08, y + d / 2 + 0.08), (top - 0.75, top - 0.6), M["brick"])
    box(out, (x - w / 2 - 0.13, x + w / 2 + 0.13), (y - d / 2 - 0.13, y + d / 2 + 0.13), (top - 0.22, top), M["brick"])
    ball(out, (x, y, top + 0.03), (w / 2 + 0.12, d / 2 + 0.12, 0.13), M["snow"], 10)
    for k in range(pots):
        px = x + (k - (pots - 1) / 2) * w / pots
        tube(out, [(px, y, top), (px, y, top + 0.48)], [0.12, 0.1], 8, M["brick"])


def dormer(out, x, q, ridge_y, peak, tan, w=0.6):
    """Kleine Gaube mit spitzem Schieferhelm auf der vorderen Dachfläche, q ist der waagerechte Abstand ihrer Front vom First."""
    y, base = ridge_y - q, peak - q * tan
    box(out, (x - w, x + w), (y, y + 1.4), (base - 0.5, base + 1.15), M["slate"])
    face = Wall((x, y, base), (1, 0, 0))
    face.slab(out, (-w, w), (-0.3, 1.15), (0.0, 0.03), M["plaster"])
    window(out, face, 0, 0.5, 0.62, 0.8, stone=False, hood=False, sill=False)
    lathe(out, [((w + 0.22) * math.sqrt(2), 1.1), (0.35, 2.0), (0.0, 2.9)], (x, y + w + 0.05, base), 4, M["slate"], math.pi / 4)
    ball(out, (x, y + w + 0.05, base + 2.95), 0.07, M["gold"], 6)


def baluster_run(out, a, b, z, lanterns=()):
    """Steinbrüstung von a nach b (x, y) auf der Höhe z: Sockel, Baluster, Handlauf, Schnee obenauf."""
    a, b = np.array([*a, z], float), np.array([*b, z], float)
    length = np.linalg.norm(b - a)
    d = (b - a) / length
    side = np.cross(UP, d)
    for lo, hi, half in ((0.0, 0.12, 0.13), (0.78, 0.92, 0.15)):
        out.add([a + d * s + side * w + UP * h for s in (0, length) for w in (-half, half) for h in (lo, hi)], CUBE, M["stone"])
    for s in np.arange(0.2, length - 0.1, 0.3):
        p = a + d * s
        tube(out, [p + UP * 0.12, p + UP * 0.34, p + UP * 0.6, p + UP * 0.78], [0.05, 0.085, 0.05, 0.065], 6, M["stone"])
    for s in np.arange(0.5, length, 1.0):
        ball(out, a + d * s + UP * 0.95, d * 0.55 + side * 0.17 + UP * 0.07, M["snow"], 8)


def post(out, x, y, z, high=1.05, globe=True):
    """Pfeiler der Brüstung, auf Wunsch mit einer leuchtenden Kugel."""
    box(out, (x - 0.22, x + 0.22), (y - 0.22, y + 0.22), (z - 0.2, z + high), M["stone"])
    box(out, (x - 0.28, x + 0.28), (y - 0.28, y + 0.28), (z + high, z + high + 0.1), M["stone"])
    if globe:
        tube(out, [(x, y, z + high + 0.1), (x, y, z + high + 0.42)], [0.04, 0.03], 6, M["iron"])
        ball(out, (x, y, z + high + 0.6), 0.2, M["globe"], 12)
        ball(out, (x, y, z + high + 0.8), (0.14, 0.14, 0.05), M["snow"], 8)
    else:
        ball(out, (x, y, z + high + 0.13), (0.3, 0.3, 0.1), M["snow"], 8)


# ---------------------------------------------------------------- Die Villa
def villa():
    """Liefert das Netz und die Stellen der warmen Lichter (Ort, Stärke, Reichweite)."""
    out, lights = Mesh(), []
    tan_a, tan_b = math.tan(math.radians(A_PITCH)), math.tan(math.radians(B_PITCH))

    # Baukörper: Querflügel und Längsflügel, Sockel aus Sandstein, Gurt- und Traufgesims
    for x, y in (((AX0, AX1), (AY0, AY1)), ((AX1, BX1), (BY0, BY1))):
        box(out, x, y, (-2.0, EAVE), M["plaster"])
        band(out, x, y, (-2.0, PLINTH), 0.07, M["stone"])
        band(out, x, y, (FLOOR2 - 0.1, FLOOR2 + 0.1), 0.06, M["stone"])
        band(out, x, y, (EAVE - 0.22, EAVE), 0.13, M["stone"])
    for cx, cy, sx, sy in ((AX0, AY0, -1, -1), (AX1, AY0, 1, -1), (AX0, AY1, -1, 1), (BX1, BY1, 1, 1)):
        quoins(out, cx, cy, sx, sy, PLINTH, EAVE - 0.22)

    # Querflügel: vorn der Treppengiebel mit dreiteiligem Fenster, links und hinten einfache Fensterachsen
    front_a = Wall((A_MID, AY0, 0), (1, 0, 0))
    for u in (-1.3, 0.0, 1.3):
        window(out, front_a, u, 2.75, 1.0, 2.1, hood=False)
    front_a.slab(out, (-2.1, 2.1), (3.97, 4.09), (0.0, 0.2), M["stone"])
    snowcap(out, front_a, 0, 4.09, 4.2, 0.1, 0.1, 0.06)
    for u in (-1.75, 1.75):
        window(out, front_a, u, 6.05, 1.2, 2.0)
    stepped_gable(out, front_a, (AX1 - AX0) / 2, EAVE, A_PITCH, wins=[(-0.62, 9.7, 0.8, 1.5, "pane"), (0.62, 9.7, 0.8, 1.5, "pane"), (0.0, 12.25, 0.62, 0.95, "dim")], vane=True)
    back_a = Wall((A_MID, AY1, 0), (-1, 0, 0))
    stepped_gable(out, back_a, (AX1 - AX0) / 2, EAVE, A_PITCH, wins=[(0.0, 9.7, 0.9, 1.5, "dim")])
    left_a = Wall((AX0, (AY0 + AY1) / 2, 0), (0, -1, 0))
    for i, u in enumerate((-4.6, -1.5, 1.6, 4.7)):
        window(out, left_a, u, 2.75, 1.1, 2.1, "dim" if i == 1 else "pane")
        window(out, left_a, u, 6.05, 1.1, 2.0, "dark" if i == 2 else "pane")
    side_a = Wall((AX1, (AY0 + BY0) / 2, 0), (0, 1, 0))
    window(out, side_a, 0.0, 2.75, 0.8, 2.1)
    window(out, side_a, 0.0, 6.05, 0.8, 2.0, "dim")

    # Längsflügel: drei Fenstertüren zur Terrasse, darüber drei Fenster, in der Mitte das Zwerchhaus aus Sandstein
    front_b = Wall(((AX1 + BX1) / 2, BY0, 0), (1, 0, 0))
    for i, u in enumerate((-3.5, 0.0, 3.5)):
        window(out, front_b, u, 2.5, 1.35, 2.8, bars=(1, 3), sill=False)
        window(out, front_b, u, 6.05, 1.2, 2.0, "dim" if i == 2 else "pane")
        lights.append(((front_b.org[0] + u, -1.6, 3.4), 70, 9))
    back_b = Wall(((AX0 + BX1) / 2, BY1, 0), (-1, 0, 0))
    for i, u in enumerate(np.arange(-8.0, 8.1, 3.2)):
        window(out, back_b, u, 2.75, 1.1, 2.1, "dark" if i % 3 == 1 else "pane")
        window(out, back_b, u, 6.05, 1.1, 2.0, "dim" if i % 2 else "pane")
    zx, zw, ztop = front_b.org[0], 1.75, 10.5
    box(out, (zx - zw, zx + zw), (BY0 - 0.14, BY0 + 3.2), (EAVE - 0.3, ztop), M["plaster"])
    zwerch = Wall((zx, BY0 - 0.14, 0), (1, 0, 0))
    for sx in (-1, 1):
        zwerch.slab(out, (sx * (zw - 0.32), sx * zw), (EAVE - 0.22, ztop), (0.0, 0.05), M["stone"])
        window(out, zwerch, sx * 0.55, 9.15, 0.72, 1.5, hood=False)
    zwerch.slab(out, (-zw, zw), (10.1, 10.24), (0.0, 0.12), M["stone"])
    stepped_gable(out, zwerch, zw, ztop - 0.25, 56.0, steps=2, thick=0.4, wins=[(0.0, 11.3, 0.5, 0.7, "dim")])
    zpeak = ztop - 0.1 + zw * math.tan(math.radians(56.0))
    zback = B_MID - (PEAK - zpeak) / tan_b + 0.4
    prism(out, [(zx - zw - 0.1, BY0 + 0.2, ztop - 0.25), (zx + zw + 0.1, BY0 + 0.2, ztop - 0.25), (zx, BY0 + 0.2, zpeak),
                (zx - zw - 0.1, zback, ztop - 0.25), (zx + zw + 0.1, zback, ztop - 0.25), (zx, zback, zpeak)], M["slate"])

    # Dächer: Querflügel mit First nach hinten, Längsflügel mit First zum Turm, beide zwischen Treppengiebeln
    roof(out, (A_MID, (AY0 + AY1) / 2), (0, 1), (AY1 - AY0) / 2 - 0.3, (AX1 - AX0) / 2, EAVE, A_PITCH)
    roof(out, ((A_MID + BX1) / 2, B_MID), (1, 0), (BX1 - A_MID) / 2 - 0.15, (BY1 - BY0) / 2, EAVE, B_PITCH)
    end_b = Wall((BX1, B_MID, 0), (0, 1, 0))
    stepped_gable(out, end_b, (BY1 - BY0) / 2, EAVE, B_PITCH, wins=[(2.6, 9.6, 0.8, 1.4, "dim")])
    for x in (-9.3, -1.75):
        dormer(out, x, 3.3, B_MID, PEAK, tan_b)
    chimney(out, AX1 + 0.3, B_MID + 1.7, EAVE, PEAK + 3.1, 1.5, 0.95)
    chimney(out, -2.6, B_MID + 1.2, EAVE, PEAK + 2.3, 1.1, 0.8, 2)
    chimney(out, A_MID - 1.9, 7.5, EAVE, PEAK + 1.5, 1.1, 0.8, 2)

    # Treppentürmchen an der Rückseite: runder Schaft, spitzer Schieferkegel
    sc = (AX0 - 0.2, AY1 - 2.6, 0.0)
    lathe(out, [(1.55, -2.0), (1.55, 14.3), (1.72, 14.4), (1.72, 14.65)], sc, 16, M["plaster"])
    lathe(out, [(1.9, 14.6), (1.25, 16.3), (0.6, 18.6), (0.03, 21.2)], sc, 16, M["slate"])
    ball(out, (sc[0], sc[1], 21.3), 0.13, M["gold"], 8)
    for v in (5.2, 9.0, 12.4):
        box(out, (sc[0] - 1.6, sc[0] - 1.52), (sc[1] - 0.3, sc[1] + 0.3), (v - 0.6, v + 0.6), M["dim" if v > 6 else "pane"])

    # ---- Turm: Schaft aus hellem Putz mit Eckquadern, Kragfries, schiefergedeckte Turmstube, vier Ecktürmchen, Spitzhelm
    tx, ty = (TX0, TX1), (TY0, TY1)
    box(out, tx, ty, (-2.0, T_SHAFT + 0.5), M["plaster"])
    band(out, tx, ty, (-2.0, PLINTH), 0.07, M["stone"])
    for z in (4.65, 8.45, 11.75):
        band(out, tx, ty, (z - 0.09, z + 0.09), 0.06, M["stone"])
    for sx in (-1, 1):
        for sy in (-1, 1):
            quoins(out, TCX + sx * THW, TCY + sy * THW, sx, sy, PLINTH, T_SHAFT - 0.75)
    faces = [Wall((TCX, TY0, 0), (1, 0, 0)), Wall((TX1, TCY, 0), (0, 1, 0)), Wall((TCX, TY1, 0), (-1, 0, 0)), Wall((TX0, TCY, 0), (0, -1, 0))]
    front_t = faces[0]
    # Portal: Eichentür, Pfeiler, Sturz und ein Oberlicht, durch das zuerst das Licht fällt
    front_t.slab(out, (-0.7, 0.7), (PLINTH, 3.3), (0.0, 0.06), M["door"])
    front_t.slab(out, (-0.025, 0.025), (PLINTH, 3.3), (0.06, 0.09), M["iron"])
    for sx in (-1, 1):
        front_t.slab(out, (sx * 0.7, sx * 1.02), (PLINTH, 4.25), (0.0, 0.2), M["stone"])
    front_t.slab(out, (-1.12, 1.12), (3.3, 3.48), (0.0, 0.24), M["stone"])
    front_t.slab(out, (-0.7, 0.7), (3.48, 4.05), (0.0, 0.03), M["t0"])
    front_t.slab(out, (-0.025, 0.025), (3.48, 4.05), (0.03, 0.07), M["frame"])
    front_t.slab(out, (-1.2, 1.2), (4.05, 4.3), (0.0, 0.3), M["stone"])
    snowcap(out, front_t, 0, 4.3, 2.4, 0.15, 0.16, 0.09)
    for i, wall in enumerate(faces):
        if i:
            window(out, wall, 0.0, 2.9, 0.9, 1.8, "t0")
        window(out, wall, 0.0, 6.6, 1.0, 1.9, "t1")
        window(out, wall, 0.0, 10.05, 1.0, 1.8, "t2")
        for u in (-0.52, 0.52):
            window(out, wall, u, 13.3, 0.62, 1.35, "t3", hood=False)
        wall.slab(out, (-1.05, 1.05), (14.15, 14.27), (0.0, 0.17), M["stone"])
        # Kragfries: Konsolen unter einem Band aus Sandstein
        for u in np.arange(-THW + 0.75, THW - 0.7, 0.62):
            wall.slab(out, (u - 0.15, u + 0.15), (T_SHAFT - 0.15, T_SHAFT + 0.45), (0.0, 0.2), M["stone"])
            wall.slab(out, (u - 0.15, u + 0.15), (T_SHAFT - 0.5, T_SHAFT - 0.15), (0.0, 0.1), M["stone"])
    band(out, tx, ty, (T_SHAFT + 0.45, T_ROOM0), 0.24, M["stone"])
    band(out, tx, ty, (T_ROOM0, T_ROOM1), 0.25, M["slate"])
    band(out, tx, ty, (T_ROOM1, T_ROOM1 + 0.14), 0.4, M["slate"])
    rooms = [Wall((TCX, TCY - ROOM_HW, 0), (1, 0, 0)), Wall((TCX + ROOM_HW, TCY, 0), (0, 1, 0)), Wall((TCX, TCY + ROOM_HW, 0), (-1, 0, 0)), Wall((TCX - ROOM_HW, TCY, 0), (0, -1, 0))]
    for wall in rooms:
        for u in (-0.95, 0.95):
            window(out, wall, u, T_ROOM0 + 1.6, 0.78, 1.45, "top", stone=False, hood=False, sill=False)
        # Giebelchen zwischen den Ecktürmchen, sein Dach läuft in den Helm
        z0 = T_ROOM1 + 0.14
        prism(out, [wall.at(-1.42, z0, 0.1), wall.at(1.42, z0, 0.1), wall.at(0, z0 + 2.6, 0.1), wall.at(-1.42, z0, -2.5), wall.at(1.42, z0, -2.5), wall.at(0, z0 + 2.6, -2.5)], M["slate"])
        out.add([wall.at(-1.2, z0 + 0.06, 0.13), wall.at(1.2, z0 + 0.06, 0.13), wall.at(0, z0 + 2.25, 0.13)], [[0, 1, 2]], M["plaster"])
        wall.slab(out, (-0.26, 0.26), (z0 + 0.45, z0 + 1.2), (0.13, 0.16), M["top"])
    # Helm: unten ein flacher Aufschiebling über der quadratischen Stube, darüber die achtseitige Spitze
    top = (TCX, TCY, T_ROOM1)
    lathe(out, [((ROOM_HW + 0.42) * math.sqrt(2), 0.12), (2.0 * math.sqrt(2), 1.55)], top, 4, M["slate"], math.pi / 4)
    lathe(out, [(2.62, 0.85), (2.1, 2.3), (1.6, 4.3), (0.74, 9.2), (0.05, SPIRE - T_ROOM1)], top, 8, M["slate"], math.pi / 8)
    for k in range(4):  # kleine Luken auf halber Höhe des Helms
        a = k * math.pi / 2
        c = np.array([TCX + 1.22 * math.cos(a), TCY + 1.22 * math.sin(a), T_ROOM1 + 5.3])
        lathe(out, [(0.36, -0.1), (0.36, 0.55), (0.0, 1.25)], c, 4, M["slate"], a + math.pi / 4)
    ball(out, (TCX, TCY, SPIRE + 0.2), 0.3, M["gold"], 12)
    tube(out, [(TCX, TCY, SPIRE), (TCX, TCY, SPIRE + 2.6)], [0.035, 0.022], 6, M["gold"])
    ball(out, (TCX, TCY, SPIRE + 1.25), 0.12, M["gold"], 8)
    out.add([(TCX, TCY, SPIRE + 1.9), (TCX + 0.95, TCY, SPIRE + 2.12), (TCX + 0.66, TCY, SPIRE + 1.9), (TCX + 0.95, TCY, SPIRE + 1.68)], [[0, 1, 2], [0, 2, 3]], M["gold"])
    # Ecktürmchen: Konsole aus Sandstein, achtseitiger Schieferschaft mit Lichtschlitzen, Kegelhelm mit Knauf
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = (TCX + sx * ROOM_HW, TCY + sy * ROOM_HW, 0.0)
            lathe(out, [(0.05, T_SHAFT - 2.0), (0.34, T_SHAFT - 1.55), (0.34, T_SHAFT - 1.35), (0.62, T_SHAFT - 0.75), (0.62, T_SHAFT - 0.55), (0.9, T_SHAFT + 0.1),
                        (1.04, T_SHAFT + 0.45), (1.04, T_ROOM0 + 0.1)], c, 8, M["stone"], math.pi / 8)
            lathe(out, [(0.98, T_ROOM0 + 0.1), (0.98, T_ROOM1 + 0.55), (1.2, T_ROOM1 + 0.6), (1.2, T_ROOM1 + 0.72)], c, 8, M["slate"], math.pi / 8)
            lathe(out, [(1.26, T_ROOM1 + 0.7), (0.74, T_ROOM1 + 2.0), (0.4, T_ROOM1 + 3.8), (0.03, T_ROOM1 + 6.3)], c, 8, M["slate"], math.pi / 8)
            ball(out, (c[0], c[1], T_ROOM1 + 6.4), 0.13, M["gold"], 8)
            tube(out, [(c[0], c[1], T_ROOM1 + 6.3), (c[0], c[1], T_ROOM1 + 7.0)], [0.02, 0.012], 5, M["gold"])
            box(out, (c[0] + sx * 0.88, c[0] + sx * 0.93), (c[1] - 0.14, c[1] + 0.14), (T_ROOM0 + 1.1, T_ROOM0 + 2.1), M["top"])
            box(out, (c[0] - 0.14, c[0] + 0.14), (c[1] + sy * 0.88, c[1] + sy * 0.93), (T_ROOM0 + 1.1, T_ROOM0 + 2.1), M["top"])
    # Freitreppe vor dem Portal, zwei Laternenpfeiler
    for k in range(5):
        box(out, (TCX - 1.9, TCX + 1.9), (TY0 - 1.3 - 0.36 * (k + 1), TY0), (-2.0, PLINTH - 0.2 * k), M["stone"])
        ball(out, (TCX, TY0 - 1.3 - 0.36 * k - 0.18, PLINTH - 0.2 * k), (1.85, 0.2, 0.05), M["snow"], 8)
    for sx in (-1, 1):
        post(out, TCX + sx * 1.68, TY0 - 1.05, PLINTH, 0.95)
        lights.append(((TCX + sx * 1.68, TY0 - 1.25, PLINTH + 1.6), 55, 9))

    # ---- Fachwerkflügel rechts vom Turm: unten verputzt, oben Fachwerk, auf dem First ein kleiner Dachreiter
    wx, wy = (WX0, WX1), (WY0, WY1)
    box(out, wx, wy, (-2.0, W_FLOOR), M["plaster"])
    band(out, wx, wy, (-2.0, PLINTH - 0.3), 0.06, M["stone"])
    box(out, (WX0, WX1 + 0.14), (WY0 - 0.14, WY1 + 0.14), (W_FLOOR, W_EAVE), M["infill"])
    wmid = (WX0 + WX1) / 2
    front_w = Wall((wmid, WY0, 0), (1, 0, 0))
    for i, u in enumerate((-3.1, 0.0, 3.1)):
        window(out, front_w, u, 1.95, 0.95, 1.4, "dim" if i == 1 else "pane", hood=False)
    upper = Wall((wmid, WY0 - 0.14, 0), (1, 0, 0))
    end_w = Wall((WX1 + 0.14, (WY0 + WY1) / 2, 0), (0, 1, 0))
    for wall, half, wins in ((upper, (WX1 - WX0) / 2 + 0.07, (-3.4, -1.15, 1.15, 3.4)), (end_w, (WY1 - WY0) / 2 + 0.14, (-2.0, 2.0))):
        T, D = 0.2, 0.07
        wall.slab(out, (-half, half), (W_FLOOR - 0.12, W_FLOOR + T), (0, D + 0.04), M["timber"])
        wall.slab(out, (-half, half), (W_EAVE - T, W_EAVE), (0, D), M["timber"])
        sill, head = W_FLOOR + 1.0, W_EAVE - 0.55
        wall.slab(out, (-half, half), (sill - 0.07, sill + 0.07), (0, D * 0.9), M["timber"])
        edges = [-half + T / 2, half - T / 2]
        for i, u in enumerate(wins):
            window(out, wall, u, (sill + head) / 2 + 0.04, 0.85, head - sill - 0.25, "pane" if i % 3 else "dim", stone=False, hood=False)
            edges += [u - 0.62, u + 0.62]
        edges = sorted(edges)
        for u in edges:
            wall.slab(out, (u - T / 2, u + T / 2), (W_FLOOR + T, W_EAVE - T), (0, D), M["timber"])
        for a, b in zip(edges[:-1], edges[1:]):
            if b - a > 0.9 and not any(abs((a + b) / 2 - u) < 0.5 for u in wins):
                lean = 1 if (a + b) / 2 < 0 else -1
                lo, hi = (a + T / 2, b - T / 2)[::lean]
                beam(out, wall, (lo, W_FLOOR + T), (hi, W_EAVE - T), 0.15, D * 0.8, M["timber"])
    wpitch, wspan = 48.0, (WY1 - WY0) / 2 + 0.14
    wpeak = roof(out, (wmid + 0.07, (WY0 + WY1) / 2), (1, 0), (WX1 - WX0) / 2 + 0.45, wspan, W_EAVE, wpitch, 0.4)
    tri = [end_w.at(-wspan, W_EAVE, -0.02), end_w.at(wspan, W_EAVE, -0.02), end_w.at(0, wpeak - 0.1, -0.02)]
    out.add(tri, [[0, 1, 2]], M["infill"])
    for sx in (-1, 1):
        beam(out, end_w, (sx * wspan, W_EAVE + 0.05), (0, wpeak - 0.2), 0.22, 0.07, M["timber"])
    end_w.slab(out, (-0.1, 0.1), (W_EAVE, wpeak - 0.4), (0, 0.06), M["timber"])
    end_w.slab(out, (-wspan * 0.55, wspan * 0.55), (W_EAVE + 1.75, W_EAVE + 1.93), (0, 0.06), M["timber"])
    window(out, end_w, 0.0, W_EAVE + 0.95, 0.7, 0.9, "dim", stone=False, hood=False)
    rider = (wmid, (WY0 + WY1) / 2, wpeak)
    lathe(out, [(0.62, -0.9), (0.62, 1.1), (0.75, 1.15)], rider, 4, M["slate"], math.pi / 4)
    lathe(out, [(0.95, 1.1), (0.4, 1.9), (0.0, 3.5)], rider, 4, M["slate"], math.pi / 4)
    ball(out, (rider[0], rider[1], wpeak + 3.6), 0.1, M["gold"], 8)
    chimney(out, WX1 - 2.2, (WY0 + WY1) / 2 + 1.6, W_EAVE, wpeak + 1.3, 0.9, 0.7, 2)

    # ---- Terrasse vor dem Längsflügel: Stützmauer, Brüstung, Freitreppe in der Mitte, Laternen auf den Pfeilern
    box(out, (AX1, BX1), (TERRACE_Y, BY0), (-2.0, PLINTH - 0.02), M["stone"])
    box(out, (AX1 + 0.1, BX1 - 0.1), (TERRACE_Y + 0.25, BY0 - 0.08), (PLINTH - 0.02, PLINTH + 0.07), M["snow"])
    sx0, sx1 = zx - 1.7, zx + 1.7
    baluster_run(out, (AX1, TERRACE_Y + 0.12), (sx0, TERRACE_Y + 0.12), PLINTH)
    baluster_run(out, (sx1, TERRACE_Y + 0.12), (BX1, TERRACE_Y + 0.12), PLINTH)
    baluster_run(out, (AX1 + 0.12, TERRACE_Y), (AX1 + 0.12, AY0), PLINTH)
    baluster_run(out, (BX1 - 0.12, TERRACE_Y), (BX1 - 0.12, TY0), PLINTH)
    for x, globe in ((AX1 + 0.12, False), (sx0, True), (sx1, True), (BX1 - 0.12, False)):
        post(out, x, TERRACE_Y + 0.12, PLINTH, 1.05, globe)
        if globe:
            lights.append(((x, TERRACE_Y - 0.1, PLINTH + 1.75), 60, 10))
    for k in range(6):
        box(out, (sx0 + 0.22, sx1 - 0.22), (TERRACE_Y - 0.36 * (k + 1), TERRACE_Y + 0.3), (-2.0, PLINTH - 0.167 * k), M["stone"])
        ball(out, (zx, TERRACE_Y - 0.36 * k - 0.18, PLINTH - 0.167 * k), (1.45, 0.2, 0.05), M["snow"], 8)
    return out, lights


villa_mesh, villa_spots = villa()
place(villa_mesh.build("Villa", VILLA_MATS, SMOOTH))
warm_lights = []
for p, energy, far in villa_spots:
    light = lamp(p, energy, radius=0.3, reach=far)
    light.data.use_shadow = not DRAFT
    warm_lights.append((light, energy))

# Licht hinter den Turmfenstern: ein Leuchtpunkt je Stufe, der mit dem Fenster angeht und den Schnee davor wärmt
stair_lamps = []
for z in (3.2, 6.6, 10.05, 13.3, T_ROOM0 + 1.6):
    light = lamp((TCX, TY0 - 1.0, z), 0, (1.0, 0.6, 0.25), 0.5, 12)
    light.data.use_shadow = False
    stair_lamps.append(light)


# ---------------------------------------------------------------- Gelände: die Kuppe des Gaisbergs, das Tal mit der Altstadt, der Burgberg
BURG = (-48.0, -330.0)  # Mitte des Burgbergs
VALLEY, BURG_TOP = -44.0, -9.0


def ground(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    d = np.hypot((x + 5) / 1.3, y - 3)
    hill = VALLEY * smooth(62, 175, d) ** 1.12 - 1.3 * smooth(8, 62, d)  # Kuppe: oben fast flach, dann fällt der Hang zur Stadt
    castle = (BURG_TOP - VALLEY) * (1 - smooth(30, 90, np.hypot(x - BURG[0], y - BURG[1])))
    far = 135 * smooth(210, 950, y) ** 1.3 * (0.75 + 0.25 * np.sin(x * 0.004 + 0.6)) + 30 * smooth(180, 420, np.abs(x)) * smooth(-150, 150, y)
    lumps = (0.5 * np.sin(x * 0.045 + 1.9 * np.sin(0.021 * y)) * np.sin(y * 0.038 + 1 + 1.7 * np.sin(0.027 * x))
             + 0.07 * np.sin(x * 0.7 + 2.1 * np.sin(0.23 * y)) * np.sin(y * 0.6 + 1.6 * np.sin(0.29 * x)))
    return np.maximum(castle + VALLEY, hill) + far + lumps * smooth(30, 80, d) * smooth(26, 40, np.hypot(x - BURG[0], y - BURG[1]))


def build_ground():
    near = np.arange(-70, 70.01, 0.7)
    gx = np.concatenate([np.linspace(-620, -290, 12), np.arange(-280, -72, 4.0), near, np.arange(74, 281, 4.0), np.linspace(290, 620, 12)])
    gy = np.concatenate([np.linspace(-700, -480, 8), np.arange(-470, -112, 3.0), np.arange(-110, 60.01, 0.7), np.arange(64, 300, 4.0), np.linspace(310, 1000, 30)])
    X, Y = np.meshgrid(gx, gy)
    terrain = Mesh()
    idx = np.arange(X.size).reshape(X.shape)
    terrain.add(np.stack([X, Y, ground(X, Y)], -1), np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4))
    place(terrain.build("Boden", [SNOW], (0,)))


build_ground()

# ---------------------------------------------------------------- Kamera
# Im Querformat steht der Turm links der Mitte, rechts bleibt Platz für den Gruß. Im Hochformat zeigen schmale Handys nur
# die mittleren zwei Drittel der Breite: Die Kamera steht weiter weg und mittig vor dem Turm, das Motiv bleibt im unteren Teil.
CAM_END = ((-6.5, -77.0, 0.6), (-6.5, 0.0, 29.0), 27.0) if tall else ((16.0, -56.0, 0.5), (16.5, 0.0, 19.5), 25.0)
if os.environ.get("KOENIGSTEIN_BLICK"):  # "x,y,z,zielx,ziely,zielz,brennweite" ersetzt die Schlusskamera
    _v = [float(x) for x in os.environ["KOENIGSTEIN_BLICK"].split(",")]
    CAM_END = (tuple(_v[:3]), tuple(_v[3:6]), _v[6])
END, AIM_END, LENS = Vector(CAM_END[0]), Vector(CAM_END[1]), CAM_END[2]
START = Vector((-6.0, -428.0, 24.0))
# Der Flug: an der Burg vorbei, tief über die Dächer der Altstadt, dann die Auffahrt hinauf auf die Kuppe
KEYS = [(0.0, tuple(START)), (0.25, (9.0, -330.0, 7.0)), (0.5, (8.0, -235.0, -12.0)), (0.75, (17.0, -140.0, -8.0)),
        (0.9, ((END.x + 17.0) / 2, END.y - 30.0, 1.6)), (1.0, tuple(END))]
PATH = np.array([spline(KEYS, t) for t in np.linspace(0, 1, 200)])


def drive_x(y):
    """Mitte der Auffahrt: Sie läuft vom Portal im Bogen den Hang hinunter zur Stadt."""
    return TCX + 0.0028 * np.minimum(np.asarray(y, float) + 6, 0) ** 2


# ---------------------------------------------------------------- Laternen an der Auffahrt
def lantern_post():
    out = Mesh()
    tube(out, [(0, 0, -0.4), (0, 0, 0.5), (0, 0, 2.7)], [0.085, 0.05, 0.04], 8, 0)
    ball(out, (0, 0, 0.55), (0.1, 0.1, 0.06), 0, 8)
    lathe(out, [(0.05, 2.7), (0.2, 2.82), (0.2, 2.86)], (0, 0, 0), 8, 0)
    ball(out, (0, 0, 3.08), 0.22, 1, 12)
    lathe(out, [(0.24, 3.26), (0.1, 3.4), (0.0, 3.52)], (0, 0, 0), 8, 0)
    ball(out, (0, 0, 3.36), (0.2, 0.2, 0.06), 2, 8)
    return out.build("Laterne", [IRON, GLOBE, SNOW], (1, 2))


post_mesh = lantern_post()
post_lights = []
for i, y in enumerate((-15.0, -29.0, -86.0, -101.0, -116.0, -131.0, -146.0, -161.0)):
    for side in (-1, 1):
        if y > -40 and y < -20 and side == (-1 if tall else 1):
            continue  # stünde von der Schlusskamera aus mitten vor dem Portal
        x = float(drive_x(y)) + side * (3.4 if y < -40 else 4.6)
        z = float(ground(x, y))
        place(post_mesh, (x, y, z - 0.05))
        light = lamp((x, y, z + 3.05), 190 if y > -40 else 260, (1.0, 0.62, 0.28), 0.25, 22)
        light.data.use_shadow = y > -40 and not DRAFT
        post_lights.append((light, light.data.energy))

# ---------------------------------------------------------------- Burgruine: Bergfried, Mauern des Palas mit leeren Fenstern, Rondelle
RUIN = snowy("Burgmauer", (0.2, 0.17, 0.14), (0.43, 0.37, 0.3), 0.95, 1.2, 2.6, bump=1.0, stretch=(1, 1, 2.6))
RUIN_SLATE = slate("Burgschiefer", 0.9, 1.02)


def castle():
    out = Mesh()
    r = np.random.default_rng(7)
    bx, by, z0 = BURG[0], BURG[1], BURG_TOP

    def run(a, b, high, thick=1.9, rows=(), ragged=1.6, step=2.6, deep=12.0):
        """Mauerzug von a nach b (x, y um die Burgmitte). rows: (Unterkante, Oberkante) der Fensterreihen, jede zweite Achse ist offen."""
        a, b = np.array(a, float) + (bx, by), np.array(b, float) + (bx, by)
        length = np.linalg.norm(b - a)
        d = (b - a) / length
        side = np.array([-d[1], d[0]]) * thick / 2
        n = max(2, int(round(length / step)))
        for i in range(n):
            s0, s1 = length * i / n, length * (i + 1) / n + 0.02
            top = z0 + high + r.uniform(-ragged, 0.35 * ragged)
            spans = [(z0 - deep, top)]
            if i % 2 and 0 < i < n - 1:
                spans, low = [], z0 - deep
                for lo, hi in rows:
                    if z0 + hi + 0.8 < top:
                        spans.append((low, z0 + lo))
                        low = z0 + hi
                spans.append((low, top))
            for lo, hi in spans:
                out.add([(*(a + d * s + side * t), z) for s in (s0, s1) for t in (-1, 1) for z in (lo, hi)], CUBE, 0)

    # Ringmauer und drei Rondelle
    ring = [(-36, -20), (-33, 14), (-14, 31), (15, 29), (31, 9), (32, -17), (11, -30), (-15, -32)]
    for i, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1])):
        run(p, q, 6.0 + 2.0 * math.sin(i * 1.9), 2.2, ragged=1.2)
    for (x, y), rad, high in (((31, 9), 7.5, 5.5), ((-33, 14), 8.0, 8.5), ((11, -30), 7.5, 5.0)):
        lathe(out, [(rad + 2.6, -16), (rad + 0.7, -2), (rad, high), (rad + 0.4, high + 0.25), (rad + 0.4, high + 0.6), (rad - 0.9, high + 0.6), (rad - 0.9, high + 0.1), (0, high + 0.1)],
              (bx + x, by + y, z0), 18, 0)
        for k in range(18):  # Zinnen, einige fehlen
            if r.random() < 0.72:
                a = (k + 0.5) * 2 * math.pi / 18
                c, s_ = math.cos(a), math.sin(a)
                m = np.array([bx + x + c * (rad - 0.25), by + y + s_ * (rad - 0.25)])
                out.add([(*(m + np.array([c, s_]) * t + np.array([-s_, c]) * w), z0 + z) for t in (-0.6, 0.6) for w in (-0.85, 0.85) for z in (high + 0.5, high + 1.5 + r.uniform(-0.4, 0.3))], CUBE, 0)
    # Palas: hohe Mauern mit zwei Reihen leerer Fenster, eine Ecke ist eingestürzt
    hall = [(-20, -6), (-20, 13), (6, 13), (6, -6)]
    rows = ((3.0, 6.2), (9.0, 12.4))
    run(hall[0], hall[1], 16.5, 1.7, rows, 2.2)
    run(hall[1], hall[2], 18.0, 1.7, rows, 2.4)
    run(hall[2], hall[3], 13.0, 1.7, rows, 3.0)
    run(hall[3], (-9, -6), 9.0, 1.7, rows[:1], 3.2)
    run((16, -8), (16, 14), 12.0, 1.7, rows[:1], 3.0)
    run((6, 13), (16, 14), 14.0, 1.7, rows, 2.5)
    # Bergfried: quadratisch, oben schlanker, mit flachem Schieferhelm
    kx, ky = bx - 4.0, by - 14.0
    box(out, (kx - 4.3, kx + 4.3), (ky - 4.3, ky + 4.3), (z0 - 12, z0 + 23.0), 0)
    box(out, (kx - 4.6, kx + 4.6), (ky - 4.6, ky + 4.6), (z0 + 22.4, z0 + 23.2), 0)
    box(out, (kx - 3.3, kx + 3.3), (ky - 3.3, ky + 3.3), (z0 + 23.0, z0 + 29.5), 0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(out, (kx + sx * 3.4, kx + sx * 2.2), (ky + sy * 3.4, ky + sy * 2.2), (z0 + 29.5, z0 + 30.6), 0)
    lathe(out, [(4.3, 29.6), (1.6, 31.6), (0.0, 34.4)], (kx, ky, z0), 4, 1, math.pi / 4)
    tube(out, [(kx, ky, z0 + 34.2), (kx, ky, z0 + 37.4)], [0.07, 0.04], 5, 2)
    for z in (9.0, 15.5, 25.6):
        for sx, sy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            h = 4.33 if z < 23 else 3.33
            box(out, (kx + sx * h - 0.03 - abs(sy) * 0.4, kx + sx * h + 0.03 + abs(sy) * 0.4), (ky + sy * h - 0.03 - abs(sx) * 0.4, ky + sy * h + 0.03 + abs(sx) * 0.4), (z0 + z, z0 + z + 1.7), 3)
    return out.build("Burg", [RUIN, RUIN_SLATE, IRON, DARK_PANE], ()), (kx, ky)


castle_lights = []
if ONLY != "villa":
    castle_mesh, KEEP = castle()
    place(castle_mesh)
    # Die Ruine wird von unten warm angestrahlt
    for loc, at, energy, cone in (((KEEP[0] + 17, KEEP[1] - 2, BURG_TOP + 0.8), (KEEP[0], KEEP[1], BURG_TOP + 19), 40000, 62),  # Bergfried von Osten
                                  ((KEEP[0] + 2, KEEP[1] - 13, BURG_TOP + 0.8), (KEEP[0], KEEP[1], BURG_TOP + 20), 30000, 66),  # Bergfried von Süden
                                  ((BURG[0] + 24, BURG[1] + 2, BURG_TOP + 0.8), (BURG[0] + 9, BURG[1] + 6, BURG_TOP + 9), 26000, 95),  # Palas von Osten
                                  ((BURG[0] - 8, BURG[1] + 3, BURG_TOP + 0.8), (BURG[0] - 8, BURG[1] + 13, BURG_TOP + 10), 9000, 110),  # Palas von innen
                                  ((BURG[0] + 50, BURG[1] - 14, BURG_TOP - 12.0), (BURG[0] + 31, BURG[1] - 2, BURG_TOP + 2), 30000, 85),  # Ringmauer Ost
                                  ((BURG[0] + 4, BURG[1] - 52, BURG_TOP - 12.0), (BURG[0] + 4, BURG[1] - 30, BURG_TOP + 2), 30000, 85)):  # Ringmauer Süd
        light = spot(loc, at, energy, (1.0, 0.66, 0.36), cone, shadow=not DRAFT, reach=90, soft=1.0)
        castle_lights.append((light, energy))

# ---------------------------------------------------------------- Altstadt im Tal: Putzhäuser mit steilen Schieferdächern, die Kirche mit welscher Haube
TOWN_SLATE = slate("Stadtschiefer", 0.92, 1.05)
PANE_FAR = window_glow("Fenster fern", 6.5, (1.0, 0.4, 0.08), (1.0, 0.74, 0.34), 0.45)
SPARK = plain("Straßenlicht", (1.0, 0.66, 0.3), 1, 0, 50)
TOWN_PLASTER = [snowy(f"Stadtputz {i}", dark, light, 1.3, 1.6, 2.5) for i, (dark, light) in enumerate((
    ((0.5, 0.46, 0.38), (0.66, 0.62, 0.52)), ((0.5, 0.4, 0.22), (0.64, 0.52, 0.3)), ((0.42, 0.27, 0.22), (0.56, 0.37, 0.3)),
    ((0.3, 0.36, 0.38), (0.42, 0.48, 0.5)), ((0.52, 0.5, 0.46), (0.68, 0.66, 0.6)), ((0.4, 0.42, 0.3), (0.52, 0.55, 0.4))))]


def townhouse(seed, w, d, floors):
    """Giebelständiges Stadthaus um den Ursprung, Giebel nach -y und +y. Fenster leuchten zufällig."""
    r = np.random.default_rng(seed)
    out = Mesh()
    h = 2.8 * floors + 0.5
    box(out, (-w / 2, w / 2), (-d / 2, d / 2), (-9, h), 0)
    tan = math.tan(math.radians(r.uniform(48, 57)))
    peak, o = h + w / 2 * tan, 0.4
    prism(out, [(-w / 2 - o, -d / 2 - o, h - o * tan), (w / 2 + o, -d / 2 - o, h - o * tan), (0, -d / 2 - o, peak),
                (-w / 2 - o, d / 2 + o, h - o * tan), (w / 2 + o, d / 2 + o, h - o * tan), (0, d / 2 + o, peak)], 1)
    def pane(wall, u, v, ww, wh, lit):
        wall.slab(out, (u - ww / 2 - 0.09, u + ww / 2 + 0.09), (v - wh / 2 - 0.09, v + wh / 2 + 0.09), (0.0, 0.04), 6)
        wall.slab(out, (u - ww / 2, u + ww / 2), (v - wh / 2, v + wh / 2), (0.04, 0.06), 2 if lit else 3)
        wall.slab(out, (u - 0.03, u + 0.03), (v - wh / 2, v + wh / 2), (0.06, 0.08), 6)

    for sy in (-1, 1):
        gable = Wall((0, sy * d / 2, 0), (-sy, 0, 0))
        for f in range(floors):
            for u in np.linspace(-w / 2, w / 2, max(3, round(w / 2.2)) + 1)[1:-1]:
                pane(gable, u, 1.65 + 2.8 * f, 0.8, 1.2, r.random() < 0.62)
        attic = Wall((0, sy * (d / 2 + o), 0), (-sy, 0, 0))
        pane(attic, 0.0, h + 1.05, 0.7, 0.95, r.random() < 0.5)
    for sx in (-1, 1):
        eave = Wall((sx * w / 2, 0, 0), (0, sx, 0))
        for f in range(floors):
            for v in np.linspace(-d / 2, d / 2, max(3, round(d / 2.6)) + 1)[1:-1]:
                pane(eave, v, 1.65 + 2.8 * f, 0.8, 1.2, r.random() < 0.5)
    cx, cy = r.uniform(-w / 4, w / 4), r.uniform(-d / 4, d / 4)
    box(out, (cx - 0.4, cx + 0.4), (cy - 0.4, cy + 0.4), (h, peak - abs(cx) * tan + 1.1), 4)
    ball(out, (cx, cy, peak - abs(cx) * tan + 1.12), (0.5, 0.5, 0.14), 5, 8)
    return out.build(f"Stadthaus {seed}", [TOWN_PLASTER[seed % len(TOWN_PLASTER)], TOWN_SLATE, PANE_FAR, DARK_PANE, BRICK, SNOW, FRAME], (5,))


def church():
    """Stadtkirche: Schiff mit Schieferdach, Turm mit geschweifter Haube und Laterne."""
    out = Mesh()
    box(out, (-5, 5), (0, 22), (-9, 9), 0)
    prism(out, [(-5.5, -0.3, 8.6), (5.5, -0.3, 8.6), (0, -0.3, 15.2), (-5.5, 22.3, 8.6), (5.5, 22.3, 8.6), (0, 22.3, 15.2)], 1)
    box(out, (-3.1, 3.1), (-6.2, 0), (-9, 21.5), 0)
    box(out, (-3.3, 3.3), (-6.4, 0.2), (21.5, 22.0), 0)
    c = (0, -3.1, 0)
    lathe(out, [(4.7, 22.0), (4.2, 22.9), (3.2, 24.4), (2.9, 25.6), (2.6, 26.2), (1.25, 27.4), (1.25, 29.3), (1.7, 29.5), (1.5, 30.2), (0.75, 31.6), (0.3, 32.6), (0.0, 34.6)],
          c, 8, 1, math.pi / 8)
    ball(out, (0, -3.1, 34.7), 0.3, 6, 8)
    tube(out, [(0, -3.1, 34.7), (0, -3.1, 36.6)], [0.05, 0.04], 5, 6)
    tube(out, [(-0.55, -3.1, 36.0), (0.55, -3.1, 36.0)], [0.045, 0.045], 5, 6)
    for sx, sy in ((1, 0), (0, -1), (-1, 0)):
        x, y = sx * 3.1, -3.1 + sy * 3.1
        box(out, (x - 0.03 - abs(sy) * 0.55, x + 0.03 + abs(sy) * 0.55), (y - 0.03 - abs(sx) * 0.55, y + 0.03 + abs(sx) * 0.55), (17.2, 20.2), 2)
    box(out, (-0.8, 0.8), (-6.25, -6.2), (0.2, 3.6), 3)
    for sx in (-1, 1):
        for v in (3.5, 8.0, 12.5, 17.0):
            box(out, (sx * 5.0, sx * 5.05), (v - 0.7, v + 0.7), (2.2, 7.0), 2)
    return out.build("Kirche", [TOWN_PLASTER[4], TOWN_SLATE, PANE_FAR, DARK_PANE, BRICK, SNOW, GOLD], ())


CHURCH = (46.0, -236.0)
town, town_lights = [], []
if ONLY != "villa":
    place(church(), (*CHURCH, float(ground(*CHURCH))), (0, 0, -0.35))
    town.append((CHURCH[0] + 3, CHURCH[1] + 8, 15.0))
    houses = [townhouse(i, *size) for i, size in enumerate(((7.5, 10, 2), (8.5, 9, 3), (7, 11, 2), (9, 10, 3), (6.5, 9, 2), (8, 12, 3), (7.2, 9.5, 3), (9.5, 11, 2)))]
    # Gassen: Die Häuser stehen in Zeilen quer zum Flug, leicht gegeneinander verdreht
    lanes = [(-292, 0.0), (-268, 0.5), (-245, 0.2), (-222, 0.7), (-199, 0.35), (-178, 0.8)]
    for row, (lane_y, shift) in enumerate(lanes):
        for x in np.arange(-240 + shift * 12, 250, 11.5):
            x, y = x + rng.uniform(-1.5, 1.5), lane_y + 9 * math.sin(x * 0.021 + row) + rng.uniform(-2, 2)
            z = float(ground(x, y))
            if z > VALLEY + 9 or math.hypot(x - BURG[0], y - BURG[1]) < 70 or rng.random() < 0.12:
                continue
            if any(math.hypot(x - a, y - b) < c + 6.5 for a, b, c in town):
                continue
            if DRAFT and (abs(x) > 130 or rng.random() < 0.4):
                continue
            place(random.choice(houses), (x, y, z - 0.2), (0, 0, rng.uniform(-0.25, 0.25) + (math.pi / 2 if rng.random() < 0.25 else 0)))
            town.append((x, y, 6.5))
    dots = Mesh()
    for i, (x, y, radius) in enumerate(town):
        a = rng.uniform(0, 6.28)
        px, py = x + radius * 0.95 * math.cos(a), y + radius * 0.95 * math.sin(a)
        pz = float(ground(px, py))
        balls(dots, [(px, py, pz + 3.6)], 0.26, 0, 6)
        tube(dots, [(px, py, pz - 0.2), (px, py, pz + 3.4)], [0.06, 0.04], 4, 1)
        if i % 3 == 0:
            light = lamp((px, py, pz + 3.8), 1500, (1.0, 0.62, 0.28), 1.2, 30)
            light.data.use_shadow = False
            town_lights.append((light, 1500))
    place(dots.build("Straßenlichter", [SPARK, IRON], (0,)))
    print("Stadt:", len(town))

# ---------------------------------------------------------------- Park und Wald
FROST = plain("Raureif", (0.7, 0.8, 0.93), 0.6)


def bare_tree(seed, height, lean=(0.0, 0.0)):
    """Kahler Parkbaum, die feinen Zweige tragen Raureif."""
    r = np.random.default_rng(seed)
    out = Mesh()
    steps = np.linspace(0, 1, 6)
    trunk = np.stack([lean[0] * steps ** 2 + r.normal(0, 0.12, 6) * steps, lean[1] * steps ** 2 + r.normal(0, 0.12, 6) * steps,
                      -0.4 + steps * height * 0.62], -1)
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


# Alte Parkbäume rahmen die Villa: x, y, Höhe
PARK = [(-33.0, -9.0, 15.0), (-29.0, 12.0, 13.0), (-38.0, -30.0, 12.0), (27.0, 3.0, 13.5), (36.0, -14.0, 12.0), (-12.0, 24.0, 14.0), (20.0, 20.0, 13.0),
        (44.0, -36.0, 14.0), (-24.0, -50.0, 11.0), (52.0, 4.0, 12.0)]
park_trees = [bare_tree(500 + i * 13, 10.0, (rng.uniform(-0.8, 0.8), rng.uniform(-0.6, 0.6))).build(f"Parkbaum {i}", [BARK, FROST], (0, 1)) for i in range(2 if DRAFT else 4)]
for i, (x, y, height) in enumerate(PARK):
    place(park_trees[i % len(park_trees)], (x, y, float(ground(x, y))), (0, 0, rng.uniform(0, 6.28)), height / 10)

far_firs = [fir(10, 15, 9, 7, 0, 0.75, seed=i).build(f"Tanne fern {i}", [NEEDLE, SNOW, BARK], (1, 2)) for i in range(4)]
near_firs = [fir(10, 24, 11, 13, 9, 0.8, seed=20 + i).build(f"Tanne nah {i}", [NEEDLE, SNOW, BARK], (1, 2)) for i in range(4)]

if ONLY != "villa":
    tries = 14000 if DRAFT else 60000
    cx, cy = rng.uniform(-560, 560, tries), rng.uniform(-640, 900, tries)
    cz = ground(cx, cy)
    sizes = rng.uniform(0.8, 1.6, tries) * np.where(rng.random(tries) > 0.2, 1.0, 0.55)
    d_villa = np.hypot((cx + 5) / 1.3, cy - 3)
    d_burg = np.hypot(cx - BURG[0], cy - BURG[1])
    # Wald an den Hängen des Gaisbergs, am Burgberg und auf den Höhen dahinter. Frei bleiben Kuppe, Stadt, Burg und Auffahrt.
    keep = (d_villa > 66) & ((cz > VALLEY + 7) | (rng.random(tries) < 0.04)) & (d_burg > 43)
    keep &= (np.abs(cx - drive_x(cy)) > 7.5 + 2.5 * sizes) | (cy > -20)
    keep &= ~((cy < -40) & (d_villa < 120) & (np.abs(cx - (3 if tall else 12)) < 30 + 0.25 * (-40 - cy)) & (rng.random(tries) < 0.85))  # der Hang vor der Villa ist Wiese
    # Zwischen der Flugbahn der letzten Sekunden und der Villa steht gar keine Tanne, sonst verdeckt sie im Anflug das Haus
    _mid = (-2.0 if tall else 7.0) + (17.0 if tall else 10.0) * (-40 - cy) / 95
    keep &= ~((cy < -40) & (cy > -135) & (np.abs(cx - _mid) < 20))
    for a, b, radius in town:
        keep &= np.hypot(cx - a, cy - b) >= radius + 2.5 * sizes
    _gap = np.hypot(cx[:, None] - PATH[None, ::4, 0], cy[:, None] - PATH[None, ::4, 1])
    _over = PATH[::4, 2][np.argmin(_gap, axis=1)]
    keep &= (np.min(_gap, axis=1) > 3.4 * sizes + 4) | (_over > cz + 15 * sizes + 3)
    # Hinter der Villa bleiben die Tannen niedrig, damit der Himmel für das Feuerwerk frei ist
    behind = (cy > 0) & (d_villa < 150)
    sizes = np.where(behind, np.minimum(sizes, 0.95), sizes)
    spots, cells = [], {}
    for x, y, size in zip(cx[keep], cy[keep], sizes[keep]):
        gap = 3.6 if abs(x) < 200 and -460 < y < 260 else 6.0
        c = (int(x // 6), int(y // 6))
        if any(math.hypot(x - a, y - b) < gap for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b in cells.get((c[0] + i, c[1] + j), [])):
            continue
        cells.setdefault(c, []).append((x, y))
        spots.append((x, y, size))
    for x, y, size in spots:
        close = math.hypot(x - END.x, y - END.y) < 90 or np.min(np.hypot(x - PATH[:, 0], y - PATH[:, 1])) < 26
        place(random.choice(near_firs if close else far_firs), (x, y, float(ground(x, y)) - 0.25),
              (rng.normal(0, 0.025), rng.normal(0, 0.025), rng.uniform(0, 6.28)), (size * 0.92, size * 0.92, size * rng.uniform(0.95, 1.25)))
    print("Tannen:", len(spots))
# Tannengruppen am Rand der Kuppe: x, y, Größe
for x, y, size in ((-46.0, 2.0, 1.25), (-51.0, -12.0, 0.95), (-44.0, 18.0, 1.1), (33.0, 22.0, 1.15), (40.0, 12.0, 0.9), (-2.0, 34.0, 1.0), (10.0, 38.0, 1.2),
                   (-22.0, 36.0, 1.1), (47.0, -22.0, 1.3), (55.0, -40.0, 1.1), (-46.0, -42.0, 1.2), (-55.0, -62.0, 1.0), (24.0, 34.0, 0.95), (-34.0, 28.0, 0.9)):
    place(random.choice(near_firs), (x, y, float(ground(x, y)) - 0.2), (0, 0, rng.uniform(0, 6.28)), (size, size, size * rng.uniform(1.0, 1.2)))

# ---------------------------------------------------------------- Fußspuren zum Portal: Jemand ist durch den Schnee zum Turm gegangen
PRINT = plain("Fußspur", (0.3, 0.4, 0.62), 0.9)
steps_mesh = Mesh()
_from, _to = np.array([END.x + (9.0 if tall else -4.0), END.y + 3.0]), np.array([TCX + 0.2, TY0 - 3.6])
_n = int(np.linalg.norm(_to - _from) / 0.68)
for i in range(_n):
    s = i / (_n - 1)
    p = _from + (_to - _from) * s
    way = (_to - _from) / np.linalg.norm(_to - _from)
    side = np.array([-way[1], way[0]])
    p = p + side * (2.2 * math.sin(s * math.pi) * math.sin(s * 5.0) + (0.17 if i % 2 else -0.17)) + way * rng.uniform(-0.05, 0.05)
    turn = math.atan2(way[1], way[0]) + rng.uniform(-0.12, 0.12)
    c, s_ = math.cos(turn), math.sin(turn)
    one = Mesh()
    ball(one, (0, 0, 0), (0.17, 0.085, 0.03), 0, 8)
    v = one.v[0]
    steps_mesh.add(np.stack([v[:, 0] * c - v[:, 1] * s_ + p[0], v[:, 0] * s_ + v[:, 1] * c + p[1], v[:, 2] + float(ground(p[0], p[1])) + 0.012], -1), one.f, 0)
place(steps_mesh.build("Fußspuren", [PRINT], (0,))).visible_shadow = False

# ---------------------------------------------------------------- Feuerwerk hinter der Villa
# Orte als Blickwinkel von der Schlusskamera aus: Richtung gegen den Turm in Grad (negativ = links), Höhe und Halbmesser in Grad.
# Jede Bombe zündet bei SHOW + Takt und danach alle LOOP Bilder wieder. Die Takte liegen auf den Schlägen der Musik,
# die goldene Chrysantheme fällt mit Takt 78 auf THEME und steht genau hinter dem Spitzhelm.
FAR = 175.0  # Entfernung des Feuerwerks von der Schlusskamera in Metern
TOWER_AZ = math.degrees(math.atan2(TCX - END.x, TCY - END.y))


def burst(az, el, size):
    """Mitte, Halbmesser in Metern und Startplatz der Rakete."""
    c = np.array(END + toward(TOWER_AZ + az, el, FAR))
    return c, FAR * math.tan(math.radians(size)), (c[0] + rng.uniform(-6, 6), c[1] - 12 + rng.uniform(-6, 6), float(ground(c[0], c[1] - 12)))


GOLD_FIRE, PALE = (1.0, 0.66, 0.24), (0.6, 0.58, 0.56)
BIG = (0.4, 25.5, 10.5) if tall else (1.6, 27.0, 12.5)
# Takt, Art, Farbe, Richtung, Höhe, Halbmesser
BOMBS = [(78, "chrysantheme", GOLD_FIRE, *BIG), (78, "weide", "gold", BIG[0], BIG[1], BIG[2] * 0.8), (78, "paeonie", PALE, BIG[0], BIG[1], BIG[2] * 0.36)] + ([
    (3, "paeonie", "rot", -8.5, 22.0, 4.6), (18, "ring", "tuerkis", 7.5, 19.5, 4.2), (33, "paeonie", "violett", -5.0, 31.0, 4.4),
    (48, "knistern", "silber", 6.0, 29.5, 3.6), (63, "palme", "orange", -9.5, 14.5, 4.0), (93, "paeonie", "gruen", 9.5, 25.0, 4.2), (108, "chrysantheme", "rosa", -7.5, 26.5, 5.0),
] if tall else [
    (3, "paeonie", "rot", -17.0, 20.0, 6.2), (18, "ring", "tuerkis", 13.0, 17.0, 5.0), (33, "paeonie", "violett", -9.0, 33.0, 5.4),
    (48, "knistern", "silber", 10.5, 31.0, 4.4), (63, "palme", "orange", -21.5, 13.0, 5.0), (93, "paeonie", "gruen", 19.0, 24.0, 5.0), (108, "chrysantheme", "rosa", -15.0, 30.0, 6.4),
])
# Drei Ungeduldige zünden schon während des Flugs, jeweils auf einen Taktanfang der Musik (Bild 48, 108, 168):
# Bild, Art, Farbe, Richtung, Höhe, Halbmesser
FIRST = [(THEME - 16 * BEAT, "paeonie", "gold", -10.0, 22.0, 4.0), (THEME - 12 * BEAT, "chrysantheme", "silber", 9.0, 26.0, 4.6), (THEME - 8 * BEAT, "paeonie", "rot", -5.0, 30.0, 4.2)]
# Über der Altstadt zünden schon vorher kleine Bomben, auf Schläge der Musik (Bild 18, 63, 78): Bild, Art, Farbe, Ort, Halbmesser.
# Sie stehen mindestens 25 m neben der Flugbahn, sonst fliegt die Kamera durch die Sterne.
TOWN_FIRE = [(THEME - 18 * BEAT, "paeonie", "rot", (32.0, -238.0, -2.0), 12.0), (THEME - 15 * BEAT, "chrysantheme", "gold", (-22.0, -200.0, -8.0), 12.0),
             (THEME - 14 * BEAT, "paeonie", "gruen", (50.0, -170.0, -2.0), 13.0)]
fw = Feuerwerk(seed=19, thick=FAR / 1000)
if ONLY != "villa":
    for at, kind, color, (x, y, z), radius in TOWN_FIRE:
        fw.shell(kind, color, (x, y, z), radius, at, launch=(x + 3.0, y - 2.0, float(ground(x + 3.0, y - 2.0))), rise=30, light=0.12)
rockets = set()
for bombs, period in ((BOMBS, LOOP), (FIRST, 0)):
    for beat, kind, color, az, el, size in bombs:
        center, radius, pad = burst(az, el, size)
        fresh = (beat, az, el) not in rockets  # Lagen derselben Bombe teilen sich eine Rakete
        rockets.add((beat, az, el))
        fw.shell(kind, color, center, radius, FILM + beat if period else beat, period, launch=pad if fresh else None, rise=36, light=1.0 if period else 0.5)
fw.build()

# ---------------------------------------------------------------- Himmel und Licht
STAR = plain("Stern", (0.95, 0.95, 1.0), 1, 0, 6)
stars = Mesh()
_turn, _lift = rng.uniform(0, 2 * math.pi, 1500), np.arcsin(rng.uniform(0.04, 0.97, 1500))
dome = np.stack([np.cos(_turn) * np.cos(_lift), np.sin(_turn) * np.cos(_lift), np.sin(_lift)], -1) * 1900
for size in (1.0, 1.5, 2.3):
    balls(stars, dome[rng.random(len(dome)) < (0.4 if size < 2 else 0.08)], size, 0, 4)
place(stars.build("Sterne", [STAR])).visible_shadow = False

world = bpy.data.worlds.new("Silvesternacht")
scene.world = world
world.use_nodes = True
k = Nodes(world.node_tree)
look = k.new("ShaderNodeTexCoord").outputs["Generated"]
sep = k.new("ShaderNodeSeparateXYZ")
k.put(sep.inputs[0], look)
night = k.ramp(sep.outputs["Z"], [(0.0, (0.05, 0.08, 0.24)), (1.0, (0.002, 0.005, 0.03)), (0.1, (0.022, 0.042, 0.16)), (0.34, (0.007, 0.016, 0.07))])
rays = k.new("ShaderNodeLightPath")
k.put(world.node_tree.nodes["Background"].inputs[0], k.mix(rays.outputs["Is Camera Ray"], (0.1, 0.17, 0.4), night))
k.put(world.node_tree.nodes["Background"].inputs[1], k.blend(rays.outputs["Is Camera Ray"], 0.7, 1.0))

moon = sun("Mondlicht", -toward(-58, 24), (0.6, 0.74, 1.0), 1.5, 0.03)
moon.volume_factor = 0.25
sky_fill = sun("Himmelslicht", (0.2, 0.5, -1), (0.4, 0.56, 1.0), 0.28, 0.8)
sky_fill.use_shadow = False
# Die Villa wird wie ein Denkmal von unten angestrahlt: so bleiben Putz, Sandstein und Schiefer auch nachts zu erkennen
FLOOD = (1.0, 0.8, 0.56)
floods = [spot((-17, -24, 0.3), (-14.8, -3, 10.5), 9000, FLOOD, 50, reach=70), spot((-5, -22, 0.3), (-5.5, 0, 9.5), 8000, FLOOD, 50, reach=70),
          spot((10, -21, 0.3), (3.4, -2.2, 19), 18000, FLOOD, 46, reach=80), spot((24, -5, 0.4), (6.4, 1, 18), 9000, FLOOD, 48, reach=75),
          spot((21, -13, 0.3), (11, 0.5, 6), 2200, FLOOD, 60, reach=45), spot((-34, 4, 0.2), (-19, 4, 10), 4500, FLOOD, 60, reach=50)]
for light in floods:
    light.data.use_shadow = not DRAFT
# Das Licht des Feuerwerks: von hinten über die Dächer, dazu ein Schimmer von oben, der keine Schatten wirft
FIRE_LIGHT = 2.2
fire_rim = sun("Feuerwerkslicht", -toward(TOWER_AZ, 32), (1, 1, 1), 0.0, 0.25)
fire_fill = sun("Feuerwerksschimmer", (0.0, -0.5, -1), (1, 1, 1), 0.0, 0.8)
fire_fill.use_shadow = False
fire_rim.volume_factor = fire_fill.volume_factor = 0.12

# ---------------------------------------------------------------- Dunst im Tal, in dem die Lichter Höfe bekommen
fog = Mesh()
fog.add(np.array([(x, y, z) for x in (-620, 620) for y in (-700, 1000) for z in (-52, 120)], float), CUBE)
FOG = bpy.data.materials.new("Dunst")
FOG.use_nodes = True
FOG.node_tree.nodes.clear()
k = Nodes(FOG.node_tree)
fog_out, vol = k.new("ShaderNodeOutputMaterial"), k.new("ShaderNodeVolumePrincipled")
k.put(fog_out.inputs["Volume"], vol.outputs[0])
vol.inputs["Color"].default_value = (0.75, 0.83, 1.0, 1)
vol.inputs["Anisotropy"].default_value = 0.4
sep = k.new("ShaderNodeSeparateXYZ")
k.put(sep.inputs[0], k.new("ShaderNodeNewGeometry").outputs["Position"])
k.put(vol.inputs["Density"], k.remap(sep.outputs["Z"], 40, VALLEY, 0.0004, 0.0036))
place(fog.build("Dunst", [FOG])).display_type = "WIRE"

# ---------------------------------------------------------------- Kamera und Ablauf
cam, cam_data = camera()
cam_data.clip_start, cam_data.clip_end = 0.1, 2600
wanted = {int(x) + d for x in opt.frames.split(",") for d in (-1, 0, 1)} if opt.frames else None
LOOK_START = Vector((BURG[0] + 30.0, BURG[1] + 80.0, 2.0))  # zu Beginn liegt der Blick zwischen Burg und Villa
prev = None
for f in range(FILM + LOOP + 2):  # ein Bild über das Ende hinaus, damit die Bewegungsunschärfe im letzten Bild stimmt
    if wanted is not None and f not in wanted:
        continue
    phase = 2 * math.pi * (f - FILM) / LOOP

    # Flug: ruhiger Beginn an der Burg, zügig über die Stadt, weiches Ankommen vor der Villa
    u = min(f / FLIGHT, 1)
    t = 0.8 * u + 1.4 * u ** 2 - 1.2 * u ** 3
    pos = Vector(spline(KEYS, t))
    tower_mid = Vector((TCX, TCY, 14.0))
    look_at = LOOK_START.lerp(tower_mid, float(smooth(0.0, 0.42, t))).lerp(AIM_END, float(smooth(0.5, 0.98, t)))
    quat = (look_at - pos).to_track_quat("-Z", "Y")
    e = quat.to_euler("XYZ", prev) if prev else quat.to_euler()
    prev = e
    cam.location, cam.rotation_euler = pos, e
    cam_data.lens = LENS - 3 * (1 - float(smooth(0.3, 1, t)))
    key(cam, "location", f), key(cam, "rotation_euler", f), key(cam_data, "lens", f)

    # Das Licht steigt im Turm: Jedes Fenster flammt auf, wenn die Laterne vorbeikommt, und glimmt dann weiter
    for i, (mat, light) in enumerate(zip(STAIR, stair_lamps)):
        at = CLIMB[i] if i < 4 else THEME
        on = float(smooth(at - 5, at + 2, f))
        flare = math.exp(-max(f - at, 0) / (16.0 if i < 4 else 20.0)) * (1 - float(smooth(FILM - 32, FILM - 6, f)))  # klingt vor der Schleife ganz ab
        level = on * (0.45 + 0.55 * flare) if i < 4 else on * (1.0 + 0.6 * flare)
        level *= 1 + 0.05 * math.sin(phase * 3 + i * 1.7)
        socket = mat.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
        socket.default_value = (3.4 if i < 4 else 3.0) * level
        key(socket, "default_value", f)
        light.data.energy = (40 if i < 4 else 130) * level
        key(light.data, "energy", f)

    # Feuerwerk und sein Licht
    rgb = fw.animate(f)
    strength = float(rgb.max())
    for data, share in ((fire_rim, 1.0), (fire_fill, 0.35)):
        data.color = tuple(rgb / strength) if strength > 1e-4 else (1, 1, 1)
        data.energy = FIRE_LIGHT * strength * share
        key(data, "color", f), key(data, "energy", f)

    # Alle warmen Lichter flackern ein wenig
    for i, (light, energy) in enumerate(warm_lights + post_lights + town_lights):
        light.data.energy = energy * (1 + 0.05 * math.sin(phase * 2 + i) + 0.03 * math.sin(phase * 5 + i * 1.7))
        key(light.data, "energy", f)

render(exposure=0.6, fog_end=700)

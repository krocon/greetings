"""Baut und rendert den Kartenfilm "Neujahrsständchen": Auf dem Balkon eines Fachwerk-Rathauses blasen vier Filzmusikanten
das neue Jahr an. Die Kamera beginnt nah bei ihnen und fährt rückwärts über den verschneiten Marktplatz, bis das ganze
Rathaus, die Buden, der Lichterbaum und die Menschen zu sehen sind. Im Dachreiter schwingt die Glocke, auf dem Platz
gehen nach und nach Wunderkerzen an, und zum Gruß steigt hinter dem Dach das Feuerwerk auf.

Rathaus und Platz sind frei entworfen und stellen keinen wirklichen Ort dar.
Aufruf und Bausteine siehe bausteine.py, das Feuerwerk steht in feuerwerk.py.
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bausteine import *  # noqa: E402,F403  bringt auch bpy, math, np und Vector mit
from feuerwerk import Feuerwerk  # noqa: E402

rng = np.random.default_rng(58)
random.seed(58)
tall = opt.format == "tall"
DRAFT = bool(os.environ.get("STAENDCHEN_ENTWURF"))  # schneller Aufbau für Standbilder: weniger Menschen, Lichter und Tannen
UP = np.array([0, 0, 1.0])
CUBE = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]

# ---------------------------------------------------------------- Zeitplan (Bilder bei 30 je Sekunde)
# Die Musik (tools/card-music/neujahrsstaendchen.mjs) rechnet mit denselben Bildern, beide Seiten nur gemeinsam ändern.
BAR = 60  # ein Takt der Musik: zwei Sekunden. Die Bläser wiegen sich im Takt, die Glocke schlägt auf Zählzeit eins und drei.
THEME = 288  # 9,6 s: Gruß und Thema, hier zündet die goldene Weide
PULL = (24, 258)  # Rückwärtsfahrt der Kamera
BELL_FROM = 96  # die Glocke beginnt zu schwingen, ihre Schläge fallen auf THEME - 30 * k
SPARKS = (168, 270)  # in dieser Zeit gehen auf dem Platz die Wunderkerzen an, vom Rathaus her zur Kamera hin
SHOW = FILM - LOOP  # 210: Beginn des Feuerwerks, sein Muster wiederholt sich alle LOOP Bilder

# ---------------------------------------------------------------- Maße (1 Einheit = 1 m, Fassade bei y = 0, die Kamera blickt nach +y)
HW, DEPTH = 11.0, 12.0  # halbe Breite und Tiefe des Rathauses
Z1, Z2, EAVE = 4.4, 7.7, 10.7  # Oberkante der Lauben, des ersten und des zweiten Fachwerkgeschosses
J1, J2 = 0.3, 0.55  # so weit kragen die beiden Fachwerkgeschosse vor
BAY, BAY_Y, PORCH_Y = 3.8, -0.8, -3.0  # Mittelbau: halbe Breite, Vorderseite oben, Vorderseite der Vorhalle mit dem Balkon
PITCH, BAY_PITCH = 52.0, 57.0
RIDGE_Y, SPAN = (DEPTH - J2) / 2, (DEPTH + J2) / 2
PEAK = EAVE + 0.15 + SPAN * math.tan(math.radians(PITCH))  # First des Hauptdachs
STAGE_Y = -1.95  # hier stehen die Bläser
TURRET = 1.45  # Größe des Dachreiters

# Im Querformat steht das Rathaus links, rechts bleibt Platz für den Gruß. Im Hochformat zeigen schmale Handys nur die
# mittleren zwei Drittel der Breite: Die Kamera steht deshalb weiter weg, und der Lichterbaum rückt näher zur Mitte.
CONE_AT = (-2.2, -16.0) if tall else (-6.0, -10.2)
CROWD_DEPTH, CROWD = (31.0, 96) if tall else (21.0, 72)  # so weit reicht die Menge vom Rathaus zur Kamera hin, so viele Menschen stehen dort
CAM_START = ((0.2, -15.5, 7.7), (0.0, -1.5, 8.0), 32.0) if tall else ((0.45, -9.3, 6.4), (0.15, -1.6, 5.95), 48.0)
# Die Kamera schwenkt beim Zurückfahren nach rechts aus und sieht das Rathaus am Ende schräg von vorn.
CAM_END = ((13.0, -50.0, 6.8), (1.2, 0.0, 14.6), 26.0) if tall else ((16.0, -38.0, 5.2), (9.4, 0.0, 12.7), 26.0)
if os.environ.get("STAENDCHEN_BLICK"):  # "x,y,z,zielx,ziely,zielz,brennweite" ersetzt die Schlusskamera
    _v = [float(x) for x in os.environ["STAENDCHEN_BLICK"].split(",")]
    CAM_END = (tuple(_v[:3]), tuple(_v[3:6]), _v[6])
FIRE_AT = (-20.0, 88.0) if tall else (-30.0, 88.0)  # Mitte des Feuerwerks: von der Schlusskamera aus hinter dem Rathaus
FIRE_W, FIRE_Z, FIRE_H = (26.0, 44.0, 30.0) if tall else (36.0, 44.0, 30.0)  # halbe Breite, Unterkante und Höhe des Bereichs der Bomben

# ---------------------------------------------------------------- Menschen aus Filz (zuerst, felt() rechnet sonst die ganze Szene durch)
SKIN, NOSE, CHEEK = (0.78, 0.47, 0.34), (0.8, 0.34, 0.27), (0.86, 0.4, 0.36)
BOOT, TROUSER, WHITE = (0.035, 0.025, 0.02), (0.03, 0.035, 0.06), (0.86, 0.84, 0.78)
TEAL, WINE, MUSTARD, NAVY, GREY = (0.04, 0.17, 0.2), (0.33, 0.03, 0.05), (0.62, 0.38, 0.05), (0.04, 0.07, 0.22), (0.24, 0.24, 0.27)
MOSS, RUST, PLUM, SAND, BERRY = (0.07, 0.17, 0.08), (0.42, 0.14, 0.04), (0.2, 0.06, 0.2), (0.55, 0.46, 0.34), (0.6, 0.05, 0.07)
HAIRS = ((0.32, 0.17, 0.07), (0.7, 0.5, 0.2), (0.08, 0.05, 0.04), (0.5, 0.16, 0.05))


def limb(a, b, r0, r1, color, n=5):
    """Arm oder Bein als Kette von Kugeln zwischen zwei Punkten."""
    a, b = np.array(a, float), np.array(b, float)
    return [(tuple(a + (b - a) * u), float(r0 + (r1 - r0) * u), color) for u in np.linspace(0, 1, n)]


def folk(coat, cap, scarf, hair=None, bobble=None, arms="unten", face=False, girth=1.0, brim=False, mitten=None, extra=()):
    """Teile einer stehenden Filzfigur, 1,6 m groß, Blick nach -y. arms: "unten", "hoch" (ein Arm hält etwas hoch) oder "frei"."""
    mitten = mitten or scarf
    b = [((-0.1, -0.03, 0.06), (0.085, 0.13, 0.07), BOOT), ((0.1, -0.03, 0.06), (0.085, 0.13, 0.07), BOOT),
         ((-0.09, 0, 0.3), (0.09, 0.095, 0.25), TROUSER), ((0.09, 0, 0.3), (0.09, 0.095, 0.25), TROUSER),
         ((0, 0, 0.7), (0.25 * girth, 0.2 * girth, 0.34), coat), ((0, 0, 0.98), (0.22 * girth, 0.18 * girth, 0.2), coat),
         ((0, 0, 1.18), (0.17, 0.16, 0.065), scarf), ((0, 0, 1.37), (0.165, 0.16, 0.17), SKIN)]
    if brim:  # Hut mit Krempe
        b += [((0, 0.01, 1.49), (0.235, 0.235, 0.03), cap), ((0, 0.01, 1.55), (0.15, 0.15, 0.1), cap)]
    else:
        b.append(((0, 0.025, 1.48), (0.18, 0.175, 0.115), cap))
    if bobble:
        b.append(((0, 0.03, 1.63), 0.062, bobble))
    if hair:
        b += [((0, 0.085, 1.34), (0.16, 0.1, 0.19), hair), ((0, 0.1, 1.2), (0.13, 0.08, 0.13), hair)]
    if face:
        b += [((0, -0.168, 1.35), 0.04, NOSE), ((-0.1, -0.115, 1.32), 0.052, CHEEK), ((0.1, -0.115, 1.32), 0.052, CHEEK),
              ((-0.064, -0.15, 1.405), (0.026, 0.02, 0.034), BK), ((0.064, -0.15, 1.405), (0.026, 0.02, 0.034), BK)]
    sides = {"unten": (-1, 1), "hoch": (-1,), "frei": ()}[arms]
    for sx in sides:
        b += limb((sx * 0.25 * girth, 0, 1.08), (sx * 0.31 * girth, -0.02, 0.7), 0.082, 0.07, coat)
        b.append(((sx * 0.32 * girth, -0.02, 0.63), 0.066, mitten))
    if arms == "hoch":
        b += limb((0.25 * girth, 0, 1.08), (0.43, -0.03, 1.42), 0.082, 0.066, coat)
        b.append(((0.455, -0.03, 1.5), 0.066, mitten))
    return b + list(extra)


HAND_UP = np.array([0.455, -0.03, 1.5])  # Fäustling des erhobenen Arms, darin steckt die Wunderkerze
TIP_UP = HAND_UP + np.array([0.1, 0.0, 0.5])

# Die Menge auf dem Platz: zehn verschiedene Figuren, die mehrfach und verschieden groß aufgestellt werden.
CROWD_LOOKS = [
    dict(coat=TEAL, cap=MUSTARD, scarf=WHITE, bobble=WHITE), dict(coat=WINE, cap=GREY, scarf=MUSTARD, hair=HAIRS[1]),
    dict(coat=NAVY, cap=BERRY, scarf=GREY, bobble=WHITE), dict(coat=MUSTARD, cap=(0.2, 0.1, 0.05), scarf=TEAL, hair=HAIRS[2]),
    dict(coat=GREY, cap=WINE, scarf=WHITE, girth=1.15, brim=True), dict(coat=MOSS, cap=WHITE, scarf=BERRY, bobble=BERRY, hair=HAIRS[3]),
    dict(coat=SAND, cap=MOSS, scarf=WINE, brim=True),
    dict(coat=RUST, cap=NAVY, scarf=WHITE, arms="hoch"), dict(coat=PLUM, cap=MUSTARD, scarf=SAND, hair=HAIRS[0], arms="hoch", bobble=SAND),
    dict(coat=(0.1, 0.3, 0.34), cap=WHITE, scarf=BERRY, bobble=BERRY, arms="hoch"),
]
crowd_meshes = []
for i, look in enumerate(CROWD_LOOKS[: 5 if DRAFT else None] + (CROWD_LOOKS[7:8] if DRAFT else [])):
    ob = felt(f"Mensch {i}", folk(**look), 0.03 if DRAFT else 0.024)
    crowd_meshes.append((ob.data, look.get("arms") == "hoch"))
    bpy.data.objects.remove(ob)

# Die vier Bläser auf dem Balkon. Jeder steht an einem Leerobjekt, das sich im Takt wiegt, und hält sein Instrument.
elbow = lambda sx, e, h, coat, mit: limb((sx * 0.25, 0, 1.08), e, 0.082, 0.075, coat, 4) + limb(e, h, 0.075, 0.066, coat, 4) + [(h, 0.068, mit)]
PLAYERS = [
    # Name, x, Drehung, Größe, Aussehen, Arme: je Seite (Ellbogen, Hand), Instrument
    ("Tuba", -1.85, 0.22, 1.04, dict(coat=MOSS, cap=(0.05, 0.12, 0.07), scarf=MUSTARD, girth=1.2, brim=True, mitten=(0.3, 0.2, 0.15)),
     (((-0.4, -0.2, 0.9), (-0.24, -0.4, 0.88)), ((0.4, -0.2, 1.0), (0.27, -0.42, 1.1))), "tuba"),
    ("Trompete", -0.62, 0.4, 1.0, dict(coat=WINE, cap=MUSTARD, scarf=WHITE, bobble=WHITE, hair=HAIRS[0]),
     (((-0.32, -0.17, 0.98), (-0.07, -0.36, 1.275)), ((0.32, -0.17, 0.98), (0.07, -0.4, 1.275))), "trompete"),
    ("Kornett", 0.55, -0.36, 0.7, dict(coat=(0.1, 0.3, 0.34), cap=BERRY, scarf=WHITE, bobble=WHITE),
     (((-0.32, -0.17, 0.98), (-0.07, -0.36, 1.275)), ((0.32, -0.17, 0.98), (0.07, -0.4, 1.275))), "trompete"),
    ("Posaune", 1.8, -0.28, 1.06, dict(coat=NAVY, cap=GREY, scarf=MUSTARD, girth=0.94, mitten=(0.3, 0.3, 0.33)),
     (((-0.3, -0.27, 1.02), (-0.045, -0.56, 1.24)), ((0.34, -0.15, 0.98), (0.1, -0.33, 1.24))), "posaune"),
]
CRATE = 0.5  # das Kind steht auf einer Kiste, damit es über das Geländer schauen kann
players = []
for name, x, turn, size, look, arms, kind in PLAYERS:
    extra = []
    for sx, (e, h) in zip((-1, 1), arms):
        extra += elbow(sx * look.get("girth", 1.0), e, h, look["coat"], look.get("mitten") or look["scarf"])
    if look.get("hair"):  # Strähnen, die unter der Mütze hervorschauen
        extra += [((-0.155, -0.03, 1.31), (0.045, 0.075, 0.13), look["hair"]), ((0.155, -0.03, 1.31), (0.045, 0.075, 0.13), look["hair"])]
    if name == "Tuba":
        extra += [((-0.07, -0.165, 1.3), (0.075, 0.035, 0.032), WHITE, 0.25, "Y"), ((0.07, -0.165, 1.3), (0.075, 0.035, 0.032), WHITE, -0.25, "Y")]
    root = place(None, (x, STAGE_Y, Z1 + (CRATE if name == "Kornett" else 0.0)), (0, 0, turn), size)
    body = felt(name, folk(arms="frei", face=True, extra=extra, **look), 0.014)
    body.parent = root
    players.append(dict(name=name, root=root, kind=kind, turn=turn, x=x))


# ---------------------------------------------------------------- Helfer (Wall, box, balls, shell und Nodes wie in silvesternacht.py)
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


def prism(out, corners, mat):
    """Satteldach als geschlossener Körper: zwei Giebeldreiecke, zwei Dachflächen und der Boden."""
    out.add(corners, [(0, 1, 2), (3, 5, 4)], mat)
    out.add(corners, [(0, 2, 5, 3), (1, 4, 5, 2), (0, 3, 4, 1)], mat)


def lathe(out, profile, center, seg, mat, turn=0.0):
    """Drehkörper um die Hochachse. profile: (Radius, Höhe) von unten nach oben."""
    prof = np.asarray(profile, float)
    th = np.linspace(0, 2 * math.pi, seg, endpoint=False) + turn
    rings = np.stack([np.outer(prof[:, 0], np.cos(th)), np.outer(prof[:, 0], np.sin(th)), np.repeat(prof[:, 1][:, None], seg, 1)], -1)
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


def sun(name, toward, color, energy, angle):
    """Paralleles Licht, das in Richtung toward scheint."""
    data = bpy.data.lights.new(name, "SUN")
    data.color, data.energy, data.angle = color, energy, angle
    ob = bpy.data.objects.new(name, data)
    ob.rotation_euler = Vector(toward).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(ob)
    return data


def spot(loc, at, energy, color, cone=60.0, shadow=True, reach=0):
    """Scheinwerfer von loc auf den Punkt at."""
    data = bpy.data.lights.new("Strahler", "SPOT")
    data.energy, data.color, data.spot_size, data.spot_blend, data.shadow_soft_size = energy, color, math.radians(cone), 0.6, 0.4
    data.use_shadow, data.volume_factor = shadow, 0.12
    if reach:
        data.use_custom_distance, data.cutoff_distance = True, reach
    ob = bpy.data.objects.new("Strahler", data)
    ob.location = loc
    ob.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(ob)
    return ob


# ---------------------------------------------------------------- Instrumente
BRASS = plain("Messing", (0.92, 0.6, 0.2), 0.22, 1.0)
BRASS.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (0.9, 0.5, 0.12, 1)
BRASS.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.1  # ein Rest Glanz auch ohne Spiegelung
NICKEL = plain("Neusilber", (0.75, 0.75, 0.72), 0.25, 1.0)


MOUTH = np.array([0.0, -0.17, 1.31])


def trumpet():
    """Trompete mit dem Ursprung am Mundstück."""
    out = Mesh()
    tube(out, [(0, -0.17, 1.31), (0, -0.3, 1.314), (0, -0.55, 1.322), (0, -0.7, 1.327), (0, -0.79, 1.33), (0, -0.85, 1.332), (0, -0.875, 1.333)],
         [0.012, 0.012, 0.014, 0.022, 0.042, 0.082, 0.108], 14, 0)
    tube(out, [(0, -0.14, 1.309), (0, -0.175, 1.31)], [0.017, 0.008], 8, 1)  # Mundstück
    tube(out, [(0.022, -0.24, 1.318), (0.022, -0.21, 1.275), (0.022, -0.27, 1.24), (0.022, -0.47, 1.24), (0.022, -0.53, 1.275), (0.022, -0.5, 1.322)],
         [0.01] * 6, 8, 0, steps=5)  # Bogen unter dem Rohr
    for y in (-0.31, -0.355, -0.4):  # drei Ventile
        tube(out, [(0, y, 1.225), (0, y, 1.37)], [0.015, 0.015], 8, 0)
        tube(out, [(0, y, 1.37), (0, y, 1.395)], [0.006, 0.006], 5, 1)
        ball(out, (0, y, 1.4), (0.014, 0.014, 0.007), 1, 8)
    out.v = [v - MOUTH for v in out.v]
    return out.build("Trompete", [BRASS, NICKEL], (0, 1))


SLIDE_DIR = np.array([0.0, -0.99, -0.14])
SLIDE_DIR /= np.linalg.norm(SLIDE_DIR)


def trombone():
    """Liefert Korpus und Zug getrennt, der Zug gleitet entlang SLIDE_DIR."""
    out, slide = Mesh(), Mesh()
    mouth = np.array([0.0, -0.17, 1.31])
    tube(out, [mouth + (0, 0.03, 0), mouth], [0.018, 0.008], 8, 1)
    for off in (0.0, 0.075):  # die beiden inneren Rohre des Zugs
        tube(out, [mouth + (off, 0, 0), mouth + (off, 0, 0) + SLIDE_DIR * 0.55], [0.008, 0.008], 6, 1)
    # Schallstück: nach hinten über die Schulter, im Bogen zurück und neben dem Kopf nach vorn
    tube(out, [mouth + (0.075, 0, 0), (0.12, 0.0, 1.35), (0.2, 0.2, 1.42), (0.27, 0.3, 1.47), (0.33, 0.2, 1.5), (0.33, -0.1, 1.5), (0.33, -0.3, 1.49),
               (0.33, -0.42, 1.485), (0.33, -0.49, 1.482), (0.33, -0.52, 1.48)],
         [0.011, 0.011, 0.012, 0.013, 0.015, 0.022, 0.04, 0.07, 0.105, 0.125], 12, 0, steps=4)
    tube(out, [(0.075, -0.2, 1.31), (0.33, -0.2, 1.49)], [0.007, 0.007], 5, 1)  # Steg
    for off in (0.0, 0.075):  # äußere Rohre des Zugs
        tube(slide, [mouth + (off, 0, 0) + SLIDE_DIR * 0.28, mouth + (off, 0, 0) + SLIDE_DIR * 0.86], [0.011, 0.011], 8, 0)
    end = mouth + SLIDE_DIR * 0.86
    tube(slide, [end, end + SLIDE_DIR * 0.035 + (0.012, 0, 0), end + SLIDE_DIR * 0.05 + (0.0375, 0, 0), end + SLIDE_DIR * 0.035 + (0.063, 0, 0), end + (0.075, 0, 0)],
         [0.011] * 5, 8, 0, steps=3)
    grip = mouth + SLIDE_DIR * 0.4
    tube(slide, [grip, grip + (0.075, 0, 0)], [0.008, 0.008], 6, 1)
    return out.build("Posaune", [BRASS, NICKEL], (0, 1)), slide.build("Posaunenzug", [BRASS, NICKEL], (0, 1))


def tuba():
    out = Mesh()
    # Schallbecher neben dem Kopf nach oben
    tube(out, [(0.17, -0.34, 0.78), (0.22, -0.33, 1.0), (0.25, -0.31, 1.25), (0.27, -0.29, 1.5), (0.28, -0.28, 1.66), (0.285, -0.275, 1.76), (0.288, -0.272, 1.8)],
         [0.06, 0.068, 0.082, 0.115, 0.17, 0.245, 0.29], 16, 0, steps=3)
    # große Windungen vor dem Bauch
    for rx, rz, y, r in ((0.2, 0.3, -0.34, 0.04), (0.15, 0.23, -0.39, 0.03)):
        loop = [(-0.03 + rx * math.cos(a), y, 0.98 + rz * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 21)]
        tube(out, loop, [r] * 21, 10, 0)
    tube(out, [(0, -0.17, 1.31), (-0.04, -0.24, 1.27), (-0.12, -0.31, 1.2), (-0.2, -0.34, 1.1)], [0.012, 0.012, 0.014, 0.018], 8, 0, steps=4)  # Mundrohr
    tube(out, [(0, -0.14, 1.315), (0, -0.175, 1.31)], [0.02, 0.009], 8, 1)
    for x in (-0.1, -0.04, 0.02):  # Ventile
        tube(out, [(x, -0.42, 0.94), (x, -0.42, 1.12)], [0.022, 0.022], 8, 0)
        ball(out, (x, -0.42, 1.14), (0.02, 0.02, 0.01), 1, 8)
    return out.build("Tuba", [BRASS, NICKEL], (0, 1))


_trumpet, (_bone, _slide) = trumpet(), trombone()
for p in players:
    if p["kind"] == "tuba":
        place(tuba(), parent=p["root"])
    elif p["kind"] == "trompete":
        place(_trumpet, tuple(MOUTH), (0.24, 0, 0), parent=p["root"])
    else:
        place(_bone, parent=p["root"])
        p["slide"] = place(_slide, parent=p["root"])


# ---------------------------------------------------------------- Material der Häuser
def window_glow(name, strength, cool=(1.0, 0.45, 0.08), warm=(1.0, 0.7, 0.25), scale=0.8):
    """Warm leuchtende Scheibe, von Fenster zu Fenster etwas anders."""
    mat, _, _, bsdf = material(name)
    k = Nodes(mat.node_tree)
    tex = k.noise(k.new("ShaderNodeTexCoord").outputs["Object"], scale, 2)
    k.put(bsdf.inputs["Emission Color"], k.ramp(tex, [(0.32, cool), (0.7, warm)]))
    bsdf.inputs["Base Color"].default_value = (0.3, 0.12, 0.03, 1)
    bsdf.inputs["Emission Strength"].default_value = strength
    return mat


TIMBER = snowy("Fachwerk", (0.085, 0.008, 0.008), (0.2, 0.024, 0.02), 1.25, 1.5, 6, bump=0.5, stretch=(1, 1, 5))
PLASTER = snowy("Putz", (0.6, 0.5, 0.36), (0.76, 0.67, 0.5), 1.3, 1.6, 2.5, bump=0.12)
STONE = snowy("Sandstein", (0.3, 0.21, 0.13), (0.56, 0.42, 0.27), 1.15, 1.45, 4.5, bump=0.9)
TILE = snowy("Dachziegel", (0.09, 0.03, 0.022), (0.2, 0.07, 0.04), 0.9, 1.25, 3, bump=0.6)
FRAME = snowy("Fensterholz", (0.62, 0.6, 0.54), (0.78, 0.76, 0.68), 1.0, 1.3, 2, bump=0.1)
DOORWOOD = snowy("Eiche", (0.07, 0.03, 0.012), (0.2, 0.09, 0.035), 1.1, 1.4, 2.2, bump=0.5, stretch=(4, 4, 0.5))
COPPER = snowy("Kupferhaube", (0.07, 0.26, 0.21), (0.18, 0.45, 0.36), 1.25, 1.75, 3)
GREEN = snowy("Tannengrün", (0.012, 0.05, 0.028), (0.045, 0.14, 0.06), 1.15, 1.7, 9)
PANE = window_glow("Fenster", 0.95)
CURTAIN = plain("Vorhang", (0.8, 0.3, 0.07), 0.9, 0, 0.42)
DARK_PANE = plain("Fenster dunkel", (0.015, 0.025, 0.05), 0.12)
ARCADE = window_glow("Laubenwand", 0.5, (0.9, 0.42, 0.12), (1.0, 0.62, 0.26), 0.25)
ICE = plain("Eiszapfen", (0.72, 0.84, 0.96), 0.12)
BULB = plain("Lichterkette", (1.0, 0.6, 0.24), 1, 0, 26)
BRONZE = plain("Glockenbronze", (0.5, 0.3, 0.1), 0.35, 1.0)
BRONZE.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (0.6, 0.32, 0.08, 1)
BRONZE.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.08
BOW = plain("Schleife", (0.55, 0.02, 0.03), 0.6, sheen=0.5)
M = dict(timber=0, plaster=1, stone=2, tile=3, snow=4, pane=5, frame=6, door=7, green=8, bulb=9, copper=10, gold=11, iron=12, ice=13,
         dark=14, arcade=15, glass=16, red=17, bronze=18, curtain=19)
HOUSE_MATS = [TIMBER, PLASTER, STONE, TILE, SNOW, PANE, FRAME, DOORWOOD, GREEN, BULB, COPPER, GOLD, IRON, ICE, DARK_PANE, ARCADE, GLASS, BOW, BRONZE, CURTAIN]
SMOOTH = (M["snow"], M["green"], M["bulb"], M["gold"], M["red"], M["bronze"])


# ---------------------------------------------------------------- Bauteile
def window(out, wall, u, v, ww, wh, lit=True, sill=True, bars=(1, 1), curtains=True):
    """Sprossenfenster mit hellem Rahmen und Schnee auf dem Sims."""
    l, r, b, t = u - ww / 2, u + ww / 2, v - wh / 2, v + wh / 2
    f = 0.07
    wall.slab(out, (l, r), (b, t), (0.0, 0.03), M["pane"] if lit else M["dark"])
    for u0, u1, v0, v1 in ((l - f, l, b - f, t + f), (r, r + f, b - f, t + f), (l, r, t, t + f), (l, r, b - f, b)):
        wall.slab(out, (u0, u1), (v0, v1), (0.0, 0.1), M["frame"])
    for k in range(1, bars[0] + 1):
        x = l + ww * k / (bars[0] + 1)
        wall.slab(out, (x - 0.02, x + 0.02), (b, t), (0.03, 0.065), M["frame"])
    for k in range(1, bars[1] + 1):
        y = b + wh * k / (bars[1] + 1)
        wall.slab(out, (l, r), (y - 0.02, y + 0.02), (0.03, 0.065), M["frame"])
    if sill:
        wall.slab(out, (l - 0.12, r + 0.12), (b - f - 0.06, b - f), (0.0, 0.2), M["frame"])
        ball(out, wall.at(u, b - f + 0.02, 0.11), np.abs(wall.right) * ww * 0.56 + np.abs(wall.normal) * 0.11 + UP * 0.065, M["snow"], 10)
    if lit and curtains:
        wide, slim = ww * 0.27, ww * 0.1
        out.add([wall.at(l, t, 0.034), wall.at(l, b, 0.034), wall.at(l + slim, b, 0.034), wall.at(l + wide, t, 0.034)], [[0, 1, 2, 3]], M["curtain"])
        out.add([wall.at(r, t, 0.034), wall.at(r - wide, t, 0.034), wall.at(r - slim, b, 0.034), wall.at(r, b, 0.034)], [[0, 1, 2, 3]], M["curtain"])


def storey(out, wall, u0, u1, v0, v1, wins, ww=1.0, door=None, dark=()):
    """Ein Fachwerkgeschoss: Putz, Schwelle, Rähm, Ständer neben jedem Fenster, Brust- und Sturzriegel, Andreaskreuze in den
    Brüstungen und Streben in den Feldern ohne Fenster. door: (Mitte, Breite) einer verglasten Tür."""
    T, D = 0.2, 0.07
    wall.slab(out, (u0, u1), (v0, v1), (-0.3, 0.0), M["plaster"])
    wall.slab(out, (u0 - 0.04, u1 + 0.04), (v0 - 0.14, v0 + T), (0, D + 0.05), M["timber"])
    wall.slab(out, (u0, u1), (v1 - T, v1), (0, D), M["timber"])
    sill, head = v0 + 0.98, v1 - 0.62
    edges, open_ = [u0 + T / 2, u1 - T / 2], []
    for i, u in enumerate(wins):
        edges += [u - ww / 2 - 0.17, u + ww / 2 + 0.17]
        open_.append((u - ww / 2 - 0.17, u + ww / 2 + 0.17))
        window(out, wall, u, (sill + head) / 2, ww, head - sill - 0.16, lit=i not in dark)
        a, b = u - ww / 2 - 0.07, u + ww / 2 + 0.07
        beam(out, wall, (a, v0 + T), (b, sill - 0.08), 0.13, D * 0.8, M["timber"])
        beam(out, wall, (a, sill - 0.08), (b, v0 + T), 0.13, D * 0.8, M["timber"])
    if door:
        u, dw = door
        edges += [u - dw / 2 - 0.17, u + dw / 2 + 0.17]
        open_.append((u - dw / 2 - 0.17, u + dw / 2 + 0.17))
        window(out, wall, u, (v0 + 0.12 + head - 0.08) / 2, dw, head - 0.2 - v0, sill=False, bars=(1, 3))
    edges = sorted(edges)
    for u in edges:
        wall.slab(out, (u - T / 2, u + T / 2), (v0 + T, v1 - T), (0, D), M["timber"])
    wall.slab(out, (u0, u1), (head - 0.08, head + 0.08), (0, D * 0.9), M["timber"])
    for a, b in zip(edges[:-1], edges[1:]):
        if door and abs((a + b) / 2 - door[0]) < 0.1:
            continue
        wall.slab(out, (a, b), (sill - 0.08, sill + 0.08), (0, D * 0.9), M["timber"])
        if b - a > 0.75 and not any(lo - 0.01 <= a and b <= hi + 0.01 for lo, hi in open_):
            lean = 1 if (a + b) / 2 < (u0 + u1) / 2 else -1  # die Streben neigen sich zur Mitte des Hauses
            lo, hi = (a + T / 2, b - T / 2)[::lean]
            beam(out, wall, (lo, v0 + T), (hi, head - 0.08), 0.15, D * 0.8, M["timber"])


def gable_face(out, wall, half, v0, pitch, wins=(), posts=1.25, wreath=None):
    """Fachwerkgiebel: Putzdreieck mit Sparren, Kehlbalken, Ständern und Fenstern. wins: (u, v, Breite, Höhe)."""
    tan, D = math.tan(math.radians(pitch)), 0.07
    top = v0 + half * tan
    out.add([wall.at(-half, v0, -0.02), wall.at(half, v0, -0.02), wall.at(0, top, -0.02)], [[0, 1, 2]], M["plaster"])
    wall.slab(out, (-half, half), (v0 - 0.12, v0 + 0.14), (0, D + 0.04), M["timber"])
    for sx in (-1, 1):
        beam(out, wall, (sx * half, v0 + 0.05), (0, top - 0.08), 0.24, D, M["timber"])
    for share in (0.36, 0.68):
        v = v0 + (top - v0) * share
        wall.slab(out, (-(top - v) / tan + 0.1, (top - v) / tan - 0.1), (v - 0.09, v + 0.09), (0, D * 0.9), M["timber"])
    for u in np.arange(-half + posts, half - 0.3, posts):
        if any(abs(u - w[0]) < w[2] / 2 + 0.12 for w in wins):
            continue
        wall.slab(out, (u - 0.09, u + 0.09), (v0 + 0.14, v0 + (half - abs(u)) * tan - 0.2), (0, D * 0.85), M["timber"])
    for u, v, ww, wh in wins:
        window(out, wall, u, v, ww, wh)
        for sx in (-1, 1):
            wall.slab(out, (u + sx * (ww / 2 + 0.17) - 0.08, u + sx * (ww / 2 + 0.17) + 0.08), (v0 + 0.14, min(v + wh / 2 + 0.3, v0 + (half - abs(u) - ww / 2 - 0.2) * tan)),
                      (0, D * 0.85), M["timber"])
    if wreath:  # Kranz mit Lichtern und roter Schleife
        u, v, rad = wreath
        ring = np.array([wall.at(u + rad * math.cos(a), v + rad * math.sin(a), 0.16) for a in np.linspace(0, 2 * math.pi, 27)[:-1]])
        balls(out, ring, 0.13, M["green"], 8)
        balls(out, ring[::2] + wall.normal * 0.12, 0.035, M["bulb"], 6)
        for sx in (-1, 1):
            ball(out, wall.at(u + sx * 0.16, v - rad, 0.3), np.abs(wall.right) * 0.17 + np.abs(wall.normal) * 0.06 + UP * 0.1, M["red"], 10)
            beam(out, wall, (u, v - rad), (u + sx * 0.22, v - rad - 0.5), 0.1, 0.3, M["red"])


def arcade(out, wall, u0, u1, opens, top, thick, mat):
    """Steinwand von u0 bis u1 mit Rundbögen. opens: (Mitte, Breite, Kämpferhöhe) von links nach rechts."""
    at = u0
    for c, w, spring in opens:
        wall.slab(out, (at, c - w / 2), (-1.0, top), (-thick, 0.0), mat)
        u = c + np.cos(np.linspace(math.pi, 0, 17)) * w / 2
        low = spring + np.sin(np.linspace(math.pi, 0, 17)) * w / 2
        n = len(u)
        verts = ([wall.at(a, b, 0.0) for a, b in zip(u, low)] + [wall.at(a, top, 0.0) for a in u]
                 + [wall.at(a, b, -thick) for a, b in zip(u, low)] + [wall.at(a, top, -thick) for a in u])
        i = np.arange(n - 1)
        faces = np.concatenate([np.stack([i, i + 1, i + 1 + n, i + n], -1), np.stack([i + 2 * n, i + 3 * n, i + 1 + 3 * n, i + 1 + 2 * n], -1),
                                np.stack([i + 2 * n, i + 1 + 2 * n, i + 1, i], -1), np.stack([i + n, i + 1 + n, i + 1 + 3 * n, i + 3 * n], -1)])
        out.add(verts, faces, mat)
        for sx in (-1, 1):  # Kämpfersteine und ein Schlussstein
            wall.slab(out, (c + sx * w / 2 - 0.12, c + sx * w / 2 + 0.12), (spring - 0.2, spring), (-thick - 0.03, 0.06), mat)
        wall.slab(out, (c - 0.16, c + 0.16), (spring + w / 2 - 0.02, spring + w / 2 + 0.42), (-thick, 0.08), mat)
        at = c + w / 2
    wall.slab(out, (at, u1), (-1.0, top), (-thick, 0.0), mat)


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


def gable_roof(out, origin, along, half_len, span, wall_top, pitch, eave=0.55, verge=0.4, snow=0.3, seed=0, icicles=0.6, cols=17):
    """Satteldach mit Schneedecke und Eiszapfen. origin: Punkt unter der Mitte des Firsts (x, y), along: Richtung des Firsts.
    Liefert die Funktion der Dachfläche (Seite, S, T) und die Firsthöhe."""
    along = np.array([along[0], along[1], 0.0])
    across = np.cross(UP, along)
    tan = math.tan(math.radians(pitch))
    peak = wall_top + 0.15 + span * tan
    base = np.array([origin[0], origin[1], 0.0])
    r = np.random.default_rng(int(abs(seed * 13 + 5)))

    def roof(side, s, t):
        o = (span + eave) * np.asarray(s, float)[..., None]
        return base + across * side * o + along * np.asarray(t, float)[..., None] * (half_len + verge) + UP * (peak - o * tan)

    for side in (-1, 1):
        S, T = np.meshgrid([0.0, 1.0], [-1.0, 1.0], indexing="ij")
        deck = roof(side, S, T)
        shell(out, deck, deck - UP * 0.2, M["tile"])
        normal = across * side * math.sin(math.radians(pitch)) + UP * math.cos(math.radians(pitch))
        blanket(out, lambda S, T, side=side: roof(side, S, T), normal, snow, seed + side, cols=cols)
        if icicles:
            for t in np.arange(-0.97, 0.97, 0.4 / (half_len + verge)):
                if r.random() < icicles:
                    tip = roof(side, 1.02, t + r.uniform(-0.01, 0.01)) - UP * 0.16
                    tube(out, [tip, tip - UP * r.uniform(0.15, 0.55)], [0.035, 0.003], 5, M["ice"])
    return roof, peak


def garland(out, a, b, swags, sag=0.28, bulbs=True, thick=0.075):
    """Tannengirlande mit Lichtern, die zwischen a und b in Bögen durchhängt."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    n = max(8, int(np.linalg.norm(b - a) / 0.085))
    u = np.linspace(0, 1, n)
    pts = a + np.outer(u, b - a) - UP * (sag * np.abs(np.sin(u * math.pi * swags)))[:, None]
    balls(out, pts, thick, M["green"], 6)
    if bulbs:
        front = np.cross(UP, (b - a) / np.linalg.norm(b - a))
        balls(out, pts[2::4] - front * thick * 0.9 + UP * 0.02, 0.032, M["bulb"], 6)


def chimney(out, x, y, base, high):
    box(out, (x - 0.38, x + 0.38), (y - 0.38, y + 0.38), (base, high), M["stone"])
    box(out, (x - 0.46, x + 0.46), (y - 0.46, y + 0.46), (high, high + 0.12), M["stone"])
    ball(out, (x, y, high + 0.14), (0.5, 0.5, 0.16), M["snow"], 10)


def dormer(out, x, q, roof_peak, tan, ridge_y, w=0.7, h=1.15):
    """Kleine Gaube auf der vorderen Dachfläche, q ist der waagerechte Abstand ihrer Front vom First."""
    y, base = ridge_y - q, roof_peak - q * tan
    face = Wall((x, y, base), (1, 0, 0))
    face.slab(out, (-w, w), (-0.5, h), (-0.2, 0.0), M["plaster"])
    for sx in (-1, 1):
        face.slab(out, (sx * w - 0.08, sx * w + 0.08), (-0.5, h), (0, 0.06), M["timber"])
    face.slab(out, (-w, w), (h - 0.14, h), (0, 0.06), M["timber"])
    window(out, face, 0, 0.55, 0.72, 0.8)
    dt = math.tan(math.radians(42))
    top = h + (w + 0.2) * dt
    back = y + (base + top - (roof_peak - q * tan)) / tan + 0.3
    for sx in (-1, 1):  # Seitenwände
        out.add([(x + sx * w, y, base - 0.5), (x + sx * w, y, base + h), (x + sx * w, y + h / tan, base + h)], [[0, 1, 2]], M["plaster"])
    prism(out, [(x - w - 0.2, y - 0.25, base + h - 0.02), (x + w + 0.2, y - 0.25, base + h - 0.02), (x, y - 0.25, base + top),
                (x - w - 0.2, back, base + h - 0.02), (x + w + 0.2, back, base + h - 0.02), (x, back, base + top)], M["snow"])
    out.add([face.at(-w, h, 0.0), face.at(w, h, 0.0), face.at(0, top - 0.1, 0.0)], [[0, 1, 2]], M["timber"])


# ---------------------------------------------------------------- Rathaus
def rathaus():
    """Das Rathaus: unten steinerne Lauben, darüber zwei vorkragende Fachwerkgeschosse, in der Mitte ein Zwerchhaus mit Balkon
    über der Vorhalle, auf dem First ein offener Dachreiter mit Glocke. Liefert Netz, Lichter und die Aufhängung der Glocke."""
    out, lights = Mesh(), []
    front = Wall((0, 0, 0), (1, 0, 0))

    # Erdgeschoss: Lauben links und rechts der Vorhalle, dahinter der Gang mit warm beleuchteter Wand
    for sx in (-1, 1):
        mid = sx * (BAY + HW) / 2
        w, p = 2.55, (HW - BAY - 2 * 2.55) / 3
        cs = [BAY + p + w / 2, BAY + 2 * p + 1.5 * w]
        arcade(out, front, min(sx * BAY, sx * HW), max(sx * BAY, sx * HW), sorted((sx * c, w, 2.0) for c in cs), Z1 - 0.25, 0.55, M["stone"])
        for c in cs:
            lights.append(((sx * c, 1.3, 3.1), 55, 9, True))
            # Türen und Fenster in der Rückwand des Gangs
            back = Wall((sx * c, 2.4, 0), (1, 0, 0))
            back.slab(out, (-0.55, 0.55), (0, 2.2), (0.0, 0.06), M["door"])
        box(out, sorted((sx * (HW - 0.55), sx * HW)), (0, DEPTH), (-1, Z1 - 0.25), M["stone"])
    box(out, (-HW, HW), (2.4, 2.6), (-1, Z1 - 0.25), M["arcade"])
    box(out, (-HW, HW), (2.6, DEPTH), (-1, Z1 - 0.25), M["stone"])
    box(out, (-HW - 0.08, HW + 0.08), (-0.08, DEPTH), (Z1 - 0.25, Z1), M["stone"])  # Decke der Lauben mit Gesims

    # Vorhalle unter dem Balkon: ein großer Bogen nach vorn, je einer zur Seite
    porch = Wall((0, PORCH_Y, 0), (1, 0, 0))
    arcade(out, porch, -BAY, BAY, [(0.0, 4.3, 1.7)], Z1 - 0.25, 0.55, M["stone"])
    for sx in (-1, 1):
        side = Wall((sx * BAY, PORCH_Y / 2, 0), (0, sx, 0))
        arcade(out, side, PORCH_Y / 2 + 0.55, -PORCH_Y / 2, [(0.28, 1.5, 2.3)], Z1 - 0.25, 0.55, M["stone"])
    box(out, (-BAY - 0.15, BAY + 0.15), (PORCH_Y - 0.15, 0), (Z1 - 0.25, Z1), M["stone"])
    front.slab(out, (-BAY, BAY), (-1, Z1 - 0.25), (-0.55, 0.0), M["stone"])
    front.slab(out, (-1.25, 1.25), (0, 3.0), (0.0, 0.08), M["door"])  # Rathaustür
    front.slab(out, (-0.03, 0.03), (0, 3.0), (0.08, 0.11), M["iron"])
    for sx in (-1, 1):
        front.slab(out, (sx * 1.25 - 0.16, sx * 1.25 + 0.16), (0, 3.2), (0.0, 0.16), M["stone"])
    front.slab(out, (-1.41, 1.41), (3.0, 3.3), (0.0, 0.18), M["stone"])
    lights.append(((0.0, PORCH_Y / 2, 3.3), 70, 10, True))

    # Zwei Fachwerkgeschosse, jedes kragt etwas weiter vor. Vorn sitzt in der Mitte der Mittelbau davor.
    for v0, v1, j in ((Z1, Z2, J1), (Z2, EAVE, J2)):
        wide, deep = HW + j, (DEPTH + j) / 2
        wins = [x for x in (-9.6, -7.6, -5.6, 5.6, 7.6, 9.6)]
        storey(out, Wall((0, -j, 0), (1, 0, 0)), -wide, wide, v0, v1, wins, dark=(1,) if v0 == Z1 else (4,))
        storey(out, Wall((wide, (DEPTH - j) / 2, 0), (0, 1, 0)), -deep, deep, v0, v1, [-3.6, -1.2, 1.2, 3.6], dark=(2,))
        storey(out, Wall((-wide, (DEPTH - j) / 2, 0), (0, -1, 0)), -deep, deep, v0, v1, [-3.6, -1.2, 1.2, 3.6], dark=(0,))
        box(out, (-wide, wide), (DEPTH - 0.3, DEPTH), (v0, v1), M["plaster"])
        box(out, (-wide + 0.2, wide - 0.2), (-j + 0.2, DEPTH - 0.2), (v1 - 0.2, v1), M["tile"])
    bay = Wall((0, BAY_Y, 0), (1, 0, 0))
    storey(out, bay, -BAY, BAY, Z1, Z2, [-2.45, 2.45], door=(0.0, 1.5))
    storey(out, bay, -BAY, BAY, Z2, EAVE, [-2.2, 0.0, 2.2], ww=1.1)
    for sx in (-1, 1):
        box(out, sorted((sx * (BAY - 0.3), sx * BAY)), (BAY_Y, 0), (Z1, EAVE), M["plaster"])
        box(out, sorted((sx * (BAY - 0.02), sx * (BAY + 0.07))), (BAY_Y - 0.07, BAY_Y + 0.14), (Z1, EAVE), M["timber"])
    gable_face(out, bay, BAY, EAVE, BAY_PITCH, [(-1.45, EAVE + 1.15, 0.8, 1.05), (1.45, EAVE + 1.15, 0.8, 1.05), (0.0, EAVE + 3.75, 0.62, 0.8)],
               wreath=(0.0, EAVE + 1.3, 0.55))

    # Dächer: das große Satteldach mit dem First entlang x, davor das Dach des Zwerchhauses
    tan = math.tan(math.radians(PITCH))
    gable_roof(out, (0, RIDGE_Y), (1, 0), HW + J2, SPAN, EAVE, PITCH, seed=3, cols=41)
    for sx in (-1, 1):
        gable_face(out, Wall((sx * (HW + J2), RIDGE_Y, 0), (0, sx, 0)), SPAN, EAVE, PITCH,
                   [(-1.6, EAVE + 1.3, 0.85, 1.1), (1.6, EAVE + 1.3, 0.85, 1.1), (0.0, EAVE + 4.6, 0.7, 0.9)], posts=1.5)
        for x, q in ((6.2, 3.3), (8.9, 3.3)):
            dormer(out, sx * x, q, PEAK, tan, RIDGE_Y)
    half = (4.9 - (BAY_Y - 0.45)) / 2 - 0.4
    _, bay_peak = gable_roof(out, (0, BAY_Y - 0.45 + 0.4 + half), (0, -1), half, BAY, EAVE, BAY_PITCH, eave=0.45, seed=9)
    chimney(out, -7.6, RIDGE_Y + 2.2, EAVE, PEAK - 2.2 * tan + 1.5)
    chimney(out, 7.2, RIDGE_Y + 1.6, EAVE, PEAK - 1.6 * tan + 1.5)

    # Dachreiter: sechseckiger Sockel, offene Laterne mit sechs Pfosten, geschweifte Kupferhaube mit Kugel und Wetterfahne
    c, k = np.array([0.0, RIDGE_Y, PEAK]), TURRET
    lathe(out, [(1.3 * k, -2.4), (1.3 * k, 0.75 * k), (1.44 * k, 0.8 * k), (1.44 * k, 0.95 * k), (1.2 * k, 0.95 * k)], c, 6, M["timber"])
    lathe(out, [(1.44 * k, 0.93 * k), (1.3 * k, 1.07 * k), (0.0, 1.07 * k)], c, 6, M["snow"])
    base, post = PEAK + 0.95 * k, 2.3 * k
    for i in range(6):
        a = i * math.pi / 3
        px, py = c[0] + 1.14 * k * math.cos(a), c[1] + 1.14 * k * math.sin(a)
        tube(out, [(px, py, base), (px, py, base + post)], [0.11 * k, 0.11 * k], 4, M["timber"])
        px2, py2 = c[0] + 1.14 * k * math.cos(a + math.pi / 3), c[1] + 1.14 * k * math.sin(a + math.pi / 3)
        tube(out, [(px, py, base + 0.5 * k), (px2, py2, base + 0.5 * k)], [0.05 * k, 0.05 * k], 4, M["timber"])  # Brüstung
        tube(out, [(px, py, base + post - 0.12), (px2, py2, base + post - 0.12)], [0.08 * k, 0.08 * k], 4, M["timber"])
    cap = base + post
    profile = [(1.5, -0.12), (1.5, 0.0), (1.66, 0.02), (1.3, 0.28), (0.86, 0.7), (0.58, 1.2), (0.46, 1.75), (0.36, 2.25), (0.2, 2.7), (0.08, 3.05), (0.03, 3.3)]
    lathe(out, [(r * k, z * k) for r, z in profile], (c[0], c[1], cap), 6, M["copper"])
    for i in range(6):  # Schnee auf den Flächen der Haube
        a = i * math.pi / 3 + math.pi / 6
        ball(out, (c[0] + 1.0 * k * math.cos(a), c[1] + 1.0 * k * math.sin(a), cap + 0.36 * k), (0.42 * k, 0.42 * k, 0.12 * k), M["snow"], 8)
    ball(out, (c[0], c[1], cap + 0.66 * k), (0.72 * k, 0.72 * k, 0.2 * k), M["snow"], 12)
    top = cap + 3.3 * k
    ball(out, (c[0], c[1], top + 0.15), 0.2, M["gold"], 12)
    tube(out, [(c[0], c[1], top), (c[0], c[1], top + 1.5)], [0.03, 0.022], 5, M["gold"])
    out.add([(c[0], c[1], top + 0.95), (c[0] + 0.95, c[1], top + 1.13), (c[0] + 0.62, c[1], top + 0.95), (c[0] + 0.95, c[1], top + 0.77)], [[0, 1, 2], [0, 2, 3]], M["gold"])
    bell_at = (c[0], c[1], cap - 0.3)
    tube(out, [(c[0] - 1.1 * k, c[1], cap - 0.24), (c[0] + 1.1 * k, c[1], cap - 0.24)], [0.08, 0.08], 6, M["timber"])  # Glockenjoch
    lights.append(((c[0], c[1] - 0.3, base + 0.6), 90, 8, False))

    # Balkon: Eckpfosten aus Stein, Gitter aus Eisenstäben, Girlande mit Lichtern, zwei Wandlaternen
    rail = Z1 + 0.98
    corners = [(-BAY, PORCH_Y), (BAY, PORCH_Y)]
    for x, y in corners:
        box(out, (x - 0.19, x + 0.19), (y - 0.04, y + 0.34), (Z1, rail + 0.16), M["stone"])
        ball(out, (x, y + 0.15, rail + 0.2), (0.25, 0.25, 0.11), M["snow"], 10)
    runs = [((-BAY + 0.19, PORCH_Y + 0.12), (BAY - 0.19, PORCH_Y + 0.12)), ((-BAY, PORCH_Y + 0.34), (-BAY, BAY_Y)), ((BAY, PORCH_Y + 0.34), (BAY, BAY_Y))]
    for (ax, ay), (bx, by) in runs:
        length = math.hypot(bx - ax, by - ay)
        for u in np.linspace(0, 1, int(length / 0.19) + 1):
            x, y = ax + (bx - ax) * u, ay + (by - ay) * u
            tube(out, [(x, y, Z1), (x, y, rail)], [0.012, 0.012], 4, M["iron"])
        for z, r_ in ((rail, 0.035), (Z1 + 0.12, 0.02)):
            tube(out, [(ax, ay, z), (bx, by, z)], [r_, r_], 6, M["iron"])
    garland(out, (-BAY + 0.2, PORCH_Y + 0.04, Z1 + 0.7), (BAY - 0.2, PORCH_Y + 0.04, Z1 + 0.7), 6, 0.3)
    for sx in (-1, 1):
        garland(out, (sx * (BAY + 0.06), PORCH_Y + 0.4, Z1 + 0.7), (sx * (BAY + 0.06), BAY_Y, Z1 + 0.7), 2, 0.26)
        x = sx * 1.25
        bay.slab(out, (x - 0.11, x + 0.11), (Z1 + 2.05, Z1 + 2.4), (0.12, 0.34), M["glass"])
        bay.slab(out, (x - 0.14, x + 0.14), (Z1 + 2.4, Z1 + 2.46), (0.07, 0.37), M["iron"])
        bay.slab(out, (x - 0.14, x + 0.14), (Z1 + 1.99, Z1 + 2.05), (0.07, 0.37), M["iron"])
        lights.append(((x, BAY_Y - 0.55, Z1 + 2.2), 34, 8, True))
    # Girlanden unter den Vorkragungen, über die ganze Breite
    for z, j, swags in ((Z1 - 0.05, J1, 5), (Z2 - 0.05, J2, 5)):
        for sx in (-1, 1):
            garland(out, (sx * (BAY + 0.15), -j - 0.16, z), (sx * (HW + j), -j - 0.16, z), swags, 0.34)
    garland(out, (-BAY, BAY_Y - 0.16, Z2 - 0.05), (BAY, BAY_Y - 0.16, Z2 - 0.05), 5, 0.3)
    return out, lights, bell_at, bay_peak


hall_mesh, hall_spots, BELL_AT, BAY_PEAK = rathaus()
place(hall_mesh.build("Rathaus", HOUSE_MATS, SMOOTH))
hall_lights = []
for p, energy, far, shadow in hall_spots:
    light = lamp(p, energy, radius=0.3, reach=far)
    light.data.use_shadow = shadow and not DRAFT
    hall_lights.append((light, energy))

# Glocke im Dachreiter: hängt an einem Leerobjekt und schwingt quer zum First
bell_pivot = place(None, BELL_AT)
bell = Mesh()
lathe(bell, [(0.0, -0.05), (0.13, -0.05), (0.19, -0.1), (0.23, -0.3), (0.29, -0.55), (0.4, -0.78), (0.5, -0.9), (0.52, -0.96), (0.45, -0.96), (0.0, -0.55)],
      (0, 0, 0), 20, 0)
tube(bell, [(0, 0, 0.02), (0, 0, -0.08)], [0.05, 0.05], 6, 0)
place(bell.build("Glocke", [BRONZE], (0,)), scale=1.5, parent=bell_pivot)
clapper_pivot = place(None, (0, 0, -0.3), parent=bell_pivot)
clapper = Mesh()
tube(clapper, [(0, 0, 0), (0, 0, -0.72)], [0.02, 0.025], 6, 0)
ball(clapper, (0, 0, -0.78), 0.085, 0, 10)
place(clapper.build("Klöppel", [IRON], (0,)), scale=1.5, parent=clapper_pivot)

# Kiste unter dem Kind
crate = Mesh()
_k = next(p for p in players if p["name"] == "Kornett")
box(crate, (_k["x"] - 0.3, _k["x"] + 0.3), (STAGE_Y - 0.22, STAGE_Y + 0.22), (Z1, Z1 + CRATE), 0)
place(crate.build("Kiste", [DOORWOOD]))


# ---------------------------------------------------------------- Boden: der Platz, dahinter ein bewaldeter Hang
def ground(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    hill = 30 * smooth(24, 190, y) ** 1.25 + 7 * smooth(60, 260, y) * (0.5 + 0.5 * np.sin(x * 0.021 + 1.3))
    lumps = (0.05 * np.sin(x * 0.9 + 0.4 * y + 2.3 * np.sin(0.23 * x - 0.31 * y)) * np.sin(y * 0.7 + 1 + 1.9 * np.sin(0.29 * x + 0.17 * y + 1))
             + 0.018 * np.sin(x * 3.1 + 1.5 * np.sin(0.7 * y)) * np.sin(y * 2.7 + 1.3 * np.sin(0.9 * x)))
    return hill + lumps * smooth(-2.0, -7.0, y)


gx = np.concatenate([np.linspace(-320, -52, 28), np.arange(-50, 50.01, 0.5), np.linspace(52, 320, 28)])
gy = np.concatenate([np.linspace(-150, -76, 10), np.arange(-74, 20.01, 0.5), np.linspace(22, 420, 100)])
X, Y = np.meshgrid(gx, gy)
terrain = Mesh()
idx = np.arange(X.size).reshape(X.shape)
terrain.add(np.stack([X, Y, ground(X, Y)], -1), np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4))
PLACE_SNOW, _n, _l, _bsdf = material("Platzschnee")
k = Nodes(PLACE_SNOW.node_tree)
_pos = k.new("ShaderNodeNewGeometry").outputs["Position"]
_trod = k.math("MULTIPLY", k.remap(k.noise(_pos, 0.16, 3), 0.44, 0.6), k.remap(k.noise(_pos, 1.1, 2), 0.3, 0.62, 0.35, 1.0))
k.put(_bsdf.inputs["Base Color"], k.mix(_trod, (0.8, 0.87, 0.97), (0.56, 0.66, 0.86)))
_bsdf.inputs["Roughness"].default_value = 0.85
_bump = k.new("ShaderNodeBump")
_bump.inputs["Distance"].default_value = 0.06
k.put(_bump.inputs["Strength"], k.math("MULTIPLY_ADD", _trod, 0.55, 0.2))
k.put(_bump.inputs["Height"], k.noise(_pos, 5.0, 4))
k.put(_bsdf.inputs["Normal"], _bump.outputs[0])
place(terrain.build("Boden", [PLACE_SNOW], (0,)))


# ---------------------------------------------------------------- Bürgerhäuser rings um den Platz
PLASTERS = [snowy(f"Hausputz {i}", dark, light, 1.3, 1.6, 2.5, bump=0.12) for i, (dark, light) in enumerate((
    ((0.3, 0.42, 0.5), (0.42, 0.55, 0.64)), ((0.62, 0.46, 0.18), (0.8, 0.6, 0.26)), ((0.58, 0.3, 0.22), (0.74, 0.42, 0.32)),
    ((0.36, 0.48, 0.3), (0.5, 0.62, 0.42)), ((0.66, 0.62, 0.5), (0.82, 0.78, 0.64)), ((0.46, 0.36, 0.5), (0.6, 0.5, 0.64))))]
SLATE = snowy("Fachwerk grau", (0.05, 0.055, 0.065), (0.13, 0.14, 0.16), 1.25, 1.5, 6, bump=0.5, stretch=(1, 1, 5))
FOREST = snowy("Fachwerk grün", (0.02, 0.06, 0.04), (0.05, 0.13, 0.08), 1.25, 1.5, 6, bump=0.5, stretch=(1, 1, 5))
BROWN = snowy("Fachwerk braun", (0.035, 0.02, 0.012), (0.11, 0.06, 0.03), 1.25, 1.5, 6, bump=0.5, stretch=(1, 1, 5))


def townhouse(seed, w, d, floors, plaster, timbered, pitch=52.0):
    """Giebelständiges Bürgerhaus, Front bei y = 0 mit Blick nach -y. Liefert Netz, Materialien und die Stelle für ein Licht."""
    r = np.random.default_rng(seed)
    out = Mesh()
    ground_h, h = 3.2, 2.9
    top = ground_h + h * (floors - 1)
    front = Wall((0, 0, 0), (1, 0, 0), 0.02)
    box(out, (-w / 2, w / 2), (0, d), (-1, top), M["plaster"])
    front.slab(out, (-w / 2 - 0.04, w / 2 + 0.04), (-1, 0.55), (0, 0.08), M["stone"])
    # Erdgeschoss: Tür und ein großes Fenster oder zwei kleine
    door = (r.choice([-1, 1]) * (w / 2 - 1.1))
    front.slab(out, (door - 0.5, door + 0.5), (0, 2.15), (0, 0.06), M["door"])
    for u0, u1, v0, v1 in ((door - 0.62, door - 0.5, 0, 2.27), (door + 0.5, door + 0.62, 0, 2.27), (door - 0.5, door + 0.5, 2.15, 2.27)):
        front.slab(out, (u0, u1), (v0, v1), (0, 0.1), M["frame"])
    shop = -np.sign(door) * 0.9
    window(out, front, shop, 1.65, min(2.6, w - 3.6), 1.5, lit=r.random() < 0.8, bars=(2, 1))
    for f in range(1, floors):
        v0 = ground_h + h * (f - 1)
        count = max(2, round(w / 2.3))
        us = [-w / 2 + w * (i + 0.5) / count for i in range(count)]
        dark = tuple(i for i in range(count) if r.random() < 0.3)
        if timbered:
            storey(out, front, -w / 2, w / 2, v0, v0 + h, us, ww=0.95, dark=dark)
        else:
            for i, u in enumerate(us):
                window(out, front, u, v0 + 1.6, 0.95, 1.3, lit=i not in dark)
            front.slab(out, (-w / 2, w / 2), (v0 - 0.08, v0 + 0.08), (0, 0.05), M["frame"])
        for sx, side in ((1, Wall((w / 2, d / 2, 0), (0, 1, 0), 0.02)), (-1, Wall((-w / 2, d / 2, 0), (0, -1, 0), 0.02))):
            for u in np.linspace(-d / 2, d / 2, 4)[1:-1]:
                window(out, side, u, v0 + 1.6, 0.9, 1.25, lit=r.random() < 0.6)
    gable_face(out, front, w / 2, top, pitch, [(0.0, top + 1.25, 0.85, 1.05)] + ([(0.0, top + 3.3, 0.55, 0.7)] if w > 7.5 else []), posts=1.1)
    gable_roof(out, (0, d / 2), (0, -1), d / 2, w / 2, top, pitch, eave=0.4, verge=0.35, snow=0.28, seed=seed, icicles=0.4)
    garland(out, (-w / 2, -0.12, ground_h - 0.1), (w / 2, -0.12, ground_h - 0.1), 3, 0.3)
    mats = list(HOUSE_MATS)
    mats[M["plaster"]] = plaster
    mats[M["timber"]] = (BROWN, SLATE, BROWN, FOREST)[seed % 4]
    return out.build(f"Bürgerhaus {seed}", mats, SMOOTH), (shop, -1.6, 2.4)


# x, y, Drehung, Breite, Tiefe, Geschosse. Zwei Häuser links und rechts neben dem Rathaus, dann je eine Reihe an den Seiten des Platzes.
SIDE_X = 33.0
HOUSES = [(-17.4, 1.5, 0.0, 8.0, 11, 3), (-26.6, 0.5, 0.0, 9.0, 12, 2), (-36.5, 1.0, 0.0, 8.5, 11, 3), (17.2, 1.2, 0.0, 7.6, 11, 3), (26.0, 0.6, 0.0, 8.8, 12, 2),
          (36.0, 1.2, 0.0, 9.0, 11, 3), (46.0, 0.8, 0.0, 8.6, 11, 2), (-46.5, 0.8, 0.0, 9.0, 11, 3)]
for i, y in enumerate(np.arange(-8.5, -92, -9.4)):
    HOUSES.append((-SIDE_X, y, math.pi / 2, 8.6 + 0.8 * math.sin(i * 2.1), 11, 2 + (i % 3 != 1)))
    HOUSES.append((SIDE_X, y - 2.0, -math.pi / 2, 8.6 + 0.8 * math.cos(i * 1.7), 11, 2 + (i % 3 != 0)))
house_lights = []
for i, (x, y, turn, w, d, floors) in enumerate(HOUSES):
    me, (lx, ly, lz) = townhouse(40 + i, w, d, floors, PLASTERS[(i * 5 + i // 3) % len(PLASTERS)], timbered=i % 3 != 2)
    place(me, (x, y, 0), (0, 0, turn))
    c, s = math.cos(turn), math.sin(turn)
    light = lamp((x + c * lx - s * ly, y + s * lx + c * ly, lz), 45, radius=0.5, reach=11)
    light.data.use_shadow = False
    house_lights.append((light, 45))


# ---------------------------------------------------------------- Buden des Neujahrsmarkts
STALL_WOOD = snowy("Budenholz", (0.16, 0.08, 0.035), (0.36, 0.2, 0.09), 1.2, 1.5, 3, bump=0.4, stretch=(1, 1, 6))
WARE = [plain(f"Ware {i}", c, 0.5, 0, 0.6) for i, c in enumerate(((0.7, 0.06, 0.05), (0.85, 0.55, 0.12), (0.8, 0.75, 0.62), (0.1, 0.3, 0.14)))]


def stall(seed, w=3.4, d=2.4):
    """Marktbude mit offener Theke nach -y, innen warm beleuchtet, Lichterkette an der Traufe."""
    r = np.random.default_rng(seed)
    out = Mesh()
    box(out, (-w / 2, w / 2), (d - 0.08, d), (0, 2.3), M["door"])
    for sx in (-1, 1):
        box(out, sorted((sx * w / 2, sx * (w / 2 - 0.08))), (0, d), (0, 2.3), M["door"])
        box(out, sorted((sx * w / 2, sx * (w / 2 - 0.14))), (-0.02, 0.12), (0, 2.3), M["door"])
    box(out, (-w / 2, w / 2), (0, 0.08), (0, 0.95), M["door"])
    box(out, (-w / 2 - 0.1, w / 2 + 0.1), (-0.32, 0.14), (0.95, 1.01), M["door"])
    box(out, (-w / 2, w / 2), (0, 0.08), (2.02, 2.3), M["door"])
    box(out, (-w / 2 + 0.08, w / 2 - 0.08), (d - 0.13, d - 0.08), (0.2, 2.25), M["arcade"])
    for z in (1.25, 1.7):  # Regale mit Ware
        box(out, (-w / 2 + 0.2, w / 2 - 0.2), (d - 0.5, d - 0.13), (z - 0.03, z), M["door"])
        xs = np.arange(-w / 2 + 0.35, w / 2 - 0.3, 0.2)
        for kind in range(4):
            pick = xs[r.integers(0, 4, len(xs)) == kind]
            balls(out, [(x, d - 0.32, z + 0.075) for x in pick], 0.075, 21 + kind, 8)
    balls(out, [(x, -0.1, 1.07) for x in np.arange(-w / 2 + 0.3, w / 2 - 0.2, 0.32)], 0.06, 21 + int(r.integers(0, 3)), 8)  # Becher auf der Theke
    roof, _ = gable_roof(out, (0, d / 2 - 0.25), (1, 0), w / 2, d / 2 + 0.35, 2.3, 30, eave=0.5, verge=0.3, snow=0.22, seed=seed, icicles=0.35, cols=9)
    balls(out, [roof(-1, 1.0, t) - UP * (0.26 + 0.08 * abs(math.sin(t * 9))) for t in np.linspace(-0.95, 0.95, 21)], 0.045, M["bulb"], 6)
    garland(out, (-w / 2, -0.04, 2.02), (w / 2, -0.04, 2.02), 3, 0.2, bulbs=False, thick=0.06)
    return out.build(f"Bude {seed}", HOUSE_MATS + [STALL_WOOD] + WARE, SMOOTH + (21, 22, 23, 24))


STALLS = [(-14.2, -13.5, 0.55), (-17.9, -19.5, 0.95), (-19.8, -26.5, 1.3), (12.8, -12.0, -0.5), (17.6, -17.2, -0.9), (20.2, -24.0, -1.25),
          (21.0, -32.0, -1.45), (-20.5, -34.0, 1.5)]
stall_lights = []
for i, (x, y, turn) in enumerate(STALLS):
    place(stall(70 + i), (x, y, 0), (0, 0, turn))
    c, s = math.cos(turn), math.sin(turn)
    for (lx, ly, lz), energy, far in (((0, 1.3, 1.9), 26, 5), ((0, -1.0, 2.0), 38, 9)):
        light = lamp((x + c * lx - s * ly, y + s * lx + c * ly, lz), energy, radius=0.3, reach=far)
        light.data.use_shadow = False
        stall_lights.append((light, energy))

# ---------------------------------------------------------------- Lichterbaum: ein Mast, von dessen Spitze Lichterketten zum Boden laufen
WARM = plain("Lichterbaum", (1.0, 0.7, 0.36), 1, 0, 16)
CONE_H, CONE_R = 9.2, 2.8
cone = Mesh()
tube(cone, [(0, 0, 0), (0, 0, CONE_H)], [0.09, 0.05], 8, 0)
strings = 14 if DRAFT else 24
for k in range(strings):
    a = 2 * math.pi * k / strings
    foot, top = np.array([math.cos(a) * CONE_R, math.sin(a) * CONE_R, 0.3]), np.array([0, 0, CONE_H - 0.15])
    u = np.linspace(0.02, 1, 20 if DRAFT else 38)
    pts = top + np.outer(u, foot - top) - UP * (0.3 * np.sin(u * math.pi))[:, None]
    balls(cone, pts + rng.normal(0, 0.015, pts.shape), 0.04, 1, 6)
    tube(cone, [top, (top + foot) / 2 - UP * 0.3, foot], [0.008] * 3, 3, 0, steps=6)
    tube(cone, [foot - UP * 0.4, foot], [0.03, 0.03], 5, 0)
for k in range(8):  # Stern auf der Spitze
    for tilt in (0.0, math.pi / 2):
        a = k * math.pi / 4
        d = np.array([math.cos(a) * math.cos(tilt), math.cos(a) * math.sin(tilt), math.sin(a)]) * (0.55 if k % 2 == 0 else 0.34)
        tube(cone, [np.array([0, 0, CONE_H + 0.45]), np.array([0, 0, CONE_H + 0.45]) + d], [0.05, 0.004], 5, 1)
place(cone.build("Lichterbaum", [IRON, WARM], (1,)), (*CONE_AT, 0)).visible_shadow = False
cone_lights = []
for z, energy, far, dist in ((1.4, 190, 16, 0.0), (4.6, 110, 14, 0.0), (7.6, 60, 12, 0.0)):
    light = lamp((CONE_AT[0], CONE_AT[1], z), energy, (1.0, 0.7, 0.4), 1.2, reach=far)
    light.data.use_shadow = z < 2 and not DRAFT
    cone_lights.append((light, energy))

# Laternenmasten am Rand des Platzes
POSTS = [(-10.5, -5.8), (10.5, -5.8), (-23.5, -15.0), (23.8, -14.0), (-25.5, -40.0), (25.5, -42.0), (-13.5, -36.0)]
posts = Mesh()
post_lights = []
for x, y in POSTS:
    tube(posts, [(x, y, 0), (x, y, 0.5), (x, y, 3.5)], [0.11, 0.06, 0.05], 8, 0)
    tube(posts, [(x, y, 3.5), (x, y, 3.92)], [0.1, 0.15], 4, 1)
    tube(posts, [(x, y, 3.92), (x, y, 4.06)], [0.21, 0.04], 4, 0)
    ball(posts, (x, y, 4.07), (0.19, 0.19, 0.06), 2, 8)
    light = lamp((x, y, 3.6), 150, radius=0.35, reach=17)
    light.data.use_shadow = False
    post_lights.append((light, 150))
place(posts.build("Laternen", [IRON, GLASS, SNOW], (2,)))

# Strahler, die die Fassade von unten anleuchten, und einer für den Balkon
floods = [spot((-7.5, -9.5, 0.4), (-6.0, 0, 8.5), 2000, (1.0, 0.72, 0.42), 75, not DRAFT, 34),
          spot((7.5, -9.5, 0.4), (6.0, 0, 8.5), 2000, (1.0, 0.72, 0.42), 75, not DRAFT, 34),
          spot((-6.5, -10.5, 3.2), (0.3, STAGE_Y, Z1 + 1.3), 520, (1.0, 0.72, 0.44), 42, False, 30),
          spot((0.0, -1.6, BAY_PEAK + 0.6), (0, RIDGE_Y, PEAK + 5.5), 900, (1.0, 0.8, 0.56), 60, False, 26)]


# ---------------------------------------------------------------- Die Menge auf dem Platz
def blocked(x, y):
    if math.hypot(x - CONE_AT[0], y - CONE_AT[1]) < CONE_R + 0.7:
        return True
    if any(math.hypot(x - a, y - b) < 2.9 for a, b, _ in STALLS) or any(math.hypot(x - a, y - b) < 0.8 for a, b in POSTS):
        return True
    return y > -5.0 and abs(x) < 6.5


people = []  # (x, y, Drehung, Größe, Netz, hält eine Wunderkerze)
for _ in range(600):
    if len(people) >= (16 if DRAFT else CROWD):
        break
    cx, cy = rng.uniform(-12.5, 12.5), -6.5 - CROWD_DEPTH * rng.random() ** 1.1
    group = int(rng.integers(1, 6))
    for k in range(group):
        a, far = rng.uniform(0, 6.28), 0.0 if k == 0 else rng.uniform(0.55, 1.25)
        x, y = cx + far * math.cos(a) * 1.25, cy + far * math.sin(a) * 0.8
        if blocked(x, y) or any(math.hypot(x - p[0], y - p[1]) < 0.66 for p in people):
            continue
        me, up = crowd_meshes[int(rng.integers(0, len(crowd_meshes)))]
        size = rng.uniform(0.94, 1.1) if rng.random() > 0.2 else rng.uniform(0.58, 0.74)
        turn = math.atan2(0.0 - x, -(STAGE_Y - y)) + rng.normal(0, 0.16)
        people.append((x, y, turn, size, me, up))
crowd = []
for i, (x, y, turn, size, me, up) in enumerate(people):
    crowd.append((place(me, (x, y, float(ground(x, y)) - 0.02), (0, 0, turn), size), turn, rng.uniform(0, 6.28), int(rng.integers(1, 3))))
print("Menschen:", len(people), "mit Wunderkerze:", sum(p[5] for p in people))

# Wunderkerzen: Stab in der erhobenen Hand, Funken wie in silvesternacht.py, nur gröber, weil die Kamera weit weg steht.
# Sie zünden nacheinander vom Rathaus her zur Kamera hin.
SPARK_GLOW = glow_material("Wunderkerzenglut", (1.0, 0.8, 0.5), 60)
sticks, glow, glow_on = Mesh(), Mesh(), []
sparkler = Feuerwerk(seed=5, strength=16.0, thick=0.011, name="Wunderkerzenfunken")
spark_lights = []
for x, y, turn, size, me, up in people:
    if not up:
        continue
    c, s = math.cos(turn), math.sin(turn)
    to_world = lambda p: np.array([x + size * (c * p[0] - s * p[1]), y + size * (s * p[0] + c * p[1]), float(ground(x, y)) - 0.02 + size * p[2]])
    hand, tip = to_world(HAND_UP), to_world(TIP_UP)
    ignite = SPARKS[0] + (SPARKS[1] - SPARKS[0]) * float(np.clip((-6.0 - y) / CROWD_DEPTH, 0, 1)) + rng.uniform(-8, 8)
    tube(sticks, [hand, tip], [0.008, 0.006], 4, 0)
    before = glow.count
    ball(glow, tip, 0.035, 0, 6)
    glow_on += [ignite / 100.0] * (glow.count - before)
    for period in (8, 10, 12, 15, 20, 24, 30, 40):
        count = 8 if DRAFT else 14
        dirs = sparkler.directions(count, 3.0)
        paths = sparkler.fly(tip, dirs, rng.uniform(0.12, 0.42, count), 7, 0.2, 2.5, 5)
        sparkler.trails(paths, (1.0, 0.8, 0.5), rng.integers(0, period, count), rng.uniform(4, 7.5, count), period, first=ignite, tail=0.7, bright=1.0)
    light = lamp(tuple(tip + UP * 0.05), 0, (1.0, 0.8, 0.52), 0.05, reach=6)
    light.data.use_shadow = False
    spark_lights.append((light, ignite, rng.uniform(0, 6.28)))
place(sticks.build("Wunderkerzen", [IRON]))
glow_mesh = glow.build("Wunderkerzenglut", [SPARK_GLOW], (0,))
glow_mesh.attributes.new("an", "FLOAT", "POINT").data.foreach_set("value", glow_on)
place(glow_mesh).visible_shadow = False
sparkler.build()

# ---------------------------------------------------------------- Tannen am Hang hinter der Stadt und zwischen den Häusern
far_firs = [fir(10, 15, 9, 7, 0, 0.75, seed=i).build(f"Tanne fern {i}", [NEEDLE, SNOW, BARK], (1, 2)) for i in range(4)]
tries = 2500 if DRAFT else 9000
cx, cy = rng.uniform(-260, 260, tries), rng.uniform(26, 400, tries)
keep = (rng.random(tries) < 0.25 + 0.75 * smooth(40, 120, cy)) & ~((np.abs(cx - FIRE_AT[0]) < 46) & (np.abs(cy - FIRE_AT[1]) < 26))
spots, cells = [], {}
for x, y in zip(cx[keep], cy[keep]):
    c = (int(x // 6), int(y // 6))
    if any(math.hypot(x - a, y - b) < 4.2 for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b in cells.get((c[0] + i, c[1] + j), [])):
        continue
    cells.setdefault(c, []).append((x, y))
    spots.append((x, y))
for x, y in spots:
    size = rng.uniform(0.9, 1.7)
    place(random.choice(far_firs), (x, y, float(ground(x, y)) - 0.3), (0, 0, rng.uniform(0, 6.28)), (size * 0.92, size * 0.92, size * rng.uniform(0.95, 1.25)))
print("Tannen:", len(spots))

# ---------------------------------------------------------------- Feuerwerk hinter dem Rathaus
# Takt in der Schleife, Art, Farbe, Ort quer (-1 bis 1) und in der Höhe (0 bis 1), Größe in Metern. Jede Bombe zündet bei
# SHOW + Takt zum ersten Mal und danach alle LOOP Bilder wieder. Die Takte liegen auf den Zählzeiten der Musik
# (THEME - 15 * k), die goldene Weide fällt mit Takt 78 auf THEME.
BOMBS = [(3, "paeonie", "rot", -0.62, 0.3, 24), (18, "knistern", "silber", 0.5, 0.12, 18), (33, "ring", "tuerkis", 0.62, 0.6, 23),
         (48, "paeonie", "gold", -0.95, 0.1, 20), (63, "chrysantheme", "silber", -0.42, 0.66, 26), (78, "weide", "gold", 0.0, 0.92, 31),
         (93, "paeonie", "rot", 0.9, 0.25, 22), (108, "palme", "orange", -0.78, 0.45, 24)]
fw = Feuerwerk(seed=23, thick=0.2)
for beat, kind, color, u, v, size in BOMBS:
    x, y = FIRE_AT[0] + u * FIRE_W, FIRE_AT[1] + rng.uniform(-10, 12)
    lx, ly = FIRE_AT[0] + 0.5 * u * FIRE_W + rng.uniform(-4, 4), y - 8 + rng.uniform(-3, 3)
    fw.shell(kind, color, (x, y, FIRE_Z + v * FIRE_H), size, FILM + beat, LOOP, launch=(lx, ly, float(ground(lx, ly))), rise=36)
fw.build()

# ---------------------------------------------------------------- Sterne und Himmel der blauen Stunde
STAR = plain("Stern", (0.95, 0.95, 1.0), 1, 0, 6)
stars = Mesh()
_turn, _lift = rng.uniform(0, 2 * math.pi, 700), np.arcsin(rng.uniform(0.1, 0.97, 700))
dome = np.stack([np.cos(_turn) * np.cos(_lift), np.sin(_turn) * np.cos(_lift), np.sin(_lift)], -1) * 1000
for size in (0.5, 0.75, 1.1):
    balls(stars, dome[rng.random(len(dome)) < (0.4 if size < 1 else 0.1)], size, 0, 4)
place(stars.build("Sterne", [STAR])).visible_shadow = False

world = bpy.data.worlds.new("Blaue Stunde")
scene.world = world
world.use_nodes = True
k = Nodes(world.node_tree)
look = k.new("ShaderNodeTexCoord").outputs["Generated"]
sep = k.new("ShaderNodeSeparateXYZ")
k.put(sep.inputs[0], look)
night = k.ramp(sep.outputs["Z"], [(0.0, (0.05, 0.085, 0.26)), (1.0, (0.002, 0.006, 0.035)), (0.1, (0.022, 0.045, 0.17)), (0.34, (0.007, 0.017, 0.075))])
# Ein Rest Abendlicht hinter dem Hang
DUSK = Vector((0.35, 0.93, 0.03)).normalized()
dusk = k.math("MULTIPLY", k.math("POWER", k.remap(k.vmath("DOT_PRODUCT", look, tuple(DUSK)), 0.4, 1.0), 2.0), k.remap(sep.outputs["Z"], 0.2, 0.0))
seen = k.mix(dusk, night, (0.1, 0.11, 0.3), "ADD")
rays = k.new("ShaderNodeLightPath")
k.put(world.node_tree.nodes["Background"].inputs[0], k.mix(rays.outputs["Is Camera Ray"], (0.1, 0.17, 0.4), seen))
k.put(world.node_tree.nodes["Background"].inputs[1], k.blend(rays.outputs["Is Camera Ray"], 0.75, 1.0))

sun("Himmelslicht", (0.15, 0.35, -1), (0.4, 0.56, 1.0), 0.3, 0.8)
# Das Licht des Feuerwerks: von hinten über die Dächer, dazu ein Schimmer von oben auf den Platz, der keine Schatten wirft
FIRE_LIGHT = 3.2
fire_rim = sun("Feuerwerkslicht", Vector((0, -30, 0)) - Vector((FIRE_AT[0], FIRE_AT[1], FIRE_Z + 0.6 * FIRE_H)), (1, 1, 1), 0.0, 0.25)
fire_fill = sun("Feuerwerksschimmer", (0.0, -0.45, -1), (1, 1, 1), 0.0, 0.8)
fire_fill.use_shadow = False
fire_rim.volume_factor = fire_fill.volume_factor = 0.15

# ---------------------------------------------------------------- Dunst über dem Platz, in dem die Lichter Höfe bekommen
fog = Mesh()
fog.add(np.array([(x, y, z) for x in (-320, 320) for y in (-150, 420) for z in (-3, 90)], float), CUBE)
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
k.put(vol.inputs["Density"], k.remap(sep.outputs["Z"], 45, 0, 0.0003, 0.0024))
place(fog.build("Dunst", [FOG])).display_type = "WIRE"

# ---------------------------------------------------------------- Kamera und Ablauf
cam, cam_data = camera()
(P0, A0, L0), (P1, A1, L1) = [(Vector(p), Vector(a), lens) for p, a, lens in (CAM_START, CAM_END)]
_reach = ((P1 - A0).length / (P0 - A0).length)  # um diesen Faktor wächst der Abstand zu den Bläsern
wanted = {int(x) + d for x in opt.frames.split(",") for d in (-1, 0, 1)} if opt.frames else None
SLIDE = [(0, 0.0), (24, 0.0), (36, 0.14), (54, 0.14), (64, 0.04), (84, 0.04), (94, 0.2), (112, 0.2), (120, 0.0)]  # Zug der Posaune über zwei Takte
prev = None
for f in range(FILM + LOOP + 1):
    if wanted is not None and f not in wanted:
        continue
    phase = 2 * math.pi * (f - FILM) / LOOP
    beat = 2 * math.pi * (f - THEME) / BAR  # ein Takt der Musik

    # Rückwärtsfahrt: Der Abstand wächst gleichmäßig im Verhältnis, so schrumpft das Bild ruhig und nicht erst rasend, dann kaum
    s = float(smooth(PULL[0], PULL[1], f))
    s = s * s * (3 - 2 * s) * 0.5 + s * 0.5
    creep = 0.012 * min(f, PULL[0]) / PULL[0]
    u = (math.exp((s * (1 - creep) + creep) * math.log(_reach)) - 1) / (_reach - 1)
    pos = P0.lerp(P1, u)
    pos.z += 0.5 * math.sin(math.pi * u) * (1 - u)
    quat = (A0.lerp(A1, float(smooth(0.02, 0.9, u))) - pos).to_track_quat("-Z", "Y")
    e = quat.to_euler("XYZ", prev) if prev else quat.to_euler()
    prev = e
    cam.location, cam.rotation_euler = pos, e
    cam_data.lens = L0 + (L1 - L0) * float(smooth(0.0, 0.6, u))
    key(cam, "location", f), key(cam, "rotation_euler", f), key(cam_data, "lens", f)

    # Die Bläser wiegen sich im Takt, die Posaune zieht
    for i, p in enumerate(players):
        sway = math.sin(beat / 2 + i * 0.5)
        p["root"].rotation_euler = (0.035 * math.sin(beat + i * 1.3) - 0.02, 0.07 * sway, p["turn"] + 0.05 * math.sin(beat / 2 + i))
        key(p["root"], "rotation_euler", f)
        if "slide" in p:
            g = (f - THEME) % 120
            j = max(n for n, (at, _) in enumerate(SLIDE) if at <= g)
            (a0, v0), (a1, v1) = SLIDE[j], SLIDE[min(j + 1, len(SLIDE) - 1)]
            move = v0 + (v1 - v0) * float(smooth(a0, min(a0 + 8, a1) if a1 > a0 else a0 + 1, g))
            p["slide"].location = tuple(SLIDE_DIR * move)
            key(p["slide"], "location", f)

    # Glocke: schwingt mit einem Takt je Hin und Her, der Klöppel läuft etwas nach
    swing = 0.62 * float(smooth(BELL_FROM, BELL_FROM + 70, f))
    bell_pivot.rotation_euler = (0, swing * math.sin(beat + math.pi / 2), 0)
    clapper_pivot.rotation_euler = (0, -0.75 * swing * math.sin(beat + math.pi / 2 - 0.9), 0)
    key(bell_pivot, "rotation_euler", f), key(clapper_pivot, "rotation_euler", f)

    # Menschen: leichtes Wiegen und Wippen
    for ob, turn, ph, speed in crowd:
        ob.rotation_euler = (0.03 * math.sin(phase * speed + ph), 0.04 * math.sin(phase * speed * 2 + ph * 1.7), turn + 0.07 * math.sin(phase + ph * 2.3))
        key(ob, "rotation_euler", f)

    # Wunderkerzen
    n = SPARK_GLOW.node_tree.nodes
    n["Zeit"].outputs[0].default_value = min(f, FILM + 30) / 100.0
    n["Phase"].outputs[0].default_value = phase * 9
    key(n["Zeit"].outputs[0], "default_value", f), key(n["Phase"].outputs[0], "default_value", f)
    sparkler.animate(f)
    for light, ignite, ph in spark_lights:
        on = float(smooth(ignite, ignite + 6, f))
        light.data.energy = 7 * on * (1 + 0.3 * math.sin(phase * 7 + ph) + 0.2 * math.sin(phase * 13 + ph * 2) + 0.15 * math.sin(phase * 29 + ph * 3))
        key(light.data, "energy", f)

    # Feuerwerk und sein Licht
    rgb = fw.animate(f)
    strength = float(rgb.max())
    for data, share in ((fire_rim, 1.0), (fire_fill, 0.3)):
        data.color = tuple(rgb / strength) if strength > 1e-4 else (1, 1, 1)
        data.energy = FIRE_LIGHT * strength * share
        key(data, "color", f), key(data, "energy", f)

    # Alle warmen Lichter flackern ein wenig
    for i, (light, energy) in enumerate(hall_lights + house_lights + stall_lights + cone_lights + post_lights):
        light.data.energy = energy * (1 + 0.05 * math.sin(phase * 2 + i) + 0.03 * math.sin(phase * 5 + i * 1.7))
        key(light.data, "energy", f)

render(exposure=0.6, fog_end=420)

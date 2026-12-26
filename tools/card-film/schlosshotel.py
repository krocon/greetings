"""Baut und rendert den Kartenfilm "Schlosshotel": Silvesternacht in einem Schlosshotel im verschneiten Park.

Die Kamera umkreist langsam und aus weiter Ferne das beleuchtete Schloss im Park, sinkt über den verschneiten Hof
zum Portal, die Flügel öffnen sich, und sie gleitet durch die Vorhalle in die detailreiche Kaminhalle. Dort fällt der
Blick zunächst geradeaus durch das große viergeteilte Bogenfenster auf das Silvesterfeuerwerk und schwenkt dann um
90 Grad nach rechts zum monumentalen Renaissance-Kamin an der Westwand: Ein Paar auf dem Ledersofa nimmt sich im
Feuerschein in den Arm.

Das Schloss und die Kaminhalle orientieren sich frei am Vorbild des Schlosshotels Kronberg (Schloss Friedrichshof):
grauer Bruchstein mit hellem Sandstein, Schieferdächer, Turm mit Holzgalerie, Treppengiebel, Portal mit Doppelsäulen,
Kassettendecke auf Steinkonsolen, Werksteinkamin mit bemalter Haube, Schachbrett-Marmorboden, Perserteppich, Vitrine
und Wandteppich. Maße, Grundriss, Park und das Paar sind frei komponiert.
Aufruf und Bausteine siehe bausteine.py, das Feuerwerk steht in feuerwerk.py.

Maße: 1 Einheit ist ein Meter, der Hof liegt auf z = 0, die Fassade bei y = 0, draußen ist y < 0.
Zum Ausprobieren: SCHLOSS_ENTWURF=1 baut weniger Park und lässt die Schatten der Strahler weg, SCHLOSS_NUR=halle baut
nur das Schloss mit seinen Räumen ohne Park und Dunst, SCHLOSS_BLICK="x,y,z,zielx,ziely,zielz,brennweite" stellt die
Kamera für alle Bilder fest.
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bausteine import *  # noqa: E402,F403  bringt auch bpy, math, np, Matrix und Vector mit
from feuerwerk import Feuerwerk  # noqa: E402

rng = np.random.default_rng(1231)
random.seed(1231)
tall = opt.format == "tall"
DRAFT = bool(os.environ.get("SCHLOSS_ENTWURF"))
ONLY = os.environ.get("SCHLOSS_NUR", "")
UP = np.array([0, 0, 1.0])
CUBE = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]


def sm(a, b, x):
    return float(smooth(a, b, x))


# ---------------------------------------------------------------- Zeitplan (Bilder bei 30 je Sekunde)
# Die Musik (tools/card-music/schlosshotel.mjs) rechnet mit denselben Bildern, beide Seiten nur gemeinsam ändern.
BEAT = 15  # halbe Sekunde (15 Bilder)
THEME = 288  # 9,6 s: Gruß und Donauwalzer, das Paar liegt sich vor dem Kamin im Arm, die goldene Bombe zündet
SHOW = FILM - LOOP  # 210 (7,0 s): Beginn des großen Feuerwerks, sein Muster wiederholt sich alle LOOP Bilder (4,0 s)
DOOR = (108, 144)  # die Flügel des Portals schwingen auf (3,6 – 4,8 s)
ENTER = 154  # 5,13 s: die Kamera gleitet durch das Portal in die Vorhalle
GLANCE = (182, 224)  # 6,07 – 7,47 s: ruhiger Blick geradeaus durch das große Bogenfenster auf das Feuerwerk
TURN90 = (224, 286)  # 7,47 – 9,53 s: weicher 90°-Schwenk nach rechts zum Kamin an der Westwand
EMBRACE = (232, 282)  # 7,73 – 9,40 s: die beiden wenden sich vom Fenster ab und nehmen sich in den Arm
ARRIVE = 286  # 9,53 s: die Kamera steht vor dem Gruß (9,6 s) vollständig still

# ---------------------------------------------------------------- Maße
F = 0.6  # Fußboden des Erdgeschosses über dem Hof
MX0, MX1, MY0, MY1 = -9.5, 14.0, 0.0, 13.0  # Hauptbau
M_EAVE, M_PITCH = 12.4, 54.0
M_MID = (MY0 + MY1) / 2
M_PEAK = M_EAVE + 0.15 + (MY1 - MY0) / 2 * math.tan(math.radians(M_PITCH))
THICK = 0.7  # Außenmauer
HX0, HX1, HY0, HY1, H_TOP = -5.4, 4.0, THICK, 11.4, F + 6.0  # Kaminhalle (wie im Vorbild: Fenster Süd, Kamin West)
WIN_X, WIN_HW, WIN_SILL, WIN_SPRING, WIN_RISE = 0.15, 2.75, F + 0.85, F + 3.65, 1.65  # viergeteiltes Bogenfenster
DOOR_X, DOOR_HW, DOOR_H, DOOR_RISE = 6.8, 1.15, F + 3.0, 0.7  # Portal
VX0, VX1, VY1, V_TOP = 4.3, 9.3, 6.4, F + 4.3  # Vorhalle
ARCH_Y, ARCH_HW, ARCH_SPRING, ARCH_RISE = 3.9, 1.55, F + 2.6, 0.95  # Bogen von der Vorhalle in die Halle
PX0, PX1, PY = 4.3, 9.3, -3.8  # Vorbau des Portals
TX0, TX1, TY0, TY1 = -16.5, -9.5, -3.2, 3.8  # Turm
TCX, TCY, THW = (TX0 + TX1) / 2, (TY0 + TY1) / 2, (TX1 - TX0) / 2
T_GALLERY, T_EAVE, T_TOP = 21.0, 24.4, 36.5  # Boden der Galerie, Traufe und Spitze des Zeltdachs
FIRE_Y = 4.55  # Mitte des Kamins an der Westwand (90° rechts neben dem Bogenfenster)
SEAT = 0.44  # Sitzhöhe der Sofas


def toward(azimuth, elevation, distance=1.0):
    """Richtung aus Grad: 0 schaut nach +y, positive Winkel drehen nach rechts."""
    az, el = math.radians(azimuth), math.radians(elevation)
    return Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el))) * distance


# ---------------------------------------------------------------- Helfer (Wall, box, balls, shell, lathe und Nodes wie in koenigstein.py)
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


def arch_top(u0, u1, spring, rise, u):
    """Höhe eines Korbbogens über der Stelle u."""
    t = (u - (u0 + u1) / 2) / ((u1 - u0) / 2)
    return spring + rise * math.sqrt(max(1 - t * t, 0.0))


def pierced(out, wall, u, v, n, holes, mat, steps=16):
    """Wandscheibe mit Öffnungen. holes: (u0, u1, v0, v1, Stich): rechteckig von v0 bis v1, darüber ein Bogen der Höhe Stich."""
    edge = u[0]
    for u0, u1, v0, v1, rise in sorted(holes):
        if u0 > edge:
            wall.slab(out, (edge, u0), v, n, mat)
        if v0 > v[0]:
            wall.slab(out, (u0, u1), (v[0], v0), n, mat)
        if rise:
            xs = np.linspace(u0, u1, steps + 1)
            for a, b in zip(xs[:-1], xs[1:]):
                top = max(arch_top(u0, u1, v1, rise, a), arch_top(u0, u1, v1, rise, b))  # nie in die Öffnung ragen, den Rest deckt der Bogenrahmen
                if top < v[1]:
                    wall.slab(out, (a, b), (top, v[1]), n, mat)
        elif v1 < v[1]:
            wall.slab(out, (u0, u1), (v1, v[1]), n, mat)
        edge = u1
    if edge < u[1]:
        wall.slab(out, (edge, u[1]), v, n, mat)


def arch_band(out, wall, u0, u1, spring, rise, width, n, mat, seg=18, key=None):
    """Bogenrahmen aus Keilsteinen um eine Öffnung, auf Wunsch mit einem Schlussstein aus dem Material key."""
    mid, hw = (u0 + u1) / 2, (u1 - u0) / 2
    ang = np.linspace(0, math.pi, seg + 1)
    for i, (a, b) in enumerate(zip(ang[:-1], ang[1:])):
        pts = []
        for t in (a, b):
            for grow in (0.0, width):
                for depth in n:
                    pts.append(wall.at(mid - (hw + grow) * math.cos(t), spring + (rise + grow) * math.sin(t), depth))
        out.add(pts, CUBE, mat)
    if key is not None:
        wall.slab(out, (mid - 0.2, mid + 0.2), (spring + rise - 0.06, spring + rise + width + 0.16), (min(n), max(n) + 0.06), key)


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

    def xyz(self, vector):
        node = self.new("ShaderNodeSeparateXYZ")
        self.put(node.inputs[0], vector)
        return node.outputs

    def join(self, x, y, z=0.0):
        node = self.new("ShaderNodeCombineXYZ")
        for socket, value in zip(node.inputs, (x, y, z)):
            self.put(socket, value)
        return node.outputs[0]

    def bump(self, height, strength, distance, target):
        node = self.new("ShaderNodeBump")
        node.inputs["Strength"].default_value, node.inputs["Distance"].default_value = strength, distance
        self.put(node.inputs["Height"], height)
        self.put(target, node.outputs[0])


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


def glow(loc, energy, color=(1.0, 0.6, 0.26), radius=0.3, reach=12.0, shadow=False):
    """Warmes Punktlicht mit begrenzter Reichweite."""
    light = lamp(loc, energy, color, radius, reach)
    light.data.use_shadow = shadow
    return light


# ---------------------------------------------------------------- Das Paar am Kamin: fein modellierte Figuren in Abendgarderobe
def _skin_mat():
    mat, _, _, bsdf = material("Haut fein")
    k = Nodes(mat.node_tree)
    tex = k.noise(k.new("ShaderNodeTexCoord").outputs["Object"], 16.0, 3)
    k.put(bsdf.inputs["Base Color"], k.ramp(tex, [(0.2, (0.76, 0.48, 0.34)), (0.8, (0.86, 0.58, 0.43))]))
    bsdf.inputs["Roughness"].default_value = 0.62
    bsdf.inputs["Sheen Weight"].default_value = 0.12
    return mat


def _hair_mat(name, dark, light, rough=0.46, coat=0.14):
    mat, _, _, bsdf = material(name)
    k = Nodes(mat.node_tree)
    mp = k.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (18.0, 18.0, 2.5)
    k.put(mp.inputs[0], k.new("ShaderNodeTexCoord").outputs["Object"])
    tex = k.noise(mp.outputs[0], 4.0, 5)
    k.put(bsdf.inputs["Base Color"], k.ramp(tex, [(0.25, dark), (0.78, light)]))
    bsdf.inputs["Roughness"].default_value = rough
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.42
    k.bump(tex, 0.12, 0.006, bsdf.inputs["Normal"])
    return mat


def _fabric_mat(name, dark, light, rough=0.82, sheen=0.85, coat=0.0, scale=28.0, bump=0.14):
    mat, _, _, bsdf = material(name)
    k = Nodes(mat.node_tree)
    tex = k.noise(k.new("ShaderNodeTexCoord").outputs["Object"], scale, 4)
    k.put(bsdf.inputs["Base Color"], k.ramp(tex, [(0.25, dark), (0.78, light)]))
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Sheen Weight"].default_value = sheen
    if coat and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.25
    if bump:
        k.bump(tex, bump, 0.006, bsdf.inputs["Normal"])
    return mat


SKIN_MAT = _skin_mat()
HAIR_SHE = _hair_mat("Haar Kastanie", (0.14, 0.038, 0.012), (0.34, 0.11, 0.032), 0.45, 0.16)
HAIR_HE = _hair_mat("Haar Espresso", (0.025, 0.015, 0.01), (0.072, 0.042, 0.024), 0.5, 0.1)
GOWN_MAT = _fabric_mat("Abendkleid Smaragd", (0.006, 0.105, 0.062), (0.02, 0.21, 0.125), 0.78, 0.95, 0.0, 32.0, 0.12)
STOLE_MAT = _fabric_mat("Stola Champagner", (0.72, 0.5, 0.2), (0.94, 0.74, 0.36), 0.48, 0.8, 0.1, 40.0, 0.08)
TUX_MAT = _fabric_mat("Smoking Wolle", (0.012, 0.02, 0.062), (0.028, 0.042, 0.11), 0.8, 0.45, 0.0, 48.0, 0.1)
SATIN_MAT = _fabric_mat("Smoking Revers", (0.008, 0.014, 0.048), (0.02, 0.03, 0.08), 0.24, 0.25, 0.3, 36.0, 0.03)
SHIRT_MAT = _fabric_mat("Hemd Weiß", (0.86, 0.82, 0.75), (0.96, 0.92, 0.86), 0.54, 0.2, 0.0, 50.0, 0.04)
PANTS_MAT = _fabric_mat("Anzughose", (0.012, 0.016, 0.042), (0.026, 0.032, 0.068), 0.76, 0.35, 0.0, 45.0, 0.08)
STOCK_MAT = plain("Strumpf", (0.04, 0.028, 0.03), 0.6, sheen=0.4)
PUMP_MAT = plain("Abendschuh", (0.28, 0.018, 0.035), 0.22, 0.05)
SHOE_MAT = plain("Lackschuh", (0.02, 0.014, 0.01), 0.16, 0.05)
PEARL_MAT = plain("Perle", (0.95, 0.92, 0.84), 0.12, 0.05, sheen=0.4)
JEWEL_GOLD = plain("Schmuckgold", (0.9, 0.64, 0.22), 0.18, 0.95)
EYE_MAT = plain("Auge dunkel", (0.012, 0.01, 0.014), 0.06)
GLINT_MAT = plain("Glanzlicht", (1.0, 1.0, 1.0), 1, 0, 2.5)
LIP_MAT = plain("Lippen", (0.48, 0.13, 0.12), 0.45)

FIG_MATS = [SKIN_MAT, HAIR_SHE, HAIR_HE, GOWN_MAT, STOLE_MAT, TUX_MAT, SATIN_MAT, SHIRT_MAT, PANTS_MAT,
            STOCK_MAT, PUMP_MAT, SHOE_MAT, PEARL_MAT, JEWEL_GOLD, EYE_MAT, GLINT_MAT, LIP_MAT]
FM = {k: i for i, k in enumerate(("skin", "hair_f", "hair_m", "gown", "stole", "tux", "satin", "shirt", "pants",
                                  "stock", "pump", "shoe", "pearl", "gold", "eye", "glint", "lip"))}
FIG_SMOOTH = tuple(range(len(FIG_MATS)))


def loft(out, sections, mat, seg=24, cap=(True, True)):
    """Glatter Körper durch eine Reihe elliptischer Querschnitte: (cx, cy, cz, rx, ry) optional mit (back_pinch, tilt_x).
    Rein aus Vierecken aufgebaut, damit Subdivision Surface ohne Pol-Falten sauber glättet."""
    secs = list(sections)
    if cap[0]:
        s = secs[0]
        secs.insert(0, (s[0], s[1], s[2], s[3] * 0.02, s[4] * 0.02, 0.0, s[6] if len(s) > 6 else 0.0))
    if cap[1]:
        s = secs[-1]
        secs.append((s[0], s[1], s[2], s[3] * 0.02, s[4] * 0.02, 0.0, s[6] if len(s) > 6 else 0.0))
    th = np.linspace(0, 2 * math.pi, seg, endpoint=False)
    ct, st = np.cos(th), np.sin(th)
    rings = []
    for sec in secs:
        cx, cy, cz, rx, ry = sec[:5]
        back_pinch = sec[5] if len(sec) > 5 else 0.0
        tilt_x = sec[6] if len(sec) > 6 else 0.0
        r_mod = 1.0 - back_pinch * np.maximum(st, 0.0) * (1.0 - np.abs(ct))
        x = cx + rx * ct * r_mod
        dy = ry * st * r_mod
        y = cy + dy * math.cos(tilt_x)
        z = cz + dy * math.sin(tilt_x)
        rings.append(np.stack([x, y, z], -1))
    rings = np.array(rings)
    n = len(rings)
    idx = np.arange(n * seg).reshape(n, seg)
    nxt = np.roll(idx, -1, 1)
    quads = np.stack([idx[:-1], nxt[:-1], nxt[1:], idx[1:]], -1).reshape(-1, 4)
    out.add(rings.reshape(-1, 3), quads, mat)


def smooth_part(name, mesh, loc, parent, subdiv=1):
    """Baut ein weich unterteiltes Teilobjekt ohne scharfe Kanten."""
    ob = place(mesh.build(name, FIG_MATS, FIG_SMOOTH), loc, parent=parent)
    if subdiv > 0:
        mod = ob.modifiers.new("sub", "SUBSURF")
        mod.levels = mod.render_levels = subdiv
        bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        ob.modifiers.clear()
        ob.data = me
    return ob


def _empty(name, loc, parent):
    ob = place(None, loc, parent=parent)
    ob.name = name
    return ob


def _sculpt_hand(out, z_wrist, sx, scale=1.0):
    """Fein modellierte Hand (flache Handfläche, sanft gekrümmte Finger, Daumen) am Ende des Unterarms."""
    s = scale
    # Handfläche
    loft(out, [
        (0.0, 0.0, z_wrist, 0.024 * s, 0.018 * s),
        (0.0, -0.004 * s, z_wrist - 0.032 * s, 0.033 * s, 0.017 * s),
        (0.0, -0.01 * s, z_wrist - 0.068 * s, 0.034 * s, 0.015 * s),
        (0.0, -0.022 * s, z_wrist - 0.095 * s, 0.024 * s, 0.011 * s),
    ], FM["skin"], seg=14)
    # Vier zart gebogene Finger
    for k, (fx, fl, fr) in enumerate(((-0.022, 0.056, 0.0068), (-0.007, 0.064, 0.0072), (0.009, 0.061, 0.007), (0.023, 0.048, 0.0062))):
        pts = [
            (fx * s, -0.012 * s, z_wrist - 0.066 * s),
            (fx * s, -0.024 * s, z_wrist - (0.066 + fl * 0.55) * s),
            (fx * s, -0.038 * s, z_wrist - (0.066 + fl) * s),
        ]
        tube(out, pts, [fr * s, fr * 0.88 * s, fr * 0.65 * s], 8, FM["skin"], steps=3)
        ball(out, pts[-1], fr * 0.65 * s, FM["skin"], 8)
    # Daumen auf der Innenseite (Richtung -sx)
    t_pts = [
        (-sx * 0.024 * s, -0.014 * s, z_wrist - 0.026 * s),
        (-sx * 0.038 * s, -0.03 * s, z_wrist - 0.054 * s),
        (-sx * 0.032 * s, -0.044 * s, z_wrist - 0.074 * s),
    ]
    tube(out, t_pts, [0.01 * s, 0.0085 * s, 0.0068 * s], 8, FM["skin"], steps=3)
    ball(out, t_pts[-1], 0.0068 * s, FM["skin"], 8)


def seated(name, female):
    """Anatomisch fein proportionierte sitzende Figur in Abendgarderobe, Blick nach -y, Ursprung auf der Sitzfläche.

    Verwendet weiche Loft-Körper, nahtlose Schulter-/Ellbogenübergänge ohne Gliederpuppen-Absätze, echte
    Gewanddetails (Smaragd-Samtkleid, warme Champagner-Seidenstola, hochgesteckter Chignon mit Gold-Perlen-Kamm;
    Mitternachts-Smoking mit Satinkragen, weißem Hemdkragen und Manschetten) sowie analytische 2-Gelenk-IK.
    """
    root = _empty(name, (0, 0, 0), None)
    root.scale = (1.07, 1.07, 1.07)  # volle, stattliche Sitzpräsenz über der Sofalehne
    up_z = 0.09
    up = _empty(name + " Oberkörper", (0, 0, up_z), root)
    l1, l2 = (0.255, 0.235) if female else (0.285, 0.255)
    sh_at = (0.142, 0.006, 0.432) if female else (0.176, 0.005, 0.456)
    neck_z = 0.545 if female else 0.592
    fig = dict(root=root, up=up, female=female, arms=[], eyes=[], l1=l1, l2=l2, sh_at=sh_at)

    # ---- Beine und Rock/Hose
    legs = Mesh()
    if female:
        loft(legs, [
            (0.0, 0.02, 0.0, 0.18, 0.145),
            (0.0, -0.1, 0.07, 0.195, 0.17),
            (0.0, -0.28, 0.06, 0.188, 0.145),
            (0.0, -0.41, -0.02, 0.175, 0.105),
            (0.0, -0.45, -0.22, 0.165, 0.095),
            (0.0, -0.47, -0.35, 0.185, 0.105),
        ], FM["gown"], seg=24)
        for sx in (-1, 1):
            tube(legs, [(sx * 0.075, -0.44, -0.28), (sx * 0.07, -0.47, -0.42)], [0.044, 0.034], 12, FM["stock"])
            loft(legs, [
                (sx * 0.07, -0.46, -0.42, 0.034, 0.045),
                (sx * 0.07, -0.52, -0.435, 0.036, 0.075),
                (sx * 0.07, -0.59, -0.435, 0.022, 0.032),
            ], FM["pump"], seg=12)
    else:
        for sx in (-1, 1):
            tube(legs, [(sx * 0.095, 0.02, 0.08), (sx * 0.102, -0.22, 0.088), (sx * 0.105, -0.42, 0.075)], [0.086, 0.078, 0.068], 14, FM["pants"], steps=3)
            tube(legs, [(sx * 0.105, -0.43, 0.065), (sx * 0.10, -0.46, -0.2), (sx * 0.095, -0.47, -0.4)], [0.066, 0.056, 0.048], 14, FM["pants"], steps=3)
            loft(legs, [
                (sx * 0.095, -0.46, -0.41, 0.042, 0.055),
                (sx * 0.095, -0.54, -0.425, 0.044, 0.088),
                (sx * 0.095, -0.62, -0.428, 0.03, 0.035),
            ], FM["shoe"], seg=12)
    smooth_part(name + " Beine", legs, (0, 0, 0), root, subdiv=1)

    # ---- Oberkörper (Rumpf, Kleid / Smoking, fließende Stola / Hemdkragen, schlanker Hals)
    torso = Mesh()
    if female:
        # Tailliertes Smaragd-Samtkleid mit sanftem V-Rücken
        loft(torso, [
            (0.0, 0.0, -0.04, 0.168, 0.125, 0.0),
            (0.0, -0.005, 0.06, 0.148, 0.108, 0.05),
            (0.0, -0.008, 0.18, 0.118, 0.088, 0.09),
            (0.0, -0.005, 0.30, 0.138, 0.102, 0.07),
            (0.0, -0.008, 0.39, 0.152, 0.106, 0.04),
        ], FM["gown"], seg=26)
        # Feine goldene Rücken-Dekolleté-Kante
        trim = [(0.148 * math.sin(a), 0.09 * math.cos(a) - 0.004, 0.382 + 0.055 * abs(math.sin(a))) for a in np.linspace(-1.25, 1.25, 17)]
        tube(torso, trim, [0.0055] * 17, 6, FM["gold"])
        # Natürliche sanft abfallende Schultern und schlanker Hals (Haut, ohne vorstehende Kugeln)
        loft(torso, [
            (0.0, -0.004, 0.36, 0.144, 0.096, 0.05),
            (0.0, 0.002, 0.435, 0.162, 0.084, 0.03),
            (0.0, 0.004, 0.48, 0.132, 0.068, 0.0),
            (0.0, 0.004, 0.506, 0.055, 0.052, 0.0),
            (0.0, 0.002, 0.552, 0.045, 0.046, 0.0),
            (0.0, -0.002, 0.598, 0.044, 0.045, 0.0),
        ], FM["skin"], seg=24)
        # Fließende goldwarme Champagner-Seidenstola (schmiegt sich weich und eng an Schultern und Rücken an)
        u_s = np.linspace(-1.0, 1.0, 31)
        v_s = np.linspace(0.0, 1.0, 10)
        top_g, bot_g = np.zeros((len(v_s), len(u_s), 3)), np.zeros((len(v_s), len(u_s), 3))
        for j, u in enumerate(u_s):
            ang = u * 1.82
            rad_x = 0.168 + 0.008 * math.cos(u * math.pi * 2)
            rad_y = 0.098 + 0.01 * (1 - u * u)
            for i, v in enumerate(v_s):
                # Oben und unten sanft an den Körper herangezogen, weiche Querfalten dazwischen
                tuck = 1.0 - 0.07 * ((2 * v - 1) ** 2)
                pleat = 0.004 * math.sin(v * math.pi * 3.5 + u * 2.0)
                dip = -0.052 * (1 - u * u) ** 1.35
                zc = 0.445 + dip - 0.175 * v - 0.02 * (u * u) * v
                expand = tuck + pleat * 3.0
                px = math.sin(ang) * rad_x * expand
                py = math.cos(ang) * rad_y * expand + 0.004
                nx, ny = math.sin(ang), math.cos(ang)
                top_g[i, j] = (px + nx * 0.009, py + ny * 0.009, zc)
                bot_g[i, j] = (px - nx * 0.003, py - ny * 0.003, zc)
        shell(torso, top_g, bot_g, FM["stole"])
        for sx in (-1, 1):
            tube(torso, [(sx * 0.096, 0.064, 0.385), (sx * 0.096, 0.018, 0.472), (sx * 0.09, -0.066, 0.42)], [0.0065] * 3, 6, FM["gown"], steps=4)
    else:
        # Maßgeschneiderter Mitternachts-Smoking mit glatter, nahtloser Schulterlinie
        loft(torso, [
            (0.0, 0.0, -0.04, 0.18, 0.128, 0.0),
            (0.0, -0.004, 0.08, 0.174, 0.122, 0.03),
            (0.0, -0.006, 0.21, 0.168, 0.114, 0.045),
            (0.0, -0.004, 0.36, 0.198, 0.122, 0.025),
            (0.0, 0.0, 0.458, 0.224, 0.112, 0.012),
            (0.0, 0.003, 0.505, 0.186, 0.096, 0.0),
            (0.0, 0.005, 0.538, 0.112, 0.082, 0.0),
            (0.0, 0.006, 0.556, 0.078, 0.076, 0.0),
        ], FM["tux"], seg=28)
        collar = [(0.084 * math.sin(a), 0.082 * math.cos(a) + 0.004, 0.55 - 0.028 * max(-math.cos(a), 0.0)) for a in np.linspace(-2.2, 2.2, 23)]
        tube(torso, collar, [0.015] * 23, 8, FM["satin"])
        loft(torso, [
            (0.0, 0.004, 0.54, 0.072, 0.072),
            (0.0, 0.004, 0.578, 0.066, 0.066),
            (0.0, 0.002, 0.584, 0.06, 0.06),
        ], FM["shirt"], seg=22)
        loft(torso, [
            (0.0, 0.002, 0.556, 0.056, 0.058),
            (0.0, 0.0, 0.606, 0.054, 0.056),
            (0.0, -0.003, 0.642, 0.054, 0.056),
        ], FM["skin"], seg=20)
    fig["torso"] = smooth_part(name + " Rumpf", torso, (0, 0, 0), up, subdiv=1)

    # ---- Arme: tief in der Schulter verankert ohne oben abstehende Kugeln!
    for sx in (-1, 1):
        u_mesh = Mesh()
        if female:
            loft(u_mesh, [
                (0, 0, 0.012, 0.028, 0.028),
                (0, 0, -0.01, 0.039, 0.039),
                (0, 0, -l1 * 0.5, 0.036, 0.036),
                (0, 0, -l1 + 0.01, 0.032, 0.032),
                (0, 0, -l1 - 0.02, 0.028, 0.028),
            ], FM["skin"], seg=16)
        else:
            loft(u_mesh, [
                (0, 0, 0.018, 0.038, 0.04),
                (0, 0, -0.012, 0.054, 0.056),
                (0, 0, -l1 * 0.5, 0.05, 0.051),
                (0, 0, -l1 + 0.01, 0.046, 0.047),
                (0, 0, -l1 - 0.028, 0.041, 0.042),
            ], FM["tux"], seg=16)
        shoulder = smooth_part(name + " Oberarm", u_mesh, (sx * sh_at[0], sh_at[1], sh_at[2]), up, subdiv=1)

        f_mesh = Mesh()
        if female:
            loft(f_mesh, [
                (0, 0, 0.028, 0.027, 0.027),
                (0, 0, 0.008, 0.033, 0.033),
                (0, 0, -l2 * 0.48, 0.03, 0.029),
                (0, 0, -l2 + 0.01, 0.023, 0.021),
            ], FM["skin"], seg=16)
            ring = [(0.027 * math.cos(a), 0.024 * math.sin(a), -l2 + 0.022) for a in np.linspace(0, 2 * math.pi, 19)]
            tube(f_mesh, ring, [0.0045] * 19, 6, FM["gold"])
            _sculpt_hand(f_mesh, -l2 + 0.005, sx, 0.92)
        else:
            loft(f_mesh, [
                (0, 0, 0.036, 0.038, 0.038),
                (0, 0, 0.012, 0.047, 0.047),
                (0, 0, -l2 * 0.5, 0.042, 0.042),
                (0, 0, -l2 + 0.026, 0.038, 0.036),
            ], FM["tux"], seg=16)
            loft(f_mesh, [
                (0, 0, -l2 + 0.032, 0.036, 0.034),
                (0, 0, -l2 + 0.004, 0.034, 0.032),
            ], FM["shirt"], seg=16)
            ball(f_mesh, (sx * 0.035, 0.006, -l2 + 0.018), 0.006, FM["gold"], 8)
            _sculpt_hand(f_mesh, -l2 + 0.004, sx, 1.05)
        elbow = smooth_part(name + " Unterarm", f_mesh, (0, 0, -l1), shoulder, subdiv=1)
        fig["arms"].append(dict(shoulder=shoulder, elbow=elbow))

    # ---- Kopf & Frisur (weich verlaufender Nackenansatz, seidige Haarwellen, zarter Chignon)
    hm = Mesh()
    if female:
        loft(hm, [
            (0.0, -0.018, 0.012, 0.036, 0.042),
            (0.0, -0.014, 0.048, 0.062, 0.072),
            (0.0, -0.006, 0.095, 0.078, 0.092),
            (0.0, 0.0, 0.145, 0.082, 0.097),
            (0.0, 0.004, 0.188, 0.074, 0.088),
            (0.0, 0.006, 0.214, 0.042, 0.052),
        ], FM["skin"], seg=24)
        loft(hm, [(0, -0.092, 0.104, 0.011, 0.012), (0, -0.108, 0.092, 0.01, 0.011), (0, -0.094, 0.082, 0.012, 0.008)], FM["skin"], seg=10)
        for sx in (-1, 1):
            ball(hm, (sx * 0.08, 0.002, 0.105), (0.014, 0.02, 0.027), FM["skin"], 10)
            ball(hm, (sx * 0.084, -0.002, 0.074), 0.0065, FM["pearl"], 10)
        # Weich anliegendes Haarvolumen
        loft(hm, [
            (0.0, 0.022, 0.052, 0.071, 0.072),
            (0.0, 0.016, 0.105, 0.086, 0.095),
            (0.0, 0.012, 0.158, 0.09, 0.102),
            (0.0, 0.01, 0.202, 0.081, 0.093),
            (0.0, 0.008, 0.226, 0.044, 0.052),
        ], FM["hair_f"], seg=24)
        # Feine anliegende Haarsträhnen in den Chignon
        for k, ang in enumerate(np.linspace(-1.35, 1.35, 14)):
            sa, ca = math.sin(ang), math.cos(ang)
            lift = 0.042 * (1 - abs(ang) / 1.55)
            pts = [
                (sa * 0.082, -0.042 + 0.042 * abs(sa), 0.165 + lift),
                (sa * 0.088, 0.022 + 0.02 * ca, 0.155 + 0.5 * lift),
                (sa * 0.054, 0.088 + 0.01 * ca, 0.118 + 0.01 * math.cos(k)),
                (sa * 0.018, 0.106, 0.088),
            ]
            tube(hm, pts, [0.012, 0.015, 0.014, 0.011], 8, FM["hair_f"], steps=4)
        # Kompakter, eleganter geflochtener Chignon (symmetrisch und eng am Hinterkopf!)
        for twist, rad_b, z_b, phase_b in ((0.0, 0.039, 0.088, 0.0), (0.25, 0.032, 0.101, 1.5), (-0.25, 0.029, 0.076, 3.0)):
            loop = [(rad_b * math.cos(a), 0.109 + 0.018 * math.sin(a + phase_b), z_b + 0.025 * math.sin(a) + twist * 0.007 * math.cos(a))
                    for a in np.linspace(0, 2 * math.pi, 19)]
            tube(hm, loop, [0.0175] * 19, 8, FM["hair_f"])
        for sx in (-1, 1):
            tube(hm, [(sx * 0.05, 0.072, 0.068), (sx * 0.058, 0.054, 0.026), (sx * 0.052, 0.042, -0.01)], [0.0065, 0.005, 0.003], 6, FM["hair_f"], steps=4)
        # Gebogener Gold-und-Perlen-Haarkamm über dem Chignon
        comb = [(0.048 * math.sin(a), 0.116 + 0.014 * math.cos(a), 0.128 + 0.012 * math.cos(a)) for a in np.linspace(-1.05, 1.05, 13)]
        tube(hm, comb, [0.0042] * 13, 6, FM["gold"])
        for a in np.linspace(-0.85, 0.85, 7):
            ball(hm, (0.049 * math.sin(a), 0.121 + 0.014 * math.cos(a), 0.132 + 0.013 * math.cos(a)), 0.0056 if abs(a) < 0.2 else 0.0042, FM["pearl"], 8)
    else:
        loft(hm, [
            (0.0, -0.018, 0.008, 0.044, 0.048),
            (0.0, -0.014, 0.048, 0.07, 0.078),
            (0.0, -0.006, 0.1, 0.084, 0.098),
            (0.0, 0.0, 0.155, 0.088, 0.104),
            (0.0, 0.004, 0.2, 0.08, 0.094),
            (0.0, 0.006, 0.228, 0.046, 0.056),
        ], FM["skin"], seg=24)
        loft(hm, [(0, -0.098, 0.11, 0.013, 0.014), (0, -0.116, 0.095, 0.012, 0.012), (0, -0.1, 0.084, 0.014, 0.009)], FM["skin"], seg=10)
        for sx in (-1, 1):
            ball(hm, (sx * 0.087, 0.004, 0.112), (0.015, 0.022, 0.03), FM["skin"], 10)
        # Gepflegter, natürlich in den Nacken auslaufender Herrenschnitt (ohne scharfe Topf-Kante!)
        loft(hm, [
            (0.0, 0.025, 0.026, 0.053, 0.045),
            (0.0, 0.026, 0.058, 0.068, 0.068),
            (0.0, 0.022, 0.098, 0.084, 0.088),
            (0.0, 0.014, 0.148, 0.091, 0.102),
            (0.0, 0.006, 0.195, 0.088, 0.103),
            (0.0, -0.004, 0.226, 0.07, 0.084),
            (0.0, -0.006, 0.24, 0.032, 0.04),
        ], FM["hair_m"], seg=24)
        # Sanft konturierte Deckhaar-Wellen (flach anliegend statt dicker Rippen)
        for ang in np.linspace(-1.15, 1.15, 9):
            sa, ca = math.sin(ang), math.cos(ang)
            pts = [
                (sa * 0.075, -0.052 + 0.028 * abs(sa), 0.188 + 0.036 * ca),
                (sa * 0.085, 0.018 + 0.014 * ca, 0.188 + 0.028 * ca),
                (sa * 0.068, 0.082 + 0.012 * ca, 0.125 + 0.018 * ca),
                (sa * 0.05, 0.078, 0.064),
            ]
            tube(hm, pts, [0.009, 0.011, 0.01, 0.0065], 7, FM["hair_m"], steps=3)
    head = smooth_part(name + " Kopf", hm, (0, 0, neck_z), up, subdiv=1)

    # Feine Augen und dezenter Mund (im Dreiviertelprofil sichtbar)
    ey_x, ey_y, ey_z = (0.032, -0.086, 0.118) if female else (0.035, -0.092, 0.124)
    for sx in (-1, 1):
        eye = Mesh()
        ball(eye, (0, 0, 0), 0.0095, FM["eye"], 12)
        ball(eye, (sx * 0.002 + 0.0025, -0.008, 0.003), 0.0028, FM["glint"], 6)
        fig["eyes"].append(place(eye.build(name + " Auge", FIG_MATS, FIG_SMOOTH), (sx * ey_x, ey_y, ey_z), parent=head))
    smile = Mesh()
    m_z, m_y = (0.064, -0.084) if female else (0.066, -0.09)
    line = [(0.018 * t, m_y + 0.005 * t * t, m_z - 0.004 * (1 - t * t)) for t in np.linspace(-1, 1, 9)]
    tube(smile, line, [0.0018] + [0.0036] * 7 + [0.0018], 6, FM["lip"])
    place(smile.build(name + " Mund", FIG_MATS, FIG_SMOOTH), parent=head)
    fig["head"] = head
    return fig


def _solve_arm_ik(fig, arm_idx, hand_world, pole_local):
    """Exakte analytische 2-Gelenk-IK für einen Arm: berechnet exakte Schulter- und Ellbogenwinkel, sodass die Hand
    präzise auf dem Weltpunkt hand_world landet (kein Durchdringen, kein steifes Abstehen)."""
    up_mat = fig["root"].matrix_world @ Matrix.Translation(fig["up"].location) @ fig["up"].rotation_euler.to_matrix().to_4x4()
    sx = -1 if arm_idx == 0 else 1
    sh = Vector((sx * fig["sh_at"][0], fig["sh_at"][1], fig["sh_at"][2]))
    target = up_mat.inverted() @ Vector(hand_world)
    d = target - sh
    l1, l2 = fig["l1"], fig["l2"]
    dist = max(abs(l1 - l2) + 0.015, min(d.length, l1 + l2 - 0.008))
    u_dir = d.normalized()
    # Ebene der Armbeugung über den Polvektor bestimmen
    p_dir = Vector(pole_local)
    perp = p_dir - u_dir * p_dir.dot(u_dir)
    if perp.length < 1e-4:
        perp = Vector((sx, 0.4, -0.2)) - u_dir * Vector((sx, 0.4, -0.2)).dot(u_dir)
    perp.normalize()
    cos_a = max(-0.999, min(0.999, (l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist)))
    sin_a = math.sqrt(max(0.0, 1.0 - cos_a * cos_a))
    elbow_pos = sh + u_dir * (l1 * cos_a) + perp * (l1 * sin_a)
    u = (elbow_pos - sh).normalized()
    w = (target - elbow_pos).normalized()
    # Gelenk-Konvention: Oberarm zeigt entlang lokal -Z, Ellbogen dreht um lokal +X (negativer Winkel beugt nach vorn -Y)
    c = max(-0.9995, min(0.9995, u.dot(w)))
    bend = -math.acos(c)
    v = (w - c * u) / math.sin(bend)
    e = Matrix((v.cross(-u), v, -u)).transposed().to_euler("XYZ")
    return (e.x, e.y, e.z, bend)


def sit_ik(fig, f, x, y, z, heading, lean, head, hand_targets, poles, closed=0.0):
    """Setzt die Figur ins Bild f und löst die beiden Arme über analytische 2-Gelenk-IK auf exakte Weltziele."""
    fig["root"].location, fig["root"].rotation_euler = (x, y, z), (0, 0, heading)
    fig["up"].rotation_euler, fig["head"].rotation_euler = lean, head
    sc = fig["root"].scale[0]
    fig["root"].matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(heading, 4, "Z") @ Matrix.Scale(sc, 4)
    for idx, (arm_ob, target, pole) in enumerate(zip(fig["arms"], hand_targets, poles)):
        ax, ay, az, bend = _solve_arm_ik(fig, idx, target, pole)
        arm_ob["shoulder"].rotation_euler = (ax, ay, az)
        arm_ob["elbow"].rotation_euler = (bend, 0, 0)
    for eye in fig["eyes"]:
        eye.scale = (1 + 0.1 * closed, 1, 1 - 0.85 * closed)
        key(eye, "scale", f)
    key(fig["root"], "location", f)
    for ob in (fig["root"], fig["up"], fig["head"], *(p for a in fig["arms"] for p in a.values())):
        key(ob, "rotation_euler", f)


she, he = seated("Sie", True), seated("Er", False)

# ---------------------------------------------------------------- Das Paar auf dem Sofa vor dem West-Kamin
SOFA = (HX0 + 3.45, FIRE_Y)  # Mitte des Sofas vor dem Kamin an der Westwand (x = -1.95, y = 4.55)
SOFA_FACE = -math.pi / 2  # Blick nach -x (Westen, zum Kamin); +lx liegt Richtung Süden (-y, Bogenfenster), -lx nach Norden (+y)


def on_sofa(lx, ly=0.0, lz=0.0):
    """Weltkoordinaten relativ zur Sofamitte: lx nach links der Sitzenden (-y, Fenster), ly nach hinten (+x, Kamera), lz nach oben."""
    c, s = math.cos(SOFA_FACE), math.sin(SOFA_FACE)
    return np.array([SOFA[0] + lx * c - ly * s, SOFA[1] + lx * s + ly * c, F + SEAT + lz], float)


def blink(f, *frames):
    return max(math.exp(-((f - b) / 2.2) ** 2) for b in frames)


def animate_couple(f, phase):
    """Zuerst schauen beide nach links (Süden) durch das Bogenfenster zum Feuerwerk. Während die Kamera um 90° zum
    Kamin schwenkt (EMBRACE), rücken sie zusammen: Er legt den rechten Arm sanft über ihre Schulter (Hand ruht auf
    ihrer äußeren Schulter/Stola), sie lehnt ihren Kopf an seine Schulter und legt die linke Hand auf seine Brust."""
    near = sm(EMBRACE[0], EMBRACE[0] + 32, f)
    turn = sm(EMBRACE[0] + 4, EMBRACE[1] - 4, f)
    hold = sm(EMBRACE[0] + 8, EMBRACE[1], f)
    watch = 1.0 - turn
    rock, rock2, breath = math.sin(phase), math.sin(phase + 0.85), math.sin(2 * phase)
    gaze = 0.035 * math.sin(3 * phase + 1.0) * watch
    closed = sm(EMBRACE[1] - 14, EMBRACE[1], f)
    sway = 0.011 * rock * turn

    # Er sitzt links (näher zum Fenster, +lx), sie sitzt rechts von ihm (-lx)
    he_lx = 0.27 - 0.075 * near
    she_lx = -0.27 + 0.075 * near
    he_pos = on_sofa(he_lx, 0.05, 0.0)
    she_pos = on_sofa(she_lx, 0.06, 0.0)

    # Ihr Oberkörper neigt sich sanft nach links zu seiner Schulter (+y-Roll = Neigung nach +lx/links)
    she_lean = (0.04 + 0.01 * breath, 0.02 + 0.21 * turn + sway, 0.26 * watch + 0.14 * turn)
    she_head = (-0.06 * watch + 0.05 * turn, 0.24 * turn + 0.012 * rock2, 0.68 * watch + gaze + 0.22 * turn)
    # Seine Haltung: aufrecht und beschützend, neigt den Kopf zärtlich nach rechts an ihr Haar
    he_lean = (0.02 + 0.01 * breath, -0.02 - 0.07 * turn + sway, 0.24 * watch - 0.16 * turn)
    he_head = (-0.06 * watch + 0.12 * turn, -0.17 * turn + 0.012 * rock2, 0.72 * watch + gaze - 0.34 * turn)

    # Exakte Welt-Handziele (weich interpoliert zwischen entspannter Haltung und Umarmung)
    # Ihre Hände: Rechte Hand ruht entspannt im Schoß; linke Hand gleitet von Schoß an seine Brust/Schulter
    she_r_hand = on_sofa(she_lx - 0.12, -0.22, 0.13)
    she_l_rest = on_sofa(she_lx + 0.12, -0.22, 0.13)
    she_l_hug = on_sofa(he_lx - 0.09, -0.14, 0.34)
    she_l_hand = she_l_rest * (1 - turn) + she_l_hug * turn
    sit_ik(she, f, she_pos[0], she_pos[1], she_pos[2], SOFA_FACE, she_lean, she_head,
           [she_r_hand, she_l_hand], [(-0.7, 0.55, -0.25), (0.65, 0.45, -0.35)],
           max(closed, blink(f, 34, 126, 194)))

    # Seine Hände: Linke Hand ruht entspannt am Oberschenkel / leicht zu ihr gewandt;
    # Rechter Arm (Index 0, sx=-1) legt sich im Bogen hinter ihren Schultern entlang und ruht genau auf ihrer äußeren Schulter!
    he_l_rest = on_sofa(he_lx + 0.14, -0.24, 0.14)
    he_l_hug = on_sofa(he_lx + 0.06, -0.26, 0.15)
    he_l_hand = he_l_rest * (1 - turn) + he_l_hug * turn

    he_r_rest = on_sofa(he_lx - 0.15, -0.24, 0.15)
    he_r_mid = on_sofa(she_lx + 0.04, 0.19, 0.45)  # schwingt sauber hinter ihrem Rücken vorbei
    he_r_hug = on_sofa(she_lx - 0.165, 0.02, 0.435)  # ruht weich genau auf ihrer äußeren Schulter/Stola
    he_r_hand = (1 - hold) ** 2 * he_r_rest + 2 * (1 - hold) * hold * he_r_mid + hold ** 2 * he_r_hug
    he_r_pole = (-0.32, 0.88, 0.02 * hold - 0.25 * (1 - hold))
    sit_ik(he, f, he_pos[0], he_pos[1], he_pos[2], SOFA_FACE, he_lean, he_head,
           [he_r_hand, he_l_hand], [he_r_pole, (0.48, 0.55, -0.58)],
           max(closed, blink(f, 68, 152)))


# ---------------------------------------------------------------- Materialien
def masonry(name, dark, light, joint, block=(0.44, 0.2), snow=(1.25, 1.5), bump=0.6):
    """Bruchsteinmauer in Lagen: Jeder Stein hat seinen Ton, in den Fugen sitzt Mörtel, auf Simsen liegt Schnee."""
    mat, _, _, bsdf = material(name)
    k = Nodes(mat.node_tree)
    geo = k.new("ShaderNodeNewGeometry")
    p = k.xyz(geo.outputs["Position"])
    brick = k.new("ShaderNodeTexBrick")
    k.put(brick.inputs["Vector"], k.join(k.math("ADD", p[0], p[1]), p[2]))
    for socket, value in (("Scale", 1.0), ("Mortar Size", 0.016), ("Mortar Smooth", 0.4), ("Brick Width", block[0]), ("Row Height", block[1])):
        brick.inputs[socket].default_value = value
    k.put(brick.inputs["Color1"], dark), k.put(brick.inputs["Color2"], light), k.put(brick.inputs["Mortar"], joint)
    tex = k.noise(geo.outputs["Position"], 3.0, 5)
    stone = k.mix(k.remap(tex, 0.3, 0.75, 0.0, 0.45), brick.outputs["Color"], light)
    lie = k.remap(k.math("MULTIPLY_ADD", tex, 0.5, k.xyz(geo.outputs["Normal"])[2]), snow[0], snow[1])
    k.put(bsdf.inputs["Base Color"], k.mix(lie, stone, (0.8, 0.87, 0.97)))
    bsdf.inputs["Roughness"].default_value = 0.86
    k.bump(k.math("SUBTRACT", k.math("MULTIPLY", tex, 0.6), brick.outputs["Fac"]), bump, 0.05, bsdf.inputs["Normal"])
    return mat


def mottled(name, dark, light, scale, bump=0.0, rough=0.7, stretch=None, metal=0.0, sheen=0.0, emit=0.0):
    """Fleckige Farbe ohne Schnee, für alles unter Dach."""
    mat, _, _, bsdf = material(name)
    k = Nodes(mat.node_tree)
    vec = k.new("ShaderNodeTexCoord").outputs["Object"]
    if stretch:
        mapping = k.new("ShaderNodeMapping")
        mapping.inputs["Scale"].default_value = stretch
        k.put(mapping.inputs[0], vec)
        vec = mapping.outputs[0]
    tex = k.noise(vec, scale, 5)
    color = k.ramp(tex, [(0.32, dark), (0.7, light)])
    k.put(bsdf.inputs["Base Color"], color)
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value, bsdf.inputs["Sheen Weight"].default_value = rough, metal, sheen
    if emit:
        k.put(bsdf.inputs["Emission Color"], color)
        bsdf.inputs["Emission Strength"].default_value = emit
    if bump:
        k.bump(tex, bump, 0.03, bsdf.inputs["Normal"])
    return mat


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
    """Schiefer, auf dem je nach Neigung Schnee liegt: flache Dächer sind weiß, steile fleckig, die Turmhelme fast blank."""
    mat, _, _, bsdf = material(name)
    k = Nodes(mat.node_tree)
    geo = k.new("ShaderNodeNewGeometry")
    patch, fine = k.noise(geo.outputs["Position"], 0.27, 3), k.noise(geo.outputs["Position"], 2.2, 2)
    lie = k.math("ADD", k.math("MULTIPLY_ADD", patch, 0.8, k.xyz(geo.outputs["Normal"])[2]), k.math("MULTIPLY", fine, 0.16))
    snow = k.remap(lie, bare, full)
    stone = k.ramp(k.noise(geo.outputs["Position"], 5.0, 4), [(0.3, (0.022, 0.03, 0.042)), (0.75, (0.07, 0.085, 0.11))])
    k.put(bsdf.inputs["Base Color"], k.mix(snow, stone, (0.8, 0.87, 0.97)))
    k.put(bsdf.inputs["Roughness"], k.blend(snow, 0.38, 0.85))
    k.bump(k.math("MULTIPLY_ADD", fine, 0.25, snow), 0.5, 0.12, bsdf.inputs["Normal"])
    return mat


MASON = masonry("Bruchstein", (0.1, 0.11, 0.105), (0.3, 0.29, 0.25), (0.3, 0.285, 0.25))
BASALT = masonry("Sockel", (0.028, 0.028, 0.033), (0.085, 0.085, 0.09), (0.13, 0.13, 0.13), (0.85, 0.4))
SAND = snowy("Sandstein", (0.4, 0.32, 0.2), (0.62, 0.52, 0.36), 1.22, 1.5, 3.5, bump=0.4)
DRY = mottled("Sandstein unter Dach", (0.4, 0.32, 0.2), (0.62, 0.52, 0.36), 3.5, 0.35, 0.85)
SLATE = slate("Schiefer")
SPIRE = slate("Schiefer am Turm", 0.7, 1.0)  # auf den steilen Helmen bleibt der Schnee nur in Flecken liegen
TIMBER = snowy("Fachwerk", (0.06, 0.03, 0.018), (0.15, 0.08, 0.04), 1.25, 1.5, 6, bump=0.5, stretch=(1, 1, 5))
INFILL = snowy("Gefach", (0.62, 0.58, 0.48), (0.76, 0.72, 0.6), 1.3, 1.6, 2.5, bump=0.1)
FRAME = snowy("Fensterholz", (0.5, 0.47, 0.4), (0.66, 0.63, 0.55), 1.1, 1.4, 2, bump=0.1)
OAK = mottled("Eiche", (0.07, 0.03, 0.012), (0.2, 0.09, 0.035), 2.2, 0.45, 0.5, (4, 4, 0.5))
PANE = window_glow("Fenster", 2.3)
DIM_PANE = window_glow("Fenster matt", 0.7, (0.9, 0.4, 0.1), (1.0, 0.6, 0.25))
DARK_PANE = plain("Fenster dunkel", (0.012, 0.02, 0.045), 0.12)
GLOBE = plain("Laternenkugel", (1.0, 0.7, 0.36), 1, 0, 22)
DIAL = plain("Zifferblatt", (0.5, 0.66, 0.9), 0.4, 0, 1.3)
M = dict(wall=0, sand=1, slate=2, snow=3, pane=4, frame=5, base=6, timber=7, gold=8, iron=9, dark=10, door=11, dim=12, infill=13, globe=14,
         dial=15, dry=16, spire=17)
CASTLE_MATS = [MASON, SAND, SLATE, SNOW, PANE, FRAME, BASALT, TIMBER, GOLD, IRON, DARK_PANE, OAK, DIM_PANE, INFILL, GLOBE, DIAL, DRY, SPIRE]
SMOOTH = (M["snow"], M["gold"], M["globe"])


# ---------------------------------------------------------------- Bauteile (wie in koenigstein.py, hier in Bruchstein und hellem Sandstein)
def snowcap(out, wall, u, v, width, n=0.1, deep=0.11, high=0.065):
    """Schneepolster auf einem Sims."""
    ball(out, wall.at(u, v, n), np.abs(wall.right) * width / 2 + np.abs(wall.normal) * deep + UP * high, M["snow"], 10)


def window(out, wall, u, v, ww, wh, pane="pane", stone=True, bars=(1, 1), transom=0.66, hood=True, sill=True):
    """Fenster mit Gewände aus Sandstein, Fensterkreuz, Verdachung und Schnee auf der Sohlbank."""
    l, r, b, t = u - ww / 2, u + ww / 2, v - wh / 2, v + wh / 2
    f, fm = (0.17, M["sand"]) if stone else (0.08, M["frame"])
    wall.slab(out, (l, r), (b, t), (0.0, 0.025), M[pane])
    for u0, u1, v0, v1 in ((l - f, l, b, t), (r, r + f, b, t), (l - f, r + f, t, t + f)):
        wall.slab(out, (u0, u1), (v0, v1), (0.0, 0.09), fm)
    for k in range(1, bars[0] + 1):
        x = l + ww * k / (bars[0] + 1)
        wall.slab(out, (x - 0.04, x + 0.04), (b, t), (0.025, 0.07), fm if stone else M["frame"])
    for k in range(1, bars[1] + 1):
        y = b + wh * (transom if bars[1] == 1 else k / (bars[1] + 1))
        wall.slab(out, (l, r), (y - 0.04, y + 0.04), (0.025, 0.07), fm if stone else M["frame"])
    if sill:
        wall.slab(out, (l - f - 0.07, r + f + 0.07), (b - 0.14, b), (0.0, 0.19), fm)
        snowcap(out, wall, u, b + 0.01, ww * 1.1 + 2 * f)
    if hood:
        wall.slab(out, (l - f - 0.09, r + f + 0.09), (t + f, t + f + 0.1), (0.0, 0.17), fm)
        snowcap(out, wall, u, t + f + 0.1, ww * 1.05 + 2 * f, 0.09, 0.09, 0.05)


def quoins(out, cx, cy, sx, sy, z0, z1, step=0.5):
    """Eckquader aus Sandstein, abwechselnd lang und kurz. (sx, sy) zeigt von der Ecke nach außen."""
    for k, z in enumerate(np.arange(z0, z1 - step * 0.8, step)):
        la, lb = (0.95, 0.5) if k % 2 == 0 else (0.5, 0.95)
        box(out, (cx + sx * 0.05, cx - sx * la), (cy + sy * 0.05, cy - sy * lb), (z, z + step * 0.84), M["sand"])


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
        wall.slab(out, (-h, h), (v0 + i * rise - 0.02, top), (-thick, 0.0), M["wall"])
        inner = half - (i + 1) * run if i < steps - 1 else run * 0.62 if i == steps - 1 else 0.0
        for sx in (-1, 1):
            wall.slab(out, (sx * (h - 0.3), sx * h), (v0 + i * rise, top), (0.0, 0.04), M["sand"])  # heller Rand der Stufe
            if i < steps:
                wall.slab(out, (sx * inner, sx * (h + 0.07)), (top, top + 0.13), (-thick - 0.06, 0.07), M["sand"])
                mid = sx * (inner + h) / 2
                ball(out, wall.at(mid, top + 0.15, -thick / 2), np.abs(wall.right) * (h - inner) * 0.5 + np.abs(wall.normal) * thick * 0.62 + UP * 0.13, M["snow"], 10)
                wall.slab(out, (sx * (h - 0.3), sx * (h + 0.02)), (top + 0.13, top + 0.47), (-thick / 2 - 0.16, -thick / 2 + 0.16), M["sand"])
                ball(out, wall.at(sx * (h - 0.14), top + 0.6, -thick / 2), 0.15, M["sand"], 8)
    crown = v0 + (steps + 1) * rise + 0.5
    wall.slab(out, (-run * 0.62 - 0.07, run * 0.62 + 0.07), (crown, crown + 0.14), (-thick - 0.06, 0.07), M["sand"])
    ball(out, wall.at(0, crown + 0.17, -thick / 2), np.abs(wall.right) * run * 0.6 + np.abs(wall.normal) * thick * 0.62 + UP * 0.13, M["snow"], 10)
    tip = wall.at(0, crown + 0.14, -thick / 2)
    lathe(out, [(0.2, 0.0), (0.2, 0.5), (0.27, 0.55), (0.27, 0.66), (0.0, 1.25)], tip, 4, M["sand"], math.pi / 4)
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
    """Hoher gemauerter Schornstein mit ausladendem Kopf aus Sandstein, Tonrohren und Schneehaube."""
    box(out, (x - w / 2, x + w / 2), (y - d / 2, y + d / 2), (base, top), M["wall"])
    box(out, (x - w / 2 - 0.08, x + w / 2 + 0.08), (y - d / 2 - 0.08, y + d / 2 + 0.08), (top - 0.75, top - 0.6), M["sand"])
    box(out, (x - w / 2 - 0.13, x + w / 2 + 0.13), (y - d / 2 - 0.13, y + d / 2 + 0.13), (top - 0.22, top), M["sand"])
    ball(out, (x, y, top + 0.03), (w / 2 + 0.12, d / 2 + 0.12, 0.13), M["snow"], 10)
    for k in range(pots):
        px = x + (k - (pots - 1) / 2) * w / pots
        tube(out, [(px, y, top), (px, y, top + 0.48)], [0.12, 0.1], 8, M["sand"])


def dormer(out, x, q, ridge_y, peak, tan, w=0.6):
    """Kleine Gaube mit spitzem Schieferhelm auf der vorderen Dachfläche, q ist der waagerechte Abstand ihrer Front vom First."""
    y, base = ridge_y - q, peak - q * tan
    box(out, (x - w, x + w), (y, y + 1.4), (base - 0.5, base + 1.15), M["slate"])
    face = Wall((x, y, base), (1, 0, 0))
    face.slab(out, (-w, w), (-0.3, 1.15), (0.0, 0.03), M["infill"])
    window(out, face, 0, 0.5, 0.62, 0.8, stone=False, hood=False, sill=False)
    lathe(out, [((w + 0.22) * math.sqrt(2), 1.1), (0.35, 2.0), (0.0, 2.9)], (x, y + w + 0.05, base), 4, M["slate"], math.pi / 4)
    ball(out, (x, y + w + 0.05, base + 2.95), 0.07, M["gold"], 6)


def baluster_run(out, a, b, z):
    """Steinbrüstung von a nach b (x, y) auf der Höhe z: Sockel, Baluster, Handlauf, Schnee obenauf."""
    a, b = np.array([*a, z], float), np.array([*b, z], float)
    length = np.linalg.norm(b - a)
    d = (b - a) / length
    side = np.cross(UP, d)
    for lo, hi, half in ((0.0, 0.12, 0.13), (0.78, 0.92, 0.15)):
        out.add([a + d * s + side * w + UP * h for s in (0, length) for w in (-half, half) for h in (lo, hi)], CUBE, M["sand"])
    for s in np.arange(0.2, length - 0.1, 0.3):
        p = a + d * s
        tube(out, [p + UP * 0.12, p + UP * 0.34, p + UP * 0.6, p + UP * 0.78], [0.05, 0.085, 0.05, 0.065], 6, M["sand"])
    for s in np.arange(0.5, length, 1.0):
        ball(out, a + d * s + UP * 0.95, d * 0.55 + side * 0.17 + UP * 0.07, M["snow"], 8)


def post(out, x, y, z, high=1.05, globe=True):
    """Pfeiler der Brüstung, auf Wunsch mit einer leuchtenden Kugel."""
    box(out, (x - 0.22, x + 0.22), (y - 0.22, y + 0.22), (z - 0.2, z + high), M["sand"])
    box(out, (x - 0.28, x + 0.28), (y - 0.28, y + 0.28), (z + high, z + high + 0.1), M["sand"])
    if globe:
        tube(out, [(x, y, z + high + 0.1), (x, y, z + high + 0.42)], [0.04, 0.03], 6, M["iron"])
        ball(out, (x, y, z + high + 0.6), 0.2, M["globe"], 12)
        ball(out, (x, y, z + high + 0.8), (0.14, 0.14, 0.05), M["snow"], 8)
    else:
        ball(out, (x, y, z + high + 0.33), 0.2, M["sand"], 10)
        ball(out, (x, y, z + high + 0.52), (0.15, 0.15, 0.06), M["snow"], 8)


def half_timber(out, wall, half, v0, v1, wins, depth=0.07):
    """Fachwerk auf einer Wand: Schwelle, Rähm, Brüstungsriegel, Ständer neben den Fenstern, Streben in den freien Feldern."""
    t = 0.2
    wall.slab(out, (-half, half), (v0 - 0.12, v0 + t), (0, depth + 0.04), M["timber"])
    wall.slab(out, (-half, half), (v1 - t, v1), (0, depth), M["timber"])
    sill, head = v0 + 1.0, v1 - 0.55
    wall.slab(out, (-half, half), (sill - 0.07, sill + 0.07), (0, depth * 0.9), M["timber"])
    edges = [-half + t / 2, half - t / 2]
    for i, u in enumerate(wins):
        window(out, wall, u, (sill + head) / 2 + 0.04, 0.85, head - sill - 0.25, "pane" if i % 3 else "dim", stone=False, hood=False)
        edges += [u - 0.62, u + 0.62]
    edges = sorted(edges)
    for u in edges:
        wall.slab(out, (u - t / 2, u + t / 2), (v0 + t, v1 - t), (0, depth), M["timber"])
    for a, b in zip(edges[:-1], edges[1:]):
        if b - a > 0.9 and not any(abs((a + b) / 2 - u) < 0.5 for u in wins):
            lean = 1 if (a + b) / 2 < 0 else -1
            lo, hi = (a + t / 2, b - t / 2)[::lean]
            beam(out, wall, (lo, v0 + t), (hi, v1 - t), 0.15, depth * 0.8, M["timber"])


def disc(out, wall, u, v, radius, n, mat, seg=24):
    """Runde Scheibe auf einer Wand."""
    ring = [wall.at(u + radius * math.cos(a), v + radius * math.sin(a), n) for a in np.linspace(0, 2 * math.pi, seg, endpoint=False)]
    out.add([wall.at(u, v, n)] + ring, [[0, 1 + i, 1 + (i + 1) % seg] for i in range(seg)], mat)


# ---------------------------------------------------------------- Das Schloss
def castle():
    """Liefert das Netz und die Stellen der warmen Lichter (Ort, Stärke, Reichweite)."""
    out, lights = Mesh(), []
    tan_m = math.tan(math.radians(M_PITCH))
    south = Wall((0, MY0, 0), (1, 0, 0))  # u ist hier x
    w0, w1, d0, d1 = WIN_X - WIN_HW, WIN_X + WIN_HW, DOOR_X - DOOR_HW, DOOR_X + DOOR_HW

    # ---- Hauptbau: Außenmauern mit den Öffnungen für Bogenfenster und Portal, Decke über dem Erdgeschoss
    pierced(out, south, (MX0, MX1), (-2.0, H_TOP + 0.6), (-THICK, 0.0), [(w0, w1, WIN_SILL, WIN_SPRING, WIN_RISE), (d0, d1, F, DOOR_H, DOOR_RISE)], M["wall"], steps=32)
    south.slab(out, (MX0, MX1), (H_TOP + 0.6, M_EAVE), (-THICK, 0.0), M["wall"])
    box(out, (MX0, MX1), (MY1 - THICK, MY1), (-2.0, M_EAVE), M["wall"])
    for x in ((MX0, MX0 + THICK), (MX1 - THICK, MX1)):
        box(out, x, (MY0 + THICK, MY1 - THICK), (-2.0, M_EAVE), M["wall"])
    box(out, (MX0 + THICK, MX1 - THICK), (MY0 + THICK, MY1 - THICK), (-2.0, F - 0.06), M["wall"])
    box(out, (MX0 + THICK, MX1 - THICK), (MY0 + THICK, MY1 - THICK), (H_TOP + 0.3, H_TOP + 0.6), M["wall"])
    south.slab(out, (MX0, PX0 - 0.1), (-2.0, 1.0), (0.0, 0.07), M["base"])
    south.slab(out, (MX0, MX1), (H_TOP + 0.5, H_TOP + 0.7), (0.0, 0.1), M["sand"])
    band(out, (MX0, MX1), (MY0, MY1), (M_EAVE - 0.25, M_EAVE), 0.16, M["sand"])
    quoins(out, MX1, MY0, 1, -1, 1.0, M_EAVE - 0.25)

    # Bogenfenster der Halle: Rahmen aus Sandstein, viergeteilte dunkle Eichenpfosten und Kämpfer, Bleisprossen ohne Glas
    arch_band(out, south, w0, w1, WIN_SPRING, WIN_RISE, 0.36, (-THICK - 0.1, 0.12), M["dry"], seg=28, key=M["dry"])
    for a, b in ((w0 - 0.36, w0), (w1, w1 + 0.36)):
        south.slab(out, (a, b), (WIN_SILL - 0.1, WIN_SPRING), (0.0, 0.12), M["sand"])
    south.slab(out, (w0 - 0.46, w1 + 0.46), (WIN_SILL - 0.24, WIN_SILL), (0.0, 0.24), M["sand"])
    for u in np.arange(w0 + 0.5, w1, 1.0):
        ball(out, south.at(u, WIN_SILL + 0.02, 0.1), (0.52, 0.13, 0.07), M["snow"], 8)
    # 4-teilige dunkle Eichen-Fensterteilung (wie im Kaminzimmer von Schlosshotel Kronberg), sauber innerhalb des Steinbogens gekappt
    bay_w = (w1 - w0) / 4.0
    aw0, aw1, ar = w0 + 0.16, w1 - 0.16, WIN_RISE - 0.14
    for k in range(1, 4):
        u = w0 + k * bay_w
        top_u = arch_top(aw0, aw1, WIN_SPRING, ar, u)
        south.slab(out, (u - 0.065, u + 0.065), (WIN_SILL, top_u), (-0.45, -0.25), M["door"])
    for a, b in ((w0, w0 + 0.08), (w1 - 0.08, w1)):
        south.slab(out, (a, b), (WIN_SILL, WIN_SPRING), (-0.45, -0.25), M["door"])
    for v in (WIN_SILL + 1.4, WIN_SPRING):
        south.slab(out, (w0, w1), (v - 0.06, v + 0.06), (-0.45, -0.25), M["door"])
    for u in np.arange(w0 + bay_w / 4, w1 - 0.1, bay_w / 4):
        if not (aw0 + 0.06 < u < aw1 - 0.06):
            continue
        top_u = arch_top(aw0, aw1, WIN_SPRING, ar, u) - 0.03
        if top_u > WIN_SILL + 0.1:
            south.slab(out, (u - 0.011, u + 0.011), (WIN_SILL, top_u), (-0.36, -0.335), M["iron"])
    for v in np.arange(WIN_SILL + 0.35, WIN_SPRING + ar - 0.12, 0.35):
        half = max(0.0, (WIN_HW - 0.22) * math.sqrt(max(1 - max(v - WIN_SPRING, 0) ** 2 / ar ** 2, 0)) - 0.05)
        if half > 0.12:
            south.slab(out, (WIN_X - half, WIN_X + half), (v - 0.011, v + 0.011), (-0.36, -0.335), M["iron"])

    # Fenster des Hauptbaus
    window(out, south, -7.7, 3.4, 1.1, 2.3, "dim")
    for i, u in enumerate((-7.7, -4.6, WIN_X - 2.3, WIN_X, WIN_X + 2.3, DOOR_X, 11.4)):
        window(out, south, u, 9.9, 1.35, 2.7, "dim" if i in (0, 5) else "pane", bars=(1, 2))
    north = Wall((0, MY1, 0), (-1, 0, 0))
    for i, u in enumerate(np.arange(-12.0, 8.1, 3.3)):
        window(out, north, u, 3.6, 1.2, 2.6, "dark" if i % 3 == 1 else "pane", bars=(1, 2))
        window(out, north, u, 9.9, 1.2, 2.6, "dim" if i % 2 else "pane", bars=(1, 2))

    # Zwerchhaus mit Treppengiebel über dem Bogenfenster
    zw, ztop, zpitch = 4.4, M_EAVE + 3.0, 52.0
    box(out, (WIN_X - zw, WIN_X + zw), (MY0 - 0.2, MY0 + 5.0), (M_EAVE - 0.3, ztop), M["wall"])
    zwerch = Wall((WIN_X, MY0 - 0.2, 0), (1, 0, 0))
    for sx in (-1, 1):
        zwerch.slab(out, (sx * (zw - 0.34), sx * zw), (M_EAVE - 0.25, ztop), (0.0, 0.05), M["sand"])
    for u in (-2.3, 0.0, 2.3):
        window(out, zwerch, u, M_EAVE + 1.45, 1.2, 1.9, hood=False)
    zwerch.slab(out, (-zw, zw), (ztop - 0.35, ztop - 0.21), (0.0, 0.12), M["sand"])
    stepped_gable(out, zwerch, zw, ztop - 0.25, zpitch, steps=4, thick=0.5, wins=[(-1.15, ztop + 1.35, 0.85, 1.5, "pane"), (1.15, ztop + 1.35, 0.85, 1.5, "pane"), (0.0, ztop + 3.7, 0.7, 1.0, "dim")], vane=True)
    zpeak = ztop - 0.1 + zw * math.tan(math.radians(zpitch))
    zback = M_MID - (M_PEAK - zpeak) / tan_m + 0.4
    prism(out, [(WIN_X - zw - 0.1, MY0 + 0.1, ztop - 0.25), (WIN_X + zw + 0.1, MY0 + 0.1, ztop - 0.25), (WIN_X, MY0 + 0.1, zpeak),
                (WIN_X - zw - 0.1, zback, ztop - 0.25), (WIN_X + zw + 0.1, zback, ztop - 0.25), (WIN_X, zback, zpeak)], M["slate"])

    # Dach des Hauptbaus zwischen zwei Treppengiebeln, Gauben und hohe Schornsteine
    roof(out, ((MX0 + MX1) / 2, M_MID), (1, 0), (MX1 - MX0) / 2 - 0.3, (MY1 - MY0) / 2, M_EAVE, M_PITCH)
    stepped_gable(out, Wall((MX1, M_MID, 0), (0, 1, 0)), (MY1 - MY0) / 2, M_EAVE, M_PITCH, steps=6, wins=[(0.0, M_EAVE + 2.2, 1.0, 1.6, "pane"), (0.0, M_EAVE + 5.4, 0.7, 1.0, "dim")])
    stepped_gable(out, Wall((MX0, M_MID, 0), (0, -1, 0)), (MY1 - MY0) / 2, M_EAVE, M_PITCH, steps=6)
    east = Wall((MX1, M_MID, 0), (0, 1, 0))
    for u in (-3.6, 3.6):
        window(out, east, u, 9.9, 1.2, 2.6, bars=(1, 2))
    for x in (-7.4, 8.2, 11.4):
        dormer(out, x, 3.6, M_MID, M_PEAK, tan_m)
    chimney(out, HX0 + 0.3, FIRE_Y, M_EAVE - 0.5, M_PEAK + 3.2, 1.5, 1.05)  # Schornstein des Kamins an der Westwand
    chimney(out, 4.6, M_MID - 1.6, M_EAVE, M_PEAK + 2.6, 1.2, 0.85, 2)
    chimney(out, 10.4, M_MID + 1.8, M_EAVE, M_PEAK + 3.0, 1.4, 0.9)
    chimney(out, TX1 + 1.1, 5.4, M_EAVE, M_PEAK + 5.6, 1.3, 1.0, 2)

    # ---- Portal: Podest mit Stufen, Vorbau mit Bögen, Doppelsäulen, Gesims und Balustrade
    box(out, (PX0, PX1), (PY, MY0), (-2.0, F), M["dry"])
    for k in range(4):
        box(out, (PX0 + 0.95, PX1 - 0.95), (PY - 0.42 * (k + 1), PY), (-2.0, F - 0.15 * (k + 1)), M["sand"])
    top = F + 4.5
    front = Wall((0, PY, 0), (1, 0, 0))
    pierced(out, front, (PX0, PX1), (F, top), (-0.6, 0.0), [(PX0 + 0.85, PX1 - 0.85, F, F + 2.7, 1.15)], M["sand"])
    arch_band(out, front, PX0 + 0.85, PX1 - 0.85, F + 2.7, 1.15, 0.3, (-0.63, 0.08), M["dry"], seg=22, key=M["dry"])
    for side, span, hole in ((Wall((PX0, 0, 0), (0, -1, 0)), (0.0, -PY - 0.6), (0.75, -PY - 1.35)), (Wall((PX1, 0, 0), (0, 1, 0)), (PY + 0.6, 0.0), (PY + 1.35, -0.75))):
        pierced(out, side, span, (F, top), (-0.6, 0.0), [(*hole, F + 0.95, F + 2.7, 0.9)], M["sand"])
        arch_band(out, side, *hole, F + 2.7, 0.9, 0.26, (-0.63, 0.06), M["dry"], seg=16)
    box(out, (PX0, PX1), (PY, MY0), (top - 0.25, top), M["dry"])
    box(out, (PX0, PX1), (PY, MY0), (top, top + 0.06), M["sand"])
    band(out, (PX0, PX1), (PY, MY0 - 0.4), (top - 0.2, top + 0.05), 0.2, M["sand"])
    for sx, x0 in ((-1, PX0 - 0.12), (1, PX1 - 0.82)):
        box(out, (x0, x0 + 0.94), (PY - 0.62, PY), (-2.0, F + 0.95), M["sand"])
        box(out, (x0, x0 + 0.94), (PY - 0.62, PY), (F + 3.82, top - 0.2), M["sand"])
        for dx in (0.24, 0.7):
            lathe(out, [(0.2, F + 0.95), (0.2, F + 1.05), (0.165, F + 1.12), (0.15, F + 2.4), (0.14, F + 3.62), (0.19, F + 3.7), (0.21, F + 3.82)], (x0 + dx, PY - 0.31, 0), 14, M["sand"])
        ball(out, (x0 + 0.47, PY - 0.31, F + 0.97), (0.5, 0.34, 0.06), M["snow"], 8)
    baluster_run(out, (PX0 + 0.05, PY + 0.02), (PX1 - 0.05, PY + 0.02), top + 0.06)
    baluster_run(out, (PX0 + 0.02, PY), (PX0 + 0.02, MY0), top + 0.06)
    baluster_run(out, (PX1 - 0.02, PY), (PX1 - 0.02, MY0), top + 0.06)
    for x in (PX0 + 0.02, PX1 - 0.02):
        post(out, x, PY + 0.02, top + 0.06, 1.0, False)
    # Türgewände mit Oberlicht
    arch_band(out, south, d0, d1, DOOR_H, DOOR_RISE, 0.28, (-THICK - 0.1, 0.14), M["dry"], seg=18, key=M["dry"])
    for a, b in ((d0 - 0.28, d0), (d1, d1 + 0.28)):
        south.slab(out, (a, b), (F, DOOR_H), (0.0, 0.14), M["dry"])
    south.slab(out, (d0, d1), (DOOR_H - 0.06, DOOR_H + 0.06), (-0.44, -0.3), M["door"])
    fan = Wall((0, MY0, 0), (1, 0, 0), face=-0.39)
    for a in np.radians((30, 60, 90, 120, 150)):
        beam(out, fan, (DOOR_X, DOOR_H), (DOOR_X + DOOR_HW * math.cos(a), DOOR_H + DOOR_RISE * math.sin(a)), 0.04, 0.03, M["iron"])
    lights.append(((DOOR_X, PY / 2, F + 3.2), 150, 9, True))

    # Niedriger Anbau rechts vom Portal, dahinter der Ostflügel mit eigenem Treppengiebel
    box(out, (PX1, MX1 + 0.4), (-2.2, MY0), (-2.0, 4.3), M["wall"])
    box(out, (PX1 - 0.1, MX1 + 0.55), (-2.35, MY0), (4.3, 4.5), M["sand"])
    annex = Wall((0, -2.2, 0), (1, 0, 0))
    for u in (10.6, 12.8):
        window(out, annex, u, 2.5, 0.9, 1.6, "pane", hood=False)
    EX0, EX1, EY0, E_EAVE, E_PITCH = MX1, 21.5, 1.6, 10.2, 56.0
    box(out, (EX0, EX1), (EY0, MY1), (-2.0, E_EAVE), M["wall"])
    band(out, (EX0, EX1), (EY0, MY1), (-2.0, 1.0), 0.07, M["base"])
    band(out, (EX0, EX1), (EY0, MY1), (E_EAVE - 0.25, E_EAVE), 0.14, M["sand"])
    quoins(out, EX1, EY0, 1, -1, 1.0, E_EAVE - 0.25)
    e_front = Wall(((EX0 + EX1) / 2, EY0, 0), (1, 0, 0))
    for u in (-1.7, 1.7):
        window(out, e_front, u, 3.4, 1.2, 2.3, "pane", bars=(1, 2))
        window(out, e_front, u, 7.6, 1.2, 2.3, "dim" if u < 0 else "pane", bars=(1, 2))
    stepped_gable(out, e_front, (EX1 - EX0) / 2, E_EAVE, E_PITCH, wins=[(0.0, E_EAVE + 1.9, 0.9, 1.5, "pane")])
    stepped_gable(out, Wall(((EX0 + EX1) / 2, MY1, 0), (-1, 0, 0)), (EX1 - EX0) / 2, E_EAVE, E_PITCH)
    roof(out, ((EX0 + EX1) / 2, (EY0 + MY1) / 2), (0, 1), (MY1 - EY0) / 2 - 0.3, (EX1 - EX0) / 2, E_EAVE, E_PITCH)
    e_side = Wall((EX1, (EY0 + MY1) / 2, 0), (0, 1, 0))
    for i, u in enumerate((-3.6, 0.0, 3.6)):
        window(out, e_side, u, 3.4, 1.1, 2.3, "pane" if i else "dark", bars=(1, 2))
        window(out, e_side, u, 7.6, 1.1, 2.3, "dim" if i == 1 else "pane", bars=(1, 2))
    chimney(out, EX1 - 1.6, MY1 - 3.0, E_EAVE, E_EAVE + 9.2, 1.2, 0.85, 2)

    # ---- Turm: Schaft aus Bruchstein auf dunklem Sockel, Uhr, hölzerne Galerie, steiles Zeltdach
    tx, ty = (TX0, TX1), (TY0, TY1)
    box(out, tx, ty, (-2.0, T_GALLERY), M["wall"])
    band(out, tx, ty, (-2.0, 2.8), 0.08, M["base"])
    for z in (7.2, 12.2, 16.6):
        band(out, tx, ty, (z - 0.1, z + 0.1), 0.07, M["sand"])
    for sx in (-1, 1):
        for sy in (-1, 1):
            quoins(out, TCX + sx * THW, TCY + sy * THW, sx, sy, 2.8, T_GALLERY - 0.6)
    faces = [Wall((TCX, TY0, 0), (1, 0, 0)), Wall((TX1, TCY, 0), (0, 1, 0)), Wall((TCX, TY1, 0), (-1, 0, 0)), Wall((TX0, TCY, 0), (0, -1, 0))]
    for i, wall in enumerate(faces):
        window(out, wall, -1.2 if i % 2 else 1.2, 4.8, 0.8, 1.5, "pane" if i == 0 else "dim")
        window(out, wall, 0.0, 9.7, 1.0, 1.9, "pane")
        for u in (-0.62, 0.62):
            window(out, wall, u, 18.6, 0.7, 1.5, "pane", hood=False)
        wall.slab(out, (-1.15, 1.15), (19.55, 19.68), (0.0, 0.17), M["sand"])
        if i < 2:  # die Uhr steht kurz vor zwölf
            disc(out, wall, 0.0, 14.3, 1.1, 0.1, M["dial"])
            ring = [wall.at(1.13 * math.cos(a), 14.3 + 1.13 * math.sin(a), 0.12) for a in np.linspace(0, 2 * math.pi, 33)]
            tube(out, ring, [0.07] * 33, 6, M["gold"])
            for hour in range(12):
                a = hour * math.pi / 6
                wall.slab(out, (0.9 * math.sin(a) - 0.035, 0.9 * math.sin(a) + 0.035), (14.3 + 0.9 * math.cos(a) - 0.035, 14.3 + 0.9 * math.cos(a) + 0.035), (0.1, 0.13), M["gold"])
            beam(out, Wall(wall.org, wall.right, face=0.11), (0.0, 14.3), (-0.02, 14.86), 0.11, 0.03, M["iron"])
            beam(out, Wall(wall.org, wall.right, face=0.12), (0.0, 14.3), (-0.09, 15.2), 0.07, 0.03, M["iron"])
            wall.slab(out, (-1.45, 1.45), (15.65, 15.8), (0.0, 0.5), M["slate"])
            snowcap(out, wall, 0, 15.8, 2.9, 0.25, 0.26, 0.09)
        for u in np.arange(-THW + 0.6, THW - 0.5, 0.75):  # Konsolen unter der Galerie
            wall.slab(out, (u - 0.13, u + 0.13), (T_GALLERY - 0.9, T_GALLERY), (0.0, 0.62), M["timber"])
            wall.slab(out, (u - 0.13, u + 0.13), (T_GALLERY - 1.5, T_GALLERY - 0.9), (0.0, 0.28), M["timber"])
    band(out, tx, ty, (T_GALLERY, T_GALLERY + 0.2), 0.75, M["timber"])
    box(out, (TX0 + 0.55, TX1 - 0.55), (TY0 + 0.55, TY1 - 0.55), (T_GALLERY, T_EAVE), M["timber"])
    band(out, tx, ty, (T_EAVE - 0.28, T_EAVE), 0.75, M["timber"])
    rails = [Wall((TCX, TY0 - 0.6, 0), (1, 0, 0)), Wall((TX1 + 0.6, TCY, 0), (0, 1, 0)), Wall((TCX, TY1 + 0.6, 0), (-1, 0, 0)), Wall((TX0 - 0.6, TCY, 0), (0, -1, 0))]
    half = THW + 0.6
    for wall, core in zip(rails, faces):
        for u in np.linspace(-half, half, 5):
            wall.slab(out, (u - 0.11, u + 0.11), (T_GALLERY + 0.2, T_EAVE - 0.28), (-0.22, 0.0), M["timber"])
        for v in (T_GALLERY + 0.42, T_GALLERY + 1.2):
            wall.slab(out, (-half, half), (v - 0.06, v + 0.06), (-0.17, -0.05), M["timber"])
        inner = Wall(wall.org, wall.right, face=-0.15)
        for a, b in zip(np.linspace(-half, half, 5)[:-1], np.linspace(-half, half, 5)[1:]):
            beam(out, inner, (a + 0.11, T_GALLERY + 0.48), (b - 0.11, T_GALLERY + 1.14), 0.08, 0.07, M["timber"])
            beam(out, inner, (a + 0.11, T_GALLERY + 1.14), (b - 0.11, T_GALLERY + 0.48), 0.08, 0.07, M["timber"])
        for u in (-1.6, 1.6):  # hinter der Galerie brennt Licht
            core.slab(out, (u - 0.5, u + 0.5), (T_GALLERY + 0.7, T_GALLERY + 2.5), (-0.55, -0.52), M["pane"])
    lights.append(((TCX, TY0 - 0.3, T_GALLERY + 2.4), 260, 8, False))
    lights.append(((TX1 + 0.3, TCY, T_GALLERY + 2.4), 260, 8, False))
    r2 = math.sqrt(2)
    lathe(out, [((THW + 1.35) * r2, T_EAVE - 0.12), ((THW + 0.3) * r2, T_EAVE + 1.1), (2.7 * r2, T_EAVE + 3.4), (1.5 * r2, T_EAVE + 7.0), (0.55 * r2, T_EAVE + 10.2), (0.04, T_TOP)],
          (TCX, TCY, 0), 4, M["spire"], math.pi / 4)
    box(out, (TX0 - 1.3, TX1 + 1.3), (TY0 - 1.3, TY1 + 1.3), (T_EAVE - 0.2, T_EAVE - 0.1), M["timber"])
    ball(out, (TCX, TCY, T_TOP + 0.2), 0.3, M["gold"], 12)
    tube(out, [(TCX, TCY, T_TOP), (TCX, TCY, T_TOP + 2.6)], [0.035, 0.022], 6, M["gold"])
    out.add([(TCX, TCY, T_TOP + 1.9), (TCX + 0.95, TCY, T_TOP + 2.12), (TCX + 0.66, TCY, T_TOP + 1.9), (TCX + 0.95, TCY, T_TOP + 1.68)], [[0, 1, 2], [0, 2, 3]], M["gold"])

    # ---- Westflügel hinter dem Turm, runder Treppenturm in der Ecke
    WX0, WX1, WY0, W_EAVE, W_PITCH = -27.0, TX0, 3.0, 8.6, 50.0
    box(out, (WX0, WX1), (WY0, MY1 - 0.5), (-2.0, W_EAVE), M["wall"])
    band(out, (WX0, WX1), (WY0, MY1 - 0.5), (-2.0, 1.0), 0.07, M["base"])
    band(out, (WX0, WX1), (WY0, MY1 - 0.5), (W_EAVE - 0.22, W_EAVE), 0.13, M["sand"])
    w_front, w_back = Wall(((WX0 + WX1) / 2, WY0, 0), (1, 0, 0)), Wall(((WX0 + WX1) / 2, MY1 - 0.5, 0), (-1, 0, 0))
    for i, u in enumerate((-3.4, -0.6, 2.2)):
        window(out, w_front, u, 3.0, 1.1, 2.0, "pane" if i != 1 else "dim", bars=(1, 2))
        window(out, w_front, u, 6.4, 1.1, 1.9, "dim" if i == 0 else "pane", bars=(1, 2))
        window(out, w_back, u, 3.0, 1.1, 2.0, "pane", bars=(1, 2))
        window(out, w_back, u, 6.4, 1.1, 1.9, "dark" if i == 1 else "pane", bars=(1, 2))
    w_mid = (WY0 + MY1 - 0.5) / 2
    w_peak = roof(out, ((WX0 + WX1) / 2, w_mid), (1, 0), (WX1 - WX0) / 2, (MY1 - 0.5 - WY0) / 2, W_EAVE, W_PITCH)
    for x in (-24.0, -20.6):
        dormer(out, x, 2.6, w_mid, w_peak, math.tan(math.radians(W_PITCH)))
    chimney(out, -22.4, w_mid + 1.2, W_EAVE, w_peak + 2.4, 1.2, 0.85, 2)
    sc = (TX0 - 1.3, WY0 - 0.9, 0.0)
    lathe(out, [(2.0, -2.0), (2.0, 12.6), (2.2, 12.7), (2.2, 12.95)], sc, 18, M["wall"])
    lathe(out, [(2.45, 12.9), (1.5, 15.0), (0.65, 17.4), (0.03, 20.2)], sc, 18, M["spire"])
    ball(out, (sc[0], sc[1], 20.3), 0.13, M["gold"], 8)
    for v in (4.0, 7.4, 10.6):
        box(out, (sc[0] - 0.3, sc[0] + 0.3), (sc[1] - 2.06, sc[1] - 1.96), (v - 0.6, v + 0.6), M["pane" if v < 8 else "dim"])

    # ---- Fachwerkflügel, der den Hof im Westen fasst: unten Bruchstein, oben Fachwerk, am Kopf ein achteckiger Erker
    FX0, FX1, FY0, FY1, F_FLOOR, F_EAVE, F_PITCH = -35.0, WX0, -17.0, MY1 - 0.5, 3.8, 7.2, 50.0
    box(out, (FX0, FX1), (FY0, FY1), (-2.0, F_FLOOR), M["wall"])
    band(out, (FX0, FX1), (FY0, FY1), (-2.0, 0.8), 0.06, M["base"])
    box(out, (FX0 - 0.14, FX1 + 0.14), (FY0 - 0.14, FY1), (F_FLOOR, F_EAVE), M["infill"])
    f_mid = (FX0 + FX1) / 2
    court = Wall((FX1, (FY0 + WY0) / 2, 0), (0, 1, 0))  # die Hofseite
    c_half = (WY0 - FY0) / 2
    for i, u in enumerate(np.arange(-c_half + 2.0, c_half - 1.0, 3.2)):
        window(out, court, u, 2.3, 1.0, 1.7, "dim" if i % 3 == 1 else "pane", hood=False)
    half_timber(out, Wall((FX1 + 0.14, (FY0 + WY0) / 2, 0), (0, 1, 0)), c_half + 0.07, F_FLOOR, F_EAVE, (-8.0, -5.2, -2.4, 0.4, 3.2, 6.0))
    half_timber(out, Wall((FX0 - 0.14, (FY0 + FY1) / 2, 0), (0, -1, 0)), (FY1 - FY0) / 2, F_FLOOR, F_EAVE, (-11.0, -7.0, -3.0, 1.0, 5.0, 9.0))
    f_end = Wall((f_mid, FY0 - 0.14, 0), (1, 0, 0))
    f_span = (FX1 - FX0) / 2 + 0.14
    half_timber(out, f_end, f_span, F_FLOOR, F_EAVE, (-2.0, 2.0))
    for u in (-2.0, 2.0):
        window(out, Wall((f_mid, FY0, 0), (1, 0, 0)), u, 2.3, 1.0, 1.7, "pane", hood=False)
    f_peak = roof(out, (f_mid, (FY0 + FY1) / 2), (0, 1), (FY1 - FY0) / 2 + 0.5, f_span, F_EAVE, F_PITCH, 0.4)
    out.add([f_end.at(-f_span, F_EAVE, -0.02), f_end.at(f_span, F_EAVE, -0.02), f_end.at(0, f_peak - 0.1, -0.02)], [[0, 1, 2]], M["infill"])
    for sx in (-1, 1):
        beam(out, f_end, (sx * f_span, F_EAVE + 0.05), (0, f_peak - 0.2), 0.22, 0.07, M["timber"])
    f_end.slab(out, (-0.1, 0.1), (F_EAVE, f_peak - 0.4), (0, 0.06), M["timber"])
    f_end.slab(out, (-f_span * 0.55, f_span * 0.55), (F_EAVE + 1.9, F_EAVE + 2.08), (0, 0.06), M["timber"])
    window(out, f_end, 0.0, F_EAVE + 1.0, 0.7, 0.9, "dim", stone=False, hood=False)
    chimney(out, f_mid + 1.6, -4.0, F_EAVE, f_peak + 1.6, 0.95, 0.75, 2)
    chimney(out, f_mid - 1.4, 6.0, F_EAVE, f_peak + 1.4, 0.95, 0.75, 2)
    oc = (FX1 + 1.4, WY0 - 2.4, 0.0)  # Erker in der Hofecke
    lathe(out, [(3.3, -2.0), (3.3, 4.0), (3.45, 4.1)], oc, 8, M["wall"], math.pi / 8)
    lathe(out, [(3.45, 4.1), (3.45, 7.4)], oc, 8, M["infill"], math.pi / 8)
    for z in (4.1, 5.3, 7.2):
        lathe(out, [(3.5, z), (3.5, z + 0.2)], oc, 8, M["timber"], math.pi / 8)
    for k in range(8):
        a = k * math.pi / 4 + math.pi / 8
        c, s = math.cos(a) * 3.5, math.sin(a) * 3.5
        tube(out, [(oc[0] + c, oc[1] + s, 4.1), (oc[0] + c, oc[1] + s, 7.4)], [0.13, 0.13], 4, M["timber"])
        m, flat = (k + 1) * math.pi / 4, 3.45 * math.cos(math.pi / 8) + 0.01
        face = Wall((oc[0] + math.cos(m) * flat, oc[1] + math.sin(m) * flat, 0), (-math.sin(m), math.cos(m), 0))
        if face.normal @ np.array([1.0, -1.0, 0]) > -0.5:
            face.slab(out, (-0.55, 0.55), (5.65, 6.95), (0.0, 0.03), M["pane" if k % 2 else "dim"])
            face.slab(out, (-0.03, 0.03), (5.65, 6.95), (0.03, 0.06), M["frame"])
    lathe(out, [(3.95, 7.3), (3.3, 8.1), (2.3, 9.8), (1.1, 11.2), (0.45, 13.0), (0.03, 15.4)], oc, 8, M["spire"], math.pi / 8)
    ball(out, (oc[0], oc[1], 15.5), 0.14, M["gold"], 8)
    return out, lights


castle_mesh, castle_spots = castle()
place(castle_mesh.build("Schloss", CASTLE_MATS, SMOOTH))
warm_lights = []
for p, energy, far, shadow in castle_spots:
    warm_lights.append((glow(p, energy, radius=0.3, reach=far, shadow=shadow and not DRAFT), energy))


def door_leaf(side):
    """Türflügel aus Eiche mit Kassetten und Messingknauf, die Angel liegt im Ursprung. side: -1 schlägt nach rechts auf."""
    out, high = Mesh(), DOOR_H - F - 0.08
    box(out, (0.0, side * (DOOR_HW - 0.01)), (-0.035, 0.035), (0.0, high), 0)
    for z0, z1 in ((0.18, 1.0), (1.12, 2.0), (2.12, high - 0.16)):
        box(out, (side * 0.16, side * (DOOR_HW - 0.16)), (-0.055, 0.055), (z0, z1), 0)
        box(out, (side * 0.26, side * (DOOR_HW - 0.26)), (-0.07, 0.07), (z0 + 0.1, z1 - 0.1), 0)
    for y in (-0.09, 0.09):
        ball(out, (side * (DOOR_HW - 0.1), y, 1.08), 0.045, 1, 10)
    return out.build("Türflügel", [OAK, BRASS], (1,))


BRASS = plain("Messing", (0.78, 0.5, 0.17), 0.28, 1.0)
doors = [place(door_leaf(1), (DOOR_X - DOOR_HW, MY0 + 0.37, F)), place(door_leaf(-1), (DOOR_X + DOOR_HW, MY0 + 0.37, F))]
place(lantern_mesh, (DOOR_X, PY / 2, F + 3.35), scale=1.7).visible_shadow = False
chain = Mesh()
tube(chain, [(DOOR_X, PY / 2, F + 4.25), (DOOR_X, PY / 2, F + 4.25 - 0.1)], [0.012, 0.012], 4)
place(chain.build("Kette", [IRON]))


# ---------------------------------------------------------------- Kaminhalle und Vorhalle (nach Vorbild Schlosshotel Kronberg)
def portrait_mat(name, bg, mid, hi, kind="portrait", axis="y"):
    """Malerisches altmeisterliches Ölgemälde oder klassisches Sepia-Relief mit feiner Pinsel- und Leinwandstruktur."""
    mat, _, _, bsdf = material(name)
    k = Nodes(mat.node_tree)
    coord = k.new("ShaderNodeTexCoord").outputs["Generated"]
    x, y, z = k.xyz(coord)
    h_coord = y if axis == "y" else x
    dh = k.math("SUBTRACT", h_coord, 0.5)
    dz = k.math("SUBTRACT", z, 0.54 if kind == "portrait" else 0.48)
    rad = k.math("SQRT", k.math("ADD", k.math("MULTIPLY", dh, dh), k.math("MULTIPLY", dz, dz)))
    vig = k.remap(rad, 0.1, 0.56, 0.82, 0.12)
    coarse = k.noise(coord, 3.8 if kind == "portrait" else 5.2, 6)
    detail = k.noise(coord, 14.0, 5)
    weave = k.noise(coord, 75.0, 3)
    paint = k.math("MULTIPLY_ADD", coarse, 0.58, k.math("MULTIPLY", detail, 0.28))
    val = k.math("MULTIPLY_ADD", paint, 0.72, k.math("MULTIPLY", vig, 0.48))
    k.put(bsdf.inputs["Base Color"], k.ramp(val, [(0.22, bg), (0.56, mid), (0.88, hi)]))
    bsdf.inputs["Roughness"].default_value = 0.42 if kind == "portrait" else 0.58
    k.bump(k.math("MULTIPLY_ADD", detail, 0.5, weave), 0.22 if kind == "portrait" else 0.42, 0.015, bsdf.inputs["Normal"])
    return mat


def tapestry_mat(name):
    """Antiker Verdure-Wandteppich: tiefes Waldgrün, Indigoblau, Moos und gealtertes Gold mit feiner Webstruktur."""
    mat, _, _, bsdf = material(name)
    k = Nodes(mat.node_tree)
    gen = k.new("ShaderNodeTexCoord").outputs["Generated"]
    x, _, z = k.xyz(gen)
    foliage = k.noise(gen, 5.5, 6)
    fine = k.noise(gen, 42.0, 4)
    # Dunkler Rahmen am Teppichrand
    edge_x = k.math("ABSOLUTE", k.math("SUBTRACT", x, 0.5))
    edge_z = k.math("ABSOLUTE", k.math("SUBTRACT", z, 0.5))
    border = k.remap(k.math("MAXIMUM", edge_x, edge_z), 0.41, 0.45, 0.0, 1.0)
    field = k.ramp(foliage, [(0.24, (0.015, 0.032, 0.055)), (0.48, (0.04, 0.085, 0.06)), (0.68, (0.14, 0.14, 0.065)), (0.86, (0.28, 0.22, 0.11))])
    trim = k.ramp(fine, [(0.3, (0.06, 0.03, 0.02)), (0.7, (0.26, 0.18, 0.08))])
    k.put(bsdf.inputs["Base Color"], k.mix(border, field, trim))
    bsdf.inputs["Roughness"].default_value = 0.94
    bsdf.inputs["Sheen Weight"].default_value = 0.72
    k.bump(fine, 0.28, 0.015, bsdf.inputs["Normal"])
    return mat


def persian_rug_mat(name):
    """Fein gewebter antiker Perserteppich: schieferblaues Feld, karmesinrotes Mittelmedaillon, cremefarbene Bordüre."""
    mat, _, _, bsdf = material(name)
    k = Nodes(mat.node_tree)
    gen = k.new("ShaderNodeTexCoord").outputs["Generated"]
    x, y, _ = k.xyz(gen)
    dx = k.math("ABSOLUTE", k.math("SUBTRACT", x, 0.5))
    dy = k.math("ABSOLUTE", k.math("SUBTRACT", y, 0.5))
    # Bordüre am Außenrand
    outer = k.math("MAXIMUM", dx, dy)
    is_border = k.remap(outer, 0.36, 0.38, 0.0, 1.0)
    is_stripe = k.remap(k.math("ABSOLUTE", k.math("SUBTRACT", outer, 0.42)), 0.0, 0.025, 1.0, 0.0)
    # Rautenförmiges Zentralmedaillon
    diamond = k.math("ADD", k.math("MULTIPLY", dx, 1.35), k.math("MULTIPLY", dy, 1.15))
    is_med = k.remap(diamond, 0.24, 0.21, 0.0, 1.0)
    is_core = k.remap(diamond, 0.12, 0.095, 0.0, 1.0)
    # Feines florales Webmuster (symmetrisch gespiegelt)
    sym = k.join(dx, dy, 0.5)
    orn = k.noise(sym, 22.0, 6)
    weave = k.noise(gen, 95.0, 3)
    slate_field = k.ramp(orn, [(0.28, (0.014, 0.032, 0.062)), (0.62, (0.038, 0.072, 0.115)), (0.84, (0.24, 0.145, 0.075))])
    red_med = k.ramp(orn, [(0.28, (0.12, 0.012, 0.018)), (0.66, (0.28, 0.036, 0.028)), (0.86, (0.42, 0.26, 0.12))])
    cream_b = k.ramp(orn, [(0.3, (0.22, 0.16, 0.095)), (0.72, (0.38, 0.3, 0.19))])
    c = k.mix(is_med, slate_field, red_med)
    c = k.mix(is_core, c, cream_b)
    c = k.mix(is_border, c, k.mix(is_stripe, red_med, cream_b))
    k.put(bsdf.inputs["Base Color"], c)
    bsdf.inputs["Roughness"].default_value = 0.95
    bsdf.inputs["Sheen Weight"].default_value = 0.65
    k.bump(k.math("MULTIPLY_ADD", orn, 0.4, weave), 0.25, 0.012, bsdf.inputs["Normal"])
    return mat


def fresco_hood_mat(name):
    """Bemalte Kaminhaube nach dem Kronberger Vorbild: gealterter Ocker-Freskoputz mit dunkler Ziertafel und
    klassischer warmer Ornamentik (ohne lesbare Schrift)."""
    mat, _, _, bsdf = material(name)
    k = Nodes(mat.node_tree)
    gen = k.new("ShaderNodeTexCoord").outputs["Generated"]
    x, y, z = k.xyz(gen)
    # Hinweis: Kaminhaube liegt an der Westwand (y = Breite, z = Höhe)
    dy = k.math("ABSOLUTE", k.math("SUBTRACT", y, 0.5))
    patina = k.noise(gen, 4.5, 5)
    fresco_fig = k.noise(k.join(dy, z, 0.2), 9.5, 5)
    # Warmer, gedeckter Freskoputz (dunkel genug für gute Textlesbarkeit im Hochformat!)
    base = k.ramp(patina, [(0.22, (0.11, 0.088, 0.052)), (0.55, (0.2, 0.155, 0.088)), (0.84, (0.28, 0.22, 0.125))])
    # Klassische figurale Ocker-/Terrakotta-Malerei im unteren Mittelbereich der Haube
    mural_zone = k.math("MULTIPLY", k.remap(dy, 0.34, 0.25, 0.0, 1.0), k.remap(z, 0.05, 0.18, 0.0, 1.0))
    mural = k.ramp(fresco_fig, [(0.3, (0.09, 0.06, 0.032)), (0.62, (0.24, 0.15, 0.075)), (0.84, (0.36, 0.24, 0.11))])
    col = k.mix(k.math("MULTIPLY", mural_zone, 0.55), base, mural)
    k.put(bsdf.inputs["Base Color"], col)
    bsdf.inputs["Roughness"].default_value = 0.84
    k.bump(patina, 0.14, 0.02, bsdf.inputs["Normal"])
    return mat


def firebrick_mat(name):
    """Gemauerter dunkler, rußgealterter roter Schamotte-Feuerraum (warm und historisch statt grell)."""
    mat, _, _, bsdf = material(name)
    k = Nodes(mat.node_tree)
    pos = k.new("ShaderNodeNewGeometry").outputs["Position"]
    p = k.xyz(pos)
    brick = k.new("ShaderNodeTexBrick")
    k.put(brick.inputs["Vector"], k.join(p[1], p[2], p[0]))
    for s_name, val in (("Scale", 1.0), ("Mortar Size", 0.012), ("Mortar Smooth", 0.35), ("Brick Width", 0.22), ("Row Height", 0.075)):
        brick.inputs[s_name].default_value = val
    k.put(brick.inputs["Color1"], (0.065, 0.018, 0.01))
    k.put(brick.inputs["Color2"], (0.115, 0.032, 0.016))
    k.put(brick.inputs["Mortar"], (0.025, 0.018, 0.014))
    soot = k.remap(p[2], F + 0.38, F + 1.25, 0.12, 0.88)
    tex = k.noise(pos, 7.0, 5)
    k.put(bsdf.inputs["Base Color"], k.mix(k.math("MULTIPLY_ADD", tex, 0.22, soot), brick.outputs["Color"], (0.01, 0.008, 0.007)))
    bsdf.inputs["Roughness"].default_value = 0.94
    k.bump(k.math("SUBTRACT", k.math("MULTIPLY", tex, 0.35), brick.outputs["Fac"]), 0.45, 0.025, bsdf.inputs["Normal"])
    return mat


def damask_mat(name, dark, light):
    """Gemusterter Damast-Polsterstoff mit zartem Seidenglanz."""
    mat, _, _, bsdf = material(name)
    k = Nodes(mat.node_tree)
    coord = k.new("ShaderNodeTexCoord").outputs["Object"]
    pat = k.noise(coord, 18.0, 5)
    fine = k.noise(coord, 48.0, 3)
    k.put(bsdf.inputs["Base Color"], k.ramp(pat, [(0.34, dark), (0.68, light)]))
    bsdf.inputs["Roughness"].default_value = 0.85
    bsdf.inputs["Sheen Weight"].default_value = 0.85
    k.bump(k.math("MULTIPLY_ADD", pat, 0.6, fine), 0.16, 0.01, bsdf.inputs["Normal"])
    return mat


def checker(name):
    """Polierter Schachbrett-Marmorboden über Eck mit feiner Marmoräderung und spiegelnder Politur."""
    mat, _, _, bsdf = material(name)
    k = Nodes(mat.node_tree)
    pos = k.new("ShaderNodeNewGeometry").outputs["Position"]
    p = k.xyz(pos)
    node = k.new("ShaderNodeTexChecker")
    node.inputs["Scale"].default_value = 1.15
    k.put(node.inputs["Vector"], k.join(k.math("ADD", p[0], p[1]), k.math("SUBTRACT", p[0], p[1]), 0.5))
    vein = k.noise(pos, 5.5, 6)
    white = k.ramp(vein, [(0.32, (0.28, 0.27, 0.245)), (0.72, (0.5, 0.48, 0.44))])
    black = k.ramp(vein, [(0.28, (0.01, 0.011, 0.014)), (0.76, (0.055, 0.058, 0.068))])
    k.put(bsdf.inputs["Base Color"], k.mix(node.outputs["Fac"], white, black))
    bsdf.inputs["Roughness"].default_value = 0.16
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.35
        bsdf.inputs["Coat Roughness"].default_value = 0.12
    return mat


def flame_material(name, strength):
    """Flamme: unten hell und gelb, zur Spitze rot und durchsichtig. Das Licht wird addiert."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    k = Nodes(mat.node_tree)
    k.n.clear()
    h = k.xyz(k.new("ShaderNodeTexCoord").outputs["Object"])[2]
    color = k.ramp(h, [(0.0, (1.0, 0.62, 0.2)), (1.0, (0.5, 0.02, 0.0)), (0.3, (1.0, 0.36, 0.045)), (0.65, (1.0, 0.12, 0.01))])
    fire, clear, both, out = (k.new(kind) for kind in ("ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeAddShader", "ShaderNodeOutputMaterial"))
    k.put(fire.inputs["Color"], color)
    edge = k.math("POWER", k.math("SUBTRACT", 1.0, k.new("ShaderNodeLayerWeight").outputs["Facing"]), 1.6)
    k.put(fire.inputs["Strength"], k.math("MULTIPLY", k.math("MULTIPLY", k.remap(h, 0.05, 1.0, 1.0, 0.0), edge), strength))
    k.put(both.inputs[0], clear.outputs[0]), k.put(both.inputs[1], fire.outputs[0])
    k.put(out.inputs["Surface"], both.outputs[0])
    mat.surface_render_method = "BLENDED"
    mat.use_backface_culling = False
    return mat


PLASTER_IN = mottled("Wandputz", (0.28, 0.21, 0.115), (0.4, 0.31, 0.175), 1.8, 0.09, 0.86)
STONE_IN = mottled("Werkstein", (0.24, 0.205, 0.155), (0.39, 0.34, 0.265), 3.8, 0.32, 0.8)
FRESCO = fresco_hood_mat("Kaminhaube Fresko")
TABLET = mottled("Freskotafel", (0.022, 0.042, 0.058), (0.048, 0.078, 0.095), 8.0, 0.08, 0.65)
WOOD = mottled("Nussbaum", (0.026, 0.012, 0.006), (0.078, 0.036, 0.016), 3.2, 0.24, 0.46, (6, 6, 0.6))
BEAMWOOD = mottled("Deckenbalken", (0.022, 0.012, 0.007), (0.062, 0.032, 0.015), 2.2, 0.28, 0.56, (5, 0.5, 5))
LEATHER = mottled("Leder Cognac", (0.14, 0.042, 0.014), (0.31, 0.105, 0.035), 10.0, 0.28, 0.32)
DAMASK_RED = damask_mat("Damast Rot", (0.11, 0.008, 0.015), (0.28, 0.028, 0.038))
VELVET_TEAL = damask_mat("Samt Petrol", (0.012, 0.052, 0.068), (0.035, 0.115, 0.135))
PILLOW_GOLD = damask_mat("Kissen Brokat", (0.36, 0.24, 0.09), (0.62, 0.45, 0.2))
MARBLE = mottled("Marmor Grün", (0.007, 0.055, 0.032), (0.09, 0.26, 0.17), 5.2, 0.04, 0.11)
BLACK_MARBLE = mottled("Marmor Schwarz", (0.008, 0.009, 0.011), (0.035, 0.038, 0.044), 6.0, 0.0, 0.15)
PERSIAN = persian_rug_mat("Perserteppich")
RUG_RED = mottled("Läufer Rot", (0.24, 0.012, 0.02), (0.4, 0.038, 0.035), 32.0, 0.18, 0.96, sheen=0.55)
RUG_BLUE = mottled("Läufer Blau", (0.015, 0.035, 0.09), (0.042, 0.075, 0.15), 32.0, 0.18, 0.96, sheen=0.55)
RUG_CREAM = mottled("Franse Hell", (0.48, 0.39, 0.27), (0.65, 0.55, 0.39), 28.0, 0.15, 0.95, sheen=0.4)
TAPESTRY = tapestry_mat("Verdure Wandteppich")
CANVAS = [
    portrait_mat("Porträt 1", (0.018, 0.014, 0.012), (0.18, 0.095, 0.042), (0.62, 0.43, 0.25), "portrait", "y"),
    portrait_mat("Porträt 2", (0.016, 0.02, 0.024), (0.14, 0.095, 0.06), (0.56, 0.41, 0.24), "portrait", "y"),
    portrait_mat("Relief Sepia", (0.04, 0.028, 0.018), (0.18, 0.135, 0.082), (0.48, 0.38, 0.25), "relief", "y"),
]
CANVAS_X = [
    portrait_mat("Porträt 1 X", (0.018, 0.014, 0.012), (0.18, 0.095, 0.042), (0.62, 0.43, 0.25), "portrait", "x"),
    portrait_mat("Porträt 2 X", (0.016, 0.02, 0.024), (0.14, 0.095, 0.06), (0.56, 0.41, 0.24), "portrait", "x"),
    portrait_mat("Relief Sepia X", (0.04, 0.028, 0.018), (0.18, 0.135, 0.082), (0.48, 0.38, 0.25), "relief", "x"),
]
SHADE = plain("Lampenschirm", (1.0, 0.72, 0.42), 0.9, 0, 1.45)
SHADE_WARM = plain("Lampenschirm Warm", (1.0, 0.52, 0.24), 0.9, 0, 1.35)
SOOT = plain("Ruß", (0.012, 0.01, 0.01), 0.94)
CAST_IRON = plain("Gusseisen", (0.018, 0.017, 0.018), 0.42, 0.85)
FIREBRICK = firebrick_mat("Schamotte")
LOG = mottled("Scheit", (0.02, 0.012, 0.008), (0.12, 0.06, 0.03), 14.0, 0.6, 0.9, (1, 6, 6))
WICKER = mottled("Weidenkorb", (0.14, 0.075, 0.028), (0.32, 0.19, 0.085), 24.0, 0.45, 0.85, (1, 1, 5))
GREEN = plain("Tannengrün", (0.01, 0.055, 0.022), 0.82)
BULB = plain("Lichterkette", (1.0, 0.68, 0.32), 1, 0, 13)
PORCELAIN = mottled("Delfter Porzellan", (0.03, 0.085, 0.34), (0.76, 0.8, 0.86), 14.0, 0.04, 0.12)
VITRINE_GLASS = plain("Vitrinenglas", (0.12, 0.14, 0.16), 0.08, 0.05)
CRYSTAL = plain("Kristall", (1.0, 0.94, 0.82), 0.08, 0.25, 0.85)
BRONZE = plain("Bronze", (0.08, 0.055, 0.032), 0.32, 0.88)
WAX = plain("Kerze", (0.86, 0.78, 0.62), 0.55, 0, 0.32)
EMBER = plain("Glut", (1.0, 0.22, 0.02), 1, 0, 5.5)
FACE_GOLD = plain("Zifferblatt innen", (0.95, 0.84, 0.6), 0.45, 0, 0.65)
BLOSSOM = plain("Orchidee", (0.86, 0.52, 0.68), 0.55, sheen=0.55)
ROSE_WHITE = plain("Winterrose", (0.92, 0.86, 0.78), 0.55, sheen=0.45)
LEAF = plain("Blatt", (0.028, 0.11, 0.038), 0.48)
CURTAIN = plain("Samt Weinrot", (0.12, 0.008, 0.016), 0.92, sheen=0.75)
SILVER = plain("Silber", (0.72, 0.71, 0.68), 0.18, 0.95)
SEKT = plain("Sekt", (0.98, 0.78, 0.35), 0.08, 0, 0.55)
BOTTLE = plain("Flasche", (0.012, 0.055, 0.02), 0.1)
BOOK_RED = plain("Lederbuch", (0.16, 0.022, 0.024), 0.55)
FLOOR = checker("Marmorboden")
FIRE = flame_material("Kaminfeuer", 2.2)
FIRE_GLOW = flame_material("Feuerschein", 0.65)

H = dict(plaster=0, stone=1, wood=2, beam=3, brass=4, soot=5, brick=6, green=7, bulb=8, vase=9, iron=10, wax=11, flame=12, curtain=13, ember=14,
         gold=15, red=16, blue=17, cream=18, canvas0=19, canvas1=20, canvas2=21, log=22, dial=23, orchid=24, leaf=25, marble=26, fresco=27,
         tablet=28, persian=29, tapestry=30, cast=31, wicker=32, bronze=33, bmarble=34, silver=35, crystal=36, shade=37, shade_w=38, rose=39)
HALL_MATS = [PLASTER_IN, STONE_IN, WOOD, BEAMWOOD, BRASS, SOOT, FIREBRICK, GREEN, BULB, PORCELAIN, IRON, WAX, FLAME, CURTAIN, EMBER, GOLD, RUG_RED, RUG_BLUE,
             RUG_CREAM, *CANVAS, LOG, FACE_GOLD, BLOSSOM, LEAF, MARBLE, FRESCO, TABLET, PERSIAN, TAPESTRY, CAST_IRON, WICKER, BRONZE, BLACK_MARBLE,
             SILVER, CRYSTAL, SHADE, SHADE_WARM, ROSE_WHITE]
HALL_SMOOTH = (H["brass"], H["green"], H["bulb"], H["vase"], H["wax"], H["flame"], H["curtain"], H["ember"], H["log"], H["orchid"], H["leaf"],
               H["wicker"], H["bronze"], H["silver"], H["crystal"], H["shade"], H["shade_w"], H["rose"])
FIRE_B0, FIRE_B1 = FIRE_Y - 1.62, FIRE_Y + 1.62
FIRE_O0, FIRE_O1, FIRE_OH, FIRE_DEEP = FIRE_Y - 0.92, FIRE_Y + 0.92, F + 1.42, 0.64


def painting(out, wall, u, v, w, h, canvas, ornate=True):
    """Ölgemälde als eigenes Leinwand-Objekt mit korrekter Wand-Achse im tief profilierten Goldrahmen."""
    cm = Mesh()
    wall.slab(cm, (u - w / 2, u + w / 2), (v - h / 2, v + h / 2), (0.0, 0.032), 0)
    idx_c = int(canvas[-1])
    mat_c = CANVAS_X[idx_c] if abs(wall.right[0]) > 0.5 else CANVAS[idx_c]
    place(cm.build("Gemälde", [mat_c]))
    # Äußerer gestufter Prunkrahmen
    for pad, depth, mat in ((0.125, 0.088, "gold"), (0.065, 0.066, "brass"), (0.025, 0.052, "gold")):
        for a, b, c, d in (
            (u - w / 2 - pad, u + w / 2 + pad, v + h / 2 + pad - 0.045, v + h / 2 + pad),
            (u - w / 2 - pad, u + w / 2 + pad, v - h / 2 - pad, v - h / 2 - pad + 0.045),
            (u - w / 2 - pad, u - w / 2 - pad + 0.045, v - h / 2 - pad, v + h / 2 + pad),
            (u + w / 2 + pad - 0.045, u + w / 2 + pad, v - h / 2 - pad, v + h / 2 + pad),
        ):
            wall.slab(out, (a, b), (c, d), (0.0, depth), H[mat])
    if ornate:
        for su in (-1, 1):
            for sv in (-1, 1):
                ball(out, wall.at(u + su * (w / 2 + 0.09), v + sv * (h / 2 + 0.09), 0.085), 0.045, H["gold"], 10)
        ball(out, wall.at(u, v + h / 2 + 0.16, 0.07), (0.14, 0.14, 0.065), H["gold"], 12)
        ball(out, wall.at(u, v + h / 2 + 0.22, 0.075), 0.045, H["brass"], 10)


def wainscoting(out, wall, u0, u1, h=1.25):
    """Dunkle Nussbaum-Wandvertäfelung mit Sockelleiste, profiliertem Kranz und echten Kassettenfeldern."""
    wall.slab(out, (u0, u1), (F, F + h), (0.0, 0.036), H["wood"])
    wall.slab(out, (u0, u1), (F, F + 0.16), (0.036, 0.062), H["wood"])
    wall.slab(out, (u0, u1), (F + h - 0.06, F + h + 0.05), (0.036, 0.078), H["wood"])
    wall.slab(out, (u0, u1), (F + h + 0.05, F + h + 0.085), (0.0, 0.095), H["wood"])
    n_pan = max(1, int(round((u1 - u0) / 0.72)))
    pw = (u1 - u0) / n_pan
    for k in range(n_pan):
        a, b = u0 + k * pw + 0.08, u0 + (k + 1) * pw - 0.08
        if b - a < 0.2:
            continue
        wall.slab(out, (a, b), (F + 0.24, F + h - 0.16), (0.036, 0.056), H["wood"])
        wall.slab(out, (a + 0.055, b - 0.055), (F + 0.295, F + h - 0.215), (0.056, 0.068), H["wood"])


def sconce(out, lights, wall, u, v, energy=26, reach=5.5):
    """Dreiarmiger geschwungener Messing-Wandleuchter mit Kerzen und warmem Schein."""
    c = wall.at(u, v, 0.025)
    disc(out, wall, u, v, 0.12, 0.022, H["brass"], 14)
    ball(out, wall.at(u, v, 0.035), (0.06, 0.06, 0.14), H["gold"], 10)
    for du, dn in ((-0.16, 0.17), (0.0, 0.23), (0.16, 0.17)):
        tip = wall.at(u + du, v + 0.05, dn)
        mid = wall.at(u + du * 0.55, v - 0.07, dn * 0.55)
        tube(out, [c, mid, tip], [0.011, 0.009, 0.009], 6, H["brass"], steps=4)
        lathe(out, [(0.018, 0.0), (0.038, 0.025)], tip, 8, H["brass"])
        candle(out, tip + UP * 0.025, 0.125, 0.013)
    lights.append((tuple(wall.at(u, v + 0.28, 0.36)), energy, reach, False))


def persian_rug(out, cx, cy, w, d):
    """Antiker Perserteppich als eigenes Objekt (damit das symmetrische Medaillon- und Bordürenmuster exakt sitzt!)."""
    rm = Mesh()
    box(rm, (cx - w / 2, cx + w / 2), (cy - d / 2, cy + d / 2), (F, F + 0.015), 0)
    place(rm.build("Perserteppich", [PERSIAN]))
    for sx in (-1, 1):
        box(out, (cx + sx * w / 2, cx + sx * (w / 2 + 0.07)), (cy - d / 2 + 0.04, cy + d / 2 - 0.04), (F, F + 0.006), H["cream"])


def runner_rug(out, x0, x1, y0, y1, along_x=True):
    """Karmesinroter Teppichläufer mit breiter schieferblauer Bordüre (wie im Kronberger Kaminzimmer)."""
    box(out, (x0, x1), (y0, y1), (F, F + 0.011), H["blue"])
    if along_x:
        box(out, (x0, x1), (y0 + 0.2, y1 - 0.2), (F, F + 0.015), H["red"])
    else:
        box(out, (x0 + 0.2, x1 - 0.2), (y0, y1), (F, F + 0.015), H["red"])


def candle(out, p, high=0.16, radius=0.026):
    """Kerze mit Tropfrand und leuchtender Flamme auf dem Punkt p."""
    p = np.asarray(p, float)
    tube(out, [p, p + UP * high], [radius, radius * 0.96], 10, H["wax"])
    ball(out, p + UP * (high + 0.034), (0.012, 0.012, 0.032), H["flame"], 8)


def delft_jar(out, c, scale=1.0):
    """Blau-weiße Delfter Deckelvase (Baluster-Ingwergefäß mit Kuppeldeckel und Knauf)."""
    s = scale
    lathe(out, [
        (0.065 * s, 0.0), (0.08 * s, 0.04 * s), (0.135 * s, 0.14 * s), (0.142 * s, 0.24 * s),
        (0.082 * s, 0.34 * s), (0.068 * s, 0.37 * s), (0.095 * s, 0.39 * s),
        (0.088 * s, 0.44 * s), (0.035 * s, 0.48 * s), (0.022 * s, 0.51 * s), (0.0, 0.53 * s),
    ], c, 14, H["vase"])


def orchid(out, c, seed):
    """Feine blühende Topf-Orchidee mit geschwungenen Rispen und mehrblättrigen Blüten."""
    r = np.random.default_rng(seed)
    c = np.asarray(c, float)
    lathe(out, [(0.07, 0.0), (0.105, 0.13), (0.11, 0.15), (0.0, 0.15)], c, 12, H["vase"])
    for k in range(5):
        a = k * 1.26 + r.uniform(0, 0.5)
        ball(out, c + np.array([0.09 * math.cos(a), 0.09 * math.sin(a), 0.17]), (0.038 + 0.07 * abs(math.cos(a)), 0.038 + 0.07 * abs(math.sin(a)), 0.014), H["leaf"], 8)
    for stem_i in range(2):
        a = r.uniform(0, 6.28) + stem_i * 2.4
        d = np.array([math.cos(a), math.sin(a) * 0.45, 0])
        h_s = 0.56 if stem_i == 0 else 0.44
        stem = [c + UP * 0.15, c + UP * (0.15 + h_s * 0.55) + d * 0.03, c + UP * (0.15 + h_s * 0.92) + d * 0.14, c + UP * (0.15 + h_s) + d * 0.25]
        tube(out, stem, [0.005] * 4, 5, H["leaf"], steps=5)
        for t in np.linspace(0.48, 1.0, 5):
            p = c + UP * (0.15 + h_s * t ** 0.65) + d * 0.25 * t ** 2.0
            for pet in range(3):
                pa = pet * 2.09 + stem_i
                ball(out, p + np.array([0.018 * math.cos(pa), 0.018 * math.sin(pa), 0.008 * math.sin(pa)]), (0.024, 0.022, 0.016), H["orchid"], 6)


def stone_pier(out, wall, u0, u1, z0, z1):
    """Rustizierter Sandstein-Wandpfeiler mit abwechselnd vorstehenden Eckquadern (wie am Kronberger Kamin)."""
    wall.slab(out, (u0, u1), (z0, z1), (0.0, 0.11), H["stone"])
    for k, z in enumerate(np.arange(z0 + 0.05, z1 - 0.35, 0.42)):
        pad = 0.05 if k % 2 == 0 else 0.0
        wall.slab(out, (u0 - pad, u1 + pad), (z, z + 0.34), (0.0, 0.145 if k % 2 == 0 else 0.115), H["stone"])


def hall():
    """Baut die detailreiche Kaminhalle (nach Vorbild Schlosshotel Kronberg) und die Vorhalle.
    Liefert das Netz und die Lichter (Ort, Stärke, Reichweite, Schatten)."""
    out, lights = Mesh(), []
    west, north = Wall((HX0, 0, 0), (0, 1, 0)), Wall((0, HY1, 0), (1, 0, 0))
    east, inside = Wall((HX1, 0, 0), (0, -1, 0)), Wall((0, HY0, 0), (-1, 0, 0))
    w0, w1 = WIN_X - WIN_HW, WIN_X + WIN_HW
    # Korridorbogen im nördlichen Teil der Westwand (rechts vom Kamin, wie im Original!)
    CA0, CA1, CA_SP, CA_RISE = 9.05, 10.75, F + 2.55, 0.85

    # ---- Wände, Korridordurchgang, Kassettendecke auf Steinkonsolen
    pierced(out, west, (HY0, HY1), (F, H_TOP), (-0.34, 0.0), [(CA0, CA1, F, CA_SP, CA_RISE)], H["plaster"])
    north.slab(out, (HX0, HX1), (F, H_TOP), (-0.32, 0.0), H["plaster"])
    pierced(out, east, (-HY1, -HY0), (F, H_TOP), (-0.32, 0.0), [(-ARCH_Y - ARCH_HW, -ARCH_Y + ARCH_HW, F, ARCH_SPRING, ARCH_RISE)], H["plaster"])
    pierced(out, inside, (-HX1, -HX0), (F, H_TOP), (0.0, 0.03), [(-w1, -w0, WIN_SILL, WIN_SPRING, WIN_RISE)], H["plaster"], steps=32)

    # Ostbogen zur Vorhalle (rustizierter Sandstein + Schlussstein-Schild)
    arch_band(out, east, -ARCH_Y - ARCH_HW, -ARCH_Y + ARCH_HW, ARCH_SPRING, ARCH_RISE, 0.3, (-0.36, 0.06), H["stone"], seg=18, key=H["stone"])
    for a, b in ((-ARCH_Y - ARCH_HW - 0.3, -ARCH_Y - ARCH_HW), (-ARCH_Y + ARCH_HW, -ARCH_Y + ARCH_HW + 0.3)):
        east.slab(out, (a, b), (F, ARCH_SPRING), (-0.36, 0.06), H["stone"])

    # Westlicher Korridorbogen + vertiefter Holz-Korridor + farbiges Adelswappen über dem Bogen!
    arch_band(out, west, CA0, CA1, CA_SP, CA_RISE, 0.28, (-0.38, 0.07), H["stone"], seg=18, key=H["stone"])
    stone_pier(out, west, CA0 - 0.34, CA0, F, CA_SP + 0.1)
    stone_pier(out, west, CA1, CA1 + 0.34, F, CA_SP + 0.1)
    # Korridor-Nische sauber hinter der Westwand (x = HX0 - 2.8 .. HX0 - 0.36, durchstößt die Westwand nie!)
    CX0 = HX0 - 2.8
    box(out, (CX0, HX0 - 0.36), (8.6, 8.78), (F, F + 4.3), H["plaster"])
    box(out, (CX0, HX0 - 0.36), (11.02, 11.2), (F, F + 4.3), H["plaster"])
    box(out, (CX0, HX0 - 0.36), (8.6, 11.2), (F + 4.2, F + 4.45), H["beam"])
    box(out, (CX0, CX0 + 0.15), (8.6, 11.2), (F, F + 4.3), H["wood"])
    for y0, y1 in ((9.1, 9.82), (9.98, 10.7)):
        for z0, z1 in ((F + 0.25, F + 1.3), (F + 1.48, F + 2.75)):
            box(out, (CX0 + 0.15, CX0 + 0.21), (y0, y1), (z0, z1), H["wood"])
    # Farbige Wappenkartusche über dem Korridorbogen (sauber modelliert, Schild + Helmzier)
    cu, cv = (CA0 + CA1) / 2, CA_SP + CA_RISE + 0.72
    ball(out, west.at(cu, cv, 0.05), (0.06, 0.34, 0.42), H["gold"], 16)
    for du0, du1, dv0, dv1, mat_k in ((-0.19, 0.0, 0.0, 0.24, "red"), (0.0, 0.19, 0.0, 0.24, "blue"), (-0.19, 0.0, -0.24, 0.0, "blue"), (0.0, 0.19, -0.24, 0.0, "red")):
        west.slab(out, (cu + du0, cu + du1), (cv + dv0, cv + dv1), (0.06, 0.12), H[mat_k])
    ball(out, west.at(cu, cv + 0.4, 0.07), (0.065, 0.16, 0.12), H["gold"], 14)
    lights.append(((HX0 - 1.4, 9.9, F + 3.4), 14, 4.8, False))  # sanftes, gedämpftes Tiefenlicht im Korridor

    # Dunkle Kassettendecke mit eng gestellten Querträgern, Längsrippen und geschnitzten Steinkonsolen
    box(out, (HX0, HX1), (HY0, HY1), (H_TOP, H_TOP + 0.32), H["beam"])
    beam_xs = np.arange(HX0 + 0.55, HX1 - 0.2, 1.12)
    for x in beam_xs:
        box(out, (x - 0.11, x + 0.11), (HY0, HY1), (H_TOP - 0.34, H_TOP), H["beam"])
        box(out, (x - 0.15, x + 0.15), (HY0, HY1), (H_TOP - 0.08, H_TOP), H["beam"])  # Deckenprofil
        # Gestufte Steinkonsolen an Nord- und Südwand unter jedem Balken
        for y_wall, sy in ((HY0, 1), (HY1, -1)):
            if y_wall == HY0 and w0 - 0.3 < x < w1 + 0.3:
                continue
            box(out, (x - 0.13, x + 0.13), (y_wall, y_wall + sy * 0.34), (H_TOP - 0.52, H_TOP - 0.34), H["stone"])
            box(out, (x - 0.1, x + 0.1), (y_wall, y_wall + sy * 0.2), (H_TOP - 0.72, H_TOP - 0.52), H["stone"])
    for y in np.arange(HY0 + 2.1, HY1 - 1.2, 2.25):
        box(out, (HX0, HX1), (y - 0.14, y + 0.14), (H_TOP - 0.42, H_TOP), H["beam"])
    # Umlaufendes dunkles Holzkranzgesims unter der Decke
    for x0, x1, y0, y1 in ((HX0, HX0 + 0.12, HY0, HY1), (HX1 - 0.12, HX1, HY0, HY1), (HX0, HX1, HY0, HY0 + 0.12), (HX0, HX1, HY1 - 0.12, HY1)):
        box(out, (x0, x1), (y0, y1), (H_TOP - 0.34, H_TOP), H["beam"])

    # Profilierte Kassetten-Wandvertäfelung
    wainscoting(out, west, HY0, 2.35, 1.25)
    wainscoting(out, west, 6.75, CA0 - 0.34, 1.25)
    wainscoting(out, north, HX0, 1.9, 1.25)
    wainscoting(out, north, 3.55, HX1, 1.25)
    wainscoting(out, east, -HY1, -ARCH_Y - ARCH_HW - 0.3, 1.25)
    wainscoting(out, east, -ARCH_Y + ARCH_HW + 0.3, -HY0, 1.25)
    wainscoting(out, inside, -w0 + 0.35, -HX0, 1.25)
    wainscoting(out, inside, -HX1, -w1 - 0.35, 1.25)

    # ---- Bogenfenster von innen (Südwand): rustiziertes Sandsteingewände, dunkle Eichensprossen, Orchideen, Kerzen
    arch_band(out, inside, -w1, -w0, WIN_SPRING, WIN_RISE, 0.34, (0.02, 0.12), H["stone"], seg=26, key=H["stone"])
    stone_pier(out, inside, -w1 - 0.36, -w1, WIN_SILL - 0.12, WIN_SPRING + 0.15)
    stone_pier(out, inside, -w0, -w0 + 0.36, WIN_SILL - 0.12, WIN_SPRING + 0.15)
    # Vertäfelte Brüstung und breite Eichen-Fensterbank
    wainscoting(out, inside, -w1 - 0.34, -w0 + 0.34, WIN_SILL - F - 0.08)
    box(out, (w0 - 0.12, w1 + 0.12), (0.42, HY0 + 0.28), (WIN_SILL - 0.04, WIN_SILL + 0.045), H["wood"])
    for i, x in enumerate((WIN_X - 2.05, WIN_X + 0.1, WIN_X + 2.05)):
        orchid(out, (x, 0.72, WIN_SILL + 0.045), 11 + i)
    for i, x in enumerate((WIN_X - 2.48, WIN_X - 1.15, WIN_X - 0.72, WIN_X + 1.08, WIN_X + 1.48, WIN_X + 2.48)):
        c_p = (x, 0.78 + 0.04 * (i % 2), WIN_SILL + 0.045)
        lathe(out, [(0.042, 0.0), (0.015, 0.02), (0.036, 0.045)], c_p, 8, H["brass"])
        candle(out, (c_p[0], c_p[1], c_p[2] + 0.045), 0.11 + 0.045 * (i % 3), 0.026)
    for x in (WIN_X - 1.4, WIN_X + 1.4):
        lights.append(((x, 1.0, WIN_SILL + 0.42), 10, 3.6, False))

    # Geschnitzter 4-flügeliger dunkler Holz-Paravent rechts neben dem Fenster (wie im Original!)
    pv_pts = [(3.45, 1.15), (3.12, 1.52), (3.42, 1.95), (3.12, 2.38), (3.35, 2.75)]
    for (x0, y0), (x1, y1) in zip(pv_pts[:-1], pv_pts[1:]):
        dx, dy = x1 - x0, y1 - y0
        ln = math.hypot(dx, dy)
        pw = Wall((x0, y0, 0), (dx / ln, dy / ln, 0))
        pw.slab(out, (0.0, ln), (F, F + 2.1), (-0.018, 0.018), H["wood"])
        pw.slab(out, (0.06, ln - 0.06), (F + 0.12, F + 1.45), (-0.028, 0.028), H["wood"])
        for u_bar in np.linspace(0.1, ln - 0.1, 4):
            pw.slab(out, (u_bar - 0.012, u_bar + 0.012), (F + 1.48, F + 2.02), (-0.012, 0.012), H["wood"])

    # ---- MONUMENTALER RENAISSANCE-KAMIN AN DER WESTWAND (90° versetzt, nach Vorbild Schlosshotel Kronberg!)
    fp = west
    b0, b1, o0, o1, oh, deep = FIRE_B0, FIRE_B1, FIRE_O0, FIRE_O1, FIRE_OH, FIRE_DEEP
    # Flankierende hohe rustizierte Sandstein-Wandpfeiler links und rechts vom Kamin
    stone_pier(out, fp, b0 - 0.58, b0, F, H_TOP - 0.32)
    stone_pier(out, fp, b1, b1 + 0.58, F, H_TOP - 0.32)

    # Kaminwangen und Sturz aus hellem Werkstein
    for a, b in ((b0, o0), (o1, b1)):
        fp.slab(out, (a, b), (F, oh + 0.48), (0.0, deep), H["stone"])
    fp.slab(out, (o0, o1), (oh, oh + 0.48), (0.0, deep), H["stone"])
    # Kräftige architektonisch gestufte Renaissance-Konsolen und kannelierte Pfeiler (saubere Steinmetzarbeit, keine groben Kugeln!)
    for u in (o0 - 0.35, o1 + 0.35):
        fp.slab(out, (u - 0.23, u + 0.23), (F, F + 0.28), (deep, deep + 0.16), H["stone"])
        fp.slab(out, (u - 0.2, u + 0.2), (F + 0.28, F + 0.36), (deep, deep + 0.13), H["stone"])
        fp.slab(out, (u - 0.18, u + 0.18), (F + 0.36, oh - 0.36), (deep, deep + 0.09), H["stone"])
        for k in (-0.1, -0.033, 0.033, 0.1):  # vier feine Kanneluren
            fp.slab(out, (u + k - 0.016, u + k + 0.016), (F + 0.4, oh - 0.4), (deep + 0.09, deep + 0.118), H["stone"])
        # Gestufte Voluten-Konsole mit profiliertem Kapitell und vergoldeter Zierrosette
        fp.slab(out, (u - 0.19, u + 0.19), (oh - 0.36, oh - 0.14), (deep, deep + 0.15), H["stone"])
        fp.slab(out, (u - 0.21, u + 0.21), (oh - 0.14, oh + 0.1), (deep, deep + 0.2), H["stone"])
        fp.slab(out, (u - 0.23, u + 0.23), (oh + 0.1, oh + 0.36), (deep, deep + 0.25), H["stone"])
        fp.slab(out, (u - 0.14, u + 0.14), (oh - 0.06, oh + 0.28), (deep + 0.25, deep + 0.28), H["stone"])
        disc(out, fp, u, oh + 0.12, 0.065, deep + 0.285, H["gold"], 16)
    # Relief-Fries mit sauber profilierten Kassetten, Mittelkartusche und echtem Zahnschnitt-Gesims (28 Dentils!)
    for v0, v1, n1 in ((oh + 0.02, oh + 0.07, deep + 0.09), (oh + 0.36, oh + 0.43, deep + 0.15), (oh + 0.43, oh + 0.56, deep + 0.3)):
        fp.slab(out, (b0 - 0.18, b1 + 0.18), (v0, v1), (0.0, n1), H["stone"])
    fp.slab(out, (o0 - 0.04, o1 + 0.04), (oh + 0.07, oh + 0.36), (deep, deep + 0.04), H["stone"])
    # Zentrale geschnitzte Renaissance-Kartusche + gerahmte Relief-Kassetten im Fries
    fp.slab(out, (FIRE_Y - 0.22, FIRE_Y + 0.22), (oh + 0.1, oh + 0.33), (deep + 0.04, deep + 0.095), H["stone"])
    disc(out, fp, FIRE_Y, oh + 0.215, 0.095, deep + 0.1, H["gold"], 20)
    for du0, du1 in ((-0.82, -0.32), (0.32, 0.82)):
        fp.slab(out, (FIRE_Y + du0, FIRE_Y + du1), (oh + 0.12, oh + 0.31), (deep + 0.04, deep + 0.075), H["stone"])
        fp.slab(out, (FIRE_Y + du0 + 0.05, FIRE_Y + du1 - 0.05), (oh + 0.16, oh + 0.27), (deep + 0.075, deep + 0.09), H["stone"])
    for u in np.linspace(b0 - 0.1, b1 + 0.1, 28):  # Zahnschnitt unter der Simsplatte
        fp.slab(out, (u - 0.032, u + 0.032), (oh + 0.37, oh + 0.43), (deep + 0.13, deep + 0.23), H["stone"])

    # Feuerraum: rotes Ziegelmauerwerk, dunkle Herdplatte, schräge gusseiserne Haube innen, geschmiedetes Funkengitter
    fp.slab(out, (o0, o1), (F, oh), (0.0, 0.08), H["brick"])
    for u in (o0, o1):
        fp.slab(out, (u - 0.02, u + 0.02), (F, oh), (0.0, deep - 0.02), H["brick"])
    fp.slab(out, (o0, o1), (oh - 0.02, oh), (0.0, deep - 0.02), H["soot"])
    fp.slab(out, (b0 - 0.18, b1 + 0.18), (F, F + 0.045), (0.0, deep + 0.65), H["bmarble"])  # dunkle Herdplatte
    # Schräge schwarze Gusseisen-Haube oben im Feuerraum (ikonisches Detail aus dem Foto!)
    out.add([fp.at((o0 + 0.08, o1 - 0.08)[a], (oh - 0.36, oh - 0.02)[b], (0.28, deep - 0.02)[b] + (0.0, 0.035)[c])
             for a in (0, 1) for b in (0, 1) for c in (0, 1)], CUBE, H["cast"])
    fp.slab(out, (o0 + 0.08, o1 - 0.08), (oh - 0.4, oh - 0.35), (0.25, deep - 0.02), H["cast"])
    # Ornamentales schmiedeeisernes Kamingitter / Feuerkorb mit S-Schnörkeln
    for u in np.linspace(o0 + 0.18, o1 - 0.18, 9):
        fp.slab(out, (u - 0.011, u + 0.011), (F + 0.05, F + 0.56), (deep - 0.04, deep - 0.01), H["cast"])
    for v in (F + 0.12, F + 0.52):
        fp.slab(out, (o0 + 0.14, o1 - 0.14), (v - 0.012, v + 0.012), (deep - 0.04, deep - 0.01), H["cast"])
    for du in (-0.36, 0.0, 0.36):  # geschwungene Schmiedeeisen-Schnörkel in der Mitte
        ring = [fp.at(FIRE_Y + du + 0.11 * math.cos(a), F + 0.34 + 0.13 * math.sin(a), deep - 0.02) for a in np.linspace(0, 2 * math.pi, 13)]
        tube(out, ring, [0.01] * 13, 5, H["cast"])
    for u in (FIRE_Y - 0.56, FIRE_Y + 0.56):  # Feuerböcke mit Messingkugeln
        fp.slab(out, (u - 0.022, u + 0.022), (F + 0.05, F + 0.14), (0.14, deep + 0.12), H["cast"])
        fp.slab(out, (u - 0.022, u + 0.022), (F + 0.05, F + 0.64), (deep + 0.07, deep + 0.12), H["cast"])
        ball(out, fp.at(u, F + 0.69, deep + 0.095), 0.052, H["brass"], 10)
    # Holzscheite und reiches Glutbett
    for n, v, half, r_, skew in ((0.2, F + 0.21, 0.72, 0.088, 0.04), (0.4, F + 0.21, 0.66, 0.082, -0.05), (0.31, F + 0.36, 0.6, 0.076, 0.07), (0.26, F + 0.44, 0.48, 0.064, -0.06)):
        tube(out, [fp.at(FIRE_Y - half, v, n - skew), fp.at(FIRE_Y, v + 0.015, n), fp.at(FIRE_Y + half, v, n + skew)], [r_, r_ * 1.06, r_ * 0.94], 8, H["log"], ridges=0.14, seed=n * 11)
    balls(out, [fp.at(FIRE_Y + rng.uniform(-0.62, 0.62), F + rng.uniform(0.06, 0.3), rng.uniform(0.14, 0.46)) for _ in range(56)], 0.036, H["ember"])

    # Hohe trapezförmige Fresko-Kaminhaube als eigenes Objekt (damit das Fresko-Muster exakt 0..1 sitzt!)
    hb = oh + 0.56
    hood_n = lambda v: deep + (0.22 - deep) * (v - hb) / (H_TOP - 0.32 - hb)  # noqa: E731
    hood_w = lambda v: 1.54 + (0.82 - 1.54) * (v - hb) / (H_TOP - 0.32 - hb)  # noqa: E731
    hm_hood = Mesh()
    hm_hood.add([fp.at(FIRE_Y + (-1, 1)[a] * hood_w((hb, H_TOP - 0.32)[b]), (hb, H_TOP - 0.32)[b], (0.0, hood_n((hb, H_TOP - 0.32)[b]))[c])
                 for a in (0, 1) for b in (0, 1) for c in (0, 1)], CUBE, 0)
    place(hm_hood.build("Kaminhaube", [FRESCO]))
    for sx in (-1, 1):  # profilierte Werkstein-Kanten der Haube
        out.add([fp.at(FIRE_Y + sx * (hood_w((hb, H_TOP - 0.32)[b]) - (0.0, 0.16)[a]), (hb, H_TOP - 0.32)[b], hood_n((hb, H_TOP - 0.32)[b]) + (-0.04, 0.045)[c])
                 for a in (0, 1) for b in (0, 1) for c in (0, 1)], CUBE, H["stone"])
    fp.slab(out, (FIRE_Y - 1.56, FIRE_Y + 1.56), (hb, hb + 0.12), (0.0, deep + 0.05), H["stone"])
    # Dunkle gerahmte Ziertafel im oberen Mittelteil der Haube (ohne Schrift, rein dekorative goldene Rahmenleisten)
    t_v0, t_v1, t_hw = F + 3.48, F + 4.58, 0.52
    out.add([fp.at(FIRE_Y + (-t_hw, t_hw)[a], (t_v0, t_v1)[b], hood_n((t_v0, t_v1)[b]) + (0.0, 0.025)[c])
             for a in (0, 1) for b in (0, 1) for c in (0, 1)], CUBE, H["tablet"])
    for a, b, c, d in ((-t_hw - 0.05, t_hw + 0.05, t_v1, t_v1 + 0.05), (-t_hw - 0.05, t_hw + 0.05, t_v0 - 0.05, t_v0),
                       (-t_hw - 0.05, -t_hw, t_v0, t_v1), (t_hw, t_hw + 0.05, t_v0, t_v1)):
        out.add([fp.at(FIRE_Y + (a, b)[i], (c, d)[j], hood_n((c, d)[j]) + (0.0, 0.042)[k]) for i in (0, 1) for j in (0, 1) for k in (0, 1)], CUBE, H["gold"])
    # Feine dekorative Goldlinien auf der Tafel (Ornament-Raute, keine Buchstaben!)
    tc_v = (t_v0 + t_v1) / 2
    diam = [fp.at(FIRE_Y + du, tc_v + dv, hood_n(tc_v + dv) + 0.032) for du, dv in ((0, 0.28), (0.28, 0), (0, -0.28), (-0.28, 0), (0, 0.28))]
    tube(out, diam, [0.008] * 5, 5, H["gold"])
    ball(out, fp.at(FIRE_Y, tc_v, hood_n(tc_v) + 0.034), (0.018, 0.042, 0.042), H["gold"], 8)

    # Auf dem Kaminsims: Delfter Blau-Weiß-Porzellanvasen, goldene Kaminuhr, Messingleuchter, natürliche Tannenzweige
    top = oh + 0.56
    for u, sc in ((FIRE_Y - 1.46, 0.92), (FIRE_Y - 0.88, 0.72), (FIRE_Y + 0.88, 0.72), (FIRE_Y + 1.46, 0.92)):
        delft_jar(out, fp.at(u, top, deep + 0.02), sc)
    # Antike vergoldete Kaminuhr in der Mitte (Zeiger auf zwölf)
    fp.slab(out, (FIRE_Y - 0.21, FIRE_Y + 0.21), (top, top + 0.06), (deep - 0.06, deep + 0.18), H["gold"])
    fp.slab(out, (FIRE_Y - 0.16, FIRE_Y + 0.16), (top + 0.06, top + 0.44), (deep - 0.04, deep + 0.16), H["bronze"])
    ball(out, fp.at(FIRE_Y, top + 0.47, deep + 0.06), (0.06, 0.13, 0.07), H["gold"], 10)
    disc(out, fp, FIRE_Y, top + 0.25, 0.115, deep + 0.165, H["dial"], 20)
    fp.slab(out, (FIRE_Y - 0.007, FIRE_Y + 0.007), (top + 0.25, top + 0.34), (deep + 0.166, deep + 0.172), H["iron"])
    for u in (FIRE_Y - 0.52, FIRE_Y + 0.52):  # zierliche Simsleuchter
        c = fp.at(u, top, deep + 0.06)
        lathe(out, [(0.065, 0.0), (0.018, 0.04), (0.018, 0.26), (0.048, 0.29), (0.0, 0.29)], c, 10, H["brass"])
        candle(out, c + UP * 0.29, 0.18, 0.018)
    # Natürliche kleine Tannenzweig-Gestecke mit winzigen Lichtern an den beiden Ecken des Simses (kein dicker Schlauch!)
    for su in (-1, 1):
        base_u = FIRE_Y + su * 1.18
        for k in range(10):
            du = rng.uniform(-0.34, 0.34)
            dn = rng.uniform(0.05, 0.24)
            dz = rng.uniform(0.02, 0.12)
            p0 = fp.at(base_u, top + 0.02, deep + 0.08)
            p1 = fp.at(base_u + du, top + dz, deep + 0.08 + dn)
            tube(out, [p0, (p0 + p1) * 0.5 + UP * 0.03, p1], [0.024, 0.034, 0.012], 5, H["green"], ridges=0.55, seed=k * 3.1 + su)
            if k % 2 == 0:
                ball(out, p1 + UP * 0.015, 0.014, H["bulb"], 6)

    # Hohe Messing-Kirchenleuchter beidseits des Kamins + geflochtener Weidenkorb voller Brennholz!
    for u in (b0 - 0.28, b1 + 0.28):
        c = fp.at(u, F, 0.52)
        lathe(out, [(0.18, 0.0), (0.14, 0.06), (0.045, 0.14), (0.032, 0.52), (0.075, 0.58), (0.028, 0.66), (0.028, 1.12), (0.11, 1.22), (0.0, 1.22)], c, 14, H["brass"])
        candle(out, c + UP * 1.22, 0.34, 0.038)
        lights.append((tuple(c + UP * 1.72 + fp.normal * 0.25), 14, 3.8, False))
    # Weidenkorb rechts neben der Feueröffnung mit gestapelten Holzscheiten
    bk = fp.at(b1 - 0.1, F, 0.94)
    lathe(out, [(0.24, 0.0), (0.28, 0.22), (0.31, 0.44), (0.28, 0.46), (0.25, 0.04)], bk, 16, H["wicker"])
    for k in range(8):
        ang = k * 0.78 + 0.3
        r_l = 0.06 + 0.1 * (k % 2)
        p0 = bk + np.array([r_l * math.cos(ang), r_l * math.sin(ang), 0.14])
        p1 = p0 + np.array([0.07 * math.cos(ang), 0.07 * math.sin(ang), 0.44 + 0.06 * (k % 3)])
        tube(out, [p0, p1], [0.052, 0.048], 7, H["log"], ridges=0.14, seed=k * 5.0)

    # ---- Gemälde, Anrichte mit Delfter Tischlampe, Vitrine, Wandteppich, Büste, Standuhr
    # Westwand links vom Kamin (Richtung Bogenfenster): großes Barockporträt + kleines Bild darunter
    painting(out, west, 1.55, F + 3.45, 1.25, 1.95, "canvas0", ornate=True)
    painting(out, west, 1.55, F + 1.85, 0.58, 0.68, "canvas2", ornate=False)
    # Westwand rechts vom Kamin: zwei übereinander hängende Goldrahmengemälde (wie im Kronberg-Foto!)
    painting(out, west, 7.62, F + 4.1, 1.15, 1.32, "canvas1", ornate=True)
    painting(out, west, 7.62, F + 2.52, 1.12, 1.1, "canvas2", ornate=True)
    # Dunkle Nussbaum-Konsole rechts vom Kamin mit blau-weißer Delfter Tischlampe und kleiner Bronzefigur
    box(out, (HX0 + 0.04, HX0 + 0.58), (6.95, 8.35), (F + 0.86, F + 0.92), H["wood"])
    box(out, (HX0 + 0.06, HX0 + 0.54), (7.02, 8.28), (F + 0.12, F + 0.86), H["wood"])
    lamp_base = np.array([HX0 + 0.34, 7.28, F + 0.92])
    delft_jar(out, lamp_base, 0.72)
    lathe(out, [(0.23, 0.36), (0.14, 0.66)], lamp_base, 18, H["shade_w"])
    lights.append((tuple(lamp_base + UP * 0.55 + np.array([0.22, 0, 0])), 11, 3.6, False))
    # Kleine stehende Bronzestatue neben der Lampe
    st_c = np.array([HX0 + 0.32, 7.95, F + 0.92])
    box(out, (st_c[0] - 0.08, st_c[0] + 0.08), (st_c[1] - 0.08, st_c[1] + 0.08), (st_c[2], st_c[2] + 0.12), H["wood"])
    lathe(out, [(0.055, 0.12), (0.04, 0.28), (0.052, 0.42), (0.03, 0.48), (0.038, 0.55), (0.0, 0.59)], st_c, 10, H["bronze"])

    # Südwand links vom Fenster: Goldrahmengemälde & Wandleuchter
    painting(out, inside, 4.05, F + 3.25, 1.2, 1.65, "canvas1", ornate=True)
    sconce(out, lights, inside, 3.15, F + 2.7, 18, 4.8)

    # Nordwand: ikonische 3-teilige dunkle Glasvitrine voller Porzellan + riesiger Verdure-Wandteppich darüber!
    vx0, vx1, vd = -4.05, 0.85, 0.54
    box(out, (vx0, vx1), (HY1 - vd, HY1 - 0.03), (F, F + 0.92), H["wood"])  # geschlossener Unterschrank
    box(out, (vx0 - 0.06, vx1 + 0.06), (HY1 - vd - 0.05, HY1 - 0.02), (F + 2.58, F + 2.74), H["wood"])  # Gesims
    box(out, (vx0, vx1), (HY1 - 0.08, HY1 - 0.02), (F + 0.92, F + 2.58), H["wood"])  # Rückwand
    for x_p in np.linspace(vx0, vx1, 4):  # vier Ständer für 3 Vitrinenfelder
        box(out, (x_p - 0.06, x_p + 0.06), (HY1 - vd, HY1 - 0.02), (F + 0.92, F + 2.58), H["wood"])
    for z_sh in (F + 1.38, F + 1.82, F + 2.24):  # drei beleuchtete Fachböden voller Antiquitäten
        box(out, (vx0 + 0.06, vx1 - 0.06), (HY1 - vd + 0.06, HY1 - 0.08), (z_sh - 0.02, z_sh), H["wood"])
        for x_obj in np.linspace(vx0 + 0.25, vx1 - 0.25, 12):
            if any(abs(x_obj - xp) < 0.14 for xp in np.linspace(vx0, vx1, 4)):
                continue
            c_obj = (x_obj, HY1 - 0.28, z_sh)
            kind = int(abs(x_obj * 10 + z_sh * 7)) % 3
            if kind == 0:
                delft_jar(out, c_obj, 0.45)
            elif kind == 1:
                lathe(out, [(0.05, 0.0), (0.015, 0.08), (0.065, 0.18), (0.055, 0.24), (0.0, 0.24)], c_obj, 10, H["gold"])
            else:
                ball(out, (c_obj[0], c_obj[1] + 0.12, c_obj[2] + 0.14), (0.12, 0.025, 0.12), H["vase"], 10)  # Porzellanteller
    for x_l in (-3.2, -1.6, 0.0):  # warmes, dezentes Innenlicht der Vitrine
        lights.append(((x_l, HY1 - 0.34, F + 2.45), 11, 3.2, False))
    # Großer Verdure-Wandteppich über der Vitrine (als eigenes Objekt für exakte 0..1-Bordürenkoordinaten!)
    tm_tap = Mesh()
    north.slab(tm_tap, (vx0 + 0.1, vx1 - 0.1), (F + 2.9, F + 5.25), (0.0, 0.045), 0)
    place(tm_tap.build("Wandteppich", [TAPESTRY]))
    tube(out, [(vx0, HY1 - 0.06, F + 5.3), (vx1, HY1 - 0.06, F + 5.3)], [0.022, 0.022], 8, H["brass"])
    # Bronzebüste auf kanneliertem Holzsockel neben der Vitrine
    bc = np.array([-4.78, HY1 - 0.56, F])
    box(out, (bc[0] - 0.22, bc[0] + 0.22), (bc[1] - 0.22, bc[1] + 0.22), (F, F + 1.18), H["wood"])
    box(out, (bc[0] - 0.26, bc[0] + 0.26), (bc[1] - 0.26, bc[1] + 0.26), (F + 1.18, F + 1.24), H["wood"])
    lathe(out, [(0.09, 1.24), (0.06, 1.32), (0.2, 1.46), (0.065, 1.58), (0.09, 1.72), (0.065, 1.84), (0.0, 1.88)], bc, 12, H["bronze"])
    # Standuhr an der Nordwand (wie im Kronberger Kaminzimmer!)
    gc = np.array([1.42, HY1 - 0.32, F])
    box(out, (gc[0] - 0.26, gc[0] + 0.26), (gc[1] - 0.22, gc[1] + 0.22), (F, F + 0.55), H["wood"])
    box(out, (gc[0] - 0.2, gc[0] + 0.2), (gc[1] - 0.17, gc[1] + 0.17), (F + 0.55, F + 1.72), H["wood"])
    box(out, (gc[0] - 0.25, gc[0] + 0.25), (gc[1] - 0.21, gc[1] + 0.21), (F + 1.72, F + 2.28), H["wood"])
    disc(out, north, gc[0], F + 2.0, 0.155, 0.54, H["dial"], 18)
    north.slab(out, (gc[0] - 0.008, gc[0] + 0.008), (F + 2.0, F + 2.12), (0.542, 0.55), H["iron"])
    # Nebenraum-Tür an der Nordwand + Supraporte
    north.slab(out, (2.05, 3.45), (F, F + 2.8), (0.0, 0.06), H["wood"])
    for a, b in ((2.16, 2.7), (2.8, 3.34)):
        for c_z, d_z in ((F + 0.22, F + 1.2), (F + 1.35, F + 2.64)):
            north.slab(out, (a, b), (c_z, d_z), (0.06, 0.095), H["wood"])
    for a, b, c_z, d_z in ((1.82, 2.05, F, F + 3.04), (3.45, 3.68, F, F + 3.04), (1.82, 3.68, F + 2.8, F + 3.04)):
        north.slab(out, (a, b), (c_z, d_z), (0.0, 0.11), H["stone"])
    painting(out, north, 2.75, F + 3.95, 1.15, 0.85, "canvas0", ornate=False)

    # Ostwand: großes Porträt und dreiarmige Wandleuchter beidseits des Durchgangs
    painting(out, east, -8.55, F + 3.2, 1.45, 1.95, "canvas0", ornate=True)
    sconce(out, lights, east, -6.2, F + 2.65, 22, 5.2)
    sconce(out, lights, east, -1.6, F + 2.65, 20, 5.0)
    sconce(out, lights, north, -4.65, F + 2.8, 16, 4.8)

    # Teppiche und eingelegte dunkle Marmorbordüren
    persian_rug(out, -2.35, FIRE_Y, 4.7, 4.3)
    persian_rug(out, WIN_X + 0.25, 2.45, 3.8, 2.15)
    runner_rug(out, CX0 + 0.2, HX1 - 0.35, 9.25, 10.55, along_x=True)
    # Schwarze Marmorbänder entlang des Läufers
    for y_b in (9.02, 10.78):
        box(out, (HX0, HX1), (y_b - 0.07, y_b + 0.07), (F, F + 0.004), H["bmarble"])

    # ---- Vorhalle: Kassetten-Vertäfelung, Kassettendecke, Wandleuchter, Konsole mit üppigem Wintergesteck
    v_east, v_north, v_south, v_west = Wall((VX1, 0, 0), (0, -1, 0)), Wall((0, VY1, 0), (1, 0, 0)), Wall((0, HY0, 0), (-1, 0, 0)), Wall((VX0, 0, 0), (0, 1, 0))
    v_east.slab(out, (-VY1 - 0.3, -HY0), (F, V_TOP), (-0.3, 0.0), H["plaster"])
    v_north.slab(out, (VX0 - 0.3, VX1 + 0.3), (F, V_TOP), (-0.3, 0.0), H["plaster"])
    pierced(out, v_south, (-VX1, -VX0), (F, V_TOP), (0.0, 0.03), [(-DOOR_X - DOOR_HW, -DOOR_X + DOOR_HW, F, DOOR_H, DOOR_RISE)], H["plaster"])
    box(out, (VX0 - 0.3, VX1 + 0.3), (HY0, VY1 + 0.3), (V_TOP, V_TOP + 0.25), H["beam"])
    for y in np.arange(HY0 + 0.85, VY1, 1.1):
        box(out, (VX0, VX1), (y - 0.09, y + 0.09), (V_TOP - 0.2, V_TOP), H["beam"])
    for x in (VX0 + 1.65, VX1 - 1.65):
        box(out, (x - 0.08, x + 0.08), (HY0, VY1), (V_TOP - 0.16, V_TOP), H["beam"])
    wainscoting(out, v_east, -VY1, -HY0, 1.52)
    wainscoting(out, v_north, VX0, VX1, 1.52)
    wainscoting(out, v_west, HY0, ARCH_Y - ARCH_HW - 0.3, 1.52)
    wainscoting(out, v_west, ARCH_Y + ARCH_HW + 0.3, VY1, 1.52)
    for u in (-2.05, -4.95):
        sconce(out, lights, v_east, u, F + 2.55, 42, 6.8)
    # Grüne Marmorkonsole auf gedrechselten Beinen + Delfter Vase mit feinem Tannen- und Winterrosen-Gesteck
    box(out, (DOOR_X - 0.92, DOOR_X + 0.92), (VY1 - 0.56, VY1 - 0.04), (F + 0.86, F + 0.92), H["marble"])
    box(out, (DOOR_X - 0.86, DOOR_X + 0.86), (VY1 - 0.52, VY1 - 0.08), (F + 0.78, F + 0.86), H["wood"])
    for sx in (-1, 1):
        for y_l in (VY1 - 0.48, VY1 - 0.14):
            lathe(out, [(0.042, 0.0), (0.025, 0.18), (0.045, 0.45), (0.032, 0.78)], (DOOR_X + sx * 0.76, y_l, F), 10, H["brass"])
    vc = np.array([DOOR_X, VY1 - 0.3, F + 0.92])
    delft_jar(out, vc, 1.05)
    for k in range(28):
        d = rng.normal(0, 1, 3) * (0.42, 0.24, 0.28) + (0, -0.06, 0.68)
        p_mid = vc + UP * 0.42 + d * 0.55 + UP * 0.08
        p_end = vc + UP * 0.42 + d
        tube(out, [vc + UP * 0.42, p_mid, p_end], [0.024, 0.038, 0.014], 5, H["green"], ridges=0.5, seed=float(d[0]) + k)
        if k % 3 == 0:
            ball(out, p_end + rng.normal(0, 0.02, 3), 0.038, H["rose"], 8)
        elif k % 2 == 0:
            ball(out, p_mid + rng.normal(0, 0.04, 3), 0.016, H["bulb"], 6)
    painting(out, v_north, DOOR_X, F + 3.05, 1.55, 1.1, "canvas1", ornate=True)
    lights.append(((DOOR_X, VY1 - 0.95, F + 2.2), 34, 5.5, False))
    runner_rug(out, DOOR_X - 0.88, DOOR_X + 0.88, HY0 + 0.2, VY1 - 0.8, along_x=False)
    box(out, (DOOR_X - DOOR_HW, DOOR_X + DOOR_HW), (-0.02, HY0 + 0.06), (F - 0.012, F + 0.01), H["stone"])
    return out, lights


hall_mesh, hall_spots = hall()
place(hall_mesh.build("Halle", HALL_MATS, HALL_SMOOTH))
floor = Mesh()
box(floor, (HX0 - 2.8, VX1), (HY0, HY1), (F - 0.06, F), 0)
place(floor.build("Marmorboden", [FLOOR]))
room_lights = [(glow(p, energy, radius=0.25, reach=far, shadow=shadow), energy) for p, energy, far, shadow in hall_spots]


# ---------------------------------------------------------------- Möbel & Requisiten (detailreiche Salon-Ausstattung)
def chesterfield(length, with_pillows=True):
    """Detailreiches Chesterfield-Ledersofa mit gerollten Lehnen, Rautenheftung, Ziernägeln, Keder-Sitzkissen und Zierkissen."""
    out, hl = Mesh(), length / 2
    # Korpus-Basis mit leicht profilierter Zarge
    box(out, (-hl + 0.04, hl - 0.04), (-0.45, 0.44), (0.11, 0.31), 0)
    # Gedrechselte Holz-Kugelfüße mit Messingrollen
    for sx in (-1, 1):
        for y in (-0.36, 0.36):
            lathe(out, [(0.024, 0.0), (0.024, 0.03), (0.056, 0.075), (0.042, 0.115)], (sx * (hl - 0.14), y, 0.0), 10, 2)
    # Prall gepolsterte Sitzkissen mit Keder-Kante
    n = 2 if length < 2.0 else 3
    for i in range(n):
        a = -hl + 0.25 + (length - 0.5) * i / n
        b = -hl + 0.25 + (length - 0.5) * (i + 1) / n
        cx, rx = (a + b) / 2, (b - a) / 2 * 1.01
        ball(out, (cx, -0.11, 0.345), (rx, 0.39, 0.105), 3, 18)
        # Vordere Keder-Naht
        tube(out, [(a + 0.02, -0.47, 0.39), (cx, -0.485, 0.395), (b - 0.02, -0.47, 0.39)], [0.011] * 3, 6, 3)
    # Rückenlehne etwas schlanker (Krone bei 0,68 statt 0,74), damit das Paar dahinter voll und frei wirkt
    box(out, (-hl + 0.02, hl - 0.02), (0.23, 0.45), (0.11, 0.67), 0)
    tube(out, [(-hl, 0.36, 0.68), (0, 0.36, 0.685), (hl, 0.36, 0.68)], [0.145, 0.15, 0.145], 16, 3)
    # Feine, flache Rautenheftung (weiche Lederkissen + Knöpfe, keine herausstehenden Kugeln)
    for row, z in enumerate((0.46, 0.58)):
        xs = np.arange(-hl + 0.38 + 0.1 * (row % 2), hl - 0.32, 0.2)
        for x in xs:
            ball(out, (x, 0.225, z), 0.013, 0, 8)
            ball(out, (x + 0.1, 0.222, z + 0.055), (0.095, 0.024, 0.058), 3, 10)
    # Gerollte Armlehnen mit vorderen Lederfalten und Messing-Ziernägeln
    for sx in (-1, 1):
        box(out, (sx * (hl - 0.25), sx * hl), (-0.45, 0.45), (0.11, 0.64), 0)
        tube(out, [(sx * (hl - 0.11), -0.5, 0.66), (sx * (hl - 0.11), 0.0, 0.675), (sx * (hl - 0.11), 0.36, 0.68)], [0.15, 0.152, 0.145], 16, 3)
        ball(out, (sx * (hl - 0.11), -0.5, 0.66), (0.15, 0.05, 0.15), 3, 16)
        for a in np.linspace(-2.1, 2.1, 11):
            ball(out, (sx * (hl - 0.11) + 0.135 * math.sin(a), -0.535, 0.66 + 0.135 * math.cos(a)), 0.01, 1, 6)
        ball(out, (sx * hl, 0.36, 0.68), (0.05, 0.145, 0.145), 3, 16)
    balls(out, [(x, 0.458, 0.145) for x in np.arange(-hl + 0.06, hl - 0.04, 0.068)], 0.011, 1, 6)
    balls(out, [(x, 0.458, 0.64) for x in np.arange(-hl + 0.14, hl - 0.1, 0.08)], 0.009, 1, 6)
    if with_pillows:
        # Zwei weich angeschmiegte quadratisch-runde Brokat-/Damast-Zierkissen in den äußeren Sofaecken
        for sx, mat_i in ((-1, 4), (1, 5)):
            ball(out, (sx * (hl - 0.38), 0.09, 0.51), (0.17, 0.095, 0.155), mat_i, 14)
    return out.build("Sofa", [LEATHER, BRASS, WOOD, LEATHER, PILLOW_GOLD, DAMASK_RED], (1, 2, 3, 4, 5))


def armchair(fabric_mat, name="Sessel"):
    """Geschnitzter Salonsessel mit Damast- oder Samtbezug, geschwungener Holzlehne und gepolsterten Armlehnen."""
    out = Mesh()
    # Gestell & Zarge
    box(out, (-0.31, 0.31), (-0.31, 0.29), (0.33, 0.43), 1)
    ball(out, (0, -0.02, 0.445), (0.31, 0.3, 0.075), 2, 14)  # pralles Sitzkissen
    # Geschwungene Rückenlehne mit geschnitztem Holzrahmen
    out.add([(x, y, z) for x in (-0.3, 0.3) for y, z in ((0.22, 0.44), (0.35, 1.04), (0.3, 0.44), (0.43, 1.02))], CUBE, 0)
    ball(out, (0, 0.29, 0.74), (0.28, 0.06, 0.27), 2, 14)  # weiches Rückenpolster
    tube(out, [(-0.32, 0.3, 0.44), (-0.33, 0.38, 0.98), (0.0, 0.41, 1.1), (0.33, 0.38, 0.98), (0.32, 0.3, 0.44)], [0.026, 0.028, 0.036, 0.028, 0.026], 8, 1, steps=4)
    for sx in (-1, 1):
        # Geschwungene Cabriole-Beine
        tube(out, [(sx * 0.29, -0.28, 0.0), (sx * 0.31, -0.31, 0.18), (sx * 0.29, -0.27, 0.38)], [0.02, 0.028, 0.036], 8, 1, steps=3)
        tube(out, [(sx * 0.28, 0.28, 0.0), (sx * 0.3, 0.3, 0.18), (sx * 0.29, 0.27, 0.38)], [0.02, 0.028, 0.036], 8, 1, steps=3)
        # Geschwungene Armlehne mit kleinem Polster
        tube(out, [(sx * 0.32, 0.34, 0.72), (sx * 0.35, 0.02, 0.69), (sx * 0.33, -0.27, 0.63), (sx * 0.3, -0.29, 0.4)], [0.025] * 4, 8, 1, steps=4)
        ball(out, (sx * 0.345, 0.0, 0.705), (0.035, 0.14, 0.024), 2, 10)
    return out.build(name, [fabric_mat, WOOD, fabric_mat], (1, 2))


def coffee_table(w, d, high=0.45, hero=True):
    """Grüner Marmor-Salontisch mit geschnitzter Holzzarge, Silber-Sektkühler, Sektgläsern, Winterrosen & Lederbuch."""
    out = Mesh()
    # Geaderte grüne Marmorplatte mit gestufter Kante
    box(out, (-w / 2, w / 2), (-d / 2, d / 2), (high - 0.045, high), 0)
    box(out, (-w / 2 + 0.045, w / 2 - 0.045), (-d / 2 + 0.045, d / 2 - 0.045), (high - 0.13, high - 0.045), 1)
    for sx in (-1, 1):
        for sy in (-1, 1):
            lathe(out, [(0.022, 0.0), (0.032, 0.12), (0.028, 0.24), (0.044, high - 0.11)], (sx * (w / 2 - 0.1), sy * (d / 2 - 0.1), 0.0), 10, 1)
    # Requisiten auf der Marmorplatte
    if hero:
        # Kleiner Blumenstrauß weißer Winterrosen in Kristallvase
        vc = (-w * 0.24, -d * 0.08, high)
        lathe(out, [(0.042, 0.0), (0.062, 0.08), (0.052, 0.16), (0.06, 0.18)], vc, 12, 8)
        for k in range(6):
            a = k * 1.05
            r_r = 0.045 if k < 5 else 0.0
            ball(out, (vc[0] + r_r * math.cos(a), vc[1] + r_r * math.sin(a), high + 0.2 + 0.025 * (k == 5)), 0.032, 9, 8)
        # Gebundenes Lederbuch mit Goldprägung
        box(out, (w * 0.08, w * 0.34), (-d * 0.22, d * 0.12), (high, high + 0.032), 10)
        box(out, (w * 0.1, w * 0.32), (-d * 0.2, d * 0.1), (high + 0.032, high + 0.036), 5)
        # Zwei niedrige Teelichter im Glas
        for tx, ty in ((-w * 0.04, d * 0.16), (w * 0.18, -d * 0.3)):
            lathe(out, [(0.032, 0.0), (0.036, 0.065)], (tx, ty, high), 10, 8)
            ball(out, (tx, ty, high + 0.065), (0.011, 0.011, 0.024), 6, 8)
    else:
        # Fenster-Salontisch: Kristallvase mit Rosen, zwei Sektgläser, offene Mappe
        vc = (0.0, 0.04, high)
        lathe(out, [(0.05, 0.0), (0.075, 0.09), (0.06, 0.19), (0.07, 0.21)], vc, 12, 8)
        for k in range(7):
            a = k * 0.9
            r_r = 0.055 if k < 6 else 0.0
            ball(out, (vc[0] + r_r * math.cos(a), vc[1] + r_r * math.sin(a), high + 0.23 + 0.03 * (k == 6)), 0.035, 9, 8)
        for gx, gy in ((-0.28, -0.1), (-0.18, 0.12)):
            lathe(out, [(0.03, 0.0), (0.004, 0.01), (0.004, 0.1), (0.028, 0.14), (0.026, 0.22), (0.0, 0.22)], (gx, gy, high), 10, 3)
        box(out, (0.16, 0.44), (-0.18, 0.14), (high, high + 0.028), 10)
    return out.build("Salontisch", [MARBLE, WOOD, SILVER, SEKT, WAX, GOLD, FLAME, BOTTLE, CRYSTAL, ROSE_WHITE, BOOK_RED], (1, 2, 3, 4, 5, 6, 7, 8, 9))


def side_table():
    """Runder Mahagoni-Beistelltisch mit Silber-Sektkühler, gekühlter Champagnerflasche, zwei Sektflöten und Kerze."""
    out = Mesh()
    lathe(out, [(0.23, 0.0), (0.19, 0.035), (0.052, 0.07), (0.036, 0.36), (0.055, 0.42), (0.034, 0.56), (0.31, 0.585), (0.31, 0.625), (0.0, 0.625)], (0, 0, 0), 20, 0)
    # Silberner Sektkühler mit Griffen
    lathe(out, [(0.088, 0.625), (0.125, 0.85), (0.132, 0.865), (0.115, 0.865), (0.0, 0.81)], (-0.075, 0.05, 0), 16, 1)
    for sx in (-1, 1):
        ball(out, (-0.075 + sx * 0.132, 0.05, 0.79), 0.018, 1, 8)
    # Champagnerflasche mit Goldkapsel
    lathe(out, [(0.044, 0.72), (0.044, 0.94), (0.017, 1.04), (0.019, 1.11), (0.0, 1.11)], (-0.075, 0.05, 0), 12, 2)
    lathe(out, [(0.021, 1.03), (0.021, 1.11), (0.0, 1.116)], (-0.075, 0.05, 0), 12, 5)
    # Zwei schlanke Kristall-Sektflöten
    for x, y in ((0.125, -0.095), (0.195, 0.06)):
        lathe(out, [(0.032, 0.625), (0.004, 0.635), (0.004, 0.73), (0.026, 0.77), (0.024, 0.86), (0.0, 0.86)], (x, y, 0), 12, 3)
    # Kerze auf kleinem Messingteller
    lathe(out, [(0.046, 0.625), (0.042, 0.64)], (0.02, -0.185, 0), 10, 5)
    tube(out, [(0.02, -0.185, 0.64), (0.02, -0.185, 0.74)], [0.026, 0.026], 10, 4)
    ball(out, (0.02, -0.185, 0.774), (0.011, 0.011, 0.028), 6, 8)
    return out.build("Beistelltisch", [WOOD, SILVER, BOTTLE, SEKT, WAX, GOLD, FLAME], (0, 1, 2, 3, 4, 5, 6))


def floor_lamp():
    """Hohe schlanke Messing-Stehlampe mit cremefarbenem Falten-Lampenschirm (wie im Kronberger Kaminzimmer)."""
    out = Mesh()
    lathe(out, [(0.18, 0.0), (0.16, 0.035), (0.042, 0.08), (0.02, 0.95), (0.042, 1.02), (0.02, 1.08), (0.018, 1.54)], (0, 0, 0), 14, 0)
    lathe(out, [(0.29, 1.4), (0.16, 1.8)], (0, 0, 0), 22, 1)
    return out.build("Stehlampe", [BRASS, SHADE], (0, 1))


def chandelier(scale=1.0):
    """Prächtiger zweistöckiger Kristall- und Messingkronleuchter mit 18 Kerzen, Kristallketten und Prismen."""
    out, s = Mesh(), scale
    # Zentraler gedrechselter Messing-Baluster + facettierte Kristallkugel unten
    ball(out, (0, 0, -0.11 * s), 0.065 * s, 3, 12)
    lathe(out, [(0.0, -0.06 * s), (0.075 * s, 0.0), (0.13 * s, 0.1 * s), (0.055 * s, 0.24 * s), (0.14 * s, 0.42 * s),
                (0.05 * s, 0.62 * s), (0.09 * s, 0.8 * s), (0.032 * s, 1.0 * s)], (0, 0, 0), 14, 0)
    tube(out, [(0, 0, 1.0 * s), (0, 0, 2.3 * s)], [0.015 * s, 0.015 * s], 6, 0)
    # Zwei Etagen S-geschwungener Kerzenarme (12 unten, 6 oben)
    arm_tips_lo = []
    for tier, (count, rad, z0, lift) in enumerate(((12, 0.78 * s, 0.16 * s, 0.08 * s), (6, 0.46 * s, 0.56 * s, 0.08 * s))):
        for k in range(count):
            a = k * 2 * math.pi / count + tier * 0.52
            c, sn = math.cos(a), math.sin(a)
            p_end = (rad * c, rad * sn, z0)
            if tier == 0:
                arm_tips_lo.append(p_end)
            tube(out, [(0.08 * s * c, 0.08 * s * sn, z0 + lift), (0.48 * rad * c, 0.48 * rad * sn, z0 - 0.14 * s), p_end], [0.013 * s] * 3, 6, 0, steps=4)
            lathe(out, [(0.018 * s, 0.0), (0.055 * s, 0.035 * s)], p_end, 10, 3)  # Kristall-Tropfschale
            tube(out, [(p_end[0], p_end[1], z0 + 0.035 * s), (p_end[0], p_end[1], z0 + 0.17 * s)], [0.012 * s, 0.011 * s], 6, 1)
            ball(out, (p_end[0], p_end[1], z0 + 0.205 * s), (0.015 * s, 0.015 * s, 0.036 * s), 2, 8)
            ball(out, (p_end[0], p_end[1], z0 - 0.05 * s), (0.018 * s, 0.018 * s, 0.034 * s), 3, 6)  # Kristallprisma
    # Geschwungene Kristall-Perlenketten zwischen Krone und äußeren Armen + Kranz
    for i, tip in enumerate(arm_tips_lo):
        nxt = arm_tips_lo[(i + 1) % len(arm_tips_lo)]
        for t in np.linspace(0.15, 0.85, 5):
            px = tip[0] * (1 - t) + nxt[0] * t
            py = tip[1] * (1 - t) + nxt[1] * t
            pz = tip[2] - 0.09 * s * math.sin(t * math.pi)
            ball(out, (px, py, pz), 0.014 * s, 3, 6)
        if i % 2 == 0:
            for t in np.linspace(0.12, 0.88, 6):
                px, py = tip[0] * t, tip[1] * t
                pz = 0.82 * s * (1 - t) + tip[2] * t - 0.1 * s * math.sin(t * math.pi)
                ball(out, (px, py, pz), 0.013 * s, 3, 6)
    return out.build("Kronleuchter", [BRASS, WAX, FLAME, CRYSTAL], (0, 1, 2, 3))


sofa_hero = chesterfield(2.35, with_pillows=True)
sofa_win = chesterfield(2.65, with_pillows=True)
chair_red = armchair(DAMASK_RED, "Sessel Rot")
chair_teal = armchair(VELVET_TEAL, "Sessel Petrol")
lamp_mesh = floor_lamp()
chandelier_big = chandelier(1.0)
chandelier_sm = chandelier(0.62)

# Hauptsofa vor dem West-Kamin (Blick nach -x), Fenster-Sofa vor dem Bogenfenster (Blick nach +y)
place(sofa_hero, (SOFA[0], SOFA[1], F), (0, 0, SOFA_FACE))
place(sofa_win, (WIN_X + 0.15, HY0 + 1.05, F), (0, 0, math.pi))
place(coffee_table(1.25, 0.62, hero=True), (HX0 + 2.02, FIRE_Y, F), (0, 0, SOFA_FACE))
place(coffee_table(1.35, 0.68, hero=False), (WIN_X + 0.15, 2.65, F))
# Runder Beistelltisch mit Sektkühler rechts neben dem Hauptsofa (nördlich = -lx)
st_xy = on_sofa(-1.58, 0.04)
place(side_table(), (st_xy[0], st_xy[1], F), (0, 0, SOFA_FACE))

# Salonsessel rund um Kamin und Fenster-Sitzgruppe
for mesh_c, x, y, turn in (
    (chair_red, HX0 + 2.25, FIRE_Y - 1.95, -0.55),  # links vom Kamin (Richtung Fenster)
    (chair_red, HX0 + 2.35, FIRE_Y + 2.05, -2.55),  # rechts vom Kamin (Richtung Korridor)
    (chair_teal, WIN_X + 2.05, 2.95, 2.35),
    (chair_teal, WIN_X - 1.85, 2.55, -2.2),
    (chair_red, 2.45, 7.6, 2.45),
):
    place(mesh_c, (x, y, F), (0, 0, turn))

# Stehlampen (eine links vom Kamin neben dem großen Porträt wie im Original!)
for x, y, e_l in ((HX0 + 0.72, 1.88, 28), (HX1 - 0.55, HY1 - 0.75, 24), (HX1 - 0.52, HY0 + 0.65, 26)):
    place(lamp_mesh, (x, y, F))
    room_lights.append((glow((x, y, F + 1.56), e_l, (1.0, 0.64, 0.32), 0.3, 6.5), e_l))

# Prächtige Kristall-Kronleuchter: Hauptleuchter zentral über der Halle, kleiner Leuchter in Vorhalle & Korridor
place(chandelier_big, (-0.35, 5.2, H_TOP - 2.3))
room_lights.append((glow((-0.35, 5.2, H_TOP - 2.48), 165, (1.0, 0.68, 0.36), 0.55, 14.0, shadow=True), 165))
place(chandelier_sm, (DOOR_X, 3.4, V_TOP - 1.42))
room_lights.append((glow((DOOR_X, 3.4, V_TOP - 1.55), 55, (1.0, 0.66, 0.34), 0.35, 8.0), 55))
place(chandelier_sm, (HX0 - 1.4, 9.9, F + 4.25 - 1.4))

# Warmes indirektes Kronleuchter-Streiflicht über dem Sofa, damit Rücken, Stola und Nacken des Paars golden-warm wirken
room_lights.append((glow((SOFA[0] + 1.15, FIRE_Y, F + 2.35), 16, (1.0, 0.72, 0.42), 1.1, 6.0, shadow=False), 16))

# Feuer im West-Kamin: 18 züngelnde Flammenzungen, weicher Feuerschein und warmes flackerndes Kaminlicht
flame_mesh = Mesh()
lathe(flame_mesh, [(0.0, 0.0), (0.16, 0.05), (0.21, 0.2), (0.16, 0.45), (0.07, 0.74), (0.0, 1.0)], (0, 0, 0), 10, 0)
flame_mesh = flame_mesh.build("Flamme", [FIRE], (0,))
flames = []
for i in range(18):
    fy = FIRE_Y + np.linspace(-0.64, 0.64, 18)[i] + rng.uniform(-0.025, 0.025)
    size = (0.48 + 0.52 * math.cos((fy - FIRE_Y) * 2.0) ** 2) * rng.uniform(0.72, 1.08)
    ob = place(flame_mesh, (HX0 + rng.uniform(0.18, 0.44), fy, F + rng.uniform(0.16, 0.28)))
    ob.visible_shadow = False
    flames.append((ob, size, rng.uniform(0, 6.28), int(rng.integers(5, 12)), int(rng.integers(13, 23))))
haze = Mesh()
lathe(haze, [(0.0, 0.0), (0.16, 0.05), (0.21, 0.2), (0.16, 0.45), (0.07, 0.74), (0.0, 1.0)], (0, 0, 0), 16, 0)
haze_ob = place(haze.build("Feuerschein", [FIRE_GLOW], (0,)), (HX0 + 0.3, FIRE_Y, F + 0.12), scale=(0.98, 3.55, 0.88))
haze_ob.visible_shadow = False
FIRE_AT = np.array([HX0 + 1.02, FIRE_Y, F + 0.65])
fire_light = glow(FIRE_AT, 0, (1.0, 0.42, 0.12), 0.32, 15.0, shadow=True)
fire_fill = glow(FIRE_AT + (0.85, 0.0, 0.62), 0, (1.0, 0.46, 0.15), 0.85, 9.5)
FIRE_POWER = 550


def animate_fire(f, phase):
    """Das Feuer züngelt mit ganzen Vielfachen der Schleife, so geht sie von selbst nahtlos auf."""
    for ob, size, shift, slow, fast in flames:
        lick = 0.5 + 0.28 * math.sin(slow * phase + shift) + 0.22 * math.sin(fast * phase + 2.3 * shift)
        ob.scale = (size * 0.42, size * (0.5 + 0.1 * math.sin(fast * phase + shift)), size * (0.62 + 0.88 * lick))
        ob.rotation_euler = (0.16 * math.sin(slow * phase + 1.7 * shift), 0.0, 0.0)
        key(ob, "scale", f), key(ob, "rotation_euler", f)
    haze_ob.scale = (0.95, 3.4, 0.82 + 0.08 * math.sin(6 * phase) + 0.05 * math.sin(17 * phase + 1))
    key(haze_ob, "scale", f)
    flicker = 1 + 0.1 * math.sin(7 * phase) + 0.07 * math.sin(13 * phase + 1) + 0.05 * math.sin(22 * phase + 2)
    fire_light.data.energy, fire_fill.data.energy = FIRE_POWER * flicker, 0.26 * FIRE_POWER * (2 - flicker)
    fire_light.location = tuple(FIRE_AT + (0, 0.05 * math.sin(9 * phase), 0.03 * math.sin(11 * phase + 1)))
    key(fire_light.data, "energy", f), key(fire_fill.data, "energy", f), key(fire_light, "location", f)


# ---------------------------------------------------------------- Kamera: weiter langsamer Flug um das Schloss, Portal,
# Blick durch das Bogenfenster, dann um 90° nach rechts zum West-Kamin und dem Paar auf dem Sofa.
# Querformat (16:9): Paar und Kamin stehen links-mittig (x ~ 26–44 %), ganz links leuchtet noch der Rand des
# Bogenfensters, rechts ruht der abgedunkelte Korridor- und Gemäldeteil für den Grußtext.
# Hochformat (3:4 / 9:16-Handy): Paar und Kamin sitzen mittig in der unteren Bildhälfte, die dunkle Freskohaube und
# Kassettendecke bilden oben eine ruhige, kontrastreiche Fläche für den Gruß.
CAM_END = ((1.22, FIRE_Y + 0.02, 2.24), (HX0, FIRE_Y, 2.72), 24.5) if tall else ((2.18, 5.95, 2.18), (HX0, 6.55, 2.12), 23.0)
BLICK = os.environ.get("SCHLOSS_BLICK")
END, AIM_END, LENS = Vector(CAM_END[0]), Vector(CAM_END[1]), CAM_END[2]
POS_KEYS = [
    (0, (-74.0, -48.0, 37.5)),      # weiter, majestätischer Start hoch über dem verschneiten Park (100% freie Sicht aufs Schloss!)
    (42, (-54.0, -72.0, 30.5)),     # ruhiger, langsamer Bogen um Turm, Fachwerkflügel und Hof
    (84, (-18.0, -72.0, 18.5)),     # weiter ruhiger Schwenk auf die beleuchtete Hauptfassade
    (116, (4.2, -38.0, 6.8)),       # sanftes Absinken über den Brunnenhof, die Portaltüren schwingen auf
    (138, (6.8, -13.0, 2.75)),      # geradeaus auf das geöffnete Portal zu
    (ENTER, (6.8, -0.3, 2.35)),     # durch das Portal in die Vorhalle
    (166, (6.55, 2.95, 2.30)),      # sanfter Bogen durch die Vorhalle
    (176, (3.85, 4.15, 2.26)),      # durch den Sandsteinbogen in die Kaminhalle
    (188, (1.15, 5.28, 2.24)),      # klare Ausrichtung auf das große Bogenfenster
    (206, (0.45, 5.45, 2.22)),      # ruhiger Blick geradeaus durch das Fenster auf das Feuerwerk
    (224, (0.35, 5.38, 2.22)),      # Ende des Fensterblicks -> Beginn der 90°-Drehung nach rechts!
    (256, (1.18 if tall else 1.48, 5.15 if tall else 5.65, 2.24)),
    (ARRIVE, tuple(END)),
]
AIM_KEYS = [
    (0, (-5.0, 2.0, 12.5)),
    (46, (-2.5, 1.0, 10.5)),
    (88, (2.5, 0.0, 7.0)),
    (120, (DOOR_X, 0.0, 3.4)),
    (ENTER, (6.7, 5.4, 2.45)),
    (168, (2.3, 4.1, 2.55)),
    (184, (WIN_X + 0.15, HY0, 3.15)),   # geradeaus durch das Bogenfenster (Süden ~180°)
    (224, (WIN_X - 0.15, HY0, 3.22)),   # Fensterblick bis 7,47 s halten
    (255, (HX0 + 1.2, 2.1, 2.45)),      # weicher 90°-Schwenk nach rechts über die West-Ecke
    (ARRIVE, tuple(AIM_END)),           # Blick nach Westen (~270°) auf Kamin & Paar
]
LENS_KEYS = [(0, 28.0), (80, 28.0), (124, 34.0), (ENTER, 28.0), (182, 22.0), (224, 22.0), (ARRIVE, LENS)]
PATH = np.array([spline(POS_KEYS, f) for f in range(ENTER + 1)])


def view(f):
    """Ort, Blickziel und Brennweite der Kamera im Bild f."""
    f = min(f, ARRIVE)
    lens = float(np.interp(f, [k[0] for k in LENS_KEYS], [k[1] for k in LENS_KEYS]))
    return Vector(spline(POS_KEYS, f)), Vector(spline(AIM_KEYS, f)), lens * (0.88 + 0.12 * sm(ENTER - 20, ENTER + 20, f) if tall else 1.0)


# ---------------------------------------------------------------- Gelände und Park
FIRE_AZ, FIRE_FAR = 171.0, 230.0  # Richtung (Grad, 180 = Süden) und Entfernung des Feuerwerks vom Bogenfenster aus
VIEW = np.array([WIN_X, HY0, F + 2.0])


def ground(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    lumps = (0.9 * np.sin(x * 0.031 + 1.9 * np.sin(0.017 * y)) * np.sin(y * 0.027 + 1 + 1.7 * np.sin(0.021 * x))
             + 0.12 * np.sin(x * 0.4 + 2.1 * np.sin(0.13 * y)) * np.sin(y * 0.35 + 1.6 * np.sin(0.17 * x)))
    fall = -0.03 * np.maximum(-y - 45, 0) ** 1.12  # die Wiese vor dem Schloss fällt nach Süden ab
    hills = 60 * smooth(280, 900, np.hypot(x, y)) ** 1.4 * (0.65 + 0.35 * np.sin(np.arctan2(y, x) * 3 + 1))
    return (lumps + fall) * smooth(46, 100, np.hypot(x + 6, y + 6)) + hills


def build_ground():
    g = np.concatenate([np.linspace(-950, -170, 26), np.arange(-160, 160.01, 2.5), np.linspace(170, 950, 26)])
    X, Y = np.meshgrid(g, g)
    terrain = Mesh()
    idx = np.arange(X.size).reshape(X.shape)
    terrain.add(np.stack([X, Y, ground(X, Y)], -1), np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4))
    place(terrain.build("Boden", [SNOW], (0,)))


build_ground()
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


def clear(x, y, r, high):
    """Darf hier ein Baum mit dem Kronenradius r und der Höhe high stehen?"""
    for x0, x1, y0, y1 in ((-11, 23.5, -6, 15), (-18, -8, -5, 5), (-28.5, -15, 1, 14.5), (-37, -25, -19, 14.5), (-29, 12, -8, 2), (-62, 30, -72, 2)):
        if x0 - r < x < x1 + r and y0 - r < y < y1 + r:  # Gebäude, Hof und die Wiese davor
            return False
    dx, dy = x - VIEW[0], y - VIEW[1]
    dist = math.hypot(dx, dy)
    if dist < 330 and abs((math.degrees(math.atan2(dx, dy)) % 360) - FIRE_AZ) < 35 + math.degrees(math.atan2(r, dist)):
        return False  # freie Sicht aus dem Bogenfenster auf das Feuerwerk
    gap = np.hypot(PATH[:, 0] - x, PATH[:, 1] - y)
    close = gap < r + 13
    return not (close.any() and PATH[close, 2].min() < high + 13)  # die Kamera fliegt hoch über die Kronen, nicht hindurch


if ONLY not in ("halle", "figuren"):
    park_trees = [bare_tree(700 + i * 13, 10.0, (rng.uniform(-0.8, 0.8), rng.uniform(-0.6, 0.6))).build(f"Parkbaum {i}", [BARK, FROST], (0, 1)) for i in range(2 if DRAFT else 5)]
    far_firs = [fir(10, 15, 9, 7, 0, 0.75, seed=i).build(f"Tanne fern {i}", [NEEDLE, SNOW, BARK], (1, 2)) for i in range(4)]
    near_firs = [fir(10, 24, 11, 13, 9, 0.8, seed=20 + i).build(f"Tanne nah {i}", [NEEDLE, SNOW, BARK], (1, 2)) for i in range(4)]
    cells, counts = {}, [0, 0, 0]
    for n in range(5000 if DRAFT else 34000):
        near = n < (1100 if DRAFT else 3600)
        x, y = rng.uniform(-170, 170, 2) if near else rng.uniform(-760, 760, 2)
        dist = math.hypot(x, y)
        if not near and (dist < 150 or noise.noise(Vector((x * 0.011, y * 0.011, 3.0))) < -0.12):
            continue  # in der Ferne steht der Wald in Stücken, dazwischen liegen Wiesen
        kind = 0 if near and rng.random() < 0.45 else 1 if dist < 230 else 2
        size = rng.uniform(1.4, 2.25) if kind == 0 else rng.uniform(0.9, 2.3) * (1.0 if rng.random() > 0.25 else 0.55)
        r_, gap = (4.5 * size, 9.0) if kind == 0 else (3.2 * size, 3.2 + 1.3 * size)
        if not clear(x, y, r_, 12.5 * size):
            continue
        c = (int(x // 12), int(y // 12))
        if any(math.hypot(x - a, y - b) < gap for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b in cells.get((c[0] + i, c[1] + j), [])):
            continue
        cells.setdefault(c, []).append((x, y))
        counts[kind] += 1
        mesh = random.choice((park_trees, near_firs, far_firs)[kind])
        place(mesh, (x, y, float(ground(x, y)) - 0.25), (rng.normal(0, 0.025), rng.normal(0, 0.025), rng.uniform(0, 6.28)), (size * 0.92, size * 0.92, size * rng.uniform(0.95, 1.2)))
    print("Parkbäume, Tannen nah, Tannen fern:", counts)


# ---------------------------------------------------------------- Hof: Brunnen, Laternen, Fußspuren zum Portal
ICE = plain("Eis", (0.5, 0.62, 0.78), 0.12)
FOUNTAIN = (-8.0, -25.0)


def fountain(x, y):
    out = Mesh()
    lathe(out, [(3.4, -0.5), (3.4, 0.5), (3.25, 0.62), (3.0, 0.62), (2.95, 0.34), (0.0, 0.34)], (x, y, 0), 28, 0)
    lathe(out, [(0.55, 0.3), (0.42, 0.9), (0.24, 1.2), (0.24, 1.85), (0.34, 2.0), (1.2, 2.3), (1.25, 2.38), (1.1, 2.38), (0.2, 2.2), (0.16, 2.9), (0.6, 3.2), (0.64, 3.27), (0.5, 3.27), (0.08, 3.2),
                (0.07, 3.6)], (x, y, 0), 20, 0)
    ball(out, (x, y, 3.68), 0.13, 0, 10)
    for radius, z, wide in ((3.2, 0.64, 0.2), (1.18, 2.4, 0.14), (0.57, 3.29, 0.1)):
        ring = [(x + radius * math.cos(a), y + radius * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 33)]
        tube(out, ring, [wide] * 33, 6, 2)
    ball(out, (x, y, 0.36), (2.9, 2.9, 0.06), 1, 20)
    return out.build("Brunnen", [SAND, ICE, SNOW], (1, 2))


def lantern_post():
    out = Mesh()
    tube(out, [(0, 0, -0.4), (0, 0, 0.5), (0, 0, 2.7)], [0.085, 0.05, 0.04], 8, 0)
    ball(out, (0, 0, 0.55), (0.1, 0.1, 0.06), 0, 8)
    lathe(out, [(0.05, 2.7), (0.2, 2.82), (0.2, 2.86)], (0, 0, 0), 8, 0)
    ball(out, (0, 0, 3.08), 0.22, 1, 12)
    lathe(out, [(0.24, 3.26), (0.1, 3.4), (0.0, 3.52)], (0, 0, 0), 8, 0)
    ball(out, (0, 0, 3.36), (0.2, 0.2, 0.06), 2, 8)
    return out.build("Laterne", [IRON, GLOBE, SNOW], (1, 2))


post_lights = []
if ONLY not in ("halle", "figuren"):
    place(fountain(*FOUNTAIN))
    post_mesh = lantern_post()
    for x, y in ((3.6, -7.2), (10.0, -7.2), (-20.5, -6.0), (-20.5, -20.0), (-20.5, -34.0), (20.5, -10.0), (20.5, -24.0), (20.5, -38.0), (-6.0, -46.0), (8.0, -47.0), (-2.5, -19.0), (-13.5, -30.0)):
        place(post_mesh, (x, y, float(ground(x, y)) - 0.05))
        light = glow((x, y, float(ground(x, y)) + 3.05), 210, (1.0, 0.62, 0.28), 0.25, 22, shadow=abs(x) < 15 and not DRAFT)
        post_lights.append((light, 210))
    PRINT = plain("Fußspur", (0.3, 0.4, 0.62), 0.9)
    steps_mesh = Mesh()
    for track, (a, b) in enumerate((((-1.5, -52.0), (6.3, -6.2)), ((-0.7, -52.6), (7.1, -6.2)))):  # zwei Menschen sind nebeneinander zum Portal gegangen
        a, b = np.array(a), np.array(b)
        count = int(np.linalg.norm(b - a) / 0.68)
        way = (b - a) / np.linalg.norm(b - a)
        side = np.array([-way[1], way[0]])
        for i in range(count):
            s = i / (count - 1)
            p = a + (b - a) * s + side * (1.6 * math.sin(s * math.pi) * math.sin(s * 4.0 + 0.4) + (0.16 if (i + track) % 2 else -0.16)) + way * rng.uniform(-0.05, 0.05)
            turn = math.atan2(way[1], way[0]) + rng.uniform(-0.12, 0.12)
            c, s_ = math.cos(turn), math.sin(turn)
            one = Mesh()
            ball(one, (0, 0, 0), (0.16, 0.08, 0.03), 0, 8)
            v = one.v[0]
            steps_mesh.add(np.stack([v[:, 0] * c - v[:, 1] * s_ + p[0], v[:, 0] * s_ + v[:, 1] * c + p[1], v[:, 2] + float(ground(p[0], p[1])) + 0.012], -1), one.f, 0)
    place(steps_mesh.build("Fußspuren", [PRINT], (0,))).visible_shadow = False

# ---------------------------------------------------------------- Feuerwerk
# Das große Feuerwerk steht im Süden über der Wiese, dort, wohin das Bogenfenster der Halle schaut. Orte als Blickwinkel
# vom Fenster aus: Richtung in Grad (180 = Süden, kleiner = weiter nach Osten), Höhe und Halbmesser in Grad. Beim Blick auf
# das Fenster sieht man 153 bis 201 Grad und gut 25 Grad hoch. Im Schlussbild des Querformats steht vom Fenster nur der linke
# Rand im Bild, dahinter liegen 143 bis 156 Grad unter 20 Grad Höhe: Dort stehen die meisten Bomben der Schleife.
# Jede zündet bei SHOW + Takt und danach alle LOOP Bilder wieder, die goldene fällt auf THEME.
def burst(az, el, size):
    """Mitte, Halbmesser in Metern und Startplatz der Rakete."""
    c = VIEW + np.array(toward(az, el, FIRE_FAR))
    pad = (c[0] + rng.uniform(-6, 6), c[1] + rng.uniform(-6, 6))
    return c, FIRE_FAR * math.tan(math.radians(size)), (*pad, float(ground(*pad)))


GOLD_FIRE, PALE = (1.0, 0.66, 0.24), (0.6, 0.58, 0.56)
BIG = (182.0, 14.5, 6.4)
# Takt, Art, Farbe, Richtung, Höhe, Halbmesser (Hauptbomben im Süden genau vor dem Bogenfenster + seitliches Funkeln)
BOMBS = [
    (78, "chrysantheme", GOLD_FIRE, *BIG), (78, "weide", "gold", BIG[0], BIG[1], BIG[2] * 0.82), (78, "paeonie", PALE, BIG[0], BIG[1], BIG[2] * 0.38),
    (78, "weide", GOLD_FIRE, 204.0, 11.5, 4.4),  # goldener Funkenschauer links im Bogenfenster beim Schlussbild
    (3, "paeonie", "rot", 172.0, 11.0, 4.2), (18, "ring", "tuerkis", 190.0, 17.5, 4.4), (33, "chrysantheme", "silber", 205.5, 13.5, 3.8),
    (48, "paeonie", "gruen", 168.0, 15.0, 4.0), (63, "palme", "orange", 184.0, 12.5, 4.6), (93, "knistern", "silber", 202.0, 10.0, 3.6), (108, "paeonie", "rosa", 176.0, 11.5, 4.0),
]
# Fünf farbige Bomben genau während des ruhigen Blicks durch das Bogenfenster (synchron zu schlosshotel.mjs!)
FIRST = [
    (186, "paeonie", "gold", 179.0, 14.0, 6.4), (195, "chrysantheme", "rosa", 191.5, 18.0, 6.2),
    (204, "paeonie", "gruen", 169.0, 12.0, 5.4), (212, "ring", "violett", 185.0, 20.0, 5.6),
    (220, "chrysantheme", "silber", 175.0, 16.0, 6.6),
]
# Ferne Bomben der Nachbarn über dem Park während des langsamen Umflugs (synchron zu schlosshotel.mjs!)
FAR_FIRE = [
    (16, "paeonie", "rot", (230.0, 150.0, 62.0), 17.0), (40, "chrysantheme", "gold", (150.0, 260.0, 68.0), 18.0),
    (66, "paeonie", "gruen", (20.0, 310.0, 72.0), 18.0), (92, "chrysantheme", "silber", (-120.0, 290.0, 76.0), 19.0),
]
fw, far_fw = Feuerwerk(seed=23, thick=FIRE_FAR / 1000), Feuerwerk(seed=5, thick=0.42, name="Fernes Feuerwerk")
rockets = set()
for bombs, period in ((BOMBS, LOOP), (FIRST, 0)):
    for beat, kind, color, az, el, size in bombs:
        center, radius, pad = burst(az, el, size)
        fresh = (beat, az, el) not in rockets  # Lagen derselben Bombe teilen sich eine Rakete
        rockets.add((beat, az, el))
        fw.shell(kind, color, center, radius, FILM + beat if period else beat, period, launch=pad if fresh else None, rise=36, light=1.0 if period else 0.6)
for at, kind, color, (x, y, z), radius in FAR_FIRE:
    far_fw.shell(kind, color, (x, y, z), radius, at, launch=(x + 4.0, y - 3.0, float(ground(x + 4.0, y - 3.0))), rise=32, light=0.15)
fw.build(), far_fw.build()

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
night = k.ramp(k.xyz(k.new("ShaderNodeTexCoord").outputs["Generated"])[2], [(0.0, (0.05, 0.08, 0.24)), (1.0, (0.002, 0.005, 0.03)), (0.1, (0.022, 0.042, 0.16)), (0.34, (0.007, 0.016, 0.07))])
rays = k.new("ShaderNodeLightPath")
k.put(world.node_tree.nodes["Background"].inputs[0], k.mix(rays.outputs["Is Camera Ray"], (0.1, 0.17, 0.4), night))
k.put(world.node_tree.nodes["Background"].inputs[1], k.blend(rays.outputs["Is Camera Ray"], 0.5, 1.0))

moon = sun("Mondlicht", -toward(158, 27), (0.6, 0.74, 1.0), 1.5, 0.03)
moon.volume_factor = 0.25
sky_fill = sun("Himmelslicht", (0.2, 0.5, -1), (0.4, 0.56, 1.0), 0.28, 0.8)  # mit Schatten, sonst schiene es durch das Dach in die Halle
# Das Schloss wird von unten angestrahlt. Die Strahler stehen so, dass keiner durch das Bogenfenster in die Halle leuchtet.
FLOOD = (1.0, 0.8, 0.56)
floods = [spot((TCX, -17.0, 0.3), (TCX, TY0, 16.0), 16000, FLOOD, 48, reach=80), spot((WIN_X, -9.0, 0.3), (WIN_X, 0.0, 14.0), 5200, FLOOD, 40, reach=50),
          spot((13.0, -12.0, 0.3), (12.0, 0.0, 10.0), 3600, FLOOD, 44, reach=45), spot((26.0, -12.0, 0.3), (17.75, 1.6, 9.0), 6000, FLOOD, 56, reach=55),
          spot((-17.0, -10.0, 0.3), (-27.0, -6.0, 5.0), 2600, FLOOD, 80, reach=40), spot((-34.0, -25.0, 0.4), (-31.0, -17.0, 7.0), 3200, FLOOD, 58, reach=45),
          spot((-46.0, -3.0, 0.8), (-35.0, -3.0, 6.0), 3200, FLOOD, 70, reach=55, soft=1.2), spot((-23.0, -18.0, 0.4), (TCX, TCY, 21.0), 12000, FLOOD, 44, reach=90),
          spot((-6.0, 36.0, 0.3), (-2.0, 13.0, 10.0), 9000, FLOOD, 62, reach=70), spot((34.0, 22.0, 0.3), (21.5, 8.0, 8.0), 5000, FLOOD, 60, reach=60),
          spot((FOUNTAIN[0] + 4.5, FOUNTAIN[1] - 2.0, 0.4), (FOUNTAIN[0], FOUNTAIN[1], 2.4), 420, (0.75, 0.86, 1.0), 70, reach=14)]
for light in floods:
    light.data.use_shadow = not DRAFT
# Das Licht des Feuerwerks fällt weich durch das Bogenfenster in die Halle (ohne harte Gitterstreifen auf Kamin und Sofa).
FIRE_LIGHT = 1.15
fire_rim = sun("Feuerwerkslicht", -toward(155, 22), (1, 1, 1), 0.0, 0.55)
fire_soft = sun("Feuerwerksschimmer", -toward(FIRE_AZ, 40), (1, 1, 1), 0.0, 0.8)
fire_rim.volume_factor = fire_soft.volume_factor = 0.12

# ---------------------------------------------------------------- Dunst im Park, in dem die Lichter Höfe bekommen. Im Haus ist die Luft klar.
fog = Mesh()
fog.add(np.array([(x, y, z) for x in (-760, 760) for y in (-760, 760) for z in (-30, 140)], float), CUBE)
FOG = bpy.data.materials.new("Dunst")
FOG.use_nodes = True
FOG.node_tree.nodes.clear()
k = Nodes(FOG.node_tree)
fog_out, vol = k.new("ShaderNodeOutputMaterial"), k.new("ShaderNodeVolumePrincipled")
k.put(fog_out.inputs["Volume"], vol.outputs[0])
vol.inputs["Color"].default_value = (0.75, 0.83, 1.0, 1)
vol.inputs["Anisotropy"].default_value = 0.4
p = k.xyz(k.new("ShaderNodeNewGeometry").outputs["Position"])
indoors = k.math("MULTIPLY", k.math("MULTIPLY", k.math("GREATER_THAN", p[0], MX0), k.math("LESS_THAN", p[0], MX1)),
                 k.math("MULTIPLY", k.math("MULTIPLY", k.math("GREATER_THAN", p[1], MY0), k.math("LESS_THAN", p[1], MY1)), k.math("LESS_THAN", p[2], M_EAVE)))
k.put(vol.inputs["Density"], k.math("MULTIPLY", k.remap(p[2], 70, -10, 0.0004, 0.0036), k.math("SUBTRACT", 1.0, indoors)))
if ONLY not in ("halle", "figuren"):
    place(fog.build("Dunst", [FOG])).display_type = "WIRE"

# ---------------------------------------------------------------- Ablauf
cam, cam_data = camera()
cam_data.clip_start, cam_data.clip_end = 0.08, 2600
wanted = {int(x) + d for x in opt.frames.split(",") for d in (-1, 0, 1)} if opt.frames else None
prev = None
for f in range(FILM + LOOP + 2):  # ein Bild über das Ende hinaus, damit die Bewegungsunschärfe im letzten Bild stimmt
    if wanted is not None and f not in wanted:
        continue
    phase = 2 * math.pi * (f - FILM) / LOOP

    pos, look_at, lens = view(f)
    if BLICK:
        _v = [float(x) for x in BLICK.split(",")]
        pos, look_at, lens = Vector(_v[:3]), Vector(_v[3:6]), _v[6]
    quat = (look_at - pos).to_track_quat("-Z", "Y")
    e = quat.to_euler("XYZ", prev) if prev else quat.to_euler()
    prev = e
    cam.location, cam.rotation_euler, cam_data.lens = pos, e, lens
    key(cam, "location", f), key(cam, "rotation_euler", f), key(cam_data, "lens", f)

    # Die Flügel des Portals schwingen nach innen auf
    swing = 1.5 * sm(*DOOR, f)
    for leaf, side in zip(doors, (1, -1)):
        leaf.rotation_euler = (0, 0, side * swing)
        key(leaf, "rotation_euler", f)

    animate_couple(f, phase)
    animate_fire(f, phase)

    # Feuerwerk und sein Licht
    rgb = fw.animate(f) + far_fw.animate(f)
    strength = float(rgb.max())
    for data, share in ((fire_rim, 1.0), (fire_soft, 0.3)):
        data.color = tuple(rgb / strength) if strength > 1e-4 else (1, 1, 1)
        data.energy = FIRE_LIGHT * strength * share
        key(data, "color", f), key(data, "energy", f)

    # Alle warmen Lichter flackern ein wenig
    for i, (light, energy) in enumerate(warm_lights + post_lights + room_lights):
        light.data.energy = energy * (1 + 0.05 * math.sin(phase * 2 + i) + 0.03 * math.sin(phase * 5 + i * 1.7))
        key(light.data, "energy", f)

render(exposure=0.6, fog_end=700)

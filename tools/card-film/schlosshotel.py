"""Baut und rendert den Kartenfilm "Schlosshotel": Silvesternacht in einem Schlosshotel im verschneiten Park.

Die Kamera fliegt über die Dächer und um den Turm, sinkt in den Hof, die Flügel des Portals gehen auf, und sie gleitet
durch die Vorhalle in die Kaminhalle. Dort fällt der Blick auf das große Bogenfenster, hinter dem das Feuerwerk
beginnt, und wandert dann am Sofa vorbei zum Kamin daneben: Zwei Menschen sitzen davor und nehmen sich in den Arm.

Das Schloss ist frei gebaut nach dem Vorbild eines Schlosshotels im Taunus: grauer Bruchstein mit hellem Sandstein,
Schieferdächer, ein Turm mit hölzerner Galerie und Zeltdach, Treppengiebel, ein Portal mit Säulen und Balustrade,
ein Fachwerkflügel. Maße, Grundriss, Park und Einrichtung sind erfunden und kein Aufmaß, das Paar auch.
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
BEAT = 15  # ein Schlag der Musik: eine halbe Sekunde
THEME = 288  # 9,6 s: Gruß und Thema, die beiden liegen sich im Arm, die goldene Bombe zündet
SHOW = FILM - LOOP  # 210: Beginn des großen Feuerwerks, sein Muster wiederholt sich alle LOOP Bilder
DOOR = (98, 134)  # die Flügel des Portals schwingen auf
ENTER = 150  # die Kamera ist in der Tür
GLANCE = (176, 226)  # Blick auf das Bogenfenster
EMBRACE = (232, 284)  # die beiden wenden sich einander zu und nehmen sich in den Arm
ARRIVE = 296  # die Kamera steht

# ---------------------------------------------------------------- Maße
F = 0.6  # Fußboden des Erdgeschosses über dem Hof
MX0, MX1, MY0, MY1 = -9.5, 14.0, 0.0, 13.0  # Hauptbau
M_EAVE, M_PITCH = 12.4, 54.0
M_MID = (MY0 + MY1) / 2
M_PEAK = M_EAVE + 0.15 + (MY1 - MY0) / 2 * math.tan(math.radians(M_PITCH))
THICK = 0.7  # Außenmauer
HX0, HX1, HY0, HY1, H_TOP = -6.6, 4.0, THICK, 10.6, F + 6.0  # Kaminhalle
WIN_X, WIN_HW, WIN_SILL, WIN_SPRING, WIN_RISE = 0.95, 2.6, F + 0.8, F + 3.6, 1.6  # Bogenfenster der Halle
DOOR_X, DOOR_HW, DOOR_H, DOOR_RISE = 6.8, 1.15, F + 3.0, 0.7  # Portal
VX0, VX1, VY1, V_TOP = 4.3, 9.3, 6.2, F + 4.3  # Vorhalle
ARCH_Y, ARCH_HW, ARCH_SPRING, ARCH_RISE = 3.9, 1.5, F + 2.6, 0.9  # Bogen von der Vorhalle in die Halle
PX0, PX1, PY = 4.3, 9.3, -3.8  # Vorbau des Portals
TX0, TX1, TY0, TY1 = -16.5, -9.5, -3.2, 3.8  # Turm
TCX, TCY, THW = (TX0 + TX1) / 2, (TY0 + TY1) / 2, (TX1 - TX0) / 2
T_GALLERY, T_EAVE, T_TOP = 21.0, 24.4, 36.5  # Boden der Galerie, Traufe und Spitze des Zeltdachs
FIRE_X = -4.3  # Mitte des Kamins an der Südwand der Halle, links neben dem Bogenfenster
SEAT = 0.45  # Sitzhöhe der Sofas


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


# ---------------------------------------------------------------- Das Paar am Kamin (zuerst, felt() rechnet sonst die ganze Szene durch)
SKIN, BLUSH, NOSE = (0.78, 0.5, 0.38), (0.84, 0.36, 0.32), (0.8, 0.4, 0.31)
EMERALD, STOLE, COPPER = (0.012, 0.15, 0.1), (0.78, 0.55, 0.2), (0.42, 0.13, 0.025)
MIDNIGHT, SHIRT, DARK_HAIR = (0.03, 0.045, 0.15), (0.86, 0.83, 0.77), (0.05, 0.03, 0.02)
STOCKING, TROUSERS, PUMPS, SHOES = (0.05, 0.03, 0.035), (0.035, 0.035, 0.045), (0.3, 0.02, 0.04), (0.04, 0.022, 0.012)
BEAD = plain("Knopfauge", (0.008, 0.008, 0.01), 0.06)
GLINT = plain("Glanzlicht", (1.0, 1.0, 1.0), 1, 0, 2.5)
LIPS = plain("Mund", (0.42, 0.1, 0.1), 0.8)
NECK = 0.6  # Höhe des Halses über der Hüfte


def _along(a, b, radii, color, squash=(1, 1, 1)):
    """Filzteile in einer dichten Reihe von a nach b, die Dicke läuft durch radii."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    count = max(len(radii), int(np.linalg.norm(b - a) / (0.55 * float(np.mean(radii)))) + 2)
    ts = np.linspace(0, 1, count)
    thick = np.interp(ts, np.linspace(0, 1, len(radii)), radii)
    return [(tuple(a + (b - a) * t), tuple(r * np.asarray(squash, float)), color) for t, r in zip(ts, thick)]


def stack(profile, color, step=0.035):
    """Rumpf als dichter Stapel flacher Filzteile. profile: (Höhe, Radius quer, Radius längs) von unten nach oben."""
    p = np.asarray(profile, float)
    return [((0, 0, float(z)), (float(np.interp(z, p[:, 0], p[:, 1])), float(np.interp(z, p[:, 0], p[:, 2])), 0.06), color)
            for z in np.arange(p[0, 0], p[-1, 0] + 1e-6, step)]


def _part(name, blobs, voxel, loc, parent, rot=(0, 0, 0)):
    ob = felt(name, blobs, voxel, loc, rot)
    ob.parent = parent
    return ob


def _empty(name, loc, parent):
    ob = place(None, loc, parent=parent)
    ob.name = name
    return ob


def seated(name, female, size):
    """Sitzende Filzfigur in Abendgarderobe, Blick nach -y, der Ursprung liegt auf der Sitzfläche unter dem Becken.

    Gelenke drehen um ihre x-Achse: Ein negativer Wert hebt den Arm nach vorn. Liefert root, up (Oberkörper), head,
    eyes und arms (je shoulder, elbow). Die rechte Hand der Figur liegt bei -x.
    """
    cloth = EMERALD if female else MIDNIGHT
    root = _empty(name, (0, 0, 0), None)
    root.scale = (size,) * 3
    up = _empty(name + " Oberkörper", (0, 0, 0.1), root)
    fig = dict(root=root, up=up, size=size, arms=[], eyes=[])

    legs = []
    for sx in (-1, 1):
        legs += _along((sx * 0.09, 0.0, 0.1), (sx * 0.1, -0.4, 0.105), [0.09, 0.082, 0.07], cloth if female else TROUSERS)
        legs += _along((sx * 0.1, -0.43, 0.07), (sx * 0.09, -0.48, -0.33), [0.062, 0.055, 0.048], STOCKING if female else TROUSERS)
        legs.append(((sx * 0.09, -0.54, -0.4), (0.052, 0.11, 0.042), PUMPS if female else SHOES))
    if female:  # der Rock fällt über die Knie
        legs += [((0, -0.2, 0.1), (0.2, 0.25, 0.1), cloth), ((0, -0.44, -0.02), (0.19, 0.075, 0.15), cloth)]
    _part(name + " Beine", legs, 0.014, (0, 0, 0), root)

    if female:
        body = stack([(-0.08, 0.2, 0.17), (0.0, 0.19, 0.16), (0.18, 0.135, 0.11), (0.32, 0.155, 0.118), (0.42, 0.165, 0.115), (0.5, 0.15, 0.105), (0.555, 0.09, 0.08)], cloth)
        body += [((-0.16, 0, 0.5), (0.075, 0.08, 0.065), cloth), ((0.16, 0, 0.5), (0.075, 0.08, 0.065), cloth), ((0, 0, 0.59), (0.062, 0.062, 0.05), SKIN)]
        body += _along((-0.2, 0.05, 0.49), (0.2, 0.05, 0.49), [0.05, 0.062, 0.05], STOLE, (1, 0.9, 0.75))  # Stola über den Schultern
        shoulder_at, arm_r = (0.2, 0, 0.5), [0.062, 0.056, 0.05]
    else:
        body = stack([(-0.08, 0.2, 0.165), (0.06, 0.2, 0.15), (0.22, 0.195, 0.142), (0.4, 0.215, 0.148), (0.51, 0.2, 0.132), (0.585, 0.11, 0.1)], cloth)
        body += [((-0.19, 0, 0.53), (0.09, 0.09, 0.075), cloth), ((0.19, 0, 0.53), (0.09, 0.09, 0.075), cloth), ((0, 0, 0.6), (0.085, 0.085, 0.04), SHIRT)]
        shoulder_at, arm_r = (0.235, 0, 0.53), [0.074, 0.068, 0.062]
    fig["torso"] = _part(name + " Rumpf", body, 0.014, (0, 0, 0), up)

    for sx in (-1, 1):
        shoulder = _part(name + " Oberarm", _along((0, 0, 0), (0, 0, -0.24), arm_r, cloth), 0.012, (sx * shoulder_at[0], 0, shoulder_at[2]), up)
        fore = _along((0, 0, 0), (0, 0, -0.19), [arm_r[2], arm_r[2] - 0.004, arm_r[2] - 0.006], cloth)
        fore += [((0, 0, -0.2), (arm_r[2] - 0.004, arm_r[2] - 0.004, 0.025), cloth if female else SHIRT), ((0, 0, -0.262), (0.046, 0.04, 0.058), SKIN), ((0, -0.036, -0.245), (0.018, 0.028, 0.02), SKIN)]
        elbow = _part(name + " Unterarm", fore, 0.01, (0, 0, -0.24), shoulder)
        fig["arms"].append(dict(shoulder=shoulder, elbow=elbow))

    # Kopf: Gesicht nach -y, Haare
    face = [((0, 0, 0.13), (0.15, 0.155, 0.155), SKIN), ((0, -0.152, 0.105), (0.024, 0.024, 0.022), NOSE),
            ((-0.085, -0.112, 0.085), (0.042, 0.032, 0.036), BLUSH), ((0.085, -0.112, 0.085), (0.042, 0.032, 0.036), BLUSH)]
    if female:  # hochgestecktes Haar mit einem Knoten im Nacken
        face += [((0, 0.035, 0.165), (0.16, 0.156, 0.15), COPPER), ((-0.138, 0.03, 0.07), (0.045, 0.08, 0.11), COPPER), ((0.138, 0.03, 0.07), (0.045, 0.08, 0.11), COPPER),
                 ((0, 0.1, 0.05), (0.115, 0.07, 0.1), COPPER), ((0, 0.175, 0.13), (0.085, 0.075, 0.085), COPPER), ((0.03, 0.2, 0.19), (0.018, 0.018, 0.018), STOLE)]
    else:
        face[1] = ((0, -0.155, 0.1), (0.028, 0.028, 0.026), NOSE)
        face += [((0, 0.03, 0.175), (0.158, 0.152, 0.142), DARK_HAIR), ((0, 0.1, 0.07), (0.128, 0.075, 0.105), DARK_HAIR), ((0, -0.05, 0.235), (0.12, 0.09, 0.06), DARK_HAIR),
                 ((-0.15, 0.0, 0.1), (0.02, 0.03, 0.04), SKIN), ((0.15, 0.0, 0.1), (0.02, 0.03, 0.04), SKIN)]
    head = _part(name + " Kopf", face, 0.008, (0, 0, NECK), up)
    for sx in (-1, 1):
        eye = Mesh()
        ball(eye, (0, 0, 0), 0.0175, 0, 14)
        ball(eye, (sx * 0.003 + 0.005, -0.014, 0.007), 0.005, 1, 6)
        fig["eyes"].append(place(eye.build(name + " Auge", [BEAD, GLINT], (0, 1)), (sx * 0.056, -0.141, 0.14), parent=head))
    smile, line = Mesh(), []
    for t in np.linspace(-1, 1, 9):
        x, z = 0.03 * t, 0.058 - 0.012 * (1 - t * t)
        line.append((x, -0.155 * math.sqrt(1 - (x / 0.15) ** 2 - ((z - 0.13) / 0.155) ** 2) - 0.002, z))
    tube(smile, line, [0.002] + [0.0045] * 7 + [0.002], 6)
    place(smile.build(name + " Mund", [LIPS], (0,)), parent=head)
    fig["head"] = head
    return fig


def sit(fig, f, x, y, z, heading, lean=(0, 0, 0), head=(0, 0, 0), arms=None, closed=0.0):
    """Setzt die Figur ins Bild f. lean: Oberkörper (vor, zur Seite, gedreht), arms: je Arm (Schulter x, y, z, Ellbogen)."""
    fig["root"].location, fig["root"].rotation_euler = (x, y, z), (0, 0, heading)
    fig["up"].rotation_euler, fig["head"].rotation_euler = lean, head
    for arm, (ax, ay, az, bend) in zip(fig["arms"], arms or [(-0.5, 0, 0.12, -1.1), (-0.5, 0, -0.12, -1.1)]):
        arm["shoulder"].rotation_euler, arm["elbow"].rotation_euler = (ax, ay, az), (bend, 0, 0)
    for eye in fig["eyes"]:
        eye.scale = (1 + 0.12 * closed, 1, 1 - 0.84 * closed)
        key(eye, "scale", f)
    key(fig["root"], "location", f)
    for ob in (fig["root"], fig["up"], fig["head"], *(p for arm in fig["arms"] for p in arm.values())):
        key(ob, "rotation_euler", f)


def mix3(a, b, t):
    return tuple(np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t)


she, he = seated("Sie", True, 1.0), seated("Er", False, 1.1)

# ---------------------------------------------------------------- Das Paar auf dem Sofa
SOFA = (FIRE_X + 0.1, HY0 + 3.65)  # Mitte des Sofas vor dem Kamin
SOFA_FACE = 0.0  # Drehung des Sofas: Es schaut zum Kamin nach -y
REST = ((0.1, -0.35, -0.93), (-0.4, -0.88, -0.25))  # Arm im Schoß: Richtung von Oberarm und Unterarm (linker Arm, der rechte ist gespiegelt)


def reach(upper, fore):
    """Gelenkwinkel (Schulter x, y, z, Ellbogen) für einen Arm, dessen Oberarm nach upper und dessen Unterarm nach fore zeigt."""
    u, w = Vector(upper).normalized(), Vector(fore).normalized()
    c = max(min(u.dot(w), 0.9995), -0.9995)
    bend = -math.acos(c)
    v = (w - c * u) / math.sin(bend)
    e = Matrix((v.cross(-u), v, -u)).transposed().to_euler("XYZ")
    return (e.x, e.y, e.z, bend)


def arm(a, b, t, via=None):
    """Arm zwischen zwei Haltungen (je Oberarm, Unterarm), auf Wunsch im Bogen über eine dritte."""
    if via is not None:
        return reach(*(mix3(mix3(a[i], via[i], t), mix3(via[i], b[i], t), t) for i in range(2)))
    return reach(mix3(a[0], b[0], t), mix3(a[1], b[1], t))


def flip(pose):
    return tuple((-x, y, z) for x, y, z in pose)


def on_sofa(lx, ly=0.0):
    """Ort auf dem Sofa: lx nach links der Sitzenden, ly nach hinten."""
    c, s = math.cos(SOFA_FACE), math.sin(SOFA_FACE)
    return SOFA[0] + lx * c - ly * s, SOFA[1] + lx * s + ly * c


def animate_couple(f, phase):
    near = sm(EMBRACE[0], EMBRACE[0] + 34, f)  # sie rücken zusammen
    turn = sm(EMBRACE[0] + 6, EMBRACE[1] - 6, f)  # vom Blick zum Fenster zueinander
    hold = sm(EMBRACE[0] + 10, EMBRACE[1], f)  # sein Arm legt sich um sie
    watch = 1 - turn
    rock, rock2, breath = math.sin(phase), math.sin(phase + 0.9), math.sin(2 * phase)
    gaze = 0.04 * math.sin(3 * phase + 1.0) * watch  # beim Zuschauen wandert der Blick ein wenig
    closed = sm(EMBRACE[1] - 16, EMBRACE[1] - 2, f)
    sway = 0.014 * rock * turn

    # Sie sitzt rechts von ihm und lehnt sich an seine Schulter
    x, y = on_sofa(-0.37 + 0.12 * near)
    lean = (0.03 + 0.012 * breath, 0.03 + 0.2 * turn + sway, 0.3 * watch + 0.2 * turn)
    head = (-0.1 * watch + 0.04 * turn, 0.3 * turn + 0.014 * rock2, 0.72 * watch + gaze + 0.25 * turn)
    left = arm(REST, ((0.2, -0.5, -0.84), (0.75, -0.5, 0.45)), turn)  # ihre Hand liegt auf seiner Brust
    right = reach(*flip(REST))
    sit(she, f, x, y, F + SEAT, SOFA_FACE, lean, head, [right, left], max(closed, blink(f, 30, 121, 190)))

    # Er legt den rechten Arm um sie und neigt den Kopf zu ihr
    x, y = on_sofa(0.37 - 0.12 * near)
    lean = (0.02 + 0.012 * breath, -0.02 - 0.08 * turn + sway, 0.3 * watch - 0.2 * turn)
    head = (-0.1 * watch + 0.2 * turn, -0.18 * turn + 0.014 * rock2, 0.78 * watch + gaze - 0.5 * turn)
    around = ((-0.92, 0.36, 0.1), (-0.75, -0.6, -0.28))
    right = arm(flip(REST), around, hold, via=((-0.45, 0.75, 0.2), (-0.9, 0.3, 0.0)))
    left = arm(REST, ((0.1, -0.5, -0.86), (-0.75, -0.6, -0.1)), turn)
    sit(he, f, x, y, F + SEAT, SOFA_FACE, lean, head, [right, left], max(closed, blink(f, 64, 150)))


def blink(f, *frames):
    return max(math.exp(-((f - b) / 2.2) ** 2) for b in frames)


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
    pierced(out, south, (MX0, MX1), (-2.0, H_TOP + 0.6), (-THICK, 0.0), [(w0, w1, WIN_SILL, WIN_SPRING, WIN_RISE), (d0, d1, F, DOOR_H, DOOR_RISE)], M["wall"])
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

    # Bogenfenster der Halle: Rahmen aus Sandstein, steinerne Pfosten und Kämpfer, dazwischen Bleisprossen ohne Glas
    arch_band(out, south, w0, w1, WIN_SPRING, WIN_RISE, 0.34, (-THICK - 0.1, 0.12), M["dry"], seg=28, key=M["dry"])
    for a, b in ((w0 - 0.34, w0), (w1, w1 + 0.34)):
        south.slab(out, (a, b), (WIN_SILL - 0.1, WIN_SPRING), (0.0, 0.12), M["sand"])
    south.slab(out, (w0 - 0.45, w1 + 0.45), (WIN_SILL - 0.24, WIN_SILL), (0.0, 0.24), M["sand"])
    for u in np.arange(w0 + 0.5, w1, 1.0):
        ball(out, south.at(u, WIN_SILL + 0.02, 0.1), (0.52, 0.13, 0.07), M["snow"], 8)
    for u in WIN_X + np.array([-1.74, -0.58, 0.58, 1.74]):
        south.slab(out, (u - 0.07, u + 0.07), (WIN_SILL, arch_top(w0, w1, WIN_SPRING, WIN_RISE, u)), (-0.44, -0.26), M["dry"])
    for v in (WIN_SILL + 1.45, WIN_SPRING):
        south.slab(out, (w0, w1), (v - 0.06, v + 0.06), (-0.44, -0.26), M["dry"])
    for u in np.arange(w0 + 0.29, w1 - 0.1, 0.29):
        south.slab(out, (u - 0.011, u + 0.011), (WIN_SILL, arch_top(w0, w1, WIN_SPRING, WIN_RISE, u)), (-0.36, -0.335), M["iron"])
    for v in np.arange(WIN_SILL + 0.3625, WIN_SPRING + WIN_RISE - 0.1, 0.3625):
        half = WIN_HW * math.sqrt(max(1 - max(v - WIN_SPRING, 0) ** 2 / WIN_RISE ** 2, 0))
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
    chimney(out, FIRE_X, MY0 + 1.1, M_EAVE - 0.5, M_EAVE + 8.0, 1.5, 0.95)  # der Schornstein des Kamins in der Halle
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


# ---------------------------------------------------------------- Kaminhalle und Vorhalle
def picture(name, shade, mid, light):
    """Nachgedunkeltes Ölbild: nur Farbwolken, kein Motiv."""
    mat, _, _, bsdf = material(name)
    k = Nodes(mat.node_tree)
    tex = k.noise(k.new("ShaderNodeTexCoord").outputs["Object"], 2.3, 4)
    k.put(bsdf.inputs["Base Color"], k.ramp(tex, [(0.3, shade), (0.78, light), (0.55, mid)]))
    bsdf.inputs["Roughness"].default_value = 0.45
    return mat


def checker(name):
    """Schachbrett aus hellem und schwarzem Marmor, über Eck verlegt."""
    mat, _, _, bsdf = material(name)
    k = Nodes(mat.node_tree)
    pos = k.new("ShaderNodeNewGeometry").outputs["Position"]
    p = k.xyz(pos)
    node = k.new("ShaderNodeTexChecker")
    node.inputs["Scale"].default_value = 1.1
    k.put(node.inputs["Vector"], k.join(k.math("ADD", p[0], p[1]), k.math("SUBTRACT", p[0], p[1]), 0.5))
    vein = k.noise(pos, 6.0, 6)
    white = k.ramp(vein, [(0.35, (0.24, 0.225, 0.2)), (0.7, (0.44, 0.42, 0.37))])
    black = k.ramp(vein, [(0.3, (0.012, 0.012, 0.014)), (0.75, (0.06, 0.06, 0.065))])
    k.put(bsdf.inputs["Base Color"], k.mix(node.outputs["Fac"], white, black))
    bsdf.inputs["Roughness"].default_value = 0.2
    return mat


def flame_material(name, strength):
    """Flamme: unten hell und gelb, zur Spitze rot und durchsichtig. Das Licht wird addiert."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    k = Nodes(mat.node_tree)
    k.n.clear()
    h = k.xyz(k.new("ShaderNodeTexCoord").outputs["Object"])[2]
    color = k.ramp(h, [(0.0, (1.0, 0.6, 0.18)), (1.0, (0.5, 0.02, 0.0)), (0.3, (1.0, 0.34, 0.04)), (0.65, (1.0, 0.12, 0.01))])
    fire, clear, both, out = (k.new(kind) for kind in ("ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeAddShader", "ShaderNodeOutputMaterial"))
    k.put(fire.inputs["Color"], color)
    edge = k.math("POWER", k.math("SUBTRACT", 1.0, k.new("ShaderNodeLayerWeight").outputs["Facing"]), 1.6)  # zum Rand hin dünner
    k.put(fire.inputs["Strength"], k.math("MULTIPLY", k.math("MULTIPLY", k.remap(h, 0.05, 1.0, 1.0, 0.0), edge), strength))
    k.put(both.inputs[0], clear.outputs[0]), k.put(both.inputs[1], fire.outputs[0])
    k.put(out.inputs["Surface"], both.outputs[0])
    mat.surface_render_method = "BLENDED"
    mat.use_backface_culling = False
    return mat


PLASTER_IN = mottled("Wandputz", (0.3, 0.2, 0.085), (0.43, 0.3, 0.135), 1.6, 0.08, 0.85)
STONE_IN = mottled("Werkstein", (0.2, 0.17, 0.13), (0.34, 0.3, 0.23), 4.0, 0.3, 0.8)
FRESCO = mottled("Kaminhaube", (0.2, 0.2, 0.11), (0.42, 0.36, 0.19), 3.2, 0.1, 0.8)
WOOD = mottled("Nussbaum", (0.03, 0.014, 0.007), (0.085, 0.04, 0.018), 3.0, 0.25, 0.55, (6, 6, 0.6))
BEAMWOOD = mottled("Deckenbalken", (0.028, 0.016, 0.009), (0.075, 0.04, 0.02), 2.0, 0.3, 0.6, (5, 0.5, 5))
LEATHER = mottled("Leder", (0.19, 0.055, 0.018), (0.36, 0.13, 0.045), 9.0, 0.35, 0.36)
VELVET = plain("Samt", (0.1, 0.006, 0.014), 1.0, sheen=0.7)
MARBLE = mottled("Marmor", (0.008, 0.06, 0.035), (0.1, 0.3, 0.2), 5.0, 0.0, 0.12)
RUG_RED = mottled("Teppich rot", (0.2, 0.012, 0.02), (0.42, 0.06, 0.04), 26.0, 0.2, 1.0, sheen=0.5)
RUG_BLUE = mottled("Teppich blau", (0.02, 0.035, 0.1), (0.06, 0.1, 0.2), 26.0, 0.2, 1.0, sheen=0.5)
RUG_CREAM = mottled("Teppich hell", (0.5, 0.4, 0.26), (0.7, 0.6, 0.42), 26.0, 0.2, 1.0, sheen=0.5)
CANVAS = [picture("Bild 1", (0.02, 0.018, 0.015), (0.1, 0.06, 0.03), (0.35, 0.24, 0.13)), picture("Bild 2", (0.015, 0.03, 0.035), (0.06, 0.09, 0.07), (0.32, 0.3, 0.2)),
          picture("Bild 3", (0.03, 0.02, 0.012), (0.14, 0.07, 0.03), (0.4, 0.3, 0.2))]
SHADE = plain("Lampenschirm", (1.0, 0.66, 0.34), 1, 0, 1.5)
SOOT = plain("Ruß", (0.012, 0.01, 0.01), 0.95)
FIREBRICK = mottled("Schamotte", (0.02, 0.009, 0.006), (0.06, 0.024, 0.013), 8.0, 0.4, 0.95)
LOG = mottled("Scheit", (0.02, 0.012, 0.008), (0.12, 0.06, 0.03), 14.0, 0.6, 0.9, (1, 6, 6))
GREEN = plain("Tannengrün", (0.012, 0.06, 0.025), 0.8)
BULB = plain("Lichterkette", (1.0, 0.66, 0.3), 1, 0, 16)
PORCELAIN = mottled("Porzellan", (0.04, 0.1, 0.38), (0.72, 0.78, 0.85), 16.0, 0.0, 0.15)
WAX = plain("Kerze", (0.85, 0.76, 0.6), 0.6, 0, 0.3)
EMBER = plain("Glut", (1.0, 0.22, 0.02), 1, 0, 5)
FACE_GOLD = plain("Zifferblatt innen", (1.0, 0.9, 0.7), 0.5, 0, 0.8)
BLOSSOM = plain("Orchidee", (0.85, 0.5, 0.66), 0.6, sheen=0.5)
LEAF = plain("Blatt", (0.03, 0.12, 0.04), 0.5)
CURTAIN = plain("Vorhang", (0.11, 0.006, 0.014), 1.0, sheen=0.6)
SILVER = plain("Silber", (0.62, 0.6, 0.56), 0.28, 0.0)
SEKT = plain("Sekt", (0.95, 0.72, 0.3), 0.1, 0, 0.7)
BOTTLE = plain("Flasche", (0.01, 0.05, 0.02), 0.12)
FLOOR = checker("Marmorboden")
FIRE = flame_material("Kaminfeuer", 1.7)
FIRE_GLOW = flame_material("Feuerschein", 0.55)
H = dict(plaster=0, stone=1, wood=2, beam=3, brass=4, soot=5, brick=6, green=7, bulb=8, vase=9, iron=10, wax=11, flame=12, curtain=13, ember=14,
         gold=15, red=16, blue=17, cream=18, canvas0=19, canvas1=20, canvas2=21, log=22, dial=23, orchid=24, leaf=25, marble=26, fresco=27)
HALL_MATS = [PLASTER_IN, STONE_IN, WOOD, BEAMWOOD, BRASS, SOOT, FIREBRICK, GREEN, BULB, PORCELAIN, IRON, WAX, FLAME, CURTAIN, EMBER, GOLD, RUG_RED, RUG_BLUE,
             RUG_CREAM, *CANVAS, LOG, FACE_GOLD, BLOSSOM, LEAF, MARBLE, FRESCO]
HALL_SMOOTH = (H["brass"], H["green"], H["bulb"], H["vase"], H["wax"], H["flame"], H["curtain"], H["ember"], H["log"], H["orchid"], H["leaf"])
FIRE_U = -FIRE_X  # die Südwand zählt von innen gesehen nach rechts, also gegen x
FIRE_B0, FIRE_B1, FIRE_O0, FIRE_O1, FIRE_OH, FIRE_DEEP = FIRE_U - 1.75, FIRE_U + 1.75, FIRE_U - 0.95, FIRE_U + 0.95, F + 1.35, 0.55


def painting(out, wall, u, v, w, h, canvas):
    """Bild im Goldrahmen."""
    wall.slab(out, (u - w / 2, u + w / 2), (v - h / 2, v + h / 2), (0.0, 0.04), H[canvas])
    for a, b, c, d in ((u - w / 2 - 0.1, u + w / 2 + 0.1, v + h / 2, v + h / 2 + 0.1), (u - w / 2 - 0.1, u + w / 2 + 0.1, v - h / 2 - 0.1, v - h / 2),
                       (u - w / 2 - 0.1, u - w / 2, v - h / 2, v + h / 2), (u + w / 2, u + w / 2 + 0.1, v - h / 2, v + h / 2)):
        wall.slab(out, (a, b), (c, d), (0.0, 0.08), H["gold"])


def rug(out, cx, cy, w, d):
    """Teppich mit dunkler Bordüre, hellem Band, rotem Feld und einem Medaillon."""
    for i, (inset, mat) in enumerate(((0.0, "blue"), (0.22, "cream"), (0.34, "red"))):
        box(out, (cx - w / 2 + inset, cx + w / 2 - inset), (cy - d / 2 + inset, cy + d / 2 - inset), (F, F + 0.012 + 0.003 * i), H[mat])
    ball(out, (cx, cy, F + 0.012), (w * 0.2, d * 0.2, 0.008), H["blue"], 16)
    ball(out, (cx, cy, F + 0.014), (w * 0.12, d * 0.12, 0.008), H["cream"], 16)


def candle(out, p, high=0.16, radius=0.028):
    """Kerze mit Flamme auf dem Punkt p."""
    p = np.asarray(p, float)
    tube(out, [p, p + UP * high], [radius, radius], 8, H["wax"])
    ball(out, p + UP * (high + 0.035), (0.013, 0.013, 0.032), H["flame"], 8)


def orchid(out, c, seed):
    r = np.random.default_rng(seed)
    c = np.asarray(c, float)
    lathe(out, [(0.07, 0.0), (0.1, 0.14), (0.105, 0.15), (0.0, 0.15)], c, 10, H["vase"])
    for k in range(4):
        a = k * 1.6 + r.uniform(0, 1)
        ball(out, c + np.array([0.09 * math.cos(a), 0.09 * math.sin(a), 0.18]), (0.04 + 0.08 * abs(math.cos(a)), 0.04 + 0.08 * abs(math.sin(a)), 0.016), H["leaf"], 8)
    a = r.uniform(0, 6.28)
    d = np.array([math.cos(a), math.sin(a) * 0.4, 0])
    stem = [c + UP * 0.15, c + UP * 0.42 + d * 0.03, c + UP * 0.6 + d * 0.13, c + UP * 0.64 + d * 0.26]
    tube(out, stem, [0.006] * 4, 4, H["leaf"], steps=5)
    for t in np.linspace(0.45, 1.0, 6):
        p = c + UP * (0.15 + 0.49 * t ** 0.6) + d * 0.26 * t ** 2.2
        ball(out, p + r.normal(0, 0.015, 3), (0.04, 0.04, 0.03), H["orchid"], 8)


def hall():
    """Liefert das Netz der beiden Räume und ihre Lichter (Ort, Stärke, Reichweite, Schatten)."""
    out, lights = Mesh(), []
    west, north = Wall((HX0, 0, 0), (0, 1, 0)), Wall((0, HY1, 0), (1, 0, 0))  # u ist y, u ist x
    east, inside = Wall((HX1, 0, 0), (0, -1, 0)), Wall((0, HY0, 0), (-1, 0, 0))  # u ist -y, u ist -x
    w0, w1 = WIN_X - WIN_HW, WIN_X + WIN_HW

    # ---- Wände, Balkendecke, Bogen zur Vorhalle
    west.slab(out, (HY0, HY1), (F, H_TOP), (-0.3, 0.0), H["plaster"])
    north.slab(out, (HX0, HX1), (F, H_TOP), (-0.3, 0.0), H["plaster"])
    pierced(out, east, (-HY1, -HY0), (F, H_TOP), (-0.3, 0.0), [(-ARCH_Y - ARCH_HW, -ARCH_Y + ARCH_HW, F, ARCH_SPRING, ARCH_RISE)], H["plaster"])
    pierced(out, inside, (-HX1, -HX0), (F, H_TOP), (0.0, 0.03), [(-w1, -w0, WIN_SILL, WIN_SPRING, WIN_RISE)], H["plaster"])
    arch_band(out, east, -ARCH_Y - ARCH_HW, -ARCH_Y + ARCH_HW, ARCH_SPRING, ARCH_RISE, 0.28, (-0.34, 0.04), H["stone"], seg=16, key=H["stone"])
    for a, b in ((-ARCH_Y - ARCH_HW - 0.28, -ARCH_Y - ARCH_HW), (-ARCH_Y + ARCH_HW, -ARCH_Y + ARCH_HW + 0.28)):
        east.slab(out, (a, b), (F, ARCH_SPRING), (-0.34, 0.04), H["stone"])
    box(out, (HX0, HX1), (HY0, HY1), (H_TOP, H_TOP + 0.3), H["beam"])
    for x in np.arange(HX0 + 0.85, HX1, 1.45):
        box(out, (x - 0.12, x + 0.12), (HY0, HY1), (H_TOP - 0.3, H_TOP), H["beam"])
    for y in (HY0 + 3.3, HY0 + 6.6):
        box(out, (HX0, HX1), (y - 0.16, y + 0.16), (H_TOP - 0.44, H_TOP), H["beam"])
    for wall, spans in ((west, [(HY0, HY1)]), (north, [(HX0, HX1)]), (east, [(-HY1, -ARCH_Y - ARCH_HW - 0.28), (-ARCH_Y + ARCH_HW + 0.28, -HY0)])):  # Vertäfelung
        for span in spans:
            wall.slab(out, span, (F, F + 1.2), (0.0, 0.04), H["wood"])
            wall.slab(out, span, (F + 1.2, F + 1.27), (0.0, 0.07), H["wood"])
            wall.slab(out, span, (F, F + 0.2), (0.04, 0.06), H["wood"])

    # ---- Bogenfenster von innen: Gewände, Fensterbank mit Orchideen und Kerzen, schwere Vorhänge
    for a, b in ((-w1 - 0.3, -w1), (-w0, -w0 + 0.3)):
        inside.slab(out, (a, b), (WIN_SILL - 0.1, WIN_SPRING), (0.03, 0.1), H["stone"])
    inside.slab(out, (-w1 - 0.3, -w0 + 0.3), (F + 0.22, WIN_SILL - 0.03), (0.03, 0.2), H["wood"])
    box(out, (w0, w1), (0.46, HY0 + 0.26), (WIN_SILL - 0.03, WIN_SILL + 0.04), H["wood"])
    for i, x in enumerate((WIN_X - 2.0, WIN_X + 0.2, WIN_X + 2.1)):
        orchid(out, (x, 0.68, WIN_SILL + 0.04), 5 + i)
    for i, x in enumerate((WIN_X - 2.55, WIN_X - 1.2, WIN_X - 0.75, WIN_X + 1.15, WIN_X + 1.5, WIN_X + 2.6)):
        candle(out, (x, 0.74 + 0.05 * (i % 2), WIN_SILL + 0.04), 0.12 + 0.05 * (i % 3), 0.032)
    for x in (WIN_X - 1.5, WIN_X + 1.6):
        lights.append(((x, 0.95, WIN_SILL + 0.4), 9, 3.5, False))
    rod = WIN_SPRING + WIN_RISE + 0.4
    for side, edge in ((-1, w0), (1, w1)):
        for i in range(4 if side < 0 else 2):
            x, y = edge + side * (0.14 + 0.17 * i), HY0 + 0.17 + 0.05 * (i % 2)
            tube(out, [(x, y, F + 0.04), (x + side * 0.03, y, F + 2.6), (x, y, rod)], [0.105, 0.085, 0.09], 8, H["curtain"])
    tube(out, [(w0 - 0.85, HY0 + 0.19, rod), (HX1 - 0.03, HY0 + 0.19, rod)], [0.03, 0.03], 8, H["brass"])
    for x in (w0 - 0.85,):
        ball(out, (x, HY0 + 0.19, rod), 0.06, H["brass"], 8)

    # ---- Kamin an der Südwand links vom Fenster: Gewände und Sims aus Werkstein, darüber die Haube mit einem Kranz
    fp = inside
    b0, b1, o0, o1, oh, deep = FIRE_B0, FIRE_B1, FIRE_O0, FIRE_O1, FIRE_OH, FIRE_DEEP
    for a, b in ((b0, o0), (o1, b1)):
        fp.slab(out, (a, b), (F, oh + 0.45), (0.0, deep), H["stone"])
    fp.slab(out, (o0, o1), (oh, oh + 0.45), (0.0, deep), H["stone"])
    fp.slab(out, (b0 - 0.16, b1 + 0.16), (oh + 0.45, oh + 0.58), (0.0, deep + 0.24), H["stone"])
    fp.slab(out, (b0 - 0.08, b1 + 0.08), (oh + 0.37, oh + 0.45), (0.0, deep + 0.12), H["stone"])
    for u in (o0 - 0.34, o1 + 0.34):
        fp.slab(out, (u - 0.16, u + 0.16), (oh - 0.25, oh + 0.37), (deep, deep + 0.16), H["stone"])
        fp.slab(out, (u - 0.16, u + 0.16), (F, F + 0.32), (deep, deep + 0.1), H["stone"])
        fp.slab(out, (u - 0.11, u + 0.11), (F + 0.32, oh - 0.25), (deep, deep + 0.05), H["stone"])
    for v in (oh + 0.05, oh + 0.33):  # Fries: zwei feine Leisten, dazwischen kleine vergoldete Rosetten
        fp.slab(out, (o0 - 0.1, o1 + 0.1), (v, v + 0.035), (deep, deep + 0.025), H["stone"])
    for u in np.linspace(o0 + 0.1, o1 - 0.1, 9):
        disc(out, fp, u, oh + 0.2, 0.045, deep + 0.014, H["gold"], 8)
    fp.slab(out, (o0, o1), (F, oh), (0.0, 0.05), H["brick"])
    for u in (o0, o1):
        fp.slab(out, (u - 0.015, u + 0.015), (F, oh), (0.0, deep - 0.02), H["soot"])
    fp.slab(out, (o0, o1), (oh - 0.02, oh), (0.0, deep - 0.02), H["soot"])
    fp.slab(out, (o0 - 0.5, o1 + 0.5), (F, F + 0.05), (0.0, deep + 0.7), H["soot"])
    hb = oh + 0.58
    hood_n = lambda v: deep + (0.22 - deep) * (v - hb) / (H_TOP - hb)  # noqa: E731
    out.add([fp.at((b0 + 0.12, b1 - 0.12)[a] if b == 0 else (FIRE_U - 0.9, FIRE_U + 0.9)[a], (hb, H_TOP)[b], (0.0, hood_n((hb, H_TOP)[b]))[c])
             for a in (0, 1) for b in (0, 1) for c in (0, 1)], CUBE, H["fresco"])
    for sx in (-1, 1):  # Kanten der Haube aus Werkstein
        out.add([fp.at(FIRE_U + sx * ((1.63, 0.9)[b] - (0.0, 0.2)[a]), (hb, H_TOP)[b], hood_n((hb, H_TOP)[b]) + (-0.05, 0.04)[c])
                 for a in (0, 1) for b in (0, 1) for c in (0, 1)], CUBE, H["stone"])
    fp.slab(out, (b0 + 0.12, b1 - 0.12), (hb, hb + 0.14), (0.0, deep + 0.05), H["stone"])
    wc = F + 3.75
    for a, b, c, d in ((-0.95, 0.95, wc + 0.86, wc + 0.9), (-0.95, 0.95, wc - 0.9, wc - 0.86), (-0.95, -0.91, wc - 0.9, wc + 0.9), (0.91, 0.95, wc - 0.9, wc + 0.9)):
        out.add([fp.at(FIRE_U + (a, b)[i], (c, d)[j], hood_n((c, d)[j]) + (0.0, 0.03)[k]) for i in (0, 1) for j in (0, 1) for k in (0, 1)], CUBE, H["gold"])
    ring = [fp.at(FIRE_U + 0.52 * math.cos(a), wc + 0.52 * math.sin(a), hood_n(wc + 0.52 * math.sin(a)) + 0.08) for a in np.linspace(0, 2 * math.pi, 25)]
    tube(out, ring, [0.09] * 25, 8, H["green"], ridges=0.4)
    balls(out, [fp.at(FIRE_U + 0.52 * math.cos(a) + rng.uniform(-0.04, 0.04), wc + 0.52 * math.sin(a) + rng.uniform(-0.04, 0.04), hood_n(wc + 0.52 * math.sin(a)) + 0.17)
                for a in np.linspace(0, 2 * math.pi, 20, endpoint=False)], 0.02, H["bulb"])
    for du in (-0.11, 0.11):  # rote Schleife
        ball(out, fp.at(FIRE_U + du, wc - 0.52, hood_n(wc - 0.52) + 0.18), (0.03, 0.11, 0.07), H["curtain"], 8)
    # Im Feuerraum: Feuerböcke, Scheite, Glut
    for u in (FIRE_U - 0.5, FIRE_U + 0.5):
        fp.slab(out, (u - 0.02, u + 0.02), (F + 0.05, F + 0.14), (0.12, deep + 0.1), H["iron"])
        fp.slab(out, (u - 0.02, u + 0.02), (F + 0.05, F + 0.62), (deep + 0.06, deep + 0.1), H["iron"])
        ball(out, fp.at(u, F + 0.66, deep + 0.08), 0.05, H["brass"], 8)
    for n, v, half, r_, skew in ((0.2, F + 0.22, 0.72, 0.085, 0.04), (0.4, F + 0.22, 0.66, 0.08, -0.05), (0.3, F + 0.37, 0.6, 0.075, 0.07)):
        tube(out, [fp.at(FIRE_U - half, v, n - skew), fp.at(FIRE_U, v + 0.01, n), fp.at(FIRE_U + half, v, n + skew)], [r_, r_ * 1.05, r_ * 0.95], 8, H["log"], ridges=0.12, seed=n * 7)
    balls(out, [fp.at(FIRE_U + rng.uniform(-0.6, 0.6), F + rng.uniform(0.07, 0.3), rng.uniform(0.14, 0.46)) for _ in range(46)], 0.035, H["ember"])
    # Auf dem Sims: Girlande mit Lichtern, Vasen, Leuchter, eine Uhr, die auf zwölf steht
    top = oh + 0.58
    us = np.linspace(b0 - 0.1, b1 + 0.1, 15)
    tube(out, [fp.at(u, top + 0.07 + 0.02 * math.sin(u * 5), deep + 0.14) for u in us], [0.085] * 15, 8, H["green"], ridges=0.4, steps=3)
    balls(out, [fp.at(u, top + 0.09 + rng.uniform(-0.04, 0.06), deep + 0.2 + rng.uniform(-0.02, 0.03)) for u in np.linspace(b0, b1, 26)], 0.019, H["bulb"])
    for u in (FIRE_U - 1.42, FIRE_U + 1.42):
        lathe(out, [(0.07, 0.0), (0.14, 0.12), (0.15, 0.24), (0.08, 0.37), (0.06, 0.41), (0.09, 0.43), (0.0, 0.5)], fp.at(u, top, 0.26), 14, H["vase"])
    for u in (FIRE_U - 0.85, FIRE_U + 0.85):
        c = fp.at(u, top, 0.24)
        lathe(out, [(0.075, 0.0), (0.02, 0.04), (0.02, 0.3), (0.055, 0.33), (0.0, 0.33)], c, 10, H["brass"])
        candle(out, c + UP * 0.33, 0.22, 0.022)
    fp.slab(out, (FIRE_U - 0.19, FIRE_U + 0.19), (top, top + 0.46), (0.12, 0.34), H["wood"])
    fp.slab(out, (FIRE_U - 0.23, FIRE_U + 0.23), (top + 0.46, top + 0.5), (0.1, 0.36), H["gold"])
    disc(out, fp, FIRE_U, top + 0.26, 0.14, 0.345, H["dial"], 20)
    fp.slab(out, (FIRE_U - 0.008, FIRE_U + 0.008), (top + 0.26, top + 0.37), (0.346, 0.35), H["iron"])
    for u in (b0 - 0.32, b1 + 0.28):  # hohe Messingleuchter neben dem Kamin
        c = fp.at(u, F, 0.5)
        lathe(out, [(0.17, 0.0), (0.05, 0.08), (0.035, 0.5), (0.07, 0.56), (0.03, 0.62), (0.03, 1.1), (0.1, 1.18), (0.0, 1.18)], c, 12, H["brass"])
        candle(out, c + UP * 1.18, 0.34, 0.04)
        lights.append((tuple(c + UP * 1.75 + fp.normal * 0.3), 16, 4.0, False))

    # ---- Bilder, Tür zum Nebenraum, Teppiche
    painting(out, west, 3.5, F + 3.1, 1.5, 2.0, "canvas0")
    painting(out, west, 7.3, F + 3.1, 1.3, 1.7, "canvas2")
    painting(out, north, -3.7, F + 3.0, 2.2, 1.5, "canvas1")
    painting(out, east, -8.3, F + 3.0, 1.5, 1.9, "canvas2")
    north.slab(out, (0.7, 2.5), (F, F + 2.8), (0.0, 0.06), H["wood"])
    for a, b in ((0.82, 1.54), (1.66, 2.38)):
        for c, d in ((F + 0.2, F + 1.2), (F + 1.35, F + 2.65)):
            north.slab(out, (a, b), (c, d), (0.06, 0.09), H["wood"])
    for a, b, c, d in ((0.45, 0.7, F, F + 3.05), (2.5, 2.75, F, F + 3.05), (0.45, 2.75, F + 2.8, F + 3.05)):
        north.slab(out, (a, b), (c, d), (0.0, 0.11), H["stone"])
    painting(out, north, 1.6, F + 3.95, 1.1, 0.8, "canvas0")
    rug(out, SOFA[0], HY0 + 3.25, 4.2, 3.7)
    rug(out, WIN_X + 0.1, 2.45, 4.3, 2.4)

    # ---- Vorhalle: Vertäfelung, Wandleuchter, Konsole mit Tannenstrauß
    v_east, v_north, v_south, v_west = Wall((VX1, 0, 0), (0, -1, 0)), Wall((0, VY1, 0), (1, 0, 0)), Wall((0, HY0, 0), (-1, 0, 0)), Wall((VX0, 0, 0), (0, 1, 0))
    v_east.slab(out, (-VY1 - 0.3, -HY0), (F, V_TOP), (-0.3, 0.0), H["plaster"])
    v_north.slab(out, (VX0 - 0.3, VX1 + 0.3), (F, V_TOP), (-0.3, 0.0), H["plaster"])
    pierced(out, v_south, (-VX1, -VX0), (F, V_TOP), (0.0, 0.03), [(-DOOR_X - DOOR_HW, -DOOR_X + DOOR_HW, F, DOOR_H, DOOR_RISE)], H["plaster"])
    box(out, (VX0 - 0.3, VX1 + 0.3), (HY0, VY1 + 0.3), (V_TOP, V_TOP + 0.25), H["beam"])
    for y in np.arange(HY0 + 0.9, VY1, 1.3):
        box(out, (VX0, VX1), (y - 0.09, y + 0.09), (V_TOP - 0.18, V_TOP), H["beam"])
    v_east.slab(out, (-VY1, -HY0), (F, F + 1.5), (0.0, 0.04), H["wood"])
    v_north.slab(out, (VX0, VX1), (F, F + 1.5), (0.0, 0.04), H["wood"])
    for a, b in ((HY0, ARCH_Y - ARCH_HW - 0.28), (ARCH_Y + ARCH_HW + 0.28, VY1)):
        v_west.slab(out, (a, b), (F, F + 1.5), (0.0, 0.04), H["wood"])
    for wall, span in ((v_east, (-VY1, -HY0)), (v_north, (VX0, VX1))):
        wall.slab(out, span, (F + 1.5, F + 1.58), (0.0, 0.07), H["wood"])
    for u in (-2.0, -4.9):
        disc(out, v_east, u, F + 2.55, 0.14, 0.02, H["brass"], 12)
        for du in (-0.1, 0.1):
            c = v_east.at(u + du, F + 2.5, 0.16)
            tube(out, [v_east.at(u, F + 2.5, 0.02), c], [0.012, 0.012], 5, H["brass"])
            candle(out, c, 0.13, 0.016)
        lights.append((tuple(v_east.at(u, F + 2.9, 0.5)), 55, 7.0, False))
    box(out, (DOOR_X - 0.85, DOOR_X + 0.85), (VY1 - 0.52, VY1 - 0.04), (F + 0.84, F + 0.9), H["marble"])
    for sx in (-1, 1):
        tube(out, [(DOOR_X + sx * 0.75, VY1 - 0.42, F), (DOOR_X + sx * 0.75, VY1 - 0.42, F + 0.84)], [0.03, 0.045], 6, H["brass"])
    vc = np.array([DOOR_X, VY1 - 0.3, F + 0.9])
    lathe(out, [(0.1, 0.0), (0.17, 0.16), (0.18, 0.3), (0.1, 0.44), (0.12, 0.5)], vc, 14, H["vase"])
    for _ in range(26):  # Tannenzweige mit Lichtern
        d = rng.normal(0, 1, 3) * (0.45, 0.25, 0.3) + (0, -0.05, 0.75)
        tube(out, [vc + UP * 0.45, vc + UP * 0.45 + d * 0.55 + UP * 0.1, vc + UP * 0.45 + d], [0.03, 0.05, 0.02], 5, H["green"], ridges=0.5, seed=float(d[0]))
        ball(out, vc + UP * 0.45 + d * rng.uniform(0.5, 1.0) + rng.normal(0, 0.03, 3), 0.02, H["bulb"], 6)
    painting(out, v_north, DOOR_X, F + 3.05, 1.5, 1.0, "canvas2")
    lights.append(((DOOR_X, VY1 - 0.9, F + 2.0), 30, 5.0, False))
    rug(out, DOOR_X, 3.3, 1.7, 4.2)
    box(out, (DOOR_X - DOOR_HW, DOOR_X + DOOR_HW), (-0.02, HY0 + 0.06), (F - 0.012, F + 0.01), H["stone"])
    return out, lights


hall_mesh, hall_spots = hall()
place(hall_mesh.build("Halle", HALL_MATS, HALL_SMOOTH))
floor = Mesh()
box(floor, (HX0, VX1), (HY0, HY1), (F - 0.06, F), 0)
place(floor.build("Marmorboden", [FLOOR]))
room_lights = [(glow(p, energy, radius=0.25, reach=far, shadow=shadow), energy) for p, energy, far, shadow in hall_spots]


# ---------------------------------------------------------------- Möbel
def chesterfield(length):
    """Ledersofa mit gerollten Lehnen, Blick nach -y, der Ursprung liegt am Boden unter der Mitte."""
    out, hl = Mesh(), length / 2
    box(out, (-hl, hl), (-0.46, 0.44), (0.1, 0.33), 0)
    n = 2 if length < 2.0 else 3
    for i in range(n):
        a, b = -hl + 0.26 + (length - 0.52) * i / n, -hl + 0.26 + (length - 0.52) * (i + 1) / n
        ball(out, ((a + b) / 2, -0.11, 0.35), ((b - a) / 2 * 1.03, 0.4, 0.11), 3, 14)
    box(out, (-hl, hl), (0.22, 0.46), (0.1, 0.72), 0)
    tube(out, [(-hl, 0.36, 0.74), (0, 0.36, 0.74), (hl, 0.36, 0.74)], [0.16] * 3, 14, 3)
    for sx in (-1, 1):
        box(out, (sx * (hl - 0.26), sx * hl), (-0.46, 0.46), (0.1, 0.66), 0)
        tube(out, [(sx * (hl - 0.11), -0.5, 0.68), (sx * (hl - 0.11), 0, 0.7), (sx * (hl - 0.11), 0.36, 0.74)], [0.16] * 3, 14, 3)
        ball(out, (sx * (hl - 0.11), -0.5, 0.68), (0.16, 0.05, 0.16), 3, 14)
        ball(out, (sx * (hl - 0.11), -0.55, 0.68), 0.024, 1, 6)
        ball(out, (sx * hl, 0.36, 0.74), (0.05, 0.16, 0.16), 3, 14)
        for y in (-0.38, 0.38):
            ball(out, (sx * (hl - 0.1), y, 0.05), 0.06, 2, 8)
    for i, z in enumerate((0.5, 0.62)):  # Knöpfe der Heftung
        balls(out, [(x, 0.21, z) for x in np.arange(-hl + 0.4 + 0.11 * (i % 2), hl - 0.35, 0.22)], 0.016, 1, 6)
    balls(out, [(x, 0.465, 0.14) for x in np.arange(-hl + 0.05, hl, 0.075)], 0.012, 1, 6)  # Ziernägel am Rücken
    return out.build("Sofa", [LEATHER, BRASS, WOOD, LEATHER], (1, 2, 3))


def armchair():
    """Sessel mit rotem Samt und Holzgestell, Blick nach -y."""
    out = Mesh()
    box(out, (-0.3, 0.3), (-0.3, 0.28), (0.34, 0.45), 0)
    ball(out, (0, -0.02, 0.45), (0.29, 0.28, 0.055), 2, 12)
    out.add([(x, y, z) for x in (-0.3, 0.3) for y, z in ((0.22, 0.45), (0.33, 1.02), (0.3, 0.45), (0.41, 1.0))], CUBE, 0)
    tube(out, [(-0.31, 0.38, 1.03), (0, 0.39, 1.08), (0.31, 0.38, 1.03)], [0.03, 0.035, 0.03], 6, 1)
    for sx in (-1, 1):
        for y in (-0.27, 0.27):
            tube(out, [(sx * 0.28, y, 0.0), (sx * 0.28, y, 0.36)], [0.022, 0.035], 6, 1)
        tube(out, [(sx * 0.31, 0.33, 0.72), (sx * 0.34, 0.0, 0.69), (sx * 0.33, -0.27, 0.64), (sx * 0.3, -0.29, 0.42)], [0.026] * 4, 6, 1, steps=4)
    return out.build("Sessel", [VELVET, WOOD, VELVET], (1, 2))


def table(w, d, high=0.45):
    """Niedriger Tisch mit grüner Marmorplatte."""
    out = Mesh()
    box(out, (-w / 2, w / 2), (-d / 2, d / 2), (high - 0.05, high), 0)
    box(out, (-w / 2 + 0.06, w / 2 - 0.06), (-d / 2 + 0.06, d / 2 - 0.06), (high - 0.13, high - 0.05), 1)
    for sx in (-1, 1):
        for sy in (-1, 1):
            tube(out, [(sx * (w / 2 - 0.1), sy * (d / 2 - 0.1), 0), (sx * (w / 2 - 0.1), sy * (d / 2 - 0.1), high - 0.1)], [0.03, 0.045], 6, 1)
    return out.build("Tisch", [MARBLE, WOOD], ())


def side_table():
    """Runder Beistelltisch mit Sektkühler, zwei Gläsern und einer Kerze."""
    out = Mesh()
    lathe(out, [(0.22, 0.0), (0.05, 0.04), (0.035, 0.55), (0.3, 0.58), (0.3, 0.62), (0.0, 0.62)], (0, 0, 0), 18, 0)
    lathe(out, [(0.085, 0.62), (0.12, 0.84), (0.125, 0.85), (0.11, 0.85), (0.0, 0.8)], (-0.08, 0.06, 0), 14, 1)
    lathe(out, [(0.042, 0.72), (0.042, 0.93), (0.016, 1.03), (0.018, 1.1), (0.0, 1.1)], (-0.08, 0.06, 0), 10, 2)
    lathe(out, [(0.02, 1.03), (0.02, 1.1), (0.0, 1.105)], (-0.08, 0.06, 0), 10, 5)
    for x, y in ((0.13, -0.1), (0.2, 0.05)):
        lathe(out, [(0.03, 0.62), (0.004, 0.63), (0.004, 0.72), (0.028, 0.76), (0.026, 0.84), (0.0, 0.84)], (x, y, 0), 10, 3)
    tube(out, [(0.02, -0.19, 0.62), (0.02, -0.19, 0.72)], [0.028, 0.028], 8, 4)
    ball(out, (0.02, -0.19, 0.755), (0.012, 0.012, 0.03), 6, 8)
    return out.build("Beistelltisch", [WOOD, SILVER, BOTTLE, SEKT, WAX, GOLD, FLAME], (0, 1, 2, 3, 4, 5, 6))


def floor_lamp():
    out = Mesh()
    lathe(out, [(0.17, 0.0), (0.17, 0.03), (0.03, 0.08), (0.02, 1.0), (0.035, 1.05), (0.02, 1.1), (0.018, 1.5)], (0, 0, 0), 12, 0)
    lathe(out, [(0.27, 1.42), (0.16, 1.78)], (0, 0, 0), 20, 1)
    return out.build("Stehlampe", [BRASS, SHADE], (0, 1))


def chandelier():
    """Messingleuchter mit zehn Kerzen, der Ursprung liegt unten in der Mitte, die Kette reicht 2,2 m hinauf."""
    out = Mesh()
    lathe(out, [(0.0, -0.06), (0.06, 0.0), (0.1, 0.08), (0.05, 0.2), (0.12, 0.34), (0.04, 0.5), (0.03, 0.9)], (0, 0, 0), 12, 0)
    tube(out, [(0, 0, 0.9), (0, 0, 2.2)], [0.012, 0.012], 5, 0)
    for k in range(10):
        a = k * 2 * math.pi / 10
        c, s = math.cos(a), math.sin(a)
        r, z = (0.66, 0.12) if k % 2 == 0 else (0.44, 0.44)
        tube(out, [(0.08 * c, 0.08 * s, z + 0.1), (0.5 * r * c, 0.5 * r * s, z - 0.12), (r * c, r * s, z)], [0.014] * 3, 6, 0, steps=4)
        lathe(out, [(0.02, 0.0), (0.05, 0.04)], (r * c, r * s, z), 8, 0)
        tube(out, [(r * c, r * s, z + 0.04), (r * c, r * s, z + 0.16)], [0.012, 0.012], 6, 1)
        ball(out, (r * c, r * s, z + 0.2), (0.016, 0.016, 0.036), 2, 8)
    return out.build("Kronleuchter", [BRASS, WAX, FLAME], (0, 1, 2))


sofa_mesh, chair_mesh, lamp_mesh, chandelier_mesh = chesterfield(2.3), armchair(), floor_lamp(), chandelier()
place(sofa_mesh, (SOFA[0], SOFA[1], F), (0, 0, SOFA_FACE))
place(chesterfield(2.7), (WIN_X + 0.1, HY0 + 0.82, F), (0, 0, math.pi))
place(table(1.3, 0.65), (WIN_X + 0.1, 2.4, F))
place(table(1.25, 0.6), (SOFA[0], SOFA[1] - 1.4, F))
place(side_table(), (*on_sofa(-1.55, 0.05), F), (0, 0, SOFA_FACE))
for x, y, turn in ((FIRE_X + 2.35, HY0 + 2.0, 0.75), (FIRE_X - 1.6, HY0 + 2.3, -0.5), (WIN_X + 2.3, 2.7, 2.3), (HX1 - 1.1, HY1 - 1.3, 2.6)):
    place(chair_mesh, (x, y, F), (0, 0, turn))
for x, y in ((HX1 - 0.6, HY1 - 0.6), (HX1 - 0.4, HY0 + 0.55), (-1.6, HY1 - 0.55)):
    place(lamp_mesh, (x, y, F))
    room_lights.append((glow((x, y, F + 1.55), 34, (1.0, 0.62, 0.3), 0.3, 7.0), 34))
CHANDELIERS = [(-2.6, 5.2), (1.3, 4.8)]
for i, (x, y) in enumerate(CHANDELIERS):
    place(chandelier_mesh, (x, y, H_TOP - 2.2))
    room_lights.append((glow((x, y, H_TOP - 2.45), 150, (1.0, 0.66, 0.34), 0.5, 13.0, shadow=i == 0), 150))

# Feuer: Flammenzungen, die je Bild züngeln, und sein Licht
flame_mesh = Mesh()
lathe(flame_mesh, [(0.0, 0.0), (0.16, 0.05), (0.21, 0.2), (0.16, 0.45), (0.07, 0.74), (0.0, 1.0)], (0, 0, 0), 10, 0)
flame_mesh = flame_mesh.build("Flamme", [FIRE], (0,))
flames = []
for i in range(16):
    x = FIRE_X + np.linspace(-0.66, 0.66, 16)[i] + rng.uniform(-0.03, 0.03)
    size = (0.5 + 0.6 * math.cos((x - FIRE_X) * 1.9) ** 2) * rng.uniform(0.7, 1.15)
    ob = place(flame_mesh, (x, HY0 + rng.uniform(0.16, 0.44), F + rng.uniform(0.2, 0.36)))
    ob.visible_shadow = False
    flames.append((ob, size, rng.uniform(0, 6.28), int(rng.integers(5, 12)), int(rng.integers(13, 23))))
haze = Mesh()  # weicher Schein hinter den Zungen, damit das Feuer nicht aus einzelnen Blättern besteht
lathe(haze, [(0.0, 0.0), (0.16, 0.05), (0.21, 0.2), (0.16, 0.45), (0.07, 0.74), (0.0, 1.0)], (0, 0, 0), 16, 0)
haze_ob = place(haze.build("Feuerschein", [FIRE_GLOW], (0,)), (FIRE_X, HY0 + 0.26, F + 0.12), scale=(3.6, 1.0, 0.95))
haze_ob.visible_shadow = False
FIRE_AT = np.array([FIRE_X, HY0 + 0.95, F + 0.62])
fire_light = glow(FIRE_AT, 0, (1.0, 0.4, 0.1), 0.28, 15.0, shadow=True)
fire_fill = glow(FIRE_AT + (0, 0.8, 0.6), 0, (1.0, 0.45, 0.14), 0.8, 9.0)
FIRE_POWER = 460


def animate_fire(f, phase):
    """Das Feuer züngelt mit ganzen Vielfachen der Schleife, so geht sie von selbst nahtlos auf."""
    for ob, size, shift, slow, fast in flames:
        lick = 0.5 + 0.28 * math.sin(slow * phase + shift) + 0.22 * math.sin(fast * phase + 2.3 * shift)
        ob.scale = (size * (0.5 + 0.1 * math.sin(fast * phase + shift)), size * 0.42, size * (0.6 + 0.85 * lick))
        ob.rotation_euler = (0.0, 0.16 * math.sin(slow * phase + 1.7 * shift), 0.0)
        key(ob, "scale", f), key(ob, "rotation_euler", f)
    haze_ob.scale = (3.6, 1.0, 0.95 + 0.1 * math.sin(6 * phase) + 0.06 * math.sin(17 * phase + 1))
    key(haze_ob, "scale", f)
    flicker = 1 + 0.1 * math.sin(7 * phase) + 0.07 * math.sin(13 * phase + 1) + 0.05 * math.sin(22 * phase + 2)
    fire_light.data.energy, fire_fill.data.energy = FIRE_POWER * flicker, 0.25 * FIRE_POWER * (2 - flicker)
    fire_light.location = tuple(FIRE_AT + (0.05 * math.sin(9 * phase), 0, 0.03 * math.sin(11 * phase + 1)))
    key(fire_light.data, "energy", f), key(fire_fill.data, "energy", f), key(fire_light, "location", f)


# ---------------------------------------------------------------- Kamera: Flug um das Schloss, durch das Portal, in die Halle
# Im Querformat sitzt das Paar links der Mitte vor dem Kamin, rechts bleibt die ruhige Westwand für den Gruß, am linken Rand
# steht noch ein Stück des Bogenfensters mit dem Feuerwerk. Im Hochformat zeigen schmale Handys nur die mittleren zwei Drittel der Breite:
# Die Kamera steht dort hinter dem Sofa, Paar und Feuer liegen in der Mitte der unteren Bildhälfte.
CAM_END = ((SOFA[0] + 0.05, 7.6, 2.55), (SOFA[0], HY0, 2.25), 24.0) if tall else ((-4.9, 7.6, 2.2), (-5.2, HY0, 1.75), 26.0)
BLICK = os.environ.get("SCHLOSS_BLICK")
END, AIM_END, LENS = Vector(CAM_END[0]), Vector(CAM_END[1]), CAM_END[2]
POS_KEYS = [(0, (-50.0, 44.0, 46.0)), (30, (-62.0, -16.0, 40.0)), (62, (-30.0, -62.0, 30.0)), (94, (4.0, -52.0, 14.0)), (118, (7.4, -27.0, 4.2)), (138, (6.8, -9.0, 2.5)),
            (ENTER, (6.8, -0.3, 2.3)), (158, (6.75, 2.4, 2.25)), (170, (4.4, 3.9, 2.2)), (186, (2.0, 5.3, 2.15)), (226, (0.6, 7.0, 2.1)), (ARRIVE, tuple(END))]
AIM_KEYS = [(0, (TCX + 3.0, 2.0, 17.0)), (56, (-3.0, 2.0, 11.0)), (98, (5.0, 0.0, 5.5)), (125, (DOOR_X, 0.0, 2.8)), (ENTER, (6.6, 6.0, 2.5)), (162, (2.5, 4.6, 2.6)),
            (GLANCE[0] + 6, (WIN_X + 0.6, HY0, 3.3)), (GLANCE[1] - 4, (WIN_X - 0.2, HY0, 3.4)), (ARRIVE, tuple(AIM_END))]
LENS_KEYS = [(0, 24.0), (70, 24.0), (125, 36.0), (ENTER, 30.0), (170, 22.0), (230, 22.0), (ARRIVE, LENS)]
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
    for x0, x1, y0, y1 in ((-11, 23.5, -6, 15), (-18, -8, -5, 5), (-28.5, -15, 1, 14.5), (-37, -25, -19, 14.5), (-29, 12, -8, 2), (-27, 30, -64, 2)):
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
BIG = (150.5, 12.5, 6.0)
# Takt, Art, Farbe, Richtung, Höhe, Halbmesser
BOMBS = [(78, "chrysantheme", GOLD_FIRE, *BIG), (78, "weide", "gold", BIG[0], BIG[1], BIG[2] * 0.8), (78, "paeonie", PALE, BIG[0], BIG[1], BIG[2] * 0.36),
         (3, "paeonie", "rot", 147.0, 8.5, 3.2), (18, "ring", "tuerkis", 176.0, 17.0, 4.0), (33, "chrysantheme", "silber", 152.5, 16.5, 3.4),
         (48, "paeonie", "gruen", 145.5, 14.0, 3.0), (63, "palme", "orange", 168.0, 12.0, 4.2), (93, "knistern", "silber", 148.0, 9.0, 3.0), (108, "paeonie", "rosa", 151.5, 9.5, 3.4)]
# Sechs Ungeduldige zünden, sobald die Kamera in der Halle zum Fenster schaut: Bild, Art, Farbe, Richtung, Höhe, Halbmesser
FIRST = [(THEME - 7 * BEAT, "paeonie", "gold", 178.0, 13.0, 6.2), (190, "chrysantheme", "rosa", 191.0, 18.5, 6.4), (THEME - 6 * BEAT, "paeonie", "gruen", 166.0, 10.0, 5.0),
         (206, "ring", "violett", 185.0, 21.0, 5.2), (THEME - 5 * BEAT, "chrysantheme", "silber", 173.0, 16.0, 6.6), (220, "paeonie", "rot", 196.0, 10.5, 5.0)]
# Rundum feiern auch die Nachbarn: kleine Bomben fern über den Bäumen, während die Kamera um das Schloss fliegt. Bild, Art, Farbe, Ort, Halbmesser
FAR_FIRE = [(8, "paeonie", "rot", (250.0, 60.0, 62.0), 17.0), (26, "chrysantheme", "gold", (220.0, 180.0, 66.0), 18.0), (44, "paeonie", "gruen", (120.0, 280.0, 70.0), 17.0),
            (60, "ring", "tuerkis", (10.0, 330.0, 74.0), 17.0), (76, "paeonie", "violett", (-130.0, 300.0, 72.0), 18.0), (94, "chrysantheme", "silber", (90.0, 300.0, 80.0), 19.0)]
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
          spot((-17.0, -10.0, 0.3), (-27.0, -6.0, 5.0), 2600, FLOOD, 80, reach=40), spot((-34.0, -32.0, 0.3), (-31.0, -17.0, 7.0), 4200, FLOOD, 60, reach=50),
          spot((-52.0, 2.0, 0.3), (-35.0, -2.0, 6.0), 5000, FLOOD, 70, reach=60), spot((-38.0, -14.0, 0.3), (TCX, TCY, 22.0), 14000, FLOOD, 40, reach=90),
          spot((-6.0, 36.0, 0.3), (-2.0, 13.0, 10.0), 9000, FLOOD, 62, reach=70), spot((34.0, 22.0, 0.3), (21.5, 8.0, 8.0), 5000, FLOOD, 60, reach=60),
          spot((FOUNTAIN[0] + 4.5, FOUNTAIN[1] - 2.0, 0.4), (FOUNTAIN[0], FOUNTAIN[1], 2.4), 420, (0.75, 0.86, 1.0), 70, reach=14)]
for light in floods:
    light.data.use_shadow = not DRAFT
# Das Licht des Feuerwerks fällt durch das Bogenfenster schräg in die Halle bis zum Sofa und zeichnet die Sprossen auf den
# Boden. Draußen streift es den Schnee, ein zweites ohne harte Kante hellt die Dächer auf.
FIRE_LIGHT = 2.4
fire_rim = sun("Feuerwerkslicht", -toward(136, 14), (1, 1, 1), 0.0, 0.05)
fire_soft = sun("Feuerwerksschimmer", -toward(FIRE_AZ, 40), (1, 1, 1), 0.0, 0.6)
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

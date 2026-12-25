"""Baut und rendert den Kartenfilm "Mondnacht": Ein Rentierschlitten zieht vor dem Vollmond vorbei, und wo sein
Sternenstaub niedersinkt, gehen in einem verschneiten Dorf die Lichter an.

Aufruf und Bausteine siehe bausteine.py.
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bausteine import *  # noqa: E402,F403  bringt auch bpy, math, np und Vector mit

rng = np.random.default_rng(5)
random.seed(5)
tall = opt.format == "tall"
UP, X, Y = np.array([0, 0, 1.0]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0])

# ---------------------------------------------------------------- Zeitplan und Kamera
FLIGHT = 250  # Bilder, bis die Kamera steht
WAVE_FROM, WAVE_TAKES = 182, 98  # die Lichterwelle läuft vom Tal herauf bis zu Fuchs und Hase


def toward(azimuth, elevation, distance=1.0):
    return Vector((math.sin(azimuth) * math.cos(elevation), math.cos(azimuth) * math.cos(elevation), math.sin(elevation))) * distance


EYE = Vector((0.0, -13.0, 1.75))  # von hier aus ist der Himmel eingerichtet
MOON_AT = EYE + toward(0, math.radians(8.5), 2000)
MOON_RADIUS = 2000 * math.tan(math.radians(4.5))
END = Vector((0.0, -12.5, 1.3)) if tall else Vector((0.4, -12.0, 1.3))  # auf Augenhöhe von Fuchs und Hase
# Im Querformat steht der Gruß rechts, also rücken Mond, Straße und das Paar ins linke Drittel.
AIM_END = END + toward(0 if tall else math.radians(14.2), math.radians(11 if tall else 10), 600)
# Zeit (0 bis 1), Position. Erst über den Dächern mit langer Brennweite am Mond, dann hinab auf die Straße.
KEYS = [(0.0, (-2.0, -66, 8.5)), (0.34, (-1.8, -61, 8.1)), (0.62, (-1.0, -41, 5.0)), (0.83, (-0.2, -24, 2.7)), (1.0, tuple(END))]
LENS_START, LENS_END = 85, 27
PAIR_Y = -4.0


def road_x(y):
    """Die Straße läuft bei der Kamera gerade und schwingt dann ins Tal hinab."""
    y = np.asarray(y, float)
    return 5.0 * smooth(18, 95, y) * np.sin((y - 18) / 46)


def wave(y):
    """Wann das Licht an dieser Stelle ankommt (0 bis 1): zuerst im Tal, zuletzt vorn."""
    return float(np.interp(y, [-14, 70, 110, 280], [0.8, 0.22, 0.12, 0.0]))


# ---------------------------------------------------------------- Gelände
def ground(x, y):
    """Höhe des Schnees: Die Straße fällt ins Tal, dahinter steigt ein bewaldeter Kamm, über dem der Mond steht."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    off = np.abs(x - road_x(y))
    slope = -13.5 * smooth(-30, 250, y)
    sides = 30 * smooth(40, 260, np.abs(x)) ** 1.25
    crest = 0.72 + 0.2 * np.sin(x * 0.006 + 1.3) + 0.1 * np.sin(x * 0.017 + 0.5)
    far = 64 * smooth(250, 640, y) ** 1.15 * crest
    waves = (1.0 * np.sin(x * 0.07 + 1) * np.sin(y * 0.05) + 0.35 * np.sin(x * 0.21) * np.cos(y * 0.17)) * smooth(5, 26, off)
    bank = 0.22 * smooth(2.3, 3.0, off) * smooth(7.5, 4.0, off)
    ruts = -0.05 * np.exp(-((off - 0.7) / 0.2) ** 2) * (1 + 0.3 * np.sin(y * 0.9))
    small = 0.05 * np.sin(x * 1.7 + 0.4 * y) * np.sin(y * 1.3 + 1) * smooth(1.6, 3.0, off)
    return slope + sides + far + waves + bank + ruts + small


gx = np.concatenate([np.linspace(-640, -44, 60), np.linspace(-42, 42, 253), np.linspace(44, 640, 60)])
gy = np.concatenate([np.linspace(-140, -32, 30), np.linspace(-31, 90, 300), np.linspace(91, 270, 120), np.linspace(274, 900, 110)])
GX, GY = np.meshgrid(gx, gy)
terrain = Mesh()
idx = np.arange(GX.size).reshape(GX.shape)
terrain.add(np.stack([GX, GY, ground(GX, GY)], -1), np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4))
place(terrain.build("Boden", [SNOW], (0,)))


# ---------------------------------------------------------------- Materialien, die mit der Lichterwelle angehen
def calc(n, l, op, *values):
    node = n.new("ShaderNodeMath")
    node.operation = op
    for socket, value in zip(node.inputs, values):
        if isinstance(value, (int, float)):
            socket.default_value = value
        else:
            l.new(value, socket)
    return node.outputs[0]


def ramp(n, l, value, lo, hi, curve="SMOOTHSTEP"):
    node = n.new("ShaderNodeMapRange")
    node.interpolation_type = curve
    node.inputs["From Min"].default_value, node.inputs["From Max"].default_value = lo, hi
    l.new(value, node.inputs[0])
    return node.outputs[0]


GLOWS = []


def glow(name, color, strength, flicker=0.25, speed=3, base=(0.02, 0.02, 0.03), rough=0.5):
    """Leuchtet auf, sobald der Knoten "Zeit" das Attribut "an" des Punktes erreicht, und flackert danach leise.

    speed ist die Zahl der Flackerperioden je Schleife und muss ganz sein, damit die Schleife nahtlos bleibt.
    """
    mat, n, l, bsdf = material(name)
    bsdf.inputs["Base Color"].default_value = (*base, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Emission Color"].default_value = (*color, 1)
    on = n.new("ShaderNodeAttribute")
    on.attribute_name = "an"
    time, phase = n.new("ShaderNodeValue"), n.new("ShaderNodeValue")
    time.name, phase.name = "Zeit", "Phase"
    rise = calc(n, l, "MULTIPLY", ramp(n, l, calc(n, l, "SUBTRACT", time.outputs[0], on.outputs["Fac"]), 0.0, 0.1), strength)
    angle = calc(n, l, "ADD", calc(n, l, "MULTIPLY", on.outputs["Fac"], 977.0), calc(n, l, "MULTIPLY", phase.outputs[0], float(speed)))
    wobble = calc(n, l, "MULTIPLY_ADD", calc(n, l, "SINE", angle), flicker, 1 - 0.7 * flicker)
    l.new(calc(n, l, "MULTIPLY", rise, wobble), bsdf.inputs["Emission Strength"])
    GLOWS.append(mat)
    return mat


def dust(name, color, strength):
    """Funken, die bei "geboren" (Bild) erscheinen, "dauer" Bilder lang glimmen und dann verlöschen."""
    mat, n, l, bsdf = material(name)
    bsdf.inputs["Base Color"].default_value = (0, 0, 0, 1)
    bsdf.inputs["Emission Color"].default_value = (*color, 1)
    born, life = n.new("ShaderNodeAttribute"), n.new("ShaderNodeAttribute")
    born.attribute_name, life.attribute_name = "geboren", "dauer"
    frame = n.new("ShaderNodeValue")
    frame.name = "Bild"
    age = calc(n, l, "DIVIDE", calc(n, l, "SUBTRACT", frame.outputs[0], born.outputs["Fac"]), life.outputs["Fac"])
    shine = calc(n, l, "MULTIPLY", ramp(n, l, age, 0.0, 0.12), calc(n, l, "SUBTRACT", 1.0, ramp(n, l, age, 0.35, 1.0)))
    twinkle = calc(n, l, "MULTIPLY_ADD", calc(n, l, "SINE", calc(n, l, "MULTIPLY_ADD", frame.outputs[0], 0.7, calc(n, l, "MULTIPLY", born.outputs["Fac"], 37.7))), 0.4, 0.6)
    l.new(calc(n, l, "MULTIPLY", calc(n, l, "MULTIPLY", shine, twinkle), strength), bsdf.inputs["Emission Strength"])
    # Mit dem Glimmen löst sich auch der Funke auf, sonst bliebe am Ende ein dunkles Korn am Himmel stehen.
    alive = calc(n, l, "MULTIPLY", calc(n, l, "GREATER_THAN", age, 0.0), calc(n, l, "LESS_THAN", age, 1.0))
    l.new(calc(n, l, "MULTIPLY", alive, ramp(n, l, shine, 0.0, 0.3)), bsdf.inputs["Alpha"])
    bsdf.inputs["Specular IOR Level"].default_value = 0
    return mat


class Glow(Mesh):
    """Netz, dessen Punkte sich merken, wann sie aufleuchten (Attribut "an", gesetzt über on)."""

    def __init__(self):
        super().__init__()
        self.on, self.times = 0.0, []

    def add(self, verts, faces, mat=0):
        before = self.count
        super().add(verts, faces, mat)
        self.times += [self.on] * (self.count - before)

    def build(self, name, mats, smooth_mats=()):
        me = super().build(name, mats, smooth_mats)
        me.attributes.new("an", "FLOAT", "POINT").data.foreach_set("value", self.times)
        return me


def logs(name, dark, light, per_meter=4.2):
    """Wand aus liegenden Balken: das Holz von bausteine.snowy, dazu Fugen als Relief."""
    mat = snowy(name, dark, light, 1.0, 1.3, 2.2, bump=0.5, stretch=(0.5, 0.5, 6))
    n, l = mat.node_tree.nodes, mat.node_tree.links
    bsdf = n["Principled BSDF"]
    coord, sep = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ")
    l.new(coord.outputs["Object"], sep.inputs[0])
    groove = ramp(n, l, calc(n, l, "FRACT", calc(n, l, "MULTIPLY", sep.outputs["Z"], per_meter)), 0.0, 0.16)
    bump = n.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.7, 0.04
    l.new(groove, bump.inputs["Height"])
    l.new(bsdf.inputs["Normal"].links[0].from_socket, bump.inputs["Normal"])
    l.new(bump.outputs[0], bsdf.inputs["Normal"])
    return mat


WOODS = [logs("Holz honig", (0.09, 0.04, 0.015), (0.3, 0.15, 0.06)), logs("Holz rot", (0.1, 0.03, 0.02), (0.28, 0.1, 0.06)),
         logs("Holz dunkel", (0.035, 0.02, 0.012), (0.14, 0.07, 0.035))]
SHUTTERS = [plain("Laden grün", (0.03, 0.13, 0.06), 0.6), plain("Laden rot", (0.3, 0.025, 0.03), 0.6), plain("Laden blau", (0.05, 0.11, 0.24), 0.6)]
ROOF = snowy("Schindeln", (0.03, 0.02, 0.02), (0.1, 0.06, 0.05), 1.0, 1.3, 3, bump=0.6)
STONE = snowy("Feldstein", (0.08, 0.08, 0.09), (0.27, 0.26, 0.25), 1.0, 1.3, 4.5, bump=1.0)
BRICK = snowy("Ziegel", (0.18, 0.05, 0.03), (0.36, 0.12, 0.07), 1.0, 1.3, 7, bump=0.8)
TRIM = snowy("Rahmen", (0.5, 0.46, 0.38), (0.66, 0.62, 0.52), 1.0, 1.3, 2, bump=0.1)
RAIL = snowy("Zaunholz", (0.06, 0.035, 0.02), (0.2, 0.11, 0.06), 1.0, 1.3, 3, bump=0.5)
POST = snowy("Gusseisen", (0.02, 0.02, 0.022), (0.05, 0.05, 0.055), 1.0, 1.3, 6)
GREEN = snowy("Girlande", (0.012, 0.05, 0.028), (0.045, 0.14, 0.06), 1.15, 1.7, 9)
DOOR = plain("Tür", (0.2, 0.03, 0.025), 0.5)
BOW = plain("Schleife", (0.6, 0.012, 0.025), 0.5, sheen=0.4)
ICE = plain("Eiszapfen", (0.72, 0.84, 0.96), 0.12)
PANE = glow("Fenster", (1.0, 0.55, 0.16), 3.6, 0.06, 2, base=(0.015, 0.025, 0.055), rough=0.15)
CURTAIN = glow("Vorhang", (0.95, 0.27, 0.06), 1.0, 0.05, 2, base=(0.03, 0.02, 0.03))
BULB = glow("Lichterkette", (1.0, 0.6, 0.24), 30, 0.3, 3, base=(0.2, 0.15, 0.1))
WICK = glow("Flamme", (1.0, 0.55, 0.18), 34, 0.25, 5)
LAMPGLASS = glow("Laternenglas", (1.0, 0.45, 0.12), 6.5, 0.18, 5, base=(0.05, 0.06, 0.09), rough=0.2)
STARLIGHT = glow("Sterne", (0.8, 0.88, 1.0), 26, 0.4, 2)
M = dict(wood=0, stone=1, roof=2, snow=3, pane=4, trim=5, shutter=6, bulb=7, green=8, bow=9, door=10, curtain=11, ice=12, brick=13, iron=14, glass=15, wick=16, post=17)
SMOOTH = (M["snow"], M["bulb"], M["green"], M["bow"], M["wick"], M["post"])
CUBE = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]


def village_materials(wood=0, shutter=0):
    return [WOODS[wood], STONE, ROOF, SNOW, PANE, TRIM, SHUTTERS[shutter], BULB, GREEN, BOW, DOOR, CURTAIN, ICE, BRICK, IRON, LAMPGLASS, WICK, POST]


# ---------------------------------------------------------------- Häuser
def block(out, x, y, z, mat):
    out.add([(a, b, c) for a in x for b in y for c in z], CUBE, mat)


def balls(out, centers, radius, mat=0, seg=6):
    for c in np.asarray(centers, float).reshape(-1, 3):
        ball(out, c, radius, mat, seg)


def shell(out, top, bottom, mat):
    """Geschlossener Körper zwischen zwei Gittern gleicher Form (Zeilen, Spalten, 3)."""
    rows, cols = top.shape[:2]
    grid = np.arange(rows * cols).reshape(rows, cols)
    quads = np.stack([grid[:-1, :-1], grid[1:, :-1], grid[1:, 1:], grid[:-1, 1:]], -1).reshape(-1, 4)
    rim = np.concatenate([grid[0, :-1], grid[:-1, -1], grid[-1, :0:-1], grid[:0:-1, 0]])
    nxt, low = np.roll(rim, -1), rows * cols
    out.add(np.concatenate([top.reshape(-1, 3), bottom.reshape(-1, 3)]),
            np.concatenate([quads, quads[:, ::-1] + low, np.stack([rim, nxt, nxt + low, rim + low], -1)]), mat)


class Side:
    """Eine Hauswand: u quer, v nach oben, n nach außen."""

    def __init__(self, org, right):
        self.org, self.right = np.asarray(org, float), np.asarray(right, float)
        self.normal = np.cross(self.right, UP)

    def at(self, u, v, n=0.0):
        return self.org + self.right * u + UP * v + self.normal * n

    def slab(self, out, u, v, n, mat):
        out.add([self.at(a, b, c) for a in u for b in v for c in n], CUBE, mat)


def window(out, side, u, v, ww, wh, shutters=True):
    """Sprossenfenster mit Sims und halb zugezogenen Vorhängen."""
    l, r, b, t = u - ww / 2, u + ww / 2, v - wh / 2, v + wh / 2
    side.slab(out, (l, r), (b, t), (0.0, 0.02), M["pane"])
    fold = ww * 0.38
    out.add([side.at(l, t, 0.03), side.at(l, b + 0.1, 0.03), side.at(l + fold, t, 0.03)], [[0, 1, 2]], M["curtain"])
    out.add([side.at(r, t, 0.03), side.at(r - fold, t, 0.03), side.at(r, b + 0.1, 0.03)], [[0, 1, 2]], M["curtain"])
    for u0, u1, v0, v1 in ((l - 0.08, l, b - 0.08, t + 0.08), (r, r + 0.08, b - 0.08, t + 0.08), (l, r, t, t + 0.08), (l, r, b - 0.08, b)):
        side.slab(out, (u0, u1), (v0, v1), (0.0, 0.08), M["trim"])
    side.slab(out, (u - 0.022, u + 0.022), (b, t), (0.02, 0.055), M["trim"])
    side.slab(out, (l, r), (b + wh * 0.6 - 0.02, b + wh * 0.6 + 0.02), (0.02, 0.055), M["trim"])
    side.slab(out, (l - 0.14, r + 0.14), (b - 0.15, b - 0.08), (0.0, 0.24), M["trim"])
    if shutters:
        for sign in (-1, 1):
            mid = u + sign * (ww / 2 + 0.1 + ww * 0.23)
            side.slab(out, (mid - ww * 0.23, mid + ww * 0.23), (b - 0.04, t + 0.04), (0.0, 0.045), M["shutter"])


def cottage(seed, w, d, wall, pitch, ridge, on):
    """Blockhaus mit der Vorderseite bei -y und steilem Dach unter dickem Schnee. ridge "y" stellt den Giebel nach vorn.

    Fenster, Lichterkette und Türlaterne gehen um den Zeitpunkt on herum an. Liefert das Netz und die Stellen
    für Lampen als (Ort, Stärke, Reichweite, Zeitpunkt).
    """
    r = np.random.default_rng(seed)
    out, lights = Glow(), []
    sides = {"front": (Side((0, -d / 2, 0), X), w), "right": (Side((w / 2, 0, 0), Y), d), "back": (Side((0, d / 2, 0), -X), w),
             "left": (Side((-w / 2, 0, 0), -Y), d)}
    block(out, (-w / 2, w / 2), (-d / 2, d / 2), (-2.0, wall), M["wood"])
    block(out, (-w / 2 - 0.06, w / 2 + 0.06), (-d / 2 - 0.06, d / 2 + 0.06), (-2.0, 0.4), M["stone"])

    # Dach: s läuft vom First (0) zur Traufe (1), t entlang des Firsts von -1 bis 1
    across, along = (X, Y) if ridge == "y" else (Y, -X)
    span, length = (w / 2, d / 2) if ridge == "y" else (d / 2, w / 2)
    angle = math.radians(pitch)
    eave, verge, rise = 0.6, 0.65, span * math.tan(angle)

    def roof(sign, s, t):
        reach = (span + eave) * np.asarray(s, float)[..., None]
        return across * sign * reach + along * np.asarray(t, float)[..., None] * (length + verge) + UP * (wall + 0.1 + rise - reach * math.tan(angle))

    for sign in (-1, 1):
        S, T = np.meshgrid([0.0, 1.0], [-1.0, 1.0], indexing="ij")
        deck = roof(sign, S, T)
        shell(out, deck, deck - UP * 0.16, M["roof"])
        S, T = np.meshgrid(np.linspace(0, 1.04, 10), np.linspace(-1.02, 1.02, 17), indexing="ij")
        rounded = np.sqrt(np.clip((1.04 - S) / 0.16, 0, 1)) * np.sqrt(np.clip((1.02 - np.abs(T)) / 0.08, 0, 1))
        drift = 0.32 + 0.09 * np.sin(T * 5 + seed) * np.cos(S * 4 + seed * 0.7) + r.normal(0, 0.02, S.shape) * smooth(0, 0.2, S)
        lean = smooth(0, 0.25, S)[..., None]
        normal = across * sign * math.sin(angle) + UP * math.cos(angle)
        base = roof(sign, S, T)
        shell(out, base + (UP * (1 - lean) + normal * lean) * (drift * rounded)[..., None], base, M["snow"])
        # Lichterkette an Traufe und Giebelkanten, jede Birne geht einen Hauch später an
        count = int((length + verge) * 2 / 0.3)
        spots = [roof(sign, np.full(count, 1.0), np.linspace(-1, 1, count)) - UP * 0.24]
        for end in (-1, 1):
            count = int((span + eave) / math.cos(angle) / 0.3)
            spots.append(roof(sign, np.linspace(0.03, 0.97, count), np.full(count, end)) - UP * 0.26 + along * end * 0.03)
        for p in np.concatenate(spots):
            out.on = on + r.uniform(0.0, 0.1)
            ball(out, p, 0.04, M["bulb"], 6)
        out.on = on
        for t in np.arange(-0.96, 0.96, 0.4 / (length + verge)):
            if r.random() < 0.55:
                tip = roof(sign, 1.03, t + r.uniform(-0.01, 0.01))[0] - UP * 0.16
                tube(out, [tip, tip - UP * r.uniform(0.15, 0.5)], [0.03, 0.003], 5, M["ice"])

    gables = ("front", "back") if ridge == "y" else ("left", "right")
    for name in gables:
        side, width = sides[name]
        out.add([side.at(-width / 2, wall), side.at(width / 2, wall), side.at(0, wall + rise)], [[0, 1, 2]], M["wood"])
        if rise > 2.3:
            out.on = on + r.uniform(0.02, 0.12)
            window(out, side, 0, wall + 0.95, 0.75, 0.85, shutters=False)

    # Schornstein
    at = across * span * 0.4 + along * length * 0.3
    top = wall + rise * 0.6 + 1.3
    block(out, (at[0] - 0.34, at[0] + 0.34), (at[1] - 0.34, at[1] + 0.34), (wall, top), M["brick"])
    block(out, (at[0] - 0.42, at[0] + 0.42), (at[1] - 0.42, at[1] + 0.42), (top, top + 0.1), M["brick"])
    ball(out, (at[0], at[1], top + 0.12), (0.44, 0.44, 0.16), M["snow"], 10)

    for name, (side, width) in sides.items():
        front = name == "front"
        count = max(2, round(width / 2.6)) if name != "back" else 1
        us = [-width / 2 + width * (k + 0.5) / count for k in range(count)]
        door_at = count // 2 if front else -1
        lit = 0
        for k, u in enumerate(us):
            if k == door_at:
                continue
            dark = r.random() < (0.1 if front else 0.3)
            out.on = 9.0 if dark else on + r.uniform(0.0, 0.12)
            lit += not dark
            window(out, side, u, 1.55, 0.95, 1.2)
        out.on = on
        if front:
            u = us[door_at]
            side.slab(out, (u - 0.48, u + 0.48), (0.0, 2.0), (-0.02, 0.03), M["door"])
            for u0, u1, v0, v1 in ((u - 0.6, u - 0.48, 0, 2.12), (u + 0.48, u + 0.6, 0, 2.12), (u - 0.48, u + 0.48, 2.0, 2.12)):
                side.slab(out, (u0, u1), (v0, v1), (0.0, 0.09), M["trim"])
            side.slab(out, (u - 0.95, u + 0.95), (-0.5, 0.12), (0.0, 0.9), M["stone"])
            # Vordach mit Schneehaube
            side.slab(out, (u - 1.0, u + 1.0), (2.38, 2.46), (0.0, 0.95), M["roof"])
            ball(out, side.at(u, 2.5, 0.48), tuple(0.16 + 0.82 * abs(c) for c in side.right * 1.0 + side.normal * 0.36), M["snow"], 10)
            for su in (-0.9, 0.9):
                side.slab(out, (u + su - 0.05, u + su + 0.05), (0.1, 2.38), (0.8, 0.9), M["roof"])
            ring = np.array([side.at(u + 0.24 * math.cos(a), 1.42 + 0.24 * math.sin(a), 0.1) for a in np.linspace(0, 2 * math.pi, 15)[:-1]])
            balls(out, ring, 0.075, M["green"], 8)
            balls(out, [side.at(u, 1.17, 0.17), side.at(u - 0.08, 1.1, 0.17), side.at(u + 0.08, 1.1, 0.17)], 0.055, M["bow"], 6)
            balls(out, ring[1::3] + side.normal * 0.07, 0.022, M["bulb"], 6)
            side.slab(out, (u + 0.78, u + 0.94), (1.66, 1.94), (0.1, 0.26), M["glass"])
            side.slab(out, (u + 0.75, u + 0.97), (1.94, 1.99), (0.07, 0.29), M["iron"])
            lights.append((side.at(u + 0.86, 1.8, 0.45), 60, 9, on))
        if lit:
            lights.append((side.at(0, 1.3, 1.0), 70 if front else 50, 8, on + 0.05))
    return out, lights


houses, lamps = [], []  # (x, y, Radius) für Abstände, (Lampe, Stärke, Zeitpunkt) für die Lichterwelle


def switch(loc, energy, on, radius=0.5, reach=0, shadow=False, color=(1, 0.56, 0.22)):
    light = lamp(tuple(loc), 0, color, radius, reach)
    light.data.use_shadow = shadow
    lamps.append((light, energy, on))
    return light


def put(built, x, y, turn, wood=0, shutter=0, lit=1.0, radius=7.5):
    """Stellt ein Haus hin. turn dreht die Vorderseite: 0 schaut zur Kamera, 90° nach rechts auf die Straße."""
    out, lights = built
    mesh = out.build("Haus", village_materials(wood, shutter), SMOOTH) if isinstance(out, Glow) else out
    z = float(ground(x, y)) - 0.1
    place(mesh, (x, y, z), (0, 0, turn))
    rot = np.array(Matrix.Rotation(turn, 3, "Z"))
    for p, energy, reach, on in lights:
        if lit:
            switch(rot @ p + np.array([x, y, z]), energy * lit, on, reach=reach)
    houses.append((x, y, radius))
    return mesh


# An der Straße: links und rechts im Wechsel, die Vorderseiten leicht zur Kamera gedreht
STREET = [(-10.8, -3.5, 68, 7.5, 8.5, 2.8, 48, "y", 0, 0), (11.6, 6.0, -66, 9.0, 7.4, 2.7, 44, "x", 1, 1), (-11.2, 14.0, 74, 8.6, 7.0, 2.7, 45, "x", 2, 2),
          (9.8, 24.5, -72, 7.2, 8.0, 2.9, 49, "y", 0, 0), (-9.6, 31.0, 80, 7.0, 8.0, 2.8, 47, "y", 1, 2), (9.8, 43.0, -78, 8.8, 7.0, 2.7, 44, "x", 2, 1),
          (-9.4, 49.0, 84, 8.4, 7.2, 2.7, 46, "x", 0, 1), (9.6, 61.0, -80, 7.4, 8.0, 2.8, 48, "y", 1, 0), (-9.8, 66.0, 86, 7.2, 8.0, 2.8, 48, "y", 2, 0),
          (10.0, 79.0, -84, 8.6, 7.0, 2.7, 45, "x", 0, 2), (-10.2, 84.0, 88, 8.4, 7.0, 2.7, 45, "x", 1, 1)]
for i, (off, y, turn, w, d, wall, pitch, ridge, wood, shutter) in enumerate(STREET):
    put(cottage(40 + i, w, d, wall, pitch, ridge, wave(y)), float(road_x(y)) + off, y, math.radians(turn), wood, shutter)
# Das Dorf im Tal: drei Bauformen, die in drei Schüben aufleuchten
FAR = [(cottage(70 + i, w, d, 2.7, pitch, ridge, on)[0].build(f"Haus fern {i}", village_materials(i, i), SMOOTH), [])
       for i, (w, d, pitch, ridge, on) in enumerate(((7.5, 8.5, 48, "y", 0.02), (9.0, 7.2, 44, "x", 0.07), (7.0, 8.0, 47, "y", 0.12)))]
for _ in range(900):
    y = rng.uniform(102, 285)
    x = float(road_x(y)) + rng.uniform(-90, 90) * (0.45 + 0.55 * float(smooth(100, 200, y)))
    if abs(x - road_x(y)) < 7.5 or any(math.hypot(x - a, y - b) < 15 for a, b, _ in houses):
        continue
    put(FAR[len(houses) % 3], x, y, rng.uniform(-math.pi, math.pi))
    if len(houses) >= 11 + 38:
        break
for _ in range(9):
    x, y, _ = houses[11 + int(rng.integers(0, len(houses) - 11))]
    switch((x + 6, y - 6, float(ground(x, y)) + 6), 900, 0.06, radius=2.0, reach=45)
print("Häuser:", len(houses))


# ---------------------------------------------------------------- Laternen, Zäune, Schmuck
street = Glow()


def bow(out, at, size=1.0):
    """Rote Schleife, die zur Kamera schaut."""
    at = np.asarray(at, float)
    for sign in (-1, 1):
        ball(out, at + np.array([sign * 0.17, 0, 0.04]) * size, (0.17 * size, 0.05 * size, 0.11 * size), M["bow"], 10)
        tube(out, [at, at + np.array([sign * 0.09, -0.02, -0.2]) * size, at + np.array([sign * 0.15, -0.02, -0.42]) * size], [0.05 * size, 0.045 * size, 0.03 * size], 6, M["bow"], steps=3)
    ball(out, at, 0.065 * size, M["bow"], 8)


def street_lantern(x, y, on, energy=600, shadow=False):
    """Laterne mit Schneehaube, der Pfahl ist mit Tannengrün und Lichtern umwunden."""
    z, h = float(ground(x, y)), 3.05
    base = np.array([x, y, z])
    street.on = on
    tube(street, [base - UP * 0.3, base + UP * 0.4, base + UP * 0.5, base + UP * h], [0.11, 0.09, 0.055, 0.045], 8, M["post"])
    for dz in (0.45, h - 0.05):
        ball(street, base + UP * dz, (0.085, 0.085, 0.045), M["post"], 8)
    tube(street, [base + UP * (h - 0.3) - X * 0.3, base + UP * (h - 0.3) + X * 0.3], [0.02, 0.02], 5, M["post"])
    # Kopf: Glas, das sich nach oben weitet, darüber ein Dach mit Schnee
    tube(street, [base + UP * h, base + UP * (h + 0.44)], [0.15, 0.23], 4, M["glass"])
    ball(street, base + UP * (h + 0.2), (0.045, 0.045, 0.1), M["wick"], 8)
    for a in np.arange(4) * math.pi / 2:
        tube(street, [base + UP * h + np.array([math.cos(a), math.sin(a), 0]) * 0.15, base + UP * (h + 0.44) + np.array([math.cos(a), math.sin(a), 0]) * 0.23], [0.014] * 2, 4, M["post"])
    tube(street, [base + UP * (h + 0.44), base + UP * (h + 0.7)], [0.31, 0.03], 4, M["post"])
    ball(street, base + UP * (h + 0.6), (0.24, 0.24, 0.1), M["snow"], 10)
    ball(street, base + UP * (h + 0.75), 0.04, M["post"], 6)
    # Girlande
    turns = np.linspace(0, 1, 44)
    spiral = base + np.stack([0.1 * np.cos(turns * 19), 0.1 * np.sin(turns * 19), 0.55 + turns * (h - 1.0)], -1)
    balls(street, spiral, 0.07, M["green"], 6)
    for p in spiral[2::4]:
        street.on = on + rng.uniform(0.0, 0.08)
        ball(street, p + (p - base) * np.array([0.9, 0.9, 0]), 0.026, M["bulb"], 6)
    street.on = on
    bow(street, base + np.array([0, -0.13, 2.05]), 1.15)
    switch(base + UP * (h + 0.25), energy, on, radius=0.2, reach=20, shadow=shadow)


for i, y in enumerate((-1, 5, 12, 19, 26, 33, 41, 49, 58, 67, 77, 88, 101, 116)):
    street_lantern(float(road_x(y)) + (3.3 if i % 2 == 0 else -3.3), y, wave(y) + 0.03, shadow=i < 4)

# Lattenzäune mit Schneehauben
for sign, runs in ((-1, ((-14, -9), (3, 9), (21, 26), (37, 44), (56, 61))), (1, ((-6.5, -1), (12, 19), (30, 37), (49, 56), (68, 74)))):
    for y0, y1 in runs:
        posts = [(float(road_x(y)) + sign * 4.9, y) for y in np.arange(y0, y1 + 0.1, 1.45)]
        for x, y in posts:
            z = float(ground(x, y))
            block(street, (x - 0.06, x + 0.06), (y - 0.06, y + 0.06), (z - 0.3, z + 0.95), M["wood"])
            ball(street, (x, y, z + 0.97), (0.12, 0.12, 0.08), M["snow"], 8)
        for a, b in zip(posts[:-1], posts[1:]):
            for height in (0.36, 0.7):
                tube(street, [(*a, float(ground(*a)) + height), (*b, float(ground(*b)) + height)], [0.04] * 2, 5, M["wood"])
place(street.build("Straße", village_materials(2), SMOOTH))


# Kleine Laternen im Schnee neben dem Paar, sie gehen als letzte an
def little_lantern(x, y, on, energy=34):
    me = lantern_mesh.copy()
    me.materials[1], me.materials[2] = WICK, LAMPGLASS
    me.attributes.new("an", "FLOAT", "POINT").data.foreach_set("value", [on] * len(me.vertices))
    z = float(ground(x, y))
    place(me, (x, y, z - 0.02), (0, 0, x)).visible_shadow = False
    switch((x, y, z + 0.22), energy, on, radius=0.12)


little_lantern(-1.55, PAIR_Y - 0.5, 0.84)
little_lantern(1.5, PAIR_Y + 0.7, 0.88)

# ---------------------------------------------------------------- Wald
far_firs = [fir(10, 15, 9, 7, 0, 0.75, seed=i).build(f"Tanne fern {i}", [NEEDLE, SNOW, BARK], (1, 2)) for i in range(4)]
near_firs = [fir(10, 24, 11, 13, 9, 0.8, seed=20 + i).build(f"Tanne nah {i}", [NEEDLE, SNOW, BARK], (1, 2)) for i in range(3)]


def free(x, y, margin):
    if abs(x - road_x(y)) < 6.5 + margin and y < 300:
        return False
    return not any(math.hypot(x - a, y - b) < rad + margin for a, b, rad in houses)


spots, cells = [], {}
for _ in range(70000):
    x, y = rng.uniform(-620, 620), rng.uniform(-70, 880)
    if not -32 < math.degrees(math.atan2(x, y + 12)) < 60 and abs(math.degrees(math.atan2(x + 2, y + 66))) > 20:
        continue  # weder vom Ende noch vom Anfang des Flugs aus im Bild
    side = abs(x - float(road_x(y)))
    wooded = max(float(smooth(34, 80, side)) * (0.25 + 0.75 * float(smooth(70, 150, side))), float(smooth(262, 300, y))) + 0.03
    if 95 < y < 290 and side < 95:
        wooded = 0.06
    size = rng.uniform(0.8, 1.5) * (1.0 if rng.random() > 0.2 else 0.55)
    if rng.random() > wooded or not free(x, y, 2.6 * size):
        continue
    gap = 4.2 if y < 300 else 6.0
    c = (int(x // 8), int(y // 8))
    if any(math.hypot(x - a, y - b) < gap for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b in cells.get((c[0] + i, c[1] + j), [])):
        continue
    cells.setdefault(c, []).append((x, y))
    spots.append((x, y, size))
for x, y, size in spots:
    # Die Tannen auf dem Kamm stehen im Film groß vor dem Mond und brauchen deshalb Nadeln.
    close = abs(x) < 95 and 500 < y < 720
    place(random.choice(near_firs if close else far_firs), (x, y, float(ground(x, y)) - 0.25), (rng.normal(0, 0.025), rng.normal(0, 0.025), rng.uniform(0, 6.28)),
          (size * 0.92, size * 0.92, size * rng.uniform(0.95, 1.25)))
print("Tannen:", len(spots))
# Tannen mit Nadeln an der Straße und zwischen den Häusern
for x, y, size in ((-7.6, -8.0, 1.05), (13.5, -10.0, 1.2), (-17, 5, 1.1), (18.5, -3, 1.0), (-16.5, 23, 1.2), (17, 15, 0.9), (16, 33, 1.1), (-15.5, 40, 1.0),
                   (-6.2, 22.5, 0.45), (15.5, 52, 1.1), (-15, 58, 0.95), (6.4, 34.0, 0.4), (-15, 75, 1.1), (16, 70, 1.0), (-22, -12, 1.3), (24, -14, 1.2)):
    x += float(road_x(y))
    place(random.choice(near_firs), (x, y, float(ground(x, y)) - 0.2), (0, 0, rng.uniform(0, 6.28)), size)

# Zwei geschmückte Tannen in den Vorgärten
for x, y, height, seed in ((-6.3, 9.5, 3.4, 91), (6.6, 16.5, 3.0, 92)):
    tips = []
    place(fir(height, 18, 11, 13, 14, 0.25, seed=seed, tips=tips).build("Gartentanne", [NEEDLE_HERO, SNOW, BARK], (1, 2)), (x, y, float(ground(x, y)) - 0.05))
    trim = Glow()
    for p, t, a in tips:
        trim.on = wave(y) + 0.05 + 0.1 * t + rng.uniform(0, 0.03)
        ball(trim, p + np.array([0, 0, 0.03]), 0.03, 0, 6)
    place(trim.build("Gartenlichter", [BULB], (0,)), (x, y, float(ground(x, y)) - 0.05))
    switch((x, y - 1.6, float(ground(x, y)) + 1.5), 60, wave(y) + 0.1, reach=7)

# ---------------------------------------------------------------- Fuchs und Hase schauen zum Mond
pair = fox_and_hare(0.0, PAIR_Y, float(ground(0, PAIR_Y)))
STEP = plain("Spur", (0.42, 0.52, 0.72), 0.95)
steps = Mesh()
for i in range(24):
    y = PAIR_Y - 0.75 - i * 0.33
    for x0, s in ((FOX_X - 0.02, 0.06), (HARE_X, 0.045)):
        x = x0 + (0.09 if i % 2 else -0.09) + 0.3 * math.sin(i * 0.17) * (i / 20)
        ball(steps, (x, y + rng.uniform(-0.04, 0.04), float(ground(x, y)) + 0.004), (s, s * 1.5, 0.012), 0, 10)
place(steps.build("Spuren", [STEP], (0,)))
switch((0.6, PAIR_Y - 3.6, 1.5), 55, 0.86, radius=0.6, reach=8)  # hellt die Rücken der beiden auf


# ---------------------------------------------------------------- Rentierschlitten
SCALE = 2.0  # Märchenmaß, damit das Gespann vor dem Mond groß genug steht
# Im Querformat ist das Gespann schon im ersten Bild ganz zu sehen, auch wenn ein schmales Fenster die Ränder
# abschneidet. Im Hochformat kommt es erst herein.
SLEIGH = [(0, (-50, 150, 31.5) if tall else (-31, 151.5, 33.5)), (58, (-2, 157, 37.5)), (112, (38, 161, 43)), (170, (78, 128, 54)), (230, (122, 58, 70)), (300, (175, -50, 95))]
FUR = plain("Rentierfell", (0.09, 0.05, 0.03), 0.9, sheen=0.4)
ANTLER = plain("Geweih", (0.3, 0.24, 0.17), 0.7)
HARNESS = plain("Geschirr", (0.4, 0.015, 0.03), 0.6)
BELL = plain("Schelle", (1.0, 0.7, 0.3), 0.3, 0.8, 9)
SLED_RED = plain("Schlittenlack", (0.33, 0.012, 0.025), 0.35)
SLED_GOLD = plain("Schlittengold", (0.85, 0.55, 0.18), 0.3, 0.9)
COAT = plain("Mantel", (0.5, 0.012, 0.03), 0.9, sheen=0.5)
FLEECE = plain("Pelz", (0.5, 0.48, 0.45), 0.95, sheen=0.5)
SACK = plain("Sack", (0.2, 0.12, 0.06), 0.95)
SLED_LIGHT = plain("Schlittenlaterne", (1.0, 0.6, 0.22), 1, 0, 45)


def _reindeer():
    body = Mesh()
    ball(body, (0, 0, 1.3), (0.8, 0.3, 0.36), 0, 14)
    ball(body, (0.5, 0, 1.36), (0.42, 0.31, 0.44), 0, 14)
    ball(body, (-0.52, 0, 1.33), (0.42, 0.3, 0.4), 0, 14)
    ball(body, (0.78, 0, 1.3), (0.2, 0.22, 0.36), 0, 10)
    tube(body, [(0.7, 0, 1.5), (0.95, 0, 1.8), (1.1, 0, 2.06)], [0.25, 0.17, 0.13], 10, 0, steps=4)
    ball(body, (1.26, 0, 2.1), (0.27, 0.125, 0.14), 0, 12)
    ball(body, (1.47, 0, 2.05), (0.11, 0.09, 0.09), 0, 8)
    ball(body, (-0.95, 0, 1.5), (0.1, 0.07, 0.12), 0, 8)
    ball(body, (0, 0, 1.42), (0.4, 0.32, 0.29), 2, 12)
    ball(body, (0.76, 0, 1.52), (0.09, 0.27, 0.3), 2, 10)
    balls(body, [(0.86, 0, 1.2), (0.84, 0.2, 1.3), (0.84, -0.2, 1.3)], 0.05, 3, 6)
    for s in (-1, 1):
        ball(body, (1.06, s * 0.13, 2.22), (0.1, 0.035, 0.06), 0, 8)
        root = np.array([1.12, s * 0.09, 2.2])
        beam = [root, root + (-0.12, s * 0.1, 0.32), root + (-0.38, s * 0.2, 0.62), root + (-0.42, s * 0.26, 0.98), root + (-0.25, s * 0.3, 1.22)]
        tube(body, beam, [0.04, 0.036, 0.03, 0.024, 0.012], 6, 1, steps=4)
        for start, tip in ((0, (0.34, s * 0.05, 0.22)), (1, (0.2, s * 0.14, 0.62)), (2, (-0.72, s * 0.22, 0.8)), (3, (-0.7, s * 0.3, 1.22))):
            mid = (beam[start] + root + tip) / 2 + np.array([0, 0, 0.05])
            tube(body, [beam[start], mid, root + tip], [0.028, 0.022, 0.01], 5, 1, steps=3)
    upper, lower = Mesh(), Mesh()
    tube(upper, [(0, 0, 0.08), (0, 0, -0.55)], [0.13, 0.07], 8)
    tube(lower, [(0, 0, 0.02), (0, 0, -0.55)], [0.068, 0.045], 7)
    ball(lower, (0.02, 0, -0.58), (0.075, 0.055, 0.06), 0, 8)
    return body.build("Rentier", [FUR, ANTLER, HARNESS, BELL], (0, 1, 2, 3)), upper.build("Oberschenkel", [FUR], (0,)), lower.build("Lauf", [FUR], (0,))


def _sleigh():
    out = Mesh()  # 0 Lack, 1 Gold, 2 Mantel, 3 Pelz, 4 Sack, 5 Laterne, 6 Grün
    for s in (-0.62, 0.62):
        tube(out, [(-1.9, s, 0.5), (-1.75, s, 0.12), (-1.2, s, 0.0), (1.2, s, 0.0), (1.85, s, 0.22), (2.15, s, 0.7), (1.98, s, 1.12), (1.68, s, 1.02), (1.72, s, 0.8)],
             [0.05] * 9, 7, 1, steps=6)
        for x in (-1.2, 0.0, 1.1):
            tube(out, [(x, s, 0.0), (x * 0.95, s * 0.92, 0.66)], [0.04, 0.04], 6, 1)
    # Kasten: hinten hoch, vorn in einem Bogen auslaufend
    xs = np.linspace(-1.75, 1.7, 30)
    top = 1.05 + 0.95 * smooth(-0.3, -1.7, xs) ** 1.2 + 0.55 * smooth(0.5, 1.7, xs) ** 1.5
    bottom = 0.6 + 0.12 * (xs / 1.75) ** 2
    rings = np.stack([np.stack([xs, np.full_like(xs, y), z], -1) for y, z in ((-0.6, bottom), (0.6, bottom), (0.6, top), (-0.6, top))], 1)
    grid = np.arange(len(xs) * 4).reshape(-1, 4)
    nxt = np.roll(grid, -1, 1)
    out.add(rings, np.concatenate([np.stack([grid[:-1], nxt[:-1], nxt[1:], grid[1:]], -1).reshape(-1, 4), [grid[0][::-1], grid[-1]]]), 0)
    for s in (-0.62, 0.62):
        tube(out, np.stack([xs, np.full_like(xs, s), top], -1), [0.045] * len(xs), 6, 1)
    tube(out, [(1.7, 0, 1.6), (1.95, 0, 1.78), (2.05, 0, 1.6), (1.9, 0, 1.5)], [0.05, 0.05, 0.04, 0.03], 6, 1, steps=4)
    # Kutscher
    ball(out, (-0.55, 0, 2.0), (0.45, 0.42, 0.6), 2, 14)
    ball(out, (-0.5, 0, 1.7), (0.5, 0.45, 0.32), 2, 12)
    ball(out, (-0.42, 0, 2.78), 0.23, 3, 12)
    ball(out, (-0.28, 0, 2.62), (0.2, 0.2, 0.24), 3, 10)
    tube(out, [(-0.45, 0, 2.9), (-0.6, 0, 3.12), (-0.9, 0, 3.2), (-1.12, 0, 3.05)], [0.22, 0.16, 0.09, 0.05], 10, 2, steps=4)
    ball(out, (-0.44, 0, 2.92), (0.26, 0.26, 0.07), 3, 12)
    ball(out, (-1.15, 0, 3.0), 0.1, 3, 8)
    for s in (-1, 1):
        tube(out, [(-0.4, s * 0.4, 2.3), (0.0, s * 0.42, 2.0), (0.45, s * 0.3, 1.95)], [0.15, 0.12, 0.1], 8, 2, steps=3)
        ball(out, (0.5, s * 0.3, 1.95), 0.11, 3, 8)
    # Sack, Päckchen und eine kleine Tanne
    ball(out, (-1.25, 0, 2.2), (0.62, 0.55, 0.72), 4, 14)
    ball(out, (-1.2, 0, 2.97), 0.14, 4, 8)
    block(out, (-1.8, -1.42), (-0.32, 0.12), (2.55, 2.95), 1)
    tube(out, [(-1.5, 0.12, 2.5), (-1.62, 0.15, 3.0), (-1.78, 0.18, 3.6)], [0.3, 0.2, 0.01], 8, 6)
    # Laterne am Bügel
    tube(out, [(1.6, 0, 1.55), (1.82, 0, 2.2), (2.1, 0, 2.42), (2.3, 0, 2.3)], [0.03] * 4, 5, 1, steps=4)
    ball(out, (2.3, 0, 2.1), (0.12, 0.12, 0.16), 5, 10)
    return out.build("Schlitten", [SLED_RED, SLED_GOLD, COAT, FLEECE, SACK, SLED_LIGHT, NEEDLE_HERO], (0, 1, 2, 3, 4, 5, 6))


train = place(None, scale=SCALE)
sled_body = place(_sleigh(), (-4.3, 0, 0), parent=train)
deer_mesh, upper_mesh, lower_mesh = _reindeer()
team = []  # (Rentier, Beine, Versatz im Galopp)
for row, x in enumerate((-0.4, 2.5, 5.4)):
    for s in (-1, 1):
        deer = place(None, (x + (1.0 if s > 0 else 0), s * 0.75, 0), parent=train)
        place(deer_mesh, parent=deer)
        legs = []
        for hx, front in ((0.5, True), (-0.52, False)):
            for ls in (-1, 1):
                hip = place(upper_mesh, (hx, ls * 0.17, 1.12), parent=deer)
                legs.append((hip, place(lower_mesh, (0, 0, -0.55), parent=hip), front, ls))
        team.append((deer, legs, row * 1.3 + (0.9 if s > 0 else 0)))
traces = Mesh()
for s in (-1, 1):
    tube(traces, [(-2.6, s * 0.45, 1.15), (-0.6, s * 0.75 - s * 0.36, 1.4), (2.3, s * 0.75 - s * 0.36, 1.4), (5.3, s * 0.75 - s * 0.36, 1.42)], [0.03] * 4, 5)
    tube(traces, [(-3.8, s * 0.3, 1.95), (-0.5, s * 0.2, 1.75), (5.9, s * 0.4, 1.7)], [0.02] * 3, 4)
place(traces.build("Zugleinen", [HARNESS]), parent=train)
sled_lamp = lamp((-1.9, -0.4, 2.3), 150, radius=0.2, reach=14)
sled_lamp.parent = train
sled_lamp.data.use_shadow = False


def train_pose(f):
    f = min(float(f), 299.0)
    pos = Vector(spline(SLEIGH, f))
    return pos, (Vector(spline(SLEIGH, f + 1.0)) - pos).to_track_quat("X", "Z")


def animate_train(f):
    pos, quat = train_pose(f)
    train.location = pos + Vector((0, 0, 0.25 * math.sin(f * 0.23))) if f < 300 else Vector((0, 0, -900))
    train.rotation_euler = quat.to_euler()
    key(train, "location", f), key(train, "rotation_euler", f)
    sled_body.rotation_euler = (0, 0.03 * math.sin(f * 0.23 + 1), 0)
    key(sled_body, "rotation_euler", f)
    for deer, legs, shift in team:
        stride = 2 * math.pi * f / 18 + shift
        deer.location.z = 0.12 * math.sin(stride)
        deer.rotation_euler = (0, 0.06 * math.cos(stride), 0)
        key(deer, "location", f), key(deer, "rotation_euler", f)
        for hip, knee, front, ls in legs:
            a = stride + ls * 0.35
            if front:  # gestreckt nach vorn, dann angewinkelt unter den Leib
                hip.rotation_euler = (0, -0.35 - 0.75 * math.sin(a), 0)
                knee.rotation_euler = (0, 0.2 + 1.0 * max(0.0, math.cos(a)) ** 1.5, 0)
            else:
                hip.rotation_euler = (0, 0.4 + 0.7 * math.sin(a), 0)
                knee.rotation_euler = (0, -0.25 - 0.9 * max(0.0, -math.cos(a)) ** 1.5, 0)
            key(hip, "rotation_euler", f), key(knee, "rotation_euler", f)


# ---------------------------------------------------------------- Sternenstaub und Schneeflocken
speck = Mesh()
ball(speck, (0, 0, 0), 1, 0, 5)
SPECK_V, SPECK_F = speck.v[0], np.array(speck.f)


def sparks(name, mat, points, sizes, born, life, fall):
    """Funken an den Punkten. Das ganze Netz sinkt gleichmäßig, jeder Funke startet deshalb um seinen Weg höher."""
    points = np.asarray(points, float) + UP * (fall * np.asarray(born, float))[:, None]
    out = Mesh()
    out.add((SPECK_V[None] * np.asarray(sizes)[:, None, None] + points[:, None]).reshape(-1, 3),
            (SPECK_F[None] + (np.arange(len(points)) * len(SPECK_V))[:, None, None]).reshape(-1, 4))
    me = out.build(name, [mat], (0,))
    for attribute, values in (("geboren", born), ("dauer", life)):
        me.attributes.new(attribute, "FLOAT", "POINT").data.foreach_set("value", np.repeat(np.asarray(values, float), len(SPECK_V)))
    ob = place(me)
    ob.visible_shadow = False
    return ob, fall


STARDUST = dust("Sternenstaub", (1.0, 0.62, 0.2), 30)
MOTES = dust("Goldflocken", (1.0, 0.6, 0.18), 26)
# Die Spur hinter dem Schlitten
points, sizes, born, life = [], [], [], []
for f in np.arange(3, 236, 1 / 26):
    pos, quat = train_pose(f)
    points.append(pos + quat @ (Vector((-6.4 + rng.normal(0, 0.5), rng.normal(0, 0.6), 0.9 + rng.normal(0, 0.55))) * SCALE))
    sizes.append(rng.uniform(0.06, 0.17) * (2.0 if rng.random() < 0.06 else 1.0))
    born.append(f)
    life.append(rng.uniform(40, 88))
trail = sparks("Sternenstaub", STARDUST, points, sizes, born, life, 0.045)
# Goldene Flocken, die auf die Straße sinken, kurz bevor dort das Licht angeht
points, sizes, born, life = [], [], [], []
for _ in range(2200):
    y = -6 + 126 * rng.random() ** 1.5  # vorn dichter, damit die Ferne nicht zu einem hellen Fleck wird
    arrives = WAVE_FROM + WAVE_TAKES * wave(y)
    points.append((float(road_x(y)) + rng.normal(0, 3.6), y, float(ground(0, y)) + rng.uniform(1.0, 8.5)))
    sizes.append(rng.uniform(0.008, 0.02) * (1 + max(y, 0) / 70))
    born.append(arrives - rng.uniform(8, 52))
    life.append(rng.uniform(38, 64))
motes = sparks("Goldflocken", MOTES, points, sizes, born, life, 0.035)

FLAKE, fn, fl, fb = material("Flocke")
fb.inputs["Base Color"].default_value = fb.inputs["Emission Color"].default_value = (0.85, 0.9, 1, 1)
fb.inputs["Emission Strength"].default_value = 0.5
seen = fn.new("ShaderNodeValue")
seen.name = "Sicht"
fl.new(seen.outputs[0], fb.inputs["Alpha"])
PATH = np.array([spline(KEYS, t) for t in np.linspace(0, 1, 300)])
points = []
for _ in range(5200):
    y = rng.uniform(-46, 8)  # nicht dicht vor der langen Brennweite am Anfang
    x = float(np.interp(y, PATH[:, 1], PATH[:, 0])) + rng.normal(0, 7)
    z = rng.uniform(0.3, 12)
    if y > PAIR_Y - 9 and abs(x) < 2.2:
        continue
    points.append((x, y, z))
flakes = Mesh()
flakes.add((SPECK_V[None] * rng.uniform(0.007, 0.02, (len(points), 1, 1)) + np.array(points)[:, None]).reshape(-1, 3),
           (SPECK_F[None] + (np.arange(len(points)) * len(SPECK_V))[:, None, None]).reshape(-1, 4))
flake_ob = place(flakes.build("Flocken", [FLAKE]))
flake_ob.visible_shadow = False

# ---------------------------------------------------------------- Mond und Sterne
MOON, mn, ml, mb = material("Mond")
mb.inputs["Base Color"].default_value = (0, 0, 0, 1)
mb.inputs["Roughness"].default_value = 1
mb.inputs["Specular IOR Level"].default_value = 0
coord = mn.new("ShaderNodeTexCoord")
seas, grain = mn.new("ShaderNodeTexNoise"), mn.new("ShaderNodeTexNoise")
seas.inputs["Scale"].default_value, seas.inputs["Detail"].default_value, seas.inputs["Roughness"].default_value = 1.7, 3, 0.45
grain.inputs["Scale"].default_value, grain.inputs["Detail"].default_value = 7, 6
for tex in (seas, grain):
    ml.new(coord.outputs["Object"], tex.inputs["Vector"])
face = mn.new("ShaderNodeMix")
face.data_type = "RGBA"
ml.new(ramp(mn, ml, calc(mn, ml, "MULTIPLY_ADD", grain.outputs["Fac"], 0.22, seas.outputs["Fac"]), 0.46, 0.7), face.inputs[0])
face.inputs[6].default_value, face.inputs[7].default_value = (1.0, 0.84, 0.55, 1), (0.52, 0.38, 0.22, 1)
ml.new(face.outputs[2], mb.inputs["Emission Color"])
mb.inputs["Emission Strength"].default_value = 1.7
orb = Mesh()
ball(orb, (0, 0, 0), 1, 0, 64)
moon_ob = place(orb.build("Mond", [MOON], (0,)), tuple(MOON_AT), (0.4, 0.2, 1.1), MOON_RADIUS)
moon_ob.visible_shadow = False

sky = Glow()
moon_dir = (MOON_AT - EYE).normalized()
count = 0
while count < 2300:
    az, el = rng.uniform(math.radians(-75), math.radians(80)), math.asin(rng.uniform(math.sin(math.radians(1.5)), math.sin(math.radians(52))))
    way = toward(az, el)
    if way.angle(moon_dir) < math.radians(5.4):
        continue
    count += 1
    sky.on = -1 - rng.uniform(0, 4)
    size = 0.5 + 1.9 * rng.random() ** 6
    ball(sky, EYE + way * 1800, size, 0, 5)
    if rng.random() < 0.013:  # einzelne Sterne funkeln mit vier Strahlen
        size = rng.uniform(1.6, 2.4)
        right = Vector((way.y, -way.x, 0)).normalized()
        above = way.cross(right)
        for arm in (right, above):
            c, a, b = np.array(EYE + way * 1800), np.array(arm) * size * 5.5, np.array(way.cross(arm)) * size * 0.22
            sky.add([c - a, c - b, c + a, c + b], [[0, 1, 2, 3]], 0)
star_ob = place(sky.build("Sterne", [STARLIGHT], (0,)))
star_ob.visible_shadow = False

# ---------------------------------------------------------------- Licht, Himmel und Dunst
world = bpy.data.worlds.new("Nacht")
scene.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
tc, sp = wn.new("ShaderNodeTexCoord"), wn.new("ShaderNodeSeparateXYZ")
wl.new(tc.outputs["Generated"], sp.inputs[0])
night = wn.new("ShaderNodeValToRGB")
night.color_ramp.elements[0].position, night.color_ramp.elements[0].color = 0.0, (0.07, 0.15, 0.38, 1)
night.color_ramp.elements[1].position, night.color_ramp.elements[1].color = 1.0, (0.003, 0.007, 0.04, 1)
for pos, col in ((0.14, (0.025, 0.06, 0.21, 1)), (0.45, (0.009, 0.022, 0.1, 1))):
    night.color_ramp.elements.new(pos).color = col
wl.new(sp.outputs["Z"], night.inputs[0])
# Hof um den Mond
dot = wn.new("ShaderNodeVectorMath")
dot.operation = "DOT_PRODUCT"
dot.inputs[1].default_value = tuple(moon_dir)
wl.new(tc.outputs["Generated"], dot.inputs[0])
halo = wn.new("ShaderNodeMix")
halo.data_type, halo.blend_type = "RGBA", "ADD"
wl.new(calc(wn, wl, "POWER", ramp(wn, wl, dot.outputs["Value"], 0.88, 1.0, "LINEAR"), 5.0), halo.inputs[0])
wl.new(night.outputs[0], halo.inputs[6])
halo.inputs[7].default_value = (0.13, 0.22, 0.5, 1)
wl.new(halo.outputs[2], wn["Background"].inputs[0])
wn["Background"].inputs[1].default_value = 0.34

# Mondlicht von vorn, damit Laternen, Tannen und das Paar lange Schatten zur Kamera werfen
moon_data = bpy.data.lights.new("Mondlicht", "SUN")
moon_data.color, moon_data.angle, moon_data.energy = (0.62, 0.76, 1.0), 0.03, 2.1
moon_data.volume_factor = 0.3  # sonst überstrahlt der Dunst im Gegenlicht den Himmel
moonlight = bpy.data.objects.new("Mondlicht", moon_data)
moonlight.rotation_euler = (-toward(math.radians(9), math.radians(17))).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(moonlight)
fill_data = bpy.data.lights.new("Himmelslicht", "SUN")
fill_data.color, fill_data.angle, fill_data.energy, fill_data.use_shadow = (0.4, 0.56, 1.0), 0.4, 0.32, False
fill = bpy.data.objects.new("Himmelslicht", fill_data)
fill.rotation_euler = Vector((0.3, 1, -0.8)).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(fill)

fog = Mesh()
corners = np.array([(x, y, z) for x in (-640, 640) for y in (-140, 900) for z in (-22, 75)], float)
fog.add(corners, CUBE)
FOG = bpy.data.materials.new("Dunst")
FOG.use_nodes = True
gn, gl = FOG.node_tree.nodes, FOG.node_tree.links
gn.clear()
gout, vol, geo = gn.new("ShaderNodeOutputMaterial"), gn.new("ShaderNodeVolumePrincipled"), gn.new("ShaderNodeNewGeometry")
gl.new(vol.outputs[0], gout.inputs["Volume"])
vol.inputs["Color"].default_value = (0.7, 0.8, 1.0, 1)
vol.inputs["Anisotropy"].default_value = 0.5
sepf = gn.new("ShaderNodeSeparateXYZ")
gl.new(geo.outputs["Position"], sepf.inputs[0])
layer = gn.new("ShaderNodeMapRange")
layer.interpolation_type = "SMOOTHERSTEP"
layer.inputs["From Min"].default_value, layer.inputs["From Max"].default_value = 30, -14
layer.inputs["To Min"].default_value, layer.inputs["To Max"].default_value = 0.0001, 0.0026
gl.new(sepf.outputs["Z"], layer.inputs[0])
clouds = gn.new("ShaderNodeTexNoise")
clouds.inputs["Scale"].default_value, clouds.inputs["Detail"].default_value = 0.03, 3
gl.new(geo.outputs["Position"], clouds.inputs["Vector"])
patch = gn.new("ShaderNodeMapRange")
patch.inputs["From Min"].default_value, patch.inputs["From Max"].default_value = 0.38, 0.7
patch.inputs["To Min"].default_value, patch.inputs["To Max"].default_value = 0.45, 1.8
gl.new(clouds.outputs["Fac"], patch.inputs[0])
gl.new(calc(gn, gl, "MULTIPLY", layer.outputs[0], patch.outputs[0]), vol.inputs["Density"])
place(fog.build("Dunst", [FOG])).display_type = "WIRE"

# ---------------------------------------------------------------- Kamera und Ablauf
cam, cam_data = camera()
cam_data.clip_start, cam_data.clip_end = 0.1, 2600

wanted = {int(x) + d for x in opt.frames.split(",") for d in (-1, 0, 1)} if opt.frames else None
prev = None
for f in range(FILM + LOOP + 1):
    if wanted is not None and f not in wanted:
        continue
    t = min(f / FLIGHT, 1)
    pos = Vector(spline(KEYS, t))
    look = MOON_AT.lerp(AIM_END, float(smooth(0.36, 0.96, t)))
    quat = (look - pos).to_track_quat("-Z", "Y")
    e = quat.to_euler("XYZ", prev) if prev else quat.to_euler()
    prev = e
    cam.location, cam.rotation_euler = pos, e
    cam_data.lens = LENS_END * (LENS_START / LENS_END) ** (1 - float(smooth(0.3, 0.9, t)))
    key(cam, "location", f), key(cam, "rotation_euler", f), key(cam_data, "lens", f)

    phase = 2 * math.pi * (f - FILM) / LOOP
    lit = (f - WAVE_FROM) / WAVE_TAKES
    zeit = min(max(lit, -0.1), 1.3) if f < FILM else 1.3
    for mat in GLOWS:
        n = mat.node_tree.nodes
        n["Zeit"].outputs[0].default_value, n["Phase"].outputs[0].default_value = zeit, phase
        key(n["Zeit"].outputs[0], "default_value", f), key(n["Phase"].outputs[0], "default_value", f)
    for i, (light, energy, on) in enumerate(lamps):
        light.data.energy = energy * float(smooth(on, on + 0.15, zeit)) * (1 + 0.07 * math.sin(phase * 2 + i * 1.7) + 0.04 * math.sin(phase * 5 + i))
        key(light.data, "energy", f)
    animate_pair(pair, f, lit, phase)
    animate_train(f)

    for mat in (STARDUST, MOTES):
        node = mat.node_tree.nodes["Bild"].outputs[0]
        node.default_value = f
        key(node, "default_value", f)
    for ob, fall in (trail, motes):
        ob.location.z = -fall * f
        key(ob, "location", f)
    flake_ob.location.z = -0.02 * f
    key(flake_ob, "location", f)
    seen.outputs[0].default_value = 1 - float(smooth(FLIGHT - 45, FLIGHT - 12, f))
    key(seen.outputs[0], "default_value", f)

render(exposure=0.7, fog_end=760)

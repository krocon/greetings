"""Baut und rendert den Kartenfilm "Grandhotel": Silvesternacht vor einem Grandhotel voller Lichterketten. Die Kamera
gleitet über nasses Pflaster und einen roten Teppich auf den Eingang zu, über dem eine Tafel aus Glühlampen von zehn
herunterzählt. Bei null zünden Funkenfontänen und Goldkonfetti.

Die Jahreszahl steht nicht im Film. Ab Mitternacht bleibt die Tafel dunkel, und die Karte legt die Ziffern des Jahres
als eigene Bilder darüber (apps/web/src/app/card-year.ts). Diese Bilder rendert grandhotel-jahr.sh mit dieser Szene:
je Stelle und Ziffer das Schlussbild einmal mit leuchtenden Lampen, daraus wird der Unterschied zum dunklen Bild.
Deshalb darf sich die Kamera ab SETTLED nicht mehr bewegen.

Aufruf und Bausteine siehe bausteine.py.
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bausteine import *  # noqa: E402,F403  bringt auch bpy, math, np und Vector mit

rng = np.random.default_rng(2027)
random.seed(2027)
tall = opt.format == "tall"
DRAFT = bool(os.environ.get("GRANDHOTEL_ENTWURF"))  # schneller Aufbau für Standbilder: weniger Lichter, einfache Bäume
STARS = bool(os.environ.get("GRANDHOTEL_STERNE"))  # die Tafel zeigt am Schluss drei Sterne, für das Vorschaubild ohne Jahreszahl
UP = np.array([0, 0, 1.0])
CUBE = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]

# ---------------------------------------------------------------- Zeitplan (Bilder bei 30 je Sekunde)
# Die Musik in tools/card-music/grandhotel.mjs und die Karte (card-year.ts) richten sich nach diesen Zeiten.
BEAT = 24  # 0,8 s zwischen zwei Zahlen des Countdowns
ZERO = 288  # 9,6 s: Mitternacht. Die Jahreszahl leuchtet auf, der Gruß erscheint.
COUNT = 10  # die Zehn erscheint bei ZERO - 10 * BEAT, also nach 1,6 s
GOES_DARK = ZERO - 5  # die Eins erlischt, kurz ist die Tafel dunkel
SETTLED = 262  # die Kamera steht

# ---------------------------------------------------------------- Maße (1 Einheit = 1 m, Fassade bei y = 0, die Kamera blickt nach +y)
HALF, PAV, MID = 23.0, 19.0, 7.5  # halbe Breite des Hotels, Beginn der Eckpavillons, halbe Breite des Mittelbaus
OUT, PAV_OUT = 1.4, 0.8  # so weit springen Mittelbau und Pavillons vor
G, F = 5.6, 4.0  # Höhe von Erdgeschoss und Obergeschossen
EAVE = G + 3 * F  # Hauptgesims
SEGMENTS = [(-HALF, -PAV, -PAV_OUT), (-PAV, -MID, 0.0), (-MID, MID, -OUT), (MID, PAV, 0.0), (PAV, HALF, -PAV_OUT)]
STEP_H, STEP_D, STEPS = 0.16, 0.4, 5
LAND = STEP_H * STEPS  # Höhe des Podests vor den Türen
FOOT_Y = -6.0 - STEPS * STEP_D  # Fuß der Treppe
ROOF_X, ROOF_Y, ROOF_Z = 5.8, -8.7, 5.15  # Vordach: halbe Breite, Vorderkante, Unterkante
SIGN_Y, SIGN_Z, PITCH = -8.86, 6.78, 0.26  # Tafel: Vorderseite, Höhe der Mitte, Abstand der Glühlampen
COLS, ROWS = 23, 7  # vier Ziffern zu je fünf Spalten, dazwischen je eine freie
SIGN_AT = np.array([0.0, SIGN_Y, SIGN_Z])
PAIR_Y = -14.0  # hier sitzen Fuchs und Hase auf dem Teppich
END_CAM = (0.0, -26.2, 1.7) if tall else (6.0, -27.5, 1.7)  # hier steht die Kamera am Schluss

GLYPHS = {
    "0": ".###. #...# #...# #...# #...# #...# .###.",
    "1": "..#.. .##.. ..#.. ..#.. ..#.. ..#.. .###.",
    "2": ".###. #...# ....# ...#. ..#.. .#... #####",
    "3": ".###. #...# ....# ..##. ....# #...# .###.",
    "4": "...#. ..##. .#.#. #..#. ##### ...#. ...#.",
    "5": "##### #.... ####. ....# ....# #...# .###.",
    "6": ".###. #...# #.... ####. #...# #...# .###.",
    "7": "##### ....# ...#. ..#.. ..#.. ..#.. ..#..",
    "8": ".###. #...# #...# .###. #...# #...# .###.",
    "9": ".###. #...# #...# .#### ....# #...# .###.",
}
GLYPHS = {digit: np.array([[c == "#" for c in row] for row in rows.split()]) for digit, rows in GLYPHS.items()}


def path(keys, f):
    """Weicher Weg durch (Bild, Wert), an beiden Enden in Ruhe und ohne Überschwingen. Der Wert darf eine Zahl oder ein Punkt sein."""
    ts = [k[0] for k in keys]
    p = [np.atleast_1d(np.array(k[1], float)) for k in keys]
    f = min(max(float(f), ts[0]), ts[-1])
    i = min(max(int(np.searchsorted(ts, f, "right")) - 1, 0), len(keys) - 2)

    def slope(j):
        if j in (0, len(keys) - 1):
            return np.zeros_like(p[0])
        a, b = (p[j] - p[j - 1]) / (ts[j] - ts[j - 1]), (p[j + 1] - p[j]) / (ts[j + 1] - ts[j])
        return np.where(a * b > 0, 2 * a * b / np.where(a + b == 0, 1, a + b), 0.0)

    h = ts[i + 1] - ts[i]
    u = (f - ts[i]) / h
    out = ((2 * u ** 3 - 3 * u ** 2 + 1) * p[i] + (u ** 3 - 2 * u ** 2 + u) * h * slope(i) + (3 * u ** 2 - 2 * u ** 3) * p[i + 1]
           + (u ** 3 - u ** 2) * h * slope(i + 1))
    return out if len(out) > 1 else float(out[0])


# ---------------------------------------------------------------- Kurzschrift für Knoten (wie in heimweg.py)
class Nodes:
    """Baut Knoten in Material-, Welt- und Geometriebäumen. Werte sind Zahlen, Tupel oder Ausgänge anderer Knoten."""

    def __init__(self, tree):
        self.n, self.l = tree.nodes, tree.links

    def put(self, socket, value):
        if value is None:
            return
        if isinstance(value, bpy.types.NodeSocket):
            self.l.new(value, socket)
        elif isinstance(value, tuple) and len(value) == 3 and socket.type == "RGBA":
            socket.default_value = (*value, 1)
        else:
            socket.default_value = value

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

    def vec(self, op, a, b=None, c=None, scale=None):
        node = self.new("ShaderNodeVectorMath", operation=op)
        for socket, value in zip(node.inputs, (a, b, c, scale)):
            self.put(socket, value)
        return node.outputs[1 if op in ("LENGTH", "DOT_PRODUCT", "DISTANCE") else 0]

    def xyz(self, x=0.0, y=0.0, z=0.0):
        node = self.new("ShaderNodeCombineXYZ")
        for socket, value in zip(node.inputs, (x, y, z)):
            self.put(socket, value)
        return node.outputs[0]

    def split(self, vector):
        node = self.new("ShaderNodeSeparateXYZ")
        self.put(node.inputs[0], vector)
        return node.outputs

    def mix(self, fac, a, b):
        node = self.new("ShaderNodeMix", data_type="RGBA")
        self.put(node.inputs[0], fac)
        self.put(node.inputs[6], a)
        self.put(node.inputs[7], b)
        return node.outputs[2]

    def blend(self, fac, a, b):
        node = self.new("ShaderNodeMix")
        self.put(node.inputs[0], fac), self.put(node.inputs[2], a), self.put(node.inputs[3], b)
        return node.outputs[0]

    def ramp(self, fac, stops):
        node = self.new("ShaderNodeValToRGB")
        elements = node.color_ramp.elements
        while len(elements) < len(stops):
            elements.new(0.5)
        for element, (pos, color) in zip(elements, stops):
            element.position, element.color = pos, (*color, 1)
        self.put(node.inputs[0], fac)
        return node.outputs[0]

    def noise(self, scale, detail=2.0, vector=None, color=False):
        node = self.new("ShaderNodeTexNoise")
        node.inputs["Scale"].default_value, node.inputs["Detail"].default_value = scale, detail
        self.put(node.inputs["Vector"], vector)
        return node.outputs["Color" if color else "Fac"]

    def attr(self, name, out="Fac"):
        return self.new("ShaderNodeAttribute", attribute_name=name).outputs[out]

    def remap(self, value, lo, hi, a=0.0, b=1.0, kind="SMOOTHSTEP"):
        node = self.new("ShaderNodeMapRange", interpolation_type=kind)
        for name, v in (("Value", value), ("From Min", lo), ("From Max", hi), ("To Min", a), ("To Max", b)):
            self.put(node.inputs[name], v)
        return node.outputs[0]

    def value(self, name, start=0.0):
        """Zahl, die sich über die Zeit ändern lässt: Knoten mit Namen, wie "Zeit" im Baumlicht."""
        node = self.new("ShaderNodeValue")
        node.name = name
        node.outputs[0].default_value = start
        return node.outputs[0]

    def bump(self, height, strength, distance=0.05):
        node = self.new("ShaderNodeBump")
        node.inputs["Strength"].default_value, node.inputs["Distance"].default_value = strength, distance
        self.put(node.inputs["Height"], height)
        return node.outputs[0]


def surface(name):
    mat, n, l, bsdf = material(name)
    return mat, Nodes(mat.node_tree), bsdf


def box(out, x, y, z, mat=0):
    out.add([(a, b, c) for a in x for b in y for c in z], CUBE, mat)


def brick(out, center, ax, ay, az, mat=0):
    """Quader um center mit den halben Kanten ax, ay, az."""
    c, ax, ay, az = (np.asarray(v, float) for v in (center, ax, ay, az))
    out.add([c + i * ax + j * ay + k * az for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)], CUBE, mat)


def balls(out, centers, radius, mat=0, seg=6):
    one = Mesh()
    ball(one, (0, 0, 0), radius, 0, seg)
    v, f, c = one.v[0], np.array(one.f), np.asarray(centers, float).reshape(-1, 3)
    if len(c):
        out.add((v[None] + c[:, None]).reshape(-1, 3), (f[None] + (np.arange(len(c)) * len(v))[:, None, None]).reshape(-1, 4), mat)


def prism(out, outline, y0, y1, mat=0):
    """Scheibe mit dem Umriss outline (x, z) zwischen y0 und y1."""
    n = len(outline)
    verts = [(x, y, z) for y in (y0, y1) for x, z in outline]
    out.add(verts, [list(range(n)), list(range(2 * n - 1, n - 1, -1))], mat)
    out.add(verts, [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)], mat)


def per_point(me, name, values):
    me.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", np.asarray(values, float))


# ---------------------------------------------------------------- Materialien
def stone(name, dark, light, scale, bump=0.08, rough=0.8, grooves=0.0):
    """Stein mit wolkiger Tönung. Mit grooves bekommt er waagerechte Fugen im Abstand grooves (Meter)."""
    mat, k, bsdf = surface(name)
    where = k.new("ShaderNodeTexCoord").outputs["Object"]
    tex = k.noise(scale, 5, where)
    k.put(bsdf.inputs["Base Color"], k.ramp(tex, [(0.3, dark), (0.7, light)]))
    bsdf.inputs["Roughness"].default_value = rough
    height, strength = tex, bump
    if grooves:
        row = k.math("FRACT", k.math("DIVIDE", k.split(where)[2], grooves))
        joint = k.math("MULTIPLY", k.remap(row, 0.0, 0.1), k.remap(row, 0.9, 1.0, 1.0, 0.0))
        height, strength = k.math("MULTIPLY_ADD", tex, 0.12, joint), 1.0
    if strength:
        k.put(bsdf.inputs["Normal"], k.bump(height, strength, 0.05))
    return mat


WALL = stone("Fassade", (0.4, 0.31, 0.2), (0.58, 0.47, 0.32), 0.9)
TRIM = stone("Gesims", (0.55, 0.46, 0.33), (0.7, 0.6, 0.45), 1.6, bump=0.04)
RUSTIC = stone("Sockel", (0.36, 0.28, 0.19), (0.52, 0.42, 0.29), 1.1, grooves=0.62)
SLATE = stone("Schiefer", (0.03, 0.04, 0.06), (0.07, 0.085, 0.12), 2.5, bump=0.2, rough=0.45, grooves=0.33)
STEP = stone("Treppenstein", (0.42, 0.38, 0.33), (0.6, 0.56, 0.5), 2.0, bump=0.05, rough=0.35)
FAR_WALL = stone("Nachbarhaus", (0.07, 0.065, 0.075), (0.13, 0.12, 0.13), 0.5, bump=0.0, grooves=3.4)
DARK = plain("Sprosse", (0.03, 0.025, 0.02), 0.5, 0.3)
BRASS = plain("Messing", (0.86, 0.56, 0.18), 0.25, 0.95)
CARPET = plain("Roter Teppich", (0.3, 0.005, 0.014), 0.9, sheen=0.2)
BOARD = plain("Tafel", (0.016, 0.01, 0.014), 0.3)
GLOBE = plain("Lampenglas", (1.0, 0.78, 0.5), 0.3, 0, 6)
SEKT = plain("Sektglas", (1.0, 0.82, 0.4), 0.15, 0, 2.2)
GARLAND = stone("Girlande", (0.012, 0.05, 0.025), (0.05, 0.14, 0.06), 9, bump=0.6, rough=0.9)
SILVER = plain("Kugel silber", (0.8, 0.8, 0.84), 0.16, 0.95)
HAT = plain("Zylinder", (0.012, 0.012, 0.016), 0.6, sheen=0.5)
CAR_PAINT = plain("Lack", (0.006, 0.006, 0.008), 0.12)
CAR_PAINT.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 1.0
CAR_GLASS = plain("Autoscheibe", (0.01, 0.012, 0.016), 0.04)
CHROME = plain("Chrom", (0.8, 0.8, 0.82), 0.1, 1.0)
TIRE = plain("Reifen", (0.012, 0.012, 0.012), 0.8)
TAIL = plain("Rücklicht", (1.0, 0.03, 0.01), 0.3, 0, 14)
SPARK = plain("Funke", (1.0, 0.72, 0.38), 0.5, 0, 55)

CANOPY_GLASS, k, bsdf = surface("Vordachglas")
bsdf.inputs["Base Color"].default_value = (0.75, 0.8, 0.82, 1)
bsdf.inputs["Roughness"].default_value = 0.2
bsdf.inputs["Alpha"].default_value = 0.22

# Scheiben: Jedes Fenster hat seine Helligkeit (Attribut "hell"), dunkle Fenster spiegeln nur. "u" läuft quer über das
# Fenster (-1 bis 1), "v" von unten nach oben: An den Seiten hängen Vorhänge, nach oben wird es heller. "art" 1 ist eine
# glatte Scheibe ohne Vorhang (Uhr, Gauben, Nachbarhäuser).
PANE, k, bsdf = surface("Fensterlicht")
pane_at = k.new("ShaderNodeTexCoord").outputs["Object"]
bsdf.inputs["Base Color"].default_value = (0.02, 0.03, 0.06, 1)
bsdf.inputs["Roughness"].default_value = 0.12
across = k.attr("u")
drape = k.math("MULTIPLY", k.remap(k.math("ABSOLUTE", across), 0.46, 0.7), k.math("SUBTRACT", 1.0, k.attr("art")))
folds = k.math("MULTIPLY_ADD", k.math("SINE", k.math("MULTIPLY", across, 46.0)), 0.16, 0.84)
room = k.ramp(k.noise(0.7, 2, pane_at), [(0.3, (1.0, 0.5, 0.15)), (0.72, (1.0, 0.74, 0.4))])
k.put(bsdf.inputs["Emission Color"], k.mix(drape, room, (1.0, 0.36, 0.08)))
shade = k.math("MULTIPLY", k.blend(drape, 1.0, k.math("MULTIPLY", folds, 0.5)), k.math("MULTIPLY_ADD", k.attr("v"), 0.45, 0.75))
k.put(bsdf.inputs["Emission Strength"], k.math("MULTIPLY", k.math("MULTIPLY", k.attr("hell"), shade), 1.3))


def fairy(name, warm, gold, strength):
    """Lämpchen der Lichterketten. Jedes funkelt in seinem eigenen Takt (Attribut "zufall"), die Bewegung wiederholt sich
    nach jeder Schleife. Zu Mitternacht läuft von der Tafel aus eine helle Welle über das Haus (Knoten "Welle", Attribut "weit")."""
    mat, k, bsdf = surface(name)
    rand, far = k.attr("zufall"), k.attr("weit")
    phase, wave = k.value("Phase"), k.value("Welle", -100.0)
    pick = k.remap(k.math("FRACT", k.math("MULTIPLY", rand, 7.31)), 0.55, 0.6, kind="LINEAR")
    bsdf.inputs["Base Color"].default_value = (0.05, 0.03, 0.01, 1)
    k.put(bsdf.inputs["Emission Color"], k.mix(pick, warm, gold))
    turns = k.math("ADD", 1.0, k.math("FLOOR", k.math("MULTIPLY", k.math("FRACT", k.math("MULTIPLY", rand, 3.77)), 3.0)))
    blink = k.math("POWER", k.math("MAXIMUM", k.math("SINE", k.math("MULTIPLY_ADD", phase, turns, k.math("MULTIPLY", rand, 977.0))), 0.0), 6.0)
    off = k.math("DIVIDE", k.math("SUBTRACT", far, wave), 5.0)
    crest = k.math("EXPONENT", k.math("MULTIPLY", k.math("MULTIPLY", off, off), -1.0))
    after = k.remap(k.math("SUBTRACT", wave, far), 0.0, 8.0, kind="LINEAR")
    level = k.math("MULTIPLY", k.math("MULTIPLY_ADD", blink, 1.0, 0.65), k.math("ADD", k.math("MULTIPLY_ADD", crest, 2.6, 1.0), k.math("MULTIPLY", after, 0.25)))
    k.put(bsdf.inputs["Emission Strength"], k.math("MULTIPLY", level, strength))
    return mat


FAIRY = fairy("Lichterkette", (1.0, 0.78, 0.5), (1.0, 0.56, 0.2), 17)

# Glühlampen der Tafel. Im Film zeigt der Knoten "Zahl" (10 bis 1, sonst 0), welche Zahl des Countdowns leuchtet:
# Das Attribut "takte" trägt je Lampe ein Bit für jede Zahl. Für die Ziffernbilder der Karte leuchtet stattdessen
# an der Stelle "Stelle" (0 bis 3) die Ziffer "Ziffer", dafür trägt "ziffern" je Lampe ein Bit für jede Ziffer.
BULB, k, bsdf = surface("Glühlampe")
BULB_COUNT, BULB_SLOT, BULB_DIGIT = k.value("Zahl"), k.value("Stelle", -1.0), k.value("Ziffer")
BULB_IDLE, bulb_phase = k.value("Leerlauf"), k.value("Phase")


def bit(mask, index):
    """1, wenn in der Zahl mask das Bit index gesetzt ist."""
    return k.math("GREATER_THAN", k.math("MODULO", k.math("FLOOR", k.math("DIVIDE", mask, k.math("POWER", 2.0, k.math("ROUND", index)))), 2.0), 0.5)


counting = k.math("MULTIPLY", k.math("GREATER_THAN", BULB_COUNT, 0.5), bit(k.attr("takte"), k.math("SUBTRACT", BULB_COUNT, 1.0)))
year = k.math("MULTIPLY", k.math("COMPARE", k.attr("stelle"), BULB_SLOT, 0.1), bit(k.attr("ziffern"), BULB_DIGIT))
rand = k.attr("zufall")
sparkle = k.math("MULTIPLY", BULB_IDLE, k.math("POWER", k.math("MAXIMUM", k.math("SINE", k.math("MULTIPLY_ADD", bulb_phase, 2.0, k.math("MULTIPLY", rand, 977.0))), 0.0), 12.0))
lit = k.math("MAXIMUM", k.math("MAXIMUM", counting, year), k.math("MULTIPLY", sparkle, 0.7))
k.put(bsdf.inputs["Base Color"], k.mix(lit, (0.16, 0.09, 0.04), (0.9, 0.7, 0.4)))
bsdf.inputs["Roughness"].default_value = 0.12
k.put(bsdf.inputs["Emission Color"], (1.0, 0.72, 0.38))
k.put(bsdf.inputs["Emission Strength"], k.math("MULTIPLY_ADD", lit, 30.0, 0.05))

# Lauflicht am Rahmen der Tafel: "lauf" ist der Ort der Lampe auf dem Umlauf (0 bis 1)
CHASE, k, bsdf = surface("Lauflicht")
chase_phase = k.value("Phase")
run = k.math("SINE", k.math("SUBTRACT", k.math("MULTIPLY", k.attr("lauf"), 2 * math.pi * 8), k.math("MULTIPLY", chase_phase, 3.0)))
bsdf.inputs["Base Color"].default_value = (0.3, 0.16, 0.05, 1)
k.put(bsdf.inputs["Emission Color"], (1.0, 0.62, 0.24))
k.put(bsdf.inputs["Emission Strength"], k.math("MULTIPLY_ADD", k.math("POWER", k.math("MAXIMUM", run, 0.0), 2.0), 26.0, 5.0))

# Nasses Kopfsteinpflaster: gewölbte Steine, dunkle Fugen, dazwischen spiegelglatte Pfützen
COBBLE, k, bsdf = surface("Pflaster")
ground_at = k.new("ShaderNodeTexCoord").outputs["Object"]
warped = k.vec("ADD", ground_at, k.vec("SCALE", k.noise(1.1, 2, ground_at, color=True), scale=0.14))
edge = k.new("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE")
cell = k.new("ShaderNodeTexVoronoi")
for node in (edge, cell):
    node.inputs["Scale"].default_value = 3.4
    k.put(node.inputs["Vector"], warped)
dome = k.remap(edge.outputs["Distance"], 0.0, 0.1)
tone = k.split(cell.outputs["Color"])[0]
puddle = k.remap(k.noise(0.13, 3, ground_at), 0.5, 0.63)
cobble_color = k.mix(dome, (0.012, 0.012, 0.014), k.mix(tone, (0.03, 0.03, 0.036), (0.075, 0.07, 0.07)))
k.put(bsdf.inputs["Base Color"], k.mix(puddle, cobble_color, (0.008, 0.009, 0.012)))
k.put(bsdf.inputs["Roughness"], k.blend(puddle, k.math("MULTIPLY_ADD", tone, 0.14, 0.2), 0.03))
k.put(bsdf.inputs["Normal"], k.bump(k.blend(puddle, dome, 1.0), 0.55, 0.03))

# Goldkonfetti blitzt auf, wenn ein Blättchen zur Kamera zeigt
CONFETTI, k, bsdf = surface("Konfetti")
bsdf.inputs["Base Color"].default_value = (0.9, 0.6, 0.2, 1)
bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = 1.0, 0.25
facing = k.math("SUBTRACT", 1.0, k.new("ShaderNodeLayerWeight").outputs["Facing"])
k.put(bsdf.inputs["Emission Color"], (1.0, 0.72, 0.3))
k.put(bsdf.inputs["Emission Strength"], k.math("MULTIPLY_ADD", k.math("POWER", facing, 5.0), 9.0, 0.25))


# ---------------------------------------------------------------- Gäste, Fuchs und Hase (zuerst, felt() rechnet sonst die ganze Szene durch)
SKIN, TAN = (0.75, 0.5, 0.38), (0.42, 0.25, 0.16)
BLACK, WHITE = (0.014, 0.014, 0.018), (0.85, 0.84, 0.8)
RED_SILK, GOLD_SILK, GREEN_SILK, NIGHT_BLUE, PEARL = (0.5, 0.02, 0.035), (0.8, 0.55, 0.2), (0.02, 0.2, 0.13), (0.03, 0.05, 0.16), (0.78, 0.76, 0.72)


def sized(blobs, size):
    return [(tuple(np.array(c) * size), tuple(np.broadcast_to(r_, 3) * size), col) for c, r_, col in blobs]


def lady(name, gown, hair, skin=SKIN, stole=None, size=1.0, arms=(-1, 1)):
    """Dame im bodenlangen Abendkleid, von hinten gesehen, Blick nach +y. arms nennt die Arme, die herabhängen."""
    blobs = [((0, 0, 0.15), (0.37, 0.39, 0.16), gown), ((0, 0, 0.5), (0.3, 0.31, 0.42), gown), ((0, 0, 0.92), (0.2, 0.17, 0.2), gown),
             ((0, 0, 1.15), (0.165, 0.125, 0.2), gown), ((0, 0, 1.36), (0.2, 0.1, 0.065), skin), ((0, 0.005, 1.47), (0.055, 0.055, 0.08), skin),
             ((0, 0.01, 1.6), (0.1, 0.11, 0.125), skin), ((0, -0.025, 1.64), (0.108, 0.11, 0.115), hair), ((0, -0.1, 1.72), (0.07, 0.07, 0.065), hair)]
    blobs += [((side * 0.215, 0.01, 1.14), (0.048, 0.055, 0.26), skin) for side in arms]
    if stole:
        blobs += [((0, -0.03, 1.33), (0.27, 0.15, 0.1), stole), ((-0.24, 0, 1.2), (0.09, 0.1, 0.16), stole), ((0.24, 0, 1.2), (0.09, 0.1, 0.16), stole)]
    return felt(name, sized(blobs, size), 0.022)


def gent(name, hair, skin=SKIN, suit=BLACK, size=1.0, hat=None, arms=(-1, 1)):
    """Herr im Abendanzug, von hinten gesehen. hat: "zylinder" oder "kappe"."""
    blobs = [((-0.095, 0, 0.45), (0.085, 0.1, 0.46), BLACK), ((0.095, 0, 0.45), (0.085, 0.1, 0.46), BLACK),
             ((-0.095, 0.05, 0.04), (0.085, 0.15, 0.05), BLACK), ((0.095, 0.05, 0.04), (0.085, 0.15, 0.05), BLACK),
             ((0, 0, 1.0), (0.215, 0.145, 0.3), suit), ((0, 0, 1.25), (0.24, 0.15, 0.2), suit), ((0, 0.01, 1.47), (0.095, 0.09, 0.04), WHITE),
             ((0, 0.01, 1.63), (0.105, 0.115, 0.13), skin), ((0, -0.03, 1.68), (0.108, 0.108, 0.1), hair)]
    for side in arms:
        blobs += [((side * 0.275, 0, 1.1), (0.07, 0.08, 0.32), suit), ((side * 0.285, 0.02, 0.78), (0.05, 0.05, 0.06), skin)]
    if hat == "zylinder":
        blobs += [((0, 0, 1.78), (0.17, 0.17, 0.02), BLACK), ((0, 0, 1.89), (0.105, 0.105, 0.12), BLACK)]
    elif hat == "kappe":
        blobs += [((0, 0, 1.78), (0.12, 0.12, 0.06), suit), ((0, 0.1, 1.75), (0.09, 0.07, 0.015), BLACK)]
    return felt(name, sized(blobs, size), 0.022)


def toast_arm(figure, side, sleeve, skin, shoulder=1.36):
    """Arm mit Sektglas, der sich zu Mitternacht hebt. Der Ursprung liegt in der Schulter."""
    arm = felt("Arm", [((0, 0, -0.17), (0.062, 0.068, 0.2), sleeve), ((0, 0, -0.4), (0.046, 0.05, 0.07), skin)], 0.016)
    arm.parent, arm.location = figure, (side * 0.26, 0, shoulder)
    glass = Mesh()
    ball(glass, (0, 0.03, -0.53), (0.032, 0.032, 0.075), 0, 8)
    place(glass.build("Sektglas", [SEKT], (0,)), parent=arm).visible_shadow = False
    return arm, side


guests, arms = [], []  # (Figur, Ort, Drehung), dazu die Arme mit Glas
if not DRAFT:
    def guest(figure, x, y, turn=0.0, z=0.0):
        figure.location, figure.rotation_euler = (x, y, z), (0, 0, turn)
        guests.append((figure, np.array([x, y, z]), turn))
        return figure

    # links vor der Treppe: ein Paar, das zur Tafel hinaufschaut
    who = guest(gent("Herr links", (0.2, 0.13, 0.08), arms=(-1,)), -4.05, -10.9, -0.12)
    arms.append(toast_arm(who, 1, BLACK, SKIN))
    who = guest(lady("Dame in Grün", GREEN_SILK, (0.5, 0.33, 0.12), arms=(1,)), -3.2, -10.6, -0.2)
    arms.append(toast_arm(who, -1, SKIN, SKIN))
    # rechts: drei Freunde
    who = guest(lady("Dame in Schwarz", BLACK, (0.75, 0.62, 0.38), stole=PEARL, arms=(-1,)), 3.1, -10.9, 0.18)
    arms.append(toast_arm(who, 1, PEARL, SKIN))
    who = guest(gent("Herr mit Zylinder", (0.1, 0.07, 0.05), TAN, hat="zylinder", arms=(1,)), 3.95, -10.5, 0.25)
    arms.append(toast_arm(who, -1, BLACK, TAN))
    guest(lady("Dame in Blau", NIGHT_BLUE, (0.08, 0.05, 0.04), TAN, size=0.96), 4.8, -11.2, 0.3)
    # auf dem Podest: ein Paar am Geländer und der Portier
    guest(lady("Dame in Gold", GOLD_SILK, (0.25, 0.12, 0.06)), 2.6, -4.6, 0.12, LAND)
    guest(gent("Herr auf dem Podest", (0.5, 0.5, 0.5)), 3.35, -4.4, 0.2, LAND)
    guest(gent("Portier", (0.1, 0.07, 0.05), suit=(0.5, 0.02, 0.03), hat="kappe"), -2.6, -2.3, -1.2, LAND)
    # am Wagen
    guest(lady("Dame am Wagen", PEARL, (0.6, 0.2, 0.08)), -3.5, -20.4, -0.35)
    guest(gent("Herr am Wagen", (0.2, 0.13, 0.08)), -4.2, -20.9, -0.45)
    # Dieses Paar steigt während des Countdowns die Treppe hinauf
    climbers = [(lady("Dame in Rot", RED_SILK, (0.12, 0.08, 0.06)), -2.35), (gent("Herr an ihrer Seite", (0.35, 0.3, 0.25)), -3.1)]
else:
    climbers = []

pair = fox_and_hare(0.0, PAIR_Y, 0.025)
fox_head, hare_head = pair[0], pair[1]
top_hat = Mesh()
tube(top_hat, [(0, 0, 0), (0, 0, 0.2)], [0.1, 0.112], 16, 0)
ball(top_hat, (0, 0, 0.2), (0.112, 0.112, 0.012), 0, 16)
ball(top_hat, (0, 0, 0.0), (0.175, 0.175, 0.014), 0, 20)
tube(top_hat, [(0, 0, 0.012), (0, 0, 0.06)], [0.104, 0.107], 16, 1)
place(top_hat.build("Zylinder", [HAT, BRASS], (0, 1)), (0.0, -0.02, 0.3), (-0.2, 0.1, 0), parent=fox_head)
bow = Mesh()
for side in (-1, 1):
    ball(bow, (side * 0.075, 0, 0), (0.07, 0.03, 0.05), 0, 12)
ball(bow, (0, -0.01, 0), 0.03, 0, 10)
place(bow.build("Schleife", [BRASS], (0,)), (0.0, -0.16, 0.16), parent=hare_head)

# ---------------------------------------------------------------- Das Hotel
HM = dict(wall=0, trim=1, rustic=2, slate=3, iron=4, brass=5, dark=6, round=7, step=8, carpet=9, board=10, glass=11, garland=12, silver=13, red=14, far=15)
HOTEL_MATS = [WALL, TRIM, RUSTIC, SLATE, IRON, BRASS, DARK, TRIM, STEP, CARPET, BOARD, CANOPY_GLASS, GARLAND, SILVER, RED, FAR_WALL]
hotel, panes, pane_bright, pane_uv = Mesh(), Mesh(), [], []  # pane_uv: je Ecke (u, v, art)


class Lights:
    """Sammelt die Orte kleiner Lämpchen. build() macht daraus ein Netz mit den Attributen fürs Funkeln."""

    def __init__(self):
        self.at = []

    def dots(self, points):
        self.at.append(np.asarray(points, float).reshape(-1, 3))

    def line(self, a, b, step, sag=0.0):
        a, b = np.asarray(a, float), np.asarray(b, float)
        u = np.linspace(0, 1, max(2, int(np.linalg.norm(b - a) / step) + 1))
        p = a + (b - a) * u[:, None]
        p[:, 2] -= 4 * sag * u * (1 - u)
        self.dots(p)

    def arc(self, x, y, z, radius, start, end, step, squash=1.0):
        a = np.linspace(start, end, max(2, int(abs(end - start) * radius / step) + 1))
        self.dots(np.stack([x + radius * np.cos(a), np.full(len(a), y), z + squash * radius * np.sin(a)], -1))

    def build(self, name, mat, radius, seg=5):
        centers = np.concatenate(self.at)
        if DRAFT:
            centers = centers[::3]
        out = Mesh()
        balls(out, centers, radius, 0, seg)
        me = out.build(name, [mat], (0,))
        each = out.count // len(centers)
        per_point(me, "zufall", np.repeat(rng.random(len(centers)), each))
        # Die Welle soll alle Lämpchen erreicht haben, bevor die Schleife beginnt, deshalb zählt die Entfernung nur bis 48 m.
        per_point(me, "weit", np.repeat(np.minimum(np.linalg.norm(centers - SIGN_AT, axis=1), 48.0), each))
        ob = place(me)
        ob.visible_shadow = False
        print(name, len(centers), "Lämpchen")
        return ob


chains = Lights()


def curtain(x0, x1, y, z, longest, gap=0.21, step=0.13):
    """Lichtervorhang: dicht an dicht hängende Ketten verschiedener Länge."""
    for x in np.arange(x0 + gap / 2, x1, gap):
        length = longest * rng.choice([0.3, 0.5, 0.75, 1.0], p=[0.3, 0.3, 0.25, 0.15]) * rng.uniform(0.85, 1.1)
        chains.dots([(x + rng.normal(0, 0.012), y, z - 0.08 - i * step) for i in range(max(2, int(length / step)))])


def balcony(x, z, w, yf, deep=0.7):
    box(hotel, (x - w / 2, x + w / 2), (yf - deep, yf), (z - 0.3, z - 0.12), HM["trim"])
    rail = z + 0.85
    box(hotel, (x - w / 2, x + w / 2), (yf - deep, yf - deep + 0.05), (rail, rail + 0.05), HM["iron"])
    for side in (-1, 1):
        box(hotel, sorted((x + side * w / 2, x + side * (w / 2 - 0.05))), (yf - deep, yf), (rail, rail + 0.05), HM["iron"])
    for bx in np.arange(x - w / 2 + 0.08, x + w / 2, 0.17):
        box(hotel, (bx - 0.015, bx + 0.015), (yf - deep + 0.01, yf - deep + 0.04), (z - 0.12, rail), HM["iron"])
    chains.line((x - w / 2, yf - deep - 0.03, rail + 0.08), (x + w / 2, yf - deep - 0.03, rail + 0.08), 0.12)


def window(x, z, w, h, yf, arch=True, bright=1.0, bars=(1, 1), deck=False, cap=False, outline=False):
    """Fenster auf der Fassade bei y = yf. bright 0 ist dunkel, bars zählt senkrechte und waagerechte Sprossen."""
    r, y = w / 2, yf - 0.02
    body = h - r if arch else h
    shape = [(x - r, z), (x + r, z)]
    shape += [(x + r * math.cos(a), z + body + r * math.sin(a)) for a in np.linspace(0, math.pi, 13)] if arch else [(x + r, z + body), (x - r, z + body)]
    before = panes.count
    panes.add([(px, y, pz) for px, pz in shape], [list(range(len(shape)))])
    pane_bright.extend([bright] * (panes.count - before))
    pane_uv.extend([((px - x) / r, (pz - z) / h, 0.0) for px, pz in shape])
    t, d = HM["trim"], HM["dark"]
    for side in (-1, 1):
        box(hotel, sorted((x + side * r, x + side * (r + 0.17))), (yf - 0.13, yf), (z, z + body), t)
    box(hotel, (x - r - 0.32, x + r + 0.32), (yf - 0.24, yf), (z - 0.2, z), t)
    if arch:
        tube(hotel, [(x + (r + 0.085) * math.cos(a), yf - 0.07, z + body + (r + 0.085) * math.sin(a)) for a in np.linspace(0, math.pi, 13)], [0.1] * 13, 6, HM["round"])
        box(hotel, (x - 0.14, x + 0.14), (yf - 0.2, yf), (z + h, z + h + 0.32), t)
        box(hotel, (x - r, x + r), (yf - 0.06, yf - 0.02), (z + body - 0.035, z + body + 0.035), d)
    else:
        box(hotel, (x - r - 0.25, x + r + 0.25), (yf - 0.2, yf), (z + h, z + h + 0.22), t)
        if cap:
            prism(hotel, [(x - r - 0.3, z + h + 0.32), (x + r + 0.3, z + h + 0.32), (x, z + h + 0.85)], yf - 0.22, yf, t)
    for i in range(1, bars[0] + 1):
        bx = x - r + w * i / (bars[0] + 1)
        top = z + body + (math.sqrt(max(r * r - (bx - x) ** 2, 0)) if arch else 0)
        box(hotel, (bx - 0.035, bx + 0.035), (yf - 0.06, yf - 0.02), (z, top), d)
    for j in range(1, bars[1] + 1):
        bz = z + body * j / (bars[1] + 1)
        box(hotel, (x - r, x + r), (yf - 0.06, yf - 0.02), (bz - 0.03, bz + 0.03), d)
    if deck:
        balcony(x, z, w + 1.1, yf)
    if outline and arch:
        chains.line((x - r - 0.2, yf - 0.2, z), (x - r - 0.2, yf - 0.2, z + body), 0.13)
        chains.line((x + r + 0.2, yf - 0.2, z), (x + r + 0.2, yf - 0.2, z + body), 0.13)
        chains.arc(x, yf - 0.2, z + body, r + 0.2, 0, math.pi, 0.13)


def glow_level():
    """Die meisten Zimmer sind hell, manche gedämpft, wenige dunkel."""
    return float(rng.choice([1.0, 0.8, 0.55, 0.3, 0.05], p=[0.34, 0.26, 0.2, 0.12, 0.08]))


def mansard(x0, x1, yf, rise, back):
    """Steiles Schieferdach hinter dem Gesims."""
    low, high = EAVE + 0.3, EAVE + rise
    hotel.add([(x, y, z) for x in (x0, x1) for y, z in ((yf + 0.35, low), (yf + back, high), (14.0, low), (14.0, high))], CUBE, HM["slate"])
    box(hotel, (x0, x1), (yf + back - 0.12, yf + back + 0.12), (high - 0.05, high + 0.22), HM["trim"])
    chains.line((x0 + 0.1, yf + back - 0.15, high + 0.3), (x1 - 0.1, yf + back - 0.15, high + 0.3), 0.14)


for x0, x1, yf in SEGMENTS:
    centre, corner = yf == -OUT, yf == -PAV_OUT
    box(hotel, (x0, x1), (yf, 14.0), (0, EAVE), HM["wall"])
    box(hotel, (x0, x1), (yf - 0.07, yf), (0, G), HM["rustic"])
    box(hotel, (x0 - 0.1, x1 + 0.1), (yf - 0.32, yf), (G - 0.15, G + 0.2), HM["trim"])
    for level in (1, 2):
        box(hotel, (x0, x1), (yf - 0.15, yf), (G + level * F - 0.1, G + level * F + 0.1), HM["trim"])
    box(hotel, (x0 - 0.15, x1 + 0.15), (yf - 0.42, yf), (EAVE - 0.55, EAVE - 0.22), HM["trim"])
    box(hotel, (x0 - 0.25, x1 + 0.25), (yf - 0.7, yf), (EAVE - 0.22, EAVE + 0.3), HM["trim"])
    # Lichtervorhänge unter jedem Gesims, am Hauptgesims am längsten
    if not centre:
        curtain(x0, x1, yf - 0.36, G - 0.15, 1.5)
    else:
        curtain(x0, -ROOF_X - 0.2, yf - 0.36, G - 0.15, 1.5), curtain(ROOF_X + 0.2, x1, yf - 0.36, G - 0.15, 1.5)
    for level in (1, 2):
        curtain(x0, x1, yf - 0.2, G + level * F - 0.1, 1.3)
    curtain(x0 - 0.2, x1 + 0.2, yf - 0.75, EAVE - 0.22, 2.7 if centre or corner else 2.2)
    mansard(x0, x1, yf, 7.2 if corner else 5.6 if centre else 4.3, 1.8 if corner else 2.6)

# Seitenflügel und Pavillons: Achsen mit Fenstern, dazwischen flache Pfeiler mit Lichterlinien
WING_BAYS = [9.45, 13.25, 17.05]
for side in (-1, 1):
    for bay in WING_BAYS + [21.0]:
        x, yf = side * bay, (-PAV_OUT if bay > PAV else 0.0)
        window(x, 1.0, 2.0, 3.7, yf - 0.07, bright=1.25, bars=(1, 2))
        window(x, G + 1.0, 1.6, 2.7, yf, bright=glow_level(), deck=True, outline=True)
        window(x, G + F + 0.95, 1.5, 2.3, yf, arch=False, bright=glow_level(), cap=True)
        window(x, G + 2 * F + 0.95, 1.5, 2.1, yf, arch=False, bright=glow_level())
        # Gaube mit rundem Fenster
        dz = EAVE + 1.15
        box(hotel, (x - 0.75, x + 0.75), (yf + 0.7, yf + 2.4), (dz, dz + 1.9), HM["trim"])
        prism(hotel, [(x - 0.95, dz + 1.9), (x + 0.95, dz + 1.9), (x, dz + 2.55)], yf + 0.6, yf + 2.4, HM["slate"])
        before = panes.count
        panes.add([(x + 0.45 * math.cos(a), yf + 0.68, dz + 1.0 + 0.45 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)], [list(range(16))])
        pane_bright.extend([glow_level()] * (panes.count - before))
        pane_uv.extend([(0.0, 0.5, 1.0)] * (panes.count - before))
        chains.arc(x, yf + 0.62, dz + 1.0, 0.62, 0, 2 * math.pi, 0.14)
    for px in (7.95, 11.35, 15.15, 18.6, 19.4, 22.6):
        x, yf = side * px, (-PAV_OUT if px > PAV else 0.0)
        box(hotel, (x - 0.3, x + 0.3), (yf - 0.18, yf), (G + 0.2, EAVE - 0.55), HM["trim"])
        box(hotel, (x - 0.4, x + 0.4), (yf - 0.26, yf), (EAVE - 1.1, EAVE - 0.55), HM["trim"])
        for edge_x in (x - 0.34, x + 0.34):
            chains.line((edge_x, yf - 0.24, G + 0.4), (edge_x, yf - 0.24, EAVE - 1.2), 0.15)
    # Lichternetz über den Pavillons
    grid_x, grid_z = np.meshgrid(np.arange(PAV + 0.6, HALF - 0.3, 0.42), np.arange(G + 0.6, EAVE - 3.2, 0.42))
    net = np.stack([side * (grid_x.ravel() + rng.normal(0, 0.06, grid_x.size)), np.full(grid_x.size, -PAV_OUT - 0.26), grid_z.ravel() + rng.normal(0, 0.06, grid_x.size)], -1)
    chains.dots(net[rng.random(len(net)) < 0.55])

# Mittelbau: drei Türen, darüber drei große Fenster zwischen vier Säulen
for x in (-4.6, 0.0, 4.6):
    window(x, LAND, 2.7, 3.9, -OUT - 0.07, bright=1.7, bars=(1, 0))
    window(x, G + 0.9, 2.3, 3.0, -OUT, bright=1.0, deck=True, outline=True)
    window(x, G + F + 0.9, 2.0, 2.5, -OUT, bright=glow_level(), outline=True)
    window(x, G + 2 * F + 0.9, 2.0, 2.2, -OUT, arch=False, bright=glow_level(), cap=True)
for x in (-6.9, -2.3, 2.3, 6.9):
    tube(hotel, [(x, -OUT - 0.5, G + 0.75), (x, -OUT - 0.5, G + 2 * F - 0.75)], [0.4, 0.34], 18, HM["round"])
    box(hotel, (x - 0.52, x + 0.52), (-OUT - 1.02, -OUT), (G + 0.2, G + 0.75), HM["trim"])
    box(hotel, (x - 0.5, x + 0.5), (-OUT - 1.0, -OUT), (G + 2 * F - 0.75, G + 2 * F - 0.1), HM["trim"])
    for a in np.linspace(0, 2 * math.pi, 5)[:-1]:  # Lichterspirale um jede Säule
        turn = np.linspace(0, 1, 60)
        chains.dots(np.stack([x + 0.44 * np.cos(a + turn * 9), -OUT - 0.5 - 0.44 * np.abs(np.sin(a + turn * 9)), G + 0.8 + turn * (2 * F - 1.6)], -1))
box(hotel, (-MID - 0.2, MID + 0.2), (-OUT - 1.15, -OUT), (G + 2 * F - 0.1, G + 2 * F + 0.3), HM["trim"])
curtain(-MID, MID, -OUT - 1.2, G + 2 * F - 0.1, 1.2)

# Giebel mit Uhr über dem Mittelbau
GABLE_Y, CLOCK_Z, CLOCK_R = -OUT - 0.1, EAVE + 3.1, 1.45
arc = [(4.6 * math.cos(a), EAVE + 2.3 + 3.0 * math.sin(a)) for a in np.linspace(0, math.pi, 25)]
prism(hotel, [(-4.6, EAVE + 0.3), (4.6, EAVE + 0.3)] + arc, GABLE_Y, GABLE_Y + 0.9, HM["wall"])
tube(hotel, [(x, GABLE_Y - 0.05, z) for x, z in arc], [0.16] * len(arc), 8, HM["round"])
chains.arc(0, GABLE_Y - 0.25, EAVE + 2.3, 4.85, 0, math.pi, 0.13, squash=3.0 / 4.6)
for side in (-1, 1):
    chains.line((side * 4.85, GABLE_Y - 0.25, EAVE + 0.5), (side * 4.85, GABLE_Y - 0.25, EAVE + 2.3), 0.13)
tube(hotel, [(CLOCK_R * 1.06 * math.cos(a), GABLE_Y - 0.05, CLOCK_Z + CLOCK_R * 1.06 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 33)], [0.09] * 33, 6, HM["brass"])
before = panes.count
panes.add([(CLOCK_R * math.cos(a), GABLE_Y - 0.03, CLOCK_Z + CLOCK_R * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 40, endpoint=False)], [list(range(40))])
pane_bright.extend([0.85] * (panes.count - before))
pane_uv.extend([(0.0, 0.5, 1.0)] * (panes.count - before))
for hour in range(12):
    a = hour * math.pi / 6
    out_dir = np.array([math.sin(a), 0, math.cos(a)])
    long = 0.2 if hour % 3 == 0 else 0.11
    brick(hotel, np.array([0, GABLE_Y - 0.05, CLOCK_Z]) + out_dir * (CLOCK_R - 0.12 - long), np.cross(out_dir, (0, 1, 0)) * 0.035, (0, 0.012, 0), out_dir * long, HM["dark"])
chains.arc(0, GABLE_Y - 0.25, CLOCK_Z, CLOCK_R + 0.28, 0, 2 * math.pi, 0.13)


def clock_hand(name, length, width):
    hand = Mesh()
    box(hand, (-width, width), (-0.012, 0.012), (-0.15, length), 0)
    return place(hand.build(name, [DARK]), (0, GABLE_Y - 0.08, CLOCK_Z))


hour_hand, minute_hand = clock_hand("Stundenzeiger", 0.78, 0.055), clock_hand("Minutenzeiger", 1.22, 0.035)

# Treppe, Podest und roter Teppich
for i in range(STEPS):
    box(hotel, (-7.2, 7.2), (FOOT_Y + i * STEP_D, -OUT), (i * STEP_H, (i + 1) * STEP_H), HM["step"])
    box(hotel, (-1.4, 1.4), (FOOT_Y + i * STEP_D - 0.012, -OUT - 0.08), (i * STEP_H, (i + 1) * STEP_H + 0.02), HM["carpet"])
box(hotel, (-1.4, 1.4), (-60.0, FOOT_Y), (0, 0.025), HM["carpet"])
for side in (-1, 1):  # Wangen der Treppe mit Kugelleuchten
    box(hotel, sorted((side * 7.2, side * 7.95)), (FOOT_Y - 0.5, -OUT), (0, LAND + 0.55), HM["step"])
    box(hotel, sorted((side * 7.1, side * 8.05)), (FOOT_Y - 0.6, FOOT_Y + 0.35), (LAND + 0.55, LAND + 0.75), HM["trim"])

# Vordach aus Eisen und Glas, getragen von zwei schlanken Säulen
box(hotel, (-ROOF_X, ROOF_X), (ROOF_Y, ROOF_Y + 0.16), (ROOF_Z - 0.05, ROOF_Z + 0.42), HM["iron"])
for side in (-1, 1):
    box(hotel, sorted((side * ROOF_X, side * (ROOF_X - 0.14))), (ROOF_Y, -OUT), (ROOF_Z - 0.02, ROOF_Z + 0.36), HM["iron"])
    post = (side * (ROOF_X - 0.3), ROOF_Y + 0.35)
    tube(hotel, [(*post, 0), (*post, 0.5), (*post, ROOF_Z)], [0.13, 0.075, 0.065], 10, HM["iron"])
    ball(hotel, (*post, 0.55), (0.12, 0.12, 0.07), HM["brass"], 10)
    tube(hotel, [(*post, ROOF_Z - 1.0), (post[0] - side * 0.5, post[1], ROOF_Z - 0.3), (post[0] - side * 1.1, post[1], ROOF_Z)], [0.03] * 3, 6, HM["iron"], steps=4)
RIBS = np.linspace(-ROOF_X + 0.07, ROOF_X - 0.07, 9)
for x in RIBS:
    box(hotel, (x - 0.045, x + 0.045), (ROOF_Y, -OUT), (ROOF_Z + 0.1, ROOF_Z + 0.26), HM["iron"])
    chains.line((x, ROOF_Y + 0.3, ROOF_Z + 0.04), (x, -OUT - 0.3, ROOF_Z + 0.04), 0.62)
box(hotel, (-ROOF_X, ROOF_X), (ROOF_Y, -OUT), (ROOF_Z + 0.26, ROOF_Z + 0.29), HM["glass"])
chains.line((-ROOF_X, ROOF_Y - 0.05, ROOF_Z - 0.1), (ROOF_X, ROOF_Y - 0.05, ROOF_Z - 0.1), 0.11)
# Tannengirlande mit Kugeln an der Vorderkante
for a, b in zip(RIBS[:-1:2], RIBS[2::2]):
    swag = [(a + (b - a) * u, ROOF_Y - 0.14, ROOF_Z + 0.1 - 0.42 * 4 * u * (1 - u)) for u in np.linspace(0, 1, 15)]
    tube(hotel, swag, [0.1] + [0.15] * 13 + [0.1], 9, HM["garland"], ridges=0.5, seed=a)
    for j, p in enumerate(swag[1:-1:2]):
        ball(hotel, (p[0] + rng.normal(0, 0.05), p[1] - 0.12, p[2] - 0.1), 0.085, (HM["brass"], HM["silver"], HM["red"])[j % 3], 12)
    chains.dots([(p[0], p[1] - 0.17, p[2] + 0.06) for p in swag[::1]])
    ball(hotel, (a, ROOF_Y - 0.16, ROOF_Z + 0.16), (0.16, 0.1, 0.16), HM["red"], 12)
ball(hotel, (RIBS[-1], ROOF_Y - 0.16, ROOF_Z + 0.16), (0.16, 0.1, 0.16), HM["red"], 12)

# Die Tafel: dunkles Brett im Messingrahmen, davor das Raster der Glühlampen, außen ein Lauflicht
SIGN_W, SIGN_H = (COLS - 1) * PITCH / 2 + 0.52, (ROWS - 1) * PITCH / 2 + 0.44
box(hotel, (-SIGN_W, SIGN_W), (SIGN_Y, SIGN_Y + 0.2), (SIGN_Z - SIGN_H, SIGN_Z + SIGN_H), HM["board"])
for z0, z1 in ((SIGN_Z - SIGN_H - 0.13, SIGN_Z - SIGN_H), (SIGN_Z + SIGN_H, SIGN_Z + SIGN_H + 0.13)):
    box(hotel, (-SIGN_W - 0.13, SIGN_W + 0.13), (SIGN_Y - 0.07, SIGN_Y + 0.24), (z0, z1), HM["brass"])
for side in (-1, 1):
    box(hotel, sorted((side * SIGN_W, side * (SIGN_W + 0.13))), (SIGN_Y - 0.07, SIGN_Y + 0.24), (SIGN_Z - SIGN_H, SIGN_Z + SIGN_H), HM["brass"])
    tube(hotel, [(side * 2.4, SIGN_Y + 0.25, SIGN_Z + 0.6), (side * 2.4, ROOF_Y + 2.2, ROOF_Z + 0.3)], [0.035] * 2, 6, HM["iron"])
crest = [(1.5 * math.cos(a), SIGN_Z + SIGN_H + 0.13 + 0.62 * math.sin(a)) for a in np.linspace(0, math.pi, 17)]
prism(hotel, crest, SIGN_Y - 0.05, SIGN_Y + 0.2, HM["brass"])
ball(hotel, (0, SIGN_Y - 0.08, SIGN_Z + SIGN_H + 0.4), (0.2, 0.05, 0.2), HM["red"], 14)

frame_run = []
corners = [(-SIGN_W - 0.065, SIGN_Z - SIGN_H - 0.065), (SIGN_W + 0.065, SIGN_Z - SIGN_H - 0.065), (SIGN_W + 0.065, SIGN_Z + SIGN_H + 0.065), (-SIGN_W - 0.065, SIGN_Z + SIGN_H + 0.065)]
for (ax, az), (bx, bz) in zip(corners, corners[1:] + corners[:1]):
    count = round(math.hypot(bx - ax, bz - az) / 0.2)
    frame_run += [(ax + (bx - ax) * i / count, SIGN_Y - 0.1, az + (bz - az) * i / count) for i in range(count)]
chase = Mesh()
balls(chase, frame_run, 0.045, 0, 8)
chase_me = chase.build("Lauflicht", [CHASE], (0,))
per_point(chase_me, "lauf", np.repeat(np.arange(len(frame_run)) / len(frame_run), chase.count // len(frame_run)))
place(chase_me).visible_shadow = False

bulb_grid = [(c, r) for r in range(ROWS) for c in range(COLS)]
bulb_at = np.array([((c - (COLS - 1) / 2) * PITCH, SIGN_Y - 0.05, SIGN_Z + ((ROWS - 1) / 2 - r) * PITCH) for c, r in bulb_grid])


def shown(text, first_col):
    """Welche Lampen leuchten, wenn text ab Spalte first_col auf der Tafel steht."""
    on = np.zeros((ROWS, COLS), bool)
    for i, digit in enumerate(text):
        on[:, first_col + 6 * i:first_col + 6 * i + 5] = GLYPHS[digit]
    return on


COUNT_SHOWN = {n: shown(str(n), (COLS - (6 * len(str(n)) - 1)) // 2) for n in range(1, COUNT + 1)}
# Nach der Zehn kommt als elftes Muster eine Reihe aus drei Sternen (nur mit GRANDHOTEL_STERNE zu sehen)
STAR = np.array([[c == "#" for c in row] for row in "...#... .#.#.#. ..###.. ####### ..###.. .#.#.#. ...#...".split()])
COUNT_SHOWN[COUNT + 1] = np.zeros((ROWS, COLS), bool)
for first in (0, 8, 16):
    COUNT_SHOWN[COUNT + 1][:, first:first + 7] = STAR
takte = sum(COUNT_SHOWN[n].astype(int) << (n - 1) for n in COUNT_SHOWN)
ziffern = np.zeros((ROWS, COLS), int)
stelle = np.full((ROWS, COLS), -1)
for slot in range(4):
    stelle[:, 6 * slot:6 * slot + 5] = slot
    for digit in range(10):
        ziffern[:, 6 * slot:6 * slot + 5] += GLYPHS[str(digit)].astype(int) << digit
bulbs = Mesh()
balls(bulbs, bulb_at, 0.082, 0, 10)
bulb_me = bulbs.build("Glühlampen", [BULB], (0,))
each = bulbs.count // len(bulb_grid)
for name, values in (("takte", takte), ("ziffern", ziffern), ("stelle", stelle)):
    per_point(bulb_me, name, np.repeat(values.ravel(), each))
per_point(bulb_me, "zufall", np.repeat(rng.random(len(bulb_grid)), each))
place(bulb_me).visible_shadow = False
sockets = Mesh()  # Fassungen
for p in bulb_at:
    tube(sockets, [p + (0, 0.05, 0), p + (0, 0.012, 0)], [0.1, 0.1], 8, 0)
place(sockets.build("Fassungen", [BRASS], (0,)))
# Der Schein der leuchtenden Lampen auf Brett und Rahmen. Er reicht bewusst nicht weit: Die Ziffernbilder der Karte
# sollen nur die Tafel und ihre nächste Umgebung aufhellen, vier davon liegen übereinander.
GLOW_PER_BULB = 1.6
count_glow = lamp((0, SIGN_Y - 0.5, SIGN_Z), 0, (1.0, 0.74, 0.4), 0.5, reach=3.4)  # Schein der Countdown-Zahl
digit_glow = lamp((0, SIGN_Y - 0.5, SIGN_Z), 0, (1.0, 0.74, 0.4), 0.5, reach=3.4)  # Schein einer Ziffer des Jahres
for glow in (count_glow, digit_glow):
    glow.data.use_shadow = False

# Nachbarhäuser als dunkle Kulisse mit wenigen hellen Fenstern
for side in (-1, 1):
    for x0, width, height in ((24.5, 15.0, 15.5), (40.5, 18.0, 19.0), (60.0, 22.0, 14.0)):
        a, b = sorted((side * x0, side * (x0 + width)))
        box(hotel, (a, b), (3.0, 20.0), (0, height), HM["far"])
        box(hotel, (a - 0.2, b + 0.2), (2.6, 20.0), (height, height + 0.5), HM["far"])
        box(hotel, (a + 1.0, b - 1.0), (5.0, 20.0), (height + 0.5, height + 3.0), HM["slate"])
        chains.line((a, 2.5, height + 0.6), (b, 2.5, height + 0.6), 0.3)
        for wx in np.arange(a + 1.6, b - 1.0, 2.6):
            for wz in np.arange(4.6, height - 2.0, 3.4):
                before = panes.count
                panes.add([(wx - 0.5, 2.97, wz), (wx + 0.5, 2.97, wz), (wx + 0.5, 2.97, wz + 1.8), (wx - 0.5, 2.97, wz + 1.8)], [[0, 1, 2, 3]])
                pane_bright.extend([float(rng.choice([0.0, 0.0, 0.03, 0.07, 0.13]))] * (panes.count - before))
                pane_uv.extend([(0.0, 0.5, 1.0)] * (panes.count - before))

place(hotel.build("Hotel", HOTEL_MATS, (7, 12, 13, 14)))
pane_me = panes.build("Scheiben", [PANE], ())
per_point(pane_me, "hell", pane_bright)
for i, name in enumerate(("u", "v", "art")):
    per_point(pane_me, name, [uv[i] for uv in pane_uv])
place(pane_me)

# ---------------------------------------------------------------- Platz, Absperrung, Kandelaber
ground = Mesh()
ground.add([(-160, -130, 0), (160, -130, 0), (160, 30, 0), (-160, 30, 0)], [[0, 1, 2, 3]])
place(ground.build("Platz", [COBBLE]))

ROPE_X = 1.85
rope_posts = np.arange(FOOT_Y - 0.9, -58, -2.7)  # so versetzt, dass im Querformat kein Pfosten vor Fuchs und Hase steht
barrier = Mesh()
for side in (-1, 1):
    for y in rope_posts:
        tube(barrier, [(side * ROPE_X, y, 0.02), (side * ROPE_X, y, 0.06), (side * ROPE_X, y, 0.97)], [0.16, 0.035, 0.03], 12, 0)
        ball(barrier, (side * ROPE_X, y, 1.0), 0.06, 0, 12)
    for a, b in zip(rope_posts[:-1], rope_posts[1:]):
        if not tall and side > 0 and b < PAIR_Y - 4.2 < a:
            continue  # Im Querformat ist dieses Seil ausgehängt: Es hinge sonst genau vor Fuchs und Hase.
        tube(barrier, [(side * ROPE_X, a + (b - a) * u, 0.93 - 0.3 * 4 * u * (1 - u)) for u in np.linspace(0, 1, 11)], [0.028] * 11, 8, 1)
place(barrier.build("Absperrung", [BRASS, CARPET], (0, 1)))


def candelabra(x, y, energy, shadow=False):
    """Laterne mit vier Glaskugeln."""
    post = Mesh()
    tube(post, [(0, 0, 0), (0, 0, 0.5), (0, 0, 3.35)], [0.14, 0.07, 0.055], 10, 0)
    ball(post, (0, 0, 0.55), (0.12, 0.12, 0.08), 0, 10)
    for a in (0.5, 2.6, 4.7):
        c, s = math.cos(a), math.sin(a)
        tube(post, [(0, 0, 3.0), (c * 0.32, s * 0.32, 3.1), (c * 0.55, s * 0.55, 3.42)], [0.028] * 3, 6, 0, steps=4)
        ball(post, (c * 0.55, s * 0.55, 3.63), 0.2, 1, 14)
    ball(post, (0, 0, 3.62), 0.25, 1, 14)
    place(post.build("Kandelaber", [IRON, GLOBE], (1,)), (x, y, 0)).visible_shadow = False
    light = lamp((x, y, 3.7), energy, (1.0, 0.72, 0.42), 0.3, reach=34)
    light.data.use_shadow = shadow


for i, y in enumerate((-13.5, -25.0, -38.0, -52.0, -67.0)):
    for side in (-1, 1):
        if side > 0 and i == 0 and not tall:
            continue  # stünde im Querformat hinter dem Gruß und überstrahlte den Text
        candelabra(side * 10.5, y, 150)
for side in (-1, 1):  # Kugelleuchten auf den Treppenwangen
    ball_post = Mesh()
    tube(ball_post, [(0, 0, 0), (0, 0, 0.5)], [0.07, 0.05], 8, 0)
    ball(ball_post, (0, 0, 0.72), 0.26, 1, 14)
    place(ball_post.build("Kugelleuchte", [IRON, GLOBE], (1,)), (side * 7.58, FOOT_Y - 0.12, LAND + 0.75)).visible_shadow = False
    lamp((side * 7.58, FOOT_Y - 0.3, LAND + 1.6), 70, (1.0, 0.72, 0.42), 0.3, reach=20).data.use_shadow = False

for x in (-3.9, 0.0, 3.9):  # Laternen unter dem Vordach
    hang(x, -5.2, ROOF_Z + 0.1, 0.45, 50, 1.5)

# ---------------------------------------------------------------- Die Limousine (eigene Form ohne Vorbild), Heck zur Kamera
CAR_AT, CAR_TURN, CAR_L, CAR_W = (-6.2, -25.6, 0.0), 0.1, 5.8, 1.94
car = Mesh()
s_all = np.linspace(0, 1, 49)
top_line = np.interp(s_all, [0, 0.03, 0.15, 0.3, 0.44, 0.6, 0.72, 0.97, 1.0], [0.74, 0.98, 1.04, 1.42, 1.47, 1.41, 1.02, 0.88, 0.68])
low_line = np.interp(s_all, [0, 0.04, 0.96, 1.0], [0.5, 0.3, 0.3, 0.48])
half_line = CAR_W / 2 * np.interp(s_all, [0, 0.05, 0.5, 0.95, 1.0], [0.8, 0.97, 1.0, 0.96, 0.78])
ring_a = np.linspace(0, 2 * math.pi, 28, endpoint=False)
rings = []
for s, top, low, half in zip(s_all, top_line, low_line, half_line):
    mid, tall_half = (top + low) / 2, (top - low) / 2
    cx, sz = np.cos(ring_a), np.sin(ring_a)
    x = half * np.sign(cx) * np.abs(cx) ** 0.4
    z = mid + tall_half * np.sign(sz) * np.abs(sz) ** 0.55
    belt = min(1.02, top)
    x = x * (1 - 0.2 * np.clip((z - belt) / max(top - belt, 0.05), 0, 1) * (top > 1.1))  # die Kabine zieht sich nach oben ein
    rings.append(np.stack([x, np.full(28, s * CAR_L), z], -1))
rings = np.array(rings)
idx = np.arange(rings.shape[0] * 28).reshape(-1, 28)
nxt = np.roll(idx, -1, 1)
quads = np.stack([idx[:-1], nxt[:-1], nxt[1:], idx[1:]], -1).reshape(-1, 4)
centers = rings.reshape(-1, 3)[quads].mean(1)
cabin = (centers[:, 1] > 0.17 * CAR_L) & (centers[:, 1] < 0.71 * CAR_L) & (centers[:, 2] > 1.07) & (centers[:, 2] < 1.4)
pillar = (np.abs(centers[:, 1] / CAR_L - 0.45) < 0.012) | (np.abs(centers[:, 1] / CAR_L - 0.31) < 0.008)
car.add(rings.reshape(-1, 3), quads[~cabin | pillar], 0)
car.add(rings.reshape(-1, 3), quads[cabin & ~pillar], 1)
for end in (0, -1):
    car.add(rings[end], [list(range(28))], 0)
for side in (-1, 1):
    for s in (0.17, 0.81):
        wx, wy = side * (CAR_W / 2 - 0.13), s * CAR_L
        tube(car, [(wx - 0.12, wy, 0.35), (wx + 0.12, wy, 0.35)], [0.35, 0.35], 24, 3)
        ball(car, (wx + side * 0.115, wy, 0.35), (0.02, 0.2, 0.2), 2, 16)
    box(car, sorted((side * 0.3, side * 0.84)), (-0.05, 0.03), (0.8, 0.9), 4)  # Rücklicht als schlichter Balken
tube(car, [(-0.9, -0.02, 0.52), (0.9, -0.02, 0.52)], [0.035] * 2, 8, 2)
car_ob = place(car.build("Limousine", [CAR_PAINT, CAR_GLASS, CHROME, TIRE, TAIL], (0, 1, 2, 3)), CAR_AT, (0, 0, CAR_TURN))
for side in (-1, 1):
    tail = lamp((side * 0.6, -0.5, 0.75), 16, (1.0, 0.05, 0.02), 0.2, reach=7)
    tail.parent, tail.data.use_shadow = car_ob, False

# ---------------------------------------------------------------- Geschmückte Bäume
tree_lamps = []
TREES = [(-7.7, -10.3, 1.3), (7.7, -10.3, 1.3)]
if DRAFT:
    for x, y, size in TREES:
        place(fir(TREE_H, 12, 9, 8, 0, 0.3, seed=3).build("Baum", [NEEDLE_HERO, SNOW, BARK], (1, 2)), (x, y, 0), scale=size)
else:
    for x, y, size in TREES:
        tree_lamps += christmas_tree(rng, (x, y, 0.0), size, third=SILVER)
# kleinere Lichterbäume vor den Seitenflügeln
small_tips = []
small_tree = fir(TREE_H, 16, 11, 12, 0 if DRAFT else 14, 0.3, seed=5, tips=small_tips).build("Lichterbaum", [NEEDLE, SNOW, BARK], (1, 2))
for side in (-1, 1):
    for x, size in ((11.4, 0.66), (15.2, 0.6), (19.2, 0.7)):
        place(small_tree, (side * x, -2.3, 0.0), (0, 0, x), size)
        tips = np.array([p for p, _, _ in small_tips])
        chains.dots((tips[rng.random(len(tips)) < 0.7] * (0.92, 0.92, 1.0)) * size + (side * x, -2.3, 0.03))
        tub = Mesh()
        tube(tub, [(0, 0, 0), (0, 0, 0.55)], [0.5, 0.62], 12, 0)
        place(tub.build("Kübel", [BRASS]), (side * x, -2.3, 0))

chains.build("Lichterketten", FAIRY, 0.034)

# ---------------------------------------------------------------- Funkenfontänen und Goldkonfetti
def geometry_nodes(name):
    group = bpy.data.node_groups.new(name, "GeometryNodeTree")
    group.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    group.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    k = Nodes(group)
    out = k.new("NodeGroupOutput")
    out.is_active_output = True

    def named(attribute, kind="FLOAT"):
        node = k.new("GeometryNodeInputNamedAttribute", data_type=kind)
        node.inputs["Name"].default_value = attribute
        return node.outputs["Attribute"]

    frame = k.new("GeometryNodeInputSceneTime").outputs["Frame"]
    loops = k.math("DIVIDE", k.math("SUBTRACT", frame, float(FILM)), float(LOOP))  # 0 am Ende des Films, 1 eine Schleife später
    return group, k, k.new("NodeGroupInput").outputs[0], out.inputs[0], named, loops, frame


def scatter(k, points, shape, size, rotation=None):
    """Setzt auf jeden Punkt eine Kopie von shape."""
    source = k.new("GeometryNodeObjectInfo")
    source.inputs["Object"].default_value = shape
    copies = k.new("GeometryNodeInstanceOnPoints")
    k.put(copies.inputs["Points"], points)
    k.put(copies.inputs["Instance"], source.outputs["Geometry"])
    k.put(copies.inputs["Rotation"], rotation)
    k.put(copies.inputs["Scale"], k.xyz(size, size, size))
    real = k.new("GeometryNodeRealizeInstances")
    k.put(real.inputs["Geometry"], copies.outputs[0])
    return real.outputs[0]


def points_object(name, group, rows):
    me = bpy.data.meshes.new(name)
    me.from_pydata(rows.pop("position").tolist(), [], [])
    for attribute, values in rows.items():
        kind = "FLOAT" if values.ndim == 1 else "FLOAT_VECTOR"
        me.attributes.new(attribute, kind, "POINT").data.foreach_set("value" if kind == "FLOAT" else "vector", values.ravel())
    ob = place(me)
    ob.modifiers.new(name, "NODES").node_group = group
    ob.visible_shadow = False
    return ob


spark_shape = Mesh()
ball(spark_shape, (0, 0, 0), 1, 0, 6)
spark_shape = place(spark_shape.build("Funke", [SPARK], (0,)), (0, 0, -60))
spark_shape.hide_render = True
flake_shape = bpy.data.meshes.new("Konfetti")
flake_shape.from_pydata([(-0.6, -1, 0), (0.6, -1, 0), (0.6, 1, 0), (-0.6, 1, 0)], [], [(0, 1, 2, 3)])
flake_shape.materials.append(CONFETTI)
flake_shape = place(flake_shape, (0, 0, -60))
flake_shape.hide_render = True


def spark_nodes():
    """Jeder Punkt ist ein Funke, der hochschießt und fällt. Ein Flug dauert einen ganzen Bruchteil der Schleife ("runden"
    Flüge je Schleife), damit sich das Bild nach jeder Schleife wiederholt. Flüge, die vor Mitternacht begonnen hätten, bleiben unsichtbar."""
    group, k, geo, result, named, loops, frame = geometry_nodes("Funken")
    u = k.math("FRACT", k.math("MULTIPLY_ADD", loops, named("runden"), named("start")))
    life = k.math("DIVIDE", float(LOOP), named("runden"))
    age = k.math("DIVIDE", k.math("MULTIPLY", u, life), float(FPS))
    alive = k.math("GREATER_THAN", k.math("SUBTRACT", frame, k.math("MULTIPLY", u, life)), ZERO - 0.5)
    moved = k.new("GeometryNodeSetPosition")
    k.put(moved.inputs["Geometry"], geo)
    k.put(moved.inputs["Offset"], k.vec("ADD", k.vec("SCALE", named("schub", "FLOAT_VECTOR"), scale=age), k.xyz(0.0, 0.0, k.math("MULTIPLY", k.math("MULTIPLY", age, age), -4.9))))
    size = k.math("MULTIPLY", k.math("MULTIPLY", named("gross"), alive), k.math("MULTIPLY", k.remap(u, 0.0, 0.05), k.remap(u, 0.5, 1.0, 1.0, 0.0)))
    k.l.new(scatter(k, moved.outputs[0], spark_shape, size), result)
    return group


FOUNTAINS = [(-2.55, FOOT_Y - 0.45, 0.0), (2.55, FOOT_Y - 0.45, 0.0), (-4.2, ROOF_Y + 0.5, ROOF_Z + 0.3), (4.2, ROOF_Y + 0.5, ROOF_Z + 0.3)]
per = 90 if DRAFT else 420
sr = np.random.default_rng(31)
spark_rows = dict(
    position=np.repeat([(x, y, z + 0.32) for x, y, z in FOUNTAINS], per, 0),
    runden=sr.choice([3.0, 4.0, 5.0], per * len(FOUNTAINS), p=[0.5, 0.3, 0.2]),
    start=sr.random(per * len(FOUNTAINS)),
    schub=np.stack([sr.normal(0, 0.3, per * len(FOUNTAINS)), sr.normal(0, 0.3, per * len(FOUNTAINS)), sr.uniform(4.6, 7.6, per * len(FOUNTAINS))], -1),
    gross=sr.uniform(0.008, 0.02, per * len(FOUNTAINS)),
)
points_object("Funkenfontänen", spark_nodes(), spark_rows)
fountain_lamps = []
pots = Mesh()
for x, y, z in FOUNTAINS:
    tube(pots, [(x, y, z), (x, y, z + 0.3)], [0.11, 0.09], 10, 0)
    light = lamp((x, y - 0.3, z + 1.5), 0, (1.0, 0.76, 0.46), 0.5, reach=16)
    fountain_lamps.append(light)
place(pots.build("Fontänen", [IRON]))


def confetti_nodes():
    """Goldblättchen taumeln auf festen Bahnen herab, mehrere je Bahn, sodass sich das Bild nach jeder Schleife wiederholt.
    Zu Mitternacht schießen sie aus zwei Kanonen auf dem Vordach an ihren Platz, vorher sind sie unsichtbar."""
    group, k, geo, result, named, loops, frame = geometry_nodes("Konfetti")
    u = k.math("FRACT", k.math("ADD", k.math("DIVIDE", loops, named("dauer")), named("start")))
    swing = k.split(named("pendel", "FLOAT_VECTOR"))
    side = [k.math("MULTIPLY", k.math("SINE", k.math("MULTIPLY", u, k.math("MULTIPLY", swing[i], 2 * math.pi))), swing[2]) for i in (0, 1)]
    falling = k.vec("ADD", k.vec("SCALE", named("weg", "FLOAT_VECTOR"), scale=u), k.xyz(side[0], side[1], 0.0))
    since = k.math("DIVIDE", k.math("SUBTRACT", frame, float(ZERO)), 30.0)
    rest = k.math("POWER", k.math("SUBTRACT", 1.0, k.math("MINIMUM", k.math("MAXIMUM", since, 0.0), 1.0)), 3.0)  # 1 in der Kanone, 0 am Platz
    moved = k.new("GeometryNodeSetPosition")
    k.put(moved.inputs["Geometry"], geo)
    k.put(moved.inputs["Offset"], k.vec("ADD", k.vec("SCALE", falling, scale=k.math("SUBTRACT", 1.0, rest)), k.vec("SCALE", named("kanone", "FLOAT_VECTOR"), scale=rest)))
    turn = k.vec("ADD", k.vec("SCALE", named("dreh", "FLOAT_VECTOR"), scale=k.math("MULTIPLY", u, 2 * math.pi)), (0.9, 0.5, 0.0))
    rotation = k.new("FunctionNodeEulerToRotation")
    k.put(rotation.inputs[0], turn)
    size = k.math("MULTIPLY", k.math("MULTIPLY", named("gross"), k.math("GREATER_THAN", frame, ZERO - 0.5)), k.math("MULTIPLY", k.remap(u, 0.0, 0.04), k.remap(u, 0.95, 1.0, 1.0, 0.0)))
    k.l.new(scatter(k, moved.outputs[0], flake_shape, size, rotation.outputs[0]), result)
    return group


cr = np.random.default_rng(57)
tracks = 150 if DRAFT else 520
starts = np.stack([cr.uniform(-9, 9, tracks), cr.uniform(-25, -5, tracks), cr.uniform(8.5, 13.5, tracks)], -1)
drop = starts[:, 2] + 0.6
drift = np.stack([cr.normal(0, 0.5, tracks), cr.normal(0, 0.5, tracks), -drop], -1)
# Vor der Tafel bleibt die Luft frei: Dort liegen später die Ziffernbilder über dem Film. Eine Bahn fällt weg,
# wenn sie von der Schlusskamera aus gesehen irgendwo vor der Tafel verläuft.
along = starts[:, None] + drift[:, None] * np.linspace(0, 1, 40)[None, :, None] - END_CAM
reach = (SIGN_Y - END_CAM[1]) / np.maximum(along[..., 1], 1e-6)
hit = END_CAM + along * reach[..., None]
crossing = (along[..., 1] > 0.3) & (reach >= 1) & (np.abs(hit[..., 0]) < SIGN_W + 0.6) & (np.abs(hit[..., 2] - SIGN_Z) < SIGN_H + 0.6)
starts, drop, drift = starts[~crossing.any(1)], drop[~crossing.any(1)], drift[~crossing.any(1)]
tracks = len(starts)
print(tracks, "Konfettibahnen")
seconds = drop / cr.uniform(1.3, 2.3, tracks)
cycles = np.clip(np.ceil(seconds / (LOOP / FPS)), 1, 4).astype(int)
cannon = np.where(starts[:, :1] < 0, [(-ROOF_X + 0.4, ROOF_Y + 0.6, ROOF_Z + 0.6)], [(ROOF_X - 0.4, ROOF_Y + 0.6, ROOF_Z + 0.6)])
confetti_rows = dict(
    position=np.repeat(starts, cycles, 0), dauer=np.repeat(cycles.astype(float), cycles),
    start=np.repeat(cr.random(tracks), cycles) + np.concatenate([np.arange(c) / c for c in cycles]),
    pendel=np.repeat(np.stack([cr.choice([1.5, 2.0, 2.5, 3.0], tracks), cr.choice([1.0, 1.5, 2.0, 2.5], tracks), cr.uniform(0.15, 0.5, tracks)], -1), cycles, 0),
    weg=np.repeat(drift, cycles, 0),
    dreh=np.repeat(np.stack([cr.uniform(1.5, 5, tracks), cr.uniform(1.0, 4, tracks), cr.uniform(-2, 2, tracks)], -1) * cr.choice([-1, 1], (tracks, 3)), cycles, 0),
    gross=np.repeat(cr.uniform(0.028, 0.05, tracks), cycles),
    kanone=np.repeat(cannon - starts, cycles, 0),
)
points_object("Goldkonfetti", confetti_nodes(), confetti_rows)

# ---------------------------------------------------------------- Himmel und Licht
world = bpy.data.worlds.new("Silvesternacht")
scene.world = world
world.use_nodes = True
k = Nodes(world.node_tree)
height = k.split(k.new("ShaderNodeTexCoord").outputs["Generated"])[2]
sky = k.ramp(height, [(0.0, (0.05, 0.04, 0.06)), (0.2, (0.014, 0.018, 0.045)), (1.0, (0.003, 0.005, 0.02))])
rays = k.new("ShaderNodeLightPath")
k.put(world.node_tree.nodes["Background"].inputs[0], k.mix(rays.outputs["Is Camera Ray"], (0.1, 0.12, 0.22), sky))
k.put(world.node_tree.nodes["Background"].inputs[1], k.blend(rays.outputs["Is Camera Ray"], 0.22, 1.0))

stars = Mesh()
for _ in range(700):
    a, e = rng.uniform(-1.3, 1.3), math.asin(rng.uniform(math.sin(0.1), math.sin(1.25)))
    ball(stars, (math.sin(a) * math.cos(e) * 1800, math.cos(a) * math.cos(e) * 1800, math.sin(e) * 1800), 0.5 + 1.8 * rng.random() ** 6, 0, 5)
place(stars.build("Sterne", [plain("Stern", (0.85, 0.9, 1.0), 1, 0, 8)], (0,))).visible_shadow = False


def area(name, loc, aim, size, energy, color, shadow=False):
    data = bpy.data.lights.new(name, "AREA")
    data.shape, data.size, data.size_y = "RECTANGLE", size[0], size[1]
    data.energy, data.color, data.use_shadow = energy, color, shadow
    ob = bpy.data.objects.new(name, data)
    ob.location = loc
    ob.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(ob)
    return ob


# Der Schein der vielen Lichter auf der Fassade, dazu Strahler von unten an jeder Achse
area("Fassadenschein", (0, -24, 13), (0, 0, 9), (48, 9), 1000, (1.0, 0.68, 0.38))
for side in (-1, 1):
    for bay in WING_BAYS + [21.0, 11.35, 15.15]:
        yf = -PAV_OUT if bay > PAV else 0.0
        lamp((side * bay, yf - 1.1, 0.5), 70, (1.0, 0.62, 0.3), 0.4, reach=16).data.use_shadow = False
for x in (-4.6, 0.0, 4.6):  # Licht aus der Halle fällt durch die Türen aufs Podest
    lamp((x, -OUT - 0.9, LAND + 2.6), 130, (1.0, 0.7, 0.4), 0.5, reach=18)
for x in (-6.9, -2.3, 2.3, 6.9):
    lamp((x, -OUT - 1.4, G + 0.5), 70, (1.0, 0.64, 0.32), 0.4, reach=14).data.use_shadow = False
lamp((0, GABLE_Y - 2.5, EAVE + 0.6), 150, (1.0, 0.66, 0.34), 0.6, reach=14).data.use_shadow = False
# Kühles Licht von hinten oben zeichnet Kanten nach und lässt das Pflaster glänzen
moon_data = bpy.data.lights.new("Nachtlicht", "SUN")
moon_data.color, moon_data.angle, moon_data.energy, moon_data.use_shadow = (0.6, 0.72, 1.0), 0.1, 0.5, False
moon_light = bpy.data.objects.new("Nachtlicht", moon_data)
moon_light.rotation_euler = Vector((-0.35, -0.5, -1)).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(moon_light)
# Aufhellung von vorn für die Gäste und die beiden auf dem Teppich
area("Aufhellung", (0, -34, 6), (0, PAIR_Y, 1), (10, 4), 500, (1.0, 0.8, 0.62))
if not tall:  # Im Querformat schaut die Kamera schräg von rechts: etwas Licht auf die ihr zugewandte Seite der beiden
    lamp((4.2, PAIR_Y - 5.5, 2.4), 420, (1.0, 0.8, 0.6), 0.6, reach=12).data.use_shadow = False

# ---------------------------------------------------------------- Kamera und Ablauf
# Schatten werfen nur die Gäste, die beiden auf dem Teppich und das Haus, und nur im Licht aus den Türen. Jede weitere
# Lampe mit Schatten und jedes weitere Netz in den Schattenkarten kostet je Bild mehrere Sekunden.
for light, *_ in tree_lamps + lantern_lamps:
    light.data.use_shadow = False
for light in fountain_lamps:
    light.data.use_shadow = False
for ob in bpy.data.objects:
    if ob.name.split(".")[0] in ("Weihnachtsbaum", "Lichter", "Kugeln", "Strohstern", "Lichterbaum", "Baum", "Kübel", "Fassungen", "Limousine", "Laterne", "Schnur", "Platz", "Fontänen"):
        ob.visible_shadow = False

cam, cam_data = camera()
cam_data.clip_start, cam_data.clip_end = 0.1, 2600
if tall:
    CAM = [(0, (0.0, -80, 12.5)), (110, (0.0, -53, 6.4)), (205, (0.0, -32, 2.5)), (SETTLED, END_CAM)]
    AIM = [(0, (0.0, 0, 9.0)), (150, (0.0, -6, 8.0)), (SETTLED, (0.0, SIGN_Y, 7.6))]
    LENS = [(0, 40), (SETTLED, 22.6)]
else:
    CAM = [(0, (3.0, -80, 12.5)), (110, (4.5, -53, 6.4)), (205, (5.7, -33, 2.5)), (SETTLED, END_CAM)]
    AIM = [(0, (2.0, 0, 9.0)), (150, (4.5, -6, 7.0)), (SETTLED, (6.3, SIGN_Y, 4.9))]
    LENS = [(0, 34), (SETTLED, 27.5)]

CLIMB_FROM, CLIMB_TO, CLIMB_END = -13.5, -4.9, 250


def floor_at(y):
    """Höhe des Bodens auf der Mittelachse: Platz, Stufen, Podest."""
    return float(np.clip(math.ceil((y - FOOT_Y) / STEP_D), 0, STEPS)) * STEP_H


def animate(f, phase):
    count = (ZERO - f + BEAT - 1) // BEAT if ZERO - COUNT * BEAT <= f < GOES_DARK else COUNT + 1 if STARS and f >= ZERO else 0
    BULB_COUNT.default_value = count
    BULB_IDLE.default_value = 1.0 - float(smooth(ZERO - COUNT * BEAT - 14, ZERO - COUNT * BEAT - 2, f))
    count_glow.data.energy = GLOW_PER_BULB * int(COUNT_SHOWN[count].sum()) if count else 0.0
    key(BULB_COUNT, "default_value", f), key(BULB_IDLE, "default_value", f), key(count_glow.data, "energy", f)
    wave = (f - ZERO) * 1.5 if f >= ZERO else -100.0
    for mat in (FAIRY, BULB, CHASE):
        n = mat.node_tree.nodes
        n["Phase"].outputs[0].default_value = phase
        key(n["Phase"].outputs[0], "default_value", f)
    n = FAIRY.node_tree.nodes
    n["Welle"].outputs[0].default_value = wave
    key(n["Welle"].outputs[0], "default_value", f)
    if tree_lamps:
        animate_tree(f, 1.3, phase, tree_lamps)
    animate_lanterns(f, phase)
    party = float(smooth(ZERO - 3, ZERO + 14, f))
    animate_pair(pair, f, party, phase)
    # Minutensprung der Uhr auf zwölf
    minute_hand.rotation_euler = (0, math.radians(-6) * (1 - float(smooth(ZERO - 4, ZERO + 2, f))), 0)
    hour_hand.rotation_euler = (0, math.radians(-0.5), 0)
    key(minute_hand, "rotation_euler", f)
    for i, light in enumerate(fountain_lamps):
        light.data.energy = 260 * float(smooth(ZERO - 1, ZERO + 5, f)) * (1 + 0.16 * math.sin(phase * 5 + i * 1.7) + 0.1 * math.sin(phase * 11 + i))
        key(light.data, "energy", f)
    for i, (figure, at, turn) in enumerate(guests):
        figure.rotation_euler = (0.012 * math.sin(phase + i * 1.3), 0.015 * math.sin(phase + i * 2.1 + 1), turn + 0.02 * math.sin(phase + i))
        key(figure, "rotation_euler", f)
    for i, (arm, side) in enumerate(arms):
        up = float(smooth(ZERO - 4 + 3 * i, ZERO + 12 + 3 * i, f))
        arm.rotation_euler = (up * (2.2 + 0.06 * math.sin(phase * 2 + i)), -side * 0.3 * up, 0)
        key(arm, "rotation_euler", f)
    walked = float(smooth(0, 1, f / CLIMB_END))
    for i, (figure, x) in enumerate(climbers):
        y = CLIMB_FROM + (CLIMB_TO - CLIMB_FROM) * walked + 0.5 * i
        pace = math.sin(math.pi * min(f / CLIMB_END, 1)) ** 0.5
        base = float(np.interp(y, [FOOT_Y - 0.3, FOOT_Y + STEPS * STEP_D], [0.0, LAND]))
        figure.location = (x, y, base + 0.03 * abs(math.sin(y * 4.6)) * pace)
        figure.rotation_euler = (0.03 * pace + 0.012 * math.sin(phase + i), 0.04 * math.sin(y * 4.6) * pace, 0.06 - 0.12 * i)
        key(figure, "location", f), key(figure, "rotation_euler", f)


key(hour_hand, "rotation_euler", 0)
wanted = {int(x) + d for x in opt.frames.split(",") for d in (-1, 0, 1)} if opt.frames else None
prev = None
for f in range(FILM + LOOP + 1):
    if wanted is not None and f not in wanted:
        continue
    pos, aim = Vector(path(CAM, f)), Vector(path(AIM, f))
    quat = (aim - pos).to_track_quat("-Z", "Y")
    e = quat.to_euler("XYZ", prev) if prev else quat.to_euler()
    prev = e
    cam.location, cam.rotation_euler = pos, e
    cam_data.lens = path(LENS, f)
    key(cam, "location", f), key(cam, "rotation_euler", f), key(cam_data, "lens", f)
    animate(f, 2 * math.pi * (f - FILM) / LOOP)

# Wo die wichtigen Dinge im Bild stehen (0 bis 1 von links und von oben): GRANDHOTEL_PROBE=1, mit "nur" ohne Rendern
if os.environ.get("GRANDHOTEL_PROBE"):
    from bpy_extras.object_utils import world_to_camera_view
    scene.render.resolution_x, scene.render.resolution_y = SIZES[opt.format]
    marks = {"Tafel links oben": (-SIGN_W, SIGN_Y, SIGN_Z + SIGN_H), "Tafel rechts unten": (SIGN_W, SIGN_Y, SIGN_Z - SIGN_H), "Tür oben": (0, -OUT, LAND + 3.9),
             "Treppenfuß": (0, FOOT_Y, 0), "Fuchs und Hase unten": (0, PAIR_Y, 0), "Fuchskopf": (-0.36, PAIR_Y, 1.3), "First": (0, GABLE_Y, EAVE + 5.3)}
    for f in sorted({int(x) for x in opt.frames.split(",")} if opt.frames else range(0, FILM + 1, 30)):
        scene.frame_set(f)
        print(f, "  ".join(f"{name} {v.x:.3f}/{1 - v.y:.3f}" for name, v in ((n, world_to_camera_view(scene, cam, Vector(p))) for n, p in marks.items())))
    if os.environ["GRANDHOTEL_PROBE"] == "nur":
        sys.exit(0)


# ---------------------------------------------------------------- Ausgabe
def prepare(exposure):
    """Wie render() in bausteine.py, zusätzlich spiegelt das nasse Pflaster (Strahlen im Bildraum)."""
    scene.render.engine = "BLENDER_EEVEE"
    ee = scene.eevee
    ee.taa_render_samples = opt.samples
    ee.use_shadows = True
    ee.shadow_resolution_scale = 0.5
    ee.shadow_pool_size = "1024"
    ee.shadow_ray_count, ee.shadow_step_count = 1, 4
    ee.use_raytracing = True
    ee.ray_tracing_method = "SCREEN"
    ee.ray_tracing_options.resolution_scale = "1"
    ee.ray_tracing_options.trace_max_roughness = 0.5
    ee.use_fast_gi = True
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.35
    ee.motion_blur_steps = 1
    scene.render.fps = FPS
    scene.render.resolution_x, scene.render.resolution_y = SIZES[opt.format]
    scene.render.resolution_percentage = opt.scale
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - High Contrast"
    scene.view_settings.exposure = exposure
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.compression = 15

    for switch in os.environ.get("GRANDHOTEL_OHNE", "").split(","):  # zum Messen der Renderzeit
        if switch == "unschaerfe":
            scene.render.use_motion_blur = False
        elif switch == "spiegelung":
            ee.use_raytracing = False
        elif switch == "schatten":
            ee.use_shadows = False
        elif switch == "gi":
            ee.use_fast_gi = False

    comp = bpy.data.node_groups.new("Schein", "CompositorNodeTree")
    scene.compositing_node_group = comp
    comp.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    layers, glare, cout = comp.nodes.new("CompositorNodeRLayers"), comp.nodes.new("CompositorNodeGlare"), comp.nodes.new("NodeGroupOutput")
    glare.inputs["Type"].default_value = "Bloom"
    glare.inputs["Threshold"].default_value = 1.1
    glare.inputs["Strength"].default_value = 0.42
    glare.inputs["Size"].default_value = 0.55
    comp.links.new(layers.outputs["Image"], glare.inputs["Image"])
    comp.links.new(glare.outputs["Image"], cout.inputs[0])


def shoot(f, name):
    scene.frame_set(f)
    scene.render.filepath = f"{opt.out}/{name}.png"
    bpy.ops.render.render(write_still=True)
    return scene.render.filepath


def year_pictures(folder):
    """Rendert das Schlussbild dunkel und mit jeder Ziffer an jeder Stelle. Aus dem Unterschied entsteht je ein
    durchsichtiges Bild, das über dem dunklen Bild genau das helle ergibt: FORMAT-STELLEZIFFER.webp."""
    def pixels(file):
        image = bpy.data.images.load(file)
        image.colorspace_settings.name = "Non-Color"
        data = np.empty(image.size[0] * image.size[1] * 4, np.float32)
        image.pixels.foreach_get(data)
        size = tuple(image.size)
        bpy.data.images.remove(image)
        return data.reshape(-1, 4)[:, :3].astype(np.float64), size

    name = "hoch" if tall else "quer"
    only = os.environ.get("GRANDHOTEL_ZIFFERN")  # zum Ausprobieren nur ein Jahr, zum Beispiel 2027
    BULB_SLOT.default_value = -1
    dark, size = pixels(shoot(FILM, f"{opt.format}_dunkel"))
    for slot in range(4):
        cells = stelle == slot
        digit_glow.location.x = float(bulb_at.reshape(ROWS, COLS, 3)[cells][:, 0].mean())
        for digit in range(10):
            if only and only[slot] != str(digit):
                continue
            BULB_SLOT.default_value, BULB_DIGIT.default_value = slot, digit
            digit_glow.data.energy = GLOW_PER_BULB * int(GLYPHS[str(digit)].sum())
            bright, _ = pixels(shoot(FILM, f"{opt.format}_{slot}{digit}"))
            gain = np.clip((bright - dark) / np.maximum(1 - dark, 1e-3), 0, 1)
            gain[np.abs(bright - dark).max(1) < 2.5 / 255] = 0
            alpha = gain.max(1)
            color = np.clip(bright - dark * (1 - alpha[:, None]), 0, 1) / np.maximum(alpha[:, None], 1e-4)
            image = bpy.data.images.new("Ziffer", size[0], size[1], alpha=True)
            image.colorspace_settings.name = "Non-Color"
            image.alpha_mode = "STRAIGHT"
            image.pixels.foreach_set(np.concatenate([np.clip(color, 0, 1), alpha[:, None]], 1).astype(np.float32).ravel())
            image.file_format = "WEBP"
            image.filepath_raw = f"{folder}/{name}-{slot}{digit}.webp"
            image.save(quality=88)
            bpy.data.images.remove(image)
            print(f"{name}-{slot}{digit}.webp", f"{(alpha > 0).mean() * 100:.1f} % des Bildes")
    BULB_SLOT.default_value, digit_glow.data.energy = -1, 0.0


prepare(exposure=0.0)
if os.environ.get("GRANDHOTEL_JAHR"):
    year_pictures(os.environ["GRANDHOTEL_JAHR"])
else:
    for f in ([int(x) for x in opt.frames.split(",")] if opt.frames else range(opt.range[0], opt.range[1] + 1)):
        shoot(f, f"{opt.format}_{f:04d}")

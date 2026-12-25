"""Baut und rendert den Kartenfilm "Kaminpanne": In einer Mondnacht steckt der Weihnachtsmann kopfüber im Schornstein,
nur seine Beine strampeln noch heraus, und zwei Rentiere stehen verdutzt daneben auf dem verschneiten Dach.

Aufruf und Bausteine siehe bausteine.py.
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bausteine import *  # noqa: E402,F403  bringt auch bpy, math, np und Vector mit
from weihnachtsfiguren import *  # noqa: E402,F403  Weihnachtsmann, Rentier, Schlitten, Sack und Päckchen

rng = np.random.default_rng(12)
random.seed(12)
tall = opt.format == "tall"
UP, X, Y = np.array([0, 0, 1.0]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0])
CUBE = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]

# ---------------------------------------------------------------- Zeitplan (Bilder bei 30 je Sekunde)
# Die Musik in tools/card-music richtet sich nach diesen Zeiten, beide Seiten nur gemeinsam ändern.
ARRIVE = 60  # 2,0 s: die Kamera ist bei den Rentieren angekommen
REVEAL = 108  # 3,6 s: der Schornstein kommt ins Bild, die Beine strampeln
BURSTS = [(108, 152, 1.0), (234, 266, 0.75)]  # Strampler im Film: von, bis, Stärke
LOOP_BURST = (18, 50, 0.6)  # Strampler in der Schleife, gezählt ab ihrem Anfang
PUFF = 168  # 5,6 s: eine Rußwolke pufft aus dem Schornstein
GLANCE, GLANCE_BACK = 192, 219  # 6,4 s: die Rentiere sehen sich an, 7,3 s: wieder zum Schornstein
TILT = 252  # 8,4 s: das Rentier mit der roten Nase legt den Kopf schief
SETTLED = 258  # die Kamera steht


def toward(azimuth, elevation, distance=1.0):
    return Vector((math.sin(azimuth) * math.cos(elevation), math.cos(azimuth) * math.cos(elevation), math.sin(elevation))) * distance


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
        return np.where(a * b > 0, 2 * a * b / np.where(a + b == 0, 1, a + b), 0.0)  # folgt dem langsameren Nachbarn

    h = ts[i + 1] - ts[i]
    u = (f - ts[i]) / h
    out = ((2 * u ** 3 - 3 * u ** 2 + 1) * p[i] + (u ** 3 - 2 * u ** 2 + u) * h * slope(i) + (3 * u ** 2 - 2 * u ** 3) * p[i + 1]
           + (u ** 3 - u ** 2) * h * slope(i + 1))
    return out if len(out) > 1 else float(out[0])


# ---------------------------------------------------------------- Helfer (Nodes und flowing wie in winterbach.py)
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
    """Rauschen, das mit speed (Einheiten je Sekunde) wandert und sich nach LOOP Bildern nahtlos wiederholt.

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


# ---------------------------------------------------------------- Aufstellung: First entlang x, Oberkante der Sparren am First auf z = 0
PITCH = math.radians(40)
TAN = math.tan(PITCH)
HALF, EAVE, VERGE = 5.2, 0.6, 0.5  # halbe Haustiefe, Überstand an Traufe und Giebel
GABLE_L, GABLE_R = -3.85, 11.3  # Giebelwände
GROUND = -HALF * TAN - 5.6  # Boden am Haus, zwei Geschosse unter der Traufe
CHIMNEY = np.array([-2.95, -1.0])  # Mitte des Schornsteins, er steht auf der Seite zur Kamera
CHIMNEY_HALF, CHIMNEY_TOP = 0.5, 1.02
SANTA_TURN = math.radians(-100)  # die Stiefelspitzen zeigen zu den Rentieren, die Kamera sieht die Beine von der Seite
DEER_A = (-0.3, -0.45, (-1.0, -0.12), 1.0)  # Ort, Blickrichtung, Größe: das vordere schnuppert am Schornstein
DEER_B = (-0.4, 0.47, (-1.0, -0.2), 1.07)  # das hintere reckt den Hals und hat die rote Nase
SLEIGH_AT = (3.6, 0.0)
GIFT_AT = (-3.7, -0.6)
DENTS = []  # Spuren im Schnee: (x, y, halbe Länge, halbe Breite, Tiefe, Drehung)


def face(dx, dy):
    """Drehung um z, mit der eine Figur aus weihnachtsfiguren.py (sie schaut nach -y) in die Richtung (dx, dy) blickt."""
    return math.atan2(dx, -dy)


def snow_top(x, y):
    """Oberfläche der Schneedecke: am First rund, an den Rändern zum Dach hin abfallend, mit Wehen und Spuren."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    deck = -TAN * np.abs(y)
    top = -TAN * np.sqrt(y * y + 0.5 ** 2) + 0.74
    top = top + 0.05 * np.sin(x * 0.9 + 1) * np.cos(y * 0.7) + 0.022 * np.sin(x * 2.3 + y * 1.7) + 0.012 * np.sin(x * 5.1 - y * 3.3)
    reach = np.hypot(x - CHIMNEY[0], y - CHIMNEY[1])
    top = top + 0.15 * np.exp(-(reach / 1.0) ** 2)
    for dx, dy, long_, wide, depth, turn in DENTS:
        u = (x - dx) * math.cos(turn) + (y - dy) * math.sin(turn)
        v = -(x - dx) * math.sin(turn) + (y - dy) * math.cos(turn)
        q = (u / long_) ** 2 + (v / wide) ** 2
        top = top - depth * np.exp(-q ** 2) + 0.22 * depth * np.exp(-(q - 1.7) ** 2 * 3)
    eave = np.sqrt(np.clip((HALF + EAVE + 0.1 - np.abs(y)) / 0.3, 0, 1))
    verge = np.sqrt(np.clip(np.minimum(x - (GABLE_L - VERGE - 0.08), GABLE_R + VERGE + 0.08 - x) / 0.25, 0, 1))
    return deck + (top - deck) * eave * verge


# Stiefelspuren vom Schlitten zum Schornstein, Hufe der Rentiere, Kufen des Schlittens
for i in range(10):
    u = i / 9
    DENTS.append((2.3 - 4.3 * u, -1.0 - 0.28 * math.sin(u * math.pi) + (0.1 if i % 2 else -0.1), 0.17, 0.085, 0.14, math.pi + (0.18 if i % 2 else -0.18)))
for x0, y0, (dx, dy), size in (DEER_A, DEER_B):
    t = face(dx, dy)
    for lx, ly in ((-0.14, -0.36), (0.14, -0.36), (-0.15, 0.48), (0.15, 0.48)):
        DENTS.append((x0 + size * (lx * math.cos(t) - ly * math.sin(t)), y0 + size * (lx * math.sin(t) + ly * math.cos(t)), 0.1, 0.085, 0.09, 0.0))
for s in (-0.63, 0.63):
    DENTS.append((SLEIGH_AT[0] + 2.1, SLEIGH_AT[1] + s, 4.1, 0.07, 0.07, 0.0))


# ---------------------------------------------------------------- Figuren aus weihnachtsfiguren.py
# Sie entstehen zuerst: felt() rechnet für jedes Filzteil die ganze Szene durch, das geht nur schnell, solange sie leer ist.
cx, cy = CHIMNEY
# Der Weihnachtsmann steckt kopfüber im Schornstein: Die Hüfte sitzt in der Öffnung, der Pelzsaum des Mantels klemmt am Rand.
# Zu sehen sind der Hosenboden mit Gürtel und Pelzsaum und die Beine, der Rest steckt im Schacht.
SANTA_SIZE, SANTA_OUT = 1.15, 0.2  # Größe, und wie weit die Hüfte über dem Abdeckstein steht
stuck = place(None, (cx, cy, CHIMNEY_TOP + SANTA_OUT), (math.pi, 0, SANTA_TURN))
father = santa("Weihnachtsmann")
father["root"].parent = stuck
father["root"].location, father["root"].scale = (0, 0, -0.6 * SANTA_SIZE), (SANTA_SIZE,) * 3
cap = father["hat"]  # die Mütze ist ihm vom Kopf gefallen und liegt im Schnee
cap.parent = None
CAP_AT = (cx + 1.85, cy - 0.25)
cap.location = (*CAP_AT, float(snow_top(*CAP_AT)) + 0.14)
cap.rotation_euler = (0.25, 1.2, -0.5)
for ob in [father["head"], *father["head"].children_recursive, *(part for arm in father["arms"] for part in arm.values())]:
    ob.hide_render = True  # Kopf und Arme wären breiter als der Schacht


def stand_deer(name, spot, **more):
    x, y, (dx, dy), size = spot
    deer = reindeer(name, **more)
    deer["root"].location = (x, y, float(snow_top(x, y)) - 0.07)
    deer["root"].rotation_euler, deer["root"].scale = (0, 0, face(dx, dy)), (size,) * 3
    return deer


deer_a = stand_deer("Rentier vorn", DEER_A)
deer_b = stand_deer("Rentier hinten", DEER_B, nose=(0.8, 0.03, 0.02))
nose_lamp = lamp((0, -0.5, 0.04), 0, (1.0, 0.12, 0.06), 0.06, reach=2.5)
nose_lamp.parent = deer_b["head"]
nose_lamp.data.use_shadow = False

sled = sleigh()
sled["root"].location = (SLEIGH_AT[0], SLEIGH_AT[1], float(snow_top(SLEIGH_AT[0], 0.63)) - 0.04)
sled["root"].rotation_euler = (0, 0, face(-1, 0))
sack = gift_sack()  # der Sack wartet auf der Bank
sack["root"].parent = sled["root"]
sack["root"].location, sack["root"].rotation_euler = (0.05, 0.72, sled["seat"] - 0.12), (0, 0, 0.6)
place(present(0.3, 0.24, 0.2, PAPERS[1], RIBBONS[0]), (*GIFT_AT, float(snow_top(*GIFT_AT)) - 0.05), (0.5, 0.25, 0.7))  # eins ist ihm aus der Hand gefallen
stand(-1.55, -1.5, float(snow_top(-1.55, -1.5)), 1.0, 26)  # die Laterne des Weihnachtsmanns



def brick_material():
    """Ziegel im Läuferverband auf allen vier Seiten, oben vom Ruß gedunkelt."""
    mat, _, _, bsdf = material("Schornsteinziegel")
    k = Nodes(mat.node_tree)
    sep = k.new("ShaderNodeSeparateXYZ")
    k.put(sep.inputs[0], k.new("ShaderNodeTexCoord").outputs["Object"])
    around = k.new("ShaderNodeCombineXYZ")
    k.put(around.inputs[0], k.math("ADD", sep.outputs["X"], sep.outputs["Y"])), k.put(around.inputs[1], sep.outputs["Z"])
    bricks = k.new("ShaderNodeTexBrick")
    k.put(bricks.inputs["Vector"], around.outputs[0])
    bricks.inputs["Color1"].default_value, bricks.inputs["Color2"].default_value = (0.36, 0.09, 0.045, 1), (0.2, 0.05, 0.035, 1)
    bricks.inputs["Mortar"].default_value = (0.3, 0.28, 0.26, 1)
    for name, value in (("Scale", 1.0), ("Mortar Size", 0.011), ("Mortar Smooth", 0.3), ("Bias", 0.0), ("Brick Width", 0.235), ("Row Height", 0.078)):
        bricks.inputs[name].default_value = value
    grain = k.noise(k.new("ShaderNodeTexCoord").outputs["Object"], 14, 5)
    soot = k.remap(k.math("MULTIPLY_ADD", grain, 0.5, sep.outputs["Z"]), CHIMNEY_TOP - 0.5, CHIMNEY_TOP + 0.35)
    worn = k.mix(k.math("MULTIPLY", grain, 0.5), bricks.outputs["Color"], (0.12, 0.05, 0.04))
    k.put(bsdf.inputs["Base Color"], k.mix(k.math("MULTIPLY", soot, 0.75), worn, (0.02, 0.018, 0.018)))
    bsdf.inputs["Roughness"].default_value = 0.85
    bump = k.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.8, 0.02
    k.put(bump.inputs["Height"], k.math("MULTIPLY_ADD", grain, 0.35, k.math("SUBTRACT", 1.0, bricks.outputs["Fac"])))
    k.put(bsdf.inputs["Normal"], bump.outputs[0])
    return mat


SHINGLE = snowy("Schindeln", (0.03, 0.02, 0.02), (0.1, 0.06, 0.05), 1.0, 1.3, 3, bump=0.6)
WOOD = snowy("Holz", (0.05, 0.025, 0.012), (0.2, 0.1, 0.045), 1.0, 1.3, 2.2, bump=0.5, stretch=(0.5, 0.5, 6))
CAPSTONE = snowy("Abdeckstein", (0.1, 0.1, 0.11), (0.3, 0.29, 0.28), 1.0, 1.3, 5, bump=0.8)
BRICKS = brick_material()
EMBER = plain("Kaminschein", (1.0, 0.5, 0.14), 1, 0, 9)
STARLAMP = plain("Giebelstern", (1.0, 0.6, 0.22), 1, 0, 7)
PANE = plain("Fenster", (1.0, 0.55, 0.16), 0.3, 0, 4.6)

# ---------------------------------------------------------------- Das Dach
roof = Mesh()  # 0 Schindeln, 1 Schnee, 2 Holz, 3 Stern
xs = np.unique(np.concatenate([np.arange(GABLE_L - VERGE - 0.08, 4.6, 0.05), np.arange(4.6, GABLE_R + VERGE + 0.08, 0.2), [GABLE_R + VERGE + 0.08]]))
ys = np.unique(np.concatenate([np.arange(-(HALF + EAVE + 0.1), -3.6, 0.2), np.arange(-3.6, 1.2, 0.05), np.arange(1.2, HALF + EAVE + 0.1, 0.2),
                               [HALF + EAVE + 0.1]]))
GX, GY = np.meshgrid(xs, ys, indexing="ij")
shell(roof, np.stack([GX, GY, snow_top(GX, GY)], -1), np.stack([GX, GY, -TAN * np.abs(GY)], -1), 1)
for sign in (-1, 1):  # Sparren und Schindeln unter dem Schnee, Ortgangbretter an den Giebeln
    corners = np.array([[(x, sign * y, -TAN * y - 0.01) for y in (0.0, HALF + EAVE)] for x in (GABLE_L - VERGE, GABLE_R + VERGE)])
    shell(roof, corners, corners - UP * 0.18, 0)
    for x in (GABLE_L - VERGE - 0.03, GABLE_R + VERGE - 0.03):
        roof.add([(a, sign * y, -TAN * y + dz) for a in (x, x + 0.06) for y in (0.0, HALF + EAVE) for dz in (-0.3, 0.0)], CUBE, 2)
block(roof, (GABLE_L, GABLE_R), (-HALF, HALF), (GROUND - 1.5, -HALF * TAN), 2)
for x in (GABLE_L, GABLE_R):
    roof.add([(x, -HALF, -HALF * TAN), (x, HALF, -HALF * TAN), (x, 0, -0.05)], [[0, 1, 2]], 2)
# Ein leuchtender Stern hängt unter dem Giebel
STAR_AT = np.array([GABLE_L - VERGE - 0.2, 0.0, -0.78])
tube(roof, [STAR_AT + (0, 0, 0.6), STAR_AT], [0.008, 0.008], 4, 2)
for way in [(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if (x, y, z) != (0, 0, 0)]:
    way = np.array(way, float) / np.linalg.norm(way)
    tube(roof, [STAR_AT + way * 0.04, STAR_AT + way * (0.3 if abs(way).max() > 0.99 else 0.22)], [0.075, 0.002], 4, 3)
place(roof.build("Dach", [SHINGLE, SNOW, WOOD, STARLAMP], (1,)))
star_lamp = lamp(tuple(STAR_AT + (-0.25, -0.2, 0)), 22, (1.0, 0.6, 0.25), 0.2, reach=6)
star_lamp.data.use_shadow = False

stack = Mesh()  # 0 Ziegel, 1 Abdeckstein, 2 Schein, 3 Schnee
h, wall = CHIMNEY_HALF, 0.14
foot = -TAN * (abs(cy) + h) - 0.2
for x0, x1, y0, y1 in ((-h, h, -h, -h + wall), (-h, h, h - wall, h), (-h, -h + wall, -h + wall, h - wall), (h - wall, h, -h + wall, h - wall)):
    block(stack, (cx + x0, cx + x1), (cy + y0, cy + y1), (foot, CHIMNEY_TOP - 0.1), 0)
lip, inner = h + 0.1, h - wall - 0.02
for x0, x1, y0, y1 in ((-lip, lip, -lip, -inner), (-lip, lip, inner, lip), (-lip, -inner, -inner, inner), (inner, lip, -inner, inner)):
    block(stack, (cx + x0, cx + x1), (cy + y0, cy + y1), (CHIMNEY_TOP - 0.1, CHIMNEY_TOP), 1)
# Schneereste auf dem Abdeckstein: vorn rechts hat der Weihnachtsmann sie abgeräumt
for a in np.linspace(0, 2 * math.pi, 28, endpoint=False):
    if -0.9 < math.atan2(math.sin(a - 0.5), math.cos(a - 0.5)) < 1.2:
        continue
    side = max(abs(math.cos(a)), abs(math.sin(a)))
    px, py = cx + math.cos(a) / side * (lip - 0.07), cy + math.sin(a) / side * (lip - 0.07)
    ball(stack, (px, py, CHIMNEY_TOP + 0.02), (rng.uniform(0.08, 0.11), rng.uniform(0.08, 0.11), rng.uniform(0.04, 0.08)), 3, 10)
for _ in range(14):  # heruntergefallene Brocken
    a, d = rng.uniform(-2.6, 0.6), rng.uniform(0.85, 1.6)
    px, py = cx + math.cos(a) * d, cy + math.sin(a) * d
    ball(stack, (px, py, float(snow_top(px, py)) + 0.01), rng.uniform(0.03, 0.075), 3, 8)
place(stack.build("Schornstein", [BRICKS, CAPSTONE, EMBER, SNOW], (3,)))
hearth = lamp((cx - 0.3, cy - 0.5, CHIMNEY_TOP + 0.12), 9, (1.0, 0.5, 0.16), 0.25, reach=6)  # warmer Schein aus der Stube auf die Beine
hearth.data.use_shadow = False


# ---------------------------------------------------------------- Tal, Dorf, Wald und Berge hinter dem Haus
def ground(x, y):
    """Gelände: Das Haus steht über einem Tal. Dahinter liegt das Dorf, am Gegenhang Wald, ganz hinten Berge."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    valley = -24 * smooth(13, 105, y) - 12 * smooth(-12, -150, y)
    crest = 0.72 + 0.2 * np.sin(x * 0.006 + 1.3) + 0.1 * np.sin(x * 0.017 + 0.5)
    hills = 80 * smooth(230, 600, y) ** 1.15 * crest
    crag = (0.55 * (1 - np.abs(np.sin(x * 0.011 + y * 0.004 + 1))) + 0.3 * (1 - np.abs(np.sin(x * 0.027 - y * 0.012 + 2)))
            + 0.15 * (1 - np.abs(np.sin(x * 0.061 + y * 0.033))))
    peaks = 235 * smooth(610, 1180, y) ** 1.2 * (0.35 + 0.95 * crag)
    waves = (1.2 * np.sin(x * 0.07 + 1) * np.sin(y * 0.05) + 0.4 * np.sin(x * 0.21) * np.cos(y * 0.17)) * smooth(14, 40, np.hypot(x - 3, y))
    return GROUND + valley + hills + peaks + waves


ROCK = snowy("Fels", (0.03, 0.035, 0.05), (0.15, 0.16, 0.19), 0.93, 1.22, 0.02, bump=0.6)
gx = np.concatenate([np.linspace(-1500, -420, 40), np.linspace(-410, 410, 150), np.linspace(420, 1500, 40)])
gy = np.concatenate([np.linspace(-260, -40, 16), np.linspace(-32, 230, 70), np.linspace(236, 600, 70), np.linspace(606, 1250, 130)])
TX, TY = np.meshgrid(gx, gy)
terrain = Mesh()
idx = np.arange(TX.size).reshape(TX.shape)
terrain.add(np.stack([TX, TY, ground(TX, TY)], -1), np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4))
place(terrain.build("Gelände", [ROCK], (0,)))


def far_house(seed, w, d, wall, pitch):
    """Schlichtes Haus für das Dorf im Tal: Holzwände, Schneedach, leuchtende Fenster, Schornstein."""
    r = np.random.default_rng(seed)
    out = Mesh()  # 0 Holz, 1 Schnee, 2 Fenster
    block(out, (-w / 2, w / 2), (-d / 2, d / 2), (-3.0, wall), 0)
    slope = math.tan(math.radians(pitch))
    rise = d / 2 * slope
    for sign in (-1, 1):
        deck_ = np.array([[(x, sign * y, wall + rise - y * slope) for y in (0.0, d / 2 + 0.55)] for x in (-w / 2 - 0.45, w / 2 + 0.45)])
        shell(out, deck_ + UP * 0.42, deck_, 1)
    for x in (-w / 2, w / 2):
        out.add([(x, -d / 2, wall), (x, d / 2, wall), (x, 0, wall + rise)], [[0, 1, 2]], 0)
        if r.random() < 0.8:
            out.add([(x * 1.004, -0.45, wall + 0.3), (x * 1.004, 0.45, wall + 0.3), (x * 1.004, 0.45, wall + 1.3), (x * 1.004, -0.45, wall + 1.3)], [[0, 1, 2, 3]], 2)
    for y in (-d / 2 - 0.02, d / 2 + 0.02):
        count = max(2, round(w / 2.6))
        for i in range(count):
            if r.random() < 0.25:
                continue
            u = -w / 2 + w * (i + 0.5) / count
            out.add([(u - 0.5, y, 0.95), (u + 0.5, y, 0.95), (u + 0.5, y, 2.15), (u - 0.5, y, 2.15)], [[0, 1, 2, 3]], 2)
    block(out, (w * 0.2, w * 0.2 + 0.6), (d * 0.1, d * 0.1 + 0.6), (wall, wall + rise + 0.9), 0)
    ball(out, (w * 0.2 + 0.3, d * 0.1 + 0.3, wall + rise + 0.95), (0.42, 0.42, 0.16), 1, 8)
    return out.build(f"Haus fern {seed}", [WOOD, SNOW, PANE], (1,))


village, FAR = [], [far_house(i, w, d, 2.8, pitch) for i, (w, d, pitch) in enumerate(((7.5, 8.5, 47), (9.5, 7.4, 43), (7.0, 8.0, 46), (11.0, 8.0, 42)))]
for _ in range(4000):
    x, y = rng.uniform(-260, 330), rng.uniform(112, 440)
    if abs(math.degrees(math.atan2(x + 4, y + 8)) - 22) > 46 or any(math.hypot(x - a, y - b) < 19 for a, b in village):
        continue
    if rng.random() > (0.9 if y < 260 else 0.45):
        continue
    village.append((x, y))
    place(FAR[len(village) % 4], (x, y, float(ground(x, y)) - 0.15), (0, 0, rng.uniform(-math.pi, math.pi)))
    if len(village) % 3 == 0:  # ein warmer Schein auf dem Schnee vor dem Haus
        glow = lamp((x + 5, y - 6, float(ground(x, y)) + 4.5), 2600, radius=2.0, reach=34)
        glow.data.use_shadow = False
    if len(village) >= 64:
        break
print("Häuser im Tal:", len(village))

far_firs = [fir(10, 15, 9, 7, 0, 0.75, seed=i).build(f"Tanne fern {i}", [NEEDLE, SNOW, BARK], (1, 2)) for i in range(4)]
near_firs = [fir(10, 24, 11, 13, 9, 0.8, seed=20 + i).build(f"Tanne nah {i}", [NEEDLE, SNOW, BARK], (1, 2)) for i in range(3)]
spots, cells = [], {}
for _ in range(90000):
    x, y = rng.uniform(-900, 900), rng.uniform(70, 680)
    if abs(math.degrees(math.atan2(x + 3, y + 9)) - 22) > 62:
        continue  # nie im Bild
    size = rng.uniform(0.8, 1.5) * (1.0 if rng.random() > 0.2 else 0.55)
    if rng.random() > 0.16 + 0.84 * float(smooth(250, 420, y)) or any(math.hypot(x - a, y - b) < 10 for a, b in village):
        continue
    c = (int(x // 9), int(y // 9))
    if any(math.hypot(x - a, y - b) < 6.5 for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b in cells.get((c[0] + i, c[1] + j), [])):
        continue
    cells.setdefault(c, []).append((x, y))
    spots.append((x, y, size))
for x, y, size in spots:
    place(random.choice(far_firs), (x, y, float(ground(x, y)) - 0.25), (rng.normal(0, 0.025), rng.normal(0, 0.025), rng.uniform(0, 6.28)),
          (size * 0.92, size * 0.92, size * rng.uniform(0.95, 1.25)))
print("Tannen:", len(spots))
# Hohe Tannen dicht hinter dem Haus, ihre Wipfel ragen rechts über den First
for x, y, size in ((14.5, 10.0, 1.75), (18.5, 12.5, 2.05), (23.0, 9.5, 1.8), (28.0, 13.0, 2.0), (-10.5, 12.0, 1.4), (-14.5, 13.0, 1.6)):
    place(random.choice(near_firs), (x, y, float(ground(x, y)) - 0.3), (0, 0, rng.uniform(0, 6.28)), size)

# ---------------------------------------------------------------- Spiel der Figuren
def kick(f):
    """Wie heftig die Beine strampeln (0 bis 1)."""
    if f >= FILM:
        a, b, s = LOOP_BURST
        t = (f - FILM) % LOOP
        return s * float(smooth(a, a + 5, t) * (1 - smooth(b - 10, b, t)))
    return max(s * float(smooth(a, a + 4, f) * (1 - smooth(b - 12, b, f))) for a, b, s in BURSTS)


def pulse(f, at, rise, fall):
    """Kurzer Ausschlag: steigt vor at in rise Bildern auf 1 und klingt danach in fall Bildern ab."""
    return float(smooth(at - rise, at, f) * (1 - smooth(at, at + fall, f)))


def animate_legs(f, phase):
    k = kick(f)
    spent = float(smooth(150, 166, f) * (1 - smooth(226, 236, f))) if f < FILM else 0.0  # erschöpft hängen lassen
    beat = 2 * math.pi * (f - 111) / 12  # alle 0,2 s ein Tritt, im Takt des Holzblocks
    twitch = pulse(f, 184, 3, 6)  # ein letztes Zucken im Stiefel
    stuck.rotation_euler = (math.pi + 0.05 * k * math.sin(beat * 0.5), 0.04 * k * math.cos(beat * 0.5), SANTA_TURN + 0.13 * k * math.sin(beat * 0.5))
    stuck.location.z = CHIMNEY_TOP + SANTA_OUT + 0.03 * k * math.sin(beat) - 0.035 * spent
    key(stuck, "rotation_euler", f), key(stuck, "location", f)
    for leg, s in zip(father["legs"], (-1, 1)):
        swing = math.sin(beat + (0 if s > 0 else math.pi))
        rest = 0.46 * s + 0.04 * math.sin(phase + s)  # in Ruhe ein offenes V: ein Bein nach vorn, eins nach hinten
        leg["hip"].rotation_euler = (rest * (1 - 0.6 * k) + 0.15 * spent * s + 0.7 * k * swing, -s * (0.16 + 0.14 * spent + 0.08 * k), 0)
        leg["knee"].rotation_euler = ((0.5 if s > 0 else 0.12) + 0.45 * spent + 0.95 * k * max(0.0, math.sin(beat + (0 if s > 0 else math.pi) + 1.3)), 0, 0)
        leg["foot"].rotation_euler = (0.35 * k * math.sin(beat * 2 + s) + 0.45 * spent - 0.05 * math.sin(phase * 2 + s) - (0.5 * twitch if s > 0 else 0), 0, 0)
        for ob in leg.values():
            key(ob, "rotation_euler", f)


# Haltungen der Rentiere: Hals und Kopf (nicken, drehen, schief legen), Kiefer, Lid (-0.5 offen, kleiner ist weiter auf), Ohren,
# Augen (wie weit die Pupillen nach links vorauseilen, dann sieht man das Weiße)
POSES_A = dict(
    sniff=dict(neck_pitch=0.42, neck_yaw=0.1, head_pitch=-0.22, head_yaw=0.12, roll=0.0, jaw=0.0, lid=-0.75, ears=0.75, eyes=0.3),
    recoil=dict(neck_pitch=-0.08, neck_yaw=0.1, head_pitch=-0.1, head_yaw=0.1, roll=0.0, jaw=0.22, lid=-1.0, ears=1.35, eyes=0.4),
    wary=dict(neck_pitch=0.2, neck_yaw=0.1, head_pitch=-0.15, head_yaw=0.12, roll=0.0, jaw=0.05, lid=-0.8, ears=1.0, eyes=0.35),
    to_other=dict(neck_pitch=-0.05, neck_yaw=-0.5, head_pitch=-0.3, head_yaw=-0.6, roll=0.1, jaw=0.05, lid=-0.8, ears=0.8, eyes=-0.35),
    viewer=dict(neck_pitch=0.05, neck_yaw=0.38, head_pitch=-0.05, head_yaw=0.42, roll=-0.2, jaw=0.1, lid=-0.95, ears=1.05, eyes=0.0))
SCRIPT_A = [(0, "sniff"), (100, "sniff"), (113, "recoil"), (150, "recoil"), (186, "wary"), (GLANCE, "wary"), (GLANCE + 10, "to_other"), (GLANCE_BACK, "to_other"),
            (GLANCE_BACK + 11, "wary"), (234, "wary"), (241, "recoil"), (262, "wary"), (268, "wary"), (284, "viewer"), (FILM + 12, "viewer"), (FILM + 24, "wary"),
            (FILM + 56, "wary"), (FILM + 72, "viewer"), (FILM + LOOP, "viewer")]
POSES_B = dict(
    stare=dict(neck_pitch=-0.18, neck_yaw=0.12, head_pitch=0.32, head_yaw=0.1, roll=0.0, jaw=0.03, lid=-0.8, ears=0.6, eyes=0.3),
    startle=dict(neck_pitch=-0.42, neck_yaw=0.12, head_pitch=0.38, head_yaw=0.1, roll=0.0, jaw=0.4, lid=-1.05, ears=0.35, eyes=0.4),
    gape=dict(neck_pitch=-0.25, neck_yaw=0.12, head_pitch=0.34, head_yaw=0.1, roll=0.0, jaw=0.2, lid=-0.9, ears=0.6, eyes=0.35),
    to_other=dict(neck_pitch=-0.1, neck_yaw=0.42, head_pitch=0.5, head_yaw=0.45, roll=-0.1, jaw=0.12, lid=-0.75, ears=0.7, eyes=0.45),
    puzzled=dict(neck_pitch=-0.2, neck_yaw=0.12, head_pitch=0.3, head_yaw=0.1, roll=0.4, jaw=0.06, lid=-0.8, ears=0.6, eyes=0.3),
    alarmed=dict(neck_pitch=-0.34, neck_yaw=0.12, head_pitch=0.34, head_yaw=0.1, roll=0.15, jaw=0.16, lid=-0.95, ears=0.4, eyes=0.4))
SCRIPT_B = [(0, "stare"), (104, "stare"), (112, "startle"), (124, "startle"), (160, "gape"), (GLANCE, "gape"), (GLANCE + 10, "to_other"), (GLANCE_BACK, "to_other"),
            (GLANCE_BACK + 11, "gape"), (234, "gape"), (241, "startle"), (TILT - 2, "gape"), (TILT + 10, "puzzled"), (FILM + 16, "puzzled"), (FILM + 24, "alarmed"),
            (FILM + 46, "alarmed"), (FILM + 64, "puzzled"), (FILM + LOOP, "puzzled")]
BLINKS_A, BLINKS_B = ((78, 3), (176, 3), (296, 3), (FILM + 66, 3)), ((84, 7), (300, 3), (FILM + 74, 3))  # Bild, Dauer des Schließens


def act(deer, poses, script, blinks, f, phase):
    pose = {name: path([(at, poses[which][name]) for at, which in script], f) for name in poses[script[0][1]]}
    k = kick(f)
    beat = 2 * math.pi * (f - 111) / 12
    follow = 0.03 * k * math.sin(beat * 0.5)  # die Augen folgen den Stiefeln
    deer["neck"].rotation_euler = (pose["neck_pitch"] + 0.012 * math.sin(phase), 0, pose["neck_yaw"])
    deer["head"].rotation_euler = (pose["head_pitch"] + follow, pose["roll"], pose["head_yaw"] + follow)
    deer["jaw"].rotation_euler = (pose["jaw"], 0, 0)
    shut = max(pulse(f, at, 2, takes) for at, takes in blinks)
    flick = pulse(f, PUFF + 2, 2, 8) + pulse(f, FILM + 96, 2, 6)  # die Ohren zucken bei der Rußwolke
    for i, sx in enumerate((-1, 1)):
        deer["lids"][i].rotation_euler = (pose["lid"] + (1.45 - pose["lid"]) * shut, 0, sx * 0.42)
        deer["eyes"][i].rotation_euler = (0, 0, sx * 0.42 + pose["eyes"] + 2 * follow)
        key(deer["eyes"][i], "rotation_euler", f)
        deer["ears"][i].rotation_euler = (0.35 * flick * (i == 0), sx * (pose["ears"] + 0.3 * flick * (i == 1)), 0)
        key(deer["lids"][i], "rotation_euler", f), key(deer["ears"][i], "rotation_euler", f)
    deer["tail"].rotation_euler = (0.12 * math.sin(phase * 2), 0, 0.2 * math.sin(phase * 4))
    for part in ("neck", "head", "jaw", "tail"):
        key(deer[part], "rotation_euler", f)


def animate_nose(f, phase):
    """Die rote Nase glimmt, bei jedem Schreck blitzt sie auf."""
    glow = 0.8 + 0.25 * math.sin(phase * 2) + 2.6 * pulse(f, 112, 3, 26) + 1.8 * pulse(f, 241, 3, 20) + 1.8 * pulse(f, FILM + 24, 4, 22)
    deer_b["nose_glow"].default_value = glow
    nose_lamp.data.energy = 1.4 * glow
    key(deer_b["nose_glow"], "default_value", f), key(nose_lamp.data, "energy", f)


# Rußwolke: Bälle, die aus der Öffnung quellen, wachsen und verwehen. Jeder trägt seine Deckkraft in der Objektfarbe.
PUFFMAT = bpy.data.materials.new("Rußwolke")
PUFFMAT.use_nodes = True
PUFFMAT.node_tree.nodes.clear()
k = Nodes(PUFFMAT.node_tree)
dark, clear, both, out = (k.new(kind) for kind in ("ShaderNodeBsdfDiffuse", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeOutputMaterial"))
dark.inputs["Color"].default_value = (0.03, 0.028, 0.03, 1)
soft = k.math("POWER", k.math("SUBTRACT", 1.0, k.new("ShaderNodeLayerWeight").outputs["Facing"]), 1.4)
k.put(both.inputs[0], k.math("MULTIPLY", soft, k.new("ShaderNodeObjectInfo").outputs["Alpha"]))
k.put(both.inputs[1], clear.outputs[0]), k.put(both.inputs[2], dark.outputs[0])
k.put(out.inputs["Surface"], both.outputs[0])
PUFFMAT.surface_render_method = "BLENDED"
puff_mesh = Mesh()
ball(puff_mesh, (0, 0, 0), 1, 0, 16)
puff_mesh = puff_mesh.build("Rußballen", [PUFFMAT], (0,))
puffs = []
for i in range(12):
    ob = place(puff_mesh, (cx, cy, CHIMNEY_TOP))
    ob.visible_shadow = False
    a = rng.uniform(0, 2 * math.pi)
    puffs.append((ob, np.array([math.cos(a) * rng.uniform(0.1, 0.5), math.sin(a) * rng.uniform(0.1, 0.5), rng.uniform(0.7, 1.5)]), rng.uniform(0.13, 0.24),
                  rng.uniform(0, 6), rng.uniform(34, 52), np.array([math.cos(a), math.sin(a), 0]) * rng.uniform(0.15, 0.36)))


def animate_puffs(f):
    for ob, drift, size, delay, life, start in puffs:
        age = (f - PUFF - delay) / life
        alive = 0 <= age <= 1
        ob.location = tuple(np.array([cx, cy, CHIMNEY_TOP + 0.05]) + start + drift * (age ** 0.6 if alive else 0) + np.array([0.25, 0.08, 0]) * max(age, 0) ** 2)
        ob.scale = (size * (0.35 + 1.5 * age ** 0.5),) * 3 if alive else (0.001,) * 3
        ob.color = (1, 1, 1, 0.6 * float(smooth(0, 0.08, age)) * (1 - age) ** 1.3 if alive else 0.0)
        key(ob, "location", f), key(ob, "scale", f), key(ob, "color", f)


def animate_figures(f, phase):
    animate_legs(f, phase)
    act(deer_a, POSES_A, SCRIPT_A, BLINKS_A, f, phase)
    act(deer_b, POSES_B, SCRIPT_B, BLINKS_B, f, phase)
    animate_nose(f, phase)
    animate_puffs(f)


# Wo die Köpfe stehen, wenn die Kamera bei den Rentieren ankommt, und wo die Stiefel sind
animate_figures(ARRIVE, 0.0)
bpy.context.view_layer.update()
HEAD_A, HEAD_B = (deer["head"].matrix_world @ Vector((0, -0.12, 0.05)) for deer in (deer_a, deer_b))
HEADS = (HEAD_A + HEAD_B) / 2
LEGS_AT = Vector((cx, cy, CHIMNEY_TOP + 0.4))
print("Köpfe:", tuple(round(v, 2) for v in HEAD_A), tuple(round(v, 2) for v in HEAD_B))

# ---------------------------------------------------------------- Mond, Wolken und Sterne
MOON_DIR = toward(math.radians(25.5), math.radians(17.5))
MOON_SIZE = math.radians(5.2)  # Halbmesser am Himmel, märchenhaft groß


def cloud_cover(k, look):
    """Wolkendecke in Blickrichtung look (0 klar, 1 dicht). Um den Mond bleibt der Himmel offen."""
    stretched = k.new("ShaderNodeMapping")
    stretched.inputs["Scale"].default_value = (1, 1, 3.2)
    k.put(stretched.inputs["Vector"], look)
    puffs = flowing(k, stretched.outputs[0], 2.6, 8, (0.018, -0.006, 0.0))
    banks = flowing(k, stretched.outputs[0], 0.75, 2, (0.018, -0.006, 0.0))  # große Bänke und Lücken
    near = k.vmath("DOT_PRODUCT", look, tuple(MOON_DIR))
    court = k.math("POWER", k.remap(near, 0.9, 0.998), 2.0)
    edge = k.math("ADD", k.math("MULTIPLY_ADD", court, 0.13, 0.5), k.math("MULTIPLY_ADD", banks, -0.5, 0.25))
    thick = k.remap(puffs, k.math("ADD", edge, 0.02), k.math("ADD", edge, 0.24))
    return k.remap(puffs, k.math("SUBTRACT", edge, 0.09), k.math("ADD", edge, 0.07)), thick, near


world = bpy.data.worlds.new("Nacht")
scene.world = world
world.use_nodes = True
k = Nodes(world.node_tree)
look = k.new("ShaderNodeTexCoord").outputs["Generated"]
sep = k.new("ShaderNodeSeparateXYZ")
k.put(sep.inputs[0], look)
night = k.ramp(sep.outputs["Z"], [(0.0, (0.035, 0.07, 0.17)), (1.0, (0.003, 0.007, 0.03)), (0.25, (0.012, 0.028, 0.085))])
cover, thick, near = cloud_cover(k, look)
halo, court = k.math("POWER", k.remap(near, 0.6, 1.0), 3.0), k.math("POWER", k.remap(near, 0.94, 1.0), 3.0)
clear_sky = k.mix(court, night, (0.16, 0.22, 0.4), "ADD")
# Das Mondlicht scheint durch die dünnen Ränder, die dicken Kerne bleiben dunkel.
through = k.math("MULTIPLY", k.math("MULTIPLY_ADD", thick, -0.86, 1.0), k.math("MULTIPLY_ADD", halo, 0.5, 0.045))
clouds = k.mix(through, k.mix(thick, (0.02, 0.03, 0.062), (0.006, 0.009, 0.022)), (0.6, 0.68, 0.9), "ADD")
seen = k.mix(cover, clear_sky, clouds)
# Die Kamera sieht den gemalten Himmel, der Schnee bekommt ein gleichmäßiges blaues Streulicht.
rays = k.new("ShaderNodeLightPath")
k.put(world.node_tree.nodes["Background"].inputs[0], k.mix(rays.outputs["Is Camera Ray"], (0.1, 0.17, 0.36), seen))
k.put(world.node_tree.nodes["Background"].inputs[1], k.blend(rays.outputs["Is Camera Ray"], 0.6, 1.0))

MOON, _, _, mb = material("Mond")
k = Nodes(MOON.node_tree)
coord = k.new("ShaderNodeTexCoord").outputs["Object"]
seas = k.remap(k.math("MULTIPLY_ADD", k.noise(coord, 7, 6), 0.22, k.noise(coord, 1.7, 3)), 0.5, 0.68)
mb.inputs["Base Color"].default_value = (0, 0, 0, 1)
mb.inputs["Specular IOR Level"].default_value = 0
k.put(mb.inputs["Emission Color"], k.mix(seas, (1.0, 0.94, 0.8), (0.42, 0.43, 0.5)))
mb.inputs["Emission Strength"].default_value = 1.7
orb = Mesh()
ball(orb, (0, 0, 0), 1, 0, 64)
moon_ob = place(orb.build("Mond", [MOON], (0,)), tuple(MOON_DIR * 2000), (0.4, 0.2, 1.1), 2000 * math.tan(MOON_SIZE))
moon_ob.visible_shadow = False

STAR = bpy.data.materials.new("Stern")
STAR.use_nodes = True
STAR.node_tree.nodes.clear()
k = Nodes(STAR.node_tree)
gaze = k.vmath("MULTIPLY", k.new("ShaderNodeNewGeometry").outputs["Incoming"], (-1, -1, -1))
veil = cloud_cover(k, gaze)[0]
shine, clear, both, out = (k.new(kind) for kind in ("ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeOutputMaterial"))
shine.inputs["Color"].default_value, shine.inputs["Strength"].default_value = (0.85, 0.9, 1.0, 1), 9
k.put(both.inputs[0], k.math("SUBTRACT", 1.0, k.remap(veil, 0.0, 0.45)))
k.put(both.inputs[1], clear.outputs[0]), k.put(both.inputs[2], shine.outputs[0])
k.put(out.inputs["Surface"], both.outputs[0])
stars = Mesh()
count = 0
while count < 1700:
    way = toward(rng.uniform(math.radians(-70), math.radians(110)), math.asin(rng.uniform(math.sin(math.radians(3)), math.sin(math.radians(70)))))
    if way.angle(MOON_DIR) < MOON_SIZE * 1.5:
        continue
    count += 1
    ball(stars, way * 1800, 0.5 + 1.9 * rng.random() ** 6, 0, 5)
star_ob = place(stars.build("Sterne", [STAR], (0,)))
star_ob.visible_shadow = False

# ---------------------------------------------------------------- Licht und Dunst
moon_data = bpy.data.lights.new("Mondlicht", "SUN")
moon_data.color, moon_data.angle, moon_data.energy = (0.72, 0.82, 1.0), 0.045, 2.6
moon_data.volume_factor, moon_data.specular_factor = 0.12, 0.5  # mehr Streulicht stünde als heller Streifen unter dem Mond
moon_light = bpy.data.objects.new("Mondlicht", moon_data)
moon_light.rotation_euler = (-toward(math.radians(25.5), math.radians(24))).to_track_quat("-Z", "Y").to_euler()  # etwas steiler als der Mond steht
scene.collection.objects.link(moon_light)
sky_data = bpy.data.lights.new("Himmelslicht", "SUN")
sky_data.color, sky_data.angle, sky_data.energy, sky_data.use_shadow = (0.42, 0.58, 1.0), 0.7, 0.42, False
sky_light = bpy.data.objects.new("Himmelslicht", sky_data)
sky_light.rotation_euler = Vector((0.35, 1, -0.45)).to_track_quat("-Z", "Y").to_euler()  # von vorn, damit die Gesichter nicht im Schatten versinken
scene.collection.objects.link(sky_light)

fog = Mesh()
fog.add(np.array([(x, y, z) for x in (-900, 900) for y in (-200, 1250) for z in (GROUND - 30, 320)], float), CUBE)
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
k.put(vol.inputs["Density"], k.remap(sep.outputs["Z"], 110, GROUND, 0.00012, 0.0014))
place(fog.build("Dunst", [FOG])).display_type = "WIRE"

# ---------------------------------------------------------------- Kamera und Ablauf
cam, cam_data = camera()
cam_data.clip_start, cam_data.clip_end = 0.1, 2600
# Bild, Ort. Anflug von rechts mit Blick zum Mond, Halt bei den Rentieren, dann zurück und nach links bis zum Schlussbild.
if tall:
    CAM = [(0, (7.5, -30, 7.0)), (40, (1.1, -6.6, 2.5)), (ARRIVE, (-2.0, -2.3, 1.5)), (96, (-2.1, -2.4, 1.48)), (REVEAL, (-2.9, -3.5, 1.35)), (160, (-6.6, -9.3, -0.7)), (SETTLED, (-7.4, -10.4, -1.1))]
    AIM_END, LENS, PAN = Vector((-1.72, -0.5, 2.9)), [(0, 50), (ARRIVE, 30), (96, 30), (170, 34.5), (SETTLED, 35)], (96, 175)
else:
    CAM = [(0, (7.5, -30, 7.0)), (40, (1.2, -6.0, 2.5)), (ARRIVE, (-1.75, -1.75, 1.5)), (96, (-1.8, -1.85, 1.48)), (REVEAL, (-2.35, -2.3, 1.42)), (160, (-5.5, -6.9, -0.15)), (SETTLED, (-6.1, -7.7, -0.4))]
    AIM_END, LENS, PAN = Vector((-0.5, -0.5, 1.15)), [(0, 50), (ARRIVE, 30), (96, 30), (170, 44), (SETTLED, 46)], (96, 190)
CLOSE = HEADS - Vector(CAM[2][1])  # Blick vom Halt bei den Rentieren zu ihren Köpfen

wanted = {int(x) + d for x in opt.frames.split(",") for d in (-1, 0, 1)} if opt.frames else None
prev = None
for f in range(FILM + LOOP + 1):
    if wanted is not None and f not in wanted:
        continue
    pos = Vector(path(CAM, f))
    # Bis zur Ankunft bleibt der Blick in Richtung Mond und senkt sich nur, die Rentiere schieben sich von links ins Bild.
    gaze = MOON_DIR.lerp(CLOSE.normalized(), float(smooth(18, ARRIVE, f))).normalized()
    aim = (pos + gaze * CLOSE.length).lerp(HEADS, float(smooth(ARRIVE - 8, ARRIVE + 10, f))).lerp(AIM_END, float(smooth(*PAN, f)))
    quat = (aim - pos).to_track_quat("-Z", "Y")
    e = quat.to_euler("XYZ", prev) if prev else quat.to_euler()
    prev = e
    cam.location, cam.rotation_euler = pos, e
    cam_data.lens = path(LENS, f)
    key(cam, "location", f), key(cam, "rotation_euler", f), key(cam_data, "lens", f)

    phase = 2 * math.pi * (f - FILM) / LOOP
    animate_flows(f)
    animate_lanterns(f, phase)
    animate_figures(f, phase)
    hearth.data.energy = 9 * (1 + 0.1 * math.sin(phase * 3) + 0.06 * math.sin(phase * 7 + 1))
    star_lamp.data.energy = 22 * (1 + 0.05 * math.sin(phase * 2 + 2))
    key(hearth.data, "energy", f), key(star_lamp.data, "energy", f)

# Wo die wichtigen Dinge im Bild stehen (0 bis 1 von links und von oben), zum Einrichten der Kamera: KAMIN_PROBE=1, mit "nur" ohne Rendern
if os.environ.get("KAMIN_PROBE"):
    from bpy_extras.object_utils import world_to_camera_view
    scene.render.resolution_x, scene.render.resolution_y = SIZES[opt.format]
    for f in sorted({int(x) for x in opt.frames.split(",")} if opt.frames else range(0, FILM + 1, 6)):
        scene.frame_set(f)
        marks = {"Beine": LEGS_AT, "Kopf vorn": HEAD_A, "Kopf hinten": HEAD_B, "Mond": Vector(cam.matrix_world.translation) + MOON_DIR * 1000}
        marks.update({f"Stiefel {i}": leg["foot"].matrix_world @ Vector((0, -0.2, -0.05)) for i, leg in enumerate(father["legs"])})
        print(f, "  ".join(f"{name} {v.x:.2f}/{1 - v.y:.2f}" for name, v in ((n, world_to_camera_view(scene, cam, p)) for n, p in marks.items())))
    if os.environ["KAMIN_PROBE"] == "nur":
        sys.exit(0)

render(exposure=0.55, fog_end=900)

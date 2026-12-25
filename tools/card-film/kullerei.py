"""Baut und rendert den Kartenfilm "Kullerei": Ein Osterei kullert aus dem Korb durch den Frühlingsgarten bis ins Nest
beim Osterhasen. Wo es vorbeirollt, gehen die Knospen auf, und wenn es im Nest landet, blüht der ganze Garten.

Die erste Frühlingskarte bei Tageslicht: Morgensonne im Gegenlicht und Dunst. Garten, Figuren, Blumen und Eier sind
eigene Formen aus Code. Maßstab: Eine Einheit sind 10 cm. Aufruf und Bausteine siehe bausteine.py.

Zum Ausprobieren: KULLEREI_ENTWURF=1 baut weniger Gras und Blumen, KULLEREI_BLICK="x,y,z,zielx,ziely,zielz,brennweite"
ersetzt die Kamera in allen Bildern.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bausteine import *  # noqa: E402,F403  bringt auch bpy, math, np, Matrix und Vector mit
from mathutils import Quaternion  # noqa: E402

rng = np.random.default_rng(23)
tall = opt.format == "tall"
UP = np.array([0, 0, 1.0])
DRAFT = bool(os.environ.get("KULLEREI_ENTWURF"))
BLICK = os.environ.get("KULLEREI_BLICK")

# ---------------------------------------------------------------- Takt
# Die Musik (tools/card-music/kullerei.mjs) zählt Sechsachtel, ein Schlag sind 0,6 s = 18 Bilder. Auf diesen Schlägen
# liegt alles, was dem Ei zustößt. Wer hier Zeiten ändert, muss das Stück mitziehen.
PUSH, DROP, LAND = 8, 18, 36  # das Küken schubst, das Ei kippt über den Korbrand, es landet im Gras
LOG_IN, LOG_OUT = 90, 108  # durch den hohlen Stamm
JUMP, TOUCH = 162, 180  # Sprung über den Maulwurfshügel
RIM, PLOP = 276, 288  # Hüpfer über den Nestrand, Landung im Nest: Hier erscheint der Gruß (9,6 s)
OPEN_TIME = 22.0  # so viele Bilder braucht eine Blüte zum Aufgehen


# ---------------------------------------------------------------- Kurzschrift für Knoten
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

    def ramp(self, fac, stops):
        node = self.new("ShaderNodeValToRGB")
        elements = node.color_ramp.elements
        while len(elements) < len(stops):
            elements.new(0.5)
        for element, (pos, color) in zip(elements, stops):
            element.position, element.color = pos, (*color, 1)
        self.put(node.inputs[0], fac)
        return node.outputs[0]

    def noise(self, scale, detail=2.0, vector=None, rough=0.5):
        node = self.new("ShaderNodeTexNoise")
        node.inputs["Scale"].default_value, node.inputs["Detail"].default_value, node.inputs["Roughness"].default_value = scale, detail, rough
        self.put(node.inputs["Vector"], vector)
        return node.outputs["Factor"]

    def attr(self, name, out="Fac"):
        return self.new("ShaderNodeAttribute", attribute_name=name).outputs[out]

    def remap(self, value, lo, hi, a=0.0, b=1.0, kind="SMOOTHSTEP"):
        node = self.new("ShaderNodeMapRange", interpolation_type=kind)
        for name, v in (("Value", value), ("From Min", lo), ("From Max", hi), ("To Min", a), ("To Max", b)):
            self.put(node.inputs[name], v)
        return node.outputs[0]

    def value(self, name, start=0.0):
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


def see_through(mat, k, bsdf, color, amount):
    """Ein Teil des Lichts scheint durch: Blätter und Blüten glühen im Gegenlicht."""
    through, both = k.new("ShaderNodeBsdfTranslucent"), k.new("ShaderNodeMixShader")
    k.put(through.inputs["Color"], color)
    both.inputs[0].default_value = amount
    k.l.new(bsdf.outputs[0], both.inputs[1])
    k.l.new(through.outputs[0], both.inputs[2])
    k.l.new(both.outputs[0], k.n["Material Output"].inputs["Surface"])
    mat.thickness_mode = "SLAB"


def colored(name, rough=0.55, through=0.0, sheen=0.2, coat=0.0):
    """Material, das die Farbe je Punkt aus dem Attribut "Farbe" nimmt."""
    mat, k, bsdf = surface(name)
    color = k.attr("Farbe", "Color")
    k.put(bsdf.inputs["Base Color"], color)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Sheen Weight"].default_value = sheen
    if coat:
        bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = coat, 0.12
    if through:
        see_through(mat, k, bsdf, color, through)
    return mat


def bloom_material():
    """Blüten und Blätter, die aufgehen: Die Farbe wandert von der Knospe ("Knospe") zur offenen Blüte ("Farbe")."""
    mat, k, bsdf = surface("Blüte")
    color = k.mix(k.attr("offen"), k.attr("Knospe", "Color"), k.attr("Farbe", "Color"))
    k.put(bsdf.inputs["Base Color"], color)
    bsdf.inputs["Roughness"].default_value = 0.5
    bsdf.inputs["Sheen Weight"].default_value = 0.2
    see_through(mat, k, bsdf, color, 0.4)
    return mat


def dry(name, dark, light, tex_scale, bump=0.0, stretch=None, rough=0.85):
    """Farbe mit Rauschen wie in den Winterszenen, nur ohne Schnee."""
    return snowy(name, dark, light, 5, 6, tex_scale, bump=bump, stretch=stretch, rough=rough)


def felt_material():
    """Filz wie bei den anderen Karten, nur gröber: Diese Figuren sind viermal so groß."""
    mat, k, bsdf = surface("Filz grob")
    k.put(bsdf.inputs["Base Color"], k.attr("Farbe", "Color"))
    bsdf.inputs["Roughness"].default_value = 0.95
    bsdf.inputs["Sheen Weight"].default_value = 0.35
    k.put(bsdf.inputs["Normal"], k.bump(k.noise(22, 4), 0.45, 0.05))
    return mat


BLOOM = bloom_material()
PLANT = colored("Pflanze", 0.5, 0.38)
MATT = colored("Farbe matt", 0.7)
SHELL = colored("Eierschale", 0.38, sheen=0.0, coat=0.12)
FILZ = felt_material()
BARK_OLD = dry("Apfelbaumrinde", (0.035, 0.022, 0.016), (0.2, 0.13, 0.085), 1.1, bump=1.0, stretch=(2.2, 2.2, 0.45))
TWIG = dry("Zweig", (0.06, 0.035, 0.022), (0.2, 0.12, 0.07), 2.5, bump=0.4)
WOOD_CUT = dry("Schnittholz", (0.34, 0.21, 0.1), (0.6, 0.42, 0.22), 4, bump=0.3)
WICKER = dry("Weide", (0.2, 0.11, 0.045), (0.5, 0.31, 0.13), 3.5, bump=0.6, stretch=(1, 1, 9))
STRAW = dry("Stroh", (0.45, 0.3, 0.09), (0.8, 0.6, 0.24), 6, bump=0.5, rough=0.8)
PICKET = dry("Zaunlatte", (0.2, 0.15, 0.1), (0.42, 0.34, 0.25), 0.6, bump=0.3, stretch=(3, 3, 0.3))
MOSS = dry("Moos", (0.03, 0.09, 0.012), (0.1, 0.2, 0.03), 5, bump=0.8)
POT = plain("Farbtopf", (0.75, 0.72, 0.66), 0.35)
PETAL_FALL = plain("Blütenblatt", (1.0, 0.82, 0.86), 0.6)
MOTE = plain("Blütenstaub", (1.0, 0.86, 0.55), 1, 0, 5.0)

GREEN = [(0.05, 0.2, 0.035), (0.08, 0.26, 0.05), (0.04, 0.16, 0.06), (0.1, 0.27, 0.04)]


def greenish(color, amount=0.5, dark=0.85):
    """Farbe einer Knospe: der Blütenton, zum Grün hin gedämpft."""
    return tuple((np.asarray(color, float) * (1 - amount) + np.array((0.16, 0.36, 0.08)) * amount) * dark)


# ---------------------------------------------------------------- Der Weg des Eis
# Der gemähte Rasenweg schlängelt sich vom Korb oben (y = -62) hinunter zum Nest bei (0, 0).
WAY_KEYS = [(-84.0, (0.0, 0, 0)), (-66.0, (0.0, 0, 0)), (-61.0, (-0.1, 0, 0)), (-54.0, (-2.2, 0, 0)), (-46.0, (-3.4, 0, 0)), (-39.0, (-1.4, 0, 0)),
            (-33.0, (2.4, 0, 0)), (-27.0, (4.2, 0, 0)), (-20.5, (2.4, 0, 0)), (-14.0, (-0.3, 0, 0)), (-7.0, (-0.3, 0, 0)), (0.0, (0.0, 0, 0)), (10.0, (0.0, 0, 0))]
_Y = np.linspace(-84, 10, 1881)
_X = np.array([spline(WAY_KEYS, y)[0] for y in _Y])
_S = np.concatenate([[0], np.cumsum(np.hypot(np.diff(_X), np.diff(_Y)))])
Y_LAND = -60.4  # hier fällt das Ei ins Gras, von hier zählt die Strecke s
_S -= np.interp(Y_LAND, _Y, _S)
S_NEST = float(np.interp(0.0, _Y, _S))
S_RIM = S_NEST - 1.75


def way_x(y):
    return np.interp(y, _Y, _X)


def at_s(s):
    """Punkt auf dem Weg nach s Einheiten Strecke."""
    y = np.interp(s, _S, _Y)
    return way_x(y), y


def heading(s):
    (x0, y0), (x1, y1) = at_s(s - 0.2), at_s(s + 0.2)
    return math.atan2(y1 - y0, x1 - x0)


FRAMES = np.arange(FILM + LOOP + 2)  # ein Bild mehr, damit auch das letzte seine Bewegungsunschärfe bekommt
_speed = (0.3 + 0.7 * smooth(LAND, 84, FRAMES) - 0.55 * smooth(236, RIM, FRAMES)) * ((FRAMES >= LAND) & (FRAMES < RIM))
S_EGG = np.concatenate([[0], np.cumsum(_speed[:-1])])  # Strecke des Eis je Bild
S_EGG *= S_RIM / S_EGG[RIM]
S_EGG[RIM:PLOP] = S_RIM + (S_NEST - S_RIM) * (FRAMES[RIM:PLOP] - RIM) / (PLOP - RIM)
S_EGG[PLOP:] = S_NEST
MOLE = np.array(at_s(S_EGG[JUMP]))  # Kuppe des Maulwurfshügels: Hier hebt das Ei ab
LOG_S = (float(S_EGG[LOG_IN]), float(S_EGG[LOG_OUT]))  # der hohle Stamm liegt genau zwischen diesen Schlägen
LOG_R, LOG_WALL = 1.35, 0.3
BASKET = np.array([-2.7, -62.9])


def ground(x, y):
    """Sanfter Hang vom Korb hinunter zum Nest, am Weg glatt, ringsum Wellen, hinten Hügel für den Horizont."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    slope = 6.0 * smooth(6.0, -70.0, y)
    off = np.abs(x - way_x(y))
    rolling = (0.55 * np.sin(x * 0.13 + 1.0) * np.sin(y * 0.11 + 0.4) + 0.22 * np.sin(x * 0.31 - y * 0.23 + 2.0)) * smooth(2.0, 9.0, off) * smooth(3.5, 9, np.hypot(x + 1, y))
    far = 9 * smooth(60, 240, y) ** 1.3 + 30 * smooth(200, 560, y) + 8 * smooth(50, 220, np.abs(x)) + 0.02 * np.maximum(-y - 84, 0) ** 1.5
    wrinkles = far * 0.14 * (np.sin(x * 0.011 + y * 0.006 + 1) + 0.6 * np.sin(x * 0.027 - y * 0.019 + 2))
    mole = 0.8 * np.exp(-((x - MOLE[0]) ** 2 + (y - MOLE[1]) ** 2) / (2 * 0.8 ** 2))
    return slope + rolling + far + wrinkles + mole


def wake(x, y):
    """Bild, in dem es an dieser Stelle aufblüht: kurz bevor das Ei vorbeikommt, weiter weg vom Weg etwas später.
    So schiebt das Ei eine Welle aus aufgehenden Blüten vor sich her, die man vor der Kamera sieht."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    yc = np.clip(y, Y_LAND, 0.0)
    f = np.interp(np.interp(yc, _Y, _S), S_EGG[LAND:PLOP + 1], FRAMES[LAND:PLOP + 1])
    return f - 8 + np.minimum(np.hypot(x - way_x(yc), y - yc) * 0.9, 20.0)


# ---------------------------------------------------------------- Wo das Ei in jedem Bild ist
EGG_R = 0.27  # halbe Dicke des Eis
NEST_Z = float(ground(0, 0)) + 0.78  # so hoch liegt das Ei am Ende auf den anderen
G_BASKET = float(ground(*BASKET))
EGG_REST = np.array([BASKET[0] + 0.75, BASKET[1] + 0.85, G_BASKET + 2.12])  # oben auf dem Eierberg im Korb
EGG_EDGE = np.array([BASKET[0] + 1.35, BASKET[1] + 1.5, G_BASKET + 2.0])  # auf dem Korbrand


def egg_at(f):
    """Ort des Eis. Dazu, wie hoch es gerade über dem Boden hüpft."""
    if f < PUSH:
        return EGG_REST.copy(), 0.0
    if f < DROP:
        u = (f - PUSH) / (DROP - PUSH)
        return EGG_REST + (EGG_EDGE - EGG_REST) * u * u, 0.0
    x, y = at_s(S_EGG[f])
    g = float(ground(x, y)) + EGG_R
    if f < LAND:
        u = (f - DROP) / (LAND - DROP)
        p = EGG_EDGE + (np.array([x, y, g]) - EGG_EDGE) * u
        p[2] = EGG_EDGE[2] + 0.35 * math.sin(u * math.pi * 0.5) * (1 - u) - (EGG_EDGE[2] - g) * u * u
        return p, p[2] - g
    hop = 0.0
    if f < LAND + 10:
        u = (f - LAND) / 10
        hop = 0.55 * 4 * u * (1 - u)
    elif LOG_IN - 3 <= f <= LOG_OUT + 3:  # im Stamm rollt es auf dem Holz
        hop = LOG_WALL * float(smooth(LOG_IN - 3, LOG_IN, f) * (1 - smooth(LOG_OUT, LOG_OUT + 3, f)))
    elif JUMP <= f < TOUCH:
        u = (f - JUMP) / (TOUCH - JUMP)
        (x0, y0), (x1, y1) = at_s(S_EGG[JUMP]), at_s(S_EGG[TOUCH])
        z = float(ground(x0, y0)) + (float(ground(x1, y1)) - float(ground(x0, y0))) * u + 1.9 * 4 * u * (1 - u) + EGG_R
        return np.array([x, y, z]), z - g
    elif TOUCH <= f < TOUCH + 10:
        u = (f - TOUCH) / 10
        hop = 0.45 * 4 * u * (1 - u)
    elif RIM <= f < PLOP:
        u = (f - RIM) / (PLOP - RIM)
        x0, y0 = at_s(S_RIM)
        z = float(ground(x0, y0)) + EGG_R + (NEST_Z - float(ground(x0, y0)) - EGG_R) * u + 0.95 * 4 * u * (1 - u)
        return np.array([x, y, z]), z - g
    elif f >= PLOP:
        t = f - PLOP
        return np.array([x, y, NEST_Z + 0.1 * math.exp(-t / 4) * abs(math.sin(t * 0.7))]), 0.0
    return np.array([x, y, g + hop]), hop


EGG = [egg_at(f) for f in FRAMES]

# ---------------------------------------------------------------- Kamerapfad
# Schmale Handys zeigen vom Hochformat nur die mittleren zwei Drittel der Breite: Dort steht die Kamera weiter hinten
# und mittig vor Nest, Hase und Küken. Im Querformat rückt die Gruppe nach links, rechts bleibt Platz für den Gruß.
GROUP_X = -0.7  # Mitte von Farbtöpfen, Hase, Nest und Küken
if tall:
    END, AIM_END, LENS = Vector((GROUP_X, -20.0, 0.0)), Vector((GROUP_X, 0.0, 5.0)), 26
else:
    END, AIM_END, LENS = Vector((0.9, -11.6, 0.0)), Vector((3.3, 0.0, 2.95)), 27
END.z = float(ground(END.x, END.y)) + (2.7 if tall else 2.9)
GAP = 5.8  # so weit bleibt die Kamera hinter dem Ei
if tall:  # weiter weg, damit Korb und Küken in die mittleren zwei Drittel passen
    START = np.array([0.3, -76.5, float(ground(0.3, -76.5)) + 2.9])
    START_AIM = np.array([-1.6, -61.2, G_BASKET + 1.7])
else:
    START = np.array([1.5, -70.5, float(ground(1.5, -70.5)) + 2.7])
    START_AIM = np.array([-1.9, -61.0, G_BASKET + 1.5])


def soft_way(s, reach=3.5):
    """Der Weg, in den Kurven abgerundet: Mittel über ein Stück davor und dahinter."""
    x, y = at_s(np.asarray(s, float)[..., None] + np.linspace(-reach, reach, 9))
    return x.mean(-1), y.mean(-1)


def camera_at(f):
    """Die Kamera fliegt dem Ei hinterher: erst am Korb, dann knapp über dem Rasen, am Ende bleibt sie vor dem Nest stehen."""
    s = S_EGG[f] - GAP
    x, y = soft_way(s)
    over_log = float(smooth(LOG_S[0] - 5.0, LOG_S[0] - 1.0, s) * (1 - smooth(LOG_S[1] + 0.5, LOG_S[1] + 4.5, s)))
    follow = np.array([x, y, float(ground(x, y)) + 3.0 + 1.7 * over_log])
    tx, ty = at_s(S_EGG[f] + 8.0)
    aim = np.array([tx, ty, float(ground(tx, ty)) + 0.5 + 0.35 * EGG[f][1]])
    a = float(smooth(20, 86, f))
    pos, look = START + (follow - START) * a, START_AIM + (aim - START_AIM) * float(smooth(14, 70, f))
    b = float(smooth(226, 280, f))
    return pos + (np.array(END) - pos) * b, look + (np.array(AIM_END) - look) * b


CAM = [camera_at(f) for f in FRAMES]
CAM_POS = np.array([c[0] for c in CAM])

# ---------------------------------------------------------------- Netze
def grid(rows, cols, loop=False):
    """Vierecke eines Gitters aus rows x cols Punkten, mit loop rundum geschlossen."""
    idx = np.arange(rows * cols).reshape(rows, cols)
    if loop:
        nxt = np.roll(idx, -1, 1)
        return np.stack([idx[:-1], nxt[:-1], nxt[1:], idx[1:]], -1).reshape(-1, 4)
    return np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)


def fast_mesh(name, verts, quads, mats, colors=None, flat=False):
    """Netz aus Vierecken, ohne Umweg über Python-Listen. colors wird das Attribut "Farbe"."""
    verts, quads = np.asarray(verts, np.float32).reshape(-1, 3), np.asarray(quads, np.int32).reshape(-1, 4)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(verts))
    me.vertices.foreach_set("co", verts.ravel())
    me.loops.add(quads.size)
    me.loops.foreach_set("vertex_index", quads.ravel())
    me.polygons.add(len(quads))
    me.polygons.foreach_set("loop_start", np.arange(len(quads), dtype=np.int32) * 4)
    for mat in mats:
        me.materials.append(mat)
    me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.full(len(quads), not flat))
    if colors is not None:
        paint(me, "Farbe", colors)
    return me


def paint(me, name, values):
    """Hängt Werte je Punkt an: Zahlen, Vektoren (n, 3) als Farbe oder mit vector=True als Vektor."""
    values = np.asarray(values, np.float32)
    if values.ndim == 1:
        me.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", values)
    else:
        rgba = np.ones((len(values), 4), np.float32)
        rgba[:, :3] = values
        me.attributes.new(name, "FLOAT_COLOR", "POINT").data.foreach_set("color", rgba.ravel())


def frame(direction):
    """Drehung, deren z-Achse in die Richtung zeigt."""
    d = np.asarray(direction, float)
    d = d / np.linalg.norm(d)
    ref = np.array([1.0, 0, 0]) if abs(d[0]) < 0.9 else np.array([0, 1.0, 0])
    x = np.cross(ref, d)
    x /= np.linalg.norm(x)
    return np.stack([x, np.cross(d, x), d], 1)


def frames(directions, r):
    """Wie frame(), für viele Richtungen auf einmal und um die Achse zufällig gedreht."""
    d = np.asarray(directions, float)
    d = d / np.linalg.norm(d, axis=1)[:, None]
    x = np.cross(r.normal(0, 1, d.shape), d)
    x /= np.linalg.norm(x, axis=1)[:, None]
    return np.stack([x, np.cross(d, x), d], 2)


def rot(axis, angle):
    return np.array(Matrix.Rotation(angle, 3, axis))


def turns(angles, scale=1.0, stretch=1.0):
    """Drehungen um die Hochachse als (n, 3, 3), mit Größe und Streckung nach oben."""
    a = np.asarray(angles, float)
    m = np.zeros((len(a), 3, 3))
    m[:, 0, 0], m[:, 0, 1], m[:, 1, 0], m[:, 1, 1], m[:, 2, 2] = np.cos(a), -np.sin(a), np.sin(a), np.cos(a), stretch
    return m * np.broadcast_to(np.asarray(scale, float), (len(a),))[:, None, None]


_SPHERES = {}


def blob(center, radius, fr=None, seg=6):
    """Ellipsoid, auf Wunsch gedreht."""
    if seg not in _SPHERES:
        u, v = np.linspace(0, np.pi, seg // 2 + 2), np.linspace(0, 2 * np.pi, seg, endpoint=False)
        g = np.stack([np.outer(np.sin(u), np.cos(v)), np.outer(np.sin(u), np.sin(v)), np.outer(np.cos(u), np.ones(seg))], -1)
        _SPHERES[seg] = (g.reshape(-1, 3), grid(len(u), seg, True))
    v, q = _SPHERES[seg]
    p = v * np.broadcast_to(np.asarray(radius, float), 3)
    if fr is not None:
        p = p @ np.asarray(fr).T
    return p + np.asarray(center, float), q


def lathe(profile, center=(0, 0, 0), fr=None, seg=8, lobes=0, wave=0.0):
    """Drehkörper aus (Radius, Höhe). Mit lobes wird der Rand nach oben hin wellig."""
    prof = np.asarray(profile, float)
    th = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    rad = prof[:, 0][:, None] * (1 + wave * np.cos(lobes * th)[None, :] * np.linspace(0, 1, len(prof))[:, None])
    g = np.stack([rad * np.cos(th), rad * np.sin(th), np.repeat(prof[:, 1][:, None], seg, 1)], -1)
    if fr is not None:
        g = g @ np.asarray(fr).T
    return g.reshape(-1, 3) + np.asarray(center, float), grid(len(prof), seg, True)


def stalk(height, lean, radius, n=5, sides=5):
    """Leicht gebogener Stängel. Liefert auch seine Spitze."""
    s = np.linspace(0, 1, n)
    mid = np.asarray(lean, float)[None, :] * (s ** 2)[:, None] + UP[None, :] * (height * s)[:, None]
    th = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    ring = np.stack([np.cos(th), np.sin(th), np.zeros(sides)], -1)
    return (mid[:, None] + np.linspace(radius, radius * 0.6, n)[:, None, None] * ring[None]).reshape(-1, 3), grid(n, sides, True), mid[-1]


def petal(center, fr, turn, tilt, bend, length, width, cup=0.3, start=0.0, n=5, m=3):
    """Blütenblatt als Gitter. tilt ist der Winkel zur Blütenachse am Ansatz, bend biegt es zur Spitze hin zur Achse zurück."""
    u = np.linspace(0, 1, n)
    phi = tilt - bend * u
    mid, step = (phi[:-1] + phi[1:]) / 2, length / (n - 1)
    rad = start + np.concatenate([[0], np.cumsum(np.sin(mid))]) * step
    ax = np.concatenate([[0], np.cumsum(np.cos(mid))]) * step
    w = width * np.sin(np.pi * (0.12 + 0.88 * u)) ** 0.75
    v = np.linspace(-1, 1, m)
    fr = np.asarray(fr, float)
    er = fr[:, 0] * math.cos(turn) + fr[:, 1] * math.sin(turn)
    et = -fr[:, 0] * math.sin(turn) + fr[:, 1] * math.cos(turn)
    inward = -np.cos(phi)[:, None, None] * er + np.sin(phi)[:, None, None] * fr[:, 2]
    p = (np.asarray(center, float) + rad[:, None, None] * er + ax[:, None, None] * fr[:, 2] + (w[:, None] * v[None, :])[..., None] * et
         + (cup * w[:, None] * v[None, :] ** 2)[..., None] * inward)
    return p.reshape(-1, 3), grid(n, m)


def blade(base, angle, length, width, rise=0.6, droop=0.5, fold=0.25, n=6):
    """Blatt, das vom Ansatz weg wächst, sich hebt und zur Spitze hin senkt."""
    fwd, side = np.array([math.cos(angle), math.sin(angle), 0]), np.array([-math.sin(angle), math.cos(angle), 0])
    u, v = np.linspace(0, 1, n)[:, None, None], np.array([-1.0, 0.0, 1.0])[None, :, None]
    w = width * np.sin(np.pi * u ** 0.75) ** 0.8
    p = np.asarray(base, float) + fwd * (length * u) + UP * (length * (rise * u - droop * u ** 2) + fold * w * np.abs(v)) + side * (v * w)
    return p.reshape(-1, 3), grid(n, 3)


class Dual:
    """Eine Pflanze in zwei Haltungen mit demselben Netz: a ist die Knospe, b die offene Blüte."""

    def __init__(self):
        self.a, self.b, self.ca, self.cb, self.q, self.n = [], [], [], [], [], 0

    def add(self, shut, wide, color, bud=None):
        va, vb = np.asarray(shut[0], float).reshape(-1, 3), np.asarray(wide[0], float).reshape(-1, 3)
        assert va.shape == vb.shape, (va.shape, vb.shape)
        col = np.broadcast_to(np.asarray(color, float), va.shape)
        self.a.append(va), self.b.append(vb), self.cb.append(col)
        self.ca.append(np.broadcast_to(np.asarray(col * 0.9 if bud is None else bud, float), va.shape))
        self.q.append(np.asarray(wide[1], int).reshape(-1, 4) + self.n)
        self.n += len(va)

    def done(self, top=None):
        a, b = np.concatenate(self.a), np.concatenate(self.b)
        return a, b, np.concatenate(self.ca), np.concatenate(self.cb), np.concatenate(self.q), float(b[:, 2].max() if top is None else top)


def rows(n, m, base, tip):
    """Farbverlauf entlang eines Blütenblatts vom Ansatz zur Spitze."""
    u = np.linspace(0, 1, n)[:, None] ** 0.7
    return np.repeat(np.asarray(base, float) * (1 - u) + np.asarray(tip, float) * u, m, 0)


# ---------------------------------------------------------------- Blumen
def tulip(seed, color, height=3.8):
    r, d = np.random.default_rng(seed), Dual()
    a = r.uniform(0, 6.28)
    lean = np.array([math.cos(a), math.sin(a), 0]) * 0.09 * height
    sa, sb = stalk(height * 0.8, lean * 0.8, 0.075), stalk(height, lean, 0.075)
    d.add(sa, sb, GREEN[0])
    base = np.asarray(color) * 0.75 + np.array([0.2, 0.2, 0.05])
    for i in range(6):
        turn, inner = i * math.pi / 3 + 0.1, i % 2
        d.add(petal(sa[2], np.eye(3), turn, 0.1, 0.5, 0.62, 0.2, 0.7, 0.07),
              petal(sb[2], np.eye(3), turn, 0.66 - 0.14 * inner, 0.6, 0.92, 0.33, 0.45, 0.09),
              rows(5, 3, base, np.asarray(color) * (0.84 if inner else 1.0)), greenish(color, 0.45))
    for i in range(2 + seed % 2):
        ang = a + 2.1 * i + r.uniform(-0.4, 0.4)
        d.add(blade((0, 0, 0.02), ang, 0.8, 0.2, 2.6, 0.5, 0.5, 7), blade((0, 0, 0.02), ang, 1.15, 0.3, 2.3, 0.7, 0.5, 7), GREEN[i % 4])
    return d.done()


def daffodil(seed, petals=(1.0, 0.8, 0.08), cup=(1.0, 0.5, 0.04), height=3.3):
    """Osterglocke: sechs Blätter und eine Trompete, die Blüte schaut etwa zur Kamera."""
    r, d = np.random.default_rng(seed), Dual()
    a = r.uniform(-0.8, 0.8) - math.pi / 2
    face = np.array([math.cos(a), math.sin(a), 0.22])
    lean = face * (1, 1, 0) * 0.1 * height
    sa, sb = stalk(height * 0.78, lean * 0.7, 0.06), stalk(height, lean, 0.06)
    d.add(sa, sb, GREEN[1])
    fa, fb = frame(UP + 0.25 * face), frame(face)
    for i in range(6):
        d.add(petal(sa[2], fa, i * math.pi / 3, 0.08, 0.2, 0.5, 0.12, 0.5, 0.04),
              petal(sb[2], fb, i * math.pi / 3, 1.36, 0.14, 0.74, 0.27, 0.14, 0.08),
              np.asarray(petals) * (0.9 if i % 2 else 1.0), greenish(petals, 0.55))
    d.add(lathe([(0.05, 0.0), (0.075, 0.15), (0.07, 0.3), (0.02, 0.4)], sa[2], fa, 8),
          lathe([(0.1, 0.0), (0.17, 0.2), (0.2, 0.42), (0.29, 0.56)], sb[2], fb, 8, 8, 0.1), cup, greenish(cup, 0.5))
    for i in range(3 + seed % 2):
        ang = a + 1.6 * i + r.uniform(-0.3, 0.3)
        d.add(blade((0, 0, 0), ang, 0.6, 0.085, 3.2, 0.5, 0.3, 7), blade((0, 0, 0), ang, 0.85, 0.1, 3.3, 0.9, 0.3, 7), GREEN[(i + 1) % 4])
    return d.done()


def crocus(seed, color):
    r, d = np.random.default_rng(seed), Dual()
    h = r.uniform(0.25, 0.4)
    d.add(lathe([(0.05, 0), (0.045, h * 0.6)], seg=5), lathe([(0.05, 0), (0.045, h)], seg=5), (0.85, 0.88, 0.8))
    base = np.asarray(color) * 0.6 + 0.38
    for i in range(6):
        d.add(petal((0, 0, h * 0.6), np.eye(3), i * math.pi / 3, 0.05, 0.22, 0.72, 0.13, 0.8, 0.03),
              petal((0, 0, h), np.eye(3), i * math.pi / 3, 0.6 - 0.12 * (i % 2), 0.55, 1.0, 0.28, 0.45, 0.05),
              rows(5, 3, base, color), greenish(color, 0.4))
    d.add(blob((0, 0, h * 0.6 + 0.2), 0.02), blob((0, 0, h + 0.42), (0.05, 0.05, 0.17)), (1.0, 0.45, 0.03))
    for i in range(5):
        ang = i * 1.3 + r.uniform(-0.3, 0.3)
        d.add(blade((0, 0, 0), ang, 0.3, 0.035, 2.6, 0.6, 0.2, 5), blade((0, 0, 0), ang, 0.42, 0.04, 2.6, 0.9, 0.2, 5), GREEN[i % 4])
    return d.done()


def daisy(seed, height=1.0):
    """Gänseblümchen: Die Knospe ist rosa, offen ist es weiß."""
    r, d = np.random.default_rng(seed), Dual()
    a = r.uniform(0, 6.28)
    lean = np.array([math.cos(a), math.sin(a), 0]) * 0.12 * height
    sa, sb = stalk(height * 0.7, lean, 0.03, 4, 4), stalk(height, lean, 0.03, 4, 4)
    d.add(sa, sb, GREEN[1])
    d.add(blob(sa[2], (0.06, 0.06, 0.04)), blob(sb[2] + UP * 0.02, (0.12, 0.12, 0.055)), (1.0, 0.72, 0.06), (0.6, 0.55, 0.1))
    for i in range(12):
        t = i * math.pi / 6 + r.uniform(-0.06, 0.06)
        d.add(petal(sa[2], np.eye(3), t, 0.25, 0.3, 0.15, 0.035, 0.2, 0.03, 3, 2),
              petal(sb[2], np.eye(3), t, 1.42 + r.uniform(-0.1, 0.1), 0.14, 0.3, 0.06, 0.1, 0.09, 3, 2), (0.97, 0.96, 0.93), (0.9, 0.5, 0.58))
    for i in range(4):
        ang = i * 1.6 + r.uniform(-0.4, 0.4)
        d.add(blade((0, 0, 0.01), ang, 0.26, 0.07, 0.5, 0.5, 0.2, 4), blade((0, 0, 0.01), ang, 0.32, 0.08, 0.4, 0.5, 0.2, 4), GREEN[i % 4])
    return d.done()


def primrose(seed, color):
    """Primel: ein Polster aus krausen Blättern mit einer Handvoll Blüten."""
    r, d = np.random.default_rng(seed), Dual()
    for i in range(7):
        ang = i * 0.9 + r.uniform(-0.2, 0.2)
        d.add(blade((0, 0, 0.02), ang, 0.6, 0.2, 0.7, 0.6, 0.35, 6), blade((0, 0, 0.02), ang, 0.82, 0.26, 0.5, 0.55, 0.3, 6), (0.09, 0.26, 0.05))
    for i in range(6):
        a, dist, h = i * 1.05 + r.uniform(-0.3, 0.3), r.uniform(0.1, 0.42), r.uniform(0.45, 0.72)
        foot = np.array([math.cos(a) * dist, math.sin(a) * dist, 0])
        sa, sb = stalk(h * 0.65, foot * 0.3, 0.02, 3, 4), stalk(h, foot * 0.5, 0.02, 3, 4)
        d.add((sa[0] + foot, sa[1]), (sb[0] + foot, sb[1]), GREEN[0])
        fr = frame(UP + np.array([math.cos(a), math.sin(a) - 0.5, 0]) * 0.35)
        for j in range(5):
            d.add(petal(sa[2] + foot, fr, j * 1.2566, 0.2, 0.2, 0.09, 0.05, 0.3, 0.01, 3, 3),
                  petal(sb[2] + foot, fr, j * 1.2566, 1.32, 0.1, 0.2, 0.15, 0.05, 0.03, 3, 3), color, greenish(color, 0.5))
        d.add(blob(sa[2] + foot, 0.02, seg=4), blob(sb[2] + foot + fr[:, 2] * 0.015, 0.045, seg=4), (1.0, 0.8, 0.12), (0.5, 0.5, 0.1))
    return d.done()


def muscari(seed, color=(0.14, 0.2, 0.82)):
    """Traubenhyazinthe: eine Ähre aus kleinen blauen Glöckchen."""
    r, d = np.random.default_rng(seed), Dual()
    height = r.uniform(1.4, 1.7)
    a = r.uniform(0, 6.28)
    lean = np.array([math.cos(a), math.sin(a), 0]) * 0.06 * height
    sa, sb = stalk(height * 0.75, lean, 0.04, 4, 4), stalk(height, lean, 0.04, 4, 4)
    d.add(sa, sb, GREEN[1])
    for i in range(24):
        u, t = i / 23, i * 2.4
        ring_a, ring_b = 0.045 * (1 - 0.7 * u) + 0.01, 0.11 * (1 - 0.75 * u) + 0.02
        za, zb = height * 0.75 * (0.6 + 0.4 * u), height * (0.52 + 0.5 * u)
        tint = np.asarray(color) * (1 - u * u) + np.array([0.55, 0.62, 0.95]) * u * u
        d.add(blob(lean * 0.8 + (math.cos(t) * ring_a, math.sin(t) * ring_a, za), 0.035 * (1 - 0.5 * u), seg=4),
              blob(lean * 0.8 + (math.cos(t) * ring_b, math.sin(t) * ring_b, zb), np.array([0.07, 0.07, 0.09]) * (1 - 0.45 * u), seg=4), tint, greenish(color, 0.6))
    for i in range(4):
        ang = i * 1.6 + r.uniform(-0.4, 0.4)
        d.add(blade((0, 0, 0), ang, 0.4, 0.045, 2.4, 0.9, 0.3, 5), blade((0, 0, 0), ang, 0.55, 0.05, 2.3, 1.1, 0.3, 5), GREEN[i % 4])
    return d.done()


def blossom(seed, color=(1.0, 0.88, 0.9)):
    """Apfelblüte: fünf runde Blätter, die Knospe ist kräftig rosa."""
    r, d = np.random.default_rng(seed), Dual()
    for i in range(5):
        t = i * 1.2566 + r.uniform(-0.1, 0.1)
        d.add(petal((0, 0, 0), np.eye(3), t, 0.15, 0.3, 0.13, 0.07, 0.5, 0.01, 4, 3),
              petal((0, 0, 0), np.eye(3), t, 1.18 + r.uniform(-0.12, 0.12), 0.25, 0.36, 0.21, 0.16, 0.03, 4, 3),
              rows(4, 3, np.asarray(color) * (1.0, 0.82, 0.86), color), (0.86, 0.26, 0.4))
    d.add(blob((0, 0, 0.02), 0.03, seg=4), blob((0, 0, 0.03), 0.06, seg=4), (0.98, 0.8, 0.22), (0.5, 0.35, 0.15))
    return d.done(1.0)


def puff(color):
    """Ein ganzer Zweig voller Blüten als Ballen, für die Bäume in der Ferne."""
    d = Dual()
    d.add(blob((0, 0, 0), 0.26, seg=6), blob((0, 0, 0), (1.0, 1.0, 0.82), seg=6), color, (0.8, 0.3, 0.42))
    return d.done(1.0)


class Beet:
    """Sammelt viele Pflanzen in einem Netz. Jede trägt mit, wann sie aufblüht und wie stark sie sich im Wind wiegt."""

    def __init__(self):
        self.a, self.d, self.ca, self.cb, self.q, self.t, self.w, self.n = [], [], [], [], [], [], [], 0

    def put(self, proto, pos, mats, start, sway=1.0, tint=None):
        a, b, ca, cb, q, top = proto
        pos = np.asarray(pos, float).reshape(-1, 3)
        count = len(pos)
        if not count:
            return
        wa = np.einsum("nij,vj->nvi", mats, a) + pos[:, None]
        wb = np.einsum("nij,vj->nvi", mats, b) + pos[:, None]
        tint = np.ones((count, 1, 3)) if tint is None else np.asarray(tint, float)[:, None, :]
        self.a.append(wa.reshape(-1, 3).astype(np.float32)), self.d.append((wb - wa).reshape(-1, 3).astype(np.float32))
        self.ca.append((ca[None] * tint).reshape(-1, 3).astype(np.float32)), self.cb.append((cb[None] * tint).reshape(-1, 3).astype(np.float32))
        self.q.append((q[None] + (self.n + np.arange(count) * len(a))[:, None, None]).reshape(-1, 4).astype(np.int32))
        # Spätestens hier beginnt jede Blüte, damit alles offen ist, bevor die Schleife anfängt
        self.t.append(np.repeat(np.minimum(np.asarray(start, np.float32), PLOP + 11.0), len(a)))
        self.w.append(np.tile((np.clip(b[:, 2] / top, 0, 1) ** 2 * sway).astype(np.float32), count))
        self.n += count * len(a)

    def build(self, name):
        me = fast_mesh(name, np.concatenate(self.a), np.concatenate(self.q), [BLOOM], np.clip(np.concatenate(self.cb), 0, 1))
        paint(me, "Knospe", np.clip(np.concatenate(self.ca), 0, 1))
        me.attributes.new("auf", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.concatenate(self.d).ravel())
        paint(me, "start", np.concatenate(self.t))
        paint(me, "hoch", np.concatenate(self.w))
        ob = place(me)
        ob.modifiers.new("Aufblühen", "NODES").node_group = BLOOM_NODES
        print(name, self.n, "Punkte")
        return ob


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

    frame_now = k.new("GeometryNodeInputSceneTime").outputs["Frame"]
    # Zeit in Schleifen: 0 am Ende des Films, 1 eine Schleife später
    loops = k.math("DIVIDE", k.math("SUBTRACT", frame_now, float(FILM)), float(LOOP))
    return group, k, k.new("NodeGroupInput").outputs[0], out.inputs[0], named, loops, frame_now


def bloom_nodes():
    """Schiebt jeden Punkt von der Knospe zur offenen Blüte, sobald sein Bild "start" erreicht ist, mit einem kleinen
    Überschwingen. Dazu wiegt sich alles leicht im Wind, in einer Bewegung, die sich nach jeder Schleife wiederholt."""
    group, k, geo, result, named, loops, frame_now = geometry_nodes("Aufblühen")
    t = k.math("MINIMUM", k.math("MAXIMUM", k.math("DIVIDE", k.math("SUBTRACT", frame_now, named("start")), OPEN_TIME), 0.0), 1.25)
    spring = k.math("SUBTRACT", 1.0, k.math("MULTIPLY", k.math("EXPONENT", k.math("MULTIPLY", t, -5.0)), k.math("COSINE", k.math("MULTIPLY", t, 8.0))))
    where = k.new("GeometryNodeInputPosition").outputs[0]

    def wave(count, direction, shift):
        return k.math("SINE", k.math("ADD", k.math("MULTIPLY", loops, 2 * math.pi * count), k.math("ADD", k.vec("DOT_PRODUCT", where, direction), shift)))

    sway = k.xyz(k.math("ADD", wave(1, (0.11, 0.17, 0.0), 0.5), k.math("MULTIPLY", wave(3, (0.9, 0.6, 0.0), 1.0), 0.3)), wave(2, (0.19, -0.1, 0.0), 2.0), 0.0)
    move = k.vec("ADD", k.vec("SCALE", named("auf", "FLOAT_VECTOR"), scale=spring), k.vec("SCALE", sway, scale=k.math("MULTIPLY", named("hoch"), 0.09)))
    moved = k.new("GeometryNodeSetPosition")
    k.put(moved.inputs["Geometry"], geo)
    k.put(moved.inputs["Offset"], move)
    store = k.new("GeometryNodeStoreNamedAttribute", data_type="FLOAT", domain="POINT")
    k.put(store.inputs["Geometry"], moved.outputs[0])
    store.inputs["Name"].default_value = "offen"
    k.put(store.inputs["Value"], k.math("MINIMUM", spring, 1.0))
    k.l.new(store.outputs[0], result)
    return group


BLOOM_NODES = bloom_nodes()

# ---------------------------------------------------------------- Ostereier
def egg_mesh(name, base, layers, height=0.62, width=0.54, rows_=56, cols=96):
    """Ei mit aufgemaltem Muster. layers: ("band", Mitte, Breite, Farbe), ("zack", Mitte, Ausschlag, Breite, Zacken, Farbe),
    ("tupfen", Mitte, Anzahl, Halbmesser, Farbe). Die Mitte läuft von 0 (stumpfes Ende) bis 1 (Spitze)."""
    t = np.linspace(0, np.pi, rows_)
    a = np.linspace(0, 2 * np.pi, cols, endpoint=False)
    z = -np.cos(t) * height / 2
    rad = width / 2 * np.sin(t) * (1 + 0.17 * np.cos(t))
    verts = np.stack([np.outer(rad, np.cos(a)), np.outer(rad, np.sin(a)), np.repeat(z[:, None], cols, 1)], -1)
    along = np.repeat(np.linspace(0, 1, rows_)[:, None], cols, 1)
    around = np.repeat(a[None, :], rows_, 0)
    color = np.broadcast_to(np.asarray(base, float), verts.shape).copy()
    for kind, *p in layers:
        if kind == "band":
            mask = np.abs(along - p[0]) < p[1] / 2
        elif kind == "zack":
            tri = 2 * np.abs((around * p[3] / (2 * np.pi)) % 1 - 0.5) * 2 - 1
            mask = np.abs(along - p[0] - p[1] * tri) < p[2] / 2
        else:
            i = int(round(p[0] * (rows_ - 1)))
            gap = (around - (np.round(around * p[1] / (2 * np.pi)) * 2 * np.pi / p[1]))
            mask = ((along - p[0]) * math.pi * height / 2) ** 2 + (rad[i] * gap) ** 2 < p[2] ** 2
        color[mask] = p[-1]
    return fast_mesh(name, verts, grid(rows_, cols, True), [SHELL], color.reshape(-1, 3))


WHITE, CREAM_P = (0.95, 0.93, 0.86), (0.98, 0.9, 0.7)
EGGS = [
    egg_mesh("Ei rot", (0.82, 0.07, 0.05), [("band", 0.3, 0.035, CREAM_P), ("band", 0.7, 0.035, CREAM_P), ("zack", 0.5, 0.07, 0.05, 9, CREAM_P), ("tupfen", 0.16, 7, 0.028, (1.0, 0.75, 0.1)),
                                            ("tupfen", 0.84, 6, 0.026, (1.0, 0.75, 0.1))]),
    egg_mesh("Ei blau", (0.1, 0.42, 0.8), [("band", 0.5, 0.2, WHITE), ("zack", 0.5, 0.045, 0.035, 12, (0.1, 0.42, 0.8)), ("band", 0.22, 0.03, (1.0, 0.78, 0.12)), ("band", 0.78, 0.03, (1.0, 0.78, 0.12))]),
    egg_mesh("Ei gelb", (1.0, 0.76, 0.08), [("zack", 0.36, 0.05, 0.045, 8, (0.95, 0.3, 0.04)), ("zack", 0.64, 0.05, 0.045, 8, (0.95, 0.3, 0.04)), ("tupfen", 0.5, 8, 0.03, (0.2, 0.55, 0.25))]),
    egg_mesh("Ei flieder", (0.55, 0.36, 0.8), [("tupfen", 0.3, 6, 0.05, WHITE), ("tupfen", 0.3, 6, 0.02, (1.0, 0.75, 0.1)), ("tupfen", 0.66, 6, 0.045, WHITE), ("tupfen", 0.66, 6, 0.018, (1.0, 0.75, 0.1)),
                                               ("band", 0.48, 0.022, (0.95, 0.5, 0.65))]),
    egg_mesh("Ei grün", (0.2, 0.62, 0.38), [("band", 0.5, 0.12, (0.97, 0.62, 0.7)), ("band", 0.36, 0.025, WHITE), ("band", 0.64, 0.025, WHITE), ("tupfen", 0.5, 10, 0.022, (0.2, 0.62, 0.38))]),
    egg_mesh("Ei rosa", (0.96, 0.45, 0.6), [("zack", 0.5, 0.11, 0.035, 6, (0.5, 0.2, 0.6)), ("band", 0.14, 0.03, (0.5, 0.2, 0.6)), ("band", 0.86, 0.03, (0.5, 0.2, 0.6)), ("tupfen", 0.5, 6, 0.028, WHITE)]),
    egg_mesh("Ei orange", (0.97, 0.45, 0.06), [("band", 0.42, 0.03, (0.1, 0.42, 0.8)), ("band", 0.58, 0.03, (0.1, 0.42, 0.8)), ("tupfen", 0.5, 9, 0.022, WHITE), ("tupfen", 0.25, 5, 0.04, CREAM_P)]),
    egg_mesh("Ei himmel", (0.45, 0.75, 0.92), [("zack", 0.5, 0.05, 0.04, 10, WHITE), ("tupfen", 0.26, 7, 0.03, (0.96, 0.45, 0.6)), ("tupfen", 0.74, 7, 0.03, (0.96, 0.45, 0.6))]),
]


def lay(kind, x, y, z, lean=1.3, turn=0.0, parent=None, scale=1.0):
    """Legt ein Ei hin: lean kippt es aus der Senkrechten, turn dreht es um die Hochachse."""
    return place(EGGS[kind], (x, y, z), (lean, 0, turn), scale, parent)


# ---------------------------------------------------------------- Figuren aus Filz (vor allem anderen bauen: felt() rechnet die ganze Szene durch)
FUR, CREAM, PINK, DARK = (0.47, 0.27, 0.12), (0.9, 0.8, 0.66), (0.92, 0.5, 0.5), (0.035, 0.022, 0.028)
YELLOW, YOLK, ORANGE = (0.95, 0.66, 0.08), (0.9, 0.5, 0.04), (0.9, 0.3, 0.03)
KERCHIEF = plain("Halstuch", (0.1, 0.36, 0.62), 0.9, sheen=0.5)
BRUSH = [dry("Pinselstiel", (0.5, 0.3, 0.1), (0.7, 0.48, 0.2), 6), plain("Zwinge", (0.6, 0.6, 0.62), 0.3, 0.9), plain("Pinselhaar", (0.1, 0.42, 0.8), 0.6)]


def filz(name, blobs, voxel, loc=(0, 0, 0), parent=None):
    ob = felt(name, blobs, voxel, loc)
    ob.data.materials.clear()
    ob.data.materials.append(FILZ)
    ob.parent = parent
    return ob


def hare(x, y, turn):
    """Der Osterhase sitzt und malt, mit Blick nach -y (turn dreht ihn). Liefert die Teile, die sich bewegen."""
    root = place(None, (x, y, float(ground(x, y)) - 0.05), (0, 0, turn))
    filz("Osterhase", [
        ((0, 0.1, 1.2), (1.0, 0.95, 1.2), FUR), ((0, -0.5, 1.12), (0.7, 0.52, 0.92), CREAM), ((0, 0.0, 2.12), (0.62, 0.58, 0.5), FUR),
        ((-0.8, -0.15, 0.55), (0.55, 0.8, 0.55), FUR), ((0.8, -0.15, 0.55), (0.55, 0.8, 0.55), FUR),
        ((-0.74, -0.98, 0.2), (0.3, 0.5, 0.2), CREAM), ((0.74, -0.98, 0.2), (0.3, 0.5, 0.2), CREAM), ((0, 1.02, 0.55), (0.38, 0.33, 0.36), CREAM),
    ], 0.06, parent=root)
    head = filz("Osterhase Kopf", [
        ((0, 0, 0.55), (0.8, 0.74, 0.7), FUR), ((0, -0.3, 0.22), (0.5, 0.42, 0.3), CREAM),
        ((-0.3, -0.52, 0.33), (0.36, 0.3, 0.3), CREAM), ((0.3, -0.52, 0.33), (0.36, 0.3, 0.3), CREAM),
        ((0, -0.72, 0.5), (0.11, 0.08, 0.085), PINK), ((-0.37, -0.61, 0.77), (0.11, 0.08, 0.14), DARK), ((0.37, -0.61, 0.77), (0.11, 0.08, 0.14), DARK),
    ], 0.035, (0, -0.1, 2.42), root)
    ear = filz("Osterhase Ohr", [((0, 0, 0.95), (0.21, 0.12, 0.98), FUR), ((0, -0.075, 0.95), (0.115, 0.06, 0.74), PINK)], 0.03)
    ears = [ear, place(ear.data)]
    for e, sx in zip(ears, (-1, 1)):
        e.parent, e.location = head, (sx * 0.33, 0.12, 1.02)
    arm = filz("Osterhase Arm", [((0, 0, -0.3), (0.2, 0.2, 0.4), FUR), ((0, -0.08, -0.72), (0.19, 0.19, 0.35), FUR), ((0, -0.14, -1.02), (0.17, 0.17, 0.16), CREAM)], 0.035)
    arms = [arm, place(arm.data)]
    for a, sx in zip(arms, (-1, 1)):
        a.parent, a.location = root, (sx * 0.88, -0.25, 2.08)
    cloth = Mesh()
    ring = [(math.cos(t) * 0.6, math.sin(t) * 0.56 - 0.02, 2.36 + 0.07 * math.cos(t * 2)) for t in np.linspace(0, 2 * math.pi, 25)]
    tube(cloth, ring, [0.13] * 25, 10)
    cloth.add([(-0.26, -0.56, 2.4), (0.26, -0.56, 2.4), (0.0, -0.74, 1.78), (0.0, -0.5, 1.95)], [[0, 1, 2], [0, 2, 3], [3, 2, 1]])
    place(cloth.build("Halstuch", [KERCHIEF], (0,)), parent=root)
    brush = Mesh()  # liegt in der Pfote und verlängert den Arm
    hand, along = np.array([0, -0.14, -1.05]), np.array([0, -0.15, -0.99])
    tube(brush, [hand - along * 0.2, hand + along * 0.72], [0.04, 0.035], 6, 0)
    tube(brush, [hand + along * 0.72, hand + along * 0.86], [0.045, 0.05], 6, 1)
    ball(brush, hand + along * 0.98, (0.06, 0.06, 0.14), 2, 8)
    place(brush.build("Pinsel", BRUSH, (2,)), parent=arms[0])
    return dict(root=root, head=head, ears=ears, arms=arms, turn=turn)


def chick_parts():
    """Rumpf, Kopf und Flügel eines Kükens. Alle Küken teilen sich diese Netze."""
    body = filz("Küken", [((0, 0, 0.44), (0.4, 0.45, 0.38), YELLOW), ((0, 0.4, 0.55), (0.13, 0.17, 0.13), YOLK),
                          ((-0.15, -0.08, 0.045), (0.1, 0.17, 0.045), ORANGE), ((0.15, -0.08, 0.045), (0.1, 0.17, 0.045), ORANGE)], 0.03)
    head = filz("Küken Kopf", [((0, 0, 0), (0.29, 0.29, 0.27), YELLOW), ((0, -0.3, -0.03), (0.075, 0.13, 0.06), ORANGE),
                               ((-0.135, -0.235, 0.07), (0.042, 0.035, 0.052), DARK), ((0.135, -0.235, 0.07), (0.042, 0.035, 0.052), DARK),
                               ((0, 0.03, 0.27), (0.05, 0.05, 0.1), YOLK), ((0.05, 0.06, 0.25), (0.04, 0.04, 0.08), YOLK)], 0.016)
    wing = filz("Küken Flügel", [((0, 0.02, -0.16), (0.07, 0.25, 0.18), YOLK)], 0.02)
    for ob in (body, head, wing):
        ob.hide_render = True
        ob.location = (0, 0, -40)
    return body.data, head.data, wing.data


def chick(parts, size=1.0):
    root = place(None, (0, 0, 0), scale=size)
    place(parts[0], parent=root)
    head = place(parts[1], (0, -0.13, 0.9), parent=root)
    wings = [place(parts[2], (sx * 0.39, 0.0, 0.6), parent=root) for sx in (-1, 1)]
    return dict(root=root, head=head, wings=wings)


HARE_AT, HARE_TURN = np.array([-3.3, 2.3]), 0.35
STUMP = np.array([-2.5, 0.15])  # Hocker, auf dem der Hase das nächste Ei bemalt
bunny = hare(*HARE_AT, HARE_TURN)
CHICK = chick_parts()
runners = [chick(CHICK, s) for s in (1.0, 0.92, 1.06)]  # die drei, die dem Ei nachlaufen
nestling = chick(CHICK, 0.95)  # das vierte wartet am Nest

# ---------------------------------------------------------------- Gelände
def ground_material():
    """Wiese, gemähter Weg, Erde am Maulwurfshügel, in der Ferne ein Rapsfeld."""
    mat, k, bsdf = surface("Rasen")
    coord = k.new("ShaderNodeTexCoord").outputs["Object"]
    fine, coarse = k.noise(2.2, 4, coord), k.noise(0.13, 3, coord)
    lawn = k.ramp(fine, [(0.25, (0.015, 0.05, 0.01)), (0.8, (0.045, 0.11, 0.02))])
    lawn = k.mix(k.remap(coarse, 0.38, 0.7), lawn, (0.055, 0.11, 0.016))
    mown = k.ramp(fine, [(0.25, (0.03, 0.085, 0.016)), (0.8, (0.07, 0.15, 0.028))])
    land = k.mix(k.attr("weg"), lawn, mown)
    land = k.mix(k.attr("raps"), land, (0.8, 0.62, 0.03))
    soil = k.ramp(k.noise(7, 4, coord), [(0.3, (0.06, 0.035, 0.02)), (0.75, (0.17, 0.105, 0.06))])
    land = k.mix(k.attr("erde"), land, soil)
    k.put(bsdf.inputs["Base Color"], land)
    bsdf.inputs["Roughness"].default_value = 0.92
    k.put(bsdf.inputs["Normal"], k.bump(fine, 0.4, 0.06))
    return mat


def glade(x, y):
    """1 auf dem Platz um Nest, Hase und Küken, 0 außerhalb. Dort ist das Gras kurz, damit man die Küken sieht."""
    return smooth(1.15, 0.85, np.hypot((np.asarray(x, float) - GROUP_X) / 5.6, (np.asarray(y, float) + 0.2) / 3.4))


def on_way(x, y):
    """1 auf dem gemähten Weg und auf dem Platz am Nest, 0 daneben."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    return np.maximum(smooth(2.1, 1.55, np.abs(x - way_x(y))) * smooth(-72, -68, y) * smooth(3.0, 1.0, y), glade(x, y))


def mole_soil(x, y):
    return smooth(1.75, 1.05, np.hypot(np.asarray(x, float) - MOLE[0], np.asarray(y, float) - MOLE[1]))


gx = np.concatenate([np.linspace(-460, -63, 34), np.linspace(-60, 60, 241), np.linspace(63, 460, 34)])
gy = np.concatenate([np.linspace(-170, -88, 12), np.linspace(-85, 24, 273), np.linspace(25.5, 90, 44), np.linspace(96, 680, 56)])
X, Y = np.meshgrid(gx, gy)
terrain = fast_mesh("Boden", np.stack([X, Y, ground(X, Y)], -1), grid(*X.shape), [ground_material()])
paint(terrain, "weg", on_way(X, Y).ravel())
paint(terrain, "erde", mole_soil(X, Y).ravel())
paint(terrain, "raps", (smooth(250, 275, Y) * smooth(400, 360, Y) * smooth(-0.2, 0.2, np.sin(X * 0.011 + 1.3) + 0.5 * np.sin(Y * 0.02))).ravel())
place(terrain)

# Was am Ende zu sehen sein soll, steht um das Nest: links die Farbtöpfe, der Hocker mit dem halb bemalten Ei, dahinter der Hase,
# rechts die drei Küken. Diese Plätze und der Blick der Kamera darauf bleiben frei von hohen Pflanzen.
NEST_R = 1.75
BUSH_SPOTS = [(-19, 9, 5.0), (-26, -9, 5.5), (21, 21, 6.0), (25, -4, 5.0), (-21, -38, 5.5), (19, -46, 5.5), (-23, -66, 6.0), (22, -72, 6.0), (33, 30, 7.0), (-36, 27, 7.0)]
SPOTS = np.array([(2.35, -0.55), (3.2, 0.45), (2.75, -1.75)])  # hier kommen die drei Küken an
NESTLING_AT = np.array([0.35, 1.72])
POTS = [(-4.3, 0.1), (-3.75, -0.8), (-4.7, -0.9)]
TRUNK = np.array([-7.6, 7.4])
log_mid = np.array(at_s((LOG_S[0] + LOG_S[1]) / 2))
LOG_DIR = heading((LOG_S[0] + LOG_S[1]) / 2)
LOG_LEN = LOG_S[1] - LOG_S[0]


def in_log(x, y, margin=0.0):
    """Liegt die Stelle unter dem hohlen Stamm?"""
    dx, dy = np.asarray(x, float) - log_mid[0], np.asarray(y, float) - log_mid[1]
    lengthwise, across = dx * math.cos(LOG_DIR) + dy * math.sin(LOG_DIR), -dx * math.sin(LOG_DIR) + dy * math.cos(LOG_DIR)
    return (np.abs(lengthwise) < LOG_LEN / 2 + margin) & (np.abs(across) < LOG_R + margin)


# Sichtlinien von der Kamera zum Ei, alle drei Bilder: Dazwischen darf nichts Hohes stehen.
_SIGHT = np.array([(*CAM_POS[f][:2], *EGG[f][0][:2]) for f in range(0, PLOP, 3)])


def blocks_sight(x, y, reach):
    a, b = _SIGHT[:, :2], _SIGHT[:, 2:]
    ab = b - a
    t = np.clip(((x - a[:, 0]) * ab[:, 0] + (y - a[:, 1]) * ab[:, 1]) / (ab ** 2).sum(1), 0, 1)
    return bool(np.any(np.hypot(a[:, 0] + ab[:, 0] * t - x, a[:, 1] + ab[:, 1] * t - y) < reach))


def clear(x, y, height, radius):
    """Darf hier eine Pflanze dieser Höhe stehen? Weg, Flugbahn, Requisiten und der Blick aufs Nest bleiben frei."""
    low = height < 1.5
    off = abs(x - float(way_x(y)))
    if -72 < y < 2.5 and off < (1.8 if low else 3.0) + radius * 0.3:
        return False
    if math.hypot(x, y) < NEST_R + 0.5 + radius * 0.5 or math.hypot(x - BASKET[0], y - BASKET[1]) < 2.3 + radius * 0.5:
        return False
    if in_log(x, y, 0.35 + radius * 0.4) or math.hypot(x - MOLE[0], y - MOLE[1]) < 1.7:
        return False
    if math.hypot(x - HARE_AT[0], y - HARE_AT[1]) < 1.9 or math.hypot(x - STUMP[0], y - STUMP[1]) < 1.0 or math.hypot(x - TRUNK[0], y - TRUNK[1]) < 2.4:
        return False
    if float(glade(x, y)) > 0.3 and math.hypot(x, y - 3.2) > 1.6:
        return False
    if not low and x > 4.2 and -9 < y < 13:  # rechts vom Nest steht im Querformat der Gruß: dort bleibt die Wiese niedrig und ruhig
        return False
    if any(math.hypot(x - a, y - b) < size * 0.8 for a, b, size in BUSH_SPOTS):
        return False
    # Blick von der Schlusskamera auf die Gruppe: ein Keil, der sich zum Nest hin öffnet. Darin wächst nur Rasen,
    # am Rand Niedriges. Direkt vor der Kamera steht gar nichts, sonst füllt eine einzelne Blüte das halbe Bild.
    u = (y - END.y) / -END.y
    side = abs(x - (END.x + (GROUP_X - END.x) * u))
    wedge = 1.0 + 5.8 * max(u, 0)
    if -0.1 < u < 1.1 and side < wedge * (0.72 if low else 1.0):
        return False
    ahead = math.hypot(x - END.x, y - END.y)
    if y > END.y - 2 and ahead < (4.0 if low else 9.5):
        return False
    if not low:
        near = np.hypot(CAM_POS[:, 0] - x, CAM_POS[:, 1] - y) < radius + 2.3
        if np.any(near & (CAM_POS[:, 2] < float(ground(x, y)) + height + 1.2)) or blocks_sight(x, y, radius + 0.9):
            return False
    return True


# ---------------------------------------------------------------- Gras
def grass(count, x_range, y_range, height, width, keep):
    x, y = rng.uniform(*x_range, count), rng.uniform(*y_range, count)
    ok = keep(x, y) & (np.hypot(x, y) > NEST_R - 0.15) & (mole_soil(x, y) < 0.5) & ~in_log(x, y, -0.25) & (np.hypot(x - BASKET[0], y - BASKET[1]) > 1.5)
    x, y = x[ok], y[ok]
    n = len(x)
    mown = on_way(x, y)
    h = height * rng.uniform(0.45, 1.3, n) * (1 - 0.76 * mown)
    w = width * rng.uniform(0.7, 1.3, n)
    a, twist, bend = rng.uniform(0, 2 * math.pi, n), rng.uniform(0, 2 * math.pi, n), rng.uniform(0.1, 0.6, n)
    s = np.array([0, 0.35, 0.7, 1.0])
    lean = np.stack([np.cos(a), np.sin(a), np.zeros(n)], -1)
    side = np.stack([np.cos(twist), np.sin(twist), np.zeros(n)], -1)
    base = np.stack([x, y, ground(x, y) - 0.02], -1)
    mid = base[:, None] + lean[:, None] * ((bend * h)[:, None] * s[None] ** 2)[..., None] + UP * (h[:, None] * s[None])[..., None]
    half = (w[:, None] * (1 - 0.93 * s[None] ** 1.5))[..., None] * side[:, None]
    verts = np.stack([mid - half, mid + half], 2)
    idx = np.arange(n * 8).reshape(n, 4, 2)
    faces = np.stack([idx[:, :-1, 0], idx[:, :-1, 1], idx[:, 1:, 1], idx[:, 1:, 0]], -1).reshape(-1, 4)
    tone = rng.uniform(0, 1, n)[:, None, None, None]
    root, tip = np.array([0.02, 0.075, 0.012]), np.array([0.13, 0.33, 0.045]) * (1 - tone) + np.array([0.3, 0.42, 0.06]) * tone
    cols = root + (tip - root) * (s ** 0.8)[None, :, None, None] * np.ones((1, 1, 2, 1))
    return fast_mesh("Gras", verts, faces, [PLANT], cols.reshape(-1, 3))


def near_way(x, y):
    return np.abs(x - way_x(np.clip(y, -80, 6))) < 13


def far_field(x, y):
    d = np.hypot(x, y + 30)
    return ~near_way(x, y) & (rng.uniform(0, 1, len(x)) < smooth(95, 40, d))


place(grass(60000 if DRAFT else 330000, (-20, 20), (-80, 16), 1.15, 0.04, near_way))
place(grass(160000 if DRAFT else 520000, (-9, 9), (-74, 5), 1.3, 0.032, lambda x, y: on_way(x, y) > 0.3))
place(grass(30000 if DRAFT else 200000, (-95, 95), (-110, 62), 1.6, 0.085, far_field))

# ---------------------------------------------------------------- Blumen am Weg und in der Wiese
RED, SUN, ROSE, FLAME = (0.82, 0.06, 0.04), (1.0, 0.76, 0.07), (0.97, 0.42, 0.56), (0.97, 0.36, 0.04)
PLUM, SNOW_W, LILAC = (0.42, 0.13, 0.5), (0.96, 0.94, 0.88), (0.5, 0.28, 0.82)
# Netz, Höhe, Platzbedarf, Gewicht im Beet am Weg, Gewicht in der Wiese, wie stark es sich wiegt
KINDS = []
for i, (color, h) in enumerate(((RED, 3.9), (SUN, 3.6), (ROSE, 4.1), (FLAME, 3.7), (PLUM, 4.2), (SNOW_W, 3.8))):
    KINDS.append((tulip(10 + i, color, h), h + 0.9, 0.55, 5, 0.5, 1.0))
    KINDS.append((tulip(20 + i, color, h * 0.88), h * 0.88 + 0.9, 0.55, 4, 0.4, 1.0))
for i, (petals, cup) in enumerate((((1.0, 0.8, 0.08), (1.0, 0.5, 0.04)), ((0.98, 0.95, 0.8), (1.0, 0.72, 0.1)), ((1.0, 0.86, 0.2), (1.0, 0.8, 0.12)))):
    KINDS.append((daffodil(30 + i, petals, cup, 3.3), 3.9, 0.55, 6, 1.2, 0.9))
    KINDS.append((daffodil(40 + i, petals, cup, 2.9), 3.5, 0.55, 5, 1.0, 0.9))
for i, color in enumerate((LILAC, SNOW_W, (1.0, 0.72, 0.05), (0.62, 0.42, 0.9))):
    KINDS.append((crocus(50 + i, color), 1.3, 0.3, 7, 3.0, 0.4))
for i in range(3):
    KINDS.append((daisy(60 + i, 0.85 + 0.15 * i), 1.1, 0.22, 6, 14.0, 0.5))
for i, color in enumerate(((1.0, 0.85, 0.2), (0.88, 0.1, 0.4), (0.42, 0.22, 0.75), (0.9, 0.12, 0.08), (0.97, 0.95, 0.9))):
    KINDS.append((primrose(70 + i, color), 0.9, 0.55, 4, 1.2, 0.2))
for i in range(2):
    KINDS.append((muscari(80 + i), 1.8, 0.28, 6, 1.5, 0.6))
TALL_KIND = np.array([k[1] >= 1.5 for k in KINDS])
bed_w, meadow_w = np.array([k[3] for k in KINDS], float), np.array([k[4] for k in KINDS], float)
placed = [[] for _ in KINDS]
cells = {}
for _ in range(16000 if DRAFT else 90000):
    y = rng.uniform(-82, 30)
    off = rng.exponential(9.0) + 1.7
    x = float(way_x(min(max(y, -80), 6))) + off * rng.choice([-1, 1])
    if abs(x) > 70:
        continue
    bed = off < 7.5 + 2.0 * math.sin(y * 0.3 + x * 0.2)
    # Gleiche Sorten stehen in Gruppen: Jede Zelle der Wiese hat ihre Lieblingssorte
    cell = (int(x // 4.5), int(y // 4.5))
    weights = (bed_w if bed else meadow_w).copy()
    weights[(cell[0] * 7 + cell[1] * 13) % len(KINDS)] *= 14 if bed else 5
    if off > 30:
        weights[TALL_KIND] *= 0.25
    kind = int(rng.choice(len(KINDS), p=weights / weights.sum()))
    proto, height, radius, *_ = KINDS[kind]
    size = rng.uniform(0.85, 1.2)
    if not clear(x, y, height * size, radius * size):
        continue
    gap = radius * size * (0.85 if bed else 1.3)
    c = (int(x // 2), int(y // 2))
    if any(math.hypot(x - a, y - b) < gap + g for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b, g in cells.get((c[0] + i, c[1] + j), [])):
        continue
    cells.setdefault(c, []).append((x, y, gap * 0.5))
    placed[kind].append((x, y, size))
beet = Beet()
for kind, spots in enumerate(placed):
    if not spots:
        continue
    p = np.array(spots)
    pos = np.stack([p[:, 0], p[:, 1], ground(p[:, 0], p[:, 1]) - 0.03], -1)
    beet.put(KINDS[kind][0], pos, turns(rng.uniform(0, 6.28, len(p)), p[:, 2], rng.uniform(0.92, 1.12, len(p))), wake(p[:, 0], p[:, 1]) + rng.uniform(-2, 3, len(p)),
             KINDS[kind][5], rng.uniform(0.9, 1.08, (len(p), 3)))
print("Blumen:", sum(len(s) for s in placed))
beet.build("Blumen")

# ---------------------------------------------------------------- Bäume
def leaf_quads(points, normals, size, r):
    """Blätter als kleine Rauten: Mittelpunkt, Flächennormale, Länge."""
    count = len(points)
    across = np.cross(normals, r.normal(0, 1, (count, 3)))
    across /= np.linalg.norm(across, axis=1)[:, None]
    along = np.cross(normals, across)
    s = (np.asarray(size, float) * np.ones(count))[:, None, None]
    shape = np.array([(-0.5, 0), (0, -0.28), (0.5, 0), (0, 0.28)])
    verts = points[:, None] + along[:, None] * s * shape[None, :, :1] + across[:, None] * s * shape[None, :, 1:]
    return verts.reshape(-1, 3), np.arange(count * 4).reshape(-1, 4)


def branchy(out, start, direction, length, radius, depth, r, tips, droop=0.0, mat=1):
    """Ast, der sich verzweigt. Die Enden landen in tips."""
    pts, d = [np.array(start, float)], np.asarray(direction, float)
    for _ in range(4):
        d = d + r.normal(0, 0.17, 3) + UP * (0.05 - droop)
        d = d / np.linalg.norm(d)
        pts.append(pts[-1] + d * length / 4)
    tube(out, pts, np.linspace(radius, radius * 0.5, 5), 6 if depth else 4, mat, steps=2)
    tips.extend(pts[2:])
    if depth == 0:
        return
    for k in range(3 if depth > 1 else 2):
        begin = pts[-1] if k == 0 else pts[int(r.integers(1, 5))]
        nd = d * 0.6 + r.normal(0, 0.55, 3) + UP * 0.12
        branchy(out, begin, nd / np.linalg.norm(nd), length * r.uniform(0.6, 0.8), radius * (0.62 if k == 0 else 0.46), depth - 1, r, tips, droop, mat)


# Der alte Apfelbaum über dem Nest. Seine Äste sind von Hand gesetzt, damit Blüten über der Gruppe hängen:
# im Querformat am oberen Bildrand, im Hochformat füllen sie den Himmel hinter dem Gruß.
TRUNK_TOP = np.array([-6.3, 6.6, 7.6])
BOUGHS = [
    [TRUNK_TOP, (-3.6, 5.4, 10.0), (0.6, 4.2, 11.3), (5.2, 3.3, 11.6), (9.8, 2.4, 10.9), (13.5, 1.6, 9.9)],  # weit nach rechts über das Nest
    [TRUNK_TOP, (-7.6, 7.4, 11.5), (-9.4, 8.2, 15.5), (-10.2, 8.6, 19.5)],  # hoch nach links
    [TRUNK_TOP, (-4.2, 8.2, 12.0), (-0.5, 9.6, 15.8), (3.6, 10.5, 18.6), (7.5, 11.0, 20.2)],  # nach hinten rechts in die Höhe
    [TRUNK_TOP, (-8.4, 3.6, 10.4), (-10.6, 0.2, 12.4), (-12.4, -3.4, 13.2)],  # nach vorn links
    [TRUNK_TOP, (-6.0, 6.4, 12.5), (-4.6, 6.0, 17.0), (-2.4, 5.6, 20.5)],  # Wipfel
]
tree, tr, tips = Mesh(), np.random.default_rng(5), []
tube(tree, [(TRUNK[0], TRUNK[1], -0.6), (-7.5, 7.3, 2.2), (-7.0, 7.0, 5.2), tuple(TRUNK_TOP)], [1.55, 1.25, 1.05, 0.95], 16, 0, ridges=0.2, flare=0.9, seed=5, steps=7)
for i, bough in enumerate(BOUGHS):
    pts = np.array(bough, float)
    radii = np.linspace(0.8 if i == 0 else 0.62, 0.12, len(pts))
    tube(tree, pts, radii, 10, 0, ridges=0.14, seed=i, steps=6)
    fine = np.array([spline([(k, tuple(p)) for k, p in enumerate(pts)], t) for t in np.linspace(0.6, len(pts) - 1, (len(pts) - 1) * (3 if DRAFT else 5))])
    for j, p in enumerate(fine):
        along = fine[min(j + 1, len(fine) - 1)] - fine[max(j - 1, 0)]
        d = np.cross(along, UP) * tr.choice([-1, 1]) + tr.normal(0, 0.5, 3) * np.linalg.norm(along) + UP * tr.uniform(-0.5, 0.5) * np.linalg.norm(along)
        reach = tr.uniform(2.0, 3.6) * (1.1 if i else 1.0)
        branchy(tree, p, d / np.linalg.norm(d), reach, 0.14, 1, tr, tips, droop=0.09 if i == 0 else 0.03)
place(tree.build("Apfelbaum", [BARK_OLD, TWIG], (0, 1)))
tips = np.array(tips)
print("Zweigenden am Apfelbaum:", len(tips))


def blossoms_at(beet_, tips_, per_tip, r, size=(0.9, 1.35), spread=0.42, start=None, kinds=None):
    """Hängt Blüten an Zweigenden. Sie schauen nach außen und oben und gehen kurz nacheinander auf."""
    at = np.repeat(tips_, per_tip, 0) + r.normal(0, spread, (len(tips_) * per_tip, 3))
    out = r.normal(0, 1, at.shape) + UP * 0.5
    mats = frames(out, r) * r.uniform(*size, len(at))[:, None, None]
    when = (np.minimum(wake(at[:, 0], at[:, 1]) + 0.35 * at[:, 2], PLOP + 13.0) if start is None else np.repeat(start, per_tip)) + r.uniform(-2, 2, len(at))
    kinds = kinds or APPLE_BLOSSOMS
    pick = r.integers(0, len(kinds), len(at))
    for k, proto in enumerate(kinds):
        beet_.put(proto, at[pick == k], mats[pick == k], when[pick == k], 0.35)
    return at


APPLE_BLOSSOMS = [blossom(1), blossom(2, (1.0, 0.8, 0.86)), blossom(3, (0.99, 0.93, 0.93))]
crown = Beet()
blossom_at = blossoms_at(crown, tips, 3 if DRAFT else 5, tr)
crown_ob = crown.build("Apfelblüten")
leaves, lr = np.repeat(tips, 2, 0) + tr.normal(0, 0.4, (len(tips) * 2, 3)), np.random.default_rng(9)
ln = lr.normal(0, 1, leaves.shape) + UP * 0.6
lv, lq = leaf_quads(leaves, ln / np.linalg.norm(ln, axis=1)[:, None], lr.uniform(0.32, 0.5, len(leaves)), lr)
leaf_cols = np.repeat(np.array([0.2, 0.42, 0.06]) * lr.uniform(0.75, 1.2, (len(leaves), 1)) * (1, 1, 1), 4, 0)
place(fast_mesh("Apfellaub", lv, lq, [PLANT], leaf_cols))

# Obstbäume in der Ferne: Stamm und Äste als Netz, ihre Blüten als Ballen, die mit aufgehen.
def far_tree(seed, height=46.0):
    r, out, ends = np.random.default_rng(seed), Mesh(), []
    top = np.array([r.normal(0, 0.6), r.normal(0, 0.6), height * 0.34])
    tube(out, [(0, 0, -2), tuple(top * (0.4, 0.4, 0.5)), tuple(top)], [height * 0.045, height * 0.036, height * 0.03], 10, 0, ridges=0.15, flare=0.6, seed=seed, steps=5)
    for k in range(5):
        a = 2 * math.pi * (k + r.uniform(-0.25, 0.25)) / 5 + seed
        d = np.array([math.cos(a) * 0.75, math.sin(a) * 0.75, 1.0]) if k else UP + r.normal(0, 0.1, 3)
        branchy(out, top, d / np.linalg.norm(d), height * 0.4, height * 0.02, 2, r, ends, mat=0)
    return out.build(f"Obstbaum {seed}", [BARK_OLD], (0,)), np.array(ends)


orchard = [far_tree(s) for s in (1, 2, 3)]
PUFFS = [puff((1.0, 0.93, 0.94)), puff((1.0, 0.8, 0.86)), puff((0.99, 0.66, 0.76))]
far_bloom, fr_ = Beet(), np.random.default_rng(31)
far_leaf_v, far_leaf_q, far_leaf_c = [], [], []
TREES = [(-62, 64, 1.0), (-18, 82, 1.0), (40, 74, 0.95), (84, 58, 1.1), (-104, 96, 1.2), (-44, 122, 1.15), (14, 132, 1.2), (70, 124, 1.2), (126, 108, 1.25), (-150, 70, 1.2),
         (168, 62, 1.2), (-84, 170, 1.35), (-10, 186, 1.35), (64, 190, 1.35), (130, 180, 1.4), (-170, 160, 1.4), (200, 150, 1.4), (-62, -8, 0.9), (66, -22, 0.95), (-58, -58, 0.9),
         (60, -66, 0.9), (-76, 30, 1.0), (88, 14, 1.0)]
for i, (x, y, s) in enumerate(TREES):
    me, ends = orchard[i % 3]
    turn = fr_.uniform(0, 6.28)
    z = float(ground(x, y))
    place(me, (x, y, z - 0.5), (0, 0, turn), s)
    world_ends = (ends * s) @ rot("Z", turn).T + (x, y, z - 0.5)
    world_ends = world_ends[fr_.random(len(world_ends)) < (0.5 if DRAFT else 0.85)]
    when = np.minimum(float(wake(x, y)) + 0.05 * (world_ends[:, 2] - z), PLOP + 13.0) + fr_.uniform(-3, 3, len(world_ends))
    at = np.repeat(world_ends, 3, 0) + fr_.normal(0, 1.7 * s, (len(world_ends) * 3, 3))
    far_bloom.put(PUFFS[i % 3], at, turns(fr_.uniform(0, 6.28, len(at)), fr_.uniform(1.0, 1.7, len(at)) * s), np.repeat(when, 3) + fr_.uniform(-2, 2, len(at)), 0.6,
                  fr_.uniform(0.93, 1.05, (len(at), 3)))
    green = np.repeat(world_ends, 22, 0) + fr_.normal(0, 2.3 * s, (len(world_ends) * 22, 3))
    normals = fr_.normal(0, 1, green.shape) + UP * 0.7
    v, quads = leaf_quads(green, normals / np.linalg.norm(normals, axis=1)[:, None], fr_.uniform(1.5, 2.4, len(green)) * s, fr_)
    far_leaf_q.append(quads + sum(len(a) for a in far_leaf_v)), far_leaf_v.append(v)
    far_leaf_c.append(np.repeat(np.array([0.2, 0.4, 0.07]) * fr_.uniform(0.7, 1.25, (len(green), 1)), 4, 0))
far_bloom.build("Blüten der Obstbäume")
place(fast_mesh("Laub der Obstbäume", np.concatenate(far_leaf_v), np.concatenate(far_leaf_q), [PLANT], np.concatenate(far_leaf_c)))

# ---------------------------------------------------------------- Zaun und Sträucher am Ende des Gartens
fence = Mesh()
CUBE = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]


def box(out, x, y, z, mat=0):
    out.add([(a, b, c) for a in x for b in y for c in z], CUBE, mat)


FENCE_Y = 38.0
for x in np.arange(-108, 109, 12.0):
    g = float(ground(x, FENCE_Y))
    box(fence, (x - 0.45, x + 0.45), (FENCE_Y - 0.45, FENCE_Y + 0.45), (g - 1, g + 6.6))
for x in np.arange(-107.4, 108, 1.5):
    g = float(ground(x, FENCE_Y))
    box(fence, (x - 0.42, x + 0.42), (FENCE_Y - 0.58, FENCE_Y - 0.45), (g + 0.6, g + 5.6 + 0.5 * math.sin(x * 0.26)))
for z in (1.9, 4.5):
    for x0 in np.arange(-108, 108, 12.0):
        g0, g1 = float(ground(x0, FENCE_Y)), float(ground(x0 + 12, FENCE_Y))
        fence.add([(x, FENCE_Y + dy, g + z + dz) for x, g in ((x0, g0), (x0 + 12, g1)) for dy in (-0.45, -0.28) for dz in (-0.32, 0.32)], CUBE, 0)
place(fence.build("Gartenzaun", [PICKET]))

# Sträucher: dunkles Laub als ruhiger Hintergrund, daran gelbe Forsythienblüten, die mit aufgehen
FORSYTHIA = [puff((1.0, 0.82, 0.08)), puff((1.0, 0.9, 0.25))]
bush_v, bush_q, bush_c, shrubs, br = [], [], [], Beet(), np.random.default_rng(41)
BUSHES = [(x + br.uniform(-3, 3), FENCE_Y + br.uniform(2.5, 7), br.uniform(5.5, 9.5)) for x in np.arange(-102, 103, 11.5)]
BUSHES += BUSH_SPOTS
twigs = Mesh()
for i, (x, y, size) in enumerate(BUSHES):
    g = float(ground(x, y))
    for _ in range(18):
        turn, reach, top = br.uniform(0, 6.28), br.uniform(0.55, 1.0) * size, br.uniform(0.75, 1.15) * size
        arc = np.array([(x + math.cos(turn) * reach * u ** 1.5, y + math.sin(turn) * reach * u ** 1.5, g + top * (1.9 * u - 0.95 * u * u)) for u in np.linspace(0, 1, 7)])
        tube(twigs, arc, np.linspace(0.11, 0.03, 7), 4, 0)
        along = np.array([spline([(k, tuple(q)) for k, q in enumerate(arc)], t) for t in br.uniform(1.2, 6, 16)]) + br.normal(0, 0.22, (16, 3))
        shrubs.put(FORSYTHIA[i % 2], along, turns(br.uniform(0, 6.28, 16), br.uniform(0.34, 0.6, 16)), np.minimum(wake(along[:, 0], along[:, 1]) + 0.3 * (along[:, 2] - g), PLOP + 13.0)
                   + br.uniform(-2, 2, 16), 0.5, br.uniform(0.92, 1.05, (16, 3)))
        green = along[:9] + br.normal(0, 0.3, (9, 3))
        normals = br.normal(0, 1, green.shape) + UP * 0.6
        v, quads = leaf_quads(green, normals / np.linalg.norm(normals, axis=1)[:, None], br.uniform(0.5, 0.8, 9), br)
        bush_q.append(quads + sum(len(a) for a in bush_v)), bush_v.append(v)
        bush_c.append(np.repeat(np.array([0.14, 0.33, 0.05]) * br.uniform(0.7, 1.2, (9, 1)), 4, 0))
place(twigs.build("Forsythienzweige", [TWIG]))
place(fast_mesh("Sträucher", np.concatenate(bush_v), np.concatenate(bush_q), [PLANT], np.concatenate(bush_c)))
shrubs.build("Forsythien")

# ---------------------------------------------------------------- Requisiten: Korb, hohler Stamm, Nest, Hocker, Farbtöpfe
basket = Mesh()
th = np.linspace(0, 2 * math.pi, 33)[:-1]
for z0, z1, r0, r1 in ((0.0, 0.5, 1.35, 1.55), (0.5, 1.1, 1.55, 1.72), (1.1, 1.65, 1.72, 1.85)):
    ring0 = np.stack([np.cos(th) * r0, np.sin(th) * r0, np.full(32, z0)], -1)
    ring1 = np.stack([np.cos(th) * r1, np.sin(th) * r1, np.full(32, z1)], -1)
    idx = np.arange(32)
    basket.add(np.vstack([ring0, ring1]), np.stack([idx, np.roll(idx, -1), np.roll(idx, -1) + 32, idx + 32], -1), 0)
for z, r_ in ((0.5, 1.6), (1.1, 1.77), (1.68, 1.9), (1.78, 1.9)):
    tube(basket, [(math.cos(t) * r_, math.sin(t) * r_, z) for t in np.linspace(0, 2 * math.pi, 33)], [0.085] * 33, 6, 0)
ball(basket, (0, 0, 0.05), (1.35, 1.35, 0.06), 0, 16)
ball(basket, (0, 0, 1.25), (1.6, 1.6, 0.3), 1, 16)  # Stroh, auf dem die Eier liegen
handle = [(math.cos(t) * 1.86, 0, 1.7 + math.sin(t) * 2.0) for t in np.linspace(0, math.pi, 17)]
for dy in (-0.09, 0.09):
    tube(basket, [(x, dy, z) for x, _, z in handle], [0.07] * 17, 6, 0)
basket_ob = place(basket.build("Eierkorb", [WICKER, STRAW], (0, 1)), (BASKET[0], BASKET[1], G_BASKET - 0.03), (0, 0, -0.27))
for kind, (x, y, z, lean, turn) in zip((1, 2, 3, 4, 5, 6, 7, 2), ((-0.75, 0.35, 1.72, 1.2, 0.4), (-0.15, -0.6, 1.7, 1.4, 2.0), (0.65, -0.3, 1.72, 1.1, 4.1), (-0.55, -0.45, 2.02, 0.5, 1.0),
                                                                    (0.1, 0.3, 2.05, 1.3, 5.2), (-0.95, -0.3, 1.66, 1.5, 3.0), (0.8, 0.55, 1.68, 1.25, 0.2), (0.25, 0.95, 1.7, 1.0, 2.6))):
    lay(kind, BASKET[0] + x, BASKET[1] + y, G_BASKET + z, lean, turn)

# Hohler Stamm, durch den das Ei rollt
log, lr2 = Mesh(), np.random.default_rng(4)
axis = np.array([math.cos(LOG_DIR), math.sin(LOG_DIR), 0])
ends = [np.array([*log_mid, 0]) + axis * s for s in (-LOG_LEN / 2, -LOG_LEN / 6, LOG_LEN / 6, LOG_LEN / 2)]
for p in ends:
    p[2] = float(ground(p[0], p[1])) + LOG_R - 0.08
tube(log, ends, [LOG_R, LOG_R * 1.04, LOG_R * 0.98, LOG_R * 1.03], 28, 0, ridges=0.07, seed=2, steps=3)
inner = Mesh()
tube(inner, ends, [LOG_R - LOG_WALL] * 4, 28, 0)
log.add(inner.v[0], np.array(inner.f)[:, ::-1], 2)
for p, sign in ((ends[0], -1), (ends[-1], 1)):  # Schnittflächen als Ringe
    fr0 = frame(axis * sign)
    ring_o = np.array([p + fr0 @ np.array([math.cos(t) * LOG_R * 1.03, math.sin(t) * LOG_R * 1.03, 0]) for t in np.linspace(0, 2 * math.pi, 29)[:-1]])
    ring_i = np.array([p + fr0 @ np.array([math.cos(t) * (LOG_R - LOG_WALL), math.sin(t) * (LOG_R - LOG_WALL), 0]) for t in np.linspace(0, 2 * math.pi, 29)[:-1]])
    idx = np.arange(28)
    log.add(np.vstack([ring_o, ring_i]), np.stack([idx, np.roll(idx, -1), np.roll(idx, -1) + 28, idx + 28], -1), 1)
for _ in range(40):  # Moospolster obenauf
    s, a = lr2.uniform(-0.48, 0.48) * LOG_LEN, lr2.normal(0, 0.55)
    side = np.array([-axis[1], axis[0], 0])
    p = np.array([*log_mid, 0]) + axis * s
    p = p + side * math.sin(a) * LOG_R * 1.03 + UP * (float(ground(p[0], p[1])) + LOG_R - 0.08 + math.cos(a) * LOG_R * 1.03)
    ball(log, p, (lr2.uniform(0.22, 0.5), lr2.uniform(0.22, 0.5), 0.1), 3, 8)
place(log.build("Hohler Stamm", [BARK_OLD, WOOD_CUT, plain("Stamm innen", (0.05, 0.03, 0.018), 0.95), MOSS], (0, 2, 3)))

# Das Nest aus Stroh mit sechs bunten Eiern. In der Mitte ist ein Platz frei.
nest, nr = Mesh(), np.random.default_rng(12)
G0 = float(ground(0, 0))
for i in range(260 if DRAFT else 520):
    a0, span = nr.uniform(0, 6.28), nr.uniform(0.6, 1.6)
    lift, wide = nr.uniform(0.0, 0.62), nr.normal(0, 0.24)
    pts = [((NEST_R - 0.35 + wide + 0.12 * math.sin(u * 5 + i)) * math.cos(a0 + u * span), (NEST_R - 0.35 + wide + 0.12 * math.sin(u * 5 + i)) * math.sin(a0 + u * span),
            0.08 + lift * (1 - abs(wide) / 0.75) + 0.08 * math.sin(u * 7 + i)) for u in np.linspace(0, 1, 7)]
    tube(nest, pts, [0.03] * 7, 4, 0)
for i in range(60):  # Halme, die herausstehen
    a0 = nr.uniform(0, 6.28)
    p0 = np.array([math.cos(a0), math.sin(a0), 0]) * (NEST_R - 0.3) + UP * nr.uniform(0.2, 0.6)
    d = np.array([math.cos(a0 + nr.normal(0, 0.8)), math.sin(a0 + nr.normal(0, 0.8)), nr.uniform(0.1, 0.9)])
    tube(nest, [p0, p0 + d * nr.uniform(0.5, 1.0)], [0.028, 0.02], 4, 0)
ball(nest, (0, 0, 0.12), (NEST_R - 0.5, NEST_R - 0.5, 0.2), 0, 20)
place(nest.build("Nest", [STRAW], ()), (0, 0, G0))
nest_eggs = []
for i, kind in enumerate((1, 2, 3, 4, 5, 6)):
    a = i * math.pi / 3 + 0.5
    nest_eggs.append((lay(kind, math.cos(a) * 0.78, math.sin(a) * 0.78, G0 + 0.5, 1.05, a + math.pi / 2), a))
# Versteckte Eier am Weg und im Garten
for kind, x, y, lean, turn in ((7, -5.6, -51.5, 0.5, 1.0), (3, 2.2, -43.0, 1.2, 2.0), (5, 6.3, -36.5, 0.4, 0.5), (2, 7.2, -24.5, 0.9, 4.0), (6, -3.4, -19.5, 0.6, 3.0), (1, 5.0, -9.5, 1.1, 1.5),
                               (4, 6.4, 1.6, 0.5, 2.2), (7, 9.5, -3.4, 1.0, 0.3), (5, -6.6, -3.0, 0.7, 5.0), (3, -2.25, -6.4, 0.9, 0.8), (6, 1.75, -9.1, 0.5, 2.4),
                               (2, -2.3, -13.3, 1.1, 4.0), (4, 1.8, -15.9, 0.7, 1.0)):
    lay(kind, x, y, float(ground(x, y)) + 0.24, lean, turn)

# Hocker aus einem Baumstumpf, darauf ein Ei im Eierbecher, daneben Farbtöpfe
props = Mesh()
GS = float(ground(*STUMP))
tube(props, [(*STUMP, GS - 0.3), (*STUMP, GS + 0.5), (*STUMP, GS + 1.05)], [0.78, 0.66, 0.62], 16, 0, ridges=0.1, flare=0.5, seed=7, steps=4)
ball(props, (*STUMP, GS + 1.05), (0.62, 0.62, 0.02), 1, 16)
tube(props, [(*STUMP, GS + 1.06), (*STUMP, GS + 1.14), (*STUMP, GS + 1.3)], [0.2, 0.1, 0.19], 10, 1, steps=3)
PAINTS = [(0.85, 0.08, 0.06), (0.1, 0.42, 0.8), (1.0, 0.76, 0.08)]
for i, (x, y) in enumerate(POTS):
    g = float(ground(x, y))
    tube(props, [(x, y, g - 0.05), (x, y, g + 0.55), (x, y, g + 0.72)], [0.36, 0.38, 0.33], 14, 2, steps=3)
    ball(props, (x, y, g + 0.66), (0.31, 0.31, 0.04), 3 + i, 12)
x, y = POTS[1]
tube(props, [(x - 0.1, y + 0.05, float(ground(x, y)) + 0.6), (x + 0.75, y - 0.55, float(ground(x, y)) + 1.25)], [0.035, 0.03], 6, 1)  # Pinsel im Topf
place(props.build("Malplatz", [BARK_OLD, WOOD_CUT, POT] + [plain(f"Farbe {i}", c, 0.25) for i, c in enumerate(PAINTS)], (2, 3, 4, 5)))
lay(7, STUMP[0], STUMP[1], GS + 1.5, 0.0, 0.6)

# ---------------------------------------------------------------- Das Ei, das kullert
hero = place(EGGS[0], tuple(EGG[0][0]))
hero.rotation_mode = "QUATERNION"

# ---------------------------------------------------------------- Blütenblätter, die vom Apfelbaum schweben
petal_mesh = bpy.data.meshes.new("Blütenblatt")
petal_mesh.from_pydata([(-0.5, 0, 0), (0, -0.36, 0.06), (0.5, 0, 0), (0, 0.36, 0.06)], [], [(0, 1, 2, 3)])
petal_mesh.materials.append(PETAL_FALL)
petal_ob = place(petal_mesh, (0, 0, -60))
petal_ob.hide_render = True


def fall_nodes():
    """Jeder Punkt wird ein Blütenblatt, das taumelnd fällt, liegen bleibt und verschwindet, während oben ein neues beginnt.
    Auf jeder Bahn sind so viele gleiche Blätter unterwegs, dass das Bild nach einer Schleife wieder genauso aussieht."""
    group, k, geo, result, named, loops, frame_now = geometry_nodes("Blütenregen")
    u = k.math("FRACT", k.math("ADD", k.math("DIVIDE", loops, named("dauer")), named("start")))
    q = k.math("MINIMUM", k.math("DIVIDE", u, named("landung")), 1.0)
    swing = k.split(named("pendel", "FLOAT_VECTOR"))
    side = [k.math("MULTIPLY", k.math("SINE", k.math("MULTIPLY", q, k.math("MULTIPLY", swing[i], 2 * math.pi))), swing[2]) for i in (0, 1)]
    moved = k.new("GeometryNodeSetPosition")
    k.put(moved.inputs["Geometry"], geo)
    k.put(moved.inputs["Offset"], k.vec("ADD", k.vec("SCALE", named("weg", "FLOAT_VECTOR"), scale=q), k.xyz(side[0], side[1], 0.0)))
    upright = k.remap(q, 0.9, 1.0, 1.0, 0.0)
    turn = k.split(k.vec("ADD", k.vec("SCALE", named("dreh", "FLOAT_VECTOR"), scale=k.math("MULTIPLY", q, 2 * math.pi)), (0.9, 0.5, 0.0)))
    rotation = k.new("FunctionNodeEulerToRotation")
    k.put(rotation.inputs[0], k.xyz(k.math("MULTIPLY", turn[0], upright), k.math("MULTIPLY", turn[1], upright), turn[2]))
    # Erst wenn der Baum blüht, fallen Blätter: Sie wachsen nach der Landung des Eis ins Bild
    there = k.remap(frame_now, PLOP + 10.0, FILM - 4.0)
    size = k.math("MULTIPLY", k.math("MULTIPLY", named("gross"), there), k.math("MULTIPLY", k.remap(u, 0.0, 0.05), k.remap(u, 0.93, 1.0, 1.0, 0.0)))
    source = k.new("GeometryNodeObjectInfo")
    source.inputs["Object"].default_value = petal_ob
    spread = k.new("GeometryNodeInstanceOnPoints")
    k.put(spread.inputs["Points"], moved.outputs[0])
    k.put(spread.inputs["Instance"], source.outputs["Geometry"])
    k.put(spread.inputs["Rotation"], rotation.outputs[0])
    k.put(spread.inputs["Scale"], k.xyz(size, size, size))
    real = k.new("GeometryNodeRealizeInstances")
    k.put(real.inputs["Geometry"], spread.outputs[0])
    k.l.new(real.outputs[0], result)
    return group


pr = np.random.default_rng(77)
starts = blossom_at[pr.integers(0, len(blossom_at), 150 if DRAFT else 260)]
starts = starts[(starts[:, 1] < 8) & (starts[:, 2] < 17)]
count = len(starts)
blown = np.array([1.6, -1.1]) * pr.uniform(0.3, 1.6, (count, 1)) + pr.normal(0, 0.5, (count, 2))
drop = starts[:, 2] - ground(starts[:, 0] + blown[:, 0], starts[:, 1] + blown[:, 1]) - 0.03
seconds = drop / (2.6 * pr.uniform(0.75, 1.3, count)) + 0.9
cycles = np.clip(np.ceil(seconds / (LOOP / FPS)), 1, 3).astype(int)
fall_rows = dict(
    dauer=np.repeat(cycles.astype(float), cycles), start=np.repeat(pr.random(count), cycles) + np.concatenate([np.arange(c) / c for c in cycles]),
    landung=np.repeat((drop / (2.6 * pr.uniform(0.8, 1.2, count)) / (cycles * LOOP / FPS)).clip(0.3, 0.86), cycles),
    pendel=np.repeat(np.stack([pr.choice([1.5, 2.0, 2.5, 3.0], count), pr.choice([1.0, 1.5, 2.0, 2.5], count), pr.uniform(0.25, 0.7, count)], -1), cycles, 0),
    weg=np.repeat(np.concatenate([blown, -drop[:, None]], 1), cycles, 0),
    dreh=np.repeat(np.stack([pr.uniform(0.5, 2.2, count), pr.uniform(0.4, 1.8, count), pr.uniform(-1.5, 1.5, count)], -1) * pr.choice([-1, 1], (count, 3)), cycles, 0),
    gross=np.repeat(pr.uniform(0.2, 0.3, count), cycles),
)
fall_mesh = bpy.data.meshes.new("Blütenregen")
fall_mesh.from_pydata(np.repeat(starts, cycles, 0).tolist(), [], [])
for attribute, values in fall_rows.items():
    kind = "FLOAT" if values.ndim == 1 else "FLOAT_VECTOR"
    fall_mesh.attributes.new(attribute, kind, "POINT").data.foreach_set("value" if kind == "FLOAT" else "vector", values.astype(np.float32).ravel())
place(fall_mesh).modifiers.new("Blütenregen", "NODES").node_group = fall_nodes()

# ---------------------------------------------------------------- Schmetterlinge und Blütenstaub im Gegenlicht
def butterfly(color, spot):
    wing_v, wing_q, wing_c = [], [], []
    for (c, rad, col) in (((0.19, 0.08, 0), (0.19, 0.15, 0.005), color), ((0.14, -0.12, 0), (0.13, 0.11, 0.005), np.asarray(color) * 0.82), ((0.24, 0.1, 0.006), (0.06, 0.05, 0.004), spot)):
        v, q = blob(c, rad, seg=8)
        wing_q.append(q + sum(len(x) for x in wing_v)), wing_v.append(v), wing_c.append(np.broadcast_to(np.asarray(col, float), v.shape))
    wing = fast_mesh("Falterflügel", np.concatenate(wing_v), np.concatenate(wing_q), [MATT], np.concatenate(wing_c))
    v, q = blob((0, 0, 0), (0.028, 0.16, 0.028), seg=8)
    root = place(fast_mesh("Falter", v, q, [MATT], np.broadcast_to(np.array([0.06, 0.04, 0.03]), v.shape)), (0, 0, -50))
    return root, [place(wing, parent=root), place(wing, scale=(-1.0, 1.0, 1.0), parent=root)]


BUTTERFLIES = [  # Falter, Mitte seiner Runde, Weite, Versatz
    (butterfly((1.0, 0.9, 0.2), (0.95, 0.55, 0.1)), (5.2, 0.6, 3.4), (2.6, 1.6, 0.9), 0.0),
    (butterfly((0.97, 0.97, 0.93), (0.2, 0.2, 0.2)), (-4.6, -2.2, 3.0), (1.6, 1.9, 0.8), 2.1),
    (butterfly((0.5, 0.68, 0.97), (0.95, 0.95, 1.0)), (9.5, 3.5, 4.6), (2.2, 1.4, 1.1), 4.0),
]
mote_v, mote_q = blob((0, 0, 0), 1.0, seg=6)
mote_mesh = fast_mesh("Blütenstaub", mote_v, mote_q, [MOTE])
motes = []
for i in range(54):
    home = np.array([rng.uniform(-9, 16), rng.uniform(-9, 9), rng.uniform(1.0, 9.5)])
    if np.linalg.norm(home - np.array(END)) < 5:
        continue
    ob = place(mote_mesh, tuple(home), scale=rng.uniform(0.025, 0.05))
    ob.visible_shadow = False
    motes.append((ob, home, rng.uniform(0.3, 0.9, 3), rng.uniform(0, 6.28, 3), rng.integers(1, 3, 3)))

# ---------------------------------------------------------------- Himmel, Licht und Dunst
if tall:
    SUN_TURN, SUN_LIFT = math.radians(9), math.radians(11)
else:
    SUN_TURN, SUN_LIFT = math.radians(29), math.radians(9)
SUN_FROM = Vector((math.sin(SUN_TURN) * math.cos(SUN_LIFT), math.cos(SUN_TURN) * math.cos(SUN_LIFT), math.sin(SUN_LIFT)))  # dort steht die Sonne
world = bpy.data.worlds.new("Ostermorgen")
scene.world = world
world.use_nodes = True
w = Nodes(world.node_tree)
view = w.new("ShaderNodeTexCoord").outputs["Generated"]
up = w.split(view)[2]
sky = w.ramp(up, [(0.0, (1.0, 0.6, 0.3)), (0.04, (1.0, 0.72, 0.44)), (0.12, (0.72, 0.78, 0.84)), (0.3, (0.28, 0.52, 0.9)), (1.0, (0.07, 0.24, 0.7))])
flat = w.vec("SCALE", view, scale=w.math("DIVIDE", 1.0, w.math("ADD", w.math("ABSOLUTE", up), 0.16)))
band = w.noise(1.4, 5, w.vec("MULTIPLY", flat, (0.5, 1.5, 0.0)), rough=0.55)
cover = w.math("MULTIPLY", w.remap(band, 0.52, 0.72), w.remap(up, 0.03, 0.2))
sky = w.mix(w.math("MULTIPLY", cover, 0.7), sky, w.mix(w.remap(band, 0.58, 0.76), (1.0, 0.72, 0.6), (1.0, 0.93, 0.86)))
toward = w.math("MAXIMUM", w.vec("DOT_PRODUCT", view, tuple(SUN_FROM)), 0.0)
SUN_GLOW = w.value("Sonnenschein", 1.0)
halo = w.math("ADD", w.math("ADD", w.math("MULTIPLY", w.math("POWER", toward, 1500.0), 60.0), w.math("MULTIPLY", w.math("POWER", toward, 40.0), 1.6)),
              w.math("MULTIPLY", w.math("POWER", toward, 5.0), 0.3))
sky = w.vec("ADD", sky, w.vec("SCALE", (1.0, 0.74, 0.42), scale=w.math("MULTIPLY", halo, SUN_GLOW)))
w.put(w.n["Background"].inputs[0], sky)
WORLD = w.n["Background"].inputs[1]

sun_data = bpy.data.lights.new("Morgensonne", "SUN")
sun_data.color, sun_data.angle = (1.0, 0.74, 0.44), 0.035
sun = bpy.data.objects.new("Morgensonne", sun_data)
sun.rotation_euler = (-SUN_FROM).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(sun)
sky_data = bpy.data.lights.new("Himmelslicht", "SUN")
sky_data.color, sky_data.angle, sky_data.use_shadow = (0.62, 0.76, 1.0), 0.5, False
sky_light = bpy.data.objects.new("Himmelslicht", sky_data)
sky_light.rotation_euler = Vector((0.2, 0.5, -1)).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(sky_light)
# Aufhellung von vorn, damit die Gesichter im Gegenlicht nicht zulaufen
front_data = bpy.data.lights.new("Aufhellung", "SUN")
front_data.color, front_data.angle, front_data.use_shadow = (1.0, 0.9, 0.78), 0.6, False
front = bpy.data.objects.new("Aufhellung", front_data)
front.rotation_euler = Vector((-0.25, 1.0, -0.42)).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(front)

fog = Mesh()
corners = np.array([(x, y, z) for x in (-460, 460) for y in (-170, 680) for z in (-6, 90)], float)
fog.add(corners, CUBE)
FOG = bpy.data.materials.new("Morgendunst")
FOG.use_nodes = True
FOG.node_tree.nodes.clear()
f_ = Nodes(FOG.node_tree)
vol = f_.new("ShaderNodeVolumePrincipled")
FOG.node_tree.links.new(vol.outputs[0], f_.new("ShaderNodeOutputMaterial").inputs["Volume"])
vol.inputs["Anisotropy"].default_value = 0.78
vol.inputs["Color"].default_value = (1.0, 0.88, 0.7, 1)
where = f_.new("ShaderNodeNewGeometry").outputs["Position"]
height = f_.remap(f_.split(where)[2], 50, 0, 0.00006, 0.0009, "SMOOTHERSTEP")
drift = f_.remap(f_.noise(0.035, 3, where), 0.36, 0.7, 0.45, 1.8, "LINEAR")
f_.put(vol.inputs["Density"], f_.math("MULTIPLY", height, drift))
fog_ob = place(fog.build("Morgendunst", [FOG]))
fog_ob.display_type = "WIRE"

# ---------------------------------------------------------------- Kamera und Ablauf
cam, cam_data = camera()
cam_data.dof.use_dof = True
cam_data.dof.aperture_fstop = 0.42
FOCUS_END = (Vector((GROUP_X, 0.2, 1.6)) - END).length
EGG_FINAL = Quaternion((1, 0, 0), 0.85) @ Quaternion((0, 0, 1), -1.9)  # so liegt das Ei am Ende im Nest, das Muster nach vorn


def blend(a, b, t):
    return a + (b - a) * t


def egg_turn(f):
    """Das Ei rollt um seine Längsachse, die quer zum Weg liegt und dabei eiert. Im Sprung überschlägt es sich."""
    s = S_EGG[f]
    spin = s * 1.75 + 0.9 * float(smooth(PUSH, LAND, f))
    wobble = 0.34 * math.sin(f * 0.27) * float(smooth(LAND, LAND + 20, f))
    travel = heading(s)
    axis_dir = Vector((math.cos(travel + math.pi / 2 + wobble), math.sin(travel + math.pi / 2 + wobble), 0.16 * math.sin(f * 0.19)))
    q = Vector((0, 0, 1)).rotation_difference(axis_dir.normalized()) @ Quaternion((0, 0, 1), -spin)
    if f < LAND:  # im Korb liegt es schräg, im Fallen dreht es sich in die Rollrichtung
        q = (Quaternion((1, 0, 0), 1.1) @ Quaternion((0, 0, 1), 0.6)).slerp(q, float(smooth(PUSH, LAND, f)))
    if JUMP <= f < TOUCH:
        u = (f - JUMP) / (TOUCH - JUMP)
        q = Quaternion((math.cos(travel), math.sin(travel), 0), 2 * math.pi * u) @ q
    if f > RIM:
        q = q.slerp(EGG_FINAL, float(smooth(RIM, PLOP + 4, f)))
    return q


def chick_pose(who, f, pos, face, hop=0.0, flap=0.0, nod=0.0, look=0.0, lean=0.0):
    root, head, wings = who["root"], who["head"], who["wings"]
    root.location = (pos[0], pos[1], pos[2] + hop)
    root.rotation_euler = (lean, 0, face)
    head.rotation_euler = (nod, 0, look)
    for wing, sx in zip(wings, (-1, 1)):
        wing.rotation_euler = (0, sx * flap, 0)
        key(wing, "rotation_euler", f)
    key(root, "location", f), key(root, "rotation_euler", f), key(head, "rotation_euler", f)


# Die drei Läufer: Platz am Korb, Bild des Loslaufens, Bild der Ankunft, seitlicher Abstand zur Wegmitte
RUN = [((BASKET[0] + 3.9, BASKET[1] + 3.4), LAND + 6, 306, -0.55), ((BASKET[0] + 1.1, BASKET[1] + 3.9), LAND + 12, 313, 0.6), ((BASKET[0] + 0.55, BASKET[1] + 0.3), LAND + 22, 320, 0.0)]
PUSHER = 2  # dieses Küken sitzt im Korb und schubst das Ei


def runner_at(i, f):
    """Ort eines Läufers und wie weit er schon unterwegs ist (0 am Korb, 1 am Nest)."""
    home, go, arrive, side = RUN[i]
    u = min(max((f - go) / (arrive - go), 0), 1)
    u = (float(smooth(0, 1, u)) + u) / 2
    s = -0.4 + (S_NEST - 2.6 + 0.4) * u
    x, y = at_s(s)
    turn = heading(s) + math.pi / 2
    squeeze = 1 - float(smooth(LOG_S[0] - 3, LOG_S[0] - 0.5, s) * (1 - smooth(LOG_S[1] + 0.5, LOG_S[1] + 3, s)))  # durch den Stamm im Gänsemarsch
    p = np.array([x + math.cos(turn) * side * squeeze, y + math.sin(turn) * side * squeeze])
    p = blend(np.array(home), p, float(smooth(0, 0.035, u)))
    p = blend(p, SPOTS[i], float(smooth(arrive - 34, arrive, f)))
    inside = float(smooth(LOG_S[0] - 0.5, LOG_S[0] + 0.3, s) * (1 - smooth(LOG_S[1] - 0.3, LOG_S[1] + 0.5, s)))
    return np.array([p[0], p[1], float(ground(p[0], p[1])) + LOG_WALL * inside]), u


todo = sorted({g for f in ([int(x) for x in opt.frames.split(",")] if opt.frames else []) for g in (f - 1, f, f + 1) if 0 <= g <= FILM + LOOP + 1}) or list(FRAMES)
prev, prev_q = None, None
for f in todo:
    f = int(f)
    phase = 2 * math.pi * (f - FILM) / LOOP
    pos, look = CAM[f]
    if BLICK:
        v = [float(x) for x in BLICK.split(",")]
        pos, look, cam_data.lens = np.array(v[:3]), np.array(v[3:6]), v[6]
    else:
        cam_data.lens = LENS - 3 * (1 - float(smooth(120, 276, f)))
    quat = (Vector(look) - Vector(pos)).to_track_quat("-Z", "Y")
    e = quat.to_euler("XYZ", prev) if prev else quat.to_euler()
    prev = e
    cam.location, cam.rotation_euler = pos, e
    egg_pos = EGG[f][0]
    focus = blend(float(np.linalg.norm(egg_pos - pos)), FOCUS_END, float(smooth(232, 282, f)))
    cam_data.dof.focus_distance = max(focus, 2.0)
    key(cam, "location", f), key(cam, "rotation_euler", f), key(cam_data, "lens", f), key(cam_data.dof, "focus_distance", f)

    # Das Ei
    q = egg_turn(f)
    if prev_q is not None and q.dot(prev_q) < 0:
        q.negate()
    prev_q = q.copy()
    hero.location, hero.rotation_quaternion = egg_pos, q
    key(hero, "location", f), key(hero, "rotation_quaternion", f)
    shake = math.exp(-max(f - PLOP, 0) / 7) * math.sin(max(f - PLOP, 0) * 0.9) * (f >= PLOP)
    for i, (ob, a) in enumerate(nest_eggs):  # die Nachbarn im Nest wackeln, wenn das Ei landet
        ob.rotation_euler = (1.05 + 0.16 * shake * math.cos(i * 1.7), 0.12 * shake * math.sin(i * 2.3), a + math.pi / 2)
        key(ob, "rotation_euler", f)

    # Die drei Küken laufen dem Ei nach und kommen nacheinander am Nest an
    for i, who in enumerate(runners):
        home, go, arrive, side = RUN[i]
        p, u = runner_at(i, f)
        ahead, _ = runner_at(i, f + 2)
        moving = float(smooth(go - 2, go + 6, f) * (1 - smooth(arrive - 8, arrive + 2, f)))
        face_run = math.atan2(ahead[1] - p[1], ahead[0] - p[0]) + math.pi / 2 if np.linalg.norm(ahead[:2] - p[:2]) > 1e-4 else 0.0
        to_egg = EGG[min(f, PLOP)][0] if f < go + 4 else np.array([0, 0, 0])
        face_still = math.atan2(to_egg[1] - p[1], to_egg[0] - p[0]) + math.pi / 2
        if f >= go + 4:
            face_still = math.remainder(face_still, 2 * math.pi) * 0.55
        face = face_still + math.remainder(face_run - face_still, 2 * math.pi) * moving
        step = f * 1.05 + i * 2.1
        idle = float(smooth(arrive - 4, arrive + 8, f))
        hop = 0.16 * abs(math.sin(step)) * moving
        flap = 0.25 + 0.75 * abs(math.sin(step * 1.0 + 1)) * moving
        nod, look_side, lean = 0.0, 0.0, -0.12 * moving
        if i == PUSHER:
            # Es sitzt oben im Korb, stemmt sich gegen das Ei und hüpft ihm dann hinterher
            perch = np.array([BASKET[0] + 0.35, BASKET[1] + 0.2, G_BASKET + 1.9])
            leap = float(smooth(go - 12, go + 2, f))
            p = blend(perch, p, leap)
            hop += 1.4 * 4 * leap * (1 - leap)
            shove = float(smooth(PUSH - 6, PUSH + 4, f) * (1 - smooth(DROP, DROP + 8, f)))
            lean, nod = lean + 0.38 * shove, 0.3 * shove
            if f < go - 12:
                face = math.atan2(EGG_EDGE[1] - perch[1], EGG_EDGE[0] - perch[0]) + math.pi / 2
            flap = max(flap, 0.9 * leap * (1 - leap) * 4)
        elif f < go:
            # Die beiden im Gras schauen zum Korb hinauf und springen zur Seite, wenn das Ei fällt
            nod = -0.45 * (1 - float(smooth(DROP, LAND, f)))
            startle = float(smooth(DROP + 4, LAND - 2, f) * (1 - smooth(LAND, go + 4, f)))
            hop += 0.5 * startle
            flap = max(flap, 0.9 * startle)
        # Am Nest: Eines pickt, eines schaut sich um, eines wippt vor Freude
        if i == 0:
            nod += idle * 0.75 * max(0.0, math.sin(phase * 2 + 0.6)) ** 3
        elif i == 1:
            look_side = idle * 0.5 * math.sin(phase + 1.0)
        else:
            hop += idle * 0.22 * abs(math.sin(phase * 2))
            flap = max(flap, idle * (0.3 + 0.5 * abs(math.sin(phase * 2))))
        chick_pose(who, f, p, face, hop, flap, nod, look_side, lean)
    # Das vierte erschrickt, wenn das Ei neben ihm landet
    jump = max(f - PLOP, 0) / 16
    fright = 4 * jump * (1 - jump) if jump < 1 else 0.0
    watch = float(smooth(RIM - 30, RIM, f))
    np_ = np.array([*NESTLING_AT, float(ground(*NESTLING_AT)) + 0.42])
    chick_pose(nestling, f, np_, blend(0.5, -0.12, watch), 0.95 * fright, 0.2 + 0.9 * fright + 0.1 * math.sin(phase * 3),
               0.1 * math.sin(phase * 2 + 2) * (jump >= 1), 0.2 * math.sin(phase + 0.4) * float(smooth(PLOP + 16, FILM - 4, f)))

    # Der Hase malt, schaut dem Ei entgegen, staunt und freut sich
    notice, landed, calm = float(smooth(236, 262, f)), float(smooth(RIM, PLOP, f)), float(smooth(PLOP + 6, FILM - 8, f))
    startle = float(smooth(PLOP - 2, PLOP + 4, f)) * (1 - calm)
    dab = math.sin(f * 0.42) * (1 - notice)
    bunny["head"].rotation_euler = (blend(blend(0.42, -0.02, notice), 0.3, landed) - 0.2 * startle + 0.03 * math.sin(phase) * calm, 0.06 * math.sin(phase * 2 + 1) * calm,
                                    blend(blend(0.12, -0.05, notice), 0.6, landed) + 0.05 * math.sin(phase + 1) * calm)
    twitch = math.exp(-(((f - FILM) % LOOP - 64) / 5) ** 2) if f >= FILM else 0.0
    for ear, sx in zip(bunny["ears"], (-1, 1)):
        ear.rotation_euler = (-0.12 - 0.25 * notice * (1 - landed) + 0.45 * startle + (0.3 * twitch if sx > 0 else 0), sx * (0.2 - 0.14 * startle) + (0.2 * twitch if sx > 0 else 0), 0)
        key(ear, "rotation_euler", f)
    bunny["arms"][0].rotation_euler = (-1.3 + 0.07 * dab + 0.3 * notice - 0.7 * startle + 0.02 * math.sin(phase) * calm, -0.2 * startle, 0.32 - 0.2 * notice)
    bunny["arms"][1].rotation_euler = (-0.35 - 0.9 * startle, -0.12 + 0.3 * startle, 0)
    bunny["root"].rotation_euler = (0, 0, bunny["turn"] + 0.1 * landed)
    for ob in (bunny["head"], bunny["root"], *bunny["arms"]):
        key(ob, "rotation_euler", f)

    # Schmetterlinge und Blütenstaub
    for i, ((root, wings), mid, reach, shift) in enumerate(BUTTERFLIES):
        there = np.array(mid) + np.array(reach) * (math.sin(phase + shift), math.sin(2 * phase + shift * 1.7), math.sin(3 * phase + shift))
        vel = np.array(reach) * (math.cos(phase + shift), 2 * math.cos(2 * phase + shift * 1.7), 0)
        root.location = tuple(there + (0, 0, float(ground(there[0], there[1]))))
        root.rotation_euler = (0.25, 0, math.atan2(vel[1], vel[0]) - math.pi / 2)
        flap = 0.3 + 0.95 * math.sin(phase * 20 + i * 2)
        wings[0].rotation_euler, wings[1].rotation_euler = (0, -flap, 0), (0, flap, 0)
        key(root, "location", f), key(root, "rotation_euler", f), key(wings[0], "rotation_euler", f), key(wings[1], "rotation_euler", f)
    for ob, home, reach, start, speed in motes:
        ob.location = tuple(home + reach * np.sin(phase * speed + start))
        key(ob, "location", f)

    # Die Sonne steigt: Zum Schluss wird das Licht wärmer und voller
    rise = float(smooth(230, 300, f))
    sun_data.energy = 7.0 + 1.5 * rise
    sky_data.energy = 0.32
    front_data.energy = 0.22 + 0.08 * rise
    WORLD.default_value = 0.62 + 0.08 * rise
    SUN_GLOW.default_value = 0.8 + 0.2 * rise
    key(sun_data, "energy", f), key(sky_data, "energy", f), key(front_data, "energy", f), key(WORLD, "default_value", f), key(SUN_GLOW, "default_value", f)

render(exposure=0.0, fog_end=640)

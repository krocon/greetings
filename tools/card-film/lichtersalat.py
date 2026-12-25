"""Baut und rendert den Kartenfilm "Lichtersalat": Nachts im Tannenwald steht der Weihnachtsmann, von Kopf bis Fuß in
seine Lichterkette gewickelt, und zappelt. Die Rentiere sitzen im Schlitten und sehen zu. Dann drückt eines den Knopf,
das Licht läuft die Kette entlang um ihn herum bis zur Bommel, er zuckt mit den Schultern, die Rentiere kichern.

Aufruf und Bausteine siehe bausteine.py, die Figuren stehen in weihnachtsfiguren.py.
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bausteine import *  # noqa: E402,F403  bringt auch bpy, math, np und Vector mit
from weihnachtsfiguren import *  # noqa: E402,F403

rng = np.random.default_rng(12)
random.seed(12)
tall = opt.format == "tall"
UP = np.array([0, 0, 1.0])
CUBE = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]

# ---------------------------------------------------------------- Zeitplan (die Musik in tools/card-music richtet sich danach)
CLICK, WAVE = 210, 60  # 7,0 s: Klick. Die Lichtwelle braucht 2 s bis zur Bommel
SHRUG = 276  # 9,2 s: Schulterzucken, die Rentiere kichern
SPUTTER = ((66, 1), (114, 2), (150, 3))  # 2,2 / 3,8 / 5,0 s: Wackelkontakt, je eine Gruppe von Birnen flackert auf
ASK, ANSWER = 169, 186  # 5,65 und 6,2 s: Die Rentiere sehen sich an
FLIGHT = 200  # Bilder, bis die Kamera steht


def toward(azimuth, elevation, distance=1.0):
    """Richtung aus Grad: 0 schaut nach +y, positive Winkel drehen nach rechts."""
    az, el = math.radians(azimuth), math.radians(elevation)
    return Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el))) * distance


# Der Weihnachtsmann steht im Ursprung. Im Querformat rückt er ins linke Drittel, rechts bleibt Platz für den Gruß.
END = Vector((0.45, -6.8, 1.45)) if tall else Vector((0.45, -5.3, 1.3))
AIM_END = Vector((-0.42, 0, 2.1)) if tall else Vector((0.93, 0, 1.38))
LENS = 30 if tall else 34
if os.environ.get("LICHTERSALAT_BLICK"):  # zum Prüfen von Einzelheiten: "x,y,z,zielx,ziely,zielz,brennweite" ersetzt die Schlusskamera
    _v = [float(x) for x in os.environ["LICHTERSALAT_BLICK"].split(",")]
    END, AIM_END, LENS = Vector(_v[:3]), Vector(_v[3:6]), _v[6]
MOON_AZ, MOON_EL = (-13.0, 8.2) if tall else (-16.0, 12.6)
KEYS = [(0.0, (2.6, -27, 2.2)), (0.4, (1.9, -18.5, 1.9)), (0.75, (END.x + 0.4, -11.5, 1.6)), (1.0, tuple(END))]
PATH = np.array([spline(KEYS, t) for t in np.linspace(0, 1, 300)])


def path_x(y):
    return np.interp(y, PATH[:, 1], PATH[:, 0])


# ---------------------------------------------------------------- Gelände
GLADE = (-0.6, 1.2)  # Mitte der Lichtung


def ground(x, y):
    """Höhe des Schnees: ebene Lichtung, ringsum sanfte Wellen, hinten ein bewaldeter Rücken, über dem der Mond steht."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    calm = smooth(5.5, 15, np.hypot(x - GLADE[0], y - GLADE[1])) * smooth(1.5, 5, np.abs(x - path_x(y)) + 4 * smooth(-12, -5, y))
    waves = 0.8 * np.sin(x * 0.11 + 1) * np.sin(y * 0.09) + 0.3 * np.sin(x * 0.31) * np.cos(y * 0.27)
    small = 0.05 * np.sin(x * 1.7 + 0.4 * y) * np.sin(y * 1.3 + 1) + 0.022 * np.sin(x * 4.1) * np.sin(y * 3.7)
    far = 20 * smooth(60, 320, y) * (0.8 + 0.25 * np.sin(x * 0.012 + 1))
    return waves * calm + small * (0.45 + 0.55 * calm) + far


# ---------------------------------------------------------------- Figuren
# Sie entstehen zuerst: felt() rechnet die ganze Szene durch, und noch ist sie leer.
SLEIGH_AT, SLEIGH_TURN = (-1.3, 2.4), math.radians(100)
SACK_AT = (0.82, 0.8) if tall else (1.0, 0.62)  # im Hochformat näher bei ihm, damit er auf schmalen Handys im Bild bleibt
SANTA_TURN = -0.16

claus = santa()
claus["root"].location = (0, 0, float(ground(0, 0)) - 0.05)
claus["root"].rotation_euler = (0, 0, SANTA_TURN)

sled = sleigh()
sled["root"].location = (*SLEIGH_AT, float(ground(*SLEIGH_AT)) - 0.04)
sled["root"].rotation_euler = (0, 0, SLEIGH_TURN)
RIM_X = -0.6  # Die Seitenwand zur Kamera hin liegt im Schlitten bei x = -0.6


def sled_world(p):
    """Rechnet einen Punkt aus den Maßen des Schlittens in die der Szene um."""
    c, s = math.cos(SLEIGH_TURN), math.sin(SLEIGH_TURN)
    return np.array([SLEIGH_AT[0] + p[0] * c - p[1] * s, SLEIGH_AT[1] + p[0] * s + p[1] * c, sled["root"].location.z + p[2]])


def rim_height(y):
    """Höhe der Seitenwand an der Stelle y im Schlitten."""
    line = sled["rim"][0]
    return float(np.interp(y, line[::-1, 1], line[::-1, 2]))


PITCH, DEER_SIZE, DEER_SINK = 0.95, 0.9, 0.1


def seat_deer(name, y, seat, turn):
    """Setzt ein Rentier in den Schlitten, mit Blick über die Seitenwand und den Vorderhufen auf ihrem Rand.

    seat ist die Höhe der Sitzfläche im Schlitten. Die Rentiere sind etwas kleiner als in der Vorlage und sitzen tief.
    """
    deer = reindeer(name)
    seat = seat / DEER_SIZE
    sit(deer, PITCH, seat)
    deer["root"].parent = sled["root"]
    deer["root"].location = (-0.2, y, -DEER_SINK)
    deer["root"].rotation_euler = (0, 0, -math.pi / 2 + turn)
    deer["root"].scale = (DEER_SIZE,) * 3
    for leg in deer["legs"][:2]:  # Vorderläufe: Ellbogen gebeugt, Huf auf dem Rand
        j, c, s = leg["hip"].location, math.cos(-PITCH), math.sin(-PITCH)
        sy, sz = 0.42 + j[1] * c - j[2] * s, seat + 0.38 + j[1] * s + j[2] * c
        dy, dz = (RIM_X + 0.2 + 0.05) / DEER_SIZE - sy, (rim_height(y) + 0.1 + DEER_SINK) / DEER_SIZE - sz
        d = min(math.hypot(dy, dz), 0.8)
        alpha = math.acos((0.4 ** 2 + d ** 2 - 0.42 ** 2) / (2 * 0.4 * d))
        bend = math.pi - math.acos((0.4 ** 2 + 0.42 ** 2 - d ** 2) / (2 * 0.4 * 0.42))
        leg["hip"].rotation_euler = (math.atan2(dy, -dz) + alpha + PITCH, 0, 0)
        leg["knee"].rotation_euler = (-bend, 0, 0)
        leg["hoof"].rotation_euler = (0.6, 0, 0)
    deer["home"] = dict(neck=tuple(deer["neck"].rotation_euler), head=tuple(deer["head"].rotation_euler), body=tuple(deer["body"].location))
    return deer


DEER_A_Y, DEER_B_Y = -0.3, 0.47
deer_a = seat_deer("Rentier vorn", DEER_A_Y, sled["floor"], 0.35)
deer_b = seat_deer("Rentier hinten", DEER_B_Y, sled["floor"] + 0.13, 0.5)  # sitzt etwas höher und drückt den Knopf

sack = gift_sack()
sack["root"].location = (*SACK_AT, float(ground(*SACK_AT)) - 0.05)
sack["root"].rotation_euler = (0, 0.06, -0.5)
GIFTS = [present(0.42, 0.36, 0.3, PAPERS[1], RIBBONS[1]), present(0.3, 0.3, 0.26, PAPERS[3], RIBBONS[0]), present(0.36, 0.26, 0.2, PAPERS[0], RIBBONS[1])]
GIFT_SPOTS = ((0, 0.75, 0.28, 0.4), (1, 0.7, -0.2, -0.6), (2, 0.45, -0.64, 0.9))  # vom Sack aus
for g, x, y, turn in GIFT_SPOTS:
    x, y = SACK_AT[0] + x, SACK_AT[1] + y
    place(GIFTS[g], (x, y, float(ground(x, y)) - 0.03), (0.04, 0.03, turn))

# ---------------------------------------------------------------- Boden
gx = np.concatenate([np.linspace(-320, -36, 50), np.linspace(-35, 35, 280), np.linspace(36, 320, 50)])
gy = np.concatenate([np.linspace(-90, -47, 22), np.linspace(-46, 34, 320), np.linspace(35, 110, 80), np.linspace(113, 460, 70)])
GX, GY = np.meshgrid(gx, gy)
terrain = Mesh()
idx = np.arange(GX.size).reshape(GX.shape)
terrain.add(np.stack([GX, GY, ground(GX, GY)], -1), np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4))
place(terrain.build("Boden", [SNOW], (0,)))

# Stiefelspuren: Er ist beim Schmücken um sich selbst gelaufen, und zum Schlitten führt eine Spur.
STEP = plain("Spur", (0.42, 0.52, 0.72), 0.95)
steps = Mesh()


def footprint(x, y, turn, size=0.085):
    print_ = Mesh()
    ball(print_, (0, 0, 0), (size, size * 1.7, 0.012), 0, 10)
    rot = np.array([[math.cos(turn), -math.sin(turn), 0], [math.sin(turn), math.cos(turn), 0], [0, 0, 1]])
    steps.add(print_.v[0] @ rot.T + np.array([x, y, float(ground(x, y)) + 0.004]), print_.f)


for k in range(30):
    a = k * 0.47 + 0.3
    r = 0.78 + 0.13 * (k % 2) + 0.1 * math.sin(k * 1.3)
    footprint(r * math.cos(a), r * math.sin(a), a + rng.normal(0, 0.15))
for k in range(9):
    u = k / 8
    x, y = -0.75 - 1.0 * u + 0.11 * (k % 2), 0.55 + 1.2 * u + 0.1 * math.sin(k)
    footprint(x, y, 0.75 + rng.normal(0, 0.1))
place(steps.build("Spuren", [STEP], (0,)))


# ---------------------------------------------------------------- Lichterketten
def calc(n, l, op, *values):
    """Rechenknoten: Zahlen werden eingetragen, Ausgänge verbunden."""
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


def bulb_material(name, color, strength):
    """Birne: leuchtet, sobald der Knoten "Zeit" ihr Attribut "an" erreicht, funkelt danach und lässt ein Lauflicht durch.

    Vorher flackert sie mit dem Knoten "Funke" auf, wenn ihre "gruppe" gerade dran ist (Knoten "Gruppe").
    Funkeln und Lauflicht machen ganze Perioden je Schleife, damit die Schleife nahtlos bleibt.
    """
    mat, n, l, bsdf = material(name)
    bsdf.inputs["Base Color"].default_value = (*(np.array(color) * 0.22), 1)
    bsdf.inputs["Roughness"].default_value = 0.25
    bsdf.inputs["Emission Color"].default_value = (*color, 1)
    on, group = n.new("ShaderNodeAttribute"), n.new("ShaderNodeAttribute")
    on.attribute_name, group.attribute_name = "an", "gruppe"
    values = {}
    for label in ("Zeit", "Phase", "Funke", "Gruppe"):
        values[label] = n.new("ShaderNodeValue")
        values[label].name = label
    time, phase = values["Zeit"].outputs[0], values["Phase"].outputs[0]
    rise = ramp(n, l, calc(n, l, "SUBTRACT", time, on.outputs["Fac"]), 0.0, 0.07)
    twinkle = calc(n, l, "SINE", calc(n, l, "ADD", calc(n, l, "MULTIPLY", on.outputs["Fac"], 977.0), calc(n, l, "MULTIPLY", phase, 3.0)))
    chase = calc(n, l, "SINE", calc(n, l, "SUBTRACT", calc(n, l, "MULTIPLY", on.outputs["Fac"], 55.0), calc(n, l, "MULTIPLY", phase, 2.0)))
    wobble = calc(n, l, "ADD", calc(n, l, "MULTIPLY_ADD", twinkle, 0.18, 0.8), calc(n, l, "MULTIPLY", chase, 0.2))
    spark = calc(n, l, "MULTIPLY", calc(n, l, "COMPARE", group.outputs["Fac"], values["Gruppe"].outputs[0], 0.25), values["Funke"].outputs[0])
    l.new(calc(n, l, "MULTIPLY", calc(n, l, "ADD", calc(n, l, "MULTIPLY", rise, wobble), spark), strength), bsdf.inputs["Emission Strength"])
    return mat


BULBS = [bulb_material("Birne warm", (1.0, 0.56, 0.2), 6.5), bulb_material("Birne eisblau", (0.4, 0.72, 1.0), 6), bulb_material("Birne rot", (1.0, 0.06, 0.04), 9),
         bulb_material("Birne grün", (0.08, 1.0, 0.18), 6.5), bulb_material("Birne gelb", (1.0, 0.36, 0.03), 7.5)]
BULB_MIX = (0.56, 0.17, 0.1, 0.08, 0.09)
WIRE = plain("Kabel", (0.012, 0.045, 0.022), 0.6)
_bulb = Mesh()
ball(_bulb, (0, 0, 0), 1, 0, 8)
BULB_V, BULB_F = _bulb.v[0] * np.array((0.015, 0.015, 0.028)), np.array(_bulb.f)


def frame(direction):
    """Drehmatrix, deren z-Achse in die Richtung zeigt."""
    z = np.asarray(direction, float)
    z = z / np.linalg.norm(z)
    x = np.cross((0, 1, 0), z) if abs(z[1]) < 0.9 else np.cross((1, 0, 0), z)
    x /= np.linalg.norm(x)
    return np.stack([x, np.cross(z, x), z], 1)


def curve(points, steps=8):
    """Weiche Linie durch die Punkte (Catmull-Rom)."""
    pts = np.asarray(points, float)
    ext = np.vstack([2 * pts[0] - pts[1], pts, 2 * pts[-1] - pts[-2]])
    out = []
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = ext[i:i + 4]
        for u in np.linspace(0, 1, steps, endpoint=False):
            out.append(0.5 * (2 * p1 + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u ** 2 + (3 * p1 - p0 - 3 * p2 + p3) * u ** 3))
    return np.array(out + [pts[-1]])


class Chain:
    """Kabel mit Birnen. Sammelt Stränge und baut daraus zwei Netze, die an einem Elternteil hängen können."""

    def __init__(self):
        self.wire, self.bulbs, self.on, self.group = Mesh(), Mesh(), [], []

    def run(self, pts, on, normals=None, group=0, spacing=0.09, spread=0.5):
        """pts: Linienzug. on: Einschaltzeit, eine Zahl oder (Anfang, Ende). normals: wohin die Birnen zeigen, sonst nach oben."""
        pts = np.asarray(pts, float)
        tube(self.wire, pts, [0.0055] * len(pts), 4, 0)
        length = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
        first, last = (on, on) if np.ndim(on) == 0 else on
        for s in np.arange(spacing * rng.uniform(0.3, 0.8), length[-1], spacing):
            p = np.array([np.interp(s, length, pts[:, k]) for k in range(3)])
            if normals is None:
                n = np.array((rng.normal(0, 1), rng.normal(0, 1), abs(rng.normal(0.6, 0.4)) + 0.15))
            else:
                n = np.array([np.interp(s, length, np.asarray(normals)[:, k]) for k in range(3)]) + rng.normal(0, spread, 3)
            n /= np.linalg.norm(n)
            ball(self.wire, p + n * 0.008, 0.0105, 0, 6)
            self.bulbs.add(BULB_V @ frame(n).T + p + n * 0.036, BULB_F, int(rng.choice(5, p=BULB_MIX)))
            self.on += [first + (last - first) * s / length[-1] + rng.uniform(0, 0.004)] * len(BULB_V)
            self.group += [group] * len(BULB_V)

    def build(self, name, parent=None):
        place(self.wire.build(name + " Kabel", [WIRE], (0,)), parent=parent).visible_shadow = False
        me = self.bulbs.build(name, BULBS, tuple(range(len(BULBS))))
        me.attributes.new("an", "FLOAT", "POINT").data.foreach_set("value", self.on)
        me.attributes.new("gruppe", "FLOAT", "POINT").data.foreach_set("value", np.asarray(self.group, float))
        ob = place(me, parent=parent)
        ob.visible_shadow = False
        return ob


# Um den Weihnachtsmann: eine stramm gezogene Schnur um seinen Umriss, von den Stiefeln bis unter den Bart
HULL = claus["hull"]


def outline(z, n=90):
    """Umriss der Figur in der Höhe z, so wie sich eine Schnur darumlegt (konvexe Hülle, gegen den Uhrzeigersinn)."""
    th = np.linspace(0, 2 * math.pi, n, endpoint=False)
    d = np.stack([np.cos(th), np.sin(th)], 1)
    best = np.full(n, 0.03)
    for c, r in HULL:
        k = 1 - ((z - c[2]) / r[2]) ** 2
        if k <= 0.0004:
            continue
        rx, ry = r[0] * math.sqrt(k), r[1] * math.sqrt(k)
        a = (d[:, 0] / rx) ** 2 + (d[:, 1] / ry) ** 2
        b = -2 * (c[0] * d[:, 0] / rx ** 2 + c[1] * d[:, 1] / ry ** 2)
        disc = b * b - 4 * a * ((c[0] / rx) ** 2 + (c[1] / ry) ** 2 - 1)
        best = np.maximum(best, np.where(disc >= 0, (-b + np.sqrt(np.maximum(disc, 0))) / (2 * a), 0))
    pts = d * best[:, None]
    order = np.lexsort((pts[:, 1], pts[:, 0]))

    def half(seq):
        out = []
        for i in seq:
            while len(out) >= 2:
                u, v = pts[out[-1]] - pts[out[-2]], pts[i] - pts[out[-2]]
                if u[0] * v[1] - u[1] * v[0] > 0:
                    break
                out.pop()
            out.append(i)
        return out

    lower, upper = half(order), half(order[::-1])
    return pts[lower[:-1] + upper[:-1]]


def taut(z, th):
    """Abstand der gespannten Schnur von der Hochachse, in Höhe z und Richtung th."""
    a = outline(z)
    e = np.roll(a, -1, 0) - a
    d = (math.cos(th), math.sin(th))
    den = d[0] * e[:, 1] - d[1] * e[:, 0]
    den = np.where(np.abs(den) < 1e-9, 1e-9, den)
    t = (a[:, 0] * e[:, 1] - a[:, 1] * e[:, 0]) / den
    s = (a[:, 0] * d[1] - a[:, 1] * d[0]) / den
    ok = (s >= -1e-6) & (s <= 1 + 1e-6) & (t > 0)
    return float(t[ok].max()) if ok.any() else 0.05


def wrap(knots, seed, slack=0.013, wobble=0.026, step=3.0, tilt=None):
    """Wickelt eine Schnur um die Figur. knots: (Umdrehung, Höhe), Umdrehung 0 liegt vorn, x,5 im Rücken.

    Mit tilt (Hub, Richtung des höchsten Punkts) liegt die Schnur schräg wie eine Schärpe.
    """
    turns = np.arange(knots[0][0], knots[-1][0] + 1e-6, step / 360)
    pts, normals = [], []
    for u in turns:
        th = -math.pi / 2 + 2 * math.pi * u
        z = float(np.interp(u, [k[0] for k in knots], [k[1] for k in knots])) + wobble * math.sin(2.3 * th + seed) + 0.4 * wobble * math.sin(5.7 * th + 2 * seed)
        if tilt:
            z += tilt[0] * math.cos(th - tilt[1])
        r = taut(z, th) + slack * (1 + 0.7 * math.sin(5.1 * th + seed * 2))
        pts.append((r * math.cos(th), r * math.sin(th), z))
        normals.append((math.cos(th), math.sin(th), -0.15))
    return np.array(pts), np.array(normals), turns


TURNS = 12.3  # so oft läuft die Kette um ihn herum
wave_at = lambda turn: 0.3 + 0.62 * turn / TURNS  # wann die Lichtwelle dort ankommt (0 bis 1)

# Beine: hängt an der Figur selbst
legs_chain = Chain()
pts, normals, turns = wrap([(0.0, 0.1), (1.0, 0.2), (2.0, 0.34), (3.0, 0.5), (3.5, 0.585)], 1)
legs_chain.run(pts, (wave_at(0), wave_at(3.5)), normals, np.where((turns > 1.0) & (turns < 2.6), 3, 0).max())
legs_chain.build("Kette Beine", claus["root"])

# Bauch, Brust mit den Oberarmen und Hals: hängt am Oberkörper und zappelt mit
UP_Z = claus["up"].location.z
body_chain = Chain()
for knots, seed, group in (([(3.5, 0.6), (4.5, 0.71), (5.5, 0.8), (6.3, 0.85)], 2, 1), ([(6.3, 0.85), (6.7, 1.1), (7.5, 1.16), (8.5, 1.22)], 3, 2),
                           ([(8.5, 1.22), (9.5, 1.3)], 4, 0)):
    pts, normals, turns = wrap(knots, seed)
    body_chain.run(pts - UP * UP_Z, (wave_at(turns[0]), wave_at(turns[-1])), normals, group)
# zwei Schärpen quer über Brust und Rücken, je über eine Schulter
for start, height, tilt, seed in ((6.5, 1.0, (0.3, 0.3), 6), (7.5, 1.01, (0.27, math.pi - 0.4), 7)):
    pts, normals, turns = wrap([(start, height), (start + 1.0, height)], seed, wobble=0.012, tilt=tilt)
    body_chain.run(pts - UP * UP_Z, (wave_at(turns[0]), wave_at(turns[-1]) + 0.03), normals, 2)
# eine lose Schlaufe, die vom Bauch bis ans Knie hängt
loop_ = curve([(0.2, -0.4, 0.26), (0.3, -0.42, 0.05), (0.26, -0.36, -0.2), (0.1, -0.33, -0.3), (-0.06, -0.36, -0.18), (-0.12, -0.42, 0.08), (-0.05, -0.41, 0.24)], 8)
body_chain.run(loop_, (wave_at(4.2), wave_at(4.6)), np.tile((0, -1, -0.2), (len(loop_), 1)), 1)
body_chain.build("Kette Leib", claus["up"])

# Mütze: hängt am Kopf, das letzte Stück am Zipfel. Die letzte Birne sitzt an der Bommel.
HEAD_Z = UP_Z + claus["head"].location.z
hat_chain = Chain()
pts, normals, turns = wrap([(10.5, 1.725), (11.3, 1.76), (12.0, 1.84), (12.3, 1.9)], 5, slack=0.01, wobble=0.008)
hat_chain.run(pts - UP * HEAD_Z, (wave_at(10.5), wave_at(12.3)), normals, 0, spacing=0.075)
hat_chain.build("Kette Mütze", claus["head"])
tip_chain = Chain()
line = np.array([np.asarray(c) + (0, -0.25 * r, 0.95 * r + 0.012) for c, r in claus["hat_line"]] + [np.asarray(claus["bobble"]) + (0.02, -0.03, 0.085)])
tip_chain.run(curve(line, 5), (0.94, 1.0), np.tile((0, -0.4, 1.0), (len(line) * 5 - 4, 1)), 0, spacing=0.07, spread=0.3)
tip_chain.build("Kette Zipfel", claus["hat_tip"])

# Unterarme: so stehen sie am Ende beim Schulterzucken, dafür sind die Schlaufen gehängt
ARM_SHRUG = (-2.0, 1.35)  # Unterarm gehoben und nach außen gedreht: Hände seitlich auf Brusthöhe
for arm, sx in zip(claus["arms"], (-1, 1)):
    arm["elbow"].rotation_euler = (ARM_SHRUG[0], 0, sx * ARM_SHRUG[1])
bpy.context.view_layer.update()
for arm, sx in zip(claus["arms"], (-1, 1)):
    to_arm = np.array(arm["elbow"].matrix_world.inverted())
    elbow = np.array(arm["elbow"].matrix_world.translation)
    hand = np.array(arm["hand"].matrix_world.translation)
    c = elbow + (hand - elbow) * (0.62 if sx < 0 else 0.5) + UP * 0.115
    drape = curve([c + (sx * 0.02, -0.1, -0.5 if sx < 0 else -0.34), c + (0, -0.125, -0.3), c + (0, -0.105, -0.08), c, c + (0, 0.11, -0.09), c + (sx * 0.02, 0.125, -0.26),
                   c + (sx * 0.05, 0.1, -0.44 if sx > 0 else -0.3)], 7)
    local = drape @ to_arm[:3, :3].T + to_arm[:3, 3]
    drape_chain = Chain()
    drape_chain.run(local, (wave_at(7.0), wave_at(7.6)), None, 2, spacing=0.08)
    drape_chain.build("Kette Arm", arm["elbow"])

# Am Boden: vom Schlitten zu seinen Füßen, von dort nach rechts um den Sack und in Schlingen über die Lichtung
BOX_Y = DEER_B_Y - 0.04  # Der Schaltkasten sitzt vor dem hinteren Rentier auf dem Rand
plug = sled_world((RIM_X - 0.06, BOX_Y, 0))
ground_chain = Chain()


def on_snow(points, lift=0.02):
    line = curve(points, 9)
    return np.stack([line[:, 0], line[:, 1], ground(line[:, 0], line[:, 1]) + lift], -1)


c_, s_ = math.cos(SANTA_TURN), math.sin(SANTA_TURN)
feet = lambda x, y: (x * c_ - y * s_, x * s_ + y * c_)  # Punkt bei seinen Füßen
G1 = [tuple(plug[:2] + (0.03, -0.12)), tuple(plug[:2] + (0.3, -0.45)), (-1.35, 1.15), (-1.0, 0.85), (-0.62, 1.05), (-0.42, 0.62), (-0.86, 0.26), (-0.7, -0.26), feet(-0.1, -0.33)]
ground_chain.run(on_snow(G1), (0.06, 0.3), None, 3)
G2 = [feet(0.2, -0.3), (0.62, -0.6), (0.95, -0.38), (0.6, -0.12), (0.9, -0.2), (1.35, -0.2), (1.75, -0.02), (2.2, 0.3), (2.62, -0.1), (3.2, -0.62), (3.95, -0.3), (4.6, -0.82),
      (5.4, -0.5), (6.3, -0.95), (7.4, -0.6)]
ground_chain.run(on_snow(G2), (0.32, 0.95))
G3 = [feet(-0.28, -0.3), (-0.85, -0.86), (-1.5, -0.62), (-2.05, -1.15), (-2.8, -0.85), (-3.6, -1.3), (-4.6, -1.0)]
ground_chain.run(on_snow(G3), (0.32, 0.8))
G4 = [(-0.45, -0.62), (0.0, -1.02), (0.52, -0.8), (0.3, -0.52), (-0.05, -0.72), (-0.2, -1.2), (0.5, -1.45), (1.4, -1.1)]
ground_chain.run(on_snow(G4), (0.36, 0.6))
ground_chain.build("Kette Boden")

# Am Schlitten: Tannengirlande mit Lichtern in Bögen an der Seitenwand, Schaltkasten mit rotem Knopf, Kabel hinab in den Schnee
sled_chain = Chain()
garland = Mesh()
ys = np.linspace(-1.12, 1.18, 70)
swag = np.array([(RIM_X - 0.055, y, rim_height(y) - 0.07 - 0.13 * abs(math.sin(math.pi * (y + 1.12) / 0.46))) for y in ys])
tube(garland, swag, [0.04] * len(swag), 7, 0, ridges=0.5, seed=3)
BOW = plain("Schleife", (0.6, 0.03, 0.05), 0.5, sheen=0.4)
for y in np.arange(-1.12, 1.19, 0.46):
    at = np.array((RIM_X - 0.1, y, rim_height(y) - 0.06))
    for side in (-1, 1):
        part = Mesh()
        ball(part, (0, 0, 0), (0.022, 0.075, 0.045), 0, 10)
        garland.add(part.v[0] @ np.array(Matrix.Rotation(side * 0.45, 3, "X")).T + at + (0, side * 0.065, 0.02), part.f, 1)
    ball(garland, at, 0.03, 1, 8)
place(garland.build("Girlande", [NEEDLE_HERO, BOW], (1,)), parent=sled["root"])
sled_chain.run(swag + (-0.04, 0, 0.01), (0.0, 0.07), np.tile((-1, 0, -0.5), (len(swag), 1)), 0, spacing=0.085)
BOX_Z = rim_height(BOX_Y) + 0.045
cable = curve([(RIM_X - 0.04, BOX_Y, BOX_Z), (RIM_X - 0.1, BOX_Y - 0.03, BOX_Z - 0.3), (RIM_X - 0.09, BOX_Y - 0.02, 0.3), (RIM_X - 0.07, BOX_Y, 0.03)], 6)
sled_chain.run(cable, (0.0, 0.06), np.tile((-1, 0, 0), (len(cable), 1)), 0, spacing=0.12)
sled_chain.build("Kette Schlitten", sled["root"])
BUTTON = plain("Knopf", (0.8, 0.03, 0.03), 0.3)
BUTTON_GLOW = BUTTON.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
BUTTON.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1.0, 0.12, 0.06, 1)
box = Mesh()
box.add(np.array([(x, y, z) for x in (-0.075, 0.075) for y in (-0.085, 0.085) for z in (0, 0.07)]), CUBE, 0)
place(box.build("Schaltkasten", [GOLD], ()), (RIM_X + 0.02, BOX_Y, BOX_Z - 0.01), parent=sled["root"])
knob = Mesh()
ball(knob, (0, 0, 0), (0.05, 0.05, 0.032), 0, 14)
button = place(knob.build("Knopf", [BUTTON], (0,)), (RIM_X + 0.02, BOX_Y, BOX_Z + 0.065), parent=sled["root"])
BUTTON_Z = button.location.z

# Das hintere Rentier trägt ein Stück Kette im Geweih. Es leuchtet als Allerletztes auf, wenn die beiden kichern.
antler_chain = Chain()
for line in deer_b["antler_lines"]:
    if len(line) > 3:
        antler_chain.run(curve(line, 5) + (0, -0.02, 0.012), (1.07, 1.13), None, 0, spacing=0.1, spread=0.3)
antler_chain.build("Kette Geweih", deer_b["head"])

# Lampen: Die Birnen selbst beleuchten nichts, also stehen warme Lichter an der Kette. (Lampe, Stärke, Einschaltzeit)
chain_lamps = []
LAMP_POWER = 0.43


def chain_lamp(loc, energy, on, radius=0.25, shadow=False, color=(1.0, 0.58, 0.24), parent=None, reach=0):
    light = lamp(loc, 0, color, radius, reach)
    energy *= LAMP_POWER
    light.data.use_shadow = shadow
    light.parent = parent
    chain_lamps.append((light, energy, on))
    return light


z0 = float(ground(0, 0))
chain_lamp(tuple(sled_world((RIM_X - 0.7, 0.1, 1.2))), 38, 0.03, 0.5)
chain_lamp(tuple(sled_world((RIM_X - 0.5, -1.2, 0.9))), 16, 0.04, 0.4)
chain_lamp((-1.2, 1.2, z0 + 0.35), 12, 0.18, 0.3)
chain_lamp((-0.25, -0.95, z0 + 0.4), 22, 0.4, 0.35, True)
chain_lamp((0.75, -0.85, z0 + 1.05), 25, 0.62, 0.4, True)
chain_lamp((-0.85, -0.8, z0 + 1.2), 20, 0.7, 0.4)
chain_lamp((0.1, -1.0, z0 + 1.7), 9, 0.9, 0.3)
chain_lamp((0.1, 0.9, z0 + 1.3), 30, 0.75, 0.5)
chain_lamp((SACK_AT[0] + 0.1, SACK_AT[1] - 1.1, z0 + 0.55), 16, 0.45, 0.3)
chain_lamp((2.7, -0.3, z0 + 0.3), 12, 0.6, 0.3)
chain_lamp((4.3, -0.6, z0 + 0.3), 12, 0.75, 0.3)
chain_lamp((6.2, -0.8, z0 + 0.3), 10, 0.9, 0.3)
chain_lamp((-2.0, -1.0, z0 + 0.3), 12, 0.5, 0.3)
chain_lamp((-3.6, -1.2, z0 + 0.3), 10, 0.72, 0.3)
chain_lamp((0, -0.1, 0.5), 5, 1.1, 0.2, parent=deer_b["head"], reach=4)
# An der Bommel blitzt es kurz auf, wenn die Welle oben ankommt
bobble_lamp = lamp(tuple(np.asarray(claus["bobble"]) + (0.03, -0.12, 0.05)), 0, (1.0, 0.7, 0.4), 0.08)
bobble_lamp.parent = claus["hat_tip"]
bobble_lamp.data.use_shadow = False

# ---------------------------------------------------------------- Wald
far_firs = [fir(10, 15, 9, 7, 0, 0.75, seed=i).build(f"Tanne fern {i}", [NEEDLE, SNOW, BARK], (1, 2)) for i in range(4)]
near_firs = [fir(10, 24, 11, 13, 9, 0.8, seed=20 + i).build(f"Tanne nah {i}", [NEEDLE, SNOW, BARK], (1, 2)) for i in range(4)]
# Dichter benadelt für die Tannen, an denen die Kamera am Anfang dicht vorbeigleitet. Sie stehen im Startbild der Karte.
hero_firs = [fir(10, 26, 13, 19, 17, 0.7, seed=40 + i).build(f"Tanne vorn {i}", [NEEDLE, SNOW, BARK], (1, 2)) for i in range(2)]
MOON_DIR = toward(MOON_AZ, MOON_EL)


def blocks_camera(x, y, size):
    """Ragt eine Tanne dieser Größe in die Flugbahn?"""
    # Am Anfang des Flugs steht das Startbild der Karte: dort halten die Tannen mehr Abstand, sonst füllt eine den Bildrand.
    near = np.hypot(PATH[:, 0] - x, PATH[:, 1] - y) < 3.4 * size + 1.3 + 4.2 * smooth(-15, -23, PATH[:, 1])
    return bool(np.any(near & (PATH[:, 2] < float(ground(x, y)) + 12.5 * size + 1.2)))


def open_land(x, y, size):
    """Die Lichtung und eine Schneise zum Mond hin bleiben frei."""
    reach = 3.4 * size
    if math.hypot(x - GLADE[0], (y - GLADE[1]) * 1.15) < 8.6 + reach:
        return True
    if y < 0 and abs(x - float(path_x(y))) < 3.0 + reach and y > -14:
        return True
    dx, dy = x - END.x, y - END.y
    dist = math.hypot(dx, dy)
    off = abs((math.degrees(math.atan2(dx, dy)) - MOON_AZ + 180) % 360 - 180)
    return dy > 0 and dist < 190 and off < 6.5 + math.degrees(reach / dist)


spots, cells = [], {}
for _ in range(52000):
    x, y = rng.uniform(-190, 190), rng.uniform(-75, 420)
    size = rng.uniform(0.75, 1.5) * (1.0 if rng.random() > 0.2 else 0.5)
    if open_land(x, y, size) or blocks_camera(x, y, size):
        continue
    if (abs(x) > 110 or y > 200) and rng.random() < 0.5:
        continue
    gap = 2.7 if math.hypot(x, y) < 60 else 3.6 if y < 110 else 5.5
    c = (int(x // 6), int(y // 6))
    if any(math.hypot(x - a, y - b) < gap for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b in cells.get((c[0] + i, c[1] + j), [])):
        continue
    cells.setdefault(c, []).append((x, y))
    spots.append((x, y, size))
for x, y, size in spots:
    close = (abs(x - path_x(y)) < 14 and -50 < y < 0) or math.hypot(x - GLADE[0], y - GLADE[1]) < 26
    front = y < -8 and abs(x - path_x(y)) < 12
    place(random.choice(hero_firs if front else near_firs if close else far_firs), (x, y, float(ground(x, y)) - 0.25),
          (rng.normal(0, 0.025), rng.normal(0, 0.025), rng.uniform(0, 6.28)), (size * 0.92, size * 0.92, size * rng.uniform(0.95, 1.25)))
print("Tannen:", len(spots))
# Jungwuchs am Rand der Lichtung
for _ in range(90):
    a, r = rng.uniform(0, 2 * math.pi), rng.uniform(6.6, 9.5)
    x, y = GLADE[0] + r * math.cos(a), GLADE[1] + r * math.sin(a) / 1.15
    if (y < 0 and abs(x - float(path_x(y))) < 2.2) or open_land(x, y, 0) and r > 8.6:
        continue
    place(random.choice(near_firs), (x, y, float(ground(x, y)) - 0.05), (0, 0, rng.uniform(0, 6.28)), rng.uniform(0.07, 0.24))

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
face.inputs[6].default_value, face.inputs[7].default_value = (0.92, 0.9, 0.82, 1), (0.42, 0.44, 0.48, 1)
ml.new(face.outputs[2], mb.inputs["Emission Color"])
mb.inputs["Emission Strength"].default_value = 2.1
orb = Mesh()
ball(orb, (0, 0, 0), 1, 0, 64)
MOON_AT = END + MOON_DIR * 2000
moon_ob = place(orb.build("Mond", [MOON], (0,)), tuple(MOON_AT), (0.4, 0.2, 1.1), 2000 * math.tan(math.radians(2.7)))
moon_ob.visible_shadow = False

stars = Mesh()
count = 0
while count < 1900:
    way = toward(rng.uniform(-80, 80), math.degrees(math.asin(rng.uniform(math.sin(math.radians(2)), math.sin(math.radians(60))))))
    if way.angle(MOON_DIR) < math.radians(5.5):
        continue
    count += 1
    size = 0.5 + 1.9 * rng.random() ** 6
    ball(stars, END + way * 1800, size, 0, 5)
    if rng.random() < 0.013:  # einzelne Sterne funkeln mit vier Strahlen
        size = rng.uniform(1.6, 2.4)
        right = Vector((way.y, -way.x, 0)).normalized()
        for arm_ in (right, way.cross(right)):
            c, a, b = np.array(END + way * 1800), np.array(arm_) * size * 5.5, np.array(way.cross(arm_)) * size * 0.22
            stars.add([c - a, c - b, c + a, c + b], [[0, 1, 2, 3]], 0)
place(stars.build("Sterne", [plain("Stern", (0.9, 0.93, 1.0), 1, 0, 7)], (0,))).visible_shadow = False

# ---------------------------------------------------------------- Licht, Himmel und Dunst
world = bpy.data.worlds.new("Nacht")
scene.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
tc, sp = wn.new("ShaderNodeTexCoord"), wn.new("ShaderNodeSeparateXYZ")
wl.new(tc.outputs["Generated"], sp.inputs[0])
night = wn.new("ShaderNodeValToRGB")
night.color_ramp.elements[0].position, night.color_ramp.elements[0].color = 0.0, (0.06, 0.13, 0.34, 1)
night.color_ramp.elements[1].position, night.color_ramp.elements[1].color = 1.0, (0.003, 0.007, 0.04, 1)
for pos, col in ((0.14, (0.022, 0.055, 0.19, 1)), (0.45, (0.008, 0.02, 0.09, 1))):
    night.color_ramp.elements.new(pos).color = col
wl.new(sp.outputs["Z"], night.inputs[0])
dot = wn.new("ShaderNodeVectorMath")  # Hof um den Mond
dot.operation = "DOT_PRODUCT"
dot.inputs[1].default_value = tuple(MOON_DIR)
wl.new(tc.outputs["Generated"], dot.inputs[0])
halo = wn.new("ShaderNodeMix")
halo.data_type, halo.blend_type = "RGBA", "ADD"
wl.new(calc(wn, wl, "POWER", ramp(wn, wl, dot.outputs["Value"], 0.9, 1.0, "LINEAR"), 5.0), halo.inputs[0])
wl.new(night.outputs[0], halo.inputs[6])
halo.inputs[7].default_value = (0.16, 0.25, 0.5, 1)
wl.new(halo.outputs[2], wn["Background"].inputs[0])
wn["Background"].inputs[1].default_value = 0.36

# Mondlicht von links hinten: Es zeichnet die Umrisse nach und wirft lange Schatten zur Kamera
moon_data = bpy.data.lights.new("Mondlicht", "SUN")
moon_data.color, moon_data.angle, moon_data.energy = (0.6, 0.75, 1.0), 0.03, 1.9
moon_data.volume_factor = 0.35
moonlight = bpy.data.objects.new("Mondlicht", moon_data)
moonlight.rotation_euler = (-toward(MOON_AZ - 8, 24)).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(moonlight)
fill_data = bpy.data.lights.new("Himmelslicht", "SUN")
fill_data.color, fill_data.angle, fill_data.energy, fill_data.use_shadow = (0.4, 0.56, 1.0), 0.4, 0.3, False
fill = bpy.data.objects.new("Himmelslicht", fill_data)
fill.rotation_euler = Vector((0.3, 1, -0.8)).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(fill)

fog = Mesh()
fog.add(np.array([(x, y, z) for x in (-330, 330) for y in (-95, 470) for z in (-8, 70)], float), CUBE)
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
layer.inputs["From Min"].default_value, layer.inputs["From Max"].default_value = 30, -2
layer.inputs["To Min"].default_value, layer.inputs["To Max"].default_value = 0.0002, 0.0048
gl.new(sepf.outputs["Z"], layer.inputs[0])
clouds = gn.new("ShaderNodeTexNoise")
clouds.inputs["Scale"].default_value, clouds.inputs["Detail"].default_value = 0.04, 3
gl.new(geo.outputs["Position"], clouds.inputs["Vector"])
patch = gn.new("ShaderNodeMapRange")
patch.inputs["From Min"].default_value, patch.inputs["From Max"].default_value = 0.38, 0.7
patch.inputs["To Min"].default_value, patch.inputs["To Max"].default_value = 0.45, 1.8
gl.new(clouds.outputs["Fac"], patch.inputs[0])
gl.new(calc(gn, gl, "MULTIPLY", layer.outputs[0], patch.outputs[0]), vol.inputs["Density"])
place(fog.build("Dunst", [FOG])).display_type = "WIRE"

# Schneeflocken im Flugraum, sie lösen sich auf, bevor die Kamera steht
FLAKE, fn, fl, fb = material("Flocke")
fb.inputs["Base Color"].default_value = fb.inputs["Emission Color"].default_value = (0.85, 0.9, 1, 1)
fb.inputs["Emission Strength"].default_value = 0.5
seen = fn.new("ShaderNodeValue")
seen.name = "Sicht"
fl.new(seen.outputs[0], fb.inputs["Alpha"])
speck = Mesh()
ball(speck, (0, 0, 0), 1, 0, 5)
points = []
for _ in range(5200):
    y = rng.uniform(-46, 6)
    x = float(path_x(min(y, END.y))) + rng.normal(0, 7)
    if y > END.y - 2 and math.hypot(x, y) < 3:
        continue
    points.append((x, y, rng.uniform(0.3, 12)))
flakes = Mesh()
flakes.add((speck.v[0][None] * rng.uniform(0.007, 0.02, (len(points), 1, 1)) + np.array(points)[:, None]).reshape(-1, 3),
           (np.array(speck.f)[None] + (np.arange(len(points)) * len(speck.v[0]))[:, None, None]).reshape(-1, 4))
flake_ob = place(flakes.build("Flocken", [FLAKE]))
flake_ob.visible_shadow = False

# ---------------------------------------------------------------- Kamera und Ablauf
cam, cam_data = camera()
cam_data.clip_start, cam_data.clip_end = 0.1, 2600
AIM_START = Vector((0.2, 0.5, 1.7))


def bump(f, a, b, c, d):
    """Steigt von a bis b auf 1 und fällt von c bis d wieder auf 0."""
    return float(smooth(a, b, f) * (1 - smooth(c, d, f)))


def turn(ob, x=0.0, y=0.0, z=0.0, f=0, home=(0, 0, 0)):
    ob.rotation_euler = (home[0] + x, home[1] + y, home[2] + z)
    key(ob, "rotation_euler", f)


def animate_santa(f, phase, lit):
    t = f / FPS
    struggle = 1 - float(smooth(CLICK - 5, CLICK + 5, f))  # zappelt, bis es Klick macht
    watch = bump(f, CLICK + 4, CLICK + 16, SHRUG - 8, SHRUG + 2)  # staunt der Welle nach
    shrug = float(smooth(SHRUG - 2, SHRUG + 10, f))
    hop = math.exp(-((f - SHRUG - 5) / 5.0) ** 2)
    # Oberkörper: dreht und windet sich in der Kette, später atmet er nur noch
    claus["up"].rotation_euler = (struggle * 0.035 * math.sin(t * 6.1), struggle * 0.05 * math.sin(t * 4.4 + 2), struggle * (0.13 * math.sin(t * 5.2) + 0.06 * math.sin(t * 8.3 + 1)))
    claus["up"].location.z = UP_Z + 0.02 * hop + 0.004 * math.sin(phase) * shrug
    key(claus["up"], "rotation_euler", f), key(claus["up"], "location", f)
    # Kopf: sucht den Fehler, folgt dem Licht von den Stiefeln bis zur Bommel, dann der Blick zu uns, den Kopf schief gelegt
    climb = float(smooth(CLICK + 8, CLICK + WAVE, f))
    turn(claus["head"],
         struggle * (0.3 + 0.12 * math.sin(t * 3.1)) + watch * (0.45 - 0.75 * climb) + shrug * (0.03 + 0.012 * math.sin(phase)),
         shrug * (0.13 + 0.02 * math.sin(phase + 1)) + watch * 0.1 * climb,
         struggle * 0.4 * math.sin(t * 2.3 + 0.5) + watch * 0.25 * climb + shrug * 0.03 * math.sin(phase), f)
    for brow in claus["brows"]:
        brow.location.z = 0.238 + 0.016 * shrug + 0.01 * watch
        key(brow, "location", f)
    # Unterarme: rudern, erstarren beim Klick, heben sich zum Schulterzucken
    for i, (arm, sx) in enumerate(zip(claus["arms"], (-1, 1))):
        row = struggle * math.sin(t * 7.0 + i * 2.4)
        lift = -1.2 + 0.3 * row + (ARM_SHRUG[0] + 1.2) * shrug - 0.12 * hop + 0.025 * math.sin(phase * 2 + i) * shrug
        out = 0.5 + 0.3 * struggle * math.sin(t * 5.5 + i * 1.7) + (ARM_SHRUG[1] - 0.5) * shrug
        turn(arm["elbow"], lift, 0, sx * out, f)
        turn(arm["hand"], 0, sx * 1.2 * shrug, 0, f)
    # Zipfel mit Bommel: schlenkert, zuckt, wenn die Bommel aufleuchtet, und pendelt aus
    jolt = math.exp(-max(f - (CLICK + WAVE), 0) / 14.0) * math.sin((f - CLICK - WAVE) * 0.55) * (f >= CLICK + WAVE) * (1 - float(smooth(FILM - 30, FILM - 4, f)))
    turn(claus["hat_tip"], 0, struggle * 0.28 * math.sin(t * 5.2 + 1) + 0.22 * jolt + 0.05 * math.sin(phase) * shrug, struggle * 0.15 * math.sin(t * 4.1), f)


def animate_deer(f, phase, lit):
    t = f / FPS
    ask, answer = bump(f, ASK - 6, ASK + 3, ANSWER + 12, ANSWER + 20), bump(f, ANSWER - 6, ANSWER + 2, ANSWER + 12, ANSWER + 19)
    press = bump(f, CLICK - 9, CLICK - 1, CLICK + 2, CLICK + 13)  # das hintere drückt mit der Nase den Knopf
    climb = float(smooth(CLICK + 12, CLICK + WAVE, f))
    watch = bump(f, CLICK + 10, CLICK + 20, SHRUG - 2, SHRUG + 8)
    giggle = float(smooth(SHRUG - 1, SHRUG + 7, f))
    for i, (deer, side) in enumerate(((deer_a, 1), (deer_b, -1))):
        home = deer["home"]
        nod = math.exp(-((f - ANSWER - 6) / 3.0) ** 2) if i == 1 else 0.0
        # Kichern: schnelles Wippen in Schüben, zwei Schübe je Schleife, die beiden leicht versetzt
        burst = max(0.0, math.sin(phase * 2 + i * 1.1)) ** 2 if f >= FILM else 0.6 + 0.4 * math.sin((f - SHRUG) * 0.35 + i)
        shake = giggle * burst * math.sin(phase * 16 + i * 2) if f >= FILM else giggle * burst * math.sin((f - SHRUG) * 1.65 + i * 2)
        if f < FILM:  # zum Ende des Films in die Bewegung der Schleife überblenden
            w = float(smooth(FILM - 14, FILM, f))
            shake = shake * (1 - w) + w * giggle * max(0.0, math.sin(phase * 2 + i * 1.1)) ** 2 * math.sin(phase * 16 + i * 2)
        idle = 0.03 * math.sin(phase + i * 2)  # ganze Perioden je Schleife, wie alles, was nach dem Film weiterläuft
        look_other = -(ask if i == 0 else answer) * side  # das vordere dreht sich nach rechts zum hinteren, das hintere nach links
        down = press if i == 1 else 0.0
        turn(deer["neck"], idle + 1.05 * down - 0.2 * watch * climb + 0.1 * nod + 0.05 * shake + 0.06 * giggle, 0, 0.3 * look_other + 0.16 * giggle * side * math.sin(phase), f, home["neck"])
        turn(deer["head"], 0.1 + 0.75 * down - 0.12 * watch * climb + 0.25 * nod + 0.09 * shake - 0.12 * giggle, 0.1 * giggle * side,
             0.21 * (1 - (ask if i == 0 else answer)) * (1 - down) + 0.42 * look_other + (0.5 * press if i == 0 else 0) + 0.2 * giggle * side * math.sin(phase), f, home["head"])
        deer["body"].location = (home["body"][0], home["body"][1], home["body"][2] + 0.012 * shake - 0.03 * down)
        key(deer["body"], "location", f)
        turn(deer["jaw"], 0.05 + giggle * (0.2 + 0.16 * abs(shake)) + 0.12 * (ask if i == 0 else answer), 0, 0, f)
        blink = math.exp(-(((f + i * 37) % 96 - 48) / 2.2) ** 2) if f < SHRUG else 0.0
        for lid, eye, sx in zip(deer["lids"], deer["eyes"], (-1, 1)):
            turn(lid, -0.5 + 1.9 * blink + 0.95 * giggle, 0, sx * 0.42, f)
        twitch = math.exp(-(((f + i * 53) % 120 - 70) / 4.0) ** 2)
        for ear, sx in zip(deer["ears"], (-1, 1)):
            turn(ear, 0, sx * (1.0 - 0.3 * twitch * (sx == side) - 0.12 * giggle), 0.25 * twitch * (sx == side), f)
        turn(deer["tail"], 0, 0, 0.3 * math.sin(phase * 6 + i) * giggle, f)
    button.location.z = BUTTON_Z - 0.02 * float(smooth(CLICK - 2, CLICK, f))
    key(button, "location", f)
    BUTTON_GLOW.default_value = 0.4 + 7 * float(smooth(CLICK, CLICK + 3, f))
    key(BUTTON_GLOW, "default_value", f)


wanted = {int(x) + d for x in opt.frames.split(",") for d in (-1, 0, 1)} if opt.frames else None
prev = None
for f in range(FILM + LOOP + 2):  # ein Bild über das Ende hinaus, damit die Bewegungsunschärfe im letzten Bild stimmt
    if wanted is not None and f not in wanted:
        continue
    t = 1 - (1 - min(f / FLIGHT, 1)) ** 1.8  # gleitet schnell los und kommt weich zum Stehen
    pos = Vector(spline(KEYS, t))
    look = AIM_START.lerp(AIM_END, float(smooth(0.35, 1.0, t)))
    quat = (look - pos).to_track_quat("-Z", "Y")
    e = quat.to_euler("XYZ", prev) if prev else quat.to_euler()
    prev = e
    cam.location, cam.rotation_euler = pos, e
    cam_data.lens = LENS - 5 * (1 - float(smooth(0.2, 1, t)))
    key(cam, "location", f), key(cam, "rotation_euler", f), key(cam_data, "lens", f)

    phase = 2 * math.pi * (f - FILM) / LOOP
    lit = min(max((f - CLICK) / WAVE, -0.2), 1.3)
    spark, which = 0.0, 0
    for start, group in SPUTTER:  # Wackelkontakt: fünf Bilder unruhiges Aufblitzen
        if 0 <= f - start < 5:
            spark, which = (1.0, 0.25, 0.85, 0.1, 0.5)[f - start], group
    for mat in BULBS:
        n = mat.node_tree.nodes
        for label, value in (("Zeit", lit), ("Phase", phase), ("Funke", spark), ("Gruppe", which)):
            n[label].outputs[0].default_value = value
            key(n[label].outputs[0], "default_value", f)
    for i, (light, energy, on) in enumerate(chain_lamps):
        flash = 0.12 * spark if on in (0.4, 0.62, 0.7) else 0.0
        light.data.energy = energy * (float(smooth(on, on + 0.12, lit)) * (1 + 0.06 * math.sin(phase * 2 + i * 1.7) + 0.04 * math.sin(phase * 3 + i)) + flash)
        key(light.data, "energy", f)
    top = f - (CLICK + WAVE)
    bobble_lamp.data.energy = (3 + 34 * math.exp(-top / 5.0)) * float(smooth(-2, 1, top)) if top > -3 else 0.0
    key(bobble_lamp.data, "energy", f)
    animate_santa(f, phase, lit)
    animate_deer(f, phase, lit)

    flake_ob.location.z = -0.02 * f
    key(flake_ob, "location", f)
    seen.outputs[0].default_value = 1 - float(smooth(FLIGHT - 70, FLIGHT - 30, f))
    key(seen.outputs[0], "default_value", f)

render(exposure=0.7, fog_end=470)

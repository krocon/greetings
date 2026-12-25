"""Baut und rendert den Kartenfilm "Schafspelz": Flug über eine Schafweide am Meer, in der Herde steckt der Osterhase.

Ein kleines Suchspiel ohne Schrift: Eine Spur bunter Eier führt zur Herde, zwei Küken suchen den Osterhasen.
Eines der Schafe ist keins. Es sitzt verdächtig aufrecht, trägt einen Wollmantel und hält sich eine Schafsmaske
vors Gesicht. Bei 8,6 und 9,0 s schnellen die Ohren hoch, bei 9,6 s nimmt der Hase die Maske weg und hält ein Ei hoch.
Die Zeiten teilt sich die Szene mit dem Stück tools/card-music/schafspelz.mjs, beide Seiten nur gemeinsam ändern.

Alle Formen sind eigene aus Code. Aufruf und Bausteine siehe bausteine.py. Maßstab: eine Einheit ist ein Meter,
Eier, Küken und Blumen sind wie im Bilderbuch zu groß geraten.
SCHAF_ENTWURF=1 baut weniger Gras und Blumen, SCHAF_BLICK="x,y,z,zielx,ziely,zielz,brennweite" ersetzt die Kamera.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bausteine import *  # noqa: E402,F403  bringt auch bpy, math, np und Vector mit

rng = np.random.default_rng(11)
tall = opt.format == "tall"
UP = np.array([0, 0, 1.0])
DRAFT = bool(os.environ.get("SCHAF_ENTWURF"))

# ---------------------------------------------------------------- Ablauf (Bilder bei 30 je Sekunde)
FLIGHT = 246  # Ende des Flugs
PEEK = 198  # 6,6 s: der Hase lugt kurz hinter der Maske hervor
EAR_L, EAR_R = 258, 270  # 8,6 s und 9,0 s: erst das eine, dann das andere Ohr
REVEAL = 288  # 9,6 s: Maske weg, Ei hoch, Gruß

# ---------------------------------------------------------------- Kamerapfad
END = Vector((0.0, -5.4, 1.25)) if tall else Vector((1.2, -4.1, 1.08))
AIM_END = Vector((0.0, 0.0, 1.27)) if tall else Vector((0.9, 0.0, 1.12))
LENS = 26 if tall else 27
# Der Flug bleibt tief über dem Pfad und folgt der Eierspur wie ein Spürhund.
KEYS = [(0.0, (-11.6, -54, 7.6)), (0.22, (-10.6, -43, 4.7)), (0.45, (-7.4, -31, 3.3)), (0.63, (-4.3, -21.5, 2.6)),
        (0.78, (-1.7, -13.3, 2.15)), (0.9, (0.1, -8.3, 1.7)), (1.0, tuple(END))]
PATH = np.array([spline(KEYS, t) for t in np.linspace(0, 1, 400)])
# Der Trampelpfad liegt unter der Flugbahn und endet vor dem Hasen.
WAY = np.vstack([[(-12.5, -120.0), (-12.3, -80.0)], PATH[PATH[:, 1] < -11.5][:, :2], [(-0.5, -7.5), (-0.15, -4.0), (0.0, -1.7)]])
SEA = -9.0


def way_x(y):
    return np.interp(y, WAY[:, 1], WAY[:, 0])


# ---------------------------------------------------------------- Farben und Materialien
def colored(name, rough=0.55, sheen=0.2, bump=0.0):
    """Material, das die Farbe je Punkt aus dem Attribut "Farbe" nimmt."""
    mat, n, l, bsdf = material(name)
    ca = n.new("ShaderNodeAttribute")
    ca.attribute_name = "Farbe"
    l.new(ca.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Sheen Weight"].default_value = sheen
    if bump:
        tex, b = n.new("ShaderNodeTexNoise"), n.new("ShaderNodeBump")
        tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value = 9, 5
        b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = bump, 0.05
        l.new(tex.outputs["Fac"], b.inputs["Height"])
        l.new(b.outputs[0], bsdf.inputs["Normal"])
    return mat


MATT = colored("Farbe matt", 0.7)
GLOSS = colored("Farbe glatt", 0.24, 0.0)
LAND = colored("Weide", 0.9, 0.3, 0.25)
CLOUD = plain("Wolke", (1.0, 1.0, 1.0), 1.0, emit=0.3)
BEACON = plain("Leuchtfeuer", (1.0, 0.86, 0.5), 0.2, emit=2.2)
WALL = plain("Hauswand", (0.9, 0.88, 0.82), 0.8)
ROOF = plain("Dach", (0.62, 0.09, 0.06), 0.6)
DARK = plain("Fenster", (0.05, 0.06, 0.09), 0.3)

WOOL_C, WOOL_SHADE = (0.88, 0.85, 0.77), (0.8, 0.74, 0.64)
BLACK_WOOL = (0.075, 0.065, 0.07)
FACE, MUZZLE, EAR_IN = (0.16, 0.09, 0.06), (0.36, 0.23, 0.17), (0.75, 0.42, 0.42)
FUR, FUR_LIGHT, PINK = (0.5, 0.27, 0.11), (0.97, 0.8, 0.56), (0.93, 0.36, 0.42)
YELLOW, BEAK = (0.98, 0.78, 0.1), (0.95, 0.4, 0.04)
WHITE, BLACK = (0.95, 0.94, 0.9), (0.02, 0.02, 0.025)
WOOD, WICKER, BRASS = (0.42, 0.26, 0.13), (0.6, 0.4, 0.17), (0.8, 0.55, 0.15)
EGG = dict(rot=(0.86, 0.09, 0.07), gelb=(0.98, 0.72, 0.05), tuerkis=(0.02, 0.55, 0.62), lila=(0.45, 0.2, 0.78), rosa=(0.96, 0.33, 0.55),
           gruen=(0.4, 0.72, 0.08), blau=(0.1, 0.38, 0.92), weiss=(0.95, 0.93, 0.86), orange=(0.97, 0.42, 0.03))
GREENS = [(0.07, 0.24, 0.035), (0.11, 0.3, 0.05), (0.06, 0.2, 0.06), (0.15, 0.31, 0.04)]


# ---------------------------------------------------------------- Formen
class Farbnetz(Mesh):
    """Netz mit einer Farbe je Punkt. tube() und ball() nehmen die Farbe an der Stelle des Materials."""

    def __init__(self):
        super().__init__()
        self.c = []

    def add(self, verts, faces, color=(1, 1, 1)):
        verts = np.asarray(verts, float).reshape(-1, 3)
        self.c.append(np.broadcast_to(np.asarray(color, float), verts.shape).copy())
        super().add(verts, faces, 0)

    def build(self, name, mat=None):
        me = super().build(name, [mat or MATT], (0,))
        cols = np.ones((self.count, 4))
        cols[:, :3] = np.concatenate(self.c)
        me.color_attributes.new("Farbe", "FLOAT_COLOR", "POINT").data.foreach_set("color", cols.ravel())
        return me


def rot(axis, angle):
    return np.array(Matrix.Rotation(angle, 3, axis))


def frame(direction):
    """Drehung, deren z-Achse in die Richtung zeigt."""
    d = np.asarray(direction, float)
    d = d / np.linalg.norm(d)
    ref = np.array([1.0, 0, 0]) if abs(d[0]) < 0.9 else np.array([0, 1.0, 0])
    x = np.cross(ref, d)
    x /= np.linalg.norm(x)
    return np.stack([x, np.cross(d, x), d], 1)


_spheres = {}


def blob(out, center, radius, color, turn=None, seg=8):
    """Ellipsoid, auf Wunsch gedreht."""
    if seg not in _spheres:
        tmp = Mesh()
        ball(tmp, (0, 0, 0), 1, 0, seg)
        _spheres[seg] = (tmp.v[0], np.array(tmp.f))
    v, f = _spheres[seg]
    p = v * np.broadcast_to(np.asarray(radius, float), 3)
    if turn is not None:
        p = p @ np.asarray(turn).T
    out.add(p + np.asarray(center, float), f, color)


def lathe(out, profile, color, center=(0, 0, 0), turn=None, seg=12, lobes=0, wave=0.0):
    """Drehkörper aus (Radius, Höhe). color ist eine Farbe oder eine je Profilpunkt. Mit lobes wird der Rand wellig."""
    prof = np.asarray(profile, float)
    th = np.linspace(0, 2 * math.pi, seg, endpoint=False)
    rad = prof[:, 0][:, None] * (1 + wave * np.cos(lobes * th)[None, :] * np.ones(len(prof))[:, None])
    g = np.stack([rad * np.cos(th), rad * np.sin(th), np.repeat(prof[:, 1][:, None], seg, 1)], -1)
    if turn is not None:
        g = g @ np.asarray(turn).T
    idx = np.arange(len(prof) * seg).reshape(len(prof), seg)
    nxt = np.roll(idx, -1, 1)
    if not isinstance(color, int):
        color = np.asarray(color, float)
        if color.ndim == 2:
            color = np.repeat(color, seg, 0)
    out.add(g.reshape(-1, 3) + np.asarray(center, float), np.stack([idx[:-1], nxt[:-1], nxt[1:], idx[1:]], -1).reshape(-1, 4), color)


CUBE = np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]])


def box(out, center, size, color, turn=None):
    c = np.array([(x, y, z) for x in (-0.5, 0.5) for y in (-0.5, 0.5) for z in (-0.5, 0.5)]) * np.asarray(size, float)
    if turn is not None:
        c = c @ np.asarray(turn).T
    out.add(c + np.asarray(center, float), CUBE, color)


def leaf(out, base, angle, length, width, color, rise=0.6, droop=0.5, fold=0.25, n=6):
    """Blatt, das vom Ansatz weg wächst, sich hebt und zur Spitze hin senkt."""
    fwd = np.array([math.cos(angle), math.sin(angle), 0])
    side = np.array([-math.sin(angle), math.cos(angle), 0])
    u = np.linspace(0, 1, n)[:, None, None]
    v = np.array([-1.0, 0.0, 1.0])[None, :, None]
    w = width * np.sin(np.pi * u ** 0.75) ** 0.8
    p = np.asarray(base, float) + fwd * (length * u) + UP * (length * (rise * u - droop * u ** 2) + fold * w * np.abs(v)) + side * (v * w)
    idx = np.arange(n * 3).reshape(n, 3)
    out.add(p, np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4), color)


def shade(color, r, spread=0.12):
    return tuple(np.clip(np.asarray(color) * r.uniform(1 - spread, 1 + spread, 3), 0, 1))


def wool(out, center, radii, count, size, r, color=WOOL_C, paint=None, core=0.84):
    """Wollknäuel: ein Kern und darauf viele kleine Ballen. paint(Richtung) färbt einzelne Ballen um."""
    center, radii = np.asarray(center, float), np.broadcast_to(np.asarray(radii, float), 3)
    blob(out, center, radii * core, paint(np.zeros(3)) if paint else color, seg=14)
    for i in range(count):
        z = 1 - 2 * (i + 0.5) / count
        a, q = i * 2.39996 + r.uniform(-0.2, 0.2), math.sqrt(1 - z * z)
        d = np.array([math.cos(a) * q, math.sin(a) * q, z])
        tone = paint(d) if paint else shade(np.asarray(color) * (0.9 + 0.1 * (z > -0.3)), r, 0.035)
        blob(out, center + d * radii * r.uniform(0.86, 0.96), size * r.uniform(0.8, 1.25), tone, seg=8)


def egg(style, a, b, c="weiss", h=0.26, rings=26, seg=36):
    """Bemaltes Ei, steht auf dem dicken Ende. Muster: streifen, zickzack, punkte, halb."""
    A, B, C = (np.asarray(EGG[k], float) for k in (a, b, c))
    t = np.linspace(0, math.pi, rings)
    u = (1 - np.cos(t)) / 2
    r = 0.37 * h * np.sin(t) * (1 + 0.22 * np.cos(t))
    th = np.linspace(0, 2 * math.pi, seg, endpoint=False)
    U, TH = np.meshgrid(u, th, indexing="ij")
    p = np.stack([r[:, None] * np.cos(th), r[:, None] * np.sin(th), np.repeat((u * h)[:, None], seg, 1)], -1)
    tri = np.abs((TH * 6 / math.pi) % 2 - 1)
    pick = lambda mask, x, y: np.where(mask[..., None], x, y)
    if style == "streifen":
        col = np.stack([A, C, B, C])[np.floor(U * 9 + 0.5).astype(int) % 4]
    elif style == "zickzack":
        col = pick(np.abs(U - 0.38 - 0.13 * tri) < 0.06, B, pick((np.abs(U - 0.83) < 0.035) | (np.abs(U - 0.12) < 0.03), C, A))
    elif style == "punkte":
        d = p - np.array([0, 0, h * 0.46])
        d /= np.linalg.norm(d, axis=-1)[..., None]
        k = np.arange(16)
        zs = 1 - 2 * (k + 0.5) / 16
        dots = np.stack([np.cos(k * 2.39996) * np.sqrt(1 - zs ** 2), np.sin(k * 2.39996) * np.sqrt(1 - zs ** 2), zs], -1)
        col = pick((d @ dots.T).max(-1) > math.cos(0.27), B, A)
    else:
        edge = 0.5 + 0.05 * np.sin(TH * 7)
        col = pick(np.abs(U - edge) < 0.035, C, pick(U < edge, A, B))
    out = Farbnetz()
    idx = np.arange(rings * seg).reshape(rings, seg)
    nxt = np.roll(idx, -1, 1)
    out.add(p, np.stack([idx[:-1], nxt[:-1], nxt[1:], idx[1:]], -1).reshape(-1, 4), col.reshape(-1, 3))
    return out.build(f"Ei {style} {a}", GLOSS)


EGGS = [egg("streifen", "rot", "gelb"), egg("zickzack", "tuerkis", "gelb"), egg("punkte", "lila", "gelb"), egg("halb", "rosa", "tuerkis"),
        egg("punkte", "gelb", "rot"), egg("streifen", "blau", "weiss", "gelb"), egg("zickzack", "orange", "weiss", "tuerkis"),
        egg("punkte", "gruen", "weiss"), egg("halb", "gelb", "lila"), egg("zickzack", "rosa", "weiss", "lila"),
        egg("streifen", "gruen", "orange"), egg("punkte", "rot", "weiss")]


# ---------------------------------------------------------------- Gelände (wird schon für die Figuren gebraucht)
def coast(x):
    return 9 * np.sin(x * 0.021 + 0.8) + 5 * np.sin(x * 0.05)


def ground(x, y):
    """Eben, wo die Herde steht, sanfte Wellen auf der Weide, hinter der Herde fällt das Land zum Meer ab."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    waves = 0.55 * np.sin(x * 0.07 + 1) * np.sin(y * 0.06) + 0.2 * np.sin(x * 0.19 + 0.12 * y) * np.sin(y * 0.17 + 1)
    calm = smooth(4, 15, np.hypot(x, y - 1))
    fall = smooth(16, 50, y - coast(x))
    return waves * calm * (1 - fall) + 7 * smooth(-70, -170, y) - 12.5 * fall


def gz(x, y):
    return float(ground(x, y))


# ================================================================ Figuren zuerst: felt() rechnet sonst die ganze Szene durch
def eyes(spots, white=0.036, pupil=0.019, look=(0.0, 0.0)):
    """Kulleraugen: weiße Kugel, schwarze Pupille, ein Lichtpunkt. spots sind die Mittelpunkte, Blick nach -y."""
    m = Farbnetz()
    for x, y, z in spots:
        blob(m, (x, y, z), white, WHITE, seg=12)
        px, pz = x + look[0] * white - 0.25 * white * np.sign(x), z + look[1] * white
        blob(m, (px, y - white * 0.62, pz), (pupil, pupil * 0.75, pupil), BLACK, seg=10)
        blob(m, (px + pupil * 0.4, y - white * 0.62 - pupil * 0.6, pz + pupil * 0.4), pupil * 0.3, WHITE, seg=6)
    return m


# ---- Schafe
def sheep_face(name, face, muzzle):
    return felt(name, [
        ((0, -0.05, 0.02), (0.115, 0.15, 0.12), face), ((0, -0.18, -0.035), (0.085, 0.09, 0.075), muzzle),
        ((0, -0.265, -0.02), (0.032, 0.018, 0.02), EAR_IN),
        ((-0.17, 0.0, 0.035), (0.095, 0.04, 0.05), face, 0.35, "Y"), ((0.17, 0.0, 0.035), (0.095, 0.04, 0.05), face, -0.35, "Y"),
    ], 0.012, (0, 0, -40)).data


FACES = [sheep_face("Schafgesicht", FACE, MUZZLE), sheep_face("Schafgesicht hell", (0.55, 0.42, 0.33), (0.8, 0.66, 0.56)),
         sheep_face("Schafgesicht schwarz", (0.045, 0.04, 0.045), (0.2, 0.17, 0.17))]
SHEEP_EYES = eyes([(-0.058, -0.155, 0.07), (0.058, -0.155, 0.07)]).build("Schafaugen", GLOSS)
SLEEPY = Farbnetz()
for sx in (-1, 1):  # geschlossene Augen: ein dunkler Bogen
    tube(SLEEPY, [(sx * 0.058 + dx, -0.168 - 0.004 * (1 - abs(dx) / 0.03), 0.07 - 0.012 * (1 - (dx / 0.03) ** 2)) for dx in (-0.03, -0.015, 0, 0.015, 0.03)],
         [0.006] * 5, 5, BLACK)
SLEEPY = SLEEPY.build("Schafaugen zu", MATT)


def tuft(color, seed):
    m, r = Farbnetz(), np.random.default_rng(seed)
    wool(m, (0, 0.01, 0.125), (0.115, 0.12, 0.075), 22, 0.05, r, color)
    return m.build("Schopf", FELT)


def fleece(seed, color=WOOL_C, paint=None):
    m, r = Farbnetz(), np.random.default_rng(seed)
    wool(m, (0, 0.05, 0.5), (0.31, 0.43, 0.3), 120, 0.082, r, color, paint)
    return m.build("Wolle", FELT)


def easter_paint(d):
    """Ein Schaf, bemalt wie ein Osterei: bunte Zickzackbänder."""
    band = int(np.floor((d[2] * 0.5 + 0.5) * 5.6 + 0.45 * abs(((math.atan2(d[1], d[0]) * 3 / math.pi) % 2) - 1)))
    return [EGG["tuerkis"], EGG["gelb"], EGG["rosa"], WOOL_C, EGG["rot"], EGG["gelb"], EGG["tuerkis"]][band % 7]


FLEECES = [fleece(1), fleece(2), fleece(3)]
BLACK_FLEECE, PAINTED_FLEECE = fleece(4, BLACK_WOOL), fleece(5, WOOL_C, easter_paint)
TUFTS = [tuft(WOOL_C, 1), tuft(WOOL_C, 2), tuft(BLACK_WOOL, 3)]
legs = Farbnetz()
for sx in (-1, 1):
    for y in (-0.22, 0.3):
        tube(legs, [(sx * 0.15, y, 0.34), (sx * 0.15, y, 0.05)], [0.05, 0.04], 8, FACE)
        blob(legs, (sx * 0.15, y - 0.01, 0.035), (0.05, 0.06, 0.04), (0.05, 0.04, 0.04), seg=8)
LEGS = legs.build("Schafbeine", MATT)
tail_m = Farbnetz()
wool(tail_m, (0, 0.04, 0), 0.07, 8, 0.04, np.random.default_rng(9))
TAIL, TAIL_BLACK = tail_m.build("Schwanz", FELT), None
SHEEP = []


def sheep(x, y, turn, size=1.0, face=0, pose="steht", coat=None, yaw=0.0, asleep=False):
    """Stellt ein Schaf mit Blick nach -y hin (turn dreht es). pose: steht, grast oder liegt."""
    lying = pose == "liegt"
    root = place(None, (x, y, gz(x, y) - (0.2 * size if lying else 0)), (0, 0, turn), size)
    place(coat or FLEECES[len(SHEEP) % 3], parent=root)
    if not lying:
        place(LEGS, parent=root)
    pitch = 0.95 if pose == "grast" else 0.12 if lying else 0.0
    head = place(None, (0, -0.44, 0.4) if pose == "grast" else (0, -0.38, 0.62), (pitch, 0, yaw), parent=root)
    place(FACES[face], parent=head)
    place(SLEEPY if asleep else SHEEP_EYES, parent=head)
    place(TUFTS[2 if coat is BLACK_FLEECE else len(SHEEP) % 2], parent=head)
    tail = place(TAIL, (0, 0.47, 0.5), parent=root)
    who = dict(root=root, head=head, tail=tail, home=tuple(root.location), turn=turn, pitch=pitch, yaw=yaw, shift=len(SHEEP) * 1.7, size=size)
    SHEEP.append(who)
    return who


# ---- Küken
def chick_mesh():
    body = felt("Küken", [
        ((0, 0, 0.1), (0.088, 0.092, 0.086), YELLOW), ((0, -0.02, 0.205), (0.068, 0.068, 0.063), YELLOW),
        ((0, -0.092, 0.2), (0.024, 0.034, 0.017), BEAK),
        ((-0.088, 0.01, 0.1), (0.022, 0.055, 0.042), (0.95, 0.66, 0.06)), ((0.088, 0.01, 0.1), (0.022, 0.055, 0.042), (0.95, 0.66, 0.06)),
        ((0, 0.0, 0.272), (0.012, 0.012, 0.024), YELLOW), ((0.012, 0.012, 0.268), (0.01, 0.01, 0.02), YELLOW),
    ], 0.0065, (0, 0, -40)).data
    extra = Farbnetz()
    for sx in (-1, 1):
        blob(extra, (sx * 0.031, -0.076, 0.222), 0.0125, BLACK, seg=10)
        blob(extra, (sx * 0.035, -0.086, 0.227), 0.004, WHITE, seg=6)
        tube(extra, [(sx * 0.04, 0, 0.04), (sx * 0.04, -0.01, 0.0)], [0.009, 0.008], 5, BEAK)
        blob(extra, (sx * 0.04, -0.03, 0.006), (0.024, 0.036, 0.007), BEAK, seg=6)
    return body, extra.build("Küken Augen und Füße", GLOSS)


CHICK, CHICK_EXTRA = chick_mesh()


def chick(loc, turn=0.0, size=1.0, parent=None, feet=True):
    root = place(None, loc, (0, 0, turn), size, parent)
    place(CHICK, parent=root)
    place(CHICK_EXTRA, (0, 0, 0 if feet else 0.0), parent=root)
    return root


# ---- Der Hase im Schafspelz, Blick nach -y
HX, HY = 0.0, 0.0
HEAD_Z, SHOULDER, ARM = 0.72, 0.56, 0.33
hare = place(None, (HX, HY, gz(HX, HY)))
body = felt("Hase", [
    ((0, 0.02, 0.26), (0.27, 0.27, 0.27), FUR), ((0, 0, 0.5), (0.2, 0.19, 0.23), FUR), ((0, -0.13, 0.33), (0.16, 0.12, 0.22), FUR_LIGHT),
    ((-0.19, -0.27, 0.065), (0.095, 0.2, 0.07), FUR), ((0.19, -0.27, 0.065), (0.095, 0.2, 0.07), FUR),
    ((-0.19, -0.43, 0.07), (0.07, 0.06, 0.055), FUR_LIGHT), ((0.19, -0.43, 0.07), (0.07, 0.06, 0.055), FUR_LIGHT),
    ((0, 0.3, 0.2), (0.1, 0.09, 0.1), WHITE),
], 0.018)
body.parent = hare
coat = Farbnetz()
wool(coat, (0, 0.03, 0.4), (0.345, 0.34, 0.35), 120, 0.082, np.random.default_rng(21))
place(coat.build("Wollmantel", FELT), parent=hare)

hare_head = place(None, (0, -0.02, HEAD_Z), parent=hare)
hare_face = felt("Hasenkopf", [
    ((0, 0, 0.12), (0.19, 0.185, 0.175), FUR), ((-0.08, -0.125, 0.045), (0.085, 0.075, 0.068), FUR_LIGHT), ((0.08, -0.125, 0.045), (0.085, 0.075, 0.068), FUR_LIGHT),
    ((0, -0.165, 0.09), (0.045, 0.04, 0.04), FUR_LIGHT), ((0, -0.21, 0.108), (0.04, 0.024, 0.03), PINK),
], 0.012)
hare_face.parent = hare_head
grin = eyes([(-0.08, -0.14, 0.18), (0.08, -0.14, 0.18)], 0.06, 0.031)
for sx in (-1, 1):  # zwei Hasenzähne
    blob(grin, (sx * 0.021, -0.176, 0.005), (0.02, 0.012, 0.034), WHITE, seg=8)
place(grin.build("Hasenaugen und Zähne", GLOSS), parent=hare_head)
cap = Farbnetz()
wool(cap, (0, 0.045, 0.3), (0.19, 0.19, 0.085), 30, 0.06, np.random.default_rng(22))
for sx in (-1, 1):  # angenähte Schafsohren aus dunklem Filz
    blob(cap, (sx * 0.25, 0.03, 0.27), (0.1, 0.035, 0.05), FACE, rot("Y", -sx * 0.45), 8)
place(cap.build("Wollmütze", FELT), parent=hare_head)
hare_ears = []
for sx in (-1, 1):
    ear = felt("Hasenohr", [((0, 0, 0.2), (0.062, 0.036, 0.22), FUR), ((0, 0, 0.38), (0.046, 0.03, 0.12), FUR),
                            ((0, -0.024, 0.21), (0.034, 0.018, 0.16), PINK)], 0.01, (sx * 0.085, 0.07, 0.25))
    ear.parent = hare_head
    hare_ears.append(ear)
hare_arms = []
for sx in (-1, 1):
    arm = felt("Hasenarm", [((0, 0, -0.06), (0.075, 0.075, 0.1), FUR), ((0, 0, -0.19), (0.068, 0.068, 0.1), FUR), ((0, -0.005, -0.31), 0.066, FUR_LIGHT)],
               0.012, (sx * 0.24, -0.03, SHOULDER))
    arm.parent = hare
    arm.rotation_mode = "QUATERNION"
    hare_arms.append(arm)
EGG_ARM, MASK_ARM = hare_arms  # das Ei links im Bild, die Maske rechts
place(EGGS[0], (0, -0.03, -0.37), (math.pi, 0, 0), 0.9, EGG_ARM)

# Die Schafsmaske am Stiel: von vorn ein freundliches, leicht schielendes Schafsgesicht aus Pappe
mask = Farbnetz()
MC = np.array([-0.1, 0, 0.44])
blob(mask, MC, (0.2, 0.014, 0.225), FACE, seg=20)
blob(mask, MC + (0, -0.012, -0.09), (0.105, 0.012, 0.09), MUZZLE, seg=14)
blob(mask, MC + (0, -0.024, -0.075), (0.03, 0.01, 0.02), EAR_IN, seg=8)
for sx in (-1, 1):
    blob(mask, MC + (sx * 0.24, 0, 0.05), (0.1, 0.014, 0.045), FACE, rot("Y", -sx * 0.4), 10)
    blob(mask, MC + (sx * 0.075, -0.016, 0.055), (0.05, 0.01, 0.056), WHITE, seg=12)
    blob(mask, MC + (sx * 0.058, -0.026, 0.045), (0.022, 0.008, 0.024), BLACK, seg=10)
tube(mask, [(0, 0, -0.08), (-0.02, 0.006, 0.1), (-0.075, 0.014, 0.3)], [0.015, 0.015, 0.014], 6, WOOD)
fringe = Farbnetz()
for k in range(9):
    a = (k - 4) * 0.26
    blob(fringe, MC + (math.sin(a) * 0.19, -0.005, math.cos(a) * 0.215), 0.045 + 0.008 * (k % 2), shade(WOOL_C, rng, 0.03), seg=8)
mask_pivot = place(None, (0, 0, 0), parent=hare)
place(mask.build("Maske", MATT), parent=mask_pivot)
place(fringe.build("Maskenwolle", FELT), parent=mask_pivot)

# Küken 2, der Ausguck: steht mit Fernrohr auf dem Kopf des Gesuchten
lookout = chick((0, 0.04, 0.35), 0.0, 1.0, hare_head)
scope = Farbnetz()
lathe(scope, [(0.014, 0), (0.014, 0.075), (0.019, 0.075), (0.019, 0.15), (0.022, 0.15), (0.022, 0.16), (0, 0.16)], BRASS, (0.031, -0.085, 0.222), rot("X", math.pi / 2 - 0.05), 10)
place(scope.build("Fernrohr", GLOSS), parent=lookout)

# Küken 1, die Spürnase: folgt der Eierspur mit der Lupe
SNIFF_A = np.array([float(way_x(-4.9)) - 0.2, -4.9])
SNIFF_B = np.array([-0.5, -1.15])
lens = Farbnetz()
ring = [(math.cos(a) * 0.06, 0, math.sin(a) * 0.06) for a in np.linspace(0, 2 * math.pi, 21)]
tube(lens, ring, [0.009] * 21, 6, BRASS)
tube(lens, [(0, 0, -0.065), (0, 0, -0.15)], [0.01, 0.012], 6, WOOD)
LENS_MESH = lens.build("Lupe", GLOSS)
glass = Mesh()
blob(glass, (0, 0, 0), (0.055, 0.004, 0.055), 0, seg=14)
GLASS_MAT = plain("Lupenglas", (0.75, 0.9, 1.0), 0.05)
GLASS_MAT.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.28
GLASS_MAT.surface_render_method = "BLENDED"
GLASS_MESH = glass.build("Lupenglas", [GLASS_MAT], (0,))


def detective(loc, turn, size):
    """Küken mit Lupe."""
    root = chick(loc, turn, size)
    for mesh in (LENS_MESH, GLASS_MESH):
        place(mesh, (0.105, -0.1, 0.2), (0.25, 0.3, 0), parent=root)
    return root


sniffer = detective((*SNIFF_A, gz(*SNIFF_A)), math.pi, 1.15)
# Ein drittes Küken sucht schon am Anfang des Wegs, damit gleich klar ist, worum es geht
SCOUT_Y = (-43.3, -40.9)
scout = detective((float(way_x(SCOUT_Y[0])), SCOUT_Y[0], gz(float(way_x(SCOUT_Y[0])), SCOUT_Y[0])), math.pi, 1.9)

# ---- Die Herde. Im Hochformat rückt sie zusammen, weil schmale Handys nur die Bildmitte zeigen.
K = 0.74 if tall else 1.0
left = sheep(-1.12 * K, 0.4, 0.3, 1.0, 0, yaw=-0.25)
right = sheep(1.55, 1.3, -0.5, 1.05, 1, "grast") if tall else sheep(1.5, 1.0, -0.45, 1.05, 1, "grast")
NEIGHBOURS = [(left, 0.55), (right, -0.6)]
sheep(-2.5 * K, 3.4, 0.7, 0.95, 0, "grast")
sheep(2.6 * K + 0.4, 5.6, -0.5, 1.0, 2, coat=BLACK_FLEECE, yaw=0.2)
lamb = sheep(-0.75 * K, 2.5, 0.5, 0.58, 1)
sheep(2.9 * K + (0 if tall else 1.2), 2.6, -0.9, 1.0, 0, "liegt", yaw=0.3)
sheep(-1.6 * K, 8.5, 0.2, 1.0, 1)
sheep(1.8 * K, 9.5, -0.5, 0.95, 0, "grast")
sheep(-4.8, 7.0, 1.2, 1.0, 0, "grast")
sheep(5.5, 12.5, -0.4, 1.0, 1)
WATCHERS = SHEEP[2:8]  # drehen nach der Enthüllung den Kopf zum Hasen
# Am Weg: ein Schaf schläft quer auf dem Pfad, eines ist bemalt wie ein Osterei, eines beschnuppert ein Ei
SX1, SX2, SX3 = float(way_x(-39.5)), float(way_x(-29.5)), float(way_x(-19.5))
sleeper = sheep(SX1 + 0.2, -39.5, 1.3, 1.25, 0, "liegt", asleep=True)
place(EGGS[4], (0.05, 0.1, 0.8), (0.15, 0.1, 0), 1.0, sleeper["root"])
painted = sheep(SX2 + 1.75, -29.5, 0.95, 1.2, 0, coat=PAINTED_FLEECE, yaw=-0.5)
helper = sheep(SX2 + 2.7, -30.9, 1.5, 0.66, 1, yaw=0.3)
sheep(SX3 - 1.45, -19.3, -1.2, 1.05, 1, "grast")
for x, y, turn, pose in ((-15.5, -47, 0.9, "grast"), (-6.5, -37.5, -0.7, "steht"), (-11.5, -24, 0.5, "liegt"), (1.5, -25.5, -1.4, "grast"), (4.5, -14.5, -0.9, "steht"),
                         (-7.5, -8.5, 0.9, "grast"), (-24, -38, 2.0, "grast"), (-27, -35, 0.4, "steht"), (9, -42, -1.0, "grast"), (13, -28, 1.2, "liegt"), (-19, -14, 0.6, "grast"),
                         (-22, -11, -2.0, "steht"), (12, -9, -0.8, "grast"), (17, -15, 2.4, "grast"), (-30, 4, 1.5, "grast"), (22, 3, -1.2, "steht"),
                         (-13, 13, 0.3, "grast"), (26, 14, 2.0, "grast")):
    sheep(x, y, turn, rng.uniform(0.9, 1.1), int(rng.integers(0, 2)), pose)

# ================================================================ Dinge
def lay(mesh, x, y, turn=0.0, size=1.0, lying=True, sink=0.02):
    """Legt ein Ei ins Gras, liegend oder aufrecht."""
    if lying:
        return place(mesh, (x, y, gz(x, y) + 0.085 * size), (math.pi / 2 + rng.uniform(-0.2, 0.2), 0, turn), size)
    return place(mesh, (x, y, gz(x, y) - sink), (rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12), turn), size)


# Die Eierspur auf dem Pfad, sie führt geradewegs zum falschen Schaf
trail_y = np.concatenate([np.arange(-52, -9, 1.9), [-7.6, -6.1, -4.7, -3.6, -2.6]])
for i, y in enumerate(trail_y):
    if abs(y + 39.5) < 1.4 or abs(y + 42.2) < 1.2:
        continue
    x = float(way_x(y)) + (0.3 if i % 2 else -0.3) * (1 if y < -9 else 0.6) + rng.uniform(-0.08, 0.08)
    lay(EGGS[i % len(EGGS)], x, y, rng.uniform(0, 6.28), 1.0 + 0.35 * float(smooth(-12, -40, y)), lying=i % 3 != 0)

# Der Korb des Hasen und ein paar Eier rund um ihn
basket = Farbnetz()
lathe(basket, [(0.02, 0), (0.2, 0), (0.27, 0.1), (0.3, 0.24), (0.315, 0.26), (0.29, 0.27), (0.26, 0.12), (0.19, 0.035), (0, 0.035)], WICKER, seg=36, lobes=18, wave=0.035)
for z in (0.07, 0.15, 0.23):
    lathe(basket, [(0.2 + z * 0.42, z - 0.012), (0.215 + z * 0.42, z), (0.2 + z * 0.42, z + 0.012)], np.asarray(WICKER) * 0.7, seg=36)
tube(basket, [(math.cos(a) * 0.29, 0, 0.25 + math.sin(a) * 0.3) for a in np.linspace(0, math.pi, 15)], [0.018] * 15, 6, np.asarray(WICKER) * 0.8)
BX, BY = (0.72, -0.5) if not tall else (0.6, -0.62)
basket_root = place(basket.build("Korb", MATT), (BX, BY, gz(BX, BY)), (0, 0, 0.5))
for k, (ex, ey, ez, tilt) in enumerate(((0.0, 0.06, 0.1, 0.2), (-0.11, -0.06, 0.12, -0.4), (0.12, -0.05, 0.13, 0.5), (0.0, -0.02, 0.24, 1.3))):
    place(EGGS[(k * 3 + 1) % len(EGGS)], (ex, ey, ez), (tilt, 0.4 * k, k), 0.85, basket_root)
for k, (ex, ey) in enumerate(((1.25, -1.05), (-1.5, -0.7), (0.32, -1.55), (-0.95, -1.9), (1.9, 0.2), (-2.1, 1.2), (0.2, 1.6), (2.4, -1.9), (-2.9, -1.6))):
    lay(EGGS[(k * 5 + 2) % len(EGGS)], ex * K, ey, k * 1.3, 0.9, lying=k % 2 == 0)

# Farbtöpfe und Pinsel beim bemalten Schaf, das Lamm hat den Pinsel noch im Maul
pots = Farbnetz()
for k, (px, py, color) in enumerate(((0, 0, EGG["tuerkis"]), (0.34, 0.12, EGG["rosa"]), (0.12, 0.36, EGG["gelb"]))):
    lathe(pots, [(0.0, 0), (0.13, 0), (0.13, 0.24), (0.14, 0.25), (0.13, 0.26), (0.115, 0.26)], (0.75, 0.76, 0.78), (px, py, 0), seg=16)
    lathe(pots, [(0.115, 0.235), (0, 0.235)], color, (px, py, 0), seg=16)
    for a in (0.5 + k, 2.9 + k):
        blob(pots, (px + math.cos(a) * 0.132, py + math.sin(a) * 0.132, 0.18), (0.022, 0.022, 0.07), color, seg=6)
PX, PY = SX2 + 1.5, -31.3
place(pots.build("Farbtöpfe", GLOSS), (PX, PY, gz(PX, PY)))
brush = Farbnetz()
tube(brush, [(-0.2, 0, 0), (0.06, 0, 0)], [0.014, 0.018], 6, WOOD)
tube(brush, [(0.06, 0, 0), (0.1, 0, 0)], [0.022, 0.022], 6, (0.7, 0.7, 0.72))
blob(brush, (0.15, 0, 0), (0.06, 0.03, 0.026), EGG["lila"], seg=8)
place(brush.build("Pinsel", MATT), (0.02, -0.3, -0.03), (0, 0, 0.2), 1.6, helper["head"])

# ---------------------------------------------------------------- Gelände
gx = np.concatenate([np.linspace(-420, -62, 40), np.linspace(-60, 60, 200), np.linspace(62, 420, 40)])
gy = np.concatenate([np.linspace(-260, -92, 24), np.linspace(-90, 70, 260), np.linspace(72, 150, 20)])
X, Y = np.meshgrid(gx, gy)
Z = ground(X, Y)
tone = np.array([[noise.noise(Vector((x * 0.05, y * 0.05, 0.3))) + 0.5 * noise.noise(Vector((x * 0.21, y * 0.21, 2.0))) for x in gx] for y in gy])
grass_col = np.asarray((0.1, 0.33, 0.045))[None, None] * (1 + 0.38 * tone[..., None]) + np.asarray((0.05, 0.03, -0.01))[None, None] * tone[..., None]
on_way = (1 - smooth(0.32, 0.85, np.abs(X - way_x(Y)))) * smooth(-1.2, -3.5, Y) * 0.8
col = grass_col * (1 - on_way[..., None]) + np.asarray((0.55, 0.42, 0.24)) * on_way[..., None]
sand = smooth(SEA + 2.6, SEA + 0.9, Z)[..., None]
col = col * (1 - sand) + np.asarray((0.8, 0.68, 0.45)) * sand
terrain = Farbnetz()
idx = np.arange(X.size).reshape(X.shape)
terrain.add(np.stack([X, Y, Z], -1), np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4), np.clip(col, 0, 1).reshape(-1, 3))
place(terrain.build("Weide", LAND))


def sea_material():
    mat, n, l, bsdf = material("Meer")
    coord, tex, ramp, bump = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeTexNoise"), n.new("ShaderNodeValToRGB"), n.new("ShaderNodeBump")
    mapping = n.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (0.05, 0.16, 1)
    tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value = 1.0, 4
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (0.01, 0.2, 0.42, 1), (0.03, 0.42, 0.6, 1)
    l.new(coord.outputs["Object"], mapping.inputs[0])
    l.new(mapping.outputs[0], tex.inputs["Vector"])
    l.new(tex.outputs["Fac"], ramp.inputs[0])
    l.new(ramp.outputs[0], bsdf.inputs["Base Color"])
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.25, 0.4
    l.new(tex.outputs["Fac"], bump.inputs["Height"])
    l.new(bump.outputs[0], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.22
    return mat


water = Mesh()
water.add([(-6000, -300, SEA), (6000, -300, SEA), (6000, 9000, SEA), (-6000, 9000, SEA)], [(0, 1, 2, 3)])
place(water.build("Meer", [sea_material()], (0,)))


# ---------------------------------------------------------------- Gras
def grass(count, x_range, y_range, height, width, keep):
    x, y = rng.uniform(*x_range, count), rng.uniform(*y_range, count)
    ok = keep(x, y)
    x, y = x[ok], y[ok]
    n = len(x)
    trodden = smooth(0.25, 0.9, np.abs(x - way_x(y))) + smooth(-3.5, -1.2, y)
    h = height * rng.uniform(0.5, 1.3, n) * (0.35 + 0.65 * np.clip(trodden, 0, 1))
    w = width * rng.uniform(0.7, 1.3, n)
    a, twist, bend = rng.uniform(0, 2 * math.pi, n), rng.uniform(0, 2 * math.pi, n), rng.uniform(0.15, 0.7, n)
    s = np.array([0, 0.35, 0.7, 1.0])
    lean = np.stack([np.cos(a), np.sin(a), np.zeros(n)], -1)
    side = np.stack([np.cos(twist), np.sin(twist), np.zeros(n)], -1)
    base = np.stack([x, y, ground(x, y) - 0.02], -1)
    mid = base[:, None] + lean[:, None] * ((bend * h)[:, None] * s[None] ** 2)[..., None] + UP * (h[:, None] * s[None])[..., None]
    half = (w[:, None] * (1 - 0.93 * s[None] ** 1.5))[..., None] * side[:, None]
    verts = np.stack([mid - half, mid + half], 2)
    idx = np.arange(n * 8).reshape(n, 4, 2)
    faces = np.stack([idx[:, :-1, 0], idx[:, :-1, 1], idx[:, 1:, 1], idx[:, 1:, 0]], -1).reshape(-1, 4)
    mix = rng.uniform(0, 1, n)[:, None, None, None]
    root, tip = np.array([0.05, 0.2, 0.03]), np.array([0.16, 0.44, 0.06]) * (1 - mix) + np.array([0.3, 0.5, 0.08]) * mix
    cols = root + (tip - root) * (s ** 0.8)[None, :, None, None] * np.ones((1, 1, 2, 1))
    out = Farbnetz()
    out.add(verts, faces, cols.reshape(-1, 3))
    return out


def near_way(x, y):
    reach = 4.5 + 6.5 * smooth(-16, -4, y)
    share = (1 - smooth(reach, reach + 6, np.abs(x - np.interp(y, PATH[:, 1], PATH[:, 0]) - 1.5 * smooth(-10, -2, y)))) * smooth(-40, -26, y) * (1 - smooth(11, 19, y))
    return rng.uniform(0, 1, len(x)) < share


place(grass(60000 if DRAFT else 420000, (-20, 21), (-40, 19), 0.2, 0.02, near_way).build("Gras"))


# ---------------------------------------------------------------- Blumen der Salzwiese
def stalk(m, r, height, lean=0.12, radius=0.035, n=5):
    a = r.uniform(0, 2 * math.pi)
    d = np.array([math.cos(a), math.sin(a), 0]) * lean * height
    s = np.linspace(0, 1, n)
    pts = d[None, :] * (s ** 2)[:, None] + UP[None, :] * (height * s)[:, None]
    tube(m, pts, np.linspace(radius, radius * 0.6, n), 5, GREENS[0])
    return pts


def daisy(seed, height=1.6, petals=13, size=0.36, color=(0.95, 0.94, 0.9), heart=(0.96, 0.66, 0.04)):
    """Gänseblümchen, in Gelb mit vielen Blättern ein Löwenzahn."""
    r, m = np.random.default_rng(seed), Farbnetz()
    pts = stalk(m, r, height)
    f = frame(np.array([r.uniform(-0.3, 0.3), -0.5, 0.8]))
    c = pts[-1]
    k = size / 0.36
    lathe(m, np.array([(0, 0.075), (0.07, 0.065), (0.115, 0.03), (0.125, -0.01), (0, -0.05)]) * k, heart, c, f, 8)
    for i in range(petals):
        turn = f @ rot("Z", 2 * math.pi * i / petals + r.uniform(-0.08, 0.08)) @ rot("Y", -r.uniform(0.02, 0.3))
        blob(m, c + turn @ np.array([0.1 * k + size * 0.5, 0, 0]), (size * 0.5, size * 0.14, 0.016), shade(color, r, 0.04), turn, 6)
    for i in range(3):
        leaf(m, (0, 0, 0.02), r.uniform(0, 6.28), r.uniform(0.4, 0.7), 0.12, GREENS[i % 3], 0.5, 0.6)
    return m


def crocus(seed, color=(0.5, 0.25, 0.85)):
    r, m = np.random.default_rng(seed), Farbnetz()
    for j in range(3):
        a, d = r.uniform(0, 6.28), 0.14 * j
        base = np.array([math.cos(a) * d, math.sin(a) * d, 0])
        tilt = frame(np.array([math.cos(a) * 0.25, math.sin(a) * 0.25, 1]))
        h = r.uniform(0.5, 0.8)
        tube(m, [base, base + tilt @ np.array([0, 0, h])], [0.03, 0.026], 5, (0.75, 0.8, 0.7))
        prof = np.array([(0.03, 0), (0.12, 0.06), (0.17, 0.24), (0.15, 0.42), (0.09, 0.52)]) * r.uniform(0.9, 1.1)
        cols = np.linspace(np.asarray(color) * 0.75 + 0.18, np.asarray(color), len(prof))
        lathe(m, prof, cols, base + tilt @ np.array([0, 0, h]), tilt, 9, 3, 0.16)
        blob(m, base + tilt @ np.array([0, 0, h + 0.3]), (0.025, 0.025, 0.12), (0.98, 0.6, 0.05), tilt, 5)
    for i in range(5):
        leaf(m, (0, 0, 0.02), r.uniform(0, 6.28), r.uniform(0.6, 0.95), 0.035, GREENS[i % 3], 1.3, 0.5, 0.1, 5)
    return m


def thrift(seed, color=(0.95, 0.42, 0.62)):
    """Grasnelke: rosa Kugeln auf dünnen Stielen über einem Blattpolster."""
    r, m = np.random.default_rng(seed), Farbnetz()
    for j in range(4):
        a, d = r.uniform(0, 6.28), r.uniform(0.05, 0.3)
        base = np.array([math.cos(a) * d, math.sin(a) * d, 0])
        top = base + np.array([math.cos(a) * 0.12, math.sin(a) * 0.12, r.uniform(0.8, 1.35)])
        tube(m, [base, top], [0.02, 0.016], 4, GREENS[2])
        for i in range(16):
            z = 1 - 2 * (i + 0.5) / 16
            b, q = i * 2.39996, math.sqrt(1 - z * z)
            blob(m, top + np.array([math.cos(b) * q, math.sin(b) * q, z * 0.8]) * 0.13, 0.065, shade(color, r, 0.1), seg=5)
    for i in range(10):
        leaf(m, (0, 0, 0.02), r.uniform(0, 6.28), r.uniform(0.3, 0.5), 0.03, GREENS[i % 4], 0.9, 0.6, 0.1, 4)
    return m


def posy(seed, color=(0.25, 0.45, 0.95), heart=(0.98, 0.85, 0.2), count=9):
    """Polster kleiner Blüten dicht am Boden."""
    r, m = np.random.default_rng(seed), Farbnetz()
    for _ in range(count):
        a, d = r.uniform(0, 6.28), r.uniform(0, 0.42)
        base = np.array([math.cos(a) * d, math.sin(a) * d, 0])
        top = base + np.array([r.normal(0, 0.06), r.normal(0, 0.06), r.uniform(0.22, 0.5)])
        tube(m, [base, top], [0.012, 0.009], 4, GREENS[2])
        f = frame(np.array([r.normal(0, 0.3), r.normal(0, 0.3) - 0.3, 1]))
        for i in range(5):
            turn = f @ rot("Z", i * 1.2566)
            blob(m, top + turn @ np.array([0.06, 0, 0]), (0.055, 0.045, 0.014), shade(color, r, 0.08), turn, 6)
        blob(m, top + f @ np.array([0, 0, 0.012]), 0.024, heart, seg=5)
    for _ in range(6):
        a, d = r.uniform(0, 6.28), r.uniform(0.05, 0.4)
        leaf(m, (math.cos(a) * d, math.sin(a) * d, 0.02), a, r.uniform(0.2, 0.36), 0.07, GREENS[int(r.integers(0, 3))], 0.6, 0.7)
    return m


# Netz, Größe auf der Weide, Platzbedarf, Gewicht
KINDS = [
    (daisy(1).build("Gänseblümchen 1"), 0.15, 0.1, 10), (daisy(2, 1.3, 12, 0.32).build("Gänseblümchen 2"), 0.15, 0.1, 9),
    (daisy(3, 1.7, 22, 0.36, (0.99, 0.8, 0.05), (0.95, 0.6, 0.02)).build("Löwenzahn"), 0.16, 0.1, 9),
    (crocus(4).build("Krokus lila"), 0.24, 0.12, 4), (crocus(5, (0.98, 0.72, 0.08)).build("Krokus gelb"), 0.24, 0.12, 3),
    (crocus(6, (0.95, 0.93, 0.9)).build("Krokus weiss"), 0.24, 0.12, 2),
    (thrift(7).build("Grasnelke"), 0.3, 0.16, 6), (thrift(8, (0.98, 0.6, 0.75)).build("Grasnelke hell"), 0.28, 0.16, 3),
    (posy(9).build("Polster blau"), 0.42, 0.2, 5), (posy(10, (0.95, 0.94, 0.9)).build("Polster weiss"), 0.4, 0.2, 3),
    (posy(11, (0.98, 0.5, 0.2), (0.6, 0.2, 0.05)).build("Polster orange"), 0.4, 0.2, 2),
]
weights = np.array([k[3] for k in KINDS], float)
occupied = [(w["home"][0], w["home"][1], 0.55 * w["size"]) for w in SHEEP] + [(HX, HY, 0.6), (BX, BY, 0.4)]
spots, cells, flowers = 0, {}, 0
for _ in range(3000 if DRAFT else 15000):
    near = rng.random() < 0.62
    if near:
        y = rng.uniform(-26, 16)
        x = float(np.interp(y, PATH[:, 1], PATH[:, 0])) + rng.normal(0, 4.5)
    else:
        x, y = rng.uniform(-45, 45), rng.uniform(-75, 17)
    if abs(x - float(way_x(y))) < 0.55 and y < -1.5:
        continue
    pick = rng.choice(len(KINDS), p=weights / weights.sum())
    stage = abs(x - HX) < 3.4 and -5.6 < y < 1.4
    if stage and (3 <= pick <= 7 or rng.random() < 0.45):
        continue
    mesh, size, radius, _ = KINDS[pick]
    far = 1 + 1.2 * float(smooth(-16, -45, y)) + 0.8 * float(smooth(14, 30, abs(x - np.interp(y, PATH[:, 1], PATH[:, 0]))))
    s = size * rng.uniform(0.8, 1.25) * far * (0.72 + 0.28 * float(smooth(3, 9, math.hypot(x - HX, y - HY))))
    if any(math.hypot(x - a, y - b) < g + radius for a, b, g in occupied):
        continue
    if END.y - 0.5 < y < END.y + 2.2 and abs(x - END.x) < 0.9:
        continue
    c = (int(x // 1.5), int(y // 1.5))
    if any(math.hypot(x - a, y - b) < radius * far + g for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b, g in cells.get((c[0] + i, c[1] + j), [])):
        continue
    cells.setdefault(c, []).append((x, y, radius * far))
    place(mesh, (x, y, gz(x, y) - 0.01), (rng.normal(0, 0.05), rng.normal(0, 0.05), rng.uniform(0, 6.28)), s)
    flowers += 1
print("Blumen:", flowers)

# ---------------------------------------------------------------- Leuchtturm auf dem Felsen vor der Küste
LX, LY, LH = (-17.0, 112.0, 17.0) if tall else (-57.0, 106.0, 17.0)
RED, CHALK = (0.82, 0.07, 0.05), (0.94, 0.92, 0.87)
tower = Farbnetz()
prof, cols = [], []
for i in range(5):
    z0, z1 = LH * i / 5, LH * (i + 1) / 5
    prof += [(2.5 - 0.95 * z0 / LH, z0), (2.5 - 0.95 * z1 / LH, z1)]
    cols += [RED if i % 2 == 0 else CHALK] * 2
lathe(tower, prof, cols, seg=28)
lathe(tower, [(1.5, LH), (2.35, LH), (2.35, LH + 0.3), (1.4, LH + 0.3)], (0.1, 0.1, 0.12), seg=28)
lathe(tower, [(2.28, LH + 1.15), (2.34, LH + 1.2), (2.28, LH + 1.25)], (0.1, 0.1, 0.12), seg=28)
for k in range(14):
    a = k * 2 * math.pi / 14
    tube(tower, [(math.cos(a) * 2.3, math.sin(a) * 2.3, LH + 0.3), (math.cos(a) * 2.3, math.sin(a) * 2.3, LH + 1.2)], [0.04, 0.04], 4, (0.1, 0.1, 0.12))
lathe(tower, [(1.45, LH + 2.7), (1.75, LH + 2.65), (1.0, LH + 3.6), (0.14, LH + 4.3), (0, LH + 4.3)], RED, seg=28)
blob(tower, (0, 0, LH + 4.5), 0.24, RED)
for z in (3.2, 8.3, 13.2):
    box(tower, (0, -(2.5 - 0.95 * z / LH) + 0.05, z), (0.6, 0.3, 1.0), (0.06, 0.07, 0.1))
box(tower, (0, -2.42, 1.0), (0.9, 0.3, 2.0), (0.1, 0.28, 0.32))
BASE = SEA + 1.2
place(tower.build("Leuchtturm", MATT), (LX, LY, BASE))
lantern = Mesh()
lathe(lantern, [(1.3, LH + 0.3), (1.3, LH + 2.7)], 0, seg=16)
place(lantern.build("Laterne", [BEACON], ()), (LX, LY, BASE))
house = Mesh()
box(house, (5.2, 0.5, 1.5), (5.5, 4.2, 3.0), 0)
ridge = np.array([(2.2, -1.9, 3.0), (8.2, -1.9, 3.0), (8.2, 2.9, 3.0), (2.2, 2.9, 3.0), (2.2, 0.5, 5.0), (8.2, 0.5, 5.0)])
house.add(ridge, [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3, 3), (1, 2, 5, 5)], 1)
for wx in (4.0, 6.4):
    box(house, (wx, -1.62, 1.7), (0.8, 0.1, 0.9), 2)
place(house.build("Wärterhaus", [WALL, ROOF, DARK]), (LX, LY, BASE))
rock = Mesh()
blob(rock, (0, 0, 0), (1, 1, 1), 0, seg=20)
rv = rock.v[0]
rock.v[0] = rv * (1 + 0.2 * np.array([noise.noise(Vector(p * 1.4)) for p in rv]))[:, None]
ROCK = snowy("Fels", (0.16, 0.15, 0.14), (0.4, 0.37, 0.32), 5, 6, 0.3, bump=0.8)
place(rock.build("Fels", [ROCK], (0,)), (LX + 2, LY, SEA - 2.2), scale=(17.0, 12.0, 3.6))

# ---------------------------------------------------------------- Wolken, tief über dem Horizont
def cloud(seed):
    r, out = np.random.default_rng(seed), Mesh()
    n = int(r.integers(5, 8))
    for i in range(n):
        u = (i + 0.5) / n * 2 - 1
        blob(out, (u * 1.15 + r.uniform(-0.1, 0.1), r.uniform(-0.2, 0.2), 0.16 + r.uniform(0, 0.14) * (1 - u * u)), (0.5 + 0.3 * (1 - u * u)) * r.uniform(0.75, 1.1), 0, seg=14)
    for part in out.v:
        part[:, 2] = np.maximum(part[:, 2], -0.05 + 0.06 * np.sin(part[:, 0] * 3))
    return out.build(f"Wolke {seed}", [CLOUD], (0,))


CLOUDS = [cloud(i) for i in range(5)]
SKY = [(-0.5, 900, 105, 62), (-0.22, 1300, 230, 95), (0.03, 1000, 80, 55), (0.24, 1500, 300, 120), (0.42, 1100, 120, 70), (0.66, 1400, 240, 100),
       (0.85, 950, 90, 55), (-0.8, 1200, 190, 90), (1.1, 1300, 150, 80), (-1.1, 1000, 110, 70), (-0.05, 1700, 420, 130)]
for i, (a, d, z, s) in enumerate(SKY):
    place(CLOUDS[i % 5], (math.sin(a) * d, math.cos(a) * d, z), (0, 0, a * -1 + (math.pi if i % 2 else 0)), (s, s * 0.6, s * 0.5))

# ---------------------------------------------------------------- Möwen und Schmetterlinge
def bird():
    b = Farbnetz()
    blob(b, (0, 0, 0), (0.13, 0.36, 0.12), WHITE, seg=10)
    blob(b, (0, -0.34, 0.04), (0.08, 0.1, 0.08), WHITE, seg=8)
    blob(b, (0, -0.46, 0.03), (0.025, 0.07, 0.02), (0.95, 0.65, 0.05), seg=6)
    w = Farbnetz()
    blob(w, (0.42, 0, 0), (0.42, 0.15, 0.02), (0.82, 0.84, 0.88), seg=10)
    blob(w, (0.9, 0.06, 0), (0.22, 0.1, 0.015), (0.1, 0.1, 0.12), seg=8)
    return b.build("Möwe", MATT), w.build("Möwenflügel", MATT)


GULL, GULL_WING = bird()
gulls = []
for i, (gx_, gy_, gz_, s) in enumerate(((LX + 9, LY - 14, 16, 2.4), (LX - 12, LY - 30, 22, 2.2), (LX + 30, LY - 45, 13, 2.0), (24, 55, 15, 1.6), (-9, 34, 9.5, 1.1))):
    root = place(GULL, (gx_, gy_, gz_), (0, 0, 2.2 + i * 1.9), s)
    gulls.append((root, np.array([gx_, gy_, gz_]), [place(GULL_WING, parent=root), place(GULL_WING, scale=(-1.0, 1.0, 1.0), parent=root)]))


def butterfly(color, spot, size=0.42):
    wing = Farbnetz()
    blob(wing, (0.15, 0.06, 0), (0.15, 0.115, 0.004), color, seg=8)
    blob(wing, (0.115, -0.09, 0), (0.105, 0.09, 0.004), np.asarray(color) * 0.8, seg=8)
    blob(wing, (0.19, 0.08, 0.004), (0.05, 0.04, 0.003), spot, seg=6)
    wing = wing.build("Flügel", MATT)
    b = Farbnetz()
    blob(b, (0, 0, 0), (0.022, 0.13, 0.022), (0.05, 0.035, 0.03), seg=8)
    root = place(b.build("Falter", MATT), (0, 0, -50), scale=size)
    return root, [place(wing, parent=root), place(wing, scale=(-1.0, 1.0, 1.0), parent=root)]


# Falter, Mitte seiner Schleife, Ausschlag, Umläufe je Schleife in x, y, z
BUTTERFLIES = [
    (butterfly((0.98, 0.55, 0.05), (0.1, 0.05, 0.03)), (-1.9 * K, -0.9, 0.75), (0.5, 0.4, 0.2), (1, 2, 3)),
    (butterfly((0.9, 0.92, 0.98), (0.2, 0.4, 0.9)), (1.7 * K, 1.6, 1.1), (0.6, 0.5, 0.25), (2, 1, 3)),
    (butterfly((0.98, 0.45, 0.65), (0.98, 0.9, 0.4)), (-0.2, 3.2, 1.3), (0.7, 0.4, 0.2), (1, 1, 2)),
]
CROSSING = [  # Falter, erstes und letztes Bild seines Wegs, Start, Ziel: sie kreuzen den Flug
    (butterfly((0.98, 0.8, 0.1), (0.9, 0.3, 0.1), 1.1), 0, 90, (-16.0, -55.0, 17.0), (-9.5, -50.0, 18.6)),
    (butterfly((0.4, 0.7, 0.98), (0.95, 0.95, 0.98), 0.9), 70, 150, (-4.0, -29.0, 6.2), (-9.5, -25.0, 7.0)),
    (butterfly((0.98, 0.4, 0.3), (0.99, 0.9, 0.3), 0.7), 120, 195, (-5.5, -17.0, 3.6), (-0.5, -15.0, 4.3)),
]

# ---------------------------------------------------------------- Licht
world = bpy.data.worlds.new("Ostermittag")
scene.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
tc, sp, ramp = wn.new("ShaderNodeTexCoord"), wn.new("ShaderNodeSeparateXYZ"), wn.new("ShaderNodeValToRGB")
wl.new(tc.outputs["Generated"], sp.inputs[0])
wl.new(sp.outputs["Z"], ramp.inputs[0])
stops = [(0.0, (0.72, 0.88, 1.0)), (0.06, (0.5, 0.76, 1.0)), (0.22, (0.2, 0.5, 0.97)), (0.5, (0.08, 0.3, 0.86)), (1.0, (0.04, 0.2, 0.7))]
ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = stops[0][0], (*stops[0][1], 1)
ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = stops[-1][0], (*stops[-1][1], 1)
for pos, c in stops[1:-1]:
    ramp.color_ramp.elements.new(pos).color = (*c, 1)
wl.new(ramp.outputs[0], wn["Background"].inputs[0])
wn["Background"].inputs[1].default_value = 1.15

sun_data = bpy.data.lights.new("Sonne", "SUN")
sun_data.color, sun_data.angle, sun_data.energy = (1.0, 0.93, 0.8), 0.035, 5.2
sun = bpy.data.objects.new("Sonne", sun_data)
sun.rotation_euler = Vector((0.5, 0.62, -0.62)).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(sun)
fill_data = bpy.data.lights.new("Himmelslicht", "SUN")
fill_data.color, fill_data.angle, fill_data.use_shadow, fill_data.energy = (0.7, 0.82, 1.0), 0.6, False, 1.1
fill = bpy.data.objects.new("Himmelslicht", fill_data)
fill.rotation_euler = Vector((-0.6, 0.5, -0.6)).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(fill)

# ---------------------------------------------------------------- Kamera und Bewegung
cam, cam_data = camera()
cam_data.clip_end = 12000
cam_data.dof.use_dof = True
cam_data.dof.aperture_fstop = 1.1
FOCUS_END = (Vector((HX, HY, 0.9)) - END).length
VIEW = os.environ.get("SCHAF_BLICK")
if VIEW:
    VIEW = [float(v) for v in VIEW.split(",")]


def spring(u, speed=10.0, swing=21.0):
    """Schnellt von 0 auf 1 und federt nach."""
    return 0.0 if u <= 0 else 1 - math.exp(-speed * u) * math.cos(swing * u)


def pulse(f, start, length):
    """Ein Hüpfer: 0, hoch, wieder 0."""
    u = (f - start) / length
    return math.sin(math.pi * u) if 0 < u < 1 else 0.0


def quat(direction, roll=0.0):
    """Drehung eines Arms, der in Ruhe nach unten hängt, in die Richtung."""
    q = Vector(direction).normalized().to_track_quat("-Z", "Y")
    return q @ Matrix.Rotation(roll, 3, "Z").to_quaternion()


MASK_UP, MASK_DOWN = Vector((-0.14, -0.3, -0.16)), Vector((0.72, -0.3, 0.55))
EGG_REST, EGG_UP = Vector((0.0, -0.25, -1.0)), Vector((-0.62, -0.32, 0.72))
SHOULDER_MASK = Vector((0.24, -0.03, SHOULDER))
hare_yaw = math.atan2(END.x - HX, -(END.y - HY)) * 0.6  # der Hase schaut am Ende ein wenig zur Kamera

prev = None
for f in range(FILM + LOOP + 1):
    t = min(f / FLIGHT, 1)
    pos = Vector(spline(KEYS, t))
    ahead = Vector(spline(KEYS, min(t + 0.1, 1))) + Vector((0, 3.4, 0))
    ahead.z -= 0.5 * (1 - t)
    look = ahead.lerp(AIM_END, float(smooth(0.6, 0.95, t)))
    lens = LENS - 3 * (1 - float(smooth(0.3, 1, t)))
    if VIEW:
        pos, look, lens = Vector(VIEW[:3]), Vector(VIEW[3:6]), VIEW[6]
    q = (look - pos).to_track_quat("-Z", "Y")
    e = q.to_euler("XYZ", prev) if prev else q.to_euler()
    prev = e
    cam.location, cam.rotation_euler = pos, e
    cam_data.lens = lens
    cam_data.dof.focus_distance = (look - pos).length if VIEW else 30 + (FOCUS_END - 30) * float(smooth(0.3, 0.97, t))
    key(cam, "location", f), key(cam, "rotation_euler", f), key(cam_data, "lens", f), key(cam_data.dof, "focus_distance", f)

    phase = 2 * math.pi * (f - FILM) / LOOP
    party = float(smooth(REVEAL + 8, FILM, f))  # blendet die Bewegung der Schleife ein
    shown = float(smooth(REVEAL - 9, REVEAL + 1, f))  # Maske weg
    peek = float(smooth(PEEK, PEEK + 7, f)) * (1 - float(smooth(PEEK + 20, PEEK + 28, f)))
    up_l, up_r = spring((f - EAR_L) / FPS), spring((f - EAR_R) / FPS)

    # Der Hase: Ohren, Maske, Ei
    for ear, up, side, wig in zip(hare_ears, (up_l, up_r), (-1, 1), (0.0, 2.1)):
        wiggle = party * (0.16 * math.sin(phase * 2 + wig) + 0.05 * math.sin(phase * 4 + wig))
        ear.rotation_euler = (-2.45 + (2.45 - 0.1) * up + wiggle, side * (0.05 + 0.2 * up) + 0.5 * wiggle * side, 0)
        key(ear, "rotation_euler", f)
    hop = 0.07 * pulse(f, REVEAL - 4, 12) + 0.03 * party * abs(math.sin(phase))
    hare.location = (HX, HY, gz(HX, HY) + hop)
    hare.rotation_euler = (0, 0.03 * party * math.sin(phase), hare_yaw * shown)
    hare_head.rotation_euler = (-0.1 * shown + 0.04 * party * math.sin(phase * 2), -0.22 * peek + 0.07 * party * math.sin(phase), 0.1 * peek)
    swing_out = shown + 0.06 * party * math.sin(phase * 2)
    arm_dir = MASK_UP.lerp(MASK_DOWN, swing_out)
    MASK_ARM.rotation_quaternion = quat(arm_dir)
    mask_pivot.location = SHOULDER_MASK + arm_dir.normalized() * ARM
    mask_pivot.rotation_euler = (0.1 * shown, 0.42 * peek + 0.42 * swing_out, -0.3 * shown)
    wave = shown + 0.1 * party * math.sin(phase * 2 + 1)
    EGG_ARM.rotation_quaternion = quat(EGG_REST.lerp(EGG_UP, float(smooth(REVEAL - 6, REVEAL + 3, f)) + 0.12 * party * math.sin(phase * 2 + 1)), 0.4 * wave)
    key(hare, "location", f), key(hare, "rotation_euler", f), key(hare_head, "rotation_euler", f)
    key(MASK_ARM, "rotation_quaternion", f), key(EGG_ARM, "rotation_quaternion", f), key(mask_pivot, "location", f), key(mask_pivot, "rotation_euler", f)

    # Küken 2 sucht den Horizont ab, erschrickt vor jedem Ohr und hüpft dann vor Freude
    scan = 0.85 * math.sin(f * 0.05) * (1 - float(smooth(EAR_L - 6, EAR_L, f)))
    startle = 1.1 * float(smooth(EAR_L, EAR_L + 4, f)) * (1 - float(smooth(EAR_R, EAR_R + 4, f))) - 1.1 * float(smooth(EAR_R, EAR_R + 4, f)) * (1 - shown)
    lookout.rotation_euler = (0.5 * shown * (1 - party) + 0.1 * party * math.sin(phase * 2), 0, scan - startle + 0.35 * party * math.sin(phase))
    lookout.location = (0, 0.04, 0.35 + 0.05 * pulse(f, EAR_L, 8) + 0.05 * pulse(f, EAR_R, 8) + 0.09 * pulse(f, REVEAL, 10) + 0.07 * party * abs(math.sin(phase * 2)))
    key(lookout, "rotation_euler", f), key(lookout, "location", f)

    # Küken 1 watschelt der Spur nach bis vor den Hasen und macht dann einen Satz
    go = float(smooth(150, 240, f))
    p = SNIFF_A + (SNIFF_B - SNIFF_A) * go
    step = f * 0.75
    walking = 1.0 if 150 < f < 240 else 0.0
    heading = math.atan2(SNIFF_B[0] - SNIFF_A[0], -(SNIFF_B[1] - SNIFF_A[1])) + math.pi
    up = float(smooth(238, 250, f))
    sniffer.location = (p[0], p[1], gz(*p) + 0.02 * walking * abs(math.sin(step)) + 0.16 * pulse(f, REVEAL, 11) + 0.08 * party * abs(math.sin(phase * 2 + 0.6)))
    sniffer.rotation_euler = (0.28 * (1 - up) * (0.6 + 0.4 * math.sin(f * 0.11)) - 0.3 * up, 0.13 * walking * math.sin(step) + 0.08 * party * math.sin(phase * 2),
                              heading - math.pi + math.pi + 0.1 * math.sin(f * 0.07) * (1 - up))
    key(sniffer, "location", f), key(sniffer, "rotation_euler", f)
    sy = SCOUT_Y[0] + (SCOUT_Y[1] - SCOUT_Y[0]) * min(f / 110, 1)
    sx = float(way_x(sy)) - 0.15
    moving = 1.0 if f < 110 else 0.0
    scout.location = (sx, sy, gz(sx, sy) + 0.035 * moving * abs(math.sin(step)))
    scout.rotation_euler = (0.3 * (0.6 + 0.4 * math.sin(f * 0.12)), 0.13 * moving * math.sin(step), math.pi + 0.25 * math.sin(f * 0.06) * moving)
    key(scout, "location", f), key(scout, "rotation_euler", f)

    # Die Schafe kauen, die Nachbarn machen einen Satz und alle in der Nähe sehen den Hasen an
    for who in SHEEP:
        root, head, s = who["root"], who["head"], who["shift"]
        x, y, z = who["home"]
        yaw, pitch, jump = who["yaw"], who["pitch"], 0.0
        for neighbour, towards in NEIGHBOURS:
            if who is neighbour:
                g = float(smooth(REVEAL, REVEAL + 7, f))
                yaw, pitch = yaw + (towards - yaw) * g, pitch * (1 - g) - 0.12 * g
                jump = 0.2 * pulse(f, REVEAL + 1, 11)
                root.rotation_euler = (0, 0, who["turn"] + 0.25 * np.sign(towards) * g)
                key(root, "rotation_euler", f)
        if any(who is w for w in WATCHERS):
            g = float(smooth(REVEAL + 4 + 3 * s, REVEAL + 16 + 3 * s, f))
            to_hare = math.atan2(HX - x, -(HY - y)) - who["turn"]
            to_hare = (to_hare + math.pi) % (2 * math.pi) - math.pi
            yaw, pitch = yaw + (float(np.clip(to_hare, -1.2, 1.2)) - yaw) * g, pitch * (1 - 0.85 * g)
        root.location = (x, y, z + jump * who["size"])
        head.rotation_euler = (pitch + 0.035 * math.sin(phase * 3 + s), 0.05 * math.sin(phase + s), yaw + 0.04 * math.sin(phase + 2 * s))
        who["tail"].rotation_euler = (0, 0, 0.5 * math.sin(phase * 4 + s))
        key(root, "location", f), key(head, "rotation_euler", f), key(who["tail"], "rotation_euler", f)
    lamb["root"].location = (lamb["home"][0], lamb["home"][1], lamb["home"][2] + 0.1 * abs(math.sin(phase * 2)))
    key(lamb["root"], "location", f)

    for i, (root, home, wings) in enumerate(gulls):
        root.location = tuple(home + np.array([1.5 * math.sin(phase + i), 0.8 * math.sin(phase + i * 2), 0.9 * math.sin(phase + i * 1.3)]))
        root.rotation_euler = (0.1 * math.sin(phase + i), 0.12 * math.sin(phase + i * 2), 2.2 + i * 1.9)
        flap = 0.25 * math.sin(phase * 3 + i * 2)
        wings[0].rotation_euler, wings[1].rotation_euler = (0, -flap, 0), (0, flap, 0)
        key(root, "location", f), key(root, "rotation_euler", f), key(wings[0], "rotation_euler", f), key(wings[1], "rotation_euler", f)
    for i, ((root, wings), mid, reach, turns) in enumerate(BUTTERFLIES):
        d = np.array([reach[k] * math.sin(phase * turns[k] + i * 1.3 + k) for k in range(3)])
        v = np.array([reach[k] * turns[k] * math.cos(phase * turns[k] + i * 1.3 + k) for k in range(2)])
        root.location = tuple(np.array(mid) + d + np.array([0, 0, gz(mid[0], mid[1])]))
        root.rotation_euler = (0.25, 0, math.atan2(v[1], v[0]) - math.pi / 2)
        flap = 0.35 + 0.95 * math.sin(phase * 15 + i * 2)
        wings[0].rotation_euler, wings[1].rotation_euler = (0, -flap, 0), (0, flap, 0)
        key(root, "location", f), key(root, "rotation_euler", f), key(wings[0], "rotation_euler", f), key(wings[1], "rotation_euler", f)
    for i, ((root, wings), f0, f1, a, b) in enumerate(CROSSING):
        u = (f - f0) / (f1 - f0)
        a, b = np.asarray(a, float), np.asarray(b, float)
        wobble = np.array([0.35 * math.sin(u * 9 + i), 0.2 * math.sin(u * 6 + i * 2), 0.3 * math.sin(u * 13 + i * 3)])
        root.location = tuple(a + (b - a) * u + wobble) if f < f1 + 60 else (0, 0, -50)
        root.rotation_euler = (0.25, 0, math.atan2(b[1] - a[1], b[0] - a[0]) - math.pi / 2 + 0.3 * math.sin(u * 9 + i))
        flap = 0.35 + 0.95 * math.sin(f * 1.9 + i * 2)
        wings[0].rotation_euler, wings[1].rotation_euler = (0, -flap, 0), (0, flap, 0)
        key(root, "location", f), key(root, "rotation_euler", f), key(wings[0], "rotation_euler", f), key(wings[1], "rotation_euler", f)


def render_day(exposure):
    """Wie render() aus bausteine.py, aber für helles Tageslicht: kräftige Farben, kaum Schein."""
    scene.render.engine = "BLENDER_EEVEE"
    ee = scene.eevee
    ee.taa_render_samples = opt.samples
    ee.use_shadows = True
    ee.shadow_resolution_scale = 0.5
    ee.shadow_pool_size = "1024"
    ee.shadow_ray_count, ee.shadow_step_count = 1, 4
    ee.use_raytracing = False
    ee.use_fast_gi = True
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.35
    ee.motion_blur_steps = 1
    scene.render.fps = FPS
    scene.render.resolution_x, scene.render.resolution_y = SIZES[opt.format]
    scene.render.resolution_percentage = opt.scale
    scene.view_settings.view_transform = os.environ.get("SCHAF_ANSICHT", "Standard")  # AgX macht die bunten Eier blass
    scene.view_settings.look = os.environ.get("SCHAF_LOOK", "Medium High Contrast")
    scene.view_settings.exposure = exposure
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.compression = 15
    frames = [int(x) for x in opt.frames.split(",")] if opt.frames else range(opt.range[0], opt.range[1] + 1)
    for f in frames:
        scene.frame_set(f)
        scene.render.filepath = f"{opt.out}/{opt.format}_{f:04d}.png"
        bpy.ops.render.render(write_still=True)


render_day(float(os.environ.get("SCHAF_BELICHTUNG", "-0.5")))

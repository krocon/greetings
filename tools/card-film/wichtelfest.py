"""Baut und rendert den Kartenfilm "Wichtelfest": Flug über eine Blumenwiese zum Geburtstagsfest der Wichtel.

Die erste Karte ohne Winter: Sommerabend, Blüten, Lichterkette und eine Torte auf dem Baumstumpf.
Wichtel, Blumen und alle Dinge sind eigene Formen aus Code. Aufruf und Bausteine siehe bausteine.py.
Maßstab: Ein Wichtel ist etwa eine Einheit groß, Gras und Blumen sind für ihn ein Wald.
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bausteine import *  # noqa: E402,F403  bringt auch bpy, math, np und Vector mit

rng = np.random.default_rng(7)
random.seed(7)
tall = opt.format == "tall"
UP = np.array([0, 0, 1.0])
# Schneller Entwurf: WICHTEL_ENTWURF=1 lässt den größten Teil von Gras und Blumen weg.
DRAFT = bool(os.environ.get("WICHTEL_ENTWURF"))

# ---------------------------------------------------------------- Kamerapfad
END = Vector((0.0, -9.4, 1.5)) if tall else Vector((0.45, -7.8, 1.45))
AIM_END = Vector((0.0, 0.3, 3.0)) if tall else Vector((2.0, 0.3, 2.0))
LENS = 26 if tall else 27
# Zeit (0 bis 1), Position. Erst hoch über der Wiese, dann hinab zwischen die Blüten und den Trittsteinen nach zum Fest.
KEYS = [(0.0, (-6.5, -50, 12.5)), (0.2, (-8.0, -40.5, 10.2)), (0.42, (-6.5, -29, 6.0)), (0.58, (-4.0, -20.5, 3.0)),
        (0.7, (-2.2, -15.5, 2.05)), (0.84, (-0.7, -11.3, 1.65)), (1.0, tuple(END))]
FLIGHT = 262
PATH = np.array([spline(KEYS, t) for t in np.linspace(0, 1, 400)])
# Der Trampelpfad liegt unter der Flugbahn und führt bis an den Festplatz.
WAY = np.vstack([PATH[PATH[:, 1] < -12.5][:, :2], [(-0.35, -9.0), (0.0, -5.0), (0.0, -3.2)]])


def way_x(y):
    return np.interp(y, WAY[:, 1], WAY[:, 0])


# ---------------------------------------------------------------- Farben und Materialien
def colored(name, rough=0.55, through=0.0, sheen=0.2):
    """Material, das die Farbe je Punkt aus dem Attribut "Farbe" nimmt. through lässt Gegenlicht durchscheinen."""
    mat, n, l, bsdf = material(name)
    ca = n.new("ShaderNodeAttribute")
    ca.attribute_name = "Farbe"
    l.new(ca.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Sheen Weight"].default_value = sheen
    if through:
        tr, mix = n.new("ShaderNodeBsdfTranslucent"), n.new("ShaderNodeMixShader")
        l.new(ca.outputs["Color"], tr.inputs["Color"])
        mix.inputs[0].default_value = through
        l.new(bsdf.outputs[0], mix.inputs[1])
        l.new(tr.outputs[0], mix.inputs[2])
        l.new(mix.outputs[0], n["Material Output"].inputs["Surface"])
    return mat


PLANT = colored("Pflanze", 0.5, 0.35)
MATT = colored("Farbe matt", 0.7)
GLOSS = colored("Farbe glatt", 0.22, sheen=0.0)
# snowy() mit unerreichbarer Schneegrenze ist einfach eine zweifarbige, raue Fläche.
MEADOW = snowy("Wiese", (0.018, 0.05, 0.012), (0.07, 0.11, 0.025), 5, 6, 0.55, bump=0.3)
STONE = snowy("Trittstein", (0.1, 0.09, 0.085), (0.34, 0.31, 0.27), 5, 6, 3.2, bump=0.9)
WOOD_BARK = snowy("Borke", (0.03, 0.018, 0.012), (0.19, 0.11, 0.065), 5, 6, 2.4, bump=0.9, stretch=(3.5, 3.5, 0.6))
TWIG = snowy("Ast", (0.07, 0.04, 0.02), (0.22, 0.14, 0.08), 5, 6, 6, bump=0.4, stretch=(4, 4, 0.5))
HEDGE = snowy("Hecke", (0.006, 0.022, 0.012), (0.03, 0.075, 0.025), 5, 6, 0.35, bump=0.6)
STRING = plain("Schnur", (0.05, 0.04, 0.03), 0.8)
THREAD = plain("Ballonschnur", (0.7, 0.66, 0.58), 0.8)
BULB = glow_material("Lichterkette", (1.0, 0.6, 0.22), 11)
BULB_ROSE = glow_material("Lichterkette rosa", (1.0, 0.22, 0.26), 9)
BULB_MINT = glow_material("Lichterkette mint", (0.25, 1.0, 0.55), 6)
CANDLE = glow_material("Kerzenflamme", (1.0, 0.6, 0.2), 30)
PAPER_GLOW = [glow_material("Lampion orange", (1.0, 0.36, 0.07), 2.0), glow_material("Lampion rosa", (1.0, 0.18, 0.24), 2.0),
              glow_material("Lampion gelb", (1.0, 0.62, 0.14), 2.0)]
GLOWS = [BULB, BULB_ROSE, BULB_MINT, CANDLE, *PAPER_GLOW]
FIREFLY = plain("Glühwürmchen", (0.75, 1.0, 0.3), 1, 0, 7)
MATCH_FLAME = plain("Streichholzflamme", (1.0, 0.62, 0.22), 1, 0, 34)

GREENS = [(0.045, 0.15, 0.03), (0.07, 0.2, 0.04), (0.035, 0.12, 0.05), (0.09, 0.19, 0.03)]


def wood_rings():
    mat, n, l, bsdf = material("Stumpfholz")
    coord, wave, ramp = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeTexWave"), n.new("ShaderNodeValToRGB")
    wave.wave_type, wave.rings_direction = "RINGS", "Z"
    wave.inputs["Scale"].default_value, wave.inputs["Distortion"].default_value = 2.6, 1.8
    wave.inputs["Detail"].default_value, wave.inputs["Detail Scale"].default_value = 3, 1.5
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (0.2, 0.11, 0.05, 1), (0.5, 0.33, 0.17, 1)
    l.new(coord.outputs["Object"], wave.inputs["Vector"])
    l.new(wave.outputs["Fac"], ramp.inputs[0])
    l.new(ramp.outputs[0], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.75
    return mat


WOOD_TOP = wood_rings()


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
        me = super().build(name, [mat or PLANT], (0,))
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
    rad = prof[:, 0][:, None] * (1 + wave * np.cos(lobes * th)[None, :] * np.linspace(0, 1, len(prof))[:, None])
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


def stem(m, r, height, lean=0.12, radius=0.035, color=None, n=6):
    """Leicht gebogener Stängel. Liefert seine Punkte und die Richtung an der Spitze."""
    a = r.uniform(0, 2 * math.pi)
    d = np.array([math.cos(a), math.sin(a), 0]) * lean * height
    s = np.linspace(0, 1, n)
    pts = d[None, :] * (s ** 2)[:, None] + UP[None, :] * (height * s)[:, None]
    tube(m, pts, np.linspace(radius, radius * 0.55, n), 6, color or GREENS[0], steps=2)
    tangent = pts[-1] - pts[-2]
    return pts, tangent / np.linalg.norm(tangent)


def along(pts, s):
    """Punkt bei Anteil s (0 bis 1) auf einem Stängel."""
    x = s * (len(pts) - 1)
    i = min(int(x), len(pts) - 2)
    return pts[i] + (pts[i + 1] - pts[i]) * (x - i)


def shade(color, r, spread=0.12):
    return tuple(np.clip(np.asarray(color) * r.uniform(1 - spread, 1 + spread, 3), 0, 1))


# ---------------------------------------------------------------- Blumen
def daisy(seed, height=2.3, petals=15, size=0.36, color=(0.9, 0.88, 0.82), heart=(0.9, 0.55, 0.04)):
    r, m = np.random.default_rng(seed), Farbnetz()
    pts, tan = stem(m, r, height)
    f = frame(tan + np.array([r.uniform(-0.25, 0.25), -0.55, 0.2]))
    c = pts[-1]
    k = size / 0.36
    lathe(m, np.array([(0, 0.075), (0.07, 0.065), (0.115, 0.03), (0.125, -0.01), (0, -0.05)]) * k, heart, c, f, 10)
    for i in range(petals):
        turn = f @ rot("Z", 2 * math.pi * i / petals + r.uniform(-0.08, 0.08)) @ rot("Y", -r.uniform(0.02, 0.3))
        blob(m, c + turn @ np.array([0.1 * k + size * 0.5, 0, 0]), (size * 0.5, size * 0.13, 0.014), shade(color, r, 0.05), turn, 6)
    for i in range(4):
        leaf(m, along(pts, 0.12 + 0.17 * i), r.uniform(0, 6.28), r.uniform(0.35, 0.6), 0.09, GREENS[i % 3], 0.7, 0.6)
    return m


def poppy(seed, height=2.7, color=(0.78, 0.05, 0.025), size=0.46):
    r, m = np.random.default_rng(seed), Farbnetz()
    pts, tan = stem(m, r, height, 0.16, 0.028)
    f = frame(tan + np.array([r.uniform(-0.2, 0.2), -0.4, 0.5]))
    c = pts[-1]
    for i in range(5):
        turn = f @ rot("Z", 2 * math.pi * i / 5 + r.uniform(-0.15, 0.15)) @ rot("Y", -r.uniform(0.75, 1.05))
        blob(m, c + turn @ np.array([size * 0.42, 0, 0]), (size * 0.5, size * 0.52, size * 0.05), shade(color, r, 0.1), turn, 10)
    blob(m, c + f @ np.array([0, 0, 0.05]), (0.075, 0.075, 0.09), (0.02, 0.025, 0.012), f)
    for i in range(10):
        a = i * 0.628
        blob(m, c + f @ np.array([math.cos(a) * 0.11, math.sin(a) * 0.11, 0.07]), 0.022, (0.9, 0.7, 0.08), seg=5)
    for i in range(5):
        leaf(m, along(pts, 0.05 + 0.1 * i), r.uniform(0, 6.28), r.uniform(0.5, 0.85), 0.13, GREENS[(i + 1) % 3], 0.8, 0.8)
    # Knospe an einem eigenen, nickenden Stiel
    a = r.uniform(0, 6.28)
    bud = [(0, 0, 0), (0.15 * math.cos(a), 0.15 * math.sin(a), height * 0.5), (0.4 * math.cos(a), 0.4 * math.sin(a), height * 0.72),
           (0.52 * math.cos(a), 0.52 * math.sin(a), height * 0.66)]
    tube(m, bud, [0.022] * 4, 5, GREENS[2], steps=4)
    blob(m, np.array(bud[-1]) - np.array([0, 0, 0.1]), (0.07, 0.07, 0.12), GREENS[1])
    return m


def tulip(seed, height=2.1, color=(0.85, 0.2, 0.35)):
    r, m = np.random.default_rng(seed), Farbnetz()
    pts, tan = stem(m, r, height, 0.06, 0.04)
    f = frame(tan + np.array([0, -0.12, 0]))
    prof = np.array([(0.02, 0), (0.12, 0.035), (0.19, 0.17), (0.19, 0.33), (0.14, 0.47), (0.085, 0.53)])
    cols = np.linspace(np.asarray(color) * 0.7 + np.array([0.12, 0.12, 0.02]), np.asarray(color), len(prof))
    lathe(m, prof, cols, pts[-1], f, 12, 3, 0.13)
    lathe(m, prof * (0.86, 1.04), np.asarray(color) * 0.8, pts[-1], f @ rot("Z", 1.05), 12, 3, 0.13)
    for i in range(3):
        leaf(m, (0, 0, 0.02), r.uniform(0, 6.28), r.uniform(1.1, 1.5), 0.17, GREENS[i], 1.25, 0.55, 0.5, 7)
    return m


def bells(seed, height=3.0, count=7, color=(0.3, 0.22, 0.8), size=0.2, arch=0.3, around=False):
    """Glockenblume (gebogen, Glocken zu einer Seite) oder Fingerhut (aufrecht, Glocken rundum)."""
    r, m = np.random.default_rng(seed), Farbnetz()
    pts, tan = stem(m, r, height, arch, 0.04)
    lean = math.atan2(pts[-1][1], pts[-1][0])
    for i in range(count):
        u = i / (count - 1)
        p = along(pts, 0.42 + 0.56 * u)
        a = (i * 2.4 if around else lean + r.uniform(-0.9, 0.9))
        d = np.array([math.cos(a), math.sin(a), -0.75 + 0.5 * u if around else -1.4])
        f = frame(d)
        k = size / 0.2 * (1 - 0.45 * u)
        prof = np.array([(0.025, 0), (0.07, 0.04), (0.095, 0.14), (0.105, 0.25), (0.14, 0.32), (0.17, 0.345)]) * k
        cols = np.linspace(np.asarray(color) * 0.75, np.minimum(np.asarray(color) * 1.25 + 0.06, 1), len(prof))
        start = p + d / np.linalg.norm(d) * 0.05
        lathe(m, prof, cols, start, f, 8, 5, 0.1)
        blob(m, start + f @ np.array([0, 0, 0.2 * k]), (0.03 * k, 0.03 * k, 0.12 * k), (0.95, 0.85, 0.5), f, 5)
    for i in range(5):
        leaf(m, along(pts, 0.04 + 0.08 * i), r.uniform(0, 6.28), r.uniform(0.6, 1.0), 0.16, GREENS[i % 4], 0.7, 0.7)
    return m


def lupin(seed, height=3.3, color=(0.4, 0.17, 0.72), tip=(0.88, 0.62, 0.85)):
    r, m = np.random.default_rng(seed), Farbnetz()
    pts, tan = stem(m, r, height, 0.07, 0.04)
    n = 74
    for i in range(n):
        u = i / (n - 1)
        p = along(pts, 0.44 + 0.56 * u)
        a, ring = i * 2.4, 0.15 * (1 - 0.82 * u) + 0.015
        size = 0.06 * (1 - 0.62 * u) + 0.014
        col = np.asarray(color) * (1 - u ** 2) + np.asarray(tip) * u ** 2
        blob(m, p + np.array([math.cos(a) * ring, math.sin(a) * ring, 0]), (size, size, size * 1.25), shade(col, r, 0.08), seg=6)
    for i in range(3):
        p, a0 = along(pts, 0.1 + 0.11 * i), r.uniform(0, 6.28)
        hub = p + np.array([math.cos(a0) * 0.32, math.sin(a0) * 0.32, 0.22])
        tube(m, [p, hub], [0.016, 0.012], 4, GREENS[1])
        for j in range(7):
            leaf(m, hub, a0 + (j - 3) * 0.75, 0.42, 0.055, GREENS[(i + j) % 3], 0.15, 0.35, 0.3, 5)
    return m


def allium(seed, height=3.1, color=(0.46, 0.2, 0.66), size=0.38):
    r, m = np.random.default_rng(seed), Farbnetz()
    pts, tan = stem(m, r, height, 0.04, 0.045)
    c = pts[-1] + UP * size * 0.6
    blob(m, c, size * 0.78, np.asarray(color) * 0.55, seg=10)
    for i in range(70):
        z = 1 - 2 * (i + 0.5) / 70
        a, q = i * 2.39996, math.sqrt(1 - z * z)
        blob(m, c + np.array([math.cos(a) * q, math.sin(a) * q, z]) * size * 0.86, size * 0.2, shade(color, r, 0.18), seg=5)
    for i in range(3):
        leaf(m, (0, 0, 0.02), r.uniform(0, 6.28), r.uniform(1.0, 1.4), 0.1, GREENS[i], 1.1, 0.75, 0.4, 7)
    return m


def sunflower(seed, height=5.2):
    r, m = np.random.default_rng(seed), Farbnetz()
    pts, tan = stem(m, r, height, 0.05, 0.085, GREENS[1])
    f = frame(np.array([r.uniform(-0.25, 0.25), -1, 0.22]))
    c = pts[-1] + f @ np.array([0, 0, 0.08])
    lathe(m, [(0, 0.09), (0.2, 0.085), (0.37, 0.05), (0.43, -0.02), (0.3, -0.12), (0, -0.16)],
          [(0.1, 0.05, 0.02), (0.13, 0.06, 0.02), (0.22, 0.11, 0.03), (0.2, 0.12, 0.03), GREENS[0], GREENS[0]], c, f, 16)
    for layer, (n, reach, lift) in enumerate(((21, 0.36, 0.1), (21, 0.3, 0.28))):
        for i in range(n):
            turn = f @ rot("Z", 2 * math.pi * (i + 0.5 * layer) / n + r.uniform(-0.05, 0.05)) @ rot("Y", -lift - r.uniform(0, 0.12))
            blob(m, c + turn @ np.array([0.4 + reach * 0.75, 0, 0]), (reach, 0.095, 0.016), shade((0.95, 0.6, 0.04), r, 0.07), turn, 6)
    for i in range(7):
        a = i * 2.2 + r.uniform(-0.3, 0.3)
        p = along(pts, 0.18 + 0.1 * i)
        tube(m, [p, p + np.array([math.cos(a) * 0.3, math.sin(a) * 0.3, 0.12])], [0.03, 0.02], 4, GREENS[1])
        leaf(m, p + np.array([math.cos(a) * 0.3, math.sin(a) * 0.3, 0.12]), a, r.uniform(0.75, 1.05), 0.36, GREENS[i % 4], 0.35, 0.75, 0.3, 7)
    return m


def posy(seed, color=(0.2, 0.35, 0.85), heart=(0.95, 0.8, 0.2), count=9):
    """Polster kleiner Blüten dicht am Boden."""
    r, m = np.random.default_rng(seed), Farbnetz()
    for _ in range(count):
        a, d = r.uniform(0, 6.28), r.uniform(0, 0.42)
        base = np.array([math.cos(a) * d, math.sin(a) * d, 0])
        top = base + np.array([r.normal(0, 0.06), r.normal(0, 0.06), r.uniform(0.22, 0.52)])
        tube(m, [base, top], [0.012, 0.009], 4, GREENS[2])
        f = frame(np.array([r.normal(0, 0.3), r.normal(0, 0.3) - 0.3, 1]))
        for i in range(5):
            turn = f @ rot("Z", i * 1.2566)
            blob(m, top + turn @ np.array([0.055, 0, 0]), (0.05, 0.04, 0.012), shade(color, r, 0.1), turn, 6)
        blob(m, top + f @ np.array([0, 0, 0.012]), 0.022, heart, seg=5)
    for _ in range(8):
        a, d = r.uniform(0, 6.28), r.uniform(0.05, 0.4)
        leaf(m, (math.cos(a) * d, math.sin(a) * d, 0.02), a, r.uniform(0.2, 0.36), 0.07, GREENS[int(r.integers(0, 3))], 0.6, 0.7)
    return m


def rosette(seed, reach=1.1, width=0.3):
    """Breite Blätter, die aus dem Boden wachsen."""
    r, m = np.random.default_rng(seed), Farbnetz()
    n = int(r.integers(6, 10))
    for i in range(n):
        leaf(m, (0, 0, 0.02), 2 * math.pi * i / n + r.uniform(-0.3, 0.3), reach * r.uniform(0.7, 1.15), width * r.uniform(0.8, 1.2),
             shade(GREENS[i % 4], r, 0.15), r.uniform(0.7, 1.3), r.uniform(0.8, 1.2), 0.35, 8)
    return m


def toadstool(seed, height=1.4, cap=0.8, color=(0.72, 0.04, 0.03)):
    r, m = np.random.default_rng(seed), Farbnetz()
    cream = (0.86, 0.8, 0.66)
    h = height
    lathe(m, [(0.24 * cap, -0.1), (0.2 * cap, 0.25 * h), (0.15 * cap, 0.7 * h), (0.17 * cap, 0.8 * h)], cream, seg=12)
    lathe(m, [(0.17 * cap, 0.52 * h), (0.27 * cap, 0.47 * h), (0.24 * cap, 0.45 * h)], cream, seg=12, lobes=6, wave=0.12)
    prof = np.array([(0.15 * cap, 0.74 * h), (0.97 * cap, 0.76 * h), (cap, 0.8 * h), (0.93 * cap, 0.9 * h), (0.74 * cap, 1.02 * h),
                     (0.48 * cap, 1.12 * h), (0.2 * cap, 1.18 * h), (0, 1.19 * h)])
    lathe(m, prof, [cream, cream] + [color] * 6, seg=20)
    for _ in range(17):
        i = int(r.integers(2, 6))
        u, a = r.uniform(0, 1), r.uniform(0, 6.28)
        p0, p1 = prof[i], prof[i + 1]
        rad, z = p0[0] + (p1[0] - p0[0]) * u, p0[1] + (p1[1] - p0[1]) * u
        slope = np.array([p1[1] - p0[1], 0, p0[0] - p1[0]])  # Normale im Profil
        normal = np.array([slope[0] * math.cos(a), slope[0] * math.sin(a), slope[2]])
        s = r.uniform(0.05, 0.1) * cap
        blob(m, (rad * math.cos(a), rad * math.sin(a), z), (s, s, s * 0.3), (0.92, 0.9, 0.84), frame(normal), 6)
    return m


def boulder(seed, flat=0.4):
    out = Mesh()
    blob(out, (0, 0, 0), (1, 0.82, flat), 0, seg=12)
    v = out.v[0]
    bump = np.array([noise.noise(Vector(p * 1.6 + seed)) for p in v])
    out.v[0] = v * (1 + 0.22 * bump)[:, None]
    return out.build(f"Stein {seed}", [STONE], (0,))


# ---------------------------------------------------------------- Gelände
def ground(x, y):
    """Fast eben am Festplatz, sanfte Wellen in der Wiese, ringsum ein Wall, der den Horizont verdeckt."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    d = np.hypot(x, y)
    waves = 0.3 * np.sin(x * 0.31 + 1) * np.sin(y * 0.27) + 0.1 * np.sin(x * 0.9 + 0.4 * y) * np.sin(y * 0.8 + 1)
    trodden = smooth(0.5, 2.2, np.abs(x - way_x(y)) + 4 * smooth(-44, -48, y))
    return waves * smooth(4.5, 11, d) * (0.3 + 0.7 * trodden) + 10 * smooth(48, 120, d) + 0.9 * smooth(6, 34, y)


gx = np.sign(np.linspace(-1, 1, 220)) * np.abs(np.linspace(-1, 1, 220)) ** 1.7 * 150
gy = np.concatenate([np.linspace(-150, -56, 40), np.linspace(-55.5, 14, 240), np.linspace(14.5, 190, 60)])
X, Y = np.meshgrid(gx, gy)
terrain = Mesh()
idx = np.arange(X.size).reshape(X.shape)
terrain.add(np.stack([X, Y, ground(X, Y)], -1), np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4))
place(terrain.build("Boden", [MEADOW], (0,)))

# Trittsteine
boulders = [boulder(i) for i in range(5)]
for i, y in enumerate(np.arange(-45, -3.4, 0.95)):
    x = float(way_x(y)) + rng.uniform(-0.28, 0.28)
    s = rng.uniform(0.36, 0.52)
    place(boulders[i % 5], (x, y, float(ground(x, y)) - 0.03), (0, 0, rng.uniform(0, 6.28)), (s, s, s * 0.42))


def clear(x, y, height, radius):
    """Darf hier eine Pflanze dieser Höhe stehen? Festplatz, Trampelpfad, Flugbahn und Blick aufs Fest bleiben frei."""
    low = height < 0.6
    if math.hypot(x, y - 0.6) < (2.6 if low else 4.9):
        return False
    if -46 < y < -3 and abs(x - float(way_x(y))) < 0.75 + (0 if low else radius):
        return False
    if not low and END.y - 1 < y < 1.5 and abs(x - END.x) < 1.0 + (y - END.y + 1) * 0.44:
        return False
    near = np.hypot(PATH[:, 0] - x, PATH[:, 1] - y) < radius + 0.75
    return not bool(np.any(near & (PATH[:, 2] < height + 0.55)))


# ---------------------------------------------------------------- Gras
def grass(count, x_range, y_range, height, width, keep):
    x, y = rng.uniform(*x_range, count), rng.uniform(*y_range, count)
    ok = keep(x, y)
    x, y = x[ok], y[ok]
    n = len(x)
    d = np.hypot(x, y - 0.6)
    short = 0.3 + 0.7 * smooth(3.4, 5.6, d) * smooth(0.5, 1.5, np.abs(x - way_x(y)) + 4 * smooth(-44, -48, y))
    h = height * rng.uniform(0.45, 1.3, n) * short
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
    root, tip = np.array([0.015, 0.055, 0.012]), np.array([0.1, 0.26, 0.035]) * (1 - tone) + np.array([0.2, 0.27, 0.04]) * tone
    cols = root + (tip - root) * (s ** 0.8)[None, :, None, None] * np.ones((1, 1, 2, 1))
    out = Farbnetz()
    out.add(verts, faces, cols.reshape(-1, 3))
    return out


def near_way(x, y):
    return (np.abs(x - np.interp(y, PATH[:, 1], PATH[:, 0])) < 11) & (np.hypot(x, y - 0.6) > 1.9)


def far_field(x, y):
    return ~near_way(x, y) & (np.hypot(x, y) < 62) & (rng.uniform(0, 1, len(x)) < smooth(62, 30, np.hypot(x, y)))


place(grass(26000 if DRAFT else 150000, (-19, 12), (-56, 13), 0.95, 0.035, near_way).build("Gras nah"))
place(grass(16000 if DRAFT else 110000, (-62, 62), (-62, 62), 1.5, 0.075, far_field).build("Gras fern"))

# ---------------------------------------------------------------- Blumenwiese
RED, ORANGE, PINK, ROSE = (0.78, 0.05, 0.025), (0.9, 0.3, 0.03), (0.85, 0.3, 0.45), (0.8, 0.14, 0.3)
BLUE, VIOLET, WHITE_F, YELLOW = (0.2, 0.25, 0.8), (0.4, 0.17, 0.72), (0.9, 0.88, 0.82), (0.95, 0.72, 0.1)
# Netz, Höhe, Platzbedarf, Gewicht in der Wiese, Gewicht hinter dem Fest
KINDS = [
    (daisy(1).build("Margerite 1"), 2.3, 0.5, 9, 2), (daisy(2, 1.8, 13, 0.3).build("Margerite 2"), 1.8, 0.45, 8, 1),
    (daisy(3, 2.6, 17, 0.4, (0.95, 0.75, 0.2), (0.45, 0.2, 0.03)).build("Margerite gelb"), 2.6, 0.5, 4, 2),
    (poppy(4).build("Mohn 1"), 2.7, 0.6, 9, 3), (poppy(5, 2.2, ORANGE, 0.4).build("Mohn orange"), 2.2, 0.55, 5, 2),
    (poppy(6, 3.0, (0.86, 0.36, 0.5), 0.5).build("Mohn rosa"), 3.0, 0.6, 3, 3),
    (tulip(7).build("Tulpe rosa"), 2.1, 0.45, 4, 0), (tulip(8, 1.9, YELLOW).build("Tulpe gelb"), 1.9, 0.45, 4, 0),
    (tulip(9, 2.3, (0.8, 0.12, 0.05)).build("Tulpe rot"), 2.3, 0.45, 3, 0),
    (bells(10).build("Glockenblume"), 2.9, 0.7, 6, 3), (bells(11, 2.4, 6, VIOLET, 0.18, 0.36).build("Glockenblume violett"), 2.3, 0.7, 4, 1),
    (bells(12, 4.3, 16, (0.78, 0.2, 0.48), 0.27, 0.05, True).build("Fingerhut"), 4.3, 0.6, 2, 8),
    (bells(13, 3.8, 14, (0.9, 0.82, 0.8), 0.25, 0.06, True).build("Fingerhut hell"), 3.8, 0.6, 1, 5),
    (lupin(14).build("Lupine"), 3.3, 0.6, 4, 7), (lupin(15, 3.7, (0.75, 0.18, 0.4), (0.95, 0.8, 0.6)).build("Lupine rosa"), 3.7, 0.6, 2, 6),
    (lupin(16, 2.9, (0.16, 0.24, 0.7), (0.8, 0.85, 0.95)).build("Lupine blau"), 2.9, 0.6, 3, 4),
    (allium(17).build("Zierlauch"), 3.5, 0.5, 4, 5), (allium(18, 2.6, (0.6, 0.25, 0.55), 0.3).build("Zierlauch klein"), 2.9, 0.45, 3, 2),
    (sunflower(19).build("Sonnenblume 1"), 5.7, 0.9, 0.5, 9), (sunflower(20, 4.4).build("Sonnenblume 2"), 4.9, 0.9, 0.4, 6),
    (rosette(21).build("Blattrosette 1"), 0.5, 0.6, 7, 3), (rosette(22, 0.8, 0.22).build("Blattrosette 2"), 0.4, 0.5, 6, 2),
    (posy(23).build("Polster blau"), 0.5, 0.4, 8, 3), (posy(24, WHITE_F).build("Polster weiss"), 0.5, 0.4, 6, 2),
    (posy(25, (0.9, 0.5, 0.65), (0.9, 0.3, 0.1)).build("Polster rosa"), 0.5, 0.4, 5, 2),
    (toadstool(26, 0.7, 0.4).build("Pilz klein"), 0.85, 0.5, 0.8, 0.5),
]
field = np.array([k[3] for k in KINDS], float)
back = np.array([k[4] for k in KINDS], float)
spots, cells = [], {}
for _ in range(9000 if DRAFT else 46000):
    x, y = rng.uniform(-60, 60), rng.uniform(-64, 58)
    d = math.hypot(x, y)
    if d > 30 and rng.random() < float(smooth(30, 60, d)):
        continue
    behind = y > 2.0 and abs(x) < 11 + y * 0.6 and y < 24
    weights = back if behind else field
    mesh, height, radius, _, _ = KINDS[rng.choice(len(KINDS), p=weights / weights.sum())]
    s = rng.uniform(0.8, 1.25)
    if not clear(x, y, height * s, radius * s):
        continue
    gap = radius * s * (1.0 if d < 28 else 1.5)
    c = (int(x // 2), int(y // 2))
    if any(math.hypot(x - a, y - b) < gap + g for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b, g in cells.get((c[0] + i, c[1] + j), [])):
        continue
    cells.setdefault(c, []).append((x, y, gap * 0.5))
    spots.append((x, y))
    place(mesh, (x, y, float(ground(x, y)) - 0.03), (rng.normal(0, 0.04), rng.normal(0, 0.04), rng.uniform(0, 6.28)), (s, s, s * rng.uniform(0.9, 1.15)))
print("Blumen:", len(spots))

# Hecken und Bäume am Rand der Wiese, vom Dunst weich gezeichnet
def crown(seed):
    """Laubkrone als Haufen runder Ballen."""
    r, out = np.random.default_rng(seed), Mesh()
    blob(out, (0, 0, 0), 0.72, 0, seg=16)
    for _ in range(26):
        d = r.normal(0, 1, 3)
        d *= r.uniform(0.45, 0.8) / np.linalg.norm(d)
        blob(out, d * (1, 1, 0.85), r.uniform(0.22, 0.4), 0, seg=12)
    return out.build(f"Krone {seed}", [HEDGE], (0,))


crowns = [crown(i * 7) for i in range(4)]
for i in range(96):
    a = i / 96 * 2 * math.pi + rng.uniform(-0.03, 0.03)
    d = rng.uniform(80, 100)
    s = rng.uniform(6, 11)
    x, y = math.cos(a) * d, math.sin(a) * d
    place(crowns[i % 4], (x, y, float(ground(x, y)) + s * 0.3), (0, 0, rng.uniform(0, 6.28)), (s * 1.35, s * 1.35, s * rng.uniform(0.8, 1.4)))
for i in range(30):
    a = i / 30 * 2 * math.pi + rng.uniform(-0.08, 0.08)
    d = rng.uniform(118, 150)
    s = rng.uniform(22, 38)
    x, y = math.cos(a) * d, math.sin(a) * d
    z = float(ground(x, y))
    trunk = Mesh()
    tube(trunk, [(0, 0, -2), (0.4, 0, s * 0.5), (0, 0.3, s * 1.0)], [s * 0.07, s * 0.05, s * 0.035], 12, 0, ridges=0.12, flare=0.5, seed=s)
    place(trunk.build("Stamm", [WOOD_BARK], (0,)), (x, y, z))
    for k in range(5):
        place(crowns[(i + k) % 4], (x + rng.normal(0, s * 0.22), y + rng.normal(0, s * 0.22), z + s * rng.uniform(0.85, 1.35)),
              (0, 0, rng.uniform(0, 6.28)), s * rng.uniform(0.3, 0.46))

# ---------------------------------------------------------------- Festplatz: Baumstumpf und Torte
SX, SY = 0.0, 0.6  # Mitte des Baumstumpfs
TOP = 0.95  # Höhe der Tischfläche
stump = Mesh()
tube(stump, [(0, 0, -0.5), (0, 0, 0.25), (0, 0, 0.62), (0, 0, TOP - 0.02)], [1.72, 1.5, 1.43, 1.4], 64, 0, ridges=0.09, flare=0.55, seed=3, steps=6)
lathe(stump, [(0, TOP + 0.015), (0.9, TOP + 0.015), (1.3, TOP + 0.005), (1.52, TOP - 0.06)], 1, seg=64)
place(stump.build("Baumstumpf", [WOOD_BARK, WOOD_TOP], (0,)), (SX, SY, 0))

CREAM, ICING, BERRY = (0.93, 0.86, 0.72), (0.9, 0.46, 0.52), (0.7, 0.03, 0.04)
cake = Farbnetz()
lathe(cake, [(0, 0), (0.86, 0), (0.93, 0.045), (0.9, 0.06), (0.6, 0.045), (0, 0.045)], (0.72, 0.8, 0.86), seg=40)  # Teller
lathe(cake, [(0.66, 0.045), (0.68, 0.3), (0.66, 0.47), (0.6, 0.52), (0, 0.52)], ICING, seg=40)
lathe(cake, [(0.44, 0.52), (0.455, 0.72), (0.44, 0.86), (0.39, 0.9), (0, 0.9)], CREAM, seg=40)
for i in range(26):  # Guss, der über den Rand läuft
    a = i / 26 * 2 * math.pi
    drop = rng.uniform(0.07, 0.24)
    blob(cake, (math.cos(a) * 0.665, math.sin(a) * 0.665, 0.52 - drop * 0.6), (0.06, 0.06, drop), CREAM, seg=7)
for i in range(14):  # Erdbeeren und Sahnetupfen auf der unteren Stufe
    a = i / 14 * 2 * math.pi
    if i % 2:
        blob(cake, (math.cos(a) * 0.56, math.sin(a) * 0.56, 0.585), (0.07, 0.07, 0.085), BERRY, seg=8)
        blob(cake, (math.cos(a) * 0.56, math.sin(a) * 0.56, 0.665), (0.035, 0.035, 0.015), GREENS[1], seg=6)
    else:
        lathe(cake, [(0.075, 0.52), (0.065, 0.57), (0.03, 0.62), (0, 0.66)], (0.97, 0.95, 0.9), (math.cos(a) * 0.56, math.sin(a) * 0.56, 0), seg=8, lobes=6, wave=0.2)
for i in range(18):
    a = i / 18 * 2 * math.pi
    blob(cake, (math.cos(a) * 0.4, math.sin(a) * 0.4, 0.91), 0.045, (0.97, 0.95, 0.9) if i % 2 else ICING, seg=6)
for i in range(60):  # Streusel
    a, d = rng.uniform(0, 6.28), rng.uniform(0.0, 0.34)
    blob(cake, (math.cos(a) * d, math.sin(a) * d, 0.905), (0.022, 0.008, 0.008), [(0.9, 0.2, 0.2), (0.2, 0.6, 0.8), (0.95, 0.8, 0.2), (0.3, 0.7, 0.3)][i % 4],
         rot("Z", rng.uniform(0, 3.1)), 4)
flames, flame_on, WICKS = Mesh(), [], []
STRIPES = [(0.85, 0.2, 0.25), (0.2, 0.55, 0.8), (0.95, 0.75, 0.2), (0.3, 0.65, 0.35), (0.85, 0.4, 0.7)]
# Die Kerzen gehen von links nach rechts an, im Abstand von 0,3 s ab 7,4 s. Darauf liegen die Kerzentöne der Musik.
CANDLE_STEP = 0.3 * FPS / 88
for i in range(5):
    a = math.pi * (1.06 - 0.28 * i)
    x, y = math.cos(a) * 0.23, math.sin(a) * 0.23 * (1 if i % 2 else -0.6)
    rings = np.linspace(0.9, 1.22 + 0.04 * (i % 2), 9)
    lathe(cake, [(0.026, z) for z in rings], [STRIPES[i] if k % 2 else (0.95, 0.93, 0.88) for k in range(9)], (x, y, 0), seg=8)
    tube(cake, [(x, y, rings[-1]), (x, y, rings[-1] + 0.035)], [0.005, 0.004], 4, (0.05, 0.04, 0.03))
    before = flames.count
    lathe(flames, [(0.0, 0), (0.024, 0.015), (0.032, 0.045), (0.022, 0.085), (0.0, 0.13)], 0, (x, y, rings[-1] + 0.03), seg=8)
    flame_on += [CANDLE_STEP * i] * (flames.count - before)
    WICKS.append((SX + x, SY + y, TOP + rings[-1] + 0.08))
place(cake.build("Torte", MATT), (SX, SY, TOP + 0.015))
fm = flames.build("Kerzenflammen", [CANDLE], (0,))
fm.attributes.new("an", "FLOAT", "POINT").data.foreach_set("value", flame_on)
place(fm, (SX, SY, TOP + 0.015))
candle_lamps = [(lamp((SX, SY - 0.1, TOP + 1.45), 0, (1, 0.6, 0.26), 0.12), 42, 0.0), (lamp((SX, SY - 1.5, TOP + 1.0), 0, (1, 0.62, 0.3), 0.5), 26, 0.1)]

# ---------------------------------------------------------------- Lichterkette, Wimpel und Lampions
POLES = [(-3.95, 0.2, 4.35), (4.15, 0.7, 4.5), (-3.0, 3.9, 4.0), (3.3, 4.2, 4.1)]
poles = Mesh()
for i, (x, y, h) in enumerate(POLES):
    lean = np.array([0.25 * np.sign(x), 0.1, 0])
    tube(poles, [(x, y, -0.3), np.array([x, y, h * 0.5]) + lean * 0.5, np.array([x, y, h]) + lean], [0.085, 0.07, 0.045], 8, 0, steps=4)
    tube(poles, [np.array([x, y, h * 0.8]) + lean * 0.75, np.array([x, y, h * 0.93]) + lean + np.array([-0.3 * np.sign(x), 0, 0])], [0.04, 0.02], 6, 0)
place(poles.build("Stangen", [TWIG], (0,)))
TIPS = [np.array([x + 0.25 * np.sign(x), y + 0.1, h - 0.04]) for x, y, h in POLES]


def rope(a, b, sag, n=40):
    u = np.linspace(0, 1, n)[:, None]
    return a + (b - a) * u - UP * (sag * 4 * u * (1 - u))


ropes, bulbs, bulb_on, flags = Mesh(), Mesh(), [], Farbnetz()
FLAG = [(0.8, 0.12, 0.1), (0.95, 0.72, 0.15), (0.1, 0.5, 0.55), (0.9, 0.45, 0.55), (0.9, 0.86, 0.74), (0.35, 0.6, 0.2)]
lantern_spots = []
for a, b, sag, kind in ((0, 1, 1.2, "lights"), (2, 3, 0.75, "flags"), (0, 2, 0.5, "flags"), (3, 1, 0.5, "flags"), (0, 3, 1.0, "lights2")):
    line = rope(TIPS[a], TIPS[b], sag)
    tube(ropes, line, [0.012] * len(line), 4, 0)
    length = np.linalg.norm(TIPS[b] - TIPS[a])
    if kind.startswith("lights"):
        for k, u in enumerate(np.linspace(0.02, 0.98, int(length / 0.33))):
            p = TIPS[a] + (TIPS[b] - TIPS[a]) * u - UP * (sag * 4 * u * (1 - u) + 0.07)
            before = bulbs.count
            mat = 0 if kind == "lights2" or k % 4 else 1 + (k // 4) % 2
            blob(bulbs, p, (0.05, 0.05, 0.065), mat, seg=8)
            start = 0.44 + 0.24 * u if kind == "lights" else 0.52 + 0.2 * (1 - u)
            bulb_on += [start] * (bulbs.count - before)
        if kind == "lights":
            lantern_spots = [(TIPS[a] + (TIPS[b] - TIPS[a]) * u - UP * (sag * 4 * u * (1 - u)), u) for u in (0.14, 0.32, 0.72)]
    else:
        along_rope = (TIPS[b] - TIPS[a]) / length
        for k, u in enumerate(np.linspace(0.05, 0.95, int(length / 0.42))):
            p = TIPS[a] + (TIPS[b] - TIPS[a]) * u - UP * (sag * 4 * u * (1 - u))
            tilt = np.array([rng.normal(0, 0.05), rng.normal(0, 0.05), 0])
            tri = [p - along_rope * 0.15, p + along_rope * 0.15, p - UP * 0.38 + tilt]
            flags.add(tri, [(0, 1, 2)], FLAG[k % len(FLAG)])
place(ropes.build("Schnüre", [STRING], (0,)))
bm = bulbs.build("Lichterkette", [BULB, BULB_ROSE, BULB_MINT], (0, 1, 2))
bm.attributes.new("an", "FLOAT", "POINT").data.foreach_set("value", bulb_on)
place(bm)
place(flags.build("Wimpel", MATT))

# Lampions aus Papier hängen an der vorderen Kette
party_lamps = []  # (Lampe, volle Stärke, Einschaltzeitpunkt)
for i, ((p, u), drop, size) in enumerate(zip(lantern_spots, (0.45, 0.25, 0.5), (0.3, 0.34, 0.28))):
    body = Mesh()
    ang = np.linspace(0, math.pi, 11)
    lathe(body, [(math.sin(t) * size + 0.02, -math.cos(t) * size * 0.88) for t in ang], 0, seg=20, lobes=10, wave=0.05)
    lathe(body, [(0.09 * size / 0.3, size * 0.84), (0.09 * size / 0.3, size * 0.95)], 1, seg=10)
    lathe(body, [(0.09 * size / 0.3, -size * 0.95), (0.09 * size / 0.3, -size * 0.84)], 1, seg=10)
    tube(body, [(0, 0, size * 0.9), (0, 0, size + drop)], [0.008] * 2, 4, 1)
    me = body.build("Lampion", [PAPER_GLOW[i], STRING], (0,))
    on = 0.58 + 0.08 * i
    me.attributes.new("an", "FLOAT", "POINT").data.foreach_set("value", [on] * body.count)
    place(me, p - UP * (size + drop)).visible_shadow = False
    party_lamps.append((lamp(p - UP * (size + drop), 0, ((1, 0.5, 0.2), (1, 0.4, 0.4), (1, 0.7, 0.3))[i], size), 85, on))
for u in (0.15, 0.5, 0.85):  # Die Lichterkette selbst beleuchtet den Platz
    p = TIPS[0] + (TIPS[1] - TIPS[0]) * u - UP * (1.2 * 4 * u * (1 - u) + 0.5)
    party_lamps.append((lamp(p, 0, (1, 0.6, 0.28), 0.6), 60, 0.44 + 0.24 * u))

# ---------------------------------------------------------------- Pilze, Geschenke, Luftballons
place(toadstool(31, 1.05, 0.62).build("Pilzhocker"), (-3.05, 2.2, float(ground(-3.05, 2.2))))
place(toadstool(32, 2.9, 1.25).build("Pilz gross"), (-4.9, 3.3, float(ground(-4.9, 3.3))), (0.04, -0.06, 1))
place(toadstool(33, 1.7, 0.8).build("Pilz mittel"), (5.0, 2.4, float(ground(5.0, 2.4))), (0, 0.07, 2))
place(toadstool(34, 0.5, 0.33).build("Pilz winzig"), (-4.2, 2.6, float(ground(-4.2, 2.6))))


def present(w, d, h, paper, ribbon):
    out = Mesh()
    box(out, (0, 0, h / 2), (w, d, h), 0)
    box(out, (0, 0, h / 2), (w * 0.17, d * 1.02, h * 1.02), 1)
    box(out, (0, 0, h / 2), (w * 1.02, d * 0.17, h * 1.02), 1)
    for sx in (-1, 1):
        blob(out, (sx * 0.085, 0, h + 0.05), (0.1, 0.045, 0.055), 2, rot("Y", sx * 0.5))
    blob(out, (0, 0, h + 0.035), 0.04, 2)
    return out.build("Geschenk", [paper, ribbon, ribbon], (2,))


PAPERS = [plain("Papier rot", (0.62, 0.05, 0.06), 0.5), plain("Papier blau", (0.08, 0.25, 0.5), 0.5), plain("Papier gelb", (0.85, 0.6, 0.1), 0.5),
          plain("Papier grün", (0.1, 0.4, 0.2), 0.5), plain("Papier rosa", (0.85, 0.4, 0.5), 0.5)]
RIBBONS = [plain("Band gold", (0.9, 0.62, 0.15), 0.3, 0.6), plain("Band weiss", (0.9, 0.88, 0.82), 0.4), plain("Band rot", (0.7, 0.04, 0.06), 0.4)]
GIFTS = [present(0.7, 0.6, 0.5, PAPERS[0], RIBBONS[0]), present(0.5, 0.5, 0.42, PAPERS[1], RIBBONS[1]), present(0.42, 0.36, 0.3, PAPERS[2], RIBBONS[2]),
         present(0.55, 0.42, 0.6, PAPERS[3], RIBBONS[0]), present(0.36, 0.36, 0.3, PAPERS[4], RIBBONS[1])]
for g, x, y, z, turn in ((0, 2.8, -1.3, 0, 0.3), (1, 2.85, -1.25, 0.5, -0.5), (2, 2.3, -1.85, 0, 0.9), (3, -2.5, -1.75, 0, -0.4), (4, -1.95, -2.3, 0, 0.5)):
    place(GIFTS[g], (x, y, float(ground(x, y)) + z), (0, 0, turn))

BALLOON_COLORS = [(0.8, 0.06, 0.07), (0.95, 0.65, 0.08), (0.08, 0.45, 0.6), (0.9, 0.35, 0.55), (0.35, 0.65, 0.2), (0.5, 0.25, 0.7)]


def balloon_mesh(color):
    out = Farbnetz()
    prof = [(0.012, -0.05), (0.03, -0.03), (0.02, 0), (0.12, 0.1), (0.25, 0.27), (0.33, 0.48), (0.345, 0.66), (0.3, 0.85), (0.19, 0.99), (0, 1.05)]
    lathe(out, prof, color, seg=18)
    return out.build("Luftballon", GLOSS)


BALLOONS = [balloon_mesh(c) for c in BALLOON_COLORS]
balloons = []  # Drehpunkte, die leicht schwanken


def balloon(anchor, length, color, tilt=(0, 0), size=1.0, parent=None):
    pivot = place(None, anchor, parent=parent)
    cord = Mesh()
    tube(cord, [(0, 0, 0), (0, 0, length)], [0.006] * 2, 4, 0)
    place(cord.build("Ballonschnur", [THREAD]), parent=pivot)
    place(BALLOONS[color], (0, 0, length), scale=size, parent=pivot)
    balloons.append((pivot, tilt))
    return pivot


# Zwei Sträuße Luftballons, an Steine gebunden
for (bx, by), bunch in (((-2.7, 1.25), ((0, 2.5, (0.1, -0.2)), (1, 3.1, (-0.06, 0.03)), (2, 2.75, (0.17, 0.22)))),
                        ((1.8, 2.35), ((3, 2.6, (-0.1, 0.18)), (4, 3.15, (0.07, -0.13))))):
    bz = float(ground(bx, by))
    place(boulders[1], (bx, by, bz + 0.05), (0, 0, bx), (0.28, 0.28, 0.2))
    for color, length, tilt in bunch:
        balloon((bx, by, bz + 0.2), length, color, tilt)

# Laternen säumen den Weg
for i, (y, side) in enumerate(((-30.5, -1.25), (-25.5, 1.25), (-21, -1.25), (-17, 1.25), (-13.2, -1.3), (-9.8, 1.5), (-6.6, -2.0), (-3.7, -1.85))):
    x = float(way_x(y)) + side
    stand(x, y, float(ground(x, y)), 1.0, 40)

# ---------------------------------------------------------------- Wichtel aus Filz
SKIN, NOSE, CHEEK = (0.78, 0.47, 0.34), (0.8, 0.34, 0.27), (0.86, 0.4, 0.36)
WHITE, GREY, BOOT = (0.86, 0.84, 0.78), (0.52, 0.52, 0.54), (0.11, 0.055, 0.03)


def hat(color, height, bend, side, bobble):
    out = [((0, 0.015, 0.285), (0.25, 0.24, 0.06), color)]
    tip = None
    for u in np.linspace(0, 1, 15):
        k = bend * u ** 2.4
        tip = (side * k, 0.8 * k, 0.32 + height * u - 0.55 * abs(k) * u)
        out.append((tip, 0.2 * (1 - u) ** 0.85 + 0.032, color))
    if bobble:
        out.append(((tip[0], tip[1], tip[2] - 0.02), 0.075, bobble))
    return out


def wichtel(name, x, y, turn, cap, coat, beard=WHITE, size=1.0, hat_h=0.78, bend=0.3, side=0.0, braids=None, bobble=None, z=None):
    """Stellt einen Wichtel mit Blick nach -y hin (turn dreht ihn). Liefert Rumpf, Kopf und Arme zum Bewegen."""
    root = place(None, (x, y, float(ground(x, y)) if z is None else z), (0, 0, turn), size)
    body = felt(name, [
        ((0, 0, 0.3), (0.29, 0.26, 0.31), coat), ((0, 0.01, 0.5), (0.2, 0.19, 0.15), coat),
        ((-0.13, -0.1, 0.055), (0.1, 0.15, 0.075), BOOT), ((0.13, -0.1, 0.055), (0.1, 0.15, 0.075), BOOT),
    ])
    body.parent = root
    face = [
        ((0, -0.03, 0.1), (0.19, 0.18, 0.17), SKIN), ((0, -0.215, 0.085), (0.078, 0.072, 0.072), NOSE),
        ((-0.115, -0.15, 0.07), 0.055, CHEEK), ((0.115, -0.15, 0.07), 0.055, CHEEK),
        ((-0.078, -0.19, 0.155), (0.03, 0.022, 0.037), BK), ((0.078, -0.19, 0.155), (0.03, 0.022, 0.037), BK),
    ]
    if braids:
        face.append(((0, 0.05, 0.11), (0.2, 0.17, 0.18), braids))
        for sx in (-1, 1):
            for u in np.linspace(0, 1, 7):
                face.append(((sx * (0.19 + 0.05 * u), -0.06 - 0.06 * u, 0.06 - 0.4 * u), 0.055 - 0.012 * u, braids))
            face.append(((sx * 0.24, -0.12, -0.37), 0.04, coat))
    else:
        face += [
            ((0, -0.2, -0.06), (0.2, 0.1, 0.17), beard), ((0, -0.27, -0.22), (0.15, 0.08, 0.15), beard), ((0, -0.29, -0.36), (0.075, 0.06, 0.09), beard),
            ((-0.09, -0.2, 0.02), (0.1, 0.05, 0.048), beard, 0.4, "Y"), ((0.09, -0.2, 0.02), (0.1, 0.05, 0.048), beard, -0.4, "Y"),
        ]
    head = felt(name + " Kopf", face + hat(cap, hat_h, bend, side, bobble), 0.016, (0, 0, 0.56))
    head.parent = root
    arms = []
    for sx in (-1, 1):
        arm = felt(name + " Arm", [((0, 0, -0.05), (0.075, 0.075, 0.1), coat), ((0, 0, -0.17), (0.07, 0.07, 0.1), coat), ((0, -0.005, -0.29), 0.062, SKIN)],
                   0.014, (sx * 0.26, 0, 0.47))
        arm.parent = root
        arms.append(arm)
    return dict(root=root, head=head, arms=arms, home=tuple(root.location), turn=turn)


G = float(ground(0, 0))
# Die Festgesellschaft. Jeder Eintrag: Wichtel, Grundhaltung der Arme (links, rechts), Art der Bewegung.
rot_ = wichtel("Wichtel rot", -2.15, -0.35, 0.5, (0.62, 0.04, 0.035), (0.12, 0.2, 0.36), WHITE, 1.0, 0.82, 0.34, -0.5)
blau = wichtel("Wichtel blau", 1.85, -0.2, -0.5, (0.07, 0.2, 0.5), (0.5, 0.12, 0.1), GREY, 1.08, 0.7, 0.22, 0.6, bobble=WHITE)
gruen = wichtel("Wichtel grün", SX + 0.98, SY + 0.35, 0.95, (0.1, 0.36, 0.14), (0.55, 0.36, 0.12), WHITE, 0.82, 0.74, 0.4, 0.3, z=TOP + 0.01)
klein = wichtel("Wichtel klein", -0.95, -2.35, math.pi + 0.25, (0.88, 0.6, 0.08), (0.2, 0.42, 0.4), WHITE, 0.7, 0.62, 0.5, -0.8, bobble=(0.8, 0.12, 0.1))
lila = wichtel("Wichtelin", 2.55, 1.2, -0.7, (0.42, 0.16, 0.5), (0.75, 0.42, 0.5), size=0.95, hat_h=0.7, bend=0.5, side=0.9, braids=(0.62, 0.3, 0.07))
orange = wichtel("Wichtel orange", -3.05, 2.14, 0.8, (0.8, 0.3, 0.04), (0.2, 0.3, 0.14), GREY, 0.9, 0.9, 0.2, 0.2, z=float(ground(-3.05, 2.2)) + 1.22)

# Geschenk in den Armen des blauen Wichtels
place(GIFTS[4], (0, -0.4, 0.3), (0, 0, 0.2), 0.95, blau["root"])
# Streichholz des grünen Wichtels auf dem Tisch
match = Mesh()
tube(match, [(0, 0, 0), (0, 0, -0.62)], [0.012, 0.012], 5, 0)
blob(match, (0, 0, -0.66), (0.03, 0.03, 0.055), 1, seg=8)
place(match.build("Streichholz", [TWIG, MATCH_FLAME], (1,)), (0, -0.02, -0.3), parent=gruen["arms"][1])
match_lamp = lamp((0, 0, -0.75), 9, (1, 0.6, 0.25), 0.05)
match_lamp.parent = gruen["arms"][1]
# Der Kleine hält einen Luftballon
balloon((-0.375, -0.03, 0.75), 2.5, 5, (0.05, 0.1), 0.9 / 0.7, klein["root"])

PARTY = [  # Wichtel, Arme in Ruhe (links x, y; rechts x, y), Arme beim Jubeln, Hüpfer, Versatz
    (rot_, (0, 0.35, 0, -0.35), (0, 2.5, 0, -2.6), 0.16, 0.0),
    (blau, (-1.15, 0.1, -1.15, -0.1), (-1.25, 0.1, -1.25, -0.1), 0.05, 1.3),
    (gruen, (0, 0.35, -0.2, -2.0), (0, 2.2, -0.2, -2.0), 0.04, 2.1),
    (klein, (0, 2.75, 0, -0.35), (0, 2.75, 0, -2.4), 0.2, 0.7),
    (lila, (0, 0.35, 0, -0.4), (-0.3, 2.3, -0.3, -2.5), 0.12, 2.9),
    (orange, (-0.5, 0.5, -0.5, -0.5), (0, 2.4, 0, -2.4), 0.0, 4.0),
]

# Unterwegs: einer schiebt eine Schubkarre voller Geschenke, einer bringt Luftballons
barrow = Mesh()
box(barrow, (0, -0.62, 0.36), (0.62, 0.8, 0.05), 0, rot("X", -0.12))
for sx in (-1, 1):
    box(barrow, (sx * 0.31, -0.62, 0.48), (0.04, 0.8, 0.25), 0, rot("X", -0.12))
    tube(barrow, [(sx * 0.3, -0.25, 0.42), (sx * 0.26, 0.18, 0.5)], [0.022, 0.02], 5, 0)
    tube(barrow, [(sx * 0.27, -0.4, 0.34), (sx * 0.27, -0.36, 0.0)], [0.02, 0.018], 5, 0)
box(barrow, (0, -1.01, 0.54), (0.62, 0.04, 0.25), 0, rot("X", -0.12))
lathe(barrow, [(0, -0.035), (0.2, -0.035), (0.21, 0), (0.2, 0.035), (0, 0.035)], 1, (0, -1.12, 0.2), rot("Y", math.pi / 2), 14)
barrow = barrow.build("Schubkarre", [TWIG, IRON], ())
BY0, KY0 = -21.6, -14.9
karrer = wichtel("Wichtel Karre", float(way_x(BY0)) + 1.0, BY0, math.pi + 0.1, (0.55, 0.07, 0.2), (0.2, 0.28, 0.12), GREY, 1.0, 0.7, 0.45, 0.6)
cart = place(barrow, (0, -0.28, 0), parent=karrer["root"])
for g, px, py, pz, t in ((1, 0.0, -0.66, 0.4, 0.2), (2, -0.05, -0.62, 0.83, 0.8), (4, 0.12, -0.95, 0.45, -0.3)):
    place(GIFTS[g], (px, py, pz), (0.12, 0, t), 0.8, cart)
traeger = wichtel("Wichtel Ballons", float(way_x(KY0)) - 1.05, KY0, math.pi - 0.15, (0.1, 0.4, 0.42), (0.6, 0.2, 0.12), WHITE, 0.92, 0.85, 0.3, -0.4, bobble=(0.9, 0.8, 0.3))
for color, length, tilt in ((0, 1.7, (0.2, -0.25)), (1, 2.15, (-0.12, 0.05)), (3, 1.85, (0.1, 0.3)), (2, 2.4, (0.3, 0.1))):
    balloon((0.33, -0.03, 0.76), length / 0.92, color, tilt, 1 / 0.92, traeger["root"])
WALKERS = [(karrer, (-1.0, 0.12, -1.0, -0.12), 0.42, 0.0), (traeger, (0, 0.35, 0, -2.9), 0.5, 1.7)]

# Glühwürmchen
fly = Mesh()
blob(fly, (0, 0, 0), 0.028, 0, seg=6)
fly = fly.build("Glühwürmchen", [FIREFLY], (0,))
fireflies = []
for i in range(46):
    while True:
        if i < 30:
            home = np.array([rng.uniform(-5.5, 6.5), rng.uniform(-3.5, 5), rng.uniform(0.5, 3.6)])
        else:
            y = rng.uniform(-32, -10)
            home = np.array([float(way_x(y)) + rng.uniform(-5, 5), y, rng.uniform(0.6, 3.0)])
        if np.min(np.linalg.norm(PATH - home, axis=1)) > 2.2:
            break
    ob = place(fly, tuple(home), scale=rng.uniform(0.7, 1.4))
    ob.visible_shadow = False
    fireflies.append((ob, home, rng.uniform(0.25, 0.7, 3), rng.uniform(0, 6.28, 3), rng.integers(1, 3, 3)))

# Schmetterlinge kreuzen den Flug über die Wiese
def butterfly(color, spot):
    wing = Farbnetz()
    blob(wing, (0.15, 0.06, 0), (0.15, 0.115, 0.004), color, seg=8)
    blob(wing, (0.115, -0.09, 0), (0.105, 0.09, 0.004), np.asarray(color) * 0.8, seg=8)
    blob(wing, (0.19, 0.08, 0.004), (0.05, 0.04, 0.003), spot, seg=6)
    wing = wing.build("Flügel", MATT)
    body = Farbnetz()
    blob(body, (0, 0, 0), (0.022, 0.13, 0.022), (0.05, 0.035, 0.03), seg=8)
    root = place(body.build("Falter", MATT), (0, 0, -50))
    return root, [place(wing, parent=root), place(wing, scale=(-1.0, 1.0, 1.0), parent=root)]


BUTTERFLIES = [  # Falter, erstes und letztes Bild seines Wegs, Start, Ziel
    (butterfly((0.95, 0.5, 0.06), (0.1, 0.05, 0.03)), 0, 85, (-10.5, -38.5, 9.2), (-5.0, -35.3, 10.5)),
    (butterfly((0.85, 0.88, 0.95), (0.25, 0.4, 0.8)), 55, 145, (-3.8, -27.5, 5.5), (-9.0, -22.3, 6.4)),
    (butterfly((0.9, 0.45, 0.6), (0.95, 0.85, 0.4)), 85, 175, (-6.8, -19.6, 3.5), (-1.6, -16.8, 4.5)),
]

# ---------------------------------------------------------------- Licht und Dunst
world = bpy.data.worlds.new("Sommerabend")
scene.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
tc, sp = wn.new("ShaderNodeTexCoord"), wn.new("ShaderNodeSeparateXYZ")
wl.new(tc.outputs["Generated"], sp.inputs[0])
def sky_ramp(stops):
    ramp = wn.new("ShaderNodeValToRGB")
    (p0, c0), *middle, (p1, c1) = stops
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = p0, (*c0, 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = p1, (*c1, 1)
    for pos, col in middle:
        ramp.color_ramp.elements.new(pos).color = (*col, 1)
    wl.new(sp.outputs["Z"], ramp.inputs[0])
    return ramp


glow_sky = sky_ramp([(0.0, (0.95, 0.48, 0.2)), (0.07, (1.0, 0.6, 0.3)), (0.17, (0.62, 0.42, 0.45)), (0.36, (0.14, 0.24, 0.46)), (1.0, (0.02, 0.07, 0.22))])
blue_sky = sky_ramp([(0.0, (0.6, 0.3, 0.24)), (0.07, (0.5, 0.3, 0.36)), (0.17, (0.17, 0.2, 0.42)), (0.36, (0.045, 0.09, 0.27)), (1.0, (0.008, 0.02, 0.1))])
sky_mix = wn.new("ShaderNodeMix")
sky_mix.data_type = "RGBA"
wl.new(glow_sky.outputs[0], sky_mix.inputs[6])
wl.new(blue_sky.outputs[0], sky_mix.inputs[7])
wl.new(sky_mix.outputs[2], wn["Background"].inputs[0])
DUSK = sky_mix.inputs[0]
WORLD = wn["Background"].inputs[1]

sun_data = bpy.data.lights.new("Sonne", "SUN")
sun_data.color, sun_data.angle = (1.0, 0.6, 0.3), 0.05
sun = bpy.data.objects.new("Sonne", sun_data)
sun.rotation_euler = Vector((0.5, -1, -0.21)).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(sun)
fill_data = bpy.data.lights.new("Himmelslicht", "SUN")
fill_data.color, fill_data.angle, fill_data.use_shadow = (0.5, 0.66, 1.0), 0.5, False
fill = bpy.data.objects.new("Himmelslicht", fill_data)
fill.rotation_euler = Vector((0.3, 0.7, -1)).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(fill)

back_lights = [(lamp(loc, energy, col, 1.4), energy) for loc, col, energy in
               (((-2.5, 8.5, 4.0), (0.45, 0.8, 0.85), 420), ((3.5, 9.5, 3.0), (1.0, 0.62, 0.34), 380))]

fog = Mesh()
corners = np.array([(x, y, z) for x in (-150, 150) for y in (-150, 190) for z in (-4, 46)], float)
fog.add(corners, CUBE)
FOG = bpy.data.materials.new("Dunst")
FOG.use_nodes = True
fn, fl = FOG.node_tree.nodes, FOG.node_tree.links
fn.clear()
fout, vol, geo = fn.new("ShaderNodeOutputMaterial"), fn.new("ShaderNodeVolumePrincipled"), fn.new("ShaderNodeNewGeometry")
fl.new(vol.outputs[0], fout.inputs["Volume"])
vol.inputs["Color"].default_value = (0.9, 0.86, 0.82, 1)
vol.inputs["Anisotropy"].default_value = 0.55
sepf = fn.new("ShaderNodeSeparateXYZ")
fl.new(geo.outputs["Position"], sepf.inputs[0])
hgt = fn.new("ShaderNodeMapRange")
hgt.interpolation_type = "SMOOTHERSTEP"
hgt.inputs["From Min"].default_value, hgt.inputs["From Max"].default_value = 16, 0
hgt.inputs["To Min"].default_value, hgt.inputs["To Max"].default_value = 0.0009, 0.0065
fl.new(sepf.outputs["Z"], hgt.inputs[0])
clouds = fn.new("ShaderNodeTexNoise")
clouds.inputs["Scale"].default_value, clouds.inputs["Detail"].default_value = 0.09, 3
fl.new(geo.outputs["Position"], clouds.inputs["Vector"])
cr = fn.new("ShaderNodeMapRange")
cr.inputs["From Min"].default_value, cr.inputs["From Max"].default_value = 0.38, 0.7
cr.inputs["To Min"].default_value, cr.inputs["To Max"].default_value = 0.45, 1.9
fl.new(clouds.outputs["Fac"], cr.inputs[0])
dens = fn.new("ShaderNodeMath")
dens.operation = "MULTIPLY"
fl.new(hgt.outputs[0], dens.inputs[0])
fl.new(cr.outputs[0], dens.inputs[1])
fl.new(dens.outputs[0], vol.inputs["Density"])
fog_ob = place(fog.build("Dunst", [FOG]))
fog_ob.display_type = "WIRE"

# ---------------------------------------------------------------- Kamera und Bewegung
cam, cam_data = camera()
cam_data.dof.use_dof = True
cam_data.dof.aperture_fstop = 0.6
FOCUS_END = (Vector((SX, SY, 1.6)) - END).length

prev = None
for f in range(FILM + LOOP + 1):
    t = min(f / FLIGHT, 1)
    pos = Vector(spline(KEYS, t))
    ahead = Vector(spline(KEYS, min(t + 0.1, 1))) + Vector((0, 3.4, 0))
    ahead.z -= 0.5 * (1 - t)
    w = float(smooth(0.6, 0.95, t))
    look = ahead.lerp(AIM_END, w)
    quat = (look - pos).to_track_quat("-Z", "Y")
    e = quat.to_euler("XYZ", prev) if prev else quat.to_euler()
    prev = e
    cam.location, cam.rotation_euler = pos, e
    cam_data.lens = LENS - 3 * (1 - float(smooth(0.3, 1, t)))
    cam_data.dof.focus_distance = 16 + (FOCUS_END - 16) * float(smooth(0.25, 0.95, t))
    key(cam, "location", f), key(cam, "rotation_euler", f), key(cam_data, "lens", f), key(cam_data.dof, "focus_distance", f)

    phase = 2 * math.pi * (f - FILM) / LOOP
    lit = (f - 222) / 88  # 0 bis 1: erst die Kerzen (ab 7,4 s), dann Lichterkette und Lampions, bei 0,75 erscheint der Gruß
    for mat in GLOWS:
        n = mat.node_tree.nodes
        n["Zeit"].outputs[0].default_value = min(max(lit, -0.1), 1.3) if f < FILM else 1.3
        n["Phase"].outputs[0].default_value = phase * 3
        key(n["Zeit"].outputs[0], "default_value", f), key(n["Phase"].outputs[0], "default_value", f)
    for i, (light, energy, on) in enumerate(party_lamps + candle_lamps):
        light.data.energy = energy * float(smooth(on, on + 0.3, lit)) * (1 + 0.06 * math.sin(phase * 2 + i * 1.9) + 0.04 * math.sin(phase * 5 + i))
        key(light.data, "energy", f)
    animate_lanterns(f, phase)
    match_lamp.data.energy = 9 * (1 + 0.15 * math.sin(phase * 4))
    key(match_lamp.data, "energy", f)
    for light, energy in back_lights:
        light.data.energy = energy * float(smooth(0.5, 0.95, t))
        key(light.data, "energy", f)

    # Die Festgesellschaft wippt, und wenn die Kerzen brennen, jubelt sie
    cheer = float(smooth(0.72, 0.98, lit))
    for who, rest, up, hop, shift in PARTY:
        root, head, arms = who["root"], who["head"], who["arms"]
        bounce = abs(math.sin(phase * 2 + shift)) ** 1.5
        x, y, z = who["home"]
        root.location = (x, y, z + hop * cheer * bounce * root.scale[0])
        root.rotation_euler = (0, 0.035 * math.sin(phase + shift), who["turn"] + 0.05 * math.sin(phase + shift * 2))
        head.rotation_euler = (-0.1 * cheer + 0.03 * math.sin(phase * 2 + shift), 0.07 * math.sin(phase + shift), 0.1 * math.sin(phase + shift + 1))
        wave = 0.16 * cheer * math.sin(phase * 4 + shift)
        for arm, k in zip(arms, (0, 2)):
            ax = rest[k] + (up[k] - rest[k]) * cheer
            ay = rest[k + 1] + (up[k + 1] - rest[k + 1]) * cheer
            arm.rotation_euler = (ax, ay + (wave if abs(up[k + 1] - rest[k + 1]) > 0.5 else 0.02 * math.sin(phase + shift)), 0)
            key(arm, "rotation_euler", f)
        key(root, "location", f), key(root, "rotation_euler", f), key(head, "rotation_euler", f)

    # Die beiden auf dem Weg watscheln dem Fest entgegen
    for who, rest, speed, shift in WALKERS:
        root, head, arms = who["root"], who["head"], who["arms"]
        x, y, z = who["home"]
        y += speed * f / FPS
        x = float(way_x(y)) + (x - float(way_x(who["home"][1])))
        step = f * 0.42 + shift
        root.location = (x, y, float(ground(x, y)) + 0.035 * abs(math.sin(step)))
        root.rotation_euler = (0, 0.09 * math.sin(step), who["turn"] + 0.05 * math.sin(step * 0.5))
        head.rotation_euler = (0.03 * math.sin(step * 2), 0.08 * math.sin(step), 0.12 * math.sin(step * 0.5 + 1))
        for arm, k in zip(arms, (0, 2)):
            arm.rotation_euler = (rest[k], rest[k + 1], 0)
            key(arm, "rotation_euler", f)
        key(root, "location", f), key(root, "rotation_euler", f), key(head, "rotation_euler", f)

    for i, (pivot, tilt) in enumerate(balloons):
        pivot.rotation_euler = (tilt[0] + 0.05 * math.sin(phase + i * 1.3), tilt[1] + 0.07 * math.sin(phase + i * 2.1 + 1), 0)
        key(pivot, "rotation_euler", f)
    for ob, home, reach, start, speed in fireflies:
        ob.location = tuple(home + reach * np.sin(phase * speed + start))
        key(ob, "location", f)
    for i, ((root, wings), f0, f1, a, b) in enumerate(BUTTERFLIES):
        u = (f - f0) / (f1 - f0)
        a, b = np.asarray(a, float), np.asarray(b, float)
        wobble = np.array([0.35 * math.sin(u * 9 + i), 0.2 * math.sin(u * 6 + i * 2), 0.3 * math.sin(u * 13 + i * 3)])
        # Hinter der Kamera angekommen, verschwinden sie unter dem Boden, damit keiner durch das Schlussbild fliegt.
        root.location = tuple(a + (b - a) * u + wobble) if f < f1 + 60 else (0, 0, -50)
        root.rotation_euler = (0.25, 0, math.atan2(b[1] - a[1], b[0] - a[0]) - math.pi / 2 + 0.3 * math.sin(u * 9 + i))
        flap = 0.35 + 0.95 * math.sin(f * 1.9 + i * 2)
        wings[0].rotation_euler, wings[1].rotation_euler = (0, -flap, 0), (0, flap, 0)
        key(root, "location", f), key(root, "rotation_euler", f), key(wings[0], "rotation_euler", f), key(wings[1], "rotation_euler", f)

    # Goldene Abendsonne über der Wiese, am Festplatz beginnt die blaue Stunde
    dusk = float(smooth(0.3, 0.92, t))
    sun_data.energy = 6.5 * (1 - 0.93 * dusk)
    fill_data.energy = 0.5 + 0.25 * dusk
    WORLD.default_value = 0.95 - 0.35 * dusk
    DUSK.default_value = dusk
    key(sun_data, "energy", f), key(fill_data, "energy", f), key(WORLD, "default_value", f), key(DUSK, "default_value", f)

render(exposure=0.6, fog_end=170)

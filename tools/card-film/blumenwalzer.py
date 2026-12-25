"""Baut und rendert den Kartenfilm "Blumenwalzer": Auf einer dunklen Bühne tanzen Blüten im Scheinwerferlicht
Walzer, sinken in eine Vase und werden dort zum Strauß. Zum Schluss gehen Kerzen an und goldener Staub steigt auf.
Fuchs und Hase sitzen als kleine Figuren auf dem Tisch und schauen zu.

Die Bewegung folgt dem Walzerraster der Musik (tools/card-music/blumenwalzer.mjs): 0,96 s je Takt, ab 1,92 s landet
auf jeder Zählzeit ein Stiel, die Kerzen zünden bei 7,7 / 7,97 / 8,24 s, die große Blüte landet bei 8,64 s.

Aufruf und Bausteine siehe bausteine.py. Eine Einheit sind hier zehn Zentimeter, die Tischplatte liegt auf z = 0.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bausteine import *  # noqa: E402,F403  bringt auch bpy, math, np und Vector mit
from mathutils import Quaternion  # noqa: E402

rng = np.random.default_rng(62)
tall = opt.format == "tall"

BAR = 28.8  # Bilder je Walzertakt (0,96 s). Der Gruß bei 9,6 s fällt so auf den Beginn von Takt 11.
BEAT = BAR / 3
FLOOR = -7.4  # Bühnenboden unter der Tischplatte
SPOT = np.array([-5.0, -9.0, 46.0])  # Scheinwerfer über der Bühne
UP = Vector((0, 0, 1))


def lerp(a, b, t):
    return a + (b - a) * t


# ---------------------------------------------------------------- Material
def tinted(name, rough, sheen=0.0, through=0.0, coat=0.0):
    """Farbe kommt aus dem Attribut "Farbe" je Punkt. Mit through scheint Licht von hinten durch, wie bei Blütenblättern."""
    mat, n, l, bsdf = material(name)
    ca = n.new("ShaderNodeAttribute")
    ca.attribute_name = "Farbe"
    l.new(ca.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Sheen Weight"].default_value = sheen
    bsdf.inputs["Coat Weight"].default_value = coat
    if through:
        back = n.new("ShaderNodeBsdfTranslucent")
        l.new(ca.outputs["Color"], back.inputs["Color"])
        mix = n.new("ShaderNodeMixShader")
        mix.inputs[0].default_value = through
        l.new(bsdf.outputs[0], mix.inputs[1])
        l.new(back.outputs[0], mix.inputs[2])
        l.new(mix.outputs[0], n["Material Output"].inputs["Surface"])
    return mat


PETAL = tinted("Blütenblatt", 0.55, 0.35, 0.3)
LEAF = tinted("Laub", 0.42, 0.15, 0.18)
BERRY = tinted("Beere", 0.18, 0.0, 0.0, 0.6)
PLANT = [PETAL, LEAF, BERRY]

VELVET = plain("Samt", (0.2, 0.006, 0.012), 0.92, sheen=1.0)
PORCELAIN = plain("Porzellan", (0.62, 0.8, 0.74), 0.16)
WAX = plain("Kerzenwachs", (0.9, 0.78, 0.6), 0.5)
WOOD = plain("Tischholz", (0.085, 0.03, 0.014), 0.22)
MOTE = plain("Staub", (1.0, 0.93, 0.8), 1.0)
CANDLE_FLAME = glow_material("Kerzenflamme", (1.0, 0.56, 0.2), 55)
SPARK = glow_material("Goldstaub", (1.0, 0.6, 0.2), 18)


def boards():
    """Bühnenboden aus dunklen Dielen, die auf den Zuschauerraum zulaufen."""
    mat, n, l, bsdf = material("Bühnenboden")
    coord = n.new("ShaderNodeTexCoord")
    mapping = n.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (0.55, 0.035, 1)
    l.new(coord.outputs["Object"], mapping.inputs[0])
    planks = n.new("ShaderNodeTexBrick")
    planks.offset = 0.37
    planks.inputs["Color1"].default_value = (0.045, 0.02, 0.012, 1)
    planks.inputs["Color2"].default_value = (0.075, 0.034, 0.018, 1)
    planks.inputs["Mortar"].default_value = (0.006, 0.003, 0.002, 1)
    planks.inputs["Scale"].default_value = 1
    planks.inputs["Mortar Size"].default_value = 0.012
    planks.inputs["Brick Width"].default_value = 1.0
    planks.inputs["Row Height"].default_value = 1.0
    l.new(mapping.outputs[0], planks.inputs["Vector"])
    grain = n.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value, grain.inputs["Detail"].default_value = 1.2, 5
    stretch = n.new("ShaderNodeMapping")
    stretch.inputs["Scale"].default_value = (6, 0.25, 1)
    l.new(coord.outputs["Object"], stretch.inputs[0])
    l.new(stretch.outputs[0], grain.inputs["Vector"])
    shade = n.new("ShaderNodeMix")
    shade.data_type, shade.blend_type = "RGBA", "MULTIPLY"
    shade.inputs[0].default_value = 0.55
    l.new(planks.outputs["Color"], shade.inputs[6])
    l.new(grain.outputs["Color"], shade.inputs[7])
    l.new(shade.outputs[2], bsdf.inputs["Base Color"])
    gloss = n.new("ShaderNodeMapRange")
    gloss.inputs["To Min"].default_value, gloss.inputs["To Max"].default_value = 0.22, 0.48
    l.new(grain.outputs["Fac"], gloss.inputs[0])
    l.new(gloss.outputs[0], bsdf.inputs["Roughness"])
    return mat


# ---------------------------------------------------------------- Netze mit Farbe je Punkt
class Tinted(Mesh):
    """Netz mit Farbe je Punkt und einer zweiten Form (alt) für die geschlossene Blüte."""

    def __init__(self):
        super().__init__()
        self.c, self.alt, self.color = [], [], (1, 1, 1)

    def add(self, verts, faces, mat=0, color=None, alt=None):
        verts = np.asarray(verts, float).reshape(-1, 3)
        super().add(verts, faces, mat)
        col = np.asarray(self.color if color is None else color, float)
        self.c.append(np.broadcast_to(col, (len(verts), 3)))
        self.alt.append(verts if alt is None else np.asarray(alt, float).reshape(-1, 3))

    def build(self, name, mats=PLANT, smooth_mats=(0, 1, 2)):
        me = super().build(name, mats, smooth_mats)
        cols = np.ones((self.count, 4))
        cols[:, :3] = np.concatenate(self.c)
        me.color_attributes.new("Farbe", "FLOAT_COLOR", "POINT").data.foreach_set("color", cols.ravel())
        return me

    def shape(self, ob):
        """Formschlüssel "zu": 0 ist die offene Blüte, 1 die Knospe, unter 0 fliegt der Rock beim Drehen auf."""
        ob.shape_key_add(name="Basis")
        closed = ob.shape_key_add(name="zu")
        closed.data.foreach_set("co", np.concatenate(self.alt).ravel())
        closed.slider_min = -1
        return closed


def lathe(out, profile, sides=48, mat=0, steps=1):
    """Drehkörper um die z-Achse aus einem Profil (Radius, Höhe)."""
    pts = np.asarray(profile, float)
    if steps > 1:  # Catmull-Rom
        ext = np.vstack([2 * pts[0] - pts[1], pts, 2 * pts[-1] - pts[-2]])
        new = []
        for i in range(len(pts) - 1):
            p0, p1, p2, p3 = ext[i:i + 4]
            for u in np.linspace(0, 1, steps, endpoint=False):
                new.append(0.5 * (2 * p1 + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u ** 2 + (3 * p1 - p0 - 3 * p2 + p3) * u ** 3))
        pts = np.array(new + [pts[-1]])
    th = np.linspace(0, 2 * math.pi, sides, endpoint=False)
    rings = np.stack([np.outer(pts[:, 0], np.cos(th)), np.outer(pts[:, 0], np.sin(th)), np.repeat(pts[:, 1][:, None], sides, 1)], -1)
    idx = np.arange(len(pts) * sides).reshape(len(pts), sides)
    nxt = np.roll(idx, -1, 1)
    out.add(rings, np.stack([idx[:-1], nxt[:-1], nxt[1:], idx[1:]], -1).reshape(-1, 4), mat)


def turn(axis_to):
    """Drehmatrix, die die z-Achse auf die Richtung axis_to legt."""
    return np.array(UP.rotation_difference(Vector(axis_to).normalized()).to_matrix())


# ---------------------------------------------------------------- Blütenblätter und Blätter
def petal(az, length, width, a0, a1, r0=0.0, h0=0.0, wrap=0.5, cup=0.0, p=1.5, q=0.6, e=1.4, ruffle=0.0, seed=0.0, fold=0.0, nu=13, nv=9):
    """Ein Blatt als Gitter. a0 und a1 sind die Steigung an Ansatz und Spitze, wrap legt es um die Blütenachse,
    cup wölbt es, fold knickt es an der Mittelrippe, p und q formen den Umriss. Liefert Punkte, Flächen, Lauf 0 bis 1 und Querlage."""
    s = np.linspace(0, 1, nu)
    ang = a0 + (a1 - a0) * s ** e
    mid = (ang[1:] + ang[:-1]) / 2
    ds = length / (nu - 1)
    r = r0 + np.concatenate([[0], np.cumsum(np.cos(mid))]) * ds
    h = h0 + np.concatenate([[0], np.cumsum(np.sin(mid))]) * ds
    half = 0.5 * width * np.sin(math.pi * np.clip(s, 0.02, 0.985) ** p) ** q
    c = np.linspace(-1, 1, nv)
    lat = half[:, None] * c[None, :]
    bulge = cup * half[:, None] * (c[None, :] ** 2 - 0.3) + fold * half[:, None] * (np.abs(c[None, :]) - 0.4)
    bulge = bulge + ruffle * width * (s[:, None] ** 2) * (np.sin(c[None, :] * 3.4 + seed) + 0.5 * np.sin(c[None, :] * 6.3 + seed * 2.3 + s[:, None] * 4))
    rr = r[:, None] - np.sin(ang)[:, None] * bulge
    zz = h[:, None] + np.cos(ang)[:, None] * bulge
    rho = np.maximum(np.abs(rr), 0.32 * width)
    d = lat / rho
    x = lerp(rr, rr * np.cos(d), wrap)
    y = lerp(lat, rr * np.sin(d), wrap)
    ca, sa = math.cos(az), math.sin(az)
    verts = np.stack([x * ca - y * sa, x * sa + y * ca, zz], -1).reshape(-1, 3)
    idx = np.arange(nu * nv).reshape(nu, nv)
    faces = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    return verts, faces, np.repeat(s, nv), np.tile(c, nu)


def shade(base, tip, s, c, r, vein=0.0, vary=0.07):
    """Farbverlauf vom Ansatz zur Spitze mit leichten Adern und etwas Zufall je Blatt."""
    col = lerp(np.asarray(base, float)[None, :], np.asarray(tip, float)[None, :], (s ** 0.8)[:, None])
    col = col * (1 - vein * np.abs(np.sin(c * 9.0)) ** 6 * (1 - s))[:, None]
    return col * r.uniform(1 - vary, 1 + vary)


class Head:
    """Sammelt die Teile einer Blüte in offener und geschlossener Form und setzt sie auf einen Stiel."""

    def __init__(self):
        self.parts = []

    def petal(self, opened, closed, base, tip, r, vein=0.0, **shape):
        v0, f, s, c = petal(**{**shape, **opened})
        v1 = petal(**{**shape, **closed})[0]
        self.parts.append((v0, v1, f, shade(base, tip, s, c, r, vein), 0))

    def ball(self, center, radius, color, seg=10, mat=0):
        m = Mesh()
        ball(m, center, radius, 0, seg)
        self.parts.append((m.v[0], m.v[0], m.f, np.asarray(color, float), mat))

    def put(self, out, at, axis, scale=1.0):
        m = turn(axis) * scale
        for v0, v1, f, col, mat in self.parts:
            out.add(v0 @ m.T + at, f, mat, col, v1 @ m.T + at)


GOLDEN = math.pi * (3 - math.sqrt(5))


def rose(r, size, inner, outer, n=36, depth=1.0):
    """Gefüllte Blüte wie Pfingstrose oder Gartenrose: innen ein Knäuel, außen eine offene Schale."""
    head = Head()
    for i in range(n):
        t = (i / (n - 1)) ** 0.85
        length = size * lerp(0.5, 1.0, t) * r.uniform(0.9, 1.1)
        col = lerp(np.asarray(inner), np.asarray(outer), t)
        head.petal(
            dict(a0=lerp(1.38, 0.42, t) * depth + r.normal(0, 0.05), a1=lerp(2.1, 0.12, t ** 1.4) + r.normal(0, 0.08), wrap=lerp(1.0, 0.5, t), cup=lerp(0.5, 0.25, t)),
            dict(a0=lerp(1.4, 0.75, t), a1=lerp(2.2, 1.9, t), wrap=1.0, cup=0.5),
            col * 0.62, col, r, vein=0.08,
            az=i * GOLDEN + r.normal(0, 0.12), length=length, width=length * lerp(0.8, 1.08, t), r0=size * lerp(0.02, 0.2, t), h0=-size * 0.26 * t,
            p=1.7, q=0.55, e=1.2, ruffle=0.022, seed=r.uniform(0, 6))
    return head


def ranunculus(r, size, inner, outer, n=52):
    """Viele kurze, breite Blätter in dichten Lagen."""
    head = Head()
    for i in range(n):
        t = (i / (n - 1)) ** 0.9
        length = size * lerp(0.42, 0.9, t) * r.uniform(0.93, 1.07)
        col = lerp(np.asarray(inner), np.asarray(outer), t)
        head.petal(
            dict(a0=lerp(1.35, 0.5, t), a1=lerp(1.95, 0.75, t) + r.normal(0, 0.05), wrap=lerp(1.0, 0.75, t), cup=0.3),
            dict(a0=lerp(1.4, 0.8, t), a1=lerp(2.1, 1.9, t), wrap=1.0, cup=0.4),
            col * 0.7, col, r,
            az=i * GOLDEN + r.normal(0, 0.1), length=length, width=length * 1.25, r0=size * lerp(0.02, 0.24, t), h0=-size * 0.3 * t,
            p=1.9, q=0.5, e=1.0, ruffle=0.012, seed=r.uniform(0, 6), nu=9)
    return head


def anemone(r, size, color, heart, dust):
    """Offene Schale aus acht Blättern um ein dunkles Herz mit Staubgefäßen."""
    head = Head()
    for i in range(8):
        outer = i % 2
        length = size * (1.0 if outer else 0.9) * r.uniform(0.94, 1.06)
        head.petal(
            dict(a0=0.5 + 0.12 * outer + r.normal(0, 0.05), a1=0.06 + r.normal(0, 0.06), wrap=0.25, cup=0.3),
            dict(a0=1.15, a1=1.75, wrap=0.95, cup=0.5),
            np.asarray(color) * 0.8, color, r, vein=0.12,
            az=i * math.pi / 4 + r.normal(0, 0.06), length=length, width=length * 0.82, r0=size * 0.07, h0=-0.03 * size * outer,
            p=1.55, q=0.6, e=1.0, ruffle=0.018, seed=r.uniform(0, 6))
    head.ball((0, 0, 0.03 * size), (0.14 * size, 0.14 * size, 0.1 * size), heart, 12)
    for k in range(44):
        a, rad = k * GOLDEN, size * r.uniform(0.16, 0.25)
        head.ball((math.cos(a) * rad, math.sin(a) * rad, size * r.uniform(0.05, 0.1)), 0.022 * size, dust, 5)
    return head


def tulip(r, size, base, tip):
    """Schlanker Kelch aus sechs spitzen Blättern."""
    head = Head()
    for i in range(6):
        inner = i % 2
        head.petal(
            dict(a0=0.25, a1=1.5 - 0.12 * inner + r.normal(0, 0.04), wrap=0.9, cup=0.35),
            dict(a0=0.25, a1=1.78, wrap=1.0, cup=0.5),
            base, tip, r, vein=0.06,
            az=i * math.pi / 3 + r.normal(0, 0.05), length=size * r.uniform(0.95, 1.05), width=size * 0.72, r0=0.03 * size, h0=0.0,
            p=1.25, q=0.85, e=0.42, seed=r.uniform(0, 6))
    return head


def leaf(out, start, direction, normal, length, width, color, r, bend=0.3, q=1.0, p=1.0, fold=0.25, vein=0.3, cup=0.0):
    """Blatt, das bei start beginnt und in direction zeigt. normal ist seine Oberseite."""
    v, f, s, c = petal(0, length, width, bend, -bend, wrap=0, cup=cup, fold=fold, p=p, q=q, e=1.0, nu=9, nv=5)
    x = Vector(direction).normalized()
    z = (Vector(normal) - x * x.dot(Vector(normal))).normalized()
    m = np.array([x, z.cross(x), z]).T
    out.add(v @ m.T + np.asarray(start), f, 1, shade(np.asarray(color) * 0.75, color, s, c, r, vein))


STEM = (0.045, 0.1, 0.03)
GREEN = (0.03, 0.095, 0.03)
DUSTY = (0.13, 0.22, 0.2)


def stalk(out, length, r, thick=0.04, lean=0.18):
    """Leicht gebogener Stiel vom Vasenboden bis zur Blüte. Liefert Spitze und Richtung dort."""
    b = r.uniform(-lean, lean, 2) * length
    pts = np.array([(0, 0, -0.75), (0, 0, 0), (b[0] * 0.35, b[1] * 0.35, length * 0.5), (b[0], b[1], length)])
    out.color = STEM
    tube(out, pts, [thick, thick, thick * 0.9, thick * 0.8], 7, 1, steps=4)
    return pts[-1], pts[-1] - pts[-2]


def flower(kind, r, **look):
    """Eine Schnittblume mit Stiel. Der Ursprung liegt dort, wo der Stiel durch die Vasenöffnung läuft."""
    out = Tinted()
    size = look.pop("size")
    tip, tangent = stalk(out, look.pop("stem"), r, 0.028 + 0.03 * size)
    head = kind(r, size, **look)
    ball(out, tip - 0.06 * size * tangent / np.linalg.norm(tangent), 0.13 * size, 1, 8)
    head.put(out, tip, tangent)
    for u in r.uniform(0.25, 0.7, int(r.integers(1, 3))):
        a = r.uniform(0, 2 * math.pi)
        d = (math.cos(a), math.sin(a), 0.8)
        leaf(out, tip * u, d, (-d[0], -d[1], 1), r.uniform(0.7, 1.1), r.uniform(0.28, 0.4), GREEN, r)
    return out


def eucalyptus(r, length):
    """Zweig mit runden, graugrünen Blättern, der sich nach außen neigt."""
    out = Tinted()
    b = r.uniform(-1, 1, 2)
    b = b / np.linalg.norm(b) * length * r.uniform(0.2, 0.34)
    pts = np.array([(0, 0, -0.75), (0, 0, 0), (b[0] * 0.25, b[1] * 0.25, length * 0.42), (b[0] * 0.62, b[1] * 0.62, length * 0.76), (b[0], b[1], length * 0.98)])
    out.color = (0.12, 0.1, 0.06)
    tube(out, pts, [0.035, 0.035, 0.03, 0.022, 0.012], 6, 1, steps=5)
    path = lambda u: np.array(spline([(0, pts[1]), (0.42, pts[2]), (0.76, pts[3]), (1, pts[4])], u))
    for k, u in enumerate(np.linspace(0.16, 1, 13)):
        at, ahead = path(u), path(min(u + 0.03, 1)) - path(max(u - 0.03, 0))
        ahead = Vector(ahead).normalized()
        side = ahead.cross(Vector((math.cos(k * 1.9), math.sin(k * 1.9), 0.1))).normalized()
        size = lerp(0.78, 0.36, u) * r.uniform(0.85, 1.15)
        for sign in (-1, 1):
            d = side * sign + ahead * 0.35
            leaf(out, at, d, ahead + UP * 0.4, size, size * 0.95, np.asarray(DUSTY) * r.uniform(0.85, 1.2), r, bend=0.2, q=0.5, p=1.25, fold=0.08, vein=0.1, cup=0.25)
    return out


def ruscus(r, length):
    """Zweig mit spitzen, glänzend dunkelgrünen Blättern."""
    out = Tinted()
    b = r.uniform(-1, 1, 2)
    b = b / np.linalg.norm(b) * length * r.uniform(0.1, 0.24)
    pts = np.array([(0, 0, -0.75), (0, 0, 0), (b[0] * 0.3, b[1] * 0.3, length * 0.5), (b[0], b[1], length)])
    out.color = STEM
    tube(out, pts, [0.03, 0.03, 0.022, 0.01], 6, 1, steps=5)
    path = lambda u: np.array(spline([(0, pts[1]), (0.5, pts[2]), (1, pts[3])], u))
    for k, u in enumerate(np.linspace(0.14, 1, 16)):
        at, ahead = path(u), Vector(path(min(u + 0.03, 1)) - path(max(u - 0.03, 0))).normalized()
        a = k * 2.4
        side = ahead.cross(Vector((math.cos(a), math.sin(a), 0.2))).normalized()
        size = lerp(1.05, 0.55, u) * r.uniform(0.85, 1.15)
        leaf(out, at, side + ahead * 0.9, ahead.cross(side) + ahead * 0.3, size, size * 0.36, np.asarray(GREEN) * r.uniform(0.8, 1.3), r, bend=0.25, q=1.1, p=0.9)
    return out


def filler(r, length):
    """Kurzer, dicht belaubter Zweig, der das Innere des Straußes füllt."""
    out = Tinted()
    out.color = STEM
    tube(out, [(0, 0, -0.75), (0, 0, 0), (0, 0, length)], [0.03, 0.03, 0.015], 6, 1)
    for k in range(26):
        u = (k + 1) / 26
        a = k * GOLDEN
        d = Vector((math.cos(a), math.sin(a), lerp(0.2, 1.4, u)))
        size = lerp(1.25, 0.7, u) * r.uniform(0.85, 1.15)
        leaf(out, (0, 0, length * lerp(0.45, 1.0, u)), d, (-d.x, -d.y, 1.2), size, size * 0.42, np.asarray(GREEN) * r.uniform(0.7, 1.5), r, bend=0.35, q=1.0, p=0.9)
    return out


def sprig(r, length, color, size, count, glossy):
    """Verzweigter Stängel mit Beeren (glossy) oder winzigen weißen Blüten wie Schleierkraut."""
    out = Tinted()
    twig = (0.1, 0.06, 0.035) if glossy else (0.07, 0.11, 0.05)
    out.color = twig
    tube(out, [(0, 0, -0.75), (0, 0, 0), (0, 0, length * 0.55)], [0.028, 0.028, 0.02], 6, 1)
    for _ in range(count):
        a, up = r.uniform(0, 2 * math.pi), r.uniform(0.5, 1.0)
        start = np.array([0, 0, length * r.uniform(0.3, 0.55)])
        reach = length * r.uniform(0.25, 0.5)
        end = start + np.array([math.cos(a) * reach * (1.1 - up * 0.6), math.sin(a) * reach * (1.1 - up * 0.6), reach * up * 1.1])
        out.color = twig
        tube(out, [start, lerp(start, end, 0.5) + np.array([0, 0, 0.05 * length]), end], [0.016, 0.012, 0.008], 4, 1)
        for _ in range(3 if glossy else 6):
            at = end + r.normal(0, (0.1 if glossy else 0.22) * size / 0.1, 3) * (1 if glossy else 0.35)
            out.color = twig
            tube(out, [lerp(start, end, 0.75), at], [0.006, 0.005], 3, 1)
            ball(out, at, size * r.uniform(0.8, 1.15), 2 if glossy else 0, 8 if glossy else 6)
            out.c[-1] = np.broadcast_to(np.asarray(color) * r.uniform(0.75, 1.2), out.c[-1].shape)
    return out


# ---------------------------------------------------------------- Bühne
stage = Mesh()
size = 150
stage.add([(-size, -size, FLOOR), (size, -size, FLOOR), (size, 60, FLOOR), (-size, 60, FLOOR)], [(0, 1, 2, 3)])
place(stage.build("Bühnenboden", [boards()]))


def curtain(name, width, top, folds, seed, loc, rot=0.0, gather=0.0):
    """Schwerer Samtvorhang mit unregelmäßigen Falten. gather rafft ihn nach unten hin zusammen."""
    r = np.random.default_rng(seed)
    x = np.linspace(-width / 2, width / 2, int(width * 9))
    z = np.linspace(FLOOR - 0.1, top, 26)
    phase, wave = r.uniform(0, 6, 3), 2 * math.pi * folds / width
    X, Z = np.meshgrid(x, z)
    depth = 0.55 * np.sin(X * wave + phase[0] + 0.5 * np.sin(X * wave * 0.31 + phase[1])) + 0.22 * np.sin(X * wave * 2.3 + phase[2])
    depth = depth * (0.75 + 0.25 * np.sin(Z * 0.07 + X * 0.05)) + 0.12 * np.sin(Z * 0.35 + X * 0.8)
    X = X * (1 - gather * smooth(top, FLOOR, Z) * 0.25)
    idx = np.arange(X.size).reshape(X.shape)
    m = Mesh()
    m.add(np.stack([X, depth, Z], -1), np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4))
    return place(m.build(name, [VELVET], (0,)), loc, (0, 0, rot))


curtain("Vorhang hinten", 120, 60, 46, 1, (0, 19, 0))
curtain("Vorhang links", 34, 60, 13, 2, (-31, 9, 0), 0.85, 1)
curtain("Vorhang rechts", 34, 60, 13, 3, (32, 8, 0), -0.85, 1)

TABLE_R = 5.6
table = Mesh()
lathe(table, [(1.9, FLOOR), (2.0, FLOOR + 0.25), (1.1, FLOOR + 0.6), (0.5, FLOOR + 1.3), (0.42, -3.6), (0.75, -2.6), (0.5, -1.6), (0.55, -0.9), (1.6, -0.42)], 40, steps=4)
lathe(table, [(1.6, -0.42), (TABLE_R - 0.25, -0.42), (TABLE_R - 0.05, -0.3), (TABLE_R, -0.16), (TABLE_R - 0.04, -0.04), (TABLE_R - 0.16, 0), (0, 0)], 96)
place(table.build("Tisch", [WOOD], (0,)))

VASE_H, MOUTH = 3.5, 0.82
vase = Mesh()
lathe(vase, [(0.0, 0.0), (0.85, 0.0), (0.95, 0.06), (0.92, 0.2), (1.25, 0.75), (1.55, 1.5), (1.4, 2.25), (0.92, 2.9), (0.8, 3.2), (0.98, VASE_H), (MOUTH, VASE_H - 0.02), (0.68, 3.15), (0.8, 2.6)], 64, steps=6)
place(vase.build("Vase", [PORCELAIN], (0,)))
rim = Mesh()
tube(rim, [(math.cos(a) * 0.98, math.sin(a) * 0.98, VASE_H) for a in np.linspace(0, 2 * math.pi, 49)], [0.035] * 49, 8)
tube(rim, [(math.cos(a) * 0.95, math.sin(a) * 0.95, 0.07) for a in np.linspace(0, 2 * math.pi, 49)], [0.03] * 49, 8)
place(rim.build("Goldrand", [GOLD], (0,)))

# ---------------------------------------------------------------- Kerzen
# Ort auf dem Tisch, Höhe des Leuchters, Länge der Kerze, Einschaltzeitpunkt (0 bis 1 von "lit").
# Die Musik hat zu jeder Kerze einen Ton: 7,7 s, 7,97 s und 8,24 s.
CANDLES = [((-2.4, -3.9), 1.5, 2.0, 0.07), ((3.7, -3.0), 0.9, 1.7, 0.16), ((4.9, -0.2), 2.1, 2.1, 0.25)]
sticks, flames, candle_lamps = Mesh(), [], []
for (cx, cy), holder, wax, on in CANDLES:
    part = Mesh()
    lathe(part, [(0.0, 0.0), (0.62, 0.0), (0.66, 0.08), (0.3, 0.2), (0.14, 0.4), (0.2, holder * 0.5), (0.11, holder * 0.75), (0.16, holder - 0.12), (0.42, holder - 0.04), (0.44, holder + 0.04), (0.2, holder + 0.02), (0.0, holder + 0.02)], 24, steps=3)
    sticks.add(part.v[0] + np.array([cx, cy, 0]), part.f, 0)
    part = Mesh()
    lathe(part, [(0.17, holder), (0.17, holder + wax - 0.03), (0.13, holder + wax), (0.0, holder + wax - 0.03)], 16)
    sticks.add(part.v[0] + np.array([cx, cy, 0]), part.f, 1)
    tube(sticks, [(cx, cy, holder + wax - 0.04), (cx + 0.01, cy, holder + wax + 0.1)], [0.012, 0.01], 4, 2)
    part = Mesh()
    lathe(part, [(0.0, 0.0), (0.06, 0.05), (0.085, 0.14), (0.06, 0.28), (0.02, 0.42), (0.0, 0.5)], 10, steps=3)
    flame = part.build("Flamme", [CANDLE_FLAME], (0,))
    flame.attributes.new("an", "FLOAT", "POINT").data.foreach_set("value", [on] * part.count)
    flames.append((place(flame, (cx, cy, holder + wax + 0.07)), on))
    flames[-1][0].visible_shadow = False
    candle_lamps.append((lamp((cx, cy, holder + wax + 0.4), 0, (1, 0.6, 0.27), 0.12), 26, on, cx))
    candle_lamps[-1][0].data.volume_factor = 0.3
place(sticks.build("Leuchter", [GOLD, WAX, IRON], (0, 1)))

# ---------------------------------------------------------------- Strauß: wer wo steht
CENTER = np.array([0.0, 0.0, VASE_H - 0.1])  # Punkt in der Vasenöffnung, durch den alle Stiele laufen
BLUSH, CORAL, CREAM, WINE = (0.82, 0.36, 0.33), (0.75, 0.16, 0.1), (0.86, 0.74, 0.56), (0.24, 0.008, 0.02)
PEACH, BUTTER, PLUM, SNOW_WHITE = (0.85, 0.36, 0.14), (0.86, 0.6, 0.14), (0.2, 0.02, 0.1), (0.88, 0.86, 0.8)
INK, POLLEN = (0.012, 0.012, 0.03), (0.85, 0.55, 0.08)

# Sorte, Aussehen, Abstand der Blüte von der Vasenöffnung. Die Liste wird reihum auf die Plätze verteilt.
KINDS = [
    (rose, dict(size=1.0, inner=CORAL, outer=BLUSH, n=38), 2.75),
    (ranunculus, dict(size=0.64, inner=CORAL, outer=PEACH), 3.2),
    (anemone, dict(size=0.74, color=SNOW_WHITE, heart=INK, dust=(0.03, 0.02, 0.06)), 3.3),
    (rose, dict(size=0.95, inner=(0.13, 0.002, 0.01), outer=WINE, n=34), 2.85),
    (tulip, dict(size=1.0, base=(0.5, 0.2, 0.2), tip=(0.8, 0.5, 0.42)), 3.35),
    (rose, dict(size=1.0, inner=(0.82, 0.6, 0.38), outer=CREAM, n=36), 2.8),
    (ranunculus, dict(size=0.62, inner=PEACH, outer=BUTTER), 3.15),
    (anemone, dict(size=0.7, color=(0.4, 0.03, 0.12), heart=INK, dust=POLLEN), 3.3),
    (rose, dict(size=0.9, inner=(0.75, 0.24, 0.07), outer=(0.88, 0.5, 0.25), n=32, depth=0.92), 2.9),
    (tulip, dict(size=0.96, base=(0.1, 0.01, 0.06), tip=PLUM), 3.4),
    (ranunculus, dict(size=0.62, inner=(0.8, 0.62, 0.4), outer=SNOW_WHITE), 3.2),
]

FRONT = Vector((0.04, -0.86, 0.5)).normalized()  # hier steht die große Blüte, die sich zuletzt öffnet
spots = []
N = 58
for i in range(N):
    polar = math.acos(1 - (i + 0.6) / N * (1 - math.cos(math.radians(98))))
    az = i * GOLDEN + 0.9
    d = Vector((math.sin(polar) * math.cos(az), math.sin(polar) * math.sin(az), math.cos(polar)))
    if d.y > 0.5 and polar > math.radians(55):
        continue  # hinten unten sieht die Kamera nie
    spots.append(d)
hero_spot = max(range(len(spots)), key=lambda i: spots[i].dot(FRONT))
spots[hero_spot] = FRONT

stems = []  # (Objekt, Formschlüssel oder None, Richtung, Ursprung, Art)
for i, d in enumerate(spots):
    r = np.random.default_rng(100 + i)
    if i == hero_spot:
        kind, look, reach = rose, dict(size=1.25, inner=(0.78, 0.2, 0.2), outer=(0.86, 0.45, 0.42), n=48), 3.0
    else:
        kind, look, reach = KINDS[i % len(KINDS)]
    out = flower(kind, r, stem=reach * r.uniform(0.96, 1.05), **look)
    ob = place(out.build(f"Blüte {i}"))
    stems.append((ob, out.shape(ob), d, "hero" if i == hero_spot else "bloom"))

for i in range(22):
    r = np.random.default_rng(300 + i)
    az, polar = i * GOLDEN * 1.7 + 0.3, math.radians(r.uniform(38, 104))
    d = Vector((math.sin(polar) * math.cos(az), math.sin(polar) * math.sin(az) * (1 if math.sin(az) < 0.3 else 0.6), math.cos(polar))).normalized()
    which = i % 4
    if which == 0:
        out = eucalyptus(r, r.uniform(4.2, 5.0))
    elif which == 1:
        out = ruscus(r, r.uniform(3.9, 4.6))
    elif which == 2:
        out = sprig(r, r.uniform(3.6, 4.1), (0.3, 0.012, 0.02), 0.1, 6, True)
    else:
        out = sprig(r, r.uniform(3.7, 4.3), (0.9, 0.88, 0.82), 0.045, 9, False)
    stems.append((place(out.build(f"Grün {i}")), None, d, "green"))

for i in range(16):
    r = np.random.default_rng(400 + i)
    polar, az = math.acos(1 - (i + 0.5) / 16 * (1 - math.cos(math.radians(92)))), i * GOLDEN + 2.0
    d = Vector((math.sin(polar) * math.cos(az), math.sin(polar) * math.sin(az), math.cos(polar)))
    stems.append((place(filler(r, r.uniform(1.5, 2.1)).build(f"Füllgrün {i}")), None, d, "green"))

# Reihenfolge der Landung: erst Grün, dann Blüten von unten nach oben, die große zuletzt. Je Zählzeit landen zwei bis drei.
greens = [s for s in stems if s[3] == "green"]
greens = greens[22:] + greens[:22]  # Füllgrün zuerst
blooms = sorted([s for s in stems if s[3] == "bloom"], key=lambda s: s[2].z + 0.25 * rng.random())
order, late = greens[:24], greens[24:]
for k, s in enumerate(blooms):  # das restliche Grün kommt zwischen den Blüten
    order.append(s)
    if k % 4 == 1 and late:
        order.append(late.pop())
order += late
FIRST, LAST = 6, 26  # Zählzeiten: Takt 3 beginnt bei 6, die große Blüte landet auf 27 (8,64 s)
landings = [(s, (FIRST + round((LAST - FIRST) * (j / (len(order) - 1)) ** 0.92)) * BEAT) for j, s in enumerate(order)]
landings.append((next(s for s in stems if s[3] == "hero"), 27 * BEAT))
print("Stiele:", len(landings))

ORBIT = 2 * math.pi / (4 * BAR)  # ein Umlauf um den Lichtkegel in vier Takten
WALTZ = 2 * math.pi / (2 * BAR)  # ein Paar dreht sich in zwei Takten einmal umeinander
HOVER = 8.6  # Höhe, in der die Spirale über dem Strauß endet
flights = []
for j, ((ob, shape, d, kind), land) in enumerate(landings):
    ob.rotation_mode = "QUATERNION"
    origin = CENTER + np.array([d.x, d.y, 0]) * 0.42
    hover = origin + np.array(d) * 3.4
    solo = kind == "hero"
    if j % 2 == 0 or solo:  # je zwei Stiele tanzen als Paar denselben Weg, die große Blüte tanzt allein
        lead = dict(land=land, long=170 if solo else rng.uniform(125, 185), top=rng.uniform(19, 27), wide=rng.uniform(0.5, 0.95),
                    end=math.atan2(hover[1], hover[0]), turn=rng.uniform(0, 6))
    flights.append(dict(
        ob=ob, shape=shape, d=d, kind=kind, land=land, origin=origin, hover=hover, lead=lead,
        rest=UP.rotation_difference(d) @ Quaternion(UP, rng.uniform(0, 2 * math.pi)),
        arm=0.0 if solo else 1.3, side=math.pi * (j % 2), turns=rng.uniform(0.75, 1.0), sway=rng.uniform(0, 6)))


def ease_back(x):
    """Läuft etwas über das Ziel hinaus und federt zurück."""
    x = min(max(x, 0.0), 1.0) - 1
    return 1 + 2.3 * x ** 3 + 1.3 * x ** 2


def dance(fl, f, lit, phase):
    """Stellt einen Stiel für das Bild f: Spirale im Lichtkegel, Anflug, Eintauchen in die Vase, Nachfedern."""
    ob, d, land, lead = fl["ob"], fl["d"], fl["land"], fl["lead"]
    long = lead["long"]
    u = min(max((f - (land - long)) / long, 0.0), 1.0)  # eigener Fortschritt bis zur Landung
    g = min(max((f - (lead["land"] - long)) / long, 0.0), 1.0)  # Fortschritt des Paars auf der Spirale
    z = HOVER + (lead["top"] - HOVER) * (1 - g) ** 1.2
    psi = lead["end"] - ORBIT * max(lead["land"] - f, 0.0)
    rho = 0.25 * (SPOT[2] - z) * lead["wide"] * (1 - 0.85 * float(smooth(0.5, 1.0, g))) + 0.5
    eps = WALTZ * f + lead["turn"] + fl["side"]
    # Die Paare heben und senken sich gemeinsam im Takt
    pos = np.array([rho * math.cos(psi) + fl["arm"] * math.cos(eps), rho * math.sin(psi) + fl["arm"] * math.sin(eps), z - 0.3 * math.cos(2 * math.pi * f / BAR)])
    lean = Vector((-math.sin(psi) * 0.5 + math.cos(eps) * 0.3, math.cos(psi) * 0.5 + math.sin(eps) * 0.3, 1.0))
    v = min(max((u - 0.7) / 0.3, 0.0), 1.0)
    slide = ease_back((v - 0.3) / 0.7)
    target = lerp(fl["hover"], fl["origin"], slide)
    pos = lerp(pos, target, float(smooth(0.0, 0.5, v)))
    quat = UP.rotation_difference(lean.normalized()).slerp(UP.rotation_difference(d), float(smooth(0.0, 0.55, v)))
    spin = -2 * math.pi * fl["turns"] * (long / BAR) * (1 - u) ** 1.6
    quat = quat @ Quaternion(UP, spin) @ (UP.rotation_difference(d).inverted() @ fl["rest"])
    after = f - land
    if after > 0:
        axis = Vector((-d.y, d.x, 0.0))
        axis = axis.normalized() if axis.length > 1e-4 else Vector((1, 0, 0))
        wobble = 0.07 * math.exp(-after / 9) * math.sin(after * 0.55) + 0.009 * math.sin(phase + fl["sway"]) * float(smooth(0, 30, after))
        quat = Quaternion(axis, wobble) @ quat
    if fl.get("last") is not None and fl["last"].dot(quat) < 0:
        quat.negate()
    fl["last"] = quat.copy()
    ob.location, ob.rotation_quaternion = pos, quat
    ob.scale = (max(float(smooth(0.0, 0.1, g)), 0.001),) * 3  # die Blüten erscheinen oben im Licht, statt aufzuspringen
    ob.hide_render = f < lead["land"] - long
    key(ob, "location", f), key(ob, "rotation_quaternion", f), key(ob, "scale", f), key(ob, "hide_render", f)
    if fl["shape"] is not None:
        if fl["kind"] == "hero":  # landet als Knospe und geht auf, während die Kerzen angehen
            closed = 0.9 * (1 - float(smooth(0.42, 0.98, lit)))
        else:  # im Flug weit offen, beim Eintauchen kurz geschlossen, dann blüht sie auf
            closed = (0.3 - 0.55 * (1 - u) ** 0.6) if after <= 0 else 0.3 * (1 - float(smooth(0, 42, after)))
        fl["shape"].value = closed
        key(fl["shape"], "value", f)


# ---------------------------------------------------------------- Fuchs und Hase schauen vom Tisch aus zu
SEAT = (2.0, -3.5)
# Im hellen Scheinwerfer würde der Filzglanz die beiden ausbleichen
FELT.node_tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value = 0.2
SCARF.node_tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value = 0.2
before = set(bpy.data.objects)
pair = fox_and_hare(0.0, 0.0, 0.0)
seat = place(None, (*SEAT, 0.0), (0, 0, 0.3), 1.35)
for ob in set(bpy.data.objects) - before - {seat}:
    if ob.parent is None:
        ob.parent = seat

# ---------------------------------------------------------------- Blütenblätter auf dem Tisch
fallen = Tinted()
for k in range(14):
    r = np.random.default_rng(500 + k)
    a, rad = r.uniform(-2.6, -0.4), r.uniform(1.6, 4.9)
    if math.hypot(math.cos(a) * rad - SEAT[0], math.sin(a) * rad - SEAT[1]) < 1.7:
        continue  # dort sitzen die beiden
    col = [BLUSH, CORAL, CREAM, WINE, PEACH][k % 5]
    v, f, s, c = petal(r.uniform(0, 6), 0.55, 0.5, 0.5, -0.15, wrap=0.1, cup=0.6, p=1.6, q=0.55)
    v = v + np.array([math.cos(a) * rad, math.sin(a) * rad, 0.02 - v[:, 2].min()])
    fallen.add(v, f, 0, shade(np.asarray(col) * 0.7, col, s, c, r))
place(fallen.build("Blätter auf dem Tisch"))

# ---------------------------------------------------------------- Goldstaub und Staub im Licht
spark, spark_on = Mesh(), []
for k in range(280):
    t = rng.random() ** 1.5
    a = k * GOLDEN
    z = lerp(-0.2, 17, t) + rng.normal(0, 0.3)
    rad = lerp(3.6, 1.2, t) * rng.uniform(0.55, 1.35) + 2.0 * math.exp(-((z - 4.5) / 2.5) ** 2)
    before = spark.count
    ball(spark, (math.cos(a) * rad, math.sin(a) * rad * 0.85, z), rng.uniform(0.014, 0.034), 0, 5)
    spark_on += [0.3 + 0.55 * t + rng.uniform(0, 0.08)] * (spark.count - before)
spark_mesh = spark.build("Goldstaub", [SPARK], (0,))
spark_mesh.attributes.new("an", "FLOAT", "POINT").data.foreach_set("value", spark_on)
spark_ob = place(spark_mesh)
spark_ob.visible_shadow = False

mote_layers = []
for layer in range(3):
    motes, unit = Mesh(), Mesh()
    ball(unit, (0, 0, 0), 1, 0, 5)
    for _ in range(300):
        z = rng.uniform(FLOOR + 0.5, 34)
        a, rad = rng.uniform(0, 2 * math.pi), 0.26 * (SPOT[2] - z) * math.sqrt(rng.random())
        motes.add(unit.v[0] * rng.uniform(0.006, 0.014) + np.array([math.cos(a) * rad, math.sin(a) * rad, z]), unit.f)
    ob = place(motes.build("Staub", [MOTE]))
    ob.visible_shadow = False
    mote_layers.append(ob)

# ---------------------------------------------------------------- Licht und Dunst
world = bpy.data.worlds.new("Bühnendunkel")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.012, 0.008, 0.012, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.35


def spot(name, loc, aim, energy, color, angle, blend=0.35, radius=0.6, volume=1.0):
    data = bpy.data.lights.new(name, "SPOT")
    data.energy, data.color, data.spot_size, data.spot_blend, data.shadow_soft_size = energy, color, math.radians(angle), blend, radius
    data.volume_factor = volume
    ob = bpy.data.objects.new(name, data)
    ob.location = loc
    ob.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(ob)
    return data


key_light = spot("Scheinwerfer", SPOT, (0, 0, 3.0), 150000, (1.0, 0.86, 0.68), 30, radius=0.25, volume=0.45)
key_light.shadow_filter_radius = 2.5  # glättet das Rauschen in den Schatten der Blütenblätter
# Der sichtbare Lichtkegel ist schmaler als das Licht auf den Blüten, sonst läge Dunst über dem ganzen Bild
beam = spot("Lichtkegel", SPOT, (0, 0, 3.0), 150000, (1.0, 0.88, 0.72), 17, 0.7, 0.6, 2.6)
beam.diffuse_factor = beam.specular_factor = beam.transmission_factor = 0.12
rim_light = spot("Gegenlicht", (11, 15, 30), (0, 0, 4.5), 60000, (0.5, 0.66, 1.0), 26, 0.5, 0.4, 0.5)
rim_light.shadow_filter_radius = 2.5
fill_light = spot("Aufhellung", (-9, -30, 9), (0, 0, 4), 9000, (1.0, 0.78, 0.6), 34, 0.8, 3.0, 0.0)
fill_light.use_shadow = False
house_light = spot("Saallicht", (0, -70, 26), (0, 12, 10), 80000, (1.0, 0.72, 0.6), 100, 0.7, 4.0, 0.0)
house_light.use_shadow = False
foot_lights = []  # Rampenlicht am vorderen Bühnenrand, wärmt am Ende den Vorhang
for x in (-20, -10, 0, 10, 20):
    ob = lamp((x, 6, FLOOR + 0.6), 0, (1.0, 0.5, 0.24), 1.2)
    ob.data.use_shadow, ob.data.volume_factor = False, 0.05
    ob.data.specular_factor = 0  # sonst spiegeln sie sich als helle Flecken im Bühnenboden
    foot_lights.append(ob)

fog = Mesh()
box = np.array([(x, y, z) for x in (-45, 45) for y in (-70, 20) for z in (FLOOR, 52)], float)
fog.add(box, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
FOG = bpy.data.materials.new("Dunst")
FOG.use_nodes = True
fn, fl_ = FOG.node_tree.nodes, FOG.node_tree.links
fn.clear()
fout, vol, geo = fn.new("ShaderNodeOutputMaterial"), fn.new("ShaderNodeVolumePrincipled"), fn.new("ShaderNodeNewGeometry")
fl_.new(vol.outputs[0], fout.inputs["Volume"])
vol.inputs["Color"].default_value = (0.9, 0.9, 1.0, 1)
vol.inputs["Anisotropy"].default_value = 0.35
clouds = fn.new("ShaderNodeTexNoise")
clouds.inputs["Scale"].default_value, clouds.inputs["Detail"].default_value = 0.09, 3
fl_.new(geo.outputs["Position"], clouds.inputs["Vector"])
dens = fn.new("ShaderNodeMapRange")
dens.inputs["From Min"].default_value, dens.inputs["From Max"].default_value = 0.3, 0.75
dens.inputs["To Min"].default_value, dens.inputs["To Max"].default_value = 0.0025, 0.01
fl_.new(clouds.outputs["Fac"], dens.inputs[0])
fl_.new(dens.outputs[0], vol.inputs["Density"])
fog_ob = place(fog.build("Dunst", [FOG]))
fog_ob.display_type = "WIRE"

# ---------------------------------------------------------------- Kamera
cam, cam_data = camera()
END = Vector((0.6, -17.6, 6.6)) if tall else Vector((3.0, -15.3, 5.9))
# Im Querformat bleibt die rechte Bildhälfte frei für den Gruß, Strauß, Kerzen und die beiden stehen links davon
AIM_END = Vector((0.0, 0.0, 5.75)) if tall else Vector((4.6, 0.0, 3.6))
AIM_START = Vector((0.0, 0.0, 9.5))
LENS = 27
KEYS = [(0.0, (-12, -35, 14)), (0.3, (-9.5, -27.5, 11)), (0.6, (-5.0, -22, 8.6)), (0.85, (-1.0, -18.8, 7.1)), (1.0, tuple(END))]
if not tall:
    KEYS[3] = (0.85, (0.8, -17.4, 6.7))
FLIGHT = 300

prev = None
for f in range(FILM + LOOP + 1):
    t = min(f / FLIGHT, 1)
    t = 1 - (1 - t) ** 2.0  # zügig heran, dann langsam ausgleiten
    pos = Vector(spline(KEYS, t))
    look = AIM_START.lerp(AIM_END, float(smooth(0.1, 1.0, t)))
    quat = (look - pos).to_track_quat("-Z", "Y")
    e = quat.to_euler("XYZ", prev) if prev else quat.to_euler()
    prev = e
    cam.location, cam.rotation_euler = pos, e
    cam_data.lens = LENS - 2 * (1 - float(smooth(0.2, 1, t)))
    key(cam, "location", f), key(cam, "rotation_euler", f), key(cam_data, "lens", f)

    phase = 2 * math.pi * (f - FILM) / LOOP
    lit = (f - 222) / 88  # 0 bis 1, während die Kerzen angehen und der Goldstaub aufsteigt
    for fl in flights:
        dance(fl, f, lit, phase)
    animate_pair(pair, f, lit, phase)

    for mat in (CANDLE_FLAME, SPARK):
        n = mat.node_tree.nodes
        n["Zeit"].outputs[0].default_value = min(max(lit, -0.1), 1.3) if f < FILM else 1.3
        n["Phase"].outputs[0].default_value = phase * 3
        key(n["Zeit"].outputs[0], "default_value", f), key(n["Phase"].outputs[0], "default_value", f)
    for light, energy, on, ph in candle_lamps:
        light.data.energy = energy * float(smooth(on, on + 0.2, lit)) * (1 + 0.1 * math.sin(phase * 3 + ph) + 0.06 * math.sin(phase * 7 + ph * 3))
        key(light.data, "energy", f)
    for i, (ob, on) in enumerate(flames):  # vor dem Anzünden gibt es keine Flamme
        grown = max(float(smooth(on - 0.01, on + 0.08, lit)), 0.001)
        ob.scale = (grown, grown, grown * (1 + 0.1 * math.sin(phase * 3 + i * 2.1)))
        key(ob, "scale", f)
    glow = float(smooth(0.25, 1.05, lit))
    for i, light in enumerate(foot_lights):
        light.data.energy = 700 * glow * (1 + 0.03 * math.sin(phase * 2 + i))
        key(light.data, "energy", f)
    fill_light.energy = 9000 + 9000 * glow
    key(fill_light, "energy", f)

    # Der Staub im Lichtkegel treibt in kleinen Kreisen, der Goldstaub hebt und senkt sich
    for i, ob in enumerate(mote_layers):
        ob.location = (0.5 * math.sin(phase + i * 2.1), 0.5 * math.cos(phase + i * 2.1), 0.7 * math.sin(phase + i * 1.3))
        key(ob, "location", f)
    spark_ob.location.z = 0.25 * math.sin(phase)
    spark_ob.rotation_euler.z = 0.06 * math.sin(phase + 1)
    key(spark_ob, "location", f), key(spark_ob, "rotation_euler", f)

render(exposure=0.4, fog_end=110)

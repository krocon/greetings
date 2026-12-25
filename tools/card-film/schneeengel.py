"""Baut und rendert den Kartenfilm "Schnee-Engel": Nachtflug zu einer Waldkapelle, am Hang davor zwei Schnee-Engel.

Fuchs und Hase haben sie in den Schnee gewischt und sitzen daneben. Zum Schluss fällt Sternenlicht auf die Engel.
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
CUBE = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]

# ---------------------------------------------------------------- Kamerapfad
# Die Kamera endet vor dem Hang. Im Querformat steht die Kapelle links, rechts bleibt Platz für den Gruß.
# Im Hochformat bleibt sie weiter weg: Schmale Handys zeigen nur die mittleren zwei Drittel der Bildbreite,
# dort müssen beide Engel, Kapelle und Stern Platz finden. Deshalb rücken dort auch Kapelle und Stern zusammen.
END = Vector((-0.3, -13.8, 2.35)) if tall else Vector((-0.2, -9.2, 2.75))
AIM_END = Vector((-0.3, 15.2, 5.0)) if tall else Vector((5.6, 14.1, 3.05))
CHAPEL_X = 1.6 if tall else 0.0
LENS = 26 if tall else 27
# Zeit (0 bis 1), Position. Erst hoch über dem Wald, dann hinab auf die Wiese und flach den Spuren nach.
KEYS = [(0.0, (-7, -178, 43)), (0.2, (-10, -138, 36)), (0.42, (-8.0, -94, 21)), (0.58, (-5.0, -62, 8.5)), (0.7, (-3.0, -44, 4.6)),
        (0.84, (-1.0, -26.5, 3.1)), (1.0, tuple(END))]
FLIGHT = 262
PATH = np.array([spline(KEYS, t) for t in np.linspace(0, 1, 400)])


def path_x(y):
    return np.interp(y, PATH[:, 1], PATH[:, 0])


# ---------------------------------------------------------------- Gelände
BANK_Y, BANK_L, BANK_H, EASE = -3.3, 4.6, 2.39, 0.2  # Fuß des Hangs, Länge, Höhe, Anteil der Rundung oben und unten
SLOPE = BANK_H / ((1 - EASE) * BANK_L)  # Steigung im geraden Teil, dort liegen die Engel
TILT = math.hypot(1, SLOPE)  # Weg am Hang je Meter in y
CHAPEL_Y = 15.0
SEAT = (-0.25, -1.75)  # Mulde im Hang, in der Fuchs und Hase sitzen


def ground(x, y):
    """Höhe des Schnees ohne die Abdrücke: Tal unter der Flugbahn, Wiese, Hang, Kuppe mit der Kapelle, hinten Berge."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    valley = 26 * smooth(18, 130, np.abs(x + 9 * np.sin(y * 0.03))) * smooth(-10, -70, y) + 30 * smooth(24, 150, np.abs(x)) * smooth(-90, 60, y)
    crag = 0.55 * (1 - np.abs(np.sin(x * 0.019 + y * 0.011 + 1))) + 0.3 * (1 - np.abs(np.sin(x * 0.043 - y * 0.029 + 2))) + 0.15 * (1 - np.abs(np.sin(x * 0.097 + y * 0.071)))
    far = 42 * smooth(70, 260, y) + 46 * smooth(250, 520, y) * (0.7 + 0.6 * crag)
    waves = 1.6 * np.sin(x * 0.09 + 1) * np.sin(y * 0.07) + 0.5 * np.sin(x * 0.31) * np.cos(y * 0.27)
    calm = smooth(0.55, 1.7, np.hypot(x / 15, (y - 7) / 22))
    small = 0.07 * np.sin(x * 1.7 + 0.4 * y) * np.sin(y * 1.3 + 1) + 0.03 * np.sin(x * 4.1) * np.sin(y * 3.7)

    def slope(y):
        s = (y - BANK_Y + 0.006 * x * x) / BANK_L
        rise = np.where(s < EASE, np.clip(s, 0, None) ** 2 / (2 * EASE),
                        np.where(s < 1 - EASE, s - EASE / 2, 1 - EASE - np.clip(1 - s, 0, None) ** 2 / (2 * EASE)))
        return BANK_H * rise / (1 - EASE)

    # Die Kuppe steigt hinter der Hangkante sanft weiter und ist neben den Engeln leicht gewellt
    top = 0.9 * smooth(1, 16, y) + 0.3 * np.sin(x * 0.45 + 2) * smooth(2.6, 6, np.abs(x)) * smooth(-1, 2, y) * smooth(14, 5, y)
    seat = smooth(1.0, 0.3, np.hypot((x - SEAT[0]) / 1.25, (y - SEAT[1]) / 0.75))
    bank = slope(y) * (1 - seat) + slope(np.full_like(y, SEAT[1] - 0.2)) * seat
    return (valley + far + waves) * calm + small * (0.35 + 0.65 * calm) * (1 - seat) + bank + top


def seg(u, w, a, b, ra, rb):
    """Abstand zu einer Strecke, deren Dicke von ra nach rb läuft."""
    du, dw = b[0] - a[0], b[1] - a[1]
    t = np.clip(((u - a[0]) * du + (w - a[1]) * dw) / (du * du + dw * dw), 0, 1)
    return np.hypot(u - a[0] - t * du, w - a[1] - t * dw) - (ra + t * (rb - ra))


def fan(u, w, c, radius, mid, half, scallops=0):
    """Fächer, den ein Arm oder die Beine in den Schnee wischen. Liefert Abstand und Winkel im Fächer."""
    du, dw = u - c[0], w - c[1]
    r = np.hypot(du, dw)
    turn = (np.arctan2(dw, du) - mid + math.pi) % (2 * math.pi) - math.pi
    edge = r * np.sin(np.clip(np.abs(turn) - half, -math.pi / 2, math.pi / 2))
    if scallops:
        radius = radius * (1 - 0.09 * np.abs(np.sin(turn * scallops / 2)))
    return np.maximum(r - radius, edge), turn


# Maße in Metern am Hang, w zeigt hinauf zum Kopf. Der Hase hat lange Ohren, der Fuchs spitze Ohren und seinen Schwanz.
ANGELS = {
    "hase": dict(body=(0.21, 0.3), head=(0.43, 0.18), arm=(0.1, 0.17, 0.5), skirt=(-0.02, 0.62, 31), depth=0.1,
                 ears=[((-0.07, 0.55), (-0.3, 0.93), 0.075, 0.06), ((0.07, 0.56), (0.13, 1.04), 0.075, 0.06)], tail=[]),
    "fuchs": dict(body=(0.27, 0.4), head=(0.55, 0.21), arm=(0.13, 0.24, 0.64), skirt=(-0.05, 0.74, 27), depth=0.12,
                  ears=[((-0.12, 0.68), (-0.23, 0.99), 0.09, 0.012), ((0.12, 0.68), (0.23, 0.99), 0.09, 0.012)],
                  tail=[(0.0, -0.5, 0.11), (-0.14, -0.86, 0.16), (-0.4, -1.1, 0.185), (-0.7, -1.17, 0.16), (-0.93, -1.06, 0.1), (-1.02, -0.9, 0.03)]),
}
ANGEL_AT = {"fuchs": (-1.6, -0.8, 0.06), "hase": (1.5, -0.78, -0.06)}  # x, y, Drehung
FEATHERS = 16


def angel(u, w, kind):
    """Abstand zum Rand des Abdrucks (innen negativ) und Stärke der Federrillen."""
    a = ANGELS[kind]
    d = (np.hypot(u / a["body"][0], w / a["body"][1]) - 1) * a["body"][0]
    d = np.minimum(d, np.hypot(u, w - a["head"][0]) - a["head"][1])
    for p, q, ra, rb in a["ears"]:
        d = np.minimum(d, seg(u, w, p, q, ra, rb))
    for p0, p1 in zip(a["tail"][:-1], a["tail"][1:]):
        d = np.minimum(d, seg(u, w, p0[:2], p1[:2], p0[2], p1[2]))
    solid, ridges = d, np.zeros_like(d)
    ax, aw, al = a["arm"]
    for side in (-1, 1):
        wing, turn = fan(u, w, (side * ax, aw), al, math.radians(90 - side * 81.5), math.radians(53.5), FEATHERS)
        ridges = np.where((wing < solid) & (wing < 0.02), np.abs(np.sin(turn * FEATHERS / 2)), ridges)
        d = np.minimum(d, wing)
    sw, sl, sh = a["skirt"]
    skirt, turn = fan(u, w, (0, sw), sl, -math.pi / 2, math.radians(sh))
    ridges = np.where((skirt < solid) & (skirt < 0.02), 0.5 * np.abs(np.sin(turn * 9)), ridges)
    return np.minimum(d, skirt), ridges


def on_slope(x, y, kind):
    """Rechnet Bodenkoordinaten in die des Engels um."""
    ax, ay, turn = ANGEL_AT[kind]
    du, dw = np.asarray(x, float) - ax, (np.asarray(y, float) - ay) * TILT
    return du * math.cos(turn) + dw * math.sin(turn), -du * math.sin(turn) + dw * math.cos(turn)


def imprint(x, y):
    """Wie tief die Engel in den Schnee gedrückt sind und wo ihr Inneres liegt (0 bis 1)."""
    drop, inside = np.zeros(np.shape(x)), np.zeros(np.shape(x))
    for kind in ANGEL_AT:
        d, ridges = angel(*on_slope(x, y, kind), kind)
        deep = smooth(0, 0.07, -d)
        drop += ANGELS[kind]["depth"] * deep * (1 - 0.3 * ridges) - 0.018 * np.exp(-((d - 0.03) / 0.035) ** 2) * (d > 0)
        inside = np.maximum(inside, smooth(-0.01, 0.06, -d))
    return drop, inside


# Schnee wie in bausteine.py, dazu ein Schimmer im Inneren der Engel (Attribut "engel", Knoten "Glanz")
GROUND = snowy("Schnee am Hang", (0.74, 0.82, 0.94), (0.84, 0.89, 0.97), 5, 6, 3, bump=0.25)
gn, gl = GROUND.node_tree.nodes, GROUND.node_tree.links
mark, GLOW, shimmer = gn.new("ShaderNodeAttribute"), gn.new("ShaderNodeValue"), gn.new("ShaderNodeMath")
mark.attribute_name, GLOW.name, shimmer.operation = "engel", "Glanz", "MULTIPLY"
gl.new(mark.outputs["Fac"], shimmer.inputs[0])
gl.new(GLOW.outputs[0], shimmer.inputs[1])
gl.new(shimmer.outputs[0], gn["Principled BSDF"].inputs["Emission Strength"])
gn["Principled BSDF"].inputs["Emission Color"].default_value = (0.62, 0.8, 1.0, 1)

# Feines Gitter nur dort, wo die Engel liegen
FINE = 0.016
gx = np.sign(np.linspace(-1, 1, 260)) * np.abs(np.linspace(-1, 1, 260)) ** 1.8 * 330
gx = np.sort(np.concatenate([gx[(gx < -3.0) | (gx > 2.45)], np.arange(-2.95, 2.4, FINE)]))
gy = np.concatenate([np.linspace(-330, -32, 110), np.linspace(-31.8, -2.6, 150), np.arange(-2.54, 0.34, FINE / TILT * 1.1),
                     np.linspace(0.4, 46, 200), np.linspace(47, 520, 100)])
X, Y = np.meshgrid(gx, gy)
drop, inside = imprint(X, Y)
terrain = Mesh()
idx = np.arange(X.size).reshape(X.shape)
terrain.add(np.stack([X, Y, ground(X, Y) - drop], -1), np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4))
terrain_mesh = terrain.build("Boden", [GROUND], (0,))
terrain_mesh.attributes.new("engel", "FLOAT", "POINT").data.foreach_set("value", inside.ravel())
place(terrain_mesh)


def floor(x, y):
    """Höhe des Schnees mit den Abdrücken."""
    return ground(x, y) - imprint(x, y)[0]


# ---------------------------------------------------------------- Kapelle
PLASTER = snowy("Putz", (0.46, 0.43, 0.39), (0.62, 0.59, 0.54), 1.2, 1.5, 9, bump=0.15)
STONE = snowy("Stein", (0.11, 0.11, 0.13), (0.3, 0.29, 0.31), 1.1, 1.4, 5, bump=0.6)
SHINGLE = snowy("Schindeln", (0.03, 0.02, 0.017), (0.13, 0.075, 0.05), 0.5, 0.82, 16, bump=0.8, stretch=(1, 1, 3.5))
WOOD = snowy("Holz", (0.05, 0.026, 0.016), (0.2, 0.1, 0.05), 1.1, 1.4, 5, bump=0.5, stretch=(7, 7, 0.5))
BELFRY = plain("Glockenstube", (1.0, 0.55, 0.2), 1, 0, 2.2)


def glass_material():
    """Bleiglas: Die Farbe je Punkt (Attribut "Farbe") leuchtet von innen."""
    mat, n, l, bsdf = material("Bleiglas")
    ca = n.new("ShaderNodeAttribute")
    ca.attribute_name = "Farbe"
    l.new(ca.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Base Color"].default_value = (0.015, 0.012, 0.01, 1)
    bsdf.inputs["Roughness"].default_value = 0.3
    return mat, bsdf.inputs["Emission Strength"]


GLASS, GLASS_GLOW = glass_material()
LEAD = np.array((0.012, 0.01, 0.008))
ROSE_R = 0.66


def rose(u, v):
    """Rundes Sternfenster: Farbe je Punkt und ob er im Fenster liegt. u und v in Metern um die Mitte."""
    r, th = np.hypot(u, v), np.arctan2(v, u) + math.pi / 2  # eine Zacke zeigt nach oben
    eighth = math.pi / 8
    fold = np.abs((th + eighth) % (2 * eighth) - eighth)
    ro, ri = 0.47, 0.2
    dx, dy = ri * math.cos(eighth) - ro, ri * math.sin(eighth)
    edge = ro * dy / (np.cos(fold) * dy - np.sin(fold) * dx)  # Rand des achtzackigen Sterns in dieser Richtung
    field = np.floor(th / eighth).astype(int)
    col = np.where((field % 2 == 0)[..., None], (0.025, 0.1, 0.5), (0.04, 0.2, 0.68))
    col = np.where((r < edge)[..., None], np.where((field % 2 == 0)[..., None], (1.0, 0.74, 0.22), (1.0, 0.5, 0.1)), col)
    col = np.where((r < 0.075)[..., None], (1.0, 0.93, 0.62), col)
    rim = np.floor(th / eighth + 0.5).astype(int) % 2 == 0
    col = np.where((r > 0.56)[..., None], np.where(rim[..., None], (0.7, 0.045, 0.035), (1.0, 0.5, 0.1)), col)
    col = col * (1.3 - 0.55 * r / ROSE_R)[..., None] * (1 + 0.22 * np.sin(13 * u + 5 * v) * np.sin(9 * v - 4 * u))[..., None]
    spoke = np.abs(r * np.sin((th + eighth / 2) % eighth - eighth / 2)) < 0.006
    half = np.abs(r * np.sin(th % eighth - eighth / 2)) < 0.006
    lead = (np.abs(r - edge) < 0.011) | (np.abs(r - 0.56) < 0.009) | (spoke & (r < 0.56)) | (half & (r > 0.56)) | (np.abs(r - 0.075) < 0.006)
    return np.where(lead[..., None], LEAD, col), r < ROSE_R


LANCET = (0.22, 0.85)  # halbe Breite, Höhe bis zum Bogenansatz


def lancet(u, v, grow=0.0):
    """Spitzbogenfenster mit Rauten: u quer um die Mitte, v ab der Unterkante."""
    half, rect = LANCET[0] + grow, LANCET[1]
    arch = np.minimum(2 * half - np.hypot(u + half, v - rect), 2 * half - np.hypot(u - half, v - rect))
    margin = np.minimum(half - np.abs(u), np.where(v < rect, v + grow, arch))
    a, b = (u + v) / 0.125, (u - v) / 0.125
    tone = (np.sin(np.floor(a) * 12.9898 + np.floor(b) * 78.233) * 43758.5453) % 1
    col = np.array((1.0, 0.6, 0.2)) * (0.7 + 0.6 * tone)[..., None]
    col = np.where((tone > 0.86)[..., None], (0.8, 0.14, 0.08), np.where((tone < 0.1)[..., None], (0.12, 0.33, 0.8), col))
    col = np.where((margin < 0.045)[..., None], np.where((np.floor(v / 0.09) % 2 == 0)[..., None], (0.6, 0.04, 0.035), (0.05, 0.2, 0.62)), col)
    lead = (np.abs(a % 1 - 0.5) > 0.44) | (np.abs(b % 1 - 0.5) > 0.44) | (np.abs(margin - 0.045) < 0.006)
    return np.where(lead[..., None], LEAD, col), margin > 0


def pane(out, colors, us, vs, picture, to_world, mat=0):
    """Fläche aus kleinen Feldern. picture liefert Farbe und Umriss, to_world legt u und v in den Raum."""
    U, V = np.meshgrid(us, vs)
    col, inside = picture(U, V)
    idx = np.arange(U.size).reshape(U.shape)
    keep = inside[:-1, :-1] & inside[:-1, 1:] & inside[1:, 1:] & inside[1:, :-1]
    quads = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1)[keep]
    out.add(to_world(U.ravel(), V.ravel()), quads, mat)
    if colors is not None:
        colors.append(col.reshape(-1, 3))


def box(out, x, y, z, mat):
    out.add([(a, b, c) for a in x for b in y for c in z], CUBE, mat)


def chapel(loc):
    """Kleine verputzte Kapelle mit Dachreiter. Die Front mit Tür und Sternfenster schaut nach -y."""
    W, D, HW, FLOOR = 4.0, 6.6, 3.0, 0.45
    pitch = math.radians(48)
    HR = HW + W / 2 * math.tan(pitch)
    out, glass, colors = Mesh(), Mesh(), []
    box(out, (-W / 2 - 0.1, W / 2 + 0.1), (-0.1, D + 0.1), (-1.5, FLOOR), 1)
    box(out, (-W / 2, W / 2), (0, D), (FLOOR - 0.02, HW), 0)
    out.add([(-W / 2, 0, HW), (W / 2, 0, HW), (0, 0, HR), (-W / 2, D, HW), (W / 2, D, HW), (0, D, HR)], [(0, 1, 2), (3, 5, 4)], 0)

    # Dach mit einer dicken Schneedecke
    run = (W / 2 + 0.45) / math.cos(pitch)
    for side in (-1, 1):
        along, up = np.array([side * math.cos(pitch), 0, -math.sin(pitch)]), np.array([side * math.sin(pitch), 0, math.cos(pitch)])
        at = lambda s, y, t: np.array([0, y, HR + 0.1]) + s * along + t * up
        out.add([at(s, y, t) for s in (0, run) for y in (-0.5, D + 0.5) for t in (-0.14, 0)], CUBE, 2)
        s, y = np.meshgrid(np.linspace(-0.22 * math.tan(pitch), run + 0.1, 18), np.linspace(-0.6, D + 0.6, 44))
        full = smooth(0, 0.3, y + 0.6) * smooth(0, 0.3, D + 0.6 - y) * smooth(0, 0.22, run + 0.1 - s)
        lift = -0.14 + (0.36 + 0.05 * np.sin(y * 2.3 + side) * np.sin(s * 3.1) * smooth(0, 0.5, s)) * full
        idx = np.arange(s.size).reshape(s.shape)
        out.add(np.array([0, 0, HR + 0.1]) + s[..., None] * along + y[..., None] * np.array([0, 1, 0]) + lift[..., None] * up,
                np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4), 5)

    # Dachreiter mit Glockenstube und spitzem Helm
    top = HR + 0.95
    box(out, (-0.5, 0.5), (0.3, 1.3), (HR - 0.7, top), 3)
    box(out, (-0.62, 0.62), (0.18, 1.42), (top, top + 0.1), 2)
    for x, y in (((-0.17, 0.17), (0.285, 0.3)), ((-0.515, -0.5), (0.63, 0.97)), ((0.5, 0.515), (0.63, 0.97))):
        box(out, x, y, (HR + 0.28, HR + 0.74), 6)
    tube(out, [(0, 0.8, top + 0.1), (0, 0.8, top + 0.55), (0, 0.8, top + 3.1)], [0.86, 0.48, 0.03], 8, 2)
    tube(out, [(0, 0.8, top + 3.0), (0, 0.8, top + 3.55)], [0.022, 0.012], 6, 4)
    ball(out, (0, 0.8, top + 3.33), 0.085, 4, 12)

    # Tür mit Steinbogen und Stufe
    def arch(half, rect, y, mat):
        ring = [(-half, y, FLOOR), (half, y, FLOOR)] + [(half * math.cos(a), y, FLOOR + rect + half * math.sin(a)) for a in np.linspace(0, math.pi, 15)]
        out.add([(0, y, FLOOR + rect)] + ring, [(0, i, i % len(ring) + 1) for i in range(1, len(ring) + 1)], mat)

    arch(0.68, 1.42, -0.04, 1)
    arch(0.54, 1.38, -0.08, 3)
    for z in (0.5, 1.25):
        box(out, (-0.5, 0.5), (-0.1, -0.08), (FLOOR + z, FLOOR + z + 0.05), 7)
    ball(out, (0.34, -0.12, FLOOR + 0.95), 0.035, 4, 8)
    box(out, (-1.05, 1.05), (-0.8, -0.05), (-1.5, FLOOR - 0.12), 1)

    # Fenster: das Sternfenster im Giebel, schmale Spitzbogenfenster neben der Tür und an den Seiten
    ZC = FLOOR + 3.15
    grid = np.linspace(-ROSE_R, ROSE_R, 150)
    pane(glass, colors, grid, grid, rose, lambda u, v: np.stack([u, np.full_like(u, -0.03), ZC + v], -1))
    circle = [(math.cos(a) * 0.7, -0.05, ZC + math.sin(a) * 0.7) for a in np.linspace(0, 2 * math.pi, 41)]
    tube(out, circle, [0.075] * 41, 8, 1)
    us, vs = np.linspace(-0.3, 0.3, 52), np.linspace(-0.08, 1.42, 126)
    frame = lambda u, v: (None, lancet(u, v, 0.07)[1])
    walls = [lambda u, v, n, sx=sx: np.stack([sx * 1.38 + u, np.full_like(u, -n), FLOOR + 0.8 + v], -1) for sx in (-1, 1)]
    walls += [lambda u, v, n, sx=sx, y=y: np.stack([np.full_like(u, sx * (W / 2 + n)), y + sx * u, FLOOR + 0.95 + v], -1) for sx in (-1, 1) for y in (1.9, 3.5, 5.1)]
    for wall in walls:
        pane(glass, colors, us, vs, lancet, lambda u, v: wall(u, v, 0.03))
        pane(out, None, us[::2], vs[::2], frame, lambda u, v: wall(u, v, 0.015), 1)
    gm = glass.build("Fenster", [GLASS], ())
    gm.color_attributes.new("Farbe", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.concatenate([np.concatenate(colors), np.ones((glass.count, 1))], 1).ravel())
    place(gm, loc)
    place(out.build("Kapelle", [PLASTER, STONE, SHINGLE, WOOD, GOLD, SNOW, BELFRY, IRON], (4, 5)), loc)
    return ZC, FLOOR


CHAPEL = (CHAPEL_X, CHAPEL_Y, float(ground(CHAPEL_X, CHAPEL_Y + 2)))
ROSE_Z, DOOR_Z = chapel(CHAPEL)
chapel_lights = [(lamp((CHAPEL[0], CHAPEL[1] - 1.8, CHAPEL[2] + ROSE_Z - 0.4), 55, (1.0, 0.62, 0.3), 0.6), 55),
                 (lamp((CHAPEL[0], CHAPEL[1] - 4.5, CHAPEL[2] + 1.0), 80, (1.0, 0.58, 0.26), 0.9), 80)]
bracket = Mesh()
tube(bracket, [(0, 0, 0), (0, -0.55, 0.08)], [0.016] * 2, 5)
place(bracket.build("Laternenarm", [IRON]), (CHAPEL[0] + 0.95, CHAPEL[1], CHAPEL[2] + DOOR_Z + 2.2))
hang(CHAPEL[0] + 0.95, CHAPEL[1] - 0.55, CHAPEL[2] + DOOR_Z + 2.28, 0.18, 55, 0.8)

# ---------------------------------------------------------------- Wald
far_firs = [fir(10, 15, 9, 7, 0, 0.75, seed=i).build(f"Tanne fern {i}", [NEEDLE, SNOW, BARK], (1, 2)) for i in range(4)]
near_firs = [fir(10, 24, 11, 13, 9, 0.8, seed=20 + i).build(f"Tanne nah {i}", [NEEDLE, SNOW, BARK], (1, 2)) for i in range(4)]


def blocks_camera(x, y, size):
    """Ragt eine Tanne dieser Größe in die Flugbahn?"""
    top = float(ground(x, y)) + 12.5 * size
    near = np.hypot(PATH[:, 0] - x, PATH[:, 1] - y) < 3.4 * size + 0.9
    return bool(np.any(near & (PATH[:, 2] < top + 1.2)))


def open_land(x, y, size):
    """Wiese vor dem Hang, der Hang selbst und die Kuppe bis hinter die Kapelle bleiben frei."""
    reach = 3.4 * size
    if -52 < y < -2 and abs(x - float(path_x(y))) < 6.5 + 6 * float(smooth(-52, -16, y)) + reach:
        return True
    if -4 <= y < CHAPEL_Y + 6 and abs(x) < 10.5 + reach:
        return True
    # Schneise hinter der Kapelle: von der Kamera aus bleibt der Blick auf Stern und Berge frei
    angle = math.degrees(math.atan2(x, y - END.y))
    return y > -4 and math.hypot(x, y - END.y) < 125 and -17 - 40 * reach / (y - END.y) < angle < 9 + 40 * reach / (y - END.y)


spots, cells = [], {}
for _ in range(60000):
    x, y = rng.uniform(-210, 210), rng.uniform(-260, 330)
    size = rng.uniform(0.75, 1.55) * (1.0 if rng.random() > 0.2 else 0.5)
    if open_land(x, y, size) or blocks_camera(x, y, size):
        continue
    gap = 2.7 if math.hypot(x, y) < 70 else 3.7 if y < 90 else 5.5
    if abs(x) > 120 and rng.random() < 0.5:
        continue
    c = (int(x // 6), int(y // 6))
    if any(math.hypot(x - a, y - b) < gap for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b in cells.get((c[0] + i, c[1] + j), [])):
        continue
    cells.setdefault(c, []).append((x, y))
    spots.append((x, y, size))
for x, y, size in spots:
    close = abs(x - path_x(y)) < 15 and -85 < y < 40
    place(random.choice(near_firs if close else far_firs), (x, y, float(ground(x, y)) - 0.25),
          (rng.normal(0, 0.025), rng.normal(0, 0.025), rng.uniform(0, 6.28)), (size * 0.92, size * 0.92, size * rng.uniform(0.95, 1.25)))
print("Tannen:", len(spots))

# Tannen, die die Kapelle rahmen, und Jungwuchs am Rand des Hangs
for x, y, size in ((-9.4, CHAPEL_Y + 0.2, 0.95), (6.0 + 1.4 * CHAPEL_X, CHAPEL_Y + 2.5, 1.25), (-10.2, CHAPEL_Y - 4, 0.8), (9.4, CHAPEL_Y - 3, 0.7),
                   (4.6, CHAPEL_Y + 6.5, 0.55), (-5.0, CHAPEL_Y + 7.5, 0.45), (8.4, CHAPEL_Y + 9, 0.9)):
    place(random.choice(near_firs), (x, y, float(ground(x, y)) - 0.2), (0, 0, rng.uniform(0, 6.28)), size)
for _ in range(60):
    x, y = rng.uniform(-13, 13), rng.uniform(-5, CHAPEL_Y - 2)
    if abs(x) < 4.4 + 0.1 * (y + 5) or abs(x) > 11:
        continue
    place(random.choice(near_firs), (x, y, float(ground(x, y)) - 0.05), (0, 0, rng.uniform(0, 6.28)), rng.uniform(0.07, 0.26))

# ---------------------------------------------------------------- Fuchs und Hase, Laternen, Spuren
PAIR = (0.0, SEAT[1])
pair = fox_and_hare(PAIR[0], PAIR[1], float(ground(*PAIR)) - 0.03)
for x, y, s_ in ((-1.95, -2.3, 0.9), (1.2, -2.3, 0.9)):
    stand(x, y, float(ground(x, y)) - 0.03, s_)

STEP = plain("Spur", (0.42, 0.52, 0.72), 0.95)
steps = Mesh()


def trail(points, size, stride=0.33):
    """Fußspuren entlang eines Wegs, abwechselnd links und rechts."""
    pts = np.asarray(points, float)
    lengths = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
    for i, s in enumerate(np.arange(0, lengths[-1], stride)):
        x, y = np.interp(s, lengths, pts[:, 0]), np.interp(s, lengths, pts[:, 1])
        k = min(np.searchsorted(lengths, s, "right"), len(pts) - 1)
        d = pts[k] - pts[k - 1]
        d /= np.hypot(*d)
        x, y = x - d[1] * (0.09 if i % 2 else -0.09) + rng.uniform(-0.02, 0.02), y + d[0] * (0.09 if i % 2 else -0.09) + rng.uniform(-0.03, 0.03)
        if imprint(x, y)[1] > 0:
            continue
        turn = math.atan2(d[1], d[0]) - math.pi / 2
        print_ = Mesh()
        ball(print_, (0, 0, 0), (size, size * 1.5, 0.012), 0, 10)
        rot = np.array([[math.cos(turn), -math.sin(turn), 0], [math.sin(turn), math.cos(turn), 0], [0, 0, 1]])
        lean = np.array([0, 0, 1.0]) * (float(ground(x, y + 0.05)) - float(ground(x, y - 0.05))) / 0.1
        v = print_.v[0] @ rot.T
        steps.add(v + v[:, 1:2] * lean + np.array([x, y, float(ground(x, y)) + 0.004]), print_.f)


far_track = [(float(path_x(y)), y) for y in np.arange(-74, -6.9, 1.0)]
trail([(x - 0.28, y) for x, y in far_track] + [(-0.5, -4.6), (-0.46, -2.42)], 0.06)
trail([(x + 0.28, y) for x, y in far_track] + [(0.3, -4.6), (0.22, -2.4)], 0.045)
place(steps.build("Spuren", [STEP], (0,)))


# ---------------------------------------------------------------- Glitzern
def calc(n, l, op, a, b=None, c=None):
    """Rechenknoten: Zahlen werden eingetragen, Ausgänge verbunden."""
    node = n.new("ShaderNodeMath")
    node.operation = op
    for socket, value in zip(node.inputs, (a, b, c)):
        if value is None:
            continue
        if isinstance(value, (int, float)):
            socket.default_value = value
        else:
            l.new(value, socket)
    return node.outputs[0]


def sparkle_material(name, strength, base=None, fade=None):
    """Leuchtpunkte, die nacheinander angehen (Attribut "an", Knoten "Zeit") und danach im Takt der Schleife funkeln.

    Mit fade (Höhe über dem Hang, ab der sie verlöschen) schweben sie frei und sind sonst unsichtbar.
    """
    mat, n, l, bsdf = material(name)

    math_node = lambda *a: calc(n, l, *a)

    def attribute(name_, output="Fac"):
        node = n.new("ShaderNodeAttribute")
        node.attribute_name = name_
        return node.outputs[output]

    time, phase = n.new("ShaderNodeValue"), n.new("ShaderNodeValue")
    time.name, phase.name = "Zeit", "Phase"
    rise = n.new("ShaderNodeMapRange")
    rise.interpolation_type = "SMOOTHSTEP"
    rise.inputs["From Max"].default_value = 0.1
    l.new(math_node("SUBTRACT", time.outputs[0], attribute("an")), rise.inputs[0])
    wave = math_node("SINE", math_node("MULTIPLY_ADD", attribute("takt"), phase.outputs[0], attribute("versatz")))
    twinkle = math_node("MULTIPLY_ADD", math_node("POWER", math_node("MAXIMUM", wave, 0.0), 3.0), 0.92, 0.08)
    shine = math_node("MULTIPLY", rise.outputs[0], twinkle)
    l.new(attribute("Farbe", "Color"), bsdf.inputs["Emission Color"])
    bsdf.inputs["Base Color"].default_value = (*(base or (0, 0, 0)), 1)
    bsdf.inputs["Roughness"].default_value = 0.9
    if fade:
        geo, dot = n.new("ShaderNodeNewGeometry"), n.new("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        dot.inputs[1].default_value = (0, -SLOPE, 1)
        l.new(geo.outputs["Position"], dot.inputs[0])
        height = math_node("SUBTRACT", dot.outputs["Value"], float(ground(2.6, -1)) + SLOPE)
        ends = []
        for lo, hi in ((0.02, 0.45), (fade, fade * 0.55)):
            node = n.new("ShaderNodeMapRange")
            node.interpolation_type = "SMOOTHSTEP"
            node.inputs["From Min"].default_value, node.inputs["From Max"].default_value = lo, hi
            l.new(height, node.inputs[0])
            ends.append(node.outputs[0])
        shine = math_node("MULTIPLY", shine, math_node("MULTIPLY", *ends))
        l.new(math_node("MINIMUM", math_node("MULTIPLY", shine, 6.0), 1.0), bsdf.inputs["Alpha"])
    l.new(math_node("MULTIPLY", shine, strength), bsdf.inputs["Emission Strength"])
    return mat


def sparkles(name, mat, points, radius, on, colors, copies=1):
    """Baut aus Punkten kleine Leuchtkugeln mit eigenem Einschaltzeitpunkt, Takt und Versatz. copies: so oft wiederholt sich die erste Lage."""
    one = Mesh()
    ball(one, (0, 0, 0), 1.0, 0, 4)
    v, f, pts = one.v[0], np.array(one.f), np.asarray(points, float)
    out = Mesh()
    out.add((v[None] * np.asarray(radius)[:, None, None] + pts[:, None]).reshape(-1, 3), (f[None] + (np.arange(len(pts)) * len(v))[:, None, None]).reshape(-1, 4))
    me = out.build(name, [mat], (0,))
    each = lambda values: np.repeat(np.asarray(values, float), len(v), 0)
    me.attributes.new("an", "FLOAT", "POINT").data.foreach_set("value", each(on))
    me.attributes.new("takt", "FLOAT", "POINT").data.foreach_set("value", each(np.tile(rng.integers(1, 5, len(pts) // copies), copies)))
    me.attributes.new("versatz", "FLOAT", "POINT").data.foreach_set("value", each(np.tile(rng.uniform(0, 2 * math.pi, len(pts) // copies), copies)))
    me.color_attributes.new("Farbe", "FLOAT_COLOR", "POINT").data.foreach_set("color", each(np.concatenate([colors, np.ones((len(pts), 1))], 1)).ravel())
    return place(me)


def tint(count):
    """Meist kühles Weiß, dazwischen etwas Gold."""
    return np.where((rng.random(count) < 0.3)[:, None], (1.0, 0.78, 0.42), (0.78, 0.9, 1.0))


GLITTER = sparkle_material("Glitzern", 16, base=(0.8, 0.87, 0.97))
SPARKS = sparkle_material("Funken", 30, fade=2.1)

x, y = rng.uniform(-2.95, 2.4, 60000), rng.uniform(-2.5, 0.3, 60000)
depth, inside = imprint(x, y)
edge = (inside > 0.02) & (inside < 0.75)  # Wand des Abdrucks
keep = (edge & (rng.random(60000) < 0.42)) | ((inside >= 0.75) & (rng.random(60000) < 0.2)) | ((depth < -0.006) & (rng.random(60000) < 0.25))
x, y = x[keep][:1500], y[keep][:1500]
sparkles("Glitzern", GLITTER, np.stack([x, y, floor(x, y) + 0.004], -1), rng.uniform(0.004, 0.009, len(x)),
         0.25 + 0.6 * rng.random(len(x)) ** 1.5, tint(len(x)))

# Funken, die aus den Engeln aufsteigen. Sie wiederholen sich im Abstand, den sie je Schleife steigen,
# jede Lage ist eine genaue Kopie der ersten. So geht die Schleife nahtlos auf.
spark_columns = []
for rise, count in ((1.1, 34), (0.7, 26)):
    x, y = rng.uniform(-2.95, 2.4, 4000), rng.uniform(-2.5, 0.3, 4000)
    keep = imprint(x, y)[1] > 0.5
    x, y = x[keep][:count], y[keep][:count]
    one = np.stack([x + rng.normal(0, 0.12, len(x)), y + rng.normal(0, 0.1, len(x)), ground(x, y) + rng.uniform(0, rise, len(x))], -1)
    layers = np.arange(-2, 5)
    points = (one[None] + layers[:, None, None] * np.array([0, 0, rise])).reshape(-1, 3)
    again = lambda values: np.tile(values, (len(layers),) + (1,) * (np.ndim(values) - 1))
    ob = sparkles("Funken", SPARKS, points, again(rng.uniform(0.008, 0.015, len(x))), again(0.45 + 0.4 * rng.random(len(x))), again(tint(len(x))), len(layers))
    spark_columns.append((ob, rise))

# ---------------------------------------------------------------- Sterne
def balls(out, centers, radius, mat=0, seg=6):
    one = Mesh()
    ball(one, (0, 0, 0), radius, 0, seg)
    v, f, c = one.v[0], np.array(one.f), np.asarray(centers, float).reshape(-1, 3)
    out.add((v[None] + c[:, None]).reshape(-1, 3), (f[None] + (np.arange(len(c)) * len(v))[:, None, None]).reshape(-1, 4), mat)


stars = Mesh()
turn, lift = rng.uniform(0, 2 * math.pi, 1100), np.arcsin(rng.uniform(0.1, 0.97, 1100))
dome = np.stack([np.cos(turn) * np.cos(lift), np.sin(turn) * np.cos(lift), np.sin(lift)], -1) * 1000
for size in (0.45, 0.7, 1.05):
    balls(stars, dome[rng.random(1100) < (0.45 if size < 1 else 0.1)], size, 0, 4)
place(stars.build("Sterne", [plain("Stern", (0.9, 0.93, 1.0), 1, 0, 7)]))

# Der Weihnachtsstern steht links über der Kapelle. Von ihm fällt später ein Lichtstrahl auf die Engel.
STAR_TURN, STAR_LIFT = math.radians(-9.5 if tall else -15.5), math.radians(18)
STAR_DIR = Vector((math.sin(STAR_TURN) * math.cos(STAR_LIFT), math.cos(STAR_TURN) * math.cos(STAR_LIFT), math.sin(STAR_LIFT)))
STAR = plain("Weihnachtsstern", (1.0, 0.93, 0.78), 1, 0, 1)
STAR_GLOW = STAR.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
rays = Mesh()
for k in range(8):
    a = k * math.pi / 4
    length = (17, 6.5, 11, 6.5)[k % 4]
    tube(rays, [(0, 0, 0), (math.sin(a) * length * 0.25, 0, math.cos(a) * length * 0.25), (math.sin(a) * length, 0, math.cos(a) * length)], [0.9, 0.3, 0.02], 6)
ball(rays, (0, 0, 0), 1.5, 0, 12)
ANGELS_AT = Vector((0.0, -0.9, float(ground(2.6, -0.9))))
star_ob = place(rays.build("Weihnachtsstern", [STAR], (0,)), tuple(ANGELS_AT + STAR_DIR * 900), (-STAR_LIFT, 0, -STAR_TURN))


def spot(name, loc, target, energy, color, size, blend, shadow=True):
    data = bpy.data.lights.new(name, "SPOT")
    data.energy, data.color, data.spot_size, data.spot_blend, data.use_shadow = energy, color, size, blend, shadow
    ob = bpy.data.objects.new(name, data)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(ob)
    return ob


# Der Strahl ist leuchtender Dunst entlang der Linie vom Stern zu den Engeln: oben schmal, unten breit, weich im Rand.
# Seine Helligkeit je Meter nimmt zum Stern hin ab, weil der Blick dort immer länger durch ihn läuft.
SHAFT = bpy.data.materials.new("Sternenstrahl")
SHAFT.use_nodes = True
sn, sl = SHAFT.node_tree.nodes, SHAFT.node_tree.links
sn.clear()
sout, svol, sgeo = sn.new("ShaderNodeOutputMaterial"), sn.new("ShaderNodeVolumePrincipled"), sn.new("ShaderNodeNewGeometry")
sl.new(svol.outputs[0], sout.inputs["Volume"])
svol.inputs["Density"].default_value = 0
svol.inputs["Emission Color"].default_value = (0.74, 0.87, 1.0, 1)
rel = sn.new("ShaderNodeVectorMath")
rel.operation = "SUBTRACT"
rel.inputs[1].default_value = tuple(ANGELS_AT)
sl.new(sgeo.outputs["Position"], rel.inputs[0])
along, whole = sn.new("ShaderNodeVectorMath"), sn.new("ShaderNodeVectorMath")
along.operation, whole.operation = "DOT_PRODUCT", "DOT_PRODUCT"
along.inputs[1].default_value = tuple(STAR_DIR)
sl.new(rel.outputs[0], along.inputs[0])
sl.new(rel.outputs[0], whole.inputs[0])
sl.new(rel.outputs[0], whole.inputs[1])
t = along.outputs["Value"]
aside = calc(sn, sl, "SUBTRACT", whole.outputs["Value"], calc(sn, sl, "MULTIPLY", t, t))  # Quadrat des Abstands von der Achse
ends = []
for lo, hi in ((-1.5, 1.5), (120, 70), (45, 4)):
    node = sn.new("ShaderNodeMapRange")
    node.interpolation_type = "SMOOTHSTEP"
    node.inputs["From Min"].default_value, node.inputs["From Max"].default_value = lo, hi
    sl.new(t, node.inputs[0])
    ends.append(node.outputs[0])
width = calc(sn, sl, "MULTIPLY_ADD", t, -0.002, 0.8)
soft = calc(sn, sl, "EXPONENT", calc(sn, sl, "MULTIPLY", calc(sn, sl, "DIVIDE", aside, calc(sn, sl, "MULTIPLY", width, width)), -1.0))
thin = calc(sn, sl, "POWER", calc(sn, sl, "DIVIDE", 7.0, calc(sn, sl, "ADD", calc(sn, sl, "MAXIMUM", t, 0.0), 7.0)), 0.85)
SHAFT_GLOW = sn.new("ShaderNodeValue")
# Zum Hang hin etwas kräftiger. Viel mehr verträgt der Strahl nicht, sonst liegt er als Schleier vor der Kapelle.
near = calc(sn, sl, "MULTIPLY_ADD", ends[2], 0.7, 1.0)
shape = calc(sn, sl, "MULTIPLY", calc(sn, sl, "MULTIPLY", soft, thin), calc(sn, sl, "MULTIPLY", calc(sn, sl, "MULTIPLY", ends[0], ends[1]), near))
sl.new(calc(sn, sl, "MULTIPLY", shape, SHAFT_GLOW.outputs[0]), svol.inputs["Emission Strength"])
shaft = Mesh()
ring = np.array([(3.2 * math.cos(a), 3.2 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 12, endpoint=False)])
side_, up_ = STAR_DIR.cross(Vector((0, 0, 1))).normalized(), None
up_ = side_.cross(STAR_DIR)
caps = [[tuple(ANGELS_AT + STAR_DIR * d + side_ * a + up_ * b) for a, b in ring] for d in (-4, 124)]
shaft.add(caps[0] + caps[1], [[i, (i + 1) % 12, 12 + (i + 1) % 12, 12 + i] for i in range(12)])
shaft.add(caps[0] + caps[1], [[0, i, i + 1] for i in range(1, 11)] + [[12, 12 + i + 1, 12 + i] for i in range(1, 11)])
shaft_ob = place(shaft.build("Sternenstrahl", [SHAFT]))
shaft_ob.display_type = "WIRE"

# Den Hang erreicht das Sternenlicht von der Seite, denn er ist vom Stern abgewandt, und flaches Licht lässt die Abdrücke plastisch wirken.
BEAM, STARLIGHT = 0.1, 1300
starlight = spot("Sternenlicht", tuple(ANGELS_AT + Vector((-9.5, 1.5, 7.5))), tuple(ANGELS_AT), 0, (0.72, 0.86, 1.0), math.radians(34), 1.0)
starlight.data.shadow_soft_size = 0.6

# ---------------------------------------------------------------- Licht und Nebel
world = bpy.data.worlds.new("Nacht")
scene.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
tc, sp = wn.new("ShaderNodeTexCoord"), wn.new("ShaderNodeSeparateXYZ")
wl.new(tc.outputs["Generated"], sp.inputs[0])
sky = wn.new("ShaderNodeValToRGB")
sky.color_ramp.elements[0].position, sky.color_ramp.elements[0].color = 0.0, (0.05, 0.11, 0.2, 1)
sky.color_ramp.elements[1].position, sky.color_ramp.elements[1].color = 1.0, (0.004, 0.008, 0.035, 1)
for pos, col in ((0.1, (0.03, 0.065, 0.16, 1)), (0.3, (0.012, 0.026, 0.085, 1))):
    sky.color_ramp.elements.new(pos).color = col
wl.new(sp.outputs["Z"], sky.inputs[0])
wl.new(sky.outputs[0], wn["Background"].inputs[0])
wn["Background"].inputs[1].default_value = 0.55

# Mondlicht von links hinten, es streift flach über den Hang
moon_data = bpy.data.lights.new("Mond", "SUN")
moon_data.color, moon_data.angle, moon_data.energy = (0.5, 0.66, 1.0), 0.06, 0.75
moon = bpy.data.objects.new("Mond", moon_data)
moon.rotation_euler = Vector((0.7, -0.35, -0.62)).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(moon)
lamp((CHAPEL[0] - 1.0, CHAPEL_Y + 12, CHAPEL[2] + 5), 900, (0.35, 0.7, 0.9), 1.5)

fog = Mesh()
corners = np.array([(x, y, z) for x in (-330, 330) for y in (-330, 520) for z in (-6, 62)], float)
fog.add(corners, CUBE)
FOG = bpy.data.materials.new("Nebel")
FOG.use_nodes = True
fn, fl = FOG.node_tree.nodes, FOG.node_tree.links
fn.clear()
fout, vol, geo = fn.new("ShaderNodeOutputMaterial"), fn.new("ShaderNodeVolumePrincipled"), fn.new("ShaderNodeNewGeometry")
fl.new(vol.outputs[0], fout.inputs["Volume"])
vol.inputs["Color"].default_value = (0.72, 0.8, 0.95, 1)
vol.inputs["Anisotropy"].default_value = 0.55
sepf = fn.new("ShaderNodeSeparateXYZ")
fl.new(geo.outputs["Position"], sepf.inputs[0])
hgt = fn.new("ShaderNodeMapRange")
hgt.interpolation_type = "SMOOTHERSTEP"
hgt.inputs["From Min"].default_value, hgt.inputs["From Max"].default_value = 36, 0
hgt.inputs["To Min"].default_value, hgt.inputs["To Max"].default_value = 0.0004, 0.007
fl.new(sepf.outputs["Z"], hgt.inputs[0])
clouds = fn.new("ShaderNodeTexNoise")
clouds.inputs["Scale"].default_value, clouds.inputs["Detail"].default_value = 0.035, 3
fl.new(geo.outputs["Position"], clouds.inputs["Vector"])
cr = fn.new("ShaderNodeMapRange")
cr.inputs["From Min"].default_value, cr.inputs["From Max"].default_value = 0.38, 0.7
cr.inputs["To Min"].default_value, cr.inputs["To Max"].default_value = 0.3, 2.2
fl.new(clouds.outputs["Fac"], cr.inputs[0])
dens = fn.new("ShaderNodeMath")
dens.operation = "MULTIPLY"
fl.new(hgt.outputs[0], dens.inputs[0])
fl.new(cr.outputs[0], dens.inputs[1])
# Dichter Dunst hinter der Kapelle trennt sie vom Wald
off = fn.new("ShaderNodeVectorMath")
off.operation = "MULTIPLY_ADD"
off.inputs[1].default_value, off.inputs[2].default_value = (1 / 22, 1 / 12, 1 / 11), (-CHAPEL[0] / 22, -(CHAPEL_Y + 14) / 12, -(CHAPEL[2] + 3) / 11)
fl.new(geo.outputs["Position"], off.inputs[0])
ln = fn.new("ShaderNodeVectorMath")
ln.operation = "LENGTH"
fl.new(off.outputs[0], ln.inputs[0])
puff = fn.new("ShaderNodeMapRange")
puff.interpolation_type = "SMOOTHSTEP"
puff.inputs["From Min"].default_value, puff.inputs["From Max"].default_value = 1, 0.3
puff.inputs["To Max"].default_value = 0.006
fl.new(ln.outputs["Value"], puff.inputs[0])
total = fn.new("ShaderNodeMath")
fl.new(dens.outputs[0], total.inputs[0])
fl.new(puff.outputs[0], total.inputs[1])
fl.new(total.outputs[0], vol.inputs["Density"])
fog_ob = place(fog.build("Nebel", [FOG]))
fog_ob.display_type = "WIRE"

# Schneeflocken im Flugraum
flake = Mesh()
ball(flake, (0, 0, 0), 1, 0, 5)
FLAKE = plain("Flocke", (0.85, 0.9, 1), 1, 0, 0.5)
flakes = Mesh()
for _ in range(5200):
    y = rng.uniform(-150, 4)
    x = float(path_x(y)) + rng.normal(0, 7)
    z = rng.uniform(0.3, 14 + 40 * float(smooth(-30, -140, y)))
    if y > -16 and abs(x) < 2.6:
        continue
    flakes.add(flake.v[0] * rng.uniform(0.007, 0.02) + np.array([x, y, z]), flake.f)
flake_ob = place(flakes.build("Flocken", [FLAKE]))

# ---------------------------------------------------------------- Kamera
cam, cam_data = camera()

prev = None
for f in range(FILM + LOOP + 1):
    t = min(f / FLIGHT, 1)
    pos = Vector(spline(KEYS, t))
    ahead = Vector(spline(KEYS, min(t + 0.1, 1))) + Vector((0, 9, 0))
    ahead.z -= 0.8 * (1 - t)
    w = float(smooth(0.6, 0.95, t))
    look = ahead.lerp(AIM_END, w)
    quat = (look - pos).to_track_quat("-Z", "Y")
    e = quat.to_euler("XYZ", prev) if prev else quat.to_euler()
    prev = e
    cam.location, cam.rotation_euler = pos, e
    cam_data.lens = LENS - 3 * (1 - float(smooth(0.3, 1, t)))
    key(cam, "location", f), key(cam, "rotation_euler", f), key(cam_data, "lens", f)

    phase = 2 * math.pi * (f - FILM) / LOOP
    lit = (f - 222) / 88  # 0 bis 1, während das Sternenlicht auf die Engel fällt
    animate_lanterns(f, phase)
    animate_pair(pair, f, lit, phase)

    # Der Stern flammt auf, sein Strahl erreicht den Hang, die Engel beginnen zu schimmern
    flare = float(smooth(0.0, 0.5, lit))
    STAR_GLOW.default_value = (9 + 30 * flare) * (1 + 0.07 * math.sin(phase * 2))
    star_ob.scale = (1 + 0.45 * flare + 0.03 * math.sin(phase * 2),) * 3
    SHAFT_GLOW.outputs[0].default_value = BEAM * float(smooth(0.1, 0.7, lit)) * (1 + 0.08 * math.sin(phase + 1))
    starlight.data.energy = STARLIGHT * float(smooth(0.2, 0.8, lit)) * (1 + 0.04 * math.sin(phase + 1))
    GLOW.outputs[0].default_value = 0.07 * float(smooth(0.3, 0.95, lit)) * (1 + 0.12 * math.sin(phase * 2 + 2))
    key(STAR_GLOW, "default_value", f), key(star_ob, "scale", f), key(SHAFT_GLOW.outputs[0], "default_value", f), key(starlight.data, "energy", f)
    key(GLOW.outputs[0], "default_value", f)
    for mat in (GLITTER, SPARKS):
        n = mat.node_tree.nodes
        n["Zeit"].outputs[0].default_value, n["Phase"].outputs[0].default_value = min(max(lit, -0.1), 1.2) if f < FILM else 1.2, phase
        key(n["Zeit"].outputs[0], "default_value", f), key(n["Phase"].outputs[0], "default_value", f)
    for i, (ob, rise) in enumerate(spark_columns):
        ob.location = (0.05 * math.sin(phase + i * 2), 0.04 * math.cos(phase + i * 2), rise * (f - FILM) / LOOP)
        key(ob, "location", f)

    GLASS_GLOW.default_value = 3.6 * (1 + 0.05 * math.sin(phase * 2) + 0.03 * math.sin(phase * 5 + 1))
    key(GLASS_GLOW, "default_value", f)
    for i, (light, energy) in enumerate(chapel_lights):
        light.data.energy = energy * (1 + 0.06 * math.sin(phase * 2 + i) + 0.03 * math.sin(phase * 5 + 1))
        key(light.data, "energy", f)

    flake_ob.location.z = -0.02 * f
    flake_ob.hide_render = f > FLIGHT - 20
    key(flake_ob, "location", f), key(flake_ob, "hide_render", f)

render(fog_end=520)

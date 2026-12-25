"""Baut und rendert den Kartenfilm "Neujahrsweg": Nachts gleitet die Kamera über einen verschneiten Waldweg, den
Fahrspuren nach, an Laternen und hohen Tannen vorbei. Am Wegrand steht ein Schneemann mit Zylinder. Über dem Ende
des Wegs steigen Raketen auf, und zum großen rosa-weißen Feuerwerk lüftet er zum Gruß den Hut.

Aufruf und Bausteine siehe bausteine.py.
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bausteine import *  # noqa: E402,F403  bringt auch bpy, math, np und Vector mit
from feuerwerk import Feuerwerk  # noqa: E402

rng = np.random.default_rng(31)
random.seed(31)
tall = opt.format == "tall"
DRAFT = bool(os.environ.get("NEUJAHRSWEG_ENTWURF"))  # weniger Wald, für schnelle Standbilder
CUBE = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]

# ---------------------------------------------------------------- Zeitplan (die Musik in tools/card-music richtet sich danach)
FLIGHT = 215  # Bilder, bis die Kamera steht
TIP = 274  # 9,13 s: Der Schneemann hebt den Zylinder, bei 9,6 s ist er oben


def toward(azimuth, elevation, distance=1.0):
    """Richtung aus Grad: 0 schaut nach +y den Weg entlang, positive Winkel drehen nach rechts."""
    az, el = math.radians(azimuth), math.radians(elevation)
    return Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el))) * distance


# ---------------------------------------------------------------- Weg und Gelände
GAUGE = 0.95  # halbe Spurweite der Fahrspuren
BANK = 3.05  # Abstand der Schneewälle von der Wegmitte


def road_x(y):
    """Mitte des Wegs: Er schlängelt sich durch den Wald, läuft ab dem Schneemann gerade auf das Feuerwerk zu
    und biegt weit hinten nach links, die Laternen an seiner Außenseite führen den Blick dorthin."""
    y = np.asarray(y, float)
    return 6.0 * np.sin((y + 8) * 0.045) * smooth(-8, -30, y) - 46 * smooth(75, 300, y)


def ground(x, y):
    """Höhe des Schnees: Waldboden in sanften Wellen, darin der Weg mit Schneewällen und zwei Fahrspuren."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    u = x - road_x(y)
    au = np.abs(u)
    rise = 1.2 * smooth(25, 200, y) + 20 * smooth(300, 520, y) * (0.8 + 0.25 * np.sin(x * 0.012 + 1))
    waves = (0.9 * np.sin(x * 0.11 + 1) * np.sin(y * 0.09) + 0.35 * np.sin(x * 0.31) * np.cos(y * 0.27)) * smooth(3.4, 11, au)
    small = (0.05 * np.sin(x * 1.7 + 0.4 * y) * np.sin(y * 1.3 + 1) + 0.022 * np.sin(x * 4.1) * np.sin(y * 3.7)) * (0.2 + 0.8 * smooth(2.0, 3.4, au))
    bed = -0.2 * (1 - smooth(2.0, 3.0, au))
    bank = 0.3 * np.exp(-((au - BANK) / 0.7) ** 2) * (0.9 + 0.12 * np.sin(y * 0.53 + np.sign(u) * 1.3) + 0.06 * np.sin(y * 1.7 + u))
    off = np.abs(u - 0.07 * np.sin(y * 0.31) - 0.03 * np.sin(y * 0.87 + 1))  # die Spuren pendeln leicht
    rut = -0.095 * (1 - smooth(0.12, 0.25, np.abs(off - GAUGE))) + 0.026 * np.exp(-((off - GAUGE - 0.33) / 0.1) ** 2) + 0.026 * np.exp(-((off - GAUGE + 0.33) / 0.1) ** 2)
    # eine ältere, halb zugeschneite Spur kreuzt die frische immer wieder
    old = np.abs(np.abs(u - 0.2 - 0.42 * np.sin(y * 0.052 + 2)) - GAUGE)
    rut = np.minimum(rut, -0.04 * (1 - smooth(0.1, 0.26, old)))
    crown = 0.035 * np.exp(-(u / 0.55) ** 2)
    return rise + waves + small + bed + bank + rut + crown


# ---------------------------------------------------------------- Kamera
# Der Schneemann steht bei y = 0 am linken Wegrand. Im Querformat liegt der Fluchtpunkt des Wegs links der Mitte,
# rechts bleibt Platz für den Gruß. Im Hochformat steht die Kamera mittig und schaut höher, auf schmalen Handys
# sind nur die mittleren zwei Drittel der Breite zu sehen.
SNOWMAN = (-2.5, 0.0)
END = Vector((-1.3, -10.8, 1.5)) if tall else Vector((-0.5, -9.5, 1.5))
END.z += float(ground(END.x, END.y))
VIEW_AZ, VIEW_EL = (-0.8, 10.0) if tall else (11.3, 5.5)
LENS = 26 if tall else 30
AIM_END = END + toward(VIEW_AZ, VIEW_EL, 30)
if os.environ.get("NEUJAHRSWEG_BLICK"):  # zum Prüfen von Einzelheiten: "x,y,z,zielx,ziely,zielz,brennweite" ersetzt die Schlusskamera
    _v = [float(x) for x in os.environ["NEUJAHRSWEG_BLICK"].split(",")]
    END, AIM_END, LENS = Vector(_v[:3]), Vector(_v[3:6]), _v[6]


def above(y, side, height):
    x = float(road_x(y)) + side
    return (x, y, float(ground(x, y)) + height)


KEYS = [(0.0, above(-82, 0.4, 6.2)), (0.3, above(-58, -0.5, 3.4)), (0.58, above(-36, 0.5, 2.1)), (0.84, above(-18.5, -0.2, 1.7)), (1.0, tuple(END))]
PATH = np.array([spline(KEYS, t) for t in np.linspace(0, 1, 300)])

# ---------------------------------------------------------------- Boden
inner = np.arange(-4.5, 4.5001, 0.06)
outer = 4.5 + np.cumsum(0.1 * 1.09 ** np.arange(80))
outer = outer[outer < 345]
gu = np.concatenate([-outer[::-1], inner, outer])
gy = np.concatenate([np.linspace(-125, -96, 16), np.arange(-95, 26, 0.12), np.arange(26, 80, 0.3), np.arange(80, 200, 1.0), np.linspace(200, 560, 64)])
GU, GY = np.meshgrid(gu, gy)
GX = GU + road_x(GY)
terrain = Mesh()
idx = np.arange(GX.size).reshape(GX.shape)
terrain.add(np.stack([GX, GY, ground(GX, GY)], -1), np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4))
place(terrain.build("Boden", [SNOW], (0,)))

# ---------------------------------------------------------------- Schneemann
COAL = plain("Kohle", (0.012, 0.012, 0.014), 0.55)
CARROT = plain("Möhre", (0.85, 0.24, 0.02), 0.6)
HAT = plain("Zylinder", (0.012, 0.012, 0.016), 0.5, sheen=0.5)
BAND = plain("Hutband", (0.5, 0.02, 0.04), 0.5, sheen=0.4)
CLOVER = plain("Kleeblatt", (0.03, 0.3, 0.06), 0.6)
BODY = snowy("Schneemann", (0.8, 0.86, 0.96), (0.9, 0.93, 0.99), 5, 6, 9, bump=0.5)


def snowball(out, center, radius, seed, lumps=0.03, seg=44):
    """Von Hand gerollte Schneekugel: leicht verbeult."""
    part = Mesh()
    ball(part, (0, 0, 0), 1, 0, seg)
    v = part.v[0]
    bumps = np.array([noise.noise(Vector(p * 2.2 + seed)) + 0.5 * noise.noise(Vector(p * 5.5 + seed * 2)) for p in v])
    out.add(v * (1 + lumps * bumps)[:, None] * np.asarray(radius) + np.asarray(center), part.f, 0)


def twig(out, points, start=0.024, end=0.012, forks=()):
    """Ast mit Astgabeln. forks: (Stelle 0 bis 1, Richtung, Länge)."""
    pts = np.asarray(points, float)
    tube(out, pts, np.linspace(start, end, len(pts)), 6, 0, steps=4)
    length = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    for at, way, size in forks:
        p = np.array([np.interp(at * length[-1], length, pts[:, k]) for k in range(3)])
        way = np.asarray(way, float)
        tube(out, [p, p + way * size * 0.55 + (0, 0, 0.01), p + way * size], [end * 1.1, end * 0.85, end * 0.4], 5, 0)


def snowman(x, y, turn):
    """Schneemann mit Zylinder, Blick nach -y. Liefert die beweglichen Teile für animate_snowman."""
    root = place(None, (x, y, float(ground(x, y)) - 0.06), (0, 0, turn))
    body = Mesh()
    snowball(body, (0, 0, 0.5), (0.62, 0.62, 0.56), 1.0)
    snowball(body, (0, 0, 1.22), (0.44, 0.44, 0.42), 4.0)
    snowball(body, (0, 0.01, 1.79), (0.3, 0.3, 0.29), 7.0, 0.02)
    ball(body, (0, 0, 0.06), (0.8, 0.8, 0.09), 0, 20)  # angehäufter Schnee am Fuß
    place(body.build("Schneemann", [BODY], (0,)), parent=root)

    face = Mesh()
    head = np.array((0, 0.01, 1.79))

    def on_head(az, el, r=0.3):
        a, e = math.radians(az), math.radians(el)
        return head + r * np.array((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))

    for sx in (-1, 1):
        ball(face, on_head(sx * 21, 17, 0.285), (0.036, 0.03, 0.04), 0, 10)
    for k in range(6):  # Lächeln aus Kohlestücken
        a = (k - 2.5) * 11
        ball(face, on_head(a, -24 + 0.022 * a * a, 0.29), 0.019 + 0.004 * (k % 2), 0, 8)
    for z, r in ((1.02, 0.435), (1.2, 0.445), (1.37, 0.42)):  # Knöpfe
        ball(face, (0, -r, z), (0.04, 0.03, 0.04), 0, 10)
    tube(face, [on_head(0, -2, 0.27), on_head(0, -3, 0.45), on_head(0, -5, 0.62)], [0.05, 0.034, 0.004], 10, 1)
    place(face.build("Gesicht", [COAL, CARROT], (0, 1)), parent=root)

    wool = Mesh()
    ring = [(0.27 * math.cos(t), 0.27 * math.sin(t) * 0.97, 1.555 + 0.02 * math.sin(2 * t + 1)) for t in np.linspace(0, 2 * math.pi, 33)]
    tube(wool, ring, [0.075] * 33, 12, 0, ridges=0.12, seed=2)
    tube(wool, [(-0.12, -0.25, 1.55), (-0.17, -0.37, 1.42), (-0.2, -0.44, 1.2), (-0.21, -0.45, 1.0)], [0.06, 0.068, 0.072, 0.075], 12, 0, ridges=0.12, steps=5)
    tube(wool, [(-0.05, -0.27, 1.55), (-0.02, -0.4, 1.4), (0.02, -0.46, 1.24)], [0.058, 0.066, 0.072], 12, 0, ridges=0.12, steps=5, seed=4)
    place(wool.build("Schal", [SCARF], (0,)), parent=root)

    # Zylinder mit Schneehaube und einem Kleeblatt am Hutband. Ursprung in der Mitte der Krempe.
    hat = Mesh()
    ball(hat, (0, 0, 0.012), (0.3, 0.3, 0.02), 0, 28)
    tube(hat, [(0, 0, 0.0), (0, 0, 0.16), (0, 0, 0.33)], [0.19, 0.192, 0.205], 28, 0)
    ball(hat, (0, 0, 0.33), (0.205, 0.205, 0.012), 0, 28)
    tube(hat, [(0, 0, 0.03), (0, 0, 0.095)], [0.197, 0.197], 28, 1)
    ball(hat, (0.01, 0.01, 0.345), (0.17, 0.17, 0.035), 3, 16)
    for k in range(4):
        a = k * math.pi / 2 + 0.5
        ball(hat, (0.03 * math.cos(a) - 0.06, -0.203, 0.085 + 0.03 * math.sin(a)), (0.024, 0.008, 0.024), 2, 8)
    hat_ob = place(hat.build("Zylinder", [HAT, BAND, CLOVER, SNOW], (0, 1, 2, 3)), parent=root)

    # Der eine Arm winkt, der andere greift an die Krempe und hat dafür Schulter und Ellbogen.
    arms = Mesh()
    twig(arms, [(0, 0, 0), (-0.25, -0.03, 0.12), (-0.5, -0.05, 0.36), (-0.66, -0.06, 0.62)], forks=((0.55, (-0.7, -0.2, 0.2), 0.2), (0.99, (-0.75, 0, 0.66), 0.12), (0.99, (0.1, -0.3, 0.95), 0.13), (0.99, (-0.2, 0.3, 0.9), 0.11)))
    wave = place(arms.build("Arm winkt", [BARK], (0,)), (-0.39, -0.03, 1.3), parent=root)
    upper_mesh, fore_mesh = Mesh(), Mesh()
    twig(upper_mesh, [(0, 0, 0), (ARM / 2, 0, 0.025), (ARM, 0, 0)], 0.026, 0.02, forks=((0.6, (0.5, 0.3, -0.8), 0.14),))
    twig(fore_mesh, [(0, 0, 0), (ARM / 2, 0, -0.02), (ARM, 0, 0)], 0.02, 0.013, forks=((0.97, (0.75, 0.5, 0.42), 0.09), (0.97, (0.75, -0.5, 0.42), 0.09), (0.97, (0.8, 0, -0.6), 0.08)))
    upper = place(upper_mesh.build("Oberarm", [BARK], (0,)), (SHOULDER[0], -0.04, SHOULDER[1]), parent=root)
    fore = place(fore_mesh.build("Unterarm", [BARK], (0,)), (ARM, 0, 0), parent=upper)
    return dict(root=root, hat=hat_ob, wave=wave, upper=upper, fore=fore)


ARM = 0.52  # Länge von Ober- und Unterarm
SHOULDER = (0.39, 1.31)  # x und z der Schulter
GRIP = (0.29, 0.012)  # Stelle an der Krempe, die die Hand hält, vom Ursprung des Huts aus
HAT_REST, HAT_UP = (0.0, 2.05, 0.07), (0.2, 2.31, 0.46)  # x, z und Neigung des Huts: auf dem Kopf und gelüftet
frosty = snowman(*SNOWMAN, 0.32)


def animate_snowman(f, phase):
    """Hebt den Zylinder zum Gruß. Die Hand hält die Krempe, Schulter und Ellbogen folgen ihr."""
    lift = float(smooth(TIP, TIP + 14, f))
    swing = math.exp(-max(f - TIP - 14, 0) / 7.0) * math.sin((f - TIP - 14) * 0.5) * (f >= TIP + 14) * (1 - float(smooth(FILM - 30, FILM - 4, f)))
    w = lift + 0.13 * swing
    x, z, tilt = (HAT_REST[k] + (HAT_UP[k] - HAT_REST[k]) * w for k in range(3))
    z += 0.014 * math.sin(phase) * lift
    tilt += 0.035 * math.sin(phase + 1) * lift
    hat = frosty["hat"]
    hat.location, hat.rotation_euler = (x, 0.012, z), (0.05 * (1 - lift), tilt, 0)
    key(hat, "location", f), key(hat, "rotation_euler", f)
    hx = x + GRIP[0] * math.cos(tilt) + GRIP[1] * math.sin(tilt) - SHOULDER[0]
    hz = z - GRIP[0] * math.sin(tilt) + GRIP[1] * math.cos(tilt) - SHOULDER[1]
    d = min(math.hypot(hx, hz), 2 * ARM - 0.002)
    alpha = math.atan2(hz, hx) - math.acos(d / (2 * ARM))
    beta = math.atan2(hz - ARM * math.sin(alpha), hx - ARM * math.cos(alpha))
    frosty["upper"].rotation_euler = (0, -alpha, 0)
    frosty["fore"].rotation_euler = (0, alpha - beta, 0)
    key(frosty["upper"], "rotation_euler", f), key(frosty["fore"], "rotation_euler", f)
    frosty["wave"].rotation_euler = (0, 0.09 * math.sin(phase * 2) * lift, 0.05 * math.sin(phase * 2 + 1) * lift)
    key(frosty["wave"], "rotation_euler", f)


# ---------------------------------------------------------------- Laternen am Weg
POSTS = list(np.arange(-74.0, 200.0, 10.5))
POST_U = BANK + 0.1
uplights = []


def lantern_post(y, k):
    """Holzpfosten auf dem rechten Schneewall, an seinem Ausleger schaukelt eine Laterne über dem Wegrand."""
    x = float(road_x(y)) + POST_U
    z = float(ground(x, y))
    h = 2.0 + 0.12 * math.sin(k * 2.3)
    post = Mesh()
    tube(post, [(0.03, 0, -0.5), (0, 0, 0.9), (0.01, 0, h + 0.12)], [0.075, 0.064, 0.052], 9, 0, ridges=0.14, seed=k)
    tube(post, [(0.02, 0, h - 0.12), (-0.2, 0, h + 0.03), (-0.45, 0, h + 0.02), (-0.57, 0, h - 0.05)], [0.032, 0.03, 0.026, 0.022], 6, 0, steps=4)
    ball(post, (0.01, 0, h + 0.13), (0.1, 0.1, 0.055), 1, 10)
    ball(post, (-0.3, 0, h + 0.055), (0.17, 0.05, 0.032), 1, 10)
    place(post.build("Pfosten", [BARK, SNOW], (1,)), (x, y, z))
    hang(x - 0.57, y, z + h - 0.05, 0.09, 52, 1.15)
    light = lantern_lamps[-1][0].data
    light.use_shadow = abs(y - 6) < 17  # Schatten werfen nur die Laternen nahe der Schlusskamera
    if not light.use_shadow:
        light.use_custom_distance, light.cutoff_distance = True, 22
    # Die Laterne allein erreicht die Tannen kaum: ein weiches, warmes Licht hebt die Äste dahinter aus dem Dunkel
    glow = lamp((x + 3.4, y + 1.0, z + 4.2), 120, (1.0, 0.6, 0.28), 1.2, 15)
    glow.data.use_shadow = False
    uplights.append((glow, 120))


for k, y in enumerate(POSTS):
    lantern_post(float(y), k)
# Eine Laterne steht beim Schneemann im Schnee und leuchtet ihm ins Gesicht
stand(SNOWMAN[0] + 0.95, SNOWMAN[1] - 0.62, float(ground(SNOWMAN[0] + 0.95, SNOWMAN[1] - 0.62)), 1.25, 44)

# ---------------------------------------------------------------- Wald
far_firs = [fir(10, 15, 9, 7, 0, 0.8, seed=i).build(f"Tanne fern {i}", [NEEDLE, SNOW, BARK], (1, 2)) for i in range(4)]
near_firs = [fir(10, 24, 11, 13, 9, 0.85, seed=20 + i).build(f"Tanne nah {i}", [NEEDLE, SNOW, BARK], (1, 2)) for i in range(4)]
hero_firs = [fir(10, 26, 13, 19, 17, 0.8, seed=40 + i).build(f"Tanne vorn {i}", [NEEDLE, SNOW, BARK], (1, 2)) for i in range(2)]
# Die hohen Tannen am Weg wachsen eigens: mehr Astkränze statt größerer Äste, sonst wirken Nadeln und Schneepolster grob.
TALL = 16
tall_firs = [fir(TALL, 38, 13, 19, 15, 0.88, seed=60 + i).build(f"Tanne hoch {i}", [NEEDLE, SNOW, BARK], (1, 2)) for i in range(3)]


def plan_tree(x, y):
    """Größe und Schlankheit einer Tanne an dieser Stelle: rechts vom Weg eine hohe Wand, links vorn hohe Tannen,
    dahinter Jungwald, über dem der Himmel für das Feuerwerk offen bleibt."""
    u = x - float(road_x(y))
    if u > 0 and u < 46 and y < 170:
        return rng.uniform(1.5, 2.35), 0.6
    if u <= 0 and u > -22 and rng.random() > float(smooth(2, 24, y)):
        return rng.uniform(1.45, 2.25), 0.6
    if u <= 0 and 2 <= y < 190 and u > -90:
        return rng.uniform(0.28, 0.8) * (1.5 if rng.random() < 0.12 else 1.0), 0.9
    return rng.uniform(0.6, 1.05), 0.85


spots, cells = [], {}
for _ in range(9000 if DRAFT else 56000):
    x, y = rng.uniform(-200, 200), rng.uniform(-110, 440)
    if DRAFT and (abs(x) > 60 or y > 200) and rng.random() < 0.8:
        continue
    size, slim = plan_tree(x, y)
    u = x - float(road_x(y))
    reach = 3.3 * size * slim
    if abs(u) < BANK + 0.7 + reach:
        continue
    if math.hypot(x - SNOWMAN[0], y - SNOWMAN[1]) < 3.2 + reach:
        continue
    if u > 0 and math.hypot(x - END.x, y - END.y) < 12.5 + reach:  # rechts neben der Schlusskamera steht keine Tanne: Aus der Nähe wirken die Nadeln grob
        continue
    if (abs(x) > 110 or y > 220) and rng.random() < 0.5:
        continue
    gap = max(2.3, 1.9 * reach + 0.6) if y < 130 else 5.5
    c = (int(x // 9), int(y // 9))
    if any(math.hypot(x - a, y - b) < 0.5 * (gap + g) for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b, g in cells.get((c[0] + i, c[1] + j), [])):
        continue
    cells.setdefault(c, []).append((x, y, gap))
    spots.append((x, y, size, slim))
for x, y, size, slim in spots:
    u = abs(x - float(road_x(y)))
    close = u < 30 and y < 70
    front = u < 22 and y < 36
    stretch, lean = size * rng.uniform(0.95, 1.2), (rng.normal(0, 0.02), rng.normal(0, 0.02), rng.uniform(0, 6.28))
    if front and size > 1.3:
        place(random.choice(tall_firs), (x, y, float(ground(x, y)) - 0.25), lean, (size * slim * 10 / TALL, size * slim * 10 / TALL, stretch * 10 / TALL))
        continue
    place(random.choice(hero_firs if front else near_firs if close else far_firs), (x, y, float(ground(x, y)) - 0.25), lean, (size * slim, size * slim, stretch))
print("Tannen:", len(spots))

# ---------------------------------------------------------------- Sterne
stars = Mesh()
count = 0
while count < 2400:
    way = toward(rng.uniform(-85, 85), math.degrees(math.asin(rng.uniform(math.sin(math.radians(2)), math.sin(math.radians(62))))))
    count += 1
    size = 0.5 + 1.9 * rng.random() ** 6
    ball(stars, END + way * 1800, size, 0, 5)
    if rng.random() < 0.012:  # einzelne Sterne funkeln mit vier Strahlen
        size = rng.uniform(1.5, 2.2)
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
night.color_ramp.elements[0].position, night.color_ramp.elements[0].color = 0.0, (0.07, 0.11, 0.33, 1)
night.color_ramp.elements[1].position, night.color_ramp.elements[1].color = 1.0, (0.003, 0.006, 0.04, 1)
for pos, col in ((0.14, (0.028, 0.05, 0.2, 1)), (0.45, (0.009, 0.018, 0.09, 1))):
    night.color_ramp.elements.new(pos).color = col
wl.new(sp.outputs["Z"], night.inputs[0])
wl.new(night.outputs[0], wn["Background"].inputs[0])
wn["Background"].inputs[1].default_value = 0.36

# Mondlicht von links vorn, der Mond selbst steht außerhalb des Bilds: Es zeichnet die Fahrspuren nach
# und legt die Schatten der Tannen quer über den Weg.
moon_data = bpy.data.lights.new("Mondlicht", "SUN")
moon_data.color, moon_data.angle, moon_data.energy = (0.6, 0.75, 1.0), 0.03, 1.7
moon_data.volume_factor = 0.3
moonlight = bpy.data.objects.new("Mondlicht", moon_data)
moonlight.rotation_euler = (-toward(-52, 21)).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(moonlight)
fill_data = bpy.data.lights.new("Himmelslicht", "SUN")
fill_data.color, fill_data.angle, fill_data.energy, fill_data.use_shadow = (0.4, 0.56, 1.0), 0.4, 0.3, False
fill = bpy.data.objects.new("Himmelslicht", fill_data)
fill.rotation_euler = Vector((0.3, 1, -0.8)).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(fill)

fog = Mesh()
fog.add(np.array([(x, y, z) for x in (-345, 345) for y in (-125, 560) for z in (-8, 150)], float), CUBE)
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
layer.inputs["From Min"].default_value, layer.inputs["From Max"].default_value = 34, -2
layer.inputs["To Min"].default_value, layer.inputs["To Max"].default_value = 0.0003, 0.0046
gl.new(sepf.outputs["Z"], layer.inputs[0])
clouds = gn.new("ShaderNodeTexNoise")
clouds.inputs["Scale"].default_value, clouds.inputs["Detail"].default_value = 0.04, 3
gl.new(geo.outputs["Position"], clouds.inputs["Vector"])
patch = gn.new("ShaderNodeMapRange")
patch.inputs["From Min"].default_value, patch.inputs["From Max"].default_value = 0.38, 0.7
patch.inputs["To Min"].default_value, patch.inputs["To Max"].default_value = 0.45, 1.8
gl.new(clouds.outputs["Fac"], patch.inputs[0])
thick = gn.new("ShaderNodeMath")
thick.operation = "MULTIPLY"
gl.new(layer.outputs[0], thick.inputs[0])
gl.new(patch.outputs[0], thick.inputs[1])
gl.new(thick.outputs[0], vol.inputs["Density"])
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
for _ in range(6000):
    y = rng.uniform(-96, 4)
    x = float(road_x(y)) + rng.normal(0, 5)
    if y > END.y - 2.5 and abs(x - END.x) < 2.5:
        continue
    points.append((x, y, rng.uniform(0.3, 13)))
flakes = Mesh()
flakes.add((speck.v[0][None] * rng.uniform(0.007, 0.02, (len(points), 1, 1)) + np.array(points)[:, None]).reshape(-1, 3),
           (np.array(speck.f)[None] + (np.arange(len(points)) * len(speck.v[0]))[:, None, None]).reshape(-1, 4))
flake_ob = place(flakes.build("Flocken", [FLAKE]))
flake_ob.visible_shadow = False

# ---------------------------------------------------------------- Feuerwerk
# Orte als Blickwinkel von der Schlusskamera aus: Richtung (0 = den Weg entlang), Höhe und Halbmesser in Grad.
# Ein Walzertakt dauert 30 Bilder, Takt 1 des Themas beginnt mit dem Gruß bei Bild 288. Die Bomben ab Bild 228
# zünden auf Zählzeiten und wiederholen sich alle 120 Bilder (vier Takte): Daraus wird am Filmende die Schleife.
FAR = 260.0  # Entfernung des Feuerwerks von der Schlusskamera in Metern


def burst(az, el, size):
    """Mitte, Halbmesser in Metern und Startplatz der Rakete."""
    c = np.array(END + toward(az, el, FAR))
    return c, FAR * math.tan(math.radians(size)), (c[0] + rng.uniform(-6, 6), c[1] + rng.uniform(-10, 10), float(ground(c[0], c[1])))


fw = Feuerwerk(seed=5, thick=FAR / 1000)
ROSE, BLUSH, WHITE, SILVER = "rosa", (1.0, 0.42, 0.66), (0.62, 0.6, 0.58), (0.5, 0.56, 0.66)  # Weiß gedämpft, sonst überstrahlt es
BIG = (-2.5, 12.5, 7.6) if tall else (-4.5, 17, 9.4)  # die große Bombe zum Gruß: Richtung, Höhe, Halbmesser
# Bild, Art, Farbe, Richtung, Höhe, Halbmesser, Wiederholung
SHOW = [
    (-10, "paeonie", WHITE, -5, 11, 3.2, 0), (78, "paeonie", ROSE, 2, 13, 3.8, 0), (138, "chrysantheme", SILVER, -8, 14, 4.6, 0),
    (198, "ring", ROSE, -2, 10, 3.6, 0),
    # Die große rosa-weiße Chrysantheme: zwei Lagen Rosa für dichte Strahlen, innen ein weißer Kern
    (288, "chrysantheme", ROSE, *BIG, LOOP), (288, "chrysantheme", BLUSH, BIG[0], BIG[1], BIG[2] * 0.93, LOOP), (288, "chrysantheme", WHITE, BIG[0], BIG[1], BIG[2] * 0.46, LOOP),
] + ([
    (228, "paeonie", SILVER, -8.5, 9.5, 3.6, LOOP), (248, "palme", WHITE, 4.4, 10.5, 4.4, LOOP), (258, "paeonie", ROSE, -8, 18, 3.8, LOOP),
    (268, "knistern", WHITE, 0.5, 7.5, 3.2, LOOP), (318, "chrysantheme", SILVER, 4.8, 16.5, 4.4, LOOP),
] if tall else [
    (228, "paeonie", SILVER, -17, 12, 4.4, LOOP), (248, "palme", WHITE, 3.5, 13, 5.6, LOOP), (258, "paeonie", ROSE, -11, 21.5, 4.8, LOOP),
    (268, "knistern", WHITE, -2, 8.5, 4.0, LOOP), (318, "chrysantheme", SILVER, -16.5, 20, 5.8, LOOP),
])
rockets = set()
for at, kind, color, az, el, size, period in SHOW:
    center, radius, pad = burst(az, el, size)
    first = (at, az, el) not in rockets  # Lagen derselben Bombe teilen sich eine Rakete
    rockets.add((at, az, el))
    fw.shell(kind, color, center, radius, at, period, first=at if period else None, launch=pad if at > 0 and first else None)
fw.build()
# Der Widerschein: ein Licht aus der Richtung des Feuerwerks, das Schnee und Tannen in dessen Farbe taucht
flash_data = bpy.data.lights.new("Widerschein", "SUN")
flash_data.angle, flash_data.volume_factor = 0.12, 0.07
flash = bpy.data.objects.new("Widerschein", flash_data)
flash.rotation_euler = (-toward(-3, 15)).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(flash)

# ---------------------------------------------------------------- Kamera und Ablauf
cam, cam_data = camera()
cam_data.clip_start, cam_data.clip_end = 0.1, 2600

wanted = {int(x) + d for x in opt.frames.split(",") for d in (-1, 0, 1)} if opt.frames else None
prev = None
for f in range(FILM + LOOP + 2):  # ein Bild über das Ende hinaus, damit die Bewegungsunschärfe im letzten Bild stimmt
    if wanted is not None and f not in wanted:
        continue
    t = 1 - (1 - min(f / FLIGHT, 1)) ** 1.8  # gleitet schnell los und kommt weich zum Stehen
    pos = Vector(spline(KEYS, t))
    ya = pos.y + 30
    ahead = Vector((float(road_x(ya)), ya, float(ground(road_x(ya), ya)) + 2.6 + 0.35 * (pos.z - 1.5)))
    look = ahead.lerp(AIM_END, float(smooth(0.5, 0.97, t)))
    quat = (look - pos).to_track_quat("-Z", "Y")
    e = quat.to_euler("XYZ", prev) if prev else quat.to_euler()
    prev = e
    cam.location, cam.rotation_euler = pos, e
    cam_data.lens = LENS - 4 * (1 - float(smooth(0.2, 1, t)))
    key(cam, "location", f), key(cam, "rotation_euler", f), key(cam_data, "lens", f)

    phase = 2 * math.pi * (f - FILM) / LOOP
    animate_lanterns(f, phase)
    animate_snowman(f, phase)
    glow = fw.animate(f)
    flash_data.energy = 0.8 * float(glow.max())
    flash_data.color = tuple(glow / glow.max()) if glow.max() > 0 else (1, 1, 1)
    key(flash_data, "energy", f), key(flash_data, "color", f)

    flake_ob.location.z = -0.02 * f
    key(flake_ob, "location", f)
    seen.outputs[0].default_value = 1 - float(smooth(FLIGHT - 70, FLIGHT - 30, f))
    key(seen.outputs[0], "default_value", f)

render(exposure=0.7, fog_end=560)

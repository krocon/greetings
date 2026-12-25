"""Baut und rendert den Kartenfilm "Funkelstart" (Midnight in Motion): Eine verschneite Kuppe über einem Tal, darauf
eine Laterne, Tannenzweige, eine goldene Kugel und zwei Sektgläser. Die Kamera gleitet heran, die Laterne erwacht,
über dem Ort im Tal steigt ein goldenes Feuerwerk auf.

Drei Formate: wide und tall für das Portal (Film 330 Bilder, danach Schleife 120) und status (9:16, 1080 × 1920,
450 Bilder) für den Film, der ohne das Portal verschickt wird. Nur im Format status gibt es dazu zwei Ebenen, die
funkelstart.sh über das Bild legt: die Grußschrift "Frohes neues Jahr!" und den Rahmen der Nachrichtenfläche.
FUNKELSTART_EBENE=schrift oder rahmen rendert eine davon allein vor Schwarz.

Aufruf und Bausteine siehe bausteine.py, alles Weitere in funkelstart.sh.
"""
import json
import os
import random
import sys

# bausteine.py kennt nur wide und tall. Das Format status meldet sich dort als tall an und stellt danach die Größe um.
_own = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
STATUS = "--format" in _own and _own[_own.index("--format") + 1] == "status"
if STATUS:
    sys.argv[sys.argv.index("--format", sys.argv.index("--")) + 1] = "tall"

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bausteine import *  # noqa: E402,F403  bringt auch bpy, math, np und Vector mit
from feuerwerk import Feuerwerk  # noqa: E402

if STATUS:
    SIZES["status"] = (1080, 1920)
    opt.format = "status"
rng = np.random.default_rng(27)
random.seed(27)
wide = opt.format == "wide"
DRAFT = bool(os.environ.get("FUNKELSTART_ENTWURF"))  # weniger Wald, für schnelle Standbilder
LAYER = os.environ.get("FUNKELSTART_EBENE", "")  # "schrift" oder "rahmen": nur diese Ebene, vor Schwarz
CUBE = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]
WIDTH, HEIGHT = SIZES[opt.format]

# ---------------------------------------------------------------- Zeitplan (die Musik in tools/card-music richtet sich danach)
# Die Musik ist ein langsamer Walzer: ein Schlag 20 Bilder, ein Takt zwei Sekunden, Takt 1 des Themas beginnt mit dem
# Gruß des Portals bei Bild 288 (9,6 s). Alles Wichtige liegt auf Schlägen (288 minus Vielfache von 20) oder Achteln.
LAST = FILM + LOOP  # 450 Bilder, 15 Sekunden
WAKE = 14  # die Kerze in der Laterne fängt Feuer
ROCKET = 88  # 2,93 s: die erste Rakete steigt
BURST = 128  # 4,27 s: sie entfaltet sich
MOVE = 250 if STATUS else 240  # so lange gleitet die Kamera
# Nur im Format status:
WRITE, WRITTEN = 178, 228  # 5,93 bis 7,6 s: der Funke schreibt den Gruß
DISSOLVE = 268  # 8,93 s: die Schrift zerfällt zu Goldstaub
FRAME_ON, FRAME_DONE = 298, 348  # 9,93 s: der Staub beginnt den Rahmen zu zeichnen, ab 11,6 s steht er
ENCORE = 388  # 12,93 s: die letzte kleine Blüte hoch oben

# ---------------------------------------------------------------- Bildaufbau
# Der Horizont liegt bei 60 % der Bildhöhe: darüber Himmel für Feuerwerk, Schrift und Nachricht, darunter das Tal
# und ganz unten das Stillleben. Lange Brennweite, damit Laterne und Gläser im unteren Drittel Platz finden.
LENS = 60.0
HORIZON = 0.60 if STATUS or wide else 0.62  # im Hochformat des Portals etwas tiefer: Der Gruß belegt dort die oberen 43 %
VFOV = 2 * math.atan(12 / LENS)
PITCH = math.atan((HORIZON - 0.5) * 2 * math.tan(VFOV / 2))
YAW = math.radians(5.7) if wide else 0.0  # quer: Die Kamera schaut rechts am Stillleben vorbei, es steht dann bei 36 % der Breite
END = Vector((0.0, -2.6, 0.29)) if wide else Vector((0.0, -3.5, 0.386))  # quer steht die Kamera näher, das Stillleben wird größer
START = END + (Vector((0.2, -2.2, 0.08)) if wide else Vector((0.22, -2.6, 0.1)))
if os.environ.get("FUNKELSTART_BLICK"):  # zum Prüfen von Einzelheiten: "x,y,z,gier,nick,brennweite" (Grad) ersetzt die Schlusskamera
    _v = [float(x) for x in os.environ["FUNKELSTART_BLICK"].split(",")]
    END, YAW, PITCH, LENS = Vector(_v[:3]), math.radians(_v[3]), math.radians(_v[4]), _v[5]
    START = END


def toward(azimuth, elevation, distance=1.0):
    """Richtung aus Grad, gesehen von der Schlusskamera: 0 ist ihre Blickrichtung, positive Winkel liegen rechts."""
    az, el = math.radians(azimuth) + YAW, math.radians(elevation)
    return Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el))) * distance


def lathe(out, profile, mat=0, seg=40):
    """Drehkörper um die z-Achse aus Punkten (Radius, Höhe)."""
    prof = np.asarray(profile, float)
    th = np.linspace(0, 2 * math.pi, seg, endpoint=False)
    v = np.stack([np.outer(prof[:, 0], np.cos(th)), np.outer(prof[:, 0], np.sin(th)), np.repeat(prof[:, 1][:, None], seg, 1)], -1)
    idx = np.arange(len(prof) * seg).reshape(len(prof), seg)
    nxt = np.roll(idx, -1, 1)
    out.add(v, np.stack([idx[:-1], nxt[:-1], nxt[1:], idx[1:]], -1).reshape(-1, 4), mat)


def box(out, lo, hi, mat=0):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    out.add(np.array([(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]), CUBE, mat)


def moved(out, loc=(0, 0, 0), turn=0.0, scale=1.0, tilt=0.0, roll=0.0):
    """Mesh-Hülle, die alles, was hineinkommt, erst dreht, vergrößert und verschiebt: roll um die eigene Längsachse (x),
    tilt neigt die Spitze nach unten, turn dreht um die Senkrechte."""
    rot = np.array(Matrix.Rotation(turn, 3, "Z") @ Matrix.Rotation(tilt, 3, "Y") @ Matrix.Rotation(roll, 3, "X"))

    class Moved:
        def add(self, verts, faces, mat=0):
            out.add((np.asarray(verts, float).reshape(-1, 3) * scale) @ rot.T + np.asarray(loc, float), faces, mat)

    return Moved()


# ---------------------------------------------------------------- Gelände
def lip(x):
    """Hier bricht die Kuppe zum Tal hin ab."""
    return 0.95 + 0.2 * np.sin(x * 0.7 + 0.5) + 0.06 * np.sin(x * 2.3 + 2)


def ground(x, y):
    """Höhe des Schnees: vorn die Kuppe (z = 0), dahinter 30 Meter tiefer das Tal, ringsum bewaldete Rücken."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    d = y - lip(x)
    top = 0.011 * np.sin(x * 2.9 + 0.7) * np.sin(y * 2.1 + 0.3) + 0.004 * np.sin(x * 8.3 + y * 5.1) + 0.05 * smooth(-1.5, -7, y) * np.sin(x * 1.1 + 1)
    fall = -1.4 * smooth(0, 1.8, d) - 28.6 * smooth(0.9, 75, d)
    away = smooth(60, 200, d)
    floor = (2.4 * np.sin(x * 0.012 + 1) * np.sin(y * 0.009 + 2) + 1.0 * np.sin(x * 0.031) * np.cos(y * 0.027) + 0.3 * np.sin(x * 0.09 + y * 0.07)) * away
    rim = smooth(1050, 2700, np.hypot(x * 2.6, y)) * (47 + 11 * np.sin(x * 0.0035 + 2) + 6 * np.sin(x * 0.011 + y * 0.004))
    return top * (1 - smooth(0, 2, d)) + fall + floor + rim


_fine = np.arange(-1.3, 1.3001, 0.012)
_out = 1.3 + np.cumsum(0.014 * 1.055 ** np.arange(260))
_out = _out[_out < 2600]
gx = np.concatenate([-_out[::-1], _fine, _out])
_far = 1.7 + np.cumsum(0.014 * 1.05 ** np.arange(300))
_far = _far[_far < 3300]
gy = np.concatenate([np.linspace(-11, -4.6, 40), np.arange(-4.5, 1.7, 0.012), _far])
GX, GY = np.meshgrid(gx, gy)
terrain = Mesh()
if not LAYER:
    idx = np.arange(GX.size).reshape(GX.shape)
    terrain.add(np.stack([GX, GY, ground(GX, GY)], -1), np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4))
    place(terrain.build("Boden", [SNOW], (0,)))

# ---------------------------------------------------------------- Stillleben: Materialien
BRASS = plain("Messing", (0.5, 0.31, 0.1), 0.3, 1.0)
DARK_BRASS = plain("Messing dunkel", (0.16, 0.1, 0.045), 0.42, 1.0)
GOLD_BALL = plain("Goldkugel", (0.95, 0.6, 0.2), 0.1, 1.0)
WAX = plain("Wachs", (0.95, 0.82, 0.6), 0.6, 0, 0.0)
_wax = WAX.node_tree.nodes["Principled BSDF"]
_wax.inputs["Emission Color"].default_value, _wax.inputs["Emission Strength"].default_value = (1.0, 0.55, 0.2, 1), 0.0
WICK = plain("Docht", (0.02, 0.015, 0.012), 0.9)
TWIG_GREEN = plain("Tannengrün", (0.04, 0.15, 0.065), 0.42, sheen=0.4)
TWIG_WOOD = plain("Zweigholz", (0.1, 0.055, 0.03), 0.8)
FOAM = plain("Perlen", (1.0, 0.93, 0.78), 0.3, 0, 0.25)


def glass_material(name, tint=(1, 1, 1), strength=1.0):
    """Dünnes Glas: von vorn fast unsichtbar, an den Rändern, wo der Blick flach auftrifft, spiegelt es hell.
    So zeichnen feine Lichtkanten die Form, ohne dass sich der blaue Himmel flächig darin spiegelt."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    n, l = mat.node_tree.nodes, mat.node_tree.links
    n.clear()
    out, mix, clear, gloss, edge, sharp, gain, rim, both = (n.new(k) for k in ("ShaderNodeOutputMaterial", "ShaderNodeMixShader", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeLayerWeight", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeEmission", "ShaderNodeAddShader"))
    edge.inputs["Blend"].default_value = 0.4
    sharp.operation = "POWER"
    sharp.inputs[1].default_value = 2.0
    gain.operation = "MULTIPLY_ADD"
    gain.use_clamp = True
    gain.inputs[1].default_value, gain.inputs[2].default_value = 1.0 * strength, 0.05 * strength
    # ein schwaches eigenes Leuchten der Kanten, als fiele Mondlicht hinein: Es hält die Form auch vor dunklem Wald sichtbar
    rim.inputs["Color"].default_value = (0.8 * tint[0], 0.88 * tint[1], 1.0 * tint[2], 1)
    rim.inputs["Strength"].default_value = 0.3
    gloss.inputs["Roughness"].default_value = 0.03
    gloss.inputs["Color"].default_value = (*tint, 1)
    l.new(edge.outputs["Facing"], sharp.inputs[0])
    l.new(sharp.outputs[0], gain.inputs[0])
    l.new(gain.outputs[0], mix.inputs[0])
    l.new(clear.outputs[0], mix.inputs[1])
    l.new(gloss.outputs[0], both.inputs[0])
    l.new(rim.outputs[0], both.inputs[1])
    l.new(both.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], out.inputs["Surface"])
    mat.surface_render_method = "BLENDED"
    mat.use_backface_culling = False
    mat.use_transparency_overlap = True
    return mat


GLASS_CLEAR = glass_material("Glas")
PANE = glass_material("Laternenglas klar", (1.0, 0.9, 0.75), 0.22)


def champagne_material():
    """Sekt: golden durchscheinend, im Kerzenschein leuchtet er von innen, unten im Kelch am stärksten."""
    mat, n, l, bsdf = material("Sekt")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.62, 0.16, 1)
    bsdf.inputs["Roughness"].default_value = 0.04
    bsdf.inputs["Alpha"].default_value = 0.62
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.62, 0.2, 1)
    glow, coord, sep, deep, mul = (n.new(k) for k in ("ShaderNodeValue", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeMapRange", "ShaderNodeMath"))
    glow.name = "Schein"
    l.new(coord.outputs["Object"], sep.inputs[0])
    l.new(sep.outputs["Z"], deep.inputs[0])
    deep.inputs["From Min"].default_value, deep.inputs["From Max"].default_value = 0.09, 0.19
    deep.inputs["To Min"].default_value, deep.inputs["To Max"].default_value = 1.7, 0.75
    mul.operation = "MULTIPLY"
    l.new(glow.outputs[0], mul.inputs[0])
    l.new(deep.outputs[0], mul.inputs[1])
    l.new(mul.outputs[0], bsdf.inputs["Emission Strength"])
    mat.surface_render_method = "BLENDED"
    mat.use_transparency_overlap = False
    return mat


CHAMPAGNE = champagne_material()


def flame_material():
    mat = bpy.data.materials.new("Kerzenflamme")
    mat.use_nodes = True
    n, l = mat.node_tree.nodes, mat.node_tree.links
    n.clear()
    out, emit, power = n.new("ShaderNodeOutputMaterial"), n.new("ShaderNodeEmission"), n.new("ShaderNodeValue")
    power.name = "Kraft"
    emit.inputs["Color"].default_value = (1.0, 0.6, 0.22, 1)
    l.new(power.outputs[0], emit.inputs["Strength"])
    l.new(emit.outputs[0], out.inputs["Surface"])
    return mat


CANDLE_FLAME = flame_material()

# ---------------------------------------------------------------- Stillleben: Laterne
LANTERN_AT = (-0.165, 0.0)
FLAME_Z = 0.128  # Höhe der Flamme über dem Schnee


def hero_lantern(x, y, turn):
    """Messinglaterne mit vier Glasscheiben, Zeltdach und Tragering. Liefert Flamme und Licht."""
    root = place(None, (x, y, float(ground(x, y)) - 0.006), (0, 0, turn))
    a = 0.06  # halbe Kantenlänge
    m = Mesh()
    box(m, (-a - 0.009, -a - 0.009, 0), (a + 0.009, a + 0.009, 0.01), 1)
    box(m, (-a - 0.003, -a - 0.003, 0.01), (a + 0.003, a + 0.003, 0.026))
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(m, (sx * a - 0.0045, sy * a - 0.0045, 0.026), (sx * a + 0.0045, sy * a + 0.0045, 0.214))
            ball(m, (sx * (a + 0.004), sy * (a + 0.004), 0.004), 0.008, 1, 10)  # Füße
    box(m, (-a - 0.004, -a - 0.004, 0.214), (a + 0.004, a + 0.004, 0.228))
    for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)):  # zarte Sprosse in jeder Scheibe
        c = np.array((sx * a, sy * a, 0.0))
        w = np.array((abs(sy) * a, abs(sx) * a, 0.0))
        box(m, c - w - (0.0015, 0.0015, -0.150), c + w + (0.0015, 0.0015, 0.153))
    # Zeltdach: vier Flächen von der Traufe zur Haube, darüber Haube, Knauf und Ring
    e, t, z0, z1 = a + 0.016, 0.02, 0.228, 0.276
    roof = np.array([(-e, -e, z0), (e, -e, z0), (e, e, z0), (-e, e, z0), (-t, -t, z1), (t, -t, z1), (t, t, z1), (-t, t, z1)])
    m.add(roof, [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [0, 3, 2, 1]], 1)
    box(m, (-e - 0.002, -e - 0.002, z0 - 0.004), (e + 0.002, e + 0.002, z0 + 0.003))
    lathe(m, [(0.024, 0.276), (0.026, 0.283), (0.02, 0.29), (0.009, 0.296), (0.006, 0.303), (0.0, 0.304)], 0, 16)
    ring = [(math.sin(t_) * 0.021, 0, 0.322 - math.cos(t_) * 0.021) for t_ in np.linspace(0, 2 * math.pi, 25)]
    tube(m, ring, [0.0026] * 25, 6)
    place(m.build("Laterne groß", [BRASS, DARK_BRASS], ()), parent=root)

    panes = Mesh()
    g = a - 0.001
    for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        c, w = np.array((sx * g, sy * g, 0.0)), np.array((abs(sy) * g, abs(sx) * g, 0.0))
        panes.add([c - w + (0, 0, 0.026), c + w + (0, 0, 0.026), c + w + (0, 0, 0.214), c - w + (0, 0, 0.214)], [[0, 1, 2, 3]])
    glass = place(panes.build("Scheiben", [PANE], ()), parent=root)
    glass.visible_shadow = False

    candle = Mesh()
    lathe(candle, [(0.0, 0.026), (0.023, 0.026), (0.023, 0.1), (0.021, 0.104), (0.012, 0.101), (0.0, 0.099)], 0, 24)
    tube(candle, [(0, 0, 0.099), (0.001, 0, 0.106), (0.0025, 0, 0.111)], [0.0012, 0.001, 0.0008], 5, 1)
    wax = place(candle.build("Kerze", [WAX, WICK], (0,)), parent=root)
    wax.visible_shadow = False
    fl = Mesh()
    t_ = np.linspace(0, 1, 14)
    lathe(fl, np.stack([0.0072 * np.sin(math.pi * t_ ** 0.62) * (1 - 0.35 * t_), 0.038 * t_], -1), 0, 14)
    flame = place(fl.build("Flamme", [CANDLE_FLAME], (0,)), (0.001, 0, 0.108), parent=root)
    flame.visible_shadow = False
    light = lamp((0, 0, FLAME_Z), 0, (1.0, 0.58, 0.24), 0.012)
    light.parent = root
    return flame, light


# ---------------------------------------------------------------- Stillleben: Gläser, Kugel, Zweige
FLUTES = [(0.09, 0.045, 0.2), (0.178, -0.03, 1.3)]  # x, y, Drehung
FILL = 0.18  # so hoch steht der Sekt


def flute(x, y, turn):
    """Schlanke Sektflöte mit Sekt und aufsteigenden Perlen."""
    root = place(None, (x, y, float(ground(x, y)) - 0.004), (0, 0, turn))
    bowl = [(0.0036, 0.088), (0.0085, 0.094), (0.0165, 0.108), (0.0225, 0.128), (0.0255, 0.152), (0.0262, 0.178), (0.0252, 0.2), (0.0242, 0.218)]
    shell = Mesh()
    lathe(shell, [(0.0, 0.0045), (0.012, 0.0042), (0.03, 0.0028), (0.0335, 0.0012), (0.033, 0.0), (0.0, 0.0)], 0, 40)
    lathe(shell, [(0.012, 0.0042), (0.0048, 0.01), (0.0034, 0.03), (0.0032, 0.07), (0.0036, 0.088)] + bowl[1:], 0, 40)
    glass = place(shell.build("Sektglas", [GLASS_CLEAR], (0,)), parent=root)
    glass.visible_shadow = False
    wine = Mesh()
    inner = [(max(r - 0.0012, 0.0), z) for r, z in bowl if z < FILL]
    top = float(np.interp(FILL, [z for _, z in bowl], [r for r, _ in bowl])) - 0.0012
    lathe(wine, [(0.0, 0.0915)] + inner[1:] + [(top, FILL), (top * 0.6, FILL + 0.0006), (0.0, FILL + 0.0008)], 0, 36)
    # Der Sekt liegt als eigenes Objekt einen Fingerbreit weiter hinten, sein Netz entsprechend nach vorn versetzt:
    # So zeichnet EEVEE ihn sicher vor dem Glas, das ihn umgibt.
    back = Vector((math.sin(YAW), math.cos(YAW), 0)) * 0.012
    liquid = Mesh()
    liquid.add(np.concatenate(wine.v) - np.array(back), wine.f)
    drink = place(liquid.build("Sekt", [CHAMPAGNE], (0,)), tuple(Vector(root.location) + back))
    drink.visible_shadow = False
    pearls = Mesh()
    r = np.random.default_rng(int(1000 * abs(x)) + 5)
    for _ in range(46):  # Perlenschnüre
        z = r.uniform(0.1, FILL - 0.003)
        reach = (float(np.interp(z, [p[1] for p in bowl], [p[0] for p in bowl])) - 0.004) * math.sqrt(r.random())
        ang = r.uniform(0, 6.28)
        ball(pearls, (reach * math.cos(ang), reach * math.sin(ang), z), r.uniform(0.0005, 0.0011), 0, 6)
    for k in range(44):  # Schaumkranz am Rand
        ang = k / 44 * 6.28 + r.uniform(0, 0.1)
        ball(pearls, ((top - 0.001) * math.cos(ang), (top - 0.001) * math.sin(ang), FILL + 0.0004), r.uniform(0.0005, 0.001), 0, 6)
    bubbles = place(pearls.build("Perlen", [FOAM], (0,)), parent=root)
    bubbles.visible_shadow = False


def bauble(x, y, radius=0.04):
    """Goldene Christbaumkugel mit Krönchen und Öse, sie liegt leicht gekippt auf den Zweigen."""
    z = float(ground(x, y)) + radius + 0.006
    root = place(None, (x, y, z), (0.5, -0.35, 0.3))
    m = Mesh()
    ball(m, (0, 0, 0), radius, 0, 48)
    lathe(m, [(0.0, radius - 0.002), (0.0095, radius - 0.002), (0.0105, radius + 0.004), (0.0085, radius + 0.011), (0.004, radius + 0.0125), (0.0, radius + 0.0125)], 1, 20)
    ring = [(math.sin(t_) * 0.0065, 0, radius + 0.018 - math.cos(t_) * 0.0065) for t_ in np.linspace(0, 2 * math.pi, 17)]
    tube(m, ring, [0.0009] * 17, 5, 1)
    place(m.build("Goldkugel", [GOLD_BALL, BRASS], (0, 1)), parent=root)


def shoot(out, pts, needle, r, thick=0.0018, step=0.0028):
    """Trieb mit Nadeln: zwei Reihen flach zur Seite, zwei schräg nach oben."""
    pts = np.asarray(pts, float)
    tube(out, pts, np.linspace(thick, thick * 0.45, len(pts)), 5, 1)
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    at = np.arange(step, s[-1], step)
    if not len(at):
        return
    p = np.stack([np.interp(at, s, pts[:, k]) for k in range(3)], -1)
    tan = np.stack([np.interp(at, s, np.gradient(pts[:, k], s)) for k in range(3)], -1)
    tan /= np.linalg.norm(tan, axis=1)[:, None]
    side = np.cross(tan, (0, 0, 1.0))
    side /= np.linalg.norm(side, axis=1)[:, None] + 1e-9
    up = np.cross(side, tan)
    taper = (1 - 0.55 * (at / s[-1]) ** 3)[:, None]
    for sign in (-1, 1):
        for row in (0, 1):
            d = tan * 0.62 + side * sign * (0.78 - 0.4 * row) + up * (0.1 + 0.55 * row) + r.normal(0, 0.09, p.shape)
            d /= np.linalg.norm(d, axis=1)[:, None]
            w = np.cross(d, up)
            w = w / (np.linalg.norm(w, axis=1)[:, None] + 1e-9) * needle * 0.06
            q = np.stack([p - w, p + w, p + d * needle * r.uniform(0.75, 1.1, (len(p), 1)) * taper], 1).reshape(-1, 3)
            out.add(q, np.arange(len(q)).reshape(-1, 3), 0)


def sprig(out, length, r, needle=0.016, sides=7, droop=0.0, snow=None, lift=0.0):
    """Tannenzweig entlang +x, flach ausgebreitet: Mitteltrieb und Seitentriebe, die zur Spitze hin kürzer werden.
    droop lässt ihn nach vorn durchhängen (für die Äste im Bild oben), snow sammelt Stellen für Schneepolster."""
    def bend(pts):
        pts = np.asarray(pts, float)
        pts[:, 2] += lift * pts[:, 0] - droop * pts[:, 0] ** 2 + 0.03 * length * np.sin(pts[:, 0] / length * 2.6)
        return pts

    u = np.linspace(0, 1, 9)
    main = np.stack([u * length, 0.035 * length * np.sin(u * 2.4 + r.uniform(0, 3)), np.zeros(9)], -1)
    shoot(out, bend(main.copy()), needle, r, 0.0016 + 0.012 * length)
    for k in range(sides):
        at = 0.12 + 0.8 * k / sides + r.uniform(-0.02, 0.02)
        sign = 1 if k % 2 else -1
        reach = length * (0.5 * (1 - at) + 0.14) * r.uniform(0.85, 1.15)
        ang = sign * r.uniform(0.75, 1.0)
        base = np.array([at * length, np.interp(at, u, main[:, 1]), 0.0])
        v = np.linspace(0, 1, 6)
        side = base + np.stack([v * reach * math.cos(ang), v * reach * math.sin(ang) * (1 - 0.18 * v), 0.012 * length * np.sin(v * 3)], -1)
        pts = bend(side.copy())
        shoot(out, pts, needle, r, 0.0012 + 0.005 * length)
        if snow is not None and r.random() < 0.85:
            snow.append((pts, 0.0045 + 0.022 * reach))
        if reach > 0.35 * length:  # die langen Seitentriebe gabeln sich noch einmal
            for s2 in (-1, 1):
                b = side[2]
                a2 = ang + s2 * 0.7
                tw = b + np.stack([v * reach * 0.42 * math.cos(a2), v * reach * 0.42 * math.sin(a2), np.zeros(6)], -1)
                shoot(out, bend(tw.copy()), needle, r, 0.001 + 0.003 * length)
    if snow is not None:
        snow.append((bend(main.copy()), 0.006 + 0.016 * length))


def still_life():
    flame, light = hero_lantern(*LANTERN_AT, 0.42)
    for spot in FLUTES:
        flute(*spot)
    bauble(0.015, -0.2)
    twigs, r = Mesh(), np.random.default_rng(8)
    # Zweige: zwei unter Kugel und Gläsern, einer vor der Laterne, ein kleiner als Abschluss rechts
    # Zweige: ein Fächer unter Kugel und Gläsern, zwei vor der Laterne. Jeder wölbt sich leicht und liegt mit der Spitze auf.
    for (x, y), turn, length, lift in (((0.02, -0.2), -0.12, 0.3, 0.3), ((0.03, -0.17), 0.33, 0.27, 0.34), ((0.0, -0.23), -0.5, 0.22, 0.3), ((0.06, -0.12), 0.75, 0.2, 0.36),
                                       ((-0.1, -0.13), 3.25, 0.24, 0.3), ((-0.12, -0.17), 2.75, 0.19, 0.32), ((0.04, -0.26), -1.0, 0.13, 0.3)):
        sprig(moved(twigs, (x, y, float(ground(x, y)) + 0.003), turn), length, r, 0.021, 9, (lift * length - 0.004) / length ** 2, lift=lift)
    place(twigs.build("Zweige", [TWIG_GREEN, TWIG_WOOD], ())).visible_shadow = True
    return flame, light


# ---------------------------------------------------------------- Äste, die von oben ins Bild hängen
def boughs():
    """Verschneite Tannenäste dicht vor der Schlusskamera. Sie hängen von den oberen Ecken ins Bild, rahmen es
    und ziehen bei der Fahrt nach außen, das gibt Tiefe."""
    green, snow_mesh, r = Mesh(), Mesh(), np.random.default_rng(3)
    ahead = Vector((math.sin(YAW), math.cos(YAW), 0))
    right = Vector((math.cos(YAW), -math.sin(YAW), 0))
    half = 1.5 * math.tan(VFOV / 2) * WIDTH / HEIGHT  # halbe Bildbreite in 1,5 m Abstand
    top = END.z + 1.5 * math.tan(PITCH) + 1.5 * math.tan(VFOV / 2)  # Höhe des oberen Bildrands dort
    # Ansatz (rechts, vor, über dem oberen Bildrand), Richtung in Grad (0 = nach rechts), Länge, Neigung, Drehung um die Achse
    plan = [(-half - 0.25, 1.5, 0.17, 0, 0.42, 0.3, 0.6), (-half - 0.3, 1.8, 0.12, 8, 0.34, 0.2, 0.7), (half + 0.2, 1.65, 0.16, 180, 0.34, 0.36, -0.6)]
    if wide:
        plan = [(-half - 0.3, 1.5, 0.19, 0, 0.52, 0.28, 0.6), (-half - 0.12, 1.8, 0.2, 6, 0.42, 0.3, 0.7)]
    for rx, fy, dz, heading, length, tilt, roll in plan:
        pos = END + right * rx + ahead * fy
        spots = []
        pose = dict(loc=(pos.x, pos.y, top + dz), turn=math.radians(heading) - YAW, tilt=tilt, roll=roll)
        sprig(moved(green, **pose), length, r, 0.026, 11, 0.25, spots, 0.0)
        up = np.array(Matrix.Rotation(roll, 3, "X").inverted() @ Matrix.Rotation(tilt, 3, "Y").inverted() @ Vector((0, 0, 1)))
        for pts, size in spots:  # Schnee liegt als schmaler Wulst auf jedem Trieb, die Nadeln schauen seitlich hervor
            fat = 0.55 * size * (1 - 0.6 * np.linspace(0, 1, len(pts)) ** 2) * r.uniform(0.75, 1.2, len(pts))
            tube(moved(snow_mesh, **pose), pts + up * 0.4 * size, fat, 7, 0, steps=3)
    place(green.build("Äste", [TWIG_GREEN, TWIG_WOOD], ()))
    place(snow_mesh.build("Schneepolster", [SNOW], (0,)))


# ---------------------------------------------------------------- Der Ort im Tal
WALLS = [plain(f"Hauswand {i}", c, 0.9) for i, c in enumerate(((0.06, 0.036, 0.022), (0.09, 0.06, 0.04), (0.2, 0.17, 0.14), (0.045, 0.03, 0.02)))]
WINDOW = glow_material("Fenster", (1.0, 0.56, 0.2), 16)
VILLAGE = (8.0, 545.0)


def village():
    houses, windows, on = Mesh(), Mesh(), []
    r = np.random.default_rng(12)

    def house(cx, cy, w, d, h, turn, early):
        z = float(ground(cx, cy)) - 0.4
        body = moved(houses, (cx, cy, z), turn)
        box(body, (-w / 2, -d / 2, 0), (w / 2, d / 2, h), int(r.integers(0, len(WALLS))))
        rise, over = 0.5 * d * r.uniform(0.75, 1.0), 0.6
        x0, x1, y0 = -w / 2 - over, w / 2 + over, d / 2 + over
        body.add([(x0, -y0, h - 0.2), (x1, -y0, h - 0.2), (x1, 0, h + rise), (x0, 0, h + rise), (x0, y0, h - 0.2), (x1, y0, h - 0.2)], [[0, 1, 2, 3], [3, 2, 5, 4]], len(WALLS))
        body.add([(-w / 2, -d / 2, h), (-w / 2, d / 2, h), (-w / 2, 0, h + rise), (w / 2, -d / 2, h), (w / 2, d / 2, h), (w / 2, 0, h + rise)], [[0, 1, 2, 0], [3, 5, 4, 3]], 0)
        panes = moved(windows, (cx, cy, z), turn)
        floors = max(1, int(h // 2.9))
        for face in range(4):  # Fenster an allen Seiten, nicht jedes brennt
            long = w if face % 2 == 0 else d
            for fl_ in range(floors):
                for k in range(max(1, int(long // 2.6))):
                    if r.random() > 0.55:
                        continue
                    u = (k + 0.5) / max(1, int(long // 2.6)) * long - long / 2
                    zz = 1.1 + fl_ * 2.8
                    ww, hh, off = 0.5, 0.65, 0.04
                    if face == 0:
                        quad = [(u - ww, -d / 2 - off, zz), (u + ww, -d / 2 - off, zz), (u + ww, -d / 2 - off, zz + 2 * hh), (u - ww, -d / 2 - off, zz + 2 * hh)]
                    elif face == 2:
                        quad = [(u - ww, d / 2 + off, zz), (u + ww, d / 2 + off, zz), (u + ww, d / 2 + off, zz + 2 * hh), (u - ww, d / 2 + off, zz + 2 * hh)]
                    elif face == 1:
                        quad = [(w / 2 + off, u - ww, zz), (w / 2 + off, u + ww, zz), (w / 2 + off, u + ww, zz + 2 * hh), (w / 2 + off, u - ww, zz + 2 * hh)]
                    else:
                        quad = [(-w / 2 - off, u - ww, zz), (-w / 2 - off, u + ww, zz), (-w / 2 - off, u + ww, zz + 2 * hh), (-w / 2 - off, u - ww, zz + 2 * hh)]
                    panes.add(quad, [[0, 1, 2, 3]])
                    on.extend([r.uniform(0.0, 0.25) if early or r.random() < 0.45 else r.uniform(0.3, 1.0)] * 4)

    spots = []
    for _ in range(900):
        if len(spots) >= (46 if wide else 34):
            break
        ang, rad = r.uniform(0, 6.28), math.sqrt(r.random())
        cx, cy = VILLAGE[0] + math.cos(ang) * rad * (250 if wide else 105), VILLAGE[1] + math.sin(ang) * rad * 120
        if any(math.hypot(cx - a, cy - b) < 17 for a, b in spots) or math.hypot(cx - VILLAGE[0] + 12, cy - VILLAGE[1] - 18) < 16:
            continue
        spots.append((cx, cy))
        house(cx, cy, r.uniform(8, 13), r.uniform(7, 9.5), r.uniform(4.6, 7.5), r.uniform(-0.5, 0.5) + (1.57 if r.random() < 0.3 else 0), r.random() < 0.4)
    for cx, cy in ((-150, 400), (120, 385), (-70, 760), (230, 690), (-250, 620), (330, 470)):  # einzelne Höfe
        house(cx, cy, 13, 9, 5.5, r.uniform(-0.6, 0.6), True)
    # Kirche mit spitzem Turm
    kx, ky = VILLAGE[0] - 12, VILLAGE[1] + 18
    kz = float(ground(kx, ky)) - 0.4
    church = moved(houses, (kx, ky, kz), 0.25)
    box(church, (-5, -9, 0), (5, 9, 9), 2)
    church.add([(-5.6, -9.6, 8.8), (5.6, -9.6, 8.8), (5.6, 9.6, 8.8), (-5.6, 9.6, 8.8), (0, -9.6, 14.5), (0, 9.6, 14.5)], [[0, 4, 5, 3], [1, 2, 5, 4], [0, 1, 4, 0], [3, 5, 2, 3]], len(WALLS))
    box(church, (-3, -15, 0), (3, -9, 19), 2)
    church.add([(-3.5, -15.5, 19), (3.5, -15.5, 19), (3.5, -8.5, 19), (-3.5, -8.5, 19), (0, -12, 31)], [[0, 1, 4, 0], [1, 2, 4, 1], [2, 3, 4, 2], [3, 0, 4, 3]], len(WALLS))
    glow = moved(windows, (kx, ky, kz), 0.25)
    for u in (-6, -2, 2, 6):
        for sx in (-1, 1):
            glow.add([(sx * 5.05, u - 0.5, 3.2), (sx * 5.05, u + 0.5, 3.2), (sx * 5.05, u + 0.5, 6.4), (sx * 5.05, u - 0.5, 6.4)], [[0, 1, 2, 3]])
            on.extend([0.1] * 4)
    for sx, sy in ((0, -1), (1, 0), (-1, 0)):  # Schallfenster im Turm
        c = np.array((sx * 3.05, -12 + sy * 3.05, 15.0))
        w = np.array((abs(sy) * 0.7, abs(sx) * 0.7, 0))
        glow.add([c - w, c + w, c + w + (0, 0, 2.2), c - w + (0, 0, 2.2)], [[0, 1, 2, 3]])
        on.extend([0.2] * 4)
    # Straßenlaternen als Lichtpunkte
    for _ in range(26 if wide else 16):
        ang, rad = r.uniform(0, 6.28), math.sqrt(r.random())
        cx, cy = VILLAGE[0] + math.cos(ang) * rad * (230 if wide else 100), VILLAGE[1] + math.sin(ang) * rad * 115
        before = windows.count
        ball(windows, (cx, cy, float(ground(cx, cy)) + 3.2), 0.32, 0, 6)
        on.extend([r.uniform(0, 0.6)] * (windows.count - before))
    place(houses.build("Häuser", WALLS + [SNOW], (len(WALLS),)))
    wm = windows.build("Fenster", [WINDOW], ())
    wm.attributes.new("an", "FLOAT", "POINT").data.foreach_set("value", on)
    place(wm).visible_shadow = False
    # warmer Schein auf Schnee und Wänden im Ortskern
    pools = []
    for dx, dy in ((0, 0), (-45, 25), (50, -20), (10, 60), (-20, -55), (80, 45)):
        x, y = VILLAGE[0] + dx, VILLAGE[1] + dy
        pool = lamp((x, y, float(ground(x, y)) + 7), 26000, (1.0, 0.55, 0.22), 3.0, 70)
        pool.data.use_shadow = False
        pools.append(pool)
    return spots, pools


# ---------------------------------------------------------------- Wald
def forest(houses):
    firs = [fir(10, 15, 9, 7, 0, 0.8, seed=i).build(f"Tanne fern {i}", [NEEDLE, SNOW, BARK], (1, 2)) for i in range(4)]
    count, cells = 0, {}
    for _ in range(9000 if DRAFT else 60000):
        ang = rng.uniform(-0.62, 0.62) + YAW
        dist = 70 * (2700 / 70) ** rng.random()
        x, y = dist * math.sin(ang), END.y + dist * math.cos(ang)
        z = float(ground(x, y))
        open_ = noise.noise(Vector((x * 0.006, y * 0.006, 3.1)))  # Lichtungen und Wiesen
        near_village = math.hypot((x - VILLAGE[0]) / 2.3, y - VILLAGE[1])
        if near_village < 135 or (open_ < 0.02 and z < -18 and near_village < 420):
            continue
        if any(math.hypot(x - a, y - b) < 14 for a, b in houses):
            continue
        if y < 220 and z > -27:  # der Hang unter der Kuppe bleibt frei, sonst ragen Wipfel vor das Tal
            continue
        gap = 4.5 + dist * 0.0045
        c = (int(x // 30), int(y // 30))
        if any(math.hypot(x - a, y - b) < gap for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b in cells.get((c[0] + i, c[1] + j), [])):
            continue
        cells.setdefault(c, []).append((x, y))
        size = rng.uniform(0.9, 1.7)
        place(random.choice(firs), (x, y, z - 0.3), (0, 0, rng.uniform(0, 6.28)), (size * 0.85, size * 0.85, size * rng.uniform(0.95, 1.25)))
        count += 1
    print("Tannen:", count)


# ---------------------------------------------------------------- Himmel, Licht, Dunst, Schnee
def sky_and_light():
    world = bpy.data.worlds.new("Mitternacht")
    scene.world = world
    world.use_nodes = True
    wn, wl = world.node_tree.nodes, world.node_tree.links
    tc, sp = wn.new("ShaderNodeTexCoord"), wn.new("ShaderNodeSeparateXYZ")
    wl.new(tc.outputs["Generated"], sp.inputs[0])
    night = wn.new("ShaderNodeValToRGB")
    night.color_ramp.elements[0].position, night.color_ramp.elements[0].color = 0.0, (0.05, 0.1, 0.27, 1)
    night.color_ramp.elements[1].position, night.color_ramp.elements[1].color = 0.3, (0.004, 0.012, 0.05, 1)
    for pos, col in ((0.035, (0.03, 0.066, 0.2, 1)), (0.11, (0.012, 0.03, 0.105, 1)), (0.2, (0.006, 0.017, 0.066, 1))):
        night.color_ramp.elements.new(pos).color = col
    wl.new(sp.outputs["Z"], night.inputs[0])
    wl.new(night.outputs[0], wn["Background"].inputs[0])
    wn["Background"].inputs[1].default_value = 0.2

    stars = Mesh()
    for _ in range(230):
        way = toward(rng.uniform(-30, 30), rng.uniform(1.5, 22))
        ball(stars, END + way * 2600, 0.45 + 1.3 * rng.random() ** 5, 0, 5)
    place(stars.build("Sterne", [plain("Stern", (0.85, 0.9, 1.0), 1, 0, 5)], (0,))).visible_shadow = False

    def sun(name, color, energy, way, angle=0.03, shadow=True):
        data = bpy.data.lights.new(name, "SUN")
        data.color, data.angle, data.energy, data.use_shadow = color, angle, energy, shadow
        ob = bpy.data.objects.new(name, data)
        ob.rotation_euler = (-Vector(way)).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(ob)
        return data

    # Mondlicht von hinten links als Kante an Glas, Kugel und Schnee, dazu ein schwaches Himmelslicht von vorn
    moon = sun("Mondlicht", (0.55, 0.7, 1.0), 0.5, toward(-38, 24) * 1.0)
    moon.volume_factor = 0.3
    sun("Himmelslicht", (0.4, 0.55, 1.0), 0.09, (0.25, -1, 0.7), 0.5, False)
    flash = sun("Widerschein", (1, 1, 1), 0.0, toward(2, 9), 0.1)
    flash.volume_factor = 0.06

    fog = Mesh()
    fog.add(np.array([(x, y, z) for x in (-2600, 2600) for y in (-12, 3300) for z in (-40, 260)], float), CUBE)
    mat = bpy.data.materials.new("Dunst")
    mat.use_nodes = True
    gn, gl = mat.node_tree.nodes, mat.node_tree.links
    gn.clear()
    gout, vol, geo, sep, layer = (gn.new(k) for k in ("ShaderNodeOutputMaterial", "ShaderNodeVolumePrincipled", "ShaderNodeNewGeometry", "ShaderNodeSeparateXYZ", "ShaderNodeMapRange"))
    gl.new(vol.outputs[0], gout.inputs["Volume"])
    vol.inputs["Color"].default_value = (0.7, 0.8, 1.0, 1)
    vol.inputs["Anisotropy"].default_value = 0.5
    gl.new(geo.outputs["Position"], sep.inputs[0])
    layer.interpolation_type = "SMOOTHERSTEP"
    layer.inputs["From Min"].default_value, layer.inputs["From Max"].default_value = 6, -34
    layer.inputs["To Min"].default_value, layer.inputs["To Max"].default_value = 0.00012, 0.0011
    gl.new(sep.outputs["Z"], layer.inputs[0])
    gl.new(layer.outputs[0], vol.inputs["Density"])
    place(fog.build("Dunst", [mat])).display_type = "WIRE"
    return flash


def softbox(name, loc, target, size, energy, color, diffuse=0.2):
    """Unsichtbares Flächenlicht: Es zeichnet breite Spiegelungen auf Kugel, Glas und Messing, beleuchtet aber kaum."""
    data = bpy.data.lights.new(name, "AREA")
    data.shape, data.size, data.size_y = "RECTANGLE", size[0], size[1]
    data.energy, data.color, data.diffuse_factor, data.use_shadow = energy, color, diffuse, False
    ob = bpy.data.objects.new(name, data)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(ob)
    return data


FALL = [  # Schneeflocken in drei Tiefen: Bereich (x, y, z), Anzahl, Größe, Fallweg je Schleife in Metern
    ((-0.9, 0.9), (-3.1, -0.4), (-0.1, 1.3), 30, (0.0014, 0.003), 2.4),
    ((-5, 5), (-0.4, 30), (-2, 9), 300, (0.0035, 0.008), 3.0),
    ((-90, 90), (30, 330), (-34, 95), 800, (0.02, 0.05), 3.6),
]


def snowfall():
    """Jede Schicht wiederholt sich in der Höhe genau nach ihrem Fallweg je Schleife: So geht die Schleife nahtlos auf."""
    mat, n, l, bsdf = material("Flocke")
    bsdf.inputs["Base Color"].default_value = bsdf.inputs["Emission Color"].default_value = (0.85, 0.9, 1, 1)
    bsdf.inputs["Emission Strength"].default_value = 0.22
    seen = n.new("ShaderNodeValue")
    seen.name = "Sicht"
    l.new(seen.outputs[0], bsdf.inputs["Alpha"])
    speck = Mesh()
    ball(speck, (0, 0, 0), 1, 0, 6)
    layers = []
    for (x0, x1), (y0, y1), (z0, z1), count, (s0, s1), drop in FALL:
        tiles = int(math.ceil((z1 - z0) / drop)) + 5  # vier Fallwege Vorrat nach oben: So weit sinkt die Schicht bis zum Ende der Schleife
        base = np.stack([rng.uniform(x0, x1, count), rng.uniform(y0, y1, count), rng.uniform(0, drop, count)], -1)
        pts = np.concatenate([base + (0, 0, z0 + k * drop) for k in range(tiles)])
        size = np.tile(rng.uniform(s0, s1, count), tiles)
        m = Mesh()
        m.add((speck.v[0][None] * size[:, None, None] + pts[:, None]).reshape(-1, 3), (np.array(speck.f)[None] + (np.arange(len(pts)) * len(speck.v[0]))[:, None, None]).reshape(-1, 4))
        ob = place(m.build("Flocken", [mat], (0,)))
        ob.visible_shadow = False
        layers.append((ob, drop))
    return layers, seen.outputs[0]


# ---------------------------------------------------------------- Feuerwerk
FAR = 760.0  # Entfernung des Feuerwerks von der Schlusskamera in Metern, es steht hinter dem Ort
GOLD_FIRE, CHAMPAGNE_FIRE, ROSE_FIRE = (1.0, 0.56, 0.16), (0.86, 0.72, 0.5), (1.0, 0.5, 0.36)


def fireworks():
    """Orte als Blickwinkel von der Schlusskamera aus: Richtung, Höhe über dem Horizont und Halbmesser in Grad."""
    fw = Feuerwerk(seed=9, strength=4.5, thick=1.5 * VFOV / HEIGHT * FAR)  # Leuchtspuren 3 Pixel breit, bei der langen Brennweite sind das 25 cm
    # Bild, Art, Farbe, Richtung, Höhe, Halbmesser, Wiederholung, Rakete
    show = [
        (BURST, "chrysantheme", GOLD_FIRE, 0.3, 7.0, 3.1, 0, True), (BURST, "paeonie", CHAMPAGNE_FIRE, 0.3, 7.0, 1.25, 0, False),
        (148, "paeonie", CHAMPAGNE_FIRE, -3.4, 9.7, 1.6, 0, True), (158, "paeonie", GOLD_FIRE, 3.7, 5.2, 1.8, 0, True),
        (168, "paeonie", ROSE_FIRE, -2.7, 4.0, 1.3, 0, False), (178, "knistern", CHAMPAGNE_FIRE, 2.7, 10.7, 1.5, 0, False),
    ]
    if STATUS:
        # Während die Schrift steht (Höhe 7,5 bis 11,6 Grad, Richtung bis 4,8 Grad), rahmt das Feuerwerk sie nur ein
        show += [
            (188, "paeonie", GOLD_FIRE, -5.3, 4.6, 1.7, 0, True), (198, "chrysantheme", CHAMPAGNE_FIRE, 5.2, 4.0, 1.9, 0, True),
            (208, "ring", GOLD_FIRE, -0.4, 3.3, 1.5, 0, False), (218, "paeonie", ROSE_FIRE, 6.2, 9.8, 1.0, 0, False),
            (228, "paeonie", GOLD_FIRE, -6.2, 10.2, 1.0, 0, False), (238, "weide", GOLD_FIRE, 0.5, 4.7, 2.2, 0, False),
            (ENCORE, "paeonie", GOLD_FIRE, 0.7, 10.7, 1.45, 0, False), (ENCORE, "paeonie", CHAMPAGNE_FIRE, 0.7, 10.7, 0.6, 0, False),
        ]
    elif wide:
        # Alles ab Bild 208 wiederholt sich alle 120 Bilder (Schleife) und bleibt links der Mitte, rechts steht der Gruß
        show = [(at, kind, color, az * 1.7 - 5.0, el * 0.95, size * 1.35, period, rocket) for at, kind, color, az, el, size, period, rocket in show]
        show += [
            (188, "paeonie", GOLD_FIRE, -14.0, 5.5, 2.8, 0, True), (198, "chrysantheme", CHAMPAGNE_FIRE, 1.0, 9.3, 3.2, 0, True),
            (228, "paeonie", ROSE_FIRE, -15.5, 9.0, 2.4, LOOP, False), (248, "ring", GOLD_FIRE, -1.5, 5.2, 2.5, LOOP, False),
            (268, "paeonie", CHAMPAGNE_FIRE, -10.0, 10.3, 2.7, LOOP, True), (278, "knistern", CHAMPAGNE_FIRE, -2.5, 10.2, 2.4, LOOP, False),
            (288, "weide", GOLD_FIRE, -7.0, 7.4, 4.2, LOOP, True), (288, "chrysantheme", CHAMPAGNE_FIRE, -7.0, 7.4, 1.8, LOOP, False),
            (308, "paeonie", GOLD_FIRE, -15.0, 4.4, 2.2, LOOP, False), (208, "paeonie", CHAMPAGNE_FIRE, 0.5, 8.6, 1.9, LOOP, False),
        ]
    else:
        # Hochformat: Der Gruß belegt die oberen 43 %, was sich wiederholt, bleibt deshalb tief über dem Ort
        show += [
            (188, "paeonie", GOLD_FIRE, -5.3, 8.6, 1.9, 0, True), (198, "chrysantheme", CHAMPAGNE_FIRE, 4.6, 9.4, 2.2, 0, True),
            (228, "paeonie", ROSE_FIRE, -3.6, 2.5, 1.3, LOOP, False), (248, "ring", GOLD_FIRE, 3.5, 2.8, 1.4, LOOP, False),
            (268, "paeonie", CHAMPAGNE_FIRE, -1.2, 3.4, 1.4, LOOP, True), (278, "knistern", CHAMPAGNE_FIRE, 4.4, 2.0, 1.2, LOOP, False),
            (288, "weide", GOLD_FIRE, 0.3, 3.1, 2.0, LOOP, True), (288, "chrysantheme", CHAMPAGNE_FIRE, 0.3, 3.1, 0.9, LOOP, False),
            (308, "paeonie", GOLD_FIRE, -4.6, 2.0, 1.2, LOOP, False), (208, "paeonie", CHAMPAGNE_FIRE, 2.2, 3.6, 1.1, LOOP, False),
        ]
    for at, kind, color, az, el, size, period, rocket in show:
        center = np.array(END + toward(az, el, FAR))
        pad = (center[0] + rng.uniform(-8, 8), center[1] + rng.uniform(-10, 10), float(ground(center[0], center[1])) + 4) if rocket else None
        fw.shell(kind, color, center, FAR * math.tan(math.radians(size)), at, period, first=at if period else None, launch=pad, rise=BURST - ROCKET)
    fw.build()
    return fw


# ---------------------------------------------------------------- Ausgabe
def render_film(exposure, fog_end, name, dof=None, rays=True, deep=False):
    """Wie render() in bausteine.py, dazu Spiegelungen, Lichtbrechung und Schärfentiefe für das Stillleben."""
    scene.render.engine = "BLENDER_EEVEE"
    ee = scene.eevee
    ee.taa_render_samples = opt.samples
    ee.volumetric_tile_size = "4"
    ee.volumetric_samples = 96
    ee.volumetric_end = fog_end
    ee.volumetric_start = 0.3
    ee.volumetric_sample_distribution = 0.8
    ee.use_volume_custom_range = True
    ee.use_volumetric_shadows = False
    ee.use_shadows = True
    ee.shadow_resolution_scale = 1.0
    ee.shadow_pool_size = "1024"
    ee.shadow_ray_count, ee.shadow_step_count = 1, 6
    ee.use_raytracing = rays
    if rays:
        ee.ray_tracing_method = "SCREEN"
        ee.ray_tracing_options.resolution_scale = "1"
        ee.ray_tracing_options.trace_max_roughness = 0.4
        ee.ray_tracing_options.screen_trace_quality = 0.6
    ee.use_fast_gi = True
    if dof:
        ee.bokeh_max_size = 60
        ee.bokeh_threshold = 0.6
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.35
    ee.motion_blur_steps = 1
    scene.render.fps = FPS
    scene.render.resolution_x, scene.render.resolution_y = WIDTH, HEIGHT
    scene.render.resolution_percentage = opt.scale
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - High Contrast"
    scene.view_settings.exposure = exposure
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.compression = 15
    if deep:
        scene.render.image_settings.color_depth = "16"

    comp = bpy.data.node_groups.new("Schein", "CompositorNodeTree")
    scene.compositing_node_group = comp
    comp.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    layers, glare, cout = comp.nodes.new("CompositorNodeRLayers"), comp.nodes.new("CompositorNodeGlare"), comp.nodes.new("NodeGroupOutput")
    glare.inputs["Type"].default_value = "Bloom"
    glare.inputs["Threshold"].default_value = 1.0
    glare.inputs["Strength"].default_value = 0.6
    glare.inputs["Size"].default_value = 0.5
    comp.links.new(layers.outputs["Image"], glare.inputs["Image"])
    comp.links.new(glare.outputs["Image"], cout.inputs[0])

    frames = [int(x) for x in opt.frames.split(",")] if opt.frames else range(opt.range[0], opt.range[1] + 1)
    for f in frames:
        scene.frame_set(f)
        scene.render.filepath = f"{opt.out}/{name}_{f:04d}.png"
        bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------- Ebenen im Format status: Schrift und Rahmen
# Beide liegen flach vor einer Kamera ohne Perspektive. Eine Einheit ist ein Pixel, y zeigt nach oben.
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schrift", "miama.otf")  # Miama Nueva, SIL Open Font License
LINES = [("Frohes neues", 0.162, WRITE, WRITE + 30), ("Jahr!", 0.252, WRITE + 33, WRITTEN)]  # Text, Grundlinie (Anteil der Höhe von oben), Schreibzeit
TEXT_WIDTH = 0.74  # Breite der ersten Zeile als Anteil der Bildbreite
SLANT = 0.32  # Neigung der Schrift: so weit eilt der Funke oben voraus
BOX = (0.09, 0.305, 0.91, 0.556)  # Nachrichtenfläche: links, oben, rechts, unten als Anteil des Bilds
CORNER = 0.085  # Eckenradius als Anteil der Bildbreite
LIGHT_GOLD, DEEP_GOLD = (1.0, 0.72, 0.36), (1.0, 0.5, 0.13)


_scale = []


def greeting(bold=0.0035):
    """Die Zeilen des Grußes als Netze in Pixeln: je Zeile Punkte, Dreiecke, Schreibzeit je Punkt und Grundlinie.
    bold macht die Striche kräftiger (in Geviert), der Maßstab bleibt der des ersten Aufrufs."""
    font = bpy.data.fonts.load(FONT, check_existing=True)
    lines, scale = [], _scale[0] if _scale else None
    for body, base, t0, t1 in LINES:
        cu = bpy.data.curves.new("Zeile", "FONT")
        cu.body, cu.font, cu.align_x, cu.resolution_u, cu.offset = body, font, "CENTER", 16, bold
        ob = bpy.data.objects.new("Zeile", cu)
        scene.collection.objects.link(ob)
        bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(ob)
        me.calc_loop_triangles()
        co = np.array([v.co[:2] for v in me.vertices], float)
        tris = np.array([t.vertices[:] for t in me.loop_triangles])
        if scale is None:
            scale = TEXT_WIDTH * WIDTH / (co[:, 0].max() - co[:, 0].min())
            _scale.append(scale)
        co *= scale
        y = HEIGHT * (1 - base)
        co += (WIDTH / 2 - (co[:, 0].max() + co[:, 0].min()) / 2, y)
        lean = co[:, 0] - SLANT * (co[:, 1] - y)
        when = t0 + (lean - lean.min()) / (lean.max() - lean.min()) * (t1 - t0)
        lines.append((co, tris, when, y))
    return lines


def text_material(color, strength):
    """Leuchtschrift. Je Punkt: t = Bild, in dem der Funke hier schreibt, r = Abstand von der Bildmitte (0 bis 1).
    Sie erscheint hinter dem Funken, glüht dort kurz nach, steht ruhig und zerfällt ab DISSOLVE von der Mitte nach außen."""
    mat = bpy.data.materials.new("Leuchtschrift")
    mat.use_nodes = True
    n, l = mat.node_tree.nodes, mat.node_tree.links
    n.clear()

    def calc(op, a, b=None, c=None):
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

    def ramp(value, lo, hi):
        node = n.new("ShaderNodeMapRange")
        node.interpolation_type = "SMOOTHSTEP"
        for socket, v in ((node.inputs[0], value), (node.inputs["From Min"], lo), (node.inputs["From Max"], hi)):
            if isinstance(v, (int, float)):
                socket.default_value = v
            else:
                l.new(v, socket)
        return node.outputs[0]

    def attribute(name):
        node = n.new("ShaderNodeAttribute")
        node.attribute_name = name
        return node.outputs["Fac"]

    frame = n.new("ShaderNodeValue")
    frame.name = "Bild"
    since = calc("SUBTRACT", frame.outputs[0], attribute("t"))
    shown = ramp(since, 0.0, 2.5)
    hot = calc("MULTIPLY", calc("SUBTRACT", 1.0, ramp(since, 0.0, 12.0)), 2.2)  # frisch geschrieben glüht die Linie nach
    # ein Schimmer wandert einmal über die fertige Schrift
    sweep = calc("SUBTRACT", calc("MULTIPLY", calc("SUBTRACT", frame.outputs[0], WRITTEN + 4.0), 0.03), attribute("r2"))
    shimmer = calc("MULTIPLY", calc("SUBTRACT", 1.0, ramp(calc("ABSOLUTE", sweep), 0.0, 0.16)), 0.9)
    geo, tex = n.new("ShaderNodeNewGeometry"), n.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value = 0.045, 2.0
    l.new(geo.outputs["Position"], tex.inputs["Vector"])
    grain = ramp(tex.outputs["Fac"], 0.3, 0.7)
    order = calc("MULTIPLY_ADD", grain, 0.28, calc("MULTIPLY", attribute("r"), 0.72))
    gone = calc("DIVIDE", calc("SUBTRACT", frame.outputs[0], float(DISSOLVE)), 36.0)
    keep = ramp(order, calc("SUBTRACT", gone, 0.07), gone)
    edge = calc("MULTIPLY", calc("SUBTRACT", 1.0, ramp(order, gone, calc("ADD", gone, 0.12))), calc("GREATER_THAN", gone, 0.0))
    light = calc("MULTIPLY", calc("MULTIPLY", shown, keep), calc("ADD", calc("ADD", 1.0, hot), calc("ADD", shimmer, calc("MULTIPLY", edge, 2.6))))
    emit, out = n.new("ShaderNodeEmission"), n.new("ShaderNodeOutputMaterial")
    emit.inputs["Color"].default_value = (*color, 1)
    l.new(calc("MULTIPLY", light, strength), emit.inputs["Strength"])
    l.new(emit.outputs[0], out.inputs["Surface"])
    return mat


def frame_material(strength):
    """Goldstaub des Rahmens. Je Punkt: an = Bild, in dem er aufleuchtet, hell = Helligkeit, zufall für das Glimmen."""
    mat = bpy.data.materials.new("Rahmenlicht")
    mat.use_nodes = True
    n, l = mat.node_tree.nodes, mat.node_tree.links
    n.clear()

    def calc(op, a, b=None, c=None):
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

    def attribute(name):
        node = n.new("ShaderNodeAttribute")
        node.attribute_name = name
        return node.outputs["Fac"]

    def ramp(value, lo, hi):
        node = n.new("ShaderNodeMapRange")
        node.interpolation_type = "SMOOTHSTEP"
        node.inputs["From Min"].default_value, node.inputs["From Max"].default_value = lo, hi
        l.new(value, node.inputs[0])
        return node.outputs[0]

    frame = n.new("ShaderNodeValue")
    frame.name = "Bild"
    since = calc("SUBTRACT", frame.outputs[0], attribute("an"))
    on = ramp(since, 0.0, 10.0)
    flash = calc("MULTIPLY_ADD", calc("SUBTRACT", 1.0, ramp(since, 0.0, 30.0)), 2.0, 1.0)  # beim Eintreffen des Staubs heller
    glim = calc("MULTIPLY_ADD", calc("SINE", calc("MULTIPLY_ADD", frame.outputs[0], 0.17, calc("MULTIPLY", attribute("zufall"), 50.0))), calc("MULTIPLY", attribute("zufall"), 0.3), 1.0)
    light = calc("MULTIPLY", calc("MULTIPLY", on, flash), calc("MULTIPLY", glim, attribute("hell")))
    emit, out = n.new("ShaderNodeEmission"), n.new("ShaderNodeOutputMaterial")
    emit.inputs["Color"].default_value = (*DEEP_GOLD, 1)
    l.new(calc("MULTIPLY", light, strength), emit.inputs["Strength"])
    l.new(emit.outputs[0], out.inputs["Surface"])
    return mat


def outline(s):
    """Punkte auf dem Rahmen der Nachrichtenfläche mit Laufrichtung und Außennormale. s läuft von der Mitte der
    Oberkante (0) rechts herum bis zur Mitte der Unterkante (0,5), links herum mit negativem Vorzeichen."""
    s = np.asarray(s, float)
    x0, x1, yt, yb, R = BOX[0] * WIDTH, BOX[2] * WIDTH, HEIGHT * (1 - BOX[1]), HEIGHT * (1 - BOX[3]), CORNER * WIDTH
    a, side, arc = (x1 - x0) / 2 - R, yt - yb - 2 * R, math.pi * R / 2
    d = np.abs(s) / 0.5 * (2 * a + side + 2 * arc)
    cx = (x0 + x1) / 2
    p, t = np.zeros((len(s), 2)), np.zeros((len(s), 2))
    for k, dk in enumerate(d):
        if dk < a:
            p[k], t[k] = (cx + dk, yt), (1, 0)
        elif dk < a + arc:
            w = (dk - a) / R
            p[k], t[k] = (x1 - R + R * math.sin(w), yt - R + R * math.cos(w)), (math.cos(w), -math.sin(w))
        elif dk < a + arc + side:
            p[k], t[k] = (x1, yt - R - (dk - a - arc)), (0, -1)
        elif dk < a + 2 * arc + side:
            w = (dk - a - arc - side) / R
            p[k], t[k] = (x1 - R + R * math.cos(w), yb + R - R * math.sin(w)), (-math.sin(w), -math.cos(w))
        else:
            p[k], t[k] = (cx + a - (dk - a - 2 * arc - side), yb), (-1, 0)
    normal = np.stack([-t[:, 1], t[:, 0]], -1)  # links der Laufrichtung, auf der rechten Hälfte also außen
    left = s < 0
    p[left, 0], t[left, 0], normal[left, 0] = 2 * cx - p[left, 0], -t[left, 0], -normal[left, 0]
    return p, t, normal


def frame_time(s):
    """Der Rahmen leuchtet von der Mitte oben nach beiden Seiten hinunter auf."""
    return FRAME_ON + (FRAME_DONE - 12 - FRAME_ON) * np.abs(s) / 0.5


def flat(points):
    points = np.asarray(points, float)
    return np.concatenate([points, np.zeros((*points.shape[:-1], 1))], -1)


def text_layer():
    """Die Grußschrift: Ein Funke löst sich aus dem Feuerwerk, schreibt beide Zeilen und sprüht dabei."""
    lines = greeting()
    width = max(np.abs(co[:, 0] - WIDTH / 2).max() for co, *_ in lines)
    # hinten liegt dieselbe Schrift eine Spur kräftiger in tiefem Gold: Sie bleibt als feine Lichtkante um den hellen Strich stehen
    for outline_, color, depth, power in ((greeting(0.0085), DEEP_GOLD, -1.0, 1.15), (lines, LIGHT_GOLD, 0.0, 1.3)):
        mat = text_material(color, power)
        for co, tris, when, y in outline_:
            m = Mesh()
            m.add(flat(co) + (0, 0, depth), tris)
            me = m.build("Gruß", [mat], ())
            me.attributes.new("t", "FLOAT", "POINT").data.foreach_set("value", when)
            me.attributes.new("r", "FLOAT", "POINT").data.foreach_set("value", np.abs(co[:, 0] - WIDTH / 2) / width)
            me.attributes.new("r2", "FLOAT", "POINT").data.foreach_set("value", (co[:, 0] - WIDTH / 2 + width) / (2 * width))
            place(me)
        materials.append(mat)

    # Weg des Funkens: je Zeile dem Schwerpunkt der Buchstaben nach
    tracks = []
    for co, tris, when, y in lines:
        lean = co[:, 0] - SLANT * (co[:, 1] - y)
        edges = np.linspace(lean.min(), lean.max(), 70)
        mid = 0.5 * (edges[:-1] + edges[1:])
        high = np.array([co[(lean >= a) & (lean <= b), 1].mean() if ((lean >= a) & (lean <= b)).any() else np.nan for a, b in zip(edges[:-1], edges[1:])])
        high = np.interp(mid, mid[~np.isnan(high)], high[~np.isnan(high)])
        high = np.convolve(np.pad(high, 2, mode="edge"), np.ones(5) / 5, "valid")
        tracks.append((when.min(), when.max(), mid, high, y))

    def pen(f):
        """Ort des Funkens im Bild f, None wenn er nicht zu sehen ist."""
        first, last = tracks[0], tracks[-1]
        start = np.array((first[2][0] + SLANT * (first[3][0] - first[4]), first[3][0]))
        source = np.array((WIDTH * 0.52, HEIGHT * (1 - 0.3)))  # hier stand die große goldene Blüte
        if WRITE - 20 <= f < WRITE:  # er steigt in einem Bogen aus dem Feuerwerk auf
            u = (f - WRITE + 20) / 20
            e = u * u * (3 - 2 * u)
            return source + (start - source) * e + np.array((-90.0, 60.0)) * math.sin(math.pi * e)
        for i, (t0, t1, mid, high, y) in enumerate(tracks):
            if t0 <= f <= t1:
                lean = np.interp((f - t0) / (t1 - t0), np.linspace(0, 1, len(mid)), mid)
                yy = float(np.interp(lean, mid, high)) + 9 * math.sin(f * 2.1)
                return np.array((lean + SLANT * (yy - y), yy))
            if i + 1 < len(tracks) and t1 < f < tracks[i + 1][0]:  # Sprung zur nächsten Zeile
                nxt = tracks[i + 1]
                a = np.array((mid[-1] + SLANT * (high[-1] - y), high[-1]))
                b = np.array((nxt[2][0] + SLANT * (nxt[3][0] - nxt[4]), nxt[3][0]))
                u = (f - t1) / (nxt[0] - t1)
                return a + (b - a) * u + np.array((0.0, 40.0)) * math.sin(math.pi * u)
        if last[1] < f <= last[1] + 10:  # nach dem Ausrufezeichen zieht er nach oben weg und verlischt
            u = (f - last[1]) / 10
            end = np.array((last[2][-1] + SLANT * (last[3][-1] - last[4]), last[3][-1]))
            return end + np.array((70.0, 130.0)) * u
        return None

    spark = Mesh()
    ball(spark, (0, 0, 0), 1, 0, 12)
    tip = place(spark.build("Funke", [plain("Funke", (1.0, 0.86, 0.6), 1, 0, 60)], (0,)), (0, 0, 4))
    sparks = Feuerwerk(seed=4, strength=5.0, thick=1.15, name="Schreibfunken")
    r = np.random.default_rng(4)
    for f in np.arange(WRITE - 20, LINES[-1][3] + 10, 0.25):
        at = pen(float(f))
        nxt = pen(float(f) + 0.25)
        if at is None or nxt is None:
            continue
        life = r.uniform(12, 30)
        tau = np.linspace(0, life, 7)[:, None]
        v = (at - nxt) * r.uniform(0.0, 0.25) + r.normal(0, 1.5, 2) + (0, 0.4)
        path = at + v * tau + np.array((0, -0.055)) * tau ** 2
        sparks.trails(flat(path)[None] + (0, 0, 2), LIGHT_GOLD if r.random() < 0.5 else DEEP_GOLD, float(f), life, tail=0.4, bright=0.9, glitter=0.8)
    end = pen(LINES[-1][3])
    for _ in range(46):  # ein kleiner Funkenkranz zum Ausrufezeichen
        life, ang = r.uniform(16, 34), r.uniform(0, 6.28)
        tau = np.linspace(0, life, 8)[:, None]
        v = np.array((math.cos(ang), math.sin(ang))) * r.uniform(1.5, 5.5)
        path = end + v * tau * np.exp(-tau / 26) + np.array((0, -0.05)) * tau ** 2
        sparks.trails(flat(path)[None] + (0, 0, 2), DEEP_GOLD, LINES[-1][3] + r.uniform(0, 3), life, tail=0.35, bright=1.0, glitter=0.8)
    sparks.build()

    def animate(f):
        at = pen(f)
        size = 0.0 if at is None else 4.5 * (1 - 0.8 * float(smooth(LINES[-1][3], LINES[-1][3] + 10, f))) * (1 + 0.25 * math.sin(f * 1.9))
        tip.location = (0, 0, 4) if at is None else (at[0], at[1], 4)
        tip.scale = (max(size, 0.001),) * 3
        key(tip, "location", f), key(tip, "scale", f)
        sparks.animate(f)

    return animate


def text_points(count, r):
    """Zufällige Punkte auf der Schrift, gleichmäßig über ihre Fläche verteilt."""
    pts = []
    lines = greeting()
    areas = []
    for co, tris, when, y in lines:
        a, b, c = co[tris[:, 0]], co[tris[:, 1]], co[tris[:, 2]]
        areas.append(0.5 * np.abs((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])))
    total = sum(a.sum() for a in areas)
    for (co, tris, when, y), area in zip(lines, areas):
        pick = r.choice(len(tris), int(round(count * area.sum() / total)), p=area / area.sum())
        u, v = r.random(len(pick)), r.random(len(pick))
        flip = u + v > 1
        u[flip], v[flip] = 1 - u[flip], 1 - v[flip]
        a, b, c = co[tris[pick, 0]], co[tris[pick, 1]], co[tris[pick, 2]]
        pts.append(a + (b - a) * u[:, None] + (c - a) * v[:, None])
    return np.concatenate(pts)


def frame_layer():
    """Der Rahmen der Nachrichtenfläche: Die Schrift zerfällt zu Goldstaub, er sinkt herab, läuft in den Rahmen ein
    und zeichnet ihn von der Mitte oben nach beiden Seiten. Den dunklen Schleier darin legt funkelstart-ebenen.py dazu."""
    r = np.random.default_rng(6)
    mat = frame_material(1.0)
    materials.append(mat)
    line, on, bright, chance = Mesh(), [], [], []
    s = np.linspace(-0.5, 0.5, 721)
    p, t, nrm = outline(s)
    before = line.count
    tube(line, flat(p), np.full(len(s), 1.1), 6)
    count = (line.count - before) // len(s)
    on += list(np.repeat(frame_time(s), count))
    # die Linie selbst ist zart und nicht überall gleich hell, damit sie gezeichnet wirkt und nicht wie ein Kasten
    wave = 0.55 + 0.3 * np.sin(s * 37 + 1) * np.sin(s * 13) + 0.25 * np.abs(s) / 0.5
    bright += list(np.repeat(1.5 * np.clip(wave, 0.25, 1.1), count))
    chance += list(np.repeat(r.random(len(s)) * 0.3, count))
    for _ in range(1100):  # feiner Staub rings um die Linie, nach unten hin dichter, als hätte er sich gesetzt
        sk = float(np.sign(r.uniform(-1, 1)) * 0.5 * r.random() ** 0.7)
        pk, tk, nk = outline([sk])
        at = pk[0] + nk[0] * r.normal(0, 5.5) + tk[0] * r.normal(0, 3)
        before = line.count
        ball(line, (at[0], at[1], 1.0), r.uniform(0.6, 1.9) * (1.7 if r.random() < 0.05 else 1.0), 0, 6)
        on += [float(frame_time(sk)) + r.uniform(0, 10)] * (line.count - before)
        bright += [r.uniform(0.8, 4.5)] * (line.count - before)
        chance += [r.random()] * (line.count - before)
    me = line.build("Rahmen", [mat], ())
    for name, values in (("an", on), ("hell", bright), ("zufall", chance)):
        me.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", values)
    place(me)

    dust = Feuerwerk(seed=6, strength=2.6, thick=1.0, name="Goldstaub")
    start = text_points(1000, r)
    width = np.abs(start[:, 0] - WIDTH / 2).max()
    rank = (start[:, 0] - WIDTH / 2) / width
    tau = np.linspace(0, 1, 26)
    arrive = 0.72  # Anteil der Brenndauer, nach dem der Staub den Rahmen erreicht; danach läuft er ein Stück mit
    for k in range(len(start)):
        born = DISSOLVE + 30 * abs(rank[k]) + r.uniform(0, 7)
        if r.random() < 0.26:  # ein Teil rieselt nur herab und verglimmt
            life = r.uniform(40, 80)
            fall = np.array((r.uniform(-70, 70), -r.uniform(120, 380)))
            path = start[k] + fall * (tau ** 1.5)[:, None] + np.array((18.0, 0)) * np.sin(tau * r.uniform(3, 7) + r.uniform(0, 6))[:, None] * tau[:, None]
            dust.trails(flat(path)[None], DEEP_GOLD, born, life, tail=0.07, bright=0.55, glitter=0.9, thick=0.9)
            continue
        sk = float(np.clip(0.5 * np.sign(rank[k]) * abs(rank[k]) ** 0.75 + r.normal(0, 0.02), -0.5, 0.5))
        pk, tk, nk = outline([sk])
        when = float(frame_time(sk))
        when += r.uniform(-6, 6)
        life = (when - born) / arrive
        if life < 30:
            life, born = 30.0, when - 30 * arrive
        c0 = start[k]
        c1 = c0 + np.array((r.uniform(-50, 50), r.uniform(20, 80)))
        c2 = pk[0] + nk[0] * r.uniform(50, 170) - tk[0] * r.uniform(60, 170)
        e = (np.clip(tau / arrive, 0, 1) ** 1.5)[:, None]
        way = (1 - e) ** 3 * c0 + 3 * (1 - e) ** 2 * e * c1 + 3 * (1 - e) * e ** 2 * c2 + e ** 3 * pk[0]
        run = np.clip((tau - arrive) / (1 - arrive), 0, 1)
        along, _, _ = outline(np.clip(sk + np.sign(sk if sk else 1) * run * r.uniform(0.03, 0.07), -0.5, 0.5))
        path = np.where((tau <= arrive)[:, None], way, along)
        dust.trails(flat(path)[None], LIGHT_GOLD if r.random() < 0.35 else DEEP_GOLD, born, life, tail=0.09, bright=r.uniform(0.25, 0.7), glitter=0.6)
    # Zum Ausklang schweben ein paar Funken der letzten Blüte herab, sie verlöschen über dem Rahmen
    centre = np.array((WIDTH * (0.5 + 0.7 / math.degrees(VFOV) * HEIGHT / WIDTH), HEIGHT * (1 - HORIZON + 10.7 / math.degrees(VFOV))))
    for _ in range(34):
        life = r.uniform(55, 95)
        at = centre + r.normal(0, 70, 2)
        path = at + np.array((r.uniform(-30, 30), -r.uniform(90, 230))) * (tau ** 1.3)[:, None] + np.array((14.0, 0)) * np.sin(tau * r.uniform(3, 6) + r.uniform(0, 6))[:, None]
        path[:, 1] = np.maximum(path[:, 1], HEIGHT * (1 - BOX[1]) + 30)
        dust.trails(flat(path)[None], DEEP_GOLD, ENCORE + r.uniform(18, 48), life, tail=0.06, bright=0.5, glitter=0.9, thick=0.9)
    dust.build()
    # funkelstart-ebenen.py legt den Schleier der Nachrichtenfläche dazu und braucht dafür die Maße
    with open(os.path.join(opt.out, "status-rahmen.json"), "w") as note:
        json.dump(dict(width=WIDTH, height=HEIGHT, frames=LAST, fps=FPS, box=BOX, corner=CORNER, veil=[0.027, 0.082, 0.169], veil_alpha=0.76,
                       veil_on=FRAME_ON - 6, veil_done=FRAME_DONE, text_still=WRITTEN + 28), note)
    return dust.animate


# ================================================================ Das Bild
if not LAYER:
    flame, candle_light = still_life()
    boughs()
    spots, pools = village()
    forest(spots)
    flash = sky_and_light()
    snow_layers, snow_seen = snowfall()
    fw = fireworks()
    # schwaches warmes Licht von vorn oben, als fiele Schein aus einem Fenster hinter der Kamera auf das Stillleben
    front = lamp(tuple(END + Vector((0.5, -0.5, 1.6))), 8, (1.0, 0.72, 0.5), 0.4, 9)
    front.data.use_shadow = False
    softbox("Spiegelung warm", (-0.4, -1.15, 0.8), (0.0, -0.05, 0.08), (0.8, 0.45), 5, (1.0, 0.8, 0.58), 0.2)
    softbox("Spiegelung kühl", (0.65, 0.85, 0.85), (0.05, 0.0, 0.1), (0.5, 1.0), 1.6, (0.55, 0.7, 1.0), 0.12)
    sparkle = softbox("Spiegelung Feuerwerk", (0.1, 2.6, 1.25), (0.0, 0.0, 0.08), (2.6, 1.3), 0, (1, 1, 1), 0.15)

    cam, cam_data = camera()
    cam_data.clip_start, cam_data.clip_end = 0.08, 6000
    cam_data.lens = LENS
    cam_data.dof.use_dof = True
    cam_data.dof.aperture_fstop = 14.0
    cam_data.dof.aperture_blades = 0

    wanted = {int(x) + d for x in opt.frames.split(",") for d in (-1, 0, 1)} if opt.frames else None
    for f in range(LAST + 2):  # ein Bild über das Ende hinaus, damit die Bewegungsunschärfe im letzten Bild stimmt
        if wanted is not None and f not in wanted:
            continue
        t = 1 - (1 - min(f / MOVE, 1)) ** 3.0  # gleitet zügig los und kommt weich zum Stehen
        cam.location = START.lerp(END, t)
        nick = PITCH - math.radians(1.4) * (1 - float(smooth(0, 0.85, t)))
        cam.rotation_euler = (math.pi / 2 + nick, 0, -YAW)
        key(cam, "location", f), key(cam, "rotation_euler", f)
        # Die Schärfe liegt erst auf der Laterne und wandert mit der Rakete in die Ferne: Das Feuerwerk bleibt fein
        # gezeichnet, die Laterne wird dabei nur eine Spur weicher. Zum Schluss kehrt sie halb zurück.
        near = abs(cam.location.y - LANTERN_AT[1])
        cam_data.dof.focus_distance = near + (11 - near) * float(smooth(ROCKET - 10, BURST, f)) - 4.5 * (float(smooth(FRAME_ON, FRAME_DONE, f)) if STATUS else 0)
        key(cam_data.dof, "focus_distance", f)

        phase = 2 * math.pi * (f - FILM) / LOOP
        lit = float(smooth(WAKE, WAKE + 30, f))
        flare = 1 + 0.5 * math.exp(-((f - WAKE - 22) / 7.0) ** 2)  # die Flamme schlägt beim Entzünden kurz hoch
        flick = 1 + 0.07 * math.sin(phase * 5 + 1) + 0.05 * math.sin(phase * 11) + 0.03 * math.sin(phase * 17 + 2)
        candle_light.data.energy = 2.1 * lit * flare * flick
        key(candle_light.data, "energy", f)
        flame.scale = (lit * (1 + 0.05 * math.sin(phase * 7)), lit, max(lit * flare * (0.94 + 0.08 * flick), 0.001))
        flame.rotation_euler = (0.06 * math.sin(phase * 3), 0.07 * math.sin(phase * 4 + 1), 0)
        key(flame, "scale", f), key(flame, "rotation_euler", f)
        for node, value in ((CANDLE_FLAME.node_tree.nodes["Kraft"], 55 * lit * flick), (CHAMPAGNE.node_tree.nodes["Schein"], 0.05 + 0.2 * lit * flick)):
            node.outputs[0].default_value = value
            key(node.outputs[0], "default_value", f)
        WAX.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1.6 * lit * flick
        key(WAX.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"], "default_value", f)

        # Im Ort gehen nach und nach Lichter an
        wn_ = WINDOW.node_tree.nodes
        wn_["Zeit"].outputs[0].default_value = 0.25 + 1.0 * float(smooth(0, ROCKET + 30, f))
        wn_["Phase"].outputs[0].default_value = phase * 3
        key(wn_["Zeit"].outputs[0], "default_value", f), key(wn_["Phase"].outputs[0], "default_value", f)

        fw.animate(f)
        # Der Widerschein folgt dem Feuerwerk weich über neun Bilder: Eine Blüte braucht so lange, bis sie aufgegangen ist,
        # und der Schnee soll mit ihr heller werden, nicht mit einem Schlag.
        glow = sum(fw.light(f + k) for k in range(-7, 2)) / 9
        peak = float(glow.max())
        flash.energy = 0.3 * peak
        flash.color = tuple(glow / peak) if peak > 0 else (1, 1, 1)
        key(flash, "energy", f), key(flash, "color", f)
        sparkle.energy, sparkle.color = 18 * peak, flash.color
        key(sparkle, "energy", f), key(sparkle, "color", f)

        for ob, drop in snow_layers:
            ob.location = (0.03 * math.sin(phase), 0, -drop * ((f - FILM) / LOOP + 3))
            key(ob, "location", f)
        snow_seen.default_value = 1.0 if not STATUS else 1 - 0.6 * float(smooth(DISSOLVE - 30, FRAME_DONE, f))
        key(snow_seen, "default_value", f)

    for ob, _ in snow_layers:  # gleichmäßiger Fall, auch zwischen den Schlüsselbildern
        for fc in ob.animation_data.action.fcurves if hasattr(ob.animation_data.action, "fcurves") else []:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
    render_film(0.6, 3300, opt.format, dof=True)

else:
    # Eine der beiden Ebenen, allein vor Schwarz: funkelstart-ebenen.py macht daraus Bilder mit Transparenz.
    materials = []
    animate = text_layer() if LAYER == "schrift" else frame_layer()
    world = bpy.data.worlds.new("Schwarz")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)
    cam, cam_data = camera()
    cam_data.type, cam_data.ortho_scale = "ORTHO", HEIGHT
    cam.location = (WIDTH / 2, HEIGHT / 2, 600)
    cam_data.clip_start, cam_data.clip_end = 1, 2000
    wanted = {int(x) + d for x in opt.frames.split(",") for d in (-1, 0, 1)} if opt.frames else None
    for f in range(LAST + 2):
        if wanted is not None and f not in wanted:
            continue
        for mat in materials:
            value = mat.node_tree.nodes["Bild"].outputs[0]
            value.default_value = f
            key(value, "default_value", f)
        animate(f)
    render_film(0.0, 100, f"{opt.format}-{LAYER}", rays=False, deep=True)

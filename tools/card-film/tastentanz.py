"""Baut und rendert den Kartenfilm "Tastentanz": Nachts tippt eine Schreibmaschine von selbst im Swing-Takt.

Aus jedem Anschlag steigt ein leuchtendes Zeichen auf, am Zeilenende klingelt die Glocke, der Wagen
fährt zurück, und der Gruß erscheint. Aufruf und Bausteine siehe bausteine.py.

Maße: 1 Einheit sind etwa 10 cm. Die Maschine steht im Ursprung auf dem Tisch (z = 0), vorn ist -y.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bausteine import *  # noqa: E402,F403  bringt auch bpy, math, np, Matrix und Vector mit

import bmesh  # noqa: E402

rng = np.random.default_rng(88)
tall = opt.format == "tall"

# ---------------------------------------------------------------- Takt
# 120 Schläge je Minute, ein Schlag sind 15 Bilder. Die Achtel swingen: Der zweite fällt auf Bild 10.
STRIKES = [30, 45, 55, 60, 75, 90, 105, 115, 120, 135, 150, 160, 165, 175, 180, 190, 195, 210, 225]
KINDS = [0, 0, 1, 0, 2, 0, 1, 0, 0, 2, 1, 0, 0, 1, 0, 0, 2, 1, 2]  # 0 Achtelnote, 1 Notenpaar, 2 Herz
BELL = 240  # Glocke am Zeilenende
LEVER, FEED_AT, RETURN_FROM, RETURN_TO = 244, 247, 251, 284  # Zeilenschalter, Papiervorschub, Wagenrücklauf
REGIME = 255  # ab hier wiederholt sich alles im Takt der Schleife
LIFE = 75  # so viele Bilder schwebt ein Leuchtzeichen
DRIFT = [0, 15, 30, 45, 60, 75, 90, 105]  # in der Schleife steigt auf jeden Schlag eines auf


# ---------------------------------------------------------------- Material
def lacquer(name, color, rough=0.22, coat=0.7):
    mat, _, _, bsdf = material(name)
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Coat Weight"].default_value = coat
    bsdf.inputs["Coat Roughness"].default_value = 0.06
    return mat


def wood(name, dark, light, grain=(0.22, 5.0, 5.0), rough=0.36, coat=0.35):
    """Holz mit Maserung entlang der x-Achse."""
    mat, n, l, bsdf = material(name)
    coord, mapping, tex = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeMapping"), n.new("ShaderNodeTexNoise")
    mapping.inputs["Scale"].default_value = grain
    tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value, tex.inputs["Distortion"].default_value = 1.6, 8, 1.3
    l.new(coord.outputs["Object"], mapping.inputs[0])
    l.new(mapping.outputs[0], tex.inputs["Vector"])
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.3, 0.72
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*dark, 1), (*light, 1)
    l.new(tex.outputs["Fac"], ramp.inputs[0])
    l.new(ramp.outputs[0], bsdf.inputs["Base Color"])
    bump = n.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.2, 0.02
    l.new(tex.outputs["Fac"], bump.inputs["Height"])
    l.new(bump.outputs[0], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Coat Weight"].default_value = coat
    bsdf.inputs["Coat Roughness"].default_value = 0.15
    return mat


def spark_material():
    """Leuchtzeichen: Farbe und Helligkeit kommen aus der Objektfarbe und lassen sich je Zeichen ausblenden."""
    mat, n, l, bsdf = material("Leuchtzeichen")
    info = n.new("ShaderNodeObjectInfo")
    bsdf.inputs["Base Color"].default_value = (0, 0, 0, 1)
    l.new(info.outputs["Color"], bsdf.inputs["Emission Color"])
    power = n.new("ShaderNodeMath")
    power.operation = "MULTIPLY"
    power.inputs[1].default_value = 6
    l.new(info.outputs["Alpha"], power.inputs[0])
    l.new(power.outputs[0], bsdf.inputs["Emission Strength"])
    l.new(info.outputs["Alpha"], bsdf.inputs["Alpha"])
    return mat


ENAMEL = lacquer("Lack", (0.005, 0.055, 0.075))
BLACK = lacquer("Schwarzlack", (0.01, 0.011, 0.013), 0.3, 0.4)
BRASS = plain("Messing", (0.86, 0.55, 0.2), 0.26, 1.0)
STEEL = plain("Stahl", (0.62, 0.64, 0.68), 0.24, 1.0)
RUBBER = plain("Gummi", (0.014, 0.014, 0.016), 0.5)
INSIDE = plain("Innen", (0.006, 0.008, 0.01), 0.85)
IVORY = plain("Elfenbein", (0.86, 0.78, 0.6), 0.3)
PAPER = plain("Papier", (0.66, 0.61, 0.5), 0.9)
INK = plain("Tinte schwarz", (0.015, 0.015, 0.02), 0.8)
INK_RED = plain("Tinte rot", (0.4, 0.015, 0.022), 0.8)
RIBBON_RED = plain("Farbband rot", (0.2, 0.008, 0.012), 0.8)
SPARK = spark_material()
DESK = wood("Tisch", (0.035, 0.014, 0.007), (0.17, 0.075, 0.03))
WALNUT = wood("Nussbaum", (0.06, 0.025, 0.012), (0.3, 0.14, 0.055), (0.5, 0.5, 4.0), 0.3, 0.6)
FRAME = wood("Fensterholz", (0.02, 0.012, 0.008), (0.07, 0.04, 0.025), (0.4, 4.0, 4.0), 0.55, 0.1)
WALL = plain("Wand", (0.014, 0.04, 0.055), 0.92)
SHADE = plain("Lampenschirm", (1.0, 0.42, 0.07), 0.4, 0, 0.45)
SHADE.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.12, 0.05, 0.015, 1)
BULB = plain("Glühbirne", (1.0, 0.7, 0.36), 0.4, 0, 40)
PORCELAIN = lacquer("Porzellan", (0.82, 0.78, 0.7), 0.2, 0.5)
TEA = lacquer("Tee", (0.16, 0.05, 0.012), 0.05, 1.0)
KRAFT = plain("Umschlag", (0.5, 0.36, 0.2), 0.85)
CREAM = plain("Brief", (0.8, 0.74, 0.62), 0.85)
WAX = lacquer("Siegellack", (0.42, 0.012, 0.02), 0.3, 0.6)
TWINE = plain("Schnur", (0.42, 0.3, 0.16), 0.9)
GOLD_GLOW, ROSE_GLOW = (1.0, 0.6, 0.2), (1.0, 0.27, 0.2)


# ---------------------------------------------------------------- Netze
def turn(axis, origin=(0, 0, 0)):
    """Matrix, die die z-Achse eines Drehkörpers auf axis legt."""
    z = np.asarray(axis, float)
    z = z / np.linalg.norm(z)
    ref = np.array([0.0, 0.0, 1.0]) if abs(z[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    x = np.cross(ref, z)
    x /= np.linalg.norm(x)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, np.cross(z, x), z, origin
    return m


def moved(v, m):
    return v if m is None else v @ m[:3, :3].T + m[:3, 3]


def lathe(out, profile, sides=24, mat=0, m=None):
    """Drehkörper um die z-Achse aus (Radius, Höhe)-Punkten."""
    prof = np.asarray(profile, float)
    th = np.linspace(0, 2 * math.pi, sides, endpoint=False)
    v = np.stack([np.outer(prof[:, 0], np.cos(th)), np.outer(prof[:, 0], np.sin(th)), np.repeat(prof[:, 1:2], sides, 1)], -1)
    idx = np.arange(len(prof) * sides).reshape(len(prof), sides)
    nxt = np.roll(idx, -1, 1)
    out.add(moved(v.reshape(-1, 3), m), np.stack([idx[:-1], nxt[:-1], nxt[1:], idx[1:]], -1).reshape(-1, 4), mat)


def box(out, lo, hi, mat=0, m=None):
    v = np.array([(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], float)
    out.add(moved(v, m), [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], mat)


def extrude(out, profile, x0, x1, mat=0):
    """Profil aus (y, z)-Punkten, zwischen x0 und x1 ausgezogen und an beiden Enden geschlossen."""
    p = np.asarray(profile, float)
    n = len(p)
    v = np.concatenate([np.column_stack([np.full(n, x), p]) for x in (x0, x1)])
    out.add(v, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], mat)
    out.add(v[:n], [list(range(n))], mat)
    out.add(v[n:], [list(range(n))], mat)


def soften(ob, width=0.04, segments=3):
    """Rundet alle Kanten eines kantigen Teils ab."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    for poly in ob.data.polygons:
        poly.use_smooth = True
    bevel = ob.modifiers.new("Fase", "BEVEL")
    bevel.width, bevel.segments, bevel.limit_method, bevel.angle_limit = width, segments, "ANGLE", math.radians(32)
    bevel.harden_normals = True
    return ob


# ---------------------------------------------------------------- Maße der Schreibmaschine
PLATEN_Y, PLATEN_Z, PLATEN_R = 0.62, 1.12, 0.175
PAPER_R = PLATEN_R + 0.003
PHI_P, PHI_L = math.radians(18), math.radians(30)  # Schreibstelle und Ablösepunkt des Papiers, vom vorderen Walzenrand aus
PRINT = np.array([0.0, PLATEN_Y - PAPER_R * math.cos(PHI_P), PLATEN_Z + PAPER_R * math.sin(PHI_P)])
SEG_R, SEG_Y = 0.62, PRINT[1] - 0.07  # Typenhebel sind so lang wie der Radius ihres Lagerbogens
REST = math.radians(100)  # so weit liegen die Typenhebel in Ruhe nach vorn
PITCH, LINE = 0.064, 0.24  # Schritt je Zeichen, Vorschub je Zeile
X0 = PITCH * (len(STRIKES) - 1) / 2  # Wagenstellung am Zeilenanfang
PAPER_W, PAPER_UP = 2.1, 1.48


def _paper_path():
    """Weg des Papiers in der yz-Ebene: um die Walze, dann schräg nach hinten oben mit leichtem Bogen."""
    ds = 0.004
    arc = PAPER_R * (PHI_L - PHI_P)

    def lean(s):
        return np.where(s < arc, PHI_P + s / PAPER_R, PHI_L + 0.34 * (np.maximum(s - arc, 0) / 1.8) ** 2)

    up = np.arange(0, PAPER_UP + LINE + 0.1, ds)
    down = -np.arange(0, PAPER_R * (PHI_P + math.radians(205)), ds)
    pts_up = PRINT[1:] + np.cumsum(np.column_stack([np.sin(lean(up + ds / 2)), np.cos(lean(up + ds / 2))]) * ds, 0)
    pts_down = PRINT[1:] - np.cumsum(np.column_stack([np.sin(lean(down - ds / 2)), np.cos(lean(down - ds / 2))]) * ds, 0)
    s = np.concatenate([(down - ds)[::-1], [0.0], up + ds])
    pts = np.concatenate([pts_down[::-1], [PRINT[1:]], pts_up])
    return s, pts, lean(s)


PATH_S, PATH_P, PATH_LEAN = _paper_path()


def paper_at(s):
    """Liefert y, z und die Neigung des Papiers an der Stelle s (Weg ab der Schreibstelle nach oben)."""
    return np.interp(s, PATH_S, PATH_P[:, 0]), np.interp(s, PATH_S, PATH_P[:, 1]), np.interp(s, PATH_S, PATH_LEAN)


def on_paper(s, lift=0.0):
    """Lage und Drehung für etwas, das flach auf dem Papier liegt (x nach rechts, y die Zeile hinauf)."""
    y, z, lean = paper_at(s)
    return (0.0, float(y - lift * math.cos(lean)), float(z + lift * math.sin(lean))), (math.pi / 2 - float(lean), 0.0, 0.0)


# ---------------------------------------------------------------- Zeichen
def glyphs():
    """Achtelnote, Notenpaar und Herz, flach in der xy-Ebene und etwa 1 hoch."""
    def head(out, cx, cy):
        t = np.linspace(0, 2 * math.pi, 16, endpoint=False)
        ex, ey, c, s = 0.19 * np.cos(t), 0.125 * np.sin(t), math.cos(0.38), math.sin(0.38)
        ring = np.column_stack([cx + ex * c - ey * s, cy + ex * s + ey * c, np.zeros(16)])
        out.add(np.vstack([[cx, cy, 0], ring]), [(0, i + 1, (i + 1) % 16 + 1) for i in range(16)])

    def quad(out, pts):
        out.add([(x, y, 0) for x, y in pts], [(0, 1, 2, 3)])

    note = Mesh()
    head(note, -0.08, -0.37)
    quad(note, [(0.06, -0.36), (0.11, -0.36), (0.11, 0.5), (0.06, 0.5)])
    quad(note, [(0.11, 0.5), (0.11, 0.3), (0.28, 0.15), (0.21, 0.36)])
    quad(note, [(0.21, 0.36), (0.28, 0.15), (0.31, 0.0), (0.33, 0.22)])
    pair = Mesh()
    head(pair, -0.3, -0.38)
    head(pair, 0.2, -0.3)
    quad(pair, [(-0.16, -0.37), (-0.11, -0.37), (-0.11, 0.42), (-0.16, 0.42)])
    quad(pair, [(0.34, -0.29), (0.39, -0.29), (0.39, 0.5), (0.34, 0.5)])
    quad(pair, [(-0.16, 0.42), (0.39, 0.5), (0.39, 0.36), (-0.16, 0.28)])
    heart = Mesh()
    t = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    hx = 16 * np.sin(t) ** 3
    hy = 13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t) + 2.5
    heart.add(np.vstack([[0, 2.5 / 29, 0], np.column_stack([hx, hy, np.zeros(40)]) / 29]), [(0, i + 1, (i + 1) % 40 + 1) for i in range(40)])
    return note, pair, heart


GLYPHS = glyphs()
TYPED = [g.build("Getippt", [INK_RED if i == 2 else INK]) for i, g in enumerate(GLYPHS)]
FLOATING = [g.build("Leuchtzeichen", [SPARK]) for g in GLYPHS]


# ---------------------------------------------------------------- Schreibmaschine
def machine():
    """Baut die Maschine. Liefert Tasten, Typenhebel, Wagen und die übrigen beweglichen Teile."""
    # Gehäuse: flacher Sockel mit schräger Tastenmulde, offener Typenkorb, links und rechts je eine Wange
    base = [(-1.95, 0.04), (1.3, 0.04), (1.3, 0.78), (0.52, 0.78), (0.46, 0.38), (-0.5, 0.38), (-0.56, 0.66), (-0.72, 0.68),
            (-1.86, 0.24), (-1.95, 0.2)]
    cheek = [(-0.64, 0.3), (0.46, 0.3), (0.46, 0.96), (0.05, 1.0), (-0.5, 0.9), (-0.64, 0.74)]
    body = Mesh()
    extrude(body, base, -1.5, 1.5)
    extrude(body, cheek, 0.86, 1.5)
    extrude(body, cheek, -1.5, -0.86)
    soften(place(body.build("Gehäuse", [ENAMEL])), 0.05)

    slope = (0.68 - 0.24) / (1.86 - 0.72)
    deck = lambda y: 0.24 + slope * (y + 1.86)
    dark = Mesh()
    dark.add([(-1.38, -1.84, deck(-1.84) + 0.004), (1.38, -1.84, deck(-1.84) + 0.004), (1.38, -0.75, deck(-0.75) + 0.004), (-1.38, -0.75, deck(-0.75) + 0.004)], [(0, 1, 2, 3)])
    dark.add([(-0.85, -0.49, 0.384), (0.85, -0.49, 0.384), (0.85, 0.45, 0.384), (-0.85, 0.45, 0.384)], [(0, 1, 2, 3)])
    place(dark.build("Mulde", [INSIDE]))

    trim = Mesh()
    box(trim, (-1.46, -1.962, 0.1), (1.46, -1.95, 0.125), 0)  # Zierleiste vorn
    for x in (-1.25, 1.25):
        for y in (-1.7, 1.05):
            lathe(trim, [(0, 0), (0.11, 0), (0.11, 0.045), (0, 0.045)], 14, 1, turn((0, 0, 1), (x, y, 0)))
    # Lagerbogen der Typenhebel und das Polster, auf dem ihre Köpfe ruhen
    arc = np.linspace(-1.5, 1.5, 25)
    tube(trim, [(SEG_R * math.sin(a), SEG_Y, PRINT[2] - SEG_R * math.cos(a)) for a in arc], [0.04] * 25, 8, 2)
    tube(trim, [(0.75 * math.sin(a), -0.2, PRINT[2] - 0.035 - 0.75 * math.cos(a)) for a in arc], [0.045] * 25, 8, 1)
    # Typenführung an der Schreibstelle
    tube(trim, [(0, SEG_Y, PRINT[2] - SEG_R), (0, SEG_Y + 0.02, PRINT[2] - 0.16)], [0.02, 0.014], 6, 2)
    for x in (-0.05, 0.05):
        box(trim, (x - 0.012, PRINT[1] - 0.05, PRINT[2] - 0.17), (x + 0.012, PRINT[1] - 0.012, PRINT[2] + 0.07), 2)
    place(trim.build("Zierrat", [BRASS, RUBBER, STEEL], (1, 2)))

    # Tasten in vier Reihen, jede auf ihrem Stift
    cap = Mesh()
    lathe(cap, [(0, -0.03), (0.1, -0.03), (0.106, 0.0), (0.1, 0.022), (0.088, 0.03)], 20, 1)
    lathe(cap, [(0.088, 0.03), (0.07, 0.021), (0.0, 0.017)], 20, 0)
    tube(cap, [(0, 0, -0.03), (0, 0, -0.27)], [0.014, 0.014], 6, 2)
    cap_meshes = []
    for sign in GLYPHS:  # statt Buchstaben tragen die Tasten Noten und Herzen
        marked = Mesh()
        marked.v, marked.f, marked.m, marked.count = list(cap.v), list(cap.f), list(cap.m), cap.count
        for corners in (3, 4):  # ein Netz nimmt je Aufruf nur Flächen mit gleich vielen Ecken
            faces = [face for face in sign.f if len(face) == corners]
            if faces:
                marked.add(np.concatenate(sign.v) * 0.105 + (0, 0, 0.0245), faces, 3)
        cap_meshes.append(marked.build("Taste", [IVORY, BRASS, STEEL, INK], (0, 1)))
    keys = []
    for row, count in enumerate((10, 11, 10, 11)):
        y = -1.62 + 0.25 * row
        for k in range(count):
            x = (k - (count - 1) / 2) * 0.232
            keys.append(place(cap_meshes[(0, 1, 0, 2, 0, 1, 2)[(k + 3 * row) % 7]], (x, y, deck(y) + 0.2), (0.3, 0, 0)))
    keys.sort(key=lambda ob: (ob.location.x, ob.location.y))
    bar = Mesh()
    box(bar, (-0.75, -0.07, -0.02), (0.75, 0.07, 0.02))
    space = soften(place(bar.build("Leertaste", [IVORY]), (0, -1.83, deck(-1.83) + 0.13), (0.3, 0, 0)), 0.018)

    # Typenhebel: Jeder dreht sich um die Tangente des Lagerbogens und trifft dieselbe Schreibstelle
    lever = Mesh()
    tube(lever, [(0, 0, 0), (0, SEG_R - 0.06, 0)], [0.013, 0.009], 6, 0)
    box(lever, (-0.02, SEG_R - 0.085, -0.055), (0.02, SEG_R - 0.015, 0.012), 0)
    lever_mesh = lever.build("Typenhebel", [STEEL], (0,))
    bars = []
    for i in range(len(keys)):
        a = math.radians(-78 + 156 * i / (len(keys) - 1))
        axes = Matrix(((math.cos(a), -math.sin(a), 0), (0, 0, -1), (math.sin(a), math.cos(a), 0)))  # Spalten: Tangente, zur Mitte, nach vorn
        pivot = place(None, (SEG_R * math.sin(a), SEG_Y, PRINT[2] - SEG_R * math.cos(a)), axes.to_euler())
        bars.append(place(lever_mesh, rot=(REST, 0, 0), parent=pivot))

    # Farbbandspulen auf den Wangen, das Band läuft zur Schreibstelle
    spool = Mesh()
    lathe(spool, [(0, 0), (0.21, 0), (0.21, 0.012), (0.075, 0.012)], 28, 0)
    lathe(spool, [(0.075, 0.012), (0.16, 0.014), (0.16, 0.078), (0.075, 0.08)], 28, 1)
    lathe(spool, [(0.075, 0.08), (0.21, 0.08), (0.21, 0.092), (0.045, 0.092), (0.04, 0.12), (0, 0.12)], 28, 0)
    for k in range(3):
        a = k * 2 * math.pi / 3
        lathe(spool, [(0, 0.092), (0.035, 0.092), (0.035, 0.1), (0, 0.1)], 10, 2, turn((0, 0, 1), (0.13 * math.cos(a), 0.13 * math.sin(a), 0)))
    spool_mesh = spool.build("Spule", [STEEL, INK, BRASS], (0, 1, 2))
    spools = [place(spool_mesh, (side * 1.18, -0.05, 0.985), (0.12, 0, 0)) for side in (-1, 1)]
    ribbon = Mesh()
    for side in (-1, 1):
        a, b = np.array([side * 1.02, -0.05, 1.03]), np.array([side * 0.062, PRINT[1] - 0.03, PRINT[2] - 0.01])
        for mat, z0, z1 in ((0, 0.03, 0.06), (1, 0.0, 0.03)):
            ribbon.add([a + (0, 0, z0), b + (0, 0, z0), b + (0, 0, z1), a + (0, 0, z1)], [(0, 1, 2, 3)], mat)
    ribbon.add([(-0.062, PRINT[1] - 0.03, PRINT[2] + 0.02), (0.062, PRINT[1] - 0.03, PRINT[2] + 0.02), (0.062, PRINT[1] - 0.03, PRINT[2] + 0.05), (-0.062, PRINT[1] - 0.03, PRINT[2] + 0.05)], [(0, 1, 2, 3)], 0)
    ribbon.add([(-0.062, PRINT[1] - 0.03, PRINT[2] - 0.01), (0.062, PRINT[1] - 0.03, PRINT[2] - 0.01), (0.062, PRINT[1] - 0.03, PRINT[2] + 0.02), (-0.062, PRINT[1] - 0.03, PRINT[2] + 0.02)], [(0, 1, 2, 3)], 1)
    place(ribbon.build("Farbband", [INK, RIBBON_RED]))

    # Glocke vorn auf der rechten Wange, mit Klöppel
    bell = Mesh()
    lathe(bell, [(0.135, 0.0), (0.13, 0.05), (0.1, 0.1), (0.05, 0.128), (0, 0.133)], 24, 0)
    lathe(bell, [(0, 0.133), (0.022, 0.133), (0.022, 0.16), (0, 0.165)], 10, 0)
    bell_ob = place(bell.build("Glocke", [BRASS], (0,)), (1.2, -0.46, 0.84), (0.25, 0, 0))
    post = Mesh()
    tube(post, [(1.2, -0.46, 0.76), (1.2, -0.46, 0.86)], [0.02, 0.02], 8, 0)
    place(post.build("Glockenfuß", [BRASS], (0,)))
    hammer = Mesh()
    tube(hammer, [(0, 0, 0), (0, -0.02, 0.16)], [0.008, 0.008], 5, 0)
    ball(hammer, (0, -0.02, 0.17), 0.026, 0, 8)
    hammer_ob = place(hammer.build("Klöppel", [STEEL], (0,)), (1.42, -0.5, 0.78))

    # Wagen: alles, was mit der Walze seitlich fährt
    wagon = place(None)
    wagon.name = "Wagen"
    frame = Mesh()
    box(frame, (-1.44, 0.56, 0.78), (1.44, 1.24, 0.86))
    for side in (-1, 1):
        box(frame, (min(side * 1.34, side * 1.42), 0.4, 0.86), (max(side * 1.34, side * 1.42), 1.06, 1.38))
    soften(place(frame.build("Wagenrahmen", [BLACK]), parent=wagon), 0.02, 2)
    roller = Mesh()
    across = turn((1, 0, 0), (0, PLATEN_Y, PLATEN_Z))
    lathe(roller, [(0, -1.33), (PLATEN_R, -1.33), (PLATEN_R, 1.33), (0, 1.33)], 40, 0, across)
    lathe(roller, [(0, -1.5), (0.03, -1.5), (0.03, 1.5), (0, 1.5)], 10, 1, across)
    for side in (-1, 1):
        knob = [(0, 1.45), (0.16, 1.45), (0.205, 1.48), (0.205, 1.58), (0.17, 1.61), (0, 1.61)]
        lathe(roller, [(r, side * x) for r, x in knob], 28, 0, across)
        lathe(roller, [(0, side * 1.61), (0.07, side * 1.61), (0.06, side * 1.635), (0, side * 1.64)], 16, 2, across)
    # Papierstütze hinter dem Blatt und der Papierhalter davor
    (_, sy, sz), srot = on_paper(0.58, -0.035)
    support = turn((0, -math.sin(srot[0]), math.cos(srot[0])), (0, sy, sz))
    place(roller.build("Walze", [RUBBER, STEEL, BRASS], (0, 1, 2)), parent=wagon)
    table = Mesh()
    box(table, (-1.12, -0.4, -0.02), (1.12, 0.4, 0.0), 0)
    table_ob = soften(place(table.build("Papierstütze", [ENAMEL]), (0, sy, sz), srot, parent=wagon), 0.008, 2)
    edge = Mesh()
    box(edge, (-1.12, 0.385, -0.026), (1.12, 0.41, 0.006), 0)
    place(edge.build("Kante", [BRASS]), (0, sy, sz), srot, parent=wagon)
    bail = Mesh()
    (_, by, bz), _ = on_paper(0.1, 0.035)
    tube(bail, [(-1.33, by, bz), (1.33, by, bz)], [0.011, 0.011], 8, 0)
    for x in (-0.6, 0.6):
        lathe(bail, [(0, x - 0.05), (0.035, x - 0.05), (0.035, x + 0.05), (0, x + 0.05)], 12, 1, turn((1, 0, 0), (0, by, bz)))
    place(bail.build("Papierhalter", [STEEL, RUBBER], (0, 1)), parent=wagon)
    # Zeilenschalter links
    arm = Mesh()
    tube(arm, [(0, 0, 0), (-0.2, -0.2, 0.08), (-0.45, -0.55, 0.1), (-0.6, -0.85, 0.06)], [0.03, 0.025, 0.022, 0.02], 8, 0, steps=6)
    ball(arm, (-0.62, -0.9, 0.055), (0.05, 0.08, 0.022), 0, 12)
    lever_ob = place(arm.build("Zeilenschalter", [STEEL], (0,)), (-1.4, 0.55, 1.36), parent=wagon)

    # Papier mit Formschlüssel für den Zeilenvorschub
    s = np.concatenate([np.arange(PATH_S[0], 0.3, 0.012), np.linspace(0.3, PAPER_UP, 40)])
    sheets = []
    for shift in (0.0, LINE):
        y, z, _ = paper_at(s + shift)
        sheets.append(np.stack([np.column_stack([np.full(len(s), x), y, z]) for x in (-PAPER_W / 2, PAPER_W / 2)], 1).reshape(-1, 3))
    sheet = Mesh()
    idx = np.arange(len(s) * 2).reshape(len(s), 2)
    sheet.add(sheets[0], np.stack([idx[:-1, 0], idx[:-1, 1], idx[1:, 1], idx[1:, 0]], -1), 0)
    paper = place(sheet.build("Papier", [PAPER], (0,)), parent=wagon)
    paper.shape_key_add(name="Basis")
    fed = paper.shape_key_add(name="Vorschub")
    fed.data.foreach_set("co", sheets[1].ravel())

    # Die getippte Zeile: Jedes Zeichen sitzt schon an seinem Platz und wird beim Anschlag sichtbar
    line = place(None, *on_paper(0, 0.004), parent=wagon)
    typed = [place(TYPED[kind], (PITCH * j - X0, 0, 0), scale=0.0, parent=line) for j, kind in enumerate(KINDS)]
    return dict(keys=keys, space=space, bars=bars, spools=spools, bell=bell_ob, hammer=hammer_ob, wagon=wagon, lever=lever_ob,
                fed=fed, line=line, typed=typed)


m = machine()

# ---------------------------------------------------------------- Tisch, Wand und Fenster
room = Mesh()
box(room, (-16, -14, -0.6), (18, 3.3, 0.0), 0)  # Tischplatte
place(room.build("Tisch", [DESK]))
WALL_Y = 3.3
WIN = (-4.75, 8.55, 1.34, 8.5)  # Fenster: links, rechts, unten, oben
wall = Mesh()
box(wall, (-16, WALL_Y, -1), (18, WALL_Y + 0.4, WIN[2]))
box(wall, (-16, WALL_Y, WIN[3]), (18, WALL_Y + 0.4, 16))
box(wall, (-16, WALL_Y, WIN[2]), (WIN[0], WALL_Y + 0.4, WIN[3]))
box(wall, (WIN[1], WALL_Y, WIN[2]), (18, WALL_Y + 0.4, WIN[3]))
place(wall.build("Wand", [WALL]))
window = Mesh()
box(window, (WIN[0] - 0.3, WALL_Y - 0.4, WIN[2] - 0.14), (WIN[1] + 0.3, WALL_Y + 0.3, WIN[2]))  # Fensterbank
for x in np.arange(WIN[0], WIN[1] + 0.01, 1.9):
    wide_bar = 0.14 if x in (WIN[0], WIN[1]) else 0.065
    box(window, (x - wide_bar, WALL_Y - 0.06, WIN[2]), (x + wide_bar, WALL_Y + 0.12, WIN[3]))
for z in (3.72, 6.1, WIN[3]):
    box(window, (WIN[0], WALL_Y - 0.06, z - 0.065), (WIN[1], WALL_Y + 0.12, z + 0.065))
soften(place(window.build("Fenster", [FRAME])), 0.02, 2)

# Lichter der Stadt im Tal, weit draußen. Unscharf werden sie zu weichen Scheiben.
town = Mesh()
dot = Mesh()
ball(dot, (0, 0, 0), 1, 0, 8)
for _ in range(130):
    y = rng.uniform(60, 190)
    x = rng.uniform(-1.3, 1.3) * y + 2
    z = rng.uniform(-0.2, 0.035) * y + rng.normal(0, 1.2) + 2
    town.add(dot.v[0] * rng.uniform(0.14, 0.34) * (y / 80) + np.array([x, y, z]), dot.f, int(rng.random() < 0.22))
TOWN = [plain("Stadtlicht warm", (1.0, 0.5, 0.17), 1, 0, 15), plain("Stadtlicht kühl", (0.55, 0.75, 1.0), 1, 0, 9)]
place(town.build("Stadt", TOWN, (0, 1)))


# ---------------------------------------------------------------- Dinge auf dem Tisch
def desk_lamp(x, y, head):
    """Messinglampe mit leuchtendem Glasschirm. head ist die Mitte der Schirmöffnung."""
    brass = Mesh()
    lathe(brass, [(0, 0), (0.44, 0), (0.46, 0.05), (0.3, 0.1), (0.09, 0.16), (0.05, 0.32), (0, 0.32)], 32, 0, turn((0, 0, 1), (x, y, 0)))
    top = np.array(head) + (0, 0, 0.5)
    tube(brass, [(x, y, 0.3), (x, y, 1.6), (x + 0.02, y - 0.02, top[2] + 0.25), (*(0.5 * (np.array([x, y]) + top[:2])), top[2] + 0.62), tuple(top + (0, 0, 0.02))],
         [0.04, 0.036, 0.032, 0.03, 0.03], 10, 0, steps=8)
    lathe(brass, [(0, 0.46), (0.11, 0.46), (0.13, 0.5), (0.06, 0.56), (0, 0.57)], 16, 0, turn((0, 0, 1), head))
    place(brass.build("Lampe", [BRASS], (0,)))
    shade = Mesh()
    lathe(shade, [(0.47 * math.cos(a) ** 0.8, 0.47 * math.sin(a)) for a in np.linspace(0, 1.36, 14)], 48, 0, turn((0, 0, 1), head))
    ball(shade, np.array(head) + (0, 0, 0.16), 0.11, 1, 12)
    place(shade.build("Schirm", [SHADE, BULB], (0, 1))).visible_shadow = False
    return lamp(tuple(np.array(head) + (0, 0, 0.02)), 0, (1.0, 0.62, 0.3), 0.14)


def metronome(x, y, turn_z):
    """Taktgeber mit schwingendem Pendel. Liefert das Pendel."""
    root = place(None, (x, y, 0), (0, 0, turn_z))
    case = Mesh()
    b, t, h = 0.42, 0.13, 1.6
    case.add([(-b, -b, 0), (b, -b, 0), (b, b, 0), (-b, b, 0), (-t, -t, h), (t, -t, h), (t, t, h), (-t, t, h)],
             [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    soften(place(case.build("Taktgeber", [WALNUT]), parent=root), 0.025, 2)
    lean = math.atan((b - t) / h)
    front = place(None, (0, -b - 0.012, 0), (-lean, 0, 0), parent=root)
    plate = Mesh()
    plate.add([(-0.26, 0, 0.16), (0.26, 0, 0.16), (0.1, 0, 1.42), (-0.1, 0, 1.42)], [(0, 1, 2, 3)], 0)
    box(plate, (-0.02, -0.004, 0.2), (0.02, 0.0, 1.38), 1)
    place(plate.build("Skala", [INSIDE, BRASS]), parent=front)
    swing = place(None, (0, -0.02, 0.3), parent=front)
    rod = Mesh()
    tube(rod, [(0, 0, -0.08), (0, 0, 1.15)], [0.012, 0.012], 6, 0)
    box(rod, (-0.07, -0.02, 0.62), (0.07, 0.02, 0.76), 1)
    place(rod.build("Pendel", [STEEL, BRASS], (0,)), parent=swing)
    return swing


def cup(x, y):
    out = Mesh()
    at = turn((0, 0, 1), (x, y, 0))
    lathe(out, [(0, 0), (0.3, 0), (0.54, 0.05), (0.55, 0.075), (0.3, 0.035), (0, 0.035)], 36, 0, at)
    lathe(out, [(0, 0.03), (0.2, 0.03), (0.27, 0.07), (0.35, 0.5), (0.36, 0.62), (0.34, 0.62), (0.325, 0.5), (0.25, 0.1), (0, 0.08)], 36, 0, at)
    lathe(out, [(0, 0.54), (0.33, 0.54)], 36, 1, at)
    grip = [(x + 0.33 + 0.17 * math.sin(t), y, 0.33 + 0.17 * math.cos(t)) for t in np.linspace(-0.25, math.pi + 0.25, 12)]
    tube(out, grip, [0.035] * 12, 8, 0)
    ob = place(out.build("Tasse", [PORCELAIN, TEA], (0, 1)))
    ob.rotation_euler.z = 0.0
    return ob


def letters(x, y, turn_z):
    """Ein verschnürter Stapel Briefe mit Siegel und ein Füllhalter davor."""
    root = place(None, (x, y, 0), (0, 0, turn_z))
    for i, (mat, angle, dx) in enumerate(((KRAFT, 0.07, 0.05), (CREAM, -0.05, -0.04), (KRAFT, 0.02, 0.0))):
        env = Mesh()
        box(env, (-1.1, -0.72, 0), (1.1, 0.72, 0.035))
        soften(place(env.build("Umschlag", [mat]), (dx, 0, 0.002 + i * 0.038), (0, 0, angle), parent=root), 0.006, 1)
    extra = Mesh()
    top = 0.12
    lathe(extra, [(0, 0), (0.17, 0), (0.19, 0.015), (0.15, 0.03), (0.1, 0.022), (0, 0.026)], 22, 0, turn((0, 0, 1), (0.05, 0.02, top)))
    tube(extra, [(-1.16, 0.3, 0), (-1.14, 0.3, top + 0.008), (1.14, 0.3, top + 0.008), (1.16, 0.3, 0)], [0.012] * 4, 5, 1)
    tube(extra, [(-0.4, -0.76, 0), (-0.4, -0.74, top + 0.008), (-0.4, 0.74, top + 0.008), (-0.4, 0.76, 0)], [0.012] * 4, 5, 1)
    place(extra.build("Siegel", [WAX, TWINE], (0, 1)), parent=root)
    pen = Mesh()
    along = turn((1, 0.25, 0), (-0.2, -1.15, 0.06))
    lathe(pen, [(0, -0.75), (0.035, -0.72), (0.055, -0.2), (0.058, 0.55), (0.04, 0.7), (0, 0.72)], 14, 0, along)
    for z0 in (-0.2, 0.5):
        lathe(pen, [(0.058, z0), (0.062, z0), (0.062, z0 + 0.04), (0.058, z0 + 0.04)], 14, 1, along)
    place(pen.build("Füllhalter", [BLACK, BRASS], (0, 1)), parent=root)


LAMP_HEAD = (-1.8, 0.35, 2.72)
lamp_light = desk_lamp(-2.55, 1.5, LAMP_HEAD)
pendulum = metronome(2.25, 1.9, -0.25)
cup(3.15, -0.75)
letters(5.0, 0.9, 0.22)

# ---------------------------------------------------------------- Licht
world = bpy.data.worlds.new("Nacht")
scene.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
tc, sp = wn.new("ShaderNodeTexCoord"), wn.new("ShaderNodeSeparateXYZ")
wl.new(tc.outputs["Generated"], sp.inputs[0])
sky = wn.new("ShaderNodeValToRGB")
sky.color_ramp.elements[0].position, sky.color_ramp.elements[0].color = 0.0, (0.003, 0.006, 0.016, 1)
sky.color_ramp.elements[1].position, sky.color_ramp.elements[1].color = 1.0, (0.004, 0.008, 0.03, 1)
for pos, col in ((0.49, (0.008, 0.016, 0.04, 1)), (0.515, (0.05, 0.07, 0.15, 1)), (0.62, (0.016, 0.03, 0.085, 1))):
    sky.color_ramp.elements.new(pos).color = col
up = wn.new("ShaderNodeMapRange")
up.inputs["From Min"].default_value = -1
wl.new(sp.outputs["Z"], up.inputs[0])
wl.new(up.outputs[0], sky.inputs[0])
cells = wn.new("ShaderNodeTexVoronoi")
cells.inputs["Scale"].default_value = 70
wl.new(tc.outputs["Generated"], cells.inputs["Vector"])
star = wn.new("ShaderNodeMapRange")
star.inputs["From Min"].default_value, star.inputs["From Max"].default_value = 0.055, 0.02
star.inputs["To Max"].default_value = 3.0
wl.new(cells.outputs["Distance"], star.inputs[0])
high = wn.new("ShaderNodeMapRange")
high.inputs["From Min"].default_value, high.inputs["From Max"].default_value = 0.03, 0.2
wl.new(sp.outputs["Z"], high.inputs[0])
dim = wn.new("ShaderNodeMath")
dim.operation = "MULTIPLY"
wl.new(star.outputs[0], dim.inputs[0])
wl.new(high.outputs[0], dim.inputs[1])
pale = wn.new("ShaderNodeVectorMath")  # Sterne fast weiß, nur leicht getönt
pale.operation = "MULTIPLY_ADD"
pale.inputs[1].default_value, pale.inputs[2].default_value = (0.3, 0.3, 0.3), (0.7, 0.7, 0.7)
wl.new(cells.outputs["Color"], pale.inputs[0])
twinkle = wn.new("ShaderNodeVectorMath")
twinkle.operation = "SCALE"
wl.new(pale.outputs[0], twinkle.inputs[0])
wl.new(dim.outputs[0], twinkle.inputs["Scale"])
both = wn.new("ShaderNodeVectorMath")
wl.new(sky.outputs[0], both.inputs[0])
wl.new(twinkle.outputs[0], both.inputs[1])
wl.new(both.outputs[0], wn["Background"].inputs[0])
wn["Background"].inputs[1].default_value = 1.0

moon_data = bpy.data.lights.new("Mondlicht", "SUN")
moon_data.color, moon_data.angle, moon_data.energy = (0.5, 0.66, 1.0), 0.05, 1.4
moon_data.specular_factor = 0
moon = bpy.data.objects.new("Mondlicht", moon_data)
moon.rotation_euler = Vector((-0.42, -1, -0.5)).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(moon)
fill_data = bpy.data.lights.new("Aufhellung", "AREA")
fill_data.color, fill_data.size, fill_data.energy = (1.0, 0.78, 0.58), 7, 1700
fill_data.specular_factor = 0.15
fill = bpy.data.objects.new("Aufhellung", fill_data)
fill.location = (-3.5, -8, 5.5)
fill.rotation_euler = (Vector((0, 0, 0.8)) - Vector(fill.location)).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(fill)
side_data = bpy.data.lights.new("Seitenlicht", "AREA")  # zeichnet die Schattenseite der Maschine nach
side_data.color, side_data.size, side_data.energy, side_data.specular_factor = (0.5, 0.66, 1.0), 6, 420, 0.3
side_light = bpy.data.objects.new("Seitenlicht", side_data)
side_light.location = (7, -5, 3.2)
side_light.rotation_euler = (Vector((0, 0, 0.7)) - Vector(side_light.location)).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(side_light)
glow_light = lamp(tuple(PRINT + (0, -0.25, 0.15)), 0, GOLD_GLOW, 0.08)  # Schein der Leuchtzeichen über dem Typenkorb
bell_light = lamp((1.2, -0.6, 1.1), 0, (1.0, 0.75, 0.4), 0.05)
try:  # Spiegelungen für Lack und Messing
    probe_data = bpy.data.lightprobes.new("Spiegelung", "SPHERE")
    probe_data.influence_distance, probe_data.clip_start, probe_data.clip_end = 14, 0.4, 300
    probe = bpy.data.objects.new("Spiegelung", probe_data)
    probe.location = (0.6, -2.6, 2.2)
    scene.collection.objects.link(probe)
except (TypeError, AttributeError) as error:
    print("Ohne Spiegelkugel:", error)

# ---------------------------------------------------------------- Leuchtzeichen
SIDE_FAR = 2.2 if tall else 2.6


def flight(i, kind, age):
    """Bahn eines Leuchtzeichens: Ort, Drehung, Größe und Farbe nach age Bildern. i wählt Seite und Schwung."""
    u = age / LIFE
    side = -1 if i % 2 else 1
    r1, r2, r3 = (math.sin(i * 12.9898 + k * 4.1) * 0.5 + 0.5 for k in (1, 2, 3))
    reach = side * (0.35 + (SIDE_FAR - 0.35) * r1)
    x = reach * u ** 0.65 + 0.16 * math.sin(2 * math.pi * (1.4 * u + r2)) * u
    y = PRINT[1] - 0.2 - 0.9 * u
    z = PRINT[2] + 0.12 + (2.2 + 1.5 * r3) * (1 - (1 - u) ** 1.8)
    size = (0.3 + 0.14 * r2) * (0.3 * float(smooth(0, 0.08, u)) + 0.7 * float(smooth(0.05, 0.4, u))) * (1 - 0.5 * float(smooth(0.6, 1, u)))
    fade = 1 - float(smooth(0.66, 1, u))
    color = ROSE_GLOW if kind == 2 else GOLD_GLOW
    return (x, y, z), (math.pi / 2, 0.45 * math.sin(2 * math.pi * (u + r1)) + 0.25 * side, 0), size, (*color, fade)


def show(ob, f, state):
    ob.location, ob.rotation_euler, size, ob.color = state
    ob.scale = (size,) * 3
    key(ob, "location", f), key(ob, "rotation_euler", f), key(ob, "scale", f), key(ob, "color", f)


def hide(ob, f):
    ob.scale = (0, 0, 0)
    key(ob, "scale", f)


struck = [place(FLOATING[kind], scale=0.0) for kind in KINDS]
drifting = [place(FLOATING[(0, 1, 0, 2)[i % 4]], scale=0.0) for i in range(len(DRIFT))]

# ---------------------------------------------------------------- Kamera
if tall:
    CAM = [(0.0, (3.2, -3.2, 1.45)), (0.3, (3.1, -4.7, 2.1)), (0.65, (1.6, -7.5, 3.4)), (1.0, (0.0, -9.7, 4.3))]
    AIM = [(0.0, (0.1, -0.7, 0.8)), (0.3, (0.0, -0.2, 0.95)), (0.65, (0.0, 0.2, 1.7)), (1.0, (0.0, 0.3, 2.35))]
else:
    CAM = [(0.0, (3.3, -3.9, 1.5)), (0.3, (3.7, -5.0, 2.0)), (0.65, (3.0, -7.1, 3.0)), (1.0, (1.6, -8.3, 3.4))]
    AIM = [(0.0, (-0.3, -0.5, 0.85)), (0.3, (0.0, -0.2, 0.95)), (0.65, (0.8, 0.2, 1.4)), (1.0, (1.4, 0.3, 1.6))]
MOVE = 278
cam, cam_data = camera()
cam_data.dof.use_dof = True

# ---------------------------------------------------------------- Bewegung
PRESS = {-2: 0.0, -1: 0.6, 0: 1.0, 1: 0.7, 2: 0.3, 3: 0.0}
SWING = {-3: 0.0, -2: 0.25, -1: 0.7, 0: 1.0, 1: 0.8, 2: 0.4, 3: 0.1, 4: 0.0}
DOWN = Vector((0, 0.018, -0.075))
order = [int(i) for i in rng.permutation(len(m["keys"]))]
hit_keys = order[:len(STRIKES)]
soft_keys = order[len(STRIKES):len(STRIKES) + len(DRIFT)]

for j, (s, i) in enumerate(zip(STRIKES, hit_keys)):
    cap_ob, bar_ob, home = m["keys"][i], m["bars"][i], m["keys"][i].location.copy()
    for d, v in PRESS.items():
        cap_ob.location = home + DOWN * v
        key(cap_ob, "location", s + d)
    for d, v in SWING.items():
        bar_ob.rotation_euler.x = REST * (1 - v)
        key(bar_ob, "rotation_euler", s + d, 0)
    glyph = m["typed"][j]
    glyph.scale = (0, 0, 0)
    key(glyph, "scale", s - 1)
    glyph.scale = (0.056,) * 3
    key(glyph, "scale", s)
    hide(struck[j], s - 1)
    for age in range(LIFE + 1):
        show(struck[j], s + age, flight(j, KINDS[j], age))
    hide(struck[j], s + LIFE + 1)

# In der Schleife tippen die Tasten nur noch sacht an
for i, phase in zip(soft_keys, DRIFT):
    cap_ob, home = m["keys"][i], m["keys"][i].location.copy()
    for start in range(FILM + phase - LOOP, FILM + LOOP + 1, LOOP):
        if start - 6 < REGIME:
            continue
        for d in range(-6, 11):
            cap_ob.location = home + DOWN * 0.45 * (float(smooth(-6, 0, d)) - float(smooth(0, 10, d)))
            if start + d <= FILM + LOOP:
                key(cap_ob, "location", start + d)

prev = None
for f in range(FILM + LOOP + 1):
    phase = 2 * math.pi * (f - FILM) / LOOP

    # Wagen: rückt nach jedem Anschlag eine Stelle nach links und fährt am Zeilenende zurück
    typed_so_far = sum(float(smooth(s + 0.5, s + 2.5, f)) for s in STRIKES)
    back = float(smooth(RETURN_FROM, RETURN_TO, f)) ** 0.9
    settle = 0.035 * math.exp(-(f - RETURN_TO) / 5) * math.cos((f - RETURN_TO) * 0.9) if f >= RETURN_TO else 0.0
    m["wagon"].location.x = X0 - PITCH * typed_so_far * (1 - back) + settle
    key(m["wagon"], "location", f, 0)
    fed = float(smooth(FEED_AT, FEED_AT + 5, f))
    m["fed"].value = fed
    key(m["fed"], "value", f)
    m["line"].location, m["line"].rotation_euler = on_paper(LINE * fed, 0.004)
    key(m["line"], "location", f), key(m["line"], "rotation_euler", f)
    m["lever"].rotation_euler.z = 0.42 * (float(smooth(LEVER, LEVER + 5, f)) - float(smooth(RETURN_TO - 8, RETURN_TO + 4, f)))
    key(m["lever"], "rotation_euler", f, 2)
    # Die Glocke: Der Klöppel schlägt an, die Glocke zittert nach
    ring = math.exp(-(f - BELL) / 9) if f >= BELL else 0.0
    m["hammer"].rotation_euler.y = -0.5 * (float(smooth(BELL - 3, BELL, f)) - float(smooth(BELL, BELL + 4, f)))
    m["bell"].rotation_euler = (0.25 + 0.05 * ring * math.sin((f - BELL) * 2.4), 0.05 * ring * math.cos((f - BELL) * 2.4), 0)
    bell_light.data.energy = 26 * ring
    key(m["hammer"], "rotation_euler", f, 1), key(m["bell"], "rotation_euler", f), key(bell_light.data, "energy", f)
    for side, spool_ob in zip((-1, 1), m["spools"]):
        spool_ob.rotation_euler.z = side * 0.22 * typed_so_far
        key(spool_ob, "rotation_euler", f, 2)

    # Leuchtzeichen der Schleife und der Schein über dem Typenkorb
    pulse = sum(math.exp(-(f - s) / 5) for s in STRIKES if f >= s)
    for i, (ob, start) in enumerate(zip(drifting, DRIFT)):
        age = (f - FILM - start) % LOOP
        if f - age >= REGIME and age <= LIFE:
            show(ob, f, flight(i + 3, (0, 1, 0, 2)[i % 4], age))
            pulse += 0.45 * math.exp(-age / 6)
        else:
            hide(ob, f)
    glow_light.data.energy = 2 + 7 * pulse
    key(glow_light.data, "energy", f)
    lamp_light.data.energy = 185 * (1 + 0.025 * math.sin(phase * 2) + 0.015 * math.sin(phase * 5 + 1))
    key(lamp_light.data, "energy", f)
    pendulum.rotation_euler.y = 0.4 * math.sin(phase * 2)
    key(pendulum, "rotation_euler", f, 1)

    # Kamera: erst dicht an den Tasten, dann im Bogen nach vorn und hinauf zum Schlussbild
    t = min(f / MOVE, 1)
    pos, look = Vector(spline(CAM, t)), Vector(spline(AIM, t))
    quat = (look - pos).to_track_quat("-Z", "Y")
    e = quat.to_euler("XYZ", prev) if prev else quat.to_euler()
    prev = e
    cam.location, cam.rotation_euler = pos, e
    cam_data.lens = 42 - 7 * float(smooth(0.15, 1, t))
    focus = look.lerp(Vector((look.x, 0.0, 1.2)), float(smooth(0.3, 1, t)))
    cam_data.dof.focus_distance = (focus - pos).length
    cam_data.dof.aperture_fstop = 0.5 + 0.5 * float(smooth(0.2, 1, t))
    key(cam, "location", f), key(cam, "rotation_euler", f), key(cam_data, "lens", f)
    key(cam_data.dof, "focus_distance", f), key(cam_data.dof, "aperture_fstop", f)

render(exposure=0.6)

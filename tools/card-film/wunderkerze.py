"""Baut und rendert den Kartenfilm "Wunderkerze": eine gezeichnete Winternacht wie aus einem Bilderbuch.

Anders als die übrigen Karten ist diese nicht plastisch, sondern flächig: Alles besteht aus farbigen Papierflächen,
die in Schichten hintereinander stehen (Himmel, Berge, Hügel, Feld mit Haus, Bach mit Holzbrücke, Ufer, Tannen vorn).
Nichts wird beleuchtet, jede Fläche zeigt genau ihre Farbe, darüber liegt eine Papierstruktur. Die Kamera fährt nur
zurück, dabei verschieben sich die Schichten gegeneinander wie in einem Papiertheater.

Ablauf: Ein Paar steht auf der Brücke, jeder hält eine Wunderkerze. Eine Sternschnuppe fällt vom Himmel und zündet
die erste (Bild 48), an ihr entzündet sich die zweite (108). Im Haus gehen die Fenster an (144, 156, 168), am
Geländer läuft eine Lichterkette entlang (180 bis 216). Die beiden heben die Wunderkerzen und kreuzen sie über den
Köpfen (228 bis 258), ein Funke steigt auf (264) und zerspringt bei Bild 288 (9,6 s, Gruß) zum ersten feinen
goldenen Feuerwerk. Alle Zeiten liegen auf einem Raster von 12 Bildern (0,4 s), die Musik in tools/card-music
richtet sich danach: beide Seiten nur gemeinsam ändern.

Maße: Eine Einheit ist ein Neuntel der Bildhöhe im Querformat (16 × 9 Einheiten, hoch 9,6 × 12,8). Alle Orte sind
Orte im Schlussbild, von links unten gemessen. Wie weit hinten ein Blatt steht, ändert im Schlussbild nichts, nur
die Verschiebung während der Fahrt.

Aufruf wie bei den anderen Szenen, siehe bausteine.py. Das eigene Feuerwerk hier ist gezeichnet (Striche und
Punkte), feuerwerk.py wird nicht gebraucht.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bausteine import *  # noqa: E402,F403  bringt auch bpy, math, np und Vector mit

rng = np.random.default_rng(2027)
tall = opt.format == "tall"
W, H = (9.6, 12.8) if tall else (16.0, 9.0)
LENS = 50.0
D = H * LENS / 24.0  # Abstand der Schlusskamera von der Bildebene
MID = np.array([W / 2, H / 2])
TAU = 2 * math.pi

# ---------------------------------------------------------------- Zeitplan (Bilder, Raster 12 = 0,4 s)
FLIGHT = 216  # so lange fährt die Kamera zurück
STAR = (24, 48)  # die Sternschnuppe fällt
LIGHT1, LIGHT2 = 48, 108  # die erste und die zweite Wunderkerze brennen
TOUCH = (84, 108)  # die Spitzen wandern zueinander
WINDOWS = (144, 156, 168)
CHAIN = (180, 216)  # die Lichterkette am Geländer geht an, von links nach rechts
RAISE = (228, 258)  # beide heben die Wunderkerzen
SPARK = 264  # der Funke löst sich
BURST = 288  # 9,6 s: erstes Feuerwerk, der Gruß erscheint

# ---------------------------------------------------------------- Bildaufbau je Format
# M ist die Wasserlinie unter der Brückenmitte. Im Querformat liegt das Motiv links (der Gruß steht rechts),
# im Hochformat in der Mitte und in den unteren 57 % (schmale Handys zeigen nur die mittleren zwei Drittel).
if tall:
    M = np.array([4.75, 2.95])
    HORIZON = 5.45
    HOUSE = (2.75, 4.72, 0.8)
    START = (0.56, (4.75, 5.0))  # Abstand der Kamera am Anfang (Anteil von D) und Bildmitte
else:
    M = np.array([5.95, 2.15])
    HORIZON = 4.3
    HOUSE = (2.3, 3.66, 0.9)  # auf Bildschirmen im Format 4:3 fehlen links 1,4 Einheiten: Haus und Mond stehen rechts davon
    START = (0.5, (5.95, 3.75))


# ---------------------------------------------------------------- Farben
def col(code, alpha=1.0):
    """Farbe aus #rrggbb, umgerechnet in lineare Werte."""
    v = np.array([int(code[i:i + 2], 16) for i in (1, 3, 5)]) / 255
    return (*np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4), alpha)


def blend(a, b, t):
    return tuple(np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t)


def fade(color, alpha):
    return (*color[:3], alpha)


SNOW, SNOW_SHADE, SNOW_DEEP = col("#f2f6ff"), col("#bccaf0"), col("#98a9dc")
NEEDLE, NEEDLE_DARK, TRUNK = col("#17394a"), col("#0f2837"), col("#3a2a33")
WATER, WATER_FAR, RIPPLE = col("#111a45"), col("#27376f"), col("#42549a")
WOOD, WOOD_DARK, WOOD_LIGHT = col("#6b4632"), col("#3d2824"), col("#8d6043")
WARM, WARM_CORE, AMBER = col("#ffd27a"), col("#fff2c8"), col("#ffb04a")
GOLDS = [col("#f9e0a0"), col("#f1c56b"), col("#fff0c8"), col("#f5bf95")]


# ---------------------------------------------------------------- Kurven
def curve(points, steps=6, closed=False):
    """Weiche Linie durch die Punkte (Catmull-Rom)."""
    p = np.asarray(points, float)
    ext = np.vstack([p[-1], p, p[0], p[1]]) if closed else np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    u = np.linspace(0, 1, steps, endpoint=False)[:, None]
    out = []
    for i in range(len(p) if closed else len(p) - 1):
        p0, p1, p2, p3 = ext[i:i + 4]
        out.append(0.5 * (2 * p1 + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u ** 2 + (3 * p1 - p0 - 3 * p2 + p3) * u ** 3))
    out = np.vstack(out)
    return out if closed else np.vstack([out, p[-1]])


def wob(points, amount=0.012, scale=3.0, seed=0.0):
    """Verwackelt eine Linie leicht, wie mit der Hand gezogen oder mit der Schere geschnitten."""
    p = np.asarray(points, float)
    shift = np.array([[noise.noise(Vector((x * scale, y * scale, seed))), noise.noise(Vector((x * scale, y * scale, seed + 7.3)))] for x, y in p])
    return p + shift * amount


def arc(center, radius, a0, a1, n=16):
    a = np.radians(np.linspace(a0, a1, n))
    r = np.broadcast_to(np.asarray(radius, float), (2,))
    return np.asarray(center, float) + np.stack([np.cos(a) * r[0], np.sin(a) * r[1]], 1)


def part(path, frac):
    """Anfang einer Linie bis zum Anteil frac ihrer Länge."""
    p = np.asarray(path, float)
    length = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    stop = frac * length[-1]
    keep = p[length < stop]
    end = np.array([np.interp(stop, length, p[:, k]) for k in range(2)])
    return np.vstack([keep, end])


def zig(a, b, teeth, depth, r):
    """Zackenlinie von a nach b, die Zacken hängen nach unten."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    out = []
    for i in range(1, 2 * teeth):
        p = a + (b - a) * (i + r.uniform(-0.25, 0.25)) / (2 * teeth)
        out.append(p - (0, depth * r.uniform(0.6, 1.2)) if i % 2 else p + (0, depth * r.uniform(0.0, 0.3)))
    return np.array(out)


# ---------------------------------------------------------------- Material
# Was eine Lasur oder ein Funke je Punkt wissen muss, zu Vektoren gebündelt. Erklärt wird es bei den Materialien.
PACK = {"lasur": {"puls": ("takt", "phase", "tief"), "schein": ("ab", "blende", "hell")},
        "funken": {"zeit": ("geboren", "dauer", "periode"), "lauf": ("s", "kopf", "potenz"), "form": ("weit", "laenge", "ero"),
                   "rand": ("weich", "aus", "ab_"), "licht": ("glitzer", "zufall", "hell_")}}
WHERE = {name: (pack, i) for packs in PACK.values() for pack, names in packs.items() for i, name in enumerate(names)}


def nodes_of(name):
    mat = bpy.data.materials.new(name)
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

    split = {}

    def attribute(name_, output="Fac"):
        """Wert je Punkt. Die einzelnen Zahlen stecken zu dritt in Vektoren (PACK), EEVEE erlaubt nur wenige Attribute."""
        if name_ in WHERE:
            pack, index = WHERE[name_]
            if pack not in split:
                node, parts = n.new("ShaderNodeAttribute"), n.new("ShaderNodeSeparateXYZ")
                node.attribute_name = pack
                l.new(node.outputs["Vector"], parts.inputs[0])
                split[pack] = parts
            return split[pack].outputs[index]
        node = n.new("ShaderNodeAttribute")
        node.attribute_name = name_
        return node.outputs[output]

    return mat, n, l, calc, attribute


def see_through(mat, n, l, color, alpha):
    """Fläche, die ihre Farbe zeigt und mit alpha deckt."""
    glow, clear, both, out = (n.new(kind) for kind in ("ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeOutputMaterial"))
    l.new(color, glow.inputs["Color"])
    l.new(alpha, both.inputs[0])
    l.new(clear.outputs[0], both.inputs[1])
    l.new(glow.outputs[0], both.inputs[2])
    l.new(both.outputs[0], out.inputs["Surface"])
    mat.surface_render_method = "BLENDED"
    mat.use_backface_culling = False


def flat_material():
    """Deckende Farbe ohne Licht und Schatten. Ein wolkiges Rauschen macht sie leicht fleckig wie Gouache."""
    mat, n, l, calc, attribute = nodes_of("Farbe")
    out, glow = n.new("ShaderNodeOutputMaterial"), n.new("ShaderNodeEmission")
    where = attribute("Ort", "Vector")
    cloud, grain = n.new("ShaderNodeTexNoise"), n.new("ShaderNodeTexNoise")
    cloud.inputs["Scale"].default_value, cloud.inputs["Detail"].default_value = 1.1, 3
    grain.inputs["Scale"].default_value, grain.inputs["Detail"].default_value = 13, 2
    l.new(where, cloud.inputs["Vector"])
    l.new(where, grain.inputs["Vector"])
    factor = calc("ADD", calc("MULTIPLY_ADD", cloud.outputs["Fac"], 0.2, 0.9), calc("MULTIPLY_ADD", grain.outputs["Fac"], 0.1, -0.05))
    scale = n.new("ShaderNodeVectorMath")
    scale.operation = "SCALE"
    l.new(attribute("Farbe", "Color"), scale.inputs[0])
    l.new(factor, scale.inputs["Scale"])
    l.new(scale.outputs[0], glow.inputs["Color"])
    l.new(glow.outputs[0], out.inputs["Surface"])
    return mat


def glaze_material():
    """Lasur: durchscheinende Farbe für Lichtschein, Sterne und Glitzern. Attribute je Punkt:

    takt, phase, tief: Die Fläche pulsiert takt-mal je Schleife (ganze Zahl), tief ist der Anteil, um den sie abdunkelt
    ab, blende: vor Bild ab unsichtbar, danach blendet sie über blende Bilder ein
    hell: Helligkeit, über 1 strahlt sie über ihre Ränder
    """
    mat, n, l, calc, attribute = nodes_of("Lasur")
    frame = n.new("ShaderNodeValue")
    frame.name = "Bild"
    shown = calc("MINIMUM", calc("MAXIMUM", calc("DIVIDE", calc("SUBTRACT", frame.outputs[0], attribute("ab")), attribute("blende")), 0.0), 1.0)
    wave = calc("SINE", calc("ADD", calc("MULTIPLY", calc("MULTIPLY", frame.outputs[0], attribute("takt")), TAU / LOOP), attribute("phase")))
    pulse = calc("SUBTRACT", 1.0, calc("MULTIPLY", attribute("tief"), calc("MULTIPLY_ADD", wave, -0.5, 0.5)))
    alpha = calc("MULTIPLY", calc("MULTIPLY", shown, pulse), attribute("Farbe", "Alpha"))
    scale = n.new("ShaderNodeVectorMath")
    scale.operation = "SCALE"
    l.new(attribute("Farbe", "Color"), scale.inputs[0])
    l.new(attribute("hell"), scale.inputs["Scale"])
    see_through(mat, n, l, scale.outputs[0], alpha)
    return mat


def fire_material():
    """Gezeichnete Lichtspuren: Striche, die von s = 0 nach s = 1 wachsen und sich von hinten wieder auflösen.

    geboren, dauer, periode, ab: Zündbild, Brenndauer, Abstand der Wiederholung, vor Bild ab bleibt alles dunkel
    s: Stelle auf dem Strich. Sichtbar ist, was zwischen Ende und Kopf liegt.
    kopf, potenz, weit: Der Kopf läuft im Anteil kopf der Brenndauer von 0 bis weit, potenz bremst ihn zum Schluss ab
    laenge: Der Strich ist höchstens so lang (9 = unbegrenzt). ero = 1: Er löst sich von der Mitte her auf.
    weich: Breite des weichen Rands an Kopf und Ende. aus: Ab diesem Anteil der Brenndauer verblasst alles.
    glitzer, zufall, hell: Anteil des Funkelns, Zufallszahl dafür, Helligkeit
    """
    mat, n, l, calc, attribute = nodes_of("Funken")
    frame = n.new("ShaderNodeValue")
    frame.name = "Bild"
    period = attribute("periode")
    # Ein Viertelbild Vorsprung: Sonst entscheidet im Zündbild selbst die Rundung, ob schon etwas zu sehen ist.
    local = calc("MODULO", calc("ADD", calc("SUBTRACT", calc("ADD", frame.outputs[0], 0.25), attribute("geboren")), calc("MULTIPLY", period, 10.0)), period)
    age = calc("DIVIDE", local, attribute("dauer"))
    run = calc("MINIMUM", calc("DIVIDE", age, attribute("kopf")), 1.0)
    head = calc("MULTIPLY", calc("SUBTRACT", 1.0, calc("POWER", calc("SUBTRACT", 1.0, run), attribute("potenz"))), attribute("weit"))
    wear = n.new("ShaderNodeMapRange")
    wear.interpolation_type = "SMOOTHSTEP"
    wear.inputs["From Min"].default_value, wear.inputs["From Max"].default_value = 0.3, 0.92
    l.new(age, wear.inputs[0])
    tail = calc("MAXIMUM", calc("SUBTRACT", head, attribute("laenge")), calc("MULTIPLY", wear.outputs[0], attribute("ero")))
    s, soft = attribute("s"), attribute("weich")
    front = calc("MINIMUM", calc("MAXIMUM", calc("ADD", calc("DIVIDE", calc("SUBTRACT", head, s), soft), 1.0), 0.0), 1.0)
    back = calc("MINIMUM", calc("MAXIMUM", calc("DIVIDE", calc("SUBTRACT", s, tail), soft), 0.0), 1.0)
    out = n.new("ShaderNodeMapRange")
    out.interpolation_type = "SMOOTHSTEP"
    out.inputs["From Max"].default_value, out.inputs["To Min"].default_value, out.inputs["To Max"].default_value = 1.0, 1.0, 0.0
    l.new(age, out.inputs[0])
    l.new(attribute("aus"), out.inputs["From Min"])
    alive = calc("MULTIPLY", calc("GREATER_THAN", frame.outputs[0], attribute("ab_")), calc("LESS_THAN", age, 1.0))
    flick = calc("MULTIPLY_ADD", calc("SINE", calc("MULTIPLY_ADD", local, 2.1, calc("MULTIPLY", attribute("zufall"), 40.0))), 0.5, 0.5)
    sparkle = calc("SUBTRACT", 1.0, calc("MULTIPLY", attribute("glitzer"), flick))
    alpha = calc("MULTIPLY", calc("MULTIPLY", calc("MULTIPLY", front, back), calc("MULTIPLY", out.outputs[0], alive)), calc("MULTIPLY", sparkle, attribute("Farbe", "Alpha")))
    scale = n.new("ShaderNodeVectorMath")
    scale.operation = "SCALE"
    l.new(attribute("Farbe", "Color"), scale.inputs[0])
    l.new(attribute("hell_"), scale.inputs["Scale"])
    see_through(mat, n, l, scale.outputs[0], alpha)
    return mat


FLAT, GLAZE, FIRE = flat_material(), glaze_material(), fire_material()
MATERIALS = {"deck": FLAT, "lasur": GLAZE, "funken": FIRE}
DEFAULTS = dict(takt=0, phase=0, tief=0, ab=-9999, blende=1, hell=1, geboren=0, dauer=60, periode=4800, s=0, kopf=0.35, potenz=2,
                weit=1, laenge=9, ero=0, weich=0.04, aus=0.7, glitzer=0, zufall=0)
ATTR = {"deck": (), "lasur": ("takt", "phase", "tief", "ab", "blende", "hell"),
        "funken": ("geboren", "dauer", "periode", "ab", "s", "kopf", "potenz", "weit", "laenge", "ero", "weich", "aus", "glitzer", "zufall", "hell")}
assert all({n_.rstrip("_") for names in PACK[kind].values() for n_ in names} == set(ATTR[kind]) for kind in PACK)


# ---------------------------------------------------------------- Blätter
SHEETS = []


class Sheet:
    """Ein Blatt des Papiertheaters. depth sagt, wie weit es hinter der Bildebene steht (Vielfache von D, vorn negativ).

    Gezeichnet wird in Bildkoordinaten des Schlussbilds. Was später gezeichnet wird, liegt obenauf: Jede Form
    bekommt eine eigene, hauchdünne Schicht vor der letzten. Mit pivot dreht sich das Blatt um diesen Punkt
    (für Arme und Köpfe), mit parent hängt es an einem anderen Blatt.
    """

    def __init__(self, name, depth, pivot=None, parent=None):
        self.name, self.base, self.eps, self.slot, self.parent = name, depth * D, 0.0006 * (1 + depth) ** 2, 0, parent
        self.seed = rng.uniform(0, 50)
        self.geo = {kind: dict(v=[], f=[], c=[], o=[], n=0, a={a: [] for a in ATTR[kind]}) for kind in ATTR}
        self.origin = self.world(np.asarray(MID if pivot is None else pivot, float)[None], self.base)[0]
        self.ob = None
        SHEETS.append(self)

    @staticmethod
    def world(points, y):
        p, k = np.asarray(points, float), (D + y) / D
        return np.stack([MID[0] + (p[:, 0] - MID[0]) * k, np.full(len(p), y), MID[1] + (p[:, 1] - MID[1]) * k], 1)

    def add(self, points, faces, colors, kind=None, **attrs):
        p = np.asarray(points, float).reshape(-1, 2)
        c = np.asarray(colors, float)
        c = np.broadcast_to(c, (len(p), 4)).copy() if c.ndim == 1 else c
        if kind is None:
            kind = "funken" if "geboren" in attrs else "lasur" if attrs or c[:, 3].min() < 1 else "deck"
        self.slot += 1
        g = self.geo[kind]
        g["v"].append(self.world(p, self.base - self.slot * self.eps) - self.origin)
        g["f"].extend([[i + g["n"] for i in face] for face in faces])
        g["c"].append(c)
        g["o"].append(np.column_stack([p, np.full(len(p), self.seed)]))
        for a in ATTR[kind]:
            g["a"][a].append(np.broadcast_to(np.asarray(attrs.get(a, DEFAULTS[a]), float), (len(p),)).copy())
        g["n"] += len(p)

    # ------------------------------------------------------------ Formen
    def fill(self, points, color, **attrs):
        """Fläche mit beliebig vielen Ecken in einer Farbe."""
        self.add(points, [list(range(len(points)))], color, **attrs)

    def band(self, a, b, color_a, color_b=None, **attrs):
        """Streifen zwischen zwei Linien gleicher Punktzahl, die Farbe läuft von a nach b."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        n = len(a)
        ca = np.broadcast_to(np.asarray(color_a, float), (n, 4))
        cb = ca if color_b is None else np.broadcast_to(np.asarray(color_b, float), (n, 4))
        attrs = {k: np.tile(v, 2) if np.ndim(v) else v for k, v in attrs.items()}
        self.add(np.vstack([a, b]), [[i, i + 1, n + i + 1, n + i] for i in range(n - 1)], np.vstack([ca, cb]), **attrs)

    def stroke(self, path, width, color, **attrs):
        """Strich entlang einer Linie. width und color dürfen je Punkt verschieden sein."""
        p = np.asarray(path, float)
        t = np.gradient(p, axis=0)
        t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9
        side = np.stack([-t[:, 1], t[:, 0]], 1) * (np.broadcast_to(np.asarray(width, float), (len(p),)) / 2)[:, None]
        self.band(p + side, p - side, color, **attrs)

    def disc(self, center, radius, color, n=18, **attrs):
        self.fill(arc(center, radius, 0, 360 - 360 / n, n), color, **attrs)

    def glow(self, center, radius, color, alpha, rings=7, power=1.7, n=36, **attrs):
        """Weicher Schein: in der Mitte deckt er mit alpha, zum Rand hin gar nicht mehr."""
        r = np.broadcast_to(np.asarray(radius, float), (2,))
        a = np.linspace(0, TAU, n, endpoint=False)
        unit = np.stack([np.cos(a) * r[0], np.sin(a) * r[1]], 1)
        pts, cols = [np.asarray(center, float)[None]], [np.array([[*color[:3], alpha]])]
        for k in range(1, rings + 1):
            pts.append(center + unit * k / rings)
            cols.append(np.tile([*color[:3], alpha * (1 - k / rings) ** power], (n, 1)))
        faces = [[0, 1 + i, 1 + (i + 1) % n] for i in range(n)]
        for k in range(rings - 1):
            lo, hi = 1 + k * n, 1 + (k + 1) * n
            faces += [[lo + i, hi + i, hi + (i + 1) % n, lo + (i + 1) % n] for i in range(n)]
        self.add(np.vstack(pts), faces, np.vstack(cols), kind=attrs.pop("kind", None) or ("funken" if "geboren" in attrs else "lasur"), **attrs)

    def sparkle(self, center, size, color, thin=0.14, **attrs):
        """Stern mit vier Strahlen."""
        c, k = np.asarray(center, float), size * thin
        self.fill(c + np.array([(0, size), (k, k), (size, 0), (k, -k), (0, -size), (-k, -k), (-size, 0), (-k, k)]), color, **attrs)

    # ------------------------------------------------------------ Bau
    def build(self):
        self.ob = bpy.data.objects.new(self.name, None)
        scene.collection.objects.link(self.ob)
        self.ob.parent = self.parent.ob if self.parent else None
        self.ob.location = self.origin - self.parent.origin if self.parent else self.origin
        for kind, g in self.geo.items():
            if not g["n"]:
                continue
            me = bpy.data.meshes.new(f"{self.name} {kind}")
            me.from_pydata(np.concatenate(g["v"]).tolist(), [], g["f"])
            me.color_attributes.new("Farbe", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.concatenate(g["c"]).ravel())
            for pack, names in PACK.get(kind, {}).items():
                values = np.column_stack([np.concatenate(g["a"][a.rstrip("_")]) for a in names])
                me.attributes.new(pack, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", values.ravel())
            if kind == "deck":
                me.attributes.new("Ort", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.concatenate(g["o"]).ravel())
            me.materials.append(MATERIALS[kind])
            ob = bpy.data.objects.new(me.name, me)
            ob.parent = self.ob
            scene.collection.objects.link(ob)

    def turn(self, angle, f):
        """Dreht das Blatt im Bild gegen den Uhrzeigersinn (Bogenmaß) und hält das im Bild f fest."""
        self.ob.rotation_euler = (0, -angle, 0)
        key(self.ob, "rotation_euler", f)


# ---------------------------------------------------------------- Himmel
sky = Sheet("Himmel", 30)
STOPS = [(-1.5, "#eebb9f"), (0.55, "#c48a95"), (1.2, "#8a5d8c"), (1.9, "#574381"), (2.7, "#2f336e"), (3.7, "#172250"), (4.9, "#0c1639"), (H + 4 - HORIZON, "#080f2c")]
for (y0, c0), (y1, c1) in zip(STOPS, STOPS[1:]):
    sky.band([(-W, HORIZON + y0), (2 * W, HORIZON + y0)], [(-W, HORIZON + y1), (2 * W, HORIZON + y1)], col(c0), col(c1))
# Dunstschleier über den Bergen, mit breitem Pinsel gezogen
for k in range(7):
    y = HORIZON + rng.uniform(1.0, 2.6)
    x = rng.uniform(-1, W - 2)
    length = rng.uniform(2.5, 6)
    line = curve([(x, y), (x + length * 0.3, y + rng.uniform(-0.05, 0.05)), (x + length * 0.7, y + rng.uniform(-0.05, 0.05)), (x + length, y)], 6)
    u = np.linspace(0, 1, len(line))
    sky.stroke(line, 0.05 + 0.22 * np.sin(u * math.pi) ** 0.7, np.column_stack([np.tile(col("#d9a3b0")[:3], (len(line), 1)), 0.16 * np.sin(u * math.pi)]))
# Sterne: Punkte, einige mit vier Strahlen. Sie funkeln in ganzen Takten der Schleife.
STAR_COLOR = col("#fff6e0")
count = 0
while count < (120 if tall else 130):
    x, y = rng.uniform(-0.3, W + 0.3), rng.uniform(HORIZON + 1.3, H + 0.2)
    if rng.random() > smooth(HORIZON + 1.2, HORIZON + 3.2, y) * 0.9 + 0.1:
        continue
    count += 1
    size = 0.01 + 0.02 * rng.random() ** 3
    sky.disc((x, y), size, fade(STAR_COLOR, rng.uniform(0.55, 1.0)), 8, takt=int(rng.integers(1, 5)), phase=rng.uniform(0, TAU), tief=rng.uniform(0.2, 0.7), hell=1.1)
for _ in range(9 if tall else 13):
    x, y = rng.uniform(0.3, W - 0.3), rng.uniform(HORIZON + 2.3, H - 0.3)
    sky.sparkle((x, y), rng.uniform(0.05, 0.1), STAR_COLOR, takt=int(rng.integers(1, 4)), phase=rng.uniform(0, TAU), tief=0.75, hell=1.25)

# Mondsichel, tief über den Bergen: Sie liegt wie eine Schale
MOON = (3.65, HORIZON + 3.75) if not tall else (2.2, HORIZON + 2.75)
sky.glow(MOON, 1.1, col("#fff1d0"), 0.16, power=2.2)
sky.glow(MOON, 0.5, col("#fff1d0"), 0.16, power=1.5)
turn_ = math.radians(-38)
spin = np.array([[math.cos(turn_), -math.sin(turn_)], [math.sin(turn_), math.cos(turn_)]])
outer, inner = arc((0, 0), 0.3, 57.5, 302.5, 40), arc((0.13, 0), 0.255, 83, 277, 40)  # zwei Kreise, die sich an den Spitzen treffen
sky.band(outer @ spin.T + MOON, inner @ spin.T + MOON, col("#fff3d6"), hell=1.15)


# ---------------------------------------------------------------- Berge
def mountain_range(sh, peaks, base, body, lit, snow, snow_dim, seed, cap=0.45, jag=0.05):
    """Bergkette aus Flächen: Die linke Flanke jedes Gipfels liegt im Mondlicht, oben sitzt eine gezackte Schneekappe."""
    r = np.random.default_rng(seed)
    peaks = [np.array(p, float) for p in sorted(peaks)]

    def slope(a, b):
        steps = max(2, int(np.linalg.norm(b - a) / 0.45))
        pts = [a + (b - a) * (i / steps) + (0 if i in (0, steps) else r.normal(0, jag, 2)) for i in range(steps + 1)]
        return np.array(pts)

    feet = [np.array([peaks[0][0] - (peaks[0][1] - base) * r.uniform(1.3, 1.8), base])]
    for a, b in zip(peaks, peaks[1:]):
        low = min(a[1], b[1])
        feet.append(np.array([a[0] + (b[0] - a[0]) * np.clip(0.5 + 0.35 * (a[1] - b[1]) / (low - base + 0.3), 0.25, 0.75), base + (low - base) * r.uniform(0.2, 0.5)]))
    feet.append(np.array([peaks[-1][0] + (peaks[-1][1] - base) * r.uniform(1.3, 1.8), base]))
    lefts = [slope(p, feet[i]) for i, p in enumerate(peaks)]
    rights = [slope(p, feet[i + 1]) for i, p in enumerate(peaks)]
    ridge = np.vstack([np.vstack([lefts[i][::-1], rights[i][1:]]) for i in range(len(peaks))])
    sh.fill(np.vstack([ridge, [(ridge[-1][0], base - 3), (ridge[0][0], base - 3)]]), body)
    for i, p in enumerate(peaks):
        foot = np.array([p[0] + (feet[i + 1][0] - p[0]) * r.uniform(0.12, 0.38), base - 3])
        spine = slope(p, np.array([foot[0], base]))
        sh.fill(np.vstack([lefts[i], [(feet[i][0], base - 3), foot], spine[::-1][:-1]]), lit)
        k = cap * r.uniform(0.8, 1.15)
        left, mid, right = part(lefts[i], k), part(spine, k * r.uniform(0.9, 1.2) * (p[1] - base) / np.linalg.norm(spine[-1] - p)), part(rights[i], k * r.uniform(0.7, 1.0))
        depth = 0.1 * (p[1] - base)
        sh.fill(np.vstack([left, zig(left[-1], mid[-1], 2, depth, r), mid[::-1][:-1]]), snow)
        sh.fill(np.vstack([mid, zig(mid[-1], right[-1], 2, depth, r), right[::-1][:-1]]), snow_dim)


far_range = Sheet("Berge hinten", 6)
near_range = Sheet("Berge vorn", 4)
if tall:
    mountain_range(far_range, [(0.2, HORIZON + 1.3), (2.7, HORIZON + 1.85), (5.3, HORIZON + 1.45), (7.6, HORIZON + 2.0), (10.0, HORIZON + 1.3)], HORIZON - 0.3, col("#8079b8"), col("#9f99d3"), col("#e9e5fa"), col("#bfbbe6"), 3)
    mountain_range(near_range, [(-0.6, HORIZON + 0.9), (1.5, HORIZON + 1.2), (3.9, HORIZON + 0.8), (6.4, HORIZON + 1.3), (9.0, HORIZON + 1.0)], HORIZON - 0.4, col("#55549a"), col("#6f6eb6"), col("#d9daf7"), col("#a0a2da"), 5)
else:
    mountain_range(far_range, [(-0.5, HORIZON + 1.3), (2.9, HORIZON + 2.05), (6.4, HORIZON + 1.5), (9.3, HORIZON + 2.15), (12.7, HORIZON + 1.55), (16.2, HORIZON + 1.9)], HORIZON - 0.3, col("#8079b8"), col("#9f99d3"), col("#e9e5fa"), col("#bfbbe6"), 3)
    mountain_range(near_range, [(0.9, HORIZON + 1.05), (4.5, HORIZON + 1.3), (7.7, HORIZON + 0.85), (11.0, HORIZON + 1.35), (14.4, HORIZON + 1.0), (17.2, HORIZON + 1.3)], HORIZON - 0.4, col("#55549a"), col("#6f6eb6"), col("#d9daf7"), col("#a0a2da"), 5)


# ---------------------------------------------------------------- Tannen
def fir(sh, x, y, h, tiers=5, wide=0.4, seed=0, needle=NEEDLE, dark=NEEDLE_DARK, snow=SNOW, shade=SNOW_SHADE, lean=0.0, detail=2, lobes=5):
    """Gezeichnete Tanne: Stufen aus Zweigen, auf jeder liegt Schnee. detail 0 ist ein Schattenriss für die Ferne."""
    r = np.random.default_rng(seed)
    if detail == 0:
        pts, lefts = [(x, y + h)], []
        for i in range(3):
            t0, t1 = 0.28 + 0.24 * i, 0.5 + 0.25 * i
            pts += [(x + wide * h * t1 * 0.62, y + h * (1 - t1)), (x + wide * h * t0 * 0.3, y + h * (1 - t1) + 0.02 * h)]
            lefts += [(x - wide * h * t0 * 0.3, y + h * (1 - t1) + 0.02 * h), (x - wide * h * t1 * 0.62, y + h * (1 - t1))]
        pts += [(x + 0.03 * h, y + h * 0.2), (x + 0.03 * h, y), (x - 0.03 * h, y), (x - 0.03 * h, y + h * 0.2)] + lefts[::-1]
        sh.fill(pts, needle)
        for i in range(3):
            t1, top = 0.5 + 0.25 * i, 0.22 + 0.25 * i
            sh.fill([(x - 0.01 * h, y + h * (1 - top)), (x - wide * h * t1 * 0.6, y + h * (1 - t1) + 0.01 * h), (x - wide * h * t1 * 0.25, y + h * (1 - t1) + 0.07 * h), (x + wide * h * t1 * 0.2, y + h * (1 - t1) + 0.1 * h)], snow)
        return
    sh.fill([(x - 0.035 * h, y - 0.02 * h), (x + 0.035 * h, y - 0.02 * h), (x + 0.02 * h, y + 0.25 * h), (x - 0.02 * h, y + 0.25 * h)], TRUNK)
    for i in range(tiers):
        t = i / (tiers - 1)
        bottom = y + h * (0.1 + 0.68 * i / tiers)
        top = y + h if i == tiers - 1 else bottom + h * (0.44 - 0.14 * t)
        cx = x + lean * (bottom - y)
        half = wide * h * (1 - 0.74 * t) * r.uniform(0.92, 1.08)
        tall_ = top - bottom
        n_ = lobes if i < tiers - 2 else 3
        low = [(cx + half * (2 * j / (2 * n_) - 1), bottom + (0.11 * tall_ if j % 2 else -0.02 * tall_) + r.normal(0, 0.008 * tall_)) for j in range(1, 2 * n_)]
        left_tip, right_tip = (cx - half, bottom + 0.05 * tall_), (cx + half, bottom + 0.05 * tall_)
        right = [(cx + half * 0.5, bottom + 0.4 * tall_), (cx + half * 0.16, bottom + 0.8 * tall_)]
        left = [(cx - half * 0.16, bottom + 0.8 * tall_), (cx - half * 0.5, bottom + 0.4 * tall_)]
        apex = (cx + lean * tall_, top)
        outline = curve([left_tip, *low, right_tip, *right, apex, *left], 3, closed=True)
        sh.fill(outline, needle)
        if detail > 1:  # die rechte Hälfte liegt im Schatten
            mid = [(cx + 0.04 * half, bottom + 0.1 * tall_), (cx + 0.02 * half, bottom + 0.5 * tall_)]
            sh.fill(curve([apex, *mid, *low[n_:], right_tip, *right], 3, closed=True), dark)
        # Schnee: von der Spitze an beiden Seiten herab, unten hängt er in Lappen
        down_l, down_r = r.uniform(0.3, 0.5), r.uniform(0.15, 0.4)
        sl = [(cx - half * (1 - down_l) * 0.96, bottom + tall_ * (0.06 + 0.5 * down_l)), (cx - half * 0.45, bottom + tall_ * 0.47)]
        sr = [(cx + half * 0.45, bottom + tall_ * 0.47), (cx + half * (1 - down_r) * 0.96, bottom + tall_ * (0.06 + 0.5 * down_r))]
        hang = [(cx + half * u, bottom + tall_ * (0.3 + 0.16 * math.cos(u * 7 + i) - 0.12 * abs(u)) + r.normal(0, 0.03 * tall_)) for u in (0.42, 0.15, -0.14, -0.42)]
        cap = np.array([apex, (cx + half * 0.15, bottom + tall_ * 0.82), *sr, *hang, *sl, (cx - half * 0.15, bottom + tall_ * 0.82)])
        if detail > 1:
            under = cap.copy()
            under[2:8, 1] -= 0.055 * tall_ + 0.008 * h
            sh.fill(curve(under, 3, closed=True), shade)
        sh.fill(curve(cap, 3, closed=True), snow)


# ---------------------------------------------------------------- Hügel und fernes Dorf
def hill(sh, points, top, bottom, drop=1.6):
    line = curve(points, 8)
    sh.band(line, line - (0, drop), top, bottom)
    sh.band(line - (0, drop), line - (0, drop + 4), bottom)
    return line


def height_on(line, x):
    return float(np.interp(x, line[:, 0], line[:, 1]))


far_hill = Sheet("Hügel hinten", 2.2)
mid_hill = Sheet("Hügel Mitte", 1.2)
far_line = hill(far_hill, [(-3, HORIZON + 0.25), (W * 0.15, HORIZON + 0.5), (W * 0.4, HORIZON + 0.22), (W * 0.62, HORIZON + 0.48), (W * 0.85, HORIZON + 0.3), (W + 3, HORIZON + 0.55)], col("#8f96cf"), col("#a3acde"))
for k, x in enumerate(np.arange(-0.4, W + 0.6, 0.21)):
    if rng.random() < 0.82 and abs(x - M[0]) > 0.75:
        fir(far_hill, x + rng.uniform(-0.06, 0.06), height_on(far_line, x) - 0.04, rng.uniform(0.28, 0.52), seed=k, detail=0, needle=col("#3c4a80"), snow=col("#c9d1f2"), wide=0.5)

# Das Dorf am Fuß der Berge: nur Umrisse und Lichter. Von dort steigen später die fernen Raketen.
VILLAGE = W * (0.7 if tall else 0.66)
for k in range(7):
    x = VILLAGE + (k - 3) * 0.34 + rng.uniform(-0.06, 0.06)
    y = height_on(far_line, x) - 0.05
    w, h = rng.uniform(0.11, 0.16), rng.uniform(0.1, 0.15)
    if k == 3:  # Kirche mit spitzem Turm
        far_hill.fill([(x - 0.05, y), (x + 0.05, y), (x + 0.05, y + 0.3), (x, y + 0.52), (x - 0.05, y + 0.3)], col("#454a85"))
        far_hill.fill([(x - 0.05, y + 0.3), (x, y + 0.52), (x + 0.015, y + 0.44), (x - 0.02, y + 0.3)], col("#cfd6f5"))
        far_hill.disc((x, y + 0.2), 0.016, WARM, 8, hell=1.3, takt=2, phase=1.0, tief=0.3)
        continue
    far_hill.fill([(x - w, y), (x + w, y), (x + w, y + h), (x, y + h + 0.1), (x - w, y + h)], col("#4b4f8c"))
    far_hill.fill([(x - w - 0.02, y + h - 0.01), (x, y + h + 0.11), (x + w + 0.02, y + h - 0.01), (x + w, y + h + 0.025), (x, y + h + 0.15), (x - w, y + h + 0.025)], col("#d3daf6"))
    for dx in (-0.45, 0.4):
        if rng.random() < 0.8:
            far_hill.fill([(x + dx * w - 0.018, y + 0.035), (x + dx * w + 0.018, y + 0.035), (x + dx * w + 0.018, y + 0.08), (x + dx * w - 0.018, y + 0.08)], WARM, hell=1.25, takt=int(rng.integers(1, 4)), phase=rng.uniform(0, TAU), tief=0.25)
far_hill.glow((VILLAGE, height_on(far_line, VILLAGE) + 0.05), (1.6, 0.4), AMBER, 0.2)

mid_line = hill(mid_hill, [(-3, HORIZON + 0.1), (W * 0.2, HORIZON - 0.12), (W * 0.45, HORIZON + 0.16), (W * 0.7, HORIZON - 0.08), (W + 3, HORIZON + 0.2)], col("#a7b1e2"), col("#bcc7ee"))
for k, x in enumerate(np.arange(-0.5, W + 0.8, 0.34)):
    if rng.random() < 0.7 and abs(x - VILLAGE) > 0.5 and abs(x - M[0]) > 0.95:
        fir(mid_hill, x + rng.uniform(-0.1, 0.1), height_on(mid_line, x) - 0.06 - rng.uniform(0, 0.12), rng.uniform(0.5, 0.95), 4, seed=100 + k, detail=1, needle=col("#27426a"), snow=col("#dde4fa"), wide=0.42)


# ---------------------------------------------------------------- Feld mit Haus
field = Sheet("Feld", 0.55)
field_line = hill(field, [(-3, HORIZON - 0.25), (W * 0.25, HORIZON - 0.38), (W * 0.5, HORIZON - 0.2), (W * 0.8, HORIZON - 0.42), (W + 3, HORIZON - 0.2)], col("#c0cbf0"), col("#d3dcf7"), 1.2)


def house(sh, x, y, s):
    """Holzhaus am Bach, schräg von vorn: links der Giebel mit der Tür, rechts die Traufseite. Liefert die Orte
    der Fenster (für das Licht) und des Schornsteins (für den Rauch)."""
    P = lambda *p: np.asarray(p, float).reshape(-1, 2) * s + (x, y)
    wall, side, board, stone = col("#6f5068"), col("#5a4060"), col("#4b3554"), col("#8d8cba")
    eave, top, ridge = 0.78, 1.52, -0.62
    # Wände
    sh.fill(P((0.08, 0), (1.22, 0), (1.22, eave), (0.08, eave)), side)
    sh.fill(wob(P((-1.14, 0), (-0.1, 0), (-0.1, eave), (ridge, top), (-1.14, eave)), 0.01, 5), wall)
    sh.fill(P((-0.1, 0), (0.08, 0), (0.08, eave), (-0.1, eave)), side)
    for h in np.arange(0.13, eave, 0.13):  # Bretter
        sh.stroke(wob(P((-1.14, h), (-0.62, h), (-0.1, h)), 0.004, 9, h), 0.012 * s, board)
        sh.stroke(wob(P((-0.1, h), (0.55, h), (1.22, h)), 0.004, 9, h + 3), 0.012 * s, col("#49335a"))
    for h in np.arange(eave + 0.13, top - 0.2, 0.13):
        half = 0.52 * (top - h) / (top - eave)
        sh.stroke(P((ridge - half, h), (ridge + half, h)), 0.012 * s, board)
    sh.fill(P((-1.16, 0), (1.24, 0), (1.24, 0.1), (-1.16, 0.1)), stone)
    # Dach: die Fläche zur Traufe, dick verschneit. Unter dem Schnee schaut die dunkle Dachkante hervor.
    roof = P((ridge, top + 0.03), (0.86, top + 0.03), (1.36, eave - 0.06), (-0.06, eave - 0.06))
    sh.fill(P((ridge, top - 0.05), (0.86, top - 0.05), (1.36, eave - 0.14), (-0.06, eave - 0.14)), col("#33253f"))
    low = np.array([(u, eave - 0.07 + 0.03 * math.sin(u * 23) - 0.035 * abs(math.sin(u * 9.5 + 1))) for u in np.linspace(1.38, -0.08, 26)])
    sh.fill(np.vstack([P((ridge - 0.02, top + 0.06), (0.4, top + 0.09), (0.88, top + 0.05)), low * s + (x, y)]), SNOW)
    sh.fill(np.vstack([P((1.37, eave - 0.03), (-0.07, eave - 0.03)), low[::-1] * s + (x, y)]), SNOW_SHADE)
    # Giebelkanten mit Schnee
    for a, b in (((ridge, top), (-1.26, eave - 0.1)), ((ridge, top), (-0.02, eave - 0.1))):
        line = P(a, b)
        sh.stroke(line - (0, 0.05 * s), 0.07 * s, col("#33253f"))
        sh.stroke(curve([line[0] + (0, 0.05 * s), (line[0] + line[1]) / 2 + (0, 0.035 * s), line[1] + (0, 0.02 * s)], 5), [0.1 * s, 0.11 * s, 0.11 * s, 0.11 * s, 0.1 * s, 0.11 * s, 0.11 * s, 0.11 * s, 0.1 * s, 0.11 * s, 0.07 * s], SNOW)
    # Schornstein
    sh.fill(P((0.36, top - 0.18), (0.56, top - 0.18), (0.56, top + 0.32), (0.36, top + 0.32)), col("#6a4a5c"))
    sh.fill(P((0.46, top - 0.18), (0.56, top - 0.18), (0.56, top + 0.32), (0.46, top + 0.32)), col("#553a4f"))
    sh.fill(curve(P((0.32, top + 0.3), (0.34, top + 0.38), (0.46, top + 0.42), (0.58, top + 0.38), (0.6, top + 0.3)), 4), SNOW)

    def window(cx, cy, w, h, at, round_=False):
        frame = arc((cx, cy), (w + 0.035, h + 0.035), 0, 340, 18) if round_ else [(cx - w - 0.035, cy - h - 0.035), (cx + w + 0.035, cy - h - 0.035), (cx + w + 0.035, cy + h + 0.035), (cx - w - 0.035, cy + h + 0.035)]
        pane = arc((cx, cy), (w, h), 0, 340, 18) if round_ else [(cx - w, cy - h), (cx + w, cy - h), (cx + w, cy + h), (cx - w, cy + h)]
        sh.fill(P(*frame), col("#2f2440"))
        sh.fill(P(*pane), col("#262a57"))
        sh.fill(P(*pane), WARM, ab=at, blende=7, hell=1.25, takt=3, phase=cx * 5, tief=0.08)
        sh.glow(P((cx, cy))[0], (w * 2.6 * s, h * 2.4 * s), AMBER, 0.5, ab=at, blende=10)
        sh.stroke(P((cx, cy - h), (cx, cy + h)), 0.022 * s, col("#2f2440"))
        sh.stroke(P((cx - w, cy), (cx + w, cy)), 0.022 * s, col("#2f2440"))
        if not round_:
            sh.fill(curve(P((cx - w - 0.06, cy - h - 0.05), (cx - w * 0.3, cy - h - 0.015), (cx + w * 0.4, cy - h - 0.02), (cx + w + 0.06, cy - h - 0.05), (cx + w + 0.05, cy - h - 0.075), (cx - w - 0.05, cy - h - 0.075)), 3, closed=True), SNOW)

    for (cx, shut), at in zip(((0.42, 1), (0.9, 1)), WINDOWS[:2]):
        for sgn in (-1, 1):  # Fensterläden
            sh.fill(P((cx + sgn * 0.13, 0.27), (cx + sgn * 0.2, 0.27), (cx + sgn * 0.2, 0.61), (cx + sgn * 0.13, 0.61)), col("#356b78"))
        window(cx, 0.44, 0.11, 0.15, at)
    window(ridge, 1.06, 0.1, 0.1, WINDOWS[2], round_=True)
    # Tür mit Lampe: Sie brennt von Anfang an
    sh.fill(np.vstack([P((-0.8, 0.1), (-0.44, 0.1)), arc((x + ridge * s, y + 0.46 * s), 0.18 * s, 0, 180, 10)]), col("#2f2440"))
    sh.fill(np.vstack([P((-0.77, 0.1), (-0.47, 0.1)), arc((x + ridge * s, y + 0.46 * s), 0.15 * s, 0, 180, 10)]), col("#8a3b4c"))
    sh.disc(P((-0.52, 0.34))[0], 0.016 * s, WARM)
    sh.fill(P((-0.86, 0.1), (-0.38, 0.1), (-0.4, 0.14), (-0.84, 0.14)), SNOW)
    lamp_at = P((-0.3, 0.6))[0]
    sh.stroke(P((-0.36, 0.66), (-0.3, 0.66), (-0.3, 0.62)), 0.015 * s, col("#2a2038"))
    sh.glow(lamp_at, 0.5 * s, AMBER, 0.5, takt=5, phase=0.3, tief=0.12)
    sh.disc(lamp_at, 0.035 * s, WARM_CORE, 10, hell=1.5)
    # Schnee, der sich an die Wände lehnt, und der Lichtschein der Fenster darauf
    drift = curve(P((-1.5, -0.05), (-1.2, 0.13), (-0.9, 0.1), (-0.4, 0.07), (0.2, 0.15), (0.7, 0.12), (1.3, 0.16), (1.6, -0.02)), 5)
    sh.fill(np.vstack([drift, P((1.6, -0.3), (-1.5, -0.3))]), col("#d3dcf7"))
    for cx, at in ((0.42, WINDOWS[0]), (0.9, WINDOWS[1])):
        sh.fill(P((cx - 0.12, 0.12), (cx + 0.12, 0.12), (cx + 0.34, -0.22), (cx - 0.3, -0.22)), np.array([fade(AMBER, 0.42)] * 2 + [fade(AMBER, 0.0)] * 2), ab=at, blende=10)
    sh.fill(P((-0.82, 0.1), (-0.42, 0.1), (-0.2, -0.3), (-0.95, -0.3)), np.array([fade(AMBER, 0.32)] * 2 + [fade(AMBER, 0.0)] * 2))
    return P((0.46, top + 0.42))[0]


chimney = house(field, *HOUSE)
# Tannen hinter und neben dem Haus, ein kleiner Lichterbaum davor
hx, hy, hs = HOUSE
for dx, dy, h, seed in ((-1.75, 0.12, 1.9, 11), (-2.6, -0.05, 2.5, 14)) + (((1.5, 0.3, 1.25, 12),) if tall else ((1.75, 0.2, 1.6, 12), (2.45, 0.05, 2.2, 13))):
    fir(field, hx + dx * hs, hy + dy * hs, h * hs, 5, seed=seed, detail=2, needle=col("#1c3c56"), dark=col("#142d44"), snow=col("#e6ecfc"))
# Tannengruppe am jenseitigen Ufer, rechts der Brücke
for dx, dy, h, seed in ((2.9, 1.45, 1.5, 21), (3.6, 1.6, 1.9, 22), (4.4, 1.5, 1.3, 23), (5.6, 1.72, 1.6, 24), (6.7, 1.6, 2.0, 25), (7.9, 1.75, 1.4, 26)):
    if M[0] + dx < W + 1:
        fir(field, M[0] + dx, M[1] + dy, h, 5, seed=seed, detail=2, needle=col("#1c3c56"), dark=col("#142d44"), snow=col("#e6ecfc"))


# ---------------------------------------------------------------- Ufer, Bach und Brücke
ground = Sheet("Ufer", 0.0)
# Oberkante des vorderen Schnees: links flach vor dem Haus, rechts steigt sie an und verdeckt den Bach
top_line = curve([(-3, M[1] + 1.2), (M[0] - 3.6, M[1] + 1.3), (M[0] - 1.6, M[1] + 1.12), (M[0] + 0.6, M[1] + 1.3), (M[0] + 2.6, M[1] + 1.62), (M[0] + 4.6, M[1] + 1.95), (M[0] + 7, M[1] + 2.05), (W + 3, M[1] + 1.9)], 8)
ground.band(top_line, top_line - (0, 1.3), col("#d5def8"), col("#e7edfc"))
ground.band(top_line - (0, 1.3), np.column_stack([top_line[:, 0], np.full(len(top_line), -2.0)]), col("#e7edfc"), col("#f4f7ff"))
# Schneewehen: weiche blaue Schatten
for k in range(16):
    x, y = rng.uniform(-0.5, W + 0.5), rng.uniform(0.1, M[1] + 1.2)
    length = rng.uniform(0.8, 2.6)
    line = curve([(x, y), (x + length * 0.35, y + rng.uniform(0.03, 0.1)), (x + length * 0.7, y + rng.uniform(0.0, 0.08)), (x + length, y - 0.03)], 6)
    u = np.linspace(0, 1, len(line))
    ground.stroke(line, 0.03 + 0.1 * np.sin(u * math.pi), np.column_stack([np.tile(SNOW_SHADE[:3], (len(line), 1)), 0.5 * np.sin(u * math.pi)]))

# Der Bach: von hinten rechts unter der Brücke hindurch nach vorn, dort wird er breit
RIVER = np.array([(5.6, 1.98, 0.04), (4.1, 1.82, 0.08), (2.5, 1.55, 0.16), (1.0, 1.1, 0.36), (0.1, 0.45, 0.8), (0.0, -0.1, 1.05), (0.45, -0.75, 1.3), (1.2, -1.6, 1.85), (1.9, -2.6, 2.5), (2.4, -3.8, 3.1)]) if not tall else \
    np.array([(4.3, 1.98, 0.04), (3.1, 1.8, 0.08), (1.9, 1.5, 0.16), (0.8, 1.05, 0.34), (0.1, 0.45, 0.78), (0.0, -0.1, 1.0), (0.3, -0.8, 1.2), (0.7, -1.7, 1.6), (0.95, -2.8, 2.05), (1.1, -4.0, 2.5)])
mid_path = curve(RIVER[:, :2] + M, 8)
half = np.interp(np.linspace(0, len(RIVER) - 1, len(mid_path)), np.arange(len(RIVER)), RIVER[:, 2])
tangent = np.gradient(mid_path, axis=0)
tangent /= np.linalg.norm(tangent, axis=1)[:, None]
normal = np.stack([-tangent[:, 1], tangent[:, 0]], 1)
# Der Bach liegt flach: quer zur Fließrichtung zählt vor allem die Breite im Bild
across = normal * np.array([1.0, 0.45]) + np.array([1.0, 0.0]) * 0.55 * np.sign(normal[:, 0:1] + 1e-6)
across /= np.linalg.norm(across, axis=1)[:, None]
bank_a, bank_b = mid_path + across * half[:, None], mid_path - across * half[:, None]
ground.band(bank_a + across * 0.07 + (0, 0.035), bank_b - across * 0.07 + (0, 0.035), SNOW_DEEP)  # Schatten der Schneekante
depth_t = np.linspace(0, 1, len(mid_path))[:, None]
water_color = np.asarray(WATER_FAR) * (1 - depth_t) ** 2 + np.asarray(WATER) * (1 - (1 - depth_t) ** 2)
ground.band(bank_a, bank_b, water_color, water_color)


def in_river(y):
    """Mitte und halbe Breite des Bachs auf der Bildhöhe y (nur für den vorderen, steilen Teil)."""
    order = np.argsort(mid_path[:, 1])
    return float(np.interp(y, mid_path[order, 1], mid_path[order, 0])), float(np.interp(y, mid_path[order, 1], half[order]))


# Wellen: kurze helle Striche, sie schimmern im Takt der Schleife
for _ in range(120 if not tall else 100):
    y = M[1] + rng.uniform(-4.0, 0.9) if rng.random() < 0.85 else M[1] + rng.uniform(0.9, 1.5)
    if y < -0.3:
        continue
    cx, hw = in_river(y)
    length = rng.uniform(0.12, 0.5) * min(1.0, hw)
    x = cx + rng.uniform(-1, 1) * max(hw * 0.85 - length / 2, 0.01)
    ground.stroke([(x - length / 2, y), (x, y + 0.006), (x + length / 2, y)], [0.006, 0.022, 0.006], fade(RIPPLE, rng.uniform(0.5, 0.95)),
                  takt=int(rng.integers(1, 4)), phase=rng.uniform(0, TAU), tief=rng.uniform(0.4, 0.9))
# Steine im Bach mit Schneehaube
for dx, dy, size in ((0.9, -1.35, 0.17), (1.75, -1.75, 0.12), (0.2, -0.85, 0.1)) if not tall else ((0.75, -1.5, 0.16), (-0.1, -0.9, 0.1), (1.3, -2.1, 0.13)):
    c = M + (dx, dy)
    ground.fill(arc(c, (size, size * 0.5), 0, 360, 14), col("#2a2f5c"))
    ground.fill(arc(c + (0, size * 0.1), (size * 0.95, size * 0.55), 5, 175, 10), SNOW)
    ground.stroke([c + (-size * 1.2, -size * 0.45), c + (0, -size * 0.52), c + (size * 1.2, -size * 0.45)], [0.005, 0.02, 0.005], fade(RIPPLE, 0.8), takt=2, phase=dx * 9, tief=0.6)

# Fußspuren vom Haus zur Brücke
door = np.array([hx - 0.62 * hs, hy - 0.05])
walk = curve([door + (0, -0.25), door + (0.5, -0.55), (M[0] - 2.9, M[1] + 0.75), (M[0] - 2.3, M[1] + 0.58)], 9)
for k, p in enumerate(walk[::2]):
    ground.disc(p + (0, 0.035 * (-1) ** k), (0.05, 0.022), fade(SNOW_DEEP, 0.75), 8)


SPAN = 2.0  # halbe Länge der Brücke zwischen den äußersten Pfosten


def deck(u):
    """Höhe der Brückenbohlen über M an der Stelle u (links und rechts der Mitte)."""
    u = np.asarray(u, float)
    return 0.55 + 0.5 * (1 - np.clip(np.abs(u) / SPAN, 0, 1) ** 2)


bridge_back = Sheet("Brücke hinten", -0.02)
bridge_front = Sheet("Brücke vorn", -0.055)
U = np.linspace(-SPAN - 0.14, SPAN + 0.14, 43)  # die Bohlen reichen ein Stück auf die Ufer
R = np.linspace(-SPAN, SPAN, 37)  # das Geländer steht zwischen den äußersten Pfosten
line = np.column_stack([M[0] + U, M[1] + deck(U)])
# Die Ufer steigen zur Brücke hin an: zwei Schneebuckel, die nach außen flach auslaufen
for sgn in (-1, 1):
    top = curve([M + (sgn * dx, dy) for dx, dy in ((1.22, -0.02), (1.45, 0.3), (1.85, 0.58), (2.4, 0.7), (3.1, 0.62), (4.0, 0.42), (4.9, 0.2), (5.6, 0.02))], 6)
    low = np.column_stack([top[:, 0], np.full(len(top), M[1] - 0.04)])
    mid = low + (top - low) * 0.45
    bridge_back.band(top, mid, col("#f1f5ff"), col("#e8eefc"))
    bridge_back.band(mid, low, col("#e8eefc"), fade(col("#e3eafb"), 0.0))
# Schatten unter dem Bogen, auf Wasser und Böschung
V = np.linspace(-1.5, 1.5, 21)
bridge_back.band(np.column_stack([M[0] + V, M[1] + deck(V) - 0.15]), np.column_stack([M[0] + V * 0.9, np.full(len(V), M[1] - 0.45)]), fade(col("#0a1033"), 0.5), fade(col("#0a1033"), 0.0))
# Geländer auf der abgewandten Seite: dunkler und ein Stück höher im Bild
far_rail = np.column_stack([M[0] + R * 0.97, M[1] + deck(R) + 0.56])
for u in np.linspace(-SPAN, SPAN, 9):
    bridge_back.fill([(M[0] + u * 0.97 - 0.028, M[1] + float(deck(u)) + 0.05), (M[0] + u * 0.97 + 0.028, M[1] + float(deck(u)) + 0.05), (M[0] + u * 0.97 + 0.028, M[1] + float(deck(u)) + 0.6), (M[0] + u * 0.97 - 0.028, M[1] + float(deck(u)) + 0.6)], WOOD_DARK)
bridge_back.stroke(far_rail, 0.05, WOOD_DARK)
bridge_back.stroke(far_rail + (0, 0.035), 0.03, SNOW_SHADE)
# Bohlen mit einer Lage Schnee
bridge_back.band(line + (0, 0.06), line - (0, 0.1), col("#5b3b2d"))
bridge_back.band(line + (0, 0.11), line + (0, 0.04), col("#e3e9fb"))


def lantern(sh, x, y, height=1.42):
    """Laterne an einem Eisenpfosten mit gebogenem Arm. Sie brennt von Anfang an und flackert leicht."""
    iron = col("#231d33")
    sh.stroke([(x, y - 0.1), (x, y + height * 0.6), (x, y + height)], [0.06, 0.045, 0.035], iron)
    sh.fill([(x - 0.07, y - 0.1), (x + 0.07, y - 0.1), (x + 0.045, y + 0.08), (x - 0.045, y + 0.08)], iron)
    arm = curve([(x, y + height - 0.02), (x + 0.08, y + height + 0.12), (x + 0.24, y + height + 0.14), (x + 0.32, y + height + 0.02)], 6)
    sh.stroke(arm, 0.028, iron)
    c = np.array([x + 0.32, y + height - 0.2])
    sh.glow(c, 1.25, AMBER, 0.24, power=2.0, takt=4, phase=0.0, tief=0.1)
    sh.glow(c, 0.6, WARM, 0.5, power=1.4, takt=6, phase=1.0, tief=0.14)
    sh.fill([c + (-0.09, -0.14), c + (0.09, -0.14), c + (0.12, 0.1), c + (-0.12, 0.1)], WARM, hell=1.35)
    sh.fill([c + (-0.045, -0.1), c + (0.045, -0.1), c + (0.05, 0.05), c + (-0.05, 0.05)], WARM_CORE, hell=1.6, takt=8, phase=2.0, tief=0.15)
    for dx in (-0.105, 0.0, 0.105):
        sh.stroke([c + (dx * 0.86, -0.14), c + (dx * 1.14, 0.1)], 0.014, iron)
    sh.fill([c + (-0.11, -0.17), c + (0.11, -0.17), c + (0.09, -0.13), c + (-0.09, -0.13)], iron)
    sh.fill([c + (-0.15, 0.09), c + (0.15, 0.09), c + (0.0, 0.25)], iron)
    sh.fill(curve([c + (-0.15, 0.11), c + (-0.06, 0.2), c + (0.0, 0.29), c + (0.07, 0.2), c + (0.15, 0.11)], 4), SNOW)
    return c


# ---------------------------------------------------------------- Das Paar
FEET = M + (0, float(deck(0.0)) + 0.08)  # hier stehen die beiden: Brückenmitte, auf dem Schnee der Bohlen
BIG = 1.14  # Größe der beiden: Ihre Höhe ist dann rund 1,5 Einheiten
GAP = 0.37 * BIG  # jeder steht so weit von der Mitte
L1, L2, STICK = 0.25, 0.24, 0.5 * BIG  # Oberarm und Unterarm (noch ohne BIG), Wunderkerze


def figure(side, scale, coat, coat_dark, scarf, hat, hat_band, hair, bobble, long_coat, beard=None):
    """Eine Figur im Profil, flach wie ausgeschnitten. side -1 steht links und schaut nach rechts, +1 umgekehrt.
    Liefert die beweglichen Blätter: Kopf, Oberarm, Unterarm, Wunderkerze und Funken."""
    face_dir = -side
    base = FEET + (side * GAP, 0)
    scale *= BIG
    P = lambda *p: np.asarray(p, float).reshape(-1, 2) * (face_dir * scale, scale) + base
    skin, dark, boot = col("#f1c9a8"), col("#2a2440"), col("#33202c")
    body = Sheet(f"Körper {side}", -0.03)
    body.fill(P((-0.13, 0), (0.0, 0), (0.0, 0.07), (-0.04, 0.13), (-0.12, 0.13)), boot)
    body.fill(P((-0.01, 0), (0.16, 0), (0.16, 0.05), (0.09, 0.13), (0.0, 0.13)), boot)
    if long_coat:
        body.fill(P((-0.1, 0.1), (0.08, 0.1), (0.08, 0.3), (-0.1, 0.3)), dark)
        shape = curve(P((-0.24, 0.24), (-0.17, 0.55), (-0.14, 0.85), (-0.11, 0.97), (-0.02, 1.02), (0.07, 1.0), (0.12, 0.92), (0.15, 0.7), (0.2, 0.45), (0.27, 0.24)), 4, closed=True)
        body.fill(shape, coat)
        body.fill(curve(P((-0.24, 0.24), (-0.17, 0.55), (-0.14, 0.85), (-0.11, 0.97), (-0.06, 0.96), (-0.07, 0.6), (-0.1, 0.24)), 4, closed=True), coat_dark)
        body.fill(curve(P((-0.26, 0.2), (0.0, 0.18), (0.29, 0.2), (0.28, 0.29), (0.0, 0.27), (-0.25, 0.29)), 3, closed=True), col("#f3ead8"))
        for h in (0.5, 0.66, 0.82):
            body.disc(P((0.13 + (0.82 - h) * 0.13, h))[0], 0.016 * scale, col("#f3ead8"), 8)
    else:
        body.fill(P((-0.12, 0.1), (-0.01, 0.1), (0.0, 0.45), (-0.13, 0.45)), dark)
        body.fill(P((0.0, 0.1), (0.11, 0.1), (0.12, 0.45), (0.0, 0.45)), col("#353055"))
        shape = curve(P((-0.18, 0.4), (-0.16, 0.7), (-0.14, 0.9), (-0.11, 0.99), (-0.02, 1.03), (0.07, 1.01), (0.12, 0.93), (0.15, 0.7), (0.17, 0.4)), 4, closed=True)
        body.fill(shape, coat)
        body.fill(curve(P((-0.18, 0.4), (-0.16, 0.7), (-0.14, 0.9), (-0.11, 0.99), (-0.06, 0.97), (-0.07, 0.65), (-0.08, 0.4)), 4, closed=True), coat_dark)
        body.fill(P((-0.18, 0.4), (0.17, 0.4), (0.17, 0.46), (-0.18, 0.46)), coat_dark)
        body.fill(P((0.1, 0.5), (0.16, 0.5), (0.155, 0.62), (0.095, 0.62)), coat_dark)  # Tasche

    neck = P((0.02, 1.02))[0]
    head = Sheet(f"Kopf {side}", -0.034, pivot=neck)
    if hair is not None and long_coat:
        head.fill(curve(P((0.0, 1.31), (-0.11, 1.26), (-0.15, 1.12), (-0.18, 0.95), (-0.15, 0.84), (-0.09, 0.9), (-0.05, 1.0), (-0.03, 1.12)), 4, closed=True), hair)
    head.disc(P((0.03, 1.17))[0], 0.125 * scale, skin, 22)
    head.fill(P((0.14, 1.19), (0.19, 1.15), (0.145, 1.12)), skin)
    if hair is not None and not long_coat:
        head.fill(curve(P((-0.09, 1.2), (-0.11, 1.1), (-0.06, 1.06), (-0.03, 1.12)), 3, closed=True), hair)
    if beard is not None:
        head.fill(curve(P((-0.02, 1.1), (0.0, 1.045), (0.08, 1.035), (0.135, 1.07), (0.13, 1.105), (0.07, 1.09)), 3, closed=True), beard)
    head.disc(P((0.1, 1.125))[0], 0.03 * scale, fade(col("#e98b84"), 0.55), 10)
    head.stroke(curve(P((0.07, 1.195), (0.09, 1.21), (0.11, 1.195)), 3), 0.014 * scale, col("#3a2630"))  # das Auge lacht
    head.stroke(curve(P((0.09, 1.085), (0.115, 1.075), (0.135, 1.09)), 3), 0.011 * scale, col("#9a4a4a"))
    dome = arc(P((0.02, 1.19))[0], 0.145 * scale, 8, 196, 16) if face_dir > 0 else arc(P((0.02, 1.19))[0], 0.145 * scale, 172, -16, 16)
    head.fill(dome, hat)
    head.stroke(P((-0.125, 1.15), (0.02, 1.2), (0.165, 1.215)), 0.06 * scale, hat_band)
    if bobble is not None:
        head.disc(P((-0.01, 1.36))[0], 0.055 * scale, bobble, 14)

    wrap = Sheet(f"Schal {side}", -0.036)
    wrap.fill(curve(P((-0.12, 0.99), (-0.02, 0.95), (0.12, 0.97), (0.14, 1.04), (0.02, 1.06), (-0.11, 1.07)), 3, closed=True), scarf)
    if long_coat:  # das Ende hängt über den Rücken
        wrap.fill(curve(P((-0.06, 1.05), (-0.14, 1.02), (-0.2, 0.86), (-0.215, 0.7), (-0.13, 0.7), (-0.115, 0.86), (-0.07, 0.97)), 3, closed=True), scarf)
        for k in range(3):
            wrap.stroke(P((-0.2 + 0.03 * k, 0.7), (-0.2 + 0.03 * k, 0.65)), 0.012 * scale, scarf)
    else:  # das Ende hängt vorn herab
        wrap.fill(curve(P((0.04, 1.0), (0.13, 0.98), (0.15, 0.66), (0.07, 0.66)), 3, closed=True), scarf)
        for k in range(3):
            wrap.stroke(P((0.08 + 0.03 * k, 0.66), (0.08 + 0.03 * k, 0.61)), 0.012 * scale, scarf)

    # Der Arm zur Kamera hin ruht: bei ihr hängt er herab, er hat die Hand in der Tasche
    near = curve(P((0.01, 0.93), (0.02, 0.74), (0.09, 0.56)) if long_coat else P((0.0, 0.94), (-0.045, 0.74), (0.08, 0.6)), 5)
    wrap.stroke(near, np.linspace(0.11, 0.085, len(near)) * scale, blend(coat, SNOW, 0.12))
    if long_coat:
        wrap.fill(P((0.05, 0.6), (0.135, 0.585), (0.125, 0.545), (0.045, 0.555)), col("#f3ead8"))
        wrap.disc(P((0.1, 0.515))[0], 0.05 * scale, scarf, 14)

    # Der andere Arm hält die Wunderkerze. Er liegt hinter Körper und Kopf, so bleibt das Gesicht frei.
    shoulder = P((0.02, 0.92))[0]
    l1, l2 = L1 * scale, L2 * scale
    upper = Sheet(f"Oberarm {side}", -0.0255, pivot=shoulder)
    upper.fill(curve([shoulder + p for p in ((-0.05, 0.0), (-0.02, 0.055), (l1, 0.05), (l1 + 0.045, 0.0), (l1, -0.05), (-0.02, -0.055))], 3, closed=True), coat_dark)
    fore = Sheet(f"Unterarm {side}", -0.027, pivot=shoulder + (l1, 0), parent=upper)
    elbow = shoulder + (l1, 0)
    stick = Sheet(f"Wunderkerze {side}", -0.026, pivot=elbow + (l2, 0), parent=fore)
    hand = elbow + (l2, 0)
    stick.stroke([hand + (-0.06, 0), hand + (0.12, 0)], 0.014, col("#3b3340"))
    stick.stroke([hand + (0.12, 0), hand + (STICK, 0)], 0.03, col("#d2ccc2"))
    fore.fill(curve([elbow + p for p in ((-0.045, 0.0), (-0.02, 0.05), (l2 - 0.03, 0.045), (l2 - 0.03, -0.045), (-0.02, -0.05))], 3, closed=True), coat_dark)
    fore.fill([elbow + p for p in ((l2 - 0.05, 0.05), (l2 - 0.01, 0.05), (l2 - 0.01, -0.05), (l2 - 0.05, -0.05))], col("#f3ead8"))
    fore.disc(hand, 0.052 * scale, scarf, 14)
    sparks = Sheet(f"Funken {side}", -0.044, pivot=hand + (STICK, 0), parent=stick)
    return dict(base=base, shoulder=shoulder, l1=l1, l2=l2, head=head, upper=upper, fore=fore, stick=stick, sparks=sparks, tip=hand + (STICK, 0))


lantern_at = lantern(bridge_back, M[0] - SPAN - 0.5, M[1] + 0.66)
SHE = figure(-1, 1.0, col("#a53f62"), col("#873153"), col("#f3ead8"), col("#2f8a90"), col("#49aab0"), col("#5c3626"), col("#f3ead8"), True)
HE = figure(1, 1.08, col("#236474"), col("#1b5060"), col("#e7ad42"), col("#b8552f"), col("#d06d3f"), col("#3a2a2a"), None, False, beard=col("#6b4a36"))


def sparks_on(person, lit, seed):
    """Die brennende Spitze: Schein, heller Kern und Funken, die in kurzen Takten wegspringen."""
    r = np.random.default_rng(seed)
    sh, tip = person["sparks"], person["tip"]
    sh.glow(tip, 0.95, AMBER, 0.3, power=2.0, ab=lit, blende=5, takt=20, phase=r.uniform(0, 6), tief=0.25)
    sh.glow(tip, 0.34, WARM, 0.75, power=1.3, ab=lit, blende=3, takt=30, phase=r.uniform(0, 6), tief=0.3)
    for k in range(46):
        a, reach = r.uniform(0, TAU), r.uniform(0.09, 0.3) * (1.6 if k % 9 == 0 else 1.0)
        period = int(r.choice([8, 10, 12, 15, 20, 24]))
        way = np.array([math.cos(a), math.sin(a)])
        path = tip + way * np.linspace(0.015, reach, 5)[:, None] + (0, -0.05 * reach) * (np.linspace(0, 1, 5) ** 2)[:, None]
        sh.stroke(path, [0.012, 0.014, 0.012, 0.009, 0.004], GOLDS[k % 3], geboren=lit + r.uniform(0, period), dauer=r.uniform(5, 9), periode=period, ab=lit,
                  s=np.linspace(0, 1, 5), kopf=0.6, potenz=1.6, laenge=0.6, weit=1.5, weich=0.2, aus=0.6, hell=1.7)
        if k % 3 == 0:
            sh.sparkle(tip + way * reach * 1.1, r.uniform(0.02, 0.04), GOLDS[2], geboren=lit + r.uniform(0, period), dauer=r.uniform(6, 10), periode=period, ab=lit,
                       s=0.9, kopf=0.5, aus=0.4, weich=0.3, hell=1.8)
    sh.sparkle(tip, 0.085, WARM_CORE, 0.2, ab=lit, blende=2, takt=40, phase=r.uniform(0, 6), tief=0.45, hell=1.9)
    sh.disc(tip, 0.032, WARM_CORE, 10, ab=lit, blende=2, hell=2.0)


sparks_on(SHE, LIGHT1, 1)
sparks_on(HE, LIGHT2, 2)

# Haltungen: wohin die Hände greifen und wohin die Wunderkerzen zeigen (Grad, 0 = nach rechts), von der Standfläche aus
POSES = {  # Name: (Hand von ihr, Winkel, Hand von ihm, Winkel)
    "bereit": ((-0.2, 0.8), 80, (0.26, 0.76), 97),
    "anzuenden": ((-0.185, 0.76), 65, (0.24, 0.76), 115),
    "staunen": ((-0.2, 0.86), 74, (0.25, 0.86), 104),
    "hoch": ((-0.235, 1.37), 62, (0.245, 1.45), 119),
}
SCRIPT = [(0, "bereit"), (TOUCH[0], "bereit"), (TOUCH[1], "anzuenden"), (TOUCH[1] + 6, "anzuenden"), (TOUCH[1] + 36, "staunen"), (RAISE[0], "staunen"), (RAISE[1], "hoch")]


def pose_at(f):
    """Hände und Winkel im Bild f, zwischen den Haltungen weich überblendet."""
    for (f0, a), (f1, b) in zip(SCRIPT, SCRIPT[1:]):
        if f <= f1:
            t = float(smooth(f0, f1, f))
            return [(np.asarray(x, float) * (1 - t) + np.asarray(y, float) * t) * (BIG if np.ndim(x) else 1) for x, y in zip(POSES[a], POSES[b])]
    return [np.asarray(x, float) * (BIG if np.ndim(x) else 1) for x in POSES[SCRIPT[-1][1]]]


def reach(person, hand, angle, bend):
    """Stellt Schulter, Ellbogen und Handgelenk so, dass die Hand bei hand liegt und die Wunderkerze nach angle zeigt.
    Liefert die Winkel und den Ort der Spitze."""
    s, l1, l2 = person["shoulder"], person["l1"], person["l2"]
    v = np.asarray(hand, float) - s
    d = min(max(np.linalg.norm(v), abs(l1 - l2) + 1e-3), l1 + l2 - 1e-3)
    a = math.atan2(v[1], v[0]) + bend * math.acos((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))
    elbow = s + l1 * np.array([math.cos(a), math.sin(a)])
    b = math.atan2(*(s + v / np.linalg.norm(v) * d - elbow)[::-1])
    c = math.radians(angle)
    return a, b - a, c - b, s + v / np.linalg.norm(v) * d + STICK * np.array([math.cos(c), math.sin(c)])


def tips_at(f, phase=0.0):
    her_hand, her_angle, his_hand, his_angle = pose_at(f)
    sway = 0.012 * math.sin(phase)
    one = reach(SHE, FEET + her_hand + (0, sway), her_angle + 1.5 * math.sin(phase + 1), 1)
    two = reach(HE, FEET + his_hand + (0, -sway), his_angle + 1.5 * math.sin(phase + 2.5), -1)
    return one, two


TIP_READY = tips_at(0)[0][3]  # hier trifft die Sternschnuppe
TIP_TOUCH = tips_at(TOUCH[1])[0][3]
CROSS = (tips_at(RAISE[1])[0][3] + tips_at(RAISE[1])[1][3]) / 2 - (0, 0.05)  # hier kreuzen sich die Wunderkerzen

# ---------------------------------------------------------------- Geländer vorn, Lichterkette
POSTS = np.linspace(-SPAN, SPAN, 9)
rail = np.column_stack([M[0] + R, M[1] + deck(R) + 0.64])
bridge_front.band(line - (0, 0.02), line - (0, 0.2), WOOD, col("#55372a"))
bridge_front.stroke(line - (0, 0.2), 0.025, WOOD_DARK)
for u in POSTS:
    x, y = M[0] + u, M[1] + float(deck(u))
    bridge_front.fill(wob([(x - 0.04, y - 0.2), (x + 0.04, y - 0.2), (x + 0.036, y + 0.7), (x - 0.036, y + 0.7)], 0.006, 6, u), WOOD_LIGHT)
    bridge_front.fill([(x + 0.005, y - 0.2), (x + 0.04, y - 0.2), (x + 0.036, y + 0.7), (x + 0.005, y + 0.7)], WOOD)
    bridge_front.fill(curve([(x - 0.06, y + 0.69), (x - 0.03, y + 0.76), (x + 0.03, y + 0.76), (x + 0.06, y + 0.69)], 3), SNOW)
bridge_front.stroke(rail - (0, 0.32), 0.035, WOOD)
bridge_front.stroke(rail, 0.06, WOOD_LIGHT)
bridge_front.stroke(rail + (0, 0.045), 0.04, SNOW)
# Lichterkette: Sie hängt in Bögen zwischen den Pfosten, die Lämpchen gehen von links nach rechts an
bulbs = []
for a, b in zip(POSTS, POSTS[1:]):
    for t in np.linspace(0, 1, 6):
        u = a + (b - a) * t
        bulbs.append((M[0] + u, M[1] + float(deck(u)) + 0.57 - 0.13 * math.sin(t * math.pi)))
    bridge_front.stroke([bulbs[k] for k in range(len(bulbs) - 6, len(bulbs))], 0.008, col("#2b2238"))
for k, (x, y) in enumerate(bulbs):
    if k % 6 == 0 and k:
        continue
    at = CHAIN[0] + (CHAIN[1] - CHAIN[0]) * (x - M[0] + SPAN) / (2 * SPAN)
    tone = (WARM, col("#ffc2a0"), WARM_CORE)[k % 3]
    bridge_front.disc((x, y - 0.03), 0.022, col("#4a4460"), 8)
    bridge_front.glow((x, y - 0.03), 0.16, AMBER, 0.55, rings=4, n=14, ab=at, blende=4, takt=1 + k % 3, phase=k * 1.7, tief=0.2)
    bridge_front.disc((x, y - 0.03), 0.024, tone, 8, ab=at, blende=3, hell=1.7)
# Vor jedem Ende liegt ein Schneehaufen, er verdeckt, wo die Bohlen aufliegen. Dazu der Lichtkreis der Laterne.
for sgn in (-1, 1):
    c = M + (sgn * (SPAN + 0.2), 0.3)
    bridge_front.fill(arc(c - (0, 0.03), (0.6, 0.1), 0, 360, 20), fade(SNOW_DEEP, 0.55))
    bridge_front.fill(curve([c + (-0.52, 0), c + (-0.4, 0.17), c + (-0.1, 0.3), c + (0.2, 0.27), (c + (0.45, 0.14)), c + (0.55, 0)], 5), col("#f4f7ff"))
bridge_front.glow((lantern_at[0] - 0.1, M[1] + 0.62), (1.3, 0.3), AMBER, 0.42, takt=4, phase=0.0, tief=0.1)

# Spiegelungen im Bach: Laterne von Anfang an, Wunderkerzen und Lichterkette, sobald sie brennen
for _ in range(26):
    y = M[1] - rng.uniform(0.18, 1.5)
    cx, hw = in_river(y)
    x = M[0] + rng.normal(0, 0.28) * (1 + (M[1] - y) * 0.5)
    length = rng.uniform(0.1, 0.3)
    ground.stroke([(x - length / 2, y), (x, y + 0.004), (x + length / 2, y)], [0.006, 0.024, 0.006], fade(GOLDS[1], rng.uniform(0.6, 1.0)),
                  ab=LIGHT1 if rng.random() < 0.5 else LIGHT2, blende=8, takt=int(rng.integers(2, 6)), phase=rng.uniform(0, TAU), tief=0.8, hell=1.2)
for _ in range(14):
    y = M[1] - rng.uniform(0.25, 1.1)
    cx, hw = in_river(y)
    x = cx - hw * rng.uniform(0.55, 0.95)
    length = rng.uniform(0.08, 0.22)
    ground.stroke([(x - length / 2, y), (x, y + 0.004), (x + length / 2, y)], [0.005, 0.02, 0.005], fade(AMBER, rng.uniform(0.5, 0.9)), takt=int(rng.integers(2, 5)), phase=rng.uniform(0, TAU), tief=0.7, hell=1.1)

# ---------------------------------------------------------------- Vorn: Ufer mit Schilf und Zaun, große Tannen als Rahmen
front = Sheet("Vorn", -0.14)


def mound(points, top=col("#eef2ff"), low=col("#dfe6fb")):
    line = curve(points, 6)
    front.band(line, np.column_stack([line[:, 0], np.full(len(line), -1.5)]), top, low)
    return line


def reeds(x, y, n, seed):
    r = np.random.default_rng(seed)
    for _ in range(n):
        lean, tall_ = r.uniform(-0.12, 0.12), r.uniform(0.25, 0.6)
        base = np.array([x + r.uniform(-0.18, 0.18), y])
        blade = curve([base, base + (lean * 0.4, tall_ * 0.5), base + (lean, tall_)], 4)
        front.stroke(blade, np.linspace(0.02, 0.006, len(blade)), col("#5d4a5a"))
        if r.random() < 0.6:
            front.disc(blade[-1], (0.022, 0.045), col("#7a5a4a"), 8)
            front.disc(blade[-1] + (0, 0.03), (0.022, 0.018), SNOW, 8)


if tall:
    left_bank = mound([(-2, 1.5), (0.6, 1.35), (2.0, 1.0), (3.0, 0.5), (3.6, -0.3)])
    right_bank = mound([(7.6, -0.3), (8.2, 0.45), (9.0, 0.85), (11.5, 1.1)])
    reeds(2.6, 0.75, 6, 1), reeds(8.3, 0.5, 5, 2)
    fence = [(0.4, 1.38), (1.2, 1.25), (2.0, 1.02)]
else:
    left_bank = mound([(-2, 1.2), (1.0, 1.25), (2.8, 1.05), (4.2, 0.6), (5.2, -0.3)])
    right_bank = mound([(10.7, -0.3), (11.6, 0.45), (13.0, 0.8), (15.0, 0.75), (18, 1.0)])
    reeds(4.1, 0.62, 7, 1), reeds(11.5, 0.42, 6, 2), reeds(3.0, 0.98, 4, 3)
    fence = [(0.5, 1.24), (1.5, 1.22), (2.5, 1.1), (3.4, 0.9)]
# Zaun: schiefe Pfosten mit Schneemützen, zwei Latten
for k, (x, y) in enumerate(fence):
    tilt = 0.05 * math.sin(k * 2.1 + 1)
    front.fill([(x - 0.05, y - 0.1), (x + 0.05, y - 0.1), (x + 0.045 + tilt, y + 0.55), (x - 0.045 + tilt, y + 0.55)], col("#5a3f3a"))
    front.fill(curve([(x - 0.075 + tilt, y + 0.54), (x - 0.04 + tilt, y + 0.63), (x + 0.04 + tilt, y + 0.63), (x + 0.075 + tilt, y + 0.54)], 3), SNOW)
for h in (0.2, 0.4):
    rail_ = np.array([(x + 0.05 * math.sin(k * 2.1 + 1) * h / 0.55, y + h) for k, (x, y) in enumerate(fence)])
    front.stroke(rail_, 0.04, col("#6a4a42"))
    front.stroke(rail_ + (0, 0.03), 0.022, SNOW)



def deer(sh, x, y, size, stag, seed):
    """Reh oder Hirsch am Ufer, den Kopf zum Feuerwerk gehoben. Schaut nach links."""
    P = lambda *p: np.asarray(p, float).reshape(-1, 2) * size + (x, y)
    coat, dark, pale = col("#8a5b45"), col("#5c3b33"), col("#c9a58a")
    sh.fill(arc((x, y - 0.01 * size), (0.55 * size, 0.06 * size), 0, 360, 16), fade(SNOW_DEEP, 0.6))
    for hip, hoof in (((0.34, 0.5), (0.4, 0.0)), ((-0.26, 0.5), (-0.3, 0.0))):  # die Beine auf der abgewandten Seite
        sh.stroke(P(hip, ((hip[0] + hoof[0]) / 2 + 0.03, 0.24), hoof), np.array([0.09, 0.05, 0.04]) * size, dark)
    sh.fill(curve(P((-0.42, 0.6), (-0.22, 0.72), (0.14, 0.71), (0.4, 0.68), (0.49, 0.54), (0.38, 0.4), (0.02, 0.35), (-0.3, 0.38), (-0.45, 0.48)), 4, closed=True), coat)
    sh.fill(curve(P((-0.3, 0.42), (0.02, 0.37), (0.36, 0.42), (0.2, 0.47), (-0.15, 0.46)), 3, closed=True), pale)
    for hip, hoof in (((0.26, 0.48), (0.28, 0.0)), ((-0.34, 0.5), (-0.4, 0.0))):
        sh.stroke(P(hip, ((hip[0] + hoof[0]) / 2 - 0.02, 0.24), hoof), np.array([0.1, 0.05, 0.04]) * size, coat)
        sh.fill(P((hoof[0] - 0.025, 0.0), (hoof[0] + 0.025, 0.0), (hoof[0] + 0.022, 0.06), (hoof[0] - 0.022, 0.06)), dark)
    # Hals und Kopf sind ein eigenes Blatt: Es dreht sich um den Halsansatz, wenn das Tier aufschaut
    neck = Sheet(f"Hals {seed}", -0.058, pivot=P((-0.36, 0.58))[0])
    neck.fill(curve(P((-0.44, 0.5), (-0.3, 0.7), (-0.42, 0.92), (-0.5, 1.06), (-0.62, 1.02), (-0.56, 0.86), (-0.5, 0.66)), 4, closed=True), coat)
    neck.fill(curve(P((-0.46, 0.56), (-0.5, 0.7), (-0.58, 0.9), (-0.6, 0.98), (-0.53, 0.86), (-0.44, 0.68)), 3, closed=True), pale)
    if stag:
        for lean in (0.0, 0.07):
            beam = curve(P((-0.47 + lean, 1.1), (-0.4 + lean, 1.3), (-0.3 + lean, 1.46), (-0.34 + lean, 1.62)), 6)
            neck.stroke(beam, np.linspace(0.03, 0.012, len(beam)) * size, dark)
            for at, way in ((5, (-0.13, 0.1)), (9, (-0.14, 0.08)), (13, (0.1, 0.1))):
                neck.stroke([beam[at], beam[at] + np.array(way) * size], np.array([0.02, 0.008]) * size, dark)
    neck.fill(curve(P((-0.42, 1.0), (-0.36, 1.14), (-0.27, 1.22), (-0.33, 1.08)), 3, closed=True), coat)  # Ohr
    neck.fill(curve(P((-0.44, 1.02), (-0.5, 1.13), (-0.66, 1.2), (-0.8, 1.21), (-0.83, 1.16), (-0.7, 1.08), (-0.6, 1.0)), 4, closed=True), coat)
    neck.disc(P((-0.81, 1.185))[0], 0.022 * size, dark, 8)
    neck.disc(P((-0.58, 1.13))[0], 0.016 * size, col("#1c1420"), 8)
    sh.fill(curve(P((0.46, 0.62), (0.53, 0.66), (0.54, 0.54), (0.48, 0.5)), 3, closed=True), col("#f1f1f6"))
    return neck


HERD = ((6.75, 2.1, 0.92, True, 1), (7.5, 1.82, 0.78, False, 2)) if tall else ((9.5, 1.45, 1.05, True, 1), (10.6, 1.2, 0.88, False, 2))
NECKS = [deer(bridge_front, *herd) for herd in HERD]

frame = Sheet("Rahmen", -0.3)
DEEP, DEEPER = col("#153747"), col("#0c2231")
if tall:
    for x, y, h, seed in ((0.2, 0.4, 5.2, 31), (9.5, 0.2, 5.6, 32), (-0.7, -0.6, 6.6, 33), (10.3, -0.8, 7.0, 34)):
        fir(frame, x, y, h, 10, 0.33, seed=seed, needle=DEEP, dark=DEEPER, lobes=7)
else:
    for x, y, h, seed in ((0.55, 0.5, 5.0, 31), (-0.5, -0.5, 6.6, 33), (14.3, 0.3, 3.9, 32), (15.6, -0.4, 5.2, 34), (13.1, 0.55, 2.6, 35)):
        fir(frame, x, y, h, 10 if h > 4.5 else 8 if h > 3 else 6, 0.33, seed=seed, needle=DEEP, dark=DEEPER, lobes=7 if h > 3 else 5)

# ---------------------------------------------------------------- Rauch aus dem Schornstein
smoke = Sheet("Rauch", 0.5)
for k in range(3):
    bend = 0.16 + 0.05 * k
    path = curve([chimney + (0, 0.0), chimney + (bend, 0.35), chimney + (-bend * 0.6, 0.75), chimney + (bend * 1.2, 1.15), chimney + (0.1, 1.55), chimney + (0.45, 1.9)], 7)
    if tall:  # im Hochformat steht der Mond links über dem Schornstein: Der Rauch zieht nach rechts an ihm vorbei
        path[:, 0] += 0.32 * (path[:, 1] - chimney[1])
    u = np.linspace(0, 1, len(path))
    smoke.stroke(path, 0.05 + 0.2 * u, np.column_stack([np.tile(col("#cfd3f0")[:3], (len(path), 1)), 0.4 * (1 - u) ** 0.7]),
                 geboren=k * 40, dauer=110, periode=LOOP, ab=-9999, s=u, kopf=1.0, potenz=1.0, weit=1.5, laenge=0.5, weich=0.25, aus=0.75)

# ---------------------------------------------------------------- Sternschnuppe, Zündfunken, Feuerwerk
magic = Sheet("Zauber", -0.046)
fall = curve([TIP_READY + (-3.3, 2.75), TIP_READY + (-1.9, 1.35), TIP_READY + (-0.75, 0.45), TIP_READY], 12)
u = np.linspace(0, 1, len(fall))
magic.stroke(fall, 0.022, GOLDS[2], geboren=STAR[0], dauer=STAR[1] - STAR[0], s=u, kopf=1.0, potenz=1.25, weit=1.0, laenge=0.34, weich=0.3, aus=0.97, hell=1.6)
magic.stroke(fall, 0.05, GOLDS[2], geboren=STAR[0], dauer=STAR[1] - STAR[0], s=u, kopf=1.0, potenz=1.25, weit=1.0, laenge=0.05, weich=0.04, aus=0.97, hell=2.0)
for k in range(14):  # Sternenstaub bleibt kurz hinter ihr hängen
    t = rng.uniform(0.15, 0.95)
    p = np.array([np.interp(t, u, fall[:, 0]), np.interp(t, u, fall[:, 1])]) + rng.normal(0, 0.05, 2)
    magic.sparkle(p, rng.uniform(0.02, 0.045), GOLDS[k % 3], geboren=STAR[0] + (STAR[1] - STAR[0]) * (1 - (1 - t) ** 1.25) - 1, dauer=rng.uniform(14, 26), s=0, kopf=0.2, aus=0.2, weich=0.5, hell=1.6, glitzer=0.5, zufall=rng.random())
for at, where in ((LIGHT1, TIP_READY), (LIGHT2, TIP_TOUCH)):  # Aufblitzen beim Zünden
    magic.glow(where, 0.7, WARM_CORE, 0.85, power=1.6, geboren=at, dauer=16, s=0, kopf=0.15, weich=0.6, aus=0.15, hell=1.6)
    magic.sparkle(where, 0.42, WARM_CORE, 0.07, geboren=at, dauer=14, s=0, kopf=0.15, weich=0.6, aus=0.2, hell=2.0)

fireworks = Sheet("Feuerwerk", -0.1)
reflect = Sheet("Widerschein", -0.012)


def firework(center, radius, born, kind, seed, tone=0, trail=None, life=70, bright=1.5):
    """Ein gezeichnetes Feuerwerk aus feinen Strichen und Punkten. Es zündet im Bild born und danach in jeder
    Schleife wieder. trail: Von dort steigt vorher ein Funke auf."""
    r = np.random.default_rng(seed)
    c = np.asarray(center, float)
    assert born <= FILM or life <= FILM + LOOP - born, "Diese Bombe brennt über das Ende der Schleife hinaus"
    common = dict(geboren=born, dauer=life, periode=LOOP, ab=born - 1, hell=bright)
    gold, pale = GOLDS[tone], GOLDS[2]
    if kind == "strahlen":  # lange und kurze Strahlen im Wechsel, an jedem Ende ein Punkt
        count = int(22 + 8 * radius)
        for k in range(count):
            a = TAU * (k + r.uniform(-0.18, 0.18)) / count
            long_ = k % 2 == 0
            reach_ = radius * (r.uniform(0.94, 1.04) if long_ else r.uniform(0.52, 0.68))
            way = np.array([math.cos(a), math.sin(a)])
            t = np.linspace(0.14, 1, 7)
            path = c + way * (reach_ * t)[:, None] - (0, 0.08 * radius) * (t ** 2)[:, None]
            fireworks.stroke(path, np.linspace(0.016, 0.024, 7), gold if long_ else pale, s=t, ero=1, **common)
            fireworks.disc(path[-1] + way * 0.05, 0.036 if long_ else 0.024, pale, 10, s=1.0, glitzer=0.6, zufall=r.random(), aus=0.55, **common)
            if long_ and k % 4 == 0:
                fireworks.sparkle(c + way * reach_ * 1.2 - (0, 0.1 * radius), 0.05, pale, s=1.0, kopf=0.5, glitzer=0.7, zufall=r.random(), aus=0.5, **{**common, "geboren": born + 4})
    elif kind == "weide":  # Bögen, die auseinanderfallen und herabsinken
        count = int(14 + 5 * radius)
        for k in range(count):
            a = math.pi * (0.5 + 1.08 * (k / (count - 1) - 0.5) * 2) + r.uniform(-0.06, 0.06)
            way = np.array([math.cos(a), math.sin(a)])
            t = np.linspace(0.1, 1, 9)
            reach_ = radius * r.uniform(0.8, 1.05)
            path = c + way * (reach_ * t)[:, None] - (0, 0.62 * radius) * (t ** 2.2)[:, None]
            fireworks.stroke(path, np.linspace(0.014, 0.022, 9), gold, s=t, ero=1, **{**common, "kopf": 0.5})
            fireworks.disc(path[-1], 0.028, pale, 10, s=1.0, glitzer=0.7, zufall=r.random(), aus=0.5, **{**common, "kopf": 0.5})
    elif kind == "stern":  # wenige lange Strahlen mit Querstrich, dazwischen Punkte
        count = 10
        for k in range(count):
            a = TAU * k / count + 0.3
            way, cross_ = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
            t = np.linspace(0.2, 1, 5)
            fireworks.stroke(c + way * (radius * t)[:, None], 0.02, gold, s=t, ero=1, **common)
            tip = c + way * radius * 0.82
            fireworks.stroke([tip - cross_ * 0.07, tip, tip + cross_ * 0.07], [0.008, 0.02, 0.008], gold, s=0.8, **common)
            b = a + TAU / count / 2
            for reach_ in (0.55, 0.8, 1.05):
                fireworks.disc(c + np.array([math.cos(b), math.sin(b)]) * radius * reach_, 0.02 + 0.01 * (reach_ > 1), pale, 8, s=reach_ / 1.05, glitzer=0.6, zufall=r.random(), aus=0.5, **common)
    elif kind == "ring":  # zwei Kränze aus Punkten und ein kleiner Stern in der Mitte
        for ring_, count, size in ((1.0, 22, 0.03), (0.6, 14, 0.022)):
            for k in range(count):
                a = TAU * (k + 0.5 * (ring_ < 1)) / count
                way = np.array([math.cos(a), math.sin(a)])
                fireworks.stroke(c + way * (radius * ring_ * np.linspace(0.7, 0.93, 3))[:, None], 0.014, gold, s=np.linspace(0.7, 0.93, 3) * ring_, ero=1, **common)
                fireworks.disc(c + way * radius * ring_, size, pale, 10, s=ring_ * 0.98, glitzer=0.6, zufall=r.random(), aus=0.5, **common)
        fireworks.sparkle(c, 0.16 * radius, pale, s=0, aus=0.3, **common)
    if trail is not None:  # der Funke: eine Perlenschnur, die aufsteigt
        start = np.asarray(trail, float)
        rise = born - SPARK_LEAD
        bend_ = r.uniform(-0.12, 0.12) * np.linalg.norm(c - start)
        path = curve([start, start + (c - start) * 0.35 + (bend_, 0), start + (c - start) * 0.7 - (bend_ * 0.6, 0), c], 10)
        t = np.linspace(0, 1, len(path))
        up = dict(geboren=rise, dauer=SPARK_LEAD + 2, periode=LOOP, ab=rise - 1, kopf=0.92, potenz=1.5, weit=1.0, hell=bright)
        fireworks.stroke(path, 0.014, gold, s=t, laenge=0.3, weich=0.25, aus=0.95, **up)
        for k in range(len(path) // 2):
            fireworks.disc(path[2 * k], 0.022 + 0.01 * (k % 2), pale, 8, s=t[2 * k], laenge=0.45, weich=0.1, aus=0.95, **up)


SPARK_LEAD = BURST - SPARK
MAIN = np.array([M[0] + 0.05, 7.3 if tall else 7.2])
foot = lambda x: (x, height_on(far_line, x) + 0.1)
if tall:
    firework(MAIN, 1.3, BURST, "strahlen", 1, 0, trail=CROSS, life=76)
    firework((2.2, 6.85), 0.7, 312, "stern", 2, 1, trail=foot(2.9))
    firework((7.25, 7.45), 0.8, 336, "ring", 3, 3, trail=foot(6.6))
    firework((4.2, 9.05), 0.58, 360, "strahlen", 4, 3, life=62)
    firework((6.5, 8.85), 0.62, 372, "weide", 5, 1, life=66)
    firework((1.25, 8.75), 0.5, 384, "ring", 6, 0, life=60)
    firework((8.3, 8.4), 0.5, 396, "stern", 7, 1, life=52)
else:
    firework(MAIN, 1.45, BURST, "strahlen", 1, 0, trail=CROSS, life=76)
    firework((2.1, 6.8), 0.8, 312, "stern", 2, 1, trail=foot(2.6))
    firework((8.85, 7.45), 0.95, 336, "ring", 3, 3, trail=foot(9.3))
    firework((0.9, 8.1), 0.55, 360, "strahlen", 4, 3, life=62)
    firework((11.6, 6.95), 0.85, 372, "weide", 5, 1, trail=foot(11.0), life=66)
    firework((10.5, 8.3), 0.5, 384, "ring", 6, 0, life=60)
    firework((13.7, 7.9), 0.7, 396, "strahlen", 7, 1, life=52)

# Das große Feuerwerk färbt den Schnee kurz golden und glitzert im Bach
reflect.glow((MAIN[0], M[1] + 0.6), (5.5, 1.6), col("#ffe3a8"), 0.26, power=1.3, geboren=BURST, dauer=70, periode=LOOP, ab=BURST - 1, s=0, kopf=0.12, weich=0.8, aus=0.2)
for _ in range(30):
    y = M[1] - rng.uniform(0.3, 2.4)
    if y < 0.05:
        continue
    cx, hw = in_river(y)
    x = cx + rng.uniform(-0.8, 0.8) * hw
    length = rng.uniform(0.12, 0.34)
    reflect.stroke([(x - length / 2, y), (x, y + 0.004), (x + length / 2, y)], [0.006, 0.026, 0.006], GOLDS[int(rng.integers(0, 3))],
                   geboren=BURST + rng.uniform(2, 14), dauer=rng.uniform(40, 64), periode=LOOP, ab=BURST - 1, s=0, kopf=0.1, weich=0.6, aus=0.25, glitzer=0.6, zufall=rng.random(), hell=1.3)

for sheet in SHEETS:
    sheet.build()

# ---------------------------------------------------------------- Kamera, Papier und Ausgabe
cam, cam_data = camera()
cam_data.lens, cam_data.clip_start, cam_data.clip_end = LENS, 0.3, 40 * D
cam.rotation_euler = (math.pi / 2, 0, 0)


def paper():
    """Papierstruktur: ein Blatt direkt vor der Kamera. Es dunkelt in feinen Fasern ab, hellt in anderen auf
    und wird zu den Ecken hin dunkler. Weil es an der Kamera hängt, liegt es still wie der Bogen, auf den gemalt ist."""
    mat, n, l, calc, attribute = nodes_of("Papier")
    coord = n.new("ShaderNodeTexCoord")

    def fibre(scale, stretch, detail=2.0):
        mapping, tex = n.new("ShaderNodeMapping"), n.new("ShaderNodeTexNoise")
        mapping.inputs["Scale"].default_value = stretch
        tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value = scale, detail
        l.new(coord.outputs["Object"], mapping.inputs[0])
        l.new(mapping.outputs[0], tex.inputs["Vector"])
        return tex.outputs["Fac"]

    grain, across_, down, wash = fibre(330, (1, 1, 1)), fibre(420, (0.07, 1, 1)), fibre(420, (1, 0.07, 1)), fibre(2.2, (1, 1, 1), 3)
    weave = calc("ADD", calc("MULTIPLY", calc("ADD", across_, down), 0.5), calc("MULTIPLY", grain, 0.6))  # um 0,8 herum
    corner = n.new("ShaderNodeVectorMath")
    corner.operation = "LENGTH"
    squash = n.new("ShaderNodeMapping")
    squash.inputs["Scale"].default_value = (1 / (0.48 * W / H), 1 / 0.48, 0)
    l.new(coord.outputs["Object"], squash.inputs[0])
    l.new(squash.outputs[0], corner.inputs[0])
    edge = n.new("ShaderNodeMapRange")
    edge.interpolation_type = "SMOOTHSTEP"
    edge.inputs["From Min"].default_value, edge.inputs["From Max"].default_value = 0.75, 1.45
    edge.inputs["To Min"].default_value, edge.inputs["To Max"].default_value = 0.0, 0.3
    l.new(corner.outputs["Value"], edge.inputs[0])
    dark = calc("SUBTRACT", calc("SUBTRACT", calc("MULTIPLY_ADD", calc("SUBTRACT", weave, 0.8), 0.42, 0.985), calc("MULTIPLY_ADD", wash, 0.12, -0.06)), edge.outputs[0])
    light = calc("MAXIMUM", calc("MULTIPLY", calc("SUBTRACT", weave, 0.86), 0.2), 0.0)
    tint, glow, clear, both, out = (n.new(kind) for kind in ("ShaderNodeCombineColor", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeAddShader", "ShaderNodeOutputMaterial"))
    for k in range(3):
        l.new(calc("MINIMUM", dark, 1.0), tint.inputs[k])
    l.new(tint.outputs[0], clear.inputs["Color"])
    glow.inputs["Color"].default_value = (1.0, 0.93, 0.82, 1)
    l.new(light, glow.inputs["Strength"])
    l.new(clear.outputs[0], both.inputs[0])
    l.new(glow.outputs[0], both.inputs[1])
    l.new(both.outputs[0], out.inputs["Surface"])
    mat.surface_render_method = "BLENDED"
    me = bpy.data.meshes.new("Papier")
    hw, hh = 0.5 * W / H, 0.5
    me.from_pydata([(-hw, -hh, 0), (hw, -hh, 0), (hw, hh, 0), (-hw, hh, 0)], [], [[0, 1, 2, 3]])
    me.materials.append(mat)
    ob = bpy.data.objects.new("Papier", me)
    ob.parent, ob.location = cam, (0, 0, -1.0 * LENS / 24)  # dort ist das Bild genau eine Einheit hoch
    scene.collection.objects.link(ob)


if not os.environ.get("WUNDERKERZE_OHNE_PAPIER"):
    paper()

START_AT = np.array([START[1][0], -START[0] * D, START[1][1]])
END_AT = np.array([MID[0], -D, MID[1]])
wanted = {int(x) for x in opt.frames.split(",")} if opt.frames else None
for f in range(FILM + LOOP + 1):
    if wanted is not None and f not in wanted:
        continue
    # Die Kamera fährt auf einer Geraden zurück. Der Abstand wächst so, dass das Bild gleichmäßig weiter wird.
    e = float(smooth(0, FLIGHT, f))
    q = START[0] ** (1 - e)
    cam.location = tuple(START_AT + (END_AT - START_AT) * (q - START[0]) / (1 - START[0]))
    key(cam, "location", f)
    for mat in (GLAZE, FIRE):
        value = mat.node_tree.nodes["Bild"].outputs[0]
        value.default_value = f
        key(value, "default_value", f)

    phase = TAU * (f - FILM) / LOOP
    for person, (a, b, c, tip) in zip((SHE, HE), tips_at(f, phase)):
        person["upper"].turn(a, f), person["fore"].turn(b, f), person["stick"].turn(c, f)
    # Die Köpfe: erst zur Sternschnuppe, dann zur Flamme, am Ende hinauf zum Feuerwerk
    up = float(smooth(RAISE[0] + 6, BURST, f))
    star = float(smooth(STAR[0] - 4, STAR[0] + 10, f) * (1 - smooth(STAR[1], STAR[1] + 14, f)))
    SHE["head"].turn(0.3 * up + 0.22 * star + 0.02 * math.sin(phase), f)
    HE["head"].turn(-0.3 * up - 0.1 * star - 0.02 * math.sin(phase + 1.3), f)
    # Die Rehe: Der Hirsch schaut zur Brücke und hebt den Kopf, sobald der Funke steigt, das Reh folgt einen Moment später
    for k, neck in enumerate(NECKS):
        low = 1 - float(smooth(SPARK + 2 + 14 * k, BURST - 2 + 14 * k, f))
        neck.turn((0.42 - 0.12 * k) * low + 0.025 * math.sin(phase + 2 * k), f)


def draw():
    """Stellt EEVEE ein und rendert die gewünschten Bilder als FORMAT_0000.png: ohne Licht, Schatten und
    Bewegungsunschärfe, die Farben kommen unverändert an (Standard statt AgX)."""
    scene.render.engine = "BLENDER_EEVEE"
    ee = scene.eevee
    ee.taa_render_samples = max(opt.samples, 16)
    ee.use_shadows = False
    ee.use_raytracing = False
    scene.render.use_motion_blur = False
    scene.render.filter_size = 1.3
    scene.render.fps = FPS
    scene.render.resolution_x, scene.render.resolution_y = SIZES[opt.format]
    scene.render.resolution_percentage = opt.scale
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.compression = 15
    world = bpy.data.worlds.new("Nacht")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.004, 0.006, 0.02, 1)
    scene.world = world

    comp = bpy.data.node_groups.new("Schein", "CompositorNodeTree")
    scene.compositing_node_group = comp
    comp.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    layers, glare, cout = comp.nodes.new("CompositorNodeRLayers"), comp.nodes.new("CompositorNodeGlare"), comp.nodes.new("NodeGroupOutput")
    glare.inputs["Type"].default_value = "Bloom"
    glare.inputs["Threshold"].default_value = 1.0
    glare.inputs["Strength"].default_value = 0.5
    glare.inputs["Size"].default_value = 0.4
    comp.links.new(layers.outputs["Image"], glare.inputs["Image"])
    comp.links.new(glare.outputs["Image"], cout.inputs[0])

    frames = [int(x) for x in opt.frames.split(",")] if opt.frames else range(opt.range[0], opt.range[1] + 1)
    for f in frames:
        scene.frame_set(f)
        scene.render.filepath = f"{opt.out}/{opt.format}_{f:04d}.png"
        bpy.ops.render.render(write_still=True)


draw()

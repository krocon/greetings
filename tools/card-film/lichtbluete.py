"""Baut und rendert den Kartenfilm "Lichtblüte": eine abstrakte Silvesterkarte in drei Akten, ohne Raketen.

Akt 1 (0 bis 3 s): Tiefblaue Nacht, unscharfe goldene Lichtperlen steigen auf. Ein Faden aus flüssigem Gold zieht
wie ein Uhrzeiger kurz vor zwölf einen Bogen nach oben und hinterlässt Goldstaub.
Akt 2 (3 bis 6 s): Am Scheitel hält der Lichtpunkt kurz inne und blüht dann zu einer Pusteblume aus Licht auf:
hauchdünne Halme mit Schirmchen, Blattgold und Kristallsplitter. Ab 4,1 s lösen sich die Schirmchen, die Kamera
gleitet hinein, und alles treibt an die Bildränder.
Akt 3 (ab 6 s): Die Bildmitte ist frei, ruhig und nachtblau: Dort steht später der Gruß. Am Rand kommt die Bewegung
sehr langsam zur Ruhe und bleibt als atmender Rahmen stehen. Im Bild gibt es keinen Text und keine Zahlen.

Aufruf und Bausteine siehe bausteine.py. Zusätzlich kennt diese Szene das Format "story" (9:16, 1080 × 1920):

    blender -b --factory-startup --python lichtbluete.py -- --format story --out ORDNER --range 0 299

Der Ursprung ist der Scheitelpunkt des Fadens und die Mitte der Blüte, die Kamera schaut immer genau nach +y.
Für die Schärfentiefe zählt eine Einheit als 5 cm (UNIT): Die Blende der Kamera wird entsprechend umgerechnet.
"""
import os
import sys

# Das Format 9:16 kennt bausteine.py nicht. Es läuft dort als "tall" durch, Größe und Bildaufbau setzt diese Datei.
STORY = "--format" in sys.argv and sys.argv[sys.argv.index("--format") + 1] == "story"
if STORY:
    sys.argv[sys.argv.index("--format") + 1] = "tall"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bausteine import *  # noqa: E402,F403  bringt auch bpy, math, np und Vector mit

rng = np.random.default_rng(2027)
fmt = "story" if STORY else opt.format
WIDTH, HEIGHT = {"story": (1080, 1920), "tall": SIZES["tall"], "wide": SIZES["wide"]}[fmt]
ASPECT = WIDTH / HEIGHT
LENS = 35.0
H1 = 24 / LENS  # Bildhöhe in Einheiten je Einheit Abstand
W1 = H1 * ASPECT
UNIT = 0.05
PROBE = bool(os.environ.get("LICHTBLUETE_PROBE"))  # gibt Kennzahlen aus, statt zu rendern
TAU = 2 * math.pi

# ---------------------------------------------------------------- Zeitplan (die Musik in tools/card-music richtet sich danach)
DRAW = (5, 82)  # der Faden zieht seinen Bogen
IGNITE = 91  # 3,0 s: nach kurzem Innehalten blüht der Lichtpunkt auf
LIFT = 122  # 4,1 s: die ersten Schirmchen lösen sich
FREE = 180  # 6,0 s: Ab hier ist die Bildmitte frei
ARRIVE = FREE - 8  # bis hierhin hat jedes Teilchen fast seinen ganzen Weg an den Rand hinter sich, und die Kamera ist fast am Ziel
CLEAR = (124, 164)  # Lichtperlen in der freien Fläche verlöschen
REST = 322  # ab hier steht alles, der Rahmen atmet nur noch (Schleife ab FILM)
DRIFT = 4.0  # wie lang das Davontreiben ausgleitet: Nach der halben Zeit sind 94 % des Wegs geschafft

# ---------------------------------------------------------------- Farben
# Durch die Filmumwandlung (AgX) wird aus diesem Goldton je nach Helligkeit Bernstein (#D9943A), Champagner (#F4CE85)
# und in den hellsten Kernen Elfenbein (#FFF8EC). Die Nacht (#060A18 bis #0F1A36) kommt erst im Compositor dazu.
GOLD = np.array([1.0, 0.53, 0.02])
AMBER = np.array([1.0, 0.43, 0.0])
IVORY = np.array([1.0, 0.72, 0.42])
PALE = np.array([1.0, 0.58, 0.12])
NIGHT_IN, NIGHT_OUT = (0x0F / 255, 0x1A / 255, 0x36 / 255), (0x06 / 255, 0x0A / 255, 0x18 / 255)

# ---------------------------------------------------------------- Bildaufbau je Format
# start/end: wo der Ursprung (Scheitel, Blüte) am Anfang und im Schlussbild steht, als Anteil von Breite und Höhe.
# calm: die freie Fläche als Superellipse (Mitte, Halbachsen, Rundung). Im 9:16 sind das 68 % des Bilds.
# Im Portal steht der Gruß oben (tall) oder rechts (wide), dort bleibt der Rahmen offen.
BILD = {
    "story": dict(start=(0.50, 0.60), end=(0.50, 0.50), calm=(0.50, 0.50, 0.430, 0.445, 3.2)),
    "tall": dict(start=(0.50, 0.52), end=(0.50, 0.42), calm=(0.50, 0.60, 0.245, 0.50, 3.0)),
    "wide": dict(start=(0.36, 0.52), end=(0.36, 0.50), calm=(0.62, 0.50, 0.47, 0.43, 2.6)),
}[fmt]
START, END, CALM = BILD["start"], BILD["end"], BILD["calm"]
FOCUS_END, FSTOP_END = 7.5, 4.0


def level(u, v):
    """Unter 1 liegt ein Bildpunkt in der freien Fläche."""
    cu, cv, a, b, n = CALM
    return (np.abs(u - cu) / a) ** n + (np.abs(v - cv) / b) ** n


def taper(u, v):
    """Wo der Rahmen ausläuft, weil dort im Portal der Gruß steht."""
    if fmt == "tall":
        return 1 - smooth(0.46, 0.62, v)
    if fmt == "wide":
        return 1 - smooth(0.50, 0.78, u)
    return np.ones_like(u)


def intrudes(u, v, r):
    """Ragt ein Lichtkreis mit Halbmesser r (Anteil der Bildhöhe) in die Fläche, die ruhig bleiben muss?"""
    cu, cv = CALM[:2]
    iu = u - np.sign(u - cu) * np.minimum(r / ASPECT, np.abs(u - cu))
    iv = v - np.sign(v - cv) * np.minimum(r, np.abs(v - cv))
    hit = level(iu, iv) < 1.0
    if fmt == "tall":
        hit |= v + r > 0.60
    if fmt == "wide":
        hit |= (u + r / ASPECT > 0.70) & (np.abs(v - 0.5) < 0.40)
    return hit


def coc(depth, focus=FOCUS_END, fstop=FSTOP_END):
    """Halbmesser des Unschärfekreises als Anteil der Bildhöhe."""
    d, df = np.maximum(depth, 0.05) * 1000 * UNIT, focus * 1000 * UNIT
    return 0.5 * (LENS / fstop) * LENS * np.abs(d - df) / (d * (df - LENS)) / 24


# ---------------------------------------------------------------- Kamera
# Bild, Abstand zum Ursprung, Anteil des Wegs vom Anfangs- zum Schlussbildaufbau, seitliches Pendeln
# Die Fahrt in die Blüte ist bei ARRIVE fast zu Ende. Danach schiebt sich die Kamera nur noch eine Handbreit vor: Davon
# treiben die Lichter im Vordergrund weiter sanft nach außen.
CAM_KEYS = [(0, (10.6, 0.0, 0.16)), (IGNITE + 3, (10.15, 0.03, 0.26)), (122, (9.3, 0.3, 0.2)), (146, (7.5, 0.78, -0.12)), (ARRIVE, (6.35, 0.97, -0.05)),
            (245, (6.1, 1.0, 0.0)), (318, (6.0, 1.0, 0.0))]


def cam_at(f):
    d, part, sway = spline(CAM_KEYS, min(max(f, 0), CAM_KEYS[-1][0]))
    u, v = START[0] + (END[0] - START[0]) * part, START[1] + (END[1] - START[1]) * part
    return np.array([-(u - 0.5) * W1 * d + sway, -d, -(v - 0.5) * H1 * d])


CAM_END = cam_at(REST)
CAM_PATH = np.array([cam_at(f) for f in range(FILM + 1)])


def screen(p, cam=CAM_END):
    """Weltpunkt → Anteil der Bildbreite, Anteil der Bildhöhe (von unten), Abstand entlang der Blickrichtung."""
    rel = np.asarray(p, float) - cam
    depth = rel[..., 1]
    return 0.5 + rel[..., 0] / (depth * W1), 0.5 + rel[..., 2] / (depth * H1), depth


def world(u, v, depth, cam=CAM_END):
    return cam + np.stack([(u - 0.5) * W1 * depth, depth, (v - 0.5) * H1 * depth], -1)


# ---------------------------------------------------------------- Knoten bauen
class Rechner:
    """Kurzschrift für Rechenknoten, in Materialien, Geometrieknoten und im Compositor."""

    def __init__(self, tree):
        self.n, self.l = tree.nodes, tree.links

    def feed(self, sockets, values):
        for socket, value in zip(sockets, values):
            if value is None:
                continue
            if isinstance(value, (int, float, tuple, list)):
                socket.default_value = value
            else:
                self.l.new(value, socket)

    def calc(self, op, a, b=None, c=None, clamp=False):
        node = self.n.new("ShaderNodeMath")
        node.operation, node.use_clamp = op, clamp
        self.feed(node.inputs, (a, b, c))
        return node.outputs[0]

    def vec(self, op, a, b=None, scale=None):
        node = self.n.new("ShaderNodeVectorMath")
        node.operation = op
        self.feed((node.inputs[0], node.inputs[1], node.inputs[3]), (a, b, scale))
        return node.outputs["Value" if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else "Vector"]

    def ramp(self, value, lo, hi, to_lo=0.0, to_hi=1.0):
        """Weicher Übergang von to_lo nach to_hi, während value von lo nach hi läuft."""
        node = self.n.new("ShaderNodeMapRange")
        node.interpolation_type = "SMOOTHSTEP"
        self.feed([node.inputs[k] for k in ("Value", "From Min", "From Max", "To Min", "To Max")], (value, lo, hi, to_lo, to_hi))
        return node.outputs[0]

    def unit(self, value, start, length):
        """(value - start) / length, auf 0 bis 1 begrenzt."""
        return self.calc("DIVIDE", self.calc("SUBTRACT", value, start), length, clamp=True)

    def ease_out(self, u, power=3.0):
        return self.calc("SUBTRACT", 1.0, self.calc("POWER", self.calc("SUBTRACT", 1.0, u), power))

    def lerp(self, a, b, t):
        return self.vec("ADD", a, self.vec("SCALE", self.vec("SUBTRACT", b, a), scale=t))

    def wave(self, frame):
        """Winkel, der in der Schleife genau einmal umläuft."""
        return self.calc("MULTIPLY", self.calc("SUBTRACT", frame, float(FILM)), TAU / LOOP)


def ease_out(u, power=3.0):
    return 1 - (1 - np.clip(u, 0, 1)) ** power


def drift(u):
    """Lösen und Davontreiben: weicher Beginn, sehr langes Ausgleiten."""
    return ease_out(smooth(0, 1, u), DRIFT)


def drift_time(t2):
    """Dauer des Davontreibens, so dass bei ARRIVE gut die halbe Zeit um ist."""
    return (ARRIVE - t2) * 2 * rng.uniform(0.9, 1.0, len(t2))


FRAME_VALUES = []  # Wertknoten "Bild" aller Materialien


def frame_value(nodes):
    node = nodes.new("ShaderNodeValue")
    node.name = "Bild"
    FRAME_VALUES.append(node.outputs[0])
    return node.outputs[0]


# ---------------------------------------------------------------- Geometrieknoten
def geometry_tree(name):
    tree = bpy.data.node_groups.new(name, "GeometryNodeTree")
    tree.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    tree.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    r = Rechner(tree)

    def attr(key, kind="FLOAT"):
        node = tree.nodes.new("GeometryNodeInputNamedAttribute")
        node.data_type = kind
        node.inputs["Name"].default_value = key
        return node.outputs["Attribute"]

    def finish(position):
        gin, gout, move = tree.nodes.new("NodeGroupInput"), tree.nodes.new("NodeGroupOutput"), tree.nodes.new("GeometryNodeSetPosition")
        tree.links.new(gin.outputs[0], move.inputs["Geometry"])
        tree.links.new(position, move.inputs["Position"])
        tree.links.new(move.outputs[0], gout.inputs[0])
        return tree

    return r, attr, tree.nodes.new("GeometryNodeInputSceneTime").outputs["Frame"], finish


def float_tree():
    """Bewegt jedes Teilchen als starres Ganzes: aus der Mitte (p0) in die Blüte (p1), dann an den Rand (p2).

    rel ist die Lage eines Punkts im Teilchen. Unterwegs taumelt es um achse (dreh), am Ziel wiegt es sich (wiege)
    und atmet entlang atem. Alles, was nach REST noch läuft, wiederholt sich mit der Schleife.
    """
    r, attr, frame, finish = geometry_tree("Schweben")
    u1, u2 = r.unit(frame, attr("t1"), attr("d1")), r.unit(frame, attr("t2"), attr("d2"))
    e1, e2 = r.ease_out(u1), r.ease_out(r.ramp(u2, 0.0, 1.0), DRIFT)
    wave = r.wave(frame)
    phi = attr("phi")
    center = r.lerp(r.lerp(attr("p0", "FLOAT_VECTOR"), attr("p1", "FLOAT_VECTOR"), e1), attr("p2", "FLOAT_VECTOR"), e2)
    breath = r.calc("MULTIPLY", r.calc("SINE", r.calc("MULTIPLY_ADD", phi, 0.25, wave)), e2)
    center = r.vec("ADD", center, r.vec("SCALE", attr("atem", "FLOAT_VECTOR"), scale=breath))
    angle = r.calc("ADD", r.calc("MULTIPLY", attr("dreh"), r.calc("MULTIPLY_ADD", e1, 0.35, r.calc("MULTIPLY", e2, 0.65))),
                   r.calc("MULTIPLY", r.calc("MULTIPLY", attr("wiege"), r.calc("SINE", r.calc("ADD", wave, phi))), e2))
    grow = r.calc("ADD", attr("keim"), r.calc("MULTIPLY", r.calc("SUBTRACT", 1.0, attr("keim")), r.ramp(u1, 0.2, 0.85)))
    turn = r.n.new("ShaderNodeVectorRotate")
    turn.rotation_type = "AXIS_ANGLE"
    r.feed((turn.inputs["Vector"], turn.inputs["Axis"], turn.inputs["Angle"]), (r.vec("SCALE", attr("rel", "FLOAT_VECTOR"), scale=grow), attr("achse", "FLOAT_VECTOR"), angle))
    return finish(r.vec("ADD", center, turn.outputs[0]))


def rise_tree():
    """Lichtperlen steigen wie Champagnerperlen: Jede lebt eine Schleifenlänge, steigt dabei um "steig" und beginnt neu."""
    r, attr, frame, finish = geometry_tree("Steigen")
    cycle = r.calc("FRACT", r.calc("ADD", r.calc("DIVIDE", r.calc("SUBTRACT", frame, float(FILM)), float(LOOP)), attr("phase")))
    up = r.n.new("ShaderNodeCombineXYZ")
    r.feed((up.inputs["Z"],), (r.calc("MULTIPLY", r.calc("SUBTRACT", cycle, 0.5), attr("steig")),))
    sway = r.vec("SCALE", attr("atem", "FLOAT_VECTOR"), scale=r.calc("SINE", r.calc("MULTIPLY_ADD", cycle, TAU, attr("phi"))))
    return finish(r.vec("ADD", r.vec("ADD", attr("p0", "FLOAT_VECTOR"), attr("rel", "FLOAT_VECTOR")), r.vec("ADD", up.outputs[0], sway)))


# ---------------------------------------------------------------- Materialien
def emitter(name, blended=False):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    n, l = mat.node_tree.nodes, mat.node_tree.links
    n.clear()
    r = Rechner(mat.node_tree)

    def attr(key, output="Fac"):
        node = n.new("ShaderNodeAttribute")
        node.attribute_name = key
        return node.outputs[output]

    def finish(strength, color=None):
        glow, out = n.new("ShaderNodeEmission"), n.new("ShaderNodeOutputMaterial")
        l.new(color or attr("farbe", "Color"), glow.inputs["Color"])
        l.new(strength, glow.inputs["Strength"])
        if blended:  # Licht wird addiert, nichts verdeckt
            clear, both = n.new("ShaderNodeBsdfTransparent"), n.new("ShaderNodeAddShader")
            l.new(clear.outputs[0], both.inputs[0])
            l.new(glow.outputs[0], both.inputs[1])
            l.new(both.outputs[0], out.inputs["Surface"])
            mat.surface_render_method = "BLENDED"
        else:  # wer gerade nicht leuchtet, ist durchsichtig und verdeckt nichts
            clear, both = n.new("ShaderNodeBsdfTransparent"), n.new("ShaderNodeMixShader")
            l.new(r.calc("MULTIPLY", strength, 2.0, clamp=True), both.inputs[0])  # schwaches Glimmen wird durchsichtig statt dunkel
            l.new(clear.outputs[0], both.inputs[1])
            l.new(glow.outputs[0], both.inputs[2])
            l.new(both.outputs[0], out.inputs["Surface"])
        mat.use_backface_culling = False
        return mat

    return r, attr, frame_value(n), finish


def facing(r, n, base, gloss, power):
    """Helligkeit je nachdem, wie eine Fläche zur Kamera steht: Flocken und Kristalle blitzen auf, wenn sie sich drehen."""
    geo = n.new("ShaderNodeNewGeometry")
    dot = r.calc("ABSOLUTE", r.vec("DOT_PRODUCT", geo.outputs["Normal"], geo.outputs["Incoming"]))
    return r.calc("MULTIPLY_ADD", r.calc("POWER", dot, power), gloss, base)


def twinkle(r, attr, frame):
    """Funkeln mit einer ganzen Zahl von Perioden je Schleife (takt)."""
    spark = r.calc("POWER", r.calc("MAXIMUM", r.calc("SINE", r.calc("MULTIPLY_ADD", r.wave(frame), attr("takt"), attr("phi"))), 0.0), 6.0)
    return r.calc("MULTIPLY_ADD", attr("funkel"), r.calc("MULTIPLY_ADD", spark, 3.0, -0.5), 1.0)


def swarm_material(name, strength, base=1.0, gloss=0.0, power=2.0):
    """Teilchen der Blüte: erscheinen bei t1, ein Teil (bleibt) verlischt auf dem Weg an den Rand, der Rest atmet dort."""
    r, attr, frame, finish = emitter(name)
    u2 = r.unit(frame, attr("t2"), attr("d2"))
    shown = r.ramp(r.unit(frame, attr("t1"), 8.0), 0.0, 1.0)
    stay = r.calc("MULTIPLY_ADD", r.calc("SUBTRACT", attr("bleibt"), 1.0), r.ramp(u2, 0.0, 0.32), 1.0)
    breath = r.calc("MULTIPLY_ADD", r.calc("MULTIPLY", r.calc("SINE", r.calc("MULTIPLY_ADD", attr("phi"), 0.25, r.wave(frame))), r.ramp(u2, 0.5, 1.0)), 0.18, 1.0)
    light = r.calc("MULTIPLY", r.calc("MULTIPLY", shown, stay), r.calc("MULTIPLY", breath, twinkle(r, attr, frame)))
    light = r.calc("MULTIPLY", light, r.calc("MULTIPLY", attr("hell"), facing(r, r.n, base, gloss, power)))
    return finish(r.calc("MULTIPLY", light, strength))


def dust_material(name, strength):
    """Goldstaub: leuchtet bei t1 auf und verglimmt über seine Lebenszeit d1."""
    r, attr, frame, finish = emitter(name)
    u1 = r.unit(frame, attr("t1"), attr("d1"))
    shown = r.calc("GREATER_THAN", frame, attr("t1"))
    fade = r.calc("POWER", r.calc("SUBTRACT", 1.0, u1), 1.6)
    light = r.calc("MULTIPLY", r.calc("MULTIPLY", shown, fade), r.calc("MULTIPLY", attr("hell"), twinkle(r, attr, frame)))
    return finish(r.calc("MULTIPLY", light, strength))


def pearl_material(name, strength):
    """Lichtperle: glimmt über eine Schleifenlänge auf und ab. Wer am Ende in der freien Fläche läge, verlischt vorher."""
    r, attr, frame, finish = emitter(name)
    cycle = r.calc("FRACT", r.calc("ADD", r.calc("DIVIDE", r.calc("SUBTRACT", frame, float(FILM)), float(LOOP)), attr("phase")))
    glow = r.calc("POWER", r.calc("SINE", r.calc("MULTIPLY", cycle, math.pi)), 2.0)
    stay = r.calc("MULTIPLY_ADD", r.calc("SUBTRACT", attr("bleibt"), 1.0), r.ramp(frame, float(CLEAR[0]), float(CLEAR[1])), 1.0)
    light = r.calc("MULTIPLY", r.calc("MULTIPLY", glow, stay), r.calc("MULTIPLY", attr("hell"), facing(r, r.n, 0.0, 1.0, 1.5)))
    return finish(r.calc("MULTIPLY", light, strength))


def stem_material(name, strength):
    """Halme der Blüte, als feste Röhren von der Mitte zu den Schirmchen. s läuft entlang des Halms von 0 nach 1.

    Der Halm wächst wie die Schirmchen (ease_out über t1, d1) und löst sich ab t2 von der Mitte her auf.
    """
    r, attr, frame, finish = emitter(name)
    s = attr("s")
    u1 = r.unit(frame, attr("t1"), attr("d1"))
    e1 = r.ease_out(u1)
    grown = r.ramp(r.calc("SUBTRACT", e1, s), 0.0, 0.02)
    tip = r.calc("MULTIPLY", r.calc("POWER", r.calc("SUBTRACT", 1.0, r.calc("DIVIDE", r.calc("SUBTRACT", e1, s), 0.22, clamp=True)), 3.0), r.calc("SUBTRACT", 1.0, r.calc("POWER", u1, 4.0)))
    gone = r.ramp(frame, r.calc("SUBTRACT", attr("t2"), 10.0), r.calc("ADD", attr("t2"), 26.0))
    keep = r.ramp(s, r.calc("MULTIPLY_ADD", gone, 1.06, -0.06), r.calc("MULTIPLY", gone, 1.06))
    shimmer = r.calc("MULTIPLY_ADD", r.calc("SINE", r.calc("ADD", r.calc("MULTIPLY_ADD", s, 14.0, attr("phi")), r.calc("MULTIPLY", frame, -0.21))), 0.25, 1.0)
    along = r.calc("MULTIPLY_ADD", s, 0.5, 0.5)
    light = r.calc("MULTIPLY", r.calc("MULTIPLY", grown, keep), r.calc("MULTIPLY", shimmer, r.calc("MULTIPLY_ADD", tip, 1.5, along)))
    return finish(r.calc("MULTIPLY", r.calc("MULTIPLY", light, attr("hell")), strength))


def thread_material(name, strength):
    """Der goldene Faden: Die Röhre folgt dem ganzen Bogen, sichtbar ist nur das Stück hinter dem Kopf (Knoten "Kopf").
    "Schweif" ist dessen Länge als Anteil des Bogens, sie schrumpft, wenn der Kopf am Scheitel innehält."""
    r, attr, frame, finish = emitter(name)
    head, tail = r.n.new("ShaderNodeValue"), r.n.new("ShaderNodeValue")
    head.name, tail.name = "Kopf", "Schweif"
    behind = r.calc("SUBTRACT", head.outputs[0], attr("s"))
    along = r.calc("DIVIDE", behind, r.calc("MAXIMUM", tail.outputs[0], 0.001), clamp=True)
    rest = r.calc("SUBTRACT", 1.0, along)
    body = r.calc("MULTIPLY", r.calc("GREATER_THAN", behind, 0.0), r.calc("MULTIPLY_ADD", r.calc("POWER", rest, 14.0), 5.0, r.calc("POWER", rest, 2.2)))
    body = r.calc("MULTIPLY", body, r.ramp(tail.outputs[0], 0.002, 0.04))  # ist der Schweif eingeholt, ist der Faden fort
    ripple = r.calc("MULTIPLY_ADD", r.calc("SINE", r.calc("MULTIPLY_ADD", attr("s"), 80.0, r.calc("MULTIPLY", frame, -0.5))), 0.14, 0.86)
    white = r.n.new("ShaderNodeMix")
    white.data_type = "RGBA"
    r.feed((white.inputs[0], white.inputs[6], white.inputs[7]), (r.calc("POWER", rest, 6.0), (*AMBER, 1), (*GOLD, 1)))
    return finish(r.calc("MULTIPLY", r.calc("MULTIPLY", body, ripple), strength), white.outputs[2])


def veil_material(name, strength):
    """Lichtschleier: große, weiche Flächen, deren Licht addiert wird. ecke läuft über die Fläche von -1 bis 1."""
    r, attr, frame, finish = emitter(name, blended=True)
    n = r.n
    fall = r.calc("POWER", r.calc("SUBTRACT", 1.0, r.vec("LENGTH", attr("ecke", "Vector")), clamp=True), 2.0)
    geo, tex = n.new("ShaderNodeNewGeometry"), n.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value, tex.inputs["Roughness"].default_value = 0.42, 3.0, 0.55
    r.l.new(geo.outputs["Position"], tex.inputs["Vector"])
    wisp = r.ramp(tex.outputs[0], 0.34, 0.74, 0.25, 1.0)
    u2 = r.unit(frame, attr("t2"), attr("d2"))
    shown = r.ramp(r.unit(frame, attr("t1"), attr("d1")), 0.0, 0.6)
    stay = r.calc("MULTIPLY_ADD", r.calc("SUBTRACT", attr("bleibt"), 1.0), r.ramp(u2, 0.0, 0.8), 1.0)
    breath = r.calc("MULTIPLY_ADD", r.calc("MULTIPLY", r.calc("SINE", r.calc("MULTIPLY_ADD", attr("phi"), 0.25, r.wave(frame))), r.ramp(u2, 0.5, 1.0)), 0.3, 1.0)
    light = r.calc("MULTIPLY", r.calc("MULTIPLY", fall, wisp), r.calc("MULTIPLY", r.calc("MULTIPLY", shown, stay), breath))
    return finish(r.calc("MULTIPLY", r.calc("MULTIPLY", light, attr("hell")), strength))


# ---------------------------------------------------------------- Netze
def sphere(seg=8):
    th, ph = np.linspace(0, math.pi, max(seg // 2, 3) + 1), np.linspace(0, TAU, seg, endpoint=False)
    g = np.stack([np.outer(np.sin(th), np.cos(ph)), np.outer(np.sin(th), np.sin(ph)), np.outer(np.cos(th), np.ones(seg))], -1)
    idx = np.arange(g.shape[0] * seg).reshape(g.shape[0], seg)
    nxt = np.roll(idx, -1, 1)
    return g.reshape(-1, 3), np.stack([idx[:-1], idx[1:], nxt[1:], nxt[:-1]], -1).reshape(-1, 4)


OCTA = (np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1.0]]),
        np.array([[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]]))


def tubes(paths, radius, sides=3):
    """Dünne Röhren entlang von Bahnen der Form (Anzahl, Punkte, 3). Liefert Punkte, Flächen und den Anteil entlang der Bahn."""
    paths = np.asarray(paths, float)
    count, points = paths.shape[:2]
    tang = np.gradient(paths, axis=1)
    tang /= np.linalg.norm(tang, axis=2, keepdims=True) + 1e-12
    ref = np.where(np.abs(tang[..., 1:2]) < 0.9, np.array([0, 1.0, 0]), np.array([1.0, 0, 0]))
    u = np.cross(tang, ref)
    u /= np.linalg.norm(u, axis=2, keepdims=True)
    v = np.cross(tang, u)
    th = np.linspace(0, TAU, sides, endpoint=False)
    ring = np.cos(th)[None, None, :, None] * u[:, :, None, :] + np.sin(th)[None, None, :, None] * v[:, :, None, :]
    verts = paths[:, :, None, :] + ring * np.broadcast_to(np.asarray(radius, float), (count, points))[:, :, None, None]
    idx = np.arange(count * points * sides).reshape(count, points, sides)
    nxt = np.roll(idx, -1, 2)
    faces = np.stack([idx[:, :-1], nxt[:, :-1], nxt[:, 1:], idx[:, 1:]], -1).reshape(-1, 4)
    along = np.broadcast_to(np.linspace(0, 1, points)[None, :, None], (count, points, sides))
    return verts.reshape(-1, 3), faces, along.reshape(-1)


def directions(count, jitter=0.5):
    """Gleichmäßig über die Kugel verteilte Richtungen, leicht verwackelt."""
    i = np.arange(count) + 0.5
    lift, turn = np.arccos(1 - 2 * i / count), math.pi * (1 + 5 ** 0.5) * i
    d = np.stack([np.cos(turn) * np.sin(lift), np.sin(turn) * np.sin(lift), np.cos(lift)], -1)
    d += rng.normal(0, jitter / math.sqrt(count), (count, 3))
    return d / np.linalg.norm(d, axis=1)[:, None]


def rotations(count):
    """Zufällige Drehungen als Matrizen (Anzahl, 3, 3)."""
    q = rng.normal(0, 1, (count, 4))
    w, x, y, z = (q / np.linalg.norm(q, axis=1)[:, None]).T
    return np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w),
                     2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1).reshape(count, 3, 3)


def aligned(axis):
    """Drehungen, die +z auf die gegebenen Richtungen legen, mit zufälliger Drehung um diese Achse."""
    z = axis / np.linalg.norm(axis, axis=1)[:, None]
    ref = np.where(np.abs(z[:, 2:3]) < 0.9, np.array([0, 0, 1.0]), np.array([1.0, 0, 0]))
    x = np.cross(ref, z)
    x /= np.linalg.norm(x, axis=1)[:, None]
    y = np.cross(z, x)
    roll = rng.uniform(0, TAU, len(z))[:, None]
    x, y = x * np.cos(roll) + y * np.sin(roll), y * np.cos(roll) - x * np.sin(roll)
    return np.stack([x, y, z], -1)


FLOATS = {"t1": 0.0, "d1": 1.0, "t2": 9999.0, "d2": 1.0, "dreh": 0.0, "wiege": 0.0, "phi": 0.0, "hell": 1.0, "bleibt": 1.0, "takt": 3.0,
          "funkel": 0.0, "keim": 1.0, "phase": 0.0, "steig": 0.0, "s": 0.0}
VECTORS = ("rel", "p0", "p1", "p2", "achse", "atem", "ecke")


class Schwarm:
    """Sammelt Teilchen samt ihrer Werte je Punkt. Jedes Teilchen ist ein kleines Netz (rel), das als Ganzes fliegt."""

    def __init__(self):
        self.mesh, self.data, self.colors = Mesh(), {key: [] for key in (*FLOATS, *VECTORS)}, []

    def add(self, rel, faces, color, each=None, **values):
        """rel: (Anzahl, Punkte, 3). values gelten je Teilchen, each je Punkt (Anzahl, Punkte) oder (Punkte,)."""
        rel = np.asarray(rel, float)
        count, points = rel.shape[:2]
        faces = np.asarray(faces, int)
        values.setdefault("p1", values.get("p0", np.zeros(3)))
        values.setdefault("p2", values["p1"])
        values.setdefault("p0", values["p1"])
        values.setdefault("achse", (0.0, 0.0, 1.0))
        rest = np.broadcast_to(np.asarray(values["p1"], float), (count, 3))
        self.mesh.add((rest[:, None, :] + rel).reshape(-1, 3), (faces[None] + (np.arange(count) * points)[:, None, None]).reshape(-1, faces.shape[1]))
        for key in self.data:
            if key == "rel":
                column = rel.reshape(-1, 3)
            elif key in VECTORS:
                source = (each or {}).get(key)
                column = np.broadcast_to(np.asarray(source, float), (count, points, 3)).reshape(-1, 3) if source is not None else np.repeat(
                    np.broadcast_to(np.asarray(values.get(key, np.zeros(3)), float), (count, 3)), points, 0)
            else:
                column = np.repeat(np.broadcast_to(np.asarray(values.get(key, FLOATS[key]), float), (count,)), points)
                if each and key in each:
                    column = column * np.broadcast_to(np.asarray(each[key], float), (count, points)).reshape(-1) if key == "hell" else np.broadcast_to(
                        np.asarray(each[key], float), (count, points)).reshape(-1)
            self.data[key].append(column)
        rgba = np.concatenate([np.broadcast_to(np.asarray(color, float), (count, 3)), np.ones((count, 1))], 1)
        self.colors.append(np.repeat(rgba, points, 0))

    def build(self, name, mat, tree=None, smooth_faces=True):
        me = self.mesh.build(name, [mat], (0,) if smooth_faces else ())
        for key in self.data:
            kind, field = ("FLOAT_VECTOR", "vector") if key in VECTORS else ("FLOAT", "value")
            me.attributes.new(key, kind, "POINT").data.foreach_set(field, np.concatenate(self.data[key]).ravel())
        me.color_attributes.new("farbe", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.concatenate(self.colors).ravel())
        ob = place(me)
        ob.visible_shadow = False
        if tree:
            ob.modifiers.new(tree.name, "NODES").node_group = tree
        return ob


def golds(count, warm=0.5, ivory=0.0):
    """Farben zwischen Bernstein und Champagner, ein Anteil in Elfenbein."""
    mix = rng.random(count)[:, None] ** (0.5 / warm)  # warm über 0,5 neigt zu Champagner, darunter zu Bernstein
    color = AMBER + (GOLD - AMBER) * mix
    white = rng.random(count) < ivory
    color[white] = IVORY
    return color


# ---------------------------------------------------------------- Ziele am Bildrand
def frame_targets(count, shares, reach=1.3):
    """Orte im Schlussbild für count Teilchen: Anteil der Breite, der Höhe und Abstand von der Kamera.

    shares: Anteile nah (große Lichtkreise), mittel (scharf), fern (kleine Lichtkreise)."""
    us, vs = np.empty(0), np.empty(0)
    while len(us) < count:
        u, v = rng.uniform(-0.10, 1.10, 6 * count), rng.uniform(-0.06, 1.06, 6 * count)
        ok = rng.random(6 * count) < smooth(1.0, reach, level(u, v)) * taper(u, v)
        us, vs = np.concatenate([us, u[ok]]), np.concatenate([vs, v[ok]])
    us, vs = us[:count].copy(), vs[:count].copy()
    if fmt != "wide":  # links und rechts gleich dicht: jedes zweite Ziel ist das leicht versetzte Spiegelbild seines Vorgängers
        pairs = count // 2
        us[1:2 * pairs:2] = 2 * CALM[0] - us[0:2 * pairs:2] + rng.normal(0, 0.02, pairs)
        vs[1:2 * pairs:2] = vs[0:2 * pairs:2] + rng.normal(0, 0.08, pairs)
    kind = rng.choice(3, count, p=shares)
    depth = np.where(kind == 0, rng.uniform(2.0, 3.4, count), np.where(kind == 1, rng.uniform(6.0, 9.5, count), 11 + 8 * rng.random(count) ** 1.5))
    return us[:count], vs[:count], depth


def to_frame(bloom, shares, size=0.0):
    """Ordnet den Teilchen der Blüte Ziele am Rand zu: nach Winkel um die Blüte (so kreuzt niemand die Mitte) und nach
    Tiefe (was vorn blüht, landet vorn). size: Halbmesser des Teilchens, bei Schleiern zählt er statt der Unschärfe."""
    count = len(bloom)
    u, v, depth = frame_targets(count, shares)
    tu, tv, td = np.empty(count), np.empty(count), np.empty(count)
    by_angle = np.argsort(np.arctan2(bloom[:, 2], bloom[:, 0]))
    order = np.argsort(np.arctan2(v - END[1], (u - END[0]) * ASPECT))
    tu[by_angle], tv[by_angle] = u[order], v[order]
    td[np.argsort(bloom[:, 1] + rng.normal(0, 0.5, count))] = np.sort(depth)
    radius = np.maximum(coc(td) * 1.3, size / (td * H1))
    for _ in range(120):  # nach außen schieben, bis nichts mehr in die freie Fläche ragt
        bad = intrudes(tu, tv, 0.9 * radius)
        if not bad.any():
            break
        tu[bad], tv[bad] = CALM[0] + (tu[bad] - CALM[0]) * 1.03, CALM[1] + (tv[bad] - CALM[1]) * 1.03
    spread = 1 + rng.uniform(0, 1.6, count) * radius  # sonst reihen sich die großen Lichtkreise genau an der Grenze auf
    tu, tv = CALM[0] + (tu - CALM[0]) * spread, CALM[1] + (tv - CALM[1]) * spread
    out = np.stack([(tu - CALM[0]) * ASPECT, np.zeros(count), tv - CALM[1]], -1)
    out /= np.linalg.norm(out, axis=1)[:, None] + 1e-9
    return world(tu, tv, td), out * (0.006 * td * rng.uniform(0.5, 1.5, count))[:, None]


def flight(p0, p1, p2, t1, d1, t2, d2, f):
    """Ort der Teilchen im Bild f, wie ihn die Geometrieknoten "Schweben" rechnen (ohne Atmen)."""
    e1, e2 = ease_out((f - t1) / d1)[:, None], drift((f - t2) / d2)[:, None]
    mid = p0 + (p1 - p0) * e1
    return mid + (p2 - mid) * e2


def clearance(p0, p1, p2, t1, d1, t2, d2):
    """Kleinster Abstand jedes Teilchens zur Kamera über den ganzen Film."""
    best = np.full(len(p1), 1e9)
    for f in range(0, FILM + 1, 2):
        best = np.minimum(best, np.linalg.norm(flight(p0, p1, p2, t1, d1, t2, d2, f) - CAM_PATH[f], axis=1))
    return best


REPORT = {}


def launch(swarm, name, rel, faces, color, bloom, shares, keep, each=None, size=0.0, **values):
    """Teilchen, die aus der Mitte in die Blüte (bloom) fliegen und von dort an den Rand treiben."""
    count = len(bloom)
    goal, breath = to_frame(bloom, shares, size)
    stays = (rng.random(count) < keep) * 0.7  # wer bleibt, leuchtet am Rand etwas leiser
    origin = np.zeros((count, 3))
    near = clearance(origin, bloom, goal, values["t1"], values["d1"], values["t2"], values["d2"])
    values["hell"] = np.where(near < 0.55, 0.0, np.broadcast_to(np.asarray(values.get("hell", 1.0), float), (count,)))  # nichts fliegt durch die Linse
    REPORT[name] = f"{count} Teilchen, {int((stays > 0).sum())} bleiben, kleinster Abstand zur Kamera {near.min():.2f}, ausgeblendet {int((near < 0.55).sum())}"
    u, v, _ = screen(goal[stays > 0])
    inside = (u > 0) & (u < 1) & (v > 0) & (v < 1)
    REPORT[name] += f", im Bild {int(inside.sum())}: links {int((inside & (u < 0.15)).sum())}, rechts {int((inside & (u > 0.85)).sum())}, oben {int((inside & (v > 0.85)).sum())}, unten {int((inside & (v < 0.15)).sum())}"
    swarm.add(rel, faces, color, each, p0=origin, p1=bloom, p2=goal, atem=breath, bleibt=stays, phi=rng.uniform(0, TAU, count), **values)


# ---------------------------------------------------------------- Der Faden
RC = 1.6  # Halbmesser des gedachten Zifferblatts, sein Mittelpunkt liegt RC unter dem Scheitel


def arc(q):
    """Der Bogen des Fadens: beginnt nahe der Mitte des Zifferblatts kurz nach sechs, schwingt links herum aus und
    kommt wie ein Zeiger bei zwölf im Ursprung an. Unterwegs rückt er von der Kamera weg."""
    q = np.asarray(q, float)
    a = np.radians(202 + 158 * q)
    r = RC * (0.16 + 0.84 * q ** 0.85)
    return np.stack([r * np.sin(a), -0.9 * (1 - q) ** 1.6, -RC + r * np.cos(a)], -1)


_q = np.linspace(0, 1, 800)
_len = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(arc(_q), axis=0), axis=1))])
_len /= _len[-1]


def thread(s):
    """Punkt auf dem Bogen, s ist der Anteil der Bogenlänge."""
    return arc(np.interp(s, _len, _q))


def head_at(f):
    """Wie weit der Kopf des Fadens ist: seidig an- und auslaufend."""
    u = np.clip((np.asarray(f, float) - DRAW[0]) / (DRAW[1] - DRAW[0]), 0, 1)
    return u * u * u * (u * (u * 6 - 15) + 10)


THREAD = thread_material("Faden", 13.0)
_s = np.linspace(0, 1, 420)
verts, faces, along = tubes(thread(_s)[None], 0.006, 6)
line = Schwarm()
line.add(verts[None], faces, GOLD, each={"s": along})
line.build("Faden", THREAD)

GLOW, gn, gl, _ = material("Kern")
gn.clear()
core_light, core_out, core_value = gn.new("ShaderNodeEmission"), gn.new("ShaderNodeOutputMaterial"), gn.new("ShaderNodeValue")
core_clear, core_both, core_on = gn.new("ShaderNodeBsdfTransparent"), gn.new("ShaderNodeMixShader"), gn.new("ShaderNodeMath")
core_on.operation = "GREATER_THAN"
core_on.inputs[1].default_value = 0.003
core_light.inputs["Color"].default_value = (*IVORY, 1)
gl.new(core_value.outputs[0], core_light.inputs["Strength"])
gl.new(core_value.outputs[0], core_on.inputs[0])
gl.new(core_on.outputs[0], core_both.inputs[0])
gl.new(core_clear.outputs[0], core_both.inputs[1])
gl.new(core_light.outputs[0], core_both.inputs[2])
gl.new(core_both.outputs[0], core_out.inputs["Surface"])
core_mesh = Mesh()
core_mesh.add(*sphere(24))
core = place(core_mesh.build("Kern", [GLOW], (0,)))
core.visible_shadow = False
CORE_R = 0.03
# Bild, Leuchtkraft, Größe: Der Kopf zieht den Faden, hält inne, flammt beim Aufblühen auf und verglimmt
CORE_KEYS = np.array([(0, 0, 0.3), (DRAW[0], 0, 0.3), (DRAW[0] + 8, 46, 1), (DRAW[1], 46, 1), (IGNITE - 1, 24, 0.62), (IGNITE + 3, 240, 2.4),
                      (IGNITE + 11, 120, 2.0), (IGNITE + 28, 40, 1.6), (IGNITE + 44, 10, 1.2), (IGNITE + 58, 0, 0.8), (FILM + LOOP + 5, 0, 0.8)], float)

# ---------------------------------------------------------------- Goldstaub
DUST = dust_material("Goldstaub", 12.0)
dust = Schwarm()
_frames = np.arange(DRAW[0], DRAW[1] + 1, 0.25)
speck_v, speck_f = sphere(8)


def add_dust(where, born, push, life, size, bright):
    count = len(where)
    dust.add(speck_v[None] * size[:, None, None], speck_f, golds(count, 0.7), p0=where, p1=where + push, t1=born, d1=life, hell=bright,
             funkel=rng.uniform(0.3, 1.0, count), takt=rng.integers(5, 14, count), phi=rng.uniform(0, TAU, count))


count = 1800
s = rng.random(count) ** 0.85
born = np.interp(s, head_at(_frames), _frames) + rng.uniform(2, 14, count)
where = thread(s) + rng.normal(0, 1, (count, 3)) * rng.uniform(0.003, 0.028, (count, 1))
_tan = thread(np.minimum(s + 0.01, 1)) - thread(np.maximum(s - 0.01, 0))
push = rng.normal(0, 0.07, (count, 3)) + np.array([0, 0, -0.11]) - 1.0 * _tan  # sinkt und bleibt hinter dem Kopf zurück
add_dust(where, born, push, rng.uniform(40, 82, count), rng.uniform(0.002, 0.0045, count) * (1 + 1.2 * (rng.random(count) < 0.05)),
         rng.lognormal(0, 0.7, count))

# ---------------------------------------------------------------- Die Blüte
R = 1.55  # Halbmesser der Pusteblume
BREATH = np.array([0.55, 0.45, 0.70]) / np.linalg.norm([0.55, 0.45, 0.70])  # der Hauch, in dessen Richtung sich die Schirmchen nacheinander lösen
FLOAT = float_tree()


def umbrella(hairs=15, seed=0):
    """Ein Schirmchen: Samenkorn, Stiel und ein Kranz feiner Härchen. +z zeigt von der Blütenmitte nach außen.
    Liefert Punkte, Flächen und die Helligkeit je Punkt (die Spitzen der Härchen funkeln)."""
    local = np.random.default_rng(seed)
    t = np.linspace(0, 1, 5)
    turn = TAU * (np.arange(hairs) + local.uniform(-0.3, 0.3, hairs)) / hairs
    lean = np.radians(local.uniform(52, 68, hairs))[:, None] + 0.32 * t[None, :] ** 1.5
    length = local.uniform(0.115, 0.15, hairs)[:, None] * t[None, :]
    paths = np.stack([length * np.sin(lean) * np.cos(turn)[:, None], length * np.sin(lean) * np.sin(turn)[:, None], length * np.cos(lean)], -1)
    hv, hf, ha = tubes(paths, np.linspace(0.0016, 0.0009, 5)[None, :] * np.ones((hairs, 1)))
    sv, sf, sa = tubes(np.array([[(0, 0, -0.17), (0, 0, -0.085), (0, 0, 0.0)]]), 0.0017)
    bv, bf = sphere(6)
    parts = [(hv, hf, 0.6 + 1.4 * ha ** 3), (sv, sf, np.full(len(sv), 0.8)), (bv * 0.0065, bf, np.full(len(bv), 2.5)),
             (bv * np.array([0.0055, 0.0055, 0.017]) + np.array([0, 0, -0.18]), bf, np.full(len(bv), 1.6))]
    verts, faces, bright, offset = [], [], [], 0
    for pv, pf, pb in parts:
        verts.append(pv), faces.append(pf + offset), bright.append(pb)
        offset += len(pv)
    return np.concatenate(verts), np.concatenate(faces), np.concatenate(bright)


seeds, STEM = Schwarm(), stem_material("Halme", 2.2)
stems = Schwarm()
SEED = swarm_material("Schirmchen", 2.2)
for ring, (count, reach, scale, late) in enumerate([(250, 1.0, 1.0, 0.0), (84, 0.62, 0.78, 5.0)]):
    aim = directions(count, 0.6)
    tips = aim * (R * reach * rng.normal(1, 0.045, count))[:, None]
    t1, d1 = IGNITE + late + rng.uniform(0, 5, count), rng.uniform(36, 46, count)
    t2 = LIFT + 8 * (aim @ BREATH + 1) / 2 + rng.uniform(0, 4, count)
    d2 = drift_time(t2)
    phi = rng.uniform(0, TAU, count)
    # Halme: gerade Röhren, die im Material wachsen und sich wieder auflösen
    sv, sf, sa = tubes(tips[:, None, :] * np.linspace(0, 1, 10)[None, :, None], 0.0032)
    stems.add(sv.reshape(count, -1, 3), sf[: len(sf) // count], golds(count, 0.6), each={"s": sa.reshape(count, -1)}, t1=t1, d1=d1, t2=t2, phi=phi,
              hell=rng.uniform(0.6, 1.3, count))
    # Goldstaub, zu dem die Halme zerfallen
    for part in rng.uniform(0.25, 0.97, (3, count)):
        add_dust(tips * part[:, None], t2 - 12 + 18 * part + rng.uniform(0, 5, count), aim * 0.7 + rng.normal(0, 0.09, (count, 3)), rng.uniform(16, 28, count),
                 rng.uniform(0.002, 0.0045, count), rng.lognormal(-0.3, 0.5, count))
    # Schirmchen in drei Spielarten
    turn = aligned(aim)
    for kind in range(3):
        pick = np.arange(count) % 3 == kind
        uv, uf, ub = umbrella(13 + 2 * kind, kind + 10 * ring)
        rel = np.einsum("nij,kj->nki", turn[pick], uv * scale)
        spin = rng.normal(0, 1, (pick.sum(), 3))
        launch(seeds, f"Schirmchen {ring}.{kind}", rel, uf, golds(pick.sum(), 0.8), tips[pick], (0.0, 0.58, 0.42), 0.26, each={"hell": ub},
               t1=t1[pick], d1=d1[pick], t2=t2[pick], d2=d2[pick], keim=0.12, achse=spin / np.linalg.norm(spin, axis=1)[:, None],
               dreh=rng.normal(0, 1.3, pick.sum()), wiege=rng.uniform(0.08, 0.2, pick.sum()), funkel=0.25, takt=rng.integers(1, 5, pick.sum()))
stems.build("Halme", STEM)
dust.build("Goldstaub", DUST, FLOAT)
seeds.build("Schirmchen", SEED, FLOAT)


def cloud(count, inner, outer, power=0.6):
    """Orte in der Blüte zwischen zwei Halbmessern (Anteile von R)."""
    return directions(count, 2.0) * (R * (inner + (outer - inner) * rng.random(count) ** power))[:, None]


def timing(count, t1, d1, t2=(LIFT - 2, LIFT + 14)):
    lift = rng.uniform(*t2, count)
    return dict(t1=IGNITE + rng.uniform(*t1, count), d1=rng.uniform(*d1, count), t2=lift, d2=drift_time(lift))


def axes(count):
    spin = rng.normal(0, 1, (count, 3))
    return spin / np.linalg.norm(spin, axis=1)[:, None]


# Blattgold: zerknitterte Blättchen, die beim Taumeln aufblitzen
count = 440
rim = np.linspace(0, TAU, 6, endpoint=False)[None, :] + rng.uniform(-0.35, 0.35, (count, 6))
reach = rng.uniform(0.45, 1.0, (count, 6)) * rng.uniform(0.010, 0.026, (count, 1))
leaf = np.concatenate([np.zeros((count, 1, 3)), np.stack([reach * np.cos(rim), reach * np.sin(rim), reach * rng.normal(0, 0.28, (count, 6))], -1)], 1)
leaf = np.einsum("nij,nkj->nki", rotations(count), leaf)
flakes = Schwarm()
launch(flakes, "Blattgold", leaf, np.array([[0, i + 1, (i + 1) % 6 + 1] for i in range(6)]), golds(count, 0.6), cloud(count, 0.3, 1.25), (0.05, 0.50, 0.45), 0.32,
       achse=axes(count), dreh=rng.normal(0, 7, count), wiege=rng.uniform(0.25, 0.7, count), keim=0.3, **timing(count, (0, 22), (34, 56)))
flakes.build("Blattgold", swarm_material("Blattgold", 3.0, 0.35, 1.6, 5.0), FLOAT, smooth_faces=False)

# Kristallglas: gestreckte Doppelpyramiden, deren Flächen kurz weiß aufblitzen
count = 300
gem = OCTA[0][None] * rng.uniform(0.005, 0.012, (count, 1, 1)) * np.stack([np.ones(count), np.ones(count), rng.uniform(1.2, 2.4, count)], -1)[:, None, :]
gems = Schwarm()
launch(gems, "Kristalle", np.einsum("nij,nkj->nki", rotations(count), gem), OCTA[1], PALE, cloud(count, 0.45, 1.4), (0.1, 0.5, 0.4), 0.38, achse=axes(count),
       dreh=rng.normal(0, 9, count), wiege=rng.uniform(0.4, 1.0, count), keim=0.3, funkel=0.5, takt=rng.integers(2, 7, count), **timing(count, (0, 14), (26, 44)))
gems.build("Kristalle", swarm_material("Kristall", 30.0, 0.04, 1.0, 22.0), FLOAT, smooth_faces=False)

# Sternenstaub: winzige Lichtpunkte, die den Nebel füllen
count = 900
stars = Schwarm()
launch(stars, "Sternenstaub", OCTA[0][None] * rng.uniform(0.0035, 0.0075, (count, 1, 1)), OCTA[1], golds(count, 0.7), cloud(count, 0.15, 1.5), (0.15, 0.45, 0.4), 0.26,
       funkel=rng.uniform(0.4, 1.0, count), takt=rng.integers(2, 9, count), hell=rng.lognormal(0, 0.5, count), **timing(count, (0, 18), (28, 50)))
stars.build("Sternenstaub", swarm_material("Sternenstaub", 10.0), FLOAT)

# Lichtperlen der Blüte: Sie werden am Rand zu den großen, weichen Lichtkreisen
count = 170
orb_v, orb_f = sphere(14)
orbs = Schwarm()
launch(orbs, "Lichtperlen", orb_v[None] * rng.uniform(0.012, 0.03, (count, 1, 1)), orb_f, golds(count, 0.5), cloud(count, 0.5, 1.6), (0.22, 0.2, 0.58), 0.42,
       hell=rng.lognormal(0, 0.35, count), funkel=0.12, takt=rng.integers(1, 3, count), **timing(count, (2, 20), (32, 52)))
orbs.build("Lichtperlen", swarm_material("Lichtperle", 11.0, 0.0, 1.0, 1.5), FLOAT)

# Lichtschleier: Nebel um die Blüte, der an den Rändern als sanftes Glimmen stehen bleibt
count = 26
size = rng.uniform(1.6, 3.6, count)
quad = np.array([[-1, 0, -1], [1, 0, -1], [1, 0, 1], [-1, 0, 1.0]])
veils = Schwarm()
launch(veils, "Schleier", quad[None] * size[:, None, None], np.array([[0, 1, 2, 3]]), golds(count, 0.35), cloud(count, 0.1, 1.0), (0.0, 0.5, 0.5), 1.0,
       each={"ecke": quad}, size=0.62 * size, hell=rng.uniform(0.5, 1.0, count), **timing(count, (0, 12), (30, 50)))
veils.data["bleibt"] = [np.full_like(veils.data["bleibt"][0], 0.34)]  # am Rand nur noch ein Hauch
veils.build("Schleier", veil_material("Schleier", 0.03), FLOAT)

# ---------------------------------------------------------------- Aufsteigende Lichtperlen
count, front = 560, 26
where = np.stack([rng.uniform(-7.5, 7.5, count), rng.uniform(-9.5, 17, count), rng.uniform(-9, 8.5, count)], -1)
# ein paar Perlen dicht vor der Anfangskamera: Sie ergeben in Akt 1 die großen, weichen Lichtkreise im Vordergrund
where[:front] = world(rng.uniform(-0.1, 1.1, front), rng.uniform(-0.05, 1.05, front), rng.uniform(1.8, 6.0, front), CAM_PATH[0])
steig = rng.uniform(0.5, 1.7, count)
sway = np.stack([rng.normal(0, 0.05, count), np.zeros(count), np.zeros(count)], -1)
low, high = where - np.array([0, 0, 0.5]) * steig[:, None], where + np.array([0, 0, 0.5]) * steig[:, None]
# Nichts steigt dicht an der Kamera vorbei, und im Schlussbild bleibt nur, wessen Lichtkreis die freie Fläche nicht berührt
near = np.min([np.linalg.norm(p[:, None, :] - CAM_PATH[None, ::4, :], axis=2).min(1) for p in (low, where, high)], 0)
stays = np.ones(count, bool)
for p in (low, where, high):
    u, v, depth = screen(p)
    stays &= (depth < 0.3) | ~(intrudes(u, v, coc(depth) * 1.3 + 0.012) | (coc(depth) > 0.027))  # auch kein riesiger Lichtkreis im Rahmen
radius = rng.uniform(0.009, 0.026, count)
radius[:front] *= 0.6
pearls = Schwarm()
pearls.add(orb_v[None] * radius[:, None, None], orb_f, golds(count, 0.5), p0=where, atem=sway, steig=steig, phase=rng.random(count),
           phi=rng.uniform(0, TAU, count), bleibt=stays * 0.34, hell=np.where(near < 0.35, 0.0, rng.lognormal(0, 0.45, count)))
pearls.build("Perlen", pearl_material("Perle", 26.0), rise_tree())
REPORT["Perlen"] = f"{count} Perlen, {int(stays.sum())} bleiben im Schlussbild, zu nah an der Kamera {int((near < 0.35).sum())}"

# ---------------------------------------------------------------- Kamera
cam, cam_data = camera()
cam_data.lens, cam_data.clip_start, cam_data.clip_end = LENS, 0.05, 200
cam.rotation_euler = (math.pi / 2, 0, 0)
cam_data.dof.use_dof = True
cam_data.dof.aperture_ratio = 1.28  # leicht hochovale Lichtkreise wie bei einem anamorphen Objektiv

world_data = bpy.data.worlds.new("Nacht")
world_data.use_nodes = True
world_data.node_tree.nodes["Background"].inputs["Color"].default_value = (0, 0, 0, 1)
scene.world = world_data


def stage(f):
    """Alles, was sich je Bild von Hand bewegt: Kamera, Schärfe, Kopf des Fadens und die Bildnummer der Materialien."""
    pos = cam_at(f)
    cam.location = pos
    h = float(head_at(f))
    tip = thread(h)
    reach = abs(pos[1])
    focus = abs(pos[1] - tip[1]) if f < IGNITE else 0.5 * (reach + FOCUS_END + math.sqrt((reach - FOCUS_END) ** 2 + 0.3))
    cam_data.dof.focus_distance = focus
    # Blende: offen für weiche Lichtperlen, zur Blüte abgeblendet, damit die ganze Pusteblume scharf bleibt. EEVEE rechnet
    # die Schärfentiefe in Metern je Einheit, deshalb steht hier die Blende mal UNIT.
    cam_data.dof.aperture_fstop = UNIT * float(np.interp(f, [0, IGNITE - 6, IGNITE + 20, 160, 235], [2.8, 2.8, 6.0, 6.0, FSTOP_END]))
    key(cam, "location", f), key(cam_data.dof, "focus_distance", f), key(cam_data.dof, "aperture_fstop", f)
    for value in FRAME_VALUES:
        value.default_value = f
        key(value, "default_value", f)
    nodes = THREAD.node_tree.nodes
    nodes["Kopf"].outputs[0].default_value = h
    nodes["Schweif"].outputs[0].default_value = 0.5 * (1 - float(smooth(DRAW[1] - 6, IGNITE - 1, f)))
    key(nodes["Kopf"].outputs[0], "default_value", f), key(nodes["Schweif"].outputs[0], "default_value", f)
    core.location = tip
    core.scale = (CORE_R * float(np.interp(f, CORE_KEYS[:, 0], CORE_KEYS[:, 2])),) * 3
    core_value.outputs[0].default_value = float(np.interp(f, CORE_KEYS[:, 0], CORE_KEYS[:, 1]))
    key(core, "location", f), key(core, "scale", f), key(core_value.outputs[0], "default_value", f)
    return pos, tip


# ---------------------------------------------------------------- Bild: Schein, Lichtstrahlen, Nacht und Filmkorn
def compositor():
    """Das Bild der Szene ist Licht auf Schwarz. Hier kommen der weiche Schein, die Lichtstrahlen aus der Blüte und ein
    waagerechter Lichtreflex dazu. Dann wird es in Bildschirmfarben umgewandelt, über den Nachthimmel gelegt (so treffen
    dessen Farben genau die Vorgabe) und bekommt feines Korn."""
    comp = bpy.data.node_groups.new("Lichtblüte", "CompositorNodeTree")
    scene.compositing_node_group = comp
    comp.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    n, l, r = comp.nodes, comp.links, Rechner(comp)
    image = n.new("CompositorNodeRLayers").outputs["Image"]

    def glare(kind, source, **settings):
        node = n.new("CompositorNodeGlare")
        node.inputs["Type"].default_value = kind
        node.inputs["Quality"].default_value = "High"
        l.new(source, node.inputs["Image"])
        for name, value in settings.items():
            node.inputs[name.replace("_", " ")].default_value = value
        return node

    def blend(mode, a, b, factor=1.0):
        node = n.new("ShaderNodeMix")
        node.data_type, node.blend_type = "RGBA", mode
        node.clamp_result = False
        r.feed((node.inputs[0], node.inputs[6], node.inputs[7]), (factor, a, b))
        return node.outputs[2]

    coords = n.new("CompositorNodeImageCoordinates")
    l.new(image, coords.inputs["Image"])
    xyz = n.new("ShaderNodeSeparateXYZ")
    l.new(coords.outputs["Normalized"], xyz.inputs[0])
    bloom = glare("Bloom", image, Threshold=1.0, Smoothness=0.6, Strength=0.22, Size=0.5, Saturation=1.0)
    # Lichtstrahlen und der waagerechte Reflex entstehen nur aus dem Licht rund um Kopf und Blüte (Halbmesser "reach"),
    # sonst zöge jede Lichtperle einen Strich
    rays, sun_x, sun_y, reach = (n.new("ShaderNodeValue") for _ in range(4))
    sx = r.calc("MULTIPLY", r.calc("SUBTRACT", xyz.outputs["X"], sun_x.outputs[0]), ASPECT)
    sy = r.calc("SUBTRACT", xyz.outputs["Y"], sun_y.outputs[0])
    away = r.calc("SQRT", r.calc("ADD", r.calc("MULTIPLY", sx, sx), r.calc("MULTIPLY", sy, sy)))
    streak = glare("Streaks", blend("MULTIPLY", image, r.ramp(away, 0.015, 0.07, 1.0, 0.0)), Threshold=8.0, Smoothness=0.3, Strength=1.0, Streaks=2,
                   Streaks_Angle=0.0, Iterations=4, Fade=0.94, Color_Modulation=0.0)
    lit = blend("ADD", bloom.outputs["Image"], streak.outputs["Glare"], 0.3)
    soft_source = n.new("CompositorNodeBlur")
    soft_source.inputs["Size"].default_value = (5.0 * opt.scale / 100,) * 2
    l.new(blend("MULTIPLY", image, r.ramp(away, r.calc("MULTIPLY", reach.outputs[0], 0.3), reach.outputs[0], 1.0, 0.0)), soft_source.inputs["Image"])
    beams = glare("Sun Beams", soft_source.outputs[0], Threshold=0.6, Smoothness=0.5, Strength=1.0, Size=0.42)
    lit = blend("ADD", lit, beams.outputs["Glare"], rays.outputs[0])

    show = n.new("CompositorNodeConvertToDisplay")
    show.view_settings.view_transform = "AgX"
    show.view_settings.look = "AgX - Punchy"
    l.new(lit, show.inputs["Image"])

    # Nachthimmel: innen #0F1A36, zu den Rändern #060A18, mit einem Hauch Wolkigkeit, damit er samtig wirkt
    dx = r.calc("MULTIPLY", r.calc("SUBTRACT", xyz.outputs["X"], CALM[0]), ASPECT / max(ASPECT, 1.0) * 1.9)
    dy = r.calc("MULTIPLY", r.calc("SUBTRACT", xyz.outputs["Y"], CALM[1]), 1 / max(ASPECT, 1.0) * 1.9)
    far = r.calc("SQRT", r.calc("ADD", r.calc("MULTIPLY", dx, dx), r.calc("MULTIPLY", dy, dy)))
    cloud_tex = n.new("ShaderNodeTexNoise")
    cloud_tex.inputs["Scale"].default_value, cloud_tex.inputs["Detail"].default_value = 2.2, 2.0
    l.new(coords.outputs["Uniform"], cloud_tex.inputs["Vector"])
    far = r.calc("ADD", far, r.calc("MULTIPLY", r.calc("SUBTRACT", cloud_tex.outputs[0], 0.5), 0.22))
    night = blend("MIX", (*NIGHT_IN, 1), (*NIGHT_OUT, 1), r.ramp(far, 0.12, 1.05))
    picture = blend("SCREEN", night, show.outputs[0])

    # Filmkorn: je Bild neues Rauschen, in den Mitteltönen am stärksten, in tiefem Schwarz und in den Lichtern zurückhaltend
    grain_w = n.new("ShaderNodeValue")
    noise_sum = None
    for shift in (0.0, 37.3):
        tex = n.new("ShaderNodeTexWhiteNoise")
        tex.noise_dimensions = "4D"
        # krumme Faktoren: Mit ganzzahligen Pixelkoordinaten zeigt das Rauschen ein feines Gittermuster
        l.new(r.vec("MULTIPLY", coords.outputs["Pixel"], (0.7548777 + 0.11 * shift, 0.5698403 + 0.07 * shift, 1.0)), tex.inputs["Vector"])
        l.new(r.calc("ADD", grain_w.outputs[0], shift), tex.inputs["W"])
        noise_sum = tex.outputs["Value"] if noise_sum is None else r.calc("ADD", noise_sum, tex.outputs["Value"])
    soft = n.new("CompositorNodeBlur")
    soft.inputs["Size"].default_value = (max(1.0, 1.2 * opt.scale / 100),) * 2  # Korn etwas größer als ein Pixel, wie auf Film
    l.new(r.calc("SUBTRACT", noise_sum, 1.0), soft.inputs["Image"])
    gray = n.new("CompositorNodeRGBToBW")
    l.new(picture, gray.inputs[0])
    mid = r.calc("MULTIPLY", gray.outputs[0], r.calc("SUBTRACT", 1.0, gray.outputs[0]), clamp=True)
    amount = r.calc("MULTIPLY_ADD", mid, 0.12, 0.021)
    picture = blend("ADD", picture, r.calc("MULTIPLY", soft.outputs[0], amount))

    out = n.new("NodeGroupOutput")
    l.new(picture, out.inputs[0])
    return rays.outputs[0], (beams.inputs["Sun Position"], sun_x.outputs[0], sun_y.outputs[0], reach.outputs[0]), grain_w.outputs[0]


def render_film():
    scene.render.engine = "BLENDER_EEVEE"
    ee = scene.eevee
    ee.taa_render_samples = max(2 * opt.samples, 48)  # die Unschärfe entsteht aus vielen leicht versetzten Blicken
    ee.use_shadows = ee.use_raytracing = ee.use_fast_gi = False
    ee.bokeh_max_size, ee.bokeh_threshold, ee.bokeh_neighbor_max = 180, 0.8, 10
    # Unschärfe aus versetzten Blicken: Mit der einfachen Schärfentiefe bekäme der helle Kopf des Fadens einen blassen Hof
    ee.use_bokeh_jittered, ee.bokeh_overblur = True, 25
    scene.render.use_motion_blur, scene.render.motion_blur_shutter, ee.motion_blur_steps = True, 0.5, 1
    scene.render.fps = FPS
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = WIDTH, HEIGHT, opt.scale
    scene.view_settings.view_transform = "Raw"  # die Umwandlung in Bildschirmfarben macht der Compositor selbst
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.compression = 15
    scene.render.dither_intensity = 1.0
    rays, sun, grain = compositor()

    frames = [int(x) for x in opt.frames.split(",")] if opt.frames else range(opt.range[0], opt.range[1] + 1)
    wanted = sorted({f + d for f in frames for d in (-1, 0, 1)})
    for f in wanted:
        stage(f)
    for f in frames:
        pos, tip = stage(f)
        u, v, _ = screen(tip, pos)
        sun[0].default_value, sun[1].default_value, sun[2].default_value = (float(u), float(v)), float(u), float(v)
        # Strahlen: ein Hauch um den Kopf des Fadens, kräftig beim Aufblühen, verklungen, bevor die Mitte frei wird
        rays.default_value = float(np.interp(f, [0, IGNITE - 2, IGNITE + 6, IGNITE + 34, 152, 164], [0, 0, 0.4, 0.22, 0.04, 0.0]))
        sun[3].default_value = float(np.interp(f, [IGNITE - 2, IGNITE + 30], [0.07, 0.30]))
        grain.default_value = 1.0 + (f % 997) * 0.618
        scene.frame_set(f)
        scene.render.filepath = f"{opt.out}/{fmt}_{f:04d}.png"
        bpy.ops.render.render(write_still=True)


if PROBE:
    for name, text in REPORT.items():
        print("PROBE", name + ":", text)
    print("PROBE Kamera am Ende:", CAM_END.round(3), "Format", fmt, WIDTH, HEIGHT)
else:
    render_film()

"""Baut und rendert den Kartenfilm "Heimweg": Flug im Abendlicht über Herbsthügel, an einem Feldweg entlang durch eine
Allee und ein Gartentor zu einem kleinen Haus, in dem nacheinander die Lichter angehen.

Aufruf und Bausteine siehe bausteine.py.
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
ONLY = os.environ.get("HEIMWEG_NUR", "")  # zum Ausprobieren: Teile der Szene weglassen, z. B. "ohne-wald"


# ---------------------------------------------------------------- Kurzschrift für Knoten
class Nodes:
    """Baut Knoten in Material-, Welt- und Geometriebäumen. Werte sind Zahlen, Tupel oder Ausgänge anderer Knoten."""

    def __init__(self, tree):
        self.n, self.l = tree.nodes, tree.links

    def put(self, socket, value):
        if value is None:
            return
        if isinstance(value, bpy.types.NodeSocket):
            self.l.new(value, socket)
        elif isinstance(value, tuple) and len(value) == 3 and socket.type == "RGBA":
            socket.default_value = (*value, 1)
        else:
            socket.default_value = value

    def new(self, kind, **props):
        node = self.n.new(kind)
        for name, value in props.items():
            setattr(node, name, value)
        return node

    def math(self, op, a, b=None, c=None):
        node = self.new("ShaderNodeMath", operation=op)
        for socket, value in zip(node.inputs, (a, b, c)):
            self.put(socket, value)
        return node.outputs[0]

    def vec(self, op, a, b=None, c=None, scale=None):
        node = self.new("ShaderNodeVectorMath", operation=op)
        for socket, value in zip(node.inputs, (a, b, c, scale)):
            self.put(socket, value)
        return node.outputs[1 if op in ("LENGTH", "DOT_PRODUCT", "DISTANCE") else 0]

    def xyz(self, x=0.0, y=0.0, z=0.0):
        node = self.new("ShaderNodeCombineXYZ")
        for socket, value in zip(node.inputs, (x, y, z)):
            self.put(socket, value)
        return node.outputs[0]

    def split(self, vector):
        node = self.new("ShaderNodeSeparateXYZ")
        self.put(node.inputs[0], vector)
        return node.outputs

    def mix(self, fac, a, b):
        node = self.new("ShaderNodeMix", data_type="RGBA")
        self.put(node.inputs[0], fac)
        self.put(node.inputs[6], a)
        self.put(node.inputs[7], b)
        return node.outputs[2]

    def ramp(self, fac, stops, ease=False):
        node = self.new("ShaderNodeValToRGB")
        elements = node.color_ramp.elements
        while len(elements) < len(stops):
            elements.new(0.5)
        for element, (pos, color) in zip(elements, stops):
            element.position, element.color = pos, (*color, 1)
        if ease:
            node.color_ramp.interpolation = "EASE"
        self.put(node.inputs[0], fac)
        return node.outputs[0]

    def noise(self, scale, detail=2.0, vector=None, rough=0.5, color=False):
        node = self.new("ShaderNodeTexNoise")
        node.inputs["Scale"].default_value, node.inputs["Detail"].default_value, node.inputs["Roughness"].default_value = scale, detail, rough
        self.put(node.inputs["Vector"], vector)
        return node.outputs["Color" if color else "Factor"]

    def attr(self, name, out="Fac"):
        return self.new("ShaderNodeAttribute", attribute_name=name).outputs[out]

    def remap(self, value, lo, hi, a=0.0, b=1.0, kind="SMOOTHSTEP"):
        node = self.new("ShaderNodeMapRange", interpolation_type=kind)
        for name, v in (("Value", value), ("From Min", lo), ("From Max", hi), ("To Min", a), ("To Max", b)):
            self.put(node.inputs[name], v)
        return node.outputs[0]

    def value(self, name, start=0.0):
        """Zahl, die sich über die Zeit ändern lässt: Knoten mit Namen, wie "Zeit" im Baumlicht."""
        node = self.new("ShaderNodeValue")
        node.name = name
        node.outputs[0].default_value = start
        return node.outputs[0]

    def bump(self, height, strength, distance=0.05):
        node = self.new("ShaderNodeBump")
        node.inputs["Strength"].default_value, node.inputs["Distance"].default_value = strength, distance
        self.put(node.inputs["Height"], height)
        return node.outputs[0]


def surface(name):
    mat, n, l, bsdf = material(name)
    return mat, Nodes(mat.node_tree), bsdf


# ---------------------------------------------------------------- Kamerapfad
# Schmale Handys zeigen vom Hochformat nur die mittleren zwei Drittel der Breite. Deshalb steht die Kamera dort
# weiter hinten und mittig vor dem Haus, damit beide Dachkanten, Fuchs und Hase im Bild bleiben.
END = Vector((0.0, -20.3, 1.8)) if tall else Vector((0.5, -13.5, 1.75))
AIM_END = Vector((0.0, 0.0, 5.1)) if tall else Vector((2.6, 0.0, 3.55))
LENS = 26 if tall else 27
# Zeit (0 bis 1), Position. Erst hoch über den Hügeln, dann am Feldweg hinab, durch die Allee und das Gartentor.
KEYS = [(0.0, (-16, -190, 46)), (0.2, (-17, -150, 38)), (0.42, (-11, -104, 23)), (0.58, (-4, -70, 9.5)), (0.7, (0.5, -48, 4.4)),
        (0.84, (0.6, -28, 2.6)), (1.0, tuple(END))]
FLIGHT = 262
PATH = np.array([spline(KEYS, t) for t in np.linspace(0, 1, 400)])
GATE_Y, GATE_X = -22.0, 0.6
SUN_FROM = Vector((-0.35, 1.0, 0.16)).normalized()  # dort steht die Sonne: voraus, etwas links, tief


def road_x(y):
    """Der Feldweg liegt unter der Flugbahn und endet am Gartentor."""
    return np.interp(y, PATH[:, 1], PATH[:, 0])


def way(x, y):
    """1 auf dem Feldweg, 0 daneben."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    return smooth(2.3, 1.5, np.abs(x - road_x(y))) * smooth(GATE_Y + 1.5, GATE_Y - 0.5, y) * smooth(-335, -320, y)


# ---------------------------------------------------------------- Gelände und Felder
MILL = (44.0, -34.0)


def ground(x, y):
    """Sanfte Hügel, zum Weg und zum Haus hin flach, hinten und an den Seiten Höhenzüge, rechts der Mühlenhügel."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    rolling = 5.5 * np.sin(x * 0.021 + 0.6) * np.sin(y * 0.017 + 1.2) + 3.2 * np.sin(x * 0.043 - y * 0.031 + 2.0) + 1.3 * np.sin(x * 0.09 + 1) * np.cos(y * 0.075)
    far = 13 * smooth(16, 110, y) + 52 * smooth(90, 560, y) ** 1.2 + 34 * smooth(110, 480, np.abs(x + 20)) ** 1.3
    wrinkles = far * 0.16 * (np.sin(x * 0.013 + y * 0.008 + 1) + 0.6 * np.sin(x * 0.031 - y * 0.022 + 2))
    knoll = 9.5 * np.exp(-((x - MILL[0]) ** 2 + (y - MILL[1]) ** 2) / (2 * 21 ** 2))
    near_road = 1 - (1 - smooth(4, 30, np.abs(x - road_x(y)))) * smooth(-12, -26, y)
    calm = np.minimum(near_road, smooth(17, 52, np.hypot(x, y + 7)))
    small = 0.05 * np.sin(x * 1.7 + 0.4 * y) * np.sin(y * 1.3 + 1) + 0.02 * np.sin(x * 4.1) * np.sin(y * 3.7)
    ruts = way(x, y) * (0.05 + 0.04 * np.cos((x - road_x(y)) * 2 * math.pi / 1.5))
    return rolling * calm + far + wrinkles + knoll + small - ruts


# Felder: Jede Stelle gehört zum nächsten Feldmittelpunkt. Art, Farbe und Richtung der Furchen kommen vom Feld.
STUBBLE, MEADOW, PLOWED, PASTURE, WOOD = range(5)
FIELD_COLORS = np.array([(0.5, 0.31, 0.085), (0.105, 0.17, 0.035), (0.105, 0.058, 0.032), (0.25, 0.25, 0.055), (0.085, 0.07, 0.028)])
FIELD_ROWS = np.array([1.15, 0.0, 0.8, 0.0, 0.0])  # Abstand der Reihen in Metern, 0 = keine
SITES = np.array([(gx + rng.uniform(-24, 24), gy + rng.uniform(-24, 24)) for gx in np.arange(-540, 541, 66) for gy in np.arange(-360, 620, 66)])


def _field_kinds():
    kinds = rng.choice(5, len(SITES), p=[0.3, 0.2, 0.14, 0.1, 0.26])
    sx, sy = SITES[:, 0], SITES[:, 1]
    open_land = (np.abs(sx - road_x(sy)) < 50) & (sy < 10) | (np.hypot(sx, sy) < 75) | (np.hypot(sx - MILL[0], sy - MILL[1]) < 45)
    kinds[open_land & (kinds == WOOD)] = rng.choice([STUBBLE, MEADOW, PASTURE], int((open_land & (kinds == WOOD)).sum()))
    kinds[(np.hypot(sx, sy) < 45) | (sy > 0) & (np.hypot(sx, sy) < 130) & (kinds != WOOD)] = MEADOW
    kinds[(sy > 140) & (rng.random(len(SITES)) < 0.45)] = WOOD
    return kinds


SITE_KIND = _field_kinds()
SITE_TINT = rng.uniform(0.78, 1.2, (len(SITES), 1)) * (1 + rng.normal(0, 0.06, (len(SITES), 3)))
SITE_TURN = rng.uniform(0, math.pi, len(SITES))


def fields(x, y):
    """Liefert zu jeder Stelle das Feld und den Abstand zur Feldgrenze."""
    x, y = np.asarray(x, float).ravel(), np.asarray(y, float).ravel()
    site, edge = np.empty(len(x), int), np.empty(len(x))
    for i in range(0, len(x), 20000):
        d = np.hypot(x[i:i + 20000, None] - SITES[None, :, 0], y[i:i + 20000, None] - SITES[None, :, 1])
        two = np.partition(d, 1, axis=1)[:, :2]
        site[i:i + 20000], edge[i:i + 20000] = d.argmin(1), (two[:, 1] - two[:, 0]) / 2
    return site, edge


def ground_material():
    """Felder mit Furchen, Wiese, der Feldweg mit Grasnarbe und im Garten Rasen mit Laub."""
    mat, k, bsdf = surface("Boden")
    coord = k.new("ShaderNodeTexCoord").outputs["Object"]
    fine, coarse = k.noise(1.3, 5, coord), k.noise(0.07, 3, coord)
    shade = k.math("MULTIPLY_ADD", fine, 0.55, k.math("MULTIPLY_ADD", coarse, 0.5, 0.48))
    field = k.mix(1.0, k.attr("feld", "Color"), (0, 0, 0))
    field = k.new("ShaderNodeHueSaturation")
    k.put(field.inputs["Color"], k.attr("feld", "Color"))
    k.put(field.inputs["Value"], shade)
    field = field.outputs[0]
    # Furchen, in der Ferne ausgeblendet, damit sie nicht flimmern
    depth = k.new("ShaderNodeCameraData").outputs["View Distance"]
    near = k.remap(depth, 80, 20)
    row = k.math("SINE", k.attr("reihe"))
    groove = k.math("MULTIPLY", k.math("MULTIPLY", k.attr("furche"), near), k.math("MULTIPLY_ADD", row, 0.5, 0.5))
    land = k.mix(k.math("MULTIPLY", groove, 0.42), field, (0.03, 0.02, 0.012))
    land = k.mix(k.math("MULTIPLY", k.attr("kante"), 0.85), land, (0.06, 0.085, 0.02))
    # Feldweg: helle Erde in den Spuren, Gras in der Mitte
    dirt = k.ramp(fine, [(0.3, (0.19, 0.125, 0.07)), (0.75, (0.38, 0.27, 0.16))])
    land = k.mix(k.attr("weg"), land, dirt)
    land = k.mix(k.math("MULTIPLY", k.attr("narbe"), k.remap(fine, 0.35, 0.6)), land, (0.12, 0.15, 0.035))
    # Rasen mit bunten Laubflecken
    lawn = k.ramp(fine, [(0.25, (0.045, 0.085, 0.018)), (0.8, (0.11, 0.17, 0.035))])
    spots = k.new("ShaderNodeTexVoronoi")
    spots.inputs["Scale"].default_value = 7.5
    k.put(spots.inputs["Vector"], coord)
    tone = k.split(spots.outputs["Color"])[0]
    leaf = k.ramp(tone, [(0.0, (0.5, 0.3, 0.03)), (0.35, (0.62, 0.2, 0.02)), (0.7, (0.42, 0.07, 0.015)), (1.0, (0.2, 0.08, 0.03))])
    heap = k.math("MULTIPLY_ADD", k.noise(0.45, 3, coord), 0.6, k.math("MULTIPLY_ADD", k.attr("laub"), 0.75, -0.42))
    on_lawn = k.math("MULTIPLY", k.remap(spots.outputs["Distance"], 0.36, 0.26), k.remap(heap, 0.3, 0.42))
    lawn = k.mix(on_lawn, lawn, leaf)
    land = k.mix(k.attr("rasen"), land, lawn)
    k.put(bsdf.inputs["Base Color"], land)
    bsdf.inputs["Roughness"].default_value = 0.92
    height = k.math("ADD", k.math("MULTIPLY", fine, 0.35), k.math("MULTIPLY", groove, 0.8))
    k.put(bsdf.inputs["Normal"], k.bump(height, 0.55, 0.08))
    return mat


gx = np.concatenate([np.linspace(-520, -82, 60), np.linspace(-80, 80, 321), np.linspace(82, 520, 60)])
gy = np.concatenate([np.linspace(-340, -223, 16), np.linspace(-220, -61, 160), np.linspace(-60, 30, 181), np.linspace(31.5, 130, 66), np.linspace(134, 620, 62)])
X, Y = np.meshgrid(gx, gy)
terrain = Mesh()
idx = np.arange(X.size).reshape(X.shape)
terrain.add(np.stack([X, Y, ground(X, Y)], -1), np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4))
terrain_mesh = terrain.build("Boden", [ground_material()], (0,))


def lawn(x, y):
    """1 im Garten vor dem Haus."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    return smooth(1.5, -0.5, np.maximum(np.abs(x - 0.5) - 15.5, np.maximum(GATE_Y - y, y - 16)))


def _paint_ground():
    site, edge = fields(X, Y)
    kind = SITE_KIND[site]
    xs, ys = X.ravel(), Y.ravel()
    garden, track = lawn(xs, ys), way(xs, ys)
    color = np.ones((len(xs), 4))
    color[:, :3] = FIELD_COLORS[kind] * SITE_TINT[site]
    rows = FIELD_ROWS[kind]
    stripe = (xs * np.cos(SITE_TURN[site]) + ys * np.sin(SITE_TURN[site])) * 2 * math.pi / np.where(rows > 0, rows, 1)
    hedge = smooth(3.2, 1.2, edge) * (1 - garden) * (1 - track)
    middle = track * smooth(0.55, 0.2, np.abs(xs - road_x(ys)))
    litter = np.maximum(smooth(13, 3, np.hypot(xs - 8.2, ys + 2.5)), smooth(7, 2, np.hypot(xs + 5.6, ys + 4.5)))
    for name, kind_, values in (("feld", "FLOAT_COLOR", color.ravel()), ("reihe", "FLOAT", stripe), ("furche", "FLOAT", (rows > 0) * 1.0),
                                ("kante", "FLOAT", hedge), ("weg", "FLOAT", track), ("narbe", "FLOAT", middle), ("rasen", "FLOAT", garden),
                                ("laub", "FLOAT", litter)):
        terrain_mesh.attributes.new(name, kind_, "POINT").data.foreach_set("color" if kind_ == "FLOAT_COLOR" else "value", values)


_paint_ground()
place(terrain_mesh)

# ---------------------------------------------------------------- Laubbäume
BORKE = snowy("Borke", (0.03, 0.017, 0.014), (0.2, 0.105, 0.07), 5, 6, 2.2, bump=0.9, stretch=(3.5, 3.5, 0.7))
PALETTE = [(0.0, (0.07, 0.12, 0.02)), (0.16, (0.24, 0.27, 0.03)), (0.33, (0.62, 0.42, 0.035)), (0.5, (0.72, 0.33, 0.028)), (0.66, (0.68, 0.19, 0.02)),
           (0.8, (0.52, 0.085, 0.018)), (0.92, (0.3, 0.035, 0.02)), (1.0, (0.17, 0.07, 0.03))]


def leaf_material():
    """Herbstlaub. Der Grundton kommt von der Objektfarbe (Rot), jedes Blatt weicht über das Attribut "Farbe" davon ab.

    Ein Teil des Lichts scheint durch die Blätter, damit sie im Gegenlicht glühen.
    """
    mat, k, bsdf = surface("Laub")
    paint = k.split(k.attr("Farbe", "Color"))
    base = k.split(k.new("ShaderNodeObjectInfo").outputs["Color"])[0]
    tone = k.math("ADD", base, k.math("MULTIPLY_ADD", paint[0], 0.5, -0.25))
    hue = k.new("ShaderNodeHueSaturation")
    k.put(hue.inputs["Color"], k.ramp(tone, PALETTE))
    k.put(hue.inputs["Value"], paint[1])
    k.put(bsdf.inputs["Base Color"], hue.outputs[0])
    bsdf.inputs["Roughness"].default_value = 0.6
    through = k.new("ShaderNodeBsdfTranslucent")
    k.put(through.inputs["Color"], hue.outputs[0])
    both = k.new("ShaderNodeMixShader")
    both.inputs[0].default_value = 0.42
    k.l.new(bsdf.outputs[0], both.inputs[1])
    k.l.new(through.outputs[0], both.inputs[2])
    k.l.new(both.outputs[0], k.n["Material Output"].inputs["Surface"])
    mat.thickness_mode = "SLAB"
    return mat


LEAF = leaf_material()


LEAF_SHAPES = {4: np.array([(-0.5, 0), (0, -0.3), (0.5, 0), (0, 0.3)]),
               6: np.array([(-0.5, 0), (-0.16, -0.27), (0.2, -0.23), (0.5, 0), (0.2, 0.23), (-0.16, 0.27)])}
NEAR = 6  # Ecken je Blatt nahe der Kamera


def leaf_quads(points, normals, size, r, corners=4):
    """Blätter als flache Vielecke: Mittelpunkt, Flächennormale, Länge."""
    count = len(points)
    across = np.cross(normals, r.normal(0, 1, (count, 3)))
    across /= np.linalg.norm(across, axis=1)[:, None]
    along = np.cross(normals, across)
    s = (np.asarray(size, float) * np.ones(count))[:, None, None]
    shape = LEAF_SHAPES[corners]
    verts = points[:, None] + along[:, None] * s * shape[None, :, :1] + across[:, None] * s * shape[None, :, 1:]
    return verts.reshape(-1, 3), np.arange(count * corners).reshape(-1, corners)


def foliage(out, centers, radii, per_blob, size, r, mat=1, corners=4):
    """Füllt Kugeln mit Blättern, die nach außen zeigen. Liefert je Ecke (Tonabweichung, Helligkeit)."""
    centers, radii = np.asarray(centers, float).reshape(-1, 3), np.broadcast_to(np.asarray(radii, float), (len(np.asarray(centers).reshape(-1, 3)), 3) if np.ndim(radii) == 2 else (len(np.asarray(centers).reshape(-1, 3)),))
    which = np.repeat(np.arange(len(centers)), per_blob)
    out_dir = r.normal(0, 1, (len(which), 3))
    out_dir /= np.linalg.norm(out_dir, axis=1)[:, None]
    reach = r.uniform(0.3, 1.0, len(which)) ** 0.6
    rad = radii[which] if radii.ndim == 2 else radii[which][:, None]
    points = centers[which] + out_dir * reach[:, None] * rad
    normals = out_dir + r.normal(0, 0.55, out_dir.shape) + UP * 0.3
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    verts, faces = leaf_quads(points, normals, size * r.uniform(0.7, 1.25, len(which)), r, corners)
    out.add(verts, faces, mat)
    lo, hi = centers[:, 2].min(), centers[:, 2].max() + 1e-6
    tone = 0.5 + r.normal(0, 0.16, len(centers))[which] + 0.3 * ((points[:, 2] - lo) / (hi - lo + 1) - 0.5) + r.normal(0, 0.1, len(which))
    value = r.uniform(0.72, 1.18, len(which)) * (0.72 + 0.4 * reach)
    return np.repeat(np.stack([np.clip(tone, 0, 1), value], -1), corners, 0)


def finish_tree(out, name, paint, mats=None):
    """Baut das Netz und hängt die Blattfarben an. paint gilt für die zuletzt hinzugefügten Ecken."""
    me = out.build(name, mats or [BORKE, LEAF], (0,))
    cols = np.ones((out.count, 4))
    cols[:, :2] = 0.5
    cols[:out.count - len(paint), 2] = 0
    cols[out.count - len(paint):, :2] = paint
    me.color_attributes.new("Farbe", "FLOAT_COLOR", "POINT").data.foreach_set("color", cols.ravel())
    return me


def round_tree(seed, height=14.0, leaves=900, size=0.7):
    """Baum für die Ferne: Stamm und eine Krone aus Blattkugeln."""
    r = np.random.default_rng(seed)
    out = Mesh()
    tube(out, [(0, 0, -0.5), (0, 0, height * 0.45), (0, 0, height * 0.8)], [height * 0.03, height * 0.02, height * 0.006], 6)
    blobs = 7
    turn, lift = r.uniform(0, 2 * math.pi, blobs), r.uniform(0.42, 0.86, blobs)
    wide = height * 0.2 * np.sqrt(1 - ((lift - 0.6) / 0.42) ** 2).clip(0.3)
    centers = np.stack([np.cos(turn) * wide, np.sin(turn) * wide, lift * height], -1)
    centers = np.vstack([centers, [(0, 0, height * 0.62)]])
    radii = np.append(r.uniform(0.15, 0.22, blobs), 0.25) * height
    paint = foliage(out, centers, radii, leaves // (blobs + 1), size, r)
    return finish_tree(out, f"Laubbaum fern {seed}", paint)


def broadleaf(name, height, seed, leaves, size, trunk=0.036, fork=0.34, spread=0.55, depth=3, limbs=4, blob=0.1, lift=0.05, corners=4):
    """Laubbaum mit Stamm, Ästen und Blättern an den Zweigenden. Liefert das Netz und die Zweigenden."""
    r = np.random.default_rng(seed)
    out, tips = Mesh(), []

    def grow(p, d, length, radius, level):
        pts = [np.array(p, float)]
        for _ in range(4):
            d = d + r.normal(0, 0.15, 3) + UP * lift
            d = d / np.linalg.norm(d)
            pts.append(pts[-1] + d * length / 4)
        first = level == depth
        tube(out, pts, np.linspace(radius, radius * 0.58, 5), 10 if first else 6 if level else 4, 0, ridges=0.14 if first else 0, seed=seed, steps=3 if level else 1)
        if level == 0:
            tips.extend((pts[-1], pts[2]))
            return
        for k in range(3 if level > 1 else 2):
            start = pts[-1] if k == 0 else pts[int(r.integers(2, 5))]
            nd = d * 0.7 + r.normal(0, 0.5, 3) + UP * 0.1
            grow(start, nd / np.linalg.norm(nd), length * r.uniform(0.62, 0.8), radius * (0.62 if k == 0 else 0.48), level - 1)

    top = np.array([r.normal(0, 0.015) * height, r.normal(0, 0.015) * height, height * fork])
    thick = height * trunk
    tube(out, [(0, 0, -0.4), (top[0] * 0.4, top[1] * 0.4, top[2] * 0.5), top], [thick * 1.15, thick * 0.92, thick * 0.82], 16, 0, ridges=0.18, flare=0.9, seed=seed, steps=7)
    for k in range(limbs):
        a = 2 * math.pi * (k + r.uniform(-0.25, 0.25)) / limbs + seed
        d = np.array([math.cos(a) * spread, math.sin(a) * spread, 1.0])
        grow(top, d / np.linalg.norm(d), height * (1 - fork) * r.uniform(0.5, 0.62), thick * 0.6, depth)
    grow(top, UP + r.normal(0, 0.1, 3), height * (1 - fork) * 0.58, thick * 0.62, depth)
    tips = np.array(tips)
    paint = foliage(out, tips, blob * height * r.uniform(0.8, 1.2, len(tips)), max(1, leaves // len(tips)), size, r, corners=corners)
    return finish_tree(out, name, paint), tips


def tree(me, x, y, tone, scale=1.0, turn=None, sink=0.2, squash=1.0):
    ob = place(me, (x, y, float(ground(x, y)) - sink), (rng.normal(0, 0.02), rng.normal(0, 0.02), rng.uniform(0, 6.28) if turn is None else turn),
               (scale, scale, scale * squash))
    ob.color = (float(np.clip(tone, 0, 1)), 0, 0, 1)
    return ob


def blocks_camera(x, y, reach, top):
    """Ragt ein Baum mit dieser Kronenbreite und Höhe in die Flugbahn?"""
    near = np.hypot(PATH[:, 0] - x, PATH[:, 1] - y) < reach + 1.6
    return bool(np.any(near & (PATH[:, 2] < top + 1.6)))


far_trees = [round_tree(i) for i in range(5)]
mid_trees = [round_tree(10 + i, leaves=5200, size=0.34) for i in range(3)]
if "ohne-wald" not in ONLY:
    cx, cy = rng.uniform(-500, 500, 90000), rng.uniform(-330, 600, 90000)
    site, edge = fields(cx, cy)
    kind = SITE_KIND[site]
    slope = (cy > 26 + 0.12 * np.abs(cx)) & (cy < 130) & (np.abs(cx) < 130)
    wooded = (kind == WOOD) & (edge > 1.0) | slope
    hedge = (kind != WOOD) & (edge < 2.2) & ~slope & (rng.random(len(cx)) < 0.5)
    spots, cells = [], {}
    for x, y, is_wood, is_hedge, s in zip(cx, cy, wooded, hedge, site):
        if not (is_wood or is_hedge) or lawn(x, y) > 0 or abs(x - road_x(y)) < 9 and y < GATE_Y + 6 or math.hypot(x - MILL[0], y - MILL[1]) < 17:
            continue
        size = rng.uniform(0.75, 1.35) if is_wood else rng.choice([0.22, 0.3, 0.38, 0.9], p=[0.3, 0.3, 0.25, 0.15])
        if blocks_camera(x, y, 4.2 * size, 15 * size + float(ground(x, y))):
            continue
        gap = (5.2 if math.hypot(x, y) < 160 else 7.5) if is_wood else 2.6
        c = (int(x // 8), int(y // 8))
        if any(math.hypot(x - a, y - b) < gap for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b in cells.get((c[0] + i, c[1] + j), [])):
            continue
        cells.setdefault(c, []).append((x, y))
        spots.append((x, y, size, s, is_wood))
    for x, y, size, s, is_wood in spots:
        # Jedes Waldstück hat seinen eigenen Grundton, Hecken sind grüner
        tone = (0.2 + 0.62 * ((s * 0.618) % 1) + rng.normal(0, 0.09)) if is_wood else rng.uniform(0.08, 0.5)
        close = math.hypot(x, y + 20) < 95 or abs(x - road_x(y)) < 30 and -110 < y < 0
        tree(random.choice(mid_trees if close else far_trees), x, y, tone, size, squash=rng.uniform(0.9, 1.2) if is_wood else 0.8)
    print("Bäume:", len(spots))


# ---------------------------------------------------------------- Bauteile für Haus und Garten
CUBE = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]


class Wall:
    """Koordinaten einer Wand: u quer, v nach oben, n nach außen."""

    def __init__(self, org, right, face=0.0):
        self.org, self.right, self.face = np.asarray(org, float), np.asarray(right, float), face
        self.normal = np.cross(self.right, UP)

    def at(self, u, v, n=0.0):
        return self.org + self.right * u + UP * v + self.normal * (n + self.face)

    def slab(self, out, u, v, n, mat):
        out.add([self.at(a, b, c) for a in u for b in v for c in n], CUBE, mat)

    def beam(self, out, a, b, width, n, mat):
        """Balken zwischen zwei Punkten (u, v) der Wand."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        side = np.array([-(b - a)[1], (b - a)[0]]) / np.linalg.norm(b - a) * width / 2
        out.add([self.at(*(p + s * side), c) for p in (a, b) for s in (-1, 1) for c in n], CUBE, mat)


def box(out, x, y, z, mat):
    Wall((0, 0, 0), (1, 0, 0)).slab(out, x, z, (-y[1], -y[0]), mat)


def balls(out, centers, radius, mat=0, seg=6):
    one = Mesh()
    ball(one, (0, 0, 0), radius, 0, seg)
    v, f, c = one.v[0], np.array(one.f), np.asarray(centers, float).reshape(-1, 3)
    if len(c):
        out.add((v[None] + c[:, None]).reshape(-1, 3), (f[None] + (np.arange(len(c)) * len(v))[:, None, None]).reshape(-1, 4), mat)


def shell(out, top, bottom, mat):
    """Geschlossene Schale zwischen zwei Gittern gleicher Form (Zeilen, Spalten, 3)."""
    rows, cols = top.shape[:2]
    idx = np.arange(rows * cols).reshape(rows, cols)
    quads = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    ring = np.concatenate([idx[0, :-1], idx[:-1, -1], idx[-1, :0:-1], idx[:0:-1, 0]])
    a, b, c = top[0, 0], top[1, 0], top[1, 1]
    if np.dot(np.cross(b - a, c - b), top[0, 0] - bottom[0, 0] + 1e-9 * UP) < 0:
        quads = quads[:, ::-1]
    else:
        ring = ring[::-1]
    nxt, low = np.roll(ring, -1), rows * cols
    sides = np.stack([ring, ring + low, nxt + low, nxt], -1)
    out.add(np.concatenate([top.reshape(-1, 3), bottom.reshape(-1, 3)]), np.concatenate([quads, quads[:, ::-1] + low, sides]), mat)


def rows_bump(mat, per_meter, strength=0.6, distance=0.03):
    """Waagerechte Fugen als Relief: Bretter, Ziegelreihen."""
    k = Nodes(mat.node_tree)
    bsdf = k.n["Principled BSDF"]
    z = k.split(k.new("ShaderNodeTexCoord").outputs["Object"])[2]
    groove = k.remap(k.math("FRACT", k.math("MULTIPLY", z, per_meter)), 0.0, 0.16)
    node = k.new("ShaderNodeBump")
    node.inputs["Strength"].default_value, node.inputs["Distance"].default_value = strength, distance
    k.put(node.inputs["Height"], groove)
    if bsdf.inputs["Normal"].links:
        k.l.new(bsdf.inputs["Normal"].links[0].from_socket, node.inputs["Normal"])
    k.l.new(node.outputs[0], bsdf.inputs["Normal"])
    return mat


def dry(name, dark, light, tex_scale, bump=0.0, stretch=None, rough=0.85):
    """Farbe mit Rauschen wie in den Winterszenen, nur ohne Schnee."""
    return snowy(name, dark, light, 5, 6, tex_scale, bump=bump, stretch=stretch, rough=rough)


def lit_material(name, off, low, high, strength, flicker=0.05, rough=0.2):
    """Leuchtet auf, sobald der Knoten "Zeit" den Wert des Attributs "an" erreicht. Danach flackert es leicht."""
    mat, k, bsdf = surface(name)
    time, phase, on_at = k.value("Zeit"), k.value("Phase"), k.attr("an")
    on = k.remap(k.math("SUBTRACT", time, on_at), 0.0, 0.1)
    tex = k.noise(0.9, 2, k.new("ShaderNodeTexCoord").outputs["Object"])
    warm = k.ramp(tex, [(0.3, low), (0.72, high)])
    k.put(bsdf.inputs["Base Color"], k.mix(on, off, tuple(c * 0.3 for c in low)))
    k.put(bsdf.inputs["Emission Color"], warm)
    wave = k.math("MULTIPLY_ADD", k.math("SINE", k.math("MULTIPLY_ADD", on_at, 977.0, phase)), flicker, 1.0)
    k.put(bsdf.inputs["Emission Strength"], k.math("MULTIPLY", k.math("MULTIPLY", on, strength), wave))
    bsdf.inputs["Roughness"].default_value = rough
    return mat


PLASTER = dry("Putz", (0.5, 0.4, 0.27), (0.68, 0.57, 0.4), 1.4, bump=0.12)
TIMBER = rows_bump(dry("Fachwerk", (0.035, 0.018, 0.01), (0.12, 0.06, 0.03), 2.2, bump=0.5, stretch=(0.5, 0.5, 6)), 4.0, 0.3)
FIELDSTONE = dry("Feldstein", (0.09, 0.08, 0.075), (0.3, 0.27, 0.23), 4.5, bump=1.0)
TILES = rows_bump(dry("Dachziegel", (0.2, 0.05, 0.025), (0.46, 0.15, 0.06), 3.0, bump=0.3), 4.2, 0.9, 0.05)
TRIM = dry("Fensterholz", (0.55, 0.5, 0.4), (0.72, 0.67, 0.55), 2, bump=0.1)
SHUTTER = rows_bump(plain("Fensterladen", (0.045, 0.17, 0.15), 0.6), 9.0, 0.4)
DOOR = plain("Haustür", (0.03, 0.15, 0.17), 0.5)
BRICK = rows_bump(dry("Backstein", (0.3, 0.1, 0.06), (0.55, 0.22, 0.12), 6, bump=0.4), 12.0, 0.7)
PLANK = rows_bump(dry("Bretter", (0.09, 0.05, 0.025), (0.26, 0.15, 0.075), 2.2, bump=0.5, stretch=(6, 0.5, 0.5)), 6.0, 0.4)
CUT = dry("Schnittholz", (0.4, 0.26, 0.12), (0.62, 0.44, 0.22), 9, bump=0.3)
BRASS = plain("Messing", (0.8, 0.5, 0.15), 0.3, 0.9)
PANE = lit_material("Fenster", (0.02, 0.035, 0.07), (1.0, 0.44, 0.08), (1.0, 0.7, 0.26), 1.5, rough=0.12)
CURTAIN = lit_material("Vorhang", (0.16, 0.13, 0.1), (0.8, 0.28, 0.05), (0.85, 0.36, 0.08), 0.6, rough=0.9)
PUMPKIN = dry("Kürbis", (0.62, 0.17, 0.02), (0.85, 0.33, 0.04), 2.5, bump=0.15, rough=0.5)
PUMPKIN_PALE = dry("Kürbis hell", (0.6, 0.42, 0.2), (0.8, 0.62, 0.34), 2.5, bump=0.15, rough=0.5)
STALK = plain("Stiel", (0.16, 0.14, 0.05), 0.8)
APPLE = plain("Apfel", (0.5, 0.03, 0.025), 0.3)
ASTERS = [plain("Aster lila", (0.24, 0.07, 0.36), 0.8), plain("Aster rosa", (0.55, 0.13, 0.27), 0.8), plain("Aster gelb", (0.8, 0.5, 0.05), 0.8)]
BUSH = dry("Blattgrün", (0.03, 0.07, 0.015), (0.09, 0.15, 0.03), 9)
ROPE = plain("Seil", (0.35, 0.26, 0.15), 0.9)
LIT = [PANE, CURTAIN, LIGHT, STAR_LIGHT]  # alle Materialien mit "Zeit" und "Phase"
H = dict(wall=0, timber=1, stone=2, roof=3, trim=4, shutter=5, door=6, brick=7, plank=8, cut=9, brass=10, green=11, iron=12, a0=13, a1=14, a2=15)
HOUSE_MATS = [PLASTER, TIMBER, FIELDSTONE, TILES, TRIM, SHUTTER, DOOR, BRICK, PLANK, CUT, BRASS, BUSH, IRON, *ASTERS]

glow, glow_on = Mesh(), []  # Scheiben und Vorhänge, dazu je Ecke der Einschaltzeitpunkt
house_lamps = []  # (Lampe, volle Stärke, Einschaltzeitpunkt, Phase)


def shine(on, build):
    before = glow.count
    build(glow)
    glow_on.extend([on] * (glow.count - before))


def window(out, wall, u, v, ww, wh, on, shutters=True, flowers=False, lamp_power=30):
    """Sprossenfenster mit Rahmen, Sims, Läden und Vorhängen. on ist der Zeitpunkt, zu dem das Licht angeht."""
    l, r, b, t = u - ww / 2, u + ww / 2, v - wh / 2, v + wh / 2
    shine(on, lambda g: wall.slab(g, (l, r), (b, t), (0.0, 0.02), 0))
    fold = ww * 0.36
    shine(on, lambda g: g.add([wall.at(l, t, 0.035), wall.at(l, b + 0.1, 0.035), wall.at(l + fold, t, 0.035)], [[0, 1, 2]], 1))
    shine(on, lambda g: g.add([wall.at(r, t, 0.035), wall.at(r - fold, t, 0.035), wall.at(r, b + 0.1, 0.035)], [[0, 1, 2]], 1))
    for u0, u1, v0, v1 in ((l - 0.09, l, b - 0.09, t + 0.09), (r, r + 0.09, b - 0.09, t + 0.09), (l, r, t, t + 0.09), (l, r, b - 0.09, b)):
        wall.slab(out, (u0, u1), (v0, v1), (0.0, 0.085), H["trim"])
    wall.slab(out, (u - 0.022, u + 0.022), (b, t), (0.02, 0.06), H["trim"])
    for frac in (0.36, 0.68):
        wall.slab(out, (l, r), (b + wh * frac - 0.018, b + wh * frac + 0.018), (0.02, 0.06), H["trim"])
    wall.slab(out, (l - 0.15, r + 0.15), (b - 0.15, b - 0.09), (0.0, 0.2), H["trim"])
    if shutters:
        for side in (-1, 1):
            mid = u + side * (ww / 2 + 0.11 + ww * 0.25)
            wall.slab(out, (mid - ww * 0.25, mid + ww * 0.25), (b - 0.04, t + 0.04), (0.0, 0.045), H["shutter"])
            for vv in (b + 0.16, t - 0.16):
                wall.slab(out, (mid - ww * 0.25, mid + ww * 0.25), (vv - 0.035, vv + 0.035), (0.045, 0.065), H["shutter"])
    if flowers:
        wall.slab(out, (l - 0.08, r + 0.08), (b - 0.4, b - 0.15), (0.0, 0.26), H["plank"])
        r_ = np.random.default_rng(int(abs(u) * 100 + v * 10))
        spots = np.array([wall.at(l + ww * k / 8, b - 0.1 + 0.05 * math.sin(k * 2.1), 0.14 + 0.04 * math.cos(k * 1.7)) for k in range(9)])
        balls(out, spots, 0.11, H["green"], 8)
        for i in range(3):
            pick = np.array([wall.at(r_.uniform(l - 0.05, r + 0.05), b - 0.06 + r_.uniform(0, 0.13), r_.uniform(0.1, 0.3)) for _ in range(9)])
            balls(out, pick, 0.05, H[f"a{i}"], 6)
    if lamp_power:
        light = lamp(tuple(wall.at(u, v - 0.1, 0.75)), 0, (1.0, 0.55, 0.22), 0.3, reach=11)
        house_lamps.append((light, lamp_power, on, u * 3 + v))


def pumpkin(out, center, radius, mat, stalk, r):
    th, ph = np.meshgrid(np.linspace(0, 2 * math.pi, 25), np.linspace(0, math.pi, 12))
    rad = radius * (1 + 0.1 * np.abs(np.cos(th * 4))) * (0.9 + 0.1 * np.sin(ph))
    squash, tilt = r.uniform(0.62, 0.85), r.uniform(-0.15, 0.15)
    g = np.stack([rad * np.sin(ph) * np.cos(th), rad * np.sin(ph) * np.sin(th), radius * squash * np.cos(ph) + tilt * rad * np.sin(ph) * np.cos(th)], -1)
    idx = np.arange(g.shape[0] * g.shape[1]).reshape(g.shape[:2])
    c = np.asarray(center, float) + UP * radius * squash
    out.add(g.reshape(-1, 3) + c, np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4), mat)
    top = c + UP * radius * squash * 0.92
    tube(out, [top, top + np.array([0.02, 0.01, 0.5 * radius]), top + np.array([0.12 * radius * 2, 0.03, 0.75 * radius])], [0.09 * radius, 0.07 * radius, 0.06 * radius], 6, stalk, steps=3)


# ---------------------------------------------------------------- Das Haus
HY = 1.0  # Vorderwand
WIDE, DEEP, EAVE, PITCH = 7.0, 7.5, 2.9, math.radians(46)
RIDGE = EAVE + WIDE / 2 * math.tan(PITCH)
house = Mesh()
front = Wall((0, HY, 0), (1, 0, 0))
sides = [(front, WIDE), (Wall((WIDE / 2, HY + DEEP / 2, 0), (0, 1, 0)), DEEP), (Wall((0, HY + DEEP, 0), (-1, 0, 0)), WIDE), (Wall((-WIDE / 2, HY + DEEP / 2, 0), (0, -1, 0)), DEEP)]
for wall, width in sides:
    wall.slab(house, (-width / 2, width / 2), (-1, EAVE), (-0.3, 0.0), H["wall"])
    wall.slab(house, (-width / 2 - 0.05, width / 2 + 0.05), (-1, 0.55), (-0.3, 0.06), H["stone"])
    wall.slab(house, (-width / 2 - 0.05, width / 2 + 0.05), (EAVE - 0.11, EAVE + 0.09), (-0.3, 0.05), H["timber"])
    for u in (-width / 2 + 0.1, width / 2 - 0.1):
        wall.slab(house, (u - 0.1, u + 0.1), (0.55, EAVE), (-0.3, 0.05), H["timber"])
slope = math.tan(PITCH)
for wall in (front, sides[2][0]):
    half = WIDE / 2
    house.add([wall.at(-half, EAVE), wall.at(half, EAVE), wall.at(0, RIDGE)], [[0, 1, 2]], H["wall"])
    roofline = lambda u: RIDGE - abs(u) * slope - 0.12
    wall.beam(house, (-1.72, 4.85), (1.72, 4.85), 0.17, (0, 0.045), H["timber"])
    for u in (-1.9, -0.5, 0.5, 1.9):
        wall.beam(house, (u, EAVE), (u, min(roofline(u), 4.85 if abs(u) < 1 else 9)), 0.16, (0, 0.045), H["timber"])
    for u in (-0.62, 0.62):
        wall.beam(house, (u, 4.9), (u, roofline(u)), 0.14, (0, 0.045), H["timber"])
    for side in (-1, 1):
        wall.beam(house, (side * 2.0, EAVE + 0.05), (side * 2.95, roofline(2.95) - 0.05), 0.15, (0, 0.045), H["timber"])
        wall.beam(house, (side * 0.66, 5.6), (side * 0.05, roofline(0.12)), 0.13, (0, 0.045), H["timber"])
# Dach mit Überstand, Ortgangbrettern und First
EAVE_OUT, VERGE = 0.6, 0.55
for side in (-1, 1):
    S, T = np.meshgrid([0.0, 1.0], [0.0, 1.0], indexing="ij")
    deck = np.stack([side * (WIDE / 2 + EAVE_OUT) * S, HY - VERGE + (DEEP + 2 * VERGE) * T, RIDGE + 0.14 - (WIDE / 2 + EAVE_OUT) * slope * S], -1)
    shell(house, deck, deck - UP * 0.16, H["roof"])
for wall in (Wall((0, HY - VERGE, 0), (1, 0, 0)), Wall((0, HY + DEEP + VERGE, 0), (-1, 0, 0))):
    for side in (-1, 1):
        wall.beam(house, (0, RIDGE + 0.03), (side * (WIDE / 2 + EAVE_OUT), RIDGE + 0.03 - (WIDE / 2 + EAVE_OUT) * slope), 0.22, (-0.02, 0.05), H["trim"])
tube(house, [(0, HY - VERGE - 0.03, RIDGE + 0.17), (0, HY + DEEP + VERGE + 0.03, RIDGE + 0.17)], [0.1, 0.1], 8, H["roof"])
# Schornstein
CHIMNEY = np.array([-1.75, HY + 3.6, 0.0])
box(house, (CHIMNEY[0] - 0.36, CHIMNEY[0] + 0.36), (CHIMNEY[1] - 0.36, CHIMNEY[1] + 0.36), (3.6, 7.85), H["brick"])
box(house, (CHIMNEY[0] - 0.45, CHIMNEY[0] + 0.45), (CHIMNEY[1] - 0.45, CHIMNEY[1] + 0.45), (7.85, 7.98), H["stone"])
tube(house, [CHIMNEY + UP * 7.98, CHIMNEY + UP * 8.3], [0.17, 0.14], 10, H["brick"])
SMOKE_FROM = CHIMNEY + UP * 8.3
# Fenster: unten zwei mit Läden und Astern, oben zwei, im Giebel ein rundes
window(house, front, -2.15, 1.6, 1.0, 1.25, 0.12, flowers=True, lamp_power=42)
window(house, front, 2.15, 1.6, 1.0, 1.25, 0.26, flowers=True, lamp_power=42)
window(house, front, -1.2, 3.95, 0.8, 1.0, 0.42, shutters=False, lamp_power=16)
window(house, front, 1.2, 3.95, 0.8, 1.0, 0.54, shutters=False, lamp_power=16)
shine(0.68, lambda g: ball(g, front.at(0, 5.42, 0.0), (0.3, 0.02, 0.3), 0, 16))
ring = [front.at(0.33 * math.cos(a), 5.42 + 0.33 * math.sin(a), 0.03) for a in np.linspace(0, 2 * math.pi, 21)]
tube(house, ring, [0.05] * 21, 6, H["trim"])
front.slab(house, (-0.02, 0.02), (5.12, 5.72), (0.02, 0.05), H["trim"])
front.slab(house, (-0.3, 0.3), (5.4, 5.44), (0.02, 0.05), H["trim"])
right = sides[1][0]
window(house, right, -1.6, 1.6, 1.0, 1.25, 0.2, lamp_power=0)
# Haustür mit Rundbogen, Fensterchen und Kranz
front.slab(house, (-0.5, 0.5), (0.18, 2.0), (-0.02, 0.04), H["door"])
ball(house, front.at(0, 2.0, 0.01), (0.5, 0.03, 0.5), H["door"], 20)
for u in (-0.25, 0.0, 0.25):
    front.slab(house, (u - 0.008, u + 0.008), (0.18, 2.3), (0.04, 0.046), H["timber"])
arch = [front.at(-0.56, 0.18, 0.02)] + [front.at(0.56 * math.cos(a), 2.0 + 0.56 * math.sin(a), 0.02) for a in np.linspace(math.pi, 0, 13)] + [front.at(0.56, 0.18, 0.02)]
tube(house, arch, [0.07] * len(arch), 6, H["trim"])
shine(0.03, lambda g: front.slab(g, (-0.17, 0.17), (1.48, 1.86), (0.04, 0.05), 0))
ball(house, front.at(0.38, 1.1, 0.07), 0.035, H["brass"], 8)
wreath = Mesh()
wr = np.random.default_rng(3)
wreath_pts = np.array([front.at(0.2 * math.cos(a) + wr.normal(0, 0.012), 1.13 + 0.2 * math.sin(a) + wr.normal(0, 0.012), 0.08) for a in np.linspace(0, 2 * math.pi, 90)])
wreath_paint = np.repeat(np.stack([wr.uniform(0.1, 1.0, 90), wr.uniform(0.8, 1.2, 90)], -1), NEAR, 0)
wreath.add(*leaf_quads(wreath_pts, np.tile(front.normal, (90, 1)) + wr.normal(0, 0.5, (90, 3)), 0.11, wr, NEAR))
place(finish_tree(wreath, "Türkranz", wreath_paint, [LEAF])).color = (0.6, 0, 0, 1)
# Stufen und Vordach auf zwei Pfosten
front.slab(house, (-1.25, 1.25), (-0.5, 0.18), (0.0, 1.15), H["stone"])
front.slab(house, (-1.45, 1.45), (-0.5, 0.06), (1.15, 1.55), H["stone"])
porch = Wall((0, HY - 1.1, 0), (1, 0, 0))
for side in (-1, 1):
    front.slab(house, (side * 1.1 - 0.06, side * 1.1 + 0.06), (0.18, 2.42), (0.98, 1.1), H["timber"])
    front.beam(house, (side * 1.1, 1.95), (side * 0.72, 2.4), 0.07, (1.0, 1.08), H["timber"])
    S, T = np.meshgrid([0.0, 1.0], [0.0, 1.0], indexing="ij")
    canopy = np.stack([side * 1.42 * S, HY - 1.3 + 1.3 * T, 3.12 - 0.74 * S], -1)
    shell(house, canopy, canopy - UP * 0.09, H["roof"])
    porch.beam(house, (0, 3.07), (side * 1.42, 2.33), 0.15, (0.17, 0.22), H["trim"])
front.slab(house, (-1.16, 1.16), (2.4, 2.5), (0.96, 1.12), H["timber"])
light = lamp(tuple(front.at(0, 1.7, 0.9)), 0, (1.0, 0.55, 0.22), 0.25, reach=10)
house_lamps.append((light, 26, 0.03, 0.7))
# Wilder Wein an der linken Hausecke
vine, vr = Mesh(), np.random.default_rng(11)
vu, vv = vr.uniform(-3.5, -0.9, 5200), vr.uniform(0.3, 5.2, 5200)
dense = np.exp(-((vu + 3.5) / 1.35) ** 2) * (0.35 + 0.65 * smooth(5.3, 2.0, vv)) + 0.5 * np.exp(-((vv - 2.75) / 0.42) ** 2) * smooth(-0.9, -2.6, vu)
keep = (vr.random(5200) < dense * 1.25) & ~((np.abs(vu + 2.15) < 0.52) & (np.abs(vv - 1.6) < 0.64)) & (vv < RIDGE - np.abs(vu) * slope - 0.25)
vine_pts = np.array([front.at(a, b, c) for a, b, c in zip(vu[keep], vv[keep], vr.uniform(0.04, 0.13, keep.sum()))])
vine.add(*leaf_quads(vine_pts, np.tile(front.normal, (len(vine_pts), 1)) + vr.normal(0, 0.45, (len(vine_pts), 3)) + UP * 0.3, vr.uniform(0.13, 0.2, len(vine_pts)), vr, NEAR))
side_wall = sides[3][0]
su, sv = vr.uniform(0.0, DEEP / 2, 2600), vr.uniform(0.3, 2.85, 2600)  # u = DEEP / 2 ist die vordere Hausecke
keep = vr.random(2600) < np.exp(-((DEEP / 2 - su) / 1.8) ** 2)
side_pts = np.array([side_wall.at(a, b, c) for a, b, c in zip(su[keep], sv[keep], vr.uniform(0.04, 0.13, keep.sum()))])
vine.add(*leaf_quads(side_pts, np.tile(side_wall.normal, (len(side_pts), 1)) + vr.normal(0, 0.45, (len(side_pts), 3)) + UP * 0.3, vr.uniform(0.13, 0.2, len(side_pts)), vr, NEAR))
vine_paint = np.repeat(np.stack([np.clip(0.5 + vr.normal(0, 0.22, vine.count // NEAR), 0, 1), vr.uniform(0.75, 1.2, vine.count // NEAR)], -1), NEAR, 0)
place(finish_tree(vine, "Wilder Wein", vine_paint, [LEAF])).color = (0.8, 0, 0, 1)
# Holzschuppen rechts am Haus, voll mit Scheiten
shed = Wall((WIDE / 2, HY + 0.9, 0), (1, 0, 0))
S, T = np.meshgrid([0.0, 1.0], [0.0, 1.0], indexing="ij")
lean = np.stack([WIDE / 2 - 0.05 + 3.1 * S, HY + 0.45 + 4.9 * T, 2.62 - 0.72 * S], -1)
shell(house, lean, lean - UP * 0.1, H["roof"])
for y in (HY + 0.9, HY + 4.9):
    box(house, (WIDE / 2 + 2.6, WIDE / 2 + 2.74), (y - 0.07, y + 0.07), (-0.4, 2.0), H["timber"])
box(house, (WIDE / 2, WIDE / 2 + 2.74), (HY + 4.85, HY + 4.95), (0.0, 2.3), H["plank"])
lr = np.random.default_rng(5)
for row in range(9):
    rad = 0.105
    for col in range(11):
        x = WIDE / 2 + 0.2 + col * 0.215 + (0.107 if row % 2 else 0) + lr.normal(0, 0.012)
        z = 0.14 + row * 0.187 + lr.normal(0, 0.008)
        if x > WIDE / 2 + 2.5 or z > 2.5 - 0.24 * (x - WIDE / 2) - 0.25:
            continue
        y0 = HY + 0.95 + lr.uniform(0, 0.09)
        r_ = rad * lr.uniform(0.82, 1.1)
        tube(house, [(x, y0, z), (x, y0 + 0.55, z)], [r_, r_], 8, H["plank"])
        ball(house, (x, y0, z), (r_, 0.012, r_), H["cut"], 8)
# Regentonne an der linken Ecke
tube(house, [(-4.05, HY - 0.35, -0.1), (-4.05, HY - 0.35, 0.5), (-4.05, HY - 0.35, 0.98)], [0.36, 0.42, 0.37], 14, H["plank"], steps=4)
for z in (0.2, 0.78):
    tube(house, [(-4.05, HY - 0.35, z), (-4.05, HY - 0.35, z + 0.05)], [0.41, 0.41], 14, H["iron"])
place(house.build("Haus", HOUSE_MATS, (H["green"], H["a0"], H["a1"], H["a2"], H["brass"])))

# ---------------------------------------------------------------- Garten: Bäume, Schaukel, Bank, Laternen, Kürbisse
BIG, APPLE_AT, BENCH_Y = (8.4, -2.2), (-6.4, -0.6), -6.5
big_mesh, big_tips = broadleaf("Hausbaum", 14.5, 4, 80000, 0.15, trunk=0.046, fork=0.3, spread=0.8, blob=0.105, corners=NEAR)
big_tree = tree(big_mesh, *BIG, 0.5, turn=0.6, sink=0.0)
# Ein langer Ast reicht über den Garten. An ihm hängen Laternen und die Lichterkette.
LIMB = np.array([(8.2, -2.4, 4.4), (6.6, -3.5, 5.6), (4.8, -4.7, 6.3), (3.0, -5.9, 6.9), (1.2, -6.9, 7.7), (-0.6, -7.6, 8.6)])
limb, lr = Mesh(), np.random.default_rng(8)
tube(limb, LIMB, [0.3, 0.23, 0.17, 0.12, 0.08, 0.03], 10, 0, ridges=0.14, seed=3, steps=6)
twigs = []
for i in range(1, len(LIMB)):
    for _ in range(4):
        d = lr.normal(0, 0.6, 3) + UP * 0.35
        end = LIMB[i] + d / np.linalg.norm(d) * lr.uniform(0.9, 1.7)
        tube(limb, [LIMB[i], (LIMB[i] + end) / 2 + lr.normal(0, 0.1, 3), end], [0.05, 0.03, 0.012], 5, 0)
        twigs.extend((end, (LIMB[i] + end) / 2))
limb_paint = foliage(limb, np.array(twigs), 0.85, 520, 0.125, lr, corners=NEAR)
place(finish_tree(limb, "Ast über dem Garten", limb_paint)).color = (0.5, 0, 0, 1)

apple_mesh, apple_tips = broadleaf("Apfelbaum", 5.8, 9, 15000, 0.13, trunk=0.05, fork=0.3, spread=1.1, depth=2, blob=0.15, lift=0.0, corners=NEAR)
apple_tree = tree(apple_mesh, *APPLE_AT, 0.2, turn=1.1, sink=0.0)
SWING_TOP = np.array([(-4.75, -1.75, 3.3), (-4.05, -2.35, 3.3)])
bough = Mesh()
tube(bough, [(-6.3, -0.7, 2.3), (-5.6, -1.2, 3.05), (-4.9, -1.65, 3.3), (-4.0, -2.4, 3.32), (-3.3, -3.0, 3.6)], [0.17, 0.13, 0.11, 0.08, 0.03], 8, 0, ridges=0.12, steps=5)
bough_paint = foliage(bough, [(-3.5, -2.9, 3.75), (-4.3, -2.2, 3.8), (-5.2, -1.4, 3.7)], 0.75, 420, 0.13, lr, corners=NEAR)
place(finish_tree(bough, "Schaukelast", bough_paint)).color = (0.2, 0, 0, 1)
fruit = Mesh()
world_tips = lambda ob, tips: np.array([ob.matrix_world @ Vector(p) for p in tips])
bpy.context.view_layer.update()
apple_world, big_world = world_tips(apple_tree, apple_tips), world_tips(big_tree, big_tips)
balls(fruit, apple_world[rng.choice(len(apple_world), 46, replace=False)] + rng.normal(0, 0.25, (46, 3)) - UP * 0.35, 0.062, 0, 8)
balls(fruit, [(x, y, float(ground(x, y)) + 0.05) for x, y in rng.normal(0, 1.5, (22, 2)) + np.array(APPLE_AT) + (1.2, -1.2)], 0.062, 0, 8)
place(fruit.build("Äpfel", [APPLE], (0,)))

# Schaukel am Apfelbaum
swing_pivot = place(None, tuple(SWING_TOP.mean(0)))
swing = Mesh()
across = (SWING_TOP[1] - SWING_TOP[0]) / 2
for side in (-1, 1):
    tube(swing, [side * across, side * across * 0.92 - UP * 2.72], [0.014, 0.014], 5, 0)
seat = Wall(-UP * 2.75, across / np.linalg.norm(across))
seat.slab(swing, (-0.5, 0.5), (-0.025, 0.025), (-0.14, 0.14), 1)
place(swing.build("Schaukel", [ROPE, PLANK]), parent=swing_pivot)
SWING_AXIS = Vector(across).normalized()

# Bank aus einem Brett auf zwei Klötzen, darauf Fuchs und Hase
furniture = Mesh()
box(furniture, (-1.68, 1.05), (BENCH_Y - 0.4, BENCH_Y + 0.28), (0.37, 0.44), 4)
for x in (-1.3, 0.67):
    tube(furniture, [(x, BENCH_Y - 0.06, -0.1), (x, BENCH_Y - 0.06, 0.37)], [0.2, 0.19], 10, 0, ridges=0.1, seed=x)
    ball(furniture, (x, BENCH_Y - 0.06, 0.37), (0.19, 0.19, 0.01), 3, 10)
# Trittsteine vom Tor zur Tür
STONES = [(0.6, -21.2), (0.75, -19.9), (0.95, -18.6), (1.2, -17.3), (1.45, -16.0), (1.7, -14.7), (1.9, -13.4), (2.05, -12.1), (2.15, -10.8), (2.2, -9.5),
          (2.2, -8.2), (2.1, -6.9), (1.95, -5.6), (1.7, -4.4), (1.35, -3.3), (0.95, -2.3), (0.5, -1.4), (0.15, -0.75)]
for i, (x, y) in enumerate(STONES):
    ball(furniture, (x + 0.05 * math.sin(i * 2.3), y, float(ground(x, y)) + 0.005), (0.4 + 0.05 * math.sin(i * 1.7), 0.33 + 0.04 * math.cos(i * 2.9), 0.045), 1, 12)
# Leiter am Apfelbaum und ein Korb voller Äpfel
ladder = Wall((-7.25, -1.55, 0), (0.78, 0.62, 0))
for u in (-0.21, 0.21):
    tube(furniture, [ladder.at(u, -0.05, 1.0), ladder.at(u, 3.0, 0.1)], [0.03, 0.03], 5, 0)
for i in range(8):
    tube(furniture, [ladder.at(-0.21, 0.3 + i * 0.36, 1.0 - 0.9 * (0.35 + i * 0.36) / 3.05), ladder.at(0.21, 0.3 + i * 0.36, 1.0 - 0.9 * (0.35 + i * 0.36) / 3.05)], [0.02, 0.02], 5, 0)
BASKET = (-2.6, -7.0)
tube(furniture, [(*BASKET, 0.0), (*BASKET, 0.16), (*BASKET, 0.34)], [0.2, 0.26, 0.29], 12, 0, ridges=0.05, steps=3)
balls(furniture, [(BASKET[0] + 0.13 * math.cos(a), BASKET[1] + 0.13 * math.sin(a), 0.31 + 0.03 * math.sin(a * 3)) for a in np.linspace(0, 6.28, 8)[:-1]] + [(*BASKET, 0.36)], 0.065, 2, 8)
place(furniture.build("Gartenmöbel", [PLANK, FIELDSTONE, APPLE, CUT, dry("Bankholz", (0.2, 0.11, 0.05), (0.4, 0.24, 0.11), 2.2, bump=0.5, stretch=(0.5, 6, 6))], (1, 2)))

pair = fox_and_hare(0.0, BENCH_Y, 0.44)

patch, pr = Mesh(), np.random.default_rng(21)
for x, y, z, rad, pale in ((-0.95, 0.0, 0.18, 0.25, 0), (-0.78, -0.38, 0.06, 0.15, 1), (0.98, 0.1, 0.18, 0.2, 0), (1.08, -0.36, 0.06, 0.13, 1), (1.55, BENCH_Y - 0.2, 0, 0.3, 0),
                           (2.0, BENCH_Y + 0.15, 0, 0.19, 1), (1.3, BENCH_Y - 0.62, 0, 0.14, 0), (6.6, 0.3, 0, 0.3, 0), (6.9, -0.25, 0, 0.2, 1), (-3.3, 0.35, 0, 0.22, 0)):
    pumpkin(patch, (x, y, z + float(ground(x, y)) * (z == 0)), rad, pale, 2, pr)
place(patch.build("Kürbisse", [PUMPKIN, PUMPKIN_PALE, STALK], (0, 1)))

for x, y, z, s in ((-2.35, -7.2, 0.0, 1.0), (2.85, -8.5, 0.0, 1.0), (-1.8, -0.35, 0.06, 0.85), (2.55, -3.1, 0.0, 0.85)):
    stand(x, y, z + float(ground(x, y)) * (z == 0), s, 40)
for point, drop in ((LIMB[2] + (LIMB[3] - LIMB[2]) * 0.2, 1.5), (LIMB[3] + (LIMB[4] - LIMB[3]) * 0.25, 1.9)):
    hang(point[0], point[1], point[2] - 0.1, drop, 70, 1.0)
hang(-3.75, -2.65, 3.35, 0.45, 55, 0.85)

# Lichterketten von den Dachecken in die Bäume. Die Birnen gehen der Reihe nach an.
string, string_on = Mesh(), []
wire = Mesh()
for (a, b, sag), (t0, t1) in zip((((WIDE / 2 + 0.55, HY - 0.5, EAVE - 0.35), tuple(LIMB[2] - UP * 0.2), 1.3), ((-WIDE / 2 - 0.55, HY - 0.5, EAVE - 0.35), (-5.3, -1.45, 3.15), 0.35),
                                  ((-1.42, HY - 1.3, 2.36), (1.42, HY - 1.3, 2.36), 0.0)), ((0.5, 0.85), (0.5, 0.75), (0.34, 0.5))):
    k = np.linspace(0, 1, 49)[:, None]
    path = np.array(a) + (np.array(b) - np.array(a)) * k - UP * sag * np.sin(math.pi * k)
    tube(wire, path, [0.007] * 49, 4, 0)
    bulbs = path[2:-1:2] - UP * 0.06
    before = string.count
    balls(string, bulbs, 0.045, 0, 6)
    string_on.extend(np.repeat(np.linspace(t0, t1, len(bulbs)), (string.count - before) // len(bulbs)))
    for i in (len(bulbs) // 5, len(bulbs) // 2, 4 * len(bulbs) // 5):
        light = lamp(tuple(bulbs[i] - UP * 0.25), 0, (1.0, 0.58, 0.24), 0.4, reach=9)
        light.data.use_shadow = False
        house_lamps.append((light, 18 if sag else 8, float(np.linspace(t0, t1, len(bulbs))[i]), i * 1.3))
place(wire.build("Kabel", [IRON]))
string_mesh = string.build("Lichterkette", [LIGHT], (0,))
string_mesh.attributes.new("an", "FLOAT", "POINT").data.foreach_set("value", string_on)
place(string_mesh)

# ---------------------------------------------------------------- Gartentor mit Laubbogen, Zaun und Hecke
fence = Mesh()
POSTS = (GATE_X - 1.45, GATE_X + 1.45)
for x in POSTS:
    box(fence, (x - 0.11, x + 0.11), (GATE_Y - 0.11, GATE_Y + 0.11), (-0.3, 2.3), 0)
    ball(fence, (x, GATE_Y, 2.36), 0.13, 0, 8)
ARCH = np.array([(GATE_X + 1.45 * math.cos(a), GATE_Y, 2.25 + 1.2 * math.sin(a)) for a in np.linspace(math.pi, 0, 17)])
for dy in (-0.09, 0.09):
    tube(fence, ARCH + (0, dy, 0), [0.035] * 17, 5, 0)
for x0, x1 in ((-16.0, POSTS[0]), (POSTS[1], 17.0)):
    xs = np.arange(x0, x1 + 0.01, (x1 - x0) / round((x1 - x0) / 2.1))
    for x in xs[:-1] if x1 == POSTS[0] else xs[1:]:
        box(fence, (x - 0.06, x + 0.06), (GATE_Y - 0.02, GATE_Y + 0.1), (-0.3, 1.12), 0)
    for z in (0.38, 0.86):
        box(fence, (x0, x1), (GATE_Y + 0.0, GATE_Y + 0.05), (z - 0.045, z + 0.045), 0)
    for x in np.arange(x0 + 0.1, x1 - 0.05, 0.155):
        box(fence, (x - 0.045, x + 0.045), (GATE_Y - 0.03, GATE_Y), (0.12, 1.02 + 0.06 * math.sin(x * 1.5)), 0)
place(fence.build("Zaun", [TRIM]))
arch_leaves, ar = Mesh(), np.random.default_rng(31)
arch_pts = np.vstack([ARCH[ar.integers(0, 17, 1500)] + ar.normal(0, 0.16, (1500, 3)), np.array([(x, GATE_Y, z) for x in POSTS for z in ar.uniform(0.2, 2.3, 260)]) + ar.normal(0, 0.14, (520, 3))])
arch_normals = ar.normal(0, 1, arch_pts.shape) + UP * 0.4
arch_leaves.add(*leaf_quads(arch_pts, arch_normals / np.linalg.norm(arch_normals, axis=1)[:, None], ar.uniform(0.12, 0.2, len(arch_pts)), ar, NEAR))
arch_paint = np.repeat(np.stack([np.clip(0.5 + ar.normal(0, 0.25, len(arch_pts)), 0, 1), ar.uniform(0.75, 1.2, len(arch_pts))], -1), NEAR, 0)
place(finish_tree(arch_leaves, "Torbogen", arch_paint, [LEAF])).color = (0.72, 0, 0, 1)
gate_leaves = []
for hinge_x, side in ((POSTS[0] + 0.12, 1), (POSTS[1] - 0.12, -1)):
    leaf = Mesh()
    for z in (0.3, 0.95):
        box(leaf, (0.02, 1.3) if side > 0 else (-1.3, -0.02), (-0.02, 0.03), (z - 0.045, z + 0.045), 0)
    for u in np.arange(0.09, 1.3, 0.152):
        box(leaf, (side * u - 0.05, side * u + 0.05), (-0.045, -0.02), (0.14, 1.08 + 0.16 * math.sin(u / 1.3 * math.pi / 2)), 0)
    a, b = (side * 0.06, 0.0, 0.34), (side * 1.26, 0.0, 0.9)
    tube(leaf, [a, b], [0.03, 0.03], 4, 0)
    gate_leaves.append((place(leaf.build("Torflügel", [TRIM]), (hinge_x, GATE_Y, float(ground(hinge_x, GATE_Y)))), side))
for x in np.concatenate([np.arange(-15.5, POSTS[0] - 1.2, 1.7), np.arange(POSTS[1] + 1.3, 16.5, 1.7)]):
    tree(random.choice(far_trees), x + rng.normal(0, 0.2), GATE_Y + 1.25 + rng.normal(0, 0.2), rng.uniform(0.05, 0.3), rng.uniform(0.17, 0.24), squash=0.72)

# ---------------------------------------------------------------- Allee, Weidezaun, Strohballen
alley_trees = [broadleaf(f"Alleebaum {i}", 11.5, 40 + i, 11000, 0.24, fork=0.45, spread=0.55, blob=0.11)[0] for i in range(3)]
for i, y in enumerate((-45.5, -39.0, -32.5, -26.5)):
    for side in (-1, 1):
        tree(alley_trees[(i + (side > 0)) % 3], float(road_x(y)) + side * 5.3 + rng.normal(0, 0.3), y + side * 1.2, 0.36 + 0.24 * ((i * 2 + (side > 0)) % 3) / 2 + rng.normal(0, 0.03),
             rng.uniform(0.92, 1.08), sink=0.0)
rails = Mesh()
for side in (-1, 1):
    ys = np.arange(-214, GATE_Y - 1.5, 3.1)
    tops = np.array([(float(road_x(y)) + side * 3.1, y, float(ground(road_x(y) + side * 3.1, y))) for y in ys])
    for p in tops:
        tube(rails, [p - UP * 0.3, p + UP * 1.12], [0.075, 0.06], 5, 0)
    for z in (0.5, 0.95):
        for p, q in zip(tops[:-1], tops[1:]):
            tube(rails, [p + UP * z, q + UP * z], [0.035, 0.035], 4, 0)
place(rails.build("Weidezaun", [PLANK]))

STRAW = dry("Stroh", (0.42, 0.27, 0.08), (0.72, 0.52, 0.2), 9, bump=0.7, rough=0.9)
bales = Mesh()
bx, by = rng.uniform(-75, 60, 700), rng.uniform(-205, -28, 700)
site, edge = fields(bx, by)
kept = []
for x, y, s, e in zip(bx, by, site, edge):
    if SITE_KIND[s] != STUBBLE or e < 5 or abs(x - road_x(y)) < 7 or any(math.hypot(x - a, y - b) < 9 for a, b in kept) or len(kept) > 44:
        continue
    kept.append((x, y))
    turn = SITE_TURN[s] + rng.normal(0, 0.12)
    axis = np.array([math.cos(turn), math.sin(turn), 0]) * 0.62
    c = np.array([x, y, float(ground(x, y)) + 0.7])
    tube(bales, [c - axis, c + axis], [0.75, 0.75], 16, 0)
    for end in (-1, 1):
        ring = Mesh()
        ball(ring, (0, 0, 0), 1, 0, 16)
        flat = ring.v[0] * 0.75
        flat = flat - np.outer(flat @ (axis / 0.62), axis / 0.62) * 0.97
        bales.add(flat + c + end * axis, ring.f, 0)
place(bales.build("Strohballen", [STRAW], (0,)))
print("Strohballen:", len(kept))

# ---------------------------------------------------------------- Windmühle auf dem Hügel
mill, mz = Mesh(), float(ground(*MILL))
th = np.linspace(0, 2 * math.pi, 9)[:-1] + math.pi / 8
for z0, z1, r0, r1, mat in ((-1.0, 9.6, 3.1, 2.05, 0), (9.6, 9.95, 2.3, 2.3, 1)):
    ring0 = np.stack([np.cos(th) * r0, np.sin(th) * r0, np.full(8, z0)], -1)
    ring1 = np.stack([np.cos(th) * r1, np.sin(th) * r1, np.full(8, z1)], -1)
    idx = np.arange(8)
    mill.add(np.vstack([ring0, ring1]), np.stack([idx, np.roll(idx, -1), np.roll(idx, -1) + 8, idx + 8], -1), mat)
cap = np.stack([np.cos(th) * 2.3, np.sin(th) * 2.3, np.full(8, 9.95)], -1)
mill.add(np.vstack([cap, [(0, 0, 12.3)]]), [[i, (i + 1) % 8, 8] for i in range(8)], 1)
MILL_FACE = np.array([-0.78, -0.62, 0.0]) / math.hypot(0.78, 0.62)
mill_wall = Wall(-MILL_FACE * 0, np.cross(UP, MILL_FACE))
for v in (3.2, 6.3):
    mill_wall.slab(mill, (-0.3, 0.3), (v, v + 0.85), (2.3 if v > 5 else 2.72, 2.4 if v > 5 else 2.82), 2)
mill_wall.slab(mill, (-0.55, 0.55), (-0.5, 2.0), (2.95, 3.05), 1)
place(mill.build("Mühle", [PLASTER, TIMBER, plain("Fenster dunkel", (0.015, 0.025, 0.05), 0.15)]), (*MILL, mz))
HUB = np.array([*MILL, mz + 10.6]) + MILL_FACE * 2.6
hub = place(None, tuple(HUB), tuple(Vector(MILL_FACE).to_track_quat("Z", "Y").to_euler()))
sails = Mesh()
tube(sails, [(0, 0, -1.2), (0, 0, 0.35)], [0.22, 0.22], 8, 0)
for q in range(4):
    turn = Matrix.Rotation(q * math.pi / 2, 3, "Z")
    arm = Mesh()
    box(arm, (-0.1, 0.1), (0.0, 8.2), (0.0, 0.16), 0)
    box(arm, (0.1, 1.75), (1.5, 8.1), (0.05, 0.09), 1)
    for y in np.arange(1.5, 8.2, 0.94):
        box(arm, (0.1, 1.75), (y - 0.04, y + 0.04), (0.02, 0.12), 0)
    box(arm, (1.71, 1.79), (1.5, 8.1), (0.02, 0.12), 0)
    sails.add(np.concatenate(arm.v) @ np.array(turn).T, arm.f, 0)
    sails.m[-len(arm.m):] = arm.m
sails_ob = place(sails.build("Flügel", [TIMBER, plain("Segeltuch", (0.62, 0.55, 0.42), 0.9)]), parent=hub)

# ---------------------------------------------------------------- Laub am Boden und auf dem Dach
litter, tr = Mesh(), np.random.default_rng(55)
lx = np.concatenate([tr.normal(BIG[0] - 2.5, 5.5, 5200), tr.normal(APPLE_AT[0] + 1, 2.8, 2200), tr.uniform(-9, 12, 3800), tr.normal(0.6, 4.5, 2600)])
ly = np.concatenate([tr.normal(BIG[1] - 2.5, 5.0, 5200), tr.normal(APPLE_AT[1] - 1, 2.6, 2200), tr.uniform(-21, 0.8, 3800), tr.uniform(-60, -22, 2600)])
ok = ~((np.abs(lx) < WIDE / 2 + 0.1) & (ly > HY)) & (ly > -62)
lx, ly = lx[ok], ly[ok]
lp = np.stack([lx, ly, ground(lx, ly) + tr.uniform(0.012, 0.03, len(lx))], -1)
onstep = (np.abs(lx) < 1.3) & (ly > -0.2) & (ly < HY)
lp[onstep, 2] += 0.19
# Dach: Blätter bleiben vor allem unten an der Traufe liegen
rs, rt, rside = tr.uniform(0.15, 1.0, 900) ** 0.6, tr.uniform(0, 1, 900), tr.choice([-1, 1], 900)
roof_pts = np.stack([rside * (WIDE / 2 + EAVE_OUT) * rs, HY - VERGE + (DEEP + 2 * VERGE) * rt, RIDGE + 0.165 - (WIDE / 2 + EAVE_OUT) * slope * rs], -1)
roof_n = np.stack([rside * math.sin(PITCH), np.zeros(900), np.full(900, math.cos(PITCH))], -1)
all_pts, all_n = np.vstack([lp, roof_pts]), np.vstack([np.tile(UP, (len(lp), 1)) + tr.normal(0, 0.16, lp.shape), roof_n + tr.normal(0, 0.1, roof_n.shape)])
litter.add(*leaf_quads(all_pts, all_n / np.linalg.norm(all_n, axis=1)[:, None], tr.uniform(0.08, 0.15, len(all_pts)), tr, NEAR))
litter_paint = np.repeat(np.stack([np.clip(0.5 + tr.normal(0, 0.3, len(all_pts)), 0, 1), tr.uniform(0.7, 1.2, len(all_pts))], -1), NEAR, 0)
litter_ob = place(finish_tree(litter, "Laub am Boden", litter_paint, [LEAF]))
litter_ob.color = (0.55, 0, 0, 1)
litter_ob.visible_shadow = False

# ---------------------------------------------------------------- Bewegung: Wind im Laub, fallende Blätter, Rauch, Wildgänse
def geometry_nodes(name):
    group = bpy.data.node_groups.new(name, "GeometryNodeTree")
    group.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    group.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    k = Nodes(group)
    out = k.new("NodeGroupOutput")
    out.is_active_output = True

    def named(attribute, kind="FLOAT"):
        node = k.new("GeometryNodeInputNamedAttribute", data_type=kind)
        node.inputs["Name"].default_value = attribute
        return node.outputs["Attribute"]

    # Zeit in Schleifen: 0 am Ende des Films, 1 eine Schleife später
    loops = k.math("DIVIDE", k.math("SUBTRACT", k.new("GeometryNodeInputSceneTime").outputs["Frame"], float(FILM)), float(LOOP))
    return group, k, k.new("NodeGroupInput").outputs[0], out.inputs[0], named, loops


def wind_nodes():
    """Lässt Blätter rascheln und die Krone leicht schwanken. Die Bewegung wiederholt sich nach jeder Schleife."""
    group, k, geo, result, named, loops = geometry_nodes("Wind")
    where = k.new("GeometryNodeInputPosition").outputs[0]
    weight = k.split(named("Farbe", "FLOAT_COLOR"))[2]

    def wave(turns, direction, shift):
        return k.math("SINE", k.math("ADD", k.math("MULTIPLY", loops, 2 * math.pi * turns), k.math("ADD", k.vec("DOT_PRODUCT", where, direction), shift)))

    rustle = k.xyz(wave(3, (1.9, 1.3, 2.3), 0.0), wave(2, (-1.6, 2.2, 1.4), 1.7), wave(3, (1.2, -2.1, 1.8), 3.1))
    sway = k.xyz(wave(1, (0.12, 0.2, 0.1), 0.5), wave(1, (0.2, -0.1, 0.15), 2.0), 0.0)
    move = k.vec("ADD", k.vec("SCALE", rustle, scale=0.022), k.vec("SCALE", sway, scale=0.05))
    node = k.new("GeometryNodeSetPosition")
    k.put(node.inputs["Geometry"], geo)
    k.put(node.inputs["Offset"], k.vec("SCALE", move, scale=weight))
    k.l.new(node.outputs[0], result)
    return group


WIND = wind_nodes()
for ob in bpy.data.objects:
    if ob.name.split(".")[0] in ("Hausbaum", "Ast über dem Garten", "Apfelbaum", "Schaukelast", "Torbogen", "Wilder Wein"):
        ob.modifiers.new("Wind", "NODES").node_group = WIND

one_leaf = bpy.data.meshes.new("Blatt")
one_leaf.from_pydata([(x, y, 0) for x, y in LEAF_SHAPES[NEAR]], [], [tuple(range(NEAR))])
one_leaf.materials.append(LEAF)
leaf_ob = place(one_leaf, (0, 0, -50))
leaf_ob.hide_render = True


def fall_nodes():
    """Jeder Punkt wird ein Blatt, das taumelnd fällt, liegen bleibt und verschwindet, während oben ein neues beginnt.

    Eine Bahn dauert "dauer" Schleifen. Auf jeder Bahn sind so viele gleiche Blätter unterwegs, dass das Bild nach
    einer Schleife wieder genauso aussieht.
    """
    group, k, geo, result, named, loops = geometry_nodes("Laubfall")
    u = k.math("FRACT", k.math("ADD", k.math("DIVIDE", loops, named("dauer")), named("start")))
    q = k.math("MINIMUM", k.math("DIVIDE", u, named("landung")), 1.0)
    swing = k.split(named("pendel", "FLOAT_VECTOR"))  # Schwünge in x, Schwünge in y, Weite
    side = [k.math("MULTIPLY", k.math("SINE", k.math("MULTIPLY", q, k.math("MULTIPLY", swing[i], 2 * math.pi))), swing[2]) for i in (0, 1)]
    moved = k.new("GeometryNodeSetPosition")
    k.put(moved.inputs["Geometry"], geo)
    k.put(moved.inputs["Offset"], k.vec("ADD", k.vec("SCALE", named("weg", "FLOAT_VECTOR"), scale=q), k.xyz(side[0], side[1], 0.0)))
    upright = k.remap(q, 0.9, 1.0, 1.0, 0.0)
    turn = k.split(k.vec("ADD", k.vec("SCALE", named("dreh", "FLOAT_VECTOR"), scale=k.math("MULTIPLY", q, 2 * math.pi)), (0.9, 0.5, 0.0)))
    rotation = k.new("FunctionNodeEulerToRotation")
    k.put(rotation.inputs[0], k.xyz(k.math("MULTIPLY", turn[0], upright), k.math("MULTIPLY", turn[1], upright), turn[2]))
    size = k.math("MULTIPLY", named("gross"), k.math("MULTIPLY", k.remap(u, 0.0, 0.05), k.remap(u, 0.93, 1.0, 1.0, 0.0)))
    source = k.new("GeometryNodeObjectInfo")
    source.inputs["Object"].default_value = leaf_ob
    leaves = k.new("GeometryNodeInstanceOnPoints")
    k.put(leaves.inputs["Points"], moved.outputs[0])
    k.put(leaves.inputs["Instance"], source.outputs["Geometry"])
    k.put(leaves.inputs["Rotation"], rotation.outputs[0])
    k.put(leaves.inputs["Scale"], k.xyz(size, size, size))
    real = k.new("GeometryNodeRealizeInstances")
    k.put(real.inputs["Geometry"], leaves.outputs[0])
    k.l.new(real.outputs[0], result)
    return group


FALL = fall_nodes()
WIND_DRIFT = np.array([-1.0, 0.25])
PAIR_AT = np.array([0.0, BENCH_Y])


def falling(name, starts, tone, speed=1.25, land=True, drift=1.0, seed=0):
    """Blätter, die von den Startpunkten aus fallen. Ohne land schweben sie nur ein Stück und verschwinden in der Luft."""
    r = np.random.default_rng(seed)
    starts = np.asarray(starts, float)
    blown = WIND_DRIFT * drift * r.uniform(0.4, 1.9, (len(starts), 1)) + r.normal(0, 0.35, (len(starts), 2)) * drift
    target = starts[:, :2] + blown
    drop = starts[:, 2] - ground(target[:, 0], target[:, 1]) - 0.02 if land else r.uniform(3.5, 6.5, len(starts))
    # Nicht durch das Haus und nicht durch Fuchs und Hase
    along = np.linspace(0, 1, 9)[None, :, None]
    track = starts[:, None, :2] + blown[:, None, :] * along
    hits = ((np.abs(track[..., 0]) < WIDE / 2 + 3.4) & (track[..., 1] > HY - 1.9) & (track[..., 1] < HY + DEEP + 1)).any(1) | (np.linalg.norm(track - PAIR_AT, axis=2) < 1.5).any(1)
    keep = ~hits & (drop > 0.6) if land else np.ones(len(starts), bool)
    starts, blown, drop = starts[keep], blown[keep], drop[keep]
    count = len(starts)
    seconds = drop / (speed * r.uniform(0.75, 1.3, count)) + (0.9 if land else 0.2)
    cycles = np.clip(np.ceil(seconds / (LOOP / FPS)), 1, 4).astype(int)
    rows = dict(
        position=np.repeat(starts, cycles, 0), dauer=np.repeat(cycles.astype(float), cycles),
        start=np.repeat(r.random(count), cycles) + np.concatenate([np.arange(c) / c for c in cycles]),
        landung=np.repeat((drop / (speed * r.uniform(0.8, 1.2, count)) / (cycles * LOOP / FPS)).clip(0.3, 0.86) if land else np.ones(count), cycles),
        pendel=np.repeat(np.stack([r.choice([1.5, 2.0, 2.5, 3.0], count), r.choice([1.0, 1.5, 2.0, 2.5], count), r.uniform(0.15, 0.42, count)], -1), cycles, 0),
        weg=np.repeat(np.concatenate([blown, -drop[:, None]], 1), cycles, 0),
        dreh=np.repeat(np.stack([r.uniform(0.5, 2.2, count), r.uniform(0.4, 1.8, count), r.uniform(-1.5, 1.5, count)], -1) * r.choice([-1, 1], (count, 3)), cycles, 0),
        gross=np.repeat(r.uniform(0.11, 0.19, count), cycles),
        Farbe=np.repeat(np.stack([np.clip(0.5 + r.normal(0, 0.28, count), 0, 1), r.uniform(0.8, 1.25, count), np.ones(count), np.ones(count)], -1), cycles, 0),
    )
    me = bpy.data.meshes.new(name)
    me.from_pydata(rows.pop("position").tolist(), [], [])
    for attribute, values in rows.items():
        kind = "FLOAT" if values.ndim == 1 else "FLOAT_VECTOR" if values.shape[1] == 3 else "FLOAT_COLOR"
        me.attributes.new(attribute, kind, "POINT").data.foreach_set({"FLOAT": "value", "FLOAT_VECTOR": "vector", "FLOAT_COLOR": "color"}[kind], values.ravel())
    ob = place(me)
    ob.modifiers.new("Laubfall", "NODES").node_group = FALL
    ob.color = (tone, 0, 0, 1)
    return ob


def crown_points(tips, count, r, low=0.0):
    pick = tips[r.integers(0, len(tips), count)] + r.normal(0, 0.9, (count, 3))
    pick[:, 2] -= low
    return pick


fr = np.random.default_rng(77)
garden_fall = falling("Laub fällt im Garten", np.vstack([crown_points(big_world, 520, fr), crown_points(np.array(twigs), 420, fr, 0.3), crown_points(apple_world, 90, fr)]), 0.5, seed=1)
alley_starts = np.array([(float(road_x(y)) + fr.uniform(-6.5, 6.5), y, fr.uniform(4.5, 11)) for y in fr.uniform(-50, -23, 900)])
alley_fall = falling("Laub fällt in der Allee", alley_starts, 0.5, seed=2)
# Blätter, die der Wind über die Felder trägt: nahe an der Flugbahn, damit die Kamera hindurchfliegt
air_y = fr.uniform(-185, -48, 2600)
air_at = np.stack([road_x(air_y) + fr.normal(0, 7, 2600), air_y, np.interp(air_y, PATH[:, 1], PATH[:, 2]) + fr.normal(0, 4.5, 2600)], -1)
air_at = air_at[(air_at[:, 2] > ground(air_at[:, 0], air_at[:, 1]) + 7) & (np.abs(air_at[:, 0] - road_x(air_at[:, 1])) > 0.8)]
air_fall = falling("Laub im Wind", air_at, 0.5, speed=0.9, land=False, drift=3.0, seed=3)

# Rauch aus dem Schornstein: weiche Ballen, die aufsteigen, sich weiten und verwehen
SMOKE, k, bsdf = surface("Rauch")
bsdf.inputs["Base Color"].default_value = (0.62, 0.6, 0.66, 1)
bsdf.inputs["Roughness"].default_value = 1.0
soft = k.math("POWER", k.math("SUBTRACT", 1.0, k.new("ShaderNodeLayerWeight").outputs["Facing"]), 2.4)
wisp = k.remap(k.noise(1.3, 3, k.new("ShaderNodeNewGeometry").outputs["Position"]), 0.3, 0.72, 0.45, 1.2, "LINEAR")
k.put(bsdf.inputs["Alpha"], k.math("MULTIPLY", k.math("MULTIPLY", soft, wisp), k.new("ShaderNodeObjectInfo").outputs["Alpha"]))
puff_mesh = Mesh()
ball(puff_mesh, (0, 0, 0), 1, 0, 20)
puff_mesh = puff_mesh.build("Rauchballen", [SMOKE], (0,))
puffs = []
for trail in range(15):
    for twin in range(2):  # zwei Ballen je Bahn, eine halbe Bahn versetzt: nach einer Schleife sieht es wieder gleich aus
        ob = place(puff_mesh, tuple(SMOKE_FROM))
        ob.visible_shadow = False
        puffs.append((ob, trail / 15 + twin / 2, fr.uniform(0.75, 1.25), fr.uniform(0, 6.28), fr.uniform(0.8, 1.2)))


def animate_smoke(f):
    for ob, start, lift, turn, girth in puffs:
        u = ((f - FILM) / (2 * LOOP) + start) % 1
        ob.location = SMOKE_FROM + np.array([-2.3 * u ** 1.6 + 0.22 * u * math.sin(turn + u * 5), 0.6 * u ** 1.5 + 0.22 * u * math.cos(turn + u * 4), -0.1 + 5.6 * lift * u ** 0.8])
        ob.scale = (girth * (0.2 + 1.25 * u ** 0.8),) * 3
        ob.color = (1, 1, 1, 0.5 * float(smooth(0, 0.05, u)) * (1 - u) ** 1.5)
        key(ob, "location", f), key(ob, "scale", f), key(ob, "color", f)


# Wildgänse ziehen in einem Keil voraus
GOOSE_DARK, GOOSE_PALE = plain("Gans dunkel", (0.035, 0.028, 0.025), 0.8), plain("Gans hell", (0.1, 0.085, 0.075), 0.8)
goose_body = Mesh()
ball(goose_body, (0, 0, 0), (0.17, 0.5, 0.15), 1, 12)
tube(goose_body, [(0, 0.38, 0.03), (0, 0.72, 0.08), (0, 0.98, 0.07)], [0.07, 0.045, 0.04], 6, 0, steps=3)
ball(goose_body, (0, 1.02, 0.08), (0.055, 0.085, 0.055), 0, 8)
goose_body.add([(-0.11, -0.4, 0.02), (0.11, -0.4, 0.02), (0, -0.78, 0.0)], [[0, 1, 2]], 0)
goose_body = goose_body.build("Gans", [GOOSE_DARK, GOOSE_PALE], (0, 1))


def wing_mesh(side, outer):
    out = Mesh()
    x0, x1 = (0.0, 0.72) if not outer else (0.0, 0.85)
    chord0, chord1 = (0.42, 0.36) if not outer else (0.36, 0.06)
    pts = [(side * x0, 0.2, 0), (side * x1, 0.2 - (0.1 if outer else 0.0), 0), (side * x1, 0.2 - (0.1 if outer else 0.0) - chord1, 0), (side * x0, 0.2 - chord0, 0)]
    out.add(pts, [[0, 1, 2, 3]], 0)
    return out.build("Schwinge", [GOOSE_DARK])


WINGS = {(side, outer): wing_mesh(side, outer) for side in (-1, 1) for outer in (0, 1)}
geese = []
FLOCK_START, FLOCK_SPEED = np.array([4.0, -100.0, 58.0]), np.array([0.09, 0.72, -0.05])
for i in range(11):
    row, side = (i + 1) // 2, (1 if i % 2 else -1)
    spot = np.array([side * row * 2.5, -row * 2.9, row * 0.25 * math.sin(i * 1.3)]) + fr.normal(0, 0.25, 3)
    bird = place(None, (0, 0, 0), (0, 0, -0.14), 1.7)
    place(goose_body, parent=bird)
    wings = []
    for s in (-1, 1):
        inner = place(WINGS[(s, 0)], (s * 0.12, 0, 0.06), parent=bird)
        outer = place(WINGS[(s, 1)], (s * 0.72, 0, 0), parent=inner)
        wings.append((inner, outer, s))
    geese.append((bird, spot, wings, fr.uniform(0, 6.28), fr.uniform(0.93, 1.07)))


def animate_geese(f):
    for bird, spot, wings, beat, pace in geese:
        if f > 130:
            continue
        a = 2 * math.pi * 2.6 * pace * f / FPS + beat
        bird.location = FLOCK_START + FLOCK_SPEED * f + spot + np.array([0, 0, 0.12 * math.sin(a - 1.2)])
        key(bird, "location", f)
        for inner, outer, s in wings:
            inner.rotation_euler = (0, -s * (0.12 + 0.55 * math.sin(a)), 0)
            outer.rotation_euler = (0, -s * (0.1 + 0.5 * math.sin(a - 1.0)), 0)
            key(inner, "rotation_euler", f), key(outer, "rotation_euler", f)


# Erste Sterne, die erst in der Dämmerung sichtbar werden
stars = Mesh()
turn, lift = rng.uniform(0, 2 * math.pi, 420), np.arcsin(rng.uniform(0.2, 0.97, 420))
dome = np.stack([np.cos(turn) * np.cos(lift), np.sin(turn) * np.cos(lift), np.sin(lift)], -1) * 1000
for size in (0.6, 0.9, 1.3):
    balls(stars, dome[rng.random(420) < (0.45 if size < 1 else 0.12)], size, 0, 4)
STAR = plain("Stern", (1.0, 0.93, 0.82), 1, 0, 1.0)
STARLIGHT = STAR.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
place(stars.build("Sterne", [STAR])).visible_shadow = False

glow_mesh = glow.build("Scheiben", [PANE, CURTAIN], ())
glow_mesh.attributes.new("an", "FLOAT", "POINT").data.foreach_set("value", glow_on)
place(glow_mesh)

# ---------------------------------------------------------------- Himmel, Licht und Dunst
world = bpy.data.worlds.new("Abend")
scene.world = world
world.use_nodes = True
w = Nodes(world.node_tree)
view = w.new("ShaderNodeTexCoord").outputs["Generated"]
up = w.split(view)[2]
DUSK = w.value("Dämmerung")
golden = w.ramp(up, [(0.0, (0.95, 0.5, 0.2)), (0.07, (0.9, 0.52, 0.27)), (0.2, (0.5, 0.42, 0.42)), (0.45, (0.16, 0.25, 0.45)), (1.0, (0.045, 0.1, 0.28))])
blue = w.ramp(up, [(0.0, (0.62, 0.27, 0.2)), (0.07, (0.42, 0.22, 0.27)), (0.2, (0.13, 0.13, 0.28)), (0.45, (0.035, 0.055, 0.17)), (1.0, (0.008, 0.018, 0.075))])
sky = w.mix(DUSK, golden, blue)
# Wolkenbänder, von unten angestrahlt
flat = w.vec("SCALE", view, scale=w.math("DIVIDE", 1.0, w.math("ADD", w.math("ABSOLUTE", up), 0.16)))
band = w.noise(1.5, 5, w.vec("MULTIPLY", flat, (0.55, 1.6, 0.0)), rough=0.55)
cover = w.math("MULTIPLY", w.remap(band, 0.5, 0.7), w.remap(up, 0.015, 0.14))
lit = w.mix(w.remap(band, 0.56, 0.74), w.mix(DUSK, (1.0, 0.5, 0.22), (0.5, 0.2, 0.2)), w.mix(DUSK, (0.4, 0.26, 0.33), (0.07, 0.07, 0.15)))
sky = w.mix(w.math("MULTIPLY", cover, 0.8), sky, lit)
# Die Sonne als heller Fleck am Horizont
toward = w.vec("DOT_PRODUCT", view, tuple(SUN_FROM))
SUN_GLOW = w.value("Sonnenschein", 1.0)
glow = w.math("ADD", w.math("MULTIPLY", w.math("POWER", w.math("MAXIMUM", toward, 0.0), 900.0), 26.0),
              w.math("MULTIPLY", w.math("POWER", w.math("MAXIMUM", toward, 0.0), 24.0), 0.9))
sky = w.vec("ADD", sky, w.vec("SCALE", (1.0, 0.55, 0.2), scale=w.math("MULTIPLY", glow, SUN_GLOW)))
w.put(w.n["Background"].inputs[0], sky)
WORLD = w.n["Background"].inputs[1]

sun_data = bpy.data.lights.new("Abendsonne", "SUN")
sun_data.color, sun_data.angle = (1.0, 0.56, 0.26), 0.06
sun = bpy.data.objects.new("Abendsonne", sun_data)
sun.rotation_euler = (-SUN_FROM).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(sun)
sky_data = bpy.data.lights.new("Himmelslicht", "SUN")
sky_data.color, sky_data.angle = (0.5, 0.62, 1.0), 0.5
sky_light = bpy.data.objects.new("Himmelslicht", sky_data)
sky_light.rotation_euler = Vector((0.4, 0.6, -1)).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(sky_light)

fog = Mesh()
corners = np.array([(x, y, z) for x in (-520, 520) for y in (-340, 620) for z in (-8, 80)], float)
fog.add(corners, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
FOG = bpy.data.materials.new("Dunst")
FOG.use_nodes = True
FOG.node_tree.nodes.clear()
f_ = Nodes(FOG.node_tree)
vol = f_.new("ShaderNodeVolumePrincipled")
FOG.node_tree.links.new(vol.outputs[0], f_.new("ShaderNodeOutputMaterial").inputs["Volume"])
vol.inputs["Anisotropy"].default_value = 0.6
FOG_COLOR = vol.inputs["Color"]
where = f_.new("ShaderNodeNewGeometry").outputs["Position"]
height = f_.remap(f_.split(where)[2], 44, 0, 0.00025, 0.0034, "SMOOTHERSTEP")
drift = f_.remap(f_.noise(0.028, 3, where), 0.36, 0.7, 0.35, 2.0, "LINEAR")
# Dichter Dunst hinter dem Haus trennt es vom Hang
puff = f_.remap(f_.vec("LENGTH", f_.vec("MULTIPLY_ADD", where, (1 / 26, 1 / 12, 1 / 12), (0, -20 / 12, -2 / 12))), 1, 0.3, 0.0, 0.022)
f_.put(vol.inputs["Density"], f_.math("ADD", f_.math("MULTIPLY", height, drift), puff))
fog_ob = place(fog.build("Dunst", [FOG]))
fog_ob.display_type = "WIRE"

# ---------------------------------------------------------------- Kamera und Ablauf
cam, cam_data = camera()

prev = None
for f in range(FILM + LOOP + 1):
    t = min(f / FLIGHT, 1)
    pos = Vector(spline(KEYS, t))
    ahead = Vector(spline(KEYS, min(t + 0.1, 1))) + Vector((0, 9, 0))
    ahead.z -= 0.8 * (1 - t)
    look = ahead.lerp(AIM_END, float(smooth(0.6, 0.95, t)))
    quat = (look - pos).to_track_quat("-Z", "Y")
    e = quat.to_euler("XYZ", prev) if prev else quat.to_euler()
    prev = e
    cam.location, cam.rotation_euler = pos, e
    cam_data.lens = LENS - 3 * (1 - float(smooth(0.3, 1, t)))
    key(cam, "location", f), key(cam, "rotation_euler", f), key(cam_data, "lens", f)

    phase = 2 * math.pi * (f - FILM) / LOOP
    lit_up = (f - 222) / 88  # 0 bis 1, während die Lichter am Haus angehen

    # Lichter am Haus: Türlaterne, Fenster, Lichterkette
    for mat in LIT:
        n = mat.node_tree.nodes
        n["Zeit"].outputs[0].default_value = min(max(lit_up, -0.1), 1.3) if f < FILM else 1.3
        n["Phase"].outputs[0].default_value = phase * (3 if mat in (LIGHT, STAR_LIGHT) else 2)
        key(n["Zeit"].outputs[0], "default_value", f), key(n["Phase"].outputs[0], "default_value", f)
    for light, energy, on, ph in house_lamps:
        light.data.energy = energy * float(smooth(on, on + 0.16, lit_up)) * (1 + 0.05 * math.sin(phase * 2 + ph) + 0.03 * math.sin(phase * 5 + ph * 3))
        key(light.data, "energy", f)
    animate_lanterns(f, phase)

    # Fuchs und Hase, Schaukel, Gartentor, Mühle
    animate_pair(pair, f, lit_up, phase)
    swing_pivot.rotation_euler = Matrix.Rotation(0.13 * math.sin(phase) , 3, SWING_AXIS).to_euler()
    key(swing_pivot, "rotation_euler", f)
    opening = (f - 186) / 40
    swung = float(smooth(0, 1, opening)) + 0.045 * math.exp(-max(opening - 1, 0) * 3.5) * math.sin(max(opening - 1, 0) * 9) * (opening > 1)
    for leaf, side in gate_leaves:
        leaf.rotation_euler = (0, 0, side * math.radians(104) * swung)
        key(leaf, "rotation_euler", f)
    sails_ob.rotation_euler = (0, 0, math.radians(1.3) * f)
    key(sails_ob, "rotation_euler", f)
    animate_smoke(f)
    animate_geese(f)

    # Goldene Stunde über den Feldern, Dämmerung im Garten
    dusk = float(smooth(0.62, 1.0, t))
    DUSK.default_value = dusk
    SUN_GLOW.default_value = 1 - 0.93 * dusk
    sun_data.energy = 5.5 * (1 - float(smooth(0.6, 0.97, t)))
    sky_data.energy = 0.45 + 0.25 * dusk
    WORLD.default_value = 0.62 * (1 - dusk) + 0.34 * dusk
    FOG_COLOR.default_value = (*(np.array((1.0, 0.78, 0.55)) * (1 - dusk) + np.array((0.62, 0.68, 0.95)) * dusk), 1)
    STARLIGHT.default_value = 6.0 * float(smooth(0.86, 1.0, t))
    for target in (DUSK, SUN_GLOW, WORLD, FOG_COLOR, STARLIGHT):
        key(target, "default_value", f)
    key(sun_data, "energy", f), key(sky_data, "energy", f)

render(exposure=0.4, fog_end=560)

"""Gemeinsame Bausteine der Kartenfilme: Netze, Materialien, Tanne, Weihnachtsbaum, Laternen, Figuren und Ausgabe.

Alles entsteht aus Code, ohne fremde Modelle oder Bilder. Die Szenen (winterwald.py, alpendorf.py) holen sich
die Teile mit "from bausteine import *" und werden so aufgerufen:

blender -b --factory-startup --python SZENE.py -- --format wide|tall --out ORDNER [--frames 0,120 | --range 0 419] [--scale 50]
"""
import argparse
import math
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

FPS = 30
FILM = 330  # Flug und Aufleuchten
LOOP = 120  # danach nahtlose Schleife
SIZES = {"wide": (1600, 900), "tall": (960, 1280)}

args = argparse.ArgumentParser()
args.add_argument("--format", choices=SIZES, default="wide")
args.add_argument("--out", required=True)
args.add_argument("--frames")
args.add_argument("--range", nargs=2, type=int)
args.add_argument("--scale", type=int, default=100)
args.add_argument("--samples", type=int, default=32)
opt = args.parse_args(sys.argv[sys.argv.index("--") + 1:])

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- Material
def material(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    return mat, nodes, mat.node_tree.links, nodes["Principled BSDF"]


def plain(name, color, rough=0.7, metal=0.0, emit=0.0, sheen=0.0):
    mat, _, _, bsdf = material(name)
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Sheen Weight"].default_value = sheen
    if emit:
        bsdf.inputs["Emission Color"].default_value = (*color, 1)
        bsdf.inputs["Emission Strength"].default_value = emit
    return mat


def snowy(name, dark, light, snow_from, snow_to, tex_scale, bump=0.0, stretch=None, rough=0.85):
    """Farbe mit Rauschen, auf nach oben zeigenden Flächen liegt Schnee."""
    mat, n, l, bsdf = material(name)
    coord = n.new("ShaderNodeTexCoord")
    tex = n.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = tex_scale
    tex.inputs["Detail"].default_value = 6
    if stretch:
        mapping = n.new("ShaderNodeMapping")
        mapping.inputs["Scale"].default_value = stretch
        l.new(coord.outputs["Object"], mapping.inputs[0])
        l.new(mapping.outputs[0], tex.inputs["Vector"])
    else:
        l.new(coord.outputs["Object"], tex.inputs["Vector"])
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.35, 0.68
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*dark, 1), (*light, 1)
    l.new(tex.outputs["Fac"], ramp.inputs[0])
    geo = n.new("ShaderNodeNewGeometry")
    sep = n.new("ShaderNodeSeparateXYZ")
    l.new(geo.outputs["Normal"], sep.inputs[0])
    add = n.new("ShaderNodeMath")
    add.operation = "MULTIPLY_ADD"
    add.inputs[1].default_value = 0.5
    l.new(tex.outputs["Fac"], add.inputs[0])
    l.new(sep.outputs["Z"], add.inputs[2])
    amount = n.new("ShaderNodeMapRange")
    amount.inputs["From Min"].default_value, amount.inputs["From Max"].default_value = snow_from, snow_to
    l.new(add.outputs[0], amount.inputs[0])
    mix = n.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    l.new(amount.outputs[0], mix.inputs[0])
    l.new(ramp.outputs[0], mix.inputs[6])
    mix.inputs[7].default_value = (0.8, 0.87, 0.97, 1)
    l.new(mix.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    if bump:
        b = n.new("ShaderNodeBump")
        b.inputs["Strength"].default_value = bump
        b.inputs["Distance"].default_value = 0.08
        l.new(tex.outputs["Fac"], b.inputs["Height"])
        l.new(b.outputs[0], bsdf.inputs["Normal"])
    return mat


SNOW = snowy("Schnee", (0.74, 0.82, 0.94), (0.84, 0.89, 0.97), 5, 6, 3, bump=0.25)
NEEDLE = snowy("Nadeln", (0.012, 0.045, 0.03), (0.04, 0.12, 0.06), 1.05, 1.6, 2.5)
NEEDLE_HERO = snowy("Nadeln Baum", (0.012, 0.06, 0.03), (0.06, 0.17, 0.06), 1.25, 1.7, 2.5)
BARK = snowy("Rinde", (0.03, 0.017, 0.014), (0.2, 0.105, 0.07), 1.0, 1.3, 2.2, bump=0.9, stretch=(3.5, 3.5, 0.7))
IRON = plain("Eisen", (0.03, 0.022, 0.02), 0.45, 0.8)
RED = plain("Kugel rot", (0.5, 0.012, 0.03), 0.18, 0.35)
GOLD = plain("Kugel gold", (0.85, 0.47, 0.13), 0.2, 0.9)


# ---------------------------------------------------------------- Netze
class Mesh:
    def __init__(self):
        self.v, self.f, self.m, self.count = [], [], [], 0

    def add(self, verts, faces, mat=0):
        self.v.append(np.asarray(verts, float).reshape(-1, 3))
        faces = np.asarray(faces, int)
        self.f.extend((faces + self.count).tolist())
        self.m.extend([mat] * len(faces))
        self.count += len(self.v[-1])

    def build(self, name, mats, smooth_mats=()):
        me = bpy.data.meshes.new(name)
        me.from_pydata(np.concatenate(self.v).tolist(), [], self.f)
        for mat in mats:
            me.materials.append(mat)
        me.polygons.foreach_set("material_index", self.m)
        me.polygons.foreach_set("use_smooth", [i in smooth_mats for i in self.m])
        me.update()
        return me


def place(me, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, parent=None):
    ob = bpy.data.objects.new(me.name if me else "Leer", me)
    ob.location, ob.rotation_euler = loc, rot
    ob.scale = scale if isinstance(scale, tuple) else (scale,) * 3
    ob.parent = parent
    scene.collection.objects.link(ob)
    return ob


def fir(height, whorls, per_whorl, twigs, needles, snow, trunk=True, seed=0, tips=None):
    """Tanne aus Ästen, Zweigen und einzelnen Nadeln. Ohne Nadeln wird jeder Zweig ein breites Blatt."""
    r = np.random.default_rng(seed)
    out = Mesh()
    base = 0.09 * height
    for w in range(whorls):
        t = w / (whorls - 1)
        z0 = base + (height * 0.97 - base) * t ** 0.92
        reach = height * 0.31 * (1 - t) ** 0.85 + 0.035 * height
        n = max(4, round(per_whorl * (1 - 0.45 * t)))
        for k in range(n):
            a = 2 * math.pi * (k + r.uniform(-0.3, 0.3)) / n + w * 2.4
            length = reach * r.uniform(0.78, 1.12)
            up = 0.75 * t - 0.12 + r.uniform(-0.06, 0.06)
            droop = 0.42 * (1 - t) + 0.05
            fwd, side = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])

            def axis(s):
                s = np.asarray(s, float)[..., None]
                return s * length * fwd + np.array([0, 0, 1]) * (z0 + length * (up * s - droop * s ** 2 + 0.22 * s ** 4))

            if tips is not None:
                tips.append((axis(0.97), t, a))
            s = np.linspace(0.12, 1, twigs)
            for sign in (-1, 1):
                start = axis(s)
                tl = length * (0.42 * (1 - s) ** 0.8 + 0.09) * r.uniform(0.75, 1.2, twigs)
                direction = fwd * 0.72 + side * sign * 0.7 + np.array([0, 0, -0.16])
                dirs = direction + r.normal(0, 0.09, (twigs, 3))
                end = start + dirs * tl[:, None]
                if needles:
                    u = np.linspace(0.02, 1, needles)
                    p = (start[:, None] + (end - start)[:, None] * u[None, :, None]).reshape(-1, 3)
                    d = np.repeat(dirs, needles, 0)
                    d /= np.linalg.norm(d, axis=1)[:, None]
                    spread = r.normal(0, 1, p.shape)
                    spread -= (spread * d).sum(1)[:, None] * d
                    spread /= np.linalg.norm(spread, axis=1)[:, None]
                    nl = 0.017 * height * r.uniform(0.7, 1.2, len(p))[:, None]
                    wide = np.cross(d, spread) * 0.0022 * height
                    q = np.stack([p - wide, p + wide, p + (d * 0.75 + spread * 0.7) * nl], 1).reshape(-1, 3)
                    out.add(q, np.arange(len(q)).reshape(-1, 3))
                else:
                    wd = fwd * 0.05 * length + np.array([0, 0, 0.012 * height])
                    q = np.stack([start - wd, start + wd, end], 1).reshape(-1, 3)
                    out.add(q, np.arange(len(q)).reshape(-1, 3))
            if snow and r.random() < snow:
                rows, cols = (7, 5) if needles else (4, 3)
                s = np.linspace(r.uniform(0.2, 0.4), 0.99, rows)
                c = np.linspace(-1, 1, cols)
                width = length * (0.3 * (1 - s) ** 0.7 + 0.05) * r.uniform(0.6, 1.25, rows)
                g = axis(s)[:, None] + side * (c[None, :] * width[:, None])[..., None]
                g = g + r.normal(0, 0.006 * height, g.shape)
                g[..., 2] += 0.02 * height * (1 - c[None, :] ** 2) - 0.006 * height * np.abs(c)[None, :]
                idx = np.arange(rows * cols).reshape(rows, cols)
                out.add(g, np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4), 1)
    if trunk:
        tube(out, [(0, 0, -0.5), (0, 0, height * 0.5), (0, 0, height)], [0.022 * height, 0.012 * height, 0.002 * height], 8, 2)
    return out


def tube(out, points, radii, sides, mat=0, ridges=0.0, flare=0.0, seed=0.0, steps=1):
    """Rohr entlang eines Pfads. Mit ridges bekommt es Wülste, mit flare Wurzelansätze am Anfang."""
    pts, rad = np.asarray(points, float), np.asarray(radii, float)
    if steps > 1:  # Catmull-Rom
        ext = np.vstack([2 * pts[0] - pts[1], pts, 2 * pts[-1] - pts[-2]])
        new, nr = [], []
        for i in range(len(pts) - 1):
            p0, p1, p2, p3 = ext[i:i + 4]
            for u in np.linspace(0, 1, steps, endpoint=False):
                new.append(0.5 * (2 * p1 + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u ** 2 + (3 * p1 - p0 - 3 * p2 + p3) * u ** 3))
                nr.append(rad[i] + (rad[i + 1] - rad[i]) * u)
        pts, rad = np.array(new + [pts[-1]]), np.array(nr + [rad[-1]])
    tangent = np.gradient(pts, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1)[:, None]
    ref = np.array([1.0, 0.0, 0.0]) if abs(tangent[0][0]) < 0.8 else np.array([0.0, 1.0, 0.0])
    th = np.linspace(0, 2 * math.pi, sides, endpoint=False)
    rings, travelled = [], 0.0
    for i, (p, r_) in enumerate(zip(pts, rad)):
        u = ref - tangent[i] * (ref @ tangent[i])
        u /= np.linalg.norm(u)
        v = np.cross(tangent[i], u)
        ref = u
        if i:
            travelled += np.linalg.norm(p - pts[i - 1])
        f = np.ones(sides)
        if ridges:
            tw = travelled * 0.45 + seed
            f += ridges * (0.5 * np.sin(5 * th + tw * 1.3) + 0.35 * np.sin(9 * th - tw * 1.1 + 1) + 0.28 * np.abs(np.sin(8.5 * th + tw * 2)) )
            f += ridges * 0.8 * np.array([noise.noise(Vector((math.cos(x) * 1.6, math.sin(x) * 1.6, travelled * 0.8 + seed))) for x in th])
        if flare:
            f += flare * math.exp(-travelled * 1.15) * (0.45 + 0.9 * np.maximum(0, np.sin(3.5 * th + seed)) ** 2)
        rings.append(p + (np.cos(th) * f * r_)[:, None] * u + (np.sin(th) * f * r_)[:, None] * v)
    idx = np.arange(len(pts) * sides).reshape(len(pts), sides)
    nxt = np.roll(idx, -1, 1)
    out.add(np.array(rings), np.stack([idx[:-1], nxt[:-1], nxt[1:], idx[1:]], -1).reshape(-1, 4), mat)


def ball(out, center, radius, mat=0, seg=10):
    u = np.linspace(0, math.pi, seg // 2 + 2)
    v = np.linspace(0, 2 * math.pi, seg, endpoint=False)
    g = np.stack([np.outer(np.sin(u), np.cos(v)), np.outer(np.sin(u), np.sin(v)), np.outer(np.cos(u), np.ones(seg))], -1)
    idx = np.arange(len(u) * seg).reshape(len(u), seg)
    nxt = np.roll(idx, -1, 1)
    out.add(g * np.asarray(radius) + np.asarray(center), np.stack([idx[:-1], idx[1:], nxt[1:], nxt[:-1]], -1).reshape(-1, 4), mat)


def spline(keys, t):
    """Weicher Pfad durch (Zeit, Position)."""
    ts = [k[0] for k in keys]
    i = min(max(np.searchsorted(ts, t, "right") - 1, 0), len(keys) - 2)
    p = [np.array(k[1], float) for k in keys]
    slope = lambda j: np.zeros(3) if j == len(keys) - 1 else (p[1] - p[0]) / (ts[1] - ts[0]) if j == 0 else (p[j + 1] - p[j - 1]) / (ts[j + 1] - ts[j - 1])
    h = ts[i + 1] - ts[i]
    u = (t - ts[i]) / h
    return (2 * u ** 3 - 3 * u ** 2 + 1) * p[i] + (u ** 3 - 2 * u ** 2 + u) * h * slope(i) + (3 * u ** 2 - 2 * u ** 3) * p[i + 1] + (u ** 3 - u ** 2) * h * slope(i + 1)


def key(target, path, frame, index=-1):
    target.keyframe_insert(path, frame=frame, index=index)


def lamp(loc, energy, color=(1, 0.56, 0.22), radius=0.12, reach=0):
    data = bpy.data.lights.new("Licht", "POINT")
    data.energy, data.color, data.shadow_soft_size = energy, color, radius
    if reach:
        data.use_custom_distance, data.cutoff_distance = True, reach
    ob = bpy.data.objects.new("Licht", data)
    ob.location = loc
    scene.collection.objects.link(ob)
    return ob


# ---------------------------------------------------------------- Weihnachtsbaum
TREE_H = 5.0


def glow_material(name, color, strength):
    """Leuchtkraft folgt dem Attribut "an" (Einschaltzeitpunkt) und dem Knoten "Zeit"."""
    mat, n, l, bsdf = material(name)
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Emission Color"].default_value = (*color, 1)
    attr = n.new("ShaderNodeAttribute")
    attr.attribute_name = "an"
    time = n.new("ShaderNodeValue")
    time.name = "Zeit"
    phase = n.new("ShaderNodeValue")
    phase.name = "Phase"
    rise = n.new("ShaderNodeMapRange")
    rise.interpolation_type = "SMOOTHSTEP"
    sub = n.new("ShaderNodeMath")
    sub.operation = "SUBTRACT"
    l.new(time.outputs[0], sub.inputs[0])
    l.new(attr.outputs["Fac"], sub.inputs[1])
    l.new(sub.outputs[0], rise.inputs[0])
    rise.inputs["From Max"].default_value = 0.12
    rise.inputs["To Max"].default_value = strength
    # Flackern: Sinus mit zufälligem Versatz, eine ganze Zahl von Perioden je Schleife
    ang = n.new("ShaderNodeMath")
    ang.operation = "MULTIPLY_ADD"
    ang.inputs[1].default_value = 977.0
    l.new(attr.outputs["Fac"], ang.inputs[0])
    l.new(phase.outputs[0], ang.inputs[2])
    sin = n.new("ShaderNodeMath")
    sin.operation = "SINE"
    l.new(ang.outputs[0], sin.inputs[0])
    amp = n.new("ShaderNodeMath")
    amp.operation = "MULTIPLY_ADD"
    amp.inputs[1].default_value, amp.inputs[2].default_value = 0.28, 0.8
    l.new(sin.outputs[0], amp.inputs[0])
    mul = n.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    l.new(rise.outputs[0], mul.inputs[0])
    l.new(amp.outputs[0], mul.inputs[1])
    l.new(mul.outputs[0], bsdf.inputs["Emission Strength"])
    return mat


LIGHT = glow_material("Lichter", (1.0, 0.58, 0.2), 34)
STAR_LIGHT = glow_material("Strohstern", (1.0, 0.72, 0.36), 9)


def christmas_tree(rng, loc=(0, 0, 0), scale=1.0, third=None):
    """Geschmückter Baum mit Lichtern, die nacheinander angehen. Mit third bekommt ein Teil der Kugeln eine dritte Farbe.

    Liefert die Lampen als (Lampe, volle Stärke, Einschaltzeitpunkt, Phase).
    """
    at = lambda p: tuple(np.asarray(loc, float) + scale * np.asarray(p, float))
    tips = []
    tree_mesh = fir(TREE_H, 26, 15, 24, 26, 0.16, seed=77, tips=tips).build("Weihnachtsbaum", [NEEDLE_HERO, SNOW, BARK], (1, 2))
    place(tree_mesh, at((0, 0, 0.0)), scale=scale)

    lights, on_times, deco = Mesh(), [], Mesh()
    order = rng.permutation(len(tips))
    for j, i in enumerate(order):
        p, t, a = tips[i]
        if t > 0.96:
            continue
        if j % 5 < 3:
            before = lights.count
            ball(lights, p + np.array([0, 0, 0.03]), 0.025, 0, 6)
            on_times += [0.05 + 0.8 * t + rng.uniform(0, 0.06)] * (lights.count - before)
        elif j % 5 == 3:
            size = 0.085 * (1 - 0.45 * t) * rng.uniform(0.8, 1.15)
            color = 0 if rng.random() < 0.62 else 1
            if third and j % 15 < 5:
                color = 2
            ball(deco, p + np.array([0, 0, -size - 0.03]), size, color, 18)
            ball(deco, p + np.array([0, 0, -0.02]), 0.014, 1, 6)
    for i in rng.permutation(len(tips))[:210]:
        p, t, a = tips[i]
        q = np.array([p[0] * 0.8, p[1] * 0.8, p[2] + 0.1])
        before = lights.count
        ball(lights, q, 0.019, 0, 6)
        on_times += [0.05 + 0.8 * t + rng.uniform(0, 0.06)] * (lights.count - before)
    tip_xyz = np.array([p for p, _, _ in tips])
    beads = np.linspace(0, 1, 760)
    for u in beads:
        a, z = u * 2 * math.pi * 6.5, 0.75 + u ** 0.95 * 3.95
        near = np.argsort(np.abs(tip_xyz[:, 2] - z))[:26]
        radius = np.hypot(tip_xyz[near, 0], tip_xyz[near, 1]).mean() * 1.0 + 0.02
        sag = 0.1 * abs(math.sin(a * 2.5)) * (1 - 0.6 * u)
        ball(deco, (math.cos(a) * radius, math.sin(a) * radius, z - sag), 0.021 * (1 - 0.3 * u), 1, 6)
    lm = lights.build("Lichter", [LIGHT], (0,))
    lm.attributes.new("an", "FLOAT", "POINT").data.foreach_set("value", on_times)
    place(lm, at((0, 0, 0)), scale=scale)
    place(deco.build("Kugeln", [RED, GOLD] + ([third] if third else []), (0, 1, 2)), at((0, 0, 0)), scale=scale)

    star = Mesh()
    for k in range(8):
        a = k * math.pi / 8
        ln = 0.34 if k % 2 == 0 else 0.23
        d = np.array([math.sin(a), 0, math.cos(a)]) * ln
        tube(star, [-d, d], [0.012, 0.012], 6)
    for k in range(8):
        a, b = k * math.pi / 4, (k + 1) * math.pi / 4
        pt = lambda x, rad: np.array([math.sin(x), 0, math.cos(x)]) * rad
        tube(star, [pt(a, 0.17), pt((a + b) / 2, 0.11)], [0.008] * 2, 5)
        tube(star, [pt((a + b) / 2, 0.11), pt(b, 0.17)], [0.008] * 2, 5)
    sm = star.build("Strohstern", [STAR_LIGHT], (0,))
    sm.attributes.new("an", "FLOAT", "POINT").data.foreach_set("value", [0.95] * star.count)
    place(sm, at((0, -0.05, TREE_H + 0.22)), scale=scale)

    lamps, power = [], scale * scale
    for z, d, e in ((0.7, 2.1, 52), (1.8, 1.75, 42), (3.0, 1.3, 28)):
        for k in range(3):
            a = -math.pi / 2 + (k - 1) * 1.15
            lamps.append((lamp(at((math.cos(a) * d, math.sin(a) * d, z)), 0, radius=0.35 * scale), e * power, 0.05 + 0.16 * z, k * 2.1 + z))
    lamps.append((lamp(at((0, -0.35, TREE_H + 0.25)), 0, (1, 0.7, 0.36), 0.2 * scale), 55 * power, 0.95, 0.4))
    lamps.append((lamp(at((0, 1.9, 2.0)), 0, radius=0.5 * scale), 90 * power, 0.4, 1.0))
    return lamps


def animate_tree(f, lit, phase, lamps):
    """lit läuft von 0 bis 1, während die Lichter angehen. phase ist der Winkel innerhalb der Schleife."""
    for mat in (LIGHT, STAR_LIGHT):
        n = mat.node_tree.nodes
        n["Zeit"].outputs[0].default_value = min(max(lit, -0.1), 1.3) if f < FILM else 1.3
        n["Phase"].outputs[0].default_value = phase * 3
        key(n["Zeit"].outputs[0], "default_value", f), key(n["Phase"].outputs[0], "default_value", f)
    for light, energy, on, ph in lamps:
        light.data.energy = energy * float(smooth(on, on + 0.2, lit)) * (1 + 0.07 * math.sin(phase * 2 + ph) + 0.04 * math.sin(phase * 5 + ph * 3))
        key(light.data, "energy", f)


# ---------------------------------------------------------------- Laternen
FLAME = plain("Flamme", (1.0, 0.55, 0.18), 1, 0, 30)
GLASS = plain("Laternenglas", (1.0, 0.42, 0.1), 0.3, 0, 7)


def _lantern():
    lantern = Mesh()
    for z, r0, r1 in ((0.0, 0.13, 0.13), (0.34, 0.15, 0.15), (0.37, 0.14, 0.05), (0.45, 0.05, 0.05)):
        tube(lantern, [(0, 0, z), (0, 0, z + 0.035)], [r0, r1 if z > 0.36 else r0], 12)
        ball(lantern, (0, 0, z + 0.02), (r0, r0, 0.012), 0, 12)
    for k in range(4):
        a = k * math.pi / 2 + 0.4
        x, y = math.cos(a) * 0.115, math.sin(a) * 0.115
        tube(lantern, [(x, y, 0.02), (x, y, 0.36)], [0.009] * 2, 5)
    ball(lantern, (0, 0, 0.19), (0.075, 0.075, 0.13), 2, 12)
    ball(lantern, (0, 0, 0.17), (0.03, 0.03, 0.065), 1, 8)
    ring = [(math.sin(t) * 0.08, 0, 0.55 - math.cos(t) * 0.08) for t in np.linspace(0, 2 * math.pi, 13)]
    tube(lantern, ring, [0.008] * 13, 5)
    return lantern.build("Laterne", [IRON, FLAME, GLASS], (1, 2))


lantern_mesh = _lantern()
swinging, lantern_lamps = [], []


def hang(x, y, top, drop, energy, scale=1.0):
    """Laterne an einer Schnur, die leicht schwingt."""
    pivot = place(None, (x, y, top))
    cord = Mesh()
    tube(cord, [(0, 0, 0), (0, 0, -drop)], [0.006] * 2, 4)
    place(cord.build("Schnur", [IRON]), parent=pivot)
    place(lantern_mesh, (0, 0, -drop - 0.62 * scale), scale=scale, parent=pivot).visible_shadow = False
    light = lamp((0, 0, -drop - 0.42 * scale), energy)
    light.parent = pivot
    swinging.append(pivot)
    lantern_lamps.append((light, energy))


def stand(x, y, z, scale=1.0, energy=48):
    """Laterne, die im Schnee steht."""
    place(lantern_mesh, (x, y, z - 0.02), (0, 0, x), scale).visible_shadow = False
    lantern_lamps.append((lamp((x, y, z + 0.22 * scale), energy), energy))


def animate_lanterns(f, phase):
    for i, (light, energy) in enumerate(lantern_lamps):
        light.data.energy = energy * (1 + 0.13 * math.sin(phase * 3 + i * 1.7) + 0.08 * math.sin(phase * 7 + i))
        key(light.data, "energy", f)
    for i, pivot in enumerate(swinging):
        pivot.rotation_euler = (0.02 * math.sin(phase + i), 0.045 * math.sin(phase + i * 1.9), 0)
        key(pivot, "rotation_euler", f)


# ---------------------------------------------------------------- Fuchs und Hase, von hinten, unter einem Schal
def felt(name, blobs, voxel=0.022, loc=(0, 0, 0), rot=(0, 0, 0)):
    """Weiche Filzfigur: Ellipsoide verschmelzen, jede Stelle bekommt die Farbe des nächsten Teils."""
    raw = Mesh()
    for c, r_, _, *tilt in blobs:
        part = Mesh()
        ball(part, (0, 0, 0), r_, 0, 28)
        m = np.array(Matrix.Rotation(tilt[0], 3, tilt[1])) if tilt else np.eye(3)
        raw.add(part.v[0] @ m.T + np.array(c), part.f)
    ob = place(raw.build(name, [], ()), loc, rot)
    remesh = ob.modifiers.new("r", "REMESH")
    remesh.mode, remesh.voxel_size, remesh.use_smooth_shade = "VOXEL", voxel, True
    soft = ob.modifiers.new("s", "SMOOTH")
    soft.factor, soft.iterations = 0.6, 9
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    ob.modifiers.clear()
    ob.data = me
    co = np.array([v.co for v in me.vertices])
    dist = []
    for c, r_, _, *tilt in blobs:
        m = np.array(Matrix.Rotation(tilt[0], 3, tilt[1])) if tilt else np.eye(3)
        dist.append(np.linalg.norm(((co - np.array(c)) @ m) / np.broadcast_to(r_, 3), axis=1))
    weight = np.exp(-14 * np.array(dist))
    weight /= weight.sum(0)
    cols = np.ones((len(co), 4))
    cols[:, :3] = weight.T @ np.array([b[2] for b in blobs])
    me.color_attributes.new("Farbe", "FLOAT_COLOR", "POINT").data.foreach_set("color", cols.ravel())
    me.materials.append(FELT)
    return ob


def _felt_material():
    mat, n, l, bsdf = material("Filz")
    ca = n.new("ShaderNodeAttribute")
    ca.attribute_name = "Farbe"
    l.new(ca.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.95
    bsdf.inputs["Sheen Weight"].default_value = 0.7
    fz = n.new("ShaderNodeTexNoise")
    fz.inputs["Scale"].default_value, fz.inputs["Detail"].default_value = 60, 4
    fb = n.new("ShaderNodeBump")
    fb.inputs["Strength"].default_value, fb.inputs["Distance"].default_value = 0.5, 0.02
    l.new(fz.outputs["Fac"], fb.inputs["Height"])
    l.new(fb.outputs[0], bsdf.inputs["Normal"])
    return mat


FELT = _felt_material()
OR, CR, BK = (0.62, 0.17, 0.035), (0.86, 0.74, 0.6), (0.05, 0.025, 0.03)
BR, LB = (0.3, 0.2, 0.15), (0.62, 0.5, 0.42)
SCARF = plain("Schal", (0.42, 0.012, 0.03), 0.95, sheen=0.6)
FOX_X, HARE_X = -0.36, 0.24  # Abstand der beiden von der Mitte des Paars


def fox_and_hare(x, y, z):
    """Setzt das Paar mit Blick nach +y hin. Liefert die beweglichen Teile für animate_pair."""
    FX, FY, HX, HY, gz = x + FOX_X, y, x + HARE_X, y, z
    felt("Fuchs", [
        ((0, 0, 0.3), (0.33, 0.34, 0.34), OR), ((0, 0.04, 0.6), (0.24, 0.24, 0.34), OR), ((0.02, 0.1, 0.82), (0.17, 0.17, 0.2), OR),
        ((-0.25, 0.1, 0.16), (0.16, 0.26, 0.17), OR), ((0.25, 0.1, 0.16), (0.16, 0.26, 0.17), OR),
        ((-0.12, 0.3, 0.2), (0.07, 0.08, 0.26), BK), ((0.12, 0.3, 0.2), (0.07, 0.08, 0.26), BK),
    ], loc=(FX, FY, gz))
    fox_head = felt("Fuchskopf", [
        ((0, 0, 0.12), (0.235, 0.2, 0.19), OR), ((0.17, 0.05, 0.05), (0.11, 0.11, 0.1), CR), ((-0.17, 0.05, 0.05), (0.11, 0.11, 0.1), CR),
        ((0, 0.2, 0.05), (0.09, 0.17, 0.075), OR), ((0, 0.24, 0.02), (0.07, 0.14, 0.05), CR), ((0, 0.37, 0.05), (0.03, 0.03, 0.03), BK),
        ((-0.145, -0.01, 0.31), (0.075, 0.04, 0.15), OR, 0.22, "Y"), ((0.145, -0.01, 0.31), (0.075, 0.04, 0.15), OR, -0.22, "Y"),
        ((-0.18, -0.01, 0.42), (0.03, 0.028, 0.055), BK, 0.22, "Y"), ((0.18, -0.01, 0.42), (0.03, 0.028, 0.055), BK, -0.22, "Y"),
    ], 0.016, (FX + 0.03, FY + 0.1, gz + 0.9))
    TAIL = np.array([(0.0, 0.0, 0.0, 0.09), (-0.12, -0.05, 0.0, 0.125), (-0.26, -0.07, 0.02, 0.155), (-0.41, -0.05, 0.05, 0.165),
                     (-0.55, 0.0, 0.1, 0.15), (-0.66, 0.06, 0.17, 0.125), (-0.73, 0.11, 0.25, 0.085), (-0.77, 0.14, 0.33, 0.045)])
    tail = felt("Fuchsschwanz", [
        (tuple(q[:3]), float(q[3]), OR if u < 4.7 else CR)
        for u in np.linspace(0, 7, 40) for q in [[np.interp(u, range(8), TAIL[:, c]) for c in range(4)]]
    ], loc=(FX - 0.12, FY - 0.27, gz + 0.15))
    felt("Hase", [
        ((0, 0, 0.24), (0.26, 0.28, 0.27), BR), ((0, 0.04, 0.46), (0.19, 0.19, 0.25), BR), ((-0.01, 0.08, 0.62), (0.135, 0.135, 0.15), BR),
        ((-0.2, 0.08, 0.13), (0.13, 0.23, 0.14), BR), ((0.2, 0.08, 0.13), (0.13, 0.23, 0.14), BR), ((0, -0.29, 0.15), (0.1, 0.09, 0.1), CR),
    ], loc=(HX, HY, gz))
    hare_head = felt("Hasenkopf", [
        ((0, 0, 0.11), (0.17, 0.175, 0.165), BR), ((0, 0.13, 0.06), (0.1, 0.1, 0.08), LB), ((0.09, 0.07, 0.05), (0.085, 0.09, 0.08), LB), ((-0.09, 0.07, 0.05), (0.085, 0.09, 0.08), LB),
    ], 0.015, (HX - 0.02, HY + 0.08, gz + 0.68))
    ears = [felt("Ohr", [((0, 0, 0.17), (0.058, 0.034, 0.2), BR), ((0, 0, 0.3), (0.04, 0.026, 0.1), BR)], 0.012) for _ in range(2)]
    for ear, sx in zip(ears, (-1, 1)):
        ear.parent, ear.location = hare_head, (sx * 0.07, -0.02, 0.22)

    wool = Mesh()
    for lift, r_ in ((0.0, 0.075), (0.075, 0.065)):
        loop = []
        for t in np.linspace(0, 2 * math.pi, 41):
            px = math.cos(t) * 0.5 - 0.06
            pz = 0.8 - 0.22 * smooth(-0.5, 0.45, px) + lift
            pinch = 1 - 0.45 * math.exp(-((px + 0.03) / 0.13) ** 2)
            loop.append((px, 0.09 + math.sin(t) * 0.235 * pinch, pz - 0.05 * math.exp(-((px + 0.03) / 0.16) ** 2)))
        tube(wool, loop, [r_] * 41, 14, ridges=0.12, seed=lift * 30)
    tube(wool, [(0.0, -0.1, 0.72), (0.02, -0.235, 0.62), (0.03, -0.27, 0.45), (0.02, -0.29, 0.27)], [0.05, 0.065, 0.07, 0.075], 14, ridges=0.12, steps=5)
    place(wool.build("Schal", [SCARF], (0,)), (x, y, z))
    return fox_head, hare_head, tail, ears


def animate_pair(pair, f, lit, phase):
    """Die beiden lehnen sich aneinander, wenn der Baum leuchtet."""
    fox_head, hare_head, tail, ears = pair
    lean = float(smooth(0.35, 1.0, lit))
    breath = math.sin(phase)
    fox_head.rotation_euler = (0.12 + 0.05 * lean, 0.05 + 0.2 * lean + 0.012 * breath, -0.55 + 0.3 * lean)
    hare_head.rotation_euler = (0.16 + 0.1 * lean, -0.03 - 0.2 * lean + 0.012 * breath, 0.5 - 0.35 * lean)
    tail.rotation_euler = (0, 0.05 * breath, 0.1 * breath)
    twitch = math.exp(-(((f - FILM) % LOOP - 70) / 4) ** 2) if f >= FILM else 0
    ears[0].rotation_euler, ears[1].rotation_euler = (0.1, -0.14, 0), (0.1 + 0.25 * twitch, 0.2 + 0.2 * twitch, 0)
    for ob in (fox_head, hare_head, tail, *ears):
        key(ob, "rotation_euler", f)


# ---------------------------------------------------------------- Kamera und Ausgabe
def camera():
    cam_data = bpy.data.cameras.new("Kamera")
    cam = bpy.data.objects.new("Kamera", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam_data.clip_end, cam_data.clip_start = 1200, 0.05
    cam_data.sensor_fit = "VERTICAL"
    cam_data.sensor_height = 24
    return cam, cam_data


def render(exposure=0.55, fog_end=420):
    """Stellt EEVEE ein und rendert die gewünschten Bilder als FORMAT_0000.png."""
    scene.render.engine = "BLENDER_EEVEE"
    ee = scene.eevee
    ee.taa_render_samples = opt.samples
    ee.volumetric_tile_size = "4"
    ee.volumetric_samples = 128
    ee.volumetric_end = fog_end
    ee.volumetric_start = 0.3
    ee.volumetric_sample_distribution = 0.75
    ee.use_volume_custom_range = True
    ee.use_volumetric_shadows = True
    ee.volumetric_shadow_samples = 64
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
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - High Contrast"
    scene.view_settings.exposure = exposure
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.compression = 15

    comp = bpy.data.node_groups.new("Schein", "CompositorNodeTree")
    scene.compositing_node_group = comp
    comp.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    layers, glare, cout = comp.nodes.new("CompositorNodeRLayers"), comp.nodes.new("CompositorNodeGlare"), comp.nodes.new("NodeGroupOutput")
    glare.inputs["Type"].default_value = "Bloom"
    glare.inputs["Threshold"].default_value = 1.1
    glare.inputs["Strength"].default_value = 0.55
    glare.inputs["Size"].default_value = 0.55
    comp.links.new(layers.outputs["Image"], glare.inputs["Image"])
    comp.links.new(glare.outputs["Image"], cout.inputs[0])

    frames = [int(x) for x in opt.frames.split(",")] if opt.frames else range(opt.range[0], opt.range[1] + 1)
    for f in frames:
        scene.frame_set(f)
        scene.render.filepath = f"{opt.out}/{opt.format}_{f:04d}.png"
        bpy.ops.render.render(write_still=True)

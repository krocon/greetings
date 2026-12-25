"""Baut und rendert den Kartenfilm "Winterwald": Flug über den Wald zu einer Lichtung mit Fuchs und Hase.

Aufruf und Bausteine siehe bausteine.py.
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bausteine import *  # noqa: E402,F403  bringt auch bpy, math, np und Vector mit

rng = np.random.default_rng(24)
random.seed(24)

FROST = plain("Raureif", (0.7, 0.8, 0.93), 0.6)


# ---------------------------------------------------------------- Gelände
def ground(x, y):
    """Höhe des Schnees: ein Tal entlang der Flugbahn, Hügel links, rechts und hinten."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    valley = 26 * smooth(18, 130, np.abs(x + 9 * np.sin(y * 0.03))) * smooth(-10, -70, y) + 30 * smooth(22, 150, np.abs(x)) * smooth(-90, 60, y)
    far = 34 * smooth(70, 260, y)
    waves = 1.6 * np.sin(x * 0.09 + 1) * np.sin(y * 0.07) + 0.5 * np.sin(x * 0.31) * np.cos(y * 0.27)
    calm = smooth(7, 24, np.hypot(x, y + 3)) * (0.25 + 0.75 * smooth(3, 14, np.abs(x)))
    small = 0.07 * np.sin(x * 1.7 + 0.4 * y) * np.sin(y * 1.3 + 1) + 0.03 * np.sin(x * 4.1) * np.sin(y * 3.7)
    return (valley + far + waves) * calm + small


gx = np.sign(np.linspace(-1, 1, 260)) * np.abs(np.linspace(-1, 1, 260)) ** 1.8 * 330
gy = np.concatenate([np.linspace(-330, -30, 120), np.linspace(-29.8, 14, 200), np.linspace(15, 520, 110)])
X, Y = np.meshgrid(gx, gy)
terrain = Mesh()
idx = np.arange(X.size).reshape(X.shape)
terrain.add(np.stack([X, Y, ground(X, Y)], -1), np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4))
place(terrain.build("Boden", [SNOW], (0,)))

# ---------------------------------------------------------------- Wald
far_firs = [fir(10, 15, 9, 7, 0, 0.75, seed=i).build(f"Tanne fern {i}", [NEEDLE, SNOW, BARK], (1, 2)) for i in range(4)]
near_firs = [fir(10, 24, 11, 13, 9, 0.8, seed=20 + i).build(f"Tanne nah {i}", [NEEDLE, SNOW, BARK], (1, 2)) for i in range(4)]


# ---------------------------------------------------------------- Kamerapfad
tall = opt.format == "tall"
END = Vector((0.0, -12.6, 1.75)) if tall else Vector((0.4, -10.4, 1.7))
AIM_END = Vector((0.0, 0.0, 4.15)) if tall else Vector((2.0, 0.0, 2.75))
LENS = 26 if tall else 27
# Zeit (0 bis 1), Position. Erst weit oben, dann hinab in die Schneise, zuletzt durch das Tor der Eichen.
KEYS = [(0.0, (-7, -178, 43)), (0.2, (-10, -138, 36)), (0.42, (-8.0, -94, 21)), (0.58, (-5.0, -62, 7.5)), (0.7, (-3.0, -43, 3.2)),
        (0.84, (-1.0, -24.5, 2.1)), (1.0, tuple(END))]
FLIGHT = 262


PATH = np.array([spline(KEYS, t) for t in np.linspace(0, 1, 400)])


def path_x(y):
    return np.interp(y, PATH[:, 1], PATH[:, 0])


def blocks_camera(x, y, size):
    """Ragt eine Tanne dieser Größe in die Flugbahn?"""
    top = float(ground(x, y)) + 12.5 * size
    near = np.hypot(PATH[:, 0] - x, PATH[:, 1] - y) < 3.4 * size + 0.9
    return bool(np.any(near & (PATH[:, 2] < top + 1.2)))


spots, cells = [], {}
for _ in range(60000):
    x, y = rng.uniform(-210, 210), rng.uniform(-260, 330)
    d = math.hypot(x, y)
    size = rng.uniform(0.75, 1.55) * (1.0 if rng.random() > 0.2 else 0.5)
    if d < 8 + 3.4 * size or blocks_camera(x, y, size):
        continue
    gap = 2.7 if d < 70 else 3.7 if y < 90 else 5.5
    if abs(x) > 120 and rng.random() < 0.5:
        continue
    c = (int(x // 6), int(y // 6))
    if any(math.hypot(x - a, y - b) < gap for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b in cells.get((c[0] + i, c[1] + j), [])):
        continue
    cells.setdefault(c, []).append((x, y))
    spots.append((x, y, size))
for x, y, size in spots:
    close = abs(x - path_x(y)) < 13 and -85 < y < 26
    place(random.choice(near_firs if close else far_firs), (x, y, float(ground(x, y)) - 0.25),
          (rng.normal(0, 0.025), rng.normal(0, 0.025), rng.uniform(0, 6.28)), (size * 0.92, size * 0.92, size * rng.uniform(0.95, 1.25)))
print("Tannen:", len(spots))

# Jungwuchs am Rand der Lichtung
for _ in range(46):
    a, d = rng.uniform(0, 2 * math.pi), rng.uniform(5.2, 10)
    x, y = math.cos(a) * d, math.sin(a) * d
    if y < -2 and abs(x) < 4.6 or x > 0 and y < 0:
        continue
    place(random.choice(near_firs), (x, y, float(ground(x, y)) - 0.05), (0, 0, rng.uniform(0, 6.28)), rng.uniform(0.07, 0.24))


# ---------------------------------------------------------------- Alte Eichen, die ein Tor bilden
def oak(name, trunk, radii, limbs, seed):
    r = np.random.default_rng(seed)
    out = Mesh()
    tube(out, trunk, radii, 72, 0, ridges=0.2, flare=1.0, seed=seed, steps=10)

    def grow(start, direction, length, radius, depth):
        pts, p, d = [np.array(start)], np.array(start, float), np.array(direction, float)
        for _ in range(5):
            d = d + r.normal(0, 0.27, 3) + np.array([0, 0, 0.05])
            d /= np.linalg.norm(d)
            p = p + d * length / 5
            pts.append(p)
        tube(out, pts, np.linspace(radius, radius * 0.35, 6), 14 if depth > 1 else 5, 0 if depth > 0 else 1, ridges=0.12 if depth > 1 else 0, seed=seed, steps=4 if depth > 1 else 1)
        if depth == 0:
            return
        for i in range(2, 6):
            for _ in range(2 if depth > 1 else 3):
                nd = d + r.normal(0, 0.75, 3)
                grow(pts[i], nd / np.linalg.norm(nd), length * r.uniform(0.4, 0.62), radius * 0.42, depth - 1)

    for pts, rad in limbs:
        tube(out, pts, rad, 36, 0, ridges=0.17, seed=seed + 3, steps=9)
        for i in range(1, len(pts)):
            for _ in range(3):
                d = r.normal(0, 0.6, 3) + np.array([0, 0, 0.35]) + (np.array(pts[i]) - np.array(pts[i - 1])) * 0.35
                grow(pts[i], d / np.linalg.norm(d), r.uniform(1.0, 1.9), rad[i] * 0.45, 2)
    return place(out.build(name, [BARK, FROST], (0, 1)))


oak("Eiche links",
    [(-5.6, -1.6, -0.3), (-5.45, -1.6, 1.4), (-5.75, -1.5, 3.4), (-5.6, -1.4, 5.6), (-6.3, -1.2, 8.4), (-6.0, -1.0, 11), (-6.5, -0.8, 13.5)],
    [1.02, 0.86, 0.82, 0.8, 0.5, 0.26, 0.04],
    [([(-5.5, -1.6, 4.2), (-4.3, -1.9, 4.75), (-3.2, -2.0, 4.7), (-2.3, -1.8, 5.5), (-1.0, -1.7, 6.3), (0.3, -1.6, 6.5)], [0.5, 0.36, 0.29, 0.22, 0.14, 0.06]),
     ([(-5.7, -1.5, 5.4), (-4.9, -2.3, 6.5), (-3.6, -2.7, 7.3), (-2.0, -2.8, 7.9)], [0.42, 0.28, 0.19, 0.07]),
     ([(-5.8, -1.6, 3.7), (-6.9, -2.2, 4.8), (-8.2, -2.5, 5.4)], [0.42, 0.27, 0.1]),
     ([(-6.2, -1.2, 8), (-7.4, -1.0, 9.6), (-8.4, -0.6, 11.4)], [0.36, 0.2, 0.05]),
     ([(-6.2, -1.1, 9.2), (-5.0, -1.0, 10.8), (-4.3, -0.6, 12.4)], [0.3, 0.17, 0.04])], 5)
oak("Eiche rechts",
    [(6.6, -0.6, -0.3), (6.4, -0.6, 1.5), (6.75, -0.5, 3.6), (6.5, -0.4, 6), (7.2, -0.3, 8.8), (6.9, 0, 11.5), (7.4, 0.2, 14)],
    [1.08, 0.9, 0.84, 0.78, 0.5, 0.26, 0.04],
    [([(6.4, -0.6, 4.4), (5.2, -1.0, 5.3), (4.1, -1.2, 5.4), (3.0, -1.2, 6.3), (1.7, -1.3, 6.9)], [0.48, 0.34, 0.27, 0.18, 0.06]),
     ([(6.7, -0.5, 3.4), (7.9, -1.2, 4.7), (9.4, -1.5, 5.2)], [0.42, 0.28, 0.1]),
     ([(7.0, -0.3, 8.3), (8.3, 0, 10), (9.2, 0.3, 12)], [0.36, 0.2, 0.05]),
     ([(7.1, -0.2, 9.6), (5.8, 0, 11.2), (5.0, 0.2, 12.8)], [0.3, 0.17, 0.04])], 9)

# ---------------------------------------------------------------- Weihnachtsbaum und Laternen
tree_lamps = christmas_tree(rng)
hang(-3.35, -2.0, 4.5, 0.75, 95, 1.1)
hang(-2.2, -1.85, 5.35, 0.45, 60, 0.85)
hang(4.1, -1.2, 5.25, 1.0, 95, 1.1)
hang(2.95, -1.2, 6.1, 0.8, 60, 0.85)
for x, y, s in ((-2.5, -4.7, 1.0), (2.35, -4.3, 1.0), (-3.9, -3.2, 0.85)):
    stand(x, y, float(ground(x, y)), s)

# ---------------------------------------------------------------- Fuchs und Hase
FX, HX, FY = FOX_X, HARE_X, -4.1
gz = float(ground(FX, FY))
pair = fox_and_hare(0.0, FY, gz)

# Fußspuren vom Kartenrand bis zu den beiden
STEP = plain("Spur", (0.42, 0.52, 0.72), 0.95)
steps = Mesh()
for i in range(26):
    y = FY - 0.75 - i * 0.33
    for x0, s in ((FX - 0.02, 0.06), (HX, 0.045)):
        x = x0 + (0.09 if i % 2 else -0.09) + 0.35 * math.sin(i * 0.17) * (i / 20)
        ball(steps, (x, y + rng.uniform(-0.04, 0.04), float(ground(x, y)) + 0.004), (s, s * 1.5, 0.012), 0, 10)
place(steps.build("Spuren", [STEP], (0,)))

# Schneeflocken im Flugraum
flake = Mesh()
ball(flake, (0, 0, 0), 1, 0, 5)
FLAKE = plain("Flocke", (0.85, 0.9, 1), 1, 0, 0.5)
flakes = Mesh()
for _ in range(5200):
    y = rng.uniform(-150, 6)
    x = float(path_x(y)) + rng.normal(0, 7)
    z = rng.uniform(0.3, 14 + 40 * float(smooth(-30, -140, y)))
    if y > -16 and abs(x) < 2:
        continue
    flakes.add(flake.v[0] * rng.uniform(0.007, 0.02) + np.array([x, y, z]), flake.f)
flake_ob = place(flakes.build("Flocken", [FLAKE]))

# ---------------------------------------------------------------- Licht und Nebel
world = bpy.data.worlds.new("Abend")
scene.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
tc, sp = wn.new("ShaderNodeTexCoord"), wn.new("ShaderNodeSeparateXYZ")
wl.new(tc.outputs["Generated"], sp.inputs[0])
sky = wn.new("ShaderNodeValToRGB")
sky.color_ramp.elements[0].position, sky.color_ramp.elements[0].color = 0.0, (0.55, 0.3, 0.24, 1)
sky.color_ramp.elements[1].position, sky.color_ramp.elements[1].color = 1.0, (0.015, 0.035, 0.1, 1)
for pos, col in ((0.06, (0.85, 0.42, 0.24, 1)), (0.16, (0.42, 0.24, 0.32, 1)), (0.36, (0.09, 0.12, 0.24, 1))):
    sky.color_ramp.elements.new(pos).color = col
wl.new(sp.outputs["Z"], sky.inputs[0])
wl.new(sky.outputs[0], wn["Background"].inputs[0])
WORLD = wn["Background"].inputs[1]

sun_data = bpy.data.lights.new("Sonne", "SUN")
sun_data.color, sun_data.angle = (1.0, 0.56, 0.27), 0.03
sun = bpy.data.objects.new("Sonne", sun_data)
sun.rotation_euler = Vector((0.28, -1, -0.2)).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(sun)
# Unter den Baumkronen leuchtet nur noch der Dunst. Dieses Licht wirkt allein auf den Nebel und wirft
# keine Schatten, denn die Sonnenschatten der dünnen Zweige würden dort von Bild zu Bild springen.
haze_data = bpy.data.lights.new("Dunst", "SUN")
haze_data.color, haze_data.angle, haze_data.use_shadow = (1.0, 0.56, 0.3), 0.03, False
haze_data.diffuse_factor = haze_data.specular_factor = haze_data.transmission_factor = 0
haze = bpy.data.objects.new("Dunst", haze_data)
haze.rotation_euler = sun.rotation_euler
scene.collection.objects.link(haze)
moon_data = bpy.data.lights.new("Himmelslicht", "SUN")
moon_data.color, moon_data.angle = (0.42, 0.6, 1.0), 0.4
moon = bpy.data.objects.new("Himmelslicht", moon_data)
moon.rotation_euler = Vector((0.45, 0.75, -1)).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(moon)

back_lights = []
for loc, col, energy in (((-1.5, 13, 5.5), (0.4, 0.82, 0.8), 2000), ((3.5, 17, 3.5), (1.0, 0.62, 0.32), 1500)):
    ob = lamp(loc, energy, col, 1.5)
    back_lights.append((ob, energy))

fog = Mesh()
box = np.array([(x, y, z) for x in (-330, 330) for y in (-330, 520) for z in (-6, 62)], float)
fog.add(box, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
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
hgt.inputs["From Min"].default_value, hgt.inputs["From Max"].default_value = 34, 0
hgt.inputs["To Min"].default_value, hgt.inputs["To Max"].default_value = 0.0004, 0.0085
fl.new(sepf.outputs["Z"], hgt.inputs[0])
clouds = fn.new("ShaderNodeTexNoise")
clouds.inputs["Scale"].default_value, clouds.inputs["Detail"].default_value = 0.035, 3
fl.new(geo.outputs["Position"], clouds.inputs["Vector"])
cr = fn.new("ShaderNodeMapRange")
cr.inputs["From Min"].default_value, cr.inputs["From Max"].default_value = 0.38, 0.7
cr.inputs["To Min"].default_value, cr.inputs["To Max"].default_value = 0.25, 2.4
fl.new(clouds.outputs["Fac"], cr.inputs[0])
dens = fn.new("ShaderNodeMath")
dens.operation = "MULTIPLY"
fl.new(hgt.outputs[0], dens.inputs[0])
fl.new(cr.outputs[0], dens.inputs[1])
# Dichter Dunst hinter dem Baum trennt ihn vom Wald
off = fn.new("ShaderNodeVectorMath")
off.operation = "MULTIPLY_ADD"
off.inputs[1].default_value, off.inputs[2].default_value = (1 / 20, 1 / 13, 1 / 11), (0, -16 / 13, -2 / 11)
fl.new(geo.outputs["Position"], off.inputs[0])
ln = fn.new("ShaderNodeVectorMath")
ln.operation = "LENGTH"
fl.new(off.outputs[0], ln.inputs[0])
puff = fn.new("ShaderNodeMapRange")
puff.interpolation_type = "SMOOTHSTEP"
puff.inputs["From Min"].default_value, puff.inputs["From Max"].default_value = 1, 0.3
puff.inputs["To Max"].default_value = 0.05
fl.new(ln.outputs["Value"], puff.inputs[0])
total = fn.new("ShaderNodeMath")
fl.new(dens.outputs[0], total.inputs[0])
fl.new(puff.outputs[0], total.inputs[1])
fl.new(total.outputs[0], vol.inputs["Density"])
fog_ob = place(fog.build("Nebel", [FOG]))
fog_ob.display_type = "WIRE"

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
    lit = (f - 222) / 88  # 0 bis 1 während die Lichter am Baum angehen
    animate_tree(f, lit, phase, tree_lamps)
    animate_lanterns(f, phase)
    animate_pair(pair, f, lit, phase)
    for light, energy in back_lights:
        light.data.energy = energy * float(smooth(0.55, 0.95, t))
        key(light.data, "energy", f)

    flake_ob.location.z = -0.02 * f
    flake_ob.scale = (1, 1, 1)
    flake_ob.hide_render = f > FLIGHT - 20
    key(flake_ob, "location", f), key(flake_ob, "hide_render", f)

    # Abendsonne über dem Wald, blaue Dämmerung auf der Lichtung
    dusk = float(smooth(0.55, 0.98, t))
    under = float(smooth(0.27, 0.47, t))
    sun_data.energy = 11 * (1 - under)
    haze_data.energy = under * (2.4 - 2.1 * float(smooth(0.48, 0.86, t)))
    key(haze_data, "energy", f)
    moon_data.energy = 0.22 + 0.42 * under
    WORLD.default_value = 0.42 * (1 - dusk) + 0.27 * dusk
    key(sun_data, "energy", f), key(moon_data, "energy", f), key(WORLD, "default_value", f)

render()

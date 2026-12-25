"""Baut und rendert den Kartenfilm "Mitternachtskuss": Silvester auf einer verschneiten Dachterrasse über der Altstadt.

Sie wartet vor dem leuchtenden Glaspavillon, er kommt im letzten Moment über die Terrasse gelaufen. Punkt zwölf küssen
sie sich, die Kamera fährt zurück und hinauf, und über den Dächern beginnt das Feuerwerk. In der Schleife wiegen sich
die beiden Stirn an Stirn.
Aufruf und Bausteine siehe bausteine.py, das Feuerwerk steht in feuerwerk.py.

Maße: 1 Einheit ist ein Meter, der Schnee der Terrasse liegt auf z = 0, die Kamera schaut nach +y.
Zum Ausprobieren: KUSS_NUR=figuren lässt Stadt, Pavillon und Feuerwerk weg,
KUSS_BLICK="x,y,z,zielx,ziely,zielz,brennweite" ersetzt die Kamera.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bausteine import *  # noqa: E402,F403  bringt auch bpy, math, np, Matrix und Vector mit
from feuerwerk import Feuerwerk  # noqa: E402

rng = np.random.default_rng(1231)
tall = opt.format == "tall"
ONLY = os.environ.get("KUSS_NUR", "")
UP = np.array([0, 0, 1.0])
CUBE = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]


def sm(a, b, x):
    return float(smooth(a, b, x))


# ---------------------------------------------------------------- Zeitplan und Aufstellung
# Alle Zeiten in Bildern. Die Musik (tools/card-music/mitternachtskuss.mjs) rechnet mit denselben Bildern.
SEE = 56  # sie entdeckt ihn
WAVE = (60, 86)  # sie winkt
SHE_WALK, HE_WALK = (78, 154), (14, 160)
OPEN, HUG = (108, 146), (150, 190)  # er breitet die Arme aus, dann umarmen sie sich
LEAN, KISS = 194, 220  # sie neigen sich zueinander, bei KISS berühren sie sich
PART = (262, 298)  # aus dem Kuss wird Stirn an Stirn
SWAY = (280, FILM)  # das Wiegen setzt ein und läuft in der Schleife weiter
SHOW = FILM - LOOP  # ab hier brennt das Feuerwerk, sein Muster wiederholt sich alle LOOP Bilder

LINE_Y = -1.5  # auf dieser Linie gehen die beiden aufeinander zu
MEET_X = 0.2  # Mitte des Paars beim Kuss
GAP = 0.47  # Abstand der beiden beim Kuss
SHE_X = (MEET_X - 1.3, MEET_X - GAP / 2)
HE_X = (MEET_X + 6.6, MEET_X + GAP / 2)
STRIDE_SHE, STRIDE_HE = 0.92, 1.2  # Länge eines Doppelschritts


# ---------------------------------------------------------------- Figuren aus Filz
SKIN, BLUSH, NOSE = (0.78, 0.5, 0.38), (0.84, 0.36, 0.32), (0.8, 0.4, 0.31)
CREAM, RASPBERRY, NAVY, MUSTARD = (0.86, 0.8, 0.7), (0.5, 0.02, 0.07), (0.03, 0.06, 0.15), (0.8, 0.48, 0.07)
HAIR_F, HAIR_M = (0.06, 0.03, 0.018), (0.3, 0.11, 0.03)
TIGHTS, TROUSERS, BOOT_F, BOOT_M = (0.045, 0.03, 0.045), (0.05, 0.05, 0.06), (0.16, 0.075, 0.035), (0.07, 0.04, 0.025)
HIP, THIGH, SHIN, ANKLE = 0.80, 0.38, 0.35, 0.07  # Höhe des Hüftgelenks, Länge von Ober- und Unterschenkel, Höhe des Knöchels
NECK = 1.40
BEAD = plain("Knopfauge", (0.008, 0.008, 0.01), 0.06)
SPARK = plain("Glanzlicht", (1.0, 1.0, 1.0), 1, 0, 2.5)
LIPS = plain("Mund", (0.42, 0.1, 0.1), 0.8)


def _rel(blobs, origin):
    """Verschiebt Filzteile, die in den Maßen der ganzen Figur stehen, in die eines Gelenks."""
    return [(tuple(np.asarray(b[0], float) - np.asarray(origin, float)), *b[1:]) for b in blobs]


def _along(a, b, radii, color, squash=(1, 1, 1)):
    """Filzteile in einer dichten Reihe von a nach b, die Dicke läuft durch radii."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    count = max(len(radii), int(np.linalg.norm(b - a) / (0.55 * float(np.mean(radii)))) + 2)
    ts = np.linspace(0, 1, count)
    thick = np.interp(ts, np.linspace(0, 1, len(radii)), radii)
    return [(tuple(a + (b - a) * t), tuple(r * np.asarray(squash, float)), color) for t, r in zip(ts, thick)]


def stack(profile, color, step=0.035):
    """Rumpf als dichter Stapel flacher Filzteile. profile: (Höhe, Radius quer, Radius längs) von unten nach oben."""
    p = np.asarray(profile, float)
    return [((0, 0, float(z)), (float(np.interp(z, p[:, 0], p[:, 1])), float(np.interp(z, p[:, 0], p[:, 2])), 0.06), color)
            for z in np.arange(p[0, 0], p[-1, 0] + 1e-6, step)]


def _part(name, blobs, voxel, loc, parent, rot=(0, 0, 0)):
    ob = felt(name, blobs, voxel, loc, rot)
    ob.parent = parent
    return ob


def _empty(name, loc, parent):
    ob = place(None, loc, parent=parent)
    ob.name = name
    return ob


def figure(name, female, size):
    """Filzfigur im Wintermantel, Blick nach -y, der Ursprung liegt am Boden zwischen den Stiefeln.

    Gelenke drehen um ihre x-Achse: Ein negativer Wert hebt Arm oder Bein nach vorn. Liefert root, pelvis (hebt und
    senkt die Hüfte), up (Oberkörper), head, eyes, legs (je thigh, shin, boot), arms (je shoulder, elbow) und tail,
    das lose Ende des Schals.
    """
    coat, wool = (RASPBERRY, CREAM) if female else (NAVY, MUSTARD)
    leg_color, boot_color = (TIGHTS, BOOT_F) if female else (TROUSERS, BOOT_M)
    root = _empty(name, (0, 0, 0), None)
    root.scale = (size,) * 3
    pelvis = _empty(name + " Becken", (0, 0, HIP), root)
    up = _empty(name + " Oberkörper", (0, 0, 0), pelvis)
    fig = dict(root=root, pelvis=pelvis, up=up, size=size, female=female, legs=[], arms=[], eyes=[])

    for sx in (-1, 1):
        thigh = _part(name + " Oberschenkel", _along((0, 0, 0.02), (0, 0, -THIGH), [0.084, 0.08, 0.068], leg_color), 0.014, (sx * 0.085, 0, 0), pelvis)
        shin = _part(name + " Unterschenkel", _along((0, 0, 0), (0, 0, -SHIN), [0.066, 0.06, 0.054], leg_color), 0.012, (0, 0, -THIGH), thigh)
        boot = [((0, -0.05, -0.028), (0.06, 0.115, 0.045), boot_color), ((0, 0.005, 0.02), (0.063, 0.068, 0.075), boot_color)]
        boot.append(((0, 0.005, 0.1), (0.074, 0.078, 0.034), CREAM) if female else ((0, 0.005, 0.09), (0.066, 0.07, 0.03), boot_color))
        foot = _part(name + " Stiefel", boot, 0.01, (0, 0, -SHIN), shin)
        fig["legs"].append(dict(thigh=thigh, shin=shin, boot=foot))

    if female:
        body = stack([(0.53, 0.3, 0.26), (0.62, 0.278, 0.238), (0.8, 0.225, 0.182), (0.98, 0.168, 0.132), (1.1, 0.178, 0.135), (1.21, 0.185, 0.135),
                      (1.3, 0.168, 0.122), (1.36, 0.1, 0.09)], coat)
        body += [((0, 0, 0.5), (0.31, 0.268, 0.042), wool), ((-0.16, 0, 1.3), (0.08, 0.085, 0.07), coat), ((0.16, 0, 1.3), (0.08, 0.085, 0.07), coat),
                 ((0, 0, 1.375), (0.15, 0.14, 0.06), wool), ((0.06, -0.12, 1.29), (0.05, 0.035, 0.1), wool)]
        body += [((0, y, z), 0.02, CREAM) for y, z in ((-0.142, 1.19), (-0.14, 1.05), (-0.152, 0.91))]  # Knöpfe
        shoulder_at, arm_r = (0.215, 0, 1.3), [0.068, 0.062, 0.058]
    else:
        body = stack([(0.7, 0.218, 0.168), (0.86, 0.21, 0.155), (1.02, 0.195, 0.142), (1.2, 0.215, 0.148), (1.31, 0.2, 0.132), (1.385, 0.11, 0.1)], coat)
        body += [((0, 0, 0.7), (0.17, 0.13, 0.1), leg_color), ((-0.19, 0, 1.33), (0.09, 0.09, 0.075), coat), ((0.19, 0, 1.33), (0.09, 0.09, 0.075), coat),
                 ((0, 0, 1.385), (0.155, 0.145, 0.06), wool)]
        shoulder_at, arm_r = (0.245, 0, 1.33), [0.074, 0.068, 0.062]
    fig["torso"] = _part(name + " Rumpf", _rel(body, (0, 0, HIP)), 0.014, (0, 0, 0), up)

    for sx in (-1, 1):
        shoulder = _part(name + " Oberarm", _along((0, 0, 0), (0, 0, -0.24), arm_r, coat), 0.012, (sx * shoulder_at[0], 0, shoulder_at[2] - HIP), up)
        fore = _along((0, 0, 0), (0, 0, -0.19), [arm_r[2], arm_r[2] - 0.004, arm_r[2] - 0.006], coat)
        fore += [((0, 0, -0.2), (arm_r[2] + 0.004, arm_r[2] + 0.004, 0.03), wool), ((0, 0, -0.265), (0.05, 0.045, 0.06), wool), ((0, -0.04, -0.245), (0.02, 0.03, 0.022), wool)]
        elbow = _part(name + " Unterarm", fore, 0.01, (0, 0, -0.24), shoulder)
        fig["arms"].append(dict(shoulder=shoulder, elbow=elbow))

    # Kopf: Gesicht nach -y, Mütze, Haare
    face = [((0, 0, 0.13), (0.15, 0.155, 0.155), SKIN), ((0, -0.152, 0.105), (0.024, 0.024, 0.022), NOSE),
            ((-0.085, -0.112, 0.085), (0.042, 0.032, 0.036), BLUSH), ((0.085, -0.112, 0.085), (0.042, 0.032, 0.036), BLUSH)]
    brim = [((0.16 * math.cos(a), 0.012 + 0.162 * math.sin(a), 0.215 + 0.012 * math.sin(a)), 0.04, wool) for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)]
    if female:
        face += [((0, 0.035, 0.15), (0.158, 0.155, 0.16), HAIR_F), ((-0.135, 0.02, 0.03), (0.05, 0.075, 0.15), HAIR_F), ((0.135, 0.02, 0.03), (0.05, 0.075, 0.15), HAIR_F),
                 ((0, 0.125, -0.03), (0.125, 0.06, 0.2), HAIR_F), ((-0.09, 0.105, -0.08), (0.06, 0.055, 0.17), HAIR_F), ((0.09, 0.105, -0.08), (0.06, 0.055, 0.17), HAIR_F)]
        face += [((0, 0.012, 0.26), (0.166, 0.168, 0.115), wool), ((0, 0.035, 0.41), 0.064, wool)] + brim
    else:
        face[1] = ((0, -0.155, 0.1), (0.028, 0.028, 0.026), NOSE)
        face += [((0, 0.07, 0.07), (0.132, 0.1, 0.11), HAIR_M), ((-0.15, 0.0, 0.1), (0.02, 0.03, 0.04), SKIN), ((0.15, 0.0, 0.1), (0.02, 0.03, 0.04), SKIN)]
        face += [((0, 0.015, 0.265), (0.168, 0.172, 0.125), wool)] + brim
    head = _part(name + " Kopf", face, 0.008, (0, 0, NECK - HIP), up)
    for sx in (-1, 1):
        eye = Mesh()
        ball(eye, (0, 0, 0), 0.0175, 0, 14)
        ball(eye, (sx * 0.003 + 0.005, -0.014, 0.007), 0.005, 1, 6)
        fig["eyes"].append(place(eye.build(name + " Auge", [BEAD, SPARK], (0, 1)), (sx * 0.056, -0.141, 0.14), parent=head))
    smile = Mesh()
    line = []
    for t in np.linspace(-1, 1, 9):
        x, z = 0.03 * t, 0.058 - 0.012 * (1 - t * t)
        line.append((x, -0.155 * math.sqrt(1 - (x / 0.15) ** 2 - ((z - 0.13) / 0.155) ** 2) - 0.002, z))
    tube(smile, line, [0.002] + [0.0045] * 7 + [0.002], 6)
    place(smile.build(name + " Mund", [LIPS], (0,)), parent=head)
    fig["head"] = head

    # Das lose Schalende hängt im Rücken und weht beim Gehen nach
    tail = _along((0, 0.01, 0), (0, 0.02, -0.26), [0.05, 0.054, 0.056, 0.052], wool, (1, 0.55, 1))
    tail += [((x, 0.02, -0.3), (0.014, 0.012, 0.035), wool) for x in (-0.03, 0, 0.03)]
    fig["tail"] = _part(name + " Schalende", tail, 0.01, (0.05 if female else -0.04, 0.125, 1.375 - HIP), up)
    return fig


def pose(fig, f, x, y, heading, walked=0.0, act=0.0, stride=1.0, roll=0.0, drop=0.0, lean=0.0, twist=0.0, head=(0, 0, 0), arms=None,
         closed=0.0, pop=0.0, tail=0.0, lift=0.0):
    """Stellt die Figur ins Bild f.

    walked ist der zurückgelegte Weg, act (0 bis 1) die Größe der Schritte: Die Füße bleiben beim Gehen am Boden stehen,
    solange sie aufgesetzt sind. arms: je Arm (Schulter x, y, z, Ellbogen). pop hebt bei ihr den Fuß nach hinten.
    """
    size = fig["size"]
    root, pelvis, up = fig["root"], fig["pelvis"], fig["up"]
    s, S = walked / size, stride / size
    u0 = s / S
    # Beim Gehen sinkt die Hüfte so weit, dass das gestreckte Bein den Boden auch am Ende des Schritts noch erreicht.
    crouch = max(0.05, HIP - ANKLE - math.sqrt((THIGH + SHIN - 0.004) ** 2 - (0.3 * S) ** 2) + 0.018)
    height = HIP - crouch * act - drop + 0.016 * act * math.cos(4 * math.pi * (u0 - 0.3))
    root.location, root.rotation_euler = (x, y, lift), (roll, 0, heading)
    pelvis.location = (0, 0, height)
    up.rotation_euler = (lean + 0.1 * act, 0, twist + 0.09 * act * math.sin(2 * math.pi * u0))
    fig["head"].rotation_euler = head
    fig["tail"].rotation_euler = (tail - lean - 0.1 * act, 0, 0)  # das Schalende hängt lotrecht, auch wenn sich der Oberkörper neigt
    for i, leg in enumerate(fig["legs"]):
        u = (u0 + 0.5 * i) % 1.0
        if u < 0.6:
            ahead, up_ = (0.5 - u / 0.6) * 0.6 * S * act, 0.0
            toe = 0.0
        else:
            v = (u - 0.6) / 0.4
            ahead, up_ = (sm(0, 1, v) - 0.5) * 0.6 * S * act, 0.085 * act * math.sin(math.pi * v)
            toe = 0.45 * act * math.sin(math.pi * v) * (1 - v)
        down = height - ANKLE - up_
        reach = min(math.hypot(ahead, down), THIGH + SHIN - 0.004)
        knee = math.pi - math.acos(np.clip((THIGH ** 2 + SHIN ** 2 - reach ** 2) / (2 * THIGH * SHIN), -1, 1))
        swing = math.atan2(ahead, down) + math.acos(np.clip((THIGH ** 2 + reach ** 2 - SHIN ** 2) / (2 * THIGH * reach), -1, 1))
        kick = pop if i == 0 else 0.0
        leg["thigh"].rotation_euler = (-swing + 0.12 * kick, 0, 0)
        leg["shin"].rotation_euler = (knee + 1.45 * kick, 0, 0)
        leg["boot"].rotation_euler = (swing - knee + toe + 0.5 * kick, 0, 0)
    w = 2 * math.pi * u0
    for i, (arm, sx) in enumerate(zip(fig["arms"], (-1, 1))):
        if arms is None:
            ax, ay, az, bend = sx * 0.5 * act * math.cos(w), 0.0, 0.0, -0.22 - 0.3 * act
        else:
            ax, ay, az, bend = arms[i]
        arm["shoulder"].rotation_euler, arm["elbow"].rotation_euler = (ax, ay, az), (bend, 0, 0)
    for eye in fig["eyes"]:
        eye.scale = (1 + 0.12 * closed, 1, 1 - 0.84 * closed)
    for ob in (root, pelvis):
        key(ob, "location", f)
    for ob in (root, up, fig["head"], fig["tail"], *(p for leg in fig["legs"] for p in leg.values()), *(p for arm in fig["arms"] for p in arm.values())):
        key(ob, "rotation_euler", f)
    for eye in fig["eyes"]:
        key(eye, "scale", f)


def blend(a, b, t):
    return tuple(np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t)


def swing_arms(act, u0, bend=-0.22):
    w = 2 * math.pi * u0
    return [(sx * 0.5 * act * math.cos(w), 0.0, 0.0, bend - 0.3 * act) for sx in (-1, 1)]


def mirror(right, left=None):
    """Armhaltung für beide Seiten aus der des rechten Arms (Schulter x, y, z, Ellbogen)."""
    x, y, z, bend = right
    return [right, (x, -y, -z, bend) if left is None else left]


# Figuren zuerst bauen: felt() rechnet sonst die ganze Szene durch
she, he = figure("Sie", True, 1.0), figure("Er", False, 1.1)


def blink(f, *frames):
    return max(math.exp(-((f - b) / 2.2) ** 2) for b in frames)


def she_at(f):
    """Ort der Frau auf der Linie."""
    t = np.clip((f - SHE_WALK[0]) / (SHE_WALK[1] - SHE_WALK[0]), 0, 1)
    return SHE_X[0] + (SHE_X[1] - SHE_X[0]) * sm(0, 1, t), sm(0, 0.2, t) * sm(1, 0.8, t)


def he_at(f):
    t = np.clip((f - HE_WALK[0]) / (HE_WALK[1] - HE_WALK[0]), 0, 1)
    return HE_X[0] + (HE_X[1] - HE_X[0]) * (1 - (1 - t) ** 1.4), sm(1, 0.84, t), 1.4 * (1 - t) ** 0.4


def animate_couple(f, phase):
    hug, kiss, part, sway = sm(*HUG, f), sm(LEAN, KISS, f), sm(*PART, f), sm(*SWAY, f)
    rock, rock2 = sway * math.sin(phase), sway * math.sin(phase + 0.7)
    shift = 0.03 * rock
    closed = sm(KISS - 12, KISS - 2, f)

    # Sie: wartet, entdeckt ihn, winkt und läuft ihm entgegen
    x, act = she_at(f)
    seen = sm(SEE, SEE + 9, f)
    wait = 1 - sm(SEE - 4, SEE + 4, f)
    heading = 1.02 + (math.pi / 2 - 1.02) * sm(SEE + 4, SHE_WALK[0] + 14, f)
    breath = math.sin(2 * math.pi * f / 75)
    look = (0.02 - 0.12 * seen, 0.0, -0.32 * wait * math.sin(2 * math.pi * f / 110 + 0.5) + 0.42 * (1 - sm(SEE + 6, SHE_WALK[0] + 16, f)))
    cold = wait * max(0.0, math.sin(2 * math.pi * f / 26)) ** 2  # sie wippt gegen die Kälte auf den Zehen
    hop = 0.04 * math.exp(-((f - SEE - 7) / 4.5) ** 2) + 0.014 * cold
    clasp = mirror((-0.42 - 0.05 * cold, 0.0, 0.5, -1.25 - 0.07 * cold))
    waving = sm(WAVE[0], WAVE[0] + 7, f) * (1 - sm(WAVE[1] - 8, WAVE[1], f))
    hello = [blend(clasp[0], (-2.75, 0.5 + 0.28 * math.sin((f - WAVE[0]) * 0.75), 0.0, -0.5), waving), blend(clasp[1], (-0.2, 0.0, 0.0, -0.4), waving)]
    walk = swing_arms(act, abs(x - SHE_X[0]) / STRIDE_SHE)
    reach = mirror((-1.25, 0.45, 0.0, -0.5))
    around = mirror((-2.02, 0.12, 0.3, -0.42))
    go = sm(SHE_WALK[0] - 6, SHE_WALK[0] + 10, f)
    opening = sm(SHE_WALK[0] + 30, SHE_WALK[1] - 6, f)
    arms = [blend(blend(blend(hello[i], walk[i], go), reach[i], opening), around[i], hug) for i in range(2)]
    head = blend(blend(look, (-0.34, 0.2, 0.0), kiss), (-0.2, 0.1 + 0.03 * rock2, 0.0), part)
    lean = 0.015 * breath * wait + 0.07 * kiss - 0.02 * part
    pop = sm(KISS, KISS + 12, f) - sm(PART[0] - 8, PART[0] + 10, f)
    pose(she, f, x + shift, LINE_Y, heading, abs(x - SHE_X[0]), act, STRIDE_SHE, roll=0.035 * rock, lean=lean, head=head, arms=arms,
         closed=max(closed, blink(f, 22, 47, 96, 150)), pop=pop, lift=hop, tail=0.25 * act + 0.03 * rock2, twist=0.1 * wait * math.sin(2 * math.pi * f / 110))

    # Er: eilt herbei, breitet die Arme aus und nimmt sie in den Arm
    x, act, speed = he_at(f)
    walk = swing_arms(act, abs(x - HE_X[0]) / STRIDE_HE)
    wide_open = mirror((-0.95, 0.85, 0.0, -0.35))
    around = mirror((-0.78, 0.1, 0.32, -0.5))
    opening = sm(*OPEN, f)
    arms = [blend(blend(walk[i], wide_open[i], opening), around[i], hug) for i in range(2)]
    head = blend(blend((-0.04 * act, 0, 0), (0.3, 0.22, 0.0), kiss), (0.2, 0.12 + 0.03 * rock2, 0.0), part)
    lean = 0.2 * kiss - 0.05 * part
    settle = math.exp(-max(f - HE_WALK[1], 0) / 9) * math.cos(max(f - HE_WALK[1], 0) * 0.45)
    pose(he, f, x + shift, LINE_Y, -math.pi / 2, abs(x - HE_X[0]), act, STRIDE_HE, roll=-0.035 * rock, lean=lean, head=head, arms=arms,
         closed=max(closed, blink(f, 40, 118)), tail=0.55 * act * min(speed, 1.2) + (0.3 * settle if f >= HE_WALK[1] else 0.0) + 0.03 * rock2)


# ---------------------------------------------------------------- Helfer für Netze und Material
def box(out, x, y, z, mat=0):
    out.add([(a, b, c) for a in x for b in y for c in z], CUBE, mat)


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


class Nodes:
    """Kurzschrift zum Verdrahten von Shader-Knoten. Werte dürfen Zahlen, Farben oder Ausgänge anderer Knoten sein."""

    def __init__(self, tree):
        self.n, self.l = tree.nodes, tree.links

    def put(self, socket, value):
        if value is None:
            return
        if isinstance(value, bpy.types.NodeSocket):
            self.l.new(value, socket)
        elif isinstance(value, (int, float)):
            socket.default_value = value
        else:
            socket.default_value = tuple(value) + (1,) * (len(socket.default_value) - len(value))

    def new(self, kind, **props):
        node = self.n.new(kind)
        for name, value in props.items():
            setattr(node, name, value)
        return node

    def value(self, name, start=0.0):
        node = self.new("ShaderNodeValue", name=name)
        node.outputs[0].default_value = start
        return node.outputs[0]

    def math(self, op, a, b=None, c=None):
        node = self.new("ShaderNodeMath", operation=op)
        for socket, value in zip(node.inputs, (a, b, c)):
            self.put(socket, value)
        return node.outputs[0]

    def vmath(self, op, a, b=None):
        node = self.new("ShaderNodeVectorMath", operation=op)
        self.put(node.inputs[0], a), self.put(node.inputs[1], b)
        return node.outputs["Value" if op in ("DOT_PRODUCT", "LENGTH") else "Vector"]

    def noise(self, vector, scale, detail):
        node = self.new("ShaderNodeTexNoise")
        node.inputs["Scale"].default_value, node.inputs["Detail"].default_value = scale, detail
        self.put(node.inputs["Vector"], vector)
        return node.outputs["Fac"]

    def remap(self, value, lo, hi, to_lo=0.0, to_hi=1.0):
        node = self.new("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        for name, v in (("Value", value), ("From Min", lo), ("From Max", hi), ("To Min", to_lo), ("To Max", to_hi)):
            self.put(node.inputs[name], v)
        return node.outputs[0]

    def ramp(self, fac, stops):
        node = self.new("ShaderNodeValToRGB")
        elements = node.color_ramp.elements
        for i, (pos, color) in enumerate(stops):
            element = elements[i] if i < 2 else elements.new(pos)
            element.position, element.color = pos, (*color, 1)
        self.put(node.inputs[0], fac)
        return node.outputs[0]

    def mix(self, fac, a, b, blend="MIX"):
        """Mischt zwei Farben. Mit blend="ADD" kommt b mal fac zu a hinzu."""
        node = self.new("ShaderNodeMix", data_type="RGBA", blend_type=blend)
        self.put(node.inputs[0], fac), self.put(node.inputs[6], a), self.put(node.inputs[7], b)
        return node.outputs[2]

    def blend(self, fac, a, b):
        node = self.new("ShaderNodeMix")
        self.put(node.inputs[0], fac), self.put(node.inputs[2], a), self.put(node.inputs[3], b)
        return node.outputs[0]


def sun(name, toward, color, energy, angle):
    """Paralleles Licht, das in Richtung toward scheint."""
    data = bpy.data.lights.new(name, "SUN")
    data.color, data.energy, data.angle = color, energy, angle
    ob = bpy.data.objects.new(name, data)
    ob.rotation_euler = Vector(toward).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(ob)
    return data


# ---------------------------------------------------------------- Schlussbild
# Im Querformat steht das Paar links bei etwa 36 Prozent der Breite, rechts bleibt Platz für den Gruß. Im Hochformat
# steht es in der Mitte: Schmale Handys zeigen nur die mittleren zwei Drittel der Breite.
if tall:
    END, PITCH, LENS_END = Vector((MEET_X, LINE_Y - 5.7, 1.5)), 9.6, 26
else:
    END, PITCH, LENS_END = Vector((MEET_X + 1.32, LINE_Y - 5.8, 1.45)), 9.0, 27
AIM_END = END + 10 * Vector((0, math.cos(math.radians(PITCH)), math.sin(math.radians(PITCH))))

PAV = (-5.9, -1.5, 0.6, 4.0)  # Pavillon: links, rechts, vorn, hinten
PLINTH, EAVE, RIDGE = 0.55, 2.65, 3.95
BACK = 4.3  # hintere Kante der Terrasse mit dem Geländer
STREET = -26.0  # so tief unter der Terrasse liegen die Straßen
TOWER = (MEET_X + 11.6, 66.0) if tall else (MEET_X - 3.2, 66.0)
CLOCK_Z, CLOCK_R = 11.6, 1.75
FIRE_Y = 160.0
FIRE_X, FIRE_W = (MEET_X - 1.0, 24.0) if tall else (-16.0, 68.0)
FIRE_Z, FIRE_H = 20.0, 60.0

world_parts = {}


def build_world():
    """Terrasse, Pavillon, Stadt, Himmel, Licht und Feuerwerk. Füllt world_parts mit allem, was sich je Bild ändert."""
    x0, x1, y0, y1 = PAV
    ym = (y0 + y1) / 2

    # ------------------------------------------------------------ Material
    stone = snowy("Stein", (0.07, 0.07, 0.085), (0.22, 0.21, 0.21), 1.0, 1.3, 4.5, bump=0.8)
    brick = snowy("Ziegel", (0.1, 0.03, 0.022), (0.26, 0.09, 0.055), 1.0, 1.3, 5, bump=0.8)
    paint = plain("Pavillon Lack", (0.03, 0.085, 0.095), 0.4)
    boards = plain("Dielen", (0.2, 0.1, 0.045), 0.55)
    gold = plain("Gold", (0.9, 0.6, 0.2), 0.25, 0.9)
    leaf = plain("Laub", (0.015, 0.07, 0.03), 0.6, sheen=0.3)
    clay = plain("Tontopf", (0.3, 0.11, 0.05), 0.8)
    fruit = plain("Orange", (1.0, 0.35, 0.03), 0.5, 0, 0.9)
    globe = plain("Lampenkugel", (1.0, 0.7, 0.38), 0.4, 0, 6)
    step_mat = plain("Fußspur", (0.45, 0.53, 0.72), 0.95)
    garland = glow_material("Girlande", (1.0, 0.6, 0.22), 30)
    garland.node_tree.nodes["Zeit"].outputs[0].default_value = 1.3

    glass = bpy.data.materials.new("Glas")
    glass.use_nodes = True
    glass.node_tree.nodes.clear()
    k = Nodes(glass.node_tree)
    shine, clear, frost, pane_mix, both, out = (k.new(kind) for kind in ("ShaderNodeBsdfGlossy", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfDiffuse",
                                                                        "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeOutputMaterial"))
    shine.inputs["Roughness"].default_value = 0.05
    shine.inputs["Color"].default_value = (0.8, 0.9, 1.0, 1)
    clear.inputs["Color"].default_value = (0.9, 0.96, 1.0, 1)
    frost.inputs["Color"].default_value = (0.8, 0.88, 1.0, 1)
    facing = k.new("ShaderNodeLayerWeight")
    facing.inputs["Blend"].default_value = 0.25
    k.put(pane_mix.inputs[0], k.math("MULTIPLY_ADD", facing.outputs["Fresnel"], 0.5, 0.03))
    k.put(pane_mix.inputs[1], clear.outputs[0]), k.put(pane_mix.inputs[2], shine.outputs[0])
    edge = k.new("ShaderNodeAttribute", attribute_name="eis").outputs["Fac"]
    grain = k.noise(k.new("ShaderNodeTexCoord").outputs["Object"], 9.0, 5)
    k.put(both.inputs[0], k.math("MULTIPLY", k.remap(k.math("ADD", edge, k.math("MULTIPLY", grain, 0.7)), 0.75, 1.25), 0.8))
    k.put(both.inputs[1], pane_mix.outputs[0]), k.put(both.inputs[2], frost.outputs[0])
    k.put(out.inputs["Surface"], both.outputs[0])
    glass.surface_render_method = "BLENDED"
    glass.use_backface_culling = False

    # ------------------------------------------------------------ Terrasse
    def snow_height(x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        calm = smooth(0.35, 1.6, np.abs(y - LINE_Y))  # dort, wo die beiden gehen, liegt der Schnee eben
        bumps = 0.022 * np.sin(x * 0.9 + 1.3 * np.sin(y * 0.5)) * np.sin(y * 0.7 + 0.4) + 0.012 * np.sin(x * 2.3 + y * 1.7 + 1)
        wall = np.hypot(np.maximum(np.maximum(x0 - x, x - x1), 0), np.maximum(np.maximum(y0 - y, y - y1), 0))
        return bumps * calm + 0.11 * np.exp(-((BACK - 0.1 - y) / 0.45) ** 2) + 0.09 * np.exp(-(wall / 0.35) ** 2)

    gx, gy = np.meshgrid(np.arange(-20, 22.01, 0.2), np.arange(-24, BACK + 0.01, 0.2), indexing="ij")
    ground = Mesh()
    idx = np.arange(gx.size).reshape(gx.shape)
    ground.add(np.stack([gx, gy, snow_height(gx, gy)], -1), np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4))
    place(ground.build("Terrasse", [SNOW], (0,)))
    kerb = Mesh()
    box(kerb, (-20, 22), (BACK, BACK + 0.35), (STREET, 0.1), 0)
    place(kerb.build("Dachkante", [stone]))

    # Geländer mit Lichterkette hinter den beiden
    rail, rail_snow, bulbs = Mesh(), Mesh(), []
    ry = BACK + 0.16
    for xa, xb in ((x1 + 0.25, 22.0), (-20.0, x0 - 0.25)):
        posts = np.arange(xa, xb + 0.01, 1.75)
        for px in posts:
            box(rail, (px - 0.04, px + 0.04), (ry - 0.04, ry + 0.04), (0.0, 1.16), 0)
            ball(rail, (px, ry, 1.2), 0.06, 0, 10)
            ball(rail_snow, (px, ry, 1.27), (0.075, 0.075, 0.045), 0, 10)
        xb = posts[-1]
        box(rail, (xa, xb), (ry - 0.03, ry + 0.03), (1.0, 1.05), 0)
        box(rail, (xa, xb), (ry - 0.02, ry + 0.02), (0.16, 0.2), 0)
        for bx in np.arange(xa + 0.145, xb, 0.145):
            box(rail, (bx - 0.009, bx + 0.009), (ry - 0.009, ry + 0.009), (0.2, 1.0), 0)
        along = np.arange(xa, xb + 0.01, 0.25)
        tube(rail_snow, [(px, ry, 1.065) for px in along], 0.045 + 0.014 * np.sin(along * 3.1) + 0.01 * np.sin(along * 7.3 + 1), 8)
        for bx in np.arange(xa + 0.1, xb, 0.21):
            part = ((bx - xa) % 1.75) / 1.75
            bulbs.append((bx, ry - 0.06, 0.96 - 0.13 * math.sin(math.pi * part)))
    place(rail.build("Geländer", [IRON]))
    place(rail_snow.build("Schnee auf dem Geländer", [SNOW], (0,)))

    # ------------------------------------------------------------ Glaspavillon
    frame, panes, frost_edge, roof_snow, deco = Mesh(), Mesh(), [], Mesh(), Mesh()
    xs, ys, T = np.linspace(x0, x1, 5), np.linspace(y0, y1, 4), 0.07
    door = (ys[1], ys[2])  # die Tür liegt in der rechten Wand und steht offen

    def pane(p00, p10, p11, p01, n=5):
        """Scheibe zwischen vier Ecken. Am Rand, vor allem unten, sitzt Raureif (Attribut "eis")."""
        p00, p10, p11, p01 = (np.asarray(p, float) for p in (p00, p10, p11, p01))
        u = np.linspace(0, 1, n)
        low = p00[None] + (p10 - p00)[None] * u[:, None]
        high = p01[None] + (p11 - p01)[None] * u[:, None]
        grid = low[:, None] + (high - low)[:, None] * u[None, :, None]
        ids = np.arange(n * n).reshape(n, n)
        panes.add(grid.reshape(-1, 3), np.stack([ids[:-1, :-1], ids[1:, :-1], ids[1:, 1:], ids[:-1, 1:]], -1).reshape(-1, 4))
        ice = np.zeros((n, n))
        ice[0, :] = ice[-1, :] = 0.6
        ice[:, -1] = 0.45
        ice[:, 0] = 1.0
        frost_edge.append(ice.ravel())

    for xa, xb, ya, yb in ((x0, x1, y0, y0 + 0.12), (x0, x1, y1 - 0.12, y1), (x0, x0 + 0.12, y0, y1), (x1 - 0.12, x1, y0, door[0]), (x1 - 0.12, x1, door[1], y1)):
        box(frame, (xa, xb), (ya, yb), (-0.1, PLINTH), 1)
    box(frame, (x0, x1), (y0, y1), (-0.05, 0.1), 2)
    walls = [((xs[i], y0), (xs[i + 1], y0)) for i in range(4)] + [((xs[i], y1), (xs[i + 1], y1)) for i in range(4)]
    walls += [((x0, ys[i]), (x0, ys[i + 1])) for i in range(3)] + [((x1, ys[i]), (x1, ys[i + 1])) for i in range(3)]
    for (ax, ay), (bx, by) in walls:
        box(frame, (ax - T / 2, ax + T / 2), (ay - T / 2, ay + T / 2), (PLINTH, EAVE), 0)
        box(frame, (bx - T / 2, bx + T / 2), (by - T / 2, by + T / 2), (PLINTH, EAVE), 0)
        is_door = ax == x1 and bx == x1 and ay == door[0]
        for z, h in ((PLINTH, 0.07), (2.08, 0.05), (EAVE, 0.1)):
            if not (is_door and z == PLINTH):
                box(frame, (min(ax, bx) - T / 2, max(ax, bx) + T / 2), (min(ay, by) - T / 2, max(ay, by) + T / 2), (z - h / 2, z + h / 2), 0)
        for za, zb in ((PLINTH, 2.08), (2.08, EAVE)):
            if not (is_door and za == PLINTH):
                pane((ax, ay, za), (bx, by, za), (bx, by, zb), (ax, ay, zb))
    box(frame, (x0, x1), (ym - 0.04, ym + 0.04), (RIDGE - 0.05, RIDGE + 0.05), 0)
    rafters = np.linspace(x0, x1, 9)
    for ye in (y0, y1):
        for rx in rafters:
            tube(frame, [(rx, ye, EAVE), (rx, ym, RIDGE)], [0.03, 0.03], 4, 0)
        for ra, rb in zip(rafters[:-1], rafters[1:]):
            pane((ra, ye, EAVE), (rb, ye, EAVE), (rb, ym, RIDGE), (ra, ym, RIDGE))
    for gx_ in (x0, x1):
        box(frame, (gx_ - T / 2, gx_ + T / 2), (ym - 0.025, ym + 0.025), (EAVE, RIDGE), 0)
        for ye in (y0, y1):
            pane((gx_, ye, EAVE), (gx_, ym, EAVE), (gx_, ym, RIDGE), (gx_, ye, EAVE))
        tube(deco, [(gx_, ym, RIDGE), (gx_, ym, RIDGE + 0.55)], [0.03, 0.012], 6, 0)
        ball(deco, (gx_, ym, RIDGE + 0.58), 0.065, 1, 10)
    for cx in np.linspace(x0 + 0.2, x1 - 0.2, 22):
        tube(deco, [(cx, ym, RIDGE + 0.04), (cx, ym, RIDGE + 0.2)], [0.018, 0.004], 5, 0)
    # Türflügel, nach außen geöffnet
    swing = np.array([math.sin(3.0), -math.cos(3.0), 0.0])
    hinge = np.array([x1 + 0.04, door[1], 0.0])
    width = door[1] - door[0]
    for d in (0.0, width):
        tube(frame, [hinge + swing * d + UP * 0.12, hinge + swing * d + UP * 2.05], [0.035, 0.035], 4, 0)
    for z in (0.14, 1.05, 2.03):
        tube(frame, [hinge + UP * z, hinge + swing * width + UP * z], [0.03, 0.03], 4, 0)
    pane(hinge + UP * 0.14, hinge + swing * width + UP * 0.14, hinge + swing * width + UP * 2.03, hinge + UP * 2.03)
    place(frame.build("Pavillon", [paint, brick, boards]))
    place(deco.build("Firstkamm", [paint, gold], (1,)))
    pane_mesh = panes.build("Scheiben", [glass], ())
    pane_mesh.attributes.new("eis", "FLOAT", "POINT").data.foreach_set("value", np.concatenate(frost_edge))
    place(pane_mesh).visible_shadow = False

    # Schnee, der auf dem Glasdach nach unten gerutscht ist, und auf dem First
    cols = np.linspace(x0 - 0.08, x1 + 0.08, 34)
    for ye, sign in ((y0, -1), (y1, 1)):
        run, rise = ym - ye, RIDGE - EAVE
        normal = np.array([0, -rise * np.sign(run), abs(run)]) / math.hypot(run, rise)
        reach = 0.3 + 0.12 * np.sin(cols * 1.7 + sign) + 0.07 * np.sin(cols * 4.3 + 2 * sign)
        rows = np.linspace(-0.05, 1, 7)
        s = rows[:, None] * reach[None, :]
        base = np.stack([np.broadcast_to(cols, s.shape), ye + run * s, EAVE + rise * s], -1)
        thick = (0.1 * np.sin(np.clip(rows, 0, 1) * math.pi) ** 0.6 + 0.012)[:, None, None] * (1 + 0.25 * np.sin(cols * 2.9))[None, :, None]
        shell(roof_snow, base + normal * (0.035 + thick), base + normal * 0.03, 0)
    line = np.linspace(x0 + 0.05, x1 - 0.05, 30)
    tube(roof_snow, [(lx, ym, RIDGE + 0.06) for lx in line], 0.075 + 0.02 * np.sin(line * 3.3), 8)
    place(roof_snow.build("Schnee auf dem Pavillon", [SNOW], (0,)))

    # Innen: Lampenkugeln, Orangenbäumchen, ein Tisch für zwei
    inside, glow = Mesh(), Mesh()
    pav_lamps = []
    for lx in (x0 + 1.0, (x0 + x1) / 2, x1 - 1.0):
        tube(inside, [(lx, ym, RIDGE - 0.05), (lx, ym, 3.0)], [0.008, 0.008], 4, 0)
        ball(glow, (lx, ym, 2.88), 0.13, 0, 14)
        pav_lamps.append(lamp((lx, ym, 2.6), 0, (1.0, 0.62, 0.3), 0.22))
    for (tx, ty), size in zip(((x0 + 0.65, y1 - 0.6), (x0 + 0.7, y0 + 0.65), (x1 - 0.75, y1 - 0.65), ((x0 + x1) / 2 - 0.4, y1 - 0.5)), (1.0, 0.85, 0.9, 1.1)):
        tube(inside, [(tx, ty, 0.1), (tx, ty, 0.5)], [0.19 * size, 0.25 * size], 14, 1)
        tube(inside, [(tx, ty, 0.45), (tx + 0.03, ty, 0.9 * size), (tx, ty, 1.3 * size)], [0.035, 0.03, 0.025], 6, 2, steps=3)
        top = np.array([tx, ty, 1.55 * size])
        for off, r_ in (((0, 0, 0), 0.42), ((0.2, 0.1, 0.12), 0.28), ((-0.18, -0.1, 0.1), 0.3), ((0.02, 0.16, -0.12), 0.3)):
            ball(inside, top + np.array(off) * size, r_ * size, 3, 12)
        dirs = rng.normal(0, 1, (11, 3))
        dirs /= np.linalg.norm(dirs, axis=1)[:, None]
        balls(glow, top + dirs * 0.43 * size, 0.045, 1, 8)
    table = np.array([x1 - 1.3, y0 + 0.9, 0.0])
    tube(inside, [table + UP * 0.1, table + UP * 0.78], [0.035, 0.03], 8, 0)
    ball(inside, table + UP * 0.8, (0.42, 0.42, 0.022), 0, 20)
    ball(inside, table + UP * 0.1, (0.22, 0.22, 0.03), 0, 14)
    ball(glow, table + UP * 0.93, (0.03, 0.03, 0.06), 0, 8)
    pav_lamps.append(lamp(tuple(table + UP * 1.0), 0, (1.0, 0.55, 0.2), 0.06))
    place(inside.build("Im Pavillon", [IRON, clay, BARK, leaf], (3,)))
    place(glow.build("Lampen im Pavillon", [globe, fruit], (0, 1))).visible_shadow = False
    for ex in np.arange(x0 + 0.1, x1, 0.2):
        bulbs.append((ex, y0 - 0.07, EAVE - 0.1 - 0.07 * abs(math.sin(math.pi * (ex - x0) / 1.1))))
    for ey in np.arange(y0 + 0.1, y1, 0.2):
        bulbs.append((x1 + 0.07, ey, EAVE - 0.1 - 0.07 * abs(math.sin(math.pi * (ey - y0) / 1.13))))
    bulb_mesh = Mesh()
    balls(bulb_mesh, bulbs, 0.028, 0, 6)
    bm = bulb_mesh.build("Lichterkette", [garland], (0,))
    per_ball = bulb_mesh.count // len(bulbs)
    bm.attributes.new("an", "FLOAT", "POINT").data.foreach_set("value", np.repeat(rng.random(len(bulbs)), per_ball))
    place(bm).visible_shadow = False
    chain_lamps = [lamp((bx, ry - 0.3, 1.0), 0, (1.0, 0.6, 0.25), 0.3, reach=7) for bx in (x1 + 1.3, x1 + 4.0, x1 + 6.7)]
    for light in chain_lamps:
        light.data.use_shadow = False

    # Laternen im Schnee
    for lx, ly, size, energy in ((-0.72, -2.4, 1.0, 30), (1.5, -2.5, 0.85, 25), (1.3, 1.9, 0.9, 22), (x1 + 0.45, door[0] - 0.3, 0.8, 20), (-3.2, -0.2, 0.75, 18)):
        stand(lx, ly, float(snow_height(lx, ly)), size, energy)

    # Fußspuren: ihre vom Pavillon bis zu ihrem Platz liegen schon da, seine entstehen mit jedem Schritt
    print_mesh = Mesh()
    ball(print_mesh, (0, 0, 0), (0.06, 0.125, 0.012), 0, 12)
    print_mesh = print_mesh.build("Fußspur", [step_mat], (0,))
    way = np.array([(x1 + 0.5, door[0] + 0.5), (x1 + 0.8, 1.0), (x1 + 0.6, -0.2), (SHE_X[0] - 0.1, LINE_Y + 0.6), (SHE_X[0], LINE_Y)])
    dist = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))])
    for i, d in enumerate(np.arange(0.2, dist[-1] - 0.25, 0.42)):
        p = np.array([np.interp(d, dist, way[:, c]) for c in range(2)])
        q = np.array([np.interp(d + 0.1, dist, way[:, c]) for c in range(2)]) - p
        side = np.array([-q[1], q[0]]) / np.hypot(*q) * (0.085 if i % 2 else -0.085)
        place(print_mesh, (p[0] + side[0], p[1] + side[1], float(snow_height(p[0] + side[0], p[1] + side[1])) + 0.003), (0, 0, math.atan2(-q[0], q[1])))
    steps = []
    for at, walk, stride, size, turn in ((she_at, SHE_WALK, STRIDE_SHE, 1.0, 1), (he_at, (0, HE_WALK[1]), STRIDE_HE, 1.1, -1)):
        start = at(0)[0]
        before = [None, None]
        for f in range(walk[0], walk[1] + 8):
            x, act = at(f)[:2]
            for i in range(2):
                u = (abs(x - start) / stride + 0.5 * i) % 1.0
                if before[i] is not None and before[i] >= 0.6 > u and act > 0.25:
                    steps.append((f, x + turn * 0.3 * stride * act, LINE_Y + turn * (0.085 if i else -0.085) * size))
                before[i] = u
    step_obs = [(f, place(print_mesh, (sx, sy, 0.004), (0, 0, math.pi / 2), scale=0.0)) for f, sx, sy in steps]

    # ------------------------------------------------------------ Altstadt
    walls_mat = [plain("Putz hell", (0.36, 0.32, 0.26), 0.9), plain("Putz ocker", (0.34, 0.23, 0.12), 0.9), plain("Putz rot", (0.3, 0.16, 0.13), 0.9),
                 plain("Putz blau", (0.17, 0.21, 0.27), 0.9)]
    lit = [plain("Fenster warm", (1.0, 0.5, 0.13), 1, 0, 4.5), plain("Fenster hell", (1.0, 0.72, 0.36), 1, 0, 3.4), plain("Fenster rosa", (1.0, 0.42, 0.22), 1, 0, 3.0)]
    dark = plain("Fenster dunkel", (0.012, 0.02, 0.045), 0.15)
    town = Mesh()
    W, ROOF, LIT, DARK, CHIM = 0, 4, 5, 8, 9

    def house(cx, cy, wide_, deep, eave, pitch, turned, detail):
        """Giebelhaus. wide_ läuft am First entlang, deep quer dazu. turned: Der Giebel schaut zur Kamera."""
        c, s_ = (0.0, 1.0) if turned else (1.0, 0.0)
        jig = rng.uniform(-0.1, 0.1)
        c, s_ = c * math.cos(jig) - s_ * math.sin(jig), s_ * math.cos(jig) + c * math.sin(jig)
        to_world = lambda pts: np.asarray(pts, float) @ np.array([[c, s_, 0], [-s_, c, 0], [0, 0, 1]]) + np.array([cx, cy, 0])
        hw, hd, ridge = wide_ / 2, deep / 2, eave + deep / 2 * math.tan(pitch)
        wall = W + int(rng.integers(0, 4))
        town.add(to_world([(a, b, z) for a in (-hw, hw) for b in (-hd, hd) for z in (STREET, eave)]), CUBE, wall)
        town.add(to_world([(-hw, -hd, eave), (-hw, hd, eave), (-hw, 0, ridge), (hw, -hd, eave), (hw, hd, eave), (hw, 0, ridge)]), [(0, 1, 2), (3, 5, 4)], wall)
        o, drop = 0.45, 0.45 * math.tan(pitch)
        roof = [(-hw - o, -hd - o, eave - drop), (hw + o, -hd - o, eave - drop), (hw + o, 0, ridge + 0.12), (-hw - o, 0, ridge + 0.12),
                (-hw - o, hd + o, eave - drop), (hw + o, hd + o, eave - drop)]
        town.add(to_world(roof), [(0, 1, 2, 3), (3, 2, 5, 4)], ROOF)
        quads, attic = [], []
        if detail and rng.random() < 0.6:
            px, py = rng.uniform(-0.3, 0.3) * wide_, rng.choice((-1, 1)) * rng.uniform(0.1, 0.2) * deep
            top = ridge - abs(py) * math.tan(pitch)
            town.add(to_world([(px + a, py + b, z) for a in (-0.3, 0.3) for b in (-0.3, 0.3) for z in (top - 0.5, ridge + 0.8)]), CUBE, CHIM)
            town.add(to_world([(px + a, py + b, z) for a in (-0.38, 0.38) for b in (-0.38, 0.38) for z in (ridge + 0.8, ridge + 0.98)]), CUBE, ROOF)
        if not turned:  # Gauben in der Dachfläche, die zur Kamera schaut
            b0 = -0.6 * hd
            zf = eave + (hd + b0) * math.tan(pitch)
            for a in np.arange(-hw + 1.6, hw - 1.4, rng.uniform(2.6, 3.6)):
                town.add(to_world([(a + da, b, z) for da in (-0.65, 0.65) for b in (b0, b0 + 1.5 / math.tan(pitch) + 0.2) for z in (zf - 0.3, zf + 1.45)]), CUBE, wall)
                town.add(to_world([(a + da, b, z) for da in (-0.8, 0.8) for b in (b0 - 0.15, b0 + 1.5 / math.tan(pitch) + 0.2) for z in (zf + 1.45, zf + 1.62)]), CUBE, ROOF)
                attic.append([(a - 0.4, b0 - 0.04, zf + 0.25), (a + 0.4, b0 - 0.04, zf + 0.25), (a + 0.4, b0 - 0.04, zf + 1.2), (a - 0.4, b0 - 0.04, zf + 1.2)])
        for side in (-1, 1):  # Traufseiten
            for z in np.arange(eave - 2.0, eave - 2.0 - 3.0 * (4 if detail else 2), -3.0):
                for a in np.arange(-hw + 1.2, hw - 0.8, 2.1):
                    quads.append([(a, side * (hd + 0.05), z), (a + 0.95, side * (hd + 0.05), z), (a + 0.95, side * (hd + 0.05), z + 1.35), (a, side * (hd + 0.05), z + 1.35)])
        for side in (-1, 1):  # Giebelseiten, mit Dachfenster
            rows = [(z, np.arange(-hd + 1.1, hd - 0.9, 2.0)) for z in np.arange(eave - 2.0, eave - 2.0 - 3.0 * (4 if detail else 2), -3.0)]
            for z, places in rows:
                for b in places:
                    quads.append([(side * (hw + 0.05), b, z), (side * (hw + 0.05), b + 0.95, z), (side * (hw + 0.05), b + 0.95, z + 1.35), (side * (hw + 0.05), b, z + 1.35)])
            for z, places in ((eave + 0.6, (-1.9, 0.95)), (eave + 3.3, (-0.48,))):  # Fenster im Giebel
                if ridge - z > 2.6 + 1.5 * len(places):
                    for b in places:
                        attic.append([(side * (hw + 0.05), b, z), (side * (hw + 0.05), b + 0.95, z), (side * (hw + 0.05), b + 0.95, z + 1.35), (side * (hw + 0.05), b, z + 1.35)])
        for group, share in ((quads, 0.42), (attic, 0.62)):
            for q in group:
                town.add(to_world(q), [(0, 1, 2, 3)], LIT + int(rng.integers(0, 3)) if rng.random() < share else DARK)

    y = 23.0
    while y < 360:
        half, x = 80 + 1.3 * y, -(80 + 1.3 * y)
        while x < half:
            wide_, deep, turned = rng.uniform(7.5, 12.5), rng.uniform(8, 11), rng.random() < 0.55
            span = deep if turned else wide_
            cx, cy = x + span / 2, y + rng.uniform(-2.5, 2.5)
            x += span + rng.uniform(0.2, 3.2) * (1 + y / 150)
            if math.hypot(cx - TOWER[0], cy - TOWER[1]) < 9:
                continue
            pitch = math.radians(rng.uniform(47, 58))
            ridge = 2.4 - 0.028 * y + rng.normal(0, 1.8)
            house(cx, cy, wide_, deep, ridge - deep / 2 * math.tan(pitch), pitch, turned, y < 130)
        y += rng.uniform(11.5, 15) * (1 + y / 260)
    # ein paar Kirchtürme für die Silhouette
    for sx_, sy_, top, wide_ in ((-58, 120, 20, 6), (76, 170, 16, 7), (-130, 260, 22, 8), (30, 300, 14, 7), (TOWER[0] + (-70 if tall else 95), 95, 12, 6)):
        h = wide_ / 2
        town.add([(sx_ + a, sy_ + b, z) for a in (-h, h) for b in (-h, h) for z in (STREET, top - 9)], CUBE, W)
        town.add([(sx_ - h - 0.3, sy_ - h - 0.3, top - 9), (sx_ + h + 0.3, sy_ - h - 0.3, top - 9), (sx_ + h + 0.3, sy_ + h + 0.3, top - 9), (sx_ - h - 0.3, sy_ + h + 0.3, top - 9),
                  (sx_, sy_, top + 6)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], ROOF)
        town.add([(sx_ - 0.5, sy_ - h - 0.05, top - 13), (sx_ + 0.5, sy_ - h - 0.05, top - 13), (sx_ + 0.5, sy_ - h - 0.05, top - 11), (sx_ - 0.5, sy_ - h - 0.05, top - 11)], [(0, 1, 2, 3)], LIT)
    streets = [(-1500, -30, STREET), (1500, -30, STREET), (1500, 1500, STREET), (-1500, 1500, STREET)]
    town.add(streets, [(0, 1, 2, 3)], ROOF)
    place(town.build("Altstadt", walls_mat + [SNOW] + lit + [dark, brick], ()))

    # ------------------------------------------------------------ Uhrturm
    tx, ty = TOWER
    tower, face, hands = Mesh(), Mesh(), []
    top = CLOCK_Z + 3.2  # Gesims über der Uhr
    box(tower, (tx - 2.3, tx + 2.3), (ty - 2.3, ty + 2.3), (STREET, top), 0)
    box(tower, (tx - 2.6, tx + 2.6), (ty - 2.6, ty + 2.6), (top, top + 0.5), 0)
    box(tower, (tx - 2.6, tx + 2.6), (ty - 2.6, ty + 2.6), (CLOCK_Z - 3.3, CLOCK_Z - 2.9), 0)
    box(tower, (tx - 1.9, tx + 1.9), (ty - 1.9, ty + 1.9), (top + 0.5, top + 3.8), 0)
    box(tower, (tx - 2.2, tx + 2.2), (ty - 2.2, ty + 2.2), (top + 3.8, top + 4.2), 0)
    tower.add([(tx - 2.3, ty - 2.3, top + 4.2), (tx + 2.3, ty - 2.3, top + 4.2), (tx + 2.3, ty + 2.3, top + 4.2), (tx - 2.3, ty + 2.3, top + 4.2), (tx, ty, top + 12.2)],
              [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], 1)
    box(tower, (tx - 2.62, tx + 2.62), (ty - 2.62, ty + 2.62), (top + 0.5, top + 0.7), 1)
    for wx in (-1.0, 1.0):  # Schallfenster der Glockenstube
        box(tower, (tx + wx - 0.45, tx + wx + 0.45), (ty - 1.95, ty - 1.85), (top + 1.1, top + 3.1), 2)
    for wz in (CLOCK_Z - 5.6, CLOCK_Z - 9.4):  # schmale Fenster im Schaft
        box(tower, (tx - 0.35, tx + 0.35), (ty - 2.35, ty - 1.98), (wz, wz + 1.5), 4)
    tube(tower, [(tx, ty, top + 12.3), (tx, ty, top + 14.2)], [0.12, 0.04], 6, 3)
    ball(tower, (tx, ty, top + 14.3), 0.3, 3, 10)
    fy = ty - 2.38
    ring = [(tx + math.sin(a) * (CLOCK_R + 0.12), fy, CLOCK_Z + math.cos(a) * (CLOCK_R + 0.12)) for a in np.linspace(0, 2 * math.pi, 49)]
    tube(tower, ring, [0.14] * 49, 6, 3)
    turn_ = np.linspace(0, 2 * math.pi, 48, endpoint=False)
    face.add(np.vstack([[tx, fy, CLOCK_Z], np.stack([tx + np.sin(turn_) * CLOCK_R, np.full(48, fy), CLOCK_Z + np.cos(turn_) * CLOCK_R], -1)]),
             [(0, i + 1, (i + 1) % 48 + 1) for i in range(48)])
    for hour in range(12):
        a, long_ = hour * math.pi / 6, 0.42 if hour % 3 == 0 else 0.26
        d = np.array([math.sin(a), 0, math.cos(a)])
        side = np.array([math.cos(a), 0, -math.sin(a)]) * (0.075 if hour % 3 == 0 else 0.05)
        inner, outer = np.array([tx, fy - 0.03, CLOCK_Z]) + d * (CLOCK_R - 0.12 - long_), np.array([tx, fy - 0.03, CLOCK_Z]) + d * (CLOCK_R - 0.12)
        tower.add([inner - side, inner + side, outer + side, outer - side], [(0, 1, 2, 3)], 2)
    dial = plain("Zifferblatt", (1.0, 0.8, 0.5), 0.6)
    k = Nodes(dial.node_tree)
    dial_glow = k.value("Schein", 1.0)
    k.put(dial.node_tree.nodes["Principled BSDF"].inputs["Emission Color"], (1.0, 0.78, 0.46))
    k.put(dial.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"], dial_glow)
    slate = snowy("Schiefer", (0.03, 0.04, 0.06), (0.07, 0.09, 0.13), 1.0, 1.5, 0.6)
    tower_stone = plain("Turmstein", (0.1, 0.095, 0.115), 0.9)
    place(tower.build("Uhrturm", [tower_stone, slate, plain("Zeiger", (0.02, 0.018, 0.02), 0.5), gold, lit[1]], (3,)))
    place(face.build("Zifferblatt", [dial])).visible_shadow = False
    for length, width_ in ((CLOCK_R * 0.58, 0.2), (CLOCK_R * 0.86, 0.13)):
        hand = Mesh()
        hand.add([(-width_ / 2, 0, -0.25), (width_ / 2, 0, -0.25), (width_ / 4, 0, length), (-width_ / 4, 0, length)], [(0, 1, 2, 3)])
        hands.append(place(hand.build("Zeiger", [plain("Zeiger schwarz", (0.012, 0.012, 0.014), 0.5)]), (tx, fy - 0.07, CLOCK_Z)))
    clock_light = lamp((tx, fy - 4, CLOCK_Z), 0, (1.0, 0.78, 0.46), 1.5, reach=60)
    clock_light.data.use_shadow = False

    # ------------------------------------------------------------ Hügel am Horizont
    hills = Mesh()
    az = np.linspace(-1.5, 1.5, 150)
    crest = 6 + 16 * (0.5 + 0.5 * np.sin(az * 5.1 + 1)) * (0.6 + 0.4 * np.sin(az * 11 + 2)) + 8 * np.sin(az * 2.3 + 0.5)
    rings = [(560, np.full_like(az, STREET)), (700, STREET + 0.55 * (crest - STREET)), (840, crest), (1000, np.full_like(az, STREET))]
    grid = np.stack([np.stack([np.sin(az) * r_, np.cos(az) * r_, z]) for r_, z in rings], 0).transpose(0, 2, 1)
    idx = np.arange(grid.shape[0] * grid.shape[1]).reshape(grid.shape[:2])
    hills.add(grid.reshape(-1, 3), np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4))
    place(hills.build("Hügel", [plain("Hügel", (0.05, 0.065, 0.12), 0.95)], (0,)))

    # ------------------------------------------------------------ Himmel, Sterne und Dunst
    star_mat = plain("Stern", (0.95, 0.95, 1.0), 1, 0, 7)
    stars = Mesh()
    turn_, lift = rng.uniform(0, 2 * math.pi, 900), np.arcsin(rng.uniform(0.05, 0.97, 900))
    dome = np.stack([np.cos(turn_) * np.cos(lift), np.sin(turn_) * np.cos(lift), np.sin(lift)], -1) * 1050
    for size in (0.5, 0.8, 1.2):
        balls(stars, dome[rng.random(len(dome)) < (0.45 if size < 1 else 0.12)], size, 0, 4)
    place(stars.build("Sterne", [star_mat])).visible_shadow = False

    world = bpy.data.worlds.new("Silvesternacht über der Stadt")
    scene.world = world
    world.use_nodes = True
    k = Nodes(world.node_tree)
    look = k.new("ShaderNodeTexCoord").outputs["Generated"]
    sep = k.new("ShaderNodeSeparateXYZ")
    k.put(sep.inputs[0], look)
    night = k.ramp(sep.outputs["Z"], [(0.0, (0.07, 0.05, 0.13)), (1.0, (0.003, 0.004, 0.02)), (0.1, (0.03, 0.03, 0.1)), (0.34, (0.008, 0.011, 0.046))])
    rays = k.new("ShaderNodeLightPath")
    k.put(world.node_tree.nodes["Background"].inputs[0], k.mix(rays.outputs["Is Camera Ray"], (0.09, 0.13, 0.3), night))
    k.put(world.node_tree.nodes["Background"].inputs[1], k.blend(rays.outputs["Is Camera Ray"], 0.3, 1.0))

    fog = Mesh()
    fog.add(np.array([(a, b, c) for a in (-900, 900) for b in (BACK + 4, 1000) for c in (STREET, 70)], float), CUBE)
    haze = bpy.data.materials.new("Dunst")
    haze.use_nodes = True
    haze.node_tree.nodes.clear()
    k = Nodes(haze.node_tree)
    fog_out, vol = k.new("ShaderNodeOutputMaterial"), k.new("ShaderNodeVolumePrincipled")
    k.put(fog_out.inputs["Volume"], vol.outputs[0])
    vol.inputs["Color"].default_value = (0.75, 0.72, 1.0, 1)
    vol.inputs["Anisotropy"].default_value = 0.4
    sep = k.new("ShaderNodeSeparateXYZ")
    k.put(sep.inputs[0], k.new("ShaderNodeNewGeometry").outputs["Position"])
    k.put(vol.inputs["Density"], k.remap(sep.outputs["Z"], 30, STREET + 4, 0.0002, 0.0034))
    vol.inputs["Emission Color"].default_value = (1.0, 0.5, 0.3, 1)  # Schein der Stadt
    k.put(vol.inputs["Emission Strength"], k.remap(sep.outputs["Z"], 4, STREET, 0.0, 0.0011))
    place(fog.build("Dunst", [haze])).display_type = "WIRE"

    # ------------------------------------------------------------ Licht
    moon = sun("Mondlicht", (0.5, 0.62, -0.6), (0.6, 0.72, 1.0), 0.34, 0.06)
    moon.volume_factor = 0.3
    sun("Himmelslicht", (0.1, 0.25, -1), (0.45, 0.55, 1.0), 0.12, 0.8)
    from_fire = Vector((MEET_X, LINE_Y, 0)) - Vector((FIRE_X, FIRE_Y, FIRE_Z + 0.55 * FIRE_H))
    fire_light = sun("Feuerwerkslicht", from_fire, (1, 1, 1), 0.0, 0.2)
    fire_light.volume_factor = 0.25
    fire_fill = sun("Feuerwerkslicht von oben", (0.0, 0.15, -1), (1, 1, 1), 0.0, 0.6)
    fire_fill.use_shadow = False

    # ------------------------------------------------------------ Feuerwerk
    # Takt in der Schleife, Art, Farbe, Ort quer (-1 bis 1), Höhe (0 bis 1), Größe. Die erste Bombe zündet genau zum Kuss.
    bombs = [(KISS - SHOW, "chrysantheme", "gold", 0.05, 0.5, 46), (2, "paeonie", "tuerkis", -0.5, 0.75, 30), (18, "paeonie", "rosa", -0.7, 0.25, 26),
             (26, "knistern", "silber", 0.45, 0.12, 20), (34, "ring", "tuerkis", 0.65, 0.6, 32), (44, "paeonie", "rot", -0.2, 0.15, 22),
             (52, "weide", "gold", -0.55, 0.9, 46), (60, "paeonie", "violett", 0.25, 0.4, 30), (68, "paeonie", "gruen", 0.9, 0.2, 22),
             (76, "palme", "orange", -0.85, 0.5, 30), (84, "paeonie", "silber", 0.05, 0.95, 34), (92, "chrysantheme", "rosa", 0.55, 0.3, 32),
             (98, "paeonie", "gold", -0.35, 0.55, 34), (104, "ring", "rot", 0.8, 0.75, 28), (110, "paeonie", "tuerkis", -0.75, 0.12, 22),
             (116, "knistern", "violett", 0.3, 0.08, 18)]
    fw = Feuerwerk(seed=24, strength=10.0, thick=0.34)
    for beat, kind, color, u, v, size in bombs:
        bx, by = FIRE_X + u * FIRE_W, FIRE_Y + rng.uniform(-16, 20)
        # Wer in der Schleife vor dem Kuss an der Reihe ist, zündet erst in der Schleife zum ersten Mal: Die erste Bombe gehört dem Kuss.
        fw.shell(kind, color, (bx, by, FIRE_Z + v * FIRE_H), size, FILM + beat, LOOP, first=FILM + beat if beat < KISS - SHOW else None,
                 launch=(FIRE_X + 0.5 * u * FIRE_W + rng.uniform(-5, 5), by - 12, -16.0), rise=36)
    fw.thick = 0.55
    for beat, color, u, v, size in ((16, "gold", -2.1, 0.5, 12), (50, "rosa", 1.7, 0.4, 11), (84, "gruen", 2.6, 0.7, 12), (108, "silber", -1.3, 0.3, 10)):
        fw.shell("paeonie", color, (FIRE_X + u * FIRE_W * (2.2 if tall else 1.0), 520.0, 26 + 30 * v), size, FILM + beat, LOOP, light=0.0)
    fw.build()

    world_parts.update(garland=garland, pav_lamps=pav_lamps, chain_lamps=chain_lamps, steps=step_obs, hands=hands, dial=dial_glow, clock_light=clock_light,
                       fire=(fire_light, fire_fill), fw=fw)


STROKES = (KISS, KISS + 34, KISS + 68)  # Glockenschläge der Turmuhr, der dritte fällt auf den Gruß bei 9,6 s


def animate_world(f, phase):
    w = world_parts
    for name, value in (("Phase", phase * 3),):
        socket = w["garland"].node_tree.nodes[name].outputs[0]
        socket.default_value = value
        key(socket, "default_value", f)
    for i, light in enumerate(w["pav_lamps"]):
        light.data.energy = (26 if i == 3 else 120) * (1 + 0.03 * math.sin(phase * 2 + i) + 0.02 * math.sin(phase * 5 + 2 * i))
        key(light.data, "energy", f)
    for i, light in enumerate(w["chain_lamps"]):
        light.data.energy = 16 * (1 + 0.1 * math.sin(phase * 3 + i * 2))
        key(light.data, "energy", f)
    animate_lanterns(f, phase)
    for born, ob in w["steps"]:
        ob.scale = (sm(born, born + 3, f),) * 3
        key(ob, "scale", f)
    # Turmuhr: Der große Zeiger rückt auf die Zwölf, mit jedem Glockenschlag leuchtet das Zifferblatt auf
    minute = -math.radians(24) * (1 - sm(90, KISS - 6, f)) - math.radians(3) * math.exp(-max(f - KISS + 6, 0) / 3) * math.sin(max(f - KISS + 6, 0) * 1.2)
    for hand, angle in zip(w["hands"], (minute / 12, minute)):
        hand.rotation_euler = (0, angle, 0)
        key(hand, "rotation_euler", f)
    chime = sum(math.exp(-(f - s_) / 9) for s_ in STROKES if f >= s_) * (1 - sm(FILM - 24, FILM, f))
    w["dial"].default_value = 1.0 + 1.6 * chime
    w["clock_light"].data.energy = 900 * (1 + chime)
    key(w["dial"], "default_value", f), key(w["clock_light"].data, "energy", f)
    # Feuerwerk und sein Licht: von hinten als Streiflicht, von oben als weiche Aufhellung
    rgb = w["fw"].animate(f)
    strength = float(rgb.max())
    for data, power in zip(w["fire"], (1.5, 0.35)):
        data.color = tuple(0.65 * rgb / strength + 0.35) if strength > 1e-4 else (1, 1, 1)  # etwas entsättigt, sonst färbt eine einzelne Bombe alles ein
        data.energy = power * strength / (1 + 0.25 * strength)
        key(data, "color", f), key(data, "energy", f)


if ONLY == "figuren":
    floor = Mesh()
    floor.add([(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [(0, 1, 2, 3)])
    place(floor.build("Boden", [SNOW]))
    scene.world = bpy.data.worlds.new("Probe")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.07, 0.14, 1)
    sun("Vorn", (-0.4, 1, -0.6), (1.0, 0.85, 0.7), 2.6, 0.2)
    sun("Hinten", (0.6, -1, -0.5), (0.5, 0.65, 1.0), 1.6, 0.2)
else:
    build_world()

# ---------------------------------------------------------------- Kamera und Ablauf
# Bild, Ort der Kamera, Blickziel, Brennweite, Blende. Erst nah bei ihr, dann im Bogen zurück zu beiden, zum Kuss wieder
# etwas näher und zuletzt zurück und hinauf zum Schlussbild.
S0, C, Y = SHE_X[0], MEET_X, LINE_Y
if tall:
    SHOTS = [(0, (S0 + 1.6, Y - 1.9, 1.47), (S0 - 0.02, Y, 1.42), 42, 1.6), (56, (S0 + 1.8, Y - 2.2, 1.5), (S0, Y, 1.4), 40, 1.8),
             (104, (C + 2.9, Y - 5.2, 1.55), (C + 1.7, Y, 1.2), 30, 2.8), (160, (C + 0.6, Y - 5.4, 1.5), (C + 0.15, Y, 1.25), 32, 2.8),
             (222, (C + 0.35, Y - 4.4, 1.5), (C, Y, 1.35), 36, 2.8), (262, (C + 0.4, Y - 5.6, 1.6), (C, Y, 1.9), 31, 5.0),
             (312, tuple(END), tuple(AIM_END), LENS_END, 9.0)]
else:
    SHOTS = [(0, (S0 + 1.75, Y - 1.75, 1.47), (S0 - 0.05, Y, 1.47), 46, 1.6), (56, (S0 + 2.0, Y - 2.0, 1.5), (S0, Y, 1.45), 44, 1.8),
             (112, (C + 2.6, Y - 4.4, 1.55), (C + 1.0, Y, 1.25), 30, 2.8), (168, (C + 1.1, Y - 4.6, 1.5), (C + 0.15, Y, 1.3), 34, 2.8),
             (222, (C + 0.7, Y - 3.9, 1.5), (C, Y, 1.38), 38, 2.8), (262, (C + 1.0, Y - 5.0, 1.6), (C - 0.1, Y, 1.7), 33, 5.0),
             (312, tuple(END), tuple(AIM_END), LENS_END, 9.0)]
cam, cam_data = camera()
cam_data.dof.use_dof = True
VIEW = os.environ.get("KUSS_BLICK")
wanted = {int(x) + d for x in opt.frames.split(",") for d in (-1, 0, 1)} if opt.frames else None
times = [shot[0] for shot in SHOTS]
prev = None
for f in range(FILM + LOOP + 1):
    if wanted is not None and f not in wanted:
        continue
    phase = 2 * math.pi * (f - FILM) / LOOP
    animate_couple(f, phase)
    if world_parts:
        animate_world(f, phase)
    t = min(f, times[-1])
    pos, look = Vector(spline([(s_[0], s_[1]) for s_ in SHOTS], t)), Vector(spline([(s_[0], s_[2]) for s_ in SHOTS], t))
    lens, stop = (float(spline([(s_[0], (s_[i], 0, 0)) for s_ in SHOTS], t)[0]) for i in (3, 4))
    if tall:
        # Das Hochformat ist zu schmal für beide, solange sie weit auseinander sind: Die Kamera schwenkt von ihr zu ihm
        # und folgt ihm, bis sie sich treffen.
        follow = sm(58, 82, f) * (1 - 0.5 * sm(128, 158, f))
        side = (she_at(f)[0] * (1 - follow) + he_at(f)[0] * follow - look.x) * (1 - sm(150, 172, f))
        pos.x, look.x = pos.x + side, look.x + side
    if VIEW:
        v = [float(x) for x in VIEW.split(",")]
        pos, look, lens, stop = Vector(v[:3]), Vector(v[3:6]), v[6], 8.0
    quat = (look - pos).to_track_quat("-Z", "Y")
    e = quat.to_euler("XYZ", prev) if prev else quat.to_euler()
    prev = e
    cam.location, cam.rotation_euler, cam_data.lens = pos, e, lens
    cam_data.dof.focus_distance, cam_data.dof.aperture_fstop = (look - pos).length if f < 262 else (Vector((C, Y, 1.4)) - pos).length, stop
    key(cam, "location", f), key(cam, "rotation_euler", f), key(cam_data, "lens", f)
    key(cam_data.dof, "focus_distance", f), key(cam_data.dof, "aperture_fstop", f)

if os.environ.get("KUSS_PROBE"):  # Abstand der Köpfe beim Kuss und im Schlussbild
    for f in (KISS + 1, FILM):
        if wanted is None or f in wanted:
            scene.frame_set(f)
            a, b = (fig["head"].matrix_world @ Vector((0, 0, 0.13)) for fig in (she, he))
            print(f"PROBE Bild {f}: Kopfabstand {(a - b).length:.3f}, sie {tuple(round(c, 3) for c in a)}, er {tuple(round(c, 3) for c in b)}")

render(exposure=0.6, fog_end=700)

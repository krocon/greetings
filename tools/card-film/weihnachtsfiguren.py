"""Weihnachtsmann, Rentier, Schlitten, Geschenkesack und Päckchen aus Filz, gemeinsam für mehrere Karten.

Die Datei legt beim Import nur Materialien und Funktionen an und stellt nichts in die Szene. Sie braucht bausteine.py,
eine Szene holt sich beides so:

    from bausteine import *
    from weihnachtsfiguren import *

Jede Funktion liefert ein Wörterbuch. "root" ist ein Leerobjekt am Boden, das man frei setzen, drehen und skalieren
kann, die übrigen Einträge sind die beweglichen Teile. Eine Einheit ist ein Meter, alle Figuren schauen nach -y.
Gelenke drehen um ihre eigene x-Achse nach vorn und hinten: Ein negativer Wert hebt ein Bein oder einen Arm nach vorn.
"""
from bausteine import *  # noqa: F403  bringt auch bpy, math, np, Matrix und Vector mit

__all__ = ["santa", "reindeer", "sit", "sleigh", "gift_sack", "present", "PAPERS", "RIBBONS"]

# ---------------------------------------------------------------- Farben und Materialien
S_RED, S_FUR, S_BEARD = (0.6, 0.03, 0.035), (0.86, 0.84, 0.78), (0.9, 0.88, 0.84)
S_SKIN, S_NOSE, S_CHEEK = (0.78, 0.47, 0.34), (0.8, 0.34, 0.27), (0.86, 0.4, 0.36)
S_BOOT, S_GLOVE = (0.028, 0.024, 0.024), (0.9, 0.88, 0.82)
R_FUR, R_DARK, R_CREAM = (0.34, 0.2, 0.115), (0.17, 0.1, 0.065), (0.8, 0.72, 0.6)
R_HOOF, R_MOUTH = (0.035, 0.028, 0.026), (0.42, 0.12, 0.12)
JUTE, JUTE_DARK = (0.4, 0.25, 0.12), (0.1, 0.06, 0.035)

_LEATHER = plain("Leder schwarz", (0.02, 0.018, 0.016), 0.45)
_BUCKLE = plain("Schnalle", (0.9, 0.6, 0.2), 0.25, 0.9)
_SOLE = plain("Sohle", (0.075, 0.048, 0.03), 0.8)
_BEAD = plain("Knopfauge", (0.008, 0.008, 0.01), 0.06)
_EYE_WHITE = plain("Augenweiss", (0.9, 0.9, 0.86), 0.25)
_SPARK = plain("Glanzlicht", (1.0, 1.0, 1.0), 1, 0, 2.5)
_ANTLER = plain("Geweih Filz", (0.5, 0.4, 0.27), 0.8, sheen=0.4)
_HARNESS = plain("Geschirr rot", (0.45, 0.02, 0.035), 0.6, sheen=0.3)
_BELL = plain("Schelle gold", (0.95, 0.66, 0.25), 0.28, 0.9)
_LACQUER = plain("Schlitten Lack", (0.36, 0.014, 0.028), 0.32)
_SLED_GOLD = plain("Schlitten Gold", (0.88, 0.58, 0.2), 0.28, 0.9)
_SLED_WOOD = plain("Schlitten Holz", (0.2, 0.1, 0.05), 0.6)
_CUSHION = plain("Polster", (0.02, 0.11, 0.06), 0.9, sheen=0.12)
_CORD = plain("Kordel", (0.75, 0.5, 0.16), 0.6, sheen=0.3)

PAPERS = [plain("Papier rot", (0.62, 0.05, 0.06), 0.5), plain("Papier blau", (0.08, 0.25, 0.5), 0.5), plain("Papier gold", (0.85, 0.6, 0.1), 0.4, 0.4),
          plain("Papier grün", (0.08, 0.36, 0.17), 0.5), plain("Papier rosa", (0.85, 0.4, 0.5), 0.5), plain("Papier weiss", (0.88, 0.86, 0.8), 0.5)]
RIBBONS = [plain("Band gold", (0.9, 0.62, 0.15), 0.3, 0.6), plain("Band weiss", (0.9, 0.88, 0.82), 0.4), plain("Band rot", (0.7, 0.04, 0.06), 0.4)]


# ---------------------------------------------------------------- Helfer
def _rel(blobs, origin):
    """Verschiebt Filzteile, die in den Maßen der ganzen Figur stehen, in die eines Gelenks."""
    return [(tuple(np.asarray(b[0], float) - np.asarray(origin, float)), *b[1:]) for b in blobs]


def _along(a, b, radii, color, squash=(1, 1, 1)):
    """Filzteile in einer Reihe von a nach b, die Dicke läuft durch radii."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    return [(tuple(a + (b - a) * t), tuple(r * np.asarray(squash, float)), color) for t, r in zip(np.linspace(0, 1, len(radii)), radii)]


def _part(name, blobs, voxel, loc, parent, rot=(0, 0, 0)):
    ob = felt(name, blobs, voxel, loc, rot)
    ob.parent = parent
    return ob


def _empty(name, loc, parent):
    ob = place(None, loc, parent=parent)
    ob.name = name
    return ob


def _box(out, center, size, mat=0, turn=None):
    c, h = np.asarray(center, float), np.asarray(size, float) / 2
    v = np.array([(sx, sy, sz) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], float) * h
    if turn is not None:
        v = v @ np.asarray(turn).T
    out.add(v + c, [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]], mat)


def _band(out, center, rx, ry, height, thick, mat=0, n=48, axis=None):
    """Flaches Band um eine Ellipse, etwa ein Gürtel. Mit axis (3x3) liegt es schräg im Raum."""
    th = np.linspace(0, 2 * math.pi, n, endpoint=False)
    ring = np.array([[((rx + d) * math.cos(a), (ry + d) * math.sin(a), h) for d, h in ((0, -height / 2), (thick, -height / 2), (thick, height / 2), (0, height / 2))] for a in th])
    if axis is not None:
        ring = ring @ np.asarray(axis).T
    idx = np.arange(n * 4).reshape(n, 4)
    nxt = np.roll(idx, -1, 0)
    out.add(ring.reshape(-1, 3) + np.asarray(center, float), np.stack([idx, np.roll(idx, -1, 1), np.roll(nxt, -1, 1), nxt], -1).reshape(-1, 4), mat)


def _frame(direction):
    """Drehmatrix, deren z-Achse in die Richtung zeigt."""
    z = np.asarray(direction, float)
    z = z / np.linalg.norm(z)
    x = np.cross((0, 1, 0), z) if abs(z[1]) < 0.9 else np.cross((1, 0, 0), z)
    x /= np.linalg.norm(x)
    return np.stack([x, np.cross(z, x), z], 1)


# ---------------------------------------------------------------- Weihnachtsmann
_S_HIP, _S_UP = 0.6, 0.6  # Höhe der Hüftgelenke und des Oberkörpers
_S_TORSO = [((0, 0, 0.03), (0.33, 0.3, 0.2)), ((0, -0.02, 0.3), (0.4, 0.38, 0.36)), ((0, 0, 0.56), (0.33, 0.29, 0.24))]


def _belly_front(z):
    """Wie weit der Bauch in der Höhe z (über der Hüfte) nach vorn reicht."""
    return min(c[1] - r[1] * math.sqrt(1 - ((z - c[2]) / r[2]) ** 2) for c, r in _S_TORSO if abs(z - c[2]) < r[2])


def santa(name="Weihnachtsmann", upper=True, hat=True, flop=1):
    """Weihnachtsmann, etwa 1,8 m bis zum Scheitel, mit Mütze knapp 2 m. Der Ursprung liegt am Boden zwischen den Stiefeln.

    upper=False baut nur die Beine. flop: Seite, auf die der Mützenzipfel fällt (1 nach +x, -1 nach -x).
    Liefert root, legs (je hip, knee, foot), up (Oberkörper, dreht um die Hüfte), torso, arms (je shoulder, elbow, hand),
    head, eyes, brows, hat, hat_tip (Zipfel mit Bommel, dreht um den Knick), bobble (Ort der Bommel im Zipfel),
    hat_line (Mittellinie des Zipfels als Liste aus Ort und Dicke, in den Maßen des Zipfels)
    und hull, die Körperteile als Ellipsoide (Mitte, Radien) in den Maßen von root, etwa um etwas herumzuwickeln.
    """
    root = _empty(name, (0, 0, 0), None)
    parts = dict(root=root, legs=[], arms=[], hull=[])
    for sx in (-1, 1):
        hip = _part(name + " Oberschenkel", [((0, 0, -0.1), (0.15, 0.16, 0.19), S_RED), ((0, 0, -0.23), (0.135, 0.145, 0.13), S_RED)], 0.016, (sx * 0.16, 0, _S_HIP), root)
        knee = _part(name + " Unterschenkel", [((0, 0, -0.03), (0.135, 0.14, 0.11), S_RED), ((0, 0, -0.115), (0.135, 0.14, 0.052), S_FUR), ((0, 0, -0.18), (0.1, 0.105, 0.1), S_BOOT)],
                     0.012, (0, 0, -0.27), hip)
        foot = _part(name + " Stiefel", [((0, -0.075, -0.035), (0.1, 0.17, 0.07), S_BOOT), ((0, 0.015, -0.03), (0.095, 0.1, 0.075), S_BOOT)], 0.012, (0, 0, -0.22), knee)
        sole = Mesh()
        ball(sole, (0, -0.065, -0.095), (0.108, 0.19, 0.02), 0, 16)
        place(sole.build(name + " Sohle", [_SOLE], (0,)), parent=foot)
        parts["legs"].append(dict(hip=hip, knee=knee, foot=foot))
        parts["hull"] += [((sx * 0.16, 0, 0.42), (0.15, 0.16, 0.3)), ((sx * 0.16, -0.03, 0.14), (0.12, 0.17, 0.15))]
    if not upper:
        return parts

    up = _empty(name + " Oberkörper", (0, 0, _S_UP), root)
    blobs = [(c, r, S_RED) for c, r in _S_TORSO]
    blobs += [((-0.22, 0, 0.64), (0.14, 0.16, 0.12), S_RED), ((0.22, 0, 0.64), (0.14, 0.16, 0.12), S_RED)]
    blobs += [((0, 0, -0.035), (0.41, 0.38, 0.075), S_FUR), ((0, -0.02, 0.8), (0.2, 0.2, 0.07), S_FUR)]  # Pelzsaum und Kragen
    for z in np.linspace(-0.02, 0.7, 10):  # Pelzleiste vorn
        blobs.append(((0, _belly_front(float(np.clip(z, -0.16, 0.79))) + 0.02, z), (0.055, 0.045, 0.06), S_FUR))
    torso = _part(name + " Rumpf", blobs, 0.016, (0, 0, 0), up)
    belt = Mesh()
    bz = 0.24
    wide = math.sqrt(1 - ((bz - 0.3) / 0.36) ** 2)
    _band(belt, (0, -0.02, bz), 0.4 * wide - 0.008, 0.38 * wide - 0.008, 0.085, 0.03, 0)
    front = -0.02 - 0.38 * wide - 0.03
    for a, b in (((-0.07, -0.058), (0.07, -0.058)), ((0.07, -0.058), (0.07, 0.058)), ((0.07, 0.058), (-0.07, 0.058)), ((-0.07, 0.058), (-0.07, -0.058))):
        tube(belt, [(a[0], front, bz + a[1]), (b[0], front, bz + b[1])], [0.014, 0.014], 6, 1)
    for x, z in ((-0.07, -0.058), (0.07, -0.058), (0.07, 0.058), (-0.07, 0.058)):
        ball(belt, (x, front, bz + z), 0.016, 1, 8)
    tube(belt, [(-0.07, front - 0.004, bz), (0.035, front - 0.006, bz)], [0.008, 0.008], 5, 1)
    place(belt.build(name + " Gürtel", [_LEATHER, _BUCKLE], (1,)), parent=up)
    parts.update(up=up, torso=torso)
    parts["hull"] += [(tuple(np.add(c, (0, 0, _S_UP))), r) for c, r in _S_TORSO]
    parts["hull"] += [((0, 0, _S_UP - 0.035), (0.41, 0.38, 0.075)), ((-0.22, 0, _S_UP + 0.64), (0.14, 0.16, 0.12)), ((0.22, 0, _S_UP + 0.64), (0.14, 0.16, 0.12))]

    for sx in (-1, 1):
        shoulder = _part(name + " Oberarm", [((0, 0, -0.07), (0.105, 0.115, 0.14), S_RED), ((0, 0, -0.2), (0.1, 0.108, 0.12), S_RED)], 0.014, (sx * 0.37, 0, 0.66), up)
        elbow = _part(name + " Unterarm", [((0, 0, -0.02), (0.1, 0.105, 0.09), S_RED), ((0, 0, -0.12), (0.095, 0.1, 0.1), S_RED), ((0, 0, -0.205), (0.118, 0.122, 0.055), S_FUR)],
                      0.012, (0, 0, -0.27), shoulder)
        hand = _part(name + " Handschuh", [((0, 0, -0.07), (0.07, 0.055, 0.085), S_GLOVE), ((0, -0.055, -0.045), (0.028, 0.045, 0.03), S_GLOVE)], 0.009, (0, 0, -0.245), elbow)
        parts["arms"].append(dict(shoulder=shoulder, elbow=elbow, hand=hand))
        parts["hull"].append(((sx * 0.37, 0, _S_UP + 0.52), (0.115, 0.125, 0.27)))

    face = [
        ((0, 0, 0.14), (0.2, 0.195, 0.2), S_SKIN), ((0, 0.05, 0.13), (0.205, 0.18, 0.2), S_BEARD),
        ((0, -0.205, 0.105), (0.058, 0.055, 0.052), S_NOSE), ((-0.105, -0.15, 0.1), (0.06, 0.05, 0.05), S_CHEEK), ((0.105, -0.15, 0.1), (0.06, 0.05, 0.05), S_CHEEK),
        ((0, -0.13, -0.02), (0.2, 0.12, 0.12), S_BEARD), ((0, -0.17, -0.12), (0.175, 0.11, 0.14), S_BEARD), ((0, -0.19, -0.26), (0.12, 0.09, 0.12), S_BEARD),
        ((0, -0.2, -0.36), (0.065, 0.06, 0.075), S_BEARD), ((-0.17, -0.07, 0.06), (0.06, 0.09, 0.12), S_BEARD), ((0.17, -0.07, 0.06), (0.06, 0.09, 0.12), S_BEARD),
        ((-0.075, -0.212, 0.03), (0.09, 0.042, 0.04), S_BEARD, -0.3, "Y"), ((0.075, -0.212, 0.03), (0.09, 0.042, 0.04), S_BEARD, 0.3, "Y"),
    ]
    head = _part(name + " Kopf", face, 0.008, (0, 0, 0.84), up)
    eyes, brows = [], []
    for sx in (-1, 1):
        eye = Mesh()
        ball(eye, (0, 0, 0), 0.025, 0, 14)
        ball(eye, (sx * 0.004 + 0.006, -0.019, 0.009), 0.0055, 1, 6)
        eyes.append(place(eye.build(name + " Auge", [_BEAD, _SPARK], (0, 1)), (sx * 0.077, -0.178, 0.178), parent=head))
        brows.append(_part(name + " Braue", [((0, 0, 0), (0.052, 0.022, 0.02), S_BEARD)], 0.006, (sx * 0.082, -0.163, 0.238), head, (0, sx * 0.25, 0)))
    parts.update(head=head, eyes=eyes, brows=brows)
    parts["hull"] += [((0, 0, _S_UP + 0.98), (0.21, 0.2, 0.2)), ((0, -0.16, _S_UP + 0.68), (0.19, 0.13, 0.25))]
    if not hat:
        return parts

    # Mütze: Pelzrand, Kegel und ein Zipfel, der zur Seite fällt
    brim = [((0.178 * math.cos(a), 0.178 * math.sin(a), 0.01 * math.sin(a)), 0.056, S_FUR) for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)]
    cone = [((0, 0, 0.03), 0.165, S_RED), ((flop * 0.01, 0.01, 0.12), 0.15, S_RED), ((flop * 0.03, 0.02, 0.21), 0.125, S_RED), ((flop * 0.07, 0.02, 0.29), 0.1, S_RED)]
    knick = np.array((flop * 0.1, 0.02, 0.32))
    tail_ = [((flop * 0.11, 0.02, 0.33), 0.088, S_RED), ((flop * 0.17, 0.02, 0.37), 0.074, S_RED), ((flop * 0.25, 0.01, 0.375), 0.06, S_RED), ((flop * 0.32, 0.0, 0.34), 0.05, S_RED),
             ((flop * 0.37, -0.01, 0.27), 0.042, S_RED), ((flop * 0.39, -0.015, 0.2), 0.036, S_RED)]
    bobble = np.array((flop * 0.4, -0.02, 0.13))
    cap = _part(name + " Mütze", brim + cone, 0.01, (0, 0.012, 0.272), head)
    tip = _part(name + " Zipfel", _rel(tail_ + [(tuple(bobble), 0.07, S_FUR)], knick), 0.009, tuple(knick), cap)
    parts.update(hat=cap, hat_tip=tip, bobble=tuple(bobble - knick))
    at = np.array((0, 0.012, _S_UP + 0.84 + 0.272))
    parts["hull"].append((tuple(at), (0.236, 0.236, 0.06)))
    parts["hull"] += [(tuple(at + c), (r, r, r)) for c, r, _ in cone]
    parts["hat_line"] = [(tuple(np.asarray(c) - knick), r) for c, r, _ in tail_]
    return parts


# ---------------------------------------------------------------- Rentier
_R_HIP = np.array((0.0, 0.42, 0.95))  # Drehpunkt des Rumpfs, hinten über den Hinterbeinen
_R_NECK = np.array((0.0, -0.5, 1.1))  # Halsansatz
_R_HEAD = np.array((0.0, -0.26, 0.42))  # Kopfgelenk, vom Halsansatz aus


def _eye(r, pupil):
    """Augapfel, dessen Pupille nach -y schaut. Wer das Auge dreht, verschiebt die Pupille."""
    out = Mesh()
    u, v = np.linspace(0, math.pi, 15), np.linspace(0, 2 * math.pi, 18, endpoint=False)
    g = np.stack([np.outer(np.sin(u), np.cos(v)), -np.outer(np.cos(u), np.ones(18)), np.outer(np.sin(u), np.sin(v))], -1) * r
    idx = np.arange(15 * 18).reshape(15, 18)
    nxt = np.roll(idx, -1, 1)
    quads = np.stack([idx[:-1], idx[1:], nxt[1:], nxt[:-1]], -1)
    dark = int(round(pupil / math.pi * 14))
    out.add(g, quads[:dark].reshape(-1, 4), 1)
    out.add(g, quads[dark:].reshape(-1, 4), 0)
    return out.build("Auge", [_EYE_WHITE, _BEAD], (0, 1))


def _lid(r, color_mat):
    """Lid als Kugelkappe über dem Auge. Um x gedreht: etwa -0.5 offen, 0.5 halb, 1.45 zu."""
    out = Mesh()
    u, v = np.linspace(0, math.radians(86), 9), np.linspace(0, 2 * math.pi, 18, endpoint=False)
    g = np.stack([np.outer(np.sin(u), np.cos(v)), np.outer(np.sin(u), np.sin(v)), np.outer(np.cos(u), np.ones(18))], -1) * r
    idx = np.arange(9 * 18).reshape(9, 18)
    nxt = np.roll(idx, -1, 1)
    out.add(g, np.stack([idx[:-1], idx[1:], nxt[1:], nxt[:-1]], -1).reshape(-1, 4), 0)
    return out.build("Lid", [color_mat], (0,))


_LID = plain("Lid Rentier", (0.27, 0.155, 0.09), 0.95, sheen=0.7)
_EYE_R = 0.043
_eye_mesh, _lid_mesh = None, None


def reindeer(name="Rentier", harness=True, nose=(0.09, 0.05, 0.045), antlers=1.0):
    """Rentier auf vier Beinen, Schulterhöhe etwa 1,2 m. Der Ursprung liegt am Boden unter dem Bauch.

    nose: Farbe der Nase. Ihr Leuchten ist der Eintrag nose_glow (Stärke, default_value, lässt sich als Keyframe setzen).
    antlers: Größe des Geweihs, 0 lässt es weg.
    Liefert root, body (dreht um die Hüfte, für das Sitzen), neck, head, jaw (um x: positiv öffnet), ears (um y wackeln),
    eyes (drehen verschiebt die Pupille), lids (um x: -0.5 offen, 0.5 halb, 1.45 zu), tail, nose, nose_glow,
    legs als Liste vorn links, vorn rechts, hinten links, hinten rechts (je hip, knee, hoof)
    und antler_lines, die Stangen und Enden des Geweihs als Linienzüge in den Maßen des Kopfs.
    """
    global _eye_mesh, _lid_mesh
    if _eye_mesh is None:
        _eye_mesh, _lid_mesh = _eye(_EYE_R, 1.02), _lid(_EYE_R * 1.09, _LID)
    root = _empty(name, (0, 0, 0), None)
    body = _part(name + " Rumpf", _rel([
        ((0, 0.0, 0.98), (0.25, 0.46, 0.27), R_FUR), ((0, -0.38, 1.0), (0.235, 0.24, 0.3), R_FUR), ((0, 0.4, 1.0), (0.24, 0.25, 0.27), R_FUR),
        ((0, -0.3, 1.17), (0.15, 0.2, 0.1), R_FUR), ((0, 0.05, 1.2), (0.12, 0.4, 0.07), R_DARK),
        ((0, -0.56, 0.96), (0.15, 0.11, 0.2), R_CREAM), ((0, -0.5, 0.8), (0.11, 0.1, 0.12), R_CREAM),
        ((0, 0.0, 0.79), (0.18, 0.36, 0.1), R_CREAM), ((0, 0.6, 1.0), (0.13, 0.06, 0.15), R_CREAM),
    ], _R_HIP), 0.02, tuple(_R_HIP), root)
    tail = _part(name + " Schwanz", [((0, 0.03, -0.02), (0.055, 0.06, 0.085), R_CREAM), ((0, 0.015, 0.03), (0.05, 0.05, 0.05), R_FUR)], 0.012, (0, 0.22, 0.13), body)

    legs = []
    for front in (True, False):
        for sx in (-1, 1):
            if front:
                joint = np.array((sx * 0.14, -0.36, 0.86))
                thigh = [((0, 0, -0.02), (0.1, 0.12, 0.14), R_FUR), ((0, 0, -0.18), (0.075, 0.085, 0.14), R_FUR), ((0, 0, -0.33), (0.06, 0.065, 0.1), R_FUR)]
                knee_at, lean = (0, 0, -0.4), 0.0
            else:
                joint = np.array((sx * 0.15, 0.4, 0.88))
                thigh = [((0, 0.02, 0.0), (0.11, 0.16, 0.17), R_FUR), ((0, 0.05, -0.17), (0.08, 0.1, 0.14), R_FUR), ((0, 0.07, -0.32), (0.06, 0.07, 0.1), R_FUR)]
                knee_at, lean = (0, 0.08, -0.4), -0.06
            hip = _part(name + " Schenkel", thigh, 0.014, tuple(joint - _R_HIP), body)
            knee = _part(name + " Lauf", [((0, 0, -0.03), (0.055, 0.06, 0.08), R_FUR), ((0, lean * 0.45, -0.17), (0.045, 0.05, 0.12), R_DARK), ((0, lean * 0.85, -0.31), (0.045, 0.05, 0.075), R_DARK)],
                         0.011, knee_at, hip)
            floor_ = joint[2] + knee_at[2] - 0.38
            hoof = _part(name + " Huf", [((0, -0.015, -floor_ / 2), (0.056, 0.07, floor_ / 2 + 0.004), R_HOOF), ((0, 0, 0.012), (0.056, 0.06, 0.035), R_CREAM)], 0.009, (0, lean, -0.38), knee)
            legs.append(dict(hip=hip, knee=knee, hoof=hoof))

    neck_to = _R_HEAD
    neck_blobs = _along((0, 0, 0), neck_to, [0.17, 0.148, 0.128, 0.115], R_FUR, (0.85, 1, 1))
    neck_blobs += _along(np.array((0, -0.07, -0.05)), neck_to * 0.8 + (0, -0.06, -0.06), [0.11, 0.1, 0.085], R_CREAM)
    neck = _part(name + " Hals", neck_blobs, 0.014, tuple(_R_NECK - _R_HIP), body)
    if harness:
        gear = Mesh()
        _band(gear, neck_to * 0.3, 0.15, 0.172, 0.05, 0.018, 0, axis=_frame(neck_to))
        turn = _frame(neck_to)
        for a in np.linspace(math.radians(-150), math.radians(-30), 5):
            ball(gear, neck_to * 0.3 + turn @ np.array((0.18 * math.cos(a), 0.2 * math.sin(a), -0.04)), 0.027, 1, 10)
        place(gear.build(name + " Halsband", [_HARNESS, _BELL], (1,)), parent=neck)
        girth = Mesh()
        _band(girth, (0, -0.22, 0.99) - _R_HIP, 0.243, 0.292, 0.045, 0.014, 0, axis=_frame((0, 1, 0)))
        place(girth.build(name + " Gurt", [_HARNESS]), parent=body)

    head = _part(name + " Kopf", [
        ((0, -0.02, 0.06), (0.135, 0.16, 0.135), R_FUR), ((0, -0.2, 0.012), (0.095, 0.15, 0.082), R_FUR), ((0, -0.3, 0.005), (0.086, 0.08, 0.072), R_CREAM),
        ((-0.085, -0.07, 0.0), (0.07, 0.09, 0.08), R_FUR), ((0.085, -0.07, 0.0), (0.07, 0.09, 0.08), R_FUR), ((0, -0.03, 0.165), (0.075, 0.08, 0.045), R_DARK),
    ], 0.01, tuple(neck_to), neck)
    jaw = _part(name + " Unterkiefer", [((0, -0.12, -0.018), (0.062, 0.115, 0.033), R_CREAM), ((0, -0.13, 0.008), (0.045, 0.09, 0.014), R_MOUTH)], 0.008, (0, -0.1, -0.05), head)
    nose_mat = plain(name + " Nase", nose, 0.35)
    nose_bsdf = nose_mat.node_tree.nodes["Principled BSDF"]
    nose_bsdf.inputs["Emission Color"].default_value = (*nose, 1)
    snout = Mesh()
    ball(snout, (0, 0, 0), (0.052, 0.038, 0.04), 0, 14)
    nose_ob = place(snout.build(name + " Nase", [nose_mat], (0,)), (0, -0.372, 0.028), parent=head)
    eyes, lids, ears = [], [], []
    for sx in (-1, 1):
        at = (sx * 0.098, -0.118, 0.092)
        eyes.append(place(_eye_mesh, at, (0, 0, sx * 0.42), parent=head))
        lids.append(place(_lid_mesh, at, (-0.5, 0, sx * 0.42), parent=head))
        spark = Mesh()
        ball(spark, (0, 0, 0), 0.0065, 0, 10)
        place(spark.build("Glanzlicht", [_SPARK], (0,)), (at[0] + sx * 0.02 + 0.008, at[1] - 0.037, at[2] + 0.017), parent=head)
        ears.append(_part(name + " Ohr", [((0, 0, 0.085), (0.047, 0.024, 0.095), R_FUR), ((0, -0.014, 0.085), (0.028, 0.012, 0.065), R_CREAM)], 0.007, (sx * 0.115, 0.03, 0.12), head, (0, sx * 1.0, 0)))
    lines = []
    if antlers:
        horn = Mesh()
        for sx in (-1, 1):
            base = np.array((sx * 0.065, 0.03, 0.16))
            beam = [base + np.array(p) * antlers for p in ((0, 0, 0), (sx * 0.07, 0.07, 0.14), (sx * 0.17, 0.16, 0.33), (sx * 0.25, 0.17, 0.56), (sx * 0.27, 0.08, 0.76), (sx * 0.22, -0.04, 0.9))]
            tube(horn, beam, np.array([0.032, 0.03, 0.027, 0.023, 0.018, 0.008]) * antlers ** 0.5, 7, 0, steps=4)
            lines.append(beam)
            for start, end in ((0, (sx * 0.03, -0.2, 0.12)), (1, (sx * 0.2, -0.1, 0.3)), (2, (sx * 0.34, 0.33, 0.45)), (3, (sx * 0.42, 0.26, 0.74)), (4, (sx * 0.4, 0.05, 0.98))):
                end = base + np.array(end) * antlers
                tine = [beam[start], (beam[start] + end) / 2 + np.array((0, 0, 0.04 * antlers)), end]
                tube(horn, tine, np.array([0.024, 0.019, 0.008]) * antlers ** 0.5, 6, 0, steps=3)
                lines.append(tine)
        place(horn.build(name + " Geweih", [_ANTLER], (0,)), parent=head)
    return dict(root=root, body=body, neck=neck, head=head, jaw=jaw, ears=ears, eyes=eyes, lids=lids, tail=tail, nose=nose_ob,
                nose_glow=nose_bsdf.inputs["Emission Strength"], legs=legs, antler_lines=lines)


def sit(deer, pitch=0.95, seat=0.0):
    """Setzt ein Rentier wie einen Hund hin: Rumpf aufgerichtet, Hinterbeine angezogen, Vorderbeine nach unten.

    pitch: wie weit sich der Rumpf aufrichtet (Bogenmaß). seat: Höhe der Sitzfläche über dem Ursprung.
    """
    deer["body"].location = (0, 0.42, seat + 0.38)
    deer["body"].rotation_euler = (-pitch, 0, 0)
    deer["neck"].rotation_euler = (pitch * 0.72, 0, 0)
    deer["head"].rotation_euler = (pitch * 0.2, 0, 0)
    for i, leg in enumerate(deer["legs"]):
        if i < 2:
            leg["hip"].rotation_euler, leg["knee"].rotation_euler = (pitch - 0.25, 0, 0), (0.2, 0, 0)
        else:
            leg["hip"].rotation_euler, leg["knee"].rotation_euler = (pitch - 1.0, 0, 0), (2.3, 0, 0)
            leg["hoof"].rotation_euler = (-1.3, 0, 0)


# ---------------------------------------------------------------- Schlitten
def sleigh(name="Schlitten"):
    """Großer Schlitten ohne Kutscher, 3,2 m lang, 1,3 m breit, innen hohl mit Sitzbank. Die Spitze zeigt nach -y.

    Liefert root, floor (Höhe des Bodens), seat (Höhe der Bank), rim (Oberkante der beiden Seitenwände als Linienzüge)
    und dash (Oberkante des Bugs), etwa um Girlanden daran aufzuhängen.
    """
    P = lambda u, s, z: (s, -u, z)  # u nach vorn, s zur Seite
    W, T = 0.6, 0.045
    out = Mesh()  # 0 Lack, 1 Gold, 2 Holz, 3 Polster
    for s in (-W - 0.03, W + 0.03):
        pts = [(-1.48, 0.44), (-1.4, 0.12), (-1.0, 0.0), (1.0, 0.0), (1.5, 0.16), (1.8, 0.56), (1.72, 0.98), (1.46, 1.04), (1.36, 0.86), (1.5, 0.75)]
        tube(out, [P(u, s, z) for u, z in pts], [0.036] * len(pts), 8, 1, steps=6)
        for u in (-0.95, -0.1, 0.8):
            tube(out, [P(u, s, 0.0), P(u * 0.96, s * 0.95, 0.52)], [0.028, 0.028], 6, 1)
    us = np.linspace(-1.25, 1.2, 40)
    top = 0.95 + 0.62 * smooth(-0.25, -1.25, us) ** 1.3 + 0.4 * smooth(0.35, 1.2, us) ** 1.6
    bottom = 0.46 + 0.1 * (us / 1.25) ** 2
    rim = []
    for side in (-1, 1):
        ring = np.array([[P(u, side * W, b), P(u, side * W, t), P(u, side * (W - T), t), P(u, side * (W - T), b)] for u, b, t in zip(us, bottom, top)])
        idx = np.arange(len(us) * 4).reshape(-1, 4)
        nxt = np.roll(idx, -1, 1)
        out.add(ring.reshape(-1, 3), np.concatenate([np.stack([idx[:-1], nxt[:-1], nxt[1:], idx[1:]], -1).reshape(-1, 4), [idx[0][::-1], idx[-1]]]), 0)
        edge = [P(u, side * (W - T / 2), t + 0.01) for u, t in zip(us, top)]
        tube(out, edge, [0.034] * len(edge), 7, 1)
        rim.append(np.array(edge))
        # goldene Ranke auf der Außenwand
        curl = [(-0.85, 0.82), (-0.55, 1.0), (-0.2, 0.86), (0.1, 0.66), (0.45, 0.74), (0.62, 0.92), (0.5, 1.02), (0.4, 0.92)]
        tube(out, [P(u, side * (W + 0.012), z) for u, z in curl], [0.016, 0.02, 0.022, 0.022, 0.02, 0.017, 0.013, 0.008], 6, 1, steps=5)

    def wall(profile, mat=0):
        """Wand quer zwischen den Seiten entlang eines Profils (u, z), nach außen gewölbt."""
        ring = np.array([[P(u, -W, z), P(u, W, z), P(u + d, W, z + 0.01), P(u + d, -W, z + 0.01)] for (u, z), d in zip(profile, np.linspace(T, T * 0.6, len(profile)) * np.sign(profile[0][0]))])
        idx = np.arange(len(profile) * 4).reshape(-1, 4)
        nxt = np.roll(idx, -1, 1)
        out.add(ring.reshape(-1, 3), np.concatenate([np.stack([idx[:-1], nxt[:-1], nxt[1:], idx[1:]], -1).reshape(-1, 4), [idx[0][::-1], idx[-1]]]), mat)

    back = [(-1.25, 0.5), (-1.26, 0.9), (-1.29, 1.25), (-1.36, 1.5), (-1.47, 1.63), (-1.58, 1.62), (-1.62, 1.54)]
    bow = [(1.2, 0.5), (1.23, 0.85), (1.3, 1.12), (1.42, 1.3), (1.55, 1.37), (1.66, 1.33), (1.68, 1.24)]
    wall(back), wall(bow)
    for profile in (back, bow):
        tube(out, [P(profile[-1][0], s, profile[-1][1]) for s in (-W, W)], [0.05, 0.05], 8, 1)
        for s in (-W, W):
            ball(out, P(profile[-1][0], s, profile[-1][1]), 0.075, 1, 10)
    floor = 0.52
    _box(out, P(-0.02, 0, floor - 0.03), (2 * W - T, 2.5, 0.06), 2)
    seat = 0.92
    _box(out, P(-0.72, 0, (floor + seat) / 2 - 0.03), (2 * W - 2 * T, 0.6, seat - floor - 0.06), 2)
    ball(out, P(-0.72, 0, seat - 0.02), (W - T - 0.02, 0.3, 0.075), 3, 16)
    me = out.build(name, [_LACQUER, _SLED_GOLD, _SLED_WOOD, _CUSHION], (1, 3))
    root = _empty(name, (0, 0, 0), None)
    place(me, parent=root)
    dash = np.array([P(bow[-2][0], s, bow[-2][1] + 0.05) for s in np.linspace(-W, W, 9)])
    return dict(root=root, floor=floor, seat=seat + 0.05, rim=rim, dash=dash)


# ---------------------------------------------------------------- Geschenke
def present(w, d, h, paper, ribbon, name="Geschenk"):
    """Päckchen mit Band und Schleife als Netz (noch nicht in der Szene), der Ursprung liegt mitten unter dem Boden."""
    out = Mesh()
    _box(out, (0, 0, h / 2), (w, d, h), 0)
    _box(out, (0, 0, h / 2), (w * 0.17, d * 1.02, h * 1.02), 1)
    _box(out, (0, 0, h / 2), (w * 1.02, d * 0.17, h * 1.02), 1)
    size = min(w, d) * 0.22
    for sx in (-1, 1):
        part = Mesh()
        ball(part, (0, 0, 0), (size, size * 0.45, size * 0.55), 0, 10)
        out.add(part.v[0] @ np.array(Matrix.Rotation(sx * 0.5, 3, "Y")).T + np.array((sx * size * 0.85, 0, h + size * 0.5)), part.f, 2)
    ball(out, (0, 0, h + size * 0.35), size * 0.4, 2, 8)
    return out.build(name, [paper, ribbon, ribbon], (2,))


def gift_sack(name="Geschenkesack", gifts=True):
    """Offener Jutesack, 1 m hoch, oben schauen Päckchen heraus. Liefert root, sack und presents (die Päckchen)."""
    root = _empty(name, (0, 0, 0), None)
    blobs = [((0, 0, 0.38), (0.48, 0.44, 0.4), JUTE), ((0.04, 0.02, 0.66), (0.37, 0.34, 0.24), JUTE), ((-0.2, -0.1, 0.24), (0.3, 0.3, 0.25), JUTE),
             ((0.22, 0.1, 0.24), (0.3, 0.3, 0.25), JUTE), ((0.04, 0.02, 0.86), (0.25, 0.23, 0.05), JUTE_DARK)]
    blobs += [((0.04 + 0.27 * math.cos(a), 0.02 + 0.25 * math.sin(a), 0.86 + 0.03 * math.sin(2 * a)), 0.062, JUTE) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)]
    sack = _part(name, blobs, 0.02, (0, 0, 0), root)
    cord = Mesh()
    _band(cord, (0.04, 0.02, 0.74), 0.34, 0.31, 0.03, 0.02, 0, n=32)
    tube(cord, [(0.04, -0.31, 0.74), (0.1, -0.4, 0.6), (0.07, -0.43, 0.45)], [0.014] * 3, 6, 0, steps=4)
    tube(cord, [(0.04, -0.31, 0.74), (-0.04, -0.41, 0.62), (-0.1, -0.44, 0.5)], [0.014] * 3, 6, 0, steps=4)
    place(cord.build(name + " Kordel", [_CORD], (0,)), parent=root)
    presents = []
    if gifts:
        for (w, d, h, paper, ribbon), loc, rot in (((0.3, 0.26, 0.34, 0, 0), (-0.06, 0.06, 0.78), (0.25, -0.2, 0.4)), ((0.24, 0.24, 0.28, 3, 1), (0.2, -0.04, 0.8), (-0.2, 0.35, -0.5)),
                                                   ((0.2, 0.16, 0.36, 2, 2), (0.0, -0.14, 0.76), (-0.45, 0.1, 0.2)), ((0.18, 0.18, 0.2, 1, 0), (0.16, 0.16, 0.86), (0.3, 0.3, 1.0))):
            presents.append(place(present(w, d, h, PAPERS[paper], RIBBONS[ribbon]), loc, rot, parent=root))
    return dict(root=root, sack=sack, presents=presents)

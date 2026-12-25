"""Feuerwerk für die Kartenfilme: Raketen steigen auf, Bomben zerplatzen zu Sternen, die auseinanderfliegen und sinken.

Alle Leuchtspuren liegen als dünne Röhren in einem einzigen Netz. Jede Röhre folgt der ganzen Flugbahn eines Sterns,
das Material zeigt davon je Bild nur das Stück hinter dem Kopf. Bewegt wird nichts, nur der Knoten "Bild" läuft mit.
Mit period=LOOP zündet eine Bombe alle LOOP Bilder wieder, die Schleife am Filmende geht dann von selbst nahtlos auf.

    from feuerwerk import Feuerwerk
    fw = Feuerwerk(seed=3)
    fw.shell("paeonie", "rot", (0, 220, 70), 30, frame=FILM + 10, period=LOOP, launch=(4, 225, 0))
    fw.build()
    ... und je Bild:  rgb = fw.animate(f)   # setzt das Bild und liefert das Licht aller brennenden Bomben

Arten: paeonie (Kugel aus kurzen Sternen), chrysantheme (lange Schweife), weide (sinkt golden herab), ring (Ring mit
kleinem Kern in zweiter Farbe), palme (wenige dicke Arme), knistern (viele kurze Blitze). Farben stehen in FARBEN.
Maße in Metern, Zeiten in Bildern.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bausteine import *  # noqa: E402,F403  bringt auch bpy, math, np und Vector mit

_UP = np.array([0, 0, 1.0])
_ONCE = 4800  # "Periode" einer Bombe, die nur einmal zündet: länger als jeder Film
ATTRIBUTES = ("geboren", "dauer", "periode", "ab", "s", "schweif", "hell", "glitzer", "zufall")

FARBEN = {
    "rot": (1.0, 0.06, 0.03), "gruen": (0.06, 1.0, 0.14), "gold": (1.0, 0.6, 0.17), "violett": (0.42, 0.28, 1.0),
    "rosa": (1.0, 0.22, 0.55), "tuerkis": (0.12, 0.9, 0.85), "silber": (0.85, 0.92, 1.0), "orange": (1.0, 0.36, 0.06),
    "weiss": (1.0, 0.94, 0.86), "blau": (0.15, 0.35, 1.0),
}
ROCKET = (1.0, 0.7, 0.38)


def fire_material(name="Feuerwerk", strength=10.0):
    """Leuchtet ohne zu verdecken (Licht wird addiert). Die Attribute je Punkt:

    geboren, dauer, periode: Zündbild, Brenndauer und Abstand der Wiederholung, alles in Bildern
    ab: vor diesem Bild bleibt die Spur dunkel
    s: Zeitpunkt auf der Flugbahn von 0 (Start) bis 1 (Verlöschen)
    schweif: Länge des Schweifs als Anteil der Brenndauer
    hell, glitzer, zufall: Helligkeit, Anteil des Funkelns gegen Ende, Zufallszahl für das Funkeln
    """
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

    def attribute(name_, output="Fac"):
        node = n.new("ShaderNodeAttribute")
        node.attribute_name = name_
        return node.outputs[output]

    def ramp(value, lo, hi):
        node = n.new("ShaderNodeMapRange")
        node.interpolation_type = "SMOOTHSTEP"
        node.inputs["From Min"].default_value, node.inputs["From Max"].default_value = lo, hi
        l.new(value, node.inputs[0])
        return node.outputs[0]

    frame = n.new("ShaderNodeValue")
    frame.name = "Bild"
    period = attribute("periode")
    # Bilder seit der letzten Zündung. Das Zehnfache der Periode hält den Wert vor dem Teilen positiv.
    local = calc("MODULO", calc("ADD", calc("SUBTRACT", frame.outputs[0], attribute("geboren")), calc("MULTIPLY", period, 10.0)), period)
    age = calc("DIVIDE", local, attribute("dauer"))
    behind = calc("SUBTRACT", age, attribute("s"))  # so lange ist der Kopf hier schon vorbei
    along = calc("DIVIDE", behind, attribute("schweif"))  # 0 am Kopf, 1 am Ende des Schweifs
    inside = calc("MULTIPLY", calc("GREATER_THAN", behind, 0.0), calc("LESS_THAN", along, 1.0))
    rest = calc("MAXIMUM", calc("SUBTRACT", 1.0, calc("MAXIMUM", along, 0.0)), 0.0)
    head = calc("POWER", rest, 10.0)
    shape = calc("MULTIPLY", inside, calc("MULTIPLY_ADD", head, 1.0, calc("MULTIPLY", calc("POWER", rest, 1.5), 0.8)))
    # Kurz nach der Zündung liegen alle Sterne übereinander. Dort gedämpft, sonst steht statt des Blitzes ein weißer Ball am Himmel.
    fade = calc("MULTIPLY", calc("SUBTRACT", 1.0, ramp(age, 0.5, 1.0)), calc("MULTIPLY_ADD", calc("POWER", ramp(age, 0.0, 0.25), 2.0), 0.9, 0.1))
    flick = calc("MULTIPLY", calc("POWER", calc("MAXIMUM", calc("SINE", calc("MULTIPLY_ADD", local, 2.3, calc("MULTIPLY", attribute("zufall"), 60.0))), 0.0), 2.0), 2.4)
    sparkle = calc("MULTIPLY_ADD", calc("MULTIPLY", attribute("glitzer"), ramp(age, 0.25, 0.5)), calc("SUBTRACT", flick, 1.0), 1.0)
    shown = calc("GREATER_THAN", frame.outputs[0], attribute("ab"))
    light = calc("MULTIPLY", calc("MULTIPLY", shape, fade), calc("MULTIPLY", calc("MULTIPLY", sparkle, attribute("hell")), shown))

    white = n.new("ShaderNodeMix")
    white.data_type = "RGBA"
    l.new(calc("MULTIPLY", head, 0.2), white.inputs[0])
    l.new(attribute("Farbe", "Color"), white.inputs[6])
    white.inputs[7].default_value = (1.0, 0.95, 0.88, 1)
    glow, clear, both, out = (n.new(kind) for kind in ("ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeAddShader", "ShaderNodeOutputMaterial"))
    l.new(white.outputs[2], glow.inputs["Color"])
    l.new(calc("MULTIPLY", light, strength), glow.inputs["Strength"])
    l.new(clear.outputs[0], both.inputs[0])
    l.new(glow.outputs[0], both.inputs[1])
    l.new(both.outputs[0], out.inputs["Surface"])
    mat.surface_render_method = "BLENDED"
    mat.use_backface_culling = False
    return mat


class Feuerwerk:
    """Sammelt Raketen und Bomben, baut daraus ein Netz und liefert je Bild das Licht, das sie werfen."""

    def __init__(self, seed=1, strength=10.0, thick=0.38, name="Feuerwerk"):
        """thick ist der Radius einer Leuchtspur in Metern: etwa ein Tausendstel der Entfernung zur Kamera."""
        self.rng = np.random.default_rng(seed)
        self.name, self.thick = name, thick
        self.material = fire_material(name, strength)
        self.mesh, self.values, self.colors, self.flashes = Mesh(), {a: [] for a in ATTRIBUTES}, [], []

    # ------------------------------------------------------------ Bausteine
    def trails(self, paths, color, born, life, period=0, first=None, tail=0.15, bright=1.0, glitter=0.0, thick=1.0, sides=3):
        """Leuchtspuren entlang von Bahnen der Form (Anzahl, Punkte, 3). Die Punkte liegen in gleichen Zeitabständen
        zwischen Zündung und Verlöschen. born und life dürfen je Bahn verschieden sein."""
        paths = np.asarray(paths, float)
        count, points = paths.shape[:2]
        heading = paths[:, -1] - paths[:, 0]
        heading /= np.linalg.norm(heading, axis=1)[:, None] + 1e-9
        ref = np.where(np.abs(heading[:, 2:3]) < 0.9, _UP, np.array([1.0, 0, 0]))
        u = np.cross(heading, ref)
        u /= np.linalg.norm(u, axis=1)[:, None]
        v = np.cross(heading, u)
        th = np.linspace(0, 2 * math.pi, sides, endpoint=False)
        ring = np.cos(th)[None, :, None] * u[:, None, :] + np.sin(th)[None, :, None] * v[:, None, :]
        verts = paths[:, :, None, :] + ring[:, None, :, :] * (self.thick * thick)
        idx = np.arange(count * points * sides).reshape(count, points, sides)
        nxt = np.roll(idx, -1, 2)
        self.mesh.add(verts.reshape(-1, 3), np.stack([idx[:, :-1], nxt[:, :-1], nxt[:, 1:], idx[:, 1:]], -1).reshape(-1, 4))

        each = lambda value: np.repeat(np.broadcast_to(np.asarray(value, float), (count,)), points * sides)
        born = np.broadcast_to(np.asarray(born, float), (count,))
        period = period or _ONCE
        start = born - period if first is None else np.full(count, float(first))
        row = {"geboren": each(born), "dauer": each(life), "periode": each(period), "ab": each(start - 0.5),
               "s": np.tile(np.repeat(np.linspace(0, 1, points), sides), count), "schweif": each(tail), "hell": each(bright),
               "glitzer": each(glitter), "zufall": np.repeat(self.rng.random(count * points), sides)}
        for name in ATTRIBUTES:
            self.values[name].append(row[name])
        self.colors.append(np.tile(np.array([*color, 1.0]), (count * points * sides, 1)))

    def directions(self, count, jitter=0.5):
        """Gleichmäßig über die Kugel verteilte Richtungen, leicht verwackelt und zufällig gedreht."""
        i = np.arange(count) + 0.5
        lift, turn = np.arccos(1 - 2 * i / count), math.pi * (1 + 5 ** 0.5) * i
        d = np.stack([np.cos(turn) * np.sin(lift), np.sin(turn) * np.sin(lift), np.cos(lift)], -1)
        d += self.rng.normal(0, jitter / math.sqrt(count), (count, 3))
        spin = np.array(Matrix.Rotation(self.rng.uniform(0, 6.28), 3, "Z") @ Matrix.Rotation(self.rng.uniform(0, 3.14), 3, "X"))
        d = d @ spin.T
        return d / np.linalg.norm(d, axis=1)[:, None]

    def fly(self, center, dirs, reach, frames, drag=0.9, gravity=4.0, points=13):
        """Bahnen von Sternen, die mit Luftwiderstand auseinanderfliegen und sinken. reach: Weg nach frames Bildern."""
        t = np.linspace(0, frames / FPS, points)
        out = (1 - np.exp(-t / drag)) / (1 - math.exp(-t[-1] / drag))
        fall = gravity * drag * (t - drag * (1 - np.exp(-t / drag)))
        reach = np.broadcast_to(np.asarray(reach, float), (len(dirs),))
        center = np.asarray(center, float)
        if center.ndim == 2:  # jeder Stern hat seinen eigenen Startpunkt
            center = center[:, None, :]
        return center + dirs[:, None, :] * (reach[:, None, None] * out[None, :, None]) - _UP * fall[None, :, None]

    def rocket(self, launch, target, frame, rise=34, period=0, first=None):
        """Rakete, die von launch aufsteigt und im Bild frame bei target ankommt."""
        launch, target = np.asarray(launch, float), np.asarray(target, float)
        u = np.linspace(0, 1, 18)
        way = target - launch
        side = np.cross(way, self.rng.normal(0, 1, 3))
        side /= np.linalg.norm(side)
        sway = 0.012 * np.linalg.norm(way) * np.sin(u * 9 + self.rng.uniform(0, 6.28)) * u * (1 - u) * 4
        path = launch + np.outer(1 - (1 - u) ** 1.7, way) + np.outer(sway, side)
        start = frame - rise
        self.trails(path[None], ROCKET, start, rise, period, None if first is None else first - rise, tail=0.25, bright=0.32, glitter=0.7, thick=0.8)

    # ------------------------------------------------------------ Bomben
    def shell(self, kind, color, center, radius, frame, period=0, first=None, launch=None, rise=34, second="weiss", light=1.0):
        """Eine Bombe: kind und color siehe oben, center ist der Ort, radius die Größe, frame das Zündbild.

        period: Abstand in Bildern, in dem sie wieder zündet (0 = nur einmal). first: frühestes Bild, in dem eine
        Wiederholung zu sehen ist (Vorgabe: eine Periode vor frame). launch: Startplatz der Rakete, ohne ihn gibt es keine.
        """
        center, rgb = np.asarray(center, float), FARBEN[color] if isinstance(color, str) else tuple(color)
        common = dict(period=period, first=first)
        vary = lambda count, spread: frame_life * self.rng.uniform(1 - spread, 1, count)
        if kind == "paeonie":
            count, frame_life = int(100 + radius), 62
            paths = self.fly(center, self.directions(count), radius * self.rng.normal(1, 0.05, count), frame_life, 0.85, 3.5)
            self.trails(paths, rgb, frame, vary(count, 0.18), tail=0.13, **common)
        elif kind == "chrysantheme":
            count, frame_life = int(90 + radius), 74
            paths = self.fly(center, self.directions(count), radius * self.rng.normal(1, 0.05, count), frame_life, 1.0, 4.0)
            self.trails(paths, rgb, frame, vary(count, 0.15), tail=0.38, bright=0.7, glitter=0.45, thick=0.9, **common)
        elif kind == "weide":
            count, frame_life = int(70 + radius), 100
            paths = self.fly(center, self.directions(count), radius * self.rng.normal(1, 0.07, count), frame_life, 1.25, 7.0, 17)
            self.trails(paths, rgb, frame, vary(count, 0.12), tail=0.55, bright=0.6, glitter=0.8, thick=0.9, **common)
        elif kind == "ring":
            count, frame_life = 56, 60
            turn = np.linspace(0, 2 * math.pi, count, endpoint=False)
            tilt = np.array(Matrix.Rotation(self.rng.uniform(0.7, 1.25), 3, "X") @ Matrix.Rotation(self.rng.uniform(-0.5, 0.5), 3, "Y"))
            dirs = np.stack([np.cos(turn), np.sin(turn), np.zeros(count)], -1) @ tilt.T
            self.trails(self.fly(center, dirs, radius, frame_life, 0.85, 3.5), rgb, frame, vary(count, 0.1), tail=0.16, bright=1.5, thick=1.3, **common)
            core = self.fly(center, self.directions(60), 0.42 * radius * self.rng.normal(1, 0.08, 60), 48, 0.7, 3.0)
            self.trails(core, FARBEN[second], frame, 48 * self.rng.uniform(0.8, 1, 60), tail=0.2, bright=0.9, glitter=0.6, **common)
        elif kind == "palme":
            arms, frame_life = self.directions(10, 0.9), 84
            arms[:, 2] = np.abs(arms[:, 2]) * 0.6 + 0.25  # die Arme steigen zuerst und fallen dann über
            dirs = np.repeat(arms, 6, 0) + self.rng.normal(0, 0.035, (60, 3))
            paths = self.fly(center, dirs / np.linalg.norm(dirs, axis=1)[:, None], radius * self.rng.uniform(0.82, 1.05, 60), frame_life, 1.1, 6.0, 15)
            self.trails(paths, rgb, frame, vary(60, 0.12), tail=0.6, bright=0.75, glitter=0.5, thick=1.25, **common)
        elif kind == "knistern":
            count, frame_life = int(70 + 2 * radius), 20
            dirs = self.directions(count, 2.0)
            start = center + dirs * (radius * self.rng.uniform(0.15, 0.95, count))[:, None]
            paths = self.fly(start, dirs, 0.14 * radius, frame_life, 0.3, 2.0, 5)
            self.trails(paths, rgb, frame + self.rng.uniform(0, 26, count), vary(count, 0.4), tail=0.7, bright=1.3, glitter=1.0, thick=0.8,
                        period=period, first=None if first is None else first)
            frame_life = 46
        else:
            raise ValueError(f"Unbekannte Art: {kind}")
        if launch is not None:
            self.rocket(launch, center, frame, rise, period, first)
        self.flashes.append((np.array(rgb), light * radius / 30, frame, frame_life, period, frame - (period or 0) if first is None else first))

    # ------------------------------------------------------------ Netz und Ablauf
    def build(self):
        me = self.mesh.build(self.name, [self.material], ())
        for name in ATTRIBUTES:
            me.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", np.concatenate(self.values[name]))
        me.color_attributes.new("Farbe", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.concatenate(self.colors).ravel())
        ob = place(me)
        ob.visible_shadow = False
        return ob

    def light(self, f):
        """Farbe und Stärke des Lichts aller Bomben, die im Bild f brennen."""
        total = np.zeros(3)
        for rgb, weight, born, life, period, first in self.flashes:
            if f < first:
                continue
            age = ((f - born) % period if period else f - born) / life
            if 0 <= age < 1:
                total += rgb * weight * float(smooth(0, 0.05, age) * (1 - smooth(0.3, 1.0, age))) * (0.6 + 0.4 * math.exp(-8 * age))
        return total

    def animate(self, f):
        """Stellt das Bild f ein und liefert das Licht dazu, siehe light."""
        value = self.material.node_tree.nodes["Bild"].outputs[0]
        value.default_value = f
        key(value, "default_value", f)
        return self.light(f)

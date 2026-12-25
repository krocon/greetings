"""Setzt den Film "Funkelstart" im Format status aus seinen Ebenen zusammen.

funkelstart.py liefert drei Bildfolgen: das Bild selbst (status_0000.png), die Grußschrift vor Schwarz
(status-schrift_0000.png) und den Goldstaub mit dem Rahmen der Nachrichtenfläche vor Schwarz (status-rahmen_0000.png).
Aus den beiden Ebenen werden hier Bilder mit Transparenz: Die Deckkraft ist die Helligkeit des Lichts, beim Rahmen
kommt der nachtblaue Schleier der Nachrichtenfläche dazu. Der Film entsteht, indem beide Ebenen ganz normal über dem
Bild liegen. Wer die Ebenen in einem Schnittprogramm über die Fassung ohne Schrift legt, bekommt also genau den Film.

Braucht nur numpy und ffmpeg und läuft deshalb mit dem Python von Blender:
blender -b --factory-startup --python funkelstart-ebenen.py -- BILDER AUSGABE [--stills 0,150,449]

Mit --stills entstehen nur die genannten Bilder des fertigen Films als PNG, sonst alle Filme und Ebenen.
"""
import json
import os
import subprocess
import sys

import numpy as np

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
frames, out = args[0], args[1]
stills = [int(x) for x in args[args.index("--stills") + 1].split(",")] if "--stills" in args else None
plan = json.load(open(os.path.join(frames, "status-rahmen.json")))  # schreibt funkelstart.py mit der Ebene rahmen
W, H, LAST, FPS = plan["width"], plan["height"], plan["frames"], plan["fps"]
VEIL = np.array(plan["veil"], np.float32)  # Farbe des Schleiers
DARK = np.array([5, 13, 28], np.float32) / 255  # aus diesem Nachtblau blendet der Film auf
os.makedirs(out, exist_ok=True)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def read(name, f):
    """Bild als Kommazahlen von 0 bis 1, None wenn es fehlt (die Ebenen gibt es nur für einen Teil des Films)."""
    path = os.path.join(frames, f"{name}_{f:04d}.png")
    if not os.path.exists(path):
        return None
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb48le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint16).reshape(H, W, 3).astype(np.float32) / 65535


def box_mask():
    """Die Nachrichtenfläche als weiche Maske: innen 1, zum Rahmen hin läuft sie über gut 40 Pixel aus."""
    x0, y0, x1, y1 = plan["box"][0] * W, plan["box"][1] * H, plan["box"][2] * W, plan["box"][3] * H
    r = plan["corner"] * W
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32) + 0.5
    qx = np.abs(xx - (x0 + x1) / 2) - ((x1 - x0) / 2 - r)
    qy = np.abs(yy - (y0 + y1) / 2) - ((y1 - y0) / 2 - r)
    inside = r - (np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0))  # Abstand vom Rand nach innen
    return smooth(-2, 0.04 * W, inside).astype(np.float32)


MASK = box_mask()


def layer(light):
    """Licht vor Schwarz wird zu Farbe mal Deckkraft und Deckkraft."""
    if light is None:
        return np.zeros((H, W, 3), np.float32), np.zeros((H, W, 1), np.float32)
    return light, np.clip(light.max(-1, keepdims=True), 0, 1)


def compose(f):
    """Liefert den Film mit und ohne Schrift (RGB) und die beiden Ebenen (RGBA, Farbe nicht mit der Deckkraft malgenommen)."""
    base = read("status", f)
    gold, gold_a = layer(read("status-rahmen", f))
    text, text_a = layer(read("status-schrift", f))
    veil_a = (plan["veil_alpha"] * float(smooth(plan["veil_on"], plan["veil_done"], f)) * MASK)[..., None]
    frame_rgb = gold + VEIL * veil_a * (1 - gold_a)  # der Staub liegt über dem Schleier
    frame_a = gold_a + veil_a * (1 - gold_a)
    plain = frame_rgb + base * (1 - frame_a)
    full = text + plain * (1 - text_a)
    grain = np.random.default_rng(f).normal(0, 0.0035, (H, W, 1)).astype(np.float32)  # feines Korn gegen Stufen im Nachthimmel
    fade = float(smooth(0, 26, f))
    films = [np.clip((DARK + (x - DARK) * fade) + grain, 0, 1) for x in (full, plain)]
    layers = [np.concatenate([np.clip(rgb / np.maximum(a, 1e-4), 0, 1), a], -1) for rgb, a in ((text, text_a), (frame_rgb, frame_a))]
    return films, layers


def png(image, path):
    mode = "rgb24" if image.shape[-1] == 3 else "rgba"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", mode, "-s", f"{W}x{H}", "-i", "-", "-frames:v", "1", path],
                   input=(image * 255 + 0.5).astype(np.uint8).tobytes(), check=True)


if stills:
    for f in stills:
        films, layers = compose(f)
        png(films[0], os.path.join(out, f"bild_{f:04d}.png"))
    sys.exit(0)


def encoder(path, alpha):
    if alpha:  # ProRes 4444 mit Transparenz, das lesen alle Schnittprogramme
        codec = ["-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", "-vendor", "apl0", "-alpha_bits", "8"]
    else:
        codec = ["-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709",
                 "-color_trc", "bt709", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-movflags", "+faststart"]
    return subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba64le" if alpha else "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", *codec, "-an", path],
                            stdin=subprocess.PIPE)


names = ["funkelstart-stumm.mp4", "funkelstart-ohne-schrift-stumm.mp4", "ebene-grussschrift.mov", "ebene-nachrichtenflaeche.mov"]
pipes = [encoder(os.path.join(out, n), n.endswith(".mov")) for n in names]
for f in range(LAST):
    films, layers = compose(f)
    for pipe, image in zip(pipes[:2], films):
        pipe.stdin.write((image * 255 + 0.5).astype(np.uint8).tobytes())
    for pipe, image in zip(pipes[2:], layers):
        pipe.stdin.write((image * 65535 + 0.5).astype(np.uint16).tobytes())
    if f == plan["text_still"]:
        png(layers[0], os.path.join(out, "ebene-grussschrift.png"))
    if f == LAST - 1:
        png(films[0], os.path.join(out, "funkelstart-schlussbild.png"))
        png(layers[1], os.path.join(out, "ebene-nachrichtenflaeche.png"))
    if f % 50 == 0:
        print("Bild", f, flush=True)
for pipe in pipes:
    pipe.stdin.close()
    if pipe.wait():
        raise SystemExit("ffmpeg ist gescheitert")

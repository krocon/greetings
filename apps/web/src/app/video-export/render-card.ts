import {
  BlobSource,
  BufferTarget,
  CanvasSource,
  Input,
  MP4,
  Mp4OutputFormat,
  Output,
  VideoSampleSink,
} from 'mediabunny';
import { assetUrl } from '../asset-url';
import { CardText, LONG_NAME } from '../card';
import { cardOverlay } from '../card-overlay';
import { cardTone, TONE_COLORS } from '../card-tone';
import { cardYear, YEAR_SIGNS, yearDigits, yearGlow, yearPicture } from '../card-year';
import { BITRATE, FPS, SIZE, VideoFormat } from './formats';
import { createSoundSource, loadSoundtrack } from './soundtrack';
import { wrapText } from './text-layout';

type Context = OffscreenCanvasRenderingContext2D;

interface Options {
  /** Die Musik der Vorlage als Tonspur mitgeben */
  music: boolean;
  signal: AbortSignal;
  /** Anteil zwischen 0 und 1 */
  onProgress: (share: number) => void;
}

/** Wie in der Karte: Ab hier leuchtet der Baum und der Gruß erscheint (Sekunden). */
const GREETING_AT = 9.6;

/**
 * Rechnet Gruß, Namen und das, was über dem Bild schwebt (card-overlay.ts), in den Film der Kartenvorlage ein.
 * Alles läuft im Browser, nichts wird hochgeladen.
 */
export async function renderCard(card: CardText, format: VideoFormat, options: Options): Promise<Blob> {
  const { signal, onProgress } = options;
  const { width, height } = SIZE[format];
  // Jede Vorlage hat ihren Ordner in public/. Alle Filme sind gleich groß und gleich getaktet.
  const folder = assetUrl(card.template);
  const [film, loop, year] = await Promise.all([
    openClip(`${folder}/${format}-film.mp4`, signal),
    openClip(`${folder}/${format}-schleife.mp4`, signal),
    loadYear(card, format, signal),
    document.fonts.load('700 40px "Alegreya Variable"', card.recipient + card.sender),
    document.fonts.load('400 40px "Alegreya Variable"', card.message),
  ]);

  // Je länger der Gruß, desto länger bleibt er zum Lesen stehen.
  const loops = Math.min(6, 2 + Math.floor(card.message.length / 100));
  const clips = [film, ...Array.from({ length: loops }, () => loop)];
  const total = clips.reduce((sum, clip) => sum + clip.duration, 0);

  const canvas = new OffscreenCanvas(width, height);
  const context = canvas.getContext('2d', { alpha: false })!;
  const greeting = drawGreeting(card, format);
  const overlay = cardOverlay(card.template);
  const flakes = overlay === 'snow' ? createFlakes(width, height) : [];
  const fireflies = overlay === 'fireflies' ? createFireflies(width, height) : [];

  const music = options.music ? await loadSoundtrack(card.template, total, signal) : null;

  const output = new Output({ format: new Mp4OutputFormat(), target: new BufferTarget() });
  const source = new CanvasSource(canvas, { codec: 'avc', bitrate: BITRATE, keyFrameInterval: 2 });
  output.addVideoTrack(source, { frameRate: FPS });
  const sound = music ? createSoundSource() : null;
  if (sound) output.addAudioTrack(sound);

  try {
    await output.start();
    // Die Tonspur entsteht nebenher, während die Bilder gerechnet werden.
    const soundDone = sound && music ? sound.add(music) : Promise.resolve();
    soundDone.catch(() => {});
    let frame = 0;
    for (const clip of clips) {
      for await (const sample of clip.sink.samples()) {
        try {
          signal.throwIfAborted();
          const time = frame / FPS;
          sample.draw(context, 0, 0, width, height);
          year?.digits.forEach((digit, slot) => paintLayer(context, digit, yearGlow(time - year.at, slot)));
          paintLayer(context, greeting.shade, fade(time, GREETING_AT, 1.8));
          paintSnow(context, flakes, time, height, fade(time, GREETING_AT, 2));
          paintFireflies(context, fireflies, time, height, fade(time, GREETING_AT, 2));
          greeting.texts.forEach((layer, index) =>
            paintLayer(context, layer, fade(time, GREETING_AT + [0, 0.7, 1.5][index], 1.4)),
          );
        } finally {
          sample.close();
        }
        await source.add(frame / FPS, 1 / FPS);
        frame += 1;
        onProgress(Math.min(0.99, frame / FPS / total));
        // Der Oberfläche regelmäßig Luft lassen, damit "Abbrechen" sofort reagiert.
        if (frame % 5 === 0) await new Promise((resolve) => setTimeout(resolve));
      }
    }
    await soundDone;
    await output.finalize();
    signal.throwIfAborted();
  } catch (error) {
    if (output.state !== 'finalized') await output.cancel();
    throw error;
  } finally {
    film.input.dispose();
    loop.input.dispose();
  }
  return new Blob([output.target.buffer!], { type: 'video/mp4' });
}

async function openClip(url: string, signal: AbortSignal) {
  const response = await fetch(url, { signal });
  if (!response.ok) throw new Error(`${url}: ${response.status}`);
  const input = new Input({ formats: [MP4], source: new BlobSource(await response.blob()) });
  const track = await input.getPrimaryVideoTrack();
  if (!track) throw new Error(`${url}: keine Videospur`);
  return { input, sink: new VideoSampleSink(track), duration: await track.computeDuration() };
}

/** Die Ziffernbilder der Jahreszahl, die wie auf der Karte über dem Film liegen (card-year.ts). */
async function loadYear(card: CardText, format: VideoFormat, signal: AbortSignal) {
  const sign = YEAR_SIGNS[card.template];
  const digits = yearDigits(card.template, card.year ?? cardYear(new Date()));
  if (!sign || !digits) return null;
  const pictures = digits.map(async (digit, slot) => {
    const url = yearPicture(card.template, format, slot, digit);
    const response = await fetch(url, { signal });
    if (!response.ok) throw new Error(`${url}: ${response.status}`);
    return createImageBitmap(await response.blob());
  });
  return { at: sign.at, digits: await Promise.all(pictures) };
}

function fade(time: number, start: number, length: number): number {
  const x = Math.min(1, Math.max(0, (time - start) / length));
  return x * x * (3 - 2 * x);
}

function paintLayer(context: Context, layer: CanvasImageSource, alpha: number) {
  if (!alpha) return;
  context.globalAlpha = alpha;
  context.drawImage(layer, 0, 0);
  context.globalAlpha = 1;
}

/** Zeichnet Abdunklung und die drei Textzeilen einmalig auf eigene Ebenen. */
function drawGreeting(card: CardText, format: VideoFormat) {
  const { width, height } = SIZE[format];
  const layer = () => {
    const canvas = new OffscreenCanvas(width, height);
    return { canvas, context: canvas.getContext('2d')! };
  };
  const upright = format === 'hoch';
  // Nachtblauer oder heller Schleier, je nach Vorlage (card-tone.ts)
  const tone = TONE_COLORS[cardTone(card.template)];
  const centerX = upright ? width / 2 : width * 0.74;
  const maxWidth = upright ? width * 0.86 : width * 0.43;
  const area = upright ? { top: height * 0.04, height: height * 0.36 } : { top: height * 0.08, height: height * 0.84 };

  const [recipient, message, sender] = [card.recipient, card.message, card.sender].map((t) => t.trim());
  const measureContext = layer().context;
  const font = (weight: number, size: number) => `${weight} ${size}px "Alegreya Variable", Georgia, serif`;
  const layout = (size: number) => {
    const block = (text: string, weight: number, scale: number, leading: number, color: string) => {
      measureContext.font = font(weight, size * scale);
      const lines = text ? wrapText(text, maxWidth, (part) => measureContext.measureText(part).width) : [];
      return { lines, weight, size: size * scale, line: size * scale * leading, color };
    };
    const blocks = [
      block(recipient, 700, recipient.length > LONG_NAME ? 1.3 : 1.75, 1.12, tone.text),
      block(message, 400, 1, 1.42, tone.text),
      block(sender, 600, 1.12, 1.3, tone.sender),
    ];
    const gap = size * 0.55;
    const gaps = Math.max(0, blocks.filter((b) => b.lines.length).length - 1) * gap;
    return { blocks, gap, height: blocks.reduce((sum, b) => sum + b.lines.length * b.line, gaps) };
  };

  // Schrift verkleinern, bis der Gruß passt. Sehr viele Zeilen dürfen das ganze Bild nutzen.
  let size = 44;
  let result = layout(size);
  while (result.height > area.height && size > 26) result = layout((size -= 1));
  const overflowing = result.height > area.height;
  if (overflowing) {
    area.top = height * 0.03;
    area.height = height * 0.94;
    while (result.height > area.height && size > 4) result = layout((size -= 0.5));
  }

  const shade = layer();
  const gradient = upright
    ? shade.context.createLinearGradient(0, 0, 0, height)
    : shade.context.createLinearGradient(0, 0, width, 0);
  const offsets = upright ? [0, 0.27, 0.38, 0.47] : [0.34, 0.52, 0.66, 1];
  const alphas = upright ? tone.shade.hoch : tone.shade.quer;
  offsets.forEach((offset, i) => gradient.addColorStop(offset, `rgba(${tone.veil}, ${alphas[i]})`));
  shade.context.fillStyle = overflowing && upright ? `rgba(${tone.veil}, ${tone.shade.full})` : gradient;
  // Ohne Text braucht das Bild keine Abdunklung.
  if (recipient || message || sender) shade.context.fillRect(0, 0, width, height);

  let y = area.top + (area.height - result.height) / 2;
  const texts = result.blocks.map((block) => {
    const { canvas, context } = layer();
    context.font = font(block.weight, block.size);
    context.textAlign = 'center';
    context.textBaseline = 'middle';
    context.fillStyle = block.color;
    context.shadowColor = `rgb(${tone.veil})`;
    context.shadowBlur = 14;
    for (const line of block.lines) {
      context.fillText(line, centerX, y + block.line / 2);
      y += block.line;
    }
    if (block.lines.length) y += result.gap;
    return canvas;
  });
  return { shade: shade.canvas, texts };
}

function createFlakes(width: number, height: number) {
  return Array.from({ length: 110 }, () => {
    const depth = Math.random() ** 2;
    return {
      x: Math.random() * width,
      y: Math.random() * height,
      radius: 1.2 + depth * 2.8,
      speed: 28 + depth * 45,
      sway: 8 + Math.random() * 14,
      phase: Math.random() * Math.PI * 2,
      alpha: 0.5 + Math.random() * 0.4,
    };
  });
}

function paintSnow(
  context: Context,
  flakes: ReturnType<typeof createFlakes>,
  time: number,
  height: number,
  alpha: number,
) {
  if (!alpha) return;
  context.fillStyle = '#fff';
  for (const flake of flakes) {
    context.globalAlpha = alpha * flake.alpha;
    context.beginPath();
    context.arc(
      flake.x + Math.sin(time * 0.7 + flake.phase) * flake.sway,
      ((flake.y + time * flake.speed) % (height + 10)) - 5,
      flake.radius,
      0,
      Math.PI * 2,
    );
    context.fill();
  }
  context.globalAlpha = 1;
}

function createFireflies(width: number, height: number) {
  return Array.from({ length: 26 }, () => {
    const depth = Math.random() ** 2;
    return {
      x: Math.random() * width,
      y: Math.random() * height,
      radius: 1.6 + depth * 2.2,
      speed: 7 + depth * 9,
      sway: 14 + Math.random() * 22,
      phase: Math.random() * Math.PI * 2,
      pulse: 1.2 + Math.random() * 1.6,
    };
  });
}

/** Lichtpunkte, die langsam aufsteigen und glimmen. */
function paintFireflies(
  context: Context,
  fireflies: ReturnType<typeof createFireflies>,
  time: number,
  height: number,
  alpha: number,
) {
  if (!alpha) return;
  for (const fly of fireflies) {
    const x = fly.x + Math.sin(time * 0.5 + fly.phase) * fly.sway;
    const y = height + 10 - ((fly.y + time * fly.speed) % (height + 20));
    const glow = fly.radius * 4;
    const gradient = context.createRadialGradient(x, y, 0, x, y, glow);
    gradient.addColorStop(0, 'rgba(246, 255, 196, 1)');
    gradient.addColorStop(0.3, 'rgba(217, 255, 106, 0.45)');
    gradient.addColorStop(1, 'rgba(217, 255, 106, 0)');
    context.globalAlpha = alpha * (0.45 + 0.55 * (0.5 + 0.5 * Math.sin(time * fly.pulse + fly.phase * 3)));
    context.fillStyle = gradient;
    context.fillRect(x - glow, y - glow, glow * 2, glow * 2);
  }
  context.globalAlpha = 1;
}

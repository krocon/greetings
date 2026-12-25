import { assetUrl } from '../asset-url';
import { CardTemplate } from '../card-template';

export type VideoFormat = 'hoch' | 'quer';

/** Hält die Datei klein genug zum Verschicken (etwa 10 bis 16 MB). */
export const BITRATE = 4_000_000;
export const FPS = 30;
/** Größe der Filme aller Vorlagen (public/winterwald, public/alpendorf). */
export const SIZE = {
  hoch: { width: 960, height: 1280 },
  quer: { width: 1600, height: 900 },
} as const;

/** Prüft, ob der Browser die Filme lesen und H.264 schreiben kann. Braucht HTTPS oder localhost. */
export async function canExportVideo(): Promise<boolean> {
  if (!('VideoEncoder' in window) || !('VideoDecoder' in window) || !('OffscreenCanvas' in window)) {
    return false;
  }
  try {
    const checks = await Promise.all(
      Object.values(SIZE).flatMap(({ width, height }) => [
        VideoEncoder.isConfigSupported({
          codec: 'avc1.640028',
          width,
          height,
          bitrate: BITRATE,
          framerate: FPS,
        }),
        VideoDecoder.isConfigSupported({ codec: 'avc1.640028', codedWidth: width, codedHeight: height }),
      ]),
    );
    return checks.every((check) => check.supported);
  } catch {
    return false;
  }
}

/** Tonspur des MP4: AAC, das spielen alle Geräte ab. */
export const SOUND = { codec: 'mp4a.40.2', sampleRate: 48_000, numberOfChannels: 2, bitrate: 128_000 } as const;

/** Die Musik liegt neben den Filmen im Ordner der Vorlage und entsteht mit tools/card-music. */
export const musicUrl = (template: CardTemplate) => assetUrl(`${template}/musik.m4a`);

/** Prüft, ob die Vorlage Musik hat und der Browser sie ins Video schreiben kann. */
export async function canExportSound(template: CardTemplate): Promise<boolean> {
  if (!('AudioEncoder' in window) || !('OfflineAudioContext' in window)) return false;
  try {
    const [encoder, music] = await Promise.all([
      AudioEncoder.isConfigSupported(SOUND),
      fetch(musicUrl(template), { method: 'HEAD' }),
    ]);
    return !!encoder.supported && music.ok;
  } catch {
    return false;
  }
}

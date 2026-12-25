import { VideoFormat } from './formats';

export interface VideoOptions {
  format: VideoFormat;
  music: boolean;
}

const KEY = 'winterpost.video';

/** Zuletzt gewählte Videooptionen. Fehlt etwas oder ist es beschädigt, gilt die Vorgabe. */
export function readVideoOptions(): VideoOptions {
  let stored: Partial<VideoOptions> | null = null;
  try {
    stored = JSON.parse(localStorage.getItem(KEY) ?? 'null');
  } catch {
    // Gesperrter Speicher oder beschädigte Daten
  }
  return { format: stored?.format === 'quer' ? 'quer' : 'hoch', music: stored?.music !== false };
}

export function writeVideoOptions(options: VideoOptions) {
  try {
    localStorage.setItem(KEY, JSON.stringify(options));
  } catch {
    // Ohne Speicher geht nur das Merken verloren.
  }
}

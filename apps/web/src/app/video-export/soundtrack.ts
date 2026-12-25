import { AudioBufferSource } from 'mediabunny';
import { CardTemplate } from '../card-template';
import { musicUrl, SOUND } from './formats';

/** So lange klingt die Musik am Ende des Videos aus (Sekunden). */
const FADE_OUT = 2.5;

/** Die Musik der Vorlage, auf die Länge des Videos gekürzt und am Ende ausgeblendet. */
export async function loadSoundtrack(
  template: CardTemplate,
  seconds: number,
  signal: AbortSignal,
): Promise<AudioBuffer> {
  const url = musicUrl(template);
  const response = await fetch(url, { signal });
  if (!response.ok) throw new Error(`${url}: ${response.status}`);
  const context = new OfflineAudioContext(SOUND.numberOfChannels, Math.ceil(seconds * SOUND.sampleRate), SOUND.sampleRate);
  const music = await context.decodeAudioData(await response.arrayBuffer());
  const source = new AudioBufferSourceNode(context, { buffer: music });
  const volume = new GainNode(context);
  volume.gain.setValueAtTime(1, Math.max(0, seconds - FADE_OUT));
  volume.gain.linearRampToValueAtTime(0, seconds);
  source.connect(volume).connect(context.destination);
  source.start();
  return context.startRendering();
}

/** Die Tonspur fürs MP4. Nach output.start() nimmt sie die Musik mit add() entgegen. */
export function createSoundSource(): AudioBufferSource {
  return new AudioBufferSource({ codec: 'aac', bitrate: SOUND.bitrate });
}

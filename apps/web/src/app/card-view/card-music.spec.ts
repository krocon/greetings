import { CardMusic } from './card-music';

/** Steht für das Audio-Element des Browsers. */
class FakeAudio {
  static last: FakeAudio;
  preload = '';
  currentTime = 0;
  paused = true;
  ended = false;
  private source = '';
  private readonly listeners = new Map<string, () => void>();

  constructor() {
    FakeAudio.last = this;
  }
  set src(value: string) {
    this.source = value;
    this.currentTime = 0;
  }
  getAttribute() {
    return this.source || null;
  }
  removeAttribute() {
    this.source = '';
  }
  addEventListener(type: string, listener: () => void) {
    this.listeners.set(type, listener);
  }
  load() {}
  play() {
    this.paused = false;
    return Promise.resolve();
  }
  pause() {
    this.paused = true;
  }
  emit(type: string) {
    this.listeners.get(type)?.();
  }
}

describe('Kartenmusik', () => {
  let music: CardMusic;
  let audio: FakeAudio;

  beforeEach(() => {
    vi.stubGlobal('Audio', FakeAudio);
    music = new CardMusic();
    music.prefer(true);
    music.use('winterwald', true);
    audio = FakeAudio.last;
  });
  afterEach(() => {
    music.destroy();
    vi.unstubAllGlobals();
  });

  it('holt die Musik aus dem Ordner der Vorlage und beginnt mit dem Film', () => {
    expect(audio.getAttribute()).toBe('/winterwald/musik.m4a');
    expect(music.audible()).toBe(false);
    music.start();
    expect(audio.paused).toBe(false);
    expect(music.audible()).toBe(true);
  });

  it('hält mit dem Film an und läuft mit ihm weiter', () => {
    music.start();
    music.hold(true);
    expect(audio.paused).toBe(true);
    expect(music.audible()).toBe(true);
    music.hold(false);
    expect(audio.paused).toBe(false);
  });

  it('bleibt stumm, solange der Ton abgeschaltet ist, und steigt an der Filmstelle wieder ein', () => {
    music.start();
    music.toggle(3);
    expect(audio.paused).toBe(true);
    expect(music.audible()).toBe(false);
    music.start();
    expect(audio.paused).toBe(true);
    music.toggle(5);
    expect(audio.paused).toBe(false);
    expect(audio.currentTime).toBe(5);
  });

  it('setzt ohne laufenden Film beim Thema ein', () => {
    music.toggle(null);
    expect(audio.currentTime).toBe(9.6);
    expect(audio.paused).toBe(false);
  });

  it('zieht die Musik nach, wenn sie dem Film davonläuft', () => {
    music.start();
    audio.currentTime = 4;
    music.follow(3.9);
    expect(audio.currentTime).toBe(4);
    music.follow(2);
    expect(audio.currentTime).toBe(2);
  });

  it('meldet, ob die Vorlage Musik hat', () => {
    expect(music.available()).toBeNull();
    audio.emit('loadedmetadata');
    expect(music.available()).toBe(true);
    music.use('alpendorf', true);
    audio.emit('error');
    expect(music.available()).toBe(false);
  });

  it('spielt nach dem Wechsel der Vorlage deren Musik weiter', () => {
    music.start();
    music.use('alpendorf', false);
    expect(audio.getAttribute()).toBe('/alpendorf/musik.m4a');
    expect(audio.paused).toBe(false);
    expect(audio.currentTime).toBe(9.6);
  });
});

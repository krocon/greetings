import { WritableSignal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { I18n } from '../i18n/i18n';
import { VideoExport } from './video-export';

const card = { template: 'winterwald', recipient: 'Für Tante Rita', message: 'Hallo', sender: 'Dein Marc' } as const;

describe('Karte als Video', () => {
  const original = URL.revokeObjectURL;
  let revoke: ReturnType<typeof vi.fn<(url: string) => void>>;

  beforeEach(async () => {
    // jsdom kennt weder WebCodecs noch Blob-Adressen.
    const supported = { isConfigSupported: async () => ({ supported: true }) };
    vi.stubGlobal('VideoEncoder', supported);
    vi.stubGlobal('VideoDecoder', supported);
    vi.stubGlobal('OffscreenCanvas', class {});
    revoke = vi.fn<(url: string) => void>();
    URL.revokeObjectURL = revoke;
    localStorage.clear();
    document.documentElement.lang = 'de';
    await TestBed.inject(I18n).init();
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    URL.revokeObjectURL = original;
  });

  /** Die Komponente mit einem Video, das für card schon fertig ist. */
  async function finished() {
    const fixture = TestBed.createComponent(VideoExport);
    fixture.componentRef.setInput('card', card);
    const page: HTMLElement = fixture.nativeElement;
    await vi.waitFor(() => expect(page.querySelector('.actions button')).not.toBeNull());
    const view = fixture.componentInstance as unknown as Record<'state' | 'fileUrl', WritableSignal<string>>;
    view.fileUrl.set('blob:fertig');
    view.state.set('done');
    await fixture.whenStable();
    return { fixture, view };
  }

  it('verwirft ein fertiges Video, sobald sich die Karte ändert', async () => {
    const { fixture, view } = await finished();
    fixture.componentRef.setInput('card', { ...card, recipient: 'Für Onkel Bob' });
    await fixture.whenStable();
    expect(view.state()).toBe('ready');
    expect(view.fileUrl()).toBe('');
    expect(revoke).toHaveBeenCalledWith('blob:fertig');
  });

  it('behält das fertige Video, solange die Karte dieselbe bleibt', async () => {
    const { fixture, view } = await finished();
    fixture.componentRef.setInput('card', card);
    await fixture.whenStable();
    expect(view.state()).toBe('done');
    expect(view.fileUrl()).toBe('blob:fertig');
  });
});

import { ApplicationInitStatus } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { By } from '@angular/platform-browser';
import { RouterTestingHarness } from '@angular/router/testing';
import { setAssetRoot } from '../asset-url';
import { I18n } from '../i18n/i18n';
import { musicUrl } from '../video-export/formats';
import { VideoExport } from '../video-export/video-export';
import { staticConfig } from './app.config.static';

/** Startet die statische Fassung so, als hätte der Browser die Adresse path geöffnet. */
async function open(path: string, languages = ['de-DE', 'de']) {
  history.replaceState(null, '', path);
  vi.spyOn(navigator, 'languages', 'get').mockReturnValue(languages);
  TestBed.configureTestingModule({ providers: staticConfig.providers });
  await TestBed.inject(ApplicationInitStatus).donePromise;
  const harness = await RouterTestingHarness.create(path);
  await harness.fixture.whenStable();
  return harness;
}

const type = (field: HTMLInputElement, value: string) => {
  field.value = value;
  field.dispatchEvent(new Event('input'));
};

describe('Statische Fassung', () => {
  let fetch: ReturnType<typeof vi.fn>;

  beforeEach(() => {
    fetch = vi.fn();
    vi.stubGlobal('fetch', fetch);
    localStorage.clear();
    document.cookie = 'lang=; path=/; max-age=0';
    document.documentElement.lang = 'de';
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
    localStorage.clear();
    history.replaceState(null, '', '/');
    setAssetRoot('/');
  });

  it('bietet die Karte als Video an, ohne Speichern und ohne Link zur Karte', async () => {
    const page = (await open('/')).routeNativeElement!;
    expect(page.querySelector('form app-video-export')).not.toBeNull();
    expect(page.querySelector('button[type=submit]')).toBeNull();
    expect(page.querySelector('app-share')).toBeNull();
    expect(page.querySelector('#card-link')).toBeNull();
    expect(page.querySelector('.saved')).toBeNull();
    expect(page.textContent).not.toContain('Link zur Karte');
    expect(page.textContent).not.toContain('WhatsApp');
  });

  it('holt Bilder, Filme und Musik aus dem eigenen Ordner, wo auch immer der liegt', async () => {
    const page = (await open('/')).routeNativeElement!;
    const sources = [...page.querySelectorAll('img[src], source[src], source[srcset]')].map(
      (element) => element.getAttribute('src') ?? element.getAttribute('srcset')!,
    );
    expect(sources.length).toBeGreaterThan(20);
    // Mit "/" am Anfang zeigte eine Adresse ins Hauptverzeichnis des Webspace statt in den Ordner der Fassung.
    expect(sources.filter((source) => /^(\/|[a-z]+:)/.test(source))).toEqual([]);
    expect(page.querySelector('input[value=mondnacht] + img')?.getAttribute('src')).toBe('mondnacht/hoch-ende.jpg');
    expect(page.querySelector('app-card-view video source')?.getAttribute('src')).toBe('winterwald/quer-schleife.mp4');
    expect(musicUrl('mondnacht')).toBe('mondnacht/musik.m4a');
  });

  it('gibt dem Video immer den Text, der gerade auf der Karte steht', async () => {
    const harness = await open('/');
    const page = harness.routeNativeElement!;
    const video = harness.fixture.debugElement.query(By.directive(VideoExport)).componentInstance as VideoExport;
    // Ein „Für “ ohne Namen steht nicht auf der Karte, also auch nicht im Video.
    expect(video.card()).toMatchObject({ template: 'winterwald', recipient: '', sender: '' });

    type(page.querySelector<HTMLInputElement>('#recipient')!, 'Für Tante Rita');
    await harness.fixture.whenStable();
    expect(video.card().recipient).toBe('Für Tante Rita');
    expect(page.querySelector('app-card-view')?.textContent).toContain('Für Tante Rita');
  });

  it('zeigt keinen Link aus einem früher gemerkten Stand und fragt keinen Server danach', async () => {
    const text = { template: 'mondnacht', recipient: 'Für Rita', message: 'Hallo', sender: 'Dein Marc' };
    localStorage.setItem(
      'winterpost.editor',
      JSON.stringify({ language: 'de', text, ownMessage: 'Hallo', filter: null, saved: { ...text, slug: 'mondnacht-2027-0abc', year: 2027 } }),
    );
    const page = (await open('/')).routeNativeElement!;
    await vi.waitFor(() => expect(page.querySelector<HTMLInputElement>('#recipient')!.value).toBe('Für Rita'));
    expect(page.querySelector('#card-link')).toBeNull();
    expect(page.querySelector('app-playback a.icon')).toBeNull();
    expect(page.querySelector('form app-video-export')).not.toBeNull();
    expect(fetch).not.toHaveBeenCalled();
  });

  it('sendet nichts, wenn das Formular abgeschickt wird', async () => {
    const page = (await open('/')).routeNativeElement!;
    page.querySelector('form')!.dispatchEvent(new Event('submit', { cancelable: true }));
    await new Promise((resolve) => setTimeout(resolve, 50));
    expect(fetch).not.toHaveBeenCalled();
    expect(page.querySelector('#card-link')).toBeNull();
  });

  it.each(['/karte/mondnacht/de', '/karte/iO33g5uiE3QBjQnDPEXqxg', '/admin'])('führt von %s zum Editor', async (path) => {
    const page = (await open(path)).routeNativeElement!;
    expect(page.querySelector('form #recipient')).not.toBeNull();
    expect(fetch).not.toHaveBeenCalled();
  });

  it('wählt die Sprache im Browser nach dessen Sprachen', async () => {
    await open('/', ['fr-CH', 'en']);
    expect(TestBed.inject(I18n).language()).toBe('fr');
    expect(document.documentElement.lang).toBe('fr');
  });

  it('merkt sich die eigene Sprachwahl ohne Server', async () => {
    document.cookie = 'lang=it; path=/';
    await open('/', ['fr']);
    expect(TestBed.inject(I18n).language()).toBe('it');
  });
});

import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { I18n } from '../i18n/i18n';
import { Editor } from './editor';

const SLUG = 'AAAAAAAAAAAAAAAAAAAAAA';

describe('Editor mit Backend', () => {
  let requests: string[];

  beforeEach(async () => {
    requests = [];
    vi.stubGlobal('fetch', async (input: string, init: RequestInit = {}) => {
      requests.push(`${init.method ?? 'GET'} ${input}`);
      return new Response(JSON.stringify({ ...JSON.parse(String(init.body)), slug: SLUG, year: 2027 }), { status: 201 });
    });
    localStorage.clear();
    TestBed.configureTestingModule({ providers: [provideRouter([])] });
    document.documentElement.lang = 'de';
    await TestBed.inject(I18n).init();
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    localStorage.clear();
  });

  it('bietet Link und Video erst an, wenn die Karte gespeichert ist', async () => {
    const fixture = TestBed.createComponent(Editor);
    await fixture.whenStable();
    const page: HTMLElement = fixture.nativeElement;
    expect(page.querySelector('button[type=submit]')?.textContent?.trim()).toBe('Karte speichern');
    expect(page.querySelector('app-share')).toBeNull();
    expect(page.querySelector('app-video-export')).toBeNull();

    page.querySelector('form')!.dispatchEvent(new Event('submit', { cancelable: true }));
    await vi.waitFor(() => expect(page.querySelector('#card-link')).not.toBeNull());

    expect(requests).toEqual(['POST /api/cards']);
    expect(page.querySelector<HTMLInputElement>('#card-link')!.value).toBe(`${location.origin}/karte/${SLUG}?lang=de`);
    expect(page.querySelector('.saved')?.textContent).toBe('Karte gespeichert. Jetzt kannst du sie teilen.');
    expect(page.querySelector('app-video-export')).not.toBeNull();
    expect(page.querySelector('button[type=submit]')).toBeNull();
    expect(page.querySelector('app-playback a.icon')?.getAttribute('href')).toBe(`/karte/${SLUG}`);
  });

  it('holt Bilder und Filme aus dem Hauptverzeichnis', async () => {
    const fixture = TestBed.createComponent(Editor);
    await fixture.whenStable();
    const page: HTMLElement = fixture.nativeElement;
    const sources = [...page.querySelectorAll('img[src], source[src], source[srcset]')].map(
      (element) => element.getAttribute('src') ?? element.getAttribute('srcset')!,
    );
    expect(sources.length).toBeGreaterThan(20);
    expect(sources.filter((source) => !source.startsWith('/'))).toEqual([]);
    expect(page.querySelector('input[value=mondnacht] + img')?.getAttribute('src')).toBe('/mondnacht/hoch-ende.jpg');
    expect(page.querySelector('input[value=grandhotel] ~ img.year')?.getAttribute('src')).toMatch(
      /^\/grandhotel\/jahr\/hoch-0\d\.webp$/,
    );
    expect(page.querySelector('app-scene-filter img')?.getAttribute('src')).toMatch(/^\/[a-z]+\/hoch-ende\.jpg$/);
    expect(page.querySelector('app-card-view picture img')?.getAttribute('src')).toMatch(/^\/winterwald\/hoch-[a-z]+\.jpg$/);
    expect(page.querySelector('app-card-view video source')?.getAttribute('src')).toMatch(/^\/winterwald\/[a-z]+-[a-z]+\.mp4$/);
  });
});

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
});

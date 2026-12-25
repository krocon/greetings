import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { I18n } from '../i18n/i18n';
import { CardPage } from './card-page';

const card = {
  slug: 'AAAAAAAAAAAAAAAAAAAAAA',
  template: 'winterwald',
  recipient: 'Geheime Frieda',
  message: '<b>Privater</b> Gruß',
  sender: 'Geheimer Jonte',
};

describe('CardPage', () => {
  beforeEach(async () => {
    TestBed.configureTestingModule({ providers: [provideRouter([])] });
    document.documentElement.lang = 'de';
    await TestBed.inject(I18n).init();
  });

  it('zeigt den Kartentext als reinen Text und hält ihn aus den Metadaten heraus', async () => {
    const fixture = TestBed.createComponent(CardPage);
    fixture.componentRef.setInput('result', { status: 'ok', card });
    await fixture.whenStable();

    const element: HTMLElement = fixture.nativeElement;
    expect(element.querySelector('.message')?.textContent).toBe(card.message);
    expect(element.querySelector('.message b')).toBeNull();

    const head = document.title + [...document.querySelectorAll('meta')].map((m) => m.content).join();
    expect(head).toContain('Eine Karte für dich');
    expect(head).not.toMatch(/Geheim|Privat/);
  });

  it('zeigt in der Link-Vorschau das Bild mit der Jahreszahl der Karte', async () => {
    const fixture = TestBed.createComponent(CardPage);
    fixture.componentRef.setInput('result', { status: 'ok', card: { ...card, template: 'grandhotel', year: 2028 } });
    await fixture.whenStable();

    const image = document.querySelector<HTMLMetaElement>('meta[property="og:image"]');
    expect(image?.content).toMatch(/\/vorschau-grandhotel-2028\.jpg$/);
  });

  it('erklärt eine fehlende Karte', async () => {
    const fixture = TestBed.createComponent(CardPage);
    fixture.componentRef.setInput('result', { status: 'missing' });
    await fixture.whenStable();
    expect(fixture.nativeElement.querySelector('h1').textContent).toBe('Diese Karte gibt es nicht');
  });
});

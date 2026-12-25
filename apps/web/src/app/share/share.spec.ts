import { whatsAppUrl } from './share';

it('kodiert Nachricht und Link für WhatsApp', () => {
  const url = new URL(whatsAppUrl('Für dich:', 'http://localhost:4200/karte/a-b_c?lang=de'));
  expect(url.origin + url.pathname).toBe('https://wa.me/');
  expect(url.searchParams.get('text')).toBe(
    'Für dich: http://localhost:4200/karte/a-b_c?lang=de',
  );
  expect([...url.searchParams.keys()]).toEqual(['text']);
});

import { CARD_TEMPLATES } from './card-template';
import { cardTone, TONE_COLORS } from './card-tone';

describe('cardTone', () => {
  it('lässt Karten ohne Eintrag beim nachtblauen Schleier', () => {
    expect(cardTone('winterwald')).toBe('night');
    expect(cardTone('heimweg')).toBe('night');
  });

  it('kennt für jede Vorlage Farben für das MP4', () => {
    for (const template of CARD_TEMPLATES) {
      const colors = TONE_COLORS[cardTone(template)];
      expect(colors.veil).toMatch(/^\d+, \d+, \d+$/);
      expect(colors.shade.hoch).toHaveLength(4);
      expect(colors.shade.quer).toHaveLength(4);
    }
  });

  it('zeichnet die Nachtkarten im MP4 wie bisher', () => {
    expect(TONE_COLORS.night).toEqual({
      veil: '16, 24, 47',
      text: '#fff4dc',
      sender: '#ffc766',
      shade: { hoch: [0.88, 0.72, 0.35, 0], quer: [0, 0.45, 0.75, 0.7], full: 0.72 },
    });
  });
});

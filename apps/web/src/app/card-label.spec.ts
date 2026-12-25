import { filterLabels } from './card-label';

describe('filterLabels', () => {
  it('bietet nur Labels an, die die Auswahl wirklich eingrenzen', () => {
    expect(filterLabels([['christmas', 'winterGreeting'], ['birthday', 'winterGreeting']])).toEqual([
      'christmas',
      'birthday',
    ]);
    expect(filterLabels([['christmas'], ['christmas']])).toEqual([]);
    expect(filterLabels([['christmas']])).toEqual([]);
  });
});

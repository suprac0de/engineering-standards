import { formatCents } from './format-price';

/** Espaces insécables du format français remplacés par des espaces ordinaires. */
const plain = (text: string) => text.replace(/\s/g, ' ');

describe('formatCents', () => {
  it('affiche des euros avec deux décimales', () => {
    expect(plain(formatCents(4990))).toBe('49,90 €');
    expect(plain(formatCents(5))).toBe('0,05 €');
  });

  it('sépare les milliers', () => {
    expect(plain(formatCents(123456))).toBe('1 234,56 €');
  });

  it('refuse un montant qui n’est pas en centimes', () => {
    expect(() => formatCents(49.9)).toThrow(RangeError);
  });
});

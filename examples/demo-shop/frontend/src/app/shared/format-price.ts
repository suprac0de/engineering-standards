const EURO = new Intl.NumberFormat('fr-FR', { style: 'currency', currency: 'EUR' });

/** Montant en centimes d'euro affiché en euros, par exemple 4990 → « 49,90 € ». */
export function formatCents(cents: number): string {
  if (!Number.isInteger(cents)) {
    throw new RangeError(`montant en centimes attendu, reçu ${cents}`);
  }
  return EURO.format(cents / 100);
}

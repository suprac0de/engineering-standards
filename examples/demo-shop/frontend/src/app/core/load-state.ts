/** État d'un chargement affiché par un composant : chargement, erreur ou valeur (vide ou non). */
export type LoadState<T> =
  { status: 'loading' } | { status: 'error'; message: string } | { status: 'ready'; value: T };

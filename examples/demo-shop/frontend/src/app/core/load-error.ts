import { HttpErrorResponse } from '@angular/common/http';

/** Message affiché quand un chargement échoue ; jamais le détail technique de l'erreur. */
export function loadErrorMessage(error: unknown): string {
  if (error instanceof HttpErrorResponse && error.status === 401) {
    return 'Connectez-vous pour continuer (alice ou bob, mot de passe demo).';
  }
  if (error instanceof HttpErrorResponse && error.status === 404) {
    return 'Élément introuvable.';
  }
  return 'Le chargement a échoué. Réessayez plus tard.';
}

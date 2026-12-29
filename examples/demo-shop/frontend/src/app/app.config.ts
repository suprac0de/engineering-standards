import { ApplicationConfig, provideBrowserGlobalErrorListeners } from '@angular/core';
import { provideHttpClient } from '@angular/common/http';
import { provideRouter, withComponentInputBinding } from '@angular/router';

import { routes } from './app.routes';

// HttpClient renvoie le cookie XSRF-TOKEN du backend dans l'en-tête X-XSRF-TOKEN (noms par défaut, alignés sur
// Spring Security) pour les requêtes modifiantes vers la même origine.
export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    provideHttpClient(),
    provideRouter(routes, withComponentInputBinding()),
  ],
};

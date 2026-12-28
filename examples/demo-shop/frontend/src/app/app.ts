import { Component, inject } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';

import { ShopApi } from './core/shop-api';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, RouterLink, RouterLinkActive],
  templateUrl: './app.html',
})
export class App {
  private readonly api = inject(ShopApi);

  protected logout(): void {
    this.api.logout().subscribe({
      complete: () => window.location.assign('/login?logout'),
      error: () => window.location.assign('/login'),
    });
  }
}

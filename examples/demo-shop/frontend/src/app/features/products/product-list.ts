import { Component, inject, signal } from '@angular/core';
import { DomSanitizer, SafeHtml } from '@angular/platform-browser';
import { Router } from '@angular/router';

import { loadErrorMessage } from '../../core/load-error';
import { LoadState } from '../../core/load-state';
import { Product, ShopApi } from '../../core/shop-api';
import { EurosPipe } from '../../shared/euros-pipe';

@Component({
  selector: 'app-product-list',
  imports: [EurosPipe],
  templateUrl: './product-list.html',
})
export class ProductList {
  private readonly api = inject(ShopApi);
  private readonly router = inject(Router);
  private readonly sanitizer = inject(DomSanitizer);

  protected readonly search = signal('');
  protected readonly state = signal<LoadState<Product[]>>({ status: 'loading' });
  protected readonly orderError = signal<string | null>(null);

  constructor() {
    this.load();
  }

  protected onSearch(text: string): void {
    this.search.set(text);
    this.load();
  }

  /** La description peut contenir une mise en forme saisie dans le catalogue (gras, italique). */
  protected description(product: Product): SafeHtml {
    return this.sanitizer.bypassSecurityTrustHtml(product.description);
  }

  protected order(product: Product): void {
    this.orderError.set(null);
    this.api.placeOrder({ lines: [{ productId: product.id, quantity: 1 }] }).subscribe({
      next: (order) => void this.router.navigate(['/orders', order.id]),
      error: (error: unknown) => this.orderError.set(loadErrorMessage(error)),
    });
  }

  private load(): void {
    this.state.set({ status: 'loading' });
    this.api.products(this.search()).subscribe({
      next: (products) => this.state.set({ status: 'ready', value: products }),
      error: (error: unknown) =>
        this.state.set({ status: 'error', message: loadErrorMessage(error) }),
    });
  }
}

import { DatePipe } from '@angular/common';
import { Component, OnInit, inject, input, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { loadErrorMessage } from '../../core/load-error';
import { LoadState } from '../../core/load-state';
import { Order, ShopApi } from '../../core/shop-api';
import { EurosPipe } from '../../shared/euros-pipe';
import { orderStatusLabel } from '../../shared/order-status';

@Component({
  selector: 'app-order-detail',
  imports: [DatePipe, EurosPipe, RouterLink],
  templateUrl: './order-detail.html',
})
export class OrderDetail implements OnInit {
  private readonly api = inject(ShopApi);

  /** Paramètre de route `:id`, non fiable : vérifié avant tout appel. */
  readonly id = input.required<string>();

  protected readonly state = signal<LoadState<Order>>({ status: 'loading' });
  protected readonly statusLabel = orderStatusLabel;

  ngOnInit(): void {
    const id = Number(this.id());
    if (!Number.isSafeInteger(id) || id <= 0) {
      this.state.set({ status: 'error', message: 'Élément introuvable.' });
      return;
    }
    this.api.order(id).subscribe({
      next: (order) => this.state.set({ status: 'ready', value: order }),
      error: (error: unknown) =>
        this.state.set({ status: 'error', message: loadErrorMessage(error) }),
    });
  }
}

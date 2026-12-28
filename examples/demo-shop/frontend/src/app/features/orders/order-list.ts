import { DatePipe } from '@angular/common';
import { Component, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { loadErrorMessage } from '../../core/load-error';
import { LoadState } from '../../core/load-state';
import { OrderSummary, ShopApi } from '../../core/shop-api';
import { EurosPipe } from '../../shared/euros-pipe';
import { orderStatusLabel } from '../../shared/order-status';

@Component({
  selector: 'app-order-list',
  imports: [DatePipe, EurosPipe, RouterLink],
  templateUrl: './order-list.html',
})
export class OrderList {
  private readonly api = inject(ShopApi);

  protected readonly state = signal<LoadState<OrderSummary[]>>({ status: 'loading' });
  protected readonly statusLabel = orderStatusLabel;

  constructor() {
    this.api.orders().subscribe({
      next: (orders) => this.state.set({ status: 'ready', value: orders }),
      error: (error: unknown) =>
        this.state.set({ status: 'error', message: loadErrorMessage(error) }),
    });
  }
}

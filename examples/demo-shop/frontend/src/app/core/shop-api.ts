import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

export interface Product {
  id: number;
  name: string;
  description: string;
  priceCents: number;
}

export type OrderStatus = 'PLACED' | 'SHIPPED';

export interface OrderSummary {
  id: number;
  status: OrderStatus;
  createdAt: string;
  totalCents: number;
}

export interface OrderLine {
  productId: number;
  productName: string;
  unitPriceCents: number;
  quantity: number;
}

export interface Order extends OrderSummary {
  promoCode: string | null;
  lines: OrderLine[];
  subtotalCents: number;
  discountCents: number;
  shippingCents: number;
}

export interface NewOrder {
  lines: { productId: number; quantity: number }[];
  promoCode?: string;
}

/** Accès à l'API du backend, servie sous /api par le proxy de développement. */
@Injectable({ providedIn: 'root' })
export class ShopApi {
  private readonly http = inject(HttpClient);

  products(search = ''): Observable<Product[]> {
    const text = search.trim();
    const params = text ? new HttpParams().set('q', text) : undefined;
    return this.http.get<Product[]>('/api/products', { params });
  }

  orders(): Observable<OrderSummary[]> {
    return this.http.get<OrderSummary[]>('/api/orders');
  }

  order(id: number): Observable<Order> {
    return this.http.get<Order>(`/api/orders/${id}`);
  }

  placeOrder(order: NewOrder): Observable<Order> {
    return this.http.post<Order>('/api/orders', order);
  }

  logout(): Observable<unknown> {
    return this.http.post('/logout', null, { responseType: 'text' });
  }
}

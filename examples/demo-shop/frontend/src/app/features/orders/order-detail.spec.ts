import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';

import { OrderDetail } from './order-detail';

describe('OrderDetail', () => {
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      imports: [OrderDetail],
      providers: [provideRouter([]), provideHttpClient(), provideHttpClientTesting()],
    });
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('affiche les lignes et les montants', async () => {
    const fixture = TestBed.createComponent(OrderDetail);
    fixture.componentRef.setInput('id', '3');
    await fixture.whenStable();
    http.expectOne('/api/orders/3').flush({
      id: 3,
      status: 'PLACED',
      createdAt: '2026-12-03T18:05:00Z',
      promoCode: null,
      lines: [{ productId: 3, productName: 'Sac en toile', unitPriceCents: 2500, quantity: 1 }],
      subtotalCents: 2500,
      discountCents: 0,
      shippingCents: 490,
      totalCents: 2990,
    });
    await fixture.whenStable();
    const element = fixture.nativeElement as HTMLElement;
    expect(element.querySelector('h1')?.textContent).toContain('Commande n° 3');
    expect(element.querySelectorAll('tbody tr').length).toBe(1);
    expect(element.querySelector('.total')?.textContent?.replace(/\s/g, ' ')).toBe('29,90 €');
    expect(element.textContent).not.toContain('Remise');
  });

  it('n’appelle pas l’API pour un identifiant invalide', async () => {
    const fixture = TestBed.createComponent(OrderDetail);
    fixture.componentRef.setInput('id', 'abc');
    await fixture.whenStable();
    http.expectNone((request) => request.url.startsWith('/api/orders'));
    expect((fixture.nativeElement as HTMLElement).textContent).toContain('introuvable');
  });

  it('signale une commande introuvable', async () => {
    const fixture = TestBed.createComponent(OrderDetail);
    fixture.componentRef.setInput('id', '9999');
    await fixture.whenStable();
    http.expectOne('/api/orders/9999').flush(null, { status: 404, statusText: 'Not Found' });
    await fixture.whenStable();
    expect((fixture.nativeElement as HTMLElement).textContent).toContain('introuvable');
  });
});

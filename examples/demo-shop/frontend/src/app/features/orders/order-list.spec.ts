import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';

import { OrderList } from './order-list';

describe('OrderList', () => {
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      imports: [OrderList],
      providers: [provideRouter([]), provideHttpClient(), provideHttpClientTesting()],
    });
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  async function render(
    respond: (request: ReturnType<HttpTestingController['expectOne']>) => void,
  ) {
    const fixture = TestBed.createComponent(OrderList);
    const element = fixture.nativeElement as HTMLElement;
    await fixture.whenStable();
    expect(element.textContent).toContain('Chargement');
    respond(http.expectOne('/api/orders'));
    await fixture.whenStable();
    return element;
  }

  it('liste les commandes du client', async () => {
    const element = await render((request) =>
      request.flush([
        { id: 2, status: 'PLACED', createdAt: '2026-12-01T09:30:00Z', totalCents: 5070 },
        { id: 1, status: 'SHIPPED', createdAt: '2026-11-02T10:15:00Z', totalCents: 8900 },
      ]),
    );
    const items = element.querySelectorAll('li');
    expect(items.length).toBe(2);
    expect(items[0].textContent).toContain('Commande n° 2');
    expect(items[0].textContent).toContain('Passée');
    expect(items[1].textContent).toContain('Expédiée');
    expect(items[0].querySelector('a')?.getAttribute('href')).toBe('/orders/2');
  });

  it('signale l’absence de commande', async () => {
    const element = await render((request) => request.flush([]));
    expect(element.textContent).toContain('aucune commande');
  });

  it('demande de se connecter après un refus 401', async () => {
    const element = await render((request) =>
      request.flush(null, { status: 401, statusText: 'Unauthorized' }),
    );
    expect(element.querySelector('[role="alert"]')?.textContent).toContain('Connectez-vous');
  });
});

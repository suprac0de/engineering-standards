import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';

import { ProductList } from './product-list';

const BAG = { id: 3, name: 'Sac en toile', description: 'Coton épais.', priceCents: 2500 };

describe('ProductList', () => {
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      imports: [ProductList],
      providers: [provideRouter([]), provideHttpClient(), provideHttpClientTesting()],
    });
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  async function renderWith(products: unknown[]) {
    const fixture = TestBed.createComponent(ProductList);
    await fixture.whenStable();
    http.expectOne('/api/products').flush(products);
    await fixture.whenStable();
    return fixture;
  }

  it('affiche les produits avec leur prix', async () => {
    const fixture = await renderWith([BAG]);
    const element = fixture.nativeElement as HTMLElement;
    expect(element.querySelector('h2')?.textContent).toBe('Sac en toile');
    expect(element.textContent?.replace(/\s/g, ' ')).toContain('25,00 €');
  });

  it('envoie le texte recherché', async () => {
    const fixture = await renderWith([BAG]);
    const element = fixture.nativeElement as HTMLElement;
    const input = element.querySelector('input') as HTMLInputElement;
    input.value = '  sac ';
    element.querySelector('form')?.dispatchEvent(new Event('submit'));
    const request = http.expectOne((r) => r.url === '/api/products');
    expect(request.request.params.get('q')).toBe('sac');
    request.flush([]);
    await fixture.whenStable();
    expect(element.textContent).toContain('Aucun produit');
  });

  it('passe une commande et ouvre son détail', async () => {
    const fixture = await renderWith([BAG]);
    const navigate = vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
    (fixture.nativeElement as HTMLElement)
      .querySelector('li button')
      ?.dispatchEvent(new Event('click'));
    const request = http.expectOne('/api/orders');
    expect(request.request.method).toBe('POST');
    expect(request.request.body).toEqual({ lines: [{ productId: 3, quantity: 1 }] });
    request.flush({ id: 101 });
    expect(navigate).toHaveBeenCalledWith(['/orders', 101]);
  });
});

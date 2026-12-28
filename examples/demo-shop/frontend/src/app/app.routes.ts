import { Routes } from '@angular/router';

import { ProductList } from './features/products/product-list';
import { OrderDetail } from './features/orders/order-detail';
import { OrderList } from './features/orders/order-list';

export const routes: Routes = [
  { path: '', component: ProductList, title: 'Produits' },
  { path: 'orders', component: OrderList, title: 'Mes commandes' },
  { path: 'orders/:id', component: OrderDetail, title: 'Commande' },
  { path: '**', redirectTo: '' },
];

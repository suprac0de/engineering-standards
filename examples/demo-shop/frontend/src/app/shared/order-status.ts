import { OrderStatus } from '../core/shop-api';

const LABELS: Record<OrderStatus, string> = {
  PLACED: 'Passée',
  SHIPPED: 'Expédiée',
};

export function orderStatusLabel(status: OrderStatus): string {
  return LABELS[status] ?? status;
}

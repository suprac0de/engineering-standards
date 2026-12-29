-- Données fictives de démonstration.
insert into product (id, name, description, price_cents) values
    (1, 'Carnet ligné A5', 'Papier 90 g, 192 pages.', 1290),
    (2, 'Stylo plume', 'Plume moyenne, cartouches standard.', 2490),
    (3, 'Sac en toile', 'Coton épais, anses longues.', 2500),
    (4, 'Lampe de bureau', '<strong>Nouveau</strong> : lumière chaude, trois intensités.', 4590),
    (5, 'Casque audio', 'Fermé, câble détachable.', 8900),
    (6, 'Tasse isotherme', 'Garde le café chaud deux heures.', 1500);

insert into customer_order (id, customer, status, created_at, promo_code, subtotal_cents, discount_cents,
        shipping_cents, total_cents) values
    (1, 'alice', 'SHIPPED', timestamp with time zone '2026-11-02 10:15:00+00', null, 8900, 0, 0, 8900),
    (2, 'alice', 'PLACED', timestamp with time zone '2026-12-01 09:30:00+00', null, 5070, 0, 0, 5070),
    (3, 'bob', 'PLACED', timestamp with time zone '2026-12-03 18:05:00+00', null, 2500, 0, 490, 2990);

insert into order_line (id, order_id, product_id, product_name, unit_price_cents, quantity) values
    (1, 1, 5, 'Casque audio', 8900, 1),
    (2, 2, 1, 'Carnet ligné A5', 1290, 2),
    (3, 2, 2, 'Stylo plume', 2490, 1),
    (4, 3, 3, 'Sac en toile', 2500, 1);

alter table customer_order alter column id restart with 100;
alter table order_line alter column id restart with 100;

package com.example.shop.billing.internal;

import com.example.shop.orders.api.OrderApi;
import com.example.shop.orders.internal.OrderRepository;

public class InvoiceService {
    private final OrderApi orders = new OrderRepository();

    public String describe(String orderId) {
        return orders.status(orderId);
    }
}

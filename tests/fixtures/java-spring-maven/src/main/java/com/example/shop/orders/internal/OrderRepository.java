package com.example.shop.orders.internal;

import com.example.shop.orders.api.OrderApi;

public class OrderRepository implements OrderApi {
    @Override
    public String status(String orderId) {
        return "UNKNOWN";
    }
}

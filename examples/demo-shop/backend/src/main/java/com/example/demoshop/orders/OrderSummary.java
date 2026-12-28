package com.example.demoshop.orders;

import java.time.Instant;

public record OrderSummary(Long id, OrderStatus status, Instant createdAt, long totalCents) {

	static OrderSummary from(CustomerOrder order) {
		return new OrderSummary(order.getId(), order.getStatus(), order.getCreatedAt(), order.getTotalCents());
	}

}

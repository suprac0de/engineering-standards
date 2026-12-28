package com.example.demoshop.orders;

import java.time.Instant;
import java.util.List;

public record OrderResponse(Long id, OrderStatus status, Instant createdAt, String promoCode, List<Line> lines,
		long subtotalCents, long discountCents, long shippingCents, long totalCents) {

	static OrderResponse from(CustomerOrder order) {
		List<Line> lines = order.getLines()
			.stream()
			.map((line) -> new Line(line.getProductId(), line.getProductName(), line.getUnitPriceCents(),
					line.getQuantity()))
			.toList();
		return new OrderResponse(order.getId(), order.getStatus(), order.getCreatedAt(), order.getPromoCode(), lines,
				order.getSubtotalCents(), order.getDiscountCents(), order.getShippingCents(), order.getTotalCents());
	}

	public record Line(Long productId, String productName, long unitPriceCents, int quantity) {
	}

}

package com.example.demoshop.orders;

import java.time.Clock;
import java.util.List;

import com.example.demoshop.catalog.Product;
import com.example.demoshop.catalog.ProductRepository;

import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class OrderService {

	private final OrderRepository orders;

	private final ProductRepository products;

	private final OrderPricing pricing;

	private final Clock clock;

	public OrderService(OrderRepository orders, ProductRepository products, OrderPricing pricing, Clock clock) {
		this.orders = orders;
		this.products = products;
		this.pricing = pricing;
		this.clock = clock;
	}

	@Transactional(readOnly = true)
	public List<OrderSummary> listFor(String customer) {
		return orders.findByCustomerOrderByCreatedAtDesc(customer).stream().map(OrderSummary::from).toList();
	}

	@Transactional(readOnly = true)
	public OrderResponse get(Long id) {
		return orders.findById(id).map(OrderResponse::from).orElseThrow(OrderNotFoundException::new);
	}

	@Transactional
	public OrderResponse create(String customer, CreateOrderRequest request) {
		CustomerOrder order = new CustomerOrder(customer, clock.instant(),
				pricing.normalizePromoCode(request.promoCode()));
		for (CreateOrderRequest.Line line : request.lines()) {
			Product product = products.findById(line.productId()).orElseThrow(UnknownProductException::new);
			order.addLine(product.getId(), product.getName(), product.getPriceCents(), line.quantity());
		}
		List<OrderPricing.PricedLine> priced = order.getLines()
			.stream()
			.map((line) -> new OrderPricing.PricedLine(line.getUnitPriceCents(), line.getQuantity()))
			.toList();
		order.applyPrices(pricing.price(priced, order.getPromoCode()));
		return OrderResponse.from(orders.save(order));
	}

}

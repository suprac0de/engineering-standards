package com.example.demoshop.orders;

import java.time.Instant;
import java.util.ArrayList;
import java.util.List;

import jakarta.persistence.CascadeType;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.OneToMany;
import jakarta.persistence.OrderBy;
import jakarta.persistence.Table;

@Entity
@Table(name = "customer_order")
public class CustomerOrder {

	@Id
	@GeneratedValue(strategy = GenerationType.IDENTITY)
	private Long id;

	@Column(nullable = false, length = 50)
	private String customer;

	@Enumerated(EnumType.STRING)
	@Column(nullable = false, length = 20)
	private OrderStatus status;

	@Column(name = "created_at", nullable = false)
	private Instant createdAt;

	@Column(name = "promo_code", length = 30)
	private String promoCode;

	@Column(name = "subtotal_cents", nullable = false)
	private long subtotalCents;

	@Column(name = "discount_cents", nullable = false)
	private long discountCents;

	@Column(name = "shipping_cents", nullable = false)
	private long shippingCents;

	@Column(name = "total_cents", nullable = false)
	private long totalCents;

	@OneToMany(mappedBy = "order", cascade = CascadeType.ALL, orphanRemoval = true)
	@OrderBy("id")
	private List<OrderLine> lines = new ArrayList<>();

	protected CustomerOrder() {
	}

	public CustomerOrder(String customer, Instant createdAt, String promoCode) {
		this.customer = customer;
		this.status = OrderStatus.PLACED;
		this.createdAt = createdAt;
		this.promoCode = promoCode;
	}

	public void addLine(Long productId, String productName, long unitPriceCents, int quantity) {
		lines.add(new OrderLine(this, productId, productName, unitPriceCents, quantity));
	}

	public void applyPrices(PriceBreakdown prices) {
		this.subtotalCents = prices.subtotalCents();
		this.discountCents = prices.discountCents();
		this.shippingCents = prices.shippingCents();
		this.totalCents = prices.totalCents();
	}

	public Long getId() {
		return id;
	}

	public String getCustomer() {
		return customer;
	}

	public OrderStatus getStatus() {
		return status;
	}

	public Instant getCreatedAt() {
		return createdAt;
	}

	public String getPromoCode() {
		return promoCode;
	}

	public long getSubtotalCents() {
		return subtotalCents;
	}

	public long getDiscountCents() {
		return discountCents;
	}

	public long getShippingCents() {
		return shippingCents;
	}

	public long getTotalCents() {
		return totalCents;
	}

	public List<OrderLine> getLines() {
		return List.copyOf(lines);
	}

}

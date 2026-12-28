package com.example.demoshop.orders;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.Table;

@Entity
@Table(name = "order_line")
public class OrderLine {

	@Id
	@GeneratedValue(strategy = GenerationType.IDENTITY)
	private Long id;

	@ManyToOne(fetch = FetchType.LAZY, optional = false)
	@JoinColumn(name = "order_id", nullable = false)
	private CustomerOrder order;

	@Column(name = "product_id", nullable = false)
	private Long productId;

	@Column(name = "product_name", nullable = false, length = 120)
	private String productName;

	@Column(name = "unit_price_cents", nullable = false)
	private long unitPriceCents;

	@Column(nullable = false)
	private int quantity;

	protected OrderLine() {
	}

	OrderLine(CustomerOrder order, Long productId, String productName, long unitPriceCents, int quantity) {
		this.order = order;
		this.productId = productId;
		this.productName = productName;
		this.unitPriceCents = unitPriceCents;
		this.quantity = quantity;
	}

	public Long getProductId() {
		return productId;
	}

	public String getProductName() {
		return productName;
	}

	public long getUnitPriceCents() {
		return unitPriceCents;
	}

	public int getQuantity() {
		return quantity;
	}

}

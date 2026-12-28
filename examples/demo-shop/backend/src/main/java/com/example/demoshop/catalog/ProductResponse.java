package com.example.demoshop.catalog;

public record ProductResponse(Long id, String name, String description, long priceCents) {

	static ProductResponse from(Product product) {
		return new ProductResponse(product.getId(), product.getName(), product.getDescription(),
				product.getPriceCents());
	}

}

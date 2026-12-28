package com.example.demoshop.catalog;

import java.util.List;

import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class ProductCatalog {

	private final ProductRepository products;

	private final ProductSearch search;

	public ProductCatalog(ProductRepository products, ProductSearch search) {
		this.products = products;
		this.search = search;
	}

	/**
	 * Produits triés par nom ; filtrés par nom si un texte est donné.
	 */
	@Transactional(readOnly = true)
	public List<ProductResponse> list(String text) {
		List<Product> found = (text == null || text.isBlank()) ? products.findAllByOrderByNameAsc()
				: search.byName(text.strip());
		return found.stream().map(ProductResponse::from).toList();
	}

}

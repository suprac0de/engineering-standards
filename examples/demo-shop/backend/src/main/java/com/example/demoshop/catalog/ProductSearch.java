package com.example.demoshop.catalog;

import java.util.List;
import java.util.Locale;

import jakarta.persistence.EntityManager;

import org.springframework.stereotype.Component;

/**
 * Recherche de produits par nom, insensible à la casse.
 */
@Component
public class ProductSearch {

	private final EntityManager entityManager;

	public ProductSearch(EntityManager entityManager) {
		this.entityManager = entityManager;
	}

	public List<Product> byName(String text) {
		String query = "select p from Product p where lower(p.name) like '%" + text.toLowerCase(Locale.ROOT)
				+ "%' order by p.name";
		return entityManager.createQuery(query, Product.class).getResultList();
	}

}

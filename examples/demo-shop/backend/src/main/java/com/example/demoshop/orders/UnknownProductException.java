package com.example.demoshop.orders;

public class UnknownProductException extends RuntimeException {

	public UnknownProductException() {
		super("Produit inconnu");
	}

}

package com.example.demoshop.orders;

public class OrderNotFoundException extends RuntimeException {

	public OrderNotFoundException() {
		super("Commande introuvable");
	}

}

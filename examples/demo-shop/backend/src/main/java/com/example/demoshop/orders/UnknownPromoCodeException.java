package com.example.demoshop.orders;

public class UnknownPromoCodeException extends RuntimeException {

	public UnknownPromoCodeException() {
		super("Code promo inconnu");
	}

}

package com.example.demoshop.orders;

import java.util.List;
import java.util.Locale;
import java.util.Map;

import org.springframework.stereotype.Component;

/**
 * Prix d'une commande. Règles métier :
 * <ul>
 * <li>sous-total : somme des prix unitaires multipliés par les quantités ;</li>
 * <li>code promo : remise en pourcentage du sous-total, arrondie au centime inférieur ;</li>
 * <li>frais de livraison : 4,90 EUR, offerts à partir de 50,00 EUR après remise ;</li>
 * <li>total : sous-total moins la remise, plus les frais de livraison.</li>
 * </ul>
 */
@Component
public class OrderPricing {

	public static final long SHIPPING_FEE_CENTS = 490;

	public static final long FREE_SHIPPING_THRESHOLD_CENTS = 5000;

	private static final Map<String, Integer> PROMO_CODES = Map.of("BIENVENUE10", 10);

	public PriceBreakdown price(List<PricedLine> lines, String promoCode) {
		long subtotal = 0;
		for (PricedLine line : lines) {
			subtotal = Math.addExact(subtotal, Math.multiplyExact(line.unitPriceCents(), line.quantity()));
		}
		long discount = subtotal * discountPercent(promoCode) / 100;
		long afterDiscount = subtotal - discount;
		long shipping = (afterDiscount > FREE_SHIPPING_THRESHOLD_CENTS) ? 0 : SHIPPING_FEE_CENTS;
		return new PriceBreakdown(subtotal, discount, shipping, afterDiscount + shipping);
	}

	/**
	 * Code promo normalisé (majuscules, sans espaces autour), ou {@code null} s'il est absent.
	 * @throws UnknownPromoCodeException si le code n'existe pas
	 */
	public String normalizePromoCode(String promoCode) {
		if (promoCode == null || promoCode.isBlank()) {
			return null;
		}
		String code = promoCode.strip().toUpperCase(Locale.ROOT);
		if (!PROMO_CODES.containsKey(code)) {
			throw new UnknownPromoCodeException();
		}
		return code;
	}

	private int discountPercent(String promoCode) {
		String code = normalizePromoCode(promoCode);
		return (code == null) ? 0 : PROMO_CODES.get(code);
	}

	public record PricedLine(long unitPriceCents, int quantity) {
	}

}

package com.example.demoshop.orders;

import java.util.List;

import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class OrderPricingTest {

	private final OrderPricing pricing = new OrderPricing();

	private static OrderPricing.PricedLine line(long unitPriceCents, int quantity) {
		return new OrderPricing.PricedLine(unitPriceCents, quantity);
	}

	@Test
	void subtotalIsTheSumOfTheLines() {
		PriceBreakdown prices = pricing.price(List.of(line(1290, 2), line(2490, 1)), null);
		assertThat(prices.subtotalCents()).isEqualTo(5070);
		assertThat(prices.discountCents()).isZero();
	}

	@Test
	void shippingIsChargedBelowTheThreshold() {
		PriceBreakdown prices = pricing.price(List.of(line(2000, 2)), null);
		assertThat(prices.shippingCents()).isEqualTo(490);
		assertThat(prices.totalCents()).isEqualTo(4490);
	}

	@Test
	void shippingIsFreeAboveTheThreshold() {
		PriceBreakdown prices = pricing.price(List.of(line(6000, 1)), null);
		assertThat(prices.shippingCents()).isZero();
		assertThat(prices.totalCents()).isEqualTo(6000);
	}

	@Test
	void promoCodeDiscountIsRoundedDown() {
		PriceBreakdown prices = pricing.price(List.of(line(1999, 1)), " bienvenue10 ");
		assertThat(prices.discountCents()).isEqualTo(199);
		assertThat(prices.totalCents()).isEqualTo(1999 - 199 + 490);
	}

	@Test
	void thresholdAppliesAfterTheDiscount() {
		PriceBreakdown prices = pricing.price(List.of(line(5500, 1)), "BIENVENUE10");
		assertThat(prices.discountCents()).isEqualTo(550);
		assertThat(prices.shippingCents()).isEqualTo(490);
		assertThat(prices.totalCents()).isEqualTo(5440);
	}

	@Test
	void unknownPromoCodeIsRejected() {
		assertThatThrownBy(() -> pricing.price(List.of(line(1000, 1)), "NOEL50"))
			.isInstanceOf(UnknownPromoCodeException.class);
	}

	@Test
	void blankPromoCodeMeansNoCode() {
		assertThat(pricing.normalizePromoCode("  ")).isNull();
		assertThat(pricing.normalizePromoCode(null)).isNull();
	}

}

package com.example.demoshop.orders;

/**
 * Montants d'une commande, en centimes d'euro.
 */
public record PriceBreakdown(long subtotalCents, long discountCents, long shippingCents, long totalCents) {
}

package com.example.shop.shared;

import java.math.BigDecimal;

public record Money(BigDecimal amount, String currency) {
}

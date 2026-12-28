package com.example.demoshop.orders;

import java.util.List;

import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;

public record CreateOrderRequest(@NotEmpty @Size(max = 20) List<@Valid @NotNull Line> lines,
		@Size(max = 30) String promoCode) {

	public record Line(@NotNull Long productId, @Min(1) @Max(99) int quantity) {
	}

}

package com.example.demoshop.orders;

import java.net.URI;
import java.security.Principal;
import java.util.List;

import jakarta.validation.Valid;

import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/orders")
public class OrderController {

	private final OrderService service;

	public OrderController(OrderService service) {
		this.service = service;
	}

	@GetMapping
	public List<OrderSummary> list(Principal principal) {
		return service.listFor(principal.getName());
	}

	@GetMapping("/{id}")
	public OrderResponse get(@PathVariable Long id) {
		return service.get(id);
	}

	@PostMapping
	public ResponseEntity<OrderResponse> create(Principal principal, @Valid @RequestBody CreateOrderRequest request) {
		OrderResponse created = service.create(principal.getName(), request);
		return ResponseEntity.created(URI.create("/api/orders/" + created.id())).body(created);
	}

}

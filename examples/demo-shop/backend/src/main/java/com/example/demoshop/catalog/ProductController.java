package com.example.demoshop.catalog;

import java.util.List;

import jakarta.validation.constraints.Size;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/products")
public class ProductController {

	private final ProductCatalog catalog;

	public ProductController(ProductCatalog catalog) {
		this.catalog = catalog;
	}

	@GetMapping
	public List<ProductResponse> list(@RequestParam(name = "q", required = false) @Size(max = 100) String text) {
		return catalog.list(text);
	}

}

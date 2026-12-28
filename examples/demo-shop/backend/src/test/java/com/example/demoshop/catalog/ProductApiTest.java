package com.example.demoshop.catalog;

import org.junit.jupiter.api.Test;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.security.test.context.support.WithMockUser;
import org.springframework.test.web.servlet.MockMvc;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@SpringBootTest
@AutoConfigureMockMvc
class ProductApiTest {

	@Autowired
	private MockMvc mvc;

	@Test
	void anonymousRequestIsUnauthorized() throws Exception {
		mvc.perform(get("/api/products")).andExpect(status().isUnauthorized());
	}

	@Test
	@WithMockUser(username = "bob")
	void productsAreSortedByName() throws Exception {
		mvc.perform(get("/api/products"))
			.andExpect(status().isOk())
			.andExpect(jsonPath("$.length()").value(6))
			.andExpect(jsonPath("$[0].name").value("Carnet ligné A5"));
	}

	@Test
	@WithMockUser(username = "bob")
	void searchIgnoresCase() throws Exception {
		mvc.perform(get("/api/products").param("q", "SAC"))
			.andExpect(status().isOk())
			.andExpect(jsonPath("$.length()").value(1))
			.andExpect(jsonPath("$[0].priceCents").value(2500));
	}

	@Test
	@WithMockUser(username = "bob")
	void tooLongSearchIsRejected() throws Exception {
		mvc.perform(get("/api/products").param("q", "x".repeat(101))).andExpect(status().isBadRequest());
	}

}

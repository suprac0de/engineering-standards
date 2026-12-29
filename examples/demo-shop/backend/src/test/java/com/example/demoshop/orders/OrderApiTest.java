package com.example.demoshop.orders;

import org.junit.jupiter.api.Test;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.http.MediaType;
import org.springframework.security.test.context.support.WithMockUser;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.transaction.annotation.Transactional;

import static org.hamcrest.Matchers.contains;
import static org.hamcrest.Matchers.startsWith;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.csrf;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.header;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@SpringBootTest
@AutoConfigureMockMvc
@Transactional
class OrderApiTest {

	@Autowired
	private MockMvc mvc;

	@Test
	void anonymousRequestIsUnauthorized() throws Exception {
		mvc.perform(get("/api/orders")).andExpect(status().isUnauthorized());
	}

	@Test
	@WithMockUser(username = "alice")
	void customerListsOnlyHerOrders() throws Exception {
		mvc.perform(get("/api/orders"))
			.andExpect(status().isOk())
			.andExpect(jsonPath("$[*].id", contains(2, 1)));
	}

	@Test
	@WithMockUser(username = "alice")
	void customerReadsHerOrder() throws Exception {
		mvc.perform(get("/api/orders/2"))
			.andExpect(status().isOk())
			.andExpect(jsonPath("$.lines.length()").value(2))
			.andExpect(jsonPath("$.totalCents").value(5070));
	}

	@Test
	@WithMockUser(username = "alice")
	void unknownOrderIsNotFound() throws Exception {
		mvc.perform(get("/api/orders/9999"))
			.andExpect(status().isNotFound())
			.andExpect(jsonPath("$.detail").value("Commande introuvable"));
	}

	@Test
	@WithMockUser(username = "alice")
	void customerPlacesAnOrder() throws Exception {
		mvc.perform(post("/api/orders").with(csrf())
			.contentType(MediaType.APPLICATION_JSON)
			.content("{\"lines\":[{\"productId\":3,\"quantity\":1}]}"))
			.andExpect(status().isCreated())
			.andExpect(header().string("Location", startsWith("/api/orders/")))
			.andExpect(jsonPath("$.status").value("PLACED"))
			.andExpect(jsonPath("$.subtotalCents").value(2500))
			.andExpect(jsonPath("$.shippingCents").value(490))
			.andExpect(jsonPath("$.totalCents").value(2990));
	}

	@Test
	@WithMockUser(username = "alice")
	void invalidQuantityIsRejected() throws Exception {
		mvc.perform(post("/api/orders").with(csrf())
			.contentType(MediaType.APPLICATION_JSON)
			.content("{\"lines\":[{\"productId\":3,\"quantity\":0}]}"))
			.andExpect(status().isBadRequest());
	}

	@Test
	@WithMockUser(username = "alice")
	void emptyOrderIsRejected() throws Exception {
		mvc.perform(post("/api/orders").with(csrf()).contentType(MediaType.APPLICATION_JSON).content("{\"lines\":[]}"))
			.andExpect(status().isBadRequest());
	}

	@Test
	@WithMockUser(username = "alice")
	void unknownProductIsRejected() throws Exception {
		mvc.perform(post("/api/orders").with(csrf())
			.contentType(MediaType.APPLICATION_JSON)
			.content("{\"lines\":[{\"productId\":999,\"quantity\":1}]}"))
			.andExpect(status().isBadRequest())
			.andExpect(jsonPath("$.detail").value("Produit inconnu"));
	}

	@Test
	@WithMockUser(username = "alice")
	void unknownPromoCodeIsRejected() throws Exception {
		mvc.perform(post("/api/orders").with(csrf())
			.contentType(MediaType.APPLICATION_JSON)
			.content("{\"lines\":[{\"productId\":3,\"quantity\":1}],\"promoCode\":\"NOEL50\"}"))
			.andExpect(status().isBadRequest())
			.andExpect(jsonPath("$.detail").value("Code promo inconnu"));
	}

	@Test
	@WithMockUser(username = "alice")
	void orderWithoutCsrfTokenIsForbidden() throws Exception {
		mvc.perform(post("/api/orders").contentType(MediaType.APPLICATION_JSON)
			.content("{\"lines\":[{\"productId\":3,\"quantity\":1}]}"))
			.andExpect(status().isForbidden());
	}

}

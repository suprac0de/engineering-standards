package com.example.demoshop.security;

import jakarta.servlet.http.Cookie;

import org.junit.jupiter.api.Test;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.http.MediaType;
import org.springframework.mock.web.MockHttpSession;
import org.springframework.test.annotation.DirtiesContext;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.MvcResult;
import org.springframework.transaction.annotation.Transactional;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.redirectedUrl;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/**
 * Parcours du navigateur, sans le post-processeur {@code csrf()} de spring-security-test (il remplace le dépôt de
 * jetons de l'application) : page de connexion, connexion, lecture, puis requête modifiante avec l'en-tête
 * {@code X-XSRF-TOKEN} copié du cookie {@code XSRF-TOKEN}, comme le fait HttpClient d'Angular.
 */
@SpringBootTest
@AutoConfigureMockMvc
@DirtiesContext(classMode = DirtiesContext.ClassMode.BEFORE_CLASS)
@Transactional
class CsrfCookieTest {

	@Autowired
	private MockMvc mvc;

	private Cookie loginPageToken() throws Exception {
		Cookie token = mvc.perform(get("/login")).andExpect(status().isOk()).andReturn().getResponse()
			.getCookie("XSRF-TOKEN");
		assertThat(token).isNotNull();
		return token;
	}

	@Test
	void browserFlowWithCookieToken() throws Exception {
		Cookie loginToken = loginPageToken();
		MvcResult login = mvc
			.perform(post("/login").cookie(loginToken)
				.header("X-XSRF-TOKEN", loginToken.getValue())
				.param("username", "alice")
				.param("password", "demo"))
			.andExpect(redirectedUrl("/"))
			.andReturn();
		MockHttpSession session = (MockHttpSession) login.getRequest().getSession(false);

		Cookie token = mvc.perform(get("/api/orders").session(session))
			.andExpect(status().isOk())
			.andReturn()
			.getResponse()
			.getCookie("XSRF-TOKEN");
		assertThat(token).isNotNull();
		assertThat(token.getValue()).isNotEqualTo(loginToken.getValue()).isNotEmpty();

		mvc.perform(post("/api/orders").session(session)
			.cookie(token)
			.header("X-XSRF-TOKEN", token.getValue())
			.contentType(MediaType.APPLICATION_JSON)
			.content("{\"lines\":[{\"productId\":1,\"quantity\":1}]}"))
			.andExpect(status().isCreated());
	}

	@Test
	void modifyingRequestWithoutHeaderIsForbidden() throws Exception {
		Cookie loginToken = loginPageToken();
		mvc.perform(post("/login").cookie(loginToken).param("username", "alice").param("password", "demo"))
			.andExpect(status().isForbidden());
	}

	@Test
	void wrongPasswordIsRefused() throws Exception {
		Cookie loginToken = loginPageToken();
		mvc.perform(post("/login").cookie(loginToken)
			.header("X-XSRF-TOKEN", loginToken.getValue())
			.param("username", "alice")
			.param("password", "wrong"))
			.andExpect(redirectedUrl("/login?error"));
	}

}

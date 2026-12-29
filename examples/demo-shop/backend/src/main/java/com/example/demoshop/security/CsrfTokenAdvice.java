package com.example.demoshop.security;

import jakarta.servlet.http.HttpServletResponse;

import org.springframework.security.web.csrf.CsrfToken;
import org.springframework.web.bind.annotation.ControllerAdvice;
import org.springframework.web.bind.annotation.ModelAttribute;

/**
 * Charge le jeton CSRF à chaque requête traitée par un contrôleur : Spring Security le charge sinon à la demande, et
 * le cookie {@code XSRF-TOKEN}, vidé à la connexion, ne serait pas renvoyé avant la première requête modifiante du
 * frontend. Méthode décrite dans la documentation de Spring Security 7.2 (page CSRF, « Other JavaScript
 * Applications »).
 */
@ControllerAdvice
public class CsrfTokenAdvice {

	@ModelAttribute
	public void loadCsrfToken(HttpServletResponse response, CsrfToken csrfToken) {
		response.setHeader(csrfToken.getHeaderName(), csrfToken.getToken());
	}

}

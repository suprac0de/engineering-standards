package com.example.demoshop.security;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.security.core.userdetails.User;
import org.springframework.security.core.userdetails.UserDetailsService;
import org.springframework.security.crypto.factory.PasswordEncoderFactories;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.security.provisioning.InMemoryUserDetailsManager;

/**
 * Deux clients fictifs de démonstration, {@code alice} et {@code bob}, mot de passe {@code demo}. Une application
 * réelle délègue l'identité à un fournisseur (OIDC) ou stocke des empreintes en base, jamais des comptes dans le code.
 */
@Configuration(proxyBeanMethods = false)
public class DemoUsers {

	@Bean
	PasswordEncoder passwordEncoder() {
		return PasswordEncoderFactories.createDelegatingPasswordEncoder();
	}

	@Bean
	UserDetailsService userDetailsService(PasswordEncoder encoder) {
		return new InMemoryUserDetailsManager(customer("alice", encoder), customer("bob", encoder));
	}

	private static org.springframework.security.core.userdetails.UserDetails customer(String name,
			PasswordEncoder encoder) {
		return User.withUsername(name).password(encoder.encode("demo")).roles("CUSTOMER").build();
	}

}

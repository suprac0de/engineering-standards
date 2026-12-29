package com.example.demoshop.shared;

import com.example.demoshop.orders.OrderNotFoundException;
import com.example.demoshop.orders.UnknownProductException;
import com.example.demoshop.orders.UnknownPromoCodeException;

import org.springframework.http.HttpStatus;
import org.springframework.http.ProblemDetail;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

/**
 * Erreurs métier au format Problem Details (RFC 9457), sans détail interne. Les erreurs du framework (validation,
 * requête mal formée) suivent le même format ({@code spring.mvc.problemdetails.enabled}).
 */
@RestControllerAdvice
public class ApiExceptionHandler {

	@ExceptionHandler(OrderNotFoundException.class)
	ProblemDetail orderNotFound(OrderNotFoundException ex) {
		return ProblemDetail.forStatusAndDetail(HttpStatus.NOT_FOUND, ex.getMessage());
	}

	@ExceptionHandler({ UnknownProductException.class, UnknownPromoCodeException.class })
	ProblemDetail invalidOrder(RuntimeException ex) {
		return ProblemDetail.forStatusAndDetail(HttpStatus.BAD_REQUEST, ex.getMessage());
	}

}

package com.example.demoshop.orders;

import java.util.List;

import org.springframework.data.jpa.repository.JpaRepository;

public interface OrderRepository extends JpaRepository<CustomerOrder, Long> {

	List<CustomerOrder> findByCustomerOrderByCreatedAtDesc(String customer);

}

// ShopController.java: 요청을 받아 저장소와 해시 클래스로 넘깁니다(02-06).
// 요청 매개변수가 source, ProductRepository의 쿼리 실행이 sink입니다. 클래스를 넘는 흐름입니다.
package com.example.shop;

import java.util.List;
import java.util.Map;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class ShopController {

    private final ProductRepository products;
    private final PasswordHasher hasher;
    private final JdbcTemplate jdbc;

    public ShopController(ProductRepository products, PasswordHasher hasher, JdbcTemplate jdbc) {
        this.products = products;
        this.hasher = hasher;
        this.jdbc = jdbc;
    }

    @GetMapping("/api/products")
    public List<Map<String, Object>> search(@RequestParam(defaultValue = "") String q) {
        return products.search(q);
    }

    public record Credentials(String email, String password) {
    }

    @PostMapping("/api/auth/register")
    public Map<String, Object> register(@RequestBody Credentials body) {
        jdbc.update("INSERT INTO users (email, password_hash) VALUES (?, ?)", body.email(), hasher.hash(body.password()));
        return Map.of("email", body.email());
    }
}

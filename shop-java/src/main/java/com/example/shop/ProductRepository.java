// ProductRepository.java: 상품 검색 쿼리입니다. shop-api V01을 Java로 옮긴 곳입니다(02-06).
// FindSecBugs의 SQL 주입 규칙과 CodeQL Java 쿼리가 찾는지 봅니다.
package com.example.shop;

import java.util.List;
import java.util.Map;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Repository;

@Repository
public class ProductRepository {

    private final JdbcTemplate jdbc;

    public ProductRepository(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public List<Map<String, Object>> search(String q) {
        // V01: 검색어를 SQL 문자열에 그대로 이어 붙입니다(fixes/V01.patch에서 고침).
        String sql = "SELECT id, name, price FROM products WHERE name LIKE '%" + q + "%' ORDER BY id";
        return jdbc.queryForList(sql);
    }
}

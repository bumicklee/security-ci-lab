// ShopJavaApplication.java: shop-java 모듈의 시작점입니다(02-06).
// 이 모듈은 SAST 실습용입니다. 실행해서 쓰지 않아도 됩니다. 띄운다면 127.0.0.1:8081에서만 엽니다.
package com.example.shop;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication
public class ShopJavaApplication {

    public static void main(String[] args) {
        SpringApplication.run(ShopJavaApplication.class, args);
    }
}

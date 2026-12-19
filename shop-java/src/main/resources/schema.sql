-- schema.sql: shop-java의 메모리 DB 테이블입니다(02-06).
CREATE TABLE IF NOT EXISTS products (id INT AUTO_INCREMENT PRIMARY KEY, name VARCHAR(100) NOT NULL, price INT NOT NULL);
CREATE TABLE IF NOT EXISTS users (id INT AUTO_INCREMENT PRIMARY KEY, email VARCHAR(254) NOT NULL UNIQUE, password_hash VARCHAR(200) NOT NULL);
INSERT INTO products (name, price) VALUES ('Basic T-Shirt', 15000), ('Steel Water Bottle', 18000);

// PasswordHasher.java: 비밀번호 해시입니다. shop-api V10을 Java로 옮긴 곳입니다(02-06).
// FindSecBugs의 약한 해시 규칙이 찾는지 봅니다.
package com.example.shop;

import java.security.GeneralSecurityException;
import java.security.SecureRandom;
import java.util.HexFormat;

import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.PBEKeySpec;

import org.springframework.stereotype.Component;

@Component
public class PasswordHasher {

    private static final int ITERATIONS = 600_000;
    private final SecureRandom random = new SecureRandom();

    // V10 고침: 사용자마다 다른 솔트를 붙인 PBKDF2-HMAC-SHA256으로 해시합니다(JDK 내장).
    public String hash(String password) {
        byte[] salt = new byte[16];
        random.nextBytes(salt);
        try {
            PBEKeySpec spec = new PBEKeySpec(password.toCharArray(), salt, ITERATIONS, 256);
            byte[] hash = SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256").generateSecret(spec).getEncoded();
            HexFormat hex = HexFormat.of();
            return "pbkdf2$" + ITERATIONS + "$" + hex.formatHex(salt) + "$" + hex.formatHex(hash);
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException(e);
        }
    }
}

// PasswordHasher.java: 비밀번호 해시입니다. shop-api V10을 Java로 옮긴 곳입니다(02-06).
// FindSecBugs의 약한 해시 규칙이 찾는지 봅니다.
package com.example.shop;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;

import org.springframework.stereotype.Component;

@Component
public class PasswordHasher {

    // V10: 비밀번호를 솔트 없는 MD5로 해시합니다(fixes/V10.patch에서 고침).
    public String hash(String password) {
        try {
            MessageDigest md = MessageDigest.getInstance("MD5");
            return HexFormat.of().formatHex(md.digest(password.getBytes(StandardCharsets.UTF_8)));
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
    }
}

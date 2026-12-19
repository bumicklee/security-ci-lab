// main.go: gosec 실습용 짧은 Go 예제입니다(02-06).
// 빌드·실행하지 않습니다. 정적 검사 대상으로만 씁니다. 취약한 모양만 있습니다.
package main

import (
	"crypto/md5"
	"database/sql"
	"fmt"
	"os/exec"
)

// G401·G501 예상: MD5를 씁니다(shop-api V10과 같은 모양).
func hashPassword(pw string) string {
	return fmt.Sprintf("%x", md5.Sum([]byte(pw)))
}

// G202 예상: SQL을 문자열로 조립합니다(shop-api V01과 같은 모양).
func findUser(db *sql.DB, id string) *sql.Row {
	return db.QueryRow("SELECT * FROM users WHERE id = '" + id + "'")
}

// G204 예상: 사용자 입력이 명령 인자로 들어갑니다(shop-api V05와 같은 모양).
func makeThumb(name string) error {
	return exec.Command("sh", "-c", "convert "+name+" thumb.png").Run()
}

func main() {
	_ = hashPassword
	_ = findUser
	_ = makeThumb
}

# app.py: Bandit·pip-audit 비교용 짧은 Python 예제입니다(02-06, 04-02).
# 실행하지 않습니다. 정적 검사 대상으로만 씁니다. 취약한 모양만 있습니다.
import hashlib
import subprocess


def make_thumb(name):
    # B602 예상: 사용자 입력을 셸 문자열로 넘깁니다(shop-api V05와 같은 모양)
    return subprocess.run(f"convert {name} thumb.png", shell=True, check=False)


def hash_password(pw):
    # B324 예상: MD5로 비밀번호를 해시합니다(shop-api V10과 같은 모양)
    return hashlib.md5(pw.encode()).hexdigest()


def find_user(conn, user_id):
    # B608 예상: SQL을 문자열로 조립합니다(shop-api V01과 같은 모양)
    return conn.execute("SELECT * FROM users WHERE id = '" + user_id + "'").fetchone()

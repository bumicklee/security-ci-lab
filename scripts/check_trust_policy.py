#!/usr/bin/env python3
"""check_trust_policy.py: OIDC 신뢰 정책의 조건을 예시 토큰 값과 대조합니다(08-08).

IAM 정책 평가를 흉내 낸 아주 작은 검사입니다. AWS는 부르지 않습니다.
StringEquals·StringLike 조건의 aud·sub 키만 봅니다(StringLike의 * 와 ? 지원).
샘플마다 「허용될까」를 계산해 should_allow와 다르면 실패(종료 코드 1)합니다.
정책에 IAM이 모르는 키(예: 설명용 _설명)가 있어도 실패합니다. IAM은 그런 정책을 저장하지 않습니다.
설명은 정책 파일이 아니라 infra/aws-oidc/README.md에 둡니다.
종료 코드: 0 통과, 1 실패, 2 사용법 오류.
"""
import fnmatch
import json
import sys

PREFIX = "token.actions.githubusercontent.com:"
# IAM JSON 정책 문법의 최상위 키와 Statement 안의 키입니다.
POLICY_KEYS = {"Version", "Id", "Statement"}
STATEMENT_KEYS = {"Sid", "Effect", "Principal", "NotPrincipal", "Action", "NotAction",
                  "Resource", "NotResource", "Condition"}


def unknown_keys(policy):
    """IAM이 모르는 키를 「위치: 키」 목록으로 돌려줍니다."""
    bad = [f"최상위: {k}" for k in policy if k not in POLICY_KEYS]
    for i, st in enumerate(as_list(policy.get("Statement", []))):
        bad += [f"Statement[{i}]: {k}" for k in st if k not in STATEMENT_KEYS]
    return bad


def as_list(v):
    return v if isinstance(v, list) else [v]


def statement_allows(st, claims):
    if st.get("Effect") != "Allow":
        return False
    cond = st.get("Condition") or {}
    for op, kv in cond.items():
        for key, expected in kv.items():
            if not key.startswith(PREFIX):
                continue
            claim = claims.get(key[len(PREFIX):])
            if claim is None:
                return False
            vals = as_list(expected)
            if op == "StringEquals":
                ok = claim in vals
            elif op == "StringLike":
                ok = any(fnmatch.fnmatchcase(claim, v) for v in vals)
            else:
                print(f"[경고] 모르는 조건 연산자 {op}는 건너뜁니다.", file=sys.stderr)
                continue
            if not ok:
                return False
    return True


def allows(policy, claims):
    return any(statement_allows(st, claims) for st in as_list(policy.get("Statement", [])))


def check(policy, samples):
    """(이름, 기대, 실제) 목록과 실패 수를 돌려줍니다."""
    rows, bad = [], 0
    for s in samples:
        got = allows(policy, {"sub": s.get("sub"), "aud": s.get("aud")})
        exp = bool(s.get("should_allow"))
        rows.append((s.get("name", s.get("sub")), exp, got))
        bad += exp != got
    return rows, bad


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 2:
        print("사용법: check_trust_policy.py <신뢰 정책.json> <샘플.json>", file=sys.stderr)
        return 2
    with open(args[0], encoding="utf-8") as f:
        policy = json.load(f)
    with open(args[1], encoding="utf-8") as f:
        samples = json.load(f)["samples"]
    rows, bad = check(policy, samples)
    print(f"정책: {args[0]}")
    for name, exp, got in rows:
        mark = "맞음" if exp == got else "다름"
        print(f"  [{mark}] {name}: 바람={'허용' if exp else '거부'}, 계산={'허용' if got else '거부'}")
    extra = unknown_keys(policy)
    for k in extra:
        print(f"  [키] IAM이 모르는 키입니다. 설명은 README로 옮기세요: {k}")
    if bad or extra:
        msg = []
        if bad:
            msg.append(f"바라는 결과와 다른 샘플 {bad}개")
        if extra:
            msg.append(f"IAM이 모르는 키 {len(extra)}개")
        print("[실패] " + ", ".join(msg))
        return 1
    print("[통과] 모든 샘플이 바라는 결과와 같습니다.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

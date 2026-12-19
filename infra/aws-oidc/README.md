# infra/aws-oidc: GitHub Actions OIDC 신뢰 정책 예시(08-08)

이 폴더는 08-08(CI 자체 보안)에서 씁니다. 실제 AWS를 부르지 않습니다. `make check-trust-policy`가 `scripts/check_trust_policy.py`로 정책과 예시 토큰 값을 대조할 뿐입니다.

| 파일 | 내용 |
|---|---|
| `trust-policy.json` | 새 sub 형식으로 쓴 IAM 역할 신뢰 정책입니다. `production` 환경을 참조하는 잡만 역할을 받습니다 |
| `trust-policy.legacy.json` | 비교용으로 옛 sub 형식(`repo:OWNER/REPO:ref:refs/heads/main`)으로 쓴 정책입니다 |
| `sample-subs.json` | 실습 저장소의 잡이 받을 것으로 예상하는 OIDC 토큰 값과, 우리가 바라는 결과(`should_allow`)입니다 |

## 정책 파일에 설명을 넣지 않는 이유

IAM 정책 문법은 최상위에 `Version`, `Id`, `Statement`만 받습니다. `_설명` 같은 키를 넣으면 IAM이 정책을 거부합니다. 그래서 두 정책 파일은 콘솔이나 `aws iam create-role --assume-role-policy-document file://…`에 그대로 넣을 수 있는 모양으로 두고, 설명은 이 파일에 적습니다. `check_trust_policy.py`도 IAM이 모르는 키가 있으면 실패합니다.

## trust-policy.json

- 계정 `111122223333`은 문서용 값입니다.
- `sub`는 2026-07-15 이후 만든 저장소의 바뀌지 않는 형식(`repo:OWNER@ID/REPO@ID:…`)을 씁니다(SC D 2절). `example-owner@1234567/security-ci-lab@7654321` 부분은 자기 공개 포크의 소유자·저장소 이름과 ID로 바꿉니다.
- `aud`는 AWS용 값 `sts.amazonaws.com`입니다.
- 끝의 `environment:production`은 `production` 환경을 참조하는 잡만 허용한다는 뜻입니다.

## trust-policy.legacy.json

- 옛 형식에는 ID가 없고 브랜치 형식(`ref:refs/heads/main`)입니다. 2026-07-15 이후 만든 실습 저장소의 토큰과는 맞지 않습니다.
- environment를 쓰는 잡은 environment 형식의 sub를 받으므로, ref 형식 조건과도 맞지 않습니다.
- 그래서 `make check-trust-policy`의 둘째 줄(이 파일)은 실패하는 것이 정상입니다. Makefile은 이 줄 앞에 `-`를 붙여 실패해도 멈추지 않게 했습니다.

## sample-subs.json

세 경우가 있습니다. `production` 환경 잡은 허용돼야 하고, PR 잡과 `staging` 환경 잡은 거부돼야 합니다. 이 파일은 IAM에 넣는 정책이 아니므로 `_설명` 키를 그대로 둡니다.

<!-- pull_request_template.md: PR을 열 때 자동으로 채워지는 양식입니다(07-05, 10-03). -->

## 무엇을 바꿨나요

-

## 보안 확인

- [ ] 고친 취약점이 있다면 V 번호: (예: V12)
- [ ] 재현 테스트 링크: (고치기 전에는 실패하고 고친 뒤에는 통과하는 테스트, 예: shop-api/test/…)
- [ ] 새 엔드포인트를 더했다면 07-03 권한 시험(templates/authz-test-matrix.md)을 함께 냈나요: 다른 사용자로 부르면 막히는 테스트(shop-api/test/…)
- [ ] 새 의존성이나 판 변경이 있다면 이유(package-lock.json도 같은 커밋에 넣었나요):
- [ ] 새 예외(억제 주석, 무시 목록)를 넣었다면 exceptions/exceptions.json 항목 ID와 만료일:
- [ ] 워크플로를 바꿨다면 액션을 커밋 SHA로 고정했나요

## 검사 결과

`make check` 결과나 CI 링크를 붙입니다.

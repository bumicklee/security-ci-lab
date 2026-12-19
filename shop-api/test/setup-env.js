// test/setup-env.js: 테스트용 환경 변수입니다. 모든 테스트 파일보다 먼저 실행됩니다.
// V06 패치 뒤에는 JWT_SECRET이 없으면 앱이 시작하지 않으므로 여기서 테스트 전용 값을 넣습니다.
process.env.NODE_ENV = 'test';
process.env.JWT_SECRET = process.env.JWT_SECRET || 'FAKE-test-only-jwt-key-not-secret';

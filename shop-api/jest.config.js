// jest.config.js: 7부 보안 테스트 설정입니다(07-03~07-05).
// 서버를 띄우지 않고 supertest로 앱 객체에 직접 요청합니다. DB는 테스트마다 메모리에 새로 만듭니다.
module.exports = {
  testEnvironment: 'node',
  testMatch: ['<rootDir>/test/**/*.test.js'],
  setupFiles: ['<rootDir>/test/setup-env.js'],
  testTimeout: 10000,
};

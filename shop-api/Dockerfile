# Dockerfile: shop-api 이미지를 만듭니다. V19 수정 패치를 적용한 모양입니다(05-01).
# 빌드 단계에서 의존성을 설치하고, 실행 단계는 셸 없는 distroless 이미지에 nonroot로 둡니다.
# 두 FROM은 태그와 다이제스트를 함께 적습니다. 값은 tools.lock의 node-build, distroless-nodejs24 줄과 같습니다(2026-12-15).
# V05 수정 패치를 먼저 적용합니다. 실행 이미지에 셸이 없어 V05의 셸 명령(exec)이 조용히 실패합니다.

# 빌드 단계: 실행 단계와 같은 Debian 13 계열을 씁니다. 네이티브 모듈(better-sqlite3)이 같은 glibc를 보게 하려는 것입니다.
FROM node:24-trixie-slim@sha256:dba4ec110a0d6a2f5c030319586a231e634325e344b80577e25f9cbf303aa6f7 AS build
WORKDIR /app
COPY package.json package-lock.json ./
# 이 이미지의 npm은 11이라 allowScripts를 따르지 않습니다. npm 12.2.3을 먼저 깔고 lockfile 그대로 설치합니다(04-09).
# 개발용 의존성은 빼고, 설치 스크립트는 package.json의 allowScripts에 적은 것만 실행됩니다.
RUN npm install -g npm@12.2.3 && npm ci --omit=dev
COPY . .

# 실행 단계: 셸과 패키지 관리자가 없는 이미지입니다.
FROM gcr.io/distroless/nodejs24-debian13:nonroot@sha256:5fdb66b60fd1637afb585b529db7d4a3c58df77d6deecae93e6fb918844497fe
WORKDIR /app
ENV NODE_ENV=production HOST=0.0.0.0 PORT=8080
# nonroot 사용자의 UID는 65532입니다(이미지 설정에서 확인, 2026-12-15).
COPY --from=build --chown=nonroot:nonroot /app /app
USER nonroot
EXPOSE 8080
# distroless 엔트리포인트가 이미 node이므로 스크립트 경로만 줍니다.
HEALTHCHECK --interval=30s --timeout=3s --retries=3 CMD ["/nodejs/bin/node", "healthcheck.js"]
CMD ["server.js"]

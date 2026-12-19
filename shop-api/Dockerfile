# Dockerfile: shop-api 이미지를 만듭니다. 05-01(Hadolint·trivy config·Checkov)에서 V19를 찾습니다.
# 일부러 나쁜 모양으로 만들었습니다. 고친 모양은 fixes/V19.patch에 있습니다.
# V19: latest 태그, root 실행, 쓰지 않는 도구 설치, 캐시 정리 없음, HEALTHCHECK 없음.

FROM node:latest

# V19: 앱에 필요 없는 도구를 설치하고 패키지 판을 고정하지 않습니다.
RUN apt-get update && apt-get install -y curl vim netcat-openbsd imagemagick

WORKDIR /app
COPY . .

# V19: lockfile 대신 npm install을 씁니다. 개발용 의존성까지 들어갑니다.
RUN npm install

EXPOSE 8080
ENV HOST=0.0.0.0

# V19: root로 실행합니다.
USER root
CMD ["node", "server.js"]

# exclude_hook.py: ZAP 패키지 스캔(zap-baseline.py, zap-full-scan.py, zap-api-scan.py)에 --hook로 붙이는 훅입니다(06-06, 06-09).
# ZAP이 켜지자마자 /api/images/fetch(V04)를 spider, 능동 스캔, 프록시 기록에서 뺍니다.
# 이 경로는 앱이 바깥 주소로 요청을 보내게 만들 수 있어, 스캐너가 부르지 않게 하려는 것입니다.
# Makefile이 이 파일을 out/zap/<종류>/로 복사하고 /zap/wrk/exclude_hook.py로 붙입니다.

EXCLUDE_REGEX = ".*/api/images/fetch.*"


def zap_started(zap, target):
    """ZAP이 켜진 뒤 스캔 전에 한 번 불립니다."""
    zap.core.exclude_from_proxy(EXCLUDE_REGEX)
    zap.spider.exclude_from_scan(EXCLUDE_REGEX)
    zap.ascan.exclude_from_scan(EXCLUDE_REGEX)
    print(f"[훅] 스캔에서 뺀 경로: {EXCLUDE_REGEX}")

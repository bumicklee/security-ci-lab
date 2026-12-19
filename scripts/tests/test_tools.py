# test_tools.py: 예외·고정·우선순위·가림·지표·권한 스크립트의 단위 테스트입니다.
# 04-05, 05-07, 06-04, 08-05, 08-08, 09-05에서 쓰는 스크립트를 검사합니다.
# 실행: python3 -m unittest discover -s scripts/tests (make test-scripts)
import datetime as dt
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent
DATA = SCRIPTS / "testdata"
sys.path.insert(0, str(SCRIPTS))

import audit_permissions  # noqa: E402
import check_exceptions  # noqa: E402
import check_pins  # noqa: E402
import check_trust_policy  # noqa: E402
import enrich_epss_kev as enrich  # noqa: E402
import metrics  # noqa: E402
import redact  # noqa: E402

TODAY = dt.date(2026, 12, 15)


class CheckExceptionsTest(unittest.TestCase):
    def test_ok_dir(self):
        rc = check_exceptions.main(["--dir", str(DATA / "exceptions-ok"), "--today", "2026-12-15"])
        self.assertEqual(rc, 0)

    def test_expired_and_missing_expiry(self):
        p, _ = check_exceptions.check_json(DATA / "exceptions-expired" / "exceptions.json", TODAY)
        self.assertEqual(len(p), 1)
        p, _ = check_exceptions.check_osv_toml(DATA / "exceptions-expired" / "osv-scanner.toml", TODAY)
        self.assertIn("effectiveUntil 없음", p[0])
        p, _ = check_exceptions.check_trivyignore(DATA / "exceptions-expired" / ".trivyignore", TODAY)
        self.assertEqual(len(p), 1)
        rc = check_exceptions.main(["--dir", str(DATA / "exceptions-expired"), "--today", "2026-12-15"])
        self.assertEqual(rc, 1)

    def test_old_python_stops_with_2(self):
        from unittest import mock
        with mock.patch.object(check_exceptions.sys, "version_info", (3, 10, 14)):
            rc = check_exceptions.main(["--dir", str(DATA / "exceptions-ok"), "--today", "2026-12-15"])
        self.assertEqual(rc, 2)

    def test_same_day_is_still_valid(self):
        rc = check_exceptions.main(["--dir", str(DATA / "exceptions-ok"), "--today", "2027-01-31"])
        self.assertEqual(rc, 0)
        rc = check_exceptions.main(["--dir", str(DATA / "exceptions-ok"), "--today", "2027-02-01"])
        self.assertEqual(rc, 1)


class CheckPinsTest(unittest.TestCase):
    def test_uses_classes(self):
        self.assertEqual(check_pins.classify_uses("actions/checkout@v7", None)[0], "tag")
        self.assertEqual(check_pins.classify_uses("a/b@" + "1" * 40, None), ("sha", None))
        self.assertEqual(check_pins.classify_uses("a/b@" + "0" * 40, "# v1 TODO(P2 확인)")[0], "sha(자리표시)")
        kind, prob = check_pins.classify_uses("aquasecurity/trivy-action@0.34.0", None)
        self.assertIn("침해", prob)
        self.assertEqual(check_pins.classify_uses("./local", None), ("local", None))

    def test_images(self):
        self.assertEqual(check_pins.classify_image("node:latest")[0], "tag(latest)")
        self.assertIn("침해", check_pins.classify_image("aquasec/trivy:0.69.4")[1])
        self.assertEqual(check_pins.classify_image("x@sha256:TODO-P2")[0], "digest(자리표시)")
        self.assertEqual(check_pins.classify_image("security-ci-lab/shop-api:local")[1], None)

    def test_scan_workflow_file(self):
        found = check_pins.scan_text_file(DATA / "workflows" / "demo.yml")
        refs = {f[0] for f in found}
        self.assertIn("actions/checkout@v7", refs)
        self.assertIn("node:latest", refs)
        self.assertEqual(len([f for f in found if f[3]]), 4)


class EnrichTest(unittest.TestCase):
    def test_epss_strings_become_float_and_bad_rows_skip(self):
        m = enrich.epss_map(json.loads((DATA / "epss.json").read_text()))
        self.assertAlmostEqual(m["CVE-2021-23337"][0], 0.2)
        self.assertNotIn("CVE-2020-28500", m)

    def test_buckets_trivy(self):
        f = enrich.parse_findings(json.loads((DATA / "trivy-fs.json").read_text()))
        epss = enrich.epss_map(json.loads((DATA / "epss.json").read_text()))
        kev = enrich.kev_set(json.loads((DATA / "kev.json").read_text()))
        vex = enrich.vex_map(json.loads((DATA / "vex.json").read_text()))
        by = {x["id"]: x["bucket"] for x in enrich.enrich(f, epss, kev, vex)}
        self.assertEqual(by["CVE-2021-23337"], "기록만")  # EPSS가 높아도 VEX not_affected
        self.assertEqual(by["CVE-2020-28500"], "지금 고침")  # KEV
        self.assertEqual(by["CVE-2022-25883"], "이번 주기")
        md = enrich.to_markdown(enrich.enrich(f, epss, kev, vex))
        self.assertIn("## CVSS 순서와 비교", md)

    def test_grype_aliases(self):
        f = enrich.parse_findings(json.loads((DATA / "grype.json").read_text()))
        self.assertEqual(f[0]["cvss"], 7.5)
        self.assertEqual(enrich.cve_ids(f[0]), ["CVE-2022-25883"])

    def test_unknown_input(self):
        with self.assertRaises(ValueError):
            enrich.parse_findings({"x": 1})

    def test_online_network_failure_exits_3(self):
        # 네트워크로 받지 못하면 빈 값으로 계속하지 않고 종료 코드 3으로 멈춥니다.
        from unittest import mock

        def fail(*a, **k):
            raise OSError("네트워크 없음(시험)")

        with tempfile.TemporaryDirectory() as d, mock.patch.object(enrich.urllib.request, "urlopen", fail):
            out = Path(d) / "priority.md"
            rc = enrich.main(["--input", str(DATA / "trivy-fs.json"), "--online", "--output", str(out)])
            self.assertEqual(rc, 3)
            self.assertFalse(out.exists())

    def test_offline_kev_example_has_all_fields(self):
        kev = json.loads((SCRIPTS.parent / "data" / "kev.json").read_text(encoding="utf-8"))
        item = kev["vulnerabilities"][0]
        for key in ("knownRansomwareCampaignUse", "forensicTriage", "notes", "cwes"):
            self.assertIn(key, item)
        self.assertEqual(enrich.kev_set(kev), {"CVE-0000-0001"})


class RedactTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        for n in ("zap-report.json", "zap-report.xml", "schemathesis.ndjson"):
            shutil.copy(DATA / n, self.tmp / n)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_json(self):
        out, n = redact.redact_file(self.tmp / "zap-report.json")
        text = out.read_text(encoding="utf-8")
        self.assertEqual(out.name, "zap-report.redacted.json")
        self.assertNotIn("FAKE-ATTACK-VALUE", text)
        self.assertNotIn("curl ", text)
        self.assertIn("10038", text)
        self.assertEqual(n, 3)

    def test_xml(self):
        out, n = redact.redact_file(self.tmp / "zap-report.xml")
        text = out.read_text(encoding="utf-8")
        self.assertNotIn("FAKE-EVIDENCE", text)
        self.assertIn("10021", text)
        self.assertEqual(n, 3)

    def test_ndjson(self):
        out, n = redact.redact_file(self.tmp / "schemathesis.ndjson")
        lines = out.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 2)
        self.assertEqual(json.loads(lines[0])["curl"], redact.MASK)
        self.assertEqual(n, 2)

    def test_html_is_redacted_to_copy(self):
        # 2026-12-15 랩 수정: HTML도 가린 사본(*.redacted.html)을 만듭니다. 자세한 시험은 test_labfix.py
        p = self.tmp / "r.html"
        p.write_text("<html></html>")
        o, n = redact.redact_file(p)
        self.assertEqual((o.name, n), ("r.redacted.html", 0))


class MetricsTest(unittest.TestCase):
    def test_compute(self):
        data = json.loads((DATA / "defectdojo.json").read_text())["results"]
        m = metrics.compute(data, "2026-11", 2)
        self.assertEqual(m["고친 수"], 2)
        self.assertEqual(m["수정까지 걸린 시간(중앙값)"], 12.5)  # 4일과 21일의 중앙값
        self.assertEqual(m["새로 생긴 수"], 4)  # 1, 2, 4, 5
        # 비율의 분모는 그달 새 결과 4건입니다(파일 전체 5건이 아님).
        self.assertAlmostEqual(m["오탐 비율"], 0.25)  # 2
        self.assertAlmostEqual(m["예외 비율"], 0.25)  # 5. 3은 10월에 생겨 빠짐
        # 그달 말 열린 결과: 4(active). 2는 오탐, 5는 날짜 없이 닫힘(active false)이라 뺌
        self.assertEqual(m["그달 말 열린 수"], 1)
        self.assertEqual(m["가장 오래 열린 결과"], 10)  # 11-20부터 11-30까지
        sev = {r[0]: r for r in m["심각도별"]}
        self.assertEqual(sev["High"], ("High", 4, 1, 1))
        self.assertEqual(sev["Critical"], ("Critical", 21, 1, 0))
        md = metrics.to_markdown(m)
        self.assertIn("잘못 읽기 쉬운 점", md)
        self.assertIn("| 수정까지 걸린 시간(중앙값) | 12.5일 (2건 기준) |", md)
        self.assertIn("## 심각도별", md)


class TrustPolicyTest(unittest.TestCase):
    def test_string_like(self):
        policy = json.loads((DATA / "trust-policy.json").read_text())
        ok = {"sub": "repo:example-owner/security-ci-lab:pull_request", "aud": "sts.amazonaws.com"}
        self.assertTrue(check_trust_policy.allows(policy, ok))
        other = dict(ok, sub="repo:someone-else/security-ci-lab:pull_request")
        self.assertFalse(check_trust_policy.allows(policy, other))
        bad_aud = dict(ok, aud="other")
        self.assertFalse(check_trust_policy.allows(policy, bad_aud))

    def test_mismatch_counts(self):
        policy = json.loads((DATA / "trust-policy.json").read_text())
        samples = [{"name": "PR", "sub": "repo:example-owner/security-ci-lab:pull_request",
                    "aud": "sts.amazonaws.com", "should_allow": False}]
        _, bad = check_trust_policy.check(policy, samples)
        self.assertEqual(bad, 1)  # 와일드카드 정책은 PR 잡까지 허용합니다. 08-08의 요점입니다

    def test_unknown_keys_fail(self):
        # IAM은 _설명 같은 키가 든 정책을 거부합니다. 설명은 infra/aws-oidc/README.md에 둡니다.
        policy = json.loads((DATA / "trust-policy.json").read_text())
        self.assertEqual(check_trust_policy.unknown_keys(policy), [])
        noted = dict(policy, _설명="설명")
        noted["Statement"] = [dict(policy["Statement"][0], _이유="x")]
        self.assertEqual(check_trust_policy.unknown_keys(noted), ["최상위: _설명", "Statement[0]: _이유"])
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "policy.json"
            p.write_text(json.dumps(noted, ensure_ascii=False), encoding="utf-8")
            samples = Path(d) / "samples.json"
            samples.write_text(json.dumps({"samples": []}), encoding="utf-8")
            self.assertEqual(check_trust_policy.main([str(p), str(samples)]), 1)

    def test_lab_policies_are_iam_clean(self):
        base = SCRIPTS.parent / "infra" / "aws-oidc"
        for name in ("trust-policy.json", "trust-policy.legacy.json"):
            policy = json.loads((base / name).read_text(encoding="utf-8"))
            self.assertEqual(check_trust_policy.unknown_keys(policy), [], name)
        rc = check_trust_policy.main([str(base / "trust-policy.json"), str(base / "sample-subs.json")])
        self.assertEqual(rc, 0)


class AuditPermissionsTest(unittest.TestCase):
    def test_table(self):
        rows = audit_permissions.audit([DATA / "workflows"])
        got = {(Path(r[0]).name, r[1]): r[3] for r in rows}
        self.assertEqual(got[("demo.yml", "워크플로")], "권한 없음")
        self.assertEqual(got[("demo.yml", "build")], "쓰기 있음")
        self.assertEqual(got[("nodecl.yml", "-")], "기본값 따름")

    def test_exit_code(self):
        # 선언 없는 nodecl.yml이 있으면 1, 잡에 둔 쓰기 권한(demo.yml build)만으로는 실패하지 않습니다.
        probs = audit_permissions.problems(audit_permissions.audit([DATA / "workflows"]))
        self.assertEqual([(Path(p[0]).name, p[2]) for p in probs], [("nodecl.yml", "permissions 선언 없음")])
        self.assertEqual(audit_permissions.main([str(DATA / "workflows")]), 1)
        self.assertEqual(audit_permissions.main(["--report-only", str(DATA / "workflows")]), 0)
        self.assertEqual(audit_permissions.main([str(DATA / "workflows" / "demo.yml")]), 0)
        self.assertEqual(audit_permissions.main([str(DATA / "no-such-dir")]), 2)

    def test_write_all_and_top_level_write_are_problems(self):
        rows = [("a.yml", "워크플로", "write-all", "쓰기 있음"),
                ("b.yml", "워크플로", "contents: write", "쓰기 있음"),
                ("c.yml", "build", "security-events: write", "쓰기 있음")]
        self.assertEqual([p[0] for p in audit_permissions.problems(rows)], ["a.yml", "b.yml"])


if __name__ == "__main__":
    unittest.main()

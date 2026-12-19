"""test_labfix.py: 랩 수정(2026-12-15)으로 더한 동작을 시험합니다. check_pins, redact(HTML), openapi_exclude."""
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent
sys.path.insert(0, str(SCRIPTS))

import check_pins  # noqa: E402
import openapi_exclude  # noqa: E402
import redact  # noqa: E402


class CheckPinsLabfixTest(unittest.TestCase):
    def test_compromised_trivy_with_digest_still_fails(self):
        kind, prob = check_pins.classify_image("aquasec/trivy:0.69.4@sha256:" + "a" * 64)
        self.assertIsNotNone(prob)
        self.assertIn("침해", prob)

    def test_good_trivy_with_digest_passes(self):
        self.assertEqual(check_pins.classify_image("aquasec/trivy:0.77.0@sha256:" + "a" * 64), ("digest", None))

    def test_self_image_placeholder_passes_but_latest_fails(self):
        kind, prob = check_pins.classify_image("127.0.0.1:5000/shop-api@sha256:SET-IN-05-06")
        self.assertIsNone(prob)
        self.assertIsNotNone(check_pins.classify_image("127.0.0.1:5000/shop-api:latest")[1])
        self.assertIsNotNone(check_pins.classify_image("other.example.com/x@sha256:SET-IN-05-06")[1] or
                             check_pins.classify_image("other.example.com/x@sha256:TODO-P2")[1])

    def test_precommit_rev(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / ".pre-commit-config.yaml"
            p.write_text("repos:\n  - repo: https://github.com/gitleaks/gitleaks\n    rev: v8.30.1\n"
                         "  - repo: https://example.com/x\n    rev: " + "b" * 40 + "\n"
                         "  - repo: local\n    hooks: []\n", encoding="utf-8")
            found = check_pins.scan_precommit(p)
            self.assertEqual([f[3] is None for f in found], [False, True])


class RedactHtmlTest(unittest.TestCase):
    def test_zap_table_rows_and_urls(self):
        page = ("<html><head><style>td > b {x:1}</style></head><body><table>"
                "<tr><td>URL</td><td>http://127.0.0.1:8080/search?q=SECRET-INPUT</td></tr>"
                "<tr><td>Attack</td><td>SECRET-INPUT</td></tr>"
                "<tr><td>Evidence</td><td><b>SECRET</b>-INPUT</td></tr>"
                "<tr><td>Other Info</td><td>SECRET-INPUT</td></tr>"
                "<tr><td>Method</td><td>GET</td></tr>"
                "</table><pre>POST /x SECRET-INPUT</pre>"
                "<a href=\"http://127.0.0.1:8080/a?b=SECRET-INPUT\">링크</a></body></html>")
        out, n = redact.redact_html_text(page)
        self.assertNotIn("SECRET", out)
        self.assertIn("GET", out)
        self.assertIn("td > b {x:1}", out)
        self.assertIn("http://127.0.0.1:8080/search?", out)
        self.assertGreaterEqual(n, 6)

    def test_redact_file_writes_html(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "report.html"
            p.write_text("<table><tr><td>Attack</td><td>SECRET-INPUT</td></tr></table>", encoding="utf-8")
            o, n = redact.redact_file(p)
            self.assertEqual(o.name, "report.redacted.html")
            self.assertNotIn("SECRET", o.read_text(encoding="utf-8"))


class OpenapiExcludeTest(unittest.TestCase):
    SPEC = ("openapi: 3.0.3\npaths:\n  /health:\n    get:\n      summary: ok\n"
            "  /api/images/fetch:\n    post:\n      summary: x\n      responses:\n        \"200\":\n          description: y\n"
            "  /api/orders/{id}:\n    get:\n      summary: z\ncomponents: {}\n")

    def test_removes_only_target(self):
        out, found = openapi_exclude.exclude(self.SPEC, "/api/images/fetch")
        self.assertTrue(found)
        self.assertNotIn("/api/images/fetch", out)
        self.assertIn("/api/orders/{id}:", out)
        self.assertIn("/health:", out)
        self.assertIn("components: {}", out)

    def test_missing_path(self):
        self.assertFalse(openapi_exclude.exclude(self.SPEC, "/nope")[1])


if __name__ == "__main__":
    unittest.main()

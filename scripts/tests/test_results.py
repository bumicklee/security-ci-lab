# test_results.py: 결과 모으기 스크립트(sarif_merge, gate, pr_summary, matrix)의 단위 테스트입니다.
# 02-08, 08-02, 08-04, 09-04, 10-02에서 쓰는 스크립트를 검사합니다.
# 실행: python3 -m unittest discover -s scripts/tests (make test-scripts)
import datetime as dt
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent
DATA = SCRIPTS / "testdata"
sys.path.insert(0, str(SCRIPTS))

import gate  # noqa: E402
import matrix  # noqa: E402
import pr_summary  # noqa: E402
import sarif_merge  # noqa: E402


class SarifMergeTest(unittest.TestCase):
    def test_merge_keeps_runs_and_sets_category(self):
        merged = sarif_merge.merge([DATA / "semgrep.sarif", DATA / "gitleaks.sarif"])
        self.assertEqual(merged["version"], "2.1.0")
        self.assertEqual(len(merged["runs"]), 2)
        ids = [r["automationDetails"]["id"] for r in merged["runs"]]
        self.assertIn("gitleaks/", ids)

    def test_rows_and_table(self):
        merged = sarif_merge.merge([DATA / "semgrep.sarif"])
        self.assertEqual(len(sarif_merge.rows(merged)), 2)
        self.assertIn("|", sarif_merge.to_markdown(merged))

    def test_level_falls_back_to_rule_default(self):
        # 결과에 level이 없으면 규칙의 defaultConfiguration.level을 씁니다(SARIF 3.27.10).
        run = {
            "tool": {"driver": {"name": "Semgrep OSS", "rules": [
                {"id": "a", "defaultConfiguration": {"level": "error"}},
                {"id": "b"},
            ]}},
            "results": [{"ruleId": "a"}, {"ruleId": "b"}, {"ruleId": "a", "level": "note"},
                        {"ruleId": "zz", "ruleIndex": 0}],
        }
        levels = [r[2] for r in sarif_merge.rows({"runs": [run]})]
        self.assertEqual(levels, ["error", "warning", "note", "error"])

    def test_table_option_writes_file(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "merged.sarif"
            table = Path(d) / "sub" / "sarif-table.md"
            rc = sarif_merge.main(["-o", str(out), "--table", str(table), str(DATA / "semgrep.sarif")])
            self.assertEqual(rc, 0)
            self.assertIn("| 도구 | 규칙 ID | 수준 |", table.read_text(encoding="utf-8"))

    def test_rejects_other_version(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "old.sarif"
            p.write_text(json.dumps({"version": "2.0.0", "runs": []}))
            with self.assertRaises(ValueError):
                sarif_merge.load_sarif(p)


class GateTest(unittest.TestCase):
    def setUp(self):
        self.policy = gate.load_policy(DATA / "policy.json")
        self.merged = sarif_merge.merge(
            [DATA / "semgrep.sarif", DATA / "gitleaks.sarif", DATA / "osv.sarif"]
        )

    def test_expired_exception_is_ignored(self):
        live = gate.load_exceptions(DATA / "exceptions.json", dt.date(2026, 12, 15))
        self.assertEqual([e["id"] for e in live], ["EX-T1"])

    def test_evaluate_blocks_and_mutes(self):
        live = gate.load_exceptions(DATA / "exceptions.json", dt.date(2026, 12, 15))
        blocking, muted, errors = gate.evaluate(self.merged, self.policy, live)
        rules = {b[1] for b in blocking}
        # semgrep error 1건, gitleaks note 1건(config.js), osv security-severity 7.2 1건
        self.assertIn("rules.semgrep.jwt-verify-without-algorithms", rules)
        self.assertIn("aws-access-token", rules)
        self.assertIn("GHSA-35jh-r3h4-6jhm", rules)
        # semgrep warning은 기본 정책(error만)으로 막지 않습니다
        self.assertNotIn("rules.semgrep.order-route-without-owner-check", rules)
        self.assertEqual([m[1] for m in muted], ["daon-api-key"])
        self.assertEqual(errors, [])

    def test_rule_match_is_not_too_broad(self):
        # 이름 조각(.) 단위로만 앞을 생략할 수 있습니다.
        self.assertTrue(gate.rule_matches("rules.semgrep.sql-taint", "sql-taint"))
        self.assertTrue(gate.rule_matches("sql-taint", "rules.semgrep.sql-taint"))
        self.assertTrue(gate.rule_matches("sql-taint", "sql-taint"))
        # 예전 코드는 ex_rule.endswith(rule_id)라 아래 둘을 억제했습니다.
        self.assertFalse(gate.rule_matches("taint", "rules.semgrep.sql-taint"))
        self.assertFalse(gate.rule_matches("sql-taint", "rules.semgrep.nosql-taint"))
        self.assertFalse(gate.rule_matches("rules.semgrep.nosql-taint", "sql-taint"))
        self.assertFalse(gate.rule_matches("", "sql-taint"))

    def test_path_match_keeps_folder_boundary(self):
        self.assertTrue(gate.path_matches("shop-api/routes/auth.js", "routes/auth.js"))
        self.assertTrue(gate.path_matches("rules/gitleaks/testdata/x.txt", "rules/gitleaks/testdata/*"))
        self.assertFalse(gate.path_matches("shop-api/routes/oauth.js", "auth.js"))

    def test_short_rule_exception_does_not_mute_other_rule(self):
        ex = [{"id": "EX-X", "tool": "semgrep", "rule": "rules.semgrep.sql-string-concat"}]
        self.assertEqual(gate.suppressed("Semgrep OSS", "rules.semgrep.sql-string-concat", "a.js", ex), "EX-X")
        self.assertIsNone(gate.suppressed("Semgrep OSS", "concat", "a.js", ex))
        self.assertIsNone(gate.suppressed("Semgrep OSS", "string-concat", "a.js", ex))

    def test_exit_code_128_is_run_error(self):
        errs = gate.check_exit_codes(DATA / "results", self.policy)
        self.assertEqual(len(errs), 1)
        self.assertIn("128", errs[0])

    def test_main_returns_1_when_blocking(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "merged.sarif"
            p.write_text(json.dumps(self.merged))
            rc = gate.main(["--sarif", str(p), "--policy", str(DATA / "policy.json"),
                            "--exceptions", str(DATA / "exceptions.json"),
                            "--out-dir", d, "--today", "2026-12-15"])
            self.assertEqual(rc, 1)

    def test_main_returns_2_when_input_missing(self):
        rc = gate.main(["--sarif", "/nonexistent.sarif", "--policy", str(DATA / "policy.json")])
        self.assertEqual(rc, 2)


class PrSummaryTest(unittest.TestCase):
    def test_summary_counts_and_links(self):
        merged = sarif_merge.merge([DATA / "semgrep.sarif", DATA / "gitleaks.sarif"])
        links = [{"key": "jwt", "title": "JWT 고치기", "url": "https://example.com/jwt"}]
        md = pr_summary.summarize(merged, links)
        self.assertIn("전체 4건", md)
        self.assertIn("차단 대상(error) 1건", md)
        self.assertIn("[JWT 고치기](https://example.com/jwt)", md)

    def test_empty(self):
        md = pr_summary.summarize({"runs": []}, [])
        self.assertIn("없습니다", md)

    def test_baseline_keeps_only_new(self):
        head = sarif_merge.merge([DATA / "semgrep.sarif", DATA / "gitleaks.sarif"])
        base = sarif_merge.merge([DATA / "semgrep.sarif"])
        md = pr_summary.summarize(head, [], base)
        self.assertIn("기준선에 이미 있던 결과 2건", md)
        self.assertIn("전체 2건", md)
        self.assertNotIn("jwt-verify-without-algorithms", md)
        same = pr_summary.summarize(base, [], base)
        self.assertIn("새로 찾은 문제가 없습니다", same)

    def test_baseline_ignores_line_moves(self):
        def run(line):
            return {"runs": [{"tool": {"driver": {"name": "Semgrep OSS"}}, "results": [
                {"ruleId": "r", "level": "error", "message": {"text": "m"},
                 "locations": [{"physicalLocation": {"artifactLocation": {"uri": "a.js"}, "region": {"startLine": line}}}]}
            ]}]}
        self.assertIn("새로 찾은 문제가 없습니다", pr_summary.summarize(run(20), [], run(10)))

    def test_groups_same_rule_and_file(self):
        res = [{"ruleId": "r", "level": "error", "message": {"text": "m"},
                "locations": [{"physicalLocation": {"artifactLocation": {"uri": "a.js"}, "region": {"startLine": n}}}]}
               for n in (3, 9, 12)]
        md = pr_summary.summarize({"runs": [{"tool": {"driver": {"name": "Semgrep OSS"}}, "results": res}]}, [])
        self.assertIn("전체 3건", md)
        self.assertIn("| error | Semgrep OSS | `r` | `a.js:3` | 3 | - |", md)

    def test_link_keys_match_whole_words_in_rule_id(self):
        links = json.loads((SCRIPTS.parent / "policy" / "fix-links.json").read_text(encoding="utf-8"))["links"]

        def link(rule, tool="Semgrep OSS", msg=""):
            return pr_summary.link_for({"rule": rule, "tool": tool, "msg": msg}, links)

        self.assertIn("V01", link("rules.semgrep.sql-taint"))
        self.assertIn("V03", link("js/path-injection", tool="CodeQL"))
        self.assertIn("V05", link("rules.semgrep.exec-string-concat"))
        self.assertIn("시크릿", link("aws-access-token", tool="gitleaks"))
        # 메시지에 path라는 낱말만 있는 결과에는 V03 링크가 붙지 않습니다.
        self.assertEqual(link("rules.semgrep.debug-route-in-production", msg="debug path"), "-")
        # 낱말 경계를 지킵니다. nosql-x에는 sql 링크가 붙지 않습니다.
        self.assertEqual(link("rules.nosql-x"), "-")


class MatrixTest(unittest.TestCase):
    def test_fill(self):
        vmap = json.loads((SCRIPTS / "vmap.json").read_text(encoding="utf-8"))["vulns"]
        text, n = matrix.fill((DATA / "matrix.md").read_text(encoding="utf-8"), DATA / "results", vmap)
        rows = {l.split("|")[1].strip(): [c.strip() for c in l.strip().strip("|").split("|")]
                for l in text.splitlines() if l.startswith("| V")}
        # 칸 순서: V, Semgrep CE, OSV-Scanner, 보안 단위 테스트, Trivy
        self.assertEqual(rows["V11"][1], "○")
        self.assertEqual(rows["V12"][1], "○")  # 수준과 관계없이 경로와 낱말(owner)이 함께 있으면 ○
        self.assertEqual(rows["V09"][1], "×")
        self.assertEqual(rows["V09"][2], "○")
        self.assertEqual(rows["V11"][2], "×")
        self.assertEqual(rows["V12"][3], "○")
        self.assertEqual(rows["V11"][3], "×")
        self.assertEqual(rows["V09"][4], "")  # trivy 결과 폴더가 없으면 비워 둡니다
        self.assertEqual(n, 9)

    def test_active_zap_column_reads_only_active_reports(self):
        vmap = json.loads((SCRIPTS / "vmap.json").read_text(encoding="utf-8"))["vulns"]
        md = "## 실측\n\n| V | ZAP 기본 | ZAP 능동 |\n|---|---|---|\n| V01 |  |  |\n| V13 |  |  |\n| V12 |  |  |\n"
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            (out / "zap" / "af").mkdir(parents=True)
            (out / "zap" / "api").mkdir(parents=True)
            (out / "zap" / "baseline").mkdir(parents=True)
            # 수동 계획(baseline.yaml)과 API 안전 모드 결과에는 V13 헤더 경고(10038)만 있습니다.
            (out / "zap" / "af" / "baseline-report.json").write_text('{"pluginid": "10038"}')
            (out / "zap" / "api" / "report-safe.json").write_text('{"pluginid": "10038"}')
            (out / "zap" / "baseline" / "report.json").write_text('{"pluginid": "10038"}')
            # 능동 계획(full-staging.yaml) 결과에는 V01(40018)이 있습니다.
            (out / "zap" / "af" / "full-report.json").write_text('{"pluginid": "40018"}')
            text, _ = matrix.fill(md, out, vmap)
        rows = {l.split("|")[1].strip(): [c.strip() for c in l.strip().strip("|").split("|")]
                for l in text.splitlines() if l.startswith("| V")}
        self.assertEqual(rows["V13"][1], "○")  # 기본 칸
        self.assertEqual(rows["V13"][2], "×")  # 능동 칸은 수동 결과를 읽지 않습니다
        self.assertEqual(rows["V01"][2], "○")
        self.assertEqual(rows["V12"][1], "-")  # ZAP 규칙 ID가 없으면 -
        self.assertEqual(rows["V12"][2], "-")


if __name__ == "__main__":
    unittest.main()

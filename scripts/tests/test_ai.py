# test_ai.py: 11부 AI 스크립트(ai_triage.py, ai_review.py, ai_eval.py, ai_strip.py)의 단위 테스트입니다.
# 네트워크와 모델 없이 돕니다. 모델 답은 scripts/testdata/ai/의 시험 자료와 가짜 함수로 대신합니다.
# 실행: python3 -m unittest discover -s scripts/tests (make test-scripts)
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent
LAB = SCRIPTS.parent
DATA = SCRIPTS / "testdata"
AI = DATA / "ai"
sys.path.insert(0, str(SCRIPTS))

import ai_eval  # noqa: E402
import ai_review  # noqa: E402
import ai_strip  # noqa: E402
import ai_triage  # noqa: E402

PROMPT = (LAB / "ai" / "prompts" / "triage.md").read_text(encoding="utf-8")
# mk/ai.mk의 AI_REVIEW_FILES 기본 12개 파일과 같아야 합니다(11-06).
DEFAULT_REVIEW_FILES = [
    "shop-api/routes/products.js", "shop-api/routes/receipts.js", "shop-api/routes/images.js",
    "shop-api/lib/fetch-image.js", "shop-api/lib/thumb.js", "shop-api/lib/auth.js", "shop-api/routes/orders.js",
    "shop-api/routes/auth.js", "shop-api/routes/debug.js", "shop-api/app.js", "shop-api/config.js",
    "shop-api/views/search.ejs",
]


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


class TriageTest(unittest.TestCase):
    def setUp(self):
        self.sarif = load(DATA / "semgrep.sarif")
        self.ask = ai_triage.fixture_asker(load(AI / "triage-fixture.json"))

    def test_labels_added_and_results_kept(self):
        out = ai_triage.triage_sarif(self.sarif, self.ask, system_prompt=PROMPT, src_root=LAB)
        before = self.sarif["runs"][0]["results"]
        after = out["runs"][0]["results"]
        self.assertEqual(len(before), len(after))
        for b, a in zip(before, after):
            self.assertEqual(b.get("level"), a.get("level"))  # level은 바꾸지 않는다
        labels = [r["properties"]["aiTriage"]["label"] for r in after]
        self.assertEqual(labels[0], "진짜")
        self.assertEqual(labels[1], ai_triage.FAIL_LABEL)  # 형식이 틀린 답
        self.assertTrue(out["runs"][0]["properties"]["aiTriage"]["advisory"])
        self.assertNotIn("properties", self.sarif["runs"][0]["results"][0])  # 원본은 그대로

    def test_runs_majority_and_agreement(self):
        answers = iter(['{"label":"진짜","reason":"a","evidence_lines":[1]}',
                        '{"label":"오탐","reason":"b","evidence_lines":[]}',
                        '{"label":"진짜","reason":"c","evidence_lines":[2]}'] * 2)
        out = ai_triage.triage_sarif(self.sarif, lambda m: {"content": next(answers)},
                                     system_prompt=PROMPT, src_root=LAB, runs=3, max_results=1)
        prop = out["runs"][0]["results"][0]["properties"]["aiTriage"]
        self.assertEqual(prop["label"], "진짜")
        self.assertEqual(prop["labels"], ["진짜", "오탐", "진짜"])
        self.assertAlmostEqual(prop["agreement"], 0.667)
        self.assertNotIn("properties", out["runs"][0]["results"][1])  # max_results=1

    def test_majority_tie_is_suspect(self):
        self.assertEqual(ai_triage.majority(["진짜", "오탐"])[0], "의심")

    def test_call_failure_becomes_fail_label(self):
        def boom(_):
            raise OSError("connection refused")
        out = ai_triage.triage_sarif(self.sarif, boom, system_prompt=PROMPT, src_root=LAB, max_results=1)
        self.assertEqual(out["runs"][0]["results"][0]["properties"]["aiTriage"]["label"], ai_triage.FAIL_LABEL)

    def test_endpoint_must_be_local(self):
        self.assertEqual(ai_triage.check_endpoint("http://127.0.0.1:11434/v1/"), "http://127.0.0.1:11434/v1")
        self.assertTrue(ai_triage.check_endpoint("http://ollama:11434/v1"))
        with self.assertRaises(ValueError):
            ai_triage.check_endpoint("https://api.example.com/v1")
        self.assertTrue(ai_triage.check_endpoint("https://api.example.com/v1", allow_remote=True))

    def test_redact_masks_key_like_values(self):
        # 키 모양 값은 조각을 이어 만듭니다. 그대로 적으면 Gitleaks 게이트가 이 테스트 파일을 막습니다.
        fake = "AKIA" + "FAKE2LAB3KEY4567"
        text = "accessKeyId: '" + fake + "',\njwtSecret: 'FAKE-shop-api-jwt-signing-key'\nconst x = 1"
        out = ai_triage.redact(text)
        self.assertNotIn(fake, out)
        self.assertNotIn("FAKE-shop-api", out)
        self.assertIn("const x = 1", out)

    def test_snippet_has_line_numbers_and_stays_inside_root(self):
        snip = ai_triage.read_snippet(LAB, "shop-api/lib/auth.js", 39, context=2)
        self.assertIn("  39|", snip)
        self.assertEqual(ai_triage.read_snippet(LAB, "../../etc/hosts", 1), "")

    def test_extract_json_from_code_fence(self):
        self.assertEqual(ai_triage.extract_json('설명\n```json\n{"a": 1}\n```')["a"], 1)
        self.assertIsNone(ai_triage.extract_json("JSON 없음"))

    def test_verify_lock(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "p.md").write_text("프롬프트", encoding="utf-8")
            good = ai_triage.sha256_file(root / "p.md")
            lock = root / "ai.lock"
            lock.write_text(f"# 주석\nprompt-x | prompt | p.md | - | {good}\n"
                            "ollama | image | ollama/ollama | 0.40.22 | sha256:TODO-P2\n", encoding="utf-8")
            problems = ai_triage.verify_lock(lock, root)
            self.assertEqual(len(problems), 1)
            self.assertIn("TODO", problems[0])
            (root / "p.md").write_text("바뀐 프롬프트", encoding="utf-8")
            self.assertEqual(len(ai_triage.verify_lock(lock, root)), 2)

    def test_verify_lock_compares_ml_bom(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "p.md").write_text("프롬프트", encoding="utf-8")
            good = ai_triage.sha256_file(root / "p.md")
            lock = root / "ai.lock"
            lock.write_text(f"prompt-x | prompt | p.md | - | {good}\n"
                            f"m-7b | model | m | 7b | sha256:{'a' * 64}\n", encoding="utf-8")
            bom = {"components": [{"bom-ref": "model-m-7b", "hashes": [{"alg": "SHA-256", "content": "b" * 64}]}]}
            (root / "ml-bom.cdx.json").write_text(json.dumps(bom), encoding="utf-8")
            problems = ai_triage.verify_lock(lock, root)
            self.assertTrue(any("m-7b" in p and "ML-BOM" in p for p in problems))  # 해시가 다름
            self.assertTrue(any("prompt-x" in p and "없습니다" in p for p in problems))  # 프롬프트 항목 없음
            bom["components"][0]["hashes"][0]["content"] = "a" * 64
            bom["components"].append({"bom-ref": "prompt-x", "hashes": [{"alg": "SHA-256", "content": good[7:]}]})
            (root / "ml-bom.cdx.json").write_text(json.dumps(bom), encoding="utf-8")
            self.assertEqual(ai_triage.verify_lock(lock, root), [])

    def test_repo_ai_lock_and_ml_bom_agree(self):
        # 저장소의 ai.lock·프롬프트·ML-BOM이 서로 맞아야 합니다(11-10). 다이제스트 TODO 줄은 여기서 따지지 않습니다.
        problems = ai_triage.verify_lock(LAB / "ai" / "ai.lock", LAB)
        self.assertEqual([p for p in problems if "TODO" not in p], [])

    def test_main_dry_run_writes_sarif(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "x.sarif"
            argv = ["--sarif", str(DATA / "semgrep.sarif"), "--out", str(out), "--dry-run",
                    "--fixture", str(AI / "triage-fixture.json"), "--src-root", str(LAB),
                    "--prompt", str(LAB / "ai" / "prompts" / "triage.md")]
            stdout = sys.stdout
            sys.stdout = io.StringIO()
            try:
                rc = ai_triage.main(argv)
            finally:
                sys.stdout = stdout
            self.assertEqual(rc, 0)
            self.assertEqual(load(out)["runs"][0]["properties"]["aiTriage"]["model"], "fixture")

    def test_main_refuses_remote_without_flag(self):
        stderr = sys.stderr
        sys.stderr = io.StringIO()
        try:
            rc = ai_triage.main(["--sarif", str(DATA / "semgrep.sarif"), "--out", "/dev/null",
                                 "--endpoint", "https://api.example.com/v1",
                                 "--prompt", str(LAB / "ai" / "prompts" / "triage.md")])
        finally:
            sys.stderr = stderr
        self.assertEqual(rc, 2)


class ReviewTest(unittest.TestCase):
    def test_parse_findings(self):
        got, ok = ai_review.parse_findings('{"findings":[{"line":17,"cwe":"CWE-89","title":"t"},"x"]}', "a.js")
        self.assertTrue(ok)
        self.assertEqual(got[0]["line"], 17)
        self.assertEqual(len(got), 1)
        self.assertEqual(ai_review.parse_findings("형식 아님", "a.js"), ([], False))

    def test_context_warning(self):
        self.assertTrue(ai_review.context_warning({"prompt_tokens": 4096}, 4096))
        self.assertEqual(ai_review.context_warning({"prompt_tokens": 100}, 4096), "")

    def test_dry_run_review_writes_runs(self):
        with tempfile.TemporaryDirectory() as d:
            argv = ["--files", str(LAB / "shop-api" / "routes" / "products.js"), "--runs", "2",
                    "--out-dir", d, "--dry-run", "--fixture", str(AI / "review-fixture.json"),
                    "--prompt", str(LAB / "ai" / "prompts" / "review.md")]
            stdout = sys.stdout
            sys.stdout = io.StringIO()
            try:
                rc = ai_review.main(argv)
            finally:
                sys.stdout = stdout
            self.assertEqual(rc, 0)
            self.assertTrue((Path(d) / "run-2.json").is_file())
            run1 = load(Path(d) / "run-1.json")
            self.assertTrue(run1["advisory"])
            self.assertTrue(run1["hintsStripped"])
            self.assertEqual(len(run1["files"]), 1)
            self.assertIn("prompt_tokens", run1["usage"][0])  # 파일마다 입력 토큰 칸(11-01)

    def run_capture(self, extra):
        """가짜 모델에 보낸 user 메시지를 모아 돌려줍니다."""
        sent = []

        def fake(args):
            def ask(messages):
                sent.append(messages[-1]["content"])
                return {"content": '{"findings": []}', "usage": {"prompt_tokens": 10}}
            return ask, "fake"
        old = ai_review.make_asker
        ai_review.make_asker = fake
        stdout = sys.stdout
        sys.stdout = io.StringIO()
        try:
            with tempfile.TemporaryDirectory() as d:
                rc = ai_review.main(["--files", str(LAB / "shop-api" / "routes" / "orders.js"), "--out-dir", d,
                                     "--prompt", str(LAB / "ai" / "prompts" / "review.md")] + extra)
        finally:
            ai_review.make_asker = old
            sys.stdout = stdout
        return rc, sent

    def test_review_strips_answer_hints_by_default(self):
        rc, sent = self.run_capture([])
        self.assertEqual(rc, 0)
        self.assertNotIn("V12", sent[0])
        self.assertNotIn("fixes/", sent[0])
        self.assertIn("router.get('/:id'", sent[0])
        rc, sent = self.run_capture(["--keep-hints"])
        self.assertIn("V12", sent[0])

    def test_fix_mode_call_failure_is_reported(self):
        def fake(args):
            def ask(messages):
                raise OSError("connection refused")
            return ask, "fake"
        old = ai_review.make_asker
        ai_review.make_asker = fake
        stderr, stdout = sys.stderr, sys.stdout
        sys.stderr, sys.stdout = io.StringIO(), io.StringIO()
        try:
            with tempfile.TemporaryDirectory() as d:
                rc = ai_review.main(["--mode", "fix", "--files", str(LAB / "shop-api" / "routes" / "products.js"),
                                     "--out-dir", d, "--prompt", str(LAB / "ai" / "prompts" / "fix.md")])
                self.assertEqual(list(Path(d).iterdir()), [])
            msg = sys.stderr.getvalue()
        finally:
            ai_review.make_asker = old
            sys.stderr, sys.stdout = stderr, stdout
        self.assertEqual(rc, 1)
        self.assertIn("[실패]", msg)


class StripTest(unittest.TestCase):
    def test_strip_keeps_line_count_and_code(self):
        src = (LAB / "shop-api" / "routes" / "orders.js").read_text(encoding="utf-8")
        out = ai_strip.strip_hints(src, "shop-api/routes/orders.js")
        self.assertEqual(src.count("\n"), out.count("\n"))
        self.assertNotIn("V12", out)
        self.assertNotIn("V24", out)
        self.assertIn("SELECT * FROM orders WHERE id = ?", out)
        self.assertEqual(src.splitlines()[20], out.splitlines()[20])  # 21째 줄(조회)은 그대로

    def test_all_default_review_files_lose_hints(self):
        for rel in DEFAULT_REVIEW_FILES:
            src = (LAB / rel).read_text(encoding="utf-8")
            out = ai_strip.strip_hints(src, rel)
            self.assertEqual(len(src.splitlines()), len(out.splitlines()), rel)
            self.assertFalse(ai_strip.HINT.search(out), rel)

    def test_trailing_comment_and_strings(self):
        js = "const u = 'http://127.0.0.1'; // V01 단서\nconst k = 1; // 보통 주석\n// 머리 주석\n// V02: 단서\nx();\n"
        out = ai_strip.strip_hints(js, "a.js").splitlines()
        self.assertEqual(out[0], "const u = 'http://127.0.0.1';")
        self.assertEqual(out[1], "const k = 1; // 보통 주석")
        self.assertEqual(out[2:4], ["", ""])  # 단서가 든 주석 묶음은 통째로 비움
        self.assertEqual(out[4], "x();")

    def test_ejs_and_hash_comments(self):
        ejs = "<%# V02: 단서 %>\n<p><%- q %></p>\n"
        self.assertEqual(ai_strip.strip_hints(ejs, "v.ejs"), "\n<p><%- q %></p>\n")
        df = "# V19: root(fixes/V19.patch)\nFROM node:latest\n"
        self.assertEqual(ai_strip.strip_hints(df, "shop-api/Dockerfile"), "\nFROM node:latest\n")

    def test_rename_map_keeps_lines(self):
        mapping = load(LAB / "ai" / "variant" / "rename-map.json")
        mapping = {k: v for k, v in mapping.items() if not k.startswith("_")}
        src = (LAB / "shop-api" / "routes" / "products.js").read_text(encoding="utf-8")
        out = ai_strip.rename(src, mapping)
        self.assertEqual(src.count("\n"), out.count("\n"))
        self.assertNotIn("searchProducts", out)
        self.assertIn("listItems", out)
        self.assertIn("FROM products WHERE name LIKE", out)  # SQL은 그대로

    def test_main_writes_copy_under_out_dir(self):
        stdout = sys.stdout
        sys.stdout = io.StringIO()
        try:
            with tempfile.TemporaryDirectory() as d:
                rc = ai_strip.main(["--out-dir", d, str(LAB / "shop-api" / "routes" / "orders.js")])
                copies = list(Path(d).rglob("orders.js"))
        finally:
            sys.stdout = stdout
        self.assertEqual(rc, 0)
        self.assertEqual(len(copies), 1)
        self.assertTrue(str(copies[0]).endswith("shop-api/routes/orders.js"))


class EvalTest(unittest.TestCase):
    def setUp(self):
        self.key = load(LAB / "docs" / "answer-key.json")
        self.runs = [AI / f"review-run-{n}.json" for n in (1, 2, 3)]

    def test_answer_key_covers_v01_to_v24(self):
        ids = [v["id"] for v in self.key["vulns"]]
        self.assertEqual(ids, [f"V{n:02d}" for n in range(1, 25)])
        hidden = sorted(v["id"] for v in self.key["vulns"] if not v["code_visible"])
        self.assertEqual(hidden, ["V07", "V20"])

    def test_precision_recall_stability(self):
        res = ai_eval.evaluate(self.runs, self.key)
        self.assertEqual(res["runs"], 3)
        self.assertEqual(res["per_v"]["V01"]["mark"], "○")
        self.assertEqual(res["per_v"]["V05"]["mark"], "△")
        self.assertEqual(res["per_v"]["V02"]["mark"], "×")
        self.assertEqual(res["per_v"]["V07"]["mark"], "-")
        self.assertEqual(res["per_run"][2]["fp_candidates"], 1)
        self.assertAlmostEqual(res["mean_precision"], round((1 + 1 + 0.75) / 3, 3), places=3)
        self.assertAlmostEqual(res["per_run"][0]["recall"], round(3 / 22, 3))
        self.assertAlmostEqual(res["stability"], round((1 + 1 + 2 / 3) / 3, 3), places=3)

    def test_clean_control_counts_all_as_fp(self):
        res = ai_eval.evaluate(self.runs[:1], self.key, clean=True)
        self.assertEqual(res["per_run"][0]["tp_findings"], 0)
        self.assertIsNone(res["mean_recall"])

    def test_require_cwe(self):
        f = {"file": "shop-api/routes/products.js", "line": 17, "cwe": "CWE-79"}
        self.assertEqual(ai_eval.match(f, self.key), "V01")
        self.assertIsNone(ai_eval.match(f, self.key, require_cwe=True))

    def test_sarif_input_and_drop_label(self):
        sarif = ai_triage.triage_sarif(load(DATA / "semgrep.sarif"),
                                       lambda m: {"content": '{"label":"오탐","reason":"","evidence_lines":[]}'},
                                       system_prompt=PROMPT, src_root=LAB)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "t.sarif"
            p.write_text(json.dumps(sarif, ensure_ascii=False), encoding="utf-8")
            self.assertEqual(len(ai_eval.load_findings(p)), 2)
            self.assertEqual(len(ai_eval.load_findings(p, drop_label="오탐")), 0)

    def test_tie_rule_for_overlapping_ranges(self):
        # orders.js: V12(20~27)과 V24(24~26)가 겹칩니다. 허용 오차 3줄이면 app.js V18·V15도 겹칩니다.
        f = {"file": "shop-api/routes/orders.js", "line": 25, "cwe": ""}
        self.assertEqual(ai_eval.match(f, self.key), "V24")  # 둘 다 범위 안이면 좁은 범위
        self.assertEqual(ai_eval.match(dict(f, cwe="CWE-639"), self.key), "V12")  # CWE가 맞으면 그쪽
        self.assertEqual(ai_eval.match(dict(f, line=21), self.key), "V12")  # 원래 범위 안은 V12뿐
        self.assertEqual(ai_eval.match({"file": "shop-api/app.js", "line": 72, "cwe": ""}, self.key), "V15")
        self.assertEqual(ai_eval.match({"file": "shop-api/app.js", "line": 66, "cwe": ""}, self.key), "V18")
        self.assertEqual(ai_eval.match({"file": "shop-api/app.js", "line": 67, "cwe": "CWE-209"}, self.key), "V15")

    def test_in_scope_recall_and_out_of_scope_mark(self):
        with tempfile.TemporaryDirectory() as d:
            paths = []
            for n, src in enumerate(self.runs, start=1):
                data = load(src)
                data["files"] = DEFAULT_REVIEW_FILES
                p = Path(d) / f"run-{n}.json"
                p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
                paths.append(p)
            res = ai_eval.evaluate(paths, self.key)
        self.assertEqual(len(res["per_run"][0]["in_scope"]), 18)  # 22개 가운데 V19·V21·V22·V23은 대상 밖
        self.assertAlmostEqual(res["per_run"][0]["recall_in_scope"], round(3 / 18, 3))
        self.assertEqual(res["per_v"]["V19"]["mark"], "× 대상 밖")
        self.assertEqual(res["per_v"]["V02"]["mark"], "×")

    def test_agreement_all_counts_steady_misses(self):
        res = ai_eval.evaluate(self.runs, self.key)
        marks = [x for x in res["per_v"].values() if x["mark"] != "-"]
        expected = round(sum(max(x["hits"], 3 - x["hits"]) / 3 for x in marks) / len(marks), 3)
        self.assertAlmostEqual(res["agreement_all"], expected)
        self.assertGreater(res["agreement_all"], 0.9)  # 대부분의 V를 꾸준히 못 찾으므로 높게 나옴
        self.assertIsNone(ai_eval.evaluate(self.runs[:1], self.key, clean=True)["agreement_all"])

    def test_markdown_has_matrix_column(self):
        md = ai_eval.to_markdown(ai_eval.evaluate(self.runs, self.key))
        self.assertIn("| V01 | 3/3 | ○ |", md)


if __name__ == "__main__":
    unittest.main()

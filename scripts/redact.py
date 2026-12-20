#!/usr/bin/env python3
"""redact.py: DAST 출력에서 요청 재현에 쓰일 값을 가립니다(06-04, 06-09, 07-08).

ZAP·Schemathesis 보고서에는 보낸 요청과 응답 조각이 들어 있습니다.
글과 PR 댓글에는 경보 이름·위치·위험도만 남기고, 아래 값은 (가림)으로 바꿉니다(기획안 7절 2항 표기).
- JSON·ndjson: 키 이름이 attack, evidence, curl, body, payload, request,
  requestHeader, requestBody, otherinfo인 값
- Nuclei 결과(4-10): extracted-results, meta(템플릿이 만든 시험 값) 값. curl-command는 "curl "을 담아 통째로 가립니다
- 키 이름이 uri, url, nodeName, matched-at인 값의 질의 문자열(? 뒤), 조각(# 뒤), 빈칸 뒤 매개변수 묶음. 능동 스캔은 시험 입력을 주소에 싣기 때문입니다(P3 실측)
- XML: <attack>, <evidence>, <requestheader>, <requestbody>, <otherinfo> 요소의 글,
  그리고 "curl "을 담은 모든 글
- HTML: 표에서 왼쪽 칸 이름이 Attack, Evidence, Other Info, Request, Response 같은 줄의 오른쪽 칸 글,
  <pre>·<code>·<textarea> 안의 글(요청·응답 덤프), 글과 href·src 속성 안 주소의 ? 뒤·# 뒤, "curl "을 담은 글.
  ZAP traditional-html과 Schemathesis HTML 보고서를 이 규칙으로 가립니다(07-02, 08-03).
  HTML은 구조가 도구마다 달라 가린 뒤에도 눈으로 한 번 더 봅니다.
결과는 원본 옆에 *.redacted.* 이름으로 씁니다. 원본은 바꾸지 않습니다.
표준 라이브러리만 씁니다.
"""
import html
import json
import re
import sys
from html.parser import HTMLParser
import xml.etree.ElementTree as ET
from pathlib import Path

MASK = "(가림)"
KEYS = {
    "attack", "evidence", "curl", "body", "payload", "request",
    "requestheader", "requestbody", "otherinfo",
    "extractedresults", "meta",  # Nuclei 결과 JSONL: 응답에서 뽑은 값, 템플릿이 만든 시험 값(4-10)
}


URL_KEYS = {"uri", "url", "nodename", "matchedat"}  # matched-at은 Nuclei가 결과를 찾은 주소(4-10)


def mask_url(v):
    """주소의 경로까지만 남기고 ? 뒤, # 뒤, 빈칸 뒤(ZAP nodeName의 매개변수·본문)를 가립니다."""
    if not isinstance(v, str):
        return v, 0
    cut = min([i for i in (v.find("?"), v.find("#"), v.find(" ")) if i >= 0], default=-1)
    if cut < 0:
        return v, 0
    return v[:cut] + (v[cut] if v[cut] != " " else " ") + MASK, 1


def norm(k):
    return str(k).lower().replace("_", "").replace("-", "")


def redact_obj(obj):
    """사전·목록을 돌며 KEYS에 해당하는 값을 가립니다. 가린 수를 함께 돌려줍니다."""
    n = 0
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if norm(k) in KEYS and v not in (None, "", [], {}):
                out[k] = MASK
                n += 1
            elif norm(k) in URL_KEYS and isinstance(v, str):
                out[k], c = mask_url(v)
                n += c
            else:
                out[k], c = redact_obj(v)
                n += c
        return out, n
    if isinstance(obj, list):
        out = []
        for v in obj:
            r, c = redact_obj(v)
            out.append(r)
            n += c
        return out, n
    if isinstance(obj, str) and "curl " in obj:
        return MASK, 1
    return obj, 0


def redact_xml_text(text):
    root = ET.fromstring(text)
    n = 0
    for el in root.iter():
        tag = norm(el.tag)
        if tag in KEYS and (el.text or "").strip():
            el.text = MASK
            n += 1
        elif tag in URL_KEYS and el.text:
            el.text, c = mask_url(el.text)
            n += c
        elif el.text and "curl " in el.text:
            el.text = MASK
            n += 1
    return ET.tostring(root, encoding="unicode"), n


HTML_LABELS = {
    "attack", "evidence", "otherinfo", "request", "response", "requestheader", "requestbody",
    "responseheader", "responsebody", "payload", "body", "curl",
}
URL_IN_TEXT = re.compile(r"(https?://[^\s\"'<>?#]*)([?#][^\s\"'<>]*)")
RAW_TAGS = ("script", "style")


def mask_urls_in_text(text):
    """글 속 주소의 ? 뒤와 # 뒤를 가립니다. (바꾼 글, 가린 수)"""
    n = len(URL_IN_TEXT.findall(text))
    return URL_IN_TEXT.sub(lambda m: m.group(1) + m.group(2)[0] + MASK, text), n


class _HtmlRedactor(HTMLParser):
    """HTML을 다시 쓰면서 시험 입력이 들어 있을 만한 곳을 가립니다."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out = []
        self.n = 0
        self.raw_depth = 0  # pre, code, textarea 안
        self.script_depth = 0  # script, style 안(그대로 둠)
        self.cell_index = -1
        self.row_label = None
        self.in_cell = False
        self.cell_masked = False
        self.cell_text = []

    def _attrs(self, attrs):
        parts = []
        for k, v in attrs:
            if v is None:
                parts.append(f" {k}")
                continue
            if k.lower() in ("href", "src", "action"):
                v, c = mask_url(v) if "://" not in v else mask_urls_in_text(v)
                self.n += c
            parts.append(f' {k}="{html.escape(v, quote=True)}"')
        return "".join(parts)

    def handle_starttag(self, tag, attrs):
        t = tag.lower()
        if t == "tr":
            self.cell_index = -1
            self.row_label = None
        elif t in ("td", "th"):
            self.cell_index += 1
            self.in_cell = True
            self.cell_masked = False
            self.cell_text = []
        if t in ("pre", "code", "textarea"):
            self.raw_depth += 1
        if t in RAW_TAGS:
            self.script_depth += 1
        self.out.append(f"<{tag}{self._attrs(attrs)}>")

    def handle_startendtag(self, tag, attrs):
        self.out.append(f"<{tag}{self._attrs(attrs)} />")

    def handle_endtag(self, tag):
        t = tag.lower()
        if t in ("pre", "code", "textarea") and self.raw_depth:
            self.raw_depth -= 1
        if t in RAW_TAGS and self.script_depth:
            self.script_depth -= 1
        if t in ("td", "th") and self.in_cell:
            if self.cell_index == 0:
                self.row_label = norm("".join(self.cell_text).strip()).replace(" ", "")
            self.in_cell = False
        self.out.append(f"</{tag}>")

    def handle_data(self, data):
        if self.script_depth:
            self.out.append(data)
            return
        if self.in_cell and self.cell_index == 0:
            self.cell_text.append(data)
        masking_cell = self.in_cell and self.cell_index > 0 and self.row_label in HTML_LABELS
        if (masking_cell or self.raw_depth) and data.strip():
            if not (masking_cell and self.cell_masked):
                self.out.append(MASK)
                self.n += 1
            self.cell_masked = self.cell_masked or masking_cell
            return
        if "curl " in data:
            self.out.append(MASK)
            self.n += 1
            return
        data, c = mask_urls_in_text(data)
        self.n += c
        self.out.append(html.escape(data, quote=False))

    def handle_comment(self, data):
        self.out.append("<!-- (가림) -->" if data.strip() else "<!---->")

    def handle_decl(self, decl):
        self.out.append(f"<!{decl}>")


def redact_html_text(text):
    """HTML 글 전체를 가립니다. (가린 글, 가린 수)"""
    r = _HtmlRedactor()
    r.feed(text)
    r.close()
    return "".join(r.out), r.n


def out_path(p):
    p = Path(p)
    return p.with_name(f"{p.stem}.redacted{p.suffix}")


def redact_file(path):
    """파일 하나를 처리합니다. (출력 경로, 가린 수)를 돌려줍니다. 모르는 형식은 (None, 0)."""
    p = Path(path)
    suf = p.suffix.lower()
    text = p.read_text(encoding="utf-8")
    if suf in (".html", ".htm"):
        result, n = redact_html_text(text)
    elif suf == ".ndjson":
        lines, n = [], 0
        for line in text.splitlines():
            if not line.strip():
                continue
            r, c = redact_obj(json.loads(line))
            lines.append(json.dumps(r, ensure_ascii=False))
            n += c
        result = "\n".join(lines) + "\n"
    elif suf in (".json", ".sarif"):
        r, n = redact_obj(json.loads(text))
        result = json.dumps(r, ensure_ascii=False, indent=2) + "\n"
    elif suf == ".xml":
        result, n = redact_xml_text(text)
    else:
        print(f"[건너뜀] {p}: 모르는 형식입니다.", file=sys.stderr)
        return None, 0
    o = out_path(p)
    o.write_text(result, encoding="utf-8")
    return o, n


def main(argv=None):
    paths = sys.argv[1:] if argv is None else argv
    if not paths:
        print("[안내] 가릴 파일이 없습니다.")
        return 0
    for p in paths:
        o, n = redact_file(p)
        if o:
            print(f"[가림] {p} → {o} ({n}곳)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

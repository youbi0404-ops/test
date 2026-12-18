#!/usr/bin/env python3
"""js-check.html 을 만듭니다 (표준 라이브러리만 사용).

  cd js-check && npm install      # 문법 분석기 acorn 받기 (처음 한 번)
  python3 build.py                 # → ../js-check.html

자바스크립트 문법 분석기(acorn, MIT)를 HTML 한 파일 안에 넣어,
실행할 때 네트워크를 전혀 쓰지 않습니다.
"""
import json, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
NM = HERE / "node_modules" / "acorn"
OUT = HERE.parent / "js-check.html"

def need(p):
    if not p.exists():
        sys.exit(f"없음: {p}\n먼저 js-check 폴더에서 npm install 을 실행하세요.")
    return p

acorn = need(NM / "dist" / "acorn.js").read_text(encoding="utf-8")
ver = json.loads((NM / "package.json").read_text())["version"]
lic = (NM / "LICENSE").read_text(encoding="utf-8")

# acorn 주석 안에 HTML 주석 시작 기호가 한 군데 있음 → 의미 없는 역슬래시로 바꿔 HTML 파서가 오해하지 않게 함
acorn = acorn.replace("`<!--`", "`<\\!--`")

def safe(text, what):
    low = text.lower()
    for bad in ("</script", "<!--", "<script"):
        if bad in low:
            sys.exit(f"{what} 안에 {bad} 가 있어 HTML 에 넣을 수 없습니다")
    return text

html = (HERE / "template.html").read_text(encoding="utf-8")
for key, val in {
    "@@ACORN_VERSION@@": ver,
    "@@LICENSE@@": safe(lic.replace("<", "‹"), "LICENSE"),
    "@@ACORN@@": safe(acorn, "acorn.js"),
}.items():
    assert html.count(key) >= 1, key
    html = html.replace(key, val)

OUT.write_text(html, encoding="utf-8")
print(f"→ {OUT.name} 생성 ({OUT.stat().st_size / 1024:.0f} KB, acorn {ver})")

#!/usr/bin/env python3
"""test-data.html 을 만듭니다 (표준 라이브러리만 사용).

  cd test-data && npm install      # 문서 읽기 라이브러리 받기 (처음 한 번)
  python3 build.py                 # → ../test-data.html

PDF 읽기(pdf.js, Apache-2.0)와 압축 풀기(fflate, MIT), 한글 PDF 용 CMap 을
HTML 한 파일 안에 넣어, 실행할 때 네트워크를 전혀 쓰지 않습니다.
"""
import base64, json, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
NM = HERE / "node_modules"
OUT = HERE.parent / "test-data.html"

def need(p):
    if not p.exists():
        sys.exit(f"없음: {p}\n먼저 test-data 폴더에서 npm install 을 실행하세요.")
    return p

def safe(text, what):
    low = text.lower()
    for bad in ("</script", "<!--", "<script"):
        if bad in low:
            sys.exit(f"{what} 안에 {bad} 가 있어 HTML 에 넣을 수 없습니다")
    return text

pdf = need(NM / "pdfjs-dist" / "legacy" / "build" / "pdf.min.js").read_text(encoding="utf-8")
worker = need(NM / "pdfjs-dist" / "legacy" / "build" / "pdf.worker.min.js").read_text(encoding="utf-8")
fflate = need(NM / "fflate" / "umd" / "index.js").read_text(encoding="utf-8")
pdf_ver = json.loads((NM / "pdfjs-dist" / "package.json").read_text())["version"]
ff_ver = json.loads((NM / "fflate" / "package.json").read_text())["version"]
# 소스맵 주석은 필요 없음
pdf = pdf.split("\n//# sourceMappingURL=")[0]
worker = worker.split("\n//# sourceMappingURL=")[0]

cmaps = {}
for f in sorted((NM / "pdfjs-dist" / "cmaps").glob("*.bcmap")):
    if f.stem.startswith(("Adobe-Korea1", "KSC", "UniKS")):
        cmaps[f.stem] = base64.b64encode(f.read_bytes()).decode()

banner = f"/* pdf.js {pdf_ver} (Apache-2.0, Mozilla) — PDF 글자 읽기 */\n"
html = (HERE / "template.html").read_text(encoding="utf-8")
for key, val in {
    "@@PDFJS@@": banner + safe(pdf, "pdf.min.js"),
    "@@PDFJS_WORKER@@": safe(worker, "pdf.worker.min.js"),
    "@@CMAPS@@": json.dumps(cmaps),
    "@@FFLATE_VERSION@@": ff_ver,
    "@@FFLATE@@": safe(fflate, "fflate"),
}.items():
    assert html.count(key) == 1, key
    html = html.replace(key, val)

OUT.write_text(html, encoding="utf-8")
print(f"→ {OUT.name} 생성 ({OUT.stat().st_size / 1024:.0f} KB, pdf.js {pdf_ver}, fflate {ff_ver}, CMap {len(cmaps)}개)")

#!/usr/bin/env python3
"""privacy-blur.html 을 만듭니다 (표준 라이브러리만 사용).

  cd privacy-blur && npm install      # 엔진·언어 데이터 받기 (처음 한 번)
  python3 build.py                     # → ../privacy-blur.html

글자 인식 엔진(tesseract.js-core, WebAssembly 포함)과 한국어·영어 학습 데이터를
HTML 한 파일 안에 넣어, 실행할 때 네트워크를 전혀 쓰지 않습니다.
"""
import base64, json, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
NM = HERE / "node_modules"
OUT = HERE.parent / "privacy-blur.html"

def need(p):
    if not p.exists():
        sys.exit(f"없음: {p}\n먼저 privacy-blur 폴더에서 npm install 을 실행하세요.")
    return p

core_dir = need(NM / "tesseract.js-core")
core = need(core_dir / "tesseract-core-simd-lstm.wasm.js").read_text(encoding="utf-8")
core_ver = json.loads((core_dir / "package.json").read_text())["version"]
kor = need(NM / "@tesseract.js-data/kor/4.0.0_best_int/kor.traineddata.gz").read_bytes()
eng = need(NM / "@tesseract.js-data/eng/4.0.0_best_int/eng.traineddata.gz").read_bytes()
lic = (core_dir / "LICENSE").read_text(encoding="utf-8")
worker = (HERE / "worker.js").read_text(encoding="utf-8")

def safe(text, what):
    low = text.lower()
    for bad in ("</script", "<!--", "<script"):
        if bad in low:
            sys.exit(f"{what} 안에 {bad} 가 있어 HTML 에 넣을 수 없습니다")
    return text

def b64(b):
    s = base64.b64encode(b).decode()
    return "\n".join(s[i:i + 120] for i in range(0, len(s), 120))

html = (HERE / "template.html").read_text(encoding="utf-8")
for key, val in {
    "@@CORE_VERSION@@": core_ver,
    "@@LICENSE@@": safe(lic.replace("<", "&lt;"), "LICENSE").replace("&lt;", "‹"),
    "@@LANG_KOR@@": b64(kor),
    "@@LANG_ENG@@": b64(eng),
    "@@CORE@@": safe(core, "tesseract core"),
    "@@WORKER@@": safe(worker, "worker.js"),
}.items():
    assert html.count(key) >= 1, key
    html = html.replace(key, val)

OUT.write_text(html, encoding="utf-8")
print(f"→ {OUT.name} 생성 ({OUT.stat().st_size / 1024 / 1024:.1f} MB, 엔진 {core_ver})")

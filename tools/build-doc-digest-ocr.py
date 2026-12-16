#!/usr/bin/env python3
"""doc-digest.html 에 OCR 엔진을 넣어 doc-digest-ocr.html 을 만든다.

기본판(doc-digest.html)은 외부 코드가 전혀 없는 작은 파일이다. 그림 속 글자를 읽으려면
OCR 엔진이 필요하므로, 공개 OCR 엔진 Tesseract(WebAssembly 빌드)와 한글·영문 인식 데이터를
파일 안에 데이터로 넣은 "OCR 포함판"을 따로 만든다. 두 파일의 프로그램 코드는 같다.

준비(인터넷이 되는 곳에서 한 번):
    mkdir vendor && cd vendor
    npm pack tesseract.js-core@6.1.2 @tesseract.js-data/kor@1.0.0 @tesseract.js-data/eng@1.0.0

실행:
    python3 tools/seal-doc-digest.py            # 기본판 해시 갱신
    python3 tools/build-doc-digest-ocr.py vendor

받은 꾸러미는 아래에 적어 둔 SHA-256과 대조한 뒤에만 사용한다.
표준 라이브러리만 사용하며 통신하지 않는다.
"""
import base64
import gzip
import hashlib
import io
import os
import re
import sys
import tarfile

PACKAGES = {
    'tesseract.js-core-6.1.2.tgz': '1b5863e7d912de9fc639222a38ede7876b2344565f8ad8d9527b242b0d793e24',
    'tesseract.js-data-kor-1.0.0.tgz': '406e73a4438bd304e6219d28ed6805388a6f504c41f73daed412311055440317',
    'tesseract.js-data-eng-1.0.0.tgz': 'c9bddf2e2f0a214ac7918f3f4a3caf45e09ce8674fe26662ae7787ac8927f7bb',
}
NOTICE = """Doc Digest OCR 포함판에 들어 있는 외부 구성 요소

1. Tesseract OCR 엔진 (WebAssembly 빌드)
   꾸러미: tesseract.js-core 6.1.2 (npm), 파일 tesseract-core-simd-lstm.js / .wasm
   저작권: Google Inc., Tesseract 기여자, tesseract.js-core 기여자
   라이선스: Apache License 2.0
2. Tesseract 인식 데이터 (한국어 kor, 영어 eng — tessdata 4.0.0 best, 정수화본)
   꾸러미: @tesseract.js-data/kor 1.0.0, @tesseract.js-data/eng 1.0.0 (npm)
   라이선스: Apache License 2.0

위 구성 요소는 수정 없이 그대로(엔진 본체는 gzip으로 다시 압축하여) 담았습니다.
아래는 Apache License 2.0 전문입니다.

"""


def member(tgz, name):
    with tarfile.open(fileobj=io.BytesIO(tgz), mode='r:gz') as tf:
        f = tf.extractfile(name)
        if f is None:
            raise SystemExit('꾸러미에 %s 이(가) 없습니다' % name)
        return f.read()


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    vendor = sys.argv[1]
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
    pk = {}
    for name, want in PACKAGES.items():
        with open(os.path.join(vendor, name), 'rb') as f:
            data = f.read()
        got = hashlib.sha256(data).hexdigest()
        if got != want:
            raise SystemExit('%s 의 SHA-256이 다릅니다\n  기대 %s\n  실제 %s' % (name, want, got))
        pk[name] = data
    core = pk['tesseract.js-core-6.1.2.tgz']
    glue = member(core, 'package/tesseract-core-simd-lstm.js')
    wasm = member(core, 'package/tesseract-core-simd-lstm.wasm')
    lic = member(core, 'package/LICENSE').decode('utf-8')
    kor = member(pk['tesseract.js-data-kor-1.0.0.tgz'], 'package/4.0.0_best_int/kor.traineddata.gz')
    eng = member(pk['tesseract.js-data-eng-1.0.0.tgz'], 'package/4.0.0_best_int/eng.traineddata.gz')
    wasm_gz = gzip.compress(wasm, compresslevel=9, mtime=0)

    with open(os.path.join(root, 'doc-digest.html'), encoding='utf-8', newline='') as f:
        html = f.read().replace('\r\n', '\n')
    scripts = re.findall(r'<script>(.*?)</script>', html, flags=re.S)
    if len(scripts) != 2:
        raise SystemExit('스크립트 블록 수가 예상(2개)과 다릅니다: %d' % len(scripts))
    hashes = ' '.join("'sha256-%s'" % base64.b64encode(hashlib.sha256(s.encode('utf-8')).digest()).decode()
                      for s in scripts)
    # 기본판과 다른 점: WebAssembly 실행 허용, 이 파일이 직접 만든(blob:) 작업자만 허용. 통신은 여전히 전부 차단.
    csp = ("default-src 'none'; script-src %s 'wasm-unsafe-eval'; worker-src blob:; style-src 'unsafe-inline'; "
           "img-src data:; form-action 'none'; base-uri 'none'") % hashes
    html, n = re.subn(r'(<meta http-equiv="Content-Security-Policy" content=")[^"]*(">)',
                      lambda m: m.group(1) + csp + m.group(2), html)
    if n != 1:
        raise SystemExit('CSP meta 태그를 찾지 못했습니다')

    notice = NOTICE + lic
    if '</script' in notice.lower():
        raise SystemExit('라이선스 글에 스크립트 닫는 표시가 있습니다')
    b64 = lambda b: base64.b64encode(b).decode('ascii')
    blocks = ''.join([
        '<script type="text/plain" id="ocr-notice">\n%s\n</script>\n' % notice,
        '<script type="application/octet-stream" id="ocr-core">%s</script>\n' % b64(glue),
        '<script type="application/octet-stream" id="ocr-wasm">%s</script>\n' % b64(wasm_gz),
        '<script type="application/octet-stream" id="ocr-kor">%s</script>\n' % b64(kor),
        '<script type="application/octet-stream" id="ocr-eng">%s</script>\n' % b64(eng),
    ])
    at = html.index('<script>')
    html = html[:at] + blocks + html[at:]
    out = os.path.join(root, 'doc-digest-ocr.html')
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        f.write(html)
    print('CSP  :', csp)
    print('크기 : %.1f MB' % (len(html.encode('utf-8')) / 1048576))
    print('SHA-256(doc-digest-ocr.html):', hashlib.sha256(html.encode('utf-8')).hexdigest())


if __name__ == '__main__':
    main()

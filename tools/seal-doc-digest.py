#!/usr/bin/env python3
"""doc-digest.html 안의 스크립트를 고친 뒤 실행한다.

페이지의 보안 정책(CSP)은 스크립트를 SHA-256 해시로 고정해 두었기 때문에,
스크립트가 한 글자라도 바뀌면 브라우저가 실행을 거부한다(빈 화면).
이 스크립트는 해시를 다시 계산해 CSP에 넣고, 반입 대조용 파일 해시를 출력한다.
표준 라이브러리만 사용하며 통신하지 않는다.
"""
import base64
import hashlib
import os
import re

path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'doc-digest.html')
with open(path, encoding='utf-8', newline='') as f:
    html = f.read().replace('\r\n', '\n')

scripts = re.findall(r'<script>(.*?)</script>', html, flags=re.S)
if len(scripts) != 2:
    raise SystemExit('스크립트 블록 수가 예상(2개)과 다릅니다: %d' % len(scripts))
hashes = ' '.join("'sha256-%s'" % base64.b64encode(hashlib.sha256(s.encode('utf-8')).digest()).decode() for s in scripts)
csp = ("default-src 'none'; script-src %s; style-src 'unsafe-inline'; img-src data:; "
       "form-action 'none'; base-uri 'none'") % hashes
html, n = re.subn(r'(<meta http-equiv="Content-Security-Policy" content=")[^"]*(">)',
                  lambda m: m.group(1) + csp + m.group(2), html)
if n != 1:
    raise SystemExit('CSP meta 태그를 찾지 못했습니다')
with open(path, 'w', encoding='utf-8', newline='\n') as f:
    f.write(html)
print('CSP  :', csp)
print('SHA-256(doc-digest.html):', hashlib.sha256(html.encode('utf-8')).hexdigest())

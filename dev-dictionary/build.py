#!/usr/bin/env python3
"""개발 사전 빌드: template.html + data/*.txt  →  ../dev-dictionary.html (파일 하나)

사용법:  python3 build.py
외부 라이브러리 없이 표준 라이브러리만 사용합니다.

data/*.txt 형식
  첫 줄   !meta 분류ID|표시이름|기본코드언어[|기본자바버전 예: 8+]
  # 하위분류
  @@ [버전] 제목 :: 검색 키워드(공백 구분)   ← [11+] 처럼 쓰면 버전 배지 (생략 시 기본 버전)
  설명 문단 (`인라인코드`, **굵게**)
  - 목록 항목
  ```언어   (java, sql, js, py, bash, yaml, conf, docker, xml, text)
  코드
  ```
"""
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ORDER = ["java6", "java8", "anyframe", "sql", "xplatform", "tmax", "ctm", "aix", "errors", "js", "py", "linux", "windows", "infra", "insurance", "git"]


def main() -> int:
    template = (HERE / "template.html").read_text(encoding="utf-8")
    files = sorted((HERE / "data").glob("*.txt"), key=lambda p: (ORDER.index(p.stem) if p.stem in ORDER else 99, p.stem))
    blocks, total = [], 0
    for f in files:
        text = f.read_text(encoding="utf-8").replace("\r\n", "\n")
        first, _, body = text.partition("\n")
        m = re.match(r"!meta\s+([\w-]+)\|([^|]+)\|([\w+-]+)(?:\|([\w+.-]+))?\s*$", first)
        if not m:
            print(f"[오류] {f.name}: 첫 줄이 '!meta id|이름|언어' 형식이 아닙니다", file=sys.stderr)
            return 1
        if re.search(r"</script", body, re.I):
            print(f"[오류] {f.name}: 본문에 '</script' 문자열을 넣을 수 없습니다 (<\\/script 로 바꾸세요)", file=sys.stderr)
            return 1
        if body.count("\n```") % 2:
            print(f"[경고] {f.name}: 코드 블록 ``` 짝이 맞지 않을 수 있습니다", file=sys.stderr)
        cid, name, lang, ver = m.groups()
        n = len(re.findall(r"^@@ ", body, re.M))
        total += n
        print(f"  {cid:<6} {name:<16} {n:>4}개")
        ver_attr = ' data-ver="%s"' % ver if ver else ""
        blocks.append(
            f'<script type="text/x-devdict" data-id="{cid}" data-name="{name.strip()}" data-lang="{lang}"{ver_attr}>\n{body.rstrip()}\n</script>'
        )
    out = template.replace("<!--DATA-->", "\n".join(blocks))
    dest = HERE.parent / "dev-dictionary.html"
    dest.write_text(out, encoding="utf-8")
    print(f"→ {dest.name} 생성 (총 {total}개 항목, {len(out.encode('utf-8')) // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

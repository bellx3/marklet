# -*- coding: utf-8 -*-
"""D-03 판정: 웹 코드·표 복사 버튼 구현 사실 확인(수정 후 상태)."""
import pathlib, sys
root = pathlib.Path(".")
ok = True
def check(name, cond, detail=""):
    global ok
    print(("PASS" if cond else "FAIL"), name, detail)
    if not cond:
        ok = False

pp = (root / "src/markdown/post-process.ts").read_text(encoding="utf-8")
css = (root / "src/styles/markdown.css").read_text(encoding="utf-8")
ko = (root / "src/i18n/ko.ts").read_text(encoding="utf-8")
en = (root / "src/i18n/en.ts").read_text(encoding="utf-8")

check("postProcessSection이 복사 버튼을 붙인다", "addCopyButtons" in pp)
check("코드 블록은 .code-block 래퍼와 md-copy-btn을 얻는다", ".code-block" in pp and "md-copy-btn" in pp)
check("표는 .table-block 래퍼와 md-copy-btn을 얻는다", ".table-block" in pp)
check("클립보드 폴백(execCommand)이 있다", "execCommand" in pp and "navigator.clipboard" in pp)
check("표는 탭 구분 텍스트로 직렬화한다", "tableToTsv" in pp and "'\\t'" in pp)
check("Mermaid 블록에는 복사 버튼을 붙이지 않는다", "closest('.mermaid-block')" in pp)
check("CSS에 복사 버튼 스타일이 있다", ".md-copy-btn" in css and "position: absolute" in css)
check("i18n 양쪽에 복사 라벨이 있다", "copyCode" in ko and "copyCode" in en and "copyTable" in ko and "copyTable" in en)
print("결론:", "복사 버튼 구현 확인" if ok else "구현 불완전")
sys.exit(0 if ok else 1)

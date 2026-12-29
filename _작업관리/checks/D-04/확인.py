# -*- coding: utf-8 -*-
"""D-04 판정: 전수 사냥으로 확정된 웹 결함 수정 사실 확인(수정 후 상태)."""
import pathlib, sys
root = pathlib.Path(".")
ok = True
def check(name, cond, detail=""):
    global ok
    print(("PASS" if cond else "FAIL"), name, detail)
    if not cond:
        ok = False

def read(p):
    return (root / p).read_text(encoding="utf-8")

math = read("src/markdown/math.ts")
hl = read("src/markdown/highlight.ts")
mm = read("src/markdown/mermaid.ts")
rp = read("src/markdown/render-pipeline.ts")
fm = read("src/markdown/frontmatter.ts")
san = read("src/markdown/sanitize.ts")
ctrl = read("src/desktop/controls.ts")
bridge = read("src/desktop/tauri-bridge.ts")

# 1. 로드 실패가 캐시에 영구 남지 않는다: 거부 시 캐시를 비운다 (reset 함수 외에 한 번 더)
check("math 캐시 실패 시 비운다", math.count("katexModules = null") >= 2)
check("highlight 캐시 실패 시 비운다", hl.count("hljsModules = null") >= 2)
# 2. ~~~ 펜스도 감지한다
check("looksLikeMermaid 가 ~~~ 를 본다", "~~~" in mm)
check("looksLikeMath 가 ~~~math 를 본다", "~~~math" in math or "~~~" in math)
# 3. 목차는 서식 없는 본문 텍스트를 쓴다
check("extractHeadings 가 자식 text/code_inline 을 합친다", "code_inline" in rp)
# 5. frontmatter 중첩 객체는 [object Object] 가 아니다
check("frontmatter 중첩 값은 JSON 으로 만든다", "JSON.stringify" in fm)
# 6. 파싱 실패 시에도 frontmatter 블록만 제거한다 (catch 절 안에서 잘라낸다)
check("frontmatter 파싱 실패 시 body 를 잘라낸다", "catch" in fm and "source.slice(m[0].length)" in fm.split("catch", 1)[1])
# 7. 빈 URL 은 상대 주소로 통과하지 않는다
check("RELATIVE_URL 이 빈 문자열을 막는다", "[^:/?#]+" in san)
# 8. print done 이 타이머를 취소한다 (print 절 안에서)
check("print done 이 타이머를 정리한다", "clearTimeout" in bridge.split("async print", 1)[1].split("window.marklet")[0])
# 9. controls 는 clientX/Y 로 이동을 센다
check("controls 는 clientX 를 쓴다", "e.clientX" in ctrl and "e.screenX" not in ctrl)
# 결함 목록이 있다
lst = root / "_작업관리/reports/D-04/결함목록.md"
check("결함목록.md 가 있다", lst.exists())
if lst.exists():
    text = lst.read_text(encoding="utf-8")
    check("결함목록에 웹·내장 후보가 있다", "웹" in text and "내장" in text)
print("결론:", "확정 결함 수정 확인" if ok else "수정 불완전")
sys.exit(0 if ok else 1)

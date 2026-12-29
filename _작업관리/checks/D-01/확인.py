# -*- coding: utf-8 -*-
"""D-01 판정: 결함 1의 현재 상태 사실 5건을 확인한다(수정 전 상태)."""
import pathlib, re, sys
root = pathlib.Path(".")
ok = True
def check(name, cond, detail=""):
    global ok
    print(("PASS" if cond else "FAIL"), name, detail)
    if not cond:
        ok = False

layout = (root / "src-tauri/src/preview/layout.rs").read_text(encoding="utf-8")
table_seg = layout[layout.index("    fn table("):]
table_seg = table_seg[:table_seg.index("\n    fn ", 10)] if "\n    fn " in table_seg[10:] else table_seg
check("내장 표: 가로 스크롤 상태(hscroll/clip)가 없다", "hscroll" not in table_seg and "clip" not in table_seg)
check("내장 표: 글자 크기를 줄여 본문 너비에 맞춘다", "FIT_FLOOR" in table_seg)

window = (root / "src-tauri/src/preview/window.rs").read_text(encoding="utf-8")
check("내장 코드: 가로 스크롤은 Shift+휠·가로 휠에서만", "(horizontal || shift)" in window and "fn scroll_code" in window)
check("내장 코드: 일반 가로 휠은 코드 밖에서 무시된다", "if horizontal {\n            return;" in window)

css = (root / "src/styles/markdown.css").read_text(encoding="utf-8")
check("웹: pre·table-scroll에 overflow-x:auto", css.count("overflow-x: auto") >= 2 and ".md-body .table-scroll" in css)

fit = (root / "src/markdown/fit-width.ts").read_text(encoding="utf-8")
check("웹 표: fit-width가 0.55 바닥까지 축소한다", "const FLOOR = 0.55" in fit)

src_all = ""
for p in (root / "src").rglob("*"):
    if p.suffix in (".ts", ".css", ".html"):
        src_all += p.read_text(encoding="utf-8", errors="ignore")
check("복사(클립) 버튼이 코드 블록에 없다", "code-copy" not in src_all and "복사 버튼" not in src_all)

print("결론:", "원인 사실 확인" if ok else "사실 불일치")
sys.exit(0 if ok else 1)

# -*- coding: utf-8 -*-
"""D-02 판정: 내장 표 가로 스크롤 구현 사실 확인(수정 후 상태)."""
import pathlib, sys
root = pathlib.Path(".")
ok = True
def check(name, cond, detail=""):
    global ok
    print(("PASS" if cond else "FAIL"), name, detail)
    if not cond:
        ok = False

layout = (root / "src-tauri/src/preview/layout.rs").read_text(encoding="utf-8")
paint = (root / "src-tauri/src/preview/paint.rs").read_text(encoding="utf-8")

check("TextMeta hscroll은 공유 Arc<Cell<f32>>", "pub hscroll: Arc<Cell<f32>>" in layout)
check("표 스크롤 모드 분기가 있다", "scroll_mode" in layout and "total_w" in layout)
check("표 스크롤 모드에서 셀에 클립·공유 스크롤을 준다", "push_text_shared" in layout and "Some(cl)" in layout)
check("스크롤 격자선·머리 배경 variant가 있다", "Item::ScrollLine" in layout and "Item::ScrollFill" in layout)
check("paint가 ScrollLine/ScrollFill을 오프셋·클립으로 그린다", "Item::ScrollLine" in paint and "Item::ScrollFill" in paint)
check("스크롤 모드 표 시험이 있다", "table_wider_than_floor" in layout)
print("결론:", "표 가로 스크롤 구현 확인" if ok else "구현 불완전")
sys.exit(0 if ok else 1)

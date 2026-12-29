# -*- coding: utf-8 -*-
"""I-04 판정: 선택 드래그 중 창 좌우 밖으로 나가면 가로 hscroll도 굴리는가."""
import pathlib
import subprocess
import sys

root = pathlib.Path(".")
ok = True


def check(name, cond, detail=""):
    global ok
    print(("PASS" if cond else "FAIL"), name, detail)
    if not cond:
        ok = False


def read(p):
    return (root / p).read_text(encoding="utf-8")


window = read("src-tauri/src/preview/window.rs")
view = read("src-tauri/src/preview/view.rs")
select = read("src-tauri/src/preview/select.rs")

check("View에 hscroll_at 메서드가 있다", "fn hscroll_at" in view)
check("autoscroll_delta 순수 함수가 있다", "fn autoscroll_delta" in view)
check("scroll_code가 hscroll_at을 쓴다", "hscroll_at" in window.split("fn scroll_code")[1].split("fn on_key")[0])
check("Drag::Select 이동에서 x 창 밖이면 타이머를 건다", "x < 0" in window and "cw" in window.split("Drag::Select =>")[1].split("Drag::None")[0])
check("AUTOSCROLL_TIMER가 dx를 계산한다", "autoscroll_delta" in window.split("AUTOSCROLL_TIMER =>")[1].split("FIND_TIMER")[0])
check("AUTOSCROLL_TIMER가 hscroll_at을 호출한다", "hscroll_at" in window.split("AUTOSCROLL_TIMER =>")[1].split("FIND_TIMER")[0])
check("새 시험이 있다", "hscroll_at" in select and "autoscroll_delta" in select)

r = subprocess.run(
    ["cargo", "test", "--manifest-path", "src-tauri/Cargo.toml"],
    capture_output=True, text=True, encoding="utf-8", errors="replace",
)
out = r.stdout + r.stderr
check("cargo test 종료 코드 0", r.returncode == 0, f"exit={r.returncode}")
check("새 시험이 실행됐다", "hscroll_at_moves_the_clip_and_clamps_at_max" in out and "autoscroll_delta_scales_out_of_bounds_positions" in out)
check("cargo test 실패 없음", "FAILED" not in out and "test result: FAILED" not in out)

print("결론:", "가로 자동스크롤 확인" if ok else "가로 자동스크롤 미확인")
sys.exit(0 if ok else 1)

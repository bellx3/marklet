# -*- coding: utf-8 -*-
"""I-07 판정: 내장 뷰어에서 코드 상자·표를 선택 없이 우클릭 메뉴로 복사한다."""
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


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


md = read("src-tauri/src/preview/md.rs")
layout = read("src-tauri/src/preview/layout.rs")
view = read("src-tauri/src/preview/view.rs")
menu = read("src-tauri/src/preview/menu.rs")
window = read("src-tauri/src/preview/window.rs")
strings = read("src-tauri/src/strings.rs")
select = read("src-tauri/src/preview/select.rs")

check("md::block_copy_text가 있다", "pub fn block_copy_text" in md)
check("코드 원문을 복사 텍스트로 만든다", "Block::Code" in md and "text.clone()" in md)
check("표는 헤더 포함 탭 구분으로 만든다", "pub fn block_copy_text" in md and "Block::Table" in md and "plain(" in md and "'\\t'" in md)
check("표 행은 줄바꿈으로 나눈다", "join(\"\\n\")" in md or ".join(\"\\n\")" in md)
check("기타 블록은 None이다", "fn block_copy_text" in md and "_ => None" in md)
check("block_copy_text 시험이 있다", "block_copy_text" in md and "a\\tb" in md)

check("Layout이 copy_texts를 boxes와 같이 든다", "pub copy_texts" in layout)
check("Layout::empty가 copy_texts를 초기화한다", "copy_texts: Vec::new()" in layout)
check("top_block이 boxes와 함께 copy_texts를 밀어 넣는다", "self.copy_texts.push" in layout and "self.boxes.push" in layout)
check("Layouter가 copy_texts를 들고 finish로 넘긴다", "copy_texts: Vec::new()" in layout and "copy_texts: self.copy_texts" in layout)
check("View::more가 copy_texts를 이어 붙인다", "layout.copy_texts.append" in view)
check("시험용 lay_ctx도 copy_texts를 이어 붙인다", "all.copy_texts.append" in layout)

check("View::block_copy_at가 있다", "pub fn block_copy_at" in view)
check("block_copy_at는 물리 px를 CSS px로 바꾼다", "fn block_copy_at" in view and "self.scale()" in view and "self.col_x" in view)
check("block_copy_at는 코드·표 상자 안에서만 찾는다", "block_copy_at" in view and '"code"' in view and '"table"' in view)
check("block_copy_at 시험이 있다", "block_copy_at" in select)

check("Act::CopyBlock이 있다", "CopyBlock" in menu)
check("entries가 블록 복사 여부를 받는다", "has_block_copy" in menu or "block_copy" in menu)
check("entries가 블록 복사 항목을 만든다", "Act::CopyBlock" in menu and "tr.copy_block" in menu)
check("블록 복사 시험이 있다", "CopyBlock" in menu and "entries(&KO, true, true, true)" in menu)
check("기존 선택 복사 항목은 그대로다", "Act::Copy" in menu and "has_selection" in menu)

check("strings에 copy_block 글이 있다", "pub copy_block:" in strings and 'copy_block: "블록 복사"' in strings and 'copy_block: "Copy block"' in strings)

check("window가 pending_block_copy를 저장한다", "pending_block_copy" in window)
check("open_menu가 pending을 받아 entries에 넘긴다", "fn open_menu" in window and "pending_block_copy" in window)
check("우클릭이 block_copy_at로 pending을 정한다", "block_copy_at" in window)
check("run_act가 CopyBlock을 clipboard_set으로 복사한다", "Act::CopyBlock" in window and "pending_block_copy" in window and "clipboard_set" in window)
check("기존 copy_selection은 그대로다", "fn copy_selection" in window and "Act::Copy => self.copy_selection()" in window)
check("⋮ 메뉴는 블록 복사를 넣지 않는다", "At::Below {" in window and "None,\n                );" in window)

r = run(["cargo", "test", "--manifest-path", "src-tauri/Cargo.toml"])
out = r.stdout + r.stderr
check("cargo test 종료 코드 0", r.returncode == 0, f"exit={r.returncode}")
check("Rust 블록 복사 시험이 실행됐다", "block_copy" in out.lower())

r = run(["npm.cmd", "test"])
check("npm test 종료 코드 0", r.returncode == 0, f"exit={r.returncode}")

r = run(["npm.cmd", "run", "typecheck"])
check("typecheck 종료 코드 0", r.returncode == 0, f"exit={r.returncode}")

print("결론:", "내장 블록 복사 확인" if ok else "내장 블록 복사 미확인")
sys.exit(0 if ok else 1)

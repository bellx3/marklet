# -*- coding: utf-8 -*-
"""I-06 판정: 웹 줄간격이 설정 단계로 바뀌고 메뉴에서 고를 수 있다."""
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


settings = read("src/services/settings.ts")
settings_test = read("src/services/settings.test.ts")
bridge = read("src/desktop/bridge.ts")
main = read("src/desktop/main.ts")
state = read("src-tauri/src/state.rs")
app = read("src-tauri/src/app.rs")
menu = read("src-tauri/src/menu.rs")
strings = read("src-tauri/src/strings.rs")

check("웹 줄간격 단계가 계약 값이다", "LINE_HEIGHT_STEPS = [1.4, 1.5, 1.6, 1.75, 1.9, 2.05]" in settings)
check("웹 줄간격 기본 단계는 3이다", "DEFAULT_LINE_HEIGHT_STEP = 3" in settings)
check("AppSettings에 lineHeightStep이 있다", "lineHeightStep: number" in settings)
check("기본값에 lineHeightStep이 있다", "lineHeightStep: DEFAULT_LINE_HEIGHT_STEP" in settings)
check("sanitize가 줄간격 단계를 검증한다", "clampLineHeightStep" in settings and "v.lineHeightStep" in settings)
check("applySettings가 --md-line-height를 반영한다", "'--md-line-height'" in settings and "LINE_HEIGHT_STEPS[" in settings)
check("웹 줄간격 시험이 있다", "lineHeightStep" in settings_test and "LINE_HEIGHT_STEPS" in settings_test and "--md-line-height" in settings_test)
check("브리지가 settings 값에 lineHeightStep을 담는다", "lineHeightStep: number" in bridge)
check("main이 settings 명령의 lineHeightStep을 반영한다", "lineHeightStep: cmd.value.lineHeightStep" in main)
check("Rust Settings에 line_height_step이 있다", "pub line_height_step" in state and 'rename = "lineHeightStep"' in state)
check("Rust 줄간격 단계 상수가 있다", "LINE_HEIGHT_STEPS" in state and "DEFAULT_LINE_HEIGHT_STEP" in state)
check("Rust from_json이 줄간격 단계를 읽는다", "lineHeightStep" in state and "DEFAULT_LINE_HEIGHT_STEP" in state)
check("send_settings가 lineHeightStep을 보낸다", '"lineHeightStep": s.line_height_step' in app)
check("메뉴에 줄간격 항목 6개가 있다", "line_height: [CheckMenuItem<R>; 6]" in menu and 'line-height:' in menu)
check("refresh가 줄간격 체크를 갱신한다", "line_height" in menu and "set_checked" in menu and "line_height_step" in menu)
check("메뉴 선택 시 줄간격을 저장·전송·갱신한다", '"line-height:"' in menu or "line-height:" in menu)
check("strings에 줄간격 글이 있다", "pub line_height:" in strings and 'line_height: "줄간격"' in strings and 'line_height: "Line height"' in strings)

r = run(["npm.cmd", "test", "--", "src/services/settings.test.ts"])
out = r.stdout + r.stderr
check("웹 설정 시험 종료 코드 0", r.returncode == 0, f"exit={r.returncode}")
check("웹 줄간격 시험이 파일에 있다", "줄간격 단계 (I-06)" in settings_test and "getPropertyValue('--md-line-height')" in settings_test)

r = run(["npm.cmd", "run", "typecheck"])
check("typecheck 종료 코드 0", r.returncode == 0, f"exit={r.returncode}")

r = run(["cargo", "test", "--manifest-path", "src-tauri/Cargo.toml"])
out = r.stdout + r.stderr
check("cargo test 종료 코드 0", r.returncode == 0, f"exit={r.returncode}")
check("Rust 줄간격 시험이 실행됐다", "line_height" in out.lower() or "lineheight" in out.lower())

print("결론:", "줄간격 설정 확인" if ok else "줄간격 설정 미확인")
sys.exit(0 if ok else 1)

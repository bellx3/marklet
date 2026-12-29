# -*- coding: utf-8 -*-
"""U-01 판정: 업데이트 확인 로직(순수 함수 + WinHTTP 조회)과 설정 필드가 있고, 전체 시험이 통과한다."""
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


def text(path):
    p = root / path
    return p.read_text(encoding="utf-8") if p.exists() else ""


def has(path, needle):
    return needle in text(path)


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


# --- Rust 로직 ---
check("update.rs가 있다", (root / "src-tauri/src/update.rs").exists())
check("latest API 주소", has("src-tauri/src/update.rs", "api.github.com/repos/bellx3/marklet/releases/latest"))
check("tag_name 추출", has("src-tauri/src/update.rs", "tag_name"))
check("parse_latest_tag 함수", has("src-tauri/src/update.rs", "pub fn parse_latest_tag"))
check("버전 비교 함수", has("src-tauri/src/update.rs", "pub fn compare_versions"))
check("하루 1회 판정 함수", has("src-tauri/src/update.rs", "pub fn should_check"))
check("24시간(86400) 간격", has("src-tauri/src/update.rs", "86400"))
check("fetch_latest_tag 함수", has("src-tauri/src/update.rs", "pub fn fetch_latest_tag"))
check("WinHTTP 사용", has("src-tauri/src/update.rs", "WinHttpOpen"))
check("UpdateInfo 구조", has("src-tauri/src/update.rs", "pub struct UpdateInfo"))
check("릴리즈 페이지 URL", has("src-tauri/src/update.rs", "github.com/bellx3/marklet/releases"))

# --- 설정 ---
check("Rust Settings updateCheck", has("src-tauri/src/state.rs", 'rename = "updateCheck"'))
check("Rust Settings lastUpdateCheckAt", has("src-tauri/src/state.rs", 'rename = "lastUpdateCheckAt"'))
check("Rust Settings update_check 기본 켜짐", has("src-tauri/src/state.rs", "update_check"))
check("main.rs에 mod update 등록", has("src-tauri/src/main.rs", "mod update;"))
check("Cargo.toml WinHTTP feature", has("src-tauri/Cargo.toml", "Win32_Networking_WinHttp"))
check("웹 설정 updateCheck", has("src/services/settings.ts", "updateCheck"))
check("웹 설정 lastUpdateCheckAt", has("src/services/settings.ts", "lastUpdateCheckAt"))
check("웹 설정 기본값 updateCheck true", has("src/services/settings.ts", "updateCheck: true"))
check("웹 설정 시험에 updateCheck", has("src/services/settings.test.ts", "updateCheck"))

# --- 실행 ---
r = run(["cargo", "test", "--manifest-path", "src-tauri/Cargo.toml"])
check("cargo test 종료 코드 0", r.returncode == 0, f"exit={r.returncode}")
r = run(["npm.cmd", "test"])
check("npm test 종료 코드 0", r.returncode == 0, f"exit={r.returncode}")
r = run(["npm.cmd", "run", "typecheck"])
check("typecheck 종료 코드 0", r.returncode == 0, f"exit={r.returncode}")

print("결론:", "업데이트 확인 로직" if ok else "업데이트 확인 로직 미완")
sys.exit(0 if ok else 1)

# -*- coding: utf-8 -*-
"""I-05 판정: 웹·내장 검색이 NFD(분해된 자모) 본문을 잡고, 목차 현재 절이 앵커 누락을 건너뛴다."""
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


search = read("src/services/doc-search.ts")
find = read("src-tauri/src/preview/find.rs")
search_test = read("src/services/doc-search.test.ts")
select = read("src-tauri/src/preview/select.rs")

check("웹 검색이 그래핌 단위 NFC로 본문을 바꾼다", "Intl.Segmenter" in search and "normalize('NFC')" in search)
check("웹 검색이 원문 오프셋 매핑으로 하이라이트한다", "starts" in search and "ends" in search)
check("웹 검색의 NFD 한계 주석이 사라졌다", "본문 자체가 NFD 인 문서는 여전히 안 잡힌다" not in search)
check("내장 찾기가 자모 수열을 음절로 합친다", "compose" in find and "0x1100" in find)
check("내장 찾기가 질의 자모도 합친다", "compose_hangul" in find or "compose_jamo" in find)
check("웹 NFD 시험이 있다", "NFD" in search_test and "normalize('NFD')" in search_test)
check("내장 NFD·목차 시험이 있다", "nfd" in find.lower() and "active_heading" in select)

r = run(["npm.cmd", "test", "--", "src/services/doc-search.test.ts", "src/desktop/toc-dock.test.ts"])
out = r.stdout + r.stderr
check("웹 검색·목차 시험 종료 코드 0", r.returncode == 0, f"exit={r.returncode}")
check("웹 NFD 시험이 있다(파일에)", "NFD 본문" in search_test)
check("npm 실패 없음", "FAIL" not in out)

r = run(["cargo", "test", "--manifest-path", "src-tauri/Cargo.toml"])
out = r.stdout + r.stderr
check("cargo test 종료 코드 0", r.returncode == 0, f"exit={r.returncode}")
check("내장 NFD·목차 시험이 실행됐다", "nfd" in out.lower() and "active_heading" in out)
check("cargo test 실패 없음", "test result: FAILED" not in out)

print("결론:", "검색·목차 확인" if ok else "검색·목차 미확인")
sys.exit(0 if ok else 1)

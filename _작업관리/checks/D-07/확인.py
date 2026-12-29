# -*- coding: utf-8 -*-
"""D-07 판정: D-06 수정 이후 기존 판정 재실행으로 회귀를 확인한다.
D-05가 D-02~D-04를 덮으므로 별도 재실행하지 않는다. Q-02는 실창·재빌드
필요라 이미 합격한 판정으로 두고 재실행하지 않는다."""
import pathlib, subprocess, sys

root = pathlib.Path(".")
ok = True


def check(name, cond, detail=""):
    global ok
    print(("PASS" if cond else "FAIL"), name, detail)
    if not cond:
        ok = False


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)


# D-01은 전(前) 상태 판정: 고친 결함 두 줄만 FAIL 되어야 한다
p1 = root / "_작업관리/checks/D-01/확인.py"
check("D-01 판정 파일이 있다", p1.exists())
if p1.exists():
    r = run([sys.executable, "-X", "utf8", str(p1)])
    fails = [line for line in r.stdout.splitlines() if line.startswith("FAIL")]
    check("D-01 판정이 고친 결함 두 줄만 FAIL 한다", r.returncode == 1 and len(fails) == 2
          and any("가로 스크롤 상태" in f for f in fails) and any("복사(클립) 버튼" in f for f in fails),
          "; ".join(fails))

for num in ["D-05", "I-01", "I-02", "I-03", "I-04", "I-05", "I-06", "I-07",
            "U-01", "U-02", "U-03", "D-06"]:
    p = root / f"_작업관리/checks/{num}/확인.py"
    check(f"{num} 판정 파일이 있다", p.exists())
    if p.exists():
        r = run([sys.executable, "-X", "utf8", str(p)])
        last = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr.strip()[-80:]
        check(f"{num} 판정 재실행 종료 코드 0", r.returncode == 0, last)
    check(f"{num} 영수증이 있다", (root / f"_작업관리/reports/{num}/영수증.md").exists())

r = run(["npm.cmd", "run", "lint"])
check("lint 오류 0", r.returncode == 0, f"exit={r.returncode}")

r = run([sys.executable, "-X", "utf8", "_작업관리/tools/현황판.py", "--검사"])
check("현황판 --검사 어긋남 0건", r.returncode == 0, (r.stdout.strip().splitlines() or [""])[-1])

print("결론:", "회귀 없음" if ok else "회귀 있음")
sys.exit(0 if ok else 1)

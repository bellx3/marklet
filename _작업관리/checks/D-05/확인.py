# -*- coding: utf-8 -*-
"""D-05 판정: D-01~D-04 회귀 판정 재실행 + 영수증 존재 + 현황판 어긋남 0건."""
import pathlib, subprocess, sys
root = pathlib.Path(".")
ok = True
def check(name, cond, detail=""):
    global ok
    print(("PASS" if cond else "FAIL"), name, detail)
    if not cond:
        ok = False

def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")

# D-01 판정은 '결함이 존재한다'는 전(前) 상태 판정이다. D-02·D-03이 결함을 고친 뒤에는
# 정확히 그 두 줄(내장 표 hscroll 부재·복사 버튼 부재)이 FAIL 되어야 한다 — 결함이 사라졌다는 증거다.
p1 = root / "_작업관리/checks/D-01/확인.py"
check("D-01 판정 파일이 있다", p1.exists())
if p1.exists():
    r = run([sys.executable, "-X", "utf8", str(p1)])
    fails = [line for line in r.stdout.splitlines() if line.startswith("FAIL")]
    check("D-01 판정이 고친 결함 두 줄만 FAIL 한다", r.returncode == 1 and len(fails) == 2
          and any("가로 스크롤 상태" in f for f in fails) and any("복사(클립) 버튼" in f for f in fails),
          "; ".join(fails))
check("D-01 영수증이 있다", (root / "_작업관리/reports/D-01/영수증.md").exists())

for num in ["D-02", "D-03", "D-04"]:
    p = root / f"_작업관리/checks/{num}/확인.py"
    check(f"{num} 판정 파일이 있다", p.exists())
    if p.exists():
        r = run([sys.executable, "-X", "utf8", str(p)])
        check(f"{num} 판정 재실행 종료 코드 0", r.returncode == 0, r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr.strip()[-80:])
    check(f"{num} 영수증이 있다", (root / f"_작업관리/reports/{num}/영수증.md").exists())

check("D-04 결함목록이 있다", (root / "_작업관리/reports/D-04/결함목록.md").exists())

r = run([sys.executable, "-X", "utf8", "_작업관리/tools/현황판.py", "--검사"])
check("현황판 --검사 어긋남 0건", r.returncode == 0, (r.stdout.strip().splitlines() or [""])[-1])

print("결론:", "회귀 없음" if ok else "회귀 있음")
sys.exit(0 if ok else 1)

# -*- coding: utf-8 -*-
"""I-01 판정: 베이스라인 측정 시험 실행 + 결과 파일 + 보고서 수치 기록 확인.

npm test 전체 통과는 주 에이전트가 따로 검증한다(판정 시간 안에 두 번 돌리지 않는다).
"""
import json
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


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


test_path = root / "src/markdown/perf-baseline.test.ts"
check("측정 시험 파일이 있다", test_path.exists())
check("기록 이름이 실제와 같다", "doc:chunk-stall-max" in test_path.read_text(encoding="utf-8") if test_path.exists() else False)

r = run(["npm.cmd", "test", "--", "src/markdown/perf-baseline.test.ts"])
check("측정 시험 종료 코드 0", r.returncode == 0, (r.stdout + r.stderr).strip().splitlines()[-1] if (r.stdout + r.stderr).strip() else "")

results_path = root / "_작업관리/scratch/I-01/results.jsonl"
check("측정 결과 파일이 있다", results_path.exists())
rows = []
if results_path.exists():
    for line in results_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
check("세 크기(5KB·50KB·250KB) 결과", [row.get("label") for row in rows] == ["5KB", "50KB", "250KB"], str([row.get("label") for row in rows]))
for row in rows:
    check(
        f"{row.get('label')} parse·render·progressive 중앙값이 있다",
        all(isinstance(row.get(k), (int, float)) and row[k] > 0 for k in ("parseMedianMs", "renderMedianMs", "progressiveMedianMs")),
        str(row),
    )

report = root / "_작업관리/reports/I-01/베이스라인.md"
check("베이스라인 보고서가 있다", report.exists())
if report.exists():
    text = report.read_text(encoding="utf-8")
    # 수치는 실행마다 조금씩 달라지므로(250KB progressive 16199~16251) 라벨 존재만 본다.
    for row in rows:
        check(f"보고서에 {row.get('label')} 행", str(row.get("label")) in text)
    check("보고서에 parse·render·progressive 수치 표", "parse" in text and "render" in text and "progressive" in text and text.count("ms") >= 5)
    check("보고서에 jsdom 한계가 적혀 있다", "jsdom" in text)

print("결론:", "베이스라인 측정 확인" if ok else "베이스라인 미완성")
sys.exit(0 if ok else 1)

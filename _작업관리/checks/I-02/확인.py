# -*- coding: utf-8 -*-
"""I-02 판정: post-process 동작 유지 + 분리 측정 + 전후 보고서.

perf-baseline(전후 chunk-max)은 주 에이전트가 따로 돌리고 보고서를 채운다.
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


r = run(["npm.cmd", "test", "--", "src/markdown/post-process.test.ts"])
check("post-process 시험 종료 코드 0", r.returncode == 0, (r.stdout + r.stderr).strip().splitlines()[-1] if (r.stdout + r.stderr).strip() else "")

r = run(["npm.cmd", "test", "--", "src/markdown/perf-breakdown.test.ts"])
check("분리 측정 시험 종료 코드 0", r.returncode == 0, (r.stdout + r.stderr).strip().splitlines()[-1] if (r.stdout + r.stderr).strip() else "")

breakdown = root / "_작업관리/scratch/I-02/breakdown.jsonl"
check("분리 측정 결과 파일이 있다", breakdown.exists())
if breakdown.exists():
    lines = [json.loads(l) for l in breakdown.read_text(encoding="utf-8").splitlines() if l.strip()]
    check("분리 측정 결과가 있다", len(lines) >= 1)
    if lines:
        medians = lines[-1].get("mediansMs", {})
        check("postProcess 단계 수치가 있다", isinstance(medians.get("postProcess"), (int, float)) and medians["postProcess"] > 0, str(medians))
        check("sanitize·innerHTML 단계 수치도 있다", all(isinstance(medians.get(k), (int, float)) for k in ("sanitize", "innerHTML")), str(medians))

report = root / "_작업관리/reports/I-02/최적화.md"
check("최적화 보고서가 있다", report.exists())
if report.exists():
    text = report.read_text(encoding="utf-8")
    check("보고서에 전·후 수치 비교", "전" in text and "후" in text and "postProcess" in text and "chunk-max" in text)
    check("보고서에 sanitize 건드리지 않음을 적었다", "sanitize" in text and ("건드리지" in text or "우회" in text))

src = root / "src/markdown/post-process.ts"
check("postProcessSection이 스냅샷 한 번으로 순회한다", "querySelectorAll('table, pre, img')" in src.read_text(encoding="utf-8"))

print("결론:", "최적화 확인" if ok else "최적화 미완성")
sys.exit(0 if ok else 1)

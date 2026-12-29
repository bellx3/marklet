# -*- coding: utf-8 -*-
"""I-03 판정: 사용자가 정한 네 가지가 순서대로 후속 과제로 옮겨졌는가."""
import pathlib
import sys

root = pathlib.Path(".")
ok = True


def check(name, cond, detail=""):
    global ok
    print(("PASS" if cond else "FAIL"), name, detail)
    if not cond:
        ok = False


contract = root / "_작업관리/tasks/I-03_개선_기능_범위_확정.md"
text = contract.read_text(encoding="utf-8")
check("계약에 네 가지 범위가 있다", all(k in text for k in ("가로 자동 스크롤", "검색·목차", "줄간격", "블록 복사")))
check("계약에 읽기 흐름 우선이 있다", "읽기 흐름 먼저" in text or "읽기 흐름 우선" in text)
check("계약이 비어 있지 않다", "- 목표(한 문장):" in text and len(text) > 800)

plan = root / "_작업관리/docs/작업분할.md"
plan_text = plan.read_text(encoding="utf-8")
ids = ["I-04", "I-05", "I-06", "I-07"]
positions = [plan_text.find(f"- {i} ·") for i in ids]
check("작업분할에 I-04~I-07이 있다", all(p >= 0 for p in positions), str(positions))
check("I-04~I-07이 순서대로 있다", positions == sorted(positions) and len(set(positions)) == 4)
check("선행이 체인으로 이어진다", "I-04 · 내장 뷰어 가로 자동 스크롤 · I-03" in plan_text and "I-05 · 검색·목차 감사·수정 · I-04" in plan_text and "I-06 · 웹 줄간격 설정 · I-05" in plan_text and "I-07 · 내장 뷰어 블록 복사 · I-06" in plan_text)

report = root / "_작업관리/reports/I-03/범위.md"
check("범위 보고서가 있다", report.exists())
if report.exists():
    rtext = report.read_text(encoding="utf-8")
    check("보고서에 현재 상태·범위·범위 밖이 있다", all(k in rtext for k in ("현재 상태", "범위:", "범위 밖")))
    check("보고서에 네 가지가 모두 있다", all(k in rtext for k in ("I-04", "I-05", "I-06", "I-07")))

decisions = root / "_작업관리/docs/결정기록.md"
check("결정기록에 순서 결정이 있다", "I-04~I-07" in decisions.read_text(encoding="utf-8"))

print("결론:", "범위 확정 확인" if ok else "범위 미확정")
sys.exit(0 if ok else 1)

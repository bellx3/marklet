# -*- coding: utf-8 -*-
"""과제 하나에 든 에이전트 토큰과 활동 시간을 Claude Code 대화 기록에서 잰다(실측 기록용, 읽기만 한다).

  python -X utf8 _작업관리/tools/토큰집계.py --부터 "2026-12-12 09:00" [--까지 "2026-12-12 18:00"]
         [--폴더 <작업 폴더, 기본 이 프로젝트 폴더>] [--세션 <세션 id 앞부분>] [--에이전트 <서브에이전트 id 앞부분>(여러 번 가능)] [--자세히] [--json]

- 읽는 곳: ~/.claude/projects/*/ 아래 *.jsonl(주 대화)과 */subagents/*.jsonl(서브에이전트)
- 거르는 법: 기록 시각이 구간 안이고, 작업 폴더(cwd)가 --폴더 아래이거나 --세션 에 속한 응답만 센다
- 같은 요청(requestId)이 여러 줄로 남으므로 한 번만 센다
- 활동 시간: 응답 시각을 늘어놓고 10분 넘는 빈틈은 뺀 합(사람이 생각하거나 자리를 비운 시간 제외)
- 마지막 줄 두 개를 계약 결과의 '실제 시간:'·'토큰:'에 그대로 옮긴다(--json 이면 그 뒤에 {"시간": 시간(소수), "토큰": 전체, "요청": 개수} 한 줄이 더 붙는다. 과제.py 실측 이 쓴다)
대화 기록은 설정 cleanupPeriodDays(기본 30일, 줄였다면 그 날수) 뒤 지워지므로 과제가 끝난 날 잰다.
"""
키트판 = "2026-12-25"
import argparse, json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent   # 프로젝트 루트(<루트>/_작업관리/tools/토큰집계.py). 대화 기록은 이 폴더로 찾는다
PROJECTS = Path.home() / ".claude" / "projects"
GAP = 600  # 초


def local(s):
    return datetime.strptime(s, "%Y-%m-%d %H:%M").astimezone(timezone.utc)


def norm(p):
    return str(p).replace("\\", "/").rstrip("/").lower()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--부터", required=True)
    ap.add_argument("--까지")
    ap.add_argument("--폴더", default=str(ROOT))
    ap.add_argument("--세션", default="")
    ap.add_argument("--에이전트", action="append", default=[], help="서브에이전트 id 앞부분(그 에이전트 기록만 센다, 폴더 조건 무시, 여러 번 쓰면 모두)")
    ap.add_argument("--json", action="store_true", help="마지막에 {시간, 토큰, 요청} JSON 한 줄을 더 낸다")
    ap.add_argument("--자세히", action="store_true")
    a = ap.parse_args()
    t0 = local(a.부터)
    t1 = local(a.까지) if a.까지 else datetime.now(timezone.utc)
    folder = norm(a.폴더)

    seen, times = set(), []
    tot = defaultdict(int)
    by = defaultdict(lambda: defaultdict(int))  # (역할, 모델) → 항목
    files = 0
    for f in PROJECTS.glob("**/*.jsonl"):
        try:
            if datetime.fromtimestamp(f.stat().st_mtime, timezone.utc) < t0:
                continue
        except OSError:
            continue
        files += 1
        with open(f, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if '"usage"' not in line:
                    continue
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                if d.get("type") != "assistant":
                    continue
                u = (d.get("message") or {}).get("usage") or {}
                ts = d.get("timestamp")
                if not u or not ts:
                    continue
                t = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                if not (t0 <= t <= t1):
                    continue
                cwd = norm(d.get("cwd", ""))
                in_folder = cwd == folder or cwd.startswith(folder + "/")
                in_session = a.세션 and str(d.get("sessionId", "")).startswith(a.세션)
                if a.에이전트:
                    if not str(d.get("agentId", "")).startswith(tuple(a.에이전트)):
                        continue
                elif not (in_folder or in_session):
                    continue
                key = d.get("requestId") or (d.get("message") or {}).get("id") or d.get("uuid")
                if key in seen:
                    continue
                seen.add(key)
                times.append(t.timestamp())
                role = "서브" if d.get("isSidechain") or d.get("agentId") else "메인"
                model = (d.get("message") or {}).get("model", "?").replace("claude-", "")
                for k, name in (("input_tokens", "입력"), ("cache_creation_input_tokens", "캐시쓰기"),
                                ("cache_read_input_tokens", "캐시읽기"), ("output_tokens", "출력")):
                    v = int(u.get(k) or 0)
                    tot[name] += v
                    by[(role, model)][name] += v
                by[(role, model)]["요청"] += 1

    times.sort()
    active = sum(min(b - a_, GAP) for a_, b in zip(times, times[1:]) if b - a_ <= GAP)
    total = sum(tot.values())
    if a.자세히:
        print(f"구간 {t0.astimezone():%Y-%m-%d %H:%M} ~ {t1.astimezone():%Y-%m-%d %H:%M}, 폴더 {a.폴더}"
              + (f", 세션 {a.세션}" if a.세션 else "") + f", 훑은 파일 {files}개, 요청 {len(seen)}개")
        for (role, model), v in sorted(by.items()):
            s = sum(v[x] for x in ("입력", "캐시쓰기", "캐시읽기", "출력"))
            print(f"  {role} {model}: 요청 {v['요청']}, 전체 {s:,} (입력 {v['입력']:,} · 캐시쓰기 {v['캐시쓰기']:,} · "
                  f"캐시읽기 {v['캐시읽기']:,} · 출력 {v['출력']:,})")
    parts = "; ".join(f"{r} {m} {sum(v[x] for x in ('입력','캐시쓰기','캐시읽기','출력')):,}" for (r, m), v in sorted(by.items()))
    print(f"실제 시간: 활동 {active/3600:.1f}시간(10분 넘는 빈틈 제외, 요청 {len(seen)}개)")
    print(f"토큰: 전체 {total:,} (출력 {tot['출력']:,} · 캐시읽기 {tot['캐시읽기']:,} · 캐시쓰기 {tot['캐시쓰기']:,} · 입력 {tot['입력']:,}"
          + (f"; {parts}" if parts else "") + ")")
    if a.json:
        print(json.dumps({"시간": round(active / 3600, 4), "토큰": total, "요청": len(seen)}, ensure_ascii=False))


if __name__ == "__main__":
    main()

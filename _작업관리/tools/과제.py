# -*- coding: utf-8 -*-
"""과제 조작 명령: 작업분할·계약·PROGRESS·결정기록을 한 번에 맞게 고친다(손 편집도 그대로 된다). 표준 라이브러리만.

  python -X utf8 _작업관리/tools/과제.py 이어                         # 새 세션 첫 명령: 지금 상태를 짧게(진행 중, 결정 대기, 시작 가능, 최근)
  python -X utf8 _작업관리/tools/과제.py 시작 T1-02                   # 계약 없으면 양식으로 만들고 상태 '진행' 세 곳 + 시작 시각, 판정 있으면 지문 저장
  python -X utf8 _작업관리/tools/과제.py 브리프 T1-02                 # 계약에서 서브에이전트 브리프를 만들어 _작업관리/reports/T1-02/브리프.md 에 두고 보인다
  python -X utf8 _작업관리/tools/과제.py 끝 T1-02 합격 [--에이전트 <id>] [--세션 <id>] [--한줄 "결론 한 줄"] [--시도 N] [--사람 N] [--커밋안함]
                                                           # 지문 대조, 판정 재실행(_작업관리/checks/<번호>/ 의 확인.py|.mjs·판정.py|.mjs 모두. 불통과이거나
                                                           # 실행할 이름이 없거나 계약·영수증이 부풀었으면 합격 거부),
                                                           # 판정의 자리는 checks/<번호>/자리.json({"코어": 8, "gpu": true, "조용히": true, "창": true, "분": 12} 또는
                                                           # {"자리": "스스로"}: 감싸지 않음), 걸릴 시간은 계약 '판정 시간', 없으면 앞 실행의 두 배,
                                                           # 고친 .py 에서 사라진 함수를 다른 과제의 판정이 부르면 알리기만 하고(막지 않음),
                                                           # 토큰집계, 계약 결과·작업분할·PROGRESS(진행 중, 지금까지 한 것 맨 위).
                                                           # CLAUDE.md 에 '로컬 커밋은 허락됨' 이 있으면 합격을 저장.py 로 커밋(설정 '저장도구'). 키트 등록.json(설정 '등록')에 있는 루트에서만
  python -X utf8 _작업관리/tools/과제.py 커밋 T1-02                  # 끝난 뒤 채운 손 칸을 '<번호> 기록' 으로 커밋. 끝 의 커밋이 안 됐으면 그 합격 커밋을 다시
  python -X utf8 _작업관리/tools/과제.py 재현 T1-02                  # 판정을 다시 돌려 앞 판정.json 의 통과 값과 견준다. reports/<번호>/ 는 앞과 같게 되돌린다.
                                                           # 다르면 합격 커밋을 scratch/_재현 에 꺼내 다시 돌린다(종료 0 같음, 1 다름, 2 못 함, 3 그 뒤 바뀜)
  python -X utf8 _작업관리/tools/과제.py 재현 T1-02 --커밋에서      # 지금 코드는 돌리지 않고 합격 커밋에서만 본다(0 같음, 1 다름, 2 못 함)
  python -X utf8 _작업관리/tools/과제.py 다시 T1-02 "까닭"           # 합격·불합격·보류로 닫은 과제를 진행으로 되돌린다(작업분할·계약·PROGRESS, 판정 지문 새로 저장)
  python -X utf8 _작업관리/tools/과제.py 실측 T1-02 [--미리보기]     # 설정 '이벤트로그' 에서 계약 시작~끝 사이에 시작한 직원 실행을 찾아 토큰집계로 시간·토큰을 재고(마지막 줄 JSON {에이전트, 시간, 토큰}),
                                                           # --미리보기 가 없으면 계약 결과 '실제 시간'·'토큰' 에 쓴다. 끝 은 --에이전트·--세션 없이 설정 '이벤트로그' 가 있으면 이것을 쓴다
  python -X utf8 _작업관리/tools/과제.py 결정 "무엇을 하기로" --이유 "왜" [--누가 사용자] [--대기]   # 결정기록에 다음 번호로 한 줄
  python -X utf8 _작업관리/tools/과제.py 확정 D-012 [--결정 "고친 결정 문장"] [--누가 사용자]       # '결정 대기' 를 지운다
  python -X utf8 _작업관리/tools/과제.py 정리 [--남길 15]             # PROGRESS '지금까지 한 것' 의 옛 줄을 _작업관리/docs/이력.md 로 옮긴다
  python -X utf8 _작업관리/tools/과제.py 승인                          # 허락 대기(_작업관리/docs/승인목록.md). 대기 줄이 막는 과제는 시작되지 않는다
  python -X utf8 _작업관리/tools/과제.py 승인 더하기 "<무엇>" --과제 T1-02,T1-03 --종류 설치 --추천 "…" --안하면 "…" [--누가 사용자|총괄|바깥]
  python -X utf8 _작업관리/tools/과제.py 승인 모으기                   # 열린 과제 계약의 내려받기·설치, 허락·정할 것을 표에 올린다
  python -X utf8 _작업관리/tools/과제.py 승인 답 A-01,A-02|전부 허락|거절|할때확인|추천대로 ["한 말"] [--고침] [--누가 총괄]   # 전부 는 답하는 사람의 줄만(기본 사용자)
공통: --루트 <폴더>(기본: 이 파일의 위 폴더). 고친 뒤 현황판 점검을 돌려 어긋남 수를 보인다.
파일마다 원래 줄바꿈(CRLF/LF)과 BOM 을 지킨다.
"""
import argparse, ast, contextlib, hashlib, json, math, os, re, shutil, signal, stat, subprocess, sys, tarfile, tempfile, threading, time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import 현황판 as H   # --루트 는 현황판이 sys.argv 에서 읽는다

키트판 = H.키트판
ROOT, W = H.ROOT, H.W   # ROOT: 프로젝트 루트(판정·명령은 여기서 돈다), W: 키트 묶음 폴더
TOOLS = Path(__file__).resolve().parent
NOW = datetime.now()


# ---------- 줄바꿈·BOM 을 지키는 읽기·쓰기 ----------
class Doc:
    def __init__(self, p):
        self.p = Path(p)
        raw = self.p.read_bytes() if self.p.exists() else b""
        self.bom = raw.startswith(b"\xef\xbb\xbf")
        t = raw.decode("utf-8-sig")
        self.nl = "\r\n" if "\r\n" in t else "\n"
        self.lines = t.replace("\r\n", "\n").split("\n")

    def save(self):
        t = self.nl.join(self.lines)
        self.p.parent.mkdir(parents=True, exist_ok=True)
        self.p.write_bytes((b"\xef\xbb\xbf" if self.bom else b"") + t.encode("utf-8"))

    def find(self, rx, start=0, end=None):
        for i in range(start, len(self.lines) if end is None else end):
            if re.match(rx, self.lines[i]):
                return i
        return None

    def section(self, title):
        """'## title' 절의 (본문 첫 줄, 끝 줄 다음) 범위."""
        s = self.find(rf"## {re.escape(title)}\s*(\(.*\))?\s*$")   # '## 결과(끝낼 때 채움)' 도
        if s is None:
            return None, None
        e = self.find(r"## ", s + 1)
        return s + 1, (len(self.lines) if e is None else e)


def die(msg):
    print("멈춤:", msg)
    sys.exit(1)


def stamp():
    return NOW.strftime("%Y-%m-%d %H:%M")


# ---------- 찾기 ----------
def task(tid):
    phases, tasks, _ = H.parse_plan()
    t = next((x for x in tasks if x["id"] == tid), None)
    if not t:
        die(f"{tid} 가 _작업관리/docs/작업분할.md 에 없다")
    return t, tasks


def contract_path(tid):
    hit = [p for p in (W / "tasks").glob(f"{tid}_*.md")] + [p for p in (W / "tasks").glob(f"{tid}.md")]
    return hit[0] if hit else None


def short(name):
    s = re.sub(r"[`*()\[\]{}<>:\"/\\|?,.·~]", " ", name)
    s = re.sub(r"\s+", "_", s.strip())
    return s[:30].rstrip("_") or "과제"


# ---------- 고치기 ----------
def set_plan_status(tid, status):
    d = Doc(W / "docs" / "작업분할.md")
    i = d.find(rf"- {re.escape(tid)} · ")
    parts = d.lines[i].split(" · ")
    hi = next((k for k, x in enumerate(parts) if re.fullmatch(r"[\d.]+시간(\(.*\))?", x.strip())), None)
    if hi is None or hi + 1 >= len(parts):
        die(f"작업분할 {i + 1}줄의 시간·상태 칸을 못 찾았다: {d.lines[i]}")
    old = parts[hi + 1].strip()
    parts[hi + 1] = status
    d.lines[i] = " · ".join(parts)
    d.save()
    return old


def set_result(cp, values, after="시작"):
    """계약 '## 결과' 절의 '- 키:' 줄을 고친다. 없으면 after 줄 뒤(없으면 절 끝)에 넣는다."""
    d = Doc(cp)
    s, e = d.section("결과")
    if s is None:
        d.lines += ["", "## 결과", ""]
        s, e = d.section("결과")
    for k, v in values.items():
        i = d.find(rf"- {re.escape(k)}:", s, e)
        if i is not None:
            d.lines[i] = f"- {k}: {v}"
        else:
            j = d.find(rf"- {re.escape(after)}:", s, e)
            at = (j + 1) if j is not None else e
            while j is None and at > s and not d.lines[at - 1].strip():
                at -= 1
            d.lines.insert(at, f"- {k}: {v}")
            e += 1
            after = k          # 다음 빠진 칸은 이 칸 뒤에(순서 유지)
    d.save()


def get_result(cp, k):
    d = Doc(cp)
    s, e = d.section("결과")
    i = d.find(rf"- {re.escape(k)}:", s or 0, e)
    return d.lines[i].split(":", 1)[1].strip() if i is not None else ""


def get_contract(cp, k):
    d = Doc(cp)
    s, e = d.section("계약")
    i = d.find(rf"- {re.escape(k)}", s or 0, e)
    return H.value_at(d.lines[:e], i) if i is not None else ""


def set_head(key, value):
    d = Doc(W / "PROGRESS.md")
    i = d.find(rf"- {re.escape(key)}:")
    if i is None:
        j = d.find(r"## ")
        d.lines.insert(j - 1 if j else len(d.lines), f"- {key}: {value}")
    else:
        d.lines[i] = f"- {key}: {value}"
    d.save()


def running_set(add=None, remove=None):
    head, _ = H.parse_progress()
    cur = head.get("진행 중", "")
    items = [] if cur in ("", "없음") else [x.strip() for x in re.split(r",\s*", cur) if x.strip()]
    if remove:
        items = [x for x in items if not x.startswith(remove)]
    if add and not any(x.startswith(add.split("(")[0]) for x in items):
        items.append(add)
    set_head("진행 중", ", ".join(items) or "없음")
    set_head("갱신", NOW.strftime("%Y-%m-%d"))


def add_history(line):
    d = Doc(W / "PROGRESS.md")
    s, e = d.section("지금까지 한 것")
    if s is None:
        d.lines += ["", "## 지금까지 한 것", ""]
        s, e = d.section("지금까지 한 것")
    at = s
    while at < e and not d.lines[at].strip():
        at += 1
    d.lines.insert(at, f"- {line}")
    d.save()


def run_tool(name, *args):
    args = list(args) + (["--폴더", str(ROOT)] if name == "토큰집계.py" else ["--루트", str(ROOT)])
    r = subprocess.run([sys.executable, "-X", "utf8", str(TOOLS / name), *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", cwd=ROOT)
    return r.returncode, (r.stdout + r.stderr).strip()


def report_checks():
    phases, tasks, _ = H.parse_plan()
    con, rec = H.contracts(), H.receipts()
    head, sec = H.parse_progress()
    for t in tasks:
        t["prereq"] = H.expand_pre(t, tasks)
    issues = H.checks(tasks, con, rec, head)
    warns = H.cautions(head, sec, H.parse_decisions())
    print(f"점검: 어긋남 {len(issues)}건, 주의 {len(warns)}건")
    for x in issues:
        print("  -", x)
    for x in warns:
        print("  주의:", x)
    return issues


# ---------- 명령 ----------
def cmd_resume(a):
    phases, tasks, _ = H.parse_plan()
    con = H.contracts()
    head, sec = H.parse_progress()
    decs = H.parse_decisions()
    st = {t["id"]: t["status"] for t in tasks}
    for t in tasks:
        t["prereq"] = H.expand_pre(t, tasks)
        t["waiting"] = [p for p in t["prereq"] if st.get(p) not in H.DONE | H.SKIP]
    live = [t for t in tasks if t["status"] not in H.SKIP]
    tot = sum(t["hours"] for t in live) or 1
    done = sum(t["hours"] for t in live if t["status"] in H.DONE)
    print(f"# {H.CFG['제목']} — 이어하기 ({stamp()}, 키트판 {키트판})")
    print(f"진척 {done / tot * 100:.0f}% ({done:g}/{tot:g}시간), 과제 {len(tasks)}개: "
          + ", ".join(f"{s} {sum(1 for t in tasks if t['status'] == s)}" for s in H.ORDER if any(t['status'] == s for t in tasks)))
    for k in ("상태", "다음 행동", "막힌 것", "사람이 할 일(모아서 요청)"):
        if head.get(k, "") not in ("", "없음"):
            print(f"- {k}: {head[k]}")
    print("\n## 진행 중")
    run = [t for t in tasks if t["status"] == "진행"]
    for t in run:
        c = con.get(t["id"])
        print(f"- {t['id']} {t['name']} (시작 {c['start'] if c else '?'}) 계약 {c['path'].relative_to(ROOT).as_posix() if c else '없음'}")
        print(f"  기준: {t['goal']}")
        if c:
            for k in ("쓰기 허용 경로", "시간 한도", "멈출 조건"):
                v = get_contract(c["path"], k)
                if v:
                    print(f"  {k}: " + re.sub(r"\s*\n\s*", " ", v))
    if not run:
        print("- 없음")
    print("\n## 결정 대기")
    새로_답한()
    waiting = [r for r in H.승인목록() if r["wait"]]
    blocked = sorted({x for r in waiting for x in r["block"] if x in st and st[x] not in H.DONE | H.SKIP})
    if waiting:
        print(f"- 허락 대기 {len(waiting)}건({누구몫(waiting)} · 막힌 과제: {', '.join(blocked) or '없음'}) — 과제.py 승인")
    pend = [d for d in decs if d["pending"]]
    for d in pend:
        print(f"- {d['id']} {d['what']} ({d['why']})")
    if head.get("사용자 결정 대기", "") not in ("", "없음"):
        print(f"- PROGRESS: {head['사용자 결정 대기']}")
    if not waiting and not pend and head.get("사용자 결정 대기", "") in ("", "없음"):
        print("- 없음")
    print("\n## 지금 시작할 수 있는 과제(작업분할 순서)")
    ready = [t for t in tasks if t["status"] == "대기" and not t["waiting"] and t["id"] not in blocked]
    for t in ready[:a.개수]:
        print(f"- {t['id']} {t['name']} · {t['hours']:g}시간 · {t['goal'][:80]}")
    if len(ready) > a.개수:
        print(f"- 외 {len(ready) - a.개수}개")
    held = [t for t in tasks if t["status"] in ("보류", "불합격")]
    if held:
        print("\n## 보류·불합격(다시 볼 것)")
        for t in held[:a.개수]:
            print(f"- {t['id']} {t['status']} {t['name']}")
    print("\n## 최근 한 것")
    for d_, x in H.history()[:a.개수]:
        print(f"- {(d_ + ' ') if d_ else ''}{x[:160]}{'…' if len(x) > 160 else ''}")
    print()
    report_checks()


def cmd_start(a):
    if why := 멈춤_까닭():
        die(why)
    t, _ = task(a.번호)
    if t["status"] == "진행":
        die(f"{a.번호} 는 이미 진행 중이다")
    if t["status"] in ("합격", "대체"):
        die(f"{a.번호} 는 '{t['status']}' 다. 다시 하려면 작업분할 상태를 먼저 고친다")
    phases, tasks, _ = H.parse_plan()
    st = {x["id"]: x["status"] for x in tasks}
    waits = [p for p in H.expand_pre(t, tasks) if st.get(p) not in H.DONE | H.SKIP]
    if waits and not a.강제:
        die(f"선행이 안 끝났다: {', '.join(waits)} (그래도 하려면 --강제)")
    same = [x["id"] for x in tasks if x["phase"] == t["phase"] and x["status"] == "진행" and x["id"] not in H.FREE]
    if same and t["id"] not in H.FREE and not a.강제:
        die(f"같은 단계에 진행 과제가 있다: {', '.join(same)} (단계·트랙마다 하나. 함께 돌려도 되면 현황판설정.json 동시허용, 아니면 --강제)")
    새로_답한()
    mine = [r for r in H.승인목록() if a.번호 in r["block"]]
    held = [f"{r['id']} {r['what']}" for r in mine if r["wait"]]
    if held and not a.강제:
        die(f"허락 대기가 {a.번호} 를 막는다: {' / '.join(held)} (과제.py 승인 답 …, 그래도 하려면 --강제)")
    if held:
        print(f"주의: --강제 로 허락 대기를 지나간다: {' / '.join(held)}")
    for r in mine:
        if r["갈래"] == "거절":
            print(f"거절된 것 {r['id']} {r['what']} — 하지 않는다. 안 하면: {r['no'] or '(안 적힘)'}")
        elif r["갈래"] == "허락" and "할 때 확인" in r["ans"]:
            print(f"할 때 확인 {r['id']} {r['what']} — 하기 직전에 다시 묻는다")
    cp = contract_path(a.번호)
    if not cp:
        tpl = Doc(W / "docs" / "과제계약_양식.md")
        if not tpl.lines or tpl.lines == [""]:
            die("_작업관리/docs/과제계약_양식.md 가 없다")
        s = tpl.find(r"## 계약")
        body = tpl.lines[s:] if s is not None else tpl.lines
        fill = {"번호·이름": f"{t['id']} · {t['name']}", "단계": t["phase"], "선행 과제": t["pre"] or "없음",
                "합격 기준(확인 가능한 문장으로)": t["goal"]}
        out = []
        for ln in body:
            m = re.match(r"- ([^:]+):(.*)$", ln)
            if m and m.group(1) in fill:
                ln = f"- {m.group(1)}: {fill[m.group(1)]}"
            out.append(ln)
        cp = W / "tasks" / f"{t['id']}_{short(t['name'])}.md"
        d = Doc(cp)
        d.nl = tpl.nl
        d.lines = [f"# {t['id']} {t['name']}", "", *out]
        d.save()
        print(f"계약 만듦: {cp.relative_to(ROOT).as_posix()} — 쓰기 허용 경로·판정 이름·시간 한도·멈출 조건을 채운다")
    set_result(cp, {"상태": "진행", "시작": stamp()}, after="상태")
    old = set_plan_status(t["id"], "진행")
    running_set(add=f"{t['id']}({stamp()})")
    print(f"{t['id']}: 작업분할 {old} → 진행, 계약 상태·시작 {stamp()}, PROGRESS 진행 중")
    chk = W / "checks" / t["id"]
    if chk.exists() and any(chk.iterdir()):
        rc, out = run_tool("지문.py", "저장", t["id"])
        print("지문:", out)
    else:
        print(f"판정 없음: _작업관리/checks/{t['id']}/ 에 판정을 쓰고 한 번 돌려 실패를 본 뒤 python -X utf8 _작업관리/tools/지문.py 저장 {t['id']}")
    if why := 재는_까닭():
        print(f"확인: {why.splitlines()[-1]} — 끝날 때까지 시험·판정도 자리.py 돌리기 로만 돌린다")
    print(f"다음: python -X utf8 _작업관리/tools/과제.py 브리프 {t['id']}")
    report_checks()


# ---------- 판정(끝·재현이 함께 쓴다) ----------
판정이름 = ("확인.py", "확인.mjs", "판정.py", "판정.mjs")


def 판정_목록(tid):
    """(실행할 판정, checks/<번호>/ 의 파일 전부)."""
    d = W / "checks" / tid
    files = sorted(p.relative_to(d).as_posix() for p in d.rglob("*") if p.is_file() and "__pycache__" not in p.parts) if d.is_dir() else []
    return [d / n for n in 판정이름 if (d / n).is_file()], files


def 풀어읽기(b):
    """줄마다 utf-8, 안 되면 cp949(윈도 파이썬·명령이 파이프에 내는 글)."""
    def one(x):
        for enc in ("utf-8", "cp949"):
            try:
                return x.decode(enc)
            except UnicodeDecodeError:
                pass
        return x.decode("utf-8", "replace")
    return "\n".join(one(x.rstrip(b"\r")) for x in b.split(b"\n")).lstrip("\ufeff")


자리기본 = "E:/1_업무/agent_room/_skill/자리.py"
자리기다림 = 5          # 분. 판정이 자리를 기다리는 한도


def 자리도구():
    """무거운 일의 자리와 모두 멈춤을 맡는 자리.py. 없는 PC 면 None(자리 없이 돈다)."""
    p = ROOT / (H.CFG.get("자리도구") or 자리기본)
    return p if p.is_file() else None


def 멈춤_까닭():
    tool = 자리도구()
    if not tool:
        return ""
    try:
        r = subprocess.run([sys.executable, "-X", "utf8", str(tool), "확인", "--누가", ROOT.name], stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as e:
        return f"자리.py 확인 이 안 된다: {e}"
    return 풀어읽기(r.stderr or r.stdout).strip() + " — 풀릴 때까지 새로 시작하지 않는다" if r.returncode == 75 else ""


def 재는_까닭():
    """누가 재는 중이면(조용한 자리) 그 말. 없거나 자리.py 가 이 명령을 모르면 ''."""
    tool = 자리도구()
    if not tool:
        return ""
    try:
        r = subprocess.run([sys.executable, "-X", "utf8", str(tool), "조용", "--누가", ROOT.name], stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    say = 풀어읽기(r.stderr or r.stdout).strip()
    return say if r.returncode == 1 and "재는 중" in say else ""


def 적은_자리(judge):
    """판정 옆의 자리.json. 없으면 {}. 모르는 칸이나 틀린 값이면 OSError(짐작으로 돌리지 않는다)."""
    p = judge.parent / "자리.json"
    if not p.is_file():
        return {}
    수 = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
    맞나 = {"코어": lambda v: 수(v) and v == int(v) and v >= 1, "분": lambda v: 수(v) and v > 0, "자리": lambda v: v == "스스로",
          **dict.fromkeys(("gpu", "조용히", "창"), lambda v: isinstance(v, bool))}
    try:
        d = json.loads(p.read_text(encoding="utf-8-sig"))
    except ValueError as e:
        raise OSError(f"{p.as_posix()} 를 못 읽었다: {e}")
    if not isinstance(d, dict):
        raise OSError(f"{p.as_posix()} 는 {{…}} 꼴이어야 한다")
    for k, v in d.items():
        if k not in 맞나 or not 맞나[k](v):
            raise OSError(f"{p.as_posix()} 의 '{k}': {json.dumps(v, ensure_ascii=False)} 를 모른다(쓸 수 있는 것: 코어·분은 수, gpu·조용히·창은 true/false, 자리는 \"스스로\")")
    return d


def 앞_시간들():
    """판정마다 앞 실행에 걸린 초. 자리를 기다린 시간은 안 든다."""
    try:
        d = json.loads((W / "scratch" / "판정시간.json").read_text(encoding="utf-8"))
        return {k: v for k, v in d.items() if isinstance(v, (int, float)) and v >= 0}
    except (OSError, ValueError, AttributeError):
        return {}


def 시간_적기(key, secs):
    p = W / "scratch" / "판정시간.json"
    with contextlib.suppress(OSError):   # 못 적어도 판정은 끝났다
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_name(f"판정시간.{os.getpid()}.새")
        tmp.write_text(json.dumps({**앞_시간들(), key: round(secs, 1)}, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, p)


def 걸릴_분(judge, root, 자리):
    """자리.json 의 분, 계약 '판정 시간', 앞 실행의 두 배(적어도 2분) 차례. 모르면 None(자리.py 의 기본)."""
    if "분" in 자리:
        return 자리["분"]
    tid = judge.parent.name
    cp = next(iter(sorted((root / W.relative_to(ROOT) / "tasks").glob(f"{tid}_*.md"))), None)
    적은 = get_contract_loose(cp, "판정 시간").strip() if cp else ""
    m = re.match(r"(\d+(?:\.\d+)?)\s*(시간|분)", 적은)
    if m and float(m[1]) > 0:
        return float(m[1]) * (60 if m[2] == "시간" else 1)
    if 적은:
        print(f"확인: 계약의 판정 시간 '{적은[:40]}' 을 못 읽었다('3분'·'1.5시간' 꼴)")
    앞 = 앞_시간들().get(f"{tid}/{judge.name}")
    return None if 앞 is None else max(2, math.ceil(앞 * 2 / 60))


# 자리를 얻은 뒤의 시간만 재게, 자리 안에서 명령을 감싼다
시계 = "import subprocess, sys, time; t = time.monotonic(); c = subprocess.run(sys.argv[2:]).returncode; open(sys.argv[1], 'w').write(str(time.monotonic() - t)); sys.exit(c)"


def 판정_돌린다(judge, env=None, root=None):
    """자리.py 가 있으면 자리를 얻어 돌린다(코어는 자리.json, 없으면 설정 '판정코어', 기본 2). 멈춤이거나 자리가 없으면 OSError."""
    root = root or ROOT
    자리 = 적은_자리(judge)
    cmd = [sys.executable, "-X", "utf8", str(judge)] if judge.suffix == ".py" else ["node", str(judge)]
    tool, n, m = 자리도구(), str(int(자리.get("코어") or H.CFG.get("판정코어") or 2)), 걸릴_분(judge, root, 자리)
    스스로 = tool and "자리" in 자리
    if 스스로:
        if why := 멈춤_까닭():
            raise OSError(why)
        env, tool = {k: v for k, v in (env or os.environ).items() if k != "자리_안"}, None
    t0 = time.monotonic()
    잰 = Path(tempfile.mkdtemp(prefix="판정시간_")) / "초.txt"
    if tool:
        cmd = [sys.executable, "-X", "utf8", "-c", 시계, str(잰), *cmd]
        더 = [f"--{k}" for k in ("gpu", "조용히", "창") if 자리.get(k)] + (["--분", f"{m:g}"] if m else [])
        cmd = [sys.executable, "-X", "utf8", str(tool), "돌리기", "--누가", ROOT.name, "--무엇", f"판정 {judge.parent.name}", "--코어", n, *더, "--기다림", str(자리기다림), "--", *cmd]
        말 = " · ".join([f"코어 {n}개", *[k for k in ("gpu", "조용히", "창") if 자리.get(k)], *([f"{m:g}분"] if m else [])]) + f". 자리가 없으면 {자리기다림}분까지 기다린다"
    print(f"판정 재실행: {judge.relative_to(root).as_posix()} …" + (f"({말})" if tool else "(자리는 판정이 스스로 얻는다)" if 스스로 else ""), flush=True)
    # 파이프가 아니라 파일로 받는다: 판정이 남긴 자식 프로세스가 파이프를 잡고 있으면 끝나지 않는다
    with tempfile.TemporaryFile() as o, tempfile.TemporaryFile() as e:
        rc = subprocess.run(cmd, cwd=root, stdin=subprocess.DEVNULL, stdout=o, stderr=e, env=env).returncode
        with contextlib.suppress(OSError, ValueError):
            초 = float(잰.read_text()) if tool else time.monotonic() - t0
            시간_적기(f"{judge.parent.name}/{judge.name}", 초)
        shutil.rmtree(잰.parent, ignore_errors=True)
        o.seek(0)
        e.seek(0)
        out, err = 풀어읽기(o.read()).strip(), 풀어읽기(e.read()).strip()
    say = (err.splitlines() or [""])[-1]
    if tool and (rc == 75 and "멈춤" in say or rc == 1 and say.startswith("자리가 없다")):          # 판정이 떨어진 것이 아니라 못 돈 것이다
        raise OSError(say)
    last = re.sub(r"\x1b\[[0-9;]*m", "", ((out or err).splitlines() or [""])[-1]).strip()
    ok = rc == 0 and "불통과" not in last and (not last.startswith("판정:") or ("통과" in last and "실패" not in last))
    print(f"판정: 종료 코드 {rc}, 마지막 줄 '{last}' ({stamp()})", flush=True)
    return {"name": judge.name, "rc": rc, "last": last, "ok": ok, "tail": "\n".join((out + "\n" + err).strip().splitlines()[-15:])}


def 없는_스크립트(rp):
    """영수증이 가리키는 scratch 안의 스크립트 가운데 지금 없는 것."""
    rx = r"(?:[A-Za-z]:)?[^\s`'\"()<>\[\]|,*?;=:{}]*scratch[/\\][^\s`'\"()<>\[\]|,*?;:{}]*?\.(?:py|mjs|ps1|sh)(?![A-Za-z0-9_]|\.[A-Za-z0-9])"
    found = dict.fromkeys(x.replace("\\", "/") for x in re.findall(rx, 풀어읽기(rp.read_bytes())))
    return [x for x in found if not any((base / x).is_file() for base in (ROOT, W))]


# ---------- 재현: reports/<번호>/ 를 떠 두고 되돌린다 ----------
def 링크인가(p):   # 심볼릭 링크·정션. 안을 따라가면 폴더 밖을 지우게 된다
    try:
        os.readlink(p)
        return True
    except (OSError, ValueError):
        return False


def 훑기(top):
    files, dirs, links, todo = [], [], [], [top]
    while todo:
        with os.scandir(todo.pop()) as it:
            for x in it:
                rel = Path(x.path).relative_to(top).as_posix()
                if 링크인가(x.path):
                    links.append(rel)
                elif x.is_dir(follow_symlinks=False):
                    dirs.append(rel)
                    todo.append(x.path)
                else:
                    files.append(rel)
    return files, dirs, links


def 뜨기(top):
    s = {"있음": top.is_dir(), "자체링크": 링크인가(top), "파일": {}, "폴더": [], "링크": []}
    if s["있음"]:
        files, s["폴더"], s["링크"] = 훑기(top)
        for r in files:
            st = (top / r).stat()
            s["파일"][r] = ((top / r).read_bytes(), st.st_mtime_ns, stat.S_IMODE(st.st_mode))
    return s


def 지우기(p):
    if 링크인가(p):
        try:
            os.unlink(p)
        except OSError:
            os.rmdir(p)
    else:
        os.chmod(p, stat.S_IWRITE | stat.S_IREAD)
        os.unlink(p)


def 되돌리기(top, s):
    """top 을 뜬 때와 같게: 새것은 지우고 바뀌거나 없어진 파일은 다시 쓴다. 못 한 것의 목록을 돌려준다."""
    bad = []

    def 해(f, p, *x):
        try:
            f(p, *x)
        except OSError as e:
            bad.append(f"{p}: {e.strerror or e}")

    def 쓰기(p, b, mtime, mode):
        old = p.is_file()
        if old and p.stat().st_mtime_ns == mtime and p.read_bytes() == b:
            return
        if old:
            os.chmod(p, stat.S_IWRITE | stat.S_IREAD)
        with open(p, "r+b" if old else "wb") as f:   # 숨김 파일은 'wb' 로 못 연다
            f.write(b)
            f.truncate()
        os.utime(p, ns=(mtime, mtime))
        os.chmod(p, mode)

    if os.path.lexists(top) and ((링크인가(top) and not s["자체링크"]) or top.is_file()):
        해(지우기, top)
    if top.is_dir():
        files, dirs, links = 훑기(top)
        for r in [x for x in links if x not in s["링크"]] + [x for x in files if x not in s["파일"]]:
            해(지우기, top / r)
        for r in sorted((x for x in dirs if x not in s["폴더"]), key=len, reverse=True):
            해(os.rmdir, top / r)
    if not s["있음"]:
        if top.is_dir():
            해(os.rmdir, top)
        return bad
    for p in [top, *(top / r for r in sorted(s["폴더"], key=len))]:
        해(lambda x: x.mkdir(parents=True, exist_ok=True), p)
    for r, v in s["파일"].items():
        해(쓰기, top / r, *v)
    return bad


def 긴길(p):   # 윈도의 260자 넘는 길
    p = os.path.abspath(str(p))
    return p if os.name != "nt" or p.startswith("\\\\") else "\\\\?\\" + p


def 치우기(d):
    """d 를 통째로 지운다. 링크·정션은 따라가지 않는다. 못 지운 것은 남긴다."""
    if os.path.lexists(d):
        with contextlib.suppress(OSError):
            되돌리기(Path(긴길(d)), {"있음": False, "자체링크": False, "파일": {}, "폴더": [], "링크": []})


def 살아있나(pid):
    if pid <= 0:
        return False
    if os.name != "nt":   # 윈도의 os.kill(pid, 0) 은 그 프로세스를 끝낸다
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        except OSError:
            pass
        return True
    import ctypes
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.OpenProcess.restype = ctypes.c_void_p
    h = k.OpenProcess(0x1000, False, pid)
    if not h:
        return ctypes.get_last_error() == 5
    code = ctypes.c_ulong()
    k.GetExitCodeProcess(ctypes.c_void_p(h), ctypes.byref(code))
    k.CloseHandle(ctypes.c_void_p(h))
    return code.value == 259


def 보관함(tid):
    return W / "scratch" / "_재현" / tid


def 사본_저장(d, s):
    (d / "사본").mkdir()
    rows = []
    for i, (r, (b, mtime, mode)) in enumerate(s["파일"].items()):
        (d / "사본" / str(i)).write_bytes(b)
        rows.append([r, mtime, mode])
    (d / "목록.tmp").write_text(json.dumps({**s, "파일": rows}, ensure_ascii=False), encoding="utf-8")
    (d / "목록.tmp").replace(d / "목록.json")   # 이 파일이 있어야 다 뜬 사본이다


def 끊긴_재현(tid, code=1):
    """강제로 끝난 재현이 남긴 사본이 있으면 먼저 되돌린다. 아직 도는 재현이 있으면 멈춘다."""
    d = 보관함(tid)
    if not d.exists():
        return
    try:
        pid = int((d / "pid").read_text())
    except (OSError, ValueError):
        pid = 0
    where = d.relative_to(ROOT).as_posix()
    if 살아있나(pid):
        print(f"멈춤: {tid} 재현이 돌고 있다(pid {pid}). 끝난 뒤에 다시. 돌고 있지 않다면 {where} 를 확인한다")
        sys.exit(code)
    if (d / "목록.json").exists():
        try:
            s = json.loads((d / "목록.json").read_text(encoding="utf-8"))
            s["파일"] = {r: ((d / "사본" / str(i)).read_bytes(), m, mode) for i, (r, m, mode) in enumerate(s["파일"])}
            bad = 되돌리기(W / "reports" / tid, s)
        except (OSError, ValueError, KeyError) as e:
            bad = [str(e)]
        if bad:
            print(f"멈춤: 끊긴 재현의 사본을 되돌리지 못했다({where}): " + "; ".join(bad[:3]))
            sys.exit(code)
        print(f"확인: 앞 재현이 끊겨 _작업관리/reports/{tid}/ 를 그 재현 전으로 되돌렸다")
    치우기(d)


통과키 = ("통과", "합격", "ok", "pass")


def 통과값(x):
    """판정.json 에서 {항목 이름: 통과 값}. 근거 글·걸린 시간·수치는 보지 않는다."""
    out = {}

    def put(path, v):
        name = " > ".join(p for p in path if p != "항목") or "전체"
        k, n = name, 2
        while k in out:
            k, n = f"{name} #{n}", n + 1
        out[k] = v

    def walk(x, path):
        if isinstance(x, dict):
            for k, v in x.items():
                if k in 통과키 and not isinstance(v, (dict, list)):
                    put(path, v)
                else:
                    walk(v, path + (k,))
        elif isinstance(x, list):
            for i, v in enumerate(x, 1):
                label = next((v[k] for k in ("항목", "이름", "name") if isinstance(v, dict) and isinstance(v.get(k), str)), str(i))
                walk(v, path + (label,))
        elif isinstance(x, bool):
            put(path, x)

    walk(x, ())
    return out


def 견주기(old, new, ok):
    """(종료 코드, 낼 줄). old·new 는 통과값, new 가 None 이면 판정이 판정.json 을 새로 쓰지 않았다."""
    was = all(old.values())
    if new is None:
        note = "판정.json 을 새로 쓰지 않아 통과 여부로만 견줌"
        if ok and was:
            return 0, [f"같음 ({note})"]
        if not ok and not was:
            return 2, [f"못 함: {note.split('새로')[0]}새로 쓰지 않고 실패해 견줄 수 없다"]
        return 1, [f"다름 ({note}): 앞은 {'통과' if was else '불통과'}, 지금은 {'통과' if ok else '불통과'}"]
    say = lambda d, k: "없음" if k not in d else d[k]
    diff = [f"  {k}: {say(old, k)} → {say(new, k)}" for k in dict.fromkeys([*old, *new]) if say(old, k) != say(new, k)]
    if not ok and was and not diff:
        diff = ["  판정 자체: 항목은 같은데 종료 코드·마지막 줄이 불통과"]
    if diff:
        return 1, ["다름", *diff]
    return 0, [f"같음 (통과 값 {len(old)}개)" if old else "같음 (판정.json 에 통과 값이 없어 통과 여부로만)"]


def 신호(handler):
    for x in (signal.SIGINT, signal.SIGTERM, getattr(signal, "SIGBREAK", None)):
        if x is not None:
            signal.signal(x, handler)


def 끊기(*_):
    raise KeyboardInterrupt


def 빈_폴더_치우기(p):
    if p.is_dir() and not any(p.iterdir()):
        p.rmdir()


def 못(msg):
    print("못 함:", msg)
    sys.exit(2)


def 앞_통과값(b):
    try:
        return 통과값(json.loads(풀어읽기(b)))
    except ValueError as e:
        못(f"앞 판정.json 을 읽지 못한다: {e}")


def 표시(p):   # 판정.json 을 새로 썼는지 보는 (바이트, 고친 시각)
    return (p.read_bytes(), p.stat().st_mtime_ns) if p.is_file() else None


def 결과_견주기(old, before, after, runs):
    ok = all(r["ok"] for r in runs)
    if old is None:
        return (0 if ok else 1), [f"견줄 앞 결과 없음: 판정 {'통과' if ok else '불통과'}"]
    new = None
    if after and after != before:
        try:
            new = 통과값(json.loads(풀어읽기(after[0])))
        except ValueError as e:
            return 2, [f"못 함: 판정이 새로 쓴 판정.json 을 읽지 못한다: {e}"]
    return 견주기(old, new, ok)


def 지금_재현(tid, judges, old):
    """지금 코드에서 판정을 돌려 (종료 코드, 낼 줄, 판정 결과). reports/<번호>/ 는 되돌린다."""
    top, keep = W / "reports" / tid, 보관함(tid)
    try:
        keep.mkdir(parents=True)
    except OSError as e:
        못(f"사본 자리를 만들지 못했다: {e}")
    tmp = W / "scratch" / tid / "재현_tmp"
    made = not tmp.parent.exists()
    try:
        (keep / "pid").write_text(str(os.getpid()))
        s = 뜨기(top)
        사본_저장(keep, s)
    except OSError as e:
        치우기(keep)
        못(f"reports/{tid}/ 를 떠 두지 못해 판정을 돌리지 않았다: {e}")
    saved = s["파일"].get("판정.json")
    print(f"재현 {tid}: 판정이 도는 동안 _작업관리/reports/{tid}/ 를 고치지 않는다(끝나면 되돌린다)", flush=True)
    runs, after, why, bad = [], None, "", []
    try:
        신호(끊기)
        tmp.mkdir(parents=True, exist_ok=True)
        env = {**os.environ, "TEMP": str(tmp), "TMP": str(tmp), "TMPDIR": str(tmp)}
        runs = [판정_돌린다(j, env) for j in judges]
        after = 표시(top / "판정.json")
    except OSError as e:
        why = f"판정을 돌리지 못했다: {e}"
    except KeyboardInterrupt:
        why = "도중에 끊겼다"
    finally:
        신호(signal.SIG_IGN)   # 되돌리는 동안 또 누른 Ctrl+C 는 받지 않는다
        bad = 되돌리기(top, s)
        치우기(tmp)
        if made:
            빈_폴더_치우기(tmp.parent)
        if not bad:
            치우기(keep)
            빈_폴더_치우기(keep.parent)
    if bad:
        못(f"reports/{tid}/ 를 다 되돌리지 못했다(사본 {keep.relative_to(ROOT).as_posix()}, 다음 재현·끝이 다시 되돌린다): " + "; ".join(bad[:5]))
    if why:
        못(why + f". reports/{tid}/ 는 되돌렸다")
    code, lines = 결과_견주기(old, saved[:2] if saved else None, after, runs)
    return code, lines, runs


# ---------- 합격 커밋에서 재현 ----------
def 꺼내기(commit, to):
    """커밋의 파일을 to 아래에 푼다(git archive). 작업 폴더·가지·색인은 건드리지 않는다. 링크는 풀지 않는다."""
    tar = to.parent / "커밋.tar"
    with open(tar, "wb") as f:
        r = 깃("archive", "--format=tar", commit, stdout=f)
    if r.returncode:
        raise OSError("git archive: " + 풀어읽기(r.stderr).strip()[-300:])
    to = Path(긴길(to))
    with tarfile.open(tar, encoding="utf-8") as t:
        for m in t:
            parts = m.name.split("/")
            if not m.isfile() or ".." in parts or "\\" in m.name or ":" in m.name:
                continue
            p = to.joinpath(*parts)
            p.parent.mkdir(parents=True, exist_ok=True)
            with t.extractfile(m) as src, open(p, "wb") as dst:
                shutil.copyfileobj(src, dst)
            os.utime(p, (m.mtime, m.mtime))
    tar.unlink()


def 커밋에서_돌린다(tid, commit, old):
    """커밋을 scratch/_재현/<번호>/커밋 에 꺼내 그 안의 판정을 돌려 (종료 코드 0·1·2, 낼 줄, 판정 결과)."""
    keep = 보관함(tid)
    try:
        keep.mkdir(parents=True)
    except OSError as e:
        return 2, [f"못 함: 꺼낼 자리를 만들지 못했다: {e}"], []
    try:
        신호(끊기)
        (keep / "pid").write_text(str(os.getpid()))
        tree = keep / "커밋"
        꺼내기(commit, tree)
        wt = tree / W.relative_to(ROOT)
        judges = [wt / "checks" / tid / n for n in 판정이름 if (wt / "checks" / tid / n).is_file()]
        if not judges:
            return 2, ["못 함: 그 커밋에 실행할 판정이 없다"], []
        report = wt / "reports" / tid / "판정.json"
        before = 표시(report)
        tmp = keep / "tmp"
        tmp.mkdir()
        # 꺼낸 곳의 git 명령이 위로 올라가 진짜 저장소를 잡지 않게 한다
        env = {**os.environ, "TEMP": str(tmp), "TMP": str(tmp), "TMPDIR": str(tmp), "GIT_CEILING_DIRECTORIES": str(keep)}
        runs = [판정_돌린다(j, env, tree) for j in judges]
        return (*결과_견주기(old, before, 표시(report), runs), runs)
    except (OSError, tarfile.TarError) as e:
        return 2, [f"못 함: 커밋에서 돌리지 못했다: {e}"], []
    except KeyboardInterrupt:
        못("도중에 끊겼다")
    finally:
        신호(signal.SIG_IGN)
        치우기(keep)
        빈_폴더_치우기(keep.parent)


def 뺀_말():
    """저장.py 가 커밋에서 뺀 파일이 있으면 그 수."""
    try:
        n = len([x for x in (ROOT / ".git" / "저장_뺀것.txt").read_bytes().splitlines() if x.strip()])
    except OSError:
        return []
    return [f"참고: 저장.py 가 뺀 파일 {n}개(.git/저장_뺀것.txt)는 커밋에 없다. 그 때문일 수 있다"] if n else []


없는_커밋 = "합격 커밋이 없어 회귀인지 못 가린다"


def 그때와_가린다(tid, old):
    """지금 코드가 '다름' 일 때 합격 커밋에서 다시 돌린다. (종료 코드, 덧붙일 줄, 커밋 판정 결과)"""
    commit = 합격_커밋(tid)
    if not commit:
        return 1, [없는_커밋, *뺀_말()], []
    code, lines, runs = 커밋에서_돌린다(tid, commit, old)
    if code == 0:
        return 3, [f"그 뒤 바뀜: 합격 커밋 {commit[:7]} 에서는 앞과 같다"], []
    if code == 1:
        return 1, [f"커밋에서도 다름: 합격 커밋 {commit[:7]}", *lines, *뺀_말()], runs
    return 1, [f"합격 커밋 {commit[:7]} 에서 견주지 못해 회귀인지 못 가린다", *lines, *뺀_말()], runs


def cmd_again(a):
    tid = a.번호
    if why := 멈춤_까닭():
        못(why)
    if not any(x["id"] == tid for x in H.parse_plan()[1]):
        못(f"{tid} 가 _작업관리/docs/작업분할.md 에 없다")
    judges, files = 판정_목록(tid)
    if not judges and not a.커밋에서:
        못(f"_작업관리/checks/{tid}/ 에 실행할 판정({'·'.join(판정이름)})이 없다" + (f". 있는 것: {', '.join(files[:10])}" if files else ""))
    끊긴_재현(tid, 2)
    p = W / "reports" / tid / "판정.json"
    old = 앞_통과값(p.read_bytes()) if p.is_file() else None   # 지금 재현은 reports 를 되돌리므로 앞에서 읽어 둔다
    if a.커밋에서:
        commit = 합격_커밋(tid)
        if not commit:
            못("; ".join([없는_커밋, *뺀_말()]))
        code, lines, runs = 커밋에서_돌린다(tid, commit, old)
        lines = [f"합격 커밋 {commit[:7]} 에서:", *lines, *(뺀_말() if code else [])]
    else:
        code, lines, runs = 지금_재현(tid, judges, old)
        if code == 1:
            code, more, then_runs = 그때와_가린다(tid, old)
            lines += more
            runs += then_runs
    print("\n".join(lines))
    if code:
        for r in runs:
            print(f"--- {r['name']} 출력 끝 15줄\n{r['tail']}")
    sys.exit(code)


# ---------- 합격 커밋(저장.py 를 부른다) ----------
저장기본 = "E:/1_업무/agent_room/_skill/저장.py"
등록기본 = "X:/_키트/작업분해_현황판/등록.json"
등록한도 = 5          # 초. 꺼진 드라이브·서버의 경로를 기다리는 한도
저장한도 = 120        # 초. 저장.py 를 기다리는 한도
잠금한도 = 300        # 초. 다른 명령을 기다리는 한도


def 깃(*args, stdout=subprocess.PIPE):
    cmd = ["git", "-c", "core.quotepath=false", "-c", "core.autocrlf=false", "-c", "core.longpaths=true", *args]
    try:
        return subprocess.run(cmd, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=stdout, stderr=subprocess.PIPE, env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"})
    except OSError as e:   # git 이 없다
        return subprocess.CompletedProcess(cmd, 1, b"", str(e).encode("utf-8"))


def 사라진_함수(start):
    """{.py 경로: 없어진 def 이름들}. 시작 때의 마지막 커밋과 지금 작업 폴더를 견준다. 이름이 그 파일에 아직 있으면 뺀다."""
    if not (ROOT / ".git").exists() or not re.match(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}$", start):
        return {}
    base = 깃("rev-list", "-1", f"--before={start}:00", "HEAD")
    base = base.stdout.decode("ascii", "replace").strip() if not base.returncode else ""
    if not base:
        return {}
    skip = [f":(exclude){(W / d).relative_to(ROOT).as_posix()}" for d in ("checks", "scratch")]
    r = 깃("diff", "--no-renames", "--no-ext-diff", "--no-textconv", "--no-color", "--src-prefix=a/", "--dst-prefix=b/", "--unified=0", base, "--", "*.py", *skip)
    out, path, head = {}, "", False
    for ln in 풀어읽기(r.stdout).splitlines() if not r.returncode else []:
        if ln.startswith("diff --git "):
            path, head = "", True
        elif ln.startswith("@@"):
            head = False
        elif head and ln.startswith("--- a/"):
            path = ln[6:].rstrip("\t")
        elif not head and path and (m := re.match(r"-\s*(?:async\s+)?def\s+(\w+)", ln)):
            out.setdefault(path, set()).add(m[1])
    for p, names in out.items():
        names -= 가진_이름(ROOT / p)
    return {p: names for p, names in out.items() if names}


def 가진_이름(p):
    """그 파일에서 아직 쓸 수 있는 이름(def·class·대입·import). 문법이 깨졌으면 줄 꼴로만 본다."""
    try:
        text = 풀어읽기(p.read_bytes()).lstrip("\ufeff")
    except OSError:   # 지운 파일
        return set()
    try:
        nodes = list(ast.walk(ast.parse(text)))
    except (SyntaxError, ValueError, RecursionError):
        return set(re.findall(r"(?m)^\s*(?:async\s+)?(?:def|class)\s+(\w+)", text)) | set(re.findall(r"(?m)^\s*(\w+)\s*=", text))
    out = set()
    for n in nodes:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out.add(n.name)
        elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
            out.add(n.id)
        elif isinstance(n, ast.alias):
            out.add((n.asname or n.name).split(".")[0])
    return out


def 부르는_이름(text):
    """→ (부르는 이름, 스스로 가진 def). 주석은 안 본다. 문자열은 getattr 의 이름 하나짜리와 그 안에 적은 코드의 꼴만 본다."""
    calls, own = set(), set()
    try:
        nodes = list(ast.walk(ast.parse(text)))
    except (SyntaxError, ValueError, RecursionError):   # 깨진 판정은 못 본다
        return calls, own
    docs = {id(n.body[0].value) for n in nodes if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
            and n.body and isinstance(n.body[0], ast.Expr)}
    for n in nodes:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            own.add(n.name)
        elif isinstance(n, ast.Attribute):
            calls.add(n.attr)
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
            calls.add(n.func.id)
        elif isinstance(n, ast.ImportFrom):
            calls |= {x.name for x in n.names}
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs:
            calls |= {n.value} if n.value.isidentifier() else set(re.findall(r"(?<=\.)\w+|\w+(?=\()", n.value))
    return calls, own


def 없앤_것을_부르는_판정(tid, start):
    """다른 과제의 판정이 부르는, 이 과제가 없앤 함수. 알릴 글 목록. 여기서 무엇이 잘못돼도 닫기를 막지 않는다."""
    try:
        gone = 사라진_함수(start)
        if not gone:
            return []
        out = []
        for j in sorted((W / "checks").glob("*/*.py")):
            if j.name not in 판정이름 or j.parent.name == tid:
                continue
            text = 풀어읽기(j.read_bytes()).lstrip("\ufeff")
            near = {}
            for p, names in gone.items():   # 모듈 이름을 한 번도 안 적은 판정은 같은 이름의 남의 함수를 부르는 것이다
                q = Path(p)
                if re.search(rf"(?<!\w){re.escape(q.parent.name if q.stem == '__init__' else q.stem)}(?!\w)", text):
                    near[p] = names
            if not near:
                continue
            calls, own = 부르는_이름(text)
            hit = [f"{n} ← {p}" for p, names in near.items() for n in sorted(names & calls - own)]
            if hit:
                out.append(f"없앤 함수를 부르는 판정 {j.relative_to(ROOT).as_posix()}: {', '.join(hit)} — 그 판정이 낡았는지 본다")
        return out
    except Exception as e:
        return [f"없앤 함수를 부르는 판정이 있는지 못 봤다: {type(e).__name__}"]


def 합격_커밋(tid):
    """글이 '<번호> ' 로 시작하고 '<번호> 기록' 이 아닌 가장 새 커밋. 없으면 None."""
    if not (ROOT / ".git").exists():   # 위 폴더의 남의 저장소를 잡지 않는다
        return None
    r = 깃("log", "--format=%H%x09%s")
    for ln in 풀어읽기(r.stdout).splitlines() if not r.returncode else []:
        h, _, s = ln.partition("\t")
        if s.startswith(tid + " ") and s != f"{tid} 기록":
            return h
    return None


def 커밋_허락():
    try:
        return "로컬 커밋은 허락됨" in (ROOT / "CLAUDE.md").read_text(encoding="utf-8-sig")
    except (OSError, ValueError):
        return False


def 등록됨():
    """키트 등록.json(루트 경로 글의 목록)에 지금 루트와 같은 폴더가 있는가. 목록이 없거나 깨졌거나 못 읽으면 아니다.
    realpath 로 연결 드라이브·정션을 풀고 normcase 로 빗금·대소문자를 맞춘다."""
    같은꼴 = lambda p: os.path.normcase(os.path.realpath(p))
    try:
        regs = json.loads((ROOT / (H.CFG.get("등록") or 등록기본)).read_text(encoding="utf-8-sig"))
        here = 같은꼴(ROOT)
    except (OSError, ValueError, TypeError):
        return False
    found = threading.Event()

    def 본다(p):
        with contextlib.suppress(OSError, ValueError):
            if 같은꼴(p) == here:
                found.set()

    # 상대 경로는 지금 폴더에 붙으므로 뺀다. 안 닿는 경로가 섞여도 나머지를 보게 따로 띄운다
    ts = [threading.Thread(target=본다, args=(p,), daemon=True) for p in (regs if isinstance(regs, list) else []) if isinstance(p, str) and os.path.isabs(p)]
    for t in ts:
        t.start()
    end = time.monotonic() + 등록한도
    for t in ts:
        t.join(max(0, end - time.monotonic()))
    return found.is_set()


def 커밋_대기(tid):   # 아직 못 한 합격 커밋의 글. scratch 는 커밋에 안 들어간다
    return W / "scratch" / "_커밋대기" / tid


def 합격_글(tid, 한줄):
    msg = f"{tid} {re.sub(chr(92) + 's+', ' ', 한줄).strip()[:300]}"
    return msg + " (합격)" if msg == f"{tid} 기록" else msg


def 올려_둔_것():
    return (ROOT / ".git").exists() and bool(깃("diff", "--cached", "--name-only").stdout.strip())


def git_잠금파일():
    g = ROOT / ".git"
    return {p for p in (g / "index.lock", g / "HEAD.lock", *g.glob("refs/heads/**/*.lock")) if p.exists()}


def 저장_돌린다(tool, msg):
    """저장.py 커밋을 부른다. (종료 코드 또는 시간 초과면 None, 출력). 끊었으면 그것이 남긴 잠금·올린 것을 걷는다."""
    locks, clean = git_잠금파일(), not 올려_둔_것()
    cmd = [sys.executable, "-X", "utf8", str(tool), "커밋", str(ROOT), msg]
    with tempfile.TemporaryFile() as o:   # 파이프면 남은 git 이 잡고 있어 끝나지 않는다
        p = subprocess.Popen(cmd, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=o, stderr=subprocess.STDOUT, start_new_session=os.name != "nt")
        try:
            rc = p.wait(저장한도)
        except subprocess.TimeoutExpired:
            rc = None
            if os.name == "nt":   # 내가 띄운 것과 그 자식만 끈다
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
            else:
                os.killpg(p.pid, signal.SIGKILL)
            p.wait()
            for x in git_잠금파일() - locks:
                with contextlib.suppress(OSError):
                    x.unlink()
            if clean and 올려_둔_것():
                if 깃("reset", "-q").returncode:   # 첫 커밋 전
                    깃("rm", "-r", "-q", "--cached", ".")
        o.seek(0)
        return rc, 풀어읽기(o.read())


def 커밋한다(tid, msg):
    """저장.py 로 커밋하고 결과를 말한다. 됐으면 True."""
    if not 등록됨():   # 베낀 임시 프로젝트 등에서는 저장 도구도 git 도 부르지 않는다
        print(f"커밋 안 함: 이 루트는 키트 등록 목록에 없다(현황판설정.json '등록'): {ROOT}")
        return False
    mark = 커밋_대기(tid)
    first = msg != f"{tid} 기록"
    try:
        if first:   # 안 되거나 도중에 끊겨도 '과제.py 커밋' 이 같은 글로 다시 한다
            mark.parent.mkdir(parents=True, exist_ok=True)
            mark.write_text(msg, encoding="utf-8")
        tool = ROOT / (H.CFG.get("저장도구") or 저장기본)
        if not tool.is_file():
            rc, why = 1, f"저장 도구가 없다: {tool} (현황판설정.json '저장도구')"
        else:
            rc, out = 저장_돌린다(tool, msg)
            lines = [x.strip() for x in out.splitlines() if x.strip()]
            if rc is None:
                why = f"{저장한도}초를 넘겨 끊었다"
            elif rc:
                i = next((i for i, x in enumerate(lines) if x.startswith("하지 않았다:")), len(lines) - 1)
                why = " ".join(lines[max(i, 0):])[:300] or f"종료 코드 {rc}"
    except OSError as e:
        rc, why = 1, str(e)
    if rc != 0:
        print(f"커밋 못 함: {why}\n  다시: python -X utf8 _작업관리/tools/과제.py 커밋 {tid}")
        return False
    print(next((x for x in reversed(lines) if x.startswith(("커밋 ", "커밋할 것이 없다"))), f"커밋: {msg}"))
    for x in 뺀_말():
        print(x.split("는 커밋에 없다")[0] + "는 커밋에 없다")
    if first:
        with contextlib.suppress(OSError):
            mark.unlink()
            빈_폴더_치우기(mark.parent)
    return True


@contextlib.contextmanager
def 잠금():
    """작업분할·PROGRESS·승인목록을 읽고 고쳐 쓰고 커밋하는 동안만 잡는다. 프로세스가 죽으면 OS 가 푼다(남는 파일 없음)."""
    busy = "다른 명령이 작업 관리 파일을 고치는 중이다"
    late = f"{busy}({잠금한도}초 넘게). 아무것도 고치지 않았다. 잠시 뒤 다시"
    if os.name == "nt":
        import ctypes
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateMutexW.restype = ctypes.c_void_p
        k.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p]
        k.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
        k.ReleaseMutex.argtypes = k.CloseHandle.argtypes = [ctypes.c_void_p]
        key = hashlib.sha1(os.path.normcase(str(ROOT.resolve())).encode("utf-8")).hexdigest()
        h = k.CreateMutexW(None, False, "Local\\devkit-" + key)
        if not h:
            die(f"잠금을 만들지 못했다(오류 {ctypes.get_last_error()})")
        r = k.WaitForSingleObject(h, 0)
        if r == 0x102:   # 누가 잡고 있다
            print(f"{busy}. 기다린다", flush=True)
            r = k.WaitForSingleObject(h, 잠금한도 * 1000)
        if r not in (0, 0x80):   # 0x80: 잡은 프로세스가 죽었다(내 것이 된다)
            k.CloseHandle(h)
            die(late)
        try:
            yield
        finally:
            k.ReleaseMutex(h)
            k.CloseHandle(h)
    else:
        import fcntl
        fd = os.open(W, os.O_RDONLY)
        try:
            end = time.monotonic() + 잠금한도
            while True:
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    if time.monotonic() > end:
                        die(late)
                    time.sleep(0.2)
            yield
        finally:
            os.close(fd)


def cmd_commit(a):
    task(a.번호)
    if not 커밋_허락():
        die("CLAUDE.md 에 '로컬 커밋은 허락됨' 이 없다. 사용자가 허락한 프로젝트에서만 커밋한다")
    with 잠금():
        t, _ = task(a.번호)
        msg = f"{a.번호} 기록"
        if t["status"] == "합격":
            mark = 커밋_대기(a.번호)
            if mark.is_file():
                msg = mark.read_text(encoding="utf-8")
            elif not 합격_커밋(a.번호):
                cp = contract_path(a.번호)
                msg = 합격_글(a.번호, (get_result(cp, "수치·결론") if cp else "") or t["name"])
        ok = 커밋한다(a.번호, msg)
    sys.exit(0 if ok else 1)


def cmd_finish(a):
    if why := 멈춤_까닭():
        die(why)
    t, _ = task(a.번호)
    cp = contract_path(a.번호)
    if not cp:
        die(f"{a.번호} 계약이 없다")
    if a.상태 not in ("합격", "불합격", "보류"):
        die("상태는 합격·불합격·보류 중 하나")
    끊긴_재현(a.번호)
    rp = W / "reports" / a.번호 / "영수증.md"

    def 손상_거절():
        if a.상태 != "합격":
            return
        for name, p in (("계약", cp), ("영수증", rp)):
            why = H.기록_손상(p)
            if why:
                die(f"{name} {p.relative_to(ROOT).as_posix()}: {why} — 기계 출력은 걷어 내고 요지만 남긴 뒤 다시")
        empty = 빈_일꾼_칸(rp)
        if empty:
            die(f"영수증 {rp.relative_to(ROOT).as_posix()} 의 '일꾼이 쓰는 칸' 이 비었다: {', '.join(empty)} — 채운 뒤 다시(불합격·보류는 그대로 적을 수 있다)")

    judges, files = 판정_목록(a.번호)
    if a.상태 == "합격" and files and not judges and not a.판정생략:
        die(f"_작업관리/checks/{a.번호}/ 에 실행할 판정({'·'.join(판정이름)})이 없어 합격으로 적지 않는다. 있는 것: {', '.join(files[:10])}"
            " (이름을 고치거나, 따로 확인했으면 --판정생략)")
    손상_거절()
    notes = []
    fp_say = rerun_say = ""
    store = W / "reports" / a.번호 / "지문_시작.json"
    if store.exists():
        rc, out = run_tool("지문.py", "대조", a.번호)
        print("지문:", out)
        fp_say = (out.splitlines() or [""])[0]
        if rc != 0:
            notes.append("판정 파일이 일하는 동안 바뀌었다 — 합격으로 적기 전에 확인")
    elif (W / "checks" / a.번호).exists():
        notes.append("판정은 있는데 시작 지문이 없다")
    skipped = ""
    if judges and not a.판정생략:
        try:
            runs = [판정_돌린다(j) for j in judges]
        except OSError as e:
            die(f"판정을 돌리지 못했다: {e}")
        failed = [r for r in runs if not r["ok"]]
        if a.상태 == "합격" and failed:
            for r in failed:
                print(f"--- {r['name']} 출력 끝 15줄\n{r['tail']}")
            die(f"판정이 통과하지 않아 합격으로 적지 않는다({', '.join(r['name'] for r in failed)}). 불합격·보류로 적거나 고친 뒤 다시")
        one = len(runs) == 1
        rerun_say = f"{stamp()} " + " / ".join(f"{'판정' if one else r['name']} 종료 코드 {r['rc']}, 마지막 줄 '{r['last']}'" for r in runs)
        notes.append(f"영수증 '재실행' 칸: {rerun_say}")
    elif files:
        why = "--판정생략" if a.판정생략 else "실행할 이름의 판정이 없음"
        rerun_say = f"{stamp()} 판정 생략({why}). checks/{a.번호}/: {', '.join(files[:5])}"
        if a.판정생략 and not judges:
            skipped = rerun_say
    손상_거절()   # 판정이 영수증에 덧붙였을 수 있다
    if a.상태 == "합격":
        notes += 없앤_것을_부르는_판정(a.번호, get_result(cp, "시작"))
    if rp.exists():
        gone = 없는_스크립트(rp)
        if gone:
            notes.append(f"영수증이 가리키는 scratch 스크립트 {len(gone)}개가 없다: {', '.join(gone[:5])}")
    start = get_result(cp, "시작")
    vals = {"상태": a.상태, "끝": stamp()}
    have = re.search(r"[\d.]+\s*시간", get_result(cp, "실제 시간"))
    if (not have or a.재측정) and re.match(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}$", start):
        args = ["--부터", start]
        evids = []
        if not a.에이전트 and not a.세션 and H.CFG.get("이벤트로그") and (ROOT / H.CFG["이벤트로그"]).exists():
            evids = event_agents(start, stamp())     # 설정 '이벤트로그' 가 있으면 직원 실행을 로그에서 찾는다
            if evids:
                notes.append(f"이벤트 로그에서 직원 실행 {len(evids)}개를 찾아 그것만 쟀다(주 대화 제외): {', '.join(x[:8] for x in evids)}")
            else:
                notes.append("이벤트 로그에서 구간 안 직원 실행을 못 찾아 폴더 기준으로 쟀다(주 대화 포함)")
        for x in evids:
            args += ["--에이전트", x]
        if a.에이전트:
            args += ["--에이전트", a.에이전트]
        if a.세션:
            args += ["--세션", a.세션]
        rc, out = run_tool("토큰집계.py", *args)
        for ln in out.splitlines():
            if ln.startswith("실제 시간:"):
                vals["실제 시간"] = ln.split(":", 1)[1].strip()
            if ln.startswith("토큰:"):
                vals["토큰"] = ln.split(":", 1)[1].strip()
        if "실제 시간" not in vals:
            notes.append("토큰집계 결과를 못 읽었다: " + out[-200:])
    elif not have:
        notes.append(f"시작 시각 '{start}' 이 YYYY-MM-DD HH:MM 꼴이 아니라 실측을 못 했다")
    if a.시도:
        vals["시도"] = str(a.시도)
    if a.사람 is not None:
        vals["사람 개입"] = f"{a.사람:g}분"
    with 잠금():
        set_result(cp, vals, after="시작")
        old = set_plan_status(t["id"], a.상태)
        running_set(remove=t["id"])
        one = a.한줄 or get_result(cp, "수치·결론") or t["name"]
        one = re.sub(r"\s+", " ", one)
        add_history(f"{NOW:%Y-%m-%d} {t['id']} {a.상태} — {one[:300]}")
        print(f"{t['id']}: 작업분할 {old} → {a.상태}, 계약 결과 {', '.join(vals)}, PROGRESS 진행 중에서 뺌·지금까지 한 것 맨 위")
        if a.상태 in ("합격", "불합격") and not rp.exists():
            tpl = W / "docs" / "영수증_양식.md"
            if tpl.exists():
                d = Doc(tpl)
                d.lines[0] = f"# {t['id']} 영수증"
                d.p = rp
                d.save()
                notes.append(f"영수증이 없어 양식으로 만들었다: {rp.relative_to(ROOT).as_posix()} — 칸을 채운다")
        if rp.exists():
            for x in fill_receipt(cp, rp, t["id"], fp_say, rerun_say):
                notes.append(f"{x} 칸을 채웠다")
            if skipped:   # 손으로 적어 둔 칸이어도 생략한 사실은 남긴다
                d = Doc(rp)
                i = d.find(r"- 재실행:")
                if i is not None and "판정 생략" not in d.lines[i]:
                    d.lines[i] += f" · {skipped}"
                    d.save()
        for n in notes:
            print("확인:", n)
        commit = a.상태 == "합격" and 커밋_허락()
        print("남은 손일: 계약 '수치·결론·바뀐 결정·남은 일', 영수증 '주 에이전트가 쓰는 칸'" + (f" → 채운 뒤 과제.py 커밋 {t['id']}" if commit else ""))
        report_checks()
        if commit and not a.커밋안함:   # 모든 파일을 고친 뒤 마지막에. 안 되어도 합격은 그대로다
            커밋한다(t["id"], 합격_글(t["id"], one))


def blank(v, guide=""):
    """칸 값이 비었거나 양식의 안내 글(또는 <…> 자리표시) 그대로면 True."""
    v = v.strip()
    return not v or "<과제번호>" in v or (bool(guide) and v == guide.strip())


일꾼칸 = ("결론", "돌린 명령", "기준별 결과")


def 일꾼_값(p):
    """영수증(양식) '## 일꾼이 쓰는 칸' 의 {칸: 값}. 아래에 이어 쓴 줄도 값이다. 절·칸이 없으면 ''."""
    d = Doc(p)
    s, e = d.section("일꾼이 쓰는 칸")
    out = {}
    for k in 일꾼칸:
        i = None if s is None else d.find(rf"- {k}(?:\(.*?\))?[ \t]*:", s, e)
        out[k] = "" if i is None else H.value_at(d.lines[:e], i).strip()
    return out


def 빈_일꾼_칸(rp):
    """비었거나 양식의 안내 글(또는 <…> 하나) 그대로인 칸 이름. 영수증이 없으면 셋 다."""
    guide, got = 일꾼_값(W / "docs" / "영수증_양식.md"), 일꾼_값(rp)
    return [k for k, v in got.items() if not v or v == guide[k] or re.fullmatch(r"<[^<>]*>", v)]


def fill_receipt(cp, rp, tid, fp_say, rerun_say):
    """끝: 계약 결과 '영수증' 칸과 영수증 '판정 지문'·'재실행' 칸이 비어 있으면 채운다. 적힌 칸은 그대로. 채운 칸 이름 목록."""
    done = []
    link = f"_작업관리/reports/{tid}/영수증.md"
    cur = get_result(cp, "영수증")
    if blank(cur):
        tail = cur[cur.index("("):] if "(" in cur else "(양식 _작업관리/docs/영수증_양식.md)"
        set_result(cp, {"영수증": link + tail}, after="사람 개입")
        done.append("계약 영수증")
    guide = {}
    for ln in Doc(W / "docs" / "영수증_양식.md").lines:
        m = re.match(r"- (판정 지문|재실행):\s*(.*)$", ln)
        if m:
            guide[m.group(1)] = m.group(2)
    new = {"판정 지문": (f"python -X utf8 _작업관리/tools/지문.py 대조 {tid} → {fp_say}" if fp_say else ""), "재실행": rerun_say}
    d, hit = Doc(rp), False
    for k, v in new.items():
        i = d.find(rf"- {k}:")
        if i is not None and v and blank(d.lines[i].split(":", 1)[1], guide.get(k, "")):
            d.lines[i] = f"- {k}: {v}"
            hit = True
            done.append(f"영수증 {k}")
    if hit:
        d.save()
    return done


def cmd_redo(a):
    """닫은 과제(합격·불합격·보류)를 진행으로 되돌린다. 앞 판의 값은 PROGRESS 줄에 남긴다."""
    why = re.sub(r"\s+", " ", a.까닭 or "").strip()
    if not why:
        die("까닭이 비었다: 과제.py 다시 <번호> \"까닭\"")
    t, _ = task(a.번호)
    if t["status"] not in ("합격", "불합격", "보류"):
        die(f"{a.번호} 는 '{t['status']}' 다. 합격·불합격·보류로 닫은 과제만 되돌린다")
    cp = contract_path(a.번호)
    if not cp:
        die(f"{a.번호} 계약이 없다")
    끊긴_재현(a.번호)
    was = {k: get_result(cp, k) for k in ("시작", "끝", "실제 시간", "토큰")}
    set_result(cp, {"상태": "진행", "시작": stamp(), "끝": "", "실제 시간": "", "토큰": ""}, after="상태")
    set_plan_status(t["id"], "진행")
    running_set(add=f"{t['id']}({stamp()})")
    before = ", ".join(f"{k} {v}" for k, v in was.items() if v)
    add_history(f"{NOW:%Y-%m-%d} {t['id']} {t['status']}에서 진행으로 되돌림 — {why[:200]} (앞 판: {before[:120]})")
    print(f"{t['id']}: {t['status']} → 진행. 작업분할·계약 상태·시작({stamp()})·PROGRESS 진행 중과 지금까지 한 것을 고쳤다. 실제 시간·토큰은 비웠다(앞 판 값은 PROGRESS 줄에)")
    chk = W / "checks" / t["id"]
    if chk.exists() and any(chk.iterdir()):
        print("지문:", run_tool("지문.py", "저장", t["id"])[1])
    report_checks()


# ---------- 승인목록: 뒤 과제의 허락·정할 것 ----------
못받는종류 = ("푸시", "게시", "제출", "메일", "구매", "삭제")   # 미리 받을 수 없다: 허락해도 '할 때 확인'
답말 = {"허락": "허락", "거절": "거절", "할때확인": "할 때 확인", "추천대로": ""}


def 칸(v):
    """표 한 칸에 들어갈 글: 줄바꿈은 빈칸, '|' 는 '\\|'."""
    return re.sub(r"\s+", " ", v or "").strip().replace("\\|", "|").replace("|", "\\|")


def 누구몫(rows):
    """'사용자 3 · 총괄 1' 꼴."""
    return " · ".join(f"{w} {n}" for w in ("사용자", "총괄", "바깥") for n in [sum(r["who"] == w for r in rows)] if n)


def 승인_누가칸(lines, t):
    """옛 표에 '누가' 칸을 '답' 앞에 끼운다."""
    if any(r["bad"] for r in H.승인_읽기(lines)[0] if r["table"]["end"] == t["end"]):
        die("칸 수가 머리와 다른 줄이 있어 '누가' 칸을 못 넣는다. 그 줄을 먼저 고친다")
    at = t["col"]["ans"] + 1
    top = next(i for i in range(t["end"], -1, -1) if i == 0 or not lines[i - 1].strip().lstrip("\ufeff").startswith("|"))
    for i in range(top, t["end"] + 1):
        x = H.승인_쪼개기(lines[i])
        x.insert(at, " 누가 " if i == top else "---" if i == top + 1 else " ")
        lines[i] = "|".join(x)


def 승인_파일():
    """(경로, 줄 목록). '\\n' 으로만 갈라 CRLF·BOM 이 줄에 남는다: 고친 줄 말고는 그대로 쓰인다."""
    p = W / "docs" / "승인목록.md"
    return p, p.read_bytes().decode("utf-8").split("\n") if p.exists() else [""]


def 새로_답한():
    """지난번 뒤 새로 답한 번호를 한 번 보인다. 정본은 승인목록의 답 칸이고, 본 것만 scratch 에 적는다. 적은 것이 없으면 어제부터의 답을 새것으로 본다."""
    f = W / "scratch/승인_본것.json"
    have = {r["id"]: r["ans"] for r in H.승인목록() if r["ans"] and not r["wait"] and not r["bad"]}
    try:
        seen = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        near = [f"{NOW - timedelta(days=n):%Y-%m-%d}" for n in (0, 1)]
        seen = {k: v for k, v in have.items() if not any(d in v for d in near)}
    new = {k: v for k, v in have.items() if seen.get(k) != v}
    if new:
        print("새로 답한 것: " + " / ".join(f"{k} {v}" for k, v in new.items()))
    if seen != have or not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(have, ensure_ascii=False, indent=1), encoding="utf-8")


def 승인_쓰기(p, lines):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes("\n".join(lines).encode("utf-8"))


def 승인_더한다(new):
    """[{what, block, kind, rec, no}] 를 마지막 승인 표 끝에(표가 없으면 만든다). 붙인 번호 목록."""
    p, lines = 승인_파일()
    cr = "\r" if any(x.endswith("\r") for x in lines) else ""
    rows, tables = H.승인_읽기(lines)
    if not tables:
        while lines and not lines[-1].strip():
            lines.pop()
        front = [""] if lines else ["# 승인목록", ""]
        lines += [x + cr for x in [*front, "| " + " | ".join(H.승인머리) + " |", "|" + "---|" * len(H.승인머리)]] + [""]
        rows, tables = H.승인_읽기(lines)
    t = tables[-1]
    kind_of = lambda v: v["kind"] if t["col"]["kind"] is not None else f"{v['what']} {v['kind']}"
    if t["col"]["who"] is None and any(H.누가답("", kind_of(v)) != v["who"] for v in new):          # 종류만으로 못 알아볼 줄이 있을 때만 칸을 더한다
        승인_누가칸(lines, t)
        rows, tables = H.승인_읽기(lines)
        t = tables[-1]
    last = max([int(m.group(1)) for r in rows for m in [re.fullmatch(r"A-(\d+)", r["id"])] if m], default=0)
    out, ids = [], []
    for n, v in enumerate(new, last + 1):
        ids.append(f"A-{n:02d}")
        cells = [""] * t["n"]
        what = v["what"] if t["col"]["kind"] is not None or not any(x in v["kind"] for x in 못받는종류) else f"{v['what']} ({v['kind']})"
        for k, x in {**v, "id": ids[-1], "what": what, "block": ", ".join(v["block"]) or "없음"}.items():
            if t["col"][k] is not None:
                cells[t["col"][k]] = 칸(x)
        out.append("|" + "".join(f" {x} |" if x else " |" for x in cells) + cr)
    lines[t["end"] + 1:t["end"] + 1] = out
    승인_쓰기(p, lines)
    return ids


def cmd_ok_list(a):
    waiting = sorted((r for r in H.승인목록() if r["wait"]), key=lambda r: -len(r["block"]))
    for r in waiting:
        print(f"- {r['id']} [{r['kind'] or '종류 없음'} · {r['who']}] {r['what']} (막는 과제 {len(r['block'])}개: {', '.join(r['block']) or '없음'})")
        print(f"  추천: {r['rec'] or '없음'} / 안 하면: {r['no'] or '없음'}")
        if H.못_읽은_답(r):
            print(f"  답을 못 읽음: {r['ans']} (번호로 다시 답한다)")
    print(f"허락 대기 {len(waiting)}건({누구몫(waiting)})" if waiting else "허락 대기 없음")


def cmd_ok_add(a):
    block = [x for x in re.split(r"[,\s]+", a.과제.strip()) if x and x != "없음"]
    ids = {t["id"] for t in H.parse_plan()[1]}
    gone = [x for x in block if x not in ids]
    if gone:
        die(f"작업분할에 없는 과제 번호: {', '.join(gone)}")
    empty = [k for k, v in (("무엇", a.무엇), ("--종류", a.종류), ("--추천", a.추천), ("--안하면", a.안하면)) if not v.strip()]
    if empty:
        die(f"빈 칸: {', '.join(empty)}")
    who = H.누가답(a.누가 or "", a.종류)
    if a.누가 and who != a.누가:
        die(f"'{a.종류}' 는 {a.누가} 몫으로 적을 수 없다. 사용자가 답한다")
    nid = 승인_더한다([{"what": a.무엇, "block": block, "kind": a.종류.strip(), "rec": a.추천, "no": a.안하면, "who": who}])[0]
    print(f"{nid} 적음({who} 몫, 막는 과제: {', '.join(block) or '없음'})")


# 계약 칸이 승인 번호(글-숫자)만 적은 꼴: 'A-01', '승-03, 승-12', 'A-02(크기 확인)'
번호글 = r"(?<![\w-])[^\W\d_]{1,3}-\d+"
번호만 = re.compile(rf"(?:{번호글}(?:\s*\((?:[^()]|\([^()]*\))*\))?[\s,·./]*)+")


def cmd_ok_collect(a):
    """열린 과제의 계약에서 내려받기·설치와 정할 것을 모은다. 같은 과제·같은 글의 줄이 있으면 더하지 않는다.
    승인 번호만 적은 칸은 이미 올린 것이라 건너뛰고, 승인목록에 없는 번호는 알리기만 한다."""
    rows = H.승인목록()
    have = {(x, r["what"]) for r in rows for x in r["block"]}
    known = {r["id"].strip("*` ") for r in rows}
    new, gone = [], []
    for t in H.parse_plan()[1]:
        cp = contract_path(t["id"])
        if t["status"] in H.DONE | H.SKIP or not cp:
            continue
        for key, kind in (("필요한 내려받기·설치", "설치"), ("허락·정할 것", "정할 것")):
            v = re.sub(r"\s+", " ", get_contract_loose(cp, key)).strip()
            bare = re.sub(r"[*`]", "", v)
            if 번호만.fullmatch(bare):
                outside = re.sub(r"\((?:[^()]|\([^()]*\))*\)", " ", bare)   # 괄호 안 설명의 글-숫자는 번호가 아니다
                gone += [f"{t['id']} 의 {n}" for n in re.findall(번호글, outside) if n not in known]
            elif v and not re.match(r"없음(?![가-힣])", v) and (t["id"], v.replace("\\|", "|")) not in have:
                new.append({"what": v, "block": [t["id"]], "kind": kind, "rec": "(적는다)", "no": "(적는다)", "who": "사용자"})
    if gone:
        print(f"없는 번호: {', '.join(dict.fromkeys(gone))} — 승인목록에 없다. 새 줄은 만들지 않았다(계약의 번호를 고치거나 '승인 더하기')")
    if not new:
        print("새로 모을 것 없음")
        return
    ids = 승인_더한다(new)
    print(f"{len(ids)}건 모음: {', '.join(ids)} — _작업관리/docs/승인목록.md 의 '(적는다)' 를 채운 뒤 묻는다")


def cmd_ok_answer(a):
    """답 칸만 고친다. 하나라도 못 적으면 아무것도 안 바꾼다."""
    p, lines = 승인_파일()
    rows = H.승인_읽기(lines)[0]
    if a.번호 == "전부":
        pick = []
        for r in rows:
            if r["bad"]:
                print(f"주의: {r['id']} 는 칸 수가 머리와 달라 건너뛴다")
            elif H.못_읽은_답(r):   # '보류'·'안 돼' 를 한꺼번에 덮지 않는다
                print(f"주의: {r['id']} 는 '{r['ans']}' 라고 적혀 있어 건너뛴다(번호로 답한다)")
            elif r["wait"] and r["who"] == a.누가:
                pick.append(r)
        rest = [r for r in rows if r["wait"] and not r["bad"] and r["who"] != a.누가]
        if rest:
            print(f"그대로 둠: {', '.join(r['id'] + '(' + r['who'] + ')' for r in rest)} — 답하는 사람이 다르다")
    else:
        pick = []
        for n in [x.strip() for x in a.번호.split(",") if x.strip()]:
            hit = [r for r in rows if r["id"] == n]
            if len(hit) != 1 or hit[0]["bad"]:
                die(f"{n}: " + ("승인목록에 없다" if not hit else "번호가 겹치거나 칸 수가 머리와 다르다. 파일을 먼저 고친다"))
            if not hit[0]["wait"] and not a.고침:
                die(f"{n} 는 이미 답했다({hit[0]['ans']}). 바꾸려면 --고침")
            if a.누가 != "사용자" and hit[0]["who"] != a.누가:          # 사용자는 무엇에든 답할 수 있다
                die(f"{n} 는 {hit[0]['who']} 몫이라 {a.누가} 이 답할 수 없다")
            pick.append(hit[0])
    if not pick:
        die(f"{a.누가} 이(가) 답할 줄이 없다")
    if a.답 == "추천대로":
        none = [r["id"] for r in pick if r["rec"] in ("", "(적는다)")]
        if none:
            die(f"추천이 안 적힌 줄은 추천대로 답할 수 없다: {', '.join(none)} (추천을 적거나 허락·거절로 답한다)")
    say = []
    for r in pick:
        v = 답말[a.답] or ("거절" if H.답_갈래("추천대로", r["rec"]) == "거절" else "허락")
        kind = r["kind"] if r["table"]["col"]["kind"] is not None else r["what"]
        if v == "허락" and any(x in kind for x in 못받는종류):
            v = "할 때 확인"
            say.append(f"{r['id']}: 미리 받을 수 없는 것이라 '할 때 확인' 으로 적는다(하기 직전에 다시 묻는다)")
        v = 칸(f"{v} {NOW:%Y-%m-%d} · {a.누가} 답" + (f" · {a.말}" if a.말.strip() else ""))   # 덧붙임은 ' · ' 뒤에만(현황판.답꼴)
        parts = H.승인_쪼개기(lines[r["at"]])
        parts[r["table"]["col"]["ans"] + 1] = f" {v} "
        lines[r["at"]] = "|".join(parts)
        say.append(f"{r['id']} → {v}")
    승인_쓰기(p, lines)
    print("\n".join(say))


def 허락받은_절(tid):
    """브리프에 싣는 '허락받은 것'·'거절된 것'. 걸린 답한 줄이 없으면 ''."""
    mine = [r for r in H.승인목록() if tid in r["block"]]
    yes = "".join(f"- {r['id']} {r['what']} → {r['ans']}" + (f" (추천: {r['rec']})" if r["rec"] not in ("", "허락") else "") + "\n" for r in mine if r["갈래"] == "허락")
    no = "".join(f"- {r['id']} {r['what']} → {r['ans']} (안 하면: {r['no'] or '(안 적힘)'})\n" for r in mine if r["갈래"] == "거절")
    out = ""
    if yes:
        out += ("\n## 허락받은 것\n" + yes + "허락은 위에 적힌 범위 안에서만 쓴다. 범위(크기·출처·대상)가 다르거나 여기 없는 허락이 필요하면 멈추고 보고한다. "
                "'할 때 확인' 은 하기 직전에 멈추고 묻는다.\n")
    if no:
        out += "\n## 거절된 것\n" + no + "위의 것은 하지 않는다. '안 하면' 대로 간다.\n"
    return out


def template_heads():
    """설정 '브리프양식' md 의 [(머리 글, 양식 안내 글)] 을 '## ' 순서대로. 설정이 없으면 None, 파일이 없으면 알리고 None."""
    x = str(H.CFG.get("브리프양식") or "").strip()
    if not x:
        return None
    p = ROOT / x
    if not p.exists():
        print(f"주의: 설정 '브리프양식' 의 {x} 가 없어 기본 양식으로 만든다")
        return None
    heads, cur = [], None
    for ln in H.read(p).replace("\r\n", "\n").split("\n"):
        if ln.startswith("## "):
            cur = [ln[3:].strip(), []]
            heads.append(cur)
        elif cur is not None:
            cur[1].append(ln)
    out = []
    for h, body in heads:
        txt = re.sub(r"<!--.*?-->", "", "\n".join(body), flags=re.S).strip()
        txt = re.sub(r"^\{(.*)\}$", r"\1", txt, flags=re.S).strip()
        out.append((h, txt))
    return out or None


def get_contract_loose(cp, k):
    """계약 '- 키(괄호 안내):' 줄의 값. 키는 괄호 앞 낱말로 맞춘다('합격 기준(확인 가능한 문장으로. …)' 도 '합격 기준' 으로 찾는다)."""
    short = k.split("(")[0].strip()
    d = Doc(cp)
    s0, e0 = d.section("계약")
    i = d.find(rf"- {re.escape(short)}(?:\(.*?\))?[ \t]*:", s0 or 0, e0)
    return H.value_at(d.lines[:e0], i) if i is not None else ""


def then(v):
    """칸 값 뒤에 글을 이을 때의 사이. 여러 줄이면 새 줄에서 잇는다."""
    return v + ("\n\n그 밖에 " if "\n" in v else ", ")


def template_brief(t, cp, g0, rel, chks, forbid, heads):
    """프로젝트 브리프 양식의 '## ' 머리 순서대로 계약 내용을 채운다. 머리 글의 첫 낱말로 계약 칸을 고른다(목표·읽을·쓰기·금지·합격·보고 등)."""
    tid = t["id"]
    g = lambda k: get_contract_loose(cp, k) or "(계약에 없음 — 채운다)"
    who = get_contract_loose(cp, "담당")
    pol, _ = H.load_policy()
    pol_line = ""
    if pol and any(a in pol["agents"] for a in re.split(r"[\s,·/]+", who.strip("`"))):
        pol_line = f"\n쓰기 정책의 정본은 {H.CFG['쓰기정책']} 의 담당 항목이다(계약 경로가 그 밖이면 현황판이 어긋남으로 알린다)."
    body = {
        "목표": g("목표(한 문장)") + (f"\n(왜: {why})" if (why := get_contract_loose(cp, "왜")) else ""),
        "읽을": f"- 계약(정본): {rel} — 합격 기준과 판정은 바꾸지 않는다\n"
                f"- 판정: {', '.join(chks) if chks else '(아직 없음 — 주 에이전트가 쓴 뒤 브리프를 다시 만든다)'} — 읽고 돌리기만 한다(지문으로 대조함)\n"
                f"- 입력 문서: {g('입력(읽을 것)')}",
        "쓰기": f"{then(g('쓰기 허용 경로'))}_작업관리/reports/{tid}/영수증.md, _작업관리/scratch/{tid}/(끝나면 비운다). "
                f"_작업관리/ 의 PROGRESS.md·docs·tasks·checks 는 주 에이전트 몫. 이 밖은 읽기만 한다. 하지 않는 것: {g('하지 않는 것(범위 밖)')}{pol_line}",
        "금지": "설치(pip/npm/winget), git, 외부 전송, 남의 프로세스 끄기" + ((", " + ", ".join(forbid)) if forbid else ""),
        "합격": f"{g('합격 기준(확인 가능한 문장으로)')}\n검증 명령: {g('검증 명령(무엇을 돌려 무엇을 보는지)')}\n"
                f"판정을 마지막으로 돌려 '통과' 를 확인한다.",
        "보고": f"영수증(_작업관리/docs/영수증_양식.md) '일꾼이 쓰는 칸'에 명령·수치·시도를 적고 '주 에이전트가 쓰는 칸'은 비워 둔다. "
                f"보고: 결과, 수치, 짐작과 한계, 다음 과제에 넘길 것",
        "한도": f"시간 {g('시간 한도')}, 시도 {g('시도 한도')}. 멈출 조건: {g('멈출 조건(이 일이 생기면 묻는다)')}",
        "재사용": g("재사용 확인"),
    }
    out = [f"# 브리프 — {tid} {t['name']}", "", f"{ROOT}의 과제 {tid}({t['name']})를 맡는다. 한국어로 보고한다.", ""]
    for h, guide in heads:
        key = next((k for k in body if h.startswith(k)), None)
        if key:
            val = body[key]
        else:
            field = get_contract_loose(cp, h.split()[0]) if h.split() else ""
            val = field or f"(계약에 해당 칸 없음 — 양식 안내: {guide})"
        out += [f"## {h}", val, ""]
    return "\n".join(out)


def _utc(minute_text, end=False):
    t = datetime.strptime(minute_text, "%Y-%m-%d %H:%M").astimezone(timezone.utc)   # 현지 분 단위 시각 → UTC
    return t.replace(second=59) if end else t                                       # 끝은 그 분 59초까지


def event_agents(start, end):
    """설정 '이벤트로그'(루트 기준, 줄마다 JSON, ev=SubagentStart · t=UTC ISO · agent_id)에서 start~end(현지 'YYYY-MM-DD HH:MM', 끝은 그 분 59초까지)
    사이에 시작한 직원 실행의 agent_id 목록(처음 나온 순서)."""
    x = str(H.CFG.get("이벤트로그") or "").strip()
    if not x:
        die("설정 '이벤트로그' 가 없다(현황판설정.json 에 SubagentStart 이벤트가 적힌 jsonl 경로를 둔다)")
    lp = ROOT / x
    if not lp.exists():
        die(f"이벤트 로그가 없다: {x}")
    a, b = _utc(start), _utc(end, True)
    ids = []
    for ln in lp.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            ev = json.loads(ln)
        except ValueError:
            continue
        if ev.get("ev") != "SubagentStart" or not ev.get("agent_id"):
            continue
        try:
            t = datetime.fromisoformat(str(ev["t"]).replace("Z", "+00:00"))
        except (KeyError, ValueError):
            continue
        if a <= t <= b and ev["agent_id"] not in ids:
            ids.append(ev["agent_id"])
    return ids


def cmd_measure(a):
    t, _ = task(a.번호)
    cp = contract_path(a.번호)
    if not cp:
        die(f"{a.번호} 계약이 없다")
    fmt = re.compile(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}")     # 칸 뒤에 메모가 붙어 있어도('2026-12-15 15:30(구간 시작)') 앞의 시각만 쓴다
    start, end = get_result(cp, "시작"), get_result(cp, "끝")
    ms, me = fmt.search(start), fmt.search(end)
    if not ms:
        die(f"{a.번호} 계약 결과 '시작' 이 YYYY-MM-DD HH:MM 꼴이 아니다('{start}')")
    start, has_end = ms.group(), bool(me)
    if me:
        end = me.group()
    else:
        end = stamp()
        print(f"(계약에 '끝' 이 없어 지금({end})까지 잰다)")
    ids = event_agents(start, end)
    if not ids:
        die(f"{a.번호} 계약 {start} ~ {end} 사이에 이벤트 로그({H.CFG['이벤트로그']})에서 시작한 직원 실행이 없다")
    args = ["--부터", start, "--json"]
    for x in ids:
        args += ["--에이전트", x]
    rc, out = run_tool("토큰집계.py", *args)
    lines = out.splitlines()
    hrs = next((x.split(":", 1)[1].strip() for x in lines if x.startswith("실제 시간:")), "")
    tok = next((x.split(":", 1)[1].strip() for x in lines if x.startswith("토큰:")), "")
    try:
        m = json.loads(lines[-1])
    except (ValueError, IndexError):
        die("토큰집계 결과를 못 읽었다: " + out[-200:])
    print(f"{a.번호} 계약 {start} ~ {end}: 직원 실행 {len(ids)}개 — {', '.join(ids)}")
    print(f"실제 시간: {hrs}")
    print(f"토큰: {tok}")
    if a.미리보기:
        print("(--미리보기: 계약을 고치지 않았다)")
    else:
        set_result(cp, {"실제 시간": hrs, "토큰": tok}, after="끝" if has_end else "시작")
        print(f"계약 결과 '실제 시간'·'토큰' 에 적었다: {cp.relative_to(ROOT).as_posix()}")
    print(json.dumps({"에이전트": ids, "시간": m["시간"], "토큰": m["토큰"]}, ensure_ascii=False))


def 무거운_일():
    tool = 자리도구()
    return "\n## 무거운 일\n스레드 수를 코드에서 정한다(기본 2). 브라우저는 한 벌씩 차례로 띄운다. 2분 넘게 코어 3개 이상을 쓰거나 GPU·성능 재기·창이 필요한 일은 " + (
        f"python -X utf8 {tool.as_posix()} 돌리기 --누가 {ROOT.name} --무엇 \"…\" --코어 N [--gpu] [--조용히] [--창] -- <명령> 으로 돌린다. 종료 코드 75 는 멈춤이다: 다시 돌리지 말고 보고한다\n" if tool else
        "자리를 잡고 돌린다(자리.py 돌리기. 이 PC 에 그 도구가 없으면 먼저 주 에이전트에게 묻는다)\n")


def cmd_brief(a):
    t, _ = task(a.번호)
    cp = contract_path(a.번호)
    if not cp:
        die(f"{a.번호} 계약이 없다(먼저 과제.py 시작)")
    g = lambda k: get_contract(cp, k) or "(계약에 없음 — 채운다)"
    rel = cp.relative_to(ROOT).as_posix()
    chk = W / "checks" / t["id"]
    chks = [p.relative_to(ROOT).as_posix() for p in sorted(chk.rglob("*")) if p.is_file()] if chk.exists() else []
    forbid = H.CFG.get("금지명령", [])
    txt = f"""{ROOT}의 과제 {t['id']}({t['name']})를 맡는다. 한국어로 보고한다.

## 먼저 읽을 것
- 계약(정본): {rel} — 합격 기준과 판정은 바꾸지 않는다
- 판정: {', '.join(chks) if chks else '(아직 없음 — 주 에이전트가 쓴 뒤 브리프를 다시 만든다)'} — 읽고 돌리기만 한다(지문으로 대조함)
- 입력 문서: {g('입력(읽을 것)')}

## 목표
{g('목표(한 문장)')}

## 합격 기준
{g('합격 기준(확인 가능한 문장으로)')}

## 검증 명령
{g('검증 명령(무엇을 돌려 무엇을 보는지)')}

## 쓰기 허용 경로(이 밖은 고치지 않는다)
{then(g('쓰기 허용 경로'))}_작업관리/reports/{t['id']}/영수증.md, _작업관리/scratch/{t['id']}/(끝나면 비운다). _작업관리/ 의 PROGRESS.md·docs·tasks·checks 는 주 에이전트 몫

## 하지 않는 것
{g('하지 않는 것(범위 밖)')}

## 금지 명령
설치(pip/npm/winget), git, 외부 전송, 남의 프로세스 끄기{(', ' + ', '.join(forbid)) if forbid else ''}

## 재사용 확인
{g('재사용 확인')}

## 한도
시간 {g('시간 한도')}, 시도 {g('시도 한도')}. 멈출 조건: {g('멈출 조건(이 일이 생기면 묻는다)')}

## 끝낼 때
판정을 마지막으로 돌려 '통과' 확인 → 영수증(_작업관리/docs/영수증_양식.md) '일꾼이 쓰는 칸'에 명령·수치·시도 → '주 에이전트가 쓰는 칸'은 비워 둔다 → 보고: 결과, 수치, 짐작과 한계, 다음 과제에 넘길 것
"""
    heads = template_heads()
    if heads:
        txt = template_brief(t, cp, g, rel, chks, forbid, heads)
    txt += 무거운_일() + 허락받은_절(t["id"])
    out = W / "reports" / t["id"] / "브리프.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(txt, encoding="utf-8")
    print(txt)
    missing = txt.count("(계약에 없음")
    print(f"--- _작업관리/reports/{t['id']}/브리프.md 에 둠" + (f". 계약 빈칸 {missing}개를 채운 뒤 다시 만든다" if missing else ""))


def source_guard():
    if H.decision_source() is not None:
        die(f"결정은 설정 '결정출처' 의 {H.CFG['결정출처']} 에 적는다(현황판은 그 표를 읽기만 한다). 결정기록.md 에 따로 적지 않는다")


def cmd_decide(a):
    source_guard()
    d = Doc(W / "docs" / "결정기록.md")
    nums = [int(m.group(1)) for ln in d.lines for m in [re.match(r"- D-(\d{3}) · ", ln)] if m]
    nid = f"D-{(max(nums) + 1 if nums else 1):03d}"
    who = a.누가 or ("사용자" if a.대기 else "에이전트")
    cells = [nid, NOW.strftime("%Y-%m-%d"), a.결정, a.이유, who] + (["결정 대기"] if a.대기 else [])
    last = max((i for i, ln in enumerate(d.lines) if re.match(r"- D-\d{3} · ", ln)), default=len(d.lines) - 1)
    d.lines.insert(last + 1, "- " + " · ".join(cells))
    d.save()
    print(f"{nid} 적음" + (" (결정 대기 — 현황판·이어하기에 뜬다, 정하면 과제.py 확정)" if a.대기 else ""))
    if a.대기 and not any(re.search(r"(?:추천|권고)(?:은|는|:)\s*\S", x) for x in (a.결정, a.이유)):
        print(f"{nid}: 추천이 없다 — 글에 '추천은 …' 을 적으면 현황판에 [추천대로] 단추가 붙는다(과제.py 확정 {nid} --결정 \"…. 추천은 …\" 로 고칠 수 있다)")
    if a.대기:
        head, _ = H.parse_progress()
        cur = head.get("사용자 결정 대기", "")
        if nid not in cur:
            set_head("사용자 결정 대기", nid if cur in ("", "없음") else f"{cur}, {nid}")


def cmd_confirm(a):
    source_guard()
    d = Doc(W / "docs" / "결정기록.md")
    i = d.find(rf"- {re.escape(a.번호)} · ")
    if i is None:
        die(f"{a.번호} 가 결정기록에 없다")
    parts = d.lines[i][2:].split(" · ")
    if not any(x.strip().startswith("결정 대기") for x in parts):
        die(f"{a.번호} 는 결정 대기가 아니다")
    parts = [x for x in parts if not x.strip().startswith("결정 대기")]
    if a.결정:
        parts[2] = a.결정
    if a.누가 and len(parts) > 4:
        parts[4] = a.누가
    parts[1] = NOW.strftime("%Y-%m-%d")
    d.lines[i] = "- " + " · ".join(parts)
    d.save()
    head, _ = H.parse_progress()
    cur = head.get("사용자 결정 대기", "")
    if a.번호 in cur:
        rest = [x.strip() for x in re.split(r",\s*", cur) if x.strip() and x.strip() != a.번호]
        set_head("사용자 결정 대기", ", ".join(rest) or "없음")
    print(f"{a.번호} 확정(날짜를 오늘로). PROGRESS '사용자 결정 대기' 에 문장으로 적힌 것은 손으로 고친다")


def cmd_tidy(a):
    d = Doc(W / "PROGRESS.md")
    s, e = d.section("지금까지 한 것")
    if s is None:
        die("PROGRESS 에 '## 지금까지 한 것' 이 없다")
    items, tail = [], []          # 항목(이어지는 들여쓴 줄은 앞 항목에 붙인다), 항목 아닌 줄
    for ln in d.lines[s:e]:
        if ln.startswith("- "):
            items.append(ln)
        elif ln.strip() and items and ln[:1].isspace():
            items[-1] += d.nl + ln
        elif ln.strip():
            tail.append(ln)
    if len(items) <= a.남길:
        print(f"지금까지 한 것 {len(items)}줄 — 옮길 것 없음(남길 {a.남길})")
        return
    keyed = sorted(enumerate(items), key=lambda p: (re.match(r"- (\d{4}-\d{2}-\d{2})", p[1]) or [None, ""])[1], reverse=True)
    keep = [x for _, x in keyed[:a.남길]]
    move = [x for _, x in keyed[a.남길:]]
    d.lines[s:e] = [""] + keep + ([""] + tail if tail else []) + [""]
    d.save()
    h = Doc(W / "docs" / "이력.md")
    if not h.lines or h.lines == [""]:
        h.nl = d.nl
        h.lines = ["# 이력", "", "PROGRESS '지금까지 한 것' 에서 옮긴 옛 줄이다(과제.py 정리). 최근 것이 위. 현황판·보고서가 함께 읽는다.", ""]
    first = next((i for i, ln in enumerate(h.lines) if ln.startswith("- ")), len(h.lines))
    old = [ln for ln in h.lines[first:] if ln.startswith("- ")]
    allm = sorted(move + old, key=lambda x: (re.match(r"- (\d{4}-\d{2}-\d{2})", x) or [None, ""])[1], reverse=True)
    h.lines = h.lines[:first] + allm + [""]
    h.save()
    print(f"지금까지 한 것 {len(items)}줄 → {len(keep)}줄(날짜순), {len(move)}줄을 _작업관리/docs/이력.md 로(이력 {len(allm)}줄)")
    report_checks()


def main():
    ap = argparse.ArgumentParser(description="과제 조작(작업분할·계약·PROGRESS·결정기록)")
    ap.add_argument("--루트", help="프로젝트 루트(기본: 이 파일의 위 폴더)")
    sp = ap.add_subparsers(dest="명령", required=True)
    p = sp.add_parser("이어"); p.add_argument("--개수", type=int, default=5); p.set_defaults(f=cmd_resume)
    p = sp.add_parser("시작"); p.add_argument("번호"); p.add_argument("--강제", action="store_true"); p.set_defaults(f=cmd_start)
    p = sp.add_parser("끝"); p.add_argument("번호"); p.add_argument("상태")
    p.add_argument("--에이전트"); p.add_argument("--세션"); p.add_argument("--한줄"); p.add_argument("--시도", type=int)
    p.add_argument("--사람", type=float); p.add_argument("--재측정", action="store_true")
    p.add_argument("--판정생략", action="store_true", help="판정이 아주 길어 따로 돌린 경우(영수증에 따로 적는다)")
    p.add_argument("--커밋안함", action="store_true", help="합격을 커밋하지 않는다")
    p.set_defaults(f=cmd_finish)
    p = sp.add_parser("재현"); p.add_argument("번호"); p.add_argument("--커밋에서", action="store_true"); p.set_defaults(f=cmd_again)
    p = sp.add_parser("커밋"); p.add_argument("번호"); p.set_defaults(f=cmd_commit)
    p = sp.add_parser("다시"); p.add_argument("번호"); p.add_argument("까닭"); p.set_defaults(f=cmd_redo)
    p = sp.add_parser("실측"); p.add_argument("번호"); p.add_argument("--미리보기", action="store_true"); p.set_defaults(f=cmd_measure)
    p = sp.add_parser("브리프"); p.add_argument("번호"); p.set_defaults(f=cmd_brief)
    p = sp.add_parser("결정"); p.add_argument("결정"); p.add_argument("--이유", required=True); p.add_argument("--누가")
    p.add_argument("--대기", action="store_true"); p.set_defaults(f=cmd_decide)
    p = sp.add_parser("확정"); p.add_argument("번호"); p.add_argument("--결정"); p.add_argument("--누가"); p.set_defaults(f=cmd_confirm)
    p = sp.add_parser("정리"); p.add_argument("--남길", type=int, default=15); p.set_defaults(f=cmd_tidy)
    p = sp.add_parser("승인"); p.set_defaults(f=cmd_ok_list)
    ok = p.add_subparsers(dest="할일")
    q = ok.add_parser("더하기"); q.add_argument("무엇"); q.add_argument("--과제", default="없음"); q.add_argument("--종류", required=True)
    q.add_argument("--추천", required=True); q.add_argument("--안하면", required=True); q.add_argument("--누가", choices=["사용자", "총괄", "바깥"]); q.set_defaults(f=cmd_ok_add)
    q = ok.add_parser("모으기"); q.set_defaults(f=cmd_ok_collect)
    q = ok.add_parser("답"); q.add_argument("번호"); q.add_argument("답", choices=list(답말)); q.add_argument("말", nargs="?", default="")
    q.add_argument("--고침", action="store_true"); q.add_argument("--누가", choices=["사용자", "총괄", "바깥"], default="사용자"); q.set_defaults(f=cmd_ok_answer)
    for sub in [*sp.choices.values(), *ok.choices.values()]:   # '과제.py 브리프 T1-02 --루트 <폴더>' 처럼 명령 뒤에 써도 받는다(값은 현황판이 sys.argv 에서 읽는다)
        sub.add_argument("--루트", default=argparse.SUPPRESS, help="프로젝트 루트(앞에 쓴 것과 같다)")
    a = ap.parse_args()
    if a.f in (cmd_start, cmd_redo, cmd_decide, cmd_confirm, cmd_tidy, cmd_ok_add, cmd_ok_collect, cmd_ok_answer):   # PROGRESS·작업분할·승인목록을 고치는 명령. 끝·커밋은 스스로 잠근다
        with 잠금():
            a.f(a)
    else:
        a.f(a)


if __name__ == "__main__":
    main()

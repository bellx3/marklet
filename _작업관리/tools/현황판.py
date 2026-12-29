# -*- coding: utf-8 -*-
"""개발 현황판: 계획·진행 파일을 읽어 현황판.html(덮어쓰는 캐시)을 만든다. 표준 라이브러리만 쓴다.

읽는 것(읽기만 한다): PROGRESS.md, _작업관리/docs/작업분할.md, _작업관리/docs/결정기록.md, _작업관리/tasks/*.md, _작업관리/reports/<과제>/영수증.md, 현황판설정.json(없으면 기본값)
쓰는 것: _작업관리/현황판.html 과 _작업관리/현황판_문서/(캐시)
키트 파일은 모두 프로젝트 루트의 _작업관리/ 하나에 있다(지우면 키트 흔적이 없어진다). 루트에는 현황판.cmd 만 둔다
  python -X utf8 _작업관리/tools/현황판.py                 # 만들기
  python -X utf8 _작업관리/tools/현황판.py --검사          # 만들고, 어긋남이 있으면 종료 코드 1
  python -X utf8 _작업관리/tools/현황판.py --루트 <폴더>   # 다른 프로젝트 루트를 읽는다(기본: 이 파일 기준 ../../)
상태 값은 작업분할.md 의 과제 줄(번호 · 이름 · 선행 · N시간 · 상태 · 기준)이 정본이다.
점검은 두 가지다. 어긋남(파일끼리 안 맞음, --검사 실패)과 주의(PROGRESS 가 길다·순서 등, 실패로 치지 않음).
과제.py·보고서.py 가 이 파일의 읽기 함수를 가져다 쓴다.
"""
키트판 = "2026-12-25"
import html, json, os, re, sys, textwrap
from urllib.parse import quote, unquote
from datetime import datetime
from pathlib import Path

묶음 = "_작업관리"                   # 키트 파일을 모두 담는 폴더(프로젝트 루트 아래)
ROOT = Path(__file__).resolve().parent.parent.parent   # <루트>/_작업관리/tools/현황판.py
if "--루트" in sys.argv:
    ROOT = Path(sys.argv[sys.argv.index("--루트") + 1]).resolve()
W = ROOT / 묶음                   # 작업 기록(PROGRESS·docs·tasks·checks·reports·scratch)과 도구·캐시
OUT = W / "현황판.html"
DOCDIR = W / "현황판_문서"      # 링크된 md 를 읽기 좋게 바꿔 둔 캐시(지우고 다시 만든다)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import 문서보기 as MD

DEFAULT = {
    "제목": "개발 현황",
    "과제번호": r"[A-Z]\d?-\d{2}",   # T0-01, T1-12, G-03 처럼. 바꾸면 작업분할·계약 파일 이름도 같은 꼴로
    "동시허용": [],                   # 같은 단계에서 함께 진행해도 되는 과제(서로 독립인 시험 등)
    "정본링크": [],                   # 페이지 끝에 걸 설계 문서 등(루트 기준 경로)
    "색인": "",                       # (ai 판) 실험 색인 INDEX.md 경로(루트 기준). 있으면 실험 표를 만든다
    "실험폴더": "",                   # (ai 판) 실험 폴더들이 있는 곳(루트 기준)
    "조사폴더": "",                   # (ai 판) 조사 아카이브 폴더(루트 기준, 예 "archive"). 있으면 '조사' 탭을 만든다
    "도구폴더": "",                   # (ai 판) 도구 폴더들이 있는 곳. 각 README 의 '상태:' 줄을 읽는다
    "주제": [],                       # (ai 판) [[주제 이름, 폴더 이름 정규식], ...] 앞에서부터 처음 맞는 것
    "색인예외": {},                   # (ai 판) {폴더: 이유} 색인에 없어도 어긋남으로 세지 않는 폴더
    "결정출처": "",                   # 결정이 이미 적힌 md 표의 경로(루트 기준, 예 "docs/결정사항.md"). 있으면 결정기록.md 대신 그 표(| D번호 | 결정할 것 | … | 기본안 | … |)를 읽는다
    "쓰기정책": "",                   # 직원별 쓰기 정책 json 의 경로(루트 기준) {common:[글롭], agents:{id:{allow:[], deny:[]}}}. 있으면 계약 '- 쓰기 허용 경로:' 가 담당 직원 정책 안인지 점검한다
    "브리프양식": "",                 # 브리프 양식 md 의 경로(루트 기준). 있으면 과제.py 브리프가 그 파일의 '## ' 머리 순서로 만든다
    "이벤트로그": "",                 # 직원(서브에이전트) 실행 이벤트 jsonl 의 경로(루트 기준; 줄마다 {"ev":"SubagentStart","t":UTC ISO,"agent_id":…}). 있으면 과제.py 실측·끝 이 직원 실행을 로그에서 찾는다
    "저장도구": "",                   # 합격 커밋을 하는 저장.py 의 경로. 비우면 과제.py 의 기본 자리
    "등록": "",                       # 합격 커밋을 해도 되는 루트 목록 json(키트 등록.json). 비우면 과제.py 의 기본 자리
    "실행파일": "",                   # 프로젝트가 자기 실행 파일(예 "앱/현황판 열기.cmd")을 따로 두면 그 경로. 있으면 동기화가 루트 현황판.cmd 를 만들지 않는다
    "추가모듈": [],                   # 탭·개요 조각·주의·어긋남을 더하는 모듈 이름들(_작업관리/tools/<이름>.py). 아래 extra_call 참고
}
CFG = dict(DEFAULT)
_cf = W / "현황판설정.json"
if _cf.exists():
    CFG.update(json.loads(_cf.read_text(encoding="utf-8-sig")))

DONE = {"합격"}
SKIP = {"대체"}   # 다른 과제가 대신함: 합계에서 빼고 선행 조건은 채운 것으로 본다
FREE = set(CFG["동시허용"])
ORDER = ["진행", "불합격", "보류", "대기", "합격", "대체", "미계획"]
RESULT = re.compile(r"\s*(불합격|합격|진행|보류|대기|대체)")   # 계약 '- 상태:' 의 첫 낱말('불합격' 을 '합격' 보다 먼저)
PAT = CFG["과제번호"]
ID = re.compile(rf"\b({PAT})\b")
LINE = re.compile(rf"- ({PAT}) · (.+)")
RANGE = re.compile(rf"({PAT})\s*~\s*({PAT})")
FNAME = re.compile(rf"({PAT})(?=[_.])")   # 'T0-01_이름.md' 는 _ 때문에 \b 가 안 맞는다


def esc(s):
    return html.escape(str(s), quote=True)


def read(p):
    return p.read_text(encoding="utf-8-sig") if p.exists() else ""


def mtime(p):
    return datetime.fromtimestamp(p.stat().st_mtime).strftime("%Y-%m-%d %H:%M") if p.exists() else "없음"


# ---------- 작업분할 ----------
PLAN_BAD = []   # 과제 줄처럼 보이는데 모양이 안 맞는 줄(parse_plan 이 채운다)


def parse_plan():
    text = read(W / "docs" / "작업분할.md")
    phases, tasks, summary, cur = [], [], [], None
    PLAN_BAD.clear()
    for no, line in enumerate(text.splitlines(), 1):
        if cur and cur != "진행 순서 요약" and re.match(rf"- ({PAT})\b", line) and not LINE.match(line):
            PLAN_BAD.append(f"작업분할 {no}줄: 과제 줄 모양이 아니다(구분자 ' · '): {line[:60]}")
        if line.startswith("## "):
            cur = line[3:].strip()
            if cur != "진행 순서 요약":
                phases.append({"name": cur, "note": ""})
            continue
        if cur == "진행 순서 요약" and line.startswith("- "):
            summary.append(line[2:])
            continue
        if cur and phases and line and not line.startswith("- ") and not phases[-1]["note"]:
            phases[-1]["note"] = line.strip()
        m = LINE.match(line)
        if not m or not phases:
            continue
        parts = [x.strip() for x in m.group(2).split(" · ")]
        t = {"id": m.group(1), "phase": phases[-1]["name"], "name": parts[0],
             "pre": "", "hours": 0, "status": "미계획", "goal": ""}
        hi = next((i for i, x in enumerate(parts) if re.fullmatch(r"[\d.]+시간(\(.*\))?", x)), None)
        if hi is not None:
            t["hours"] = float(re.match(r"[\d.]+", parts[hi]).group())
            t["pre"] = " · ".join(parts[1:hi])
            rest = parts[hi + 1:]
            if rest and rest[0] in ORDER:
                t["status"] = rest[0]
                rest = rest[1:]
            else:
                PLAN_BAD.append(f"{t['id']}: 작업분할 줄의 상태 칸 '{rest[0] if rest else '빈칸'}' 이 상태 값(대기·진행·합격·불합격·보류·대체)이 아니다")
            t["goal"] = " · ".join(rest)
        else:
            PLAN_BAD.append(f"{t['id']}: 작업분할 줄에 'N시간' 칸이 없어 상태를 못 읽는다")
        t["line"] = no
        tasks.append(t)
    return phases, tasks, summary


def expand_pre(t, tasks):
    """선행 글을 과제 번호 목록으로 푼다. 'T0-01~T0-09', 'G-06~G-10', '위 전부', '없음'."""
    pre, out = t["pre"], []
    if not pre or pre == "없음":
        return out
    if "위 전부" in pre:
        for x in tasks:
            if x["id"] == t["id"]:
                break
            if x["phase"] == t["phase"]:
                out.append(x["id"])
        return out
    for a, b in RANGE.findall(pre):
        pa, na = a.rsplit("-", 1)
        pb, nb = b.rsplit("-", 1)
        if pa == pb:
            out += [f"{pa}-{i:0{len(na)}d}" for i in range(int(na), int(nb) + 1)]
    pre = RANGE.sub("", pre)
    out += ID.findall(pre)
    return out


# ---------- 계약·영수증 ----------
def contracts():
    out = {}
    for p in sorted((W / "tasks").glob("*.md")):
        m = FNAME.match(p.name)
        if not m:
            continue
        txt = read(p)
        res = txt.split("## 결과", 1)[1] if "## 결과" in txt else ""

        def field(k):
            x = re.search(rf"^- {k}:[ \t]*(.*)$", res, re.M)
            return x.group(1).strip() if x else ""
        hrs = re.search(r"([\d.]+)\s*시간", field("실제 시간"))
        tok = field("토큰")
        tt = re.search(r"전체\s*([\d,]+)", tok) or re.match(r"([\d,]+)", tok)
        to = re.search(r"출력\s*([\d,]+)", tok)
        tries = re.match(r"\d+", field("시도"))
        human = re.search(r"([\d.]+)\s*분", field("사람 개입"))
        rs = RESULT.match(field("상태"))
        out[m.group(1)] = {"path": p, "result": field("상태"), "res": rs.group(1) if rs else "",
                           "start": field("시작"), "end": field("끝"), "text": txt,
                           "tries": int(tries.group()) if tries else None,
                           "human": float(human.group(1)) if human else None,
                           "hours": float(hrs.group(1)) if hrs else None,
                           "tok": int(tt.group(1).replace(",", "")) if tt else None,
                           "out": int(to.group(1).replace(",", "")) if to else None}
    return out


def receipts():
    d = W / "reports"
    return {p.parent.name: p for p in d.glob("*/영수증.md")} if d.exists() else {}


def 기록_손상(p):
    """계약·영수증에 기계 출력이 쌓였으면 까닭 한 줄, 아니면 ''. 8자를 넘는 같은 줄이 20번 이상이거나 30KB 를 넘는다."""
    try:
        b = p.read_bytes()
    except OSError:
        return ""
    lines = [x.strip() for x in b.decode("utf-8", "replace").split("\n")]
    same = {}
    for x in lines:
        if len(x) > 8:
            same[x] = same.get(x, 0) + 1
    top = max(same, key=same.get, default="")
    if same.get(top, 0) >= 20:
        return f"같은 줄이 {same[top]}번 있다: '{top[:60]}'"
    if len(b) > 30 * 1024:
        return f"{len(b):,}바이트로 30KB 를 넘는다. 가장 긴 줄: '{max(lines, key=len)[:60]}'"
    return ""


# ---------- PROGRESS ----------
def parse_progress():
    text = read(W / "PROGRESS.md")
    head, sections, cur = {}, {}, None
    for line in text.splitlines():
        if line.startswith("## "):
            cur = line[3:].strip()
            sections[cur] = []
            continue
        if cur is None:
            m = re.match(r"- ([^:]+):\s*(.*)", line)
            if m:
                head[m.group(1).strip()] = m.group(2).strip()
        elif line.startswith("- "):
            sections[cur].append(line[2:])
    return head, sections


def decision_source():
    """설정 '결정출처' 의 절대 경로(없으면 None)."""
    x = str(CFG.get("결정출처") or "").strip()
    return ROOT / x if x else None


def _cut(t, n=170):
    """표 칸 글을 n 자로 자른다(서식 기호가 짝이 안 맞으면 걷는다)."""
    t = re.sub(r"\s+", " ", t).strip()
    if len(t) <= n:
        return t
    t = t[:n].rstrip() + " …"
    if t.count("`") % 2:
        t = t.replace("`", "")
    if t.count("**") % 2:
        t = t.replace("**", "")
    return t


def parse_decisions_table(path):
    """결정출처 md 의 표에서 결정을 읽는다(읽기만). 첫 칸이 `D12`(또는 `D-012`) 꼴인 행이 결정이고 둘째 칸이 결정할 것, '기본안' 칸(머리글 기준, 없으면 넷째 칸)이 이유다.
    '기본안' 칸에 '**결정 대기**' 가 있으면 사람이 정할 결정(pending). 결정할 것 글 안의 첫 날짜(YYYY-MM-DD)를 날짜로 쓴다."""
    out, base = [], 3
    for line in read(path).splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
        if cells and not re.fullmatch(r"D-?\d+", cells[0]):
            if any(c == "기본안" or c.startswith("기본안 ") or c.startswith("기본안(") for c in cells):
                base = next(i for i, c in enumerate(cells) if c.startswith("기본안"))
            continue
        if len(cells) < 2:
            continue
        dm = re.search(r"\d{4}-\d{2}-\d{2}", cells[1])
        out.append({"id": cells[0], "date": dm.group() if dm else "", "what": _cut(cells[1]),
                    "why": _cut(cells[base]) if len(cells) > base else "", "who": "", "replaced": "",
                    "pending": any("**결정 대기**" in c for c in cells[base:base + 1] or cells[2:])})
    return out


def parse_decisions():
    out = []
    src = decision_source()
    if src is not None:
        out += parse_decisions_table(src)
    for line in read(W / "docs" / "결정기록.md").splitlines():
        m = re.match(r"- (D-\d{3}) · ([\d-]+) · (.+)", line)
        if m:
            parts = [x.strip() for x in m.group(3).split(" · ")]
            out.append({"id": m.group(1), "date": m.group(2), "what": parts[0],
                        "why": parts[1] if len(parts) > 1 else "", "who": parts[2] if len(parts) > 2 else "",
                        "replaced": next((x for x in parts[3:] if "대신함" in x), ""),
                        # 다섯째 칸 이후에 '결정 대기' 가 있으면 사람이 정할 결정이다(정하면 그 칸을 지우고 결정 칸을 고친다)
                        "pending": any(x.startswith("결정 대기") for x in parts[3:])})
    return out


# ---------- 승인목록(허락·정할 것) ----------
승인머리 = ("번호", "무엇", "막히는 과제", "종류", "추천", "허락하지 않으면", "누가", "답")
총괄몫 = ("GPU", "CPU", "긴 계산", "포트", "디스크", "범위", "순서", "일꾼", "일꾼 수", "로컬 커밋", "판정", "판정 고치기")   # 종류가 이것만이면 총괄이 정한다
사용자만 = ("푸시", "게시", "제출", "구매", "메일", "삭제", "지우기", "내려받기", "다운로드", "설치", "전송")   # 총괄이 답할 수 없다


def 누가답(적힌, 종류):
    """승인 줄에 답할 사람: '사용자' · '총괄' · '바깥'. 적힌 것이 없거나 모르는 말이면 종류로 보고, 그래도 모르면 사용자다. 통합현황.py 와 같은 규칙."""
    적힌, 종류 = (re.sub(r"[*`]", "", x).strip() for x in (적힌, 종류))
    if 적힌.startswith("바깥"):
        return "바깥"
    if any(x in 종류 for x in 사용자만) or 적힌.startswith("사용자"):
        return "사용자"
    parts = [x.strip() for x in re.split(r"[·,/+]", 종류) if x.strip()]
    return "총괄" if 적힌.startswith("총괄") or not 적힌 and parts and all(x in 총괄몫 for x in parts) else "사용자"


기다림말 = re.compile(r"(직접 답 )?(기다림|대기)")   # 아직 답을 안 적은 꼴(과제.py '승인 답 전부' 가 채워도 되는 것)
# 답 가르기. 통합현황.py 와 같다. 정해진 말과 똑같을 때만(앞뒤 날짜와 '직접 답함:' 은 떼고) 허락·거절이다.
# 조건이나 덧붙임은 ' · ' 뒤에만 적는다. 그 밖은 모두 대기라서, 잘못 읽어도 한 번 더 묻는다.
답꼴 = re.compile(r"(?:(?:\d{4}-\d\d-\d\d|직접 답함?:)\s*)*(?:(허락|추천대로|할 때 확인)|(거절|안 한다|하지 않는다|필요 없어짐|해당 없음))(?: \d{4}-\d\d-\d\d)?(?: · .*)?")
거절말 = ("거절", "안 한다", "하지 않는다", "필요 없어짐", "해당 없음")


def 답_민글(글):
    """별표·백틱을 걷은 글."""
    return re.sub(r"[*`]", "", 글).strip()


def 답_갈래(답, 추천=""):
    """'허락' · '거절' · '대기'. '추천대로' 는 추천이 거절 말로 시작하면 거절."""
    m = 답꼴.fullmatch(답_민글(답))
    if not m:
        return "대기"
    return "거절" if m[2] or m[1] == "추천대로" and 답_민글(추천).startswith(거절말) else "허락"


def 못_읽은_답(r):
    """답 칸에 글이 있는데 정해진 꼴이 아니면 그 글. 빈칸과 '(직접 답) 기다림·대기' 는 ''."""
    return "" if not r["wait"] or r["bad"] or 기다림말.match(답_민글(r["ans"])) else r["ans"]


def 승인_쪼개기(line):
    """표 한 줄을 '|' 로 가른 조각(칸 안의 '\\|' 는 가르지 않는다). '|'.join 하면 원래 줄이다. 첫 조각은 줄 앞, 그다음이 칸."""
    return re.split(r"(?<!\\)\|", line)


def 승인_칸(line):
    x = 승인_쪼개기(line.strip())[1:]
    if x and not x[-1].strip():
        x = x[:-1]
    return [c.strip().replace("\\|", "|") for c in x]


def 승인_과제들(글):
    """'T4-09 앞, T4-11(화면)' → 둘. 범위(T1-01~T1-03)도 푼다. 번호가 없으면 빈 목록."""
    글 = re.sub(r"(?<=[가-힣])(?=[A-Z])|(?<=\d)(?=[가-힣])", " ", 글)
    return list(dict.fromkeys(expand_pre({"pre": 글.strip(), "id": ""}, [])))


def 승인_읽기(lines):
    """'번호'·'답' 칸이 있는 표만 읽는다. (줄 목록, 표 목록). 칸 수가 머리와 다른 줄은 bad(답을 모르니 기다리는 줄로 친다).
    줄의 '갈래'(허락·거절·대기)를 쓰고 답 글을 다시 가르지 않는다. 'wait' 는 갈래가 대기."""
    rows, tables, head, fence = [], [], None, False
    for i, line in enumerate(lines):
        t = line.strip().lstrip("\ufeff")
        if t.startswith(("```", "~~~")):
            fence, head = not fence, None
            continue
        if fence or not t.startswith("|"):
            head = None
            continue
        cells = 승인_칸(t)
        if head is None:
            names = [c.strip("* ") for c in cells]
            head = False   # 승인 표가 아닌 표
            if "번호" in names and "답" in names:
                n = names.index("번호")
                col = lambda *p: next((k for k, x in enumerate(names) if x.startswith(p)), None)
                head = {"n": len(names), "names": names, "end": i,
                        "col": {"id": n, "what": n + 1, "block": col("막히는"), "kind": col("종류"), "rec": col("추천"),
                                "no": col("허락하지", "다른 길"), "who": col("누가"), "ans": names.index("답")}}
                tables.append(head)
            continue
        if not head:
            continue
        head["end"] = i
        if re.fullmatch(r"[|\s:-]+", t) or not any(cells):
            continue
        r = {k: (cells[j] if j is not None and j < len(cells) else "") for k, j in head["col"].items()}
        bad = len(cells) != head["n"]
        갈래 = "대기" if bad else 답_갈래(r["ans"], r["rec"])
        r["적힌누가"] = r["who"]
        r["who"] = 누가답(r["who"], r["kind"] if head["col"]["kind"] is not None else r["what"])
        r.update(at=i, table=head, bad=len(cells) if bad else 0, block=승인_과제들(r["block"]), 갈래=갈래, wait=갈래 == "대기")
        rows.append(r)
    return rows, tables


def 승인목록():
    return 승인_읽기(read(W / "docs" / "승인목록.md").split("\n"))[0]


def 승인_어긋남(rows):
    out, seen = [], set()
    for r in rows:
        if r["bad"]:
            out.append(f"승인목록 {r['at'] + 1}줄 {r['id']}: 칸 수 {r['bad']}개가 머리({r['table']['n']}개)와 다르다")
        if r["id"] and r["id"] in seen:
            out.append(f"승인목록 {r['at'] + 1}줄: 번호 {r['id']} 가 겹친다")
        if not r["bad"] and r["적힌누가"] and not 답_민글(r["적힌누가"]).startswith(r["who"]):
            out.append(f"승인목록 {r['at'] + 1}줄 {r['id']}: 누가 칸의 '{r['적힌누가']}' 대신 {r['who']} 몫으로 본다(총괄·사용자·바깥 중 하나. 내려받기·설치·밖으로 나가는 일은 총괄 몫이 될 수 없다)")
        seen.add(r["id"])
    return out


def history():
    """'지금까지 한 것' + _작업관리/docs/이력.md(정리로 옮긴 옛 줄). [(날짜, 글)] 최근 것이 앞."""
    _, sec = parse_progress()
    rows = list(sec.get("지금까지 한 것", []))
    h = W / "docs" / "이력.md"
    rows += [ln[2:] for ln in read(h).splitlines() if ln.startswith("- ")]
    out = []
    for x in rows:
        m = re.match(r"(\d{4}-\d{2}-\d{2})\s*(.*)", x)
        out.append((m.group(1) if m else "", m.group(2) if m else x))
    return sorted(out, key=lambda r: r[0], reverse=True)


def _kit_mod(name):
    p = Path(__file__).resolve().parent / f"{name}.py"
    if not p.exists():
        return None
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def research_cautions():
    """연구 현황판 키트의 tools/연구점검.py 가 있고 설정에 '색인' 이 있으면 그 주의를 더한다(없으면 빈 목록).
    설정에 '조사폴더' 가 있고 tools/조사탭.py 가 있으면 조사 쪽 주의(빠진 주 등)도 더한다."""
    out = []
    mod = _kit_mod("연구점검") if CFG["색인"] else None
    if mod:
        out += mod.주의(ROOT, CFG)
    sm = _kit_mod("조사탭") if CFG["조사폴더"] else None
    if sm:
        out += sm.주의(ROOT, CFG)
    return out


# ---------- 추가 모듈(설정 '추가모듈') ----------
# 이름마다 _작업관리/tools/<이름>.py 를 불러, 있는 함수만 쓴다(없는 함수는 건너뜀). 인자는 모두 (ROOT, CFG) 뒤에 필요하면 (esc, link, md).
#   탭들(ROOT, CFG, esc, link, md) → [{"이름", "html", "배지"(int), "빨강"(int), "설명", "js"}]   '기록' 탭 앞에 차례로
#   개요(ROOT, CFG, esc, link, md) → html 조각                                                    개요 탭 결정 대기 카드 바로 아래
#   주의(ROOT, CFG) → [str]      어긋남(ROOT, CFG) → [str](--검사 실패에 반영)
# 모듈이 예외를 내도 현황판은 만들고, 주의에 «모듈 <이름> 오류: …» 한 줄(모듈마다 처음 한 번)만 더한다.
_EXTRA = None
EXTRA_ERR = {}   # 모듈 이름 → 오류 글


def extra_mods():
    global _EXTRA
    if _EXTRA is None:
        _EXTRA = []
        for n in CFG.get("추가모듈") or []:
            try:
                m = _kit_mod(n)
            except Exception as e:
                EXTRA_ERR.setdefault(n, f"불러오기 실패 {type(e).__name__}: {e}")
                continue
            if m is None:
                EXTRA_ERR.setdefault(n, f"{묶음}/tools/{n}.py 가 없다")
            else:
                _EXTRA.append((n, m))
    return _EXTRA


def extra_call(func, *args):
    """추가 모듈마다 func(ROOT, CFG, *args) 를 불러 [(모듈 이름, 결과)] 를 낸다. 함수가 없으면 건너뛰고, 예외는 EXTRA_ERR 에 담는다."""
    out = []
    for n, m in extra_mods():
        f = getattr(m, func, None)
        if not callable(f):
            continue
        try:
            out.append((n, f(ROOT, CFG, *args)))
        except Exception as e:
            EXTRA_ERR.setdefault(n, f"{func}: {type(e).__name__}: {e}")
    return out


def extra_cautions():
    """주의 모듈들이 낸 줄 + 모듈 오류 줄(오류는 탭·개요·어긋남 호출이 끝난 뒤에 불러야 다 모인다)."""
    out = []
    for n, r in extra_call("주의"):
        out += [str(x) for x in (r or [])]
    return out


def extra_error_lines():
    return [f"모듈 {n} 오류: {e}" for n, e in EXTRA_ERR.items()]


def cautions(head, sections, decs):
    """실패로 치지 않는 주의: 인계 문서가 길어져 맥락을 잃기 쉬운 것들."""
    out = []
    done = sections.get("지금까지 한 것", [])
    size = len(read(W / "PROGRESS.md"))
    if len(done) > CFG.get("인계줄한도", 30) or size > CFG.get("인계글자한도", 12000):
        out.append(f"PROGRESS 가 길다(지금까지 한 것 {len(done)}줄, {size:,}자): python -X utf8 _작업관리/tools/과제.py 정리 로 옛 줄을 _작업관리/docs/이력.md 로 옮긴다")
    dates = [re.match(r"(\d{4}-\d{2}-\d{2})", x) for x in done]
    seq = [d.group(1) for d in dates if d]
    for i in range(1, len(seq)):
        if seq[i] > max(seq[:i]):
            out.append(f"PROGRESS '지금까지 한 것' 순서: {seq[i]} 줄이 더 옛 줄 아래에 있다(최근 것이 위)")
            break
    long_ = [x for x in done if len(x) > 400]
    if long_:
        out.append(f"PROGRESS '지금까지 한 것' 에 400자 넘는 줄 {len(long_)}개: 상세는 계약 '수치·결론' 에 두고 한 줄로 줄인다")
    rec = receipts()
    for tid, c in contracts().items():   # 닫은 과제만. 열린 과제는 과제.py 끝 이 거절한다
        if c["res"] in ("합격", "불합격", "보류"):
            for name, p in (("계약", c["path"]), ("영수증", rec.get(tid))):
                why = p and 기록_손상(p)
                if why:
                    out.append(f"{tid} {name}: {why}")
    ids = {t["id"] for t in parse_plan()[1]}
    for r in 승인목록():
        gone = [x for x in r["block"] if x not in ids]
        if gone:
            out.append(f"승인목록 {r['id']}: 막는 과제 {', '.join(gone)} 가 작업분할에 없다")
    known = {d["id"] for d in decs}
    if CFG.get("쓰기정책"):
        _, perr = load_policy()
        if perr:
            out.append(perr)
    src = decision_source()
    if src is not None and not src.exists():
        out.append(f"설정 '결정출처' 의 {CFG['결정출처']} 가 없다")
    for k in ("사용자 결정 대기", "다음 행동"):
        for ref in re.findall(r"D-\d{3}", head.get(k, "")):
            if ref not in known:
                out.append(f"PROGRESS '{k}' 의 {ref} 가 결정기록에 없다")
    return out


# ---------- 실험 색인·도구 (ai 판) ----------
IDX_LINE = re.compile(r"- \[([^\]]+)\]\(([^)]*)\) \| ([^|]+) \| (.*)")


def theme_of(exp_id):
    slug = exp_id.split("_", 1)[-1]
    for name, rx in CFG["주제"]:
        if re.search(rx, slug):
            return name
    return "기타"


def parse_index():
    """INDEX.md 한 줄 = 실험 하나(정본은 INDEX.md, 여기서 고치지 않는다)."""
    if not CFG["색인"]:
        return []
    f = ROOT / CFG["색인"]
    out = []
    for line in read(f).splitlines():
        m = IDX_LINE.match(line.rstrip())
        if not m:
            continue
        eid, rel, st, txt = m.group(1), m.group(2), m.group(3).strip(), m.group(4).strip()
        d = re.match(r"(\d\d)(\d\d)(\d\d)_", eid)
        date = f"20{d.group(1)}-{d.group(2)}-{d.group(3)}" if d else ""
        txt_t = re.sub(r"^연구 묶음[:：]\s*", "", txt)   # '연구 묶음:' 머리말은 제목이 못 된다
        cut = re.search(r"[:：] ", txt_t)
        title = txt_t[:cut.start()] if cut and cut.start() <= 90 else (txt_t[:60] + "…" if len(txt_t) > 60 else txt_t)
        out.append({"id": eid, "path": (f.parent / rel).resolve(), "status": st, "date": date,
                    "title": title, "text": txt_t, "theme": theme_of(eid)})
    return out


def parse_tools():
    if not CFG["도구폴더"]:
        return []
    out = []
    for p in sorted((ROOT / CFG["도구폴더"]).glob("*/README.md")):
        lines = read(p).splitlines()
        head = lines[:8]
        st = next((re.sub(r"[*`]", "", re.search(r"상태:\s*([^.(]+)", x).group(1)).strip() for x in head if "상태:" in x), "")
        if st:
            top = lines[:14]
            what = next((m.group(1).strip() for x in top for m in [re.match(r"\s*하는 일\s*[:：]\s*(.+)", x)] if m), "")
            if not what and top and top[0].startswith("#"):          # '# 이름 — 한 줄 설명'
                m = re.match(r"#\s*[^—:：]*?\s[—-]\s+(.+)", top[0])
                what = re.sub(r"\s*\(.*$", "", m.group(1)).strip() if m else ""
            flow = next((m.group(1).strip() for x in top for m in [re.match(r"\s*한눈에\s*[:：]\s*(.+)", x)] if m), "")
            stages = [x.strip() for x in re.split(r"→|->", flow) if x.strip()] if flow else []
            out.append({"name": p.parent.name, "status": st, "path": p, "what": what, "flow": stages})
    return out


def tool_flow(stages):
    """도구의 '입력 → 출력' 을 칸 그림으로(앞 칸은 입력, 마지막 칸은 출력)."""
    if not stages:
        return ""
    cells = []
    for i, x in enumerate(stages):
        cells.append(f"<span class='fc{' fo' if i == len(stages) - 1 and len(stages) > 1 else ''}'>{esc(x)}</span>")
    return "<span class='fl'>" + "<span class='fa'>→</span>".join(cells) + "</span>"


def tool_state(st):
    c = "w" if ("대기" in st or "검증" in st) else "g" if ("사용" in st) else "m"
    return f"<span class='ts t{c}'>{esc(st)}</span>"


# ---------- 점검 ----------
# ---------- 쓰기 정책(설정 '쓰기정책') ----------
def glob_to_regex(g):
    """정책 글롭 → 정규식(훅 guard-agent 와 같은 규칙: '**/' 는 0개 이상의 폴더, '**' 는 무엇이든, '*' 는 한 칸 안, '?' 한 글자, {a,b}). 대소문자를 가리지 않는다."""
    out, depth, i = "", 0, 0
    while i < len(g):
        c = g[i]
        if c == "*":
            if g[i + 1:i + 2] == "*":
                if g[i + 2:i + 3] == "/":
                    out += "(?:.*/)?"
                    i += 2
                else:
                    out += ".*"
                    i += 1
            else:
                out += "[^/]*"
        elif c == "?":
            out += "[^/]"
        elif c == "{":
            out += "(?:"
            depth += 1
        elif c == "}" and depth:
            out += ")"
            depth -= 1
        elif c == "," and depth:
            out += "|"
        else:
            out += re.escape(c)
        i += 1
    return re.compile("^" + out + "$", re.I)


def _expand_braces(p):
    m = re.search(r"\{([^{}]*)\}", p)
    if not m:
        return [p]
    return [x for alt in m.group(1).split(",") for x in _expand_braces(p[:m.start()] + alt + p[m.end():])]


def load_policy():
    """(정책 dict, 오류 글). 설정이 없으면 (None, '')."""
    x = str(CFG.get("쓰기정책") or "").strip()
    if not x:
        return None, ""
    try:
        d = json.loads(read(ROOT / x))
        if not isinstance(d.get("agents"), dict):
            return None, f"설정 '쓰기정책' 의 {x} 에 agents 표가 없다"
        return d, ""
    except (ValueError, OSError) as e:
        return None, f"설정 '쓰기정책' 의 {x} 를 못 읽는다({type(e).__name__})"


def path_allowed(entry, common, rel):
    """정책 표 한 항목(entry)과 공통(common)으로 rel(루트 기준 슬래시 경로)을 쓸 수 있는가. deny 가 먼저다."""
    cands = [rel] if rel.endswith("/") else [rel, rel + "/"]    # 폴더를 가리키는 경로(끝 '/' 없이)도 정책의 'x/**' 에 든다
    hit = lambda gl: any(glob_to_regex(str(g)).match(c) for g in gl or [] for c in cands)
    if hit(entry.get("deny")):
        return False
    return hit(common) or hit(entry.get("allow"))


def value_at(lines, i):
    """'- 키: 값' 줄 i 의 값. 다음 '- ' 줄이나 '#' 머리 앞까지 이어지는 줄(들여 쓴 목록 등)도 함께 읽는다."""
    rest = []
    for ln in lines[i + 1:]:
        if re.match(r"- |#", ln):
            break
        rest.append(ln)
    first = lines[i].split(":", 1)[1].strip() if ":" in lines[i] else ""
    more = textwrap.dedent("\n".join(rest)).strip("\n").rstrip()
    return "\n".join(x for x in (first, more) if x)


def policy_issues(tid, ctext, pol):
    """계약의 '- 쓰기 허용 경로:' 칸 백틱 경로 중 담당 직원의 정책 밖인 것. 담당이 정책의 id 가 아니거나 프로젝트 밖 경로(드라이브·~·..)는 보지 않는다."""
    who = re.search(r"(?m)^- 담당:[ \t]*(.*)$", ctext)
    lines = ctext.replace("\r\n", "\n").split("\n")
    at = next((i for i, x in enumerate(lines) if x.startswith("- 쓰기 허용 경로:")), None)
    if not who or at is None:
        return []
    ids = [a for a in re.split(r"[\s,·/]+", who.group(1).strip().strip("`")) if a in pol["agents"]]
    if not ids:
        return []
    bad = []
    for raw in re.findall(r"`([^`]+)`", value_at(lines, at)):
        raw = raw.strip().replace("\\", "/")
        if not raw or re.search(r"\s", raw) or re.match(r"([A-Za-z]:|/|~|\.\./)", raw):
            continue
        for rel in _expand_braces(raw.removeprefix("./")):
            if not any(path_allowed(pol["agents"][a], pol.get("common"), rel) for a in ids):
                bad.append(rel)
    if not bad:
        return []
    return [f"{tid}: 계약 쓰기 허용 경로가 담당 {'·'.join(ids)} 의 쓰기 정책({CFG['쓰기정책']}) 밖이다 — " + ", ".join(dict.fromkeys(bad))]


def checks(tasks, con, rec, head, exps=()):
    issues = []
    if exps:
        listed = {e["id"] for e in exps}
        base = ROOT / CFG["실험폴더"]
        for d in sorted(base.iterdir()):
            if re.match(r"\d{6}_", d.name) and d.is_dir() and d.name not in listed and d.name not in CFG["색인예외"]:
                issues.append(f"색인 없음: {d.name} 폴더가 INDEX.md 에 없다")
        for e in exps:
            if not e["path"].exists():
                issues.append(f"색인 깨짐: {e['id']} 의 README 경로가 없다")
            if e["status"] not in ("진행", "완료", "폐기", "보류"):
                issues.append(f"색인 상태 값: {e['id']} 의 상태 '{e['status']}' (진행·완료·폐기·보류 중 하나)")
            if e["theme"] == "기타":
                issues.append(f"주제 없음: {e['id']} 가 현황판설정.json 주제에 안 걸린다")
    issues += PLAN_BAD
    issues += 승인_어긋남(승인목록())
    pol, _ = load_policy()
    for _n, r in extra_call("어긋남"):
        issues += [str(x) for x in (r or [])]
    ids = {t["id"] for t in tasks}
    seen = set()
    for t in tasks:
        if t["id"] in seen:
            issues.append(f"{t['id']}: 작업분할에 같은 번호가 두 번 있다({t['line']}줄)")
        seen.add(t["id"])
    for k in con:
        if k not in ids:
            issues.append(f"{k}: _작업관리/tasks/ 에 계약이 있는데 작업분할에 과제 줄이 없다")
    for t in tasks:
        c = con.get(t["id"])
        if t["status"] in ("진행", "합격", "불합격") and not c:
            issues.append(f"{t['id']}: 상태가 '{t['status']}'인데 계약 파일이 없다")
        if t["status"] in DONE | {"불합격"} and t["id"] not in rec:
            issues.append(f"{t['id']}: 상태가 '{t['status']}'인데 _작업관리/reports/{t['id']}/영수증.md 가 없다")
        if c and c["result"] and t["status"] != c["res"]:
            issues.append(f"{t['id']}: 작업분할 상태 '{t['status']}' 와 계약 결과 상태 '{c['result']}' 가 다르다")
        for p in t["prereq"]:
            if p not in ids:
                issues.append(f"{t['id']}: 선행 '{p}' 가 작업분할에 없다")
        if t["status"] in DONE and c and c["hours"] is None:
            issues.append(f"{t['id']}: 합격인데 계약 결과에 '실제 시간'(N시간)이 없다(_작업관리/tools/토큰집계.py)")
        if t["status"] == "진행" and c and not c["start"]:
            issues.append(f"{t['id']}: 진행 중인데 계약 결과에 '시작'이 없다")
        if c and pol and t["status"] not in DONE | SKIP:
            issues += policy_issues(t["id"], c["text"].split("## 결과", 1)[0], pol)
    running = [t["id"] for t in tasks if t["status"] == "진행"]
    now = head.get("진행 중", "")
    named = set(ID.findall(now))
    if set(running) != named and not (not running and now in ("", "없음")):
        issues.append(f"PROGRESS '진행 중'({now or '빈칸'})과 작업분할의 진행 과제({', '.join(running) or '없음'})가 다르다")
    per = {}
    for t in tasks:
        if t["status"] == "진행" and t["id"] not in FREE:
            per.setdefault(t["phase"], []).append(t["id"])
    for ph, ids_ in per.items():
        if len(ids_) > 1:
            issues.append(f"{ph}: 진행 과제가 {len(ids_)}개다({', '.join(ids_)}; 단계·트랙마다 하나, 예외는 현황판설정.json 동시허용)")
    return issues


# ---------- HTML ----------
CSS = """
:root{--bg:#f6f6f3;--card:#fff;--ink:#1d1d1b;--mute:#6b6b66;--line:#e2e1dc;--acc:#2f5d8a;
--ok:#2e7d4f;--run:#b26a00;--bad:#b3261e;--hold:#7a5ea8;--wait:#8a8a84;--skip:#b8b8b2}
@media (prefers-color-scheme:dark){:root{--bg:#18191b;--card:#222326;--ink:#e8e8e4;--mute:#9a9a94;
--line:#34353a;--acc:#7fb0e0;--ok:#5cc08a;--run:#e0a040;--bad:#ef6b60;--hold:#b39ae0;--wait:#8a8a84;--skip:#55554f}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
font:14px/1.55 "Malgun Gothic","Apple SD Gothic Neo",system-ui,sans-serif}
main{max-width:1180px;margin:0 auto;padding:24px 20px 60px}
h1{font-size:22px;margin:0 0 4px}h2{font-size:16px;margin:28px 0 10px}
.sub{color:var(--mute);font-size:12px}
.grid{display:grid;gap:12px}.g2{grid-template-columns:1fr 1fr}.g4{grid-template-columns:repeat(4,1fr)}
@media (max-width:820px){.g2,.g4{grid-template-columns:1fr}}
.card{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:14px 16px}
.card h3{font-size:13px;margin:0 0 6px;color:var(--mute);font-weight:600}
.big{font-size:26px;font-weight:700}.kv div{margin:3px 0}.kv b{display:inline-block;min-width:108px;color:var(--mute);font-weight:600}
.bar{height:8px;background:var(--line);border-radius:4px;overflow:hidden;margin:6px 0 2px}
.bar i{display:block;height:100%;background:var(--ok)}
table{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:8px;overflow:hidden}
th,td{text-align:left;padding:7px 10px;border-bottom:1px solid var(--line);vertical-align:top}
th{font-size:12px;color:var(--mute);font-weight:600;background:transparent;white-space:nowrap}
table.tk{table-layout:fixed}table.tk col.c1{width:64px}table.tk col.c3{width:190px}table.tk col.c4{width:70px}
table.tk col.c5{width:76px}table.tk col.c6{width:120px}
tr:last-child td{border-bottom:0}td.id{white-space:nowrap;font-weight:600}td.h{white-space:nowrap;text-align:right}
.st{display:inline-block;padding:1px 8px;border-radius:10px;font-size:12px;color:#fff;white-space:nowrap}
.s-합격{background:var(--ok)}.s-진행{background:var(--run)}.s-불합격{background:var(--bad)}.s-보류{background:var(--hold)}
.s-대기{background:var(--wait)}.s-대체,.s-미계획{background:var(--skip);color:var(--ink)}
.ready{color:var(--acc);font-weight:600;font-size:12px}.block{color:var(--mute);font-size:12px}
.goal{color:var(--mute);font-size:12.5px}a{color:var(--acc);text-decoration:none}a:hover{text-decoration:underline}
details{margin:8px 0}summary{cursor:pointer;color:var(--mute)}
ul{margin:4px 0;padding-left:20px}li{margin:3px 0}
.warn{border-color:var(--bad)}.warn li{color:var(--bad)}.okmsg{color:var(--ok)}
.filter{margin:6px 0 10px}.filter label{margin-right:12px;font-size:13px;cursor:pointer}
table.ex td{padding:5px 10px}table.ex details{margin:0}table.ex summary{color:var(--ink)}
.fl{display:inline-flex;flex-wrap:wrap;align-items:center;gap:4px}.fc{border:1px solid var(--line);border-radius:6px;padding:1px 8px;background:var(--card);font-size:12.5px}
.fc.fo{border-color:var(--acc);font-weight:600}.fa{color:var(--mute)}.ts{display:inline-block;padding:1px 8px;border-radius:10px;font-size:12px;white-space:nowrap;border:1px solid var(--line)}
.ts.tw{background:#b26a00;color:#fff;border-color:#b26a00}.ts.tg{background:#2e7d4f;color:#fff;border-color:#2e7d4f}
details.th{margin:6px 0}.efilter{margin:6px 0 10px}details.th>summary{padding:6px 2px;font-size:14px}.efilter label{margin-right:12px;font-size:13px;cursor:pointer}.efilter input[type=search]{border:1px solid var(--line);border-radius:6px;background:var(--card);color:var(--ink)}
.detail{margin:6px 0 10px;padding:8px 12px;background:var(--bg);border-radius:6px}
ul.sm{margin:0;padding-left:18px}ul.sm li{margin:4px 0;line-height:1.5}.sm1{line-height:1.6}
code{background:var(--bg);padding:0 4px;border-radius:3px;font:12.5px Consolas,monospace}
.dec td:first-child{white-space:nowrap}.repl{color:var(--mute);text-decoration:line-through}
.ask{border-color:var(--run);margin:14px 0 0}.ask h3{color:var(--run)}.caut li{color:var(--run)}
@media print{:root{--bg:#fff;--card:#fff;--ink:#000;--mute:#555;--line:#ccc}
 .filter,.efilter{display:none}main{max-width:none;padding:0}.card,table,tr{break-inside:avoid}
 .st{-webkit-print-color-adjust:exact;print-color-adjust:exact}a{color:inherit}}
@page{size:A4;margin:14mm 12mm}
"""

CSS += """
.tabs{position:sticky;top:0;z-index:5;display:flex;gap:2px;flex-wrap:wrap;background:var(--bg);padding:10px 0 0;border-bottom:1px solid var(--line);margin:14px 0 6px}
.tabs a{padding:7px 14px;border:1px solid transparent;border-bottom:0;border-radius:8px 8px 0 0;color:var(--mute);font-weight:600;cursor:pointer}
.tabs a.on{background:var(--card);border-color:var(--line);color:var(--ink);margin-bottom:-1px}
.tabs a:hover{text-decoration:none;color:var(--ink)}
.bd{display:inline-block;min-width:18px;padding:0 6px;margin-left:4px;border-radius:9px;font-size:11px;line-height:17px;text-align:center;color:#fff;background:var(--wait);font-weight:600}
.bd.r{background:var(--bad)}.bd.o{background:var(--run)}.bd.a{background:var(--acc)}.bd.g{background:var(--ok)}
.tab{display:none}.tab.on{display:block}.tab>h2:first-child{margin-top:14px}
.card.go{cursor:pointer;transition:border-color .15s}.card.go:hover{border-color:var(--acc)}
[data-go]{cursor:pointer}[data-go]:hover b{color:var(--acc)}
.flash{animation:fl 1.8s ease}@keyframes fl{0%,45%{background:color-mix(in srgb,var(--acc) 24%,transparent)}100%{background:transparent}}
.tools{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:6px 0 10px}.tools .filter{margin:0}
button.b{font:inherit;font-size:12.5px;padding:3px 10px;border:1px solid var(--line);border-radius:6px;background:var(--card);color:var(--ink);cursor:pointer}
button.b:hover{border-color:var(--acc)}button.b.on{background:var(--acc);color:#fff;border-color:var(--acc)}
.seg{display:inline-flex}.seg button.b{border-radius:0;margin-left:-1px}.seg button.b:first-child{border-radius:6px 0 0 6px}.seg button.b:last-child{border-radius:0 6px 6px 0}
.flow{overflow:auto;background:var(--card);border:1px solid var(--line);border-radius:8px;padding:8px;margin:6px 0 14px}
.flow h3{font-size:13px;margin:2px 4px 6px;color:var(--mute)}
.flow svg{display:block}.flow svg text{font-size:12px;font-family:"Malgun Gothic",system-ui,sans-serif;fill:var(--ink)}
.nd rect{fill:var(--card);stroke:var(--wait);stroke-width:1.5}.nd .t2{fill:var(--mute);font-size:11px}
.nd.lk{cursor:pointer}.nd.lk:hover rect{stroke-width:3}
.nd.s-합격 rect{stroke:var(--ok);fill:color-mix(in srgb,var(--ok) 13%,var(--card))}
.nd.s-진행 rect{stroke:var(--run);fill:color-mix(in srgb,var(--run) 16%,var(--card))}
.nd.s-불합격 rect{stroke:var(--bad);fill:color-mix(in srgb,var(--bad) 12%,var(--card))}
.nd.s-보류 rect{stroke:var(--hold);fill:color-mix(in srgb,var(--hold) 13%,var(--card))}
.nd.s-대체 rect{stroke:var(--skip)}.nd.s-대체 text{fill:var(--mute)}
.nd.rdy rect{stroke:var(--acc);stroke-width:3}.nd.blk rect{stroke-dasharray:5 3}
.nd.ext rect{stroke-dasharray:2 3;fill:transparent}.nd.ext text{fill:var(--mute)}
.nd.g0 rect{stroke:#2f5d8a;fill:color-mix(in srgb,#2f5d8a 12%,var(--card))}.nd.g1 rect{stroke:#2e7d4f;fill:color-mix(in srgb,#2e7d4f 12%,var(--card))}
.nd.g2 rect{stroke:#b26a00;fill:color-mix(in srgb,#b26a00 12%,var(--card))}.nd.g3 rect{stroke:#7a5ea8;fill:color-mix(in srgb,#7a5ea8 12%,var(--card))}
.nd.g4 rect{stroke:#b3261e;fill:color-mix(in srgb,#b3261e 10%,var(--card))}.nd.g5 rect{stroke:#3a8c8c;fill:color-mix(in srgb,#3a8c8c 12%,var(--card))}
.ed{fill:none;stroke:var(--mute);stroke-width:1.2;opacity:.75}.ed.bk{stroke-dasharray:5 4}
.el{font-size:11px!important;fill:var(--mute)!important;paint-order:stroke;stroke:var(--card);stroke-width:4px}
.legend{font-size:12px;color:var(--mute);margin:2px 4px 6px}.legend i{display:inline-block;width:12px;height:12px;border-radius:3px;border:2px solid;vertical-align:-2px;margin:0 4px 0 10px}
.rp{display:grid;grid-template-columns:120px 1fr;gap:10px 14px;align-items:center}
select,input[type=date]{font:inherit;font-size:13px;padding:3px 6px;border:1px solid var(--line);border-radius:6px;background:var(--card);color:var(--ink);max-width:100%}
pre.cmd{white-space:pre-wrap;word-break:break-all;background:var(--bg);padding:8px 10px;border-radius:6px;font:12.5px Consolas,monospace;margin:8px 0 0}
.toast{position:fixed;bottom:18px;left:50%;transform:translateX(-50%);background:var(--ink);color:var(--bg);padding:8px 14px;border-radius:8px;font-size:13px;opacity:0;transition:opacity .2s;pointer-events:none;max-width:90vw;z-index:9}
.toast.on{opacity:.95}.miss,.miss a{color:var(--mute)}
.prose p{margin:4px 0 8px}.prose h3{font-size:14px;color:var(--ink);margin:10px 0 4px}
@media print{.tabs,.tools,.toast,.vw{display:none!important}.tab{display:block!important}#v-list{display:block!important}#v-flow{display:none!important}}
"""

JS = """
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
function tab(t,keep){const s=document.getElementById('tab-'+t);if(!s)return false;
 $$('.tab').forEach(x=>x.classList.toggle('on',x===s));$$('.tabs a').forEach(a=>a.classList.toggle('on',a.dataset.t===t));
 if(!keep)history.replaceState(null,'','#'+encodeURIComponent(t));return true}
$$('.tabs a').forEach(a=>a.addEventListener('click',e=>{e.preventDefault();tab(a.dataset.t);scrollTo(0,0)}));
function flash(el){el.classList.remove('flash');void el.offsetWidth;el.classList.add('flash');
 const y=el.getBoundingClientRect().top+scrollY-($('.tabs')?$('.tabs').offsetHeight+8:0);scrollTo({top:y,behavior:'smooth'})}
function view(v){$$('.vw button').forEach(b=>b.classList.toggle('on',b.dataset.v===v));
 const l=$('#v-list'),f=$('#v-flow');if(l)l.style.display=v==='list'?'':'none';if(f)f.style.display=v==='flow'?'':'none'}
function goPh(i){tab('과제');const fl=$('#v-flow')&&$('#v-flow').style.display!=='none';
 const el=document.getElementById((fl?'fl-':'ph-')+i);if(!el)return;if(el.tagName==='DETAILS')el.open=true;flash(el)}
function goTask(id){if(!tab('과제'))return;view('list');const tr=document.getElementById('tk-'+id);if(!tr)return;
 const cb=$$('.filter input').find(c=>c.value===tr.dataset.st);if(cb&&!cb.checked){cb.checked=true;filt()}
 const d=tr.closest('details');if(d)d.open=true;flash(tr)}
function filt(){const on=$$('.filter input:checked').map(x=>x.value);
 $$('tr[data-st]').forEach(tr=>tr.style.display=on.includes(tr.dataset.st)?'':'none');
 $$('.nd[data-st]').forEach(g=>g.style.opacity=on.includes(g.dataset.st)?1:.2)}
$$('.filter input').forEach(cb=>cb.addEventListener('change',filt));
function allSt(){const cs=$$('.filter input');const v=!cs.every(c=>c.checked);cs.forEach(c=>c.checked=v);filt()}
function allPh(){const ds=$$('#v-list details.ph');const v=!ds.every(d=>d.open);ds.forEach(d=>d.open=v)}
document.addEventListener('click',e=>{const g=e.target.closest('[data-go]');if(g){e.preventDefault();goTask(g.dataset.go);return}
 const p=e.target.closest('[data-ph]');if(p){e.preventDefault();goPh(p.dataset.ph)}});
function toast(t){const x=$('#toast');x.textContent=t;x.classList.add('on');clearTimeout(x._t);x._t=setTimeout(()=>x.classList.remove('on'),3200)}
function copy(t,say){const done=()=>toast(say||'복사함. 프로젝트 루트의 터미널에 붙여 넣어 돌린다');
 function old(){const a=document.createElement('textarea');a.value=t;document.body.appendChild(a);a.select();
  let ok=false;try{ok=document.execCommand('copy')}catch(e){}a.remove();ok?done():prompt('복사해서 쓴다',t)}
 if(navigator.clipboard&&window.isSecureContext)navigator.clipboard.writeText(t).then(done,old);else old()}
const BASE='python -X utf8 _작업관리/tools/보고서.py ';
function rep(k,ext){let c=BASE+k;
 if(k==='단계')c+=' "'+$('#r-ph').value.replace(/"/g,'')+'"';
 if(k==='과제')c+=' '+$('#r-tk').value;
 if(k==='연구'&&!ext&&$('#r-dt')&&$('#r-dt').checked)c+=' --상세';
 if(k==='기간')c+=' --부터 '+$('#r-from').value+' --까지 '+$('#r-to').value;
 c+=' --열기'+(ext?' --외부':'');copy(c);$('#r-last').textContent=c}
$$('[data-rep]').forEach(b=>b.addEventListener('click',()=>rep(b.dataset.rep,b.dataset.ext==='1')));
$$('[data-copy]').forEach(b=>b.addEventListener('click',()=>copy(b.dataset.copy)));
$$('[data-ans]').forEach(b=>b.addEventListener('click',()=>copy(b.dataset.ans,'복사함. 이 프로젝트를 맡은 대화(또는 총괄)에 붙여 넣는다')));
function ex(){const q=(document.getElementById('q')||{value:''}).value.toLowerCase().trim();
 const on=[...document.querySelectorAll('.ef:checked')].map(x=>x.value);
 const ed=document.getElementById('ed'),n=ed&&ed.value?+ed.value:0,cut=n?new Date(Date.now()-n*864e5).toISOString().slice(0,10):'';
 let shown=0;
 document.querySelectorAll('tr.er').forEach(tr=>{const ok=on.includes(tr.dataset.st)&&(!q||tr.dataset.h.includes(q))&&(!cut||tr.dataset.d>=cut);tr.style.display=ok?'':'none';if(ok)shown++});
 document.querySelectorAll('details.th').forEach(d=>{const n=[...d.querySelectorAll('tr.er')].filter(t=>t.style.display!=='none').length;d.style.display=n?'':'none';if(q&&n)d.open=true;});
 const c=document.getElementById('ecnt');if(c)c.textContent=shown+'건 표시/'+document.querySelectorAll('tr.er').length}
function exSt(){const cs=[...document.querySelectorAll('.ef')];const v=!cs.every(c=>c.checked);cs.forEach(c=>c.checked=v);ex()}
function exOpen(){document.querySelectorAll('.ef').forEach(c=>c.checked=(c.value==='진행'||c.value==='보류'));ex()}
function exTh(){const ds=[...document.querySelectorAll('details.th')].filter(d=>d.style.display!=='none');const v=!ds.every(d=>d.open);ds.forEach(d=>d.open=v)}
function exSm(){const ds=[...document.querySelectorAll('tr.er')].filter(t=>t.style.display!=='none').map(t=>t.querySelector('details')).filter(Boolean);const v=!ds.every(d=>d.open);
 ds.forEach(d=>{d.open=v;if(v){const th=d.closest('details.th');if(th)th.open=true}})}
function exReset(){const q=document.getElementById('q');if(q)q.value='';const ed=document.getElementById('ed');if(ed)ed.value='';
 document.querySelectorAll('.ef').forEach(c=>c.checked=true);ex()}
document.querySelectorAll('.ef').forEach(x=>x.addEventListener('change',ex));
const _q=document.getElementById('q');if(_q)_q.addEventListener('input',ex);const _ed=document.getElementById('ed');if(_ed)_ed.addEventListener('change',ex);ex();
addEventListener('beforeprint',()=>document.querySelectorAll('details').forEach(d=>{d.dataset.was=d.open;d.open=true}));
addEventListener('afterprint',()=>document.querySelectorAll('details').forEach(d=>{d.open=d.dataset.was==='true'}));
function fromHash(){const h=decodeURIComponent(location.hash.slice(1));if(!tab(h,true)){const a=$('.tabs a');if(a)tab(a.dataset.t,true)}}
fromHash();addEventListener('hashchange',fromHash);
"""


def km(n):
    if n is None:
        return ""
    return f"{n/1e6:.1f}M" if n >= 1e6 else (f"{n/1e3:.0f}k" if n >= 1e3 else str(n))


def actual(ts, con):
    """과제 묶음의 실측 합: (시간, 전체 토큰, 출력 토큰, 잰 과제 수)."""
    cs = [con[t["id"]] for t in ts if t["id"] in con and con[t["id"]]["hours"] is not None]
    return (sum(c["hours"] for c in cs), sum(c["tok"] or 0 for c in cs), sum(c["out"] or 0 for c in cs), len(cs))


def actual_cell(c):
    if not c or c["hours"] is None:
        return ""
    return f"<div class='sub'>실측 {c['hours']:.1f}</div><div class='sub'>{km(c['tok'])}</div>"


REG, QUEUE = {}, []


def md(x):
    """짧은 글 안의 `코드`·**굵게**·링크를 서식으로."""
    return MD.inline(x)


def rel_href(target, base):
    try:
        return quote(Path(os.path.relpath(target, base)).as_posix(), safe="/:#")
    except ValueError:           # 드라이브가 다르면 절대 경로
        return Path(target).resolve().as_uri()


def doc_out(p):
    p = Path(p).resolve()
    k = str(p).lower()
    if k not in REG:
        name = f"{p.parent.name}__{p.stem}.html"
        if any(v.name == name for v in REG.values()):
            import hashlib
            name = f"{p.parent.name}__{p.stem}_{hashlib.sha1(k.encode()).hexdigest()[:6]}.html"
        REG[k] = DOCDIR / name
        QUEUE.append(p)
    return REG[k]


def link(p, label):
    """md 는 렌더한 쪽으로, 그 밖은 원본으로 건다."""
    p = Path(p)
    if p.suffix.lower() == ".md" and p.exists():
        return f'<a href="{esc(rel_href(doc_out(p), W))}">{esc(label)}</a>'
    return f'<a href="{esc(rel_href(p, W))}">{esc(label)}</a>'


def render_docs(limit=1500):
    """대기열의 md 를 html 로 바꾼다. 문서 안의 다른 md 링크도 따라간다(깊이 제한 없음, 개수 제한만)."""
    DOCDIR.mkdir(exist_ok=True)
    for f in DOCDIR.glob("*.html"):
        f.unlink()
    n = 0
    while QUEUE and n < limit:
        p = QUEUE.pop(0)
        if p.stat().st_size > 2_000_000:
            continue

        def resolve(href, p=p):
            if re.match(r"(https?|mailto):", href) or href.startswith("#"):
                return href
            h0, _, frag = href.partition("#")
            t = Path(unquote(h0)) if re.match(r"[A-Za-z]:[\\/]", unquote(h0)) else (p.parent / unquote(h0))
            if not t.exists():
                return None
            if t.suffix.lower() == ".md" and t.is_file() and t.stat().st_size <= 2_000_000:
                return rel_href(doc_out(t), DOCDIR) + ("#" + frag if frag else "")
            return rel_href(t, DOCDIR)
        title = f"{p.parent.name} / {p.name}"
        page = MD.page(read(p), title, rel_href(OUT, DOCDIR), "현황판", rel_href(p, DOCDIR), p.name, resolve)
        REG[str(p.resolve()).lower()].write_text(page, encoding="utf-8")
        n += 1
    return n, len(QUEUE)


def split_top(s, seps):
    """괄호 밖에서만 seps 로 나눈다."""
    out, cur, d, i = [], "", 0, 0
    while i < len(s):
        ch = s[i]
        if ch in "([{«":
            d += 1
        elif ch in ")]}»":
            d = max(0, d - 1)
        hit = next((x for x in seps if d == 0 and s.startswith(x, i)), None)
        if hit:
            cur += hit.rstrip() if hit.endswith(" ") and hit != ", " else (hit if hit != ", " else ",")
            out.append(cur.strip()); cur = ""; i += len(hit); continue
        cur += ch; i += 1
    if cur.strip():
        out.append(cur.strip())
    return out


def fmt_summary(text):
    """INDEX 한 줄 요약(긴 한 문단)을 문장·항목 단위 목록으로."""
    parts = []
    for sent in split_top(text, [". "]):
        if len(sent) > 110:
            parts += split_top(sent, ["; ", ", "])
        else:
            parts.append(sent)
    parts = [x.rstrip(',;') for x in parts]
    merged = []
    for x in parts:                      # 너무 짧은 토막은 앞에 붙인다
        if merged and len(x) < 14:
            merged[-1] += " " + x
        else:
            merged.append(x)
    if len(merged) <= 1:
        return f"<div class='sm1'>{md(text)}</div>"
    li = []
    for x in merged:
        m = re.match(r"^([^:：()]{1,28}?)[:：]\s+(.*)$", x) or re.match(r"^([^:：()\s][^:：()]{0,22})(\(.*)$", x)
        li.append(f"<li><b>{esc(m.group(1))}</b> {md(m.group(2))}</li>" if m else f"<li>{md(x)}</li>")
    return "<ul class='sm'>" + "".join(li) + "</ul>"


# ---------- 흐름도(SVG, 표준 라이브러리만) ----------
def tw(s, size=12):
    """글 폭 어림(px): 한글·한자 폭은 글자 크기, 그 밖은 0.6배"""
    return sum(size if ord(c) > 0x2E80 else size * 0.6 for c in s)


def cut(s, px, size=12):
    if tw(s, size) <= px:
        return s
    out = ""
    for c in s:
        if tw(out + c + "…", size) > px:
            return out + "…"
        out += c
    return out


def flow_svg(nodes, edges, maxw=190):
    """층을 나눈 왼쪽→오른쪽 흐름도.
    nodes: [{"id", "t1", "t2", "cls", "go"(눌렀을 때 갈 과제, 없으면 None), "tip"}], edges: [(보내는 id, 받는 id, 라벨)]"""
    ids = [n["id"] for n in nodes]
    N = {n["id"]: n for n in nodes}
    succ = {i: [] for i in ids}
    pred = {i: [] for i in ids}
    E = [(a, b, l) for a, b, l in edges if a in N and b in N and a != b]
    for a, b, _ in E:
        succ[a].append(b); pred[b].append(a)
    dag = {n: [] for n in ids}             # 적힌 순서대로 변을 더하고, 고리를 닫는 변은 '되돌아가는 변' 으로 뺀다
    back_ = set()

    def reach(a, b):
        seen, st = {a}, [a]
        while st:
            x = st.pop()
            if x == b:
                return True
            for y in dag[x]:
                if y not in seen:
                    seen.add(y); st.append(y)
        return False
    for k, (a, b, _) in enumerate(E):
        if reach(b, a):
            back_.add(k)
        else:
            dag[a].append(b)
    indeg = {n: 0 for n in ids}
    for a in ids:
        for b in dag[a]:
            indeg[b] += 1
    layer, q = {n: 0 for n in ids}, [n for n in ids if indeg[n] == 0]
    while q:                               # 가장 긴 경로로 층(위상 순서)
        a = q.pop(0)
        for b in dag[a]:
            layer[b] = max(layer[b], layer[a] + 1); indeg[b] -= 1
            if indeg[b] == 0:
                q.append(b)
    L = max(layer.values(), default=0) + 1
    cols = [[n for n in ids if layer[n] == k] for k in range(L)]
    for _ in range(4):                    # 무게중심으로 층 안 순서를 고른다(교차 줄이기)
        for k in range(1, L):
            idx = {n: i for i, n in enumerate(cols[k - 1])}
            was = {n: i for i, n in enumerate(cols[k])}
            cols[k].sort(key=lambda n: sum(idx[p] for p in pred[n] if p in idx) / max(1, sum(1 for p in pred[n] if p in idx))
                         if any(p in idx for p in pred[n]) else was[n])
        for k in range(L - 2, -1, -1):
            idx = {n: i for i, n in enumerate(cols[k + 1])}
            was = {n: i for i, n in enumerate(cols[k])}
            cols[k].sort(key=lambda n: sum(idx[s] for s in succ[n] if s in idx) / max(1, sum(1 for s in succ[n] if s in idx))
                         if any(s in idx for s in succ[n]) else was[n])
    H, GY, PAD = 40, 12, 10
    GX = 56 if not any(l for _, _, l in E) else int(min(150, max(90, max(tw(l, 11) for _, _, l in E if l) + 20)))
    w = {n: min(maxw, max(tw(N[n]["t1"]) , tw(N[n]["t2"], 11)) + 22) for n in ids}
    colw = [max((w[n] for n in c), default=60) for c in cols]
    colh = [len(c) * (H + GY) - GY for c in cols]
    tall = max(colh, default=0)
    xy, x = {}, PAD
    for k, c in enumerate(cols):
        y = PAD + (tall - colh[k]) / 2
        for n in c:
            w[n] = colw[k]                 # 같은 층은 같은 폭(줄 맞춤)
            xy[n] = (x, y)
            y += H + GY
        x += colw[k] + GX
    W_, H_ = x - GX + PAD, tall + 2 * PAD
    o = [f"<svg width='{W_:.0f}' height='{H_:.0f}' viewBox='0 0 {W_:.0f} {H_:.0f}' xmlns='http://www.w3.org/2000/svg'>"
         "<defs><marker id='ar' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='7' markerHeight='7' orient='auto-start-reverse'>"
         "<path d='M0,0L10,5L0,10z' fill='currentColor' opacity='.6'/></marker></defs>"]
    for k, (a, b, lab) in enumerate(E):
        (x1, y1), (x2, y2) = xy[a], xy[b]
        back = k in back_ or layer[b] <= layer[a]
        sx, sy, ex_, ey = x1 + w[a], y1 + H / 2, x2, y2 + H / 2
        if back:
            sx, ex_ = x1 + w[a] / 2, x2 + w[b] / 2
            sy, ey = y1 + H, y2 + H
            mid = max(sy, ey) + 26
            d = f"M{sx:.0f},{sy:.0f} C{sx:.0f},{mid:.0f} {ex_:.0f},{mid:.0f} {ex_:.0f},{ey:.0f}"
        else:
            dx = max(24, (ex_ - sx) / 2)
            d = f"M{sx:.0f},{sy:.0f} C{sx + dx:.0f},{sy:.0f} {ex_ - dx:.0f},{ey:.0f} {ex_:.0f},{ey:.0f}"
        o.append(f"<path class='ed{' bk' if back else ''}' d='{d}' marker-end='url(#ar)' style='color:var(--mute)'/>")
        if lab:
            o.append(f"<text class='el' x='{(sx + ex_) / 2:.0f}' y='{(sy + ey) / 2 - 4:.0f}' text-anchor='middle'>{esc(cut(lab, 120, 11))}</text>")
    for n in ids:
        x0, y0 = xy[n]
        d = N[n]
        go = f" data-go='{esc(d['go'])}'" if d.get("go") else ""
        st = f" data-st='{esc(d['st'])}'" if d.get("st") else ""
        o.append(f"<g class='nd {d.get('cls', '')}{' lk' if go else ''}'{go}{st}><title>{esc(d.get('tip') or d['t1'])}</title>"
                 f"<rect x='{x0:.0f}' y='{y0:.0f}' width='{w[n]:.0f}' height='{H}' rx='6'/>")
        if d["t2"]:
            o.append(f"<text x='{x0 + 10:.0f}' y='{y0 + 16:.0f}' font-weight='600'>{esc(cut(d['t1'], w[n] - 18))}</text>"
                     f"<text class='t2' x='{x0 + 10:.0f}' y='{y0 + 32:.0f}'>{esc(cut(d['t2'], w[n] - 18, 11))}</text></g>")
        else:
            o.append(f"<text x='{x0 + 10:.0f}' y='{y0 + 25:.0f}' font-weight='600'>{esc(cut(d['t1'], w[n] - 18))}</text></g>")
    o.append("</svg>")
    return "".join(o)


# ---------- 프로젝트 한눈에(_작업관리/docs/프로젝트.md) ----------
PROJ = None   # parse_project 가 채운다


def parse_project():
    """소개·기술 스택·구성도·문서 목록. 없으면 None."""
    p = W / "docs" / "프로젝트.md"
    if not p.exists():
        return None
    secs, cur = {}, None
    for line in read(p).splitlines():
        m = re.match(r"##\s+(.+?)\s*$", line)
        if m:
            cur = m.group(1); secs[cur] = []
        elif cur:
            secs[cur].append(line)
    out = {"path": p, "secs": secs, "stack": [], "nodes": [], "edges": [], "groups": {}, "docs": []}
    for k, v in secs.items():
        if "스택" in k:
            out["stack"] = [(m.group(1).strip(), m.group(2).strip()) for x in v
                            if (m := re.match(r"\s*-\s*([^:：]+)[:：]\s*(.*)$", x)) and m.group(2).strip()
                            and not m.group(2).strip().startswith("<")]
        if "구성" in k:
            txt = "\n".join(v)
            m = re.search(r"```\s*구성\s*\n(.*?)```", txt, re.S)
            nodes = []
            for ln in (m.group(1).splitlines() if m else []):
                ln = ln.strip()
                if not ln or ln.startswith("#"):
                    continue
                g = re.match(r"@\s*([^=]+?)\s*=\s*(.+)$", ln)
                if g:
                    for x in g.group(2).split(","):
                        out["groups"][x.strip()] = g.group(1).strip()
                        nodes.append(x.strip())
                    continue
                e = re.match(r"(.+?)\s*->\s*(.+?)(?:\s*[:：]\s*(.*))?$", ln)
                if e:
                    a, b = e.group(1).strip(), e.group(2).strip()
                    nodes += [a, b]; out["edges"].append((a, b, (e.group(3) or "").strip()))
                else:
                    nodes.append(ln)
            out["nodes"] = list(dict.fromkeys(nodes))
        if k.startswith("문서"):
            for x in v:
                m = re.match(r"\s*-\s*([^:：]+)[:：]\s*(?:`([^`]*)`|(.*?))\s*(?:\s·\s+(.*))?\s*$", x)
                if m:
                    out["docs"].append((m.group(1).strip(), (m.group(2) if m.group(2) is not None else m.group(3)).strip(), (m.group(4) or "").strip()))
    return out


def md_block(text, base):
    """md 조각을 html 로(링크는 base 기준 파일로, md 는 렌더한 쪽으로)."""
    def lk(h):
        if re.match(r"(https?|mailto):", h) or h.startswith("#"):
            return h
        t = base / unquote(h.split("#")[0])
        if not t.exists():
            return None
        return rel_href(doc_out(t), W) if t.suffix.lower() == ".md" else rel_href(t, W)
    return MD.body(text, link=lk)[0]


OKS, MISS = '<span class="st s-합격">있음</span>', '<span class="st s-대기">아직 없음</span>'
PEND = ' <span class="bd o">결정 대기</span>'


def project_tab(pj):
    o = []
    if not pj:
        o.append("<div class='card'><h3>프로젝트 한눈에</h3><p>_작업관리/docs/프로젝트.md 가 없다. 키트 양식(양식/_작업관리/docs/프로젝트.md)을 복사해 "
                 "소개·기술 스택·구성도·문서 목록을 채우면 이 탭에 보인다.</p></div>")
        return "".join(o), 0
    secs = pj["secs"]
    intro = next((k for k in secs if "소개" in k), None)
    o.append("<div class='grid g2'>")
    o.append(f"<div class='card prose'><h3>소개</h3>{md_block(chr(10).join(secs[intro]), pj['path'].parent) if intro else '<span class=sub>없음</span>'}</div>")
    o.append("<div class='card'><h3>기술 스택</h3>" + ("<div class='kv'>" + "".join(
        f"<div><b>{esc(k)}</b> {md(v)}</div>" for k, v in pj["stack"]) + "</div>" if pj["stack"] else "<span class='sub'>아직 안 채움</span>") + "</div>")
    o.append("</div>")
    if pj["nodes"]:
        gs = list(dict.fromkeys(pj["groups"].values()))
        gi = {g: i % 6 for i, g in enumerate(gs)}
        nodes = [{"id": n, "t1": n, "t2": "", "cls": f"g{gi[pj['groups'][n]]}" if n in pj["groups"] else ""} for n in pj["nodes"]]
        legend = "".join(f"<i class='g{gi[g]}' style='border-color:{['#2f5d8a', '#2e7d4f', '#b26a00', '#7a5ea8', '#b3261e', '#3a8c8c'][gi[g]]}'></i>{esc(g)}" for g in gs)
        o.append("<h2>구성도</h2><div class='flow'>" + (f"<div class='legend'>{legend}</div>" if gs else "")
                 + flow_svg(nodes, pj["edges"], maxw=220) + "</div>")
    miss = 0
    if pj["docs"]:
        rows = []
        for kind, path, memo in pj["docs"]:
            f = (ROOT / path) if path and path not in ("없음", "-") else None
            ok = f is not None and f.exists()
            miss += not ok
            cell = link(f, path) if ok else f"<span class='miss'>{esc(path or '-')}</span>"
            rows.append(f"<tr{'' if ok else ' class=miss'}><td><b>{esc(kind)}</b></td><td>{cell}</td>"
                        f"<td>{OKS if ok else MISS}</td>"
                        f"<td class='goal'>{md(memo)}</td></tr>")
        o.append(f"<h2>문서 <span class='sub'>{len(pj['docs']) - miss}/{len(pj['docs'])} 있음 · 목록은 _작업관리/docs/프로젝트.md 의 '문서' 절</span></h2>"
                 "<table class='dec'><colgroup><col style='width:150px'><col><col style='width:90px'><col></colgroup>"
                 "<tr><th>구분</th><th>문서</th><th>상태</th><th>메모</th></tr>" + "".join(rows) + "</table>")
    for k, v in secs.items():
        if any(x in k for x in ("소개", "스택", "구성", "문서")):
            continue
        o.append(f"<h2>{esc(k)}</h2><div class='card prose'>{md_block(chr(10).join(v), pj['path'].parent)}</div>")
    o.append(f"<p class='sub'>원문: {link(pj['path'], '프로젝트.md')}</p>")
    return "".join(o), miss


def task_flow(phases, tasks):
    """단계마다 선행 관계 흐름도. 다른 단계의 선행은 점선 상자로."""
    byid = {t["id"]: t for t in tasks}
    out = []
    for i, ph in enumerate(phases):
        pt = [t for t in tasks if t["phase"] == ph["name"]]
        if not pt:
            continue
        mine = {t["id"] for t in pt}
        ext = []
        for t in pt:
            for p in t["prereq"]:
                if p not in mine and p in byid and p not in ext:
                    ext.append(p)
        nodes = []
        for p in ext:
            e = byid[p]
            nodes.append({"id": p, "t1": p, "t2": f"{e['phase'][:14]} · {e['status']}", "cls": "ext", "go": p, "st": e["status"],
                          "tip": f"{p} {e['name']} ({e['status']}, 다른 단계)"})
        for t in pt:
            c = f"s-{t['status']}"
            if t["status"] == "대기":
                c += " rdy" if not t["waiting"] else " blk"
            nm = re.sub(r"`|\*\*", "", t["name"].split(" — ")[0])
            nodes.append({"id": t["id"], "t1": t["id"], "t2": nm, "cls": c, "go": t["id"], "st": t["status"],
                          "tip": f"{t['id']} {re.sub(r'`|[*][*]', '', t['name'])} · {t['status']} · {t['hours']:g}시간"
                                 + (f" · 기다림: {', '.join(t['waiting'])}" if t["status"] == "대기" and t["waiting"] else "")})
        edges = [(p, t["id"], "") for t in pt for p in t["prereq"] if p in byid]
        out.append(f"<div class='flow' id='fl-{i}'><h3>{esc(ph['name'])}</h3>{flow_svg(nodes, edges)}</div>")
    return "".join(out)


def ask_line(d):
    """결정 대기 한 줄. '추천은 …'(권고는 …) 이 적혀 있으면 [추천대로] 답을 복사하게 한다. 파일은 고치지 않는다."""
    pat = r"(?:추천|권고)(?:은|는|:)\s*\S"
    key = f"{ROOT.name} {d['id']}"

    def ans(v, t):
        return f"<button type='button' data-ans='{esc(key + ': ' + v)}' aria-label='{esc(d['id'] + ' ' + t)}'>{t}</button> "
    rec = re.search(pat, d["what"]) or re.search(pat, d["why"])
    return (f"<li><b>{esc(d['id'])}</b> {md(d['what'])} <span class='sub'>{md(d['why'])}</span> "
            + (ans("추천대로", "추천대로") if rec else "") + ans("자세히 설명해 줘", "설명") + "</li>")


def approval_line(r):
    """결정 대기 카드의 허락 대기 한 줄."""
    return (f"<li><b>{esc(r['id'])}</b> {esc(r['who'])} 답 대기: {esc(r['what'])} <span class='sub'>추천: {esc(r['rec'] or '없음')} · "
            f"막는 과제: {esc(', '.join(r['block']) or '없음')}"
            + (f" · 답을 못 읽음: {esc(못_읽은_답(r))}" if 못_읽은_답(r) else "") + "</span></li>")


def build():
    phases, tasks, summary = parse_plan()
    con, rec = contracts(), receipts()
    head, sections = parse_progress()
    decs = parse_decisions()
    status = {t["id"]: t["status"] for t in tasks}
    for t in tasks:
        t["prereq"] = expand_pre(t, tasks)
        t["waiting"] = [p for p in t["prereq"] if status.get(p) not in DONE | SKIP]
    exps = parse_index()
    toolst = parse_tools()
    issues = checks(tasks, con, rec, head, exps)
    # 추가 모듈: 탭·개요 조각을 먼저 불러야 모듈 오류가 주의에 다 모인다(주의는 개요 카드에 쓰인다)
    xtabs, xover = [], []
    for n, r in extra_call("탭들", esc, link, md):
        for t in (r or []):
            if t.get("이름") and t["이름"] not in [x["이름"] for x in xtabs] + ["개요", "프로젝트", "과제", "실험", "조사", "기록", "보고서"]:
                xtabs.append(t)
            else:
                EXTRA_ERR.setdefault(n, f"탭 이름 '{t.get('이름', '')}' 이 비었거나 이미 있다")
    for n, r in extra_call("개요", esc, link, md):
        if r:
            xover.append(r)
    warns = cautions(head, sections, decs) + research_cautions() + extra_cautions() + extra_error_lines()
    pj = parse_project()

    live = [t for t in tasks if t["status"] not in SKIP]
    tot_h = sum(t["hours"] for t in live)
    done_h = sum(t["hours"] for t in live if t["status"] in DONE)
    cnt = {s: sum(1 for t in tasks if t["status"] == s) for s in ORDER}
    ready = [t for t in tasks if t["status"] == "대기" and not t["waiting"]]
    running = [t for t in tasks if t["status"] == "진행"]
    title = CFG["제목"]
    pend = [d for d in decs if d["pending"]]
    ask = head.get("사용자 결정 대기", "")
    waiting = [r for r in 승인목록() if r["wait"]]
    T = {}   # 탭 이름 → html 조각 목록

    # ----- 개요 -----
    o = T.setdefault("개요", [])
    if pend or waiting or ask not in ("", "없음"):
        o.append("<div class='card ask'><h3>결정 대기 (사람이 정할 것)</h3><ul>"
                 + "".join(ask_line(d) for d in pend) + "".join(approval_line(r) for r in waiting)
                 + (f"<li class='sub'>PROGRESS: {md(ask)}</li>" if ask not in ("", "없음") else "") + "</ul></div>")
    o += xover
    if exps or toolst:
        o.append("<h2>지금 챙길 것</h2><div class='grid g2'><div class='card'><h3>사람이 할 일 · 결정 대기</h3><ul>")
        mine = [(k, head.get(k, "")) for k in ("사용자 결정 대기", "사람이 할 일(모아서 요청)") if head.get(k, "") not in ("", "없음")]
        o.append("".join(f"<li><b>{esc(k)}</b>: {md(v)}</li>" for k, v in mine) or "<li class='sub'>없음</li>")
        o.append("</ul><h3 style='margin-top:12px'>검증 대기 도구</h3><ul>")
        wait = [t for t in toolst if "대기" in t["status"] or "검증" in t["status"]]
        o.append("".join(f"<li>{link(t['path'], t['name'])} {tool_state(t['status'])}" + (f"<div class='sub'>{esc(t['what'])}</div>" if t['what'] else "")
                          + (f"<div>{tool_flow(t['flow'])}</div>" if t['flow'] else "") + "</li>" for t in wait)
                 or "<li class='sub'>없음</li>")
        o.append("</ul></div><div class='card'><h3>열린 연구(진행·보류)</h3><ul>")
        for e in exps:
            if e["status"] in ("진행", "보류"):
                o.append(f"<li><span class='st s-{esc(e['status'])}'>{esc(e['status'])}</span> {link(e['path'], e['id'])} "
                         f"<span class='goal'>{md(e['title'])}</span></li>")
        o.append("</ul></div></div>")
    pct = (done_h / tot_h * 100) if tot_h else 0
    o.append("<h2>한눈에</h2><div class='grid g4'>")
    o.append(f"<div class='card'><h3>전체 진척(추정 시간 기준)</h3><div class='big'>{pct:.0f}%</div>"
             f"<div class='bar'><i style='width:{pct:.1f}%'></i></div><div class='sub'>{done_h:g} / {tot_h:g}시간 합격</div></div>")
    o.append(f"<div class='card'><h3>과제 상태</h3><div class='kv'>" + "".join(
        f"<div><span class='st s-{s}'>{s}</span> {cnt[s]}</div>" for s in ORDER if cnt[s]) + "</div></div>")
    ah, atok, aout, an = actual(tasks, con)
    npass = sum(1 for t in tasks if t["status"] in DONE)
    nfail = sum(1 for t in tasks if t["status"] == "불합격")
    tries = sum(c["tries"] or 0 for c in con.values())
    human = sum(c["human"] or 0 for c in con.values())
    per_pass = f"{km(atok // npass)}" if npass else "정의 안 됨(합격 0건)"
    o.append("<div class='card'><h3>진행 중</h3>" + ("".join(
        f"<div data-go='{esc(t['id'])}'><b>{esc(t['id'])}</b> {md(t['name'])}</div>" for t in running) or "<div class='sub'>없음</div>")
             + f"<h3 style='margin-top:12px'>실측 누계</h3><div>{ah:.1f}시간 · 토큰 {km(atok) or 0} (출력 {km(aout) or 0})</div>"
             f"<div class='sub'>잰 과제 {an}개, 그 과제들의 추정 {sum(t['hours'] for t in tasks if t['id'] in con and con[t['id']]['hours'] is not None):g}시간</div>"
             f"<div>합격 1건당 토큰 {per_pass} <span class='sub'>(전체 토큰 ÷ 합격 수, 불합격·보류 비용 포함)</span></div>"
             f"<div class='sub'>합격 {npass} · 불합격 {nfail} · 시도 합 {tries} · 사람 개입 {human:g}분</div></div>")
    o.append("<div class='card'><h3>지금 시작할 수 있는 과제</h3>" + ("".join(
        f"<div data-go='{esc(t['id'])}'><b>{esc(t['id'])}</b> {md(t['name'])} <span class='sub'>{t['hours']:g}시간</span></div>" for t in ready[:8])
        or "<div class='sub'>없음</div>") + (f"<div class='sub'>외 {len(ready)-8}개</div>" if len(ready) > 8 else "") + "</div>")
    o.append("</div>")
    o.append("<h2>단계별 진척 <span class='sub'>카드를 누르면 과제 탭의 그 단계로 간다</span></h2><div class='grid g4'>")
    for i, ph in enumerate(phases):
        pt = [t for t in tasks if t["phase"] == ph["name"]]
        if not pt:
            continue
        lv = [t for t in pt if t["status"] not in SKIP]
        th = sum(t["hours"] for t in lv)
        dh = sum(t["hours"] for t in lv if t["status"] in DONE)
        p = dh / th * 100 if th else 0
        nd = sum(1 for t in lv if t["status"] in DONE)
        nr = sum(1 for t in pt if t["status"] == "진행")
        r = actual(pt, con)
        o.append(f"<div class='card go' data-ph='{i}' title='과제 탭에서 이 단계 보기'><h3>{esc(ph['name'])}"
                 + (f" <span class='bd o'>진행 {nr}</span>" if nr else "") + "</h3>"
                 f"<div class='bar'><i style='width:{p:.1f}%'></i></div><div class='sub'>합격 {nd}/{len(lv)}개 · {dh:g}/{th:g}시간</div>"
                 + (f"<div class='sub'>실측 {r[0]:.1f}시간 · 토큰 {km(r[1])} (출력 {km(r[2])})</div>" if r[3] else "") + "</div>")
    o.append("</div>")
    o.append("<h2>인계(PROGRESS.md)</h2><div class='grid g2'><div class='card kv'>")
    for k, v in head.items():
        o.append(f"<div><b>{esc(k)}</b> {md(v)}</div>")
    o.append("</div><div class='card'>")
    o.append("<h3>어긋남 점검</h3>" + (("<ul class='warn'>" + "".join(f"<li>{esc(x)}</li>" for x in issues) + "</ul>")
             if issues else "<div class='okmsg'>어긋남 없음: 작업분할·계약·영수증·PROGRESS 가 서로 맞다</div>"))
    if warns:
        o.append("<h3 style='margin-top:12px'>주의 <span class='sub'>(실패로 치지 않음)</span></h3><ul class='caut'>"
                 + "".join(f"<li>{esc(x)}</li>" for x in warns) + "</ul>")
    o.append("<h3 style='margin-top:12px'>진행 순서 요약</h3><ul>" + "".join(f"<li>{md(x)}</li>" for x in summary) + "</ul>")
    o.append("</div></div>")

    # ----- 프로젝트 -----
    ptxt, pmiss = project_tab(pj)
    T["프로젝트"] = [ptxt]

    # ----- 과제 -----
    o = T.setdefault("과제", [])
    o.append("<div class='tools'><span class='seg vw'><button class='b on' data-v='list' onclick=\"view('list')\">목록</button>"
             "<button class='b' data-v='flow' onclick=\"view('flow')\">선행 관계 그림</button></span>"
             "<button class='b' onclick='allSt()' title='상태 체크를 모두 켜거나 모두 끈다'>상태 모두 켜기·끄기</button>"
             "<button class='b' onclick='allPh()'>단계 모두 펼치기·접기</button><span class='filter'>" + "".join(
                 f"<label><input type='checkbox' value='{s}' checked> {s} {cnt[s]}</label>" for s in ORDER if cnt[s]) + "</span></div>")
    o.append("<div id='v-list'>")
    for i, ph in enumerate(phases):
        pt = [t for t in tasks if t["phase"] == ph["name"]]
        if not pt:
            continue
        o.append(f"<details class='ph' id='ph-{i}' open><summary><b>{esc(ph['name'])}</b> <span class='sub'>{esc(ph['note'])}</span></summary>")
        o.append("<table class='tk'><colgroup><col class='c1'><col><col class='c3'><col class='c4'><col class='c5'><col class='c6'></colgroup>"
                 "<tr><th>번호</th><th>과제와 합격 기준</th><th>선행</th><th>시간(추정)</th><th>상태</th><th>문서</th></tr>")
        for t in pt:
            if t["status"] == "대기":
                cond = "<span class='ready'>시작 가능</span>" if not t["waiting"] else \
                    "<span class='block'>기다림: " + ", ".join(f"<a href='#' data-go='{esc(x)}'>{esc(x)}</a>" for x in t["waiting"]) + "</span>"
            else:
                cond = ""
            docs = []
            if t["id"] in con:
                c = con[t["id"]]
                docs.append(link(c["path"], "계약") + (f" <span class='sub'>({esc(c['result'])})</span>" if c["result"] else ""))
            if t["id"] in rec:
                docs.append(link(rec[t["id"]], "영수증"))
            o.append(f"<tr id='tk-{esc(t['id'])}' data-st='{esc(t['status'])}'><td class='id'>{esc(t['id'])}</td>"
                     f"<td>{md(t['name'])}<div class='goal'>{md(t['goal'])}</div></td>"
                     f"<td>{esc(t['pre'] or '-')}<div>{cond}</div></td><td class='h'>{t['hours']:g}{actual_cell(con.get(t['id']))}</td>"
                     f"<td><span class='st s-{esc(t['status'])}'>{esc(t['status'])}</span></td>"
                     f"<td>{'<br>'.join(docs) or '<span class=sub>-</span>'}</td></tr>")
        o.append("</table></details>")
    o.append("</div><div id='v-flow' style='display:none'><div class='legend'>"
             "<i style='border-color:var(--acc)'></i>시작 가능<i style='border-color:var(--wait);border-style:dashed'></i>선행을 기다림"
             "<i style='border-color:var(--mute);border-style:dotted'></i>다른 단계의 선행 · 상자를 누르면 목록의 그 과제로 간다</div>"
             + task_flow(phases, tasks) + "</div>")

    # ----- 실험(연구 폴더판) -----
    if exps or toolst:
        o = T.setdefault("실험", [])
        if exps:
            themes = [name for name, _ in CFG["주제"] if any(e["theme"] == name for e in exps)]
            o.append(f"<h2>실험 색인 <span class='sub'>{len(exps)}건 · 정본은 INDEX.md(여기서 고치지 않는다)</span></h2>")
            o.append("<div class='efilter'><input id='q' type='search' placeholder='검색: 이름·요약·주제' style='width:260px;padding:4px 8px'> "
                     + "".join(f"<label><input type='checkbox' class='ef' value='{st}' checked> {st} {sum(1 for e in exps if e['status'] == st)}</label>"
                               for st in ("진행", "보류", "완료", "폐기") if any(e["status"] == st for e in exps))
                     + " <select id='ed' title='시작 날짜'><option value=''>전체 기간</option><option value='7'>최근 7일</option>"
                       "<option value='30'>최근 30일</option><option value='90'>최근 90일</option></select> "
                       "<button class='b' onclick='exOpen()' title='진행·보류만 보인다'>열린 것만</button>"
                       "<button class='b' onclick='exSt()' title='상태 체크를 모두 켜거나 모두 끈다'>상태 모두 켜기·끄기</button>"
                       "<button class='b' onclick='exTh()'>주제 모두 펼치기·접기</button>"
                       "<button class='b' onclick='exSm()'>요약 모두 펼치기·접기</button>"
                       "<button class='b' onclick='exReset()'>처음으로</button> <span class='sub' id='ecnt'></span></div>")
            for th in themes:
                es = sorted((e for e in exps if e["theme"] == th), key=lambda e: e["id"], reverse=True)
                nopen = sum(1 for e in es if e["status"] in ("진행", "보류"))
                o.append(f"<details class='th' {'open' if nopen else ''}><summary><b>{esc(th)}</b> <span class='sub'>{len(es)}건"
                         + (f" · 열림 {nopen}" if nopen else "") + "</span></summary><table class='ex'>"
                         "<colgroup><col style='width:84px'><col style='width:70px'><col></colgroup>")
                for e in es:
                    hay = esc((e["id"] + " " + e["text"] + " " + th).lower())
                    o.append(f"<tr class='er' data-st='{esc(e['status'])}' data-d='{esc(e['date'])}' data-h='{hay}'><td class='sub'>{esc(e['date'][2:])}</td>"
                             f"<td><span class='st s-{esc(e['status'])}'>{esc(e['status'])}</span></td>"
                             f"<td><details><summary>{link(e['path'], e['id'].split('_', 1)[1])} <span class='goal'>{md(e['title'])}</span></summary>"
                             f"<div class='detail'>{fmt_summary(e['text'])}</div></details></td></tr>")
                o.append("</table></details>")
        if toolst:
            o.append("<h2>도구 <span class='sub'>tools\\ 의 README '상태:'·'하는 일:'·'한눈에:' 줄</span></h2><table class='ex'>"
                     "<colgroup><col style='width:130px'><col><col style='width:96px'></colgroup><tr><th>도구</th><th>하는 일</th><th>상태</th></tr>"
                     + "".join(f"<tr><td>{link(t['path'], t['name'])}</td><td>{esc(t['what']) or '<span class=sub>설명 없음</span>'}"
                               + (f"<div style='margin-top:3px'>{tool_flow(t['flow'])}</div>" if t['flow'] else "") + f"</td><td>{tool_state(t['status'])}</td></tr>"
                               for t in toolst) + "</table>")

    # ----- 조사(아카이브) -----
    survey = None
    sm = _kit_mod("조사탭") if CFG["조사폴더"] else None
    if sm:
        survey = sm.탭(ROOT, CFG, esc, link, md)
        if survey:
            T["조사"] = [survey["html"]]

    # ----- 기록 -----
    o = T.setdefault("기록", [])
    hist = history()   # 날짜 순(최근 것이 위), _작업관리/docs/이력.md 로 옮긴 옛 줄 포함
    li = lambda r: f"<li>{('<b>' + esc(r[0]) + '</b> ') if r[0] else ''}{md(r[1])}</li>"
    o.append(f"<h2>지금까지 한 것 <span class='sub'>{len(hist)}줄, 최근 것이 위</span></h2><div class='card'><ul>"
             + "".join(li(r) for r in hist[:15]) + "</ul>"
             + (f"<details><summary>그 전 {len(hist) - 15}줄</summary><ul>" + "".join(li(r) for r in hist[15:]) + "</ul></details>"
                if len(hist) > 15 else "") + "</div>")
    if sections.get("알아 둘 것"):
        o.append("<details><summary>알아 둘 것</summary><div class='card'><ul>" + "".join(
            f"<li>{md(x)}</li>" for x in sections["알아 둘 것"]) + "</ul></div></details>")
    o.append(f"<h2>결정기록 <span class='sub'>{len(decs)}건, 최근 것이 위</span></h2>")
    rows = "".join(
        f"<tr><td>{esc(d['id'])}</td><td{' class=repl' if d['replaced'] else ''}>{md(d['what'])}"
        f"{'<div class=sub>' + esc(d['replaced']) + '</div>' if d['replaced'] else ''}"
        f"{PEND if d['pending'] else ''}</td>"
        f"<td class='goal'>{md(d['why'])}</td><td>{esc(d['who'])}</td></tr>" for d in reversed(decs))
    o.append(f"<table class='dec'><tr><th>번호</th><th>결정</th><th>이유</th><th>누가</th></tr>{rows}</table>")
    links = [link(W / 'PROGRESS.md', 'PROGRESS.md'), link(W / 'docs' / '작업분할.md', '작업분할.md'),
             link(W / 'docs' / '결정기록.md', '결정기록.md')]
    if decision_source() is not None:
        links.append(link(decision_source(), Path(CFG["결정출처"]).name))
    links += [link(ROOT / x, Path(x).name) for x in CFG["정본링크"] if (ROOT / x).exists()]
    o.append(f"<p class='sub'>정본: {' · '.join(links)} · 이 페이지는 캐시라 손으로 고치지 않는다</p>")

    # ----- 보고서 -----
    o = T.setdefault("보고서", [])
    today = datetime.now().date()
    from datetime import timedelta
    phs = [ph["name"] for ph in phases if any(t["phase"] == ph["name"] for t in tasks)]
    o.append("<h2>보고서(PDF) 명령 <span class='sub'>버튼을 누르면 명령이 복사된다. 프로젝트 루트의 터미널에 붙여 넣으면 PDF 를 만들어 연다</span></h2>"
             "<div class='card'><div class='rp'>"
             "<b>전체 현황</b><div><button class='b' data-rep='현황'>내부용</button> <button class='b' data-rep='현황' data-ext='1'>외부 공유용</button></div>"
             "<b>단계·트랙</b><div><select id='r-ph'>" + "".join(f"<option>{esc(x)}</option>" for x in phs) + "</select> "
             "<button class='b' data-rep='단계'>내부용</button> <button class='b' data-rep='단계' data-ext='1'>외부 공유용</button></div>"
             "<b>과제 하나</b><div><select id='r-tk'>" + "".join(
                 f"<option value='{esc(t['id'])}'>{esc(t['id'])} {esc(cut(re.sub(r'`|[*][*]', '', t['name']), 260))} · {esc(t['status'])}</option>"
                 for t in tasks if t["id"] in con) + "</select> "
             "<button class='b' data-rep='과제'>내부용</button> <button class='b' data-rep='과제' data-ext='1'>외부 공유용</button></div>"
             + ("<b>연구 전체</b><div><label class='sub'><input type='checkbox' id='r-dt'> 실험 README 전문도 붙임(내부용만, 분량 큼)</label> "
                "<button class='b' data-rep='연구'>내부용</button> <button class='b' data-rep='연구' data-ext='1'>외부 공유용</button></div>" if exps else "") +
             f"<b>기간</b><div><input type='date' id='r-from' value='{today - timedelta(days=6)}'> ~ <input type='date' id='r-to' value='{today}'> "
             "<button class='b' data-rep='기간'>내부용</button> <button class='b' data-rep='기간' data-ext='1'>외부 공유용</button></div>"
             "</div><pre class='cmd' id='r-last'>여기에 복사한 명령이 보인다</pre>"
             "<div class='sub' style='margin-top:8px'>외부 공유용은 경로·수치·비용·불합격을 빼고, 남은 것이 검사에 걸리면 만들지 않는다(그 과제 계약에 '외부 요약'을 쓴다). "
             "현황판.cmd 를 연 뒤 콘솔의 번호 메뉴로도 만든다.</div></div>")
    pdfs = sorted((W / "보고서").glob("*.pdf"), key=lambda p: p.stat().st_mtime, reverse=True) if (W / "보고서").exists() else []
    o.append(f"<h2>만든 PDF <span class='sub'>{len(pdfs)}개 · _작업관리/보고서/</span></h2>")
    o.append(("<table class='dec'><tr><th>파일</th><th>만든 시각</th><th>크기</th></tr>" + "".join(
        f"<tr><td>{link(p, p.name)}</td><td class='sub'>{mtime(p)}</td><td class='sub'>{p.stat().st_size // 1024} KB</td></tr>" for p in pdfs[:40])
        + "</table>" + (f"<div class='sub'>외 {len(pdfs) - 40}개</div>" if len(pdfs) > 40 else "")) if pdfs else "<div class='card sub'>아직 없다</div>")

    # ----- 탭 머리 배지 -----
    def bd(n, c=""):
        return f"<span class='bd {c}'>{n}</span>" if n else ""
    recent = sum(1 for d, _ in hist if d and d >= f"{today - timedelta(days=6)}")
    badge = {"개요": bd(len(pend), "o") + bd(len(issues), "r") + ("" if issues else bd(len(warns))),
             "프로젝트": bd(pmiss),
             "과제": bd(len(running), "o") + bd(len(ready), "a"),
             "실험": bd(sum(1 for e in exps if e["status"] in ("진행", "보류")), "o"),
             "조사": (bd(survey["badge"], "a") + bd(survey["red"], "r")) if survey else "",
             **{t["이름"]: bd(int(t.get("배지") or 0), "a") + bd(int(t.get("빨강") or 0), "r") for t in xtabs},
             "기록": bd(recent),
             "보고서": bd(len(pdfs))}
    tip = {"개요": "결정 대기 · 어긋남(빨강) · 주의", "프로젝트": "아직 없는 문서 수", "과제": "진행 중 · 시작 가능",
           "실험": "열린 연구", "조사": (survey["tip"] if survey else ""), "기록": "최근 7일에 한 것", "보고서": "만든 PDF",
           **{t["이름"]: t.get("설명", "") for t in xtabs}}
    for t in xtabs:
        T[t["이름"]] = [t.get("html", "")]
    names = [n for n in ("개요", "프로젝트", "과제", "실험", "조사") if n in T] + [t["이름"] for t in xtabs] + [n for n in ("기록", "보고서") if n in T]

    h = [f"<!doctype html><html lang='ko'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
         f"<title>{esc(title)}</title><style>{CSS}</style></head><body><main>"]
    h.append(f"<h1>{esc(title)}</h1><div class='sub'>만든 시각 {datetime.now():%Y-%m-%d %H:%M} · "
             f"PROGRESS {mtime(W / 'PROGRESS.md')} · 작업분할 {mtime(W / 'docs' / '작업분할.md')} · "
             f"결정기록 {mtime(decision_source() if decision_source() is not None else W / 'docs' / '결정기록.md')} · 현황판.cmd 를 다시 열면 새로 만든다</div>")
    h.append("<nav class='tabs'>" + "".join(
        f"<a href='#{esc(n)}' data-t='{esc(n)}'>{esc(n)}" + (f"<span title='{esc(tip[n])}'>{badge[n]}</span>" if badge[n] else "") + "</a>" for n in names) + "</nav>")
    for n in names:
        h.append(f"<section class='tab' id='tab-{esc(n)}'>" + "".join(T[n]) + "</section>")
    h.append(f"<div class='toast' id='toast'></div></main><script>{JS}{survey['js'] if survey else ''}</script>{''.join('<script>' + t['js'] + '</script>' for t in xtabs if t.get('js'))}</body></html>")
    OUT.write_text("\n".join(h), encoding="utf-8")
    ndoc, left = render_docs()
    print(f"문서 {ndoc}개를 읽기 좋게 바꿔 {DOCDIR.name}/ 에 둠" + (f"(제한으로 {left}개 남음)" if left else ""))
    return tasks, issues, warns


if __name__ == "__main__":
    tasks, issues, warns = build()
    print(f"현황판.html: 과제 {len(tasks)}개, 어긋남 {len(issues)}건, 주의 {len(warns)}건")
    for x in issues:
        print("  -", x)
    for x in warns:
        print("  주의:", x)
    if "--검사" in sys.argv and issues:
        sys.exit(1)

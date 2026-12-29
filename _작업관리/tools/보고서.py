# -*- coding: utf-8 -*-
"""정규화된 보고서 PDF: 작업분할·계약·영수증·결정기록·PROGRESS 를 읽어 표지·문서 번호·판·결재란이 있는 A4 PDF 를 만든다.
표준 라이브러리만 쓰고, PDF 는 이 PC 의 Edge(없으면 Chrome) 헤드리스 인쇄로 굽는다(설치 없음).

  python -X utf8 _작업관리/tools/보고서.py 현황 [--외부]                         # 그 시점 전체 현황
  python -X utf8 _작업관리/tools/보고서.py 과제 T1-02 [--외부]                   # 과제 하나: 계약 + 영수증 + 판정 결과
  python -X utf8 _작업관리/tools/보고서.py 단계 R [--외부]                       # 단계·트랙 하나(이름 앞부분이나 과제 번호 앞글자)
  python -X utf8 _작업관리/tools/보고서.py 기간 [--부터 2026-12-08] [--까지 2026-12-14] [--외부]   # 기본: 최근 7일
  python -X utf8 _작업관리/tools/보고서.py 연구 [--상세] [--외부]                 # 전체 연구(색인 설정이 있는 연구 폴더): 주제별 실험·도구·열린 연구
  python -X utf8 _작업관리/tools/보고서.py 메뉴                                  # 번호로 고르기(현황판.cmd 가 현황판을 연 뒤 부른다)
연구 보고서: 내부용은 주제별 실험 표(색인 요약 전체)·열린 연구·도구 상태·연구 점검·실험 밖 후속 일. --상세 는 모든 실험 README 를 뒤에 붙인다(내부용만).
외부용은 실험 README 머리에 `- 외부 이름: …`(과 선택 `- 외부 요약: …`)을 쓴 실험만 싣고 나머지는 건수로만 센다(폐기는 뺀다).
공통: --열기(만든 뒤 연다), --html만(PDF 없이), --루트 <폴더>
나오는 곳: <루트>/보고서/<문서번호>_v<판>.pdf. 같은 문서 번호를 다시 뽑으면 판이 +1 된다.

외부 공유용(--외부)은 다음을 뺀다: 내부 경로·명령·코드·환경변수·커밋 해시, 토큰·실측 시간·시도·사람 개입·지문,
기술 상세·수치(합격 기준, 수치·결론), 불합격 과제·결정기록. 외부에 보일 설명은 계약 '## 계약' 의 '- 외부 요약:' 칸에만 쓴다.
md 안의 <!-- 내부 --> … <!-- /내부 --> 구간도 뺀다. 다 만든 뒤 검사기가 남은 경로·토큰·해시 등을 찾으면 PDF 를 만들지 않는다.
현황 보고서는 설정 '추가모듈' 의 모듈이 선택 함수 `보고서절(ROOT, CFG, 외부)` → [(제목, html)] 를 두면 단계별 진척 뒤에 절로 붙인다(외부용은 모듈이 외부 검사에 맞게 낸다).
설정(현황판설정.json, 모두 선택): "문서접두어", "작성자", "검토자", "승인자", "외부제목", "외부빼기"(추가로 막을 정규식 목록), "브라우저"(exe 경로)
"""
import argparse, html, json, os, re, subprocess, sys, tempfile, time
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import 현황판 as H
import 문서보기 as MD

키트판 = H.키트판
ROOT, W, CFG = H.ROOT, H.W, H.CFG
NOW = datetime.now()
esc = H.esc
OUTDIR = W / "보고서"
EXT_STATE = {"합격": "완료", "진행": "진행 중", "대기": "예정", "보류": "확인 중"}   # 외부용 상태 이름(불합격·대체는 안 보인다)


# ---------- 공통 조각 ----------
def field(text, k, sec="계약"):
    part = text.split(f"## {sec}", 1)[1] if f"## {sec}" in text else ""
    part = re.split(r"\n## ", part, 1)[0]
    m = re.search(rf"^- {re.escape(k)}[^:\n]*:[ \t]*(.*)$", part, re.M)
    return m.group(1).strip() if m else ""


def strip_internal(md):
    return re.sub(r"<!--\s*내부\s*-->.*?<!--\s*/내부\s*-->", "", md, flags=re.S)


def ext_text(s):
    """외부용 짧은 글: 코드 조각·경로가 든 괄호를 걷어 낸다(남은 것은 검사기가 본다)."""
    s = re.sub(r"`[^`]*`", "", s)
    s = re.sub(r"\([^()]*[/\\][^()]*\)", "", s)
    return re.sub(r"\s{2,}", " ", s).strip(" ,·—-")


MEASURE = r"\d+(\.\d+)?\s?(m|mm|cm|km|°|GB|MB|KB|GiB|MiB|ms|s|초|분|장|대|배|px|Hz|fps)(?![A-Za-z가-힣])|[<>≤≥]\s?\d"
FILEISH = r"\b[\w\-]+\.[a-z][a-z0-9]{0,5}\b"


def ext_name(t, con):
    """외부용 과제 이름: 계약 '- 외부 이름:' 이 있으면 그것, 없으면 ' — ' 앞만 남기고 괄호·코드·수치 토막을 걷는다."""
    c = con.get(t["id"])
    given = field(c["text"], "외부 이름") if c else ""
    if given:
        return given
    s = re.sub(r"`[^`]*`", "", t["name"])
    s = re.split(r"\s+—\s+|:\s|：", s, 1)[0]
    while re.search(r"\([^()]*\)", s):
        s = re.sub(r"\s*\([^()]*\)", "", s)
    if re.search(MEASURE, s) or re.search(FILEISH, s):
        keep = [x.strip() for x in re.split(r"[,·]", s) if x.strip() and not re.search(MEASURE, x) and not re.search(FILEISH, x)]
        s = " · ".join(keep)
    return s.strip(" ,·—-") or f"{t['id']} 과제"


def km(n):
    return H.km(n) or "0"


def render_md(md):
    """링크는 걸지 않고 글자만(PDF 에서 로컬 링크는 쓸모가 없다)."""
    b, _ = MD.body(md, link=lambda h: None if not re.match(r"https?:", h) else h)
    return b


def load():
    phases, tasks, summary = H.parse_plan()
    con, rec = H.contracts(), H.receipts()
    head, sec = H.parse_progress()
    decs = H.parse_decisions()
    st = {t["id"]: t["status"] for t in tasks}
    for t in tasks:
        t["prereq"] = H.expand_pre(t, tasks)
        t["waiting"] = [p for p in t["prereq"] if st.get(p) not in H.DONE | H.SKIP]
    issues = H.checks(tasks, con, rec, head)
    warns = H.cautions(head, sec, decs)
    return dict(phases=phases, tasks=tasks, summary=summary, con=con, rec=rec, head=head, sec=sec, decs=decs,
                issues=issues, warns=warns)


def prog(ts):
    lv = [t for t in ts if t["status"] not in H.SKIP]
    tot = sum(t["hours"] for t in lv)
    done = sum(t["hours"] for t in lv if t["status"] in H.DONE)
    return (done / tot * 100 if tot else 0), done, tot, sum(1 for t in lv if t["status"] in H.DONE), len(lv)


def bar(p):
    return f"<div class='bar'><i style='width:{p:.1f}%'></i></div>"


def badge(s, ext):
    name = EXT_STATE.get(s, s) if ext else s
    return f"<span class='st s-{esc(s)}'>{esc(name)}</span>"


# ---------- 문서 틀 ----------
CSS = """
@page{size:A4;margin:20mm 16mm 18mm;
 @top-left{content:var(--cls);font:8.5pt "Malgun Gothic";color:#666}
 @top-right{content:var(--no);font:8.5pt "Malgun Gothic";color:#666}
 @bottom-center{content:counter(page) " / " counter(pages);font:8.5pt "Malgun Gothic";color:#666}}
@page:first{@top-left{content:none}@top-right{content:none}@bottom-center{content:none}}
*{box-sizing:border-box}html{-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{margin:0;color:#1d1d1b;font:10pt/1.6 "Malgun Gothic","Apple SD Gothic Neo",sans-serif}
.cover{height:250mm;display:flex;flex-direction:column;break-after:page}
.cover .k{color:#2f5d8a;font-size:11pt;font-weight:600;margin-top:40mm}
.cover h1{font-size:24pt;line-height:1.3;margin:4mm 0 2mm;border:0}
.cover h1.long{font-size:17pt}.cover .p{font-size:12pt;color:#444}.cover .meta{margin-top:18mm}
.cover table.m td{border:0;padding:1.5mm 0;font-size:10.5pt}.cover table.m td:first-child{color:#666;width:32mm}
.cover .sign{margin-top:auto}
table.sg{width:100%;border-collapse:collapse}table.sg th,table.sg td{border:1px solid #999;padding:2mm;text-align:center;font-size:9.5pt}
table.sg th{background:#f1f0ec;width:16%}table.sg td{height:16mm}
.cls{display:inline-block;border:1px solid #b3261e;color:#b3261e;padding:.5mm 3mm;border-radius:2mm;font-size:9pt}
.cls.in{border-color:#2f5d8a;color:#2f5d8a}
h1{font-size:16pt;margin:0 0 4mm;padding-bottom:2mm;border-bottom:2px solid #ccc}
h2{font-size:13pt;margin:7mm 0 3mm;padding-bottom:1mm;border-bottom:1px solid #ddd;break-after:avoid}
h3{font-size:11pt;margin:5mm 0 2mm;break-after:avoid}h4,h5,h6{font-size:10pt}
table{width:100%;border-collapse:collapse;margin:2mm 0;font-size:9pt}table.dec{table-layout:fixed}
th,td{border:1px solid #d6d5d0;padding:1.4mm 2mm;text-align:left;vertical-align:top}
th{background:#f1f0ec;white-space:nowrap}tr{break-inside:avoid}
td.n,th.n{text-align:right;white-space:nowrap}td.id{white-space:nowrap;font-weight:600}
.st{display:inline-block;padding:0 2mm;border-radius:3mm;font-size:8.5pt;color:#fff;white-space:nowrap}
.s-합격,.s-완료{background:#2e7d4f}.s-폐기{background:#8a8a84}.s-진행{background:#b26a00}.s-불합격{background:#b3261e}.s-보류{background:#7a5ea8}
.s-대기{background:#8a8a84}.s-대체,.s-미계획{background:#ccc;color:#222}
.bar{height:3mm;background:#e2e1dc;border-radius:1.5mm;overflow:hidden;margin:1mm 0}.bar i{display:block;height:100%;background:#2e7d4f}
.kpi{display:flex;gap:4mm;margin:3mm 0}.kpi div{flex:1;border:1px solid #d6d5d0;border-radius:2mm;padding:3mm}
.kpi b{display:block;font-size:15pt}.kpi span{color:#666;font-size:8.5pt}
.sub{color:#666;font-size:8.5pt}.goal{color:#555;font-size:8.5pt}
code{background:#efeee9;padding:0 1mm;border-radius:1mm;font:8.5pt Consolas,monospace;word-break:break-all}
pre{background:#efeee9;padding:2.5mm;border-radius:1.5mm;white-space:pre-wrap;word-break:break-all;font-size:8pt}pre code{background:none}
blockquote{margin:2mm 0;padding:0 3mm;border-left:2px solid #ccc;color:#555}
.sm{margin:0;padding-left:5mm}.sm li{margin:.3mm 0}.sm1{margin:0}.dead{color:inherit}.doc{break-before:page}.tw{overflow:visible}
ul,ol{padding-left:6mm;margin:1mm 0}li{margin:.6mm 0}.repl{text-decoration:line-through;color:#777}
"""


def doc_number(kind, target, ext):
    pre = CFG.get("문서접두어") or re.sub(r"[^A-Za-z0-9가-힣]", "", CFG["제목"].split()[0])[:12] or "DOC"
    tg = re.sub(r"[^\w\-]", "", target)[:20]
    no = f"{pre}-{kind}" + (f"-{tg}" if tg else "") + f"-{NOW:%Y%m%d}" + ("-외부" if ext else "")
    OUTDIR.mkdir(exist_ok=True)
    seen = [int(m.group(1)) for p in OUTDIR.glob(f"{no}_v*.pdf") for m in [re.search(r"_v(\d+)\.pdf$", p.name)] if m]
    seen += [int(m.group(1)) for p in OUTDIR.glob(f"{no}_v*.html") for m in [re.search(r"_v(\d+)\.html$", p.name)] if m]
    return no, (max(seen) + 1 if seen else 1)


def wrap(title, kind_name, body, no, ver, ext, basis=None):
    cls = "외부 공유용" if ext else "내부용"
    proj = CFG.get("외부제목") if ext and CFG.get("외부제목") else CFG["제목"]
    who = lambda k: esc(CFG.get(k, "") or "")
    short_ = re.split(r"\s+—\s+", title, 1)[0]
    cover = f"""<section class='cover'><div class='k'>{esc(kind_name)}</div><h1{' class=long' if len(short_) > 40 else ''}>{esc(short_)}</h1><div class='p'>{esc(proj)}</div>
<div class='meta'><table class='m'>
<tr><td>문서 번호</td><td>{esc(no)}</td></tr><tr><td>판</td><td>{ver}판</td></tr>
<tr><td>작성일</td><td>{NOW:%Y-%m-%d %H:%M}</td></tr><tr><td>분류</td><td><span class='cls{'' if ext else ' in'}'>{cls}</span></td></tr>
<tr><td>기준 자료</td><td>{basis or ('작업분할·계약·결정기록(외부 공유용으로 걸러냄)' if ext else '작업분할 · 계약 · 영수증 · 결정기록 · PROGRESS')}</td></tr>
</table></div>
<div class='sign'><table class='sg'><tr><th></th><th>작성</th><th>검토</th><th>승인</th></tr>
<tr><th>이름</th><td>{who('작성자')}</td><td>{who('검토자')}</td><td>{who('승인자')}</td></tr>
<tr><th>서명·날짜</th><td></td><td></td><td></td></tr></table></div></section>"""
    vars_ = f":root{{--no:'{no} · {ver}판';--cls:'{cls}'}}"
    return (f"<!doctype html><html lang='ko'><head><meta charset='utf-8'><title>{esc(no)}_v{ver}</title>"
            f"<style>{vars_}{CSS}</style></head><body>{cover}<main>{body}</main></body></html>")


# ---------- 외부용 검사 ----------
LEAKS = [
    (r"[A-Za-z]:[\\/]|\\\\[\w.]+\\", "경로"),
    (FILEISH, "파일 이름꼴"),
    (MEASURE, "측정 수치"),
    (r"\b[A-Z][A-Z0-9]*_[A-Z0-9_]{2,}\b", "환경변수꼴"),
    (r"\b(?=[0-9a-f]*\d)(?=[0-9a-f]*[a-f])[0-9a-f]{7,40}\b", "해시꼴"),
    (r"토큰|캐시읽기|캐시쓰기|실측|지문|서브에이전트|에이전트|사람 개입|시도 \d", "비용·에이전트 말"),
    (r"\bD-\d{3}\b", "결정 번호"),
    (r"불합격", "불합격"),
    (r"(^|\s)(python|git|npm|pip|cargo|powershell)\s", "명령"),
    (r"(^|\s)--[a-z가-힣]", "명령 인자"),
    (r"<code>", "코드 조각"),
]


def leak_check(page):
    body = page.split("<main>", 1)[1] if "<main>" in page else page
    found = []
    if "<code>" in body:
        found.append(("코드 조각", "<code>"))
    text = html.unescape(re.sub(r"<[^>]+>", " ", body))
    for rx, name in LEAKS[:-1] + [(x, "설정 외부빼기") for x in CFG.get("외부빼기", [])]:
        for m in re.finditer(rx, text, re.M):
            a = max(0, m.start() - 25)
            found.append((name, text[a:m.end() + 25].replace("\n", " ").strip()))
    return found


# ---------- 보고서 종류 ----------
def task_rows(ts, con, ext, with_goal=True):
    if ext:
        rows = [t for t in ts if t["status"] in EXT_STATE]
        return ("<table><tr><th>번호</th><th>과제</th><th>상태</th><th class='n'>규모(시간)</th></tr>" + "".join(
            f"<tr><td class='id'>{esc(t['id'])}</td><td>{esc(ext_name(t, con))}"
            + (f"<div class='goal'>{esc(ext_text(field(con[t['id']]['text'], '외부 요약')))}</div>" if t['id'] in con and field(con[t['id']]['text'], '외부 요약') else "")
            + f"</td><td>{badge(t['status'], True)}</td><td class='n'>{t['hours']:g}</td></tr>" for t in rows) + "</table>")
    out = ["<table><tr><th>번호</th><th>과제 · 합격 기준</th><th>상태</th><th class='n'>추정</th><th class='n'>실측</th><th class='n'>토큰</th></tr>"]
    for t in ts:
        c = con.get(t["id"])
        hrs = f"{c['hours']:.1f}" if c and c["hours"] is not None else ""
        tok = km(c["tok"]) if c and c["tok"] else ""
        out.append(f"<tr><td class='id'>{esc(t['id'])}</td><td>{H.md(t['name'])}"
                   + (f"<div class='goal'>{H.md(t['goal'])}</div>" if with_goal and t['goal'] else "")
                   + f"</td><td>{badge(t['status'], False)}</td><td class='n'>{t['hours']:g}</td>"
                   f"<td class='n'>{hrs}</td><td class='n'>{tok}</td></tr>")
    return "".join(out) + "</table>"


def kpis(items):
    return "<div class='kpi'>" + "".join(f"<div><span>{esc(k)}</span><b>{v}</b><span>{s}</span></div>" for k, v, s in items) + "</div>"


def decisions_table(ds):
    return ("<table class='dec'><colgroup><col style='width:13mm'><col style='width:21mm'><col style='width:52%'><col><col style='width:16mm'></colgroup>"
            "<tr><th>번호</th><th>날짜</th><th>결정</th><th>이유</th><th>누가</th></tr>" + "".join(
        f"<tr><td class='id'>{esc(d['id'])}</td><td style='white-space:nowrap'>{esc(d['date'])}</td>"
        f"<td{' class=repl' if d['replaced'] else ''}>{H.md(d['what'])}{(' <span class=st style=background:#b26a00>결정 대기</span>') if d['pending'] else ''}</td>"
        f"<td class='goal'>{H.md(d['why'])}</td><td>{esc(d['who'])}</td></tr>" for d in reversed(ds)) + "</table>")


def extra_sections(ext):
    """설정 '추가모듈' 의 선택 함수 보고서절(ROOT, CFG, 외부) → [(제목, html)] 를 불러 <h2> 절로 붙인다. 없으면 빈 글, 예외는 건너뛰고 한 줄 알린다."""
    o = []
    for n, m in H.extra_mods():
        f = getattr(m, "보고서절", None)
        if not callable(f):
            continue
        try:
            for title, body in f(ROOT, CFG, ext) or []:
                o.append(f"<h2>{esc(title)}</h2>{body}")
        except Exception as e:
            print(f"주의: 모듈 {n} 의 보고서절 오류 — 건너뜀: {type(e).__name__}: {e}")
    return "".join(o)


def rep_status(D, ext):
    ts, con = D["tasks"], D["con"]
    p, dh, th, nd, nl = prog(ts)
    run = [t for t in ts if t["status"] == "진행"]
    o = ["<h1>전체 현황</h1>"]
    if ext:
        o.append(kpis([("전체 진척(규모 기준)", f"{p:.0f}%", f"완료 과제 {nd} / {nl}"),
                       ("진행 중", str(len(run)), "과제"), ("예정", str(sum(1 for t in ts if t['status'] == '대기')), "과제")]))
        o.append(bar(p))
        o.append("<h2>단계별 진척</h2><table><tr><th>단계</th><th>완료 / 전체</th><th style='width:40%'>진척</th></tr>")
        for ph in D["phases"]:
            pt = [t for t in ts if t["phase"] == ph["name"]]
            if pt:
                q = prog(pt)
                o.append(f"<tr><td>{esc(ext_text(ph['name']))}</td><td>{q[3]} / {q[4]}</td><td>{bar(q[0])}<span class='sub'>{q[0]:.0f}%</span></td></tr>")
        o.append("</table>")
        o.append(extra_sections(True))
        if run:
            o.append("<h2>진행 중</h2><ul>" + "".join(f"<li>{esc(t['id'])} {esc(ext_name(t, con))}</li>" for t in run) + "</ul>")
        done = [(c["end"][:10], t) for t in ts if t["status"] == "합격" for c in [con.get(t["id"])] if c and c["end"]]
        if done:
            o.append("<h2>최근 완료</h2><ul>" + "".join(f"<li>{esc(d)} · {esc(t['id'])} {esc(ext_name(t, con))}</li>"
                                                     for d, t in sorted(done, key=lambda x: x[0], reverse=True)[:15]) + "</ul>")
        return "전체 현황", "".join(o)
    ah, atok, aout, an = H.actual(ts, con)
    o.append(kpis([("전체 진척(추정 시간 기준)", f"{p:.0f}%", f"{dh:g} / {th:g}시간 합격"),
                   ("과제", str(len(ts)), " · ".join(f"{s} {sum(1 for t in ts if t['status'] == s)}" for s in H.ORDER if any(t['status'] == s for t in ts))),
                   ("실측 누계", f"{ah:.1f}시간", f"토큰 {km(atok)} · 잰 과제 {an}개"),
                   ("어긋남 · 주의", f"{len(D['issues'])} · {len(D['warns'])}", "현황판 점검")]))
    o.append(bar(p))
    head = D["head"]
    o.append("<h2>인계 요약</h2><table>" + "".join(f"<tr><th>{esc(k)}</th><td>{H.md(v)}</td></tr>" for k, v in head.items()) + "</table>")
    pend = [d for d in D["decs"] if d["pending"]]
    if pend:
        o.append("<h2>결정 대기</h2>" + decisions_table(pend))
    if D["issues"] or D["warns"]:
        o.append("<h2>점검</h2><ul>" + "".join(f"<li>어긋남: {esc(x)}</li>" for x in D["issues"])
                 + "".join(f"<li>주의: {esc(x)}</li>" for x in D["warns"]) + "</ul>")
    o.append("<h2>단계별 진척</h2><table><tr><th>단계</th><th>합격 / 전체</th><th class='n'>추정</th><th class='n'>실측</th><th class='n'>토큰</th><th style='width:28%'>진척</th></tr>")
    for ph in D["phases"]:
        pt = [t for t in ts if t["phase"] == ph["name"]]
        if pt:
            q, r = prog(pt), H.actual(pt, con)
            o.append(f"<tr><td>{esc(ph['name'])}</td><td>{q[3]} / {q[4]}</td><td class='n'>{q[1]:g}/{q[2]:g}</td>"
                     f"<td class='n'>{r[0]:.1f}</td><td class='n'>{km(r[1])}</td><td>{bar(q[0])}</td></tr>")
    o.append("</table>")
    o.append(extra_sections(False))
    if run:
        o.append("<h2>진행 중</h2>" + task_rows(run, con, False))
    o.append("<h2>최근 한 것</h2><ul>" + "".join(f"<li><b>{esc(d)}</b> {H.md(x)}</li>" for d, x in H.history()[:20]) + "</ul>")
    o.append("<h2>결정기록</h2>" + decisions_table(D["decs"]))
    return "전체 현황", "".join(o)


def rep_task(D, tid, ext):
    t = next((x for x in D["tasks"] if x["id"] == tid), None)
    if not t:
        sys.exit(f"멈춤: {tid} 가 작업분할에 없다")
    con = D["con"]
    c = con.get(tid)
    if ext:
        if t["status"] not in EXT_STATE:
            sys.exit(f"멈춤: {tid} 는 '{t['status']}' 라 외부 공유용으로 내지 않는다")
        summ = field(c["text"], "외부 요약") if c else ""
        o = [f"<h1>{esc(tid)} {esc(ext_name(t, con))}</h1><table>",
             f"<tr><th>단계</th><td>{esc(ext_text(t['phase']))}</td></tr><tr><th>상태</th><td>{badge(t['status'], True)}</td></tr>"]
        if c and (c["start"] or c["end"]):
            o.append(f"<tr><th>기간</th><td>{esc(c['start'][:10])}{(' ~ ' + esc(c['end'][:10])) if c['end'] else ' 시작'}</td></tr>")
        o.append("</table>")
        o.append(f"<h2>요약</h2><p>{esc(ext_text(summ))}</p>" if summ else
                 "<p class='sub'>외부 요약이 없다(계약 '## 계약' 에 '- 외부 요약:' 칸을 쓰면 여기에 실린다)</p>")
        return f"{tid} {ext_name(t, con)}", "".join(o)
    o = [f"<h1>{esc(tid)} {H.md(t['name'])}</h1><table>"]
    rows = [("단계", esc(t["phase"])), ("상태", badge(t["status"], False)), ("선행", esc(t["pre"] or "없음")),
            ("추정", f"{t['hours']:g}시간"), ("합격 기준 요지", H.md(t["goal"]))]
    if c:
        rows += [("시작 · 끝", esc(f"{c['start']} ~ {c['end']}")),
                 ("실측", esc(f"{c['hours']:.2f}시간" if c["hours"] is not None else "없음")),
                 ("토큰", esc(f"{c['tok']:,} (출력 {c['out'] or 0:,})" if c["tok"] else "없음")),
                 ("시도 · 사람 개입", esc(f"{c['tries'] if c['tries'] is not None else '-'} · {c['human'] if c['human'] is not None else '-'}분"))]
    o.append("".join(f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in rows) + "</table>")
    if c:
        o.append(f"<section class='doc'><h2>계약</h2><div class='sub'>{esc(c['path'].relative_to(ROOT).as_posix())}</div>{render_md(c['text'])}</section>")
    rp = D["rec"].get(tid)
    if rp:
        o.append(f"<section class='doc'><h2>영수증</h2><div class='sub'>{esc(rp.relative_to(ROOT).as_posix())}</div>{render_md(H.read(rp))}</section>")
    pj = W / "reports" / tid / "판정.json"
    if pj.exists():
        o.append(f"<h2>판정 결과</h2><div class='sub'>_작업관리/reports/{esc(tid)}/판정.json</div><pre>{esc(H.read(pj)[:20000])}</pre>")
    return f"{tid} {re.sub(r'[`*]', '', t['name'])}", "".join(o)


def pick_phase(D, key):
    for ph in D["phases"]:
        if ph["name"].startswith(key) or ph["name"].split()[0] == key:
            return ph
    for ph in D["phases"]:
        if any(t["phase"] == ph["name"] and t["id"].startswith(key) for t in D["tasks"]):
            return ph
    sys.exit(f"멈춤: '{key}' 에 맞는 단계가 없다. 단계: " + ", ".join(p["name"] for p in D["phases"]))


def rep_phase(D, key, ext):
    ph = pick_phase(D, key)
    ts = [t for t in D["tasks"] if t["phase"] == ph["name"]]
    con = D["con"]
    p, dh, th, nd, nl = prog(ts)
    name = ext_text(ph["name"]) if ext else ph["name"]
    o = [f"<h1>{esc(name)}</h1>"]
    if ph["note"] and not ext:
        o.append(f"<p>{H.md(ph['note'])}</p>")
    if ext:
        o.append(kpis([("진척(규모 기준)", f"{p:.0f}%", f"완료 {nd} / {nl}"),
                       ("진행 중", str(sum(1 for t in ts if t['status'] == '진행')), "과제"),
                       ("예정", str(sum(1 for t in ts if t['status'] == '대기')), "과제")]) + bar(p))
        o.append("<h2>과제</h2>" + task_rows(ts, con, True))
        return name, "".join(o)
    r = H.actual(ts, con)
    o.append(kpis([("진척(추정 시간 기준)", f"{p:.0f}%", f"{dh:g} / {th:g}시간"), ("합격", f"{nd} / {nl}", "과제"),
                   ("실측", f"{r[0]:.1f}시간", f"토큰 {km(r[1])} (출력 {km(r[2])})"),
                   ("불합격 · 보류", f"{sum(1 for t in ts if t['status'] == '불합격')} · {sum(1 for t in ts if t['status'] == '보류')}", "과제")]) + bar(p))
    o.append("<h2>과제</h2>" + task_rows(ts, con, False))
    res = [(t, field(con[t["id"]]["text"], "수치·결론", "결과")) for t in ts if t["id"] in con]
    res = [(t, x) for t, x in res if x]
    if res:
        o.append("<h2>과제별 결론</h2><table><tr><th>번호</th><th>상태</th><th>수치·결론</th></tr>" + "".join(
            f"<tr><td class='id'>{esc(t['id'])}</td><td>{badge(t['status'], False)}</td><td>{H.md(x)}</td></tr>" for t, x in res) + "</table>")
    refs = set()
    for t in ts:
        if t["id"] in con:
            refs |= set(re.findall(r"D-\d{3}", field(con[t["id"]]["text"], "바뀐 결정", "결과")))
    ds = [d for d in D["decs"] if d["id"] in refs]
    if ds:
        o.append("<h2>이 단계에서 바뀐 결정</h2>" + decisions_table(ds))
    left = [t for t in ts if t["status"] in ("대기", "보류", "진행")]
    if left:
        o.append("<h2>남은 일</h2><ul>" + "".join(f"<li>{esc(t['id'])} {H.md(t['name'])} — {esc(t['status'])}"
                                               + (f" <span class='sub'>기다림: {esc(', '.join(t['waiting']))}</span>" if t['waiting'] else "") + "</li>" for t in left) + "</ul>")
    return name, "".join(o)


def rep_period(D, a, ext):
    t1 = a.까지 or NOW.strftime("%Y-%m-%d")
    t0 = a.부터 or (datetime.strptime(t1, "%Y-%m-%d") - timedelta(days=6)).strftime("%Y-%m-%d")
    ts, con = D["tasks"], D["con"]
    inr = lambda d: d and t0 <= d[:10] <= t1
    ended = [t for t in ts if t["id"] in con and inr(con[t["id"]]["end"])]
    hist = [(d, x) for d, x in H.history() if inr(d)]
    ids = {t["id"] for t in ended}
    for d, x in hist:                              # 끝 칸이 없는 옛 과제는 이력 줄 날짜로
        for m in H.ID.findall(x[:40]):
            t = next((y for y in ts if y["id"] == m), None)
            if t and m not in ids and t["status"] in ("합격", "불합격", "보류"):
                ended.append(t); ids.add(m)
    title = f"기간 보고 {t0} ~ {t1}"
    o = [f"<h1>{esc(title)}</h1>"]
    p = prog(ts)[0]
    run = [t for t in ts if t["status"] == "진행"]
    if ext:
        ok = [t for t in ended if t["status"] == "합격"]
        o.append(kpis([("이 기간 완료", str(len(ok)), "과제"), ("진행 중", str(len(run)), "과제"),
                       ("전체 진척", f"{p:.0f}%", "규모 기준")]) + bar(p))
        o.append("<h2>이 기간에 완료한 과제</h2>" + (task_rows(ok, con, True) if ok else "<p class='sub'>없음</p>"))
        if run:
            o.append("<h2>진행 중</h2>" + task_rows(run, con, True))
        return title, "".join(o)
    r = H.actual(ended, con)
    decs = [d for d in D["decs"] if t0 <= d["date"] <= t1]
    o.append(kpis([("끝난 과제", str(len(ended)), " · ".join(f"{s} {sum(1 for t in ended if t['status'] == s)}" for s in ('합격', '불합격', '보류'))),
                   ("실측", f"{r[0]:.1f}시간", f"토큰 {km(r[1])}"), ("결정", str(len(decs)), "건"), ("전체 진척", f"{p:.0f}%", "추정 시간 기준")]) + bar(p))
    o.append("<h2>끝난 과제</h2>" + (task_rows(ended, con, False) if ended else "<p class='sub'>없음</p>"))
    if run:
        o.append("<h2>진행 중</h2>" + task_rows(run, con, False))
    if decs:
        o.append("<h2>이 기간의 결정</h2>" + decisions_table(decs))
    if hist:
        o.append("<h2>이 기간에 한 것(PROGRESS·이력)</h2><ul>" + "".join(f"<li><b>{esc(d)}</b> {H.md(x)}</li>" for d, x in hist) + "</ul>")
    return title, "".join(o)



def readme_field(p, key, n=40):
    for ln in H.read(p).splitlines()[:n]:
        m = re.match(rf"-\s*{re.escape(key)}\s*[:：]\s*(.*)", ln)
        if m:
            return m.group(1).strip()
    return ""


def rep_research(D, ext, detail):
    exps, tools = H.parse_index(), H.parse_tools()
    if not exps:
        sys.exit("멈춤: 연구 보고서는 현황판설정.json 에 '색인' 이 있는 연구 폴더용이다")
    themes = [n for n, _ in CFG["주제"] if any(e["theme"] == n for e in exps)] or ["실험"]
    by = lambda th: sorted((e for e in exps if e["theme"] == th or th == "실험"), key=lambda e: e["id"], reverse=True)
    cnt = lambda st: sum(1 for e in exps if e["status"] == st)
    if ext:
        pub = []
        for e in exps:
            nm = readme_field(e["path"], "외부 이름")
            if nm and e["status"] in EXT_STATE_R:
                pub.append((e, nm, readme_field(e["path"], "외부 요약")))
        o = ["<h1>연구 전체</h1>", kpis([("연구 건수", str(len(exps) - cnt("폐기")), "건"), ("완료", str(cnt("완료")), "건"),
                                         ("진행·확인 중", str(cnt("진행") + cnt("보류")), "건"), ("이 문서에 실린 것", str(len(pub)), "건")])]
        for th in themes:
            rows = [(e, nm, sm) for e, nm, sm in pub if e["theme"] == th or th == "실험"]
            if rows:
                o.append(f"<h2>{esc(ext_text(th))}</h2><table><tr><th>시작</th><th>연구</th><th>상태</th></tr>" + "".join(
                    f"<tr><td class='id'>{esc(e['date'])}</td><td>{esc(ext_text(nm))}"
                    + (f"<div class='goal'>{esc(ext_text(sm))}</div>" if sm else "") + f"</td><td>{EXT_STATE_R[e['status']]}</td></tr>"
                    for e, nm, sm in sorted(rows, key=lambda r: r[0]["id"], reverse=True)) + "</table>")
        if not pub:
            o.append("<p class='sub'>외부 공유로 표시한 실험이 없다(실험 README 머리에 '- 외부 이름: …' 줄을 쓰면 실린다)</p>")
        else:
            o.append(f"<p class='sub'>그 밖의 {len(exps) - len(pub) - cnt('폐기')}건은 이 문서에 싣지 않았다.</p>")
        return "전체 연구", "".join(o), "색인에서 '외부 이름' 을 쓴 실험만"
    openx = [e for e in exps if e["status"] in ("진행", "보류")]
    cau = H.research_cautions()
    o = ["<h1>전체 연구</h1>", kpis([("실험", str(len(exps)), f"완료 {cnt('완료')} · 진행 {cnt('진행')} · 보류 {cnt('보류')} · 폐기 {cnt('폐기')}"),
                                    ("열린 연구", str(len(openx)), "진행·보류"), ("도구", str(len(tools)),
                                     f"검증 대기 {sum(1 for t in tools if '검증 대기' in t['status'])}"), ("연구 점검 주의", str(len(cau)), "건")])]
    if openx:
        o.append("<h2>열린 연구(진행·보류)</h2><table><tr><th>실험</th><th>상태</th><th>한 줄</th></tr>" + "".join(
            f"<tr><td class='id'>{esc(e['id'])}</td><td>{badge(e['status'], False)}</td><td>{H.md(e['title'])}</td></tr>" for e in openx) + "</table>")
    for th in themes:
        es = by(th)
        o.append(f"<h2>{esc(th)} <span class='sub'>{len(es)}건</span></h2><table><tr><th>시작</th><th>상태</th><th>실험</th></tr>" + "".join(
            f"<tr><td class='id'>{esc(e['date'][2:])}</td><td>{badge(e['status'], False)}</td>"
            f"<td><b>{esc(e['id'].split('_', 1)[-1])}</b> {H.md(e['title'])}{H.fmt_summary(e['text'])}</td></tr>" for e in es) + "</table>")
    if tools:
        o.append("<h2>도구</h2><table><tr><th>도구</th><th>하는 일</th><th>입력 → 출력</th><th>상태</th></tr>" + "".join(
            f"<tr><td class='id'>{esc(t['name'])}</td><td>{esc(t['what'])}</td><td>{esc(' → '.join(t['flow']))}</td><td>{esc(t['status'])}</td></tr>"
            for t in tools) + "</table>")
    if cau:
        o.append("<h2>연구 점검(주의)</h2><ul>" + "".join(f"<li>{esc(x)}</li>" for x in cau) + "</ul>")
    left = [t for t in D["tasks"] if t["status"] in ("대기", "진행", "보류")]
    if left:
        o.append("<h2>실험 밖 후속 일</h2>" + task_rows(left, D["con"], False))
    if detail:
        for e in sorted(exps, key=lambda e: e["id"]):
            o.append(f"<section class='doc'><h2>{esc(e['id'])}</h2><div class='sub'>{badge(e['status'], False)} {esc(e['path'].relative_to(ROOT).as_posix())}</div>"
                     f"{render_md(H.read(e['path']))}</section>")
    return "전체 연구" + (" (실험 README 전문 포함)" if detail else ""), "".join(o), "연구 색인 · 실험 README · 도구 README · 작업분할"


EXT_STATE_R = {"완료": "완료", "진행": "진행 중", "보류": "확인 중"}   # 외부용 연구 상태(폐기는 안 보인다)


# ---------- PDF ----------
def browser():
    cand = [CFG.get("브라우저", "")] + [os.path.expandvars(x) for x in (
        r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe", r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe",
        r"%ProgramFiles%\Google\Chrome\Application\chrome.exe", r"%LocalAppData%\Google\Chrome\Application\chrome.exe")]
    return next((c for c in cand if c and Path(c).exists()), None)


def to_pdf(src, dst):
    exe = browser()
    if not exe:
        sys.exit("멈춤: Edge·Chrome 을 못 찾았다. 현황판설정.json 의 '브라우저' 에 exe 경로를 적는다(HTML 은 만들어 둠)")
    with tempfile.TemporaryDirectory(prefix="보고서_") as prof:
        r = subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--no-first-run",
                            f"--user-data-dir={prof}", f"--print-to-pdf={dst}", src.resolve().as_uri()],
                           capture_output=True, text=True, timeout=180)
    for _ in range(120):                      # Edge 가 먼저 돌아오고 PDF 는 잠시 뒤 쓰일 수 있다(크기가 멈출 때까지 최대 60초)
        if dst.exists() and dst.stat().st_size > 1000:
            a = dst.stat().st_size
            time.sleep(0.5)
            if dst.stat().st_size == a:
                break
        else:
            time.sleep(0.5)
    if not dst.exists() or dst.stat().st_size < 1000:
        sys.exit(f"멈춤: PDF 를 못 만들었다({exe}): {(r.stdout + r.stderr)[-300:]}")


MENU = [("현황 보고서(내부)", "현황", False, ""), ("현황 보고서(외부 공유용)", "현황", True, ""),
        ("과제 보고서", "과제", None, "과제 번호(예: T1-02)"), ("단계 보고서", "단계", None, "단계 이름 앞부분이나 과제 번호 앞글자(예: 1단계, R)"),
        ("기간 보고서(최근 7일, 내부)", "기간", False, ""), ("기간 보고서(최근 7일, 외부 공유용)", "기간", True, ""),
        ("연구 전체 보고서(내부)", "연구", False, ""), ("연구 전체 보고서 + 실험 README 전문(내부)", "연구상세", False, ""),
        ("연구 전체 보고서(외부 공유용)", "연구", True, ""),
        ("이어하기 요약(화면에만)", "이어", False, "")]


def menu(a):
    """현황판.cmd 더블클릭 뒤 메뉴: 번호를 골라 만든다."""
    print("\n현황판을 열었다. 보고서(PDF)가 필요하면 번호, 아니면 Enter 로 닫는다.\n")
    items = [m for m in MENU if not (m[1].startswith("연구") and not CFG.get("색인"))]
    for i, (name, *_ ) in enumerate(items, 1):
        print(f"  {i}  {name}")
    k = input("\n번호: ").strip()
    if not k:
        sys.exit(0)
    if not k.isdigit() or not 1 <= int(k) <= len(items):
        sys.exit("멈춤: 번호를 다시 고른다")
    name, kind, ext, ask = items[int(k) - 1]
    if kind == "이어":
        subprocess.run([sys.executable, "-X", "utf8", str(Path(__file__).resolve().parent / "과제.py"), "--루트", str(ROOT), "이어"])
        return None
    a.상세 = kind == "연구상세"
    kind = "연구" if kind == "연구상세" else kind
    a.종류 = kind
    if ask:
        a.대상 = input(f"{ask}: ").strip()
    a.외부 = ext if ext is not None else input("외부 공유용이면 y: ").strip().lower() == "y"
    a.열기 = True
    return a


def main():
    ap = argparse.ArgumentParser(description="정규화된 보고서 PDF")
    ap.add_argument("종류", choices=["현황", "과제", "단계", "기간", "연구", "메뉴"])
    ap.add_argument("대상", nargs="?", default="")
    ap.add_argument("--외부", action="store_true")
    ap.add_argument("--부터"); ap.add_argument("--까지")
    ap.add_argument("--열기", action="store_true"); ap.add_argument("--html만", action="store_true")
    ap.add_argument("--상세", action="store_true", help="연구 보고서에 실험 README 전문을 붙인다(내부용만)")
    ap.add_argument("--루트")
    a = ap.parse_args()
    if a.종류 == "메뉴":
        a = menu(a)
        if a is None:
            return
    if a.종류 == "기간":   # 기본: 오늘까지 7일
        a.까지 = a.까지 or NOW.strftime("%Y-%m-%d")
        a.부터 = a.부터 or (datetime.strptime(a.까지, "%Y-%m-%d") - timedelta(days=6)).strftime("%Y-%m-%d")
    D = load()
    if a.외부:   # 외부용은 내부 표시 구간을 먼저 걷어 낸 계약을 쓴다
        for c in D["con"].values():
            c["text"] = strip_internal(c["text"])
    if a.종류 in ("과제", "단계") and not a.대상:
        sys.exit(f"멈춤: {a.종류} 보고서는 대상이 필요하다(예: 보고서.py {a.종류} {'T1-02' if a.종류 == '과제' else 'R'})")
    if a.종류 == "연구" and a.외부 and getattr(a, "상세", False):
        sys.exit("멈춤: --상세(실험 README 전문)는 내부용만 만든다")
    basis = None
    if a.종류 == "연구":
        title, body, basis = rep_research(D, a.외부, getattr(a, "상세", False))
    else:
        title, body = {"현황": lambda: rep_status(D, a.외부), "과제": lambda: rep_task(D, a.대상, a.외부),
                       "단계": lambda: rep_phase(D, a.대상, a.외부), "기간": lambda: rep_period(D, a, a.외부)}[a.종류]()
    target = a.대상 if a.종류 != "기간" else f"{a.부터.replace('-', '')}-{a.까지[5:].replace('-', '')}"
    if a.종류 == "연구" and getattr(a, "상세", False):
        target = "상세"
    no, ver = doc_number(a.종류, target, a.외부)
    kind = {"현황": "현황 보고서", "과제": "과제 보고서", "단계": "단계 보고서", "기간": "기간 보고서", "연구": "연구 보고서"}[a.종류]
    page = wrap(title, kind + (" (외부 공유용)" if a.외부 else ""), body, no, ver, a.외부, basis)
    if a.외부:
        leaks = leak_check(page)
        if leaks:
            print(f"멈춤: 외부 공유용에 남은 내부 정보 {len(leaks)}건 — PDF 를 만들지 않았다. 계약의 '외부 요약'·과제 이름을 고치거나 <!-- 내부 --> 로 감싼다")
            for n, ctx in leaks[:30]:
                print(f"  [{n}] …{ctx}…")
            sys.exit(1)
    src = OUTDIR / f"{no}_v{ver}.html"
    src.write_text(page, encoding="utf-8")
    if a.html만:
        print(f"HTML: {src.relative_to(ROOT).as_posix()}")
        return
    dst = OUTDIR / f"{no}_v{ver}.pdf"
    to_pdf(src, dst)
    src.unlink()
    print(f"PDF: {dst.relative_to(ROOT).as_posix()} ({dst.stat().st_size // 1024} KB, {ver}판)" + (" — 외부 검사 통과" if a.외부 else ""))
    if a.열기:
        os.startfile(dst)


if __name__ == "__main__":
    main()

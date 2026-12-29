# -*- coding: utf-8 -*-
"""마크다운 → 읽기 좋은 HTML (표준 라이브러리만). 현황판.py 가 링크된 md 를 이것으로 바꿔 `현황판_문서/` 에 캐시로 둔다.

지원: 제목, 목록(중첩·번호), 표, 코드 블록·인라인 코드, 인용, 구분선, 굵게·기울임, 링크·그림, 목차(제목 4개 이상).
링크 규칙: 다른 .md 는 렌더한 쪽으로, 그 밖의 파일은 원본 경로(file)로, 없는 파일은 글자만 남긴다.
"""
import html, os, re
from pathlib import Path

키트판 = "2026-12-25"


def esc(s):
    return html.escape(str(s), quote=True)


def slug(t):
    t = re.sub(r"<[^>]+>", "", t).strip().lower()
    t = re.sub(r"[^\w\- 가-힣]", "", t)
    return re.sub(r"\s", "-", t) or "x"


def inline(text, link=None):
    """한 줄 안의 서식. link(href) -> 바꾼 href 또는 None(걸지 않음)."""
    codes = []

    def keep(m):
        codes.append(m.group(1))
        return f"\x00{len(codes) - 1}\x00"
    s = re.sub(r"`([^`]+)`", keep, text)
    s = esc(s)
    s = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)[^)]*\)",
               lambda m: f'<img alt="{m.group(1)}" src="{(link(html.unescape(m.group(2))) if link else m.group(2)) or ""}">', s)

    def mk(m):
        href = html.unescape(m.group(2))
        new = link(href) if link else href
        if new is None:
            return f'<span class="dead" title="{esc(href)}">{m.group(1)}</span>'
        ext = ' target="_blank" rel="noopener"' if re.match(r"https?:", new) else ""
        return f'<a href="{esc(new)}"{ext}>{m.group(1)}</a>'
    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)(?:\s+&quot;[^)]*&quot;)?\)", mk, s)
    s = re.sub(r"(?<![\"'>=/\w])(https?://[^\s<)]+)", lambda m: f'<a href="{m.group(1)}" target="_blank" rel="noopener">{m.group(1)}</a>', s)
    s = re.sub(r"\*\*([^*\n]+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<![\w*])\*([^*\s][^*\n]*?)\*(?![\w*])", r"<i>\1</i>", s)
    return re.sub(r"\x00(\d+)\x00", lambda m: f"<code>{esc(codes[int(m.group(1))])}</code>", s)


def _cells(line):
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    out, cur, code = [], "", False
    for i, ch in enumerate(line):
        if ch == "`":
            code = not code
        if ch == "|" and not code and (i == 0 or line[i - 1] != "\\"):
            out.append(cur.strip()); cur = ""
        else:
            cur += ch
    out.append(cur.strip())
    return [c.replace("\\|", "|") for c in out]


LIST = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$")


def body(md, link=None):
    """블록 단위 변환. (본문 html, 제목 목록[(레벨, 글, id)])"""
    lines = md.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    o, heads, i, n = [], [], 0, len(lines)
    used = {}

    def hid(t):
        b = slug(t); used[b] = used.get(b, 0) + 1
        return b if used[b] == 1 else f"{b}-{used[b]}"

    def para(buf):
        if buf:
            o.append("<p>" + "<br>".join(inline(x, link) for x in buf) + "</p>")

    buf = []
    while i < n:
        ln = lines[i]
        st = ln.strip()
        if st.startswith("```") or st.startswith("~~~"):
            para(buf); buf = []
            fence = st[:3]; lang = st[3:].strip(); i += 1; code = []
            while i < n and not lines[i].strip().startswith(fence):
                code.append(lines[i]); i += 1
            i += 1
            o.append(f"<pre><code{' class=lang-' + esc(lang) if lang else ''}>{esc(chr(10).join(code))}</code></pre>")
            continue
        m = re.match(r"^(#{1,6})\s+(.*?)\s*#*\s*$", ln)
        if m:
            para(buf); buf = []
            lv, t = len(m.group(1)), m.group(2)
            h = hid(t); heads.append((lv, re.sub(r"[`*]", "", t), h))
            o.append(f'<h{lv} id="{h}">{inline(t, link)}</h{lv}>')
            i += 1; continue
        if re.match(r"^\s*([-*_])(\s*\1){2,}\s*$", ln) and not LIST.match(ln):
            para(buf); buf = []; o.append("<hr>"); i += 1; continue
        if st.startswith("|") and i + 1 < n and re.match(r"^\s*\|?\s*:?-{2,}", lines[i + 1]) and "|" in lines[i + 1]:
            para(buf); buf = []
            head = _cells(ln); al = _cells(lines[i + 1]); i += 2; rows = []
            while i < n and lines[i].strip().startswith("|"):
                rows.append(_cells(lines[i])); i += 1
            ths = "".join(f"<th>{inline(c, link)}</th>" for c in head)
            trs = "".join("<tr>" + "".join(f"<td>{inline(c, link)}</td>" for c in r) + "</tr>" for r in rows)
            o.append(f'<div class="tw"><table><thead><tr>{ths}</tr></thead><tbody>{trs}</tbody></table></div>')
            continue
        if st.startswith(">"):
            para(buf); buf = []
            q = []
            while i < n and lines[i].strip().startswith(">"):
                q.append(re.sub(r"^\s*>\s?", "", lines[i])); i += 1
            inner, _ = body("\n".join(q), link)
            o.append(f"<blockquote>{inner}</blockquote>")
            continue
        m = LIST.match(ln)
        if m:
            para(buf); buf = []
            items = []   # (들여쓰기, 번호목록?, 글)
            while i < n:
                m = LIST.match(lines[i])
                if m:
                    items.append([len(m.group(1).expandtabs(4)), m.group(2)[0].isdigit(), m.group(3)])
                    i += 1
                elif lines[i].strip() and items and re.match(r"^\s+\S", lines[i]):
                    items[-1][2] += "\n" + lines[i].strip(); i += 1
                elif not lines[i].strip() and i + 1 < n and (LIST.match(lines[i + 1]) or re.match(r"^\s{2,}\S", lines[i + 1])) and items:
                    i += 1
                else:
                    break
            o.append(_render_list(items, link))
            continue
        if not st:
            para(buf); buf = []; i += 1; continue
        buf.append(ln.strip()); i += 1
    para(buf)
    return "\n".join(o), heads


def _render_list(items, link):
    out, stack = [], []   # stack: (들여쓰기, 태그)
    for ind, num, txt in items:
        tag = "ol" if num else "ul"
        while stack and ind < stack[-1][0]:
            out.append(f"</li></{stack.pop()[1]}>")
        if stack and ind == stack[-1][0]:
            out.append("</li>")
        elif not stack or ind > stack[-1][0]:
            out.append(f"<{tag}>"); stack.append((ind, tag))
        out.append("<li>" + "<br>".join(inline(x, link) for x in txt.split("\n")))
    while stack:
        out.append(f"</li></{stack.pop()[1]}>")
    return "".join(out)


CSS = """
:root{--bg:#f6f6f3;--card:#fff;--ink:#1d1d1b;--mute:#6b6b66;--line:#e2e1dc;--acc:#2f5d8a;--code:#efeee9}
@media (prefers-color-scheme:dark){:root{--bg:#18191b;--card:#222326;--ink:#e8e8e4;--mute:#9a9a94;--line:#34353a;--acc:#7fb0e0;--code:#2b2c30}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.7 "Malgun Gothic","Apple SD Gothic Neo",system-ui,sans-serif}
.bar{position:sticky;top:0;background:var(--card);border-bottom:1px solid var(--line);padding:8px 20px;font-size:13px;display:flex;gap:16px;flex-wrap:wrap;z-index:5}
.bar .p{color:var(--mute);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:60vw}
main{overflow-wrap:anywhere;max-width:920px;margin:0 auto;padding:20px 22px 80px;background:var(--card);border:1px solid var(--line);border-top:0;min-height:100vh}
h1{font-size:25px;margin:.3em 0 .6em;padding-bottom:.3em;border-bottom:2px solid var(--line)}h2{font-size:20px;margin:1.8em 0 .5em;padding-bottom:.2em;border-bottom:1px solid var(--line)}
h3{font-size:17px;margin:1.5em 0 .4em}h4,h5,h6{font-size:15px;margin:1.2em 0 .3em}
p{margin:.6em 0}ul,ol{margin:.4em 0;padding-left:1.5em}li{margin:.25em 0}li>ul,li>ol{margin:.2em 0}
a{color:var(--acc);text-decoration:none}a:hover{text-decoration:underline}.dead{color:var(--mute);border-bottom:1px dotted var(--mute)}
code{background:var(--code);padding:1px 5px;border-radius:4px;font:13px/1.5 Consolas,"D2Coding",monospace;word-break:break-word}
pre{background:var(--code);padding:12px 14px;border-radius:6px;overflow-x:auto;margin:.8em 0}pre code{background:none;padding:0;word-break:normal}
blockquote{margin:.8em 0;padding:2px 14px;border-left:4px solid var(--line);color:var(--mute)}
.tw{overflow-x:auto;margin:.8em 0}table{border-collapse:collapse;font-size:13.5px;line-height:1.5}
th,td{border:1px solid var(--line);padding:6px 10px;vertical-align:top;text-align:left}th{background:var(--code);white-space:nowrap}
tbody tr:nth-child(even){background:color-mix(in srgb,var(--code) 45%,transparent)}
hr{border:0;border-top:1px solid var(--line);margin:1.5em 0}img{max-width:100%}
.toc{background:var(--code);border-radius:6px;padding:8px 14px;margin:0 0 1em;font-size:13.5px}.toc summary{cursor:pointer;color:var(--mute)}
.toc a{display:block;padding:1px 0}.toc .l3{padding-left:1.2em}.toc .l4{padding-left:2.4em}
"""


def page(md, title, back_href, back_label, src_href, src_label, link=None):
    b, heads = body(md, link)
    toc = ""
    hs = [h for h in heads if 2 <= h[0] <= 4]
    if len(hs) >= 4:
        toc = ("<details class='toc'><summary>목차 (" + str(len(hs)) + ")</summary>" +
               "".join(f"<a class='l{lv}' href='#{esc(h)}'>{esc(t)}</a>" for lv, t, h in hs) + "</details>")
    return (f"<!doctype html><html lang='ko'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            f"<title>{esc(title)}</title><style>{CSS}</style></head><body>"
            f"<div class='bar'><a href='{esc(back_href)}'>← {esc(back_label)}</a><a href='{esc(src_href)}'>원문 {esc(src_label)}</a>"
            f"<span class='p'>{esc(title)}</span></div><main>{toc}{b}</main></body></html>")

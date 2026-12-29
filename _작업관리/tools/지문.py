# -*- coding: utf-8 -*-
"""판정 파일 지문(판정자 분리): 과제를 시작할 때와 끝낼 때 판정 파일의 SHA-256 을 비교해 일하는 동안 바뀌었는지 본다.

  python -X utf8 _작업관리/tools/지문.py 저장 <과제번호> [경로 ...]   # 시작 때. 경로를 안 주면 _작업관리/checks/<과제번호>/
  python -X utf8 _작업관리/tools/지문.py 대조 <과제번호>              # 끝날 때. 바뀐 파일이 있으면 종료 코드 1

저장 위치는 _작업관리/reports/<과제번호>/지문_시작.json 이다. 같은 PC 에서 일꾼도 쓸 수 있는 파일이라 변조를 막지는 못하고,
'모르는 사이에 바뀐 것'을 드러내는 기록이다. 주 에이전트가 대조 결과를 영수증의 '판정 지문' 칸에 적는다.
"""
import hashlib, json, sys
from datetime import datetime
from pathlib import Path

키트판 = "2026-12-25"
ROOT = Path(__file__).resolve().parent.parent.parent   # <루트>/_작업관리/tools/지문.py
if "--루트" in sys.argv:                       # 과제.py 가 넘긴다
    i = sys.argv.index("--루트")
    ROOT = Path(sys.argv[i + 1]).resolve()
    del sys.argv[i:i + 2]
W = ROOT / "_작업관리"


def files_of(paths):
    out = []
    for p in paths:
        p = (ROOT / p) if not Path(p).is_absolute() else Path(p)
        if p.is_dir():
            out += [x for x in sorted(p.rglob("*")) if x.is_file() and "__pycache__" not in x.parts]
        elif p.is_file():
            out.append(p)
    return out


def digest(paths):
    res = {}
    for f in files_of(paths):
        rel = f.relative_to(ROOT).as_posix() if f.is_relative_to(ROOT) else str(f)
        res[rel] = hashlib.sha256(f.read_bytes()).hexdigest()
    return res


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ("저장", "대조"):
        print(__doc__); sys.exit(2)
    mode, task = sys.argv[1], sys.argv[2]
    store = W / "reports" / task / "지문_시작.json"
    if mode == "저장":
        paths = sys.argv[3:] or [f"_작업관리/checks/{task}"]
        d = digest(paths)
        if not d:
            print("지문 낼 파일이 없다:", paths); sys.exit(1)
        store.parent.mkdir(parents=True, exist_ok=True)
        store.write_text(json.dumps({"시각": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "경로": paths, "파일": d},
                                    ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"저장 {len(d)}개 → {store.relative_to(ROOT).as_posix()}")
        return
    if not store.exists():
        print("시작 지문이 없다:", store); sys.exit(1)
    old = json.loads(store.read_text(encoding="utf-8"))
    new = digest(old["경로"])
    changed = [k for k in old["파일"] if new.get(k) != old["파일"][k]]
    added = [k for k in new if k not in old["파일"]]
    print(f"시작 {old['시각']}, 파일 {len(old['파일'])}개: 바뀜 {len(changed)}, 없어짐 {sum(1 for k in changed if k not in new)}, 새로 생김 {len(added)}")
    for k in changed:
        print("  바뀜" if k in new else "  없어짐", k)
    for k in added:
        print("  새로 생김", k)
    sys.exit(1 if changed or added else 0)


if __name__ == "__main__":
    main()

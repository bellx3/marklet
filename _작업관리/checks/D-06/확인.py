import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
fails = []


def check(name, ok):
    print(f"{'PASS' if ok else 'FAIL'} {name}")
    if not ok:
        fails.append(name)


def read(path):
    try:
        with open(os.path.join(ROOT, path), encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        return ''


def run(cmd):
    try:
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=900)
        return r.returncode
    except Exception:
        return 1


main = read('src/desktop/main.ts')
controls = read('src/desktop/controls.ts')
controls_test = read('src/desktop/controls.test.ts')
viewer = read('src/app/screens/viewer.ts')
viewer_test = read('src/app/screens/viewer.test.ts')
app = read('src-tauri/src/app.rs')
native = read('src-tauri/src/native.rs')
view = read('src-tauri/src/preview/view.rs')
layout = read('src-tauri/src/preview/layout.rs')
select = read('src-tauri/src/preview/select.rs')

# 웹
check('로드 실패 시 원문 폴백', main.count('renderPlainProgressive(markdown, target)') >= 2 and 'loadFailed' in main)
check('controls 누적 이동', controls.index('if (!moved) return;') < controls.index('lastX = e.clientX'))
check('controls 누적 시험', 'move(101, 100)' in controls_test and 'move(102, 100)' in controls_test and 'move(103, 100)' in controls_test)
check('깨진 % 앵커 방어', 'catch' in viewer and 'decodeURIComponent' in viewer)
check('viewer % 앵커 시험', '%zz' in viewer_test)

# 앱
check('같은 파일 재열기 dirty 확인', 'd.dirty && !reload && !force' in app)
check('저장 실패 시 after_save 정리', app.count('clear_after_save') >= 5)
check('창 생성 실패 시 문서·미리보기 정리', 'p.post(Cmd::Close)' in app and 'docs.lock().unwrap().remove(&label)' in app)
check('reopen SetDoc 전 업그레이드 판정', native.index('if !ok') < native.index('handle.post(Cmd::SetDoc'))
_fl = app[app.index('pub fn focused_label'):app.index('// ── 창')]
check('focused_label 웹 외 문서 폴백', 'docs.lock().unwrap().keys()' in _fl)
check('open_external 안전 절단', 'url.get(..p.len())' in app)

# 내장
check('앞머리·원문 전환 앵커 유지', 'self.scroll = keep' not in view)
check('각주 앵커 실제 참조만', 'footnote_refs' in layout and 'for n in self.fnref + 1..=top_ref' not in layout)
check('각주 앵커 시험', 'footnote_anchors_only_for_referenced_numbers' in layout)
check('hscroll_at 클립 범위', 'dy >= c[1]' in view and 'dy < c[3]' in view and 'dy >= *y && dy < y + h' not in view)
check('hscroll 클립 여백 시험', 'hscroll_at_moves_from_clip_padding' in select)
check('결함목록', '결함' in read('_작업관리/reports/D-06/결함목록.md') and '후보' in read('_작업관리/reports/D-06/결함목록.md'))

check('cargo test 종료 코드 0', run(['cargo', 'test', '--manifest-path', 'src-tauri/Cargo.toml']) == 0)
check('npm test 종료 코드 0', run(['npm.cmd', 'test']) == 0)
check('typecheck 종료 코드 0', run(['npm.cmd', 'run', 'typecheck']) == 0)

print('결론: 결함 2차 전수 사냥' if not fails else f'결론: {len(fails)}건 실패')
sys.exit(0 if not fails else 1)

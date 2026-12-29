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


native = read('src-tauri/src/native.rs')
window = read('src-tauri/src/preview/window.rs')
view = read('src-tauri/src/preview/view.rs')
paint = read('src-tauri/src/preview/paint.rs')
strings = read('src-tauri/src/strings.rs')

check('Cmd::UpdateNotice', 'UpdateNotice' in window)
check('run_cmds에서 알림 설정', 'update_notice' in window and 'UpdateNotice' in window)
check('View에 update_notice 필드', 'update_notice' in view)
check('Ui::Update', 'Update' in view and 'Ui::Update' in paint)
check('paint에서 우하단 알림 그리기', 'paint_update_notice' in paint or 'update_rect' in paint)
check('ui_hit에서 알림 자리 검사', 'update_rect' in paint and 'Ui::Update' in paint)
check('클릭 시 open_external', 'open_external' in window and 'Ui::Update' in window)
check('native에서 조회 배선', 'maybe_check_update_native' in native and 'fetch_latest_tag' in native)
check('하루 1회·끄기 게이트', 'should_check' in native and 'update_check' in native)
check('시도 시각 저장', 'last_update_check_at' in native)
check('strings 새 버전 문구', 'update_available' in strings)
check('자동 다운로드·설치 없음', 'download' not in paint.lower() and 'install' not in paint.lower())

check('cargo test 종료 코드 0', run(['cargo', 'test', '--manifest-path', 'src-tauri/Cargo.toml']) == 0)
check('npm test 종료 코드 0', run(['npm.cmd', 'test']) == 0)
check('typecheck 종료 코드 0', run(['npm.cmd', 'run', 'typecheck']) == 0)

print('결론: 내장 뷰어 우하단 알림' if not fails else f'결론: {len(fails)}건 실패')
sys.exit(0 if not fails else 1)

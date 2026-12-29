import os
import re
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


app = read('src-tauri/src/app.rs')
bridge = read('src/desktop/bridge.ts')
main = read('src/desktop/main.ts')
notice = read('src/desktop/update-notice.ts')
css = read('src/styles/components.css')
ko = read('src/i18n/ko.ts')
en = read('src/i18n/en.ts')

check('on_ready에서 업데이트 확인 배선', 'pub fn maybe_check_update' in app
      and 'maybe_check_update(app, label)' in app[app.index('pub fn on_ready'):])
check('조회 스레드에서 fetch·평가', 'fetch_latest_tag' in app and 'evaluate_update' in app)
check('update_available 명령 전송', '"update_available"' in app)
check('하루 1회·끄기 설정 게이트', 'should_check' in app and 'update_check' in app)
check('확인 시도 시각 저장', 'last_update_check_at' in app)
check('DesktopCommand에 update_available', "name: 'update_available'" in bridge)
check('update-notice 모듈', bool(notice) and 'showUpdateNotice' in notice)
check('알림 클릭 시 openLink', 'open(url)' in notice and 'bridge?.openLink' in main)
check('main.ts에서 알림 표시', 'update_available' in main and 'showUpdateNotice' in main)
check('#update-notice 우하단 고정', '#update-notice' in css and re.search(r'#update-notice\s*\{[^}]*position:\s*fixed', css, re.S) is not None)
check('우하단(right·bottom) 배치', re.search(r'#update-notice\s*\{[^}]*right:', css, re.S) is not None
      and re.search(r'#update-notice\s*\{[^}]*bottom:', css, re.S) is not None)
check('i18n 새 버전 문구(ko)', 'available' in ko and 'update' in ko)
check('i18n 새 버전 문구(en)', 'available' in en and 'update' in en)
check('자동 다운로드·설치 없음', 'download' not in notice.lower() and 'install' not in notice.lower())

check('cargo test 종료 코드 0', run(['cargo', 'test', '--manifest-path', 'src-tauri/Cargo.toml']) == 0)
check('npm test 종료 코드 0', run(['npm.cmd', 'test']) == 0)
check('typecheck 종료 코드 0', run(['npm.cmd', 'run', 'typecheck']) == 0)

print('결론: 웹 우하단 알림' if not fails else f'결론: {len(fails)}건 실패')
sys.exit(0 if not fails else 1)

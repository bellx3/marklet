# -*- coding: utf-8 -*-
"""Q-02 판정: release 빌드가 소스보다 새 빌드이고, 두 실창 점검이 모두 통과한다."""
import pathlib
import subprocess
import sys

root = pathlib.Path(".")
ok = True


def check(name, cond, detail=""):
    global ok
    print(("PASS" if cond else "FAIL"), name, detail)
    if not cond:
        ok = False


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


exe = root / "src-tauri/target/release/Marklet.exe"
probe = root / "scripts/px-probe/target/release/px-probe.exe"
check("release Marklet.exe가 있다", exe.exists())
check("px-probe.exe가 있다", probe.exists())
if exe.exists():
    newest = max(p.stat().st_mtime for p in (root / "src-tauri/src").rglob("*") if p.is_file())
    check("Marklet.exe가 Rust 소스보다 새 빌드다", exe.stat().st_mtime >= newest)

r = run(["node", "scripts/check-native-windows.cjs"])
out = r.stdout + r.stderr
check("check-native-windows 종료 코드 0", r.returncode == 0, f"exit={r.returncode}")
check("check-native-windows에 FAIL이 없다", "FAIL" not in out)
check("check-native-windows가 모두 통과를 선언한다", "모두 통과" in out)

r = run(["node", "scripts/check-tauri-windows.cjs"])
out = r.stdout + r.stderr
check("check-tauri-windows 종료 코드 0", r.returncode == 0, f"exit={r.returncode}")
check("check-tauri-windows에 FAIL이 없다", "FAIL" not in out)
check("check-tauri-windows가 모두 통과를 선언한다", "모두 통과" in out)

print("결론:", "실창 확인" if ok else "실창 확인 미완")
sys.exit(0 if ok else 1)

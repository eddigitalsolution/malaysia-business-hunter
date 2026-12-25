import subprocess
import sys
from datetime import datetime
from pathlib import Path

REPO = Path(r"C:\Users\User\.gemini\antigravity\scratch\malaysia-business-hunter")
label = sys.argv[1] if len(sys.argv) > 1 else datetime.now().strftime("%Y-%m-%d")

def run_git(*args):
    res = subprocess.run(["git", *args], cwd=str(REPO), capture_output=True, text=True)
    if res.stdout.strip():
        print(res.stdout.strip())
    if res.stderr.strip():
        print(res.stderr.strip())
    return res.returncode

run_git("add", "-A")
status = subprocess.run(["git", "status", "--porcelain"], cwd=str(REPO), capture_output=True, text=True).stdout.strip()
if not status:
    print("Nothing new to commit — repo is already up to date.")
else:
    run_git("commit", "-m", f"Auto-publish Malaysian business websites ({label})")
rc = run_git("push", "origin", "main")
if rc == 0:
    print(f"PUBLISHED TO GITHUB PAGES SUCCESSFULLY ({label})!")
else:
    print(f"GIT PUSH EXIT CODE: {rc}")
    sys.exit(rc)

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
r = subprocess.run([sys.executable, "-m", "contextdebt", "doctor"],
                   cwd=ROOT, capture_output=True, text=True)
assert r.returncode == 0, r.stderr
assert "PASS" in r.stdout

r2 = subprocess.run([sys.executable, "-m", "contextdebt", "version"],
                    cwd=ROOT, capture_output=True, text=True)
assert r2.returncode == 0 and r2.stdout.strip()

print("OK 20_cli_doctor")

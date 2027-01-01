import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
skill = os.path.join(ROOT, "skills", "order-extract", "SKILL.md")
site = os.path.join(ROOT, "configs", "sites", "shop.json")
r = subprocess.run([sys.executable, "-m", "contextdebt", "run", skill,
                    "--site", site, "--confirm"],
                   cwd=ROOT, capture_output=True, text=True)
assert r.returncode == 0, r.stderr + r.stdout
assert "order-extract" in r.stdout

print("OK 21_cli_run")

"""跑所有 examples/*.py，失败即打印尾部并退出非零。"""

import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main() -> int:
    ex = os.path.join(ROOT, "examples")
    files = sorted(f for f in os.listdir(ex)
                   if f.endswith(".py") and not f.startswith("_"))
    failed = []
    t0 = time.time()
    for fn in files:
        r = subprocess.run([sys.executable, os.path.join(ex, fn)], cwd=ROOT,
                           capture_output=True, text=True, timeout=120)
        if r.returncode != 0:
            failed.append(fn)
            print("FAIL %s" % fn)
            print((r.stderr or r.stdout)[-1200:])
        else:
            print("PASS %s" % fn)
    print("%d/%d 通过，耗时 %.1fs" % (len(files) - len(failed), len(files),
                                  time.time() - t0))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

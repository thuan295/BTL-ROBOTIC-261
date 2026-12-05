"""Chay toan bo kiem thu."""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
tests = ["test_kin.py", "test_core.py", "test_labs.py"]
try:
    import lupa  # noqa: F401
    tests.append("test_coppelia_fake.py")
except ImportError:
    print("(bo qua test_coppelia_fake.py: chua cai lupa)")
bad = []
for t in tests:
    print(f"\n=== {t} ===")
    r = subprocess.run([sys.executable, os.path.join(HERE, t)])
    if r.returncode:
        bad.append(t)
print("\nKET QUA: " + ("TAT CA DAT" if not bad else "LOI o " + ", ".join(bad)))
sys.exit(1 if bad else 0)

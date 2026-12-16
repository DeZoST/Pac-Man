"""Ensure src and the mazegenerator wheel are importable."""

import sys
from pathlib import Path

if getattr(sys, "frozen", False):
    ROOT = Path(sys.executable).resolve().parent
    BUNDLE = Path(getattr(sys, "_MEIPASS", ROOT))
else:
    ROOT = Path(__file__).resolve().parent
    BUNDLE = ROOT

if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))
if str(BUNDLE / "src") not in sys.path:
    sys.path.insert(0, str(BUNDLE / "src"))

for base in (ROOT, BUNDLE):
    wheel_dir = base / "mazegenerator-00001"
    if wheel_dir.is_dir():
        for wheel in wheel_dir.glob("*.whl"):
            if str(wheel) not in sys.path:
                sys.path.append(str(wheel))

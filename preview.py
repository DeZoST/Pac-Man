"""Lancer l'interface avec la configuration du projet."""

import runpy
import sys
from pathlib import Path

if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    sys.argv = [str(root / "pac-man.py"), str(root / "config/config.json")]
    runpy.run_path(sys.argv[0], run_name="__main__")

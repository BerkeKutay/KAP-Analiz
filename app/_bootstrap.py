"""Make ``kap_agent`` importable when the package is not installed (e.g. a light demo host)."""

import sys
from pathlib import Path

SRC = str(Path(__file__).resolve().parents[1] / "src")
if SRC not in sys.path:
    sys.path.insert(0, SRC)

from __future__ import annotations

import sys
from pathlib import Path


backend_path = Path(__file__).resolve().parent / "backend"
if backend_path.is_dir():
    backend_str = str(backend_path)
    if backend_str not in sys.path:
        sys.path.insert(0, backend_str)
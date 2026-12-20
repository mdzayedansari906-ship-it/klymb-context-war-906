"""Vercel entrypoint.

Vercel's Python runtime looks for `app` in app.py / index.py / server.py.
This file re-exports the FastAPI app from the project root so that both
`app.py` (root entrypoint) and `api/index.py` (classic /api function) work.
"""

import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
for _path in (_HERE, _ROOT):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from app import app  # noqa: E402,F401

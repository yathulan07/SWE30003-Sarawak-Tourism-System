"""Retired standalone UI prototype; use the integrated repository-root app.

The original templates remain available as design references. Starting this
second Flask application would load a different configuration and auth stub.
"""
from pathlib import Path


def create_app(config=None):
    root = Path(__file__).resolve().parents[3]
    raise RuntimeError(
        f"This is the archived UI prototype, not the integrated application. "
        f"Start run.py from the repository root instead: {root}")

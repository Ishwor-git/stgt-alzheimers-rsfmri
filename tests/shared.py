"""Tiny shared sizes (tests run in seconds on CPU) and the repo root."""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
N_ROIS = 20
WINDOW = 10   # volumes -> T=60 gives 11 windows, T=40 gives 7
STRIDE = 5
TOP_K = 4
D_MODEL = 8

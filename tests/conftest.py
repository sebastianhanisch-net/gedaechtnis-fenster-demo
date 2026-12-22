"""Gemeinsame Einstellungen: ein Faden für BLAS, Modulpfad, Marke für längere Tests."""

import os
import sys
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_k] = "1"

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def pytest_configure(config):
    config.addinivalue_line("markers", "slow: rechnet länger (Stichproben der Vorrechnung)")

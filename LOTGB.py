# -*- coding: utf-8 -*-
"""Compatibility shim exposing ``src/lotgb`` as top-level module ``LOTGB``.

Prefer ``import lotgb`` in new code and notebooks; this shim keeps legacy
``import LOTGB as LoT`` imports working seamlessly.
"""

from pathlib import Path
import sys

_SRC = Path(__file__).resolve().parent / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from lotgb import *  # noqa: F401, F403, E402
from lotgb import __all__, __version__  # noqa: F401, E402

"""Backend test package.

Makes ``src/backend`` importable as the ``app`` package and ``tests`` resolvable
as the top-level test package from the repository root.
"""

import sys
from pathlib import Path

_SRC_BACKEND = Path(__file__).resolve().parents[2] / 'src' / 'backend'
if str(_SRC_BACKEND) not in sys.path:
    sys.path.insert(0, str(_SRC_BACKEND))

"""
Root-level pytest configuration.

Adds the project root directory to sys.path so that `from app import ...`
and `from config import ...` work inside every test module without
requiring an editable package install.
"""

import sys
from pathlib import Path

# Ensure the project root is the first entry on the path.
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

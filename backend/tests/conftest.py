"""Pytest configuration for the backend test suite."""

import sys
from pathlib import Path

# Add backend directory to sys.path so tests can import app modules directly
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))


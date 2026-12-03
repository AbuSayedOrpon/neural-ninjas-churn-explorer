"""Streamlit Cloud entry point. Run with: python -m streamlit run app.py"""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

# The root app.py file shadows the app/ package name on Python's import path.
# Load that directory under a distinct package name so relative imports work.
_package_dir = Path(__file__).resolve().parent / "app"
_spec = spec_from_file_location(
    "churn_app",
    _package_dir / "__init__.py",
    submodule_search_locations=[str(_package_dir)],
)
_package = module_from_spec(_spec)
sys.modules["churn_app"] = _package
_spec.loader.exec_module(_package)

from churn_app.main import *  # noqa: F401,F403

"""Streamlit entry point. Run with: python -m streamlit run app.py"""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

# Register app/ as a package under a name that does not collide with app.py.
_package_dir = Path(__file__).resolve().parent / "app"
_spec = spec_from_file_location(
    "churn_app",
    _package_dir / "__init__.py",
    submodule_search_locations=[str(_package_dir)],
)
_package = module_from_spec(_spec)
sys.modules["churn_app"] = _package
_spec.loader.exec_module(_package)

# Execute the dashboard source on every Streamlit rerun; importing it once would
# let Python cache the module and leave subsequent app runs with a blank page.
_main_path = _package_dir / "main.py"
globals()["__package__"] = "churn_app"
exec(compile(_main_path.read_text(encoding="utf-8"), str(_main_path), "exec"), globals())

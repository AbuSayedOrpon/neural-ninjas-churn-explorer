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

# Execute the dashboard on every Streamlit rerun, with the real main.py path so
# relative data/document paths resolve from the repository root.
_main_path = _package_dir / "main.py"
_main_globals = dict(globals())
_main_globals["__file__"] = str(_main_path)
_main_globals["__package__"] = "churn_app"
exec(compile(_main_path.read_text(encoding="utf-8"), str(_main_path), "exec"), _main_globals)

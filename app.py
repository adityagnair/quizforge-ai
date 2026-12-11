"""Compatibility entry point. Run with `streamlit run app.py`."""

import runpy
from pathlib import Path


frontend_script = Path(__file__).parent / "frontend" / "app.py"
runpy.run_path(str(frontend_script), run_name="__main__")

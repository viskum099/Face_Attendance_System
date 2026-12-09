import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def launch_app() -> None:
    subprocess.run(
        [sys.executable, "-m", "streamlit", "run", str(PROJECT_ROOT / "app.py")],
        cwd=PROJECT_ROOT,
        check=True,
    )

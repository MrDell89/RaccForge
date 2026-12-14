"""
RaccForge launcher WITHOUT a console window.
Run this file with pythonw.exe (double-click) to start the app silently.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from raccforge.core.app import run

if __name__ == "__main__":
    run()

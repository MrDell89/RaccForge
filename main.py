"""
RaccForge entry point.
Run: python main.py
"""
import sys
from pathlib import Path

# Ensure project root is on the path when run directly
sys.path.insert(0, str(Path(__file__).parent))

from raccforge.core.app import run

if __name__ == "__main__":
    run()

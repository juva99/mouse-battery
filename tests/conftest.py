"""
pytest configuration file to improve test discovery and setup
"""

import sys
import os
from pathlib import Path

# Add the project root to the Python path for easier imports during testing
sys.path.insert(0, str(Path(__file__).parent.parent))

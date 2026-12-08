# AIDLC: load the testing helpers for every test under this folder. Copied by: test_tools.py scripts --init API
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "support"))
pytest_plugins = ["aidlc_pytest"]
